#!/usr/bin/env python3
"""Apply only reviewed identity-context policies to complete GeoJSON frames.

This is intentionally a full-frame metadata migration, not a geometry overlay:
it changes neither polygons nor feature membership.  A policy must be marked
``reviewed`` and be a single-context genuine identity before it can change any
frame.  Run without ``--apply`` first; the dry-run prints every target.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
FRAME_DIR = ROOT / "app" / "src" / "main" / "assets" / "historical_territories_researched"
REGISTRY = ROOT / "tools" / "source_identity_registry.json"
CONTEXT_POLICY = ROOT / "tools" / "map_historical_context_policy.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="write reviewed context corrections after reviewing dry-run output")
    args = parser.parse_args()
    policies = load(REGISTRY).get("policies", {})
    context_policy = load(CONTEXT_POLICY).get("sourceNameContexts", {})
    target_context = {
        source: policy["allowedHistoricalContexts"][0]
        for source, policy in policies.items()
        if isinstance(policy, dict)
        and policy.get("status") == "reviewed"
        and policy.get("classification") == "identity"
        and isinstance(policy.get("allowedHistoricalContexts"), list)
        and len(policy["allowedHistoricalContexts"]) == 1
    }
    for source, context in context_policy.items():
        if not isinstance(source, str) or context not in {"china", "world"}:
            raise SystemExit(f"invalid map_historical_context_policy entry: {source!r} -> {context!r}")
        existing = target_context.get(source)
        if existing is not None and existing != context:
            raise SystemExit(f"conflicting reviewed identity/context policy for {source}: {existing} vs {context}")
        target_context[source] = context
    changes: list[tuple[Path, str, str, str]] = []
    documents: dict[Path, dict[str, Any]] = {}
    for path in sorted(FRAME_DIR.glob("*.geojson")):
        document = load(path)
        documents[path] = document
        for feature in document.get("features", []):
            props = feature.get("properties", {})
            source = props.get("sourceName")
            desired = target_context.get(source)
            current = props.get("historicalContext")
            if desired and current != desired:
                changes.append((path, str(props.get("id")), str(current), desired))
                if args.apply:
                    props["historicalContext"] = desired
    print(f"Reviewed identity-context changes: {len(changes)} feature(s) across {len({item[0] for item in changes})} frame(s). {'APPLIED' if args.apply else 'DRY RUN'}")
    for path, feature_id, old, new in changes:
        print(f"- {path.stem}/{feature_id}: {old} -> {new}")
    if args.apply:
        for path in {item[0] for item in changes}:
            path.write_text(json.dumps(documents[path], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
