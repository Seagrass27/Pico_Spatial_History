#!/usr/bin/env python3
"""Conservative no-change contract migration for Northern/Southern Dynasties."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "app" / "src" / "main" / "assets" / "events_full.json"

# Excludes every foundation, dynastic division, conquest, recovery, or revolt
# whose territorial outcome needs a reviewed before/after whole-map state.
IDS = {
    "event_liusong_002", "event_liusong_003", "event_liusong_008", "event_beiwei_004",
    "event_liusong_004", "event_liusong_005", "event_beiwei_005", "event_liusong_006",
    "event_nanliang_004", "event_liusong_007", "event_nanqi_002", "event_beiwei_006",
    "event_beiwei_007", "event_beiwei_008", "event_beiwei_009", "event_nanqi_003",
    "event_beiwei_010", "event_nanliang_002", "event_beiwei_011", "event_nanliang_003",
    "event_beiwei_012", "event_beiwei_013", "event_beiwei_014", "event_xiwei_002",
    "event_dongwei_002", "event_beiqi_002", "event_nanliang_006", "event_xiwei_003",
    "event_nanliang_008", "event_beiqi_003", "event_beiqi_004", "event_nanchen_003",
    "event_beizhou_002", "event_beizhou_004", "event_beizhou_005",
}

def main() -> int:
    events = json.loads(PATH.read_text(encoding="utf-8"))
    by_id = {event.get("id"): event for event in events}
    missing = sorted(IDS - set(by_id))
    if missing:
        raise ValueError(missing)
    for event_id in IDS:
        event = by_id[event_id]
        event["territoryChange"] = {
            "mode": "no-territorial-change",
            "basisZh": "该事件属于制度、文化、宫廷政变、迁都、宗教政策、外交或未形成可在单一时点稳定定界的军事行动；不将短期军政变化虚构为政权疆域转移，地图定位到事件自身时间点。",
        }
        view = event["mapViews"]["default"]
        view.update({"year": event["year"], "snapshotYear": event["year"], "snapshotSequenceInYear": event.get("sequenceInYear", 0)})
    PATH.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"safeNoChangeContracts": len(IDS)}, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
