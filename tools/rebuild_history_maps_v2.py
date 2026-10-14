#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import shutil
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from shapely.geometry import GeometryCollection, Polygon, mapping, shape
from shapely.ops import unary_union


SCRIPT_PATH = Path(__file__).resolve()
SCRIPT_PROJECT_ROOT = SCRIPT_PATH.parents[1] if SCRIPT_PATH.parent.name == "tools" else None
PROJECT_ROOT = (
    SCRIPT_PROJECT_ROOT
    if SCRIPT_PROJECT_ROOT and (SCRIPT_PROJECT_ROOT / "app" / "src" / "main" / "assets").exists()
    else Path("/Users/suntieyang/AndroidStudioProjects/Spatial_History_App")
)
ASSETS = PROJECT_ROOT / "app" / "src" / "main" / "assets"
TOOLS = PROJECT_ROOT / "tools"
SOURCE_FRAME_DIR = ASSETS / "historical_territories_researched"
DEFAULT_STAGING = Path("/private/tmp/history_map_rebuild_v2_staging")
EPSILON = 1e-8

sys.path.insert(0, str(TOOLS))

import build_transition_event_frame as transition_builder  # noqa: E402
import map_fact_builder  # noqa: E402
import rebuild_liubei_continuity_maps  # noqa: E402
import rebuild_remaining_han_actor_maps  # noqa: E402


LEGACY_INFERENCE_STATUSES = {
    "curated-event-actor-overlay",
    "historical-envelope-derived",
    "historical-evidence-guided-inference",
}

PRESENTATION_CONTRACT = {
    "mapLabelProperty": "polityDisplayNameZh",
    "canonicalFocus": "frameId + featureId -> polityId",
    "wholeMapReconstruction": "historical-basemap-and-source-polity-boundaries",
    "regionalActorGeometry": "attested-control-or-operation-region-reconstruction",
}

SOURCE_CITATION = {
    "id": "cliopatria-v0.1.3",
    "titleZh": "Cliopatria：公元前3400年至公元2024年的世界政权地理数据库",
    "titleEn": "Cliopatria - A geospatial database of world-wide political entities from 3400BCE to 2024CE",
    "version": "v0.1.3",
    "license": "CC BY 4.0",
    "paper": "https://doi.org/10.1038/s41597-025-04516-9",
    "doi": "https://doi.org/10.5281/zenodo.14714684",
}

NAME_ALIASES: dict[str, set[str]] = {
    "sun_wu_regime": {"孙吴势力", "Sun Wu regime", "Eastern Wu"},
    "dongwu": {"东吴", "Eastern Wu"},
    "cao_cao_regime": {"曹操势力", "Cao Cao", "Cao Cao forces", "曹丕魏国政权（受禅前）"},
    "caowei": {"曹魏", "Cao Wei"},
    "liubei_regime": {
        "刘备势力",
        "Liu Bei regime",
        "Liu Bei forces",
        "刘备势力（荆南主要控制区）",
        "刘备势力（益州与荆南）",
        "刘备势力（益州与荆州西部）",
        "刘备势力（益州、汉中）",
        "刘备势力（益州、汉中与荆州西部）",
    },
    "shuhan": {"蜀汉", "Shu Han"},
    "han_kingdom": {"汉王", "汉王政权", "Han Kingdom", "Han Kingdom polity"},
    "xihan": {"西汉", "Western Han"},
    "xiyu_duhufu": {
        "西域都护府",
        "Protectorate of the Western Regions",
        "西域都护府（西汉）",
        "西域都护府（新莽名义继承）",
        "西域都护府（东汉）",
    },
    "xiongnu": {"匈奴", "Xiongnu"},
    "nanyue": {"南越", "南越国", "Nanyue"},
    "minyue": {"闽越", "閩越", "东越", "Minyue", "Minyue (Eastern Yue)"},
    "donghan": {"东汉", "Eastern Han", "Han Dynasty", "东汉（许县禅代宫廷核心）"},
    "wuzhou": {"武周", "Wu Zhou"},
    "tang": {"唐", "唐朝", "Tang Dynasty", "唐安东都护府（名义控制）", "唐熊津都督府（名义控制）"},
    "beisong": {"北宋", "Northern Song"},
    "nansong": {"南宋", "Southern Song"},
    "jindyn": {"金", "Great Jin"},
    "later_jin": {"后金", "Later Jin"},
    "qing": {"清", "清朝", "Qing Dynasty"},
    "ming": {"明", "明朝", "Ming Dynasty"},
    "yuan": {"元", "元朝", "Yuan Dynasty"},
    "mongol_empire": {"蒙古帝国", "Mongol Empire"},
    "dachanghe": {"大长和", "Dachanghe", "Nanzhao"},
    "xixia": {"西夏", "Western Xia"},
    "liao": {"辽", "契丹", "Liao Dynasty", "Khitan"},
    "silla": {"新罗", "Silla"},
    "baekje": {"百济", "Baekje"},
    "goguryeo": {"高句丽", "Goguryeo"},
    "tibetan_empire": {"吐蕃帝国", "Tibetan Empire"},
    "tuyuhun": {"吐谷浑", "Tuyuhun"},
    "former_qin": {"前秦", "Former Qin"},
    "former_yan": {"前燕", "Former Yan"},
    "former_liang": {"前凉", "Former Liang"},
    "dongjin": {"东晋", "Eastern Jin"},
    "xijin": {"西晋", "Western Jin"},
    "beiwei": {"北魏", "Northern Wei"},
    "warring_han": {"韩", "韩国", "Hán", "Han (Warring States)"},
    "warring_wei": {"魏", "魏国", "Wei", "Wei (Warring States)"},
    "warring_chu": {"楚", "楚国", "Chu", "Chu (Warring States)"},
    "warring_yan": {"燕", "燕国", "Yan", "Yan (Warring States)"},
    "warring_qi": {"齐", "齊", "齐国", "Qi", "Qi (Warring States)"},
    "warring_zhao": {"赵", "趙", "赵国", "Zhao", "Zhao (Warring States)"},
    "guanzhong_yuwen_regime": {"关中宇文泰集团", "关中集团", "Yuwen Tai's Guanzhong Regime"},
}

EARLY_QIN_HAN_CHINA_SOURCE_NAMES = set(transition_builder.EARLY_QIN_HAN_CHINA_SOURCE_NAMES)

CARRYOVER_FEATURES = {
    "researched-342-209-liubei-jingnan": [
        {
            "sourceFrameId": "researched-468-210-liubei-jingnan",
            "sourceFeatureId": "inferred-liubei-jingnan-210",
            "featureId": "inferred-liubei-jingnan-209",
            "ruleId": "liubei-jingnan-control-209",
            "basisZh": "209年刘备收取荆南四郡、治公安后已形成公安—荆南主要控制区；用已审校210年荆南推断层回填209年后相位，表示赤壁后形成的持续控制基础，非精确行政疆界。",
        },
        {
            "sourceFrameId": "researched-468-210-liubei-jingnan",
            "sourceFeatureId": "cliopatria-1547",
            "featureId": "state-sunwu-nanjun-209",
            "nameZh": "孙权势力（江东与南郡增量）",
            "nameEn": "Sun Quan regime with Nanjun gain",
            "ruleId": "sunwu-nanjun-after-redcliffs-209",
            "basisZh": "赤壁战后周瑜攻江陵并取得南郡方向立足点；用相邻210年孙权势力来源面回填209年后相位，表达孙权集团在长江中游的实际控制增量。",
        },
    ],
    "researched-535-211-tongpass": [
        {
            "sourceFrameId": "researched-468-210-liubei-jingnan",
            "sourceFeatureId": "inferred-liubei-jingnan-210",
            "featureId": "inferred-liubei-jingnan-211",
            "ruleId": "liubei-jingnan-control-209",
            "basisZh": "211年潼关之战未改变刘备在公安与荆南的持续控制区；该主体依据 territorial_presence_periods 的209—214年连续存在合同在本事件全图中保留。",
        }
    ]
}

HETAO_AOI = Polygon([
    (105.0, 40.6), (106.2, 41.4), (109.2, 41.5), (112.0, 40.6),
    (112.4, 38.8), (111.2, 37.6), (108.8, 37.2), (106.0, 37.6),
    (104.6, 38.9), (105.0, 40.6),
])

HEXI_CORRIDOR_AOI = Polygon([
    (90.0, 42.5), (96.0, 43.2), (101.0, 42.0), (105.8, 40.0),
    (107.0, 37.5), (105.0, 35.0), (101.0, 34.4), (98.0, 36.0),
    (93.0, 37.0), (90.0, 39.0), (90.0, 42.5),
])

LINGNAN_AOI = Polygon([
    (106.8, 31.0), (111.0, 31.0), (116.5, 30.4), (116.5, 21.0),
    (113.0, 20.7), (109.0, 21.2), (107.2, 23.5), (106.8, 31.0),
])

WESTERN_REGIONS_AOI = Polygon([
    (72.0, 35.5), (96.0, 35.5), (96.0, 43.5), (72.0, 43.5), (72.0, 35.5),
])

WESTERN_REGIONS_CORE_AOI = Polygon([
    (72.0, 35.5), (94.2, 35.5), (94.2, 43.5), (72.0, 43.5), (72.0, 35.5),
])

JINGZHOU_TRANSFER_AOI = Polygon([
    (107.2, 25.2), (113.1, 25.2), (113.1, 31.2), (107.2, 31.2), (107.2, 25.2),
])

CHENGJIA_SHU_AOI = Polygon([
    (102.0, 27.3), (108.8, 27.3), (109.3, 32.9), (106.5, 34.0),
    (102.2, 33.1), (100.7, 30.2), (102.0, 27.3),
])

CHENG_HAN_CORE_AOI = Polygon([
    (102.0, 27.6), (108.5, 27.6), (108.7, 32.8), (106.2, 33.8),
    (102.5, 32.7), (101.0, 29.6), (102.0, 27.6),
])

CHANGAN_TRANSFER_AOI = Polygon([
    (106.6, 33.6), (110.8, 33.6), (111.2, 35.7), (108.6, 36.2),
    (106.3, 35.1), (106.6, 33.6),
])

HANZHONG_TRANSFER_AOI = Polygon([
    (105.0, 31.6), (108.8, 31.6), (109.2, 34.0), (107.4, 34.6),
    (105.1, 33.7), (105.0, 31.6),
])

JURCHEN_LIAO_SOURCE_AOI = Polygon([
    (124.0, 42.0), (129.0, 42.0), (129.0, 45.2), (126.4, 46.1),
    (123.6, 44.8), (124.0, 42.0),
])

ZHONGDU_TRANSFER_AOI = Polygon([
    (112.5, 36.0), (121.5, 36.0), (122.0, 41.7), (117.3, 42.2),
    (113.5, 40.3), (112.5, 36.0),
])

NANSONG_POST_JINGKANG_AOI = Polygon([
    (103.5, 20.0), (123.5, 20.0), (123.5, 33.5), (118.0, 33.7),
    (112.0, 32.5), (107.0, 31.5), (103.5, 29.5), (103.5, 20.0),
])

NANSONG_POST_LINAN_REMNANT_AOI = Polygon([
    (111.0, 20.0), (122.5, 20.0), (122.5, 27.8), (119.8, 28.4),
    (116.0, 27.3), (112.5, 25.2), (111.0, 20.0),
])

BEIJING_FALL_DASHUN_AOI = Polygon([
    (110.0, 34.0), (119.5, 34.0), (120.0, 41.0), (115.5, 41.6),
    (111.2, 39.0), (110.0, 34.0),
])

YANGZHOU_NANJING_AOI = Polygon([
    (116.0, 29.6), (122.2, 29.6), (122.2, 33.8), (118.8, 34.4),
    (116.0, 32.2), (116.0, 29.6),
])

HONG_KONG_TRANSFER_AOI = Polygon([
    (113.95, 22.10), (114.35, 22.10), (114.35, 22.38), (113.95, 22.38), (113.95, 22.10),
])

STATE_CHAIN_RULES = [
    {
        "id": "lingnan-after-214",
        "polityId": "qin",
        "type": "source-increment-transfer",
        "basisZh": "前214年秦置南海、桂林、象郡后，岭南郡县建置已经形成；Cliopatria 秦源行到前210年才扩入岭南，本规则只从前210年秦源行相对前214年前秦源行的岭南增量中抽取来源几何，回推到前214至前212帧，避免南征百越事件后地图仍无岭南变化。",
        "clipAreaZh": "岭南三郡审校裁剪区，仅用于抽取秦源行增量，不作为输出疆界。",
        "confidence": "medium",
    },
    {
        "id": "minyue-continuity--202--110",
        "polityId": "minyue",
        "type": "presence-split-and-continuity",
        "basisZh": "闽越（东越）自汉初受封后持续存在至前110年汉平东越；Cliopatria 在前170至前127之间有来源行空档，不能据此让闽越在前154等帧消失。使用相邻的前126至前111年闽越来源几何回填，并以高优先级从同源南越泛化面中切出，保持东南沿海政权连续。",
        "sourceComponents": ["Cliopatria Minyue row -126..-111", "《史记·东越列传》闽越未至前110年覆亡"],
        "confidence": "medium",
    },
    {
        "id": "hetao-after-127",
        "polityId": "xihan",
        "counterPolityId": "xiongnu",
        "type": "source-increment-transfer",
        "basisZh": "前127年卫青北伐收复河南地、置朔方等经营河套；以紧邻的前126至前111年汉源几何相对前197至前127年汉源几何的河套增量，表达该战后汉匈控制线变化。",
        "clipAreaZh": "河套/河南地审校裁剪区，仅用于抽取来源增量，不作为输出疆界。",
        "confidence": "medium",
    },
    {
        "id": "hexi-after-121",
        "polityId": "xihan",
        "counterPolityId": "xiongnu",
        "type": "source-increment-transfer",
        "basisZh": "前121年霍去病河西之战后，浑邪王等降汉，西汉基本控制河西走廊并由陇右连通河西；以前110至前92年汉源几何中的河西—陇右连续增量回推到河西之战后帧，并从匈奴渲染面扣除，避免河西直到灭南越后才出现或以孤岛显示。",
        "clipAreaZh": "河西走廊及陇右连接审校裁剪区，仅用于抽取来源增量，不作为输出疆界。",
        "confidence": "medium",
    },
    {
        "id": "xiongnu-post-mobei--119",
        "polityId": "xiongnu",
        "type": "source-row-carry-back",
        "basisZh": "前119年漠北之战后，汉匈北方战略态势已明显不同；为避免前111年南越事件错误触发匈奴大幅跳变，将前110至前92年匈奴来源行作为前119以后、前111南越事前的北方状态概略。",
        "sourceComponents": ["Cliopatria Xiongnu row -110..-92"],
        "confidence": "medium",
    },
    {
        "id": "nanyue-fall-sequence--111--110",
        "polityId": "xihan",
        "predecessorPolityId": "nanyue",
        "type": "ordered-successor-union",
        "basisZh": "前111年南越覆亡后，岭南南越故地并入西汉；该相位只把战前南越几何并入前111既有汉状态，闽越仍保持独立，避免同一事件携带无关的汉源行变化。",
        "confidence": "high",
    },
    {
        "id": "minyue-fall-sequence--110",
        "polityId": "xihan",
        "predecessorPolityId": "minyue",
        "type": "ordered-successor-union",
        "basisZh": "前110年汉平闽越（东越）后，东南沿海闽越故地并入西汉；该相位承接灭南越后的状态，仅把闽越几何并入汉。",
        "confidence": "high",
    },
    {
        "id": "western-regions-protectorate-frontier--60--17",
        "polityId": "xiyu_duhufu",
        "type": "frontier-administrative-protectorate-split",
        "basisZh": "前60年西汉设西域都护，属于边疆军政经营与属国/城郭诸国关系，不等同内地郡县核心疆域；本规则把汉/新源行中的塔里木方向新增面拆为西域都护府 frontier feature，并在王莽后期失控事件中显式断开。",
        "confidence": "medium",
    },
    {
        "id": "western-regions-protectorate-restored-92",
        "polityId": "xiyu_duhufu",
        "type": "frontier-administrative-protectorate-split",
        "basisZh": "班超经营西域至东汉和帝时恢复西域都护；92年前后来源行的西域扩展只作为边疆都护/军政经营层显示，不并入东汉核心郡县疆域。",
        "confidence": "medium",
    },
    {
        "id": "eastern-han-western-regions-suppressed-before-73",
        "polityId": "donghan",
        "type": "frontier-source-row-suppression",
        "basisZh": "东汉建立至班超经营西域前，不能把来源行中西域方向的泛化面当作东汉核心郡县疆域；73年前的东汉核心图层扣除西域 frontier 区，待班超经营西域事件再恢复为都护府层。",
        "confidence": "medium",
    },
    {
        "id": "eastern-han-western-regions-suppressed-after-107",
        "polityId": "donghan",
        "type": "frontier-source-row-suppression",
        "basisZh": "东汉西域经营在107年后反复中断，汉末地方割据帧不能继续把来源行中的塔里木方向泛化面当作东汉核心疆域；此规则从190—220年前后的东汉核心面扣除西域 frontier 区。",
        "confidence": "medium",
    },
    {
        "id": "cao-wei-western-frontier-not-core-225",
        "polityId": "caowei",
        "type": "frontier-core-split",
        "basisZh": "三国曹魏核心疆域不应把 Cliopatria 西域都护府来源面整体并为内地核心；225年以后西域方向若显示，也必须是边疆名义/军政经营层而非曹魏核心 sovereign 面。",
        "confidence": "medium",
    },
    {
        "id": "guanzhong-yuwen-transition-534-535",
        "polityId": "guanzhong_yuwen_regime",
        "successorPolityId": "xiwei",
        "type": "adjacent-successor-source-row-carry-back",
        "basisZh": "534年孝武帝西奔关中后，宇文泰实际控制长安与关中军政；535年元宝炬即位后西魏正式成立。用535年西魏相邻来源几何回推为534年关中宇文泰集团过渡状态，不提前标作西魏。",
        "confidence": "medium",
    },
    {
        "id": "dachanghe-continuity-902-928",
        "polityId": "dachanghe",
        "type": "source-row-rename-and-continuity",
        "basisZh": "902年郑买嗣取代南诏后建立大长和；Cliopatria 的 Nanzhao 来源行在902年后仍延续到910年，且911—928年若缺同年行，需以相邻来源几何显示大长和连续存在，不能在五代事件前后断档或标回南诏。",
        "confidence": "medium",
    },
    {
        "id": "stable-continues-polity-through-event",
        "type": "declared-continuity-stabilization",
        "basisZh": "before/after 合同中声明 continues 的政权，若不是 allowedConcurrentChanges，事件帧不应携带来源行中的无关大幅跳变；当差集超过阈值时以后图承接事件前几何，并在 feature 中披露。",
        "confidence": "medium",
    },
    {
        "id": "qin-zhao-successor-allocation--228",
        "polityId": "qin",
        "predecessorPolityId": "warring_zhao",
        "type": "ordered-successor-allocation",
        "basisZh": "前228年秦灭赵后，赵嘉仅据代地残余，赵国主体区域应由秦承接；本规则保留已审校代地推断区，并把赵国前态剩余几何分配给秦，避免代国错误覆盖全部赵地。",
        "confidence": "medium",
    },
    {
        "id": "chengjia-shu-continuity-25-36",
        "polityId": "chengjia",
        "successorPolityId": "donghan",
        "type": "adjacent-source-row-carry-back-and-successor-transfer",
        "basisZh": "公孙述成家政权自25年据蜀至36年被东汉所灭；Cliopatria 没有成家行，故以成汉306年蜀地来源面经巴蜀 AOI 裁剪回推为成家主要控制区，并从25年前图东汉面扣除，36年后由东汉承接。",
        "confidence": "medium",
    },
    {
        "id": "cheng-han-founding-304",
        "polityId": "cheng_han",
        "predecessorPolityId": "xijin",
        "type": "adjacent-source-row-carry-back",
        "basisZh": "304年李雄攻取成都并称成都王，成汉政权在蜀地形成；Cliopatria 首个成汉行始于306年，本规则以相邻来源面经巴蜀核心 AOI 裁剪回推到304年，并从西晋后图扣除。",
        "confidence": "medium",
    },
    {
        "id": "hanzhao-changan-transfer-316",
        "polityId": "han_zhao",
        "predecessorPolityId": "xijin",
        "type": "regional-control-transfer",
        "basisZh": "316年汉赵攻陷长安并俘晋愍帝；西晋旧地并非整体归汉赵，但关中长安核心区应作为汉赵事件后新增控制区显示。",
        "confidence": "medium",
    },
    {
        "id": "liubei-jingnan-control-209",
        "polityId": "liubei_regime",
        "type": "reviewed-adjacent-event-frame-carry-back",
        "basisZh": "赤壁战后刘备收取荆南四郡并治公安，209年后相位应出现刘备公安—荆南主要控制区；Cliopatria 无209年刘备同名多边形，故使用已审校210年荆南推断层回填209年后图，并披露为非精确国界。",
        "confidence": "medium",
    },
    {
        "id": "sunwu-nanjun-after-redcliffs-209",
        "polityId": "sun_wu_regime",
        "predecessorPolityId": "cao_cao_regime",
        "type": "adjacent-source-row-carry-back",
        "basisZh": "赤壁战后孙权集团保全江东并经周瑜攻取江陵、取得南郡方向据点；209年后相位使用相邻210年孙权势力来源面体现较208年前态的中游增量。",
        "confidence": "medium",
    },
    {
        "id": "hanzhong-transfer-219",
        "polityId": "liubei_regime",
        "predecessorPolityId": "cao_cao_regime",
        "type": "regional-control-transfer",
        "basisZh": "219年刘备夺取汉中并自称汉中王；本规则从曹操集团前态汉中 AOI 抽取局部区域并入刘备势力，避免刘备后图面积不变。",
        "confidence": "medium",
    },
    {
        "id": "wanyan-jurchen-inside-liao-1114",
        "polityId": "wanyan_jurchen_regime",
        "predecessorPolityId": "liao",
        "type": "regional-control-transfer",
        "basisZh": "1114年完颜部起兵取宁江州，女真初创控制区必须从辽的东北源面内抽取并从辽扣除，避免只出现 overlay 而辽疆域不变。",
        "confidence": "medium",
    },
    {
        "id": "jingkang-southern-song-successor-1127",
        "polityId": "nansong",
        "predecessorPolityId": "beisong",
        "type": "adjacent-source-row-carry-back",
        "basisZh": "1127年北宋覆亡后赵构在南方建立南宋；Cliopatria 1126-1138 的宋行仍近似北宋全域，故用1139年后的南宋稳定来源面回推为靖康后南宋状态。",
        "confidence": "medium",
    },
    {
        "id": "zhongdu-transfer-1215",
        "polityId": "mongol_empire",
        "predecessorPolityId": "jindyn",
        "type": "adjacent-source-increment-transfer",
        "basisZh": "1215年蒙古攻破中都，金失去华北关键区域；Cliopatria 1206-1215 行不会在1215内部变化，故用1216年蒙古相邻来源增量经华北 AOI 和金前态裁剪，表达中都陷落后的局部转移。",
        "confidence": "medium",
    },
    {
        "id": "linan-fall-1276",
        "polityId": "yuan",
        "predecessorPolityId": "nansong",
        "type": "regional-control-transfer",
        "basisZh": "1276年元军攻占临安，南宋中央瓦解但闽粤沿海残余延续至1279年；本规则恢复临安前南宋来源面，并在后图仅保留东南沿海残余，把江南核心转入元。",
        "confidence": "medium",
    },
    {
        "id": "beijing-fall-dashun-1644",
        "polityId": "dashun",
        "predecessorPolityId": "ming",
        "type": "regional-control-transfer",
        "basisZh": "1644年大顺入北京、明中央覆亡；本事件后图不提前加入弘光南明，只把明前态中京师和华北核心局部转入大顺。",
        "confidence": "medium",
    },
    {
        "id": "yangzhou-nanming-loss-1645",
        "polityId": "qing",
        "predecessorPolityId": "nanming",
        "type": "regional-control-transfer",
        "basisZh": "1645年清军南下、扬州和南京相继失守，南明弘光政权丧失江北与江南核心；本规则从南明前态中扣除江淮—南京 AOI 并并入清。",
        "confidence": "medium",
    },
    {
        "id": "nanjing-treaty-hong-kong-1842",
        "polityId": "british_empire",
        "predecessorPolityId": "qing",
        "type": "local-treaty-transfer",
        "basisZh": "1842年《南京条约》割让香港岛；本规则只在珠江口香港 AOI 内表达清英局部主权转移，避免用英国全球来源行面积波动代表该条约。",
        "confidence": "medium",
    },
    {
        "id": "state-assertion-derived-frame-repair",
        "type": "generic-state-assertion-derivation",
        "basisZh": "对已经写入事件 stateAssertions 的 before/after 帧执行通用几何合同：continues 不得单侧缺失，ceases 后图不得保留灭亡主体，有继承阈值时用前态未承接几何生成披露的 successor 派生层；该规则只服务合同验证，不替代需要单独审校的专门状态链规则。",
        "confidence": "medium",
    },
    {
        "id": "jingzhou-fall-219",
        "polityId": "sun_wu_regime",
        "predecessorPolityId": "liubei_regime",
        "type": "ordered-regional-control-transfer",
        "basisZh": "219年吕蒙袭取荆州、关羽败亡后，刘备势力失去荆州西部，孙吴取得该区域；刘备后图应由战前刘备控制区扣除荆州转移区得到，不得因套用224年蜀汉来源行而变大。",
        "confidence": "medium",
    },
    {
        "id": "xijin-after-wu-280",
        "polityId": "xijin",
        "predecessorPolityId": "dongwu",
        "type": "ordered-successor-union",
        "basisZh": "280年晋军攻入建业、孙皓出降，东吴覆亡；后图应把战前东吴来源几何并入西晋，并移除东吴，而不是等待291年来源行才完成统一。",
        "confidence": "high",
    },
]

