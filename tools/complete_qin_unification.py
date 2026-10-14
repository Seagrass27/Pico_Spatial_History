#!/usr/bin/env python3
"""Idempotently add the six separate Qin-unification events.

Each event is a complete unit: source-reviewed chronology, people, time-bound
rulership, explicit political relations, and independently rebuilt pre/post
world maps.  The short-lived Dai regime is represented only as a disclosed
evidence-guided regional-control inference; it is never presented as an exact
source boundary.
"""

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


def upsert(rows: list[dict[str, Any]], additions: list[dict[str, Any]]) -> None:
    positions = {row.get("id"): index for index, row in enumerate(rows) if isinstance(row.get("id"), str)}
    for row in additions:
        if row["id"] in positions:
            rows[positions[row["id"]]] = row
        else:
            positions[row["id"]] = len(rows)
            rows.append(row)


def extend_unique(target: list[str], values: list[str]) -> None:
    for value in values:
        if value not in target:
            target.append(value)


def map_view(
    *,
    view_id: str,
    label: str,
    year: int,
    sequence: int,
    frame_id: str,
    focus: list[str],
    represented: list[str],
) -> dict[str, Any]:
    return {
        "id": view_id,
        "label": label,
        "year": year,
        "snapshotYear": year,
        "snapshotSequenceInYear": sequence,
        "frameId": frame_id,
        "focusPolityIds": focus,
        "representedPolityIds": represented,
    }


