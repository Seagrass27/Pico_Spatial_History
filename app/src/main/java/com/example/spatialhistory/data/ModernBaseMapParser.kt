package com.example.spatialhistory.data

import org.json.JSONArray
import org.json.JSONObject

/** Independent from historical extractors: retain every modern vertex and interior ring. */
internal object ModernBaseMapParser {
    fun parse(root: JSONObject): BaseMapData {
        require(root.getInt("schemaVersion") == 1)
        val countries = mutableListOf<BaseMapRegion>()
        val provinces = mutableListOf<BaseMapRegion>()
        val countryBorders = mutableListOf<List<GeoPoint>>()
        val provinceBorders = mutableListOf<List<GeoPoint>>()
        val auxiliaryBorders = mutableListOf<List<GeoPoint>>()
        val features = root.getJSONArray("features")
        for (index in 0 until features.length()) {
            val feature = features.getJSONObject(index)
            val properties = feature.getJSONObject("properties")
            val geometry = feature.getJSONObject("geometry")
            when (val kind = properties.getString("kind")) {
                "country", "province" -> {
                    val coordinates = geometry.getJSONArray("coordinates")
                    val polygons = when (geometry.getString("type")) {
                        "Polygon" -> listOf(coordinates)
                        "MultiPolygon" -> List(coordinates.length()) { coordinates.getJSONArray(it) }
                        else -> error("Unexpected modern area geometry")
                    }
                    val shells = polygons.map { points(it.getJSONArray(0)) }
                    val holes = polygons.flatMap { polygon ->
                        (1 until polygon.length()).map { points(polygon.getJSONArray(it)) }
                    }
                    val label = properties.getJSONArray("labelPoint")
                    val region = BaseMapRegion(
                        name = properties.getString("name"),
                        rings = shells,
                        holes = holes,
                        labelAnchor = GeoPoint(label.getDouble(0).toFloat(), label.getDouble(1).toFloat()),
                    )
                    if (kind == "province") provinces += region else countries += region
                }
                "country-boundaries" -> countryBorders += lines(geometry)
                "province-boundaries" -> provinceBorders += lines(geometry)
                "auxiliary-boundaries" -> auxiliaryBorders += lines(geometry)
                else -> error("Unknown modern basemap feature kind: $kind")
            }
        }
        require(provinces.size == 34)
        val bounds = root.getJSONArray("viewportBounds")
        return BaseMapData(
            land = emptyList(), ocean = emptyList(), lakes = emptyList(), rivers = emptyList(),
            coastline = emptyList(), countries = countries, provinces = provinces,
            countryBorders = countryBorders, provinceBorders = provinceBorders,
            auxiliaryBorders = auxiliaryBorders,
            viewportReference = BaseMapRegion(
                name = "",
                rings = listOf(listOf(
                    GeoPoint(bounds.getDouble(0).toFloat(), bounds.getDouble(1).toFloat()),
                    GeoPoint(bounds.getDouble(2).toFloat(), bounds.getDouble(3).toFloat()),
                )),
            ),
        )
    }

    private fun points(array: JSONArray): List<GeoPoint> = List(array.length()) { index ->
        val coordinate = array.getJSONArray(index)
        GeoPoint(coordinate.getDouble(0).toFloat(), coordinate.getDouble(1).toFloat())
    }

    private fun lines(geometry: JSONObject): List<List<GeoPoint>> {
        require(geometry.getString("type") == "MultiLineString")
        val coordinates = geometry.getJSONArray("coordinates")
        return List(coordinates.length()) { points(coordinates.getJSONArray(it)) }
    }
}
