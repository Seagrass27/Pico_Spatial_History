#!/usr/bin/env python3
"""Complete the Chu-Han, Han (including Xin), and Three Kingdoms event scope.

This is an idempotent, reviewable data migration.  It does not create map
geometry: every referenced frame is either a same-year fact frame or one of
the documented transition frames made by ``build_transition_event_frame.py``.

Run only after the named transition frames exist:

    /private/tmp/geoenv/bin/python tools/complete_chuhan_han_sanguo.py
"""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
TARGET_DYNASTIES = {"han", "xin", "sanguo"}
TARGET_PERIODS = {"chu_han_transition", "han", "three_kingdoms"}


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def upsert(records: list[dict[str, Any]], record: dict[str, Any]) -> None:
    for index, current in enumerate(records):
        if current.get("id") == record["id"]:
            records[index] = {**current, **record}
            return
    records.append(record)


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def participant(figure_id: str | None, polity_id: str | None, role: str, ruler_term_id: str | None = None) -> dict[str, str | None]:
    result: dict[str, str | None] = {"role": role}
    if figure_id:
        result["figureId"] = figure_id
    if polity_id:
        result["polityId"] = polity_id
    if ruler_term_id:
        result["rulerTermId"] = ruler_term_id
    return result


def polity(
    polity_id: str, name_zh: str, name_en: str, start: int, end: int, capital: str,
    dynasty_id: str, color: str, note: str,
) -> dict[str, Any]:
    return {
        "id": polity_id, "nameZh": name_zh, "nameEn": name_en,
        "startYear": start, "endYear": end, "capital": capital,
        "dynastyId": dynasty_id, "color": color, "chgisRegions": [], "note": note,
    }


def figure(
    figure_id: str, dynasty_id: str, name: str, bio: str, *,
    domain: str = "politician", tags: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "id": figure_id, "dynastyId": dynasty_id, "nameZh": name, "nameEn": name,
        "birthYear": None, "deathYear": None, "domain": domain,
        "tags": tags or [], "shortBio": bio, "achievements": [], "relatedEventIds": [],
    }


def ruler(
    term_id: str, figure_id: str, polity_id: str, authority_type: str, name: str, title: str,
    start: int, end: int, short_desc: str,
) -> dict[str, Any]:
    return {
        "id": term_id, "figureId": figure_id, "polityId": polity_id,
        "authorityType": authority_type, "nameZh": name, "titleZh": title,
        "startYear": start, "endYear": end, "eraNames": [], "tags": [],
        "shortDesc": short_desc, "achievements": [], "note": "",
    }


def historical_event(
    event_id: str, dynasty_id: str, period_id: str, year: int, sequence: int, name: str,
    event_type: str, short_desc: str, detail: str, location: str, coords: list[float],
    figures: list[str], tags: list[str], end_year: int | None = None,
) -> dict[str, Any]:
    return {
        "id": event_id, "dynastyId": dynasty_id, "timelinePeriodId": period_id,
        "primaryPolityId": None, "involvedPolityIds": [], "polityRelations": [],
        "year": year, "sequenceInYear": sequence, "endYear": end_year,
        "nameZh": name, "type": event_type, "importance": 5,
        "location": location, "locationCoords": coords,
        "shortDesc": short_desc, "detail": detail,
        "relatedFigureIds": figures, "participants": [], "mapViews": {},
        "tags": tags, "relatedEventIds": [],
    }


