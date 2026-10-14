#!/usr/bin/env python3
"""Backfill index snapshot metadata from each frame's explicit event year.

Legacy source-derived frames already identify their event year in the index and
in every GeoJSON feature.  This migration only makes that invariant explicit
at index level; it does not alter geometry, labels, bindings, or year values.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "app" / "src" / "main" / "assets" / "historical_territories_researched_index.json"


def main() -> int:
    document = json.loads(INDEX.read_text(encoding="utf-8"))
    changed = 0
    for frame in document.get("frames", []):
        if not isinstance(frame, dict) or isinstance(frame.get("snapshotYear"), int):
            continue
        years = frame.get("eventYears")
        if not isinstance(years, list) or len(years) != 1 or not isinstance(years[0], int):
            raise ValueError(f"frame {frame.get('id')!r} has no unambiguous event year")
        frame["snapshotYear"] = years[0]
        frame.setdefault("snapshotSequenceInYear", 0)
        changed += 1
    document["schemaVersion"] = max(int(document.get("schemaVersion", 1)), 4)
    INDEX.write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"backfilledFrameCount": changed, "totalFrameCount": len(document.get("frames", []))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
