#!/usr/bin/env python3
"""Complete the three Wuzhou event contracts with source-derived maps."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"

def load(name): return json.loads((ASSETS / name).read_text(encoding="utf-8"))
def save(name, value): (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
def view(id_, label, year, frame, focus, represented, seq=0):
    return {"id": id_, "label": label, "year": year, "snapshotYear": year, "snapshotSequenceInYear": seq, "frameId": frame, "focusPolityIds": focus, "representedPolityIds": represented}

def main():
    events, figures, rulers, bindings = (load("events_full.json"), load("figures_full.json"), load("rulerships_full.json"), load("territory_polity_bindings.json"))
    by_id = {e["id"]: e for e in events}
    ruler_by_id = {r["id"]: r for r in rulers}
    additions = [
        {"id":"figure_emperor_wuzhou_001","dynastyId":"wuzhou","nameZh":"武曌","nameEn":"Wu Zhao","birthYear":624,"deathYear":705,"domain":"ruler","tags":["武则天","武周"],"shortBio":"690年改唐为周称帝，705年神龙政变后退位。","achievements":["建立武周","发展科举"],"relatedEventIds":["event_wuzhou_001","event_wuzhou_002","event_wuzhou_003"]},
        {"id":"figure_emperor_tang_005","dynastyId":"tang","nameZh":"李旦","nameEn":"Li Dan","birthYear":662,"deathYear":716,"domain":"ruler","tags":["唐睿宗"],"shortBio":"武周建立前的唐睿宗，实权由武后掌握。","achievements":["维系唐室过渡法统"],"relatedEventIds":["event_wuzhou_001"]},
        {"id":"figure_emperor_tang_006","dynastyId":"tang","nameZh":"李显","nameEn":"Li Xian","birthYear":656,"deathYear":710,"domain":"ruler","tags":["唐中宗","神龙政变"],"shortBio":"705年神龙政变后复位，恢复唐朝国号。","achievements":["恢复唐朝"],"relatedEventIds":["event_wuzhou_003"]},
    ]
    positions={f["id"]:i for i,f in enumerate(figures)}
    for f in additions:
        if f["id"] in positions: figures[positions[f["id"]]]=f
        else: figures.append(f)
    for r, f in {"emperor_wuzhou_001":"figure_emperor_wuzhou_001","emperor_tang_005":"figure_emperor_tang_005","emperor_tang_006":"figure_emperor_tang_006"}.items(): ruler_by_id[r]["figureId"]=f
    data = {
      "event_wuzhou_001": (690,0,"researched-157-690"), "event_wuzhou_002": (690,10,"researched-157-690"), "event_wuzhou_003": (705,0,"researched-158-705")
    }
    for event_id,(year,seq,frame) in data.items():
        e=by_id[event_id]; e["timelinePeriodId"]="tang"; e["sequenceInYear"]=seq; e["primaryPolityId"]="wuzhou"; e["involvedPolityIds"]=["wuzhou"]; e["polityRelations"]=[{"polityId":"wuzhou","relationType":"primary","role":"武周"}]; e["territoryChange"]={"mode":"no-territorial-change","basisZh":"事件未形成可独立表示的稳定疆域变动，使用同年完整政权图。"}; e["mapViews"]={"default":view(f"{event_id}-map",f"{e['nameZh']}（{year}）",year,frame,["wuzhou" if year==690 else "tang"],["wuzhou" if year==690 else "tang"],seq)}
        for p in e["participants"]:
            term=ruler_by_id.get(p.get("rulerTermId"));
            if term and term.get("figureId"): p["figureId"]=term["figureId"]
    # 705 replaces the sovereign title; show the Wuzhou state immediately
    # before and restored Tang immediately after rather than coexisting them.
    e=by_id["event_wuzhou_003"]; before=view("event_wuzhou_003-before","神龙政变之前",704,"researched-415-704-wuzhou-before-restoration",["wuzhou"],["wuzhou"]); after=view("event_wuzhou_003-after","神龙政变之后",705,"researched-158-705",["tang"],["tang"]); e["primaryPolityId"]="tang"; e["involvedPolityIds"]=["wuzhou","tang"]; e["polityRelations"]=[{"polityId":"tang","relationType":"primary","role":"唐朝复辟"},{"polityId":"wuzhou","relationType":"target","role":"结束的武周"}]; e["territoryChange"]={"mode":"requires-before-after","basisZh":"705年神龙政变结束武周、恢复唐朝国号；前后图分别表达两个主权状态。"}; e["mapViews"]={"default":after,"before":before,"after":after}
    rows=[("researched-157-690","cliopatria-2947","wuzhou"),("researched-415-704-wuzhou-before-restoration","cliopatria-2978","wuzhou"),("researched-158-705","cliopatria-2995","tang")]
    bindings.setdefault("bindings",[]); known={(x.get("frameId"),x.get("featureId"),x.get("polityId")) for x in bindings["bindings"]}
    for a,b,c in rows:
        if (a,b,c) not in known: bindings["bindings"].append({"frameId":a,"featureId":b,"polityId":c})
    save("events_full.json",events);save("figures_full.json",figures);save("rulerships_full.json",rulers);save("territory_polity_bindings.json",bindings)
    print(json.dumps({"events":list(data),"bindingCount":len(rows)},ensure_ascii=False))
if __name__=="__main__": main()