def territorial_event(
    *,
    event_id: str,
    name: str,
    year: int,
    sequence: int,
    location: str,
    location_coords: list[float] | None,
    short_desc: str,
    detail: str,
    tags: list[str],
    related_event_ids: list[str],
    primary: str,
    relations: list[dict[str, str]],
    participants: list[dict[str, str]],
    before: dict[str, Any],
    after: dict[str, Any],
    basis: str,
) -> dict[str, Any]:
    figures = list(dict.fromkeys(participant["figureId"] for participant in participants if participant.get("figureId")))
    involved = [relation["polityId"] for relation in relations]
    return {
        "id": event_id,
        "nameZh": name,
        "dynastyId": "qin",
        "year": year,
        "endYear": None,
        "type": "military",
        "importance": 5,
        "location": location,
        "locationCoords": location_coords,
        "shortDesc": short_desc,
        "detail": detail,
        "relatedEventIds": related_event_ids,
        "relatedFigureIds": figures,
        "tags": tags,
        "timelinePeriodId": "qin",
        "sequenceInYear": sequence,
        "primaryPolityId": primary,
        "involvedPolityIds": involved,
        "polityRelations": relations,
        "participants": participants,
        "territoryChange": {"mode": "requires-before-after", "basisZh": basis},
        "mapViews": {"default": after, "before": before, "after": after},
    }


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    presence_doc = load("territorial_presence_periods.json")
    frame_index = load("historical_territories_researched_index.json")

    polity_rows = [
        {
            "id": "warring_han",
            "nameZh": "韩国",
            "nameEn": "Han (Warring States)",
            "startYear": -403,
            "endYear": -230,
            "capital": "新郑",
            "capitalCoords": [113.73, 34.40],
            "dynastyId": "qin",
            "color": "#8B6B46",
            "note": "战国七雄之一，前230年为秦首先攻灭。",
        },
        {
            "id": "warring_zhao",
            "nameZh": "赵国",
            "nameEn": "Zhao (Warring States)",
            "startYear": -403,
            "endYear": -228,
            "capital": "邯郸",
            "capitalCoords": [114.49, 36.61],
            "dynastyId": "qin",
            "color": "#885A7A",
            "note": "战国七雄之一，邯郸失守后本部亡于秦；赵嘉在代地维持残余政权至前222年。",
        },
        {
            "id": "dai_zhao",
            "nameZh": "代国",
            "nameEn": "Dai (Zhao remnant)",
            "startYear": -228,
            "endYear": -222,
            "capital": "代地（今河北蔚县一带）",
            "capitalCoords": [114.57, 39.84],
            "dynastyId": "qin",
            "color": "#7D6A9A",
            "note": "赵嘉在赵国本部覆亡后于代地建立的残余政权，前222年为秦所灭。地图仅显示有史料锚点的主要控制区推断。",
        },
        {
            "id": "warring_wei",
            "nameZh": "魏国",
            "nameEn": "Wei (Warring States)",
            "startYear": -403,
            "endYear": -225,
            "capital": "大梁",
            "capitalCoords": [114.30, 34.80],
            "dynastyId": "qin",
            "color": "#3F6E8C",
            "note": "战国七雄之一，前225年大梁陷落、魏王假降秦。",
        },
        {
            "id": "warring_chu",
            "nameZh": "楚国",
            "nameEn": "Chu (Warring States)",
            "startYear": -704,
            "endYear": -223,
            "capital": "寿春",
            "capitalCoords": [116.79, 32.58],
            "dynastyId": "qin",
            "color": "#4D7F65",
            "note": "战国七雄之一，前223年楚王负刍被俘，楚亡于秦。",
        },
        {
            "id": "warring_yan",
            "nameZh": "燕国",
            "nameEn": "Yan (Warring States)",
            "startYear": -1046,
            "endYear": -222,
            "capital": "蓟、后迁辽东",
            "capitalCoords": [116.41, 39.90],
            "dynastyId": "qin",
            "color": "#8B713C",
            "note": "战国七雄之一，燕王喜退守辽东后于前222年被秦所虏。",
        },
        {
            "id": "warring_qi",
            "nameZh": "齐国",
            "nameEn": "Qi (Warring States)",
            "startYear": -1046,
            "endYear": -221,
            "capital": "临淄",
            "capitalCoords": [118.31, 36.83],
            "dynastyId": "qin",
            "color": "#A06B3E",
            "note": "战国七雄之一，前221年齐王建降秦，秦完成对六国的统一。",
        },
    ]
    upsert(polities, polity_rows)
    for polity in polities:
        if polity.get("id") == "qin":
            polity["note"] = "战国西部强国，前221年完成对六国的统一并建立秦帝国。"
        elif polity.get("id") == "xin":
            polity["note"] = "王莽于9年建立的政权，23年为更始政权所取代。"
        elif polity.get("id") == "wuzhou":
            polity["note"] = "武则天于690年改唐为周建立的政权，705年唐朝复辟。"
        elif polity.get("id") == "nanming":
            polity["note"] = "明朝覆亡后南方延续的多个抗清政权的统称，主要存续于1644年至1662年。"

    figure_rows = [
        {
            "id": "qin_yingzheng",
            "dynastyId": "qin",
            "nameZh": "嬴政",
            "nameEn": "Ying Zheng",
            "birthYear": -259,
            "deathYear": -210,
            "domain": "political",
            "tags": ["秦王", "统一六国", "始皇帝"],
            "shortBio": "秦王政，前221年统一六国后称始皇帝，是秦统一战争的最高决策者。",
            "achievements": ["统一六国", "建立皇帝制度", "推行郡县与标准化制度"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_han_king_an",
            "dynastyId": "qin",
            "nameZh": "韩王安",
            "nameEn": "King An of Han",
            "birthYear": None,
            "deathYear": -230,
            "domain": "political",
            "tags": ["韩国末王"],
            "shortBio": "战国韩国末王，前230年为秦所俘，韩国灭亡。",
            "achievements": ["维持韩国末期政权"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_zhao_king_qian",
            "dynastyId": "qin",
            "nameZh": "赵王迁",
            "nameEn": "King Qian of Zhao",
            "birthYear": None,
            "deathYear": None,
            "domain": "political",
            "tags": ["赵国末王"],
            "shortBio": "赵幽缪王，前228年邯郸失守后被秦俘获。",
            "achievements": ["统治赵国末期"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_wei_king_jia",
            "dynastyId": "qin",
            "nameZh": "魏王假",
            "nameEn": "King Jia of Wei",
            "birthYear": None,
            "deathYear": -225,
            "domain": "political",
            "tags": ["魏国末王"],
            "shortBio": "战国魏国末王，秦军决河灌大梁后降秦。",
            "achievements": ["统治魏国末期"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_chu_king_fuchu",
            "dynastyId": "qin",
            "nameZh": "楚王负刍",
            "nameEn": "King Fuchu of Chu",
            "birthYear": None,
            "deathYear": None,
            "domain": "political",
            "tags": ["楚国末王"],
            "shortBio": "战国楚国末王，前223年为秦军所俘。",
            "achievements": ["统治楚国末期"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_yan_king_xi",
            "dynastyId": "qin",
            "nameZh": "燕王喜",
            "nameEn": "King Xi of Yan",
            "birthYear": None,
            "deathYear": None,
            "domain": "political",
            "tags": ["燕国末王"],
            "shortBio": "战国燕国末王，退守辽东后于前222年被秦俘获。",
            "achievements": ["统治燕国末期"],
            "relatedEventIds": [],
        },
        {
            "id": "dai_king_jia",
            "dynastyId": "qin",
            "nameZh": "代王嘉",
            "nameEn": "King Jia of Dai",
            "birthYear": None,
            "deathYear": None,
            "domain": "political",
            "tags": ["赵国残余", "代国"],
            "shortBio": "赵国公子，前228年在代地被拥立为王，维持赵国残余政权至前222年。",
            "achievements": ["维持代地赵国残余政权"],
            "relatedEventIds": [],
        },
        {
            "id": "warring_qi_king_jian",
            "dynastyId": "qin",
            "nameZh": "齐王建",
            "nameEn": "King Jian of Qi",
            "birthYear": None,
            "deathYear": None,
            "domain": "political",
            "tags": ["齐国末王"],
            "shortBio": "战国齐国末王，前221年为秦军所俘，齐亡。",
            "achievements": ["统治齐国末期"],
            "relatedEventIds": [],
        },
        {
            "id": "qin_mengwu",
            "dynastyId": "qin",
            "nameZh": "蒙武",
            "nameEn": "Meng Wu",
            "birthYear": None,
            "deathYear": None,
            "domain": "military",
            "tags": ["秦将", "灭楚"],
            "shortBio": "秦国将领，与王翦共同参与前223年灭楚战争。",
            "achievements": ["参与秦灭楚"],
            "relatedEventIds": [],
        },
    ]
    upsert(figures, figure_rows)

    ruler_rows = [
        {"id": "ruler_qin_yingzheng_king", "figureId": "qin_yingzheng", "polityId": "qin", "authorityType": "sovereign", "nameZh": "嬴政", "titleZh": "秦王", "startYear": -246, "endYear": -221, "eraNames": [], "tags": ["秦王", "统一六国"], "shortDesc": "前246年即秦王，至前221年完成灭齐前一直以秦王身份主持统一战争。", "achievements": ["主持统一六国战争"], "note": ""},
        {"id": "ruler_warring_han_an", "figureId": "warring_han_king_an", "polityId": "warring_han", "authorityType": "sovereign", "nameZh": "韩王安", "titleZh": "韩国君主", "startYear": -238, "endYear": -230, "eraNames": [], "tags": ["韩国末王"], "shortDesc": "韩国末王，前230年降秦。", "achievements": ["统治韩国末期"], "note": ""},
        {"id": "ruler_warring_zhao_qian", "figureId": "warring_zhao_king_qian", "polityId": "warring_zhao", "authorityType": "sovereign", "nameZh": "赵王迁", "titleZh": "赵幽缪王", "startYear": -236, "endYear": -228, "eraNames": [], "tags": ["赵国末王"], "shortDesc": "前228年为秦所俘。", "achievements": ["统治赵国末期"], "note": ""},
        {"id": "ruler_warring_wei_jia", "figureId": "warring_wei_king_jia", "polityId": "warring_wei", "authorityType": "sovereign", "nameZh": "魏王假", "titleZh": "魏国君主", "startYear": -227, "endYear": -225, "eraNames": [], "tags": ["魏国末王"], "shortDesc": "大梁城破后降秦。", "achievements": ["统治魏国末期"], "note": ""},
        {"id": "ruler_warring_chu_fuchu", "figureId": "warring_chu_king_fuchu", "polityId": "warring_chu", "authorityType": "sovereign", "nameZh": "楚王负刍", "titleZh": "楚国君主", "startYear": -227, "endYear": -223, "eraNames": [], "tags": ["楚国末王"], "shortDesc": "前223年为秦军所俘。", "achievements": ["统治楚国末期"], "note": ""},
        {"id": "ruler_warring_yan_xi", "figureId": "warring_yan_king_xi", "polityId": "warring_yan", "authorityType": "sovereign", "nameZh": "燕王喜", "titleZh": "燕国君主", "startYear": -255, "endYear": -222, "eraNames": [], "tags": ["燕国末王"], "shortDesc": "退守辽东后为秦所俘。", "achievements": ["统治燕国末期"], "note": ""},
        {"id": "ruler_dai_jia", "figureId": "dai_king_jia", "polityId": "dai_zhao", "authorityType": "sovereign", "nameZh": "代王嘉", "titleZh": "代王", "startYear": -228, "endYear": -222, "eraNames": [], "tags": ["赵国残余"], "shortDesc": "赵嘉在代地建立的残余政权君主。", "achievements": ["维持代地抗秦政权"], "note": ""},
        {"id": "ruler_warring_qi_jian", "figureId": "warring_qi_king_jian", "polityId": "warring_qi", "authorityType": "sovereign", "nameZh": "齐王建", "titleZh": "齐国君主", "startYear": -264, "endYear": -221, "eraNames": [], "tags": ["齐国末王"], "shortDesc": "前221年为秦所俘。", "achievements": ["统治齐国末期"], "note": ""},
    ]
    upsert(rulers, ruler_rows)
    for ruler in rulers:
        if ruler.get("id") == "emperor_qin_001":
            ruler["figureId"] = "qin_yingzheng"
            ruler["authorityType"] = "emperor"
            ruler["titleZh"] = "始皇帝"
            ruler["startYear"] = -221
            ruler["endYear"] = -210

    qin_ruler = {"figureId": "qin_yingzheng", "role": "秦王、统一战争最高决策者", "polityId": "qin", "rulerTermId": "ruler_qin_yingzheng_king"}
    events_to_add = [
        territorial_event(
            event_id="event_qin_han_conquest", name="秦灭韩", year=-230, sequence=10,
            location="新郑（今河南新郑）", location_coords=[113.73, 34.40],
            short_desc="秦军攻取新郑，俘韩王安，韩国首先覆亡。",
            detail="前230年，秦以韩国地处中原要冲且国力最弱为突破口，攻取新郑并俘韩王安。韩国灭亡切断了关东诸国的联结，为秦分割、各个击破六国创造了条件。",
            tags=["秦统一战争", "灭韩", "战国七雄"], related_event_ids=["event_qin_zhao_conquest"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_han","relationType":"target","role":"被征服的韩国"}],
            participants=[qin_ruler,{"figureId":"warring_han_king_an","role":"韩国末王、被俘者","polityId":"warring_han","rulerTermId":"ruler_warring_han_an"}],
            before=map_view(view_id="event_qin_han_conquest-before",label="秦灭韩之前",year=-231,sequence=0,frame_id="researched-354--231-qin-han-before",focus=["qin","warring_han"],represented=["qin","warring_han"]),
            after=map_view(view_id="event_qin_han_conquest-after",label="秦灭韩之后",year=-230,sequence=10,frame_id="researched-002--230",focus=["qin"],represented=["qin"]),
            basis="前230年秦攻韩、俘韩王安；地图分别展示韩国尚存与其被秦并入后的状态。",
        ),
        territorial_event(
            event_id="event_qin_zhao_conquest", name="秦灭赵", year=-228, sequence=10,
            location="邯郸（今河北邯郸）", location_coords=[114.49, 36.61],
            short_desc="秦军攻陷邯郸、俘赵王迁；赵嘉北走代地延续残余政权。",
            detail="前228年，王翦、羌瘣攻破邯郸，赵王迁被俘，赵国本部覆亡。赵公子嘉北走代地，被拥立为代王，成为赵国残余政权；因此地图同时区分赵国本部被并入秦与代国的后续存在。",
            tags=["秦统一战争", "灭赵", "代国"], related_event_ids=["event_qin_han_conquest","event_qin_wei_conquest"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_zhao","relationType":"target","role":"被征服的赵国本部"},{"polityId":"dai_zhao","relationType":"context","role":"赵嘉在代地建立的残余政权"}],
            participants=[qin_ruler,{"figureId":"qin_wangjian","role":"秦军主将","polityId":"qin"},{"figureId":"warring_zhao_king_qian","role":"赵国末王、被俘者","polityId":"warring_zhao","rulerTermId":"ruler_warring_zhao_qian"},{"figureId":"dai_king_jia","role":"北走代地、后为代王","polityId":"dai_zhao","rulerTermId":"ruler_dai_jia"}],
            before=map_view(view_id="event_qin_zhao_conquest-before",label="秦灭赵之前",year=-230,sequence=10,frame_id="researched-002--230",focus=["qin","warring_zhao"],represented=["qin","warring_zhao"]),
            after=map_view(view_id="event_qin_zhao_conquest-after",label="秦灭赵之后",year=-228,sequence=10,frame_id="researched-349--228-qin-zhao-after",focus=["qin","dai_zhao"],represented=["qin","dai_zhao"]),
            basis="前228年邯郸失守、赵王迁被俘；赵嘉在代地建立残余政权，代国区域以明确披露的史料约束推断呈现。",
        ),
        territorial_event(
            event_id="event_qin_wei_conquest", name="秦灭魏", year=-225, sequence=10,
            location="大梁（今河南开封）", location_coords=[114.30, 34.80],
            short_desc="王贲决河灌大梁，魏王假降，魏国覆亡。",
            detail="前225年，王贲引黄河、鸿沟水灌魏都大梁，城垣崩坏，魏王假降。魏的灭亡使秦进一步控制中原东部，为随后灭楚、灭燕与灭齐扫清道路。",
            tags=["秦统一战争", "灭魏", "大梁"], related_event_ids=["event_qin_zhao_conquest","event_qin_chu_conquest"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_wei","relationType":"target","role":"被征服的魏国"}],
            participants=[qin_ruler,{"figureId":"qin_wangben","role":"秦军主将","polityId":"qin"},{"figureId":"warring_wei_king_jia","role":"魏国末王、降者","polityId":"warring_wei","rulerTermId":"ruler_warring_wei_jia"}],
            before=map_view(view_id="event_qin_wei_conquest-before",label="秦灭魏之前",year=-226,sequence=0,frame_id="researched-350--226-qin-zhao-before-wei",focus=["qin","warring_wei"],represented=["qin","warring_wei","dai_zhao"]),
            after=map_view(view_id="event_qin_wei_conquest-after",label="秦灭魏之后",year=-225,sequence=10,frame_id="researched-351--225-qin-wei-after",focus=["qin"],represented=["qin","dai_zhao"]),
            basis="前225年王贲决河灌大梁，魏王假降；前后图分别保留魏国与秦继承魏地后的状态。",
        ),
        territorial_event(
            event_id="event_qin_chu_conquest", name="秦灭楚", year=-223, sequence=10,
            location="寿春（今安徽寿县一带）", location_coords=[116.79, 32.58],
            short_desc="王翦、蒙武破楚军，俘楚王负刍，楚国覆亡。",
            detail="前223年，秦军在王翦、蒙武统率下击破楚军，俘楚王负刍。楚是六国中疆域最广、抵抗最久的强国，其覆亡使秦在东南方向取得决定性优势。",
            tags=["秦统一战争", "灭楚", "王翦"], related_event_ids=["event_qin_wei_conquest","event_qin_yan_dai_conquest"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_chu","relationType":"target","role":"被征服的楚国"}],
            participants=[qin_ruler,{"figureId":"qin_wangjian","role":"秦军主将","polityId":"qin"},{"figureId":"qin_mengwu","role":"秦军将领","polityId":"qin"},{"figureId":"warring_chu_king_fuchu","role":"楚国末王、被俘者","polityId":"warring_chu","rulerTermId":"ruler_warring_chu_fuchu"}],
            before=map_view(view_id="event_qin_chu_conquest-before",label="秦灭楚之前",year=-224,sequence=0,frame_id="researched-352--224-qin-wei-before-chu",focus=["qin","warring_chu"],represented=["qin","warring_chu","dai_zhao"]),
            after=map_view(view_id="event_qin_chu_conquest-after",label="秦灭楚之后",year=-223,sequence=10,frame_id="researched-353--223-qin-chu-after",focus=["qin"],represented=["qin","dai_zhao","warring_yan"]),
            basis="前223年楚王负刍被俘，楚亡；前后图分别表现楚尚存与秦继承楚地后的状态。",
        ),
        territorial_event(
            event_id="event_qin_yan_dai_conquest", name="秦灭燕、代", year=-222, sequence=10,
            location="辽东、代地", location_coords=None,
            short_desc="王贲先俘燕王喜，继而攻代俘代王嘉；燕与赵国残余皆亡。",
            detail="前222年，王贲攻入辽东，俘燕王喜，燕国灭亡；随后回师攻代，俘代王嘉。此役结束了燕国与赵国残余政权的抵抗，齐成为最后尚存的战国大国。",
            tags=["秦统一战争", "灭燕", "灭代"], related_event_ids=["event_qin_chu_conquest","event_qin_qi_conquest"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_yan","relationType":"target","role":"被征服的燕国"},{"polityId":"dai_zhao","relationType":"target","role":"被征服的代国（赵国残余）"}],
            participants=[qin_ruler,{"figureId":"qin_wangben","role":"秦军主将","polityId":"qin"},{"figureId":"warring_yan_king_xi","role":"燕国末王、被俘者","polityId":"warring_yan","rulerTermId":"ruler_warring_yan_xi"},{"figureId":"dai_king_jia","role":"代国君主、被俘者","polityId":"dai_zhao","rulerTermId":"ruler_dai_jia"}],
            before=map_view(view_id="event_qin_yan_dai_conquest-before",label="秦灭燕、代之前",year=-223,sequence=10,frame_id="researched-353--223-qin-chu-after",focus=["qin","warring_yan","dai_zhao"],represented=["qin","warring_yan","dai_zhao"]),
            after=map_view(view_id="event_qin_yan_dai_conquest-after",label="秦灭燕、代之后",year=-222,sequence=10,frame_id="researched-355--222-qin-yan-dai-after",focus=["qin"],represented=["qin","warring_qi"]),
            basis="前222年燕王喜与代王嘉先后被俘；前后图分别表现燕、代尚存与其灭亡后的状态。",
        ),
        territorial_event(
            event_id="event_qin_qi_conquest", name="秦灭齐、统一六国", year=-221, sequence=10,
            location="临淄（今山东淄博临淄）", location_coords=[118.31, 36.83],
            short_desc="王贲自燕南下攻齐，俘齐王建，秦完成统一六国。",
            detail="前221年，秦将王贲由燕地南下攻齐，齐王建被俘。齐亡标志着秦先后灭韩、赵、魏、楚、燕、齐的统一战争完成，战国长期分裂局面结束。",
            tags=["秦统一战争", "灭齐", "统一六国"], related_event_ids=["event_qin_yan_dai_conquest","event_qin_003"], primary="qin",
            relations=[{"polityId":"qin","relationType":"primary","role":"秦"},{"polityId":"warring_qi","relationType":"target","role":"被征服的齐国"}],
            participants=[qin_ruler,{"figureId":"qin_wangben","role":"秦军主将","polityId":"qin"},{"figureId":"warring_qi_king_jian","role":"齐国末王、被俘者","polityId":"warring_qi","rulerTermId":"ruler_warring_qi_jian"}],
            before=map_view(view_id="event_qin_qi_conquest-before",label="秦灭齐之前",year=-222,sequence=10,frame_id="researched-355--222-qin-yan-dai-after",focus=["qin","warring_qi"],represented=["qin","warring_qi"]),
            after=map_view(view_id="event_qin_qi_conquest-after",label="秦灭齐、统一六国之后",year=-221,sequence=10,frame_id="researched-003--221",focus=["qin"],represented=["qin"]),
            basis="前221年齐王建被俘，齐亡；前后图分别表现齐尚存与秦完成六国统一后的状态。",
        ),
    ]
    upsert(events, events_to_add)

    event_ids = [event["id"] for event in events_to_add]
    related_by_figure = {
        "qin_yingzheng": event_ids,
        "qin_wangjian": ["event_qin_zhao_conquest", "event_qin_chu_conquest"],
        "qin_wangben": ["event_qin_wei_conquest", "event_qin_yan_dai_conquest", "event_qin_qi_conquest"],
        "qin_mengwu": ["event_qin_chu_conquest"],
        "warring_han_king_an": ["event_qin_han_conquest"],
        "warring_zhao_king_qian": ["event_qin_zhao_conquest"],
        "warring_wei_king_jia": ["event_qin_wei_conquest"],
        "warring_chu_king_fuchu": ["event_qin_chu_conquest"],
        "warring_yan_king_xi": ["event_qin_yan_dai_conquest"],
        "dai_king_jia": ["event_qin_zhao_conquest", "event_qin_yan_dai_conquest"],
        "warring_qi_king_jian": ["event_qin_qi_conquest"],
    }
    for figure in figures:
        if figure.get("id") in related_by_figure:
            figure.setdefault("relatedEventIds", [])
            extend_unique(figure["relatedEventIds"], related_by_figure[figure["id"]])

    binding_rows = [
        ("researched-354--231-qin-han-before", "cliopatria-655", "qin"), ("researched-354--231-qin-han-before", "cliopatria-740", "warring_han"),
        ("researched-002--230", "cliopatria-778", "qin"), ("researched-002--230", "cliopatria-784", "warring_zhao"),
        ("researched-349--228-qin-zhao-after", "transition-qin-after-zhao--228", "qin"), ("researched-349--228-qin-zhao-after", "inferred-dai--228", "dai_zhao"),
        ("researched-350--226-qin-zhao-before-wei", "transition-qin-after-zhao--226", "qin"), ("researched-350--226-qin-zhao-before-wei", "cliopatria-581", "warring_wei"), ("researched-350--226-qin-zhao-before-wei", "inferred-dai--226", "dai_zhao"),
        ("researched-351--225-qin-wei-after", "transition-qin-after-wei--225", "qin"), ("researched-351--225-qin-wei-after", "inferred-dai--225", "dai_zhao"),
        ("researched-352--224-qin-wei-before-chu", "transition-qin-after-wei--224", "qin"), ("researched-352--224-qin-wei-before-chu", "cliopatria-795", "warring_chu"), ("researched-352--224-qin-wei-before-chu", "inferred-dai--224", "dai_zhao"),
        ("researched-353--223-qin-chu-after", "transition-qin-after-chu--223", "qin"), ("researched-353--223-qin-chu-after", "cliopatria-590", "warring_yan"), ("researched-353--223-qin-chu-after", "inferred-dai--223", "dai_zhao"),
        ("researched-355--222-qin-yan-dai-after", "cliopatria-832", "qin"), ("researched-355--222-qin-yan-dai-after", "cliopatria-830", "warring_qi"),
        ("researched-003--221", "cliopatria-832", "qin"),
    ]
    bindings_doc.setdefault("bindings", [])
    existing = {(row.get("frameId"), row.get("featureId"), row.get("polityId")) for row in bindings_doc["bindings"] if isinstance(row, dict)}
    for frame_id, feature_id, polity_id in binding_rows:
        if (frame_id, feature_id, polity_id) not in existing:
            bindings_doc["bindings"].append({"frameId": frame_id, "featureId": feature_id, "polityId": polity_id})

    # A short-lived residual regime must stay spatially visible in every
    # intervening Qin event map.  The end is exclusive: the default map for
    # its final conquest event is the independently rebuilt post-event state;
    # the preceding view still displays Dai as a target.
    presence_doc.setdefault("periods", [])
    dai_period = {
        "id": "dai-zhao-remnant-228-222",
        "polityId": "dai_zhao",
        "timelinePeriodIds": ["qin"],
        "startYear": -228,
        "startSequenceInYear": 10,
        "endYear": -222,
        "endSequenceInYear": 10,
        "endInclusive": False,
        "presenceMode": "continuous-regional-control",
        "representationLabelZh": "代地赵国残余政权主要控制区（推断，非精确国界）",
        "transitionEventId": "event_qin_zhao_conquest",
        "historicalBasis": "前228年赵国本部覆亡后，赵嘉北走代地并被拥立为代王；至前222年为秦所灭。地图按史料锚点显示持续的主要控制区推断，不宣称精确边界。",
    }
    period_positions = {
        row.get("id"): index
        for index, row in enumerate(presence_doc["periods"])
        if isinstance(row, dict) and isinstance(row.get("id"), str)
    }
    if dai_period["id"] in period_positions:
        presence_doc["periods"][period_positions[dai_period["id"]]] = dai_period
    else:
        presence_doc["periods"].append(dai_period)

    # These original source-derived frames predate the explicit snapshot
    # metadata contract.  Their features already use the same event year;
    # registering it on the index makes the provenance check deterministic.
    snapshot_years = {
        "researched-002--230": -230,
        "researched-003--221": -221,
    }
    for frame in frame_index.get("frames", []):
        if isinstance(frame, dict) and frame.get("id") in snapshot_years:
            frame["snapshotYear"] = snapshot_years[frame["id"]]
            frame.setdefault("snapshotSequenceInYear", 0)

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)
    save("historical_territories_researched_index.json", frame_index)
    print(json.dumps({"events": event_ids, "polities": [row["id"] for row in polity_rows], "rulers": [row["id"] for row in ruler_rows], "bindingCount": len(binding_rows)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
