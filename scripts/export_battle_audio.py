#!/usr/bin/env python3
"""Export exact PS1 B.BIN / BGM00.AR battle BGM and SFX assets to static/assets/audio/."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

BGM_MAP = {
    "normal": ("bgm_rendered/BGM54_2.ogg", "bgm/battle_normal.ogg"),
    "boss": ("bgm_rendered/BGM40_1.ogg", "bgm/battle_boss.ogg"),
    "arena": ("bgm_rendered/BGM99_1.ogg", "bgm/battle_arena.ogg"),
}

# Exact PS1 func_80035BE8 / func_80035C18 seId -> BGM00_{seId + 1}.ogg mapping
# verified from SLPS_031.77 func_80034890 & B.BIN (b_func_801037E0, b_func_800FB184, b_func_80156628, b_func_80156728).
SFX_MAP = {
    "ui": "bgm_rendered/BGM00_1.ogg",         # seId 0x00 (cursor / confirm)
    "bowDraw": "bgm_rendered/BGM00_3.ogg",    # seId 0x02 (bow draw)
    "handAxe": "bgm_rendered/BGM00_10.ogg",   # seId 0x09 (hand axe throw)
    "bow": "bgm_rendered/BGM00_21.ogg",       # seId 0x14 (bow release)
    "hitSword": "bgm_rendered/BGM00_22.ogg",  # seId 0x15 (sword/axe hit)
    "critSword": "bgm_rendered/BGM00_23.ogg", # seId 0x16 (sword/axe crit)
    "hitSpear": "bgm_rendered/BGM00_24.ogg",  # seId 0x17 (spear hit)
    "critSpear": "bgm_rendered/BGM00_25.ogg", # seId 0x18 (spear crit)
    "hitMagic": "bgm_rendered/BGM00_26.ogg",  # seId 0x19 (magic/breath hit)
    "dodge": "bgm_rendered/BGM00_27.ogg",     # seId 0x1A (miss / dodge)
    "noDamage": "bgm_rendered/BGM00_28.ogg",  # seId 0x1B (0-damage clang)
    "skill": "bgm_rendered/BGM00_29.ogg",     # seId 0x1C (skill activation)
    "critFlash": "bgm_rendered/BGM00_30.ogg", # seId 0x1D (critical flash chime)
    "recoil": "bgm_rendered/BGM00_31.ogg",    # seId 0x1E (self-damage / recoil)
    "statUp": "bgm_rendered/BGM00_33.ogg",    # seId 0x20 (stat / level cue)
    "ko": "bgm_rendered/BGM00_39.ogg",        # seId 0x26 (unit KO / defeat)
    "stepFoot": "bgm_rendered/BGM00_40.ogg",  # seId 0x27 (infantry footstep)
    "stepArmor": "bgm_rendered/BGM00_41.ogg", # seId 0x28 (heavy armor step)
    "stepWing": "bgm_rendered/BGM00_42.ogg",  # seId 0x29 (pegasus wingbeat)
    "stepDragon": "bgm_rendered/BGM00_43.ogg",# seId 0x2A (wyvern/dragon wingbeat)
    "stepHorse": "bgm_rendered/BGM00_45.ogg", # seId 0x2C (cavalry hoofbeat)
    "hpTick": "bgm_rendered/BGM00_46.ogg",    # seId 0x2D (HP bar drain/heal tick)
    "javelin": "bgm_rendered/BGM00_47.ogg",   # seId 0x2E (javelin throw)
    "shield": "bgm_rendered/BGM00_51.ogg",    # seId 0x32 (Big Shield / guard proc)
    "swoop": "bgm_rendered/BGM00_53.ogg",     # seId 0x34 (flying swoop charge)
    "slashSword": "bgm_rendered/BGM00_13.ogg", # seId 0x0C (melee sword whoosh)
    "slashAxe": "bgm_rendered/BGM00_17.ogg", # seId 0x10 (melee axe whoosh)
    "swing": "bgm_rendered/BGM00_57.ogg",     # seId 0x38 (magic/ranged sword cast)
    "magicCast": "bgm_rendered/BGM00_60.ogg", # seId 0x3B (holy magic cast)
    "breathCast": "bgm_rendered/BGM00_61.ogg",# seId 0x3C (dragon breath cast)
}


def main() -> int:
    parser = argparse.ArgumentParser(description="Export PS1 battle BGM and SFX to static/assets/audio/")
    parser.add_argument("--extracted", default="extracted/base", help="Path to extracted ROM base directory")
    parser.add_argument("--out-assets", default="static/assets", help="Path to static assets output directory")
    args = parser.parse_args()

    extracted = Path(args.extracted)
    out_audio = Path(args.out_assets) / "audio"
    audio_root = extracted / "audio"

    bgm_out: dict[str, str] = {}
    for key, (rel_src, rel_dst) in BGM_MAP.items():
        src = audio_root / rel_src
        dst = out_audio / rel_dst
        if not src.exists():
            raise FileNotFoundError(f"Missing extracted BGM file: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        bgm_out[key] = f"assets/audio/{rel_dst}"

    sfx_dir = out_audio / "sfx"
    sfx_dir.mkdir(parents=True, exist_ok=True)
    expected_files = {f"{cue}.ogg" for cue in SFX_MAP} | {"manifest.json"}
    for stale in sfx_dir.iterdir():
        if stale.is_file() and stale.name not in expected_files:
            stale.unlink()

    sfx_out: dict[str, str] = {}
    for cue, rel_src in SFX_MAP.items():
        src = audio_root / rel_src
        if not src.exists():
            raise FileNotFoundError(f"Missing extracted PS1 BGM00 SFX file: {src}")
        dst_ogg = sfx_dir / f"{cue}.ogg"
        shutil.copy2(src, dst_ogg)
        sfx_out[cue] = f"assets/audio/sfx/{dst_ogg.name}"

    manifest = {
        "bgm": bgm_out,
        "sfx": sfx_out,
    }
    manifest_path = sfx_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    total_bytes = sum(p.stat().st_size for p in out_audio.rglob("*") if p.is_file())
    print(f"Exported {len(bgm_out)} BGM and {len(sfx_out)} exact PS1 SFX files -> {out_audio} ({total_bytes / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
