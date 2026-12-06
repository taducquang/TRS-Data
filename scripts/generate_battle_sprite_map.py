"""Generate static/data/battle_sprites_map.json and static/data/battle_palettes.json from PS1 B.BIN (0x75114).

Strictly uses CLI arguments with zero hardcoded local paths so repository hygiene remains clean.
"""

from __future__ import annotations

import argparse
import base64
import json
import pathlib
import struct
from typing import Any

from extract_trilingual_data import PsxIsoReader, parse_ar_archive


B_BIN_BASE_VA = 0x800F1008
B_BIN_CLASS_TABLE_FO = 0x75114  # D_8016611C - 0x800F1008
NUM_CLASSES = 152
PALETTE_COLOR_COUNT = 208  # 0xD0 colors loaded per UPAL by b_func_8014DDA8


def _parse_tim_clut256(data: bytes) -> list[int]:
    if len(data) < 20 or struct.unpack_from("<I", data, 0)[0] != 0x10:
        return []
    flags = struct.unpack_from("<I", data, 4)[0]
    if not (flags & 8):
        return []
    w, h = struct.unpack_from("<HH", data, 16)
    cnt = min(PALETTE_COLOR_COUNT, w * h)
    return list(struct.unpack_from(f"<{cnt}H", data, 20))


def _encode_u16_b64(vals: list[int]) -> str:
    padded = (vals[:PALETTE_COLOR_COUNT] + [0] * PALETTE_COLOR_COUNT)[:PALETTE_COLOR_COUNT]
    raw = struct.pack(f"<{PALETTE_COLOR_COUNT}H", *padded)
    return base64.b64encode(raw).decode("ascii")


def build_battle_sprite_map(
    bbin_path: pathlib.Path,
    anims_path: pathlib.Path,
    out_path: pathlib.Path,
) -> tuple[dict[str, Any], set[int], set[str]]:
    bbin = bbin_path.read_bytes()
    anims = json.loads(anims_path.read_text(encoding="utf-8"))

    valid_bus: set[str] = {b["id"] for b in anims.get("battle", []) if b.get("id")}
    groups_by_class: dict[int, list[str]] = {}
    for g in anims.get("battleGroups", []):
        cid = g.get("classId")
        if cid is not None:
            groups_by_class.setdefault(int(cid), []).extend(
                v for v in (g.get("variants") or []) if v in valid_bus
            )

    classes_map: dict[str, list[dict[str, Any]]] = {}
    palettes_map: dict[str, list[dict[str, int]]] = {}
    used_upals: set[int] = set()
    bus_needing_clut: set[str] = set()

    for class_id in range(1, NUM_CLASSES + 1):
        row_fo = B_BIN_CLASS_TABLE_FO + class_id * 12
        if row_fo + 12 > len(bbin):
            break
        w0, pal_ptr, bu_ptr = struct.unpack_from("<III", bbin, row_fo)
        bu_cnt = w0 & 0xFF
        pal_bytes = (w0 >> 8) & 0xFF

        pal_entries: list[dict[str, int]] = []
        seen_pal: set[tuple[int, int]] = set()
        if B_BIN_BASE_VA <= pal_ptr < B_BIN_BASE_VA + len(bbin) and pal_bytes >= 2:
            pfo = pal_ptr - B_BIN_BASE_VA
            for k in range(0, pal_bytes, 2):
                if pfo + k + 2 > len(bbin):
                    break
                p_cid, upal_id = struct.unpack_from("<BB", bbin, pfo + k)
                if upal_id > 0 and (p_cid, upal_id) not in seen_pal:
                    seen_pal.add((int(p_cid), int(upal_id)))
                    pal_entries.append({"charId": int(p_cid), "upalId": int(upal_id)})
                    used_upals.add(int(upal_id))
        if pal_entries:
            palettes_map[str(class_id)] = pal_entries

        entries: list[dict[str, Any]] = []
        seen: set[tuple[int, int, int, str]] = set()
        if B_BIN_BASE_VA <= bu_ptr < B_BIN_BASE_VA + len(bbin):
            fo = bu_ptr - B_BIN_BASE_VA
            for k in range(bu_cnt):
                if fo + k * 4 + 4 > len(bbin):
                    break
                char_id, weapon_key, bu_w = struct.unpack_from("<BBH", bbin, fo + k * 4)
                gender = (bu_w >> 12) & 0x3
                bu_num = bu_w & 0x0FFF
                bu_id = f"BU{bu_num:03d}"
                if bu_id not in valid_bus:
                    continue
                sig = (int(char_id), int(weapon_key), int(gender), bu_id)
                if sig not in seen:
                    seen.add(sig)
                    entries.append(
                        {
                            "charId": int(char_id),
                            "weaponKey": int(weapon_key),
                            "gender": int(gender),
                            "buId": bu_id,
                        }
                    )
                    if pal_entries:
                        bus_needing_clut.add(bu_id)

        # Fallback to class-{id} variants in animations.json when B.BIN points to <90-frame headers
        if not entries and class_id in groups_by_class:
            for bu_id in groups_by_class[class_id]:
                sig = (0, 0, 2, bu_id)
                if sig not in seen:
                    seen.add(sig)
                    entries.append({"charId": 0, "weaponKey": 0, "gender": 2, "buId": bu_id})
                    if pal_entries:
                        bus_needing_clut.add(bu_id)

        if entries:
            classes_map[str(class_id)] = entries

    payload = {"classes": classes_map, "palettes": palettes_map}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload, used_upals, bus_needing_clut


