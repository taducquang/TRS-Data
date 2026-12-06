#!/usr/bin/env python3
"""Sync PS1 battle animation scripts/BSET, 256-color BU CLUTs + WPNPALs, and terrain/skill battle BGs.

Reads directly from the clean JP PS1 disc image via CLI flags (no hardcoded local paths).
"""

from __future__ import annotations

import argparse
import base64
import json
import pathlib
import re
import struct
from typing import Any

from PIL import Image

from extract_trilingual_data import PsxIsoReader, parse_ar_archive

WPNPAL_RANGES = [(1, 46), (48, 62), (64, 78), (113, 114)]
GLOW_WEAPON_IDS = [28, 27, 29, 30, 20, 21, 22, 23, 45, 46, 40, 68, 57, 61]
CORRUPTED_EP_BGS = [f"BG{n:02d}" for n in range(10, 24)] + ["BG40", "BG41"]
CHUNK_RE = re.compile(r"^T(\d{2})(\d{2})\.TIM$", re.IGNORECASE)

ACTION_MAP = {
    "M0_0": "idle",
    "M0_1": "move",
    "M0_2": "dash",
    "M0_3": "jump",
    "M0_4": "dodge",
    "M0_5": "guard",
    "M0_6": "standby",
    "M0_7": "return",
    "M0_8": "ready",
    "M0_9": "special_stance",
    "M0_10": "fly",
    "M1_0": "attack",
    "M1_1": "crit_or_alt_attack",
    "M1_8": "special_attack",
}


def _abgr1555_to_rgba(c15: int, transparent_zero: bool) -> tuple[int, int, int, int]:
    if transparent_zero and c15 == 0:
        return (0, 0, 0, 0)
    r = ((c15 & 0x1F) * 255) // 31
    g = (((c15 >> 5) & 0x1F) * 255) // 31
    b = (((c15 >> 10) & 0x1F) * 255) // 31
    return (r, g, b, 255)


def _abgr1555_to_hex(c15: int) -> str:
    r, g, b, _ = _abgr1555_to_rgba(c15, transparent_zero=False)
    return f"#{r:02x}{g:02x}{b:02x}"


def _encode_u16_b64(vals: list[int], count: int) -> str:
    padded = (vals[:count] + [0] * count)[:count]
    return base64.b64encode(struct.pack(f"<{count}H", *padded)).decode("ascii")


def _parse_tim(data: bytes) -> dict[str, Any] | None:
    if len(data) < 20 or struct.unpack_from("<I", data, 0)[0] != 0x10:
        return None
    flags = struct.unpack_from("<I", data, 4)[0]
    bpp_mode = flags & 0x7
    has_clut = bool(flags & 8)
    off = 8
    clut_raw: list[int] = []
    if has_clut:
        clen, cx, cy, cw, ch = struct.unpack_from("<IHHHH", data, off)
        cnt = cw * ch
        clut_raw = list(struct.unpack_from(f"<{cnt}H", data, off + 12))
        off += clen
    if off + 12 > len(data):
        return None
    plen, px, py, pw_hw, ph = struct.unpack_from("<IHHHH", data, off)
    expected_bytes = pw_hw * ph * 2
    actual_end = min(len(data), off + 12 + max(expected_bytes, max(0, plen - 12)))
    pix_data = data[off + 12 : actual_end]
    pixel_w = pw_hw * 4 if bpp_mode == 0 else (pw_hw * 2 if bpp_mode == 1 else pw_hw)
    return {
        "bpp": bpp_mode,
        "clut": clut_raw,
        "stride": pw_hw * 2,
        "width": pixel_w,
        "height": ph,
        "pixels": pix_data,
    }


