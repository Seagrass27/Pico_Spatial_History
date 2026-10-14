#!/usr/bin/env python3
"""Add the 660 fall of Baekje with complete political links and maps."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def add(rows: list[dict[str, Any]], row: dict[str, Any]) -> None:
    if row["id"] not in {item["id"] for item in rows}:
        rows.append(row)


def link(figures: list[dict[str, Any]], figure_id: str, event_id: str) -> None:
    row = next(item for item in figures if item["id"] == figure_id)
    row.setdefault("relatedEventIds", [])
    if event_id not in row["relatedEventIds"]:
        row["relatedEventIds"].append(event_id)


def view(view_id: str, label: str, frame_id: str, seq: int, focus: list[str], represented: list[str]) -> dict[str, Any]:
    return {"id": view_id, "label": label, "year": 660, "snapshotYear": 660,
            "snapshotSequenceInYear": seq, "frameId": frame_id,
            "focusPolityIds": focus, "representedPolityIds": represented}


def binding(index: dict[str, Any], frame_id: str, feature_id: str, polity_id: str) -> None:
    row = {"frameId": frame_id, "featureId": feature_id, "polityId": polity_id}
    if row not in index["bindings"]:
        index["bindings"].append(row)


def main() -> None:
    polities, figures, rulerships, events, bindings = [
        load(name) for name in ["polities_full.json", "figures_full.json", "rulerships_full.json", "events_full.json", "territory_polity_bindings.json"]
    ]
    add(polities, {
        "id": "baekje", "nameZh": "百济", "nameEn": "Baekje", "startYear": -18, "endYear": 660,
        "capital": "泗沘", "capitalCoords": [126.87, 36.28], "dynastyId": "tang", "color": "#917C65", "chgisRegions": [],
        "note": "朝鲜半岛西南部政权。660年唐罗联军攻克泗沘，百济覆亡；唐设熊津都督府，后由新罗逐步控制其故地。",
    })
    add(figures, {
        "id": "silla_muyeol", "dynastyId": "tang", "nameZh": "金春秋", "nameEn": "King Muyeol of Silla",
        "birthYear": 604, "deathYear": 661, "domain": "ruler", "tags": ["新罗", "唐罗联盟", "百济"],
        "shortBio": "新罗武烈王。与唐结盟，660年唐罗联军攻灭百济。",
        "achievements": ["缔结并推进唐罗联盟", "参与灭百济"], "relatedEventIds": ["event_tang_baekje_fall"],
    })
    add(figures, {
        "id": "baekje_uija", "dynastyId": "tang", "nameZh": "扶余义慈", "nameEn": "King Uija of Baekje",
        "birthYear": 599, "deathYear": 660, "domain": "ruler", "tags": ["百济", "唐罗联盟"],
        "shortBio": "百济末王。660年泗沘城陷落后被唐军俘获，百济政权终结。",
        "achievements": ["百济末期在位"], "relatedEventIds": ["event_tang_baekje_fall"],
    })
    add(rulerships, {
        "id": "ruler_silla_muyeol", "figureId": "silla_muyeol", "polityId": "silla", "authorityType": "sovereign",
        "nameZh": "金春秋", "titleZh": "新罗武烈王", "startYear": 654, "endYear": 661, "eraNames": [], "tags": ["新罗"],
        "shortDesc": "660年唐罗联军灭百济时的新罗国王。", "achievements": [], "note": "661年由文武王继位。",
    })
    add(rulerships, {
        "id": "ruler_baekje_uija", "figureId": "baekje_uija", "polityId": "baekje", "authorityType": "sovereign",
        "nameZh": "扶余义慈", "titleZh": "百济义慈王", "startYear": 641, "endYear": 660, "eraNames": [], "tags": ["百济"],
        "shortDesc": "660年百济覆亡时的国王。", "achievements": [], "note": "泗沘城失守后被俘。",
    })
    add(events, {
        "id": "event_tang_baekje_fall", "nameZh": "唐罗联军灭百济", "dynastyId": "tang", "timelinePeriodId": "tang",
        "year": 660, "endYear": None, "sequenceInYear": 10, "type": "military", "importance": 4,
        "location": "泗沘、百济", "locationCoords": [126.87, 36.28],
        "shortDesc": "唐罗联军攻克泗沘，百济义慈王被俘；唐置熊津都督府，战后控制仍与新罗相关。",
        "detail": "显庆五年，苏定方率唐军与新罗联军攻克百济都城泗沘，义慈王被俘，百济覆亡。唐随后设置熊津都督府；但唐、新罗对原百济地区的控制并非立即稳定，地图以“熊津都督府（名义控制）”明确标注战后状态，并保留新罗独立范围。",
        "relatedEventIds": ["event_tang_goguryeo_fall"],
        "relatedFigureIds": ["figure_emperor_tang_003", "tang_sudingfang", "silla_muyeol", "baekje_uija"],
        "tags": ["百济", "唐罗联盟", "熊津都督府"], "primaryPolityId": "tang",
        "polityRelations": [
            {"polityId": "tang", "relationType": "primary", "role": "设置熊津都督府的唐朝"},
            {"polityId": "silla", "relationType": "ally", "role": "参与攻百济的新罗盟军"},
            {"polityId": "baekje", "relationType": "target", "role": "660年覆亡的百济"},
        ],
        "involvedPolityIds": ["tang", "silla", "baekje"],
        "participants": [
            {"figureId": "figure_emperor_tang_003", "polityId": "tang", "rulerTermId": "emperor_tang_003", "role": "唐高宗"},
            {"figureId": "tang_sudingfang", "polityId": "tang", "role": "唐军统帅"},
            {"figureId": "silla_muyeol", "polityId": "silla", "rulerTermId": "ruler_silla_muyeol", "role": "新罗盟军统治者"},
            {"figureId": "baekje_uija", "polityId": "baekje", "rulerTermId": "ruler_baekje_uija", "role": "百济末王"},
        ],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "660年百济覆亡，唐置熊津都督府；后图以同年来源几何作名义控制标注并保留新罗。"},
        "mapViews": {
            "default": view("event_tang_baekje_fall-after", "百济覆亡后：熊津都督府名义控制", "researched-543-660-after-baekje", 10, ["tang", "silla"], ["tang", "silla"]),
            "before": view("event_tang_baekje_fall-before", "唐罗联军灭百济之前", "researched-542-660-before-baekje", 0, ["tang", "silla", "baekje"], ["tang", "silla", "baekje"]),
            "after": view("event_tang_baekje_fall-after", "百济覆亡后：熊津都督府名义控制", "researched-543-660-after-baekje", 10, ["tang", "silla"], ["tang", "silla"]),
        },
    })
    # A first draft linked the 660 campaign to 文武王, who only succeeded in
    # 661.  Keep reruns corrective as well as idempotent.
    baekje_event = next(item for item in events if item["id"] == "event_tang_baekje_fall")
    baekje_event["relatedFigureIds"] = [
        "silla_muyeol" if value == "silla_munmu" else value
        for value in baekje_event["relatedFigureIds"]
    ]
    for participant in baekje_event["participants"]:
        if participant.get("figureId") == "silla_munmu":
            participant["figureId"] = "silla_muyeol"
            participant["rulerTermId"] = "ruler_silla_muyeol"
    for figure in figures:
        if figure.get("id") == "silla_munmu" and isinstance(figure.get("relatedEventIds"), list):
            figure["relatedEventIds"] = [value for value in figure["relatedEventIds"] if value != "event_tang_baekje_fall"]
    for figure_id in ["figure_emperor_tang_003", "tang_sudingfang", "silla_muyeol"]:
        link(figures, figure_id, "event_tang_baekje_fall")
    for row in [
        ("researched-542-660-before-baekje", "cliopatria-2842", "tang"),
        ("researched-542-660-before-baekje", "cliopatria-2387", "silla"),
        ("researched-542-660-before-baekje", "transition-baekje-660-before", "baekje"),
        ("researched-543-660-after-baekje", "cliopatria-2842", "tang"),
        ("researched-543-660-after-baekje", "transition-tang-ungjin-660-after", "tang"),
        ("researched-543-660-after-baekje", "cliopatria-2387", "silla"),
    ]:
        binding(bindings, *row)
    polities.sort(key=lambda row: (row.get("startYear", 0), row["id"]))
    figures.sort(key=lambda row: row["id"])
    rulerships.sort(key=lambda row: (row.get("startYear", 0), row["id"]))
    events.sort(key=lambda row: (row.get("year", 0), row.get("sequenceInYear", 0), row["id"]))
    bindings["bindings"].sort(key=lambda row: (row["frameId"], row["polityId"], row["featureId"]))
    save("polities_full.json", polities)
    save("figures_full.json", figures)
    save("rulerships_full.json", rulerships)
    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings)


if __name__ == "__main__":
    main()
