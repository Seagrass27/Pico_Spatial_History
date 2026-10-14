#!/usr/bin/env python3
"""Add reviewed no-territory-change contracts to safe legacy event cards.

This migration is deliberately conservative.  It covers only events whose
historical consequence is institutional, cultural, personal, diplomatic, or
an indecisive/short-lived military encounter.  Conquests, partition treaties,
dynastic transfers, and campaigns known to have changed durable control are
*not* included: they remain for the separate before/after whole-map review.

For same-year events with unchanged territory, the event still gets its own
ordered snapshot sequence.  The map geometry is shared, but the event is not
silently displayed at an earlier point in the timeline.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVENTS_PATH = ROOT / "app" / "src" / "main" / "assets" / "events_full.json"


def load() -> list[dict]:
    return json.loads(EVENTS_PATH.read_text(encoding="utf-8"))


def save(events: list[dict]) -> None:
    EVENTS_PATH.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# Every entry was classified individually from the reviewed event description.
# The common wording is intentionally limited to the semantic assertion shared
# by these cards: none is a dependable single-date, stable transfer of a
# polity's cartographic control.  It must not be reused for conquest/partition
# events merely to satisfy the validator.
GROUPS: dict[str, tuple[str, set[str]]] = {
    "楚汉战场相持": (
        "该战役或相持改变了军事态势，但在本事件时点未形成可独立、稳定确认的政权疆域转移；地图保留同年完整政局快照。",
        {"event_chuhan_001", "event_chuhan_005"},
    ),
    "西汉制度与非定界事件": (
        "该事件属于即位、政治整合、制度、文化、外交或远征节点；并非可在该单一时点确认的稳定政权疆域转移，故使用事件时点的完整政局快照。",
        {
            "event_xihan_002", "event_xihan_003", "event_xihan_004", "event_xihan_005",
            "event_xihan_006", "event_xihan_007", "event_xihan_008", "event_xihan_009",
            "event_xihan_010", "event_xihan_013", "event_xihan_014", "event_xihan_015",
            "event_xihan_016", "event_xihan_017", "event_xihan_018", "event_xihan_019",
            "event_xihan_021", "event_xihan_023",
        },
    ),
    "新莽反抗与内战节点": (
        "该起事或战役虽显著影响政局与军事力量，但在此固定时点不把临时战场态势虚构为稳定政权疆域转移；地图使用同年完整政局快照。",
        {"event_xin_002", "event_xin_003", "event_xin_004", "event_xin_006"},
    ),
    "东汉制度文化与未定界冲突": (
        "该事件属于文化、制度、宫廷政治、局部起事或未形成单日稳定疆域转移的军事冲突；地图使用事件时点的完整政局快照。",
        {
            "event_donghan_003", "event_donghan_004", "event_donghan_005", "event_donghan_006",
            "event_donghan_007", "event_donghan_008", "event_donghan_009", "event_donghan_010",
            "event_donghan_011", "event_donghan_012", "event_donghan_013", "event_donghan_014",
            "event_donghan_015", "event_donghan_016", "event_donghan_017", "event_donghan_018",
            "event_donghan_022", "event_donghan_023", "event_donghan_028",
        },
    ),
    "三国制度文化与未定界冲突": (
        "该事件属于继承、制度、文化、政变、联盟或未形成可单独定界的战役节点；不将其误画成稳定疆域转移，地图定位到事件自身的时间序列。",
        {
            "event_caowei_001", "event_caowei_002", "event_caowei_003", "event_caowei_004",
            "event_caowei_005", "event_caowei_006", "event_caowei_007", "event_caowei_008",
            "event_caowei_009", "event_caowei_010", "event_caowei_011", "event_caowei_013",
            "event_caowei_014", "event_sunwu_002", "event_dongwu_001", "event_dongwu_002",
            "event_dongwu_003", "event_shuhan_001", "event_shuhan_002", "event_shuhan_003",
            "event_shuhan_004", "event_shuhan_005", "event_shuhan_006", "event_shuhan_007",
        },
    ),
}


def main() -> int:
    events = load()
    by_id = {event.get("id"): event for event in events}
    managed: dict[str, str] = {}
    for _group, (basis, ids) in GROUPS.items():
        for event_id in ids:
            if event_id in managed:
                raise ValueError(f"duplicate classification: {event_id}")
            managed[event_id] = basis
    missing = sorted(event_id for event_id in managed if event_id not in by_id)
    if missing:
        raise ValueError(f"unknown event ids: {missing}")

    for event_id, basis in managed.items():
        event = by_id[event_id]
        event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": basis}
        default = event.get("mapViews", {}).get("default")
        if not isinstance(default, dict):
            raise ValueError(f"{event_id}: no default map")
        default["year"] = event["year"]
        default["snapshotYear"] = event["year"]
        default["snapshotSequenceInYear"] = event.get("sequenceInYear", 0)

    save(events)
    print(json.dumps({"safeNoChangeContracts": len(managed)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
