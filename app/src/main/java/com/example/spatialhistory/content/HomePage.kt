package com.example.spatialhistory.content

import android.graphics.Color.parseColor
import android.graphics.Paint
import android.graphics.Typeface
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.exponentialDecay
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.LocalIndication
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.Orientation
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.draggable
import androidx.compose.foundation.gestures.rememberDraggableState
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.BlendMode
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.withTransform
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.graphics.nativeCanvas
import androidx.compose.ui.graphics.toArgb
import androidx.compose.ui.input.pointer.PointerEventType
import androidx.compose.ui.input.pointer.PointerInputChange
import androidx.compose.ui.input.pointer.changedToDownIgnoreConsumed
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.input.pointer.util.VelocityTracker
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import com.example.spatialhistory.data.BaseMapRegion
import com.example.spatialhistory.data.Dynasty
import com.example.spatialhistory.data.DynastyGeoRegion
import com.example.spatialhistory.data.FullDynasty
import com.example.spatialhistory.data.FullHistoryData
import com.example.spatialhistory.data.FullHistoryEvent
import com.example.spatialhistory.data.EventMapView
import com.example.spatialhistory.data.GeoPoint
import com.example.spatialhistory.data.GeoFeature
import com.example.spatialhistory.data.HistoricalFigure
import com.example.spatialhistory.data.HistoricalPolity
import com.example.spatialhistory.data.HistoryData
import com.example.spatialhistory.data.HistoryRepository
import com.example.spatialhistory.data.MapRegion
import com.example.spatialhistory.data.ResolvedRuler
import com.example.spatialhistory.data.TimelineGeoPoint
import com.example.spatialhistory.data.TerritoryFrameData
import com.example.spatialhistory.data.WorldMapRegion
import com.pico.spatial.core.ecs.TransformComponent
import com.pico.spatial.core.math.Vector3
import com.pico.spatial.ui.design.PicoTheme
import com.pico.spatial.ui.design.Text
import com.pico.spatial.ui.foundation.content.SpatialView
import com.pico.spatial.ui.foundation.haptic.controllerHapticFeedback
import com.pico.spatial.ui.foundation.hover.spatialHoverEffect
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt
import kotlin.math.sqrt
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch

@Composable
fun HomePage() {
    val context = LocalContext.current
    val density = LocalDensity.current
    val historyData by produceState<HomePageData?>(initialValue = null) {
        value = kotlinx.coroutines.withContext(Dispatchers.Default) {
            val repository = HistoryRepository(context)
            HomePageData(
                timeline = repository.load(),
                full = repository.loadFull(),
            )
        }
    }
    var activeDynastyId by rememberSaveable { mutableStateOf<String?>(null) }
    var selectedTimelineDynastyId by rememberSaveable { mutableStateOf<String?>("han") }
    var entryPromptDynastyId by rememberSaveable { mutableStateOf<String?>(null) }
    val timelineAttachmentSize = remember(density) {
        IntSize(
            width = with(density) { TimelinePanelWidthDp.dp.roundToPx() },
            height = with(density) { TimelinePanelHeightDp.dp.roundToPx() },
        )
    }
    val explorerAttachmentSize = remember(density) {
        IntSize(
            width = with(density) { StageWidthDp.dp.roundToPx() },
            height = with(density) { StageHeightDp.dp.roundToPx() },
        )
    }
    val data = historyData

    if (activeDynastyId == null) {
        SpatialView(
            modifier = Modifier.fillMaxSize(),
            initial = { content, attachments ->
                attachments.entity(id = TimelineAttachmentId)?.apply {
                    components[TransformComponent::class.java]?.apply {
                        setPosition(
                            Vector3(
                                TimelineAttachmentPositionX,
                                TimelineAttachmentPositionY,
                                TimelineAttachmentPositionZ,
                            ),
                        )
                        scaleVector = Vector3(TimelineAttachmentScaleX, TimelineAttachmentScaleY, 1f)
                    }
                    content.addEntity(this)
                }
            },
            attachments = {
                AttachmentPanel(id = TimelineAttachmentId, size = timelineAttachmentSize) {
                    if (data == null) {
                        LoadingTimelineView()
                    } else {
                        Box(modifier = Modifier.size(TimelinePanelWidthDp.dp, TimelinePanelHeightDp.dp)) {
                            StageTimeline(
                                dynasties = data.timeline.dynasties,
                                totalEvents = data.full.events.size,
                                totalEmperors = data.full.rulers.count { it.authorityType == "emperor" },
                                geoRegions = data.timeline.geoRegions,
                                selectedDynastyId = selectedTimelineDynastyId,
                                entryPromptDynastyId = entryPromptDynastyId,
                                onDynastySelected = { dynasty ->
                                    selectedTimelineDynastyId = dynasty.id
                                    entryPromptDynastyId = dynasty.id
                                },
                                onDynastyEnter = { dynasty -> activeDynastyId = data.timeline.dynasties.toEntryDynastyId(dynasty) },
                                onDynastyDismiss = { entryPromptDynastyId = null },
                            )
                        }
                    }
                }
            },
        )
    } else {
        SpatialView(
            modifier = Modifier.fillMaxSize(),
            initial = { content, attachments ->
                attachments.entity(id = EventExplorerAttachmentId)?.apply {
                    components[TransformComponent::class.java]
                        ?.setPosition(
                            Vector3(
                                EventExplorerAttachmentPositionX,
                                EventExplorerAttachmentPositionY,
                                EventExplorerAttachmentPositionZ,
                            ),
                        )
                        ?.setScaleVector(Vector3(2.65f, 2.65f, 2.65f))
                    content.addEntity(this)
                }
            },
            attachments = {
                AttachmentPanel(id = EventExplorerAttachmentId, size = explorerAttachmentSize) {
                    if (data == null) {
                        LoadingView()
                    } else {
                        EventExplorer(
                            data = data.full,
                            initialDynastyId = activeDynastyId,
                            onBackToTimeline = {
                                activeDynastyId = null
                                entryPromptDynastyId = null
                            },
                        )
                    }
                }
            },
        )
    }
}

private data class HomePageData(
    val timeline: HistoryData,
    val full: FullHistoryData,
)

private data class EventFigureDisplay(
    val figure: HistoricalFigure,
    val role: String,
)

private data class EventPolityDisplay(
    val polity: HistoricalPolity,
    val role: String,
)

@Composable
private fun LoadingTimelineView() {
    Box(
        modifier = Modifier.size(TimelinePanelWidthDp.dp, TimelinePanelHeightDp.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "正在载入历史时间轴",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.titleLarge,
        )
    }
}

@Composable
private fun LoadingView() {
    Box(
        modifier = Modifier.size(StageWidthDp.dp, StageHeightDp.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "正在载入历史事件与疆域数据",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.titleLarge,
        )
    }
}

@Composable
private fun DynastyEntryPrompt(
    dynasty: Dynasty,
    onEnter: () -> Unit,
    onDismiss: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier
            .height(TimelineEntryPromptHeightDp.dp)
            .clip(RoundedCornerShape(999.dp))
            .background(DeepMapSurface.copy(alpha = 0.82f))
            .padding(horizontal = 10.dp, vertical = 6.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = "进入${dynasty.nameZh}？",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodySmall,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f),
        )
        TextAction(text = "确定", onClick = onEnter)
        TextAction(text = "取消", onClick = onDismiss)
    }
}

@Composable
private fun TextAction(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    interactionSource: MutableInteractionSource = remember { MutableInteractionSource() },
) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(999.dp))
            .spatialHoverEffect()
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .background(LightSurface.copy(alpha = 0.12f))
            .padding(horizontal = 14.dp, vertical = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = text,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
        )
    }
}

