#!/usr/bin/env python3
"""Attach rebuilt whole-map states for the first Northern Wei conquests."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"

SPECS = {
    "event_beiwei_002": ("researched-481-430-huxia-before", "researched-482-431-huxia-after", ["beiwei", "huxia", "liusong"], ["beiwei", "liusong"], "431年北魏攻破统万城、胡夏覆亡；前图保留胡夏与北魏并立，后图为完整431年政局且不保留胡夏都城小块。"),
    "event_beiwei_003": ("researched-483-438-beiliang-before", "researched-484-439-beiliang-after", ["beiwei", "beiliang", "liusong"], ["beiwei", "liusong"], "439年北魏攻取姑臧、北凉覆亡；前图保留北凉，后图将同年北魏与北凉来源多边形合并为北魏。"),
}
ALIASES = {
    "beiwei": {"Northern Wei", "北魏"}, "liusong": {"Liu Song Dynasty", "刘宋"},
    "huxia": {"Xia", "胡夏"}, "beiliang": {"Northern Liang", "北凉"},
}

def main() -> int:
    def read(name): return json.loads((ASSETS / name).read_text(encoding="utf-8"))
    def write(name, value): (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    events = read("events_full.json"); polities = {x["id"]: x for x in read("polities_full.json")}
    index = read("historical_territories_researched_index.json"); frames = {x["id"]: x for x in index["frames"]}
    doc = read("territory_polity_bindings.json"); rows = doc.setdefault("bindings", []); bound = {(x.get("frameId"), x.get("polityId")) for x in rows}
    cache = {}
    def geo(frame):
        if frame not in cache: cache[frame] = json.loads((FRAME_DIR / Path(frames[frame]["path"]).name).read_text(encoding="utf-8"))
        return cache[frame]
    def bind(frame, polity):
        if (frame, polity) in bound: return
        matches = [f for f in geo(frame)["features"] if {str(f["properties"].get(k) or "") for k in ("id","nameZh","nameEn","sourceName","polityDisplayNameZh")} & ALIASES[polity]]
        if len(matches) != 1: raise ValueError(f"{frame}/{polity}: {[x['properties'].get('id') for x in matches]}")
        props = matches[0]["properties"]; props["polityDisplayNameZh"] = polities[polity]["nameZh"]
        rows.append({"frameId": frame, "featureId": props["id"], "polityId": polity}); bound.add((frame, polity))
    by_id = {x["id"]: x for x in events}
    for event_id, (before_frame, after_frame, before_ids, after_ids, basis) in SPECS.items():
        event = by_id[event_id]
        def view(kind, frame, ids):
            for polity in ids: bind(frame, polity)
            return {"id": f"{event_id}-{kind}", "label": f"{event['nameZh']}{'之前' if kind == 'before' else '之后'}", "year": frames[frame]["snapshotYear"], "snapshotYear": frames[frame]["snapshotYear"], "snapshotSequenceInYear": 0, "frameId": frame, "focusPolityIds": ids, "representedPolityIds": ids}
        before, after = view("before", before_frame, before_ids), view("after", after_frame, after_ids)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}; event["mapViews"] = {"default": after, "before": before, "after": after}
    compact = read("territories_gpt_compact.json"); catalogue = compact.setdefault("featureCatalog", {}); compact_frames = {x.get("id"): x for x in compact.get("frames", [])}
    import map_fact_builder
    for frame, collection in cache.items():
        ids=[]
        for feature in collection["features"]:
            feature["properties"]["catalogId"] = map_fact_builder.canonical_key(feature); catalogue[feature["properties"]["catalogId"]]=feature; ids.append(feature["properties"]["catalogId"])
        compact_frames[frame]["catalogIds"] = ids
        (FRAME_DIR / Path(frames[frame]["path"]).name).write_text(json.dumps(collection, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    write("events_full.json",events); write("territory_polity_bindings.json",doc); (ASSETS / "territories_gpt_compact.json").write_text(json.dumps(compact,ensure_ascii=False,separators=(",",":"))+"\n",encoding="utf-8")
    print(json.dumps({"events":len(SPECS),"bindings":len(rows)},ensure_ascii=False))
if __name__ == "__main__": main()
