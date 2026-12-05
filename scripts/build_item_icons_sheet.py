#!/usr/bin/env python3
"""
Pack authentic per-item CLUT-colorized 16x16 PS1 weapon & item icons from
`extracted/base/ui/wintim1f/` into a 256x256 (16x16 grid) transparent WebP
sprite sheet (`static/assets/ui/icons/items_sheet.webp`), and populate exact
`iconIndex` fields in `static/data/items.json` and `static/data/unused.json`.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from PIL import Image


def resolve_item_icon_index(item_id: int) -> int:
    """Resolve the 0-based 16x16 tile index in `items_sheet.webp` for an item ID."""
    if 1 <= item_id <= 174:
        return item_id - 1
    if 175 <= item_id <= 201:
        return 174
    if item_id == 202:
        return 175
    if item_id == 203:
        return 150
    if item_id == 204:
        return 173
    return 174


def _load_strip_tiles(wintim1f_dir: Path, filename: str, clear_black_bg: bool = False) -> list[Image.Image]:
    """Load a 16px-tall horizontal sprite strip and slice it into 16x16 RGBA tiles."""
    path = wintim1f_dir / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing wintim1f icon strip: {path}")
    with Image.open(path) as im:
        rgba = im.convert("RGBA")
        w, h = rgba.size
        if h != 16 or w == 0 or w % 16 != 0:
            raise ValueError(f"Unexpected dimensions for {filename}: {w}x{h} (expected N*16 x 16)")
        if clear_black_bg:
            px = list(rgba.get_flattened_data() if hasattr(rgba, "get_flattened_data") else rgba.getdata())
            rgba.putdata([(0, 0, 0, 0) if p == (0, 0, 0, 255) else p for p in px])
        tiles: list[Image.Image] = []
        for x in range(0, w, 16):
            tiles.append(rgba.crop((x, 0, x + 16, 16)))
        return tiles


def collect_ordered_item_tiles(wintim1f_dir: Path) -> list[Image.Image]:
    """Collect the 176 authentic 16x16 item icons in deterministic 0..175 slot order."""
    tiles: list[Image.Image] = []

    # 1. Swords (0..30 -> #1..#31)
    s1 = _load_strip_tiles(wintim1f_dir, "s1.png")
    s2 = _load_strip_tiles(wintim1f_dir, "s2.png")
    if len(s1) != 13 or len(s2) != 1:
        raise ValueError(f"Unexpected s1/s2 lengths: {len(s1)}, {len(s2)}")
    tiles.extend(s1[:12])        # 0..11 (#1 Slim Sword .. #12 Estoc)
    tiles.append(s2[0])          # 12 (#13 Levin Sword)
    tiles.append(s1[12])         # 13 (#14 Swordbreaker)
    for fn in ("s3.png", "s4.png", "s5.png", "s6.png", "s7.png", "s8.png"):
        tiles.extend(_load_strip_tiles(wintim1f_dir, fn))

    # 2. Lances (31..46 -> #32..#47)
    for fn in ("sp1.png", "sp2.png", "sp3.png", "sp4.png"):
        tiles.extend(_load_strip_tiles(wintim1f_dir, fn))

    # 3. Axes (47..62 -> #48..#63)
    for fn in ("a1.png", "a2.png", "a4.png", "a5.png", "a6.png", "a7.png", "a8.png", "a9.png", "a10.png", "a11.png"):
        tiles.extend(_load_strip_tiles(wintim1f_dir, fn))

    # 4. Bows (63..78 -> #64..#79)
    for i in range(1, 13):
        tiles.extend(_load_strip_tiles(wintim1f_dir, f"b{i}.png"))

    # 5. Magic (79..111 -> #80..#112)
    for i in range(1, 13):
        tiles.extend(_load_strip_tiles(wintim1f_dir, f"m{i}.png"))
    tiles.extend(_load_strip_tiles(wintim1f_dir, "br1.png", clear_black_bg=True))
    tiles.extend(_load_strip_tiles(wintim1f_dir, "br2.png"))

    # 6. Staves (112..127 -> #113..#128)
    for i in range(1, 10):
        tiles.extend(_load_strip_tiles(wintim1f_dir, f"w{i}.png"))

    # 7. Items & Consumables (128..175)
    for i in range(1, 7):
        tiles.extend(_load_strip_tiles(wintim1f_dir, f"ai{i}.png"))
    tiles.extend(_load_strip_tiles(wintim1f_dir, "ai31.png"))  # 137 (#138 *Member Key)
    for i in range(7, 31):
        tiles.extend(_load_strip_tiles(wintim1f_dir, f"ai{i}.png"))
    ai32 = _load_strip_tiles(wintim1f_dir, "ai32.png")
    ai33 = _load_strip_tiles(wintim1f_dir, "ai33.png")
    if len(ai32) != 2 or len(ai33) != 1:
        raise ValueError(f"Unexpected ai32/ai33 lengths: {len(ai32)}, {len(ai33)}")
    tiles.append(ai32[0])        # 173 (#174 *Pegasus Flute)
    tiles.append(ai32[1])        # 174 (#175..#201 Skill Manuals / Scrolls)
    tiles.append(ai33[0])        # 175 (#202 Lan's Mirror)

    if len(tiles) != 176:
        raise ValueError(f"Expected exactly 176 ordered item tiles, got {len(tiles)}")
    return tiles


def build_items_sheet(wintim1f_dir: Path, out_sheet: Path) -> int:
    """Pack the 176 ordered 16x16 tiles into a 256x256 transparent lossless WebP."""
    tiles = collect_ordered_item_tiles(wintim1f_dir)
    sheet = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    for idx, tile in enumerate(tiles):
        x = (idx % 16) * 16
        y = (idx // 16) * 16
        sheet.paste(tile, (x, y))
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, format="WEBP", lossless=True, quality=100)
    return len(tiles)


def update_item_json_indices(items_json: Path, unused_json: Path | None) -> tuple[int, int]:
    """Update `iconIndex` on every entry in `items.json` and `unused.json`."""
    items_data = json.loads(items_json.read_text("utf-8"))
    for it in items_data:
        it["iconIndex"] = resolve_item_icon_index(int(it["id"]))
    items_json.write_text(json.dumps(items_data, ensure_ascii=False, indent=2), "utf-8")

    unused_updated = 0
    if unused_json and unused_json.exists():
        unused_data = json.loads(unused_json.read_text("utf-8"))
        for entry in unused_data.get("items", []):
            if entry.get("category") != "Items":
                continue
            iid = entry.get("itemId")
            if iid is None:
                m = re.match(r"^item:(\d+)$", str(entry.get("id", "")))
                if m:
                    iid = int(m.group(1))
            if iid is not None:
                entry["iconIndex"] = resolve_item_icon_index(int(iid))
                unused_updated += 1
        unused_json.write_text(json.dumps(unused_data, ensure_ascii=False, indent=2), "utf-8")

    return len(items_data), unused_updated


def main() -> None:
    parser = argparse.ArgumentParser(description="Build authentic PS1 items_sheet.webp and update iconIndex JSON fields.")
    parser.add_argument("--wintim1f", type=Path, default=Path("extracted/base/ui/wintim1f"))
    parser.add_argument("--out-sheet", type=Path, default=Path("static/assets/ui/icons/items_sheet.webp"))
    parser.add_argument("--items-json", type=Path, default=Path("static/data/items.json"))
    parser.add_argument("--unused-json", type=Path, default=Path("static/data/unused.json"))
    args = parser.parse_args()

    tile_count = build_items_sheet(args.wintim1f, args.out_sheet)
    items_count, unused_count = update_item_json_indices(args.items_json, args.unused_json)
    print(f"Packed {tile_count} icons into {args.out_sheet}; updated {items_count} items.json entries and {unused_count} unused.json Items.")


if __name__ == "__main__":
    main()
