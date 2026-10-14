#!/usr/bin/env python3
"""Add the 668 fall of Goguryeo with a disclosed Andong map state."""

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


def add_event(figure_rows: list[dict[str, Any]], figure_id: str, event_id: str) -> None:
    row = next(item for item in figure_rows if item["id"] == figure_id)
    row.setdefault("relatedEventIds", [])
    if event_id not in row["relatedEventIds"]:
        row["relatedEventIds"].append(event_id)


def map_view(view_id: str, label: str, frame: str, seq: int, focus: list[str], represented: list[str]) -> dict[str, Any]:
    return {"id": view_id, "label": label, "year": 668, "snapshotYear": 668,
            "snapshotSequenceInYear": seq, "frameId": frame,
            "focusPolityIds": focus, "representedPolityIds": represented}


def bind(index: dict[str, Any], frame: str, feature: str, polity: str) -> None:
    row = {"frameId": frame, "featureId": feature, "polityId": polity}
    if row not in index["bindings"]:
        index["bindings"].append(row)


def main() -> None:
    polities = load("polities_full.json")
    figures = load("figures_full.json")
    rulerships = load("rulerships_full.json")
    events = load("events_full.json")
    bindings = load("territory_polity_bindings.json")

    add(polities, {
        "id": "silla", "nameZh": "新罗", "nameEn": "Silla", "startYear": 57, "endYear": 935,
        "capital": "金城（庆州）", "capitalCoords": [129.22, 35.86], "dynastyId": "tang", "color": "#7D8B62", "chgisRegions": [],
        "note": "朝鲜半岛东南部政权；7世纪与唐联合灭百济、高句丽，后与唐争夺战后秩序。",
    })
    add(figures, {
        "id": "silla_munmu", "dynastyId": "tang", "nameZh": "金法敏", "nameEn": "King Munmu of Silla",
        "birthYear": 626, "deathYear": 681, "domain": "ruler", "tags": ["新罗", "唐罗联盟", "高句丽"],
        "shortBio": "新罗文武王。与唐联合灭高句丽，随后在唐罗战争中巩固新罗对半岛南部的控制。",
        "achievements": ["参与唐罗联盟灭高句丽", "巩固统一新罗"], "relatedEventIds": ["event_tang_goguryeo_fall"],
    })
    add(rulerships, {
        "id": "ruler_silla_munmu", "figureId": "silla_munmu", "polityId": "silla", "authorityType": "sovereign",
        "nameZh": "金法敏", "titleZh": "新罗文武王", "startYear": 661, "endYear": 681, "eraNames": [], "tags": ["新罗"],
        "shortDesc": "唐罗联盟攻灭高句丽时期的新罗国王。", "achievements": [], "note": "668年后与唐的战后秩序冲突不应被倒灌为668年前既成疆界。",
    })
    add(events, {
        "id": "event_tang_goguryeo_fall", "nameZh": "唐罗联军灭高句丽", "dynastyId": "tang", "timelinePeriodId": "tang",
        "year": 668, "endYear": None, "sequenceInYear": 10, "type": "military", "importance": 5,
        "location": "平壤、辽东", "locationCoords": [125.75, 39.02],
        "shortDesc": "李勣攻克平壤，宝藏王被俘，高句丽覆亡；唐置安东都护府，新罗仍为战后重要盟友与竞争者。",
        "detail": "总章元年，唐军在李勣统率下攻克平壤，高句丽宝藏王被俘，高句丽政权终结。唐在其故地设置安东都护府；但唐与新罗随即围绕战后安排发生冲突。后图因此明确标示“安东都护府（名义控制）”，而不将其冒充为稳定、无争议的唐内地边界。",
        "relatedEventIds": ["event_tang_goguryeo_campaign"],
        "relatedFigureIds": ["figure_emperor_tang_003", "tang_liji", "goguryeo_bojang", "silla_munmu"],
        "tags": ["高句丽", "平壤", "安东都护府", "唐罗联盟"], "primaryPolityId": "tang",
        "polityRelations": [
            {"polityId": "tang", "relationType": "primary", "role": "设置安东都护府的唐朝"},
            {"polityId": "goguryeo", "relationType": "target", "role": "668年覆亡的高句丽"},
            {"polityId": "silla", "relationType": "ally", "role": "参与灭高句丽的新罗盟军"},
        ],
        "involvedPolityIds": ["tang", "goguryeo", "silla"],
        "participants": [
            {"figureId": "figure_emperor_tang_003", "polityId": "tang", "rulerTermId": "emperor_tang_003", "role": "唐高宗"},
            {"figureId": "tang_liji", "polityId": "tang", "role": "唐军统帅"},
            {"figureId": "goguryeo_bojang", "polityId": "goguryeo", "rulerTermId": "ruler_goguryeo_bojang", "role": "高句丽末王"},
            {"figureId": "silla_munmu", "polityId": "silla", "rulerTermId": "ruler_silla_munmu", "role": "新罗国王、盟军统治者"},
        ],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "668年高句丽覆亡，唐设置安东都护府；战后地图以同年来源几何作名义控制标注，且保留新罗独立范围。"},
        "mapViews": {
            "default": map_view("event_tang_goguryeo_fall-after", "高句丽覆亡后：安东都护府名义控制", "researched-541-668-after-goguryeo", 10, ["tang", "silla"], ["tang", "silla"]),
            "before": map_view("event_tang_goguryeo_fall-before", "唐罗联军灭高句丽之前", "researched-540-668-before-goguryeo", 0, ["tang", "goguryeo", "silla"], ["tang", "goguryeo", "silla"]),
            "after": map_view("event_tang_goguryeo_fall-after", "高句丽覆亡后：安东都护府名义控制", "researched-541-668-after-goguryeo", 10, ["tang", "silla"], ["tang", "silla"]),
        },
    })
    for figure_id in ["figure_emperor_tang_003", "tang_liji", "goguryeo_bojang"]:
        add_event(figures, figure_id, "event_tang_goguryeo_fall")
    for row in [
        ("researched-540-668-before-goguryeo", "cliopatria-2889", "tang"),
        ("researched-540-668-before-goguryeo", "transition-goguryeo-668-before", "goguryeo"),
        ("researched-540-668-before-goguryeo", "cliopatria-2900", "silla"),
        ("researched-541-668-after-goguryeo", "cliopatria-2889", "tang"),
        ("researched-541-668-after-goguryeo", "transition-tang-andong-668-after", "tang"),
        ("researched-541-668-after-goguryeo", "cliopatria-2900", "silla"),
    ]:
        bind(bindings, *row)
    polities.sort(key=lambda item: (item.get("startYear", 0), item["id"]))
    figures.sort(key=lambda item: item["id"])
    rulerships.sort(key=lambda item: (item.get("startYear", 0), item["id"]))
    events.sort(key=lambda item: (item.get("year", 0), item.get("sequenceInYear", 0), item["id"]))
    bindings["bindings"].sort(key=lambda item: (item["frameId"], item["polityId"], item["featureId"]))
    save("polities_full.json", polities)
    save("figures_full.json", figures)
    save("rulerships_full.json", rulerships)
    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings)


if __name__ == "__main__":
    main()
