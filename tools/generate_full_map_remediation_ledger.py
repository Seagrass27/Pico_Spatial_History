#!/usr/bin/env python3
"""Create one per-event remediation ledger from every map validation rule.

The ledger preserves all 446 events, not merely failing examples.  It is an
operational queue: a row is clean only when no event-level rule remains, while
global source-identity review remains a separate release blocker.
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
PYTHON = Path(sys.executable)


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def report(command: list[str]) -> dict[str, Any]:
    completed = subprocess.run([str(PYTHON), *command], cwd=ROOT, text=True, capture_output=True)
    output = completed.stdout.strip()
    try:
        return json.loads(output)
    except json.JSONDecodeError as error:
        raise SystemExit(f"{command[0]} did not produce JSON: {completed.stderr}\n{output}") from error


def event_id_from_message(message: str) -> str | None:
    if message.startswith("event "):
        prefix = message.split(":", 1)[0].removeprefix("event ")
    else:
        prefix = message.split(":", 1)[0] if ":" in message else ""
    return prefix.split("/", 1)[0] or None


def main() -> int:
    events = load(ASSETS / "events_full.json")
    rows = {
        event["id"]: {
            "eventId": event["id"], "year": event["year"], "sequenceInYear": event.get("sequenceInYear", 0),
            "nameZh": event["nameZh"], "timelinePeriodId": event.get("timelinePeriodId"),
            "issues": [],
        }
        for event in events
    }
    events_by_frame: dict[str, set[str]] = defaultdict(set)
    for event in events:
        for view in (event.get("mapViews") or {}).values():
            if isinstance(view, dict) and isinstance(view.get("frameId"), str):
                events_by_frame[view["frameId"]].add(event["id"])

    def add(event_id: str, rule: str, detail: str) -> None:
        if event_id in rows:
            rows[event_id]["issues"].append({"rule": rule, "detail": detail})

    state = report(["tools/audit_map_state_contract.py", "--json"])
    for event_id in state["missingStateAssertions"]:
        add(event_id, "state-assertions", "领土变化事件缺少经史实审校的 stateAssertions")
    for message in state["beforeStateEvidenceErrors"]:
        event_id = event_id_from_message(message)
        if event_id: add(event_id, "before-state-evidence", message)
    for message in state["schemaErrors"] + state["stateErrors"] + state["unexplainedConcurrentChanges"]:
        event_id = event_id_from_message(message)
        if event_id: add(event_id, "state-transition-contract", message)

    context = report(["tools/audit_relation_map_context.py", "--json"])
    for issue in context["issues"]:
        add(issue["eventId"], "china-world-relation-context", f"{issue['polityId']}: {issue['actualContext']} -> {issue['expectedContext']}")

    continuity = report(["tools/validate_territorial_continuity.py", "--json"])
    for issue in continuity["continuityIssues"]:
        add(issue["eventId"], "continuous-territorial-presence", f"{issue['polityId']}: {', '.join(issue['issues'])}")

    truth = report(["tools/validate_historical_map_truth.py", "--json"])
    for message in truth["errors"]:
        event_id = event_id_from_message(message)
        if event_id: add(event_id, "map-fact-truth-topology", message)

    presentation = report(["tools/validate_map_presentation.py", "--json"])
    for message in presentation.get("errors", []):
        if message.startswith("event "):
            event_id = message.split("/", 1)[0].removeprefix("event ")
            add(event_id, "legend-focus-presentation", message)
            continue
        frame_id = message.split("/", 1)[0]
        for event_id in events_by_frame.get(frame_id, set()):
            add(event_id, "legend-focus-presentation", message)

    identity = report(["tools/audit_source_identity_registry.py", "--json"])
    global_issues = []
    if identity["pending"]:
        global_issues.append({"rule": "source-identity-registry", "detail": f"{len(identity['pending'])} 个来源身份变体尚待史实判定", "sourceNames": identity["pending"]})
    if identity["violations"]:
        global_issues.append({"rule": "source-identity-registry", "detail": "已审校来源身份违反名称或语境政策", "violations": identity["violations"]})

    ordered = sorted(rows.values(), key=lambda row: (row["year"], row["sequenceInYear"], row["eventId"]))
    affected = [row for row in ordered if row["issues"]]
    report_document = {
        "schemaVersion": 1,
        "purposeZh": "所有事件共用的地图问题修复队列。每个 issue 均来自对应的自动校验规则；不得通过删除规则、隐去关系或复用旧局部叠图消除。",
        "summary": {"eventCount": len(ordered), "affectedEventCount": len(affected), "cleanEventCount": len(ordered) - len(affected), "globalIssueCount": len(global_issues)},
        "globalIssues": global_issues,
        "events": ordered,
    }
    destination = ROOT / "artifacts" / "full_map_remediation_ledger_20260729.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(report_document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report_document["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
