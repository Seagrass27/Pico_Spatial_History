package com.example.spatialhistory.data

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject

class HistoryRepository(private val context: Context) {
    fun load(): HistoryData {
        val config = parseConfig(readObject("ui_config.json"))
        val dynasties =
            if (hasAsset("timeline.json")) {
                parseTimeline(readArray("timeline.json"))
            } else {
                parseDynasties(readArray("dynasties.json"))
                    .sortedBy { config.dynastyOrder.indexOf(it.id).let { index -> if (index >= 0) index else Int.MAX_VALUE } }
            }
        val emperors = parseEmperors(readArray("emperors.json"))
            .sortedWith(compareBy<Emperor> { it.dynastyId }.thenBy { it.orderInDynasty })
        val events = parseEvents(readArray("events.json"))
            .sortedWith(compareBy<HistoryEvent> { it.year }.thenBy { it.nameZh })
        val geoRegions = parseGeoRegions(dynasties)
        return HistoryData(dynasties, emperors, events, config, geoRegions)
    }

    fun loadFull(): FullHistoryData {
        val dynasties = parseFullDynasties(readArray("timeline.json"))
            .sortedBy { it.startYear }
        val rulers = parseRulerTerms(readArray("rulerships_full.json"))
            .sortedWith(compareBy<RulerTerm> { it.startYear }.thenBy { it.nameZh }.thenBy { it.id })
        val events = parseFullEvents(readArray("events_full.json"))
            .sortedWith(
                compareBy<FullHistoryEvent> { it.year }
                    .thenBy { it.sequenceInYear }
                    .thenBy { it.nameZh },
            )
        val figures = parseHistoricalFigures(readArray("figures_full.json"))
            .sortedWith(compareBy<HistoricalFigure> { it.dynastyId }.thenBy { it.nameZh })
        val polities = parseHistoricalPolities(readArray("polities_full.json"))
            .sortedWith(compareBy<HistoricalPolity> { it.startYear }.thenBy { it.nameZh })
        val territoryFrames = parseTerritoryFrameRefs(readObject("historical_territories_researched_index.json"))
        val territoryPolityBindings = parseTerritoryPolityBindings(readObject("territory_polity_bindings.json"))
        return FullHistoryData(
            dynasties = dynasties,
            rulers = rulers,
            events = events,
            figures = figures,
            polities = polities,
            mapRegions = emptyList(),
            worldMapFrames = emptyList(),
            territoryFrames = territoryFrames,
            territoryPolityBindings = territoryPolityBindings,
            baseMap = ModernBaseMapParser.parse(readObject("basemap/modern_reference.geojson")),
        )
    }

    fun loadTerritoryFrame(
        year: Int,
        frames: List<TerritoryFrameRef>,
        preferredFrameId: String? = null,
        territoryPolityBindings: List<TerritoryPolityBinding> = emptyList(),
    ): TerritoryFrameData {
        val frame = preferredFrameId
            ?.let { frameId -> frames.firstOrNull { it.id == frameId } }
            ?: frames.firstOrNull { year in it.eventYears }
            ?: frames.minByOrNull { kotlin.math.abs(it.snapshotYear - year) }
            ?: return TerritoryFrameData(polities = emptyList(), regions = emptyList(), worldRegions = emptyList())
        return parseTerritoryFrame(frame, territoryPolityBindings)
    }

    private fun readArray(fileName: String): JSONArray = JSONArray(readText(fileName))

    private fun readObject(fileName: String): JSONObject = JSONObject(readText(fileName))

    private fun readText(fileName: String): String =
        context.assets.open(fileName).bufferedReader().use { it.readText() }

    private fun hasAsset(fileName: String): Boolean {
        val directory = fileName.substringBeforeLast('/', missingDelimiterValue = "")
        val assetName = fileName.substringAfterLast('/')
        return context.assets.list(directory)?.contains(assetName) == true
    }

