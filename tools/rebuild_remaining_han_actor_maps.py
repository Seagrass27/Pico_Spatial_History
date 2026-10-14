#!/usr/bin/env python3
"""Replace two remaining Han-era legacy actor overlays with full-map frames."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import rebuild_liubei_continuity_maps as base


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def specs() -> list[dict[str, Any]]:
    return [
        {
            "frameId": "researched-476-195-sunce-jiangdong-after",
            "year": 195, "baseYear": 195,
            "reasonZh": "孙策渡江经营江东后：以完整195年政局表示孙策的主要控制区",
            "historicalBasis": "195年孙策渡江并进取丹阳、吴郡一带；Cliopatria 没有同名孙策势力多边形。本帧基于完整195年中国与世界图层，加入以史料地理锚点构建、明确非精确国界的孙策主要控制区。",
            "addEvidenceGuidedFeatures": [
                base.evidence_feature(
                    feature_id="inferred-sunce-jiangdong-195", name_zh="孙策江东势力", name_en="Sun Ce's Jiangdong regime", display="孙策江东势力",
                    geometry=base.seed_geometry("researched-326-195", "curated-sunce-danyang-entry-195"),
                    basis="195年孙策渡江，进取丹阳并以江东为根据地；该区域仅表示史料所见的主要控制—行动范围，不宣称精确行政边界。",
                    method="以曲阿、丹阳及孙策渡江进军路线为地理锚点，在完整195年政局上构建非矩形区域控制推断，并执行无正面积重叠裁剪。",
                    anchor="曲阿、丹阳及长江下游江东区域",
                    refs=["《三国志·吴书·孙破虏讨逆传》：孙策渡江、破刘繇并经营江东。", "https://ctext.org/wiki.pl?chapter=220500&if=gb"],
                    components=["Cliopatria v0.1.3：195年中国与世界政权完整图层。", "孙策渡江、丹阳控制的史料地理锚点；仅用于非精确控制区推断。"],
                )
            ],
        },
        {
            "frameId": "researched-478-213-liubei-yizhou-before",
            "year": 213, "baseYear": 213,
            "reasonZh": "刘备取益州前：以完整213年政局表示荆南刘备势力与刘璋益州政权",
            "historicalBasis": "213年刘备仍据荆南，益州由刘璋控制；214年成都降附前不能把益州提前标为刘备疆域。刘璋政权使用224年蜀汉可用相邻来源范围作明确披露的益州过渡概略，刘备荆南区为史料锚定的非精确控制区。",
            "addSourceFeatures": [{
                "sourceName": "Shu Han", "sourceYear": 224, "historicalContext": "china", "featureId": "transition-liuzhang-yizhou-213",
                "nameZh": "刘璋益州政权", "nameEn": "Liu Zhang's Yizhou regime", "polityRole": "sovereign",
                "temporalStatus": "historical-transition-generalization",
                "historicalBasis": "213年益州由刘璋控制；224年蜀汉来源范围是可用的相邻益州空间参照，仅作213年益州政权过渡概略。",
                "geometryBasis": "source-adjacent-row-224-237-for-liuzhang-yizhou-213", "labelBasis": "curated", "displayPriority": 1150,
            }],
            "addEvidenceGuidedFeatures": [
                base.evidence_feature(
                    feature_id="inferred-liubei-jingnan-213", name_zh="刘备势力（荆南主要控制区）", name_en="Liu Bei regime in southern Jingzhou", display="刘备势力",
                    geometry=base.seed_geometry("researched-053-210", "curated-liubei-jingnan-gongan-210"),
                    basis="至213年刘备仍以公安及荆南为主要根据地，尚未夺取成都；该区域不包括益州，也不称为精确国界。",
                    method="以公安与荆南诸郡为锚点，按完整213年中国与世界图层重建非矩形主要控制区，并裁剪所有正面积重叠。",
                    anchor="公安及荆南诸郡", refs=["《三国志·蜀书·先主传》：刘备据公安、经略荆南；后入益州。", "https://ctext.org/text.pl?if=gb&node=603400&remap=gb"],
                    components=["Cliopatria v0.1.3：213年中国与世界政权完整图层。", "公安、荆南史料地理锚点；仅用于非精确控制区推断。"],
                )
            ],
        },
        {
            "frameId": "researched-477-214-liubei-yizhou-after",
            "year": 214, "baseYear": 214,
            "reasonZh": "刘备夺取益州后：以完整214年政局表示刘备的益州与荆南主要控制区",
            "historicalBasis": "214年刘璋降于成都，刘备取得益州；本帧不保留已降的刘璋政权。刘备区以史料锚点建立为非精确控制区，基础中国与世界图层均按214年重建。",
            "addEvidenceGuidedFeatures": [
                base.evidence_feature(
                    feature_id="inferred-liubei-yizhou-214", name_zh="刘备势力（益州与荆南）", name_en="Liu Bei regime in Yizhou and southern Jingzhou", display="刘备势力",
                    geometry=base.seed_geometry("researched-343-214-liubei-yizhou", "curated-liubei-yizhou-jingnan-214"),
                    basis="214年刘璋降、刘备取得益州；刘备仍以荆南为重要根据地。该区只表示史料锚定的主要控制范围，不把未占的汉中提前并入。",
                    method="以成都、益州及公安—荆南的史料地理锚点为基础，在完整214年政局上重建非矩形控制区；不使用局部资本补丁，并裁剪正面积重叠。",
                    anchor="成都、益州与公安—荆南", refs=["《三国志·蜀书·先主传》：214年刘璋出降，刘备领益州。", "https://ctext.org/text.pl?if=gb&node=603400&remap=gb"],
                    components=["Cliopatria v0.1.3：214年中国与世界政权完整图层。", "成都、益州与荆南史料地理锚点；仅用于非精确控制区推断。"],
                )
            ],
        },
    ]


def main() -> int:
    index = base.load(ASSETS / "historical_territories_researched_index.json")
    compact = base.load(ASSETS / "territories_gpt_compact.json")
    for spec in specs():
        base.write_frame(spec, index, compact)

    events = base.load(ASSETS / "events_full.json")
    polities = {row["id"]: row for row in base.load(ASSETS / "polities_full.json")}
    bindings_doc = base.load(ASSETS / "territory_polity_bindings.json")
    frames = {row["id"]: row for row in index["frames"]}
    docs: dict[str, dict] = {}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    aliases = {
        "sun_ce_regime": {"孙策江东势力", "Sun Ce's Jiangdong regime"}, "donghan": {"东汉", "Han Dynasty"},
        "liubei_regime": {"刘备势力", "刘备势力（荆南主要控制区）", "刘备势力（益州与荆南）"},
        "yizhou_liu_zhang_regime": {"刘璋益州政权", "Liu Zhang's Yizhou regime"}, "cao_cao_regime": {"曹操势力", "Cao Cao"},
        "sun_wu_regime": {"孙权江东势力", "孙吴势力", "Sun Wu", "Sun Wu regime", "Eastern Wu"},
    }

    def geo(frame_id: str) -> dict:
        if frame_id not in docs:
            docs[frame_id] = base.load(FRAME_DIR / Path(frames[frame_id]["path"]).name)
        return docs[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        matches = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            values = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")}
            if values & aliases[polity_id]:
                matches.append(feature)
        if len(matches) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one feature, got {[item.get('properties', {}).get('id') for item in matches]}")
        props = matches[0]["properties"]
        props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    by_id = {event["id"]: event for event in events}
    changes = {
        "event_sunwu_001": ("researched-049-190", "researched-476-195-sunce-jiangdong-after", ["donghan"], ["sun_ce_regime", "donghan"], "195年孙策渡江并进取丹阳、江东，形成可识别的江东军政根据地；前后整图分别呈现渡江前后。"),
        "event_donghan_026": ("researched-478-213-liubei-yizhou-before", "researched-477-214-liubei-yizhou-after", ["liubei_regime", "yizhou_liu_zhang_regime", "cao_cao_regime", "sun_wu_regime", "donghan"], ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"], "214年刘璋降于成都、刘备取得益州，益州政权归属发生持续变化；前后图均为独立重建的完整中国与世界政局。"),
    }
    for event_id, (before_frame, after_frame, before_ids, after_ids, basis) in changes.items():
        event = by_id[event_id]
        def view(kind: str, label: str, frame_id: str, ids: list[str]) -> dict:
            for polity_id in ids:
                bind(frame_id, polity_id)
            year = frames[frame_id]["snapshotYear"]
            return {"id": f"{event_id}-{kind}", "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": event.get("sequenceInYear", 0) if kind == "after" else 0, "frameId": frame_id, "focusPolityIds": ids, "representedPolityIds": ids}
        before = view("before", f"{event['nameZh']}之前", before_frame, before_ids)
        after = view("after", f"{event['nameZh']}之后", after_frame, after_ids)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, collection in docs.items():
        catalog_ids = []
        for feature in collection.get("features", []):
            props = feature["properties"]
            props["catalogId"] = base.map_builder.canonical_key(feature)
            catalogue[props["catalogId"]] = feature
            catalog_ids.append(props["catalogId"])
        compact_frames[frame_id]["catalogIds"] = catalog_ids
        base.save(FRAME_DIR / Path(frames[frame_id]["path"]).name, collection)
    base.save(ASSETS / "events_full.json", events)
    base.save(ASSETS / "territory_polity_bindings.json", bindings_doc)
    base.save(ASSETS / "historical_territories_researched_index.json", index)
    base.save(ASSETS / "territories_gpt_compact.json", compact, compact=True)
    print(json.dumps({"frames": 3, "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
