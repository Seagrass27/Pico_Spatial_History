package com.example.spatialhistory.data

data class Dynasty(
    val id: String,
    val nameZh: String,
    val nameEn: String,
    val type: String,
    val startYear: Int,
    val endYear: Int,
    val durationYears: Int,
    val themeColor: String,
    val accentColor: String,
    val summary: String,
    val capitalCity: String,
    val founderZh: String,
    val subPeriods: List<TimelinePeriod>,
    val parallelPolities: List<TimelinePeriod>,
)

data class TimelinePeriod(
    val id: String,
    val nameZh: String,
    val startYear: Int,
    val endYear: Int,
)

data class Emperor(
    val id: String,
    val dynastyId: String,
    val orderInDynasty: Int,
    val nameZh: String,
    val nameEn: String,
    val reignStart: Int,
    val reignEnd: Int,
    val reignYears: Int,
    val tags: List<String>,
    val achievement: String,
    val shortBio: String,
)

data class HistoryEvent(
    val id: String,
    val dynastyId: String,
    val emperorId: String,
    val year: Int,
    val yearLabel: String,
    val nameZh: String,
    val nameEn: String,
    val type: String,
    val typeIcon: String,
    val description: String,
    val significance: String,
    val location: String?,
)

data class EventType(
    val type: String,
    val labelZh: String,
    val icon: String,
    val color: String,
)

data class TimelineConfig(
    val dynastyOrder: List<String>,
    val rangeStart: Int,
    val rangeEnd: Int,
    val eventTypes: List<EventType>,
)

data class HistoryData(
    val dynasties: List<Dynasty>,
    val emperors: List<Emperor>,
    val events: List<HistoryEvent>,
    val config: TimelineConfig,
    val geoRegions: Map<String, DynastyGeoRegion>,
)

data class TimelineGeoPoint(
    val x: Float,
    val y: Float,
)

data class TimelineGeoRing(
    val points: List<TimelineGeoPoint>,
)

data class GeoFeature(
    val name: String,
    val rings: List<TimelineGeoRing>,
    val label: TimelineGeoPoint,
    val isPrimary: Boolean,
    val visualRole: String,
)

data class DynastyGeoRegion(
    val dynastyId: String,
    val features: List<GeoFeature>,
)

data class FullDynasty(
    val id: String,
    val nameZh: String,
    val nameEn: String,
    val startYear: Int,
    val endYear: Int,
    val color: String,
    val capital: String,
    val shortDesc: String,
)

/**
 * A time-bounded political authority held by a historical person.
 *
 * Emperor records are represented here with [authorityType] = "emperor";
 * there is no parallel emperor runtime dataset.
 */
data class RulerTerm(
    val id: String,
    val figureId: String?,
    val polityId: String,
    val authorityType: String,
    val nameZh: String,
    val titleZh: String,
    val startYear: Int,
    val endYear: Int,
    val eraNames: List<String>,
    val tags: List<String>,
    val shortDesc: String,
    val achievements: List<String>,
    val note: String,
)

data class EventParticipant(
    /** A known historical figure when one has been catalogued. */
    val figureId: String?,
    /** The polity represented by this person in the event, when applicable. */
    val polityId: String?,
    val role: String,
    /**
     * Exact authority term for this participant. It also supports a
     * term-only historical ruler while that person's full figure record is
     * still awaiting enrichment.
     */
    val rulerTermId: String?,
)

/** Stable, queryable meaning of a polity's relation to an event. */
enum class EventPolityRelationType(val wireName: String) {
    Primary("primary"),
    Opponent("opponent"),
    Ally("ally"),
    Subject("subject"),
    Target("target"),
    Context("context"),
    ;

    companion object {
        fun fromWireName(value: String): EventPolityRelationType =
            values().firstOrNull { it.wireName == value } ?: Context
    }
}

data class EventPolityRelation(
    val polityId: String,
    val relationType: EventPolityRelationType,
    val role: String,
)

data class EventMapView(
    val id: String,
    val label: String,
    val year: Int,
    val frameId: String?,
    /** Canonical polities intentionally represented by this particular map frame. */
    val focusPolityIds: List<String>,
)

data class EventMapViews(
    val defaultView: EventMapView,
    val beforeView: EventMapView?,
    val afterView: EventMapView?,
    val comparisonView: EventMapView?,
)

