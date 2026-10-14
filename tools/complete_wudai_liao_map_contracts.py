#!/usr/bin/env python3
"""Complete the source-supported Five Dynasties / Liao event-map contracts.

This migration deliberately excludes three events whose exact post-event
territorial split needs a separately reviewed evidence-guided reconstruction:
the 956 Later-Zhou/Southern-Tang settlement, the 959 Youzhou campaign, and
the 1114 Jurchen uprising before the Jin dynastic name.  It never converts
those gaps into fictitious stable boundaries.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for index, row in enumerate(rows):
        if row.get("id") == value["id"]:
            rows[index] = value
            return
    rows.append(value)


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


def main() -> int:
    events = load("events_full.json")
    figures = load("figures_full.json")
    polities = load("polities_full.json")
    rulers = load("rulerships_full.json")
    bindings_doc = load("territory_polity_bindings.json")
    presence_doc = load("territorial_presence_periods.json")
    index = load("historical_territories_researched_index.json")

    by_event = {row["id"]: row for row in events}
    polity_by_id = {row["id"]: row for row in polities}
    ruler_by_id = {row["id"]: row for row in rulers}
    frame_by_id = {row["id"]: row for row in index["frames"]}
    frame_by_year = {int(year): frame_id for year, frame_id in index["eventYearToFrame"].items()}

    supplemental_polities = [
        {
            "id": "khitan_pre_liao", "nameZh": "契丹政权", "nameEn": "Khitan polity",
            "startYear": 907, "endYear": 915, "capital": "契丹牙帐", "capitalCoords": [120.95, 43.70],
            "dynastyId": "liao", "color": "#6E8B74",
            "note": "耶律阿保机于916年建辽前的契丹政权阶段；与916年后的辽朝国号分列。",
        },
        {
            "id": "balhae", "nameZh": "渤海国", "nameEn": "Balhae",
            "startYear": 698, "endYear": 926, "capital": "上京龙泉府", "capitalCoords": [129.00, 44.10],
            "dynastyId": "liao", "color": "#4E7D92",
            "note": "东北亚并行政权；926年为辽所灭。",
        },
        {
            "id": "former_shu", "nameZh": "前蜀", "nameEn": "Former Shu",
            "startYear": 907, "endYear": 925, "capital": "成都", "capitalCoords": [104.07, 30.67],
            "dynastyId": "wudai", "color": "#9A714C",
            "note": "五代十国时期割据于四川的政权；925年亡于后唐。",
        },
        {
            "id": "hedong_jin_regime", "nameZh": "河东晋势力", "nameEn": "Hedong Jin regime",
            "startYear": 907, "endYear": 923, "capital": "太原", "capitalCoords": [112.55, 37.87],
            "dynastyId": "wudai", "color": "#6A7895",
            "note": "李克用、李存勖据河东形成的军事政治势力；923年李存勖建立后唐后终止该阶段名称。",
        },
    ]
    for row in supplemental_polities:
        upsert(polities, row)
    polity_by_id = {row["id"]: row for row in polities}

    supplemental_rulers = [
        ("ruler_khitan_abaiji", "figure_emperor_liao_001", "khitan_pre_liao", "耶律阿保机", "契丹可汗", 907, 915, "916年建辽前统领契丹政权。"),
        ("ruler_hedong_jin_likeyong", "tang_likeyong", "hedong_jin_regime", "李克用", "晋王", 907, 908, "河东晋势力的奠基者；908年卒后由李存勖继承。"),
        ("ruler_hedong_jin_licunxu", "figure_hedong_jin_licunxu", "hedong_jin_regime", "李存勖", "晋王", 908, 923, "继承李克用河东基业，923年灭后梁并建后唐。"),
        ("ruler_former_shu_wangjian", "figure_former_shu_wangjian", "former_shu", "王建", "前蜀高祖", 907, 918, "前蜀建立者；其国于925年亡于后唐。"),
        ("ruler_former_shu_wangyan", "figure_former_shu_wangyan", "former_shu", "王衍", "前蜀后主", 918, 925, "前蜀末主；925年后唐入蜀后降。"),
        ("ruler_balhae_daeinseon", "figure_balhae_daeinseon", "balhae", "大諲譔", "渤海末王", 906, 926, "渤海末代君主；926年渤海为辽所灭。"),
    ]
    figures_by_id = {row["id"]: row for row in figures}
    for ruler_id, figure_id, polity_id, name, title, start, end, desc in supplemental_rulers:
        if figure_id not in figures_by_id:
            upsert(figures, {
                "id": figure_id, "dynastyId": polity_by_id[polity_id]["dynastyId"], "nameZh": name, "nameEn": name,
                "birthYear": None, "deathYear": None, "domain": "ruler", "tags": [title],
                "shortBio": desc, "achievements": [], "relatedEventIds": [],
            })
            figures_by_id = {row["id"]: row for row in figures}
        upsert(rulers, {
            "id": ruler_id, "figureId": figure_id, "polityId": polity_id, "authorityType": "sovereign",
            "nameZh": name, "titleZh": title, "startYear": start, "endYear": end,
            "eraNames": [], "tags": [title], "shortDesc": desc, "achievements": [], "note": "",
        })
    ruler_by_id = {row["id"]: row for row in rulers}

    # Add full person records for the previously term-only rulers.  One term
    # remains one authority record; this only makes its person card available.
    managed_polities = {"houliang", "houtang", "houjin", "houhan", "houzhou", "liao", "khitan_pre_liao", "balhae", "former_shu", "hedong_jin_regime"}
    figures_by_id = {row["id"]: row for row in figures}
    for ruler in rulers:
        if ruler.get("polityId") not in managed_polities or ruler.get("figureId"):
            continue
        figure_id = f"figure_{ruler['id']}"
        upsert(figures, {
            "id": figure_id, "dynastyId": polity_by_id[ruler["polityId"]]["dynastyId"],
            "nameZh": ruler["nameZh"], "nameEn": ruler["nameZh"], "birthYear": None, "deathYear": None,
            "domain": "ruler", "tags": unique([ruler.get("titleZh", "")]),
            "shortBio": ruler.get("shortDesc") or ruler.get("note") or f"{ruler.get('titleZh', '统治者')}。",
            "achievements": ruler.get("achievements", []), "relatedEventIds": [],
        })
        ruler["figureId"] = figure_id
    ruler_by_id = {row["id"]: row for row in rulers}

    def ruler_at(polity_id: str, year: int) -> dict[str, Any]:
        candidates = [
            row for row in rulers
            if row.get("polityId") == polity_id
            and isinstance(row.get("startYear"), int) and isinstance(row.get("endYear"), int)
            and row["startYear"] <= year <= row["endYear"]
        ]
        if not candidates:
            raise ValueError(f"No ruler term for {polity_id} at {year}")
        return max(candidates, key=lambda row: (row["startYear"], row["endYear"], row["id"]))

    # The entry describes what must stay visible in all newly linked event maps.
    liao_presence = {
        "id": "liao-wudai-song-916-1125", "polityId": "liao",
        "timelinePeriodIds": ["five_dynasties_ten_kingdoms", "song"],
        "startYear": 916, "startSequenceInYear": 0, "endYear": 1125, "endSequenceInYear": 10,
        "endInclusive": False, "presenceMode": "continuous-regional-control", "representationLabelZh": "辽",
        "transitionEventId": "event_liao_001",
        "historicalBasis": "辽自916年建国至1125年天祚帝被俘、辽亡；其存续期间在五代与北宋主时间轴的相关事件地图中持续呈现。",
    }
    presence_doc["periods"] = [row for row in presence_doc.get("periods", []) if row.get("id") != liao_presence["id"]]
    presence_doc["periods"].append(liao_presence)

    def active_presence(event: dict[str, Any], year: int, sequence: int) -> list[str]:
        point = (year, sequence)
        result: list[str] = []
        for period in presence_doc.get("periods", []):
            if event.get("timelinePeriodId") not in period.get("timelinePeriodIds", []):
                continue
            start = (period.get("startYear"), period.get("startSequenceInYear", 0))
            end = (period.get("endYear"), period.get("endSequenceInYear", 0))
            if not all(isinstance(value, int) for value in (*start, *end)):
                continue
            if start <= point < end:
                result.append(period["polityId"])
        return unique(result)

    geo_cache: dict[str, dict[str, Any]] = {}
    bound_rows = bindings_doc.setdefault("bindings", [])
    bound = {(row.get("frameId"), row.get("polityId")) for row in bound_rows if isinstance(row, dict)}
    aliases = {
        "houliang": {"后梁", "Later Liang", "Later Liang Dynasty"},
        "houtang": {"后唐", "Later Tang"}, "houjin": {"后晋", "Later Jin"},
        "houhan": {"后汉", "Later Han"}, "houzhou": {"后周", "Later Zhou"},
        "liao": {"辽", "辽朝（短暂占领中原）", "Liao Dynasty"},
        "khitan_pre_liao": {"契丹政权", "契丹", "Khitan polity"},
        "balhae": {"渤海国", "Balhae"}, "former_shu": {"前蜀", "Former Shu"},
        "hedong_jin_regime": {"晋", "河东晋势力", "Later Jin"},
        "beisong": {"北宋", "Northern Song", "Southern Song"}, "xixia": {"西夏", "Western Xia"},
        "jindyn": {"金", "Great Jin"}, "nantang": {"南唐", "Southern Tang"},
    }

    def geo(frame_id: str) -> dict[str, Any]:
        if frame_id not in geo_cache:
            path = FRAME_DIR / Path(frame_by_id[frame_id]["path"]).name
            geo_cache[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return geo_cache[frame_id]

    def bind(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound:
            return
        choices = aliases.get(polity_id, {polity_by_id[polity_id]["nameZh"]}) | {polity_by_id[polity_id]["nameZh"]}
        candidates: list[dict[str, Any]] = []
        for feature in geo(frame_id).get("features", []):
            props = feature.get("properties", {})
            if props.get("historicalContext") != "china":
                continue
            source_components = str(props.get("sourceName") or "").split("+")
            names = {str(props.get("nameZh") or ""), str(props.get("nameEn") or ""), *source_components}
            if names & choices:
                candidates.append(feature)
        if len(candidates) != 1:
            candidate_ids = [row.get("properties", {}).get("id") for row in candidates]
            raise ValueError(f"{frame_id}/{polity_id}: expected one matching geometry, got {candidate_ids}")
        props = candidates[0]["properties"]
        props["polityDisplayNameZh"] = polity_by_id[polity_id]["nameZh"]
        bound_rows.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound.add((frame_id, polity_id))

    def make_view(event: dict[str, Any], view_id: str, label: str, year: int, frame_id: str, relation_polities: list[str], sequence: int = 0) -> dict[str, Any]:
        represented = unique(active_presence(event, year, sequence) + relation_polities)
        for polity_id in represented:
            bind(frame_id, polity_id)
        return {
            "id": view_id, "label": label, "year": year, "snapshotYear": year,
            "snapshotSequenceInYear": sequence, "frameId": frame_id,
            "focusPolityIds": unique(relation_polities), "representedPolityIds": represented,
        }

    # id: (main-axis period, sequence, primary polity, additional relations).
    event_specs: dict[str, tuple[str, int, str, list[tuple[str, str, str]]]] = {
        "event_houliang_002": ("five_dynasties_ten_kingdoms", 10, "houliang", [("hedong_jin_regime", "opponent", "与后梁争雄的河东晋势力")]),
        "event_houliang_003": ("five_dynasties_ten_kingdoms", 0, "houliang", []),
        "event_liao_001": ("five_dynasties_ten_kingdoms", 0, "liao", [("khitan_pre_liao", "target", "被辽朝国号取代的契丹政权阶段")]),
        "event_liao_002": ("five_dynasties_ten_kingdoms", 0, "liao", []),
        "event_houliang_005": ("five_dynasties_ten_kingdoms", 0, "houtang", [("houliang", "target", "923年覆亡的后梁")]),
        "event_houtang_002": ("five_dynasties_ten_kingdoms", 0, "houtang", [("former_shu", "target", "925年覆亡的前蜀")]),
        "event_houtang_003": ("five_dynasties_ten_kingdoms", 10, "houtang", []),
        "event_houtang_004": ("five_dynasties_ten_kingdoms", 20, "houtang", []),
        "event_liao_003": ("five_dynasties_ten_kingdoms", 0, "liao", [("balhae", "target", "926年为辽所灭的渤海国")]),
        "event_houjin_001": ("five_dynasties_ten_kingdoms", 10, "houjin", [("liao", "ally", "援立后晋的辽朝"), ("houtang", "target", "936年被取代的后唐")]),
        "event_houtang_006": ("five_dynasties_ten_kingdoms", 20, "houjin", [("liao", "ally", "出兵援立石敬瑭的辽朝"), ("houtang", "target", "936年覆亡的后唐")]),
        "event_liao_004": ("five_dynasties_ten_kingdoms", 30, "liao", [("houjin", "ally", "割让燕云的后晋")]),
        "event_houjin_003": ("five_dynasties_ten_kingdoms", 0, "liao", [("houjin", "target", "946年为辽所灭的后晋")]),
        "event_houhan_001": ("five_dynasties_ten_kingdoms", 10, "houhan", [("liao", "opponent", "北撤前后仍影响中原政局的辽朝")]),
        "event_liao_005": ("five_dynasties_ten_kingdoms", 0, "liao", []),
        "event_houhan_003": ("five_dynasties_ten_kingdoms", 0, "houhan", []),
        "event_houzhou_001": ("five_dynasties_ten_kingdoms", 0, "houzhou", [("houhan", "target", "951年被取代的后汉")]),
        "event_houzhou_003": ("five_dynasties_ten_kingdoms", 0, "houzhou", []),
        "event_houzhou_004": ("five_dynasties_ten_kingdoms", 0, "houzhou", []),
        "event_houzhou_007": ("five_dynasties_ten_kingdoms", 20, "houzhou", []),
        "event_liao_006": ("song", 0, "liao", []),
        "event_liao_007": ("song", 0, "liao", []),
        "event_liao_008": ("song", 0, "liao", [("xixia", "ally", "与辽共同牵制北宋的西夏")]),
        "event_liao_010": ("song", 10, "jindyn", [("liao", "target", "1125年天祚帝被俘而覆亡的辽朝")]),
    }

    territorial_views = {
        "event_liao_001": ("辽建国之前", 915, "researched-421-915-khitan-before-liao", ["khitan_pre_liao"], "辽建国之后", 916, "researched-179-916", ["liao"], "916年耶律阿保机称帝建辽，国号与政权阶段发生转换。"),
        "event_houliang_005": ("后唐灭后梁之前", 922, "researched-422-922-houtang-before", ["houliang"], "后唐灭后梁之后", 923, "researched-181-923", ["houtang"], "923年后唐攻入汴州，后梁覆亡。"),
        "event_houtang_002": ("后唐灭前蜀之前", 924, "researched-418-924-former-shu-before", ["houtang", "former_shu"], "后唐灭前蜀之后", 925, "researched-424-925-houtang-after", ["houtang"], "925年前蜀亡于后唐，蜀地由后唐继承。"),
        "event_liao_003": ("辽灭渤海之前", 925, "researched-423-925-liaobohai-before", ["liao", "balhae"], "辽灭渤海之后", 926, "researched-183-926", ["liao"], "926年辽灭渤海，东北政权格局发生改变。"),
        "event_houjin_001": ("后晋建立之前", 935, "researched-408-935-yan-yun-before", ["liao", "houtang"], "后晋建立之后", 936, "researched-184-936", ["liao", "houjin"], "936年石敬瑭受辽援立，后唐被取代，后晋建立。"),
        "event_houtang_006": ("石敬瑭联辽灭后唐之前", 935, "researched-408-935-yan-yun-before", ["liao", "houtang"], "石敬瑭联辽灭后唐之后", 936, "researched-184-936", ["liao", "houjin"], "936年石敬瑭与辽军取代后唐，后晋建立。"),
        "event_liao_004": ("割让燕云之前", 935, "researched-408-935-yan-yun-before", ["liao", "houtang"], "割让燕云之后", 936, "researched-184-936", ["liao", "houjin"], "936年后晋割让燕云十六州，辽朝取得南下战略要地。"),
        "event_houjin_003": ("辽灭后晋之前", 945, "researched-419-945-liao-houjin-before", ["liao", "houjin"], "辽灭后晋之后", 946, "researched-425-946-liao-after-houjin", ["liao"], "946年辽军灭后晋，随即形成短暂的中原占领状态。"),
        "event_houhan_001": ("后汉建立之前", 946, "researched-425-946-liao-after-houjin", ["liao"], "后汉建立之后", 947, "researched-187-947", ["houhan", "liao"], "947年辽军北撤后，刘知远在开封建立后汉。"),
        "event_houzhou_001": ("后周建立之前", 950, "researched-188-950", ["houhan", "liao"], "后周建立之后", 951, "researched-189-951", ["houzhou", "liao"], "951年郭威建立后周，取代后汉。"),
        "event_liao_010": ("辽亡之前", 1124, "researched-409-1124-jin-liao-before", ["liao", "jindyn"], "辽亡之后", 1125, "researched-413-1125-jin-liao-after", ["jindyn"], "1125年辽天祚帝被俘，辽朝灭亡，辽地由金继承。"),
    }

    for event_id, (period, sequence, primary, extra) in event_specs.items():
        event = by_event[event_id]
        event["timelinePeriodId"] = period
        event["sequenceInYear"] = sequence
        rows = [relation(primary, "primary", f"事件主体：{polity_by_id[primary]['nameZh']}")]
        rows.extend(relation(polity_id, kind, role) for polity_id, kind, role in extra if polity_id != primary)
        event["primaryPolityId"] = primary
        event["polityRelations"] = rows
        event["involvedPolityIds"] = [row["polityId"] for row in rows]

        existing_people = [person for person in event.get("participants", []) if isinstance(person, dict) and not person.get("rulerTermId")]
        authorities = []
        for row in rows:
            # The 916 relation records a phase transition of the same person,
            # not a second concurrent sovereign.  Aboji is represented by his
            # new Liao term; do not force the pre-916 Khitan term to remain
            # valid after the state transition merely to populate a card.
            if row["polityId"] == "khitan_pre_liao":
                continue
            try:
                term = ruler_at(row["polityId"], event["year"])
            except ValueError:
                # A target such as the already ended Later Han is represented
                # on the event's preceding map.  Do not falsify a ruler term
                # past its real end date simply because the successor event is
                # dated to the following year.
                if row["relationType"] == "target":
                    continue
                raise
            authorities.append({
                "figureId": term["figureId"], "polityId": row["polityId"],
                "role": row["role"], "rulerTermId": term["id"],
            })
        event["participants"] = authorities + existing_people
        event["relatedFigureIds"] = unique(event.get("relatedFigureIds", []) + [person["figureId"] for person in authorities])

        if event_id not in territorial_views:
            frame_id = frame_by_year[event["year"]]
            default = make_view(event, f"{event_id}-map", f"{event['nameZh']}（{event['year']}）", event["year"], frame_id, [row["polityId"] for row in rows], sequence)
            event["territoryChange"] = {"mode": "no-territorial-change", "basisZh": "该事件未在该时点造成可独立表示的稳定政权疆域变动，使用同年完整地图快照。"}
            event["mapViews"] = {"default": default}
            continue

        before_label, before_year, before_frame, before_polities, after_label, after_year, after_frame, after_polities, basis = territorial_views[event_id]
        before = make_view(event, f"{event_id}-before", before_label, before_year, before_frame, before_polities)
        after = make_view(event, f"{event_id}-after", after_label, after_year, after_frame, after_polities, sequence)
        event["territoryChange"] = {"mode": "requires-before-after", "basisZh": basis}
        event["mapViews"] = {"default": after, "before": before, "after": after}

    for figure in figures:
        figure["relatedEventIds"] = unique(figure.get("relatedEventIds", []))
    for event_id in event_specs:
        for participant in by_event[event_id].get("participants", []):
            figure_id = participant.get("figureId")
            if not figure_id:
                continue
            for figure in figures:
                if figure.get("id") == figure_id:
                    figure["relatedEventIds"] = unique(figure.get("relatedEventIds", []) + [event_id])
                    break

    for frame_id, collection in geo_cache.items():
        path = FRAME_DIR / Path(frame_by_id[frame_id]["path"]).name
        path.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)
    print(json.dumps({"completedEventIds": sorted(event_specs), "count": len(event_specs), "bindingCount": len(bound_rows)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
