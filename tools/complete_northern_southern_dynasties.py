#!/usr/bin/env python3
"""Complete Northern and Southern Dynasties event relations and map contracts.

The script deliberately keeps three kinds of historical facts separate:
``polities_full.json`` is the canonical political registry, events state the
actors in one historical occurrence, and ``territorial_presence_periods.json``
states which enduring polities must remain visible on all contemporaneous
event maps.  It is safe to run repeatedly.

Run ``curate_late_han_actor_maps.py`` first.  Despite its legacy filename,
that curator materializes the reviewed, source-documented transition and
revolt overlays declared in ``curated_actor_overlay_specs.json``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "app" / "src" / "main" / "assets"
FRAME_DIR = ASSETS / "historical_territories_researched"
NBS_PERIOD = "northern_southern_dynasties"


def load(name: str) -> Any:
    return json.loads((ASSETS / name).read_text(encoding="utf-8"))


def save(name: str, value: Any) -> None:
    (ASSETS / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def save_geojson(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def upsert(rows: list[dict[str, Any]], value: dict[str, Any]) -> None:
    for row in rows:
        if row.get("id") == value["id"]:
            row.update(value)
            return
    rows.append(value)


def unique(values: list[str]) -> list[str]:
    return list(dict.fromkeys(values))


def relation(polity_id: str, relation_type: str, role: str) -> dict[str, str]:
    return {"polityId": polity_id, "relationType": relation_type, "role": role}


# The values are deliberately regional/political labels rather than a claim
# that every short-lived force was a fully sovereign dynasty.
SUPPLEMENTAL_POLITIES = [
    {
        "id": "huxia", "nameZh": "胡夏", "nameEn": "Hu Xia", "startYear": 407, "endYear": 431,
        "capital": "统万城", "capitalCoords": [108.74, 38.56], "dynastyId": "nanbeichao", "color": "#8A6D3B",
        "note": "赫连勃勃建立的夏国，431年为北魏所灭。",
    },
    {
        "id": "beiliang", "nameZh": "北凉", "nameEn": "Northern Liang", "startYear": 397, "endYear": 439,
        "capital": "姑臧", "capitalCoords": [102.64, 37.93], "dynastyId": "nanbeichao", "color": "#947C4A",
        "note": "河西的北凉政权，439年姑臧陷落后终结。",
    },
    {
        "id": "xiaoyan_regime", "nameZh": "萧衍起兵势力", "nameEn": "Xiao Yan's forces", "startYear": 501, "endYear": 502,
        "capital": "襄阳", "capitalCoords": [112.15, 32.02], "dynastyId": "nanbeichao", "color": "#8C4A3C",
        "note": "萧衍讨齐至受禅建梁前的军政力量，不等同于已建立的梁朝。",
    },
    {
        "id": "six_garrison_rebels", "nameZh": "六镇起义军", "nameEn": "Six Garrisons rebels", "startYear": 523, "endYear": 525,
        "capital": "沃野、怀朔等镇", "capitalCoords": [112.33, 40.72], "dynastyId": "nanbeichao", "color": "#9B5D3D",
        "note": "北魏六镇军民起事形成的多支反叛力量，不作为连续稳定国家处理。",
    },
    {
        "id": "erzhu_regime", "nameZh": "尔朱荣势力", "nameEn": "Erzhu clan forces", "startYear": 528, "endYear": 532,
        "capital": "晋阳", "capitalCoords": [112.55, 37.87], "dynastyId": "nanbeichao", "color": "#735C53",
        "note": "尔朱荣及尔朱氏控制北魏朝廷的军政集团；与北魏法统及全境不混同。",
    },
    {
        "id": "gaohuan_regime", "nameZh": "高欢势力", "nameEn": "Gao Huan's forces", "startYear": 532, "endYear": 534,
        "capital": "晋阳、邺城", "capitalCoords": [112.55, 37.87], "dynastyId": "nanbeichao", "color": "#655A6E",
        "note": "高欢控制晋阳、拥立元修到东魏建立前的军政集团。",
    },
    {
        "id": "houjing_regime", "nameZh": "侯景势力", "nameEn": "Hou Jing's forces", "startYear": 548, "endYear": 552,
        "capital": "建康", "capitalCoords": [118.78, 32.06], "dynastyId": "nanbeichao", "color": "#87544A",
        "note": "侯景之乱中的叛军与建康僭位政权；仅以行动和控制核心表示。",
    },
    {
        "id": "turkic_khaganate", "nameZh": "突厥汗国", "nameEn": "Turkic Khaganate", "startYear": 552, "endYear": 630,
        "capital": "漠北牙帐", "capitalCoords": [104.50, 47.80], "dynastyId": "nanbeichao", "color": "#667C91",
        "note": "北齐、北周时期北方草原的突厥汗国；564年与北齐和亲互市。",
    },
]


SUPPLEMENTAL_RULERS = [
    ("ruler_huxia_helianchang", "figure_huxia_helianchang", "huxia", "赫连昌", "夏国君主", 428, 431, "胡夏末主；431年北魏灭胡夏时为政权代表。"),
    ("ruler_beiliang_juqumujian", "figure_beiliang_juqumujian", "beiliang", "沮渠牧犍", "北凉君主", 433, 439, "北凉末主；439年姑臧失守，北凉终结。"),
    ("ruler_xiaoyan_forces", "figure_xiaoyan_forces", "xiaoyan_regime", "萧衍", "讨齐军政领袖", 501, 502, "自襄阳起兵讨齐，502年受禅建立梁。"),
    ("ruler_six_garrisons_poliuhan", "figure_six_garrisons_poliuhan", "six_garrison_rebels", "破六韩拔陵", "六镇起义领袖", 523, 525, "六镇起义的重要领袖之一；该任期只表达起事阶段。"),
    ("ruler_erzhu_rong", "figure_erzhu_rong", "erzhu_regime", "尔朱荣", "晋阳军政领袖", 528, 530, "河阴之变后控制北魏朝廷的权臣、军阀。"),
    ("ruler_erzhu_zhao", "figure_erzhu_zhao", "erzhu_regime", "尔朱兆", "尔朱氏军政领袖", 530, 532, "尔朱荣死后参与尔朱氏军政集团的争衡。"),
    ("ruler_gaohuan", "figure_gaohuan", "gaohuan_regime", "高欢", "晋阳军政领袖", 532, 534, "532年崛起并拥立元修，东魏建立前掌握关东军政。"),
    ("ruler_xiwei_yuwentai_transition", "xiwei_yuwentai", "xiwei", "宇文泰", "关中军政领袖", 534, 535, "534年孝武帝西走后控制关中军政，535年拥立西魏文帝前的过渡任期。"),
    ("ruler_houjing", "figure_houjing", "houjing_regime", "侯景", "叛军与建康僭位领袖", 548, 552, "548年起兵围建康，551年在建康僭位。"),
    ("ruler_turkic_muqan", "figure_turkic_muqan", "turkic_khaganate", "木杆可汗", "突厥可汗", 553, 572, "突厥强盛时期的可汗；北齐与突厥互市和亲时的草原政权领袖。"),
]


# Overrides are only used where an event's principal actor differs from its
# legacy event-id prefix, or where the event directly concerns another polity.
PRIMARY_OVERRIDES = {
    "event_nanliang_004": "liusong",
    "event_nanqi_004": "xiaoyan_regime",
    "event_beiwei_012": "erzhu_regime",
    "event_beiwei_014": "gaohuan_regime",
    "event_nanliang_005": "houjing_regime",
    "event_nanliang_006": "houjing_regime",
    "event_beizhou_006": "sui",
    "event_nanchen_004": "sui",
    "event_nanchen_005": "sui",
}

PREFIX_PRIMARY = {
    "beiwei": "beiwei", "liusong": "liusong", "nanqi": "nanqi", "nanliang": "nanliang",
    "dongwei": "dongwei", "xiwei": "xiwei", "beiqi": "beiqi", "beizhou": "beizhou", "nanchen": "nanchen",
}

EVENT_RELATIONS: dict[str, list[tuple[str, str, str]]] = {
    "event_beiwei_001": [("dongjin", "context", "南方东晋政权")],
    "event_liusong_001": [("dongjin", "target", "禅让终结的东晋朝廷")],
    "event_beiwei_002": [("huxia", "target", "为北魏所灭的胡夏")],
    "event_beiwei_003": [("beiliang", "target", "为北魏所灭的北凉")],
    "event_liusong_004": [("beiwei", "opponent", "北伐所针对的北魏")],
    "event_nanqi_001": [("liusong", "target", "禅让终结的刘宋朝廷")],
    "event_nanqi_004": [("nanqi", "target", "萧衍起兵所讨伐的南齐")],
    "event_nanliang_001": [("nanqi", "target", "受禅终结的南齐朝廷")],
    "event_beiwei_010": [("nanliang", "opponent", "北魏用兵所对的南梁")],
    "event_beiwei_011": [("six_garrison_rebels", "opponent", "六镇起义军")],
    "event_beiwei_012": [("beiwei", "subject", "被尔朱荣挟持并经历河阴之变的北魏朝廷")],
    "event_beiwei_013": [("erzhu_regime", "target", "被孝庄帝诛杀的尔朱荣军政集团")],
    "event_beiwei_014": [("beiwei", "subject", "由高欢拥立元修的北魏朝廷")],
    "event_beiwei_015": [("dongwei", "target", "分裂后形成的东魏"), ("xiwei", "target", "分裂后形成的西魏")],
    "event_dongwei_001": [("beiwei", "target", "被取代的北魏东部朝廷")],
    "event_xiwei_001": [("dongwei", "opponent", "与西魏长期对峙的东魏")],
    "event_dongwei_002": [("xiwei", "opponent", "邙山之战的西魏对手")],
    "event_nanliang_005": [("nanliang", "target", "侯景叛乱所冲击的南梁")],
    "event_beiqi_001": [("dongwei", "target", "受禅终结的东魏")],
    "event_nanliang_006": [("nanliang", "subject", "被侯景废立的梁朝皇统")],
    "event_nanliang_007": [("xiwei", "opponent", "攻破江陵的西魏")],
    "event_xiwei_003": [("nanliang", "context", "江陵事变同期的南梁")],
    "event_beizhou_001": [("xiwei", "target", "受禅终结的西魏")],
    "event_nanchen_001": [("nanliang", "target", "受禅终结的梁朝")],
    "event_beiqi_003": [("turkic_khaganate", "ally", "和亲互市的突厥汗国")],
    "event_nanchen_002": [("beizhou", "opponent", "陈朝北伐所对的北周")],
    "event_beiqi_005": [("beizhou", "opponent", "进攻北齐的北周")],
    "event_beizhou_003": [("beiqi", "target", "为北周所灭的北齐")],
    "event_beizhou_006": [("beizhou", "target", "受禅终结的北周")],
    "event_nanchen_004": [("nanchen", "target", "隋军南下所灭的陈朝")],
    "event_nanchen_005": [("nanchen", "target", "589年降附终结的陈朝")],
}


PRESENCE_PERIODS = [
    ("dongjin-386-420", "dongjin", ["eastern_jin_sixteen_kingdoms"], 386, 420, "event_beiwei_001", "东晋", "东晋在南方持续存在至420年刘裕受禅；386年北魏建国的全局地图也应同时保留江南政权。"),
    ("beiwei-386-534", "beiwei", ["eastern_jin_sixteen_kingdoms", NBS_PERIOD], 386, 534, "event_beiwei_001", "北魏", "北魏自386年代北复国，至534年东西魏分立前持续为北方主要政权。"),
    ("liusong-420-479", "liusong", [NBS_PERIOD], 420, 479, "event_liusong_001", "刘宋", "420年刘裕建宋至479年萧道成受禅期间，刘宋应持续显示于南方事件地图。"),
    ("nanqi-479-502", "nanqi", [NBS_PERIOD], 479, 502, "event_nanqi_001", "南齐", "南齐自479年取代刘宋至502年禅让于梁，须在阶段内各事件地图连续可见。"),
    ("nanliang-502-557", "nanliang", [NBS_PERIOD], 502, 557, "event_nanliang_001", "梁", "梁自502年建立至557年陈霸先受禅；侯景之乱等事件不能使梁的其他区域政权凭空消失。"),
    ("dongwei-534-550", "dongwei", [NBS_PERIOD], 534, 550, "event_dongwei_001", "东魏", "534年北魏分裂后东魏在关东持续存在，至550年高洋受禅。"),
    ("xiwei-535-557", "xiwei", [NBS_PERIOD], 535, 557, "event_xiwei_001", "西魏", "535年西魏建立到557年北周受禅前，关中政权应持续显示。"),
    ("beiqi-550-577", "beiqi", [NBS_PERIOD], 550, 577, "event_beiqi_001", "北齐", "北齐自550年建国到577年为北周所灭，是北方并行政权的连续地图主体。"),
    ("beizhou-557-581", "beizhou", [NBS_PERIOD], 557, 581, "event_beizhou_001", "北周", "北周自557年取代西魏到581年禅让于隋期间持续存在。"),
    ("nanchen-557-589", "nanchen", [NBS_PERIOD], 557, 589, "event_nanchen_001", "陈", "陈自557年建立至589年降隋，是南方最后一个王朝政权，须持续呈现。"),
    ("sui-nbs-581-589", "sui", [NBS_PERIOD], 581, 589, "event_beizhou_006", "隋", "581年隋取代北周后，在南北朝收束阶段的事件地图中应连续显示，直至589年灭陈完成统一。"),
]


SOURCE_ALIASES = {
    "dongjin": {"东晋", "Western Jin"}, "beiwei": {"北魏", "Northern Wei"},
    "liusong": {"刘宋", "Liu Song Dynasty"}, "nanqi": {"南齐", "Southern Qi"},
    "nanliang": {"梁", "南梁", "Liang Dynasty"}, "dongwei": {"东魏", "Eastern Wei"},
    "xiwei": {"西魏", "Western Wei"}, "beiqi": {"北齐", "Northern Qi"},
    "beizhou": {"北周", "Northern Zhou"}, "nanchen": {"陈", "南陈", "Chen Dynasty"},
    "sui": {"隋", "Sui Dynasty"}, "turkic_khaganate": {"突厥汗国", "Turkic Khaganate", "Eastern Göktürks", "Göktürk Khaganate"},
}


def primary_for(event_id: str) -> str:
    if event_id in PRIMARY_OVERRIDES:
        return PRIMARY_OVERRIDES[event_id]
    prefix = event_id.removeprefix("event_").split("_", 1)[0]
    try:
        return PREFIX_PRIMARY[prefix]
    except KeyError as error:
        raise ValueError(f"No NBS primary polity mapping for {event_id}") from error


def frame_for_event(event: dict[str, Any], frames: list[dict[str, Any]]) -> str:
    candidates = [frame["id"] for frame in frames if event["year"] in frame.get("eventYears", [])]
    if len(candidates) != 1:
        raise ValueError(f"{event['id']}: expected exactly one exact-year frame, got {candidates}")
    return candidates[0]


def main() -> None:
    events: list[dict[str, Any]] = load("events_full.json")
    figures: list[dict[str, Any]] = load("figures_full.json")
    polities: list[dict[str, Any]] = load("polities_full.json")
    rulers: list[dict[str, Any]] = load("rulerships_full.json")
    bindings_doc: dict[str, Any] = load("territory_polity_bindings.json")
    presence_doc: dict[str, Any] = load("territorial_presence_periods.json")
    frame_index: dict[str, Any] = load("historical_territories_researched_index.json")

    for polity in SUPPLEMENTAL_POLITIES:
        upsert(polities, polity)

    # Existing NBS ruler terms had been migrated from the legacy emperor table
    # but many deliberately had no figure linkage.  Give every term a canonical
    # figure card without duplicating its authority term or inventing a second
    # ruler record.
    nbs_polity_ids = {
        "dongjin", "beiwei", "liusong", "nanqi", "nanliang", "dongwei", "xiwei", "beiqi", "beizhou", "nanchen", "sui"
    }
    figures_by_id = {row["id"]: row for row in figures}
    for ruler in rulers:
        if ruler.get("polityId") not in nbs_polity_ids or ruler.get("figureId"):
            continue
        figure_id = f"figure_{ruler['id']}"
        upsert(figures, {
            "id": figure_id,
            "dynastyId": "nanbeichao" if ruler["polityId"] != "sui" else "sui",
            "nameZh": ruler["nameZh"], "nameEn": ruler["nameZh"],
            "birthYear": None, "deathYear": None, "domain": "ruler",
            "tags": unique([ruler["titleZh"], *ruler.get("tags", [])]),
            "shortBio": ruler.get("shortDesc") or ruler.get("note") or f"{ruler['titleZh']}。",
            "achievements": ruler.get("achievements", []), "relatedEventIds": [],
        })
        ruler["figureId"] = figure_id
    figures_by_id = {row["id"]: row for row in figures}

    for ruler_id, figure_id, polity_id, name, title, start, end, desc in SUPPLEMENTAL_RULERS:
        if figure_id not in figures_by_id:
            upsert(figures, {
                "id": figure_id, "dynastyId": "nanbeichao", "nameZh": name, "nameEn": name,
                "birthYear": None, "deathYear": None, "domain": "ruler", "tags": [title],
                "shortBio": desc, "achievements": [], "relatedEventIds": [],
            })
        upsert(rulers, {
            "id": ruler_id, "figureId": figure_id, "polityId": polity_id, "authorityType": "leader",
            "nameZh": name, "titleZh": title, "startYear": start, "endYear": end,
            "eraNames": [], "tags": [title], "shortDesc": desc, "achievements": [], "note": "",
        })
    figures_by_id = {row["id"]: row for row in figures}
    rulers_by_id = {row["id"]: row for row in rulers}

    def ruler_at(polity_id: str, year: int) -> dict[str, Any] | None:
        candidates = [
            row for row in rulers
            if row.get("polityId") == polity_id and row.get("startYear", 10**9) <= year <= row.get("endYear", -10**9)
        ]
        return max(candidates, key=lambda row: (row["startYear"], row["endYear"], row["id"])) if candidates else None

    def active_polities(event: dict[str, Any]) -> list[str]:
        year, sequence = event["year"], event.get("sequenceInYear", 0)
        result: list[str] = []
        for _, polity_id, timeline_ids, start, end, _, _, _ in PRESENCE_PERIODS:
            if event.get("timelinePeriodId") in timeline_ids and (year, sequence) >= (start, 0) and (year, sequence) < (end, 0):
                result.append(polity_id)
        return result

    # Materialize canonical source-layer bindings.  Curated transition/revolt
    # overlays already have bindings from the curator; source polygons are
    # resolved here and receive a canonical display name for card/legend parity.
    frame_records = {frame["id"]: frame for frame in frame_index["frames"]}
    binding_rows: list[dict[str, str]] = bindings_doc.setdefault("bindings", [])
    # A removed or superseded curated overlay must never leave a phantom
    # binding behind.  Prune only bindings whose frame exists but whose feature
    # no longer exists in that raw frame; valid bindings from other batches are
    # retained unchanged.
    valid_feature_ids: dict[str, set[str]] = {}
    def feature_ids(frame_id: str) -> set[str]:
        if frame_id not in valid_feature_ids:
            path = FRAME_DIR / Path(frame_records[frame_id]["path"]).name
            collection = json.loads(path.read_text(encoding="utf-8"))
            valid_feature_ids[frame_id] = {
                feature.get("properties", {}).get("id")
                for feature in collection.get("features", [])
                if isinstance(feature, dict) and isinstance(feature.get("properties"), dict)
            }
        return valid_feature_ids[frame_id]
    binding_rows[:] = [
        row for row in binding_rows
        if not (
            isinstance(row, dict)
            and row.get("frameId") in frame_records
            and isinstance(row.get("featureId"), str)
            and row["featureId"] not in feature_ids(row["frameId"])
        )
    ]
    bound_pairs = {(row.get("frameId"), row.get("polityId")) for row in binding_rows if isinstance(row, dict)}
    geo_cache: dict[str, dict[str, Any]] = {}

    def geojson(frame_id: str) -> dict[str, Any]:
        if frame_id not in geo_cache:
            path = FRAME_DIR / Path(frame_records[frame_id]["path"]).name
            geo_cache[frame_id] = json.loads(path.read_text(encoding="utf-8"))
        return geo_cache[frame_id]

    polities_by_id = {row["id"]: row for row in polities}

    def ensure_binding(frame_id: str, polity_id: str) -> None:
        if (frame_id, polity_id) in bound_pairs:
            return
        canonical_name = polities_by_id[polity_id]["nameZh"]
        aliases = SOURCE_ALIASES.get(polity_id, {canonical_name}) | {canonical_name}
        features = geojson(frame_id).get("features", [])
        # First accept a source label exactly matching the canonical card, then
        # a source-name alias.  This avoids 420's Western-Jin source row being
        # mistakenly selected for the separate Eastern-Jin abdication overlay.
        exact = [feature for feature in features if feature.get("properties", {}).get("nameZh") == canonical_name]
        alias_matches = [
            feature for feature in features
            if feature.get("properties", {}).get("nameZh") in aliases
            or feature.get("properties", {}).get("sourceName") in aliases
        ]
        candidates = exact or alias_matches
        if len(candidates) != 1:
            ids = [feature.get("properties", {}).get("id") for feature in candidates]
            raise ValueError(f"{frame_id}/{polity_id}: cannot resolve one source geometry, candidates={ids}")
        props = candidates[0]["properties"]
        props["polityDisplayNameZh"] = canonical_name
        binding_rows.append({"frameId": frame_id, "featureId": props["id"], "polityId": polity_id})
        bound_pairs.add((frame_id, polity_id))

    nbs_events = [event for event in events if event.get("dynastyId") == "nanbeichao"]
    frames = frame_index["frames"]
    for event in nbs_events:
        if event["id"] == "event_beiwei_001":
            event["timelinePeriodId"] = "eastern_jin_sixteen_kingdoms"
        else:
            event["timelinePeriodId"] = NBS_PERIOD
        primary = primary_for(event["id"])
        secondary = EVENT_RELATIONS.get(event["id"], [])
        relation_rows = [relation(primary, "primary", polities_by_id[primary]["nameZh"])]
        relation_rows.extend(relation(polity_id, relation_type, role) for polity_id, relation_type, role in secondary)
        event["primaryPolityId"] = primary
        event["polityRelations"] = relation_rows
        event["involvedPolityIds"] = [row["polityId"] for row in relation_rows]

        # Keep existing non-ruler participants (writers, regents, ministers,
        # generals) but replace authority references with time-valid ruler terms.
        original_people = [
            participant for participant in event.get("participants", [])
            if isinstance(participant, dict) and not participant.get("rulerTermId")
        ]
        authority_people: list[dict[str, str]] = []
        for row in relation_rows:
            if row["relationType"] == "context":
                continue
            ruler = ruler_at(row["polityId"], event["year"])
            if ruler is None:
                raise ValueError(f"{event['id']}: no ruler term active for {row['polityId']} in {event['year']}")
            authority_people.append({
                "figureId": ruler["figureId"], "polityId": row["polityId"],
                "role": row["role"], "rulerTermId": ruler["id"],
            })
        event["participants"] = authority_people + original_people
        event["relatedFigureIds"] = unique(event.get("relatedFigureIds", []) + [row["figureId"] for row in authority_people])

        frame_id = frame_for_event(event, frames)
        represented = unique(active_polities(event) + [row["polityId"] for row in relation_rows])
        for polity_id in represented:
            ensure_binding(frame_id, polity_id)
        focus = [row["polityId"] for row in relation_rows if row["relationType"] != "context"]
        event["mapViews"] = {
            "default": {
                "id": f"{event['id']}-map", "label": f"{event['nameZh']}（{event['year']}）",
                "year": event["year"], "frameId": frame_id,
                "focusPolityIds": unique(focus), "representedPolityIds": represented,
            }
        }

    # Replace this batch's periods atomically while retaining other completed
    # batches, including the Liu Bei continuity phases.
    nbs_presence_ids = {row[0] for row in PRESENCE_PERIODS}
    existing_periods = [row for row in presence_doc.get("periods", []) if row.get("id") not in nbs_presence_ids]
    for period_id, polity_id, timeline_ids, start, end, event_id, label, basis in PRESENCE_PERIODS:
        existing_periods.append({
            "id": period_id, "polityId": polity_id, "timelinePeriodIds": timeline_ids,
            "startYear": start, "startSequenceInYear": 0, "endYear": end, "endSequenceInYear": 0,
            "endInclusive": False, "presenceMode": "continuous-regional-control",
            "representationLabelZh": label, "transitionEventId": event_id, "historicalBasis": basis,
        })
    presence_doc["periods"] = existing_periods

    for frame_id, collection in geo_cache.items():
        save_geojson(FRAME_DIR / Path(frame_records[frame_id]["path"]).name, collection)
    save("events_full.json", events)
    save("figures_full.json", figures)
    save("polities_full.json", polities)
    save("rulerships_full.json", rulers)
    save("territory_polity_bindings.json", bindings_doc)
    save("territorial_presence_periods.json", presence_doc)

    print(f"Completed {len(nbs_events)} Northern and Southern Dynasties events with {len(binding_rows)} total bindings.")


if __name__ == "__main__":
    main()
