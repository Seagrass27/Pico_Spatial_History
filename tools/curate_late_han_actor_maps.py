#!/usr/bin/env python3
"""Add reviewed political-actor overlays to existing event-year map frames.

The legacy filename is retained because the tool began as a late-Han repair.
It now carries the same reviewed overlay contract for the Qin-Han transition,
the Han, and the Three Kingdoms as well.

Cliopatria provides the legal East Han layer for 184–200, but it has no
independent geometries for the Yellow Turbans, Dong Zhuo, or Yuan Shao.  This
tool adds deliberately narrow, labelled event overlays instead of inventing
sovereign frontiers. The curated shapes are unions of locality-centred
envelopes, not rectangles or modern administrative boundaries:

* Yellow Turbans: documented uprising core localities, not a state territory;
* Dong Zhuo: court-control areas at Luoyang and then Chang'an, not the whole
  Han realm;
* Guandong coalition: assembly/operation area, not a unified state;
* Yuan Shao: Ji Province core (196), then the four northern provinces' main
  control envelope after Gongsun Zan's 199 defeat (200).

Every overlay records its historical and geometry basis, is bound to a
canonical app polity, and is cut out of lower-priority rendered features so
the no-positive-overlap map contract remains true.  It also normalizes every
scope map's pre-220 ``Cao Cao`` source label to the canonical ``曹操势力``.

Run only after a backup:

    /private/tmp/geoenv/bin/python tools/curate_late_han_actor_maps.py
"""

from __future__ import annotations

import json
from copy import deepcopy
from math import cos, pi, radians, sin
from pathlib import Path
from typing import Any

from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union

import map_fact_builder as builder


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
INDEX_PATH = ASSETS / "historical_territories_researched_index.json"
COMPACT_PATH = ASSETS / "territories_gpt_compact.json"
BINDINGS_PATH = ASSETS / "territory_polity_bindings.json"
EXTERNAL_OVERLAYS_PATH = ROOT / "tools" / "curated_actor_overlay_specs.json"


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                   separators=(",", ":") if compact else None) + "\n",
        encoding="utf-8",
    )


def locality_envelope(lon: float, lat: float, radius_km: float, *, points: int = 20) -> Polygon:
    """Build an approximate kilometre-based locality envelope, not a boundary claim."""
    lat_radius = radius_km / 110.57
    lon_radius = radius_km / (111.32 * cos(radians(lat)))
    return Polygon([
        (
            lon + lon_radius * cos(2 * pi * index / points),
            lat + lat_radius * sin(2 * pi * index / points),
        )
        for index in range(points)
    ])


def union_locality_envelopes(*localities: tuple[float, float, float]) -> dict[str, Any]:
    """Model documented activity/control zones without false boundary precision."""
    return mapping(unary_union([
        locality_envelope(lon, lat, radius_km)
        for lon, lat, radius_km in localities
    ]))


def external_actor_overlays() -> dict[str, list[dict[str, Any]]]:
    """Load later reviewed overlay batches without bloating this legacy file."""
    if not EXTERNAL_OVERLAYS_PATH.exists():
        return {}
    document = json.loads(EXTERNAL_OVERLAYS_PATH.read_text(encoding="utf-8"))
    frames = document.get("frames", {})
    if not isinstance(frames, dict):
        raise ValueError("curated_actor_overlay_specs.json: frames must be an object")
    result: dict[str, list[dict[str, Any]]] = {}
    for frame_id, specs in frames.items():
        if not isinstance(frame_id, str) or not isinstance(specs, list):
            raise ValueError("curated_actor_overlay_specs.json: frame ids and specs must be valid")
        result[frame_id] = []
        for raw in specs:
            if not isinstance(raw, dict):
                raise ValueError(f"{frame_id}: overlay spec must be an object")
            localities = raw.get("localities")
            if not isinstance(localities, list) or not localities:
                raise ValueError(f"{frame_id}/{raw.get('id')}: localities are required")
            points: list[tuple[float, float, float]] = []
            for locality in localities:
                if not isinstance(locality, list) or len(locality) != 3 or not all(isinstance(value, (int, float)) for value in locality):
                    raise ValueError(f"{frame_id}/{raw.get('id')}: each locality must be [lon, lat, radiusKm]")
                points.append((float(locality[0]), float(locality[1]), float(locality[2])))
            spec = deepcopy(raw)
            spec.pop("localities")
            spec["geometry"] = union_locality_envelopes(*points)
            result[frame_id].append(spec)
    return result


