#!/usr/bin/env python3
"""Release gate for the completed-scope whole-map migration.

It deliberately validates a different failure mode from relation coverage:
the data can name the right polity and still regress to a capital-sized patch,
lose its map legend binding, or silently reclassify a foreign polity as China.

    /private/tmp/geoenv/bin/python tools/validate_whole_map_reconstruction.py --strict
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
TARGET_PERIODS = {
    "chu_han_transition", "han", "three_kingdoms",
    "eastern_jin_sixteen_kingdoms", "northern_southern_dynasties",
    "song", "ming", "qing",
}
V2_GENERATION_MODES = {
    "exact-source-year",
    "exact-source-year-plus-evidence-guided-inference",
    "historical-transition-event-frame",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    events = load(ASSETS / "events_full.json")
    index = load(ASSETS / "historical_territories_researched_index.json")
    bindings = load(ASSETS / "territory_polity_bindings.json").get("bindings", [])
    frames = {row["id"]: row for row in index.get("frames", [])}
    errors: list[str] = []
    if index.get("schemaVersion") != 5:
        errors.append("historical_territories_researched_index.json: expected schemaVersion 5")
    if "Cliopatria" not in str(index.get("selectionRuleZh", "")) or "完整中国—世界政权图层" not in str(index.get("selectionRuleZh", "")):
        errors.append("historical_territories_researched_index.json: missing v2 source selection policy")
    if "不等同现代精确国界" not in str(index.get("accuracyNoticeZh", "")):
        errors.append("historical_territories_researched_index.json: missing historical accuracy notice")
    selected_event_views = [
        (event, view)
        for event in events if event.get("timelinePeriodId") in TARGET_PERIODS
        for view in event.get("mapViews", {}).values()
        if isinstance(view, dict) and isinstance(view.get("frameId"), str)
    ]
    selected_frames = {view["frameId"] for _, view in selected_event_views}
    bound: dict[str, set[str]] = defaultdict(set)
    bound_features: dict[str, set[str]] = defaultdict(set)
    bound_feature_polities: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in bindings:
        if isinstance(row, dict) and isinstance(row.get("frameId"), str) and isinstance(row.get("polityId"), str):
            bound[row["frameId"]].add(row["polityId"])
            if isinstance(row.get("featureId"), str):
                bound_features[row["frameId"]].add(row["featureId"])
                bound_feature_polities[(row["frameId"], row["featureId"])].add(row["polityId"])

    actor_count = whole_count = 0
    for frame_id in sorted(selected_frames):
        frame = frames.get(frame_id)
        if not frame:
            errors.append(f"{frame_id}: absent from map index")
            continue
        if frame.get("generationMode") not in V2_GENERATION_MODES:
            errors.append(f"{frame_id}: unsupported v2 generation mode {frame.get('generationMode')!r}")
        path = FRAME_DIR / Path(frame["path"]).name
        if not path.exists():
            errors.append(f"{frame_id}: map asset missing")
            continue
        collection = load(path)
        metadata = collection.get("metadata", {})
        frame_year = int(frame.get("snapshotYear") or frame.get("eventYears", [0])[0])
        if metadata.get("generationMode") != frame.get("generationMode"):
            errors.append(f"{frame_id}: asset metadata generation mode differs from index")
        if metadata.get("rebuildPipeline") != "history-map-rebuild-v2-staging":
            errors.append(f"{frame_id}: asset metadata lacks v2 rebuild pipeline marker")
        if "非精确国界" not in str(metadata.get("rebuildNoticeZh", "")):
            errors.append(f"{frame_id}: asset metadata lacks non-boundary rebuild notice")
        contexts = set()
        canonical_context: dict[str, set[str]] = defaultdict(set)
        feature_ids: set[str] = set()
        for feature in collection.get("features", []):
            props = feature.get("properties", {})
            feature_id = props.get("id")
            if isinstance(feature_id, str):
                feature_ids.add(feature_id)
            if props.get("eventYear") != frame_year:
                errors.append(
                    f"{frame_id}/{props.get('id')}: eventYear={props.get('eventYear')!r} must equal frame snapshot {frame_year}"
                )
            status = props.get("temporalStatus")
            derivation = str(props.get("renderDerivation", ""))
            if status == "curated-event-actor-overlay" or "curated-actor-overlay" in derivation:
                errors.append(f"{frame_id}/{props.get('id')}: legacy locality overlay remains")
            context = props.get("historicalContext")
            if context in {"china", "world"}:
                contexts.add(context)
            for canonical in bound_feature_polities.get((frame_id, str(feature_id)), set()):
                canonical_context[canonical].add(str(context))
            if status == "attested-regional-control-reconstruction":
                actor_count += 1
                if props.get("representationMode") != "attested-regional-control-or-operation":
                    errors.append(f"{frame_id}/{props.get('id')}: regional actor has wrong representation mode")
                if "非精确国界" not in str(props.get("representationLabelZh", "")) or not props.get("historicalBasis"):
                    errors.append(f"{frame_id}/{props.get('id')}: regional actor lacks disclosure or historical basis")
            if props.get("representationMode") == "whole-polity-territory":
                whole_count += 1
                if "boundary" not in str(props.get("sourceGeometryMode", "")):
                    errors.append(f"{frame_id}/{props.get('id')}: whole territory lacks boundary provenance")
            elif status in {"exact-source-range", "historical-transition-generalization"}:
                whole_count += 1
                if not props.get("geometryBasis"):
                    errors.append(f"{frame_id}/{props.get('id')}: source polity feature lacks geometry basis")
        if contexts != {"china", "world"}:
            errors.append(f"{frame_id}: whole map must contain both China and world features, got {sorted(contexts)}")
        missing_bound_features = bound_features.get(frame_id, set()) - feature_ids
        for feature_id in sorted(missing_bound_features):
            errors.append(f"{frame_id}: binding references missing feature {feature_id}")
        for polity_id in bound.get(frame_id, set()):
            if polity_id not in canonical_context:
                errors.append(f"{frame_id}: binding for {polity_id} lacks canonical feature")
    for event, view in selected_event_views:
        frame_id = view["frameId"]
        for polity_id in view.get("representedPolityIds", []):
            if polity_id not in bound.get(frame_id, set()):
                errors.append(f"{event['id']}: represented polity {polity_id} lacks map binding")

    print(
        "Whole-map reconstruction: "
        f"{len(selected_frames)} frames, {len(selected_event_views)} event views, "
        f"{whole_count} whole-territory features, {actor_count} regional reconstructions, {len(errors)} issue(s)."
    )
    for error in errors:
        print(f"- {error}")
    return 1 if args.strict and errors else 0


if __name__ == "__main__":
    sys.exit(main())
