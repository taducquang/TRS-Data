#!/usr/bin/env python3
"""
Rebuild per-map UDATA rosters in static/data/maps/BM*.json and index.json directly
from extracted/base/, fixing:
  - 9-bit unit.nameId truncation bugs (e.g. Naga Dragon #260 truncated to Arkis #4 on BM27,
    Queen of Salia #266 truncated to Enteh #10 on BM95, Sylphis #263 truncated to Maruj #7 on BM55)
  - Duplicate variant UDATA files (UDATA43 on BM19, UDATA16 on BM103, UDATA25 on BM106, UDATAE41 on BM10)
  - Unspawned cutscene/pool records inside SPAWN_ONLY_UDATAS (UDATAE83, UDATAS01, UDATAE55, UDATAE94, etc.)
  - Shared-scene UDATAS01 scraping on BM73 and BM20
  - Duplicate unique named characters across multiple scenes on the same map (e.g. Richard on BM27)

Also removes stale/unspawned appearances from static/data/characters.json and
re-sorts static/data/regions.json places characterIds by (playable -> boss -> npc).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
EXTRACTED = REPO_ROOT / "extracted" / "base"
DATA_DIR = REPO_ROOT / "static" / "data"
MAPS_DIR = DATA_DIR / "maps"

EXPLICIT_BM_UDATA: dict[str, list[str]] = {
    "BM00": ["UDATA00.DAT"],
    "BM01": ["UDATA01.DAT", "UDATAE01.DAT"],
    "BM02": ["UDATA02.DAT"],
    "BM03": ["UDATA03.DAT"],
    "BM04": ["UDATA04.DAT", "UDATA19.DAT", "UDATAE35.DAT"],
    "BM05": ["UDATA05.DAT"],
    "BM06": ["UDATA06.DAT", "UDATAE37.DAT"],
    "BM07": ["UDATA07.DAT", "UDATAE07.DAT"],
    "BM08": ["UDATA08.DAT", "UDATA28.DAT"],
    "BM90": ["UDATA09.DAT", "UDATAE27.DAT"],
    "BM10": ["UDATA10.DAT", "UDATA17.DAT"],
    "BM61": ["UDATA23.DAT"],
    "BM65": ["UDATA24.DAT", "UDATAE97.DAT"],
    "BM106": ["UDATA53.DAT"],
    "BM55": ["UDATA83.DAT"],
    "BM104": ["UDATA40.DAT"],
    "BM69": ["UDATA36.DAT"],
    "BM11": ["UDATA11.DAT", "UDATAE12.DAT", "UDATAE39.DAT"],
    "BM12": ["UDATA12.DAT", "UDATAE40.DAT"],
    "BM92": ["UDATA20.DAT"],
    "BM25": ["UDATA56.DAT"],
    "BM102": ["UDATA54.DAT", "UDATAS04.DAT", "UDATAE84.DAT"],
    "BM108": ["UDATA59.DAT"],
    "BM103": ["UDATA15.DAT"],
    "BM13": ["UDATA13.DAT", "UDATAE15.DAT"],
    "BM28": ["UDATA37.DAT", "UDATA38.DAT"],
    "BM16": ["UDATA14.DAT", "UDATAS08.DAT"],
    "BM19": ["UDATA42.DAT"],
    "BM112": ["UDATA64.DAT"],
    "BM107": ["UDATA63.DAT", "UDATAS05.DAT"],
    "BM105": ["UDATA67.DAT", "UDATAE04.DAT"],
    "BM76": ["UDATA65.DAT", "UDATAE68.DAT"],
    "BM79": ["UDATA69.DAT"],
    "BM78": ["UDATA71.DAT"],
    "BM30": ["UDATA70.DAT"],
    "BM17": ["UDATA44.DAT"],
    "BM18": ["UDATA45.DAT", "UDATAE55.DAT", "UDATAE67.DAT"],
    "BM29": ["UDATA46.DAT", "UDATAE70.DAT", "UDATAS01.DAT"],
    "BM21": ["UDATA48.DAT"],
    "BM32": ["UDATA72.DAT", "UDATAE94.DAT"],
    "BM31": ["UDATA49.DAT"],
    "BM27": ["UDATA50.DAT", "UDATAS06.DAT", "UDATAE83.DAT", "UDATAE72.DAT"],
}

SHARED_SCENE_OWNER: dict[int, str] = {
    6: "BM02",    # Julia recruitment
    28: "BM10",   # Leonie + Pavlov
    98: "BM08",   # Isura Pirates
    99: "BM08",   # Pirate NPC + Isura Pirates
    108: "BM08",  # Holy Dragon Neuron NPC
    141: "BM16",  # Mercenary reinforcement
    191: "BM17",  # Verna Ally
    193: "BM17",  # Hagar Enemy
    195: "BM18",  # Theodora Enemy
    198: "BM76",  # Gladiator NPCs
    214: "BM65",  # Doruk Enemy
}

# UDATA files whose records are event/cutscene pools rather than full static map deployments
SPAWN_ONLY_UDATAS: set[str] = {
    "UDATAE00.DAT",
    "UDATAE39.DAT",
    "UDATAE55.DAT",
    "UDATAE70.DAT",
    "UDATAE72.DAT",
    "UDATAE83.DAT",
    "UDATAE94.DAT",
    "UDATAS01.DAT",
    "UDATAS06.DAT",
}

# Duplicate/alternate enemy tables or unspawned slots to exclude from character appearances[]
EXCLUDED_APPEARANCE_FILES: set[str] = {
    "UDATA16.DAT",
    "UDATA25.DAT",
    "UDATA43.DAT",
    "UDATAE41.DAT",
}

# Explicit event-only spawns not emitted as SPAWN_UNIT opcodes in BM*.events.json
# Format: (charId, udataFile, faction, spawnNote, x, y)
EXPLICIT_MAP_EXTRA_SPAWNS: dict[str, list[tuple[int, str, str, str, int | None, int | None]]] = {
    "BM02": [
        (10, "UDATAE00.DAT", "player", "Map Start (pg0)", None, None),
        (8, "UDATAE00.DAT", "player", "Map Start (pg0)", None, None),
        (65, "UDATAE00.DAT", "player", "House (23,22) — Visit with Enteh", None, None),
    ],
    "BM27": [
        (20, "UDATAE83.DAT", "npc", "Map Start — Altar Captive (G5)", 11, 8),
        (48, "UDATAE83.DAT", "npc", "Map Start — Altar Captive (G5)", 14, 8),
        (10, "UDATAE83.DAT", "npc", "Map Start — Altar Captive (G5)", 13, 8),
    ],
}

# Verified canonical in-map faction overrides for units whose UDATA/cutscene opcode mislabels alliance
MAP_UNIT_FACTION_OVERRIDES: dict[tuple[str, int], str] = {
    ("BM05", 12): "npc",    # Zieg
    ("BM07", 17): "npc",    # Tom
    ("BM104", 25): "npc",   # Lionheart
    ("BM104", 27): "npc",   # Shirou
    ("BM104", 33): "player", # San
    ("BM104", 34): "player", # Frau
    ("BM11", 47): "npc",    # Sennet
    ("BM11", 48): "npc",    # Neyfa
    ("BM105", 78): "npc",   # Theodora
    ("BM17", 76): "npc",    # Stephanie
    ("BM18", 78): "npc",    # Theodora
    ("BM29", 48): "npc",    # Neyfa
    ("BM27", 127): "npc",   # Katrina
    ("BM27", 129): "npc",   # Richard
    ("BM95", 266): "npc",   # Queen of Salia
}


def rec_char_id(rec: dict[str, Any]) -> int:
    return int((rec.get("unit") or {}).get("nameId") or rec.get("decodedCharId") or 0)


def normalize_placement_groups(map_id: str, groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Assign accurate PS1 MI.BD semantics to placementGroups (0..13)."""
    out: list[dict[str, Any]] = []
    for pg in groups:
        gi = int(pg.get("groupIndex", -1))
        if gi <= 3:
            role = "Ally"
        elif gi == 12:
            role = "PlayerEntry"
        elif gi == 13:
            role = "EscapeExit"
        elif map_id == "BM27" and gi == 5:
            role = "Npc"
        else:
            role = "EnemyOrNpc"
        pg_copy = dict(pg)
        pg_copy["role"] = role
        out.append(pg_copy)
    return out