ACTOR_OVERLAYS: dict[str, list[dict[str, Any]]] = {
    # The filename predates the general event-actor contract. These early
    # Qin-Han and Three Kingdoms overlays use the same provenance, clipping,
    # canonical-label, and legend-binding safeguards as the late-Han entries.
    "researched-011--209": [{
        "id": "curated-zhangchu-daze-chen--209",
        "polityId": "zhangchu",
        "nameZh": "张楚政权",
        "nameEn": "Zhang Chu regime",
        "representationLabelZh": "大泽乡—陈县起义与建政区（示意）",
        "sourceName": "Zhang Chu regime",
        "polityRole": "revolt-regime",
        "geometry": union_locality_envelopes(
            (117.10, 33.63, 44),  # 大泽乡
            (114.88, 33.73, 58),  # 陈县
        ),
        "historicalBasis": "《史记·陈涉世家》载陈胜、吴广起于大泽乡，后入陈并立国号张楚。张楚存续短暂，图中只表示起事与建政中心，不假称为连续稳定国界。",
        "geometryBasis": "documented-uprising-and-capital-locality-envelope-union",
    }],
    "researched-033-17": [{
        "id": "curated-green-forest-core-17",
        "polityId": "green_forest",
        "nameZh": "绿林军",
        "nameEn": "Green Forest forces",
        "representationLabelZh": "绿林山—新市起事核心区（示意）",
        "sourceName": "Green Forest forces",
        "polityRole": "revolt-core",
        "geometry": union_locality_envelopes(
            (113.10, 31.15, 58),  # 绿林山、江夏南部
            (113.05, 31.85, 54),  # 新市方向
        ),
        "historicalBasis": "《后汉书·王常传》等记新莽地皇年间王匡、王凤等聚众绿林山，后转据新市、平林。17年仅标示绿林军最初起事核心；赤眉军另依18年起事单列，避免把两支并非同时起兵的武装合并为同一年事件。",
        "geometryBasis": "documented-uprising-locality-envelope-union",
    }],
    "researched-336-18": [{
        "id": "curated-red-eyebrows-core-18",
        "polityId": "red_eyebrows",
        "nameZh": "赤眉军",
        "nameEn": "Red Eyebrows forces",
        "representationLabelZh": "琅邪、泰山起事核心区（示意）",
        "sourceName": "Red Eyebrows forces",
        "polityRole": "revolt-core",
        "geometry": union_locality_envelopes(
            (118.84, 35.58, 66),  # 琅邪、莒县方向
            (117.55, 36.05, 62),  # 泰山、齐地南缘
        ),
        "historicalBasis": "《后汉书·刘盆子传》载樊崇等在琅邪起兵，众人以赤色涂眉，号赤眉。传统纪年将其起事系于地皇三年（18年）；本图仅标示琅邪、泰山一带的起事核心，不作后期西进关中的疆域宣称。",
        "geometryBasis": "documented-uprising-locality-envelope-union",
    }],
    "researched-337-23-kunyang": [{
        "id": "curated-gengshi-kunyang-23",
        "polityId": "gengshi_han",
        "nameZh": "玄汉",
        "nameEn": "Gengshi Han",
        "representationLabelZh": "昆阳战役与更始军活动区（示意）",
        "sourceName": "Gengshi Han forces",
        "polityRole": "battle-force",
        "geometry": union_locality_envelopes(
            (113.52, 33.80, 45),  # 昆阳
            (112.94, 33.06, 52),  # 宛、南阳方向
        ),
        "historicalBasis": "《后汉书·光武帝纪》记更始军与刘秀在昆阳击破王寻、王邑率领的新军。该层表示更始军在昆阳—南阳方向的作战与集结区域，并不把尚在扩张期的玄汉描绘成固定全国疆界。",
        "geometryBasis": "documented-battle-locality-envelope-union",
    }],
    "researched-338-23-changan-fall": [{
        "id": "curated-gengshi-changan-23",
        "polityId": "gengshi_han",
        "nameZh": "玄汉",
        "nameEn": "Gengshi Han",
        "representationLabelZh": "攻入长安的更始军控制区（示意）",
        "sourceName": "Gengshi Han forces",
        "polityRole": "transition-force",
        "geometry": union_locality_envelopes((108.95, 34.27, 68)),
        "historicalBasis": "昆阳战后，各路反新力量推进关中，23年长安陷落、王莽被杀；刘玄所立玄汉随之进入长安。该层仅标示政权易手时的长安及近畿控制区，避免把后续才形成的控制范围前置。",
        "geometryBasis": "documented-capital-transition-locality-envelope",
    }],
    "researched-040-89": [{
        "id": "curated-northern-xiongnu-steppe-89",
        "polityId": "northern_xiongnu",
        "nameZh": "北匈奴",
        "nameEn": "Northern Xiongnu",
        "representationLabelZh": "漠北主要活动区（示意）",
        "sourceName": "Northern Xiongnu",
        "polityRole": "steppe-confederation",
        "historicalContext": "world",
        "geometry": union_locality_envelopes(
            (106.70, 47.80, 155),  # 漠北、燕然山方向
            (102.80, 46.90, 145),  # 蒙古高原西部方向
        ),
        "historicalBasis": "《后汉书·南匈奴列传》记永元元年（89年）窦宪、耿秉自朔方出塞，大破北匈奴；燕然勒石所涉为漠北战场。北匈奴为草原联盟，其主要活动区属于中国北方边外的世界层表达，不误归入东汉疆域。",
        "geometryBasis": "documented-steppe-battle-locality-envelope-union",
    }],
    "researched-043-107": [{
        "id": "curated-qiang-hexihuang-107",
        "polityId": "qiang_confederation",
        "nameZh": "羌部联盟",
        "nameEn": "Qiang groups",
        "representationLabelZh": "河湟—陇西起事活动区（示意）",
        "sourceName": "Qiang groups",
        "polityRole": "frontier-confederation",
        "geometry": union_locality_envelopes(
            (102.80, 36.50, 72),  # 金城、河湟东缘
            (101.80, 35.20, 78),  # 河湟地区
            (105.45, 35.05, 70),  # 陇西方向
        ),
        "historicalBasis": "《后汉书·西羌传》载永初元年（107年）东汉征发金城、陇西、汉阳羌人远征，引发多部散叛。该层表示河湟、金城、陇西等羌乱主要活动区，羌部并非单一稳定国家，故不以精确国界表述。",
        "geometryBasis": "documented-frontier-locality-envelope-union",
    }],
    "researched-339-220-han-abdication": [{
        "id": "curated-donghan-xu-abdication-220",
        "polityId": "donghan",
        "nameZh": "东汉",
        "nameEn": "Eastern Han",
        "representationLabelZh": "许县禅代宫廷政权区（示意）",
        "sourceName": "Eastern Han court",
        "polityRole": "abdication-court",
        "geometry": union_locality_envelopes((113.85, 34.02, 36)),
        "historicalBasis": "黄初元年（220年）曹丕受汉献帝禅，东汉至此终结。禅代发生在许县宫廷政治空间；东汉在此时不应与曹魏并列为覆盖同一大片疆域的稳定国家，故仅以许县的制度性政权交接区表示。",
        "geometryBasis": "documented-abdication-capital-locality-envelope",
    }],
    "researched-328--207-julu": [{
        "id": "curated-qin-julu-command--207",
        "polityId": "qin",
        "nameZh": "秦",
        "nameEn": "Qin",
        "representationLabelZh": "巨鹿围攻秦军战区（示意）",
        "sourceName": "Qin army",
        "polityRole": "battle-force",
        "geometry": union_locality_envelopes((114.93, 37.22, 60)),
        "historicalBasis": "巨鹿之战中，章邯、王离等秦军围攻赵地巨鹿，项羽率楚方诸侯军来援。来源缺少覆盖前207年秦全境的同年多边形，故本图以巨鹿秦军战区而非虚构全国边界表达该事件主体。",
        "geometryBasis": "documented-battle-locality-envelope",
    }],
    "researched-329--206-qin-fall": [{
        "id": "curated-qin-ziying-guanzhong--206",
        "polityId": "qin",
        "nameZh": "秦",
        "nameEn": "Qin",
        "representationLabelZh": "子婴政权与咸阳降附区（示意）",
        "sourceName": "Qin court",
        "polityRole": "surrendering-court",
        "geometry": union_locality_envelopes((109.20, 34.50, 36)),
        "historicalBasis": "前206年刘邦入关，子婴于轵道旁降，秦朝终结。该层以轵道—咸阳政权交接核心表示秦廷残余，避免把已近覆亡的秦朝绘为未经史料支持的完整同年疆界。",
        "geometryBasis": "documented-surrender-capital-locality-envelope",
    }, {
        "id": "curated-liubang-guanzhong-entry--206",
        "polityId": "liubang_forces",
        "nameZh": "刘邦军政集团",
        "nameEn": "Liu Bang forces",
        "representationLabelZh": "武关—霸上—咸阳入关军行动区（示意）",
        "sourceName": "Liu Bang forces",
        "polityRole": "advancing-military-force",
        "geometry": union_locality_envelopes(
            (109.92, 33.30, 44),  # 武关方向
            (109.12, 34.31, 46),  # 霸上
            (108.71, 34.33, 48),  # 咸阳
        ),
        "historicalBasis": "《史记·高祖本纪》载刘邦由武关入关、至霸上，子婴降于轵道。该层表示入关军的行军与接收关中行动区，不误作受封汉王以前的稳定国家疆界。",
        "geometryBasis": "documented-advance-route-locality-envelope-union",
    }],
    "researched-340-263-shu-fall": [{
        "id": "curated-shuhan-chengdu-surrender-263",
        "polityId": "shuhan",
        "nameZh": "蜀汉",
        "nameEn": "Shu Han",
        "representationLabelZh": "成都降附与蜀汉终结区（示意）",
        "sourceName": "Shu Han court",
        "polityRole": "surrendering-court",
        "geometry": union_locality_envelopes((104.06, 30.67, 68)),
        "historicalBasis": "263年魏军伐蜀，邓艾等入成都，刘禅降，蜀汉终结。该层仅表示成都政权交接核心，避免把灭亡时点的蜀汉画成与魏军并列、重叠的完整疆界。",
        "geometryBasis": "documented-surrender-capital-locality-envelope",
    }],
    "researched-341-264-jin-king": [{
        "id": "curated-jin-principality-luoyang-264",
        "polityId": "jin_principality",
        "nameZh": "晋国",
        "nameEn": "Kingdom of Jin",
        "representationLabelZh": "晋王国洛阳军政中心（示意）",
        "sourceName": "Kingdom of Jin",
        "polityRole": "royal-court",
        "geometry": union_locality_envelopes((112.45, 34.62, 42)),
        "historicalBasis": "263年灭蜀后，司马昭于264年进爵晋王；西晋正式受禅建国在265年。该层仅表示晋王国在洛阳的军政中心，避免将264年尚未建立的西晋倒灌到事件地图。",
        "geometryBasis": "documented-royal-court-locality-envelope",
    }],
    "researched-332-201": [{
        "id": "curated-liubiao-jingzhou-201",
        "polityId": "liubiao_regime",
        "nameZh": "刘表荆州势力",
        "nameEn": "Liu Biao's Jingzhou forces",
        "representationLabelZh": "江汉与荆南主要控制区（示意）",
        "sourceName": "Liu Biao's Jingzhou forces",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes(
            (112.15, 32.02, 78),  # 襄阳
            (112.18, 30.35, 82),  # 江陵、南郡
            (114.31, 30.57, 68),  # 江夏、夏口方向
            (111.69, 29.05, 74),  # 武陵
            (112.94, 28.23, 76),  # 长沙
            (111.61, 26.42, 72),  # 零陵
            (113.02, 25.80, 68),  # 桂阳
        ),
        "historicalBasis": "《三国志·先主传》载曹操破袁绍后刘备南投，刘表以宾礼待之、增其兵、使屯新野。刘表当时据有荆州；本图按襄阳、江陵、江夏及荆南各郡治中心的局部包络表示主要控制区，不把缺乏同年精确州郡界的资料伪作精确疆界。",
        "geometryBasis": "documented-jingzhou-commandery-centre-locality-envelope-union",
    }, {
        "id": "curated-liubei-xinye-201",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "新野驻军与活动区（示意）",
        "sourceName": "Liu Bei forces",
        "polityRole": "dependent-military-force",
        "geometry": union_locality_envelopes((112.36, 32.52, 48)),
        "historicalBasis": "《三国志·先主传》明确记刘表“益其兵，使屯新野”。本图仅表示刘备集团在新野的驻军与活动区，不把作为刘表客将的刘备势力误绘为拥有独立荆州主权疆界。",
        "geometryBasis": "documented-garrison-locality-envelope",
    }],
    "researched-333-207": [{
        "id": "curated-liubiao-jingzhou-207",
        "polityId": "liubiao_regime",
        "nameZh": "刘表荆州势力",
        "nameEn": "Liu Biao's Jingzhou forces",
        "representationLabelZh": "江汉与荆南主要控制区（示意）",
        "sourceName": "Liu Biao's Jingzhou forces",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes(
            (112.15, 32.02, 78), (112.18, 30.35, 82), (114.31, 30.57, 68),
            (111.69, 29.05, 74), (112.94, 28.23, 76), (111.61, 26.42, 72),
            (113.02, 25.80, 68),
        ),
        "historicalBasis": "诸葛亮三顾、隆中对发生于刘备驻新野、依托刘表荆州的阶段。该层延续以荆州各主要郡治为依据的局部控制区表达，避免把活动区当作精确行政边界。",
        "geometryBasis": "documented-jingzhou-commandery-centre-locality-envelope-union",
    }, {
        "id": "curated-liubei-xinye-207",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "新野驻军与活动区（示意）",
        "sourceName": "Liu Bei forces",
        "polityRole": "dependent-military-force",
        "geometry": union_locality_envelopes((112.36, 32.52, 50)),
        "historicalBasis": "《三国志》与《出师表》均载刘备在新野时期三顾诸葛亮；本图只表达其驻军、筹划和活动的局部范围，不提前赋予其后取得荆益后的疆域。",
        "geometryBasis": "documented-garrison-locality-envelope",
    }],
    "researched-334-208-jingzhou-fall": [{
        "id": "curated-liubiao-jingzhou-succession-208",
        "polityId": "liubiao_regime",
        "nameZh": "刘表荆州势力",
        "nameEn": "Liu Biao's Jingzhou forces",
        "representationLabelZh": "刘琮降曹前的荆州主要控制区（示意）",
        "sourceName": "Liu Biao's Jingzhou forces",
        "polityRole": "surrendered-control-regime",
        "geometry": union_locality_envelopes(
            (112.15, 32.02, 78), (112.18, 30.35, 82), (114.31, 30.57, 68),
            (111.69, 29.05, 74), (112.94, 28.23, 76), (111.61, 26.42, 72),
            (113.02, 25.80, 68),
        ),
        "historicalBasis": "《三国志》相关记载称208年刘表卒，刘琮继任后向曹操降附。本图只表示降附前由刘表集团控制、在政权更替中被曹操接收的主要区域；它是事件时点的过渡表达，不表示降附后仍独立存在。",
        "geometryBasis": "documented-jingzhou-commandery-centre-pre-surrender-locality-envelope-union",
    }, {
        "id": "curated-liubei-changban-retreat-208",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "樊城—当阳—夏口南撤行动区（示意）",
        "sourceName": "Liu Bei forces",
        "polityRole": "retreating-military-force",
        "geometry": union_locality_envelopes(
            (112.18, 32.05, 44),  # 樊城
            (111.79, 30.82, 48),  # 当阳、长坂方向
            (114.31, 30.57, 48),  # 夏口
        ),
        "historicalBasis": "《三国志·关羽传》记刘表卒、曹操定荆州后，刘备自樊南渡江；曹军追至当阳长坂，刘备后与关羽会于夏口。本图表示撤军路线与行动区，不能理解为刘备在荆州的稳定领土。",
        "geometryBasis": "documented-retreat-route-locality-envelope-union",
    }],
    "researched-326-195": [{
        "id": "curated-sunce-danyang-entry-195",
        "polityId": "sun_ce_regime",
        "nameZh": "孙策江东势力",
        "nameEn": "Sun Ce's Jiangdong forces",
        "representationLabelZh": "渡江与丹阳立足区（示意）",
        "sourceName": "Sun Ce forces",
        "polityRole": "military-political-force",
        "geometry": union_locality_envelopes(
            (119.55, 31.95, 62),  # 曲阿、丹阳一带
            (118.98, 31.42, 52),  # 历阳—横江渡江方向
        ),
        "historicalBasis": "《三国志·孙策传》记孙策渡江转战，刘繇据曲阿、王朗在会稽；本图只表示孙策在丹阳及渡江方向取得的立足与军事活动区，不把尚未平定的江东全域提前画为稳定领土。",
        "geometryBasis": "documented-locality-entry-and-control-envelope-union",
    }],
    "researched-047-184": [{
        "id": "curated-yellow-turban-core-184",
        "polityId": "yellow_turban",
        "nameZh": "黄巾军",
        "nameEn": "Yellow Turban forces",
        "representationLabelZh": "起事核心区（示意）",
        "sourceName": "Yellow Turban Movement",
        "polityRole": "revolt-core",
        "geometry": union_locality_envelopes(
            (115.10, 37.10, 76),  # 钜鹿、广宗一带
            (113.50, 34.05, 70),  # 颍川一带
            (112.45, 32.98, 72),  # 南阳一带
        ),
        "historicalBasis": "《后汉书·灵帝纪》记184年张角起事，颍川、南阳等地黄巾相继作乱；本图仅标示钜鹿—广宗、颍川、南阳三处起事核心，并不把黄巾军表述为拥有连续稳定疆界的国家。",
        "geometryBasis": "documented-uprising-core-locality-envelope-union",
    }],
    "researched-048-189": [{
        "id": "curated-dongzhuo-luoyang-189",
        "polityId": "dongzhuo_regime",
        "nameZh": "董卓势力",
        "nameEn": "Dong Zhuo forces",
        "representationLabelZh": "洛阳朝廷军政控制区（示意）",
        "sourceName": "Dong Zhuo regime",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes((112.45, 34.65, 86)),
        "historicalBasis": "董卓于189年入洛阳、废立皇帝并控制朝廷；本图仅以洛阳及近畿的军政控制区表示，不将东汉全部法统疆域误称为董卓私有领土。",
        "geometryBasis": "documented-capital-locality-control-envelope",
    }],
    "researched-049-190": [{
        "id": "curated-guandong-coalition-190",
        "polityId": "yuanshao_regime",
        "nameZh": "袁绍势力",
        "nameEn": "Yuan Shao forces",
        "representationLabelZh": "关东诸侯联军集结区（示意）",
        "sourceName": "Guandong coalition",
        "polityRole": "coalition-operation",
        "geometry": union_locality_envelopes(
            (114.65, 34.72, 70),  # 酸枣、陈留一线
            (112.50, 35.15, 72),  # 河内、孟津一线
        ),
        "historicalBasis": "190年袁绍等以讨董名义结成关东诸侯联军，兵力分别集结于酸枣、河内等方向；该图表示军事集结与行动区域，不把松散联盟当作连续主权国家。",
        "geometryBasis": "documented-coalition-assembly-locality-envelopes",
    }, {
        "id": "curated-dongzhuo-changan-190",
        "polityId": "dongzhuo_regime",
        "nameZh": "董卓势力",
        "nameEn": "Dong Zhuo forces",
        "representationLabelZh": "长安朝廷军政控制区（示意）",
        "sourceName": "Dong Zhuo regime",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes((108.95, 34.35, 92)),
        "historicalBasis": "190年董卓挟献帝西迁长安，并以凉州军控制关中朝廷；本图仅表示长安及近畿的军政控制区，不将其与东汉全部法统疆域混同。",
        "geometryBasis": "documented-capital-locality-control-envelope",
    }],
    "researched-324-196-cao-control": [{
        "id": "curated-yuanshao-jizhou-196",
        "polityId": "yuanshao_regime",
        "nameZh": "袁绍势力",
        "nameEn": "Yuan Shao forces",
        "representationLabelZh": "冀州主要控制区（示意）",
        "sourceName": "Yuan Shao regime",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes(
            (114.50, 36.60, 92),  # 邺城及魏郡
            (115.02, 37.35, 82),  # 钜鹿方向
            (115.70, 38.02, 76),  # 安平、河间方向
        ),
        "historicalBasis": "袁绍自191年取得冀州，196年仍以冀州为北方根据地；本图仅标示以邺城为中心的冀州主要控制区概略，不提前画成199年后四州全境。",
        "geometryBasis": "documented-locality-commandery-centre-control-envelope-union",
    }, {
        "id": "curated-sunce-jiangdong-core-196",
        "polityId": "sun_ce_regime",
        "nameZh": "孙策江东势力",
        "nameEn": "Sun Ce's Jiangdong forces",
        "representationLabelZh": "吴郡、会稽、丹阳主要控制区（示意）",
        "sourceName": "Sun Ce forces",
        "polityRole": "military-political-force",
        "geometry": union_locality_envelopes(
            (119.55, 31.95, 68),  # 丹阳、曲阿
            (120.62, 31.30, 66),  # 吴郡方向
            (120.60, 30.02, 68),  # 会稽方向
        ),
        "historicalBasis": "《三国志·孙策传》所载孙策在建安初年进取吴郡、会稽并平定江东的过程，构成其与曹操、袁绍并列时的东南根据地。本图以三郡中心的局部包络表示主要控制区，非精确郡界。",
        "geometryBasis": "documented-locality-commandery-centre-control-envelope-union",
    }],
    "researched-051-200": [{
        "id": "curated-yuanshao-north-200",
        "polityId": "yuanshao_regime",
        "nameZh": "袁绍势力",
        "nameEn": "Yuan Shao forces",
        "representationLabelZh": "冀、青、幽、并主要控制区（示意）",
        "sourceName": "Yuan Shao regime",
        "polityRole": "control-regime",
        "geometry": union_locality_envelopes(
            (114.50, 36.60, 92), (115.02, 37.35, 82), (115.70, 38.02, 76),  # 冀州
            (112.55, 37.88, 88), (113.12, 36.20, 76),  # 并州主要部分
            (116.32, 39.52, 90), (117.30, 40.08, 78),  # 幽州南部、渔阳方向
            (118.30, 36.82, 86), (116.62, 37.18, 76), (119.00, 36.52, 76),  # 青州主要部分
        ),
        "historicalBasis": "公孙瓒于199年覆亡后，袁绍在官渡战前控制冀、青、幽、并四州主要地区；本图以四州主要控制范围的包络表示军阀势力，边界并非精确州郡线。",
        "geometryBasis": "documented-locality-commandery-centre-control-envelope-union",
    }, {
        "id": "curated-sunquan-jiangdong-core-200",
        "polityId": "sun_wu_regime",
        "nameZh": "孙权江东势力",
        "nameEn": "Sun Quan's Jiangdong forces",
        "representationLabelZh": "承继江东的主要控制区（示意）",
        "sourceName": "Sun Quan forces",
        "polityRole": "military-political-force",
        "geometry": union_locality_envelopes(
            (119.55, 31.95, 68),  # 丹阳、曲阿
            (120.62, 31.30, 66),  # 吴郡方向
            (120.60, 30.02, 68),  # 会稽方向
        ),
        "historicalBasis": "孙策于200年去世后，孙权继承其在江东的军政基础。《三国志》相关吴书材料记孙氏经营并平定吴郡、会稽、丹阳等地；本图表示孙权承继的江东核心，而非把后来的孙吴全境前置到200年。",
        "geometryBasis": "documented-locality-commandery-centre-control-envelope-union",
    }],
    "researched-052-208": [{
        "id": "curated-liubei-xiakou-chibi-208",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "夏口—赤壁联军活动区（示意）",
        "sourceName": "Liu Bei forces",
        "polityRole": "allied-operation-force",
        "geometry": union_locality_envelopes(
            (114.80, 30.40, 55),  # 夏口、樊口一带
            (113.90, 29.70, 48),  # 赤壁方向
        ),
        "historicalBasis": "《三国志·周瑜传》记刘备为曹操所破后进住夏口，孙权遣周瑜、程普与刘备并力逆曹操，遇于赤壁。本图表示刘备军在联军形成时的驻军与行动范围，不将其误绘为已拥有稳定的荆州疆界。",
        "geometryBasis": "documented-locality-allied-operation-envelope-union",
    }],
    "researched-342-209-liubei-jingnan": [{
        "id": "curated-liubei-jingnan-gongan-209",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "公安与荆南四郡主要控制区（示意）",
        "sourceName": "Liu Bei Jingnan control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (112.23, 30.06, 64),  # 公安
            (111.69, 29.05, 72),  # 武陵
            (112.94, 28.23, 72),  # 长沙
            (111.61, 26.42, 68),  # 零陵
            (113.02, 25.80, 66),  # 桂阳
        ),
        "historicalBasis": "《三国志·先主传》记赤壁后刘备表刘琦为荆州刺史、南征武陵、长沙、桂阳、零陵四郡，刘琦卒后群下推刘备为荆州牧，治公安。该层以公安和四郡治中心的局部包络表示其已形成的持续控制区，不把它伪作精确州郡界。",
        "geometryBasis": "documented-locality-and-commandery-centre-control-envelope-union",
    }],
    "researched-053-210": [{
        "id": "curated-liubei-jingnan-gongan-210",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "公安与荆南四郡主要控制区（示意）",
        "sourceName": "Liu Bei Jingnan control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (112.23, 30.06, 64), (111.69, 29.05, 72), (112.94, 28.23, 72),
            (111.61, 26.42, 68), (113.02, 25.80, 66),
        ),
        "historicalBasis": "至建安十五年（210年），刘备以公安为治所、据荆南的政治格局已形成；即使《伤寒杂病论》事件不以刘备为直接主体，同年全局地图也必须显示这个持续存在的区域政权。",
        "geometryBasis": "documented-locality-and-commandery-centre-control-envelope-union",
    }],
    "researched-343-214-liubei-yizhou": [{
        "id": "curated-liubei-yizhou-jingnan-214",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "益州核心与荆南主要控制区（示意）",
        "sourceName": "Liu Bei Yizhou and Jingnan control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (104.06, 30.67, 105),  # 成都
            (105.84, 32.43, 86),   # 梓潼、剑阁方向，不越入汉中
            (106.55, 29.56, 90),   # 巴郡、江州
            (112.23, 30.06, 62), (111.69, 29.05, 66), (112.94, 28.23, 66),
            (111.61, 26.42, 62), (113.02, 25.80, 60),
        ),
        "historicalBasis": "建安十九年（214年）刘璋降，刘备据益州；此时其仍握有荆南。图层以成都、巴郡、梓潼等益州核心和荆南主要郡治表示控制区，并明确不将当时尚未取得的汉中预画为刘备疆域。",
        "geometryBasis": "documented-locality-and-commandery-centre-yizhou-jingnan-control-envelope-union",
    }, {
        "id": "curated-liuzhang-chengdu-surrender-214",
        "polityId": "yizhou_liu_zhang_regime",
        "nameZh": "刘璋益州政权",
        "nameEn": "Liu Zhang's Yizhou regime",
        "representationLabelZh": "成都降附与益州政权交接区（示意）",
        "sourceName": "Liu Zhang's Yizhou court",
        "polityRole": "surrendering-regional-court",
        "geometry": union_locality_envelopes((104.06, 30.67, 42)),
        "historicalBasis": "214年刘备围成都，刘璋出降。政权已在事件时点结束，故只以成都及近畿的政权交接核心表示刘璋益州政权，不与刘备接收后的益州控制区重复画成两套完整疆界。",
        "geometryBasis": "documented-surrender-capital-locality-envelope",
    }],
    "researched-344-215-xiang-river": [{
        "id": "curated-liubei-yizhou-west-jingzhou-215",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "益州与湘水划界后荆州西部控制区（示意）",
        "sourceName": "Liu Bei Yizhou and western Jingzhou control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (104.06, 30.67, 105), (105.84, 32.43, 86), (106.55, 29.56, 90),
            (112.18, 30.35, 64),  # 南郡、江陵
            (111.69, 29.05, 66),  # 武陵
            (111.61, 26.42, 62),  # 零陵
        ),
        "historicalBasis": "建安二十年（215年）孙刘以湘水为界，江夏、长沙、桂阳归孙权，南郡、零陵、武陵等归刘备；图层据此从214年的荆南范围中撤出长沙、桂阳，并保留益州与荆州西部。",
        "geometryBasis": "documented-locality-and-commandery-centre-yizhou-post-xiang-river-jingzhou-envelope-union",
    }],
    "researched-054-217": [{
        "id": "curated-liubei-yizhou-west-jingzhou-217",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "益州与荆州西部主要控制区（示意）",
        "sourceName": "Liu Bei Yizhou and western Jingzhou control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (104.06, 30.67, 105), (105.84, 32.43, 86), (106.55, 29.56, 90),
            (112.18, 30.35, 64), (111.69, 29.05, 66), (111.61, 26.42, 62),
        ),
        "historicalBasis": "217年刘备进军汉中时，已据益州并保有湘水划界后的荆州西部；汉中仍是进攻目标而非既有领土，因此本层只表示既有控制区，不提前纳入汉中。",
        "geometryBasis": "documented-locality-and-commandery-centre-yizhou-post-xiang-river-jingzhou-envelope-union",
    }, {
        "id": "curated-liubei-hanzhong-campaign-217",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力（汉中进军）",
        "nameEn": "Liu Bei forces (Hanzhong campaign)",
        "polityDisplayNameZh": "刘备势力",
        "representationLabelZh": "进军汉中的作战行动区（示意）",
        "sourceName": "Liu Bei Hanzhong campaign",
        "polityRole": "advancing-military-force",
        "geometry": union_locality_envelopes(
            (106.55, 32.90, 46),  # 阳平关方向
            (106.27, 32.31, 42),  # 定军山方向
        ),
        "historicalBasis": "建安二十二年刘备自益州北进汉中，汉中当时仍由曹操势力控制。该层只标示阳平关—定军山方向的作战行动区，和刘备既有益州控制区分开；它不是汉中已经归属刘备的疆域声明。",
        "geometryBasis": "documented-hanzhong-campaign-locality-envelope-union",
    }],
    "researched-345-219-hanzhong": [{
        "id": "curated-liubei-yizhou-hanzhong-jingzhou-219",
        "polityId": "liubei_regime",
        "nameZh": "刘备势力",
        "nameEn": "Liu Bei forces",
        "representationLabelZh": "益州、汉中与荆州西部主要控制区（示意）",
        "sourceName": "Liu Bei Yizhou Hanzhong and western Jingzhou control",
        "polityRole": "regional-control-regime",
        "geometry": union_locality_envelopes(
            (104.06, 30.67, 105), (105.84, 32.43, 86), (106.55, 29.56, 90),
            (107.02, 33.07, 82),  # 汉中
            (106.27, 32.31, 66),  # 定军山方向
            (112.18, 30.35, 64), (111.69, 29.05, 66), (111.61, 26.42, 62),
        ),
        "historicalBasis": "219年定军山后刘备夺取汉中并自称汉中王。图层在既有益州、荆州西部控制区之外，新增汉中核心；它不以战役路线替代已取得的汉中控制。",
        "geometryBasis": "documented-locality-and-commandery-centre-yizhou-hanzhong-post-xiang-river-jingzhou-envelope-union",
    }],
}


