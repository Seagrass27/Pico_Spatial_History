#!/usr/bin/env python3
"""Migrate reviewed Han-era territorial turning points to before/after maps.

Only events with a documented durable control or state transition are listed.
All maps are existing independently generated whole maps; this tool only
declares their historical ordering and canonical polity bindings.  The two
remaining -206 BCE partition/recovery maps are intentionally excluded until
their dedicated whole-map reconstruction is complete.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


# event id: (before frame, after frame, before label, after label, before
# polities, after polities, historical justification).  Frame choices are
# documented event states, never a copy of an unrelated local overlay.
CHANGES: dict[str, tuple[str, str, str, str, list[str], list[str], str]] = {
    "event_xihan_001": (
        "researched-329--206-qin-fall", "researched-013--206",
        "项羽分封诸侯之前", "项羽分封诸侯、刘邦受封汉王之后",
        ["liubang_forces", "restored_chu"], ["western_chu", "han_kingdom"],
        "前206年项羽分封诸侯、自立西楚霸王并封刘邦为汉王，秦亡后的军政交接格局转为十八诸侯格局；前后图分别呈现分封前与分封后。",
    ),
    "event_chuhan_004": (
        "researched-013--206", "researched-480--206-sanqin-recovery-after",
        "刘邦还定三秦之前", "刘邦还定三秦之后",
        ["western_chu", "han_kingdom"], ["western_chu", "han_kingdom"],
        "前206年刘邦还定雍、塞、翟三秦，汉王政权取得关中并进入与西楚长期对抗阶段；战后图移除已被平定的三秦诸侯并以完整同年政局表示新的楚汉格局。",
    ),
    "event_chuhan_006": (
        "researched-327--204-xingyang", "researched-322--203-honggou",
        "鸿沟议和之前", "鸿沟议和与刘邦东进之后",
        ["han_kingdom", "western_chu"], ["han_kingdom", "western_chu"],
        "前203年楚汉以鸿沟议和、约定东西分界，随后刘邦继续东进；前后整图分别呈现相持阶段与议和后转折格局。",
    ),
    "event_chuhan_002": (
        "researched-323--202-gaixia-pre", "researched-014--202",
        "垓下决战之前", "垓下决战、西汉建立之后",
        ["han_kingdom", "western_chu"], ["xihan"],
        "前202年垓下决战导致西楚覆亡并由西汉取代；前图保留西楚与汉方并立，后图改为西汉建国后的政局。",
    ),
    "event_xihan_011": (
        "researched-021--134", "researched-022--127",
        "卫青收复河套之前", "卫青收复河套之后",
        ["xihan", "xiongnu"], ["xihan", "xiongnu"],
        "前127年卫青北伐收复河套，汉匈控制格局在河套方向发生持续变化，使用前后完整地图对照。",
    ),
    "event_xihan_012": (
        "researched-022--127", "researched-023--121",
        "河西之战之前", "河西之战之后",
        ["xihan", "xiongnu"], ["xihan", "xiongnu"],
        "前121年河西之战后，河西走廊的汉朝控制与对西域通道的经营发生持续变化，须以战前后整图表达。",
    ),
    "event_xihan_020": (
        "researched-028--81", "researched-029--60",
        "西域都护设立之前", "西域都护设立之后",
        ["xihan"], ["xihan"],
        "前60年西汉设置西域都护，标志对西域的制度化军政经营形成；前后图分别呈现设立前后的政局状态。",
    ),
    "event_xihan_022": (
        "researched-475-8-wangmang-regency-before", "researched-032-9",
        "王莽受禅之前", "王莽建新之后",
        ["xihan"], ["xin"],
        "公元9年王莽受禅建新，西汉皇统终结、新朝建立；前后整图不得将两朝作为同一稳定状态混画。",
    ),
    "event_xin_005": (
        "researched-337-23-kunyang", "researched-338-23-changan-fall",
        "长安陷落之前", "长安陷落、王莽被杀之后",
        ["xin", "gengshi_han"], ["gengshi_han"],
        "23年昆阳后更始军攻入长安、王莽被杀，新朝终结而更始汉政权进入长安；东汉正式建立在25年，不能提前显示为23年的后图。",
    ),
    "event_donghan_001": (
        "researched-338-23-changan-fall", "researched-331-25-guangwu",
        "光武帝建国之前", "光武帝建国之后",
        ["gengshi_han"], ["donghan"],
        "25年刘秀即帝位、东汉建立；前图为更始政权覆灭后的过渡局势，后图才呈现东汉政权。",
    ),
    "event_donghan_002": (
        "researched-331-25-guangwu", "researched-474-36-guangwu-unification",
        "东汉统一全国之前", "东汉灭公孙述、统一全国之后",
        ["donghan"], ["donghan"],
        "刘秀虽于25年建东汉，但至36年灭公孙述才完成对主要割据政权的统一；本事件据此校正到36年，并以独立生成的36年完整地图作为后图。",
    ),
    "event_donghan_024": (
        "researched-333-207", "researched-334-208-jingzhou-fall",
        "荆州降曹之前", "荆州降曹、刘备南撤之后",
        ["liubiao_regime", "liubei_regime", "cao_cao_regime", "donghan"],
        ["cao_cao_regime", "liubei_regime", "donghan"],
        "208年刘琮降曹与刘备南撤改变荆州北部的实际控制格局，前后整图分别对应降附前后。",
    ),
    "event_donghan_019": (
        "researched-334-208-jingzhou-fall", "researched-342-209-liubei-jingnan",
        "赤壁之战之前", "赤壁之战后孙刘控制格局形成",
        ["cao_cao_regime", "liubei_regime", "sun_wu_regime", "donghan"],
        ["cao_cao_regime", "liubei_regime", "sun_wu_regime", "donghan"],
        "208年赤壁战后，曹操未能维持对荆州南部的推进，孙刘在次年形成新的持续控制格局；后图使用209年完整政局，而非把战前地图误作战后。",
    ),
    "event_donghan_025": (
        "researched-334-208-jingzhou-fall", "researched-342-209-liubei-jingnan",
        "刘备收取荆南之前", "刘备收取荆南、治公安之后",
        ["cao_cao_regime", "liubei_regime", "sun_wu_regime", "donghan"],
        ["cao_cao_regime", "liubei_regime", "sun_wu_regime", "donghan"],
        "209年刘备取得荆南诸郡并治公安，形成可持续识别的刘备主要控制区；前后图分别使用208与209年整图。",
    ),
    "event_donghan_027": (
        "researched-343-214-liubei-yizhou", "researched-344-215-xiang-river",
        "孙刘湘水划界之前", "孙刘湘水划界之后",
        ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
        ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
        "215年孙刘以湘水为界分割荆州，双方在荆州的实际控制范围发生持续调整，必须使用前后整图。",
    ),
    "event_donghan_029": (
        "researched-344-215-xiang-river", "researched-345-219-hanzhong",
        "刘备夺取汉中之前", "刘备夺取汉中之后",
        ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
        ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
        "219年刘备夺取汉中并称汉中王，刘备势力的持续控制范围发生改变；前后图对应湘水划界后的格局与汉中归属改变后的格局。",
    ),
    "event_caowei_012": (
        "researched-479-262-shu-fall-before", "researched-068-263",
        "司马昭伐蜀之前", "蜀汉灭亡之后",
        ["caowei", "shuhan", "dongwu"], ["caowei", "dongwu"],
        "263年曹魏灭蜀汉，三国鼎立中的蜀汉政权终结；前图使用262年蜀汉尚存的完整政局，后图使用263年原生完整政局，不保留局部成都投降补丁。",
    ),
}


def main() -> int:
    events = load("events_full.json")
    polities = {row["id"]: row for row in load("polities_full.json")}
    index = load("historical_territories_researched_index.json")
    frames = {row["id"]: row for row in index["frames"]}
    bindings_doc = load("territory_polity_bindings.json")
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    docs: dict[str, dict] = {}
    by_id = {event["id"]: event for event in events}

    aliases = {
        "xihan": {"Han Dynasty", "Western Han", "Western Han under Wang Mang's regency", "西汉", "西汉（王莽摄政）"}, "xin": {"Xin dynasty", "新朝", "新"},
        "xiongnu": {"Xiongnu", "匈奴"}, "han_kingdom": {"Han Kingdom", "汉王", "汉王政权"},
        "western_chu": {"Western Chu", "西楚"}, "liubang_forces": {"Liu Bang forces", "刘邦军政集团"},
        "restored_chu": {"Western Chu", "楚怀王政权"}, "gengshi_han": {"Gengshi Han", "更始汉"},
        "donghan": {"Han Dynasty", "Eastern Han", "东汉"}, "cao_cao_regime": {"Cao Cao", "曹操势力"},
        "liubiao_regime": {"Liu Biao", "刘表势力", "刘表荆州势力"},
        "liubei_regime": {"Shu Han", "Liu Bei regime", "刘备势力"},
        "sun_wu_regime": {"Eastern Wu", "Sun Wu", "孙吴", "孙权江东势力"},
        "caowei": {"Cao Wei", "曹魏"}, "shuhan": {"Shu Han", "蜀汉"}, "dongwu": {"Eastern Wu", "东吴"},
    }

    def geo(frame_id: str) -> dict:
        if frame_id not in docs:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            docs[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return docs[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        wanted = aliases.get(polity_id, {polities[polity_id]["nameZh"], polities[polity_id].get("nameEn", "")})
        candidates = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            values = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")}
            if values & wanted:
                candidates.append(feature)
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one map feature, got {[c.get('properties', {}).get('id') for c in candidates]}")
        props = candidates[0]["properties"]
        props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    def view(event: dict, key: str, label: str, frame_id: str, polity_ids: list[str], sequence: int) -> dict:
        for polity_id in polity_ids:
            bind(frame_id, polity_id)
        year = frames[frame_id]["snapshotYear"]
        return {
            "id": f"{event['id']}-{key}", "label": label, "year": year,
            "snapshotYear": year, "snapshotSequenceInYear": sequence,
            "frameId": frame_id, "focusPolityIds": polity_ids,
            "representedPolityIds": polity_ids,
        }

    for event_id, (before_frame, after_frame, before_label, after_label, before_polities, after_polities, basis) in CHANGES.items():
        event = by_id[event_id]
        if event_id == "event_donghan_002":
            event["year"] = 36
            event["endYear"] = None
            event["sequenceInYear"] = 0
            event["nameZh"] = "统一全国，东汉政权确立"
            event["shortDesc"] = "36年东汉灭公孙述，完成对主要割据政权的统一。"
            event["detail"] = "刘秀于25年称帝建立东汉；至36年吴汉攻克成都、杀公孙述后，东汉才完成对主要割据政权的统一。本条据此将旧有的25年笼统表述校正为36年。"
        before = view(event, "before", before_label, before_frame, before_polities, 0)
        after = view(event, "after", after_label, after_frame, after_polities, event.get("sequenceInYear", 0))
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    # Zhang Zhongjing's compilation is a cultural event.  It used a Liu Bei
    # continuity map only because it shares the date; that does not make it a
    # territorial handover.
    zhang = by_id["event_donghan_020"]
    zhang["territoryChange"] = {
        "mode": "no-territorial-change",
        "basisZh": "《伤寒杂病论》的编纂是医学文化事件，不构成可在210年单独确认的政权疆域变动；地图按该事件时点显示完整政局。",
    }
    default = zhang["mapViews"]["default"]
    default.update({"year": zhang["year"], "snapshotYear": zhang["year"], "snapshotSequenceInYear": zhang.get("sequenceInYear", 0)})

    for frame_id, collection in docs.items():
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings_doc)
    print(json.dumps({"territorialChanges": len(CHANGES), "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
