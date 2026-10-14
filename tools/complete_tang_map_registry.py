#!/usr/bin/env python3
"""Register every polity actually displayed in Tang event-year whole maps.

This migration is deliberately map-first: a feature visible in a Tang map is
given an objective polity record and a canonical frame/feature binding, so the
large-map legend can locate it even where it is not an event participant.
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


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for index, row in enumerate(rows):
        if row.get("id") == value["id"]:
            rows[index] = value
            return
    rows.append(value)


def main() -> int:
    events = load("events_full.json")
    polities = load("polities_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    index = load("historical_territories_researched_index.json")
    frames = {row["id"]: row for row in index["frames"]}

    for polity in [
        {"id": "tibetan_empire", "nameZh": "吐蕃帝国", "nameEn": "Tibetan Empire", "startYear": 618, "endYear": 842, "capital": "逻些", "capitalCoords": [91.13, 29.65], "dynastyId": "tang", "color": "#735F87", "note": "吐蕃赞普政权；7至9世纪控制青藏高原并与唐长期战争、和亲和会盟，842年后中央政权解体。"},
        {"id": "nanzhao", "nameZh": "南诏", "nameEn": "Nanzhao", "startYear": 738, "endYear": 902, "capital": "太和城", "capitalCoords": [100.18, 25.66], "dynastyId": "tang", "color": "#6C7B5A", "note": "云南洱海地区政权；与唐、吐蕃之间多次结盟和冲突，902年为郑买嗣所取代。"},
        {"id": "dachanghe", "nameZh": "大长和", "nameEn": "Dachanghe", "startYear": 902, "endYear": 928, "capital": "羊苴咩城", "capitalCoords": [100.22, 25.59], "dynastyId": "tang", "color": "#66805E", "note": "郑买嗣灭南诏后建立的云南政权；928年为杨干贞所取代。"},
        {"id": "eastern_turkic", "nameZh": "东突厥汗国", "nameEn": "Eastern Göktürks", "startYear": 552, "endYear": 630, "capital": "漠北牙帐", "capitalCoords": [111.70, 47.92], "dynastyId": "tang", "color": "#6F6E82", "note": "突厥汗国东部政权；630年为唐所击溃，其汗国统治终结。"},
        {"id": "western_turkic", "nameZh": "西突厥汗国", "nameEn": "Western Göktürks", "startYear": 552, "endYear": 657, "capital": "碎叶、千泉一带", "capitalCoords": [75.00, 42.82], "dynastyId": "tang", "color": "#6A7787", "note": "突厥汗国西部政权；657年阿史那贺鲁败于唐军后失去汗国统治。"},
        {"id": "uyghur_khaganate", "nameZh": "回鹘汗国", "nameEn": "Uyghur Khaganate", "startYear": 744, "endYear": 840, "capital": "斡耳朵八里", "capitalCoords": [102.79, 47.22], "dynastyId": "tang", "color": "#71845E", "note": "漠北回鹘政权；安史之乱期间曾援唐，840年为黠戛斯所破。"},
        {"id": "tibetan_regional_polities", "nameZh": "吐蕃诸部", "nameEn": "Tibetan regional polities", "startYear": 842, "endYear": 907, "capital": "无统一首都", "capitalCoords": [91.13, 29.65], "dynastyId": "tang", "color": "#806C88", "note": "吐蕃帝国崩解后高原各部与地方政权的概称；不是单一、统一的继承国家。"},
        {"id": "qocho", "nameZh": "高昌回鹘", "nameEn": "Qocho Kingdom", "startYear": 866, "endYear": 1209, "capital": "高昌", "capitalCoords": [89.53, 42.86], "dynastyId": "tang", "color": "#847855", "note": "回鹘汗国崩解后在吐鲁番盆地形成的政权；1209年归附蒙古。"},
        {"id": "ganzhou_uighur", "nameZh": "甘州回鹘", "nameEn": "Ganzhou Kingdom", "startYear": 894, "endYear": 1030, "capital": "甘州", "capitalCoords": [100.45, 38.93], "dynastyId": "tang", "color": "#86765C", "note": "河西走廊的回鹘政权；10世纪初形成，1030年为西夏所灭。"},
        {"id": "khotan", "nameZh": "于阗国", "nameEn": "Kingdom of Khotan", "startYear": 56, "endYear": 1006, "capital": "于阗", "capitalCoords": [79.93, 37.11], "dynastyId": "tang", "color": "#7B8060", "note": "塔里木盆地南缘绿洲王国；唐末仍存在，1006年为喀喇汗王朝征服。"},
        {"id": "wuyue", "nameZh": "吴越", "nameEn": "Wuyue", "startYear": 907, "endYear": 978, "capital": "杭州", "capitalCoords": [120.16, 30.25], "dynastyId": "tang", "color": "#607D87", "note": "钱镠据两浙建立的十国政权；978年归宋。"},
        {"id": "yang_wu", "nameZh": "吴（杨吴）", "nameEn": "Yang Wu", "startYear": 902, "endYear": 937, "capital": "广陵", "capitalCoords": [119.41, 32.39], "dynastyId": "tang", "color": "#5E7388", "note": "杨行密集团在淮南建立的政权；907年后为十国中的吴，937年为南唐取代。"},
        {"id": "qi_li_maozhen", "nameZh": "岐国", "nameEn": "Qi of Li Maozhen", "startYear": 907, "endYear": 924, "capital": "凤翔", "capitalCoords": [107.39, 34.52], "dynastyId": "tang", "color": "#866A5B", "note": "李茂贞据凤翔建立的十国政权；924年降后唐。"},
        {"id": "jin_five_dynasties", "nameZh": "晋", "nameEn": "Jin of the Five Dynasties", "startYear": 907, "endYear": 923, "capital": "太原", "capitalCoords": [112.55, 37.87], "dynastyId": "tang", "color": "#776A87", "note": "李克用、李存勖父子据河东形成的政权；923年建后唐。"},
        {"id": "ma_chu", "nameZh": "楚（马楚）", "nameEn": "Ma Chu", "startYear": 907, "endYear": 951, "capital": "长沙", "capitalCoords": [112.94, 28.23], "dynastyId": "tang", "color": "#72805B", "note": "马殷据湖南建立的十国政权；951年内乱后为南唐所并。"},
        {"id": "khitan_regime", "nameZh": "契丹", "nameEn": "Khitan", "startYear": 907, "endYear": 916, "capital": "临潢一带", "capitalCoords": [118.90, 43.60], "dynastyId": "tang", "color": "#727286", "note": "耶律阿保机统一契丹诸部后的政权阶段；916年正式建国号契丹，后称辽。"},
    ]:
        upsert(polities, polity)
    by_polity = {row["id"]: row for row in polities}

    aliases = {
        "sui": {"隋", "Sui Dynasty"}, "tang": {"唐", "Tang Dynasty"}, "wuzhou": {"武周", "Wu Zhou"},
        "tuyuhun": {"吐谷浑", "Tuyuhun"}, "tibetan_empire": {"吐蕃帝国", "Tibetan Empire"},
        "nanzhao": {"南诏", "Nanzhao"}, "dachanghe": {"大长和", "Dachanghe"}, "eastern_turkic": {"东突厥汗国", "Eastern Göktürks"},
        "western_turkic": {"西突厥汗国", "Western Göktürks"}, "goguryeo": {"高句丽", "Goguryeo"},
        "uyghur_khaganate": {"回鹘汗国", "Uyghur Khaganate"}, "abbasid_caliphate": {"阿拔斯哈里发国", "Abbasid Caliphate"},
        "tibetan_regional_polities": {"吐蕃", "Tibetans"}, "qocho": {"高昌回鹘", "Qocho Kingdom"},
        "ganzhou_uighur": {"甘州回鹘", "Ganzhou Kingdom"}, "khotan": {"于阗国", "Kingdom of Khotan"},
        "former_shu": {"前蜀", "Former Shu"}, "houliang": {"后梁", "Later Liang"},
        "wuyue": {"吴越", "Wuyue"}, "yang_wu": {"吴（杨吴）", "Yang Wu"},
        "qi_li_maozhen": {"岐国", "Qi (Li Maozhen)"}, "jin_five_dynasties": {"晋", "Jin (Five Dynasties)"},
        "ma_chu": {"楚（马楚）", "Ma Chu", "Southern Chu"}, "khitan_regime": {"契丹", "Khitan", "Liao Dynasty"},
    }
    display_to_polity = {name: polity_id for polity_id, names in aliases.items() for name in names}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    documents: dict[str, dict[str, Any]] = {}

    tang_frames = sorted({view.get("frameId") for event in events if event.get("dynastyId") in {"tang", "wuzhou"} for view in (event.get("mapViews") or {}).values() if isinstance(view, dict) and isinstance(view.get("frameId"), str)} | {frames_id for frames_id in [row.get("id") for row in frames.values()] if isinstance(frames_id, str) and 617 <= frames[frames_id].get("snapshotYear", 0) <= 907})
    # Include generated frames for event records that have not yet been linked.
    tang_frames = [frame_id for frame_id in tang_frames if frame_id in frames]

    def features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in documents:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            documents[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return documents[frame_id]["features"]

    for frame_id in tang_frames:
        for feature in features(frame_id):
            props = feature.get("properties", {})
            names = [str(props.get(key) or "") for key in ("nameZh", "nameEn")]
            mapped = list(dict.fromkeys(display_to_polity[name] for name in names if name in display_to_polity))
            if not mapped:
                source = str(props.get("sourceName") or "")
                mapped = [display_to_polity[source]] if source in display_to_polity else []
            if len(mapped) != 1:
                continue
            polity_id = mapped[0]
            if (frame_id, polity_id) in bound:
                continue
            props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
            bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
            bound.add((frame_id, polity_id))

    compact = load("territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, document in documents.items():
        catalog_ids = []
        for feature in document["features"]:
            feature["properties"]["catalogId"] = map_builder.canonical_key(feature)
            catalogue[feature["properties"]["catalogId"]] = feature
            catalog_ids.append(feature["properties"]["catalogId"])
        if frame_id in compact_frames:
            compact_frames[frame_id]["catalogIds"] = catalog_ids
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("polities_full.json", polities)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"frames": len(documents), "polities": len(polities), "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