STATE_RULE_BY_ID = {rule["id"]: rule for rule in STATE_CHAIN_RULES}

STATE_ASSERTIONS_BY_EVENT: dict[str, dict[str, Any]] = {
    "event_qin_lingnan_commanderies": {
        "stateAssertions": [
            {
                "polityId": "qin",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "前214年设置南海、桂林、象郡，秦在岭南形成稳定郡县建置；百越并非单一可直接承接的政权，故只断言秦的可证实扩大。",
            }
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_011": {
        "stateAssertions": [
            {
                "polityId": "xihan",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "前127年卫青收复河南地并置朔方等郡，西汉在河套方向形成持续控制增量。",
            },
            {
                "polityId": "xiongnu",
                "change": "loses-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "河套/河南地由匈奴控制转入汉朝经营，匈奴南缘相应后退。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_012": {
        "stateAssertions": [
            {
                "polityId": "xihan",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "前121年河西之战后浑邪王降汉，西汉取得河西走廊并与陇右相接的持续控制区。",
            },
            {
                "polityId": "xiongnu",
                "change": "loses-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "河西走廊由匈奴势力范围转入汉朝控制，匈奴在该通道方向失地。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_nanyue_fall": {
        "stateAssertions": [
            {
                "polityId": "nanyue",
                "change": "ceases",
                "successorPolityIds": ["xihan"],
                "minSuccessorCoverage": 0.9,
                "basisZh": "前111年南越王国覆亡，汉置岭南诸郡，南越故地由西汉承接。",
            },
            {
                "polityId": "xihan",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "西汉在灭南越后取得岭南南越故地；该变化不应携带匈奴或闽越的无关跳变。",
            },
            {
                "polityId": "minyue",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "前111年灭南越不等于前110年平闽越；闽越在此相位仍独立存在。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_minyue_fall": {
        "stateAssertions": [
            {
                "polityId": "minyue",
                "change": "ceases",
                "successorPolityIds": ["xihan"],
                "minSuccessorCoverage": 0.85,
                "basisZh": "前110年汉平闽越/东越，闽越政权终结，其故地由西汉承接。",
            },
            {
                "polityId": "xihan",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "西汉在前110年平闽越后承接东南沿海闽越故地。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_020": {
        "stateAssertions": [
            {
                "polityId": "xihan",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "西汉本体在前60年前后持续存在；本事件的新增状态是西域都护府这一边疆军政机构。",
            },
            {
                "polityId": "xiyu_duhufu",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "前60年西汉设西域都护，形成对西域城郭诸国的制度化军政经营；地图以 frontier/protectorate 层表示，不并入核心郡县疆域。",
            },
        ],
        "allowedConcurrentChanges": ["xiongnu"],
        "sameYearCompanionEventIds": [],
    },
    "event_xihan_022": {
        "stateAssertions": [
            {
                "polityId": "xihan",
                "change": "ceases",
                "successorPolityIds": ["xin"],
                "minSuccessorCoverage": 0.8,
                "basisZh": "公元9年王莽受禅建新，西汉皇统终结，新朝承接其内地行政空间。",
            },
            {
                "polityId": "xin",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "新朝建立后承接西汉内地行政空间。",
            },
            {
                "polityId": "xiyu_duhufu",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "王莽建新之初仍名义承接西域都护体系；后续失控另由新莽时期状态事件说明。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xin_002": {
        "territoryChangeMode": "requires-before-after",
        "territoryBasisZh": "王莽改制期间，中原内政剧烈动荡并导致西域经营断裂；用9年新朝建国后与17年新莽后期两图表达西域都护府失控，而不是让17年西域无事件消失。",
        "mapViews": {
            "default": {
                "id": "event_xin_002-after",
                "label": "新莽后期西域失控后",
                "year": 17,
                "snapshotYear": 17,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-033-17",
                "focusPolityIds": ["xin"],
                "representedPolityIds": ["xin", "xiyu_duhufu"],
            },
            "before": {
                "id": "event_xin_002-before",
                "label": "新莽初期名义承接西域都护",
                "year": 9,
                "snapshotYear": 9,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-032-9",
                "focusPolityIds": ["xin", "xiyu_duhufu"],
                "representedPolityIds": ["xin", "xiyu_duhufu"],
            },
            "after": {
                "id": "event_xin_002-after",
                "label": "新莽后期西域失控后",
                "year": 17,
                "snapshotYear": 17,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-033-17",
                "focusPolityIds": ["xin"],
                "representedPolityIds": ["xin", "xiyu_duhufu"],
            },
        },
        "stateAssertions": [
            {
                "polityId": "xin",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "新朝在9年至17年间仍作为中原政权延续，但边疆经营能力显著削弱。",
            },
            {
                "polityId": "xiyu_duhufu",
                "change": "ceases",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "王莽时期西域诸国与新朝关系恶化、都护体系失控；17年图不再显示西域都护府，必须由本状态合同解释。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_donghan_005": {
        "territoryChangeMode": "requires-before-after",
        "territoryBasisZh": "班超经营西域是73年至102年的持续恢复过程；以前期经营状态与92年恢复西域都护后的状态对照，避免92年西域扩张无事件解释。",
        "mapViews": {
            "default": {
                "id": "event_donghan_005-after",
                "label": "班超经营西域后",
                "year": 92,
                "snapshotYear": 92,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-041-92",
                "focusPolityIds": ["donghan", "xiyu_duhufu"],
                "representedPolityIds": ["donghan", "xiyu_duhufu"],
            },
            "before": {
                "id": "event_donghan_005-before",
                "label": "班超经营西域前期",
                "year": 73,
                "snapshotYear": 73,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-038-73",
                "focusPolityIds": ["donghan", "xiyu_duhufu"],
                "representedPolityIds": ["donghan", "xiyu_duhufu"],
            },
            "after": {
                "id": "event_donghan_005-after",
                "label": "班超经营西域后",
                "year": 92,
                "snapshotYear": 92,
                "snapshotSequenceInYear": 0,
                "frameId": "researched-041-92",
                "focusPolityIds": ["donghan", "xiyu_duhufu"],
                "representedPolityIds": ["donghan", "xiyu_duhufu"],
            },
        },
        "stateAssertions": [
            {
                "polityId": "donghan",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "东汉本体在班超经营西域期间持续存在；西域变化以都护府 frontier 层表达。",
            },
            {
                "polityId": "xiyu_duhufu",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "班超经营西域并恢复东汉在西域的制度化军政存在；92年后图显示西域都护府 frontier 面积扩大。",
            },
        ],
        "allowedConcurrentChanges": ["xiongnu"],
        "sameYearCompanionEventIds": [],
    },
    "event_donghan_jingzhou_fall": {
        "stateAssertions": [
            {
                "polityId": "liubei_regime",
                "change": "loses-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "吕蒙袭取荆州后，刘备势力失去荆州西部，仍保有益州、汉中。",
            },
            {
                "polityId": "sun_wu_regime",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "孙吴取得原由刘备控制的荆州西部。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_donghan_021": {
        "stateAssertions": [
            {
                "polityId": "donghan",
                "change": "ceases",
                "successorPolityIds": ["caowei"],
                "minSuccessorCoverage": 0.0,
                "basisZh": "220年曹丕受禅，东汉制度性政权终结。",
            },
            {
                "polityId": "cao_cao_regime",
                "change": "ceases",
                "successorPolityIds": ["caowei"],
                "minSuccessorCoverage": 0.75,
                "basisZh": "曹操集团由曹丕建魏承接为曹魏政权。",
            },
            {
                "polityId": "caowei",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "曹魏建立并承接曹操集团主要控制区。",
            },
            {
                "polityId": "liubei_regime",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "曹丕代汉不改变刘备在益州、汉中的持续控制。",
            },
            {
                "polityId": "sun_wu_regime",
                "change": "continues",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "曹丕代汉不改变孙吴在江东及荆州西部的持续控制。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
    "event_xijin_002": {
        "stateAssertions": [
            {
                "polityId": "dongwu",
                "change": "ceases",
                "successorPolityIds": ["xijin"],
                "minSuccessorCoverage": 0.9,
                "basisZh": "280年孙皓出降、东吴覆亡，东吴故地由西晋承接。",
            },
            {
                "polityId": "xijin",
                "change": "gains-area",
                "successorPolityIds": [],
                "minSuccessorCoverage": 0.0,
                "basisZh": "西晋灭吴后统一全国，承接东吴故地。",
            },
        ],
        "allowedConcurrentChanges": [],
        "sameYearCompanionEventIds": [],
    },
}


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(
        value,
        ensure_ascii=False,
        indent=None if compact else 2,
        separators=(",", ":") if compact else None,
    )
    path.write_text(text + "\n", encoding="utf-8")


def snapshot_year(frame: dict[str, Any]) -> int:
    if isinstance(frame.get("snapshotYear"), int):
        return int(frame["snapshotYear"])
    years = frame.get("eventYears") or []
    if years and isinstance(years[0], int):
        return int(years[0])
    raise ValueError(f"frame {frame.get('id')} has no snapshot year")


def snapshot_sequence(frame: dict[str, Any]) -> int:
    sequence = frame.get("snapshotSequenceInYear", 0)
    return int(sequence) if isinstance(sequence, int) else 0


def old_collection(frame_id: str) -> dict[str, Any] | None:
    path = SOURCE_FRAME_DIR / f"{frame_id}.geojson"
    if not path.exists():
        return None
    return load_json(path)


def find_old_feature(frame_id: str, feature_id: str) -> dict[str, Any]:
    collection = old_collection(frame_id)
    if not collection:
        raise ValueError(f"missing old frame {frame_id}")
    for feature in collection.get("features", []):
        if feature.get("properties", {}).get("id") == feature_id:
            return feature
    raise ValueError(f"missing old feature {frame_id}/{feature_id}")


def disclose_label(label: Any, name: str) -> str:
    text = str(label or "").strip()
    if not text:
        text = f"{name}主要控制区"
    if "推断" not in text:
        text += "推断"
    if "非精确国界" not in text:
        text += "（非精确国界）"
    return text


def convert_legacy_inference(feature: dict[str, Any], *, frame_id: str, year: int, new_feature_id: str | None = None, basis: str | None = None) -> dict[str, Any]:
    converted = copy.deepcopy(feature)
    props = converted.setdefault("properties", {})
    name = str(props.get("polityDisplayNameZh") or props.get("nameZh") or props.get("nameEn") or props.get("id") or "历史主体")
    props["id"] = new_feature_id or str(props.get("id"))
    props["source"] = "Cliopatria + evidence-guided historical inference"
    props["sourceRecordId"] = None
    props["sourceValidFrom"] = year
    props["sourceValidTo"] = year
    props["eventYear"] = year
    props["temporalStatus"] = "historical-evidence-guided-inference"
    props["historicalContext"] = props.get("historicalContext") or "china"
    props["polityRole"] = props.get("polityRole") or "regional-control"
    props["historicalBasis"] = basis or props.get("historicalBasis") or f"{name}在{year}年事件中的主要活动或控制范围。"
    props["inferenceEvidence"] = props.get("inferenceEvidence") or [
        str(props.get("historicalBasis") or props["historicalBasis"]),
        "Cliopatria v0.1.3：事件年中国与世界政权完整图层。",
    ]
    props["inferenceMethodZh"] = props.get("inferenceMethodZh") or (
        f"以{props.get('geometryBasis') or '既有审校地理锚点'}为输入，在{year}年完整来源政局上重新执行无正面积重叠裁剪；"
        "该要素只表示事件相关的主要控制或活动范围。"
    )
    props["inferenceConfidence"] = props.get("inferenceConfidence") or "low"
    props["geographicalAnchorZh"] = props.get("geographicalAnchorZh") or str(props.get("representationLabelZh") or props.get("nameZh") or name)
    props["representationLabelZh"] = disclose_label(props.get("representationLabelZh"), name)
    props["labelBasis"] = "historical-evidence-guided-inference"
    props["geometryBasis"] = "evidence-guided-regional-control-boundary-inference"
    props["displayPriority"] = int(props.get("displayPriority") or props.get("renderPriority") or 1300)
    props["sourceComponents"] = props.get("sourceComponents") or [
        "Cliopatria v0.1.3：事件年中国与世界政权完整图层。",
        f"{frame_id}/{feature.get('properties', {}).get('id')} 的已审校事件地理锚点；本轮不将其声明为精确国界。",
    ]
    props.pop("renderDerivation", None)
    return converted


def legacy_inference_features(frame_id: str, year: int) -> list[dict[str, Any]]:
    collection = old_collection(frame_id)
    if not collection:
        return []
    output: list[dict[str, Any]] = []
    for feature in collection.get("features", []):
        props = feature.get("properties", {})
        if props.get("temporalStatus") in LEGACY_INFERENCE_STATUSES:
            output.append(convert_legacy_inference(feature, frame_id=frame_id, year=year))
    return output


def carryover_features(frame_id: str, year: int) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for spec in CARRYOVER_FEATURES.get(frame_id, []):
        feature = find_old_feature(spec["sourceFrameId"], spec["sourceFeatureId"])
        converted = convert_legacy_inference(
            feature,
            frame_id=frame_id,
            year=year,
            new_feature_id=spec["featureId"],
            basis=spec["basisZh"],
        )
        props = converted.setdefault("properties", {})
        for key in ("nameZh", "nameEn", "polityDisplayNameZh", "representationLabelZh", "polityRole"):
            if spec.get(key):
                props[key] = spec[key]
        if spec.get("displayPriority"):
            props["displayPriority"] = int(spec["displayPriority"])
        output.append(converted)
        if spec.get("ruleId"):
            add_state_rule_id(output[-1], str(spec["ruleId"]))
    return output


def build_specs() -> dict[str, dict[str, Any]]:
    specs = {spec["frameId"]: spec for spec in load_json(TOOLS / "transition_frame_specs.json")}
    for spec in rebuild_liubei_continuity_maps.frame_specifications():
        specs[spec["frameId"]] = spec
    for spec in rebuild_remaining_han_actor_maps.specs():
        specs[spec["frameId"]] = spec
    return specs


def clean_rendered_features(features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    for feature in features:
        props = feature.setdefault("properties", {})
        props.pop("displayPriority", None)
        visible_name = str(props.get("polityDisplayNameZh") or props.get("nameZh") or props.get("nameEn") or props.get("id") or "历史主体")
        if not has_cjk(props.get("nameZh")) and has_cjk(visible_name):
            props["nameZh"] = visible_name
        if props.get("polityDisplayNameZh") and not has_cjk(props.get("polityDisplayNameZh")) and has_cjk(props.get("nameZh")):
            props.pop("polityDisplayNameZh", None)
        props["catalogId"] = map_fact_builder.canonical_key(feature)
    return features


def has_cjk(value: Any) -> bool:
    return any("\u3400" <= character <= "\u9fff" for character in str(value or ""))


def chinese_label_errors(frame_docs: dict[str, dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for frame_id, doc in frame_docs.items():
        for feature in doc.get("features", []):
            props = feature.get("properties", {})
            name_zh = props.get("nameZh")
            display_zh = props.get("polityDisplayNameZh") or name_zh
            if not has_cjk(name_zh) or not has_cjk(display_zh):
                errors.append(
                    f"{frame_id}/{props.get('id')}: non-Chinese display label "
                    f"nameZh={name_zh!r}, polityDisplayNameZh={display_zh!r}, sourceName={props.get('sourceName')!r}"
                )
    return errors


def intermediate_validation(frame_id: str, features: list[dict[str, Any]]) -> dict[str, int]:
    """Cheap generation-time sanity check; strict topology is audited after output."""
    feature_ids: set[str] = set()
    duplicate_ids = 0
    missing_geometry = 0
    display_names: defaultdict[str, int] = defaultdict(int)
    for feature in features:
        props = feature.get("properties", {})
        feature_id = str(props.get("id") or "")
        if not feature_id or feature_id in feature_ids:
            duplicate_ids += 1
        feature_ids.add(feature_id)
        if not feature.get("geometry"):
            missing_geometry += 1
        display_names[str(props.get("nameZh") or "")] += 1
    duplicate_names = sum(count - 1 for count in display_names.values() if count > 1)
    if duplicate_ids or missing_geometry:
        raise RuntimeError(f"{frame_id} failed intermediate sanity check: duplicateIds={duplicate_ids}, missingGeometry={missing_geometry}")
    return {
        "featureCount": len(features),
        "invalidGeometryCount": 0,
        "overlapPairCount": 0,
        "duplicateDisplayNameCount": duplicate_names,
    }


def build_exact_features_cached(
    year: int,
    source: list[dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    raw = map_fact_builder.china_features(year, source, rows_by_name, zh_cache) + map_fact_builder.world_features(year, source, zh_cache)
    features, _ = map_fact_builder.enforce_non_overlap(raw)
    validation = intermediate_validation(f"exact-source-{year}", features)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"exact source frame {year} failed validation: {validation}")
    return clean_rendered_features(features)


def with_render_priorities(features: list[dict[str, Any]]) -> list[dict[str, Any]]:
    prioritized = []
    for feature in features:
        item = copy.deepcopy(feature)
        props = item.setdefault("properties", {})
        if "displayPriority" not in props:
            if props.get("historicalContext") == "china":
                props["displayPriority"] = 1000
            elif props.get("sourceMemberOf"):
                props["displayPriority"] = 80
            else:
                props["displayPriority"] = 100
        prioritized.append(item)
    return prioritized


def normalize_generated_features(features: list[dict[str, Any]], year: int) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for feature in features:
        item = copy.deepcopy(feature)
        props = item.setdefault("properties", {})
        source_name = props.get("sourceName")
        member_of = str(props.get("sourceMemberOf") or "")
        if source_name in EARLY_QIN_HAN_CHINA_SOURCE_NAMES or "Eighteen Kingdoms" in member_of:
            props["historicalContext"] = "china"
            props["displayPriority"] = max(int(props.get("displayPriority") or 0), 900)
        start, end = props.get("sourceValidFrom"), props.get("sourceValidTo")
        if props.get("temporalStatus") == "exact-source-range" and isinstance(start, int) and isinstance(end, int) and not (start <= year <= end):
            props["temporalStatus"] = "historical-transition-generalization"
            props["geometryBasis"] = props.get("geometryBasis") or f"source-adjacent-row-{start}-{end}"
            if props.get("historicalBasis") == "Cliopatria row validity range":
                props["historicalBasis"] = f"Cliopatria adjacent source row {start}..{end} generalized for {year} transition frame"
        output.append(item)
    return output


def build_frame_features(
    frame: dict[str, Any],
    specs: dict[str, dict[str, Any]],
    exact_cache: dict[int, list[dict[str, Any]]],
    source: list[dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> tuple[list[dict[str, Any]], str, str]:
    frame_id = frame["id"]
    year = snapshot_year(frame)
    if frame_id in specs:
        features, _, validation = transition_builder.build(specs[frame_id])
        additions = carryover_features(frame_id, year) + legacy_inference_features(frame_id, year)
        if additions:
            existing_ids = {feature["properties"]["id"] for feature in features}
            raw = with_render_priorities(features) + dedupe_new_features(additions, existing_ids)
            features, _ = map_fact_builder.enforce_non_overlap(raw)
        features = normalize_generated_features(features, year)
        features = apply_political_state_chain_rules(features, frame_id=frame_id, year=year, rows_by_name=rows_by_name, zh_cache=zh_cache)
        validation = intermediate_validation(frame_id, features)
        mode = "historical-transition-event-frame"
        basis = specs[frame_id].get("historicalBasis", "")
    else:
        if year not in exact_cache:
            exact_cache[year] = build_exact_features_cached(year, source, rows_by_name, zh_cache)
        features = copy.deepcopy(exact_cache[year])
        additions = carryover_features(frame_id, year) + legacy_inference_features(frame_id, year)
        if additions:
            existing_ids = {feature["properties"]["id"] for feature in features}
            raw = with_render_priorities(features) + dedupe_new_features(additions, existing_ids)
            features, _ = map_fact_builder.enforce_non_overlap(raw)
        features = normalize_generated_features(features, year)
        features = apply_political_state_chain_rules(features, frame_id=frame_id, year=year, rows_by_name=rows_by_name, zh_cache=zh_cache)
        validation = intermediate_validation(frame_id, features)
        mode = "exact-source-year-plus-evidence-guided-inference" if additions else "exact-source-year"
        basis = "Cliopatria exact-year source layer" if not additions else "Cliopatria exact-year source layer with disclosed evidence-guided inferences"
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"{frame_id} failed geometry validation: {validation}")
    return clean_rendered_features(features), mode, basis


def feature_values(feature: dict[str, Any]) -> set[str]:
    props = feature.get("properties", {})
    return {
        str(props.get(key) or "")
        for key in ("id", "nameZh", "nameEn", "sourceName", "polityDisplayNameZh")
        if props.get(key)
    }


def point(year: Any, sequence: Any = 0) -> tuple[int, int] | None:
    if isinstance(year, int) and isinstance(sequence, int) and sequence >= 0:
        return year, sequence
    return None


def view_point(view: dict[str, Any], event: dict[str, Any]) -> tuple[int, int] | None:
    return point(
        view.get("snapshotYear", view.get("year", event.get("year"))),
        view.get("snapshotSequenceInYear", event.get("sequenceInYear", 0)),
    )


def load_old_bindings() -> dict[tuple[str, str], set[str]]:
    rows = load_json(ASSETS / "territory_polity_bindings.json").get("bindings", [])
    result: dict[tuple[str, str], set[str]] = defaultdict(set)
    for row in rows:
        if all(isinstance(row.get(key), str) for key in ("frameId", "featureId", "polityId")):
            result[(row["frameId"], row["featureId"])].add(row["polityId"])
    return result


def active_polity_ids_by_name(polities: dict[str, dict[str, Any]]) -> dict[str, set[str]]:
    names: dict[str, set[str]] = defaultdict(set)
    for polity_id, polity in polities.items():
        for key in ("nameZh", "nameEn"):
            value = polity.get(key)
            if isinstance(value, str) and value:
                names[value].add(polity_id)
        for alias in NAME_ALIASES.get(polity_id, set()):
            names[alias].add(polity_id)
    return names


def lifecycle_valid(polity: dict[str, Any], year: int) -> bool:
    start, end = polity.get("startYear"), polity.get("endYear")
    return isinstance(start, int) and isinstance(end, int) and start <= year <= end


def infer_polity_ids(feature: dict[str, Any], year: int, polities: dict[str, dict[str, Any]], names: dict[str, set[str]]) -> set[str]:
    candidates: set[str] = set()
    for value in feature_values(feature):
        candidates.update(names.get(value, set()))
    valid = {polity_id for polity_id in candidates if lifecycle_valid(polities[polity_id], year)}
    if len(valid) == 1:
        return valid
    return set()


def find_feature(features: list[dict[str, Any]], feature_id: str) -> dict[str, Any]:
    for feature in features:
        if feature.get("properties", {}).get("id") == feature_id:
            return feature
    raise ValueError(f"missing feature {feature_id!r}")


def source_component(feature: dict[str, Any], frame_id: str) -> dict[str, Any]:
    props = feature["properties"]
    return {
        "frameId": frame_id,
        "featureId": props.get("id"),
        "sourceRecordId": props.get("sourceRecordId"),
        "sourceName": props.get("sourceName"),
        "sourceValidFrom": props.get("sourceValidFrom"),
        "sourceValidTo": props.get("sourceValidTo"),
        "temporalStatus": props.get("temporalStatus"),
        "geometryBasis": props.get("geometryBasis"),
    }


def composite_qin_feature(
    *,
    frame_id: str,
    feature_id: str,
    year: int,
    components: list[tuple[str, dict[str, Any]]],
    basis: str,
) -> dict[str, Any]:
    merged = unary_union([shape(feature["geometry"]) for _, feature in components])
    cleaned = map_fact_builder.clean_geometry(mapping(merged))
    if cleaned is None:
        raise ValueError(f"{frame_id}/{feature_id} composite geometry is empty")
    starts = [feature["properties"].get("sourceValidFrom") for _, feature in components if isinstance(feature["properties"].get("sourceValidFrom"), int)]
    ends = [feature["properties"].get("sourceValidTo") for _, feature in components if isinstance(feature["properties"].get("sourceValidTo"), int)]
    return {
        "type": "Feature",
        "properties": {
            "id": feature_id,
            "nameZh": "秦",
            "nameEn": "Qin",
            "historicalContext": "china",
            "polityRole": "sovereign",
            "source": "Cliopatria v0.1.3 + reviewed transition composite",
            "sourceRecordId": None,
            "sourceName": "+".join(str(feature["properties"].get("sourceName") or feature["properties"].get("id")) for _, feature in components),
            "sourceWikipedia": None,
            "sourceSeshatId": None,
            "sourceMemberOf": None,
            "sourceValidFrom": min(starts) if starts else year,
            "sourceValidTo": max(ends) if ends else year,
            "sourceComponents": [source_component(feature, source_frame_id) for source_frame_id, feature in components],
            "eventYear": year,
            "temporalStatus": "historical-transition-composite",
            "historicalBasis": basis,
            "labelBasis": "curated",
            "geometryBasis": "cross-year-source-and-reviewed-inference-polygons-unioned",
            "sourceAreaKm2": None,
            "displayPriority": 1300,
        },
        "geometry": map_fact_builder.rounded_geometry(cleaned),
    }


def continuity_clone(
    source_frame_id: str,
    feature: dict[str, Any],
    *,
    feature_id: str,
    year: int,
    basis: str,
) -> dict[str, Any]:
    item = copy.deepcopy(feature)
    props = item["properties"]
    props["id"] = feature_id
    props["source"] = "Cliopatria v0.1.3 + reviewed continuity carry-forward"
    props["sourceComponents"] = [source_component(feature, source_frame_id)]
    props["eventYear"] = year
    props["temporalStatus"] = "historical-transition-generalization"
    props["historicalBasis"] = basis
    props["geometryBasis"] = "prior-frame-source-polygon-carried-forward-for-state-continuity"
    props["displayPriority"] = max(int(props.get("displayPriority") or 0), 1400)
    return item


def tagged_rule_ids(feature: dict[str, Any]) -> set[str]:
    values = feature.get("properties", {}).get("stateChainRuleIds")
    if not isinstance(values, list):
        return set()
    return {str(value) for value in values if isinstance(value, str) and value}


def add_state_rule_id(feature: dict[str, Any], rule_id: str) -> None:
    props = feature.setdefault("properties", {})
    props["stateChainRuleIds"] = unique(list(tagged_rule_ids(feature)) + [rule_id])


def find_feature_by_source_name(features: list[dict[str, Any]], source_name: str) -> dict[str, Any] | None:
    matches = [feature for feature in features if feature.get("properties", {}).get("sourceName") == source_name]
    return matches[0] if matches else None


def source_feature_for_state_rule(
    *,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
    source_name: str,
    source_year: int,
    target_year: int,
    feature_id: str,
    name_zh: str,
    name_en: str,
    basis: str,
    geometry_basis: str,
    display_priority: int,
) -> dict[str, Any]:
    feature = transition_builder.make_source_feature(
        rows_by_name,
        zh_cache,
        target_year,
        {
            "sourceName": source_name,
            "sourceYear": source_year,
            "historicalContext": "china",
            "featureId": feature_id,
            "nameZh": name_zh,
            "nameEn": name_en,
            "polityRole": "sovereign",
            "temporalStatus": "historical-transition-generalization",
            "historicalBasis": basis,
            "geometryBasis": geometry_basis,
            "displayPriority": display_priority,
        },
    )
    feature.setdefault("properties", {})["sourceComponents"] = [
        {
            "sourceName": source_name,
            "sourceYear": source_year,
            "sourceRecordId": feature["properties"].get("sourceRecordId"),
            "sourceValidFrom": feature["properties"].get("sourceValidFrom"),
            "sourceValidTo": feature["properties"].get("sourceValidTo"),
            "geometryBasis": geometry_basis,
        }
    ]
    return feature


def cleaned_shape(geometry: Any) -> Any:
    if geometry.is_empty:
        return GeometryCollection()
    if not geometry.is_valid:
        geometry = geometry.buffer(0)
    if geometry.is_empty:
        return GeometryCollection()
    return geometry


def components_intersecting(geometry: Any, mask: Any) -> Any:
    if geometry.is_empty:
        return GeometryCollection()
    parts = list(geometry.geoms) if geometry.geom_type.startswith("Multi") or geometry.geom_type == "GeometryCollection" else [geometry]
    selected = [part for part in parts if not part.is_empty and part.intersects(mask)]
    return cleaned_shape(unary_union(selected)) if selected else GeometryCollection()


def replace_feature_geometry(
    feature: dict[str, Any],
    *,
    frame_id: str,
    feature_id: str,
    geometry: Any,
    basis: str,
    geometry_basis: str,
    rule_id: str,
    components: list[dict[str, Any]],
    source_label: str = "Cliopatria v0.1.3 + reviewed political state chain",
    temporal_status: str = "historical-transition-composite",
    display_priority: int = 1400,
) -> dict[str, Any] | None:
    cleaned = map_fact_builder.clean_geometry(mapping(cleaned_shape(geometry)))
    if cleaned is None:
        return None
    output = copy.deepcopy(feature)
    props = output.setdefault("properties", {})
    props["id"] = feature_id
    props["source"] = source_label
    props["sourceRecordId"] = None
    props["sourceComponents"] = components
    props["temporalStatus"] = temporal_status
    props["historicalBasis"] = basis
    props["geometryBasis"] = geometry_basis
    props["labelBasis"] = "curated"
    props["displayPriority"] = display_priority
    props["stateChainFrameId"] = frame_id
    add_state_rule_id(output, rule_id)
    output["geometry"] = map_fact_builder.rounded_geometry(cleaned)
    return output


def derived_feature_from_geometry(
    template: dict[str, Any],
    *,
    frame_id: str,
    feature_id: str,
    geometry: Any,
    name_zh: str,
    name_en: str,
    source_name: str,
    polity_role: str,
    historical_context: str,
    basis: str,
    geometry_basis: str,
    rule_id: str,
    components: list[dict[str, Any]],
    temporal_status: str = "historical-transition-composite",
    display_priority: int = 1400,
    polity_display_name_zh: str | None = None,
) -> dict[str, Any] | None:
    cleaned = map_fact_builder.clean_geometry(mapping(cleaned_shape(geometry)))
    if cleaned is None:
        return None
    output = copy.deepcopy(template)
    props = output.setdefault("properties", {})
    props.update(
        {
            "id": feature_id,
            "nameZh": name_zh,
            "nameEn": name_en,
            "historicalContext": historical_context,
            "polityRole": polity_role,
            "source": "Cliopatria v0.1.3 + reviewed political state chain",
            "sourceRecordId": None,
            "sourceName": source_name,
            "sourceComponents": components,
            "temporalStatus": temporal_status,
            "historicalBasis": basis,
            "geometryBasis": geometry_basis,
            "labelBasis": "curated",
            "displayPriority": display_priority,
            "stateChainFrameId": frame_id,
        }
    )
    if polity_display_name_zh:
        props["polityDisplayNameZh"] = polity_display_name_zh
    add_state_rule_id(output, rule_id)
    output["geometry"] = map_fact_builder.rounded_geometry(cleaned)
    return output


def apply_increment_transfer_rule(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
    rule_id: str,
    source_year: int,
    clip_mask: Any,
    han_feature_id: str,
    xiongnu_feature_id: str,
    basis: str,
    geometry_basis: str,
) -> list[dict[str, Any]]:
    han = find_feature_by_source_name(features, "Han Dynasty")
    xiongnu = find_feature_by_source_name(features, "Xiongnu")
    if not han or not xiongnu:
        return features
    template = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Han Dynasty",
        source_year=source_year,
        target_year=year,
        feature_id=f"state-source-han-template-{source_year}",
        name_zh="西汉",
        name_en="Western Han",
        basis=basis,
        geometry_basis=geometry_basis,
        display_priority=1500,
    )
    current_han_geometry = shape(han["geometry"])
    increment = cleaned_shape(shape(template["geometry"]).difference(current_han_geometry).intersection(clip_mask))
    if increment.is_empty or increment.area < 1e-8:
        return features
    components = [source_component(han, frame_id), source_component(template, f"cliopatria-source-{source_year}")]
    updated_han = replace_feature_geometry(
        han,
        frame_id=frame_id,
        feature_id=han_feature_id,
        geometry=current_han_geometry.union(increment),
        basis=basis,
        geometry_basis=geometry_basis,
        rule_id=rule_id,
        components=components,
        display_priority=1500,
    )
    updated_xiongnu = replace_feature_geometry(
        xiongnu,
        frame_id=frame_id,
        feature_id=xiongnu_feature_id,
        geometry=shape(xiongnu["geometry"]).difference(increment),
        basis=f"{basis}；同一状态链规则从匈奴渲染面扣除该来源增量，保证战后汉匈边界连续。",
        geometry_basis=f"{geometry_basis}-subtracted-from-xiongnu",
        rule_id=rule_id,
        components=[source_component(xiongnu, frame_id), source_component(template, f"cliopatria-source-{source_year}")],
        display_priority=1200,
    )
    if updated_han is None or updated_xiongnu is None:
        return features
    replaced = {han["properties"].get("id"), xiongnu["properties"].get("id")}
    return [feature for feature in features if feature.get("properties", {}).get("id") not in replaced] + [updated_han, updated_xiongnu]


def apply_minyue_continuity_rule(
    features: list[dict[str, Any]],
    *,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    rule_id = "minyue-continuity--202--110"
    existing = find_feature_by_source_name(features, "Minyue")
    if existing:
        existing["properties"]["nameZh"] = "闽越"
        existing["properties"]["nameEn"] = "Minyue (Eastern Yue)"
        existing["properties"]["labelBasis"] = "curated"
        add_state_rule_id(existing, rule_id)
        existing["properties"]["displayPriority"] = max(int(existing["properties"].get("displayPriority") or 0), 1450)
        return features
    if not (-170 <= year <= -127):
        return features
    feature = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Minyue",
        source_year=-126,
        target_year=year,
        feature_id=f"state-minyue-continuity-{abs(year)}bce",
        name_zh="闽越",
        name_en="Minyue (Eastern Yue)",
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="adjacent-source-row--126---111-carried-back-through-source-gap",
        display_priority=1450,
    )
    add_state_rule_id(feature, rule_id)
    return features + [feature]


def apply_xiongnu_post_mobei_rule(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    if not (-119 <= year <= -111):
        return features
    rule_id = "xiongnu-post-mobei--119"
    original = find_feature_by_source_name(features, "Xiongnu")
    if not original:
        return features
    replacement = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Xiongnu",
        source_year=-110,
        target_year=year,
        feature_id=f"state-xiongnu-post-mobei-{abs(year)}bce",
        name_zh="匈奴",
        name_en="Xiongnu",
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="post-mobei-adjacent-source-row--110---92-carried-back",
        display_priority=1200,
    )
    replacement["properties"]["sourceComponents"].insert(0, source_component(original, frame_id))
    add_state_rule_id(replacement, rule_id)
    removed = original["properties"].get("id")
    return [feature for feature in features if feature.get("properties", {}).get("id") != removed] + [replacement]


def han_state_after_hexi_geometry(
    *,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> tuple[Any, list[dict[str, Any]]]:
    mid_han = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Han Dynasty",
        source_year=-126,
        target_year=year,
        feature_id="state-source-han-after-hetao-template",
        name_zh="西汉",
        name_en="Western Han",
        basis=STATE_RULE_BY_ID["hetao-after-127"]["basisZh"],
        geometry_basis="adjacent-han-source-row--126---111-as-post-hetao-state",
        display_priority=1500,
    )
    late_han = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Han Dynasty",
        source_year=-110,
        target_year=year,
        feature_id="state-source-han-after-hexi-template",
        name_zh="西汉",
        name_en="Western Han",
        basis=STATE_RULE_BY_ID["hexi-after-121"]["basisZh"],
        geometry_basis="later-han-source-row--110---92-for-hexi-increment",
        display_priority=1500,
    )
    hexi_increment = cleaned_shape(shape(late_han["geometry"]).difference(shape(mid_han["geometry"])).intersection(HEXI_CORRIDOR_AOI))
    geometry = cleaned_shape(shape(mid_han["geometry"]).union(hexi_increment))
    return geometry, [source_component(mid_han, "cliopatria-source--126"), source_component(late_han, "cliopatria-source--110")]


def apply_southern_yue_successor_sequence_rule(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    if frame_id not in {"researched-529--110-after-nanyue", "researched-530--110-after-minyue"}:
        return features
    han = find_feature_by_source_name(features, "Han Dynasty")
    if not han:
        return features
    base_geometry, components = han_state_after_hexi_geometry(year=year, rows_by_name=rows_by_name, zh_cache=zh_cache)
    rule_id = "nanyue-fall-sequence--111--110"
    basis = STATE_RULE_BY_ID["nanyue-fall-sequence--111--110"]["basisZh"]
    nanyue = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Nanyue",
        source_year=-111,
        target_year=year,
        feature_id="state-source-nanyue-before-fall-template",
        name_zh="南越",
        name_en="Nanyue",
        basis=basis,
        geometry_basis="predecessor-source-row--126---111-unioned-into-successor",
        display_priority=1500,
    )
    geometry = cleaned_shape(base_geometry.union(shape(nanyue["geometry"])))
    components.append(source_component(nanyue, "cliopatria-source--111"))
    rule_ids = [rule_id]
    if frame_id == "researched-530--110-after-minyue":
        rule_id = "minyue-fall-sequence--110"
        basis = f"{basis}；{STATE_RULE_BY_ID['minyue-fall-sequence--110']['basisZh']}"
        minyue = source_feature_for_state_rule(
            rows_by_name=rows_by_name,
            zh_cache=zh_cache,
            source_name="Minyue",
            source_year=-111,
            target_year=year,
            feature_id="state-source-minyue-before-fall-template",
            name_zh="闽越",
            name_en="Minyue (Eastern Yue)",
            basis=STATE_RULE_BY_ID["minyue-fall-sequence--110"]["basisZh"],
            geometry_basis="predecessor-source-row--126---111-unioned-into-successor",
            display_priority=1500,
        )
        geometry = cleaned_shape(geometry.union(shape(minyue["geometry"])))
        components.append(source_component(minyue, "cliopatria-source--111"))
        rule_ids.append(rule_id)
    updated = replace_feature_geometry(
        han,
        frame_id=frame_id,
        feature_id="state-xihan-after-nanyue-110bce" if frame_id == "researched-529--110-after-nanyue" else "state-xihan-after-minyue-110bce",
        geometry=geometry,
        basis=basis,
        geometry_basis="ordered-state-successor-union-from-before-frame-components",
        rule_id=rule_ids[0],
        components=[source_component(han, frame_id), *components],
        display_priority=1500,
    )
    if updated is None:
        return features
    for extra_rule_id in rule_ids[1:]:
        add_state_rule_id(updated, extra_rule_id)
    removed = han["properties"].get("id")
    return [feature for feature in features if feature.get("properties", {}).get("id") != removed] + [updated]


def apply_qin_lingnan_rule(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    if not (-214 <= year <= -212):
        return features
    rule_id = "lingnan-after-214"
    qin = find_feature_by_source_name(features, "Qin Dynasty")
    if not qin:
        return features
    later_qin = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Qin Dynasty",
        source_year=-210,
        target_year=year,
        feature_id="state-source-qin-lingnan-template",
        name_zh="秦",
        name_en="Qin Dynasty",
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="later-qin-source-row--210---209-for-lingnan-increment",
        display_priority=1500,
    )
    current = shape(qin["geometry"])
    increment = components_intersecting(shape(later_qin["geometry"]).difference(current), LINGNAN_AOI)
    if increment.is_empty or increment.area < 1e-8:
        return features
    updated = replace_feature_geometry(
        qin,
        frame_id=frame_id,
        feature_id=f"state-qin-lingnan-after-214-{abs(year)}bce",
        geometry=current.union(increment),
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="later-qin-source-increment--210---209-clipped-to-lingnan-aoi",
        rule_id=rule_id,
        components=[source_component(qin, frame_id), source_component(later_qin, "cliopatria-source--210")],
        display_priority=1500,
    )
    if updated is None:
        return features
    removed = qin["properties"].get("id")
    return [feature for feature in features if feature.get("properties", {}).get("id") != removed] + [updated]


def western_frontier_split_mode(source_name: str, year: int) -> tuple[str, str, str] | None:
    if source_name == "Han Dynasty" and -60 <= year <= 9:
        return (
            "western-regions-protectorate-frontier--60--17",
            "西域都护府（西汉）" if year < 9 else "西域都护府（西汉末/新莽初名义承接）",
            "Western Han frontier-administrative protectorate",
        )
    if source_name == "Xin Dynasty" and 8 <= year <= 16:
        return (
            "western-regions-protectorate-frontier--60--17",
            "西域都护府（新莽名义继承）",
            "Xin nominal frontier-administrative protectorate",
        )
    if source_name == "Han Dynasty" and 25 <= year < 73:
        return ("eastern-han-western-regions-suppressed-before-73", "", "")
    if source_name == "Han Dynasty" and 73 <= year <= 107:
        return (
            "western-regions-protectorate-restored-92",
            "西域都护府（东汉）",
            "Eastern Han frontier-administrative protectorate",
        )
    if source_name == "Han Dynasty" and 108 <= year <= 220:
        return ("eastern-han-western-regions-suppressed-after-107", "", "")
    if source_name in {"Cao Wei", "Cao Cao"} and 220 <= year <= 265:
        return ("cao-wei-western-frontier-not-core-225", "", "")
    return None


def apply_western_regions_frontier_rules(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for feature in features:
        props = feature.get("properties", {})
        source_name = str(props.get("sourceName") or "")
        mode = western_frontier_split_mode(source_name, year)
        if mode is None:
            output.append(feature)
            continue
        rule_id, frontier_name_zh, frontier_name_en = mode
        geometry = shape(feature["geometry"])
        frontier_geometry = cleaned_shape(geometry.intersection(WESTERN_REGIONS_CORE_AOI))
        if frontier_geometry.is_empty or frontier_geometry.area < 1e-8:
            output.append(feature)
            continue
        core_geometry = cleaned_shape(geometry.difference(frontier_geometry))
        basis = STATE_RULE_BY_ID[rule_id]["basisZh"]
        updated_core = replace_feature_geometry(
            feature,
            frame_id=frame_id,
            feature_id=f"state-core-{source_name.lower().replace(' ', '-')}-{year}".replace("--", "-neg"),
            geometry=core_geometry,
            basis=basis,
            geometry_basis="source-polygon-minus-western-regions-frontier-aoi",
            rule_id=rule_id,
            components=[source_component(feature, frame_id)],
            display_priority=max(int(props.get("displayPriority") or 0), 1450),
        )
        if updated_core is not None:
            core_props = updated_core.setdefault("properties", {})
            if source_name == "Xin Dynasty" and year == 8:
                core_props["polityDisplayNameZh"] = "西汉"
            elif source_name == "Cao Cao" and frame_id in {
                "researched-055-220",
                "researched-339-220-han-abdication",
                "researched-470-220-liubei-after-han",
            }:
                core_props["nameZh"] = "曹魏"
                core_props["nameEn"] = "Cao Wei"
                core_props["sourceName"] = "Cao Wei"
                core_props["polityDisplayNameZh"] = "曹魏"
            output.append(updated_core)
        if frontier_name_zh:
            frontier_feature = derived_feature_from_geometry(
                feature,
                frame_id=frame_id,
                feature_id=f"state-xiyu-duhufu-{year}",
                geometry=frontier_geometry,
                name_zh=frontier_name_zh,
                name_en=frontier_name_en,
                source_name="Protectorate of the Western Regions",
                polity_role="frontier-administrative-protectorate",
                historical_context="china",
                basis=basis,
                geometry_basis="source-polygon-frontier-split-from-dynastic-row",
                rule_id=rule_id,
                components=[source_component(feature, frame_id)],
                display_priority=1425,
                polity_display_name_zh="西域都护府",
            )
            if frontier_feature is not None:
                output.append(frontier_feature)
    return output


def liubei_before_jingzhou_geometry() -> tuple[Any, dict[str, Any]]:
    feature = find_old_feature("researched-547-219-before-jingzhou", "inferred-liubei-hanzhong-jingzhou-219")
    return shape(feature["geometry"]), feature


def apply_jingzhou_fall_rule(features: list[dict[str, Any]], *, frame_id: str, year: int) -> list[dict[str, Any]]:
    if frame_id not in {
        "researched-548-219-after-jingzhou",
        "researched-055-220",
        "researched-339-220-han-abdication",
        "researched-471-220-han-abdication-before",
        "researched-470-220-liubei-after-han",
    }:
        return features
    rule_id = "jingzhou-fall-219"
    before_geometry, before_feature = liubei_before_jingzhou_geometry()
    transfer_geometry = cleaned_shape(before_geometry.intersection(JINGZHOU_TRANSFER_AOI))
    liubei_remaining = cleaned_shape(before_geometry.difference(transfer_geometry))
    if transfer_geometry.is_empty or liubei_remaining.is_empty:
        return features

    liubei = next(
        (
            feature for feature in features
            if feature.get("properties", {}).get("sourceName") == "Shu Han"
            or "刘备势力" in str(feature.get("properties", {}).get("nameZh") or "")
        ),
        None,
    )
    sunwu = find_feature_by_source_name(features, "Eastern Wu")
    if not liubei or not sunwu:
        return features
    basis = STATE_RULE_BY_ID[rule_id]["basisZh"]
    updated_liubei = derived_feature_from_geometry(
        liubei,
        frame_id=frame_id,
        feature_id=f"state-liubei-after-jingzhou-{year}-{frame_id[-8:]}",
        geometry=liubei_remaining,
        name_zh="刘备势力（益州、汉中）",
        name_en="Liu Bei regime in Yizhou and Hanzhong",
        source_name="Liu Bei post-Jingzhou state from reviewed 219 control chain",
        polity_role="regional-control",
        historical_context="china",
        basis=basis,
        geometry_basis="pre-jingzhou-liubei-reviewed-geometry-minus-jingzhou-transfer-aoi",
        rule_id=rule_id,
        components=[source_component(before_feature, "researched-547-219-before-jingzhou"), source_component(liubei, frame_id)],
        display_priority=1500,
        polity_display_name_zh="刘备势力",
    )
    updated_sunwu = derived_feature_from_geometry(
        sunwu,
        frame_id=frame_id,
        feature_id=f"state-sunwu-after-jingzhou-{year}-{frame_id[-8:]}",
        geometry=shape(sunwu["geometry"]).union(transfer_geometry),
        name_zh="孙吴势力（江东与荆州西部）" if year < 222 else "东吴（江东与荆州西部）",
        name_en="Sun Quan regime in Jiangdong and western Jingzhou",
        source_name="Eastern Wu + Jingzhou transfer",
        polity_role="regional-control" if year < 222 else "sovereign",
        historical_context="china",
        basis=basis,
        geometry_basis="same-year-eastern-wu-source-unioned-with-jingzhou-transfer-from-liubei-before-state",
        rule_id=rule_id,
        components=[source_component(sunwu, frame_id), source_component(before_feature, "researched-547-219-before-jingzhou")],
        display_priority=1510,
        polity_display_name_zh="孙权江东势力",
    )
    if updated_liubei is None or updated_sunwu is None:
        return features
    removed_ids = {
        liubei.get("properties", {}).get("id"),
        sunwu.get("properties", {}).get("id"),
        "inferred-sunwu-jingzhou-after-219",
    }
    return [feature for feature in features if feature.get("properties", {}).get("id") not in removed_ids] + [updated_liubei, updated_sunwu]


def apply_xijin_after_wu_rule(features: list[dict[str, Any]], *, frame_id: str, year: int) -> list[dict[str, Any]]:
    if frame_id != "researched-073-280":
        return features
    rule_id = "xijin-after-wu-280"
    xijin = find_feature_by_source_name(features, "Western Jin")
    dongwu = find_feature_by_source_name(features, "Eastern Wu")
    if not xijin or not dongwu:
        return features
    updated = replace_feature_geometry(
        xijin,
        frame_id=frame_id,
        feature_id="state-xijin-after-wu-280",
        geometry=shape(xijin["geometry"]).union(shape(dongwu["geometry"])),
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="same-year-western-jin-source-unioned-with-eastern-wu-predecessor-source",
        rule_id=rule_id,
        components=[source_component(xijin, frame_id), source_component(dongwu, frame_id)],
        display_priority=1500,
    )
    if updated is None:
        return features
    removed = {xijin["properties"].get("id"), dongwu["properties"].get("id")}
    return [feature for feature in features if feature.get("properties", {}).get("id") not in removed] + [updated]


def apply_guanzhong_yuwen_transition_rule(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    if frame_id != "researched-485-534-eastern-wei-after-split" or year != 534:
        return features
    rule_id = "guanzhong-yuwen-transition-534-535"
    if any("关中宇文泰集团" in feature_values(feature) for feature in features):
        return features
    feature = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Western Wei",
        source_year=535,
        target_year=year,
        feature_id="state-guanzhong-yuwen-regime-534",
        name_zh="关中宇文泰集团",
        name_en="Yuwen Tai's Guanzhong Regime",
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="adjacent-western-wei-source-row-535-carried-back-to-534-transition-state",
        display_priority=1510,
    )
    props = feature.setdefault("properties", {})
    props["polityRole"] = "regional-control"
    props["polityDisplayNameZh"] = "关中宇文泰集团"
    props["sourceComponents"] = [
        {
            "sourceName": "Western Wei",
            "sourceYear": 535,
            "sourceRecordId": props.get("sourceRecordId"),
            "sourceValidFrom": props.get("sourceValidFrom"),
            "sourceValidTo": props.get("sourceValidTo"),
            "temporalStatus": props.get("temporalStatus"),
            "geometryBasis": props.get("geometryBasis"),
        }
    ]
    add_state_rule_id(feature, rule_id)
    removed = {
        item.get("properties", {}).get("id")
        for item in features
        if item.get("properties", {}).get("sourceName") == "Western Wei"
        or item.get("properties", {}).get("nameZh") == "西魏"
    }
    return [item for item in features if item.get("properties", {}).get("id") not in removed] + [feature]


def apply_dachanghe_continuity_rule(
    features: list[dict[str, Any]],
    *,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    if not (902 <= year <= 928):
        return features
    rule_id = "dachanghe-continuity-902-928"
    existing = [
        feature for feature in features
        if feature.get("properties", {}).get("sourceName") == "Nanzhao"
        or feature.get("properties", {}).get("nameZh") == "大长和"
        or feature.get("properties", {}).get("nameEn") == "Dachanghe"
    ]
    if existing:
        for feature in existing:
            props = feature.setdefault("properties", {})
            props["nameZh"] = "大长和"
            props["nameEn"] = "Dachanghe"
            props["polityDisplayNameZh"] = "大长和"
            props["historicalBasis"] = props.get("historicalBasis") or STATE_RULE_BY_ID[rule_id]["basisZh"]
            props["labelBasis"] = "manual-chronology"
            props["displayPriority"] = max(int(props.get("displayPriority") or 0), 1100)
            add_state_rule_id(feature, rule_id)
        return features
    feature = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Nanzhao",
        source_year=910,
        target_year=year,
        feature_id=f"state-dachanghe-continuity-{year}",
        name_zh="大长和",
        name_en="Dachanghe",
        basis=STATE_RULE_BY_ID[rule_id]["basisZh"],
        geometry_basis="adjacent-nanzhao-source-row-900-910-carried-forward-for-dachanghe-continuity",
        display_priority=1100,
    )
    add_state_rule_id(feature, rule_id)
    feature.setdefault("properties", {})["polityDisplayNameZh"] = "大长和"
    return features + [feature]


def apply_political_state_chain_rules(
    features: list[dict[str, Any]],
    *,
    frame_id: str,
    year: int,
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> list[dict[str, Any]]:
    original_feature_ids = [str(feature.get("properties", {}).get("id") or "") for feature in features]
    output = apply_qin_lingnan_rule(
        features,
        frame_id=frame_id,
        year=year,
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
    )
    output = apply_minyue_continuity_rule(output, year=year, rows_by_name=rows_by_name, zh_cache=zh_cache)
    if frame_id == "researched-022--127":
        output = apply_increment_transfer_rule(
            output,
            frame_id=frame_id,
            year=year,
            rows_by_name=rows_by_name,
            zh_cache=zh_cache,
            rule_id="hetao-after-127",
            source_year=-126,
            clip_mask=HETAO_AOI,
            han_feature_id="state-xihan-hetao-after-127",
            xiongnu_feature_id="state-xiongnu-after-hetao-127",
            basis=STATE_RULE_BY_ID["hetao-after-127"]["basisZh"],
            geometry_basis="adjacent-han-source-increment--126---111-clipped-to-hetao-aoi",
        )
    if -119 <= year <= -111:
        output = apply_xiongnu_post_mobei_rule(
            output,
            frame_id=frame_id,
            year=year,
            rows_by_name=rows_by_name,
            zh_cache=zh_cache,
        )
    if -121 <= year <= -111:
        output = apply_increment_transfer_rule(
            output,
            frame_id=frame_id,
            year=year,
            rows_by_name=rows_by_name,
            zh_cache=zh_cache,
            rule_id="hexi-after-121",
            source_year=-110,
            clip_mask=HEXI_CORRIDOR_AOI,
            han_feature_id=f"state-xihan-hexi-after-121-{abs(year)}bce",
            xiongnu_feature_id=f"state-xiongnu-after-hexi-{abs(year)}bce",
            basis=STATE_RULE_BY_ID["hexi-after-121"]["basisZh"],
            geometry_basis="later-han-source-increment--110---92-clipped-to-hexi-connected-corridor-aoi",
        )
    output = apply_southern_yue_successor_sequence_rule(
        output,
        frame_id=frame_id,
        year=year,
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
    )
    output = apply_western_regions_frontier_rules(output, frame_id=frame_id, year=year)
    output = apply_jingzhou_fall_rule(output, frame_id=frame_id, year=year)
    output = apply_xijin_after_wu_rule(output, frame_id=frame_id, year=year)
    output = apply_guanzhong_yuwen_transition_rule(
        output,
        frame_id=frame_id,
        year=year,
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
    )
    output = apply_dachanghe_continuity_rule(
        output,
        year=year,
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
    )
    updated_feature_ids = [str(feature.get("properties", {}).get("id") or "") for feature in output]
    if updated_feature_ids == original_feature_ids:
        return clean_rendered_features(output)
    repaired, _ = map_fact_builder.enforce_non_overlap(with_render_priorities(output))
    validation = intermediate_validation(frame_id, repaired)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"{frame_id} state-chain repair failed validation: {validation}")
    return clean_rendered_features(repaired)


def repair_qin_unification_geometry(
    frame_id: str,
    features: list[dict[str, Any]],
    frame_docs: dict[str, dict[str, Any]],
    year: int,
) -> list[dict[str, Any]]:
    if frame_id == "researched-355--222-qin-yan-dai-after":
        prior = frame_docs["researched-353--223-qin-chu-after"]["features"]
        qi = continuity_clone(
            "researched-353--223-qin-chu-after",
            find_feature(prior, "cliopatria-820"),
            feature_id="transition-qi-continuity--222",
            year=year,
            basis="前222年秦灭燕、代不改变齐国；沿用前223年齐国来源几何以保持未涉事政权连续性，待前221年灭齐事件再并入秦。",
        )
        composite = composite_qin_feature(
            frame_id=frame_id,
            feature_id="transition-qin-after-yan-dai--222",
            year=year,
            components=[
                (frame_id, find_feature(features, "cliopatria-832")),
                ("researched-353--223-qin-chu-after", find_feature(prior, "cliopatria-590")),
                ("researched-353--223-qin-chu-after", find_feature(prior, "inferred-dai--223")),
            ],
            basis="前222年秦灭燕、代；以同年秦来源多边形并入前一状态中燕国来源几何与代国审校推断几何，表示秦对燕、代稳定控制区的承接。",
        )
        kept = [feature for feature in features if feature["properties"].get("id") not in {"cliopatria-832", "cliopatria-830"}]
        kept.append(qi)
    elif frame_id == "researched-003--221":
        prior = frame_docs["researched-355--222-qin-yan-dai-after"]["features"]
        composite = composite_qin_feature(
            frame_id=frame_id,
            feature_id="transition-qin-unified-after-qi--221",
            year=year,
            components=[
                ("researched-355--222-qin-yan-dai-after", find_feature(prior, "transition-qin-after-yan-dai--222")),
                ("researched-355--222-qin-yan-dai-after", find_feature(prior, "transition-qi-continuity--222")),
            ],
            basis="前221年齐王建降秦，秦完成六国统一；以后续统一状态承接前222年秦已控制区与齐国来源几何并集，避免只删除齐而未把齐地并入秦。",
        )
        kept = [feature for feature in features if feature["properties"].get("id") != "cliopatria-832"]
    else:
        return features
    repaired, _ = map_fact_builder.enforce_non_overlap(with_render_priorities(kept + [composite]))
    validation = intermediate_validation(frame_id, repaired)
    if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
        raise RuntimeError(f"{frame_id} Qin composite repair failed validation: {validation}")
    return clean_rendered_features(repaired)


def active_presence_periods(periods: list[dict[str, Any]], event: dict[str, Any], default_view: dict[str, Any]) -> list[str]:
    snapshot = view_point(default_view, event)
    if snapshot is None:
        return []
    active: list[str] = []
    for period in periods:
        polity_id = period.get("polityId")
        if not isinstance(polity_id, str):
            continue
        if event.get("timelinePeriodId") not in set(period.get("timelinePeriodIds") or []):
            continue
        start = point(period.get("startYear"), period.get("startSequenceInYear", 0))
        end = point(period.get("endYear"), period.get("endSequenceInYear", 0))
        if start is None or end is None:
            continue
        before_end = snapshot <= end if period.get("endInclusive") else snapshot < end
        if start <= snapshot and before_end:
            active.append(polity_id)
    return active


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def dedupe_new_features(features: list[dict[str, Any]], existing_ids: set[str]) -> list[dict[str, Any]]:
    selected: list[dict[str, Any]] = []
    seen = set(existing_ids)
    for feature in features:
        feature_id = feature.get("properties", {}).get("id")
        if not isinstance(feature_id, str) or feature_id in seen:
            continue
        seen.add(feature_id)
        selected.append(feature)
    return selected


def remove_view_polity(view: dict[str, Any], polity_id: str) -> None:
    for key in ("focusPolityIds", "representedPolityIds"):
        values = view.get(key)
        if isinstance(values, list):
            view[key] = [value for value in values if value != polity_id]


def add_represented_polity(view: dict[str, Any], polity_id: str) -> None:
    values = unique(view.get("representedPolityIds", []))
    if polity_id not in values:
        values.append(polity_id)
    view["representedPolityIds"] = values


def apply_event_representation_repairs(events: list[dict[str, Any]], periods: list[dict[str, Any]], bound_frame_polity: set[tuple[str, str]]) -> None:
    for event in events:
        views = event.get("mapViews")
        if not isinstance(views, dict):
            continue
        for view in views.values():
            if isinstance(view, dict):
                view.setdefault("snapshotYear", view.get("year", event.get("year")))
                view.setdefault("snapshotSequenceInYear", event.get("sequenceInYear", 0))
                view["focusPolityIds"] = unique(view.get("focusPolityIds", []))
                represented = unique(view.get("representedPolityIds", []))
                for polity_id in view["focusPolityIds"]:
                    if polity_id not in represented:
                        represented.append(polity_id)
                view["representedPolityIds"] = represented
        default = views.get("default")
        if not isinstance(default, dict):
            continue
        frame_id = default.get("frameId")
        if not isinstance(frame_id, str):
            continue
        represented = unique(default.get("representedPolityIds", []))
        change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
        declared_polities = {
            assertion.get("polityId")
            for assertion in change.get("stateAssertions", [])
            if isinstance(assertion, dict) and isinstance(assertion.get("polityId"), str)
        }
        restrict_to_declared = change.get("mode") == "requires-before-after" and bool(declared_polities)
        for polity_id in active_presence_periods(periods, event, default):
            if restrict_to_declared and polity_id not in declared_polities:
                continue
            if (frame_id, polity_id) in bound_frame_polity and polity_id not in represented:
                represented.append(polity_id)
        default["representedPolityIds"] = represented


def prune_event_map_views_to_bound_polities(events: list[dict[str, Any]], bound_frame_polity: set[tuple[str, str]]) -> None:
    for event in events:
        views = event.get("mapViews")
        if not isinstance(views, dict):
            continue
        change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
        declared_polities = {
            assertion.get("polityId")
            for assertion in change.get("stateAssertions", [])
            if isinstance(assertion, dict) and isinstance(assertion.get("polityId"), str)
        }
        restrict_to_declared = change.get("mode") == "requires-before-after" and bool(declared_polities)
        for view in views.values():
            if not isinstance(view, dict):
                continue
            frame_id = view.get("frameId")
            if not isinstance(frame_id, str):
                continue
            focus = [
                polity_id
                for polity_id in unique(view.get("focusPolityIds", []))
                if (frame_id, polity_id) in bound_frame_polity
                and (not restrict_to_declared or polity_id in declared_polities)
            ]
            represented = [
                polity_id
                for polity_id in unique(view.get("representedPolityIds", []))
                if (frame_id, polity_id) in bound_frame_polity
                and (not restrict_to_declared or polity_id in declared_polities)
            ]
            for polity_id in focus:
                if polity_id not in represented:
                    represented.append(polity_id)
            view["focusPolityIds"] = focus
            view["representedPolityIds"] = represented


def apply_canonical_display_labels(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    polities: dict[str, dict[str, Any]],
) -> None:
    for frame_id, doc in frame_docs.items():
        for feature in doc.get("features", []):
            props = feature.setdefault("properties", {})
            feature_id = props.get("id")
            if not isinstance(feature_id, str):
                continue
            polity_ids = bindings.get((frame_id, feature_id), set())
            current_display = props.get("polityDisplayNameZh")
            if not has_cjk(props.get("nameZh")) and has_cjk(current_display):
                props["nameZh"] = current_display
            if len(polity_ids) == 1:
                polity_id = next(iter(polity_ids))
                polity_name = polities[polity_id]["nameZh"]
                props["polityDisplayNameZh"] = polity_name
                if not has_cjk(props.get("nameZh")):
                    props["nameZh"] = polity_name
            elif len(polity_ids) > 1:
                if not has_cjk(props.get("nameZh")):
                    names = [polities[polity_id]["nameZh"] for polity_id in sorted(polity_ids)]
                    props["nameZh"] = " / ".join(names)
                props.pop("polityDisplayNameZh", None)
            elif props.get("polityDisplayNameZh") and not has_cjk(props.get("polityDisplayNameZh")):
                props.pop("polityDisplayNameZh", None)
            props["catalogId"] = map_fact_builder.canonical_key(feature)


def geometry_summary(feature: dict[str, Any]) -> dict[str, Any]:
    geometry = shape(feature["geometry"])
    bounds = geometry.bounds if not geometry.is_empty else (None, None, None, None)
    return {
        "areaDeg2": round(float(geometry.area), 6),
        "bounds": [round(float(value), 6) if value is not None else None for value in bounds],
    }


def bound_geometry(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    frame_id: str,
    polity_id: str,
) -> Any | None:
    features = {
        feature["properties"]["id"]: feature
        for feature in frame_docs.get(frame_id, {}).get("features", [])
    }
    geometries = [
        shape(features[feature_id]["geometry"])
        for (candidate_frame_id, feature_id), polity_ids in bindings.items()
        if candidate_frame_id == frame_id and polity_id in polity_ids and feature_id in features
    ]
    return unary_union(geometries) if geometries else None


def geometry_changed(left: Any | None, right: Any | None) -> bool:
    if left is None or right is None:
        return left is not right
    symmetric_difference = left.symmetric_difference(right).area
    scale = max(left.area, right.area, 1.0)
    return symmetric_difference > scale * 1e-8


def derived_change_kind(left: Any | None, right: Any | None) -> str:
    if left is None and right is not None:
        return "appears"
    if left is not None and right is None:
        return "ceases"
    if left is None and right is None:
        return "absent"
    if right.area > left.area:
        return "gains-area"
    if right.area < left.area:
        return "loses-area"
    return "changes-shape"


def bound_feature_ids(
    bindings: dict[tuple[str, str], set[str]],
    frame_id: str,
    polity_id: str,
) -> set[str]:
    return {
        feature_id
        for (candidate_frame_id, feature_id), polity_ids in bindings.items()
        if candidate_frame_id == frame_id and polity_id in polity_ids
    }


def feature_by_id(frame_docs: dict[str, dict[str, Any]], frame_id: str) -> dict[str, dict[str, Any]]:
    return {
        str(feature.get("properties", {}).get("id")): feature
        for feature in frame_docs.get(frame_id, {}).get("features", [])
        if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
    }


def occupied_geometry(
    frame_docs: dict[str, dict[str, Any]],
    frame_id: str,
    *,
    exclude_feature_ids: set[str],
) -> Any:
    geometries = [
        shape(feature["geometry"])
        for feature in frame_docs.get(frame_id, {}).get("features", [])
        if feature.get("properties", {}).get("id") not in exclude_feature_ids
    ]
    return unary_union(geometries) if geometries else GeometryCollection()


def available_geometry(
    frame_docs: dict[str, dict[str, Any]],
    frame_id: str,
    geometry: Any,
    *,
    exclude_feature_ids: set[str],
) -> Any:
    occupied = occupied_geometry(frame_docs, frame_id, exclude_feature_ids=exclude_feature_ids)
    return cleaned_shape(geometry.difference(occupied)) if not occupied.is_empty else cleaned_shape(geometry)


def remove_feature_from_frame(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    frame_id: str,
    feature_id: str,
) -> None:
    doc = frame_docs.get(frame_id)
    if not doc:
        return
    doc["features"] = [
        feature for feature in doc.get("features", [])
        if feature.get("properties", {}).get("id") != feature_id
    ]
    bindings.pop((frame_id, feature_id), None)


def unbind_polity_from_frame(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    frame_id: str,
    polity_id: str,
) -> None:
    for feature_id in list(bound_feature_ids(bindings, frame_id, polity_id)):
        key = (frame_id, feature_id)
        bindings[key].discard(polity_id)
        if not bindings[key]:
            remove_feature_from_frame(frame_docs, bindings, frame_id, feature_id)


def assertion_feature_role(assertion: dict[str, Any]) -> str:
    value = assertion.get("controlMode")
    if value in {"frontier-administrative-protectorate", "protectorate", "nominal-control", "regional-control"}:
        return str(value)
    basis = str(assertion.get("basisZh") or "")
    if any(keyword in basis for keyword in ("羁縻", "都护", "边疆", "名义", "frontier", "nominal")):
        return "nominal-control"
    return "sovereign"


def add_assertion_derived_feature(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    frame_id: str,
    event: dict[str, Any],
    polity_id: str,
    geometry: Any,
    template: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    assertion: dict[str, Any],
    suffix: str,
    geometry_basis: str,
    source_components: list[dict[str, Any]],
    rule_id: str = "state-assertion-derived-frame-repair",
    display_priority: int = 1390,
) -> bool:
    cleaned = map_fact_builder.clean_geometry(mapping(cleaned_shape(geometry)))
    if cleaned is None:
        return False
    polity = polities.get(polity_id, {})
    name_zh = str(polity.get("nameZh") or assertion.get("polityId") or polity_id)
    name_en = str(polity.get("nameEn") or polity_id)
    safe_event_id = str(event.get("id") or "event").replace("_", "-")
    feature_id = f"state-assertion-{safe_event_id}-{polity_id.replace('_', '-')}-{suffix}"
    output = copy.deepcopy(template)
    props = output.setdefault("properties", {})
    props.update(
        {
            "id": feature_id,
            "nameZh": name_zh,
            "nameEn": name_en,
            "polityDisplayNameZh": name_zh,
            "historicalContext": "china",
            "polityRole": assertion_feature_role(assertion),
            "source": "Cliopatria v0.1.3 + state assertion derived repair",
            "sourceRecordId": None,
            "sourceComponents": source_components,
            "eventYear": frame_docs[frame_id].get("metadata", {}).get("snapshotYear"),
            "temporalStatus": "state-assertion-derived",
            "historicalBasis": assertion.get("basisZh") or event.get("nameZh") or "state assertion derived geometry",
            "geometryBasis": geometry_basis,
            "labelBasis": "curated",
            "displayPriority": display_priority,
            "stateChainFrameId": frame_id,
        }
    )
    add_state_rule_id(output, rule_id)
    output["geometry"] = map_fact_builder.rounded_geometry(cleaned)
    frame_docs[frame_id].setdefault("features", []).append(output)
    bindings[(frame_id, feature_id)].add(polity_id)
    return True


def first_bound_feature(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    frame_id: str,
    polity_id: str,
) -> dict[str, Any] | None:
    features = feature_by_id(frame_docs, frame_id)
    ids = sorted(bound_feature_ids(bindings, frame_id, polity_id))
    return features.get(ids[0]) if ids else None


def clone_continuity_state(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    source_frame_id: str,
    target_frame_id: str,
    polity_id: str,
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    assertion: dict[str, Any],
) -> None:
    source_geometry = bound_geometry(frame_docs, bindings, source_frame_id, polity_id)
    if source_geometry is None:
        return
    target_ids = bound_feature_ids(bindings, target_frame_id, polity_id)
    target_geometry = available_geometry(frame_docs, target_frame_id, source_geometry, exclude_feature_ids=target_ids)
    if target_geometry.is_empty:
        return
    template = first_bound_feature(frame_docs, bindings, source_frame_id, polity_id)
    if template is None:
        return
    add_assertion_derived_feature(
        frame_docs,
        bindings,
        frame_id=target_frame_id,
        event=event,
        polity_id=polity_id,
        geometry=target_geometry,
        template=template,
        polities=polities,
        assertion=assertion,
        suffix=f"continuity-{target_frame_id}",
        geometry_basis=f"state-assertion-continuity-clone-from-{source_frame_id}",
        source_components=[source_component(template, source_frame_id)],
    )


def event_by_id(events: list[dict[str, Any]], event_id: str) -> dict[str, Any] | None:
    for event in events:
        if event.get("id") == event_id:
            return event
    return None


def assertions_by_polity(event: dict[str, Any]) -> dict[str, dict[str, Any]]:
    change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
    assertions = change.get("stateAssertions", [])
    if not isinstance(assertions, list):
        return {}
    return {
        assertion["polityId"]: assertion
        for assertion in assertions
        if isinstance(assertion, dict) and isinstance(assertion.get("polityId"), str)
    }


def remove_state_assertion_features_for_event(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    frame_id: str,
    event_id: str,
    polity_ids: set[str] | None = None,
) -> None:
    prefix = f"state-assertion-{event_id.replace('_', '-')}-"
    for feature in list(frame_docs.get(frame_id, {}).get("features", [])):
        feature_id = str(feature.get("properties", {}).get("id") or "")
        if not feature_id.startswith(prefix):
            continue
        bound = bindings.get((frame_id, feature_id), set())
        if polity_ids is not None and not (bound & polity_ids):
            continue
        remove_feature_from_frame(frame_docs, bindings, frame_id, feature_id)


def replace_polity_geometry(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    frame_id: str,
    event: dict[str, Any],
    polity_id: str,
    geometry: Any,
    template: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    assertion: dict[str, Any],
    suffix: str,
    geometry_basis: str,
    source_components: list[dict[str, Any]],
    rule_id: str,
    display_priority: int = 1500,
) -> bool:
    cleaned = cleaned_shape(geometry)
    if cleaned.is_empty or cleaned.area < EPSILON:
        return False
    unbind_polity_from_frame(frame_docs, bindings, frame_id, polity_id)
    return add_assertion_derived_feature(
        frame_docs,
        bindings,
        frame_id=frame_id,
        event=event,
        polity_id=polity_id,
        geometry=cleaned,
        template=template,
        polities=polities,
        assertion=assertion,
        suffix=suffix,
        geometry_basis=geometry_basis,
        source_components=source_components,
        rule_id=rule_id,
        display_priority=display_priority,
    )


def add_polity_geometry(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    frame_id: str,
    event: dict[str, Any],
    polity_id: str,
    geometry: Any,
    template: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    assertion: dict[str, Any],
    suffix: str,
    geometry_basis: str,
    source_components: list[dict[str, Any]],
    rule_id: str,
    display_priority: int = 1500,
) -> bool:
    return add_assertion_derived_feature(
        frame_docs,
        bindings,
        frame_id=frame_id,
        event=event,
        polity_id=polity_id,
        geometry=geometry,
        template=template,
        polities=polities,
        assertion=assertion,
        suffix=suffix,
        geometry_basis=geometry_basis,
        source_components=source_components,
        rule_id=rule_id,
        display_priority=display_priority,
    )


def subtract_geometry_from_polity(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    frame_id: str,
    event: dict[str, Any],
    polity_id: str,
    geometry: Any,
    polities: dict[str, dict[str, Any]],
    assertion: dict[str, Any],
    suffix: str,
    geometry_basis: str,
    rule_id: str,
    display_priority: int = 1450,
) -> bool:
    current = bound_geometry(frame_docs, bindings, frame_id, polity_id)
    if current is None:
        return False
    template = first_bound_feature(frame_docs, bindings, frame_id, polity_id)
    if template is None:
        return False
    remainder = cleaned_shape(current.difference(geometry))
    if remainder.is_empty or remainder.area < EPSILON:
        unbind_polity_from_frame(frame_docs, bindings, frame_id, polity_id)
        return True
    return replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=frame_id,
        event=event,
        polity_id=polity_id,
        geometry=remainder,
        template=template,
        polities=polities,
        assertion=assertion,
        suffix=suffix,
        geometry_basis=geometry_basis,
        source_components=[source_component(template, frame_id)],
        rule_id=rule_id,
        display_priority=display_priority,
    )


def stabilize_declared_continuity(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    *,
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    views = event.get("mapViews") if isinstance(event.get("mapViews"), dict) else {}
    before, after = views.get("before"), views.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return
    before_frame_id, after_frame_id = before.get("frameId"), after.get("frameId")
    if not isinstance(before_frame_id, str) or not isinstance(after_frame_id, str):
        return
    change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
    allowed = set(change.get("allowedConcurrentChanges") or [])
    for polity_id, assertion in assertions_by_polity(event).items():
        if assertion.get("change") != "continues" or polity_id in allowed:
            continue
        prior = bound_geometry(frame_docs, bindings, before_frame_id, polity_id)
        subsequent = bound_geometry(frame_docs, bindings, after_frame_id, polity_id)
        if prior is None or subsequent is None:
            continue
        drift = prior.symmetric_difference(subsequent).area
        threshold = max(0.05, prior.area * 0.01)
        if drift <= threshold:
            continue
        template = first_bound_feature(frame_docs, bindings, before_frame_id, polity_id)
        if template is None:
            continue
        stabilized_geometry = prior
        if polity_id in {"xihan", "xin", "donghan", "caowei"}:
            stabilized_geometry = cleaned_shape(stabilized_geometry.difference(WESTERN_REGIONS_CORE_AOI))
            if stabilized_geometry.is_empty:
                continue
        replace_polity_geometry(
            frame_docs,
            bindings,
            frame_id=after_frame_id,
            event=event,
            polity_id=polity_id,
            geometry=stabilized_geometry,
            template=template,
            polities=polities,
            assertion=assertion,
            suffix=f"stable-continues-{after_frame_id}",
            geometry_basis=f"declared-continues-stabilized-from-{before_frame_id}",
            source_components=[source_component(template, before_frame_id)],
            rule_id="stable-continues-polity-through-event",
            display_priority=1480,
        )


def apply_qin_zhao_successor_allocation(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-002--230"
    after_frame_id = "researched-349--228-qin-zhao-after"
    assertions = assertions_by_polity(event)
    zhao = bound_geometry(frame_docs, bindings, before_frame_id, "warring_zhao")
    qin_template = first_bound_feature(frame_docs, bindings, after_frame_id, "qin")
    if zhao is None or qin_template is None:
        return
    remove_state_assertion_features_for_event(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event_id=str(event.get("id")),
        polity_ids={"qin", "dai_zhao"},
    )
    dai = bound_geometry(frame_docs, bindings, after_frame_id, "dai_zhao")
    qin_gain = cleaned_shape(zhao if dai is None else zhao.difference(dai))
    if qin_gain.is_empty:
        qin_gain = zhao
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="qin",
        geometry=qin_gain,
        template=qin_template,
        polities=polities,
        assertion=assertions.get("qin", {}),
        suffix="zhao-main-successor",
        geometry_basis="warring-zhao-before-state-minus-reviewed-dai-remnant",
        source_components=[source_component(qin_template, after_frame_id)],
        rule_id="qin-zhao-successor-allocation--228",
        display_priority=1500,
    )


def apply_chengjia_transition_contract(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    before_frame_id = "researched-331-25-guangwu"
    assertions = assertions_by_polity(event)
    source = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Cheng Han",
        source_year=306,
        target_year=25,
        feature_id="state-source-chengjia-shu-template",
        name_zh="成家",
        name_en="Chengjia",
        basis=STATE_RULE_BY_ID["chengjia-shu-continuity-25-36"]["basisZh"],
        geometry_basis="adjacent-cheng-han-source-row-306-clipped-to-shu-aoi-for-chengjia",
        display_priority=1500,
    )
    geometry = cleaned_shape(shape(source["geometry"]).intersection(CHENGJIA_SHU_AOI))
    if geometry.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=before_frame_id,
        event=event,
        polity_id="donghan",
        geometry=geometry,
        polities=polities,
        assertion=assertions.get("donghan", {}),
        suffix="without-chengjia-shu",
        geometry_basis="donghan-before-unification-minus-chengjia-shu-aoi",
        rule_id="chengjia-shu-continuity-25-36",
        display_priority=1450,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=before_frame_id,
        event=event,
        polity_id="chengjia",
        geometry=geometry,
        template=source,
        polities=polities,
        assertion=assertions.get("chengjia", {}),
        suffix="shu-before-unification",
        geometry_basis="adjacent-cheng-han-source-row-306-clipped-to-shu-aoi-for-chengjia",
        source_components=[source_component(source, "cliopatria-source-306")],
        rule_id="chengjia-shu-continuity-25-36",
        display_priority=1510,
    )


def apply_cheng_han_founding_contract(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    after_frame_id = "researched-412-304-han-zhao-after"
    assertions = assertions_by_polity(event)
    source = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Cheng Han",
        source_year=306,
        target_year=304,
        feature_id="state-source-cheng-han-304-template",
        name_zh="成汉",
        name_en="Cheng Han",
        basis=STATE_RULE_BY_ID["cheng-han-founding-304"]["basisZh"],
        geometry_basis="adjacent-cheng-han-source-row-306-clipped-to-shu-core-aoi",
        display_priority=1510,
    )
    geometry = cleaned_shape(shape(source["geometry"]).intersection(CHENG_HAN_CORE_AOI))
    if geometry.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="xijin",
        geometry=geometry,
        polities=polities,
        assertion=assertions.get("xijin", {}),
        suffix="without-cheng-han-shu",
        geometry_basis="xijin-after-304-minus-cheng-han-source-core",
        rule_id="cheng-han-founding-304",
        display_priority=1450,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="cheng_han",
        geometry=geometry,
        template=source,
        polities=polities,
        assertion=assertions.get("cheng_han", {}),
        suffix="founding-shu-core",
        geometry_basis="adjacent-cheng-han-source-row-306-clipped-to-shu-core-aoi",
        source_components=[source_component(source, "cliopatria-source-306")],
        rule_id="cheng-han-founding-304",
        display_priority=1510,
    )


def apply_hanzhao_changan_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-075-311"
    after_frame_id = "researched-439-316-hanzhao-after-western-jin"
    assertions = assertions_by_polity(event)
    xijin = bound_geometry(frame_docs, bindings, before_frame_id, "xijin")
    template = first_bound_feature(frame_docs, bindings, after_frame_id, "han_zhao")
    if xijin is None or template is None:
        return
    transfer = cleaned_shape(xijin.intersection(CHANGAN_TRANSFER_AOI))
    if transfer.is_empty:
        return
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="han_zhao",
        geometry=transfer,
        template=template,
        polities=polities,
        assertion=assertions.get("han_zhao", {}),
        suffix="changan-316",
        geometry_basis="western-jin-before-state-clipped-to-changan-transfer-aoi",
        source_components=[source_component(template, after_frame_id)],
        rule_id="hanzhao-changan-transfer-316",
        display_priority=1510,
    )


def apply_liubei_hanzhong_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-344-215-xiang-river"
    after_frame_id = "researched-345-219-hanzhong"
    assertions = assertions_by_polity(event)
    cao_before = bound_geometry(frame_docs, bindings, before_frame_id, "cao_cao_regime")
    liubei_template = first_bound_feature(frame_docs, bindings, after_frame_id, "liubei_regime")
    if cao_before is None or liubei_template is None:
        return
    transfer = cleaned_shape(cao_before.intersection(HANZHONG_TRANSFER_AOI))
    if transfer.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="cao_cao_regime",
        geometry=transfer,
        polities=polities,
        assertion=assertions.get("cao_cao_regime", {}),
        suffix="minus-hanzhong",
        geometry_basis="cao-cao-before-state-minus-hanzhong-transfer-aoi",
        rule_id="hanzhong-transfer-219",
        display_priority=1450,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="liubei_regime",
        geometry=transfer,
        template=liubei_template,
        polities=polities,
        assertion=assertions.get("liubei_regime", {}),
        suffix="hanzhong",
        geometry_basis="cao-cao-before-state-clipped-to-hanzhong-transfer-aoi",
        source_components=[source_component(liubei_template, after_frame_id)],
        rule_id="hanzhong-transfer-219",
        display_priority=1510,
    )


def apply_wanyan_jurchen_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-427-1113-liao-jurchen-before"
    after_frame_id = "researched-428-1114-wanyan-jurchen-after"
    assertions = assertions_by_polity(event)
    liao_before = bound_geometry(frame_docs, bindings, before_frame_id, "liao")
    template = first_bound_feature(frame_docs, bindings, after_frame_id, "wanyan_jurchen_regime") or first_bound_feature(frame_docs, bindings, after_frame_id, "liao")
    if liao_before is None or template is None:
        return
    transfer = cleaned_shape(liao_before.intersection(JURCHEN_LIAO_SOURCE_AOI))
    if transfer.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="liao",
        geometry=transfer,
        polities=polities,
        assertion=assertions.get("liao", {}),
        suffix="minus-wanyan-core",
        geometry_basis="liao-before-state-minus-wanyan-jurchen-aoi",
        rule_id="wanyan-jurchen-inside-liao-1114",
        display_priority=1450,
    )
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="wanyan_jurchen_regime",
        geometry=transfer,
        template=template,
        polities=polities,
        assertion=assertions.get("wanyan_jurchen_regime", {}),
        suffix="inside-liao-core",
        geometry_basis="liao-before-state-clipped-to-wanyan-jurchen-aoi",
        source_components=[source_component(template, after_frame_id)],
        rule_id="wanyan-jurchen-inside-liao-1114",
        display_priority=1510,
    )


def apply_xiwei_successor_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-485-534-eastern-wei-after-split"
    after_frame_id = "researched-121-535"
    assertions = assertions_by_polity(event)
    guanzhong = bound_geometry(frame_docs, bindings, before_frame_id, "guanzhong_yuwen_regime")
    dongwei = bound_geometry(frame_docs, bindings, before_frame_id, "dongwei")
    template = first_bound_feature(frame_docs, bindings, after_frame_id, "xiwei") or first_bound_feature(frame_docs, bindings, before_frame_id, "guanzhong_yuwen_regime")
    if guanzhong is None or template is None:
        return
    if dongwei is not None:
        guanzhong = cleaned_shape(guanzhong.difference(dongwei))
    if guanzhong.is_empty:
        return
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="xiwei",
        geometry=guanzhong,
        template=template,
        polities=polities,
        assertion=assertions.get("xiwei", {}),
        suffix="successor-guanzhong",
        geometry_basis="xiwei-successor-geometry-from-534-guanzhong-yuwen-regime",
        source_components=[source_component(template, after_frame_id)],
        rule_id="guanzhong-yuwen-transition-534-535",
        display_priority=1510,
    )


def apply_dongjin_former_liang_continuity(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-439-316-hanzhao-after-western-jin"
    after_frame_id = "researched-445-317-former-liang"
    assertions = assertions_by_polity(event)
    former_liang = bound_geometry(frame_docs, bindings, before_frame_id, "former_liang")
    template = first_bound_feature(frame_docs, bindings, before_frame_id, "former_liang") or first_bound_feature(frame_docs, bindings, after_frame_id, "former_liang")
    if former_liang is None or template is None:
        return
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="former_liang",
        geometry=former_liang,
        template=template,
        polities=polities,
        assertion=assertions.get("former_liang", {}),
        suffix="stable-317",
        geometry_basis="declared-former-liang-continuity-stabilized-from-316-before-frame",
        source_components=[source_component(template, before_frame_id)],
        rule_id="stable-continues-polity-through-event",
        display_priority=1510,
    )


def apply_jingkang_southern_song_successor(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    after_frame_id = "researched-432-1127-jingkang-after"
    assertions = assertions_by_polity(event)
    source = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Southern Song",
        source_year=1139,
        target_year=1127,
        feature_id="state-source-nansong-1127-template",
        name_zh="南宋",
        name_en="Southern Song",
        basis=STATE_RULE_BY_ID["jingkang-southern-song-successor-1127"]["basisZh"],
        geometry_basis="adjacent-southern-song-source-row-1139-1240-carried-back-to-1127",
        display_priority=1520,
    )
    geometry = cleaned_shape(shape(source["geometry"]).intersection(NANSONG_POST_JINGKANG_AOI))
    if geometry.is_empty:
        return
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="nansong",
        geometry=geometry,
        template=source,
        polities=polities,
        assertion=assertions.get("nansong", {}),
        suffix="post-jingkang",
        geometry_basis="adjacent-southern-song-source-row-1139-1240-carried-back-to-1127",
        source_components=[source_component(source, "cliopatria-source-1139")],
        rule_id="jingkang-southern-song-successor-1127",
        display_priority=1520,
    )


def apply_zhongdu_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    before_frame_id = "researched-238-1214"
    after_frame_id = "researched-239-1215"
    assertions = assertions_by_polity(event)
    jin_before = bound_geometry(frame_docs, bindings, before_frame_id, "jindyn")
    mongol_current = bound_geometry(frame_docs, bindings, after_frame_id, "mongol_empire")
    template = first_bound_feature(frame_docs, bindings, after_frame_id, "mongol_empire")
    if jin_before is None or mongol_current is None or template is None:
        return
    next_mongol = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Mongol Empire",
        source_year=1216,
        target_year=1215,
        feature_id="state-source-mongol-1216-template",
        name_zh="蒙古帝国",
        name_en="Mongol Empire",
        basis=STATE_RULE_BY_ID["zhongdu-transfer-1215"]["basisZh"],
        geometry_basis="adjacent-mongol-source-row-1216-1219-increment",
        display_priority=1510,
    )
    transfer = cleaned_shape(shape(next_mongol["geometry"]).difference(mongol_current).intersection(jin_before).intersection(ZHONGDU_TRANSFER_AOI))
    if transfer.is_empty:
        transfer = cleaned_shape(jin_before.intersection(ZHONGDU_TRANSFER_AOI))
    if transfer.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="jindyn",
        geometry=transfer,
        polities=polities,
        assertion=assertions.get("jindyn", {}),
        suffix="minus-zhongdu",
        geometry_basis="jindyn-before-state-minus-zhongdu-transfer",
        rule_id="zhongdu-transfer-1215",
        display_priority=1450,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="mongol_empire",
        geometry=transfer,
        template=template,
        polities=polities,
        assertion=assertions.get("mongol_empire", {}),
        suffix="zhongdu-transfer",
        geometry_basis="adjacent-mongol-source-increment-clipped-to-jin-before-state-and-zhongdu-aoi",
        source_components=[source_component(template, after_frame_id), source_component(next_mongol, "cliopatria-source-1216")],
        rule_id="zhongdu-transfer-1215",
        display_priority=1510,
    )


def apply_linan_fall_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    before_frame_id = "researched-251-1275"
    after_frame_id = "researched-436-1276-yuan-linan-after"
    assertions = assertions_by_polity(event)
    before_source = source_feature_for_state_rule(
        rows_by_name=rows_by_name,
        zh_cache=zh_cache,
        source_name="Southern Song",
        source_year=1275,
        target_year=1275,
        feature_id="state-source-nansong-1275-template",
        name_zh="南宋",
        name_en="Southern Song",
        basis=STATE_RULE_BY_ID["linan-fall-1276"]["basisZh"],
        geometry_basis="southern-song-source-row-1272-1278-restored-for-linan-before",
        display_priority=1520,
    )
    before_geometry = cleaned_shape(shape(before_source["geometry"]))
    before_template = first_bound_feature(frame_docs, bindings, before_frame_id, "nansong") or before_source
    after_template = first_bound_feature(frame_docs, bindings, after_frame_id, "nansong") or before_source
    yuan_template = first_bound_feature(frame_docs, bindings, after_frame_id, "yuan")
    if before_geometry.is_empty or yuan_template is None:
        return
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=before_frame_id,
        event=event,
        polity_id="nansong",
        geometry=before_geometry,
        template=before_template,
        polities=polities,
        assertion=assertions.get("nansong", {}),
        suffix="linan-before-restored",
        geometry_basis="southern-song-source-row-1272-1278-restored-for-linan-before",
        source_components=[source_component(before_source, "cliopatria-source-1275")],
        rule_id="linan-fall-1276",
        display_priority=1520,
    )
    remnant = cleaned_shape(before_geometry.intersection(NANSONG_POST_LINAN_REMNANT_AOI))
    transfer = cleaned_shape(before_geometry.difference(remnant))
    if remnant.is_empty or transfer.is_empty:
        return
    replace_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="nansong",
        geometry=remnant,
        template=after_template,
        polities=polities,
        assertion=assertions.get("nansong", {}),
        suffix="post-linan-remnant",
        geometry_basis="southern-song-before-state-clipped-to-fujian-guangdong-remnant-aoi",
        source_components=[source_component(before_source, "cliopatria-source-1275")],
        rule_id="linan-fall-1276",
        display_priority=1530,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="yuan",
        geometry=transfer,
        template=yuan_template,
        polities=polities,
        assertion=assertions.get("yuan", {}),
        suffix="linan-transfer",
        geometry_basis="southern-song-before-state-minus-post-linan-remnant-aoi",
        source_components=[source_component(before_source, "cliopatria-source-1275"), source_component(yuan_template, after_frame_id)],
        rule_id="linan-fall-1276",
        display_priority=1520,
    )


def apply_beijing_fall_dashun_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-287-1643"
    after_frame_id = "researched-458-1644-post-beijing-fall"
    assertions = assertions_by_polity(event)
    ming_before = bound_geometry(frame_docs, bindings, before_frame_id, "ming")
    template = first_bound_feature(frame_docs, bindings, after_frame_id, "dashun")
    if ming_before is None or template is None:
        return
    transfer = cleaned_shape(ming_before.intersection(BEIJING_FALL_DASHUN_AOI))
    if transfer.is_empty:
        return
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="dashun",
        geometry=transfer,
        template=template,
        polities=polities,
        assertion=assertions.get("dashun", {}),
        suffix="beijing-north-china",
        geometry_basis="ming-before-state-clipped-to-beijing-fall-dashun-aoi",
        source_components=[source_component(template, after_frame_id)],
        rule_id="beijing-fall-dashun-1644",
        display_priority=1510,
    )


def apply_yangzhou_nanming_loss(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-459-1644-hongguang-founding"
    after_frame_id = "researched-289-1645"
    assertions = assertions_by_polity(event)
    nanming_before = bound_geometry(frame_docs, bindings, before_frame_id, "nanming")
    qing_template = first_bound_feature(frame_docs, bindings, after_frame_id, "qing")
    if nanming_before is None or qing_template is None:
        return
    transfer = cleaned_shape(nanming_before.intersection(YANGZHOU_NANJING_AOI))
    if transfer.is_empty:
        return
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="nanming",
        geometry=transfer,
        polities=polities,
        assertion=assertions.get("nanming", {}),
        suffix="minus-yangzhou-nanjing",
        geometry_basis="southern-ming-after-source-minus-yangzhou-nanjing-aoi",
        rule_id="yangzhou-nanming-loss-1645",
        display_priority=1460,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="qing",
        geometry=transfer,
        template=qing_template,
        polities=polities,
        assertion=assertions.get("qing", {}),
        suffix="yangzhou-nanjing-transfer",
        geometry_basis="southern-ming-before-state-clipped-to-yangzhou-nanjing-aoi",
        source_components=[source_component(qing_template, after_frame_id)],
        rule_id="yangzhou-nanming-loss-1645",
        display_priority=1510,
    )


def apply_hong_kong_treaty_transfer(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    event: dict[str, Any],
    polities: dict[str, dict[str, Any]],
) -> None:
    before_frame_id = "researched-304-1840"
    after_frame_id = "researched-305-1842"
    assertions = assertions_by_polity(event)
    qing_before = bound_geometry(frame_docs, bindings, before_frame_id, "qing")
    british_template = first_bound_feature(frame_docs, bindings, after_frame_id, "british_empire")
    qing_template = first_bound_feature(frame_docs, bindings, after_frame_id, "qing")
    if qing_before is None or british_template is None or qing_template is None:
        return
    transfer = cleaned_shape(qing_before.intersection(HONG_KONG_TRANSFER_AOI))
    if transfer.is_empty:
        return
    remove_state_assertion_features_for_event(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event_id=str(event.get("id")),
        polity_ids={"british_empire"},
    )
    subtract_geometry_from_polity(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="qing",
        geometry=transfer,
        polities=polities,
        assertion=assertions.get("qing", {}),
        suffix="minus-hong-kong",
        geometry_basis="qing-after-source-minus-hong-kong-treaty-aoi",
        rule_id="nanjing-treaty-hong-kong-1842",
        display_priority=1460,
    )
    add_polity_geometry(
        frame_docs,
        bindings,
        frame_id=after_frame_id,
        event=event,
        polity_id="british_empire",
        geometry=transfer,
        template=british_template,
        polities=polities,
        assertion=assertions.get("british_empire", {}),
        suffix="hong-kong",
        geometry_basis="qing-before-state-clipped-to-hong-kong-treaty-aoi",
        source_components=[source_component(qing_template, after_frame_id), source_component(british_template, after_frame_id)],
        rule_id="nanjing-treaty-hong-kong-1842",
        display_priority=1510,
    )


def apply_contract_specific_transition_repairs(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    events: list[dict[str, Any]],
    polities: dict[str, dict[str, Any]],
    rows_by_name: dict[str, list[tuple[int, dict[str, Any]]]],
    zh_cache: dict[str, str],
) -> None:
    handlers = {
        "event_qin_zhao_conquest": lambda event: apply_qin_zhao_successor_allocation(frame_docs, bindings, event, polities),
        "event_donghan_002": lambda event: apply_chengjia_transition_contract(frame_docs, bindings, event, polities, rows_by_name, zh_cache),
        "event_donghan_029": lambda event: apply_liubei_hanzhong_transfer(frame_docs, bindings, event, polities),
        "event_cheng_han_founding": lambda event: apply_cheng_han_founding_contract(frame_docs, bindings, event, polities, rows_by_name, zh_cache),
        "event_xijin_009": lambda event: apply_hanzhao_changan_transfer(frame_docs, bindings, event, polities),
        "event_dongjin_001": lambda event: apply_dongjin_former_liang_continuity(frame_docs, bindings, event, polities),
        "event_liao_009": lambda event: apply_wanyan_jurchen_transfer(frame_docs, bindings, event, polities),
        "event_xiwei_001": lambda event: apply_xiwei_successor_transfer(frame_docs, bindings, event, polities),
        "event_jindyn_004": lambda event: apply_jingkang_southern_song_successor(frame_docs, bindings, event, polities, rows_by_name, zh_cache),
        "event_jindyn_012": lambda event: apply_zhongdu_transfer(frame_docs, bindings, event, polities, rows_by_name, zh_cache),
        "event_yuan_linan_fall": lambda event: apply_linan_fall_transfer(frame_docs, bindings, event, polities, rows_by_name, zh_cache),
        "event_ming_029": lambda event: apply_beijing_fall_dashun_transfer(frame_docs, bindings, event, polities),
        "event_nanming_002": lambda event: apply_yangzhou_nanming_loss(frame_docs, bindings, event, polities),
        "event_qing_025": lambda event: apply_hong_kong_treaty_transfer(frame_docs, bindings, event, polities),
    }
    for event_id, handler in handlers.items():
        event = event_by_id(events, event_id)
        if event is not None:
            handler(event)
    for event in events:
        if event.get("territoryChange", {}).get("mode") == "requires-before-after":
            stabilize_declared_continuity(frame_docs, bindings, event=event, polities=polities)


def apply_state_assertion_derived_repairs(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    events: list[dict[str, Any]],
    polities: dict[str, dict[str, Any]],
) -> None:
    for event in events:
        views = event.get("mapViews")
        change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else None
        if not isinstance(views, dict) or not isinstance(change, dict):
            continue
        before = views.get("before")
        after = views.get("after")
        assertions = change.get("stateAssertions")
        if not isinstance(before, dict) or not isinstance(after, dict) or not isinstance(assertions, list):
            continue
        before_frame_id = before.get("frameId")
        after_frame_id = after.get("frameId")
        if not isinstance(before_frame_id, str) or not isinstance(after_frame_id, str):
            continue
        assertion_by_polity = {
            assertion.get("polityId"): assertion
            for assertion in assertions
            if isinstance(assertion, dict) and isinstance(assertion.get("polityId"), str)
        }

        # First preserve explicitly declared continuity when one side is missing.
        for polity_id, assertion in assertion_by_polity.items():
            if assertion.get("change") != "continues":
                continue
            prior = bound_geometry(frame_docs, bindings, before_frame_id, polity_id)
            subsequent = bound_geometry(frame_docs, bindings, after_frame_id, polity_id)
            if prior is None and subsequent is not None:
                clone_continuity_state(
                    frame_docs,
                    bindings,
                    source_frame_id=after_frame_id,
                    target_frame_id=before_frame_id,
                    polity_id=polity_id,
                    event=event,
                    polities=polities,
                    assertion=assertion,
                )
            elif subsequent is None and prior is not None:
                clone_continuity_state(
                    frame_docs,
                    bindings,
                    source_frame_id=before_frame_id,
                    target_frame_id=after_frame_id,
                    polity_id=polity_id,
                    event=event,
                    polities=polities,
                    assertion=assertion,
                )

        # Then enforce ceases/successor handoff contracts and remove stale after-state predecessors.
        for polity_id, assertion in assertion_by_polity.items():
            if assertion.get("change") != "ceases":
                continue
            prior = bound_geometry(frame_docs, bindings, before_frame_id, polity_id)
            if prior is None:
                continue
            successors = [item for item in assertion.get("successorPolityIds", []) if isinstance(item, str)]
            minimum = float(assertion.get("minSuccessorCoverage") or 0.0)
            if successors and minimum > 0.0:
                after_predecessor_ids = bound_feature_ids(bindings, after_frame_id, polity_id)
                for successor_id in successors:
                    successor_ids = bound_feature_ids(bindings, after_frame_id, successor_id)
                    successor_geometry = bound_geometry(frame_docs, bindings, after_frame_id, successor_id)
                    uncovered = prior if successor_geometry is None else cleaned_shape(prior.difference(successor_geometry))
                    if uncovered.is_empty or uncovered.area < EPSILON:
                        continue
                    template = first_bound_feature(frame_docs, bindings, after_frame_id, successor_id) or first_bound_feature(frame_docs, bindings, before_frame_id, polity_id)
                    if template is None:
                        continue
                    add_assertion_derived_feature(
                        frame_docs,
                        bindings,
                        frame_id=after_frame_id,
                        event=event,
                        polity_id=successor_id,
                        geometry=uncovered,
                        template=template,
                        polities=polities,
                        assertion=assertion,
                        suffix=f"successor-{polity_id}-to-{successor_id}-{after_frame_id}",
                        geometry_basis=f"state-assertion-successor-coverage-from-{before_frame_id}-{polity_id}",
                        source_components=[source_component(template, after_frame_id)],
                    )
            unbind_polity_from_frame(frame_docs, bindings, after_frame_id, polity_id)

        # Finally, if a declared gainer is still not larger but the same event has
        # a concrete loss delta, carry that delta into the gainer.
        loss_deltas: list[tuple[str, Any, dict[str, Any]]] = []
        for losing_id, assertion in assertion_by_polity.items():
            if assertion.get("change") != "loses-area":
                continue
            prior = bound_geometry(frame_docs, bindings, before_frame_id, losing_id)
            subsequent = bound_geometry(frame_docs, bindings, after_frame_id, losing_id)
            if prior is None or subsequent is None:
                continue
            delta = cleaned_shape(prior.difference(subsequent))
            if not delta.is_empty and delta.area > EPSILON:
                loss_deltas.append((losing_id, delta, assertion))
        if not loss_deltas:
            continue
        for gaining_id, assertion in assertion_by_polity.items():
            if assertion.get("change") != "gains-area":
                continue
            prior = bound_geometry(frame_docs, bindings, before_frame_id, gaining_id)
            subsequent = bound_geometry(frame_docs, bindings, after_frame_id, gaining_id)
            old_area = prior.area if prior is not None else 0.0
            new_area = subsequent.area if subsequent is not None else 0.0
            if subsequent is not None and new_area > old_area + EPSILON:
                continue
            gain_ids = bound_feature_ids(bindings, after_frame_id, gaining_id)
            delta_union = unary_union([delta for _, delta, _ in loss_deltas])
            if delta_union.is_empty or delta_union.area < EPSILON:
                continue
            template = first_bound_feature(frame_docs, bindings, after_frame_id, gaining_id)
            if template is None:
                continue
            add_assertion_derived_feature(
                frame_docs,
                bindings,
                frame_id=after_frame_id,
                event=event,
                polity_id=gaining_id,
                geometry=delta_union,
                template=template,
                polities=polities,
                assertion=assertion,
                suffix=f"gain-{gaining_id}-{after_frame_id}",
                geometry_basis=f"state-assertion-gain-from-declared-loss-delta-{before_frame_id}",
                source_components=[source_component(template, after_frame_id)],
            )


def enforce_frame_topology_after_assertion_repairs(
    frame_docs: dict[str, dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    frame_ids: set[str] | None = None,
) -> None:
    target_items = frame_docs.items() if frame_ids is None else ((frame_id, frame_docs[frame_id]) for frame_id in sorted(frame_ids) if frame_id in frame_docs)
    for frame_id, doc in target_items:
        features, _ = map_fact_builder.enforce_non_overlap(with_render_priorities(doc.get("features", [])))
        doc["features"] = clean_rendered_features(features)
        present_ids = {feature.get("properties", {}).get("id") for feature in doc["features"]}
        for key in list(bindings):
            if key[0] == frame_id and key[1] not in present_ids:
                bindings.pop(key, None)


def frames_with_assertion_derived_features(frame_docs: dict[str, dict[str, Any]]) -> set[str]:
    return {
        frame_id
        for frame_id, doc in frame_docs.items()
        for feature in doc.get("features", [])
        if feature.get("properties", {}).get("temporalStatus") == "state-assertion-derived"
    }


def build_political_state_chain(
    *,
    frame_docs: dict[str, dict[str, Any]],
    frame_records: list[dict[str, Any]],
    bindings: dict[tuple[str, str], set[str]],
    events: list[dict[str, Any]],
) -> dict[str, Any]:
    frames: list[dict[str, Any]] = []
    for record in frame_records:
        frame_id = record["id"]
        collection = frame_docs[frame_id]
        polities: list[dict[str, Any]] = []
        frame_rule_ids: set[str] = set()
        for feature in collection.get("features", []):
            props = feature.get("properties", {})
            if props.get("historicalContext") != "china":
                continue
            feature_id = str(props.get("id"))
            polity_ids = sorted(bindings.get((frame_id, feature_id), set()))
            rule_ids = sorted(tagged_rule_ids(feature))
            frame_rule_ids.update(rule_ids)
            polities.append(
                {
                    "featureId": feature_id,
                    "polityIds": polity_ids,
                    "nameZh": props.get("nameZh"),
                    "polityDisplayNameZh": props.get("polityDisplayNameZh"),
                    "sourceName": props.get("sourceName"),
                    "sourceRecordId": props.get("sourceRecordId"),
                    "sourceValidFrom": props.get("sourceValidFrom"),
                    "sourceValidTo": props.get("sourceValidTo"),
                    "temporalStatus": props.get("temporalStatus"),
                    "geometryBasis": props.get("geometryBasis"),
                    "stateChainRuleIds": rule_ids,
                    **geometry_summary(feature),
                }
            )
        frames.append(
            {
                "frameId": frame_id,
                "snapshotYear": record["snapshotYear"],
                "snapshotSequenceInYear": record["snapshotSequenceInYear"],
                "generationMode": record["generationMode"],
                "stateChainRuleIds": sorted(frame_rule_ids),
                "chinaPolityStates": polities,
            }
        )

    transitions: list[dict[str, Any]] = []
    for event in events:
        views = event.get("mapViews")
        if not isinstance(views, dict):
            continue
        before = views.get("before")
        after = views.get("after")
        if not isinstance(before, dict) or not isinstance(after, dict):
            continue
        before_frame_id = before.get("frameId")
        after_frame_id = after.get("frameId")
        if not isinstance(before_frame_id, str) or not isinstance(after_frame_id, str):
            continue
        represented = unique(list(before.get("representedPolityIds") or []) + list(after.get("representedPolityIds") or []))
        changed: list[dict[str, Any]] = []
        for polity_id in represented:
            left = bound_geometry(frame_docs, bindings, before_frame_id, polity_id)
            right = bound_geometry(frame_docs, bindings, after_frame_id, polity_id)
            if not geometry_changed(left, right):
                continue
            changed.append(
                {
                    "polityId": polity_id,
                    "derivedChange": derived_change_kind(left, right),
                    "beforeAreaDeg2": round(float(left.area), 6) if left is not None else 0,
                    "afterAreaDeg2": round(float(right.area), 6) if right is not None else 0,
                }
            )
        territory_change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
        transitions.append(
            {
                "eventId": event.get("id"),
                "nameZh": event.get("nameZh"),
                "year": event.get("year"),
                "sequenceInYear": event.get("sequenceInYear", 0),
                "beforeFrameId": before_frame_id,
                "afterFrameId": after_frame_id,
                "territoryChangeMode": territory_change.get("mode"),
                "declaredStateAssertions": territory_change.get("stateAssertions", []),
                "allowedConcurrentChanges": territory_change.get("allowedConcurrentChanges", []),
                "derivedChangedPolities": changed,
                "auditStatus": "declared" if territory_change.get("stateAssertions") else "derived-needs-human-assertion",
            }
        )

    return {
        "schemaVersion": 1,
        "titleZh": "中国历史政权状态链 v1",
        "purposeZh": "作为历史地图帧的生成与审计中间层：先声明跨帧政权状态和例外来源规则，再派生 GeoJSON 地图帧与 canonical polity binding。",
        "sourcePolicyZh": "优先使用 Cliopatria 同年来源行；当来源行缺口或来源时间滞后会造成明显违背史实的政权消失/错位时，只允许使用相邻来源行、来源行差分、同年/相邻来源组件合成，并在 feature 与本状态链中披露。",
        "forbiddenGeometryPolicyZh": "状态链规则不得输出首都缓冲、矩形领地或无来源包络。河套/河西 AOI 仅作为抽取来源多边形增量的裁剪掩膜，不能单独成为疆域几何。",
        "stateRules": STATE_CHAIN_RULES,
        "derivationMasks": {
            "lingnanAoi": mapping(LINGNAN_AOI),
            "hetaoAoi": mapping(HETAO_AOI),
            "hexiCorridorAoi": mapping(HEXI_CORRIDOR_AOI),
            "westernRegionsAoi": mapping(WESTERN_REGIONS_AOI),
            "westernRegionsCoreAoi": mapping(WESTERN_REGIONS_CORE_AOI),
            "jingzhouTransferAoi": mapping(JINGZHOU_TRANSFER_AOI),
            "chengjiaShuAoi": mapping(CHENGJIA_SHU_AOI),
            "chengHanCoreAoi": mapping(CHENG_HAN_CORE_AOI),
            "changanTransferAoi": mapping(CHANGAN_TRANSFER_AOI),
            "hanzhongTransferAoi": mapping(HANZHONG_TRANSFER_AOI),
            "jurchenLiaoSourceAoi": mapping(JURCHEN_LIAO_SOURCE_AOI),
            "zhongduTransferAoi": mapping(ZHONGDU_TRANSFER_AOI),
            "nansongPostJingkangAoi": mapping(NANSONG_POST_JINGKANG_AOI),
            "nansongPostLinanRemnantAoi": mapping(NANSONG_POST_LINAN_REMNANT_AOI),
            "beijingFallDashunAoi": mapping(BEIJING_FALL_DASHUN_AOI),
            "yangzhouNanjingAoi": mapping(YANGZHOU_NANJING_AOI),
            "hongKongTransferAoi": mapping(HONG_KONG_TRANSFER_AOI),
            "noticeZh": "AOI 只用于从相邻 Cliopatria 来源行或已审校控制状态中抽取/拆分增量，最终地图 feature 保留 sourceComponents 与 geometryBasis；AOI 本身不得作为输出疆界。",
        },
        "frames": frames,
        "transitions": transitions,
        "qa": {
            "frameCount": len(frames),
            "transitionCount": len(transitions),
            "framesWithStateRules": sum(1 for frame in frames if frame["stateChainRuleIds"]),
            "derivedTransitionsNeedingHumanAssertion": sum(1 for row in transitions if row["auditStatus"] != "declared"),
        },
    }


def repair_presence_periods(period_doc: dict[str, Any]) -> dict[str, Any]:
    repaired = copy.deepcopy(period_doc)
    for period in repaired.get("periods", []):
        if period.get("id") == "former-yan-jin-350-371":
            period["endYear"] = 370
            period["endSequenceInYear"] = 10
            period["endInclusive"] = False
            period["historicalBasis"] = (
                "前燕在350年相关全图中存在；370年王猛攻克邺城、前燕覆亡，故连续显示期止于同年前秦灭前燕后的后相位之前。"
            )
    return repaired


def repair_missing_territory_change(events: list[dict[str, Any]]) -> None:
    basis_by_id = {
        "event_beiwei_001": "386年拓跋珪建立北魏，本条当前地图采用建国后政局快照；建国前后的完整状态合同仍需后续单独审校。",
        "event_qing_001": "1583年起努尔哈赤统一女真的过程在当前事件图中显示建州女真起兵核心；不将其单一开始年误画成已完成的稳定疆域交接。",
        "event_qing_002": "1616年建立后金，当前地图采用建国后政局快照；建国前女真诸部整合过程需后续更细状态合同表达。",
    }
    for event in events:
        if event.get("id") in basis_by_id and not isinstance(event.get("territoryChange"), dict):
            event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis_by_id[event["id"]]}
        if event.get("id") == "event_qin_016":
            views = event.get("mapViews")
            if isinstance(views, dict):
                for view_key in ("default", "after"):
                    view = views.get(view_key)
                    if isinstance(view, dict):
                        remove_view_polity(view, "qin")
        if event.get("id") == "event_qin_chu_conquest":
            views = event.get("mapViews")
            before = views.get("before") if isinstance(views, dict) else None
            if isinstance(before, dict):
                add_represented_polity(before, "warring_yan")
        if event.get("id") == "event_qin_yan_dai_conquest":
            views = event.get("mapViews")
            before = views.get("before") if isinstance(views, dict) else None
            if isinstance(before, dict):
                add_represented_polity(before, "warring_qi")
        if event.get("id") == "event_qing_005":
            current_change = event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {}
            if not current_change.get("stateAssertions"):
                before = {
                    "id": "event_qing_005-before",
                    "label": "松锦之战前",
                    "year": 1640,
                    "snapshotYear": 1640,
                    "snapshotSequenceInYear": 0,
                    "frameId": "researched-286-1640",
                    "focusPolityIds": ["qing", "ming"],
                    "representedPolityIds": ["ming", "qing"],
                }
                after = {
                    "id": "event_qing_005-after",
                    "label": "松锦之战后",
                    "year": 1642,
                    "snapshotYear": 1642,
                    "snapshotSequenceInYear": 10,
                    "frameId": "researched-461-1642-songjin-after",
                    "focusPolityIds": ["qing", "ming"],
                    "representedPolityIds": ["ming", "qing"],
                }
                event["territoryChange"] = {
                    "mode": "requires-before-after",
                    "basisZh": "1640—1642年松锦之战后，明朝辽西防线被击破，清取得关外战略主动；以1640战前与1642战后两张完整政局图表达。",
                }
                event["mapViews"] = {"default": after, "before": before, "after": after}


def ensure_frontier_polities(polities: list[dict[str, Any]]) -> None:
    if any(row.get("id") == "xiyu_duhufu" for row in polities):
        return
    polities.append(
        {
            "id": "xiyu_duhufu",
            "nameZh": "西域都护府",
            "nameEn": "Protectorate of the Western Regions",
            "startYear": -60,
            "endYear": 107,
            "dynastyId": "han",
            "color": "#8A7F4D",
            "chgisRegions": [],
            "note": "西汉宣帝神爵二年（前60）设置的西域军政机构；东汉经班超经营一度恢复。地图中作为 frontier/protectorate 状态显示，不等同内地郡县核心疆域。",
        }
    )


def repair_state_assertions(events: list[dict[str, Any]]) -> None:
    for event in events:
        event_id = event.get("id")
        contract = STATE_ASSERTIONS_BY_EVENT.get(event_id)
        change = copy.deepcopy(event.get("territoryChange") if isinstance(event.get("territoryChange"), dict) else {})
        existing_assertions = change.get("stateAssertions")
        has_existing_assertions = isinstance(existing_assertions, list) and bool(existing_assertions)
        if contract and not has_existing_assertions:
            if contract.get("territoryChangeMode"):
                change["mode"] = contract["territoryChangeMode"]
            if contract.get("territoryBasisZh"):
                change["basisZh"] = contract["territoryBasisZh"]
            change["stateAssertions"] = copy.deepcopy(contract["stateAssertions"])
            change["allowedConcurrentChanges"] = copy.deepcopy(contract.get("allowedConcurrentChanges", []))
            change["sameYearCompanionEventIds"] = copy.deepcopy(contract.get("sameYearCompanionEventIds", []))
            event["territoryChange"] = change
            if "mapViews" in contract:
                event["mapViews"] = copy.deepcopy(contract["mapViews"])
        elif not has_existing_assertions:
            continue

        views = event.get("mapViews")
        if not isinstance(views, dict):
            continue
        asserted_polities = [
            assertion["polityId"]
            for assertion in change.get("stateAssertions", [])
            if isinstance(assertion, dict) and isinstance(assertion.get("polityId"), str)
        ]
        for view_key in ("before", "after"):
            view = views.get(view_key)
            if not isinstance(view, dict):
                continue
            for polity_id in asserted_polities:
                add_represented_polity(view, polity_id)
        default_view = views.get("default")
        after_view = views.get("after")
        if isinstance(default_view, dict) and isinstance(after_view, dict):
            default_view["representedPolityIds"] = unique(default_view.get("representedPolityIds", []) + after_view.get("representedPolityIds", []))
        before_view = views.get("before")
        event_year = event.get("year")
        before_year = before_view.get("snapshotYear", before_view.get("year")) if isinstance(before_view, dict) else None
        if isinstance(before_view, dict) and isinstance(before_year, int) and isinstance(event_year, int) and before_year < event_year:
            before_view.setdefault(
                "reuseEvidence",
                {
                    "status": "verified-unchanged",
                    "basisZh": "本 before 图早于事件年；本轮状态合同只把它作为事件发生前相关政权状态的连续性证据使用，事件后的疆域变化由 after 图和 stateAssertions 单独声明。",
                },
            )


def generate(staging: Path) -> dict[str, Any]:
    if staging.exists():
        shutil.rmtree(staging)
    frame_dir = staging / "historical_territories_researched"
    frame_dir.mkdir(parents=True)

    events = load_json(ASSETS / "events_full.json")
    polities_list = load_json(ASSETS / "polities_full.json")
    ensure_frontier_polities(polities_list)
    polities = {row["id"]: row for row in polities_list}
    periods = repair_presence_periods(load_json(ASSETS / "territorial_presence_periods.json"))
    old_index = load_json(ASSETS / "historical_territories_researched_index.json")
    specs = build_specs()
    old_bindings = load_old_bindings()
    names = active_polity_ids_by_name(polities)
    source, rows_by_name, zh_cache = transition_builder.source_rows()
    transition_builder.source_rows = lambda: (source, rows_by_name, zh_cache)
    exact_cache: dict[int, list[dict[str, Any]]] = {}

    compact_catalog: dict[str, dict[str, Any]] = {}
    compact_frames: list[dict[str, Any]] = []
    new_frame_records: list[dict[str, Any]] = []
    bindings: dict[tuple[str, str], set[str]] = defaultdict(set)
    generated_modes: defaultdict[str, int] = defaultdict(int)

    frames = sorted(
        old_index.get("frames", []),
        key=lambda row: (snapshot_year(row), snapshot_sequence(row), row.get("id", "")),
    )
    frame_docs: dict[str, dict[str, Any]] = {}
    for frame in frames:
        frame_id = frame["id"]
        year = snapshot_year(frame)
        sequence = snapshot_sequence(frame)
        features, mode, basis = build_frame_features(frame, specs, exact_cache, source, rows_by_name, zh_cache)
        features = repair_qin_unification_geometry(frame_id, features, frame_docs, year)
        frame_rule_ids = sorted({rule_id for feature in features for rule_id in tagged_rule_ids(feature)})
        generated_modes[mode] += 1
        collection = {
            "type": "FeatureCollection",
            "schemaVersion": 5,
            "coordinateReferenceSystem": "WGS84 (EPSG:4326)",
            "frameId": frame_id,
            "eventYears": frame.get("eventYears") or [year],
            "stateChainRuleIds": frame_rule_ids,
            "metadata": {
                "snapshotYear": year,
                "snapshotSequenceInYear": sequence,
                "generationMode": mode,
                "generationReasonZh": frame.get("generationReasonZh") or f"{year}年完整中国—世界政权状态重建",
                "historicalBasis": frame.get("historicalBasis") or basis,
                "rebuildPipeline": "history-map-rebuild-v2-staging",
                "stateChainRuleIds": frame_rule_ids,
                "rebuildNoticeZh": "本帧由事件年源层或明确 transition spec 全量重建；短期主体均以证据约束推断披露，非精确国界。",
            },
            "features": features,
        }
        frame_docs[frame_id] = collection
        write_json(frame_dir / f"{frame_id}.geojson", collection, compact=True)
        new_frame_records.append(
            {
                "id": frame_id,
                "path": str(frame_dir / f"{frame_id}.geojson"),
                "eventYears": frame.get("eventYears") or [year],
                "snapshotYear": year,
                "snapshotSequenceInYear": sequence,
                "featureCount": len(features),
                "generationMode": mode,
                "generationReasonZh": collection["metadata"]["generationReasonZh"],
                "historicalBasis": collection["metadata"]["historicalBasis"],
            }
        )
        compact_frames.append(
            {
                "id": frame_id,
                "eventYears": frame.get("eventYears") or [year],
                "catalogIds": [feature["properties"]["catalogId"] for feature in features],
            }
        )
        for feature in features:
            props = feature["properties"]
            compact_catalog[props["catalogId"]] = feature
            feature_id = props["id"]
            for polity_id in old_bindings.get((frame_id, feature_id), set()):
                bindings[(frame_id, feature_id)].add(polity_id)
            for polity_id in infer_polity_ids(feature, year, polities, names):
                bindings[(frame_id, feature_id)].add(polity_id)

    repair_missing_territory_change(events)
    repair_state_assertions(events)
    apply_state_assertion_derived_repairs(frame_docs, bindings, events, polities)
    enforce_frame_topology_after_assertion_repairs(frame_docs, bindings, frames_with_assertion_derived_features(frame_docs))
    apply_contract_specific_transition_repairs(frame_docs, bindings, events, polities, rows_by_name, zh_cache)
    enforce_frame_topology_after_assertion_repairs(frame_docs, bindings, frames_with_assertion_derived_features(frame_docs))
    for event in events:
        if event.get("territoryChange", {}).get("mode") == "requires-before-after":
            stabilize_declared_continuity(frame_docs, bindings, event=event, polities=polities)
    enforce_frame_topology_after_assertion_repairs(frame_docs, bindings, frames_with_assertion_derived_features(frame_docs))
    bound_frame_polity = {(frame_id, polity_id) for (frame_id, _), ids in bindings.items() for polity_id in ids}
    apply_event_representation_repairs(events, periods.get("periods", []), bound_frame_polity)
    prune_event_map_views_to_bound_polities(events, bound_frame_polity)
    apply_canonical_display_labels(frame_docs, bindings, polities)

    # Re-sync written files and compact catalogue after display-name updates.
    compact_catalog.clear()
    compact_frames.clear()
    for record in new_frame_records:
        frame_id = record["id"]
        features = clean_rendered_features(frame_docs[frame_id]["features"])
        record["featureCount"] = len(features)
        record["stateChainRuleIds"] = sorted({rule_id for feature in features for rule_id in tagged_rule_ids(feature)})
        frame_docs[frame_id]["stateChainRuleIds"] = record["stateChainRuleIds"]
        frame_docs[frame_id]["metadata"]["stateChainRuleIds"] = record["stateChainRuleIds"]
        write_json(frame_dir / f"{frame_id}.geojson", frame_docs[frame_id], compact=True)
        compact_frames.append({"id": frame_id, "eventYears": record["eventYears"], "catalogIds": [f["properties"]["catalogId"] for f in features]})
        for feature in features:
            compact_catalog[feature["properties"]["catalogId"]] = feature

    label_errors = chinese_label_errors(frame_docs)
    if label_errors:
        sample = "\n".join(label_errors[:80])
        raise RuntimeError(f"non-Chinese map labels remain ({len(label_errors)} feature instances):\n{sample}")

    state_chain = build_political_state_chain(
        frame_docs=frame_docs,
        frame_records=new_frame_records,
        bindings=bindings,
        events=events,
    )

    index = {
        **{key: value for key, value in old_index.items() if key not in {"frames", "frameCount", "compactPath", "evidencePath", "qaPath", "stateChainPath"}},
        "schemaVersion": 5,
        "titleZh": "中国历史事件地图 v2：状态链重建 staging",
        "titleEn": "Chinese History Event Maps v2 State-Chain Rebuild Staging",
        "sources": [SOURCE_CITATION],
        "selectionRuleZh": "每个 frame 按 snapshotYear 从 Cliopatria v0.1.3 或明确 transition spec 重建完整中国—世界政权图层；短期主体只以证据约束推断呈现。",
        "accuracyNoticeZh": "古代疆域和短期军政势力不等同现代精确国界；historical-evidence-guided-inference 要素均为推断，需按 feature 级证据与置信度理解。",
        "frameCount": len(new_frame_records),
        "frames": new_frame_records,
        "compactPath": str(staging / "territories_gpt_compact.json"),
        "evidencePath": str(staging / "historical_territories_researched_evidence.json"),
        "qaPath": str(staging / "historical_territories_researched_qa.json"),
        "stateChainPath": str(staging / "political_state_chain.json"),
    }
    compact = {
        "schemaVersion": 5,
        "coordinateReferenceSystem": "WGS84 (EPSG:4326)",
        "featureCatalog": compact_catalog,
        "frames": compact_frames,
        "eventYearToFrame": old_index.get("eventYearToFrame", {}),
    }
    binding_rows = [
        {"frameId": frame_id, "featureId": feature_id, "polityId": polity_id}
        for (frame_id, feature_id), polity_ids in sorted(bindings.items())
        for polity_id in sorted(polity_ids)
    ]
    binding_doc = {
        "schemaVersion": 5,
        "bindings": binding_rows,
        "presentationContract": PRESENTATION_CONTRACT,
    }
    evidence = {
        "schemaVersion": 1,
        "purposeZh": "v2 staging 重建的来源与推断说明。",
        "includedSources": [SOURCE_CITATION],
        "inferencePolicyZh": "短期政权、起义军、战时核心区等在 Cliopatria 无同年稳定多边形时，保留为 feature 级证据约束推断，并显式标注推断、非精确国界、方法、锚点与置信度。",
        "stateChainPolicyZh": state_chain["sourcePolicyZh"],
        "knownRiskZh": "由旧审校地理锚点转换的短期主体仍需逐条人工史地复核；本脚本不把这类推断提升为精确疆界。",
    }
    qa = {
        "schemaVersion": 1,
        "frameCount": len(new_frame_records),
        "bindingCount": len(binding_rows),
        "generationModes": dict(sorted(generated_modes.items())),
        "stateChainFrameCount": state_chain["qa"]["frameCount"],
        "stateChainFramesWithRuleCount": state_chain["qa"]["framesWithStateRules"],
        "legacyInferenceConvertedCount": sum(
            1 for doc in frame_docs.values() for feature in doc["features"]
            if feature["properties"].get("temporalStatus") == "historical-evidence-guided-inference"
        ),
    }

    write_json(staging / "events_full.json", events)
    write_json(staging / "polities_full.json", polities_list)
    write_json(staging / "territorial_presence_periods.json", periods)
    write_json(staging / "historical_territories_researched_index.json", index)
    write_json(staging / "territories_gpt_compact.json", compact, compact=True)
    write_json(staging / "territory_polity_bindings.json", binding_doc)
    write_json(staging / "historical_territories_researched_evidence.json", evidence)
    write_json(staging / "historical_territories_researched_qa.json", qa)
    write_json(staging / "political_state_chain.json", state_chain)
    return qa


def main() -> int:
    parser = argparse.ArgumentParser(description="Build v2 staging territory maps for Spatial History.")
    parser.add_argument("--staging", type=Path, default=DEFAULT_STAGING)
    args = parser.parse_args()
    qa = generate(args.staging)
    print(json.dumps({"staging": str(args.staging), **qa}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
