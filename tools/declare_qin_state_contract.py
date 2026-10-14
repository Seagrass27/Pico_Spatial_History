#!/usr/bin/env python3
"""Write the historically reviewed Qin transition-state contracts.

This does *not* alter geometry.  It makes the required transfer/cessation
claims explicit first, so the common validator can expose any whole-map frame
that fails to realise them instead of accepting a target simply disappearing.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVENTS_PATH = ROOT / "app" / "src" / "main" / "assets" / "events_full.json"


def assertion(polity_id: str, change: str, basis: str, successors: list[str] | None = None, coverage: float = 0.0) -> dict:
    return {
        "polityId": polity_id,
        "change": change,
        "successorPolityIds": successors or [],
        "minSuccessorCoverage": coverage,
        "basisZh": basis,
    }


CONTRACTS = {
    "event_qin_han_conquest": {
        "assertions": [
            assertion("warring_han", "ceases", "前230年秦俘韩王安，韩亡；其稳定控制区由秦承接。", ["qin"], 0.98),
            assertion("qin", "gains-area", "灭韩后秦将原韩地纳入其郡县控制范围。"),
        ],
        "before": "前231年图用于表示灭韩前的韩、秦对峙状态；《史记·秦始皇本纪》记前230年始俘韩王安，故该前图不得预示韩亡。",
    },
    "event_qin_zhao_conquest": {
        "assertions": [
            assertion("warring_zhao", "ceases", "前228年秦军俘赵王迁，赵都城政权覆亡；赵嘉退保代地，原赵国控制区由秦与代地残余分承。", ["qin", "dai_zhao"], 0.98),
            assertion("dai_zhao", "gains-area", "赵嘉在代地维持赵国残余政权，不能在灭赵后图中被直接删去。"),
            assertion("qin", "gains-area", "秦灭赵后取得赵国主要稳定控制区。"),
        ],
        "before": "前230年灭韩后的完整政局作为前228年赵亡前状态；两年间赵国主体尚存，前图不应提前移除赵。",
    },
    "event_qin_wei_conquest": {
        "assertions": [
            assertion("warring_wei", "ceases", "前225年王贲决河灌大梁，魏王假降，魏亡；其控制区由秦承接。", ["qin"], 0.98),
            assertion("qin", "gains-area", "秦灭魏后取得魏地。"),
        ],
        "before": "前226年图用于表示王贲攻魏前魏国仍存的状态；事件前后不得混入无关国家的边界改变。",
    },
    "event_qin_chu_conquest": {
        "assertions": [
            assertion("warring_chu", "ceases", "前223年王翦破楚、俘楚王负刍，楚国主体覆亡，稳定控制区由秦承接。", ["qin"], 0.98),
            assertion("qin", "gains-area", "灭楚后秦将楚国主体区域纳入控制。"),
        ],
        "before": "前224年图表示秦大举伐楚前的政局；燕、齐等未涉事政权不得因本事件无依据改变。",
    },
    "event_qin_yan_dai_conquest": {
        "assertions": [
            assertion("warring_yan", "ceases", "前222年王贲灭燕，燕国政权终结，稳定控制区由秦承接。", ["qin"], 0.98),
            assertion("dai_zhao", "ceases", "同年秦灭代，赵嘉残余政权终结，稳定控制区由秦承接。", ["qin"], 0.98),
            assertion("qin", "gains-area", "灭燕、代后秦的稳定控制范围扩大。"),
        ],
        "before": "前223年灭楚后的完整政局作为燕、代覆亡前状态；齐国尚存，不得在本事件前后无史实依据改变。",
    },
    "event_qin_qi_conquest": {
        "assertions": [
            assertion("warring_qi", "ceases", "前221年齐王建降秦，齐亡；齐国稳定控制区应由秦承接。", ["qin"], 0.98),
            assertion("qin", "gains-area", "秦灭齐后完成六国统一，后图必须显示秦承接齐地而非只删除齐。"),
        ],
        "before": "前222年灭燕、代后状态表示齐尚存；前图不得提前将齐地归入秦。",
    },
    "event_qin_lingnan_commanderies": {
        "assertions": [
            assertion("qin", "gains-area", "前214年设置南海、桂林、象郡，秦在岭南形成稳定郡县建置；百越并非单一可直接承接的政权，故只断言秦的可证实扩大。"),
        ],
        "before": "前215年北击匈奴后的完整快照用于表示岭南置郡前状态；该图不预示三郡建置，且与本事件的岭南变化相区分。",
        "beforeFrameId": "researched-438--215-qin-xiongnu",
    },
    "event_qin_016": {
        "assertions": [
            assertion("qin", "ceases", "前206年子婴降刘邦，秦帝国政权终结；关中随后进入多方分封与争夺，不能把全部秦地机械并给单一承接者。"),
            assertion("liubang_forces", "gains-area", "刘邦入关并受子婴降，取得关中政权交接中的可证实控制区域。"),
        ],
        "before": "前207年巨鹿后秦仍存的完整政局用于表示子婴降秦前状态；后图须移除秦帝国而不能提前显示楚汉分封结果。",
    },
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    events = json.loads(EVENTS_PATH.read_text(encoding="utf-8"))
    by_id = {event.get("id"): event for event in events}
    changed: list[str] = []
    for event_id, contract in CONTRACTS.items():
        event = by_id.get(event_id)
        if not isinstance(event, dict):
            raise SystemExit(f"missing event {event_id}")
        territory = event.get("territoryChange")
        if not isinstance(territory, dict) or territory.get("mode") != "requires-before-after":
            raise SystemExit(f"{event_id} is not a territorial change event")
        proposed = {**territory, "stateAssertions": contract["assertions"], "allowedConcurrentChanges": [], "sameYearCompanionEventIds": []}
        if territory != proposed:
            changed.append(event_id)
            if args.apply:
                event["territoryChange"] = proposed
        before = event.get("mapViews", {}).get("before")
        if not isinstance(before, dict):
            raise SystemExit(f"{event_id} lacks before view")
        if contract.get("beforeFrameId"):
            if before.get("frameId") != contract["beforeFrameId"]:
                changed.append(f"{event_id}/before-frame")
                if args.apply:
                    before["frameId"] = contract["beforeFrameId"]
                    before["snapshotYear"] = -215
                    before["snapshotSequenceInYear"] = 0
        evidence = {"status": "verified-unchanged", "basisZh": contract["before"]}
        if before.get("reuseEvidence") != evidence:
            changed.append(f"{event_id}/before-evidence")
            if args.apply:
                before["reuseEvidence"] = evidence
    print(f"Qin state contracts: {len(changed)} change(s). {'APPLIED' if args.apply else 'DRY RUN'}")
    for item in changed:
        print(f"- {item}")
    if args.apply:
        EVENTS_PATH.write_text(json.dumps(events, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
