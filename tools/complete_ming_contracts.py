#!/usr/bin/env python3
"""Complete Ming / Southern Ming historical relations and cartographic contracts.

This migration is deliberately idempotent.  It only uses event-year source
frames or explicitly reviewed transition frames; it never manufactures a
capital buffer, rectangle, or a successor's territorial envelope.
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


def save_compact(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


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
    frame_index = load("historical_territories_researched_index.json")
    compact = load("territories_gpt_compact.json")

    by_event = {event["id"]: event for event in events}
    by_ruler = {ruler["id"]: ruler for ruler in rulers}

    # These states are used only where a source-backed, event-year geometry is
    # available.  Their notes make the difference between a political actor
    # and a precisely known administrative boundary explicit.
    for polity in [
        {
            "id": "four_oirats",
            "nameZh": "四卫拉特",
            "nameEn": "Four Oirats",
            "startYear": 1402,
            "endYear": 1467,
            "capital": "不设固定首都",
            "capitalCoords": [101.0, 46.0],
            "dynastyId": "ming",
            "color": "#6C7A8B",
            "note": "15世纪蒙古高原西部的卫拉特诸部联盟。1449年也先率军俘获明英宗；地图使用同时期来源所载联盟范围，而非把它误作北元。",
        },
        {
            "id": "mongol_khanate",
            "nameZh": "蒙古汗国",
            "nameEn": "Mongol Khanate",
            "startYear": 1468,
            "endYear": 1635,
            "capital": "蒙古高原行帐",
            "capitalCoords": [112.0, 46.5],
            "dynastyId": "ming",
            "color": "#7C735A",
            "note": "北元之后蒙古高原的汗权与诸部政治共同体。1571年俺答封贡的直接行动者为土默特部领袖俺答汗，地图以其所属蒙古政治共同体的来源范围表示，不把该范围误称为土默特单独国界。",
        },
        {
            "id": "joseon",
            "nameZh": "朝鲜王朝",
            "nameEn": "Joseon",
            "startYear": 1392,
            "endYear": 1897,
            "capital": "汉城",
            "capitalCoords": [126.98, 37.57],
            "dynastyId": "ming",
            "color": "#4E7390",
            "note": "朝鲜半岛王朝。1592年壬辰战争中与明军共同抵抗丰臣政权的入侵。",
        },
        {
            "id": "warring_states_japan",
            "nameZh": "丰臣政权时期的日本",
            "nameEn": "Japan under the Toyotomi regime",
            "startYear": 1585,
            "endYear": 1598,
            "capital": "大阪城",
            "capitalCoords": [135.52, 34.69],
            "dynastyId": "ming",
            "color": "#96695E",
            "note": "丰臣秀吉掌权时期的日本政治军事体制。地图沿用来源的“日本战国时代”同年范围，事件人物与叙述明确为丰臣政权发动朝鲜战争。",
        },
        {
            "id": "khoshut_oiraat",
            "nameZh": "和硕特部（卫拉特）",
            "nameEn": "Khoshut Oirat group",
            "startYear": 1580,
            "endYear": 1642,
            "capital": "游牧行帐",
            "capitalCoords": [92.0, 39.0],
            "dynastyId": "ming",
            "color": "#77715A",
            "note": "卫拉特和硕特部的早期阶段。1642年固始汗在青海取得政权后才形成通常所称和硕特汗国；此前地图不得提前使用“汗国”国号。",
        },
    ]:
        upsert(polities, polity)
    by_polity = {polity["id"]: polity for polity in polities}

    for figure in [
        {
            "id": "figure_oirat_esen",
            "dynastyId": "ming",
            "nameZh": "也先",
            "nameEn": "Esen Taishi",
            "birthYear": None,
            "deathYear": 1455,
            "domain": "ruler",
            "tags": ["卫拉特", "土木堡之变"],
            "shortBio": "卫拉特绰罗斯氏首领。1449年土木堡之变中击败明军并俘获明英宗，后在卫拉特内部斗争中遇害。",
            "achievements": [],
            "relatedEventIds": [],
        },
        {
            "id": "figure_mongol_altan_khan",
            "dynastyId": "ming",
            "nameZh": "俺答汗",
            "nameEn": "Altan Khan",
            "birthYear": 1507,
            "deathYear": 1582,
            "domain": "ruler",
            "tags": ["土默特", "俺答封贡"],
            "shortBio": "土默特部领袖、蒙古右翼重要首领。1571年与明朝达成封贡互市安排，边境冲突显著缓和。",
            "achievements": [],
            "relatedEventIds": [],
        },
        {
            "id": "figure_joseon_seonjo",
            "dynastyId": "ming",
            "nameZh": "李昖",
            "nameEn": "King Seonjo of Joseon",
            "birthYear": 1552,
            "deathYear": 1608,
            "domain": "ruler",
            "tags": ["朝鲜", "壬辰战争"],
            "shortBio": "朝鲜宣祖。1592年日军入侵后向明求援，明朝派兵与朝鲜共同抗击丰臣政权。",
            "achievements": [],
            "relatedEventIds": [],
        },
        {
            "id": "figure_toyotomi_hideyoshi",
            "dynastyId": "ming",
            "nameZh": "丰臣秀吉",
            "nameEn": "Toyotomi Hideyoshi",
            "birthYear": 1537,
            "deathYear": 1598,
            "domain": "ruler",
            "tags": ["丰臣政权", "壬辰战争"],
            "shortBio": "日本丰臣政权领袖。1592年发动侵朝战争，引发明、朝鲜联军长期作战。",
            "achievements": [],
            "relatedEventIds": [],
        },
    ]:
        upsert(figures, figure)
    figure_ids = {figure["id"] for figure in figures}

    for ruler in [
        {
            "id": "ruler_four_oirats_esen",
            "figureId": "figure_oirat_esen",
            "polityId": "four_oirats",
            "authorityType": "leader",
            "nameZh": "也先",
            "titleZh": "卫拉特太师、诸部领袖",
            "startYear": 1439,
            "endYear": 1455,
            "eraNames": [],
            "tags": ["土木堡之变"],
            "shortDesc": "1449年土木堡之变中率卫拉特军俘获明英宗。",
            "achievements": [],
            "note": "",
        },
        {
            "id": "ruler_mongol_altan_khan",
            "figureId": "figure_mongol_altan_khan",
            "polityId": "mongol_khanate",
            "authorityType": "leader",
            "nameZh": "俺答汗",
            "titleZh": "土默特部领袖、蒙古右翼首领",
            "startYear": 1543,
            "endYear": 1582,
            "eraNames": [],
            "tags": ["土默特", "俺答封贡"],
            "shortDesc": "1571年与明朝达成封贡互市安排的蒙古方面领袖。",
            "achievements": [],
            "note": "地图使用来源中的蒙古汗国范围，不能把它等同为土默特部单独国界。",
        },
        {
            "id": "ruler_joseon_seonjo",
            "figureId": "figure_joseon_seonjo",
            "polityId": "joseon",
            "authorityType": "sovereign",
            "nameZh": "李昖",
            "titleZh": "朝鲜宣祖",
            "startYear": 1567,
            "endYear": 1608,
            "eraNames": [],
            "tags": ["壬辰战争"],
            "shortDesc": "壬辰战争时的朝鲜国王。",
            "achievements": [],
            "note": "",
        },
        {
            "id": "ruler_warring_japan_hideyoshi",
            "figureId": "figure_toyotomi_hideyoshi",
            "polityId": "warring_states_japan",
            "authorityType": "leader",
            "nameZh": "丰臣秀吉",
            "titleZh": "丰臣政权领袖",
            "startYear": 1585,
            "endYear": 1598,
            "eraNames": [],
            "tags": ["壬辰战争"],
            "shortDesc": "1592年发动侵朝战争的丰臣政权领袖。",
            "achievements": [],
            "note": "",
        },
    ]:
        upsert(rulers, ruler)
    by_ruler = {ruler["id"]: ruler for ruler in rulers}

    def ruler_participants(rows: list[tuple[str, str]]) -> list[dict[str, str]]:
        result: list[dict[str, str]] = []
        for ruler_id, role in rows:
            ruler = by_ruler[ruler_id]
            participant = {"polityId": ruler["polityId"], "rulerTermId": ruler_id, "role": role}
            if ruler.get("figureId"):
                participant["figureId"] = ruler["figureId"]
            result.append(participant)
        return result

    def person(figure_id: str, role: str, polity_id: str | None = None) -> dict[str, str]:
        row = {"figureId": figure_id, "role": role}
        if polity_id:
            row["polityId"] = polity_id
        return row

    # Exact source names, reviewed transition ids, and display aliases.  A
    # binding is accepted only if there is exactly one matching geometry.
    aliases = {
        "yuan": {"Yuan Dynasty", "元"},
        "ming": {"Ming Dynasty", "明"},
        "northern_yuan": {"Northern Yuan", "北元"},
        "four_oirats": {"Four Oirats", "四卫拉特"},
        "mongol_khanate": {"Mongol Khanate", "蒙古汗国"},
        "joseon": {"Joseon", "朝鲜王朝"},
        "warring_states_japan": {"Warring States Japan", "日本战国时代"},
        "later_jin": {"Later Jin Dynasty", "Later Jin", "后金"},
        "qing": {"Qing Dynasty", "Later Jin Dynasty", "清"},
        "dashun": {"Li Zicheng", "Great Shun", "大顺"},
        "nanming": {"Southern Ming", "Southern Ming Hongguang court", "南明", "南明（弘光政权）"},
        "khoshut_oiraat": {"Khoshut Khanate", "和硕特部（卫拉特）"},
    }
    frames_by_id = {frame["id"]: frame for frame in frame_index["frames"]}
    docs: dict[str, dict[str, Any]] = {}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}

    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in docs:
            path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
            docs[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return docs[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        matches = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            names = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")}
            if names & aliases[polity_id]:
                matches.append(feature)
        if len(matches) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected exactly one map feature, got {[item.get('properties', {}).get('id') for item in matches]}")
        props = matches[0]["properties"]
        props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    # The old source layer called the Khoshut group a khanate decades too
    # early.  Correct the label in every affected Ming event-year whole map;
    # geometry, world layer, and topology remain the independently generated
    # originals.  From 1642 onward the established Khanate label is retained.
    for frame in frame_index["frames"]:
        year = frame.get("snapshotYear")
        if not isinstance(year, int) or not (1580 <= year < 1642):
            continue
        frame_id = frame["id"]
        changed = False
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            if props.get("sourceName") != "Khoshut Khanate":
                continue
            props.update({
                "nameZh": "和硕特部（卫拉特）",
                "nameEn": "Khoshut Oirat group",
                "polityDisplayNameZh": "和硕特部（卫拉特）",
                "polityRole": "regional-control",
                "temporalStatus": "historical-label-correction",
                "historicalBasis": "固始汗1642年在青海取得政权后才形成通常所称和硕特汗国；此前应表示为卫拉特和硕特部的活动—控制范围，非汗国国界。",
                "geometryBasis": "same-year-source-polygon-relabelled-for-pre-khanate-khoshut-group",
                "labelBasis": "curated",
            })
            changed = True
        if changed:
            # This is an optional, non-event-subject binding: it gives the
            # visible map label a canonical card target without making the
            # group a required relation for unrelated Ming events.
            bind(frame_id, "khoshut_oiraat")

    # Map frames for the two same-year political handovers are explicitly
    # ordered in their metadata so the map chain cannot conflate them.
    for frame_id, sequence in {
        "researched-458-1644-post-beijing-fall": 10,
        "researched-459-1644-hongguang-founding": 30,
        "researched-460-1662-post-yongli": 10,
        "researched-461-1642-songjin-after": 10,
    }.items():
        frames_by_id[frame_id]["snapshotSequenceInYear"] = sequence
        metadata = geo(frame_id).setdefault("metadata", {})
        metadata["snapshotSequenceInYear"] = sequence

    # A map-presence contract should make an explicit cartographic claim only
    # where a source-backed full map exists.  The previous Jianzhou period
    # incorrectly demanded capital-overlay geometry in unrelated 1592/1604
    # maps; retain the documented 1583 foundation event but do not extrapolate
    # that locality into a fabricated continuing boundary.
    managed_presence_ids = {"ming-qing-transition-1583-1644", "ming-1368-1644", "jianzhou-jurchen-1583-1616", "jianzhou-jurchen-1583-source-frame"}
    presence_doc["periods"] = [row for row in presence_doc.get("periods", []) if row.get("id") not in managed_presence_ids]
    presence_doc["periods"].extend([
        {
            "id": "ming-1368-1644",
            "polityId": "ming",
            "timelinePeriodIds": ["ming"],
            "startYear": 1368,
            "startSequenceInYear": 0,
            "endYear": 1644,
            "endSequenceInYear": 10,
            "endInclusive": False,
            "presenceMode": "continuous-regional-control",
            "representationLabelZh": "明",
            "transitionEventId": "event_ming_001",
            "historicalBasis": "1368年明朝建立，1644年北京陷落后明朝中央政权覆亡；同一年的前后地图由序列号明确区分。",
        },
        {
            "id": "jianzhou-jurchen-1583-source-frame",
            "polityId": "jianzhou_jurchen",
            "timelinePeriodIds": ["ming"],
            "startYear": 1583,
            "startSequenceInYear": 0,
            "endYear": 1583,
            "endSequenceInYear": 0,
            "endInclusive": True,
            "presenceMode": "continuous-regional-or-operational-control",
            "representationLabelZh": "建州女真（赫图阿拉起兵核心）",
            "transitionEventId": "event_qing_001",
            "historicalBasis": "当前只有1583年事件图具备经审校的赫图阿拉起兵核心表示。没有来源边界时，不把该小范围非法外推到后续无关事件全图；1616年后由来源可见的后金政权连续表示。",
        },
    ])

    def active(event: dict[str, Any], year: int, sequence: int) -> list[str]:
        result: list[str] = []
        point = (year, sequence)
        for period in presence_doc.get("periods", []):
            if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
                continue
            start = (period.get("startYear"), period.get("startSequenceInYear", 0))
            end = (period.get("endYear"), period.get("endSequenceInYear", 0))
            if not all(isinstance(value, int) for value in (*start, *end)):
                continue
            if start <= point and (point <= end if period.get("endInclusive") else point < end):
                result.append(period["polityId"])
        return unique(result)

    def view(event: dict[str, Any], view_id: str, label: str, year: int, sequence: int, frame_id: str, focus: list[str]) -> dict[str, Any]:
        represented = unique(active(event, year, sequence) + focus)
        for polity_id in represented:
            bind(frame_id, polity_id)
        return {
            "id": view_id,
            "label": label,
            "year": year,
            "snapshotYear": year,
            "snapshotSequenceInYear": sequence,
            "frameId": frame_id,
            "focusPolityIds": unique(focus),
            "representedPolityIds": represented,
        }

    # id: year, end, sequence, main timeline, primary polity, relations,
    # exact ruler participants, extra people, change mode/basis, maps.
    simple: dict[str, dict[str, Any]] = {}
    def add_simple(
        event_id: str, year: int, end: int | None, sequence: int, timeline: str, primary: str,
        relations: list[dict[str, str]], terms: list[tuple[str, str]], basis: str, frame: str,
        people: list[dict[str, str]] | None = None,
    ) -> None:
        simple[event_id] = {
            "year": year, "end": end, "sequence": sequence, "timeline": timeline, "primary": primary,
            "relations": relations, "terms": terms, "people": people or [],
            "mode": "no-territorial-change", "basis": basis, "maps": ("default", frame, year, sequence, [row["polityId"] for row in relations]),
        }

    P = lambda role="事件时期的明朝": [relation("ming", "primary", role)]
    add_simple("event_ming_002", 1368, 1398, 10, "ming", "ming", P(), [("emperor_ming_001", "洪武时期的明太祖")], "洪武之治是1368—1398年的治理阶段，不把它误作1368年的疆域交接。", "researched-259-1368")
    add_simple("event_ming_004", 1380, None, 0, "ming", "ming", P(), [("emperor_ming_001", "处置胡惟庸案的明太祖")], "胡惟庸案是明朝内部政治清洗，不构成1380年政权疆域转移。", "researched-260-1380")
    add_simple("event_ming_003", 1380, None, 10, "ming", "ming", P(), [("emperor_ming_001", "废丞相、设六部的明太祖")], "废丞相设六部是中央制度调整，不构成1380年疆域变化。", "researched-260-1380")
    add_simple("event_ming_005", 1382, None, 0, "ming", "ming", P(), [("emperor_ming_001", "设立锦衣卫的明太祖")], "锦衣卫设立为明朝内部监察制度变化。", "researched-261-1382")
    add_simple("event_ming_007", 1393, None, 0, "ming", "ming", P(), [("emperor_ming_001", "处置蓝玉案的明太祖")], "蓝玉案是明朝内部政治案件。", "researched-262-1393")
    add_simple("event_ming_006", 1397, None, 0, "ming", "ming", P(), [("emperor_ming_001", "颁行《大明律》的明太祖")], "《大明律》颁行是法制建设，不构成疆域变化。", "researched-263-1397")
    add_simple("event_ming_008", 1399, 1402, 0, "ming", "ming", P("靖难之役中的明朝"), [("emperor_ming_002", "在位的建文帝"), ("emperor_ming_003", "发动靖难并即位的燕王朱棣")], "靖难之役改变明朝皇位继承，但未形成两个可稳定绘制的并存主权疆域。", "researched-264-1399")
    add_simple("event_ming_009", 1405, 1433, 0, "ming", "ming", P("组织下西洋的明朝"), [("emperor_ming_003", "开启航海活动的明成祖"), ("emperor_ming_005", "第七次航行结束时的明宣宗")], "郑和下西洋为长期外交与航海活动，不把航线或朝贡关系误作领土主权转移。", "researched-265-1405")
    add_simple("event_ming_010", 1408, None, 0, "ming", "ming", P(), [("emperor_ming_003", "修纂《永乐大典》的明成祖")], "《永乐大典》修纂是文化工程。", "researched-266-1408")
    add_simple("event_ming_011", 1421, None, 0, "ming", "ming", P(), [("emperor_ming_003", "迁都北京的明成祖")], "1421年迁都改变首都，不改变明朝主权疆域。", "researched-267-1421")
    add_simple("event_ming_012", 1424, 1435, 0, "ming", "ming", P(), [("emperor_ming_004", "仁宗朝的明仁宗"), ("emperor_ming_005", "宣宗朝的明宣宗")], "仁宣之治是跨两朝的治理阶段，不构成单次疆域变化。", "researched-268-1424")
    add_simple("event_ming_015", 1457, None, 0, "ming", "ming", P(), [("emperor_ming_007", "被废的明代宗"), ("emperor_ming_008", "复辟的明英宗")], "夺门之变改变皇位继承，不形成新的政权边界。", "researched-270-1457")
    add_simple("event_ming_016", 1524, None, 0, "ming", "ming", P(), [("emperor_ming_012", "大礼议时期的明世宗")], "大礼议为皇统与礼制争论，不构成疆域变化。", "researched-271-1524")
    add_simple("event_ming_017", 1550, 1567, 0, "ming", "ming", P("组织沿海抗倭的明朝"), [("emperor_ming_012", "嘉靖朝的明世宗")], "嘉靖倭患与抗倭是流动海上武装、沿海防务与多次战事的组合，不虚构倭寇的稳定主权边界。", "researched-272-1550")
    add_simple("event_ming_wokou_war", 1553, None, 10, "ming", "ming", P("组织东南海防的明朝"), [("emperor_ming_012", "东南抗倭时期的明世宗")], "倭患是流动海上武装与沿海治安危机，并无可验证的稳定主权边界。", "researched-411-1553-wokou")
    add_simple("event_ming_019", 1572, 1582, 0, "ming", "ming", P(), [("emperor_ming_014", "张居正辅政时期的明神宗")], "张居正改革与一条鞭法是制度、财政改革，不构成1572年的疆域交接。", "researched-274-1572")
    add_simple("event_ming_021", 1604, 1627, 0, "ming", "ming", P(), [("emperor_ming_014", "东林党争初期的明神宗"), ("emperor_ming_015", "泰昌朝的明光宗"), ("emperor_ming_016", "天启朝的明熹宗")], "东林党争是明朝内部政治冲突，不构成稳定疆域转移。", "researched-277-1604")
    add_simple("event_ming_023", 1621, 1627, 0, "ming", "ming", P(), [("emperor_ming_016", "魏忠贤专权时期的明熹宗")], "魏忠贤专权是明廷内部权力结构问题。", "researched-280-1621")
    add_simple("event_ming_024", 1627, None, 0, "ming", "ming", P(), [("emperor_ming_017", "诛魏忠贤的明思宗")], "崇祯诛魏忠贤是宫廷政治清算。", "researched-281-1627")
    add_simple("event_ming_028", 1628, 1644, 0, "ming", "ming", P("面对农民起义的明朝"), [("emperor_ming_017", "起义初期的明思宗")], "李自成、张献忠起义在1628年尚未形成可稳定绘制的政权疆域；不把后来大顺或大西的范围倒灌到起事年份。", "researched-282-1628", [person("ming_lizicheng", "农民起义领袖"), person("ming_zhangxianzhong", "农民起义领袖")])
    add_simple("event_ming_025", 1637, None, 0, "ming", "ming", P(), [("emperor_ming_017", "《天工开物》刊行时的明思宗")], "《天工开物》刊行是科技文化事件。", "researched-284-1637")
    add_simple("event_ming_026", 1638, 1644, 0, "ming", "ming", P(), [("emperor_ming_017", "灾荒与疫病时期的明思宗")], "明末大旱与鼠疫是社会灾害过程，不构成单次政权疆域交接。", "researched-285-1638")

    # Foreign military and diplomatic events whose counterparts have exact
    # source-backed event-year geometries.
    add_simple("event_ming_013", 1449, None, 0, "ming", "ming", [relation("ming", "primary", "土木堡之变中的明朝"), relation("four_oirats", "opponent", "也先统率的卫拉特诸部")], [("emperor_ming_006", "亲征并被俘的明英宗"), ("emperor_ming_007", "危局中即位的明代宗"), ("ruler_four_oirats_esen", "击败明军的卫拉特领袖也先")], "土木堡之变是边境军事惨败与皇帝被俘，并未使卫拉特获得可稳定确认的明朝主权疆域。", "researched-269-1449", [person("ming_wangzhen", "随军的司礼监太监", "ming")])
    add_simple("event_ming_014", 1449, None, 10, "ming", "ming", [relation("ming", "primary", "北京保卫战中的明朝"), relation("four_oirats", "opponent", "进攻北京的卫拉特军")], [("emperor_ming_007", "主持北京防务的明代宗"), ("emperor_ming_006", "仍被卫拉特扣留的明英宗"), ("ruler_four_oirats_esen", "进攻北京的卫拉特领袖也先")], "北京保卫战阻止卫拉特攻占京师，未发生可验证的稳定政权疆域转移。", "researched-269-1449", [person("ming_yuqian", "组织北京防务的兵部尚书", "ming")])
    add_simple("event_ming_018", 1571, None, 0, "ming", "ming", [relation("ming", "primary", "实行封贡互市的明朝"), relation("mongol_khanate", "context", "封贡互市的蒙古一方；直接行动者为土默特部领袖俺答汗")], [("emperor_ming_013", "批准封贡互市的明穆宗"), ("ruler_mongol_altan_khan", "与明议和的俺答汗")], "俺答封贡是明与蒙古诸部的边贸、册封安排；并未形成1571年可证实的主权边界交接。", "researched-273-1571")
    add_simple("event_ming_020", 1592, 1600, 0, "ming", "ming", [relation("ming", "primary", "万历援朝与平叛中的明朝"), relation("joseon", "ally", "壬辰战争中共同抗日的朝鲜王朝"), relation("warring_states_japan", "opponent", "丰臣秀吉发动的侵朝军")], [("emperor_ming_014", "万历三大征时期的明神宗"), ("ruler_joseon_seonjo", "向明求援的朝鲜宣祖"), ("ruler_warring_japan_hideyoshi", "发动侵朝战争的丰臣秀吉")], "万历三大征是宁夏、朝鲜、播州等多战区军事行动的合称；不把阶段性战线或行军路线伪造为单次稳定国界变动。", "researched-276-1592")
    add_simple("event_ming_022", 1619, None, 0, "ming", "ming", [relation("ming", "primary", "萨尔浒之战中的明朝"), relation("later_jin", "opponent", "努尔哈赤统率的后金")], [("emperor_ming_014", "下令征伐的明神宗"), ("emperor_qing_001", "统率后金军的努尔哈赤")], "萨尔浒之战是辽东战局重大转折，但1619年未发生可用该战单独界定的稳定主权边界交接。", "researched-279-1619")

    # Territorial handovers carry explicit full-map before/after states.
    special = {
        "event_ming_001": {
            "year": 1368, "end": None, "sequence": 0, "timeline": "ming", "primary": "ming",
            "relations": [relation("ming", "primary", "1368年建立的明朝"), relation("yuan", "target", "退出中原的元朝中央政权"), relation("northern_yuan", "context", "北撤后延续的元廷")],
            "terms": [("emperor_ming_001", "称帝建明的朱元璋"), ("emperor_yuan_012", "退出大都的元惠宗")],
            "people": [person("ming_xuda", "北伐主将", "ming"), person("ming_changyuchun", "北伐主将", "ming"), person("ming_liuji", "开国谋臣", "ming")],
            "basis": "1368年朱元璋建明、元廷退出大都，元朝在中原的统治终结。前图保留元朝中央政权；后图以明与北元并存的完整政局表示，不把北元消失或并入明朝。",
            "before": ("建明之前", 1352, 0, "researched-258-1352", ["yuan"]),
            "after": ("建明与元廷北撤之后", 1368, 0, "researched-259-1368", ["ming", "northern_yuan"]),
        },
        "event_ming_027": {
            "year": 1640, "end": 1642, "sequence": 0, "timeline": "ming", "primary": "ming",
            "relations": [relation("ming", "primary", "松锦之战中的明朝"), relation("qing", "opponent", "松锦战场上的清朝")],
            "terms": [("emperor_ming_017", "统筹辽东战局的明思宗"), ("ruler_qing_huangtaiji", "发动松锦攻势的清太宗")],
            "people": [person("ming_hongchengchou", "松锦战场的明军统帅", "ming")],
            "basis": "1640—1642年松锦之战结束后，明军在关外的成体系防线崩溃，清军取得进一步南下条件。以战前1640与战后1642的独立整图呈现并存政权状态，不将辽东战场的具体前线虚构为精确国界。",
            "before": ("松锦决战之前", 1640, 0, "researched-286-1640", ["ming", "qing"]),
            "after": ("松锦之战结束后", 1642, 10, "researched-461-1642-songjin-after", ["ming", "qing"]),
        },
        "event_ming_029": {
            "year": 1644, "end": None, "sequence": 0, "timeline": "ming", "primary": "dashun",
            "relations": [relation("dashun", "primary", "攻入北京的大顺政权"), relation("ming", "target", "1644年北京陷落后覆亡的明朝中央政权"), relation("qing", "context", "同年关外并存、随后入关的清朝")],
            "terms": [("ruler_dashun_lizicheng", "攻入北京的大顺皇帝李自成"), ("emperor_ming_017", "北京失陷后自缢的明思宗")],
            "people": [person("ming_wusangui", "驻守山海关的明将", "ming")],
            "basis": "1644年四月李自成入北京、崇祯帝自缢，明朝中央政权覆亡。前图为1643年明、清、大顺并存；后图移除明朝，不提前加入六月才建立的弘光朝廷。",
            "before": ("北京陷落之前", 1643, 0, "researched-287-1643", ["ming", "dashun", "qing"]),
            "after": ("北京陷落后", 1644, 10, "researched-458-1644-post-beijing-fall", ["dashun", "qing"]),
        },
        "event_nanming_001": {
            "year": 1644, "end": 1645, "sequence": 30, "timeline": "qing", "primary": "nanming",
            "relations": [relation("nanming", "primary", "南京建立的弘光朝廷"), relation("dashun", "opponent", "仍控制北京及西北部分地区的大顺"), relation("qing", "opponent", "已入关并与南明争夺全国的清朝")],
            "terms": [("emperor_nanming_001", "在南京即位的弘光帝"), ("ruler_dashun_lizicheng", "当时仍在位的大顺皇帝"), ("emperor_qing_003", "顺治初年的清世祖"), ("ruler_qing_dorgon", "主导入关军事的清摄政王")],
            "people": [],
            "basis": "1644年六月弘光朝廷在南京建立。前图是北京陷落后的大顺、清并存状态；后图加入南明弘光政权，明确使用相邻1645年来源范围的过渡概略，且不保留已覆亡的明朝中央政权。",
            "before": ("弘光朝廷建立之前", 1644, 10, "researched-458-1644-post-beijing-fall", ["dashun", "qing"]),
            "after": ("弘光朝廷建立之后", 1644, 30, "researched-459-1644-hongguang-founding", ["nanming", "dashun", "qing"]),
        },
        "event_nanming_002": {
            "year": 1645, "end": None, "sequence": 0, "timeline": "qing", "primary": "qing",
            "relations": [relation("qing", "primary", "攻取江北的清朝"), relation("nanming", "target", "扬州失守时的弘光政权")],
            "terms": [("emperor_qing_003", "顺治初年的清世祖"), ("ruler_qing_dorgon", "指挥南下战略的清摄政王"), ("emperor_nanming_001", "弘光朝廷的弘光帝")],
            "people": [person("ming_shikefa", "扬州守军统帅", "nanming")],
            "basis": "1645年扬州失守发生在清军南下、弘光政权退却的过程中。前图为弘光建立后的1644年完整政局；后图为1645年独立来源全图，不把屠杀地点抽象为局部地图补丁。",
            "before": ("清军南下江北之前", 1644, 30, "researched-459-1644-hongguang-founding", ["nanming", "dashun", "qing"]),
            "after": ("扬州失守后", 1645, 0, "researched-289-1645", ["qing", "nanming"]),
        },
        "event_nanming_006": {
            "year": 1646, "end": 1662, "sequence": 0, "timeline": "qing", "primary": "qing",
            "relations": [relation("qing", "primary", "追击并处决永历帝的清朝"), relation("nanming", "target", "1662年终结的永历朝廷")],
            "terms": [("emperor_qing_004", "永历帝遇害时的清圣祖"), ("emperor_nanming_004", "流亡至缅甸后被杀的永历帝")],
            "people": [person("ming_wusangui", "将永历帝押回并处死的清军将领", "qing")],
            "basis": "1662年永历帝在昆明遇害，南明大陆皇帝政权终结。前图保留1646年的南明与清并存状态；后图为1662年独立来源全图并移除来源中滞后的南明标签，不把南明旧地自动并入清朝。",
            "before": ("永历政权终结之前", 1646, 0, "researched-290-1646", ["nanming", "qing"]),
            "after": ("永历帝遇害后", 1662, 10, "researched-460-1662-post-yongli", ["qing"]),
        },
    }

    add_simple("event_nanming_003", 1645, None, 10, "qing", "qing", [relation("qing", "primary", "嘉定屠杀中的清朝军事占领者"), relation("nanming", "target", "嘉定事件时仍在抵抗的南明政权")], [("emperor_qing_003", "顺治初年的清世祖"), ("ruler_qing_dorgon", "主导南下政策的清摄政王"), ("emperor_nanming_001", "弘光政权的弘光帝")], "嘉定三屠是1645年清军占领过程中的暴行；同年整图已经在扬州失守事件中表现政局转折，本事件不伪造第二套无法由史料区分的同年疆域边界。", "researched-289-1645")
    add_simple("event_nanming_004", 1645, 1662, 20, "qing", "nanming", [relation("nanming", "primary", "隆武、永历及郑氏抗清活动所依托的南明政权"), relation("qing", "opponent", "南明长期抗清的对手")], [("emperor_nanming_002", "建立隆武朝廷的隆武帝"), ("emperor_nanming_004", "后期坚持抗清的永历帝"), ("emperor_qing_003", "长期南征初期的清世祖"), ("emperor_qing_004", "永历末期的清圣祖")], "隆武朝廷与郑成功抗清是跨越多年的政治军事过程，不能把其各阶段流动控制线压缩成1645年的单一疆域转移。", "researched-289-1645", [person("ming_zhengchenggong", "南明抗清将领与郑氏集团领袖", "nanming")])
    add_simple("event_nanming_005", 1646, 1647, 10, "qing", "nanming", [relation("nanming", "primary", "绍武、永历并立时的南明诸朝廷"), relation("qing", "opponent", "乘南明内部分立继续南下的清朝")], [("emperor_nanming_003", "广州短暂即位的绍武帝"), ("emperor_nanming_004", "继起的永历帝"), ("emperor_qing_003", "1646年的清世祖"), ("ruler_qing_dorgon", "清军南下时期的摄政王")], "绍武、永历并立体现南明内部皇统竞争；南明作为同一历史统称的区域控制状态不因此在1646年产生可精确绘制的主权分割线。", "researched-290-1646")

    def apply_spec(event_id: str, spec: dict[str, Any]) -> None:
        event = by_event[event_id]
        event.update({
            "year": spec["year"], "endYear": spec["end"], "sequenceInYear": spec["sequence"],
            "timelinePeriodId": spec["timeline"], "primaryPolityId": spec["primary"],
            "polityRelations": spec["relations"], "involvedPolityIds": [row["polityId"] for row in spec["relations"]],
            "participants": ruler_participants(spec["terms"]) + spec["people"],
            "territoryChange": {"mode": spec["mode"], "basisZh": spec["basis"]},
        })
        participant_figures = {row.get("figureId") for row in event["participants"] if row.get("figureId")}
        existing = [figure_id for figure_id in event.get("relatedFigureIds", []) if figure_id in figure_ids and figure_id not in participant_figures]
        people = [row["figureId"] for row in spec["people"] if row.get("figureId")]
        event["relatedFigureIds"] = unique(existing + people)
        kind = spec["maps"][0]
        if kind == "default":
            _, frame_id, year, sequence, focus = spec["maps"]
            event["mapViews"] = {"default": view(event, f"{event_id}-map", f"{event['nameZh']}（{year}）", year, sequence, frame_id, focus)}
        else:
            before_label, before_year, before_seq, before_frame, before_focus = spec["before"]
            after_label, after_year, after_seq, after_frame, after_focus = spec["after"]
            before = view(event, f"{event_id}-before", before_label, before_year, before_seq, before_frame, before_focus)
            after = view(event, f"{event_id}-after", after_label, after_year, after_seq, after_frame, after_focus)
            event["mapViews"] = {"default": after, "before": before, "after": after}

    for event_id, spec in simple.items():
        apply_spec(event_id, spec)
    for event_id, spec in special.items():
        spec = {**spec, "mode": "requires-before-after", "maps": ("before-after",)}
        apply_spec(event_id, spec)

    # Link ruler/figure cards back to their completed events without using the
    # same figure in both ordinary-people and ruler-card slots.
    figure_events: dict[str, list[str]] = {}
    completed_ids = set(simple) | set(special)
    for event_id in completed_ids:
        event = by_event[event_id]
        for participant in event.get("participants", []):
            if participant.get("figureId"):
                figure_events.setdefault(participant["figureId"], []).append(event_id)
        for figure_id in event.get("relatedFigureIds", []):
            figure_events.setdefault(figure_id, []).append(event_id)
    for figure in figures:
        if figure.get("id") in figure_events:
            figure["relatedEventIds"] = unique(list(figure.get("relatedEventIds", [])) + figure_events[figure["id"]])

    # Persist any label/binding edits and keep the compact catalogue in sync.
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, collection in docs.items():
        catalog_ids = []
        for feature in collection.get("features", []):
            props = feature.setdefault("properties", {})
            props["catalogId"] = map_builder.canonical_key(feature)
            catalogue[props["catalogId"]] = feature
            catalog_ids.append(props["catalogId"])
        if frame_id in compact_frames:
            compact_frames[frame_id]["catalogIds"] = catalog_ids
        path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
        path.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)
    save("historical_territories_researched_index.json", frame_index)
    save_compact("territories_gpt_compact.json", compact)
    print(json.dumps({"events": len(completed_ids), "polities": len(polities), "rulers": len(rulers), "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
