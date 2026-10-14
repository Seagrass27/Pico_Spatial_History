#!/usr/bin/env python3
"""Validate continuous territorial presence on event maps.

This is intentionally separate from event-polity relation coverage.  A map for
an epidemic, book, or institutional event still has to show every reviewed
regional polity that was continuously present at that time, even when that
polity is not a direct participant in the event.

Examples:
    python3 tools/validate_territorial_continuity.py --timeline-period han --strict
    python3 tools/validate_territorial_continuity.py --timeline-period song --strict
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
PERIODS_PATH = ASSETS / "territorial_presence_periods.json"
PRESENCE_MODES = {
    "continuous-regional-control",
    "continuous-regional-or-operational-control",
}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def point(year: object, sequence: object = 0) -> tuple[int, int] | None:
    if not isinstance(year, int) or not isinstance(sequence, int) or sequence < 0:
        return None
    return year, sequence


def selected(event: dict[str, Any], args: argparse.Namespace) -> bool:
    return (
        (not args.timeline_period or event.get("timelinePeriodId") in args.timeline_period)
        and (not args.dynasty_id or event.get("dynastyId") in args.dynasty_id)
        and (not args.event_id or event.get("id") in args.event_id)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeline-period", action="append", default=[])
    parser.add_argument("--dynasty-id", action="append", default=[])
    parser.add_argument("--event-id", action="append", default=[])
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    all_events = load(ASSETS / "events_full.json")
    events = [event for event in all_events if selected(event, args)]
    events_by_id = {event.get("id"): event for event in all_events if isinstance(event.get("id"), str)}
    polity_ids = {row["id"] for row in load(ASSETS / "polities_full.json") if isinstance(row.get("id"), str)}
    binding_rows = load(ASSETS / "territory_polity_bindings.json").get("bindings", [])
    bound = {
        (row.get("frameId"), row.get("polityId"))
        for row in binding_rows
        if isinstance(row, dict) and isinstance(row.get("frameId"), str) and isinstance(row.get("polityId"), str)
    }
    document = load(PERIODS_PATH)
    periods = document.get("periods", [])
    schema_errors: list[str] = []
    if not isinstance(document.get("schemaVersion"), int):
        schema_errors.append("schemaVersion must be an integer")
    if not isinstance(periods, list):
        schema_errors.append("periods must be an array")
        periods = []

    normalized: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for index, period in enumerate(periods):
        prefix = f"presence period #{index}"
        if not isinstance(period, dict):
            schema_errors.append(f"{prefix}: must be an object")
            continue
        period_id = period.get("id")
        if not isinstance(period_id, str) or not period_id:
            schema_errors.append(f"{prefix}: id is required")
            continue
        if period_id in seen_ids:
            schema_errors.append(f"{prefix}: duplicate id {period_id}")
        seen_ids.add(period_id)
        polity_id = period.get("polityId")
        if polity_id not in polity_ids:
            schema_errors.append(f"{period_id}: polityId {polity_id!r} does not resolve")
        start = point(period.get("startYear"), period.get("startSequenceInYear", 0))
        end = point(period.get("endYear"), period.get("endSequenceInYear", 0))
        if start is None or end is None:
            schema_errors.append(f"{period_id}: start/end year and sequence must be non-negative integers")
        elif end < start:
            schema_errors.append(f"{period_id}: end must not precede start")
        if not isinstance(period.get("endInclusive"), bool):
            schema_errors.append(f"{period_id}: endInclusive must be boolean")
        if period.get("presenceMode") not in PRESENCE_MODES:
            schema_errors.append(f"{period_id}: unsupported presenceMode")
        timeline_periods = period.get("timelinePeriodIds")
        if not isinstance(timeline_periods, list) or not timeline_periods or not all(isinstance(value, str) for value in timeline_periods):
            schema_errors.append(f"{period_id}: timelinePeriodIds must be a non-empty string array")
        if not isinstance(period.get("representationLabelZh"), str) or not period["representationLabelZh"]:
            schema_errors.append(f"{period_id}: representationLabelZh is required")
        if not isinstance(period.get("historicalBasis"), str) or not period["historicalBasis"]:
            schema_errors.append(f"{period_id}: historicalBasis is required")
        transition_event_id = period.get("transitionEventId")
        transition = events_by_id.get(transition_event_id)
        if transition is None:
            schema_errors.append(f"{period_id}: transitionEventId {transition_event_id!r} does not resolve")
        elif start and point(transition.get("year"), transition.get("sequenceInYear", 0)) != start:
            schema_errors.append(f"{period_id}: transition event must occur at the phase start")
        if start and end and isinstance(polity_id, str) and isinstance(timeline_periods, list):
            normalized.append({
                "id": period_id,
                "polityId": polity_id,
                "start": start,
                "end": end,
                "endInclusive": period.get("endInclusive"),
                "timelinePeriodIds": set(timeline_periods),
            })

    def default_snapshot_point(event: dict[str, Any]) -> tuple[int, int] | None:
        """Return the time claimed by the default *map*, not event start.

        Territorial handovers deliberately use an event's `after` map as the
        default.  Testing only `event.year` therefore wrongly required a
        defeated polity to remain visible on its post-transition map.  The
        view's snapshot fields are the authoritative cartographic time; old
        records without them retain the event-date fallback.
        """
        default = event.get("mapViews", {}).get("default", {})
        if not isinstance(default, dict):
            return point(event.get("year"), event.get("sequenceInYear", 0))
        return point(
            default.get("snapshotYear", default.get("year", event.get("year"))),
            default.get("snapshotSequenceInYear", event.get("sequenceInYear", 0)),
        )

    def active(period: dict[str, Any], event: dict[str, Any]) -> bool:
        snapshot = default_snapshot_point(event)
        if snapshot is None or event.get("timelinePeriodId") not in period["timelinePeriodIds"]:
            return False
        before_end = snapshot <= period["end"] if period["endInclusive"] else snapshot < period["end"]
        return period["start"] <= snapshot and before_end

    issues: list[dict[str, Any]] = []
    checks_by_period: defaultdict[str, int] = defaultdict(int)
    for event in events:
        for period in normalized:
            if not active(period, event):
                continue
            checks_by_period[period["id"]] += 1
            default = event.get("mapViews", {}).get("default", {})
            frame_id = default.get("frameId") if isinstance(default, dict) else None
            declared = default.get("representedPolityIds", []) if isinstance(default, dict) else []
            if not isinstance(declared, list):
                declared = []
            missing: list[str] = []
            if not isinstance(frame_id, str):
                missing.append("missing default map frame")
            elif period["polityId"] not in declared:
                missing.append("not declared in representedPolityIds")
            if isinstance(frame_id, str) and (frame_id, period["polityId"]) not in bound:
                missing.append("no bound geometry in frame")
            if missing:
                issues.append({
                    "eventId": event.get("id"),
                    "year": event.get("year"),
                    "eventNameZh": event.get("nameZh"),
                    "presencePeriodId": period["id"],
                    "polityId": period["polityId"],
                    "frameId": frame_id,
                    "issues": missing,
                })

    report = {
        "scope": {"timelinePeriods": args.timeline_period, "dynastyIds": args.dynasty_id},
        "eventCount": len(events),
        "presencePeriodCount": len(normalized),
        "checksByPresencePeriod": dict(sorted(checks_by_period.items())),
        "schemaErrors": schema_errors,
        "continuityIssues": issues,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        total_checks = sum(checks_by_period.values())
        print(
            "Territorial continuity: "
            f"{total_checks - len(issues)}/{total_checks} active polity-map checks passed; "
            f"{len(issues)} continuity issue(s), {len(schema_errors)} schema issue(s)."
        )
        for issue in issues:
            print(
                f"- {issue['eventId']} {issue['year']} {issue['eventNameZh']}: "
                f"{issue['polityId']} / {issue['presencePeriodId']} — {', '.join(issue['issues'])}"
            )
        for error in schema_errors:
            print(f"- schema: {error}")
    return 1 if args.strict and (schema_errors or issues) else 0


if __name__ == "__main__":
    sys.exit(main())
