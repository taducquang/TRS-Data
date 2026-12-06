#!/usr/bin/env python3
"""Export compact PS1 battle BGM and SFX assets from extracted ROM audio to static/assets/audio/."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

BGM_MAP = {
    "normal": ("bgm_rendered/BGM54_2.ogg", "bgm/battle_normal.ogg"),
    "boss": ("bgm_rendered/BGM54_3.ogg", "bgm/battle_boss.ogg"),
    "arena": ("bgm_rendered/BGM99_1.ogg", "bgm/battle_arena.ogg"),
}

# Acoustic-matched PS1 SE_ALL WAV stems mapped to logical battle sound cues.
SFX_MAP = {
    "ui": "SE_ALL_006.wav",
    "step": "SE_ALL_008.wav",
    "swing": "SE_ALL_011.wav",
    "critSwing": "SE_ALL_012.wav",
    "hit": "SE_ALL_014.wav",
    "heavyHit": "SE_ALL_016.wav",
    "quickHit": "SE_ALL_018.wav",
    "crit": "SE_ALL_019.wav",
    "bow": "SE_ALL_021.wav",
    "critBoom": "SE_ALL_022.wav",
    "magic": "SE_ALL_023.wav",
    "dodge": "SE_ALL_024.wav",
    "shield": "SE_ALL_027.wav",
    "skill": "SE_ALL_028.wav",
    "ko": "SE_ALL_034.wav",
    "hpTick": "SE_ALL_009.wav",
}


def encode_ogg_or_copy(src: Path, dst_ogg: Path, use_ffmpeg: bool) -> str:
    """Convert WAV to compact Ogg Vorbis using ffmpeg when available, else copy WAV."""
    dst_ogg.parent.mkdir(parents=True, exist_ok=True)
    if use_ffmpeg:
        res = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(src),
                "-c:a",
                "libvorbis",
                "-q:a",
                "4",
                str(dst_ogg),
            ],
            check=False,
        )
        if res.returncode == 0 and dst_ogg.exists() and dst_ogg.stat().st_size > 0:
            return dst_ogg.name
    dst_wav = dst_ogg.with_suffix(".wav")
    shutil.copy2(src, dst_wav)
    return dst_wav.name


def main() -> int:
    parser = argparse.ArgumentParser(description="Export PS1 battle BGM and SFX to static/assets/audio/")
    parser.add_argument("--extracted", default="extracted/base", help="Path to extracted ROM base directory")
    parser.add_argument("--out-assets", default="static/assets", help="Path to static assets output directory")
    args = parser.parse_args()

    extracted = Path(args.extracted)
    out_audio = Path(args.out_assets) / "audio"
    audio_root = extracted / "audio"
    se_dir = audio_root / "sfx" / "SE_ALL"
    has_ffmpeg = shutil.which("ffmpeg") is not None

    bgm_out: dict[str, str] = {}
    for key, (rel_src, rel_dst) in BGM_MAP.items():
        src = audio_root / rel_src
        dst = out_audio / rel_dst
        if not src.exists():
            raise FileNotFoundError(f"Missing extracted BGM file: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        bgm_out[key] = f"assets/audio/{rel_dst}"

    sfx_out: dict[str, str] = {}
    for cue, wav_name in SFX_MAP.items():
        src = se_dir / wav_name
        if not src.exists():
            raise FileNotFoundError(f"Missing extracted SFX file: {src}")
        dst_ogg = out_audio / "sfx" / f"{cue}.ogg"
        written_name = encode_ogg_or_copy(src, dst_ogg, has_ffmpeg)
        sfx_out[cue] = f"assets/audio/sfx/{written_name}"

    manifest = {
        "bgm": bgm_out,
        "sfx": sfx_out,
    }
    manifest_path = out_audio / "sfx" / "manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    total_bytes = sum(p.stat().st_size for p in out_audio.rglob("*") if p.is_file())
    print(f"Exported {len(bgm_out)} BGM and {len(sfx_out)} SFX files -> {out_audio} ({total_bytes / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