def main() -> None:
    chars_path = DATA_DIR / "characters.json"
    chars = json.loads(chars_path.read_text("utf-8"))
    char_rg_by_id = {int(c["id"]): c.get("rosterGroup", "common_enemy") for c in chars}

    udata_cache: dict[str, list[dict[str, Any]]] = {}
    for ufile in sorted((EXTRACTED / "data/rosters").glob("UDATA*.json")):
        ud = json.loads(ufile.read_text("utf-8"))
        udata_cache[ud["file"].upper()] = [r for r in ud.get("records", []) if not r.get("isZeroStub")]

    teams_jp = json.loads((EXTRACTED / "data/teams.json").read_text("utf-8"))
    bbin_jp = json.loads((EXTRACTED / "data/bbin_tables.json").read_text("utf-8"))
    bm_dispatch = bbin_jp.get("bmDispatch", {})

    bm_to_udata: dict[str, list[str]] = {
        k: [uf for uf in v if udata_cache.get(uf)] for k, v in EXPLICIT_BM_UDATA.items()
    }
    for t_ent in teams_jp.get("teams", []):
        bm_k = bm_dispatch.get(str(t_ent.get("teamId")))
        uf_e = str(t_ent.get("udataFileName") or "").upper()
        if not bm_k or bm_k in EXPLICIT_BM_UDATA or not uf_e or not udata_cache.get(uf_e):
            continue
        if uf_e in ("UDATA00.DAT", "UDATA01.DAT", "UDATA02.DAT", "UDATA03.DAT", "UDATA06.DAT", "UDATA07.DAT"):
            continue
        if uf_e not in bm_to_udata.setdefault(bm_k, []):
            bm_to_udata[bm_k].append(uf_e)

    for ev_p in sorted((EXTRACTED / "maps").glob("BM*.events.json")):
        bm_k = ev_p.name.split(".")[0]
        if bm_k in EXPLICIT_BM_UDATA:
            continue
        ev_obj = json.loads(ev_p.read_text("utf-8", errors="ignore"))
        for sc_ev in ev_obj.get("scenes", []):
            sc_id_ev = int(sc_ev.get("sceneId") or 0)
            if sc_id_ev in SHARED_SCENE_OWNER and SHARED_SCENE_OWNER[sc_id_ev] != bm_k:
                continue
            for sp_ev in sc_ev.get("spawns", []):
                uf_e = str(sp_ev.get("udataFile") or "").upper()
                if not uf_e or uf_e in (
                    "UDATAE00.DAT", "UDATAE41.DAT", "UDATAD01.DAT",
                    "UDATA45.DAT", "UDATA39.DAT", "UDATAS01.DAT",
                ):
                    continue
                if udata_cache.get(uf_e) and uf_e not in bm_to_udata.setdefault(bm_k, []):
                    bm_to_udata[bm_k].append(uf_e)

    spawned_pool_pairs: set[tuple[str, int]] = set()
    spawned_udata_to_bms: dict[tuple[str, int], str] = {}
    roster_count_by_bm: dict[str, int] = {}
    udata_files_by_bm: dict[str, list[str]] = {}

    for mp_path in sorted(MAPS_DIR.glob("BM*.json")):
        map_id = mp_path.stem
        mp_data = json.loads(mp_path.read_text("utf-8"))
        ev_path = EXTRACTED / "maps" / f"{map_id}.events.json"
        events = json.loads(ev_path.read_text("utf-8")) if ev_path.exists() else {}

        linked_udata = list(bm_to_udata.get(map_id, []))
        spawns: list[dict[str, Any]] = []
        for uf in linked_udata:
            if uf in SPAWN_ONLY_UDATAS:
                continue
            base_faction = "player" if uf in ("UDATA00.DAT", "UDATA01.DAT") else "enemy"
            for rec in udata_cache.get(uf, []):
                cid_r = rec_char_id(rec)
                if cid_r <= 0:
                    continue
                spawns.append(
                    {
                        "udataFile": uf,
                        "index": rec["index"],
                        "charId": cid_r,
                        "classId": rec.get("decodedClassId", 0),
                        "level": rec.get("decodedLevel", 1),
                        "aiByte": rec.get("decodedAiByte", 0),
                        "items": rec.get("decodedItems", []),
                        "faction": base_faction,
                    }
                )

        seen_ev_spawns: set[tuple[str, int, str, int | None, int | None]] = set()
        used_spawn_indices: set[tuple[str, int]] = {(r["udataFile"], int(r["index"])) for r in spawns}
        for sc in events.get("scenes", []):
            sc_id = int(sc.get("sceneId") or 0)
            if sc_id in SHARED_SCENE_OWNER and SHARED_SCENE_OWNER[sc_id] != map_id:
                continue
            for ev_sp in sc.get("spawns", []):
                ev_uf = str(ev_sp.get("udataFile") or "").upper()
                ev_cid = int(ev_sp.get("charId") or 0)
                if not ev_uf or ev_cid <= 0:
                    continue
                f_raw = str(ev_sp.get("factionName") or "Enemy")
                ev_faction = "player" if f_raw == "Ally" else ("npc" if f_raw == "Npc" else "enemy")
                ev_x = ev_sp.get("x")
                ev_y = ev_sp.get("y")
                dedup_k = (ev_uf, ev_cid, ev_faction, ev_x, ev_y)
                if ev_uf != "UDATAE72.DAT" and dedup_k in seen_ev_spawns:
                    continue
                seen_ev_spawns.add(dedup_k)

                matched_slot = next(
                    (
                        r for r in spawns
                        if r["udataFile"] == ev_uf and r["charId"] == ev_cid and "x" not in r
                    ),
                    None,
                )
                if matched_slot is not None:
                    matched_slot["faction"] = ev_faction
                    if ev_x is not None:
                        matched_slot["x"] = ev_x
                    if ev_y is not None:
                        matched_slot["y"] = ev_y
                    matched_slot["spawnNote"] = f"Scene {sc_id}"
                else:
                    pool_recs = udata_cache.get(ev_uf, [])
                    rec_ev = next(
                        (
                            r for r in pool_recs
                            if rec_char_id(r) == ev_cid and (ev_uf, int(r["index"])) not in used_spawn_indices
                        ),
                        None,
                    )
                    if rec_ev is None and ev_cid < 180:
                        rec_ev = next((r for r in pool_recs if rec_char_id(r) == ev_cid), None)
                    if rec_ev is not None:
                        used_spawn_indices.add((ev_uf, int(rec_ev["index"])))
                        spawns.append(
                            {
                                "udataFile": ev_uf,
                                "index": rec_ev["index"],
                                "charId": ev_cid,
                                "classId": rec_ev.get("decodedClassId", 0),
                                "level": rec_ev.get("decodedLevel", 1),
                                "aiByte": rec_ev.get("decodedAiByte", 0),
                                "items": rec_ev.get("decodedItems", []),
                                "faction": ev_faction,
                                **({"x": ev_x} if ev_x is not None else {}),
                                **({"y": ev_y} if ev_y is not None else {}),
                                "spawnNote": f"Scene {sc_id}",
                            }
                        )

        dedup_spawns: list[dict[str, Any]] = []
        seen_named_cids: set[int] = set()
        for sp_row in spawns:
            sp_cid = int(sp_row["charId"])
            if char_rg_by_id.get(sp_cid) in ("playable", "boss", "npc"):
                if sp_cid in seen_named_cids:
                    continue
                seen_named_cids.add(sp_cid)
            if (map_id, sp_cid) in MAP_UNIT_FACTION_OVERRIDES:
                sp_row["faction"] = MAP_UNIT_FACTION_OVERRIDES[(map_id, sp_cid)]
            dedup_spawns.append(sp_row)
            if sp_row["udataFile"] in SPAWN_ONLY_UDATAS:
                spawned_pool_pairs.add((sp_row["udataFile"], sp_cid))
                spawned_udata_to_bms.setdefault((sp_row["udataFile"], sp_cid), map_id)

        for ex_cid, ex_uf, ex_fac, ex_note, ex_x, ex_y in EXPLICIT_MAP_EXTRA_SPAWNS.get(map_id, []):
            if any(int(r["charId"]) == ex_cid for r in dedup_spawns):
                continue
            ex_rec = next((r for r in udata_cache.get(ex_uf, []) if rec_char_id(r) == ex_cid), None)
            if ex_rec is not None:
                dedup_spawns.append(
                    {
                        "udataFile": ex_uf,
                        "index": ex_rec["index"],
                        "charId": ex_cid,
                        "classId": ex_rec.get("decodedClassId", 0),
                        "level": ex_rec.get("decodedLevel", 1),
                        "aiByte": ex_rec.get("decodedAiByte", 0),
                        "items": ex_rec.get("decodedItems", []),
                        "faction": ex_fac,
                        **({"x": ex_x} if ex_x is not None else {}),
                        **({"y": ex_y} if ex_y is not None else {}),
                        "spawnNote": ex_note,
                    }
                )
                if ex_uf in SPAWN_ONLY_UDATAS:
                    spawned_pool_pairs.add((ex_uf, ex_cid))
                    spawned_udata_to_bms.setdefault((ex_uf, ex_cid), map_id)

        mp_data["placementGroups"] = normalize_placement_groups(
            map_id, mp_data.get("placementGroups") or []
        )
        mp_data["udataFiles"] = linked_udata
        mp_data["rosters"] = dedup_spawns
        mp_path.write_text(json.dumps(mp_data, ensure_ascii=False), encoding="utf-8")
        roster_count_by_bm[map_id] = len(dedup_spawns)
        udata_files_by_bm[map_id] = linked_udata

    # Sync maps/index.json
    maps_idx_path = MAPS_DIR / "index.json"
    maps_idx = json.loads(maps_idx_path.read_text("utf-8"))
    for ent in maps_idx:
        mid = ent.get("mapId")
        if mid in roster_count_by_bm:
            ent["rosterCount"] = roster_count_by_bm[mid]
            ent["udataFiles"] = udata_files_by_bm[mid]
    maps_idx_path.write_text(json.dumps(maps_idx, ensure_ascii=False, indent=2), encoding="utf-8")

    # Sync characters.json appearances[] so unspawned pool slots & duplicate variants don't leak into /characters/
    wt = json.loads((DATA_DIR / "walkthrough.json").read_text("utf-8"))
    wt_title_by_map = {
        ch["mapId"]: ch["title"]
        for ch in wt.get("chapters", [])
        if ch.get("mapId") and isinstance(ch.get("title"), dict)
    }
    cleaned_apps = 0
    for ch in chars:
        cid = int(ch["id"])
        new_apps: list[dict[str, Any]] = []
        for ap in ch.get("appearances") or []:
            uf = str(ap.get("file") or "").upper()
            if uf in EXCLUDED_APPEARANCE_FILES:
                cleaned_apps += 1
                continue
            if uf in SPAWN_ONLY_UDATAS and uf != "UDATAE00.DAT" and (uf, cid) not in spawned_pool_pairs:
                cleaned_apps += 1
                continue
            if (uf, cid) in spawned_udata_to_bms and uf != "UDATAE00.DAT":
                true_bm = spawned_udata_to_bms[(uf, cid)]
                ap = dict(ap)
                ap["mapId"] = true_bm
                if true_bm in wt_title_by_map:
                    ap["chapterTitle"] = wt_title_by_map[true_bm]
            new_apps.append(ap)
        # Ensure explicit map extra spawns (e.g. BM27 altar Shamans #10/#20/#48) have their map appearance
        for ex_bm, ex_rows in EXPLICIT_MAP_EXTRA_SPAWNS.items():
            for ex_cid, ex_uf, _ex_fac, _ex_note, _ex_x, _ex_y in ex_rows:
                if ex_cid != cid or ex_uf == "UDATAE00.DAT":
                    continue
                if not any(a.get("mapId") == ex_bm and str(a.get("file") or "").upper() == ex_uf for a in new_apps):
                    ex_rec = next((r for r in udata_cache.get(ex_uf, []) if rec_char_id(r) == ex_cid), None)
                    if ex_rec is not None:
                        new_app: dict[str, Any] = {
                            "file": ex_uf,
                            "mapId": ex_bm,
                        }
                        if ex_bm in wt_title_by_map:
                            new_app["chapterTitle"] = wt_title_by_map[ex_bm]
                        new_app.update(
                            {
                                "index": ex_rec["index"],
                                "level": ex_rec.get("decodedLevel", 1),
                                "classId": ex_rec.get("decodedClassId", 0),
                                "aiByte": ex_rec.get("decodedAiByte", 0),
                                "items": ex_rec.get("decodedItems", []),
                            }
                        )
                        new_apps.insert(0, new_app)
        ch["appearances"] = new_apps
    chars_path.write_text(json.dumps(chars, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Re-sort regions.json places characterIds stably by (playable -> boss -> npc)
    roster_rank = {"playable": 0, "boss": 1, "npc": 2}
    reg_path = DATA_DIR / "regions.json"
    reg_data = json.loads(reg_path.read_text("utf-8"))
    for reg in reg_data.get("regions", []):
        for pl in reg.get("places", []):
            pcids = pl.get("characterIds") or []
            if pcids:
                pl["characterIds"] = sorted(
                    pcids,
                    key=lambda x: roster_rank.get(char_rg_by_id.get(int(x), "npc"), 2),
                )
    reg_path.write_text(json.dumps(reg_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"Synced {len(roster_count_by_bm)} maps; removed {cleaned_apps} unspawned/duplicate character appearance entries; "
        f"re-sorted regions.json characterIds."
    )


if __name__ == "__main__":
    main()
