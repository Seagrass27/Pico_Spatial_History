# SpatialHistoryApp Agent Guide

## Project State

This is a PICO Spatial SDK Android app for exploring Chinese history. The current direction is a Stage-based spatial timeline with:

- A draggable glowing dynasty timeline floating in space with no visible backing panel.
- Proportional dynasty segments based on dynasty duration.
- Stage `AttachmentPanel` content used as a transparent carrier for the timeline.
- Real-device visual-center tuning: retain identity rotation so both panels stay parallel to the initial forward view. The Timeline is at `X=0`, `Y=1.25m`; the dynasty explorer is at `X=0.10m`, `Y=1.40m`. These positions account for the Timeline's often-empty parallel-polity tracks and the explorer's asymmetric content balance.
- The dynasty explorer has an optional mist-blue backing board that fills its 1200 × 720dp view; its content is inset by 16dp horizontally and 18dp vertically so the board remains visibly larger than the content.
- Data loaded from JSON assets copied from the project root.
- Modern reference basemap (2026-10-20): `basemap/modern_reference.geojson` uses the user-provided Tianditu 34-province download as the China authority and clips only modern foreign Natural Earth faces against it. CHN/TWN/HKG/MAC are not foreign regions. Keep this independent from every historical layer; use `ModernBaseMapParser` and cached `ModernBaseMapPaths`, never modify the shared historical extractors. Full source coordinates, interior rings and auxiliary lines are retained, with deduplicated modern boundary strokes.
- Run `python3 tools/validate_modern_reference_basemap.py` after modern-map changes. See `tools/MODERN_BASEMAP.md` for provenance, rebuild instructions, immutable historical hashes, camera compatibility and redistribution caveats. No modern-data publication authorization or map approval is implied.
- The launcher icon now uses the same Tianditu China geometry, projected with China Albers (25/47 degree standard parallels), not the legacy illustrated map. `assets/app_icon/` preserves the original source plate and an imagegen-inpainted clean parchment plate. Outer red/gold pixels and the seal are restored from the original. `tools/build_app_icon.mjs` generates the opaque plate, transparent geographic foreground, flat compatibility icon and foreground SDF; use `--python <Python with shapely/scipy/pyproj> --node-modules <directory containing sharp> --apply` to rebuild. Native PICO icon arrays contain two matching layer/SDF entries; shadows and hover depth remain system-owned.
- Icon compatibility: both icon arrays follow the official 0.13 template's **foreground 1 first, opaque background 0 last** order. SDF grayscale must be stored identically in **R=G=B=A**, not opaque alpha. The China main-map subject is about 858px wide. At the user's request, the separate South China Sea inset, its border and label are omitted from the icon only; all source geography and in-app maps remain unchanged. `validate_app_icon.mjs` guards order, RGBA distance encoding, map size, removed-inset area and original decoration pixels.

## Structure

