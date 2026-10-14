#!/usr/bin/env python3
"""Add source-reviewed high-priority gaps with auditable whole-map frames.

This migration deliberately uses full event-year China/world frames.  Where the
underlying source has no named local polity, the feature is explicitly an
evidence-guided regional-control inference; it never claims an exact boundary.
It is idempotent and refuses to overwrite a frame.
"""
from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from shapely.geometry import mapping, shape

import build_transition_event_frame as transition
import map_fact_builder as map_builder
from generate_event_year_frame import add_to_compact_catalogue, adjacent_frames


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAMES = ASSETS / "historical_territories_researched"
SPECS_PATH = ROOT / "tools" / "transition_frame_specs.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value: Any, *, compact: bool = False) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=None if compact else 2,
                               separators=(",", ":") if compact else None) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def feature_geometry(frame_id: str, feature_id: str) -> dict[str, Any]:
    doc = load(FRAMES / f"{frame_id}.geojson")
    for feature in doc["features"]:
        if feature.get("properties", {}).get("id") == feature_id:
            return deepcopy(feature["geometry"])
    raise ValueError(f"missing seed geometry {frame_id}/{feature_id}")


def source_geometry(name: str, year: int) -> dict[str, Any]:
    _, rows, _ = transition.source_rows()
    _, record = transition.exact_row(rows, name=name, year=year)
    return deepcopy(record["geometry"])


def evidence(*, feature_id: str, name_zh: str, name_en: str, display: str,
             geometry: dict[str, Any], basis: str, method: str, anchor: str,
             refs: list[str], components: list[str], context: str = "china",
             priority: int = 1260) -> dict[str, Any]:
    return {
        "featureId": feature_id, "nameZh": name_zh, "nameEn": name_en,
        "polityDisplayNameZh": display,
        "representationLabelZh": f"{display}主要控制区推断（非精确国界）",
        "historicalContext": context, "polityRole": "regional-control",
        "historicalBasis": basis, "inferenceMethodZh": method,
        "geographicalAnchorZh": anchor, "inferenceConfidence": "low",
        "evidenceRefs": refs, "sourceComponents": components,
        "geometry": geometry, "displayPriority": priority,
    }