def actor_feature(spec: dict[str, Any], year: int) -> dict[str, Any]:
    feature = {
        "type": "Feature",
        "properties": {
            "id": spec["id"],
            "nameZh": spec["nameZh"],
            "nameEn": spec["nameEn"],
            # The runtime label must be identical to the canonical polity card
            # and legend label; the geometry's meaning stays in the separate
            # presentation label below.
            "polityDisplayNameZh": spec.get("polityDisplayNameZh", spec["nameZh"]),
            "representationLabelZh": spec["representationLabelZh"],
            "historicalContext": spec.get("historicalContext", "china"),
            "polityRole": spec["polityRole"],
            "source": "curated reviewed event actor overlay",
            "sourceRecordId": None,
            "sourceName": spec["sourceName"],
            "sourceWikipedia": None,
            "sourceSeshatId": None,
            "sourceMemberOf": None,
            "sourceValidFrom": year,
            "sourceValidTo": year,
            "eventYear": year,
            "temporalStatus": "curated-event-actor-overlay",
            "historicalBasis": spec["historicalBasis"],
            "labelBasis": "curated",
            "geometryBasis": spec["geometryBasis"],
            "sourceAreaKm2": None,
            # MapRegion reads this as a render rank.  A lower value keeps the
            # actor overlay in the active map list even on dense world frames.
            "renderPriority": 0,
            "renderDerivation": "curated-event-actor-overlay",
        },
        "geometry": builder.rounded_geometry(builder.clean_geometry(spec["geometry"]) or spec["geometry"]),
    }
    feature["properties"]["catalogId"] = builder.canonical_key(feature)
    return feature