def _parse_bset_full(data: bytes) -> dict[str, Any]:
    count = len(data) // 2
    words = list(struct.unpack_from(f"<{count}h", data, 0)) if count > 0 else []
    flags = struct.unpack_from("<I", data, 0)[0] if len(data) >= 4 else 0
    start_x, start_y, width, height = (
        struct.unpack_from("<hhhh", data, 6) if len(data) >= 14 else (0, 0, 64, 64)
    )
    move_type = data[0x0E] if len(data) > 0x0E else 0
    move_speed = data[0x0F] if len(data) > 0x0F else 5
    bg_fade_speed = data[0x10] if len(data) > 0x10 else 0
    proj_type = data[0x13] if len(data) > 0x13 else 0
    hit_m1_0, hit_m1_1, hit_m1_8 = (
        struct.unpack_from("<HHH", data, 0x14) if len(data) >= 0x1A else (12, 12, 18)
    )
    skill_bg_id = data[0x23] if len(data) > 0x23 else 0
    bg_tint = (struct.unpack_from("<I", data, 0x24)[0] & 0xFFFFFF) if len(data) >= 0x28 else 0
    hit_special_8 = data[0x2D] if len(data) > 0x2D else 12
    hit_special_2 = data[0x32] if len(data) > 0x32 else 12

    return {
        "anchorX": words[4] if len(words) > 4 else 0,
        "pivotX": words[5] if len(words) > 5 else 0,
        "pivotY": words[6] if len(words) > 6 else 0,
        "basFrameCount": (words[13] & 0xFFFF) if len(words) > 13 else 0,
        "maxTileId": (words[14] & 0xFFFF) if len(words) > 14 else 0,
        "totalFrameCount": (words[15] & 0xFFFF) if len(words) > 15 else 0,
        "flags": flags,
        "startX": start_x,
        "startY": start_y,
        "width": width,
        "height": height,
        "moveType": move_type,
        "moveSpeed": move_speed,
        "bgFadeSpeed": bg_fade_speed,
        "projType": proj_type,
        "hitFrameM1_0": hit_m1_0,
        "hitFrameM1_1": hit_m1_1,
        "hitFrameM1_8": hit_m1_8,
        "skillBgId": skill_bg_id,
        "bgTint": bg_tint,
        "hitFrameSpecial8": hit_special_8,
        "hitFrameSpecial2": hit_special_2,
        "rawWords": words,
    }


def _parse_script_d_full(stem: str, data: bytes) -> dict[str, Any]:
    total_dur = struct.unpack_from("<I", data, 0)[0] if len(data) >= 4 else 0
    tracks: list[dict[str, Any]] = []
    track_stride = 0x128

    for t_idx in range(4):
        t_off = 4 + t_idx * track_stride
        if t_off + track_stride > len(data):
            break
        ts = data[t_off : t_off + track_stride]
        active = ts[0] != 0
        anchor_x = ts[4]
        anchor_y = ts[5]
        step_count = ts[6]
        loop_motion = ts[0x120]
        spline_mode = ts[0x121]
        motion_count = min(16, ts[0x122])

        # Inspect all 12 step slots (never truncate early on an all-zero skipped slot!)
        raw_slots = [ts[8 + s * 10 : 8 + (s + 1) * 10] for s in range(12)]
        last_non_zero = -1
        for s_idx, rec in enumerate(raw_slots):
            if any(rec):
                last_non_zero = s_idx
        steps: list[dict[str, Any]] = []
        for s_idx in range(last_non_zero + 1):
            rec = raw_slots[s_idx]
            flags = rec[0]
            seq_idx = rec[1]
            duration = rec[2]
            u3 = rec[3]
            u4 = rec[4]
            u5 = rec[5]
            frame_word = struct.unpack_from("<H", rec, 6)[0]
            frame_idx = rec[6]
            frame_flags = rec[7]
            param = struct.unpack_from("<H", rec, 8)[0]
            steps.append(
                {
                    "flags": flags,
                    "seqIndex": seq_idx,
                    "nextStep": seq_idx,
                    "durationTicks": duration,
                    "u3": u3,
                    "u4": u4,
                    "u5": u5,
                    "frameWord": frame_word,
                    "frameIndex": frame_idx,
                    "frameFlags": frame_flags,
                    "param": param,
                }
            )

        motions: list[dict[str, Any]] = []
        # If motionCount == 0 yet non-zero motion bytes exist, detect non-zero prefix safely
        eff_m_count = motion_count
        if eff_m_count == 0:
            for m in range(16):
                mo = ts[0x80 + m * 8 : 0x80 + (m + 1) * 8]
                if any(mo):
                    eff_m_count = m + 1
        for m in range(eff_m_count):
            mo = ts[0x80 + m * 8 : 0x80 + (m + 1) * 8]
            dx, dy, rot, speed = struct.unpack_from("<hhhH", mo, 0)
            motions.append(
                {
                    "dx": dx,
                    "durationTicks": dy,
                    "velOrY": rot,
                    "endOrEasing": speed,
                }
            )

        tracks.append(
            {
                "trackIndex": t_idx,
                "active": active,
                "anchorX": anchor_x,
                "anchorY": anchor_y,
                "stepCount": step_count,
                "loopMotion": loop_motion,
                "splineMode": spline_mode,
                "motionCount": motion_count,
                "steps": steps,
                "motions": motions,
            }
        )

    chained = list(data[0x4A4:0x4A8]) if len(data) >= 0x4A8 else [0, 0, 0, 0]
    action = ACTION_MAP.get(stem, "overlay" if stem.startswith("M2_") else "other")
    return {
        "name": stem,
        "action": action,
        "totalDurationTicks": total_dur,
        "chainedScripts": base64.b64encode(bytes(chained)).decode("ascii"),
        "tracks": tracks,
    }


