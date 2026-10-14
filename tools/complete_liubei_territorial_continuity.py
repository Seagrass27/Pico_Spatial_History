#!/usr/bin/env python3
"""Add Liu Bei's missing territorial-transition events and map contracts.

Run after ``curate_late_han_actor_maps.py`` because this migration resolves
the canonical bindings for its reviewed Liu Bei / Liu Zhang overlays.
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


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for row in rows:
        if row.get("id") == value["id"]:
            row.update(value)
            return
    rows.append(value)


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def main() -> None:
    events: list[dict[str, Any]] = load("events_full.json")
    figures: list[dict[str, Any]] = load("figures_full.json")
    polities: list[dict[str, Any]] = load("polities_full.json")
    rulers: list[dict[str, Any]] = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    index = load("historical_territories_researched_index.json")
    frames = {frame["id"]: frame for frame in index["frames"]}
    event_by_id = {event["id"]: event for event in events}
    rulers_by_id = {ruler["id"]: ruler for ruler in rulers}

    upsert(polities, {
        "id": "yizhou_liu_zhang_regime",
        "nameZh": "刘璋益州政权",
        "nameEn": "Liu Zhang's Yizhou regime",
        "startYear": 194,
        "endYear": 214,
        "capital": "成都",
        "dynastyId": "han",
        "note": "刘璋据益州的地方军政政权；214年成都降于刘备后终结。",
    })
    upsert(figures, {
        "id": "han_liuzhang_yizhou",
        "dynastyId": "han",
        "nameZh": "刘璋",
        "nameEn": "Liu Zhang",
        "birthYear": None,
        "deathYear": 219,
        "domain": "ruler",
        "tags": ["益州牧", "成都", "刘备入蜀"],
        "shortBio": "东汉末年益州牧。214年成都降于刘备，益州由刘备集团接收。",
        "achievements": ["据守益州二十年", "接纳刘备入蜀讨张鲁"],
        "relatedEventIds": [],
    })
    upsert(rulers, {
        "id": "ruler_yizhou_liuzhang",
        "figureId": "han_liuzhang_yizhou",
        "polityId": "yizhou_liu_zhang_regime",
        "authorityType": "leader",
        "nameZh": "刘璋",
        "titleZh": "益州牧、益州军政领袖",
        "startYear": 194,
        "endYear": 214,
        "eraNames": [],
        "tags": ["益州", "成都"],
        "shortDesc": "东汉末年据益州的地方军政领袖。",
        "achievements": ["据守益州", "控制成都及巴蜀核心"],
        "note": "214年向刘备降附；该任期只覆盖其实际掌握益州的阶段。",
    })
    rulers_by_id = {ruler["id"]: ruler for ruler in rulers}

    def participant(ruler_id: str, role: str) -> dict[str, str]:
        ruler = rulers_by_id[ruler_id]
        return {
            "figureId": ruler["figureId"],
            "polityId": ruler["polityId"],
            "role": role,
            "rulerTermId": ruler_id,
        }

    added_events = [
        {
            "id": "event_donghan_025",
            "nameZh": "刘备收取荆南四郡，治公安",
            "dynastyId": "han",
            "year": 209,
            "endYear": None,
            "type": "political",
            "importance": 5,
            "location": "公安、荆南",
            "locationCoords": [112.23, 30.06],
            "shortDesc": "赤壁后刘备收取荆南四郡，刘琦卒后治公安，形成持续的区域政权基础。",
            "detail": "赤壁战后，刘备表刘琦为荆州刺史并南征武陵、长沙、桂阳、零陵四郡；四郡太守相继降附。刘琦死后，群下推刘备为荆州牧，治公安。这一阶段标志刘备集团从新野驻军和流动作战力量，转为拥有可持续行政与军政基础的区域势力。",
            "relatedFigureIds": ["shu_liubei", "wu_sunquan"],
            "tags": ["荆南", "公安", "政权基础"],
            "timelinePeriodId": "han",
            "primaryPolityId": "liubei_regime",
            "involvedPolityIds": ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
            "polityRelations": [
                relation("liubei_regime", "primary", "刘备势力"),
                relation("sun_wu_regime", "ally", "孙权江东势力"),
                relation("cao_cao_regime", "context", "曹操势力"),
                relation("donghan", "context", "东汉朝廷"),
            ],
            "participants": [
                participant("ruler_liubei_regime", "荆州牧、收取荆南主导者"),
                participant("ruler_sunwu_sunquan", "盟友、江东领袖"),
            ],
            "mapViews": {
                "default": {
                    "id": "event_donghan_025-map",
                    "label": "刘备收取荆南、治公安",
                    "year": 209,
                    "frameId": "researched-342-209-liubei-jingnan",
                    "focusPolityIds": ["liubei_regime", "sun_wu_regime"],
                    "representedPolityIds": ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
                }
            },
            "sequenceInYear": 0,
        },
        {
            "id": "event_donghan_026",
            "nameZh": "刘备夺取益州",
            "dynastyId": "han",
            "year": 214,
            "endYear": None,
            "type": "military",
            "importance": 5,
            "location": "成都",
            "locationCoords": [104.06, 30.67],
            "shortDesc": "刘璋降于成都，刘备据益州，蜀地成为其最重要的统治基础。",
            "detail": "刘备入蜀后与刘璋决裂，建安十九年围成都。刘璋降附，刘备接收益州的行政、财赋和兵源。益州的取得使刘备集团拥有稳定后方，并直接改变其后与曹操、孙权争衡的空间格局；同年尚未取得汉中，地图不得把汉中倒灌为既有疆域。",
            "relatedFigureIds": ["shu_liubei", "han_liuzhang_yizhou"],
            "tags": ["益州", "成都", "刘璋降附"],
            "timelinePeriodId": "han",
            "primaryPolityId": "liubei_regime",
            "involvedPolityIds": ["liubei_regime", "yizhou_liu_zhang_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
            "polityRelations": [
                relation("liubei_regime", "primary", "刘备势力"),
                relation("yizhou_liu_zhang_regime", "target", "刘璋益州政权"),
                relation("sun_wu_regime", "context", "孙权江东势力"),
                relation("cao_cao_regime", "context", "曹操势力"),
                relation("donghan", "context", "东汉朝廷"),
            ],
            "participants": [
                participant("ruler_liubei_regime", "攻取益州的军政主导者"),
                participant("ruler_yizhou_liuzhang", "益州牧、降附者"),
            ],
            "mapViews": {
                "default": {
                    "id": "event_donghan_026-map",
                    "label": "刘备夺取益州",
                    "year": 214,
                    "frameId": "researched-343-214-liubei-yizhou",
                    "focusPolityIds": ["liubei_regime", "yizhou_liu_zhang_regime"],
                    "representedPolityIds": ["liubei_regime", "yizhou_liu_zhang_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
                }
            },
            "sequenceInYear": 0,
        },
        {
            "id": "event_donghan_027",
            "nameZh": "孙刘湘水划界",
            "dynastyId": "han",
            "year": 215,
            "endYear": None,
            "type": "diplomacy",
            "importance": 5,
            "location": "荆州、湘水流域",
            "locationCoords": [112.94, 28.23],
            "shortDesc": "孙权与刘备以湘水为界分定荆州，刘备保有益州及荆州西部。",
            "detail": "刘备取得益州后，孙权要求返还荆州，双方一度对峙。215年议和，以湘水为界，江夏、长沙、桂阳归孙权，南郡、零陵、武陵等归刘备。此项分界决定了刘备势力在217年前的稳定疆域：有益州与荆州西部，但汉中仍属曹操势力。",
            "relatedFigureIds": ["shu_liubei", "wu_sunquan"],
            "tags": ["湘水", "荆州", "孙刘关系"],
            "timelinePeriodId": "han",
            "primaryPolityId": "liubei_regime",
            "involvedPolityIds": ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
            "polityRelations": [
                relation("liubei_regime", "primary", "刘备势力"),
                relation("sun_wu_regime", "opponent", "孙权江东势力"),
                relation("cao_cao_regime", "context", "曹操势力"),
                relation("donghan", "context", "东汉朝廷"),
            ],
            "participants": [
                participant("ruler_liubei_regime", "刘备势力领袖、议和一方"),
                participant("ruler_sunwu_sunquan", "孙权江东势力领袖、议和一方"),
            ],
            "mapViews": {
                "default": {
                    "id": "event_donghan_027-map",
                    "label": "湘水划界后的荆益格局",
                    "year": 215,
                    "frameId": "researched-344-215-xiang-river",
                    "focusPolityIds": ["liubei_regime", "sun_wu_regime"],
                    "representedPolityIds": ["liubei_regime", "sun_wu_regime", "cao_cao_regime", "donghan"],
                }
            },
            "sequenceInYear": 0,
        },
        {
            "id": "event_donghan_028",
            "nameZh": "刘备进军汉中",
            "dynastyId": "han",
            "year": 217,
            "endYear": 219,
            "type": "military",
            "importance": 5,
            "location": "汉中",
            "locationCoords": [107.02, 33.07],
            "shortDesc": "刘备自益州北进汉中，与曹操势力争夺蜀地北部门户。",
            "detail": "建安二十二年起，刘备以益州为后方进军汉中。汉中是蜀地北向的战略门户，此时仍由曹操势力控制；地图应显示刘备既有的益州与荆州西部控制区，并把汉中表示为战场/目标，而非预先并入刘备疆域。219年定军山战后，汉中才转为刘备实际控制。",
            "relatedFigureIds": ["shu_liubei", "han_caocao"],
            "tags": ["汉中", "蜀地北门", "刘曹争夺"],
            "timelinePeriodId": "han",
            "primaryPolityId": "liubei_regime",
            "involvedPolityIds": ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
            "polityRelations": [
                relation("liubei_regime", "primary", "刘备势力"),
                relation("cao_cao_regime", "opponent", "曹操势力"),
                relation("sun_wu_regime", "context", "孙权江东势力"),
                relation("donghan", "context", "东汉朝廷"),
            ],
            "participants": [
                participant("ruler_liubei_regime", "进军汉中的军政主导者"),
                participant("ruler_cao_cao_regime_caocao", "汉中防务的最高决策者"),
            ],
            "mapViews": {
                "default": {
                    "id": "event_donghan_028-map",
                    "label": "刘备进军汉中",
                    "year": 217,
                    "frameId": "researched-054-217",
                    "focusPolityIds": ["liubei_regime", "cao_cao_regime"],
                    "representedPolityIds": ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
                }
            },
            "sequenceInYear": 10,
        },
        {
            "id": "event_donghan_029",
            "nameZh": "刘备夺取汉中，自称汉中王",
            "dynastyId": "han",
            "year": 219,
            "endYear": None,
            "type": "military",
            "importance": 5,
            "location": "定军山、汉中",
            "locationCoords": [106.27, 32.31],
            "shortDesc": "定军山之战后曹操退守关中，刘备取得汉中并自称汉中王。",
            "detail": "219年刘备军在定军山击败夏侯渊，曹操亲至汉中后仍不能挽回局势，最终退回关中。刘备取得汉中并自称汉中王，益州、汉中与荆州西部构成其称帝前的主要空间基础。此时的地图应将汉中从曹操势力控制区转入刘备势力控制区。",
            "relatedFigureIds": ["shu_liubei", "han_caocao"],
            "tags": ["定军山", "汉中王", "汉中"],
            "timelinePeriodId": "han",
            "primaryPolityId": "liubei_regime",
            "involvedPolityIds": ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
            "polityRelations": [
                relation("liubei_regime", "primary", "刘备势力"),
                relation("cao_cao_regime", "opponent", "曹操势力"),
                relation("sun_wu_regime", "context", "孙权江东势力"),
                relation("donghan", "context", "东汉朝廷"),
            ],
            "participants": [
                participant("ruler_liubei_regime", "汉中王、夺取汉中主导者"),
                participant("ruler_cao_cao_regime_caocao", "曹操势力最高决策者"),
            ],
            "mapViews": {
                "default": {
                    "id": "event_donghan_029-map",
                    "label": "刘备夺取汉中",
                    "year": 219,
                    "frameId": "researched-345-219-hanzhong",
                    "focusPolityIds": ["liubei_regime", "cao_cao_regime"],
                    "representedPolityIds": ["liubei_regime", "cao_cao_regime", "sun_wu_regime", "donghan"],
                }
            },
            "sequenceInYear": 0,
        },
    ]
    for event in added_events:
        upsert(events, event)

    # Events that are not directly about Liu Bei still open maps during a
    # phase in which his regional polity is continuously present.
    for event_id in ("event_donghan_020", "event_caowei_003", "event_donghan_021", "event_caowei_004", "event_caowei_005"):
        event = event_by_id[event_id]
        default = event.setdefault("mapViews", {}).setdefault("default", {})
        rendered = list(default.get("representedPolityIds", default.get("focusPolityIds", [])))
        if "liubei_regime" not in rendered:
            rendered.append("liubei_regime")
        default["representedPolityIds"] = rendered

    # Canonical map bindings for all directly represented entities in this
    # migration.  Source layers remain unchanged; only their app-polity
    # identity and legend target are declared here.
    binding_rows: list[dict[str, str]] = bindings_doc.setdefault("bindings", [])
    known_binding = {(row.get("frameId"), row.get("featureId"), row.get("polityId")) for row in binding_rows}
    known_frame_polity = {(row.get("frameId"), row.get("polityId")) for row in binding_rows}
    source_hints = {
        "liubei_regime": [
            "curated-liubei-xinye-201", "curated-liubei-xinye-207", "curated-liubei-changban-retreat-208",
            "curated-liubei-xiakou-chibi-208", "curated-liubei-jingnan-gongan-209",
            "curated-liubei-jingnan-gongan-210", "curated-liubei-yizhou-jingnan-214",
            "curated-liubei-yizhou-west-jingzhou-215", "curated-liubei-yizhou-west-jingzhou-217",
            "curated-liubei-yizhou-hanzhong-jingzhou-219", "transition-shu-han-220",
        ],
        "yizhou_liu_zhang_regime": ["curated-liuzhang-chengdu-surrender-214"],
    }
    source_names = {
        "donghan": {"Han Dynasty"},
        "cao_cao_regime": {"Cao Cao"},
        "sun_wu_regime": {"Eastern Wu"},
    }

    event_map_pairs = {
        (view["frameId"], polity_id)
        for event in events
        for view in [event.get("mapViews", {}).get("default", {})]
        if isinstance(view, dict) and isinstance(view.get("frameId"), str)
        for polity_id in view.get("representedPolityIds", [])
        if polity_id in {"liubei_regime", "yizhou_liu_zhang_regime", "donghan", "cao_cao_regime", "sun_wu_regime"}
    }
    for frame_id, polity_id in sorted(event_map_pairs):
        if (frame_id, polity_id) in known_frame_polity:
            continue
        frame = frames.get(frame_id)
        if not frame:
            raise ValueError(f"unknown frame {frame_id}")
        collection = json.loads((FRAME_DIR / Path(frame["path"]).name).read_text(encoding="utf-8"))
        feature_id: str | None = None
        for feature in collection.get("features", []):
            props = feature.get("properties", {})
            if props.get("id") in source_hints.get(polity_id, []):
                feature_id = props["id"]
                break
            if props.get("sourceName") in source_names.get(polity_id, set()):
                feature_id = props["id"]
                break
        if feature_id is None:
            raise ValueError(f"{frame_id}: no reviewed geometry for {polity_id}")
        key = (frame_id, feature_id, polity_id)
        if key not in known_binding:
            binding_rows.append({"frameId": frame_id, "featureId": feature_id, "polityId": polity_id})
            known_binding.add(key)
            known_frame_polity.add((frame_id, polity_id))

    scope_ids = {event["id"] for event in events if event["id"].startswith("event_donghan_0") and 201 <= event.get("year", 0) <= 220}
    figure_by_id = {figure["id"]: figure for figure in figures}
    for figure in figures:
        related = [event_id for event_id in figure.get("relatedEventIds", []) if event_id not in scope_ids]
        related.extend(
            event["id"] for event in events
            if event["id"] in scope_ids and figure["id"] in event.get("relatedFigureIds", [])
        )
        figure["relatedEventIds"] = list(dict.fromkeys(related))

    events.sort(key=lambda event: (event["year"], event.get("sequenceInYear", 0), event["id"]))
    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    print(json.dumps({
        "addedOrUpdatedEvents": [event["id"] for event in added_events],
        "eventCount": len(events),
        "bindingCount": len(binding_rows),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
