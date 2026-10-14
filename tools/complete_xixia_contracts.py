#!/usr/bin/env python3
"""Complete Western Xia event, ruler, polity, and whole-map contracts.

The script consumes independently generated event-year frames.  It corrects
the pre-1038 name, keeps 1206's Mongol Empire distinct from the later Yuan
dynastic name, and gives the 1227 collapse separate 1226/1227 whole maps.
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


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for index, row in enumerate(rows):
        if row.get("id") == value["id"]:
            rows[index] = value
            return
    rows.append(value)


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    presence_doc = load("territorial_presence_periods.json")
    index = load("historical_territories_researched_index.json")
    by_event = {row["id"]: row for row in events}
    by_polity = {row["id"]: row for row in polities}
    rulers_by_id = {row["id"]: row for row in rulers}
    frames = {row["id"]: row for row in index["frames"]}

    for polity in [
        {
            "id": "tangut_li_regime", "nameZh": "李元昊政权", "nameEn": "Li Yuanhao Tangut regime",
            "startYear": 1032, "endYear": 1037, "capital": "兴庆府", "capitalCoords": [106.28, 38.47],
            "dynastyId": "xixia", "color": "#9B6B47",
            "note": "李元昊继位后至1038年称帝、国称大夏前的党项政权阶段。",
        },
        {
            "id": "tibetan_regimes", "nameZh": "吐蕃诸部", "nameEn": "Tibetan regimes",
            "startYear": 1060, "endYear": 1099, "capital": "青唐地区", "capitalCoords": [101.78, 36.62],
            "dynastyId": "xixia", "color": "#6A7A84",
            "note": "河湟、青唐地区的吐蕃诸部并非单一君主制国家；1060—1099年与西夏、北宋在河湟互动时以区域政治主体呈现。",
        },
    ]:
        upsert(polities, polity)
    by_polity = {row["id"]: row for row in polities}

    upsert(rulers, {
        "id": "ruler_tangut_li_yuanhao", "figureId": "figure_emperor_xixia_001", "polityId": "tangut_li_regime",
        "authorityType": "sovereign", "nameZh": "李元昊", "titleZh": "党项首领", "startYear": 1032, "endYear": 1037,
        "eraNames": [], "tags": ["党项", "建国前"],
        "shortDesc": "1038年称帝、国称大夏前，李元昊统领的党项政权阶段。", "achievements": ["主持创制西夏文"], "note": "",
    })
    rulers_by_id = {row["id"]: row for row in rulers}

    # A regular source-year map has full China/world geography.  The helper
    # supplements every event map with those continuously present polities
    # already declared by the project contract.
    def active_presence(event: dict[str, Any], year: int, sequence: int = 0) -> list[str]:
        point = (year, sequence)
        active: list[str] = []
        for period in presence_doc.get("periods", []):
            if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
                continue
            start = (period.get("startYear"), period.get("startSequenceInYear", 0))
            end = (period.get("endYear"), period.get("endSequenceInYear", 0))
            if not all(isinstance(value, int) for value in (*start, *end)):
                continue
            before_end = point <= end if period.get("endInclusive") else point < end
            if start <= point and before_end:
                active.append(period["polityId"])
        return unique(active)

    def people_for_terms(term_ids: list[str], roles: list[str] | None = None) -> list[dict[str, str]]:
        people: list[dict[str, str]] = []
        for index, term_id in enumerate(term_ids):
            term = rulers_by_id[term_id]
            item = {"polityId": term["polityId"], "role": (roles or ["当时统治者"] * len(term_ids))[index], "rulerTermId": term_id}
            if term.get("figureId"):
                item["figureId"] = term["figureId"]
            people.append(item)
        return people

    specs: dict[str, dict[str, Any]] = {
        "event_xixia_002": {
            "year": 1036, "endYear": 1038, "sequence": 0, "primary": "tangut_li_regime",
            "relations": [relation("tangut_li_regime", "primary", "主持文字创制的李元昊政权")],
            "participants": people_for_terms(["ruler_tangut_li_yuanhao"]),
            "change": ("no-territorial-change", "1036年创制文字属于建国前的行政文化建设，未造成可独立表示的稳定疆域变化。"),
            "default": ("西夏文创制（1036）", 1036, 0, "researched-431-1036-tangut-script", ["tangut_li_regime"]),
        },
        "event_xixia_001": {
            "year": 1038, "endYear": None, "sequence": 10, "primary": "xixia",
            "relations": [relation("xixia", "primary", "1038年称帝建国的西夏"), relation("tangut_li_regime", "target", "被西夏国号取代的李元昊政权阶段")],
            "participants": people_for_terms(["emperor_xixia_001"]),
            "change": ("requires-before-after", "1038年李元昊称帝、国称大夏，党项政权正式进入西夏国号阶段。"),
            "before": ("称帝建国之前", 1037, 0, "researched-429-1037-tangut-before-xixia", ["tangut_li_regime"]),
            "after": ("西夏建国之后", 1038, 10, "researched-202-1038", ["xixia"]),
        },
        "event_xixia_003": {
            "year": 1040, "endYear": None, "sequence": 10, "primary": "xixia",
            "relations": [relation("xixia", "primary", "三川口之战中的西夏"), relation("beisong", "opponent", "三川口之战中的北宋")],
            "participants": people_for_terms(["emperor_xixia_001", "emperor_beisong_004"], ["指挥西夏作战的西夏景宗", "三川口之战时的宋仁宗"]),
            "change": ("no-territorial-change", "三川口战败改变宋夏边防态势，但未在1040年形成可独立标示的稳定主权疆域转移。"),
            "default": ("三川口之战（1040）", 1040, 10, "researched-203-1040", ["xixia", "beisong"]),
        },
        "event_xixia_004": {
            "year": 1041, "endYear": 1042, "sequence": 10, "primary": "xixia",
            "relations": [relation("xixia", "primary", "好水川、定川寨战事中的西夏"), relation("beisong", "opponent", "好水川、定川寨战事中的北宋")],
            "participants": people_for_terms(["emperor_xixia_001", "emperor_beisong_004"], ["指挥西夏作战的西夏景宗", "战事期间的宋仁宗"]),
            "change": ("no-territorial-change", "1041—1042年的边境会战未形成可独立确认的稳定疆域转移。"),
            "default": ("好水川与定川寨之战（1041）", 1041, 10, "researched-204-1041", ["xixia", "beisong"]),
        },
        "event_xixia_005": {
            "year": 1044, "endYear": None, "sequence": 10, "primary": "xixia",
            "relations": [relation("xixia", "primary", "庆历和议中的西夏"), relation("beisong", "opponent", "庆历和议中的北宋")],
            "participants": people_for_terms(["emperor_xixia_001", "emperor_beisong_004"], ["缔约一方的西夏景宗", "缔约一方的宋仁宗"]),
            "change": ("no-territorial-change", "1044年庆历和议确立边境和平与岁赐关系，未造成明确的主权疆域改划。"),
            "default": ("庆历和议（1044）", 1044, 10, "researched-207-1044", ["xixia", "beisong"]),
        },
        "event_xixia_006": {
            "year": 1060, "endYear": 1099, "sequence": 0, "primary": "xixia",
            "relations": [relation("xixia", "primary", "争夺河湟影响力的西夏"), relation("beisong", "opponent", "介入河湟的北宋"), relation("tibetan_regimes", "opponent", "青唐地区的吐蕃诸部")],
            "participants": people_for_terms(["emperor_xixia_002", "emperor_xixia_003", "emperor_xixia_004"], ["1060—1067年西夏毅宗", "1067—1086年西夏惠宗", "1086—1099年西夏崇宗"]),
            "change": ("no-territorial-change", "青唐、河湟的长期军事外交角逐未在1060年单点形成可独立确认的稳定边界改划。"),
            "default": ("青唐吐蕃争夺（1060）", 1060, 0, "researched-208-1060", ["xixia", "beisong", "tibetan_regimes"]),
        },
        "event_xixia_007": {
            "year": 1100, "endYear": 1200, "sequence": 0, "primary": "xixia",
            "relations": [relation("xixia", "primary", "西夏文佛经与印刷文化的承载政权")],
            "participants": people_for_terms(["emperor_xixia_004"], ["文化发展初期的西夏崇宗"]),
            "change": ("no-territorial-change", "佛经翻译、刻印与黑水城文献保存属于文化史过程，未在1100年造成稳定疆域变化。"),
            "default": ("西夏文佛经与印刷文化（1100）", 1100, 0, "researched-214-1100", ["xixia"]),
        },
        "event_xixia_009": {
            "year": 1149, "endYear": 1170, "sequence": 0, "primary": "xixia",
            "relations": [relation("xixia", "primary", "仁宗治世与《天盛律令》的西夏")],
            "participants": people_for_terms(["emperor_xixia_005"], ["仁宗治世的西夏仁宗"]),
            "change": ("no-territorial-change", "法制与文教制度完善未在1149年造成稳定疆域变化。"),
            "default": ("《天盛律令》与仁宗治世（1149）", 1149, 0, "researched-228-1149", ["xixia"]),
        },
        "event_xixia_008": {
            "year": 1206, "endYear": 1226, "sequence": 10, "primary": "mongol_empire",
            "relations": [relation("mongol_empire", "primary", "1206年建国后多次征夏的蒙古帝国"), relation("xixia", "target", "在多次征伐中被削弱的西夏")],
            "participants": people_for_terms(["emperor_yuan_001", "emperor_xixia_007", "emperor_xixia_008", "emperor_xixia_009"], ["发动多次征夏的成吉思汗", "1206—1211年西夏襄宗", "1211—1223年西夏神宗", "1223—1226年西夏献宗"]),
            "change": ("no-territorial-change", "1206年起的多次征夏造成长期消耗与臣属关系变化；西夏的正式覆亡及疆域继承由1227年灭亡事件单独呈现。"),
            "default": ("蒙古多次征夏（1206）", 1206, 10, "researched-235-1206", ["mongol_empire", "xixia"]),
        },
        "event_xixia_010": {
            "year": 1227, "endYear": None, "sequence": 0, "primary": "mongol_empire",
            "relations": [relation("mongol_empire", "primary", "攻陷中兴府、继承西夏地区的蒙古帝国"), relation("xixia", "target", "1227年投降并覆亡的西夏")],
            "participants": people_for_terms(["emperor_yuan_001", "emperor_xixia_010"], ["最终征夏的成吉思汗", "1227年投降的西夏末帝"]),
            "change": ("requires-before-after", "1227年中兴府降、夏末帝被杀，西夏灭亡；其核心地区转入蒙古帝国控制。"),
            "before": ("西夏灭亡之前", 1226, 0, "researched-430-1226-xixia-before-fall", ["xixia", "mongol_empire"]),
            "after": ("西夏灭亡之后", 1227, 0, "researched-241-1227", ["mongol_empire"]),
        },
    }

    documents: dict[str, dict[str, Any]] = {}
    aliases = {
        "tangut_li_regime": {"李元昊政权", "Li Yuanhao Tangut regime"}, "xixia": {"西夏", "Western Xia"},
        "beisong": {"北宋", "Northern Song", "Southern Song"}, "liao": {"辽", "Liao Dynasty"},
        "tibetan_regimes": {"吐蕃", "Tibetans"}, "nansong": {"南宋", "Southern Song"},
        "jindyn": {"金", "Great Jin"}, "mongol_empire": {"蒙古帝国", "Mongol Empire"},
    }
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}

    def frame_features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in documents:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            documents[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return documents[frame_id]["features"]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        choices = aliases[polity_id] | {by_polity[polity_id]["nameZh"]}
        candidates = []
        for feature in frame_features(frame_id):
            props = feature.get("properties", {})
            if props.get("historicalContext") != "china":
                continue
            names = {str(props.get("id") or ""), str(props.get("nameZh") or ""), str(props.get("nameEn") or ""), str(props.get("sourceName") or "")}
            if names & choices:
                candidates.append(props)
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[row.get('id') for row in candidates]}")
        props = candidates[0]
        props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    for event_id, spec in specs.items():
        event = by_event[event_id]
        event["year"] = spec["year"]
        event["endYear"] = spec["endYear"]
        event["timelinePeriodId"] = "song"
        event["sequenceInYear"] = spec["sequence"]
        event["primaryPolityId"] = spec["primary"]
        event["polityRelations"] = spec["relations"]
        event["involvedPolityIds"] = [row["polityId"] for row in spec["relations"]]
        event["participants"] = spec["participants"]
        event["relatedFigureIds"] = unique(list(event.get("relatedFigureIds", [])) + [row["figureId"] for row in spec["participants"] if row.get("figureId")])
        mode, basis = spec["change"]
        event["territoryChange"] = {"mode": mode, "basisZh": basis}

        def view(view_id: str, label: str, year: int, sequence: int, frame_id: str, focus: list[str]) -> dict[str, Any]:
            represented = unique(active_presence(event, year, sequence) + focus)
            for polity_id in represented:
                bind(frame_id, polity_id)
            return {"id": view_id, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence, "frameId": frame_id, "focusPolityIds": focus, "representedPolityIds": represented}

        if mode == "requires-before-after":
            before = view(f"{event_id}-before", *spec["before"])
            after = view(f"{event_id}-after", *spec["after"])
            event["mapViews"] = {"default": after, "before": before, "after": after}
        else:
            default = view(f"{event_id}-map", *spec["default"])
            event["mapViews"] = {"default": default}

    # Ensure all existing figures receive the event backlink without inventing
    # a duplicate figure card for an authority term.
    related: dict[str, list[str]] = {}
    for event_id in specs:
        for person in by_event[event_id]["participants"]:
            if person.get("figureId"):
                related.setdefault(person["figureId"], []).append(event_id)
    for figure in figures:
        if figure.get("id") in related:
            figure["relatedEventIds"] = unique(list(figure.get("relatedEventIds", [])) + related[figure["id"]])

    compact = load("territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, document in documents.items():
        catalogue_ids = []
        for feature in document["features"]:
            feature["properties"]["catalogId"] = map_builder.canonical_key(feature)
            catalogue_id = feature["properties"]["catalogId"]
            catalogue[catalogue_id] = feature
            catalogue_ids.append(catalogue_id)
        if frame_id not in compact_frames:
            compact_frames[frame_id] = {
                "id": frame_id,
                "eventYears": frames[frame_id].get("eventYears", [frames[frame_id].get("snapshotYear")]),
                "catalogIds": [],
            }
            compact.setdefault("frames", []).append(compact_frames[frame_id])
        compact_frames[frame_id]["catalogIds"] = catalogue_ids
        path = FRAME_DIR / Path(frames[frame_id]["path"]).name
        path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"completed": sorted(specs), "count": len(specs), "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
