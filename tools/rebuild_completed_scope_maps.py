#!/usr/bin/env python3
"""Rebuild the completed history scopes as full event-year maps.

This replaces the former ``curated-event-actor-overlay`` implementation.
Every selected frame is recreated from the event year's complete world map,
then its Chinese political layer is semantically rebuilt from the bundled
historical-basemap library and directly attributable source-polity geometry.

Short-lived armies and revolts do not have defensible sovereign borders.  For
them the migration retains the already-reviewed historical evidence but turns
the locality seeds into a labelled *regional control / operational footprint*.
The footprint is deliberately non-circular, its provenance remains visible in
the data, and it is never labelled as a national border.

CHGIS is intentionally not read here.  The local CHGIS copy is verification
only and must not be distributed with the application under its EULA.

Run after a full backup:

    /private/tmp/geoenv/bin/python tools/rebuild_completed_scope_maps.py --capture-seeds
    /private/tmp/geoenv/bin/python tools/rebuild_completed_scope_maps.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any

from shapely.geometry import box, mapping, shape
from shapely.ops import unary_union

import map_fact_builder as builder


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
INDEX_PATH = ASSETS / "historical_territories_researched_index.json"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"
BINDINGS_PATH = ASSETS / "territory_polity_bindings.json"
PRESENCE_PATH = ASSETS / "territorial_presence_periods.json"
ACTOR_SPECS_PATH = ROOT / "tools" / "full_territory_actor_specs.json"
BASEMAP_PATH = ROOT / "tools" / "sources" / "historical_basemap_china_library.geojson"
SOURCE_PATH = Path("/private/tmp/cliopatria-source/cliopatria_polities_only.geojson")
ZH_CACHE_PATH = Path("/private/tmp/cliopatria_zh_titles.json")

# Ming is included because this completed batch covers the Ming–Qing transition
# (Jianzhou Jurchens, Later Jin and the 1644 handover) as well as Qing itself.
TARGET_PERIODS = {
    "chu_han_transition",
    "han",
    "three_kingdoms",
    "eastern_jin_sixteen_kingdoms",
    "northern_southern_dynasties",
    "song",
    "ming",
    "qing",
}

# Direct source labels that are politically unambiguous at the specified time.
# The source label is kept as provenance; canonicalPolityId controls App links.
SOURCE_CANONICAL_NAMES: dict[str, tuple[str, ...]] = {
    "Xia": ("huxia",),
    "Northern Liang": ("beiliang",),
    "Northern Han": ("beihan",),
    "Southern Tang": ("nantang",),
    "Later Zhou": ("houzhou",),
    "Kingdom of Tungning": ("tungning",),
    "Yuan Dynasty": ("yuan",),
    "Southern Ming": ("nanming",),
    "Taiping Heavenly Kingdom": ("taiping",),
    "Qing Dynasty": ("qing",),
    "Later Jin Dynasty": ("later_jin", "qing"),
    "Ming Dynasty": ("ming",),
    "Northern Wei": ("beiwei",),
    "Eastern Wei": ("dongwei",),
    "Western Wei": ("xiwei",),
    "Northern Qi": ("beiqi",),
    "Northern Zhou": ("beizhou",),
    "Liang Dynasty": ("nanliang",),
    "Chen Dynasty": ("nanchen",),
    "Southern Qi": ("nanqi",),
    "Liu Song Dynasty": ("liusong",),
    "Great Jin": ("jindyn",),
    "Liao Dynasty": ("liao",),
    "Western Xia": ("xixia",),
    "Sui Dynasty": ("sui",),
    "Cao Wei": ("caowei",),
    "Cao Cao": ("cao_cao_regime",),
    "Eastern Wu": ("sun_wu_regime", "dongwu"),
    "Shu Han": ("liubei_regime", "shuhan"),
    "Han Dynasty": ("xihan", "donghan"),
    "Qin Dynasty": ("qin",),
    "Xin Dynasty": ("xin",),
    "Western Chu": ("restored_chu", "western_chu"),
    "Li Zicheng": ("dashun",),
}

# The Three Feudatories were not a single independent state and have no
# source-polity boundary in the map source.  Their documented provincial
# control areas are therefore stored explicitly as a complete regional set,
# rather than being improvised from capital-centred circles.
MANUAL_ACTOR_SPECS = [{
    "seedId": "reviewed-san-fan-provincial-control-1673",
    "frameId": "",
    "year": 1673,
    "polityId": "san_fan",
    "nameZh": "三藩势力",
    "historicalContext": "china",
    "polityRole": "regional-rebellion-confederation",
    "seedMode": "attested-full-region",
    "historicalBasis": "三藩之乱初期，吴三桂据云南、贵州，耿精忠据福建，尚氏据广东；三者是相互呼应的地方军政势力而非统一主权国家。图层以三处可证实的省域控制范围完整呈现，不把后续扩张或未实际控制地区倒灌到1673年。",
    "seedGeometry": {
        "type": "MultiPolygon",
        "coordinates": [
            [[[96.5, 20.8], [107.3, 20.8], [107.3, 30.2], [96.5, 30.2], [96.5, 20.8]]],
            [[[108.8, 20.2], [117.8, 20.2], [117.8, 26.3], [108.8, 26.3], [108.8, 20.2]]],
            [[[115.8, 22.6], [121.1, 22.6], [121.1, 28.8], [115.8, 28.8], [115.8, 22.6]]],
        ],
    },
}]

# These retain their world-layer classification while gaining a canonical
# polity binding for event cards and legend focus.
WORLD_CANONICAL_NAMES = {
    "Second French Empire": "french_second_empire",
    "French Third Republic": "french_third_republic",
    "Empire of Japan": "japanese_empire",
    "German Empire": "german_empire",
    "Russian Empire": "russian_empire",
    "Tsardom of Russia": "tsardom_of_russia",
    "Kingdom of Great Britain": "british_empire",
    "British Empire": "british_empire",
    "Dzungar Khanate": "dzungar",
    "Xiongnu": "xiongnu",
    "Göktürk Khaganate": "turkic_khaganate",
    "Mongol Empire": "mongol_empire",
}

# The 1912 source record is a post-abdication national outline.  The event
# frame instead uses the separately reviewed provisional-government region,
# so including both would duplicate “中华民国” in one map.
SUPPRESSED_SOURCE_NAMES = {"Republic of China"}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                   separators=(",", ":") if compact else None) + "\n",
        encoding="utf-8",
    )


def event_point(event: dict[str, Any]) -> tuple[int, int]:
    return int(event["year"]), int(event.get("sequenceInYear", 0))


def canonical_for_source(name: str, year: int) -> str | None:
    """Resolve time-sensitive conventional source labels without backdating."""
    if name == "Han Dynasty":
        return "xihan" if year <= 8 else "donghan" if year >= 25 else None
    if name == "Cao Cao":
        return "cao_cao_regime" if year < 220 else "caowei"
    if name == "Eastern Wu":
        return "sun_wu_regime" if year < 229 else "dongwu"
    if name == "Shu Han":
        return "liubei_regime" if 208 <= year < 221 else "shuhan" if year >= 221 else None
    if name == "Later Jin Dynasty":
        return "later_jin" if year < 1636 else "qing"
    if name == "Western Chu":
        return "restored_chu" if year <= -206 else "western_chu"
    candidates = SOURCE_CANONICAL_NAMES.get(name, ())
    return candidates[0] if len(candidates) == 1 else None


def canonical_for_basemap(basemap_id: str, year: int) -> str:
    if basemap_id == "caowei" and year < 220:
        return "cao_cao_regime"
    if basemap_id == "dongwu" and year < 229:
        return "sun_wu_regime"
    if basemap_id == "shuhan" and year < 221:
        return "liubei_regime"
    if basemap_id == "qing" and year < 1636:
        return "later_jin"
    return basemap_id


def selected_frames(events: list[dict[str, Any]], target_periods: set[str]) -> tuple[dict[str, list[dict[str, Any]]], set[str]]:
    by_frame: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        if event.get("timelinePeriodId") not in target_periods:
            continue
        for view in event.get("mapViews", {}).values():
            if isinstance(view, dict) and isinstance(view.get("frameId"), str):
                by_frame[view["frameId"]].append(event)
    return dict(by_frame), {event["id"] for rows in by_frame.values() for event in rows}


def capture_actor_specs(index: dict[str, Any], bindings: list[dict[str, Any]]) -> dict[str, Any]:
    """Freeze reviewed seed evidence before removing legacy overlay features."""
    frames = {row["id"]: row for row in index.get("frames", []) if isinstance(row, dict) and isinstance(row.get("id"), str)}
    canonical_by_feature = {
        (row.get("frameId"), row.get("featureId")): row.get("polityId")
        for row in bindings
        if isinstance(row, dict)
        and isinstance(row.get("frameId"), str)
        and isinstance(row.get("featureId"), str)
        and isinstance(row.get("polityId"), str)
    }
    document: dict[str, Any] = {
        "schemaVersion": 1,
        "purposeZh": "整图迁移所需的短期势力史料种子；由迁移前的审校图层固化，生成时只构建完整控制／活动区域，不再生成局部圆形补丁。",
        "sourceDisclosureZh": "该文件不包含 CHGIS 数据；其中几何只是原有审校事件地图的活动地点种子。",
        "specs": [],
    }
    for frame_id, frame in frames.items():
        path = FRAME_DIR / Path(frame["path"]).name
        if not path.exists():
            continue
        collection = read_json(path)
        for feature in collection.get("features", []):
            props = feature.get("properties", {})
            temporal_status = props.get("temporalStatus")
            if temporal_status not in {"curated-event-actor-overlay", "historical-transition-generalization"}:
                continue
            polity_id = (
                props.get("canonicalPolityId")
                or props.get("polityId")
                or canonical_by_feature.get((frame_id, props.get("id")))
            )
            if not isinstance(polity_id, str) or not feature.get("geometry"):
                continue
            document["specs"].append({
                "seedId": props.get("id"),
                "frameId": frame_id,
                "year": int(frame.get("snapshotYear") or frame.get("eventYears", [0])[0]),
                "polityId": polity_id,
                "nameZh": props.get("polityDisplayNameZh") or props.get("nameZh"),
                "historicalContext": props.get("historicalContext", "china"),
                "polityRole": props.get("polityRole", "historical-actor"),
                "seedMode": "whole-transition-boundary" if temporal_status == "historical-transition-generalization" else "regional-actor",
                "historicalBasis": props.get("historicalBasis", "原事件地图已审校的史料依据。"),
                "seedGeometry": feature["geometry"],
            })
    document["specs"].sort(key=lambda row: (row["polityId"], row["year"], row["seedId"] or ""))
    return document


def source_feature(record: dict[str, Any], row_index: int, year: int, zh_cache: dict[str, str], *, canonical: str, context: str = "china") -> dict[str, Any] | None:
    feature = builder.feature_from_record(record, row_index, year, zh_cache, context=context)
    if not feature:
        return None
    props = feature["properties"]
    props.update({
        "canonicalPolityId": canonical,
        "polityDisplayNameZh": props.get("nameZh"),
        "historicalContext": context,
        "sourceGeometryMode": "source-whole-polity-boundary",
        "representationMode": "whole-polity-territory",
        "representationLabelZh": "完整政权疆域（事件年来源边界）",
        "temporalStatus": "whole-map-source-polity",
        "displayPriority": 180,
    })
    return feature


def library_features(library: list[dict[str, Any]], year: int, polity_names: dict[str, str]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for raw in library:
        props = raw.get("properties", {})
        if not (isinstance(props.get("validFrom"), int) and isinstance(props.get("validTo"), int)):
            continue
        if props["validFrom"] <= year <= props["validTo"]:
            canonical = canonical_for_basemap(str(props.get("id")), year)
            if canonical in polity_names:
                grouped[canonical].append(raw)
    result: list[dict[str, Any]] = []
    for canonical, rows in grouped.items():
        merged = unary_union([shape(row["geometry"]) for row in rows])
        source_props = rows[0]["properties"]
        historical_context = "world" if canonical in set(WORLD_CANONICAL_NAMES.values()) else "china"
        result.append({
            "type": "Feature",
            "properties": {
                "id": f"historical-basemap-{canonical}-{year}",
                "nameZh": polity_names[canonical],
                "nameEn": source_props.get("nameEn", polity_names[canonical]),
                "polityDisplayNameZh": polity_names[canonical],
                "canonicalPolityId": canonical,
                "historicalContext": historical_context,
                "source": "Historical Basemaps project library",
                "sourceName": source_props.get("sourceEntity") or source_props.get("nameEn"),
                "sourceYear": source_props.get("sourceYear"),
                "sourceConfidence": source_props.get("confidence"),
                "sourceGeometryMode": "historical-basemap-whole-polity-boundary",
                "representationMode": "whole-polity-territory",
                "representationLabelZh": "完整政权疆域（历史底图来源）",
                "historicalBasis": "按事件年选择历史底图政权边界；底图自身的来源年份与置信度保留在 sourceYear/sourceConfidence。",
                "geometryBasis": "historical-basemap-whole-polity-boundary",
                "temporalStatus": "whole-map-historical-basemap",
                "displayPriority": 190,
            },
            "geometry": mapping(merged),
        })
    return result


def regional_actor_feature(spec: dict[str, Any], year: int, polity_names: dict[str, str]) -> dict[str, Any]:
    """Turn a reviewed locality seed into a non-circular regional footprint."""
    seed = shape(spec["seedGeometry"])
    min_x, min_y, max_x, max_y = seed.bounds
    # A convex, expanded envelope represents the entire attested operational
    # region around the reviewed centres.  It is intentionally a regional
    # reconstruction, not a claim of exact provincial or national borders.
    span_x, span_y = max_x - min_x, max_y - min_y
    margin_x = min(2.4, max(0.55, span_x * 0.32))
    margin_y = min(2.0, max(0.48, span_y * 0.32))
    is_transition = spec.get("seedMode") == "whole-transition-boundary"
    is_full_region = spec.get("seedMode") == "attested-full-region"
    footprint = seed if (is_transition or is_full_region) else box(min_x - margin_x, min_y - margin_y, max_x + margin_x, max_y + margin_y)
    polity_id = spec["polityId"]
    return {
        "type": "Feature",
        "properties": {
            "id": f"reconstructed-{polity_id}-{year}-{hashlib.sha1(str(spec['seedId']).encode()).hexdigest()[:8]}",
            "nameZh": polity_names[polity_id],
            "nameEn": spec.get("nameZh") or polity_names[polity_id],
            "polityDisplayNameZh": polity_names[polity_id],
            "canonicalPolityId": polity_id,
            "historicalContext": spec.get("historicalContext", "china"),
            "source": "reviewed transition/source evidence" if is_transition else "reviewed event evidence → full regional reconstruction",
            "sourceGeometryMode": "reviewed-whole-territory-transition-boundary" if is_transition else "attested-regional-control-or-operation-reconstruction",
            "representationMode": "whole-polity-transition-boundary" if is_transition else "attested-regional-control-or-operation",
            "representationLabelZh": "政权交接时点的完整疆域（来源过渡边界）" if is_transition else "史料可证的完整控制／活动区域（区域重建，非精确国界）",
            "polityRole": spec.get("polityRole", "historical-actor"),
            "historicalBasis": spec.get("historicalBasis"),
            "geometryBasis": "reviewed-whole-territory-transition-boundary" if is_transition else "reviewed-event-localities-expanded-to-regional-footprint",
            "seedId": spec.get("seedId"),
            "temporalStatus": "whole-map-transition-boundary" if is_transition else "attested-regional-control-reconstruction",
            "displayPriority": 220 if is_transition else 260,
        },
        "geometry": mapping(footprint),
    }


def active_presence_ids(periods: list[dict[str, Any]], event: dict[str, Any]) -> set[str]:
    current = event_point(event)
    active: set[str] = set()
    for period in periods:
        if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
            continue
        start = (period.get("startYear"), period.get("startSequenceInYear", 0))
        end = (period.get("endYear"), period.get("endSequenceInYear", 0))
        if not all(isinstance(value, int) for value in (*start, *end)):
            continue
        before_end = current <= end if period.get("endInclusive") else current < end
        if start <= current and before_end and isinstance(period.get("polityId"), str):
            active.add(period["polityId"])
    return active


def nearest_actor_spec(specs: list[dict[str, Any]], polity_id: str, year: int, frame_id: str) -> dict[str, Any] | None:
    exact = [spec for spec in specs if spec["polityId"] == polity_id and spec["frameId"] == frame_id]
    if exact:
        return exact[0]
    candidates = [spec for spec in specs if spec["polityId"] == polity_id]
    return min(candidates, key=lambda spec: abs(spec["year"] - year), default=None)


def feature_ids_by_canonical(features: list[dict[str, Any]]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = defaultdict(list)
    for feature in features:
        props = feature.get("properties", {})
        canonical = props.get("canonicalPolityId")
        feature_id = props.get("id")
        if isinstance(canonical, str) and isinstance(feature_id, str):
            result[canonical].append(feature_id)
    return result


def rebuild_compact(index: dict[str, Any]) -> dict[str, Any]:
    catalogue: dict[str, dict[str, Any]] = {}
    frames: list[dict[str, Any]] = []
    for frame in index.get("frames", []):
        path = FRAME_DIR / Path(frame["path"]).name
        if not path.exists():
            continue
        collection = read_json(path)
        catalog_ids: list[str] = []
        for feature in collection.get("features", []):
            props = feature.setdefault("properties", {})
            catalog_id = props.get("catalogId") or builder.canonical_key(feature)
            props["catalogId"] = catalog_id
            catalogue[catalog_id] = feature
            catalog_ids.append(catalog_id)
        frames.append({
            "id": frame["id"], "eventYears": frame.get("eventYears", [frame.get("snapshotYear")]),
            "catalogIds": catalog_ids,
        })
    return {
        "schemaVersion": 4,
        "titleZh": "事件年历史疆域图层目录",
        "featureCatalog": catalogue,
        "frames": frames,
        "eventYearToFrame": index.get("eventYearToFrame", {}),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-seeds", action="store_true", help="freeze the legacy reviewed actor evidence before migration")
    parser.add_argument("--timeline-period", action="append", default=[], help="rebuild one named completed timeline period; repeat as needed")
    parser.add_argument("--from-year", type=int, help="limit a batch to frames at or after this event year")
    parser.add_argument("--to-year", type=int, help="limit a batch to frames at or before this event year")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    index = read_json(INDEX_PATH)
    if args.capture_seeds:
        specs = capture_actor_specs(index, read_json(BINDINGS_PATH).get("bindings", []))
        if not args.dry_run:
            write_json(ACTOR_SPECS_PATH, specs)
        print(json.dumps({"capturedActorSeeds": len(specs["specs"]), "path": str(ACTOR_SPECS_PATH), "dryRun": args.dry_run}, ensure_ascii=False, indent=2))
        return 0
    if not ACTOR_SPECS_PATH.exists():
        raise SystemExit("missing full_territory_actor_specs.json; run with --capture-seeds before migration")
    if not BASEMAP_PATH.exists() or not SOURCE_PATH.exists():
        raise SystemExit("missing historical basemap library or Cliopatria source")

    events = read_json(ASSETS / "events_full.json")
    target_periods = set(args.timeline_period or TARGET_PERIODS)
    unknown_periods = target_periods - TARGET_PERIODS
    if unknown_periods:
        raise SystemExit(f"periods are outside this completed-scope migration: {sorted(unknown_periods)}")
    frame_events, selected_event_ids = selected_frames(events, target_periods)
    frames_by_id = {row["id"]: row for row in index.get("frames", []) if isinstance(row, dict) and isinstance(row.get("id"), str)}
    if args.from_year is not None or args.to_year is not None:
        def in_year_window(frame_id: str) -> bool:
            frame = frames_by_id.get(frame_id, {})
            year = int(frame.get("snapshotYear") or frame.get("eventYears", [0])[0])
            return (args.from_year is None or year >= args.from_year) and (args.to_year is None or year <= args.to_year)
        frame_events = {frame_id: rows for frame_id, rows in frame_events.items() if in_year_window(frame_id)}
        selected_event_ids = {event["id"] for rows in frame_events.values() for event in rows}
    missing_frames = sorted(set(frame_events) - set(frames_by_id))
    if missing_frames:
        raise SystemExit(f"events reference absent frames: {missing_frames}")
    polities = {row["id"]: row["nameZh"] for row in read_json(ASSETS / "polities_full.json")}
    actor_specs = read_json(ACTOR_SPECS_PATH).get("specs", []) + MANUAL_ACTOR_SPECS
    presence_periods = read_json(PRESENCE_PATH).get("periods", [])
    library = read_json(BASEMAP_PATH).get("features", [])
    source = read_json(SOURCE_PATH).get("features", [])
    zh_cache = read_json(ZH_CACHE_PATH) if ZH_CACHE_PATH.exists() else {}
    records_by_name: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for row_index, record in enumerate(source):
        records_by_name[record["properties"]["Name"]].append((row_index, record))

    old_bindings = read_json(BINDINGS_PATH).get("bindings", [])
    kept_bindings = [row for row in old_bindings if row.get("frameId") not in frame_events]
    rebuilt_bindings: list[dict[str, str]] = []
    unresolved: list[str] = []
    rebuilt_count = 0

    for frame_id, frame_event_rows in sorted(frame_events.items(), key=lambda item: frames_by_id[item[0]].get("snapshotYear", 0)):
        frame = frames_by_id[frame_id]
        year = int(frame.get("snapshotYear", frame_event_rows[0]["year"]))
        required: set[str] = set()
        event_priority: dict[str, int] = {}
        # In handover and dependency events, a disappearing court or a
        # garrison can lie inside a successor/overlord's broad territory.  It
        # must win the rendering cut so that it remains inspectable; the broad
        # polity still retains all territory outside that precisely relevant
        # event region.  This is a rendering priority, never a sovereignty
        # ranking.
        relation_priority = {"target": 450, "subject": 445, "opponent": 440, "primary": 430, "ally": 415, "context": 390}
        for event in frame_event_rows:
            required.update(active_presence_ids(presence_periods, event))
            for relation in event.get("polityRelations", []):
                if not isinstance(relation, dict) or not isinstance(relation.get("polityId"), str):
                    continue
                relation_type = relation.get("relationType")
                if relation_type in relation_priority:
                    polity_id = relation["polityId"]
                    event_priority[polity_id] = max(event_priority.get(polity_id, 0), relation_priority[relation_type])
            for view in event.get("mapViews", {}).values():
                if not isinstance(view, dict) or view.get("frameId") != frame_id:
                    continue
                required.update(value for value in view.get("representedPolityIds", []) if isinstance(value, str))
                required.update(value for value in view.get("focusPolityIds", []) if isinstance(value, str))

        # Start with the full world state for this exact event year.  Source
        # labels recognised as Chinese historical polities are held back until
        # their canonical mapping can be applied below.
        world = builder.world_features(year, source, zh_cache)
        features: list[dict[str, Any]] = library_features(library, year, polities)
        canonical_present = set(feature_ids_by_canonical(features))
        deferred_source_names = set(SOURCE_CANONICAL_NAMES) | set(WORLD_CANONICAL_NAMES) | SUPPRESSED_SOURCE_NAMES
        for item in world:
            props = item["properties"]
            source_name = str(props.get("sourceName", ""))
            canonical = canonical_for_source(source_name, year) or WORLD_CANONICAL_NAMES.get(source_name)
            if source_name in deferred_source_names:
                if canonical and canonical not in canonical_present:
                    is_world = source_name in WORLD_CANONICAL_NAMES
                    props.update({
                        "canonicalPolityId": canonical,
                        "polityDisplayNameZh": polities.get(canonical, props["nameZh"]),
                        "nameZh": polities.get(canonical, props["nameZh"]),
                        "historicalContext": "world" if is_world else "china",
                        "sourceGeometryMode": "source-whole-polity-boundary",
                        "representationMode": "whole-polity-territory",
                        "representationLabelZh": "完整政权疆域（事件年来源边界）",
                        "temporalStatus": "whole-map-source-polity",
                        "renderPriority": 180,
                    })
                    features.append(item)
                    canonical_present.add(canonical)
                # Never show a known Chinese polity as an unrelated world item.
                continue
            features.append(item)

        def add_source_for(canonical: str) -> bool:
            if canonical in canonical_present:
                return True
            names = [name for name in SOURCE_CANONICAL_NAMES if canonical in SOURCE_CANONICAL_NAMES[name]]
            names += [name for name, mapped in WORLD_CANONICAL_NAMES.items() if mapped == canonical]
            candidates: list[tuple[int, int, dict[str, Any]]] = []
            for name in names:
                for row_index, record in records_by_name.get(name, []):
                    props = record["properties"]
                    distance = 0 if props["FromYear"] <= year <= props["ToYear"] else min(abs(year - props["FromYear"]), abs(year - props["ToYear"]))
                    candidates.append((distance, row_index, record))
            if not candidates:
                return False
            distance, row_index, record = min(candidates, key=lambda row: (row[0], row[1]))
            # A nearby predecessor/successor boundary is only admissible for a
            # handover event and is disclosed in the feature metadata.
            if distance > 1:
                return False
            item = source_feature(
                record, row_index, year, zh_cache, canonical=canonical,
                context="world" if canonical in set(WORLD_CANONICAL_NAMES.values()) else "china",
            )
            if not item:
                return False
            if distance:
                item["properties"]["representationLabelZh"] = "政权交接前后完整疆域（相邻年份来源边界）"
                item["properties"]["sourceGeometryMode"] = "adjacent-year-whole-polity-transition-boundary"
            item["properties"]["polityDisplayNameZh"] = polities.get(canonical, item["properties"]["nameZh"])
            item["properties"]["nameZh"] = item["properties"]["polityDisplayNameZh"]
            features.append(item)
            canonical_present.add(canonical)
            return True

        for canonical in sorted(required):
            if canonical not in canonical_present:
                add_source_for(canonical)
        canonical_present = set(feature_ids_by_canonical(features))
        for canonical in sorted(required - canonical_present):
            spec = nearest_actor_spec(actor_specs, canonical, year, frame_id)
            if spec is None:
                unresolved.append(f"{frame_id}/{year}: no whole boundary or reviewed regional evidence for {canonical}")
                continue
            features.append(regional_actor_feature(spec, year, polities))
            canonical_present.add(canonical)

        # ``world_features`` normally carries this value, but the map source
        # has a few legacy rows without it.  A stable default keeps topology
        # processing deterministic while explicit China/reconstruction values
        # above retain their intended precedence.
        for feature in features:
            feature.setdefault("properties", {}).setdefault("displayPriority", 90)
            canonical = feature["properties"].get("canonicalPolityId")
            if canonical in event_priority:
                priority = event_priority[canonical]
                if feature["properties"].get("temporalStatus") == "attested-regional-control-reconstruction":
                    # A specifically documented regional actor must not be
                    # erased by a same-priority, broad background dynasty.
                    priority += 30
                feature["properties"]["displayPriority"] = max(feature["properties"]["displayPriority"], priority)
        normalized, topology = builder.enforce_non_overlap(features)
        validation = builder.validate_frame(normalized)
        if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
            raise RuntimeError(f"{frame_id}: reconstructed topology failed: {validation}")
        for feature in normalized:
            props = feature["properties"]
            props.pop("displayPriority", None)
            # Each feature is a snapshot fact, not merely a timeless catalogue
            # record.  The coverage auditor uses this to prevent a later
            # source geometry from silently being reused for an event-year map.
            props["eventYear"] = year
            props["catalogId"] = builder.canonical_key(feature)
        ids_by_polity = feature_ids_by_canonical(normalized)
        missing = sorted(required - set(ids_by_polity))
        if missing:
            unresolved.extend(f"{frame_id}/{year}: {polity_id} lost during topology normalization" for polity_id in missing)

        collection = {
            "type": "FeatureCollection", "schemaVersion": 4,
            "coordinateReferenceSystem": "WGS84 (EPSG:4326)", "frameId": frame_id,
            "eventYears": frame.get("eventYears", [year]),
            "metadata": {
                "snapshotYear": year,
                "generationMode": "whole-map-semantic-reconstruction",
                "generationReasonZh": "按事件年重建完整世界地图，并以可再分发的历史底图／来源政权边界校准中国政权；短期势力采用明确标注的史料区域重建。",
                "sourcePolicyZh": "CHGIS 仅供本地核验，未纳入或再分发；中国底图为项目 Historical Basemaps 来源库，世界政权为 Cliopatria 来源。",
                "topology": topology,
            },
            "features": normalized,
        }
        if not args.dry_run:
            write_json(FRAME_DIR / Path(frame["path"]).name, collection)
        frame.update({
            "featureCount": len(normalized), "generationMode": "whole-map-semantic-reconstruction",
            "generationReasonZh": collection["metadata"]["generationReasonZh"],
        })
        for polity_id, feature_ids in ids_by_polity.items():
            for feature_id in feature_ids:
                rebuilt_bindings.append({"frameId": frame_id, "featureId": feature_id, "polityId": polity_id})
        rebuilt_count += 1
        if rebuilt_count % 25 == 0:
            print(f"reconstructed {rebuilt_count}/{len(frame_events)} frames (latest {frame_id}, {year})", flush=True)

    if unresolved:
        print("Unresolved reconstruction requirements:", file=sys.stderr)
        print("\n".join(f"- {row}" for row in unresolved), file=sys.stderr)
        return 1
    if not args.dry_run:
        index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 5)
        write_json(INDEX_PATH, index)
        binding_doc = {
            "schemaVersion": 4,
            "presentationContract": {
                "mapLabelProperty": "polityDisplayNameZh",
                "canonicalFocus": "frameId + featureId -> polityId",
                "wholeMapReconstruction": "historical-basemap-and-source-polity-boundaries",
                "regionalActorGeometry": "attested-control-or-operation-region-reconstruction",
            },
            "bindings": kept_bindings + rebuilt_bindings,
        }
        write_json(BINDINGS_PATH, binding_doc)
        write_json(COMPACT_PATH, rebuild_compact(index), compact=True)
    print(json.dumps({"rebuiltFrames": rebuilt_count, "selectedEvents": len(selected_event_ids), "bindings": len(kept_bindings) + len(rebuilt_bindings), "dryRun": args.dry_run}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
