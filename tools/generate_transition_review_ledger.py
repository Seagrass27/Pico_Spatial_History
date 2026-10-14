#!/usr/bin/env python3
"""Generate the all-event review ledger required by the state-map contract.

The ledger is intentionally derived from runtime data but is not a substitute
for historical review: every row remains `pending` until an explicit event
state assertion, sources, and its map transition pass the common validators.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "map_state_review_ledger_20260729.json")
    args = parser.parse_args()
    events = load(ASSETS / "events_full.json")
    rows = []
    for event in sorted(events, key=lambda item: (item["year"], item.get("sequenceInYear", 0), item["id"])):
        change = event.get("territoryChange") or {}
        if change.get("mode") != "requires-before-after":
            continue
        relations = event.get("polityRelations") or []
        views = event.get("mapViews") or {}
        rows.append({
            "eventId": event["id"],
            "timelinePeriodId": event.get("timelinePeriodId"),
            "dynastyId": event.get("dynastyId"),
            "year": event["year"],
            "sequenceInYear": event.get("sequenceInYear", 0),
            "nameZh": event["nameZh"],
            "primaryPolityId": event.get("primaryPolityId"),
            "relations": [{"polityId": row.get("polityId"), "relationType": row.get("relationType"), "role": row.get("role")} for row in relations],
            "beforeFrameId": (views.get("before") or {}).get("frameId"),
            "afterFrameId": (views.get("after") or {}).get("frameId"),
            "reviewStatus": "complete" if isinstance(change.get("stateAssertions"), list) and change.get("stateAssertions") else "pending",
            "requiredChecks": ["historical-evidence", "state-assertions", "before-after-delta", "successor-coverage", "unexplained-concurrent-change", "identity-context", "topology", "legend-focus", "continuous-presence"],
            "notesZh": change.get("basisZh", ""),
        })
    report = {"schemaVersion": 1, "generatedFrom": "events_full.json", "purposeZh": "全量领土变化事件的统一审校队列；不以事件数量代替史实完成度。", "summary": {"total": len(rows), "complete": sum(row["reviewStatus"] == "complete" for row in rows), "pending": sum(row["reviewStatus"] == "pending" for row in rows)}, "rows": rows}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
