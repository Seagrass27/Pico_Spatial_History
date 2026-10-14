#!/usr/bin/env python3
"""Add the source-reviewed 370 and 376 Former Qin conquest events."""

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


def view(key: str, label: str, frame: str, seq: int, focus: list[str], represented: list[str]) -> dict[str, Any]:
    year = 370 if "370" in frame else 376
    return {"id": key, "label": label, "year": year, "snapshotYear": year,
            "snapshotSequenceInYear": seq, "frameId": frame,
            "focusPolityIds": focus, "representedPolityIds": represented}


def bind(index: dict[str, Any], frame_id: str, polity_id: str, feature_id: str) -> None:
    row = {"frameId": frame_id, "featureId": feature_id, "polityId": polity_id}
    if row not in index["bindings"]:
        index["bindings"].append(row)


def append_event_to_figure(figures: list[dict[str, Any]], figure_id: str, event_id: str) -> None:
    row = next(item for item in figures if item["id"] == figure_id)
    row.setdefault("relatedEventIds", [])
    if event_id not in row["relatedEventIds"]:
        row["relatedEventIds"].append(event_id)


def main() -> None:
    figures = load("figures_full.json")
    rulerships = load("rulerships_full.json")
    events = load("events_full.json")
    bindings = load("territory_polity_bindings.json")

    add(figures, {
        "id": "jin_murongwei", "dynastyId": "jin", "nameZh": "慕容暐", "nameEn": "Murong Wei",
        "birthYear": 350, "deathYear": 384, "domain": "ruler", "tags": ["前燕", "王猛"],
        "shortBio": "前燕末主。370年王猛攻邺，前燕覆亡；后被迁至关中，384年在前秦崩解的变乱中遇害。",
        "achievements": ["前燕末期在位"], "relatedEventIds": ["event_former_qin_former_yan_fall"],
    })
    add(figures, {
        "id": "jin_zhang_tianxi", "dynastyId": "jin", "nameZh": "张天锡", "nameEn": "Zhang Tianxi",
        "birthYear": 346, "deathYear": 406, "domain": "ruler", "tags": ["前凉", "河西"],
        "shortBio": "前凉末主。376年在前秦大军压境下出降，前凉灭亡；淝水之战后逃回东晋。",
        "achievements": ["前凉末期统治河西"], "relatedEventIds": ["event_former_qin_former_liang_fall"],
    })
    add(rulerships, {
        "id": "ruler_former_yan_murong_wei", "figureId": "jin_murongwei", "polityId": "former_yan",
        "authorityType": "sovereign", "nameZh": "慕容暐", "titleZh": "前燕皇帝", "startYear": 360, "endYear": 370,
        "eraNames": ["建熙"], "tags": ["前燕"], "shortDesc": "370年前燕覆亡时的君主。", "achievements": [], "note": "前燕灭亡后被迁往关中。",
    })
    add(rulerships, {
        "id": "ruler_former_liang_zhang_tianxi", "figureId": "jin_zhang_tianxi", "polityId": "former_liang",
        "authorityType": "sovereign", "nameZh": "张天锡", "titleZh": "前凉君主", "startYear": 363, "endYear": 376,
        "eraNames": ["太清", "太始"], "tags": ["前凉"], "shortDesc": "376年投降前秦的前凉末主。", "achievements": [], "note": "前凉虽与东晋保持名义关系，实际为河西割据政权。",
    })

    add(events, {
        "id": "event_former_qin_former_yan_fall", "nameZh": "前秦灭前燕", "dynastyId": "jin", "timelinePeriodId": "eastern_jin_sixteen_kingdoms",
        "year": 370, "endYear": None, "sequenceInYear": 10, "type": "military", "importance": 5,
        "location": "邺城、关东", "locationCoords": [114.48, 36.62],
        "shortDesc": "王猛东伐攻克邺城，前燕覆亡，前秦势力进入关东。",
        "detail": "太和五年，前秦以王猛为统帅东伐，攻克前燕都城邺。前燕灭亡后，前秦控制关东大部，成为北方最强政权。这一扩张为其376年灭前凉、383年南伐东晋奠定基础。",
        "relatedEventIds": ["event_former_qin_former_liang_fall", "event_dongjin_008"],
        "relatedFigureIds": ["jin_fujian", "jin_murongwei"], "tags": ["前秦", "前燕", "王猛"],
        "primaryPolityId": "former_qin",
        "polityRelations": [
            {"polityId": "former_qin", "relationType": "primary", "role": "王猛东伐的前秦"},
            {"polityId": "former_yan", "relationType": "target", "role": "370年覆亡的前燕"},
        ],
        "involvedPolityIds": ["former_qin", "former_yan"],
        "participants": [
            {"figureId": "jin_fujian", "polityId": "former_qin", "rulerTermId": "ruler_former_qin_fu_jian_ii", "role": "前秦天王"},
            {"figureId": "jin_murongwei", "polityId": "former_yan", "rulerTermId": "ruler_former_yan_murong_wei", "role": "前燕末主"},
        ],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "370年前燕覆亡，其控制区域转入前秦；采用同年战前、战后完整地图。"},
        "mapViews": {
            "default": view("event_former_qin_former_yan_fall-after", "前秦灭前燕之后", "researched-537-370-after-former-yan", 10, ["former_qin"], ["former_qin"]),
            "before": view("event_former_qin_former_yan_fall-before", "前秦灭前燕之前", "researched-536-370-before-former-yan", 0, ["former_qin", "former_yan"], ["former_qin", "former_yan"]),
            "after": view("event_former_qin_former_yan_fall-after", "前秦灭前燕之后", "researched-537-370-after-former-yan", 10, ["former_qin"], ["former_qin"]),
        },
    })
    add(events, {
        "id": "event_former_qin_former_liang_fall", "nameZh": "前秦灭前凉，统一北方主要政权", "dynastyId": "jin", "timelinePeriodId": "eastern_jin_sixteen_kingdoms",
        "year": 376, "endYear": None, "sequenceInYear": 10, "type": "military", "importance": 5,
        "location": "姑臧、河西", "locationCoords": [102.64, 37.93],
        "shortDesc": "张天锡降前秦，河西前凉覆亡；同年北方主要割据政权相继被前秦收并。",
        "detail": "376年，苻坚派军攻入河西，前凉张天锡出降，河西纳入前秦。同年冬前秦又灭代，北方主要政权一度归于前秦控制。地图对有同年来源支持的前凉—前秦控制转移作完整重建；代国因当前源缺少同年可验证几何，不以猜测边界伪造。",
        "relatedEventIds": ["event_former_qin_former_yan_fall", "event_dongjin_008"],
        "relatedFigureIds": ["jin_fujian", "jin_zhang_tianxi"], "tags": ["前秦", "前凉", "河西", "北方统一"],
        "primaryPolityId": "former_qin",
        "polityRelations": [
            {"polityId": "former_qin", "relationType": "primary", "role": "攻取河西的前秦"},
            {"polityId": "former_liang", "relationType": "target", "role": "376年覆亡的前凉"},
        ],
        "involvedPolityIds": ["former_qin", "former_liang"],
        "participants": [
            {"figureId": "jin_fujian", "polityId": "former_qin", "rulerTermId": "ruler_former_qin_fu_jian_ii", "role": "前秦天王"},
            {"figureId": "jin_zhang_tianxi", "polityId": "former_liang", "rulerTermId": "ruler_former_liang_zhang_tianxi", "role": "前凉末主"},
        ],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "376年前凉覆亡，河西进入前秦控制；前后图只合并有同年来源支持的前秦、前凉几何。"},
        "mapViews": {
            "default": view("event_former_qin_former_liang_fall-after", "前秦灭前凉之后", "researched-539-376-after-former-liang", 10, ["former_qin"], ["former_qin"]),
            "before": view("event_former_qin_former_liang_fall-before", "前秦灭前凉之前", "researched-538-376-before-former-liang", 0, ["former_qin", "former_liang"], ["former_qin", "former_liang"]),
            "after": view("event_former_qin_former_liang_fall-after", "前秦灭前凉之后", "researched-539-376-after-former-liang", 10, ["former_qin"], ["former_qin"]),
        },
    })
    for figure_id, event_id in [("jin_fujian", "event_former_qin_former_yan_fall"), ("jin_fujian", "event_former_qin_former_liang_fall")]:
        append_event_to_figure(figures, figure_id, event_id)

    for frame, polity, feature in [
        ("researched-536-370-before-former-yan", "former_qin", "cliopatria-1761"),
        ("researched-536-370-before-former-yan", "former_yan", "cliopatria-1785"),
        ("researched-537-370-after-former-yan", "former_qin", "transition-former-qin-370-after-former-yan"),
        ("researched-538-376-before-former-liang", "former_qin", "cliopatria-1800"),
        ("researched-538-376-before-former-liang", "former_liang", "cliopatria-1798"),
        ("researched-539-376-after-former-liang", "former_qin", "transition-former-qin-376-after-former-liang"),
    ]:
        bind(bindings, frame, polity, feature)

    figures.sort(key=lambda item: item["id"])
    rulerships.sort(key=lambda item: (item.get("startYear", 0), item["id"]))
    events.sort(key=lambda item: (item.get("year", 0), item.get("sequenceInYear", 0), item["id"]))
    bindings["bindings"].sort(key=lambda item: (item["frameId"], item["polityId"], item["featureId"]))
    save("figures_full.json", figures)
    save("rulerships_full.json", rulerships)
    save("events_full.json", events)
    save("territory_polity_bindings.json", bindings)


if __name__ == "__main__":
    main()
