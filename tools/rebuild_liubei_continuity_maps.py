#!/usr/bin/env python3
"""Replace Liu Bei legacy overlays with documented whole-map transition frames.

The 210/217 regional-control geometry is an evidence-guided reconstruction:
its limits are prominently disclosed as non-exact and the complete China/world
base is independently rebuilt for each event year.  The 220 state uses the
fact builder's adjacent Cliopatria Shu Han geometry, not a local patch.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import build_transition_event_frame as transition
import map_fact_builder as map_builder
from generate_event_year_frame import add_to_compact_catalogue, adjacent_frames


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
BACKUP_FRAME_DIR = ROOT / "backups" / "ming_continuity_legacy_migration_20260729" / "assets" / "historical_territories_researched"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=None if compact else 2, separators=(",", ":") if compact else None) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def seed_geometry(frame_id: str, feature_id: str) -> dict[str, Any]:
    collection = load(BACKUP_FRAME_DIR / f"{frame_id}.geojson")
    for feature in collection.get("features", []):
        if feature.get("properties", {}).get("id") == feature_id:
            return feature["geometry"]
    raise ValueError(f"backup seed not found: {frame_id}/{feature_id}")


def evidence_feature(
    *, feature_id: str, name_zh: str, name_en: str, display: str,
    geometry: dict[str, Any], basis: str, method: str, anchor: str,
    refs: list[str], components: list[str], role: str = "regional-control", priority: int = 1200,
) -> dict[str, Any]:
    return {
        "featureId": feature_id,
        "nameZh": name_zh,
        "nameEn": name_en,
        "polityDisplayNameZh": display,
        "representationLabelZh": f"{name_zh}主要控制区推断（非精确国界）",
        "historicalContext": "china",
        "polityRole": role,
        "historicalBasis": basis,
        "inferenceMethodZh": method,
        "geographicalAnchorZh": anchor,
        "inferenceConfidence": "medium",
        "evidenceRefs": refs,
        "sourceComponents": components,
        "geometry": geometry,
        "displayPriority": priority,
    }


def frame_specifications() -> list[dict[str, Any]]:
    return [
        {
            "frameId": "researched-468-210-liubei-jingnan",
            "year": 210,
            "baseYear": 210,
            "reasonZh": "建安十五年：以完整210年政局呈现刘备在公安与荆南的主要控制区",
            "historicalBasis": "赤壁战后刘备以公安为治所并取得荆南诸郡。Cliopatria 没有刘备势力的210年同名多边形；本帧将有明确史料锚点的非矩形控制区与独立筛选的210年中国、世界图层共同渲染，且不称作精确国界。",
            "addEvidenceGuidedFeatures": [
                evidence_feature(
                    feature_id="inferred-liubei-jingnan-210",
                    name_zh="刘备势力（荆南主要控制区）",
                    name_en="Liu Bei regime in southern Jingzhou",
                    display="刘备势力",
                    geometry=seed_geometry("researched-053-210", "curated-liubei-jingnan-gongan-210"),
                    basis="建安十五年刘备以公安为治所，荆南政治格局已形成；该区域表示公安及荆南主要控制—活动范围，而非完整行政疆界。",
                    method="以公安为治所、武陵—零陵—桂阳—长沙等史料所见郡域为锚点，在210年 Cliopatria 全图上构建非矩形区域控制推断；与同年东汉、曹操、孙吴来源多边形执行无正面积重叠裁剪。",
                    anchor="公安及荆南诸郡：武陵、零陵、桂阳、长沙",
                    refs=[
                        "《三国志·蜀书·先主传》：赤壁后刘备任荆州牧并收荆南诸郡。",
                        "https://ctext.org/text.pl?if=gb&node=603400&remap=gb",
                        "《资治通鉴》卷六十六，建安十五年刘备据公安、经略荆南诸郡相关记载。",
                    ],
                    components=[
                        "Cliopatria v0.1.3：210年东汉、曹操、孙吴及世界政权完整图层。",
                        "经审校的公安与荆南地理锚点多边形；仅用于证据引导的非精确控制区。",
                    ],
                )
            ],
        },
        {
            "frameId": "researched-469-217-liubei-yizhou",
            "year": 217,
            "baseYear": 217,
            "reasonZh": "建安二十二年：以完整217年政局呈现刘备据益州及湘水分界后的荆州西部控制区",
            "historicalBasis": "刘备214年取得益州；215年与孙权以湘水分界后保有南郡、零陵、武陵等荆州西部地区。217年尚在进军汉中，故本帧不将汉中预先并入刘备既有疆域。",
            "addEvidenceGuidedFeatures": [
                evidence_feature(
                    feature_id="inferred-liubei-yizhou-217",
                    name_zh="刘备势力（益州与荆州西部）",
                    name_en="Liu Bei regime in Yizhou and western Jingzhou",
                    display="刘备势力",
                    geometry=seed_geometry("researched-054-217", "curated-liubei-yizhou-west-jingzhou-217"),
                    basis="217年刘备已据益州，并在湘水分界后保有荆州西部；汉中仍是进攻目标，不计入既有控制区。",
                    method="以益州、南郡、零陵、武陵等史料所见控制区域为锚点，在217年 Cliopatria 全图上构建非矩形区域控制推断；不把同年的汉中作战方向写成已占疆域。",
                    anchor="益州及湘水分界后的荆州西部：南郡、零陵、武陵",
                    refs=[
                        "《三国志·蜀书·先主传》：刘备取得益州；215年与孙权以湘水分界。",
                        "https://ctext.org/text.pl?if=gb&node=603400&remap=gb",
                        "《三国疆域志补注》卷六：赤壁后荆州西境、南境属蜀及湘水分界的考证。",
                    ],
                    components=[
                        "Cliopatria v0.1.3：217年东汉、曹操、孙吴及世界政权完整图层。",
                        "经审校的益州与荆州西部地理锚点多边形；仅用于证据引导的非精确控制区。",
                    ],
                )
            ],
        },
        {
            "frameId": "researched-470-220-liubei-after-han",
            "year": 220,
            "baseYear": 220,
            "reasonZh": "曹丕代汉后：以完整220年政局呈现曹魏、孙吴与刘备势力并存",
            "historicalBasis": "220年曹丕代汉后，刘备仍控制益州、汉中等地。Cliopatria 对蜀汉的首个可用多边形始于224年；事实层已将该相邻来源作为明确披露的220年刘备势力过渡几何，不将其称作220年的精确边界。",
        },
        {
            "frameId": "researched-471-220-han-abdication-before",
            "year": 220,
            "baseYear": 220,
            "reasonZh": "曹丕受禅前：以完整220年政局保留东汉禅代宫廷核心，并呈现刘备与孙吴并存",
            "historicalBasis": "220年东汉政权在献帝禅位前仍以许县宫廷为制度核心，不能被画成与曹魏重叠的完整疆域。此帧将该制度性核心以明确披露的非精确区域表示，同时保留同年曹丕魏国政权、刘备势力、孙吴势力及世界层。",
            "reclassify": [{
                "sourceName": "Cao Cao",
                "id": "transition-cao-pi-wei-before-abdication-220",
                "nameZh": "曹丕魏国政权（受禅前）",
                "nameEn": "Cao Pi's Wei polity before abdication",
                "historicalContext": "china",
                "polityRole": "sovereign",
                "temporalStatus": "historical-label-correction",
                "historicalBasis": "延康元年曹丕已为魏王，正式受禅建立曹魏在同年稍后；本帧只用于禅代发生前的制度性时点。",
                "geometryBasis": "same-year-source-polygon-relabelled-for-pre-abdication-wei-polity",
                "labelBasis": "curated",
                "displayPriority": 1200,
            }],
            "addEvidenceGuidedFeatures": [
                evidence_feature(
                    feature_id="inferred-donghan-xu-abdication-220",
                    name_zh="东汉（许县禅代宫廷核心）",
                    name_en="Eastern Han abdication court at Xu",
                    display="东汉",
                    geometry=seed_geometry("researched-339-220-han-abdication", "curated-donghan-xu-abdication-220"),
                    basis="220年汉献帝在许县完成禅代前，东汉的制度性政权空间集中于宫廷核心；该区域不表示一个与曹丕魏国政权并列的完整主权疆域。",
                    method="以许县禅代仪式与东汉献帝朝廷所在地为锚点，在同年完整政局上表示非矩形制度性核心；不扩展为东汉全国疆域。",
                    anchor="许县及其禅代仪式核心区域",
                    refs=[
                        "《三国志·魏书·文帝纪》与裴松之注所载延康元年献帝让位、魏王受禅过程。",
                        "https://ctext.org/wiki.pl?chapter=391938&if=en&remap=gb",
                        "《后汉书·献帝纪》关于220年让位与封山阳公的记载。",
                    ],
                    components=[
                        "Cliopatria v0.1.3：220年中国与世界政权完整图层。",
                        "经审校的许县禅代仪式核心地理锚点；仅用于制度性空间的非精确表示。",
                    ],
                    role="institutional-core",
                    priority=1300,
                )
            ],
        },
    ]


def write_frame(spec: dict[str, Any], index: dict[str, Any], compact: dict[str, Any]) -> None:
    frame_id = spec["frameId"]
    existing = {frame.get("id") for frame in index.get("frames", [])}
    if frame_id in existing:
        return
    features, topology, validation = transition.build(spec)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"{frame_id} failed topology validation: {validation}")
    year = int(spec["year"])
    sequence = 10 if frame_id == "researched-470-220-liubei-after-han" else 0
    continuity = adjacent_frames(index, year)
    collection = {
        "type": "FeatureCollection",
        "schemaVersion": 4,
        "coordinateReferenceSystem": "WGS84 (EPSG:4326)",
        "frameId": frame_id,
        "eventYears": [year],
        "metadata": {
            "snapshotYear": year,
            "snapshotSequenceInYear": sequence,
            "generationMode": "historical-transition-event-frame",
            "generationReasonZh": spec["reasonZh"],
            "historicalBasis": spec["historicalBasis"],
            "transitionDisclosureZh": "本帧的证据引导区域均标注为推断、非精确国界；中国与世界基础图层按事件年重建并执行无正面积重叠渲染。",
            "continuity": {**continuity, "policyZh": "区域控制要素按史料锚点与来源全图重建，世界层按事件年独立筛选。"},
        },
        "features": features,
    }
    path = FRAME_DIR / f"{frame_id}.geojson"
    if path.exists():
        raise FileExistsError(path)
    save(path, collection)
    frame = {
        "id": frame_id,
        "path": str(path),
        "eventYears": [year],
        "snapshotYear": year,
        "snapshotSequenceInYear": sequence,
        "featureCount": len(features),
        "generationMode": "historical-transition-event-frame",
        "generationReasonZh": spec["reasonZh"],
        "historicalBasis": spec["historicalBasis"],
        "continuity": continuity,
    }
    index["frames"].append(frame)
    index["frames"].sort(key=lambda item: (item.get("snapshotYear", 0), item.get("snapshotSequenceInYear", 0), item.get("id", "")))
    if str(year) not in index["eventYearToFrame"]:
        index["eventYearToFrame"][str(year)] = frame_id
    index["frameCount"] = len(index["frames"])
    index["eventYearCount"] = len(index["eventYearToFrame"])
    index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 4)
    add_to_compact_catalogue(compact, year=year, frame_id=frame_id, features=features)
    if index["eventYearToFrame"].get(str(year)) != frame_id:
        compact["eventYearToFrame"][str(year)] = index["eventYearToFrame"][str(year)]


def main() -> int:
    index = load(ASSETS / "historical_territories_researched_index.json")
    compact = load(ASSETS / "territories_gpt_compact.json")
    for spec in frame_specifications():
        write_frame(spec, index, compact)

    events = load(ASSETS / "events_full.json")
    polities = {row["id"]: row for row in load(ASSETS / "polities_full.json")}
    bindings_doc = load(ASSETS / "territory_polity_bindings.json")
    by_event = {event["id"]: event for event in events}
    frames = {frame["id"]: frame for frame in index["frames"]}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    docs: dict[str, dict[str, Any]] = {}
    aliases = {
        "liubei_regime": {"Shu Han", "Liu Bei regime", "刘备势力", "刘备势力（荆南主要控制区）", "刘备势力（益州与荆州西部）"},
        "caowei": {"Cao Cao", "Cao Wei", "曹魏"},
        "cao_cao_regime": {"Cao Cao", "曹丕魏国政权（受禅前）"},
        "donghan": {"Han Dynasty", "Eastern Han abdication court", "东汉", "东汉（许县禅代宫廷核心）"},
    }

    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in docs:
            docs[frame_id] = load(FRAME_DIR / Path(frames[frame_id]["path"]).name)
        return docs[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        matches = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            names = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")}
            if names & aliases[polity_id]:
                matches.append(feature)
        if len(matches) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one feature, got {[item.get('properties', {}).get('id') for item in matches]}")
        props = matches[0]["properties"]
        props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    def set_default(event_id: str, frame_id: str, focus: list[str], represented: list[str], *, sequence: int = 0) -> None:
        event = by_event[event_id]
        for polity_id in represented:
            bind(frame_id, polity_id)
        event["mapViews"] = {"default": {
            "id": f"{event_id}-map",
            "label": f"{event['nameZh']}（{event['year']}）",
            "year": event["year"],
            "snapshotYear": event["year"],
            "snapshotSequenceInYear": sequence,
            "frameId": frame_id,
            "focusPolityIds": focus,
            "representedPolityIds": represented,
        }}

    set_default("event_donghan_020", "researched-468-210-liubei-jingnan", ["donghan", "cao_cao_regime"], ["donghan", "cao_cao_regime", "liubei_regime"])
    set_default("event_caowei_003", "researched-469-217-liubei-yizhou", ["cao_cao_regime", "donghan"], ["cao_cao_regime", "donghan", "liubei_regime"])
    set_default("event_caowei_004", "researched-470-220-liubei-after-han", ["caowei"], ["caowei", "liubei_regime"], sequence=10)
    set_default("event_caowei_005", "researched-470-220-liubei-after-han", ["caowei"], ["caowei", "liubei_regime"], sequence=10)

    abdication = by_event["event_donghan_021"]
    for polity_id in ("donghan", "cao_cao_regime", "liubei_regime"):
        bind("researched-471-220-han-abdication-before", polity_id)
    for polity_id in ("caowei", "liubei_regime"):
        bind("researched-470-220-liubei-after-han", polity_id)
    before = {
        "id": "event_donghan_021-before",
        "label": "曹丕受禅之前",
        "year": 220,
        "snapshotYear": 220,
        "snapshotSequenceInYear": 0,
        "frameId": "researched-471-220-han-abdication-before",
        "focusPolityIds": ["donghan", "cao_cao_regime", "liubei_regime"],
        "representedPolityIds": ["donghan", "cao_cao_regime", "liubei_regime"],
    }
    after = {
        "id": "event_donghan_021-after",
        "label": "曹丕代汉之后",
        "year": 220,
        "snapshotYear": 220,
        "snapshotSequenceInYear": 10,
        "frameId": "researched-470-220-liubei-after-han",
        "focusPolityIds": ["caowei", "liubei_regime"],
        "representedPolityIds": ["caowei", "liubei_regime"],
    }
    abdication["territoryChange"] = {
        "mode": "requires-before-after",
        "basisZh": "220年曹丕受汉献帝禅让，东汉制度性政权终结、曹魏建立。前图只以许县禅代宫廷核心表示东汉，不虚构重叠疆界；后图呈现曹魏、刘备势力与孙吴势力并存。",
    }
    abdication["mapViews"] = {"default": after, "before": before, "after": after}

    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, collection in docs.items():
        catalog_ids = []
        for feature in collection.get("features", []):
            props = feature.setdefault("properties", {})
            props["catalogId"] = map_builder.canonical_key(feature)
            catalogue[props["catalogId"]] = feature
            catalog_ids.append(props["catalogId"])
        if frame_id in compact_frames:
            compact_frames[frame_id]["catalogIds"] = catalog_ids
        save(FRAME_DIR / Path(frames[frame_id]["path"]).name, collection)

    save(ASSETS / "events_full.json", events)
    save(ASSETS / "territory_polity_bindings.json", bindings_doc)
    save(ASSETS / "historical_territories_researched_index.json", index)
    save(ASSETS / "territories_gpt_compact.json", compact, compact=True)
    print(json.dumps({"frames": 4, "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
