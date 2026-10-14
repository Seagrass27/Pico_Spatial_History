#!/usr/bin/env python3
"""Build a documented historical-transition map for one event year.

The regular event-year generator is deliberately limited to source rows whose
validity includes the requested year.  A few important political handovers do
not have a same-year China polygon in the source.  This tool makes those
exceptions explicit rather than silently reusing a neighbouring map:

* every added or reclassified polity retains its source record and validity;
* each exception declares its historical basis and geometry basis;
* a reviewed transition may replace a generic transition feature by its stable
  feature id, rather than leaving a stale base geometry beneath it;
* world features are rebuilt for the target year, never copied from a map;
* output is passed through the same no-positive-overlap topology policy;
* a transition frame never replaces an existing exact-frame lookup for the
  same year.  Events opt in by naming its ``frameId`` explicitly.

Specifications are JSON objects in a list.  See ``transition_frame_specs.json``
for the narrowly scoped Chu-Han and Eastern Han examples.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
from typing import Any

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

import map_fact_builder as builder
from generate_event_year_frame import add_to_compact_catalogue, adjacent_frames


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
INDEX_PATH = ASSETS / "historical_territories_researched_index.json"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"
SOURCE_PATH = Path("/private/tmp/cliopatria-source/cliopatria_polities_only.geojson")
ZH_CACHE_PRIVATE_PATH = Path("/private/tmp/cliopatria_zh_titles.json")
ZH_CACHE_REPO_PATH = ROOT / "tools" / "cliopatria_zh_titles.json"
ZH_CACHE_PATH = ZH_CACHE_PRIVATE_PATH if ZH_CACHE_PRIVATE_PATH.exists() else ZH_CACHE_REPO_PATH

# These short-lived Qin-Han transition polities occur in the generic global
# source feed rather than in ``china_features``.  In the app they belong to
# the China historical-map layer, as do Nanyue and Minyue.  A transition
# specification must opt in to this reclassification; it is intentionally not
# a global, implicit source-data rewrite.
EARLY_QIN_HAN_CHINA_SOURCE_NAMES = frozenset({
    "Chang-shan", "Dai", "Hán", "Henan", "Jiaodong", "Jibei", "Jiujiang",
    "Liaodong", "Linjiang", "Minyue", "Nanyue", "Sai", "Western Chu",
    "Yin", "Yong", "Zhai",
})


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                   separators=(",", ":") if compact else None) + "\n",
        encoding="utf-8",
    )


def source_rows() -> tuple[list[dict[str, Any]], dict[str, list[tuple[int, dict[str, Any]]]], dict[str, str]]:
    if not SOURCE_PATH.exists():
        raise FileNotFoundError(f"Cliopatria source unavailable: {SOURCE_PATH}")
    source = read_json(SOURCE_PATH)["features"]
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    for row_index, record in enumerate(source):
        rows_by_name[record["properties"]["Name"]].append((row_index, record))
    zh_cache = read_json(ZH_CACHE_PATH) if ZH_CACHE_PATH.exists() else {}
    return source, rows_by_name, zh_cache


def exact_row(rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]], *, name: str, year: int) -> tuple[int, dict[str, Any]]:
    rows = [row for row in rows_by_name.get(name, []) if row[1]["properties"]["FromYear"] <= year <= row[1]["properties"]["ToYear"]]
    if not rows:
        raise ValueError(f"No source row for {name!r} whose validity contains {year}")
    return rows[0]


def make_source_feature(
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
    target_year: int,
    spec: dict[str, Any],
) -> dict[str, Any]:
    name = spec["sourceName"]
    source_year = int(spec.get("sourceYear", target_year))
    row_index, record = exact_row(rows_by_name, name=name, year=source_year)
    props = record["properties"]
    source_is_exact = props["FromYear"] <= target_year <= props["ToYear"]
    temporal_status = spec.get(
        "temporalStatus",
        "exact-source-range" if source_is_exact else "historical-transition-generalization",
    )
    geometry_basis = spec.get(
        "geometryBasis",
        "source-polygon" if source_is_exact else f"source-adjacent-row-{props['FromYear']}-{props['ToYear']}",
    )
    override = {
        "id": spec["featureId"],
        "nameZh": spec["nameZh"],
        "nameEn": spec["nameEn"],
        "polityRole": spec.get("polityRole", "sovereign"),
        "temporalStatus": temporal_status,
        "historicalBasis": spec["historicalBasis"],
        "geometryBasis": geometry_basis,
        "labelBasis": "curated",
        "displayPriority": int(spec.get("displayPriority", 1100)),
    }
    feature = builder.feature_from_record(
        record, row_index, target_year, zh_cache,
        context=spec.get("historicalContext", "china"), override=override,
    )
    if feature is None:
        raise ValueError(f"Source geometry for {name!r} is unusable")
    return feature


def make_evidence_guided_inference(target_year: int, spec: dict[str, Any]) -> dict[str, Any]:
    """Build a disclosed regional-control geometry when no source polygon exists.

    This is deliberately narrower than an ordinary transition feature.  It is
    permitted only under the user-approved inference policy: the geometry must
    state its evidence, method, confidence, and non-boundary presentation in
    the map itself.  CHGIS geometry/attributes are never consumed here.
    """
    required_strings = (
        "featureId",
        "nameZh",
        "nameEn",
        "historicalBasis",
        "inferenceMethodZh",
        "geographicalAnchorZh",
        "representationLabelZh",
    )
    for key in required_strings:
        if not isinstance(spec.get(key), str) or not spec[key].strip():
            raise ValueError(f"addEvidenceGuidedFeatures.{key} is required")
    if "推断" not in spec["representationLabelZh"] or "非精确国界" not in spec["representationLabelZh"]:
        raise ValueError("evidence-guided representationLabelZh must disclose inference and non-boundary status")
    evidence = spec.get("evidenceRefs")
    if not isinstance(evidence, list) or not evidence or any(not isinstance(item, str) or not item.strip() for item in evidence):
        raise ValueError("addEvidenceGuidedFeatures.evidenceRefs must be a non-empty string array")
    source_components = spec.get("sourceComponents")
    if not isinstance(source_components, list) or not source_components:
        raise ValueError("addEvidenceGuidedFeatures.sourceComponents must document the Cliopatria/map inputs")
    confidence = spec.get("inferenceConfidence")
    if confidence not in {"low", "medium"}:
        raise ValueError("addEvidenceGuidedFeatures.inferenceConfidence must be 'low' or 'medium'")
    geometry = spec.get("geometry")
    if not isinstance(geometry, dict):
        raise ValueError("addEvidenceGuidedFeatures.geometry must be a GeoJSON geometry object")
    cleaned = builder.clean_geometry(geometry)
    if cleaned is None:
        raise ValueError(f"evidence-guided feature {spec['featureId']!r} has no valid polygonal geometry")
    return {
        "type": "Feature",
        "properties": {
            "id": spec["featureId"],
            "nameZh": spec["nameZh"],
            "nameEn": spec["nameEn"],
            "polityDisplayNameZh": spec.get("polityDisplayNameZh", spec["nameZh"]),
            "representationLabelZh": spec["representationLabelZh"],
            "historicalContext": spec.get("historicalContext", "china"),
            "polityRole": spec.get("polityRole", "regional-control"),
            "source": "Cliopatria + evidence-guided historical inference",
            "sourceRecordId": None,
            "sourceName": None,
            "sourceWikipedia": None,
            "sourceSeshatId": None,
            "sourceMemberOf": None,
            "sourceValidFrom": target_year,
            "sourceValidTo": target_year,
            "sourceComponents": source_components,
            "eventYear": target_year,
            "temporalStatus": "historical-evidence-guided-inference",
            "historicalBasis": spec["historicalBasis"],
            "inferenceEvidence": evidence,
            "inferenceMethodZh": spec["inferenceMethodZh"],
            "inferenceConfidence": confidence,
            "geographicalAnchorZh": spec["geographicalAnchorZh"],
            "labelBasis": "historical-evidence-guided-inference",
            "geometryBasis": "evidence-guided-regional-control-boundary-inference",
            "sourceAreaKm2": None,
            "displayPriority": int(spec.get("displayPriority", 1250)),
        },
        "geometry": builder.rounded_geometry(cleaned),
    }


def apply_reclassifications(
    features: list[dict[str, Any]],
    changes: list[dict[str, Any]],
    target_year: int,
    *,
    reclassify_early_qin_han_polities: bool = False,
) -> list[dict[str, Any]]:
    by_source_name = {change["sourceName"]: change for change in changes}
    output: list[dict[str, Any]] = []
    for feature in features:
        updated = deepcopy(feature)
        props = updated["properties"]
        change = by_source_name.get(props.get("sourceName"))
        if reclassify_early_qin_han_polities and props.get("sourceName") in EARLY_QIN_HAN_CHINA_SOURCE_NAMES:
            props["historicalContext"] = "china"
            # Keep these regional polities below the explicit primary actors
            # (Western Chu / Han kingdom) but above generic world labels.
            props["displayPriority"] = max(int(props.get("displayPriority", 0)), 900)
        if change:
            props["historicalContext"] = change.get("historicalContext", "china")
            for key in ("id", "nameZh", "nameEn", "polityRole", "historicalBasis", "geometryBasis", "temporalStatus", "labelBasis", "displayPriority"):
                if key in change:
                    props[key] = change[key]
        # Source validity stays in sourceValidFrom/sourceValidTo.  The feature
        # itself belongs to the target event frame, not a transition baseYear.
        props["eventYear"] = target_year
        output.append(updated)
    return output


def remove_source_features(features: list[dict[str, Any]], names: set[str]) -> list[dict[str, Any]]:
    return [feature for feature in features if feature["properties"].get("sourceName") not in names]


def remove_feature_ids(features: list[dict[str, Any]], feature_ids: set[str]) -> list[dict[str, Any]]:
    """Remove explicitly named generic transition features.

    Source-name removal is insufficient for the small number of legacy
    transition geometries that intentionally have no source record.  A
    reviewed replacement must name the exact feature id it supersedes, so a
    whole-map transition never renders a stale base polygon below a newly
    researched successor geometry.
    """
    if not feature_ids:
        return features
    present = {str(feature.get("properties", {}).get("id")) for feature in features}
    missing = feature_ids - present
    if missing:
        raise ValueError(f"removeFeatureIds has no matching features: {sorted(missing)!r}")
    return [feature for feature in features if feature["properties"].get("id") not in feature_ids]


def merge_source_features(
    features: list[dict[str, Any]],
    specs: list[dict[str, Any]],
    target_year: int,
) -> list[dict[str, Any]]:
    """Replace source-state components with a documented successor geometry.

    A source time series can lag a conquest even when the political event date
    is secure.  The only permitted correction here is a union of the relevant
    *same-year source polygons*: for example, after a conquest the incumbent
    Qin polygon and the conquered Zhao polygon become one Qin feature.  This
    deliberately does not draw a new envelope or capital-centred patch.
    """
    output = list(features)
    for spec in specs:
        source_names = spec.get("sourceNames")
        if (
            not isinstance(source_names, list)
            or not source_names
            or any(not isinstance(name, str) or not name for name in source_names)
        ):
            raise ValueError("mergeSourceFeatures.sourceNames must be a non-empty string array")
        if not isinstance(spec.get("featureId"), str) or not spec["featureId"]:
            raise ValueError("mergeSourceFeatures.featureId is required")
        if not isinstance(spec.get("nameZh"), str) or not isinstance(spec.get("nameEn"), str):
            raise ValueError("mergeSourceFeatures requires nameZh and nameEn")
        if not isinstance(spec.get("historicalBasis"), str) or not spec["historicalBasis"].strip():
            raise ValueError("mergeSourceFeatures.historicalBasis is required")

        requested = set(source_names)
        components = [
            feature for feature in output
            if feature["properties"].get("sourceName") in requested
        ]
        found = {feature["properties"].get("sourceName") for feature in components}
        missing = requested - found
        if missing:
            raise ValueError(
                f"mergeSourceFeatures {spec['featureId']!r} has no same-year source geometry for {sorted(missing)!r}"
            )

        merged_geometry = unary_union([shape(feature["geometry"]) for feature in components])
        cleaned = builder.clean_geometry(mapping(merged_geometry))
        if cleaned is None:
            raise ValueError(f"mergeSourceFeatures {spec['featureId']!r} produced no polygonal geometry")
        component_sources = [
            {
                "featureId": feature["properties"].get("id"),
                "sourceRecordId": feature["properties"].get("sourceRecordId"),
                "sourceName": feature["properties"].get("sourceName"),
                "sourceValidFrom": feature["properties"].get("sourceValidFrom"),
                "sourceValidTo": feature["properties"].get("sourceValidTo"),
            }
            for feature in components
        ]
        # Remove every predecessor component before adding the unified polity;
        # otherwise the mapper would be showing overlapping coexisting states.
        output = [
            feature for feature in output
            if feature["properties"].get("sourceName") not in requested
        ]
        output.append(
            {
                "type": "Feature",
                "properties": {
                    "id": spec["featureId"],
                    "nameZh": spec["nameZh"],
                    "nameEn": spec["nameEn"],
                    "historicalContext": spec.get("historicalContext", "china"),
                    "polityRole": spec.get("polityRole", "sovereign"),
                    "source": "Cliopatria v0.1.3 composite",
                    "sourceRecordId": None,
                    "sourceName": "+".join(source_names),
                    "sourceWikipedia": None,
                    "sourceSeshatId": None,
                    "sourceMemberOf": None,
                    "sourceValidFrom": min(component["sourceValidFrom"] for component in component_sources),
                    "sourceValidTo": max(component["sourceValidTo"] for component in component_sources),
                    "sourceComponents": component_sources,
                    "eventYear": target_year,
                    "temporalStatus": "historical-transition-composite",
                    "historicalBasis": spec["historicalBasis"],
                    "labelBasis": "curated",
                    "geometryBasis": "same-year-source-polygons-unioned",
                    "sourceAreaKm2": None,
                    "displayPriority": int(spec.get("displayPriority", 1200)),
                },
                "geometry": builder.rounded_geometry(cleaned),
            }
        )
    return output


def dedupe_features(features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Reject conflicting ids while collapsing an identical source duplicate.

    Cliopatria occasionally exposes the very same record through both the
    China-context selector and the world selector.  A transition
    reclassification gives those two inputs the same reviewed id, which used
    to make a perfectly valid whole map fail before topology evaluation.  It
    is safe to retain one only when the full GeoJSON feature is byte-for-byte
    equivalent after normalization; a same-id but different geometry or
    provenance remains an error.
    """
    seen: dict[str, str] = {}
    output: list[dict[str, Any]] = []
    for feature in features:
        feature_id = feature["properties"]["id"]
        signature = json.dumps(feature, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        if feature_id in seen:
            if seen[feature_id] == signature:
                continue
            raise ValueError(f"Transition specification creates duplicate feature id {feature_id!r}")
        seen[feature_id] = signature
        output.append(feature)
    return output


def find_spec(specs: list[dict[str, Any]], frame_id: str) -> dict[str, Any]:
    matches = [spec for spec in specs if spec.get("frameId") == frame_id]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one spec for {frame_id!r}, found {len(matches)}")
    return matches[0]


def build(spec: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    target_year = int(spec["year"])
    base_year = int(spec.get("baseYear", target_year))
    source, rows_by_name, zh_cache = source_rows()
    raw = builder.china_features(base_year, source, rows_by_name, zh_cache) + builder.world_features(target_year, source, zh_cache)
    raw = apply_reclassifications(
        raw,
        spec.get("reclassify", []),
        target_year,
        reclassify_early_qin_han_polities=bool(spec.get("reclassifyEarlyQinHanPolities", False)),
    )
    raw = remove_feature_ids(raw, set(spec.get("removeFeatureIds", [])))
    raw = remove_source_features(raw, set(spec.get("removeSourceNames", [])))
    raw = merge_source_features(raw, spec.get("mergeSourceFeatures", []), target_year)
    raw.extend(make_source_feature(rows_by_name, zh_cache, target_year, item) for item in spec.get("addSourceFeatures", []))
    raw.extend(make_evidence_guided_inference(target_year, item) for item in spec.get("addEvidenceGuidedFeatures", []))
    raw = dedupe_features(raw)
    features, topology = builder.enforce_non_overlap(raw)
    validation = builder.validate_frame(features)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"transition frame {spec['frameId']} fails topology validation: {validation}")
    for feature in features:
        feature["properties"].pop("displayPriority", None)
        feature["properties"]["catalogId"] = builder.canonical_key(feature)
    return features, topology, validation


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--specs", default="tools/transition_frame_specs.json")
    parser.add_argument("--frame-id", required=True)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    specs = read_json(Path(args.specs))
    if not isinstance(specs, list):
        raise ValueError("transition specification file must contain an array")
    spec = find_spec(specs, args.frame_id)
    frame_id = spec["frameId"]
    if not frame_id.startswith("researched-"):
        raise ValueError("frameId must use the researched-* namespace")
    index = read_json(INDEX_PATH)
    existing_frame_ids = {frame.get("id") for frame in index.get("frames", [])}
    if frame_id in existing_frame_ids:
        raise ValueError(f"frame already exists: {frame_id}")
    features, topology, validation = build(spec)
    target_year = int(spec["year"])
    sequence_in_year = int(spec.get("snapshotSequenceInYear", 0))
    if sequence_in_year < 0:
        raise ValueError("snapshotSequenceInYear must be non-negative")
    continuity = adjacent_frames(index, target_year)
    feature_path = FRAME_DIR / f"{frame_id}.geojson"
    collection = {
        "type": "FeatureCollection",
        "schemaVersion": 4,
        "coordinateReferenceSystem": "WGS84 (EPSG:4326)",
        "frameId": frame_id,
        "eventYears": [target_year],
        "metadata": {
            "snapshotYear": target_year,
            "snapshotSequenceInYear": sequence_in_year,
            "generationMode": "historical-transition-event-frame",
            "generationReasonZh": spec["reasonZh"],
            "historicalBasis": spec["historicalBasis"],
            "transitionDisclosureZh": "本帧含明确标示的政权更替期概略几何；每个非同年来源要素均保留 sourceValidFrom/sourceValidTo、temporalStatus 与 geometryBasis。世界政权仍按事件年独立筛选，不复用相邻地图。",
            "continuity": {
                **continuity,
                "policyZh": "中国政权更替要素按本帧史实规格重建；世界层按事件年重新筛选，并执行无正面积重叠渲染。",
            },
        },
        "features": features,
    }
    frame_record = {
        "id": frame_id,
        "path": str(feature_path),
        "eventYears": [target_year],
        "snapshotYear": target_year,
        "snapshotSequenceInYear": sequence_in_year,
        "featureCount": len(features),
        "generationMode": "historical-transition-event-frame",
        "generationReasonZh": spec["reasonZh"],
        "historicalBasis": spec["historicalBasis"],
        "continuity": continuity,
    }
    result = {
        "frameId": frame_id,
        "year": target_year,
        "snapshotSequenceInYear": sequence_in_year,
        "featureCount": len(features),
        "contextCounts": {context: sum(1 for item in features if item["properties"]["historicalContext"] == context) for context in ("china", "world")},
        "topology": topology,
        "validation": validation,
        "continuity": continuity,
        "replacesGenericEventYearLookup": str(target_year) not in index.get("eventYearToFrame", {}),
        "dryRun": args.dry_run,
    }
    if args.dry_run:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if feature_path.exists():
        raise FileExistsError(f"refusing to overwrite existing frame: {feature_path}")

    write_json(feature_path, collection)
    index["frames"].append(frame_record)
    index["frames"].sort(key=lambda frame: frame.get("snapshotYear", 0))
    # A target year may already have an exact source frame.  Keep the generic
    # fallback bound to it; named event views select this transition frame.
    if str(target_year) not in index["eventYearToFrame"]:
        index["eventYearToFrame"][str(target_year)] = frame_id
    index["frameCount"] = len(index["frames"])
    index["eventYearCount"] = len(index["eventYearToFrame"])
    index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 4)
    write_json(INDEX_PATH, index)

    compact = read_json(COMPACT_PATH)
    add_to_compact_catalogue(compact, year=target_year, frame_id=frame_id, features=features)
    # Preserve the exact generic fallback when one exists.
    if str(target_year) in index["eventYearToFrame"] and index["eventYearToFrame"][str(target_year)] != frame_id:
        compact["eventYearToFrame"][str(target_year)] = index["eventYearToFrame"][str(target_year)]
    write_json(COMPACT_PATH, compact, compact=True)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
