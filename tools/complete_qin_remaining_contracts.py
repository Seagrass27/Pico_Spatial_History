#!/usr/bin/env python3
"""Complete the remaining Qin events after the detailed six-state migration."""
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
    index = load("historical_territories_researched_index.json")
    by_event = {row["id"]: row for row in events}
    by_polity = {row["id"]: row for row in polities}
    by_ruler = {row["id"]: row for row in rulers}
    frames = {row["id"]: row for row in index["frames"]}

    upsert(polities, {
        "id": "touman_xiongnu_confederation", "nameZh": "头曼时期匈奴联盟", "nameEn": "Xiongnu under Touman",
        "startYear": -220, "endYear": -209, "capital": "漠北单于庭", "capitalCoords": [108.0, 45.0],
        "dynastyId": "qin", "color": "#6B7B8E",
        "note": "头曼单于统领的草原部落联盟；前215年蒙恬北击后北徙，前209年冒顿杀头曼并重建匈奴单于政权。",
    })
    by_polity = {row["id"]: row for row in polities}

    for figure in [
        {"id": "qin_renxiao", "dynastyId": "qin", "nameZh": "任嚣", "nameEn": "Ren Xiao", "birthYear": None, "deathYear": -206, "domain": "military", "tags": ["岭南", "南海尉"], "shortBio": "秦将，参与岭南经营，后任南海尉。", "achievements": ["参与秦军南征与岭南郡县经营"], "relatedEventIds": []},
        {"id": "qin_zhaotuo", "dynastyId": "qin", "nameZh": "赵佗", "nameEn": "Zhao Tuo", "birthYear": -240, "deathYear": -137, "domain": "military", "tags": ["岭南", "南海龙川令"], "shortBio": "秦末南海郡官吏，后建立南越国；在秦代岭南经营中任职。", "achievements": ["参与岭南经营", "后建立南越国"], "relatedEventIds": []},
        {"id": "qin_shilu", "dynastyId": "qin", "nameZh": "史禄", "nameEn": "Shi Lu", "birthYear": None, "deathYear": None, "domain": "engineer", "tags": ["灵渠", "水利"], "shortBio": "相传为秦代灵渠工程主持者之一；灵渠沟通湘江、漓江水系，服务岭南军运。", "achievements": ["主持或参与灵渠工程"], "relatedEventIds": []},
        {"id": "xiongnu_touman", "dynastyId": "qin", "nameZh": "头曼", "nameEn": "Touman", "birthYear": None, "deathYear": -209, "domain": "ruler", "tags": ["匈奴", "单于", "蒙恬"], "shortBio": "冒顿之父；蒙恬北击时为匈奴单于，战后率部北徙。", "achievements": ["统领冒顿即位前的匈奴联盟"], "relatedEventIds": []},
    ]:
        upsert(figures, figure)

    upsert(rulers, {
        "id": "ruler_touman_xiongnu", "figureId": "xiongnu_touman", "polityId": "touman_xiongnu_confederation",
        "authorityType": "sovereign", "nameZh": "头曼", "titleZh": "匈奴单于", "startYear": -220, "endYear": -209,
        "eraNames": [], "tags": ["匈奴"], "shortDesc": "前215年蒙恬北击时的匈奴单于。", "achievements": ["统领前冒顿时期匈奴联盟"], "note": "",
    })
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

    def person(figure_id: str, role: str, polity_id: str | None = None) -> dict[str, str]:
        item = {"figureId": figure_id, "role": role}
        if polity_id:
            item["polityId"] = polity_id
        return item

    specs: dict[str, dict[str, Any]] = {
        "event_qin_001": dict(year=-246, end=None, seq=0, primary="qin", relations=[rel("qin", "primary", "嬴政即位后的秦国")], people=people(["ruler_qin_yingzheng_king"], ["即位为秦王的嬴政"]) + [person("qin_lvbuwei", "辅政的相国吕不韦", "qin")], basis="前246年嬴政即秦王位，仍处战国秦国阶段；即位并未造成可独立表示的疆域变动。", default=("嬴政即位为秦王（前246）", -246, 0, "researched-001--246", ["qin"])),
        "event_qin_002": dict(year=-230, end=-221, seq=0, primary="qin", relations=[rel("qin", "primary", "发动统一战争的秦国")], people=people(["ruler_qin_yingzheng_king"], ["统一六国战争的秦王"]), basis="前230至前221年的秦统一战争由六个具体灭国事件分别呈现前后地图；本条仅保留总体战争纲要，不重复宣称单一时点的疆域交接。", default=("秦统一六国战争开始（前230）", -230, 0, "researched-002--230", ["qin"])),
        "event_qin_003": dict(year=-221, end=None, seq=20, primary="qin", relations=[rel("qin", "primary", "统一后建立皇帝制度的秦帝国")], people=people(["emperor_qin_001"], ["称始皇帝的嬴政"]), basis="前221年灭齐后嬴政称始皇帝，国号与统治称谓变化不等同于新的疆域交接；统一疆域由同年秦灭齐事件的前后图呈现。", default=("始皇称皇帝（前221）", -221, 20, "researched-003--221", ["qin"])),
        "event_qin_004": dict(year=-221, end=None, seq=30, primary="qin", relations=[rel("qin", "primary", "推行郡县制的秦帝国")], people=people(["emperor_qin_001"], ["推行郡县制的秦始皇"]) + [person("qin_lisi", "参与制度制定的丞相李斯", "qin")], basis="郡县制为统一后行政制度安排，不在前221年单独改变已由灭齐完成的政权疆域。", default=("全面推行郡县制（前221）", -221, 30, "researched-003--221", ["qin"])),
        "event_qin_005": dict(year=-221, end=-219, seq=40, primary="qin", relations=[rel("qin", "primary", "推行书同文与度量衡标准的秦帝国")], people=people(["emperor_qin_001"], ["主持标准化的秦始皇"]) + [person("qin_lisi", "主持小篆规范化的李斯", "qin")], basis="文字、度量衡与车轨标准化属于统一后制度整合，未在起始年形成新的稳定疆域变化。", default=("统一文字度量衡与车轨（前221）", -221, 40, "researched-003--221", ["qin"])),
        "event_qin_010": dict(year=-221, end=-214, seq=50, primary="qin", relations=[rel("qin", "primary", "向岭南推进的秦帝国")], people=people(["emperor_qin_001"], ["发动岭南经营的秦始皇"]) + [person("qin_renxiao", "参与岭南经营的秦将任嚣", "qin"), person("qin_zhaotuo", "岭南军政人员赵佗", "qin")], basis="秦军自前221年起长期南进；其稳定行政建置与地图前后状态由前214年“平岭南、置三郡”事件单独呈现，避免把战争发动日当作完成日。", default=("秦南征百越（前221）", -221, 50, "researched-003--221", ["qin"])),
        "event_qin_006": dict(year=-220, end=-214, seq=0, primary="qin", relations=[rel("qin", "primary", "修筑全国交通网络的秦帝国")], people=people(["emperor_qin_001"], ["主持驰道建设的秦始皇"]) + [person("qin_lisi", "参与中央制度与交通整合的李斯", "qin")], basis="驰道建设为长期交通工程，不把前220年工程开端误写为疆域变化。", default=("修筑驰道网络（前220）", -220, 0, "researched-004--220", ["qin"])),
        "event_qin_007": dict(year=-219, end=-210, seq=0, primary="qin", relations=[rel("qin", "primary", "巡游与祭祀活动中的秦帝国")], people=people(["emperor_qin_001"], ["巡游与封禅的秦始皇"]), basis="始皇巡游、封禅与刻石是统治象征活动，未在前219年形成可单独确认的疆域转移。", default=("始皇巡游与泰山封禅（前219）", -219, 0, "researched-005--219", ["qin"])),
        "event_qin_008": dict(year=-215, end=-214, seq=0, primary="qin", relations=[rel("qin", "primary", "北击匈奴并修筑北方防线的秦帝国"), rel("touman_xiongnu_confederation", "opponent", "蒙恬北击时北徙的头曼时期匈奴联盟")], people=people(["emperor_qin_001", "ruler_touman_xiongnu"], ["命蒙恬北伐的秦始皇", "北徙的匈奴单于头曼"]) + [person("qin_mengtian", "北击匈奴并修筑长城的主将", "qin")], basis="《史记·匈奴列传》记蒙恬北击，头曼不胜北徙；战役与长城工程改变北方军事态势，但没有可可靠量化为当年固定国界的单次转移。匈奴范围以相邻来源资料明确披露呈现。", default=("北击匈奴并修筑长城（前215）", -215, 0, "researched-438--215-qin-xiongnu", ["qin", "touman_xiongnu_confederation"])),
        "event_qin_009": dict(year=-214, end=None, seq=10, primary="qin", relations=[rel("qin", "primary", "开凿灵渠以保障岭南军运的秦帝国")], people=people(["emperor_qin_001"], ["命令开凿灵渠的秦始皇"]) + [person("qin_shilu", "灵渠工程主持者之一", "qin")], basis="灵渠沟通湘江、漓江，服务岭南交通与军运；工程本身不另作前214年的政权疆域变更。", default=("开凿灵渠（前214）", -214, 10, "researched-007--214", ["qin"])),
        "event_qin_011": dict(year=-213, end=None, seq=0, primary="qin", relations=[rel("qin", "primary", "颁布焚书令的秦帝国")], people=people(["emperor_qin_001"], ["下令焚书的秦始皇"]) + [person("qin_lisi", "提出焚书建议的李斯", "qin")], basis="前213年焚书为思想与学术政策事件，不构成疆域变更。", default=("焚书（前213）", -213, 0, "researched-008--213", ["qin"])),
        "event_qin_012": dict(year=-212, end=None, seq=0, primary="qin", relations=[rel("qin", "primary", "发生坑儒事件的秦帝国")], people=people(["emperor_qin_001"], ["坑儒事件时期的秦始皇"]) + [person("qin_lisi", "秦廷重臣李斯", "qin")], basis="前212年的坑儒记述属于政治文化冲突事件，不产生可单独确认的政权疆域转移。", default=("坑儒（前212）", -212, 0, "researched-009--212", ["qin"])),
        "event_qin_013": dict(year=-210, end=None, seq=0, primary="qin", relations=[rel("qin", "primary", "沙丘政变中的秦帝国")], people=people(["emperor_qin_001", "emperor_qin_002"], ["途中去世的秦始皇", "被拥立为秦二世的胡亥"]) + [person("qin_zhaogao", "策动政变的赵高", "qin")], basis="前210年始皇帝死于沙丘，赵高、李斯拥立胡亥；皇位继承危机没有当年可单列的疆域转移。", default=("沙丘之变（前210）", -210, 0, "researched-010--210", ["qin"])),
    }

    documents: dict[str, dict[str, Any]] = {}
    aliases = {
        "qin": {"秦", "秦朝", "Qin", "Qin Dynasty"},
        "touman_xiongnu_confederation": {"头曼时期匈奴联盟", "Xiongnu under Touman"},
    }
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bindings if isinstance(row, dict)}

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
            if names & (aliases[polity_id] | {by_polity[polity_id]["nameZh"]}):
                candidates.append(props)
        if len(candidates) != 1:
            raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[row.get('id') for row in candidates]}")
        props = candidates[0]
        props["polityDisplayNameZh"] = by_polity[polity_id]["nameZh"]
        bindings.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    figure_ids = {row["id"] for row in figures}
    for event_id, spec in specs.items():
        event = by_event[event_id]
        event.update({
            "year": spec["year"], "endYear": spec["end"], "sequenceInYear": spec["seq"], "timelinePeriodId": "qin",
            "primaryPolityId": spec["primary"], "polityRelations": spec["relations"],
            "involvedPolityIds": [row["polityId"] for row in spec["relations"]], "participants": spec["people"],
            "territoryChange": {"mode": spec.get("change", "no-territorial-change"), "basisZh": spec["basis"]},
        })
        event["relatedFigureIds"] = unique(
            [figure_id for figure_id in event.get("relatedFigureIds", []) if figure_id in figure_ids]
            + [person["figureId"] for person in spec["people"] if person.get("figureId")]
        )
        def view(view_id: str, payload: tuple[Any, ...]) -> dict[str, Any]:
            label, year, sequence, frame_id, focus = payload
            for polity_id in focus:
                bind(frame_id, polity_id)
            return {"id": view_id, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": sequence, "frameId": frame_id, "focusPolityIds": focus, "representedPolityIds": focus}
        if spec.get("change") == "requires-before-after":
            before = view(f"{event_id}-before", spec["before"])
            after = view(f"{event_id}-after", spec["after"])
            event["mapViews"] = {"default": after, "before": before, "after": after}
        else:
            event["mapViews"] = {"default": view(f"{event_id}-map", spec["default"])}

    new_event = {
        "id": "event_qin_lingnan_commanderies", "nameZh": "秦平岭南、置南海桂林象郡", "dynastyId": "qin",
        "year": -214, "endYear": None, "sequenceInYear": 0, "type": "military", "importance": 5,
        "location": "岭南（南海、桂林、象郡）", "locationCoords": [110.30, 23.10],
        "shortDesc": "秦在岭南设置南海、桂林、象郡，岭南经营进入郡县建置阶段。",
        "detail": "秦军长期南进后，于前214年前后在岭南设置南海、桂林、象郡。百越地区并非由一个统一国家统治，不能以单一“百越政权”边界替代多元部族与地方社会；地图仅展示秦朝在前后时点的整体疆域变化。",
        "relatedEventIds": ["event_qin_010", "event_qin_009"], "relatedFigureIds": [], "tags": ["岭南", "南海郡", "桂林郡", "象郡"],
    }
    new_event.update({
        "timelinePeriodId": "qin", "primaryPolityId": "qin", "polityRelations": [rel("qin", "primary", "在岭南置郡的秦帝国")],
        "involvedPolityIds": ["qin"],
        "participants": people(["emperor_qin_001"], ["完成岭南郡县建置的秦始皇"]) + [person("qin_renxiao", "南海尉任嚣", "qin"), person("qin_zhaotuo", "南海郡官吏赵佗", "qin")],
        "territoryChange": {"mode": "requires-before-after", "basisZh": "前214年岭南设置南海、桂林、象郡，形成稳定郡县建置；百越非单一国家，地图只显示秦的可证实整体变化。"},
    })
    new_event["relatedFigureIds"] = [item["figureId"] for item in new_event["participants"] if item.get("figureId")]
    def added_view(view_id: str, label: str, year: int, frame_id: str) -> dict[str, Any]:
        bind(frame_id, "qin")
        return {"id": view_id, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": 0, "frameId": frame_id, "focusPolityIds": ["qin"], "representedPolityIds": ["qin"]}
    before = added_view("event_qin_lingnan_commanderies-before", "岭南郡县建置之前", -220, "researched-004--220")
    after = added_view("event_qin_lingnan_commanderies-after", "岭南置三郡之后", -214, "researched-007--214")
    new_event["mapViews"] = {"default": after, "before": before, "after": after}
    upsert(events, new_event)

    backlinks: dict[str, list[str]] = {}
    for event_id in list(specs) + ["event_qin_lingnan_commanderies"]:
        for person_item in {**by_event, "event_qin_lingnan_commanderies": new_event}[event_id]["participants"]:
            if person_item.get("figureId"):
                backlinks.setdefault(person_item["figureId"], []).append(event_id)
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
            catalogue_id = feature["properties"]["catalogId"]
            catalogue[catalogue_id] = feature
            catalog_ids.append(catalogue_id)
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
    (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps({"completed": sorted(specs), "added": "event_qin_lingnan_commanderies", "bindings": len(bindings)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
