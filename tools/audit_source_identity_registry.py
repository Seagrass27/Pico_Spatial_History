#!/usr/bin/env python3
"""Audit source-name variants through an explicit historical identity registry.

Raw GeoJSON ``sourceName`` is normally a fact-layer/source label.  It can be
reused as a geometry template for a successor state, so a naive global
``sourceName == polity`` rule creates false positives.  This gate instead
requires each variable source label to be classified and, when it genuinely
denotes one polity, validates its display spelling and map context.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
FRAME_DIR = ROOT / "app" / "src" / "main" / "assets" / "historical_territories_researched"
REGISTRY = ROOT / "tools" / "source_identity_registry.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    registry = load(REGISTRY)
    policies = registry.get("policies", {})
    variants: dict[str, set[tuple[str, str]]] = defaultdict(set)
    frames: dict[str, set[str]] = defaultdict(set)
    for path in FRAME_DIR.glob("*.geojson"):
        for feature in load(path).get("features", []):
            properties = feature.get("properties", {})
            source = properties.get("sourceName")
            if not isinstance(source, str) or not source:
                continue
            variants[source].add((str(properties.get("nameZh") or ""), str(properties.get("historicalContext") or "")))
            frames[source].add(path.stem)

    dynamic = {source: values for source, values in variants.items() if len(values) > 1}
    unregistered = sorted(source for source in dynamic if source not in policies)
    pending = sorted(source for source in dynamic if isinstance(policies.get(source), dict) and policies[source].get("status") != "reviewed")
    violations: list[str] = []
    for source, policy in policies.items():
        if source not in dynamic or not isinstance(policy, dict) or policy.get("status") != "reviewed":
            continue
        classification = policy.get("classification")
        basis = policy.get("basisZh")
        if classification not in {"identity", "geometry-template-reused"} or not isinstance(basis, str) or not basis.strip():
            violations.append(f"{source}: reviewed policy needs classification and basisZh")
            continue
        if classification != "identity":
            continue
        names = set(policy.get("allowedNamesZh", []))
        contexts = set(policy.get("allowedHistoricalContexts", []))
        if not names or not contexts:
            violations.append(f"{source}: identity policy needs allowedNamesZh and allowedHistoricalContexts")
            continue
        for name, context in variants[source]:
            if name not in names:
                violations.append(f"{source}: unexpected display name {name!r}")
            if context not in contexts:
                violations.append(f"{source}: unexpected historicalContext {context!r}")

    report = {
        "variableSourceNameCount": len(dynamic),
        "unregistered": unregistered,
        "pending": pending,
        "violations": violations,
        "reviewed": sorted(source for source in dynamic if isinstance(policies.get(source), dict) and policies[source].get("status") == "reviewed"),
        "noteZh": "pending 表示尚未判定同名标签是实体名称演变还是后继政权复用的来源几何；不能通过忽略 sourceName 变体来消除该项。",
    }
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Source identity registry: {len(dynamic)} variable labels; {len(report['reviewed'])} reviewed, {len(pending)} pending, {len(unregistered)} unregistered, {len(violations)} violation(s).")
        for item in unregistered: print(f"- unregistered: {item}")
        for item in pending: print(f"- pending: {item}")
        for item in violations: print(f"- violation: {item}")
    return 1 if args.strict and any((unregistered, pending, violations)) else 0


if __name__ == "__main__":
    sys.exit(main())
