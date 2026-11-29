package com.example.spatialhistory.content

import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathFillType
import com.example.spatialhistory.data.BaseMapData
import com.example.spatialhistory.data.BaseMapRegion
import com.example.spatialhistory.data.GeoPoint

internal data class ModernBaseMapPaths(
    val countries: List<Path>,
    val provinces: List<Path>,
    val countryBorders: Path,
    val provinceBorders: Path,
    val auxiliaryBorders: Path,
)

/** Cache full-resolution geographic paths; pan/zoom applies a single canvas transform. */
internal fun BaseMapData.modernPaths(): ModernBaseMapPaths = ModernBaseMapPaths(
    countries = countries.map { it.fillPath() },
    provinces = provinces.map { it.fillPath() },
    countryBorders = linePath(countryBorders),
    provinceBorders = linePath(provinceBorders),
    auxiliaryBorders = linePath(auxiliaryBorders),
)

private fun BaseMapRegion.fillPath(): Path = Path().apply {
    fillType = PathFillType.EvenOdd
    (rings + holes).forEach { ring ->
        appendLine(ring)
        close()
    }
}

private fun linePath(lines: List<List<GeoPoint>>): Path = Path().apply {
    lines.forEach { appendLine(it) }
}

private fun Path.appendLine(points: List<GeoPoint>) {
    points.forEachIndexed { index, point ->
        if (index == 0) moveTo(point.lon, -point.lat) else lineTo(point.lon, -point.lat)
    }
}