    private fun parseDynasties(array: JSONArray): List<Dynasty> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                Dynasty(
                    id = getString("id"),
                    nameZh = getString("nameZh"),
                    nameEn = getString("nameEn"),
                    type = optString("type", "dynasty"),
                    startYear = getInt("startYear"),
                    endYear = getInt("endYear"),
                    durationYears = getInt("durationYears"),
                    themeColor = getString("themeColor"),
                    accentColor = getString("accentColor"),
                    summary = getString("summary"),
                    capitalCity = getString("capitalCity"),
                    founderZh = optString("founderZh"),
                    subPeriods = emptyList(),
                    parallelPolities = emptyList(),
                )
            }
        }

    private fun parseTimeline(array: JSONArray): List<Dynasty> {
        val rootItems =
            List(array.length()) { index ->
                array.getJSONObject(index).toTimelineDynasty()
            }
        val parallelItems =
            rootItems.flatMap { parent ->
                parent.parallelPolities.mapIndexed { index, polity ->
                    Dynasty(
                        id = polity.id,
                        nameZh = polity.nameZh,
                        nameEn = polity.nameZh,
                        type = "parallel_polity",
                        startYear = polity.startYear,
                        endYear = polity.endYear,
                        durationYears = polity.durationYears,
                        themeColor = ParallelTimelineColors[index % ParallelTimelineColors.size],
                        accentColor = parent.accentColor,
                        summary = "${parent.nameZh}时期并行政权",
                        capitalCity = "",
                        founderZh = "",
                        subPeriods = emptyList(),
                        parallelPolities = emptyList(),
                    )
                }
            }
        return (rootItems + parallelItems)
            .sortedWith(compareBy<Dynasty> { it.startYear }.thenByDescending { it.endYear }.thenBy { it.nameZh })
    }

    private fun JSONObject.toTimelineDynasty(): Dynasty {
        val startYear = getInt("startYear")
        val endYear = getInt("endYear")
        val color = getString("color")
        return Dynasty(
            id = getString("id"),
            nameZh = getString("nameZh"),
            nameEn = optString("nameEn"),
            type = optString("type", "dynasty"),
            startYear = startYear,
            endYear = endYear,
            durationYears = (endYear - startYear).coerceAtLeast(1),
            themeColor = color,
            accentColor = color,
            summary = optString("shortDesc"),
            capitalCity = optString("capital"),
            founderZh = optString("founderZh"),
            subPeriods = optJSONArray("subPeriods")?.toTimelinePeriods().orEmpty(),
            parallelPolities = optJSONArray("parallelPolities")?.toTimelinePeriods().orEmpty(),
        )
    }

    private fun parseEmperors(array: JSONArray): List<Emperor> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                Emperor(
                    id = getString("id"),
                    dynastyId = getString("dynastyId"),
                    orderInDynasty = getInt("orderInDynasty"),
                    nameZh = getString("nameZh"),
                    nameEn = getString("nameEn"),
                    reignStart = getInt("reignStart"),
                    reignEnd = getInt("reignEnd"),
                    reignYears = getInt("reignYears"),
                    tags = getStringArray("tags"),
                    achievement = getString("achievement"),
                    shortBio = getString("shortBio"),
                )
            }
        }

    private fun parseEvents(array: JSONArray): List<HistoryEvent> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                HistoryEvent(
                    id = getString("id"),
                    dynastyId = getString("dynastyId"),
                    emperorId = getString("emperorId"),
                    year = getInt("year"),
                    yearLabel = getString("yearLabel"),
                    nameZh = getString("nameZh"),
                    nameEn = getString("nameEn"),
                    type = getString("type"),
                    typeIcon = getString("typeIcon"),
                    description = getString("description"),
                    significance = getString("significance"),
                    location = optString("location").takeIf { it.isNotBlank() },
                )
            }
        }

    private fun parseConfig(config: JSONObject): TimelineConfig {
        val range = config.getJSONObject("timelineRange")
        return TimelineConfig(
            dynastyOrder = config.getJSONArray("dynastyOrder").toStringList(),
            rangeStart = range.getInt("start"),
            rangeEnd = range.getInt("end"),
            eventTypes = List(config.getJSONArray("eventTypes").length()) { index ->
                config.getJSONArray("eventTypes").getJSONObject(index).run {
                    EventType(
                        type = getString("type"),
                        labelZh = getString("labelZh"),
                        icon = getString("icon"),
                        color = getString("color"),
                    )
                }
            },
        )
    }

    private fun parseGeoRegions(dynasties: List<Dynasty>): Map<String, DynastyGeoRegion> {
        val outlineFiles = context.assets.list(TimelineOutlinesAssetDir)?.toSet().orEmpty()
        val parentOutlineByParallelId =
            dynasties
                .flatMap { dynasty ->
                    dynasty.parallelPolities.map { polity -> polity.id to dynasty.id }
                }
                .toMap()

        return dynasties
            .mapNotNull { dynasty ->
                val directOutline = "${dynasty.id}.geojson".takeIf { it in outlineFiles }?.let { fileName ->
                    "$TimelineOutlinesAssetDir/$fileName"
                }
                val parentOutline = parentOutlineByParallelId[dynasty.id]?.let { parentId ->
                    "$parentId.geojson".takeIf { it in outlineFiles }?.let { fileName ->
                        "$TimelineOutlinesAssetDir/$fileName"
                    }
                }
                val assetPath =
                    directOutline
                        ?: parentOutline
                        ?: "${dynasty.id}.geojson".takeIf { hasAsset(it) }
                        ?: return@mapNotNull null

                parseGeoRegion(dynasty.id, readObject(assetPath))?.let { dynasty.id to it }
            }
            .toMap()
    }

    private fun parseGeoRegion(dynastyId: String, geoJson: JSONObject): DynastyGeoRegion? {
        val rawFeatures = mutableListOf<RawTimelineGeoFeature>()
        val features = geoJson.optJSONArray("features") ?: return null
        repeat(features.length()) { featureIndex ->
            val feature = features.getJSONObject(featureIndex)
            val properties = feature.optJSONObject("properties")
            val geometry = feature.optJSONObject("geometry") ?: return@repeat
            val rings = geometry.toTimelineRawRings()
            if (rings.isEmpty()) return@repeat
            val name =
                properties
                    ?.optString("name_zh")
                    ?.takeIf { it.isNotBlank() }
                    ?: properties
                        ?.optString("NAME")
                        ?.takeIf { it.isNotBlank() }
                    ?: properties
                        ?.optString("Name")
                        ?.takeIf { it.isNotBlank() }
                    ?: dynastyId
            rawFeatures += RawTimelineGeoFeature(
                name = name,
                rings = rings,
                isPrimary = properties?.optBoolean("isPrimary", false) == true,
                visualRole = properties?.optString("visualRole")?.takeIf { it.isNotBlank() }.orEmpty(),
            )
        }
        if (rawFeatures.isEmpty()) return null

        val allPoints = rawFeatures.flatMap { it.rings }.flatten()
        val minLon = allPoints.minOf { it.lon }
        val maxLon = allPoints.maxOf { it.lon }
        val minLat = allPoints.minOf { it.lat }
        val maxLat = allPoints.maxOf { it.lat }
        val lonSpan = (maxLon - minLon).takeIf { it > 0.0 } ?: 1.0
        val latSpan = (maxLat - minLat).takeIf { it > 0.0 } ?: 1.0

        fun RawTimelinePoint.toTimelineGeoPoint(): TimelineGeoPoint =
            TimelineGeoPoint(
                x = ((lon - minLon) / lonSpan).toFloat(),
                y = (1.0 - (lat - minLat) / latSpan).toFloat(),
            )

        val normalizedFeatures =
            rawFeatures.mapNotNull { rawFeature ->
                val normalizedRings =
                    rawFeature.rings.mapNotNull { rawRing ->
                        val stride = (rawRing.size / MaxTimelineGeoPointsPerRing).coerceAtLeast(1)
                        val points =
                            rawRing
                                .filterIndexed { index, _ -> index % stride == 0 }
                                .map { point -> point.toTimelineGeoPoint() }
                        points.takeIf { it.size >= MinTimelineGeoPointsPerRing }?.let(::TimelineGeoRing)
                    }
                if (normalizedRings.isEmpty()) return@mapNotNull null

                val featurePoints = rawFeature.rings.flatten()
                val labelPoint =
                    RawTimelinePoint(
                        lon = (featurePoints.minOf { it.lon } + featurePoints.maxOf { it.lon }) / 2.0,
                        lat = (featurePoints.minOf { it.lat } + featurePoints.maxOf { it.lat }) / 2.0,
                    ).toTimelineGeoPoint()

                GeoFeature(
                    name = rawFeature.name,
                    rings = normalizedRings,
                    label = labelPoint,
                    isPrimary = rawFeature.isPrimary,
                    visualRole = rawFeature.visualRole,
                )
            }
        return DynastyGeoRegion(dynastyId = dynastyId, features = normalizedFeatures)
    }

    private fun parseFullDynasties(array: JSONArray): List<FullDynasty> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                FullDynasty(
                    id = getString("id"),
                    nameZh = getString("nameZh"),
                    nameEn = optString("nameEn"),
                    startYear = getInt("startYear"),
                    endYear = getInt("endYear"),
                    color = optString("color", "#6DEEFF"),
                    capital = optString("capital"),
                    shortDesc = optString("shortDesc"),
                )
            }
        }

    private fun parseRulerTerms(array: JSONArray): List<RulerTerm> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                RulerTerm(
                    id = getString("id"),
                    figureId = optString("figureId").takeIf { it.isNotBlank() },
                    polityId = getString("polityId"),
                    authorityType = optString("authorityType").ifBlank { "sovereign" },
                    nameZh = getString("nameZh"),
                    titleZh = optString("titleZh"),
                    startYear = getInt("startYear"),
                    endYear = getInt("endYear"),
                    eraNames = optJSONArray("eraNames")?.toStringList().orEmpty(),
                    tags = optJSONArray("tags")?.toStringList().orEmpty(),
                    shortDesc = optString("shortDesc"),
                    achievements = optJSONArray("achievements")?.toStringList().orEmpty(),
                    note = optString("note"),
                )
            }
        }

    private fun parseFullEvents(array: JSONArray): List<FullHistoryEvent> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                FullHistoryEvent(
                    id = getString("id"),
                    nameZh = getString("nameZh"),
                    dynastyId = getString("dynastyId"),
                    timelinePeriodId = optString("timelinePeriodId").takeIf { it.isNotBlank() },
                    primaryPolityId = optString("primaryPolityId").takeIf { it.isNotBlank() },
                    involvedPolityIds = optJSONArray("involvedPolityIds")?.toStringList().orEmpty(),
                    hasExplicitPolityRelations = optJSONArray("polityRelations")?.length()?.let { it > 0 } == true,
                    polityRelations = parseEventPolityRelations(
                        array = optJSONArray("polityRelations"),
                    ),
                    year = getInt("year"),
                    sequenceInYear = optInt("sequenceInYear", 0),
                    endYear = optNullableInt("endYear"),
                    type = optString("type"),
                    importance = optInt("importance", 1),
                    location = optString("location").takeIf { it.isNotBlank() },
                    shortDesc = optString("shortDesc"),
                    detail = optString("detail"),
                    relatedFigureIds = optJSONArray("relatedFigureIds")?.toStringList().orEmpty(),
                    participants = parseEventParticipants(optJSONArray("participants")),
                    mapViews = parseEventMapViews(optJSONObject("mapViews"), getInt("year")),
                    tags = optJSONArray("tags")?.toStringList().orEmpty(),
                )
            }
        }

    private fun parseEventParticipants(array: JSONArray?): List<EventParticipant> =
        array?.let {
            List(it.length()) { index ->
                it.getJSONObject(index).run {
                    EventParticipant(
                        figureId = optString("figureId").takeIf { it.isNotBlank() },
                        polityId = optString("polityId").takeIf { it.isNotBlank() },
                        role = optString("role"),
                        rulerTermId = optString("rulerTermId").takeIf { it.isNotBlank() },
                    )
                }
            }
        }.orEmpty()

    private fun parseEventPolityRelations(
        array: JSONArray?,
    ): List<EventPolityRelation> {
        val configured = array?.let {
            List(it.length()) { index ->
                it.getJSONObject(index).run {
                    EventPolityRelation(
                        polityId = getString("polityId"),
                        relationType = EventPolityRelationType.fromWireName(optString("relationType")),
                        role = optString("role").ifBlank { "关联政权" },
                    )
                }
            }
        }.orEmpty()
        return configured.distinctBy { it.polityId }
    }

    private fun parseEventMapViews(objectValue: JSONObject?, fallbackYear: Int): EventMapViews? {
        val views = objectValue ?: return null

        fun parseView(key: String, fallbackLabel: String): EventMapView? {
            val view = views.optJSONObject(key) ?: return null
            return EventMapView(
                id = view.optString("id").ifBlank { key },
                label = view.optString("label").ifBlank { fallbackLabel },
                year = view.optInt("year", fallbackYear),
                frameId = view.optString("frameId").takeIf { it.isNotBlank() },
                focusPolityIds = view.optJSONArray("focusPolityIds")?.toStringList().orEmpty(),
            )
        }

        val defaultView = parseView("default", "事件时") ?: return null
        return EventMapViews(
            defaultView = defaultView,
            beforeView = parseView("before", "事件前"),
            afterView = parseView("after", "事件后"),
            comparisonView = parseView("comparison", "结果"),
        )
    }

    private fun parseHistoricalFigures(array: JSONArray): List<HistoricalFigure> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                HistoricalFigure(
                    id = getString("id"),
                    dynastyId = optString("dynastyId"),
                    nameZh = getString("nameZh"),
                    nameEn = optString("nameEn"),
                    birthYear = optNullableInt("birthYear"),
                    deathYear = optNullableInt("deathYear"),
                    domain = optString("domain"),
                    tags = optJSONArray("tags")?.toStringList().orEmpty(),
                    shortBio = optString("shortBio"),
                    achievements = optJSONArray("achievements")?.toStringList().orEmpty(),
                    relatedEventIds = optJSONArray("relatedEventIds")?.toStringList().orEmpty(),
                )
            }
        }

    private fun parseHistoricalPolities(array: JSONArray): List<HistoricalPolity> =
        List(array.length()) { index ->
            array.getJSONObject(index).run {
                HistoricalPolity(
                    id = getString("id"),
                    nameZh = getString("nameZh"),
                    nameEn = optString("nameEn"),
                    startYear = getInt("startYear"),
                    endYear = getInt("endYear"),
                    capital = optString("capital"),
                    dynastyId = optString("dynastyId"),
                    color = optString("color", "#6DEEFF"),
                    chgisRegions = optJSONArray("chgisRegions")?.toPolityRegionRefs().orEmpty(),
                    note = optString("note"),
                )
            }
        }

    private fun parseTerritoryMap(json: JSONObject): TerritoryMapParseResult {
        val keyframes = json.getJSONArray("keyframes")
        val polities = mutableListOf<HistoricalPolity>()
        val regions = mutableListOf<MapRegion>()
        for (keyframeIndex in 0 until keyframes.length()) {
            val keyframe = keyframes.getJSONObject(keyframeIndex)
            val atYear = keyframe.getInt("atYear")
            val throughYear = keyframe.optInt("throughYear", atYear)
            val grouped = linkedMapOf<String, TerritoryAccumulator>()
            val keyframePolities = keyframe.getJSONArray("polities")
            for (polityIndex in 0 until keyframePolities.length()) {
                val polity = keyframePolities.getJSONObject(polityIndex)
                val baseId = polity.optString("id").ifBlank { "polity_$polityIndex" }
                val accumulator = grouped.getOrPut(baseId) {
                    TerritoryAccumulator(
                        baseId = baseId,
                        nameZh = polity.optString("nameZh").ifBlank { baseId },
                        nameEn = polity.optString("nameEn"),
                        color = polity.optString("color", "#6DEEFF"),
                        confidence = polity.optString("confidence"),
                        note = polity.optString("note"),
                    )
                }
                accumulator.rings += extractPolygonRings(polity.optJSONObject("geometry"), maxPoints = 220)
            }
            grouped.values.forEach { territory ->
                if (territory.rings.isEmpty()) return@forEach
                val sysId = "territory_${atYear}_${territory.baseId.sanitizeTerritoryId()}"
                val points = territory.rings.flatten()
                regions += MapRegion(
                    sysId = sysId,
                    name = territory.nameZh,
                    type = territory.confidence.ifBlank { "疆域" },
                    beginYear = atYear,
                    endYear = throughYear,
                    rank = 1,
                    rings = territory.rings,
                    minLon = points.minOf { it.lon.toDouble() }.toFloat(),
                    minLat = points.minOf { it.lat.toDouble() }.toFloat(),
                    maxLon = points.maxOf { it.lon.toDouble() }.toFloat(),
                    maxLat = points.maxOf { it.lat.toDouble() }.toFloat(),
                )
                polities += HistoricalPolity(
                    id = sysId,
                    nameZh = territory.nameZh,
                    nameEn = territory.nameEn,
                    startYear = atYear,
                    endYear = throughYear,
                    capital = "",
                    dynastyId = territory.baseId,
                    color = territory.color,
                    chgisRegions = listOf(
                        PolityRegionRef(
                            sysId = sysId,
                            nameZh = territory.nameZh,
                            typeCh = territory.confidence.ifBlank { "疆域" },
                            beginYear = atYear,
                            endYear = throughYear,
                        ),
                    ),
                    note = territory.note,
                )
            }
        }
        return TerritoryMapParseResult(polities = polities, regions = regions)
    }

    private fun parseTerritoryFrameRefs(index: JSONObject): List<TerritoryFrameRef> {
        val frames = index.getJSONArray("frames")
        return List(frames.length()) { frameIndex ->
            val frame = frames.getJSONObject(frameIndex)
            val eventYears = frame.optJSONArray("eventYears")?.toIntList().orEmpty()
            val snapshotYear = eventYears.firstOrNull()
                ?: frame.optInt("firstEventYear", frame.optInt("snapshotYear", frameIndex))
            TerritoryFrameRef(
                id = frame.getString("id"),
                snapshotYear = snapshotYear,
                eventYears = eventYears,
                path = frame.getString("path").toTerritoryAssetPath("historical_territories_researched"),
            )
        }.sortedBy { it.snapshotYear }
    }

    private fun parseTerritoryPolityBindings(index: JSONObject): List<TerritoryPolityBinding> {
        val bindings = index.optJSONArray("bindings") ?: return emptyList()
        return List(bindings.length()) { bindingIndex ->
            bindings.getJSONObject(bindingIndex).run {
                TerritoryPolityBinding(
                    frameId = getString("frameId"),
                    featureId = getString("featureId"),
                    polityId = getString("polityId"),
                )
            }
        }.distinct()
    }

    private fun parseTerritoryFrame(
        frame: TerritoryFrameRef,
        territoryPolityBindings: List<TerritoryPolityBinding>,
    ): TerritoryFrameData {
        val polities = mutableListOf<HistoricalPolity>()
        val regions = mutableListOf<MapRegion>()
        val worldRegions = mutableListOf<WorldMapRegion>()
        val polityIdsByFeatureId = territoryPolityBindings
            .asSequence()
            .filter { it.frameId == frame.id }
            .groupBy({ it.featureId }, { it.polityId })
        val firstEventYear = frame.eventYears.minOrNull() ?: frame.snapshotYear
        val lastEventYear = frame.eventYears.maxOrNull() ?: firstEventYear
        val geoJson = readObject(frame.path)
        val features = geoJson.getJSONArray("features")
        for (featureIndex in 0 until features.length()) {
            val feature = features.getJSONObject(featureIndex)
            val properties = feature.optJSONObject("properties") ?: continue
            val id = properties.optString("id").ifBlank { "${frame.snapshotYear}_$featureIndex" }
            // A curated actor overlay may need a descriptive source feature name
            // (for example, a coalition assembly area) while its visible map label
            // must remain the same canonical polity name used by cards and legend.
            val name = properties.optString("polityDisplayNameZh")
                .ifBlank { properties.optString("nameZh") }
                .ifBlank { properties.optString("nameEn") }
                .ifBlank { id }
            val color = properties.optString("color", "#7F8EA3")
            val rings = extractPolygonRings(feature.optJSONObject("geometry"), maxPoints = 180)
            if (rings.isEmpty()) continue
            val points = rings.flatten()
            val historicalContext = properties.optString("historicalContext").lowercase()
            val isWorldRegion = historicalContext == "world" || id.startsWith("world-")
            if (isWorldRegion) {
                worldRegions += WorldMapRegion(
                    id = id,
                    name = name,
                    color = color,
                    rings = rings,
                    minLon = points.minOf { it.lon.toDouble() }.toFloat(),
                    minLat = points.minOf { it.lat.toDouble() }.toFloat(),
                    maxLon = points.maxOf { it.lon.toDouble() }.toFloat(),
                    maxLat = points.maxOf { it.lat.toDouble() }.toFloat(),
                )
            } else {
                val sysId = "researched_${firstEventYear}_${id.sanitizeTerritoryId()}"
                regions += MapRegion(
                    sysId = sysId,
                    name = name,
                    presentationLabel = properties.optString("representationLabelZh"),
                    type = properties.optString("confidence")
                        .ifBlank { properties.optString("temporalStatus") }
                        .ifBlank { "疆域" },
                    beginYear = firstEventYear,
                    endYear = lastEventYear,
                    rank = properties.optInt("renderPriority", 1),
                    polityIds = polityIdsByFeatureId[id].orEmpty(),
                    rings = rings,
                    minLon = points.minOf { it.lon.toDouble() }.toFloat(),
                    minLat = points.minOf { it.lat.toDouble() }.toFloat(),
                    maxLon = points.maxOf { it.lon.toDouble() }.toFloat(),
                    maxLat = points.maxOf { it.lat.toDouble() }.toFloat(),
                )
                polities += HistoricalPolity(
                    id = sysId,
                    nameZh = name,
                    nameEn = properties.optString("nameEn"),
                    startYear = firstEventYear,
                    endYear = lastEventYear,
                    capital = "",
                    dynastyId = id,
                    color = color,
                    chgisRegions = listOf(
                        PolityRegionRef(
                            sysId = sysId,
                            nameZh = name,
                            typeCh = properties.optString("confidence")
                                .ifBlank { properties.optString("temporalStatus") }
                                .ifBlank { "疆域" },
                            beginYear = firstEventYear,
                            endYear = lastEventYear,
                        ),
                    ),
                    note = properties.optString("note")
                        .ifBlank { properties.optString("noteZh") }
                        .ifBlank { properties.optString("historicalBasis") },
                )
            }
        }
        return TerritoryFrameData(
            polities = polities.sortedWith(compareBy<HistoricalPolity> { it.startYear }.thenBy { it.nameZh }),
            regions = regions,
            worldRegions = worldRegions,
        )
    }

    private fun parseWorldMapFrames(index: JSONObject): List<WorldMapFrame> {
        val frames = index.getJSONArray("frames")
        return List(frames.length()) { frameIndex ->
            val frame = frames.getJSONObject(frameIndex)
            val snapshotYear = frame.getInt("snapshotYear")
            val geoJson = readObject(frame.getString("path"))
            WorldMapFrame(
                snapshotYear = snapshotYear,
                eventYears = listOf(snapshotYear),
                regions = parseWorldMapRegions(geoJson, snapshotYear),
            )
        }.sortedBy { it.snapshotYear }
    }

    private fun parseWorldMapRegions(geoJson: JSONObject, snapshotYear: Int): List<WorldMapRegion> {
        val features = geoJson.getJSONArray("features")
        val regions = mutableListOf<WorldMapRegion>()
        for (index in 0 until features.length()) {
            val feature = features.getJSONObject(index)
            val properties = feature.optJSONObject("properties") ?: continue
            if (properties.isChinaWorldPolity()) continue
            val rings = extractPolygonRings(feature.optJSONObject("geometry"), maxPoints = 100)
            if (rings.isEmpty()) continue
            val points = rings.flatten()
            val id = properties.optString("id").ifBlank { "world_${snapshotYear}_$index" }
            regions += WorldMapRegion(
                id = id,
                name = properties.optString("nameZh")
                    .ifBlank { properties.optString("nameEn") }
                    .ifBlank { id },
                color = properties.optString("color", "#7F8EA3"),
                rings = rings,
                minLon = points.minOf { it.lon.toDouble() }.toFloat(),
                minLat = points.minOf { it.lat.toDouble() }.toFloat(),
                maxLon = points.maxOf { it.lon.toDouble() }.toFloat(),
                maxLat = points.maxOf { it.lat.toDouble() }.toFloat(),
            )
        }
        return regions
    }

    private fun parseBaseMap(): BaseMapData =
        BaseMapData(
            land = parseBaseLines("basemap/ne_land.geojson", maxLines = 80, maxPoints = 220),
            ocean = parseBaseLines("basemap/ne_ocean.geojson", maxLines = 80, maxPoints = 220),
            lakes = parseBaseLines("basemap/ne_lakes.geojson", maxLines = 240, maxPoints = 80),
            rivers = parseBaseLines("basemap/ne_rivers.geojson", maxLines = 360, maxPoints = 80),
            coastline = parseBaseLines("basemap/ne_coastline.geojson", maxLines = 360, maxPoints = 100),
            countries = parseBaseRegions("basemap/ne_50m_admin_0_countries.geojson", maxRegions = 260, maxPoints = 80, excludeAdm0A3 = "CHN"),
            provinces = parseBaseRegions("basemap/ne_50m_admin_1_states_provinces.geojson", maxRegions = 80, maxPoints = 80, includeAdm0A3 = "CHN"),
        )

    private fun parseProvinceBaseMap(): BaseMapData =
        BaseMapData(
            land = emptyList(),
            ocean = emptyList(),
            lakes = emptyList(),
            rivers = emptyList(),
            coastline = parseBaseLines("basemap/ne_50m_admin_0_countries.geojson", maxLines = 260, maxPoints = 80),
            countries = parseBaseRegions("basemap/ne_50m_admin_0_countries.geojson", maxRegions = 260, maxPoints = 80, excludeAdm0A3 = "CHN"),
            provinces = parseBaseRegions("basemap/ne_50m_admin_1_states_provinces.geojson", maxRegions = 80, maxPoints = 80, includeAdm0A3 = "CHN"),
        )

    private fun parseBaseRegions(
        fileName: String,
        maxRegions: Int,
        maxPoints: Int,
        includeAdm0A3: String? = null,
        excludeAdm0A3: String? = null,
    ): List<BaseMapRegion> {
        val features = readObject(fileName).getJSONArray("features")
        val regions = mutableListOf<BaseMapRegion>()
        for (index in 0 until features.length()) {
            if (regions.size >= maxRegions) break
            val feature = features.getJSONObject(index)
            val properties = feature.optJSONObject("properties")
            val adm0A3 = properties?.optString("adm0_a3").orEmpty()
                .ifBlank { properties?.optString("ADM0_A3").orEmpty() }
            if (includeAdm0A3 != null && adm0A3 != includeAdm0A3) continue
            if (excludeAdm0A3 != null && adm0A3 == excludeAdm0A3) continue
            val name = properties?.optString("name_zh").orEmpty()
                .ifBlank { properties?.optString("NAME_ZH").orEmpty() }
                .ifBlank { properties?.optString("NAME_HZ").orEmpty() }
                .ifBlank { properties?.optString("NAME_CH").orEmpty() }
                .ifBlank { properties?.optString("name_en").orEmpty() }
                .ifBlank { properties?.optString("NAME_EN").orEmpty() }
                .ifBlank { properties?.optString("name").orEmpty() }
                .ifBlank { properties?.optString("NAME").orEmpty() }
                .ifBlank { properties?.optString("NAME_PY").orEmpty() }
                .fixMojibakeChinese()
            val rings = extractPolygonRings(feature.optJSONObject("geometry"), maxPoints = maxPoints)
            if (rings.isNotEmpty()) {
                regions += BaseMapRegion(name = name, rings = rings)
            }
        }
        return regions
    }

    private fun parseBaseLines(fileName: String, maxLines: Int, maxPoints: Int): List<List<GeoPoint>> {
        val features = readObject(fileName).getJSONArray("features")
        val lines = mutableListOf<List<GeoPoint>>()
        for (index in 0 until features.length()) {
            if (lines.size >= maxLines) break
            lines += extractLines(features.getJSONObject(index).optJSONObject("geometry"), maxPoints)
        }
        return lines.take(maxLines)
    }

    private fun extractPolygonRings(geometry: JSONObject?, maxPoints: Int): List<List<GeoPoint>> {
        if (geometry == null) return emptyList()
        val type = geometry.optString("type")
        val coordinates = geometry.optJSONArray("coordinates") ?: return emptyList()
        val rings = mutableListOf<List<GeoPoint>>()
        when (type) {
            "Polygon" -> coordinates.optJSONArray(0)?.let { rings += samplePoints(it, maxPoints) }
            "MultiPolygon" -> {
                for (polyIndex in 0 until coordinates.length()) {
                    coordinates.optJSONArray(polyIndex)
                        ?.optJSONArray(0)
                        ?.let { rings += samplePoints(it, maxPoints) }
                }
            }
        }
        return rings.filter { it.size >= 3 }
    }

    private fun extractLines(geometry: JSONObject?, maxPoints: Int): List<List<GeoPoint>> {
        if (geometry == null) return emptyList()
        val type = geometry.optString("type")
        val coordinates = geometry.optJSONArray("coordinates") ?: return emptyList()
        val lines = mutableListOf<List<GeoPoint>>()
        when (type) {
            "LineString" -> lines += samplePoints(coordinates, maxPoints)
            "MultiLineString" -> for (i in 0 until coordinates.length()) {
                coordinates.optJSONArray(i)?.let { lines += samplePoints(it, maxPoints) }
            }
            "Polygon" -> coordinates.optJSONArray(0)?.let { lines += samplePoints(it, maxPoints) }
            "MultiPolygon" -> for (i in 0 until coordinates.length()) {
                coordinates.optJSONArray(i)?.optJSONArray(0)?.let { lines += samplePoints(it, maxPoints) }
            }
        }
        return lines.filter { it.size >= 2 }
    }

    private fun samplePoints(array: JSONArray, maxPoints: Int): List<GeoPoint> {
        if (array.length() == 0) return emptyList()
        val step = maxOf(1, array.length() / maxPoints)
        val points = mutableListOf<GeoPoint>()
        var index = 0
        while (index < array.length()) {
            array.optJSONArray(index)?.toGeoPoint()?.let { points += it }
            index += step
        }
        array.optJSONArray(array.length() - 1)?.toGeoPoint()?.let { last ->
            if (points.lastOrNull() != last) points += last
        }
        return points
    }
}

