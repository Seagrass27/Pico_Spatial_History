#!/usr/bin/env python3
"""Complete Song-era political relations, ruler links, and map contracts.

Run the reviewed actor-overlay curator first.  This migration uses the same
canonical binding and territorial-continuity contract as the Han and Northern
and Southern Dynasties batches, while keeping short-lived rebel forces out of
the continuous-territory table.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
PERIOD = "song"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_geojson(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for row in rows:
        if row.get("id") == value["id"]:
            row.update(value)
            return
    rows.append(value)


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


SUPPLEMENTAL_POLITIES = [
    {"id": "nantang", "nameZh": "南唐", "nameEn": "Southern Tang", "startYear": 937, "endYear": 975, "capital": "金陵", "capitalCoords": [118.78, 32.06], "dynastyId": "wudai", "color": "#8C6C4A", "note": "江南十国之一，975年降宋。"},
    {"id": "beihan", "nameZh": "北汉", "nameEn": "Northern Han", "startYear": 951, "endYear": 979, "capital": "太原", "capitalCoords": [112.55, 37.87], "dynastyId": "wudai", "color": "#7A6570", "note": "十国中最后为北宋所灭的政权，979年太原降宋。"},
    {"id": "songjiang_rebels", "nameZh": "宋江起义军", "nameEn": "Song Jiang rebel force", "startYear": 1119, "endYear": 1121, "capital": "梁山泊", "capitalCoords": [115.96, 35.76], "dynastyId": "song", "color": "#915B42", "note": "北宋末年以梁山泊一带为活动核心的起事力量；不作为连续稳定国家。"},
    {"id": "fangla_rebels", "nameZh": "方腊起义军", "nameEn": "Fang La rebel force", "startYear": 1120, "endYear": 1121, "capital": "睦州", "capitalCoords": [119.05, 29.61], "dynastyId": "song", "color": "#9B5A3E", "note": "1120年起于两浙的短期农民起义力量；不作为连续稳定国家。"},
    {"id": "miao_liu_rebels", "nameZh": "苗刘兵变势力", "nameEn": "Miao-Liu mutineers", "startYear": 1129, "endYear": 1129, "capital": "杭州", "capitalCoords": [120.16, 30.25], "dynastyId": "song", "color": "#8B5E54", "note": "1129年杭州行在的短期兵变集团；不与南宋法统和疆域混同。"},
    {"id": "mongol_empire", "nameZh": "蒙古帝国", "nameEn": "Mongol Empire", "startYear": 1206, "endYear": 1271, "capital": "漠北汗廷", "capitalCoords": [104.50, 47.80], "dynastyId": "yuan", "color": "#5C7A8D", "note": "1206年成吉思汗建国至1271年国号改为大元前的蒙古帝国。"},
]

SUPPLEMENTAL_RULERS = [
    ("ruler_nantang_liyu", "figure_nantang_liyu", "nantang", "李煜", "南唐后主", 961, 975, "南唐末主；975年降宋，南唐终结。"),
    ("ruler_beihan_liujiyuan", "figure_beihan_liujiyuan", "beihan", "刘继元", "北汉君主", 968, 979, "北汉末主；979年太原降宋。"),
    ("ruler_songjiang", "figure_songjiang", "songjiang_rebels", "宋江", "梁山泊起义领袖", 1119, 1121, "北宋末年起事领袖；地图仅表示梁山泊活动核心。"),
    ("ruler_fangla", "figure_fangla", "fangla_rebels", "方腊", "两浙起义领袖", 1120, 1121, "1120年起事，控制与行动范围只以史料明确的核心区表示。"),
    ("ruler_miaofu", "figure_miaofu", "miao_liu_rebels", "苗傅", "苗刘兵变领袖", 1129, 1129, "1129年杭州行在兵变的主导者之一。"),
    ("ruler_liuzhengyan", "figure_liuzhengyan", "miao_liu_rebels", "刘正彦", "苗刘兵变领袖", 1129, 1129, "1129年杭州行在兵变的主导者之一。"),
    ("ruler_mongol_ogedei", "figure_mongol_ogedei", "mongol_empire", "窝阔台", "蒙古大汗", 1229, 1241, "蒙宋联合灭金时的蒙古大汗。"),
    ("ruler_mongol_kublai", "figure_mongol_kublai", "mongol_empire", "忽必烈", "蒙古大汗", 1260, 1271, "1260年即大汗，1271年定国号为大元；任期不与元朝皇帝任期混写。"),
]

PREFIX_PRIMARY = {"beisong": "beisong", "nansong": "nansong"}
PRIMARY_OVERRIDES = {
    "event_beisong_021": "jindyn", "event_nansong_011": "mongol_empire", "event_nansong_015": "yuan", "event_nansong_016": "yuan",
    "event_yuan_006": "mongol_empire", "event_yuan_007": "mongol_empire",
}
EVENT_RELATIONS: dict[str, list[tuple[str, str, str]]] = {
    "event_beisong_001": [("houzhou", "target", "陈桥兵变后受禅终结的后周")],
    "event_beisong_003": [("nantang", "target", "为北宋所灭的南唐")],
    "event_beisong_004": [("beihan", "target", "为北宋所灭的北汉")],
    "event_beisong_005": [("liao", "opponent", "高梁河与雍熙北伐所对的辽")],
    "event_beisong_006": [("liao", "opponent", "澶渊和议的辽方")],
    "event_beisong_007": [("xixia", "opponent", "三川口之战的西夏")],
    "event_beisong_008": [("xixia", "opponent", "好水川之战的西夏")],
    "event_beisong_009": [("xixia", "opponent", "定川寨之战的西夏")],
    "event_beisong_010": [("xixia", "opponent", "庆历和议的西夏")],
    "event_beisong_014": [("jindyn", "ally", "海上之盟的金"), ("liao", "target", "宋金夹攻的辽")],
    "event_beisong_020": [("songjiang_rebels", "opponent", "宋江起义军")],
    "event_beisong_019": [("fangla_rebels", "opponent", "方腊起义军")],
    "event_beisong_021": [("jindyn", "primary", "攻陷北宋都城的金"), ("beisong", "target", "靖康之变中覆亡的北宋")],
    "event_nansong_001": [("jindyn", "opponent", "南渡所面对的金"), ("beisong", "target", "靖康后终结的北宋")],
    "event_nansong_002": [("miao_liu_rebels", "opponent", "挟持行在的苗刘兵变势力")],
    "event_nansong_003": [("jindyn", "opponent", "黄天荡之战的金军")],
    "event_nansong_004": [("jindyn", "opponent", "岳飞北伐所对的金")],
    "event_nansong_005": [("jindyn", "opponent", "绍兴和议的金方")],
    "event_nansong_007": [("jindyn", "opponent", "隆兴北伐所对的金")],
    "event_nansong_008": [("jindyn", "opponent", "隆兴和议的金方")],
    "event_nansong_009": [("jindyn", "opponent", "开禧北伐所对的金")],
    "event_nansong_010": [("jindyn", "opponent", "嘉定和议的金方")],
    "event_nansong_011": [("nansong", "ally", "联合灭金的南宋"), ("jindyn", "target", "为蒙宋联军所灭的金")],
    "event_nansong_012": [("mongol_empire", "opponent", "端平入洛后对峙的蒙古")],
    "event_nansong_013": [("mongol_empire", "opponent", "鄂州战事所对的蒙古")],
    "event_nansong_014": [("mongol_empire", "opponent", "襄阳保卫战所对的蒙古")],
    "event_nansong_015": [("nansong", "target", "丁家洲战后濒临覆亡的南宋")],
    "event_nansong_016": [("nansong", "target", "崖山海战后终结的南宋")],
}

PRESENCE_PERIODS = [
    ("beisong-960-1127", "beisong", 960, 1127, "event_beisong_001", "北宋", "北宋自960年建立到1127年靖康之变前，应持续显示于宋代事件地图。"),
    ("liao-song-960-1125", "liao", 960, 1125, "event_beisong_001", "辽", "辽是北宋时期最主要的北方并行政权，至1125年覆亡前在全局地图中持续存在。"),
    ("xixia-song-1040-1227", "xixia", 1040, 1227, "event_beisong_007", "西夏", "西夏建于1038年；应用当前首个西夏事件地图为1040年，此后即使文化或内政事件不直接提及也不得从地图消失。"),
    ("jindyn-song-1119-1234", "jindyn", 1119, 1234, "event_beisong_014", "金", "金建于1115年；应用当前首个金的宋代事件地图为1119年，此后至1234年覆亡均须持续呈现。"),
    ("nansong-1127-1279", "nansong", 1127, 1279, "event_nansong_001", "南宋", "南宋自建炎南渡至1279年崖山覆亡，应在阶段内所有事件地图连续可见。"),
    ("mongol-empire-song-1206-1271", "mongol_empire", 1206, 1271, "event_nansong_009", "蒙古帝国", "1206年至1271年国号大元前，蒙古帝国应持续显示；不能把后来的元朝名称倒灌到早期。"),
    ("yuan-song-1275-1279", "yuan", 1275, 1279, "event_nansong_015", "元", "1271年定国号大元；应用当前首个以元为直接主体的宋代事件地图为1275年，直至1279年统一均须持续呈现。"),
]

SOURCE_ALIASES = {
    "houzhou": {"后周", "Later Zhou"}, "beisong": {"北宋", "Northern Song"}, "nantang": {"南唐", "Southern Tang"},
    "beihan": {"北汉", "Northern Han"}, "liao": {"辽", "Liao Dynasty"}, "xixia": {"西夏", "Western Xia"},
    "jindyn": {"金", "Great Jin"}, "nansong": {"南宋", "Southern Song"},
    "mongol_empire": {"蒙古帝国", "Mongol Empire"}, "yuan": {"元", "Yuan Dynasty"},
}


def primary_for(event_id: str) -> str:
    if event_id in PRIMARY_OVERRIDES:
        return PRIMARY_OVERRIDES[event_id]
    prefix = event_id.removeprefix("event_").split("_", 1)[0]
    return PREFIX_PRIMARY[prefix]


def main() -> None:
    events: list[dict[str, Any]] = load("events_full.json")
    figures: list[dict[str, Any]] = load("figures_full.json")
    polities: list[dict[str, Any]] = load("polities_full.json")
    rulers: list[dict[str, Any]] = load("rulerships_full.json")
    bindings_doc: dict[str, Any] = load("territory_polity_bindings.json")
    presence_doc: dict[str, Any] = load("territorial_presence_periods.json")
    frame_index: dict[str, Any] = load("historical_territories_researched_index.json")

    for row in SUPPLEMENTAL_POLITIES:
        upsert(polities, row)
    for row in polities:
        if row.get("id") == "yuan":
            row["startYear"] = 1271
            row["note"] = "国号大元始于1271年；1206—1271年的蒙古帝国另列，避免名称与政权阶段混同。"
    for ruler in rulers:
        if ruler.get("id") == "emperor_yuan_001":
            ruler["polityId"] = "mongol_empire"
            ruler["titleZh"] = "成吉思汗"
            ruler["startYear"], ruler["endYear"] = 1206, 1227
        elif ruler.get("id") == "emperor_yuan_002":
            ruler["startYear"] = 1271

    event_polities = {"houzhou", "beisong", "liao", "xixia", "jindyn", "nansong", "yuan", "mongol_empire"}
    figures_by_id = {row["id"]: row for row in figures}
    for ruler in rulers:
        if ruler.get("polityId") not in event_polities or ruler.get("figureId"):
            continue
        figure_id = f"figure_{ruler['id']}"
        upsert(figures, {
            "id": figure_id, "dynastyId": "song", "nameZh": ruler["nameZh"], "nameEn": ruler["nameZh"],
            "birthYear": None, "deathYear": None, "domain": "ruler",
            "tags": unique([ruler["titleZh"], *ruler.get("tags", [])]),
            "shortBio": ruler.get("shortDesc") or ruler.get("note") or f"{ruler['titleZh']}。",
            "achievements": ruler.get("achievements", []), "relatedEventIds": [],
        })
        ruler["figureId"] = figure_id
    figures_by_id = {row["id"]: row for row in figures}

    for ruler_id, figure_id, polity_id, name, title, start, end, desc in SUPPLEMENTAL_RULERS:
        if figure_id not in figures_by_id:
            upsert(figures, {
                "id": figure_id, "dynastyId": "song", "nameZh": name, "nameEn": name,
                "birthYear": None, "deathYear": None, "domain": "ruler", "tags": [title],
                "shortBio": desc, "achievements": [], "relatedEventIds": [],
            })
        upsert(rulers, {
            "id": ruler_id, "figureId": figure_id, "polityId": polity_id, "authorityType": "leader",
            "nameZh": name, "titleZh": title, "startYear": start, "endYear": end,
            "eraNames": [], "tags": [title], "shortDesc": desc, "achievements": [], "note": "",
        })
    figures_by_id = {row["id"]: row for row in figures}
    polities_by_id = {row["id"]: row for row in polities}

    def ruler_at(polity_id: str, year: int) -> dict[str, Any] | None:
        candidates = [r for r in rulers if r.get("polityId") == polity_id and r.get("startYear", 10**9) <= year <= r.get("endYear", -10**9)]
        return max(candidates, key=lambda r: (r["startYear"], r["endYear"], r["id"])) if candidates else None

    def active(event: dict[str, Any]) -> list[str]:
        point = (event["year"], event.get("sequenceInYear", 0))
        return [polity_id for _, polity_id, start, end, _, _, _ in PRESENCE_PERIODS if (start, 0) <= point < (end, 0)]

    frames = frame_index["frames"]
    frames_by_id = {frame["id"]: frame for frame in frames}
    frames_by_year = {year: frame["id"] for frame in frames for year in frame.get("eventYears", [])}
    binding_rows: list[dict[str, str]] = bindings_doc.setdefault("bindings", [])
    valid_ids: dict[str, set[str]] = {}
    def ids_for(frame_id: str) -> set[str]:
        if frame_id not in valid_ids:
            path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
            coll = json.loads(path.read_text(encoding="utf-8"))
            valid_ids[frame_id] = {f.get("properties", {}).get("id") for f in coll.get("features", []) if isinstance(f, dict)}
        return valid_ids[frame_id]
    binding_rows[:] = [row for row in binding_rows if not (isinstance(row, dict) and row.get("frameId") in frames_by_id and isinstance(row.get("featureId"), str) and row["featureId"] not in ids_for(row["frameId"]))]
    bound = {(row.get("frameId"), row.get("polityId")) for row in binding_rows if isinstance(row, dict)}
    geo_cache: dict[str, dict[str, Any]] = {}
    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in geo_cache:
            path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
            geo_cache[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return geo_cache[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        canonical = polities_by_id[polity_id]["nameZh"]
        aliases = SOURCE_ALIASES.get(polity_id, {canonical}) | {canonical}
        features = geo(frame_id).get("features", [])
        exact = [f for f in features if f.get("properties", {}).get("nameZh") == canonical]
        matches = [f for f in features if f.get("properties", {}).get("nameZh") in aliases or f.get("properties", {}).get("sourceName") in aliases]
        candidates = exact or matches
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one source geometry, got {[f.get('properties', {}).get('id') for f in candidates]}")
        props = candidates[0]["properties"]
        props["polityDisplayNameZh"] = canonical
        binding_rows.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    # 1260/1264 precede the 1271 adoption of the Yuan dynastic name.  Their
    # legacy ids are kept stable, but their presentation and political subject
    # correctly belong to the Mongol-Empire phase on the Song main time axis.
    mongol_transition_event_ids = {"event_yuan_006", "event_yuan_007"}
    song_events = [event for event in events if event.get("dynastyId") == "song" or event.get("id") in mongol_transition_event_ids]
    for event in song_events:
        event["timelinePeriodId"] = PERIOD
        primary = primary_for(event["id"])
        secondary = EVENT_RELATIONS.get(event["id"], [])
        # A case such as Jingkang has a historical primary different from the
        # legacy event-id prefix; avoid two primary relations by replacing it.
        relation_rows = [relation(primary, "primary", polities_by_id[primary]["nameZh"])]
        for polity_id, kind, role in secondary:
            if polity_id == primary:
                continue
            relation_rows.append(relation(polity_id, kind, role))
        event["primaryPolityId"] = primary
        event["polityRelations"] = relation_rows
        event["involvedPolityIds"] = [row["polityId"] for row in relation_rows]
        existing_people = [p for p in event.get("participants", []) if isinstance(p, dict) and not p.get("rulerTermId")]
        authorities: list[dict[str, str]] = []
        for row in relation_rows:
            if row["relationType"] == "context":
                continue
            ruler = ruler_at(row["polityId"], event["year"])
            if ruler is None:
                raise ValueError(f"{event['id']}: no active ruler for {row['polityId']} in {event['year']}")
            authorities.append({"figureId": ruler["figureId"], "polityId": row["polityId"], "role": row["role"], "rulerTermId": ruler["id"]})
        event["participants"] = authorities + existing_people
        event["relatedFigureIds"] = unique(event.get("relatedFigureIds", []) + [row["figureId"] for row in authorities])
        frame_id = frames_by_year.get(event["year"])
        if not frame_id:
            raise ValueError(f"{event['id']}: no exact-year frame")
        represented = unique(active(event) + [row["polityId"] for row in relation_rows])
        for polity_id in represented:
            bind(frame_id, polity_id)
        focus = unique([row["polityId"] for row in relation_rows if row["relationType"] != "context"])
        event["mapViews"] = {"default": {"id": f"{event['id']}-map", "label": f"{event['nameZh']}（{event['year']}）", "year": event["year"], "frameId": frame_id, "focusPolityIds": focus, "representedPolityIds": represented}}

    managed_ids = {row[0] for row in PRESENCE_PERIODS} | {
        "xixia-song-1038-1227", "jindyn-song-1115-1234", "yuan-song-1271-1279",
    }
    presence_doc["periods"] = [row for row in presence_doc.get("periods", []) if row.get("id") not in managed_ids]
    for period_id, polity_id, start, end, event_id, label, basis in PRESENCE_PERIODS:
        presence_doc["periods"].append({"id": period_id, "polityId": polity_id, "timelinePeriodIds": [PERIOD], "startYear": start, "startSequenceInYear": 0, "endYear": end, "endSequenceInYear": 0, "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": label, "transitionEventId": event_id, "historicalBasis": basis})

    for frame_id, coll in geo_cache.items():
        save_geojson(FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name, coll)
    save("events_full.json", events); save("figures_full.json", figures); save("polities_full.json", polities)
    save("rulerships_full.json", rulers); save("territory_polity_bindings.json", bindings_doc); save("territorial_presence_periods.json", presence_doc)
    print(f"Completed {len(song_events)} Song events with {len(binding_rows)} total bindings.")


if __name__ == "__main__":
    main()