data class FullHistoryEvent(
    val id: String,
    val nameZh: String,
    val dynastyId: String,
    val timelinePeriodId: String?,
    val primaryPolityId: String?,
    val involvedPolityIds: List<String>,
    val hasExplicitPolityRelations: Boolean,
    val polityRelations: List<EventPolityRelation>,
    val year: Int,
    val sequenceInYear: Int,
    val endYear: Int?,
    val type: String,
    val importance: Int,
    val location: String?,
    val shortDesc: String,
    val detail: String,
    val relatedFigureIds: List<String>,
    val participants: List<EventParticipant>,
    val mapViews: EventMapViews?,
    val tags: List<String>,
)

data class HistoricalFigure(
    val id: String,
    val dynastyId: String,
    val nameZh: String,
    val nameEn: String,
    val birthYear: Int?,
    val deathYear: Int?,
    val domain: String,
    val tags: List<String>,
    val shortBio: String,
    val achievements: List<String>,
    val relatedEventIds: List<String>,
)

data class PolityRegionRef(
    val sysId: String,
    val nameZh: String,
    val typeCh: String,
    val beginYear: Int,
    val endYear: Int,
)

data class HistoricalPolity(
    val id: String,
    val nameZh: String,
    val nameEn: String,
    val startYear: Int,
    val endYear: Int,
    val capital: String,
    val dynastyId: String,
    val color: String,
    val chgisRegions: List<PolityRegionRef>,
    val note: String,
)

/** UI-ready view resolved from a [RulerTerm]. */
data class ResolvedRuler(
    val id: String,
    val figureId: String?,
    val polityId: String,
    val polityNameZh: String,
    val nameZh: String,
    val titleZh: String,
    val authorityType: String,
    val eventRole: String?,
    val startYear: Int,
    val endYear: Int,
    val capital: String,
    val shortDesc: String,
    val tags: List<String>,
    val achievements: List<String>,
)

data class GeoPoint(
    val lon: Float,
    val lat: Float,
)

data class BaseMapRegion(
    val name: String,
    val rings: List<List<GeoPoint>>,
    val holes: List<List<GeoPoint>> = emptyList(),
    val labelAnchor: GeoPoint? = null,
)

data class MapRegion(
    val sysId: String,
    val name: String,
    /** Describes what this geometry represents when it is not a sovereign boundary. */
    val presentationLabel: String = "",
    val type: String,
    val beginYear: Int,
    val endYear: Int,
    val rank: Int,
    /** Canonical polity IDs bound to this geometry in its source map frame. */
    val polityIds: List<String> = emptyList(),
    val rings: List<List<GeoPoint>>,
    val minLon: Float,
    val minLat: Float,
    val maxLon: Float,
    val maxLat: Float,
)

data class WorldMapRegion(
    val id: String,
    val name: String,
    val color: String,
    val rings: List<List<GeoPoint>>,
    val minLon: Float,
    val minLat: Float,
    val maxLon: Float,
    val maxLat: Float,
)

data class WorldMapFrame(
    val snapshotYear: Int,
    val eventYears: List<Int>,
    val regions: List<WorldMapRegion>,
)

data class TerritoryFrameRef(
    val id: String,
    val snapshotYear: Int,
    val eventYears: List<Int>,
    val path: String,
)

/** Maps an immutable GeoJSON feature to a canonical polity without altering source geometry. */
data class TerritoryPolityBinding(
    val frameId: String,
    val featureId: String,
    val polityId: String,
)

data class TerritoryFrameData(
    val polities: List<HistoricalPolity>,
    val regions: List<MapRegion>,
    val worldRegions: List<WorldMapRegion>,
)

data class BaseMapData(
    val land: List<List<GeoPoint>>,
    val ocean: List<List<GeoPoint>>,
    val lakes: List<List<GeoPoint>>,
    val rivers: List<List<GeoPoint>>,
    val coastline: List<List<GeoPoint>>,
    val countries: List<BaseMapRegion>,
    val provinces: List<BaseMapRegion>,
    val countryBorders: List<List<GeoPoint>> = emptyList(),
    val provinceBorders: List<List<GeoPoint>> = emptyList(),
    val auxiliaryBorders: List<List<GeoPoint>> = emptyList(),
    val viewportReference: BaseMapRegion? = null,
)

data class FullHistoryData(
    val dynasties: List<FullDynasty>,
    val rulers: List<RulerTerm>,
    val events: List<FullHistoryEvent>,
    val figures: List<HistoricalFigure>,
    val polities: List<HistoricalPolity>,
    val mapRegions: List<MapRegion>,
    val worldMapFrames: List<WorldMapFrame>,
    val territoryFrames: List<TerritoryFrameRef>,
    val territoryPolityBindings: List<TerritoryPolityBinding>,
    val baseMap: BaseMapData,
)
