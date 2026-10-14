#!/usr/bin/env python3
"""Repair source-backed cross-dynasty territorial-continuity declarations.

This is intentionally limited to existing exact or reviewed full-map geometry.
It does not turn a missing polity into a local overlay; the Liu Bei legacy maps
remain for the separate full-map migration because their old curated geometry
does not meet the current no-patch contract.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import map_fact_builder as map_builder

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def main() -> int:
    events = load("events_full.json")
    polities = {row["id"]: row for row in load("polities_full.json")}
    bindings_doc = load("territory_polity_bindings.json")
    index = load("historical_territories_researched_index.json")
    compact = load("territories_gpt_compact.json")
    by_event = {event["id"]: event for event in events}
    frames = {frame["id"]: frame for frame in index["frames"]}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    docs: dict[str, dict[str, Any]] = {}
    aliases = {
        "tuyuhun": {"Tuyuhun", "吐谷浑"},
        "former_qin": {"Former Qin", "前秦"},
        "dachanghe": {"Nanzhao", "Dachanghe", "大长和"},
        "liao": {"Liao Dynasty", "辽"},
        "houliang": {"Later Liang", "Later Liang Dynasty", "后梁"},
        "houtang": {"Later Tang", "后唐"},
        "hedong_jin_regime": {"Later Jin", "河东晋势力"},
    }

    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in docs:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            docs[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return docs[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        matches = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            names = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")}
            if names & aliases[polity_id]:
                matches.append(feature)
        if len(matches) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one source-backed feature, got {[item.get('properties', {}).get('id') for item in matches]}")
        props = matches[0]["properties"]
        props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    def represent(event_id: str, polity_id: str, frame_id: str | None = None, view_names: set[str] | None = None) -> None:
        event = by_event[event_id]
        views = event.get("mapViews", {})
        targets = [view for view in views.values() if isinstance(view, dict)]
        for name, view in views.items():
            if not isinstance(view, dict):
                continue
            if view_names and name not in view_names:
                continue
            if frame_id and view.get("frameId") != frame_id:
                continue
            actual_frame = view.get("frameId")
            if not isinstance(actual_frame, str):
                raise ValueError(f"{event_id}: missing frame")
            bind(actual_frame, polity_id)
            view["representedPolityIds"] = unique(list(view.get("representedPolityIds", [])) + [polity_id])

    # 907 has no source-exact label for the post-Tang Nanzhao successor even
    # though its same-year geometry is available.  The new full map uses that
    # geometry with a factual label correction; do this before binding so the
    # binding retains the stable successor feature id.
    hedong_frame = "researched-472-907-hedong-jin"
    if hedong_frame in frames:
        nanzhao = [
            feature for feature in geo(hedong_frame).get("features", [])
            if feature.get("properties", {}).get("sourceName") == "Nanzhao"
        ]
        if len(nanzhao) != 1:
            raise ValueError(f"{hedong_frame}: expected one Nanzhao source feature, got {len(nanzhao)}")
        props = nanzhao[0]["properties"]
        props.update({
            "id": "transition-dachanghe-907",
            "nameZh": "大长和",
            "nameEn": "Dachanghe",
            "polityRole": "sovereign",
            "temporalStatus": "historical-label-correction",
            "historicalBasis": "902年郑买嗣灭南诏、建立大长和；907年不应仍显示为南诏。",
            "geometryBasis": "same-year-source-polygon-relabelled-for-dachanghe",
            "labelBasis": "curated",
        })

    # 386 and the 617/618 Sui–Tang handover already have exact source
    # features; only their canonical bindings/representation declarations were
    # absent from the legacy events.
    for polity_id in ("tuyuhun", "former_qin"):
        represent("event_beiwei_001", polity_id)
    represent("event_sui_012", "tuyuhun")
    represent("event_sui_011", "tuyuhun")

    # Use the newly generated full political maps for every affected default
    # state in 907–926.  For territorial handovers, move the paired `after`
    # map in lockstep with the default map.
    dachanghe_frames = {
        "event_houliang_001": "researched-457-907-dachanghe",
        "event_houliang_002": "researched-472-907-hedong-jin",
        "event_houliang_003": "researched-462-912-dachanghe",
        "event_liao_001": "researched-463-916-dachanghe",
        "event_liao_002": "researched-464-920-dachanghe",
        "event_houliang_005": "researched-465-923-dachanghe",
        "event_houtang_002": "researched-466-925-dachanghe",
        "event_houtang_003": "researched-467-926-dachanghe",
        "event_houtang_004": "researched-467-926-dachanghe",
        "event_liao_003": "researched-467-926-dachanghe",
    }
    for event_id, frame_id in dachanghe_frames.items():
        event = by_event[event_id]
        snapshot_year = frames[frame_id]["snapshotYear"]
        for name, view in event.get("mapViews", {}).items():
            if not isinstance(view, dict):
                continue
            if name in {"default", "after"}:
                # A no-change event may share the same territorial geometry
                # with an earlier event in the year, but it must retain its
                # own ordered snapshot point.  By contrast, a territorial
                # handover's post-change view carries the reviewed after-map
                # sequence declared by that map state.
                sequence = (
                    int(event.get("sequenceInYear", 0))
                    if name == "default" and event.get("territoryChange", {}).get("mode") == "no-territorial-change"
                    else int(frames[frame_id].get("snapshotSequenceInYear", 0))
                )
                view.update({"frameId": frame_id, "year": snapshot_year, "snapshotYear": snapshot_year, "snapshotSequenceInYear": sequence})
        represent(event_id, "dachanghe", view_names={"default", "after"})

    # The same newly rebuilt whole maps contain source-exact Liao geometry;
    # make it explicit on every default/after state that falls inside Liao's
    # continuous presence period.
    for event_id in (
        "event_liao_001", "event_liao_002", "event_houliang_005",
        "event_houtang_002", "event_houtang_003", "event_houtang_004",
        "event_liao_003",
    ):
        represent(event_id, "liao", view_names={"default", "after"})

    for event_id in ("event_houliang_001", "event_houliang_002", "event_houliang_003"):
        represent(event_id, "houliang", view_names={"default", "after"})
    for event_id in (
        "event_houliang_005", "event_houtang_002", "event_houtang_003",
        "event_houtang_004",
    ):
        represent(event_id, "houtang", view_names={"default", "after"})

    represent("event_houliang_002", "hedong_jin_regime", view_names={"default", "after"})

    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, collection in docs.items():
        catalog_ids = []
        for feature in collection.get("features", []):
            props = feature.setdefault("properties", {})
            props["catalogId"] = map_builder.canonical_key(feature)
            catalogue[props["catalogId"]] = feature
            catalog_ids.append(props["catalogId"])
        if frame_id in compact_frames:
            compact_frames[frame_id]["catalogIds"] = catalog_ids
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"repairedEvents": 13, "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
