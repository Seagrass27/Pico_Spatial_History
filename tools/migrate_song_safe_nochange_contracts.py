#!/usr/bin/env python3
"""Declare the non-territorial Song events without changing their maps.

Wars whose outcome is a later, separately mapped conquest are deliberately
kept as stable snapshots here.  Founding, annexation, rebel-control, Jingkang
and the Song end-state remain for the dedicated whole-map migration.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"

SAFE = {
    "event_beisong_002", "event_beisong_005", "event_beisong_006", "event_beisong_007",
    "event_beisong_015", "event_beisong_008", "event_beisong_009", "event_beisong_010",
    "event_beisong_011", "event_beisong_016", "event_beisong_012", "event_beisong_017",
    "event_beisong_013", "event_beisong_018", "event_beisong_014",
    "event_nansong_003", "event_nansong_004", "event_nansong_005", "event_nansong_006",
    "event_nansong_007", "event_nansong_008", "event_nansong_009", "event_nansong_010",
    "event_nansong_011", "event_nansong_012", "event_nansong_013", "event_nansong_014",
    "event_nansong_015",
}


def main() -> int:
    events = json.loads((ASSETS / "events_full.json").read_text(encoding="utf-8"))
    frames = {row["id"]: row for row in json.loads((ASSETS / "historical_territories_researched_index.json").read_text(encoding="utf-8"))["frames"]}
    done: list[str] = []
    for event in events:
        if event.get("id") not in SAFE:
            continue
        default = event.get("mapViews", {}).get("default")
        if not isinstance(default, dict) or default.get("frameId") not in frames:
            raise ValueError(f"{event['id']}: existing default map is required")
        snapshot_year = frames[default["frameId"]]["snapshotYear"]
        default["snapshotYear"] = snapshot_year
        default["snapshotSequenceInYear"] = int(event.get("sequenceInYear", 0) or 0)
        default["year"] = snapshot_year
        event["territoryChange"] = {
            "mode": "no-territorial-change",
            "basisZh": "该节点属于内政、文化、制度、外交，或是未形成稳定主权边界交接的战役阶段；相关政权均保留在事件年完整地图中。其后的明确政权建立、灭亡或领土交接由独立事件以前后地图呈现。",
        }
        event["mapViews"] = {"default": default}
        done.append(event["id"])
    if set(done) != SAFE:
        raise ValueError(f"missing Song events: {sorted(SAFE - set(done))}")
    (ASSETS / "events_full.json").write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"events": len(done)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
