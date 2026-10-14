#!/usr/bin/env python3
"""Repair target-year metadata in already-generated transition frames.

This is a one-off migration for frames built before the transition builder
assigned ``eventYear`` after a base-year reclassification.  It only changes
features whose current eventYear differs from the frame's event year, then
resynchronizes the compact catalogue entries for those frames.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import map_fact_builder as builder


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"
FRAME_IDS = {"researched-323--202-gaixia-pre", "researched-329--206-qin-fall"}


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                   separators=(",", ":") if compact else None) + "\n",
        encoding="utf-8",
    )


def recatalog(features: list[dict[str, Any]]) -> list[str]:
    ids: list[str] = []
    for feature in features:
        props = feature["properties"]
        props.pop("catalogId", None)
        catalog_id = builder.canonical_key(feature)
        props["catalogId"] = catalog_id
        ids.append(catalog_id)
    return ids


def main() -> None:
    compact = read_json(COMPACT_PATH)
    frame_catalogues: dict[str, tuple[list[str], list[dict[str, Any]]]] = {}
    changed: dict[str, int] = {}
    for frame_id in FRAME_IDS:
        path = FRAME_DIR / f"{frame_id}.geojson"
        collection = read_json(path)
        target_year = collection["eventYears"][0]
        features = collection["features"]
        count = 0
        for feature in features:
            if feature["properties"].get("eventYear") != target_year:
                feature["properties"]["eventYear"] = target_year
                count += 1
        catalogue_ids = recatalog(features)
        write_json(path, collection)
        frame_catalogues[frame_id] = (catalogue_ids, features)
        changed[frame_id] = count

    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {frame["id"]: frame for frame in compact.get("frames", [])}
    for frame_id, (catalogue_ids, features) in frame_catalogues.items():
        old_ids = compact_frames[frame_id].get("catalogIds", [])
        for catalog_id in old_ids:
            catalogue.pop(catalog_id, None)
        for feature in features:
            catalogue[feature["properties"]["catalogId"]] = feature
        compact_frames[frame_id]["catalogIds"] = catalogue_ids
    write_json(COMPACT_PATH, compact, compact=True)
    print(json.dumps({"changedFeatures": changed}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
