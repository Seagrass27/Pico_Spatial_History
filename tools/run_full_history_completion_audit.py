#!/usr/bin/env python3
"""Run the non-negotiable all-event historical data/map release gates together.

This is an orchestration gate, not a replacement for the individual validators:
the JSON report preserves each validator's raw output so the remediation ledger
can link a failure back to its precise rule family.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = Path(sys.executable)
CHECKS = [
    ("historical-event-baseline", ["tools/audit_historical_event_coverage.py", "--strict", "--require-all-dynasties"]),
    ("event-person-polity-ruler-relation", ["tools/validate_history_relations.py"]),
    ("event-subject-map-representation", ["tools/audit_event_polity_map_coverage.py", "--strict"]),
    ("state-transition-contract", ["tools/audit_map_state_contract.py", "--strict"]),
    ("china-world-relation-context", ["tools/audit_relation_map_context.py", "--strict"]),
    ("source-identity-registry", ["tools/audit_source_identity_registry.py", "--strict"]),
    ("continuous-territorial-presence", ["tools/validate_territorial_continuity.py", "--strict"]),
    ("map-fact-truth-topology", ["tools/validate_historical_map_truth.py", "--strict"]),
    ("event-map-coverage", ["tools/audit_history_map_coverage.py", "--strict"]),
    ("legend-focus-presentation", ["tools/validate_map_presentation.py"]),
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "artifacts" / "full_history_completion_audit_20260729.json")
    parser.add_argument("--print-failures", action="store_true")
    args = parser.parse_args()
    rows = []
    for gate, command in CHECKS:
        completed = subprocess.run([str(PYTHON), *command], cwd=ROOT, text=True, capture_output=True)
        output = (completed.stdout + completed.stderr).strip()
        rows.append({"gate": gate, "passed": completed.returncode == 0, "exitCode": completed.returncode, "command": command, "output": output})
    report = {
        "schemaVersion": 1,
        "purposeZh": "所有朝代的事件—关系—政权身份—地图状态—连续性—几何—图例统一审校基线。只有每个 gate 都通过才可宣称全量完成。",
        "passed": all(row["passed"] for row in rows),
        "summary": {"total": len(rows), "passed": sum(row["passed"] for row in rows), "failed": sum(not row["passed"] for row in rows)},
        "gates": rows,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": report["passed"], "summary": report["summary"], "failedGates": [row["gate"] for row in rows if not row["passed"]]}, ensure_ascii=False))
    if args.print_failures:
        for row in rows:
            if not row["passed"]:
                print(f"\n[{row['gate']}]\n{row['output']}")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
