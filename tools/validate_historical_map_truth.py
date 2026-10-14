#!/usr/bin/env python3
"""Truth-level gate for the all-dynasty historical completion programme.

Unlike the existing relation and presentation gates, this tool intentionally
checks assertions that a syntactically valid GeoJSON package can still get
wrong: polity existence at the displayed time, event-map state declarations,
pre/post maps for territorial changes, positive-area China-layer overlap,
low-fidelity rectangular actor geometry, and leaked implementation prose.

It is expected to fail until every dynasty has been migrated to the contract.
Run the final release gate with:

    /private/tmp/geoenv/bin/python tools/validate_historical_map_truth.py --strict
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

from shapely.geometry import shape


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
CONTRACT = ROOT / "tools" / "history_completion_contract.json"
TECHNICAL_NOTE = re.compile(
    r"(?:capital(?:Coords)?|startYear|endYear|chgis|timeline|events?|"
    r"字段|写法对齐|对齐events|TODO|FIXME|构建|生成器)",
    re.IGNORECASE,
)
CHANGE_MODES = {"no-territorial-change", "requires-before-after"}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def point(year: object, sequence: object = 0) -> tuple[int, int] | None:
    if not isinstance(year, int) or not isinstance(sequence, int) or sequence < 0:
        return None
    return year, sequence


def frame_snapshot(frame: dict[str, Any], view: dict[str, Any] | None = None) -> tuple[int, int] | None:
    """A named before/after view may carry a same-year sequence override."""
    view = view or {}
    year = view.get("snapshotYear", view.get("year", frame.get("snapshotYear")))
    sequence = view.get("snapshotSequenceInYear", frame.get("snapshotSequenceInYear", 0))
    return point(year, sequence)


def is_axis_aligned_rectangle(geometry: dict[str, Any]) -> bool:
    """Reject exact bounding-box stand-ins while allowing genuine polygons."""
    try:
        parsed = shape(geometry)
    except Exception:
        return False
    polygons = [parsed] if parsed.geom_type == "Polygon" else list(getattr(parsed, "geoms", []))
    for polygon in polygons:
        if polygon.geom_type != "Polygon" or polygon.is_empty or polygon.interiors:
            continue
        coords = list(polygon.exterior.coords)
        if len(coords) != 5:
            continue
        unique = {(round(x, 10), round(y, 10)) for x, y in coords[:-1]}
        if len(unique) != 4:
            continue
        xs = {x for x, _ in unique}
        ys = {y for _, y in unique}
        if len(xs) == len(ys) == 2 and unique == {(x, y) for x in xs for y in ys}:
            return True
    return False


def selected(event: dict[str, Any], periods: set[str], dynasties: set[str], event_ids: set[str]) -> bool:
    return (
        (not periods or event.get("timelinePeriodId") in periods)
        and (not dynasties or event.get("dynastyId") in dynasties)
        and (not event_ids or event.get("id") in event_ids)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeline-period", action="append", default=[])
    parser.add_argument("--dynasty-id", action="append", default=[])
    parser.add_argument("--event-id", action="append", default=[])
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    # The contract itself is a release dependency: do not silently run a
    # weakened validator if a future edit removes one of its hard sections.
    contract = load(CONTRACT)
    if contract.get("schemaVersion") != 1 or not contract.get("map", {}).get("topology", {}).get("required"):
        raise SystemExit("history_completion_contract.json is missing required map-topology constraints")

    all_events = load(ASSETS / "events_full.json")
    periods, dynasties, event_ids = set(args.timeline_period), set(args.dynasty_id), set(args.event_id)
    events = [event for event in all_events if selected(event, periods, dynasties, event_ids)]
    polities = {row.get("id"): row for row in load(ASSETS / "polities_full.json") if isinstance(row.get("id"), str)}
    index = load(ASSETS / "historical_territories_researched_index.json")
    frames = {row.get("id"): row for row in index.get("frames", []) if isinstance(row, dict) and isinstance(row.get("id"), str)}
    bindings_doc = load(ASSETS / "territory_polity_bindings.json")
    bindings: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in bindings_doc.get("bindings", []):
        if isinstance(row, dict) and isinstance(row.get("frameId"), str) and isinstance(row.get("featureId"), str) and isinstance(row.get("polityId"), str):
            bindings[(row["frameId"], row["polityId"])].add(row["featureId"])

    errors: list[str] = []
    warnings: list[str] = []
    used_views: list[tuple[dict[str, Any], str, dict[str, Any]]] = []
    required_frames: set[str] = set()

    for polity_id, polity in polities.items():
        note = polity.get("note")
        if isinstance(note, str) and TECHNICAL_NOTE.search(note):
            errors.append(f"polity {polity_id}: note contains implementation/data-maintenance prose")

    for event in events:
        event_id = str(event.get("id", "<missing>"))
        event_point = point(event.get("year"), event.get("sequenceInYear", 0))
        change_mode: str | None = None
        after_view: dict[str, Any] | None = None
        if event_point is None:
            errors.append(f"event {event_id}: missing valid year/sequenceInYear")
            continue
        if not isinstance(event.get("timelinePeriodId"), str) or not event["timelinePeriodId"]:
            errors.append(f"event {event_id}: no main timelinePeriodId")

        change = event.get("territoryChange")
        if not isinstance(change, dict):
            errors.append(f"event {event_id}: missing territoryChange declaration")
        else:
            mode = change.get("mode")
            change_mode = mode if isinstance(mode, str) else None
            if mode not in CHANGE_MODES:
                errors.append(f"event {event_id}: unsupported territoryChange.mode={mode!r}")
            if not isinstance(change.get("basisZh"), str) or not change["basisZh"].strip():
                errors.append(f"event {event_id}: territoryChange requires a historical basis")
            if mode == "requires-before-after":
                views = event.get("mapViews", {})
                if isinstance(views, dict):
                    before, after = views.get("before"), views.get("after")
                else:
                    before, after = None, None
                if not isinstance(before, dict) or not isinstance(after, dict):
                    errors.append(f"event {event_id}: territorial change requires mapViews.before and mapViews.after")
                else:
                    after_view = after
                    before_point = frame_snapshot(frames.get(before.get("frameId"), {}), before)
                    after_point = frame_snapshot(frames.get(after.get("frameId"), {}), after)
                    if before_point is None or after_point is None or before_point >= after_point:
                        errors.append(f"event {event_id}: before map must precede after map")

        views = event.get("mapViews")
        if not isinstance(views, dict) or not isinstance(views.get("default"), dict):
            errors.append(f"event {event_id}: missing default map")
            continue
        for view_name, view in views.items():
            if not isinstance(view, dict):
                errors.append(f"event {event_id}/{view_name}: map view must be an object")
                continue
            frame_id = view.get("frameId")
            frame = frames.get(frame_id)
            if frame is None:
                errors.append(f"event {event_id}/{view_name}: unknown frame {frame_id!r}")
                continue
            snapshot = frame_snapshot(frame, view)
            if snapshot is None:
                errors.append(f"event {event_id}/{view_name}: invalid snapshot point")
                continue
            if view_name == "default":
                if change_mode == "requires-before-after":
                    after_point = frame_snapshot(frames.get(after_view.get("frameId"), {}), after_view) if after_view else None
                    if after_point is None or snapshot != after_point:
                        errors.append(f"event {event_id}: default map must equal the declared post-change map")
                elif snapshot != event_point:
                    errors.append(f"event {event_id}: default map point {snapshot} must equal event point {event_point}")
            represented = view.get("representedPolityIds", [])
            if not isinstance(represented, list):
                errors.append(f"event {event_id}/{view_name}: representedPolityIds must be an array")
                represented = []
            for polity_id in represented:
                polity = polities.get(polity_id)
                if polity is None:
                    errors.append(f"event {event_id}/{view_name}: unknown polity {polity_id!r}")
                    continue
                start, end = polity.get("startYear"), polity.get("endYear")
                if not isinstance(start, int) or not isinstance(end, int):
                    errors.append(f"polity {polity_id}: invalid lifecycle years")
                elif not start <= snapshot[0] <= end:
                    errors.append(
                        f"event {event_id}/{view_name}: {polity_id} is represented at {snapshot[0]} outside its lifecycle {start}..{end}"
                    )
                if not bindings.get((frame_id, polity_id)):
                    errors.append(f"event {event_id}/{view_name}: {polity_id} has no bound frame geometry")
            used_views.append((event, str(view_name), view))
            required_frames.add(frame_id)

    feature_cache: dict[str, list[dict[str, Any]]] = {}
    for frame_id in sorted(required_frames):
        frame = frames[frame_id]
        path = FRAME_DIR / Path(str(frame.get("path", ""))).name
        if not path.exists():
            errors.append(f"frame {frame_id}: missing GeoJSON")
            continue
        collection = load(path)
        snapshot_year = frame.get("snapshotYear")
        if not isinstance(snapshot_year, int):
            errors.append(f"frame {frame_id}: missing snapshotYear")
            continue
        features = [item for item in collection.get("features", []) if isinstance(item, dict) and isinstance(item.get("properties"), dict)]
        feature_cache[frame_id] = features
        china: list[tuple[str, Any]] = []
        for feature in features:
            props = feature["properties"]
            feature_id = str(props.get("id", "<missing>"))
            if props.get("eventYear") != snapshot_year:
                errors.append(f"frame {frame_id}/{feature_id}: eventYear does not equal snapshotYear")
            if props.get("historicalContext") not in {"china", "world"}:
                errors.append(f"frame {frame_id}/{feature_id}: invalid historicalContext")
            if props.get("temporalStatus") == "historical-evidence-guided-inference":
                if not isinstance(props.get("sourceComponents"), list) or not props["sourceComponents"]:
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference lacks documented source components")
                evidence = props.get("inferenceEvidence")
                if not isinstance(evidence, list) or not evidence or any(not isinstance(item, str) or not item.strip() for item in evidence):
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference lacks public evidence references")
                if props.get("inferenceConfidence") not in {"low", "medium"}:
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference needs low/medium confidence")
                if not isinstance(props.get("inferenceMethodZh"), str) or not props["inferenceMethodZh"].strip():
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference lacks method")
                if not isinstance(props.get("geographicalAnchorZh"), str) or not props["geographicalAnchorZh"].strip():
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference lacks geographical anchor")
                label = str(props.get("representationLabelZh", ""))
                if "推断" not in label or "非精确国界" not in label:
                    errors.append(f"frame {frame_id}/{feature_id}: evidence-guided inference must disclose non-boundary status")
                if "chgis" in json.dumps(props, ensure_ascii=False).lower():
                    errors.append(f"frame {frame_id}/{feature_id}: runtime inference must not embed CHGIS data or attribution")
            if not feature.get("geometry"):
                errors.append(f"frame {frame_id}/{feature_id}: absent geometry")
                continue
            try:
                geometry = shape(feature["geometry"])
            except Exception:
                errors.append(f"frame {frame_id}/{feature_id}: unreadable geometry")
                continue
            if not geometry.is_valid:
                errors.append(f"frame {frame_id}/{feature_id}: invalid geometry")
            if props.get("historicalContext") == "china" and not geometry.is_empty:
                china.append((feature_id, geometry))
            if is_axis_aligned_rectangle(feature["geometry"]):
                errors.append(f"frame {frame_id}/{feature_id}: axis-aligned rectangle is forbidden as a polity/control geometry")

        # Topology is checked after historical state checks: a clipped polygon
        # cannot hide an invalid coexisting polity, but it must still never
        # leave a positive-area visual overlap in the China map layer.
        for (left_id, left), (right_id, right) in combinations(china, 2):
            if not left.bounds or not right.bounds:
                continue
            if left.bounds[2] <= right.bounds[0] or right.bounds[2] <= left.bounds[0] or left.bounds[3] <= right.bounds[1] or right.bounds[3] <= left.bounds[1]:
                continue
            overlap = left.intersection(right).area
            tolerance = max(1e-9, min(left.area, right.area) * 1e-7)
            if overlap > tolerance:
                errors.append(f"frame {frame_id}: China features {left_id} and {right_id} overlap by positive area {overlap:.8f}")

    report = {
        "selectedEvents": len(events),
        "selectedMapViews": len(used_views),
        "checkedFrames": len(required_frames),
        "errors": errors,
        "warnings": warnings,
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            "Historical truth validation: "
            f"{len(events)} events, {len(used_views)} map views, {len(required_frames)} frames, {len(errors)} issue(s)."
        )
        for error in errors:
            print(f"- {error}")
    return 1 if args.strict and errors else 0


if __name__ == "__main__":
    sys.exit(main())
