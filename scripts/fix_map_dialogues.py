#!/usr/bin/env python3
"""
Fix map-level `dialogueFileId` and spot-level `dialogueFileId` / `verifiedSceneId` /
`verifiedSceneIds` / `shopId` across `static/data/maps/BM*.json` and `static/data/maps/index.json`
using ROM ground truth from `extracted/base/maps/*.events.json` and global
`messageId // 10` / `messageId % 10` indexing.
"""

from __future__ import annotations

import argparse
import json
import pathlib
from typing import Any

# Authoritative story/special map -> primary MB1 dialogue file mapping
MAP_PRIMARY_DIALOGUE: dict[str, str] = {
    "BM00": "MB1_MB0",
    "BM01": "MB1_MB1",
    "BM02": "MB1_MB2",
    "BM03": "MB1_MB3",
    "BM04": "MB1_MB4",
    "BM05": "MB1_MB5",
    "BM06": "MB1_MB6",
    "BM07": "MB1_MB7",
    "BM08": "MB1_MB8",
    "BM90": "MB1_MB15",
    "BM10": "MB1_MB9",
    "BM61": "MB1_MB100",
    "BM65": "MB1_MB102",
    "BM106": "MB1_MB106",
    "BM55": "MB1_MB136",
    "BM73": "MB1_MB103",
    "BM104": "MB1_MB137",
    "BM69": "MB1_MB101",
    "BM11": "MB1_MB10",
    "BM12": "MB1_MB12",
    "BM92": "MB1_MB30",
    "BM25": "MB1_MB112",
    "BM102": "MB1_MB113",
    "BM108": "MB1_MB141",
    "BM103": "MB1_MB122",
    "BM13": "MB1_MB34",
    "BM28": "MB1_MB36",
    "BM16": "MB1_MB39",
    "BM19": "MB1_MB42",
    "BM112": "MB1_MB123",
    "BM107": "MB1_MB123",
    "BM105": "MB1_MB145",
    "BM76": "MB1_MB124",
    "BM79": "MB1_MB130",
    "BM78": "MB1_MB131",
    "BM30": "MB1_MB132",
    "BM17": "MB1_MB44",
    "BM18": "MB1_MB46",
    "BM29": "MB1_MB50",
    "BM21": "MB1_MB54",
    "BM32": "MB1_MB133",
    "BM31": "MB1_MB55",
    "BM27": "MB1_MB56",
}

# Scenes whose bytecode ID appears in multiple BM*.events.json files -> canonical owner map
SHARED_SCENE_OWNER: dict[int, str] = {
    6: "BM02",
    28: "BM10",
    98: "BM08",
    99: "BM08",
    108: "BM08",
    141: "BM16",
    191: "BM17",
    193: "BM17",
    195: "BM18",
    198: "BM76",
    214: "BM65",
}

# Explicit house-based Secret Shop IDs
EXPLICIT_SPOT_SHOPS: dict[tuple[str, int, int], int] = {
    ("BM90", 4, 2): 24,
    ("BM28", 2, 21): 64,
    ("BM16", 19, 6): 67,
}

