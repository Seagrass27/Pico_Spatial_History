#!/usr/bin/env python3
"""Build an event-aligned, fact-sourced historical-polity map package.

The global layer is derived from Cliopatria v0.1.3 rows whose recorded validity
range contains the event year. China-specific transition years are handled by
explicit rules because the source's image-series has known temporal gaps at
dynastic handovers. This script never reads the prior generated map packages.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from copy import deepcopy
from pathlib import Path

from shapely.geometry import GeometryCollection, MultiPolygon, Polygon, mapping, shape
from shapely.errors import GEOSException
from shapely.ops import unary_union
from shapely.validation import make_valid


ROOT = Path('/Users/suntieyang/Downloads')
CONTEXT_POLICY_PATH = Path(__file__).with_name('map_historical_context_policy.json')
SOURCE = Path('/private/tmp/cliopatria-source/cliopatria_polities_only.geojson')
EVENTS = Path('/Users/suntieyang/AndroidStudioProjects/Spatial_History_App_Worktrees/dynasty_detail/app/src/main/assets/events_full.json')
ZH_CACHE_PRIVATE = Path('/private/tmp/cliopatria_zh_titles.json')
ZH_CACHE_REPO = Path(__file__).with_name('cliopatria_zh_titles.json')
ZH_CACHE = ZH_CACHE_PRIVATE if ZH_CACHE_PRIVATE.exists() else ZH_CACHE_REPO
OUT_DIR = ROOT / 'historical_territories_researched'
OUT_INDEX = ROOT / 'historical_territories_researched_index.json'
OUT_COMPACT = ROOT / 'historical_territories_researched_compact.json'
OUT_EVIDENCE = ROOT / 'historical_territories_researched_evidence.json'
OUT_QA = ROOT / 'historical_territories_researched_qa.json'

CLIOPATRA_CITATION = {
    'id': 'cliopatria-v0.1.3',
    'titleZh': 'Cliopatria：公元前3400年至公元2024年的世界政权地理数据库',
    'titleEn': 'Cliopatria - A geospatial database of world-wide political entities from 3400BCE to 2024CE',
    'version': 'v0.1.3',
    'doi': 'https://doi.org/10.5281/zenodo.14714684',
    'paper': 'https://doi.org/10.1038/s41597-025-04516-9',
    'license': 'CC BY 4.0',
    'useZh': '全球政权的名称、有效年份区间和原始多边形；仅选取有效期覆盖事件年份的记录。',
}

# Core Chinese historical entities are removed from the generic global pass and
# handled below so the event chronology and Chinese display names are explicit.
CHINA_CORE_NAMES = {
    'Qin', 'Qi', 'Yan', 'Wei', 'Zhao', 'Chu', 'Han', 'Xin Dynasty', 'Han Dynasty',
    'Cao Cao', 'Cao Wei', 'Shu Han', 'Eastern Wu', 'Western Jin', 'Eastern Jin',
    'Former Zhao', 'Later Zhao', 'Cheng Han', 'Former Liang', 'Former Yan',
    'Former Qin', 'Later Yan', 'Northern Wei', 'Liu Song Dynasty', 'Southern Qi',
    'Liang Dynasty', 'Chen Dynasty', 'Eastern Wei', 'Western Wei', 'Northern Qi',
    'Northern Zhou', 'Sui Dynasty', 'Tang Dynasty', 'Nanzhao', 'Tibetan Empire',
    'Tibetans', 'Liao Dynasty', 'Later Tang', 'Later Jin', 'Later Han', 'Later Zhou',
    'Former Shu', 'Wuyue', 'Min', 'Southern Han', 'Jingnan', 'Northern Han',
    'Northern Song', 'Southern Song', 'Western Xia', 'Great Jin', 'Mongol Empire',
    'Yuan Dynasty', 'Northern Yuan', 'Ming Dynasty', 'Later Jin Dynasty',
    'Qing Dynasty', 'Southern Ming', 'Li Zicheng', 'Taiping Heavenly Kingdom',
    'Xiongnu', 'Xianbei', 'Tuyuhun', 'Dzungar Khanate', 'Khoshut Khanate',
    # China-history frontier polities are part of the app's china map context
    # (which is a historical-map scope, not a modern-sovereignty claim).  They
    # must not fall through to the generic world pass during a whole-frame
    # rebuild; relation/context validation enforces the same policy at runtime.
    'Northern Xiongnu', 'Göktürk Khaganate', 'Eastern Göktürks',
    'Western Göktürks', 'Four Oirats',
}

MAP_CONTEXT_POLICY = json.loads(CONTEXT_POLICY_PATH.read_text(encoding='utf-8'))
CHINA_CONTEXT_SOURCE_NAMES = {
    name for name, context in MAP_CONTEXT_POLICY.get('sourceNameContexts', {}).items()
    if context == 'china'
}

# Chinese labels are deliberately curated for every China-related feature and
# for the globally prominent entities that dominate the app's map at this scale.
ZH = {
    'Qin': '秦', 'Qi': '齐', 'Yan': '燕', 'Wei': '魏', 'Zhao': '赵', 'Chu': '楚',
    'Han': '韩', 'Xin Dynasty': '新', 'Han Dynasty': '汉', 'Cao Cao': '曹魏',
    'Cao Wei': '曹魏', 'Shu Han': '蜀汉', 'Eastern Wu': '东吴',
    'Western Jin': '西晋', 'Eastern Jin': '东晋', 'Former Zhao': '汉赵',
    'Later Zhao': '后赵', 'Cheng Han': '成汉', 'Former Liang': '前凉',
    'Former Yan': '前燕', 'Former Qin': '前秦', 'Later Yan': '后燕',
    'Northern Wei': '北魏', 'Liu Song Dynasty': '刘宋', 'Southern Qi': '南齐',
    'Liang Dynasty': '南梁', 'Chen Dynasty': '南陈', 'Eastern Wei': '东魏',
    'Western Wei': '西魏', 'Northern Qi': '北齐', 'Northern Zhou': '北周',
    'Sui Dynasty': '隋', 'Tang Dynasty': '唐', 'Nanzhao': '南诏',
    'Tibetan Empire': '吐蕃帝国', 'Tibetans': '吐蕃', 'Liao Dynasty': '辽',
    'Former Shu': '前蜀', 'Wuyue': '吴越', 'Min': '闽', 'Southern Han': '南汉',
    'Jingnan': '荆南', 'Later Tang': '后唐', 'Later Jin': '后晋',
    'Later Han': '后汉', 'Later Zhou': '后周', 'Northern Han': '北汉',
    'Northern Song': '北宋', 'Southern Song': '南宋', 'Western Xia': '西夏',
    'Great Jin': '金', 'Mongol Empire': '蒙古帝国', 'Yuan Dynasty': '元',
    'Northern Yuan': '北元', 'Ming Dynasty': '明', 'Later Jin Dynasty': '后金',
    'Qing Dynasty': '清', 'Southern Ming': '南明', 'Li Zicheng': '大顺',
    'Taiping Heavenly Kingdom': '太平天国', 'Xiongnu': '匈奴', 'Xianbei': '鲜卑',
    'Tuyuhun': '吐谷浑', 'Dzungar Khanate': '准噶尔汗国', 'Khoshut Khanate': '和硕特汗国',
    'Roman Republic': '罗马共和国', 'Roman Empire': '罗马帝国',
    'Eastern Roman Empire': '东罗马帝国', 'Byzantine Empire': '拜占庭帝国',
    'Carthage': '迦太基', 'Seleucid Empire': '塞琉古帝国', 'Ptolemaic Kingdom': '托勒密王国',
    'Parthian Empire': '帕提亚帝国', 'Sasanian Empire': '萨珊帝国',
    'Maurya Empire': '孔雀帝国', 'Gupta Empire': '笈多帝国', 'Kushan Empire': '贵霜帝国',
    'Kingdom of Axum': '阿克苏姆王国', 'Kingdom of Armenia': '亚美尼亚王国',
    'Avar Khaganate': '阿瓦尔汗国', 'Hunnic Empire': '匈人帝国',
    'Kingdom of the Franks': '法兰克王国', 'Holy Roman Empire': '神圣罗马帝国',
    'Ottoman Empire': '奥斯曼帝国', 'Safavid Dynasty': '萨法维王朝',
    'Mughal Empire': '莫卧儿帝国', 'Timurid Empire': '帖木儿帝国',
    'Russian Empire': '俄罗斯帝国', 'Tsardom of Russia': '俄罗斯沙皇国',
    'Kingdom of France': '法兰西王国', 'Kingdom of England': '英格兰王国',
    'Kingdom of Great Britain': '大不列颠王国', 'British Empire': '大英帝国',
    'British Colonial Empire': '英国殖民帝国', 'Spanish Empire': '西班牙帝国',
    'Portuguese Empire': '葡萄牙帝国', 'Dutch Republic': '荷兰共和国',
    'United States of America': '美利坚合众国', 'Empire of Japan': '日本帝国',
    'Tokugawa Shogunate': '德川幕府', 'Kamakura Shogunate': '镰仓幕府',
    'Ashikaga Shogunate': '室町幕府', 'Joseon': '朝鲜王朝', 'Goryeo': '高丽',
    'Champa': '占城', 'Chámpa': '占城', 'Khmer Empire': '高棉帝国',
    'Ayutthaya Kingdom': '阿瑜陀耶王国', 'Pagan Kingdom': '蒲甘王国',
    'Sukhothai Kingdom': '素可泰王国', 'Majapahit': '满者伯夷',
    'Vijayanagara Empire': '毗奢耶那伽罗帝国', 'Delhi Sultanate': '德里苏丹国',
    'Mamluk Sultanate': '马穆鲁克苏丹国', 'Mali Empire': '马里帝国',
    'Ethiopian Empire': '埃塞俄比亚帝国', 'Kingdom of Kongo': '刚果王国',
    'Aztec Empire': '阿兹特克帝国', 'Inca Empire': '印加帝国', 'Cuzco': '库斯科',
    'Golden Horde': '金帐汗国', 'White Horde': '白帐汗国', 'Blue Horde': '蓝帐汗国',
    'Chagatai Khanate': '察合台汗国', 'Kara-Khitans': '西辽',
    'Kazakh Khanate': '哈萨克汗国', 'Khanate of Bukhara': '布哈拉汗国',
    'Khanate of Khiva': '希瓦汗国', 'Khanate of Kokand': '浩罕汗国',
    'Khanate of Crimea': '克里米亚汗国', 'Oirat Confederation': '卫拉特联盟',
    'Four Oirats': '四卫拉特', 'Kingdom of Dali': '大理国', 'Balhae': '渤海国',
    'Qocho Kingdom': '高昌回鹘', 'Ganzhou Kingdom': '甘州回鹘',
    'Kingdom of Khotan': '于阗国', 'Southern Chu': '楚（马楚）', 'Southern Wu': '吴（杨吴）',
    'Later Shu': '后蜀', 'Qin Dynasty': '秦朝', 'Later Liang Dynasty': '后梁',
    'Qi Kingdom': '岐国', 'Southern Tang': '南唐', 'Later Qin': '后秦',
    'Yan Kingdom': '燕国', 'Former Jin': '前晋',
}

ZH.update({
    'French Africa': '法属非洲', 'British Africa': '英属非洲',
    'Umayyad Caliphate': '倭马亚哈里发国', 'Republic of China': '中华民国',
    'Abbasid Caliphate': '阿拔斯哈里发国', 'Empire of Brazil': '巴西帝国',
    'Rashidun Caliphate': '正统哈里发国', 'Göktürk Khaganate': '突厥汗国',
    'Mongol Khanate': '蒙古汗国', 'British Raj': '英属印度',
    'Khanate of Sibir': '西伯利亚汗国', 'Great Seljuk Empire': '大塞尔柱帝国',
    'Western Göktürks': '西突厥汗国', 'Türgesh': '突骑施汗国',
    'Khwarezmid Empire': '花剌子模帝国', 'Ilkhanate': '伊儿汗国',
    'Uyghur Khaganate': '回鹘汗国', 'Rouran Khaganate': '柔然汗国',
    'White Huns': '白匈奴', 'Samanid Empire': '萨曼王朝',
    'Kimek-Kipchak confederation': '基马克-钦察联盟', 'Argentine Confederation': '阿根廷邦联',
    'Eastern Göktürks': '东突厥汗国', 'Muhammad Ali dynasty': '穆罕默德·阿里王朝',
    'German Africa': '德属非洲', 'Tümed': '土默特', 'Ghaznavid Empire': '加兹尼王朝',
    'Grand Principality of Moscow': '莫斯科大公国', 'Mahdist State': '马赫迪国',
    'Saffarid Dynasty': '萨法尔王朝', 'Centralist Mexico': '中央集权墨西哥共和国',
    'Ghurid Dynasty': '古尔王朝', 'Western Roman Empire': '西罗马帝国',
    'Federated Republic of Mexico': '墨西哥联邦共和国', 'Mexico': '墨西哥',
    'Dutch East Indies': '荷属东印度', 'Portuguese Republic': '葡萄牙共和国',
    'Fatimid Caliphate': '法蒂玛哈里发国', 'Kingdom of Portugal': '葡萄牙王国',
    'Almoravid Dynasty': '穆拉比特王朝', 'Hotaki Dynasty': '霍塔克王朝',
    'Tughlaq Dynasty': '图格鲁克王朝', 'Ayyubid Sultanate': '阿尤布王朝',
    'Durrani Empire': '杜兰尼帝国', 'Qajar Dynasty': '恺加王朝',
    'Khalji Dynasty': '卡尔吉王朝', 'Zhai': '翟', 'Tibet': '西藏',
    'Zand Dynasty': '赞德王朝', 'Great Mongol State': '大蒙古国',
    'Indo-Scythians': '印度-斯基泰人', 'First Toungoo Empire': '东吁王朝',
    'Italian Africa': '意属非洲', 'Novgorod Republic': '诺夫哥罗德共和国',
    'Huns': '匈人', 'Republic of New Granada': '新格拉纳达共和国',
    'Republic of Peru': '秘鲁共和国', 'Mamluk Dynasty': '马穆鲁克王朝',
    'Buyid Dynasty': '白益王朝', 'Kara-Khanids': '喀喇汗国',
    'Kingdom of Spain': '西班牙王国', 'Kalmar Union': '卡尔马联盟',
    'Maratha Empire': '马拉塔帝国', 'Sur Empire': '苏尔王朝',
    'Eastern Kushans': '东贵霜', 'Granadine Confederation': '格拉纳达联盟',
    "Kievan Rus'": '基辅罗斯', 'Greco-Bactrian Kingdom': '希腊-巴克特里亚王国',
    'West Franks': '西法兰克王国', 'Shunga Empire': '巽伽王朝', 'Kanva Dynasty': '甘婆王朝',
    'Pala Empire': '波罗王朝', 'Hamdanid Emirates': '哈姆丹王朝',
    'Rashtrakuta Dynasty': '罗湿陀罗拘陀王朝', "Harsha's Empire": '戒日帝国',
    'Palmyrene Empire': '帕尔米拉帝国', 'Emirate of Nejd': '内志酋长国',
    'House of Jagiellon': '雅盖隆王朝', 'Eastern Kara-Khanids': '东喀喇汗国',
    'Tulunids': '图伦王朝', 'Kidarites': '寄多罗人', 'Turks': '突厥',
    'Swedish Empire': '瑞典帝国', 'Polish-Lithuanian Commonwealth': '波兰立陶宛联邦',
    'Almohad Caliphate': '穆瓦希德王朝', 'Eastern Moghulistan': '东蒙兀儿斯坦',
    'Venezuela': '委内瑞拉', 'Chalukya Dynasty': '遮娄其王朝',
    'Afsharid Iran': '阿夫沙尔王朝', 'Yuezhi': '月氏',
    'Ottoman Tripolitania': '奥斯曼的黎波里塔尼亚', 'Satavahana Dynasty': '萨塔瓦哈纳王朝',
    'German Empire': '德意志帝国', 'Western Satraps': '西方总督',
    'Seljuk Dynasty': '塞尔柱王朝', 'Iberian Union': '伊比利亚联盟',
    'Grand Duchy of Lithuania': '立陶宛大公国', 'Austrian Empire': '奥地利帝国',
    'United Kingdoms of Sweden and Norway': '瑞典-挪威联合王国', 'Khazaria': '可萨汗国',
    'Sokoto Caliphate': '索科托哈里发国', 'French Indochina': '法属印度支那',
    'Emirate of Diriyah': '德拉伊耶酋长国', 'Western Chalukya Empire': '西遮娄其帝国',
    'Habsburg Monarchy': '哈布斯堡君主国', 'Indo-Sasanian Empire': '印度-萨珊帝国',
    'Marinid Sultanate': '马林王朝', 'Kingdom of Germany': '德意志王国',
    'Abbasid Caliphate/Buyid Dynasty': '阿拔斯哈里发国/白益王朝',
    'Kingdom of Sweden': '瑞典王国', 'Gallic Empire': '高卢帝国',
    'Jalayirid Sultanate': '札剌亦儿王朝', 'Nogai Horde': '诺盖汗国',
    'Protectorate of the Western Regions': '西域都护府', 'Visigothic Kingdom': '西哥特王国',
    'Burgundian Kingdom': '勃艮第王国', 'Saadi Sultanate': '萨阿德王朝',
    'Ostrogothic Kingdom': '东哥特王国', 'Kartids': '卡尔提德王朝',
    'Kannauj-Varman Dynasty': '曲女城伐摩那王朝', 'Caliphate of Córdoba': '科尔多瓦哈里发国',
    'House of Habsburg': '哈布斯堡王朝', 'Burma': '缅甸王国', 'Srivijaya': '室利佛逝',
    'Haudenosaunee': '易洛魁联盟', 'Holy Roman Empire Minor States': '神圣罗马帝国诸邦',
    'East Franks': '东法兰克王国', 'Small Horde': '小帐汗国',
    'Old Kingdom of Norway': '挪威王国', 'Qara Qoyunlu': '黑羊王朝',
    'Chola Empire': '朱罗帝国', 'Konbaung Dynasty': '贡榜王朝',
    'Funj Sultanate': '丰吉苏丹国', 'Rattanakosin Kingdom': '拉达那哥欣王国',
    'Gurjara-Pratihara Dynasty': '瞿折罗-普腊蒂哈拉王朝', 'Gothia': '哥特人王国',
    'Denmark-Norway': '丹麦-挪威联合王国', 'Second French Empire': '法兰西第二帝国',
    'French Second Republic': '法兰西第二共和国', 'French Third Republic': '法兰西第三共和国',
    'Austria-Hungary': '奥匈帝国', 'Emirate of Afghanistan': '阿富汗酋长国',
    'Songhai Empire': '桑海帝国', 'Durrani Dynasty': '杜兰尼王朝',
    'Maukhari Dynasty': '毛克里王朝', 'Vakataka Kingdom': '伐迦陀迦王国',
    'Khwarezmid Dynasty': '花剌子模王朝', 'Nanyue': '南越',
    'Indo-Greeks': '印度-希腊王国', 'Emirate of Jabal Shammar': '谢迈尔山酋长国',
    'Kingdom of Pontus': '本都王国', 'French First Republic': '法兰西第一共和国',
    'Western Kushans': '西贵霜', 'Pro-Swedish Poland': '亲瑞典波兰',
})

# Cliopatria contains a long tail of small or short-lived entities without a
# Chinese Wikidata label. These terms are curated Chinese historical names or
# standard Chinese transliterations; retaining English for them would make the
# app's language inconsistent with the rest of the map.
ZH.update({
    'Anurādhapura': '阿努拉德普勒', 'Himyarite Kingdom': '希木叶尔王国',
    'Late Pallava Empire': '后期帕拉瓦帝国', 'Baekje': '百济',
    'Early Pandyas': '早期潘地亚', 'Norse': '诺斯人', 'Zagwe dynasty': '扎格维王朝',
    'Dongye': '东濊', 'Sind-Habbari Dynasty': '信德哈巴里王朝', 'Mahan': '马韩',
    'Empire of Kanem': '加涅姆帝国', 'Sultanate of Brunei': '文莱苏丹国',
    'Bornu Empire': '博尔努帝国', 'Lohara Dynasty': '洛哈拉王朝',
    'Kadamba Empire': '卡丹巴帝国', 'Norse Greenland': '诺斯格陵兰',
    'Mataram Kingdom': '马塔兰王国', 'Namayan': '纳马扬',
    'Principality of Minsk': '明斯克公国', 'Kingdom of Gordyene': '科尔杜恩王国',
    'Halych-Volhynia occupation': '加利西亚-沃里尼亚占领区', 'Chauhan Dynasty': '乔汉王朝',
    'Sena Dynasty': '塞纳王朝', 'Texcoco': '特斯科科', 'Wadai Empire': '瓦达伊帝国',
    'Kediri Kingdom': '谏义里王国', 'County of Pallars Jussà': '下帕利亚斯伯国',
    'County of Pallars Sobirà': '上帕利亚斯伯国', 'Qataban': '卡塔班',
    'Sultanate of Bima': '比马苏丹国', 'Minaeans': '米奈人',
    'Principality of Drutsk': '德鲁茨克公国', 'County of Périgord': '佩里戈尔伯国',
    'Gorkha Kingdom': '廓尔喀王国', 'Yadava Dynasty': '雅达瓦王朝',
    'Sultanate of Mempawah': '门帕瓦苏丹国', 'Bijapur Sultanate': '比贾布尔苏丹国',
    'Emirate of Sicily': '西西里酋长国', 'Principality of Transylvania': '特兰西瓦尼亚公国',
    'Zurayid dynasty': '祖赖伊王朝', 'Emirate of Córdoba': '科尔多瓦酋长国',
    'County of Besalú': '贝萨卢伯国', 'Kashmiri Sultanate': '克什米尔苏丹国',
    'Brandenburg-Prussia': '勃兰登堡-普鲁士', 'Hanthawaddy Kingdom': '汉达瓦底王国',
    'Principality of Terebovlia': '特列博夫利亚公国', 'Pandya Empire': '潘地亚帝国',
    'Ashanti Empire': '阿散蒂帝国', 'Kingdom of Thuringia': '图林根王国',
    'Kalinga': '羯陵伽', 'Angles': '盎格鲁人',
    'Taifa of Albarracín': '阿尔瓦拉辛泰法', 'Taifa of Alpuente': '阿尔普恩特泰法',
    'Kingdom of Lunda': '隆达王国', 'Taifa of Algeciras': '阿尔赫西拉斯泰法',
    'Bahmani Sultanate': '巴赫曼尼苏丹国', 'Kingdom of Sardinia': '撒丁王国',
    'Thanjavur Maratha Kingdom': '坦贾武尔马拉塔王国', 'Taifa of Granada': '格拉纳达泰法',
    'Aghlabid Dynasty': '阿格拉布王朝', 'Principality of Galicia-Volhynia': '加利西亚-沃里尼亚公国',
    'County of Aragon': '阿拉贡伯国', 'Taifa of Silves': '锡尔维什泰法',
    'County of Poitou': '普瓦图伯国', 'Kingdom of Dambadaneiya': '丹巴德尼亚王国',
    'Gojoseon': '古朝鲜', 'Indo-Parthians': '印度-帕提亚王国', 'Thracian Kingdom': '色雷斯王国',
    'Taifa of Arcos': '阿尔科斯泰法', 'Taifa of Carmona': '卡莫纳泰法',
    'Hubaekje': '后百济', 'Kingdom of Powys Fadog': '波伊斯法多格王国',
    'Despotate of Arta': '阿尔塔专制国', 'Jaunpur Sultanate': '章普尔苏丹国',
    'Taifa of Almería': '阿尔梅里亚泰法', 'Taifa of Morón': '莫龙泰法',
    'Taifa of Saltés and Huelva': '萨尔特斯和韦尔瓦泰法', 'Angevins': '安茹王朝',
    'Qarlugs': '葛逻禄', 'Duchy of Mecklenburg': '梅克伦堡公国',
    'Massina Empire': '马西纳帝国', 'Taifa of Niebla': '涅夫拉泰法',
    'Taifa of Santa Maria do Algarve': '阿尔加维圣玛丽亚泰法', 'Muzaffarids': '穆扎法尔王朝',
    'Taifa of Ronda': '龙达泰法', 'Duchy of Tuscia': '托斯卡纳公国',
    'Rugiland': '鲁吉兰', 'Bamana Empire': '巴马纳帝国',
    'Principality of Svaneti': '斯瓦涅季公国', 'Kingdom of Dunoting': '杜诺廷王国',
    'Kingdom of Powys Wenwynwyn': '波伊斯温温温王国', 'Moroccan Pretenders': '摩洛哥僭位政权',
    'Denmark-England': '丹麦-英格兰', 'Nawab of Awadh': '奥德纳瓦卜政权',
    'Principality of Halych': '哈利奇公国', 'Duchy of Kalisz': '卡利什公国',
    'Berar Sultanate': '贝拉尔苏丹国', 'Portuguese Africa': '葡属非洲',
    'Kingdom of Pinya': '宾牙王国', 'Pahang Sultanate': '彭亨苏丹国', 'Xia': '夏',
    'Kingdom of Africa': '非洲王国', 'Taebong': '泰封', 'Galicia-Volhynia': '加利西亚-沃里尼亚',
    'Sagaing Kingdom': '实皆王国', 'Warring States Japan': '日本战国时代',
    'Sikh Confederacy': '锡克邦联', 'Duchy of Kuyavia': '库亚维公国',
    'Hashemite Arab Federation': '阿拉伯哈希姆联邦', 'Illyrian Kingdom': '伊利里亚王国',
    'Kampili Kingdom': '坎皮利王国', 'Principality of Beloozero': '别洛奥泽罗公国',
    'Sultanate of Sambaliung': '三巴廖恩苏丹国', 'Taifa of Ceuta': '休达泰法',
    'Gauda Kingdom': '高达王国', 'Khadga Dynasty': '卡德加王朝',
    'Sulayhid Dynasty': '苏莱希王朝', 'Maderistas': '马德罗派',
    'Prome Kingdom': '卑谬王国', 'Balasagan': '八剌沙衮', 'Western Liang': '西凉',
    'Duchy of Wrocław': '弗罗茨瓦夫公国', 'Western Chu': '西楚', 'Georgia': '格鲁吉亚',
})

# Disambiguate source rows that share a Wikipedia article but describe distinct
# polities, components, or historically separate branches.
ZH.update({
    'Southern Xiongnu': '南匈奴', 'Water Chenla': '水真腊', 'Land Chenla': '陆真腊',
    'Dai': '代国', 'Jibei': '济北国', 'Jiujiang': '九江国', 'Henan': '河南国',
    'Hán': '韩国', 'Linjiang': '临江国', 'Chang-shan': '常山国', 'Sai': '塞国',
    'Liaodong': '辽东国', 'Jiaodong': '胶东国', 'Yong': '雍国', 'Yin': '殷国',
    'House of Anjou-Sicily': '安茹-西西里王朝',
    'Principality of Turov': '图罗夫公国', 'Principality of Pinsk': '平斯克公国',
})

# A small number of handover years lack a source row for a polity that is
# unambiguously present in the event year. These are *not* nearest snapshots:
# every such feature carries an explicit transition status and source row id.
TRANSITION_RULES = [
    {'years': [220, 221, 222, 223], 'rule': '三国政权在曹魏、蜀汉的首批源记录出现前补足。'},
    {'years': [328], 'rule': '后赵使用337年首个已审定行作为328年政权更替期的概略几何。'},
    {'years': [618], 'rule': '唐于618年建立；使用623年首个唐朝源行，并保留618年仍存的隋。'},
    {'years': [907], 'rule': '后梁建立年使用五代开端的史实清单；各地方政权采用最早的已审定行或明确概略几何。'},
    {'years': [960], 'rule': '北宋建立年使用961年首个北宋源行。'},
    {'years': [1271, 1275, 1279, 1280, 1281], 'rule': '元于1271年建国；使用1294年首个元朝源行，排除横跨欧亚的蒙古帝国综合图形。'},
    {'years': [1368], 'rule': '明与北元并立的建立年使用1375年首个两者源行。'},
    {'years': [1616], 'rule': '后金建立年使用人工概略的建州女真核心区；1619年起改用源行。'},
    {'years': [1644], 'rule': '清入关与大顺建国年使用源行，并保留尚未覆亡的明。'},
]

# Only these narrow handover gaps use manual display geometry. More vertices
# are inserted along each edge so the result is visually smooth at app scale.
MANUAL_POLYGONS = {
    'later_jin_1616': [[124.0, 43.6], [128.0, 46.0], [133.0, 47.2], [134.0, 44.4], [130.0, 43.2], [126.0, 43.0]],
    'later_liang': [[105.0, 34.0], [108.0, 37.0], [113.0, 38.0], [118.0, 38.0], [120.0, 36.0], [119.0, 33.0], [116.0, 31.0], [111.0, 32.0], [108.0, 31.0]],
    'jin_907': [[108.0, 37.0], [113.0, 40.0], [118.0, 40.0], [120.0, 37.0], [117.0, 35.0], [112.0, 35.0]],
    'wu_907': [[113.0, 31.0], [116.0, 32.0], [118.0, 31.0], [118.0, 29.0], [117.0, 27.0], [115.0, 27.0], [113.0, 28.0]],
    'later_zhou': [[105.0, 34.0], [108.0, 37.0], [113.0, 38.0], [118.0, 38.0], [120.0, 36.0], [119.0, 33.0], [116.0, 31.0], [111.0, 32.0], [108.0, 31.0]],
}


def atomic(feature: dict) -> bool:
    props = feature['properties']
    name = props['Name']
    return not (name.startswith('(') and name.endswith(')')) and not props.get('Components')


def is_china_core(props: dict) -> bool:
    return (
        props['Name'] in CHINA_CORE_NAMES
        or props['Name'] in CHINA_CONTEXT_SOURCE_NAMES
        or props.get('SeshatID', '').startswith('cn_')
    )


def skip_world_source(props: dict, year: int) -> bool:
    """Suppress source aliases that otherwise render the same polity twice."""
    name = props['Name']
    # The accent variant is the continuous Cham record for 207-874. The short
    # "Champa" record overlaps it only for 207-214 and is an import alias.
    if name == 'Champa' and 207 <= year <= 214:
        return True
    # Sinop is an alternative source label for the Candar/Isfendiyar beylik,
    # not a coexisting independent polity.
    if name == 'Beylik of Sinop':
        return True
    return False


def clean_geometry(geometry: dict) -> dict | None:
    geom = shape(geometry)
    if not geom.is_valid:
        geom = make_valid(geom)
    if not geom.is_valid:
        geom = geom.buffer(0)
    if geom.is_empty:
        return None
    if isinstance(geom, GeometryCollection):
        parts = [part for part in geom.geoms if isinstance(part, (Polygon, MultiPolygon)) and not part.is_empty]
        if not parts:
            return None
        geom = unary_union(parts)
    if not isinstance(geom, (Polygon, MultiPolygon)):
        return None
    return mapping(geom)


def safe_intersects(left, right) -> bool:
    try:
        return left.intersects(right)
    except GEOSException:
        try:
            return make_valid(left).intersects(make_valid(right))
        except GEOSException:
            return True


def safe_difference(left, right):
    try:
        return left.difference(right)
    except GEOSException:
        try:
            return make_valid(left).difference(make_valid(right))
        except GEOSException:
            return left.buffer(0).difference(right.buffer(0))


def round_coordinates(value):
    if isinstance(value, (int, float)):
        return round(float(value), 9)
    return [round_coordinates(child) for child in value]


def rounded_geometry(geometry: dict) -> dict:
    # Keep GEOS output coordinates intact. Truncation after a polygon difference
    # can recreate small shared areas along an otherwise exact cut line.
    return {'type': geometry['type'], 'coordinates': geometry['coordinates']}


def densify(points: list[list[float]], step: float = 0.18) -> dict:
    ring: list[list[float]] = []
    closed = points + [points[0]]
    for start, end in zip(closed, closed[1:]):
        if not ring:
            ring.append(start)
        dx, dy = end[0] - start[0], end[1] - start[1]
        segments = max(1, round((dx * dx + dy * dy) ** 0.5 / step))
        for i in range(1, segments + 1):
            ring.append([round(start[0] + dx * i / segments, 9), round(start[1] + dy * i / segments, 9)])
    return {'type': 'Polygon', 'coordinates': [ring]}


def canonical_key(item: dict) -> str:
    payload = json.dumps({'p': item['properties'], 'g': item['geometry']}, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


def source_display_name(props: dict, year: int, zh_cache: dict) -> tuple[str, str, str]:
    name = props['Name']
    if name == 'Han Dynasty':
        return ('西汉' if year < 8 else '东汉', 'Western Han' if year < 8 else 'Eastern Han', 'manual-chronology')
    if name == 'Western Jin' and year >= 317:
        return ('东晋' if year < 420 else '刘宋', 'Eastern Jin' if year < 420 else 'Liu Song Dynasty', 'manual-chronology')
    if name == 'Southern Song' and year < 1127:
        return ('北宋', 'Northern Song', 'manual-chronology')
    if name == 'Eastern Wei' and year >= 550:
        return ('北齐', 'Northern Qi', 'manual-chronology')
    if name == 'Western Wei' and year >= 557:
        return ('北周', 'Northern Zhou', 'manual-chronology')
    if name == 'Liang Dynasty' and year >= 557:
        return ('南陈', 'Chen Dynasty', 'manual-chronology')
    if name == 'Northern Zhou' and year >= 581:
        return ('隋', 'Sui Dynasty', 'manual-chronology')
    if name == 'Tang Dynasty' and 690 <= year < 705:
        return ('武周', 'Wu Zhou', 'manual-chronology')
    if name == 'Nanzhao' and 902 <= year <= 928:
        return ('大长和', 'Dachanghe', 'manual-chronology')
    if name == 'Cao Cao' and year < 220:
        # Keep the cartographic label aligned with the canonical event polity.
        # The source row is a territorial fact; it does not license calling
        # Cao Cao's living regime “曹魏” before Cao Pi's 220 accession.
        return ('曹操势力', 'Cao Cao forces', 'manual-chronology')
    if name == 'Eastern Wu' and year < 222:
        return ('孙吴势力', 'Sun Wu regime', 'manual-chronology')
    if name == 'Southern Wu':
        return ('吴（杨吴）', 'Yang Wu', 'manual-chronology')
    if name == 'Former Jin':
        return ('晋', 'Jin (Five Dynasties)', 'manual-chronology')
    if name == 'Later Jin' and year < 936:
        return ('晋', 'Jin (Five Dynasties)', 'manual-chronology')
    if name == 'Later Jin Dynasty' and year >= 1636:
        return ('清', 'Qing Dynasty', 'manual-chronology')
    if name == 'Southern Ming' and 1662 <= year <= 1672:
        return ('明郑', 'Kingdom of Tungning', 'manual-chronology')
    if name == 'Southern Ming' and year >= 1673:
        return ('三藩势力', 'Three Feudatories', 'manual-chronology')
    if name == 'Li Zicheng':
        return ('李自成势力', 'Li Zicheng forces', 'manual-chronology') if year < 1644 else ('大顺', 'Great Shun', 'manual-chronology')
    if name in ZH:
        return (ZH[name], name, 'curated')
    zh_title = zh_cache.get(props.get('Wikipedia'))
    if zh_title and any('\u3400' <= character <= '\u9fff' for character in zh_title):
        return (zh_title, name, 'wikipedia-zh-link')
    return (name, name, 'en-fallback')


def feature_from_record(record: dict, row_index: int, year: int, zh_cache: dict, *,
                        context: str, override: dict | None = None) -> dict | None:
    props = record['properties']
    geometry = clean_geometry(record['geometry'])
    if geometry is None:
        return None
    name_zh, name_en, label_basis = source_display_name(props, year, zh_cache)
    override = override or {}
    source_name = props['Name']
    output_name_zh = override.get('nameZh', name_zh)
    output_name_en = override.get('nameEn', name_en)
    output_id = override.get('id', f'cliopatria-{row_index}')
    return {
        'type': 'Feature',
        'properties': {
            'id': output_id,
            'nameZh': output_name_zh,
            'nameEn': output_name_en,
            'historicalContext': context,
            'polityRole': override.get('polityRole', 'sovereign' if not props.get('MemberOf') else 'constituent-polity'),
            'source': 'Cliopatria v0.1.3',
            'sourceRecordId': f'cliopatria-{row_index}',
            'sourceName': source_name,
            'sourceWikipedia': props.get('Wikipedia') or None,
            'sourceSeshatId': props.get('SeshatID') or None,
            'sourceMemberOf': props.get('MemberOf') or None,
            'sourceValidFrom': props['FromYear'],
            'sourceValidTo': props['ToYear'],
            'eventYear': year,
            'temporalStatus': override.get('temporalStatus', 'exact-source-range'),
            'historicalBasis': override.get('historicalBasis', 'Cliopatria row validity range'),
            'labelBasis': override.get('labelBasis', label_basis),
            'geometryBasis': override.get('geometryBasis', 'source-polygon'),
            'sourceAreaKm2': round(float(props.get('Area') or 0), 2),
            'displayPriority': override.get('displayPriority', 1000 if context == 'china' else (100 if not props.get('MemberOf') else 80)),
        },
        'geometry': rounded_geometry(geometry),
    }


def manual_feature(feature_id: str, name_zh: str, name_en: str, polygon_key: str, year: int, *,
                   basis: str, role: str = 'sovereign') -> dict:
    return {
        'type': 'Feature',
        'properties': {
            'id': feature_id,
            'nameZh': name_zh,
            'nameEn': name_en,
            'historicalContext': 'china',
            'polityRole': role,
            'source': 'historical-transition-generalization',
            'sourceRecordId': None,
            'sourceName': None,
            'sourceWikipedia': None,
            'sourceSeshatId': None,
            'sourceMemberOf': None,
            'sourceValidFrom': year,
            'sourceValidTo': year,
            'eventYear': year,
            'temporalStatus': 'historical-transition-generalization',
            'historicalBasis': basis,
            'labelBasis': 'curated',
            'geometryBasis': 'manual-generalization',
            'sourceAreaKm2': None,
            'displayPriority': 1100,
        },
        'geometry': densify(MANUAL_POLYGONS[polygon_key]),
    }


def pick_record(records_by_name: dict[str, list[tuple[int, dict]]], name: str, year: int, *, direction: str = 'after') -> tuple[int, dict] | None:
    candidates = records_by_name.get(name, [])
    active = [record for record in candidates if record[1]['properties']['FromYear'] <= year <= record[1]['properties']['ToYear']]
    if active:
        return active[0]
    if direction == 'after':
        later = [record for record in candidates if record[1]['properties']['FromYear'] > year]
        return min(later, key=lambda item: item[1]['properties']['FromYear']) if later else None
    earlier = [record for record in candidates if record[1]['properties']['ToYear'] < year]
    return max(earlier, key=lambda item: item[1]['properties']['ToYear']) if earlier else None


def has_active_record(records_by_name: dict[str, list[tuple[int, dict]]], name: str, year: int) -> bool:
    return any(record['properties']['FromYear'] <= year <= record['properties']['ToYear']
               for _, record in records_by_name.get(name, []))


def add_transition(items: list[dict], records_by_name: dict, name: str, year: int, zh_cache: dict, *,
                   display: dict, direction: str = 'after') -> None:
    selected = pick_record(records_by_name, name, year, direction=direction)
    if selected is None:
        return
    row_index, record = selected
    source = record['properties']
    override = {
        **display,
        'id': display.get('id', f'transition-{name.lower().replace(" ", "-")}-{year}'),
        'temporalStatus': 'historical-transition-generalization',
        'historicalBasis': display.get('historicalBasis', '政权存续事实已核验；源数据在该更替点缺少同年几何。'),
        'geometryBasis': f"source-adjacent-row-{source['FromYear']}-{source['ToYear']}",
        'displayPriority': display.get('displayPriority', 1100),
    }
    feature = feature_from_record(record, row_index, year, zh_cache, context='china', override=override)
    if feature:
        items.append(feature)


def skip_china_source(props: dict, year: int) -> bool:
    name = props['Name']
    # Old source rows sometimes carry a predecessor/successor name across a
    # handover; these are replaced by explicit rules below.
    if name in {'Qi', 'Yan', 'Wei', 'Zhao', 'Chu', 'Han'} and year >= -221:
        return True
    if name == 'Han Dynasty' and (8 <= year <= 22 or year >= 220):
        return True
    if name == 'Cao Cao' and year < 220:
        return False
    if name == 'Cao Cao' and year >= 224:
        return True
    if name in {'Cao Wei', 'Shu Han'} and year < 224:
        return True
    if name == 'Western Jin' and year > 425:
        return True
    if name == 'Later Yan' and year > 409:
        return True
    if name == 'Eastern Wei' and year >= 555:
        return True
    if name == 'Western Wei' and year >= 561:
        return True
    if name == 'Liang Dynasty' and year >= 561:
        return True
    if name == 'Northern Zhou' and year >= 587:
        return True
    if name == 'Sui Dynasty' and year >= 619:
        return True
    if name == 'Tang Dynasty' and year >= 907:
        return True
    if name == 'Later Liang Dynasty' and year >= 923:
        return True
    if name == 'Former Jin' and year >= 923:
        return True
    if name == 'Qi Kingdom' and year >= 925:
        return True
    if name == 'Liao Dynasty' and year < 916:
        return True
    if name == 'Yan Kingdom' and year >= 914:
        return True
    if name == 'Southern Wu' and year >= 937:
        return True
    if name == 'Southern Han' and year < 917:
        return True
    if name == 'Jingnan' and year < 924:
        return True
    if name == 'Later Han' and year >= 951:
        return True
    if name == 'Later Zhou' and year >= 960:
        return True
    if name == 'Mongol Empire' and year >= 1271:
        return True
    if name == 'Yuan Dynasty' and year >= 1368:
        return True
    if name in {'Ming Dynasty', 'Northern Yuan'} and year < 1375:
        return True
    if name == 'Later Jin Dynasty' and year < 1619:
        return True
    if name == 'Qing Dynasty' and year < 1645:
        return True
    if name == 'Southern Ming' and year > 1682:
        return True
    return False


def china_features(year: int, source: list[dict], records_by_name: dict, zh_cache: dict) -> list[dict]:
    items: list[dict] = []
    present_names: set[str] = set()
    for row_index, record in enumerate(source):
        props = record['properties']
        if not atomic(record) or not is_china_core(props):
            continue
        if not (props['FromYear'] <= year <= props['ToYear']) or skip_china_source(props, year):
            continue
        override = {}
        if props['Name'] == 'Cao Cao' and year >= 220:
            override = {'nameZh': '曹魏', 'nameEn': 'Cao Wei', 'historicalBasis': '220年曹丕建魏。'}
        if props['Name'] == 'Western Jin' and year >= 420:
            override = {'nameZh': '刘宋', 'nameEn': 'Liu Song Dynasty', 'historicalBasis': '420年刘裕建立刘宋。'}
        feature = feature_from_record(record, row_index, year, zh_cache, context='china', override=override)
        if feature:
            items.append(feature)
            present_names.add(feature['properties']['nameEn'])

    # Exact historical additions for source temporal gaps.
    if 220 <= year <= 223:
        if 'Cao Wei' not in present_names:
            add_transition(items, records_by_name, 'Cao Wei', year, zh_cache, display={'nameZh': '曹魏', 'nameEn': 'Cao Wei'})
        if 'Shu Han' not in present_names:
            display = {'nameZh': '刘备势力', 'nameEn': 'Liu Bei regime'} if year == 220 else {'nameZh': '蜀汉', 'nameEn': 'Shu Han'}
            add_transition(items, records_by_name, 'Shu Han', year, zh_cache, display=display)
    if year == 328:
        add_transition(items, records_by_name, 'Later Zhao', year, zh_cache, display={'nameZh': '后赵', 'nameEn': 'Later Zhao'})
    if 550 <= year <= 554:
        add_transition(items, records_by_name, 'Eastern Wei', year, zh_cache, display={'nameZh': '北齐', 'nameEn': 'Northern Qi'})
    if 557 <= year <= 560:
        add_transition(items, records_by_name, 'Western Wei', year, zh_cache, display={'nameZh': '北周', 'nameEn': 'Northern Zhou'})
        add_transition(items, records_by_name, 'Liang Dynasty', year, zh_cache, display={'nameZh': '南陈', 'nameEn': 'Chen Dynasty'})
    if 581 <= year <= 586:
        add_transition(items, records_by_name, 'Northern Zhou', year, zh_cache, display={'nameZh': '隋', 'nameEn': 'Sui Dynasty'})
    if year == 618:
        add_transition(items, records_by_name, 'Tang Dynasty', year, zh_cache, display={'nameZh': '唐', 'nameEn': 'Tang Dynasty'})
    if 907 <= year <= 959:
        # Use the source record whenever it covers the event year. Hand-drawn
        # or adjacent-row geometry is limited to genuine source gaps, so it
        # cannot duplicate a same-year source polity.
        if 907 <= year <= 922:
            if not has_active_record(records_by_name, 'Later Liang Dynasty', year):
                items.append(manual_feature('transition-later-liang', '后梁', 'Later Liang', 'later_liang', year, basis='907年后梁建立。'))
            if not has_active_record(records_by_name, 'Later Jin', year):
                items.append(manual_feature('transition-jin', '晋', 'Jin (Five Dynasties)', 'jin_907', year, basis='河东晋势力与后梁并立。'))
        elif 923 <= year <= 935 and not has_active_record(records_by_name, 'Later Tang', year):
            add_transition(items, records_by_name, 'Later Tang', year, zh_cache, display={'nameZh': '后唐', 'nameEn': 'Later Tang'})
        elif 951 <= year <= 959:
            items.append(manual_feature('transition-later-zhou', '后周', 'Later Zhou', 'later_zhou', year, basis='951年后周建立，至960年北宋代周。'))

        if 907 <= year < 937 and not has_active_record(records_by_name, 'Southern Wu', year):
            items.append(manual_feature('transition-wu', '吴（杨吴）', 'Yang Wu', 'wu_907', year, basis='杨吴在江淮的主要控制区概略。'))

        for name, first_year, last_year, zh, en, direction in [
            ('Former Shu', 907, 925, '前蜀', 'Former Shu', 'after'),
            ('Wuyue', 907, 959, '吴越', 'Wuyue', 'after'),
            ('Min', 909, 945, '闽', 'Min', 'after'),
            ('Southern Han', 917, 959, '南汉', 'Southern Han', 'after'),
            ('Jingnan', 924, 959, '荆南', 'Jingnan', 'after'),
            ('Later Shu', 934, 959, '后蜀', 'Later Shu', 'after'),
            ('Southern Tang', 937, 959, '南唐', 'Southern Tang', 'after'),
            ('Northern Han', 951, 959, '北汉', 'Northern Han', 'after'),
        ]:
            if first_year <= year <= last_year and not has_active_record(records_by_name, name, year):
                add_transition(items, records_by_name, name, year, zh_cache, display={'nameZh': zh, 'nameEn': en}, direction=direction)

        if 907 <= year <= 924 and not has_active_record(records_by_name, 'Qi Kingdom', year):
            add_transition(items, records_by_name, 'Qi Kingdom', year, zh_cache, display={'nameZh': '岐国', 'nameEn': 'Qi (Li Maozhen)'}, direction='after' if year < 911 else 'before')
        if 907 <= year <= 950 and not has_active_record(records_by_name, 'Southern Chu', year):
            add_transition(items, records_by_name, 'Southern Chu', year, zh_cache, display={'nameZh': '楚（马楚）', 'nameEn': 'Ma Chu'}, direction='after' if year < 911 else 'before')
        if 907 <= year < 916:
            add_transition(items, records_by_name, 'Liao Dynasty', year, zh_cache, display={'nameZh': '契丹', 'nameEn': 'Khitan'})
    if year == 960:
        add_transition(items, records_by_name, 'Northern Song', year, zh_cache, display={'nameZh': '北宋', 'nameEn': 'Northern Song'})
    if 937 <= year <= 946:
        add_transition(items, records_by_name, 'Kingdom of Dali', year, zh_cache, display={'nameZh': '大理国', 'nameEn': 'Kingdom of Dali'})
    if 1115 <= year <= 1125:
        add_transition(items, records_by_name, 'Great Jin', year, zh_cache, display={'nameZh': '金', 'nameEn': 'Great Jin'})
    if 1271 <= year <= 1293:
        add_transition(items, records_by_name, 'Yuan Dynasty', year, zh_cache, display={'nameZh': '元', 'nameEn': 'Yuan Dynasty'})
    if 1368 <= year <= 1374:
        add_transition(items, records_by_name, 'Ming Dynasty', year, zh_cache, display={'nameZh': '明', 'nameEn': 'Ming Dynasty'})
        add_transition(items, records_by_name, 'Northern Yuan', year, zh_cache, display={'nameZh': '北元', 'nameEn': 'Northern Yuan'})
    if year == 1616:
        items.append(manual_feature('transition-later-jin-1616', '后金', 'Later Jin', 'later_jin_1616', year, basis='1616年努尔哈赤建立后金。'))
    if year >= 1619 and year <= 1635:
        # Source row is precise but keeps the conventional English Later Jin label.
        for item in items:
            if item['properties']['sourceName'] == 'Later Jin Dynasty':
                item['properties']['nameZh'] = '后金'
                item['properties']['nameEn'] = 'Later Jin'
    return dedupe_items(items)


def dedupe_items(items: list[dict]) -> list[dict]:
    seen: set[tuple[str, str]] = set()
    output = []
    for item in items:
        p = item['properties']
        key = (p['nameEn'], p.get('geometryBasis', ''))
        # Preserve a source geometry if a separately-added transition geometry
        # has the same polity label, otherwise keep each distinct source row.
        if key in seen:
            continue
        seen.add(key)
        output.append(item)
    return output


def world_features(year: int, source: list[dict], zh_cache: dict) -> list[dict]:
    items = []
    for row_index, record in enumerate(source):
        props = record['properties']
        if not atomic(record) or is_china_core(props) or skip_world_source(props, year):
            continue
        if not (props['FromYear'] <= year <= props['ToYear']):
            continue
        # A malformed lingering Later Yan record has a 44 km2 polygon centuries
        # after the polity's end and is excluded from the world pass as well.
        if props['Name'] == 'Later Yan' and year > 409:
            continue
        feature = feature_from_record(record, row_index, year, zh_cache, context='world')
        if feature:
            items.append(feature)
    return items


def enforce_non_overlap(items: list[dict]) -> tuple[list[dict], dict]:
    """Produce a deterministic no-overlap rendering layer while retaining provenance."""
    normalized = []
    for item in items:
        geometry = clean_geometry(item['geometry'])
        if geometry is None:
            continue
        copy = deepcopy(item)
        copy['geometry'] = rounded_geometry(geometry)
        normalized.append(copy)
    # China data is processed first; then smaller global polities preserve local
    # detail before broad empires receive their residual geometry.
    normalized.sort(key=lambda item: (-item['properties']['displayPriority'], item['properties'].get('sourceAreaKm2') or 1e12, item['properties']['id']))
    accepted_geometries = []
    output = []
    stats = {'clipped': 0, 'suppressed': 0}
    for item in normalized:
        original = shape(item['geometry'])
        minx, miny, maxx, maxy = original.bounds
        cutters = [
            geometry for geometry in accepted_geometries
            if not (geometry.bounds[2] < minx or maxx < geometry.bounds[0] or geometry.bounds[3] < miny or maxy < geometry.bounds[1])
            and safe_intersects(geometry, original)
        ]
        render = original if not cutters else safe_difference(original, unary_union(cutters))
        if not render.is_valid:
            render = render.buffer(0)
        if render.is_empty or render.area < 1e-8:
            stats['suppressed'] += 1
            continue
        copy = deepcopy(item)
        if cutters and render.area < original.area * 0.999999:
            stats['clipped'] += 1
            copy['properties']['renderDerivation'] = 'source-or-transition-geometry-minus-higher-priority-polities'
        else:
            copy['properties']['renderDerivation'] = 'source-or-transition-geometry'
        cleaned = clean_geometry(mapping(render))
        if cleaned is None:
            stats['suppressed'] += 1
            continue
        copy['geometry'] = rounded_geometry(cleaned)
        output.append(copy)
        accepted_geometries.append(shape(cleaned))
    output.sort(key=lambda item: (item['properties']['historicalContext'], item['properties']['nameZh'], item['properties']['id']))
    return output, stats


def validate_frame(features: list[dict]) -> dict:
    invalid = 0
    overlap_pairs = 0
    geometries = []
    display_names = defaultdict(int)
    for feature in features:
        geometry = shape(feature['geometry'])
        invalid += int(not geometry.is_valid)
        geometries.append(geometry)
        display_names[feature['properties']['nameZh']] += 1
    for i, left in enumerate(geometries):
        for right in geometries[i + 1:]:
            if left.bounds[2] < right.bounds[0] or right.bounds[2] < left.bounds[0] or left.bounds[3] < right.bounds[1] or right.bounds[3] < left.bounds[1]:
                continue
            if left.intersection(right).area > 1e-12:
                overlap_pairs += 1
    return {
        'featureCount': len(features),
        'invalidGeometryCount': invalid,
        'overlapPairCount': overlap_pairs,
        'duplicateDisplayNameCount': sum(count - 1 for count in display_names.values() if count > 1),
    }


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    source = json.load(SOURCE.open(encoding='utf-8'))['features']
    events = json.load(EVENTS.open(encoding='utf-8'))
    event_years = sorted({int(event['year']) for event in events})
    zh_cache = json.load(ZH_CACHE.open(encoding='utf-8')) if ZH_CACHE.exists() else {}
    records_by_name: dict[str, list[tuple[int, dict]]] = defaultdict(list)
    for row_index, record in enumerate(source):
        records_by_name[record['properties']['Name']].append((row_index, record))

    frame_by_signature: dict[str, dict] = {}
    event_to_frame: dict[str, str] = {}
    compact_catalog: dict[str, dict] = {}
    frame_summaries = []
    global_stats = {'clipped': 0, 'suppressed': 0, 'invalid': 0, 'overlapPairs': 0, 'duplicateDisplayNames': 0}

    for year in event_years:
        combined = china_features(year, source, records_by_name, zh_cache) + world_features(year, source, zh_cache)
        rendered, topology = enforce_non_overlap(combined)
        validation = validate_frame(rendered)
        if validation['invalidGeometryCount'] or validation['overlapPairCount'] or validation['duplicateDisplayNameCount']:
            raise RuntimeError(f'frame {year} failed validation: {validation}')
        for key, value in topology.items():
            global_stats[key] += value
        global_stats['invalid'] += validation['invalidGeometryCount']
        global_stats['overlapPairs'] += validation['overlapPairCount']
        global_stats['duplicateDisplayNames'] += validation['duplicateDisplayNameCount']
        for feature in rendered:
            feature['properties'].pop('displayPriority', None)
            feature_id = canonical_key(feature)
            compact_catalog.setdefault(feature_id, feature)
            feature['properties']['catalogId'] = feature_id
        payload = json.dumps(rendered, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        signature = hashlib.sha256(payload.encode()).hexdigest()[:16]
        if signature not in frame_by_signature:
            frame_id = f'researched-{len(frame_by_signature) + 1:03d}-{year}'
            frame_by_signature[signature] = {'id': frame_id, 'firstEventYear': year, 'eventYears': [], 'features': rendered, 'validation': validation}
        frame = frame_by_signature[signature]
        frame['eventYears'].append(year)
        event_to_frame[str(year)] = frame['id']

    for frame in frame_by_signature.values():
        path = OUT_DIR / f"{frame['id']}.geojson"
        collection = {
            'type': 'FeatureCollection',
            'schemaVersion': 2,
            'coordinateReferenceSystem': 'WGS84 (EPSG:4326)',
            'frameId': frame['id'],
            'eventYears': frame['eventYears'],
            'features': frame['features'],
        }
        path.write_text(json.dumps(collection, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
        frame_summaries.append({
            'id': frame['id'],
            'path': str(path),
            'eventYears': frame['eventYears'],
            'featureCount': len(frame['features']),
        })

    index = {
        'schemaVersion': 2,
        'titleZh': '世界与中国历史政权疆域：事件年份事实层',
        'titleEn': 'World and China Historical Polities: Event-Year Fact Layer',
        'coordinateReferenceSystem': 'WGS84 (EPSG:4326)',
        'coverage': '应用 events_full.json 的全部319个事件年份，公元前246年至公元1912年。',
        'selectionRuleZh': '除明确标注的中国政权更替年外，所有政权均仅在 Cliopatria 记录的 FromYear 到 ToYear（含）覆盖事件年份时出现；不采用最近快照。',
        'renderRuleZh': '输出为单一无主权重叠渲染层。重叠时保留中国政权及较细粒度政权，较大或复合范围仅保留其不冲突部分。',
        'accuracyNoticeZh': '古代疆域常是势力范围而非现代精确国界。Cliopatria 及本数据包均不应用于领土主张、法定边界或高精度学术测绘；请按 feature 的 temporalStatus、geometryBasis 与 source 字段理解可信度。',
        'sources': [CLIOPATRA_CITATION],
        'frameCount': len(frame_summaries),
        'eventYearCount': len(event_years),
        'eventYearToFrame': event_to_frame,
        'frames': frame_summaries,
        'compactPath': str(OUT_COMPACT),
        'evidencePath': str(OUT_EVIDENCE),
        'qaPath': str(OUT_QA),
    }
    OUT_INDEX.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding='utf-8')

    compact = {
        'schemaVersion': 2,
        'coordinateReferenceSystem': 'WGS84 (EPSG:4326)',
        'featureCatalog': compact_catalog,
        'frames': [
            {'id': frame['id'], 'eventYears': frame['eventYears'], 'catalogIds': [feature['properties']['catalogId'] for feature in frame['features']]}
            for frame in frame_by_signature.values()
        ],
        'eventYearToFrame': event_to_frame,
    }
    OUT_COMPACT.write_text(json.dumps(compact, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')

    evidence = {
        'schemaVersion': 1,
        'purposeZh': '记录最终渲染层的来源、事件年选择规则和人工过渡规则。',
        'includedSources': [CLIOPATRA_CITATION],
        'excludedSourceNoticeZh': 'CHGIS V4 已仅作本地覆盖率核验，因其 EULA 限制商业使用与电子再分发，未将其任何几何或属性纳入本数据包。',
        'chinaTransitionRules': TRANSITION_RULES,
        'labelPolicyZh': '所有渲染政权均以中文显示：优先采用 Wikidata 对应条目的中文标签；无中文标签的政权采用经核定的中文历史名称或标准音译。labelBasis 记录名称来源。',
    }
    OUT_EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding='utf-8')

    qa = {
        'schemaVersion': 1,
        'eventYearCount': len(event_years),
        'frameCount': len(frame_summaries),
        'featureCatalogCount': len(compact_catalog),
        'topology': global_stats,
        'allFramesRequire': {'invalidGeometryCount': 0, 'overlapPairCount': 0, 'duplicateDisplayNameCount': 0},
        'samples': {
            str(year): {
                'frameId': event_to_frame[str(year)],
                'politiesZh': [feature['properties']['nameZh'] for feature in frame_by_signature[next(key for key, frame in frame_by_signature.items() if frame['id'] == event_to_frame[str(year)])]['features'] if feature['properties']['historicalContext'] == 'china'],
            }
            for year in [-246, -221, 220, 328, 550, 618, 907, 1127, 1206, 1279, 1368, 1408, 1616, 1644, 1755, 1851, 1911]
        },
    }
    OUT_QA.write_text(json.dumps(qa, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({
        'index': str(OUT_INDEX),
        'compact': str(OUT_COMPACT),
        'frameCount': len(frame_summaries),
        'catalogFeatures': len(compact_catalog),
        'topology': global_stats,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
