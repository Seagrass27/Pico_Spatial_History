#!/usr/bin/env python3
"""Complete Western/Eastern Jin event, authority, presence and map contracts.

The Jin main axis is a presentation axis.  The map contract therefore records
the political landscape actually visible at every event: Western/Eastern Jin,
Han-Zhao, Cheng Han, Former Liang, Later Zhao, Former Yan, Former Qin, Later
Qin, Later Yan, Northern Wei, Tuyuhun, Huan Chu and Liu Song as applicable.
All geometries are existing full event-year frames or explicitly reviewed
whole-map transitions; this migration never draws a local replacement shape.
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


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    presence_doc = load("territorial_presence_periods.json")
    index = load("historical_territories_researched_index.json")
    by_event = {row["id"]: row for row in events}
    frames = {row["id"]: row for row in index["frames"]}

    for polity in [
        {"id": "cheng_han", "nameZh": "成汉", "nameEn": "Cheng Han", "startYear": 304, "endYear": 347, "capital": "成都", "capitalCoords": [104.06, 30.67], "dynastyId": "jin", "color": "#806A49", "note": "巴氐李氏在蜀地建立的政权；李雄于306年称帝，347年为东晋桓温所灭。"},
        {"id": "former_liang", "nameZh": "前凉", "nameEn": "Former Liang", "startYear": 317, "endYear": 376, "capital": "姑臧", "capitalCoords": [102.64, 37.93], "dynastyId": "jin", "color": "#7E7670", "note": "张氏据河西走廊建立的政权；长期奉东晋正朔，376年为前秦所灭。"},
        {"id": "later_zhao", "nameZh": "后赵", "nameEn": "Later Zhao", "startYear": 319, "endYear": 351, "capital": "襄国、邺", "capitalCoords": [114.50, 37.06], "dynastyId": "jin", "color": "#8A5C5C", "note": "羯族石勒建立的北方政权；329年灭汉赵，351年内乱后瓦解。"},
        {"id": "former_yan", "nameZh": "前燕", "nameEn": "Former Yan", "startYear": 337, "endYear": 370, "capital": "龙城、邺", "capitalCoords": [120.45, 41.58], "dynastyId": "jin", "color": "#7A6B87", "note": "鲜卑慕容氏建立的北方政权；370年为前秦所灭。"},
        {"id": "former_qin", "nameZh": "前秦", "nameEn": "Former Qin", "startYear": 351, "endYear": 394, "capital": "长安", "capitalCoords": [108.94, 34.34], "dynastyId": "jin", "color": "#8B704E", "note": "氐族苻氏建立的北方政权；苻坚时期一度统一北方，淝水战后分裂。"},
        {"id": "later_qin", "nameZh": "后秦", "nameEn": "Later Qin", "startYear": 384, "endYear": 417, "capital": "长安", "capitalCoords": [108.94, 34.34], "dynastyId": "jin", "color": "#765B4B", "note": "羌族姚氏建立的关中政权；417年刘裕攻克长安后灭亡。"},
        {"id": "later_yan", "nameZh": "后燕", "nameEn": "Later Yan", "startYear": 384, "endYear": 407, "capital": "中山、龙城", "capitalCoords": [114.47, 38.03], "dynastyId": "jin", "color": "#76688D", "note": "鲜卑慕容垂建立的政权；407年内部分裂后被北燕取代其东北核心。"},
        {"id": "tuyuhun", "nameZh": "吐谷浑", "nameEn": "Tuyuhun", "startYear": 285, "endYear": 663, "capital": "伏俟城", "capitalCoords": [100.62, 36.30], "dynastyId": "jin", "color": "#607878", "note": "鲜卑慕容部支系在青海高原建立的政权；两晋至唐初长期存在。"},
        {"id": "huan_chu", "nameZh": "桓楚", "nameEn": "Huan Chu", "startYear": 403, "endYear": 404, "capital": "建康", "capitalCoords": [118.79, 32.06], "dynastyId": "jin", "color": "#6F566B", "note": "桓玄于403年废晋安帝、自立为帝所建的短期政权；404年为刘裕等推翻，东晋复辟。"},
    ]:
        upsert(polities, polity)
    by_polity = {row["id"]: row for row in polities}

    for figure in [
        {"id": "figure_xijin_simazhong", "dynastyId": "jin", "nameZh": "司马衷", "nameEn": "Sima Zhong", "birthYear": 259, "deathYear": 307, "domain": "ruler", "tags": ["西晋", "晋惠帝"], "shortBio": "西晋第二位皇帝；在位期间朝政长期受后族与宗室控制，八王之乱爆发。", "achievements": ["在位见证西晋由统一转入内乱"], "relatedEventIds": []},
        {"id": "figure_xijin_simachi", "dynastyId": "jin", "nameZh": "司马炽", "nameEn": "Sima Chi", "birthYear": 284, "deathYear": 313, "domain": "ruler", "tags": ["西晋", "晋怀帝", "永嘉之乱"], "shortBio": "西晋第三位皇帝；311年洛阳陷落后被汉赵俘获。", "achievements": ["在西晋末局中维系朝廷名义"], "relatedEventIds": []},
        {"id": "figure_xijin_simaye", "dynastyId": "jin", "nameZh": "司马邺", "nameEn": "Sima Ye", "birthYear": 300, "deathYear": 318, "domain": "ruler", "tags": ["西晋", "晋愍帝"], "shortBio": "西晋末帝；长安陷落后于316年降汉赵，西晋终结。", "achievements": ["在长安延续西晋残余政权"], "relatedEventIds": []},
        {"id": "figure_hanzhao_liucong", "dynastyId": "jin", "nameZh": "刘聪", "nameEn": "Liu Cong", "birthYear": None, "deathYear": 318, "domain": "ruler", "tags": ["汉赵", "永嘉之乱"], "shortBio": "汉赵君主；其统治期间汉赵军攻陷洛阳、俘晋怀帝。", "achievements": ["扩张汉赵在北方的军事优势"], "relatedEventIds": []},
        {"id": "figure_former_qin_fu_jian_i", "dynastyId": "jin", "nameZh": "苻健", "nameEn": "Fu Jian I", "birthYear": 317, "deathYear": 355, "domain": "ruler", "tags": ["前秦", "关中"], "shortBio": "前秦开国君主；351年在关中称天王，建立前秦。", "achievements": ["建立前秦政权"], "relatedEventIds": []},
        {"id": "figure_later_qin_yaohong", "dynastyId": "jin", "nameZh": "姚泓", "nameEn": "Yao Hong", "birthYear": 388, "deathYear": 417, "domain": "ruler", "tags": ["后秦", "长安"], "shortBio": "后秦末主；417年刘裕攻克长安后投降，后秦灭亡。", "achievements": ["在后秦末局维系长安政权"], "relatedEventIds": []},
    ]:
        upsert(figures, figure)
    figure_ids = {row["id"] for row in figures}

    # Existing imperial terms are the same time-aware ruler model.  Giving
    # their records figure links lets event participants point at one precise
    # authority term instead of duplicating a person card.
    figure_by_ruler = {
        "emperor_xijin_002": "figure_xijin_simazhong",
        "emperor_xijin_003": "figure_xijin_simachi",
        "emperor_xijin_004": "figure_xijin_simaye",
    }
    for row in rulers:
        if row.get("id") in figure_by_ruler:
            row["figureId"] = figure_by_ruler[row["id"]]
    for ruler in [
        {"id": "ruler_han_zhao_liu_cong", "figureId": "figure_hanzhao_liucong", "polityId": "han_zhao", "authorityType": "sovereign", "nameZh": "刘聪", "titleZh": "汉赵皇帝", "startYear": 310, "endYear": 318, "eraNames": [], "tags": ["汉赵"], "shortDesc": "310—318年汉赵君主；永嘉之乱时在位。", "achievements": ["汉赵军攻陷洛阳"], "note": ""},
        {"id": "ruler_han_zhao_liu_yao", "figureId": "jin_liuyao", "polityId": "han_zhao", "authorityType": "sovereign", "nameZh": "刘曜", "titleZh": "汉赵皇帝", "startYear": 318, "endYear": 329, "eraNames": [], "tags": ["汉赵"], "shortDesc": "318年继位；319年改国号赵，329年败亡。", "achievements": ["攻取长安，终结西晋"], "note": ""},
        {"id": "ruler_former_qin_fu_jian_i", "figureId": "figure_former_qin_fu_jian_i", "polityId": "former_qin", "authorityType": "sovereign", "nameZh": "苻健", "titleZh": "前秦天王", "startYear": 351, "endYear": 355, "eraNames": [], "tags": ["前秦"], "shortDesc": "前秦开国君主；354年桓温北伐时在位。", "achievements": ["建立前秦"], "note": ""},
        {"id": "ruler_former_qin_fu_jian_ii", "figureId": "jin_fujian", "polityId": "former_qin", "authorityType": "sovereign", "nameZh": "苻坚", "titleZh": "前秦天王", "startYear": 357, "endYear": 385, "eraNames": [], "tags": ["前秦", "淝水之战"], "shortDesc": "前秦君主；一度统一北方，383年淝水之战后政权瓦解。", "achievements": ["统一北方大部"], "note": ""},
        {"id": "ruler_huan_chu_huan_xuan", "figureId": "jin_huanxuan", "polityId": "huan_chu", "authorityType": "sovereign", "nameZh": "桓玄", "titleZh": "桓楚皇帝", "startYear": 403, "endYear": 404, "eraNames": [], "tags": ["桓楚"], "shortDesc": "403年废晋自立，404年败亡。", "achievements": ["短暂建立桓楚"], "note": ""},
        {"id": "ruler_later_qin_yao_hong", "figureId": "figure_later_qin_yaohong", "polityId": "later_qin", "authorityType": "sovereign", "nameZh": "姚泓", "titleZh": "后秦皇帝", "startYear": 416, "endYear": 417, "eraNames": [], "tags": ["后秦"], "shortDesc": "后秦最后一位君主；417年长安失守后投降。", "achievements": ["在政权末期继位"], "note": ""},
    ]:
        upsert(rulers, ruler)
    by_ruler = {row["id"]: row for row in rulers}

    def ruler_people(term_ids: list[str], roles: list[str]) -> list[dict[str, str]]:
        result: list[dict[str, str]] = []
        for term_id, role in zip(term_ids, roles):
            term = by_ruler[term_id]
            item = {"polityId": term["polityId"], "role": role, "rulerTermId": term_id}
            if term.get("figureId"):
                item["figureId"] = term["figureId"]
            result.append(item)
        return result

    def person(figure_id: str, role: str, polity_id: str | None = None) -> dict[str, str]:
        result = {"figureId": figure_id, "role": role}
        if polity_id:
            result["polityId"] = polity_id
        return result

    def one(label: str, year: int, sequence: int, frame_id: str, focus: list[str]) -> tuple[str, int, int, str, list[str]]:
        return label, year, sequence, frame_id, focus

    specs: dict[str, dict[str, Any]] = {
        "event_xijin_001": dict(year=265, end=None, seq=0, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "受禅建立的西晋"), relation("caowei", "target", "265年禅让终结的曹魏")], people=ruler_people(["emperor_xijin_001", "emperor_caowei_006"], ["受禅建立西晋的司马炎", "禅让退位的魏元帝曹奂"]), mode="requires-before-after", basis="265年司马炎受魏元帝禅让，曹魏政权终结、西晋建立；前后图分别表示264年曹魏与265年西晋的完整政局。", before=one("西晋建立之前", 264, 0, "researched-069-264", ["caowei"]), after=one("西晋建立之后", 265, 0, "researched-070-265", ["xijin"])),
        "event_xijin_004": dict(year=266, end=None, seq=0, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "推行占田与户调制度的西晋")], people=ruler_people(["emperor_xijin_001"], ["颁行制度的晋武帝"]), mode="no-territorial-change", basis="266年占田、课田与户调制度属于财政和赋役安排，不构成独立的政权疆域转移。", default=one("占田令与户调制调整（266）", 266, 0, "researched-071-266", ["xijin"])),
        "event_xijin_007": dict(year=270, end=311, seq=0, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "边镇与内迁结构失衡中的西晋")], people=ruler_people(["emperor_xijin_001"], ["西晋建立初期的晋武帝"]), mode="no-territorial-change", basis="五胡内迁及边镇结构失衡是长期社会—军事过程，不能把270年误画为单次稳定疆域转移。", default=one("西晋边防与内迁格局（270）", 270, 0, "researched-072-270", ["xijin"])),
        "event_xijin_002": dict(year=280, end=None, seq=0, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "灭吴后统一全国的西晋"), relation("dongwu", "target", "280年覆亡的东吴")], people=ruler_people(["emperor_xijin_001", "emperor_dongwu_004"], ["发动伐吴的晋武帝", "出降的东吴末帝孙皓"]) + [person("jin_wangjun", "率水军顺江而下的晋将王濬", "xijin")], mode="requires-before-after", basis="280年晋军攻入建业、孙皓出降，东吴覆亡；前图保留西晋与东吴，后图仅保留统一后的西晋。", before=one("晋灭吴之前", 270, 0, "researched-072-270", ["xijin", "dongwu"]), after=one("晋灭吴之后", 280, 0, "researched-073-280", ["xijin"])),
        "event_xijin_003": dict(year=280, end=289, seq=10, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "太康年间的统一西晋")], people=ruler_people(["emperor_xijin_001"], ["太康之治时期的晋武帝"]), mode="no-territorial-change", basis="太康之治是统一后相对安定与经济恢复的阶段性现象，不是280年另一场疆域交接。", default=one("太康年间（280）", 280, 10, "researched-073-280", ["xijin"])),
        "event_xijin_005": dict(year=291, end=300, seq=0, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "贾南风专权时期的西晋")], people=ruler_people(["emperor_xijin_002"], ["受皇后与权臣制约的晋惠帝"]) + [person("jin_jiananfeng", "主导朝政并废黜太子的皇后贾南风", "xijin")], mode="no-territorial-change", basis="贾南风专权与废太子属于宫廷权力斗争，未形成291年的政权疆域变动。", default=one("贾南风专权与废太子（291）", 291, 0, "researched-074-291", ["xijin"])),
        "event_xijin_006": dict(year=291, end=306, seq=10, timeline="western_jin", primary="xijin", relations=[relation("xijin", "primary", "八王之乱中被严重削弱的西晋")], people=ruler_people(["emperor_xijin_002"], ["八王之乱时期的晋惠帝"]), mode="no-territorial-change", basis="八王之乱为延续至306年的宗室内战；它严重削弱中央但不把291年起点伪画为一条确定的新国界。", default=one("八王之乱开始（291）", 291, 10, "researched-074-291", ["xijin"])),
        "event_jin_han_zhao_founding": dict(year=304, end=None, seq=10, timeline="western_jin", primary="han_zhao", relations=[relation("han_zhao", "primary", "刘渊建立的汉赵政权"), relation("xijin", "opponent", "面对北方起兵的西晋")], people=ruler_people(["ruler_han_zhao_liu_yuan", "emperor_xijin_002"], ["建立汉赵的刘渊", "当时的西晋皇帝晋惠帝"]), mode="requires-before-after", basis="304年刘渊建国号汉，形成新的区域政权；前图为建国前西晋状态，后图为有明确史料披露的汉赵初创核心控制区与西晋并存状态。", before=one("刘渊建汉之前", 303, 0, "researched-399-303-han-zhao-before", ["xijin"]), after=one("刘渊建汉之后", 304, 10, "researched-412-304-han-zhao-after", ["han_zhao", "xijin"])),
        "event_xijin_008": dict(year=311, end=None, seq=0, timeline="western_jin", primary="han_zhao", relations=[relation("han_zhao", "primary", "攻陷洛阳的汉赵"), relation("xijin", "target", "洛阳失陷后仍存续的西晋")], people=ruler_people(["ruler_han_zhao_liu_cong", "emperor_xijin_003"], ["永嘉之乱时的汉赵君主刘聪", "被俘的晋怀帝"]) + [person("jin_liuyao", "率汉赵军攻陷洛阳的刘曜", "han_zhao")], mode="no-territorial-change", basis="311年洛阳陷落、晋怀帝被俘，但西晋残余仍在长安延续至316年；本事件不把都城陷落错误简化为同年全境政权交接。", default=one("永嘉之乱与洛阳陷落（311）", 311, 0, "researched-075-311", ["han_zhao", "xijin"])),
        "event_xijin_009": dict(year=316, end=None, seq=10, timeline="western_jin", primary="han_zhao", relations=[relation("han_zhao", "primary", "攻陷长安并终结西晋的汉赵"), relation("xijin", "target", "316年覆亡的西晋")], people=ruler_people(["ruler_han_zhao_liu_cong", "emperor_xijin_004"], ["长安陷落时在位的汉赵君主刘聪", "出降的晋愍帝"]) + [person("jin_liuyao", "率军攻取长安的刘曜", "han_zhao")], mode="requires-before-after", basis="316年汉赵攻陷长安、晋愍帝降，西晋覆亡；后图不将旧晋疆域虚构为汉赵全境，而只移除已覆亡西晋并保留实际并存政权。", before=one("西晋覆亡之前", 311, 0, "researched-075-311", ["han_zhao", "xijin"]), after=one("西晋覆亡之后", 316, 10, "researched-439-316-hanzhao-after-western-jin", ["han_zhao"])),
        "event_dongjin_001": dict(year=317, end=None, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "建康建立的东晋"), relation("xijin", "context", "已于前一年覆亡的西晋")], people=ruler_people(["emperor_dongjin_001"], ["在建康建立东晋的司马睿"]), mode="requires-before-after", basis="西晋覆亡后，司马睿于317年在建康建立东晋；前图为316年西晋覆亡后北方多政权局面，后图为东晋与北方并存的完整317年政局。", before=one("东晋建立之前", 316, 10, "researched-439-316-hanzhao-after-western-jin", ["han_zhao"]), after=one("东晋建立之后", 317, 0, "researched-445-317-former-liang", ["dongjin"])),
        "event_dongjin_002": dict(year=318, end=322, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "门阀共治初期的东晋")], people=ruler_people(["emperor_dongjin_001"], ["东晋初建时的晋元帝"]) + [person("jin_wangdao", "整合士族与地方资源的王导", "dongjin")], mode="no-territorial-change", basis="“王与马共天下”是东晋初年皇权与门阀的权力结构，不构成318年的疆域转移。", default=one("东晋初年门阀共治（318）", 318, 0, "researched-446-318-former-liang", ["dongjin"])),
        "event_dongjin_003": dict(year=321, end=None, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "组织北伐的东晋"), relation("han_zhao", "opponent", "祖逖北伐面对的汉赵")], people=ruler_people(["emperor_dongjin_001", "ruler_han_zhao_liu_yao"], ["支持北伐的晋元帝", "北方汉赵君主刘曜"]) + [person("jin_zudi", "领兵北伐并经营屯田的祖逖", "dongjin")], mode="no-territorial-change", basis="祖逖北伐取得局部军事与屯田成果，但未形成能在321年可靠确认为稳定全国政权边界的单次转移。", default=one("祖逖北伐（321）", 321, 0, "researched-447-321-former-liang", ["dongjin", "han_zhao"])),
        "event_dongjin_004": dict(year=322, end=324, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "王敦之乱中受冲击的东晋")], people=ruler_people(["emperor_dongjin_002"], ["王敦之乱初期的晋明帝"]) + [person("jin_wangdun", "起兵威胁建康的王敦", "dongjin")], mode="no-territorial-change", basis="王敦之乱是东晋内部军政冲突，未生成322年可独立确认的政权边界改动。", default=one("王敦之乱（322）", 322, 0, "researched-448-322-former-liang", ["dongjin"])),
        "event_dongjin_005": dict(year=328, end=329, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "苏峻之乱中险遭颠覆的东晋")], people=ruler_people(["emperor_dongjin_003"], ["苏峻之乱时期的晋成帝"]) + [person("jin_sujun", "攻入建康的叛将苏峻", "dongjin"), person("jin_wenqiao", "联合平叛的温峤", "dongjin"), person("jin_taokan", "联合平叛的陶侃", "dongjin")], mode="no-territorial-change", basis="苏峻之乱为建康朝廷内部叛乱，未构成328年的并行政权疆域变动。", default=one("苏峻之乱（328）", 328, 0, "researched-081-328", ["dongjin"])),
        "event_dongjin_015": dict(year=330, end=420, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "寺院经济发展的东晋")], people=ruler_people(["emperor_dongjin_003"], ["东晋中期的晋成帝"]), mode="no-territorial-change", basis="佛教僧团与寺院经济的发展是长期宗教社会过程，不构成330年的疆域转移。", default=one("佛教僧团与寺院经济发展（330）", 330, 0, "researched-449-330-later-zhao", ["dongjin"])),
        "event_dongjin_016": dict(year=350, end=420, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "江南道教发展的东晋")], people=ruler_people(["emperor_dongjin_005"], ["上清、灵宝传统发展时期的晋穆帝"]) + [person("jin_gehong", "影响江南道教思想的葛洪", "dongjin")], mode="no-territorial-change", basis="道教传统的发展是长时段宗教文化过程，不构成350年的疆域交接。", default=one("江南道教传统发展（350）", 350, 0, "researched-083-350", ["dongjin"])),
        "event_dongjin_007": dict(year=353, end=None, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "兰亭雅集时期的东晋")], people=ruler_people(["emperor_dongjin_005"], ["兰亭雅集时期的晋穆帝"]) + [person("jin_wangxizhi", "书写《兰亭集序》的王羲之", "dongjin"), person("jin_xiean", "参加兰亭雅集的谢安", "dongjin")], mode="no-territorial-change", basis="兰亭雅集与《兰亭集序》是文化事件，不形成353年的政治疆域变动。", default=one("兰亭集会（353）", 353, 0, "researched-084-353", ["dongjin"])),
        "event_dongjin_006": dict(year=354, end=369, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "发动北伐的东晋"), relation("former_qin", "opponent", "354年桓温北伐所面对的前秦")], people=ruler_people(["emperor_dongjin_005", "ruler_former_qin_fu_jian_i"], ["支持北伐的晋穆帝", "关中前秦君主苻健"]) + [person("jin_huanwen", "率军北伐的桓温", "dongjin")], mode="no-territorial-change", basis="354—369年桓温多次北伐，战果与撤退反复，未在战争开始年形成可严谨表示为稳定国界的单次转移。", default=one("桓温北伐（354）", 354, 0, "researched-085-354", ["dongjin", "former_qin"])),
        "event_dongjin_017": dict(year=360, end=400, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "士族生活方式转变中的东晋")], people=ruler_people(["emperor_dongjin_005"], ["寒食散风潮时期的晋穆帝"]), mode="no-territorial-change", basis="寒食散风潮是社会文化现象，未改变360年的政权疆域。", default=one("寒食散风潮（360）", 360, 0, "researched-086-360", ["dongjin"])),
        "event_dongjin_009": dict(year=370, end=400, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "顾恺之创作时期的东晋")], people=ruler_people(["emperor_dongjin_007"], ["顾恺之活动初期的晋废帝"]) + [person("jin_gukaizhi", "发展人物画理论与实践的顾恺之", "dongjin")], mode="no-territorial-change", basis="顾恺之的绘画与画论属于文化史节点，不构成370年的疆域变动。", default=one("顾恺之绘画与人物画传统（370）", 370, 0, "researched-087-370", ["dongjin"])),
        "event_dongjin_008": dict(year=383, end=None, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "淝水防御战中的东晋"), relation("former_qin", "opponent", "南下进攻的前秦")], people=ruler_people(["emperor_dongjin_009", "ruler_former_qin_fu_jian_ii"], ["淝水之战时的晋孝武帝", "发动南征的前秦天王苻坚"]) + [person("jin_xiean", "主持朝廷决策的谢安", "dongjin"), person("jin_xiexuan", "统领北府兵作战的谢玄", "dongjin"), person("jin_liulaozhi", "北府兵将领刘牢之", "dongjin")], mode="no-territorial-change", basis="383年淝水之战重创前秦，但其后的分裂由多次叛乱和战争逐步发生；不得把后起诸国的边界提前倒灌为383年即时、稳定的国界。", default=one("淝水之战（383）", 383, 0, "researched-088-383", ["dongjin", "former_qin"])),
        "event_dongjin_010": dict(year=399, end=412, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "孙恩—卢循起事中受冲击的东晋")], people=ruler_people(["emperor_dongjin_010"], ["孙恩起事初期的晋安帝"]) + [person("jin_sunen", "发动起事的孙恩", "dongjin"), person("jin_luxun", "继领起事军的卢循", "dongjin")], mode="no-territorial-change", basis="孙恩—卢循起义是东晋境内的持续民变，未在399年形成独立、稳定政权疆域。", default=one("孙恩—卢循起义（399）", 399, 0, "researched-090-399", ["dongjin"])),
        "event_dongjin_011": dict(year=399, end=412, seq=10, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "法显西行起点的东晋")], people=ruler_people(["emperor_dongjin_010"], ["法显西行起点的晋安帝"]) + [person("jin_faxian", "西行求法的僧人法显", "dongjin")], mode="no-territorial-change", basis="法显西行求法是跨区域宗教文化交流，不构成399年的政权边界变化。", default=one("法显西行求法（399）", 399, 10, "researched-090-399", ["dongjin"])),
        "event_dongjin_012": dict(year=403, end=404, seq=10, timeline="eastern_jin_sixteen_kingdoms", primary="huan_chu", relations=[relation("huan_chu", "primary", "桓玄篡位建立的桓楚"), relation("dongjin", "target", "403年被废的东晋")], people=ruler_people(["ruler_huan_chu_huan_xuan", "emperor_dongjin_010"], ["篡晋称帝的桓玄", "被废的晋安帝"]), mode="requires-before-after", basis="403年桓玄废晋安帝、自立为帝，建立桓楚；前图为东晋，后图以同年完整来源多边形改标为桓楚并保留北方并存政权。", before=one("桓玄篡晋之前", 403, 0, "researched-091-403", ["dongjin"]), after=one("桓玄篡晋之后", 403, 10, "researched-440-403-huanchu-after", ["huan_chu"])),
        "event_dongjin_huanchu_restoration": dict(year=404, end=None, seq=10, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "桓楚覆亡后复辟的东晋"), relation("huan_chu", "target", "404年被推翻的桓楚")], people=ruler_people(["emperor_dongjin_010", "ruler_huan_chu_huan_xuan"], ["复辟后的晋安帝", "败亡的桓楚君主桓玄"]) + [person("figure_emperor_liusong_001", "起兵讨桓、恢复晋室的刘裕", "dongjin"), person("jin_liuyi", "参与讨桓的刘毅", "dongjin")], mode="requires-before-after", basis="404年刘裕等讨平桓玄，东晋复辟；前图为桓楚政局，后图为独立404年完整东晋政局。", before=one("东晋复辟之前", 403, 10, "researched-440-403-huanchu-after", ["huan_chu"]), after=one("东晋复辟之后", 404, 10, "researched-442-404-jin-restoration", ["dongjin"])),
        "event_dongjin_013": dict(year=405, end=None, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "陶渊明归隐时期的复辟后东晋")], people=ruler_people(["emperor_dongjin_010"], ["陶渊明归隐时的晋安帝"]) + [person("jin_taoyuanming", "辞彭泽令、归隐田园的陶渊明", "dongjin")], mode="no-territorial-change", basis="陶渊明405年归隐是文化与个人行止事件，桓楚覆亡后的政权恢复已由404年事件单独以两图呈现。", default=one("陶渊明归隐（405）", 405, 0, "researched-092-405", ["dongjin"])),
        "event_dongjin_014": dict(year=409, end=417, seq=0, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "刘裕北伐时期的东晋")], people=ruler_people(["emperor_dongjin_010"], ["刘裕北伐初期的晋安帝"]) + [person("figure_emperor_liusong_001", "掌握东晋军权并发动北伐的刘裕", "dongjin")], mode="no-territorial-change", basis="409年开始的刘裕北伐包括灭南燕及后续攻后秦等阶段；后秦覆亡与长安收复另以417年事件的前后整图表示，避免将多阶段战果提前并入409年。", default=one("刘裕北伐开始（409）", 409, 0, "researched-093-409", ["dongjin"])),
        "event_dongjin_later_qin_fall": dict(year=417, end=None, seq=10, timeline="eastern_jin_sixteen_kingdoms", primary="dongjin", relations=[relation("dongjin", "primary", "攻克长安、暂时收复关中的东晋"), relation("later_qin", "target", "417年覆亡的后秦")], people=ruler_people(["emperor_dongjin_010", "ruler_later_qin_yao_hong"], ["授权北伐的晋安帝", "后秦末主姚泓"]) + [person("figure_emperor_liusong_001", "攻克长安的东晋主帅刘裕", "dongjin")], mode="requires-before-after", basis="417年刘裕军攻克长安，姚泓降，后秦灭亡；前图保留416年后秦，后图为417年后秦退出后的完整东晋—北魏—吐谷浑政局。", before=one("刘裕灭后秦之前", 416, 0, "researched-443-416-liuyu-qin-before", ["dongjin", "later_qin"]), after=one("刘裕灭后秦之后", 417, 10, "researched-444-417-liuyu-qin-after", ["dongjin"])),
        "event_dongjin_018": dict(year=420, end=None, seq=0, timeline="northern_southern_dynasties", primary="liusong", relations=[relation("liusong", "primary", "刘裕受禅建立的刘宋"), relation("dongjin", "target", "420年终结的东晋")], people=ruler_people(["emperor_liusong_001", "emperor_dongjin_011"], ["受禅建立刘宋的刘裕", "禅让退位的晋恭帝"]), mode="requires-before-after", basis="420年刘裕受晋恭帝禅让建宋，东晋灭亡；前图为东晋、北魏、吐谷浑并存，后图为刘宋取代东晋后的完整同年政局。", before=one("刘宋建立之前", 409, 0, "researched-093-409", ["dongjin"]), after=one("刘宋建立之后", 420, 0, "researched-441-420-liusong-after", ["liusong"])),
    }

    # Existing Northern/Southern-dynasty data contains the same 420 transfer
    # as the next period's opening record.  Its sequence makes the timeline
    # order unambiguous while the Jin event remains the single pre/post proof.
    liusong_event = by_event.get("event_liusong_001")
    if liusong_event:
        liusong_event["sequenceInYear"] = 10
        default = liusong_event.get("mapViews", {}).get("default")
        if isinstance(default, dict):
            default["snapshotYear"] = 420
            default["snapshotSequenceInYear"] = 10

    def replace_presence(period_id: str, value: dict[str, Any]) -> None:
        periods = presence_doc.setdefault("periods", [])
        for index, current in enumerate(periods):
            if current.get("id") == period_id:
                periods[index] = value
                return
        periods.append(value)

    # The old 386--420 East Jin period would incorrectly demand an East Jin
    # feature after the 403 Huan Chu usurpation.  These explicit phases encode
    # the interruption and the 404 restoration without hiding coexisting states.
    presence_doc["periods"] = [period for period in presence_doc.get("periods", []) if period.get("id") != "dongjin-386-420"]
    presence_rows = [
        ("xijin-western-265-316", "xijin", ["western_jin"], 265, 0, 316, 10, "西晋", "event_xijin_001", "西晋自265年建立至316年长安陷落前，须在西晋主时间轴的相关事件地图中持续呈现。"),
        ("han-zhao-western-304-319", "han_zhao", ["western_jin"], 304, 10, 319, 0, "汉赵", "event_jin_han_zhao_founding", "汉赵自304年刘渊建国后，在西晋末期事件地图中持续呈现；319年改国号赵后不再以汉赵名称延续。"),
        ("cheng-han-western-311-317", "cheng_han", ["western_jin"], 311, 0, 317, 0, "成汉", "event_xijin_008", "成汉已在蜀地稳定存在；应用从311年首个相关完整地图开始，至东晋主时间轴接续前持续显示。"),
        ("tuyuhun-jin-311-420", "tuyuhun", ["western_jin", "eastern_jin_sixteen_kingdoms"], 311, 0, 420, 0, "吐谷浑", "event_xijin_008", "吐谷浑在两晋相关时段的全局地图中持续存在；它不是每一事件的直接参与者，但不得在无关事件中消失。"),
        ("dongjin-317-403", "dongjin", ["eastern_jin_sixteen_kingdoms"], 317, 0, 403, 10, "东晋", "event_dongjin_001", "东晋自317年建国后持续存在，至403年桓玄篡位后的同年后相位为止。"),
        ("huan-chu-403-404", "huan_chu", ["eastern_jin_sixteen_kingdoms"], 403, 10, 404, 10, "桓楚", "event_dongjin_012", "桓楚自403年篡晋后短暂存在，至404年东晋复辟后的同年后相位终结。"),
        ("dongjin-restored-404-420", "dongjin", ["eastern_jin_sixteen_kingdoms"], 404, 10, 420, 0, "东晋", "event_dongjin_huanchu_restoration", "东晋404年复辟后持续存在，至420年刘裕受禅前不得从事件地图消失。"),
        ("former-liang-jin-317-376", "former_liang", ["eastern_jin_sixteen_kingdoms"], 317, 0, 376, 0, "前凉", "event_dongjin_001", "前凉在河西走廊长期存在，317年至376年覆亡前应在相关东晋事件地图中持续显示。"),
        ("later-zhao-jin-328-351", "later_zhao", ["eastern_jin_sixteen_kingdoms"], 328, 0, 351, 0, "后赵", "event_dongjin_005", "应用首个含后赵完整来源图为328年；其后至351年瓦解前不得在相关地图中消失。"),
        ("former-yan-jin-350-371", "former_yan", ["eastern_jin_sixteen_kingdoms"], 350, 0, 371, 0, "前燕", "event_dongjin_016", "前燕在应用350年首个相关全图中已存在，至370年为前秦所灭后的下一年之前持续显示。"),
        ("former-qin-jin-353-394", "former_qin", ["eastern_jin_sixteen_kingdoms"], 353, 0, 394, 0, "前秦", "event_dongjin_007", "前秦在353年首个相关全图中存在；383年淝水战败不等于即时消失，至394年终结前持续呈现。"),
        ("later-qin-jin-399-417", "later_qin", ["eastern_jin_sixteen_kingdoms"], 399, 0, 417, 10, "后秦", "event_dongjin_010", "后秦在399年相关全图中持续存在，417年刘裕攻克长安后的后相位不再显示。"),
        ("later-yan-jin-399-407", "later_yan", ["eastern_jin_sixteen_kingdoms"], 399, 0, 407, 0, "后燕", "event_dongjin_010", "后燕在399年相关全图中存在，407年政权终结前应持续显示。"),
    ]
    for period_id, polity_id, timelines, start_year, start_seq, end_year, end_seq, label, event_id, basis in presence_rows:
        replace_presence(period_id, {"id": period_id, "polityId": polity_id, "timelinePeriodIds": timelines, "startYear": start_year, "startSequenceInYear": start_seq, "endYear": end_year, "endSequenceInYear": end_seq, "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": label, "transitionEventId": event_id, "historicalBasis": basis})
    replace_presence("liusong-420-479", {"id": "liusong-420-479", "polityId": "liusong", "timelinePeriodIds": ["northern_southern_dynasties"], "startYear": 420, "startSequenceInYear": 0, "endYear": 479, "endSequenceInYear": 0, "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": "刘宋", "transitionEventId": "event_dongjin_018", "historicalBasis": "420年刘裕受禅建立刘宋；该同一政治转移由东晋末事件的前后整图记录，刘宋在南北朝主时间轴中持续呈现至479年。"})

    aliases = {
        "xijin": {"西晋", "Western Jin"}, "dongjin": {"东晋", "Eastern Jin"},
        "caowei": {"曹魏", "Cao Wei"}, "dongwu": {"东吴", "Eastern Wu"},
        "han_zhao": {"汉赵", "Former Zhao", "Han-Zhao"}, "cheng_han": {"成汉", "Cheng Han"},
        "former_liang": {"前凉", "Former Liang"}, "later_zhao": {"后赵", "Later Zhao"},
        "former_yan": {"前燕", "Former Yan"}, "former_qin": {"前秦", "Former Qin"},
        "later_qin": {"后秦", "Later Qin"}, "later_yan": {"后燕", "Later Yan"},
        "tuyuhun": {"吐谷浑", "Tuyuhun"}, "huan_chu": {"桓楚", "Huan Chu"},
        "beiwei": {"北魏", "Northern Wei"}, "liusong": {"刘宋", "Liu Song Dynasty"},
    }
    feature_polities = {name: polity_id for polity_id, names in aliases.items() for name in names}
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}
    documents: dict[str, dict[str, Any]] = {}

    def features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in documents:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            documents[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return documents[frame_id]["features"]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        candidates = []
        for feature in features(frame_id):
            props = feature.get("properties", {})
            names = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName")}
            if names & aliases[polity_id]:
                candidates.append(props)
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[row.get('id') for row in candidates]}")
        props = candidates[0]
        props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    # Every China feature occurring in a Jin event map gains the same canonical
    # binding as direct actors.  This is what lets the large-map legend locate
    # contemporary but non-participating polities as well.
    def bind_registered_china_features(frame_id: str) -> None:
        for feature in features(frame_id):
            props = feature.get("properties", {})
            if props.get("historicalContext") != "china":
                continue
            # A reviewed transition may retain the predecessor sourceName for
            # provenance while its display name identifies the successor.  The
            # visible name therefore has priority; sourceName is only a
            # fallback for ordinary source features.
            display_names = [str(props.get(key) or "") for key in ("nameZh", "nameEn")]
            mapped = unique([feature_polities[name] for name in display_names if name in feature_polities])
            if not mapped:
                source_name = str(props.get("sourceName") or "")
                mapped = [feature_polities[source_name]] if source_name in feature_polities else []
            if len(mapped) == 1:
                bind(frame_id, mapped[0])

    def active_presence(event: dict[str, Any], year: int, sequence: int) -> list[str]:
        point = (year, sequence)
        active: list[str] = []
        for period in presence_doc.get("periods", []):
            if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
                continue
            start = (period.get("startYear"), period.get("startSequenceInYear", 0))
            end = (period.get("endYear"), period.get("endSequenceInYear", 0))
            if not all(isinstance(value, int) for value in (*start, *end)):
                continue
            before_end = point <= end if period.get("endInclusive") else point < end
            if start <= point and before_end:
                active.append(period["polityId"])
        return unique(active)

    def view(event: dict[str, Any], view_id: str, payload: tuple[str, int, int, str, list[str]]) -> dict[str, Any]:
        label, year, sequence, frame_id, focus = payload
        bind_registered_china_features(frame_id)
        represented = active_presence(event, year, sequence)
        for polity_id in focus:
            bind(frame_id, polity_id)
            represented.append(polity_id)
        represented = unique(represented)
        # Active political subjects must be declared only when a same-frame
        # geometry exists.  This prevents a defeated polity from leaking into
        # an after-view merely because the event relates to it.
        represented = [polity_id for polity_id in represented if (frame_id, polity_id) in bound]
        return {"id": view_id, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence, "frameId": frame_id, "focusPolityIds": focus, "representedPolityIds": represented}

    for event_id, spec in specs.items():
        if event_id not in by_event:
            # The two explicit restoration/conquest records are inserted just
            # below, after their descriptive base data has been declared.
            continue
        event = by_event[event_id]
        event.update({"year": spec["year"], "endYear": spec["end"], "sequenceInYear": spec["seq"], "timelinePeriodId": spec["timeline"], "primaryPolityId": spec["primary"], "polityRelations": spec["relations"], "involvedPolityIds": [row["polityId"] for row in spec["relations"]], "participants": spec["people"], "territoryChange": {"mode": spec["mode"], "basisZh": spec["basis"]}})
        event["relatedFigureIds"] = unique([figure_id for figure_id in event.get("relatedFigureIds", []) if figure_id in figure_ids] + [item["figureId"] for item in spec["people"] if item.get("figureId")])
        if spec["mode"] == "requires-before-after":
            before = view(event, f"{event_id}-before", spec["before"])
            after = view(event, f"{event_id}-after", spec["after"])
            event["mapViews"] = {"default": after, "before": before, "after": after}
        else:
            default = view(event, f"{event_id}-map", spec["default"])
            event["mapViews"] = {"default": default}

    new_events = [
        {"id": "event_dongjin_huanchu_restoration", "nameZh": "刘裕讨平桓楚，东晋复辟", "dynastyId": "jin", "type": "military", "importance": 5, "location": "建康（今南京）", "locationCoords": [118.79, 32.06], "shortDesc": "刘裕等起兵讨桓，桓玄败亡，东晋于404年复辟。", "detail": "403年桓玄篡晋后，刘裕、刘毅等在京口起兵。404年桓玄败走并最终败亡，晋安帝复位，东晋恢复。该复辟并未消除北方并行政权，地图保留东晋、北魏、后燕、后秦与吐谷浑的同年完整格局。", "relatedEventIds": ["event_dongjin_012", "event_dongjin_013"], "relatedFigureIds": []},
        {"id": "event_dongjin_later_qin_fall", "nameZh": "刘裕灭后秦，收复长安", "dynastyId": "jin", "type": "military", "importance": 5, "location": "长安", "locationCoords": [108.94, 34.34], "shortDesc": "417年刘裕军攻克长安，姚泓投降，后秦灭亡。", "detail": "刘裕在北伐后期进军关中。417年东晋军攻克长安，后秦末主姚泓投降，后秦政权终结。东晋在关中的控制并不长久，地图只呈现后秦退出当时的完整政局，不将后来的刘宋疆域提前投射到417年。", "relatedEventIds": ["event_dongjin_014", "event_dongjin_018"], "relatedFigureIds": []},
    ]
    for event in new_events:
        upsert(events, event)
        by_event[event["id"]] = event
    # Reapply specs for newly inserted events now that their base records exist.
    for event_id in ("event_dongjin_huanchu_restoration", "event_dongjin_later_qin_fall"):
        spec = specs[event_id]
        event = by_event[event_id]
        event.update({"year": spec["year"], "endYear": spec["end"], "sequenceInYear": spec["seq"], "timelinePeriodId": spec["timeline"], "primaryPolityId": spec["primary"], "polityRelations": spec["relations"], "involvedPolityIds": [row["polityId"] for row in spec["relations"]], "participants": spec["people"], "territoryChange": {"mode": spec["mode"], "basisZh": spec["basis"]}})
        event["relatedFigureIds"] = unique([item["figureId"] for item in spec["people"] if item.get("figureId")])
        before = view(event, f"{event_id}-before", spec["before"])
        after = view(event, f"{event_id}-after", spec["after"])
        event["mapViews"] = {"default": after, "before": before, "after": after}

    backlinks: dict[str, list[str]] = {}
    for event_id in specs:
        for item in by_event[event_id].get("participants", []):
            if item.get("figureId"):
                backlinks.setdefault(item["figureId"], []).append(event_id)
    for figure in figures:
        if figure.get("id") in backlinks:
            figure["relatedEventIds"] = unique(list(figure.get("relatedEventIds", [])) + backlinks[figure["id"]])

    compact = load("territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, document in documents.items():
        catalog_ids = []
        for feature in document["features"]:
            feature["properties"]["catalogId"] = map_builder.canonical_key(feature)
            catalogue[feature["properties"]["catalogId"]] = feature
            catalog_ids.append(feature["properties"]["catalogId"])
        if frame_id not in compact_frames:
            compact_frames[frame_id] = {"id": frame_id, "eventYears": frames[frame_id].get("eventYears", [frames[frame_id].get("snapshotYear")]), "catalogIds": []}
            compact.setdefault("frames", []).append(compact_frames[frame_id])
        compact_frames[frame_id]["catalogIds"] = catalog_ids
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"completed": len(specs), "addedEvents": [event["id"] for event in new_events], "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