private fun JSONObject.getStringArray(name: String): List<String> = getJSONArray(name).toStringList()

private data class TerritoryMapParseResult(
    val polities: List<HistoricalPolity>,
    val regions: List<MapRegion>,
    val worldFrames: List<WorldMapFrame> = emptyList(),
)

private data class TerritoryAccumulator(
    val baseId: String,
    val nameZh: String,
    val nameEn: String,
    val color: String,
    val confidence: String,
    val note: String,
    val rings: MutableList<List<GeoPoint>> = mutableListOf(),
)

private fun JSONArray.toStringList(): List<String> = List(length()) { index -> getString(index) }

private fun JSONArray.toIntList(): List<Int> = List(length()) { index -> getInt(index) }

private fun JSONArray.toTimelinePeriods(): List<TimelinePeriod> =
    List(length()) { index ->
        getJSONObject(index).run {
            TimelinePeriod(
                id = getString("id"),
                nameZh = getString("nameZh"),
                startYear = getInt("startYear"),
                endYear = getInt("endYear"),
            )
        }
    }

private val TimelinePeriod.durationYears: Int
    get() = (endYear - startYear).coerceAtLeast(1)

private fun JSONArray.toPolityRegionRefs(): List<PolityRegionRef> =
    List(length()) { index ->
        getJSONObject(index).run {
            PolityRegionRef(
                sysId = getString("sysId"),
                nameZh = optString("nameCh"),
                typeCh = optString("typeCh"),
                beginYear = optInt("begYr", -9999),
                endYear = optInt("endYr", 9999),
            )
        }
    }

