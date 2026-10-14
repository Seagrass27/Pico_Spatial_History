#!/usr/bin/env python3
"""Complete the remaining source-reviewed major-event gaps.

This batch deliberately joins chronology, actors, time-bounded rulership,
polity relations, and independently generated whole-map frames.  It is
idempotent, so rerunning it repairs the same records rather than appending
duplicates.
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


def append_unique(values: list[str], additions: list[str]) -> None:
    for value in additions:
        if value not in values:
            values.append(value)


def view(
    view_id: str,
    label: str,
    year: int,
    frame_id: str,
    focus: list[str],
    represented: list[str],
) -> dict[str, Any]:
    return {
        "id": view_id,
        "label": label,
        "year": year,
        "snapshotYear": year,
        "snapshotSequenceInYear": 0,
        "frameId": frame_id,
        "focusPolityIds": focus,
        "representedPolityIds": represented,
    }


def event(
    *,
    event_id: str,
    name: str,
    dynasty_id: str,
    timeline_period_id: str,
    year: int,
    sequence: int,
    event_type: str,
    location: str,
    coords: list[float] | None,
    short_desc: str,
    detail: str,
    tags: list[str],
    primary: str,
    relations: list[dict[str, str]],
    participants: list[dict[str, str]],
    default: dict[str, Any],
    basis: str,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
) -> dict[str, Any]:
    territorial = before is not None and after is not None
    # A whole-map frame can be an annual snapshot while two same-year timeline
    # events still need a deterministic order.  The view's explicit sequence
    # records that it is the post-event state at this event point.
    default["snapshotSequenceInYear"] = sequence
    return {
        "id": event_id,
        "nameZh": name,
        "dynastyId": dynasty_id,
        "year": year,
        "endYear": None,
        "type": event_type,
        "importance": 5 if territorial else 4,
        "location": location,
        "locationCoords": coords,
        "shortDesc": short_desc,
        "detail": detail,
        "relatedEventIds": [],
        "relatedFigureIds": list(dict.fromkeys(item["figureId"] for item in participants if item.get("figureId"))),
        "tags": tags,
        "timelinePeriodId": timeline_period_id,
        "sequenceInYear": sequence,
        "primaryPolityId": primary,
        "involvedPolityIds": [item["polityId"] for item in relations],
        "polityRelations": relations,
        "participants": participants,
        "territoryChange": {
            "mode": "requires-before-after" if territorial else "no-territorial-change",
            "basisZh": basis,
        },
        "mapViews": (
            {"default": default, "before": before, "after": after}
            if territorial else {"default": default}
        ),
    }


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")

    polity_rows = [
        {
            "id": "han_zhao",
            "nameZh": "汉赵",
            "nameEn": "Han-Zhao",
            "startYear": 304,
            "endYear": 329,
            "capital": "左国城、后迁平阳",
            "capitalCoords": [110.94, 37.74],
            "dynastyId": "jin",
            "color": "#9B5F4A",
            "note": "刘渊于304年建国号汉，刘曜于319年改国号赵，史称汉赵或前赵，329年亡于后赵。",
        },
        {
            "id": "goguryeo",
            "nameZh": "高句丽",
            "nameEn": "Goguryeo",
            "startYear": 37,
            "endYear": 668,
            "capital": "平壤城",
            "capitalCoords": [125.75, 39.03],
            "dynastyId": "tang",
            "color": "#5B7C9D",
            "note": "东北亚古国，645年抵御唐太宗东征，668年为唐与新罗联军所灭。",
        },
        {
            "id": "abbasid_caliphate",
            "nameZh": "阿拔斯哈里发国",
            "nameEn": "Abbasid Caliphate",
            "startYear": 750,
            "endYear": 1258,
            "capital": "库法、后迁巴格达",
            "capitalCoords": [44.40, 32.04],
            "dynastyId": "tang",
            "color": "#827046",
            "note": "750年建立的伊斯兰帝国；751年其军队在怛罗斯与唐军交战。",
        },
    ]
    upsert(polities, polity_rows)

    figure_rows = [
        {
            "id": "figure_emperor_tang_002",
            "dynastyId": "tang",
            "nameZh": "李世民",
            "nameEn": "Li Shimin",
            "birthYear": 598,
            "deathYear": 649,
            "domain": "ruler",
            "tags": ["唐太宗", "贞观"],
            "shortBio": "唐太宗，贞观时期的统治者，645年亲征高句丽。",
            "achievements": ["开创贞观政治", "加强边疆经营"],
            "relatedEventIds": [],
        },
        {
            "id": "figure_emperor_tang_009",
            "dynastyId": "tang",
            "nameZh": "李隆基",
            "nameEn": "Li Longji",
            "birthYear": 685,
            "deathYear": 762,
            "domain": "ruler",
            "tags": ["唐玄宗", "开元", "天宝"],
            "shortBio": "唐玄宗，怛罗斯之战发生于其天宝年间。",
            "achievements": ["开元时期整顿政务", "发展对外交流"],
            "relatedEventIds": [],
        },
        {
            "id": "figure_emperor_tang_012",
            "dynastyId": "tang",
            "nameZh": "李适",
            "nameEn": "Li Shi",
            "birthYear": 742,
            "deathYear": 805,
            "domain": "ruler",
            "tags": ["唐德宗", "建中"],
            "shortBio": "唐德宗，780年采纳杨炎建议推行两税法。",
            "achievements": ["推动战后财政整顿"],
            "relatedEventIds": [],
        },
        {
            "id": "figure_emperor_houjin_001",
            "dynastyId": "wudai",
            "nameZh": "石敬瑭",
            "nameEn": "Shi Jingtang",
            "birthYear": 892,
            "deathYear": 942,
            "domain": "ruler",
            "tags": ["后晋高祖", "燕云十六州"],
            "shortBio": "后晋高祖，936年借契丹兵力建立后晋，并割让燕云十六州。",
            "achievements": ["建立后晋"],
            "relatedEventIds": [],
        },
        {
            "id": "jin_liu_yuan",
            "dynastyId": "jin",
            "nameZh": "刘渊",
            "nameEn": "Liu Yuan",
            "birthYear": None,
            "deathYear": 310,
            "domain": "ruler",
            "tags": ["汉赵", "匈奴"],
            "shortBio": "南匈奴贵族，304年在左国城建国号汉，后世称其政权为汉赵或前赵。",
            "achievements": ["建立汉赵政权"],
            "relatedEventIds": [],
        },
        {
            "id": "sui_yangxuangan",
            "dynastyId": "sui",
            "nameZh": "杨玄感",
            "nameEn": "Yang Xuangan",
            "birthYear": 571,
            "deathYear": 613,
            "domain": "military",
            "tags": ["隋末起兵"],
            "shortBio": "隋大臣杨素之子，613年趁炀帝东征高句丽时在黎阳起兵，旋告失败。",
            "achievements": ["发动613年反隋起兵"],
            "relatedEventIds": [],
        },
        {
            "id": "goguryeo_bojang",
            "dynastyId": "tang",
            "nameZh": "高句丽宝藏王",
            "nameEn": "King Bojang of Goguryeo",
            "birthYear": None,
            "deathYear": 682,
            "domain": "ruler",
            "tags": ["高句丽末王"],
            "shortBio": "高句丽末代国王，645年唐太宗东征时在位。",
            "achievements": ["在唐军东征期间维持高句丽政权"],
            "relatedEventIds": [],
        },
        {
            "id": "abbasid_al_saffah",
            "dynastyId": "tang",
            "nameZh": "阿布·阿拔斯",
            "nameEn": "al-Saffah",
            "birthYear": 721,
            "deathYear": 754,
            "domain": "ruler",
            "tags": ["阿拔斯王朝", "哈里发"],
            "shortBio": "阿拔斯王朝首任哈里发；751年怛罗斯之战发生于其统治时期。",
            "achievements": ["建立阿拔斯哈里发国"],
            "relatedEventIds": [],
        },
        {
            "id": "abbasid_ziyad_ibn_salih",
            "dynastyId": "tang",
            "nameZh": "齐亚德·本·萨利赫",
            "nameEn": "Ziyad ibn Salih",
            "birthYear": None,
            "deathYear": None,
            "domain": "military",
            "tags": ["怛罗斯", "阿拔斯将领"],
            "shortBio": "751年怛罗斯之战中阿拔斯方面的将领。",
            "achievements": ["参与怛罗斯之战"],
            "relatedEventIds": [],
        },
        {
            "id": "tang_yang_yan",
            "dynastyId": "tang",
            "nameZh": "杨炎",
            "nameEn": "Yang Yan",
            "birthYear": 727,
            "deathYear": 781,
            "domain": "political",
            "tags": ["两税法", "宰相"],
            "shortBio": "唐德宗时宰相，780年建议并推行两税法。",
            "achievements": ["推动两税法"],
            "relatedEventIds": [],
        },
        {
            "id": "yuan_bayan",
            "dynastyId": "yuan",
            "nameZh": "伯颜",
            "nameEn": "Bayan of the Baarin",
            "birthYear": 1236,
            "deathYear": 1295,
            "domain": "military",
            "tags": ["元灭南宋", "临安"],
            "shortBio": "元朝将领，统率南下大军，于1276年进占临安。",
            "achievements": ["统军攻占临安"],
            "relatedEventIds": [],
        },
    ]
    upsert(figures, figure_rows)

    ruler_rows = [
        {"id": "ruler_han_zhao_liu_yuan", "figureId": "jin_liu_yuan", "polityId": "han_zhao", "authorityType": "sovereign", "nameZh": "刘渊", "titleZh": "汉王、后称帝", "startYear": 304, "endYear": 310, "eraNames": ["元熙"], "tags": ["汉赵开国者"], "shortDesc": "304年建国号汉。", "achievements": ["建立汉赵"], "note": ""},
        {"id": "ruler_goguryeo_bojang", "figureId": "goguryeo_bojang", "polityId": "goguryeo", "authorityType": "sovereign", "nameZh": "宝藏王", "titleZh": "高句丽国王", "startYear": 642, "endYear": 668, "eraNames": [], "tags": ["高句丽末王"], "shortDesc": "645年唐军东征时的高句丽国王。", "achievements": ["维持高句丽末期统治"], "note": ""},
        {"id": "ruler_abbasid_al_saffah", "figureId": "abbasid_al_saffah", "polityId": "abbasid_caliphate", "authorityType": "sovereign", "nameZh": "阿布·阿拔斯", "titleZh": "阿拔斯哈里发", "startYear": 750, "endYear": 754, "eraNames": [], "tags": ["阿拔斯王朝首任哈里发"], "shortDesc": "751年怛罗斯之战发生于其统治时期。", "achievements": ["建立阿拔斯王朝"], "note": ""},
    ]
    upsert(rulers, ruler_rows)
    ruler_figures = {
        "emperor_tang_002": "figure_emperor_tang_002",
        "emperor_tang_009": "figure_emperor_tang_009",
        "emperor_tang_012": "figure_emperor_tang_012",
        "emperor_houjin_001": "figure_emperor_houjin_001",
    }
    for ruler in rulers:
        if ruler.get("id") in ruler_figures:
            ruler["figureId"] = ruler_figures[ruler["id"]]

    by_figure = {row.get("id"): row for row in figures if isinstance(row.get("id"), str)}
    if "figure_emperor_ming_012" in by_figure:
        by_figure["figure_emperor_ming_012"]["dynastyId"] = "ming"

    liu_yuan = {"figureId": "jin_liu_yuan", "role": "建国者、汉王", "polityId": "han_zhao", "rulerTermId": "ruler_han_zhao_liu_yuan"}
    sui_yang = {"figureId": "figure_emperor_sui_002", "role": "隋炀帝", "polityId": "sui", "rulerTermId": "emperor_sui_002"}
    tang_taizong = {"figureId": "figure_emperor_tang_002", "role": "唐太宗、东征最高决策者", "polityId": "tang", "rulerTermId": "emperor_tang_002"}
    tang_xuanzong = {"figureId": "figure_emperor_tang_009", "role": "唐玄宗", "polityId": "tang", "rulerTermId": "emperor_tang_009"}
    tang_dezong = {"figureId": "figure_emperor_tang_012", "role": "唐德宗", "polityId": "tang", "rulerTermId": "emperor_tang_012"}
    liao_taizong = {"figureId": "figure_emperor_liao_002", "role": "辽太宗", "polityId": "liao", "rulerTermId": "emperor_liao_002"}
    houjin_gaozu = {"figureId": "figure_emperor_houjin_001", "role": "后晋高祖、割让者", "polityId": "houjin", "rulerTermId": "emperor_houjin_001"}
    jin_taizong = {"figureId": "figure_emperor_jindyn_002", "role": "金太宗、灭辽时期最高统治者", "polityId": "jindyn", "rulerTermId": "emperor_jindyn_002"}
    liao_tianzuo = {"figureId": "figure_emperor_liao_009", "role": "辽天祚帝、被俘者", "polityId": "liao", "rulerTermId": "emperor_liao_009"}
    yuan_kublai = {"figureId": "figure_emperor_yuan_002", "role": "元世祖、南下最高决策者", "polityId": "yuan", "rulerTermId": "emperor_yuan_002"}
    song_gong = {"figureId": "figure_emperor_nansong_007", "role": "宋恭帝、降者", "polityId": "nansong", "rulerTermId": "emperor_nansong_007"}
    ming_jiajing = {"figureId": "figure_emperor_ming_012", "role": "明世宗", "polityId": "ming", "rulerTermId": "emperor_ming_012"}

    han_before = view("event_jin_han_zhao_founding-before", "刘渊建汉之前", 303, "researched-399-303-han-zhao-before", ["xijin"], ["xijin"])
    han_after = view("event_jin_han_zhao_founding-after", "刘渊建汉之后", 304, "researched-412-304-han-zhao-after", ["han_zhao"], ["han_zhao", "xijin"])
    talas_before = view("event_tang_talas-before", "怛罗斯之战之前", 750, "researched-404-750-talas-before", ["tang", "abbasid_caliphate"], ["tang", "abbasid_caliphate"])
    talas_after = view("event_tang_talas-after", "怛罗斯之战之后", 751, "researched-405-751-talas", ["tang", "abbasid_caliphate"], ["tang", "abbasid_caliphate"])
    yanyun_before = view("event_liao_004-before", "割让燕云之前", 935, "researched-408-935-yan-yun-before", ["liao"], ["liao"])
    yanyun_after = view("event_liao_004-after", "割让燕云之后", 936, "researched-184-936", ["liao", "houjin"], ["liao", "houjin"])
    jin_liao_before = view("event_jindyn_002-before", "金灭辽之前", 1124, "researched-409-1124-jin-liao-before", ["jindyn", "liao"], ["jindyn", "liao"])
    jin_liao_after = view("event_jindyn_002-after", "金灭辽之后", 1125, "researched-413-1125-jin-liao-after", ["jindyn"], ["jindyn", "beisong", "xixia"])
    linan_before = view("event_yuan_linan_fall-before", "临安失守之前", 1275, "researched-251-1275", ["yuan", "nansong"], ["yuan", "nansong"])
    linan_after = view("event_yuan_linan_fall-after", "临安失守之后", 1276, "researched-410-1276-linan", ["yuan", "nansong"], ["yuan", "nansong"])

    additions = [
        event(
            event_id="event_jin_han_zhao_founding", name="刘渊建汉（汉赵建立）", dynasty_id="jin", timeline_period_id="western_jin", year=304, sequence=10, event_type="political",
            location="左国城（今山西吕梁离石一带）", coords=[110.94, 37.74],
            short_desc="刘渊在左国城建国号汉，十六国动乱由此展开。",
            detail="304年，南匈奴贵族刘渊在左国城建国号汉，自称汉王。其政权后由刘曜于319年改国号赵，史称汉赵或前赵。建国初期的实际控制范围有限，地图只显示依据左国城、离石锚点推断的核心控制区，不把后期最大版图提前投射到304年。",
            tags=["十六国", "汉赵", "刘渊"], primary="han_zhao",
            relations=[{"polityId": "han_zhao", "relationType": "primary", "role": "新建的汉赵政权"}, {"polityId": "xijin", "relationType": "opponent", "role": "西晋中央政权"}],
            participants=[liu_yuan], default=han_after, before=han_before, after=han_after,
            basis="304年刘渊建汉形成新的区域政权；前图为建国前西晋状态，后图显示明确披露的初创核心控制区推断。",
        ),
        event(
            event_id="event_sui_yangdi_accession", name="杨广即位", dynasty_id="sui", timeline_period_id="sui", year=604, sequence=10, event_type="political",
            location="大兴城", coords=[108.95, 34.27], short_desc="隋文帝崩，杨广即位，是为隋炀帝。",
            detail="604年，隋文帝杨坚去世，太子杨广即位，改元大业。此后隋朝进入营建东都、开凿大运河和经营边疆的阶段，也逐步累积了沉重的财政与徭役压力。",
            tags=["隋炀帝", "皇位继承"], primary="sui", relations=[{"polityId": "sui", "relationType": "primary", "role": "隋朝"}], participants=[sui_yang],
            default=view("event_sui_yangdi_accession-map", "杨广即位（604）", 604, "researched-401-604-sui-yangdi", ["sui"], ["sui"]),
            basis="皇位继承未改变隋朝既有疆域，使用604年独立生成的同年全图。",
        ),
        event(
            event_id="event_sui_yangxuangan_rebellion", name="杨玄感起兵", dynasty_id="sui", timeline_period_id="sui", year=613, sequence=10, event_type="military",
            location="黎阳、东都洛阳", coords=[114.02, 35.60], short_desc="杨玄感乘隋炀帝东征高句丽时在黎阳起兵，围攻东都后失败。",
            detail="613年，杨玄感趁隋炀帝第二次东征高句丽时在黎阳起兵，进逼东都洛阳。隋军回援后，杨玄感西退并兵败被杀。起兵虽未建立可持续的独立政权，却显示出隋末统治危机的加深。",
            tags=["隋末民变", "杨玄感"], primary="sui", relations=[{"polityId": "sui", "relationType": "primary", "role": "隋朝"}],
            participants=[sui_yang, {"figureId": "sui_yangxuangan", "role": "起兵领袖"}],
            default=view("event_sui_yangxuangan_rebellion-map", "杨玄感起兵（613）", 613, "researched-402-613-yangxuangan", ["sui"], ["sui"]),
            basis="杨玄感起兵没有形成可持续、可考边界的独立政权；地图展示613年隋朝全局状态，不虚构叛军国界。",
        ),
        event(
            event_id="event_tang_goguryeo_campaign", name="唐太宗征高句丽", dynasty_id="tang", timeline_period_id="tang", year=645, sequence=10, event_type="military",
            location="辽东、安市城", coords=[123.16, 40.36], short_desc="唐太宗亲征高句丽，攻取辽东多城但安市城久攻不克后班师。",
            detail="645年，唐太宗亲率大军东征高句丽，先后攻取辽东、白岩等城，后在安市城受阻并因补给和季节因素班师。此役没有使高句丽灭亡，故地图保留唐与高句丽并存的同年政权状态。",
            tags=["唐与高句丽", "辽东", "安市城"], primary="tang", relations=[{"polityId": "tang", "relationType": "primary", "role": "唐朝"}, {"polityId": "goguryeo", "relationType": "target", "role": "被东征的高句丽"}],
            participants=[tang_taizong, {"figureId": "tang_liji", "role": "唐军将领", "polityId": "tang"}, {"figureId": "goguryeo_bojang", "role": "高句丽国王", "polityId": "goguryeo", "rulerTermId": "ruler_goguryeo_bojang"}],
            default=view("event_tang_goguryeo_campaign-map", "唐太宗征高句丽（645）", 645, "researched-403-645-tang-goguryeo", ["tang", "goguryeo"], ["tang", "goguryeo"]),
            basis="645年东征未改变两国的持续政权状态，使用同年独立全图。",
        ),
        event(
            event_id="event_tang_talas", name="怛罗斯之战", dynasty_id="tang", timeline_period_id="tang", year=751, sequence=10, event_type="military",
            location="怛罗斯河流域（今哈萨克斯坦南部）", coords=[71.37, 42.90], short_desc="高仙芝率唐军在怛罗斯与阿拔斯军交战，因葛逻禄倒戈而失利。",
            detail="751年，唐安西都护府将领高仙芝在怛罗斯与阿拔斯军交战，葛逻禄部倒戈后唐军失利。战后唐朝在中亚的军事经营受挫，但不应把这场战役简化为立即划定一条精确国界；前后图分别呈现战前与战后可考的完整政权状态。",
            tags=["怛罗斯", "唐朝", "阿拔斯"], primary="tang", relations=[{"polityId": "tang", "relationType": "primary", "role": "唐军所属政权"}, {"polityId": "abbasid_caliphate", "relationType": "opponent", "role": "阿拔斯哈里发国"}],
            participants=[tang_xuanzong, {"figureId": "tang_gaoxianzhi", "role": "唐军主将", "polityId": "tang"}, {"figureId": "abbasid_al_saffah", "role": "阿拔斯哈里发", "polityId": "abbasid_caliphate", "rulerTermId": "ruler_abbasid_al_saffah"}, {"figureId": "abbasid_ziyad_ibn_salih", "role": "阿拔斯方面将领", "polityId": "abbasid_caliphate"}],
            default=talas_after, before=talas_before, after=talas_after,
            basis="怛罗斯之战改变了唐朝在中亚的军事态势；前后图均为按各自年份独立生成的完整政权图，不将战役活动区误作精确国界。",
        ),
        event(
            event_id="event_tang_two_tax_law", name="两税法推行", dynasty_id="tang", timeline_period_id="tang", year=780, sequence=10, event_type="institution",
            location="长安", coords=[108.95, 34.27], short_desc="唐德宗采纳杨炎建议，实行两税法以整顿战后财政。",
            detail="780年，唐德宗采纳宰相杨炎建议，实行两税法，按户等和财产征税，夏秋两征，取代租庸调及其后累积的杂税。该制度反映了安史之乱后户籍、土地与财政结构的变化。",
            tags=["两税法", "唐德宗", "财政"], primary="tang", relations=[{"polityId": "tang", "relationType": "primary", "role": "推行制度的唐朝"}], participants=[tang_dezong, {"figureId": "tang_yang_yan", "role": "制度建议者、宰相", "polityId": "tang"}],
            default=view("event_tang_two_tax_law-map", "两税法推行（780）", 780, "researched-407-780-two-tax", ["tang"], ["tang"]),
            basis="财政制度变革不直接改变政权疆域，使用780年独立生成的同年全图。",
        ),
        event(
            event_id="event_yuan_linan_fall", name="元军攻占临安", dynasty_id="yuan", timeline_period_id="song", year=1276, sequence=10, event_type="military",
            location="临安（今浙江杭州）", coords=[120.16, 30.25], short_desc="伯颜率元军进占临安，宋恭帝降，南宋中央政权瓦解。",
            detail="1276年，伯颜率元军进占临安，宋恭帝赵㬎降元，南宋中央朝廷瓦解。宋室残余仍在福建、广东沿海继续抗元，直至1279年崖山之战结束；因此后图仍保留南宋残余政权，而非提前把1279年的终局投射到临安失守当年。",
            tags=["元灭宋", "临安", "伯颜"], primary="yuan", relations=[{"polityId": "yuan", "relationType": "primary", "role": "进占临安的元朝"}, {"polityId": "nansong", "relationType": "target", "role": "临安失守后的南宋残余政权"}],
            participants=[yuan_kublai, {"figureId": "yuan_bayan", "role": "南下主将", "polityId": "yuan"}, song_gong], default=linan_after, before=linan_before, after=linan_after,
            basis="1276年临安失守改变南宋中央控制状态，但南宋尚未在1279年前完全覆亡；前后图分别保留该差异。",
        ),
        event(
            event_id="event_ming_wokou_war", name="东南抗倭", dynasty_id="ming", timeline_period_id="ming", year=1553, sequence=10, event_type="military",
            location="浙江、福建沿海", coords=[120.15, 29.99], short_desc="戚继光、俞大猷等整军抗倭，东南沿海倭患在1560年代逐步平定。",
            detail="1550年代至1560年代，东南沿海倭患严重。戚继光练成戚家军，俞大猷等协同作战，至1567年前后倭患大体平定。倭寇由多种海上武装与走私网络构成，并非拥有稳定疆域的国家，地图不将其伪画为固定政权领土。",
            tags=["抗倭", "戚继光", "俞大猷"], primary="ming", relations=[{"polityId": "ming", "relationType": "primary", "role": "组织沿海防务的明朝"}], participants=[ming_jiajing, {"figureId": "ming_qijiguang", "role": "抗倭将领", "polityId": "ming"}, {"figureId": "ming_yudayou", "role": "抗倭将领", "polityId": "ming"}],
            default=view("event_ming_wokou_war-map", "东南抗倭（1553）", 1553, "researched-411-1553-wokou", ["ming"], ["ming"]),
            basis="倭患是流动海上武装与沿海治安危机，并无可验证的稳定主权边界；使用1553年明朝全局图。",
        ),
    ]

    # Correct two reviewed records that existed under inaccurate date/range or
    # lacked the relationship and map contracts.
    additions.extend([
        event(
            event_id="event_liao_004", name="后晋割让燕云十六州", dynasty_id="liao", timeline_period_id="five_dynasties_ten_kingdoms", year=936, sequence=20, event_type="political",
            location="燕云十六州", coords=[116.41, 39.90], short_desc="石敬瑭为酬契丹援立，割让燕云十六州，辽获南下战略重地。",
            detail="936年，石敬瑭借契丹兵力建立后晋，为酬谢援助而割让燕云十六州。辽由此取得太行、燕山一线的战略要地，长期改变中原王朝的北方防务格局。前后图分别展示割让前的后唐—辽状态与割让后的后晋—辽状态。",
            tags=["燕云十六州", "辽", "后晋"], primary="liao", relations=[{"polityId": "liao", "relationType": "primary", "role": "取得燕云的辽朝"}, {"polityId": "houjin", "relationType": "ally", "role": "依辽建国并割让燕云的后晋"}], participants=[liao_taizong, houjin_gaozu], default=yanyun_after, before=yanyun_before, after=yanyun_after,
            basis="936年燕云由后晋割让给辽；使用935年割让前全图与936年割让后全图，避免将两种状态混在同一地图。",
        ),
        event(
            event_id="event_jindyn_002", name="金灭辽", dynasty_id="jindyn", timeline_period_id="song", year=1125, sequence=20, event_type="military",
            location="应州、阴山一带", coords=[113.18, 39.55], short_desc="辽天祚帝被俘，辽朝灭亡，金取代辽成为北方主要强权。",
            detail="1125年，辽天祚帝耶律延禧被金军俘获，辽朝灭亡。金在阿骨打去世后由金太宗完颜晟统治，继承并整合辽的北方领土。前图保留金、辽并存；后图将同年来源中的金、辽范围合并为金，避免把已亡的辽继续画为并立政权。",
            tags=["金灭辽", "辽亡", "宋金"], primary="jindyn", relations=[{"polityId": "jindyn", "relationType": "primary", "role": "灭辽后的金朝"}, {"polityId": "liao", "relationType": "target", "role": "被灭亡的辽朝"}], participants=[jin_taizong, liao_tianzuo], default=jin_liao_after, before=jin_liao_before, after=jin_liao_after,
            basis="1125年辽天祚帝被俘、辽亡；后图以同年金辽来源多边形合并为金，消除已亡辽朝的错误并立显示。",
        ),
    ])
    upsert(events, additions)

    related_events = {
        "jin_liu_yuan": ["event_jin_han_zhao_founding"],
        "figure_emperor_sui_002": ["event_sui_yangdi_accession", "event_sui_yangxuangan_rebellion"],
        "sui_yangxuangan": ["event_sui_yangxuangan_rebellion"],
        "figure_emperor_tang_002": ["event_tang_goguryeo_campaign"],
        "tang_liji": ["event_tang_goguryeo_campaign"],
        "goguryeo_bojang": ["event_tang_goguryeo_campaign"],
        "figure_emperor_tang_009": ["event_tang_talas"],
        "tang_gaoxianzhi": ["event_tang_talas"],
        "abbasid_al_saffah": ["event_tang_talas"],
        "abbasid_ziyad_ibn_salih": ["event_tang_talas"],
        "figure_emperor_tang_012": ["event_tang_two_tax_law"],
        "tang_yang_yan": ["event_tang_two_tax_law"],
        "figure_emperor_liao_002": ["event_liao_004"],
        "figure_emperor_houjin_001": ["event_liao_004"],
        "figure_emperor_jindyn_002": ["event_jindyn_002"],
        "figure_emperor_liao_009": ["event_jindyn_002"],
        "figure_emperor_yuan_002": ["event_yuan_linan_fall"],
        "yuan_bayan": ["event_yuan_linan_fall"],
        "figure_emperor_nansong_007": ["event_yuan_linan_fall"],
        "figure_emperor_ming_012": ["event_ming_wokou_war"],
        "ming_qijiguang": ["event_ming_wokou_war"],
        "ming_yudayou": ["event_ming_wokou_war"],
    }
    for figure_id, event_ids in related_events.items():
        if figure_id in by_figure:
            by_figure[figure_id].setdefault("relatedEventIds", [])
            append_unique(by_figure[figure_id]["relatedEventIds"], event_ids)

    bindings = [
        ("researched-399-303-han-zhao-before", "cliopatria-1673", "xijin"),
        ("researched-412-304-han-zhao-after", "cliopatria-1673", "xijin"),
        ("researched-412-304-han-zhao-after", "inferred-han-zhao-304", "han_zhao"),
        ("researched-401-604-sui-yangdi", "cliopatria-2499", "sui"),
        ("researched-402-613-yangxuangan", "cliopatria-2537", "sui"),
        ("researched-403-645-tang-goguryeo", "cliopatria-2758", "tang"),
        ("researched-403-645-tang-goguryeo", "cliopatria-2718", "goguryeo"),
        ("researched-404-750-talas-before", "cliopatria-3125", "tang"),
        ("researched-404-750-talas-before", "cliopatria-3141", "abbasid_caliphate"),
        ("researched-405-751-talas", "cliopatria-3154", "tang"),
        ("researched-405-751-talas", "cliopatria-3177", "abbasid_caliphate"),
        ("researched-407-780-two-tax", "cliopatria-3252", "tang"),
        ("researched-408-935-yan-yun-before", "cliopatria-4158", "liao"),
        ("researched-184-936", "cliopatria-4190", "liao"),
        ("researched-184-936", "cliopatria-4175", "houjin"),
        ("researched-409-1124-jin-liao-before", "cliopatria-5287", "liao"),
        ("researched-409-1124-jin-liao-before", "transition-great-jin-1124", "jindyn"),
        ("researched-413-1125-jin-liao-after", "transition-jin-after-liao-1125", "jindyn"),
        ("researched-413-1125-jin-liao-after", "cliopatria-5017", "beisong"),
        ("researched-413-1125-jin-liao-after", "cliopatria-4841", "xixia"),
        ("researched-251-1275", "transition-yuan-dynasty-1275", "yuan"),
        ("researched-251-1275", "cliopatria-6411", "nansong"),
        ("researched-410-1276-linan", "transition-yuan-dynasty-1276", "yuan"),
        ("researched-410-1276-linan", "cliopatria-6411", "nansong"),
        ("researched-411-1553-wokou", "cliopatria-8926", "ming"),
    ]
    bindings_doc.setdefault("bindings", [])
    known = {(row.get("frameId"), row.get("featureId"), row.get("polityId")) for row in bindings_doc["bindings"] if isinstance(row, dict)}
    for frame_id, feature_id, polity_id in bindings:
        if (frame_id, feature_id, polity_id) not in known:
            bindings_doc["bindings"].append({"frameId": frame_id, "featureId": feature_id, "polityId": polity_id})

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    print(json.dumps({"newOrCorrectedEventIds": [row["id"] for row in additions], "newPolityIds": [row["id"] for row in polity_rows], "newRulerIds": [row["id"] for row in ruler_rows], "bindingCount": len(bindings)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
