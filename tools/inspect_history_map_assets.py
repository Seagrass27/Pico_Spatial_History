#!/usr/bin/env python3
from __future__ import annotations

import collections
import glob
import json
from pathlib import Path


BASE = Path("/Users/suntieyang/AndroidStudioProjects/Spatial_History_App/app/src/main/assets/historical_territories_researched")
BINDINGS = Path("/Users/suntieyang/AndroidStudioProjects/Spatial_History_App/app/src/main/assets/territory_polity_bindings.json")


def load(path: Path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def main() -> int:
    counts: collections.Counter[str] = collections.Counter()
    examples: dict[str, list[tuple[str, str | None, str | None]]] = collections.defaultdict(list)
    curated = []
    special = []
    for path_name in glob.glob(str(BASE / "*.geojson")):
        doc = load(Path(path_name))
        frame_id = doc.get("frameId")
        for feature in doc.get("features", []):
            props = feature.get("properties", {})
            status = props.get("temporalStatus", "<missing>")
            counts[status] += 1
            if len(examples[status]) < 5:
                examples[status].append((frame_id, props.get("id"), props.get("nameZh")))
            row = (
                frame_id,
                props.get("id"),
                props.get("nameZh"),
                props.get("temporalStatus"),
                props.get("geometryBasis"),
            )
            if status == "curated-event-actor-overlay":
                curated.append(row)
            if status in {
                "attested-regional-control-reconstruction",
                "historical-evidence-guided-inference",
                "historical-transition-generalization",
                "historical-label-correction",
                "historical-transition-composite",
            }:
                special.append(row)
    print("temporalStatus counts:")
    for key, value in counts.most_common():
        print(f"- {key}: {value}; examples={examples[key]}")
    print(f"\ncurated overlays: {len(curated)}")
    for row in curated[:160]:
        print(row)
    print(f"\nspecial features: {len(special)}")
    for row in special[:220]:
        print(row)
    bindings = load(BINDINGS).get("bindings", [])
    print("\nbindings:", len(bindings))
    print("distinct frame-polity:", len({(row["frameId"], row["polityId"]) for row in bindings}))
    print("distinct frame-feature:", len({(row["frameId"], row["featureId"]) for row in bindings}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
