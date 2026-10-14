#!/usr/bin/env python3
"""Rebuild one existing transition frame from its reviewed specification.

Used only when a transition specification itself is corrected.  The caller
must create a backup first; this script refuses any frame that is not already
registered as a historical-transition event frame.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from build_transition_event_frame import build, find_spec, read_json


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
INDEX_PATH = ASSETS / "historical_territories_researched_index.json"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                   separators=(",", ":") if compact else None) + "\n",
        encoding="utf-8",
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frame-id", required=True)
    parser.add_argument("--specs", default="tools/transition_frame_specs.json")
    args = parser.parse_args()
    specs = read_json(Path(args.specs))
    spec = find_spec(specs, args.frame_id)
    index = read_json(INDEX_PATH)
    frames = {frame["id"]: frame for frame in index["frames"]}
    frame = frames.get(args.frame_id)
    if not frame or frame.get("generationMode") != "historical-transition-event-frame":
        raise ValueError(f"{args.frame_id} is not an existing transition frame")
    features, topology, validation = build(spec)
    collection_path = FRAME_DIR / f"{args.frame_id}.geojson"
    current = read_json(collection_path)
    current["eventYears"] = [spec["year"]]
    current["features"] = features
    current.setdefault("metadata", {})["historicalBasis"] = spec["historicalBasis"]
    write_json(collection_path, current)

    compact = read_json(COMPACT_PATH)
    catalogue = compact.setdefault("featureCatalog", {})
    target = next(frame for frame in compact["frames"] if frame["id"] == args.frame_id)
    for catalog_id in target.get("catalogIds", []):
        catalogue.pop(catalog_id, None)
    target["catalogIds"] = [feature["properties"]["catalogId"] for feature in features]
    for feature in features:
        catalogue[feature["properties"]["catalogId"]] = feature
    write_json(COMPACT_PATH, compact, compact=True)
    print(json.dumps({"frameId": args.frame_id, "topology": topology, "validation": validation}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