# Explicitly ROM-verified House / Event dialogue scenes: (mapId, x, y) -> (dialogueFileId, [recordIds])
VERIFIED_HOUSE_DIALOGUES: dict[tuple[str, int, int], tuple[str, list[int]]] = {
    # BM01 (Map 1)
    ("BM01", 20, 7): ("MB1_MB1", [0]),
    ("BM01", 16, 7): ("MB1_MB1", [1, 11]),
    ("BM01", 19, 7): ("MB1_MB1", [2]),
    ("BM01", 17, 5): ("MB1_MB1", [3]),
    ("BM01", 17, 7): ("MB1_MB1", [5]),
    ("BM01", 19, 5): ("MB1_MB1", [6]),
    ("BM01", 16, 5): ("MB1_MB1", [7]),
    ("BM01", 16, 10): ("MB1_MB1", [8]),
    # BM02 (Map 2)
    ("BM02", 24, 20): ("MB1_MB2", [0]),
    ("BM02", 23, 22): ("MB1_MB2", [4]),
    ("BM02", 24, 22): ("MB1_MB2", [5]),
    # BM03 (Map 3)
    ("BM03", 19, 5): ("MB1_MB3", [0]),
    ("BM03", 19, 7): ("MB1_MB3", [1]),
    ("BM03", 17, 7): ("MB1_MB3", [2]),
    ("BM03", 16, 7): ("MB1_MB3", [3]),
    ("BM03", 17, 5): ("MB1_MB3", [4]),
    ("BM03", 16, 5): ("MB1_MB3", [6]),
    # BM04 (Map 4)
    ("BM04", 2, 2): ("MB1_MB4", [5]),
    # BM90 (Map 9)
    ("BM90", 4, 2): ("MB1_MB15", [7, 8]),
    # BM55 (Map 14 — Plum Dancer rescue)
    ("BM55", 8, 8): ("MB1_MB136", [1, 2, 3, 4]),
    # BM11 (Map 17 — Selba Plains Fighter training ground)
    ("BM11", 17, 22): ("MB1_MB10", [6, 11]),
    # BM12 (Map 18 — Black Forest Fighter training ground)
    ("BM12", 13, 16): ("MB1_MB17", [11, 12, 13]),
    # BM28 (Map 25 — Secret shop, Frontier Fighter, Letena / Rebecca house)
    ("BM28", 2, 21): ("MB1_MB37", [1]),
    ("BM28", 4, 21): ("MB1_MB37", [2, 12, 13]),
    ("BM28", 7, 22): ("MB1_MB37", [8, 5]),
    # BM76 (Map 30 — 9 Skill Dojos in MB1_MB129)
    ("BM76", 10, 4): ("MB1_MB129", [28, 65574]),   # Rising Dragon
    ("BM76", 17, 4): ("MB1_MB129", [27, 37]),      # Continue
    ("BM76", 13, 9): ("MB1_MB129", [20, 30]),      # Earth Saint
    ("BM76", 20, 12): ("MB1_MB129", [26, 36]),     # Life or Death
    ("BM76", 10, 17): ("MB1_MB129", [23, 33]),     # Geomancy
    ("BM76", 12, 17): ("MB1_MB129", [22, 32]),     # Heaven Saint
    ("BM76", 10, 20): ("MB1_MB129", [24, 34]),     # Blazing Wind
    ("BM76", 12, 20): ("MB1_MB129", [25, 35]),     # Gale
    ("BM76", 16, 20): ("MB1_MB129", [21, 31]),     # Dragon Saint
    # BM18 (Map 35 — Arena Fighter Gladiator Barracks)
    ("BM18", 2, 9): ("MB1_MB46", [9, 12, 13]),
}

NO_DIALOGUE_KINDS = {"Chest", "Door", "WeaponShop", "ItemShop", "SecretShop", "Arena", "GuildShop", "Storage", "Armory", "Vendor"}


def load_dialogue_records(dlg_files_dir: pathlib.Path) -> dict[str, set[int]]:
    out: dict[str, set[int]] = {}
    for p in dlg_files_dir.glob("*.json"):
        data = json.loads(p.read_text("utf-8"))
        fid = data.get("id") or p.stem
        out[fid] = {
            int(e["recordId"])
            for e in data.get("entries", [])
            if not e.get("isMetadata") and e.get("recordId") is not None
        }
    return out


def resolve_record_id(valid_ids: set[int], rnum: int) -> int | None:
    if rnum in valid_ids:
        return rnum
    if (rnum + 65536) in valid_ids:
        return rnum + 65536
    return None


def resolve_map_primary_dialogue(
    map_id: str,
    ev_data: dict[str, Any],
    dlg_records: dict[str, set[int]],
) -> str | None:
    if map_id in MAP_PRIMARY_DIALOGUE:
        fid = MAP_PRIMARY_DIALOGUE[map_id]
        if fid in dlg_records:
            return fid

    sc_by_id = {int(sc["sceneId"]): sc for sc in ev_data.get("scenes", []) if sc.get("sceneId") is not None}
    turn_events = sorted(
        ev_data.get("turnEvents", []),
        key=lambda te: (int(te.get("turn") or 0), int(te.get("eventId") or 0)),
    )
    for te in turn_events:
        sid = te.get("sceneId")
        if sid is None or int(sid) not in sc_by_id:
            continue
        if int(sid) in SHARED_SCENE_OWNER and SHARED_SCENE_OWNER[int(sid)] != map_id:
            continue
        for dl in sc_by_id[int(sid)].get("dialogues") or []:
            mid = dl.get("messageId")
            if isinstance(mid, int) and mid >= 0:
                cand = f"MB1_MB{mid // 10}"
                if cand in dlg_records:
                    return cand
    return None


