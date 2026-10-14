#!/usr/bin/env python3
"""Complete Sui event map/relationship contracts using independently sourced frames."""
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


def view(id_: str, label: str, year: int, frame: str, focus: list[str], represented: list[str], seq: int = 0) -> dict[str, Any]:
    return {"id": id_, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": seq, "frameId": frame, "focusPolityIds": focus, "representedPolityIds": represented}


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    by_id = {item["id"]: item for item in events}
    figures_by_id = {item["id"]: item for item in figures}
    rulers_by_id = {item["id"]: item for item in rulers}

    goguryeo = {
        "id": "goguryeo_yongyang", "dynastyId": "sui", "nameZh": "高句丽婴阳王", "nameEn": "King Yeongyang of Goguryeo",
        "birthYear": None, "deathYear": 618, "domain": "ruler", "tags": ["高句丽", "隋唐战争"],
        "shortBio": "高句丽国王，隋炀帝三征高句丽期间在位。", "achievements": ["抵御隋军东征"], "relatedEventIds": ["event_sui_009"],
    }
    if goguryeo["id"] in figures_by_id:
        figures[figures.index(figures_by_id[goguryeo["id"]])] = goguryeo
    else:
        figures.append(goguryeo)
    ruler = {"id": "ruler_goguryeo_yongyang", "figureId": "goguryeo_yongyang", "polityId": "goguryeo", "authorityType": "sovereign", "nameZh": "婴阳王", "titleZh": "高句丽国王", "startYear": 590, "endYear": 618, "eraNames": [], "tags": ["高句丽国王"], "shortDesc": "隋三征高句丽时的高句丽君主。", "achievements": ["抵御隋军"], "note": ""}
    positions = {item["id"]: i for i, item in enumerate(rulers)}
    if ruler["id"] in positions:
        rulers[positions[ruler["id"]]] = ruler
    else:
        rulers.append(ruler)

    frames = {
        "event_sui_001": (581, "researched-139-581"),
        "event_sui_003": (581, "researched-139-581"),
        "event_sui_002": (582, "researched-140-582"),
        "event_sui_004": (583, "researched-141-583"),
        "event_sui_008": (585, "researched-142-585"),
        "event_sui_005": (605, "researched-145-605"),
        "event_sui_006": (605, "researched-145-605"),
        "event_sui_007": (605, "researched-145-605"),
        "event_sui_010": (611, "researched-146-611"),
        "event_sui_009": (612, "researched-147-612"),
        "event_sui_012": (617, "researched-148-617"),
        "event_sui_011": (618, "researched-149-618"),
    }
    sequences = {"event_sui_001": 0, "event_sui_003": 10, "event_sui_002": 0, "event_sui_004": 0, "event_sui_008": 0, "event_sui_005": 0, "event_sui_006": 10, "event_sui_007": 20, "event_sui_010": 0, "event_sui_009": 0, "event_sui_012": 0, "event_sui_011": 0}

    for event_id, (year, frame) in frames.items():
        item = by_id[event_id]
        seq = sequences[event_id]
        item["timelinePeriodId"] = "sui"
        item["sequenceInYear"] = seq
        item["primaryPolityId"] = "sui"
        item["involvedPolityIds"] = ["sui"]
        item["polityRelations"] = [{"polityId": "sui", "relationType": "primary", "role": "隋朝"}]
        item["territoryChange"] = {"mode": "no-territorial-change", "basisZh": "该事件未形成可在该时点以独立主权边界表示的政权疆域变动，地图使用同年独立生成的全图。"}
        item["mapViews"] = {"default": view(f"{event_id}-map", f"{item['nameZh']}（{year}）", year, frame, ["sui"], ["sui"], seq)}
        for participant in item.get("participants", []):
            term = rulers_by_id.get(participant.get("rulerTermId"))
            if term and term.get("figureId"):
                participant["figureId"] = term["figureId"]
            participant.setdefault("role", "当时统治者")

    # The founding changes the sovereign state.  The 580 map is a fresh
    # source-derived Northern Zhou whole map; the 581 frame is the existing
    # reviewed Sui transition frame, not a reused neighbour.
    founding = by_id["event_sui_001"]
    before = view("event_sui_001-before", "杨坚建隋之前", 580, "researched-414-580-sui-founding-before", ["beizhou"], ["beizhou"])
    after = view("event_sui_001-after", "杨坚建隋之后", 581, "researched-139-581", ["sui"], ["sui"], 0)
    founding["involvedPolityIds"] = ["sui", "beizhou"]
    founding["polityRelations"] = [{"polityId": "sui", "relationType": "primary", "role": "新建的隋朝"}, {"polityId": "beizhou", "relationType": "target", "role": "被取代的北周"}]
    founding["territoryChange"] = {"mode": "requires-before-after", "basisZh": "581年杨坚受禅取代北周；前后图分别呈现北周末期与隋朝建立后的全局政权状态。"}
    founding["mapViews"] = {"default": after, "before": before, "after": after}

    korea = by_id["event_sui_009"]
    korea["involvedPolityIds"] = ["sui", "goguryeo"]
    korea["polityRelations"] = [{"polityId": "sui", "relationType": "primary", "role": "东征的隋朝"}, {"polityId": "goguryeo", "relationType": "target", "role": "被东征的高句丽"}]
    korea["participants"].append({"figureId": "goguryeo_yongyang", "role": "高句丽国王", "polityId": "goguryeo", "rulerTermId": "ruler_goguryeo_yongyang"})
    korea["relatedFigureIds"] = list(dict.fromkeys(korea.get("relatedFigureIds", []) + ["figure_emperor_sui_002", "goguryeo_yongyang"]))
    korea["mapViews"]["default"]["focusPolityIds"] = ["sui", "goguryeo"]
    korea["mapViews"]["default"]["representedPolityIds"] = ["sui", "goguryeo"]
    korea["territoryChange"] = {"mode": "no-territorial-change", "basisZh": "三次东征未在612年形成高句丽灭亡或隋朝稳定吞并的政权边界变化；地图保留两国并存。"}

    bindings = [
        ("researched-414-580-sui-founding-before", "cliopatria-2418", "beizhou"),
        ("researched-139-581", "transition-northern-zhou-581", "sui"),
        ("researched-140-582", "transition-northern-zhou-582", "sui"),
        ("researched-141-583", "transition-northern-zhou-583", "sui"),
        ("researched-142-585", "transition-northern-zhou-585", "sui"),
        ("researched-145-605", "cliopatria-2499", "sui"),
        ("researched-146-611", "cliopatria-2499", "sui"),
        ("researched-147-612", "cliopatria-2537", "sui"),
        ("researched-147-612", "cliopatria-2524", "goguryeo"),
        ("researched-148-617", "cliopatria-2549", "sui"),
        ("researched-149-618", "cliopatria-2549", "sui"),
    ]
    bindings_doc.setdefault("bindings", [])
    known = {(row.get("frameId"), row.get("featureId"), row.get("polityId")) for row in bindings_doc["bindings"] if isinstance(row, dict)}
    for frame, feature, polity in bindings:
        if (frame, feature, polity) not in known:
            bindings_doc["bindings"].append({"frameId": frame, "featureId": feature, "polityId": polity})

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    print(json.dumps({"eventCount": len(frames), "eventIds": sorted(frames), "bindingCount": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
