#!/usr/bin/env python3
"""Validate the auditable political-state chain used by rebuilt map frames."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from shapely.geometry import Polygon, shape
from shapely.ops import unary_union


EPSILON = 1e-8

HETAO_AOI = Polygon([
    (105.0, 40.6), (106.2, 41.4), (109.2, 41.5), (112.0, 40.6),
    (112.4, 38.8), (111.2, 37.6), (108.8, 37.2), (106.0, 37.6),
    (104.6, 38.9), (105.0, 40.6),
])

HEXI_CORRIDOR_AOI = Polygon([
    (90.0, 42.5), (96.0, 43.2), (101.0, 42.0), (105.8, 40.0),
    (107.0, 37.5), (105.0, 35.0), (101.0, 34.4), (98.0, 36.0),
    (93.0, 37.0), (90.0, 39.0), (90.0, 42.5),
])

LINGNAN_AOI = Polygon([
    (106.8, 31.0), (111.0, 31.0), (116.5, 30.4), (116.5, 21.0),
    (113.0, 20.7), (109.0, 21.2), (107.2, 23.5), (106.8, 31.0),
])

WESTERN_REGIONS_AOI = Polygon([
    (72.0, 35.5), (96.0, 35.5), (96.0, 43.5), (72.0, 43.5), (72.0, 35.5),
])
WESTERN_REGIONS_CORE_AOI = Polygon([
    (72.0, 35.5), (94.2, 35.5), (94.2, 43.5), (72.0, 43.5), (72.0, 35.5),
])

JINGZHOU_TRANSFER_AOI = Polygon([
    (107.2, 25.2), (113.1, 25.2), (113.1, 31.2), (107.2, 31.2), (107.2, 25.2),
])

FRONTIER_CORE_POLITIES = {"xihan", "xin", "donghan", "caowei"}
FRONTIER_ALLOWED_ROLES = {"frontier-administrative-protectorate", "protectorate", "nominal-control"}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class MapState:
    def __init__(self, assets: Path) -> None:
        self.assets = assets
        self.frame_dir = assets / "historical_territories_researched"
        self.index = load(assets / "historical_territories_researched_index.json")
        self.chain = load(assets / "political_state_chain.json")
        self.bindings: dict[tuple[str, str], set[str]] = defaultdict(set)
        for row in load(assets / "territory_polity_bindings.json").get("bindings", []):
            if all(isinstance(row.get(key), str) for key in ("frameId", "featureId", "polityId")):
                self.bindings[(row["frameId"], row["polityId"])].add(row["featureId"])
        self.feature_cache: dict[str, dict[str, dict[str, Any]]] = {}

    def frame_record(self, frame_id: str) -> dict[str, Any]:
        for frame in self.index.get("frames", []):
            if frame.get("id") == frame_id:
                return frame
        raise KeyError(frame_id)

    def features(self, frame_id: str) -> dict[str, dict[str, Any]]:
        if frame_id not in self.feature_cache:
            document = load(self.frame_dir / f"{frame_id}.geojson")
            self.feature_cache[frame_id] = {
                str(feature.get("properties", {}).get("id")): feature
                for feature in document.get("features", [])
                if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
            }
        return self.feature_cache[frame_id]

    def geometry(self, frame_id: str, polity_id: str) -> Any | None:
        features = self.features(frame_id)
        geometries = [
            shape(features[feature_id]["geometry"])
            for feature_id in self.bindings.get((frame_id, polity_id), set())
            if feature_id in features
        ]
        return unary_union(geometries) if geometries else None

    def bound_feature_ids(self, frame_id: str, polity_id: str) -> set[str]:
        return self.bindings.get((frame_id, polity_id), set())

    def feature_role_errors(self, frame_id: str) -> list[str]:
        errors: list[str] = []
        features = self.features(frame_id)
        reverse: dict[str, set[str]] = defaultdict(set)
        for (candidate_frame_id, polity_id), feature_ids in self.bindings.items():
            if candidate_frame_id == frame_id:
                for feature_id in feature_ids:
                    reverse[feature_id].add(polity_id)
        for feature_id, feature in features.items():
            props = feature.get("properties", {})
            role = str(props.get("polityRole") or "")
            source_name = str(props.get("sourceName") or "")
            name = str(props.get("nameZh") or "")
            context = str(props.get("historicalContext") or "")
            year = props.get("eventYear")
            geometry = shape(feature["geometry"]) if feature.get("geometry") else None
            western_area = geometry.intersection(WESTERN_REGIONS_CORE_AOI).area if geometry is not None else 0.0
            bound_polities = reverse.get(feature_id, set())
            core_polities = bound_polities & FRONTIER_CORE_POLITIES
            timed_frontier_check = (
                not isinstance(year, int)
                or (core_polities & {"xihan", "xin", "donghan"} and year >= -60)
                or (core_polities & {"caowei"} and 220 <= year <= 265)
            )
            if western_area > 1.0 and core_polities and timed_frontier_check and role not in FRONTIER_ALLOWED_ROLES:
                errors.append(f"{frame_id}/{feature_id}: core polity {sorted(core_polities)} contains Western Regions frontier as {role!r}")
            if context == "china" and ("西域都护" in name or source_name == "Protectorate of the Western Regions") and role not in FRONTIER_ALLOWED_ROLES:
                errors.append(f"{frame_id}/{feature_id}: protectorate is not marked as frontier/protectorate")
        return errors


def assert_area(errors: list[str], state: MapState, frame_id: str, polity_id: str, mask: Any, minimum: float, label: str) -> float:
    geometry = state.geometry(frame_id, polity_id)
    area = geometry.intersection(mask).area if geometry is not None else 0.0
    if area + EPSILON < minimum:
        errors.append(f"{label}: {frame_id}/{polity_id} area {area:.3f} below {minimum:.3f}")
    return area


def assert_absent(errors: list[str], state: MapState, frame_id: str, polity_id: str, label: str) -> None:
    if state.geometry(frame_id, polity_id) is not None:
        errors.append(f"{label}: {frame_id}/{polity_id} should be absent")


def assert_coverage(errors: list[str], container: Any | None, subject: Any | None, minimum: float, label: str) -> None:
    if container is None or subject is None or subject.is_empty:
        errors.append(f"{label}: missing container or subject geometry")
        return
    actual = container.intersection(subject).area / max(subject.area, EPSILON)
    if actual + EPSILON < minimum:
        errors.append(f"{label}: coverage {actual:.3f} below {minimum:.3f}")


def geometries_equal(left: Any | None, right: Any | None) -> bool:
    if left is None or right is None:
        return left is right
    scale = max(left.area, right.area, 1.0)
    return left.symmetric_difference(right).area <= scale * 1e-8


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assets",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "app" / "src" / "main" / "assets",
        help="asset directory containing events_full.json and historical_territories_researched/",
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    errors: list[str] = []
    state = MapState(args.assets)

    index_frame_ids = {frame.get("id") for frame in state.index.get("frames", [])}
    chain_frame_ids = {frame.get("frameId") for frame in state.chain.get("frames", [])}
    if index_frame_ids != chain_frame_ids:
        errors.append("political_state_chain.json frame set differs from historical_territories_researched_index.json")

    required_rules = {
        "lingnan-after-214",
        "minyue-continuity--202--110",
        "hetao-after-127",
        "hexi-after-121",
        "xiongnu-post-mobei--119",
        "nanyue-fall-sequence--111--110",
        "minyue-fall-sequence--110",
        "western-regions-protectorate-frontier--60--17",
        "eastern-han-western-regions-suppressed-before-73",
        "eastern-han-western-regions-suppressed-after-107",
        "western-regions-protectorate-restored-92",
        "cao-wei-western-frontier-not-core-225",
        "guanzhong-yuwen-transition-534-535",
        "stable-continues-polity-through-event",
        "qin-zhao-successor-allocation--228",
        "chengjia-shu-continuity-25-36",
        "cheng-han-founding-304",
        "hanzhao-changan-transfer-316",
        "hanzhong-transfer-219",
        "wanyan-jurchen-inside-liao-1114",
        "jingkang-southern-song-successor-1127",
        "zhongdu-transfer-1215",
        "linan-fall-1276",
        "beijing-fall-dashun-1644",
        "yangzhou-nanming-loss-1645",
        "nanjing-treaty-hong-kong-1842",
        "jingzhou-fall-219",
        "xijin-after-wu-280",
    }
    present_rules = {rule.get("id") for rule in state.chain.get("stateRules", [])}
    missing = required_rules - present_rules
    if missing:
        errors.append(f"political_state_chain.json missing rules: {sorted(missing)}")

    minyue_required_frames = [
        "researched-018--154",
        "researched-019--138",
        "researched-020--136",
        "researched-021--134",
        "researched-533--133-mayi",
        "researched-022--127",
        "researched-023--121",
        "researched-024--119",
        "researched-528--111-before-nanyue",
        "researched-529--110-after-nanyue",
    ]
    for frame_id in minyue_required_frames:
        geometry = state.geometry(frame_id, "minyue")
        if geometry is None or geometry.area <= 1.0:
            errors.append(f"Minyue continuity: {frame_id}/minyue is missing or too small")
    assert_absent(errors, state, "researched-530--110-after-minyue", "minyue", "Minyue fall")

    lingnan_before = assert_area(errors, state, "researched-438--215-qin-xiongnu", "qin", LINGNAN_AOI, 0.0, "Lingnan before baseline")
    lingnan_after = assert_area(errors, state, "researched-007--214", "qin", LINGNAN_AOI, 15.0, "Lingnan after 214")
    if lingnan_after <= lingnan_before + 10.0:
        errors.append(f"Lingnan after 214: Qin increment too small ({lingnan_before:.3f} -> {lingnan_after:.3f})")

    hetao_before = assert_area(errors, state, "researched-019--138", "xihan", HETAO_AOI, 1.0, "Hetao before baseline")
    hetao_after = assert_area(errors, state, "researched-022--127", "xihan", HETAO_AOI, 8.0, "Hetao after 127")
    if hetao_after <= hetao_before + 5.0:
        errors.append(f"Hetao after 127: Han increment too small ({hetao_before:.3f} -> {hetao_after:.3f})")

    hexi_before = assert_area(errors, state, "researched-022--127", "xihan", HEXI_CORRIDOR_AOI, 0.0, "Hexi before baseline")
    if hexi_before > 1.0:
        errors.append(f"Hexi before 121: Han already has too much Hexi area ({hexi_before:.3f})")
    for frame_id in ["researched-023--121", "researched-024--119", "researched-528--111-before-nanyue", "researched-529--110-after-nanyue"]:
        assert_area(errors, state, frame_id, "xihan", HEXI_CORRIDOR_AOI, 10.0, "Hexi after 121")
    hexi_after = state.geometry("researched-023--121", "xihan")
    hexi_increment = hexi_after.difference(state.geometry("researched-022--127", "xihan")).intersection(HEXI_CORRIDOR_AOI) if hexi_after is not None and state.geometry("researched-022--127", "xihan") is not None else None
    if hexi_increment is None or hexi_increment.is_empty:
        errors.append("Hexi after 121: missing derived Hexi increment")
    elif state.geometry("researched-022--127", "xihan").distance(hexi_increment) > 1e-7:
        errors.append("Hexi after 121: derived Hexi increment is disconnected from prior Han state")

    for frame_id in ["researched-029--60", "researched-030--33", "researched-032-9", "researched-041-92"]:
        assert_area(errors, state, frame_id, "xiyu_duhufu", WESTERN_REGIONS_AOI, 1.0, "Western Regions protectorate presence")
    assert_absent(errors, state, "researched-033-17", "xiyu_duhufu", "Western Regions protectorate loss under Xin")
    for frame_id in ["researched-029--60", "researched-030--33", "researched-032-9", "researched-033-17", "researched-038-73", "researched-041-92", "researched-059-225"]:
        errors.extend(state.feature_role_errors(frame_id))
    for polity_id in FRONTIER_CORE_POLITIES:
        for frame_id in ["researched-029--60", "researched-030--33", "researched-032-9", "researched-033-17", "researched-038-73", "researched-041-92", "researched-059-225"]:
            geometry = state.geometry(frame_id, polity_id)
            if geometry is not None and geometry.intersection(WESTERN_REGIONS_CORE_AOI).area > 1.0:
                errors.append(f"Western Regions frontier: {frame_id}/{polity_id} still contains frontier area as core")

    assert_absent(errors, state, "researched-485-534-eastern-wei-after-split", "xiwei", "Western Wei before formal 535 founding")
    guanzhong_534 = state.geometry("researched-485-534-eastern-wei-after-split", "guanzhong_yuwen_regime")
    if guanzhong_534 is None or guanzhong_534.area <= 1.0:
        errors.append("Guanzhong Yuwen transition: 534 Guanzhong regime is missing or too small")
    assert_coverage(
        errors,
        state.geometry("researched-121-535", "xiwei"),
        guanzhong_534,
        0.75,
        "Guanzhong Yuwen transition into Western Wei",
    )

    before_xiongnu = state.geometry("researched-528--111-before-nanyue", "xiongnu")
    after_xiongnu = state.geometry("researched-529--110-after-nanyue", "xiongnu")
    if not geometries_equal(before_xiongnu, after_xiongnu):
        before_area = before_xiongnu.area if before_xiongnu is not None else 0.0
        after_area = after_xiongnu.area if after_xiongnu is not None else 0.0
        errors.append(f"Nanyue transition: Xiongnu geometry changed ({before_area:.3f} -> {after_area:.3f})")

    before_han = state.geometry("researched-528--111-before-nanyue", "xihan")
    before_nanyue = state.geometry("researched-528--111-before-nanyue", "nanyue")
    after_nanyue_han = state.geometry("researched-529--110-after-nanyue", "xihan")
    expected_after_nanyue = unary_union([item for item in (before_han, before_nanyue) if item is not None])
    if not geometries_equal(expected_after_nanyue, after_nanyue_han):
        expected_area = expected_after_nanyue.area if expected_after_nanyue is not None else 0.0
        actual_area = after_nanyue_han.area if after_nanyue_han is not None else 0.0
        errors.append(f"Nanyue transition: Han successor geometry is not previous Han + Nanyue ({expected_area:.3f} -> {actual_area:.3f})")

    before_minyue_han = state.geometry("researched-529--110-after-nanyue", "xihan")
    before_minyue = state.geometry("researched-529--110-after-nanyue", "minyue")
    after_minyue_han = state.geometry("researched-530--110-after-minyue", "xihan")
    expected_after_minyue = unary_union([item for item in (before_minyue_han, before_minyue) if item is not None])
    if not geometries_equal(expected_after_minyue, after_minyue_han):
        expected_area = expected_after_minyue.area if expected_after_minyue is not None else 0.0
        actual_area = after_minyue_han.area if after_minyue_han is not None else 0.0
        errors.append(f"Minyue transition: Han successor geometry is not previous Han + Minyue ({expected_area:.3f} -> {actual_area:.3f})")

    minyue_before_xiongnu = state.geometry("researched-529--110-after-nanyue", "xiongnu")
    minyue_after_xiongnu = state.geometry("researched-530--110-after-minyue", "xiongnu")
    if not geometries_equal(minyue_before_xiongnu, minyue_after_xiongnu):
        errors.append("Minyue transition: Xiongnu geometry changed")

    liubei_before = state.geometry("researched-547-219-before-jingzhou", "liubei_regime")
    liubei_after = state.geometry("researched-548-219-after-jingzhou", "liubei_regime")
    sunwu_before = state.geometry("researched-547-219-before-jingzhou", "sun_wu_regime")
    sunwu_after = state.geometry("researched-548-219-after-jingzhou", "sun_wu_regime")
    if liubei_before is None or liubei_after is None or liubei_after.area >= liubei_before.area:
        before_area = liubei_before.area if liubei_before is not None else 0.0
        after_area = liubei_after.area if liubei_after is not None else 0.0
        errors.append(f"Jingzhou 219: Liu Bei should lose area ({before_area:.3f} -> {after_area:.3f})")
    if sunwu_before is None or sunwu_after is None or sunwu_after.intersection(JINGZHOU_TRANSFER_AOI).area <= sunwu_before.intersection(JINGZHOU_TRANSFER_AOI).area + 1.0:
        errors.append("Jingzhou 219: Sun Wu did not gain the Jingzhou transfer area")
    for frame_id in ["researched-055-220", "researched-471-220-han-abdication-before", "researched-470-220-liubei-after-han"]:
        sunwu_220 = state.geometry(frame_id, "sun_wu_regime")
        if sunwu_220 is None or sunwu_220.intersection(JINGZHOU_TRANSFER_AOI).area < 2.0:
            errors.append(f"Jingzhou continuity 220: {frame_id}/sun_wu_regime does not retain western Jingzhou")

    assert_absent(errors, state, "researched-073-280", "dongwu", "Jin conquest of Wu")
    xijin_after_280 = state.geometry("researched-073-280", "xijin")
    dongwu_before_280 = state.geometry("researched-072-270", "dongwu")
    assert_coverage(errors, xijin_after_280, dongwu_before_280, 0.9, "Jin conquest of Wu successor coverage")

    summary = {
        "passed": not errors,
        "frameCount": len(index_frame_ids),
        "stateRuleCount": len(present_rules),
        "checkedInvariants": 27,
        "errors": errors,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    elif errors:
        print("Political state-chain validation failed:")
        print("\n".join(f"- {error}" for error in errors))
    else:
        print(
            "Political state-chain validation passed: "
            f"{summary['frameCount']} frames, {summary['stateRuleCount']} state rules, "
            f"{summary['checkedInvariants']} targeted invariants."
        )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
