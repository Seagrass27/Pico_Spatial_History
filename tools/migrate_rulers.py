#!/usr/bin/env python3
"""One-off, repeatable migration to the single ruler-term runtime dataset.

It converts every former emperor record into an ``authorityType=emperor`` term
and retains the existing non-emperor terms.  The original emperor asset is not
modified by this script; it is removed only after the Kotlin app is verified.
"""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"


def read(name: str) -> list[dict]:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def main() -> None:
    emperors = read("emperors_full.json")
    legacy_terms = read("rulerships_full.json")
    figures = read("figures_full.json")
    figures_by_id = {figure["id"]: figure for figure in figures}
    figure_ids_by_name: dict[str, list[str]] = {}
    for figure in figures:
        figure_ids_by_name.setdefault(figure["nameZh"], []).append(figure["id"])

    terms: list[dict] = []
    for emperor in emperors:
        figure_id = emperor.get("figureId") or None
        if figure_id not in figures_by_id:
            name_matches = figure_ids_by_name.get(emperor["nameZh"], [])
            figure_id = name_matches[0] if len(name_matches) == 1 else None
        terms.append(
            {
                "id": emperor["id"],
                "figureId": figure_id,
                "polityId": emperor["polityId"],
                "authorityType": "emperor",
                "nameZh": emperor["nameZh"],
                "titleZh": emperor.get("titleZh", ""),
                "startYear": emperor["reignStart"],
                "endYear": emperor["reignEnd"],
                "eraNames": emperor.get("eraNames", []),
                "tags": emperor.get("tags", []),
                "shortDesc": emperor.get("shortDesc", ""),
                "achievements": emperor.get("achievements", []),
                "note": "",
            }
        )

    for term in legacy_terms:
        figure = figures_by_id.get(term.get("figureId"))
        terms.append(
            {
                "id": term["id"],
                "figureId": term.get("figureId") or None,
                "polityId": term["polityId"],
                "authorityType": "sovereign",
                "nameZh": figure["nameZh"] if figure else "未录名统治者",
                "titleZh": term.get("titleZh", ""),
                "startYear": term["startYear"],
                "endYear": term["endYear"],
                "eraNames": [],
                "tags": figure.get("tags", []) if figure else [],
                "shortDesc": figure.get("shortBio", "") if figure else term.get("note", ""),
                "achievements": figure.get("achievements", []) if figure else [],
                "note": term.get("note", ""),
            }
        )

    ids = [term["id"] for term in terms]
    if len(ids) != len(set(ids)):
        raise ValueError("ruler migration would create duplicate IDs")
    terms.sort(key=lambda term: (term["startYear"], term["endYear"], term["id"]))
    (ASSETS / "rulerships_full.json").write_text(
        json.dumps(terms, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Migrated {len(emperors)} emperor records and {len(legacy_terms)} legacy terms into {len(terms)} ruler terms.")


if __name__ == "__main__":
    main()
