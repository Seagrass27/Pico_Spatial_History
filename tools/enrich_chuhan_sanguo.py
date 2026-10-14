#!/usr/bin/env python3
"""Add complete relationship records for Chu-Han and Three Kingdoms events.

The script is intentionally declarative: every edited event lists its political
actors, participants, exact ruler terms, and reviewed map frame.  It can be run
repeatedly; records are upserted by ID rather than appended blindly.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


def load_array(name: str) -> list[dict[str, Any]]:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def write_array(name: str, value: list[dict[str, Any]]) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_object(name: str) -> dict[str, Any]:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def write_object(name: str, value: dict[str, Any]) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def upsert(records: list[dict[str, Any]], additions: list[dict[str, Any]]) -> None:
    by_id = {record["id"]: index for index, record in enumerate(records)}
    for addition in additions:
        index = by_id.get(addition["id"])
        if index is None:
            by_id[addition["id"]] = len(records)
            records.append(addition)
        else:
            records[index] = addition


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def participant(
    figure_id: str | None,
    polity_id: str | None,
    role: str,
    ruler_term_id: str | None = None,
) -> dict[str, str]:
    value: dict[str, str] = {"figureId": figure_id, "role": role}
    if polity_id:
        value["polityId"] = polity_id
    if ruler_term_id:
        value["rulerTermId"] = ruler_term_id
    return value


def map_view(year: int, frame_id: str, focus: list[str], label: str = "事件时") -> dict[str, Any]:
    return {
        "default": {
            "id": f"frame-{year}",
            "label": label,
            "year": year,
            "frameId": frame_id,
            "focusPolityIds": focus,
        }
    }


NEW_POLITIES = [
    {
        "id": "zhangchu",
        "nameZh": "张楚政权",
        "nameEn": "Zhang Chu",
        "startYear": -209,
        "endYear": -208,
        "capital": "陈县",
        "dynastyId": "qin",
        "color": "#A24B3F",
        "chgisRegions": [],
        "note": "陈胜起义建立的短暂反秦政权；没有稳定疆域，地图以秦末背景图呈现。",
    },
    {
        "id": "restored_chu",
        "nameZh": "楚怀王政权",
        "nameEn": "Restored Chu",
        "startYear": -208,
        "endYear": -206,
        "capital": "盱眙（楚怀王驻地）",
        "dynastyId": "qin",
        "color": "#8A5A63",
        "chgisRegions": [],
        "note": "秦末复立的楚政权。项羽在巨鹿、鸿门阶段以诸侯联军主帅身份活动，其后才建立西楚。",
    },
    {
        "id": "liubang_forces",
        "nameZh": "刘邦军政集团",
        "nameEn": "Liu Bang Forces",
        "startYear": -209,
        "endYear": -206,
        "capital": "沛县、关中（行军政权）",
        "dynastyId": "qin",
        "color": "#C8A96E",
        "chgisRegions": [],
        "note": "刘邦由沛公至入关阶段的军政集团；前206年受封汉王后由汉王政权承接。",
    },
    {
        "id": "xiongnu",
        "nameZh": "匈奴",
        "nameEn": "Xiongnu",
        "startYear": -209,
        "endYear": 48,
        "capital": "漠北单于庭",
        "dynastyId": "han",
        "color": "#6B7B8E",
        "chgisRegions": [],
        "note": "冒顿统一后的匈奴单于政权；与汉初长期对峙。",
    },
    {
        "id": "yellow_turban",
        "nameZh": "黄巾军",
        "nameEn": "Yellow Turban Movement",
        "startYear": 184,
        "endYear": 205,
        "capital": "冀州起兵地",
        "dynastyId": "han",
        "color": "#C99A2E",
        "chgisRegions": [],
        "note": "张角领导的宗教与农民战争集团；无稳定全国性疆域。",
    },
    {
        "id": "yuanshao_regime",
        "nameZh": "袁绍政权",
        "nameEn": "Yuan Shao Regime",
        "startYear": 190,
        "endYear": 202,
        "capital": "邺城（后期）",
        "dynastyId": "han",
        "color": "#936B5B",
        "chgisRegions": [],
        "note": "袁绍在河北形成的军阀政权；官渡之战后瓦解。",
    },
    {
        "id": "sun_wu_regime",
        "nameZh": "孙吴政权",
        "nameEn": "Sun Wu Regime",
        "startYear": 200,
        "endYear": 222,
        "capital": "建业（后期）",
        "dynastyId": "han",
        "color": "#3D7992",
        "chgisRegions": [],
        "note": "孙权继承江东后形成的政权；222年受封吴王，后由东吴承接。",
    },
    {
        "id": "liubei_regime",
        "nameZh": "刘备政权",
        "nameEn": "Liu Bei Regime",
        "startYear": 207,
        "endYear": 221,
        "capital": "成都（214年后）",
        "dynastyId": "han",
        "color": "#B86952",
        "chgisRegions": [],
        "note": "刘备取得益州至建立蜀汉前的政权；221年由蜀汉承接。",
    },
]


NEW_FIGURES = [
    {"id": "qin_huhai", "dynastyId": "qin", "nameZh": "胡亥", "nameEn": "Huhai", "birthYear": -230, "deathYear": -207, "domain": "ruler", "tags": ["秦二世", "秦末"], "shortBio": "秦始皇少子，赵高、李斯拥立为秦二世。其统治期间各地反秦起义爆发，秦帝国迅速崩解。", "achievements": ["在位期间仍维持秦帝国中央名义"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "qin_ziying", "dynastyId": "qin", "nameZh": "子婴", "nameEn": "Ziying", "birthYear": None, "deathYear": -206, "domain": "ruler", "tags": ["秦王", "亡国"], "shortBio": "秦末宗室，诛赵高后以秦王名义短暂主持政局，刘邦入关后投降。", "achievements": ["诛杀赵高", "短暂稳定秦末政局"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "chu_huai_ii", "dynastyId": "qin", "nameZh": "熊心", "nameEn": "King Huai II of Chu", "birthYear": None, "deathYear": -206, "domain": "ruler", "tags": ["楚怀王", "反秦"], "shortBio": "楚怀王后裔，秦末被拥立为楚怀王，名义上统领反秦诸侯，后为项羽所杀。", "achievements": ["为反秦诸侯提供共同政治名义"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "xiongnu_modu", "dynastyId": "han", "nameZh": "冒顿", "nameEn": "Modu Chanyu", "birthYear": None, "deathYear": -174, "domain": "ruler", "tags": ["匈奴单于", "白登之围"], "shortBio": "匈奴单于，统一北方草原诸部，前200年围困刘邦于白登山。", "achievements": ["统一匈奴诸部", "形成汉初北方强权"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "han_liuhong", "dynastyId": "han", "nameZh": "刘宏", "nameEn": "Emperor Ling of Han", "birthYear": 156, "deathYear": 189, "domain": "ruler", "tags": ["汉灵帝", "黄巾起义"], "shortBio": "东汉灵帝，在位后期宦官、外戚与地方豪强矛盾尖锐，黄巾起义爆发。", "achievements": ["维持东汉中央名义至黄巾起义前夕"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "han_liubian", "dynastyId": "han", "nameZh": "刘辩", "nameEn": "Liu Bian", "birthYear": 176, "deathYear": 190, "domain": "ruler", "tags": ["少帝", "董卓乱政"], "shortBio": "汉灵帝长子，何进死后即位，旋被董卓废黜。", "achievements": ["东汉末年皇位更替的关键人物"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "han_liuxie", "dynastyId": "han", "nameZh": "刘协", "nameEn": "Emperor Xian of Han", "birthYear": 181, "deathYear": 234, "domain": "ruler", "tags": ["汉献帝", "挟天子以令诸侯"], "shortBio": "东汉末帝，先后受董卓、李傕郭汜与曹操控制，220年禅位于曹丕。", "achievements": ["维持东汉皇统至220年"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "han_caocao", "dynastyId": "han", "nameZh": "曹操", "nameEn": "Cao Cao", "birthYear": 155, "deathYear": 220, "domain": "ruler", "tags": ["曹操", "官渡", "赤壁"], "shortBio": "东汉末年政治家、军事家。迎奉汉献帝后控制北方，奠定曹魏基础。", "achievements": ["统一北方大部", "官渡战胜袁绍", "推行屯田"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "han_caopi", "dynastyId": "sanguo", "nameZh": "曹丕", "nameEn": "Cao Pi", "birthYear": 187, "deathYear": 226, "domain": "ruler", "tags": ["魏文帝", "代汉"], "shortBio": "曹操之子，220年受汉献帝禅让，建立曹魏。", "achievements": ["建立曹魏", "推行九品中正制"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "shu_liubei", "dynastyId": "sanguo", "nameZh": "刘备", "nameEn": "Liu Bei", "birthYear": 161, "deathYear": 223, "domain": "ruler", "tags": ["蜀汉昭烈帝", "赤壁", "夷陵"], "shortBio": "东汉末年军阀，赤壁后取得益州，221年称帝建立蜀汉。", "achievements": ["参与孙刘联盟", "建立蜀汉"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "wu_sunquan", "dynastyId": "sanguo", "nameZh": "孙权", "nameEn": "Sun Quan", "birthYear": 182, "deathYear": 252, "domain": "ruler", "tags": ["孙吴", "赤壁", "吴大帝"], "shortBio": "孙策之弟，继承江东基业，参与赤壁之战，后建立东吴。", "achievements": ["巩固江东", "参与赤壁抗曹", "建立东吴"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "wu_zhouyu", "dynastyId": "sanguo", "nameZh": "周瑜", "nameEn": "Zhou Yu", "birthYear": 175, "deathYear": 210, "domain": "military", "tags": ["赤壁", "东吴"], "shortBio": "孙吴名将，赤壁之战中统率孙刘联军主力抗击曹操。", "achievements": ["赤壁之战击败曹操", "巩固孙吴长江防线"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "caowei_caorui", "dynastyId": "sanguo", "nameZh": "曹叡", "nameEn": "Cao Rui", "birthYear": 204, "deathYear": 239, "domain": "ruler", "tags": ["魏明帝", "诸葛亮北伐"], "shortBio": "曹魏第二位皇帝，在位期间多次应对蜀汉北伐。", "achievements": ["维持曹魏对蜀作战能力"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "caowei_caofang", "dynastyId": "sanguo", "nameZh": "曹芳", "nameEn": "Cao Fang", "birthYear": 231, "deathYear": 274, "domain": "ruler", "tags": ["魏齐王", "高平陵之变"], "shortBio": "曹魏皇帝，高平陵之变后实权转入司马氏。", "achievements": ["在位见证司马氏掌握曹魏政权"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "caowei_caomao", "dynastyId": "sanguo", "nameZh": "曹髦", "nameEn": "Cao Mao", "birthYear": 241, "deathYear": 260, "domain": "ruler", "tags": ["魏高贵乡公", "讨伐司马昭"], "shortBio": "曹魏皇帝，260年试图亲率近臣讨伐司马昭，兵败被杀。", "achievements": ["以行动反抗司马氏专权"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "caowei_caohuan", "dynastyId": "sanguo", "nameZh": "曹奂", "nameEn": "Cao Huan", "birthYear": 246, "deathYear": 302, "domain": "ruler", "tags": ["魏元帝", "禅让"], "shortBio": "曹魏末帝，265年禅位于司马炎，曹魏结束。", "achievements": ["完成曹魏至西晋的政权交接"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "shu_liushan", "dynastyId": "sanguo", "nameZh": "刘禅", "nameEn": "Liu Shan", "birthYear": 207, "deathYear": 271, "domain": "ruler", "tags": ["蜀汉后主", "蜀汉灭亡"], "shortBio": "刘备之子，继位后由诸葛亮辅政，263年向魏投降，蜀汉灭亡。", "achievements": ["维持蜀汉四十余年"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "jin_simayi", "dynastyId": "sanguo", "nameZh": "司马懿", "nameEn": "Sima Yi", "birthYear": 179, "deathYear": 251, "domain": "ruler", "tags": ["高平陵之变", "曹魏"], "shortBio": "曹魏重臣，高平陵之变诛曹爽后掌握魏国军政大权，为西晋建立奠基。", "achievements": ["发动高平陵之变", "奠定司马氏政权基础"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "jin_simazhao", "dynastyId": "sanguo", "nameZh": "司马昭", "nameEn": "Sima Zhao", "birthYear": 211, "deathYear": 265, "domain": "ruler", "tags": ["伐蜀", "晋王"], "shortBio": "司马氏第三代实际执政者，灭蜀后受封晋王，为司马炎代魏创造条件。", "achievements": ["主持灭蜀", "受封晋王"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "jin_simayan", "dynastyId": "jin", "nameZh": "司马炎", "nameEn": "Sima Yan", "birthYear": 236, "deathYear": 290, "domain": "ruler", "tags": ["晋武帝", "晋灭吴"], "shortBio": "司马昭之子，265年代魏建晋，280年灭吴统一全国。", "achievements": ["建立西晋", "灭吴统一"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "wu_sunhao", "dynastyId": "sanguo", "nameZh": "孙皓", "nameEn": "Sun Hao", "birthYear": 242, "deathYear": 284, "domain": "ruler", "tags": ["吴末帝", "晋灭吴"], "shortBio": "东吴末帝，280年向西晋投降，东吴结束。", "achievements": ["东吴末期统治者"], "relatedEmperorIds": [], "relatedEventIds": []},
    {"id": "caowei_chenqun", "dynastyId": "sanguo", "nameZh": "陈群", "nameEn": "Chen Qun", "birthYear": 186, "deathYear": 236, "domain": "politician", "tags": ["九品中正制", "曹魏"], "shortBio": "曹魏重臣，通常被认为是九品中正制的主要制度设计者。", "achievements": ["主持九品中正制"], "relatedEmperorIds": [], "relatedEventIds": []},
]


NEW_TERMS = [
    {"id": "ruler_zhangchu_chensheng", "figureId": "qin_chensheng", "polityId": "zhangchu", "authorityType": "sovereign", "nameZh": "陈胜", "titleZh": "张楚王", "startYear": -209, "endYear": -208, "eraNames": [], "tags": ["张楚"], "shortDesc": "陈胜起义后建立张楚政权。", "achievements": ["发动中国历史上著名的秦末起义"], "note": ""},
    {"id": "ruler_restored_chu_huai_ii", "figureId": "chu_huai_ii", "polityId": "restored_chu", "authorityType": "sovereign", "nameZh": "熊心", "titleZh": "楚怀王", "startYear": -208, "endYear": -206, "eraNames": [], "tags": ["反秦诸侯"], "shortDesc": "秦末复立楚政权的名义领袖。", "achievements": ["提供反秦共同政治名义"], "note": ""},
    {"id": "ruler_restored_chu_xiangyu", "figureId": "qin_xiangyu", "polityId": "restored_chu", "authorityType": "leader", "nameZh": "项羽", "titleZh": "诸侯联军主帅", "startYear": -207, "endYear": -206, "eraNames": [], "tags": ["巨鹿", "鸿门"], "shortDesc": "项羽在西楚建立前的诸侯联军军事与政治领袖。", "achievements": ["巨鹿破秦", "主导入关后诸侯格局"], "note": "用于前206年正式称西楚霸王之前的事件。"},
    {"id": "ruler_liubang_forces", "figureId": "han_liubang", "polityId": "liubang_forces", "authorityType": "leader", "nameZh": "刘邦", "titleZh": "沛公", "startYear": -209, "endYear": -206, "eraNames": [], "tags": ["反秦", "入关"], "shortDesc": "刘邦在受封汉王前的军政集团领袖。", "achievements": ["先入关中", "促成秦王子婴投降"], "note": ""},
    {"id": "ruler_xiongnu_modu", "figureId": "xiongnu_modu", "polityId": "xiongnu", "authorityType": "sovereign", "nameZh": "冒顿", "titleZh": "匈奴单于", "startYear": -209, "endYear": -174, "eraNames": [], "tags": ["白登"], "shortDesc": "汉初匈奴最高统治者。", "achievements": ["统一草原诸部"], "note": ""},
    {"id": "ruler_yellow_turban_zhangjue", "figureId": "han_zhangjue", "polityId": "yellow_turban", "authorityType": "leader", "nameZh": "张角", "titleZh": "天公将军", "startYear": 184, "endYear": 184, "eraNames": [], "tags": ["太平道", "黄巾"], "shortDesc": "黄巾起义领导者。", "achievements": ["组织黄巾起义"], "note": ""},
    {"id": "ruler_donghan_dongzhuo", "figureId": "han_dongzhuo", "polityId": "donghan", "authorityType": "leader", "nameZh": "董卓", "titleZh": "相国、实际执政者", "startYear": 189, "endYear": 192, "eraNames": [], "tags": ["废立", "迁都"], "shortDesc": "入洛后控制东汉朝廷的军阀。", "achievements": ["控制东汉朝廷"], "note": ""},
    {"id": "ruler_yuanshao", "figureId": "han_yuanshao", "polityId": "yuanshao_regime", "authorityType": "leader", "nameZh": "袁绍", "titleZh": "冀州牧、诸侯盟主", "startYear": 190, "endYear": 202, "eraNames": [], "tags": ["关东联军", "官渡"], "shortDesc": "关东诸侯联盟的重要领袖，后据河北。", "achievements": ["组织关东诸侯讨董", "控制河北"], "note": ""},
    {"id": "ruler_caowei_caocao", "figureId": "han_caocao", "polityId": "caowei", "authorityType": "leader", "nameZh": "曹操", "titleZh": "曹操政权领袖", "startYear": 196, "endYear": 220, "eraNames": [], "tags": ["许都", "官渡", "赤壁"], "shortDesc": "迎奉献帝后掌握北方军政大权的实际领袖。", "achievements": ["统一北方大部", "奠定曹魏基础"], "note": "不以追尊的魏武帝称号展示其生前事件。"},
    {"id": "ruler_sunwu_sunquan", "figureId": "wu_sunquan", "polityId": "sun_wu_regime", "authorityType": "leader", "nameZh": "孙权", "titleZh": "孙吴政权领袖", "startYear": 200, "endYear": 222, "eraNames": [], "tags": ["江东", "赤壁"], "shortDesc": "孙策去世后主持江东军政。", "achievements": ["巩固江东", "参与赤壁抗曹"], "note": ""},
    {"id": "ruler_dongwu_sunquan_king", "figureId": "wu_sunquan", "polityId": "dongwu", "authorityType": "sovereign", "nameZh": "孙权", "titleZh": "吴王", "startYear": 222, "endYear": 229, "eraNames": [], "tags": ["孙吴"], "shortDesc": "222年受封吴王后的孙吴统治者。", "achievements": ["确立孙吴政权"], "note": "229年称帝后由皇帝任期承接。"},
    {"id": "ruler_liubei_regime", "figureId": "shu_liubei", "polityId": "liubei_regime", "authorityType": "leader", "nameZh": "刘备", "titleZh": "刘备政权领袖", "startYear": 207, "endYear": 221, "eraNames": [], "tags": ["赤壁", "益州"], "shortDesc": "赤壁后取得益州、建立蜀汉前的刘备政权领袖。", "achievements": ["取得益州", "奠定蜀汉基础"], "note": ""},
    {"id": "ruler_shuhan_zhugeliang", "figureId": "shu_zhugeliang", "polityId": "shuhan", "authorityType": "leader", "nameZh": "诸葛亮", "titleZh": "丞相、实际执政者", "startYear": 223, "endYear": 234, "eraNames": [], "tags": ["北伐", "蜀汉"], "shortDesc": "刘备去世后辅佐刘禅并主持蜀汉军政。", "achievements": ["平定南中", "多次北伐"], "note": ""},
    {"id": "ruler_caowei_simayi", "figureId": "jin_simayi", "polityId": "caowei", "authorityType": "leader", "nameZh": "司马懿", "titleZh": "太傅、实际执政者", "startYear": 239, "endYear": 251, "eraNames": [], "tags": ["高平陵"], "shortDesc": "高平陵之变后实际掌握曹魏军政。", "achievements": ["发动高平陵之变"], "note": ""},
    {"id": "ruler_caowei_simashi", "figureId": "jin_simashi", "polityId": "caowei", "authorityType": "leader", "nameZh": "司马师", "titleZh": "大将军、实际执政者", "startYear": 249, "endYear": 255, "eraNames": [], "tags": ["司马氏"], "shortDesc": "司马懿去世后继续掌握曹魏军政。", "achievements": ["巩固司马氏权力"], "note": ""},
    {"id": "ruler_caowei_simazhao", "figureId": "jin_simazhao", "polityId": "caowei", "authorityType": "leader", "nameZh": "司马昭", "titleZh": "相国、实际执政者", "startYear": 255, "endYear": 264, "eraNames": [], "tags": ["伐蜀", "司马昭之心"], "shortDesc": "曹魏末期实际执政者。", "achievements": ["主持灭蜀"], "note": ""},
    {"id": "ruler_xijin_simazhao", "figureId": "jin_simazhao", "polityId": "xijin", "authorityType": "sovereign", "nameZh": "司马昭", "titleZh": "晋王", "startYear": 264, "endYear": 265, "eraNames": [], "tags": ["晋王"], "shortDesc": "受封晋王，西晋建立前的过渡统治者。", "achievements": ["为代魏建立西晋完成制度准备"], "note": ""},
]


TERM_PATCHES = {
    "emperor_qin_002": {"figureId": "qin_huhai"},
    "emperor_qin_003": {"figureId": "qin_ziying"},
    "emperor_donghan_012": {"figureId": "han_liuhong"},
    "emperor_donghan_013": {"figureId": "han_liubian"},
    "emperor_donghan_014": {"figureId": "han_liuxie"},
    "emperor_caowei_001": {"figureId": "han_caocao", "authorityType": "leader", "titleZh": "曹操政权领袖", "startYear": 196, "endYear": 220},
    "emperor_caowei_002": {"figureId": "han_caopi"},
    "emperor_caowei_003": {"figureId": "caowei_caorui"},
    "emperor_caowei_004": {"figureId": "caowei_caofang"},
    "emperor_caowei_005": {"figureId": "caowei_caomao"},
    "emperor_caowei_006": {"figureId": "caowei_caohuan"},
    "emperor_shuhan_001": {"figureId": "shu_liubei"},
    "emperor_shuhan_002": {"figureId": "shu_liushan"},
    "emperor_dongwu_001": {"figureId": "wu_sunquan", "startYear": 229, "endYear": 252},
    "emperor_dongwu_004": {"figureId": "wu_sunhao"},
    "emperor_xijin_001": {"figureId": "jin_simayan"},
}


EVENT_LINKS: dict[str, dict[str, Any]] = {
    "event_qin_014": {"timeline": "chu_han_transition", "primary": "zhangchu", "relations": [relation("zhangchu", "primary", "起义政权"), relation("qin", "opponent", "秦朝" )], "participants": [participant("qin_chensheng", "zhangchu", "张楚王、起义领袖", "ruler_zhangchu_chensheng"), participant("qin_wuguang", "zhangchu", "起义共同领导者"), participant("qin_huhai", "qin", "秦二世", "emperor_qin_002")], "map": map_view(-209, "researched-011--209", ["qin"], "秦末政局")},
    "event_qin_015": {"timeline": "chu_han_transition", "primary": "restored_chu", "relations": [relation("restored_chu", "primary", "楚方诸侯联军"), relation("qin", "opponent", "秦军")], "participants": [participant("qin_xiangyu", "restored_chu", "诸侯联军主帅", "ruler_restored_chu_xiangyu"), participant("qin_zhanghan", "qin", "秦军主将"), participant("qin_wangli", "qin", "秦军将领"), participant("qin_huhai", "qin", "秦二世", "emperor_qin_002")], "map": map_view(-207, "researched-012--207", ["restored_chu"], "秦末诸侯格局（约前207）")},
    "event_qin_016": {"timeline": "chu_han_transition", "primary": "liubang_forces", "relations": [relation("liubang_forces", "primary", "入关汉军"), relation("qin", "target", "秦朝")], "participants": [participant("han_liubang", "liubang_forces", "沛公、入关军主帅", "ruler_liubang_forces"), participant("qin_ziying", "qin", "秦王、降者", "emperor_qin_003")], "map": map_view(-207, "researched-012--207", ["restored_chu"], "秦末诸侯格局（约前207）")},
    "event_qin_017": {"timeline": "chu_han_transition", "primary": "restored_chu", "relations": [relation("restored_chu", "primary", "楚方诸侯联军"), relation("liubang_forces", "opponent", "刘邦军政集团")], "participants": [participant("qin_xiangyu", "restored_chu", "楚方主导者、诸侯联军主帅", "ruler_restored_chu_xiangyu"), participant("han_liubang", "liubang_forces", "沛公、刘邦军政集团领袖", "ruler_liubang_forces"), participant("qin_fanzeng", "restored_chu", "项羽谋主"), participant("han_zhangliang", "liubang_forces", "刘邦谋士"), participant("qin_xiangbo", "restored_chu", "项羽叔父、调停者")], "map": map_view(-206, "researched-013--206", ["han_kingdom", "western_chu"], "楚汉分封后的政局")},
    "event_xihan_001": {"timeline": "chu_han_transition", "primary": "han_kingdom", "relations": [relation("han_kingdom", "primary", "汉方"), relation("western_chu", "opponent", "楚方")], "participants": [participant("han_liubang", "han_kingdom", "汉方领袖", "rulership_han_kingdom_liubang"), participant("qin_xiangyu", "western_chu", "西楚领袖", "rulership_western_chu_xiangyu"), participant("han_hanxin", "han_kingdom", "汉军统帅"), participant("han_pengyue", "han_kingdom", "汉军盟友")], "map": {"default": {"id": "chuhan-stalemate", "label": "楚汉相持", "year": -206, "frameId": "researched-013--206", "focusPolityIds": ["han_kingdom", "western_chu"]}, "comparison": {"id": "han-founded", "label": "汉朝建立后", "year": -202, "frameId": "researched-014--202", "focusPolityIds": ["xihan"]}}},
    "event_xihan_003": {"timeline": "chu_han_transition", "primary": "xihan", "relations": [relation("xihan", "primary", "汉廷")], "participants": [participant("han_liubang", "xihan", "汉高祖、主导削藩", "emperor_xihan_001"), participant("han_hanxin", "xihan", "被诛的异姓王"), participant("han_pengyue", "xihan", "被诛的异姓王"), participant("han_yingbu", "xihan", "异姓王")], "map": map_view(-202, "researched-014--202", ["xihan"], "西汉建立后")},
    "event_xihan_002": {"timeline": "chu_han_transition", "primary": "xihan", "relations": [relation("xihan", "primary", "汉朝"), relation("xiongnu", "opponent", "匈奴")], "participants": [participant("han_liubang", "xihan", "汉高祖", "emperor_xihan_001"), participant("xiongnu_modu", "xiongnu", "匈奴单于", "ruler_xiongnu_modu"), participant("han_chenping", "xihan", "谋臣")], "map": map_view(-200, "researched-015--200", ["xihan", "xiongnu"], "汉匈对峙")},
    "event_donghan_014": {"timeline": "han", "primary": "yellow_turban", "relations": [relation("yellow_turban", "primary", "黄巾军"), relation("donghan", "opponent", "东汉朝廷")], "participants": [participant("han_zhangjue", "yellow_turban", "天公将军、起义领袖", "ruler_yellow_turban_zhangjue"), participant("han_liuhong", "donghan", "汉灵帝", "emperor_donghan_012")], "map": map_view(184, "researched-047-184", ["donghan"], "东汉末年政局")},
    "event_donghan_015": {"timeline": "han", "primary": "donghan", "relations": [relation("donghan", "primary", "东汉朝廷")], "participants": [participant("han_dongzhuo", "donghan", "相国、实际执政者", "ruler_donghan_dongzhuo"), participant("han_hejin", "donghan", "大将军"), participant("han_liubian", "donghan", "少帝", "emperor_donghan_013"), participant("han_liuxie", "donghan", "汉献帝", "emperor_donghan_014")], "map": map_view(189, "researched-048-189", ["donghan"], "东汉末年政局")},
    "event_donghan_016": {"timeline": "han", "primary": "yuanshao_regime", "relations": [relation("yuanshao_regime", "primary", "关东诸侯联盟"), relation("donghan", "target", "董卓控制下的朝廷")], "participants": [participant("han_yuanshao", "yuanshao_regime", "诸侯盟主", "ruler_yuanshao"), participant("han_dongzhuo", "donghan", "朝廷实际控制者", "ruler_donghan_dongzhuo"), participant("han_liuxie", "donghan", "汉献帝", "emperor_donghan_014")], "map": map_view(190, "researched-049-190", ["donghan"], "东汉末年政局")},
    "event_donghan_017": {"timeline": "han", "primary": "caowei", "relations": [relation("caowei", "primary", "曹操政权"), relation("donghan", "context", "东汉朝廷"), relation("yuanshao_regime", "opponent", "袁绍政权")], "participants": [participant("han_caocao", "caowei", "迎奉献帝的政权领袖", "ruler_caowei_caocao"), participant("han_liuxie", "donghan", "汉献帝", "emperor_donghan_014"), participant("han_yuanshao", "yuanshao_regime", "主要竞争者", "ruler_yuanshao"), participant("han_liubiao", "donghan", "荆州牧"), participant("han_sunce", "sun_wu_regime", "江东领袖")], "map": map_view(196, "researched-050-196", ["donghan"], "东汉名义下的军阀格局")},
    "event_donghan_018": {"timeline": "han", "primary": "caowei", "relations": [relation("caowei", "primary", "曹操政权"), relation("yuanshao_regime", "opponent", "袁绍政权")], "participants": [participant("han_caocao", "caowei", "曹操政权领袖", "ruler_caowei_caocao"), participant("han_yuanshao", "yuanshao_regime", "袁绍政权领袖", "ruler_yuanshao")], "map": map_view(200, "researched-051-200", ["caowei", "donghan"], "官渡之战时期")},
    "event_donghan_019": {"timeline": "han", "primary": "sun_wu_regime", "relations": [relation("sun_wu_regime", "primary", "孙刘联军主导方"), relation("liubei_regime", "ally", "刘备政权"), relation("caowei", "opponent", "曹操政权")], "participants": [participant("wu_sunquan", "sun_wu_regime", "孙吴政权领袖", "ruler_sunwu_sunquan"), participant("shu_liubei", "liubei_regime", "刘备政权领袖", "ruler_liubei_regime"), participant("han_caocao", "caowei", "曹操政权领袖", "ruler_caowei_caocao"), participant("wu_zhouyu", "sun_wu_regime", "联军主帅"), participant("shu_zhugeliang", "liubei_regime", "联军使者、谋臣")], "map": map_view(208, "researched-052-208", ["sun_wu_regime", "caowei"], "赤壁之战时期")},
    "event_caowei_004": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏"), relation("donghan", "context", "东汉（前朝）")], "participants": [participant("han_caopi", "caowei", "魏文帝、受禅者", "emperor_caowei_002"), participant("han_liuxie", "donghan", "汉献帝、禅位者", "emperor_donghan_014")], "map": map_view(220, "researched-055-220", ["caowei"], "曹魏建立")},
    "event_caowei_005": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏")], "participants": [participant("han_caopi", "caowei", "魏文帝", "emperor_caowei_002"), participant("caowei_chenqun", "caowei", "制度设计者")], "map": map_view(220, "researched-055-220", ["caowei"], "曹魏建立初期")},
    "event_donghan_021": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏"), relation("donghan", "context", "东汉（前朝）")], "participants": [participant("han_caopi", "caowei", "魏文帝、受禅者", "emperor_caowei_002"), participant("han_liuxie", "donghan", "汉献帝、禅位者", "emperor_donghan_014")], "map": map_view(220, "researched-055-220", ["caowei"], "汉魏政权更替")},
    "event_shuhan_001": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("caowei", "context", "曹魏")], "participants": [participant("shu_liubei", "shuhan", "蜀汉昭烈帝", "emperor_shuhan_001"), participant("han_caopi", "caowei", "魏文帝", "emperor_caowei_002")], "map": map_view(221, "researched-056-221", ["shuhan", "caowei"], "蜀汉建立")},
    "event_dongwu_001": {"timeline": "three_kingdoms", "primary": "dongwu", "relations": [relation("dongwu", "primary", "孙吴政权"), relation("caowei", "context", "曹魏")], "participants": [participant("wu_sunquan", "dongwu", "吴王、孙吴统治者", "ruler_dongwu_sunquan_king"), participant("han_caopi", "caowei", "魏文帝", "emperor_caowei_002")], "map": map_view(222, "researched-057-222", ["dongwu", "caowei"], "孙吴政权建立")},
    "event_shuhan_002": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("dongwu", "opponent", "东吴")], "participants": [participant("shu_liubei", "shuhan", "蜀汉昭烈帝、亲征主帅", "emperor_shuhan_001"), participant("wu_sunquan", "dongwu", "东吴统治者", "ruler_dongwu_sunquan_king"), participant("wu_luxun", "dongwu", "东吴主将")], "map": map_view(222, "researched-057-222", ["shuhan", "dongwu"], "夷陵之战时期")},
    "event_shuhan_004": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], "participants": [participant("shu_zhugeliang", "shuhan", "丞相、北伐主帅", "ruler_shuhan_zhugeliang"), participant("shu_liushan", "shuhan", "蜀汉后主", "emperor_shuhan_002"), participant("caowei_caorui", "caowei", "魏明帝", "emperor_caowei_003"), participant("shu_masu", "shuhan", "街亭守将")], "map": map_view(228, "researched-060-228", ["shuhan", "caowei"], "第一次北伐")},
    "event_shuhan_005": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], "participants": [participant("shu_zhugeliang", "shuhan", "丞相、北伐主帅", "ruler_shuhan_zhugeliang"), participant("shu_liushan", "shuhan", "蜀汉后主", "emperor_shuhan_002"), participant("caowei_caorui", "caowei", "魏明帝", "emperor_caowei_003")], "map": map_view(228, "researched-060-228", ["shuhan", "caowei"], "诸葛亮北伐时期")},
    "event_shuhan_006": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], "participants": [participant("shu_zhugeliang", "shuhan", "丞相、北伐主帅", "ruler_shuhan_zhugeliang"), participant("shu_liushan", "shuhan", "蜀汉后主", "emperor_shuhan_002"), participant("jin_simayi", "caowei", "曹魏统帅"), participant("caowei_caorui", "caowei", "魏明帝", "emperor_caowei_003")], "map": map_view(234, "researched-062-234", ["shuhan", "caowei"], "五丈原时期")},
    "event_shuhan_007": {"timeline": "three_kingdoms", "primary": "shuhan", "relations": [relation("shuhan", "primary", "蜀汉"), relation("caowei", "opponent", "曹魏")], "participants": [participant("shu_liushan", "shuhan", "蜀汉后主", "emperor_shuhan_002"), participant("shu_jiangwei", "shuhan", "北伐主帅"), participant("caowei_caofang", "caowei", "魏齐王", "emperor_caowei_004"), participant("jin_simashi", "caowei", "实际执政者", "ruler_caowei_simashi")], "map": map_view(247, "researched-064-247", ["shuhan", "caowei"], "姜维北伐时期")},
    "event_caowei_009": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏")], "participants": [participant("jin_simayi", "caowei", "太傅、政变主导者", "ruler_caowei_simayi"), participant("caowei_caoshuang", "caowei", "大将军、被夺权者"), participant("caowei_caofang", "caowei", "魏齐王", "emperor_caowei_004")], "map": map_view(249, "researched-065-249", ["caowei"], "高平陵之变")},
    "event_caowei_010": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏")], "participants": [participant("jin_simazhao", "caowei", "曹魏实际执政者", "ruler_caowei_simazhao"), participant("caowei_caomao", "caowei", "魏高贵乡公", "emperor_caowei_005")], "map": map_view(258, "researched-066-258", ["caowei"], "司马昭专权时期")},
    "event_caowei_011": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏")], "participants": [participant("caowei_caomao", "caowei", "魏高贵乡公、讨伐者", "emperor_caowei_005"), participant("jin_simazhao", "caowei", "曹魏实际执政者", "ruler_caowei_simazhao"), participant("caowei_chengji", "caowei", "弑君者")], "map": map_view(260, "researched-067-260", ["caowei"], "曹魏末期")},
    "event_caowei_012": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏"), relation("shuhan", "target", "蜀汉")], "participants": [participant("jin_simazhao", "caowei", "伐蜀决策者", "ruler_caowei_simazhao"), participant("caowei_caohuan", "caowei", "魏元帝", "emperor_caowei_006"), participant("shu_liushan", "shuhan", "蜀汉后主、降者", "emperor_shuhan_002"), participant("caowei_dengai", "caowei", "伐蜀将领"), participant("caowei_zhonghui", "caowei", "伐蜀将领")], "map": map_view(263, "researched-068-263", ["caowei"], "魏灭蜀")},
    "event_caowei_013": {"timeline": "three_kingdoms", "primary": "xijin", "relations": [relation("xijin", "primary", "晋国"), relation("caowei", "context", "曹魏")], "participants": [participant("jin_simazhao", "xijin", "晋王", "ruler_xijin_simazhao"), participant("caowei_caohuan", "caowei", "魏元帝", "emperor_caowei_006")], "map": map_view(264, "researched-069-264", ["caowei"], "晋王受封时期")},
    "event_caowei_014": {"timeline": "three_kingdoms", "primary": "caowei", "relations": [relation("caowei", "primary", "曹魏"), relation("shuhan", "context", "亡蜀旧地")], "participants": [participant("jin_simazhao", "caowei", "曹魏实际执政者", "ruler_caowei_simazhao"), participant("caowei_caohuan", "caowei", "魏元帝", "emperor_caowei_006"), participant("caowei_zhonghui", "caowei", "叛乱主导者"), participant("shu_jiangwei", "shuhan", "参与者")], "map": map_view(264, "researched-069-264", ["caowei"], "灭蜀后局势")},
    "event_xijin_001": {"timeline": "western_jin", "primary": "xijin", "relations": [relation("xijin", "primary", "西晋"), relation("caowei", "context", "曹魏（前朝）")], "participants": [participant("jin_simayan", "xijin", "晋武帝、受禅者", "emperor_xijin_001"), participant("caowei_caohuan", "caowei", "魏元帝、禅位者", "emperor_caowei_006")], "map": map_view(265, "researched-070-265", ["xijin"], "西晋建立")},
    "event_xijin_007": {"timeline": "western_jin", "primary": "xijin", "relations": [relation("xijin", "primary", "西晋")], "participants": [participant("jin_simayan", "xijin", "晋武帝", "emperor_xijin_001")], "map": map_view(265, "researched-070-265", ["xijin"], "西晋初年边防格局")},
    "event_xijin_002": {"timeline": "western_jin", "primary": "xijin", "relations": [relation("xijin", "primary", "西晋"), relation("dongwu", "target", "东吴")], "participants": [participant("jin_simayan", "xijin", "晋武帝、统一决策者", "emperor_xijin_001"), participant("wu_sunhao", "dongwu", "东吴末帝、降者", "emperor_dongwu_004"), participant("jin_wangjun", "xijin", "水军统帅")], "map": map_view(280, "researched-073-280", ["xijin", "dongwu"], "晋灭吴")},
    "event_xijin_003": {"timeline": "western_jin", "primary": "xijin", "relations": [relation("xijin", "primary", "西晋")], "participants": [participant("jin_simayan", "xijin", "晋武帝", "emperor_xijin_001")], "map": map_view(280, "researched-073-280", ["xijin"], "太康年间")},
}

NEW_EVENT = {
    "id": "event_dongwu_003",
    "nameZh": "孙权称帝，东吴正式建国",
    "dynastyId": "sanguo",
    "year": 229,
    "endYear": None,
    "type": "political",
    "importance": 4,
    "location": "武昌",
    "locationCoords": [114.89, 30.4],
    "shortDesc": "孙权在武昌称帝，三国鼎立的帝国格局正式确立。",
    "detail": "222年孙权受曹魏封为吴王，229年在武昌正式称帝，国号吴。此后魏、蜀、吴三方均以皇帝名义并立，三国鼎立的政治格局正式完成。",
    "relatedEventIds": [],
    "tags": ["称帝", "东吴", "三国鼎立"],
}


NEW_CHU_HAN_EVENTS = [
    {
        "id": "event_chuhan_001",
        "nameZh": "彭城之战",
        "dynastyId": "han",
        "year": -205,
        "endYear": None,
        "type": "military",
        "importance": 5,
        "location": "彭城（今江苏徐州）",
        "locationCoords": [117.19, 34.27],
        "shortDesc": "项羽回师彭城，以精锐突袭刘邦联军，汉军惨败，楚汉战局一度逆转。",
        "detail": "前205年，刘邦联军攻入彭城。项羽率精锐回师突袭，在彭城重创汉军；刘邦退至荥阳一线，转而依靠韩信开辟北方战场、彭越牵制楚军，楚汉战争进入长期相持。",
        "relatedEventIds": ["event_xihan_001"],
        "tags": ["楚汉之争", "彭城", "项羽", "刘邦"],
    },
    {
        "id": "event_chuhan_002",
        "nameZh": "垓下之战",
        "dynastyId": "han",
        "year": -202,
        "endYear": None,
        "type": "military",
        "importance": 5,
        "location": "垓下（今安徽灵璧一带）",
        "locationCoords": [117.56, 33.55],
        "shortDesc": "刘邦、韩信、彭越合围项羽于垓下，项羽突围至乌江自刎，楚汉战争结束。",
        "detail": "前202年，汉军在垓下会师合围楚军。项羽兵败突围，至乌江自刎；刘邦随后即皇帝位，西汉建立，秦末以来的长期战乱至此结束。",
        "relatedEventIds": ["event_xihan_001", "event_xihan_003"],
        "tags": ["楚汉之争", "垓下", "项羽", "刘邦", "统一"],
    },
]


HAN_ONLY_EVENT_IDS = ("event_xihan_003", "event_xihan_002")


MAP_BINDINGS = [
    ("researched-011--209", "cliopatria-884", "qin"),
    ("researched-012--207", "cliopatria-896", "restored_chu"),
    ("researched-014--202", "cliopatria-973", "xihan"),
    ("researched-014--202", "cliopatria-957", "xiongnu"),
    ("researched-015--200", "cliopatria-973", "xihan"),
    ("researched-015--200", "cliopatria-957", "xiongnu"),
    ("researched-047-184", "cliopatria-1515", "donghan"),
    ("researched-048-189", "cliopatria-1515", "donghan"),
    ("researched-049-190", "cliopatria-1515", "donghan"),
    ("researched-050-196", "cliopatria-1515", "donghan"),
    ("researched-051-200", "cliopatria-1527", "donghan"),
    ("researched-051-200", "cliopatria-1530", "caowei"),
    ("researched-052-208", "cliopatria-1549", "donghan"),
    ("researched-052-208", "cliopatria-1544", "caowei"),
    ("researched-052-208", "cliopatria-1547", "sun_wu_regime"),
    ("researched-055-220", "cliopatria-1555", "caowei"),
    ("researched-055-220", "cliopatria-1563", "sun_wu_regime"),
    ("researched-056-221", "cliopatria-1555", "caowei"),
    ("researched-056-221", "cliopatria-1563", "sun_wu_regime"),
    ("researched-056-221", "transition-shu-han-221", "shuhan"),
    ("researched-057-222", "cliopatria-1555", "caowei"),
    ("researched-057-222", "cliopatria-1563", "dongwu"),
    ("researched-057-222", "transition-shu-han-222", "shuhan"),
    ("researched-060-228", "cliopatria-1573", "caowei"),
    ("researched-060-228", "cliopatria-1563", "dongwu"),
    ("researched-060-228", "cliopatria-1569", "shuhan"),
    ("researched-320-229", "cliopatria-1563", "dongwu"),
    ("researched-062-234", "cliopatria-1573", "caowei"),
    ("researched-062-234", "cliopatria-1563", "dongwu"),
    ("researched-062-234", "cliopatria-1569", "shuhan"),
    ("researched-064-247", "cliopatria-1588", "caowei"),
    ("researched-064-247", "cliopatria-1591", "dongwu"),
    ("researched-064-247", "cliopatria-1590", "shuhan"),
    ("researched-065-249", "cliopatria-1588", "caowei"),
    ("researched-066-258", "cliopatria-1588", "caowei"),
    ("researched-067-260", "cliopatria-1588", "caowei"),
    ("researched-068-263", "cliopatria-1628", "caowei"),
    ("researched-069-264", "cliopatria-1628", "caowei"),
    ("researched-070-265", "cliopatria-1633", "xijin"),
    ("researched-073-280", "cliopatria-1633", "xijin"),
    ("researched-073-280", "cliopatria-1642", "dongwu"),
]


EVENT_SEQUENCE_IN_YEAR = {
    "event_qin_016": 10,
    "event_qin_017": 20,
    "event_xihan_001": 30,
    "event_chuhan_002": 10,
    "event_xihan_003": 30,
}


def apply_event(event: dict[str, Any], link: dict[str, Any]) -> None:
    event["timelinePeriodId"] = link["timeline"]
    event["sequenceInYear"] = EVENT_SEQUENCE_IN_YEAR.get(event["id"], 0)
    event["primaryPolityId"] = link["primary"]
    event["involvedPolityIds"] = [item["polityId"] for item in link["relations"]]
    event["polityRelations"] = link["relations"]
    event["participants"] = link["participants"]
    event["relatedFigureIds"] = list(dict.fromkeys(item["figureId"] for item in link["participants"]))
    event["mapViews"] = link["map"]
    event.pop("relatedEmperorIds", None)
    event.pop("relatedRulershipIds", None)


def migrate_legacy_ruler_references(
    events: list[dict[str, Any]],
    terms: list[dict[str, Any]],
) -> tuple[int, int]:
    """Replace the former emperor/rulership arrays with participant terms.

    Most older events have not yet received their full political relationship
    record. They can still identify the contemporaneous ruler through the
    same participant.rulerTermId used by the fully linked sample events. When
    a ruler lacks a catalogued figure, the term remains a valid standalone
    participant and renders as a ruler card rather than disappearing.
    """
    terms_by_id = {term["id"]: term for term in terms}
    converted = 0
    skipped_out_of_period = 0
    for event in events:
        event_end_year = event.get("endYear") or event["year"]
        participants = event.get("participants")
        if not isinstance(participants, list):
            participants = []
        # A previous migration run may have exposed a bad legacy reference.
        # Do not present a ruler as "当时统治者" when the source dates prove
        # that their term does not overlap this event.
        cleaned_participants = []
        for item in participants:
            term = terms_by_id.get(item.get("rulerTermId")) if isinstance(item, dict) else None
            is_invalid_legacy_term = (
                isinstance(item, dict)
                and item.get("role") == "当时统治者"
                and term is not None
                and not (event["year"] <= term["endYear"] and event_end_year >= term["startYear"])
            )
            if is_invalid_legacy_term:
                skipped_out_of_period += 1
            else:
                cleaned_participants.append(item)
        participants = cleaned_participants
        legacy_ids = list(dict.fromkeys(
            event.get("relatedEmperorIds", []) + event.get("relatedRulershipIds", [])
        ))
        if not legacy_ids:
            event["participants"] = participants
            event.pop("relatedEmperorIds", None)
            event.pop("relatedRulershipIds", None)
            continue
        existing_term_ids = {
            item.get("rulerTermId")
            for item in participants
            if isinstance(item, dict) and item.get("rulerTermId")
        }
        for term_id in legacy_ids:
            term = terms_by_id.get(term_id)
            if not term:
                raise KeyError(f"Event {event['id']} refers to unknown ruler term {term_id}")
            if not (event["year"] <= term["endYear"] and event_end_year >= term["startYear"]):
                skipped_out_of_period += 1
                continue
            if term_id in existing_term_ids:
                continue
            value = {
                "polityId": term["polityId"],
                "role": "当时统治者",
                "rulerTermId": term_id,
            }
            if term.get("figureId"):
                value["figureId"] = term["figureId"]
            participants.append(value)
            existing_term_ids.add(term_id)
            converted += 1
        event["participants"] = participants
        event.pop("relatedEmperorIds", None)
        event.pop("relatedRulershipIds", None)
    return converted, skipped_out_of_period


def main() -> None:
    polities = load_array("polities_full.json")
    figures = load_array("figures_full.json")
    terms = load_array("rulerships_full.json")
    events = load_array("events_full.json")
    bindings = load_object("territory_polity_bindings.json")

    upsert(polities, NEW_POLITIES)
    upsert(figures, NEW_FIGURES)
    upsert(terms, NEW_TERMS)
    terms_by_id = {term["id"]: term for term in terms}
    for term_id, patch in TERM_PATCHES.items():
        if term_id not in terms_by_id:
            raise KeyError(f"Missing migrated ruler term {term_id}")
        terms_by_id[term_id].update(patch)

    upsert(events, NEW_CHU_HAN_EVENTS)
    events_by_id = {event["id"]: event for event in events}
    for event_id, link in EVENT_LINKS.items():
        if event_id not in events_by_id:
            raise KeyError(f"Missing event {event_id}")
        apply_event(events_by_id[event_id], link)

    upsert(events, [NEW_EVENT])
    apply_event(next(event for event in events if event["id"] == NEW_EVENT["id"]), {
        "timeline": "three_kingdoms",
        "primary": "dongwu",
        "relations": [relation("dongwu", "primary", "东吴")],
        "participants": [participant("wu_sunquan", "dongwu", "吴大帝、称帝者", "emperor_dongwu_001")],
        "map": map_view(229, "researched-320-229", ["dongwu"], "229年东吴建国"),
    })

    apply_event(next(event for event in events if event["id"] == "event_chuhan_001"), {
        "timeline": "chu_han_transition",
        "primary": "western_chu",
        "relations": [relation("western_chu", "primary", "楚军"), relation("han_kingdom", "opponent", "汉军")],
        "participants": [
            participant("qin_xiangyu", "western_chu", "西楚霸王、楚军主帅", "rulership_western_chu_xiangyu"),
            participant("han_liubang", "han_kingdom", "汉王、汉军统帅", "rulership_han_kingdom_liubang"),
        ],
        "map": map_view(-205, "researched-013--206", ["han_kingdom", "western_chu"], "前206年版图（最近可用）"),
    })
    apply_event(next(event for event in events if event["id"] == "event_chuhan_002"), {
        "timeline": "chu_han_transition",
        "primary": "han_kingdom",
        "relations": [relation("han_kingdom", "primary", "汉军"), relation("western_chu", "opponent", "楚军")],
        "participants": [
            participant("han_liubang", "han_kingdom", "汉王、联军统帅", "rulership_han_kingdom_liubang"),
            participant("qin_xiangyu", "western_chu", "西楚霸王、楚军统帅", "rulership_western_chu_xiangyu"),
            participant("han_hanxin", "han_kingdom", "汉军主帅"),
            participant("han_pengyue", "han_kingdom", "汉军盟友"),
        ],
        "map": {
            "default": {
                "id": "gaixia-before",
                "label": "战前格局（前206年版图）",
                "year": -202,
                "frameId": "researched-013--206",
                "focusPolityIds": ["han_kingdom", "western_chu"],
            },
            "comparison": {
                "id": "gaixia-after",
                "label": "战后汉朝建立",
                "year": -202,
                "frameId": "researched-014--202",
                "focusPolityIds": ["xihan"],
            },
        },
    })
    for event_id in HAN_ONLY_EVENT_IDS:
        events_by_id[event_id]["timelinePeriodId"] = "han"

    # This field belonged to an abandoned presentation-only grouping.  The
    # product has a single chronological main axis, so old generated assets
    # must not retain it and accidentally filter that axis.
    for event in events:
        event.pop("topicPeriodIds", None)

    # Historical correction: 222 marks Sun Quan's Wu kingship; the imperial
    # proclamation is represented by the newly added 229 event above.
    dongwu_222 = events_by_id["event_dongwu_001"]
    dongwu_222["nameZh"] = "孙权受封吴王，孙吴政权建立"
    dongwu_222["shortDesc"] = "孙权受魏封吴王，孙吴政权由此正式建立。"
    dongwu_222["detail"] = "222年曹丕封孙权为吴王，孙吴政权正式建立；孙权于229年在武昌称帝，东吴成为三国之一的帝国。"

    legacy_ruler_participants, skipped_legacy_ruler_references = migrate_legacy_ruler_references(events, terms)

    # The source feature is named "西楚" in the pre-206 snapshot, but its
    # historical meaning at that date is the restored Chu coalition, not the
    # Western Chu polity established one year later.
    bindings["bindings"] = [
        item
        for item in bindings.get("bindings", [])
        if not (
            item.get("frameId") == "researched-012--207"
            and item.get("featureId") == "cliopatria-896"
            and item.get("polityId") == "western_chu"
        )
    ]
    existing_binding_keys = {(item["frameId"], item["featureId"], item["polityId"]) for item in bindings["bindings"]}
    for frame_id, feature_id, polity_id in MAP_BINDINGS:
        key = (frame_id, feature_id, polity_id)
        if key not in existing_binding_keys:
            bindings["bindings"].append({"frameId": frame_id, "featureId": feature_id, "polityId": polity_id})
            existing_binding_keys.add(key)

    # The canonical ruler-term table supersedes the former per-figure emperor
    # backlinks. A figure's authority at a specific event now comes from its
    # participant.rulerTermId, while the full set of terms is queryable by
    # figureId when needed.
    for figure in figures:
        figure.pop("relatedEmperorIds", None)

    polities.sort(key=lambda item: (item["startYear"], item["nameZh"]))
    figures.sort(key=lambda item: (item.get("dynastyId", ""), item["nameZh"]))
    terms.sort(key=lambda item: (item["startYear"], item["endYear"], item["id"]))
    events.sort(key=lambda item: (item["year"], item.get("sequenceInYear", 0), item["nameZh"]))

    write_array("polities_full.json", polities)
    write_array("figures_full.json", figures)
    write_array("rulerships_full.json", terms)
    write_array("events_full.json", events)
    write_object("territory_polity_bindings.json", bindings)
    print(
        f"Enriched {len(EVENT_LINKS) + 1 + len(NEW_CHU_HAN_EVENTS)} events, added {len(NEW_FIGURES)} figures, "
        f"{len(NEW_TERMS)} ruler terms, and {len(NEW_POLITIES)} polities; "
        f"converted {legacy_ruler_participants} legacy ruler references and skipped "
        f"{skipped_legacy_ruler_references} out-of-period legacy references."
    )


if __name__ == "__main__":
    main()
