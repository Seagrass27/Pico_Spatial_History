#!/usr/bin/env python3
"""Verify that event-related polities use their required china/world map context."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAMES = ASSETS / "historical_territories_researched"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    requirement = load(ROOT / "tools" / "polity_map_context_requirements.json")
    world = set(requirement["worldPolityIds"])
    events = load(ASSETS / "events_full.json")
    bindings = {(row["frameId"], row["polityId"]): row["featureId"] for row in load(ASSETS / "territory_polity_bindings.json")["bindings"]}
    cache: dict[str, dict[str, str]] = {}
    issues: list[dict[str, str]] = []
    for event in events:
        for view_name, view in (event.get("mapViews") or {}).items():
            if not isinstance(view, dict):
                continue
            frame_id = view.get("frameId")
            if not isinstance(frame_id, str):
                continue
            if frame_id not in cache:
                cache[frame_id] = {feature["properties"]["id"]: feature["properties"].get("historicalContext") for feature in load(FRAMES / f"{frame_id}.geojson").get("features", [])}
            for relation in event.get("polityRelations") or []:
                polity_id = relation.get("polityId")
                if not isinstance(polity_id, str):
                    continue
                feature_id = bindings.get((frame_id, polity_id))
                context = cache[frame_id].get(feature_id)
                expected = "world" if polity_id in world else requirement["defaultHistoricalContext"]
                if context is not None and context != expected:
                    issues.append({"eventId": event["id"], "viewName": view_name, "polityId": polity_id, "actualContext": str(context), "expectedContext": expected})
    report = {"issueCount": len(issues), "issues": issues}
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Relation-map context: {len(issues)} issue(s).")
        for issue in issues:
            print(f"- {issue['eventId']}/{issue['viewName']}: {issue['polityId']} maps to {issue['actualContext']}, expected {issue['expectedContext']}")
    return 1 if args.strict and issues else 0


if __name__ == "__main__":
    sys.exit(main())
