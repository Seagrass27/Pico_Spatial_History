#!/usr/bin/env python3
"""Build the timeline outline assets from the audited whole-map frames.

The compact timeline is intentionally not a second cartographic source.  Each
node selects the same stable, legible set of China-context polities as the
existing timeline card, then copies their newest audited geometry from its
representative full-map frame.  Feature choices are explicit so temporary
before/after courts and duplicate state-assertion coverage do not leak into
the small overview map.
"""

from __future__ import annotations

import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSETS = PROJECT_ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
OUTLINE_DIR = ASSETS / "timeline_outlines"
OUTLINE_INDEX = OUTLINE_DIR / "outline_index.json"


# These are reviewed reference-frame selections, not a name-matching heuristic.
# They preserve the established card scope while switching every geometry to the
# current audited whole-map rebuild.
OUTLINE_SPECS: dict[str, dict[str, object]] = {
    "qin": {"featureIds": ["cliopatria-843"]},
    "chu_han_transition": {
        "featureIds": [
            "cliopatria-920", "cliopatria-914", "cliopatria-924", "cliopatria-925",
            "cliopatria-931", "cliopatria-933", "cliopatria-929", "cliopatria-947",
            "state-assertion-event-xihan-001-han-kingdom-successor-liubang_forces-to-han_kingdom-researched-013--206",
            "cliopatria-915", "cliopatria-921", "cliopatria-926", "cliopatria-942",
            "state-assertion-event-xihan-001-western-chu-successor-restored_chu-to-western_chu-researched-013--206",
            "cliopatria-936", "cliopatria-917", "cliopatria-945", "cliopatria-916",
        ],
    },
    "han": {"featureIds": ["cliopatria-1121", "cliopatria-1108"]},
    "three_kingdoms": {"featureIds": ["cliopatria-1591", "state-core-cao-wei-240", "cliopatria-1590"]},
    "western_jin": {"featureIds": ["cliopatria-1672", "cliopatria-1673"]},
    "eastern_jin_sixteen_kingdoms": {
        "featureIds": ["cliopatria-1753", "cliopatria-1718", "cliopatria-1763", "cliopatria-1761", "cliopatria-1723"],
    },
    "northern_southern_dynasties": {
        "featureIds": ["transition-western-wei-557", "cliopatria-2330", "transition-liang-dynasty-557", "cliopatria-2348"],
    },
    "sui": {"featureIds": ["cliopatria-2505", "cliopatria-2499"]},
    "tang": {"featureIds": ["cliopatria-3111", "cliopatria-3078", "cliopatria-2995"]},
    "five_dynasties_ten_kingdoms": {
        "featureIds": [
            "cliopatria-4012", "transition-southern-tang-938", "cliopatria-4025", "cliopatria-4175",
            "cliopatria-4214", "cliopatria-3954", "cliopatria-4056", "transition-kingdom-of-dali-938",
            "cliopatria-4141", "cliopatria-4131", "cliopatria-4189", "cliopatria-4190", "cliopatria-3872",
        ],
    },
    "song": {"featureIds": ["cliopatria-5017", "cliopatria-4967", "cliopatria-4997", "cliopatria-4841", "cliopatria-4936", "cliopatria-4868"]},
    "yuan": {"featureIds": ["cliopatria-6555"]},
    "ming": {"featureIds": ["cliopatria-7549", "cliopatria-7564"]},
    "qing": {"featureIds": ["cliopatria-11549"]},
    "liao": {"featureIds": ["cliopatria-5017", "cliopatria-4967", "cliopatria-4997", "cliopatria-4841", "cliopatria-4936", "cliopatria-4868"], "primaryFeatureIds": ["cliopatria-4936"]},
    "western_xia": {"featureIds": ["cliopatria-5017", "cliopatria-4967", "cliopatria-4997", "cliopatria-4841", "cliopatria-4936", "cliopatria-4868"], "primaryFeatureIds": ["cliopatria-4841"]},
    "jin": {"featureIds": ["cliopatria-5374", "cliopatria-5404", "cliopatria-4997", "cliopatria-5378", "cliopatria-5388"], "primaryFeatureIds": ["cliopatria-5388"]},
    "mongol": {
        "featureIds": [
            "cliopatria-5374", "cliopatria-5566", "cliopatria-4997",
            "state-assertion-event-jindyn-012-mongol-empire-zhongdu-transfer", "cliopatria-5825",
            "state-assertion-event-jindyn-012-jindyn-minus-zhongdu",
        ],
        "primaryFeatureIds": ["state-assertion-event-jindyn-012-mongol-empire-zhongdu-transfer"],
    },
    "dali": {"featureIds": ["cliopatria-5017", "cliopatria-4967", "cliopatria-4997", "cliopatria-4841", "cliopatria-4936", "cliopatria-4868"], "primaryFeatureIds": ["cliopatria-4997"]},
    "qocho": {"featureIds": ["cliopatria-5017", "cliopatria-4967", "cliopatria-4997", "cliopatria-4841", "cliopatria-4936", "cliopatria-4868"], "primaryFeatureIds": ["cliopatria-4868"]},
}