def frame_specs() -> list[dict[str, Any]]:
    # The older 217/219 Liu Bei geometries were built from named commandery and
    # locality anchors.  Their difference is the only reviewed in-project
    # regional reference for Hanzhong at this scale; it is retained only as a
    # disclosed, non-exact regional-control geometry in these rebuilt full maps.
    liubei_219 = shape(feature_geometry("researched-345-219-hanzhong", "curated-liubei-yizhou-hanzhong-jingzhou-219"))
    liubei_217 = shape(feature_geometry("researched-469-217-liubei-yizhou", "inferred-liubei-yizhou-217"))
    liubei_214 = feature_geometry("researched-477-214-liubei-yizhou-after", "inferred-liubei-yizhou-214")
    hanzhong = liubei_219.difference(liubei_217).buffer(0)
    if hanzhong.is_empty:
        raise ValueError("Hanzhong control reference unexpectedly empty")

    # The post-219 Liu Bei geometry is the first available Shu Han source row.
    # The remainder of the pre-loss Liu Bei regional geometry is used only to
    # display the documented Jingzhou transfer to Sun Quan, not a new border.
    shu_224 = shape(source_geometry("Shu Han", 224))
    jingzhou_transfer = liubei_219.difference(shu_224).buffer(0)
    if jingzhou_transfer.is_empty:
        raise ValueError("Jingzhou transfer reference unexpectedly empty")
    liaodong = source_geometry("Liaodong", -206)
    dayuan = {
        "type": "Polygon",
        "coordinates": [[
            [70.53, 40.73], [70.82, 41.03], [71.54, 41.26], [72.39, 41.27],
            [73.35, 41.06], [74.15, 40.82], [74.02, 40.40], [73.70, 39.83],
            [73.18, 39.45], [72.52, 39.28], [71.79, 39.32], [71.18, 39.54],
            [70.70, 39.89], [70.53, 40.34], [70.53, 40.73],
        ]],
    }
    common = ["Cliopatria v0.1.3：事件年中国与世界政权完整图层。"]
    return [
        {
            "frameId": "researched-544--101-dayuan", "year": -101, "baseYear": -101,
            "reasonZh": "李广利伐大宛：以前101年全图呈现汉朝远征所涉的大宛区域",
            "historicalBasis": "前101年贰师将军李广利攻大宛。大宛通常定位为费尔干纳盆地；Cliopatria 没有大宛的同年政权多边形，因此只以明确标示为非精确国界的盆地区域呈现，不把现代行政界当作古国边界。",
            "addEvidenceGuidedFeatures": [evidence(
                feature_id="inferred-dayuan-ferghana--101", name_zh="大宛（费尔干纳盆地）", name_en="Dayuan in the Ferghana Valley", display="大宛",
                geometry=dayuan, context="world", priority=1300,
                basis="《史记·大宛列传》所记贰师将军伐大宛；学界通常将大宛定位于费尔干纳盆地。",
                method="以费尔干纳盆地的山地—河谷地貌范围和贵山等文献地理锚点构成非矩形区域，仅表示大宛的主要活动区域。",
                anchor="费尔干纳盆地、锡尔河上游与贵山（今苦盏一带）的文献地理锚点",
                refs=["https://ctext.org/shiji/da-wan-lie-zhuan", "https://depts.washington.edu/silkroad/texts/hhshu/notes2.html", "https://dergipark.org.tr/tr/pub/mtad/article/1639402"],
                components=common + ["费尔干纳盆地的地貌与文献地理锚点；未将现代国界作为大宛国界。"],
            )],
        },
        {
            "frameId": "researched-545-215-before-hanzhong", "year": 215, "baseYear": 215,
            "reasonZh": "曹操平定汉中前：全图保留张鲁在汉中的主要控制区",
            "historicalBasis": "建安二十年曹操进攻汉中前，张鲁政权仍控制汉中；刘备已据益州，孙刘湘水划界发生在同年稍后。本帧以完整215年图层和经审校的区域控制推断呈现该先后关系。",
            "addEvidenceGuidedFeatures": [
                evidence(feature_id="inferred-liubei-yizhou-pre-xiang-215", name_zh="刘备势力（益州与荆南）", name_en="Liu Bei regime in Yizhou and southern Jingzhou", display="刘备势力", geometry=liubei_214, priority=1270,
                         basis="215年湘水划界前，刘备已据益州且仍以荆南为重要根据地。", method="沿用成都、益州与公安—荆南的史料地理锚点构成的非矩形区域，并在215年完整图层上重新裁剪。", anchor="成都、益州与公安—荆南", refs=["https://ctext.org/text.pl?if=gb&node=603400&remap=gb"], components=common + ["成都、益州与荆南的审校地理锚点。"]),
                evidence(feature_id="inferred-zhanglu-hanzhong-215", name_zh="张鲁汉中政权", name_en="Zhang Lu's Hanzhong regime", display="张鲁汉中政权", geometry=mapping(hanzhong), priority=1290,
                         basis="建安二十年曹操攻汉中前，张鲁据汉中；同年张鲁降曹后该政权结束。", method="以汉中盆地、阳平关和定军山方向的史料锚点，结合既有217—219年已审校控制区差分，构成非矩形主要控制区。", anchor="汉中盆地、阳平关、南郑", refs=["https://ctext.org/wiki.pl?chapter=761257&if=gb", "https://ctext.org/text.pl?if=gb&node=603400&remap=gb"], components=common + ["汉中盆地及阳平关—南郑地理锚点；仅作非精确区域控制推断。"]),
            ],
        },
        {
            "frameId": "researched-546-215-after-hanzhong", "year": 215, "baseYear": 215, "snapshotSequenceInYear": 10,
            "reasonZh": "曹操平定汉中后：全图移除已降张鲁政权",
            "historicalBasis": "建安二十年张鲁降曹，汉中转入曹操势力控制；刘备既有益州与荆南控制仍保留，湘水划界另由同年稍后事件表示。",
            "addEvidenceGuidedFeatures": [evidence(
                feature_id="inferred-liubei-yizhou-pre-xiang-215-after", name_zh="刘备势力（益州与荆南）", name_en="Liu Bei regime in Yizhou and southern Jingzhou", display="刘备势力", geometry=liubei_214, priority=1270,
                basis="曹操平汉中并未改变刘备在益州和荆南的既有主要控制区。", method="以成都、益州与公安—荆南的史料地理锚点构成非矩形区域，并在215年完整图层上重新裁剪。", anchor="成都、益州与公安—荆南", refs=["https://ctext.org/text.pl?if=gb&node=603400&remap=gb"], components=common + ["成都、益州与荆南的审校地理锚点。"]
            )],
        },
        {
            "frameId": "researched-547-219-before-jingzhou", "year": 219, "baseYear": 219, "snapshotSequenceInYear": 20,
            "reasonZh": "樊城战役阶段：全图保留刘备在汉中与荆州西部的主要控制区",
            "historicalBasis": "219年刘备取得汉中后，关羽北伐樊城时仍镇守荆州；吕蒙袭取荆州在同年稍后。本帧不把随后失守的荆州提前从刘备势力中移除。",
            "addEvidenceGuidedFeatures": [evidence(
                feature_id="inferred-liubei-hanzhong-jingzhou-219", name_zh="刘备势力（益州、汉中与荆州西部）", name_en="Liu Bei regime before Jingzhou loss", display="刘备势力", geometry=mapping(liubei_219), priority=1290,
                basis="219年定军山后刘备取得汉中；关羽北伐前仍镇守荆州西部。", method="以益州、汉中和湘水分界后荆州西部的审校地理锚点构成非矩形区域，并在219年完整图层上重新裁剪。", anchor="成都、汉中、江陵及荆州西部", refs=["https://ctext.org/wiki.pl?chapter=192241&if=gb", "https://ctext.org/text.pl?if=gb&node=603400&remap=gb"], components=common + ["益州、汉中与荆州西部的审校地理锚点。"]
            )],
        },
        {
            "frameId": "researched-548-219-after-jingzhou", "year": 219, "baseYear": 219, "snapshotSequenceInYear": 30,
            "reasonZh": "吕蒙袭取荆州后：全图表示刘备失去荆州西部、孙吴取得该区域",
            "historicalBasis": "219年吕蒙袭取荆州、关羽败亡后，刘备集团失去荆州西部；孙吴控制范围扩展至该地区。刘备在益州、汉中仍存，故不把其后221年建蜀汉的政体倒灌为本年正式国号。",
            "addSourceFeatures": [{
                "sourceName": "Shu Han", "sourceYear": 224, "featureId": "transition-liubei-post-jingzhou-219", "nameZh": "刘备势力（益州、汉中）", "nameEn": "Liu Bei regime after Jingzhou loss", "polityRole": "sovereign", "historicalContext": "china", "displayPriority": 1290,
                "temporalStatus": "historical-transition-generalization", "geometryBasis": "source-adjacent-row-224-237-for-post-jingzhou-liubei", "historicalBasis": "219年荆州失守后刘备仍控制益州、汉中；224年蜀汉来源多边形仅作该剩余核心区的相邻空间参照。",
            }],
            "addEvidenceGuidedFeatures": [evidence(
                feature_id="inferred-sunwu-jingzhou-after-219", name_zh="孙吴势力（新得荆州西部）", name_en="Sun Quan's regime in newly acquired western Jingzhou", display="孙吴势力", geometry=mapping(jingzhou_transfer), priority=1300,
                basis="219年吕蒙袭取荆州，关羽败亡，原由刘备控制的荆州西部转入孙吴。", method="以前图刘备已审校的益州—汉中—荆州西部区域，扣除战后刘备的益州、汉中核心区，所得荆州部分作为孙吴新增的非精确控制区。", anchor="江陵、公安、夷陵及荆州西部", refs=["https://ctext.org/wiki.pl?chapter=192241&if=gb", "https://ctext.org/datawiki.pl?if=gb&res=391758"], components=common + ["219年前后刘备控制区与224年蜀汉核心区的空间差分；仅作非精确区域控制推断。"]
            )],
        },
        {
            "frameId": "researched-549-238-before-liaodong", "year": 238, "baseYear": 238,
            "reasonZh": "司马懿平辽东前：全图保留公孙渊在辽东的主要控制区",
            "historicalBasis": "景初二年司马懿征辽东前，公孙渊在辽东自立燕王；Cliopatria 无238年同名多边形。辽东的可用历史区域来源仅作地理锚点，明确不作为238年的精确边界。",
            "addEvidenceGuidedFeatures": [evidence(
                feature_id="inferred-gongsun-liaodong-238", name_zh="公孙渊辽东政权", name_en="Gongsun Yuan's Liaodong regime", display="公孙渊辽东政权", geometry=liaodong, priority=1300,
                basis="238年司马懿围襄平、平定公孙渊，说明战前公孙氏以辽东为核心割据。", method="以辽东郡—襄平的历史地理区域多边形为锚点，在238年完整图层中作低置信度的非精确控制区表示。", anchor="辽东郡、襄平（今辽阳一带）", refs=["https://ctext.org/sanguozhi/wen-di-ji", "https://ctext.org/wiki.pl?chapter=192241&if=gb"], components=common + ["Cliopatria 所存辽东历史区域多边形仅用作辽东地理锚点，非238年精确国界。"]
            )],
        },
        {
            "frameId": "researched-550-238-after-liaodong", "year": 238, "baseYear": 238, "snapshotSequenceInYear": 10,
            "reasonZh": "司马懿平辽东后：全图移除公孙渊政权并恢复曹魏直接控制",
            "historicalBasis": "238年襄平陷落，公孙渊被杀，辽东重新纳入曹魏直接控制；后图不再保留公孙氏政权。",
        },
    ]


