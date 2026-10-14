#!/usr/bin/env python3
"""Audit the map-coverage contract for the historical event dataset.

The app deliberately keeps two layers separate:

* every map feature is a point-in-time cartographic fact tagged ``china`` or
  ``world``; it does not need a canonical app polity record;
* an event's linked people, rulers and political subjects are the much smaller
  set that need canonical IDs.

Run from the project root:

    python3 tools/audit_history_map_coverage.py
    python3 tools/audit_history_map_coverage.py --json
    python3 tools/audit_history_map_coverage.py --strict
    python3 tools/audit_history_map_coverage.py --timeline-period chu_han_transition --timeline-period han --timeline-period three_kingdoms --strict

``--strict`` is intentionally expected to fail until the staged programme has
given every included event an audited default map.  It is the release gate, not
the day-to-day relation-ID validator.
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
ALLOWED_CONTEXTS = {"china", "world"}
EXACT_SOURCE_STATUS = "exact-source-range"
CURATED_ACTOR_OVERLAY_MODE = "exact-source-year-with-curated-actor-overlay"
TRANSITION_WITH_CURATED_ACTOR_OVERLAY_MODE = "historical-transition-event-frame-with-curated-actor-overlay"
WHOLE_MAP_RECONSTRUCTION_MODE = "whole-map-semantic-reconstruction"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def frame_asset(frame: dict[str, Any]) -> Path:
    return ASSETS / "historical_territories_researched" / Path(frame["path"]).name


def map_issue(event: dict[str, Any], message: str) -> str:
    return f"{event.get('id', '<missing>')} ({event.get('nameZh', '')}): {message}"


def audit(timeline_periods: set[str] | None = None) -> dict[str, Any]:
    all_events = load_json(ASSETS / "events_full.json")
    events = [
        event for event in all_events
        if not timeline_periods or event.get("timelinePeriodId") in timeline_periods
    ]
    index = load_json(ASSETS / "historical_territories_researched_index.json")
    frames = {
        frame["id"]: frame
        for frame in index.get("frames", [])
        if isinstance(frame, dict) and isinstance(frame.get("id"), str)
    }

    report: dict[str, Any] = {
        "eventCount": len(events),
        "sourceEventCount": len(all_events),
        "timelinePeriodFilter": sorted(timeline_periods) if timeline_periods else [],
        "frameCount": len(frames),
        "defaultMapCount": 0,
        "exactDefaultMapCount": 0,
        "curatedActorOverlayDefaultMapCount": 0,
        "transitionActorOverlayDefaultMapCount": 0,
        "wholeMapReconstructionDefaultMapCount": 0,
        "transitionDefaultMapCount": 0,
        "verifiedReuseDefaultMapCount": 0,
        "missingDefaultMapEvents": [],
        "mapContractIssues": [],
        "frameDataIssues": [],
        "periods": {},
        "usedFrames": {},
    }
    used_frame_ids: set[str] = set()
    period_counts: dict[str, Counter[str]] = defaultdict(Counter)

    for event in events:
        period_id = str(event.get("timelinePeriodId") or event.get("dynastyId") or "unassigned")
        period = period_counts[period_id]
        period["events"] += 1
        map_views = event.get("mapViews")
        default_view = map_views.get("default") if isinstance(map_views, dict) else None
        if not isinstance(default_view, dict):
            report["missingDefaultMapEvents"].append(event["id"])
            period["missingDefault"] += 1
            continue

        report["defaultMapCount"] += 1
        period["defaultMaps"] += 1
        event_year = event.get("year")
        view_year = default_view.get("year")
        frame_id = default_view.get("frameId")
        change = event.get("territoryChange")
        after_view = map_views.get("after") if isinstance(map_views, dict) else None
        default_is_declared_after = (
            isinstance(change, dict)
            and change.get("mode") == "requires-before-after"
            and isinstance(after_view, dict)
            and default_view.get("frameId") == after_view.get("frameId")
            and default_view.get("snapshotYear", default_view.get("year"))
            == after_view.get("snapshotYear", after_view.get("year"))
            and default_view.get("snapshotSequenceInYear", 0)
            == after_view.get("snapshotSequenceInYear", 0)
        )
        if not isinstance(event_year, int):
            report["mapContractIssues"].append(map_issue(event, "event year must be an integer"))
            period["issues"] += 1
            continue
        if not default_is_declared_after and view_year != event_year:
            report["mapContractIssues"].append(
                map_issue(event, f"default map year {view_year!r} must equal event year {event_year}")
            )
            period["issues"] += 1
        if not isinstance(frame_id, str) or frame_id not in frames:
            report["mapContractIssues"].append(map_issue(event, f"unknown default frame {frame_id!r}"))
            period["issues"] += 1
            continue

        used_frame_ids.add(frame_id)
        event_years = frames[frame_id].get("eventYears", [])
        required_frame_year = view_year if default_is_declared_after else event_year
        if required_frame_year in event_years:
            if frames[frame_id].get("generationMode") == WHOLE_MAP_RECONSTRUCTION_MODE:
                report["wholeMapReconstructionDefaultMapCount"] += 1
                period["wholeMapReconstruction"] += 1
                continue
            if frames[frame_id].get("generationMode") == TRANSITION_WITH_CURATED_ACTOR_OVERLAY_MODE:
                report["transitionActorOverlayDefaultMapCount"] += 1
                period["transitionActorOverlay"] += 1
                continue
            if frames[frame_id].get("generationMode") == "historical-transition-event-frame":
                report["transitionDefaultMapCount"] += 1
                period["transition"] += 1
                continue
            if frames[frame_id].get("generationMode") == CURATED_ACTOR_OVERLAY_MODE:
                report["curatedActorOverlayDefaultMapCount"] += 1
                period["curatedActorOverlay"] += 1
                continue
            report["exactDefaultMapCount"] += 1
            period["exact"] += 1
            continue

        # An old or deliberately reused geometry is allowed only when the
        # record carries an explicit historical verification.  New events
        # should normally create an event-year frame instead.
        evidence = default_view.get("reuseEvidence")
        if isinstance(evidence, dict) and evidence.get("status") == "verified-unchanged" and evidence.get("basis"):
            report["verifiedReuseDefaultMapCount"] += 1
            period["verifiedReuse"] += 1
        else:
            report["mapContractIssues"].append(
                map_issue(
                    event,
                    f"frame {frame_id!r} does not contain required map year {required_frame_year}; "
                    "create an event-year frame or add reviewed reuseEvidence",
                )
            )
            period["issues"] += 1

    # A frame is validated once even if several event views refer to it.  This
    # protects China/world separation without implying that every displayed
    # polity must be an event-linked canonical entity.
    for frame_id in sorted(used_frame_ids):
        frame = frames[frame_id]
        path = frame_asset(frame)
        frame_report: dict[str, Any] = {
            "eventYears": frame.get("eventYears", []),
            "featureCount": 0,
            "contexts": {},
            "issues": [],
        }
        if not path.exists():
            frame_report["issues"].append(f"missing GeoJSON asset: {path.name}")
            report["frameDataIssues"].append(f"{frame_id}: {frame_report['issues'][-1]}")
            report["usedFrames"][frame_id] = frame_report
            continue
        geojson = load_json(path)
        features = geojson.get("features", [])
        context_counts: Counter[str] = Counter()
        frame_years = set(frame.get("eventYears", []))
        for number, feature in enumerate(features):
            properties = feature.get("properties", {}) if isinstance(feature, dict) else {}
            frame_report["featureCount"] += 1
            context = properties.get("historicalContext")
            context_counts[str(context)] += 1
            prefix = f"feature #{number}"
            if context not in ALLOWED_CONTEXTS:
                frame_report["issues"].append(f"{prefix}: invalid historicalContext={context!r}")
            for required in ("id", "nameZh", "temporalStatus", "geometryBasis", "source"):
                if not properties.get(required):
                    frame_report["issues"].append(f"{prefix}: missing {required}")
            feature_year = properties.get("eventYear")
            if feature_year not in frame_years:
                frame_report["issues"].append(
                    f"{prefix}: eventYear={feature_year!r} is absent from frame eventYears={sorted(frame_years)}"
                )
            if properties.get("temporalStatus") == EXACT_SOURCE_STATUS:
                start = properties.get("sourceValidFrom")
                end = properties.get("sourceValidTo")
                if not isinstance(start, int) or not isinstance(end, int) or start > feature_year or feature_year > end:
                    frame_report["issues"].append(
                        f"{prefix}: exact-source-range needs sourceValidFrom/sourceValidTo covering {feature_year!r}"
                    )
        frame_report["contexts"] = dict(sorted(context_counts.items()))
        report["usedFrames"][frame_id] = frame_report
        report["frameDataIssues"].extend(f"{frame_id}: {issue}" for issue in frame_report["issues"])

    report["periods"] = {
        period_id: dict(counts)
        for period_id, counts in sorted(period_counts.items())
    }
    return report


def print_human(report: dict[str, Any]) -> None:
    print(
        "Map coverage: "
        f"{report['defaultMapCount']}/{report['eventCount']} events have default maps; "
        f"{report['exactDefaultMapCount']} source-exact, "
        f"{report['wholeMapReconstructionDefaultMapCount']} whole-map reconstructions, "
        f"{report['transitionDefaultMapCount']} documented transition, "
        f"{report['curatedActorOverlayDefaultMapCount']} curated actor overlay, "
        f"{report['transitionActorOverlayDefaultMapCount']} transition plus curated actor overlay, "
        f"{report['verifiedReuseDefaultMapCount']} reviewed reuse."
    )
    print(
        "Integrity: "
        f"{len(report['mapContractIssues'])} map-contract issue(s), "
        f"{len(report['frameDataIssues'])} frame-data issue(s)."
    )
    print("\nPeriod\tevents\tdefault\texact\twhole-map\ttransition\tactor overlay\ttransition+actor\treuse\tmissing\tissues")
    for period_id, counts in report["periods"].items():
        print(
            f"{period_id}\t{counts.get('events', 0)}\t{counts.get('defaultMaps', 0)}\t"
            f"{counts.get('exact', 0)}\t{counts.get('wholeMapReconstruction', 0)}\t{counts.get('transition', 0)}\t{counts.get('curatedActorOverlay', 0)}\t{counts.get('transitionActorOverlay', 0)}\t{counts.get('verifiedReuse', 0)}\t"
            f"{counts.get('missingDefault', 0)}\t{counts.get('issues', 0)}"
        )
    if report["mapContractIssues"]:
        print("\nMap contract issues:")
        print("\n".join(f"- {issue}" for issue in report["mapContractIssues"]))
    if report["frameDataIssues"]:
        print("\nFrame data issues:")
        print("\n".join(f"- {issue}" for issue in report["frameDataIssues"]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="emit a machine-readable report")
    parser.add_argument(
        "--timeline-period", action="append", default=[], metavar="ID",
        help="limit the audit/release gate to one timelinePeriodId; repeat for a multi-period scope",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="fail unless every event has an exact or reviewed-reuse default map and all used frames are valid",
    )
    args = parser.parse_args()
    report = audit(set(args.timeline_period) or None)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_human(report)
    # A normal invocation is an inventory tool and must remain useful while
    # the staged backfill is in progress.  CI/release callers opt into the
    # hard gate with --strict.
    failed = False
    if args.strict:
        failed = bool(
            report["missingDefaultMapEvents"]
            or report["mapContractIssues"]
            or report["frameDataIssues"]
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