@Composable
private fun EventExplorer(
    data: FullHistoryData,
    initialDynastyId: String?,
    onBackToTimeline: () -> Unit,
) {
    val context = LocalContext.current
    val repository = remember(context) { HistoryRepository(context) }
    val initialSelectedIndex = remember(initialDynastyId, data.events, data.dynasties) {
        initialDynastyId
            ?.let { dynastyId ->
                data.events.indexOfFirst { event -> event.primaryDynasty(data.dynasties)?.id == dynastyId }
                    .takeIf { it >= 0 }
            }
            ?: 0
    }
    var selectedIndex by remember(initialDynastyId, data.events) { mutableStateOf(initialSelectedIndex) }
    var selectedFigure by remember { mutableStateOf<HistoricalFigure?>(null) }
    var selectedRuler by remember { mutableStateOf<ResolvedRuler?>(null) }
    var selectedPolity by remember { mutableStateOf<EventPolityDisplay?>(null) }
    var isMapExpanded by rememberSaveable { mutableStateOf(false) }
    var isExplorerBackdropVisible by remember(initialDynastyId) { mutableStateOf(false) }
    val selectedEvent = data.events.getOrNull(selectedIndex) ?: return
    val year = selectedEvent.year
    val mapViews = remember(selectedEvent) { selectedEvent.availableMapViews() }
    var selectedMapViewId by rememberSaveable(selectedEvent.id) { mutableStateOf(mapViews.first().id) }
    val selectedMapView = mapViews.firstOrNull { it.id == selectedMapViewId } ?: mapViews.first()
    val mapYear = selectedMapView.year
    val selectedDynasty = remember(selectedEvent, data.dynasties) {
        selectedEvent.timelinePeriodId
            ?.let { periodId -> data.dynasties.firstOrNull { it.id == periodId } }
            ?: selectedEvent.primaryDynasty(data.dynasties)
    }
    val dynastyNames = remember(data.dynasties) { data.dynasties.associate { it.id to it.nameZh } }
    val figuresById = remember(data.figures) { data.figures.associateBy { it.id } }
    val politiesById = remember(data.polities) { data.polities.associateBy { it.id } }
    val rulers = remember(selectedEvent, data.rulers, data.polities, data.figures) {
        data.resolveEventRulers(selectedEvent)
    }
    val rulerFigureIds = remember(rulers) { rulers.mapNotNull { it.figureId }.toSet() }
    val eventFigures = remember(selectedEvent, figuresById, rulerFigureIds) {
        buildList {
            selectedEvent.participants
                .filterNot { it.figureId in rulerFigureIds }
                .forEach { participant ->
                participant.figureId?.let(figuresById::get)?.let { figure ->
                    add(EventFigureDisplay(figure = figure, role = participant.role))
                }
            }
            selectedEvent.relatedFigureIds
                .filterNot { figureId ->
                    figureId in rulerFigureIds || selectedEvent.participants.any { it.figureId == figureId }
                }
                .forEach { figureId ->
                    figuresById[figureId]?.let { figure -> add(EventFigureDisplay(figure = figure, role = "")) }
                }
        }
    }
    val eventPolities = remember(selectedEvent, politiesById) {
        if (selectedEvent.hasExplicitPolityRelations) {
            selectedEvent.polityRelations.mapNotNull { relation ->
                politiesById[relation.polityId]?.let { polity ->
                    EventPolityDisplay(polity = polity, role = relation.role)
                }
            }
        } else {
            emptyList()
        }
    }
    val territoryFrame by produceState<TerritoryFrameData?>(
        initialValue = null,
        mapYear,
        selectedMapView.frameId,
        data.territoryFrames,
    ) {
        value = null
        value = kotlinx.coroutines.withContext(Dispatchers.Default) {
            repository.loadTerritoryFrame(
                year = mapYear,
                frames = data.territoryFrames,
                preferredFrameId = selectedMapView.frameId,
                territoryPolityBindings = data.territoryPolityBindings,
            )
        }
    }
    val framePolities = territoryFrame?.polities.orEmpty()
    val activeRegions = remember(territoryFrame) {
        territoryFrame?.regions.orEmpty()
            .sortedWith(compareBy<MapRegion> { it.rank })
            .take(MaxVisibleRegions)
    }
    val politiesByRegion = remember(activeRegions, data.polities, framePolities, mapYear) {
        activeRegions.assignPolities(
            canonicalPolities = data.polities,
            fallbackPolities = framePolities,
            year = mapYear,
        )
    }
    val activeMapPolities = remember(activeRegions, politiesByRegion) {
        activeRegions.flatMap { politiesByRegion[it.sysId].orEmpty() }.distinctBy { it.id }
    }
    val polityColorById = remember(activeMapPolities) {
        activeMapPolities.assignMapColors()
    }
    val activeWorldRegions = territoryFrame?.worldRegions.orEmpty()

    Box(
        modifier = Modifier.size(StageWidthDp.dp, StageHeightDp.dp),
    ) {
        if (isExplorerBackdropVisible) {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .clip(RoundedCornerShape(30.dp))
                    .background(ExplorerBackdropSurface.copy(alpha = 0.94f)),
            )
        }
        Row(
            modifier = Modifier
                .align(Alignment.Center)
                .width((StageWidthDp - ExplorerContentHorizontalInsetDp * 2).dp)
                .height((StageHeightDp - ExplorerContentVerticalInsetDp * 2).dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.Top,
        ) {
            EventAxis(
                events = data.events,
                dynasties = data.dynasties,
                selectedIndex = selectedIndex,
                onSelectedIndexChange = {
                    selectedIndex = it
                    selectedFigure = null
                    selectedRuler = null
                    selectedPolity = null
                },
                modifier = Modifier.width(240.dp).fillMaxHeight(),
            )
            EventDetailPanel(
                event = selectedEvent,
                dynastyName = selectedDynasty?.nameZh.orEmpty(),
                polities = eventPolities,
                figures = eventFigures,
                onFigureSelected = { selectedFigure = it },
                onPolitySelected = { selectedPolity = it },
                modifier = Modifier.width(235.dp).fillMaxHeight(),
            )
            RulersPanel(
                year = year,
                rulers = rulers,
                onRulerSelected = { selectedRuler = it },
                modifier = Modifier.width(220.dp).fillMaxHeight(),
            )
            TerritoryMap(
                mapView = selectedMapView,
                mapViews = mapViews,
                selectedMapViewId = selectedMapViewId,
                onMapViewSelected = { selectedMapViewId = it },
                regions = activeRegions,
                worldRegions = activeWorldRegions,
                politiesByRegion = politiesByRegion,
                polityColorById = polityColorById,
                polities = activeMapPolities,
                baseMap = data.baseMap,
                onExpand = { isMapExpanded = !isMapExpanded },
                focusInitialBounds = true,
                modifier = Modifier.width(437.dp).fillMaxHeight(),
            )
        }
        Row(
            modifier = Modifier
                .align(Alignment.TopEnd)
                .padding(top = 8.dp, end = ExplorerContentHorizontalInsetDp.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            TextAction(
                text = if (isExplorerBackdropVisible) "隐藏底板" else "显示底板",
                onClick = { isExplorerBackdropVisible = !isExplorerBackdropVisible },
                modifier = Modifier.width(EventExplorerActionButtonWidthDp.dp),
            )
            TextAction(
                text = "返回时间轴",
                onClick = onBackToTimeline,
                modifier = Modifier.width(EventExplorerActionButtonWidthDp.dp),
            )
        }
        selectedFigure?.let { figure ->
            FigureDetailOverlay(
                figure = figure,
                dynastyName = dynastyNames[figure.dynastyId].orEmpty(),
                onClose = { selectedFigure = null },
                modifier = Modifier
                    .align(Alignment.Center)
                    .width(360.dp),
            )
        }
        selectedRuler?.let { ruler ->
            RulerDetailOverlay(
                ruler = ruler,
                onClose = { selectedRuler = null },
                modifier = Modifier
                    .align(Alignment.Center)
                    .width(360.dp),
            )
        }
        selectedPolity?.let { relation ->
            PolityDetailOverlay(
                polity = relation.polity,
                relationRole = relation.role,
                rulers = rulers.filter { it.polityId == relation.polity.id },
                onClose = { selectedPolity = null },
                modifier = Modifier
                    .align(Alignment.Center)
                    .width(360.dp),
            )
        }
        if (isMapExpanded) {
            ExpandedMapOverlay(
                mapView = selectedMapView,
                mapViews = mapViews,
                selectedMapViewId = selectedMapViewId,
                onMapViewSelected = { selectedMapViewId = it },
                regions = activeRegions,
                worldRegions = activeWorldRegions,
                politiesByRegion = politiesByRegion,
                polityColorById = polityColorById,
                polities = activeMapPolities,
                baseMap = data.baseMap,
                onClose = { isMapExpanded = false },
                modifier = Modifier
                    .align(Alignment.Center)
                    .width(1060.dp),
            )
        }
    }
}

@Composable
private fun StageTimeline(
    dynasties: List<Dynasty>,
    totalEvents: Int,
    totalEmperors: Int,
    geoRegions: Map<String, DynastyGeoRegion>,
    selectedDynastyId: String?,
    entryPromptDynastyId: String?,
    onDynastySelected: (Dynasty) -> Unit,
    onDynastyEnter: (Dynasty) -> Unit,
    onDynastyDismiss: () -> Unit,
) {
    val dragOffset = remember { Animatable(0f) }
    val decay = remember { exponentialDecay<Float>(frictionMultiplier = 1.35f) }
    val coroutineScope = rememberCoroutineScope()
    val timelineMetrics = remember(dynasties) { dynasties.toTimelineMetrics() }
    val density = LocalDensity.current
    val timelineOffset = dragOffset.value
    val dragBounds =
        remember(timelineMetrics) {
            val contentEnd = timelineMetrics.maxOfOrNull { it.endDp } ?: 0f
            val leftLimit = TimelinePanelWidthDp - TimelineVisibleBlankDp - TimelinePaddingDp - contentEnd
            val rightLimit = TimelineVisibleBlankDp - TimelinePaddingDp
            leftLimit..rightLimit
        }
    val selectedDynasty =
        remember(dynasties, selectedDynastyId) {
            dynasties.firstOrNull { it.id == selectedDynastyId } ?: dynasties.firstOrNull()
        }

    LaunchedEffect(dragBounds) {
        dragOffset.updateBounds(
            lowerBound = dragBounds.start,
            upperBound = dragBounds.endInclusive,
        )
        dragOffset.snapTo(dragOffset.value.coerceIn(dragBounds))
    }

    Box(
        modifier = Modifier
            .size(TimelinePanelWidthDp.dp, TimelinePanelHeightDp.dp)
            .pointerInput(timelineMetrics) {
                detectTapGestures { tap ->
                    val timelineX = with(density) { tap.x.toDp().value } - dragOffset.value - TimelinePaddingDp
                    val tapY = with(density) { tap.y.toDp().value }
                    timelineMetrics
                        .firstOrNull { metric -> metric.containsNode(timelineX, tapY) }
                        ?.let { onDynastySelected(it.dynasty) }
                }
            }
            .pointerInput(Unit) {
                var velocityTracker = VelocityTracker()
                detectDragGestures(
                    onDragStart = {
                        velocityTracker = VelocityTracker()
                        coroutineScope.launch { dragOffset.stop() }
                    },
                    onDragEnd = {
                        val velocityDpPerSecond =
                            with(density) { velocityTracker.calculateVelocity().x.toDp().value }
                        coroutineScope.launch {
                            dragOffset.animateDecay(
                                initialVelocity = velocityDpPerSecond,
                                animationSpec = decay,
                            )
                        }
                    },
                    onDragCancel = {
                        coroutineScope.launch { dragOffset.stop() }
                    },
                ) { change, dragAmount ->
                    change.consume()
                    velocityTracker.addPosition(change.uptimeMillis, change.position)
                    val dragAmountDp = with(density) { dragAmount.x.toDp().value }
                    coroutineScope.launch {
                        dragOffset.snapTo((dragOffset.value + dragAmountDp).coerceIn(dragBounds))
                    }
                }
            },
    ) {
        HomeIntro(
            dynastyCount = dynasties.count { !it.isParallelPolity },
            totalEvents = totalEvents,
            totalEmperors = totalEmperors,
            selectedDynasty = selectedDynasty,
            modifier =
                Modifier
                    .align(Alignment.TopStart)
                    .offset(x = 190.dp, y = 0.dp),
        )

        Canvas(modifier = Modifier.fillMaxSize()) {
            fun Float.dpToPx(): Float = with(density) { this@dpToPx.dp.toPx() }

            val nodeStartBase = (TimelinePaddingDp + timelineOffset).dpToPx()
            fun TimelineMetric.laneCenterY(): Float {
                return if (dynasty.isParallelPolity) {
                    TimelineParallelFirstTrackCenterDp.dpToPx() + (trackIndex - 1) * TimelineParallelTrackSpacingDp.dpToPx()
                } else {
                    TimelineMainTrackCenterDp.dpToPx()
                }
            }

            timelineMetrics.firstOrNull { it.dynasty.id == selectedDynasty?.id }?.let { metric ->
                val dynasty = metric.dynasty
                val segmentStart = nodeStartBase + metric.startDp.dpToPx()
                val width = (metric.endDp - metric.startDp).dpToPx()
                val accent = dynasty.accentColor.toComposeColor()
                val selected = dynasty.id == selectedDynastyId
                val mapWidth = minOf(width * 1.35f, TimelineMapMaxWidthDp.dpToPx()).coerceAtLeast(TimelineMapMinWidthDp.dpToPx())
                val mapHeight = TimelineMapHeightDp.dpToPx()
                val mapLeft = segmentStart + (width - mapWidth) / 2f
                val mapTop = TimelineMapTopDp.dpToPx()
                geoRegions[dynasty.id]?.let { region ->
                    drawDynastyGeoRegion(
                        region = region,
                        left = mapLeft,
                        top = mapTop,
                        width = mapWidth,
                        height = mapHeight,
                        fillColor = dynasty.themeColor.toComposeColor().copy(alpha = if (selected) 0.26f else 0.17f),
                        strokeColor = accent.copy(alpha = if (selected) 0.62f else 0.42f),
                    )
                } ?: drawGeoPlaceholder(
                    left = mapLeft,
                    top = mapTop,
                    width = mapWidth,
                    height = mapHeight,
                    color = accent,
                    selected = selected,
                )
            }

            timelineMetrics.forEach { metric ->
                val dynasty = metric.dynasty
                val segmentStart = nodeStartBase + metric.startDp.dpToPx()
                val width = (metric.endDp - metric.startDp).dpToPx()
                val segmentColor = dynasty.themeColor.toComposeColor()
                val accent = dynasty.accentColor.toComposeColor()
                val selected = dynasty.id == selectedDynastyId
                val height = metric.segmentHeightDp.dpToPx()
                val laneCenterY = metric.laneCenterY()
                val top = laneCenterY - height / 2f
                val cornerRadius = metric.cornerRadiusDp.dpToPx()

                drawRoundRect(
                    brush = Brush.horizontalGradient(
                        colors = listOf(
                            segmentColor.copy(alpha = if (selected) 0.58f else 0.38f),
                            accent.copy(alpha = if (selected) 0.68f else 0.46f),
                        ),
                        startX = segmentStart,
                        endX = segmentStart + width,
                    ),
                    topLeft = Offset(segmentStart, top),
                    size = Size(width, height),
                    cornerRadius = CornerRadius(cornerRadius, cornerRadius),
                )
            }

        }

        timelineMetrics.forEach { metric ->
            val dynasty = metric.dynasty
            val selected = dynasty.id == selectedDynastyId
            DynastyLabel(
                dynasty = dynasty,
                selected = selected,
                modifier =
                    Modifier
                        .offset(
                            x = (TimelinePaddingDp + timelineOffset + metric.startDp).dp,
                            y = metric.labelTopDp.dp,
                        )
                        .width((metric.endDp - metric.startDp).dp)
                        .height(metric.labelHeightDp.dp),
            )
        }
        timelineMetrics
            .firstOrNull { it.dynasty.id == entryPromptDynastyId }
            ?.let { metric ->
                val promptWidth = TimelineEntryPromptWidthDp
                val segmentStart = TimelinePaddingDp + timelineOffset + metric.startDp
                val segmentEnd = TimelinePaddingDp + timelineOffset + metric.endDp
                val x = (segmentStart + (segmentEnd - segmentStart - promptWidth) / 2f)
                    .coerceIn(8f, TimelinePanelWidthDp - promptWidth - 8f)
                val y = (metric.nodeCenterDp + metric.segmentHeightDp / 2f + 12f)
                    .coerceIn(58f, TimelinePanelHeightDp - TimelineEntryPromptHeightDp - 8f)
                DynastyEntryPrompt(
                    dynasty = metric.dynasty,
                    onEnter = { onDynastyEnter(metric.dynasty) },
                    onDismiss = onDynastyDismiss,
                    modifier = Modifier
                        .offset(x = x.dp, y = y.dp)
                        .width(promptWidth.dp),
                )
            }
    }
}

private fun androidx.compose.ui.graphics.drawscope.DrawScope.drawGeoPlaceholder(
    left: Float,
    top: Float,
    width: Float,
    height: Float,
    color: Color,
    selected: Boolean,
) {
    drawRoundRect(
        color = color.copy(alpha = if (selected) 0.12f else 0.07f),
        topLeft = Offset(left, top),
        size = Size(width, height),
        cornerRadius = CornerRadius(22f, 22f),
        style = Stroke(width = 2f),
    )
    val labelPaint =
        Paint(Paint.ANTI_ALIAS_FLAG).apply {
            this.color = TimelineMapPlaceholderLabelColor.toArgb()
            textAlign = Paint.Align.CENTER
            textSize = TimelineMapPlaceholderTextSizePx
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
            setShadowLayer(8f, 0f, 2f, Color.Black.copy(alpha = 0.64f).toArgb())
        }
    drawContext.canvas.nativeCanvas.drawText("地图待补", left + width / 2f, top + height / 2f, labelPaint)
}

private fun androidx.compose.ui.graphics.drawscope.DrawScope.drawDynastyGeoRegion(
    region: DynastyGeoRegion,
    left: Float,
    top: Float,
    width: Float,
    height: Float,
    fillColor: Color,
    strokeColor: Color,
) {
    val labeledFeatures = region.features.selectMapLabels(width)
    val labelTextSize = region.features.mapLabelTextSize(width)
    region.features.sortedBy { it.isPrimary }.forEach { feature ->
        val featureFillColor =
            if (feature.isPrimary) {
                fillColor.copy(alpha = (fillColor.alpha * 1.45f).coerceAtMost(0.42f))
            } else {
                fillColor.copy(alpha = fillColor.alpha * 0.48f)
            }
        val featureStrokeColor =
            if (feature.isPrimary) {
                strokeColor.copy(alpha = (strokeColor.alpha * 1.25f).coerceAtMost(0.9f))
            } else {
                strokeColor.copy(alpha = strokeColor.alpha * 0.48f)
            }
        val strokeWidth = if (feature.isPrimary) 3.4f else 1.45f
        feature.rings.forEach { ring ->
            if (ring.points.size < 3) return@forEach
            val path = Path()
            ring.points.forEachIndexed { index, point ->
                val x = left + point.x * width
                val y = top + point.y * height
                if (index == 0) {
                    path.moveTo(x, y)
                } else {
                    path.lineTo(x, y)
                }
            }
            path.close()
            drawPath(path = path, color = featureFillColor)
            drawPath(path = path, color = featureStrokeColor, style = Stroke(width = strokeWidth))
        }

        if (feature in labeledFeatures && feature.name.isNotBlank()) {
            val label = feature.visualLabel()
            val labelX = (left + label.x * width).coerceIn(left + 12f, left + width - 12f)
            val labelY = (top + label.y * height).coerceIn(top + 18f, top + height - 8f)
            val labelPaint =
                Paint(Paint.ANTI_ALIAS_FLAG).apply {
                    color = if (feature.isPrimary) TimelineMapPrimaryLabelColor.toArgb() else TimelineMapLabelColor.toArgb()
                    textAlign = Paint.Align.CENTER
                    textSize = if (feature.isPrimary) labelTextSize + 2f else labelTextSize
                    typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
                    setShadowLayer(
                        if (feature.isPrimary) 10f else 8f,
                        0f,
                        2f,
                        Color.Black.copy(alpha = if (feature.isPrimary) 0.86f else 0.72f).toArgb(),
                    )
                }
            drawContext.canvas.nativeCanvas.drawText(feature.name, labelX, labelY, labelPaint)
        }
    }
}

private fun List<GeoFeature>.selectMapLabels(mapWidthPx: Float): Set<GeoFeature> {
    if (size <= 3) return filter { it.name.isNotBlank() }.toSet()
    val maxLabels =
        when {
            mapWidthPx < 260f -> 2
            size <= 6 -> 4
            else -> 5
        }
    val minDistance =
        when {
            mapWidthPx < 260f -> 0.2f
            size <= 6 -> 0.15f
            else -> 0.12f
        }
    val selected = mutableListOf<GeoFeature>()
    filter { it.name.isNotBlank() }
        .sortedWith(
            compareByDescending<GeoFeature> { it.isPrimary }
                .thenByDescending { it.areaScore() },
        )
        .forEach { candidate ->
            val candidateLabel = candidate.visualLabel()
            val overlapsLabel =
                selected.any { selectedFeature ->
                    val selectedLabel = selectedFeature.visualLabel()
                    abs(candidateLabel.x - selectedLabel.x) < minDistance &&
                        abs(candidateLabel.y - selectedLabel.y) < minDistance
                }
            if (!overlapsLabel && selected.size < maxLabels) {
                selected += candidate
            }
        }
    return selected.toSet()
}

private fun List<GeoFeature>.mapLabelTextSize(mapWidthPx: Float): Float =
    when {
        mapWidthPx < 260f -> 15f
        size > 6 -> 16f
        size > 4 -> 18f
        else -> TimelineMapLabelTextSizePx
    }

private fun GeoFeature.areaScore(): Float =
    rings.maxOfOrNull { ring ->
        val minX = ring.points.minOfOrNull { it.x } ?: 0f
        val maxX = ring.points.maxOfOrNull { it.x } ?: 0f
        val minY = ring.points.minOfOrNull { it.y } ?: 0f
        val maxY = ring.points.maxOfOrNull { it.y } ?: 0f
        (maxX - minX) * (maxY - minY)
    } ?: 0f

private fun GeoFeature.visualLabel(): TimelineGeoPoint {
    val largestRing = rings.maxByOrNull { ring ->
        val minX = ring.points.minOfOrNull { it.x } ?: 0f
        val maxX = ring.points.maxOfOrNull { it.x } ?: 0f
        val minY = ring.points.minOfOrNull { it.y } ?: 0f
        val maxY = ring.points.maxOfOrNull { it.y } ?: 0f
        (maxX - minX) * (maxY - minY)
    } ?: return label
    val points = largestRing.points
    if (points.isEmpty()) return label
    val minX = points.minOf { it.x }
    val maxX = points.maxOf { it.x }
    val minY = points.minOf { it.y }
    val maxY = points.maxOf { it.y }
    return TimelineGeoPoint(
        x = ((minX + maxX) / 2f).coerceIn(0f, 1f),
        y = ((minY + maxY) / 2f).coerceIn(0f, 1f),
    )
}

@Composable
private fun HomeIntro(
    dynastyCount: Int,
    totalEvents: Int,
    totalEmperors: Int,
    selectedDynasty: Dynasty?,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier.width(760.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            text = "中国历史空间年表",
            color = Color(0xFFFFF1C6), // design-style: fixed-figma-color warm title on mixed background
            style = PicoTheme.typography.displaySmall,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = "$dynastyCount 个主朝代 · $totalEmperors 位帝王 · $totalEvents 个历史事件",
            color = Color(0xFFAEEBFF), // design-style: fixed-figma-color soft cyan metadata
            style = PicoTheme.typography.titleMedium,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        selectedDynasty?.let { dynasty ->
            val capitalText = dynasty.capitalCity.takeIf { it.isNotBlank() }?.let { " · 都城 $it" }.orEmpty()
            Text(
                text = "${dynasty.nameZh} ${dynasty.startYear.toYearLabel()}-${dynasty.endYear.toYearLabel()}$capitalText",
                color = Color(0xFFE7FFD8), // design-style: fixed-figma-color soft green selected info
                style = PicoTheme.typography.bodyLarge,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun DynastyLabel(
    dynasty: Dynasty,
    selected: Boolean,
    modifier: Modifier = Modifier,
) {
    val isParallelPolity = dynasty.isParallelPolity
    Column(
        modifier = modifier,
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center,
    ) {
        Text(
            text = dynasty.nameZh,
            color = PicoTheme.colorScheme.labelPrimaryLight,
            style =
                when {
                    isParallelPolity -> PicoTheme.typography.titleMedium
                    selected -> PicoTheme.typography.displaySmall
                    else -> PicoTheme.typography.titleLarge
                },
            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
            textAlign = TextAlign.Center,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = "${dynasty.startYear.toYearLabel()}-${dynasty.endYear.toYearLabel()}",
            color = PicoTheme.colorScheme.labelPrimaryLight.copy(alpha = if (selected) 0.96f else 0.78f),
            style = if (isParallelPolity) PicoTheme.typography.bodyMedium else PicoTheme.typography.titleMedium,
            textAlign = TextAlign.Center,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}


@Composable
private fun EventAxis(
    events: List<FullHistoryEvent>,
    dynasties: List<FullDynasty>,
    selectedIndex: Int,
    onSelectedIndexChange: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    val density = LocalDensity.current
    val scope = rememberCoroutineScope()
    val itemSpacingPx = with(density) { EventSpacingDp.dp.toPx() }
    val initialPosition = if (selectedIndex == 0) TimelineInitialTopOffsetSlots else selectedIndex.toFloat()
    val position = remember(events) { Animatable(initialPosition.coerceIn(0f, events.lastIndex.toFloat())) }
    val decay = remember { exponentialDecay<Float>(frictionMultiplier = 1.45f) }
    var hoveredIndex by remember { mutableStateOf<Int?>(null) }
    val dynastyJumpTargets = remember(events, dynasties) {
        dynasties.mapNotNull { dynasty ->
            val targetIndex = events.indexOfFirst { event -> event.primaryDynasty(dynasties)?.id == dynasty.id }
            if (targetIndex >= 0) DynastyJumpTarget(dynasty.id, dynasty.nameZh, targetIndex) else null
        }
    }
    val selectedDynastyId = remember(selectedIndex, events, dynasties) {
        events.getOrNull(selectedIndex)?.primaryDynasty(dynasties)?.id
    }

    LaunchedEffect(events) {
        position.updateBounds(0f, events.lastIndex.toFloat())
    }

    fun selectEvent(target: Int) {
        hoveredIndex = null
        scope.launch {
            position.stop()
            position.animateTo(target.toFloat(), tween(durationMillis = 180))
            onSelectedIndexChange(target)
        }
    }

    fun hitEventIndex(pointer: Offset, width: Int, height: Int): Int? {
        val target = (position.value + (pointer.y - height / 2f) / itemSpacingPx).roundToInt()
        if (target !in events.indices) return null
        val eventCenterY = height / 2f + (target - position.value) * itemSpacingPx
        val hitHalfHeight = with(density) { EventItemHitHeightDp.dp.toPx() } / 2f
        val minX = with(density) { (DynastyQuickIndexWidthDp + DynastyLabelWidthDp).dp.toPx() }
        return target.takeIf {
            pointer.x >= minX && pointer.x <= width && abs(pointer.y - eventCenterY) <= hitHalfHeight
        }
    }

    val highlightedIndex = hoveredIndex
    Box(
        modifier = modifier
            .pointerInput(events) {
                awaitPointerEventScope {
                    while (true) {
                        val event = awaitPointerEvent()
                        val pointer = event.changes.firstOrNull()
                        val target = pointer?.position?.let { hitEventIndex(it, size.width, size.height) }
                        when (event.type) {
                            PointerEventType.Enter,
                            PointerEventType.Move -> hoveredIndex = target
                            PointerEventType.Exit -> hoveredIndex = null
                            else -> Unit
                        }
                        if (pointer?.changedToDownIgnoreConsumed() == true && target != null) {
                            selectEvent(target)
                        }
                    }
                }
            }
            .draggable(
                orientation = Orientation.Vertical,
                state = rememberDraggableState { delta ->
                    hoveredIndex = null
                    scope.launch {
                        position.stop()
                        position.snapTo((position.value - delta / itemSpacingPx).coerceIn(0f, events.lastIndex.toFloat()))
                    }
                },
                onDragStopped = { velocity ->
                    hoveredIndex = null
                    scope.launch {
                        position.animateDecay(
                            initialVelocity = -velocity / itemSpacingPx,
                            animationSpec = decay,
                        )
                        val target = position.value.roundToInt().coerceIn(events.indices)
                        position.animateTo(target.toFloat(), tween(durationMillis = 220))
                        onSelectedIndexChange(target)
                    }
                },
            ),
    ) {
        val visibleEvents = events.mapIndexedNotNull { index, event ->
            val distance = index - position.value
            if (abs(distance) <= 7f) {
                VisibleEvent(
                    index = index,
                    event = event,
                    distance = distance,
                    dynasty = event.primaryDynasty(dynasties),
                )
            } else {
                null
            }
        }

        Canvas(modifier = Modifier.fillMaxSize()) {
            visibleEvents
                .sortedBy { it.index }
                .zipWithNext()
                .filter { (before, after) ->
                    before.dynasty?.id != null &&
                        after.dynasty?.id != null &&
                        before.dynasty.id != after.dynasty.id
                }
                .forEach { (before, after) ->
                    val y = size.height / 2f + ((before.distance + after.distance) / 2f) * itemSpacingPx
                    drawLine(
                        color = LightSurface.copy(alpha = 0.28f),
                        start = Offset(0f, y),
                        end = Offset(size.width, y),
                        strokeWidth = 1.4f,
                    )
                }
        }

        DynastyQuickIndex(
            targets = dynastyJumpTargets,
            selectedDynastyId = selectedDynastyId,
            onTargetSelected = { target -> selectEvent(target.index) },
            modifier = Modifier
                .align(Alignment.CenterStart)
                .width(DynastyQuickIndexWidthDp.dp)
                .fillMaxHeight(),
        )

        val dynastyLabels = visibleEvents
            .filter { it.dynasty != null }
            .groupBy { it.dynasty!!.id }
            .values
            .map { group ->
                val dynasty = group.first().dynasty!!
                VisibleDynastyLabel(
                    name = dynasty.nameZh,
                    offsetY = group.map { it.distance }.average().toFloat() * itemSpacingPx,
                )
            }

        dynastyLabels.forEach { label ->
            DynastyMarker(
                name = label.name,
                modifier = Modifier
                    .align(Alignment.CenterStart)
                    .padding(start = DynastyQuickIndexWidthDp.dp)
                    .width(DynastyLabelWidthDp.dp)
                    .graphicsLayer {
                        translationY = label.offsetY
                    },
            )
        }

        visibleEvents.forEach { visible ->
            EventAxisItem(
                event = visible.event,
                selected = visible.index == selectedIndex,
                highlighted = visible.index == highlightedIndex,
                modifier = Modifier
                    .padding(start = (DynastyQuickIndexWidthDp + DynastyLabelWidthDp).dp)
                    .graphicsLayer {
                        translationY = visible.distance * itemSpacingPx
                        alpha = (1f - abs(visible.distance) * 0.10f).coerceIn(0.20f, 1f)
                        scaleX = if (visible.index == highlightedIndex) 1f else 0.96f
                        scaleY = if (visible.index == highlightedIndex) 1f else 0.96f
                    }
                    .align(Alignment.CenterStart)
                    .fillMaxWidth(),
            )
        }
    }
}

@Composable
private fun DynastyQuickIndex(
    targets: List<DynastyJumpTarget>,
    selectedDynastyId: String?,
    onTargetSelected: (DynastyJumpTarget) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier.padding(vertical = 10.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.SpaceEvenly,
    ) {
        targets.forEach { target ->
            DynastyQuickIndexItem(
                label = target.name.toDynastyIndexLabel(),
                selected = target.id == selectedDynastyId,
                onClick = { onTargetSelected(target) },
            )
        }
    }
}

@Composable
private fun DynastyQuickIndexItem(
    label: String,
    selected: Boolean,
    onClick: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = Modifier
            .size(width = 22.dp, height = 25.dp)
            .clip(RoundedCornerShape(7.dp))
            .spatialHoverEffect()
            .background(if (selected) WarmAccent.copy(alpha = 0.26f) else LightSurface.copy(alpha = 0.06f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = label,
            color = if (selected) SpatialTextPrimary else SpatialTextTertiary,
            style = PicoTheme.typography.bodySmall,
            fontWeight = if (selected) FontWeight.Bold else FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Clip,
        )
    }
}

@Composable
private fun DynastyMarker(name: String, modifier: Modifier = Modifier) {
    if (name.length <= 1) {
        Text(
            text = name,
            color = WarmAccent.copy(alpha = 0.88f),
            style = PicoTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
            modifier = modifier,
        )
    } else {
        Column(
            modifier = modifier,
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            name.forEach { char ->
                Text(
                    text = char.toString(),
                    color = WarmAccent.copy(alpha = 0.88f),
                    style = PicoTheme.typography.bodySmall,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                )
            }
        }
    }
}

@Composable
private fun EventAxisItem(
    event: FullHistoryEvent,
    selected: Boolean,
    highlighted: Boolean,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier
            .height(EventItemHitHeightDp.dp)
            .clip(RoundedCornerShape(18.dp))
            .spatialHoverEffect()
            .background(
                when {
                    highlighted -> WarmAccent.copy(alpha = 0.14f)
                    selected -> LightSurface.copy(alpha = 0.07f)
                    else -> Color.Transparent
                },
            )
            .padding(vertical = 5.dp, horizontal = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        Text(
            text = "${event.year.toHistoryYearShort()}年",
            color = if (selected || highlighted) WarmAccent else SpatialTextTertiary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            modifier = Modifier.width(48.dp),
        )
        EventTypeBadge(type = event.type, emphasized = selected || highlighted)
        Column(modifier = Modifier.weight(1f)) {
            Text(
                text = event.nameZh,
                color = if (selected || highlighted) SpatialTextPrimary else SpatialTextSecondary,
                style = PicoTheme.typography.bodySmall,
                fontWeight = if (selected || highlighted) FontWeight.SemiBold else FontWeight.Normal,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            if (event.endYear != null) {
                Text(
                    text = "至 ${event.endYear.toHistoryYearShort()}",
                    color = SpatialTextTertiary,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 1,
                )
            }
        }
    }
}

@Composable
private fun EventTypeBadge(type: String, emphasized: Boolean) {
    val spec = remember(type) { type.toEventTypeSpec() }
    Box(
        modifier = Modifier
            .size(width = 28.dp, height = 22.dp)
            .clip(RoundedCornerShape(8.dp))
            .background(spec.color.copy(alpha = if (emphasized) 0.28f else 0.16f)),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = spec.label,
            color = if (emphasized) SpatialTextPrimary else spec.color,
            style = PicoTheme.typography.bodySmall,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
        )
    }
}

@Composable
private fun RulersPanel(
    year: Int,
    rulers: List<ResolvedRuler>,
    onRulerSelected: (ResolvedRuler) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier) {
        SectionTitle(title = "关键统治者与领袖", meta = year.toHistoryYear())
        Spacer(modifier = Modifier.height(10.dp))
        if (rulers.isEmpty()) {
            EmptyText("当前年份暂无统治者数据")
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxHeight(),
                verticalArrangement = Arrangement.spacedBy(12.dp),
                contentPadding = PaddingValues(bottom = 12.dp),
            ) {
                items(rulers, key = { it.id }) { ruler ->
                    RulerBlock(
                        ruler = ruler,
                        onClick = { onRulerSelected(ruler) },
                    )
                }
            }
        }
    }
}

@Composable
private fun RulerBlock(
    ruler: ResolvedRuler,
    onClick: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .spatialHoverEffect()
            .background(LightSurface.copy(alpha = 0.10f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp),
    ) {
        Text(
            text = listOf(ruler.polityNameZh, ruler.nameZh, ruler.titleZh).filter { it.isNotBlank() }.joinToString(" · "),
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            fontWeight = FontWeight.SemiBold,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = listOf(
                "${ruler.startYear.toHistoryYearShort()} - ${ruler.endYear.toHistoryYearShort()}",
                ruler.authorityType.toAuthorityTypeLabel(),
                ruler.capital.takeIf { it.isNotBlank() }?.let { "中心 $it" }.orEmpty(),
            ).filter { it.isNotBlank() }.joinToString(" · "),
            color = WarmAccent,
            style = PicoTheme.typography.bodySmall,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        ruler.eventRole?.let { eventRole ->
            Text(
                text = "事件身份：$eventRole",
                color = MintAccent,
                style = PicoTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Text(
            text = ruler.shortDesc,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 7,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun TerritoryMap(
    mapView: EventMapView,
    mapViews: List<EventMapView>,
    selectedMapViewId: String,
    onMapViewSelected: (String) -> Unit,
    regions: List<MapRegion>,
    worldRegions: List<WorldMapRegion>,
    politiesByRegion: Map<String, List<HistoricalPolity>>,
    polityColorById: Map<String, Color>,
    polities: List<HistoricalPolity>,
    baseMap: com.example.spatialhistory.data.BaseMapData,
    onExpand: () -> Unit,
    mapHeight: Dp = 632.dp,
    showExpandButton: Boolean = true,
    showHeader: Boolean = true,
    enableMapGestures: Boolean = false,
    includeBaseMapInBounds: Boolean = false,
    focusInitialBounds: Boolean = false,
    focusTarget: MapFocusTarget? = null,
    showWorldLegend: Boolean = false,
    modifier: Modifier = Modifier,
) {
    var selectedRegion by remember(regions, politiesByRegion) { mutableStateOf<MapRegion?>(null) }
    var selectedWorldRegion by remember(worldRegions) { mutableStateOf<WorldMapRegion?>(null) }
    var selectedRegionAnchor by remember(regions) { mutableStateOf<Offset?>(null) }
    var selectedWorldAnchor by remember(worldRegions) { mutableStateOf<Offset?>(null) }
    var showSourceInfo by rememberSaveable { mutableStateOf(false) }
    val focusBounds = remember(regions) { regions.toMapBounds() }
    val baseMapPaths = remember(baseMap) { baseMap.modernPaths() }
    val bounds = remember(regions, worldRegions, baseMap, includeBaseMapInBounds) {
        regions.toMapBounds(
            baseRegions = if (includeBaseMapInBounds) {
                baseMap.viewportReference?.let { listOf(it) } ?: (baseMap.countries + baseMap.provinces)
            } else emptyList(),
            worldRegions = if (includeBaseMapInBounds) worldRegions else emptyList(),
        )
    }
    val worldColorById = remember(worldRegions) { worldRegions.assignWorldMapColors() }
    var pressedRegion by remember(regions, politiesByRegion) { mutableStateOf<MapRegion?>(null) }
    var pressedWorldRegion by remember(worldRegions) { mutableStateOf<WorldMapRegion?>(null) }
    var mapZoom by remember(regions) { mutableStateOf(1f) }
    var mapPan by remember(regions) { mutableStateOf(Offset.Zero) }
    var initialMapZoom by remember(regions) { mutableStateOf(1f) }
    var mapSize by remember { mutableStateOf(IntSize.Zero) }
    val minMapZoom = if (enableMapGestures) 0.72f else 1f
    LaunchedEffect(bounds, focusBounds, focusInitialBounds, mapSize) {
        if (mapSize.width > 0 && mapSize.height > 0) {
            val camera = if (focusInitialBounds) {
                bounds.focusCamera(focusBounds, mapSize.width.toFloat(), mapSize.height.toFloat())
            } else {
                MapCamera(zoom = 1f, pan = Offset.Zero)
            }
            initialMapZoom = camera.zoom
            mapZoom = camera.zoom
            mapPan = camera.pan
        }
    }
    LaunchedEffect(focusTarget, bounds, mapSize) {
        val target = focusTarget ?: return@LaunchedEffect
        if (mapSize.width <= 0 || mapSize.height <= 0) return@LaunchedEffect
        val targetRegions = when (target.kind) {
            MapFocusKind.CanonicalPolity -> regions.filter { region ->
                region.representsPolity(target.id, politiesByRegion)
            }
            MapFocusKind.ChinesePolity -> regions.filter { it.sysId == target.id }
            MapFocusKind.WorldPolity -> emptyList()
        }
        val targetRegion = targetRegions.maxByOrNull { (it.maxLon - it.minLon) * (it.maxLat - it.minLat) }
        val targetWorldRegion = worldRegions.firstOrNull { target.kind == MapFocusKind.WorldPolity && it.id == target.id }
        val targetBounds = when {
            targetRegions.isNotEmpty() -> targetRegions.toMapBounds()
            targetWorldRegion != null -> targetWorldRegion.toBounds()
            else -> return@LaunchedEffect
        }
        val isWorldTarget = targetWorldRegion != null
        val camera = bounds.focusCamera(
            focus = targetBounds,
            width = mapSize.width.toFloat(),
            height = mapSize.height.toFloat(),
            zoomScale = if (isWorldTarget) 0.78f else 0.62f,
            minZoom = minMapZoom,
            maxZoom = if (isWorldTarget) 7.5f else max(3.4f, initialMapZoom * 2.2f),
        )
        mapZoom = camera.zoom
        mapPan = camera.pan
        if (targetRegion != null) {
            selectedRegion = targetRegion
            selectedRegionAnchor = bounds.projectToScreen(targetRegion.labelPoint(), mapSize.width.toFloat(), mapSize.height.toFloat(), camera.zoom, camera.pan)
            selectedWorldRegion = null
            selectedWorldAnchor = null
        }
        if (targetWorldRegion != null) {
            selectedWorldRegion = targetWorldRegion
            selectedWorldAnchor = bounds.projectToScreen(targetWorldRegion.labelPoint(), mapSize.width.toFloat(), mapSize.height.toFloat(), camera.zoom, camera.pan)
            selectedRegion = null
            selectedRegionAnchor = null
        }
    }
    Column(modifier = modifier) {
        if (showHeader) {
            SectionTitle(
                title = "疆域地图",
                meta = listOf(mapView.label, mapView.year.toHistoryYear(), "${polities.size} 个政权", "${regions.size} 区域").joinToString(" · "),
            )
            if (mapViews.size > 1) {
                Spacer(modifier = Modifier.height(8.dp))
                MapViewSelector(
                    mapViews = mapViews,
                    selectedMapViewId = selectedMapViewId,
                    onMapViewSelected = onMapViewSelected,
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            Spacer(modifier = Modifier.height(10.dp))
        }
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(mapHeight)
                .clip(RoundedCornerShape(14.dp))
                .background(MapCanvasSurface.copy(alpha = 0.90f))
                .onSizeChanged { mapSize = it }
                .pointerInput(regions, worldRegions, bounds, enableMapGestures, initialMapZoom, minMapZoom) {
                    awaitPointerEventScope {
                        var lastGestureCentroid: Offset? = null
                        var lastGestureDistance: Float? = null
                        var lastSinglePosition: Offset? = null
                        var singleDragDistance = 0f
                        var isSingleDragging = false
                        while (true) {
                            val event = awaitPointerEvent()
                            val pointer = event.changes.firstOrNull() ?: continue
                            val pressedPointers = event.changes.filter { it.pressed }
                            if (enableMapGestures && pressedPointers.size >= 2) {
                                val centroid = pressedPointers.centroid()
                                val distance = pressedPointers.averageDistanceTo(centroid)
                                val previousCentroid = lastGestureCentroid
                                val previousDistance = lastGestureDistance
                                if (previousCentroid != null && previousDistance != null && previousDistance > 1f && distance > 1f) {
                                    val zoomChange = distance / previousDistance
                                    val nextZoom = (mapZoom * zoomChange).coerceIn(minMapZoom, max(6f, initialMapZoom * 4f))
                                    val zoomRatio = nextZoom / mapZoom.coerceAtLeast(0.1f)
                                    val center = Offset(size.width / 2f, size.height / 2f)
                                    val focal = previousCentroid - center
                                    val centroidDelta = centroid - previousCentroid
                                    mapZoom = nextZoom
                                    mapPan = Offset(
                                        x = focal.x - (focal.x - mapPan.x) * zoomRatio + centroidDelta.x,
                                        y = focal.y - (focal.y - mapPan.y) * zoomRatio + centroidDelta.y,
                                    )
                                }
                                lastGestureCentroid = centroid
                                lastGestureDistance = distance
                                pressedRegion = null
                                pressedWorldRegion = null
                                event.changes.forEach { it.consume() }
                                continue
                            }
                            lastGestureCentroid = null
                            lastGestureDistance = null
                            if (enableMapGestures && pressedPointers.size == 1) {
                                val singlePointer = pressedPointers.first()
                                val previousPosition = lastSinglePosition
                                if (singlePointer.changedToDownIgnoreConsumed() || previousPosition == null) {
                                    lastSinglePosition = singlePointer.position
                                    singleDragDistance = 0f
                                    isSingleDragging = false
                                    val hit = hitMapRegion(singlePointer.position, size.width, size.height, bounds, regions, mapZoom, mapPan)
                                    pressedRegion = hit
                                    pressedWorldRegion = if (hit == null) hitWorldMapRegion(singlePointer.position, size.width, size.height, bounds, worldRegions, mapZoom, mapPan) else null
                                    continue
                                }
                                val delta = singlePointer.position - previousPosition
                                singleDragDistance += delta.distance()
                                if (isSingleDragging || singleDragDistance > 4f) {
                                    isSingleDragging = true
                                    mapPan += delta
                                    pressedRegion = null
                                    pressedWorldRegion = null
                                    singlePointer.consume()
                                } else {
                                    val hit = hitMapRegion(singlePointer.position, size.width, size.height, bounds, regions, mapZoom, mapPan)
                                    pressedRegion = hit
                                    pressedWorldRegion = if (hit == null) hitWorldMapRegion(singlePointer.position, size.width, size.height, bounds, worldRegions, mapZoom, mapPan) else null
                                }
                                lastSinglePosition = singlePointer.position
                                continue
                            }
                            if (enableMapGestures && pressedPointers.isEmpty()) {
                                val tapPosition = lastSinglePosition
                                if (tapPosition != null && !isSingleDragging) {
                                    val region = hitMapRegion(tapPosition, size.width, size.height, bounds, regions, mapZoom, mapPan)
                                    val worldRegion = if (region == null) hitWorldMapRegion(tapPosition, size.width, size.height, bounds, worldRegions, mapZoom, mapPan) else null
                                    if (region != null && selectedRegion?.sysId == region.sysId) {
                                        selectedRegion = null
                                        selectedRegionAnchor = null
                                    } else {
                                        selectedRegion = region
                                        selectedRegionAnchor = region?.let { tapPosition }
                                    }
                                    if (worldRegion != null && selectedWorldRegion?.id == worldRegion.id) {
                                        selectedWorldRegion = null
                                        selectedWorldAnchor = null
                                    } else {
                                        selectedWorldRegion = worldRegion
                                        selectedWorldAnchor = worldRegion?.let { tapPosition }
                                    }
                                    pressedRegion = region
                                    pressedWorldRegion = worldRegion
                                } else {
                                    pressedRegion = null
                                    pressedWorldRegion = null
                                }
                                lastSinglePosition = null
                                singleDragDistance = 0f
                                isSingleDragging = false
                                continue
                            }
                            val region = hitMapRegion(pointer.position, size.width, size.height, bounds, regions, mapZoom, mapPan)
                            val worldRegion = if (region == null) hitWorldMapRegion(pointer.position, size.width, size.height, bounds, worldRegions, mapZoom, mapPan) else null
                            when (event.type) {
                                PointerEventType.Move,
                                PointerEventType.Enter -> {
                                    pressedRegion = region
                                    pressedWorldRegion = worldRegion
                                }
                                PointerEventType.Exit -> {
                                    pressedRegion = null
                                    pressedWorldRegion = null
                                }
                                else -> Unit
                            }
                            if (pointer.changedToDownIgnoreConsumed()) {
                                if (region != null && selectedRegion?.sysId == region.sysId) {
                                    selectedRegion = null
                                    selectedRegionAnchor = null
                                } else {
                                    selectedRegion = region
                                    selectedRegionAnchor = region?.let { pointer.position }
                                }
                                if (worldRegion != null && selectedWorldRegion?.id == worldRegion.id) {
                                    selectedWorldRegion = null
                                    selectedWorldAnchor = null
                                } else {
                                    selectedWorldRegion = worldRegion
                                    selectedWorldAnchor = worldRegion?.let { pointer.position }
                                }
                                pressedRegion = region
                                pressedWorldRegion = worldRegion
                                pointer.consume()
                            }
                        }
                    }
                },
        ) {
            Canvas(modifier = Modifier.fillMaxSize()) {
                val viewport = bounds.toViewport(size.width, size.height)
                fun project(point: GeoPoint): Offset {
                    val baseX = viewport.offsetX + (point.lon - bounds.minLon) * viewport.scale
                    val baseY = viewport.offsetY + (bounds.maxLat - point.lat) * viewport.scale
                    val center = Offset(size.width / 2f, size.height / 2f)
                    val x = center.x + (baseX - center.x) * mapZoom + mapPan.x
                    val y = center.y + (baseY - center.y) * mapZoom + mapPan.y
                    return Offset(x, y)
                }
                fun drawLineSet(lines: List<List<GeoPoint>>, color: Color, width: Float) {
                    lines.forEach { line ->
                        val visible = line.filter { it.lon in bounds.minLon..bounds.maxLon && it.lat in bounds.minLat..bounds.maxLat }
                        if (visible.size >= 2) {
                            for (i in 0 until visible.lastIndex) {
                                drawLine(color = color, start = project(visible[i]), end = project(visible[i + 1]), strokeWidth = width)
                            }
                        }
                    }
                }
                fun drawRing(ring: List<GeoPoint>, fillColor: Color, strokeColor: Color, width: Float) {
                    if (ring.size < 3 || ring.none { it.lon in bounds.minLon..bounds.maxLon && it.lat in bounds.minLat..bounds.maxLat }) return
                    val path = Path()
                    ring.forEachIndexed { pointIndex, point ->
                        val offset = project(point)
                        if (pointIndex == 0) path.moveTo(offset.x, offset.y) else path.lineTo(offset.x, offset.y)
                    }
                    path.close()
                    if (fillColor.alpha > 0f) {
                        drawPath(path, fillColor)
                    }
                    drawPath(path, strokeColor, style = Stroke(width = width))
                }
                fun drawPolygonSet(rings: List<List<GeoPoint>>, fillColor: Color, strokeColor: Color, width: Float) {
                    rings.forEach { ring -> drawRing(ring, fillColor, strokeColor, width) }
                }
                fun drawBaseRegionSet(regions: List<BaseMapRegion>, fillColor: Color, strokeColor: Color, width: Float) {
                    regions.forEach { region ->
                        region.rings.forEach { ring -> drawRing(ring, fillColor, strokeColor, width) }
                    }
                }
                fun drawWorldRegionSet(regions: List<WorldMapRegion>) {
                    regions.forEach { region ->
                        val color = worldColorById[region.id] ?: WorldTerritoryFallbackColor
                        val emphasized = region == selectedWorldRegion || region == pressedWorldRegion
                        region.rings.forEach { ring ->
                            drawRing(
                                ring = ring,
                                fillColor = color.copy(alpha = if (emphasized) 0.38f else 0.21f),
                                strokeColor = color.copy(alpha = if (emphasized) 0.95f else 0.58f),
                                width = if (emphasized) 2.35f else 1.15f,
                            )
                        }
                    }
                }

                val modernScale = viewport.scale * mapZoom
                val modernOrigin = project(GeoPoint(0f, 0f))
                withTransform({
                    translate(modernOrigin.x, modernOrigin.y)
                    scale(modernScale, modernScale, pivot = Offset.Zero)
                }) {
                    baseMapPaths.countries.forEach { drawPath(it, CountryFill.copy(alpha = 0.42f)) }
                    baseMapPaths.provinces.forEach { drawPath(it, ProvinceFill.copy(alpha = 0.50f)) }
                    drawPath(baseMapPaths.countryBorders, CountryBorderColor.copy(alpha = 0.42f), style = Stroke(1.0f / modernScale))
                    drawPath(baseMapPaths.provinceBorders, ProvinceBorderColor.copy(alpha = 0.58f), style = Stroke(1.05f / modernScale))
                    drawPath(baseMapPaths.auxiliaryBorders, ProvinceBorderColor.copy(alpha = 0.58f), style = Stroke(1.05f / modernScale))
                }
                drawLineSet(baseMap.rivers, WaterLineColor.copy(alpha = 0.24f), 0.9f)
                drawLineSet(baseMap.lakes, WaterLineColor.copy(alpha = 0.26f), 1.0f)
                drawWorldRegionSet(worldRegions)

                val worldLabelPaint = Paint().apply {
                    isAntiAlias = true
                    color = android.graphics.Color.argb(220, 255, 239, 190)
                    textSize = 12.5f
                }
                val usedWorldLabels = mutableListOf<Rect>()
                worldRegions
                    .sortedByDescending { (it.maxLon - it.minLon) * (it.maxLat - it.minLat) }
                    .take(36)
                    .forEach { region ->
                        val center = project(region.labelPoint())
                        val width = worldLabelPaint.measureText(region.name)
                        val rect = Rect(center.x - width / 2f, center.y - 12f, center.x + width / 2f, center.y + 4f)
                        if (usedWorldLabels.none { it.overlaps(rect.inflate(5f)) }) {
                            drawContext.canvas.nativeCanvas.drawText(region.name, center.x - width / 2f, center.y + 4f, worldLabelPaint)
                            usedWorldLabels += rect
                        }
                    }

                regions.forEach { region ->
                    val regionPolities = politiesByRegion[region.sysId].orEmpty()
                    val regionColors = regionPolities
                        .map { polity -> polityColorById[polity.id] ?: HighContrastPolityPalette.first() }
                        .ifEmpty { listOf(UnassignedRegionColor) }
                    val isFocusedCanonicalPolity = focusTarget?.let { target ->
                        target.kind == MapFocusKind.CanonicalPolity &&
                            region.representsPolity(target.id, politiesByRegion)
                    } == true
                    val emphasized = region == selectedRegion || region == pressedRegion || isFocusedCanonicalPolity
                    region.rings.forEach { ring ->
                        if (ring.size >= 3) {
                            val path = Path()
                            ring.forEachIndexed { pointIndex, point ->
                                val offset = project(point)
                                if (pointIndex == 0) path.moveTo(offset.x, offset.y) else path.lineTo(offset.x, offset.y)
                            }
                            path.close()
                            regionColors.forEachIndexed { colorIndex, regionColor ->
                                val fillAlpha = when {
                                    regionColors.size == 1 && emphasized -> 0.48f
                                    regionColors.size == 1 -> 0.32f
                                    emphasized -> 0.28f
                                    else -> 0.20f
                                }
                                drawPath(
                                    path = path,
                                    color = regionColor.copy(alpha = fillAlpha),
                                    blendMode = BlendMode.Plus,
                                )
                                drawPath(
                                    path = path,
                                    color = regionColor.copy(alpha = if (emphasized) 1.0f else 0.74f),
                                    style = Stroke(width = if (emphasized) 2.9f + colorIndex * 0.7f else 1.25f + colorIndex * 0.45f),
                                )
                            }
                        }
                    }
                }

                val provincePaint = Paint().apply {
                    isAntiAlias = true
                    color = android.graphics.Color.argb(205, 255, 229, 158)
                    textSize = 12f
                    textAlign = Paint.Align.CENTER
                }
                baseMap.provinces.forEach { province ->
                    if (province.name.isNotBlank()) {
                        val center = project(province.labelPoint())
                        drawContext.canvas.nativeCanvas.drawText(province.name, center.x, center.y + 4f, provincePaint)
                    }
                }
                val countryLabelSize = when {
                    mapZoom >= initialMapZoom * 2.2f -> 12.8f
                    mapZoom >= initialMapZoom * 1.1f -> 11.8f
                    else -> 10.8f
                }
                val countryLabelPaint = Paint().apply {
                    isAntiAlias = true
                    color = android.graphics.Color.argb(218, 255, 238, 190)
                    textSize = countryLabelSize
                }
                val countryLabelLimit = when {
                    mapZoom >= initialMapZoom * 2.2f -> baseMap.countries.size
                    mapZoom >= initialMapZoom * 1.1f -> baseMap.countries.size
                    mapZoom >= initialMapZoom * 0.72f -> 140
                    else -> 80
                }
                val countryLabelPadding = when {
                    mapZoom >= initialMapZoom * 2.2f -> 3f
                    mapZoom >= initialMapZoom * 1.1f -> 4f
                    else -> 5f
                }
                val usedCountryLabels = mutableListOf<Rect>()
                baseMap.countries
                    .sortedByDescending { region -> region.rings.sumOf { polygonAreaAbs(it) } }
                    .take(countryLabelLimit)
                    .forEach { country ->
                        if (country.name.isNotBlank()) {
                            val center = project(country.labelPoint())
                            val width = countryLabelPaint.measureText(country.name)
                            val rect = Rect(center.x - width / 2f, center.y - countryLabelSize, center.x + width / 2f, center.y + 4f)
                            if (usedCountryLabels.none { it.overlaps(rect.inflate(countryLabelPadding)) }) {
                                drawContext.canvas.nativeCanvas.drawText(country.name, center.x - width / 2f, center.y + 4f, countryLabelPaint)
                                usedCountryLabels += rect
                            }
                        }
                    }

                val labels = regions
                    .sortedByDescending { (it.maxLon - it.minLon) * (it.maxLat - it.minLat) }
                    .distinctBy { it.name }
                    .take(30)
                val used = mutableListOf<Rect>()
                val paint = Paint().apply {
                    isAntiAlias = true
                    color = android.graphics.Color.argb(238, 255, 246, 212)
                    textSize = 16f
                }
                labels.forEach { region ->
                    val center = project(region.labelPoint())
                    val width = paint.measureText(region.name)
                    val rect = Rect(center.x - width / 2f, center.y - 14f, center.x + width / 2f, center.y + 5f)
                    if (used.none { it.overlaps(rect.inflate(7f)) }) {
                        drawContext.canvas.nativeCanvas.drawText(region.name, center.x - width / 2f, center.y + 5f, paint)
                        used += rect
                    }
                }
            }
            Row(
                modifier = Modifier
                    .align(Alignment.TopEnd)
                    .padding(10.dp),
                horizontalArrangement = Arrangement.spacedBy(8.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                MapInfoButton(
                    onClick = { showSourceInfo = !showSourceInfo },
                )
                if (showExpandButton) {
                    MapActionButton(onClick = onExpand)
                }
            }
            if (showSourceInfo) {
                MapSourceInfoCard(
                    modifier = Modifier
                        .align(Alignment.TopEnd)
                        .padding(top = 54.dp, end = 10.dp)
                        .width(306.dp),
                )
            }
            if (polities.isNotEmpty()) {
                Row(
                    modifier = Modifier
                        .align(Alignment.TopStart)
                        .padding(10.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(DeepMapSurface.copy(alpha = 0.70f))
                        .padding(horizontal = 10.dp, vertical = 7.dp),
                    horizontalArrangement = Arrangement.spacedBy(9.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    polities.take(5).forEach { polity ->
                        PolityLegendItem(
                            polity = polity,
                            color = polityColorById[polity.id] ?: HighContrastPolityPalette.first(),
                        )
                    }
                    if (polities.size > 5) {
                        Text(
                            text = "+${polities.size - 5}",
                            color = SpatialTextSecondary,
                            style = PicoTheme.typography.bodySmall,
                            maxLines = 1,
                        )
                    }
                }
            }
            selectedRegion?.let { region ->
                val cardWidthPx = with(LocalDensity.current) { 210.dp.toPx() }
                val cardHeightPx = with(LocalDensity.current) { 62.dp.toPx() }
                val anchor = selectedRegionAnchor
                Column(
                    modifier = if (anchor != null) {
                        Modifier
                            .align(Alignment.TopStart)
                            .graphicsLayer {
                                translationX = (anchor.x + 14f).coerceIn(12f, (mapSize.width - cardWidthPx - 12f).coerceAtLeast(12f))
                                translationY = cardTopNear(anchor.y, mapSize.height.toFloat(), cardHeightPx)
                            }
                    } else {
                        Modifier
                            .align(Alignment.BottomEnd)
                            .padding(12.dp)
                    }
                        .width(210.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(DeepMapSurface.copy(alpha = 0.72f))
                        .padding(12.dp),
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    Text(
                        text = region.name,
                        color = SpatialTextPrimary,
                        style = PicoTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Text(
                        text = listOf(region.presentationLabel, region.boundsLabel())
                            .filter { it.isNotBlank() }
                            .joinToString(" · "),
                        color = SpatialTextTertiary,
                        style = PicoTheme.typography.bodySmall,
                        maxLines = 1,
                    )
                }
            }
            selectedWorldRegion?.let { region ->
                val color = worldColorById[region.id] ?: WorldTerritoryFallbackColor
                val cardWidthPx = with(LocalDensity.current) { 214.dp.toPx() }
                val cardHeightPx = with(LocalDensity.current) { 78.dp.toPx() }
                val anchor = selectedWorldAnchor
                Column(
                    modifier = if (anchor != null) {
                        Modifier
                            .align(Alignment.TopStart)
                            .graphicsLayer {
                                translationX = (anchor.x + 14f).coerceIn(12f, (mapSize.width - cardWidthPx - 12f).coerceAtLeast(12f))
                                translationY = cardTopNear(anchor.y, mapSize.height.toFloat(), cardHeightPx)
                            }
                    } else {
                        Modifier
                            .align(Alignment.BottomStart)
                            .padding(12.dp)
                    }
                        .width(214.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(DeepMapSurface.copy(alpha = 0.72f))
                        .padding(12.dp),
                    verticalArrangement = Arrangement.spacedBy(5.dp),
                ) {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(7.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Box(
                            modifier = Modifier
                                .size(9.dp)
                                .clip(RoundedCornerShape(5.dp))
                                .background(color),
                        )
                        Text(
                            text = region.name,
                            color = SpatialTextPrimary,
                            style = PicoTheme.typography.bodyMedium,
                            fontWeight = FontWeight.SemiBold,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                    Text(
                        text = region.boundsLabel(),
                        color = SpatialTextTertiary,
                        style = PicoTheme.typography.bodySmall,
                        maxLines = 1,
                    )
                }
            }
        }
        if (showWorldLegend && worldRegions.isNotEmpty()) {
            WorldTerritoryLegend(worldRegions = worldRegions, worldColorById = worldColorById)
        }
    }
}

@Composable
private fun MapViewSelector(
    mapViews: List<EventMapView>,
    selectedMapViewId: String,
    onMapViewSelected: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        mapViews.forEach { mapView ->
            MapViewToggle(
                mapView = mapView,
                selected = mapView.id == selectedMapViewId,
                onClick = { onMapViewSelected(mapView.id) },
                modifier = Modifier.weight(1f),
            )
        }
    }
}

@Composable
private fun MapViewToggle(
    mapView: EventMapView,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(10.dp))
            .spatialHoverEffect()
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .background(
                if (selected) PicoTheme.colorScheme.fillSecondary else PicoTheme.colorScheme.fillTertiary,
            )
            .padding(horizontal = 10.dp, vertical = 8.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "${mapView.label} · ${mapView.year.toHistoryYear()}",
            color = PicoTheme.colorScheme.labelPrimary,
            style = PicoTheme.typography.labelSmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun ExpandedMapOverlay(
    mapView: EventMapView,
    mapViews: List<EventMapView>,
    selectedMapViewId: String,
    onMapViewSelected: (String) -> Unit,
    regions: List<MapRegion>,
    worldRegions: List<WorldMapRegion>,
    politiesByRegion: Map<String, List<HistoricalPolity>>,
    polityColorById: Map<String, Color>,
    polities: List<HistoricalPolity>,
    baseMap: com.example.spatialhistory.data.BaseMapData,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
) {
    var focusSerial by remember { mutableStateOf(0) }
    var focusTarget by remember { mutableStateOf<MapFocusTarget?>(null) }
    var legendCollapsed by rememberSaveable { mutableStateOf(false) }
    val worldColorById = remember(worldRegions) { worldRegions.assignWorldMapColors() }
    fun focus(kind: MapFocusKind, id: String) {
        focusSerial += 1
        focusTarget = MapFocusTarget(kind = kind, id = id, serial = focusSerial)
    }
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(18.dp))
            .background(DeepMapSurface.copy(alpha = 0.90f))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            SectionTitle(
                title = "疆域地图",
                meta = listOf(mapView.label, mapView.year.toHistoryYear(), "${polities.size} 个政权", "${regions.size} 区域").joinToString(" · "),
            )
            CloseButton(onClick = onClose)
        }
        if (mapViews.size > 1) {
            MapViewSelector(
                mapViews = mapViews,
                selectedMapViewId = selectedMapViewId,
                onMapViewSelected = onMapViewSelected,
                modifier = Modifier.fillMaxWidth(),
            )
        }
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.Top,
        ) {
            TerritoryMap(
                mapView = mapView,
                mapViews = mapViews,
                selectedMapViewId = selectedMapViewId,
                onMapViewSelected = onMapViewSelected,
                regions = regions,
                worldRegions = worldRegions,
                politiesByRegion = politiesByRegion,
                polityColorById = polityColorById,
                polities = polities,
                baseMap = baseMap,
                onExpand = {},
                mapHeight = 574.dp,
                showExpandButton = false,
                showHeader = false,
                enableMapGestures = true,
                includeBaseMapInBounds = true,
                focusInitialBounds = true,
                focusTarget = focusTarget,
                modifier = Modifier.weight(1f),
            )
            if (legendCollapsed) {
                CollapsedLegendButton(
                    onClick = { legendCollapsed = false },
                    modifier = Modifier
                        .width(48.dp)
                        .height(574.dp),
                )
            } else {
                ExpandedMapLegendPanel(
                    polities = polities,
                    polityColorById = polityColorById,
                    worldRegions = worldRegions,
                    worldColorById = worldColorById,
                    onCollapse = { legendCollapsed = true },
                    // Canonical bindings, rather than legacy CHGIS references,
                    // drive the legend.  A polity can therefore focus one or many
                    // GeoJSON regions, including curated event-actor overlays.
                    onChinesePolityClick = { polity -> focus(MapFocusKind.CanonicalPolity, polity.id) },
                    onWorldPolityClick = { region -> focus(MapFocusKind.WorldPolity, region.id) },
                    modifier = Modifier
                        .width(238.dp)
                        .height(574.dp),
                )
            }
        }
    }
}

@Composable
private fun PolityLegendItem(polity: HistoricalPolity, color: Color) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(5.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(8.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(color),
        )
        Text(
            text = polity.nameZh,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun EventDetailPanel(
    event: FullHistoryEvent,
    dynastyName: String,
    polities: List<EventPolityDisplay>,
    figures: List<EventFigureDisplay>,
    onFigureSelected: (HistoricalFigure) -> Unit,
    onPolitySelected: (EventPolityDisplay) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier = modifier) {
        SectionTitle(title = "事件详情", meta = dynastyName.ifBlank { event.dynastyId })
        Spacer(modifier = Modifier.height(10.dp))
        Text(
            text = event.nameZh,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.titleMedium,
            fontWeight = FontWeight.Bold,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        Spacer(modifier = Modifier.height(7.dp))
        val eventType = remember(event.type) { event.type.toEventTypeSpec() }
        Text(
            text = listOf(eventType.name, event.location.orEmpty(), event.year.toHistoryYear()).filter { it.isNotBlank() }.joinToString(" · "),
            color = WarmAccent,
            style = PicoTheme.typography.bodySmall,
        )
        if (event.tags.isNotEmpty()) {
            Spacer(modifier = Modifier.height(7.dp))
            Text(
                text = event.tags.toDisplayTags(),
                color = MintAccent,
                style = PicoTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Spacer(modifier = Modifier.height(12.dp))
        Text(
            text = event.shortDesc,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            maxLines = 4,
            overflow = TextOverflow.Ellipsis,
        )
        Spacer(modifier = Modifier.height(10.dp))
        LazyColumn(
            contentPadding = PaddingValues(bottom = 12.dp),
        ) {
            item {
                Text(
                    text = event.detail,
                    color = SpatialTextSecondary,
                    style = PicoTheme.typography.bodySmall,
                )
            }
            if (polities.isNotEmpty()) {
                item {
                    Spacer(modifier = Modifier.height(14.dp))
                    Text(
                        text = "涉事政权",
                        color = SpatialTextPrimary,
                        style = PicoTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 1,
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                }
                items(polities, key = { it.polity.id }) { relation ->
                    PolityRelationItem(
                        relation = relation,
                        onClick = { onPolitySelected(relation) },
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                }
            }
            if (figures.isNotEmpty()) {
                item {
                    Spacer(modifier = Modifier.height(14.dp))
                    Text(
                        text = "相关人物",
                        color = SpatialTextPrimary,
                        style = PicoTheme.typography.bodyMedium,
                        fontWeight = FontWeight.SemiBold,
                        maxLines = 1,
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                }
                items(figures, key = { it.figure.id }) { figure ->
                    FigureListItem(
                        figure = figure.figure,
                        role = figure.role,
                        onClick = { onFigureSelected(figure.figure) },
                    )
                    Spacer(modifier = Modifier.height(8.dp))
                }
            }
        }
    }
}

@Composable
private fun FigureListItem(
    figure: HistoricalFigure,
    role: String,
    onClick: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .spatialHoverEffect()
            .background(LightSurface.copy(alpha = 0.09f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .padding(10.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(
            text = figure.nameZh,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = listOf(role, figure.domain.toDisplayTagZh(), figure.lifeSpanLabel()).filter { it.isNotBlank() }.joinToString(" · "),
            color = WarmAccent,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = figure.shortBio,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun PolityRelationItem(
    relation: EventPolityDisplay,
    onClick: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .spatialHoverEffect()
            .background(LightSurface.copy(alpha = 0.09f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .padding(10.dp),
        verticalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        Text(
            text = relation.polity.nameZh,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        Text(
            text = listOf(
                relation.role,
                "${relation.polity.startYear.toHistoryYearShort()} - ${relation.polity.endYear.toHistoryYearShort()}",
                relation.polity.capital,
            ).filter { it.isNotBlank() }.joinToString(" · "),
            color = WarmAccent,
            style = PicoTheme.typography.bodySmall,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )
        relation.polity.note.takeIf { it.isNotBlank() }?.let { note ->
            Text(
                text = note,
                color = SpatialTextSecondary,
                style = PicoTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun PolityDetailOverlay(
    polity: HistoricalPolity,
    relationRole: String,
    rulers: List<ResolvedRuler>,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(18.dp))
            .background(DeepMapSurface.copy(alpha = 0.86f))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Top,
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = polity.nameZh,
                    color = SpatialTextPrimary,
                    style = PicoTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = listOf(
                        relationRole,
                        "${polity.startYear.toHistoryYearShort()} - ${polity.endYear.toHistoryYearShort()}",
                        polity.capital,
                    ).filter { it.isNotBlank() }.joinToString(" · "),
                    color = WarmAccent,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            CloseButton(onClick = onClose)
        }
        polity.note.takeIf { it.isNotBlank() }?.let { note ->
            Text(
                text = note,
                color = SpatialTextSecondary,
                style = PicoTheme.typography.bodySmall,
            )
        }
        if (rulers.isNotEmpty()) {
            Text(
                text = "本事件的相关统治者",
                color = SpatialTextPrimary,
                style = PicoTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            rulers.forEach { ruler ->
                Text(
                    text = listOf(ruler.nameZh, ruler.titleZh, ruler.eventRole.orEmpty())
                        .filter { it.isNotBlank() }
                        .joinToString(" · "),
                    color = WarmAccent,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

@Composable
private fun FigureDetailOverlay(
    figure: HistoricalFigure,
    dynastyName: String,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(18.dp))
            .background(DeepMapSurface.copy(alpha = 0.86f))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Top,
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = figure.nameZh,
                    color = SpatialTextPrimary,
                    style = PicoTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = listOf(dynastyName, figure.domain.toDisplayTagZh(), figure.lifeSpanLabel()).filter { it.isNotBlank() }.joinToString(" · "),
                    color = WarmAccent,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            CloseButton(onClick = onClose)
        }
        if (figure.tags.isNotEmpty()) {
            Text(
                text = figure.tags.toDisplayTags(),
                color = MintAccent,
                style = PicoTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Text(
            text = figure.shortBio,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
        )
        if (figure.achievements.isNotEmpty()) {
            Text(
                text = "主要事迹",
                color = SpatialTextPrimary,
                style = PicoTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            figure.achievements.take(5).forEach { achievement ->
                Text(
                    text = achievement,
                    color = SpatialTextSecondary,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

@Composable
private fun RulerDetailOverlay(
    ruler: ResolvedRuler,
    onClose: () -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(18.dp))
            .background(DeepMapSurface.copy(alpha = 0.86f))
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(9.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.Top,
        ) {
            Column(modifier = Modifier.weight(1f)) {
                Text(
                    text = listOf(ruler.polityNameZh, ruler.nameZh).filter { it.isNotBlank() }.joinToString(" · "),
                    color = SpatialTextPrimary,
                    style = PicoTheme.typography.titleMedium,
                    fontWeight = FontWeight.Bold,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = listOf(ruler.titleZh, ruler.authorityType.toAuthorityTypeLabel(), "${ruler.startYear.toHistoryYearShort()} - ${ruler.endYear.toHistoryYearShort()}", ruler.capital)
                        .filter { it.isNotBlank() }
                        .joinToString(" · "),
                    color = WarmAccent,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
            CloseButton(onClick = onClose)
        }
        ruler.eventRole?.let { eventRole ->
            Text(
                text = "事件身份：$eventRole",
                color = MintAccent,
                style = PicoTheme.typography.bodySmall,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Text(
            text = ruler.shortDesc,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
        )
        if (ruler.achievements.isNotEmpty()) {
            Text(
                text = "主要事迹",
                color = SpatialTextPrimary,
                style = PicoTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            ruler.achievements.take(6).forEach { achievement ->
                Text(
                    text = achievement,
                    color = SpatialTextSecondary,
                    style = PicoTheme.typography.bodySmall,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

@Composable
private fun ExpandedMapLegendPanel(
    polities: List<HistoricalPolity>,
    polityColorById: Map<String, Color>,
    worldRegions: List<WorldMapRegion>,
    worldColorById: Map<String, Color>,
    onCollapse: () -> Unit,
    onChinesePolityClick: (HistoricalPolity) -> Unit,
    onWorldPolityClick: (WorldMapRegion) -> Unit,
    modifier: Modifier = Modifier,
) {
    val worldLegends = remember(worldRegions) {
        worldRegions
            .distinctBy { it.name }
            .sortedBy { it.name }
    }
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .background(MapCanvasSurface.copy(alpha = 0.70f))
            .padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = "图例",
                color = SpatialTextPrimary,
                style = PicoTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            CompactTextButton(text = "收起", onClick = onCollapse)
        }
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            LegendSectionHeader(title = "中国政权", count = polities.size)
            LazyColumn(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
                contentPadding = PaddingValues(bottom = 2.dp),
            ) {
                items(polities, key = { it.id }) { polity ->
                    LegendFocusRow(
                        name = polity.nameZh,
                        color = polityColorById[polity.id] ?: HighContrastPolityPalette.first(),
                        onClick = { onChinesePolityClick(polity) },
                    )
                }
            }
        }
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .weight(1f),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            LegendSectionHeader(title = "其他政权", count = worldLegends.size)
            LazyColumn(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
                contentPadding = PaddingValues(bottom = 2.dp),
            ) {
                items(worldLegends, key = { it.id }) { region ->
                    LegendFocusRow(
                        name = region.name,
                        color = worldColorById[region.id] ?: WorldTerritoryFallbackColor,
                        onClick = { onWorldPolityClick(region) },
                    )
                }
            }
        }
    }
}

@Composable
private fun CollapsedLegendButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(14.dp))
            .spatialHoverEffect()
            .background(MapCanvasSurface.copy(alpha = 0.70f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource),
        contentAlignment = Alignment.TopCenter,
    ) {
        Text(
            text = "图例",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodySmall,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
            modifier = Modifier.padding(top = 14.dp),
        )
    }
}

@Composable
private fun LegendSectionHeader(title: String, count: Int) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = title,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
        )
        Text(
            text = count.toString(),
            color = SpatialTextTertiary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
        )
    }
}

@Composable
private fun LegendFocusRow(
    name: String,
    color: Color,
    onClick: () -> Unit,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(9.dp))
            .spatialHoverEffect()
            .background(DeepMapSurface.copy(alpha = 0.34f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .padding(horizontal = 9.dp, vertical = 7.dp),
        horizontalArrangement = Arrangement.spacedBy(7.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(9.dp)
                .clip(RoundedCornerShape(5.dp))
                .background(color),
        )
        Text(
            text = name,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun WorldTerritoryLegend(
    worldRegions: List<WorldMapRegion>,
    worldColorById: Map<String, Color>,
) {
    var expanded by remember(worldRegions) { mutableStateOf(false) }
    val legends = remember(worldRegions) {
        worldRegions
            .distinctBy { it.name }
            .sortedBy { it.name }
    }
    val visibleLegends = if (expanded) legends else legends.take(12)
    val rows = visibleLegends.chunked(4)
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(12.dp))
            .background(MapCanvasSurface.copy(alpha = 0.62f))
            .padding(horizontal = 12.dp, vertical = 9.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = "世界政权图例",
                color = SpatialTextPrimary,
                style = PicoTheme.typography.bodyMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 1,
            )
            if (legends.size > 12) {
                CompactTextButton(
                    text = if (expanded) "收起" else "展开 ${legends.size - 12}",
                    onClick = { expanded = !expanded },
                )
            }
        }
        if (expanded) {
            LazyColumn(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(126.dp),
                verticalArrangement = Arrangement.spacedBy(6.dp),
                contentPadding = PaddingValues(bottom = 2.dp),
            ) {
                items(rows) { row ->
                    WorldLegendRow(regions = row, worldColorById = worldColorById)
                }
            }
        } else {
            rows.forEach { row -> WorldLegendRow(regions = row, worldColorById = worldColorById) }
        }
    }
}

@Composable
private fun WorldLegendRow(
    regions: List<WorldMapRegion>,
    worldColorById: Map<String, Color>,
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        regions.forEach { region ->
            WorldLegendItem(
                region = region,
                color = worldColorById[region.id] ?: WorldTerritoryFallbackColor,
                modifier = Modifier.weight(1f),
            )
        }
        repeat(4 - regions.size) {
            Spacer(modifier = Modifier.weight(1f))
        }
    }
}

@Composable
private fun WorldLegendItem(
    region: WorldMapRegion,
    color: Color,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier = modifier,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Box(
            modifier = Modifier
                .size(8.dp)
                .clip(RoundedCornerShape(4.dp))
                .background(color),
        )
        Text(
            text = region.name,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun CompactTextButton(text: String, onClick: () -> Unit) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = Modifier
            .clip(RoundedCornerShape(9.dp))
            .spatialHoverEffect()
            .background(LightSurface.copy(alpha = 0.11f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource)
            .padding(horizontal = 10.dp, vertical = 5.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = text,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
        )
    }
}

@Composable
private fun MapInfoButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = modifier
            .size(28.dp)
            .clip(RoundedCornerShape(9.dp))
            .spatialHoverEffect()
            .background(DeepMapSurface.copy(alpha = 0.74f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "i",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodySmall,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
        )
    }
}

@Composable
private fun MapSourceInfoCard(
    modifier: Modifier = Modifier,
) {
    Column(
        modifier = modifier
            .clip(RoundedCornerShape(12.dp))
            .background(DeepMapSurface.copy(alpha = 0.82f))
            .padding(horizontal = 12.dp, vertical = 10.dp),
        verticalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        Text(
            text = "疆域地图信息来源",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodySmall,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
        )
        Text(
            text = TerritoryMapSourceInfoText,
            color = SpatialTextSecondary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 8,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun MapActionButton(
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = modifier
            .size(36.dp)
            .clip(RoundedCornerShape(10.dp))
            .spatialHoverEffect()
            .background(DeepMapSurface.copy(alpha = 0.74f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource),
        contentAlignment = Alignment.Center,
    ) {
        Canvas(modifier = Modifier.size(22.dp)) {
            val stroke = Stroke(width = 2.2f, cap = androidx.compose.ui.graphics.StrokeCap.Round)
            val color = SpatialTextPrimary
            val inset = 1.4f
            val arm = size.minDimension * 0.32f
            drawLine(color, Offset(inset, inset), Offset(inset + arm, inset), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(inset, inset), Offset(inset, inset + arm), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(size.width - inset, inset), Offset(size.width - inset - arm, inset), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(size.width - inset, inset), Offset(size.width - inset, inset + arm), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(inset, size.height - inset), Offset(inset + arm, size.height - inset), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(inset, size.height - inset), Offset(inset, size.height - inset - arm), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(size.width - inset, size.height - inset), Offset(size.width - inset - arm, size.height - inset), strokeWidth = stroke.width, cap = stroke.cap)
            drawLine(color, Offset(size.width - inset, size.height - inset), Offset(size.width - inset, size.height - inset - arm), strokeWidth = stroke.width, cap = stroke.cap)
        }
    }
}

@Composable
private fun CloseButton(onClick: () -> Unit) {
    val interactionSource = remember { MutableInteractionSource() }
    Box(
        modifier = Modifier
            .size(34.dp)
            .clip(RoundedCornerShape(10.dp))
            .spatialHoverEffect()
            .background(LightSurface.copy(alpha = 0.12f))
            .clickable(
                interactionSource = interactionSource,
                indication = LocalIndication.current,
                onClick = onClick,
            )
            .controllerHapticFeedback(interactionSource = interactionSource),
        contentAlignment = Alignment.Center,
    ) {
        Text(
            text = "×",
            color = SpatialTextPrimary,
            style = PicoTheme.typography.bodyMedium,
            fontWeight = FontWeight.Bold,
            maxLines = 1,
        )
    }
}

@Composable
private fun SectionTitle(title: String, meta: String) {
    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
        Text(
            text = title,
            color = SpatialTextPrimary,
            style = PicoTheme.typography.titleMedium,
            fontWeight = FontWeight.SemiBold,
            maxLines = 1,
        )
        Text(
            text = meta,
            color = SpatialTextTertiary,
            style = PicoTheme.typography.bodySmall,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun EmptyText(text: String) {
    Box(modifier = Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
        Text(text = text, color = SpatialTextSecondary, style = PicoTheme.typography.bodyMedium)
    }
}

private data class MapBounds(
    val minLon: Float,
    val minLat: Float,
    val maxLon: Float,
    val maxLat: Float,
)

private data class MapViewport(
    val scale: Float,
    val offsetX: Float,
    val offsetY: Float,
)

private data class MapCamera(
    val zoom: Float,
    val pan: Offset,
)

private enum class MapFocusKind {
    CanonicalPolity,
    ChinesePolity,
    WorldPolity,
}

private data class MapFocusTarget(
    val kind: MapFocusKind,
    val id: String,
    val serial: Int,
)

private data class VisibleEvent(
    val index: Int,
    val event: FullHistoryEvent,
    val distance: Float,
    val dynasty: FullDynasty?,
)

private data class VisibleDynastyLabel(
    val name: String,
    val offsetY: Float,
)

private data class DynastyJumpTarget(
    val id: String,
    val name: String,
    val index: Int,
)

private data class EventTypeSpec(
    val label: String,
    val name: String,
    val color: Color,
)

private fun List<MapRegion>.toMapBounds(
    baseRegions: List<BaseMapRegion> = emptyList(),
    worldRegions: List<WorldMapRegion> = emptyList(),
): MapBounds {
    val baseBounds = baseRegions.toMapBoundsOrNull()
    val worldBounds = worldRegions.toWorldMapBoundsOrNull()
    if (isEmpty() && baseBounds == null && worldBounds == null) return MapBounds(70f, 15f, 135f, 55f)
    val minLon = listOfNotNull(minOfOrNull { it.minLon }, baseBounds?.minLon, worldBounds?.minLon).min()
    val minLat = listOfNotNull(minOfOrNull { it.minLat }, baseBounds?.minLat, worldBounds?.minLat).min()
    val maxLon = listOfNotNull(maxOfOrNull { it.maxLon }, baseBounds?.maxLon, worldBounds?.maxLon).max()
    val maxLat = listOfNotNull(maxOfOrNull { it.maxLat }, baseBounds?.maxLat, worldBounds?.maxLat).max()
    val lonPad = max((maxLon - minLon) * 0.10f, 2.5f)
    val latPad = max((maxLat - minLat) * 0.10f, 2.5f)
    return MapBounds(minLon - lonPad, minLat - latPad, maxLon + lonPad, maxLat + latPad)
}

private fun List<BaseMapRegion>.toMapBoundsOrNull(): MapBounds? {
    val points = flatMap { region -> region.rings.flatten() }
    if (points.isEmpty()) return null
    return MapBounds(
        minLon = points.minOf { it.lon.toDouble() }.toFloat(),
        minLat = points.minOf { it.lat.toDouble() }.toFloat(),
        maxLon = points.maxOf { it.lon.toDouble() }.toFloat(),
        maxLat = points.maxOf { it.lat.toDouble() }.toFloat(),
    )
}

private fun List<WorldMapRegion>.toWorldMapBoundsOrNull(): MapBounds? {
    if (isEmpty()) return null
    return MapBounds(
        minLon = minOf { it.minLon },
        minLat = minOf { it.minLat },
        maxLon = maxOf { it.maxLon },
        maxLat = maxOf { it.maxLat },
    )
}

private fun MapRegion.toBounds(): MapBounds =
    MapBounds(minLon = minLon, minLat = minLat, maxLon = maxLon, maxLat = maxLat).padded(0.18f)

private fun WorldMapRegion.toBounds(): MapBounds =
    MapBounds(minLon = minLon, minLat = minLat, maxLon = maxLon, maxLat = maxLat).padded(0.18f)

private fun MapBounds.padded(ratio: Float): MapBounds {
    val lonPad = max((maxLon - minLon) * ratio, 1.5f)
    val latPad = max((maxLat - minLat) * ratio, 1.5f)
    return MapBounds(minLon - lonPad, minLat - latPad, maxLon + lonPad, maxLat + latPad)
}

private fun MapBounds.toViewport(width: Float, height: Float): MapViewport {
    val lonSpan = (maxLon - minLon).coerceAtLeast(0.1f)
    val latSpan = (maxLat - minLat).coerceAtLeast(0.1f)
    val scale = min(width / lonSpan, height / latSpan)
    return MapViewport(
        scale = scale,
        offsetX = (width - lonSpan * scale) / 2f,
        offsetY = (height - latSpan * scale) / 2f,
    )
}

private fun MapBounds.projectToScreen(
    point: GeoPoint,
    width: Float,
    height: Float,
    zoom: Float,
    pan: Offset,
): Offset {
    val viewport = toViewport(width, height)
    val baseX = viewport.offsetX + (point.lon - minLon) * viewport.scale
    val baseY = viewport.offsetY + (maxLat - point.lat) * viewport.scale
    val center = Offset(width / 2f, height / 2f)
    return Offset(
        x = center.x + (baseX - center.x) * zoom + pan.x,
        y = center.y + (baseY - center.y) * zoom + pan.y,
    )
}

private fun MapBounds.focusCamera(
    focus: MapBounds,
    width: Float,
    height: Float,
    zoomScale: Float = 1f,
    minZoom: Float = 1f,
    maxZoom: Float = Float.POSITIVE_INFINITY,
): MapCamera {
    val viewport = toViewport(width, height)
    fun project(lon: Float, lat: Float): Offset =
        Offset(
            x = viewport.offsetX + (lon - minLon) * viewport.scale,
            y = viewport.offsetY + (maxLat - lat) * viewport.scale,
        )

    val topLeft = project(focus.minLon, focus.maxLat)
    val bottomRight = project(focus.maxLon, focus.minLat)
    val focusWidth = (bottomRight.x - topLeft.x).coerceAtLeast(1f)
    val focusHeight = (bottomRight.y - topLeft.y).coerceAtLeast(1f)
    val zoom = (min(width / focusWidth, height / focusHeight) * zoomScale)
        .coerceAtLeast(minZoom)
        .coerceAtMost(maxZoom)
    val center = Offset(width / 2f, height / 2f)
    val focusCenter = Offset(
        x = (topLeft.x + bottomRight.x) / 2f,
        y = (topLeft.y + bottomRight.y) / 2f,
    )
    return MapCamera(
        zoom = zoom,
        pan = Offset(
            x = (center.x - focusCenter.x) * zoom,
            y = (center.y - focusCenter.y) * zoom,
        ),
    )
}

private fun List<PointerInputChange>.centroid(): Offset {
    if (isEmpty()) return Offset.Zero
    val x = sumOf { it.position.x.toDouble() }.toFloat() / size
    val y = sumOf { it.position.y.toDouble() }.toFloat() / size
    return Offset(x, y)
}

private fun List<PointerInputChange>.averageDistanceTo(point: Offset): Float {
    if (isEmpty()) return 0f
    return sumOf { change ->
        val dx = change.position.x - point.x
        val dy = change.position.y - point.y
        sqrt(dx * dx + dy * dy).toDouble()
    }.toFloat() / size
}

private fun Offset.distance(): Float = sqrt(x * x + y * y)

private fun cardTopNear(anchorY: Float, mapHeight: Float, cardHeight: Float): Float {
    val below = anchorY + 14f
    val above = anchorY - cardHeight - 14f
    val preferred = if (below + cardHeight <= mapHeight - 12f) below else above
    return preferred.coerceIn(12f, (mapHeight - cardHeight - 12f).coerceAtLeast(12f))
}

private fun List<MapRegion>.assignPolities(
    canonicalPolities: List<HistoricalPolity>,
    fallbackPolities: List<HistoricalPolity>,
    year: Int,
): Map<String, List<HistoricalPolity>> {
    if (isEmpty()) return emptyMap()
    val visibleSysIds = mapNotNull { region ->
        region.sysId.takeIf { it.isNotBlank() }?.let { it.uppercase() to region.sysId }
    }.toMap()
    if (visibleSysIds.isEmpty()) return emptyMap()
    val assignments = linkedMapOf<String, MutableList<HistoricalPolity>>()
    val canonicalById = canonicalPolities.associateBy { it.id }
    forEach { region ->
        val boundPolities = region.polityIds
            .mapNotNull(canonicalById::get)
            .filter { it.isActiveAt(year) }
        if (boundPolities.isNotEmpty()) {
            assignments[region.sysId] = boundPolities.toMutableList()
        }
    }
    fallbackPolities
        .filter { it.isActiveAt(year) }
        .sortedBy { it.startYear }
        .forEach { polity ->
            polity.chgisRegions
                .filter { it.sysId.uppercase() in visibleSysIds && year in it.beginYear..it.endYear }
                .forEach { ref ->
                    visibleSysIds[ref.sysId.uppercase()]?.let { regionSysId ->
                        val regionPolities = assignments.getOrPut(regionSysId) { mutableListOf() }
                        if (regionPolities.isEmpty() && regionPolities.none { it.id == polity.id }) {
                            regionPolities += polity
                        }
                    }
                }
        }
    return assignments
}

/** Keeps the legend, focus camera, and focused fill on the same polity-to-geometry mapping. */
private fun MapRegion.representsPolity(
    polityId: String,
    politiesByRegion: Map<String, List<HistoricalPolity>>,
): Boolean =
    polityId in polityIds || politiesByRegion[sysId].orEmpty().any { it.id == polityId }

private fun HistoricalPolity.isActiveAt(year: Int): Boolean = year in startYear..endYear

private fun List<HistoricalPolity>.assignMapColors(): Map<String, Color> =
    mapIndexed { index, polity ->
        polity.id to HighContrastPolityPalette[index % HighContrastPolityPalette.size]
    }.toMap()

private fun List<WorldMapRegion>.assignWorldMapColors(): Map<String, Color> {
    val colorByName = distinctBy { it.name }
        .sortedBy { it.name }
        .mapIndexed { index, region -> region.name to WorldPolityPalette[index % WorldPolityPalette.size] }
        .toMap()
    return associate { region -> region.id to (colorByName[region.name] ?: WorldTerritoryFallbackColor) }
}

private fun String.toMapColor(fallback: Color): Color {
    val normalized = trim().removePrefix("#")
    if (normalized.length !in setOf(6, 8)) return fallback
    return runCatching {
        Color(android.graphics.Color.parseColor("#$normalized"))
    }.getOrDefault(fallback)
}

private fun Int.toHistoryYear(): String = if (this < 0) "公元前${-this}年" else "$this 年"

private fun Int.toHistoryYearShort(): String = if (this < 0) "前${-this}" else toString()

private fun Float.formatOne(): String = ((this * 10f).roundToInt() / 10f).toString()

private fun MapRegion.boundsLabel(): String =
    "${minLon.formatOne()}-${maxLon.formatOne()}E / ${minLat.formatOne()}-${maxLat.formatOne()}N"

private fun WorldMapRegion.boundsLabel(): String =
    "${minLon.formatOne()}-${maxLon.formatOne()}E / ${minLat.formatOne()}-${maxLat.formatOne()}N"

private fun String.toDynastyIndexLabel(): String =
    when {
        contains("楚汉") -> "楚"
        contains("三国") -> "三"
        contains("东晋") -> "晋"
        contains("南北朝") -> "南"
        contains("五代") -> "五"
        contains("辽宋") -> "宋"
        length <= 2 -> take(1)
        else -> take(1)
    }

private fun String.toAuthorityTypeLabel(): String =
    when (this) {
        "emperor" -> "皇帝"
        "sovereign" -> "统治者"
        "leader" -> "政权领袖"
        else -> "领袖"
    }

private fun List<String>.toDisplayTags(): String =
    map { it.toDisplayTagZh() }
        .filter { it.isNotBlank() }
        .distinct()
        .joinToString("  /  ")

private fun String.toDisplayTagZh(): String =
    when (lowercase()) {
        "military" -> "军事"
        "political" -> "政治"
        "institution" -> "制度"
        "culture" -> "文化"
        "diplomacy", "diplomat" -> "外交"
        "disaster" -> "灾害"
        "invention", "inventor" -> "发明"
        "strategist" -> "谋略"
        "politician" -> "政治人物"
        "rebel" -> "起义"
        "historian" -> "史学"
        "thinker" -> "思想"
        "scientist" -> "科学"
        "monk" -> "宗教"
        "physician" -> "医学"
        "artist" -> "艺术"
        "poet" -> "诗文"
        "writer" -> "文学"
        "general" -> "将领"
        "minister" -> "大臣"
        "reformer" -> "改革"
        "eunuch" -> "宦官"
        "empress" -> "后妃"
        else -> this
    }

private fun HistoricalFigure.lifeSpanLabel(): String {
    val birth = birthYear?.toHistoryYearShort()
    val death = deathYear?.toHistoryYearShort()
    return when {
        birth != null && death != null -> "$birth - $death"
        birth != null -> "$birth 生"
        death != null -> "$death 卒"
        else -> ""
    }
}

private fun FullHistoryData.resolveEventRulers(event: FullHistoryEvent): List<ResolvedRuler> {
    val politiesById = polities.associateBy { it.id }
    val figuresById = figures.associateBy { it.id }
    val rulersById = rulers.associateBy { it.id }
    val participantRoleByFigureId = event.participants
        .mapNotNull { participant -> participant.figureId?.let { figureId -> figureId to participant.role } }
        .groupBy { it.first }
        .mapValues { (_, participants) -> participants.map { it.second }.filter { it.isNotBlank() }.distinct().joinToString("、") }
    val eventPolityIds = event.polityRelations.map { it.polityId }.toSet()
    val resolved = linkedMapOf<String, ResolvedRuler>()

    fun addRulerTerm(term: com.example.spatialhistory.data.RulerTerm) {
        val figure = term.figureId?.let(figuresById::get)
        val identity = term.figureId?.let { "figure:$it" } ?: "term:${term.id}"
        resolved.putIfAbsent(
            identity,
            ResolvedRuler(
                id = term.id,
                figureId = figure?.id,
                polityId = term.polityId,
                polityNameZh = politiesById[term.polityId]?.nameZh ?: term.polityId,
                nameZh = figure?.nameZh ?: term.nameZh,
                titleZh = term.titleZh,
                authorityType = term.authorityType,
                eventRole = figure?.id?.let(participantRoleByFigureId::get)?.takeIf { it.isNotBlank() },
                startYear = term.startYear,
                endYear = term.endYear,
                capital = politiesById[term.polityId]?.capital.orEmpty(),
                shortDesc = figure?.shortBio ?: term.shortDesc.ifBlank { term.note },
                tags = figure?.tags ?: term.tags,
                achievements = figure?.achievements ?: term.achievements,
            ),
        )
    }

    val explicitRulerTermIds = event.participants.mapNotNull { it.rulerTermId }.distinct()
    if (explicitRulerTermIds.isNotEmpty()) {
        explicitRulerTermIds.mapNotNull(rulersById::get).forEach(::addRulerTerm)
    } else {
        rulers
            .asSequence()
            .filter { it.polityId in eventPolityIds && event.year in it.startYear..it.endYear }
            .forEach(::addRulerTerm)
    }

    if (resolved.isEmpty() && event.hasExplicitPolityRelations) {
        rulers
            .asSequence()
            .filter { event.year in it.startYear..it.endYear }
            .filter { it.polityId in eventPolityIds }
            .forEach(::addRulerTerm)
    }
    return resolved.values.toList()
}

private fun FullHistoryEvent.primaryDynasty(dynasties: List<FullDynasty>): FullDynasty? {
    // timelinePeriodId is the event's explicit presentation grouping.  It is
    // intentionally separate from dynastyId: a Qin/Han-era source record can
    // belong to the complete Chu-Han contention sequence in the event axis.
    timelinePeriodId
        ?.let { periodId -> dynasties.firstOrNull { it.id == periodId } }
        ?.let { return it }

    val latestEndYear = dynasties.maxOfOrNull { it.endYear } ?: Int.MIN_VALUE
    val activeDynasties = dynasties.filter { dynasty ->
        year >= dynasty.startYear && (year < dynasty.endYear || dynasty.endYear == latestEndYear && year <= dynasty.endYear)
    }
    return activeDynasties.firstOrNull { it.id == dynastyId }
        ?: activeDynasties.maxByOrNull { it.startYear }
}

private fun FullHistoryEvent.availableMapViews(): List<EventMapView> =
    mapViews?.let { configuredViews ->
        // Territorial-change events supply independently generated pre/post
        // frames.  Put those first when present, then de-duplicate the legacy
        // default view (which is normally the post-event state) by stable id.
        // Existing default/comparison events keep their prior order and UI.
        listOfNotNull(
            configuredViews.beforeView,
            configuredViews.afterView,
            configuredViews.defaultView,
            configuredViews.comparisonView,
        ).distinctBy { it.id }
    } ?: listOf(
        EventMapView(
            id = "event-time",
            label = "事件时",
            year = year,
            frameId = null,
            focusPolityIds = emptyList(),
        ),
    )

private fun String.toEventTypeSpec(): EventTypeSpec =
    when (this.lowercase()) {
        "military" -> EventTypeSpec("战", "军事", MilitaryAccent)
        "political" -> EventTypeSpec("政", "政治", PoliticalAccent)
        "institution" -> EventTypeSpec("制", "制度", InstitutionAccent)
        "culture" -> EventTypeSpec("文", "文化", CultureAccent)
        "diplomacy" -> EventTypeSpec("交", "外交", DiplomacyAccent)
        "disaster" -> EventTypeSpec("灾", "灾害", DisasterAccent)
        "invention" -> EventTypeSpec("器", "发明", InventionAccent)
        else -> EventTypeSpec("事", toDisplayTagZh(), CoolAccent)
    }

private fun MapRegion.labelPoint(): GeoPoint {
    val ring = rings.maxByOrNull { polygonAreaAbs(it) }
        ?: return GeoPoint((minLon + maxLon) / 2f, (minLat + maxLat) / 2f)
    if (ring.size < 3) return GeoPoint((minLon + maxLon) / 2f, (minLat + maxLat) / 2f)
    var twiceArea = 0.0
    var cx = 0.0
    var cy = 0.0
    for (index in ring.indices) {
        val current = ring[index]
        val next = ring[(index + 1) % ring.size]
        val cross = current.lon.toDouble() * next.lat.toDouble() - next.lon.toDouble() * current.lat.toDouble()
        twiceArea += cross
        cx += (current.lon + next.lon) * cross
        cy += (current.lat + next.lat) * cross
    }
    if (abs(twiceArea) < 0.000001) {
        return GeoPoint(
            ring.map { it.lon }.average().toFloat(),
            ring.map { it.lat }.average().toFloat(),
        )
    }
    return GeoPoint(
        (cx / (3.0 * twiceArea)).toFloat().coerceIn(minLon, maxLon),
        (cy / (3.0 * twiceArea)).toFloat().coerceIn(minLat, maxLat),
    )
}

private fun WorldMapRegion.labelPoint(): GeoPoint {
    val ring = rings.maxByOrNull { polygonAreaAbs(it) }
        ?: return GeoPoint((minLon + maxLon) / 2f, (minLat + maxLat) / 2f)
    if (ring.size < 3) return GeoPoint((minLon + maxLon) / 2f, (minLat + maxLat) / 2f)
    var twiceArea = 0.0
    var cx = 0.0
    var cy = 0.0
    for (index in ring.indices) {
        val current = ring[index]
        val next = ring[(index + 1) % ring.size]
        val cross = current.lon.toDouble() * next.lat.toDouble() - next.lon.toDouble() * current.lat.toDouble()
        twiceArea += cross
        cx += (current.lon + next.lon) * cross
        cy += (current.lat + next.lat) * cross
    }
    if (abs(twiceArea) < 0.000001) {
        return GeoPoint(
            ring.map { it.lon }.average().toFloat(),
            ring.map { it.lat }.average().toFloat(),
        )
    }
    return GeoPoint(
        (cx / (3.0 * twiceArea)).toFloat().coerceIn(minLon, maxLon),
        (cy / (3.0 * twiceArea)).toFloat().coerceIn(minLat, maxLat),
    )
}

private fun BaseMapRegion.labelPoint(): GeoPoint {
    labelAnchor?.let { return it }
    val ring = rings.maxByOrNull { polygonAreaAbs(it) }
        ?: return GeoPoint(105f, 35f)
    if (ring.size < 3) {
        return GeoPoint(
            ring.map { it.lon }.average().toFloat(),
            ring.map { it.lat }.average().toFloat(),
        )
    }
    var twiceArea = 0.0
    var cx = 0.0
    var cy = 0.0
    for (index in ring.indices) {
        val current = ring[index]
        val next = ring[(index + 1) % ring.size]
        val cross = current.lon.toDouble() * next.lat.toDouble() - next.lon.toDouble() * current.lat.toDouble()
        twiceArea += cross
        cx += (current.lon + next.lon) * cross
        cy += (current.lat + next.lat) * cross
    }
    if (abs(twiceArea) < 0.000001) {
        return GeoPoint(
            ring.map { it.lon }.average().toFloat(),
            ring.map { it.lat }.average().toFloat(),
        )
    }
    return GeoPoint(
        (cx / (3.0 * twiceArea)).toFloat(),
        (cy / (3.0 * twiceArea)).toFloat(),
    )
}

private fun polygonAreaAbs(ring: List<GeoPoint>): Double {
    if (ring.size < 3) return 0.0
    var area = 0.0
    for (index in ring.indices) {
        val current = ring[index]
        val next = ring[(index + 1) % ring.size]
        area += current.lon.toDouble() * next.lat.toDouble() - next.lon.toDouble() * current.lat.toDouble()
    }
    return abs(area)
}

private fun pointInRing(lon: Float, lat: Float, ring: List<GeoPoint>): Boolean {
    if (ring.size < 3) return false
    var inside = false
    var previous = ring.last()
    ring.forEach { current ->
        val crossesLatitude = (current.lat > lat) != (previous.lat > lat)
        if (crossesLatitude) {
            val intersectionLon = (previous.lon - current.lon) *
                (lat - current.lat) /
                (previous.lat - current.lat) +
                current.lon
            if (lon < intersectionLon) {
                inside = !inside
            }
        }
        previous = current
    }
    return inside
}

private fun List<List<GeoPoint>>.containsMapPoint(lon: Float, lat: Float): Boolean =
    any { ring -> pointInRing(lon, lat, ring) }

private fun hitMapRegion(
    pointer: Offset,
    width: Int,
    height: Int,
    bounds: MapBounds,
    regions: List<MapRegion>,
    zoom: Float = 1f,
    pan: Offset = Offset.Zero,
): MapRegion? {
    val viewport = bounds.toViewport(width.coerceAtLeast(1).toFloat(), height.coerceAtLeast(1).toFloat())
    val center = Offset(width / 2f, height / 2f)
    val baseX = center.x + (pointer.x - pan.x - center.x) / zoom.coerceAtLeast(0.1f)
    val baseY = center.y + (pointer.y - pan.y - center.y) / zoom.coerceAtLeast(0.1f)
    val mapX = (baseX - viewport.offsetX) / viewport.scale
    val mapY = (baseY - viewport.offsetY) / viewport.scale
    val lonSpan = (bounds.maxLon - bounds.minLon).coerceAtLeast(0.1f)
    val latSpan = (bounds.maxLat - bounds.minLat).coerceAtLeast(0.1f)
    if (mapX !in 0f..lonSpan || mapY !in 0f..latSpan) return null
    val lon = bounds.minLon + mapX
    val lat = bounds.maxLat - mapY
    return regions
        .filter { lon in it.minLon..it.maxLon && lat in it.minLat..it.maxLat && it.rings.containsMapPoint(lon, lat) }
        .minByOrNull { (it.maxLon - it.minLon) * (it.maxLat - it.minLat) }
}

private fun hitWorldMapRegion(
    pointer: Offset,
    width: Int,
    height: Int,
    bounds: MapBounds,
    regions: List<WorldMapRegion>,
    zoom: Float = 1f,
    pan: Offset = Offset.Zero,
): WorldMapRegion? {
    val viewport = bounds.toViewport(width.coerceAtLeast(1).toFloat(), height.coerceAtLeast(1).toFloat())
    val center = Offset(width / 2f, height / 2f)
    val baseX = center.x + (pointer.x - pan.x - center.x) / zoom.coerceAtLeast(0.1f)
    val baseY = center.y + (pointer.y - pan.y - center.y) / zoom.coerceAtLeast(0.1f)
    val mapX = (baseX - viewport.offsetX) / viewport.scale
    val mapY = (baseY - viewport.offsetY) / viewport.scale
    val lonSpan = (bounds.maxLon - bounds.minLon).coerceAtLeast(0.1f)
    val latSpan = (bounds.maxLat - bounds.minLat).coerceAtLeast(0.1f)
    if (mapX !in 0f..lonSpan || mapY !in 0f..latSpan) return null
    val lon = bounds.minLon + mapX
    val lat = bounds.maxLat - mapY
    return regions
        .filter { lon in it.minLon..it.maxLon && lat in it.minLat..it.maxLat && it.rings.containsMapPoint(lon, lat) }
        .minByOrNull { (it.maxLon - it.minLon) * (it.maxLat - it.minLat) }
}

private data class TimelineMetric(
    val dynasty: Dynasty,
    val startDp: Float,
    val endDp: Float,
    val trackIndex: Int,
    val trackCount: Int,
)

private val TimelineMetric.labelTopDp: Float
    get() {
        return nodeCenterDp - labelHeightDp / 2f
    }

private val TimelineMetric.nodeCenterDp: Float
    get() =
        if (dynasty.isParallelPolity) {
            TimelineParallelFirstTrackCenterDp + (trackIndex - 1) * TimelineParallelTrackSpacingDp
        } else {
            TimelineMainTrackCenterDp
        }

private val TimelineMetric.segmentHeightDp: Float
    get() = if (dynasty.isParallelPolity) TimelineParallelSegmentHeightDp else TimelineMainSegmentHeightDp

private val TimelineMetric.labelHeightDp: Int
    get() = if (dynasty.isParallelPolity) TimelineParallelLabelHeightDp else TimelineMainLabelHeightDp

private val TimelineMetric.cornerRadiusDp: Float
    get() = if (dynasty.isParallelPolity) TimelineParallelNodeCornerRadiusDp else TimelineMainNodeCornerRadiusDp

private fun TimelineMetric.containsNode(x: Float, y: Float): Boolean =
    x in startDp..endDp &&
        y in (nodeCenterDp - segmentHeightDp / 2f)..(nodeCenterDp + segmentHeightDp / 2f)

private fun List<Dynasty>.toTimelineMetrics(): List<TimelineMetric> {
    if (isEmpty()) return emptyList()
    val rangeStart = minOf { it.startYear }
    val rangeEnd = maxOf { it.endYear }
    val yearSpan = (rangeEnd - rangeStart).coerceAtLeast(1).toFloat()
    val sortedDynasties =
        sortedWith(compareBy<Dynasty> { it.startYear }.thenByDescending { it.endYear }.thenBy { it.nameZh })

    fun Dynasty.rawStartDp(): Float = ((startYear - rangeStart) / yearSpan) * TimelineContentWidthDp
    fun Dynasty.rawEndDp(): Float = ((endYear - rangeStart) / yearSpan) * TimelineContentWidthDp

    var mainVisualEndDp = Float.NEGATIVE_INFINITY
    val mainMetrics =
        sortedDynasties
            .filterNot { it.isParallelPolity }
            .map { dynasty ->
                val rawStartDp = dynasty.rawStartDp()
                val rawEndDp = dynasty.rawEndDp()
                val visualStartDp = max(rawStartDp, mainVisualEndDp + TimelineNodeGapDp)
                val visualEndDp = max(visualStartDp + TimelineMainMinVisualWidthDp, rawEndDp)
                mainVisualEndDp = visualEndDp
                TimelineMetric(
                    dynasty = dynasty,
                    startDp = visualStartDp,
                    endDp = visualEndDp,
                    trackIndex = 0,
                    trackCount = 1,
                )
            }

    val parallelTrackEndYears = mutableListOf<Int>()
    val parallelTrackVisualEndDp = mutableListOf<Float>()
    val parallelMetrics =
        sortedDynasties
            .filter { it.isParallelPolity }
            .map { dynasty ->
                val rawStartDp = dynasty.rawStartDp()
                val rawEndDp = dynasty.rawEndDp()
                val packedTrackIndex = parallelTrackEndYears.indexOfFirst { dynasty.startYear >= it }
                    .takeIf { it >= 0 }
                    ?: parallelTrackEndYears.size.also {
                        parallelTrackEndYears += Int.MIN_VALUE
                        parallelTrackVisualEndDp += Float.NEGATIVE_INFINITY
                    }
                parallelTrackEndYears[packedTrackIndex] = dynasty.endYear
                val visualStartDp = max(rawStartDp, parallelTrackVisualEndDp[packedTrackIndex] + TimelineParallelNodeGapDp)
                val visualEndDp = max(visualStartDp + TimelineParallelMinVisualWidthDp, rawEndDp)
                parallelTrackVisualEndDp[packedTrackIndex] = visualEndDp
                TimelineMetric(
                    dynasty = dynasty,
                    startDp = visualStartDp,
                    endDp = visualEndDp,
                    trackIndex = packedTrackIndex + 1,
                    trackCount = 1,
                )
            }
    val trackCount = 1 + parallelTrackEndYears.size
    return (mainMetrics + parallelMetrics)
        .sortedWith(compareBy<TimelineMetric> { it.dynasty.startYear }.thenBy { it.trackIndex }.thenBy { it.dynasty.nameZh })
        .map { it.copy(trackCount = trackCount) }
}

private fun List<Dynasty>.toEntryDynastyId(dynasty: Dynasty): String {
    val parent = firstOrNull { parent -> parent.parallelPolities.any { it.id == dynasty.id } }
    return if (parent?.id == "song") parent.id else dynasty.id
}

private val Dynasty.isParallelPolity: Boolean
    get() = type == "parallel_polity"

private fun String.toComposeColor(): Color = Color(parseColor(this))

private fun Int.toYearLabel(): String =
    if (this < 0) "前${-this}" else this.toString()

private const val TimelineAttachmentId = "history_timeline"
private const val DetailAttachmentId = "dynasty_detail"
private const val TimelineAttachmentPositionX = 0f
private const val TimelineAttachmentPositionY = 1.25f
private const val TimelineAttachmentPositionZ = -0.95f
private const val TimelineAttachmentScaleX = 1.6f
private const val TimelineAttachmentScaleY = 1.6f
private const val TimelinePanelWidthDp = 1120
private const val TimelinePanelHeightDp = 660
private const val TimelineEntryPromptWidthDp = 232f
private const val TimelineEntryPromptHeightDp = 42f
private const val TimelineContentWidthDp = 3900f
private const val TimelinePaddingDp = 34f
private const val TimelineVisibleBlankDp = 448f
private const val TimelineMainLabelHeightDp = 86
private const val TimelineParallelLabelHeightDp = 54
private const val TimelineMainSegmentHeightDp = 86f
private const val TimelineParallelSegmentHeightDp = 52f
private const val TimelineMainNodeCornerRadiusDp = 26f
private const val TimelineParallelNodeCornerRadiusDp = 16f
private const val TimelineMainMinVisualWidthDp = 116f
private const val TimelineParallelMinVisualWidthDp = 86f
private const val TimelineNodeGapDp = 8f
private const val TimelineParallelNodeGapDp = 7f
private const val TimelineMainTrackCenterDp = 322f
private const val TimelineParallelFirstTrackCenterDp = 410f
private const val TimelineParallelTrackSpacingDp = 56f
private const val TimelineMapTopDp = 145f
private const val TimelineMapHeightDp = 120f
private const val TimelineMapMinWidthDp = 190f
private const val TimelineMapMaxWidthDp = 480f
private const val TimelineMapLabelTextSizePx = 22f
private const val TimelineMapPlaceholderTextSizePx = 20f
private val TimelineMapLabelColor = Color(0xFFFFF3C9) // design-style: fixed-figma-color warm map labels
private val TimelineMapPrimaryLabelColor = Color(0xFFFFFFFF) // design-style: fixed-figma-color primary polity label
private val TimelineMapPlaceholderLabelColor = Color(0xFFC8F4FF) // design-style: fixed-figma-color soft placeholder

private const val EventExplorerAttachmentId = "event_explorer"
private const val EventExplorerAttachmentPositionX = 0.10f
private const val EventExplorerAttachmentPositionY = 1.40f
private const val EventExplorerAttachmentPositionZ = -2.05f
private const val StageWidthDp = 1200
private const val StageHeightDp = 720
private const val ExplorerContentHorizontalInsetDp = 16
private const val ExplorerContentVerticalInsetDp = 18
private const val EventExplorerActionButtonWidthDp = 116
private const val EventSpacingDp = 48
private const val TimelineInitialTopOffsetSlots = 5.6f
private const val DynastyQuickIndexWidthDp = 26
private const val DynastyLabelWidthDp = 34
private const val EventItemHitHeightDp = 42
private const val MaxVisibleRegions = 900
private const val TerritoryMapSourceInfoText =
    "本地图基于 Cliopatria 历史政权地理数据，结合事件年份与中国历史资料整理生成。古代疆域多为势力范围或概略边界，可能存在时点和边界误差，仅供历史浏览参考，不构成现代领土主张或测绘依据。"

private val SpatialTextPrimary = Color(0xFFF7FBFF) // design-style: fixed-figma-color light mixed-stage primary text
private val SpatialTextSecondary = Color(0xFFD8E8F7) // design-style: fixed-figma-color light mixed-stage secondary text
private val SpatialTextTertiary = Color(0xFFAEC6DC) // design-style: fixed-figma-color light mixed-stage tertiary text
private val WarmAccent = Color(0xFFFFE7A6) // design-style: fixed-figma-color warm historical metadata
private val CoolAccent = Color(0xFFBCEEFF) // design-style: fixed-figma-color neutral event type
private val LightSurface = Color(0xFFEAF6FF) // design-style: fixed-figma-color translucent mixed-stage surface
private val MintAccent = Color(0xFFB8F7E7) // design-style: fixed-figma-color ruler tag mint
private val MilitaryAccent = Color(0xFFFF8B8B) // design-style: fixed-figma-color military event type
private val PoliticalAccent = Color(0xFFFFD166) // design-style: fixed-figma-color political event type
private val InstitutionAccent = Color(0xFF9DD6FF) // design-style: fixed-figma-color institution event type
private val CultureAccent = Color(0xFFD8B4FF) // design-style: fixed-figma-color culture event type
private val DiplomacyAccent = Color(0xFF95F0C8) // design-style: fixed-figma-color diplomacy event type
private val DisasterAccent = Color(0xFFFFA05C) // design-style: fixed-figma-color disaster event type
private val InventionAccent = Color(0xFFA8F0FF) // design-style: fixed-figma-color invention event type
private val DeepMapSurface = Color(0xFF07111D) // design-style: fixed-figma-color map dark surface
private val MapCanvasSurface = Color(0xFF1B2930) // design-style: fixed-figma-color map muted dark canvas
private val ExplorerBackdropSurface = Color(0xFF617784) // design-style: fixed-figma-color light mist-blue stage backing
private val CoastlineColor = Color(0xFF87ADBA) // design-style: fixed-figma-color basemap coastline
private val WaterLineColor = Color(0xFF6EAFC5) // design-style: fixed-figma-color basemap water line
private val CountryFill = Color(0xFF273843) // design-style: fixed-figma-color modern country fill
private val CountryBorderColor = Color(0xFF78909A) // design-style: fixed-figma-color modern country border
private val ProvinceFill = Color(0xFF334841) // design-style: fixed-figma-color modern province fill
private val ProvinceBorderColor = Color(0xFF8BA69D) // design-style: fixed-figma-color modern province border
private val WorldTerritoryFallbackColor = Color(0xFF8EA0B8) // design-style: fixed-figma-color world territory fallback
private val UnassignedRegionColor = Color(0xFFB6C6D6) // design-style: fixed-figma-color unassigned map region
private val HighContrastPolityPalette = listOf(
    Color(0xFFFFD84D), // design-style: fixed-figma-color polity amber
    Color(0xFF45D8FF), // design-style: fixed-figma-color polity cyan
    Color(0xFFFF5FA2), // design-style: fixed-figma-color polity magenta
    Color(0xFF7CFF6B), // design-style: fixed-figma-color polity lime
    Color(0xFFFF8A3D), // design-style: fixed-figma-color polity orange
    Color(0xFFB68CFF), // design-style: fixed-figma-color polity violet
    Color(0xFF5EE6B5), // design-style: fixed-figma-color polity mint
    Color(0xFFFF6B61), // design-style: fixed-figma-color polity coral
    Color(0xFF8DBBFF), // design-style: fixed-figma-color polity blue
    Color(0xFFEFFF5A), // design-style: fixed-figma-color polity yellow
    Color(0xFFFF9DE8), // design-style: fixed-figma-color polity pink
    Color(0xFF4DFFDF), // design-style: fixed-figma-color polity aqua
)
private val WorldPolityPalette = listOf(
    Color(0xFFB78A45), // design-style: fixed-figma-color world polity amber
    Color(0xFF4F9CAE), // design-style: fixed-figma-color world polity cyan
    Color(0xFFA66AA0), // design-style: fixed-figma-color world polity mauve
    Color(0xFF779D56), // design-style: fixed-figma-color world polity green
    Color(0xFFB06F52), // design-style: fixed-figma-color world polity clay
    Color(0xFF7787BC), // design-style: fixed-figma-color world polity blue
    Color(0xFF5CA186), // design-style: fixed-figma-color world polity teal
    Color(0xFF9D8048), // design-style: fixed-figma-color world polity ochre
    Color(0xFF8974B6), // design-style: fixed-figma-color world polity violet
    Color(0xFFA17964), // design-style: fixed-figma-color world polity rust
    Color(0xFF6E9E9A), // design-style: fixed-figma-color world polity sea
    Color(0xFF9B8D4A), // design-style: fixed-figma-color world polity olive
)
