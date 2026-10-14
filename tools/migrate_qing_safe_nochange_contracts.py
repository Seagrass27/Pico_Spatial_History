#!/usr/bin/env python3
"""Add exact-snapshot contracts for Qing events without a stable map transfer.

Wars at their outbreak, institutions, cultural projects, massacres, diplomacy
that did not itself settle a reviewed sovereignty transfer, and reforms use a
single full map at the event phase.  Sovereignty/control transfers are left to
the dedicated Qing transition migration rather than being silently flattened.
"""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


SAFE_EVENT_IDS = (
    "event_qing_009",   # 剃发令：政策，不另造疆域转移
    "event_qing_015", "event_qing_014", "event_qing_016", "event_qing_019",
    "event_qing_018", "event_qing_017", "event_qing_021", "event_qing_022",
    "event_qing_024", "event_qing_027", "event_qing_029", "event_qing_028",
    "event_qing_030", "event_qing_031", "event_qing_033", "event_qing_034",
    "event_qing_035", "event_qing_036", "event_qing_037", "event_qing_041",
)
REMOVED_DUPLICATES = {"event_qing_008", "event_qing_010"}


def load(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    events = [event for event in load("events_full.json") if event.get("id") not in REMOVED_DUPLICATES]
    by_id = {event["id"]: event for event in events}
    figures = load("figures_full.json")
    presence = load("territorial_presence_periods.json")
    frames = {row["id"]: row for row in load("historical_territories_researched_index.json")["frames"]}

    for figure in figures:
        figure["relatedEventIds"] = [
            event_id for event_id in figure.get("relatedEventIds", []) if event_id not in REMOVED_DUPLICATES
        ]

    for event_id in SAFE_EVENT_IDS:
        event = by_id[event_id]
        frame_id = event["mapViews"]["default"]["frameId"]
        sequence = int(event.get("sequenceInYear") or 0)
        event["sequenceInYear"] = sequence
        map_year = int(frames[frame_id].get("snapshotYear", event["year"]))
        represented = event["mapViews"]["default"].get("representedPolityIds", [])
        focus = event["mapViews"]["default"].get("focusPolityIds", [])
        event["territoryChange"] = {
            "mode": "no-territorial-change",
            "basisZh": "该事件不构成可由可靠史料在该事件阶段单独确定的稳定政权疆域交接；使用同年完整政局快照，不以战役、制度或外交过程伪造额外边界。",
        }
        event["mapViews"] = {
            "default": {
                "id": f"{event_id}-map",
                "label": f"{event['nameZh']}（{map_year}）",
                "year": map_year,
                "snapshotYear": map_year,
                "snapshotSequenceInYear": sequence,
                "frameId": frame_id,
                "focusPolityIds": focus,
                "representedPolityIds": represented,
            }
        }

    # 1644的弘光建立已有专门的前后全图；删除泛化的“南明抗清”与
    # “扬州十日与嘉定三屠”汇总条目，保留按实际顺序拆开的南明事件。
    nanming = next(row for row in presence["periods"] if row.get("id") == "nanming-1645-1662")
    nanming.update({
        "id": "nanming-1644-1662",
        "startYear": 1644,
        "startSequenceInYear": 30,
        "endYear": 1662,
        "endSequenceInYear": 10,
        "transitionEventId": "event_nanming_001",
        "historicalBasis": "1644年六月弘光朝廷建立后，南明诸政权持续抗清；1662年永历帝遇害，南明大陆皇帝政权终结。",
    })

    # “永历流亡”始于1646，但其地图所表达的主权终结发生在1662；
    # 轴上应按终结年排序，并以日期标签保留完整过程的起点。
    yongli = by_id["event_nanming_006"]
    yongli["year"] = 1662
    yongli["sequenceInYear"] = 10
    yongli["dateLabelZh"] = "1646—1662年"
    yongli["nameZh"] = "永历帝遇害与南明大陆政权终结"
    yongli["shortDesc"] = "永历帝流亡西南后于1662年遇害，南明大陆皇帝政权终结。"
    yongli["mapViews"]["default"]["label"] = "永历帝遇害后"

    save("events_full.json", events)
    save("figures_full.json", figures)
    save("territorial_presence_periods.json", presence)
    print(json.dumps({"safeContracts": len(SAFE_EVENT_IDS), "removedDuplicateEvents": sorted(REMOVED_DUPLICATES)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
