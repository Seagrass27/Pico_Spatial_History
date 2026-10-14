#!/usr/bin/env python3
"""Complete Jin event relationships and map contracts after whole-map rebuilds."""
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


def unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in items if isinstance(value, str) and value))


def rel(polity: str, kind: str, role: str) -> dict[str, str]:
    return {"polityId": polity, "relationType": kind, "role": role}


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

    def terms(ids: list[str], roles: list[str]) -> list[dict[str, str]]:
        result = []
        for term_id, role in zip(ids, roles):
            term = by_ruler[term_id]
            item = {"polityId": term["polityId"], "role": role, "rulerTermId": term_id}
            if term.get("figureId"):
                item["figureId"] = term["figureId"]
            result.append(item)
        return result

    # These are spatial-continuity declarations, not a replacement for event
    # relations.  Every new default map repeats the applicable companions.
    def active(event: dict[str, Any], year: int, sequence: int) -> list[str]:
        point = (year, sequence)
        result = []
        for period in presence_doc.get("periods", []):
            if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
                continue
            start = (period.get("startYear"), period.get("startSequenceInYear", 0))
            end = (period.get("endYear"), period.get("endSequenceInYear", 0))
            if not all(isinstance(value, int) for value in (*start, *end)):
                continue
            if start <= point and (point <= end if period.get("endInclusive") else point < end):
                result.append(period["polityId"])
        return unique(result)

    specs: dict[str, dict[str, Any]] = {
        "event_jindyn_001": dict(year=1115,end=None,seq=10,primary="jindyn",relations=[rel("jindyn","primary","1115年称帝建国的金"),rel("wanyan_jurchen_regime","target","被金朝国号取代的完颜部女真政权阶段")],people=terms(["emperor_jindyn_001"],["称帝建金的金太祖"]),mode="requires-before-after",basis="1115年完颜阿骨打称帝建金，完颜部女真政权转入金朝国号阶段。",before=("建金之前",1114,0,"researched-428-1114-wanyan-jurchen-after",["wanyan_jurchen_regime"]),after=("建金之后",1115,10,"researched-217-1115",["jindyn"])),
        "event_jindyn_003": dict(year=1119,end=1120,seq=0,primary="jindyn",relations=[rel("jindyn","primary","海上之盟中的金"),rel("beisong","ally","与金缔结海上之盟的北宋"),rel("liao","target","宋金联盟共同进攻的辽")],people=terms(["emperor_jindyn_001","emperor_beisong_008","emperor_liao_009"],["金太祖","宋徽宗","被宋金联盟针对的辽天祚帝"]),mode="no-territorial-change",basis="1119—1120年的联盟缔结改变外交格局，但当时尚未形成可独立标示的稳定疆域转移。",default=("海上之盟（1119）",1119,0,"researched-218-1119",["jindyn","beisong","liao"])),
        "event_jindyn_002": dict(year=1125,end=None,seq=20,primary="jindyn",relations=[rel("jindyn","primary","1125年灭辽的金"),rel("liao","target","1125年覆亡的辽")],people=terms(["emperor_jindyn_002","emperor_liao_009"],["灭辽时期的金太宗","被俘覆亡的辽天祚帝"]),mode="requires-before-after",basis="1125年天祚帝被俘，辽朝覆亡，辽地由金继承。",before=("金灭辽之前",1124,0,"researched-409-1124-jin-liao-before",["jindyn","liao"]),after=("金灭辽之后",1125,20,"researched-413-1125-jin-liao-after",["jindyn"])),
        "event_jindyn_004": dict(year=1127,end=None,seq=10,primary="jindyn",relations=[rel("jindyn","primary","攻陷开封的金"),rel("beisong","target","1127年覆亡的北宋")],people=terms(["emperor_jindyn_002","emperor_beisong_009"],["靖康之变时的金太宗","被俘的宋钦宗"]),mode="requires-before-after",basis="1127年金军俘宋徽、钦二帝，北宋覆亡；南宋在南方接续。",before=("靖康之前",1126,0,"researched-221-1126",["jindyn","beisong"]),after=("靖康之后",1127,10,"researched-432-1127-jingkang-after",["jindyn","nansong"])),
        "event_jindyn_005": dict(year=1141,end=1142,seq=0,primary="jindyn",relations=[rel("jindyn","primary","绍兴和议中的金"),rel("nansong","context","绍兴和议的缔约方南宋")],people=terms(["emperor_jindyn_003","emperor_nansong_001"],["金熙宗","宋高宗"]),mode="no-territorial-change",basis="绍兴和议确认双方既有对峙与边界安排；本事件时点未单独确认新的稳定疆域转移。",default=("绍兴和议（1141）",1141,0,"researched-226-1141",["jindyn","nansong"])),
        "event_jindyn_006": dict(year=1161,end=None,seq=0,primary="jindyn",relations=[rel("jindyn","primary","发动南征的金"),rel("nansong","opponent","抵抗金军南征的南宋")],people=terms(["emperor_jindyn_004","emperor_nansong_001"],["发动南征的金海陵王","抗金的宋高宗"]),mode="no-territorial-change",basis="1161年南征未形成稳定的金宋疆域转移。",default=("海陵南征（1161）",1161,0,"researched-229-1161",["jindyn","nansong"])),
        "event_jindyn_007": dict(year=1161,end=None,seq=10,primary="nansong",relations=[rel("nansong","primary","采石之战取胜的南宋"),rel("jindyn","opponent","采石之战中的金军")],people=terms(["emperor_nansong_001","emperor_jindyn_004"],["采石之战时的宋高宗","战败后统治危机加剧的金海陵王"]),mode="no-territorial-change",basis="采石之战击退金军，未立即形成可独立标示的稳定边界改划。",default=("采石之战（1161）",1161,10,"researched-229-1161",["nansong","jindyn"])),
        "event_jindyn_008": dict(year=1161,end=1189,seq=20,primary="jindyn",relations=[rel("jindyn","primary","大定之治时期的金")],people=terms(["emperor_jindyn_005"],["大定之治的金世宗"]),mode="no-territorial-change",basis="大定之治是长期内政恢复时期，1161年无独立疆域转移。",default=("大定之治（1161）",1161,20,"researched-229-1161",["jindyn"])),
        "event_jindyn_009": dict(year=1190,end=1196,seq=0,primary="jindyn",relations=[rel("jindyn","primary","明昌之治时期的金")],people=terms(["emperor_jindyn_006"],["明昌之治的金章宗"]),mode="no-territorial-change",basis="明昌之治为内政文化阶段，未造成1190年稳定疆域变化。",default=("明昌之治（1190）",1190,0,"researched-232-1190",["jindyn"])),
        "event_jindyn_010": dict(year=1191,end=1208,seq=0,primary="jindyn",relations=[rel("jindyn","primary","章宗改制与女真文化的金")],people=terms(["emperor_jindyn_006"],["改制时期的金章宗"]),mode="no-territorial-change",basis="制度与文字文化建设未在1191年造成稳定疆域变化。",default=("章宗改制与女真文字文化（1191）",1191,0,"researched-233-1191",["jindyn"])),
        "event_jindyn_011": dict(year=1211,end=None,seq=0,primary="mongol_empire",relations=[rel("mongol_empire","primary","野狐岭取胜的蒙古帝国"),rel("jindyn","opponent","野狐岭战败的金")],people=terms(["emperor_yuan_001","emperor_jindyn_007"],["统率蒙古军的成吉思汗","野狐岭战败时的金卫绍王"]),mode="no-territorial-change",basis="野狐岭之战开启金朝北方防线崩解过程，单次战役尚未构成可独立确认的稳定疆域转移。",default=("野狐岭之战（1211）",1211,0,"researched-237-1211",["mongol_empire","jindyn"])),
        "event_jindyn_015": dict(year=1211,end=1234,seq=10,primary="mongol_empire",relations=[rel("mongol_empire","primary","1211年起持续攻金的蒙古帝国"),rel("jindyn","target","蒙金战争中逐步覆亡的金")],people=terms(["emperor_yuan_001","emperor_jindyn_007","emperor_jindyn_008","emperor_jindyn_009"],["战争前期的成吉思汗","1211—1213年金卫绍王","1213—1224年金宣宗","1224—1234年金哀宗"]),mode="no-territorial-change",basis="蒙金战争是长期过程；1227年灭西夏、1234年金亡等具体政权疆域转折分别由相应事件地图呈现。",default=("蒙金战争（1211）",1211,10,"researched-237-1211",["mongol_empire","jindyn"])),
        "event_jindyn_013": dict(year=1214,end=None,seq=10,primary="jindyn",relations=[rel("jindyn","primary","南迁开封的金"),rel("mongol_empire","context","迫使金廷南迁的蒙古帝国")],people=terms(["emperor_jindyn_008","emperor_yuan_001"],["迁都开封的金宣宗","北方军事压力来源的成吉思汗"]),mode="no-territorial-change",basis="1214年迁都开封是金廷行政中心转移；北方领土的战时收缩为持续过程，未以本单点虚构稳定边界。",default=("金宣宗南迁开封（1214）",1214,10,"researched-238-1214",["jindyn","mongol_empire"])),
        "event_jindyn_012": dict(year=1215,end=None,seq=0,primary="mongol_empire",relations=[rel("mongol_empire","primary","攻占中都的蒙古帝国"),rel("jindyn","target","1215年失去中都的金")],people=terms(["emperor_yuan_001","emperor_jindyn_008"],["攻占中都的成吉思汗","中都陷落时的金宣宗"]),mode="requires-before-after",basis="1215年蒙古攻占中都，金失去北方都城与大量河北、辽东、山东据点；前后图按独立事件年全图呈现。",before=("中都陷落之前",1214,10,"researched-238-1214",["mongol_empire","jindyn"]),after=("中都陷落之后",1215,0,"researched-239-1215",["mongol_empire","jindyn"])),
        "event_jindyn_014": dict(year=1233,end=None,seq=0,primary="jindyn",relations=[rel("jindyn","primary","迁守蔡州的金"),rel("mongol_empire","opponent","围攻金残余的蒙古帝国")],people=terms(["emperor_jindyn_009","ruler_mongol_ogedei"],["退守蔡州的金哀宗","围攻时期的蒙古大汗窝阔台"]),mode="no-territorial-change",basis="1233年迁守蔡州体现金廷最后收缩；国家覆亡的疆域继承由1234年蔡州陷落事件单独呈现。",default=("金迁蔡州（1233）",1233,0,"researched-242-1233",["jindyn","mongol_empire"])),
        "event_jindyn_016": dict(year=1233,end=1234,seq=10,primary="mongol_empire",relations=[rel("mongol_empire","primary","联合攻金的蒙古帝国"),rel("nansong","ally","参与夹攻金残余的南宋"),rel("jindyn","target","被合围的金")],people=terms(["ruler_mongol_ogedei","emperor_nansong_005","emperor_jindyn_009"],["蒙古大汗窝阔台","参与蔡州战事的宋理宗","被围的金哀宗"]),mode="no-territorial-change",basis="1233—1234年蒙宋联盟是战争合作关系；金的正式覆亡与疆域继承由1234年蔡州陷落事件单独呈现。",default=("蒙宋联合灭金（1233）",1233,10,"researched-242-1233",["mongol_empire","nansong","jindyn"])),
        "event_jindyn_017": dict(year=1234,end=None,seq=0,primary="mongol_empire",relations=[rel("mongol_empire","primary","蔡州陷落后继承金地的蒙古帝国"),rel("jindyn","target","1234年覆亡的金")],people=terms(["ruler_mongol_ogedei","emperor_jindyn_009","emperor_jindyn_010"],["金亡时的蒙古大汗窝阔台","金哀宗","即位旋即战死的金末帝"]),mode="requires-before-after",basis="1234年蔡州陷落，金朝覆亡；同年金的政治空间由蒙古帝国继承。",before=("金亡之前",1233,10,"researched-242-1233",["mongol_empire","jindyn"]),after=("金亡之后",1234,0,"researched-433-1234-mongol-after-jin",["mongol_empire"])),
    }

    docs: dict[str, dict[str, Any]] = {}
    aliases = {
        "wanyan_jurchen_regime":{"完颜部女真政权","Wanyan Jurchen regime"}, "jindyn":{"金","Great Jin"}, "liao":{"辽","Liao Dynasty"},
        "beisong":{"北宋","Northern Song","Southern Song"}, "nansong":{"南宋","Southern Song"}, "xixia":{"西夏","Western Xia"},
        "mongol_empire":{"蒙古帝国","Mongol Empire"},
    }
    bindings = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"),row.get("polityId")) for row in bindings if isinstance(row,dict)}

    def features(frame_id: str) -> list[dict[str, Any]]:
        if frame_id not in docs:
            path = FRAME_DIR / Path(frames[frame_id]["path"]).name
            docs[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return docs[frame_id]["features"]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id,polity_id) in bound: return
        choices = aliases[polity_id] | {by_polity[polity_id]["nameZh"]}
        candidates=[]
        for feature in features(frame_id):
            p=feature.get("properties",{})
            if p.get("historicalContext") != "china": continue
            names={str(p.get("id") or ""),str(p.get("nameZh") or ""),str(p.get("nameEn") or ""),str(p.get("sourceName") or "")}
            if names & choices: candidates.append(p)
        if len(candidates)!=1: raise ValueError(f"{frame_id}/{polity_id}: expected one geometry, got {[p.get('id') for p in candidates]}")
        p=candidates[0]; p["polityDisplayNameZh"]=by_polity[polity_id]["nameZh"]
        bindings.append({"frameId":frame_id,"featureId":p["id"],"polityId":polity_id}); bound.add((frame_id,polity_id))

    for event_id,spec in specs.items():
        event=by_event[event_id]
        event.update({"year":spec["year"],"endYear":spec["end"],"timelinePeriodId":"song","sequenceInYear":spec["seq"],"primaryPolityId":spec["primary"],"polityRelations":spec["relations"],"involvedPolityIds":[x["polityId"] for x in spec["relations"]],"participants":spec["people"],"territoryChange":{"mode":spec["mode"],"basisZh":spec["basis"]}})
        event["relatedFigureIds"]=unique(list(event.get("relatedFigureIds",[]))+[x["figureId"] for x in spec["people"] if x.get("figureId")])
        def view(view_id: str, payload: tuple) -> dict[str,Any]:
            label,year,seq,frame_id,focus=payload; represented=unique(active(event,year,seq)+focus)
            for polity_id in represented: bind(frame_id,polity_id)
            return {"id":view_id,"label":label,"year":year,"snapshotYear":year,"snapshotSequenceInYear":seq,"frameId":frame_id,"focusPolityIds":focus,"representedPolityIds":represented}
        if spec["mode"]=="requires-before-after":
            before=view(f"{event_id}-before",spec["before"]); after=view(f"{event_id}-after",spec["after"]); event["mapViews"]={"default":after,"before":before,"after":after}
        else: event["mapViews"]={"default":view(f"{event_id}-map",spec["default"])}

    backlinks: dict[str,list[str]]={}
    for event_id in specs:
        for p in by_event[event_id]["participants"]:
            if p.get("figureId"): backlinks.setdefault(p["figureId"],[]).append(event_id)
    for figure in figures:
        if figure.get("id") in backlinks: figure["relatedEventIds"]=unique(list(figure.get("relatedEventIds",[]))+backlinks[figure["id"]])

    compact=load("territories_gpt_compact.json"); catalogue=compact.setdefault("featureCatalog",{}); compact_frames={x.get("id"):x for x in compact.get("frames",[]) if isinstance(x,dict)}
    for frame_id,doc in docs.items():
        ids=[]
        for feature in doc["features"]:
            feature["properties"]["catalogId"]=map_builder.canonical_key(feature); cid=feature["properties"]["catalogId"]; catalogue[cid]=feature; ids.append(cid)
        if frame_id not in compact_frames:
            compact_frames[frame_id]={"id":frame_id,"eventYears":frames[frame_id].get("eventYears",[frames[frame_id].get("snapshotYear")]),"catalogIds":[]}; compact.setdefault("frames",[]).append(compact_frames[frame_id])
        compact_frames[frame_id]["catalogIds"]=ids
        (FRAME_DIR / Path(frames[frame_id]["path"]).name).write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    save("events_full.json",events); save("figures_full.json",figures); save("territory_polity_bindings.json",bindings_doc)
    (ASSETS/"territories_gpt_compact.json").write_text(json.dumps(compact,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps({"completed":sorted(specs),"count":len(specs),"bindings":len(bindings)},ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())
