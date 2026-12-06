"""Generate static/data/battle_sprites_map.json from PS1 B.BIN (0x75128) and animations.json.

Strictly uses CLI arguments with zero hardcoded local paths so repository hygiene remains clean.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
from typing import Any


B_BIN_BASE_VA = 0x800F1008
B_BIN_CLASS_TABLE_FO = 0x75128
NUM_CLASSES = 152


def build_battle_sprite_map(
    bbin_path: pathlib.Path,
    anims_path: pathlib.Path,
    out_path: pathlib.Path,
) -> dict[str, Any]:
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
    for class_id in range(1, NUM_CLASSES + 1):
        row_fo = B_BIN_CLASS_TABLE_FO + (class_id - 1) * 12
        if row_fo + 12 > len(bbin):
            break
        w0, w1, _w2 = struct.unpack_from("<III", bbin, row_fo)
        cnt0 = w1 & 0xFF

        entries: list[dict[str, Any]] = []
        seen: set[tuple[int, int, str]] = set()
        if B_BIN_BASE_VA <= w0 < B_BIN_BASE_VA + len(bbin):
            fo = w0 - B_BIN_BASE_VA
            for k in range(cnt0):
                if fo + k * 4 + 4 > len(bbin):
                    break
                char_id, weapon_key, bu_w = struct.unpack_from("<BBH", bbin, fo + k * 4)
                bu_num = bu_w & 0x0FFF
                bu_id = f"BU{bu_num:03d}"
                if bu_id not in valid_bus:
                    continue
                sig = (int(char_id), int(weapon_key), bu_id)
                if sig not in seen:
                    seen.add(sig)
                    entries.append(
                        {
                            "charId": int(char_id),
                            "weaponKey": int(weapon_key),
                            "buId": bu_id,
                        }
                    )

        # Fallback to class-{id} variants in animations.json when B.BIN only pointed to <90-frame headers
        if not entries and class_id in groups_by_class:
            for bu_id in groups_by_class[class_id]:
                sig = (0, 0, bu_id)
                if sig not in seen:
                    seen.add(sig)
                    entries.append({"charId": 0, "weaponKey": 0, "buId": bu_id})

        if entries:
            classes_map[str(class_id)] = entries

    payload = {"classes": classes_map}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate battle_sprites_map.json from B.BIN 0x75128")
    parser.add_argument("--bbin", required=True, type=pathlib.Path, help="Path to B.BIN")
    parser.add_argument("--anims", required=True, type=pathlib.Path, help="Path to static/data/animations.json")
    parser.add_argument("--out", required=True, type=pathlib.Path, help="Output JSON path")
    args = parser.parse_args()

    payload = build_battle_sprite_map(args.bbin, args.anims, args.out)
    print(f"Generated {args.out}: {len(payload['classes'])} classes mapped.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
