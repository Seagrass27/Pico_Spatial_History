#!/usr/bin/env python3
"""Connect reviewed Song transition frames to events, maps, and polity bindings.

This is deliberately a narrow data migration.  It replaces legacy one-map
overlays only for verified sovereignty/control transitions, keeps stable
institutional events on full snapshots, and removes duplicate Jingkang/Yashan
records in favour of the correctly dated main-axis entries.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"

ALIASES = {
    "houzhou": {"后周", "Later Zhou"},
    "beisong": {"北宋", "Northern Song", "Southern Song"},
    "nantang": {"南唐", "Southern Tang"},
    "beihan": {"北汉", "Northern Han"},
    "liao": {"辽", "Liao Dynasty"},
    "xixia": {"西夏", "Western Xia"},
    "jindyn": {"金", "Great Jin", "Jin (early core)", "金（建国初期核心区）"},
    "songjiang_rebels": {"宋江起义军", "Song Jiang rebel force (Liangshan)", "宋江起义军（梁山泊）"},
    "fangla_rebels": {"方腊起义军", "Fang La rebel force (Muzhou–Hangzhou)", "方腊起义军（睦州—杭州）"},
    "nansong": {"南宋", "Southern Song"},
    "miao_liu_rebels": {"苗刘兵变势力", "Miao-Liu mutineers (Hangzhou)", "苗刘兵变势力（杭州行在）"},
    "yuan": {"元", "Yuan Dynasty"},
}


def load(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    # There must be one main-axis record for each event.  The retained 1127
    # Jingkang and Yuan-axis Yashan events already have reviewed two-map
    # contracts; these older copies otherwise make the identical transition
    # appear twice and confuse dynasty separators.
    duplicate_ids = {"event_beisong_021", "event_nansong_016"}
    events = [event for event in load("events_full.json") if event.get("id") not in duplicate_ids]
    by_id = {event["id"]: event for event in events}
    figures = load("figures_full.json")
    presence = load("territorial_presence_periods.json")
    for figure in figures:
        figure["relatedEventIds"] = [
            event_id for event_id in figure.get("relatedEventIds", []) if event_id not in duplicate_ids
        ]

    polities = {row["id"]: row for row in load("polities_full.json")}
    frames = {row["id"]: row for row in load("historical_territories_researched_index.json")["frames"]}
    bindings_doc = load("territory_polity_bindings.json")
    compact = load("territories_gpt_compact.json")
    collections: dict[str, dict] = {}
    bound = {
        (row.get("frameId"), row.get("featureId"), row.get("polityId"))
        for row in bindings_doc.setdefault("bindings", [])
    }

    def geo(frame_id: str) -> dict:
        if frame_id not in collections:
            collections[frame_id] = json.loads(
                (FRAME_DIR / Path(frames[frame_id]["path"]).name).read_text(encoding="utf-8")
            )
        return collections[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        aliases = ALIASES[polity_id] | {polities[polity_id]["nameZh"]}
        matches = [
            feature for feature in geo(frame_id)["features"]
            if {str(feature["properties"].get(key) or "") for key in
                ("nameZh", "nameEn", "sourceName", "polityDisplayNameZh")} & aliases
        ]
        if not matches:
            raise ValueError(f"{frame_id}/{polity_id}: no matching geometry")
        for feature in matches:
            props = feature["properties"]
            props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
            row = (frame_id, props["id"], polity_id)
            if row not in bound:
                bindings_doc["bindings"].append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
                bound.add(row)

    def view(event: dict, phase: str, frame_id: str, sequence: int, polity_ids: list[str]) -> dict:
        for polity_id in polity_ids:
            bind(frame_id, polity_id)
        year = frames[frame_id]["snapshotYear"]
        label = f"{event['nameZh']}（{year}）" if phase == "map" else f"{event['nameZh']}{'之前' if phase == 'before' else '之后'}"
        return {
            "id": f"{event['id']}-{phase}",
            "label": label,
            "year": year,
            "snapshotYear": year,
            "snapshotSequenceInYear": sequence,
            "frameId": frame_id,
            "focusPolityIds": polity_ids,
            "representedPolityIds": polity_ids,
        }

    def transition(event_id: str, before_spec: tuple, after_spec: tuple, basis: str, *, sequence: int = 0) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        before = view(event, "before", *before_spec)
        after = view(event, "after", *after_spec)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    def stable_snapshot(event_id: str, frame_id: str, sequence: int, polity_ids: list[str], basis: str) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        default = view(event, "map", frame_id, sequence, polity_ids)
        event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis}
        event["mapViews"] = {"default": default}

    transition(
        "event_beisong_001",
        ("researched-507-960-houzhou-before-song", 0, ["houzhou", "beihan", "nantang", "liao"]),
        ("researched-508-960-beisong-after-founding", 10, ["beisong", "beihan", "nantang", "liao"]),
        "960年陈桥兵变、周恭帝禅位后，后周终结、北宋建立；两图按同年完整政局分别呈现前后状态。",
    )

    south_tang = by_id["event_beisong_003"]
    south_tang["year"] = 975
    south_tang["dateLabelZh"] = "974—975年"
    south_tang["shortDesc"] = "北宋在974—975年攻灭南唐，统一进程大步推进。"
    south_tang["detail"] = "开宝七年至八年（974—975年），宋军大举伐南唐，先后突破长江防线并围攻金陵。975年南唐后主李煜出降，江南地区纳入宋廷直接统治。南唐灭亡后，北宋控制长江中下游富庶区域，财政与漕运基础显著增强，为进一步完成统一创造条件。"
    transition(
        "event_beisong_003",
        ("researched-196-974", 0, ["beisong", "nantang", "beihan", "liao"]),
        ("researched-509-975-beisong-after-nantang", 10, ["beisong", "beihan", "liao"]),
        "北宋伐南唐始于974年，李煜于975年降宋；后图以975年完整来源多边形合并呈现南唐范围归入北宋。",
    )
    transition(
        "event_beisong_004",
        ("researched-510-979-beisong-before-beihan", 0, ["beisong", "beihan", "liao"]),
        ("researched-511-979-beisong-after-beihan", 10, ["beisong", "liao"]),
        "979年宋军攻陷太原、北汉覆亡；前后图分别保留和移除北汉，并将其同年范围并入北宋。",
    )
    transition(
        "event_beisong_020",
        ("researched-512-1119-before-songjiang", 0, ["beisong", "liao", "xixia", "jindyn"]),
        ("researched-513-1119-songjiang-after", 10, ["beisong", "liao", "xixia", "jindyn", "songjiang_rebels"]),
        "1119年宋江等在梁山泊及山东一带起事；后图在完整并行政权格局中以史料锚定、明确披露的非精确活动控制区呈现起义军。",
    )
    transition(
        "event_beisong_019",
        ("researched-513-1119-songjiang-after", 10, ["beisong", "liao", "xixia", "jindyn", "songjiang_rebels"]),
        ("researched-514-1120-fangla-after", 10, ["beisong", "liao", "xixia", "jindyn", "songjiang_rebels", "fangla_rebels"]),
        "1120年方腊在两浙起事；后图保留宋江起义的延续活动区，并另以披露的非精确主要控制区呈现方腊势力，不把民变误画为稳定国界。",
    )

    # Jingkang is retained once at 1127.  Its long event runs through 1126–27,
    # so sequence 0 precedes the same-year southern succession at sequence 10.
    by_id["event_jindyn_004"]["sequenceInYear"] = 0
    south_song_founding = by_id["event_nansong_001"]
    # Northern Song's demise is the subject of the retained Jingkang event;
    # it is historical background to Zhao Gou's southern succession, not a
    # polity that still participates in this post-Jingkang snapshot.
    south_song_founding["polityRelations"] = [
        relation for relation in south_song_founding.get("polityRelations", [])
        if relation.get("polityId") != "beisong"
    ]
    south_song_founding["involvedPolityIds"] = [
        polity_id for polity_id in south_song_founding.get("involvedPolityIds", [])
        if polity_id != "beisong"
    ]
    south_song_founding["participants"] = [
        participant for participant in south_song_founding.get("participants", [])
        if participant.get("polityId") != "beisong"
    ]
    south_song_founding["relatedFigureIds"] = [
        figure_id for figure_id in south_song_founding.get("relatedFigureIds", [])
        if figure_id != "figure_emperor_beisong_009"
    ]
    stable_snapshot(
        "event_nansong_001",
        "researched-518-1127-nansong-after-foundation",
        10,
        ["nansong", "jindyn", "xixia"],
        "1127年赵构即位后，南宋接续北宋而尚未发生新的稳定疆域交接；地图为同年正式接续后的完整政局快照。北宋覆亡的前后地图由保留的靖康事件单独承担。",
    )
    for period in presence.get("periods", []):
        if period.get("id") == "nansong-1127-1279":
            period["startSequenceInYear"] = 10
    transition(
        "event_nansong_002",
        ("researched-515-1129-nansong-before-miaoliu", 0, ["nansong", "jindyn", "xixia"]),
        ("researched-516-1129-miaoliu-after", 10, ["nansong", "jindyn", "xixia", "miao_liu_rebels"]),
        "1129年苗傅、刘正彦兵变仅在杭州行在及近旁形成短期军政控制；后图保留南宋整体法统范围，并以披露的非精确控制区呈现兵变。",
    )

    # The retained Yuan-axis Yashan event is the unique main-axis record for
    # 1279.  Upgrade its before map from a 1278 lookup to the reviewed 1279
    # pre-battle whole map so the two views refer to the same event year.
    yashan = by_id["event_yuan_009"]
    before = view(yashan, "before", "researched-517-1279-nansong-before-yashan", 0, ["yuan", "nansong"])
    after = view(yashan, "after", "researched-437-1279-yuan-after-yashan", 10, ["yuan"])
    yashan["mapViews"] = {"default": after, "before": before, "after": after}

    catalogue = compact.setdefault("featureCatalog", {})
    for frame_id, collection in collections.items():
        path = FRAME_DIR / Path(frames[frame_id]["path"]).name
        path.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for feature in collection["features"]:
            catalogue_id = feature["properties"].get("catalogId")
            if catalogue_id in catalogue:
                catalogue[catalogue_id] = feature

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("territorial_presence_periods.json", presence)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(
        json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print(json.dumps({"events": len(events), "removedDuplicateEvents": sorted(duplicate_ids), "bindings": len(bindings_doc["bindings"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
