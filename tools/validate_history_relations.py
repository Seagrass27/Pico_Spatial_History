#!/usr/bin/env python3
"""Validate the event relationship layer and its canonical map bindings.

Run from the project root:
    python3 tools/validate_history_relations.py

``rulerships_full.json`` is the single ruler-term table: emperors, sovereigns,
and other political leaders share the same time-bounded structure.  An event
that declares ``polityRelations`` is considered fully linked when its
participants, their explicit ruler terms, political relationships, and map
focuses all resolve consistently.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
RELATION_TYPES = {"primary", "opponent", "ally", "subject", "target", "context"}
AUTHORITY_TYPES = {"emperor", "sovereign", "leader"}


def load_array(name: str) -> list[dict[str, Any]]:
    value = json.loads((ASSETS / name).read_text(encoding="utf-8"))
    if not isinstance(value, list):
        raise ValueError(f"{name} must contain a JSON array")
    return value


def load_object(name: str) -> dict[str, Any]:
    value = json.loads((ASSETS / name).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{name} must contain a JSON object")
    return value


def ids(records: Iterable[dict[str, Any]]) -> set[str]:
    return {record["id"] for record in records if isinstance(record.get("id"), str)}


def duplicate_ids(records: Iterable[dict[str, Any]], label: str, errors: list[str]) -> None:
    seen: set[str] = set()
    for record in records:
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id:
            errors.append(f"{label}: missing non-empty id")
        elif record_id in seen:
            errors.append(f"{label}: duplicate id {record_id}")
        else:
            seen.add(record_id)


def require_known(
    source: str,
    field: str,
    value: object,
    known: set[str],
    errors: list[str],
) -> None:
    if not isinstance(value, str) or not value:
        errors.append(f"{source}: {field} is required")
    elif value not in known:
        errors.append(f"{source}: {field}={value!r} does not resolve")


def periods_overlap(start_a: int, end_a: int, start_b: int, end_b: int) -> bool:
    return start_a <= end_b and start_b <= end_a


def integer_period(
    source: str,
    start: object,
    end: object,
    errors: list[str],
) -> tuple[int, int] | None:
    if not isinstance(start, int) or not isinstance(end, int):
        errors.append(f"{source}: startYear and endYear must be integers")
        return None
    if end < start:
        errors.append(f"{source}: endYear must not be earlier than startYear")
        return None
    return start, end


def main() -> int:
    events = load_array("events_full.json")
    figures = load_array("figures_full.json")
    polities = load_array("polities_full.json")
    ruler_terms = load_array("rulerships_full.json")
    timeline_periods = load_array("timeline.json")
    frame_index = load_object("historical_territories_researched_index.json")
    binding_index = load_object("territory_polity_bindings.json")

    errors: list[str] = []
    for records, label in (
        (events, "events_full.json"),
        (figures, "figures_full.json"),
        (polities, "polities_full.json"),
        (ruler_terms, "rulerships_full.json"),
    ):
        duplicate_ids(records, label, errors)

    figure_ids = ids(figures)
    polity_ids = ids(polities)
    ruler_ids = ids(ruler_terms)
    timeline_period_ids = ids(timeline_periods)
    rulers_by_id = {ruler["id"]: ruler for ruler in ruler_terms if ruler.get("id") in ruler_ids}
    frames_by_id = {
        frame["id"]
        for frame in frame_index.get("frames", [])
        if isinstance(frame, dict) and isinstance(frame.get("id"), str)
    }
    frame_records_by_id = {
        frame["id"]: frame
        for frame in frame_index.get("frames", [])
        if isinstance(frame, dict) and isinstance(frame.get("id"), str)
    }

    binding_pairs: set[tuple[str, str]] = set()
    seen_bindings: set[tuple[str, str, str]] = set()
    feature_ids_by_frame: dict[str, set[str]] = {}
    bindings = binding_index.get("bindings", [])
    if not isinstance(bindings, list):
        errors.append("territory_polity_bindings.json: bindings must be an array")
        bindings = []
    for index, binding in enumerate(bindings):
        source = f"territory binding #{index}"
        if not isinstance(binding, dict):
            errors.append(f"{source}: must be an object")
            continue
        frame_id = binding.get("frameId")
        feature_id = binding.get("featureId")
        polity_id = binding.get("polityId")
        require_known(source, "frameId", frame_id, frames_by_id, errors)
        require_known(source, "polityId", polity_id, polity_ids, errors)
        if not isinstance(feature_id, str) or not feature_id:
            errors.append(f"{source}: featureId is required")
            continue
        key = (str(frame_id), feature_id, str(polity_id))
        if key in seen_bindings:
            errors.append(f"{source}: duplicate frameId/featureId/polityId binding")
        seen_bindings.add(key)
        if not isinstance(frame_id, str) or frame_id not in frames_by_id:
            continue
        if frame_id not in feature_ids_by_frame:
            frame_path = frame_records_by_id[frame_id].get("path", "")
            geo_path = ASSETS / "historical_territories_researched" / Path(str(frame_path)).name
            if not geo_path.exists():
                errors.append(f"{source}: source GeoJSON is missing at {geo_path}")
                feature_ids_by_frame[frame_id] = set()
            else:
                geojson = json.loads(geo_path.read_text(encoding="utf-8"))
                feature_ids_by_frame[frame_id] = {
                    feature.get("properties", {}).get("id")
                    for feature in geojson.get("features", [])
                    if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
                }
        if feature_id not in feature_ids_by_frame[frame_id]:
            errors.append(f"{source}: featureId={feature_id!r} is absent from frame {frame_id!r}")
        if isinstance(polity_id, str):
            binding_pairs.add((frame_id, polity_id))

    for ruler in ruler_terms:
        source = f"ruler term {ruler.get('id', '<missing>')}"
        require_known(source, "polityId", ruler.get("polityId"), polity_ids, errors)
        figure_id = ruler.get("figureId")
        if figure_id is not None:
            require_known(source, "figureId", figure_id, figure_ids, errors)
        if ruler.get("authorityType") not in AUTHORITY_TYPES:
            errors.append(f"{source}: authorityType must be one of {sorted(AUTHORITY_TYPES)}")
        if not isinstance(ruler.get("nameZh"), str) or not ruler["nameZh"]:
            errors.append(f"{source}: nameZh is required")
        if not isinstance(ruler.get("titleZh"), str) or not ruler["titleZh"]:
            errors.append(f"{source}: titleZh is required")
        integer_period(source, ruler.get("startYear"), ruler.get("endYear"), errors)

    explicit_relation_events = 0
    ruler_linked_participants = 0
    for event in events:
        source = f"event {event.get('id', '<missing>')}"
        event_year = event.get("year")
        event_end_year = event.get("endYear") or event_year
        if not isinstance(event_year, int) or not isinstance(event_end_year, int):
            errors.append(f"{source}: year and endYear must be integers")
            continue
        if event_end_year < event_year:
            errors.append(f"{source}: endYear must not be earlier than year")
        sequence_in_year = event.get("sequenceInYear", 0)
        if not isinstance(sequence_in_year, int) or sequence_in_year < 0:
            errors.append(f"{source}: sequenceInYear must be a non-negative integer")
        for polity_id in event.get("involvedPolityIds", []):
            require_known(source, "involvedPolityIds", polity_id, polity_ids, errors)
        for figure_id in event.get("relatedFigureIds", []):
            require_known(source, "relatedFigureIds", figure_id, figure_ids, errors)
        timeline_period_id = event.get("timelinePeriodId")
        if timeline_period_id:
            require_known(source, "timelinePeriodId", timeline_period_id, timeline_period_ids, errors)
        participants = event.get("participants", [])
        if not isinstance(participants, list):
            errors.append(f"{source}: participants must be an array")
            participants = []
        for participant_index, participant in enumerate(participants):
            participant_source = f"{source}: participant #{participant_index}"
            if not isinstance(participant, dict):
                errors.append(f"{participant_source} must be an object")
                continue
            figure_id = participant.get("figureId")
            if figure_id is not None:
                require_known(participant_source, "figureId", figure_id, figure_ids, errors)
            polity_id = participant.get("polityId")
            if polity_id is not None:
                require_known(participant_source, "polityId", polity_id, polity_ids, errors)
            if not isinstance(participant.get("role"), str) or not participant["role"]:
                errors.append(f"{participant_source}: role is required")
            ruler_id = participant.get("rulerTermId")
            if ruler_id is None:
                if figure_id is None:
                    errors.append(f"{participant_source}: requires figureId or rulerTermId")
                continue
            require_known(participant_source, "rulerTermId", ruler_id, ruler_ids, errors)
            ruler = rulers_by_id.get(ruler_id)
            if not ruler:
                continue
            ruler_linked_participants += 1
            if figure_id is not None and ruler.get("figureId") != figure_id:
                errors.append(f"{participant_source}: rulerTermId must belong to the same figureId")
            period = integer_period(
                f"ruler term {ruler_id}", ruler.get("startYear"), ruler.get("endYear"), errors
            )
            if period and not periods_overlap(event_year, event_end_year, *period):
                errors.append(f"{participant_source}: rulerTermId must overlap the event time span")

        relations = event.get("polityRelations", [])
        if relations:
            explicit_relation_events += 1
            require_known(source, "primaryPolityId", event.get("primaryPolityId"), polity_ids, errors)
            if not participants:
                errors.append(f"{source}: explicit polity relations require at least one participant")
            if not isinstance(relations, list):
                errors.append(f"{source}: polityRelations must be an array")
                relations = []
            relation_ids = [relation.get("polityId") for relation in relations if isinstance(relation, dict)]
            if len(relation_ids) != len(set(relation_ids)):
                errors.append(f"{source}: duplicate polityRelations.polityId")
            primary_relation_ids: list[str] = []
            for relation_index, relation in enumerate(relations):
                relation_source = f"{source}: polity relation #{relation_index}"
                if not isinstance(relation, dict):
                    errors.append(f"{relation_source} must be an object")
                    continue
                relation_id = relation.get("polityId")
                require_known(relation_source, "polityId", relation_id, polity_ids, errors)
                relation_type = relation.get("relationType")
                if relation_type not in RELATION_TYPES:
                    errors.append(f"{relation_source}: relationType must be one of {sorted(RELATION_TYPES)}")
                elif relation_type == "primary" and isinstance(relation_id, str):
                    primary_relation_ids.append(relation_id)
                if not isinstance(relation.get("role"), str) or not relation["role"]:
                    errors.append(f"{relation_source}: role is required")
                if relation_id not in event.get("involvedPolityIds", []):
                    errors.append(f"{relation_source}: polityId must also appear in involvedPolityIds")
            primary = event.get("primaryPolityId")
            if primary not in relation_ids:
                errors.append(f"{source}: primaryPolityId is absent from polityRelations")
            if primary_relation_ids != [primary]:
                errors.append(f"{source}: exactly primaryPolityId must use relationType=primary")
            linked_rulers = [p for p in participants if isinstance(p, dict) and p.get("rulerTermId")]
            if not linked_rulers:
                errors.append(f"{source}: explicit polity relations require a participant rulerTermId")
            for participant in linked_rulers:
                ruler = rulers_by_id.get(participant.get("rulerTermId"))
                if ruler and ruler.get("polityId") not in relation_ids:
                    errors.append(f"{source}: participant ruler term must belong to a polityRelation")
                if not participant.get("figureId"):
                    errors.append(f"{source}: fully linked ruler participants require figureId")

            default_view = event.get("mapViews", {}).get("default", {})
            if not isinstance(default_view, dict) or not default_view.get("frameId"):
                errors.append(f"{source}: explicit polity relations require a default map view with frameId")
            default_focus = default_view.get("focusPolityIds", []) if isinstance(default_view, dict) else []
            if not default_focus:
                errors.append(f"{source}: explicit polity relations require default.focusPolityIds")
            # Completed batches declare every polity they intentionally render
            # in the event map.  The strict all-core-relation requirement is
            # enforced by audit_event_polity_map_coverage.py --strict, so
            # unfinished historical batches can remain honestly auditable.
            if isinstance(default_view, dict) and "representedPolityIds" in default_view:
                represented = default_view.get("representedPolityIds")
                if not isinstance(represented, list):
                    errors.append(f"{source}: default.representedPolityIds must be an array")
                else:
                    if not set(default_focus).issubset(set(represented)):
                        errors.append(f"{source}: default.focusPolityIds must be included in default.representedPolityIds")

        map_views = event.get("mapViews", {})
        if not isinstance(map_views, dict):
            errors.append(f"{source}: mapViews must be an object")
            continue
        for view_key, view in map_views.items():
            if view is None:
                continue
            if not isinstance(view, dict):
                errors.append(f"{source}: mapViews.{view_key} must be an object")
                continue
            frame_id = view.get("frameId")
            require_known(source, f"mapViews.{view_key}.frameId", frame_id, frames_by_id, errors)
            focus_polity_ids = view.get("focusPolityIds", [])
            if not isinstance(focus_polity_ids, list):
                errors.append(f"{source}: mapViews.{view_key}.focusPolityIds must be an array")
                continue
            for polity_id in focus_polity_ids:
                require_known(source, f"mapViews.{view_key}.focusPolityIds", polity_id, polity_ids, errors)
                if isinstance(frame_id, str) and isinstance(polity_id, str) and (frame_id, polity_id) not in binding_pairs:
                    errors.append(
                        f"{source}: mapViews.{view_key} has no canonical map binding for polityId={polity_id!r}"
                    )
            if "representedPolityIds" in view:
                represented_polity_ids = view.get("representedPolityIds")
                if not isinstance(represented_polity_ids, list):
                    errors.append(f"{source}: mapViews.{view_key}.representedPolityIds must be an array")
                    continue
                if len(represented_polity_ids) != len(set(represented_polity_ids)):
                    errors.append(f"{source}: mapViews.{view_key}.representedPolityIds must not contain duplicates")
                for polity_id in represented_polity_ids:
                    require_known(source, f"mapViews.{view_key}.representedPolityIds", polity_id, polity_ids, errors)
                    if isinstance(frame_id, str) and isinstance(polity_id, str) and (frame_id, polity_id) not in binding_pairs:
                        errors.append(
                            f"{source}: mapViews.{view_key} has no canonical map binding for represented polityId={polity_id!r}"
                        )

    if errors:
        print("History relation validation failed:")
        print("\n".join(f"- {error}" for error in errors))
        return 1

    print(
        "History relation validation passed: "
        f"{len(events)} events, {len(polities)} polities, {len(ruler_terms)} ruler terms, "
        f"{explicit_relation_events} fully linked events, {ruler_linked_participants} ruler-linked participants, "
        f"{len(bindings)} territory bindings, {len(frames_by_id)} territory frames."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