def carve_actor_overlay(features: list[dict[str, Any]], overlay: dict[str, Any]) -> list[dict[str, Any]]:
    overlay_shape = shape(overlay["geometry"])
    output: list[dict[str, Any]] = []
    for original in features:
        current = deepcopy(original)
        current_shape = shape(current["geometry"])
        if current_shape.intersects(overlay_shape):
            residual = current_shape.difference(overlay_shape)
            cleaned = builder.clean_geometry(mapping(residual)) if not residual.is_empty else None
            if cleaned is None:
                continue
            current["geometry"] = builder.rounded_geometry(cleaned)
            current["properties"]["renderDerivation"] = "source-or-transition-geometry-minus-curated-actor-overlay"
        output.append(current)
    output.append(overlay)
    return output


def normalize_cao_cao_label(features: list[dict[str, Any]], year: int) -> int:
    changed = 0
    if not 196 <= year <= 220:
        return changed
    name_zh, name_en = (
        ("曹操势力", "Cao Cao forces") if year < 220 else ("曹魏", "Cao Wei")
    )
    for feature in features:
        props = feature["properties"]
        if props.get("sourceName") != "Cao Cao":
            continue
        if (
            props.get("nameZh") != name_zh
            or props.get("nameEn") != name_en
            or props.get("polityDisplayNameZh") != name_zh
        ):
            props["nameZh"] = name_zh
            props["nameEn"] = name_en
            props["polityDisplayNameZh"] = name_zh
            props["labelBasis"] = "curated"
            changed += 1
    return changed