- `app/src/main/java/com/example/spatialhistory/Main.kt`: Spatial entry point. Keep `DefaultStage { PicoTheme { ... } }`.
- `app/src/main/java/com/example/spatialhistory/content/HomePage.kt`: Current Stage timeline UI.
- `app/src/main/java/com/example/spatialhistory/data/`: Lightweight data models and JSON asset repository.
- `app/src/main/assets/*.json`: Runtime data files used by the app.
- `app/src/main/assets/timeline.json`: Runtime timeline structure, including Song parallel polities.
- `app/src/main/assets/timeline_outlines/`: Runtime GeoJSON dynasty territory outlines used by the Stage timeline; keep this in sync with the contextual source folder.
- `app/src/main/assets/events_full.json`: Runtime event-explorer data. `timelinePeriodId` controls the explorer’s period grouping independently of political ownership; `sequenceInYear` is an optional non-negative order for events whose source date is only a year but whose within-year history is known. Only an explicit `polityRelations` array represents a complete political-subject relationship and unlocks the in-app “涉事政权” cards. Each relation has a stable `relationType` plus its Chinese display `role`; each participant has an optional `figureId`, optional `polityId`, display `role`, and optional exact `rulerTermId`. A fully linked event must use `rulerTermId` for its key ruler participants (which must also have a `figureId`) and must have a default map view with bound `focusPolityIds`. `mapViews.default.representedPolityIds` is the event’s explicit cartographic claim: it must include every map-required `primary` / `opponent` / `ally` / `subject` / `target` polity and each must be bound in that frame. Older events may use a term-only participant until the figure record is added.
- `app/src/main/assets/territory_polity_bindings.json`: Canonical `frameId + GeoJSON featureId -> polityId` bindings. The active runtime assets were deliberately rolled back on 2026-07-28 from a rejected low-precision whole-map migration; they retain older curated overlays and are a baseline only, not a release-complete map package. The next migration must follow `tools/history_completion_contract.json` and must never reintroduce a capital-sized overlay, rectangle, or unsourced actor envelope.
- `app/src/main/assets/territorial_presence_periods.json`: Independent, time-bounded cartographic-presence contract. Keep it separate from `polities_full.json`: a polity defines its identity once, while these periods define when its substantiated territory or operational-control region must remain represented on every event map. This prevents an ongoing polity (for example 刘备势力) from disappearing on an unrelated event. Use the narrowest historically supportable mode (`continuous-regional-control` or `continuous-regional-or-operational-control`), timeline range, and cited transition event.
- `app/src/main/assets/polities_full.json`: Canonical polity registry. Do not use a timeline period ID as a substitute for an actual polity ID.
- `app/src/main/assets/rulerships_full.json`: Canonical, single time-bounded authority table. It contains emperors (`authorityType: emperor`) and non-emperor sovereigns/leaders (`sovereign` / `leader`) alike. Link `figureId` whenever one exists; its absence is allowed only for a term-only legacy participant awaiting a full person record. Events select an exact title/term through `participants[].rulerTermId`; never reintroduce a second emperor dataset or event-level emperor reference array.
- `tools/validate_history_relations.py`: Cross-file ID and completeness validator. Run it before adding a fully linked event: `python3 tools/validate_history_relations.py`.
- `tools/validate_map_presentation.py`: Release guard for the user-visible map chain. It verifies `event focus -> canonical binding -> legend click target -> highlighted geometry`, forbids legacy curated overlays, and requires an explanatory label/basis for any regional reconstruction. Run it with `python3 tools/validate_map_presentation.py` after any event, map, binding, or `HomePage.kt` presentation change.
- `tools/rebuild_completed_scope_maps.py`: Rejected 2026-07-28 attempt at a whole-map migration. Do not run it: it introduced low-precision rectangular control areas, insufficient lifecycle checks, and a weaker topology model. Its output is retained only under `artifacts/rolled_back_whole_map_reconstruction_20260728/` for diagnosis and rollback comparison.
- `tools/history_completion_contract.json`: Non-regression contract consolidated from the full user conversation, `HISTORY_MAP_HANDOFF.md`, and existing project rules. It governs all-dynasty event coverage, main-dynasty timeline assignment, figures/rulers/polity relations, temporal map states, exact before/after maps, no-overlap topology, labels/focus, visual non-regression, backups, and release gates.
- `tools/validate_historical_map_truth.py`: Truth-level gate added after the rejected migration. It rejects absent primary timeline placement, missing territorial-change declarations, missing pre/post maps, lifecycle violations, positive-area China overlap, rectangular control geometry, and technical prose leaked into polity notes. It is expected to fail until every dynasty is fully migrated; never describe a scope as complete until it passes.
- `tools/historical_event_coverage_extension.json`: Source-reviewed all-dynasty baseline extension. The audit merges it with the original manifest and explicitly exposes missing or misdated major events; it is not a substitute for completing their relations and maps.
- `tools/audit_event_polity_map_coverage.py`: Relationship-to-map completion gate. It checks that every core political relation (`primary`, `opponent`, `ally`, `subject`, `target`) has a bound map geometry and is declared in `representedPolityIds`; for an explicitly declared territorial change it correctly accepts a defeated/ceded polity on the `before` view and its successor on the `after`/`default` view, rather than demanding an impossible same-map overlap. Run it with selected `--timeline-period` / `--dynasty-id` and `--strict` before calling that batch complete. It intentionally does not claim completeness for legacy events that have not yet gained explicit relations.
- `tools/validate_territorial_continuity.py`: Complementary continuity gate. It checks every event map falling in an active territorial-presence period, including maps for unrelated events; both the canonical binding and `representedPolityIds` must be present. Run it with the same `--timeline-period` / `--dynasty-id` scope and `--strict` whenever a polity has an ongoing territory or operational-control phase.
- `tools/historical_event_coverage_manifest.json` + `tools/audit_historical_event_coverage.py`: Human-reviewed minimum major-event baseline, anchored to primary-source catalogues. A scope can be called historically coverage-complete only when every reference is linked to a correctly dated app event. Use `--scope <id> --strict`; use `--strict --require-all-dynasties` only for a whole-app release, which correctly fails until every dynasty has been source-reviewed. Never infer a coverage percentage for an unreviewed dynasty merely from its raw event count.
- `tools/audit_history_map_coverage.py`: Map-coverage inventory and release gate. It deliberately distinguishes cartographic features (all must have a valid `china`/`world` context, but do not all need canonical app polity IDs) from event-linked political subjects. Run `python3 tools/audit_history_map_coverage.py` for the staged inventory and `python3 tools/audit_history_map_coverage.py --strict` before declaring a batch complete. A default event map must use a frame containing its event year; any exception requires reviewed `reuseEvidence` with `status: "verified-unchanged"` and a historical basis. Do not silently reuse a nearby frame.
- `tools/map_fact_builder.py`: Reproducible Cliopatria v0.1.3 fact-layer builder preserved from the original local map build. It is the shared China/world classification and no-positive-overlap policy implementation.
- `tools/generate_event_year_frame.py`: Generates a single new, independently sourced event-year GeoJSON frame and updates the runtime index plus compact catalogue. It must be run with `/private/tmp/geoenv/bin/python`; use `--dry-run` first. It deliberately refuses a year that already has a frame and does not fabricate China-transition geometry. For example, `researched-320-229` was generated this way for Sun Quan's 229 proclamation; it contains 4 China-context and 38 world-context features, with zero invalid geometries and zero positive overlaps.
- `tools/build_transition_event_frame.py` + `tools/transition_frame_specs.json`: The only route for a reviewed political handover map when the source lacks a same-year China polygon. It rebuilds the world layer for the event year, records the source validity and geometry basis of every transition feature, and refuses invalid/overlapping output. `mergeSourceFeatures` may only union named, same-year source polygons into a documented successor polity; it is for verified conquest/succession states and must never draw a rectangle, capital buffer, or inferred envelope. The current Chu-Han, 196 Cao Cao, 8 Wang Mang regency, 25 Guangwu, and Qin-unification dry-run examples are explicit transition frames—not silent nearest-year reuse.
- `tools/complete_chuhan_han_sanguo.py`: Idempotent completion migration for the current Qin / Chu-Han / Han (including Xin and late Han) / Three Kingdoms scope (88 target events), plus reproducible map-contract repairs for four legacy early-Western-Jin events. The completed release audit therefore covers 92 relation-complete events. Keep `cao_cao_regime` (196–220) distinct from `caowei` (from 220); `Cao Cao` source geometry can bind to Cao Wei only from 220. Naming policy: formal historical states retain their historical names; pre-state personal military-political actors use the single suffix “势力”, consistently in cards, relations, legend, and map label.
- `tools/curate_late_han_actor_maps.py` + `tools/curated_actor_overlay_specs.json`: Legacy pre-migration curator retained only for rollback evidence. Do not run it on current assets. Its reviewed localities were frozen into `tools/full_territory_actor_specs.json` and are now expanded only through `rebuild_completed_scope_maps.py` into clearly labelled regional control/operation footprints.
- `tools/audit_history_map_coverage.py --timeline-period chu_han_transition --timeline-period han --timeline-period three_kingdoms --timeline-period western_jin --strict`: Release gate for the currently completed scope. It reports 92/92 default maps, distinguishing source-exact frames, documented transition frames, and reviewed actor overlays. Pair it with `audit_event_polity_map_coverage.py --strict` to prove that every event’s core political subjects are actually represented in its map.
- `tools/complete_northern_southern_dynasties.py`, `tools/complete_song_relations.py`, and `tools/complete_qing_relations.py`: Idempotent data migrations for the completed later batches. Together with `tools/complete_liubei_territorial_continuity.py`, they establish explicit relations, figures, exact ruler terms, presence periods, map bindings, and actor overlays. The completed batches are: 56 南北朝 events, 39 宋—辽—夏—金—蒙古/元 parallel-period events, and 42 后金/清 events (the pre-1644 events deliberately stay on the Ming main timeline); do not rerun a migration without its matching overlay specification and all validation gates.
- `tools/migrate_rulers.py`: Historical one-off importer, retained only to reproduce the merge from a pre-unification backup. It is not a runtime tool and expects `emperors_full.json` to be restored temporarily from that backup.
- `backups/history_relation_foundation_20260726/`: Pre-change copies of the event-map foundation files. Preserve this backup until the wider historical-data migration is accepted.
- `backups/relationship_layer_upgrade_20260727/`: Complete pre-upgrade snapshot of the code and assets touched by the relationship-layer migration. Preserve it until the migration is accepted.
- `backups/relation_presentation_refinement_20260727/`: Snapshot before the explicit-political-relation display and ruler/person de-duplication refinement.
- `backups/relationship_layer_phase2_20260727/`: Snapshot before relation-layer phase two: typed event roles, exact rulership references, canonical map bindings, and the Chu-Han sample.
- `backups/ruler_unification_period_data_20260727/`: Complete snapshot immediately before the unified ruler-term migration and the Chu-Han/Three Kingdoms enrichment. Preserve it for rollback and for reproducing the one-off importer.
- `backups/real_device_layout_and_topic_scope_20260727/`: Snapshot before correcting real-device panel placement and adding topic entry scopes; preserve it until both are accepted on device.
- `backups/map_coverage_foundation_20260727/`: Snapshot before the map-coverage audit foundation. It contains the event data, frame index, relation validator, and this handoff file; preserve it through the staged map backfill.
- `backups/chuhan_han_sanguo_completion_20260727/`: Full pre-completion snapshot for the Chu-Han / Han / Three Kingdoms data migration, plus pre-metadata-refresh copies of its newly created transition maps. Preserve it until the historical review is accepted.
- `backups/late_han_map_and_order_correction_20260728/`: Pre-change snapshot for the 鸿门宴/分封地图归属、晚汉事件主体地图、曹操集团/曹魏时段和220年事件排序修正。保留至该轮历史审阅验收。
- `backups/map_presentation_and_actor_refinement_20260728/`: Pre-change snapshot for the canonical map-label/legend-focus contract, naming normalization, locality-envelope actor geometry, and presentation validator. Preserve it until this round is accepted.
- `backups/event_polity_map_completeness_20260728/`: Pre-change snapshot for the East Han actor-map correction, historical-coverage baseline, Qin/Han/Three Kingdoms/Jin map-relation completion, and the associated validation tools. Preserve it until this review is accepted.
- `backups/territorial_continuity_nbs_qing_song_20260728/`: Full pre-change snapshot for the continuing-territory contract and the 南北朝、宋、清 data/map completion. Preserve it until this review is accepted.
- `backups/full_map_reconstruction_20260728/`: Complete snapshot immediately before the whole-map semantic migration. Preserve it as the rollback point for the 200 rebuilt event-year maps.
- Current assets contain 440 events, 106 polities, 330 ruler terms, 599 canonical territory bindings, and 378 territory frames. 288/440 events currently have default maps. The 2026-07-29 Five Dynasties/Liao migration has a strict per-event pass for 24 events (relations, truth, political-subject coverage, and continuity), using seven new independent or documented transition whole-map frames; the remaining unresolved events in that scope are `event_houliang_001`, `event_houzhou_005`, `event_houzhou_006`, `event_liao_009`, and `event_liao_011`. Do not call the whole scope release-complete until those five, the global legacy-presentation debt, and all remaining dynasties pass the new truth contract. The rejected 200-frame whole-map output is not active and must not be used as a source.
- Root `*.json`: Source copies of the history data supplied by the user.
- Root `timeline_outlines_researched/`: Source copies for researched timeline territory outlines.
- Root `timeline_mvp_revised_assets/`: Current source copies for the revised timeline and outlines, including Song parallel polity outlines.
- Root `timeline_mvp_contextual_assets/`: Current source copies for contextual timeline outlines; `isPrimary=true` marks the card polity and `visualRole=context` marks reference polities.