private fun JSONArray.toPointRings(): List<List<GeoPoint>> =
    List(length()) { index ->
        val ring = getJSONArray(index)
        List(ring.length()) { pointIndex ->
            val point = ring.getJSONArray(pointIndex)
            GeoPoint(point.getDouble(0).toFloat(), point.getDouble(1).toFloat())
        }
    }

private fun JSONObject.optNullableInt(name: String): Int? =
    if (has(name) && !isNull(name)) optInt(name) else null

private fun String.fixMojibakeChinese(): String {
    if (!contains('å') && !contains('ç') && !contains('è') && !contains('é')) return this
    return runCatching {
        toByteArray(Charsets.ISO_8859_1).toString(Charsets.UTF_8)
    }.getOrDefault(this)
}

private fun String.sanitizeTerritoryId(): String =
    map { char ->
        if (char.isLetterOrDigit() || char == '_' || char == '-') char else '_'
    }.joinToString("")

private fun String.toTerritoryAssetPath(directory: String): String {
    val fileName = substringAfterLast('/').substringAfterLast('\\')
    return if (contains('/')) "$directory/$fileName" else this
}

private fun JSONObject.isChinaWorldPolity(): Boolean {
    val id = optString("id").lowercase()
    val nameZh = optString("nameZh")
    val nameEn = optString("nameEn").lowercase()
    val sourceEntity = optString("sourceEntity").lowercase()
    val chinaNames = setOf("秦", "秦朝", "西汉", "汉朝", "晋朝", "北魏", "隋朝", "唐朝", "辽朝", "宋朝", "西夏", "明朝", "清朝")
    val chinaEnglishNames = listOf(
        "qin dynasty",
        "western han",
        "han",
        "jin",
        "jin empire",
        "toba wei",
        "sui empire",
        "tang empire",
        "liao",
        "song empire",
        "xixia",
        "ming empire",
        "ming chinese empire",
        "qing empire",
    )
    val chinaIdFragments = listOf(
        "-qin",
        "-xihan",
        "-han-",
        "-jin-",
        "-toba-wei-",
        "-sui-",
        "-tang-",
        "-liao-",
        "-song-",
        "-xixia-",
        "-ming-",
        "-qing-",
    )
    return nameZh in chinaNames ||
        chinaEnglishNames.any { nameEn == it || sourceEntity == it } ||
        chinaIdFragments.any { fragment -> id.contains(fragment) }
}

