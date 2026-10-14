#!/usr/bin/env python3
"""Finish the remaining NBS war contracts with whole-map pre/post views."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"

ALIASES = {
    "beiwei": {"北魏", "Northern Wei"}, "nanqi": {"南齐", "Southern Qi"},
    "nanliang": {"南梁", "梁", "Liang Dynasty"}, "xiaoyan_regime": {"萧衍起兵势力"},
    "houjing_regime": {"侯景势力"}, "dongwei": {"东魏", "Eastern Wei"},
    "xiwei": {"西魏", "Western Wei"}, "beiqi": {"北齐", "Northern Qi"},
    "beizhou": {"北周", "Northern Zhou"}, "nanchen": {"南陈", "陈", "Chen Dynasty"},
    "sui": {"隋", "Sui Dynasty"}, "tuyuhun": {"吐谷浑", "Tuyuhun"},
}


def load(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def main() -> int:
    events = load("events_full.json")
    by_id = {row["id"]: row for row in events}
    polities = {row["id"]: row for row in load("polities_full.json")}
    frames = {row["id"]: row for row in load("historical_territories_researched_index.json")["frames"]}
    bindings_doc = load("territory_polity_bindings.json")
    compact = load("territories_gpt_compact.json")
    collections: dict[str, dict] = {}
    feature_bindings = {(row.get("frameId"), row.get("featureId"), row.get("polityId")) for row in bindings_doc.setdefault("bindings", [])}

    def geo(frame_id: str) -> dict:
        if frame_id not in collections:
            collections[frame_id] = json.loads((FRAME_DIR / Path(frames[frame_id]["path"]).name).read_text(encoding="utf-8"))
        return collections[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        aliases = ALIASES[polity_id] | {polities[polity_id]["nameZh"]}
        matches = [
            feature for feature in geo(frame_id)["features"]
            if {str(feature["properties"].get(key) or "") for key in ("nameZh", "nameEn", "sourceName", "polityDisplayNameZh")} & aliases
        ]
        if not matches:
            raise ValueError(f"{frame_id}/{polity_id}: no geometry")
        for feature in matches:
            props = feature["properties"]
            props["polityDisplayNameZh"] = polities[polity_id]["nameZh"]
            row = (frame_id, props["id"], polity_id)
            if row not in feature_bindings:
                bindings_doc["bindings"].append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
                feature_bindings.add(row)

    def view(event: dict, phase: str, frame_id: str, sequence: int, polities_on_map: list[str]) -> dict:
        for polity_id in polities_on_map:
            bind(frame_id, polity_id)
        year = frames[frame_id]["snapshotYear"]
        label = f"{event['nameZh']}（{year}）" if phase == "map" else f"{event['nameZh']}{'之前' if phase == 'before' else '之后'}"
        return {
            "id": f"{event['id']}-{phase}", "label": label,
            "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence, "frameId": frame_id,
            "focusPolityIds": polities_on_map, "representedPolityIds": polities_on_map,
        }

    def transition(event_id: str, before_spec: tuple, after_spec: tuple, basis: str, sequence: int = 0) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        before = view(event, "before", *before_spec)
        after = view(event, "after", *after_spec)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    def stable_snapshot(event_id: str, frame_id: str, sequence: int, polities_on_map: list[str], basis: str) -> None:
        event = by_id[event_id]
        event["sequenceInYear"] = sequence
        default = view(event, "map", frame_id, sequence, polities_on_map)
        event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis}
        event["mapViews"] = {"default": default}

    transition(
        "event_nanqi_004",
        ("researched-499-500-nanqi-before-xiaoyan", 0, ["nanqi", "beiwei", "tuyuhun"]),
        ("researched-500-501-xiaoyan-campaign-after", 10, ["xiaoyan_regime", "nanqi", "beiwei", "tuyuhun"]),
        "501年萧衍起兵并东进，尚未受禅建梁；后图在完整南齐政局中以史料锚定的非精确军政控制区呈现起兵势力。",
    )
    transition(
        "event_nanliang_005",
        ("researched-501-547-nanliang-before-houjing", 0, ["nanliang", "dongwei", "xiwei", "tuyuhun"]),
        ("researched-502-548-houjing-after-revolt", 10, ["houjing_regime", "nanliang", "dongwei", "xiwei", "tuyuhun"]),
        "548年侯景自寿阳起兵并进围建康；建康陷落在549年，故后图保留梁的其余范围，并以披露的叛军行动控制带表示当年变化。",
    )
    transition(
        "event_nanliang_007",
        ("researched-503-553-nanliang-before-jiangling", 0, ["nanliang", "xiwei", "beiqi", "tuyuhun"]),
        ("researched-504-554-xiwei-after-jiangling", 10, ["nanliang", "xiwei", "beiqi", "tuyuhun"]),
        "554年西魏攻陷江陵、杀梁元帝；后图仅以江陵周边的披露占领区呈现西魏战后控制，不把整个梁地错误并入西魏或提前画入555年西梁。",
    )

    # 573's opponent had incorrectly been recorded as Northern Zhou.  Wu
    # Mingche's Taijian-five expedition fought Northern Qi; correct the
    # political relation, authority card, narrative, and pre/post map together.
    huainan = by_id["event_nanchen_002"]
    huainan["sequenceInYear"] = 0
    huainan["shortDesc"] = "陈宣帝乘北齐内乱北伐，吴明彻收复江北淮南部分州郡，增强长江防线纵深。"
    huainan["detail"] = "573年（太建五年），陈宣帝命吴明彻北伐，主要战场与对手为北齐而非北周。陈军收复江北、淮南部分州郡和据点，短期改善了长江北岸防御纵深；这并非对北方的全境扩张，北齐仍保有大部分北方控制区。"
    huainan["polityRelations"] = [
        {"polityId": "nanchen", "relationType": "primary", "role": "发动北伐并收复淮南部分州郡的陈朝"},
        {"polityId": "beiqi", "relationType": "opponent", "role": "陈朝北伐所对的北齐"},
    ]
    huainan["involvedPolityIds"] = ["nanchen", "beiqi"]
    huainan["participants"] = [p for p in huainan.get("participants", []) if p.get("polityId") != "beizhou"]
    huainan["participants"].append({"figureId": "figure_emperor_beiqi_005", "polityId": "beiqi", "role": "淮南防务受冲击的北齐后主", "rulerTermId": "emperor_beiqi_005"})
    huainan["relatedFigureIds"] = unique([figure_id for figure_id in huainan.get("relatedFigureIds", []) if figure_id != "figure_emperor_beizhou_003"] + ["figure_emperor_beiqi_005"])
    before = view(huainan, "before", "researched-133-572", 0, ["beizhou", "beiqi", "nanchen", "tuyuhun"])
    after = view(huainan, "after", "researched-505-573-nanchen-after-huainan", 10, ["beizhou", "beiqi", "nanchen", "tuyuhun"])
    huainan["territoryChange"] = {"mode": "requires-before-after", "basisZh": "573年吴明彻北伐北齐并收复淮南部分州郡；后图以披露的有限主要控制区表达变化，保留北齐其余范围和北周。"}
    huainan["mapViews"] = {"default": after, "before": before, "after": after}

    stable_snapshot(
        "event_beiqi_005", "researched-136-576", 0, ["beiqi", "beizhou", "nanchen", "tuyuhun"],
        "576年北周伐齐是持续战役的起点，北齐并未在该事件年覆亡；稳定政权格局仍为北齐、北周、陈并立，北齐灭亡由577年事件以两图单独呈现。",
    )
    transition(
        "event_beizhou_003",
        ("researched-136-576", 0, ["beizhou", "beiqi", "nanchen", "tuyuhun"]),
        ("researched-506-577-beizhou-after-beiqi", 10, ["beizhou", "nanchen", "tuyuhun"]),
        "577年北周灭北齐；后图为同年重建的北周—陈并立完整地图，不保留北齐或邺城降附补丁。",
    )
    stable_snapshot(
        "event_nanchen_004", "researched-143-588", 0, ["sui", "nanchen", "tuyuhun"],
        "588年隋军南下为灭陈战争的发动阶段；陈朝在该年尚未降附，无法把589年建康陷落和政权合并提前绘入。589年陈降隋事件另以事件前后全图呈现主权变化。",
    )

    catalog = compact.setdefault("featureCatalog", {})
    for frame_id, collection in collections.items():
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for feature in collection["features"]:
            catalog_id = feature["properties"].get("catalogId")
            if catalog_id in catalog:
                catalog[catalog_id] = feature

    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"events": 7, "bindings": len(bindings_doc["bindings"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
