#!/usr/bin/env python3
"""Apply the first source-reviewed Han event-completion batch.

This migration is deliberately idempotent.  It adds only events whose dates,
actors, and map states have been checked against the primary-source baseline,
then binds the generated full-map features to their canonical app polities.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


def read(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def write(name: str, data: Any) -> None:
    (ASSETS / name).write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


def add_by_id(rows: list[dict[str, Any]], additions: list[dict[str, Any]]) -> None:
    known = {row["id"] for row in rows}
    for row in additions:
        if row["id"] not in known:
            rows.append(row)
            known.add(row["id"])


def add_related_event(figures: list[dict[str, Any]], figure_id: str, event_id: str) -> None:
    figure = next(row for row in figures if row["id"] == figure_id)
    figure.setdefault("relatedEventIds", [])
    if event_id not in figure["relatedEventIds"]:
        figure["relatedEventIds"].append(event_id)


def make_view(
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


def add_binding(
    bindings: list[dict[str, str]], frame_id: str, polity_id: str, names: set[str]
) -> None:
    path = ASSETS / "historical_territories_researched" / f"{frame_id}.geojson"
    frame = json.loads(path.read_text(encoding="utf-8"))
    matches = [
        feature["properties"]["id"]
        for feature in frame["features"]
        if feature.get("properties", {}).get("nameZh") in names
    ]
    if len(matches) != 1:
        raise ValueError(f"{frame_id}: expected one feature named {sorted(names)}, found {matches}")
    candidate = {"frameId": frame_id, "featureId": matches[0], "polityId": polity_id}
    if candidate not in bindings:
        bindings.append(candidate)


def main() -> None:
    polities = read("polities_full.json")
    figures = read("figures_full.json")
    rulerships = read("rulerships_full.json")
    events = read("events_full.json")
    binding_index = read("territory_polity_bindings.json")

    add_by_id(polities, [
        {
            "id": "nanyue",
            "nameZh": "南越国",
            "nameEn": "Nanyue",
            "startYear": -204,
            "endYear": -111,
            "capital": "番禺",
            "capitalCoords": [113.27, 23.13],
            "dynastyId": "han",
            "color": "#8D6E63",
            "chgisRegions": [],
            "note": "秦末赵佗据岭南建立的南越国。前111年为汉武帝所灭，岭南改置郡县。",
        },
        {
            "id": "minyue",
            "nameZh": "闽越（东越）",
            "nameEn": "Minyue (Eastern Yue)",
            "startYear": -202,
            "endYear": -110,
            "capital": "冶县一带",
            "capitalCoords": [119.3, 26.08],
            "dynastyId": "han",
            "color": "#6D8C77",
            "chgisRegions": [],
            "note": "西汉东南沿海的越人政权。前110年东越王馀善败亡，汉廷迁徙其民并改置郡县。",
        },
        {
            "id": "wiman_joseon",
            "nameZh": "卫氏朝鲜",
            "nameEn": "Wiman Joseon",
            "startYear": -195,
            "endYear": -108,
            "capital": "王险城",
            "capitalCoords": [125.75, 39.02],
            "dynastyId": "han",
            "color": "#64748B",
            "chgisRegions": [],
            "note": "由卫满建立的朝鲜半岛北部政权。前108年为汉武帝所灭，汉朝设置乐浪等四郡。",
        },
        {
            "id": "dayuan",
            "nameZh": "大宛",
            "nameEn": "Dayuan",
            "startYear": -300,
            "endYear": -101,
            "capital": "贰师城一带",
            "capitalCoords": [71.78, 40.5],
            "dynastyId": "han",
            "color": "#9A7D4F",
            "chgisRegions": [],
            "note": "费尔干纳盆地的城邦政权。前101年李广利远征后与西汉重新通使，不纳入汉朝直辖疆域。",
        },
    ])

    add_by_id(figures, [
        {
            "id": "xiongnu_junchen_chanyu",
            "dynastyId": "han",
            "nameZh": "军臣单于",
            "nameEn": "Junchen Chanyu",
            "birthYear": None,
            "deathYear": -126,
            "domain": "ruler",
            "tags": ["匈奴", "马邑之谋"],
            "shortBio": "冒顿之后的匈奴单于。马邑之谋时识破汉军伏击而撤退，汉匈关系由此走向长期大战。",
            "achievements": ["维持匈奴对北方草原的控制", "避开马邑伏击"],
            "relatedEventIds": ["event_xihan_mayi_ambush"],
        },
        {
            "id": "nanyue_zhaojiande",
            "dynastyId": "han",
            "nameZh": "赵建德",
            "nameEn": "Zhao Jiande",
            "birthYear": None,
            "deathYear": -111,
            "domain": "ruler",
            "tags": ["南越", "汉武帝"],
            "shortBio": "南越末代君主。吕嘉发动政变后被拥立，前111年南越为汉军平定时被俘。",
            "achievements": ["南越末期在位"],
            "relatedEventIds": ["event_xihan_nanyue_fall"],
        },
        {
            "id": "nanyue_lvjia",
            "dynastyId": "han",
            "nameZh": "吕嘉",
            "nameEn": "Lü Jia",
            "birthYear": None,
            "deathYear": -111,
            "domain": "politician",
            "tags": ["南越", "丞相"],
            "shortBio": "南越丞相。反对赵兴内附汉朝，发动政变并拥立赵建德，后为汉军所平。",
            "achievements": ["主导南越末期政变"],
            "relatedEventIds": ["event_xihan_nanyue_fall"],
        },
        {
            "id": "minyue_zou_yushan",
            "dynastyId": "han",
            "nameZh": "驺余善",
            "nameEn": "Zou Yushan",
            "birthYear": None,
            "deathYear": -110,
            "domain": "ruler",
            "tags": ["闽越", "东越"],
            "shortBio": "闽越（东越）末期统治者。与汉朝冲突后，前110年汉军入境，政权终结。",
            "achievements": ["闽越末期统治"],
            "relatedEventIds": ["event_xihan_minyue_fall"],
        },
        {
            "id": "wiman_joseon_uggeo",
            "dynastyId": "han",
            "nameZh": "右渠王",
            "nameEn": "King Ugeo",
            "birthYear": None,
            "deathYear": -108,
            "domain": "ruler",
            "tags": ["卫氏朝鲜", "汉武帝"],
            "shortBio": "卫氏朝鲜末王。前108年汉军攻破王险城后，卫氏朝鲜覆亡。",
            "achievements": ["卫氏朝鲜末期在位"],
            "relatedEventIds": ["event_xihan_wiman_joseon_fall"],
        },
        {
            "id": "han_liguangli",
            "dynastyId": "han",
            "nameZh": "李广利",
            "nameEn": "Li Guangli",
            "birthYear": None,
            "deathYear": None,
            "domain": "military",
            "tags": ["大宛", "西域"],
            "shortBio": "汉武帝时将领，奉命远征大宛，攻克贰师城后获得汗血马并重开通使。",
            "achievements": ["远征大宛", "取得汗血马、重开通使"],
            "relatedEventIds": ["event_xihan_dayuan_campaign"],
        },
        {
            "id": "han_machao",
            "dynastyId": "han",
            "nameZh": "马超",
            "nameEn": "Ma Chao",
            "birthYear": 176,
            "deathYear": 222,
            "domain": "military",
            "tags": ["潼关", "关中联军"],
            "shortBio": "东汉末关中军阀。211年与韩遂等起兵抗曹，在潼关之战失败。",
            "achievements": ["参与关中联军", "后归附刘备"],
            "relatedEventIds": ["event_donghan_tongpass"],
        },
        {
            "id": "han_hansui",
            "dynastyId": "han",
            "nameZh": "韩遂",
            "nameEn": "Han Sui",
            "birthYear": None,
            "deathYear": 215,
            "domain": "military",
            "tags": ["潼关", "凉州"],
            "shortBio": "东汉末凉州军阀。211年与马超等组成关中联军，在潼关之战败于曹操。",
            "achievements": ["长期据有凉州部分地区"],
            "relatedEventIds": ["event_donghan_tongpass"],
        },
    ])

    add_by_id(rulerships, [
        {
            "id": "ruler_xiongnu_junchen",
            "figureId": "xiongnu_junchen_chanyu",
            "polityId": "xiongnu",
            "authorityType": "sovereign",
            "nameZh": "军臣单于",
            "titleZh": "匈奴单于",
            "startYear": -161,
            "endYear": -126,
            "eraNames": [],
            "tags": ["匈奴"],
            "shortDesc": "马邑之谋时的匈奴单于。",
            "achievements": [],
            "note": "年代为通行纪年范围。",
        },
        {
            "id": "ruler_nanyue_zhaojiande",
            "figureId": "nanyue_zhaojiande",
            "polityId": "nanyue",
            "authorityType": "sovereign",
            "nameZh": "赵建德",
            "titleZh": "南越王",
            "startYear": -112,
            "endYear": -111,
            "eraNames": [],
            "tags": ["南越"],
            "shortDesc": "南越末代君主。",
            "achievements": [],
            "note": "吕嘉政变后被拥立。",
        },
        {
            "id": "ruler_minyue_zou_yushan",
            "figureId": "minyue_zou_yushan",
            "polityId": "minyue",
            "authorityType": "sovereign",
            "nameZh": "驺余善",
            "titleZh": "东越王",
            "startYear": -135,
            "endYear": -110,
            "eraNames": [],
            "tags": ["闽越"],
            "shortDesc": "闽越（东越）末期统治者。",
            "achievements": [],
            "note": "前110年政权终结。",
        },
        {
            "id": "ruler_wiman_joseon_uggeo",
            "figureId": "wiman_joseon_uggeo",
            "polityId": "wiman_joseon",
            "authorityType": "sovereign",
            "nameZh": "右渠王",
            "titleZh": "卫氏朝鲜王",
            "startYear": -141,
            "endYear": -108,
            "eraNames": [],
            "tags": ["卫氏朝鲜"],
            "shortDesc": "卫氏朝鲜末王。",
            "achievements": [],
            "note": "起始年采用通行约年；前108年为汉所灭。",
        },
    ])

    add_by_id(events, [
        {
            "id": "event_xihan_mayi_ambush",
            "nameZh": "马邑之谋",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": -133,
            "endYear": None,
            "sequenceInYear": 0,
            "type": "military",
            "importance": 4,
            "location": "马邑",
            "locationCoords": [113.1, 39.4],
            "shortDesc": "汉武帝在马邑设伏邀击匈奴，军臣单于识破后撤退。",
            "detail": "元光二年，汉廷以马邑商人诱匈奴军臣单于入塞，并布置大军伏击。单于察觉异常后撤退，伏击未成。此后汉匈和亲关系实质破裂，双方转入长期大规模战争。",
            "relatedEventIds": ["event_xihan_011"],
            "relatedFigureIds": ["han_liuche", "xiongnu_junchen_chanyu"],
            "tags": ["马邑", "汉匈战争"],
            "primaryPolityId": "xihan",
            "polityRelations": [
                {"polityId": "xihan", "relationType": "primary", "role": "策划伏击的西汉朝廷"},
                {"polityId": "xiongnu", "relationType": "opponent", "role": "识破伏击并撤退的匈奴"},
            ],
            "involvedPolityIds": ["xihan", "xiongnu"],
            "participants": [
                {"figureId": "han_liuche", "polityId": "xihan", "rulerTermId": "emperor_xihan_005", "role": "决策伏击的汉武帝"},
                {"figureId": "xiongnu_junchen_chanyu", "polityId": "xiongnu", "rulerTermId": "ruler_xiongnu_junchen", "role": "匈奴单于"},
            ],
            "territoryChange": {"mode": "no-territorial-change", "basisZh": "马邑伏击未形成稳定疆域转移，使用同年完整政局快照。"},
            "mapViews": {"default": make_view("event_xihan_mayi_ambush-map", "马邑之谋时的西汉与匈奴", -133, 0, "researched-533--133-mayi", ["xihan", "xiongnu"], ["xihan", "xiongnu"])},
        },
        {
            "id": "event_xihan_nanyue_fall",
            "nameZh": "汉灭南越，置岭南诸郡",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": -111,
            "endYear": None,
            "sequenceInYear": 0,
            "type": "military",
            "importance": 5,
            "location": "番禺、岭南",
            "locationCoords": [113.27, 23.13],
            "shortDesc": "汉军平定南越，岭南改置郡县；闽越仍暂存，构成下一阶段的独立地图状态。",
            "detail": "元鼎六年，路博德、杨仆等率军攻入岭南，南越丞相吕嘉与赵建德被平。汉廷随后在原南越地置南海、苍梧、郁林、合浦、交趾、九真、日南等郡。闽越（东越）当时尚未覆亡，故地图将这两次变化分开呈现。",
            "relatedEventIds": ["event_xihan_minyue_fall"],
            "relatedFigureIds": ["han_liuche", "nanyue_zhaojiande", "nanyue_lvjia", "minyue_zou_yushan"],
            "tags": ["南越", "岭南", "汉武帝"],
            "primaryPolityId": "xihan",
            "polityRelations": [
                {"polityId": "xihan", "relationType": "primary", "role": "平定岭南并置郡的西汉"},
                {"polityId": "nanyue", "relationType": "target", "role": "前111年覆亡的南越国"},
                {"polityId": "minyue", "relationType": "context", "role": "南越覆亡后仍暂存的闽越（东越）"},
            ],
            "involvedPolityIds": ["xihan", "nanyue", "minyue"],
            "participants": [
                {"figureId": "han_liuche", "polityId": "xihan", "rulerTermId": "emperor_xihan_005", "role": "下令南征的汉武帝"},
                {"figureId": "nanyue_zhaojiande", "polityId": "nanyue", "rulerTermId": "ruler_nanyue_zhaojiande", "role": "南越末代君主"},
                {"figureId": "nanyue_lvjia", "polityId": "nanyue", "role": "南越丞相、抗汉主导者"},
            ],
            "territoryChange": {"mode": "requires-before-after", "basisZh": "前111年南越覆亡、岭南改置汉郡；前后图将南越的消失与闽越尚存的短暂中间状态分别呈现。"},
            "mapViews": {
                "default": make_view("event_xihan_nanyue_fall-after", "汉灭南越后、闽越尚存", -110, 0, "researched-529--110-after-nanyue", ["xihan", "minyue"], ["xihan", "minyue"]),
                "before": make_view("event_xihan_nanyue_fall-before", "汉灭南越之前", -111, 0, "researched-528--111-before-nanyue", ["xihan", "nanyue", "minyue"], ["xihan", "nanyue", "minyue"]),
                "after": make_view("event_xihan_nanyue_fall-after", "汉灭南越后、闽越尚存", -110, 0, "researched-529--110-after-nanyue", ["xihan", "minyue"], ["xihan", "minyue"]),
            },
        },
        {
            "id": "event_xihan_minyue_fall",
            "nameZh": "汉平闽越（东越）",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": -110,
            "endYear": None,
            "sequenceInYear": 10,
            "type": "military",
            "importance": 4,
            "location": "闽越、东越",
            "locationCoords": [119.3, 26.08],
            "shortDesc": "汉军入东越，驺余善政权终结，东南沿海纳入汉朝郡县体系。",
            "detail": "元封元年冬，汉廷遣军进入东越，东越王驺余善败亡。随后汉廷迁徙部分东越民众，并调整东南沿海的郡县治理。该事件承接南越覆亡，是汉武帝南方经营完成的重要节点。",
            "relatedEventIds": ["event_xihan_nanyue_fall"],
            "relatedFigureIds": ["han_liuche", "minyue_zou_yushan"],
            "tags": ["闽越", "东越", "汉武帝"],
            "primaryPolityId": "xihan",
            "polityRelations": [
                {"polityId": "xihan", "relationType": "primary", "role": "平定东越的西汉朝廷"},
                {"polityId": "minyue", "relationType": "target", "role": "前110年终结的闽越（东越）"},
            ],
            "involvedPolityIds": ["xihan", "minyue"],
            "participants": [
                {"figureId": "han_liuche", "polityId": "xihan", "rulerTermId": "emperor_xihan_005", "role": "下令平东越的汉武帝"},
                {"figureId": "minyue_zou_yushan", "polityId": "minyue", "rulerTermId": "ruler_minyue_zou_yushan", "role": "东越王"},
            ],
            "territoryChange": {"mode": "requires-before-after", "basisZh": "前110年闽越（东越）政权终结，东南沿海改入汉朝郡县；使用同年先后两张完整地图。"},
            "mapViews": {
                "default": make_view("event_xihan_minyue_fall-after", "汉平闽越之后", -110, 10, "researched-530--110-after-minyue", ["xihan"], ["xihan"]),
                "before": make_view("event_xihan_minyue_fall-before", "汉平闽越之前", -110, 0, "researched-529--110-after-nanyue", ["xihan", "minyue"], ["xihan", "minyue"]),
                "after": make_view("event_xihan_minyue_fall-after", "汉平闽越之后", -110, 10, "researched-530--110-after-minyue", ["xihan"], ["xihan"]),
            },
        },
        {
            "id": "event_xihan_wiman_joseon_fall",
            "nameZh": "汉灭卫氏朝鲜，设四郡",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": -108,
            "endYear": None,
            "sequenceInYear": 0,
            "type": "military",
            "importance": 4,
            "location": "王险城、朝鲜半岛北部",
            "locationCoords": [125.75, 39.02],
            "shortDesc": "汉军攻灭卫氏朝鲜，在当地设置乐浪、玄菟、真番、临屯四郡。",
            "detail": "元封三年，汉军攻破王险城，卫氏朝鲜覆亡。汉廷在其故地设置乐浪、玄菟、真番、临屯四郡，东汉以前其中部分郡治与辖境多有调整。地图只呈现前108年政权终结和汉四郡建立时的总体控制转移，不把后世郡界倒灌到该时点。",
            "relatedEventIds": [],
            "relatedFigureIds": ["han_liuche", "wiman_joseon_uggeo"],
            "tags": ["卫氏朝鲜", "汉四郡", "东北"],
            "primaryPolityId": "xihan",
            "polityRelations": [
                {"polityId": "xihan", "relationType": "primary", "role": "设置四郡的西汉朝廷"},
                {"polityId": "wiman_joseon", "relationType": "target", "role": "前108年覆亡的卫氏朝鲜"},
            ],
            "involvedPolityIds": ["xihan", "wiman_joseon"],
            "participants": [
                {"figureId": "han_liuche", "polityId": "xihan", "rulerTermId": "emperor_xihan_005", "role": "下令东征的汉武帝"},
                {"figureId": "wiman_joseon_uggeo", "polityId": "wiman_joseon", "rulerTermId": "ruler_wiman_joseon_uggeo", "role": "卫氏朝鲜末王"},
            ],
            "territoryChange": {"mode": "requires-before-after", "basisZh": "前108年卫氏朝鲜覆亡，汉廷设置四郡；后图将同年汉朝与卫氏朝鲜来源多边形合并为汉朝行政控制范围。"},
            "mapViews": {
                "default": make_view("event_xihan_wiman_joseon_fall-after", "汉置四郡之后", -108, 10, "researched-532--108-after-wiman", ["xihan"], ["xihan"]),
                "before": make_view("event_xihan_wiman_joseon_fall-before", "汉灭卫氏朝鲜之前", -108, 0, "researched-531--108-before-wiman", ["xihan", "wiman_joseon"], ["xihan", "wiman_joseon"]),
                "after": make_view("event_xihan_wiman_joseon_fall-after", "汉置四郡之后", -108, 10, "researched-532--108-after-wiman", ["xihan"], ["xihan"]),
            },
        },
        {
            "id": "event_xihan_dayuan_campaign",
            "nameZh": "李广利伐大宛",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": -101,
            "endYear": None,
            "sequenceInYear": 0,
            "type": "military",
            "importance": 4,
            "location": "大宛、贰师城",
            "locationCoords": [71.78, 40.5],
            "shortDesc": "李广利远征大宛，取得汗血马并恢复西汉与中亚的通使。",
            "detail": "太初四年，李广利第二次远征大宛，围贰师城并迫使大宛交出良马。西汉并未将大宛纳入直辖版图；此役的历史意义在于西域交通、军事威慑与对中亚诸国关系的重建。",
            "relatedEventIds": ["event_xihan_020"],
            "relatedFigureIds": ["han_liuche", "han_liguangli"],
            "tags": ["大宛", "汗血马", "西域"],
            "primaryPolityId": "xihan",
            "polityRelations": [
                {"polityId": "xihan", "relationType": "primary", "role": "远征大宛的西汉"},
                {"polityId": "dayuan", "relationType": "opponent", "role": "遭受远征、后与汉重新通使的大宛"},
            ],
            "involvedPolityIds": ["xihan", "dayuan"],
            "participants": [
                {"figureId": "han_liuche", "polityId": "xihan", "rulerTermId": "emperor_xihan_005", "role": "下令远征的汉武帝"},
                {"figureId": "han_liguangli", "polityId": "xihan", "role": "远征统帅"},
            ],
            "territoryChange": {"mode": "no-territorial-change", "basisZh": "远征后未形成西汉对大宛的稳定直辖领土转移，使用同年完整政局快照。"},
            "mapViews": {"default": make_view("event_xihan_dayuan_campaign-map", "李广利伐大宛时的西域政局", -101, 0, "researched-534--101-dayuan", ["xihan", "dayuan"], ["xihan", "dayuan"])},
        },
        {
            "id": "event_donghan_tongpass",
            "nameZh": "潼关之战，曹操击败关中联军",
            "dynastyId": "han",
            "timelinePeriodId": "han",
            "year": 211,
            "endYear": None,
            "sequenceInYear": 0,
            "type": "military",
            "importance": 4,
            "location": "潼关、渭南",
            "locationCoords": [110.25, 34.55],
            "shortDesc": "曹操在潼关、渭南一线击败马超、韩遂等关中联军，巩固关中方向控制。",
            "detail": "建安十六年，马超、韩遂等在关中起兵。曹操渡渭水、离间马超与韩遂，最终击破联军。联军属于临时军事联盟，并非具有稳定、可精确界定疆域的单一国家政权；因此地图呈现曹操势力与东汉名义朝廷的完整同年格局，人物关系明确保留马超、韩遂的参战身份。",
            "relatedEventIds": ["event_donghan_028"],
            "relatedFigureIds": ["han_caocao", "han_liuxie", "han_machao", "han_hansui"],
            "tags": ["潼关", "马超", "韩遂", "关中"],
            "primaryPolityId": "cao_cao_regime",
            "polityRelations": [
                {"polityId": "cao_cao_regime", "relationType": "primary", "role": "出兵关中的曹操势力"},
                {"polityId": "donghan", "relationType": "context", "role": "名义上的东汉朝廷"},
            ],
            "involvedPolityIds": ["cao_cao_regime", "donghan"],
            "participants": [
                {"figureId": "han_caocao", "polityId": "cao_cao_regime", "rulerTermId": "ruler_cao_cao_regime_caocao", "role": "曹军统帅"},
                {"figureId": "han_liuxie", "polityId": "donghan", "rulerTermId": "emperor_donghan_014", "role": "东汉皇帝"},
                {"figureId": "han_machao", "role": "关中联军主要将领"},
                {"figureId": "han_hansui", "role": "关中联军主要将领"},
            ],
            "territoryChange": {"mode": "no-territorial-change", "basisZh": "潼关之战击破的是临时关中联军，未在该单一时点形成可精确确认的新独立政权疆域，使用同年完整政局快照。"},
            "mapViews": {"default": make_view("event_donghan_tongpass-map", "潼关之战时的关中政局", 211, 0, "researched-535-211-tongpass", ["cao_cao_regime", "donghan"], ["cao_cao_regime", "donghan"])},
        },
    ])

    for event_id, figure_id in [
        ("event_xihan_mayi_ambush", "han_liuche"),
        ("event_xihan_nanyue_fall", "han_liuche"),
        ("event_xihan_minyue_fall", "han_liuche"),
        ("event_xihan_wiman_joseon_fall", "han_liuche"),
        ("event_xihan_dayuan_campaign", "han_liuche"),
        ("event_donghan_tongpass", "han_caocao"),
    ]:
        add_related_event(figures, figure_id, event_id)

    bindings = binding_index.setdefault("bindings", [])
    for frame_id, polity_id, names in [
        ("researched-533--133-mayi", "xihan", {"西汉"}),
        ("researched-533--133-mayi", "xiongnu", {"匈奴"}),
        ("researched-528--111-before-nanyue", "xihan", {"西汉"}),
        ("researched-528--111-before-nanyue", "nanyue", {"南越"}),
        ("researched-528--111-before-nanyue", "minyue", {"闽越", "閩越"}),
        ("researched-529--110-after-nanyue", "xihan", {"西汉"}),
        ("researched-529--110-after-nanyue", "minyue", {"闽越（东越）"}),
        ("researched-530--110-after-minyue", "xihan", {"西汉"}),
        ("researched-531--108-before-wiman", "xihan", {"西汉"}),
        ("researched-531--108-before-wiman", "wiman_joseon", {"卫氏朝鲜"}),
        ("researched-532--108-after-wiman", "xihan", {"西汉"}),
        ("researched-535-211-tongpass", "cao_cao_regime", {"曹操势力"}),
        ("researched-535-211-tongpass", "donghan", {"东汉"}),
    ]:
        add_binding(bindings, frame_id, polity_id, names)

    # Cliopatria has no Dayuan feature for -101.  Do not release an event
    # whose opponent cannot be represented and focused on a map; it remains
    # in the source baseline for the next evidence-backed map pass.
    deferred_ids = {"dayuan", "han_liguangli", "event_xihan_dayuan_campaign"}
    polities[:] = [row for row in polities if row["id"] not in deferred_ids]
    figures[:] = [row for row in figures if row["id"] not in deferred_ids]
    events[:] = [row for row in events if row["id"] not in deferred_ids]
    for figure in figures:
        if isinstance(figure.get("relatedEventIds"), list):
            figure["relatedEventIds"] = [event_id for event_id in figure["relatedEventIds"] if event_id not in deferred_ids]

    events.sort(key=lambda row: (row.get("year", 0), row.get("sequenceInYear", 0), row["id"]))
    polities.sort(key=lambda row: (row.get("startYear", 0), row["id"]))
    figures.sort(key=lambda row: row["id"])
    rulerships.sort(key=lambda row: (row.get("startYear", 0), row["id"]))
    binding_index["bindings"] = sorted(
        bindings, key=lambda row: (row["frameId"], row["polityId"], row["featureId"])
    )

    write("events_full.json", events)
    write("figures_full.json", figures)
    write("polities_full.json", polities)
    write("rulerships_full.json", rulerships)
    write("territory_polity_bindings.json", binding_index)


if __name__ == "__main__":
    main()