def build_battle_palettes(
    jp_rom_path: pathlib.Path,
    palettes_dir: pathlib.Path,
    used_upals: set[int],
    bus_needing_clut: set[str],
    out_palettes_path: pathlib.Path,
) -> dict[str, Any]:
    upals_b64: dict[str, str] = {}
    for uid in sorted(used_upals):
        pj = palettes_dir / f"UPAL{uid:03d}.json"
        if pj.exists():
            d = json.loads(pj.read_text(encoding="utf-8"))
            cols = [int(c["rawAbgr1555"]) for c in d.get("colors", [])[:PALETTE_COLOR_COUNT]]
            upals_b64[str(uid)] = _encode_u16_b64(cols)

    bu_cluts_b64: dict[str, str] = {}
    iso = PsxIsoReader.open(jp_rom_path)
    try:
        for bu_id in sorted(bus_needing_clut):
            clut: list[int] = []
            for d_name, ext in (("BU2", "AR"), ("BU1", "ARS"), ("BU3", "ART")):
                raw = iso.read_file(f"/{d_name}/{bu_id}.{ext}")
                if not raw:
                    continue
                ar = parse_ar_archive(raw)
                for k in ("CLUT.TIM", "p.tim", "P.TIM"):
                    if k in ar:
                        clut = _parse_tim_clut256(ar[k])
                        if clut:
                            break
                if clut:
                    break
            if clut:
                bu_cluts_b64[bu_id] = _encode_u16_b64(clut)
    finally:
        iso.close()

    pal_payload = {"colorCount": PALETTE_COLOR_COUNT, "upals": upals_b64, "buCluts": bu_cluts_b64}
    out_palettes_path.parent.mkdir(parents=True, exist_ok=True)
    out_palettes_path.write_text(json.dumps(pal_payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    return pal_payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate battle_sprites_map.json and battle_palettes.json from B.BIN 0x75114")
    parser.add_argument("--bbin", required=True, type=pathlib.Path, help="Path to B.BIN")
    parser.add_argument("--anims", required=True, type=pathlib.Path, help="Path to static/data/animations.json")
    parser.add_argument("--out", required=True, type=pathlib.Path, help="Output sprite map JSON path")
    parser.add_argument("--jp-rom", type=pathlib.Path, help="Optional path to JP ROM zip/bin for BU CLUT extraction")
    parser.add_argument("--palettes-dir", type=pathlib.Path, help="Optional path to extracted/base/data/palettes")
    parser.add_argument("--out-palettes", type=pathlib.Path, help="Optional output battle_palettes.json path")
    args = parser.parse_args()

    payload, used_upals, bus_needing_clut = build_battle_sprite_map(args.bbin, args.anims, args.out)
    print(f"Generated {args.out}: {len(payload['classes'])} classes, {len(payload['palettes'])} palette tables.")

    if args.jp_rom and args.palettes_dir and args.out_palettes:
        pal_payload = build_battle_palettes(args.jp_rom, args.palettes_dir, used_upals, bus_needing_clut, args.out_palettes)
        print(
            f"Generated {args.out_palettes}: {len(pal_payload['upals'])} UPALs, "
            f"{len(pal_payload['buCluts'])} BU CLUTs."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
