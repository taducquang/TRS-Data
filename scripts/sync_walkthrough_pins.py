#!/usr/bin/env python3
"""
Populate ROM-verified (mapX, mapY) coordinates on bosses[] and recruits[]
entries in static/data/walkthrough.json when that unit appears on the chapter map.

If a boss or recruit does not actually deploy/spawn onto that map (e.g., pre-map/
post-map joins or off-map units), mapX/mapY are omitted so no misleading pin is shown.

Idempotent & repo-relative: safe to re-run at any time.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "static" / "data"
WT_PATH = DATA_DIR / "walkthrough.json"
MAPS_DIR = DATA_DIR / "maps"

# Verified documented house/script spawn or throne coordinates for units whose
# map placement is governed by house visit / reinforcement / phase-2 event scripts.
VERIFIED_MAP_COORDS: dict[tuple[str, int], tuple[int, int]] = {
    ("BM02", 8): (20, 2),     # Bartz — Auto-deploys at NE pg0 Ally slot 8 (Scene 6)
    ("BM02", 10): (21, 2),    # Enteh — Auto-deploys at NE pg0 Ally slot 7 (Scene 6)
    ("BM02", 65): (23, 22),   # Plum — Visit House (23,22) with Enteh
    ("BM04", 74): (2, 2),     # Raquel — Visit NW House (2,2)
    ("BM05", 7): (12, 4),     # Maruj — NPC spawns at (12,4) toward Enteh
    ("BM08", 20): (8, 19),    # Katri — Starts at pg0 Ally slot 0 (Scene 22)
    ("BM08", 29): (7, 19),    # Xeno — Starts at pg0 Ally slot 1 (Scene 22)
    ("BM08", 53): (6, 17),    # Juni — Starts at pg0 Ally slot 2
    ("BM90", 13): (20, 13),   # Narcus — Spawns/recruited at (20,13)
    ("BM10", 24): (10, 16),   # Billford — Moves to (10,16) in Scene 26 (UDATA17.DAT)
    ("BM10", 41): (11, 16),   # Sharon — Moves to (11,16) in Scene 26 (UDATA17.DAT)
    ("BM104", 75): (8, 15),   # Lyria — Brahd Church/House event spawn at (8,15)
    ("BM61", 84): (2, 1),     # Samson — Starts near (2,1) in Taurus Caves
    ("BM61", 72): (2, 3),     # Alicia — Starts beside Samson at (2,3)
    ("BM11", 25): (23, 4),    # Lionheart — Green NPC pg6 slot 0 (Scene 31)
    ("BM11", 27): (24, 5),    # Shirou — Green NPC pg6 slot 1
    ("BM65", 85): (7, 9),     # Attrom — Starting vanguard position (7,9)
    ("BM28", 169): (24, 2),   # Zepp — Guards North Castle (24,2)
    ("BM28", 170): (22, 21),  # Simon — Condor Commander guarding South Castle (22,21)
    ("BM28", 174): (22, 22),  # Mark — Condor Squad spawn (22,22)
    ("BM28", 31): (7, 22),    # Letena — House (7,22)
    ("BM28", 70): (7, 22),    # Rebecca — House (7,22)
    ("BM16", 36): (7, 6),     # Lina — Visit House (7,6) with Arkis/Kreiss
    ("BM29", 251): (18, 2),   # Rachis — Phase 2 Wind Dragon spawn at (18,2)
}

# Coordinates that appear as (0,0) dummy placeholders in a few cutscene event spawns
CUTSCENE_ZERO_SPAWN_MAPS = {"BM01", "BM06", "BM08", "BM29"}


def resolve_unit_xy(
    map_id: str,
    char_id: int,
    map_data: dict[str, Any],
) -> tuple[int, int] | None:
    tx = int(map_data.get("tilesX") or 0)
    ty = int(map_data.get("tilesY") or 0)

    def in_bounds(x: int, y: int) -> bool:
        return 0 <= x < tx and 0 <= y < ty

    # 1. Explicit verified map/house script override
    if (map_id, char_id) in VERIFIED_MAP_COORDS:
        ox, oy = VERIFIED_MAP_COORDS[(map_id, char_id)]
        return (ox, oy) if in_bounds(ox, oy) else None

    rosters = map_data.get("rosters") or []
    hits = [r for r in rosters if r.get("charId") == char_id]

    # 2. Explicit event_spawn x,y on map roster
    for r in hits:
        rx, ry = r.get("x"), r.get("y")
        if rx is not None and ry is not None:
            ix, iy = int(rx), int(ry)
            if ix == 0 and iy == 0 and map_id in CUTSCENE_ZERO_SPAWN_MAPS:
                continue
            if in_bounds(ix, iy):
                return (ix, iy)

    # 3. Primary UDATA placementGroups exact slot match (or single Seize spot for index 0 boss)
    ufiles = map_data.get("udataFiles") or []
    pgs = {
        int(g["groupIndex"]): {int(s["slotIndex"]): (int(s["x"]), int(s["y"])) for s in g.get("slots", [])}
        for g in (map_data.get("placementGroups") or [])
    }
    seize_spots = [
        (int(s["x"]), int(s["y"]))
        for s in (map_data.get("interactiveSpots") or [])
        if s.get("kind") == "Seize" and s.get("x") is not None and s.get("y") is not None
    ]

    for r in hits:
        fac = r.get("faction", "enemy")
        r_idx = int(r.get("index", -1))
        if ufiles and r.get("udataFile") == ufiles[0]:
            grp = 0 if fac == "player" else 4
            if r_idx in pgs.get(grp, {}):
                px, py = pgs[grp][r_idx]
                if in_bounds(px, py):
                    return (px, py)
            if fac == "enemy" and r_idx == 0 and len(seize_spots) == 1:
                sx, sy = seize_spots[0]
                if in_bounds(sx, sy):
                    return (sx, sy)

    return None


def main() -> None:
    wt = json.loads(WT_PATH.read_text("utf-8"))
    map_cache: dict[str, dict[str, Any]] = {}

    boss_pins = 0
    boss_total = 0
    rec_pins = 0
    rec_total = 0

    for ch in wt.get("chapters", []):
        mid = ch.get("mapId")
        mdata: dict[str, Any] | None = None
        if mid and mid != "BM00":
            if mid not in map_cache:
                mp = MAPS_DIR / f"{mid}.json"
                if mp.exists():
                    map_cache[mid] = json.loads(mp.read_text("utf-8"))
            mdata = map_cache.get(mid)

        for boss in ch.get("bosses") or []:
            boss.pop("mapX", None)
            boss.pop("mapY", None)
            boss_total += 1
            cid = boss.get("charId")
            if mid and mdata and cid:
                xy = resolve_unit_xy(mid, int(cid), mdata)
                if xy is not None:
                    boss["mapX"], boss["mapY"] = xy
                    boss_pins += 1

        for rec in ch.get("recruits") or []:
            rec.pop("mapX", None)
            rec.pop("mapY", None)
            if rec.get("isNewRecruit") is False:
                continue
            rec_total += 1
            cid = rec.get("charId")
            if mid and mdata and cid:
                xy = resolve_unit_xy(mid, int(cid), mdata)
                if xy is not None:
                    rec["mapX"], rec["mapY"] = xy
                    rec_pins += 1

    WT_PATH.write_text(json.dumps(wt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced walkthrough map pins: bosses={boss_pins}/{boss_total}, newRecruits={rec_pins}/{rec_total}")


if __name__ == "__main__":
    main()
