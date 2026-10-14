#!/usr/bin/env python3
"""Replace legacy NBS succession overlays with ordered whole-map views.

This migration is intentionally narrow.  It consumes only the reviewed
full-map transition frames built from ``transition_frame_specs.json`` and
updates their event contracts/bindings.  It also removes two duplicate
timeline entries for the same 420 and 581 political transfers, keeping the
entry on the successor dynasty's main time axis.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"

ALIASES = {
    "dongjin": {"东晋", "Eastern Jin", "Western Jin"},
    "liusong": {"刘宋", "Liu Song Dynasty"},
    "beiwei": {"北魏", "Northern Wei"},
    "tuyuhun": {"吐谷浑", "Tuyuhun"},
    "nanqi": {"南齐", "Southern Qi"},
    "nanliang": {"南梁", "梁", "Liang Dynasty"},
    "dongwei": {"东魏", "Eastern Wei"},
    "xiwei": {"西魏", "Western Wei"},
    "beiqi": {"北齐", "Northern Qi"},
    "beizhou": {"北周", "Northern Zhou"},
    "nanchen": {"南陈", "陈", "Chen Dynasty"},
    "sui": {"隋", "Sui Dynasty"},
}


def load(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def main() -> int:
    events = load("events_full.json")
    polities = {row["id"]: row for row in load("polities_full.json")}
    frame_index = load("historical_territories_researched_index.json")
    frames = {row["id"]: row for row in frame_index["frames"]}
    bindings_doc = load("territory_polity_bindings.json")
    compact = load("territories_gpt_compact.json")
    presence = load("territorial_presence_periods.json")

    # The same transfers had been represented both by the outgoing and the
    # successor period.  Keep one event whose main-axis ownership is clear.
    removed_ids = {"event_dongjin_018", "event_beizhou_006"}
    events = [event for event in events if event.get("id") not in removed_ids]
    by_id = {event["id"]: event for event in events}
    figures = load("figures_full.json")
    for figure in figures:
        figure["relatedEventIds"] = [event_id for event_id in figure.get("relatedEventIds", []) if event_id not in removed_ids]

    # Move the main-axis period transition hooks to the retained successor
    # records; this is not a change in historical duration.
    for row in presence.get("periods", []):
        if row.get("transitionEventId") == "event_dongjin_018":
            row["transitionEventId"] = "event_liusong_001"
        if row.get("transitionEventId") == "event_beizhou_006":
            row["transitionEventId"] = "event_sui_001"

    collections: dict[str, dict] = {}
    catalog = compact.setdefault("featureCatalog", {})
    existing = {(row.get("frameId"), row.get("polityId")) for row in bindings_doc.setdefault("bindings", [])}

    def geo(frame_id: str) -> dict:
        if frame_id not in collections:
            frame = frames[frame_id]
            path = FRAME_DIR / Path(frame["path"]).name
            collections[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return collections[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in existing:
            return
        aliases = ALIASES[polity_id] | {polities[polity_id]["nameZh"]}
        matches = [
            feature for feature in geo(frame_id)["features"]
            if {str(feature["properties"].get(key) or "") for key in ("nameZh", "nameEn", "sourceName", "polityDisplayNameZh")} & aliases
        ]
        if len(matches) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[x['properties']['id'] for x in matches]}")
        props = matches[0]["properties"]
        props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
        bindings_doc["bindings"].append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        existing.add((frame_id, polity_id))

    def view(event: dict, phase: str, frame_id: str, sequence: int, polity_ids: list[str]) -> dict:
        for polity_id in polity_ids:
            bind(frame_id, polity_id)
        year = frames[frame_id]["snapshotYear"]
        return {
            "id": f"{event['id']}-{phase}",
            "label": f"{event['nameZh']}{'之前' if phase == 'before' else '之后'}",
            "year": year,
            "snapshotYear": year,
            "snapshotSequenceInYear": sequence,
            "frameId": frame_id,
            "focusPolityIds": polity_ids,
            "representedPolityIds": polity_ids,
        }

    def transition(event_id: str, before_spec: tuple, after_spec: tuple, basis: str, *, sequence: int | None = None) -> None:
        event = by_id[event_id]
        if sequence is not None:
            event["sequenceInYear"] = sequence
        before = view(event, "before", *before_spec)
        after = view(event, "after", *after_spec)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    transition(
        "event_liusong_001",
        ("researched-487-420-dongjin-before-liusong", 0, ["dongjin", "beiwei", "tuyuhun"]),
        ("researched-441-420-liusong-after", 10, ["liusong", "beiwei", "tuyuhun"]),
        "420年刘裕受晋恭帝禅让，东晋终结、刘宋建立；前后图均为事件年全图，后图不保留东晋朝廷补丁。",
        sequence=0,
    )
    transition(
        "event_nanqi_001",
        ("researched-488-479-liusong-before-nanqi", 0, ["liusong", "beiwei", "tuyuhun"]),
        ("researched-489-479-nanqi-after-founding", 10, ["nanqi", "beiwei", "tuyuhun"]),
        "479年萧道成受禅，刘宋终结、南齐建立；前后图分别呈现两种同年政权状态。",
        sequence=0,
    )
    transition(
        "event_nanliang_001",
        ("researched-490-502-nanqi-before-liang", 0, ["nanqi", "beiwei", "tuyuhun"]),
        ("researched-491-502-nanliang-after-founding", 10, ["nanliang", "beiwei", "tuyuhun"]),
        "502年萧衍受禅，南齐终结、梁建立；后图将南方完整继承范围标示为梁，不使用建康局部覆盖层。",
        sequence=0,
    )
    transition(
        "event_beiqi_001",
        ("researched-492-550-dongwei-before-beiqi", 0, ["dongwei", "xiwei", "nanliang", "tuyuhun"]),
        ("researched-493-550-beiqi-after-founding", 10, ["beiqi", "xiwei", "nanliang", "tuyuhun"]),
        "550年高洋受禅，东魏终结、北齐建立；后图为北齐、西魏、梁等并立的完整地图。",
        sequence=0,
    )
    transition(
        "event_beizhou_001",
        ("researched-494-557-xiwei-liang-before-successions", 0, ["xiwei", "nanliang", "beiqi", "tuyuhun"]),
        ("researched-498-557-beizhou-liang-between-successions", 5, ["beizhou", "nanliang", "beiqi", "tuyuhun"]),
        "557年北周先取代西魏；此后图仍保留尚未受禅终结的梁，陈的建立另由同年后序事件呈现。",
        sequence=0,
    )
    transition(
        "event_nanchen_001",
        ("researched-498-557-beizhou-liang-between-successions", 5, ["beizhou", "nanliang", "beiqi", "tuyuhun"]),
        ("researched-495-557-beizhou-nanchen-after-successions", 10, ["beizhou", "nanchen", "beiqi", "tuyuhun"]),
        "557年陈霸先受禅，梁终结、陈建立；前图已呈现先成立的北周，后图才转为陈。",
        sequence=10,
    )
    transition(
        "event_sui_001",
        ("researched-414-580-sui-founding-before", 0, ["beizhou", "nanchen", "tuyuhun"]),
        ("researched-496-581-sui-after-founding", 10, ["sui", "nanchen", "tuyuhun"]),
        "581年杨坚受禅，北周终结、隋建立；后图为同年重建的隋—陈并立完整地图。",
        sequence=0,
    )
    transition(
        "event_nanchen_005",
        ("researched-143-588", 0, ["sui", "nanchen", "tuyuhun"]),
        ("researched-497-589-sui-after-chen", 10, ["sui", "tuyuhun"]),
        "589年陈后主降隋，陈朝终结；后图以同年隋、陈来源多边形合并为隋，保留吐谷浑及世界层。",
        sequence=10,
    )

    for frame_id, collection in collections.items():
        path = FRAME_DIR / Path(frames[frame_id]["path"]).name
        path.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for feature in collection["features"]:
            catalog_id = feature["properties"].get("catalogId")
            if catalog_id in catalog:
                catalog[catalog_id] = feature

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"events": len(events), "removedDuplicateEvents": sorted(removed_ids), "bindings": len(bindings_doc["bindings"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
