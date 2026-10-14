#!/usr/bin/env python3
"""Attach Qing's reviewed territorial and regional-control transitions to whole maps."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
ALIASES = {
    "qing": {"清", "Qing Dynasty", "Later Jin Dynasty"},
    "dashun": {"大顺", "Great Shun", "Li Zicheng"},
    "san_fan": {"三藩势力", "Three Feudatories", "Southern Ming"},
    "tungning": {"东宁政权", "Kingdom of Tungning", "东宁政权（台湾降附核心）"},
    "dzungar": {"准噶尔汗国", "Dzungar Khanate"},
    "tsardom_of_russia": {"俄罗斯沙皇国", "Tsardom of Russia"},
    "white_lotus_rebels": {"白莲教起义军", "White Lotus rebel forces"},
    "british_empire": {"大英帝国", "British Empire"},
    "taiping": {"太平天国", "Taiping Heavenly Kingdom"},
    "japanese_empire": {"日本帝国", "Empire of Japan"},
    "revolutionary_forces": {"辛亥革命军", "Xinhai revolutionary forces"},
    "republic_of_china": {"中华民国", "Republic of China"},
    "yaqub_beg_regime": {"阿古柏政权", "Yakub Beg regime"},
    "german_empire": {"德意志帝国", "German Empire"},
    "russian_empire": {"俄罗斯帝国", "Russian Empire"},
    "french_third_republic": {"法兰西第三共和国", "French Third Republic"},
}


def load(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    events = load("events_full.json")
    by_id = {event["id"]: event for event in events}
    polities = {row["id"]: row for row in load("polities_full.json")}
    frames = {row["id"]: row for row in load("historical_territories_researched_index.json")["frames"]}
    bindings_doc = load("territory_polity_bindings.json")
    compact = load("territories_gpt_compact.json")
    presence = load("territorial_presence_periods.json")
    collections: dict[str, dict] = {}
    bound = {
        (row.get("frameId"), row.get("featureId"), row.get("polityId"))
        for row in bindings_doc.setdefault("bindings", [])
    }

    def geo(frame_id: str) -> dict:
        if frame_id not in collections:
            collections[frame_id] = json.loads((FRAME_DIR / Path(frames[frame_id]["path"]).name).read_text(encoding="utf-8"))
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
            item = (frame_id, props["id"], polity_id)
            if item not in bound:
                bindings_doc["bindings"].append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
                bound.add(item)

    def view(event: dict, phase: str, frame_id: str, sequence: int, polity_ids: list[str]) -> dict:
        for polity_id in polity_ids:
            bind(frame_id, polity_id)
        year = frames[frame_id]["snapshotYear"]
        return {
            "id": f"{event['id']}-{phase}",
            "label": f"{event['nameZh']}（{year}）" if phase == "map" else f"{event['nameZh']}{'之前' if phase == 'before' else '之后'}",
            "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence,
            "frameId": frame_id, "focusPolityIds": polity_ids, "representedPolityIds": polity_ids,
        }

    def transition(event_id: str, before_spec: tuple, after_spec: tuple, basis: str, *, sequence: int = 0) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        before, after = view(event, "before", *before_spec), view(event, "after", *after_spec)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    def stable(event_id: str, frame_id: str, sequence: int, polity_ids: list[str], basis: str) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        default = view(event, "map", frame_id, sequence, polity_ids)
        event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis}
        event["mapViews"] = {"default": default}

    # The battle at Shanhai Pass belongs between Beijing's fall and Hongguang's
    # foundation.  Its rapidly moving campaign front has no defensible single
    # stable boundary beyond the two adjacent whole-map political handovers.
    stable(
        "event_qing_007", "researched-458-1644-post-beijing-fall", 20, ["qing", "dashun"],
        "1644年清军入关是北京失陷后的快速军事推进；明朝中央覆亡和弘光建立已分别以相邻前后整图表达稳定政局，不能在山海关战役节点虚构一条可精确验证的同年控制线。",
    )
    transition(
        "event_qing_011",
        ("researched-519-1673-before-sanfan", 0, ["qing"]),
        ("researched-291-1673", 10, ["qing", "san_fan", "tungning"]),
        "1673年三藩起兵，清朝内部出现持续的反叛控制区；前图为战前完整政局，后图保留三藩与东宁的并存状态。",
    )
    transition(
        "event_qing_012",
        ("researched-293-1683", 0, ["qing", "dzungar", "tungning"]),
        ("researched-520-1683-after-tungning", 10, ["qing", "dzungar"]),
        "1683年澎湖海战后郑克塽降清，东宁政权终结；后图为同年重建的清—准噶尔及世界政权全图，不保留东宁朝廷局部叠加层。",
    )
    transition(
        "event_qing_013",
        ("researched-294-1685", 0, ["qing", "dzungar", "tsardom_of_russia"]),
        ("researched-521-1689-nerchinsk-after", 10, ["qing", "dzungar", "tsardom_of_russia"]),
        "雅克萨战事始于1685年，1689年《尼布楚条约》定界；前后图分别是战时与条约年完整清俄政局，避免把1689年的外交结果提前画入1685年。",
    )
    dzungar = by_id["event_qing_020"]
    dzungar["dateLabelZh"] = "1755—1759年"
    dzungar["shortDesc"] = "清军自1755年入伊犁，至1759年平定天山南北主要抵抗，准噶尔汗国终结。"
    dzungar["detail"] = "1755年清军进军伊犁、达瓦齐被俘，准噶尔政局瓦解；其后仍有阿睦尔撒纳余波与天山南路大小和卓抵抗。1759年清军平定天山南北主要抵抗，准噶尔汗国及相关独立控制状态终结。前后地图分别呈现1755年并存格局和1759年清廷接续后的完整政局。"
    transition(
        "event_qing_020",
        ("researched-300-1755", 0, ["qing", "dzungar"]),
        ("researched-522-1759-after-dzungar", 10, ["qing"]),
        "1755—1759年平定准噶尔及天山南路主要抵抗；后图以1759年完整来源政局呈现准噶尔独立控制状态结束。",
    )
    transition(
        "event_qing_023",
        ("researched-523-1796-before-white-lotus", 0, ["qing"]),
        ("researched-303-1796", 10, ["qing", "white_lotus_rebels"]),
        "1796年白莲教起义爆发；后图在完整清朝与世界政权底图中保留史料锚定的川楚陕活动控制区，作为非稳定国家的区域运动呈现。",
    )
    transition(
        "event_qing_025",
        ("researched-304-1840", 0, ["qing", "british_empire"]),
        ("researched-305-1842", 10, ["qing", "british_empire"]),
        "1840—1842年鸦片战争后签订《南京条约》；前后图分别为战争前和条约年完整中外政局。香港岛割让等小尺度条约结果不以不可靠的大面积补丁外推。",
    )
    transition(
        "event_qing_026",
        ("researched-524-1851-before-taiping", 0, ["qing"]),
        ("researched-306-1851", 10, ["qing", "taiping"]),
        "1851年金田起义后，太平军形成持续活动控制区；后图在完整清朝与世界政权底图中呈现该区域势力，不将其早期活动夸张为稳定全国疆界。",
    )
    transition(
        "event_qing_032",
        ("researched-311-1894", 0, ["qing", "japanese_empire"]),
        ("researched-312-1895", 10, ["qing", "japanese_empire"]),
        "1894—1895年甲午战争后签订《马关条约》；前后图按战争前与条约年完整中外政局呈现，不将临时辽东处置误写为永久稳定边界。",
    )
    transition(
        "event_qing_038",
        ("researched-525-1911-before-xinhai", 0, ["qing"]),
        ("researched-318-1911", 10, ["qing", "revolutionary_forces"]),
        "1911年武昌起义及各省响应形成革命政治力量；后图保留完整清朝和世界政权底图，并标示革命军的实际起义核心，不把未统一的各省状态夸张为民国已完成的稳定国界。",
    )
    transition(
        "event_qing_039",
        ("researched-318-1911", 0, ["qing", "revolutionary_forces"]),
        ("researched-526-1912-after-abdication", 10, ["republic_of_china"]),
        "1912年清帝退位，中华民国接续国家法统；后图为同年完整民国与世界政权地图，不保留紫禁城局部清廷图层。",
    )
    transition(
        "event_qing_040",
        ("researched-346-1876-xinjiang-recovery", 0, ["qing", "yaqub_beg_regime"]),
        ("researched-527-1878-after-xinjiang-recovery", 10, ["qing"]),
        "1876—1878年左宗棠西征后，清军收复南北疆、阿古柏政权瓦解；后图为1878年完整政局，不以喀什局部图层替代全疆变化。",
    )
    stable(
        "event_qing_042", "researched-348-1897-leasehold-crisis", 0,
        ["qing", "german_empire", "russian_empire", "british_empire", "french_third_republic"],
        "1897—1899年租借地危机涉及期限性租借、港湾使用权和势力范围，不等同于可按同年资料绘制为独立主权国家的稳定疆界；地图保留完整清朝与各列强世界政权，避免将租借权夸张为大面积领土吞并。",
    )

    for period in presence.get("periods", []):
        if period.get("id") == "dzungar-1680-1759":
            period["endSequenceInYear"] = 10
        elif period.get("id") == "tungning-1673-1683":
            period["endSequenceInYear"] = 10
        elif period.get("id") == "qing-1636-1912":
            period["endSequenceInYear"] = 10
            period["endInclusive"] = False

    catalogue = compact.setdefault("featureCatalog", {})
    for frame_id, collection in collections.items():
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for feature in collection["features"]:
            catalogue_id = feature["properties"].get("catalogId")
            if catalogue_id in catalogue:
                catalogue[catalogue_id] = feature

    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"transitionContracts": 11, "bindings": len(bindings_doc["bindings"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
