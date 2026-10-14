#!/usr/bin/env python3
"""Add reviewed no-territorial-change declarations for institutional/military events.

Each classification is deliberately narrow: it is used only when the event did
not itself establish a stable, mappable political-territory handover.  It must
not be used to bypass the before/after requirement for a founding, conquest,
partition, or cession event.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVENTS = ROOT / "app" / "src" / "main" / "assets" / "events_full.json"
CLASSIFICATIONS = {
    "event_qing_003": "1619年萨尔浒之战以明军三路溃败告终，但战役本身不是一个可在该日稳定定界的割让或建国节点；后续辽东城堡与控制区变化须由其各自的事件时点表示。",
    "event_qing_004": "1636年皇太极将后金改国号为大清、改元崇德，是同一统治集团的国号与皇帝称号转换；本事件本身不主张发生独立、稳定的疆域转移。",
    "event_qing_006": "1643年顺治帝继位及多尔衮、济尔哈朗辅政属于清朝内部继承与摄政安排；该时点未发生独立、稳定的政权疆域交接。",
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    document = json.loads(EVENTS.read_text(encoding="utf-8"))
    by_id = {row.get("id"): row for row in document}
    changed = []
    for event_id, basis in CLASSIFICATIONS.items():
        event = by_id.get(event_id)
        if not isinstance(event, dict):
            raise SystemExit(f"missing event {event_id}")
        current = event.get("territoryChange")
        expected = {"mode": "no-territorial-change", "basisZh": basis}
        if current is None:
            changed.append(event_id)
            if args.apply:
                event["territoryChange"] = expected
        elif current != expected:
            raise SystemExit(f"{event_id} already has a different territoryChange; review manually")
    print(f"Reviewed non-territorial classifications: {len(changed)} event(s). {'APPLIED' if args.apply else 'DRY RUN'}")
    for event_id in changed:
        print(f"- {event_id}: {CLASSIFICATIONS[event_id]}")
    if args.apply:
        EVENTS.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
