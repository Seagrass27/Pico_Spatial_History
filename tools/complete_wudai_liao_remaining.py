#!/usr/bin/env python3
"""Finish the five audited Five-Dynasties/Liao event contracts.

This narrowly scoped, idempotent migration finishes the remaining event-map
gaps after the reviewed 2026-07-29 map reconstruction.  It deliberately does
not turn 1114's Wanyan uprising into the later Jin dynastic state, and removes
the duplicate ``辽三彩文化遗产`` timeline item: cultural reception is not a
second 1125 political event.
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


def event_relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    index = load("historical_territories_researched_index.json")

    by_event = {row["id"]: row for row in events}
    by_polity = {row["id"]: row for row in polities}
    frames = {row["id"]: row for row in index["frames"]}

    # 1114 was an uprising of the Wanyan-led Jurchen polity.  The Jin dynastic
    # name and imperial ruler term begin only in 1115.
    wanyan_polity = {
        "id": "wanyan_jurchen_regime",
        "nameZh": "完颜部女真政权",
        "nameEn": "Wanyan Jurchen regime",
        "startYear": 1114,
        "endYear": 1114,
        "capital": "会宁府旧址一带",
        "capitalCoords": [126.62, 45.74],
        "dynastyId": "jindyn",
        "color": "#8A5C3B",
        "note": "1114年完颜阿骨打以都勃极烈身份反辽、取宁江州的初创女真政治集团；1115年称帝建金后由金朝承继。",
    }
    upsert(polities, wanyan_polity)
    by_polity = {row["id"]: row for row in polities}

    supplemental_figures = [
        {
            "id": "figure_emperor_tang_023", "dynastyId": "tang", "nameZh": "李柷", "nameEn": "Li Zhu",
            "birthYear": 892, "deathYear": 908, "domain": "ruler", "tags": ["唐哀帝"],
            "shortBio": "唐朝末帝。907年在朱温控制下禅位，唐朝至此终结。",
            "achievements": [], "relatedEventIds": [],
        },
        {
            "id": "figure_nantang_lijing", "dynastyId": "wudai", "nameZh": "李璟", "nameEn": "Li Jing",
            "birthYear": 916, "deathYear": 961, "domain": "ruler", "tags": ["南唐元宗"],
            "shortBio": "南唐第二代君主。后周南征期间失去江北十四州，南唐由此转入守势。",
            "achievements": [], "relatedEventIds": [],
        },
        {
            "id": "figure_wanyan_aguda_jurchen", "dynastyId": "jindyn", "nameZh": "完颜阿骨打", "nameEn": "Wanyan Aguda",
            "birthYear": 1068, "deathYear": 1123, "domain": "ruler", "tags": ["都勃极烈", "女真"],
            "shortBio": "生女真完颜部领袖。1114年起兵反辽、取宁江州；1115年称帝建金。",
            "achievements": ["1114年起兵反辽", "1115年建立金朝"], "relatedEventIds": [],
        },
    ]
    figures_by_id = {row["id"]: row for row in figures}
    for row in supplemental_figures:
        if row["id"] not in figures_by_id:
            figures.append(row)
            figures_by_id[row["id"]] = row

    supplemental_rulers = [
        {
            "id": "ruler_nantang_lijing", "figureId": "figure_nantang_lijing", "polityId": "nantang",
            "authorityType": "sovereign", "nameZh": "李璟", "titleZh": "南唐元宗",
            "startYear": 943, "endYear": 961, "eraNames": ["保大", "中兴"], "tags": ["南唐元宗"],
            "shortDesc": "南唐第二代君主；958年在后周军事压力下割让江北十四州。", "achievements": [], "note": "",
        },
        {
            "id": "ruler_wanyan_aguda_jurchen", "figureId": "figure_wanyan_aguda_jurchen", "polityId": "wanyan_jurchen_regime",
            "authorityType": "sovereign", "nameZh": "完颜阿骨打", "titleZh": "都勃极烈",
            "startYear": 1114, "endYear": 1114, "eraNames": [], "tags": ["女真部族领袖"],
            "shortDesc": "1114年以都勃极烈身份统领完颜部女真反辽；次年称帝建金。", "achievements": ["取宁江州"], "note": "",
        },
    ]
    for row in supplemental_rulers:
        upsert(rulers, row)
    for ruler in rulers:
        if ruler.get("id") == "emperor_tang_023":
            ruler["figureId"] = "figure_emperor_tang_023"

    # The list is consciously a single historical change, shown under the
    # post-Tang main axis.  Tang remains an event participant and before-map
    # polity; it is not incorrectly kept as a post-907 territorial state.
    houliang = by_event["event_houliang_001"]
    houliang.update({
        "nameZh": "朱温受禅、后梁开国",
        "year": 907,
        "endYear": None,
        "shortDesc": "朱温受唐哀帝禅位，在汴州建后梁，唐朝终结。",
        "detail": "907年，朱温迫使唐哀帝禅位，受禅后在汴州建立后梁。此事既是唐朝的制度性终结，也是五代中原政权轮替的开端。后梁控制中原核心，但河东晋、吴越、南方诸政权与契丹等并存，不能把唐末全国版图简单视为后梁疆域。",
        "relatedFigureIds": ["figure_emperor_houliang_001", "figure_emperor_tang_023"],
        "tags": ["禅代", "开国", "五代开始"],
        "participants": [
            {"figureId": "figure_emperor_houliang_001", "polityId": "houliang", "role": "受禅建国的后梁太祖", "rulerTermId": "emperor_houliang_001"},
            {"figureId": "figure_emperor_tang_023", "polityId": "tang", "role": "被迫禅位的唐哀帝", "rulerTermId": "emperor_tang_023"},
        ],
        "timelinePeriodId": "five_dynasties_ten_kingdoms",
        "sequenceInYear": 0,
        "primaryPolityId": "houliang",
        "polityRelations": [
            event_relation("houliang", "primary", "受禅建立的后梁"),
            event_relation("tang", "target", "907年被取代的唐朝"),
        ],
        "involvedPolityIds": ["houliang", "tang"],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "907年唐朝禅代于后梁，国家正统与中原政权格局发生转换；前后图分别呈现唐末与后梁建立后的政局。"},
        "mapViews": {
            "default": {"id": "event_houliang_001-after", "label": "后梁建立之后", "year": 907, "snapshotYear": 907, "snapshotSequenceInYear": 0, "frameId": "researched-177-907", "focusPolityIds": ["houliang"], "representedPolityIds": ["houliang"]},
            "before": {"id": "event_houliang_001-before", "label": "后梁建立之前", "year": 906, "snapshotYear": 906, "snapshotSequenceInYear": 0, "frameId": "researched-416-906-houliang-before", "focusPolityIds": ["tang"], "representedPolityIds": ["tang"]},
            "after": {"id": "event_houliang_001-after", "label": "后梁建立之后", "year": 907, "snapshotYear": 907, "snapshotSequenceInYear": 0, "frameId": "researched-177-907", "focusPolityIds": ["houliang"], "representedPolityIds": ["houliang"]},
        },
    })

    jiangbei = by_event["event_houzhou_005"]
    jiangbei.update({
        "nameZh": "后周平淮南，南唐割让江北十四州",
        "year": 958,
        "endYear": None,
        "shortDesc": "后周南征完成，南唐割让江北十四州。",
        "detail": "后周对南唐的战争延续至958年。南唐被迫割让光、寿、庐、舒、蕲、黄、滁、和、濠、泗、楚、扬、泰、通十四州，后周获得江北与淮南战略要地。地图只将可由州治与水系锚定的主要控制区标作推断，不将其伪作精确州界。",
        "relatedFigureIds": ["figure_emperor_houzhou_002", "figure_nantang_lijing"],
        "tags": ["南征", "江北十四州", "领土变化"],
        "participants": [
            {"figureId": "figure_emperor_houzhou_002", "polityId": "houzhou", "role": "发动南征的后周世宗", "rulerTermId": "emperor_houzhou_002"},
            {"figureId": "figure_nantang_lijing", "polityId": "nantang", "role": "割让江北十四州的南唐元宗", "rulerTermId": "ruler_nantang_lijing"},
        ],
        "timelinePeriodId": "five_dynasties_ten_kingdoms",
        "sequenceInYear": 0,
        "primaryPolityId": "houzhou",
        "polityRelations": [
            event_relation("houzhou", "primary", "取得江北十四州的后周"),
            event_relation("nantang", "target", "958年割让江北十四州的南唐"),
        ],
        "involvedPolityIds": ["houzhou", "nantang"],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "958年南唐割让江北十四州，后周控制范围向江北、淮南扩展。"},
        "mapViews": {
            "default": {"id": "event_houzhou_005-after", "label": "南唐割地之后", "year": 958, "snapshotYear": 958, "snapshotSequenceInYear": 0, "frameId": "researched-426-958-houzhou-jiangbei-after", "focusPolityIds": ["houzhou", "nantang"], "representedPolityIds": ["houzhou", "nantang", "liao"]},
            "before": {"id": "event_houzhou_005-before", "label": "南唐割地之前", "year": 957, "snapshotYear": 957, "snapshotSequenceInYear": 0, "frameId": "researched-426-957-houzhou-nantang-before", "focusPolityIds": ["houzhou", "nantang"], "representedPolityIds": ["houzhou", "nantang", "liao"]},
            "after": {"id": "event_houzhou_005-after", "label": "南唐割地之后", "year": 958, "snapshotYear": 958, "snapshotSequenceInYear": 0, "frameId": "researched-426-958-houzhou-jiangbei-after", "focusPolityIds": ["houzhou", "nantang"], "representedPolityIds": ["houzhou", "nantang", "liao"]},
        },
    })

    guannan = by_event["event_houzhou_006"]
    guannan.update({
        "nameZh": "周世宗北伐，收复关南瀛莫诸地",
        "year": 959,
        "endYear": None,
        "shortDesc": "后周北伐辽，收复瀛、莫二州及三关，未能收复整个燕云。",
        "detail": "959年，周世宗北伐辽，后周军收复瀛、莫二州以及益津、瓦桥、高阳三关，兵锋北进后因世宗病重而班师。这一成果是关南局部收复，不应误写为整个燕云十六州已归后周。地图据可考州关位置表达主要控制区推断。",
        "relatedFigureIds": ["figure_emperor_houzhou_002", "figure_emperor_liao_004"],
        "tags": ["北伐", "关南", "燕云", "领土变化"],
        "participants": [
            {"figureId": "figure_emperor_houzhou_002", "polityId": "houzhou", "role": "北伐辽朝的后周世宗", "rulerTermId": "emperor_houzhou_002"},
            {"figureId": "figure_emperor_liao_004", "polityId": "liao", "role": "关南失地一方的辽穆宗", "rulerTermId": "emperor_liao_004"},
        ],
        "timelinePeriodId": "five_dynasties_ten_kingdoms",
        "sequenceInYear": 10,
        "primaryPolityId": "houzhou",
        "polityRelations": [
            event_relation("houzhou", "primary", "北伐并收复关南诸地的后周"),
            event_relation("liao", "opponent", "959年在关南失去瀛莫与三关的辽朝"),
        ],
        "involvedPolityIds": ["houzhou", "liao"],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "959年后周收复瀛、莫二州及益津、瓦桥、高阳三关，辽—后周边界在关南发生局部变动。"},
        "mapViews": {
            "default": {"id": "event_houzhou_006-after", "label": "收复关南之后", "year": 959, "snapshotYear": 959, "snapshotSequenceInYear": 10, "frameId": "researched-427-959-houzhou-guannan-after", "focusPolityIds": ["houzhou", "liao"], "representedPolityIds": ["houzhou", "liao"]},
            "before": {"id": "event_houzhou_006-before", "label": "北伐之前", "year": 958, "snapshotYear": 958, "snapshotSequenceInYear": 0, "frameId": "researched-426-958-houzhou-jiangbei-after", "focusPolityIds": ["houzhou", "liao"], "representedPolityIds": ["houzhou", "liao", "nantang"]},
            "after": {"id": "event_houzhou_006-after", "label": "收复关南之后", "year": 959, "snapshotYear": 959, "snapshotSequenceInYear": 10, "frameId": "researched-427-959-houzhou-guannan-after", "focusPolityIds": ["houzhou", "liao"], "representedPolityIds": ["houzhou", "liao"]},
        },
    })

    jurchen = by_event["event_liao_009"]
    jurchen.update({
        "nameZh": "完颜部女真起兵，辽金战争开端",
        "year": 1114,
        "endYear": None,
        "type": "military",
        "importance": 4,
        "location": "宁江州、松花江流域",
        "locationCoords": [125.73, 45.18],
        "shortDesc": "完颜阿骨打反辽、取宁江州，辽金战争由此展开。",
        "detail": "1114年，完颜阿骨打仍以都勃极烈身份统领完颜部女真，起兵反辽并取宁江州。此时尚未建立金朝，不能在地图或统治者关系中提前使用“金太祖”与金朝国号。1115年阿骨打称帝建金，此后辽金战争扩展为两国战争。",
        "relatedFigureIds": ["figure_wanyan_aguda_jurchen", "figure_emperor_liao_009"],
        "tags": ["女真", "起兵", "辽金战争开端"],
        "participants": [
            {"figureId": "figure_wanyan_aguda_jurchen", "polityId": "wanyan_jurchen_regime", "role": "起兵反辽的完颜部女真领袖", "rulerTermId": "ruler_wanyan_aguda_jurchen"},
            {"figureId": "figure_emperor_liao_009", "polityId": "liao", "role": "应对女真起兵的辽天祚帝", "rulerTermId": "emperor_liao_009"},
        ],
        "timelinePeriodId": "song",
        "sequenceInYear": 0,
        "primaryPolityId": "wanyan_jurchen_regime",
        "polityRelations": [
            event_relation("wanyan_jurchen_regime", "primary", "1114年起兵的完颜部女真政权"),
            event_relation("liao", "opponent", "女真起兵所反对的辽朝"),
        ],
        "involvedPolityIds": ["wanyan_jurchen_regime", "liao"],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "1114年女真取宁江州，辽东—松花江流域的实际控制关系开始发生变化；1115年建金另作为后续建国事件处理。"},
        "mapViews": {
            "default": {"id": "event_liao_009-after", "label": "完颜部起兵之后", "year": 1114, "snapshotYear": 1114, "snapshotSequenceInYear": 0, "frameId": "researched-428-1114-wanyan-jurchen-after", "focusPolityIds": ["wanyan_jurchen_regime", "liao"], "representedPolityIds": ["wanyan_jurchen_regime", "liao", "beisong", "xixia"]},
            "before": {"id": "event_liao_009-before", "label": "完颜部起兵之前", "year": 1113, "snapshotYear": 1113, "snapshotSequenceInYear": 0, "frameId": "researched-427-1113-liao-jurchen-before", "focusPolityIds": ["liao"], "representedPolityIds": ["liao", "beisong", "xixia"]},
            "after": {"id": "event_liao_009-after", "label": "完颜部起兵之后", "year": 1114, "snapshotYear": 1114, "snapshotSequenceInYear": 0, "frameId": "researched-428-1114-wanyan-jurchen-after", "focusPolityIds": ["wanyan_jurchen_regime", "liao"], "representedPolityIds": ["wanyan_jurchen_regime", "liao", "beisong", "xixia"]},
        },
    })

    # ``event_liao_010`` already owns the 1125 fall-of-Liao transition.  The
    # legacy cultural-retrospective row duplicated that same political event.
    events = [row for row in events if row.get("id") != "event_liao_011"]

    frame_documents: dict[str, dict[str, Any]] = {}

    def features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in frame_documents:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            frame_documents[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return frame_documents[frame_id].get("features", [])

    aliases = {
        "tang": {"唐", "Tang Dynasty"},
        "houliang": {"后梁", "Later Liang", "Later Liang Dynasty"},
        "houzhou": {"后周", "Later Zhou"},
        "nantang": {"南唐", "Southern Tang"},
        "liao": {"辽", "Liao Dynasty"},
        "beisong": {"北宋", "Northern Song", "Southern Song"},
        "xixia": {"西夏", "Western Xia"},
        "wanyan_jurchen_regime": {"完颜部女真政权", "Wanyan Jurchen regime"},
    }
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        choices = aliases[polity_id] | {by_polity[polity_id]["nameZh"]}
        candidates = []
        for feature in features(frame_id):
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

    for frame_id, polity_ids in {
        "researched-416-906-houliang-before": ["tang"],
        "researched-177-907": ["houliang"],
        "researched-426-957-houzhou-nantang-before": ["houzhou", "nantang", "liao"],
        "researched-426-958-houzhou-jiangbei-after": ["houzhou", "nantang", "liao"],
        "researched-427-959-houzhou-guannan-after": ["houzhou", "liao"],
        "researched-427-1113-liao-jurchen-before": ["liao", "beisong", "xixia"],
        "researched-428-1114-wanyan-jurchen-after": ["wanyan_jurchen_regime", "liao", "beisong", "xixia"],
    }.items():
        for polity_id in polity_ids:
            bind(frame_id, polity_id)

    bindings_doc["presentationContract"] = {
        "mapLabelProperty": "polityDisplayNameZh",
        "canonicalFocus": "frameId + featureId -> polityId",
        "wholeMapReconstruction": "historical-basemap-and-source-polity-boundaries",
        "regionalActorGeometry": "attested-control-or-operation-region-reconstruction",
    }

    figure_event_ids: dict[str, list[str]] = {}
    for event in events:
        for figure_id in event.get("relatedFigureIds", []):
            if isinstance(figure_id, str):
                figure_event_ids.setdefault(figure_id, []).append(event["id"])
        for participant in event.get("participants", []):
            figure_id = participant.get("figureId") if isinstance(participant, dict) else None
            if isinstance(figure_id, str):
                figure_event_ids.setdefault(figure_id, []).append(event["id"])
    for figure in figures:
        extras = figure_event_ids.get(figure.get("id"), [])
        if extras:
            figure["relatedEventIds"] = unique(list(figure.get("relatedEventIds", [])) + extras)

    # The runtime reads the individual GeoJSON frames.  Keep the derived
    # compact catalogue in sync as well so provenance/reproducibility tooling
    # observes the exact same canonical labels and feature hashes.
    compact = load("territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, document in frame_documents.items():
        catalogue_ids: list[str] = []
        for feature in document.get("features", []):
            feature["properties"]["catalogId"] = map_builder.canonical_key(feature)
            catalogue_id = feature["properties"]["catalogId"]
            catalogue[catalogue_id] = feature
            catalogue_ids.append(catalogue_id)
        if frame_id not in compact_frames:
            raise ValueError(f"compact catalogue is missing frame {frame_id}")
        compact_frames[frame_id]["catalogIds"] = catalogue_ids
        path = FRAME_DIR / Path(frames[frame_id]["path"]).name
        path.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(
        json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print("Completed five remaining Five-Dynasties/Liao event contracts; retired event_liao_011.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