def add_frames(specs: list[dict[str, Any]]) -> None:
    index_path = ASSETS / "historical_territories_researched_index.json"
    compact_path = ASSETS / "territories_gpt_compact.json"
    index, compact = load(index_path), load(compact_path)
    known = {row["id"] for row in index["frames"]}
    existing_specs = load(SPECS_PATH)
    by_id = {row.get("frameId"): row for row in existing_specs}
    for spec in specs:
        if spec["frameId"] not in by_id:
            existing_specs.append(spec)
    if len({row.get("frameId") for row in existing_specs}) != len(existing_specs):
        raise ValueError("duplicate transition frame specification")
    save(SPECS_PATH, existing_specs)
    for spec in specs:
        frame_id = spec["frameId"]
        if frame_id in known:
            continue
        features, topology, validation = transition.build(spec)
        if any(validation[key] for key in ("invalidGeometryCount", "overlapPairCount", "duplicateDisplayNameCount")):
            raise RuntimeError(f"{frame_id} failed validation: {validation}")
        year, sequence = int(spec["year"]), int(spec.get("snapshotSequenceInYear", 0))
        path = FRAMES / f"{frame_id}.geojson"
        if path.exists():
            raise FileExistsError(path)
        continuity = adjacent_frames(index, year)
        collection = {"type": "FeatureCollection", "schemaVersion": 4, "coordinateReferenceSystem": "WGS84 (EPSG:4326)", "frameId": frame_id, "eventYears": [year], "metadata": {"snapshotYear": year, "snapshotSequenceInYear": sequence, "generationMode": "historical-transition-event-frame", "generationReasonZh": spec["reasonZh"], "historicalBasis": spec["historicalBasis"], "transitionDisclosureZh": "本帧使用事件年完整中国与世界图层；证据引导区域均显式标注为推断、非精确国界，并经过无正面积重叠裁剪。", "continuity": continuity}, "features": features}
        save(path, collection)
        index["frames"].append({"id": frame_id, "path": str(path), "eventYears": [year], "snapshotYear": year, "snapshotSequenceInYear": sequence, "featureCount": len(features), "generationMode": "historical-transition-event-frame", "generationReasonZh": spec["reasonZh"], "historicalBasis": spec["historicalBasis"], "continuity": continuity})
        if str(year) not in index["eventYearToFrame"]:
            index["eventYearToFrame"][str(year)] = frame_id
        add_to_compact_catalogue(compact, year=year, frame_id=frame_id, features=features)
        known.add(frame_id)
    index["frames"].sort(key=lambda row: (row.get("snapshotYear", 0), row.get("snapshotSequenceInYear", 0), row["id"]))
    index["frameCount"] = len(index["frames"])
    index["eventYearCount"] = len(index["eventYearToFrame"])
    index["schemaVersion"] = max(int(index.get("schemaVersion", 1)), 4)
    save(index_path, index)
    save(compact_path, compact, compact=True)