def fix_spot(
    sp: dict[str, Any],
    map_id: str,
    sc_by_id: dict[int, dict[str, Any]],
    dlg_records: dict[str, set[int]],
) -> dict[str, Any]:
    out = dict(sp)
    out.pop("dialogueFileId", None)
    out.pop("verifiedSceneId", None)
    out.pop("verifiedSceneIds", None)

    sx = int(out.get("x") or 0)
    sy = int(out.get("y") or 0)
    kind = str(out.get("kind") or "")
    ev_type = int(out.get("eventType") or 0)

    if (map_id, sx, sy) in EXPLICIT_SPOT_SHOPS:
        out["shopId"] = EXPLICIT_SPOT_SHOPS[(map_id, sx, sy)]

    if kind in NO_DIALOGUE_KINDS:
        return out

    if (map_id, sx, sy) in VERIFIED_HOUSE_DIALOGUES:
        fid, rids = VERIFIED_HOUSE_DIALOGUES[(map_id, sx, sy)]
        valid = dlg_records.get(fid, set())
        matched = [r for r in rids if r in valid]
        if matched:
            out["dialogueFileId"] = fid
            out["verifiedSceneId"] = matched[0]
            out["verifiedSceneIds"] = matched
            return out

    if ev_type == 3:
        sc_raw = int(out.get("eventSceneId") or out.get("sceneId") or 0)
        if sc_raw > 0 and sc_raw in sc_by_id:
            if sc_raw not in SHARED_SCENE_OWNER or SHARED_SCENE_OWNER[sc_raw] == map_id:
                dlgs = sc_by_id[sc_raw].get("dialogues") or []
                target_fid: str | None = None
                matched_rids: list[int] = []
                for dl in dlgs:
                    mid = dl.get("messageId")
                    if not isinstance(mid, int) or mid < 0:
                        continue
                    fid = f"MB1_MB{mid // 10}"
                    valid = dlg_records.get(fid)
                    if not valid:
                        continue
                    resolved = resolve_record_id(valid, mid % 10)
                    if resolved is None:
                        continue
                    if target_fid is None:
                        target_fid = fid
                    if fid == target_fid and resolved not in matched_rids:
                        matched_rids.append(resolved)
                if target_fid and matched_rids:
                    out["dialogueFileId"] = target_fid
                    out["verifiedSceneId"] = matched_rids[0]
                    out["verifiedSceneIds"] = matched_rids
                    return out

    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Fix map and spot dialogue links using ROM ground truth.")
    ap.add_argument("--extracted", default="extracted/base", help="Path to extracted/base")
    ap.add_argument("--data", default="static/data", help="Path to static/data")
    args = ap.parse_args()

    extracted = pathlib.Path(args.extracted)
    data_dir = pathlib.Path(args.data)
    maps_dir = data_dir / "maps"
    dlg_records = load_dialogue_records(data_dir / "dialogues" / "files")

    idx_path = maps_dir / "index.json"
    map_index = json.loads(idx_path.read_text("utf-8"))
    dlg_by_map: dict[str, str | None] = {}

    updated_maps = 0
    verified_spots_total = 0

    for mp_path in sorted(maps_dir.glob("BM*.json")):
        mp = json.loads(mp_path.read_text("utf-8"))
        map_id = mp["mapId"]
        ev_path = extracted / "maps" / f"{map_id}.events.json"
        ev_data = json.loads(ev_path.read_text("utf-8")) if ev_path.exists() else {}
        sc_by_id = {
            int(sc["sceneId"]): sc
            for sc in ev_data.get("scenes", [])
            if sc.get("sceneId") is not None
        }

        primary_dlg = resolve_map_primary_dialogue(map_id, ev_data, dlg_records)
        mp["dialogueFileId"] = primary_dlg
        dlg_by_map[map_id] = primary_dlg

        mp["interactiveSpots"] = [
            fix_spot(sp, map_id, sc_by_id, dlg_records)
            for sp in mp.get("interactiveSpots", [])
        ]
        mp["spotEvents"] = [
            fix_spot(se, map_id, sc_by_id, dlg_records)
            for se in mp.get("spotEvents", [])
        ]

        verified_spots_total += sum(
            1 for sp in mp["interactiveSpots"] if sp.get("verifiedSceneId") is not None
        )
        mp_path.write_text(json.dumps(mp, ensure_ascii=False), "utf-8")
        updated_maps += 1

    for entry in map_index:
        mid = entry.get("mapId")
        if mid in dlg_by_map:
            entry["dialogueFileId"] = dlg_by_map[mid]

    idx_path.write_text(json.dumps(map_index, ensure_ascii=False, indent=2), "utf-8")
    print(f"Updated {updated_maps} maps ({verified_spots_total} verified interactive spots) and maps/index.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