def main() -> None:
    events: list[dict[str, Any]] = load("events_full.json")
    figures: list[dict[str, Any]] = load("figures_full.json")
    polities: list[dict[str, Any]] = load("polities_full.json")
    rulers: list[dict[str, Any]] = load("rulerships_full.json")
    bindings: dict[str, Any] = load("territory_polity_bindings.json")
    frame_index: dict[str, Any] = load("historical_territories_researched_index.json")

    # These polity records distinguish a political entity from its later
    # dynastic name.  In particular, Cao Cao's government is not called Cao
    # Wei before Cao Pi's 220 accession.
    for item in [
        polity("cao_cao_regime", "曹操势力", "Cao Cao forces", 196, 220, "许县（许都）", "han", "#806E58", "196年迎献帝后形成的北方实际军政势力；220年曹丕建魏后由曹魏承接。"),
        polity("dongzhuo_regime", "董卓势力", "Dong Zhuo forces", 189, 192, "洛阳（189—190）／长安（190—192）", "han", "#7D5E4B", "董卓以凉州军控制朝廷的实际军政势力；不等同于东汉的全部法统疆域。"),
        polity("sun_ce_regime", "孙策江东势力", "Sun Ce's Jiangdong forces", 195, 200, "吴郡、会稽", "han", "#4E7A7A", "孙策渡江、经营江东至其遇刺身亡的军政势力；200年由孙权承继。"),
        polity("jin_principality", "晋国", "Kingdom of Jin", 264, 265, "洛阳", "sanguo", "#756A50", "司马昭于264年进爵晋王所形成的政治实体；265年司马炎受禅建西晋后由西晋承接。"),
        polity("liubiao_regime", "刘表荆州势力", "Liu Biao's Jingzhou forces", 190, 208, "襄阳", "han", "#7F8664", "刘表入主荆州后形成的地方军政势力；208年刘表卒、刘琮继任并降曹，政权随之瓦解。"),
        polity("liubei_regime", "刘备势力", "Liu Bei forces", 201, 221, "新野（201—208）／成都（214年后）", "han", "#B86952", "刘备自201年依附刘表、屯新野起形成独立军政集团；221年称帝建立蜀汉后由蜀汉承接。"),
        polity("green_forest", "绿林军", "Green Forest forces", 17, 25, "南阳一带", "xin", "#6C8A5A", "新莽末年重要反莽武装集团，后拥立刘玄。"),
        polity("red_eyebrows", "赤眉军", "Red Eyebrows forces", 18, 27, "关东、长安", "xin", "#A5664B", "新莽末年重要反莽武装集团；不等同于稳定疆域国家。"),
        polity("gengshi_han", "玄汉", "Gengshi Han", 23, 25, "长安", "xin", "#B8855C", "刘玄建立的更始政权，23年取代新朝，25年覆亡。"),
        polity("wei_xiao_regime", "隗嚣政权", "Wei Xiao regime", 23, 33, "天水", "han", "#8D735B", "东汉统一战争中的陇右割据政权。"),
        polity("chengjia", "成家", "Chengjia", 25, 36, "成都", "han", "#786352", "公孙述据蜀建立的政权，36年为东汉所灭。"),
        polity("northern_xiongnu", "北匈奴", "Northern Xiongnu", 48, 91, "漠北", "han", "#6B7B8E", "南北匈奴分裂后仍与东汉对峙的北匈奴集团。"),
        polity("qiang_confederation", "羌部联盟", "Qiang groups", 107, 118, "河湟、西北", "han", "#84725B", "东汉中期西北羌部反复起事所涉诸部，非单一稳定国家。"),
    ]:
        upsert(polities, item)

    # Name policy: preserve a formal historical state name (汉、魏、蜀汉等),
    # while personal military-political actors without an independent formal
    # state title use the single, neutral suffix “势力”.  The same name is used
    # by polity cards, relations, map labels, and the expanded-map legend.
    force_name_patches = {
        "yuanshao_regime": ("袁绍势力", "Yuan Shao forces", "东汉末年北方的重要军阀势力；关东诸侯联军与其后袁绍的北方根据地均以独立说明呈现。"),
        "sun_wu_regime": ("孙权江东势力", "Sun Quan's Jiangdong forces", "孙权承继孙策旧部后形成的江东军政势力；222年脱离魏臣属、229年称帝建立孙吴。"),
        "liubei_regime": ("刘备势力", "Liu Bei forces", "刘备自201年依附刘表、屯新野起形成独立军政集团；221年称帝建立蜀汉后由蜀汉承接。"),
        "wei_xiao_regime": ("隗嚣势力", "Wei Xiao forces", "东汉统一战争中的陇右割据势力。"),
    }
    for polity_id, (name_zh, name_en, note) in force_name_patches.items():
        upsert(polities, {"id": polity_id, "nameZh": name_zh, "nameEn": name_en, "note": note})

    # Cao Wei begins with Cao Pi's accession in 220.  Earlier data used 196
    # as a convenience start for Cao Cao's northern regime, which made the two
    # distinct polities appear concurrently in the event cards and maps.
    upsert(polities, {
        "id": "caowei",
        "startYear": 220,
        "capital": "洛阳",
        "dynastyId": "sanguo",
        "chgisTimeFilter": {"begYr": 220, "endYr": 265},
        "note": "220年曹丕受禅建魏；196—220年的北方实际军政主体另以“曹操势力”记录。",
    })

    # Older ruler rows were useful before people and authority terms were
    # unified.  Every term used by the completed scope now has its own figure.
    for item in [
        figure("han_liuying", "han", "刘盈", "汉惠帝，吕后临朝前的西汉皇帝。", tags=["汉惠帝"]),
        figure("han_liuheng", "han", "刘恒", "汉文帝，文景之治的开端者。", tags=["汉文帝"]),
        figure("han_liuqi", "han", "刘启", "汉景帝，平定七国之乱。", tags=["汉景帝"]),
        figure("han_liuche", "han", "刘彻", "汉武帝，西汉中期的皇帝。", tags=["汉武帝"]),
        figure("han_liufuling", "han", "刘弗陵", "汉昭帝，霍光辅政时期的西汉皇帝。", tags=["汉昭帝"]),
        figure("han_liuxun", "han", "刘询", "汉宣帝，昭宣中兴时期的西汉皇帝。", tags=["汉宣帝"]),
        figure("han_liushi", "han", "刘奭", "汉元帝，王昭君出塞时的西汉皇帝。", tags=["汉元帝"]),
        figure("han_ruziying", "han", "刘婴", "孺子婴，王莽摄政时期的西汉末代幼主。", tags=["孺子婴"]),
        figure("xin_wangmang", "xin", "王莽", "西汉外戚，9年称帝建立新朝，23年覆亡。", tags=["新朝皇帝"]),
        figure("han_liuxiu", "han", "刘秀", "光武帝，25年建立东汉并于36年完成统一。", tags=["光武帝"]),
        figure("han_liuzhuang", "han", "刘庄", "汉明帝，东汉中期皇帝。", tags=["汉明帝"]),
        figure("han_liuda", "han", "刘炟", "汉章帝，班超经营西域与《汉书》修撰时期的东汉皇帝。", tags=["汉章帝"]),
        figure("han_liuzhao", "han", "刘肇", "汉和帝，窦宪北伐与班超经营西域时期的东汉皇帝。", tags=["汉和帝"]),
        figure("han_liuhu", "han", "刘祜", "汉安帝，东汉中期皇帝。", tags=["汉安帝"]),
        figure("han_liubao", "han", "刘保", "汉顺帝，外戚与宦官冲突加剧时期的东汉皇帝。", tags=["汉顺帝"]),
        figure("han_liuzhi", "han", "刘志", "汉桓帝，第一次党锢之祸发生时的东汉皇帝。", tags=["汉桓帝"]),
        figure("han_wangkuang", "xin", "王匡", "绿林军主要首领之一，参与拥立更始帝。", tags=["绿林军"]),
        figure("han_fanchong", "xin", "樊崇", "赤眉军首领。", tags=["赤眉军"]),
        figure("han_liuxuan", "xin", "刘玄", "更始帝，23年建立玄汉政权。", tags=["更始帝"]),
        figure("han_liucong", "han", "刘琮", "刘表次子。208年刘表卒后继领荆州，旋向曹操降附。", tags=["荆州继任者", "汉末群雄"]),
    ]:
        upsert(figures, item)

    figure_patches = {
        "emperor_xihan_002": "han_liuying", "emperor_xihan_003": "han_liuheng",
        "emperor_xihan_004": "han_liuqi", "emperor_xihan_005": "han_liuche",
        "emperor_xihan_006": "han_liufuling", "emperor_xihan_008": "han_liuxun",
        "emperor_xihan_009": "han_liushi", "emperor_xihan_013": "han_ruziying",
        "emperor_xin_001": "xin_wangmang", "emperor_donghan_001": "han_liuxiu",
        "emperor_donghan_002": "han_liuzhuang", "emperor_donghan_003": "han_liuda",
        "emperor_donghan_004": "han_liuzhao", "emperor_donghan_006": "han_liuhu",
        "emperor_donghan_008": "han_liubao", "emperor_donghan_011": "han_liuzhi",
    }
    for term in rulers:
        if term["id"] in figure_patches:
            term["figureId"] = figure_patches[term["id"]]

    # Delete the pre-unification duplicate Cao Cao records.  Their replacement
    # carries the correct polity and title for 196–219.
    rulers[:] = [term for term in rulers if term.get("id") not in {"emperor_caowei_001", "ruler_caowei_caocao", "ruler_xijin_simazhao"}]
    for item in [
        ruler("ruler_xihan_lvzhi", "han_lvhou", "xihan", "leader", "吕雉", "皇太后、临朝称制者", -188, -180, "汉惠帝死后临朝称制的西汉实际执政者。"),
        ruler("ruler_green_forest_wangkuang", "han_wangkuang", "green_forest", "leader", "王匡", "绿林军首领", 17, 25, "绿林军主要领袖之一。"),
        ruler("ruler_red_eyebrows_fanchong", "han_fanchong", "red_eyebrows", "leader", "樊崇", "赤眉军首领", 18, 27, "赤眉军首领。"),
        ruler("ruler_gengshi_liuxuan", "han_liuxuan", "gengshi_han", "emperor", "刘玄", "更始帝", 23, 25, "23年建立玄汉的统治者。"),
        ruler("ruler_weixiao", "han_weiao", "wei_xiao_regime", "leader", "隗嚣", "陇右割据领袖", 23, 33, "东汉统一战争中的陇右割据者。"),
        ruler("ruler_chengjia_gongsunshu", "han_gongsunshu", "chengjia", "emperor", "公孙述", "成家皇帝", 25, 36, "据蜀建立成家政权的统治者。"),
        ruler("ruler_sunce_regime_sunce", "han_sunce", "sun_ce_regime", "leader", "孙策", "江东军政领袖", 195, 200, "渡江经营江东，200年遇刺后由孙权承继。"),
        ruler("ruler_cao_cao_regime_caocao", "han_caocao", "cao_cao_regime", "leader", "曹操", "司空、丞相、实际执政者", 196, 220, "迎献帝后掌握东汉军政的实际领袖；不以曹魏名称称其生前政权。"),
        ruler("ruler_liubiao_regime_liubiao", "han_liubiao", "liubiao_regime", "leader", "刘表", "荆州牧、荆州军政领袖", 190, 208, "入主荆州并据有荆襄的地方军政领袖；208年病卒。"),
        ruler("ruler_liubiao_regime_liucong", "han_liucong", "liubiao_regime", "leader", "刘琮", "荆州继任者", 208, 208, "208年刘表卒后继任，旋向曹操降附，刘表荆州势力随之瓦解。"),
        ruler("ruler_liubei_regime", "shu_liubei", "liubei_regime", "leader", "刘备", "客将、军政领袖", 201, 221, "201年依附刘表、屯新野后逐渐形成独立军政集团；221年称帝建蜀汉。"),
        ruler("ruler_jin_principality_simazhao", "jin_simazhao", "jin_principality", "sovereign", "司马昭", "晋王", 264, 265, "264年进爵晋王；265年西晋正式建立前的晋王国统治者。"),
    ]:
        upsert(rulers, item)

    for term in rulers:
        if term.get("id") == "ruler_donghan_dongzhuo":
            term["polityId"] = "dongzhuo_regime"
            term["titleZh"] = "相国、董卓势力实际执政者"
            term["shortDesc"] = "189年至192年以凉州军控制东汉朝廷的实际执政者。"

    # New core entries remove two coverage gaps in Chu-Han and the Sun family
    # succession that previously jumped directly from 196 to Red Cliffs.
    for item in [
        historical_event("event_chuhan_004", "han", "chu_han_transition", -206, 40, "刘邦还定三秦", "military", "刘邦自汉中出兵，平定雍、塞、翟三秦，楚汉战争由此展开。", "刘邦受封汉王后迅速东出，控制关中西部，为其后与项羽长期争战建立根基。", "关中", [108.9, 34.4], ["han_liubang", "han_hanxin"], ["楚汉之争", "关中"]),
        historical_event("event_chuhan_005", "han", "chu_han_transition", -204, 0, "荥阳、成皋相持", "military", "彭城战后，刘邦退守荥阳、成皋，与项羽长期相持。", "楚汉两军围绕荥阳、成皋与敖仓粮道反复争夺，战局从彭城惨败转入长期消耗。", "荥阳、成皋", [113.7, 34.8], ["han_liubang", "qin_xiangyu", "han_hanxin"], ["楚汉之争", "荥阳"]),
        historical_event("event_chuhan_006", "han", "chu_han_transition", -203, 0, "鸿沟议和与刘邦东进", "political", "楚汉约以鸿沟为界，旋即刘邦趁项羽东归继续进军。", "双方一度约定“鸿沟而西为汉、东为楚”；刘邦随后采张良、陈平之议，继续追击项羽。", "鸿沟、荥阳东南", [114.1, 34.7], ["han_liubang", "qin_xiangyu", "han_zhangliang", "han_chenping"], ["楚汉之争", "鸿沟"]),
        historical_event("event_xihan_023", "han", "han", -202, 20, "刘邦称帝，西汉建立", "political", "垓下战后刘邦即皇帝位，定都长安，西汉建立。", "项羽败亡后，刘邦在汜水北岸即皇帝位，汉王政权转为西汉帝国。", "汜水北岸、长安", [113.1, 34.0], ["han_liubang"], ["西汉", "建国"]),
        historical_event("event_sunwu_001", "han", "han", 195, 0, "孙策渡江经营江东", "military", "孙策率部渡江，击败刘繇等，开创江东基业。", "孙策进入江东后逐步控制丹阳、吴郡与会稽，为孙权政权奠定区域基础。", "江东、曲阿", [119.2, 31.9], ["han_sunce"], ["孙策", "江东"]),
        historical_event("event_sunwu_002", "han", "han", 200, 10, "孙策遇刺，孙权继承江东", "political", "孙策遇刺身亡，孙权承继江东军政。", "孙权继承兄长孙策留下的江东集团，随后巩固统治并成为赤壁之战一方主导者。", "吴郡", [120.6, 31.3], ["han_sunce", "wu_sunquan"], ["孙策", "孙权", "江东"]),
        historical_event("event_xin_006", "xin", "han", 18, 0, "赤眉军起事", "military", "樊崇等在琅邪起兵，以赤涂眉，形成赤眉军。", "新莽末年，樊崇等在琅邪一带聚众，以赤色涂眉相识，号称赤眉。赤眉军与17年开始的绿林军并非同一年起兵，后虽同属反新力量，仍分别记录其起事节点与地图。", "琅邪、泰山", [118.2, 35.8], ["han_fanchong", "xin_wangmang"], ["赤眉军", "新莽末乱局", "琅邪"]),
        historical_event("event_donghan_022", "han", "han", 201, 0, "刘备依附刘表，屯新野", "political", "官渡之后刘备南投刘表，获增兵并屯驻新野。", "《三国志·先主传》记曹操破袁绍后南击刘备，刘备遣麋竺、孙乾通报刘表；刘表以宾礼相待，增其兵，使屯新野。刘备此后以新野为据点活动。", "荆州新野", [112.36, 32.52], ["shu_liubei", "han_liubiao", "han_caocao", "han_liuxie"], ["刘备", "刘表", "新野", "荆州"]),
        historical_event("event_donghan_023", "han", "han", 207, 0, "三顾茅庐与隆中对", "political", "刘备在新野三顾诸葛亮，形成联孙抗曹、取荆益的战略构想。", "正史与诸葛亮本人《出师表》均载刘备三顾草庐、咨以当世之事。传统纪年常系于207年；本条以约207年标示战略形成，不将未能精确到月日的记载伪作精确日期。", "荆州隆中、新野", [112.08, 32.08], ["shu_liubei", "shu_zhugeliang", "han_liubiao"], ["刘备", "诸葛亮", "隆中对", "荆州"]),
        historical_event("event_donghan_024", "han", "han", 208, 0, "荆州降曹与刘备南撤", "military", "刘表卒后刘琮降曹；刘备自樊城南撤，曹军追及当阳长坂，刘备后转至夏口。", "208年曹操南征，刘表病卒，刘琮继任后向曹操降附。刘备由樊城南撤，曹军追至当阳长坂；刘备与关羽等会合后转往夏口。这一政局突变直接促成孙刘结盟与赤壁之战。", "襄阳、当阳、夏口", [112.30, 31.10], ["han_liucong", "han_liubiao", "han_caocao", "shu_liubei", "shu_zhugeliang", "han_liuxie"], ["荆州", "刘琮降曹", "长坂", "夏口"]),
    ]:
        upsert(events, item)

    event_by_id = {event["id"]: event for event in events}
    terms_by_id = {term["id"]: term for term in rulers}
    figures_by_id = {item["id"]: item for item in figures}
    frames_by_id = {frame["id"]: frame for frame in frame_index["frames"]}
    frame_by_year = frame_index["eventYearToFrame"]

    # Correct titles and dates that were previously too broad or anachronistic.
    corrections: dict[str, dict[str, Any]] = {
        "event_xihan_001": {"nameZh": "项羽分封诸侯，刘邦受封汉王", "shortDesc": "项羽分封诸侯，自立西楚霸王；刘邦受封汉王，入汉中。", "detail": "分封塑造了短暂的十八诸侯格局，并将刘邦置于汉中、巴蜀；此后刘邦还定三秦，楚汉战争全面展开。", "endYear": None},
        "event_xihan_022": {"year": 9, "endYear": None, "nameZh": "王莽建新，西汉亡", "shortDesc": "王莽于公元9年受禅称帝，建立新朝，西汉至此终结。", "detail": "王莽在长期辅政与操控朝局后，于公元9年以受禅形式称帝、改国号为新。西汉皇统由此终结。原记录将这一事件笼统落在8至9年，现改以正式建国的9年作为事件时点，并将8年的王莽摄政地图保留给此前阶段。"},
        "event_xin_003": {"year": 17, "endYear": None, "nameZh": "绿林军起事", "shortDesc": "王匡、王凤等聚众绿林山，后转据新市、平林，形成反新武装。", "detail": "新莽末年灾荒与社会失序加剧。王匡、王凤等在绿林山聚众，后转据新市、平林，形成绿林军。赤眉军在次年另起于琅邪，虽均为反新力量，不应合并为17年同一起事。"},
        "event_xihan_008": {"nameZh": "置五经博士与儒学官学化", "shortDesc": "汉武帝置五经博士，儒学在官学体系中的地位提高。", "detail": "传统所谓“罢黜百家，独尊儒术”不能简化为单一诏令。前136年置五经博士是儒学官学化的重要节点；太学的设置在前124年，故不与本事件混为同一年。"},
        "event_xihan_009": {"nameZh": "贤良文学等察举取士强化", "shortDesc": "汉武帝时期以贤良、文学等科目征举人才，察举取士逐步制度化。", "detail": "汉代取士制度经历长期发展。本事件仅标示武帝时期贤良、文学等征举对官僚选拔的强化，不将后世成熟的察举制度简单等同于单一的前134年创制。"},
        "event_donghan_004": {"nameZh": "白马寺传说与佛教东传", "shortDesc": "东汉明帝求法、白马寺建寺是佛教早期东传的传统叙事。", "detail": "白马寺与永平求法的具体年代和细节主要见于后世传统；本事件只将其作为佛教在东汉洛阳获得早期官方传播空间的文化节点，不将67年表述为可完全证实的唯一传入时点。"},
        "event_donghan_006": {"year": 111, "endYear": None, "nameZh": "班昭续成《汉书》", "shortDesc": "班固逝世后，班昭续成《汉书》未竟部分，成书约在111年。", "detail": "《汉书》由班固主修，班昭在东观续成其未竟的表、志部分；本事件改为约111年，避免原先82年的错误完成年份。"},
        "event_caowei_003": {"endYear": 217, "nameZh": "建安二十二年大疫", "shortDesc": "217年北方出现严重疫病，社会与军政均受冲击。", "detail": "曹丕《与吴质书》以“建安二十二年，疫疠大行”记其时大疫；事件不再笼统延展至219年。"},
        "event_caowei_001": {"endYear": 219, "nameZh": "曹操推行屯田与北方恢复", "shortDesc": "曹操掌政期间推广军屯、民屯，缓解粮荒并支撑北方战争。", "detail": "东汉末年战乱造成土地荒芜、流民遍野。曹操迎献帝后推广屯田，以军队或流民编屯开垦并由官府统一管理与收租，缓解军粮与民食危机。本事件限定于196至219年的曹操势力阶段；220年后的曹魏另由其自身事件承接。"},
        "event_caowei_002": {"endYear": 210, "nameZh": "汉末医学发展：华佗与张仲景", "shortDesc": "汉末战乱与疫病频发，华佗、张仲景的医学实践与著述影响深远。", "detail": "华佗以外科、针灸与“五禽戏”等见长，麻沸散的细节含有后世传说成分；张仲景在汉末总结伤寒与杂病诊疗经验。该文化事件限定在汉末，不把220年后的曹魏统治者并列为事件时点参与者。"},
        "event_donghan_021": {"sequenceInYear": 10},
        "event_caowei_004": {"sequenceInYear": 20, "nameZh": "曹魏定都洛阳", "shortDesc": "曹丕受禅建魏后迁都洛阳，魏国中央政治中心由许昌转至洛阳。", "detail": "本事件与“曹丕代汉”分开：前者记录汉魏禅代，后者记录新政权确立都城与中央统治中心。"},
        "event_caowei_005": {"sequenceInYear": 30},
        "event_dongwu_001": {"nameZh": "孙权改元黄武，孙吴脱离魏臣属", "shortDesc": "孙权在222年改元黄武，公开脱离对曹魏的臣属关系。", "detail": "孙权先受魏封吴王，后与魏决裂；222年改元黄武标志孙吴作为独立政权的阶段开始，229年再正式称帝。"},
        "event_caowei_010": {"year": 260, "sequenceInYear": 10, "nameZh": "司马昭专权与魏室危机", "shortDesc": "司马昭掌握魏国军政，魏室反抗已难以维持。", "detail": "“司马昭之心，路人皆知”的政治语境与曹髦260年起兵直接相关；原先258年的孤立定年已改正。"},
        "event_caowei_011": {"sequenceInYear": 20},
        "event_shuhan_001": {"shortDesc": "刘备在成都称帝，标举汉统；魏、蜀与孙权江东政权的三方格局进一步形成。", "detail": "221年刘备称帝建立蜀汉；孙权当时尚未称帝，故不将此表述为三国皇帝同时并立。"},
    }
    for event_id, patch in corrections.items():
        event_by_id[event_id].update(patch)

    # Replace all stale Cao Cao term references, including the two long-running
    # cultural/institutional entries that cross 220.
    stale_terms = {"emperor_caowei_001", "ruler_caowei_caocao"}
    for event in events:
        for row in event.get("participants", []):
            if row.get("rulerTermId") in stale_terms:
                row["rulerTermId"] = "ruler_cao_cao_regime_caocao"
                row["polityId"] = "cao_cao_regime"

    # Add or update an event's complete relationship payload.  Existing
    # historical people remain participants; authority terms are made explicit
    # and no longer duplicate a generic emperor entry.
    map_feature_hints = {
        "qin": [
            ("id", "curated-qin-julu-command--207"),
            ("id", "curated-qin-ziying-guanzhong--206"),
            ("sourceName", "Qin Dynasty"),
        ],
        "zhangchu": [("id", "curated-zhangchu-daze-chen--209")],
        "liubang_forces": [("id", "curated-liubang-guanzhong-entry--206")],
        "restored_chu": [("id", "transition-restored-chu--207"), ("id", "transition-restored-chu--206"), ("sourceName", "Western Chu")],
        "han_kingdom": [("id", "derived-han-king--206"), ("id", "transition-han-king--205"), ("id", "transition-han-king--204"), ("id", "transition-han-king--203"), ("id", "transition-han-king--202-pre")],
        "western_chu": [("id", "cliopatria-940"), ("id", "cliopatria-961"), ("id", "transition-western-chu--202-pre"), ("sourceName", "Western Chu")],
        "xihan": [("id", "transition-xihan-8-regency"), ("sourceName", "Han Dynasty")],
        "xin": [("sourceName", "Xin Dynasty")],
        "donghan": [("id", "curated-donghan-xu-abdication-220"), ("id", "transition-donghan-25"), ("sourceName", "Han Dynasty")],
        "green_forest": [("id", "curated-green-forest-core-17")],
        "red_eyebrows": [("id", "curated-red-eyebrows-core-18")],
        "gengshi_han": [("id", "curated-gengshi-kunyang-23"), ("id", "curated-gengshi-changan-23")],
        "shuhan": [("id", "curated-shuhan-chengdu-surrender-263"), ("sourceName", "Shu Han")],
        "jin_principality": [("id", "curated-jin-principality-luoyang-264")],
        "xijin": [("sourceName", "Western Jin")],
        "northern_xiongnu": [("id", "curated-northern-xiongnu-steppe-89")],
        "qiang_confederation": [("id", "curated-qiang-hexihuang-107")],
        "yellow_turban": [("id", "curated-yellow-turban-core-184")],
        "dongzhuo_regime": [("id", "curated-dongzhuo-luoyang-189"), ("id", "curated-dongzhuo-changan-190")],
        "yuanshao_regime": [("id", "curated-guandong-coalition-190"), ("id", "curated-yuanshao-jizhou-196"), ("id", "curated-yuanshao-north-200")],
        "sun_ce_regime": [("id", "curated-sunce-danyang-entry-195"), ("id", "curated-sunce-jiangdong-core-196")],
        "xiongnu": [("sourceName", "Xiongnu")],
        "cao_cao_regime": [("id", "transition-cao-cao-196"), ("sourceName", "Cao Cao")],
        "sun_wu_regime": [("id", "curated-sunquan-jiangdong-core-200"), ("sourceName", "Eastern Wu")],
        "liubiao_regime": [
            ("id", "curated-liubiao-jingzhou-201"),
            ("id", "curated-liubiao-jingzhou-207"),
            ("id", "curated-liubiao-jingzhou-succession-208"),
        ],
        "liubei_regime": [
            ("id", "curated-liubei-xinye-201"),
            ("id", "curated-liubei-xinye-207"),
            ("id", "curated-liubei-changban-retreat-208"),
            ("id", "curated-liubei-xiakou-chibi-208"),
        ],
        # Some source rows remain named after Cao Cao at the 220 transition.
        # The binding function below permits that fallback only from 220 on.
        "caowei": [("sourceName", "Cao Wei"), ("sourceName", "Cao Cao")],
        "dongwu": [("sourceName", "Eastern Wu")],
    }
    binding_records: list[dict[str, Any]] = bindings.setdefault("bindings", [])
    # Repair the older convenience binding that treated source rows named
    # “Cao Cao” as Cao Wei before Cao Pi's accession.  A source frame may be
    # reused by many events, so clean it at the canonical binding layer once.
    binding_records[:] = [
        record for record in binding_records
        if not (
            record.get("polityId") == "caowei"
            and isinstance(record.get("frameId"), str)
            and int(frames_by_id[record["frameId"]]["eventYears"][0]) < 220
        )
    ]
    binding_keys = {(record.get("frameId"), record.get("featureId"), record.get("polityId")) for record in binding_records}

    def ensure_binding(frame_id: str, polity_id: str) -> bool:
        frame = frames_by_id[frame_id]
        path = FRAME_DIR / Path(frame["path"]).name
        feature_rows = load_geojson_cache.setdefault(frame_id, json.loads(path.read_text(encoding="utf-8"))["features"])
        for key, expected in map_feature_hints.get(polity_id, []):
            if (
                polity_id == "caowei"
                and key == "sourceName"
                and expected == "Cao Cao"
                and int(frame["eventYears"][0]) < 220
            ):
                continue
            for feature in feature_rows:
                props = feature["properties"]
                if props.get(key) == expected:
                    value = (frame_id, props["id"], polity_id)
                    if value not in binding_keys:
                        binding_records.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
                        binding_keys.add(value)
                    return True
        return False

    load_geojson_cache: dict[str, list[dict[str, Any]]] = {}

    def make_map(event: dict[str, Any], label: str, candidates: list[str], *, frame_id: str | None = None) -> dict[str, Any]:
        selected_frame = frame_id or frame_by_year[str(event["year"])]
        focus = [polity_id for polity_id in candidates if ensure_binding(selected_frame, polity_id)]
        if not focus:
            raise ValueError(f"{event['id']}: no mappable focus polity in {selected_frame}")
        return {
            "id": f"{event['id']}-map",
            "label": label,
            "year": event["year"],
            "frameId": selected_frame,
            # This is the event's explicit cartographic contract.  It is
            # distinct from a frame merely containing unrelated map features.
            "focusPolityIds": focus,
            "representedPolityIds": focus,
        }

    def complete_event(
        event_id: str, period_id: str, primary: str, relations: list[dict[str, str]],
        authority_terms: list[tuple[str, str]], map_label: str, map_candidates: list[str], *,
        frame_id: str | None = None, comparison: tuple[str, str, list[str]] | None = None,
        extra_people: list[dict[str, str | None]] | None = None,
    ) -> None:
        event = event_by_id[event_id]
        event["timelinePeriodId"] = period_id
        event["primaryPolityId"] = primary
        event["polityRelations"] = relations
        event["involvedPolityIds"] = [item["polityId"] for item in relations]

        current = []
        seen_people: set[tuple[str | None, str | None]] = set()
        authority_roles = dict(authority_terms)
        for item in event.get("participants", []):
            row = deepcopy(item)
            term_id = row.get("rulerTermId")
            if term_id in terms_by_id:
                term = terms_by_id[term_id]
                row["figureId"] = term["figureId"]
                row["polityId"] = term["polityId"]
                # The reviewed event-specific title takes precedence over a
                # generic legacy role such as “当时统治者”.
                if term_id in authority_roles:
                    row["role"] = authority_roles[term_id]
            key = (row.get("figureId"), row.get("rulerTermId"))
            if key not in seen_people:
                current.append(row)
                seen_people.add(key)
        for term_id, role in authority_terms:
            term = terms_by_id[term_id]
            key = (term["figureId"], term_id)
            if key not in seen_people:
                current.append(participant(term["figureId"], term["polityId"], role, term_id))
                seen_people.add(key)
        for row in extra_people or []:
            key = (row.get("figureId"), row.get("rulerTermId"))
            if key not in seen_people:
                current.append(row)
                seen_people.add(key)
        event["participants"] = current
        event["relatedFigureIds"] = list(dict.fromkeys([
            *[item for item in event.get("relatedFigureIds", []) if item in figures_by_id],
            *[row["figureId"] for row in current if row.get("figureId")],
        ]))
        views: dict[str, Any] = {"default": make_map(event, map_label, map_candidates, frame_id=frame_id)}
        if comparison:
            comparison_frame, comparison_label, comparison_candidates = comparison
            comparison_focus = [polity_id for polity_id in comparison_candidates if ensure_binding(comparison_frame, polity_id)]
            if not comparison_focus:
                raise ValueError(f"{event_id}: no comparison focus polity in {comparison_frame}")
            views["comparison"] = {
                "id": f"{event_id}-comparison",
                "label": comparison_label,
                "year": event["year"],
                "frameId": comparison_frame,
                "focusPolityIds": comparison_focus,
                "representedPolityIds": comparison_focus,
            }
        event["mapViews"] = views

    # Chu-Han: precise period order and maps before/after the decisive battle.
    complete_event("event_qin_014", "chu_han_transition", "zhangchu", [relation("zhangchu", "primary", "张楚起义政权"), relation("qin", "opponent", "秦朝")], [("ruler_zhangchu_chensheng", "张楚王、起义领袖"), ("emperor_qin_002", "秦二世")], "陈胜吴广起义与张楚建政", ["zhangchu", "qin"])
    complete_event("event_qin_015", "chu_han_transition", "restored_chu", [relation("restored_chu", "primary", "楚方诸侯联军"), relation("qin", "opponent", "秦军")], [("ruler_restored_chu_xiangyu", "诸侯联军主帅"), ("emperor_qin_002", "秦二世")], "巨鹿之战时期", ["restored_chu", "qin"], frame_id="researched-328--207-julu")
    complete_event("event_qin_016", "chu_han_transition", "liubang_forces", [relation("liubang_forces", "primary", "入关汉军"), relation("qin", "target", "秦朝")], [("ruler_liubang_forces", "沛公、入关军主帅"), ("emperor_qin_003", "秦王、降者")], "刘邦入关与秦廷降附", ["liubang_forces", "qin"], frame_id="researched-329--206-qin-fall")
    complete_event("event_qin_017", "chu_han_transition", "restored_chu", [relation("restored_chu", "primary", "楚方诸侯联军"), relation("liubang_forces", "opponent", "刘邦军政集团")], [("ruler_restored_chu_xiangyu", "楚方主导者、诸侯联军主帅"), ("ruler_liubang_forces", "沛公、刘邦军政集团领袖")], "鸿门宴时期", ["restored_chu", "liubang_forces"], frame_id="researched-329--206-qin-fall")

    # The four Qin-collapse events share the Chu--Han main presentation axis,
    # but retain explicit map-state declarations for truth validation.  The
    # fall of Qin has a pre-event 207 map and a 206 surrender-transition map;
    # rebellion, Julu and Hongmen are political/military turning points rather
    # than invented one-date boundary transfers.
    for event_id, basis in {
        "event_qin_014": "前209年陈胜、吴广起兵并建立张楚，迅速引发反秦浪潮；起义并未在当年形成可独立确认的稳定全国疆域转移。",
        "event_qin_015": "巨鹿之战摧毁秦军主力并改变诸侯力量对比，但单次战役不应被误绘为当年完成的稳定疆域转移。",
        "event_qin_017": "鸿门宴使项刘矛盾公开化，是政治联盟破裂事件，未在前206年单独形成稳定疆域变化。",
    }.items():
        event_by_id[event_id]["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis}
        event_by_id[event_id]["mapViews"]["default"]["snapshotYear"] = event_by_id[event_id]["year"]
        event_by_id[event_id]["mapViews"]["default"]["snapshotSequenceInYear"] = event_by_id[event_id].get("sequenceInYear", 0)

    qin_fall = event_by_id["event_qin_016"]
    qin_fall["territoryChange"] = {
        "mode": "requires-before-after",
        "basisZh": "前206年刘邦入关，子婴降，秦朝灭亡；战前以前207年秦军仍在的整图表示，战后以同年刘邦入关与秦廷降附的交接整图表示。",
    }
    qin_fall_after = qin_fall["mapViews"]["default"]
    qin_fall_after["snapshotYear"] = -206
    qin_fall_after["snapshotSequenceInYear"] = qin_fall.get("sequenceInYear", 0)
    qin_fall_before = {
        "id": "event_qin_016-before", "label": "刘邦入关灭秦之前", "year": -207,
        "snapshotYear": -207, "snapshotSequenceInYear": 0, "frameId": "researched-328--207-julu",
        "focusPolityIds": ["qin"], "representedPolityIds": ["qin"],
    }
    qin_fall["mapViews"] = {"default": qin_fall_after, "before": qin_fall_before, "after": qin_fall_after}
    complete_event("event_xihan_001", "chu_han_transition", "western_chu", [relation("western_chu", "primary", "西楚霸权"), relation("han_kingdom", "subject", "受封汉王政权")], [("rulership_western_chu_xiangyu", "西楚霸王、分封主导者"), ("rulership_han_kingdom_liubang", "汉王、受封者")], "前206年十八诸侯格局", ["western_chu", "han_kingdom"])
    complete_event("event_chuhan_004", "chu_han_transition", "han_kingdom", [relation("han_kingdom", "primary", "汉王政权"), relation("western_chu", "opponent", "西楚")], [("rulership_han_kingdom_liubang", "汉王、汉军领袖"), ("rulership_western_chu_xiangyu", "西楚霸王")], "还定三秦前后的楚汉政局", ["han_kingdom", "western_chu"])
    complete_event("event_chuhan_001", "chu_han_transition", "western_chu", [relation("western_chu", "primary", "西楚"), relation("han_kingdom", "opponent", "汉王政权")], [("rulership_western_chu_xiangyu", "西楚霸王、楚军主帅"), ("rulership_han_kingdom_liubang", "汉王、汉军统帅")], "彭城之战前楚汉格局", ["western_chu", "han_kingdom"], frame_id="researched-321--205-pengcheng")
    complete_event("event_chuhan_005", "chu_han_transition", "han_kingdom", [relation("han_kingdom", "primary", "汉王政权"), relation("western_chu", "opponent", "西楚")], [("rulership_han_kingdom_liubang", "汉王、汉军领袖"), ("rulership_western_chu_xiangyu", "西楚霸王、楚军主帅")], "荥阳、成皋相持", ["han_kingdom", "western_chu"], frame_id="researched-327--204-xingyang")
    complete_event("event_chuhan_006", "chu_han_transition", "han_kingdom", [relation("han_kingdom", "primary", "汉方"), relation("western_chu", "opponent", "楚方")], [("rulership_han_kingdom_liubang", "汉王、议和与东进主导者"), ("rulership_western_chu_xiangyu", "西楚霸王、议和一方")], "鸿沟议和时期", ["han_kingdom", "western_chu"], frame_id="researched-322--203-honggou")
    complete_event("event_chuhan_002", "chu_han_transition", "han_kingdom", [relation("han_kingdom", "primary", "汉方联军"), relation("western_chu", "opponent", "西楚")], [("rulership_han_kingdom_liubang", "汉王、联军统帅"), ("rulership_western_chu_xiangyu", "西楚霸王、楚军统帅")], "垓下之战前", ["han_kingdom", "western_chu"], frame_id="researched-323--202-gaixia-pre", comparison=("researched-014--202", "垓下后西汉建立", ["xihan"]))
    complete_event("event_xihan_023", "han", "xihan", [relation("xihan", "primary", "西汉帝国")], [("emperor_xihan_001", "汉高祖、称帝者")], "西汉建立", ["xihan"])
    complete_event("event_xihan_003", "han", "xihan", [relation("xihan", "primary", "西汉朝廷")], [("emperor_xihan_001", "汉高祖、主导削平异姓王")], "西汉建立初期", ["xihan"])
    complete_event("event_xihan_002", "han", "xihan", [relation("xihan", "primary", "西汉"), relation("xiongnu", "opponent", "匈奴")], [("emperor_xihan_001", "汉高祖"), ("ruler_xiongnu_modu", "匈奴单于")], "汉匈对峙", ["xihan", "xiongnu"])

    # Western Han and Xin.
    han_terms = {
        "event_xihan_004": [("ruler_xihan_lvzhi", "临朝称制者")],
        "event_xihan_005": [("emperor_xihan_003", "新即位的汉文帝")],
        "event_xihan_006": [("emperor_xihan_003", "汉文帝"), ("emperor_xihan_004", "汉景帝")],
        "event_xihan_007": [("emperor_xihan_004", "汉景帝")],
        "event_xihan_010": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_008": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_009": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_011": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_012": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_013": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_014": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_015": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_016": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_017": [("emperor_xihan_005", "汉武帝")],
        "event_xihan_019": [("emperor_xihan_006", "汉昭帝"), ("emperor_xihan_008", "汉宣帝")],
        "event_xihan_018": [("emperor_xihan_006", "汉昭帝")],
        "event_xihan_020": [("emperor_xihan_008", "汉宣帝")],
        "event_xihan_021": [("emperor_xihan_009", "汉元帝")],
    }
    for event_id, authority in han_terms.items():
        event = event_by_id[event_id]
        relations = [relation("xihan", "primary", "西汉朝廷")]
        candidates = ["xihan"]
        if event_id in {"event_xihan_010", "event_xihan_011", "event_xihan_012", "event_xihan_013", "event_xihan_021"}:
            relations.append(relation("xiongnu", "context", "匈奴及西域相关势力"))
            candidates.append("xiongnu")
        complete_event(event_id, "han", "xihan", relations, authority, "事件年份西汉政局", candidates)
    complete_event("event_xihan_022", "han", "xin", [relation("xin", "primary", "新朝"), relation("xihan", "context", "被取代的西汉")], [("emperor_xin_001", "称帝建新者"), ("emperor_xihan_013", "西汉末帝、禅位者")], "王莽建新、西汉终结", ["xin"], frame_id="researched-032-9")
    complete_event("event_xin_001", "han", "xin", [relation("xin", "primary", "新朝")], [("emperor_xin_001", "新朝皇帝")], "新朝建立", ["xin"])
    complete_event("event_xin_002", "han", "xin", [relation("xin", "primary", "新朝")], [("emperor_xin_001", "改制主导者")], "新莽改制时期", ["xin"])
    event_by_id["event_xin_003"]["participants"] = [
        row for row in event_by_id["event_xin_003"].get("participants", [])
        if row.get("polityId") != "red_eyebrows"
    ]
    event_by_id["event_xin_003"]["relatedFigureIds"] = [
        figure_id for figure_id in event_by_id["event_xin_003"].get("relatedFigureIds", [])
        if figure_id != "han_fanchong"
    ]
    complete_event("event_xin_003", "han", "green_forest", [relation("green_forest", "primary", "绿林军"), relation("xin", "opponent", "新朝")], [("ruler_green_forest_wangkuang", "绿林军首领"), ("emperor_xin_001", "新朝皇帝")], "绿林军起事时期", ["green_forest", "xin"], frame_id="researched-033-17")
    complete_event("event_xin_006", "han", "red_eyebrows", [relation("red_eyebrows", "primary", "赤眉军"), relation("xin", "opponent", "新朝")], [("ruler_red_eyebrows_fanchong", "赤眉军首领"), ("emperor_xin_001", "新朝皇帝")], "赤眉军起事时期", ["red_eyebrows", "xin"], frame_id="researched-336-18")
    complete_event("event_xin_004", "han", "gengshi_han", [relation("gengshi_han", "primary", "更始军"), relation("xin", "opponent", "新朝")], [("ruler_gengshi_liuxuan", "更始帝"), ("emperor_xin_001", "新朝皇帝")], "昆阳之战时期", ["gengshi_han", "xin"], frame_id="researched-337-23-kunyang", extra_people=[participant("han_liuxiu", "gengshi_han", "更始军将领、战役指挥者")])
    complete_event("event_xin_005", "han", "gengshi_han", [relation("gengshi_han", "primary", "更始政权"), relation("xin", "target", "覆亡的新朝")], [("ruler_gengshi_liuxuan", "更始帝"), ("emperor_xin_001", "新朝末帝")], "长安陷落与新朝覆灭", ["gengshi_han", "xin"], frame_id="researched-338-23-changan-fall", comparison=("researched-331-25-guangwu", "东汉建立后的政局", ["donghan"]))

    # Eastern Han (including the late-Han actors that precede 220).
    donghan_terms = {
        "event_donghan_001": [("emperor_donghan_001", "光武帝")],
        "event_donghan_002": [("emperor_donghan_001", "光武帝")],
        "event_donghan_003": [("emperor_donghan_001", "光武帝")],
        "event_donghan_004": [("emperor_donghan_002", "汉明帝")],
        "event_donghan_005": [("emperor_donghan_002", "汉明帝"), ("emperor_donghan_003", "汉章帝"), ("emperor_donghan_004", "汉和帝")],
        "event_donghan_006": [("emperor_donghan_006", "汉安帝")],
        "event_donghan_007": [("emperor_donghan_004", "汉和帝")],
        "event_donghan_008": [("emperor_donghan_004", "汉和帝"), ("emperor_donghan_006", "汉安帝"), ("emperor_donghan_008", "汉顺帝"), ("emperor_donghan_011", "汉桓帝"), ("emperor_donghan_012", "汉灵帝")],
        "event_donghan_009": [("emperor_donghan_004", "汉和帝")],
        "event_donghan_010": [("emperor_donghan_006", "汉安帝")],
        "event_donghan_011": [("emperor_donghan_008", "汉顺帝")],
        "event_donghan_012": [("emperor_donghan_011", "汉桓帝")],
        "event_donghan_013": [("emperor_donghan_012", "汉灵帝")],
    }
    for event_id, authority in donghan_terms.items():
        event = event_by_id[event_id]
        rels = [relation("donghan", "primary", "东汉朝廷")]
        candidates = ["donghan"]
        if event_id == "event_donghan_007":
            rels.append(relation("northern_xiongnu", "opponent", "北匈奴"))
            candidates.append("northern_xiongnu")
        if event_id == "event_donghan_010":
            rels.append(relation("qiang_confederation", "opponent", "羌部联盟"))
            candidates.append("qiang_confederation")
        frame = "researched-331-25-guangwu" if event_id in {"event_donghan_001", "event_donghan_002"} else None
        complete_event(event_id, "han", "donghan", rels, authority, "事件年份东汉政局", candidates, frame_id=frame)
    # The former entry was dated 82 and therefore carried the Han Zhangdi
    # term.  After correcting the completion date to 111, retain the authors
    # Ban Gu and Ban Zhao but replace the stale sovereign participant.
    event_by_id["event_donghan_006"]["participants"] = [
        row for row in event_by_id["event_donghan_006"]["participants"]
        if row.get("rulerTermId") != "emperor_donghan_003"
    ]
    event_by_id["event_donghan_006"]["relatedFigureIds"] = [
        figure_id for figure_id in event_by_id["event_donghan_006"]["relatedFigureIds"]
        if figure_id != "han_liuda"
    ]
    complete_event("event_donghan_014", "han", "yellow_turban", [relation("yellow_turban", "primary", "黄巾军"), relation("donghan", "opponent", "东汉朝廷")], [("ruler_yellow_turban_zhangjue", "天公将军、起义领袖"), ("emperor_donghan_012", "汉灵帝")], "黄巾起义时期", ["yellow_turban", "donghan"])
    complete_event("event_donghan_015", "han", "dongzhuo_regime", [relation("dongzhuo_regime", "primary", "董卓控制朝廷的军政集团"), relation("donghan", "context", "东汉法统与朝廷")], [("ruler_donghan_dongzhuo", "相国、实际执政者"), ("emperor_donghan_013", "少帝"), ("emperor_donghan_014", "汉献帝")], "董卓控制洛阳朝廷时期", ["dongzhuo_regime", "donghan"])
    complete_event("event_donghan_016", "han", "yuanshao_regime", [relation("yuanshao_regime", "primary", "关东诸侯联盟"), relation("dongzhuo_regime", "opponent", "董卓势力"), relation("donghan", "context", "被董卓控制的东汉朝廷")], [("ruler_yuanshao", "诸侯盟主"), ("ruler_donghan_dongzhuo", "朝廷实际控制者"), ("emperor_donghan_014", "汉献帝")], "关东诸侯起兵时期", ["yuanshao_regime", "dongzhuo_regime", "donghan"])
    complete_event("event_sunwu_001", "han", "sun_ce_regime", [relation("sun_ce_regime", "primary", "孙策江东势力"), relation("donghan", "context", "东汉名义朝廷")], [("ruler_sunce_regime_sunce", "江东军政领袖"), ("emperor_donghan_014", "汉献帝")], "孙策渡江经营江东", ["sun_ce_regime", "donghan"])
    for event_id in ("event_caowei_001", "event_caowei_002"):
        event_by_id[event_id]["participants"] = [
            item for item in event_by_id[event_id].get("participants", [])
            if item.get("polityId") != "caowei"
        ]
        # These two entries used to be seeded as early-Cao-Wei events.  They
        # now describe the 196–219 Cao Cao regime, so remove legacy Cao Wei
        # rulers from the free-standing people list as well as participants.
        event_by_id[event_id]["relatedFigureIds"] = [
            figure_id for figure_id in event_by_id[event_id].get("relatedFigureIds", [])
            if figure_id not in {"han_caopi", "caowei_caorui"}
        ]
    complete_event("event_caowei_001", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "曹操势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_cao_cao_regime_caocao", "屯田推行者"), ("emperor_donghan_014", "汉献帝")], "曹操势力控制下的北方政局", ["cao_cao_regime", "donghan"], frame_id="researched-324-196-cao-control")
    # The old seed attached Sun Ce to the post-200 Sun Quan polity.  At the
    # 196 event point he belongs only to the separately modelled Sun Ce regime.
    event_by_id["event_donghan_017"]["participants"] = [
        item for item in event_by_id["event_donghan_017"].get("participants", [])
        if not (item.get("figureId") == "han_sunce" and item.get("polityId") == "sun_wu_regime")
    ]
    complete_event("event_donghan_017", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "曹操势力"), relation("donghan", "context", "东汉朝廷"), relation("yuanshao_regime", "opponent", "袁绍势力"), relation("sun_ce_regime", "context", "孙策江东势力")], [("ruler_cao_cao_regime_caocao", "迎奉献帝的实际执政者"), ("emperor_donghan_014", "汉献帝"), ("ruler_yuanshao", "主要竞争者"), ("ruler_sunce_regime_sunce", "江东领袖")], "曹操迎献帝都许", ["cao_cao_regime", "yuanshao_regime", "sun_ce_regime", "donghan"], frame_id="researched-324-196-cao-control")
    complete_event("event_caowei_002", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "曹操势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_cao_cao_regime_caocao", "汉末北方实际执政者"), ("emperor_donghan_014", "汉献帝")], "汉末北方政局", ["cao_cao_regime", "donghan"])
    complete_event("event_sunwu_002", "han", "sun_wu_regime", [relation("sun_wu_regime", "primary", "孙权江东势力"), relation("sun_ce_regime", "context", "孙策旧部"), relation("donghan", "context", "东汉名义朝廷")], [("ruler_sunce_regime_sunce", "前任江东领袖"), ("ruler_sunwu_sunquan", "继承江东军政者"), ("emperor_donghan_014", "汉献帝")], "孙权继承江东", ["sun_wu_regime", "donghan"])
    complete_event("event_donghan_018", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "曹操势力"), relation("yuanshao_regime", "opponent", "袁绍势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_cao_cao_regime_caocao", "曹操势力领袖"), ("ruler_yuanshao", "袁绍势力领袖"), ("emperor_donghan_014", "汉献帝")], "官渡之战时期", ["cao_cao_regime", "yuanshao_regime", "donghan"])
    complete_event("event_donghan_022", "han", "liubiao_regime", [relation("liubiao_regime", "primary", "刘表荆州势力"), relation("liubei_regime", "subject", "依附刘表、驻新野的刘备集团"), relation("cao_cao_regime", "context", "北方曹操势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_liubiao_regime_liubiao", "荆州牧、主方领袖"), ("ruler_liubei_regime", "客将、屯新野者"), ("ruler_cao_cao_regime_caocao", "北方实际执政者"), ("emperor_donghan_014", "汉献帝")], "刘备依附刘表、屯新野", ["liubiao_regime", "liubei_regime", "cao_cao_regime", "donghan"], frame_id="researched-332-201")
    complete_event("event_donghan_023", "han", "liubei_regime", [relation("liubei_regime", "primary", "驻新野的刘备势力"), relation("liubiao_regime", "context", "刘表荆州势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_liubei_regime", "刘备势力领袖"), ("ruler_liubiao_regime_liubiao", "荆州牧"), ("emperor_donghan_014", "汉献帝")], "三顾茅庐与隆中战略", ["liubei_regime", "liubiao_regime", "donghan"], frame_id="researched-333-207", extra_people=[participant("shu_zhugeliang", "liubei_regime", "受访谋士")])
    complete_event("event_donghan_024", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "南征并接收荆州的曹操势力"), relation("liubiao_regime", "target", "刘表荆州势力"), relation("liubei_regime", "opponent", "南撤中的刘备势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_cao_cao_regime_caocao", "南征主导者"), ("ruler_liubiao_regime_liucong", "荆州继任者、降附者"), ("ruler_liubei_regime", "南撤军政领袖"), ("emperor_donghan_014", "汉献帝")], "荆州降曹与刘备南撤", ["cao_cao_regime", "liubiao_regime", "liubei_regime", "donghan"], frame_id="researched-334-208-jingzhou-fall", extra_people=[participant("han_liubiao", "liubiao_regime", "病卒的荆州牧")])
    complete_event("event_donghan_019", "han", "sun_wu_regime", [relation("sun_wu_regime", "primary", "孙权江东势力"), relation("liubei_regime", "ally", "刘备势力"), relation("cao_cao_regime", "opponent", "曹操势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_sunwu_sunquan", "江东军政领袖"), ("ruler_liubei_regime", "刘备势力领袖"), ("ruler_cao_cao_regime_caocao", "曹操势力领袖"), ("emperor_donghan_014", "汉献帝")], "赤壁之战时期", ["sun_wu_regime", "liubei_regime", "cao_cao_regime", "donghan"])
    complete_event("event_donghan_020", "han", "donghan", [relation("donghan", "primary", "东汉朝廷"), relation("cao_cao_regime", "context", "北方实际军政集团")], [("emperor_donghan_014", "汉献帝")], "建安时期政局", ["donghan", "cao_cao_regime"])
    complete_event("event_caowei_003", "han", "cao_cao_regime", [relation("cao_cao_regime", "primary", "曹操势力"), relation("donghan", "context", "东汉朝廷")], [("ruler_cao_cao_regime_caocao", "实际执政者"), ("emperor_donghan_014", "汉献帝")], "建安末年政局", ["cao_cao_regime", "donghan"])

    # Three Kingdoms.  Existing event people are retained; missing ruler
    # participants are added and every event gains an explicit default map.
    three_kingdom_terms = {
        "event_donghan_021": [("emperor_caowei_002", "魏文帝、受禅者"), ("emperor_donghan_014", "汉献帝、禅位者")],
        "event_caowei_004": [("emperor_caowei_002", "魏文帝")],
        "event_caowei_005": [("emperor_caowei_002", "魏文帝")],
        "event_shuhan_001": [("emperor_shuhan_001", "蜀汉昭烈帝"), ("emperor_caowei_002", "魏文帝")],
        "event_caowei_006": [("emperor_caowei_002", "魏文帝")],
        "event_dongwu_001": [("ruler_dongwu_sunquan_king", "吴王、孙吴统治者"), ("emperor_caowei_002", "魏文帝")],
        "event_shuhan_002": [("emperor_shuhan_001", "蜀汉昭烈帝"), ("ruler_dongwu_sunquan_king", "吴王、孙吴统治者")],
        "event_dongwu_002": [("ruler_dongwu_sunquan_king", "孙吴统治者"), ("emperor_shuhan_002", "蜀汉后主")],
        "event_shuhan_003": [("ruler_shuhan_zhugeliang", "丞相、南征主帅"), ("emperor_shuhan_002", "蜀汉后主")],
        "event_shuhan_004": [("ruler_shuhan_zhugeliang", "丞相、北伐主帅"), ("emperor_shuhan_002", "蜀汉后主"), ("emperor_caowei_003", "魏明帝")],
        "event_shuhan_005": [("ruler_shuhan_zhugeliang", "丞相、北伐主帅"), ("emperor_shuhan_002", "蜀汉后主"), ("emperor_caowei_003", "魏明帝")],
        "event_dongwu_003": [("emperor_dongwu_001", "吴大帝、称帝者")],
        "event_caowei_007": [("emperor_caowei_003", "魏明帝")],
        "event_shuhan_006": [("ruler_shuhan_zhugeliang", "丞相、北伐主帅"), ("emperor_shuhan_002", "蜀汉后主"), ("emperor_caowei_003", "魏明帝")],
        "event_caowei_008": [("emperor_caowei_004", "魏齐王"), ("emperor_caowei_005", "魏高贵乡公")],
        "event_shuhan_007": [("emperor_shuhan_002", "蜀汉后主"), ("emperor_caowei_004", "魏齐王"), ("ruler_caowei_simashi", "曹魏实际执政者")],
        "event_caowei_009": [("ruler_caowei_simayi", "太傅、政变主导者"), ("emperor_caowei_004", "魏齐王")],
        "event_caowei_010": [("ruler_caowei_simazhao", "曹魏实际执政者"), ("emperor_caowei_005", "魏高贵乡公")],
        "event_caowei_011": [("emperor_caowei_005", "魏高贵乡公"), ("ruler_caowei_simazhao", "曹魏实际执政者")],
        "event_caowei_012": [("ruler_caowei_simazhao", "伐蜀决策者"), ("emperor_caowei_006", "魏元帝"), ("emperor_shuhan_002", "蜀汉后主")],
        "event_caowei_013": [("ruler_jin_principality_simazhao", "晋王"), ("emperor_caowei_006", "魏元帝")],
        "event_caowei_014": [("ruler_caowei_simazhao", "曹魏实际执政者"), ("emperor_caowei_006", "魏元帝")],
    }
    relation_sets = {
        "event_donghan_021": ("caowei", [relation("caowei", "primary", "曹魏"), relation("donghan", "target", "东汉")], ["caowei", "donghan"]),
        "event_caowei_004": ("caowei", [relation("caowei", "primary", "曹魏"), relation("donghan", "context", "禅代前朝")], ["caowei"]),
        "event_caowei_005": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_shuhan_001": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("caowei", "context", "曹魏")], ["shuhan", "caowei"]),
        "event_caowei_006": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_dongwu_001": ("dongwu", [relation("dongwu", "primary", "孙吴"), relation("caowei", "context", "曹魏")], ["dongwu", "caowei"]),
        "event_shuhan_002": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("dongwu", "opponent", "孙吴")], ["shuhan", "dongwu"]),
        "event_dongwu_002": ("dongwu", [relation("dongwu", "primary", "孙吴"), relation("shuhan", "ally", "蜀汉"), relation("caowei", "opponent", "曹魏")], ["dongwu", "shuhan", "caowei"]),
        "event_shuhan_003": ("shuhan", [relation("shuhan", "primary", "蜀汉")], ["shuhan"]),
        "event_shuhan_004": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], ["shuhan", "caowei"]),
        "event_shuhan_005": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], ["shuhan", "caowei"]),
        "event_dongwu_003": ("dongwu", [relation("dongwu", "primary", "东吴")], ["dongwu"]),
        "event_caowei_007": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_shuhan_006": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], ["shuhan", "caowei"]),
        "event_caowei_008": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_shuhan_007": ("shuhan", [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], ["shuhan", "caowei"]),
        "event_caowei_009": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_caowei_010": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_caowei_011": ("caowei", [relation("caowei", "primary", "曹魏")], ["caowei"]),
        "event_caowei_012": ("caowei", [relation("caowei", "primary", "曹魏"), relation("shuhan", "target", "蜀汉")], ["caowei", "shuhan"]),
        "event_caowei_013": ("jin_principality", [relation("jin_principality", "primary", "晋王国"), relation("caowei", "context", "曹魏")], ["jin_principality", "caowei"]),
        "event_caowei_014": ("caowei", [relation("caowei", "primary", "曹魏"), relation("shuhan", "context", "亡蜀旧地")], ["caowei"]),
    }
    event_by_id["event_caowei_013"]["participants"] = [
        row for row in event_by_id["event_caowei_013"].get("participants", [])
        if row.get("rulerTermId") != "ruler_xijin_simazhao"
    ]
    special_event_frames = {
        "event_donghan_021": "researched-339-220-han-abdication",
        "event_caowei_012": "researched-340-263-shu-fall",
        "event_caowei_013": "researched-341-264-jin-king",
    }
    for event_id, authority in three_kingdom_terms.items():
        primary, rels, candidates = relation_sets[event_id]
        complete_event(
            event_id, "three_kingdoms", primary, rels, authority,
            "曹丕代汉、东汉终结" if event_id == "event_donghan_021" else "事件年份三国政局",
            candidates,
            frame_id=special_event_frames.get(event_id),
        )

    # Western-Jin event cards predate the cartographic declaration field.  Keep
    # their relation/map contract reproducible here, including the source-exact
    # 270 frame rather than silently treating the five-year gap as unchanged.
    for event_id, label, candidates, frame_id in [
        ("event_xijin_001", "西晋建立", ["xijin"], "researched-070-265"),
        ("event_xijin_003", "太康年间", ["xijin"], "researched-073-280"),
        ("event_xijin_002", "晋灭吴", ["xijin", "dongwu"], "researched-073-280"),
    ]:
        event = event_by_id[event_id]
        event["mapViews"] = {"default": make_map(event, label, candidates, frame_id=frame_id)}
    xijin_event = event_by_id["event_xijin_007"]
    xijin_event["mapViews"] = {
        "default": make_map(xijin_event, "270年西晋边防与内迁格局", ["xijin"], frame_id="researched-072-270")
    }

    # Scope-wide chronology consistency: all Han/Xin events use the Han primary
    # timeline; pre-220 Cao/Sun events do not leak into the Three Kingdoms card.
    for event in events:
        if event.get("id") in event_by_id and event.get("dynastyId") in {"han", "xin"} and event.get("timelinePeriodId") not in {"chu_han_transition"}:
            event["timelinePeriodId"] = "han"
        if event.get("dynastyId") == "sanguo" and event["year"] < 220:
            event["timelinePeriodId"] = "han"

    # Maintain bidirectional figure links for this scope.
    scope_ids = {
        event["id"] for event in events
        if event.get("dynastyId") in TARGET_DYNASTIES or event.get("timelinePeriodId") in TARGET_PERIODS
    }
    for item in figures:
        related = [event_id for event_id in item.get("relatedEventIds", []) if event_id not in scope_ids]
        related.extend(event["id"] for event in events if event["id"] in scope_ids and item["id"] in event.get("relatedFigureIds", []))
        item["relatedEventIds"] = list(dict.fromkeys(related))

    # Stable chronology order for entries sharing a year.
    event_by_id["event_xihan_023"]["sequenceInYear"] = 20
    event_by_id["event_xihan_003"]["sequenceInYear"] = 30
    event_by_id["event_xihan_022"]["sequenceInYear"] = 0
    event_by_id["event_xin_003"]["sequenceInYear"] = 0
    event_by_id["event_xin_006"]["sequenceInYear"] = 0
    event_by_id["event_xin_004"]["sequenceInYear"] = 0
    event_by_id["event_xin_005"]["sequenceInYear"] = 20
    event_by_id["event_donghan_006"]["sequenceInYear"] = 0
    event_by_id["event_caowei_002"]["sequenceInYear"] = 0
    event_by_id["event_sunwu_002"]["sequenceInYear"] = 10
    event_by_id["event_donghan_018"]["sequenceInYear"] = 20
    event_by_id["event_donghan_022"]["sequenceInYear"] = 0
    event_by_id["event_donghan_023"]["sequenceInYear"] = 0
    event_by_id["event_donghan_024"]["sequenceInYear"] = 0
    event_by_id["event_donghan_019"]["sequenceInYear"] = 10

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings)
    print(json.dumps({
        "targetEventCount": sum(1 for event in events if event.get("id") in scope_ids),
        "fullyLinkedTargetEvents": sum(1 for event in events if event.get("id") in scope_ids and event.get("polityRelations") and event.get("mapViews", {}).get("default")),
        "polityCount": len(polities), "rulerTermCount": len(rulers), "figureCount": len(figures),
        "bindingCount": len(binding_records),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
