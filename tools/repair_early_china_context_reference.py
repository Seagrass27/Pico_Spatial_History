#!/usr/bin/env python3
"""Repair early Chinese-polity classification in the yearly fact-layer maps."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import date
from pathlib import Path
from typing import Any

from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union
from shapely.validation import explain_validity


DOWNLOADS = Path("/Users/suntieyang/Downloads")
INDEX_PATH = DOWNLOADS / "historical_territories_researched_index.json"
FRAMES_DIR = DOWNLOADS / "historical_territories_researched"
COMPACT_PATH = DOWNLOADS / "historical_territories_researched_compact.json"
REPORT_PATH = DOWNLOADS / "historical_territories_researched_early_china_context_repair.json"


# These are China-history regional polities whose Cliopatria records were put
# into the global source bucket because they lack the source's China classifier.
# The correction changes application-layer scope only, not source geometry or
# original record validity.
ALWAYS_CHINA_SOURCE_NAMES = {"Minyue", "Nanyue"}
TRANSITION_SOURCE_NAMES = {"Dai", "Jibei", "Zhai", "Western Chu"}
CHU_HAN_206_SOURCE_NAMES = {
    "Linjiang",
    "Jiujiang",
    "Dai",
    "Nanyue",
    "Sai",
    "Chang-shan",
    "Yin",
    "Henan",
    "Jibei",
    "Zhai",
    "Jiaodong",
    "Western Chu",
    "Liaodong",
    "Minyue",
    "Yong",
    "Hán",
}
DISPLAY_NAME_OVERRIDES = {
    "閩越": "闽越",
    "韩国": "韩王国",
    "翟": "翟国",
}
HAN_KING_ENVELOPE = Polygon(
    [
        (100.0, 27.0),
        (100.0, 36.0),
        (107.2, 36.0),
        (108.2, 34.0),
        (108.1, 31.0),
        (106.8, 29.0),
        (104.0, 27.0),
    ]
)


def read_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, value: Any) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def write_compact_json(path: Path, value: Any) -> None:
    """Preserve the compact payload's production size for app-side loading."""
    with path.open("w", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
        handle.write("\n")


def should_correct(year: int, properties: dict[str, Any]) -> bool:
    if properties.get("historicalContext") != "world":
        return False
    source_name = properties.get("sourceName")
    if source_name in ALWAYS_CHINA_SOURCE_NAMES:
        return True
    if year in {-207, -206} and source_name in TRANSITION_SOURCE_NAMES:
        return True
    return year == -206 and source_name in CHU_HAN_206_SOURCE_NAMES


def correct_properties(properties: dict[str, Any], year: int) -> dict[str, Any]:
    corrected = dict(properties)
    original_name = corrected.get("nameZh")
    corrected["nameZh"] = DISPLAY_NAME_OVERRIDES.get(original_name, original_name)
    corrected["historicalContext"] = "china"
    corrected["contextCorrection"] = "china-historical-polity-scope-v1"
    corrected["contextCorrectionZh"] = (
        "按中国历史政治格局归类；修正应用层历史语境，不改动来源记录的有效年份和几何。"
    )
    corrected["contextCorrectionYear"] = year
    return corrected


def derive_han_king(index: dict[str, Any], frame_206: dict[str, Any]) -> dict[str, Any]:
    frame_202_id = index["eventYearToFrame"]["-202"]
    frame_202 = read_json(FRAMES_DIR / f"{frame_202_id}.geojson")
    western_han = next(
        (
            feature
            for feature in frame_202.get("features", [])
            if feature.get("properties", {}).get("nameZh") == "西汉"
        ),
        None,
    )
    if western_han is None:
        raise ValueError("Missing Western Han geometry in -202 source frame")

    occupied = unary_union([shape(feature["geometry"]) for feature in frame_206["features"]])
    han_geometry = shape(western_han["geometry"]).intersection(HAN_KING_ENVELOPE).difference(occupied)
    if han_geometry.is_empty or han_geometry.area <= 0:
        raise ValueError("Derived Han Kingdom geometry is empty")
    geometry = mapping(han_geometry)
    stable = json.dumps(geometry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    catalog_id = "derived-han-king-" + hashlib.sha256(stable.encode("utf-8")).hexdigest()[:16]
    return {
        "type": "Feature",
        "properties": {
            "id": "derived-han-king--206",
            "nameZh": "汉王",
            "nameEn": "Han Kingdom",
            "historicalContext": "china",
            "polityRole": "constituent-polity",
            "source": "Derived from historical_territories_researched / Cliopatria v0.1.3",
            "sourceRecordId": "derived-han-king--206",
            "sourceName": "Han Kingdom",
            "sourceWikipedia": "Chu-Han Contention",
            "sourceSeshatId": None,
            "sourceMemberOf": "(Eighteen Kingdoms)",
            "sourceValidFrom": -206,
            "sourceValidTo": -202,
            "eventYear": -206,
            "temporalStatus": "historical-envelope-derived",
            "historicalBasis": "Liu Bang's 206 BCE Ba-Shu-Hanzhong enfeoffment; derived from 202 BCE Western Han source geometry",
            "labelBasis": "curated",
            "geometryBasis": "derived-historical-approximation",
            "renderDerivation": "202 BCE Western Han geometry clipped to Ba-Shu-Hanzhong envelope and difference against all 206 BCE features",
            "derivationZh": "以公元前202年西汉几何裁取公元前206年刘邦受封的巴、蜀、汉中范围，并扣除同年全部政权多边形。",
            "contextCorrection": "china-historical-polity-scope-v1",
            "catalogId": catalog_id,
        },
        "geometry": geometry,
    }


def main() -> None:
    index = read_json(INDEX_PATH)
    frame_by_year = index["eventYearToFrame"]
    changed_features: list[dict[str, Any]] = []
    changed_catalog_ids: set[str] = set()
    changed_frame_ids: set[str] = set()
    han_king: dict[str, Any] | None = None

    # Update all source frame files first. Every changed feature retains its
    # existing catalog id so the compact catalog can be synchronized directly.
    for year_text, frame_id in frame_by_year.items():
        year = int(year_text)
        path = FRAMES_DIR / f"{frame_id}.geojson"
        collection = read_json(path)
        frame_changed = False
        for feature in collection.get("features", []):
            properties = feature.get("properties", {})
            if not should_correct(year, properties):
                continue
            before = properties.get("historicalContext")
            corrected = correct_properties(properties, year)
            feature["properties"] = corrected
            changed_features.append(
                {
                    "frameId": frame_id,
                    "year": year,
                    "catalogId": corrected.get("catalogId"),
                    "sourceName": corrected.get("sourceName"),
                    "displayNameZh": corrected.get("nameZh"),
                    "previousContext": before,
                    "newContext": "china",
                }
            )
            changed_catalog_ids.add(corrected["catalogId"])
            frame_changed = True

        if year == -206 and not any(
            feature.get("properties", {}).get("id") == "derived-han-king--206"
            for feature in collection.get("features", [])
        ):
            han_king = derive_han_king(index, collection)
            collection["features"].append(han_king)
            frame_changed = True
        if frame_changed:
            collection.setdefault("metadata", {})["chinaHistoricalPolityRepair"] = (
                "v1: early China regional polity classification repair"
            )
            write_json(path, collection)
            changed_frame_ids.add(frame_id)

    if han_king is None:
        # It may already be present if the operation is resumed. Obtain it for
        # compact-index synchronization and reporting.
        frame_id = frame_by_year["-206"]
        collection = read_json(FRAMES_DIR / f"{frame_id}.geojson")
        han_king = next(
            feature
            for feature in collection["features"]
            if feature.get("properties", {}).get("id") == "derived-han-king--206"
        )

    # Compact payload references the same catalog ids used by frame features.
    compact = read_json(COMPACT_PATH)
    compact_catalog = compact["featureCatalog"]
    for change in changed_features:
        catalog_id = change["catalogId"]
        catalog_feature = compact_catalog.get(catalog_id)
        if catalog_feature is None:
            raise KeyError(f"Missing catalog entry {catalog_id}")
        catalog_feature["properties"] = correct_properties(catalog_feature["properties"], change["year"])

    han_catalog_id = han_king["properties"]["catalogId"]
    compact_catalog[han_catalog_id] = han_king
    compact_frame_206 = next(frame for frame in compact["frames"] if frame["id"] == frame_by_year["-206"])
    if han_catalog_id not in compact_frame_206["catalogIds"]:
        compact_frame_206["catalogIds"].append(han_catalog_id)

    compact["schemaVersion"] = max(int(compact.get("schemaVersion", 1)), 3)
    compact["chinaHistoricalPolityRepair"] = {
        "version": 1,
        "descriptionZh": "秦汉之际中国地区政权的应用层历史语境修正；来源几何和有效年份不变。",
        "changedFeatureCount": len(changed_features),
        "addedDerivedFeature": "汉王（公元前206年）",
    }
    compact_temp = COMPACT_PATH.with_suffix(".json.tmp")
    write_compact_json(compact_temp, compact)
    os.replace(compact_temp, COMPACT_PATH)

    # Index feature counts only change for the new Han-King feature.
    for frame in index.get("frames", []):
        if frame.get("id") == frame_by_year["-206"]:
            frame["featureCount"] = int(frame["featureCount"]) + 1
    index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 3)
    index["chinaHistoricalPolityRepair"] = {
        "version": 1,
        "descriptionZh": "前207、前206年楚汉过渡政权以及闽越、南越的中国历史语境分类修正；补入前206年汉王推导几何。",
        "changedFrameCount": len(changed_frame_ids),
        "changedFeatureCount": len(changed_features),
        "affectedYears": sorted({item["year"] for item in changed_features}),
    }
    write_json(INDEX_PATH, index)

    # Validate exact frame/compact correspondence and topology of the only new
    # geometry. Classification changes preserve all pre-existing topology.
    frame_206 = read_json(FRAMES_DIR / f"{frame_by_year['-206']}.geojson")
    geometries = [shape(feature["geometry"]) for feature in frame_206["features"]]
    invalid = [explain_validity(geometry) for geometry in geometries if not geometry.is_valid]
    overlaps = 0
    for left_index, left in enumerate(geometries):
        for right in geometries[left_index + 1 :]:
            if left.intersection(right).area > 1e-8:
                overlaps += 1

    compact_reloaded = read_json(COMPACT_PATH)
    consistency_errors: list[str] = []
    for frame_id in changed_frame_ids:
        full_frame = read_json(FRAMES_DIR / f"{frame_id}.geojson")
        compact_frame = next(frame for frame in compact_reloaded["frames"] if frame["id"] == frame_id)
        full_ids = [feature["properties"]["catalogId"] for feature in full_frame["features"]]
        if full_ids != compact_frame["catalogIds"]:
            consistency_errors.append(f"catalog id order mismatch: {frame_id}")
        for feature in full_frame["features"]:
            catalog_feature = compact_reloaded["featureCatalog"].get(feature["properties"]["catalogId"])
            if catalog_feature != feature:
                consistency_errors.append(f"catalog feature mismatch: {frame_id}/{feature['properties']['catalogId']}")

    report = {
        "generatedOn": date.today().isoformat(),
        "scopeZh": "逐年历史政权事实层的秦汉之际中国历史语境修正。",
        "changedFrameCount": len(changed_frame_ids),
        "changedFeatureCount": len(changed_features),
        "changedFeatures": changed_features,
        "addedFeature": {
            "year": -206,
            "nameZh": "汉王",
            "catalogId": han_catalog_id,
            "geometryBasis": "derived-historical-approximation",
        },
        "validation": {
            "frame206FeatureCount": len(frame_206["features"]),
            "frame206InvalidGeometry": invalid,
            "frame206PositiveOverlapPairs": overlaps,
            "compactConsistencyErrors": consistency_errors,
        },
    }
    write_json(REPORT_PATH, report)


if __name__ == "__main__":
    main()
