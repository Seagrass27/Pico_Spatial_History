#!/usr/bin/env python3
"""Audit the explicit political-state contract for every territorial event.

This deliberately works at canonical-polity level, rather than comparing a
whole-China union.  A conquest can preserve the union of all coloured areas
while still wrongly delete the defeated state without transferring its area to
the victor.  Every ``requires-before-after`` event must therefore declare the
historical state changes which its two independently reconstructed maps claim.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from shapely.geometry import GeometryCollection, Polygon, shape
from shapely.ops import unary_union


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
VALID_CHANGES = {"ceases", "gains-area", "loses-area", "renamed", "continues"}
EPSILON = 1e-9
WESTERN_REGIONS_AOI = Polygon([
    (72.0, 35.5), (96.0, 35.5), (96.0, 43.5), (72.0, 43.5), (72.0, 35.5),
])
WESTERN_REGIONS_CORE_AOI = Polygon([
    (72.0, 35.5), (94.2, 35.5), (94.2, 43.5), (72.0, 43.5), (72.0, 35.5),
])
FRONTIER_CORE_POLITIES = {"xihan", "xin", "donghan", "caowei"}
FRONTIER_ALLOWED_ROLES = {"frontier-administrative-protectorate", "protectorate", "nominal-control"}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def geometry_equal(left: Any | None, right: Any | None) -> bool:
    if left is None or right is None:
        return left is right
    symmetric_difference = left.symmetric_difference(right).area
    scale = max(left.area, right.area, 1.0)
    return symmetric_difference <= scale * 1e-8


def coverage(container: Any | None, subject: Any | None) -> float:
    if container is None or subject is None or subject.is_empty or subject.area <= EPSILON:
        return 0.0
    return container.intersection(subject).area / subject.area


class MapData:
    def __init__(self, assets: Path, bindings_doc: dict[str, Any]):
        self.frame_dir = assets / "historical_territories_researched"
        self.features: dict[str, dict[str, dict[str, Any]]] = {}
        self.bindings: dict[tuple[str, str], set[str]] = defaultdict(set)
        self.feature_bindings: dict[tuple[str, str], set[str]] = defaultdict(set)
        for row in bindings_doc.get("bindings", []):
            if isinstance(row, dict) and all(isinstance(row.get(key), str) for key in ("frameId", "featureId", "polityId")):
                self.bindings[(row["frameId"], row["polityId"])].add(row["featureId"])
                self.feature_bindings[(row["frameId"], row["featureId"])].add(row["polityId"])

    def frame_features(self, frame_id: str) -> dict[str, dict[str, Any]]:
        if frame_id not in self.features:
            document = load(self.frame_dir / f"{frame_id}.geojson")
            self.features[frame_id] = {
                str(feature.get("properties", {}).get("id")): feature
                for feature in document.get("features", [])
                if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
            }
        return self.features[frame_id]

    def geometry(self, frame_id: str, polity_id: str) -> Any | None:
        geometries = []
        features = self.frame_features(frame_id)
        for feature_id in self.bindings.get((frame_id, polity_id), set()):
            feature = features.get(feature_id)
            if not feature or not feature.get("geometry"):
                continue
            geometry = shape(feature["geometry"])
            if not geometry.is_empty:
                geometries.append(geometry)
        return unary_union(geometries) if geometries else None

    def contexts(self, frame_id: str, polity_id: str) -> set[str]:
        features = self.frame_features(frame_id)
        return {
            str(features[feature_id]["properties"].get("historicalContext"))
            for feature_id in self.bindings.get((frame_id, polity_id), set())
            if feature_id in features
        }

    def state(self, frame_id: str, represented: object) -> dict[str, Any | None]:
        if not isinstance(represented, list):
            return {}
        return {polity_id: self.geometry(frame_id, polity_id) for polity_id in represented if isinstance(polity_id, str)}

    def frontier_core_errors(self, frame_id: str) -> list[str]:
        errors: list[str] = []
        for feature_id, feature in self.frame_features(frame_id).items():
            props = feature.get("properties", {})
            bound_polities = self.feature_bindings.get((frame_id, feature_id), set())
            role = str(props.get("polityRole") or "")
            source_name = str(props.get("sourceName") or "")
            name = str(props.get("nameZh") or "")
            context = str(props.get("historicalContext") or "")
            year = props.get("eventYear")
            geometry = shape(feature["geometry"]) if feature.get("geometry") else GeometryCollection()
            western_area = geometry.intersection(WESTERN_REGIONS_CORE_AOI).area if not geometry.is_empty else 0.0
            core_polities = bound_polities & FRONTIER_CORE_POLITIES
            timed_frontier_check = (
                not isinstance(year, int)
                or (core_polities & {"xihan", "xin", "donghan"} and year >= -60)
                or (core_polities & {"caowei"} and 220 <= year <= 265)
            )
            if western_area > 1.0 and core_polities and timed_frontier_check and role not in FRONTIER_ALLOWED_ROLES:
                errors.append(
                    f"{frame_id}/{feature_id}: {sorted(core_polities)} includes Western Regions frontier area as {role!r}"
                )
            if context == "china" and ("西域都护" in name or source_name == "Protectorate of the Western Regions") and role not in FRONTIER_ALLOWED_ROLES:
                errors.append(f"{frame_id}/{feature_id}: Western Regions protectorate is not marked as frontier/protectorate")
        return errors


def compact_change_set(before: dict[str, Any | None], after: dict[str, Any | None]) -> set[str]:
    return {
        polity_id for polity_id in set(before) | set(after)
        if not geometry_equal(before.get(polity_id), after.get(polity_id))
    }


def local_gain_area(prior: Any | None, subsequent: Any | None) -> float:
    if subsequent is None:
        return 0.0
    if prior is None:
        return float(subsequent.area)
    return float(subsequent.difference(prior).area)


def local_loss_area(prior: Any | None, subsequent: Any | None) -> float:
    if prior is None:
        return 0.0
    if subsequent is None:
        return float(prior.area)
    return float(prior.difference(subsequent).area)


def continuity_drift_area(prior: Any | None, subsequent: Any | None) -> float:
    if prior is None or subsequent is None:
        return 0.0
    return float(prior.symmetric_difference(subsequent).area)


def normalized_continuity_geometry(polity_id: str, geometry: Any | None) -> Any | None:
    if geometry is None:
        return None
    if polity_id in FRONTIER_CORE_POLITIES:
        return geometry.difference(WESTERN_REGIONS_CORE_AOI)
    return geometry


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assets",
        type=Path,
        default=ASSETS,
        help="asset directory containing events_full.json, polities_full.json and historical_territories_researched/",
    )
    parser.add_argument("--event-id", action="append", default=[], help="restrict audit to selected event id; may be repeated")
    parser.add_argument("--timeline-period-id", action="append", default=[], help="restrict audit to selected timelinePeriodId; may be repeated")
    parser.add_argument("--contract-only", action="store_true", help="validate event state contracts without loading or comparing map geometries")
    parser.add_argument("--strict", action="store_true", help="fail on every incomplete state contract or detected issue")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", type=Path, help="write the JSON report to this file")
    args = parser.parse_args()

    assets = args.assets
    selected_event_ids = set(args.event_id or [])
    selected_timeline_periods = set(args.timeline_period_id or [])

    events = load(assets / "events_full.json")
    event_by_id = {event.get("id"): event for event in events if isinstance(event.get("id"), str)}
    polities = {row.get("id") for row in load(assets / "polities_full.json") if isinstance(row.get("id"), str)}
    maps = None if args.contract_only else MapData(assets, load(assets / "territory_polity_bindings.json"))

    missing_assertions: list[str] = []
    schema_errors: list[str] = []
    before_evidence_errors: list[str] = []
    no_change_errors: list[str] = []
    state_errors: list[str] = []
    concurrent_errors: list[str] = []
    frontier_errors: list[str] = []
    view_assertion_errors: list[str] = []
    review_candidates: dict[str, list[str]] = {}
    checked = 0

    for event in events:
        if selected_event_ids and event.get("id") not in selected_event_ids:
            continue
        if selected_timeline_periods and event.get("timelinePeriodId") not in selected_timeline_periods:
            continue
        change = event.get("territoryChange") or {}
        if change.get("mode") != "requires-before-after":
            continue
        checked += 1
        event_id = str(event["id"])
        views = event.get("mapViews") or {}
        before_view, after_view = views.get("before"), views.get("after")
        if not isinstance(before_view, dict) or not isinstance(after_view, dict):
            schema_errors.append(f"{event_id}: requires before and after views")
            continue
        before_frame, after_frame = before_view.get("frameId"), after_view.get("frameId")
        if not isinstance(before_frame, str) or not isinstance(after_frame, str):
            schema_errors.append(f"{event_id}: before/after view needs frameId")
            continue

        # A prior-year before map is allowed only as an explicitly evidenced
        # statement that the relevant political state persisted until this event.
        before_year = before_view.get("snapshotYear", before_view.get("year"))
        event_year = event.get("year")
        if isinstance(before_year, int) and isinstance(event_year, int) and before_year < event_year:
            reuse = before_view.get("reuseEvidence")
            if not isinstance(reuse, dict) or reuse.get("status") != "verified-unchanged" or not isinstance(reuse.get("basisZh"), str) or not reuse["basisZh"].strip():
                before_evidence_errors.append(f"{event_id}: before view is {before_year}, earlier than event year {event_year}, without verified-unchanged reuseEvidence")

        assertions = change.get("stateAssertions")
        if not isinstance(assertions, list) or not assertions:
            missing_assertions.append(event_id)
            continue
        declared: dict[str, dict[str, Any]] = {}
        for row in assertions:
            if not isinstance(row, dict):
                schema_errors.append(f"{event_id}: state assertion must be an object")
                continue
            polity_id, change_kind = row.get("polityId"), row.get("change")
            if not isinstance(polity_id, str) or polity_id not in polities:
                schema_errors.append(f"{event_id}: state assertion has unknown polity {polity_id!r}")
                continue
            if polity_id in declared:
                schema_errors.append(f"{event_id}: duplicate state assertion for {polity_id}")
                continue
            if change_kind not in VALID_CHANGES:
                schema_errors.append(f"{event_id}/{polity_id}: unsupported change {change_kind!r}")
                continue
            if not isinstance(row.get("basisZh"), str) or not row["basisZh"].strip():
                schema_errors.append(f"{event_id}/{polity_id}: state assertion needs historical basisZh")
            successors = row.get("successorPolityIds", [])
            if not isinstance(successors, list) or any(not isinstance(item, str) or item not in polities for item in successors):
                schema_errors.append(f"{event_id}/{polity_id}: successorPolityIds must contain known polity IDs")
                successors = []
            minimum = row.get("minSuccessorCoverage", 0.0)
            if not isinstance(minimum, (int, float)) or not 0 <= minimum <= 1:
                schema_errors.append(f"{event_id}/{polity_id}: minSuccessorCoverage must be 0..1")
                minimum = 0.0
            declared[polity_id] = {"change": change_kind, "successors": successors, "minimum": float(minimum)}

        if declared and all(row["change"] == "continues" for row in declared.values()):
            schema_errors.append(f"{event_id}: requires-before-after contract needs at least one non-continues state assertion")

        view_polity_ids: set[str] = set()
        for view_name, view in views.items():
            if not isinstance(view, dict):
                continue
            for key in ("focusPolityIds", "representedPolityIds"):
                values = view.get(key)
                if values is None:
                    continue
                if not isinstance(values, list) or any(not isinstance(item, str) or item not in polities for item in values):
                    schema_errors.append(f"{event_id}/{view_name}.{key}: must contain known polity IDs")
                    continue
                seen: set[str] = set()
                for polity_id in values:
                    if polity_id in seen:
                        view_assertion_errors.append(f"{event_id}/{view_name}.{key}: duplicate polity {polity_id}")
                    seen.add(polity_id)
                    view_polity_ids.add(polity_id)
        unasserted_view_polities = sorted(polity_id for polity_id in view_polity_ids if polity_id not in declared)
        if unasserted_view_polities:
            view_assertion_errors.append(f"{event_id}: view polities lack state assertions: {unasserted_view_polities}")

        targets = {row.get("polityId") for row in event.get("polityRelations") or [] if row.get("relationType") == "target"}
        unasserted_targets = sorted(target for target in targets if isinstance(target, str) and target not in declared)
        if unasserted_targets:
            schema_errors.append(f"{event_id}: target polities lack state assertions: {unasserted_targets}")

        allowed = change.get("allowedConcurrentChanges")
        if not isinstance(allowed, list) or any(not isinstance(item, str) or item not in polities for item in allowed):
            schema_errors.append(f"{event_id}: allowedConcurrentChanges must be an explicit list of known polity IDs")
            allowed_ids: set[str] = set()
        else:
            allowed_ids = set(allowed)
        companion_ids = change.get("sameYearCompanionEventIds", [])
        if not isinstance(companion_ids, list) or any(not isinstance(item, str) for item in companion_ids):
            schema_errors.append(f"{event_id}: sameYearCompanionEventIds must be an array")
        else:
            for companion_id in companion_ids:
                companion = event_by_id.get(companion_id)
                if companion is None or companion.get("year") != event.get("year"):
                    schema_errors.append(f"{event_id}: invalid same-year companion {companion_id!r}")

        if args.contract_only:
            continue

        before_state: dict[str, Any | None] = {}
        after_state: dict[str, Any | None] = {}
        candidate_changes: set[str] = set()
        successor_ids = {
            successor_id
            for row in declared.values()
            for successor_id in row["successors"]
            if isinstance(successor_id, str)
        }
        represented_ids = set(view_polity_ids)
        if maps is not None:
            audit_ids = sorted(represented_ids | set(declared) | successor_ids | allowed_ids)
            before_state = maps.state(before_frame, audit_ids)
            after_state = maps.state(after_frame, audit_ids)
            candidate_changes = compact_change_set(before_state, after_state)
            for frame_id in (before_frame, after_frame):
                frontier_errors.extend(maps.frontier_core_errors(frame_id))
        review_candidates[event_id] = sorted(candidate_changes)
        if maps is not None and not candidate_changes:
            no_change_errors.append(f"{event_id}: requires-before-after but audited before/after map state has no declared geometry change")

        for polity_id, row in declared.items():
            prior, subsequent = before_state.get(polity_id), after_state.get(polity_id)
            kind = row["change"]
            if kind == "ceases":
                if prior is None:
                    state_errors.append(f"{event_id}/{polity_id}: declared ceases but has no before-map geometry")
                if subsequent is not None:
                    state_errors.append(f"{event_id}/{polity_id}: declared ceases but remains in after map")
                if row["successors"]:
                    successors = [after_state.get(successor) for successor in row["successors"]]
                    successor_union = unary_union([item for item in successors if item is not None]) if any(item is not None for item in successors) else GeometryCollection()
                    actual = coverage(successor_union, prior)
                    if actual + EPSILON < row["minimum"]:
                        state_errors.append(f"{event_id}/{polity_id}: successor coverage {actual:.3f} is below declared minimum {row['minimum']:.3f}")
            elif kind == "gains-area":
                if subsequent is None or local_gain_area(prior, subsequent) <= EPSILON:
                    state_errors.append(f"{event_id}/{polity_id}: declared gains-area but after-map has no local gained geometry")
            elif kind == "loses-area":
                if prior is None or local_loss_area(prior, subsequent) <= EPSILON:
                    state_errors.append(f"{event_id}/{polity_id}: declared loses-area but before-map has no local lost geometry")
            elif kind in {"renamed", "continues"}:
                if prior is None or subsequent is None:
                    state_errors.append(f"{event_id}/{polity_id}: declared {kind} but is absent from one map state")
                elif kind == "continues" and polity_id not in allowed_ids:
                    comparable_prior = normalized_continuity_geometry(polity_id, prior)
                    comparable_subsequent = normalized_continuity_geometry(polity_id, subsequent)
                    drift = continuity_drift_area(comparable_prior, comparable_subsequent)
                    threshold = max(0.05, comparable_prior.area * 0.01 if comparable_prior is not None else 0.0)
                    if drift > threshold:
                        state_errors.append(f"{event_id}/{polity_id}: declared continues but map geometry drifts by {drift:.3f} without allowedConcurrentChanges")

        unexplained = candidate_changes - set(declared) - successor_ids - allowed_ids
        if unexplained:
            concurrent_errors.append(f"{event_id}: map changes without state assertion or allowedConcurrentChanges: {sorted(unexplained)}")

    report = {
        "territorialEventCount": checked,
        "missingStateAssertions": missing_assertions,
        "schemaErrors": schema_errors,
        "beforeStateEvidenceErrors": before_evidence_errors,
        "noDeclaredGeometryChangeErrors": no_change_errors,
        "stateErrors": state_errors,
        "unexplainedConcurrentChanges": concurrent_errors,
        "viewStateAssertionErrors": view_assertion_errors,
        "frontierCoreErrors": sorted(set(frontier_errors)),
        "derivedChangedPolitiesForReview": review_candidates,
        "noteZh": "derivedChangedPolitiesForReview 只根据当前前后图的规范绑定推导，不能替代史实审校；只有 stateAssertions 写入事件、并有可核查史实依据后才可通过。",
    }
    if args.out:
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"territorial events: {checked}")
        print(f"missing state assertions: {len(missing_assertions)}")
        print(f"state schema errors: {len(schema_errors)}")
        print(f"before-state evidence errors: {len(before_evidence_errors)}")
        print(f"no declared geometry change errors: {len(no_change_errors)}")
        print(f"state geometry errors: {len(state_errors)}")
        print(f"unexplained concurrent map changes: {len(concurrent_errors)}")
        print(f"view/state assertion errors: {len(view_assertion_errors)}")
        print(f"frontier/core role errors: {len(set(frontier_errors))}")
        for item in no_change_errors + state_errors + concurrent_errors + view_assertion_errors + sorted(set(frontier_errors)):
            print(f"- {item}")
    failed = any((missing_assertions, schema_errors, before_evidence_errors, no_change_errors, state_errors, concurrent_errors, view_assertion_errors, frontier_errors))
    return 1 if args.strict and failed else 0


if __name__ == "__main__":
    sys.exit(main())