DISPLAY_NAME_OVERRIDES = {
    "state-assertion-event-xihan-001-han-kingdom-successor-liubang_forces-to-han_kingdom-researched-013--206": "汉王",
    "state-assertion-event-xihan-001-western-chu-successor-restored_chu-to-western_chu-researched-013--206": "西楚",
    "transition-liang-dynasty-557": "南陈",
    "cliopatria-4967": "吐蕃诸部",
    "cliopatria-5404": "吐蕃诸部",
    "state-assertion-event-jindyn-012-mongol-empire-zhongdu-transfer": "蒙古",
    "state-assertion-event-jindyn-012-jindyn-minus-zhongdu": "金",
}


def load_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def display_name(properties: dict[str, object], feature_id: str) -> str:
    return DISPLAY_NAME_OVERRIDES.get(
        feature_id,
        str(properties.get("polityDisplayNameZh") or properties.get("nameZh") or feature_id),
    )


def build_node(node: dict[str, object]) -> None:
    node_id = str(node["id"])
    spec = OUTLINE_SPECS.get(node_id)
    if spec is None:
        raise ValueError(f"No reviewed outline specification for {node_id}")
    source_frame = str(node["sourceFrame"])
    source = load_json(FRAME_DIR / f"{source_frame}.geojson")
    source_features = {
        str(feature["properties"]["id"]): feature
        for feature in source["features"]
        if feature.get("properties", {}).get("historicalContext") == "china"
    }
    feature_ids = list(spec["featureIds"])
    missing = [feature_id for feature_id in feature_ids if feature_id not in source_features]
    if missing:
        raise ValueError(f"{node_id}: missing reviewed source feature(s): {', '.join(missing)}")
    primary_feature_ids = set(spec.get("primaryFeatureIds", []))
    selected = []
    for feature_id in feature_ids:
        source_feature = source_features[feature_id]
        properties = source_feature["properties"]
        is_primary = feature_id in primary_feature_ids
        selected.append(
            {
                "type": "Feature",
                "properties": {
                    "name_zh": display_name(properties, feature_id),
                    "nameZh": display_name(properties, feature_id),
                    "sourceFeatureId": feature_id,
                    "sourceFrame": source_frame,
                    "referenceYear": node["referenceYear"],
                    "sourceContext": "china",
                    "geometryBasis": properties.get("geometryBasis", "source-polygon"),
                    "temporalStatus": properties.get("temporalStatus", "audited-state-frame"),
                    "timelineDynastyId": node_id,
                    "isPrimary": is_primary,
                    "visualRole": "primary" if is_primary else "context",
                },
                "geometry": source_feature["geometry"],
            },
        )
    node["featureCount"] = len(selected)
    node["featureNamesZh"] = [feature["properties"]["nameZh"] for feature in selected]
    output = {
        "type": "FeatureCollection",
        "name": f"{node_id}_audited_timeline_outline",
        "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}},
        "metadata": {
            "schemaVersion": 2,
            "timelineDynastyId": node_id,
            "dynastyNameZh": node["nameZh"],
            "referenceYear": node["referenceYear"],
            "sourceFrame": source_frame,
            "generationBasisZh": "由最新审计的完整中国—世界政权地图帧派生；仅保留时间轴节点既有的稳定上下文政权，不引入同年临时禅代庭、重复状态断言或世界政权。",
            "selectionReasonZh": node["selectionReasonZh"],
        },
        "features": selected,
    }
    write_json(OUTLINE_DIR / str(node["file"]), output)


def main() -> None:
    index = load_json(OUTLINE_INDEX)
    missing_specs = {str(node["id"]) for node in index["nodes"]} - set(OUTLINE_SPECS)
    unused_specs = set(OUTLINE_SPECS) - {str(node["id"]) for node in index["nodes"]}
    if missing_specs or unused_specs:
        raise ValueError(f"Outline spec mismatch: missing={sorted(missing_specs)}, unused={sorted(unused_specs)}")
    for node in index["nodes"]:
        build_node(node)
    index["schemaVersion"] = 6
    index["sourceZh"] = "historical_territories_researched 最新审计整图帧；核心中国与世界政权几何来自 Cliopatria v0.1.3，并经政权状态链、事件断言和整图重建校验。"
    index["selectionRuleZh"] = "每个节点保留既有代表年份和稳定的中国历史上下文政权范围；几何直接从同一代表年的最新审计整图帧派生，排除临时禅代庭、重复断言覆盖层和世界政权。"
    write_json(OUTLINE_INDEX, index)


if __name__ == "__main__":
    main()
