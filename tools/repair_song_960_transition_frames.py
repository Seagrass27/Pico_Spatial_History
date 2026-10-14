#!/usr/bin/env python3
"""Rebuild corrected Song transition frames from their reviewed specs.

The regular map builder deliberately supplies a Northern Song transition at
960 for ordinary event snapshots.  Those paired frames need the earlier state
as well, so their specs explicitly remove that automatic addition and add the
same-year Later Zhou source geometry (relabelled only in the after frame).
The 1119/1120 frames remove the automatic 1126 Jin proxy and retain only their
disclosed early-Jin inference.
"""
from __future__ import annotations

import json
from pathlib import Path

import build_transition_event_frame as transition


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
FRAME_IDS = (
    "researched-507-960-houzhou-before-song",
    "researched-508-960-beisong-after-founding",
    "researched-512-1119-before-songjiang",
    "researched-513-1119-songjiang-after",
    "researched-514-1120-fangla-after",
)


def main() -> int:
    specs = transition.read_json(ROOT / "tools" / "transition_frame_specs.json")
    compact = transition.read_json(ASSETS / "territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})

    for frame_id in FRAME_IDS:
        spec = transition.find_spec(specs, frame_id)
        features, topology, validation = transition.build(spec)
        path = FRAME_DIR / f"{frame_id}.geojson"
        existing = transition.read_json(path)
        existing["features"] = features
        existing["metadata"]["topology"] = topology
        existing["metadata"]["validation"] = validation
        transition.write_json(path, existing)
        for feature in features:
            catalogue[feature["properties"]["catalogId"]] = feature

    transition.write_json(ASSETS / "territories_gpt_compact.json", compact, compact=True)
    print(json.dumps({"frames": list(FRAME_IDS)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