## Spatial SDK Choices

- Container: `DefaultStage` with `pico.spatial.stage.style="1"` Mixed, because the entry experience is free spatial content rather than a bounded window.
- Do not add a visible root panel/background for the initial timeline. The timeline should read as luminous spatial content, not as a card or window.
- Local emulator runtime should use `Pico_Emulator_0_13` and Gradle PICO dependencies are aligned to `0.13.3`. The connected device has Spatial Runtime `0.14.0.0-master.20260628`, which is newer than the project SDK; do not downgrade Gradle back to `0.12.2`, because that only matches the old 0.12 emulator.
- 2D UI must use SpatialUI components and theme roles. Wrap every window tree in `PicoTheme`.
- Material/Material3 is forbidden. Do not add `androidx.compose.material`, `androidx.compose.material3`, `MaterialTheme`, or `Scaffold`.
- Custom clickable UI must use `Modifier.spatialHoverEffect`, `LocalIndication.current`, and shared `controllerHapticFeedback`.

## Git And Worktree Strategy

Keep `main` stable and only merge verified features. Use one branch/worktree per feature.

Suggested next branches:

- `feature/timeline-mvp`: current branch, Stage timeline MVP.
- `feature/timeline-polish`: better glow, snapping, range markers, selected dynasty focus, and labels that do not become a panel.
- `feature/history-map`: map/capital/location visualization using event coordinates.
- `feature/dynasty-detail-stage`: emperor/event detail as spatial overlays or secondary attachments after timeline selection.
- `feature/data-tools`: validation and import tooling for the JSON datasets.

Example worktree flow:

```bash
git worktree add ../Spatial_History_App_timeline_polish -b feature/timeline-polish main
git worktree add ../Spatial_History_App_history_map -b feature/history-map main
```

## Build And Verify

Use the Android Studio JBR and local Android SDK when running from shell:

```bash
JAVA_HOME=/Users/suntieyang/Applications/Android\ Studio.app/Contents/jbr/Contents/Home \
ANDROID_HOME=/Users/suntieyang/Library/Android/sdk \
./gradlew assembleDebug
```

Run the SpatialUI design-style verifier after UI edits:

```bash
/Users/suntieyang/.codex/plugins/cache/pico-xr/pico-spatial-agentic-tools/0.3.0/skills/spatial-ui-design-style/scripts/verify-design-style.sh app
```

Android Studio may still need "Sync Project with Gradle Files" after fresh scaffold or Gradle changes.