def normalize_sun_quan_label(features: list[dict[str, Any]], year: int) -> int:
    """Keep the pre-state Sun Quan actor distinct from the later formal Wu."""
    if not 200 <= year < 222:
        return 0
    changed = 0
    for feature in features:
        props = feature["properties"]
        if props.get("sourceName") != "Eastern Wu":
            continue
        if (
            props.get("nameZh") != "孙权江东势力"
            or props.get("nameEn") != "Sun Quan's Jiangdong forces"
            or props.get("polityDisplayNameZh") != "孙权江东势力"
        ):
            props["nameZh"] = "孙权江东势力"
            props["nameEn"] = "Sun Quan's Jiangdong forces"
            props["polityDisplayNameZh"] = "孙权江东势力"
            props["labelBasis"] = "curated"
            changed += 1
    return changed


def recatalog(features: list[dict[str, Any]]) -> list[str]:
    ids: list[str] = []
    for feature in features:
        feature["properties"].pop("catalogId", None)
        feature["properties"]["catalogId"] = builder.canonical_key(feature)
        ids.append(feature["properties"]["catalogId"])
    return ids


def main() -> None:
    index = read_json(INDEX_PATH)
    compact = read_json(COMPACT_PATH)
    bindings = read_json(BINDINGS_PATH)
    actor_overlays = {frame_id: list(specs) for frame_id, specs in ACTOR_OVERLAYS.items()}
    for frame_id, specs in external_actor_overlays().items():
        actor_overlays.setdefault(frame_id, []).extend(specs)
    index_frames = {frame["id"]: frame for frame in index["frames"]}
    compact_frames = {frame["id"]: frame for frame in compact["frames"]}
    catalogue = compact.setdefault("featureCatalog", {})
    binding_rows = bindings.setdefault("bindings", [])
    managed_feature_ids = {
        spec["id"]
        for specs in actor_overlays.values()
        for spec in specs
    }
    binding_rows[:] = [
        row for row in binding_rows
        if not (row.get("frameId") in actor_overlays and row.get("featureId") in managed_feature_ids)
    ]

    changed: dict[str, dict[str, int]] = {}
    for frame_id, frame in index_frames.items():
        year = int(frame["eventYears"][0])
        overlay_specs = actor_overlays.get(frame_id, [])
        needs_overlay = bool(overlay_specs)
        needs_label_normalization = 196 <= year <= 220
        if not needs_overlay and not needs_label_normalization:
            continue
        path = FRAME_DIR / Path(frame["path"]).name
        collection = read_json(path)
        features = [
            feature for feature in collection["features"]
            if feature["properties"].get("id") not in managed_feature_ids
        ]
        normalized = normalize_cao_cao_label(features, year) + normalize_sun_quan_label(features, year)
        if needs_overlay:
            for spec in overlay_specs:
                overlay = actor_feature(spec, year)
                features = carve_actor_overlay(features, overlay)
            metadata = collection.setdefault("metadata", {})
            metadata["curatedActorOverlayDisclosureZh"] = (
                "本帧在同年来源政权底图上增加经史实说明的事件主体覆盖层；"
                "覆盖层分别表示起事核心、军政控制、联军集结或主要控制区概略，"
                "并非未经说明的精确主权边界。"
            )
            # Older source frames predate generationMode metadata.  Record
            # the augmentation explicitly; a reviewed transition frame keeps
            # both parts of its provenance rather than being mislabeled as a
            # source-exact map.
            prior_mode = frame.get("generationMode")
            if (
                isinstance(prior_mode, str) and prior_mode.startswith("historical-transition-event-frame")
            ) or frame_id == "researched-324-196-cao-control":
                frame["generationMode"] = "historical-transition-event-frame-with-curated-actor-overlay"
            else:
                frame["generationMode"] = "exact-source-year-with-curated-actor-overlay"
            metadata["generationMode"] = frame["generationMode"]

        if frame_id == "researched-324-196-cao-control":
            # Keep the transition generator, its index, and its runtime raw
            # frame on the same canonical actor name.
            basis = str(frame.get("historicalBasis", metadata.get("historicalBasis", ""))).replace("曹操集团", "曹操势力")
            frame["historicalBasis"] = basis
            collection.setdefault("metadata", {})["historicalBasis"] = basis

        validation = builder.validate_frame(features)
        if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
            raise RuntimeError(f"{frame_id} fails map validation: {validation}")
        catalogue_ids = recatalog(features)
        # The compact catalogue only stores the later, manually generated
        # transition/event frames.  Source-year frames are loaded directly
        # from the researched index at runtime, so do not invent duplicate
        # compact entries for them.  A transition frame such as 196 is kept
        # synchronized because it already belongs to that compact catalogue.
        if frame_id in compact_frames:
            old_catalogue_ids = compact_frames[frame_id].get("catalogIds", [])
            for catalog_id in old_catalogue_ids:
                catalogue.pop(catalog_id, None)
            for feature in features:
                catalogue[feature["properties"]["catalogId"]] = feature
            compact_frames[frame_id]["catalogIds"] = catalogue_ids
        collection["features"] = features
        frame["featureCount"] = len(features)
        # The researched source frames are stored as compact GeoJSON.  Keep
        # that representation so a small actor correction does not create a
        # formatting-only, multi-thousand-line diff for an otherwise unchanged
        # world layer.
        write_json(path, collection, compact=True)
        if needs_overlay:
            for spec in overlay_specs:
                binding_rows.append({"frameId": frame_id, "featureId": spec["id"], "polityId": spec["polityId"]})
        changed[frame_id] = {
            "featureCount": len(features),
            "normalizedCaoCaoLabels": normalized,
            "actorOverlay": int(needs_overlay),
        }

    write_json(INDEX_PATH, index)
    write_json(COMPACT_PATH, compact, compact=True)
    bindings["schemaVersion"] = max(int(bindings.get("schemaVersion", 1)), 3)
    bindings["presentationContract"] = {
        "mapLabelProperty": "polityDisplayNameZh",
        "canonicalFocus": "frameId + featureId -> polityId",
        "curatedActorGeometry": "documented-locality-envelope-union",
    }
    write_json(BINDINGS_PATH, bindings)
    print(json.dumps({
        "changedFrames": changed,
        "actorOverlayCount": sum(len(specs) for specs in actor_overlays.values()),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
