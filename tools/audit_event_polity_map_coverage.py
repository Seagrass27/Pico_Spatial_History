#!/usr/bin/env python3
"""Audit whether event political subjects are represented in their event maps.

This deliberately measures a different contract from map-frame availability:
an event can have a same-year map and still omit a primary, allied, opposing,
subject, or target polity from the rendered China map.  Use the report to plan
data-completion batches; use ``--strict`` as the release gate for a completed
dynasty/period batch.

Examples:

    python3 tools/audit_event_polity_map_coverage.py
    python3 tools/audit_event_polity_map_coverage.py --timeline-period han --strict
    python3 tools/audit_event_polity_map_coverage.py --dynasty-id tang
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
MAP_REQUIRED_RELATION_TYPES = {"primary", "opponent", "ally", "subject", "target"}


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeline-period", action="append", default=[])
    parser.add_argument("--dynasty-id", action="append", default=[])
    parser.add_argument("--event-id", action="append", default=[])
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--out", type=Path)
    return parser.parse_args()


def selected(event: dict[str, Any], args: argparse.Namespace) -> bool:
    return (
        (not args.timeline_period or event.get("timelinePeriodId") in args.timeline_period)
        and (not args.dynasty_id or event.get("dynastyId") in args.dynasty_id)
        and (not args.event_id or event.get("id") in args.event_id)
    )


def ordered_unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def main() -> int:
    args = parse_args()
    events = [event for event in load("events_full.json") if selected(event, args)]
    polities = {row["id"]: row["nameZh"] for row in load("polities_full.json")}
    bindings = load("territory_polity_bindings.json").get("bindings", [])
    bound_polities_by_frame: dict[str, set[str]] = defaultdict(set)
    for row in bindings:
        if isinstance(row, dict) and isinstance(row.get("frameId"), str) and isinstance(row.get("polityId"), str):
            bound_polities_by_frame[row["frameId"]].add(row["polityId"])

    rows: list[dict[str, Any]] = []
    missing_by_period: dict[str, Counter[str]] = defaultdict(Counter)
    missing_by_dynasty: dict[str, Counter[str]] = defaultdict(Counter)
    total_required = total_represented = 0
    fully_linked = fully_geometry_represented = fully_declared = incomplete_relation_events = 0

    for event in events:
        relations = event.get("polityRelations", [])
        if not relations:
            incomplete_relation_events += 1
            continue
        fully_linked += 1
        views = event.get("mapViews", {})
        if not isinstance(views, dict):
            views = {}
        default = views.get("default", {})
        frame_id = default.get("frameId") if isinstance(default, dict) else None
        required = ordered_unique([
            relation.get("polityId")
            for relation in relations
            if isinstance(relation, dict)
            and relation.get("relationType") in MAP_REQUIRED_RELATION_TYPES
            and isinstance(relation.get("polityId"), str)
        ])
        required_set = set(required)
        # For a territorial-change event a defeated/ceded polity correctly
        # belongs on the pre-event map and may no longer exist on the default
        # post-event map.  Coverage therefore spans every named map view,
        # rather than forcing an impossible simultaneous representation in the
        # default view.  Non-change events ordinarily have only ``default``
        # and retain the previous behaviour.
        bound_by_view: dict[str, set[str]] = {}
        declared_by_view: dict[str, set[str]] = {}
        focus_without_geometry: list[str] = []
        bad_declarations: list[str] = []
        for view_name, view in views.items():
            if not isinstance(view, dict):
                continue
            view_frame_id = view.get("frameId")
            bound = bound_polities_by_frame.get(view_frame_id, set())
            declared = view.get("representedPolityIds", [])
            focus = view.get("focusPolityIds", [])
            if not isinstance(declared, list):
                declared = []
            if not isinstance(focus, list):
                focus = []
            bound_by_view[str(view_name)] = bound
            declared_by_view[str(view_name)] = set(declared)
            bad_declarations.extend(
                f"{view_name}:{polity_id}" for polity_id in sorted(set(declared) - bound)
            )
            focus_without_geometry.extend(
                f"{view_name}:{polity_id}" for polity_id in sorted(set(focus) - bound)
            )
        all_bound = set().union(*bound_by_view.values()) if bound_by_view else set()
        all_declared = set().union(*declared_by_view.values()) if declared_by_view else set()
        represented = required_set & all_bound
        missing_geometry = sorted(required_set - all_bound)
        missing_declaration = sorted(required_set - all_declared)
        total_required += len(required_set)
        total_represented += len(represented)
        if not missing_geometry:
            fully_geometry_represented += 1
        if not missing_declaration and not bad_declarations:
            fully_declared += 1
        for polity_id in missing_geometry:
            missing_by_period[event.get("timelinePeriodId", "<none>")][polity_id] += 1
            missing_by_dynasty[event.get("dynastyId", "<none>")][polity_id] += 1
        rows.append({
            "eventId": event["id"],
            "year": event["year"],
            "nameZh": event["nameZh"],
            "dynastyId": event.get("dynastyId"),
            "timelinePeriodId": event.get("timelinePeriodId"),
            "frameId": frame_id,
            "viewFrameIds": {
                view_name: view.get("frameId")
                for view_name, view in views.items()
                if isinstance(view, dict)
            },
            "requiredPolityIds": required,
            "requiredPolityNames": [polities.get(polity_id, polity_id) for polity_id in required],
            "representedPolityIds": sorted(represented),
            "missingGeometryPolityIds": missing_geometry,
            "missingDeclarationPolityIds": missing_declaration,
            "badDeclaredPolityIds": bad_declarations,
            "focusWithoutGeometryPolityIds": focus_without_geometry,
        })

    def priority(counter: Counter[str]) -> list[dict[str, Any]]:
        return [
            {"polityId": polity_id, "nameZh": polities.get(polity_id, polity_id), "missingEventCount": count}
            for polity_id, count in counter.most_common()
        ]

    geometry_issue_rows = [row for row in rows if row["missingGeometryPolityIds"]]
    declaration_issue_rows = [
        row for row in rows
        if row["missingDeclarationPolityIds"] or row["badDeclaredPolityIds"]
    ]
    report = {
        "scope": {"timelinePeriods": args.timeline_period, "dynastyIds": args.dynasty_id},
        "summary": {
            "eventCount": len(events),
            "eventsWithPolityRelations": fully_linked,
            "eventsWithoutPolityRelations": incomplete_relation_events,
            "eventsWithRequiredPolitiesMapped": fully_geometry_represented,
            "eventsWithRepresentationContractDeclared": fully_declared,
            "requiredPolityReferences": total_required,
            "representedPolityReferences": total_represented,
            "representationRate": round(total_represented / total_required, 4) if total_required else 1.0,
            "geometryIssueEventCount": len(geometry_issue_rows),
            "declarationIssueEventCount": len(declaration_issue_rows),
        },
        "priorityByTimelinePeriod": {period: priority(counter) for period, counter in sorted(missing_by_period.items())},
        "priorityByDynasty": {dynasty: priority(counter) for dynasty, counter in sorted(missing_by_dynasty.items())},
        "geometryIssues": geometry_issue_rows,
        "declarationIssues": declaration_issue_rows,
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    print(
        "Event-polity map coverage: "
        f"{fully_geometry_represented}/{fully_linked} relation-complete events have every required political subject mapped; "
        f"{total_represented}/{total_required} required political subjects mapped; "
        f"{fully_declared}/{fully_linked} declare the representation contract; "
        f"{incomplete_relation_events} events still lack explicit polity relations."
    )
    if geometry_issue_rows:
        print("Top missing map subjects:")
        for item in sorted(
            (item for counter in missing_by_period.values() for item in priority(counter)),
            key=lambda item: item["missingEventCount"],
            reverse=True,
        )[:12]:
            print(f"- {item['nameZh']} ({item['polityId']}): {item['missingEventCount']} event(s)")
    if args.strict and (geometry_issue_rows or declaration_issue_rows or incomplete_relation_events):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
