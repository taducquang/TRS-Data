#!/usr/bin/env python3
"""
Tri-lingual ROM Data & WebP Asset Pipeline for the TearRing Saga (PS1, SLPS_031.77) Wiki.

Extracts 100% ROM-verified datasets in English (EN), Japanese (JP), and Vietnamese (VN),
migrates the verified 40-chapter walkthrough/secrets/audit data, optimizes visual assets to WebP,
and writes web-ready JSON + assets under static/.

All ROM/patch input paths are passed via CLI flags or environment variables so no local
filesystem paths are ever embedded in tracked repository files.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import io
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from typing import Any

from PIL import Image

from build_item_icons_sheet import build_items_sheet, resolve_item_icon_index
from character_lore_data import attach_character_lore
from fix_dialogue_speakers import TITLE_OVERRIDES, apply_contextual_speakers_to_file
from mechanics_data import build_mechanics_data


# ---------------------------------------------------------------------------
# PS1 ISO9660 MODE2/2352 Disc Image Reader
# ---------------------------------------------------------------------------
class PsxIsoReader:
    """Reads files from a MODE2/2352 PS1 .bin (raw or inside a .zip)."""

    SECTOR_SIZE = 2352
    USER_OFFSET = 24
    USER_SIZE = 2048

    def __init__(self, stream):
        self._stream = stream
        self._root = self._load_root_dir()

    @classmethod
    def open(cls, path: pathlib.Path):
        if path.suffix.lower() == ".zip":
            with zipfile.ZipFile(path, "r") as zf:
                bins = [n for n in zf.namelist() if n.lower().endswith(".bin")]
                if not bins:
                    raise FileNotFoundError(f"No .bin file found inside zip: {path.name}")
                # Buffer compressed .bin once in memory; seeking on ZipExtFile re-decompresses from offset 0.
                raw = zf.read(bins[0])
            return cls(io.BytesIO(raw))
        stream = open(path, "rb")
        return cls(stream)

    def close(self):
        try:
            self._stream.close()
        finally:
            if hasattr(self, "_zf"):
                self._zf.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def read_sectors(self, lba: int, count: int = 1) -> bytes:
        out = bytearray()
        for i in range(count):
            self._stream.seek((lba + i) * self.SECTOR_SIZE + self.USER_OFFSET)
            chunk = self._stream.read(self.USER_SIZE)
            if not chunk:
                break
            out.extend(chunk)
        return bytes(out)

    def _parse_dir(self, lba: int, size: int) -> dict[str, tuple[int, int, bool]]:
        data = self.read_sectors(lba, (size + self.USER_SIZE - 1) // self.USER_SIZE)
        pos = 0
        entries: dict[str, tuple[int, int, bool]] = {}
        while pos < len(data):
            rec_len = data[pos]
            if rec_len == 0:
                pos = ((pos // self.USER_SIZE) + 1) * self.USER_SIZE
                continue
            flba = struct.unpack_from("<I", data, pos + 2)[0]
            fsize = struct.unpack_from("<I", data, pos + 10)[0]
            flags = data[pos + 25]
            nlen = data[pos + 32]
            name = data[pos + 33 : pos + 33 + nlen].decode("ascii", "ignore")
            clean = name.split(";")[0].upper()
            entries[clean] = (flba, fsize, bool(flags & 0x02))
            pos += rec_len
        return entries

    def _load_root_dir(self):
        pvd = self.read_sectors(16, 1)
        rlba = struct.unpack_from("<I", pvd, 158)[0]
        rsz = struct.unpack_from("<I", pvd, 166)[0]
        return self._parse_dir(rlba, rsz)

    def list_dir(self, dir_name: str) -> dict[str, tuple[int, int, bool]]:
        key = dir_name.upper().strip("/")
        if key not in self._root:
            return {}
        lba, sz, is_dir = self._root[key]
        if not is_dir:
            return {}
        return self._parse_dir(lba, sz)

    def read_file(self, path: str) -> bytes | None:
        parts = [p.upper() for p in path.strip("/").split("/") if p]
        if len(parts) == 1:
            ent = self._root.get(parts[0])
            if not ent:
                return None
            lba, sz, _ = ent
            return self.read_sectors(lba, (sz + self.USER_SIZE - 1) // self.USER_SIZE)[:sz]
        if len(parts) == 2:
            d = self.list_dir(parts[0])
            ent = d.get(parts[1])
            if not ent:
                return None
            lba, sz, _ = ent
            return self.read_sectors(lba, (sz + self.USER_SIZE - 1) // self.USER_SIZE)[:sz]
        return None


# ---------------------------------------------------------------------------
# Text & Table Decoders (EN / VN / ESMD)
# ---------------------------------------------------------------------------
def load_tbl(path: pathlib.Path) -> dict[bytes, str]:
    mapping: dict[bytes, str] = {}
    for line in path.read_text("utf-8-sig", errors="ignore").splitlines():
        if "=" not in line or line.startswith("#"):
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        if k and all(c in "0123456789abcdefABCDEF" for c in k) and len(k) % 2 == 0:
            mapping[bytes.fromhex(k)] = v
    return mapping


def decode_with_tbl(raw: bytes, tbl: dict[bytes, str], stop_at_zero: bool = True) -> str:
    out: list[str] = []
    i = 0
    while i < len(raw):
        if stop_at_zero and raw[i] == 0:
            break
        matched = False
        for length in (3, 2, 1):
            if i + length <= len(raw):
                sub = raw[i : i + length]
                if sub in tbl:
                    val = tbl[sub]
                    if val in ("<end>", "<end2>"):
                        return "".join(out).strip()
                    if val == "<line>":
                        out.append("\n")
                    elif val.startswith("<"):
                        pass
                    else:
                        out.append(val)
                    i += length
                    matched = True
                    break
        if not matched:
            b = raw[i]
            if 0x20 <= b <= 0x7E:
                out.append(chr(b))
            i += 1
    return "".join(out).strip()


def decode_ascii_z(raw: bytes) -> str:
    chunk = raw.split(b"\x00", 1)[0]
    return chunk.decode("ascii", "replace").strip()


def decode_en_itemexp(raw: bytes) -> dict[int, str]:
    """Parse M/ITEMEXP.AR from the EN patched ROM."""
    if len(raw) < 4:
        return {}
    count = struct.unpack_from("<I", raw, 0)[0]
    out: dict[int, str] = {}
    for i in range(count):
        base = 4 + i * 24
        if base + 24 > len(raw):
            break
        off, sz, _eid = struct.unpack_from("<III", raw, base)
        if off == 0 or sz == 0 or off + sz > len(raw):
            out[i + 1] = ""
            continue
        payload = raw[off : off + sz]
        # Replace control bytes (\x00\x10 newline, etc.) with spaces
        parts: list[str] = []
        j = 0
        while j < len(payload):
            b = payload[j]
            if b == 0:
                if j + 1 < len(payload) and payload[j + 1] in (0x10, 0x20, 0x0A):
                    parts.append(" ")
                    j += 2
                    continue
                if j + 1 < len(payload) and payload[j + 1] == 0:
                    break
                j += 1
                continue
            if 0x20 <= b <= 0x7E:
                parts.append(chr(b))
            elif b in (0x0A, 0x0D):
                parts.append(" ")
            j += 1
        text = re.sub(r"\s+", " ", "".join(parts)).strip()
        text = re.sub(r"\s*@\s*", " ★ ", text).strip()
        out[i + 1] = text
    return out


def parse_esmd_en(raw: bytes) -> list[dict[str, Any]]:
    """Parse an ESMD .MES container from the EN patched ROM."""
    if len(raw) < 12 or raw[:4] != b"ESMD":
        return []
    pos = 4
    idx = 0
    entries: list[dict[str, Any]] = []
    while pos + 8 <= len(raw):
        bsz, bid = struct.unpack_from("<II", raw, pos)
        if bsz == 0 and bid == 0:
            break
        if pos + 8 + bsz > len(raw):
            break
        payload = raw[pos + 8 : pos + 8 + bsz]
        pos += 8 + bsz
        turns = decode_en_mes_turns(payload)
        text = "\n\n".join(t for _, t in turns).strip()
        speakers: list[int] = []
        for pid, _ in turns:
            if pid is not None and pid not in speakers:
                speakers.append(pid)
        is_meta = bid == 9999 or (not text.strip() and len(payload) <= 16)
        entries.append(
            {
                "index": idx,
                "recordId": int(bid),
                "text": text,
                "speakers": speakers,
                "turns": turns,
                "isMetadata": is_meta,
            }
        )
        idx += 1
    return entries


def normalize_en_canonical(text: str) -> str:
    """Normalize EN patch/wiki text: Wellt -> Welt, Aethin canonical names, strip dual NameA (NameB), keep Verge as English noun untouched."""
    if not text:
        return text
    s = text.replace("Welltese", "Weltese").replace("WELLT", "WELT").replace("Wellt", "Welt")
    s = s.replace("Kodda (Codha)", "Codha").replace("Roose (Russ)", "Russ").replace("Mousa (Muse)", "Muse")
    s = re.sub(r"\bKodda\b", "Codha", s)
    s = re.sub(r"\bRoose\b", "Russ", s)
    s = re.sub(r"\bLeeve\b", "Reeve", s)
    s = re.sub(r"\bSaria\b", "Salia", s)
    s = re.sub(r"\bLoffaru\b", "Lofal", s)
    s = re.sub(r"\bNarsus\b", "Narcus", s)
    s = re.sub(r"\bMahter\b", "Martel", s)
    s = re.sub(r"\bElisha\b", "Alicia", s)
    s = re.sub(r"\bBarts\b", "Bartz", s)
    s = re.sub(r"\bMeriah\b", "Meriel", s)
    s = re.sub(r"\bLennie\b", "Leonie", s)
    s = re.sub(r"\bEzrel\b", "Ezrael", s)
    s = re.sub(r"\bHagaru\b", "Hagar", s)
    s = re.sub(r"\bMaerhen\b", "Maerchen", s)
    s = re.sub(r"\bZeek\b", "Zieg", s)
    s = re.sub(r"\bEzekial\b", "Ezekiel", s)
    s = re.sub(r"\bLuka\b", "Luca", s)
    s = re.sub(r"\bLeonheart\b", "Lionheart", s)
    s = re.sub(r"\bKrisheena\b", "Krishna", s)
    s = re.sub(r"\bRina\b", "Lina", s)
    s = re.sub(r"\bEstelle\b", "Esther", s)
    # Normalize alt/misspelled canonical EN names across prose/walkthrough/UI text
    s = s.replace("Gwenchaos", "Guenchaos").replace("Ruka", "Luca")
    s = re.sub(r"\bDomes\b", "Dommes", s)
    s = re.sub(r"\bDolk\b", "Doruk", s)
    s = re.sub(r"\bDorm\b", "Dholm", s)
    s = re.sub(r"\bEllis\b", "Eritz", s)
    s = re.sub(r"\bAndere\b", "Andrew", s)
    s = re.sub(r"\bKarla\b", "Carla", s)
    # Strip kingdom Verge without touching "to the verge of" / "converge"
    s = re.sub(r"\bVerge(?=\s*(?:/|Army|Kingdom|Knight|Bishop|Lady|Hub|of\s+Canaan|,|;))", "Verje", s)
    # Strip duplicated parentheticals like "Alfred (Alfred)", "Narron (Narron,)", "Shop (shop)", "Dorm (Dholm)"
    s = re.sub(r"<strong>([^<]+)</strong>\s*\(\s*(?:<code>)?\1(?:</code>)?\s*,?\s*", r"<strong>\1</strong> (", s, flags=re.I)
    s = re.sub(r"(?:<code>)?([A-Za-z][A-Za-z'\- ]+?)(?:</code>)?\s*\(\s*(?:<code>)?\1(?:</code>)?\s*,?\s*\)", r"\1", s, flags=re.I)
    s = re.sub(r"\b([A-Za-z][A-Za-z'\-]+)\s*\(\s*\1\s*,?\s*\)", r"\1", s, flags=re.I)
    s = re.sub(r"\b([A-Z][A-Za-z'\-]+)\s*\(\s*\1\s*,\s*", r"\1 (", s)
    # Collapse "<code>Word</code> Word" and "Word <code>Word</code>" duplicates inside HTML
    s = re.sub(r"<code>([^<]+)</code>\s+\1\b", r"\1", s)
    s = re.sub(r"\b(Duke|Paladin|Bishop|General|Knight|Pirate|Hero|Princess|Bandit|Mage|Priest|Archer|Fighter|Lord|Sniper|Troubadour|Pegasus Knight|Armor Knight|Bow Master|Swordfighter|Dragon Knight|Dark Knight|Silver Paladin|Gold Paladin|Bronze Paladin|Axe Fighter|Bow Knight|Sergeant|Thief|Sister|Shaman|Shadow Knight|Door Key)\s+(?:<code>)?\1(?:</code>)?\b", r"\1", s)
    s = re.sub(r"\s*\(\s*<code>(?:Codha|Russ|Esther|Muse|Shigen|Plum|Roger|Vega|Enteh|Bartz|Julia|Kreiss|Arkis|Garo|Narron|Luca|Ezekiel|Lee)</code>(?=[,\s\)])", " (", s)
    s = re.sub(r"\(\s*,\s*", "(", s)
    s = re.sub(r",\s*\)", ")", s)
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\bin\s+and\b", "and", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    return s


def natural_sort_key(text: str) -> tuple[Any, ...]:
    """Natural numeric sort key so MB2 precedes MB10 and GEVMSG2 precedes GEVMSG10."""
    parts = re.split(r"(\d+)", text.upper())
    return tuple((0, int(p)) if p.isdigit() else (1, p) for p in parts if p)


def decode_en_mes_turns(payload: bytes) -> list[tuple[int | None, str]]:
    """Decode EN ESMD payload into clean (portrait_id, text) turns with zero opcode leaks."""
    turns: list[tuple[int | None, str]] = []
    cur_pid: int | None = None
    buf: list[str] = []

    def flush() -> None:
        t = normalize_en_canonical(re.sub(r"\n{3,}", "\n\n", "".join(buf)).strip())
        if t:
            if turns and turns[-1][0] == cur_pid:
                turns[-1] = (cur_pid, turns[-1][1] + "\n\n" + t)
            else:
                turns.append((cur_pid, t))
        buf.clear()

    i = 0
    n = len(payload)
    while i < n:
        b = payload[i]
        if b == 0:
            if i + 1 >= n:
                break
            op = payload[i + 1]
            # 5-byte commands with 0x02 arglen: P\x02<u16>, Q\x02<u16>, R\x02<u16>, U\x02<u16>, Y\x02<u16>, Z\x02<u16>, ]\x02<u16>
            if op in (0x50, 0x51, 0x52, 0x55, 0x59, 0x5A, 0x5D) and i + 4 < n and payload[i + 2] == 0x02:
                if op in (0x50, 0x55):
                    pid = struct.unpack_from("<H", payload, i + 3)[0]
                    if buf and "".join(buf).strip() and pid != cur_pid:
                        flush()
                    cur_pid = pid
                i += 5
                continue
            # 6-byte commands with 0x03 arglen: S\x03<3 bytes>, U\x03<3 bytes>
            if op in (0x53, 0x55) and i + 5 < n and payload[i + 2] == 0x03:
                i += 6
                continue
            # 6-byte X\x01<u8><u8><u8>
            if op == 0x58 and i + 5 < n and payload[i + 2] == 0x01:
                i += 6
                continue
            # 4-byte commands with 0x01 arglen: S\x01<u8>, V\x01<u8>, W\x01<u8>, \\x01<u8>, ]\x01<u8>
            if op in (0x53, 0x56, 0x57, 0x5C, 0x5D) and i + 3 < n and payload[i + 2] == 0x01:
                i += 4
                continue
            # 3-byte T\x00
            if op == 0x54 and i + 2 < n and payload[i + 2] == 0x00:
                i += 3
                continue
            # 2-byte control & inline style/color opcodes (\x00! through \x00&)
            if op in (0x10, 0x80, 0x70, 0x60, 0x78, 0x00, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26):
                if op == 0x10:
                    buf.append("\n")
                elif op == 0x80:
                    buf.append("\n\n")
                i += 2
                continue
            # Bare ASCII character following a null spacer (e.g. \x00Hey, \x00Lady, \x00Ugh)
            if 0x20 <= op <= 0x7E:
                buf.append(chr(op))
            i += 2
            continue
        if b == 0x0A:
            buf.append("\n")
        elif 0x20 <= b <= 0x7E:
            buf.append(chr(b))
        i += 1

    flush()
    return turns


def decode_en_mes_payload(payload: bytes) -> tuple[str, list[int]]:
    """Decode EN ESMD payload text and extract portrait speaker IDs (\x00P\x02<u16>)."""
    turns = decode_en_mes_turns(payload)
    text = "\n\n".join(t for _, t in turns).strip()
    speakers: list[int] = []
    for pid, _ in turns:
        if pid is not None and pid not in speakers:
            speakers.append(pid)
    return text, speakers


def parse_vn_atlas_script(text: str) -> list[dict[str, Any]]:
    """Parse an Emblem Saga VN Kaiwa Atlas .txt script into ESMD or #JMP records."""
    lines_joined = re.sub(r"^#[^\n]*\n", "", text, flags=re.M)
    lines_joined = re.sub(r"//[^\n]*", "", lines_joined)

    esmd_idx = lines_joined.find("<$45><$53><$4D><$44>")
    if esmd_idx >= 0:
        body = lines_joined[esmd_idx + len("<$45><$53><$4D><$44>") :]
        # Strip leading inline 9999 ESMD metadata block when followed by another header on the same line
        body = re.sub(
            r"^(?:<\$[0-9A-Fa-f]{2}>){4}<\$0F><\$27><\$00><\$00>(?:<\$[0-9A-Fa-f]{2}>)*?(?=\n|(?=(?:<\$[0-9A-Fa-f]{2}>){8})|$)",
            "",
            body,
        )
    else:
        body = lines_joined

    hdr_pat = re.compile(r"(?:^|\n)\s*((?:<\$[0-9A-Fa-f]{2}>){8})\s*(?=\n|$)")
    matches: list[tuple[re.Match, int, int]] = []
    for m in hdr_pat.finditer(body):
        hdr_bytes = bytes(int(h, 16) for h in re.findall(r"<\$([0-9A-Fa-f]{2})>", m.group(1)))
        bsz, bid = struct.unpack("<II", hdr_bytes)
        if bsz <= 65536 and bid <= 100000:
            matches.append((m, bsz, bid))

    # Handle inline first 8-byte record header (e.g. MB0_a, SHOP)
    if not matches or matches[0][0].start() > 0:
        first_m = re.match(r"^\s*((?:<\$[0-9A-Fa-f]{2}>){8})", body)
        if first_m:
            hdr_bytes = bytes(int(h, 16) for h in re.findall(r"<\$([0-9A-Fa-f]{2})>", first_m.group(1)))
            bsz, bid = struct.unpack("<II", hdr_bytes)
            if bsz <= 65536 and bid <= 100000 and bid != 9999:
                matches.insert(0, (first_m, bsz, bid))

    def _clean_vn_segment(seg_str: str) -> str:
        c = seg_str.replace("<line>\r\n", "\n").replace("<line>\n", "\n").replace("<line>", "\n")
        c = c.replace("<clear>", "\n\n").replace("<pause>", "").replace("<end2>", "").replace("<end>", "")
        c = re.sub(r"<(?:kaoin|delkao)><\$[0-9A-Fa-f]{2}><\$[0-9A-Fa-f]{2}>", "", c)
        c = re.sub(r"<[a-zA-Z0-9_]+>", "", c)
        c = re.sub(r"<\$[0-9A-Fa-f]{2}>", "", c)
        c = "\n".join(ln.strip() for ln in c.splitlines())
        return re.sub(r"\n{3,}", "\n\n", c).strip()

    if not matches:
        # Fallback for #JMP($xx) non-ESMD scripts such as GMSAVE / GMSAVEC
        parts = re.split(r"(?m)^#JMP\([^\)]+\)\s*\n", re.sub(r"//[^\n]*", "", text))
        jmp_records: list[dict[str, Any]] = []
        for p in parts[1:]:
            clean = _clean_vn_segment(p)
            if clean:
                jmp_records.append(
                    {
                        "index": len(jmp_records),
                        "recordId": len(jmp_records),
                        "text": clean,
                        "speakers": [],
                        "turns": [(None, clean)],
                        "isMetadata": False,
                    }
                )
        return jmp_records

    speaker_tag_pat = re.compile(r"(?:<\$50><\$02>|<kaoin>)<\$([0-9A-Fa-f]{2})><\$([0-9A-Fa-f]{2})>")
    records: list[dict[str, Any]] = []
    for idx_m, (m, _bsz, bid) in enumerate(matches):
        start = m.end()
        end = matches[idx_m + 1][0].start() if idx_m + 1 < len(matches) else len(body)
        seg = body[start:end]

        sp_matches = list(speaker_tag_pat.finditer(seg))
        turns: list[tuple[int | None, str]] = []
        if not sp_matches:
            t = _clean_vn_segment(seg)
            if t:
                turns.append((None, t))
        else:
            pre = _clean_vn_segment(seg[: sp_matches[0].start()])
            if pre:
                turns.append((None, pre))
            for sm_i, sm in enumerate(sp_matches):
                pid = int(sm.group(1), 16) | (int(sm.group(2), 16) << 8)
                s_off = sm.end()
                e_off = sp_matches[sm_i + 1].start() if sm_i + 1 < len(sp_matches) else len(seg)
                t = _clean_vn_segment(seg[s_off:e_off])
                if not t:
                    continue
                if turns and turns[-1][0] == pid:
                    turns[-1] = (pid, turns[-1][1] + "\n\n" + t)
                else:
                    turns.append((pid, t))

        speakers: list[int] = []
        for pid, _ in turns:
            if pid is not None and pid not in speakers:
                speakers.append(pid)
        clean = "\n\n".join(t for _, t in turns).strip()

        is_meta = bid == 9999 or not clean
        records.append(
            {
                "index": len(records),
                "recordId": int(bid),
                "text": clean,
                "speakers": speakers,
                "turns": turns,
                "isMetadata": is_meta,
            }
        )
    return records


def clean_ja_mes_text(text: str, glyph_map: dict[int, str] | None = None) -> tuple[str, list[int]]:
    """Strip JA mes control tags while resolving [G:nnn] glyphs to readable Unicode Japanese."""
    gmap = glyph_map or {}
    clean = re.sub(r"\[G:(\d+)\]", lambda m: gmap.get(int(m.group(1)), "□"), text)
    clean = clean.replace("{newbox}", "\n\n").replace("{wait}", "")
    clean = re.sub(r"\{[a-zA-Z0-9_:=]+\}", "", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip()
    return clean, []


def decode_ja_mes_turns(j_rec: dict[str, Any], glyph_map: dict[int, str] | None = None) -> list[tuple[int | None, str]]:
    """Split a JA mes record into (speakerPortraitId, text) turns using its events & {newbox}."""
    raw_text = j_rec.get("text", "")
    boxes = raw_text.split("{newbox}")
    box_face: dict[int, int] = {}
    cur_box = 0
    for ev in j_rec.get("events") or []:
        etype = ev.get("type")
        if etype in ("speakerFaceId", "mes_55") and ev.get("args"):
            box_face[cur_box] = int(ev["args"][0])
        elif etype == "newbox":
            cur_box += 1
    turns: list[tuple[int | None, str]] = []
    last_face: int | None = None
    for bi, bx in enumerate(boxes):
        clean, _ = clean_ja_mes_text(bx, glyph_map)
        if not clean:
            continue
        face = box_face.get(bi, last_face)
        if turns and face == turns[-1][0]:
            turns[-1] = (face, turns[-1][1] + "\n\n" + clean)
        else:
            turns.append((face, clean))
        last_face = face
    return turns


# Verified portrait ID -> speaker resolution for story NPCs, dialogue villagers, & expression variants
STORY_PORTRAIT_SPEAKERS: dict[int, dict[str, Any]] = {
    0: {"charId": 63},     # Julius Full Portrait (EF000)
    132: {"charId": None, "name": {"en": "Eugen", "ja": "オイゲン", "vi": "Oigen"}},
    143: {"charId": None, "name": {"en": "Queen Liza", "ja": "リーザ王妃", "vi": "Vương hậu Liza"}},
    506: {"charId": None, "name": {"en": "Theodora", "ja": "テオドラ", "vi": "Theodora"}},
    3: {"charId": None, "name": {"en": "Blacksmith", "ja": "鍛冶屋", "vi": "Thợ rèn"}},
    4: {"charId": None, "name": {"en": "Luna", "ja": "ルナ", "vi": "Luna"}},
    5: {"charId": None, "name": {"en": "Noble Lady", "ja": "貴族の娘", "vi": "Tiểu thư quý tộc"}},
    8: {"charId": 10},     # Enteh (Priestess of Mars)
    21: {"charId": None, "name": {"en": "Alchemist", "ja": "錬金術師", "vi": "Nhà giả kim"}},
    22: {"charId": None, "name": {"en": "Admiral Vals", "ja": "ヴァルス提督", "vi": "Đô đốc Vals"}},
    27: {"charId": None, "name": {"en": "Innkeeper", "ja": "宿屋の女将", "vi": "Chủ quán trọ"}},
    28: {"charId": None, "name": {"en": "Innkeeper / Villager NPC", "ja": "宿屋・村人NPC", "vi": "Chủ quán trọ / Dân làng NPC"}},
    41: {"charId": None, "name": {"en": "Dance Master", "ja": "踊りの師匠", "vi": "Bậc thầy vũ đạo"}},
    42: {"charId": None, "name": {"en": "Imperial Scout", "ja": "帝国密使", "vi": "Trinh sát Đế quốc"}},
    45: {"charId": None, "name": {"en": "Townsman", "ja": "町の男", "vi": "Người dân"}},
    48: {"charId": None, "name": {"en": "Privateer Sailor", "ja": "船員", "vi": "Thủy thủ"}},
    51: {"charId": None, "name": {"en": "Elder Villager", "ja": "村の長老", "vi": "Trưởng lão"}},
    52: {"charId": 266},    # Queen of Salia
    53: {"charId": None, "name": {"en": "Pirate", "ja": "海賊", "vi": "Hải tặc"}},
    61: {"charId": 33},     # San (childhood / flashback portrait)
    62: {"charId": None, "name": {"en": "Silva's Daughter (Alt)", "ja": "シルヴァの娘（差分）", "vi": "Con gái Silva (Khác)"}},
    73: {"charId": None, "name": {"en": "Allied Soldier", "ja": "味方兵士", "vi": "Binh sĩ"}},
    80: {"charId": None, "name": {"en": "Dojo Disciple", "ja": "道場の門下生", "vi": "Môn đồ võ đường"}},
    82: {"charId": None, "name": {"en": "Elder Villager", "ja": "老人", "vi": "Cụ già"}},
    84: {"charId": None, "name": {"en": "Harbor Villager", "ja": "港の老人", "vi": "Dân bến cảng"}},
    85: {"charId": None, "name": {"en": "Resistance Scout", "ja": "抵抗軍の斥候", "vi": "Trinh sát kháng chiến"}},
    86: {"charId": None, "name": {"en": "Naval Instructor", "ja": "海軍教官", "vi": "Giáo quan hải quân"}},
    88: {"charId": None, "name": {"en": "Merchant Sailor", "ja": "船乗り", "vi": "Thủy thủ thương thuyền"}},
    93: {"charId": None, "name": {"en": "Imperial Captain", "ja": "帝国軍隊長", "vi": "Đội trưởng Đế quốc"}},
    94: {"charId": None, "name": {"en": "Welt Villager", "ja": "ウェルトの町人", "vi": "Người dân Welt"}},
    95: {"charId": None, "name": {"en": "Welt Townsman", "ja": "ウェルトの市民", "vi": "Dân thành Welt"}},
    96: {"charId": None, "name": {"en": "Welt Elder", "ja": "ウェルトの老人", "vi": "Trưởng bối Welt"}},
    98: {"charId": None, "name": {"en": "Welt Woman", "ja": "ウェルトの女性", "vi": "Phụ nữ Welt"}},
    99: {"charId": None, "name": {"en": "Torus Guard", "ja": "トーラス兵", "vi": "Lính gác Torus"}},
    115: {"charId": None, "name": {"en": "Brigand Ambush", "ja": "山賊", "vi": "Sơn tặc"}},
    118: {"charId": None, "name": {"en": "Razelian Citizen", "ja": "ラゼリアの市民", "vi": "Cư dân Razelia"}},
    147: {"charId": None, "name": {"en": "Village Mother", "ja": "村の母親", "vi": "Người mẹ"}},
    158: {"charId": None, "name": {"en": "Temple Sister", "ja": "シスター", "vi": "Nữ tu"}},
    123: {"charId": None, "name": {"en": "Ocus Villager", "ja": "オクスの村娘", "vi": "Cô gái làng Ocus"}},  # MB12, GEVMSG56 (not Miradona; UDATAE83 dummy imgId)
    176: {"charId": None, "name": {"en": "Imperial Officer", "ja": "帝国将校", "vi": "Sĩ quan Đế quốc"}},
    177: {"charId": 162},   # Empress Carla (hooded / story witch)
    178: {"charId": None, "name": {"en": "Village Mother", "ja": "母親", "vi": "Người mẹ"}},
    188: {"charId": None, "name": {"en": "Mayor", "ja": "町長", "vi": "Thị trưởng"}},
    189: {"charId": None, "name": {"en": "Town Elder", "ja": "長老", "vi": "Trưởng lão"}},
    190: {"charId": None, "name": {"en": "Townsfolk", "ja": "町民", "vi": "Dân thị trấn"}},
    191: {"charId": None, "name": {"en": "Armory Keeper", "ja": "武器屋", "vi": "Chủ tiệm vũ khí"}},
    192: {"charId": None, "name": {"en": "Tavern Gambler", "ja": "酒場の賭博師", "vi": "Con bạc quán rượu"}},
    193: {"charId": None, "name": {"en": "Item Shopkeeper", "ja": "道具屋", "vi": "Chủ tiệm đạo cụ"}},
    194: {"charId": None, "name": {"en": "Arena Master", "ja": "闘技場の番人", "vi": "Chủ võ đài"}},
    197: {"charId": None, "name": {"en": "First Mate", "ja": "副官", "vi": "Phó thuyền trưởng"}},
    198: {"charId": None, "name": {"en": "Palace Attendant", "ja": "侍女", "vi": "Thị nữ hoàng cung"}},
    199: {"charId": None, "name": {"en": "Vanguard Officer", "ja": "前線将校", "vi": "Sĩ quan tiền tuyến"}},
    212: {"charId": None, "name": {"en": "Salia Elder", "ja": "サリアの古老", "vi": "Trưởng lão Salia"}},
    215: {"charId": None, "name": {"en": "Townsman", "ja": "市民", "vi": "Thị dân"}},
    247: {"charId": None, "name": {"en": "Boyce", "ja": "ボイス", "vi": "Boyce"}},
    256: {"charId": None, "name": {"en": "Town Youth", "ja": "若者", "vi": "Thanh niên"}},
    257: {"charId": None, "name": {"en": "Rebel Soldier", "ja": "反乱軍兵士", "vi": "Quân nổi dậy"}},
    258: {"charId": None, "name": {"en": "Canaan Scout", "ja": "カナン斥候", "vi": "Trinh sát Canaan"}},
    272: {"charId": None, "name": {"en": "Granada Watchman", "ja": "グラナダ兵", "vi": "Lính gác Granada"}},
    273: {"charId": None, "name": {"en": "Erial Soldier", "ja": "エリアール兵", "vi": "Binh sĩ Erial"}},
    277: {"charId": None, "name": {"en": "Dojo Fighter", "ja": "道場の戦士", "vi": "Võ sĩ"}},
    280: {"charId": None, "name": {"en": "Reeve Militia", "ja": "リーヴェ義勇兵", "vi": "Dân quân Reeve"}},
    283: {"charId": None, "name": {"en": "Veteran Knight", "ja": "古参兵", "vi": "Kỵ sĩ kỳ cựu"}},
    291: {"charId": None, "name": {"en": "Nolzeria Soldier", "ja": "ノルゼリア兵", "vi": "Binh sĩ Nolzeria"}},
    292: {"charId": None, "name": {"en": "Nolzeria Captain", "ja": "ノルゼリア隊長", "vi": "Đội trưởng Nolzeria"}},
    295: {"charId": None, "name": {"en": "Canaan Lookout", "ja": "見張り兵", "vi": "Lính canh"}},
    296: {"charId": None, "name": {"en": "Town Guard", "ja": "衛兵", "vi": "Vệ binh"}},
    299: {"charId": None, "name": {"en": "Oaks Watchman", "ja": "オークスの見張り", "vi": "Lính canh Oaks"}},
    310: {"charId": None, "name": {"en": "Temple Mage", "ja": "神殿の魔道士", "vi": "Pháp sư thần điện"}},
    362: {"charId": None, "name": {"en": "Imperial Adjutant", "ja": "副官", "vi": "Phó tướng"}},
    364: {"charId": 89},    # King Dagnell of Salia
    365: {"charId": None, "name": {"en": "Dojo Master", "ja": "道場師範", "vi": "Chưởng môn võ đường"}},
    367: {"charId": None, "name": {"en": "Bishop Law", "ja": "ロウ司祭", "vi": "Tư tế Law"}},
    370: {"charId": None, "name": {"en": "Prince Ronald", "ja": "ロナルド王子", "vi": "Hoàng tử Ronald"}},
    383: {"charId": None, "name": {"en": "Count Tatus", "ja": "タトゥス公爵", "vi": "Công tước Tatous"}},
    385: {"charId": None, "name": {"en": "Sir Albert", "ja": "騎士アルバート", "vi": "Hiệp sĩ Albert"}},
    390: {"charId": None, "name": {"en": "Port Lookout", "ja": "港の見張り", "vi": "Lính gác cảng"}},
    393: {"charId": None, "name": {"en": "Mayor of Rimne", "ja": "リムネー市長", "vi": "Thị trưởng Rimne"}},
    430: {"charId": 132},   # Miradona (Saint Yutona epilogue)
    333: {"charId": 5},     # Sasha (expression)
    334: {"charId": 5},     # Sasha (princess attire)
    346: {"charId": 22},    # Meriel (alternate pose)
    504: {"charId": 5},     # Sasha (pensive / escape)
    500: {"charId": 47},    # Sennet (story expression)
    501: {"charId": 20},    # Katri (tearful / shawl)
    505: {"charId": 76},    # Stephanie (tearful expression)
    506: {"charId": 78},    # Theodora (red wyvern armor)
    19: {"charId": None, "name": {"en": "Ellet", "ja": "エレット", "vi": "Ellet"}},     # Ezekiel's wife (Letena's sister-in-law)
    97: {"charId": None, "name": {"en": "Village Boy", "ja": "村の少年", "vi": "Cậu bé làng"}},     # MB1_MB10 (Leonie's brother), MB1_MB37, MB1_MB60
    425: {"charId": 10, "name": {"en": "Princess Maeve", "ja": "メーヴ王女", "vi": "Công chúa Maeve"}},  # Enteh as Princess Maeve (MB1_MB48, MG1_GEVMSG33, MG1_GEVMSG34)
    509: {"charId": 22},    # Meriel (apologetic / story)
    510: {"charId": 156},   # Sierra (wounded expression)
    520: {"charId": 36},    # Lina (prison expression)
    522: {"charId": 53},    # Juni (dancer disguise)
    523: {"charId": 75},    # Lyria (superstar dress)
    524: {"charId": 65},    # Plum (dancer dress)
    525: {"charId": 49},    # Tia (pensive profile)
    527: {"charId": 20},    # Katri (quiet shawl)
    528: {"charId": 53},    # Juni (story expression)
    530: {"charId": 37},    # Holmes (altar expression)
    531: {"charId": None, "name": {"en": "Imperial Officer", "ja": "帝国将校", "vi": "Sĩ quan Đế quốc"}},
    532: {"charId": 12},    # Zieg (Masked Dark Knight)
    533: {"charId": 12},    # Zieg (Dark Knight Story)
    534: {"charId": 162},   # Carla (Dark Witch cloak)
    537: {"charId": None, "name": {"en": "Pavlov's Aide", "ja": "パブロフの副官", "vi": "Phó tướng của Pavlov"}},
    539: {"charId": None, "name": {"en": "Zoa Strategist", "ja": "ゾーア軍師", "vi": "Quân sư Zoa"}},
    540: {"charId": None, "name": {"en": "Church Sister", "ja": "修道女", "vi": "Nữ tu viện"}},
    541: {"charId": None, "name": {"en": "Mercenary", "ja": "傭兵", "vi": "Lính đánh thuê"}},
    542: {"charId": None, "name": {"en": "Bandit Grunt", "ja": "山賊", "vi": "Sơn tặc"}},
    543: {"charId": None, "name": {"en": "Resistance Fighter", "ja": "解放戦士", "vi": "Chiến binh kháng chiến"}},
    544: {"charId": None, "name": {"en": "Reeve Soldier", "ja": "リーヴェ兵", "vi": "Binh sĩ Reeve"}},
    545: {"charId": None, "name": {"en": "Canaan Soldier", "ja": "カナン兵", "vi": "Binh sĩ Canaan"}},
    546: {"charId": None, "name": {"en": "Martha", "ja": "マルタ", "vi": "Martha"}},
    547: {"charId": None, "name": {"en": "Eritz's Scout", "ja": "エリッツの斥候", "vi": "Trinh sát của Eritz"}},
    548: {"charId": None, "name": {"en": "Palace Guard", "ja": "城塞兵", "vi": "Lính thành"}},
    549: {"charId": None, "name": {"en": "Guard Captain", "ja": "守備隊長", "vi": "Đội trưởng thủ vệ"}},
    550: {"charId": None, "name": {"en": "Royal Knight", "ja": "王宮騎士", "vi": "Kỵ sĩ hoàng gia"}},
    551: {"charId": None, "name": {"en": "Leda Soldier", "ja": "レダ兵", "vi": "Binh sĩ Leda"}},
    552: {"charId": None, "name": {"en": "Pirate Marauder", "ja": "海賊", "vi": "Hải tặc"}},
    553: {"charId": None, "name": {"en": "Ruffian", "ja": "ならず者", "vi": "Kẻ cướp"}},
    554: {"charId": None, "name": {"en": "Townswoman", "ja": "町の女性", "vi": "Phụ nữ thị trấn"}},
    555: {"charId": None, "name": {"en": "Shopkeeper", "ja": "店主", "vi": "Chủ tiệm"}},
    556: {"charId": None, "name": {"en": "Verje Cleric", "ja": "ヴェルジェのシスター", "vi": "Nữ tu Verje"}},
    557: {"charId": None, "name": {"en": "Healer", "ja": "治療師", "vi": "Y sư"}},
    558: {"charId": None, "name": {"en": "Canaan Messenger", "ja": "使者", "vi": "Sứ giả"}},
    560: {"charId": None, "name": {"en": "Guard", "ja": "警備兵", "vi": "Lính gác"}},
    561: {"charId": None, "name": {"en": "Lookout", "ja": "見張り", "vi": "Lính canh"}},
    562: {"charId": None, "name": {"en": "Galley Cook", "ja": "船の料理番", "vi": "Đầu bếp tàu"}},
    563: {"charId": None, "name": {"en": "Imperial Aide", "ja": "帝国参謀", "vi": "Tham mưu Đế quốc"}},
    # Verified IE1 / EM1 expression & outfit variants for active characters
    6: {"charId": 21},     # Mel alt outfit
    58: {"charId": 33},    # San casual/story
    135: {"charId": 4},    # Arkis Story Casual
    202: {"charId": 129},  # Richard Throne Portrait
    214: {"charId": 37},   # Holmes (Promoted)
    386: {"charId": 12},   # Zieg (Zoa Noble Tunic)
    417: {"charId": 49},   # Tia alt outfit
    431: {"charId": 49},   # Tia royal gown
    499: {"charId": 1},    # Runan (Promoted)
    502: {"charId": 1},    # Runan beta Lord (blue hair)
    503: {"charId": 1},    # Runan beta Great Lord (blue hair)
    512: {"charId": 23},   # Leonie alt expression
    513: {"charId": 37},   # Holmes (Bandana Variant)
    514: {"charId": 37},   # Holmes (Hero Armor)
    521: {"charId": 10},   # Enteh Full Portrait
    526: {"charId": 74},   # Raquel Full Portrait
    529: {"charId": 37},   # Holmes (Green Tunic Variant)
    535: {"charId": 37},   # Holmes (Hero Armor Alt)
    559: {"charId": 146},  # Maerchen Full Portrait
    990: {"charId": None, "name": {"en": "Shopkeeper Ally", "ja": "留守番の仲間", "vi": "Đồng đội trông tiệm"}},
    999: {"charId": None, "name": {"en": "Partner (Debug)", "ja": "パートナー（デバッグ）", "vi": "Đồng hành (Debug)"}},
}

# Genuine unused/cut prototypes (NOT active NPCs — kept in unused.json, labeled honestly in portraitAnims)
CUT_PROTOTYPE_PORTRAITS: dict[int, dict[str, str]] = {
    7: {"en": "Cut Knight Prototype (EF007)", "ja": "未使用騎士プロトタイプ (EF007)", "vi": "Chân dung Kỵ sĩ Thử nghiệm (EF007)"},
    11: {"en": "Cut Noble Prototype (EF011)", "ja": "未使用貴族プロトタイプ (EF011)", "vi": "Chân dung Quý tộc Thử nghiệm (EF011)"},
    12: {"en": "Cut Cavalier Prototype (EF012)", "ja": "未使用騎士プロトタイプ (EF012)", "vi": "Kỵ sĩ Thử nghiệm (EF012)"},
    13: {"en": "Cut Youth Prototype (EF013)", "ja": "未使用少年プロトタイプ (EF013)", "vi": "Chân dung Thiếu niên Thử nghiệm (EF013)"},
    15: {"en": "Cut Pegasus Prototype (EF015)", "ja": "未使用天馬騎士プロトタイプ (EF015)", "vi": "Chân dung Thiên mã Thử nghiệm (EF015)"},
    20: {"en": "Beta Noblewoman Prototype (EF020)", "ja": "未使用貴婦人プロトタイプ (EF020)", "vi": "Quý bà Bản thử nghiệm (EF020)"},
    24: {"en": "Beta Green-Haired Noble Prototype (EF024)", "ja": "未使用緑髪貴婦人プロトタイプ (EF024)", "vi": "Thiếu nữ Tóc lục Thử nghiệm (EF024)"},
    162: {"en": "Beta Purple-Haired Lady Prototype (EF162)", "ja": "未使用紫髪女性プロトタイプ (EF162)", "vi": "Thiếu nữ Tóc tím Thử nghiệm (EF162)"},
    185: {"en": "Beta Zoa Emperor / High Bishop Prototype (EF185)", "ja": "未使用ゾーア皇帝・司祭プロトタイプ (EF185)", "vi": "Hoàng đế / Tư tế Zoa Thử nghiệm (EF185)"},
    187: {"en": "Beta Shrine Maiden Prototype (EF187)", "ja": "未使用巫女プロトタイプ (EF187)", "vi": "Vu nữ Thử nghiệm (EF187)"},
    220: {"en": "Beta Knight / Cavalier Prototype (EF220)", "ja": "未使用騎士プロトタイプ (EF220)", "vi": "Kỵ sĩ Thử nghiệm (EF220)"},
    243: {"en": "Cut Dancer Prototype (EF243)", "ja": "未使用踊り子プロトタイプ (EF243)", "vi": "Vũ nữ Thử nghiệm (EF243)"},
    248: {"en": "Beta Winged Valkyrie Prototype (EF248)", "ja": "未使用翼の天馬騎士プロトタイプ (EF248)", "vi": "Nữ chiến binh Cánh Thử nghiệm (EF248)"},
    317: {"en": "Beta Pegasus Knight Prototype (EF317)", "ja": "未使用天馬騎士プロトタイプ (EF317)", "vi": "Thiên mã Kỵ sĩ Thử nghiệm (EF317)"},
    381: {"en": "Beta Silver General / King Prototype (EF381)", "ja": "未使用将軍・国王プロトタイプ (EF381)", "vi": "Tướng quân / Quốc vương Thử nghiệm (EF381)"},
    416: {"en": "Cut Maiden Prototype (EF416)", "ja": "未使用巫女プロトタイプ (EF416)", "vi": "Vu nữ Thử nghiệm (EF416)"},
    507: {"en": "Cut Royal Princess Prototype (EF507)", "ja": "未使用王女正装プロトタイプ (EF507)", "vi": "Lễ phục Công chúa Thử nghiệm (EF507)"},
    508: {"en": "Cut Tearful Priestess Prototype (EF508)", "ja": "未使用神官・悲しみ差分 (EF508)", "vi": "Biểu cảm Nữ tu Thử nghiệm (EF508)"},
    511: {"en": "Cut Dancer Prototype (EF511)", "ja": "未使用踊り子プロトタイプ (EF511)", "vi": "Vũ nữ Thử nghiệm (EF511)"},
}

# Verified alternate / casual portraits from /EM1/ (bf) or /IE1/ (ef) to attach to existing characters
# Format: charId -> [(assetKind "bf"|"ef", portraitId, localizedLabel)]
ALT_CHARACTER_PORTRAITS: dict[int, list[tuple[str, int, dict[str, str]]]] = {
    1: [
        ("bf", 499, {"en": "Great Lord (Promoted)", "ja": "ロード（昇格後）", "vi": "Lãnh chúa (Thăng cấp)"}),
        ("ef", 502, {"en": "Beta Portrait (Lord)", "ja": "初期案（ロード）", "vi": "Phác thảo (Lãnh chúa)"}),
        ("ef", 503, {"en": "Beta Portrait (Great Lord)", "ja": "初期案（上級職）", "vi": "Phác thảo (Thăng cấp)"}),
        ("bf", 12, {"en": "Beta Portrait", "ja": "初期案ポートレート", "vi": "Chân dung Bản thử nghiệm"}),
    ],
    4: [
        ("bf", 135, {"en": "Story Casual", "ja": "イベント（普段着）", "vi": "Thường phục Sự kiện"}),
        ("ef", 135, {"en": "Full Story Casual", "ja": "立ち絵（普段着）", "vi": "Thường phục (Đầy đủ)"}),
    ],
    5: [
        ("ef", 333, {"en": "Story Expression", "ja": "イベント表情", "vi": "Biểu cảm Cốt truyện"}),
        ("bf", 334, {"en": "Princess Attire", "ja": "王女衣装", "vi": "Trang phục Công chúa"}),
        ("ef", 504, {"en": "Pensive / Escape", "ja": "逃避行・憂い", "vi": "Ưu tư / Chạy trốn"}),
    ],
    10: [
        ("ef", 521, {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung toàn thân"}),
        ("ef", 425, {"en": "Princess Maeve", "ja": "メーヴ王女", "vi": "Công chúa Maeve"}),
    ],
    12: [
        ("bf", 386, {"en": "Zoa Noble Tunic", "ja": "ゾーア礼服", "vi": "Lễ phục Zoa"}),
        ("ef", 532, {"en": "Masked Dark Knight", "ja": "黒騎士（兜）", "vi": "Hắc Kỵ sĩ (Đội mũ)"}),
        ("ef", 533, {"en": "Dark Knight (Story)", "ja": "黒騎士（素顔）", "vi": "Hắc Kỵ sĩ (Cốt truyện)"}),
    ],
    20: [
        ("ef", 501, {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung Đầy đủ"}),
        ("ef", 527, {"en": "Tearful Full Portrait", "ja": "涙・立ち絵（全身）", "vi": "Chân dung Rơi lệ (Đầy đủ)"}),
    ],
    21: [("bf", 6, {"en": "Alternate Outfit", "ja": "別衣装", "vi": "Trang phục khác"})],
    22: [
        ("bf", 346, {"en": "Alternate Pose", "ja": "別ポーズ", "vi": "Tư thế khác"}),
        ("ef", 509, {"en": "Apologetic / Story", "ja": "イベント表情", "vi": "Biểu cảm Cốt truyện"}),
    ],
    23: [("ef", 512, {"en": "Alternate Expression", "ja": "別表情", "vi": "Biểu cảm khác"})],
    33: [("bf", 58, {"en": "Casual / Story", "ja": "普段着・ストーリー", "vi": "Thường phục / Cốt truyện"})],
    36: [("ef", 520, {"en": "Captive Expression", "ja": "囚われ・イベント", "vi": "Biểu cảm Bị bắt"})],
    37: [
        ("bf", 214, {"en": "Hero (Promoted)", "ja": "勇者（昇格後）", "vi": "Dũng sĩ (Thăng cấp)"}),
        ("ef", 513, {"en": "Bandana Variant", "ja": "バンダナ差分", "vi": "Biến thể Khăn trán"}),
        ("ef", 514, {"en": "Hero Armor", "ja": "勇者鎧", "vi": "Giáp Dũng sĩ"}),
        ("ef", 529, {"en": "Green Tunic Variant", "ja": "緑衣差分", "vi": "Áo lục biến thể"}),
        ("ef", 530, {"en": "Altar / Shocked", "ja": "祭壇イベント", "vi": "Biểu cảm Tế đàn"}),
        ("ef", 535, {"en": "Hero Armor (Alt)", "ja": "勇者鎧（差分）", "vi": "Giáp Dũng sĩ (Khác)"}),
    ],
    47: [("ef", 500, {"en": "Story Expression", "ja": "イベント表情", "vi": "Biểu cảm Cốt truyện"})],
    49: [
        ("bf", 417, {"en": "Alternate Outfit", "ja": "別衣装", "vi": "Trang phục khác"}),
        ("bf", 431, {"en": "Royal Gown", "ja": "王女正装", "vi": "Lễ phục Hoàng gia"}),
        ("ef", 525, {"en": "Pensive Profile", "ja": "横顔・憂い", "vi": "Góc nghiêng Trầm tư"}),
    ],
    53: [
        ("ef", 522, {"en": "Dancer Disguise", "ja": "踊り子変装", "vi": "Cải trang Vũ nữ"}),
        ("ef", 528, {"en": "Story Expression", "ja": "イベント表情", "vi": "Biểu cảm Cốt truyện"}),
    ],
    63: [
        ("ef", 0, {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung Đầy đủ"}),
    ],
    65: [
        ("ef", 524, {"en": "Dancer Dress", "ja": "踊り子衣装", "vi": "Trang phục Vũ nữ"}),
    ],
    74: [
        ("ef", 526, {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung Đầy đủ"}),
    ],
    75: [("ef", 523, {"en": "Superstar Dress", "ja": "スター衣装", "vi": "Trang phục Ca sĩ"})],
    76: [("ef", 505, {"en": "Tearful Expression", "ja": "涙・イベント", "vi": "Biểu cảm Rơi lệ"})],
    78: [("ef", 506, {"en": "Red Wyvern Armor", "ja": "紅竜騎士鎧", "vi": "Giáp Xích Long Kỵ sĩ"})],
    89: [("bf", 364, {"en": "Imprisoned King", "ja": "幽閉の王", "vi": "Quốc vương Bị giam"})],
    129: [
        ("bf", 202, {"en": "Throne Portrait", "ja": "玉座ポートレート", "vi": "Chân dung Ngai vàng"}),
        ("ef", 202, {"en": "Full Throne Portrait", "ja": "玉座（立ち絵）", "vi": "Chân dung Ngai vàng (Đầy đủ)"}),
    ],
    132: [
        ("bf", 430, {"en": "Goddess Miradona", "ja": "女神ミラドナ", "vi": "Nữ thần Miradona"}),
        ("ef", 430, {"en": "Epilogue Dialogue", "ja": "エピローグ会話", "vi": "Hội thoại Hậu truyện"}),
    ],
    146: [
        ("ef", 559, {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung Đầy đủ"}),
    ],
    152: [("bf", 100, {"en": "Casual / Variant", "ja": "別衣装・ストーリー", "vi": "Trang phục khác"})],
    156: [("ef", 510, {"en": "Wounded / Poisoned", "ja": "負傷・イベント", "vi": "Trọng thương / Sự kiện"})],
    162: [("ef", 534, {"en": "Dark Witch Cloak", "ja": "暗黒魔女マント", "vi": "Áo choàng Ma nữ"})],
    266: [("bf", 52, {"en": "Royal Captive", "ja": "幽閉の王妃", "vi": "Hoàng hậu Bị giam"})],
}

# Active non-unused /IE1/ & /EM1/ portrait IDs referenced by in-game NPCs or dialogues
ACTIVE_NPC_PORTRAIT_IDS: set[int] = {58, 100, 6, 417} | {k for k in STORY_PORTRAIT_SPEAKERS if k < 900}


def align_dialogue_turns(
    en_turns: list[tuple[int | None, str]],
    ja_turns: list[tuple[int | None, str]],
    vn_turns: list[tuple[int | None, str]],
    resolve_speaker,
) -> list[dict[str, Any]]:
    """Globally align EN, JA, and VN turns by speaker portrait ID and proportional length."""
    ref = en_turns or ja_turns or vn_turns
    if not ref:
        return []

    def _is_dots(s: str) -> bool:
        return len(re.sub(r"[\s.…・,、。!?！？\-]+", "", s)) == 0

    def align_other(other: list[tuple[int | None, str]]) -> list[str]:
        n = len(ref)
        m = len(other)
        out = [""] * n
        if not other:
            return out
        if m == n:
            return [t for _, t in other]
        if m == 1:
            out[0] = other[0][1]
            return out
        if n == 1:
            out[0] = "\n\n".join(t for _, t in other)
            return out

        ref_lens = [max(1, len(re.sub(r"\s+", "", t))) for _, t in ref]
        total_ref = sum(ref_lens) or 1
        ref_fracs = [x / total_ref for x in ref_lens]

        o_lens = [max(1, len(re.sub(r"\s+", "", t))) for _, t in other]
        total_o = sum(o_lens) or 1
        pref = [0] * (m + 1)
        for k in range(m):
            pref[k + 1] = pref[k] + o_lens[k]

        INF = 1e18
        if m > n:
            # Partition m items into n non-empty contiguous slices [a..b)
            dp = [[INF] * (m + 1) for _ in range(n + 1)]
            parent = [[-1] * (m + 1) for _ in range(n + 1)]
            dp[0][0] = 0.0
            for i in range(1, n + 1):
                ref_pid, ref_txt = ref[i - 1]
                r_frac = ref_fracs[i - 1]
                r_dots = _is_dots(ref_txt)
                for b in range(i, m - (n - i) + 1):
                    best_c = INF
                    best_a = -1
                    for a in range(i - 1, b):
                        if dp[i - 1][a] >= INF * 0.5:
                            continue
                        seg_len = pref[b] - pref[a]
                        cost = 20.0 * abs(seg_len / total_o - r_frac) + 1.5 * ((b - a) - 1)
                        # Reward matching speaker portrait IDs
                        pids = {other[k][0] for k in range(a, b) if other[k][0] is not None}
                        if ref_pid is not None and ref_pid in pids:
                            cost -= 4.0
                        elif ref_pid is not None and pids and ref_pid not in pids:
                            cost += 4.5
                        seg_txt = "\n\n".join(other[k][1] for k in range(a, b))
                        s_dots = _is_dots(seg_txt)
                        if r_dots and s_dots:
                            cost -= 7.0
                        elif r_dots != s_dots:
                            cost += 9.0
                        tot = dp[i - 1][a] + cost
                        if tot < best_c:
                            best_c = tot
                            best_a = a
                    dp[i][b] = best_c
                    parent[i][b] = best_a
            cur = m
            bounds: list[tuple[int, int]] = []
            for i in range(n, 0, -1):
                prev = parent[i][cur]
                bounds.append((prev, cur))
                cur = prev
            bounds.reverse()
            return ["\n\n".join(other[k][1] for k in range(a, b)) for a, b in bounds]

        # m < n: injectively assign m items to m increasing turns in 0..n-1
        dp_s = [[INF] * (n + 1) for _ in range(m + 1)]
        parent_s = [[-1] * (n + 1) for _ in range(m + 1)]
        for j in range(n + 1):
            dp_s[0][j] = 0.0
        for k in range(1, m + 1):
            o_pid, o_txt = other[k - 1]
            o_frac = o_lens[k - 1] / total_o
            o_dots = _is_dots(o_txt)
            for i in range(k, n - (m - k) + 1):
                ref_pid, ref_txt = ref[i - 1]
                cost = 20.0 * abs(o_frac - ref_fracs[i - 1])
                if o_pid is not None and ref_pid is not None:
                    cost += -4.0 if o_pid == ref_pid else 4.5
                r_dots = _is_dots(ref_txt)
                if o_dots and r_dots:
                    cost -= 7.0
                elif o_dots != r_dots:
                    cost += 9.0
                # Best previous slot p in [k-1 .. i-1]
                best_c = INF
                best_p = -1
                for p in range(k - 1, i):
                    if dp_s[k - 1][p] < best_c:
                        best_c = dp_s[k - 1][p]
                        best_p = p
                dp_s[k][i] = best_c + cost
                parent_s[k][i] = best_p
        # Backtrack best terminal turn in [m .. n]
        best_end = min(range(m, n + 1), key=lambda idx: dp_s[m][idx])
        slots = []
        cur_i = best_end
        for k in range(m, 0, -1):
            slots.append(cur_i - 1)
            cur_i = parent_s[k][cur_i]
        slots.reverse()
        for k, slot in enumerate(slots):
            out[slot] = other[k][1]
        return out

    en_texts = align_other(en_turns) if ref is not en_turns else [t for _, t in ref]
    ja_texts = align_other(ja_turns) if ref is not ja_turns else [t for _, t in ref]
    vn_texts = align_other(vn_turns) if ref is not vn_turns else [t for _, t in ref]

    aligned: list[dict[str, Any]] = []
    for i, (pid, _) in enumerate(ref):
        sp = resolve_speaker(pid)
        aligned.append(
            {
                "speakerPortraitId": pid,
                "speakerPortraitPath": sp["portraitPath"],
                "speakerCharId": sp["charId"],
                "speakerName": sp["name"],
                "text": {
                    "en": en_texts[i],
                    "ja": ja_texts[i],
                    "vi": vn_texts[i],
                },
            }
        )
    return aligned


# ---------------------------------------------------------------------------
# Tri-Lingual Chapter Highlights & ROM-Grounded Relationship Types
# ---------------------------------------------------------------------------
CHAPTER_TRILINGUAL: dict[str, dict[str, dict[str, str]]] = {
    "prologue-bm00-opening-narrative": {
        "title": {"en": "Prologue — Opening Narrative", "ja": "序章 — オープニング", "vi": "Mở đầu — Dẫn truyện"},
        "objective": {"en": "Cutscene prologue (opening events; Map 1 is the first playable battle).", "ja": "イベントのみの序章（第1章が最初の戦闘マップ）。", "vi": "Chương dẫn truyện cắt cảnh (bản đồ chiến đấu đầu tiên là Chương 1)."},
        "summary": {"en": "Runan evacuates Port Granada for Welt with Eugen as the Zoa Empire advances.", "ja": "ゾーア帝国の侵攻を受け、リュナンとオイゲンがグラナダ港からウェルトへ撤退する。", "vi": "Runan cùng quân sư Eugen rút lui từ cảng Granada sang Vương quốc Welt trước sức ép của Đế quốc Zoa."},
    },
    "map-1-bm01-arrival-at-wellt": {
        "title": {"en": "Map 1 (BM01) — Arrival at Welt", "ja": "第1章 (BM01) — ウェルトへ", "vi": "Chương 1 (BM01) — Đặt chân tới Welt"},
        "objective": {"en": "Rout all enemies (Loss if Runan or Sasha dies).", "ja": "敵の全滅（リュナンまたはサーシャの死亡で敗北）。", "vi": "Tiêu diệt toàn bộ quân địch (thua nếu Runan hoặc Sasha tử trận)."},
        "summary": {"en": "Runan, Kreiss, Arkis, and Garo rescue Princess Sasha and Kate from bandits in Welt.", "ja": "リュナン、クライス、アーキス、ガロがウェルトでサーシャ王女とケイトを救出する。", "vi": "Runan, Kreiss, Arkis và Garo giải cứu Công chúa Sasha cùng Kate khỏi bọn cướp tại Welt."},
    },
    "interlude-wellt-palace-first-pick-post-map-1-pre-map-2": {
        "title": {"en": "Interlude — Welt Palace First Pick", "ja": "幕間 — ウェルト王宮の選択", "vi": "Chuyển tiếp — Lựa chọn đầu tiên tại Hoàng cung Welt"},
        "objective": {"en": "Recruit 1 of 4 candidates at Welt Palace (Lee, Ezekiel, Narron, or Luca).", "ja": "ウェルト王宮で4人の候補（リー、エゼキエル、ナロン、ルカ）から1人を仲間にする。", "vi": "Chọn chiêu mộ 1 trong 4 nhân vật tại Hoàng cung Welt (Lee, Ezekiel, Narron hoặc Luca)."},
        "summary": {"en": "Queen Liza grants Runan one retainer before departing: Narron (Gold Knight) or Lee (5-range/Defense Staff) are top picks.", "ja": "リーザ王妃から1人の仲間を譲り受ける。ナロン（成長率・専用技能）やリー（防御の杖）が人気。", "vi": "Vương hậu Liza cử 1 tùy tùng theo phò tá Runan; Narron và Lee là hai lựa chọn nổi bật nhất."},
    },
    "map-2-bm02-subduing-the-bandits": {
        "title": {"en": "Map 2 (BM02) — Subduing the Bandits", "ja": "第2章 (BM02) — 山賊討伐", "vi": "Chương 2 (BM02) — Dẹp loạn sơn tặc"},
        "objective": {"en": "Seize (2,5) with Runan (Loss if Runan or Enteh dies).", "ja": "リュナンで拠点(2,5)を制圧（リュナン・エンテ死亡で敗北）。", "vi": "Runan chiếm cứ điểm (2,5) (thua nếu Runan hoặc Enteh tử trận)."},
        "summary": {"en": "Enteh, Barts, and Julia join; Plum can also join later via village/house triggers. Defeat Yazam on the fort.", "ja": "エンテ、バーツ、ジュリアが加入。砦のヤーザムを倒して制圧する。", "vi": "Enteh, Bartz và Julia gia nhập; đánh bại Yazam tại pháo đài để chiếm cứ điểm."},
    },
    "map-3-bm03-the-encounter": {
        "title": {"en": "Map 3 (BM03) — The Encounter", "ja": "第3章 (BM03) — 出会い", "vi": "Chương 3 (BM03) — Cuộc hội ngộ"},
        "objective": {"en": "Rout all enemies (Loss if Runan or Enteh dies).", "ja": "敵の全滅（リュナン・エンテ死亡で敗北）。", "vi": "Tiêu diệt toàn bộ quân địch (thua nếu Runan hoặc Enteh tử trận)."},
        "summary": {"en": "Visit House (20,7) with Runan to unlock Narsus's recruitment chain. Defeat Eritz.", "ja": "リュナンで民家(20,7)を訪ねてナルサス加入フラグを立て、エリッツを撃破する。", "vi": "Runan ghé nhà dân (20,7) để mở chuỗi sự kiện chiêu mộ Narcus, sau đó hạ Eritz."},
    },
    "map-4-bm04-tragic-soldiers": {
        "title": {"en": "Map 4 (BM04) — Tragic Soldiers", "ja": "第4章 (BM04) — 哀しみの戦士たち", "vi": "Chương 4 (BM04) — Những chiến binh bi thương"},
        "objective": {"en": "Seize (5,18) with Runan (Loss if Runan or Enteh dies).", "ja": "リュナンで拠点(5,18)を制圧（リュナン・エンテ死亡で敗北）。", "vi": "Runan chiếm cứ điểm (5,18) (thua nếu Runan hoặc Enteh tử trận)."},
        "summary": {"en": "Mahter joins Turn 1, Raffin & Estelle arrive Turn 2, Vega joins by fighting/sparing him, and Enteh recruits Mel.", "ja": "1ターン目にマーテル、2ターン目にラフィンとエステルが加入。ヴェガやメル、ロジャーのイベントが発生。", "vi": "Mahter gia nhập lượt 1, Raffin & Esther tới lượt 2; Vega và Mel có sự kiện chiêu mộ quan trọng."},
    },
    "map-5-bm05-beyond-the-legend": {
        "title": {"en": "Map 5 (BM05) — Beyond the Legend", "ja": "第5章 (BM05) — 伝説の彼方", "vi": "Chương 5 (BM05) — Phía sau huyền thoại"},
        "objective": {"en": "Rout all enemies / Defeat Boss Dagon.", "ja": "敵の全滅／ボス・ダゴンの撃破。", "vi": "Tiêu diệt toàn bộ quân địch / Hạ thủ lĩnh Dagon."},
        "summary": {"en": "Zeek and Maruj join Turn 1; save Bishop Eisenbach's temple allies and visit the shrine to obtain Amulet & Warp/Starlight setup.", "ja": "ジークとマルジュが加入。アイゼンバッハ司祭の悲劇の後、敵を掃討する。", "vi": "Zeek và Maruj gia nhập đầu trận; giải cứu các đồng minh quanh thần điện và đánh bại Dagon."},
    },
    "map-6-bm06-across-the-river": {
        "title": {"en": "Map 6 (BM06) — Across the River", "ja": "第6章 (BM06) — 川を越えて", "vi": "Chương 6 (BM06) — Vượt sông"},
        "objective": {"en": "Defeat Boss Domes.", "ja": "ボス・ドメスの撃破。", "vi": "Đánh bại tướng Domes."},
        "summary": {"en": "Protect Mel Turn 2, recruit Norton via Sasha talk, and talk to Roger with Mel to recruit Roger.", "ja": "2ターン目にメルを保護し、サーシャでノートン、メルでロジャーを説得して仲間にする。", "vi": "Bảo vệ Mel ở lượt 2, dùng Sasha thu phục Norton và dùng Mel thuyết phục Roger gia nhập."},
    },
    "map-7-bm07-liberation-of-wellt": {
        "title": {"en": "Map 7 (BM07) — Liberation of Welt", "ja": "第7章 (BM07) — ウェルト解放", "vi": "Chương 7 (BM07) — Giải phóng Welt"},
        "objective": {"en": "Seize (3,4) with Runan (awards 20,000G).", "ja": "リュナンで拠点(3,4)を制圧（クリア報酬20,000G）。", "vi": "Runan chiếm cứ điểm (3,4) (thưởng 20.000G khi qua màn)."},
        "summary": {"en": "Deploy Bartz to recruit Tom, have Mel talk to Roger, unlock the Arena, and defeat General Berger before seizing Welt Castle.", "ja": "バーツでトムス、メルでロジャーを説得し、闘技場を活用しつつベルガー将軍を倒して王城を解放する。", "vi": "Đem Bartz chiêu mộ Tom, dùng Mel thuyết phục Roger, tận dụng Võ đài và hạ tướng Berger để giải phóng thành Welt."},
    },
    "map-8-bm08-holy-dragon-neuron": {
        "title": {"en": "Map 8 (BM08) — Holy Dragon Neuron", "ja": "第8章 (BM08) — 聖竜ニューロン", "vi": "Chương 8 (BM08) — Thánh Long Neuron"},
        "objective": {"en": "Seize (17,2) with Runan (Loss if Runan, Enteh, or Katri dies).", "ja": "リュナンで拠点(17,2)を制圧（リュナン・エンテ・カトリ死亡で敗北）。", "vi": "Runan chiếm cứ điểm (17,2) (thua nếu Runan, Enteh hoặc Katri tử trận)."},
        "summary": {"en": "Katri, Xeno, and Juni join against undead monsters; Holmes's arrival leads into the First Party Split.", "ja": "カトリ、ゼノ、ユニが魔物の群れに参戦。クリア後にホームズと合流し第1回部隊編成へ。", "vi": "Katri, Xeno và Juni gia nhập chiến đấu chống ma thú; kết thúc màn dẫn tới lần chia quân thứ nhất."},
    },
    "interlude-port-torus-first-party-split-post-map-8-pre-map-9": {
        "title": {"en": "Interlude — Port Torus & First Party Split", "ja": "幕間 — 港町トーラス・第1回部隊編成", "vi": "Chuyển tiếp — Cảng Torus & Chia quân lần 1"},
        "objective": {"en": "Divide forces between Runan (Maps 9–10, 17–19) and Holmes (Maps 11–16).", "ja": "リュナン隊（第9〜10・17〜19章）とホームズ隊（第11〜16章）に部隊を分割する。", "vi": "Chia lực lượng giữa đội Runan (Chương 9–10, 17–19) và đội Holmes (Chương 11–16)."},
        "summary": {"en": "Keep Enteh, Vega, Raffin, and Mahter with Runan; send Katri, Xeno, Juni, Barts/Plum, and Narsus's contacts to Holmes.", "ja": "リュナン側にはエンテやヴェガら主力、ホームズ側にはカトリ・プラム・育成枠を配分するのが定石。", "vi": "Giữ Enteh, Vega, Raffin cho Runan; chuyển Katri, Plum cùng các đơn vị cần luyện cấp sang đội Holmes."},
    },
    "map-9-bm90-not-bm09-two-paths": {
        "title": {"en": "Map 9 (BM90) — Two Paths", "ja": "第9章 (BM90) — 二つの道", "vi": "Chương 9 (BM90) — Hai ngả đường"},
        "objective": {"en": "Seize (23,2) with Runan.", "ja": "リュナンで拠点(23,2)を制圧。", "vi": "Runan chiếm cứ điểm (23,2)."},
        "summary": {"en": "Meriah joins pre-map with Starlight; recruit Narsus at the tavern if Map 3 House (20,7) was visited, and beware bridge drawbridge traps.", "ja": "メリエルがスターライト携行で加入。第3章条件を満たせばナルサスを酒場で仲間にできる。", "vi": "Meriel gia nhập trước trận với phép Starlight; thu phục Narcus ở quán rượu nếu đã ghé nhà ở Chương 3."},
    },
    "map-10-bm10-freedom-and-justice": {
        "title": {"en": "Map 10 (BM10) — Freedom and Justice", "ja": "第10章 (BM10) — 自由と正義", "vi": "Chương 10 (BM10) — Tự do và Công lý"},
        "objective": {"en": "Seize (21,21) with Runan.", "ja": "リュナンで拠点(21,21)を制圧。", "vi": "Runan chiếm cứ điểm (21,21)."},
        "summary": {"en": "Sharon and Billford join automatically; avoid killing Mintz (green/enemy) and rescue/talk to Lennie to recruit both Mintz & Lennie later.", "ja": "シャロンとビルフォードが加入。ミンツを倒さずレニーを救出すると後の加入につながる。", "vi": "Sharon và Billford gia nhập; tránh hạ Mintz và giữ an toàn cho Leonie để thu phục cả hai."},
    },
    "map-11-the-mage-of-leda-taurus-caves": {
        "title": {"en": "Map 11 (BM61) — The Mage of Leda / Taurus Caves", "ja": "第11章 (BM61) — レダの魔道士 / トーラス洞窟", "vi": "Chương 11 (BM61) — Pháp sư xứ Leda / Hang Taurus"},
        "objective": {"en": "Rout all enemies and defeat Yazam.", "ja": "敵の全滅・ヤーザムの撃破。", "vi": "Tiêu diệt toàn bộ quân địch và hạ Yazam."},
        "summary": {"en": "Holmes's first battle: recruit Samson Turn 1 and protect Alicia while clearing Taurus Caves.", "ja": "ホームズ隊初陣。サムソンが加入し、エリシャを守りながら洞窟のヤーザムを討つ。", "vi": "Trận đầu của Holmes: chiêu mộ Samson ở lượt 1, bảo vệ Alicia và đánh bại Yazam."},
    },
    "map-12-the-youth-from-brahd-mars-harbor": {
        "title": {"en": "Map 12 (BM65) — The Youth from Brahd / Mars Harbor", "ja": "第12章 (BM65) — ブラードの少年 / マルス港", "vi": "Chương 12 (BM65) — Thiếu niên xứ Brahd / Cảng Mars"},
        "objective": {"en": "Seize (7,7) with Holmes.", "ja": "ホームズで拠点(7,7)を制圧。", "vi": "Holmes chiếm cứ điểm (7,7)."},
        "summary": {"en": "Protect Attrom near the harbor vanguard and recruit him with Holmes; defeat Bandit Leader Maerhen.", "ja": "港前方のアトロムを守りホームズで話しかけて仲間にし、メルヘンを撃破する。", "vi": "Bảo vệ Attrom ở tiền tuyến cảng biển, dùng Holmes thu phục cậu và đánh bại Maerhen."},
    },
    "map-13-the-sea-serpent-of-senay": {
        "title": {"en": "Map 13 (BM106) — The Sea Serpent of Senay", "ja": "第13章 (BM106) — セネーの海蛇 / セネイの海竜", "vi": "Chương 13 (BM106) — Hải xà vùng Senay"},
        "objective": {"en": "Rout enemy ships and force Maerhen's withdrawal.", "ja": "敵艦の掃討とメルヘンの撤退。", "vi": "Quét sạch tàu địch và buộc Maerhen rút lui."},
        "summary": {"en": "Krisheena spawns on the enemy flagship and can be recruited (talk with Shigen/Holmes); steal or buy rare naval gear.", "ja": "クリシーヌが敵船に登場し会話で加入。海戦の狭路で敵艦を制圧する。", "vi": "Krisheena xuất hiện trên tàu địch và có thể được chiêu mộ; giao chiến trên cầu tàu hẹp."},
    },
    "map-14-holmes-the-hero-town-of-oaks": {
        "title": {"en": "Map 14 (BM55) — Holmes the Hero / Town of Oaks", "ja": "第14章 (BM55) — 勇者ホームズ / オークスの街", "vi": "Chương 14 (BM55) — Dũng sĩ Holmes / Thị trấn Oaks"},
        "objective": {"en": "Seize (2,3) with Holmes.", "ja": "ホームズで拠点(2,3)を制圧。", "vi": "Holmes chiếm cứ điểm (2,3)."},
        "summary": {"en": "Visit House (8,8) with Holmes or Barts to trigger Plum's Dancer awakening/rescue chain, plus secret shop & arena access.", "ja": "ホームズまたはバーツで民家(8,8)を訪ねるとプラムの踊り子イベントが進行する。", "vi": "Dùng Holmes hoặc Bartz ghé nhà (8,8) để kích hoạt sự kiện Vũ công của Plum cùng cửa hàng bí mật."},
    },
    "map-15-the-oasis-brahd": {
        "title": {"en": "Map 15 (BM104) — The Oasis Brahd", "ja": "第15章 (BM104) — オアシスの街 / オアシスブラード", "vi": "Chương 15 (BM104) — Ốc đảo Brahd"},
        "objective": {"en": "Complete town events/shopping and Seize (10,9).", "ja": "街でのイベント・買い物後に拠点(10,9)を制圧。", "vi": "Hoàn tất sự kiện, mua sắm trong thị trấn rồi chiếm (10,9)."},
        "summary": {"en": "Peaceful town chapter: Frau and Sun join, Renee & Lionheart introduce Brahd, and rare Arena/shops/forging are available.", "ja": "フラウとサンが加入。闘技場や貴重なショップが利用できる休息・買い物マップ。", "vi": "Màn thị trấn không giao tranh: Frau và San gia nhập, mở Võ đài và nhiều cửa hàng quý."},
    },
    "map-16-monsters-from-the-darkness-mermel-caves": {
        "title": {"en": "Map 16 (BM69) — Monsters from the Darkness / Mermel Caves", "ja": "第16章 (BM69) — 闇の魔獣 / メーメル洞窟", "vi": "Chương 16 (BM69) — Ma thú trong bóng tối / Hang Mermel"},
        "objective": {"en": "Rout all monsters and defeat Marmel Lord.", "ja": "魔物の全滅・メーメルのぬし撃破。", "vi": "Tiêu diệt toàn bộ ma thú và hạ Chúa tể hang Mermel."},
        "summary": {"en": "Battle undead and Gargoyles inside Mermel Caves; Marmel Lord drops the God Hand light tome and Elixir.", "ja": "洞窟内の魔物を殲滅し、メーメルのぬしからゴッドアハンドやエリクサーを入手する。", "vi": "Tiêu diệt ma thú trong hang Mermel và đoạt phép thánh God Hand cùng Elixir từ trùm."},
    },
    "map-17-warriors-of-the-plains-selba-plains": {
        "title": {"en": "Map 17 (BM11) — Warriors of the Plains / Selba Plains", "ja": "第17章 (BM11) — 草原の勇者 / セルバ草原", "vi": "Chương 17 (BM11) — Dũng sĩ thảo nguyên / Thảo nguyên Selba"},
        "objective": {"en": "Seize (4,3) with Runan.", "ja": "リュナンで拠点(4,3)を制圧。", "vi": "Runan chiếm cứ điểm (4,3)."},
        "summary": {"en": "Leonheart and Shirou aid Runan; recruit Mintz if Lennie survived Map 10 and visit the Plains villages.", "ja": "レオンハートとシロウが参戦。第10章の条件を満たしていればミンツの加入イベントが発生。", "vi": "Lionheart và Shirou xuất trận; có thể chiêu mộ Mintz nếu đã giữ an toàn cho Leonie ở Chương 10."},
    },
    "map-18-the-black-forest": {
        "title": {"en": "Map 18 (BM12) — The Black Forest", "ja": "第18章 (BM12) — 黒い森 / ルキノの森", "vi": "Chương 18 (BM12) — Rừng Đen / Rừng Lukino"},
        "objective": {"en": "Seize (14,10) with Runan.", "ja": "リュナンで拠点(14,10)を制圧。", "vi": "Runan chiếm cứ điểm (14,10)."},
        "summary": {"en": "General Barbarossa guards the castle gate (Solar Sword & Magic Shield); use Mintz/Enteh/Plum house events.", "ja": "バルバロッサ将軍が城門を守る難関マップ。ミンツやプラムのイベント回収も可能。", "vi": "Đại tướng Barbarossa trấn giữ cổng thành cùng thanh Solar Sword; kiểm tra các nhà sự kiện của Mintz và Plum."},
    },
    "map-19-a-chance-encounter": {
        "title": {"en": "Map 19 (BM92) — A Chance Encounter", "ja": "第19章 (BM92) — 巡り会い", "vi": "Chương 19 (BM92) — Cuộc tương phùng"},
        "objective": {"en": "Seize (6,12) with Runan.", "ja": "リュナンで拠点(6,12)を制圧。", "vi": "Runan chiếm cứ điểm (6,12)."},
        "summary": {"en": "King Lofal of Welt spawns Turn 1 and joins Runan with a Knight Crest.", "ja": "1ターン目にウェルト王ロファールが登場し、ナイトのあかしを携えて仲間になる。", "vi": "Quốc vương Lofal của Welt xuất hiện ở lượt 1 và gia nhập cùng vật phẩm Knight Crest."},
    },
    "map-20-frontier-battle": {
        "title": {"en": "Map 20 (BM25) — Frontier Battle", "ja": "第20章 (BM25) — 辺境の戦い", "vi": "Chương 20 (BM25) — Trận chiến biên thùy"},
        "objective": {"en": "Seize the western ruins (4,11) with Holmes.", "ja": "ホームズで西の遺跡(4,11)を制圧。", "vi": "Holmes chiếm tàn tích phía Tây (4,11)."},
        "summary": {"en": "Cross-map rush against dark mages and monsters to seize the western shrine before reinforcements overwhelm Holmes.", "ja": "闇魔道士と魔物の猛攻を突破し、ホームズで西の遺跡を制圧する。", "vi": "Vượt qua hắc pháp sư và ma thú để Holmes chiếm tàn tích phía Tây."},
    },
    "second-route-split-after-map-23-clear": {
        "title": {"en": "Interlude — Second Party Split (Post-Map 23)", "ja": "幕間 — 第2回部隊編成（第23章後）", "vi": "Chuyển tiếp — Chia quân lần 2 (Sau Chương 23)"},
        "objective": {"en": "Reassign units between Runan (Maps 24–26A/B) and Holmes (Maps 21–23 aftermath / 27–30).", "ja": "第23章クリア後にリュナン隊とホームズ隊を再編成する。", "vi": "Sắp xếp lại đội hình giữa Runan (Chương 24–26A/B) và Holmes (Chương 27–30)."},
        "summary": {"en": "Send Arkis (and Kreiss) to Runan for Rina's recruitment on Map 26A/B; prepare Holmes for naval & Morse Tower battles.", "ja": "リィナ加入のためアーキス（およびクライス）をリュナン隊へ移し、ホームズ隊は海戦・モースの塔へ備える。", "vi": "Chuyển Arkis (và Kreiss) sang đội Runan để cứu Rina ở Chương 26A/B; chuẩn bị đội Holmes cho hải chiến và Tháp Morse."},
    },
    "third-final-route-split-after-map-30-before-map-31-at-lazeri": {
        "title": {"en": "Interlude — Third (Final) Party Split at Lazeria", "ja": "幕間 — 第3回（最終）部隊編成（ラゼリア）", "vi": "Chuyển tiếp — Chia quân lần 3 (Cuối cùng) tại Lazeria"},
        "objective": {"en": "Final split before Maps 31–39 prior to the Map 40 convergence.", "ja": "最終決戦（第40章）合流前の最終部隊編成（第31〜39章）。", "vi": "Chia quân lần cuối cho chặng Chương 31–39 trước khi hợp quân tại Chương 40."},
        "summary": {"en": "Assign Letena's / Kreiss's / Zeek's / Kate's story pairings carefully, as Map 31–39 events check party membership.", "ja": "第31〜39章では所属部隊による専用イベント（ケイト救出、ジーク離脱など）が分岐する。", "vi": "Phân bổ kỹ các nhân vật có sự kiện riêng như Kate, Zeek hay Kreiss vì Chương 31–39 kiểm tra biên chế từng đội."},
    },
    "map-21-the-demon-dragon-kranion": {
        "title": {"en": "Map 21 (BM102) — The Demon Dragon Kranion", "ja": "第21章 (BM102) — 魔竜クラニオン", "vi": "Chương 21 (BM102) — Ma Long Kranion"},
        "objective": {"en": "Survive 5 turns, then rout all enemies.", "ja": "5ターン耐え抜き、その後敵を全滅させる。", "vi": "Cầm cự 5 lượt, sau đó tiêu diệt toàn bộ quân địch."},
        "summary": {"en": "Sennet, Tia, and Richard arrive as Turn 6 NPC guests against Kranion; loot all treasure chests before clearing.", "ja": "6ターン目にセネト、ティーエ、リチャードがNPC援軍として参戦。宝箱回収も忘れずに。", "vi": "Sennet, Tia và Richard xuất hiện chi viện ở lượt 6; nhớ mở hết rương báu trước khi diệt sạch địch."},
    },
    "map-22-old-general-zachariah": {
        "title": {"en": "Map 22 (BM108) — Old General Zachariah", "ja": "第22章 (BM108) — 老将ザカリア", "vi": "Chương 22 (BM108) — Lão tướng Zachariah"},
        "objective": {"en": "Defeat Boss Zachariah / clear all enemies.", "ja": "老将ザカリアの撃破・敵の全滅。", "vi": "Đánh bại Lão tướng Zachariah / quét sạch quân địch."},
        "summary": {"en": "Lionheart joins Holmes at start; recruit Zachariah by talking with Katri instead of killing him!", "ja": "開始時にレオンハートが加入。ザカリアは倒さずカトリで話しかけると仲間になる。", "vi": "Lionheart gia nhập đầu trận; dùng Katri nói chuyện để chiêu mộ Zachariah thay vì hạ ông."},
    },
    "map-23-tears-of-the-maiden": {
        "title": {"en": "Map 23 (BM103) — Tears of the Maiden", "ja": "第23章 (BM103) — 乙女の涙", "vi": "Chương 23 (BM103) — Giọt nước mắt Thánh nữ"},
        "objective": {"en": "Defeat Boss Ahab / clear all enemies.", "ja": "ボス・アハブの撃破・敵の全滅。", "vi": "Đánh bại tướng Ahab / quét sạch quân địch."},
        "summary": {"en": "Recruit Rishel, Narsus & Bud (if Map 3/9 flags met), and obtain the Master Sword drop from Ahab.", "ja": "リシュエル、ナルサス＆バドが加入可能。アハブはマスターソードをドロップする。", "vi": "Chiêu mộ Rishel cùng Narcus & Bud (nếu đạt điều kiện), đoạt kiếm Master Sword từ Ahab."},
    },
    "map-24-the-river-of-leeve-leeve-river": {
        "title": {"en": "Map 24 (BM13) — The River of Reeve", "ja": "第24章 (BM13) — リーヴェの大河", "vi": "Chương 24 (BM13) — Đại hà Reeve"},
        "objective": {"en": "Seize the gate (23,22) with Runan.", "ja": "リュナンで城門(23,22)を制圧。", "vi": "Runan chiếm cổng thành (23,22)."},
        "summary": {"en": "Assault across bridges under ballista and mage fire; Dorm spawns Turn 5 dropping a Magic Shield.", "ja": "バリスタと魔道士の砲火を掻い潜り橋を渡る。5ターン目に出現するドルムがまほうのたてを落とす。", "vi": "Vượt cầu dưới hỏa lực máy bắn đá và pháp sư; Dorm xuất hiện lượt 5 rơi Khiên Ma Thuật."},
    },
    "map-25-desert-storm": {
        "title": {"en": "Map 25 (BM28) — Desert Storm", "ja": "第25章 (BM28) — 砂漠の嵐", "vi": "Chương 25 (BM28) — Bão cát sa mạc"},
        "objective": {"en": "Seize EITHER North Castle (24,2) -> Map 26A OR South Castle (22,21) -> Map 26B.", "ja": "北城(24,2)制圧で第26章Aへ、南城(22,21)制圧で第26章Bへ分岐。", "vi": "Chiếm thành Bắc (24,2) sang Chương 26A hoặc thành Nam (22,21) sang Chương 26B."},
        "summary": {"en": "Seizing North vs South branches between Map 26A and 26B; Shigen's secret Leteena/Sierra notes apply here.", "ja": "どちらの城を制圧するかで次章が26A/26Bに分岐。砂漠移動に強い飛行・魔道ユニットが活躍。", "vi": "Chọn chiếm thành Bắc hay Nam sẽ quyết định nhánh 26A hay 26B; đơn vị bay và pháp sư rất lợi thế trên cát."},
    },
    "map-26a-ghost-operation": {
        "title": {"en": "Map 26A (BM16) — Ghost Operation", "ja": "第26章A (BM16) — 幽霊作戦", "vi": "Chương 26A (BM16) — Chiến dịch Bóng ma"},
        "objective": {"en": "Seize Castle Gate (23,13) with Runan.", "ja": "リュナンで城門(23,13)を制圧。", "vi": "Runan chiếm cổng thành (23,13)."},
        "summary": {"en": "Visit House (7,6) with Arkis or Kreiss to recruit Rina; defeat Rentzen (use Vega for special Shramm clash).", "ja": "アーキスかクライスで民家(7,6)を訪ねてリィナを仲間にし、レンツェンを撃破する。", "vi": "Dùng Arkis hoặc Kreiss ghé nhà (7,6) chiêu mộ Rina; hạ Rentzen (có đối thoại đặc biệt với Vega)."},
    },
    "map-26b-the-black-scion": {
        "title": {"en": "Map 26B (BM19) — The Black Scion", "ja": "第26章B (BM19) — 黒い貴公子", "vi": "Chương 26B (BM19) — Hắc Công tử"},
        "objective": {"en": "Seize Throne (8,3) with Runan.", "ja": "リュナンで玉座(8,3)を制圧。", "vi": "Runan chiếm ngai vàng (8,3)."},
        "summary": {"en": "Castle infiltration route: rescue Rina from the eastern prison cell with Arkis and defeat Prince Rentzen.", "ja": "城内突入ルート。東の牢屋にいるリィナをアーキスで救出し、レンツェン王子を撃破する。", "vi": "Nhánh đột kích nội thành: giải cứu Rina ở phòng giam phía Đông bằng Arkis và đánh bại Rentzen."},
    },
    "map-27-the-lion-of-the-sea": {
        "title": {"en": "Map 27 (BM112) — The Lion of the Sea", "ja": "第27章 (BM112) — シーライオン", "vi": "Chương 27 (BM112) — Sư tử Biển cả"},
        "objective": {"en": "Rout all enemies and open all 4 ship chests.", "ja": "敵の全滅および船内の宝箱4つの回収。", "vi": "Tiêu diệt toàn bộ quân địch và mở cả 4 rương trên tàu."},
        "summary": {"en": "Mandatory Holmes + Shigen naval boarding battle against Sergeant Bismarck across linked vessels.", "ja": "ホームズとシゲンが強制出撃。連結された敵艦でビスマルク部隊を制圧し宝箱を回収する。", "vi": "Holmes và Shigen bắt buộc xuất trận trên boong tàu liên hoàn đối đầu đội quân của Bismarck."},
    },
    "map-28-the-naval-battle-of-granada": {
        "title": {"en": "Map 28 (BM107) — The Naval Battle of Granada", "ja": "第28章 (BM107) — グラナダ海戦", "vi": "Chương 28 (BM107) — Hải chiến Granada"},
        "objective": {"en": "Defeat Boss Praeva.", "ja": "ボス・プラエバの撃破。", "vi": "Đánh bại tướng Praeva."},
        "summary": {"en": "Heavy naval engagement off Granada; General Praeva drops a 70-use Master Sword.", "ja": "グラナダ沖の大海戦。プラエバ将軍がマスターソード(70)をドロップする。", "vi": "Đại hải chiến ngoài khơi Granada; tướng Praeva rơi thanh Master Sword 70 lần dùng."},
    },
    "map-29-flag-of-the-sea-lion": {
        "title": {"en": "Map 29 (BM105) — Flag of the Sea Lion", "ja": "第29章 (BM105) — 海獅子の旗", "vi": "Chương 29 (BM105) — Ngọn cờ Hải Sư"},
        "objective": {"en": "Seize Castle Gate (5,3) with Holmes.", "ja": "ホームズで城門(5,3)を制圧。", "vi": "Holmes chiếm cổng thành (5,3)."},
        "summary": {"en": "Renee joins Turn 1 with her Warp Staff; break through Shion's Dragon Knights to reclaim Granada.", "ja": "1ターン目にレネがワープの杖を持って加入。シオンの竜騎士団を突破しグラナダを奪還する。", "vi": "Renee gia nhập ở lượt 1 với gậy Warp; phá vỡ phòng tuyến Kỵ sĩ Rồng của Shion để tái chiếm Granada."},
    },
    "map-30-the-legendary-swordsman": {
        "title": {"en": "Map 30 (BM76) — The Legendary Swordsman", "ja": "第30章 (BM76) — 伝説の剣士", "vi": "Chương 30 (BM76) — Kiếm sĩ huyền thoại"},
        "objective": {"en": "Seize Castle (23,3) with Holmes.", "ja": "ホームズで拠点(23,3)を制圧。", "vi": "Holmes chiếm thành (23,3)."},
        "summary": {"en": "Fight past dark mages and Guardian to clear the temple; Master Swordsman Yoda joins on clear.", "ja": "闇魔道士とガーディアンを倒して制圧すると、剣聖ヨーダが仲間になる。", "vi": "Đánh bại các hắc pháp sư và Guardian để chiêu mộ Kiếm thánh Yoda sau khi qua màn."},
    },
    "map-31-traitor": {
        "title": {"en": "Map 31 (BM79) — Traitor...", "ja": "第31章 (BM79) — 裏切り者…", "vi": "Chương 31 (BM79) — Kẻ phản bội..."},
        "objective": {"en": "Rout all enemies (Zeek departs / retreats).", "ja": "敵の全滅（ジーク離脱イベント）。", "vi": "Tiêu diệt toàn bộ quân địch (sự kiện Zeek phản bội/rút lui)."},
        "summary": {"en": "Zeek betrays the army if in Holmes's squad; Sierra joins if not yet recruited. Watch Kate's Turn 12 event.", "ja": "ジークの離脱とシエラ加入（未加入時）が発生。12ターン目のケイトの離脱にも注意。", "vi": "Zeek rời đội ngũ nếu theo Holmes; Sierra gia nhập nếu chưa thu phục trước đó. Chú ý sự kiện của Kate."},
    },
    "map-32-temple-of-salia": {
        "title": {"en": "Map 32 (BM78) — Temple of Salia", "ja": "第32章 (BM78) — サリアの神殿", "vi": "Chương 32 (BM78) — Thần điện Salia"},
        "objective": {"en": "Seize (18,8) with Holmes.", "ja": "ホームズで拠点(18,8)を制圧。", "vi": "Holmes chiếm cứ điểm (18,8)."},
        "summary": {"en": "Ascend the Temple of Salia against dark bishops and summoners to unlock the inner sanctum.", "ja": "召喚師や闇司祭が待ち受けるサリアの神殿を攻略し、奥殿への道を開く。", "vi": "Tiến công Thần điện Salia chống lại các tư tế hắc ám và triệu hồi sư để mở đường vào nội điện."},
    },
    "map-33-sacred-sword-salia": {
        "title": {"en": "Map 33 (BM30) — Sacred Sword Salia", "ja": "第33章 (BM30) — 聖剣サリア", "vi": "Chương 33 (BM30) — Thánh kiếm Salia"},
        "objective": {"en": "Defeat Baal and trigger Pedestal (4,3) with Holmes.", "ja": "バールを撃破し、ホームズで祭壇(4,3)に到達する。", "vi": "Hạ Baal và đưa Holmes tới bệ thờ (4,3)."},
        "summary": {"en": "Defeat Baal and have Holmes examine pedestal (4,3) to awaken the Sacred Sword Salia.", "ja": "バールを倒して祭壇(4,3)を調べ、ホームズが聖剣サリアを覚醒させる。", "vi": "Đánh bại Baal rồi đưa Holmes chạm bệ thờ (4,3) để thức tỉnh Thánh kiếm Salia."},
    },
    "map-34-total-war": {
        "title": {"en": "Map 34 (BM17) — Total War", "ja": "第34章 (BM17) — 総力戦", "vi": "Chương 34 (BM17) — Tổng lực chiến"},
        "objective": {"en": "Seize (20,7) with Runan.", "ja": "リュナンで拠点(20,7)を制圧。", "vi": "Runan chiếm cứ điểm (20,7)."},
        "summary": {"en": "Large-scale Canaan assault; Mintz can talk to Hagaru when he spawns on Turn 10.", "ja": "カナン軍との総力戦。10ターン目に出現するハガルにミンツで話しかけて仲間にできる。", "vi": "Đại chiến tổng lực với quân Canaan; dùng Mintz thu phục Hagar khi ông xuất hiện ở lượt 10."},
    },
    "map-35-julius": {
        "title": {"en": "Map 35 (BM18) — Julius...", "ja": "第35章 (BM18) — ジュリアス…", "vi": "Chương 35 (BM18) — Julius..."},
        "objective": {"en": "Defeat Prince Julius OR survive to Turn 63.", "ja": "ユリウス王子を撃破、または63ターンまで耐え抜く。", "vi": "Đánh bại Hoàng tử Julius hoặc cầm cự tới lượt 63."},
        "summary": {"en": "Confront Dragon Lord Julius wielding Canaan's Holy Sword and Theodora's reinforcements.", "ja": "聖剣カナンを振るう竜王ユリウスとテオドラの援軍に立ち向かう決戦。", "vi": "Đối đầu Long Vương Julius cầm Thánh kiếm Canaan cùng quân chi viện của Theodora."},
    },
    "map-36-city-of-love-sorrow": {
        "title": {"en": "Map 36 (BM29) — City of Love & Sorrow", "ja": "第36章 (BM29) — 愛と悲しみの街", "vi": "Chương 36 (BM29) — Thành phố của Yêu thương & Bi thương"},
        "objective": {"en": "Phase 1: Seize shrine (9,8) with Runan; Phase 2: Defeat Ernst.", "ja": "前半：リュナンで神殿(9,8)を制圧／後半：エルンスト撃破。", "vi": "Giai đoạn 1: Runan chiếm đền (9,8); Giai đoạn 2: Hạ Ernst."},
        "summary": {"en": "Enteh briefly departs Turn 1 and returns transformed upon seizing the shrine; defeat Ernst in Phase 2.", "ja": "1ターン目にエンテが一時離脱し、神殿制圧後に転生して復帰。後半はエルンストとの対決。", "vi": "Enteh tạm rời ở lượt 1 và trở lại sau khi chiếm đền; giai đoạn 2 đối đầu Ernst."},
    },
    "map-37-sacred-sword-reeve": {
        "title": {"en": "Map 37 (BM21) — Sacred Sword Reeve", "ja": "第37章 (BM21) — 聖剣リーヴェ", "vi": "Chương 37 (BM21) — Thánh kiếm Reeve"},
        "objective": {"en": "Trigger Pedestal (4,3) with Runan to awaken Sacred Sword Reeve.", "ja": "リュナンで祭壇(4,3)に到達し聖剣リーヴェを覚醒させる。", "vi": "Runan chạm bệ thờ (4,3) để thức tỉnh Thánh kiếm Reeve."},
        "summary": {"en": "Clear the temple defenders and let Runan claim the Sacred Sword Reeve at the northern altar.", "ja": "神殿の守護者を突破し、リュナンが聖剣リーヴェを入手する。", "vi": "Vượt qua quân thủ vệ thần điện để Runan nhận Thánh kiếm Reeve tại bệ thờ."},
    },
    "map-38-fading-life": {
        "title": {"en": "Map 38 (BM32) — Fading Life", "ja": "第38章 (BM32) — 消えゆく命", "vi": "Chương 38 (BM32) — Sinh mệnh tàn phai"},
        "objective": {"en": "Defeat Ezrel (13,12) and reach exit (15,12) with Holmes.", "ja": "エズレル(13,12)を撃破し、ホームズで出口(15,12)へ到達。", "vi": "Hạ Ezrael (13,12) và đưa Holmes tới lối ra (15,12)."},
        "summary": {"en": "Rescue Kate if she is in Holmes's group, defeat dark bishop Ezrel, and escape the crumbling chamber.", "ja": "ホームズ隊にケイトがいればここで救出。闇司祭エズレルを倒して脱出する。", "vi": "Giải cứu Kate nếu cô thuộc đội Holmes, đánh bại hắc tư tế Ezrael và thoát khỏi mật thất."},
    },
    "map-39-within-the-darkness": {
        "title": {"en": "Map 39 (BM31) — Within the Darkness...", "ja": "第39章 (BM31) — 闇の中に…", "vi": "Chương 39 (BM31) — Trong màn đêm..."},
        "objective": {"en": "Defeat Zeek.", "ja": "ジークの撃破。", "vi": "Đánh bại Zeek."},
        "summary": {"en": "Face fallen knight Zeek and Draco Zombies; rescue Kate if she was assigned to Runan's group.", "ja": "闇に堕ちたジークと竜ゾンビとの戦い。リュナン隊にケイトがいればここで救出する。", "vi": "Chạm trán kỵ sĩ sa ngã Zeek cùng đàn Rồng Xác Sống; giải cứu Kate nếu cô thuộc đội Runan."},
    },
    "map-40-evil-god-and-goddess": {
        "title": {"en": "Map 40 (BM27) — Evil God and Goddess", "ja": "第40章 (BM27) — 邪神と女神", "vi": "Chương 40 (BM27) — Tà thần và Nữ thần"},
        "objective": {"en": "Defeat Guenchaos and Evil God Gerxel before Turn 20.", "ja": "20ターン以内にグエンカオスおよび邪神ガーゼルを撃破。", "vi": "Đánh bại Guenchaos và Tà thần Gerxel trước lượt 20."},
        "summary": {"en": "Runan & Holmes unite with Sennet and Tia; use the 4 Holy Swords/Maidens to shatter Gerxel's dark seal.", "ja": "リュナン隊とホームズ隊が合流し、セネトとティーエも参戦。4本の聖剣で邪神ガーゼルを討つ最終決戦。", "vi": "Hai đạo quân Runan và Holmes hợp lực cùng Sennet và Tia; dùng Tứ đại Thánh kiếm tiêu diệt Tà thần Gerxel."},
    },
}

# ROM-grounded relationship categories for all 127 directional pairs from SLPS_031.77 FO 0xACF84
RELATIONSHIP_PAIR_TYPES: dict[frozenset[int], str] = {
    frozenset({1, 37}): "comrade",    # Runan <-> Holmes
    frozenset({1, 3}): "retainer",    # Runan <- Kreiss
    frozenset({1, 4}): "retainer",    # Runan <- Arkis
    frozenset({1, 5}): "comrade",     # Runan <- Sasha
    frozenset({37, 2}): "retainer",   # Holmes <- Garo
    frozenset({37, 29}): "comrade",   # Holmes <- Xeno
    frozenset({38, 156}): "lover",    # Shigen <-> Sierra
    frozenset({38, 37}): "comrade",   # Shigen <- Holmes
    frozenset({38, 69}): "family",    # Shigen <-> Yoda (father/son)
    frozenset({38, 9}): "rival",      # Shigen <-> Julia (fellow disciples / sword rivals)
    frozenset({10, 7}): "comrade",    # Enteh <- Maruj
    frozenset({10, 8}): "retainer",   # Enteh <- Bartz
    frozenset({10, 15}): "comrade",   # Enteh <- Martel
    frozenset({10, 22}): "comrade",   # Enteh <-> Meriel
    frozenset({10, 65}): "comrade",   # Enteh <- Plum
    frozenset({20, 29}): "comrade",   # Katri <-> Xeno
    frozenset({20, 146}): "comrade",  # Katri <- Maerchen
    frozenset({20, 85}): "comrade",   # Katri <- Attrom
    frozenset({20, 88}): "retainer",  # Katri <- Zachariah (guardian)
    frozenset({20, 53}): "comrade",   # Katri <-> Juni
    frozenset({3, 31}): "lover",      # Kreiss <-> Letena
    frozenset({3, 4}): "comrade",     # Kreiss <-> Arkis
    frozenset({4, 36}): "lover",      # Arkis <-> Lina
    frozenset({36, 3}): "comrade",    # Lina <- Kreiss
    frozenset({43, 31}): "sibling",   # Ezekiel <-> Letena
    frozenset({68, 5}): "family",     # Raphael/Lofal <-> Sasha (father/daughter)
    frozenset({68, 6}): "retainer",   # Raphael/Lofal <- Kate
    frozenset({5, 6}): "retainer",    # Sasha <-> Kate
    frozenset({5, 45}): "retainer",   # Sasha <-> Raffin
    frozenset({5, 19}): "retainer",   # Sasha <- Norton
    frozenset({5, 74}): "comrade",    # Sasha <- Raquel
    frozenset({45, 40}): "retainer",  # Raffin <-> Esther
    frozenset({45, 41}): "comrade",   # Raffin <-> Sharon
    frozenset({65, 8}): "sibling",    # Plum <-> Bartz
    frozenset({65, 17}): "comrade",   # Plum <- Tom
    frozenset({8, 17}): "comrade",    # Bartz <- Tom
    frozenset({69, 9}): "retainer",   # Yoda <-> Julia (master/disciple)
    frozenset({11, 19}): "rival",     # Lionel <-> Norton
    frozenset({32, 13}): "comrade",   # Bud <-> Narcus
    frozenset({32, 35}): "lover",     # Bud <-> Rishel
    frozenset({34, 15}): "sibling",   # Frau <-> Martel
    frozenset({34, 73}): "sibling",   # Frau <-> Verna
    frozenset({15, 73}): "sibling",   # Martel <-> Verna
    frozenset({34, 33}): "comrade",   # Frau <-> San
    frozenset({29, 53}): "comrade",   # Xeno <- Juni
    frozenset({7, 21}): "sibling",    # Maruj <-> Mel
    frozenset({7, 83}): "comrade",    # Maruj <- Alfred
    frozenset({35, 22}): "sibling",   # Rishel <-> Meriel
    frozenset({35, 10}): "comrade",   # Rishel <- Enteh
    frozenset({30, 22}): "comrade",   # Renee <-> Meriel
    frozenset({30, 25}): "retainer",  # Renee <-> Lionheart
    frozenset({30, 85}): "sibling",   # Renee <-> Attrom
    frozenset({28, 23}): "lover",     # Mintz <-> Leonie
    frozenset({28, 77}): "comrade",   # Mintz <-> Hagar
    frozenset({28, 131}): "comrade",  # Silva <- Mintz
    frozenset({25, 23}): "retainer",  # Lionheart <- Leonie
    frozenset({25, 27}): "retainer",  # Lionheart <-> Shirou
    frozenset({41, 24}): "lover",     # Sharon <- Billford
    frozenset({85, 75}): "comrade",   # Attrom <-> Lyria
    frozenset({48, 73}): "retainer",  # Neyfa <- Verna
    frozenset({48, 47}): "sibling",   # Neyfa <- Sennet
    frozenset({72, 83}): "lover",     # Alicia <-> Alfred
    frozenset({44, 74}): "sibling",   # Luca <-> Raquel
    frozenset({129, 49}): "lover",    # Richard <- Tia
    frozenset({47, 49}): "family",    # Sennet <-> Tia
    frozenset({47, 73}): "retainer",  # Sennet <- Verna
    frozenset({127, 84}): "lover",    # Katrina <- Samson
    frozenset({18, 21}): "lover",     # Roger <-> Mel
    frozenset({21, 83}): "comrade",   # Mel <- Alfred
    frozenset({170, 171}): "comrade",
    frozenset({170, 172}): "comrade",
    frozenset({170, 173}): "comrade",
    frozenset({170, 174}): "comrade",
    frozenset({171, 172}): "comrade",
    frozenset({171, 173}): "comrade",
    frozenset({171, 174}): "comrade",
    frozenset({172, 173}): "comrade",
    frozenset({172, 174}): "comrade",
    frozenset({173, 174}): "comrade",
}


# ---------------------------------------------------------------------------
# Walkthrough HTML Extractor (Migrating verified ROM walkthrough/index.html)
# ---------------------------------------------------------------------------
def rewrite_asset_paths(html_str: str) -> str:
    """Rewrite ../extracted/base/...png references to assets/...webp."""
    def repl(m: re.Match) -> str:
        rel = m.group(1)
        rel = re.sub(r"\.png$", ".webp", rel, flags=re.I)
        return f'src="assets/{rel}"'
    return re.sub(r'src="\.\./extracted/base/([^"]+)"', repl, html_str)


def parse_walkthrough_html(html_path: pathlib.Path) -> dict[str, Any]:
    raw = html_path.read_text("utf-8")

    # 1. Extract Overview flow & intro
    ov_m = re.search(r'id="tab-overview"[^>]*>(.*?)(?=<section class="tabpane")', raw, re.S)
    overview_html = rewrite_asset_paths(ov_m.group(1).strip()) if ov_m else ""

    # 2. Extract all chapter / interlude / ending cards from tab-chapters
    ch_m = re.search(r'id="tab-chapters"[^>]*>(.*?)(?=<section class="tabpane")', raw, re.S)
    chapters: list[dict[str, Any]] = []
    endings_html = ""
    if ch_m:
        tc = ch_m.group(1)
        end_idx = tc.find('id="act-endings"')
        if end_idx > 0:
            endings_chunk = tc[end_idx:]
            endings_html = rewrite_asset_paths(endings_chunk)
            tc_main = tc[:end_idx]
        else:
            tc_main = tc

        card_pat = re.compile(
            r'<details class="card([^"]*)" id="([^"]+)"([^>]*)>\s*'
            r'<summary><div class="sum-main"><span class="ct">(.*?)</span>'
            r'(?:<span class="cobj">(.*?)</span>)?</div>'
            r'<div class="sum-badges">(.*?)</div></summary>\s*'
            r'<div class="cb">(.*?)</div>\s*</details>',
            re.S,
        )
        for cls_extra, cid, attrs, ct_html, cobj_html, badges_html, body_html in card_pat.findall(tc_main):
            route_m = re.search(r'data-route="([^"]+)"', attrs)
            map_m = re.search(r'data-map="([^"]+)"', attrs)
            bm_m = re.search(r'\b(BM\d+[A-Z]?)\b', ct_html + " " + badges_html)
            title_clean = html.unescape(re.sub(r"<[^>]+>", "", ct_html)).strip()
            obj_clean = html.unescape(re.sub(r"<[^>]+>", "", cobj_html or "")).strip()
            badges = [html.unescape(b).strip() for b in re.findall(r">([^<]+)<", badges_html) if b.strip()]

            # Extract clean proseHtml starting from first <div class="sblk"> or <div class="prose">
            sblk_idx = body_html.find('<div class="sblk')
            if sblk_idx >= 0:
                prose_raw = body_html[sblk_idx:]
                opens = len(re.findall(r"<div\b", prose_raw))
                closes = len(re.findall(r"</div>", prose_raw))
                if opens > closes:
                    prose_raw = prose_raw + ("</div>" * (opens - closes))
            else:
                prose_raw = body_html
            prose_html = rewrite_asset_paths(prose_raw)

            portraits = re.findall(r'extracted/base/sprites/portraits/(EF\d+)/portrait\.png', body_html)
            map_img_m = re.search(r'extracted/base/maps/([^"]+\.png)', body_html)

            tri = CHAPTER_TRILINGUAL.get(cid, {})
            title_loc = tri.get("title", {"en": title_clean, "ja": title_clean, "vi": title_clean})
            obj_loc = tri.get("objective", {"en": obj_clean, "ja": obj_clean, "vi": obj_clean})
            summary_loc = tri.get("summary", {"en": obj_clean or title_clean, "ja": obj_clean or title_clean, "vi": obj_clean or title_clean})

            chapters.append(
                {
                    "id": cid,
                    "kind": "map" if "mapcard" in cls_extra else "interlude",
                    "route": route_m.group(1) if route_m else "Story",
                    "mapNum": int(map_m.group(1)) if map_m and map_m.group(1).isdigit() else None,
                    "mapId": bm_m.group(1) if bm_m else (map_img_m.group(1).replace(".png", "") if map_img_m else None),
                    "title": title_loc,
                    "objective": obj_loc,
                    "summary": summary_loc,
                    "badges": badges,
                    "portraits": sorted(set(portraits)),
                    "proseHtml": prose_html,
                }
            )

    # 3. Extract Ending Slides list from endings_html
    ending_slides = []
    for idx_s, (slide_path, cap) in enumerate(
        re.findall(r'src="assets/(backgrounds/ending_slides/[^"]+)"[^>]*>.*?<figcaption[^>]*>(.*?)</figcaption>', endings_html, re.S)
    ):
        cap_en = html.unescape(re.sub(r"<[^>]+>", "", cap)).strip()
        ending_slides.append(
            {
                "image": slide_path,
                "caption": {
                    "en": cap_en,
                    "ja": f"エンディングスライド #{idx_s:02d}",
                    "vi": f"Ảnh kết thúc #{idx_s:02d}",
                },
            }
        )

    # 4. Extract Playable Roster (62) from <article class="rcard"> in tab-roster
    ros_m = re.search(r'id="tab-roster"[^>]*>(.*?)(?=<section class="tabpane")', raw, re.S)
    roster_rows: list[dict[str, Any]] = []
    if ros_m:
        for idx_r, rbody in enumerate(re.findall(r'<article class="rcard"[^>]*>(.*?)</article>', ros_m.group(1), re.S), start=1):
            cid_m = re.search(r"ID #(\d+)", rbody)
            port_m = re.search(r'portraits/(EF\d+)/', rbody)
            name_m = re.search(r"<strong>(.*?)</strong>", rbody)
            ja_m = re.search(r'class="rc-jp">(.*?)</span>', rbody)
            cls_m = re.search(r'class="chip cls">(.*?)</span>', rbody, re.S)
            join_m = re.search(r"<div><b>Join:</b>\s*(.*?)</div>", rbody, re.S)
            prom_m = re.search(r"<div><b>Promote:</b>\s*(.*?)</div>", rbody, re.S)
            skills_m = re.search(r"<div><b>Skills:</b>\s*(.*?)</div>", rbody, re.S)
            gear_m = re.search(r"<div><b>Gear:</b>\s*(.*?)</div>", rbody, re.S)
            notes_parts = [p for p in (
                f"<b>Skills:</b> {skills_m.group(1).strip()}" if skills_m else "",
                f"<b>Gear:</b> {gear_m.group(1).strip()}" if gear_m else "",
            ) if p]
            roster_rows.append(
                {
                    "order": idx_r,
                    "charId": int(cid_m.group(1)) if cid_m else None,
                    "portraitId": port_m.group(1) if port_m else None,
                    "nameEn": html.unescape(name_m.group(1)).strip() if name_m else "",
                    "nameJa": html.unescape(ja_m.group(1)).strip() if ja_m else "",
                    "baseClassHtml": cls_m.group(1).strip() if cls_m else "",
                    "joinHtml": join_m.group(1).strip() if join_m else "",
                    "promotionHtml": prom_m.group(1).strip() if prom_m else "",
                    "notesHtml": " &bull; ".join(notes_parts),
                }
            )

    # 5. Extract World, Secrets, Audit panes
    def extract_pane(pane_id: str) -> str:
        pm = re.search(rf'id="{pane_id}"[^>]*>(.*?)(?=<section class="tabpane"|</main>)', raw, re.S)
        return rewrite_asset_paths(pm.group(1).strip()) if pm else ""

    return {
        "overviewHtml": overview_html,
        "chapters": chapters,
        "endingSlides": ending_slides,
        "endingsHtml": endings_html,
        "roster": roster_rows,
        "worldHtml": extract_pane("tab-world"),
        "secretsHtml": extract_pane("tab-secrets"),
        "auditHtml": extract_pane("tab-audit"),
    }


# ---------------------------------------------------------------------------
# Skill Registry (1:1 SLPS_031.77 + B.BIN 32 Skills)
# ---------------------------------------------------------------------------
SKILLS_META = [
    (0, "earth_saint", "Earth Saint", "地の聖星", "Địa Thánh Tinh", "0x00000001", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Negates terrain avoid and guarantees a critical hit.",
     "地形回避効果を無視し、必殺の一撃を放つ。",
     "Bỏ qua né tránh địa hình và chắc chắn đánh chí mạng."),
    (1, "dragon_saint", "Dragon Saint", "竜の聖星", "Long Thánh Tinh", "0x00000002", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Executes 5 consecutive physical strikes.",
     "5回連続で物理攻撃を行う。",
     "Thực hiện 5 đòn tấn công vật lý liên tiếp."),
    (2, "heaven_saint", "Heaven Saint", "天の聖星", "Thiên Thánh Tinh", "0x00000004", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Drains HP equal to damage dealt.",
     "与えたダメージ分だけ自身のHPを回復する。",
     "Hút HP bằng lượng sát thương gây ra."),
    (3, "geomancy", "Geomancy", "風水", "Phong Thủy", "0x00000008", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Ignores defender's defense.",
     "相手の防御力を無視して攻撃する。",
     "Bỏ qua phòng thủ của đối phương."),
    (4, "blazing_wind", "Blazing Wind", "烈風", "Liệt Phong", "0x00000010", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Melee physical attack guarantees a critical hit.",
     "近接物理攻撃時に必殺の一撃を放つ。",
     "Đòn cận chiến vật lý chắc chắn gây chí mạng."),
    (5, "gale", "Gale", "疾風", "Tật Phong", "0x00000020", "CombatPassive", "Defender AS > Attacker AS",
     "Strikes first when defending if able to counter and faster than attacker.",
     "反撃可能かつ相手より攻撃速度が高い場合、先制攻撃する。",
     "Phản công trước nếu có thể đáp trả và tốc độ cao hơn kẻ tấn công."),
    (6, "big_shield", "Big Shield", "大盾", "Đại Thuẫn", "0x00000040", "CombatProc", "Def.Lv%",
     "Reduces incoming physical damage by 20.",
     "受ける物理ダメージを20軽減する。",
     "Giảm 20 sát thương vật lý nhận vào."),
    (7, "awareness", "Awareness", "見切り", "Nhìn Thấu", "0x00000080", "CombatPassive", "Always active",
     "Negates incoming critical hits and suppresses opponent combat proc skills.",
     "敵の必殺攻撃および戦闘発動スキルを無効化する。",
     "Vô hiệu hóa đòn chí mạng và khóa kỹ năng kích hoạt của đối thủ."),
    (8, "life_or_death", "Life or Death", "死生の技", "Tử Sinh", "0x00000100", "CombatPassive", "+floor(100*(MaxHP-HP)/MaxHP)% Crit",
     "Increases Critical rate proportionally to missing HP.",
     "減少しているHPの割合に応じて必殺率が上昇する。",
     "Tăng tỷ lệ chí mạng tỷ lệ thuận với lượng HP đã mất."),
    (9, "continue", "Continue", "連続", "Liên Tiếp", "0x00000200", "CombatProc", "max(0, AS)%",
     "Performs 2 strikes in a single attack.",
     "1回の攻撃で2回連続攻撃を行う。",
     "Tấn công 2 lần liên tiếp trong một lượt đánh."),
    (10, "rising_dragon", "Rising Dragon", "昇竜", "Thăng Long", "0x00000400", "CombatProc", "max(0, Atk.Skl - Def.Skl) + 3%",
     "Own-phase melee physical attack triples attack power.",
     "自軍フェイズの近接物理攻撃時、攻撃力が3倍になる。",
     "Đòn cận chiến vật lý ở lượt mình tăng gấp 3 lần sức tấn công."),
    (11, "steal", "Steal", "盗む", "Ăn Trộm", "0x00000800", "MapAction", "Command",
     "Steals unequipped items from adjacent targets.",
     "隣接する敵から装備していないアイテムを盗む。",
     "Đánh cắp vật phẩm chưa trang bị từ mục tiêu liền kề."),
    (12, "warp", "Warp", "ワープ", "Dịch Chuyển", "0x00001000", "MapAction", "Command",
     "Teleports across the map.",
     "マップ上の別の場所へ瞬間移動する。",
     "Dịch chuyển tức thời tới ô khác trên bản đồ."),
    (13, "dance", "Dance", "おどる", "Múa", "0x00002000", "MapAction", "Command",
     "Refreshes an adjacent ally's turn.",
     "隣接する味方1人を再行動させる。",
     "Giúp một đồng minh liền kề hành động thêm lần nữa."),
    (14, "sing", "Sing", "うたう", "Hát", "0x00004000", "MapAction", "Command",
     "Refreshes adjacent allies via song.",
     "歌によって隣接する味方を再行動させる。",
     "Khôi phục lượt hành động cho đồng minh liền kề bằng tiếng hát."),
    (15, "summon", "Summon", "しょうかん", "Triệu Hồi", "0x00008000", "MapAction", "Staff",
     "Enables use of Summon staves.",
     "召喚の杖を使用できるようになる。",
     "Cho phép sử dụng các trượng triệu hồi."),
    (16, "transform", "Transform", "へんしん", "Biến Hình", "0x00010000", "MapAction", "Command",
     "Transforms into an allied unit for battle.",
     "味方ユニットの姿と能力に変身する。",
     "Biến hình thành một đơn vị đồng minh trong trận chiến."),
    (17, "re_move", "Re-move", "再移動", "Tái Di Chuyển", "0x00020000", "MapAction", "Passive",
     "Spend remaining movement after acting.",
     "行動後に残った移動力を使って再び移動できる。",
     "Di chuyển tiếp bằng số bước còn dư sau khi hành động."),
    (18, "mug", "Mug", "すりとる", "Cướp Bóc", "0x00040000", "Aura", "Kill + 3-tile Aura",
     "Steals items on kill; lowers Hit and Avoid of allies within 3 tiles by 50.",
     "敵を倒すとアイテムを奪う。周囲3マスの味方の命中・回避-50。",
     "Cướp đồ khi hạ địch; giảm 50 Chính xác & Né tránh của đồng minh trong phạm vi 3 ô."),
    (19, "picklock", "Picklock", "かぎあけ", "Mở Khóa", "0x00080000", "MapAction", "Command",
     "Unlocks doors and chests without keys.",
     "カギを使わずに扉や宝箱を開ける。",
     "Mở cửa và rương báu mà không cần chìa khóa."),
    (20, "charge", "Charge", "とつげき", "Đột Kích", "0x00100000", "CombatPassive", "Condition",
     "Extends melee combat into multiple rounds.",
     "近接戦闘を複数ラウンドに延長する。",
     "Kéo dài giao tranh cận chiến thêm nhiều hiệp."),
    (21, "spy", "Spy", "ひそむ", "Ẩn Thân", "0x00200000", "MapAction", "Command",
     "Enters stealth until attacking or revealed.",
     "攻撃するか発見されるまで潜伏状態になる。",
     "Ẩn thân trên bản đồ cho đến khi tấn công hoặc bị phát hiện."),
    (22, "elite", "Elite", "エリート", "Tinh Anh", "0x00400000", "Growth", "x2 EXP",
     "Doubles (x2) all EXP gained.",
     "獲得する経験値が2倍になる。",
     "Nhân đôi (x2) toàn bộ EXP nhận được."),
    (23, "charisma", "Charisma", "カリスマ", "Uy Quyền", "0x00800000", "Aura", "3-tile Aura",
     "Grants +5 Hit/Avoid/Crit/CritEva to allies within 3 tiles.",
     "周囲3マスの味方の命中・回避・必殺・必殺回避+5%。",
     "Tăng +5% Chính xác/Né tránh/Chí mạng/Kháng chí mạng cho đồng minh trong 3 ô."),
    (32, "forest_fighter", "Forest Fighter", "森の戦士", "Chiến Binh Rừng", "0x00000001_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Forest and Dense Forest.",
     "森・深い森地形で命中・回避+10%。",
     "+10% Chính xác/Né tránh ở địa hình Rừng và Rừng rậm."),
    (33, "plain_fighter", "Plain Fighter", "草原の戦士", "Chiến Binh Thảo Nguyên", "0x00000002_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Plains.",
     "平地・草原地形で命中・回避+10%。",
     "+10% Chính xác/Né tránh ở địa hình Đồng bằng."),
    (34, "mountain_fighter", "Mountain Fighter", "山の戦士", "Chiến Binh Núi", "0x00000004_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Mountain and Hills.",
     "山・荒地地形で命中・回避+10%。",
     "+10% Chính xác/Né tránh ở địa hình Núi và Đồi."),
    (35, "sea_fighter", "Sea Fighter", "海の戦士", "Chiến Binh Biển", "0x00000008_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Sea, River, and Shallows.",
     "海・川・浅瀬地形で命中・回避+10%。",
     "+10% Chính xác/Né tránh ở địa hình Biển, Sông và Bãi cạn."),
    (36, "frontier_fighter", "Frontier Fighter", "辺境の戦士", "Chiến Binh Biên Cương", "0x00000010_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Frontier/Sand/Swamp and Swamp hazard immunity.",
     "砂漠・沼地形で命中・回避+10%、毒沼ダメージ無効。",
     "+10% Chính xác/Né tránh ở Sa mạc/Đầm lầy và miễn nhiễm sát thương đầm lầy."),
    (38, "city_fighter", "City Fighter", "街の戦士", "Chiến Binh Thành Thị", "0x00000040_00000000", "BiomeMastery", "Terrain",
     "+10 Hit/Avoid in Castle, City, Indoor, and Fort.",
     "城・街・屋内・砦地形で命中・回避+10%。",
     "+10% Chính xác/Né tránh trong Thành, Phố, Nhà và Pháo đài."),
    (41, "anti_evil", "Anti-Evil", "破邪", "Phá Tà", "0x00000200_00000000", "CombatPassive", "vs Monsters",
     "+20 Hit/Avoid/Crit against Monsters.",
     "魔物系ユニットに対して命中・回避・必殺+20%。",
     "+20% Chính xác/Né tránh/Chí mạng khi đối đầu Quái vật."),
     (42, "arena_fighter", "Arena Fighter", "闘技の戦士", "Đấu Sĩ Võ Đài", "0x00000400_00000000", "BiomeMastery", "Arena",
     "+20 Hit/Avoid in the Arena.",
     "闘技場で命中・回避+20%。",
     "+20% Chính xác/Né tránh khi chiến đấu trong Đấu trường."),
]

# PS1 16x16 olive-green skill icon indices inside skills_sheet.webp (packed from /I1/WINTIM.AR c1..c3, n1..n6, s1..s3)
SKILL_ICON_INDEX: dict[int, int] = {
    0: 33,   # Earth Saint (s3[3])
    1: 36,   # Dragon Saint (s3[6] 5-slash)
    2: 32,   # Heaven Saint (s3[2] life orb + sword)
    3: 31,   # Geomancy (s3[1] split shield)
    4: 10,   # Blazing Wind (n1[5] crimson blade)
    5: 29,   # Gale (s2[0] green wind gust)
    6: 22,   # Big Shield (n5[2] steel tower shield)
    7: 28,   # Awareness (s1[1] all-seeing eye)
    8: 30,   # Life or Death (s3[0] crimson heart)
    9: 35,   # Continue (s3[5] twin swords)
    10: 37,  # Rising Dragon (s3[7] dragon wing)
    11: 38,  # Steal (s3[8] loot pouch)
    12: 1,   # Warp (c1[1] magic star wand)
    13: 2,   # Dance (c2[0] ribbon + note)
    14: 3,   # Sing (c2[1] double notes)
    15: 1,   # Summon (c1[1] magic star wand)
    16: 4,   # Transform (c3[0] unit swap)
    17: 5,   # Re-move (n1[0] boot)
    18: 11,  # Mug (n2[0] helmet + coin bag)
    19: 12,  # Picklock (n2[1] magnifying glass)
    20: 9,   # Charge (n1[4] crossed swords)
    21: 7,   # Spy (n1[2] shadow arch)
    22: 13,  # Elite (n2[2] twin gold stars)
    23: 26,  # Charisma (n6[0] gold 3-pointed crown on olive-green badge)
    32: 14,  # Forest Fighter (n3[0])
    33: 15,  # Plain Fighter (n3[1])
    34: 19,  # Mountain Fighter (n4[0])
    35: 16,  # Sea Fighter (n3[2])
    36: 17,  # Frontier Fighter (n3[3])
    38: 21,  # City Fighter (n5[1])
    41: 27,  # Anti-Evil (s1[0] sacred light seal)
    42: 25,  # Arena Fighter (n5[5] sword + up arrow)
}

# Playable character promotion paths: charId -> (status, [(targetClassId, method, itemId, minLevel, note_dict)], superProof, summary_dict)
PLAYABLE_PROMO_META: dict[int, tuple[str, list[tuple[int | None, str, int | None, int | None, dict[str, str]]], bool, dict[str, str]]] = {
    1: ("story", [(68, "story", None, None, {"en": "Automatic story promotion after clearing Map 26A or Map 26B.", "ja": "26A章または26B章クリア後のイベントで自動クラスチェンジ。", "vi": "Tự động thăng cấp theo cốt truyện sau khi qua Chương 26A hoặc 26B."})], True,
        {"en": "Promotes automatically to Great Lord after Map 26A/26B.", "ja": "26A/26B章クリア後にロードへ自動昇格。", "vi": "Thăng cấp tự động lên Great Lord sau Chương 26A/26B."}),
    2: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフでLv上限+10可）。", "vi": "Không thăng cấp lớp (có thể dùng Occult Book tăng giới hạn cấp +10)."}),
    3: ("item", [(7, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Silver Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりパラディンへ昇格。", "vi": "Thăng cấp lên Silver Paladin bằng Knight Crest (Lv 10+)."}),
    4: ("item", [(7, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Silver Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりパラディンへ昇格。", "vi": "Thăng cấp lên Silver Paladin bằng Knight Crest (Lv 10+)."}),
    5: ("item", [
        (33, "item", 174, None, {"en": "Step 1: Use *Pegasus Flute (wait until Lv 10 in Princess to learn all skills first).", "ja": "第1段階：「☆天馬の笛」で昇格（プリンセスLv10の全スキル習得後推奨）。", "vi": "Bước 1: Dùng *Pegasus Flute (nên đợi Lv 10 ở lớp Princess để học hết kỹ năng)."}),
        (29, "item", 204, 10, {"en": "Step 2: Use Wyvern Flute at Lv 10+ as Pegasus Knight.", "ja": "第2段階：ペガサスナイトLv10以上で「神竜の笛」を使用。", "vi": "Bước 2: Dùng Wyvern Flute khi đạt Lv 10+ ở lớp Pegasus Knight."}),
    ], True, {"en": "Two-tier promotion: Princess -> Pegasus Knight (*Pegasus Flute) -> Wyvern Knight (Wyvern Flute, Lv 10+).", "ja": "2段階昇格：プリンセス → ペガサスナイト（☆天馬の笛）→ ドラゴンナイト（神竜の笛）。", "vi": "Thăng cấp 2 bậc: Princess -> Pegasus Knight (*Pegasus Flute) -> Wyvern Knight (Wyvern Flute)."}),
    6: ("item", [(19, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Bow Knight with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりアローナイトへ昇格。", "vi": "Thăng cấp lên Bow Knight bằng Knight Crest (Lv 10+)."}),
    7: ("item", [(107, "item", 135, 10, {"en": "Use Sage's Cloak at Lv 10+.", "ja": "Lv10以上で「せいじゃのあかし」を使用。", "vi": "Dùng Sage's Cloak khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sage with Sage's Cloak (Lv 10+).", "ja": "Lv10以上で「せいじゃのあかし」により賢者へ昇格。", "vi": "Thăng cấp lên Sage bằng Sage's Cloak (Lv 10+)."}),
    8: ("item", [(87, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Warrior with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりウォーリアへ昇格。", "vi": "Thăng cấp lên Warrior bằng Hero Crest (Lv 10+)."}),
    9: ("item", [(85, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Swordmaster with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりソードマスターへ昇格。", "vi": "Thăng cấp lên Swordmaster bằng Hero Crest (Lv 10+)."}),
    10: ("none", [], True, {"en": "No class promotion (story dragon transformation cutscene; eligible for Occult Book).", "ja": "クラスチェンジ不可（スーパープルフでLv上限+10可）。", "vi": "Không thăng cấp lớp (chuyển dạng rồng trong cốt truyện; dùng được Occult Book)."}),
    11: ("item", [(51, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sergeant with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりサージェントへ昇格。", "vi": "Thăng cấp lên Sergeant bằng Knight Crest (Lv 10+)."}),
    12: ("none", [], True, {"en": "Prepromoted Shadow Knight (defects permanently in Map 26B / Map 32).", "ja": "上級職（26B章・32章のイベントで敵対・離脱）。", "vi": "Đã thăng cấp sẵn Shadow Knight (rời đội vĩnh viễn ở Chương 26B / 32)."}),
    13: ("none", [], True, {"en": "No class promotion (can copy allies with Transform; eligible for Occult Book).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (có thể sao chép đồng minh; dùng được Occult Book)."}),
    14: ("item", [(85, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Swordmaster with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりソードマスターへ昇格。", "vi": "Thăng cấp lên Swordmaster bằng Hero Crest (Lv 10+)."}),
    15: ("item", [(29, "item", 204, 10, {"en": "Use Wyvern Flute at Lv 10+.", "ja": "Lv10以上で「神竜の笛」を使用。", "vi": "Dùng Wyvern Flute khi đạt Lv 10+."})], True,
        {"en": "Promotes to Wyvern Knight with Wyvern Flute (Lv 10+).", "ja": "Lv10以上で「神竜の笛」によりドラゴンナイトへ昇格。", "vi": "Thăng cấp lên Wyvern Knight bằng Wyvern Flute (Lv 10+)."}),
    16: ("item", [(15, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Gold Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりゴールドナイトへ昇格。", "vi": "Thăng cấp lên Gold Paladin bằng Knight Crest (Lv 10+)."}),
    17: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    18: ("none", [], True, {"en": "Prepromoted Silver Paladin (locked to Mel during party splits).", "ja": "上級職（部隊編成ではメルと連動）。", "vi": "Đã thăng cấp sẵn Silver Paladin (luôn đi cùng Mel khi chia đội)."}),
    19: ("item", [(27, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Great Knight (Iron Knight) with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりアイアンナイトへ昇格。", "vi": "Thăng cấp lên Great Knight bằng Knight Crest (Lv 10+)."}),
    20: ("none", [], False, {"en": "No class promotion (story dragon events; unavailable mid-to-late game).", "ja": "クラスチェンジ不可（ストーリー離脱イベントあり）。", "vi": "Không thăng cấp lớp (rời đội giữa-cuối game theo cốt truyện)."}),
    21: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    22: ("item", [(107, "item", 135, 10, {"en": "Use Sage's Cloak at Lv 10+.", "ja": "Lv10以上で「せいじゃのあかし」を使用。", "vi": "Dùng Sage's Cloak khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sage with Sage's Cloak (Lv 10+).", "ja": "Lv10以上で「せいじゃのあかし」により賢者へ昇格。", "vi": "Thăng cấp lên Sage bằng Sage's Cloak (Lv 10+)."}),
    23: ("item", [(52, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sniper (Bow Master) with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりボウマスターへ昇格。", "vi": "Thăng cấp lên Sniper (Bow Master) bằng Hero Crest (Lv 10+)."}),
    24: ("item", [(56, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to General with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりジェネラルへ昇格。", "vi": "Thăng cấp lên General bằng Knight Crest (Lv 10+)."}),
    25: ("none", [], True, {"en": "Prepromoted Nmd. Trooper (Mamluke).", "ja": "上級職マムルークとして加入。", "vi": "Đã thăng cấp sẵn Nmd. Trooper (Mamluke)."}),
    27: ("item", [(23, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Nmd. Trooper (Mamluke) with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりマムルークへ昇格。", "vi": "Thăng cấp lên Nmd. Trooper (Mamluke) bằng Knight Crest (Lv 10+)."}),
    28: ("none", [], True, {"en": "Prepromoted Black Paladin (needed alive to recruit Hagar in Map 34).", "ja": "上級職ブラックナイト（34章のハガル仲間に必須）。", "vi": "Đã thăng cấp sẵn Black Paladin (cần sống để thu phục Hagar ở Chương 34)."}),
    29: ("item", [(84, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Hero with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」により勇者へ昇格。", "vi": "Thăng cấp lên Hero bằng Hero Crest (Lv 10+)."}),
    30: ("none", [], True, {"en": "Prepromoted Saint (high-tier staff specialist).", "ja": "上級職（聖女）として加入。", "vi": "Đã thăng cấp sẵn Saint (Thánh nữ)."}),
    31: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    32: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    33: ("item", [(17, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Black Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりブラックナイトへ昇格。", "vi": "Thăng cấp lên Black Paladin bằng Knight Crest (Lv 10+)."}),
    34: ("item", [(29, "item", 204, 10, {"en": "Use Wyvern Flute at Lv 10+.", "ja": "Lv10以上で「神竜の笛」を使用。", "vi": "Dùng Wyvern Flute khi đạt Lv 10+."})], True,
        {"en": "Promotes to Wyvern Knight with Wyvern Flute (Lv 10+).", "ja": "Lv10以上で「神竜の笛」によりドラゴンナイトへ昇格。", "vi": "Thăng cấp lên Wyvern Knight bằng Wyvern Flute (Lv 10+)."}),
    35: ("item", [(107, "item", 135, 10, {"en": "Use Sage's Cloak at Lv 10+.", "ja": "Lv10以上で「せいじゃのあかし」を使用。", "vi": "Dùng Sage's Cloak khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sage with Sage's Cloak (Lv 10+).", "ja": "Lv10以上で「せいじゃのあかし」により賢者へ昇格。", "vi": "Thăng cấp lên Sage bằng Sage's Cloak (Lv 10+)."}),
    36: ("item", [(7, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Silver Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりパラディンへ昇格。", "vi": "Thăng cấp lên Silver Paladin bằng Knight Crest (Lv 10+)."}),
    37: ("story", [(69, "story", None, None, {"en": "Automatic story promotion after liberating Brahd/Granada in Map 29.", "ja": "29章クリア後のイベントでハイドハンターへ自動クラスチェンジ。", "vi": "Tự động thăng cấp lên Stealth Hunter theo cốt truyện sau Chương 29."})], True,
        {"en": "Promotes automatically to Stealth Hunter after Map 29.", "ja": "29章クリア後にハイドハンターへ自動昇格。", "vi": "Thăng cấp tự động lên Stealth Hunter sau Chương 29."}),
    38: ("item", [(85, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Swordmaster with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりソードマスターへ昇格。", "vi": "Thăng cấp lên Swordmaster bằng Hero Crest (Lv 10+)."}),
    39: ("none", [], True, {"en": "Prepromoted Bishop (granting Plum Defense Staff if chosen at Wellt First Pick).", "ja": "上級職（司祭）として加入。", "vi": "Đã thăng cấp sẵn Bishop (tặng gậy Phòng thủ cho Plum nếu chọn ở Lựa chọn Đầu)."}),
    40: ("item", [(7, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Silver Paladin with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりパラディンへ昇格。", "vi": "Thăng cấp lên Silver Paladin bằng Knight Crest (Lv 10+)."}),
    41: ("item", [(19, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Bow Knight with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりアローナイトへ昇格。", "vi": "Thăng cấp lên Bow Knight bằng Knight Crest (Lv 10+)."}),
    43: ("item", [(51, "item", 133, 10, {"en": "Use Knight Crest at Lv 10+.", "ja": "Lv10以上で「ナイトのあかし」を使用。", "vi": "Dùng Knight Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sergeant with Knight Crest (Lv 10+).", "ja": "Lv10以上で「ナイトのあかし」によりサージェントへ昇格。", "vi": "Thăng cấp lên Sergeant bằng Knight Crest (Lv 10+)."}),
    44: ("item", [(52, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sniper (Bow Master) with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりボウマスターへ昇格。", "vi": "Thăng cấp lên Sniper (Bow Master) bằng Hero Crest (Lv 10+)."}),
    45: ("story", [(29, "story", None, None, {"en": "Accept at end of Map 10 while Sharon is recruited & alive to promote directly from Bronze Paladin to Wyvern Knight.", "ja": "10章クリア時、シャロン生存・仲間状態で選択肢「はい」を選ぶとドラゴンナイトへ昇格。", "vi": "Đồng ý ở cuối Chương 10 (khi Sharon còn sống và đã gia nhập) để thăng cấp trực tiếp lên Wyvern Knight."})], True,
        {"en": "Story-promotes from Bronze Paladin to Wyvern Knight at end of Map 10 (requires Sharon).", "ja": "10章終了時イベントでドラゴンナイトへ特別昇格（要シャロン生存）。", "vi": "Thăng cấp theo sự kiện lên Wyvern Knight cuối Chương 10 (cần Sharon)."}),
    47: ("none", [], False, {"en": "Prepromoted Endgame Lord (Prince).", "ja": "最終章限定の特殊上級職（プリンス）。", "vi": "Đã thăng cấp sẵn (Hoàng tử, chỉ tham chiến Trận cuối)."}),
    49: ("special", [], False, {"en": "Unique Endgame Princess class (joins with Dragon/Earth/Heaven Saint in Map 40).", "ja": "最終章限定の固有クラス（レダプリンセス）。", "vi": "Lớp đặc biệt duy nhất Trận cuối (Leda Princess, Chương 40)."}),
    53: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    65: ("story", [(98, "story", None, None, {"en": "Visit House 4 in Map 14 (Town of Oaks) with Bartz or Holmes to promote into Dancer.", "ja": "14章の民家4をバーツかホームズで訪問すると踊り子へクラスチェンジ。", "vi": "Cho Bartz hoặc Holmes vào Nhà 4 ở Chương 14 để thăng cấp thành Dancer (Múa)."})], True,
        {"en": "Story-promotes to Dancer via Map 14 House 4 event (Bartz or Holmes).", "ja": "14章民家イベントで踊り子へクラスチェンジ。", "vi": "Thăng cấp thành Dancer qua sự kiện Nhà 4 tại Chương 14."}),
    68: ("none", [], True, {"en": "Prepromoted Royal Knight.", "ja": "上級職キングスナイトとして加入。", "vi": "Đã thăng cấp sẵn Royal Knight."}),
    69: ("none", [], True, {"en": "Prepromoted Swordmaster.", "ja": "上級職ソードマスターとして加入。", "vi": "Đã thăng cấp sẵn Swordmaster."}),
    70: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    72: ("item", [(107, "item", 135, 10, {"en": "Use Sage's Cloak at Lv 10+.", "ja": "Lv10以上で「せいじゃのあかし」を使用。", "vi": "Dùng Sage's Cloak khi đạt Lv 10+."})], True,
        {"en": "Promotes to Sage with Sage's Cloak (Lv 10+).", "ja": "Lv10以上で「せいじゃのあかし」により賢者へ昇格。", "vi": "Thăng cấp lên Sage bằng Sage's Cloak (Lv 10+)."}),
    73: ("item", [(29, "item", 204, 10, {"en": "Use Wyvern Flute at Lv 10+.", "ja": "Lv10以上で「神竜の笛」を使用。", "vi": "Dùng Wyvern Flute khi đạt Lv 10+."})], True,
        {"en": "Promotes to Wyvern Knight with Wyvern Flute (Lv 10+).", "ja": "Lv10以上で「神竜の笛」によりドラゴンナイトへ昇格。", "vi": "Thăng cấp lên Wyvern Knight bằng Wyvern Flute (Lv 10+)."}),
    74: ("none", [], True, {"en": "Prepromoted Sniper (Bow Master; joins with innate non-lethal restriction against humans).", "ja": "上級職ボウマスターとして加入。", "vi": "Đã thăng cấp sẵn Sniper (Bow Master)."}),
    75: ("none", [], True, {"en": "No class promotion (can use Sing staff/command; eligible for Occult Book).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (có kỹ năng Hát; dùng được Occult Book)."}),
    77: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    83: ("none", [], False, {"en": "Prepromoted Endgame Sage.", "ja": "最終章限定の上級職（賢者）。", "vi": "Đã thăng cấp sẵn Sage (chỉ tham chiến Trận cuối)."}),
    84: ("item", [(87, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Warrior with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりウォーリアへ昇格。", "vi": "Thăng cấp lên Warrior bằng Hero Crest (Lv 10+)."}),
    85: ("item", [(84, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Hero with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」により勇者へ昇格。", "vi": "Thăng cấp lên Hero bằng Hero Crest (Lv 10+)."}),
    87: ("item", [(85, "item", 134, 10, {"en": "Use Hero Crest at Lv 10+.", "ja": "Lv10以上で「ゆうしゃのあかし」を使用。", "vi": "Dùng Hero Crest khi đạt Lv 10+."})], True,
        {"en": "Promotes to Swordmaster with Hero Crest (Lv 10+).", "ja": "Lv10以上で「ゆうしゃのあかし」によりソードマスターへ昇格。", "vi": "Thăng cấp lên Swordmaster bằng Hero Crest (Lv 10+)."}),
    88: ("none", [], True, {"en": "Prepromoted General.", "ja": "上級職ジェネラルとして加入。", "vi": "Đã thăng cấp sẵn General."}),
    146: ("none", [], True, {"en": "No class promotion (eligible for Occult Book +10 level cap).", "ja": "クラスチェンジ不可（スーパープルフ可）。", "vi": "Không thăng cấp lớp (dùng được Occult Book tăng giới hạn cấp)."}),
    156: ("none", [], True, {"en": "No class promotion (exclusive Warp-using Witch; eligible for Occult Book).", "ja": "クラスチェンジ不可（固有職ウィッチ・スーパープルフ可）。", "vi": "Không thăng cấp lớp (Phù thủy có Warp; dùng được Occult Book)."}),
}

# Playable character recruitment metadata: charId -> (mapId, chapterId, en, ja, vi)
PLAYABLE_JOIN_META: dict[int, tuple[str | None, str, str, str, str]] = {
    1: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Starting protagonist of the Liberation Army.", "第1章 — 解放軍の主人公として初期配置から参戦。", "Chương 1 — Nhân vật chính khởi đầu cùng Quân Giải phóng."),
    2: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Auto-starts alongside Runan at Port Saura.", "第1章 — リュナンと共に初期配置から参戦。", "Chương 1 — Xuất trận ngay đầu màn cùng Runan."),
    3: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Auto-starts alongside Runan.", "第1章 — リュナンと共に初期配置から参戦。", "Chương 1 — Xuất trận ngay đầu màn cùng Runan."),
    4: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Auto-starts alongside Runan.", "第1章 — リュナンと共に初期配置から参戦。", "Chương 1 — Xuất trận ngay đầu màn cùng Runan."),
    5: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Auto-joins on Turn 1 with Kate.", "第1章 — 1ターン目にケイトと共に自動加入。", "Chương 1 — Tự động gia nhập ở Lượt 1 cùng Kate."),
    6: ("BM01", "map-1-bm01-arrival-at-wellt", "Map 1 — Auto-joins on Turn 1 alongside Sasha.", "第1章 — 1ターン目にサーシャと共に加入。", "Chương 1 — Gia nhập ở Lượt 1 cùng Công chúa Sasha."),
    7: ("BM05", "map-5-bm05-beyond-the-legend", "Map 5 — Auto-joins Runan at the Temple of Mars alongside Zieg.", "第5章 — マルス神殿でジークと共に自動加入。", "Chương 5 — Tự động gia nhập cùng Zieg tại Thần điện Mars."),
    8: ("BM02", "map-2-bm02-subduing-the-bandits", "Map 2 — Auto-joins Runan's army at the start of Map 2 alongside Enteh.", "第2章 — 2章開始時にエンテと共にリュナン軍へ自動加入。", "Chương 2 — Tự động gia nhập quân Runan ngay đầu Chương 2 cùng Enteh."),
    9: ("BM02", "map-2-bm02-subduing-the-bandits", "Map 2 — Auto-joins at chapter start/clearing with Runan.", "第2章 — リュナン軍合流イベントで加入。", "Chương 2 — Tự động gia nhập đội Runan."),
    10: ("BM02", "map-2-bm02-subduing-the-bandits", "Map 2 — Auto-joins Runan's army at the start of Map 2 alongside Bartz.", "第2章 — 2章開始時にバーツと共にリュナン軍へ自動加入。", "Chương 2 — Tự động gia nhập quân Runan ngay đầu Chương 2 cùng Bartz."),
    11: (None, "interlude-port-torus-first-party-split-post-map-8-pre-map-9", "Verje / Brahd Second Pick — Choose 1 of 4.", "第2回選択 — 4人の中から1人を選んで加入。", "Lựa chọn Thứ 2 — Chọn 1 trong 4 nhân vật."),
    12: ("BM05", "map-5-bm05-beyond-the-legend", "Map 5 — Joins Runan at the Temple of Mars alongside Maruj.", "第5章 — マルス神殿でマルジュと共に加入。", "Chương 5 — Gia nhập cùng Maruj tại Thần điện Mars."),
    13: ("BM90", "map-9-bm90-not-bm09-two-paths", "Map 9 — Visit House (1,11) in Map 3 first, then recruits in Map 9.", "第9章 — 第3章の民家訪問後に第9章で加入。", "Chương 9 — Ghé nhà ở Chương 3 rồi chiêu mộ tại Chương 9."),
    14: ("BM04", "map-4-bm04-tragic-soldiers", "Map 4 — Enemy unit; have Julia talk to Vega to recruit him.", "第4章 — ジュリアで話しかけると加入。", "Chương 4 — Cho Julia nói chuyện với Vega để thu phục."),
    15: ("BM04", "map-4-bm04-tragic-soldiers", "Map 4 — Joins Runan automatically on Turn 1.", "第4章 — 1ターン目に自動加入。", "Chương 4 — Tự động gia nhập ở Lượt 1."),
    16: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Verje First Pick (or Second Pick) — Choose 1 of 4 from Count Marlon.", "ヴェルジェ第1回選択（または第2回選択）で加入。", "Lựa chọn Đầu tiên tại Verje (hoặc lần 2)."),
    17: ("BM07", "map-7-bm07-liberation-of-wellt", "Map 7 — Talk with Bartz (Bartz must be alive and deployed).", "第7章 — バーツで話しかけると加入。", "Chương 7 — Cho Bartz nói chuyện để thu phục."),
    18: ("BM07", "map-7-bm07-liberation-of-wellt", "Map 7 — Spare on Map 4, then talk with Mel in Map 7.", "第7章 — 第4章で見逃し第7章でメルが話しかけると加入。", "Chương 7 — Tha chết ở Chương 4, rồi cho Mel nói chuyện ở Chương 7."),
    19: ("BM06", "map-6-bm06-across-the-river", "Map 6 — Talk with Sasha or Runan (joins after map if spared).", "第6章 — サーシャまたはリュナンで会話（生存クリアでも加入）。", "Chương 6 — Cho Sasha hoặc Runan nói chuyện (hoặc tha chết)."),
    20: ("BM08", "map-8-bm08-holy-dragon-neuron", "Map 8 — Joins alongside Holmes, Xeno, and Juni at Isla Island.", "第8章 — ホームズ・ゼノ・ユニと共に加入。", "Chương 8 — Gia nhập cùng Holmes, Xeno và Juni."),
    21: ("BM06", "map-6-bm06-across-the-river", "Map 6 — Spare on Map 4, then joins Runan on Turn 2 of Map 6.", "第6章 — 第4章で見逃すと2ターン目に加入。", "Chương 6 — Giữ sống ở Chương 4, tự động gia nhập ở Lượt 2 Chương 6."),
    22: ("BM90", "map-9-bm90-not-bm09-two-paths", "Map 9 — Auto-joins Runan at the start of Map 9.", "第9章 — マップ開始時にリュナン軍へ自動加入。", "Chương 9 — Tự động gia nhập quân Runan đầu Chương 9."),
    23: ("BM10", "map-10-bm10-freedom-and-justice", "Map 10 — Spare her until chapter clear (linked to Mintz).", "第10章 — 生存クリアで加入。", "Chương 10 — Giữ sống tới cuối màn."),
    24: ("BM10", "map-10-bm10-freedom-and-justice", "Map 10 — Spare him and Sharon until seizing the fort.", "第10章 — 生存状態で制圧すると加入。", "Chương 10 — Giữ sống cùng Sharon tới khi chiếm thành."),
    25: ("BM11", "map-17-warriors-of-the-plains-selba-plains", "Map 17 — Joins at Selba Plains alongside Shirou.", "第17章 — セルバ草原でシロウと共に加入。", "Chương 17 — Gia nhập tại Thảo nguyên Selba cùng Shirou."),
    27: ("BM11", "map-17-warriors-of-the-plains-selba-plains", "Map 17 — Joins at Selba Plains alongside Lionheart.", "第17章 — セルバ草原でレオンハートと共に加入。", "Chương 17 — Gia nhập cùng Lionheart tại Thảo nguyên Selba."),
    28: ("BM10", "map-10-bm10-freedom-and-justice", "Map 10 — Joins at Map 17 if spared alongside Leonie in Map 10.", "第10章 — レニーと共に生存させてクリアすると第17章で加入。", "Chương 10 — Tha chết cùng Leonie ở Chương 10 để gia nhập ở Chương 17."),
    29: ("BM08", "map-8-bm08-holy-dragon-neuron", "Map 8 — Joins alongside Holmes, Katri, and Juni at Isla Island.", "第8章 — ホームズ・カトリ・ユニと共に加入。", "Chương 8 — Gia nhập cùng Holmes, Katri và Juni."),
    30: ("BM105", "map-29-flag-of-the-sea-lion", "Map 29 — Have Attrom talk to Renee at Port Granada.", "第29章 — グラナダでアトロムが話しかけると加入。", "Chương 29 — Cho Attrom nói chuyện với Renee tại Granada."),
    31: ("BM28", "map-25-desert-storm", "Map 25 — Full Letena chain + Kreiss defeats boss & visits House (7,22) (replaces Rebecca).", "第25章 — レティーナイベント達成＋クライスがボス撃破後に(7,22)訪問。", "Chương 25 — Hoàn thành chuỗi Letena + Kreiss hạ boss & vào nhà (7,22)."),
    32: ("BM103", "map-23-tears-of-the-maiden", "Map 23 — Joins Holmes at Old Castle Salia alongside Rishel & Narcus.", "第23章 — サリア古城でリシュエル・ナルサスらと共に加入。", "Chương 23 — Gia nhập cùng Rishel và Narcus tại Thành cổ Salia."),
    33: ("BM104", "map-15-the-oasis-brahd", "Map 15 (Holmes Route) — Frau talks to San in Brahd Oasis.", "第15章（ホームズ編）— フラウでサンに話しかけると加入。", "Chương 15 (Tuyến Holmes) — Cho Frau nói chuyện với San."),
    34: ("BM104", "map-15-the-oasis-brahd", "Map 15 (Holmes Route) — Martel talks to Frau (or auto-joins Turn 1).", "第15章（ホームズ編）— 1ターン目に登場・加入。", "Chương 15 (Tuyến Holmes) — Gia nhập ở Lượt 1 cùng San."),
    35: ("BM103", "map-23-tears-of-the-maiden", "Map 23 (Holmes Route) — Have Meriel talk to Rishel at Old Castle Salia.", "第23章（ホームズ編）— メリエルでリシュエルに話しかけると加入。", "Chương 23 (Tuyến Holmes) — Cho Meriel nói chuyện với Rishel."),
    36: ("BM19", "map-26b-the-black-scion", "Map 26A / 26B — Arkis visits House (7,6) (26A) or rescues her cell (26B).", "第26章A・B — アーキスで救出すると加入。", "Chương 26A / 26B — Cho Arkis ghé nhà (26A) hoặc cứu ở ngục (26B)."),
    37: ("BM08", "map-8-bm08-holy-dragon-neuron", "Map 8 — Co-protagonist arriving at Isla Island and leading Split 1.", "第8章 — イスラ島で登場し、分岐後はホームズ隊リーダーとして参戦。", "Chương 8 — Xuất hiện tại Đảo Isla và dẫn dắt Quân Holmes."),
    38: ("BM08", "map-8-bm08-holy-dragon-neuron", "Map 8 — Joins automatically alongside Holmes at Isla Island.", "第8章 — イスラ島でホームズと共に加入。", "Chương 8 — Gia nhập cùng lúc với Holmes tại Đảo Isla."),
    39: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Verje First Pick (or Second Pick) — Choose 1 of 4 from Count Marlon.", "ヴェルジェ第1回選択（または第2回選択）で加入。", "Lựa chọn Đầu tiên tại Verje (hoặc lần 2)."),
    40: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Pre-Map 2 (Verje) — Auto-joins Runan's army alongside Raffin.", "第1章後のヴェルジェ — ラフィンと共に自動加入。", "Sau Chương 1 (Verje) — Tự động gia nhập cùng Raffin."),
    41: ("BM10", "map-10-bm10-freedom-and-justice", "Map 10 — Spare Sharon and Billford until seizing the fort.", "第10章 — 生存させた状態で城を制圧すると加入。", "Chương 10 — Giữ sống sót tới khi chiếm thành."),
    43: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Verje First Pick (or Second Pick) — Choose 1 of 4 from Count Marlon.", "ヴェルジェ第1回選択（または第2回選択）で加入。", "Lựa chọn Đầu tiên tại Verje (hoặc lần 2)."),
    44: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Verje First Pick (or Second Pick) — Choose 1 of 4 from Count Marlon.", "ヴェルジェ第1回選択（または第2回選択）で加入。", "Lựa chọn Đầu tiên tại Verje (hoặc lần 2)."),
    45: (None, "interlude-wellt-palace-first-pick-post-map-1-pre-map-2", "Pre-Map 2 (Verje) — Auto-joins Runan's army alongside Esther.", "第1章後のヴェルジェ — エステルと共に自動加入。", "Sau Chương 1 (Verje) — Tự động gia nhập cùng Esther."),
    47: ("BM27", "map-40-evil-god-and-goddess", "Map 40 — Joins for the Endgame finale alongside Tia.", "第40章 — 最終決戦にてティアと共に参戦。", "Chương 40 — Gia nhập trong Trận cuối cùng Tia."),
    49: ("BM27", "map-40-evil-god-and-goddess", "Map 40 — Joins for the Endgame finale alongside Sennet.", "第40章 — 最終決戦にてセネトと共に参戦。", "Chương 40 — Gia nhập trong Trận cuối cùng Sennet."),
    53: ("BM08", "map-8-bm08-holy-dragon-neuron", "Map 8 — Joins alongside Holmes, Katri, and Xeno at Isla Island.", "第8章 — イスラ島でホームズ・カトリ・ゼノと共に加入。", "Chương 8 — Gia nhập cùng Holmes, Katri và Xeno."),
    65: ("BM02", "map-2-bm02-subduing-the-bandits", "Map 2 — Auto-joins alongside Bartz, Enteh, and Julia.", "第2章 — バーツ・エンテ・ジュリアと共に加入。", "Chương 2 — Gia nhập cùng Bartz, Enteh và Julia."),
    68: ("BM92", "map-19-a-chance-encounter", "Map 19 — Spawns on Turn 1 and joins Runan's army.", "第19章 — 1ターン目に登場しリュナン軍へ加入。", "Chương 19 — Xuất hiện ở Lượt 1 và gia nhập quân Runan."),
    69: ("BM76", "map-30-the-legendary-swordsman", "Map 30 — Joins Holmes automatically upon clearing Il Village.", "第30章 — イルの村クリア後に自動加入。", "Chương 30 — Tự động gia nhập sau khi hoàn thành Làng Il."),
    70: ("BM28", "map-25-desert-storm", "Map 25 — Visit House (7,22) if the Letena chain was not completed.", "第25章 — レティーナ条件未達成時に民家(7,22)で加入。", "Chương 25 — Ghé Nhà (7,22) nếu không làm chuỗi sự kiện Letena."),
    72: ("BM61", "map-11-the-mage-of-leda-taurus-caves", "Map 11 (Holmes Route) — Rescue and keep alive in Taurus Caverns.", "第11章（ホームズ編）— トーラス洞窟で救出して生存させると加入。", "Chương 11 (Tuyến Holmes) — Giải cứu và giữ sống trong Hang Taurus."),
    73: ("BM17", "map-34-total-war", "Map 34 — Joins Runan's army after appearing as an NPC in Map 21.", "第34章 — 第21章での登場を経てリュナン軍へ正式加入。", "Chương 34 — Gia nhập quân Runan sau khi xuất hiện ở Chương 21."),
    74: ("BM04", "map-4-bm04-tragic-soldiers", "Map 4 — Visit NW House (2,2) with Runan or Sasha (send Luca first for a bow).", "第4章 — 民家(2,2)をリュナンまたはサーシャで訪問すると加入。", "Chương 4 — Cho Runan hoặc Sasha ghé Nhà (2,2) để thu phục."),
    75: ("BM104", "map-15-the-oasis-brahd", "Map 15 (Holmes Route) — Automatically joins Holmes at Oasis Brahd.", "第15章（ホームズ編）— ブラード解放後に自動加入。", "Chương 15 (Tuyến Holmes) — Tự động gia nhập tại Ốc đảo Brahd."),
    77: ("BM17", "map-34-total-war", "Map 34 — Mintz talks to Hagar (Mintz must be in party).", "第34章 — ミンツでハガルに話しかけると加入。", "Chương 34 — Cho Mintz nói chuyện với Hagar."),
    83: ("BM27", "map-40-evil-god-and-goddess", "Map 40 — Joins for the Endgame finale alongside Tia & Sennet.", "第40章 — 最終決戦にてセネト・ティアと共に参戦。", "Chương 40 — Gia nhập trong Trận cuối cùng Sennet & Tia."),
    84: ("BM61", "map-11-the-mage-of-leda-taurus-caves", "Map 11 (Holmes Route) — Auto-joins Holmes on Turn 1 in Taurus Caverns.", "第11章（ホームズ編）— トーラス洞窟開始時に自動加入。", "Chương 11 (Tuyến Holmes) — Tự động gia nhập ngay Lượt 1 ở Hang Taurus."),
    85: ("BM65", "map-12-the-youth-from-brahd-mars-harbor", "Map 12 (Holmes Route) — Protect Attrom at Port Mars until seizing the gate.", "第12章（ホームズ編）— マルス港でアトロムを守り制圧すると加入。", "Chương 12 (Tuyến Holmes) — Bảo vệ Attrom ở Cảng Mars tới khi chiếm thành."),
    87: ("BM106", "map-13-the-sea-serpent-of-senay", "Map 13 (Holmes Route) — Talk to Krishna with Shigen or Holmes.", "第13章（ホームズ編）— シゲンまたはホームズで話しかけると加入。", "Chương 13 (Tuyến Holmes) — Cho Shigen hoặc Holmes nói chuyện."),
    88: ("BM108", "map-22-old-general-zachariah", "Map 22 — Spare Zachariah and talk with Katri to recruit him.", "第22章 — 倒さずにカトリで話しかけると加入。", "Chương 22 — Không hạ gục và cho Katri nói chuyện để thu phục."),
    146: ("BM25", "map-20-frontier-battle", "Map 11–20 (Holmes Route) — Spare and talk to Maerchen to recruit.", "第11〜20章 — 倒さずに会話イベントを進めると加入。", "Chương 11–20 — Tha chết và nói chuyện với Maerchen để thu phục."),
    156: ("BM79", "map-31-traitor", "Map 31 House (or joins early if Shigen died on Holmes Route).", "第31章の民家（またはホームズ編でシゲン死亡時に早期加入）。", "Nhà ở Chương 31 (hoặc gia nhập sớm nếu Shigen tử trận ở Tuyến Holmes)."),
}


# ---------------------------------------------------------------------------
# Regions & Factions (Grounded in Lieberia World Map & ROM TEAMDT.DAT)
# ---------------------------------------------------------------------------
REGIONS_DATA = [
    {
        "id": "welt",
        "overlay": "world/regions/GM30.webp",
        "x": 34, "y": 80,
        "chapters": "Maps 1–8",
        "name": {"en": "Kingdom of Welt", "ja": "ウェルト王国", "vi": "Vương quốc Welt"},
        "factionId": "welt",
        "summary": {
            "en": "Southwestern island kingdom where Runan and his Razelian exiles seek refuge after the fall of Granada. Ruled by Queen Liza while King Lofal went missing in the Balt campaign.",
            "ja": "グラナダ陥落後、リュナン一行が逃れた南西の島国。ロファール王はバルト戦役で行方不明となり、リーザ王妃が治める。",
            "vi": "Vương quốc hải đảo phía Tây Nam nơi Runan cùng tàn quân Razelia nương náu sau khi Granada thất thủ. Do Vương hậu Liza trị vì khi Vua Lofal mất tích ở chiến dịch Balt."
        }
    },
    {
        "id": "granada",
        "overlay": "world/regions/GM20.webp",
        "x": 22, "y": 49,
        "chapters": "Prologue, Map 8–9",
        "name": {"en": "Port Granada & Torus", "ja": "港町グラナダ・トーラス", "vi": "Cảng Granada & Torus"},
        "factionId": "runan",
        "summary": {
            "en": "Southern maritime stronghold where Runan held off the Zoa Empire for a year before retreating by sea to Welt and later launching the mainland liberation.",
            "ja": "リュナンがゾーア帝国を1年間防ぎ切った南方の港湾拠点。のちにウェルトへ渡り、大陸解放の足掛かりとなる。",
            "vi": "Pháo đài cảng phương Nam nơi Runan cầm chân Đế quốc Zoa suốt một năm trước khi rút sang Welt và mở đường trở lại đại lục."
        }
    },
    {
        "id": "salia",
        "overlay": "world/regions/GM11.webp",
        "x": 43, "y": 46,
        "chapters": "Maps 10–14, 24–25",
        "name": {"en": "Principality of Salia", "ja": "サリア公国", "vi": "Công quốc Salia"},
        "factionId": "salia",
        "summary": {
            "en": "Western frontier realm bordering Welt and the Mermel/Taurus regions. Torn between imperial collaborators and resistance knights loyal to the old alliance.",
            "ja": "ウェルトと大陸西岸を結ぶサリア公国。帝国派と解放派の対立が激化し、最初の分岐後すぐの主戦場となる。",
            "vi": "Công quốc biên viễn phía Tây nối liền Welt với đại lục, chia rẽ giữa phe thân Đế quốc và lực lượng kháng chiến."
        }
    },
    {
        "id": "isla",
        "overlay": "world/regions/GM32.webp",
        "x": 46, "y": 62,
        "chapters": "Maps 11–16, Morse Tower",
        "name": {"en": "Isla, Senay & Morse Tower", "ja": "イスラ島・セネー・モースの塔", "vi": "Đảo Isla, Senay & Tháp Morse"},
        "factionId": "holmes",
        "summary": {
            "en": "Pirate-contested archipelago, desert oasis of Brahd, and site of the ancient Morse Tower & Revival Shrine navigated by Holmes's fleet.",
            "ja": "ホームズ隊が航行する海域と砂漠のオアシス・ブラード、そして魔物の巣窟モースの塔と蘇生の神殿を擁する地域。",
            "vi": "Quần đảo hải tặc, ốc đảo sa mạc Brahd cùng Tháp Morse cổ đại và Thần điện Hồi sinh thuộc tuyến đường biển của Holmes."
        }
    },
    {
        "id": "marl",
        "overlay": "world/regions/GM10.webp",
        "x": 41, "y": 35,
        "chapters": "Maps 17–23",
        "name": {"en": "Marl & Selba Plains", "ja": "マール・セルバ平原", "vi": "Vùng Marl & Thảo nguyên Selba"},
        "factionId": "marl",
        "summary": {
            "en": "Central plains and Black Forest corridor leading toward Reeve. Home to fiercely independent mercenaries, dragon knights, and the Temple of Mars.",
            "ja": "リーヴェへと続く中央のセルバ平原と黒の森地帯。竜騎士団や傭兵団、そしてマルスの神殿が位置する。",
            "vi": "Vùng đồng bằng trung tâm Selba và Hắc Lâm dẫn về Reeve, nơi trú ngụ của kỵ sĩ rồng, lính đánh thuê và Thần điện Mars."
        }
    },
    {
        "id": "reeve",
        "overlay": "world/regions/GM01.webp",
        "x": 44, "y": 21,
        "chapters": "Maps 20–26",
        "name": {"en": "Kingdom of Reeve", "ja": "リーヴェ王国", "vi": "Vương quốc Reeve"},
        "factionId": "reeve",
        "summary": {
            "en": "Homeland of Prince Runan's father Gramud and the royal house of Reeve, occupied by Zoa forces and liberated across the mid-to-late campaign.",
            "ja": "リュナンの故国でありグラムド王家の都。ゾーア帝国の占領を経て、物語後半の奪還戦の舞台となる。",
            "vi": "Cố quốc của Vương tử Runan và hoàng tộc Reeve, bị quân Zoa chiếm đóng trước khi được giải phóng ở nửa sau chiến dịch."
        }
    },
    {
        "id": "canaan",
        "overlay": "world/regions/GM12.webp",
        "x": 70, "y": 44,
        "chapters": "Maps 26–33",
        "name": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "factionId": "canaan",
        "summary": {
            "en": "Mighty eastern martial kingdom led by King Bahanuk and his famed Black Knights, allied with the Zoa Empire through tragic oaths and family ties.",
            "ja": "バハヌーク王と黒騎士団を擁する東方の軍事大国カナン。帝国との盟約と王族の宿命が交錯する。",
            "vi": "Cường quốc võ đạo phương Đông dưới trướng Vua Bahanuk và đội Hắc Kỵ Sĩ, bị ràng buộc vào liên minh với Đế quốc Zoa."
        }
    },
    {
        "id": "leda",
        "overlay": "world/regions/GM22.webp",
        "x": 67, "y": 57,
        "chapters": "Maps 27–34",
        "name": {"en": "Kingdom of Leda", "ja": "レダ王国", "vi": "Vương quốc Leda"},
        "factionId": "leda",
        "summary": {
            "en": "Mystical southern realm of the Water Dragon and the four Maidens of Yutona, besieged by dark sorcery from the Gerxel cult.",
            "ja": "水の竜とユトナの巫女ゆかりの神秘の国レダ。邪神ガーゼル教団の暗躍により危機に晒される。",
            "vi": "Vương quốc huyền bí phương Nam gắn liền với Thủy Long và các Thánh nữ Yutona, bị giáo phái Gerxel đe dọa."
        }
    },
    {
        "id": "zoa",
        "overlay": "world/regions/GM02.webp",
        "x": 68, "y": 22,
        "chapters": "Maps 34–40",
        "name": {"en": "Zoa Empire & Temple of Gerxel", "ja": "ゾーア帝国・ガーゼル神殿", "vi": "Đế quốc Zoa & Thần điện Gerxel"},
        "factionId": "zoa",
        "summary": {
            "en": "Northeastern imperial heartland and volcanic citadel where Emperor Guenchaos and the dark god Gerxel's seal culminate in the final merged campaign.",
            "ja": "グエンカオス率いるゾーア帝国の本拠地と邪神ガーゼルの神殿。合流したリュナン・ホームズ両軍の最終決戦地。",
            "vi": "Trung tâm Đế quốc Zoa và thánh địa của Tà thần Gerxel ở vùng Đông Bắc — nơi diễn ra trận quyết chiến cuối cùng của cả hai đạo quân."
        }
    }
]

FACTIONS_DATA = [
    {
        "id": "runan",
        "color": "#c0392b",
        "leader": "Runan",
        "leaderIds": [1],
        "name": {"en": "Runan's Liberation Army", "ja": "リュナン解放軍", "vi": "Quân Giải phóng Runan"},
        "summary": {
            "en": "Led by Prince Runan of Razelia/Reeve and strategist Eugen. Forms the primary liberation vanguard across Welt, Salia, Reeve, and Canaan.",
            "ja": "リュナンと軍師オイゲンが率いる解放軍本隊。ウェルトから大陸各地を転戦し、帝国支配からの解放を目指す。",
            "vi": "Do Vương tử Runan và quân sư Eugen dẫn dắt, là lực lượng chủ lực tiến quân giải phóng từ Welt qua Salia, Reeve đến Canaan."
        }
    },
    {
        "id": "holmes",
        "color": "#2b6cb0",
        "leader": "Holmes",
        "leaderIds": [37],
        "name": {"en": "Holmes's Sea Brigade", "ja": "ホームズ隊", "vi": "Hải đoàn Holmes"},
        "summary": {
            "en": "Led by Prince Holmes of Granada with Katri, Shigen, and veteran mercenaries. Handles naval operations, Brahd, Isla, Leda, and Morse Tower.",
            "ja": "グラナダ公ホームズとシゲン、カトリらが率いる海賊・傭兵混成軍。海域、ブラード、レダ、モースの塔を攻略する。",
            "vi": "Do Công tử Holmes cùng Katri, Shigen và các lính đánh thuê chỉ huy, phụ trách mặt trận biển, Brahd, Leda và Tháp Morse."
        }
    },
    {
        "id": "welt",
        "color": "#2f855a",
        "leader": "Sasha / Liza",
        "leaderIds": [5, 1002],
        "name": {"en": "Royal House of Welt", "ja": "ウェルト王家", "vi": "Hoàng gia Welt"},
        "summary": {
            "en": "Allied island monarchy granting Runan shelter and Princess Sasha's knights (Kate, Raffin, Lee, Esther) to repel bandit and imperial threats.",
            "ja": "サーシャ王女やリーザ王妃を擁する同盟国。ラフィンやケイトら騎士団を派遣しリュナン軍を支援する。",
            "vi": "Vương triều đồng minh che chở Runan và phái Công chúa Sasha cùng các kỵ sĩ (Kate, Raffin, Lee, Estelle) tham chiến."
        }
    },
    {
        "id": "canaan",
        "color": "#744210",
        "leader": "Bahanuk / Julius / Barbarossa",
        "leaderIds": [179, 63, 147],
        "name": {"en": "Kingdom of Canaan & Black Knights", "ja": "カナン王国・黒騎士団", "vi": "Vương quốc Canaan & Hắc Kỵ Sĩ"},
        "summary": {
            "en": "Proud warrior nation divided by loyalty to King Bahanuk, Prince Julius, General Barbarossa, and noble knights like Neyfa, Sennet, and Mintz.",
            "ja": "バハヌーク王、ユリウス、バルバロッサ将軍を擁する武門の国。セネトやミンツなど高潔な騎士たちを輩出した。",
            "vi": "Vương quốc chiến binh kiêu hãnh, nơi các tướng lĩnh như Julius, Barbarossa và những kỵ sĩ như Mintz, Sennet bị giằng xé giữa trung thành và chính nghĩa."
        }
    },
    {
        "id": "zoa",
        "color": "#6b21a8",
        "leader": "Guenchaos / Gerxel",
        "leaderIds": [139, 255],
        "name": {"en": "Zoa Empire & Cult of Gerxel", "ja": "ゾーア帝国・ガーゼル教団", "vi": "Đế quốc Zoa & Giáo phái Gerxel"},
        "summary": {
            "en": "Primary antagonistic empire and dark priesthood orchestrating the continental war to awaken the dark god Gerxel using the four Maidens.",
            "ja": "四人の巫女を奪い邪神ガーゼル復活を企むゾーア帝国と暗黒教団。グエンカオスやカルラが暗躍する。",
            "vi": "Thế lực phản diện chính âm mưu lợi dụng bốn Thánh nữ để hồi sinh Tà thần Gerxel thông qua cuộc chiến chinh phạt toàn lục địa."
        }
    }
]


# ---------------------------------------------------------------------------
# WebP Optimization Helpers
# ---------------------------------------------------------------------------
def decode_tim_rgba(raw: bytes, force_opaque: bool = False) -> Image.Image | None:
    """Decode an 8-bpp (or 4-bpp) PS1 TIM texture to RGBA using GPU ABGR1555 (raw16 == 0x0000 -> alpha 0)."""
    if len(raw) < 20 or struct.unpack_from("<I", raw, 0)[0] != 0x10:
        return None
    flags = struct.unpack_from("<I", raw, 4)[0]
    bpp_mode = flags & 7
    has_clut = bool(flags & 8)
    offset = 8
    palette: list[tuple[int, int, int, int]] = []
    if has_clut:
        clut_bnum = struct.unpack_from("<I", raw, offset)[0]
        cw, ch = struct.unpack_from("<HH", raw, offset + 8)
        n_colors = cw * ch
        pal_raw = struct.unpack_from(f"<{n_colors}H", raw, offset + 12)
        for c in pal_raw:
            r = (c & 0x1F) * 255 // 31
            g = ((c >> 5) & 0x1F) * 255 // 31
            b = ((c >> 10) & 0x1F) * 255 // 31
            # PS1 GPU ABGR1555: raw16 == 0x0000 is transparent (even at non-zero CLUT slots),
            # whereas 0x8000 (opaque black) and non-zero RGB (e.g. BF231 clut[0]=0x9488) are opaque.
            a = 255 if force_opaque else (0 if c == 0 else 255)
            palette.append((r, g, b, a))
        offset += clut_bnum
    if offset + 12 > len(raw):
        return None
    img_w_words, img_h = struct.unpack_from("<HH", raw, offset + 8)
    pix_data = raw[offset + 12 :]
    if bpp_mode == 1:  # 8-bpp
        width = img_w_words * 2
        im = Image.new("RGBA", (width, img_h))
        out = bytearray(width * img_h * 4)
        total = min(len(pix_data), width * img_h)
        pal_len = len(palette)
        for p_idx in range(total):
            c_idx = pix_data[p_idx]
            r, g, b, a = palette[c_idx] if c_idx < pal_len else (0, 0, 0, 0)
            o = p_idx * 4
            out[o] = r
            out[o + 1] = g
            out[o + 2] = b
            out[o + 3] = a
        im.frombytes(bytes(out))
        return im
    if bpp_mode == 0:  # 4-bpp
        width = img_w_words * 4
        im = Image.new("RGBA", (width, img_h))
        out = bytearray(width * img_h * 4)
        pal_len = len(palette)
        p_out = 0
        limit = width * img_h
        for byte in pix_data:
            for nibble in (byte & 0x0F, (byte >> 4) & 0x0F):
                if p_out >= limit:
                    break
                r, g, b, a = palette[nibble] if nibble < pal_len else (0, 0, 0, 0)
                o = p_out * 4
                out[o] = r
                out[o + 1] = g
                out[o + 2] = b
                out[o + 3] = a
                p_out += 1
            if p_out >= limit:
                break
        im.frombytes(bytes(out))
        return im
    return None


def parse_ar_archive(raw: bytes) -> dict[str, bytes]:
    """Unpack TRS .AR archive (count u32, followed by count x 24B [off u32, size u32, name 16s])."""
    if len(raw) < 4:
        return {}
    cnt = struct.unpack_from("<I", raw, 0)[0]
    out: dict[str, bytes] = {}
    for i in range(cnt):
        pos = 4 + i * 24
        if pos + 24 > len(raw):
            break
        off, sz, nm_raw = struct.unpack_from("<II16s", raw, pos)
        name = nm_raw.split(b"\x00", 1)[0].decode("ascii", errors="ignore").strip()
        if name and 0 <= off and off + sz <= len(raw):
            out[name.upper()] = raw[off : off + sz]
    return out


def decode_tim_sprite_rgba(raw: bytes) -> Image.Image | None:
    """Decode 4-bpp/8-bpp PS1 TIM UI icon strip making color 0x0000 transparent (alpha=0)."""
    if len(raw) < 20 or struct.unpack_from("<I", raw, 0)[0] != 0x10:
        return None
    flags = struct.unpack_from("<I", raw, 4)[0]
    bpp_mode = flags & 7
    has_clut = bool(flags & 8)
    offset = 8
    palette: list[tuple[int, int, int, int]] = []
    if has_clut:
        clut_bnum = struct.unpack_from("<I", raw, offset)[0]
        cw, ch = struct.unpack_from("<HH", raw, offset + 8)
        n_colors = cw * ch
        pal_raw = struct.unpack_from(f"<{n_colors}H", raw, offset + 12)
        for c in pal_raw:
            r = (c & 0x1F) * 255 // 31
            g = ((c >> 5) & 0x1F) * 255 // 31
            b = ((c >> 10) & 0x1F) * 255 // 31
            a = 0 if c == 0 else 255
            palette.append((r, g, b, a))
        offset += clut_bnum
    if offset + 12 > len(raw):
        return None
    img_w_words, img_h = struct.unpack_from("<HH", raw, offset + 8)
    pix_data = raw[offset + 12 :]
    if bpp_mode == 0:  # 4-bpp
        width = img_w_words * 4
        rgba = bytearray(width * img_h * 4)
        p_out = 0
        limit = width * img_h
        for byte in pix_data:
            for nib in (byte & 0x0F, (byte >> 4) & 0x0F):
                if p_out >= limit:
                    break
                r, g, b, a = palette[nib] if nib < len(palette) else (0, 0, 0, 0)
                o = p_out * 4
                rgba[o] = r
                rgba[o + 1] = g
                rgba[o + 2] = b
                rgba[o + 3] = a
                p_out += 1
            if p_out >= limit:
                break
        return Image.frombytes("RGBA", (width, img_h), bytes(rgba))
    if bpp_mode == 1:  # 8-bpp
        width = img_w_words * 2
        rgba = bytearray(width * img_h * 4)
        for i in range(min(len(pix_data), width * img_h)):
            ci = pix_data[i]
            r, g, b, a = palette[ci] if ci < len(palette) else (0, 0, 0, 0)
            o = i * 4
            rgba[o] = r
            rgba[o + 1] = g
            rgba[o + 2] = b
            rgba[o + 3] = a
        return Image.frombytes("RGBA", (width, img_h), bytes(rgba))
    return None


def decode_skill_sheet(wintim_bytes: bytes) -> Image.Image | None:
    """Pack authentic 16x16 olive-green PS1 skill (and weapon/magic) TIM strips from /I1/WINTIM.AR into a 256x256 sheet."""
    if len(wintim_bytes) < 28:
        return None
    cnt = struct.unpack_from("<I", wintim_bytes, 0)[0]
    entries: dict[str, bytes] = {}
    for i in range(cnt):
        base = 4 + i * 24
        if base + 24 > len(wintim_bytes):
            break
        off, sz = struct.unpack_from("<II", wintim_bytes, base)
        nm = wintim_bytes[base + 8 : base + 24].split(b"\x00", 1)[0].decode("ascii", "ignore").lower()
        entries[nm] = wintim_bytes[off : off + sz]

    ordered_strips = [
        "c1.tim", "c2.tim", "c3.tim",
        "n1.tim", "n2.tim", "n3.tim", "n4.tim", "n5.tim", "n6.tim",
        "s1.tim", "s2.tim", "s3.tim",
        "b.tim", "m1.tim", "m2.tim", "m3.tim",
    ]
    sheet = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    slot = 0
    for sname in ordered_strips:
        raw_t = entries.get(sname)
        if not raw_t:
            continue
        im_strip = decode_tim_sprite_rgba(raw_t)
        if im_strip is None:
            continue
        n_tiles = im_strip.width // 16
        for ti in range(n_tiles):
            if slot >= 256:
                break
            tile = im_strip.crop((ti * 16, 0, (ti + 1) * 16, 16))
            col, row = slot % 16, slot // 16
            sheet.paste(tile, (col * 16, row * 16), tile)
            slot += 1
    return sheet if slot > 0 else None


def convert_image_to_webp(src: pathlib.Path, dst: pathlib.Path, lossless: bool = True, quality: int = 90):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return
    with Image.open(src) as im:
        if lossless:
            im.save(dst, "WEBP", lossless=True, method=4)
        else:
            im.convert("RGBA").save(dst, "WEBP", quality=quality, method=4)


def run_image_batch(tasks: list[tuple[pathlib.Path, pathlib.Path, bool, int]]):
    with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
        list(ex.map(lambda t: convert_image_to_webp(*t), tasks))


# Explicit ROM-grounded UDATA -> BMxx map or special mode mapping
UDATA_SPECIAL_LABELS: dict[str, dict[str, str]] = {
    "UDATA00.DAT": {"en": "Prologue (BM00) — Opening Narrative", "ja": "序章 (BM00) — オープニング", "vi": "Mở đầu (BM00) — Dẫn truyện"},
    "UDATAD01.DAT": {"en": "Playable Party Master Roster", "ja": "自軍ユニット初期データ", "vi": "Danh sách Nhân vật Chính (Party)"},
    "UDATAE00.DAT": {"en": "Holmes Squad & Event Party Pool", "ja": "ホームズ隊・イベント待機枠", "vi": "Đội Holmes & Nhân vật Sự kiện"},
    "UDATAG01.DAT": {"en": "Guild & Guest Roster", "ja": "ギルド・ゲスト枠", "vi": "Hội & Khách mời Sự kiện"},
}

UDATA_TO_BM_MAP: dict[str, str] = {
    "UDATA00.DAT": "BM00", "UDATA01.DAT": "BM01", "UDATA02.DAT": "BM02", "UDATA03.DAT": "BM03",
    "UDATA04.DAT": "BM04", "UDATA05.DAT": "BM05", "UDATA06.DAT": "BM06", "UDATA07.DAT": "BM07",
    "UDATA08.DAT": "BM08", "UDATA09.DAT": "BM90", "UDATA10.DAT": "BM10", "UDATA11.DAT": "BM11",
    "UDATA12.DAT": "BM12", "UDATA13.DAT": "BM13", "UDATA14.DAT": "BM16", "UDATA15.DAT": "BM103",
    "UDATA17.DAT": "BM10", "UDATA19.DAT": "BM04", "UDATA20.DAT": "BM92",
    "UDATA23.DAT": "BM61", "UDATA24.DAT": "BM65", "UDATA28.DAT": "BM08",
    "UDATA36.DAT": "BM69", "UDATA37.DAT": "BM28", "UDATA38.DAT": "BM28", "UDATA39.DAT": "BM55",
    "UDATA40.DAT": "BM104", "UDATA42.DAT": "BM19", "UDATA44.DAT": "BM17",
    "UDATA45.DAT": "BM18", "UDATA46.DAT": "BM29", "UDATA48.DAT": "BM21", "UDATA49.DAT": "BM31",
    "UDATA50.DAT": "BM27", "UDATA53.DAT": "BM106", "UDATA54.DAT": "BM102", "UDATA56.DAT": "BM25",
    "UDATA59.DAT": "BM108", "UDATA63.DAT": "BM107", "UDATA64.DAT": "BM112", "UDATA65.DAT": "BM76",
    "UDATA67.DAT": "BM105", "UDATA69.DAT": "BM79", "UDATA70.DAT": "BM30", "UDATA71.DAT": "BM78",
    "UDATA72.DAT": "BM32", "UDATA83.DAT": "BM55",
    "UDATAE01.DAT": "BM01", "UDATAE04.DAT": "BM105", "UDATAE07.DAT": "BM07",
    "UDATAE12.DAT": "BM11", "UDATAE15.DAT": "BM13", "UDATAE27.DAT": "BM90",
    "UDATAE35.DAT": "BM04", "UDATAE37.DAT": "BM06", "UDATAE39.DAT": "BM11",
    "UDATAE40.DAT": "BM12", "UDATAE55.DAT": "BM18",
    "UDATAE67.DAT": "BM18", "UDATAE68.DAT": "BM76", "UDATAE70.DAT": "BM29",
    "UDATAE72.DAT": "BM27", "UDATAE83.DAT": "BM27", "UDATAE84.DAT": "BM102",
    "UDATAE94.DAT": "BM32", "UDATAE97.DAT": "BM65",
    "UDATAS01.DAT": "BM29", "UDATAS03.DAT": "BM93", "UDATAS04.DAT": "BM102",
    "UDATAS05.DAT": "BM107", "UDATAS06.DAT": "BM27", "UDATAS08.DAT": "BM16",
}

DIALOGUE_EXPLICIT_TITLES: dict[str, dict[str, str]] = {
    "DMESPL": {"en": "Character Death Quotes (Runan / General)", "ja": "キャラクター死亡台詞（一般・リュナン軍）", "vi": "Lời trăn trối khi tử trận (Chung / Quân Runan)"},
    "DMESPLH": {"en": "Character Death Quotes (Holmes Route)", "ja": "キャラクター死亡台詞（ホームズ軍）", "vi": "Lời trăn trối khi tử trận (Tuyến Holmes)"},
    "DMESPLJ": {"en": "Character Death Quotes (Ally / Special)", "ja": "キャラクター死亡台詞（特殊）", "vi": "Lời trăn trối khi tử trận (Đặc biệt)"},
    "KANJI": {"en": "System Font & Kanji Glyph Table", "ja": "システムフォント・漢字テーブル", "vi": "Bảng Ký tự & Kanji Hệ thống"},
    "MBSHOP00": {"en": "Shop, Armory & Arena Dialogues", "ja": "ショップ・武器屋・闘技場メッセージ", "vi": "Hội thoại Cửa hàng, Kho vũ khí & Đấu trường"},
    "MB0": {"en": "Prologue — Opening & Escape from Granada", "ja": "序章 — オープニング・グラナダ脱出", "vi": "Mở đầu — Dẫn truyện & Rời khỏi Granada"},
    "MB108": {"en": "Arena & Basic Combat Training", "ja": "訓練場 — 基本戦闘指南", "vi": "Thao trường — Huấn luyện Cơ bản"},
    "MB117": {"en": "Tavern Coin-Toss Gamble", "ja": "酒場 — コイントス賭博", "vi": "Quán rượu — Đánh cược Tung xu"},
    "MB118": {"en": "Plains Mastery Dojo (7000G)", "ja": "平原の道場（7000G）", "vi": "Võ đường Thảo nguyên (7000G)"},
    "MB119": {"en": "Marine Mastery Dojo (7000G)", "ja": "水兵の道場（7000G）", "vi": "Võ đường Hải chiến (7000G)"},
    "MB120": {"en": "Gladiator Mastery Dojo (7000G)", "ja": "剣闘士の道場（7000G）", "vi": "Võ đường Đấu sĩ (7000G)"},
    "MB124": {"en": "Tower of Morse — Approach & Guardians", "ja": "モースの塔 — 入口・ガーディアン", "vi": "Tháp Morse — Tiếp cận & Hộ vệ"},
    "MB125": {"en": "Tower of Morse — Upper Floors", "ja": "モースの塔 — 上層階イベント", "vi": "Tháp Morse — Các tầng trên"},
    "MB126": {"en": "Tower of Morse — Floor Cleared", "ja": "モースの塔 — 階層制覇", "vi": "Tháp Morse — Vượt tầng"},
    "MB129": {"en": "Master Martial Dojo", "ja": "秘伝の道場", "vi": "Võ đường Bí truyền"},
    "GMARL1": {"en": "Arena & List Menu Prompts", "ja": "闘技場・リストメニュー文字列", "vi": "Chuỗi Menu Đấu trường & Danh sách"},
    "GMBGM": {"en": "Sound Room & BGM Track Titles", "ja": "サウンドルーム・BGM曲名", "vi": "Phòng Âm nhạc & Tên bản BGM"},
    "GMCHAP01": {"en": "World Map Chapter Banners", "ja": "ワールドマップ章タイトル", "vi": "Tiêu đề Chương trên Bản đồ Thế giới"},
    "GMCONF": {"en": "System Options & Config Menu", "ja": "コンフィグ・設定メニュー", "vi": "Menu Tùy chỉnh & Cài đặt"},
    "GMGUIDE": {"en": "Party Split & Deployment Guide Prompts", "ja": "部隊編成・分岐ガイドメッセージ", "vi": "Hướng dẫn Chia đội & Triển khai"},
    "GMOP1": {"en": "Opening Crawl — Part 1 (Ancient Lieberia)", "ja": "オープニング字幕 1（リベリア古史）", "vi": "Lời dẫn Mở đầu 1 (Cổ sử Lieberia)"},
    "GMOP2": {"en": "Opening Crawl — Part 2 (Kingdoms at War)", "ja": "オープニング字幕 2（戦乱の幕開け）", "vi": "Lời dẫn Mở đầu 2 (Chiến loạn bùng nổ)"},
    "GMOP4": {"en": "Opening Crawl — Part 3 (The Young Heroes)", "ja": "オープニング字幕 3（若き英雄たち）", "vi": "Lời dẫn Mở đầu 3 (Những anh hùng trẻ)"},
    "GMPVP": {"en": "2P VS Mode & Memory Battle Menu", "ja": "対戦モード（VS）メニュー", "vi": "Menu Chế độ Đấu tay đôi (2P VS)"},
    "GMSAVE": {"en": "Memory Card Save / Load Prompts", "ja": "メモリーカード セーブ・ロード画面", "vi": "Thông báo Lưu / Tải Thẻ nhớ"},
    "GMSAVEC": {"en": "Memory Card Format & Copy Prompts", "ja": "メモリーカード 整理・確認画面", "vi": "Thông báo Định dạng / Sao chép Thẻ nhớ"},
}


# ---------------------------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Extract tri-lingual TRS wiki data & WebP assets.")
    ap.add_argument("--extracted", default="extracted/base", help="Path to unpacked JP extracted/base dir")
    ap.add_argument("--jp-rom", required=True, help="Path to Japanese SLPS_031.77 .zip or .bin")
    ap.add_argument("--en-rom", required=True, help="Path to English Patched v1.04 .zip or .bin")
    ap.add_argument("--vn-dir", required=True, help="Path to unpacked Emblem Saga VN directory")
    ap.add_argument("--unused-dir", default="unused-report", help="Path to generated unused-report dir")
    ap.add_argument("--walkthrough-html", default="walkthrough/index.html", help="Path to verified walkthrough HTML")
    ap.add_argument("--out-data", default="static/data", help="Output JSON directory")
    ap.add_argument("--out-assets", default="static/assets", help="Output WebP assets directory")
    ap.add_argument("--skip-assets", action="store_true", help="Skip image conversion pass")
    args = ap.parse_args()

    extracted = pathlib.Path(args.extracted)
    vn_root = pathlib.Path(args.vn_dir)
    if (vn_root / "Emblem Saga").exists():
        vn_root = vn_root / "Emblem Saga"
    unused_dir = pathlib.Path(args.unused_dir)
    out_data = pathlib.Path(args.out_data)
    out_assets = pathlib.Path(args.out_assets)
    out_data.mkdir(parents=True, exist_ok=True)
    out_assets.mkdir(parents=True, exist_ok=True)

    print("[1/7] Loading JP extracted tables...")
    slps_jp = json.loads((extracted / "data/slps_tables.json").read_text("utf-8"))
    bbin_jp = json.loads((extracted / "data/bbin_tables.json").read_text("utf-8"))
    teams_jp = json.loads((extracted / "data/teams.json").read_text("utf-8"))
    desc_jp = json.loads((extracted / "data/item_descriptions_decoded.json").read_text("utf-8"))
    names_ja = json.loads((extracted / "locales/ja/slps_names.json").read_text("utf-8"))
    items_ja_loc = json.loads((extracted / "locales/ja/items.json").read_text("utf-8"))

    print("[2/7] Reading JP, EN, and VN SLPS_031.77 binaries, B.BIN, /EM1/BF*.TIM, /IE1/EF*.AR & /I1/WINTIM.AR...")
    em1_bf_raw: dict[int, bytes] = {}
    ie1_ef_raw: dict[int, bytes] = {}
    wintim_raw: bytes | None = None
    bbin_jp_bin: bytes = b""
    with PsxIsoReader.open(pathlib.Path(args.jp_rom)) as jp_iso:
        slps_jp_bin = jp_iso.read_file("SLPS_031.77")
        assert slps_jp_bin is not None, "Failed to read JP SLPS_031.77"
        bbin_jp_bin = jp_iso.read_file("B.BIN") or b""
        for fn in sorted(jp_iso.list_dir("EM1")):
            m_bf = re.match(r"^BF(\d+)\.TIM$", fn, re.I)
            if m_bf:
                raw_tim = jp_iso.read_file(f"EM1/{fn}")
                if raw_tim:
                    em1_bf_raw[int(m_bf.group(1))] = raw_tim
        for fn in sorted(jp_iso.list_dir("IE1")):
            m_ef = re.match(r"^EF(\d+)\.AR$", fn, re.I)
            if m_ef:
                raw_ar = jp_iso.read_file(f"IE1/{fn}")
                if raw_ar:
                    ar_entries = parse_ar_archive(raw_ar)
                    f_tim = ar_entries.get("F.TIM")
                    if f_tim:
                        ie1_ef_raw[int(m_ef.group(1))] = f_tim
        u1_s_archives: dict[int, dict[str, bytes]] = {}
        for fn in sorted(jp_iso.list_dir("U1")):
            m_u1 = re.match(r"^U(\d+)S\.AR$", fn, re.I)
            if m_u1:
                raw_u1 = jp_iso.read_file(f"U1/{fn}")
                if raw_u1:
                    u1_s_archives[int(m_u1.group(1))] = parse_ar_archive(raw_u1)
        wintim_raw = jp_iso.read_file("I1/WINTIM.AR")

    # Parse SLPS_031.77 0xAF38C (228 x 8-byte personal unit sprite/palette entries: charId, classId, uOverride, palIdx)
    slps_af38c_map: dict[tuple[int, int], tuple[int, int]] = {}
    for _i_af in range(228):
        _cid_af, _cls_af, _uovr_af, _pal_af = struct.unpack_from("<4h", slps_jp_bin, 0xAF38C + _i_af * 8)
        if _cid_af == 0 and _cls_af == 0 and _uovr_af == 0 and _pal_af == 0:
            break
        slps_af38c_map[(_cid_af, _cls_af)] = (_uovr_af, _pal_af)

    if wintim_raw:
        skill_sheet_im = decode_skill_sheet(wintim_raw)
        if skill_sheet_im is not None:
            skill_sheet_dst = out_assets / "ui/icons/skills_sheet.webp"
            skill_sheet_dst.parent.mkdir(parents=True, exist_ok=True)
            skill_sheet_im.save(skill_sheet_dst, "WEBP", lossless=True, method=4)
            print(f"    Decoded /I1/WINTIM.AR olive-green skill icons -> {skill_sheet_dst}")

    bf_ids: set[int] = set(em1_bf_raw.keys())
    if not args.skip_assets and em1_bf_raw:
        bf_dst_dir = out_assets / "sprites/portraits_bf"
        bf_dst_dir.mkdir(parents=True, exist_ok=True)

        def _write_bf_webp(item_t: tuple[int, bytes]):
            num, raw_tim = item_t
            force_opaque = 501 <= num <= 799
            im = decode_tim_rgba(raw_tim, force_opaque=force_opaque)
            if im is not None:
                im.save(bf_dst_dir / f"BF{num:03d}.webp", "WEBP", lossless=True, method=4)

        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            list(ex.map(_write_bf_webp, sorted(em1_bf_raw.items())))
        print(f"    Decoded {len(em1_bf_raw)} /EM1/BF*.TIM portraits directly from JP ROM.")

    if not args.skip_assets and ie1_ef_raw:
        ef_dst_dir = out_assets / "sprites/portraits"
        ef_dst_dir.mkdir(parents=True, exist_ok=True)

        def _write_ef_webp(item_t: tuple[int, bytes]):
            num, raw_tim = item_t
            im = decode_tim_rgba(raw_tim, force_opaque=False)
            if im is not None:
                pdir = ef_dst_dir / f"EF{num:03d}"
                pdir.mkdir(parents=True, exist_ok=True)
                im.save(pdir / "sheet.webp", "WEBP", lossless=True, method=4)
                crop_box = (0, 0, min(128, im.width), min(128, im.height))
                im.crop(crop_box).save(pdir / "portrait.webp", "WEBP", lossless=True, method=4)

        with ThreadPoolExecutor(max_workers=max(4, os.cpu_count() or 4)) as ex:
            list(ex.map(_write_ef_webp, sorted(ie1_ef_raw.items())))
        print(f"    Decoded {len(ie1_ef_raw)} /IE1/EF*.AR portraits (ABGR1555 transparent) directly from JP ROM.")

    with PsxIsoReader.open(pathlib.Path(args.en_rom)) as en_iso:
        slps_en_bin = en_iso.read_file("SLPS_031.77")
        assert slps_en_bin is not None, "Failed to read EN SLPS_031.77"
        itemexp_en_raw = en_iso.read_file("M/ITEMEXP.AR") or b""
        en_mb1_dir = en_iso.list_dir("MB1")
        en_mg1_dir = en_iso.list_dir("MG1")
        en_mes_files: dict[str, bytes] = {}
        for fn in en_mb1_dir:
            if fn.endswith(".MES"):
                data = en_iso.read_file(f"MB1/{fn}")
                if data:
                    en_mes_files[fn] = data
        for fn in en_mg1_dir:
            if fn.endswith(".MES"):
                data = en_iso.read_file(f"MG1/{fn}")
                if data:
                    en_mes_files[fn] = data

    vn_bin_path = vn_root / "Rom/Emblem Saga Vietnamese.bin"
    namevn_tbl = load_tbl(vn_root / "Source code/EXE/namevn.tbl")
    with PsxIsoReader.open(vn_bin_path) as vn_iso:
        slps_vn_bin = vn_iso.read_file("SLPS_031.77")
        assert slps_vn_bin is not None, "Failed to read VN SLPS_031.77"

    # Extract EN & VN SLPS strings at verified offsets
    text_start_va = slps_jp["textStartVa"]
    exe_hdr = 0x800

    def read_ptr_str_en(bin_data: bytes, ptr_va: int) -> str:
        fo = ptr_va - text_start_va + exe_hdr
        if 0 <= fo < len(bin_data):
            return decode_ascii_z(bin_data[fo : fo + 128])
        return ""

    def read_ptr_str_vn(bin_data: bytes, ptr_va: int) -> str:
        fo = ptr_va - text_start_va + exe_hdr
        if 0 <= fo < len(bin_data):
            return decode_with_tbl(bin_data[fo : fo + 128], namevn_tbl)
        return ""

    # Char names (268 entries, 1-based charId -> 0xAA060 + cid * 16)
    char_names_en: dict[int, str] = {}
    char_names_vn: dict[int, str] = {}
    for c_ent in slps_jp["charNames"]:
        cid = c_ent["id"]
        char_names_en[cid] = decode_ascii_z(slps_en_bin[0xAA060 + cid * 16 : 0xAA060 + (cid + 1) * 16])
        char_names_vn[cid] = decode_with_tbl(slps_vn_bin[0xAA060 + cid * 16 : 0xAA060 + (cid + 1) * 16], namevn_tbl)

    # Class names (152 classes, 1-based classId -> 0xA9328 + cid * 16)
    class_names_en: dict[int, str] = {}
    class_names_vn: dict[int, str] = {}
    for cls_ent in slps_jp["classes"]:
        cid = cls_ent["id"]
        class_names_en[cid] = decode_ascii_z(slps_en_bin[0xA9328 + cid * 16 : 0xA9328 + (cid + 1) * 16])
        class_names_vn[cid] = decode_with_tbl(slps_vn_bin[0xA9328 + cid * 16 : 0xA9328 + (cid + 1) * 16], namevn_tbl)

    # Terrain entries (27 entries, stride 15 @ 0xA0B08, bytes 0..11 = inline name)
    terrain_names_en = [decode_ascii_z(slps_en_bin[0xA0B08 + i * 15 : 0xA0B08 + i * 15 + 12]) for i in range(len(slps_jp["terrainEntries"]))]
    terrain_names_vn = [decode_with_tbl(slps_vn_bin[0xA0B08 + i * 15 : 0xA0B08 + i * 15 + 12], namevn_tbl) for i in range(len(slps_jp["terrainEntries"]))]

    # Item names (204 pointers @ 0xA6F38)
    item_names_en: list[str] = []
    item_names_vn: list[str] = []
    for i in range(len(slps_jp["itemNames"])):
        p_en = struct.unpack_from("<I", slps_en_bin, 0xA6F38 + i * 4)[0]
        p_vn = struct.unpack_from("<I", slps_vn_bin, 0xA6F38 + i * 4)[0]
        item_names_en.append(read_ptr_str_en(slps_en_bin, p_en))
        item_names_vn.append(read_ptr_str_vn(slps_vn_bin, p_vn))

    # Titles: SLPS_031.77 GetCharacterTitle(a0) @ 0x80030700..0x80030754 (75 records @ 0xAD4CC -> 0xAB4D4[titleNum - 1])
    ja_title_by_num = {int(t["index"]) + 1: t["textJa"] for t in slps_jp["titles"]}
    titles_en: list[dict[str, Any]] = []
    for idx in range(75):
        entry_w = struct.unpack_from("<I", slps_jp_bin, 0xAD4CC + idx * 4)[0]
        t_cid = entry_w & 0x1FF
        t_num = (entry_w >> 9) & 0x7F
        ptr_idx = t_num - 1
        p_en = struct.unpack_from("<I", slps_en_bin, 0xAB4D4 + ptr_idx * 4)[0]
        p_vn = struct.unpack_from("<I", slps_vn_bin, 0xAB4D4 + ptr_idx * 4)[0]
        en_raw = normalize_en_canonical(read_ptr_str_en(slps_en_bin, p_en))
        ja_str = ja_title_by_num.get(t_num, "")
        vi_raw = read_ptr_str_vn(slps_vn_bin, p_vn)
        if not en_raw:
            en_str = "Dark Witch" if t_num == 74 else ja_str
        else:
            en_str = en_raw
        if not vi_raw:
            vi_str = "Ma nữ Hắc ám" if t_num == 74 else (en_str or ja_str)
        else:
            vi_str = vi_raw
        titles_en.append(
            {
                "index": idx,
                "charId": t_cid,
                "titleNum": t_num,
                "name": {
                    "en": en_str,
                    "ja": ja_str,
                    "vi": vi_str,
                },
            }
        )

    # Item descriptions EN (M/ITEMEXP.AR) & VN (Source code/EXE/Item.txt)
    item_desc_en = decode_en_itemexp(itemexp_en_raw)
    vn_item_txt = (vn_root / "Source code/EXE/Item.txt").read_text("utf-8-sig", errors="ignore")
    item_desc_vn: dict[int, str] = {}
    for p_idx, body in re.findall(r"//POINTER #(\d+).*?\n#W16\([^\)]+\)\s*\n(?://[^\n]*\n)?(.*?)<end>", vn_item_txt, re.S):
        clean = re.sub(r"<\$[0-9A-Fa-f]+>", " ", body).replace("\n", " ")
        item_desc_vn[int(p_idx) + 1] = re.sub(r"\s+", " ", clean).strip()

    # -----------------------------------------------------------------------
    # 3. Build Classes, Items, Characters (Full UDATA unit), Skills & Walkthrough
    # -----------------------------------------------------------------------
    print("[3/7] Building classes, items, characters (UDATA + BF portraits), skills, and clean walkthrough...")

    # Detect pink X-box placeholder BF5xx/BF6xx/BF7xx cards (matching BF533 or BF505 raw TIM bytes) so UI never shows X placeholders
    xbox_bf_ids: set[int] = set()
    ref_xboxes = {raw for raw in (em1_bf_raw.get(533), em1_bf_raw.get(505)) if raw}
    if ref_xboxes:
        for bf_num, raw_tim in em1_bf_raw.items():
            if 501 <= bf_num <= 799 and raw_tim in ref_xboxes:
                xbox_bf_ids.add(bf_num)

    # Classes array (build first so baseStats & walkthrough cleaner can look up caps/names)
    # SLPS_031.77 0x8008c80c..0x8008c824 maps generic units to BF(500 + classId + 150 * isFemale),
    # and 0x80051f24..0x80052090 maps unit chibi sheets to /U1/U(classId + 200 * isFemale).
    units_asset_dir = out_assets / "sprites/units"
    available_u_ids: set[int] = set()
    if units_asset_dir.exists():
        for u_p in units_asset_dir.iterdir():
            if u_p.is_dir() and u_p.name.startswith("U") and u_p.name[1:].isdigit() and (u_p / "s_d.webp").exists():
                available_u_ids.add(int(u_p.name[1:]))

    classes: list[dict[str, Any]] = []
    for cls in slps_jp["classes"]:
        cid = cls["id"]
        ja = cls.get("nameJa") or ""
        en = class_names_en.get(cid, "")
        vi = class_names_vn.get(cid, "")
        if not ja and not en:
            continue
        if cid == 104:
            ja = "ローグ"
            vi = "Kẻ cướp"
        card_id = 500 + cid
        alt_card_id = 650 + cid
        alt_cls_portrait = (
            f"assets/sprites/portraits_bf/BF{alt_card_id:03d}.webp"
            if alt_card_id in bf_ids and alt_card_id not in xbox_bf_ids
            else None
        )
        if cid in (33, 34) and 683 in bf_ids and 683 not in xbox_bf_ids:
            cls_portrait = "assets/sprites/portraits_bf/BF683.webp"
        elif cid in (33, 34) and 539 in bf_ids and 539 not in xbox_bf_ids:
            cls_portrait = "assets/sprites/portraits_bf/BF539.webp"
        elif card_id in bf_ids and card_id not in xbox_bf_ids:
            cls_portrait = f"assets/sprites/portraits_bf/BF{card_id:03d}.webp"
        elif alt_cls_portrait:
            cls_portrait = alt_cls_portrait
        else:
            cls_portrait = None
        if alt_cls_portrait == cls_portrait:
            alt_cls_portrait = None
        u_cls_id = cid if cid in available_u_ids else ((cid - 1) if (cid - 1) in available_u_ids else 0)
        alt_u_cls_id = (200 + cid) if (200 + cid) in available_u_ids else None
        classes.append(
            {
                "id": cid,
                "name": {"en": normalize_en_canonical(en or ja), "ja": ja or en, "vi": vi or normalize_en_canonical(en) or ja},
                "mov": cls["mov"],
                "classType": cls["classType"],
                "expBonus": cls["expBonus"],
                "classBaseHp": cls["mhpCap"],
                "maxHpCap": 60,
                "luckCap": 30,
                "movCap": 12,
                "classPortraitPath": cls_portrait,
                "altClassPortraitPath": alt_cls_portrait,
                "mapSpriteId": f"U{u_cls_id:03d}",
                "mapSpritePath": f"assets/sprites/units/U{u_cls_id:03d}/s_d.webp",
                "altMapSpriteId": f"U{alt_u_cls_id:03d}" if alt_u_cls_id is not None else None,
                "altMapSpritePath": f"assets/sprites/units/U{alt_u_cls_id:03d}/s_d.webp" if alt_u_cls_id is not None else None,
                "caps": {
                    "mhp": cls["mhpCap"], "str": cls["strCap"], "skl": cls["sklCap"],
                    "agi": cls["agiCap"], "def": cls["defCap"], "mag": cls["magCap"], "wlv": cls["wlvCap"],
                },
                "weaponFlags": cls["weaponFlags"],
                "skillIds": cls["skillIds"],
                "unitTypeFlags": cls["unitTypeFlags"],
            }
        )
    class_by_id: dict[int, dict[str, Any]] = {c["id"]: c for c in classes}

    def resolve_item_artwork_num(item_id: int, item_type: int) -> int | None:
        """Exact SLPS_031.77 0x80070400 itemId + type -> /EM1/BFnnn.TIM mapping (skipping Broken placeholders & unmapped manuals)."""
        if item_id <= 0 or item_id > 204:
            return None
        if item_type == 0:
            return 802 if item_id == 31 else (800 + item_id)
        if item_type == 1:
            return None if item_id == 47 else (799 + item_id)
        if item_type == 2:
            return None if item_id == 63 else (798 + item_id)
        if item_type == 3:
            return None if item_id == 79 else (797 + item_id)
        if 4 <= item_type <= 9:
            return 796 + item_id
        if item_type == 10:
            if 129 <= item_id <= 174:
                return 796 + item_id
            return {188: 971, 191: 972, 203: 973, 202: 974, 201: 975, 204: 976}.get(item_id)
        return None

    # Weapons & Items array (232)
    items: list[dict[str, Any]] = []
    for i, w in enumerate(slps_jp["weapons"]):
        iid = w["id"]
        ja_name = w["nameJa"]
        en_name = normalize_en_canonical(item_names_en[i] if i < len(item_names_en) else "")
        vi_name = item_names_vn[i] if i < len(item_names_vn) else ""
        ja_desc = items_ja_loc.get(f"@item.desc.{iid:03d}", "")
        en_desc = normalize_en_canonical(item_desc_en.get(iid, ""))
        vi_desc = item_desc_vn.get(iid, "")
        is_stub = (not ja_name and not en_name) or (iid > 204 and ja_desc == "なし")
        art_bf = resolve_item_artwork_num(iid, int(w["type"]))
        items.append(
            {
                "id": iid,
                "isStub": is_stub,
                "itemGroup": "weapon" if int(w["type"]) <= 9 else "item",
                "name": {"en": en_name or ja_name or f"Item #{iid}", "ja": ja_name or en_name or f"Item #{iid}", "vi": vi_name or en_name or ja_name or f"Item #{iid}"},
                "description": {"en": en_desc or ja_desc, "ja": ja_desc, "vi": vi_desc or en_desc or ja_desc},
                "type": w["type"],
                "atk": w["atk"],
                "hit": w["hit"],
                "crit": w["crit"],
                "weight": w["weight"],
                "uses": w["uses"],
                "minRange": w["minRange"],
                "maxRange": w["maxRange"],
                "grade": w["grade"],
                "wpic": w["wpic"],
                "iconIndex": resolve_item_icon_index(iid),
                "artworkPath": (
                    f"assets/sprites/portraits_bf/BF{art_bf:03d}.webp"
                    if art_bf is not None and art_bf in bf_ids
                    else None
                ),
                "exclusiveCharId": w["exclusiveCharId"],
                "effectId": w["effectId"],
                "pricePerUse": w["pricePerUse"],
                "shopPrice": w["shopPrice"],
            }
        )
    item_by_id: dict[int, dict[str, Any]] = {it["id"]: it for it in items}

    # Terrains (27 entries; 15-byte inline stride @ 0xA0B08)
    terrains: list[dict[str, Any]] = []
    for i, te in enumerate(slps_jp["terrainEntries"]):
        tid = te["id"]
        ja = te["nameJa"]
        en = terrain_names_en[i] if i < len(terrain_names_en) else ""
        vi = terrain_names_vn[i] if i < len(terrain_names_vn) else ""
        if not ja and not en and te["avoid"] == 0 and te["def"] == 0:
            continue
        terrains.append(
            {
                "id": tid,
                "name": {"en": normalize_en_canonical(en or ja or f"Terrain #{tid}"), "ja": ja or en or f"Terrain #{tid}", "vi": vi or normalize_en_canonical(en) or ja or f"Terrain #{tid}"},
                "avoid": te["avoid"],
                "def": te["def"],
                "unk": te["unk"],
            }
        )

    # Load Walkthrough HTML or existing migrated walkthrough.json
    wt_html_path = pathlib.Path(args.walkthrough_html)
    wt_json_path = out_data / "walkthrough.json"
    if wt_html_path.exists():
        wt = parse_walkthrough_html(wt_html_path)
    elif wt_json_path.exists():
        wt = json.loads(wt_json_path.read_text("utf-8"))
    else:
        raise FileNotFoundError(f"Neither {wt_html_path} nor {wt_json_path} found.")

    wt_roster_by_id: dict[int, dict[str, Any]] = {}
    for row in wt["roster"]:
        if row.get("charId"):
            wt_roster_by_id[row["charId"]] = row

    # Scan EFxxx portrait inventory (BFxxx already decoded into bf_ids in [2/7])
    ef_ids: set[int] = {
        int(p.name[2:])
        for p in (extracted / "sprites/portraits").iterdir()
        if p.is_dir() and p.name.startswith("EF") and p.name[2:].isdigit()
    }

    def resolve_portrait_asset(pid: int, prefer: str = "bf") -> dict[str, str] | None:
        if pid <= 0:
            return None
        if prefer == "ef":
            if pid in ef_ids:
                return {"id": f"EF{pid:03d}", "path": f"assets/sprites/portraits/EF{pid:03d}/portrait.webp", "source": "IE1"}
            if pid in bf_ids:
                return {"id": f"BF{pid:03d}", "path": f"assets/sprites/portraits_bf/BF{pid:03d}.webp", "source": "EM1"}
        else:
            if pid in bf_ids:
                return {"id": f"BF{pid:03d}", "path": f"assets/sprites/portraits_bf/BF{pid:03d}.webp", "source": "EM1"}
            if pid in ef_ids:
                return {"id": f"EF{pid:03d}", "path": f"assets/sprites/portraits/EF{pid:03d}/portrait.webp", "source": "IE1"}
        return None

    # Build UDATA -> (mapId, chapterTitle) lookup from walkthrough + BM*.events.json + explicit table
    wt_title_by_map: dict[str, dict[str, str]] = {
        ch["mapId"]: ch["title"]
        for ch in wt.get("chapters", [])
        if ch.get("mapId") and isinstance(ch.get("title"), dict)
    }
    events_udata_to_map: dict[str, str] = {}
    for ev_p in sorted((extracted / "maps").glob("BM*.events.json")):
        bm_name = ev_p.name.split(".")[0]
        if bm_name not in wt_title_by_map:
            continue
        ev_txt = ev_p.read_text("utf-8", errors="ignore")
        for u_ref in re.findall(r"UDATA[A-Z0-9]+", ev_txt):
            uf_dat = f"{u_ref.upper()}.DAT"
            if uf_dat in ("UDATAE00.DAT", "UDATAE41.DAT", "UDATAD01.DAT"):
                continue
            events_udata_to_map.setdefault(uf_dat, bm_name)

    def resolve_udata_chapter(udata_file: str) -> tuple[str | None, dict[str, str]]:
        uf = udata_file.upper().replace(".JSON", ".DAT")
        stem = uf[:-4]
        if uf in UDATA_SPECIAL_LABELS:
            bm = UDATA_TO_BM_MAP.get(uf)
            return bm, UDATA_SPECIAL_LABELS[uf]
        bm = UDATA_TO_BM_MAP.get(uf) or events_udata_to_map.get(uf)
        if bm and bm in wt_title_by_map:
            return bm, wt_title_by_map[bm]
        if bm:
            return bm, {"en": f"Map {bm}", "ja": f"マップ {bm}", "vi": f"Bản đồ {bm}"}
        if stem.startswith("UDATAA"):
            return None, {"en": f"Arena Opponent ({stem})", "ja": f"闘技場 ({stem})", "vi": f"Đấu trường ({stem})"}
        if stem.startswith("UDATAV"):
            return None, {"en": f"2P VS Mode Preset ({stem})", "ja": f"対戦モード ({stem})", "vi": f"Chế độ Đối kháng VS ({stem})"}
        if stem.startswith("UDATAT"):
            return None, {"en": f"Trial / Bonus Squad ({stem})", "ja": f"トライアル・ボーナス ({stem})", "vi": f"Thử nghiệm / Đội hình Bonus ({stem})"}
        if stem.startswith("UDATAS"):
            return None, {"en": f"Story Event Squad ({stem})", "ja": f"イベント登場隊 ({stem})", "vi": f"Đội hình Sự kiện ({stem})"}
        if stem.startswith("UDATAE"):
            return None, {"en": f"Event / Reinforcement Squad ({stem})", "ja": f"援軍・イベント枠 ({stem})", "vi": f"Quân tăng viện / Sự kiện ({stem})"}
        m_num = re.match(r"^UDATA(\d+)$", stem)
        if m_num and 22 <= int(m_num.group(1)) <= 35:
            return None, {"en": f"World Map Skirmish ({stem})", "ja": f"ワールドマップ遭遇戦 ({stem})", "vi": f"Chạm trán Bản đồ ({stem})"}
        return None, {"en": f"Scenario Roster ({stem})", "ja": f"シナリオデータ ({stem})", "vi": f"Dữ liệu Màn chơi ({stem})"}

    # Scan all UDATA*.json rec["unit"] records
    char_udata_raw: dict[int, list[tuple[str, int, dict[str, Any]]]] = {}
    for ufile in sorted((extracted / "data/rosters").glob("UDATA*.json")):
        udata = json.loads(ufile.read_text("utf-8"))
        fname = udata["file"]
        for rec in udata.get("records", []):
            if rec.get("isZeroStub"):
                continue
            u = rec.get("unit")
            if not u:
                continue
            cid = int(u.get("nameId", 0))
            if cid <= 0:
                continue
            char_udata_raw.setdefault(cid, []).append((fname, rec["index"], u))

    # Identify boss charIds referenced in walkthrough boss blocks
    wt_boss_ids: set[int] = set()
    for ch in wt.get("chapters", []):
        ph = ch.get("proseHtml", "")
        bm = re.search(r'<div class="sblk blk-boss">.*?</div>(?=\s*<div class="sblk|\s*<details|\s*$)', ph, re.S)
        if bm:
            for m_id in re.findall(r'(?:charId=|C)(\d+)\b|\b(\d+):[^\s<,\(\)]*[^\x00-\x7F]', bm.group(0)):
                val = int(m_id[0] or m_id[1])
                if 1 <= val <= 268:
                    wt_boss_ids.add(val)
        for b_ent in ch.get("bosses") or []:
            if b_ent.get("charId"):
                wt_boss_ids.add(int(b_ent["charId"]))

    growth_by_id = {g["id"]: g for g in slps_jp["growths"]}
    title_by_char: dict[int, list[dict[str, Any]]] = {}
    for t in titles_en:
        title_by_char.setdefault(t["charId"], []).append(t)

    skill_name_by_id: dict[int, dict[str, str]] = {
        sid: {"en": n_en, "ja": n_ja, "vi": n_vi}
        for (sid, _k, n_en, n_ja, n_vi, *_rest) in SKILLS_META
    }

    def clean_roster_wt_html(raw_html: str) -> str:
        t = raw_html
        t = re.sub(r"\(\s*<code>Lv(\d+)</code>\s*,\s*<code>\d+</code>\s*\)", r"(Lv \1)", t)
        t = re.sub(r"\s*\(\s*<code>\d+</code>\s*\)", "", t)
        t = re.sub(r"<code>(\d+):([^<]+)</code>", lambda m: f"{skill_name_by_id[int(m.group(1))]['en']}" if int(m.group(1)) in skill_name_by_id and ":" not in m.group(2) and "(" not in m.group(2) else m.group(2), t)
        t = re.sub(r"\b(\d+):([A-Za-z][^<\(;,]+)\((\d+)\)", r"\2 (\3)", t)
        t = re.sub(r"\b(\d+):([A-Za-z][A-Za-z \'-]+)", r"\1:\2", t)
        # Replace remaining Skill/Item ID:Name pairs inside <b>Skills:</b> / <b>Gear:</b>
        def _repl_id_tok(m: re.Match) -> str:
            idx_num = int(m.group(1))
            label = m.group(2).strip()
            if idx_num in item_by_id and "(" in label:
                return label
            if idx_num in skill_name_by_id:
                return skill_name_by_id[idx_num]["en"]
            return label
        t = re.sub(r"\b(\d+):([^<,;]+)", _repl_id_tok, t)
        t = re.sub(r"\s*\(\s*<code>(?:SC|Sc|S)\s*\d+</code>(?:\s*/\s*<code>(?:SC|Sc|S)\s*\d+</code>)*\s*\)", "", t)
        t = re.sub(r"\s*<code>(?:SC|Sc|S|BM)\w*(?:\s*\d+)?</code>", "", t)
        t = re.sub(r"<code>([^<]+)</code>", r"\1", t)
        t = re.sub(r"\s{2,}", " ", t).strip()
        return normalize_en_canonical(t)

    def pick_canonical_udata(cid: int, recs: list[tuple[str, int, dict[str, Any]]]) -> tuple[str, int, dict[str, Any]]:
        campaign = [
            r for r in recs
            if not r[0].startswith("UDATAV")
            and not r[0].startswith("UDATAT")
            and r[0] not in ("UDATAE94.json", "UDATAS07.json")
            and not (cid == 254 and r[0] == "UDATAS01.json")
        ]
        pool = campaign or recs
        # For generic/common enemy units (cid >= 180 and non-playable/non-boss), prefer most frequent classId
        cls_counts: dict[int, int] = {}
        for _fn, _ix, u_r in pool:
            cl_id = int(u_r.get("classId", 0))
            cls_counts[cl_id] = cls_counts.get(cl_id, 0) + 1
        is_generic = wt_roster_by_id.get(cid) is None and cid not in wt_boss_ids and cid >= 180
        return min(
            pool,
            key=lambda r: (
                -cls_counts.get(int(r[2].get("classId", 0)), 0) if is_generic else 0,
                r[2]["lv"],
                0 if r[0] == "UDATAD01.json" else (1 if r[0] == "UDATAE00.json" else 2),
                r[0],
                r[1],
            ),
        )

    def compute_base_stats(u: dict[str, Any]) -> dict[str, int]:
        cls = class_by_id.get(u["classId"])
        if not cls:
            return {
                "hp": u["mhp"], "str": u["str"], "mag": u["mag"], "skl": u["skl"],
                "agi": u["agi"], "luk": u["luk"], "def": u["def"], "wlv": u["wlv"], "mov": u["mov"],
            }
        caps = cls["caps"]
        return {
            "hp": caps["mhp"] + u["mhp"],
            "str": min(caps["str"], max(0, caps["str"] - 15) + u["str"]),
            "mag": min(caps["mag"], max(0, caps["mag"] - 15) + u["mag"]),
            "skl": min(caps["skl"], max(0, caps["skl"] - 15) + u["skl"]),
            "agi": min(caps["agi"], max(0, caps["agi"] - 15) + u["agi"]),
            "luk": u["luk"],
            "def": min(caps["def"], max(0, caps["def"] - 15) + u["def"]),
            "wlv": min(caps["wlv"], max(0, caps["wlv"] - 15) + u["wlv"]),
            "mov": cls["mov"] + u["mov"],
        }

    # Characters array (active charNames)
    characters: list[dict[str, Any]] = []
    for c_ent in slps_jp["charNames"]:
        cid = c_ent["id"]
        ja = c_ent["nameJa"]
        en = char_names_en.get(cid, "")
        vi = char_names_vn.get(cid, "")
        g = growth_by_id.get(cid)
        wt_row = wt_roster_by_id.get(cid)
        raw_recs = char_udata_raw.get(cid, [])
        if not ja and not en and not wt_row:
            continue

        canon = pick_canonical_udata(cid, raw_recs) if raw_recs else None
        canon_u = canon[2] if canon else None

        # Collect ALL distinct portrait variants (imgId, bfId), preferring BFxxx for status portraits
        seen_pids: list[tuple[int, dict[str, Any], str]] = []
        seen_pid_set: set[int] = set()
        ordered_recs = ([canon] + [r for r in raw_recs if r is not canon]) if canon else raw_recs
        for fname_r, _idx_r, u_r in ordered_recs:
            for pid in (int(u_r.get("imgId", 0)), int(u_r.get("bfId", 0))):
                if cid == 132 and pid == 123:
                    continue  # UDATAE83 dummy imgId=123 belongs to Ocus Villager, not Miradona (BF430/EF430)
                if pid > 0 and pid not in seen_pid_set:
                    if resolve_portrait_asset(pid, prefer="bf"):
                        seen_pid_set.add(pid)
                        seen_pids.append((pid, u_r, fname_r))

        if wt_row and wt_row.get("portraitId"):
            m_ef = re.match(r"^EF(\d+)$", wt_row["portraitId"])
            if m_ef:
                wpid = int(m_ef.group(1))
                if wpid not in seen_pid_set and resolve_portrait_asset(wpid, prefer="bf"):
                    seen_pid_set.add(wpid)
                    seen_pids.insert(0, (wpid, canon_u or {}, "UDATAD01.json"))

        portraits_variants: list[dict[str, Any]] = []
        for idx_p, (pid, u_ctx, fn_ctx) in enumerate(seen_pids):
            res = resolve_portrait_asset(pid, prefer="bf")
            if not res:
                continue
            cls_ctx = class_by_id.get(u_ctx.get("classId", 0)) if u_ctx else None
            if cid == 162 and pid == 37:
                lbl = {"en": "Story / Casual", "ja": "会話・私服", "vi": "Thường phục / Cốt truyện"}
            elif len(seen_pids) > 1 and u_ctx:
                if u_ctx.get("ai", 0) in (13,):
                    lbl = {"en": f"Ally (Lv {u_ctx.get('lv', '?')})", "ja": f"味方 (Lv {u_ctx.get('lv', '?')})", "vi": f"Đồng minh (Lv {u_ctx.get('lv', '?')})"}
                elif cls_ctx:
                    lbl = cls_ctx["name"]
                else:
                    lbl = {"en": f"Variant {idx_p + 1}", "ja": f"差分 {idx_p + 1}", "vi": f"Biến thể {idx_p + 1}"}
            elif cls_ctx:
                lbl = cls_ctx["name"]
            else:
                lbl = {"en": "Default", "ja": "基本", "vi": "Mặc định"}
            portraits_variants.append(
                {
                    "id": res["id"],
                    "path": res["path"],
                    "label": lbl,
                    "source": res["source"],
                    "_pid": pid,
                }
            )

        # Zieg (id=12): primary must be BF029 (unmasked Zieg), 2nd variant BF044 (Dark Knight)
        if cid == 12:
            zieg_list: list[dict[str, Any]] = []
            if 29 in bf_ids:
                zieg_list.append(
                    {
                        "id": "BF029",
                        "path": "assets/sprites/portraits_bf/BF029.webp",
                        "label": {"en": "Zieg", "ja": "ジーク", "vi": "Jeek"},
                        "source": "EM1",
                        "_pid": 29,
                    }
                )
            if 44 in bf_ids:
                zieg_list.append(
                    {
                        "id": "BF044",
                        "path": "assets/sprites/portraits_bf/BF044.webp",
                        "label": {"en": "Dark Knight", "ja": "ダークナイト", "vi": "Hắc Kỵ Sĩ"},
                        "source": "EM1",
                        "_pid": 44,
                    }
                )
            for pv in portraits_variants:
                if pv.get("_pid") not in (29, 44):
                    zieg_list.append(pv)
            portraits_variants = zieg_list

        # Promoted Hero portraits: Runan (id=1) -> BF499, Holmes (id=37) -> BF214
        if cid == 1 and 499 in bf_ids and all(pv["id"] != "BF499" for pv in portraits_variants):
            portraits_variants.append(
                {
                    "id": "BF499",
                    "path": "assets/sprites/portraits_bf/BF499.webp",
                    "label": {"en": "Great Lord (Promoted)", "ja": "ロード（昇格後）", "vi": "Lãnh chúa (Thăng cấp)"},
                    "source": "EM1",
                    "_pid": 499,
                }
            )
        if cid == 37 and 214 in bf_ids and all(pv["id"] != "BF214" for pv in portraits_variants):
            portraits_variants.append(
                {
                    "id": "BF214",
                    "path": "assets/sprites/portraits_bf/BF214.webp",
                    "label": {"en": "Hero (Promoted)", "ja": "勇者（昇格後）", "vi": "Dũng sĩ (Thăng cấp)"},
                    "source": "EM1",
                    "_pid": 214,
                }
            )
        # Alternate & story portraits (/EM1/ BFxxx or /IE1/ EFxxx) attached to existing characters
        for alt_kind, alt_pid, alt_lbl in ALT_CHARACTER_PORTRAITS.get(cid, []):
            if alt_kind == "bf":
                if alt_pid in bf_ids:
                    alt_id_s = f"BF{alt_pid:03d}"
                    alt_path_s = f"assets/sprites/portraits_bf/BF{alt_pid:03d}.webp"
                    alt_src = "EM1"
                elif alt_pid in ef_ids:
                    alt_id_s = f"EF{alt_pid:03d}"
                    alt_path_s = f"assets/sprites/portraits/EF{alt_pid:03d}/portrait.webp"
                    alt_src = "IE1"
                else:
                    continue
            else:
                if alt_pid not in ef_ids:
                    continue
                alt_id_s = f"EF{alt_pid:03d}"
                alt_path_s = f"assets/sprites/portraits/EF{alt_pid:03d}/portrait.webp"
                alt_src = "IE1"
            if all(pv["id"] != alt_id_s for pv in portraits_variants):
                portraits_variants.append(
                    {
                        "id": alt_id_s,
                        "path": alt_path_s,
                        "label": alt_lbl,
                        "source": alt_src,
                        "_pid": alt_pid,
                    }
                )

        # Common enemies with imgId == 0 -> SLPS_031.77 0x8008c80c: BF(500 + classId + 150 * isFemale)
        if not portraits_variants and raw_recs:
            cls_freq: dict[tuple[int, bool], int] = {}
            for _fn_r, _ix_r, u_r in raw_recs:
                cl_id = int(u_r.get("classId", 0))
                if cl_id > 0:
                    key_cf = (cl_id, bool(u_r.get("isFemale")))
                    cls_freq[key_cf] = cls_freq.get(key_cf, 0) + 1
            seen_cards: set[int] = set()
            for (cl_id, is_fem), _cnt in sorted(cls_freq.items(), key=lambda kv: (-kv[1], kv[0])):
                card_pid = 500 + cl_id + (150 if is_fem else 0)
                if card_pid not in bf_ids or card_pid in xbox_bf_ids:
                    card_pid = 500 + cl_id
                if card_pid in bf_ids and card_pid not in xbox_bf_ids and card_pid not in seen_cards:
                    seen_cards.add(card_pid)
                    cls_obj = class_by_id.get(cl_id)
                    if len(cls_freq) > 1 and card_pid == 609:
                        card_lbl = {"en": "Mage (Male)", "ja": "まどうし (男)", "vi": "Ma đạo sư (Nam)"}
                    elif len(cls_freq) > 1 and card_pid == 761:
                        card_lbl = {"en": "Mage (Female)", "ja": "まどうし (女)", "vi": "Ma đạo sư (Nữ)"}
                    elif len(cls_freq) > 1 and card_pid == 768:
                        card_lbl = {"en": "Witch (Female)", "ja": "まじょ (女)", "vi": "Ma nữ (Nữ)"}
                    elif len(cls_freq) > 1 and card_pid == 618:
                        card_lbl = {"en": "Witch (Standard)", "ja": "まじょ (通常)", "vi": "Ma nữ (Thường)"}
                    elif cls_obj:
                        card_lbl = dict(cls_obj["name"])
                    else:
                        card_lbl = {"en": f"Class #{cl_id}", "ja": f"クラス #{cl_id}", "vi": f"Lớp #{cl_id}"}
                    portraits_variants.append(
                        {
                            "id": f"BF{card_pid:03d}",
                            "path": f"assets/sprites/portraits_bf/BF{card_pid:03d}.webp",
                            "label": card_lbl,
                            "source": "EM1",
                            "_pid": card_pid,
                        }
                    )

        # Ensure every character's portraits[].label values are unique in EN, JA, and VI
        seen_p_lbls: dict[str, set[str]] = {"en": set(), "ja": set(), "vi": set()}
        for pv in portraits_variants:
            pv["label"] = dict(pv["label"])
            for l_code in ("en", "ja", "vi"):
                base_l = str(pv["label"].get(l_code) or pv["id"]).strip()
                cand_l = base_l
                if cand_l in seen_p_lbls[l_code]:
                    cand_l = f"{base_l} ({pv['id']})"
                idx_dup = 2
                while cand_l in seen_p_lbls[l_code]:
                    cand_l = f"{base_l} ({pv['id']} #{idx_dup})"
                    idx_dup += 1
                pv["label"][l_code] = cand_l
                seen_p_lbls[l_code].add(cand_l)

        primary_pid = portraits_variants[0].get("_pid") if portraits_variants else None
        primary_src = portraits_variants[0].get("source") if portraits_variants else None
        for pv in portraits_variants:
            pv.pop("_pid", None)
        primary_portrait = portraits_variants[0] if portraits_variants else None

        talk_portrait_path: str | None = None
        if primary_pid and primary_pid in ef_ids and (primary_pid < 500 or primary_src == "IE1"):
            talk_portrait_path = f"assets/sprites/portraits/EF{primary_pid:03d}/portrait.webp"
        else:
            for sp_pid, _u_ctx, _fn_ctx in seen_pids:
                if sp_pid in ef_ids:
                    talk_portrait_path = f"assets/sprites/portraits/EF{sp_pid:03d}/portrait.webp"
                    break
            if not talk_portrait_path:
                for alt_kind, alt_pid, _alt_lbl in ALT_CHARACTER_PORTRAITS.get(cid, []):
                    if alt_pid in ef_ids and (alt_kind == "ef" or alt_pid < 500):
                        talk_portrait_path = f"assets/sprites/portraits/EF{alt_pid:03d}/portrait.webp"
                        break
        if cid == 12 and 533 in ef_ids:
            talk_portrait_path = "assets/sprites/portraits/EF533/portrait.webp"

        raw_appearances = []
        for fn_r, idx_r, u_r in raw_recs:
            ap_map_id, ap_ch_title = resolve_udata_chapter(fn_r)
            raw_appearances.append(
                {
                    "file": fn_r,
                    "mapId": ap_map_id,
                    "chapterTitle": ap_ch_title,
                    "index": idx_r,
                    "level": u_r["lv"],
                    "classId": u_r["classId"],
                    "aiByte": u_r.get("ai", 0),
                    "items": [
                        {"itemId": x["itemId"], "uses": x["uses"]}
                        for x in (u_r.get("weapons", []) + u_r.get("items", []))
                        if x.get("itemId", 0) > 0
                    ],
                }
            )
        dedup_map: dict[tuple[str, int, int], dict[str, Any]] = {}
        for ap_entry in raw_appearances:
            dk = (ap_entry.get("mapId") or ap_entry["file"], ap_entry["classId"], ap_entry["level"])
            prev = dedup_map.get(dk)
            if prev is None or len(ap_entry.get("items") or []) > len(prev.get("items") or []):
                dedup_map[dk] = ap_entry
        appearances = list(dedup_map.values())

        # Accurate 6-way rosterGroup classification for Characters page tabs
        STORY_NPC_IDS = {
            48, 50, 76, 78, 79, 80, 81, 89, 122, 127, 129,
            130, 131, 132, 179, 252, 253, 261, 263, 264, 266,
        }
        NAMED_CLASS_CARD_BOSS_IDS = {105, 251, 254, 255}
        UNUSED_UNIT_IDS = {111, 112, 113, 114}
        if wt_row is not None:
            role = "playable"
        elif cid in STORY_NPC_IDS or cid in UNUSED_UNIT_IDS:
            role = "npc"
        elif cid in wt_boss_ids or (canon_u and (canon_u.get("hasTitle") or (canon_u.get("imgId", 0) > 0 and cid < 180))):
            role = "boss"
        else:
            role = "npc"

        is_trial_only = bool(appearances) and all(
            str(a.get("file", "")).startswith(("UDATAT", "UDATAV")) for a in appearances
        )
        if wt_row is not None:
            roster_group = "playable"
        elif cid in STORY_NPC_IDS:
            roster_group = "npc"
        elif cid in UNUSED_UNIT_IDS:
            roster_group = "named_no_portrait"
        elif (primary_pid is not None and primary_pid < 500) and is_trial_only:
            roster_group = "trial"
        elif (primary_pid is not None and primary_pid < 500) or cid in NAMED_CLASS_CARD_BOSS_IDS:
            roster_group = "boss"
        elif primary_portrait is not None:
            roster_group = "common_enemy"
        else:
            roster_group = "named_no_portrait"

        starting_weapons = (
            [
                {
                    "itemId": w["itemId"],
                    "uses": w["uses"],
                    "kills": w.get("kills", 0),
                    "dropFlag": bool(w.get("dropFlag")),
                }
                for w in canon_u.get("weapons", [])
                if w.get("itemId", 0) > 0
            ]
            if canon_u
            else []
        )
        starting_items = (
            [
                {
                    "itemId": it["itemId"],
                    "uses": it["uses"],
                    "kills": it.get("kills", 0),
                    "dropFlag": bool(it.get("dropFlag")),
                }
                for it in canon_u.get("items", [])
                if it.get("itemId", 0) > 0
            ]
            if canon_u
            else []
        )

        # SLPS_031.77 0x80051f24..0x80052090 + 0xAF38C personal map unit chibi sprites (/U1/UxxxS.AR S_D.TIM + S_D_{pal}.CLT)
        char_is_female = bool(canon_u.get("isFemale")) if canon_u else False
        def_cls_id = canon_u["classId"] if canon_u else None
        units_chars_dir = out_assets / "sprites/units_chars"
        units_chars_dir.mkdir(parents=True, exist_ok=True)

        def _resolve_u_and_pal(target_cid: int, target_cls_id: int | None, is_fem: bool) -> tuple[int, int]:
            u_ovr, p_idx = slps_af38c_map.get((target_cid, target_cls_id or 0), (0, 0))
            if u_ovr > 0 and u_ovr in available_u_ids:
                u_resolved = u_ovr
            elif target_cid == 5 and target_cls_id in (34, 36, 54) and 54 in available_u_ids:
                u_resolved = 54
            elif target_cls_id is not None:
                if is_fem and (200 + target_cls_id) in available_u_ids:
                    u_resolved = 200 + target_cls_id
                elif target_cls_id in available_u_ids:
                    u_resolved = target_cls_id
                elif (target_cls_id - 1) in available_u_ids:
                    u_resolved = target_cls_id - 1
                else:
                    u_resolved = 140 if 140 in available_u_ids else 0
            else:
                u_resolved = 140 if 140 in available_u_ids else 0
            return u_resolved, p_idx

        def _write_char_unit_sprite(target_cid: int, u_num: int, pal_num: int) -> str | None:
            ar_ent = u1_s_archives.get(u_num)
            if not ar_ent or "S_D.TIM" not in ar_ent:
                return None
            tim_buf = bytearray(ar_ent["S_D.TIM"])
            clt_key = f"S_D_{pal_num}.CLT"
            if pal_num > 0 and clt_key in ar_ent:
                cd = ar_ent[clt_key]
                cmagic = struct.unpack_from("<I", cd, 0)[0]
                coff = 20 if cmagic == 0x10 else 0
                cbytes = cd[coff : coff + min(512, len(cd) - coff)]
                tim_buf[20 : 20 + len(cbytes)] = cbytes
            im_u = decode_tim_rgba(bytes(tim_buf), force_opaque=False)
            if im_u is None:
                return None
            fname_u = f"C{target_cid:03d}_U{u_num:03d}_s_d.webp"
            im_u.save(units_chars_dir / fname_u, "WEBP", lossless=True, method=4)
            return f"assets/sprites/units_chars/{fname_u}"

        u_char_id, base_pal_idx = _resolve_u_and_pal(cid, def_cls_id, char_is_female)
        has_personal_unit = (wt_row is not None) or ((cid, def_cls_id or 0) in slps_af38c_map)
        personal_sprite_path = _write_char_unit_sprite(cid, u_char_id, base_pal_idx) if has_personal_unit else None
        char_map_sprite_path = personal_sprite_path or f"assets/sprites/units/U{u_char_id:03d}/s_d.webp"
        char_map_sprite_meta = f"assets/sprites/units/U{u_char_id:03d}/s_d.json"

        innate_ids = list(canon_u.get("skillIds", [])) if canon_u else []
        innate_set = set(innate_ids)
        promo_skills: list[dict[str, Any]] = []
        if wt_row and cid in PLAYABLE_PROMO_META:
            promo_status, promo_steps_meta, raw_super_ok, promo_summary = PLAYABLE_PROMO_META[cid]
            seen_promo_skill: set[tuple[int, int]] = set()
            for (st_cid, _meth, _iid, _mlv, _sn) in promo_steps_meta:
                if not st_cid or st_cid not in class_by_id:
                    continue
                t_cls = class_by_id[st_cid]
                for sk_id in t_cls.get("skillIds", []):
                    if sk_id not in innate_set and (st_cid, sk_id) not in seen_promo_skill:
                        seen_promo_skill.add((st_cid, sk_id))
                        promo_skills.append({
                            "classId": st_cid,
                            "className": t_cls["name"],
                            "skillId": sk_id,
                            "source": "class_innate",
                            "level": None,
                        })
                if g:
                    for cs in g.get("conditionalSkills", []):
                        if cs.get("requiredClassId") == st_cid:
                            sk_id = int(cs["skillId"])
                            if (st_cid, sk_id) not in seen_promo_skill:
                                seen_promo_skill.add((st_cid, sk_id))
                            promo_skills.append({
                                "classId": st_cid,
                                "className": t_cls["name"],
                                "skillId": sk_id,
                                "source": "class_level",
                                "level": int(cs["level"]),
                            })
            promo_steps_built: list[dict[str, Any]] = []
            for (st_cid, st_meth, st_iid, st_lv, st_note) in promo_steps_meta:
                st_u_id, st_pal = _resolve_u_and_pal(cid, st_cid, char_is_female)
                st_personal_path = _write_char_unit_sprite(cid, st_u_id, st_pal) if st_cid else None
                promo_steps_built.append({
                    "targetClassId": st_cid,
                    "targetClassName": (
                        class_by_id[st_cid]["name"]
                        if st_cid and st_cid in class_by_id
                        else {"en": "Unknown", "ja": "不明", "vi": "Không rõ"}
                    ),
                    "method": st_meth,
                    "itemId": st_iid,
                    "minLevel": st_lv,
                    "note": st_note,
                    "mapSpritePath": st_personal_path or (f"assets/sprites/units/U{st_u_id:03d}/s_d.webp" if st_cid else None),
                    "mapSpriteMetaPath": f"assets/sprites/units/U{st_u_id:03d}/s_d.json" if st_cid else None,
                })
            promo_block = {
                "status": promo_status,
                "steps": promo_steps_built,
                "superProofEligible": bool(raw_super_ok) if promo_status != "none" else False,
                "summary": promo_summary,
            }
        else:
            promo_block = None

        characters.append(
            {
                "id": cid,
                "name": {"en": normalize_en_canonical(en or ja), "ja": ja or en, "vi": vi or normalize_en_canonical(en) or ja},
                "role": role,
                "rosterGroup": roster_group,
                "isPlayable": wt_row is not None,
                "isFemale": char_is_female,
                "rosterOrder": wt_row["order"] if wt_row else None,
                "portraitId": primary_portrait["id"] if primary_portrait else None,
                "portraitPath": primary_portrait["path"] if primary_portrait else None,
                "talkPortraitPath": talk_portrait_path,
                "portraits": portraits_variants,
                "mapSpriteId": f"U{u_char_id:03d}",
                "mapSpritePath": char_map_sprite_path,
                "mapSpriteMetaPath": char_map_sprite_meta,
                "titles": [t["name"] for t in title_by_char.get(cid, [])],
                "defaultClassId": def_cls_id,
                "baseLevel": canon_u["lv"] if canon_u else None,
                "baseStats": compute_base_stats(canon_u) if canon_u else None,
                "maxHpCap": 60,
                "luckCap": 30,
                "movCap": 12,
                "innateSkillIds": innate_ids,
                "promotionSkills": promo_skills,
                "startingWeapons": starting_weapons,
                "startingItems": starting_items,
                "appearances": appearances,
                "dialogueRefs": [],
                "growths": {
                    "hp": g["hp"], "str": g["str"], "skl": g["skl"], "agi": g["agi"],
                    "luk": g["luk"], "def": g["def"], "wlv": g["wlv"], "mag": g["mag"], "mov": g["mov"],
                } if g else None,
                "conditionalSkills": g["conditionalSkills"] if g else [],
                "promotion": promo_block,
                "joinInfo": (
                    {
                        "mapId": PLAYABLE_JOIN_META[cid][0],
                        "chapterId": PLAYABLE_JOIN_META[cid][1],
                        "text": {
                            "en": normalize_en_canonical(PLAYABLE_JOIN_META[cid][2]),
                            "ja": PLAYABLE_JOIN_META[cid][3],
                            "vi": PLAYABLE_JOIN_META[cid][4],
                        },
                    }
                    if wt_row and cid in PLAYABLE_JOIN_META
                    else None
                ),
                "walkthrough": {
                    "baseClassHtml": clean_roster_wt_html(wt_row["baseClassHtml"]),
                    "joinHtml": clean_roster_wt_html(wt_row["joinHtml"]),
                    "promotionHtml": clean_roster_wt_html(wt_row["promotionHtml"]),
                    "notesHtml": clean_roster_wt_html(wt_row["notesHtml"]),
                } if wt_row else None,
            }
        )

    char_by_id: dict[int, dict[str, Any]] = {c["id"]: c for c in characters}

    # Skills (32 skills + reverse learner index strictly limited to playable heroes)
    skill_learners: dict[int, dict[str, list[Any]]] = {s[0]: {"characters": [], "classes": []} for s in SKILLS_META}
    seen_skill_chars: dict[int, set[int]] = {s[0]: set() for s in SKILLS_META}
    source_order = {"innate": 0, "level": 1, "promotion": 2, "event": 3}
    for ch in characters:
        if ch.get("role") != "playable" and not ch.get("isPlayable"):
            continue
        cid = ch["id"]
        for sid in ch.get("innateSkillIds") or []:
            if sid in skill_learners and cid not in seen_skill_chars[sid]:
                seen_skill_chars[sid].add(cid)
                skill_learners[sid]["characters"].append(
                    {"charId": cid, "level": None, "requiredClassId": 0, "source": "innate"}
                )
        for cs in ch.get("conditionalSkills") or []:
            sid = cs["skillId"]
            if sid in skill_learners and cid not in seen_skill_chars[sid]:
                seen_skill_chars[sid].add(cid)
                skill_learners[sid]["characters"].append(
                    {"charId": cid, "level": cs["level"], "requiredClassId": cs["requiredClassId"], "source": "level"}
                )
        for ps in ch.get("promotionSkills") or []:
            sid = ps.get("skillId")
            if sid in skill_learners and cid not in seen_skill_chars[sid]:
                seen_skill_chars[sid].add(cid)
                skill_learners[sid]["characters"].append(
                    {"charId": cid, "level": None, "requiredClassId": ps.get("classId") or 0, "source": "promotion"}
                )
    # Event-learned playable skill: Plum (#65) gains Dance (#13) on Map 14 Dancer Rescue
    if 13 in skill_learners and 65 in char_by_id and 65 not in seen_skill_chars[13]:
        seen_skill_chars[13].add(65)
        skill_learners[13]["characters"].append(
            {"charId": 65, "level": None, "requiredClassId": 0, "source": "event"}
        )
    for sid in skill_learners:
        skill_learners[sid]["characters"].sort(
            key=lambda e: (source_order.get(e.get("source") or "level", 9), e.get("level") or 0, e["charId"])
        )
    for cl in classes:
        cl_en = ((cl.get("name") or {}).get("en") or "").strip()
        cl_ja = ((cl.get("name") or {}).get("ja") or "").strip()
        if cl_en in ("", "-", "—") or cl_ja in ("", "ー", "-", "—"):
            continue
        for sid in cl.get("skillIds") or []:
            if sid in skill_learners:
                skill_learners[sid]["classes"].append(cl["id"])

    skills = [
        {
            "id": sid,
            "key": key,
            "iconIndex": SKILL_ICON_INDEX[sid],
            "name": {"en": n_en, "ja": n_ja, "vi": n_vi},
            "maskHex": mask,
            "category": cat,
            "formula": formula,
            "description": {"en": d_en, "ja": d_ja, "vi": d_vi},
            "learners": skill_learners[sid],
        }
        for (sid, key, n_en, n_ja, n_vi, mask, cat, formula, d_en, d_ja, d_vi) in SKILLS_META
    ]
    skill_by_id: dict[int, dict[str, Any]] = {s["id"]: s for s in skills}

    # Clean walkthrough chapters and extract structured recruits & bosses arrays
    char_ja_to_id = {c["name"]["ja"]: c["id"] for c in characters if c["name"]["ja"]}
    cls_ja_to_id = {c["name"]["ja"]: c["id"] for c in classes if c["name"]["ja"]}
    item_ja_to_id = {it["name"]["ja"].lstrip("☆★"): it["id"] for it in items if it["name"]["ja"]}

    def clean_walkthrough_html(s: str) -> str:
        s = re.sub(r'<div class="sblk blk-rom">.*?</div>(?=\s*<div class="sblk|\s*<details|\s*$)', "", s, flags=re.S)
        s = re.sub(r'<details class="ghidra-mini">.*?</details>', "", s, flags=re.S)

        def repl_sk(m: re.Match) -> str:
            parts: list[str] = []
            for tok in m.group(1).split(","):
                tok = tok.strip()
                if not tok:
                    continue
                mm = re.match(r"(\d+)(?::(.*))?$", tok)
                if mm:
                    sid = int(mm.group(1))
                    parts.append(skill_by_id[sid]["name"]["en"] if sid in skill_by_id else (mm.group(2) or f"Skill #{sid}"))
                else:
                    parts.append(tok)
            return "Skills: " + ", ".join(parts) if parts else ""

        s = re.sub(r"(?:<code>)?sk=\[([^\]]*)\](?:</code>)?", repl_sk, s)
        s = re.sub(
            r"Skills:\s*(?:<code>)?\[([0-9,\s]+)\](?:</code>)?",
            lambda m: "Skills: " + ", ".join(skill_by_id[int(x.strip())]["name"]["en"] for x in m.group(1).split(",") if x.strip() and int(x.strip()) in skill_by_id),
            s,
        )

        def repl_id_jp(m: re.Match) -> str:
            num = int(m.group(1))
            jp = m.group(2).strip()
            jp_clean = jp.lstrip("☆★")
            uses = m.group(3) or m.group(4)
            star = "★" if jp.startswith(("☆", "★")) else ""
            name = None
            if uses is not None or jp_clean in item_ja_to_id:
                iid = item_ja_to_id.get(jp_clean, num)
                if iid in item_by_id:
                    name = star + item_by_id[iid]["name"]["en"].lstrip("@*")
            elif jp in char_ja_to_id:
                name = char_by_id[char_ja_to_id[jp]]["name"]["en"]
            elif jp in cls_ja_to_id:
                name = class_by_id[cls_ja_to_id[jp]]["name"]["en"]
            elif num in char_by_id and char_by_id[num]["name"]["ja"] == jp:
                name = char_by_id[num]["name"]["en"]
            elif num in class_by_id and class_by_id[num]["name"]["ja"] == jp:
                name = class_by_id[num]["name"]["en"]
            if not name:
                if num in char_by_id and not uses:
                    name = char_by_id[num]["name"]["en"]
                elif num in class_by_id and not uses:
                    name = class_by_id[num]["name"]["en"]
                else:
                    name = jp
            return f"{name} ({uses})" if uses else name

        s = re.sub(r"\bC(\d+)\s+([^\s<,\(\)]+)", lambda m: char_by_id.get(int(m.group(1)), {}).get("name", {}).get("en", m.group(2)), s)
        s = re.sub(r"\bCL(\d+)\s+([^\s<,\(\)]+)", lambda m: class_by_id.get(int(m.group(1)), {}).get("name", {}).get("en", m.group(2)), s)
        s = re.sub(r"\b(\d+):([^\s<,\(\)\[\]:]*[^\x00-\x7F][^\s<,\(\)\[\]:]*)(?:\[(\d+)\]|\((\d+)\))?", repl_id_jp, s)
        s = re.sub(r"<code>(\d+):([A-Za-z][^<]*)</code>", r"<code>\2</code>", s)
        s = re.sub(r"\b\d+:([A-Za-z][A-Za-z \'-]+)", r"\1", s)

        for jp, iid in sorted(item_ja_to_id.items(), key=lambda x: -len(x[0])):
            if len(jp) >= 2:
                en = item_by_id[iid]["name"]["en"].lstrip("@*")
                s = s.replace(f"☆{jp}", f"★{en}").replace(f"★{jp}", f"★{en}").replace(jp, en)
        for jp, cid_j in sorted(char_ja_to_id.items(), key=lambda x: -len(x[0])):
            if len(jp) >= 2:
                s = s.replace(jp, char_by_id[cid_j]["name"]["en"])
        for jp, cid_j in sorted(cls_ja_to_id.items(), key=lambda x: -len(x[0])):
            if len(jp) >= 2:
                s = s.replace(jp, class_by_id[cid_j]["name"]["en"])

        s = re.sub(r",?\s*<code>?charId=\d+</code>?", "", s)
        s = re.sub(r"<code>?weapons=\[\]</code>?", "no starting weapons", s)
        s = re.sub(r",?\s*(?:<code>)?ai=\([^\)]*\)(?:</code>)?(?:\s*\w+)?", "", s)
        s = re.sub(r",?\s*AI(?:=|\s*<code>)?(?:0x[0-9A-Fa-f]+|\d+/\d+)(?:</code>)?", "", s)
        s = re.sub(r",?\s*(?:<code>)?team=\d+(?:</code>)?", "", s)
        s = re.sub(r",?\s*(?:<code>)?dropFlag(?:=(?:True|False))?(?:</code>)?", "", s)
        s = re.sub(r",?\s*(?:<code>)?spotCode\s*[=:]?\s*\d+(?:</code>)?", "", s)
        s = re.sub(r",?\s*(?:<code>)?(?:eventType|terrainId|eventSceneId|itemId)\s*=\s*\d+(?:</code>)?", "", s)
        s = re.sub(r"\s*-&gt;\s*<code>DIALOGUE\s+\d+</code>", "", s)
        s = re.sub(r"\s*-&gt;\s*victory\s*<code>msg\s+\d+</code>", " (victory)", s)
        s = re.sub(r",?\s*(?:<code>)?id\d+,\s*u(\d+)(?:</code>)?", r" (\1 uses)", s)
        s = re.sub(r"\(\s*<code>?id\d+</code>?\s*,", "(", s)
        s = re.sub(r"\s*<code>?\(\s*id\d+\s*\)</code>?", "", s)
        s = re.sub(r"\(id(\d+)\)", "", s)
        s = re.sub(r"\s*<code>?id\d+</code>?", "", s)
        s = re.sub(r",?\s*(?:<code>)?eff=\d+(?:</code>)?", "", s)
        s = re.sub(r"Skills:\s*(?:<code>)?\[\](?:</code>)?", "Skills: None", s)
        s = re.sub(r"\(\(([^()]+)\)\)", r"(\1)", s)
        s = re.sub(r"\s+in\s+TMJ\)", ")", s)
        s = re.sub(r"\s+event\s*&amp;\)", ")", s)
        s = re.sub(r"(?:<code>)?OP_[0-9A-Fa-f]+(?:\s+[^<;\)]*)?(?:</code>)?", "", s)
        s = re.sub(r"(?:<code>)?SUB_VM(?:\([^\)]*\)|\s+[^<;\)]*)?(?:</code>)?", "", s)
        s = re.sub(r"(?:<code>)?IF_COND\([^\)]*\)(?:</code>)?", "", s)
        s = re.sub(r"leaves via\s*(?:<code>)?REMOVE_UNIT(?:</code>)?", "leaves the map", s)
        s = re.sub(r"(?:<code>)?REMOVE_UNIT(?:</code>)?", "leaves the map", s)
        s = re.sub(r"(?:<code>)?UDATA\w*(?:\.DAT|\.json)?(?:\[\d+\])?(?:</code>)?", "", s)
        s = re.sub(r"\bMasterCatalog\.cs[^\.;<\)]*", "", s)
        s = re.sub(r"\b(?:Web|FEWiki)-verified\b", "", s)
        s = re.sub(r"\bGhidra(?:\s+RE|\s+disassembly)?\b", "", s)
        s = re.sub(r"\((?:<code>)?(?:S|SC|Sc)\s*\d+(?:\s*/\s*(?:S|SC|Sc)\s*\d+)*(?:</code>)?\)", "", s)
        s = re.sub(r"\b(?:Scene|Sc|SC)\s+\d+\b", "", s)
        s = re.sub(r"\bS\d{3}\b", "", s)
        s = re.sub(r"\b(?:grp\d+(?:\[\d+\])?|PG\[\d+\])\b", "", s)
        s = re.sub(r"<code>\s*</code>", "", s)
        s = re.sub(r"(<strong>([^<]+)</strong>\s*\(\s*)<code>\2</code>(\s*,?\s*)", r"\1", s)
        s = re.sub(r"\(\s*[,;/\s]*\)", "", s)
        s = re.sub(r"\(\s*,\s*", "(", s)
        s = re.sub(r",\s*,", ",", s)
        s = re.sub(r"\(\s+\)", "", s)
        s = re.sub(r"\s+\)", ")", s)
        s = re.sub(r"★\s+★", "★", s)
        s = re.sub(r"\s{2,}", " ", s)
        return normalize_en_canonical(s).strip()

    ENDING_SLIDES_META: dict[int, dict[str, str]] = {
        0: {"en": "Epilogue I — Liberation of Lieberia", "ja": "エピローグ I — リベリア大陸の解放", "vi": "Vĩ thanh I — Giải phóng Lục địa Lieberia"},
        1: {"en": "Epilogue II — Prince Runan's Return to Reeve", "ja": "エピローグ II — リュナン王子のリーヴェ帰還", "vi": "Vĩ thanh II — Vương tử Runan trở về cố quốc Reeve"},
        2: {"en": "Epilogue III — Reunion of the Four Kingdoms", "ja": "エピローグ III — 四王国の再会と誓い", "vi": "Vĩ thanh III — Hội ngộ và Lời thề Tứ Quốc"},
        3: {"en": "Epilogue IV — Yutona's Blessing & the Maidens", "ja": "エピローグ IV — ユトナの祝福と巫女たち", "vi": "Vĩ thanh IV — Phước lành của Nữ thần Yutona & Các Thánh nữ"},
        4: {"en": "Epilogue V — Holmes & Granada's New Horizon", "ja": "エピローグ V — ホームズとグラナダの新時代", "vi": "Vĩ thanh V — Holmes & Chân trời mới của Granada"},
        5: {"en": "Epilogue VI — Chronicles End: Memory of Heroes", "ja": "エピローグ VI — ユトナ英雄戦記 終幕", "vi": "Vĩ thanh VI — Khép lại Trường ca Anh hùng Yutona"},
    }

    # Canonical first-join recruit list per chapter (true new recruits only; omits returning-hero prose mentions)
    CANONICAL_CHAPTER_RECRUITS: dict[str, list[int]] = {}
    for _j_cid, (_j_mid, _j_chid, _j_en, _j_ja, _j_vi) in PLAYABLE_JOIN_META.items():
        CANONICAL_CHAPTER_RECRUITS.setdefault(_j_chid, []).append(_j_cid)
    # Canonical recruit fixes for branched/early/late clarity without duplicating returning heroes:
    # Map 2: Enteh(10), Bartz(8), Julia(9), Plum(65) | Map 4: Martel(15), Vega(14), Raffin(40), Esther(45), Raquel(74)
    # Map 5: Zieg(12), Maruj(7) | Map 6: Mel(21), Norton(19) | Map 7: Tom(17), Roger(18)
    # Map 8: Holmes(37), Shigen(38), Katri(20), Xeno(29), Juni(53)
    # Map 9: Meriel(22), Narcus(13) | Map 10: Sharon(41), Billford(24), Mintz(28), Leonie(23)
    # Map 11: Samson(84), Alicia(72) | Map 12: Attrom(85) | Map 13: Krishna(87), Maerchen(146)
    # Map 15: San(33), Frau(34), Lyria(75) | Map 17: Lionheart(25), Shirou(27)
    # Map 19: Lofal(68) | Map 21: Verna(73) | Map 22: Zachariah(88) | Map 23: Bud(32), Rishel(35)
    # Map 25: Letena(31), Rebecca(70) | Map 26A & 26B: Lina(36) | Map 29: Renee(30)
    # Map 30: Yoda(69) | Map 31: Sierra(156) | Map 34: Hagar(77) | Map 40: Sennet(47), Tia(49), Alfred(83)
    CANONICAL_CHAPTER_RECRUITS["map-2-bm02-subduing-the-bandits"] = [10, 8, 9, 65]
    CANONICAL_CHAPTER_RECRUITS["map-4-bm04-tragic-soldiers"] = [15, 40, 45, 74, 14]
    CANONICAL_CHAPTER_RECRUITS["map-5-bm05-beyond-the-legend"] = [12, 7]
    CANONICAL_CHAPTER_RECRUITS["map-6-bm06-across-the-river"] = [21, 19]
    CANONICAL_CHAPTER_RECRUITS["map-8-bm08-holy-dragon-neuron"] = [37, 38, 20, 29, 53]
    CANONICAL_CHAPTER_RECRUITS["map-9-bm90-not-bm09-two-paths"] = [22, 13]
    CANONICAL_CHAPTER_RECRUITS["map-11-the-mage-of-leda-taurus-caves"] = [84, 72]
    CANONICAL_CHAPTER_RECRUITS["map-12-the-youth-from-brahd-mars-harbor"] = [85]
    CANONICAL_CHAPTER_RECRUITS["map-13-the-sea-serpent-of-senay"] = [87, 146]
    CANONICAL_CHAPTER_RECRUITS["map-14-holmes-the-hero-town-of-oaks"] = []
    CANONICAL_CHAPTER_RECRUITS["map-15-the-oasis-brahd"] = [34, 33, 75]
    CANONICAL_CHAPTER_RECRUITS["map-16-monsters-from-the-darkness-mermel-caves"] = []
    CANONICAL_CHAPTER_RECRUITS["map-17-warriors-of-the-plains-selba-plains"] = [25, 27]
    CANONICAL_CHAPTER_RECRUITS["map-18-the-black-forest"] = []
    CANONICAL_CHAPTER_RECRUITS["map-19-a-chance-encounter"] = [68]
    CANONICAL_CHAPTER_RECRUITS["map-20-frontier-battle"] = []
    CANONICAL_CHAPTER_RECRUITS["map-21-the-demon-dragon-kranion"] = [73]
    CANONICAL_CHAPTER_RECRUITS["map-22-old-general-zachariah"] = [88]
    CANONICAL_CHAPTER_RECRUITS["map-23-tears-of-the-maiden"] = [35, 32]
    CANONICAL_CHAPTER_RECRUITS["map-24-the-river-of-leeve-leeve-river"] = []
    CANONICAL_CHAPTER_RECRUITS["map-26a-ghost-operation"] = [36]
    CANONICAL_CHAPTER_RECRUITS["map-26b-the-black-scion"] = [36]
    CANONICAL_CHAPTER_RECRUITS["map-29-flag-of-the-sea-lion"] = [30]
    CANONICAL_CHAPTER_RECRUITS["map-30-the-legendary-swordsman"] = [69]
    CANONICAL_CHAPTER_RECRUITS["map-32-temple-of-salia"] = []
    CANONICAL_CHAPTER_RECRUITS["map-33-sacred-sword-salia"] = []
    CANONICAL_CHAPTER_RECRUITS["map-36-city-of-love-sorrow"] = []
    for _cid_clr in list(CANONICAL_CHAPTER_RECRUITS.keys()):
        if _cid_clr not in ("map-1-bm01-arrival-at-wellt", "interlude-wellt-palace-first-pick-post-map-1-pre-map-2",
                            "interlude-port-torus-first-party-split-post-map-8-pre-map-9", "map-2-bm02-subduing-the-bandits",
                            "map-4-bm04-tragic-soldiers", "map-5-bm05-beyond-the-legend", "map-6-bm06-across-the-river",
                            "map-7-bm07-liberation-of-wellt", "map-8-bm08-holy-dragon-neuron", "map-9-bm90-not-bm09-two-paths",
                            "map-10-bm10-freedom-and-justice", "map-11-the-mage-of-leda-taurus-caves",
                            "map-12-the-youth-from-brahd-mars-harbor", "map-13-the-sea-serpent-of-senay",
                            "map-15-the-oasis-brahd", "map-17-warriors-of-the-plains-selba-plains",
                            "map-19-a-chance-encounter", "map-21-the-demon-dragon-kranion",
                            "map-22-old-general-zachariah", "map-23-tears-of-the-maiden", "map-25-desert-storm",
                            "map-26a-ghost-operation", "map-26b-the-black-scion", "map-29-flag-of-the-sea-lion",
                            "map-30-the-legendary-swordsman", "map-31-traitor", "map-34-total-war", "map-40-evil-god-and-goddess"):
            CANONICAL_CHAPTER_RECRUITS[_cid_clr] = []

    def build_boss_localized_notes(ent: dict[str, Any], clean_en: str) -> dict[str, str]:
        cls_nm = ent.get("className") or {}
        lv = ent.get("level") or "?"
        sks_ja = "・".join(s["name"]["ja"] for s in ent.get("skills") or [] if isinstance(s.get("name"), dict)) or "なし"
        sks_vi = ", ".join(s["name"]["vi"] for s in ent.get("skills") or [] if isinstance(s.get("name"), dict)) or "Không có"
        drp_ja = "・".join(d["name"]["ja"] for d in ent.get("drops") or [] if isinstance(d.get("name"), dict))
        drp_vi = ", ".join(d["name"]["vi"] for d in ent.get("drops") or [] if isinstance(d.get("name"), dict))
        wp_ja = "・".join(f"{it['name']['ja']}({it.get('uses')})" for it in ent.get("items") or [] if isinstance(it.get("name"), dict)) or "なし"
        wp_vi = ", ".join(f"{it['name']['vi']} ({it.get('uses')})" for it in ent.get("items") or [] if isinstance(it.get("name"), dict)) or "Không có"
        ja_txt = f"クラス: {cls_nm.get('ja', '?')} Lv{lv} ／ 技能: {sks_ja} ／ 所持: {wp_ja}" + (f" ／ ドロップ: {drp_ja}" if drp_ja else "")
        vi_txt = f"Lớp: {cls_nm.get('vi', '?')} Lv{lv} | Kỹ năng: {sks_vi} | Trang bị: {wp_vi}" + (f" | Rơi đồ: {drp_vi}" if drp_vi else "")
        return {"en": clean_en, "ja": ja_txt, "vi": vi_txt}

    def build_recruit_localized_notes(cid: int, clean_en: str) -> dict[str, str]:
        jm = PLAYABLE_JOIN_META.get(cid)
        if jm:
            return {"en": normalize_en_canonical(clean_en or jm[2]), "ja": jm[3], "vi": jm[4]}
        return {"en": clean_en, "ja": f"マップ攻略中のイベントで仲間に加入。", "vi": f"Gia nhập qua sự kiện trong màn."}

    def build_unit_entry(cid: int, note_html: str, is_recruit: bool = False) -> dict[str, Any] | None:
        ch_obj = char_by_id.get(cid)
        if not ch_obj:
            return None
        cls_obj = class_by_id.get(ch_obj["defaultClassId"] or 0)
        note_clean = html.unescape(re.sub(r"<[^>]+>", " ", clean_walkthrough_html(note_html)))
        note_clean = normalize_en_canonical(re.sub(r"\s+", " ", note_clean).strip())
        all_items_raw = (ch_obj.get("startingWeapons") or []) + (ch_obj.get("startingItems") or [])
        items_out = []
        drops_out = []
        for it in all_items_raw:
            it_obj = item_by_id.get(it["itemId"])
            if not it_obj:
                continue
            items_out.append(
                {
                    "id": it["itemId"],
                    "name": it_obj["name"],
                    "uses": it.get("uses"),
                    "drop": bool(it.get("dropFlag")),
                }
            )
            if it.get("dropFlag"):
                drops_out.append({"id": it["itemId"], "name": it_obj["name"]})
        skills_out = [
            {"id": sid, "name": skill_by_id[sid]["name"]}
            for sid in (ch_obj.get("innateSkillIds") or [])
            if sid in skill_by_id
        ]
        ent = {
            "charId": cid,
            "portraitPath": ch_obj.get("portraitPath"),
            "name": ch_obj["name"],
            "classId": ch_obj.get("defaultClassId"),
            "className": cls_obj["name"] if cls_obj else None,
            "level": ch_obj.get("baseLevel"),
            "skills": skills_out,
            "items": items_out,
            "drops": drops_out,
            "note": note_clean[:280],
        }
        if is_recruit:
            ent["isNewRecruit"] = True
            ent["recruitLevel"] = ch_obj.get("baseLevel")
            ent["notes"] = build_recruit_localized_notes(cid, note_clean[:280])
        else:
            ent["notes"] = build_boss_localized_notes(ent, note_clean[:280])
        return ent

    def extract_units_from_block(blk_html: str, is_recruit: bool) -> list[dict[str, Any]]:
        entries: list[dict[str, Any]] = []
        seen: set[int] = set()
        chunks = re.findall(r"<li[^>]*>(.*?)</li>|<p[^>]*>(.*?)</p>", blk_html, re.S)
        for li_a, li_b in chunks:
            chunk = li_a or li_b
            if not chunk or ("none" in chunk.lower() and len(chunk) < 80):
                continue
            cids: list[int] = []
            for m1, m2, m3 in re.findall(r"(?:charId=|C)(\d+)\b|\b(\d+):([^\s<,\(\)\[\]:]*[^\x00-\x7F][^\s<,\(\)\[\]:]*)", chunk):
                if m1:
                    val = int(m1)
                    if val in char_by_id:
                        cids.append(val)
                elif m2:
                    val = int(m2)
                    jp_tok = m3.strip()
                    if jp_tok in char_ja_to_id:
                        cids.append(char_ja_to_id[jp_tok])
                    elif val in char_by_id and not jp_tok.lstrip("☆★") in item_ja_to_id and jp_tok not in cls_ja_to_id:
                        cids.append(val)
            # Also check bold EN names if no explicit numeric ID matched
            if not cids:
                for b_name in re.findall(r"<strong>([^<]+)</strong>", chunk):
                    bn = html.unescape(b_name).strip().lower()
                    for ch_obj in characters:
                        if ch_obj["name"]["en"].lower() == bn and (not is_recruit or ch_obj["isPlayable"]):
                            cids.append(ch_obj["id"])
                            break
            for cid in cids:
                if cid in seen:
                    continue
                if is_recruit and not char_by_id.get(cid, {}).get("isPlayable"):
                    continue
                seen.add(cid)
                ent = build_unit_entry(cid, chunk, is_recruit=is_recruit)
                if ent:
                    entries.append(ent)
        return entries

    for ch in wt.get("chapters", []):
        ch_id = ch.get("id", "")
        if isinstance(ch.get("title"), dict):
            ch["title"]["en"] = normalize_en_canonical(ch["title"].get("en", ""))
        if isinstance(ch.get("objective"), dict):
            ch["objective"]["en"] = normalize_en_canonical(ch["objective"].get("en", ""))
        if isinstance(ch.get("summary"), dict):
            ch["summary"]["en"] = normalize_en_canonical(ch["summary"].get("en", ""))
        ph = ch.get("proseHtml", "")
        rec_m = re.search(r'<div class="sblk blk-recruit"><h4>[^<]+</h4>(.*?)</div>(?=\s*<div class="sblk|\s*<details|\s*$)', ph, re.S)
        extracted_recs = extract_units_from_block(rec_m.group(1), is_recruit=True) if rec_m else []
        existing_recs = {r.get("charId"): r for r in (ch.get("recruits") or []) if r.get("charId")}
        extracted_by_cid = {r["charId"]: r for r in extracted_recs}
        # Enforce strictly canonical first-join recruits per chapter (zero returning hero ghosts)
        canon_cids = CANONICAL_CHAPTER_RECRUITS.get(ch_id, [])
        final_recs: list[dict[str, Any]] = []
        for r_cid in canon_cids:
            if r_cid in extracted_by_cid:
                final_recs.append(extracted_by_cid[r_cid])
            else:
                old_note = existing_recs.get(r_cid, {}).get("note") or ""
                ent = build_unit_entry(r_cid, old_note, is_recruit=True)
                if ent:
                    final_recs.append(ent)
        ch["recruits"] = final_recs

        if not ch.get("bosses"):
            boss_m = re.search(r'<div class="sblk blk-boss"><h4>[^<]+</h4>(.*?)</div>(?=\s*<div class="sblk|\s*<details|\s*$)', ph, re.S)
            ch["bosses"] = extract_units_from_block(boss_m.group(1), is_recruit=False) if boss_m else []
        else:
            norm_bosses: list[dict[str, Any]] = []
            for b in ch["bosses"]:
                cid_b = b.get("charId")
                if cid_b and cid_b in char_by_id:
                    norm_bosses.append(build_unit_entry(int(cid_b), b.get("note", ""), is_recruit=False))
                else:
                    b["note"] = normalize_en_canonical(b.get("note", ""))
                    b["notes"] = build_boss_localized_notes(b, b["note"])
                    norm_bosses.append(b)
            ch["bosses"] = [x for x in norm_bosses if x]
        ch["proseHtml"] = clean_walkthrough_html(ph)

    # Support / Relationship Table directly from JP SLPS_031.77 FO 0xACF84
    print("[4/7] Parsing SLPS_031.77 FO 0xACF84 support table & relationships...")
    support_records: list[dict[str, Any]] = []
    support_edges: list[dict[str, Any]] = []
    off = 0xACF84
    for i in range(80):
        chunk = slps_jp_bin[off + i * 11 : off + (i + 1) * 11]
        target_id = chunk[0]
        if target_id == 0 or target_id == 0xFF:
            break
        bonuses = list(chunk[1:6])
        sups = list(chunk[6:11])
        pairs = [
            {
                "supporterId": s,
                "bonus": b,
                "type": RELATIONSHIP_PAIR_TYPES.get(frozenset({target_id, s}), "comrade"),
                "relationType": RELATIONSHIP_PAIR_TYPES.get(frozenset({target_id, s}), "comrade"),
            }
            for s, b in zip(sups, bonuses)
            if s != 0
        ]
        support_records.append({"targetId": target_id, "supporters": pairs})
        for p in pairs:
            support_edges.append(
                {
                    "targetId": target_id,
                    "supporterId": p["supporterId"],
                    "bonus": p["bonus"],
                    "type": p["type"],
                    "relationType": p["relationType"],
                }
            )

    # Write core JSON datasets (characters.json is written after [6/7] once dialogueRefs are indexed)
    (out_data / "classes.json").write_text(json.dumps(classes, ensure_ascii=False, indent=2), "utf-8")
    (out_data / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), "utf-8")
    (out_data / "skills.json").write_text(json.dumps(skills, ensure_ascii=False, indent=2), "utf-8")
    (out_data / "terrains.json").write_text(json.dumps(terrains, ensure_ascii=False, indent=2), "utf-8")
    shops_clean = dict(slps_jp["shops"])
    decoded_shop_entries: list[dict[str, Any]] = []
    for sh in shops_clean.get("entries", []):
        sh_copy = dict(sh)
        raw_items = sh_copy.get("items")
        if isinstance(raw_items, str):
            raw_bytes = base64.b64decode(raw_items)
            cnt = int(sh_copy.get("count", len(raw_bytes)))
            sh_copy["items"] = [int(b) for b in raw_bytes[:cnt] if b != 0]
        decoded_shop_entries.append(sh_copy)
    shops_clean["entries"] = decoded_shop_entries
    (out_data / "teams.json").write_text(json.dumps(teams_jp, ensure_ascii=False, indent=2), "utf-8")
    (out_data / "relationships.json").write_text(
        json.dumps(
            {
                "sourceOffset": "0xACF84",
                "recordCount": len(support_records),
                "edgeCount": len(support_edges),
                "supportRange": 3,
                "records": support_records,
                "edges": support_edges,
                "auras": [
                    {"skillId": 23, "key": "charisma", "range": 3, "hit": 5, "avoid": 5, "crit": 5, "critEva": 5},
                    {"skillId": None, "key": "rans_mirror", "itemId": 202, "range": 3, "hit": 5, "avoid": 5, "crit": 5, "critEva": 5},
                    {"skillId": 18, "key": "mug", "range": 3, "hit": -50, "avoid": -50, "crit": 0, "critEva": 0},
                ],
            },
            ensure_ascii=False,
            indent=2,
        ),
        "utf-8",
    )
    # Preserve curated places & characterIds already enriched in existing regions.json if present
    existing_regions_path = out_data / "regions.json"
    regions_out = [dict(r) for r in REGIONS_DATA]
    if existing_regions_path.exists():
        try:
            prev = json.loads(existing_regions_path.read_text("utf-8"))
            prev_by_id = {r["id"]: r for r in prev.get("regions", []) if isinstance(r, dict) and "id" in r}
            for r in regions_out:
                p = prev_by_id.get(r["id"], {})
                for fld in ("viewport", "facts", "places", "characterIds"):
                    if fld in p and fld not in r:
                        r[fld] = p[fld]
        except Exception:
            pass
    (out_data / "regions.json").write_text(
        json.dumps({"regions": regions_out, "factions": FACTIONS_DATA}, ensure_ascii=False, indent=2),
        "utf-8",
    )

    # -----------------------------------------------------------------------
    # 5. Tri-Lingual Dialogues (MB1 + MG1) — Build before Maps so sceneIds cross-verify!
    # -----------------------------------------------------------------------
    print("[5/7] Aligning tri-lingual dialogues (MB1 & MG1)...")
    dlg_out = out_data / "dialogues"
    dlg_files_dir = dlg_out / "files"
    dlg_files_dir.mkdir(parents=True, exist_ok=True)

    mes_mb1 = json.loads((extracted / "locales/ja/mes_mb1.json").read_text("utf-8"))
    mes_mg1 = json.loads((extracted / "locales/ja/mes_mg1.json").read_text("utf-8"))

    # Load all VN Kaiwa .txt scripts
    kaiwa_dir = vn_root / "Source code/Kaiwa"
    vn_txt_map: dict[str, pathlib.Path] = {p.stem.upper(): p for p in kaiwa_dir.glob("*.txt")}

    vn_stem_aliases = {"GMCONF": "GMCONFIG", "MBSHOP00": "SHOP"}

    def load_vn_records(mes_filename: str) -> list[dict[str, Any]]:
        stem = mes_filename.split(".")[0].upper()
        stem = vn_stem_aliases.get(stem, stem)
        if stem == "MB0":
            # Concatenate MB0_a..k
            recs: list[dict[str, Any]] = []
            for suffix in "ABCDEFGHIJK":
                p = vn_txt_map.get(f"MB0_{suffix}")
                if p:
                    recs.extend(parse_vn_atlas_script(p.read_text("utf-8-sig", errors="ignore")))
            return recs
        p = vn_txt_map.get(stem)
        if not p:
            return []
        return parse_vn_atlas_script(p.read_text("utf-8-sig", errors="ignore"))

    # Build imgId -> charId map from UDATA*.json (prefer campaign over Trial/VS rosters, playable > boss > lowest charId) + STORY_PORTRAIT_SPEAKERS
    img_candidates: dict[int, list[tuple[int, int]]] = {}
    for cid_u, recs_u in char_udata_raw.items():
        for fn_u, _ix_u, u_u in recs_u:
            is_trial_or_vs = 1 if fn_u.upper().startswith(("UDATAT", "UDATAV")) else 0
            for pid_u in (int(u_u.get("imgId", 0)), int(u_u.get("bfId", 0))):
                if cid_u == 132 and pid_u == 123:
                    continue
                if pid_u > 0:
                    img_candidates.setdefault(pid_u, []).append((is_trial_or_vs, cid_u))

    img_to_char_id: dict[int, int] = {}
    for pid_u, pairs_u in img_candidates.items():
        _t_best, best_cid = min(
            set(pairs_u),
            key=lambda tc: (
                tc[0],
                0 if char_by_id.get(tc[1], {}).get("isPlayable") else 1,
                0 if char_by_id.get(tc[1], {}).get("role") == "boss" else 1,
                tc[1],
            ),
        )
        img_to_char_id[pid_u] = best_cid

    # Feed character primary & alternate <500 BF portrait IDs into img_to_char_id as well
    for ch_p in characters:
        for pv_p in ch_p.get("portraits") or []:
            pid_str = str(pv_p.get("id") or "")
            if pid_str.startswith("BF") and pid_str[2:].isdigit():
                pnum = int(pid_str[2:])
                if 0 < pnum < 500 and pnum not in img_to_char_id:
                    img_to_char_id[pnum] = ch_p["id"]

    def resolve_dialogue_speaker(pid: int | None) -> dict[str, Any]:
        if pid is None or pid <= 0:
            return {"portraitPath": None, "charId": None, "name": None}
        asset = resolve_portrait_asset(pid, prefer="ef")
        ppath = asset["path"] if asset else None
        ovr = STORY_PORTRAIT_SPEAKERS.get(pid)
        if ovr:
            if ovr.get("charId") and ovr["charId"] in char_by_id:
                ch_o = char_by_id[ovr["charId"]]
                return {"portraitPath": ppath, "charId": ch_o["id"], "name": ch_o["name"]}
            return {"portraitPath": ppath, "charId": None, "name": ovr.get("name")}
        mapped_cid = img_to_char_id.get(pid)
        if mapped_cid and mapped_cid in char_by_id:
            ch_o = char_by_id[mapped_cid]
            return {"portraitPath": ppath, "charId": ch_o["id"], "name": ch_o["name"]}
        return {"portraitPath": ppath, "charId": None, "name": None}

    def resolve_portrait_anim_owner(pid_num: int, pid_str: str) -> dict[str, Any]:
        """Resolve EFxxx expression portrait owner for animations.json (handling EF000 & cut prototypes)."""
        if pid_num in CUT_PROTOTYPE_PORTRAITS:
            return {"charId": None, "name": CUT_PROTOTYPE_PORTRAITS[pid_num]}
        spk = resolve_dialogue_speaker(pid_num)
        if spk.get("name"):
            return spk
        return {
            "charId": None,
            "name": {
                "en": f"Unused / Event Portrait ({pid_str})",
                "ja": f"未使用・イベント顔 ({pid_str})",
                "vi": f"Chân dung Chưa dùng / Sự kiện ({pid_str})",
            },
        }

    def build_dialogue_title(stem: str, entries: list[dict[str, Any]]) -> dict[str, str]:
        st_up = stem.upper()
        if st_up in DIALOGUE_EXPLICIT_TITLES:
            return DIALOGUE_EXPLICIT_TITLES[st_up]
        spk_names: list[dict[str, str]] = []
        seen_spk_en: set[str] = set()
        for me in entries:
            for tr in me.get("turns", []):
                sn = tr.get("speakerName")
                if isinstance(sn, dict) and sn.get("en") and sn["en"] not in seen_spk_en:
                    seen_spk_en.add(sn["en"])
                    spk_names.append(sn)
                    if len(spk_names) >= 3:
                        break
            if len(spk_names) >= 3:
                break
        if st_up.startswith("GEVMSG") and st_up[6:].isdigit():
            num = int(st_up[6:])
            if 50 <= num <= 68:
                base = {"en": f"Holmes Route Interlude {num}", "ja": f"ホームズ編 幕間イベント {num}", "vi": f"Sự kiện Chuyển tiếp Tuyến Holmes {num}"}
            elif 1 <= num <= 25:
                base = {"en": f"Runan Route Interlude {num}", "ja": f"リュナン編 幕間イベント {num}", "vi": f"Sự kiện Chuyển tiếp Tuyến Runan {num}"}
            else:
                base = {"en": f"World Map Interlude {num}", "ja": f"ワールドマップ幕間 {num}", "vi": f"Sự kiện Bản đồ Thế giới {num}"}
        elif st_up.startswith("MB") and st_up[2:].isdigit():
            num = int(st_up[2:])
            if 1 <= num <= 99:
                base = {"en": f"Story Event {num} ({st_up})", "ja": f"ストーリー会話 {num} ({st_up})", "vi": f"Hội thoại Cốt truyện {num} ({st_up})"}
            elif 100 <= num <= 199:
                base = {"en": f"Island & Location Event {num} ({st_up})", "ja": f"拠点・ダンジョン会話 {num} ({st_up})", "vi": f"Hội thoại Đảo & Địa điểm {num} ({st_up})"}
            else:
                base = {"en": f"Epilogue & Bonus Event {num} ({st_up})", "ja": f"終盤・特別会話 {num} ({st_up})", "vi": f"Hội thoại Hậu truyện {num} ({st_up})"}
        else:
            base = {"en": f"Event Script ({st_up})", "ja": f"イベント会話 ({st_up})", "vi": f"Kịch bản Sự kiện ({st_up})"}
        if spk_names:
            s_en = ", ".join(s.get("en", "") for s in spk_names)
            s_ja = "・".join(s.get("ja", s.get("en", "")) for s in spk_names)
            s_vi = ", ".join(s.get("vi", s.get("en", "")) for s in spk_names)
            return {
                "en": f"{base['en']} — {s_en}",
                "ja": f"{base['ja']} — {s_ja}",
                "vi": f"{base['vi']} — {s_vi}",
            }
        return base

    dlg_index: list[dict[str, Any]] = []
    dlg_record_ids: dict[str, set[int]] = {}
    dlg_entries_by_fid: dict[str, list[dict[str, Any]]] = {}
    aligned_en = 0
    aligned_vi = 0
    total_files = 0
    dialogue_speaker_pids: set[int] = set()
    char_dlg_refs: dict[int, list[dict[str, Any]]] = {}
    char_dlg_seen: dict[int, set[tuple[str, int]]] = {}

    # Load MD5 glyph hash map & build per-file [G:nnn] -> Unicode lookup from extracted/base/fonts
    glyph_map_path = pathlib.Path(__file__).parent / "mes_glyph_map.json"
    mes_glyph_hashes: dict[str, str] = json.loads(glyph_map_path.read_text("utf-8")) if glyph_map_path.exists() else {}
    mes_file_glyphs: dict[str, dict[int, str]] = {}
    fonts_dir = extracted / "fonts"
    if mes_glyph_hashes and fonts_dir.exists():
        for fj_path in sorted(fonts_dir.glob("mes_*.json")):
            fd = json.loads(fj_path.read_text("utf-8"))
            src_key = str(fd.get("source") or "").upper()
            png_path = fj_path.with_suffix(".png")
            if not src_key or not png_path.exists():
                continue
            with Image.open(png_path) as im_atlas:
                im_rgba = im_atlas.convert("RGBA")
                fmap: dict[int, str] = {}
                for g_ent in fd.get("glyphs", []):
                    gi = int(g_ent["index"])
                    if g_ent.get("unicode"):
                        fmap[gi] = str(g_ent["unicode"])
                    else:
                        ax, ay = int(g_ent["atlasX"]), int(g_ent["atlasY"])
                        tile_bytes = im_rgba.crop((ax, ay, ax + 16, ay + 16)).tobytes()
                        h_md5 = hashlib.md5(tile_bytes).hexdigest()
                        if h_md5 in mes_glyph_hashes:
                            fmap[gi] = mes_glyph_hashes[h_md5]
                mes_file_glyphs[src_key] = fmap

    for category, ja_bundle in (("MB1", mes_mb1), ("MG1", mes_mg1)):
        for fname, ja_records_dict in sorted(ja_bundle.items()):
            total_files += 1
            stem = fname.split(".")[0]
            file_glyph_map = mes_file_glyphs.get(fname.upper(), {})
            en_raw = en_mes_files.get(fname.upper(), b"")
            en_recs = parse_esmd_en(en_raw) if en_raw else []
            vn_recs = load_vn_records(fname)

            if en_recs:
                aligned_en += 1
            if vn_recs:
                aligned_vi += 1

            # Build record list indexed by position & recordId
            ja_list = sorted(ja_records_dict.values(), key=lambda x: x["index"])
            en_by_idx = {r["index"]: r for r in en_recs}
            vn_nonmeta = [r for r in vn_recs if not r["isMetadata"]]
            vn_by_idx = {r["index"]: r for r in vn_recs}
            en_by_id: dict[int, list[dict[str, Any]]] = {}
            for r in en_recs:
                en_by_id.setdefault(r["recordId"], []).append(r)
            vn_by_id: dict[int, list[dict[str, Any]]] = {}
            for r in vn_recs:
                vn_by_id.setdefault(r["recordId"], []).append(r)

            merged_entries: list[dict[str, Any]] = []
            used_en = set()
            used_vn = set()
            vn_pos_cursor = 0
            positional_vn = stem.upper() in ("MB0", "GMSAVE", "GMSAVEC")

            for idx in range(len(ja_list)):
                j_rec = ja_list[idx]
                rid = j_rec.get("recordId", idx)
                ja_txt, _ = clean_ja_mes_text(j_rec.get("text", ""), file_glyph_map)
                ja_turns = decode_ja_mes_turns(j_rec, file_glyph_map)

                # Match EN by exact index if recordId matches, else next unused with same recordId
                e_rec = en_by_idx.get(idx)
                if not e_rec or e_rec.get("recordId") != rid:
                    cand = [c for c in en_by_id.get(rid, []) if c["index"] not in used_en]
                    e_rec = cand[0] if cand else (e_rec if e_rec and e_rec.get("recordId") == rid else None)
                if e_rec:
                    used_en.add(e_rec["index"])

                if positional_vn:
                    v_rec = None
                    if not j_rec.get("isMetadata") and vn_pos_cursor < len(vn_nonmeta):
                        v_rec = vn_nonmeta[vn_pos_cursor]
                        vn_pos_cursor += 1
                else:
                    v_rec = vn_by_idx.get(idx)
                    if not v_rec or v_rec.get("recordId") != rid:
                        cand = [c for c in vn_by_id.get(rid, []) if c["index"] not in used_vn]
                        v_rec = cand[0] if cand else None
                if v_rec:
                    used_vn.add(v_rec["index"])

                en_txt = e_rec["text"] if e_rec else ""
                vi_txt = v_rec["text"] if v_rec else ""
                en_turns = e_rec.get("turns", []) if e_rec else []
                vn_turns = v_rec.get("turns", []) if v_rec else []
                aligned_turns = align_dialogue_turns(en_turns, ja_turns, vn_turns, resolve_dialogue_speaker)

                # Character Death Quotes (DMESPL / DMESPLH / DMESPLJ) index speakers by recordId % 65536 == charId
                if stem.upper().startswith("DMES"):
                    if int(rid) == 75535 or (not en_txt and not vi_txt and ja_txt in ("", "。")):
                        continue
                    death_cid = int(rid) % 65536
                    if death_cid in char_by_id:
                        d_ch = char_by_id[death_cid]
                        d_ppath = d_ch.get("talkPortraitPath") or d_ch.get("portraitPath")
                        d_pid: int | None = d_ch.get("portraitId")
                        if d_ppath:
                            m_dp = re.search(r"(\d+)\.webp$", d_ppath)
                            if m_dp:
                                d_pid = int(m_dp.group(1))
                        for t_ent in aligned_turns:
                            if t_ent.get("speakerCharId") is None:
                                t_ent["speakerPortraitId"] = d_pid
                                t_ent["speakerCharId"] = death_cid
                                t_ent["speakerName"] = d_ch["name"]
                                t_ent["portraitPath"] = d_ppath

                speakers: list[int] = []
                for t_ent in aligned_turns:
                    spid = t_ent["speakerPortraitId"]
                    if spid is not None and spid not in speakers:
                        speakers.append(spid)
                if not speakers:
                    speakers = (e_rec or {}).get("speakers") or (v_rec or {}).get("speakers") or []

                is_meta = bool(j_rec.get("isMetadata")) and not en_txt and not vi_txt
                if not ja_txt and not en_txt and not vi_txt:
                    continue

                merged_entries.append(
                    {
                        "index": idx,
                        "recordId": rid,
                        "speakers": speakers,
                        "isMetadata": is_meta,
                        "text": {"en": en_txt, "ja": ja_txt, "vi": vi_txt},
                        "turns": aligned_turns,
                    }
                )

            file_id = f"{category}_{stem}"
            file_payload: dict[str, Any] = {"entries": merged_entries}
            apply_contextual_speakers_to_file(
                file_id,
                file_payload,
                {c["id"]: c["name"] for c in characters},
            )
            dlg_title = TITLE_OVERRIDES.get(file_id) or build_dialogue_title(stem, merged_entries)
            dlg_record_ids[file_id] = {int(me["recordId"]) for me in merged_entries if me.get("recordId") is not None}
            dlg_entries_by_fid[file_id] = merged_entries
            out_file = dlg_files_dir / f"{file_id}.json"
            out_file.write_text(
                json.dumps(
                    {"id": file_id, "file": fname, "category": category, "title": dlg_title, "entries": merged_entries},
                    ensure_ascii=False,
                ),
                "utf-8",
            )
            def _loc_snip(t_obj: dict[str, Any], max_len: int) -> dict[str, str]:
                s_en = str(t_obj.get("en") or "").replace("\n", " ").strip()
                s_ja = str(t_obj.get("ja") or "").replace("\n", " ").strip()
                s_vi = str(t_obj.get("vi") or "").replace("\n", " ").strip()
                return {
                    "en": (s_en or s_ja or s_vi)[:max_len],
                    "ja": (s_ja or s_en or s_vi)[:max_len],
                    "vi": (s_vi or s_en or s_ja)[:max_len],
                }

            preview = {"en": "", "ja": "", "vi": ""}
            for me in merged_entries:
                if not me["isMetadata"] and (me["text"]["en"] or me["text"]["ja"] or me["text"]["vi"]):
                    preview = _loc_snip(me["text"], 120)
                    break
            # Cross-index speaker portraits and character dialogueRefs
            for me in merged_entries:
                for sp in me.get("speakers") or []:
                    if isinstance(sp, int) and sp > 0:
                        dialogue_speaker_pids.add(sp)
                for tr in me.get("turns") or []:
                    sp = tr.get("speakerPortraitId")
                    if isinstance(sp, int) and sp > 0:
                        dialogue_speaker_pids.add(sp)
                    scid = tr.get("speakerCharId")
                    if isinstance(scid, int) and scid in char_by_id:
                        key_ref = (file_id, int(me["recordId"]))
                        seen_set = char_dlg_seen.setdefault(scid, set())
                        if key_ref not in seen_set:
                            seen_set.add(key_ref)
                            snip = _loc_snip(tr.get("text") or {}, 100)
                            char_dlg_refs.setdefault(scid, []).append(
                                {
                                    "fileId": file_id,
                                    "file": fname,
                                    "title": dlg_title,
                                    "recordId": me["recordId"],
                                    "sceneIndex": me["index"],
                                    "preview": snip,
                                }
                            )
            dlg_index.append(
                {
                    "id": file_id,
                    "file": fname,
                    "category": category,
                    "title": dlg_title,
                    "entryCount": len(merged_entries),
                    "hasEn": bool(en_recs),
                    "hasVi": bool(vn_recs),
                    "preview": preview,
                }
            )

    dlg_index.sort(key=lambda d: (0 if d["category"] == "MB1" else 1, natural_sort_key(d["file"])))
    (dlg_out / "index.json").write_text(json.dumps(dlg_index, ensure_ascii=False, indent=2), "utf-8")
    print(f"    Dialogues aligned: {total_files} files (EN={aligned_en}, VN={aligned_vi})")

    # Attach dialogueRefs, tri-lingual lore & notableQuotes, then write characters.json
    for ch in characters:
        ch["dialogueRefs"] = char_dlg_refs.get(ch["id"], [])
    quote_chars, total_quotes = attach_character_lore(characters, class_by_id, dlg_files_dir)
    print(f"    Character lore attached: {len(characters)}/268 ({quote_chars} chars with {total_quotes} notableQuotes)")
    (out_data / "characters.json").write_text(json.dumps(characters, ensure_ascii=False, indent=2), "utf-8")

    # -----------------------------------------------------------------------
    # 6. Maps + Rosters + Events + Tri-Lingual Walkthrough -> static/data/maps/ & walkthrough.json
    # -----------------------------------------------------------------------
    print("[6/7] Building interactive map rosters, spot links & tri-lingual walkthrough...")
    maps_out = out_data / "maps"
    maps_out.mkdir(parents=True, exist_ok=True)
    udata_cache: dict[str, list[dict[str, Any]]] = {}
    for ufile in (extracted / "data/rosters").glob("UDATA*.json"):
        ud = json.loads(ufile.read_text("utf-8"))
        udata_cache[ud["file"].upper()] = [r for r in ud.get("records", []) if not r.get("isZeroStub")]

    # Build chapterOrder map (0 = Prologue BM00, 1..40 = Maps 1..40, None = Extra maps)
    bm_chapter_order: dict[str, int] = {"BM00": 0}
    for ch_o in wt.get("chapters", []):
        m_id_o = ch_o.get("mapId")
        if not m_id_o:
            continue
        if m_id_o == "BM00":
            bm_chapter_order[m_id_o] = 0
        else:
            m_num_o = re.match(r"^map-(\d+)", str(ch_o.get("id", "")))
            if m_num_o:
                bm_chapter_order[m_id_o] = int(m_num_o.group(1))

    # Ground-truth campaign BMxx -> [UDATA*.DAT] map (fixing teams.json / bmDispatch swaps & missing caves/naval maps)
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
    # Scenes whose bytecode ID appears in multiple BM*.events.json files -> pin canonical owner map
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
    bm_dispatch = bbin_jp.get("bmDispatch", {})
    bm_to_udata: dict[str, list[str]] = {k: [uf for uf in v if udata_cache.get(uf)] for k, v in EXPLICIT_BM_UDATA.items()}
    for t_ent in teams_jp.get("teams", []):
        bm_k = bm_dispatch.get(str(t_ent.get("teamId")))
        uf_e = str(t_ent.get("udataFileName") or "").upper()
        if not bm_k or bm_k in EXPLICIT_BM_UDATA or not uf_e or not udata_cache.get(uf_e):
            continue
        if uf_e in ("UDATA00.DAT", "UDATA01.DAT", "UDATA02.DAT", "UDATA03.DAT", "UDATA06.DAT", "UDATA07.DAT"):
            continue
        if uf_e not in bm_to_udata.setdefault(bm_k, []):
            bm_to_udata[bm_k].append(uf_e)
    for ev_p in sorted((extracted / "maps").glob("BM*.events.json")):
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
                if not uf_e or uf_e in ("UDATAE00.DAT", "UDATAE41.DAT", "UDATAD01.DAT", "UDATA45.DAT", "UDATA39.DAT", "UDATAS01.DAT"):
                    continue
                if udata_cache.get(uf_e) and uf_e not in bm_to_udata.setdefault(bm_k, []):
                    bm_to_udata[bm_k].append(uf_e)

    shop_entries = slps_jp["shops"]["entries"]
    shop_by_idx = {s["index"]: s for s in shop_entries}
    SHOP_KIND_TO_SLPS = {"WeaponShop": 0, "ItemShop": 1, "SecretShop": 4}

    def match_spot_shop_id(map_id: str, kind_str: str) -> int | None:
        k_id = SHOP_KIND_TO_SLPS.get(kind_str)
        if k_id is None:
            return None
        for sh in shop_entries:
            if bm_dispatch.get(str(sh["key"])) == map_id and sh["kind"] == k_id:
                return int(sh["index"])
        for sh in shop_entries:
            if bm_dispatch.get(str(sh["key"])) == map_id:
                return int(sh["index"])
        return None

    MAP_PRIMARY_DIALOGUE: dict[str, str] = {
        "BM00": "MB1_MB0", "BM01": "MB1_MB1", "BM02": "MB1_MB2", "BM03": "MB1_MB3",
        "BM04": "MB1_MB4", "BM05": "MB1_MB5", "BM06": "MB1_MB6", "BM07": "MB1_MB7",
        "BM08": "MB1_MB8", "BM90": "MB1_MB15", "BM10": "MB1_MB9", "BM61": "MB1_MB100",
        "BM65": "MB1_MB102", "BM106": "MB1_MB106", "BM55": "MB1_MB136", "BM73": "MB1_MB103",
        "BM104": "MB1_MB137", "BM69": "MB1_MB101", "BM11": "MB1_MB10", "BM12": "MB1_MB12",
        "BM92": "MB1_MB30", "BM25": "MB1_MB112", "BM102": "MB1_MB113", "BM108": "MB1_MB141",
        "BM103": "MB1_MB122", "BM13": "MB1_MB34", "BM28": "MB1_MB36", "BM16": "MB1_MB39",
        "BM19": "MB1_MB42", "BM112": "MB1_MB123", "BM107": "MB1_MB123", "BM105": "MB1_MB145",
        "BM76": "MB1_MB124", "BM79": "MB1_MB130", "BM78": "MB1_MB131", "BM30": "MB1_MB132",
        "BM17": "MB1_MB44", "BM18": "MB1_MB46", "BM29": "MB1_MB50", "BM21": "MB1_MB54",
        "BM32": "MB1_MB133", "BM31": "MB1_MB55", "BM27": "MB1_MB56",
    }
    EXPLICIT_SPOT_SHOPS: dict[tuple[str, int, int], int] = {
        ("BM90", 4, 2): 24,
        ("BM104", 12, 19): 55,
        ("BM108", 12, 19): 57,
        ("BM28", 2, 21): 64,
        ("BM16", 19, 6): 67,
        ("BM79", 6, 8): 84,
    }
    VERIFIED_HOUSE_DIALOGUES: dict[tuple[str, int, int], tuple[str, list[int]]] = {
        ("BM01", 20, 7): ("MB1_MB1", [0]),
        ("BM01", 16, 7): ("MB1_MB1", [1, 10, 11, 12, 13]),
        ("BM01", 19, 7): ("MB1_MB1", [2]),
        ("BM01", 17, 5): ("MB1_MB1", [3]),
        ("BM01", 17, 7): ("MB1_MB1", [5]),
        ("BM01", 19, 5): ("MB1_MB1", [6]),
        ("BM01", 16, 5): ("MB1_MB1", [7]),
        ("BM01", 16, 10): ("MB1_MB1", [8]),
        ("BM02", 24, 20): ("MB1_MB2", [0]),
        ("BM02", 23, 22): ("MB1_MB2", [4]),
        ("BM02", 24, 22): ("MB1_MB2", [5]),
        ("BM03", 19, 5): ("MB1_MB3", [0]),
        ("BM03", 19, 7): ("MB1_MB3", [1]),
        ("BM03", 17, 7): ("MB1_MB3", [2]),
        ("BM03", 16, 7): ("MB1_MB3", [3]),
        ("BM03", 17, 5): ("MB1_MB3", [4]),
        ("BM03", 16, 5): ("MB1_MB3", [6]),
        ("BM04", 2, 2): ("MB1_MB4", [5]),
        ("BM07", 10, 4): ("MB1_MB13", [1]),
        ("BM07", 16, 17): ("MB1_MB13", [0]),
        ("BM07", 17, 17): ("MB1_MB13", [7, 10, 11, 65548]),
        ("BM07", 16, 19): ("MB1_MB46", [9, 10, 11, 12, 13, 65550]),
        ("BM90", 4, 2): ("MB1_MB15", [7, 8]),
        ("BM10", 10, 15): ("MB1_MB12", [8]),
        ("BM10", 4, 21): ("MB1_MB15", [4, 10, 11, 12, 13, 65550]),
        ("BM55", 8, 8): ("MB1_MB136", [1, 2, 3, 4]),
        ("BM55", 13, 7): ("MB1_MB136", [8, 65545]),
        ("BM55", 4, 14): ("MB1_MB103", [3]),
        ("BM55", 8, 13): ("MB1_MB103", [4]),
        ("BM55", 9, 10): ("MB1_MB103", [5]),
        ("BM11", 5, 19): ("MB1_MB10", [4]),
        ("BM11", 22, 18): ("MB1_MB10", [0, 5]),
        ("BM11", 17, 22): ("MB1_MB10", [6, 10, 11, 12, 13, 65550]),
        ("BM12", 12, 12): ("MB1_MB17", [6]),
        ("BM12", 15, 13): ("MB1_MB12", [5]),
        ("BM12", 13, 16): ("MB1_MB17", [5, 10, 11, 12, 13, 65550]),
        ("BM12", 15, 16): ("MB1_MB17", [8]),
        ("BM92", 11, 3): ("MB1_MB32", [0]),
        ("BM92", 13, 10): ("MB1_MB32", [1]),
        ("BM92", 10, 3): ("MB1_MB32", [2]),
        ("BM13", 23, 4): ("MB1_MB35", [0]),
        ("BM13", 24, 4): ("MB1_MB35", [1]),
        ("BM13", 24, 1): ("MB1_MB35", [2]),
        ("BM28", 2, 21): ("MB1_MB37", [1]),
        ("BM28", 4, 21): ("MB1_MB37", [2, 12, 13]),
        ("BM28", 7, 22): ("MB1_MB37", [8, 5]),
        ("BM16", 4, 6): ("MB1_MB39", [7, 65545]),
        ("BM16", 5, 6): ("MB1_MB40", [7]),
        ("BM16", 7, 6): ("MB1_MB40", [0, 1, 2, 3]),
        ("BM16", 8, 6): ("MB1_MB40", [8]),
        ("BM16", 9, 6): ("MB1_MB40", [65545]),
        ("BM16", 12, 6): ("MB1_MB41", [0]),
        ("BM16", 13, 6): ("MB1_MB41", [4]),
        ("BM16", 18, 6): ("MB1_MB41", [2]),
        ("BM16", 19, 6): ("MB1_MB39", [5, 6]),
        ("BM16", 6, 9): ("MB1_MB41", [1]),
        ("BM16", 7, 9): ("MB1_MB41", [4]),
        ("BM16", 12, 9): ("MB1_MB41", [5]),
        ("BM16", 19, 9): ("MB1_MB41", [3]),
        ("BM16", 7, 16): ("MB1_MB41", [7]),
        ("BM16", 8, 16): ("MB1_MB41", [65544]),
        ("BM76", 10, 4): ("MB1_MB129", [28, 65574]),
        ("BM76", 17, 4): ("MB1_MB129", [27, 37]),
        ("BM76", 13, 9): ("MB1_MB129", [20, 30]),
        ("BM76", 20, 12): ("MB1_MB129", [26, 36]),
        ("BM76", 10, 17): ("MB1_MB129", [23, 33]),
        ("BM76", 12, 17): ("MB1_MB129", [22, 32]),
        ("BM76", 10, 20): ("MB1_MB129", [24, 34]),
        ("BM76", 12, 20): ("MB1_MB129", [25, 35]),
        ("BM76", 16, 20): ("MB1_MB129", [21, 31]),
        ("BM79", 6, 8): ("MB1_MB120", [6, 7]),
        ("BM79", 17, 7): ("MB1_MB136", [0]),
        ("BM18", 2, 9): ("MB1_MB46", [9, 10, 11, 12, 13, 65550]),
        ("BM18", 19, 15): ("MB1_MB46", [4]),
        ("BM18", 8, 17): ("MB1_MB46", [5]),
        ("BM18", 9, 15): ("MB1_MB46", [6]),
        ("BM18", 22, 9): ("MB1_MB46", [7]),
        ("BM18", 17, 17): ("MB1_MB121", [9, 10, 11, 65548]),
        ("BM20", 14, 10): ("MB1_MB52", [2]),
        ("BM20", 10, 11): ("MB1_MB52", [3]),
        ("BM20", 8, 11): ("MB1_MB52", [4, 5]),
        ("BM20", 13, 5): ("MB1_MB52", [6]),
        ("BM20", 10, 5): ("MB1_MB52", [7, 8]),
        **{
            (mid, *coord): val
            for mid in ("BM72", "BM96")
            for coord, val in (
                ((8, 10), ("MB1_MB111", [3])),
                ((6, 10), ("MB1_MB111", [4])),
                ((9, 13), ("MB1_MB111", [6])),
                ((6, 12), ("MB1_MB111", [7])),
                ((6, 14), ("MB1_MB111", [8, 10, 11, 12])),
                ((5, 14), ("MB1_MB111", [9, 13, 14, 15])),
                ((5, 10), ("MB1_MB111", [5])),
                ((5, 7), ("MB1_MB121", [4])),
            )
        },
        **{
            (mid, *coord): val
            for mid in ("BM104", "BM108", "BM97")
            for coord, val in (
                ((9, 15), ("MB1_MB118", [0, 1, 2])),
                ((11, 15), ("MB1_MB118", [3, 4, 5])),
                ((12, 15), ("MB1_MB118", [6, 7, 8])),
                ((14, 14), ("MB1_MB119", [0, 1, 2])),
                ((15, 14), ("MB1_MB119", [3, 4, 5])),
                ((17, 14), ("MB1_MB119", [6, 7, 65544])),
                ((13, 20), ("MB1_MB120", [0, 1, 2])),
                ((11, 19), ("MB1_MB120", [3, 4, 5])),
                ((12, 19), ("MB1_MB120", [6, 7])),
                ((17, 17), ("MB1_MB137", [3])),
            )
        },
    }
    NO_DIALOGUE_KINDS = {"Chest", "Door", "WeaponShop", "ItemShop", "SecretShop", "Arena", "GuildShop", "Storage", "Armory", "Vendor"}

    def enrich_spot(
        sp: dict[str, Any],
        map_id: str,
        dlg_fid: str | None,
        sc_by_id: dict[int, dict[str, Any]],
        used_rids: set[int] | None = None,
    ) -> dict[str, Any]:
        out_sp = dict(sp)
        out_sp.pop("dialogueFileId", None)
        out_sp.pop("verifiedSceneId", None)
        out_sp.pop("verifiedSceneIds", None)
        k_str = str(out_sp.get("kind") or "")
        sx = int(out_sp.get("x") or 0)
        sy = int(out_sp.get("y") or 0)
        if k_str in SHOP_KIND_TO_SLPS:
            sid = match_spot_shop_id(map_id, k_str)
            if sid is not None:
                out_sp["shopId"] = sid
        if (map_id, sx, sy) in EXPLICIT_SPOT_SHOPS:
            out_sp["shopId"] = EXPLICIT_SPOT_SHOPS[(map_id, sx, sy)]
        iid = int(out_sp.get("itemId") or 0)
        if iid > 0 and iid in item_by_id:
            out_sp["itemName"] = item_by_id[iid]["name"]
        if k_str in NO_DIALOGUE_KINDS:
            return out_sp
        if (map_id, sx, sy) in VERIFIED_HOUSE_DIALOGUES:
            fid, rids = VERIFIED_HOUSE_DIALOGUES[(map_id, sx, sy)]
            valid_ids = dlg_record_ids.get(fid, set())
            matched = [r for r in rids if r in valid_ids]
            if matched:
                out_sp["dialogueFileId"] = fid
                out_sp["verifiedSceneId"] = matched[0]
                out_sp["verifiedSceneIds"] = matched
                return out_sp
        ev_type = int(out_sp.get("eventType") or 0)
        sc_raw = int(out_sp.get("eventSceneId") or out_sp.get("sceneId") or 0)
        if ev_type == 3 and sc_raw > 0 and sc_raw in sc_by_id:
            if sc_raw not in SHARED_SCENE_OWNER or SHARED_SCENE_OWNER[sc_raw] == map_id:
                dlgs = sc_by_id[sc_raw].get("dialogues") or []
                target_fid: str | None = None
                matched_rids: list[int] = []
                for dl in dlgs:
                    mid_dl = dl.get("messageId")
                    if not isinstance(mid_dl, int) or mid_dl < 0:
                        continue
                    fid = f"MB1_MB{mid_dl // 10}"
                    valid_ids = dlg_record_ids.get(fid, set())
                    rnum = mid_dl % 10
                    resolved = rnum if rnum in valid_ids else ((rnum + 65536) if (rnum + 65536) in valid_ids else None)
                    if resolved is None:
                        continue
                    if target_fid is None:
                        target_fid = fid
                    if fid == target_fid and resolved not in matched_rids:
                        matched_rids.append(resolved)
                if target_fid and matched_rids:
                    out_sp["dialogueFileId"] = target_fid
                    out_sp["verifiedSceneId"] = matched_rids[0]
                    out_sp["verifiedSceneIds"] = matched_rids
        return out_sp

    map_index: list[dict[str, Any]] = []
    map_payloads: dict[str, dict[str, Any]] = {}
    for meta_path in sorted((extracted / "maps").glob("*.meta.json")):
        map_id = meta_path.name.replace(".meta.json", "")
        meta = json.loads(meta_path.read_text("utf-8"))
        ev_path = extracted / "maps" / f"{map_id}.events.json"
        events = json.loads(ev_path.read_text("utf-8")) if ev_path.exists() else {}
        tmj_path = extracted / "maps" / f"{map_id}.tmj"
        tmj = json.loads(tmj_path.read_text("utf-8")) if tmj_path.exists() else {}

        terrain_grid: list[int] = []
        script_region: list[int] = []
        for layer in tmj.get("layers", []):
            if layer.get("name") == "terrain":
                terrain_grid = layer.get("data", [])
            elif layer.get("name") == "script_region":
                script_region = layer.get("data", [])

        sc_by_id: dict[int, dict[str, Any]] = {
            int(sc["sceneId"]): sc
            for sc in events.get("scenes", [])
            if sc.get("sceneId") is not None
        }

        dlg_fid: str | None = None
        if map_id in MAP_PRIMARY_DIALOGUE and MAP_PRIMARY_DIALOGUE[map_id] in dlg_record_ids:
            dlg_fid = MAP_PRIMARY_DIALOGUE[map_id]
        else:
            for te_d in sorted(events.get("turnEvents", []), key=lambda t: (int(t.get("turn") or 0), int(t.get("eventId") or 0))):
                sid_d = te_d.get("sceneId")
                if sid_d is None or int(sid_d) not in sc_by_id:
                    continue
                if int(sid_d) in SHARED_SCENE_OWNER and SHARED_SCENE_OWNER[int(sid_d)] != map_id:
                    continue
                for dl_d in sc_by_id[int(sid_d)].get("dialogues") or []:
                    mid_d = dl_d.get("messageId")
                    if isinstance(mid_d, int) and mid_d >= 0:
                        cand_d = f"MB1_MB{mid_d // 10}"
                        if cand_d in dlg_record_ids:
                            dlg_fid = cand_d
                            break
                if dlg_fid:
                    break

        def _rec_cid(rec_obj: dict[str, Any]) -> int:
            return int((rec_obj.get("unit") or {}).get("nameId") or rec_obj.get("decodedCharId") or 0)

        SPAWN_ONLY_UDATAS = {
            "UDATAE00.DAT", "UDATAE39.DAT", "UDATAE55.DAT", "UDATAE70.DAT",
            "UDATAE72.DAT", "UDATAE83.DAT", "UDATAE94.DAT", "UDATAS01.DAT", "UDATAS06.DAT",
        }
        linked_udata: list[str] = list(bm_to_udata.get(map_id, []))
        spawns: list[dict[str, Any]] = []
        for uf in linked_udata:
            if uf in SPAWN_ONLY_UDATAS:
                continue
            base_faction = "player" if uf in ("UDATA00.DAT", "UDATA01.DAT") else "enemy"
            for rec in udata_cache.get(uf, []):
                cid_r = _rec_cid(rec)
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

        # Merge owned BM*.events.json spawns (player / npc / enemy reinforcement coordinates & event-only units)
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
                            if _rec_cid(r) == ev_cid and (ev_uf, int(r["index"])) not in used_spawn_indices
                        ),
                        None,
                    )
                    if rec_ev is None and ev_cid < 180:
                        rec_ev = next((r for r in pool_recs if _rec_cid(r) == ev_cid), None)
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

        EXPLICIT_MAP_EXTRA_SPAWNS = {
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
        MAP_UNIT_FACTION_OVERRIDES = {
            ("BM05", 12): "npc",
            ("BM07", 17): "npc",
            ("BM104", 25): "npc",
            ("BM104", 27): "npc",
            ("BM104", 33): "player",
            ("BM104", 34): "player",
            ("BM11", 47): "npc",
            ("BM11", 48): "npc",
            ("BM105", 78): "npc",
            ("BM17", 76): "npc",
            ("BM18", 78): "npc",
            ("BM29", 48): "npc",
            ("BM27", 127): "npc",
            ("BM27", 129): "npc",
            ("BM95", 266): "npc",
        }
        # Deduplicate unique named characters on the same map (keep primary first entry)
        dedup_spawns: list[dict[str, Any]] = []
        seen_named_cids: set[int] = set()
        for sp_row in spawns:
            sp_cid = int(sp_row["charId"])
            sp_rg = (char_by_id.get(sp_cid) or {}).get("rosterGroup")
            if sp_rg in ("playable", "boss", "npc"):
                if sp_cid in seen_named_cids:
                    continue
                seen_named_cids.add(sp_cid)
            if (map_id, sp_cid) in MAP_UNIT_FACTION_OVERRIDES:
                sp_row["faction"] = MAP_UNIT_FACTION_OVERRIDES[(map_id, sp_cid)]
            dedup_spawns.append(sp_row)
        for ex_cid, ex_uf, ex_fac, ex_note, ex_x, ex_y in EXPLICIT_MAP_EXTRA_SPAWNS.get(map_id, []):
            if any(int(r["charId"]) == ex_cid for r in dedup_spawns):
                continue
            ex_rec = next((r for r in udata_cache.get(ex_uf, []) if _rec_cid(r) == ex_cid), None)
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
        spawns = dedup_spawns

        used_spot_rids: set[int] = set()
        spots_enriched = [enrich_spot(sp, map_id, dlg_fid, sc_by_id, used_spot_rids) for sp in meta.get("interactiveSpots", [])]
        spot_events_enriched = [enrich_spot(se, map_id, dlg_fid, sc_by_id) for se in events.get("spotEvents", [])]
        ch_order = bm_chapter_order.get(map_id)

        norm_groups = []
        for pg in meta.get("placementGroups", []):
            gi = int(pg.get("groupIndex", -1))
            if gi <= 3:
                pg_role = "Ally"
            elif gi == 12:
                pg_role = "PlayerEntry"
            elif gi == 13:
                pg_role = "EscapeExit"
            elif map_id == "BM27" and gi == 5:
                pg_role = "Npc"
            else:
                pg_role = "EnemyOrNpc"
            norm_groups.append({**pg, "role": pg_role})

        map_payload = {
            "mapId": map_id,
            "chapterOrder": ch_order,
            "image": f"assets/maps/{map_id}.webp",
            "pixelWidth": meta["pixelWidth"],
            "pixelHeight": meta["pixelHeight"],
            "tilesX": meta["tilesX"],
            "tilesY": meta["tilesY"],
            "dialogueFileId": dlg_fid,
            "placementGroups": norm_groups,
            "interactiveSpots": spots_enriched,
            "objects": meta.get("objects", []),
            "turnEvents": events.get("turnEvents", []),
            "spotEvents": spot_events_enriched,
            "terrainGrid": terrain_grid,
            "scriptRegion": script_region,
            "udataFiles": linked_udata,
            "rosters": spawns,
        }
        map_payloads[map_id] = map_payload
        (maps_out / f"{map_id}.json").write_text(json.dumps(map_payload, ensure_ascii=False), "utf-8")
        map_index.append(
            {
                "mapId": map_id,
                "chapterOrder": ch_order,
                "tilesX": meta["tilesX"],
                "tilesY": meta["tilesY"],
                "pixelWidth": meta["pixelWidth"],
                "pixelHeight": meta["pixelHeight"],
                "spotCount": len(spots_enriched),
                "turnEventCount": len(events.get("turnEvents", [])),
                "rosterCount": len(spawns),
                "udataFiles": linked_udata,
                "dialogueFileId": dlg_fid,
            }
        )
    map_index.sort(key=lambda m: (0 if m["chapterOrder"] is not None else 1, m["chapterOrder"] if m["chapterOrder"] is not None else 999, natural_sort_key(m["mapId"])))
    (maps_out / "index.json").write_text(json.dumps(map_index, ensure_ascii=False, indent=2), "utf-8")

    # Enrich Walkthrough with tri-lingual tactics, treasures, shops, localized prose & endingSlides
    shops_static_by_id = {sh["index"]: sh for sh in slps_jp["shops"]["entries"]}

    def decode_shop_item_ids(sh_ent: dict[str, Any]) -> list[int]:
        raw_b64 = sh_ent.get("items", "")
        if not raw_b64:
            return []
        raw_bytes = base64.b64decode(raw_b64)
        cnt = min(int(sh_ent.get("count", 0)), len(raw_bytes))
        return [int(raw_bytes[i]) for i in range(cnt) if raw_bytes[i] > 0]

    def clean_walkthrough_html_en(raw_html: str, ch_id: str, valid_boss_names: set[str]) -> str:
        s = re.sub(r'<div class="sblk blk-rom">.*?</div>', "", raw_html, flags=re.S)
        s = re.sub(r"\bROM\s*/\s*Notes\b", "", s)
        # Clean bloated class/skill/gear headers inside blk-recruit items -> "<strong>Name</strong> (Class Lv N)"
        def _clean_rec_blk(m: re.Match) -> str:
            blk = re.sub(r"<code>([^<]+)</code>", r"\1", m.group(0))
            blk = re.sub(r"<strong>([^<]+)</strong>\s*\(\s*\1\s*,\s*", r"<strong>\1</strong> (", blk)
            blk = re.sub(
                r"\(\s*(?:G\d+\s*\[\d+\]\s*)?([A-Za-z][^<:\n]*?)\s*Lv\s*(\d+)\s*,\s*(?:Skills|Gear|Items|WLV|Weapon)[^<\n]*?\)(?=\s*:)",
                r"(\1 Lv \2)",
                blk,
            )
            blk = re.sub(r"\(\s*([^<,;\n]+?)\s*,\s*Skills:[^<\n]+\)(?=\s*:)", r"(\1)", blk)
            return normalize_en_canonical(blk)
        s = re.sub(r'<div class="sblk blk-recruit">.*?</div>', _clean_rec_blk, s, flags=re.S)
        # Filter phantom boss <li>/paragraphs inside blk-boss
        def _clean_boss_blk(m: re.Match) -> str:
            blk = m.group(0)
            if not valid_boss_names:
                return ""
            if ch_id == "map-11-the-mage-of-leda-taurus-caves":
                return '<div class="sblk blk-boss"><h4>Boss</h4><ul><li><strong>Yazam</strong> (Bandit Boss Lv 17): Holds <strong>Silver Sword</strong> (drop).</li></ul></div>'
            if ch_id == "map-12-the-youth-from-brahd-mars-harbor":
                return '<div class="sblk blk-boss"><h4>Boss</h4><ul><li><strong>Doruk</strong> (Dark Bishop Lv 3): Guards Mars Harbor reinforcement vanguard.</li></ul></div>'
            def _keep_li(li_m: re.Match) -> str:
                li_txt = li_m.group(0)
                if re.search(r"<strong>\s*(?:Chief|Thief|Ruffian|Mage|Cultist)\s*</strong>", li_txt):
                    return ""
                if ch_id == "map-5-bm05-beyond-the-legend" and "Eisenbach" in li_txt:
                    return ""
                return li_txt
            blk = re.sub(r"<li>.*?</li>", _keep_li, blk, flags=re.S)
            blk = re.sub(r"<ul>\s*</ul>", "", blk)
            return "" if "<li>" not in blk and "<p>" not in blk else blk
        s = re.sub(r'<div class="sblk blk-boss">.*?</div>', _clean_boss_blk, s, flags=re.S)
        # Strip inline <code>...</code> wrapper noise inside EN prose and collapse canonical names
        s = re.sub(r"<code>(<code>[^<]+</code>)</code>", r"\1", s)
        s = re.sub(r"\(\s*,\s*\)", "", s)
        s = re.sub(r"\s{2,}", " ", s)
        return normalize_en_canonical(s).strip()

    def build_chapter_localized_html(lang: str, ch: dict[str, Any], mp: dict[str, Any] | None,
                                         treasures: list[dict[str, Any]], ch_shops: list[dict[str, Any]],
                                         tactics_txt: str) -> str:
        lbl = {
            "ja": {"obj": "勝利・敗北条件", "sum": "章のあらすじ", "rec": "新規加入ユニット", "boss": "ボス・強敵データ",
                   "loot": "宝箱・民家・ショップ", "strat": "攻略のポイント", "shop": "ショップ", "none": "なし", "drop": "ドロップ"},
            "vi": {"obj": "Điều kiện Thắng / Thua", "sum": "Diễn biến chính", "rec": "Nhân vật gia nhập mới",
                   "boss": "Tướng địch & Mục tiêu quan trọng", "loot": "Rương báu, Nhà dân & Cửa hàng",
                   "strat": "Chiến thuật đề xuất", "shop": "Cửa hàng", "none": "Không có", "drop": "Rơi đồ"},
        }[lang]
        blocks: list[str] = []
        obj_t = html.escape((ch.get("objective") or {}).get(lang, ""))
        sum_t = html.escape((ch.get("summary") or {}).get(lang, ""))
        blocks.append(f'<div class="sblk blk-strat"><h4>{lbl["obj"]} &amp; {lbl["sum"]}</h4><p><strong>{lbl["obj"]}:</strong> {obj_t}</p><p>{sum_t}</p><p><strong>{lbl["strat"]}:</strong> {html.escape(tactics_txt)}</p></div>')
        recs = ch.get("recruits") or []
        if recs:
            lis = []
            for r in recs:
                nm = html.escape((r.get("name") or {}).get(lang, ""))
                cl = html.escape((r.get("className") or {}).get(lang, ""))
                lv = r.get("recruitLevel") or r.get("level") or "?"
                nt = html.escape((r.get("notes") or {}).get(lang, ""))
                lis.append(f'<li><strong>{nm}</strong> ({cl} Lv {lv}): {nt}</li>')
            blocks.append(f'<div class="sblk blk-recruit"><h4>{lbl["rec"]}</h4><ul>{"".join(lis)}</ul></div>')
        bosses = ch.get("bosses") or []
        if bosses:
            lis = []
            for b in bosses:
                nm = html.escape((b.get("name") or {}).get(lang, ""))
                nt = html.escape((b.get("notes") or {}).get(lang, ""))
                lis.append(f'<li><strong>{nm}</strong> — {nt}</li>')
            blocks.append(f'<div class="sblk blk-boss"><h4>{lbl["boss"]}</h4><ul>{"".join(lis)}</ul></div>')
        if treasures or ch_shops:
            lis = []
            for tr in treasures:
                inm = html.escape((tr.get("name") or {}).get(lang, ""))
                coord = f'({tr["x"]},{tr["y"]})' if tr.get("x") is not None else lbl["drop"]
                lis.append(f'<li><code>{coord}</code> {html.escape(tr.get("kind", ""))}: <strong>{inm}</strong></li>')
            for sh in ch_shops:
                inms = ", ".join(html.escape((it.get("name") or {}).get(lang, "")) for it in sh.get("items", []))
                lis.append(f'<li><code>({sh["x"]},{sh["y"]})</code> {lbl["shop"]}: {inms}</li>')
            blocks.append(f'<div class="sblk blk-loot"><h4>{lbl["loot"]}</h4><ul>{"".join(lis)}</ul></div>')
        return "".join(blocks)

    NAMED_MONSTER_BOSS_IDS = {238, 251, 252, 254, 255}
    for ch in wt.get("chapters", []):
        ch_id = str(ch.get("id", ""))
        mid = ch.get("mapId")
        mp = map_payloads.get(mid) if mid else None
        roster_list = mp.get("rosters", []) if mp else []
        roster_cids = {int(r["charId"]) for r in roster_list}
        roster_max_lv: dict[int, int] = {}
        for r_m in roster_list:
            rcid = int(r_m["charId"])
            rlv = int(r_m.get("level") or 1)
            if rcid not in roster_max_lv or rlv > roster_max_lv[rcid]:
                roster_max_lv[rcid] = rlv

        # Normalize top-level chapter fields
        for fld in ("title", "objective", "summary"):
            if isinstance(ch.get(fld), dict) and "en" in ch[fld]:
                ch[fld]["en"] = normalize_en_canonical(ch[fld]["en"])

        # Normalize recruit notes cleanly
        for r_ch in ch.get("recruits") or []:
            if isinstance(r_ch.get("name"), dict) and "en" in r_ch["name"]:
                r_ch["name"]["en"] = normalize_en_canonical(r_ch["name"]["en"])
            if isinstance(r_ch.get("className"), dict) and "en" in r_ch["className"]:
                r_ch["className"]["en"] = normalize_en_canonical(r_ch["className"]["en"])
            if isinstance(r_ch.get("notes"), dict) and "en" in r_ch["notes"]:
                rn_en = normalize_en_canonical(r_ch["notes"]["en"])
                rn_en = re.sub(r",\s*Skills:[^.;]+", "", rn_en)
                r_ch["notes"]["en"] = re.sub(r"\s{2,}", " ", rn_en).strip()

        # Audit & sanitize bosses against actual ROM UDATA map rosters
        if ch_id == "map-11-the-mage-of-leda-taurus-caves":
            y_char = next((c for c in characters if c["id"] == 137), None)
            clean_bosses = [{
                "charId": 137,
                "name": y_char["name"] if y_char else {"en": "Yazam", "ja": "ヤザム", "vi": "Yazam"},
                "level": roster_max_lv.get(137, 17),
                "portraitPath": y_char["portraitPath"] if y_char else None,
                "notes": {"en": "Bandit Leader (Lv 17, holds Silver Sword).", "ja": "山賊頭（Lv 17・銀の剣を所持）。", "vi": "Thủ lĩnh Sơn tặc (Lv 17, giữ Silver Sword)."},
            }]
        elif ch_id == "map-12-the-youth-from-brahd-mars-harbor":
            d_char = next((c for c in characters if c["id"] == 167), None)
            clean_bosses = [{
                "charId": 167,
                "name": d_char["name"] if d_char else {"en": "Doruk", "ja": "ドルク", "vi": "Doruk"},
                "level": roster_max_lv.get(167, 3),
                "portraitPath": d_char["portraitPath"] if d_char else None,
                "notes": {"en": "Dark Bishop commanding Mars Harbor vanguard (Lv 3).", "ja": "マーズの港に現れる闇司祭（Lv 3）。", "vi": "Hắc Tư tế chỉ huy tiền quân Cảng Mars (Lv 3)."},
            }]
        else:
            clean_bosses = []
            for b in ch.get("bosses") or []:
                bcid = b.get("charId")
                if not isinstance(bcid, int) or bcid <= 0:
                    continue
                if bcid >= 180 and bcid not in NAMED_MONSTER_BOSS_IDS:
                    continue
                if roster_cids and bcid not in roster_cids:
                    continue
                b_out = dict(b)
                if isinstance(b_out.get("name"), dict) and "en" in b_out["name"]:
                    b_out["name"]["en"] = normalize_en_canonical(b_out["name"]["en"])
                if isinstance(b_out.get("notes"), dict) and "en" in b_out["notes"]:
                    b_out["notes"]["en"] = normalize_en_canonical(b_out["notes"]["en"])
                if bcid in roster_max_lv:
                    b_out["level"] = roster_max_lv[bcid]
                elif b_out.get("level") is None:
                    continue
                clean_bosses.append(b_out)
        ch["bosses"] = clean_bosses
        valid_boss_names = {
            str((b.get("name") or {}).get("en", "")).strip()
            for b in clean_bosses
            if (b.get("name") or {}).get("en")
        }

        treasures: list[dict[str, Any]] = []
        ch_shops: list[dict[str, Any]] = []
        if mp:
            for sp in mp.get("interactiveSpots", []):
                if sp.get("itemId", 0) > 0 and sp.get("itemId") in item_by_id:
                    treasures.append({
                        "x": sp["x"], "y": sp["y"], "kind": sp.get("kind", "Chest"),
                        "itemId": sp["itemId"], "name": item_by_id[sp["itemId"]]["name"],
                    })
                if "shopId" in sp and sp["shopId"] in shops_static_by_id:
                    iids = decode_shop_item_ids(shops_static_by_id[sp["shopId"]])
                    ch_shops.append({
                        "x": sp["x"], "y": sp["y"], "kind": sp.get("kind", "Shop"), "shopId": sp["shopId"],
                        "items": [{"id": ii, "name": item_by_id[ii]["name"]} for ii in iids if ii in item_by_id],
                    })
        # Extract clean EN tactics snippet & clean EN proseHtml (zero ROM/Notes & zero duplicate/phantom leaks)
        raw_en_ph = ch.get("proseHtml", "") if isinstance(ch.get("proseHtml"), str) else (ch.get("proseHtml") or {}).get("en", "")
        en_ph = clean_walkthrough_html_en(raw_en_ph, ch_id, valid_boss_names)
        ch["proseHtml"] = en_ph
        strat_m = re.search(r'<div class="sblk blk-strat">.*?</div>', en_ph, re.S)
        en_strat = html.unescape(re.sub(r"<[^>]+>", " ", strat_m.group(0))) if strat_m else ""
        en_strat = normalize_en_canonical(re.sub(r"\s+", " ", en_strat).strip())[:320]
        if not en_strat:
            en_strat = (ch.get("summary") or {}).get("en", "")
        ja_strat = f'{(ch.get("objective") or {}).get("ja", "")} {(ch.get("summary") or {}).get("ja", "")}'.strip()
        vi_strat = f'{(ch.get("objective") or {}).get("vi", "")} {(ch.get("summary") or {}).get("vi", "")}'.strip()
        ch["tactics"] = {"en": en_strat, "ja": ja_strat, "vi": vi_strat}
        ch["treasures"] = treasures
        ch["shops"] = ch_shops
        ch["prose"] = {
            "en": en_ph,
            "ja": build_chapter_localized_html("ja", ch, mp, treasures, ch_shops, ja_strat),
            "vi": build_chapter_localized_html("vi", ch, mp, treasures, ch_shops, vi_strat),
        }

    for idx_es, es in enumerate(wt.get("endingSlides") or []):
        m_es = re.search(r"slide_(\d+)", str(es.get("image", "")))
        s_num = int(m_es.group(1)) if m_es else idx_es
        if s_num in ENDING_SLIDES_META:
            es["caption"] = ENDING_SLIDES_META[s_num]

    # Build ROM-verified 10 Desert Treasures for Map 25 (BM28) from BM28.meta.json + BM28.events.json OP_0B
    DESERT_NOTE_MAP: dict[int, dict[str, str]] = {
        153: {"en": "MHP Plus (+7 Max HP)", "ja": "HPプラス（最大HP+7）", "vi": "Tăng HP tối đa (+7 MHP)"},
        188: {"en": "Teaches Mug / Steal skill", "ja": "スキル「強奪」を習得", "vi": "Học kỹ năng Mug (Trộm đồ)"},
        191: {"en": "Teaches Re-move (Canto) skill", "ja": "スキル「再移動」を習得", "vi": "Học kỹ năng Re-move (Tái di chuyển)"},
        149: {"en": "AGI Plus (+2 Speed)", "ja": "AGIプラス（速さ+2）", "vi": "Tăng Nhanh nhẹn (+2 AGI)"},
        150: {"en": "LUK Plus (+3 Luck)", "ja": "LUKプラス（幸運+3）", "vi": "Tăng May mắn (+3 LUK)"},
        152: {"en": "MAG Plus (+2 Magic)", "ja": "MAGプラス（魔力+2）", "vi": "Tăng Ma thuật (+2 MAG)"},
        147: {"en": "POW Plus (+2 Strength)", "ja": "POWプラス（力+2）", "vi": "Tăng Sức mạnh (+2 STR)"},
        148: {"en": "SKL Plus (+3 Skill)", "ja": "SKLプラス（技+3）", "vi": "Tăng Kỹ năng (+3 SKL)"},
        201: {"en": "Raises max level cap by +10", "ja": "Lv上限を+10引き上げる", "vi": "Tăng giới hạn cấp tối đa +10"},
        151: {"en": "DEF Plus (+2 Defense)", "ja": "DEFプラス（守備+2）", "vi": "Tăng Phòng ngự (+2 DEF)"},
    }
    bm28_meta_p = extracted / "maps/BM28.meta.json"
    bm28_ev_p = extracted / "maps/BM28.events.json"
    desert_treasures: list[dict[str, Any]] = []
    if bm28_meta_p.exists() and bm28_ev_p.exists():
        bm28_m = json.loads(bm28_meta_p.read_text("utf-8"))
        bm28_e = json.loads(bm28_ev_p.read_text("utf-8"))
        sc28 = {int(s["sceneId"]): s for s in bm28_e.get("scenes", []) if s.get("sceneId") is not None}
        ev28_spots = [sp for sp in bm28_m.get("interactiveSpots", []) if sp.get("kind") == "Event"]
        ev28_spots.sort(key=lambda sp: (int(sp["y"]), int(sp["x"])))
        for idx_dt, sp_dt in enumerate(ev28_spots, 1):
            sc_obj = sc28.get(int(sp_dt.get("eventSceneId") or 0), {})
            opb_hex = next((ins.get("operandsHex", "") for ins in sc_obj.get("instructions", []) if ins.get("mnemonic") == "OP_0B"), "")
            if len(opb_hex) >= 6:
                iid_dt = int(opb_hex[4:6], 16)
                it_dt = item_by_id.get(iid_dt)
                desert_treasures.append({
                    "index": idx_dt,
                    "x": int(sp_dt["x"]),
                    "y": int(sp_dt["y"]),
                    "itemId": iid_dt,
                    "itemName": it_dt["name"] if it_dt else {"en": f"Item #{iid_dt}", "ja": f"アイテム#{iid_dt}", "vi": f"Vật phẩm #{iid_dt}"},
                    "note": DESERT_NOTE_MAP.get(iid_dt, {"en": "Buried desert treasure", "ja": "砂漠の埋蔵アイテム", "vi": "Kho báu chôn dưới cát"}),
                })
    wt["desertTreasures"] = desert_treasures

    def clean_player_facing_html(raw_html: str) -> str:
        if not raw_html:
            return raw_html
        s = raw_html
        # Canonical character & item names in player-facing text
        s = s.replace("Yuni", "Juni").replace("Leteene", "Letena").replace("Rennie", "Renee")
        s = re.sub(r"\b(?:Sun)\b", "San", s)
        s = re.sub(r"\b(?:Kreis)\b", "Kreiss", s)
        s = normalize_en_canonical(s)
        # Strip numeric IDs & developer jargon (kept cleanly in auditHtml only)
        s = re.sub(r"\(\s*<code>item\s+\d+(?:,\s*[^<)]*)?</code>\s*(,\s*[^)]+)?\)", lambda m: f"({m.group(1).lstrip(', ')})" if m.group(1) else "", s, flags=re.I)
        s = re.sub(r"\(\s*<code>item\s+\d+</code>\s*\)", "", s, flags=re.I)
        s = re.sub(r"\b(?:item|skill|class|subId)\s+\d+(?:\.\.\d+)?\b", "", s, flags=re.I)
        s = re.sub(r"<code[^>]*>(?:\d+\s*:\s*|\d+\s+)([^<]*)</code>", r"\1", s)
        # Convert ALL HTML <code>...</code> inside .prose and literal backticks (including empty <code></code>)
        s = re.sub(r"<strong>\s*<code[^>]*>(.*?)</code>\s*</strong>", r"<strong>\1</strong>", s, flags=re.S)
        s = re.sub(r"<code[^>]*>(.*?)</code>", r"\1", s, flags=re.S)
        s = re.sub(r"`([^`]+)`", r"\1", s)
        # Standardize canonical class & item names
        for old_n, new_n in (
            ("Knight Proof", "Knight Crest"),
            ("Hero Proof", "Hero Crest"),
            ("Sage Proof", "Sage's Cloak"),
            ("Super Proof", "Occult Book"),
            ("Gold Knight", "Gold Paladin"),
            ("Rook Knight", "Cavalier"),
            ("Bow Master", "Sniper"),
        ):
            s = re.sub(rf"\b{re.escape(old_n)}\b", new_n, s)
        s = re.sub(r"\b\d{1,3}\s+(?=(?:Narron|Lee|Ezekiel|Luca|Lionel|Narcus|Sharon|Billford|Sierra|Rebecca|Raffin|Sasha|Letena|Plum|Krishna|Gold Knight|Gold Paladin|Sergeant|Bow Master|Sniper|Arena Fighter|Amulet)\b)", "", s)
        s = re.sub(r"\b(?:SUB_VM|REQ_FLAG|IF_COND|OP_[0-9A-Za-z]+)\([^\)]*\)|\b(?:SUB_VM|REQ_FLAG|IF_COND|OP_[0-9A-Za-z]+)\b", "", s)
        s = re.sub(r",?\s*spotCode\s*=\s*\d+", "", s)
        s = re.sub(r"\b(?:Holmes|Runan|Narron|Lee|Ezekiel|Luca|Sasha|Kate|Enteh|Plum|Kreiss|Arkis|Letena|Sierra|Krishna)\s*\(\d+\)", lambda m: m.group(0).split("(")[0].strip(), s)
        s = re.sub(r"\(\s*(?:SC|Sc)\s*\d+(?:\.\.\d+|/\d+)?\s*\)", "", s)
        s = re.sub(r"\b(?:SC|Sc)\s*\d+(?:\.\.\d+|/\d+)?\b", "", s)
        s = re.sub(r"\b(?:slps_tables\.json|udataMapTable(?:\.secondary)?|evtDispatch|bmDispatch|MasterCatalog\.cs(?::\d+)?|sub=\d+,\s*kind=\d+|cid=\d+|shop\[\d+\])\b", "", s)
        s = re.sub(r"\[\s*\d+\s*\]", "", s)
        s = re.sub(r"\(\s*[,/\s]*\)", "", s)
        s = re.sub(r",\s*,+", ",", s)
        s = re.sub(r"\(\s*[,/]\s*", "(", s)
        s = re.sub(r"[,/]\s*\)", ")", s)
        s = re.sub(r"\(\s*\)", "", s)
        s = re.sub(r"<strong>\s*</strong>", "", s)
        s = re.sub(r"\s{2,}", " ", s)
        return s.strip()

    if wt.get("overviewHtml"):
        wt["overviewHtml"] = clean_player_facing_html(wt["overviewHtml"])
    if wt.get("secretsHtml"):
        wt["secretsHtml"] = clean_player_facing_html(wt["secretsHtml"])
    if wt.get("splitsHtml"):
        wt["splitsHtml"] = clean_player_facing_html(wt["splitsHtml"])

    # Clean worldHtml: remove "Holmes's Second World Map Key Nodes", preserve Morse Tower 1F-6F gallery,
    # and emit crystal-clear player-facing World Map Skirmish & Morse Tower 1F-6F guides (zero ROM/code jargon).
    orig_world = wt.get("worldHtml") or ""
    orig_world = re.sub(r'<div class="vis-box"><h3>Holmes(?:&rsquo;|\'|&#39;)s Second World Map Key Nodes</h3>.*?</div>\s*</div>', "", orig_world, flags=re.S)
    morse_vis_m = re.search(r'<div class="vis-box"><h3>Morse Tower 1F–5F.*?</div>\s*</div>\s*</div>', orig_world, flags=re.S)
    if not morse_vis_m:
        morse_vis_m = re.search(r'<div class="vis-box"><h3>Morse Tower.*?</div>\s*</div>', orig_world, flags=re.S)
    morse_gallery_html = morse_vis_m.group(0) if morse_vis_m else ""
    if morse_gallery_html:
        morse_gallery_html = re.sub(r"\.png\b", "", morse_gallery_html)
        morse_gallery_html = re.sub(r"<title>Event \([^)]+\)", "<title>Event", morse_gallery_html)
    wt["worldHtml"] = (
        '<div class="section-head"><h2>World Maps, Skirmishes &amp; Morse Tower (1F–6F)</h2>'
        '<p>Once the First Split begins at Chapter 11, Holmes can freely revisit towns, skirmishes, treasure caves, and climb the 6-floor Tower of Morse.</p></div>'
        + morse_gallery_html
        + '<details class="card" id="wm-travel" open><summary><div class="sum-main"><span class="ct">World Map Travel &amp; Skirmishes (Chapters 1–10 vs. Chapter 11+)</span></div></summary><div class="cb prose">'
        '<ul><li><strong>Chapters 1–10:</strong> Strictly linear progression along Runan\'s route, punctuated only by scripted palace/harbor stops (Welt Palace after Map 1, Port Torus between Maps 8 and 9).</li>'
        '<li><strong>Chapter 11+:</strong> Holmes unlocks free World Map backtracking between Isla, Brahd, Taurus Coast, and monster caves, enabling repeatable training encounters and forge/skill shop visits.</li></ul></div></details>'
        '<details class="card" id="wm-encounters" open><summary><div class="sum-main"><span class="ct">Holmes\'s World Map Skirmishes &amp; Caves</span></div></summary><div class="cb prose">'
        '<ul><li><strong>Taurus Coast &amp; Plains:</strong> Roaming Taurus bandits &amp; mercenaries carrying Gold Bags and early weapons.</li>'
        '<li><strong>Isla Swamp &amp; Ruined Shrine:</strong> Repeatable Zombies, Grey Mummies, Skeletons, Harpies, and Gargoyles — the classic EXP &amp; class-training farm on Holmes\'s route.</li>'
        '<li><strong>Granite, Mermel &amp; Erial Caves:</strong> High-level Savages, Dragon Zombies, Arch Ogres, Witches, and Dark Mages; watch for steal/crit threats and treasure caves holding Goddess Shield &amp; Save Staff.</li>'
        '<li><strong>Liguria Bridge &amp; Desert Oasis:</strong> Later optional stops on Holmes\'s route; clearing Desert Oasis grants the <strong>Luna Sword</strong> and chests holding the <strong>Reeve Bible</strong>, Master Bow, and Master Axe.</li></ul></div></details>'
        '<details class="card" id="wm-splits" open><summary><div class="sum-main"><span class="ct">Split Timing &amp; Cross-Route Missables</span></div></summary><div class="cb prose">'
        '<ol><li><strong>Brahd Reunion &amp; Second Split:</strong> Happens after Map 23 (once Runan clears Maps 17–19 and Holmes finishes Maps 20–23). Strip Zieg\'s inventory before the split.</li>'
        '<li><strong>Letena vs. Rebecca Chain:</strong> Send both Arkis &amp; Kreiss with Holmes at Split 1, visit Verje three times (bringing a Healing Drop on the second visit and an Amulet on the third), then transfer Kreiss back to Runan at Split 2 and keep Ezekiel alive so Letena stays permanently.</li>'
        '<li><strong>Plum &amp; Raffin Secrets:</strong> If Lee was picked at Welt Palace, Plum gets the Defense Staff after Map 2; visiting Map 10\'s north house triggers Plum\'s rescue by Bartz or Holmes in Map 14 Town of Oaks to promote her into Dancer; keeping Sharon alive on Map 10 promotes Raffin into Wyvern Knight.</li></ol></div></details>'
        '<details class="card" id="wm-morse" open><summary><div class="sum-main"><span class="ct">Morse Tower 1F–5F &amp; 6F Revival Shrine</span></div></summary><div class="cb prose">'
        '<ul><li><strong>Unlock &amp; Traversal:</strong> Unlocked on Holmes\'s route after Map 30. Clearing each floor opens the exit stair to advance to the next floor or retreat to the World Map.</li>'
        '<li><strong>Chest RNG Rule (10 Visits Limit):</strong> Chests on 1F–5F roll randomized rare drops (stat boosters including rare <strong>MOV Plus</strong> on 5F, element shields, Occult Books, Dragon Flutes). Contents lock for the run as soon as you open any chest inside — save on the World Map before entering, and note chests stop refilling after 10 tower climbs.</li>'
        '<li><strong>1F–3F Threat Watch:</strong> Golems, Harpies, Gargoyles, Mummies, Dragon Zombies, and Priests with long-range magic — keep fragile allies holding valuables away from <strong>Thief Sword</strong> thieves!</li>'
        '<li><strong>4F–5F Highlights:</strong> 4F is guarded by Lv 30 Arch Opuses; 5F adds Lv 30 Priests wielding <strong>God Hand</strong> &amp; <strong>Bolganone</strong> plus Thief Sword bandits. If Krishna left with <strong>Dakruon</strong> earlier, talk to her on 5F with Shigen or Holmes to reclaim it.</li>'
        '<li><strong>6F Revival Shrine (Dakruon Altar):</strong> Bring <strong>Dakruon</strong> to revive up to <strong>3 fallen party members</strong> who died earlier in the campaign, and loot the two fixed chests containing a <strong>Goddess Shield</strong> and the <strong>Prelude</strong> tome.</li></ul></div></details>'
        '<details class="card" id="wm-clear-vs" open><summary><div class="sum-main"><span class="ct">Clear Save &amp; 2-Player VS Mode</span></div></summary><div class="cb prose">'
        '<ul><li><strong>Clear Save:</strong> Completing Map 40 unlocks Clear Data saving, preserving your final party\'s stats and weapons for VS Mode battles.</li>'
        '<li><strong>VS Arena:</strong> Supports head-to-head battles using saved Clear Data teams or preset champion squads across the Arena maps.</li></ul></div></details>'
    )

    (out_data / "walkthrough.json").write_text(json.dumps(wt, ensure_ascii=False, indent=2), "utf-8")

    # Enrich shops.json entries with exact map & town/secret-shop location refs (after map_payloads & wt are built)
    wt_by_map: dict[str, dict[str, Any]] = {
        ch["mapId"]: ch for ch in wt.get("chapters", []) if ch.get("mapId")
    }
    HUB_SHOP_LABELS: dict[str, dict[str, str]] = {
        "BM15": {"en": "Welt / Verje World Map Shop (BM15)", "ja": "ウエルト・ベルジェ周辺 拠点ショップ (BM15)", "vi": "Cửa hàng Thế giới Welt / Verje (BM15)"},
        "BM58": {"en": "Granada & Port Torus Town Shop (BM58)", "ja": "グラナダ・トーラス港 街ショップ (BM58)", "vi": "Cửa hàng Thị trấn Granada & Cảng Torus (BM58)"},
        "BM59": {"en": "Isla & Brahd Harbor Town Shop (BM59)", "ja": "イスラ・ブラード港 街ショップ (BM59)", "vi": "Cửa hàng Thị trấn Isla & Cảng Brahd (BM59)"},
        "BM20": {"en": "Western Frontier / Salia Hub (BM20)", "ja": "サリア西部・拠点ショップ (BM20)", "vi": "Cửa hàng Tiền tuyến Tây Salia (BM20)"},
    }
    spot_locs_by_shop: dict[int, list[dict[str, Any]]] = {}
    for m_id, mp_p in map_payloads.items():
        ch_ent = wt_by_map.get(m_id)
        ch_ord = mp_p.get("chapterOrder")
        base_lbl = (
            ch_ent["title"]
            if ch_ent
            else {"en": f"Extra / World Map ({m_id})", "ja": f"外伝・ワールドマップ ({m_id})", "vi": f"Bản đồ Phụ / Thế giới ({m_id})"}
        )
        for sp in mp_p.get("interactiveSpots", []):
            sid_sp = sp.get("shopId")
            if sid_sp is not None:
                spot_locs_by_shop.setdefault(int(sid_sp), []).append({
                    "mapId": m_id,
                    "chapterOrder": ch_ord,
                    "label": base_lbl,
                    "kind": str(sp.get("kind") or "WeaponShop"),
                    "x": sp.get("x"),
                    "y": sp.get("y"),
                })

    for sh_ent in shops_clean.get("entries", []):
        sid_sh = int(sh_ent["index"])
        refs = list(spot_locs_by_shop.get(sid_sh, []))
        if not refs:
            disp_bm = bm_dispatch.get(str(sh_ent.get("key")))
            is_secret = int(sh_ent.get("kind", 0)) == 3 or int(sh_ent.get("sub", 0)) == 4
            k_lbl = "SecretShop" if is_secret else ("ItemShop" if int(sh_ent.get("kind", 0)) == 1 else "WeaponShop")
            tag = (
                {"en": "Secret Shop", "ja": "秘密の店", "vi": "Cửa hàng Bí mật"}
                if is_secret
                else {"en": "Town / Prep Shop", "ja": "拠点・町ショップ", "vi": "Cửa hàng Thị trấn / Chuẩn bị"}
            )
            if disp_bm and disp_bm in wt_by_map:
                ct = wt_by_map[disp_bm]["title"]
                refs.append({
                    "mapId": disp_bm,
                    "chapterOrder": bm_chapter_order.get(disp_bm),
                    "label": {ln: f"{ct[ln]} ({tag[ln]})" for ln in ("en", "ja", "vi")},
                    "kind": k_lbl,
                    "x": None,
                    "y": None,
                })
            elif disp_bm and disp_bm in map_payloads:
                hub_lbl = HUB_SHOP_LABELS.get(
                    disp_bm,
                    {"en": f"Overworld / Town Hub ({disp_bm})", "ja": f"ワールドマップ拠点 ({disp_bm})", "vi": f"Cửa hàng Thế giới ({disp_bm})"},
                )
                refs.append({
                    "mapId": disp_bm,
                    "chapterOrder": bm_chapter_order.get(disp_bm),
                    "label": hub_lbl,
                    "kind": k_lbl,
                    "x": None,
                    "y": None,
                })
            else:
                refs.append({
                    "mapId": None,
                    "chapterOrder": None,
                    "label": {"en": "Overworld / Unassigned ROM Slot", "ja": "ワールドマップ・未割当", "vi": "Bản đồ thế giới / Chưa gán"},
                    "kind": k_lbl,
                    "x": None,
                    "y": None,
                })
        sh_ent["maps"] = refs
    (out_data / "shops.json").write_text(json.dumps(shops_clean, ensure_ascii=False, indent=2), "utf-8")

    # 6b. ROM-Verified Game Mechanics & Calculator Parameters -> static/data/mechanics.json
    mechanics = build_mechanics_data(characters, items, skills, terrains)
    (out_data / "mechanics.json").write_text(json.dumps(mechanics, ensure_ascii=False, indent=2), "utf-8")

    # -----------------------------------------------------------------------
    # 7. Animations Manifest (strictly >=90 frames for BUxxx!) & Unused Report
    # -----------------------------------------------------------------------
    print("[7/7] Building animations manifest, unused report, and WebP assets...")
    battle_anims: list[dict[str, Any]] = []
    img_tasks: list[tuple[pathlib.Path, pathlib.Path, bool, int]] = []

    # Build battleGroups from B.BIN 0x75114 (D_8016611C, 1-based classes) + <90 header cluster inheritance
    bu_frames: dict[int, int] = {}
    for bdir in sorted((extracted / "sprites/battle").glob("BU*")):
        aj = bdir / "animations.json"
        if aj.exists():
            m_b = re.match(r"^BU(\d+)$", bdir.name)
            if m_b:
                bu_frames[int(m_b.group(1))] = int(json.loads(aj.read_text("utf-8")).get("frameCount", 0))

    bu_to_class_ids: dict[int, list[int]] = {}
    class_to_bus: dict[int, list[int]] = {}
    base_va_b = int(bbin_jp.get("baseVa", 0x800F1008))
    if len(bbin_jp_bin) >= 0x75114 + 153 * 12:
        w0_rows = [struct.unpack_from("<III", bbin_jp_bin, 0x75114 + c_i * 12) for c_i in range(153)]
        for cls_idx_b, (w0, _pal_ptr, bu_ptr) in enumerate(w0_rows):
            if cls_idx_b == 0:
                continue
            bu_cnt = w0 & 0xFF
            if not (base_va_b <= bu_ptr < base_va_b + len(bbin_jp_bin)):
                continue
            fo = bu_ptr - base_va_b
            for k_b in range(bu_cnt):
                off = fo + k_b * 4
                if off + 4 <= len(bbin_jp_bin):
                    _wb, _b1, bu_w = struct.unpack_from("<BBH", bbin_jp_bin, off)
                    bid = bu_w & 0x0FFF
                    class_to_bus.setdefault(cls_idx_b, [])
                    if bid not in class_to_bus[cls_idx_b]:
                        class_to_bus[cls_idx_b].append(bid)
                    bu_to_class_ids.setdefault(bid, [])
                    if cls_idx_b not in bu_to_class_ids[bid]:
                        bu_to_class_ids[bid].append(cls_idx_b)

    # Propagate cluster groups from <90 header BU IDs across immediate >=90 followers
    last_hdr_bus: list[int] = []
    for bid_s in sorted(bu_frames.keys()):
        if bu_frames[bid_s] < 90:
            last_hdr_bus = bu_to_class_ids.get(bid_s, [])
        elif bid_s not in bu_to_class_ids and last_hdr_bus:
            bu_to_class_ids[bid_s] = list(last_hdr_bus)
            for cl_i in last_hdr_bus:
                if bid_s not in class_to_bus.get(cl_i, []):
                    class_to_bus.setdefault(cl_i, []).append(bid_s)

    def resolve_bu_owner(bid: int) -> tuple[str, str, int | None, dict[str, str], str | None]:
        cands = [c for c in bu_to_class_ids.get(bid, []) if c in class_by_id]
        if cands:
            c_id = cands[0]
            cl_obj = class_by_id[c_id]
            uflags = cl_obj.get("unitTypeFlags") or []
            is_mon = len(uflags) > 9 and bool(uflags[9])
            cat = "monster" if is_mon else "class"
            return (f"{cat}-{c_id}", cat, c_id, cl_obj["name"], cl_obj.get("classPortraitPath"))
        return (
            "misc-special",
            "class",
            None,
            {"en": "Special / Hero Variant", "ja": "専用・イベントモーション", "vi": "Hoạt ảnh Đặc biệt"},
            None,
        )

    battle_groups_map: dict[str, dict[str, Any]] = {}
    for bdir in sorted((extracted / "sprites/battle").glob("BU*")):
        aj = bdir / "animations.json"
        if not aj.exists():
            continue
        adata = json.loads(aj.read_text("utf-8"))
        fcount = adata.get("frameCount", 0)
        if fcount < 90:
            # Skip <90-frame class block headers per AGENTS.md
            continue
        uid = bdir.name
        bu_num = int(uid[2:])
        grp_id, grp_cat, grp_cls_id, grp_name, grp_port = resolve_bu_owner(bu_num)
        if grp_id not in battle_groups_map:
            battle_groups_map[grp_id] = {
                "id": grp_id,
                "category": grp_cat,
                "charId": None,
                "classId": grp_cls_id,
                "name": grp_name,
                "portraitPath": grp_port,
                "variants": [],
            }
        battle_groups_map[grp_id]["variants"].append(uid)
        scripts_dict = adata.get("scripts", {})
        battle_anims.append(
            {
                "id": uid,
                "groupId": grp_id,
                "ownerName": grp_name,
                "frameCount": fcount,
                "frameWidth": adata.get("frameWidth", 128),
                "frameHeight": adata.get("frameHeight", 128),
                "cols": adata.get("cols", 8),
                "rows": adata.get("rows", 1),
                "scriptNames": list(scripts_dict.keys()),
                "preview": f"assets/sprites/battle/{uid}/preview.webp",
                "sheet": f"assets/sprites/battle/{uid}/sheet.webp",
                "data": f"assets/sprites/battle/{uid}/animations.json",
            }
        )
        dst_dir = out_assets / "sprites/battle" / uid
        dst_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(aj, dst_dir / "animations.json")
        for png_name in ("sheet.png", "preview.png"):
            sp = bdir / png_name
            if sp.exists():
                img_tasks.append((sp, dst_dir / png_name.replace(".png", ".webp"), True, 100))

    battle_groups = sorted(
        battle_groups_map.values(),
        key=lambda g: (0 if g["category"] == "class" else 1, g["classId"] if g["classId"] is not None else 9999, g["id"]),
    )

    # Map unit sprites (Uxxx)
    unit_sprites: list[dict[str, Any]] = []
    for udir in sorted((extracted / "sprites/units").glob("U*")):
        if not udir.is_dir():
            continue
        uid = udir.name
        anims = sorted(p.stem for p in udir.glob("*.json"))
        unit_sprites.append({"id": uid, "animations": anims})
        dst_dir = out_assets / "sprites/units" / uid
        dst_dir.mkdir(parents=True, exist_ok=True)
        for jf in udir.glob("*.json"):
            shutil.copy2(jf, dst_dir / jf.name)
        for pf in udir.glob("*.png"):
            img_tasks.append((pf, dst_dir / pf.with_suffix(".webp").name, True, 100))

    # Portraits (EFxxx) — Keep JP-decoded transparent sheet.webp / portrait.webp untouched; map to character names!
    portraits_list: list[str] = []
    portrait_anims: list[dict[str, Any]] = []
    for pdir in sorted((extracted / "sprites/portraits").glob("EF*")):
        if not pdir.is_dir():
            continue
        pid = pdir.name
        portraits_list.append(pid)
        pid_num = int(pid[2:]) if pid[2:].isdigit() else 0
        spk_info = resolve_portrait_anim_owner(pid_num, pid)
        portrait_anims.append(
            {
                "id": pid,
                "charId": spk_info.get("charId"),
                "characterName": spk_info.get("name") or {"en": pid, "ja": pid, "vi": pid},
                "portraitPath": f"assets/sprites/portraits/{pid}/portrait.webp",
            }
        )
        dst_dir = out_assets / "sprites/portraits" / pid
        dst_dir.mkdir(parents=True, exist_ok=True)
        fj = pdir / "frames.json"
        if fj.exists():
            shutil.copy2(fj, dst_dir / "frames.json")

    # Battle backgrounds
    battle_bgs: list[str] = []
    for bg in sorted((extracted / "sprites/battle_bg").glob("*.png")):
        battle_bgs.append(bg.stem)
        img_tasks.append((bg, out_assets / "sprites/battle_bg" / bg.with_suffix(".webp").name, False, 90))

    (out_data / "animations.json").write_text(
        json.dumps(
            {
                "battle": battle_anims,
                "battleGroups": battle_groups,
                "units": unit_sprites,
                "portraits": portraits_list,
                "portraitAnims": portrait_anims,
                "battleBackgrounds": battle_bgs,
            },
            ensure_ascii=False,
        ),
        "utf-8",
    )

    # Maps PNG -> WebP (lossless)
    for mp in sorted((extracted / "maps").glob("*.png")):
        img_tasks.append((mp, out_assets / "maps" / mp.with_suffix(".webp").name, True, 100))

    # World map & region overlays & backgrounds
    for wp in (extracted / "world").glob("*.png"):
        img_tasks.append((wp, out_assets / "world" / wp.with_suffix(".webp").name, False, 90))
    for rp in (extracted / "world/regions").glob("*.png"):
        img_tasks.append((rp, out_assets / "world/regions" / rp.with_suffix(".webp").name, False, 90))
    for ep in (extracted / "backgrounds/ebg").glob("*.png"):
        img_tasks.append((ep, out_assets / "backgrounds/ebg" / ep.with_suffix(".webp").name, False, 90))
    for esp in (extracted / "backgrounds/ending_slides").glob("*.png"):
        img_tasks.append((esp, out_assets / "backgrounds/ending_slides" / esp.with_suffix(".webp").name, False, 90))

    # UI item icons & sheets
    ui_icons_src = extracted / "ui/icons"
    wintim1f_src = extracted / "ui/wintim1f"
    if wintim1f_src.exists():
        build_items_sheet(wintim1f_src, out_assets / "ui/icons/items_sheet.webp")
    elif (ui_icons_src / "items_sheet.png").exists():
        img_tasks.append((ui_icons_src / "items_sheet.png", out_assets / "ui/icons/items_sheet.webp", True, 100))
    if (ui_icons_src / "items_icons.json").exists():
        (out_assets / "ui/icons").mkdir(parents=True, exist_ok=True)
        shutil.copy2(ui_icons_src / "items_icons.json", out_assets / "ui/icons/items_icons.json")
    if (ui_icons_src / "ui_icons_sheet.png").exists():
        img_tasks.append((ui_icons_src / "ui_icons_sheet.png", out_assets / "ui/icons/ui_icons_sheet.webp", True, 100))

    # Unused content report -> static/data/unused.json & static/assets/unused/
    # Separate /EM1/ (BFxxx) from /IE1/ (EFxxx); retain verified beta portraits (e.g. Runan Beta BF012/EF012) cleanly labeled.
    BETA_KEEP_UNUSED_PIDS: set[int] = {12}
    active_bf_nums: set[int] = (
        (set(range(501, 800)) - xbox_bf_ids)
        | set(range(801, 977))
        | {214, 499, 28, 135, 202}
        | {pid for pid in ACTIVE_NPC_PORTRAIT_IDS if pid < 500}
        | {pid for pid in dialogue_speaker_pids if pid < 500}
    ) - BETA_KEEP_UNUSED_PIDS
    active_ef_nums: set[int] = (
        ACTIVE_NPC_PORTRAIT_IDS
        | dialogue_speaker_pids
        | {0, 28, 135, 202, 526, 559}
    ) - BETA_KEEP_UNUSED_PIDS
    for ch in characters:
        for pid_s in [ch.get("portraitId")] + [pv.get("id") for pv in ch.get("portraits") or []]:
            if isinstance(pid_s, str):
                m_p = re.match(r"^(BF|EF)(\d+)$", pid_s)
                if m_p:
                    pnum_c = int(m_p.group(2))
                    if pnum_c in BETA_KEEP_UNUSED_PIDS:
                        continue
                    if m_p.group(1) == "BF":
                        active_bf_nums.add(pnum_c)
                    else:
                        active_ef_nums.add(pnum_c)
        tp_s = ch.get("talkPortraitPath")
        if isinstance(tp_s, str):
            m_t = re.search(r"EF(\d+)", tp_s)
            if m_t and int(m_t.group(1)) not in BETA_KEEP_UNUSED_PIDS:
                active_ef_nums.add(int(m_t.group(1)))
    for cl in classes:
        for cp in (cl.get("classPortraitPath"), cl.get("altClassPortraitPath")):
            if isinstance(cp, str):
                m_p = re.search(r"BF(\d+)", cp)
                if m_p:
                    active_bf_nums.add(int(m_p.group(1)))
    for it in items:
        ap = it.get("artworkPath")
        if isinstance(ap, str):
            m_p = re.search(r"BF(\d+)", ap)
            if m_p:
                active_bf_nums.add(int(m_p.group(1)))

    # Collect genuinely obtainable in-game itemIds so story swords/scrolls aren't falsely flagged unused
    obtainable_item_ids: set[int] = {21, 27, 29, 94, 117, 121, 138, 188, 191, 202}
    for ep_u in (extracted / "maps").glob("BM*.events.json"):
        ev_u = json.loads(ep_u.read_text("utf-8"))
        for sc_u in ev_u.get("scenes", []):
            for ins_u in sc_u.get("instructions", []):
                if ins_u.get("mnemonic") == "OP_0B" and len(ins_u.get("operandsHex", "")) >= 6:
                    obtainable_item_ids.add(int(ins_u["operandsHex"][4:6], 16))
    for mp_u in map_payloads.values():
        for sp_u in mp_u.get("interactiveSpots", []):
            if int(sp_u.get("itemId") or 0) > 0:
                obtainable_item_ids.add(int(sp_u["itemId"]))
        for r_u in mp_u.get("rosters", []):
            for it_u in r_u.get("items", []):
                iid_u = int(it_u["itemId"] if isinstance(it_u, dict) else it_u)
                if iid_u > 0:
                    obtainable_item_ids.add(iid_u)
    for sh_u in shops_clean.get("entries", []):
        for iid_u in sh_u.get("items", []):
            if int(iid_u) > 0:
                obtainable_item_ids.add(int(iid_u))
    for ch_u in characters:
        for it_u in (ch_u.get("startingWeapons") or []) + (ch_u.get("startingItems") or []):
            if int(it_u.get("itemId") or 0) > 0:
                obtainable_item_ids.add(int(it_u["itemId"]))
    for dt_u in wt.get("desertTreasures") or []:
        if int(dt_u.get("itemId") or 0) > 0:
            obtainable_item_ids.add(int(dt_u["itemId"]))

    # Index all UDATA*.json rosters & dialogue entries for Units/Events/Scripts enrichment
    udata_full_by_stem: dict[str, dict[str, Any]] = {}
    for uf_p in (extracted / "data/rosters").glob("UDATA*.json"):
        udata_full_by_stem[uf_p.stem.upper()] = json.loads(uf_p.read_text("utf-8"))
    dlg_by_recid: dict[int, dict[str, Any]] = {}
    for df_id, d_ents in dlg_entries_by_fid.items():
        if not df_id.startswith("MB1_"):
            continue
        for de in d_ents:
            drid = de.get("recordId")
            if isinstance(drid, int) and not de.get("isMetadata") and drid not in dlg_by_recid:
                dlg_by_recid[drid] = de

    kept_unused_rels: set[str] = set()
    if (unused_dir / "data.json").exists():
        udata = json.loads((unused_dir / "data.json").read_text("utf-8"))
        kept_items: list[dict[str, Any]] = []
        cat_counts: dict[str, int] = {}
        anom_counts: dict[str, int] = {}
        for item in udata.get("items", []):
            st = item.get("status")
            if st not in ("Suspect", "Stub"):
                continue
            cat_u = str(item.get("category", "Other"))
            iid_s = str(item.get("id") or "")
            meta_u = item.get("meta") or {}

            if cat_u == "Portraits":
                if meta_u.get("referencedByUdata") or meta_u.get("referencedByMes"):
                    continue
                m_bf = re.search(r"(?:BF|EF)(\d+)", str(item.get("name") or iid_s))
                is_ef_u = iid_s.startswith("ie1:") or "EF" in str(item.get("name") or "")
                pnum_u = int(m_bf.group(1)) if m_bf else -1
                if pnum_u >= 0:
                    if is_ef_u and pnum_u in active_ef_nums:
                        continue
                    if (not is_ef_u) and pnum_u in active_bf_nums:
                        continue
                    prefix_p = "EF" if is_ef_u else "BF"
                    if pnum_u == 12 and not is_ef_u:
                        lbl_p = {
                            "en": "BF012 — Runan (Beta Portrait)",
                            "ja": "BF012 — リュナン（初期案）",
                            "vi": "BF012 — Runan (Chân dung Thử nghiệm)",
                        }
                        item["name"] = lbl_p["en"]
                        item["localizedName"] = lbl_p
                        item["summary"] = {
                            "en": "Cut early-development portrait of Runan retained in ROM archives.",
                            "ja": "開発初期のリュナン未使用ポートレート。",
                            "vi": "Chân dung Runan bản thử nghiệm đầu còn lưu trong ROM.",
                        }
                    elif pnum_u in CUT_PROTOTYPE_PORTRAITS:
                        cp_t = CUT_PROTOTYPE_PORTRAITS[pnum_u]
                        base_n = re.sub(r"\s*\(EF\d+\)$", "", cp_t["en"])
                        item["name"] = f"{prefix_p}{pnum_u:03d} — {base_n}"
                        item["localizedName"] = {
                            "en": f"{prefix_p}{pnum_u:03d} — {base_n}",
                            "ja": f"{prefix_p}{pnum_u:03d} — {re.sub(r'\\s*\\(EF\\d+\\)$', '', cp_t['ja'])}",
                            "vi": f"{prefix_p}{pnum_u:03d} — {re.sub(r'\\s*\\(EF\\d+\\)$', '', cp_t['vi'])}",
                        }
                        item["summary"] = {
                            "en": "Unreferenced prototype character portrait in ROM portrait archive.",
                            "ja": "ROM内に残された未参照のプロトタイプ顔グラフィック。",
                            "vi": "Chân dung nhân vật thử nghiệm chưa được tham chiếu trong ROM.",
                        }
                    else:
                        cls_guess = (pnum_u - 500) if 501 <= pnum_u <= 652 else ((pnum_u - 650) if 651 <= pnum_u <= 799 else None)
                        if cls_guess and cls_guess in class_by_id:
                            cn = class_by_id[cls_guess]["name"]
                            item["localizedName"] = {
                                "en": f"{prefix_p}{pnum_u:03d} — Unused {cn['en']} Card",
                                "ja": f"{prefix_p}{pnum_u:03d} — 未使用 {cn['ja']}",
                                "vi": f"{prefix_p}{pnum_u:03d} — Thẻ lớp Chưa dùng ({cn['vi']})",
                            }
                        else:
                            item["localizedName"] = {
                                "en": f"{prefix_p}{pnum_u:03d} — Unreferenced {'Full ' if is_ef_u else ''}Portrait",
                                "ja": f"{prefix_p}{pnum_u:03d} — 未使用{'立ち絵' if is_ef_u else '顔グラフィック'}",
                                "vi": f"{prefix_p}{pnum_u:03d} — Chân dung Chưa tham chiếu",
                            }
                        item["summary"] = {
                            "en": "Unreferenced ROM portrait entry not linked to any unit or dialogue opcode.",
                            "ja": "ユニット・会話のどちらからも参照されない未使用顔グラフィック。",
                            "vi": "Mục chân dung trong ROM không gắn với nhân vật hay hội thoại nào.",
                        }

            elif cat_u == "Items":
                m_it = re.match(r"^item:(\d+)$", iid_s)
                iid_num = int(m_it.group(1)) if m_it else int(meta_u.get("id") or 0)
                if iid_num in obtainable_item_ids:
                    continue
                it_obj = item_by_id.get(iid_num)
                if it_obj:
                    item["itemId"] = iid_num
                    item["localizedName"] = it_obj["name"]
                    item["localizedDesc"] = it_obj["description"]
                    item["imageRelPath"] = it_obj.get("artworkPath")
                    item["iconIndex"] = it_obj.get("iconIndex", resolve_item_icon_index(iid_num))
                    item["wpic"] = it_obj.get("wpic")
                    item["itemType"] = it_obj.get("type")
                    min_r, max_r = it_obj.get("minRange"), it_obj.get("maxRange")
                    rng_str = f"{min_r}" if min_r == max_r else f"{min_r}~{max_r}"
                    item["itemStats"] = {
                        "atk": it_obj.get("atk"),
                        "hit": it_obj.get("hit"),
                        "crt": it_obj.get("crit"),
                        "wt": it_obj.get("weight"),
                        "uses": it_obj.get("uses"),
                        "range": rng_str,
                        "price": it_obj.get("shopPrice"),
                        "type": it_obj.get("type"),
                        "itemGroup": it_obj.get("itemGroup"),
                    }
                    is_hex_dummy = bool(re.match(r"^(?:[0-9A-F]{2}|Item #\d+)$", it_obj["name"]["en"]))
                    item["isEmptyStub"] = bool(it_obj.get("isStub") or iid_num >= 205 or is_hex_dummy)
                    if it_obj.get("isStub") or iid_num >= 205 or is_hex_dummy:
                        item["summary"] = {
                            "en": "Internal system/random-chest placeholder ID (not an equippable item).",
                            "ja": "内部システム・ランダム宝箱用のプレースホルダーID。",
                            "vi": "ID hệ thống nội bộ / rương ngẫu nhiên (không phải vật phẩm thật).",
                        }
                    elif it_obj["name"]["en"].startswith("Broken") or iid_num in (31, 47, 63, 79):
                        item["summary"] = {
                            "en": "Unused/broken weapon placeholder slot in ROM item table.",
                            "ja": "ROMアイテムテーブル内の破損武器・未使用枠。",
                            "vi": "Ô vũ khí hỏng / chưa sử dụng trong bảng vật phẩm ROM.",
                        }
                    else:
                        item["summary"] = {
                            "en": "Cut or enemy/internal-only item not awarded in normal campaign progression.",
                            "ja": "通常プレイでは入手できない未使用・敵専用アイテム。",
                            "vi": "Vật phẩm bị cắt hoặc chỉ nội bộ / địch dùng, không nhận được trong chiến dịch.",
                        }

            elif cat_u == "Maps":
                map_id_u = str(item.get("name") or iid_s.replace("map:", "")).upper()
                mp_obj = map_payloads.get(map_id_u)
                item["mapId"] = map_id_u
                if (out_assets / "maps" / f"{map_id_u}.webp").exists():
                    item["imageRelPath"] = f"assets/maps/{map_id_u}.webp"
                    kept_unused_rels.add(item["imageRelPath"])
                if mp_obj:
                    tx, ty = mp_obj.get("tilesX"), mp_obj.get("tilesY")
                    rcnt = len(mp_obj.get("rosters") or [])
                    item["tilesX"] = tx
                    item["tilesY"] = ty
                    item["rosterCount"] = rcnt
                    item["localizedName"] = {
                        "en": f"{map_id_u} ({tx}×{ty} tiles)",
                        "ja": f"{map_id_u}（{tx}×{ty}マス）",
                        "vi": f"{map_id_u} ({tx}×{ty} ô)",
                    }
                    if map_id_u in ("BM40", "BM41", "BM42", "BM43", "BM44", "BM45", "BM46", "BM47", "BM48", "BM49", "BM80", "BM81", "BM82", "BM83", "BM84", "BM85", "BM86", "BM87", "BM88") or map_id_u.startswith("BM19") or map_id_u.startswith("BM20"):
                        item["summary"] = {
                            "en": f"2-Player VS Mode / Arena battle map ({tx}×{ty} tiles, excluded from main story campaign).",
                            "ja": f"2P対戦・闘技場専用マップ（{tx}×{ty}マス／本編未使用）。",
                            "vi": f"Bản đồ Đấu trường / Chế độ Đấu đôi 2 người ({tx}×{ty} ô).",
                        }
                    elif map_id_u in ("BM15", "BM58", "BM59"):
                        item["summary"] = {
                            "en": f"Overworld / Town preparation hub map ({tx}×{ty} tiles) backing world-map shop menus.",
                            "ja": f"ワールドマップ拠点・ショップ画面用の街マップ（{tx}×{ty}マス）。",
                            "vi": f"Bản đồ Thị trấn / Chuẩn bị trên Bản đồ Thế giới ({tx}×{ty} ô).",
                        }
                    elif rcnt > 0:
                        item["summary"] = {
                            "en": f"Optional skirmish or side-encounter map ({tx}×{ty} tiles, {rcnt} unit slots).",
                            "ja": f"フリーマップ・寄り道遭遇戦用マップ（{tx}×{ty}マス・{rcnt}ユニット）。",
                            "vi": f"Bản đồ Giao tranh phụ / Đụng độ trên đường ({tx}×{ty} ô, {rcnt} đơn vị).",
                        }
                    else:
                        item["summary"] = {
                            "en": f"Cut or test battle map ({tx}×{ty} tiles) with no campaign chapter assignment.",
                            "ja": f"本編未採用の未使用・テスト用マップ（{tx}×{ty}マス）。",
                            "vi": f"Bản đồ thử nghiệm hoặc bị cắt ({tx}×{ty} ô), không gắn vào chương chính.",
                        }

            elif cat_u == "Units":
                uf_stem = str(item.get("name") or iid_s.replace("unit:", "")).upper()
                u_full = udata_full_by_stem.get(uf_stem, {})
                recs_raw = [r for r in u_full.get("records", []) if not r.get("isZeroStub")]
                act_cnt = len(recs_raw)
                item["totalUnits"] = act_cnt
                if act_cnt == 0:
                    item["isEmptyStub"] = True
                    item["previewUnits"] = []
                    item["localizedName"] = {
                        "en": f"{uf_stem} (Empty Slot)",
                        "ja": f"{uf_stem}（空スロット）",
                        "vi": f"{uf_stem} (Ô trống)",
                    }
                    item["summary"] = {
                        "en": "Empty 100-byte ROM slot (0 units).",
                        "ja": "ユニットデータ無しの空ROMスロット（0体）。",
                        "vi": "Ô dữ liệu ROM 100 byte trống (0 đơn vị).",
                    }
                else:
                    item["isEmptyStub"] = False
                    pre_units: list[dict[str, Any]] = []
                    for r_u in recs_raw[:24]:
                        u_in = r_u.get("unit") or {}
                        ucid = int(r_u.get("decodedCharId") or u_in.get("nameId") or 0)
                        uclid = int(r_u.get("decodedClassId") or u_in.get("classId") or 0)
                        ulv = int(r_u.get("decodedLevel") or u_in.get("lv") or 1)
                        ch_rec = char_by_id.get(ucid)
                        cl_rec = class_by_id.get(uclid)
                        u_items = [
                            item_by_id[int(it_s["itemId"])]["name"]
                            for it_s in (r_u.get("decodedItems") or [])
                            if int(it_s.get("itemId") or 0) in item_by_id
                        ]
                        pre_units.append({
                            "charId": ucid,
                            "name": ch_rec["name"] if ch_rec else {"en": f"Unit #{ucid}", "ja": f"ユニット#{ucid}", "vi": f"Đơn vị #{ucid}"},
                            "className": cl_rec["name"] if cl_rec else {"en": f"Class #{uclid}", "ja": f"クラス#{uclid}", "vi": f"Lớp #{uclid}"},
                            "level": ulv,
                            "portraitPath": (ch_rec.get("portraitPath") if ch_rec else None) or (cl_rec.get("classPortraitPath") if cl_rec else None),
                            "mapSpritePath": (ch_rec.get("mapSpritePath") if ch_rec else None) or (cl_rec.get("mapSpritePath") if cl_rec else None),
                            "items": u_items,
                        })
                    item["previewUnits"] = pre_units
                    item["localizedName"] = {
                        "en": f"{uf_stem} ({act_cnt} units)",
                        "ja": f"{uf_stem}（{act_cnt}体）",
                        "vi": f"{uf_stem} ({act_cnt} đơn vị)",
                    }
                    if uf_stem.startswith("UDATAV"):
                        desc_u = {"en": f"VS Mode preset team ({act_cnt} units).", "ja": f"対戦モード用プリセット部隊（{act_cnt}体）。", "vi": f"Đội hình mẫu Chế độ Đấu đôi ({act_cnt} đơn vị)."}
                    elif uf_stem.startswith("UDATAA"):
                        desc_u = {"en": f"Arena opponent squad ({act_cnt} units).", "ja": f"闘技場の敵部隊データ（{act_cnt}体）。", "vi": f"Đội hình đối thủ Đấu trường ({act_cnt} đơn vị)."}
                    elif uf_stem.startswith("UDATAT"):
                        desc_u = {"en": f"Cut or developer test roster ({act_cnt} units).", "ja": f"開発テスト・没シナリオ部隊（{act_cnt}体）。", "vi": f"Danh sách thử nghiệm / kịch bản bị cắt ({act_cnt} đơn vị)."}
                    elif uf_stem == "UDATAD01":
                        desc_u = {"en": f"Master playable hero template pool ({act_cnt} units).", "ja": f"全味方ユニット初期テンプレート枠（{act_cnt}体）。", "vi": f"Bảng mẫu toàn bộ nhân vật phe ta ({act_cnt} đơn vị)."}
                    else:
                        desc_u = {"en": f"Supplementary or unused event spawn group ({act_cnt} units).", "ja": f"イベント援軍・未使用配置グループ（{act_cnt}体）。", "vi": f"Nhóm quân tiếp viện / sự kiện chưa gắn bản đồ ({act_cnt} đơn vị)."}
                    item["summary"] = desc_u

            elif cat_u == "Scripts":
                sc_stem = str(item.get("name") or "").split("/")[-1].upper()
                fid_s = f"MB1_{sc_stem}"
                ents_s = dlg_entries_by_fid.get(fid_s, [])
                item["dialogueFileId"] = fid_s if ents_s else None
                pre_lines = [
                    {
                        "en": (e["text"].get("en") or "").replace("\n", " ")[:140],
                        "ja": (e["text"].get("ja") or "").replace("\n", " ")[:140],
                        "vi": (e["text"].get("vi") or "").replace("\n", " ")[:140],
                    }
                    for e in ents_s
                    if not e.get("isMetadata") and (e["text"].get("en") or e["text"].get("ja"))
                ][:3]
                item["previewLines"] = pre_lines
                if sc_stem == "KANJI":
                    item["localizedName"] = {"en": "MB1/KANJI — PS1 Font Glyph Table", "ja": "MB1/KANJI — フォント文字テーブル", "vi": "MB1/KANJI — Bảng Ký tự Hệ thống"}
                    item["summary"] = {"en": "384-glyph PS1 dialogue font lookup table (non-dialogue asset).", "ja": "会話フォント描画用の384字グリフ定義テーブル。", "vi": "Bảng tra cứu 384 ký tự phông chữ PS1 (không phải hội thoại)."}
                elif sc_stem in ("DMESPL", "DMESPLH"):
                    ttl_d = DIALOGUE_EXPLICIT_TITLES.get(sc_stem, {"en": sc_stem, "ja": sc_stem, "vi": sc_stem})
                    item["localizedName"] = {"en": f"MB1/{sc_stem} — {ttl_d['en']}", "ja": f"MB1/{sc_stem} — {ttl_d['ja']}", "vi": f"MB1/{sc_stem} — {ttl_d['vi']}"}
                    item["summary"] = {"en": f"Active character death quote table ({len(ents_s)} decoded lines, indexed by Character ID).", "ja": f"キャラID別の死亡時台詞データ（全{len(ents_s)}件・解読済）。", "vi": f"Bảng lời trăn trối theo mã nhân vật ({len(ents_s)} dòng đã giải mã)."}
                else:
                    item["localizedName"] = {"en": f"MB1/{sc_stem} — Unused Script Stub", "ja": f"MB1/{sc_stem} — 未使用スクリプト枠", "vi": f"MB1/{sc_stem} — Đoạn mã Kịch bản Trống"}
                    item["summary"] = {"en": "Single blank EOF punctuation stub in MB1 archive.", "ja": "句点1文字のみの空スクリプト終端枠。", "vi": "Khung kết thúc trống chỉ có 1 dấu chấm trong kho MB1."}

            elif cat_u == "Events":
                ins_cnt = int(meta_u.get("instructionCount") or len(meta_u.get("instructions") or []))
                ev_spawns = meta_u.get("spawns") or []
                ev_dlgs = meta_u.get("dialogues") or []
                pre_u_ev = []
                for sp_e in ev_spawns[:6]:
                    ecid = int(sp_e.get("charId") or 0)
                    ch_e = char_by_id.get(ecid)
                    if ch_e:
                        pre_u_ev.append({"charId": ecid, "name": ch_e["name"], "portraitPath": ch_e.get("portraitPath")})
                pre_l_ev = []
                for dl_e in ev_dlgs[:3]:
                    mid_e = int(dl_e.get("messageId") or 0)
                    de_e = dlg_by_recid.get(mid_e)
                    if de_e:
                        pre_l_ev.append({
                            "en": (de_e["text"].get("en") or "").replace("\n", " ")[:120],
                            "ja": (de_e["text"].get("ja") or "").replace("\n", " ")[:120],
                            "vi": (de_e["text"].get("vi") or "").replace("\n", " ")[:120],
                        })
                item["previewUnits"] = pre_u_ev
                item["previewLines"] = pre_l_ev
                is_stub_ev = ins_cnt <= 4 and not pre_u_ev and not pre_l_ev
                item["isEmptyStub"] = is_stub_ev
                if is_stub_ev:
                    item["summary"] = {
                        "en": f"Empty event stub ({ins_cnt} opcodes, no spawns or dialogue).",
                        "ja": f"空のイベントスタブ（命令数 {ins_cnt}・配置/会話なし）。",
                        "vi": f"Sự kiện rỗng ({ins_cnt} lệnh, không đơn vị hay hội thoại).",
                    }
                else:
                    item["summary"] = {
                        "en": f"Unreferenced event bytecode ({ins_cnt} opcodes).",
                        "ja": f"マップ未紐付けイベントスクリプト（命令数 {ins_cnt}）。",
                        "vi": f"Kịch bản sự kiện chưa gắn bản đồ ({ins_cnt} lệnh).",
                    }

            rel = item.get("imageRelPath")
            if rel and rel.startswith("assets/"):
                sub = rel[len("assets/"):]
                src_img = unused_dir / rel
                dst_sub = re.sub(r"\.png$", ".webp", sub, flags=re.I)
                dst_img = out_assets / "unused" / dst_sub
                decoded_from_rom = False
                if cat_u == "Portraits":
                    m_u_bf = re.search(r"(?:^|/)portraits/BF(\d+)\.(?:png|webp)$", sub, re.I)
                    m_u_ef = re.search(r"(?:^|/)portraits_ie1/EF(\d+)\.(?:png|webp)$", sub, re.I)
                    bf_num_u = int(m_u_bf.group(1)) if m_u_bf else -1
                    ef_num_u = int(m_u_ef.group(1)) if m_u_ef else -1
                    force_redecode = not args.skip_assets or not dst_img.exists() or bf_num_u in (12,)
                    if force_redecode and bf_num_u in em1_bf_raw:
                        im_u = decode_tim_rgba(em1_bf_raw[bf_num_u], force_opaque=False)
                        if im_u is not None:
                            dst_img.parent.mkdir(parents=True, exist_ok=True)
                            im_u.save(dst_img, "WEBP", lossless=True, method=4)
                            decoded_from_rom = True
                    elif force_redecode and ef_num_u in ie1_ef_raw:
                        im_u = decode_tim_rgba(ie1_ef_raw[ef_num_u], force_opaque=False)
                        if im_u is not None:
                            dst_img.parent.mkdir(parents=True, exist_ok=True)
                            im_u.crop((0, 0, min(128, im_u.width), min(128, im_u.height))).save(dst_img, "WEBP", lossless=True, method=4)
                            decoded_from_rom = True
                if not decoded_from_rom and not dst_img.exists() and src_img.exists() and not rel.startswith("assets/maps/") and not rel.startswith("assets/sprites/"):
                    img_tasks.append((src_img, dst_img, True, 100))
                if not rel.startswith("assets/maps/") and not rel.startswith("assets/sprites/"):
                    item["imageRelPath"] = f"assets/unused/{dst_sub}"
                kept_unused_rels.add(item["imageRelPath"])
            kept_items.append(item)
            cat_counts[cat_u] = cat_counts.get(cat_u, 0) + 1
            anom_counts[st] = anom_counts.get(st, 0) + 1
        # Prune orphaned unused portrait files that became active (e.g. BF653..792, BF334/346/386/416)
        for u_sub_dir in ("portraits", "portraits_ie1"):
            udir_path = out_assets / "unused" / u_sub_dir
            if udir_path.exists():
                for wf in udir_path.glob("*.webp"):
                    rel_w = f"assets/unused/{u_sub_dir}/{wf.name}"
                    if rel_w not in kept_unused_rels:
                        wf.unlink()
        udata["items"] = kept_items
        udata["categoryCounts"] = cat_counts
        udata["anomalousCounts"] = anom_counts
        (out_data / "unused.json").write_text(json.dumps(udata, ensure_ascii=False), "utf-8")

    if not args.skip_assets:
        print(f"    Converting {len(img_tasks)} images to WebP...")
        run_image_batch(img_tasks)

    try:
        from sync_story_npcs import main as sync_story_npcs_main
        if out_data.resolve() == (Path(__file__).resolve().parent.parent / "static" / "data").resolve():
            sync_story_npcs_main()
    except ImportError:
        pass

    print("Extraction complete!")


if __name__ == "__main__":
    main()