def _render_bg_from_archives(archives: list[dict[str, bytes]]) -> Image.Image | None:
    chunk_w, chunk_h, tile_sz, tiles_per_row = 160, 80, 16, 10
    chunk_map: dict[tuple[int, int], tuple[dict[str, Any], list[int] | None]] = {}

    for ar in archives:
        for k, v in ar.items():
            m = CHUNK_RE.match(k)
            if not m:
                continue
            row, col = int(m.group(1)), int(m.group(2))
            if row < 1 or (row, col) in chunk_map:
                continue
            tex = _parse_tim(v)
            if not tex:
                continue
            pal_name = f"C{row:02d}{col:02d}.TIM"
            pal_buf: list[int] | None = None
            if pal_name in ar:
                ptim = _parse_tim(ar[pal_name])
                if ptim and len(ptim["pixels"]) >= 1600:
                    pal_buf = list(struct.unpack_from("<800H", ptim["pixels"], 0))
            chunk_map[(row, col)] = (tex, pal_buf)

    if not chunk_map:
        return None

    min_row = min(r for r, _ in chunk_map)
    max_row = max(r for r, _ in chunk_map)
    max_col = max(c for _, c in chunk_map)
    out_w = (max_col + 1) * chunk_w
    out_h = (max_row - min_row + 1) * chunk_h
    rgba = bytearray(out_w * out_h * 4)

    for (row, col), (tex, pal_buf) in chunk_map.items():
        dst_bx = col * chunk_w
        dst_by = (row - min_row) * chunk_h
        cw, ch = tex["width"], tex["height"]
        stride = tex["stride"]
        pix = tex["pixels"]
        clut = tex["clut"]
        for ly in range(ch):
            gy = dst_by + ly
            if not (0 <= gy < out_h):
                continue
            tile_y = ly // tile_sz
            row_start = ly * stride
            for lx in range(cw):
                gx = dst_bx + lx
                if not (0 <= gx < out_w):
                    continue
                packed = pix[row_start + (lx >> 1)]
                nibble = (packed & 0x0F) if (lx & 1) == 0 else (packed >> 4)
                if pal_buf is not None:
                    pal_idx = tile_y * tiles_per_row + (lx // tile_sz)
                    coff = pal_idx * 16 + nibble
                    c15 = pal_buf[coff] if coff < len(pal_buf) else (nibble * 0x0421)
                else:
                    c15 = clut[nibble] if nibble < len(clut) else (nibble * 0x0421)
                r, g, b, a = _abgr1555_to_rgba(c15, transparent_zero=False)
                dst = (gy * out_w + gx) * 4
                rgba[dst] = r
                rgba[dst + 1] = g
                rgba[dst + 2] = b
                rgba[dst + 3] = a

    return Image.frombytes("RGBA", (out_w, out_h), bytes(rgba)).convert("RGB")


def _parse_pos_frames(data: bytes) -> list[list[tuple[int, int, int]]]:
    """Decode POS.BAS / POS.EXT tile-grid placements matching BattleAnimExtractor.ParsePosFile."""
    frames: list[list[tuple[int, int, int]]] = []
    pos = 0
    n = len(data)
    while pos + 2 <= n:
        tile_count = struct.unpack_from("<H", data, pos)[0]
        pos += 2
        if pos + tile_count * 4 > n:
            break
        tiles: list[tuple[int, int, int]] = []
        for i in range(tile_count):
            tile_id, gx, gy = struct.unpack_from("<HBB", data, pos + i * 4)
            tiles.append((tile_id, gx, gy))
        pos += tile_count * 4
        frames.append(tiles)
    return frames


def _render_unit_sheet_with_weapon_alpha(
    merged_ar: dict[str, bytes],
    clut: list[int],
    expected_frames: int,
    expected_cols: int,
) -> Image.Image | None:
    """Re-render BUxxx sheet.webp encoding exact weapon CLUT indices 208..223 in alpha 239..254."""
    if not clut:
        return None
    all_frames: list[list[tuple[int, int, int]]] = []
    if "POS.BAS" in merged_ar:
        all_frames.extend(_parse_pos_frames(merged_ar["POS.BAS"]))
    if "POS.EXT" in merged_ar:
        all_frames.extend(_parse_pos_frames(merged_ar["POS.EXT"]))
    if not all_frames or (expected_frames > 0 and len(all_frames) != expected_frames):
        return None

    banks = [merged_ar.get(f"B{b}.DDD", b"") for b in range(1, 7)]
    frame_sz = 128
    cols = max(1, expected_cols)
    rows = (len(all_frames) + cols - 1) // cols
    sheet_w = cols * frame_sz
    sheet_h = rows * frame_sz
    rgba = bytearray(sheet_w * sheet_h * 4)
    opaque_pixels = 0

    clut_rgba: list[tuple[int, int, int, int]] = []
    for idx in range(256):
        c15 = clut[idx] if idx < len(clut) else 0
        r, g, b, a = _abgr1555_to_rgba(c15, transparent_zero=True)
        if a > 0 and 208 <= idx <= 223:
            a = 239 + (idx - 208)
        clut_rgba.append((r, g, b, a))

    for f_idx, tiles in enumerate(all_frames):
        dst_fx = (f_idx % cols) * frame_sz
        dst_fy = (f_idx // cols) * frame_sz
        for tile_id, gx, gy in tiles:
            if gx >= 16 or gy >= 16:
                continue
            bank_idx = tile_id // 512
            if bank_idx >= 6:
                continue
            bank = banks[bank_idx]
            if len(bank) < 256 * 128:
                continue
            local_tile = tile_id % 512
            src_bx = (local_tile % 32) * 8
            src_by = (local_tile // 32) * 8
            dst_bx = dst_fx + gx * 8
            dst_by = dst_fy + gy * 8
            for py in range(8):
                s_row = (src_by + py) * 256 + src_bx
                d_row = ((dst_by + py) * sheet_w + dst_bx) * 4
                for px in range(8):
                    c_rgba = clut_rgba[bank[s_row + px]]
                    if c_rgba[3] == 0:
                        continue
                    dst = d_row + px * 4
                    rgba[dst] = c_rgba[0]
                    rgba[dst + 1] = c_rgba[1]
                    rgba[dst + 2] = c_rgba[2]
                    rgba[dst + 3] = c_rgba[3]
                    opaque_pixels += 1

    if opaque_pixels == 0:
        return None
    return Image.frombytes("RGBA", (sheet_w, sheet_h), bytes(rgba))


def sync_all(jp_rom_path: pathlib.Path, out_data: pathlib.Path, out_assets: pathlib.Path) -> None:
    anims_path = out_data / "animations.json"
    anims = json.loads(anims_path.read_text(encoding="utf-8"))
    palettes_path = out_data / "battle_palettes.json"
    bpal = json.loads(palettes_path.read_text(encoding="utf-8"))

    battle_items = anims.get("battle", [])
    valid_bus = sorted({item["id"] for item in battle_items if item.get("id")})

    iso = PsxIsoReader.open(jp_rom_path)
    try:
        # 1. Update all BUxxx animations.json, weapon-indexed sheet.webp, & full 256-color buCluts
        bu_dirs = {"BU2": "AR", "BU1": "ARS", "BU3": "ART", "SG": "ARI"}
        bu_cluts_256: dict[str, str] = {}
        updated_bu = 0
        updated_sheets = 0

        for bu_id in valid_bus:
            merged_ar: dict[str, bytes] = {}
            for d_name, ext in bu_dirs.items():
                raw = iso.read_file(f"/{d_name}/{bu_id}.{ext}")
                if raw:
                    for k, v in parse_ar_archive(raw).items():
                        merged_ar.setdefault(k.upper(), v)

            if not merged_ar:
                continue

            # Extract full 256-color CLUT (indices 0..255 including 208..223 weapon indices)
            clut: list[int] = []
            for k in ("CLUT.TIM", "P.TIM"):
                if k in merged_ar:
                    ptim = _parse_tim(merged_ar[k])
                    if ptim and len(ptim["clut"]) >= 16:
                        if not clut or len(ptim["clut"]) >= 256:
                            clut = ptim["clut"]
                        if len(clut) >= 256:
                            break
            if clut:
                bu_cluts_256[bu_id] = _encode_u16_b64(clut, 256)

            bu_dir = out_assets / "sprites" / "battle" / bu_id
            bu_json_path = bu_dir / "animations.json"
            if bu_json_path.exists():
                anim_doc = json.loads(bu_json_path.read_text(encoding="utf-8"))
                if "BSET.DDD" in merged_ar:
                    bset = _parse_bset_full(merged_ar["BSET.DDD"])
                    anim_doc["bset"] = bset
                    anim_doc["header"] = {"rawWords": bset["rawWords"]}

                new_scripts: dict[str, Any] = {}
                for k in sorted(merged_ar):
                    if k.startswith("M") and k.endswith(".D"):
                        stem = k[:-2].upper()
                        new_scripts[stem] = _parse_script_d_full(stem, merged_ar[k])
                if new_scripts:
                    anim_doc["scripts"] = new_scripts
                    # Keep scriptNames aligned in manifest
                bu_json_path.write_text(
                    json.dumps(anim_doc, ensure_ascii=False, separators=(",", ":")) + "\n",
                    encoding="utf-8",
                )
                sheet_img = _render_unit_sheet_with_weapon_alpha(
                    merged_ar,
                    clut,
                    int(anim_doc.get("frameCount") or 0),
                    int(anim_doc.get("cols") or 8),
                )
                if sheet_img is not None:
                    sheet_img.save(bu_dir / "sheet.webp", format="WEBP", lossless=True, quality=70, method=2)
                    updated_sheets += 1
                updated_bu += 1

        # 2. Extract WPNPAL.AR (all 78 exact weapon palettes for indices 208..223)
        wpnpal_raw = iso.read_file("/BM1/WPNPAL.AR")
        wpnpals: dict[str, list[str]] = {}
        if wpnpal_raw:
            wp_ar = {k.upper(): v for k, v in parse_ar_archive(wpnpal_raw).items()}
            wpal_cluts: dict[int, list[int]] = {}
            for i in range(8):
                pt = _parse_tim(wp_ar.get(f"WPAL{i}.TIM", b""))
                if pt:
                    wpal_cluts[i] = pt["clut"]
            for lo, hi in WPNPAL_RANGES:
                for wid in range(lo, hi + 1):
                    i, j = wid // 16, wid % 16
                    cl = wpal_cluts.get(i)
                    if cl and (j + 1) * 16 <= len(cl):
                        wpnpals[str(wid)] = [_abgr1555_to_hex(c) for c in cl[j * 16 : (j + 1) * 16]]

        bpal["buCluts"] = bu_cluts_256
        bpal["buClutColorCount"] = 256
        bpal["wpnpals"] = wpnpals
        bpal["glowWeaponIds"] = GLOW_WEAPON_IDS
        palettes_path.write_text(
            json.dumps(bpal, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )

        # 3. Re-render BG10..BG23, BG40, BG41 (normal terrain P1..P6/SP1..2 vs skill EP1+EP2)
        bg_dir = out_assets / "sprites" / "battle_bg"
        fixed_bgs = 0
        skill_bgs: list[str] = []
        for bg_id in CORRUPTED_EP_BGS:
            normal_ars: list[dict[str, bytes]] = []
            for suf in ("SP1", "SP2", "P1", "P2", "P3", "P4", "P5", "P6"):
                raw = iso.read_file(f"/BBG/{bg_id}{suf}.AR")
                if raw:
                    normal_ars.append({k.upper(): v for k, v in parse_ar_archive(raw).items()})
            norm_img = _render_bg_from_archives(normal_ars)
            if norm_img is not None:
                norm_img.save(bg_dir / f"{bg_id}.webp", format="WEBP", quality=90, method=6)
                fixed_bgs += 1

            ep_ars: list[dict[str, bytes]] = []
            for suf in ("EP1", "EP2"):
                raw = iso.read_file(f"/BBG/{bg_id}{suf}.AR")
                if raw:
                    ep_ars.append({k.upper(): v for k, v in parse_ar_archive(raw).items()})
            ep_img = _render_bg_from_archives(ep_ars)
            if ep_img is not None:
                ep_stem = f"skill_{bg_id}_EP1"
                ep_img.save(bg_dir / f"{ep_stem}.webp", format="WEBP", quality=90, method=6)
                skill_bgs.append(ep_stem)

        # Clean animations.json battleBackgrounds (only normal BG/BHxx, no _layer or skill_)
        clean_bgs = sorted(
            p.stem
            for p in bg_dir.glob("*.webp")
            if "_layer" not in p.stem and not p.stem.startswith("skill_")
        )
        anims["battleBackgrounds"] = clean_bgs
        anims["skillBackgrounds"] = sorted(
            p.stem for p in bg_dir.glob("skill_*.webp")
        )
        anims_path.write_text(json.dumps(anims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        print(
            f"Synced {updated_bu} battle units ({updated_sheets} weapon-indexed sheets), {len(bu_cluts_256)} 256-color BU CLUTs, "
            f"{len(wpnpals)} WPNPALs, fixed {fixed_bgs} corrupted terrain BGs, "
            f"exported {len(skill_bgs)} skill BGs."
        )
    finally:
        iso.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync PS1 battle scripts, CLUT/WPNPAL palettes, and battle BGs")
    parser.add_argument("--jp-rom", required=True, type=pathlib.Path, help="Path to clean JP ROM zip/bin")
    parser.add_argument("--out-data", default=pathlib.Path("static/data"), type=pathlib.Path)
    parser.add_argument("--out-assets", default=pathlib.Path("static/assets"), type=pathlib.Path)
    args = parser.parse_args()
    sync_all(args.jp_rom, args.out_data, args.out_assets)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
