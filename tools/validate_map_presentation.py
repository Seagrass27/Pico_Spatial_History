#!/usr/bin/env python3
"""Validate the map presentation contract for event polities.

Run after a data migration and before a build:

    python3 tools/validate_map_presentation.py

The check protects the chain that users see in the expanded map:

    event map focus -> frame/feature/polity binding -> legend entry
    -> canonical focus target -> visible map label and highlighted geometry

It is intentionally independent of the historical-content validator so a
future map edit cannot quietly make an otherwise valid event unclickable.
"""

from __future__ import annotations

import json
import re
import sys
import argparse
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
HOME_PAGE = ROOT / "app" / "src" / "main" / "java" / "com" / "example" / "spatialhistory" / "content" / "HomePage.kt"
REPOSITORY = ROOT / "app" / "src" / "main" / "java" / "com" / "example" / "spatialhistory" / "data" / "HistoryRepository.kt"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    events = load("events_full.json")
    polities = {row["id"]: row for row in load("polities_full.json")}
    index = load("historical_territories_researched_index.json")
    bindings_doc = load("territory_polity_bindings.json")
    frames = {row["id"]: row for row in index["frames"]}
    bindings = bindings_doc.get("bindings", [])
    errors: list[str] = []

    contract = bindings_doc.get("presentationContract")
    expected_contract = {
        "mapLabelProperty": "polityDisplayNameZh",
        "canonicalFocus": "frameId + featureId -> polityId",
        "wholeMapReconstruction": "historical-basemap-and-source-polity-boundaries",
        "regionalActorGeometry": "attested-control-or-operation-region-reconstruction",
    }
    if contract != expected_contract:
        errors.append("territory_polity_bindings.json: presentationContract is missing or changed")

    feature_cache: dict[str, dict[str, dict[str, Any]]] = {}

    def features_for(frame_id: str) -> dict[str, dict[str, Any]]:
        if frame_id not in feature_cache:
            frame = frames.get(frame_id)
            if not frame:
                feature_cache[frame_id] = {}
            else:
                path = ASSETS / "historical_territories_researched" / Path(frame["path"]).name
                collection = json.loads(path.read_text(encoding="utf-8"))
                feature_cache[frame_id] = {
                    feature.get("properties", {}).get("id"): feature.get("properties", {})
                    for feature in collection.get("features", [])
                    if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
                }
        return feature_cache[frame_id]

    bindings_by_frame_polity: dict[tuple[str, str], list[str]] = defaultdict(list)
    bindings_by_feature: dict[tuple[str, str], list[str]] = defaultdict(list)
    for number, binding in enumerate(bindings):
        if not isinstance(binding, dict):
            errors.append(f"binding #{number}: must be an object")
            continue
        frame_id = binding.get("frameId")
        feature_id = binding.get("featureId")
        polity_id = binding.get("polityId")
        if frame_id not in frames or not isinstance(feature_id, str) or polity_id not in polities:
            errors.append(f"binding #{number}: frameId, featureId, or polityId does not resolve")
            continue
        props = features_for(frame_id).get(feature_id)
        if props is None:
            errors.append(f"binding #{number}: feature {feature_id!r} is absent from {frame_id}")
            continue
        bindings_by_frame_polity[(frame_id, polity_id)].append(feature_id)
        bindings_by_feature[(frame_id, feature_id)].append(polity_id)

    # A declared canonical display label must agree with the card/legend polity
    # name.  Source layers can retain their historical conventional labels
    # (for example “秦朝” for the polity record “秦”) unless an explicit display
    # label is supplied; a regional control/operation reconstruction must
    # always disclose that it is not a precise sovereign boundary.
    for (frame_id, feature_id), polity_ids in bindings_by_feature.items():
        props = features_for(frame_id)[feature_id]
        names = {polities[polity_id]["nameZh"] for polity_id in polity_ids}
        explicit_display_name = props.get("polityDisplayNameZh")
        if explicit_display_name and len(names) != 1:
            errors.append(f"{frame_id}/{feature_id}: one explicit display label cannot represent multiple canonical polities")
        elif explicit_display_name and explicit_display_name != next(iter(names)):
            errors.append(
                f"{frame_id}/{feature_id}: map label {explicit_display_name!r} differs from canonical polity {next(iter(names))!r}"
            )

        if props.get("temporalStatus") == "curated-event-actor-overlay":
            errors.append(f"{frame_id}/{feature_id}: legacy curated overlay is forbidden after whole-map migration")
        if props.get("temporalStatus") == "attested-regional-control-reconstruction":
            if not props.get("polityDisplayNameZh"):
                errors.append(f"{frame_id}/{feature_id}: regional reconstruction needs polityDisplayNameZh")
            if not props.get("representationLabelZh"):
                errors.append(f"{frame_id}/{feature_id}: regional reconstruction needs representationLabelZh")
            if "非精确国界" not in str(props.get("representationLabelZh")):
                errors.append(f"{frame_id}/{feature_id}: regional reconstruction must disclose non-boundary status")
            if not props.get("historicalBasis"):
                errors.append(f"{frame_id}/{feature_id}: regional reconstruction needs historicalBasis")
            geometry_basis = str(props.get("geometryBasis", ""))
            if "regional-footprint" not in geometry_basis:
                errors.append(f"{frame_id}/{feature_id}: regional reconstruction needs footprint provenance")

    # Every event's requested map focus must resolve through the canonical
    # binding, not through a legacy CHGIS region ID.
    focus_count = represented_count = 0
    for event in events:
        event_id = event.get("id", "<missing>")
        for view_name, view in event.get("mapViews", {}).items():
            if not isinstance(view, dict):
                continue
            frame_id = view.get("frameId")
            for polity_id in view.get("focusPolityIds", []):
                focus_count += 1
                if not bindings_by_frame_polity.get((frame_id, polity_id)):
                    errors.append(f"event {event_id}/{view_name}: focus polity {polity_id!r} has no map binding")
            represented = view.get("representedPolityIds")
            if represented is not None:
                if not isinstance(represented, list):
                    errors.append(f"event {event_id}/{view_name}: representedPolityIds must be an array")
                    continue
                represented_count += len(represented)
                if not set(view.get("focusPolityIds", [])).issubset(set(represented)):
                    errors.append(f"event {event_id}/{view_name}: focus polity must be part of representedPolityIds")
                for polity_id in represented:
                    if not bindings_by_frame_polity.get((frame_id, polity_id)):
                        errors.append(f"event {event_id}/{view_name}: represented polity {polity_id!r} has no map binding")

    # Keep the code path itself under test.  These small source assertions are
    # deliberate regression guards for the interaction contract above.
    home = HOME_PAGE.read_text(encoding="utf-8")
    repository = REPOSITORY.read_text(encoding="utf-8")
    expected_home_fragments = (
        "MapFocusKind.CanonicalPolity -> regions.filter { target.id in it.polityIds }",
        "onChinesePolityClick = { polity -> focus(MapFocusKind.CanonicalPolity, polity.id) }",
        "target.kind == MapFocusKind.CanonicalPolity && target.id in region.polityIds",
    )
    for fragment in expected_home_fragments:
        if fragment not in home:
            errors.append(f"HomePage.kt: canonical map focus contract missing: {fragment}")
    if 'properties.optString("polityDisplayNameZh")' not in repository:
        errors.append("HistoryRepository.kt: map label is not read from polityDisplayNameZh")
    if not re.search(r"private const val MaxVisibleRegions = [1-9][0-9]*", home):
        errors.append("HomePage.kt: visible-region limit is not declared")

    if errors:
        if args.json:
            print(json.dumps({"passed": False, "errors": errors}, ensure_ascii=False, indent=2))
        else:
            print("Map presentation validation failed:")
            print("\n".join(f"- {error}" for error in errors))
        return 1

    summary = {
        "passed": True,
        "bindingCount": len(bindings),
        "focusRequestCount": focus_count,
        "representedPolityCount": represented_count,
        "boundGeometryCount": sum(1 for values in bindings_by_feature.values() if values),
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(
            "Map presentation validation passed: "
            f"{summary['bindingCount']} bindings, {summary['focusRequestCount']} event focus requests, {summary['representedPolityCount']} declared representations, "
            f"{summary['boundGeometryCount']} bound geometries."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
