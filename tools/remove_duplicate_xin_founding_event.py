#!/usr/bin/env python3
"""Remove the duplicate legacy Xin-founding card while retaining the canonical event."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
EVENT_ID = "event_xin_001"
CANONICAL_ID = "event_xihan_022"


def read(name: str):
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def write(name: str, value) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    events = read("events_full.json")
    rows = [row for row in events if row.get("id") == EVENT_ID]
    canonical = [row for row in events if row.get("id") == CANONICAL_ID]
    if len(rows) != 1 or len(canonical) != 1:
        raise ValueError("expected one duplicate and one canonical founding event")
    # Both records describe Wang Mang's formal 9 CE founding of Xin.  Keep the
    # canonical Han-axis transition card, which has the reviewed before/after
    # maps, and remove only the legacy duplicate.
    events = [row for row in events if row.get("id") != EVENT_ID]
    figures = read("figures_full.json")
    for figure in figures:
        figure["relatedEventIds"] = [value for value in figure.get("relatedEventIds", []) if value != EVENT_ID]
    write("events_full.json", events)
    write("figures_full.json", figures)
    print(json.dumps({"removedDuplicate": EVENT_ID, "canonical": CANONICAL_ID, "events": len(events)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
