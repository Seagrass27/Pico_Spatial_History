#!/usr/bin/env python3
"""Complete the Mongol--Yuan event, authority and whole-map contracts.

The application keeps the Song main timeline until the Southern Song's final
defeat, while distinguishing the actual political names and lifecycles on the
maps: Mongol Empire (1206--1270), Yuan (from 1271), and Northern Yuan after
the 1368 withdrawal.  World polities directly involved in the Khwarezm and
Japan campaigns are bound to their source geometries rather than represented
as Chinese map actors.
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


def rel(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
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
    by_polity = {row["id"]: row for row in polities}
    by_ruler = {row["id"]: row for row in rulers}
    frames = {row["id"]: row for row in index["frames"]}

    for polity in [
        {
            "id": "khwarezmid_empire", "nameZh": "花剌子模帝国", "nameEn": "Khwarezmid Empire",
            "startYear": 1077, "endYear": 1231, "capital": "玉龙杰赤", "capitalCoords": [59.61, 41.55],
            "dynastyId": "yuan", "color": "#7B6A4D",
            "note": "中亚伊斯兰政权；1219年蒙古西征时为穆罕默德二世统治，1231年亡于蒙古征服。",
        },
        {
            "id": "kamakura_shogunate", "nameZh": "镰仓幕府", "nameEn": "Kamakura Shogunate",
            "startYear": 1185, "endYear": 1333, "capital": "镰仓", "capitalCoords": [139.55, 35.32],
            "dynastyId": "yuan", "color": "#856553",
            "note": "日本武家政权；两次抵御元军来袭，1281年弘安之役后元军撤退。",
        },
        {
            "id": "northern_yuan", "nameZh": "北元", "nameEn": "Northern Yuan",
            "startYear": 1368, "endYear": 1635, "capital": "上都、应昌等北方行在", "capitalCoords": [116.18, 42.24],
            "dynastyId": "yuan", "color": "#627582",
            "note": "1368年元顺帝北撤后在蒙古高原延续的蒙古政权；其在中原的元朝统治至此结束。",
        },
    ]:
        upsert(polities, polity)
    by_polity = {row["id"]: row for row in polities}

    for figure in [
        {
            "id": "figure_mongol_mongke", "dynastyId": "yuan", "nameZh": "蒙哥", "nameEn": "Mongke Khan",
            "birthYear": 1209, "deathYear": 1259, "domain": "ruler", "tags": ["蒙古大汗", "攻宋", "钓鱼城"],
            "shortBio": "1251年即蒙古大汗，发动对南宋的全面攻势，1259年在钓鱼城战役期间去世。",
            "achievements": ["整顿蒙古帝国财政与行政", "发动1258—1259年攻宋战役"], "relatedEventIds": [],
        },
        {
            "id": "figure_khwarezmid_muhammad_ii", "dynastyId": "yuan", "nameZh": "阿拉丁·穆罕默德二世", "nameEn": "Muhammad II of Khwarazm",
            "birthYear": None, "deathYear": 1220, "domain": "ruler", "tags": ["花剌子模", "蒙古西征"],
            "shortBio": "花剌子模沙阿；1219年蒙古西征爆发后退守西部，1220年去世。",
            "achievements": ["统治花剌子模帝国鼎盛时期"], "relatedEventIds": [],
        },
        {
            "id": "figure_kamakura_hojo_tokimune", "dynastyId": "yuan", "nameZh": "北条时宗", "nameEn": "Hojo Tokimune",
            "birthYear": 1251, "deathYear": 1284, "domain": "ruler", "tags": ["镰仓幕府", "弘安之役"],
            "shortBio": "镰仓幕府执权；在1274年与1281年两次元日战争中主持日本防御。",
            "achievements": ["组织镰仓幕府抵御元军"], "relatedEventIds": [],
        },
        {
            "id": "figure_mongol_ariq_boke", "dynastyId": "yuan", "nameZh": "阿里不哥", "nameEn": "Ariq Boke",
            "birthYear": 1219, "deathYear": 1266, "domain": "political", "tags": ["蒙古内战", "忽必烈"],
            "shortBio": "拖雷之子；1260年与忽必烈争夺大汗位，1264年失败后投降。",
            "achievements": ["代表蒙古本土贵族参与汗位竞争"], "relatedEventIds": [],
        },
    ]:
        upsert(figures, figure)

    for ruler in [
        {
            "id": "ruler_mongol_mongke", "figureId": "figure_mongol_mongke", "polityId": "mongol_empire",
            "authorityType": "sovereign", "nameZh": "蒙哥", "titleZh": "蒙古大汗", "startYear": 1251, "endYear": 1259,
            "eraNames": [], "tags": ["蒙古大汗"], "shortDesc": "1251—1259年蒙古大汗，发动攻宋战役。",
            "achievements": ["整顿帝国", "发动攻宋"], "note": "",
        },
        {
            "id": "ruler_khwarezmid_muhammad_ii", "figureId": "figure_khwarezmid_muhammad_ii", "polityId": "khwarezmid_empire",
            "authorityType": "sovereign", "nameZh": "阿拉丁·穆罕默德二世", "titleZh": "花剌子模沙阿", "startYear": 1200, "endYear": 1220,
            "eraNames": [], "tags": ["花剌子模"], "shortDesc": "蒙古西征爆发时的花剌子模统治者。",
            "achievements": ["维持帝国广阔领土"], "note": "",
        },
        {
            "id": "ruler_kamakura_hojo_tokimune", "figureId": "figure_kamakura_hojo_tokimune", "polityId": "kamakura_shogunate",
            "authorityType": "leader", "nameZh": "北条时宗", "titleZh": "镰仓幕府执权", "startYear": 1268, "endYear": 1284,
            "eraNames": [], "tags": ["执权"], "shortDesc": "弘安之役时主持镰仓幕府防御的实际执政者。",
            "achievements": ["组织抵御元军"], "note": "",
        },
    ]:
        upsert(rulers, ruler)
    by_ruler = {row["id"]: row for row in rulers}

    def people(term_ids: list[str], roles: list[str]) -> list[dict[str, str]]:
        result: list[dict[str, str]] = []
        for term_id, role in zip(term_ids, roles):
            term = by_ruler[term_id]
            item = {"polityId": term["polityId"], "role": role, "rulerTermId": term_id}
            if term.get("figureId"):
                item["figureId"] = term["figureId"]
            result.append(item)
        return result

    # ``timeline`` follows the presentation axis rather than a claim of sole
    # sovereignty.  The final Song battle enters the Yuan period on its
    # post-battle default map; the 1368 event enters the Ming axis likewise.
    specs: dict[str, dict[str, Any]] = {
        "event_yuan_001": dict(year=1206, end=None, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "1206年建国的大蒙古国")], people=people(["emperor_yuan_001"], ["建立大蒙古国的成吉思汗"]), mode="no-territorial-change", basis="1206年诸部推举铁木真为成吉思汗，形成统一的蒙古帝国；该建立事件未在当年单独确认稳定疆域交接。", default=("大蒙古国建立（1206）", 1206, 10, "researched-235-1206", ["mongol_empire"])),
        "event_yuan_002": dict(year=1219, end=1221, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "发动西征的蒙古帝国"), rel("khwarezmid_empire", "target", "1219年遭蒙古入侵的花剌子模帝国")], people=people(["emperor_yuan_001", "ruler_khwarezmid_muhammad_ii"], ["发动西征的成吉思汗", "花剌子模沙阿"]), mode="no-territorial-change", basis="1219年西征开始，花剌子模的崩解与蒙古的中亚扩张是连续战争过程，不将其起点虚构为当年完成的稳定疆域转移。", default=("蒙古西征花剌子模（1219）", 1219, 10, "researched-240-1219", ["mongol_empire", "khwarezmid_empire"])),
        "event_yuan_003": dict(year=1227, end=None, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "攻陷中兴府并继承西夏地区的蒙古帝国"), rel("xixia", "target", "1227年覆亡的西夏")], people=people(["emperor_yuan_001", "emperor_xixia_010"], ["最终征夏的成吉思汗", "西夏末帝李睍"]), mode="requires-before-after", basis="1227年西夏降蒙并覆亡，其核心地区进入蒙古帝国控制；事件以1226年战前与1227年战后整图表示。", before=("蒙古灭西夏之前", 1226, 0, "researched-430-1226-xixia-before-fall", ["mongol_empire", "xixia"]), after=("蒙古灭西夏之后", 1227, 10, "researched-241-1227", ["mongol_empire"])),
        "event_yuan_004": dict(year=1234, end=None, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "蔡州陷落后继承金地的蒙古帝国"), rel("jindyn", "target", "1234年覆亡的金")], people=people(["ruler_mongol_ogedei", "emperor_jindyn_009", "emperor_jindyn_010"], ["金亡时的蒙古大汗窝阔台", "金哀宗", "金末帝完颜承麟"]), mode="requires-before-after", basis="1234年蔡州陷落，金朝覆亡；以1233年围城前与1234年金亡后整图表示金的政治空间退出。", before=("蒙古灭金之前", 1233, 10, "researched-242-1233", ["mongol_empire", "jindyn"]), after=("蒙古灭金之后", 1234, 10, "researched-433-1234-mongol-after-jin", ["mongol_empire"])),
        "event_yuan_005": dict(year=1251, end=1259, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "蒙哥执政下发动攻宋的蒙古帝国"), rel("nansong", "opponent", "1258—1259年抗击蒙古军的南宋")], people=people(["ruler_mongol_mongke", "emperor_nansong_005"], ["发动攻宋的蒙古大汗蒙哥", "钓鱼城战役时期的宋理宗"]), mode="no-territorial-change", basis="1251—1259年蒙古攻宋为多战场持续战争；蒙哥死于1259年钓鱼城战役，不能把战争开端误绘为1251年完成的稳定疆域转移。", default=("蒙哥攻宋（1251）", 1251, 10, "researched-245-1251", ["mongol_empire", "nansong"])),
        "event_yuan_006": dict(year=1260, end=None, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "1260年即大汗的忽必烈政权")], people=people(["ruler_mongol_kublai"], ["即位为蒙古大汗的忽必烈"]) + [{"figureId": "figure_mongol_ariq_boke", "role": "争夺汗位的阿里不哥"}], mode="no-territorial-change", basis="1260年汗位继承引发蒙古内部权力竞争，但不把政权中心变化误写为当年完成的稳定国界转移。", default=("忽必烈继位（1260）", 1260, 10, "researched-246-1260", ["mongol_empire"])),
        "event_yuan_007": dict(year=1264, end=None, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "以大都为政治中心的蒙古帝国")], people=people(["ruler_mongol_kublai"], ["迁定都城的蒙古大汗忽必烈"]), mode="no-territorial-change", basis="1264年忽必烈确定以燕京地区为统治中心，属都城与行政重心调整，未单独构成稳定疆域转移。", default=("忽必烈迁都大都（1264）", 1264, 10, "researched-247-1264", ["mongol_empire"])),
        "event_yuan_010": dict(year=1270, end=1290, seq=10, timeline="song", primary="mongol_empire", relations=[rel("mongol_empire", "primary", "忽必烈统治下的蒙古帝国")], people=people(["ruler_mongol_kublai"], ["推动制度整合的蒙古大汗忽必烈"]), mode="no-territorial-change", basis="元代对蒙古、色目、汉人与南人存在差异化制度安排，但“四等人制”不是1270年颁布的一部单一法令；本条改作渐进形成的社会制度史节点，不宣称当年发生疆域变更。", default=("元代族群身份等级秩序逐步形成（1270）", 1270, 10, "researched-249-1270", ["mongol_empire"])),
        "event_yuan_008": dict(year=1271, end=None, seq=10, timeline="song", primary="yuan", relations=[rel("yuan", "primary", "1271年定国号的大元"), rel("mongol_empire", "target", "被大元国号取代的蒙古帝国阶段")], people=people(["emperor_yuan_002"], ["定国号大元的元世祖忽必烈"]), mode="requires-before-after", basis="1271年忽必烈定汉文国号“大元”，同一政治统治体由蒙古帝国阶段转入元朝国号阶段；以1270年与1271年整图明确区分政权名称。", before=("定国号大元之前", 1270, 10, "researched-249-1270", ["mongol_empire"]), after=("定国号大元之后", 1271, 10, "researched-250-1271", ["yuan"])),
        "event_yuan_011": dict(year=1271, end=1294, seq=20, timeline="song", primary="yuan", relations=[rel("yuan", "primary", "行省与驿站制度持续完善的大元")], people=people(["emperor_yuan_002"], ["完善中央与地方治理的元世祖忽必烈"]), mode="no-territorial-change", basis="行省与驿站制度是在世祖时期逐步调整和制度化的行政过程，不应误画为1271年一次性的疆域转移。", default=("行省与驿站制度完善（1271）", 1271, 20, "researched-250-1271", ["yuan"])),
        "event_yuan_013": dict(year=1275, end=1292, seq=10, timeline="song", primary="yuan", relations=[rel("yuan", "primary", "马可·波罗活动时期的元朝")], people=people(["emperor_yuan_002"], ["接见外来使者时期的元世祖忽必烈"]) + [{"figureId": "yuan_makeboluo", "role": "来华旅行者"}], mode="no-territorial-change", basis="马可·波罗约1275年抵达元朝，其旅行与见闻传播不构成1275年的稳定疆域变更。", default=("马可·波罗来华（1275）", 1275, 10, "researched-251-1275", ["yuan"])),
        "event_yuan_linan_fall": dict(year=1276, end=None, seq=10, timeline="song", primary="yuan", relations=[rel("yuan", "primary", "攻占临安的元朝"), rel("nansong", "target", "临安失守后仍在东南沿海延续的南宋")], people=people(["emperor_yuan_002", "emperor_nansong_007"], ["南下最高决策者元世祖", "临安失守时的宋恭帝"]) + [{"figureId": "yuan_bayan", "role": "攻入临安的元军主将", "polityId": "yuan"}], mode="requires-before-after", basis="1276年元军攻占临安，南宋朝廷投降但南方抗元政权仍延续至1279年；前后图均保留当时实际存在的元与南宋。", before=("临安失守之前", 1275, 10, "researched-251-1275", ["yuan", "nansong"]), after=("临安失守之后", 1276, 10, "researched-436-1276-yuan-linan-after", ["yuan", "nansong"])),
        "event_yuan_009": dict(year=1279, end=None, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "崖山战后统一南方的元朝"), rel("nansong", "target", "1279年覆亡的南宋")], people=people(["emperor_yuan_002", "emperor_nansong_009"], ["完成统一的元世祖忽必烈", "崖山覆亡时的宋末帝赵昺"]), mode="requires-before-after", basis="1279年崖山海战后南宋覆亡；以1278年宋朝残余尚存的整图和1279年战后整图分别表示。", before=("崖山海战之前", 1278, 0, "researched-434-1278-song-before-yashan", ["yuan", "nansong"]), after=("崖山海战之后", 1279, 10, "researched-437-1279-yuan-after-yashan", ["yuan"])),
        "event_yuan_014": dict(year=1280, end=1330, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "元曲发展的政治文化环境")], people=people(["emperor_yuan_002"], ["元曲兴盛初期的元世祖"]), mode="no-territorial-change", basis="元曲兴盛是跨越多朝的文化史过程，不将其起点1280年误作疆域变动。", default=("元曲兴盛（1280）", 1280, 10, "researched-253-1280", ["yuan"])),
        "event_yuan_012": dict(year=1281, end=None, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "发动第二次日本远征的元朝"), rel("kamakura_shogunate", "target", "1281年抵御元军的镰仓幕府")], people=people(["emperor_yuan_002", "ruler_kamakura_hojo_tokimune"], ["发动远征的元世祖忽必烈", "主持防御的镰仓幕府执权北条时宗"]), mode="no-territorial-change", basis="1281年弘安之役以元军撤退告终，未形成元朝对日本的稳定领土控制或边界转移。", default=("弘安之役（1281）", 1281, 10, "researched-254-1281", ["yuan", "kamakura_shogunate"])),
        "event_yuan_015": dict(year=1295, end=None, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "棉纺织技术传播时期的元朝")], people=people(["emperor_yuan_003"], ["元成宗时期的元朝统治者"]) + [{"figureId": "yuan_huangdaopo", "role": "改进棉纺织技术的工匠"}], mode="no-territorial-change", basis="黄道婆改进棉纺织技术属于技术史与社会经济史节点，不构成1295年的疆域变动。", default=("黄道婆改进棉纺织技术（1295）", 1295, 10, "researched-255-1295", ["yuan"])),
        "event_yuan_016": dict(year=1322, end=None, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "《元典章》所反映的元代制度运行")], people=people(["emperor_yuan_006"], ["元英宗时期的元朝统治者"]), mode="no-territorial-change", basis="《元典章》编纂反映制度文书汇集，未造成1322年的稳定疆域变更。", default=("《元典章》编成（1322）", 1322, 10, "researched-256-1322", ["yuan"])),
        "event_yuan_017": dict(year=1351, end=1366, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "红巾军起事时受冲击的元朝")], people=people(["emperor_yuan_012"], ["红巾军起义时的元顺帝"]) + [{"figureId": "yuan_hanshantong", "role": "白莲教组织者、红巾军起事领袖"}, {"figureId": "yuan_liufutong", "role": "红巾军起义领袖"}], mode="no-territorial-change", basis="1351年红巾军为多支起义力量，不是疆域稳定、政权统一的单一国家；地图保持当时元朝整图，并以人物关系说明起事主体，避免伪造统一红巾政权边界。", default=("红巾军起义（1351）", 1351, 10, "researched-257-1351", ["yuan"])),
        "event_yuan_018": dict(year=1352, end=1368, seq=10, timeline="yuan", primary="yuan", relations=[rel("yuan", "primary", "朱元璋加入起义时仍控制中原的元朝")], people=people(["emperor_yuan_012"], ["元末统治者元顺帝"]) + [{"figureId": "figure_emperor_ming_001", "role": "投奔濠州起义军的朱元璋"}, {"figureId": "yuan_guozixing", "role": "濠州起义军领袖郭子兴"}], mode="no-territorial-change", basis="1352年朱元璋加入郭子兴部，尚未建立独立国家或可证实的稳定政权疆域；不得以其后来的明朝疆域倒灌到此时点。", default=("朱元璋崛起（1352）", 1352, 10, "researched-258-1352", ["yuan"])),
        "event_yuan_019": dict(year=1368, end=None, seq=10, timeline="ming", primary="ming", relations=[rel("ming", "primary", "攻克大都后进入中原的明朝"), rel("yuan", "target", "1368年退出中原统治的元朝"), rel("northern_yuan", "context", "北撤后在蒙古高原延续的北元")], people=people(["emperor_ming_001", "emperor_yuan_012"], ["北伐与建明的明太祖朱元璋", "北撤的元顺帝"]) + [{"figureId": "ming_xuda", "role": "攻克大都的明军统帅", "polityId": "ming"}], mode="requires-before-after", basis="1368年明军克大都，元顺帝北撤；元朝在中原的统治终结，而北方仍以北元延续。前后图分别使用1367年元朝与1368年明—北元整图。", before=("明军克大都之前", 1367, 0, "researched-435-1367-yuan-before-ming", ["yuan"]), after=("明军克大都之后", 1368, 10, "researched-259-1368", ["ming", "northern_yuan"])),
    }

    # The prior period began at the first then-mapped Yuan event (1275), which
    # made the correctly mapped 1271 and 1276 events invisible to continuity
    # checks.  It now begins at the documented 1271 name transition.
    updated_periods: list[dict[str, Any]] = []
    for period in presence_doc.get("periods", []):
        if period.get("id") == "yuan-song-1275-1279":
            period = {
                "id": "yuan-song-1271-1279", "polityId": "yuan", "timelinePeriodIds": ["song"],
                "startYear": 1271, "startSequenceInYear": 10, "endYear": 1279, "endSequenceInYear": 0,
                "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": "元",
                "transitionEventId": "event_yuan_008",
                "historicalBasis": "1271年定国号大元后，元在宋朝主时间轴的所有相关事件地图中连续显示，至1279年崖山战后主时间轴转入元。",
            }
        updated_periods.append(period)
    presence_doc["periods"] = updated_periods
    upsert(presence_doc["periods"], {
        "id": "yuan-yuan-1279-1368", "polityId": "yuan", "timelinePeriodIds": ["yuan"],
        "startYear": 1279, "startSequenceInYear": 10, "endYear": 1368, "endSequenceInYear": 0,
        "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": "元",
        "transitionEventId": "event_yuan_009",
        "historicalBasis": "1279年崖山战后，元成为中国主时间轴上的统治政权；至1368年明军克大都前，相关事件地图不得使元朝消失。",
    })

    documents: dict[str, dict[str, Any]] = {}
    aliases = {
        "mongol_empire": {"蒙古帝国", "Mongol Empire"}, "yuan": {"元", "Yuan Dynasty"},
        "northern_yuan": {"北元", "Northern Yuan"}, "nansong": {"南宋", "Southern Song"},
        "xixia": {"西夏", "Western Xia"}, "jindyn": {"金", "Great Jin"},
        "ming": {"明", "Ming Dynasty"}, "khwarezmid_empire": {"花剌子模帝国", "Khwarezmid Empire"},
        "kamakura_shogunate": {"镰仓幕府", "Kamakura Shogunate"},
    }
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}

    def frame_features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in documents:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            documents[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return documents[frame_id]["features"]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        choices = aliases[polity_id] | {by_polity[polity_id]["nameZh"]}
        candidates: list[dict[str, Any]] = []
        for feature in frame_features(frame_id):
            props = feature.get("properties", {})
            names = {str(props.get(key) or "") for key in ("id", "nameZh", "nameEn", "sourceName")}
            if names & choices:
                candidates.append(props)
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[row.get('id') for row in candidates]}")
        props = candidates[0]
        props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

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

    figure_ids = {row["id"] for row in figures}
    for event_id, spec in specs.items():
        event = by_event[event_id]
        event.update({
            "year": spec["year"], "endYear": spec["end"], "sequenceInYear": spec["seq"],
            "timelinePeriodId": spec["timeline"], "primaryPolityId": spec["primary"],
            "polityRelations": spec["relations"], "involvedPolityIds": [row["polityId"] for row in spec["relations"]],
            "participants": spec["people"], "territoryChange": {"mode": spec["mode"], "basisZh": spec["basis"]},
        })
        event["relatedFigureIds"] = unique(
            [figure_id for figure_id in event.get("relatedFigureIds", []) if figure_id in figure_ids]
            + [person["figureId"] for person in spec["people"] if person.get("figureId")]
        )

        def view(view_id: str, payload: tuple[Any, ...]) -> dict[str, Any]:
            label, year, sequence, frame_id, focus = payload
            represented = unique(active_presence(event, year, sequence) + focus)
            for polity_id in represented:
                bind(frame_id, polity_id)
            return {
                "id": view_id, "label": label, "year": year, "snapshotYear": year,
                "snapshotSequenceInYear": sequence, "frameId": frame_id,
                "focusPolityIds": focus, "representedPolityIds": represented,
            }

        if spec["mode"] == "requires-before-after":
            before = view(f"{event_id}-before", spec["before"])
            after = view(f"{event_id}-after", spec["after"])
            event["mapViews"] = {"default": after, "before": before, "after": after}
        else:
            event["mapViews"] = {"default": view(f"{event_id}-map", spec["default"])}

    backlinks: dict[str, list[str]] = {}
    for event_id in specs:
        for person in by_event[event_id]["participants"]:
            if person.get("figureId"):
                backlinks.setdefault(person["figureId"], []).append(event_id)
    for figure in figures:
        if figure.get("id") in backlinks:
            figure["relatedEventIds"] = unique(list(figure.get("relatedEventIds", [])) + backlinks[figure["id"]])

    compact = load("territories_gpt_compact.json")
    catalogue = compact.setdefault("featureCatalog", {})
    compact_frames = {row.get("id"): row for row in compact.get("frames", []) if isinstance(row, dict)}
    for frame_id, document in documents.items():
        catalogue_ids: list[str] = []
        for feature in document["features"]:
            feature["properties"]["catalogId"] = map_builder.canonical_key(feature)
            catalogue_id = feature["properties"]["catalogId"]
            catalogue[catalogue_id] = feature
            catalogue_ids.append(catalogue_id)
        if frame_id not in compact_frames:
            compact_frames[frame_id] = {"id": frame_id, "eventYears": frames[frame_id].get("eventYears", [frames[frame_id].get("snapshotYear")]), "catalogIds": []}
            compact.setdefault("frames", []).append(compact_frames[frame_id])
        compact_frames[frame_id]["catalogIds"] = catalogue_ids
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"completed": sorted(specs), "count": len(specs), "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