private fun JSONArray.toGeoPoint(): GeoPoint? {
    if (length() < 2) return null
    val lon = optDouble(0, Double.NaN)
    val lat = optDouble(1, Double.NaN)
    if (lon.isNaN() || lat.isNaN()) return null
    return GeoPoint(lon.toFloat(), lat.toFloat())
}

private data class RawTimelinePoint(
    val lon: Double,
    val lat: Double,
)

private data class RawTimelineGeoFeature(
    val name: String,
    val rings: List<List<RawTimelinePoint>>,
    val isPrimary: Boolean,
    val visualRole: String,
)

private fun JSONObject.toTimelineRawRings(): List<List<RawTimelinePoint>> =
    when (optString("type")) {
        "Polygon" -> coordinatesToTimelinePolygonRings(getJSONArray("coordinates"))
        "MultiPolygon" -> {
            val polygons = getJSONArray("coordinates")
            buildList {
                repeat(polygons.length()) { polygonIndex ->
                    addAll(coordinatesToTimelinePolygonRings(polygons.getJSONArray(polygonIndex)))
                }
            }
        }
        else -> emptyList()
    }

private fun coordinatesToTimelinePolygonRings(polygon: JSONArray): List<List<RawTimelinePoint>> =
    buildList {
        repeat(polygon.length()) { ringIndex ->
            val ring = polygon.getJSONArray(ringIndex)
            val points =
                List(ring.length()) { pointIndex ->
                    val point = ring.getJSONArray(pointIndex)
                    RawTimelinePoint(lon = point.getDouble(0), lat = point.getDouble(1))
                }
            if (points.size >= MinTimelineGeoPointsPerRing) add(points)
        }
    }

private const val MaxTimelineGeoPointsPerRing = 120
private const val MinTimelineGeoPointsPerRing = 3
private const val TimelineOutlinesAssetDir = "timeline_outlines"

private val ParallelTimelineColors =
    listOf(
        "#4D7896",
        "#8267A6",
        "#A06B45",
        "#647A4F",
    )
