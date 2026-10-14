#!/usr/bin/env python3
"""Generate one independently sourced event-year territory frame.

This is the only supported route for adding an event map whose year is absent
from the current fact layer.  It selects all source records whose validity
range contains the requested year, applies the same China/world rendering and
topology policy as the original fact-layer build, and updates both the runtime
frame index and compact catalogue.

It does *not* invent a missing China-transition geometry.  Years such as the
Chu-Han contention require an explicitly reviewed transition rule before this
tool may be used for them.

Example:

    /private/tmp/geoenv/bin/python tools/generate_event_year_frame.py \
      --year 229 --frame-id researched-320-229 --reason "孙权称帝，东吴正式建国"
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import map_fact_builder as builder


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
INDEX_PATH = ASSETS / "historical_territories_researched_index.json"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"
SOURCE_PATH = Path("/private/tmp/cliopatria-source/cliopatria_polities_only.geojson")
ZH_CACHE_PATH = Path("/private/tmp/cliopatria_zh_titles.json")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    separators = (",", ":") if compact else None
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2, separators=separators) + "\n",
        encoding="utf-8",
    )


def build_features(year: int) -> tuple[list[dict[str, Any]], dict[str, int]]:
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"Cliopatria source unavailable: {SOURCE_PATH}")
    source = read_json(SOURCE_PATH)["features"]
    zh_cache = read_json(ZH_CACHE_PATH) if ZH_CACHE_PATH.exists() else {}
    records_by_name: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for row_index, record in enumerate(source):
        records_by_name[record["properties"]["Name"]].append((row_index, record))

    raw = (
        builder.china_features(year, source, records_by_name, zh_cache)
        + builder.world_features(year, source, zh_cache)
    )
    features, topology = builder.enforce_non_overlap(raw)
    validation = builder.validate_frame(features)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"generated frame {year} fails topology validation: {validation}")
    for feature in features:
        feature["properties"].pop("displayPriority", None)
        feature["properties"]["catalogId"] = builder.canonical_key(feature)
    return features, topology


def adjacent_frames(index: dict[str, Any], year: int) -> dict[str, str | None]:
    candidates: list[tuple[int, str]] = []
    for frame in index.get("frames", []):
        for frame_year in frame.get("eventYears", []):
            if isinstance(frame_year, int):
                candidates.append((frame_year, frame["id"]))
    before = [candidate for candidate in candidates if candidate[0] < year]
    after = [candidate for candidate in candidates if candidate[0] > year]
    return {
        "previousFrameId": max(before, default=(None, None))[1],
        "nextFrameId": min(after, default=(None, None))[1],
    }


def add_to_compact_catalogue(
    compact: dict[str, Any],
    *,
    year: int,
    frame_id: str,
    features: list[dict[str, Any]],
) -> None:
    catalogue = compact.setdefault("featureCatalog", {})
    for feature in features:
        catalogue[feature["properties"]["catalogId"]] = feature
    compact.setdefault("frames", []).append(
        {
            "id": frame_id,
            "eventYears": [year],
            "catalogIds": [feature["properties"]["catalogId"] for feature in features],
        }
    )
    compact.setdefault("eventYearToFrame", {})[str(year)] = frame_id
    compact["schemaVersion"] = max(int(compact.get("schemaVersion", 1)), 3)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", required=True, type=int)
    parser.add_argument("--frame-id", required=True)
    parser.add_argument("--reason", required=True, help="historical reason this event-year frame is needed")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    if not args.frame_id.startswith("researched-"):
        parser.error("--frame-id must use the researched-* namespace")
    index = read_json(INDEX_PATH)
    existing_frame_ids = {frame.get("id") for frame in index.get("frames", [])}
    event_to_frame = index.get("eventYearToFrame", {})
    if args.frame_id in existing_frame_ids:
        parser.error(f"frame already exists: {args.frame_id}")
    if str(args.year) in event_to_frame:
        parser.error(
            f"year {args.year} already maps to {event_to_frame[str(args.year)]}; "
            "use the existing exact frame rather than creating a duplicate"
        )

    features, topology = build_features(args.year)
    validation = builder.validate_frame(features)
    continuity = adjacent_frames(index, args.year)
    feature_path = FRAME_DIR / f"{args.frame_id}.geojson"
    collection = {
        "type": "FeatureCollection",
        "schemaVersion": 3,
        "coordinateReferenceSystem": "WGS84 (EPSG:4326)",
        "frameId": args.frame_id,
        "eventYears": [args.year],
        "metadata": {
            "snapshotYear": args.year,
            "generationMode": "exact-source-year",
            "generationReasonZh": args.reason,
            "continuity": {
                **continuity,
                "policyZh": "本帧独立按事件年筛选来源有效区间并重新执行无重叠渲染；不复用相邻帧几何。",
            },
        },
        "features": features,
    }
    frame_record = {
        "id": args.frame_id,
        "path": str(feature_path),
        "eventYears": [args.year],
        "snapshotYear": args.year,
        "featureCount": len(features),
        "generationMode": "exact-source-year",
        "generationReasonZh": args.reason,
        "continuity": continuity,
    }
    result = {
        "frameId": args.frame_id,
        "year": args.year,
        "featureCount": len(features),
        "contextCounts": {
            context: sum(1 for feature in features if feature["properties"]["historicalContext"] == context)
            for context in ("china", "world")
        },
        "topology": topology,
        "validation": validation,
        "continuity": continuity,
        "dryRun": args.dry_run,
    }
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    if feature_path.exists():
        raise FileExistsError(f"refusing to overwrite existing frame: {feature_path}")
    write_json(feature_path, collection)
    index["frames"].append(frame_record)
    index["frames"].sort(key=lambda frame: frame.get("eventYears", [frame.get("snapshotYear", 0)])[0])
    index["eventYearToFrame"][str(args.year)] = args.frame_id
    index["frameCount"] = len(index["frames"])
    index["eventYearCount"] = len(index["eventYearToFrame"])
    index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 4)
    write_json(INDEX_PATH, index)

    # The app reads individual GeoJSON files, but keeping this source catalogue
    # synchronized preserves reproducibility and catches accidental drift.
    compact = read_json(COMPACT_PATH)
    add_to_compact_catalogue(compact, year=args.year, frame_id=args.frame_id, features=features)
    write_json(COMPACT_PATH, compact, compact=True)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
