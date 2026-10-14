#!/usr/bin/env python3
"""Complete Qing-era events, political relations, ruler links, and map contracts.

The Qing registry begins only when the state adopted the name Qing in 1636.
Nurhaci's Jianzhou phase and the Later Jin are separate polities, while the
main timeline can still keep 1583--1643 under Ming as the presentation axis.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
QING_PERIOD = "qing"
MING_PERIOD = "ming"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_geojson(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for row in rows:
        if row.get("id") == value["id"]:
            row.update(value)
            return
    rows.append(value)


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


SUPPLEMENTAL_POLITIES = [
    {"id": "jianzhou_jurchen", "nameZh": "建州女真", "nameEn": "Jianzhou Jurchen", "startYear": 1583, "endYear": 1616, "capital": "赫图阿拉", "capitalCoords": [124.34, 41.97], "dynastyId": "ming", "color": "#846447", "note": "努尔哈赤起兵并统一女真诸部的早期军政阶段；1616年建后金后结束。"},
    {"id": "later_jin", "nameZh": "后金", "nameEn": "Later Jin", "startYear": 1616, "endYear": 1636, "capital": "赫图阿拉、沈阳", "capitalCoords": [123.43, 41.80], "dynastyId": "ming", "color": "#6A5B46", "note": "1616年建国，1636年改国号大清；不与清朝国号阶段混写。"},
    {"id": "dashun", "nameZh": "大顺", "nameEn": "Great Shun", "startYear": 1636, "endYear": 1645, "capital": "西安、北京", "capitalCoords": [108.95, 34.27], "dynastyId": "ming", "color": "#8E4F3F", "note": "李自成建立的大顺政权，1644年入北京后迅速败于清军与明旧部。"},
    {"id": "san_fan", "nameZh": "三藩势力", "nameEn": "Three Feudatories", "startYear": 1673, "endYear": 1681, "capital": "昆明等", "capitalCoords": [102.83, 24.88], "dynastyId": "qing", "color": "#815A4A", "note": "吴三桂等藩镇叛清的联合势力；地图只表示其阶段性控制区。"},
    {"id": "dzungar", "nameZh": "准噶尔汗国", "nameEn": "Dzungar Khanate", "startYear": 1635, "endYear": 1759, "capital": "伊犁", "capitalCoords": [81.32, 43.92], "dynastyId": "qing", "color": "#6A7890", "note": "天山以北的准噶尔汗国，1755--1759年为清所平定。"},
    {"id": "tungning", "nameZh": "东宁政权", "nameEn": "Kingdom of Tungning", "startYear": 1661, "endYear": 1683, "capital": "承天府（台南）", "capitalCoords": [120.16, 23.00], "dynastyId": "qing", "color": "#657B6F", "note": "郑氏在台湾建立的东宁政权，1683年郑克塽降清。"},
    {"id": "white_lotus_rebels", "nameZh": "白莲教起义军", "nameEn": "White Lotus rebel forces", "startYear": 1796, "endYear": 1804, "capital": "川楚陕活动区", "capitalCoords": [109.50, 32.50], "dynastyId": "qing", "color": "#975B43", "note": "川楚陕地区多支白莲教起义力量，非单一稳定国家。"},
    {"id": "taiping", "nameZh": "太平天国", "nameEn": "Taiping Heavenly Kingdom", "startYear": 1851, "endYear": 1864, "capital": "天京", "capitalCoords": [118.78, 32.06], "dynastyId": "qing", "color": "#9A4D42", "note": "1851年金田起义，1853年定都天京，1864年覆亡。"},
    {"id": "yaqub_beg_regime", "nameZh": "阿古柏政权", "nameEn": "Yakub Beg regime", "startYear": 1865, "endYear": 1878, "capital": "喀什", "capitalCoords": [75.99, 39.47], "dynastyId": "qing", "color": "#806C4B", "note": "阿古柏在南疆建立的区域政权；1876--1878年清军西征收复新疆时终结。"},
    {"id": "british_empire", "nameZh": "大英帝国", "nameEn": "British Empire", "startYear": 1707, "endYear": 1997, "capital": "伦敦", "capitalCoords": [-0.13, 51.51], "dynastyId": "qing", "color": "#4A6D8C", "note": "鸦片战争、第二次鸦片战争及晚清外交中的英国国家主体。"},
    {"id": "tsardom_of_russia", "nameZh": "俄罗斯沙皇国", "nameEn": "Tsardom of Russia", "startYear": 1547, "endYear": 1721, "capital": "莫斯科", "capitalCoords": [37.62, 55.75], "dynastyId": "qing", "color": "#6C7890", "note": "雅克萨战争与《尼布楚条约》时期的俄罗斯国家形态；1721年后由俄罗斯帝国接续。"},
    {"id": "russian_empire", "nameZh": "俄罗斯帝国", "nameEn": "Russian Empire", "startYear": 1721, "endYear": 1917, "capital": "圣彼得堡", "capitalCoords": [30.34, 59.93], "dynastyId": "qing", "color": "#6A7890", "note": "尼布楚条约、晚清租借危机及八国联军时期的俄国国家主体。"},
    {"id": "french_second_empire", "nameZh": "法兰西第二帝国", "nameEn": "Second French Empire", "startYear": 1852, "endYear": 1870, "capital": "巴黎", "capitalCoords": [2.35, 48.86], "dynastyId": "qing", "color": "#6D779A", "note": "第二次鸦片战争中与英国联合出兵的法国政权。"},
    {"id": "french_third_republic", "nameZh": "法兰西第三共和国", "nameEn": "French Third Republic", "startYear": 1870, "endYear": 1940, "capital": "巴黎", "capitalCoords": [2.35, 48.86], "dynastyId": "qing", "color": "#5D7192", "note": "中法战争、1890年代租借危机及八国联军时期的法国国家主体。"},
    {"id": "japanese_empire", "nameZh": "日本帝国", "nameEn": "Empire of Japan", "startYear": 1868, "endYear": 1947, "capital": "东京", "capitalCoords": [139.69, 35.69], "dynastyId": "qing", "color": "#80644F", "note": "甲午战争与八国联军时期的日本国家主体。"},
    {"id": "german_empire", "nameZh": "德意志帝国", "nameEn": "German Empire", "startYear": 1871, "endYear": 1918, "capital": "柏林", "capitalCoords": [13.40, 52.52], "dynastyId": "qing", "color": "#596B78", "note": "1897年强占胶州湾、租借危机和八国联军时期的德国国家主体。"},
    {"id": "boxer_movement", "nameZh": "义和团运动势力", "nameEn": "Boxer movement", "startYear": 1899, "endYear": 1901, "capital": "直隶活动区", "capitalCoords": [115.47, 38.87], "dynastyId": "qing", "color": "#9A5B43", "note": "分散的民间运动，不能表述为统一稳定国家。"},
    {"id": "eight_nation_alliance", "nameZh": "八国联军", "nameEn": "Eight-Nation Alliance", "startYear": 1900, "endYear": 1901, "capital": "天津—北京行动区", "capitalCoords": [117.20, 39.12], "dynastyId": "qing", "color": "#657B8B", "note": "1900--1901年由多国组成的军事联盟；以联盟行动区而非虚构主权疆域表示。"},
    {"id": "revolutionary_forces", "nameZh": "辛亥革命军", "nameEn": "Xinhai revolutionary forces", "startYear": 1911, "endYear": 1912, "capital": "武昌、南京", "capitalCoords": [114.30, 30.58], "dynastyId": "qing", "color": "#9A4A40", "note": "辛亥革命各省起义和临时政府筹建阶段的革命政治力量。"},
    {"id": "republic_of_china", "nameZh": "中华民国", "nameEn": "Republic of China", "startYear": 1912, "endYear": 1949, "capital": "南京", "capitalCoords": [118.78, 32.06], "dynastyId": "qing", "color": "#567A69", "note": "1912年建立的中华民国临时政府；清帝退位后接续国家法统。"},
]

SUPPLEMENTAL_RULERS = [
    ("ruler_jianzhou_nurhaci", "figure_emperor_qing_001", "jianzhou_jurchen", "努尔哈赤", "建州女真军政领袖", 1583, 1616, "努尔哈赤起兵并统一女真诸部，1616年建立后金。"),
    ("ruler_qing_huangtaiji", "figure_emperor_qing_002", "qing", "皇太极", "清太宗", 1636, 1643, "1636年改国号大清；该任期与其后金汗位阶段分开。"),
    ("ruler_dashun_lizicheng", "ming_lizicheng", "dashun", "李自成", "大顺皇帝", 1636, 1645, "大顺政权领袖，1644年入北京后与清军、明旧部争夺天下。"),
    ("ruler_qing_dorgon", "figure_qing_dorgon", "qing", "多尔衮", "摄政王", 1643, 1650, "顺治初年摄政，主导清军入关与定鼎北京。"),
    ("ruler_sanfan_wusangui", "ming_wusangui", "san_fan", "吴三桂", "三藩叛军领袖", 1673, 1678, "三藩之乱主要发起者；1678年称帝后不久去世。"),
    ("ruler_dzungar_galdan", "qing_gaerdan", "dzungar", "噶尔丹", "准噶尔汗", 1671, 1697, "康熙亲征时期的准噶尔领袖。"),
    ("ruler_tungning_zhengkeshuang", "figure_tungning_zhengkeshuang", "tungning", "郑克塽", "东宁末主", 1681, 1683, "1683年郑氏东宁政权向清降附。"),
    ("ruler_dzungar_dawachi", "figure_dzungar_dawachi", "dzungar", "达瓦齐", "准噶尔汗", 1752, 1755, "1755年清军西进时的准噶尔政权领袖。"),
    ("ruler_taiping_hongxiuquan", "qing_hongxiuquan", "taiping", "洪秀全", "天王", 1851, 1864, "太平天国领袖；1851年金田起事，1864年天京陷落前去世。"),
    ("ruler_yaqub_beg", "figure_yaqub_beg", "yaqub_beg_regime", "阿古柏", "南疆政权领袖", 1865, 1877, "南疆阿古柏政权领袖；左宗棠西征期间其政权瓦解。"),
    ("ruler_british_victoria", "figure_british_victoria", "british_empire", "维多利亚", "英国女王", 1837, 1901, "鸦片战争、第二次鸦片战争和晚清外交时期的英国君主。"),
    ("ruler_russian_peter", "figure_russian_peter", "tsardom_of_russia", "彼得一世", "俄罗斯沙皇", 1682, 1721, "雅克萨战争与《尼布楚条约》时期的俄罗斯统治者。"),
    ("ruler_russian_nicholas", "figure_russian_nicholas", "russian_empire", "尼古拉二世", "俄罗斯皇帝", 1894, 1917, "1897年租借危机及1900年对华干涉时期的俄罗斯皇帝。"),
    ("ruler_french_second_napoleon", "figure_french_napoleon3", "french_second_empire", "拿破仑三世", "法国皇帝", 1852, 1870, "第二次鸦片战争时期的法国皇帝。"),
    ("ruler_french_third_grevy", "figure_french_grevy", "french_third_republic", "儒勒·格雷维", "法国总统", 1879, 1887, "中法战争时期的法国总统。"),
    ("ruler_french_third_faure", "figure_french_faure", "french_third_republic", "费利·福尔", "法国总统", 1895, 1899, "1897年租借危机时期的法国总统。"),
    ("ruler_japan_meiji", "figure_japan_meiji", "japanese_empire", "明治天皇", "日本天皇", 1868, 1912, "甲午战争与八国联军时期的日本君主。"),
    ("ruler_german_wilhelm2", "figure_german_wilhelm2", "german_empire", "威廉二世", "德国皇帝", 1888, 1918, "胶州湾事件、租借危机及八国联军时期的德国皇帝。"),
    ("ruler_eight_nation_command", "figure_eight_nation_command", "eight_nation_alliance", "八国联军联合指挥体系", "多国军事联盟指挥体系", 1900, 1901, "联盟没有单一主权君主；本记录只用于标识联合军事行动主体。"),
    ("ruler_revolutionary_sun", "qing_sunzhongshan", "revolutionary_forces", "孙中山", "革命政治领袖", 1911, 1912, "辛亥革命时期的革命政治领袖，1912年就任临时大总统。"),
    ("ruler_roc_sun", "qing_sunzhongshan", "republic_of_china", "孙中山", "中华民国临时大总统", 1912, 1912, "1912年南京临时政府的临时大总统。"),
]

PRIMARY_OVERRIDES = {"event_qing_038": "revolutionary_forces", "event_qing_039": "republic_of_china"}
EVENT_RELATIONS: dict[str, list[tuple[str, str, str]]] = {
    "event_qing_001": [("ming", "context", "明朝辽东边防与女真诸部互动背景")],
    "event_qing_002": [("ming", "context", "后金建国时的明朝")],
    "event_qing_003": [("ming", "opponent", "萨尔浒之战的明军")],
    "event_qing_004": [("ming", "context", "改国号时仍在的明朝")],
    "event_qing_005": [("ming", "opponent", "松锦之战所对的明军")],
    "event_qing_007": [("dashun", "opponent", "山海关之战所击败的大顺军")],
    "event_qing_010": [("nanming", "opponent", "南明抗清政权")],
    "event_qing_011": [("san_fan", "opponent", "吴三桂等三藩叛军")],
    "event_qing_012": [("tungning", "target", "郑氏东宁政权")],
    "event_qing_013": [("tsardom_of_russia", "opponent", "雅克萨战争与尼布楚议约的俄罗斯沙皇国")],
    "event_qing_014": [("dzungar", "opponent", "康熙亲征所对的准噶尔")],
    "event_qing_020": [("dzungar", "target", "为清所平定的准噶尔汗国")],
    "event_qing_022": [("british_empire", "context", "马戛尔尼使团所属的英国")],
    "event_qing_023": [("white_lotus_rebels", "opponent", "川楚陕白莲教起义军")],
    "event_qing_024": [("british_empire", "opponent", "发动鸦片战争的英国")],
    "event_qing_025": [("british_empire", "opponent", "《南京条约》的英国缔约方")],
    "event_qing_026": [("taiping", "opponent", "太平天国")],
    "event_qing_027": [("british_empire", "opponent", "第二次鸦片战争的英国"), ("french_second_empire", "opponent", "第二次鸦片战争的法国")],
    "event_qing_029": [("british_empire", "opponent", "天津、北京条约的英国缔约方"), ("french_second_empire", "opponent", "天津、北京条约的法国缔约方")],
    "event_qing_028": [("british_empire", "opponent", "火烧圆明园的英军"), ("french_second_empire", "opponent", "火烧圆明园的法军")],
    "event_qing_031": [("japanese_empire", "opponent", "甲午战争的日本")],
    "event_qing_032": [("japanese_empire", "opponent", "《马关条约》的日本缔约方")],
    "event_qing_034": [("boxer_movement", "ally", "京津义和团运动力量"), ("eight_nation_alliance", "opponent", "进攻京津的八国联军")],
    "event_qing_035": [("eight_nation_alliance", "opponent", "《辛丑条约》的八国联军缔约方")],
    "event_qing_038": [("qing", "target", "辛亥革命所终结的清朝")],
    "event_qing_039": [("qing", "target", "退位终结的清朝")],
    "event_qing_040": [("yaqub_beg_regime", "opponent", "左宗棠西征所对的阿古柏政权")],
    "event_qing_041": [("french_third_republic", "opponent", "中法战争的法国")],
    "event_qing_042": [("german_empire", "opponent", "强占胶州湾并租借的德国"), ("russian_empire", "opponent", "租借旅大、扩张东北权益的俄罗斯"), ("british_empire", "opponent", "租借威海卫等权益的英国"), ("french_third_republic", "opponent", "租借广州湾等权益的法国")],
}

PRESENCE_PERIODS = [
    ("ming-qing-transition-1583-1644", "ming", [MING_PERIOD], 1583, 1644, "event_qing_001", "明", "1583年至1644年间，明仍是主朝代轴上的持续政权；女真、后金、清的兴起不能使其从同期全局地图消失。", False),
    ("jianzhou-jurchen-1583-1616", "jianzhou_jurchen", [MING_PERIOD], 1583, 1616, "event_qing_001", "建州女真", "从1583年努尔哈赤起兵到1616年建后金前，建州女真只以持续军政核心表示。", False),
    ("later-jin-1616-1636", "later_jin", [MING_PERIOD], 1616, 1636, "event_qing_002", "后金", "1616年建后金到1636年改国号大清前，后金是东北持续存在的政权主体。", False),
    ("qing-1636-1912", "qing", [MING_PERIOD, QING_PERIOD], 1636, 1912, "event_qing_004", "清", "1636年改国号大清后，清在相关全局事件地图中持续可见；1912年退位事件由紫禁城交接核心表示。", True),
    ("dzungar-1680-1759", "dzungar", [QING_PERIOD], 1680, 1759, "event_qing_015", "准噶尔汗国", "准噶尔建于17世纪中叶；应用当前首个可核验的相关全局地图为1680年，此后至1759年覆亡不得在无关事件中消失。", False),
    ("nanming-1645-1662", "nanming", [QING_PERIOD], 1645, 1662, "event_qing_008", "南明", "1645年起南明政权持续抗清至1662年永历政权终结。", False),
    ("tungning-1673-1683", "tungning", [QING_PERIOD], 1673, 1683, "event_qing_011", "东宁政权", "东宁政权在1673、1680等同年全局地图中持续存在，至1683年降清。", False),
    ("san-fan-1673-1681", "san_fan", [QING_PERIOD], 1673, 1681, "event_qing_011", "三藩势力", "三藩之乱期间，其阶段性控制势力须持续显示至平乱结束。", False),
    ("taiping-1851-1864", "taiping", [QING_PERIOD], 1851, 1864, "event_qing_026", "太平天国", "太平天国从1851年金田起义到1864年覆亡，是晚清地图的持续并行政权。", False),
    ("white-lotus-1796-1804", "white_lotus_rebels", [QING_PERIOD], 1796, 1804, "event_qing_023", "白莲教起义军", "白莲教起义为多支运动，存在期只以川楚陕活动核心表示。", False),
]

SOURCE_ALIASES = {
    "ming": {"明", "Ming Dynasty"}, "later_jin": {"后金", "Later Jin Dynasty"}, "qing": {"清", "Qing Dynasty"}, "dashun": {"大顺", "Great Shun", "Li Zicheng"},
    "nanming": {"南明", "Southern Ming"}, "san_fan": {"三藩势力", "Three Feudatories"}, "dzungar": {"准噶尔汗国", "Dzungar Khanate"},
    "british_empire": {"大英帝国", "British Empire", "大不列颠王国", "Kingdom of Great Britain"}, "tsardom_of_russia": {"俄罗斯沙皇国", "Tsardom of Russia"}, "russian_empire": {"俄罗斯帝国", "Russian Empire"},
    "french_second_empire": {"法兰西第二帝国", "Second French Empire"}, "french_third_republic": {"法兰西第三共和国", "French Third Republic"},
    "japanese_empire": {"日本帝国", "Empire of Japan"}, "german_empire": {"德意志帝国", "German Empire"},
    "taiping": {"太平天国", "Taiping Heavenly Kingdom"},
}


def main() -> None:
    events: list[dict[str, Any]] = load("events_full.json")
    figures: list[dict[str, Any]] = load("figures_full.json")
    polities: list[dict[str, Any]] = load("polities_full.json")
    rulers: list[dict[str, Any]] = load("rulerships_full.json")
    bindings_doc: dict[str, Any] = load("territory_polity_bindings.json")
    presence_doc: dict[str, Any] = load("territorial_presence_periods.json")
    frame_index: dict[str, Any] = load("historical_territories_researched_index.json")

    for row in SUPPLEMENTAL_POLITIES:
        upsert(polities, row)
    for row in polities:
        if row.get("id") == "qing":
            row["startYear"] = 1636
            row["note"] = "1636年皇太极改国号大清；1616--1636年的后金另列。"

    # Split the old emperor-derived terms at the actual change of state name.
    for ruler in rulers:
        if ruler.get("id") == "emperor_qing_001":
            ruler["polityId"] = "later_jin"
        elif ruler.get("id") == "emperor_qing_002":
            ruler["polityId"], ruler["endYear"] = "later_jin", 1636

    # New important nodes receive their own exact-year source frames, never a
    # neighbouring-year reuse.
    added_events = [
        {"id": "event_qing_040", "nameZh": "左宗棠西征收复新疆", "dynastyId": "qing", "year": 1876, "endYear": 1878, "sequenceInYear": 0, "type": "military", "importance": 5, "location": "新疆北部、南疆", "locationCoords": [87.62, 43.82], "shortDesc": "左宗棠西征收复新疆，阿古柏政权随之瓦解，清廷重建西北边疆秩序。", "detail": "1876年清军收复乌鲁木齐等北疆据点，随后继续向南疆推进；1877年阿古柏死亡，1878年清军收复喀什等地。该事件改变了清末西北边疆格局，1884年设新疆省是其制度性后续。地图以1876年独立来源帧为底，并将阿古柏仍控制的喀什、库车方向限定表示为区域政权核心。", "relatedFigureIds": ["qing_zuozongtang"], "tags": ["新疆", "左宗棠", "阿古柏政权"], "timelinePeriodId": QING_PERIOD},
        {"id": "event_qing_041", "nameZh": "中法战争", "dynastyId": "qing", "year": 1884, "endYear": 1885, "sequenceInYear": 0, "type": "military", "importance": 5, "location": "福建、台湾、越南北部", "locationCoords": [119.30, 26.08], "shortDesc": "清法因越南宗主权与印度支那扩张爆发战争，1885年议和，清承认法国在越南的保护权。", "detail": "1884年中法战争爆发，战场涉及越南北部、福建沿海与台湾海峡；1885年《中法新约》后清廷承认法国对越南的保护权。该事件显示清末东南海防与藩属体系面临的结构性挑战。地图使用1884年独立来源帧，法国以同时期第三共和国世界政权几何呈现。", "relatedFigureIds": [], "tags": ["中法战争", "福建水师", "越南"], "timelinePeriodId": QING_PERIOD},
        {"id": "event_qing_042", "nameZh": "列强租借地与瓜分危机", "dynastyId": "qing", "year": 1897, "endYear": 1899, "sequenceInYear": 0, "type": "diplomacy", "importance": 5, "location": "胶州湾、旅大、威海卫、广州湾", "locationCoords": [120.30, 36.07], "shortDesc": "德国强占胶州湾后，俄、英、法等相继扩大在华租借与势力范围，清廷面临深刻的主权危机。", "detail": "1897年德国借口巨野教案出兵胶州湾，1898年清廷相继被迫租借胶州湾、旅大、威海卫、广州湾等地，列强势力范围竞争加剧。该危机是戊戌变法、民族危机深化与义和团运动的重要背景。地图使用1897年独立来源帧；德国、俄罗斯、英国、法国均绑定为各自的世界政权几何，不把租借地外推为完整中国疆域变更。", "relatedFigureIds": [], "tags": ["租借地", "胶州湾", "瓜分危机"], "timelinePeriodId": QING_PERIOD},
    ]
    for event in added_events:
        upsert(events, event)

    # Preserve actual same-year order for the two pairs already present.
    event_by_id = {event["id"]: event for event in events}
    event_by_id["event_qing_010"]["sequenceInYear"] = 10
    event_by_id["event_qing_009"]["sequenceInYear"] = 10

    authority_polities = {"ming", "later_jin", "qing", "nanming", "dashun", "san_fan", "dzungar", "tungning", "taiping", "yaqub_beg_regime", "british_empire", "tsardom_of_russia", "russian_empire", "french_second_empire", "french_third_republic", "japanese_empire", "german_empire", "eight_nation_alliance", "revolutionary_forces", "republic_of_china"}
    figures_by_id = {row["id"]: row for row in figures}
    for ruler in rulers:
        if ruler.get("polityId") not in authority_polities or ruler.get("figureId"):
            continue
        figure_id = f"figure_{ruler['id']}"
        upsert(figures, {"id": figure_id, "dynastyId": "qing", "nameZh": ruler["nameZh"], "nameEn": ruler["nameZh"], "birthYear": None, "deathYear": None, "domain": "ruler", "tags": unique([ruler["titleZh"], *ruler.get("tags", [])]), "shortBio": ruler.get("shortDesc") or ruler.get("note") or f"{ruler['titleZh']}。", "achievements": ruler.get("achievements", []), "relatedEventIds": []})
        ruler["figureId"] = figure_id
    figures_by_id = {row["id"]: row for row in figures}
    for ruler_id, figure_id, polity_id, name, title, start, end, desc in SUPPLEMENTAL_RULERS:
        if figure_id not in figures_by_id:
            upsert(figures, {"id": figure_id, "dynastyId": "qing", "nameZh": name, "nameEn": name, "birthYear": None, "deathYear": None, "domain": "ruler", "tags": [title], "shortBio": desc, "achievements": [], "relatedEventIds": []})
        upsert(rulers, {"id": ruler_id, "figureId": figure_id, "polityId": polity_id, "authorityType": "leader", "nameZh": name, "titleZh": title, "startYear": start, "endYear": end, "eraNames": [], "tags": [title], "shortDesc": desc, "achievements": [], "note": ""})
    polities_by_id = {row["id"]: row for row in polities}

    def ruler_at(polity_id: str, year: int) -> dict[str, Any] | None:
        candidates = [r for r in rulers if r.get("polityId") == polity_id and r.get("startYear", 10**9) <= year <= r.get("endYear", -10**9)]
        return max(candidates, key=lambda r: (r["startYear"], r["endYear"], r["id"])) if candidates else None

    def period_for(event: dict[str, Any]) -> str:
        return MING_PERIOD if event["year"] < 1644 else QING_PERIOD

    def active(event: dict[str, Any]) -> list[str]:
        point = (event["year"], event.get("sequenceInYear", 0))
        result: list[str] = []
        for _, polity_id, periods, start, end, _, _, _, inclusive in PRESENCE_PERIODS:
            if event.get("timelinePeriodId") not in periods:
                continue
            before_end = point <= (end, 0) if inclusive else point < (end, 0)
            if (start, 0) <= point and before_end:
                result.append(polity_id)
        return result

    frames = frame_index["frames"]
    frames_by_id = {frame["id"]: frame for frame in frames}
    frames_by_year = {year: frame["id"] for frame in frames for year in frame.get("eventYears", [])}
    binding_rows: list[dict[str, str]] = bindings_doc.setdefault("bindings", [])
    valid_ids: dict[str, set[str]] = {}
    def ids_for(frame_id: str) -> set[str]:
        if frame_id not in valid_ids:
            path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
            collection = json.loads(path.read_text(encoding="utf-8"))
            valid_ids[frame_id] = {feature.get("properties", {}).get("id") for feature in collection.get("features", []) if isinstance(feature, dict)}
        return valid_ids[frame_id]
    binding_rows[:] = [row for row in binding_rows if not (isinstance(row, dict) and row.get("frameId") in frames_by_id and isinstance(row.get("featureId"), str) and row["featureId"] not in ids_for(row["frameId"]))]
    bound = {(row.get("frameId"), row.get("polityId")) for row in binding_rows if isinstance(row, dict)}
    geo_cache: dict[str, dict[str, Any]] = {}
    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in geo_cache:
            path = FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name
            geo_cache[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return geo_cache[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        canonical = polities_by_id[polity_id]["nameZh"]
        aliases = SOURCE_ALIASES.get(polity_id, {canonical}) | {canonical}
        features = geo(frame_id).get("features", [])
        exact = [feature for feature in features if feature.get("properties", {}).get("nameZh") == canonical]
        matches = [feature for feature in features if feature.get("properties", {}).get("nameZh") in aliases or feature.get("properties", {}).get("sourceName") in aliases]
        candidates = exact or matches
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one source geometry, got {[f.get('properties', {}).get('id') for f in candidates]}")
        props = candidates[0]["properties"]
        props["polityDisplayNameZh"] = canonical
        binding_rows.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    qing_events = [event for event in events if event.get("dynastyId") == "qing"]
    for event in qing_events:
        event["timelinePeriodId"] = period_for(event)
        primary = PRIMARY_OVERRIDES.get(event["id"])
        if primary is None:
            primary = "jianzhou_jurchen" if event["id"] == "event_qing_001" else "later_jin" if event["id"] in {"event_qing_002", "event_qing_003"} else "qing"
        relation_rows = [relation(primary, "primary", polities_by_id[primary]["nameZh"])]
        for polity_id, kind, role in EVENT_RELATIONS.get(event["id"], []):
            if polity_id != primary:
                relation_rows.append(relation(polity_id, kind, role))
        event["primaryPolityId"] = primary
        event["polityRelations"] = relation_rows
        event["involvedPolityIds"] = [row["polityId"] for row in relation_rows]
        non_authority_people = [p for p in event.get("participants", []) if isinstance(p, dict) and not p.get("rulerTermId")]
        authorities: list[dict[str, str]] = []
        for row in relation_rows:
            if row["relationType"] == "context":
                continue
            ruler = ruler_at(row["polityId"], event["year"])
            if ruler is None:
                if row["polityId"] == primary:
                    raise ValueError(f"{event['id']}: no primary ruler for {row['polityId']} in {event['year']}")
                continue  # Mass movements may have no single legitimate ruler.
            authorities.append({"figureId": ruler["figureId"], "polityId": row["polityId"], "role": row["role"], "rulerTermId": ruler["id"]})
        event["participants"] = authorities + non_authority_people
        event["relatedFigureIds"] = unique(event.get("relatedFigureIds", []) + [row["figureId"] for row in authorities])
        frame_id = frames_by_year.get(event["year"])
        if not frame_id:
            raise ValueError(f"{event['id']}: no exact-year map frame")
        represented = unique(active(event) + [row["polityId"] for row in relation_rows])
        for polity_id in represented:
            bind(frame_id, polity_id)
        focus = unique([row["polityId"] for row in relation_rows if row["relationType"] != "context"])
        event["mapViews"] = {"default": {"id": f"{event['id']}-map", "label": f"{event['nameZh']}（{event['year']}）", "year": event["year"], "frameId": frame_id, "focusPolityIds": focus, "representedPolityIds": represented}}

    managed_ids = {row[0] for row in PRESENCE_PERIODS}
    presence_doc["periods"] = [row for row in presence_doc.get("periods", []) if row.get("id") not in managed_ids]
    for period_id, polity_id, periods, start, end, event_id, label, basis, inclusive in PRESENCE_PERIODS:
        presence_doc["periods"].append({"id": period_id, "polityId": polity_id, "timelinePeriodIds": periods, "startYear": start, "startSequenceInYear": 0, "endYear": end, "endSequenceInYear": 0, "endInclusive": inclusive, "presenceMode": "continuous-regional-control", "representationLabelZh": label, "transitionEventId": event_id, "historicalBasis": basis})

    for frame_id, collection in geo_cache.items():
        save_geojson(FRAME_DIR / Path(frames_by_id[frame_id]["path"]).name, collection)
    save("events_full.json", events); save("figures_full.json", figures); save("polities_full.json", polities)
    save("rulerships_full.json", rulers); save("territory_polity_bindings.json", bindings_doc); save("territorial_presence_periods.json", presence_doc)
    print(f"Completed {len(qing_events)} Qing events with {len(binding_rows)} total bindings.")


if __name__ == "__main__":
    main()
