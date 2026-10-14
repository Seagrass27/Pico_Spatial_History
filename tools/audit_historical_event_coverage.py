#!/usr/bin/env python3
"""Audit source-reviewed major-event coverage.

The manifest is deliberately a human-curated minimum set, anchored to named
primary-source catalogues.  It prevents a long event list from being mistaken
for historical coverage: only a reviewed scope with every reference event
linked to a correctly dated app event can be called coverage-complete.

Examples:
    python3 tools/audit_historical_event_coverage.py
    python3 tools/audit_historical_event_coverage.py --scope han --strict
    python3 tools/audit_historical_event_coverage.py --json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
MANIFEST = ROOT / "tools" / "historical_event_coverage_manifest.json"
EXTENSION_MANIFEST = ROOT / "tools" / "historical_event_coverage_extension.json"


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_merged_manifest() -> dict[str, Any]:
    """Keep the original reviewed manifest stable while expanding scopes."""
    manifest = load(MANIFEST)
    if not EXTENSION_MANIFEST.exists():
        return manifest
    extension = load(EXTENSION_MANIFEST)
    if not isinstance(extension, dict):
        raise ValueError("historical_event_coverage_extension.json must be an object")
    catalog = dict(manifest.get("sourceCatalog", {}))
    catalog.update(extension.get("sourceCatalog", {}))
    scopes = list(manifest.get("scopes", [])) + list(extension.get("scopes", []))
    ids = [scope.get("id") for scope in scopes if isinstance(scope, dict)]
    if len(ids) != len(set(ids)):
        raise ValueError("historical coverage manifest scopes must have unique ids after extension merge")
    manifest = dict(manifest)
    manifest["sourceCatalog"] = catalog
    manifest["scopes"] = scopes
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", action="append", default=[])
    parser.add_argument("--strict", action="store_true")
    parser.add_argument(
        "--require-all-dynasties",
        action="store_true",
        help="with --strict, also fail when any event dynasty is not source-reviewed",
    )
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    manifest = load_merged_manifest()
    events = {event["id"]: event for event in load(ASSETS / "events_full.json")}
    all_dynasties = sorted({event.get("dynastyId") for event in events.values() if isinstance(event.get("dynastyId"), str)})
    scopes = manifest.get("scopes", [])
    requested = set(args.scope)
    unknown = requested - {scope.get("id") for scope in scopes}
    if unknown:
        parser.error(f"unknown scope(s): {sorted(unknown)}")
    selected = [scope for scope in scopes if not requested or scope.get("id") in requested]

    reviewed_dynasties: set[str] = set()
    scope_reports: list[dict[str, Any]] = []
    failures = 0
    for scope in selected:
        reviewed_dynasties.update(scope.get("dynastyIds", []))
        rows: list[dict[str, Any]] = []
        for reference in scope.get("referenceEvents", []):
            ids = reference.get("eventIds", [])
            matched = [events[event_id] for event_id in ids if event_id in events]
            date_ok = any(
                isinstance(event.get("year"), int)
                and reference["minYear"] <= event["year"] <= reference["maxYear"]
                for event in matched
            )
            status = "covered" if date_ok else "missing-or-misdated"
            if status != "covered":
                failures += 1
            rows.append({
                "referenceId": reference["id"],
                "titleZh": reference["titleZh"],
                "expectedYearRange": [reference["minYear"], reference["maxYear"]],
                "linkedEventIds": ids,
                "actual": [{"id": event["id"], "year": event.get("year"), "nameZh": event.get("nameZh")} for event in matched],
                "status": status,
            })
        covered = sum(row["status"] == "covered" for row in rows)
        scope_reports.append({
            "id": scope["id"],
            "titleZh": scope["titleZh"],
            "sourceRefs": scope.get("sourceRefs", []),
            "referenceEventCount": len(rows),
            "coveredCount": covered,
            "coverageRate": round(covered / len(rows), 4) if rows else 1.0,
            "issues": [row for row in rows if row["status"] != "covered"],
        })

    report = {
        "manifest": str(MANIFEST.relative_to(ROOT)),
        "selectedScopes": [scope["id"] for scope in selected],
        "scopeReports": scope_reports,
        "reviewedDynastyIds": sorted(reviewed_dynasties),
        "unreviewedDynastyIds": sorted(set(all_dynasties) - reviewed_dynasties),
        "noteZh": "未出现在来源审阅清单中的朝代并非‘零覆盖’，而是尚未完成可声明覆盖度的史料对照；不得将其事件数量当作覆盖结论。"
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
    if args.json:
        print(text)
    else:
        for scope in scope_reports:
            print(f"{scope['titleZh']}: {scope['coveredCount']}/{scope['referenceEventCount']} source-reviewed reference events covered")
            for issue in scope["issues"]:
                print(f"- {issue['titleZh']}: {issue['status']} ({issue['linkedEventIds']})")
        print("Unreviewed dynasties: " + ", ".join(report["unreviewedDynastyIds"]))
    if args.strict and (failures or (args.require_all_dynasties and report["unreviewedDynastyIds"])):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