def upsert(rows: list[dict[str, Any]], additions: list[dict[str, Any]]) -> None:
    pos = {row["id"]: i for i, row in enumerate(rows)}
    for row in additions:
        if row["id"] in pos:
            rows[pos[row["id"]]] = row
        else:
            pos[row["id"]] = len(rows)
            rows.append(row)


def map_view(event_id: str, label: str, year: int, sequence: int, frame: str, focus: list[str], represented: list[str]) -> dict[str, Any]:
    return {"id": f"{event_id}-{frame}", "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence, "frameId": frame, "focusPolityIds": focus, "representedPolityIds": represented}


def event(event_id: str, name: str, dynasty: str, period: str, year: int, sequence: int, typ: str, location: str, coords: list[float], short: str, detail: str, tags: list[str], primary: str, relations: list[dict[str, str]], participants: list[dict[str, str]], default: dict[str, Any], basis: str, before: dict[str, Any] | None = None, after: dict[str, Any] | None = None) -> dict[str, Any]:
    territorial = before is not None
    return {"id": event_id, "nameZh": name, "dynastyId": dynasty, "timelinePeriodId": period, "year": year, "endYear": None, "sequenceInYear": sequence, "type": typ, "importance": 5 if territorial else 4, "location": location, "locationCoords": coords, "shortDesc": short, "detail": detail, "relatedEventIds": [], "relatedFigureIds": unique([p["figureId"] for p in participants if p.get("figureId")]), "tags": tags, "primaryPolityId": primary, "involvedPolityIds": [r["polityId"] for r in relations], "polityRelations": relations, "participants": participants, "territoryChange": {"mode": "requires-before-after" if territorial else "no-territorial-change", "basisZh": basis}, "mapViews": {"default": default, "before": before, "after": after} if territorial else {"default": default}}


def bind(bindings: list[dict[str, str]], frame_id: str, feature_id: str, polity_id: str) -> None:
    row = {"frameId": frame_id, "featureId": feature_id, "polityId": polity_id}
    if row not in bindings:
        bindings.append(row)


def update_data() -> None:
    events, figures, polities, rulers = (load(ASSETS / name) for name in ("events_full.json", "figures_full.json", "polities_full.json", "rulerships_full.json"))
    bindings_doc = load(ASSETS / "territory_polity_bindings.json")
    presence_doc = load(ASSETS / "territorial_presence_periods.json")
    upsert(polities, [
        {"id": "dayuan", "nameZh": "大宛", "nameEn": "Dayuan", "startYear": -130, "endYear": -100, "capital": "贵山（地望有争议）", "capitalCoords": [69.60, 40.29], "dynastyId": "han", "color": "#7A6D4F", "note": "汉代史籍所称中亚费尔干纳盆地政权。其精确边界与首府位置存在学术争议，地图仅呈现有明确说明的区域控制推断。"},
        {"id": "zhanglu_hanzhong_regime", "nameZh": "张鲁汉中政权", "nameEn": "Zhang Lu's Hanzhong regime", "startYear": 190, "endYear": 215, "capital": "南郑", "capitalCoords": [107.03, 33.07], "dynastyId": "han", "color": "#886C52", "note": "张鲁据汉中形成的地方军政与宗教组织，215年曹操攻汉中后张鲁降，政权终结。"},
        {"id": "gongsun_yuan_liaodong_regime", "nameZh": "公孙渊辽东政权", "nameEn": "Gongsun Yuan's Liaodong regime", "startYear": 237, "endYear": 238, "capital": "襄平", "capitalCoords": [123.18, 41.27], "dynastyId": "sanguo", "color": "#7E6654", "note": "公孙渊据辽东割据，237年自立燕王，238年司马懿围襄平后被平定。"},
    ])
    upsert(figures, [
        {"id": "han_li_guangli", "dynastyId": "han", "nameZh": "李广利", "nameEn": "Li Guangli", "birthYear": None, "deathYear": -88, "domain": "military", "tags": ["贰师将军", "大宛"], "shortBio": "汉武帝时将领，率军远征大宛，迫其献天马并与汉结约。", "achievements": ["率军伐大宛", "拓展汉与中亚交通"], "relatedEventIds": []},
        {"id": "dayuan_wugua", "dynastyId": "han", "nameZh": "毋寡", "nameEn": "Mu Gua", "birthYear": None, "deathYear": None, "domain": "ruler", "tags": ["大宛", "贰师之战"], "shortBio": "《史记》所记大宛王；贰师之战后与汉军议和。", "achievements": ["参与汉大宛战争后的议和"], "relatedEventIds": []},
        {"id": "han_zhanglu", "dynastyId": "han", "nameZh": "张鲁", "nameEn": "Zhang Lu", "birthYear": None, "deathYear": 216, "domain": "ruler", "tags": ["汉中", "五斗米道"], "shortBio": "东汉末据汉中，以五斗米道组织地方军政；215年降曹。", "achievements": ["据守汉中", "形成地方军政组织"], "relatedEventIds": []},
        {"id": "wu_lvmeng", "dynastyId": "sanguo", "nameZh": "吕蒙", "nameEn": "Lü Meng", "birthYear": 178, "deathYear": 220, "domain": "military", "tags": ["孙吴", "荆州"], "shortBio": "孙吴将领，219年袭取荆州，擒杀关羽。", "achievements": ["袭取荆州", "破关羽"], "relatedEventIds": []},
        {"id": "cao_caoren", "dynastyId": "han", "nameZh": "曹仁", "nameEn": "Cao Ren", "birthYear": 168, "deathYear": 223, "domain": "military", "tags": ["曹操", "樊城"], "shortBio": "曹操宗族将领，219年坚守樊城抵御关羽。", "achievements": ["樊城守备"], "relatedEventIds": []},
        {"id": "gongsun_yuan", "dynastyId": "sanguo", "nameZh": "公孙渊", "nameEn": "Gongsun Yuan", "birthYear": None, "deathYear": 238, "domain": "ruler", "tags": ["辽东", "燕王"], "shortBio": "辽东割据者，237年自立燕王，238年为司马懿所平。", "achievements": ["维持辽东割据"], "relatedEventIds": []},
    ])
    upsert(rulers, [
        {"id": "ruler_dayuan_wugua", "figureId": "dayuan_wugua", "polityId": "dayuan", "authorityType": "sovereign", "nameZh": "毋寡", "titleZh": "大宛王", "startYear": -101, "endYear": -101, "eraNames": [], "tags": ["大宛"], "shortDesc": "贰师之战时期《史记》所见的大宛王。", "achievements": ["与汉军议和"], "note": ""},
        {"id": "ruler_zhanglu_hanzhong", "figureId": "han_zhanglu", "polityId": "zhanglu_hanzhong_regime", "authorityType": "leader", "nameZh": "张鲁", "titleZh": "汉宁太守、汉中首领", "startYear": 190, "endYear": 215, "eraNames": [], "tags": ["汉中"], "shortDesc": "汉中地方军政与宗教组织的首领，215年降曹。", "achievements": ["据守汉中"], "note": ""},
        {"id": "ruler_caowei_simayi_liaodong", "figureId": "jin_simayi", "polityId": "caowei", "authorityType": "leader", "nameZh": "司马懿", "titleZh": "太尉、辽东征讨统帅", "startYear": 238, "endYear": 238, "eraNames": [], "tags": ["辽东"], "shortDesc": "景初二年奉命率军征辽东、围襄平的曹魏统帅。", "achievements": ["平定公孙渊"], "note": ""},
        {"id": "ruler_gongsun_yuan", "figureId": "gongsun_yuan", "polityId": "gongsun_yuan_liaodong_regime", "authorityType": "sovereign", "nameZh": "公孙渊", "titleZh": "燕王", "startYear": 237, "endYear": 238, "eraNames": [], "tags": ["辽东"], "shortDesc": "237年自立燕王，238年辽东政权覆亡。", "achievements": ["据辽东自立"], "note": ""},
    ])
    p = lambda f, role, polity, ruler=None: {"figureId": f, "role": role, "polityId": polity, **({"rulerTermId": ruler} if ruler else {})}
    additions = [
        event("event_xihan_dayuan_campaign", "李广利伐大宛（贰师之战）", "han", "han", -101, 0, "military", "费尔干纳盆地", [71.78, 40.39], "李广利攻大宛，战后获良马并与大宛结约，汉朝西域经营进一步推进。", "前101年，汉武帝命贰师将军李广利再伐大宛，围贵山而迫其求和。汉军获得良马并建立更稳定的西域交通联系。大宛地望通常指费尔干纳盆地，但其精确疆界仍有学术争议，地图只标示公开说明的盆地主要活动区域。", ["大宛", "贰师将军", "西域"], "xihan", [{"polityId": "xihan", "relationType": "primary", "role": "发动远征的西汉"}, {"polityId": "dayuan", "relationType": "target", "role": "被远征并议和的大宛"}], [p("han_liuche", "下令远征的汉武帝", "xihan", "emperor_xihan_005"), p("han_li_guangli", "贰师将军、远征统帅", "xihan"), p("dayuan_wugua", "大宛王、议和一方", "dayuan", "ruler_dayuan_wugua")], map_view("event_xihan_dayuan_campaign", "李广利伐大宛（前101）", -101, 0, "researched-544--101-dayuan", ["xihan", "dayuan"], ["xihan", "dayuan"]), "战争促成外交与交通联系，未形成可验证的汉朝对大宛稳定领土并吞；使用前101年独立全图和明确标注的大宛区域。"),
        event("event_donghan_cao_hanzhong", "曹操平定汉中，张鲁降曹", "han", "han", 215, 0, "military", "汉中、阳平关", [106.93, 32.82], "曹操攻汉中，张鲁降附；汉中转入曹操势力控制。", "215年，曹操攻取阳平关并进军汉中，张鲁最终降曹。汉中作为益州北部门户转入曹操势力控制；同年稍后的孙刘湘水划界另列事件，避免把两项变化混入一图。", ["汉中", "张鲁", "曹操"], "cao_cao_regime", [{"polityId": "cao_cao_regime", "relationType": "primary", "role": "攻取汉中的曹操势力"}, {"polityId": "zhanglu_hanzhong_regime", "relationType": "target", "role": "降附并终结的张鲁汉中政权"}], [p("han_caocao", "征讨汉中的最高决策者", "cao_cao_regime", "ruler_cao_cao_regime_caocao"), p("han_zhanglu", "汉中首领、降附者", "zhanglu_hanzhong_regime", "ruler_zhanglu_hanzhong")], map_view("event_donghan_cao_hanzhong", "曹操平定汉中之后", 215, 10, "researched-546-215-after-hanzhong", ["cao_cao_regime"], ["cao_cao_regime"]), "张鲁降曹使汉中从张鲁政权转入曹操势力；湘水划界的变化不并入本事件。", map_view("event_donghan_cao_hanzhong", "曹操平定汉中之前", 215, 0, "researched-545-215-before-hanzhong", ["cao_cao_regime", "zhanglu_hanzhong_regime"], ["cao_cao_regime", "zhanglu_hanzhong_regime"]), map_view("event_donghan_cao_hanzhong", "曹操平定汉中之后", 215, 10, "researched-546-215-after-hanzhong", ["cao_cao_regime"], ["cao_cao_regime"])),
        event("event_donghan_fancheng", "樊城之战与关羽北伐", "han", "han", 219, 20, "military", "襄阳、樊城", [112.16, 32.05], "关羽北伐围樊城，水淹七军，后因孙吴袭荆州而退兵。", "219年关羽自荆州北伐，围樊城并因汉水暴涨俘于禁、威震华夏。此战未形成稳定的新政权边界；同年稍后的吕蒙袭荆州改变刘备与孙吴的区域控制，另以独立前后图表达。", ["关羽", "樊城", "水淹七军"], "liubei_regime", [{"polityId": "liubei_regime", "relationType": "primary", "role": "发动北伐的刘备势力"}, {"polityId": "cao_cao_regime", "relationType": "opponent", "role": "樊城守军所属的曹操势力"}], [p("shu_liubei", "刘备势力领袖", "liubei_regime", "ruler_liubei_regime"), p("shu_guanyu", "北伐主将", "liubei_regime"), p("han_caocao", "曹操势力领袖", "cao_cao_regime", "ruler_cao_cao_regime_caocao"), p("cao_caoren", "樊城守将", "cao_cao_regime")], map_view("event_donghan_fancheng", "樊城之战阶段（219）", 219, 20, "researched-547-219-before-jingzhou", ["liubei_regime", "cao_cao_regime"], ["liubei_regime", "cao_cao_regime"]), "樊城战役造成军事态势变化但未形成可验证的稳定政权领土转移；使用219年战役发生时的独立全图。"),
        event("event_donghan_jingzhou_fall", "吕蒙袭取荆州，关羽败亡", "han", "han", 219, 30, "military", "江陵、麦城", [111.68, 30.40], "吕蒙袭取荆州，关羽败走麦城被擒，刘备失去荆州西部。", "219年吕蒙趁关羽北伐袭取荆州，关羽败走麦城后被擒杀。刘备集团失去荆州西部，孙吴取得该区域；刘备仍控制益州、汉中，不能把221年建蜀汉后的国号或疆域提前投射到本年。", ["荆州", "吕蒙", "关羽"], "sun_wu_regime", [{"polityId": "sun_wu_regime", "relationType": "primary", "role": "袭取荆州的孙吴势力"}, {"polityId": "liubei_regime", "relationType": "target", "role": "失去荆州西部的刘备势力"}], [p("wu_sunquan", "孙吴势力领袖", "sun_wu_regime", "ruler_sunwu_sunquan"), p("wu_lvmeng", "袭取荆州的主将", "sun_wu_regime"), p("shu_liubei", "失去荆州的刘备势力领袖", "liubei_regime", "ruler_liubei_regime"), p("shu_guanyu", "荆州守将、败亡者", "liubei_regime")], map_view("event_donghan_jingzhou_fall", "吕蒙袭取荆州之后", 219, 30, "researched-548-219-after-jingzhou", ["sun_wu_regime"], ["sun_wu_regime"]), "吕蒙袭取荆州后，刘备势力失去荆州西部，孙吴取得该区域；刘备仍保有益州、汉中。", map_view("event_donghan_jingzhou_fall", "吕蒙袭取荆州之前", 219, 20, "researched-547-219-before-jingzhou", ["liubei_regime"], ["liubei_regime"]), map_view("event_donghan_jingzhou_fall", "吕蒙袭取荆州之后", 219, 30, "researched-548-219-after-jingzhou", ["sun_wu_regime"], ["sun_wu_regime"])),
        event("event_caowei_liaodong", "司马懿平辽东，灭公孙渊", "sanguo", "three_kingdoms", 238, 10, "military", "辽东、襄平", [123.18, 41.27], "司马懿围襄平，公孙渊败亡，辽东重归曹魏直接控制。", "238年，司马懿率军征辽东，围攻襄平。公孙渊政权覆亡，曹魏恢复对辽东的直接控制。公孙氏控制区的精确边界缺乏同年可靠多边形，前图采用明示为低置信度的辽东区域推断，后图则移除该政权。", ["辽东", "公孙渊", "司马懿"], "caowei", [{"polityId": "caowei", "relationType": "primary", "role": "平定辽东的曹魏"}, {"polityId": "gongsun_yuan_liaodong_regime", "relationType": "target", "role": "被平定的公孙渊辽东政权"}], [p("caowei_caorui", "曹魏皇帝", "caowei", "emperor_caowei_003"), p("jin_simayi", "辽东征讨统帅", "caowei", "ruler_caowei_simayi_liaodong"), p("gongsun_yuan", "辽东政权首领", "gongsun_yuan_liaodong_regime", "ruler_gongsun_yuan")], map_view("event_caowei_liaodong", "司马懿平辽东之后", 238, 10, "researched-550-238-after-liaodong", ["caowei"], ["caowei"]), "公孙渊政权在238年襄平陷落后终结，辽东重新纳入曹魏直接控制。", map_view("event_caowei_liaodong", "司马懿平辽东之前", 238, 0, "researched-549-238-before-liaodong", ["caowei", "gongsun_yuan_liaodong_regime"], ["caowei", "gongsun_yuan_liaodong_regime"]), map_view("event_caowei_liaodong", "司马懿平辽东之后", 238, 10, "researched-550-238-after-liaodong", ["caowei"], ["caowei"])),
    ]
    upsert(events, additions)
    by_id = {row["id"]: row for row in events}
    # Place the two 215 transitions and all three 219 transitions in their
    # known order; avoid a same-year dynasty separator crossing them.
    by_id["event_donghan_027"]["sequenceInYear"] = 20
    by_id["event_donghan_027"]["mapViews"]["after"]["snapshotSequenceInYear"] = 20
    by_id["event_donghan_027"]["mapViews"]["default"] = deepcopy(by_id["event_donghan_027"]["mapViews"]["after"])
    # 215 has two independent territorial transitions.  The Zhang Lu surrender
    # precedes the later Xiang River partition; 219 likewise has the Hanzhong
    # gain before the later Jingzhou loss.  Split the continuous-presence
    # ranges at their explicit sequence points so the map gate checks the
    # correct state rather than demanding a post-event polity on an after map.
    periods = {row["id"]: row for row in presence_doc["periods"]}
    periods["liubei-yizhou-and-jingnan-214-215"].update({"endYear": 215, "endSequenceInYear": 20, "endInclusive": False})
    periods["liubei-yizhou-west-jingzhou-215-219"].update({"startYear": 215, "startSequenceInYear": 20, "endYear": 219, "endSequenceInYear": 30, "endInclusive": False})
    periods["liubei-yizhou-hanzhong-west-jingzhou-219-221"].update({"startYear": 219, "startSequenceInYear": 0, "endYear": 219, "endSequenceInYear": 30, "endInclusive": False})
    # The 215 post-Hanzhong state still precedes the Xiang River settlement,
    # hence it must visibly retain the then-current Liu Bei regional control.
    hanzhong_after = by_id["event_donghan_cao_hanzhong"]["mapViews"]["default"]
    hanzhong_after["focusPolityIds"] = ["cao_cao_regime", "liubei_regime"]
    hanzhong_after["representedPolityIds"] = ["cao_cao_regime", "liubei_regime"]
    for fid, ids in {
        "han_liuche": ["event_xihan_dayuan_campaign"], "han_li_guangli": ["event_xihan_dayuan_campaign"], "dayuan_wugua": ["event_xihan_dayuan_campaign"], "han_caocao": ["event_donghan_cao_hanzhong", "event_donghan_fancheng"], "han_zhanglu": ["event_donghan_cao_hanzhong"], "shu_liubei": ["event_donghan_fancheng", "event_donghan_jingzhou_fall"], "shu_guanyu": ["event_donghan_fancheng", "event_donghan_jingzhou_fall"], "cao_caoren": ["event_donghan_fancheng"], "wu_sunquan": ["event_donghan_jingzhou_fall"], "wu_lvmeng": ["event_donghan_jingzhou_fall"], "caowei_caorui": ["event_caowei_liaodong"], "jin_simayi": ["event_caowei_liaodong"], "gongsun_yuan": ["event_caowei_liaodong"],
    }.items():
        row = next(item for item in figures if item["id"] == fid)
        row["relatedEventIds"] = unique(row.get("relatedEventIds", []) + ids)
    bindings = bindings_doc.setdefault("bindings", [])
    for frame_id, feature_id, polity_id in [
        ("researched-544--101-dayuan", "inferred-dayuan-ferghana--101", "dayuan"),
        ("researched-545-215-before-hanzhong", "inferred-zhanglu-hanzhong-215", "zhanglu_hanzhong_regime"),
        ("researched-545-215-before-hanzhong", "inferred-liubei-yizhou-pre-xiang-215", "liubei_regime"),
        ("researched-546-215-after-hanzhong", "inferred-liubei-yizhou-pre-xiang-215-after", "liubei_regime"),
        ("researched-547-219-before-jingzhou", "inferred-liubei-hanzhong-jingzhou-219", "liubei_regime"),
        ("researched-548-219-after-jingzhou", "transition-liubei-post-jingzhou-219", "liubei_regime"),
        ("researched-548-219-after-jingzhou", "inferred-sunwu-jingzhou-after-219", "sun_wu_regime"),
        ("researched-549-238-before-liaodong", "inferred-gongsun-liaodong-238", "gongsun_yuan_liaodong_regime"),
    ]:
        bind(bindings, frame_id, feature_id, polity_id)
    # Bind raw-source protagonist features deterministically by source name.
    raw = {"xihan": "Han Dynasty", "cao_cao_regime": "Cao Cao", "caowei": "Cao Wei"}
    for frame_id, needed in {
        "researched-544--101-dayuan": ["xihan"], "researched-545-215-before-hanzhong": ["cao_cao_regime"], "researched-546-215-after-hanzhong": ["cao_cao_regime"], "researched-547-219-before-jingzhou": ["cao_cao_regime"], "researched-549-238-before-liaodong": ["caowei"], "researched-550-238-after-liaodong": ["caowei"],
    }.items():
        doc = load(FRAMES / f"{frame_id}.geojson")
        for polity_id in needed:
            candidates = [f["properties"]["id"] for f in doc["features"] if f["properties"].get("sourceName") == raw[polity_id]]
            if len(candidates) != 1:
                raise ValueError(f"{frame_id}/{polity_id}: expected one source feature, got {candidates}")
            bind(bindings, frame_id, candidates[0], polity_id)
    save(ASSETS / "events_full.json", events)
    save(ASSETS / "figures_full.json", figures)
    save(ASSETS / "polities_full.json", polities)
    save(ASSETS / "rulerships_full.json", rulers)
    save(ASSETS / "territory_polity_bindings.json", bindings_doc)
    save(ASSETS / "territorial_presence_periods.json", presence_doc)


def main() -> int:
    add_frames(frame_specs())
    update_data()
    print(json.dumps({"status": "completed", "eventIds": ["event_xihan_dayuan_campaign", "event_donghan_cao_hanzhong", "event_donghan_fancheng", "event_donghan_jingzhou_fall", "event_caowei_liaodong"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
