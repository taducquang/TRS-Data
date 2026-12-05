#!/usr/bin/env python3
"""
Clean developer/ROM-extraction jargon from static/data/walkthrough.json
and attach verified map spot dialogue triggers (`spotDialogues`) from
static/data/maps/BM*.json.

Idempotent & repo-relative: safe to re-run at any time.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "static" / "data"
WT_PATH = DATA_DIR / "walkthrough.json"
MAPS_DIR = DATA_DIR / "maps"


def balance_inline_code_tags(html: str) -> str:
    """Ensure every <code> inside each HTML block has a matching </code>."""
    parts = re.split(r"(</?(?:li|p|div|h[1-6]|ol|ul|td|th)\b[^>]*>)", html)
    out: list[str] = []
    for idx, part in enumerate(parts):
        if idx % 2 == 1:
            out.append(part)
            continue
        tokens = re.split(r"(<code>|</code>)", part)
        fixed: list[str] = []
        depth = 0
        for tok in tokens:
            if tok == "<code>":
                if depth == 0:
                    fixed.append(tok)
                    depth = 1
            elif tok == "</code>":
                if depth > 0:
                    fixed.append(tok)
                    depth = 0
            else:
                fixed.append(tok)
        if depth > 0:
            fixed.append("</code>")
        out.append("".join(fixed))
    return "".join(out)


def clean_text_or_html(text: str, *, is_prose: bool = False) -> str:
    """Strip reverse-engineering jargon while preserving player-facing guide text."""
    if not text:
        return text

    s = text

    # 1. Remove unclosed or closed <details class="ghidra-mini"> blocks
    s = re.sub(r'<details class="ghidra-mini">.*?(?:</details>|$)', "", s, flags=re.S)

    # 2. Remove Extractor Note <li>...</li> bullets or parenthetical notes
    s = re.sub(r"<li><em>Extractor Note:</em>.*?</li>", "", s, flags=re.S | re.I)

    # 3. Remove standalone (<p>(<code>BMxx.meta.json</code>):</p>) headers & filename mentions
    s = re.sub(
        r"<p>\s*\(?(?:<code>)?BM\d+\.meta\.json(?:</code>)?\)?:?\s*</p>\s*",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"<code>BM\d+\.meta\.json</code>\s*lists\s+unused/cutscene\s+spots[^.<]*(?:\([^)]*\))?[^.<]*\.\s*",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*<em>\(\s*;?\s*in\s*<code>BM\d+\.meta\.json</code>\s*\)</em>", "", s, flags=re.I)
    s = re.sub(r"\s*\(?\s*(?:<code>)?(?:BM\d+)?\.(?:meta\.json|events\.json|tmj)(?:</code>)?\s*\)?", "", s, flags=re.I)
    s = re.sub(r"Zero Houses, zero Chests, zero Shops[^.<]*\.", "No Houses, Chests, or Shops on this map.", s, flags=re.I)
    s = re.sub(r"<strong>\s*ROM\s*(?:&amp;|&)?\s*:?\s*</strong>", "<strong>Reinforcements:</strong>", s, flags=re.I)
    s = re.sub(r"\s*\(\s*in\s*(?:<code>)?event[\d/]+\.json(?:</code>)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?event[\d/]+\.json(?:</code>)?", "", s, flags=re.I)

    # 4. Normalize shop labels & strip slps['shops'] / shop/[72] / chKey / kind / sub tags
    s = re.sub(
        r"\s*\(\s*(?:<code>)?slps\[['\"]shops['\"]\][^)<]*(?:</code>)?(?:\s*<code>[^)<]*</code>)*\s*(?:,[^)]*)?\)",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"(?:<code>)?slps\[['\"]shops['\"]\](?:\[\d+\])?(?:</code>)?\s*(?:key=\d+\s*(?:-|&gt;|→)+\s*)?", "", s, flags=re.I)
    s = re.sub(r",?\s*(?:<code>)?shop/\[\d+\](?:</code>)?\s*(?:<code>)?key=[\d/]+(?:</code>)?", "", s, flags=re.I)
    s = s.replace("WeaponShop", "Weapon Shop")
    s = s.replace("ItemShop", "Item Shop")
    s = s.replace("SecretShop", "Secret Shop")

    # 5. Strip evType=..., evScene=..., spotCode=..., code=..., chKey=..., chId=..., sub=..., kind=...
    s = re.sub(
        r"\s*\(\s*(?:<code>)?\s*evType\s*=\s*-?\d+(?:\s*,\s*evScene\s*=\s*-?\d+)?\s*(?:</code>)?(?:\s*(?:-|&gt;|→)+\s*(?:</code>)?)?\s*\)?",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"\s*\[\s*(?:<code>)?\s*evType\s*=\s*-?\d+(?:\s*,\s*spot\s+\d+\.\.\d+)?\s*(?:</code>)?\s*\]",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*\(\s*(?:<code>)?spot\s+\d+\.\.\d+(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?spotCode(?:s)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"—\s*ROM\s*<code>spotCode</code>\s*\+\s*Web WoD", "", s, flags=re.I)
    s = re.sub(r"\b(?:evType|evScene|chKey|chId|typeNibble)\s*=\s*-?\d+", "", s, flags=re.I)
    s = re.sub(r",?\s*\b(?:sub|kind)\s*=\s*\d+", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?code=\d+(?:</code>)?\s*\)", "", s, flags=re.I)

    # 6. Replace DIALOGUE msg=... & msg=... leaks
    s = re.sub(
        r"Triggers\s*\(\s*Sasha\s*(?:<code>)?DIALOGUE\s+msg=\d+(?:</code>)?\s*\)",
        "Triggers Sasha's event dialogue",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*(?:<code>)?DIALOGUE\s+msg=\d+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\(\s*msg=[^)]*\)", "", s, flags=re.I)
    s = re.sub(r",?\s*(?:/)?\s*dialogue\s*<code>msg\s+\d+</code>\s*(?:triggers)?", "", s, flags=re.I)
    s = re.sub(r"\(\s*<code>msg\s+\d+</code>\s*\)", "", s, flags=re.I)

    # 7. Strip Web WoD / Web Guides / ROM-verified / MES / SLPS / PG / Gx / [xx] / 0x...
    s = re.sub(r"\s*<em>\s*\(\s*(?:\+\s*)?(?:<code>)?M[BG]1?\d*\.MES(?:\s*\[[^\]]*\])?(?:</code>)?\s*\)\s*</em>", "", s, flags=re.I)
    s = re.sub(r"\s*<em>\s*\(\s*ROM-verified\s*\)\s*</em>", "", s, flags=re.I)
    s = re.sub(r"\s*\(already tracked in\s*//\s*(?:&amp;|&)\s*Web WoD\)", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?(?:Web WoD|Web Guides|FEWiki|Serenes)[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\s*<em>\s*\(\s*(?:Web WoD|Web Guides|note: another WoD page)[^<]*</em>", "", s, flags=re.I)
    s = re.sub(r"<em>\s*\(Note:\s*another WoD[^<]*</em>", "", s, flags=re.I)
    s = re.sub(r"Per\s*<strong>Web Guides\s*(?:&amp;|&)\s*<code>MB\d+\.MES</code>[^:]*</strong>:\s*", "", s, flags=re.I)
    s = re.sub(r"<strong>\s*Web Guides(?:\s*\+\s*<code>[^<]*</code>)*\s*(?:&amp;|&)?\s*</strong>:?\s*", "", s, flags=re.I)
    s = re.sub(r"\bWeb guides\s*\([^)]*\)\s*", "", s, flags=re.I)
    s = re.sub(r"\band\s+Web guides\b", "", s, flags=re.I)
    s = re.sub(r"\bWeb WoD(?:-verified|/FEWiki)?\b", "", s, flags=re.I)
    s = re.sub(r"\bWeb Guides\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:<code>)?M[BG]1?\d*\.MES\s*(?:\[[^\]]*\])?(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\b(?:<code>)?GEVMSG\d+(?:\.\.\d+)?(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\bM[BG]\d+(?:/\d+)*", "", s, flags=re.I)
    s = re.sub(r"\(\s*//\s*(?:&amp;|&)?\s*\)", "", s)
    s = re.sub(r"\b(?:SLPS|SLPS-controlled)\b", "game engine", s)

    # Strip raw array/unit/slot/hex tags
    s = re.sub(r"\(\s*triggering rejection text\s*(?:<code>)?\[\d+\.\.\d+\](?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r",?\s*triggering rejection text\s*(?:<code>)?\[\d+\.\.\d+\](?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\[(\d+)\](?=(?:</a>|</code>|</strong>|\s|,|\.|\)|$))", "", s)
    s = re.sub(r"(?:<code>)?\[\d+(?:\.\.\d+)?\](?:</code>)?", "", s)
    s = re.sub(r"\(\s*<code>\[\d+(?:,\d+)*\]</code>\s*\)", "", s)
    s = re.sub(r"\s*(?:<code>)?\b(?:PG|Group)\s*\d*(?:\[\d+(?:\.\.\d+)?\])?(?:</code>)?", "", s)
    s = re.sub(r"\bG\d{1,2}\b\s*(?:\(\s*Slots[^)]*\))?", "", s)
    s = re.sub(r"\bBL\s+(?=\()", "", s)
    s = re.sub(r"\(\s*checks\s+story\s+flag\s+0x[0-9a-fA-F]+\s*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:flag|flags)\s*(?:<code>)?0x[0-9a-fA-F]+(?:(?:\s*/\s*|,?\s*)0x[0-9a-fA-F]+)*(?:\s+unset)?(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\b(?:checks|checks\s+flag|story\s+flag|flags?)\s*(?:<code>)?0x[0-9a-fA-F]+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?0x[0-9a-fA-F]+(?:</code>)?\s*\)", "", s)
    s = re.sub(r"\b(?:<code>)?0x[0-9a-fA-F]{2,}(?:</code>)?\b", "", s)
    s = re.sub(r"\bCOND\d+\([^)]*\)", "", s)
    s = re.sub(r"\bTurnEv\s+turn=\d+", "", s, flags=re.I)
    s = re.sub(r"\bevtDispatch\b|\bbmDispatch\b|\bscript_region\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:<code>)?C\d{1,3}(?:</code>)?", "", s)
    s = re.sub(r"\(\s*\d+,\s*\d+,\s*100\s*\)", "", s)

    # Clean broken or leftover code/markup artifacts
    s = re.sub(r"<code>\s*</code>", "", s)
    s = re.sub(r"<strong>\s*</strong>", "", s)
    s = re.sub(r"<em>\s*</em>", "", s)
    s = re.sub(r"\(\s*(?:-&gt;|->|:|;|,|/|\+|&amp;)*\s*\)", "", s)
    s = re.sub(r"\(\s*:\s*", "(", s)
    s = re.sub(r"\(\s*/\s*", "(", s)
    s = re.sub(r"\s*/\s*\)", ")", s)
    s = re.sub(r"</strong>\s*:\s*—", "</strong>:", s)
    s = re.sub(r"</strong>\s+:", "</strong>:", s)
    s = re.sub(r"<strong>(Yazam|Eritz)\s*/\s*\1</strong>", r"<strong>\1</strong>", s)
    s = re.sub(r"\b(Eritz|Yazam)\s*/\s*\1\b", r"\1", s)
    s = re.sub(r"\(\s*\(", "(", s)
    s = re.sub(r"\)\s*\)", ")", s)
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\s+([,\.\);:])", r"\1", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    if is_prose:
        s = balance_inline_code_tags(s)
        s = re.sub(r">\s+<", "> <", s)
        s = s.replace("<ul> </ul>", "").replace("<ul></ul>", "")
        s = re.sub(r"<li>\s*(?:</em>)?\s*</li>", "", s)
    return s.strip()


def fix_map1_prose(ch: dict[str, Any]) -> None:
    """Fix Map 1 (19,5) Drawbridge Hint & (16,7) Naval Academy house notes in EN/JA/VI."""
    prose = ch.get("prose") or {}

    en = prose.get("en", "")
    # Fix (19,5) House (drawbridge hint, NOT Sea Fighter)
    en = re.sub(
        r"<li><code>\(19,5\)</code>\s*<strong>House</strong>.*?</li>",
        "<li><code>(19,5)</code> <strong>House</strong>: Villager hint about the southern drawbridge lowering with the tide (no item reward).</li>",
        en,
        flags=re.S,
    )
    # Fix (16,7) House (Naval Academy — teaches Sea Fighter, replaces Item #205 / empty sentinel)
    en = re.sub(
        r"<li><code>\(16,7\)</code>\s*<strong>House</strong>.*?</li>",
        "<li><code>(16,7)</code> <strong>House</strong>: Naval Academy — teaches the <strong>Sea Fighter</strong> skill. Do <strong>NOT</strong> visit with Garo (who already knows how to fight at sea).</li>",
        en,
        flags=re.S,
    )
    # Also fix Step 1 tactical note referencing (19,5) for Sea Fighter -> (16,7)
    en = en.replace(
        "to <code>(19,5)</code> for <strong>Sea Fighter</strong>",
        "to <code>(16,7)</code> for <strong>Sea Fighter</strong>",
    )
    prose["en"] = en

    ja = prose.get("ja", "")
    ja = ja.replace("<strong>Item #205</strong>", "<strong>海戦士</strong>（スキル習得・海軍学校）")
    prose["ja"] = ja

    vi = prose.get("vi", "")
    vi = vi.replace("<strong>Item #205</strong>", "<strong>Chiến binh biển</strong> (Học kỹ năng — Học viện Hải quân)")
    prose["vi"] = vi

    ch["prose"] = prose
    ch["proseHtml"] = en


def build_spot_dialogues(map_id: str | None) -> dict[str, dict[str, Any]]:
    """Extract verified house/event spot dialogue triggers for a chapter's map."""
    if not map_id or map_id == "BM00":
        return {}
    mpath = MAPS_DIR / f"{map_id}.json"
    if not mpath.exists():
        return {}
    mdata = json.loads(mpath.read_text("utf-8"))
    out: dict[str, dict[str, Any]] = {}
    for sp in (mdata.get("interactiveSpots") or []) + (mdata.get("spotEvents") or []):
        fid = sp.get("dialogueFileId")
        vsid = sp.get("verifiedSceneId")
        vsids = sp.get("verifiedSceneIds")
        if not fid or (vsid is None and not vsids):
            continue
        x = sp.get("x")
        y = sp.get("y")
        if x is None or y is None:
            continue
        key = f"{int(x)},{int(y)}"
        scenes = [int(s) for s in (vsids if vsids else [vsid]) if s is not None]
        if scenes:
            out[key] = {
                "fileId": str(fid),
                "sceneIds": scenes,
                "kind": str(sp.get("kind") or "House"),
            }
    return out


def main() -> None:
    wt = json.loads(WT_PATH.read_text("utf-8"))
    chapters = wt.get("chapters") or []
    spot_count = 0

    for ch in chapters:
        prose = ch.get("prose") or {}
        for lang in ("en", "ja", "vi"):
            if isinstance(prose.get(lang), str):
                prose[lang] = clean_text_or_html(prose[lang], is_prose=True)
        ch["prose"] = prose

        if ch.get("id") == "map-1-bm01-arrival-at-wellt":
            fix_map1_prose(ch)
            prose = ch.get("prose") or {}

        if prose.get("en"):
            ch["proseHtml"] = prose["en"]
        elif isinstance(ch.get("proseHtml"), str):
            ch["proseHtml"] = clean_text_or_html(ch["proseHtml"], is_prose=True)

        tactics = ch.get("tactics") or {}
        if isinstance(tactics, dict):
            for lang in ("en", "ja", "vi"):
                if isinstance(tactics.get(lang), str):
                    tactics[lang] = clean_text_or_html(tactics[lang])
            ch["tactics"] = tactics

        for u_list in (ch.get("recruits") or [], ch.get("bosses") or []):
            for ent in u_list:
                notes = ent.get("notes")
                if isinstance(notes, dict):
                    for lang in ("en", "ja", "vi"):
                        if isinstance(notes.get(lang), str):
                            notes[lang] = clean_text_or_html(notes[lang])
                if isinstance(ent.get("note"), dict):
                    for lang in ("en", "ja", "vi"):
                        if isinstance(ent["note"].get(lang), str):
                            ent["note"][lang] = clean_text_or_html(ent["note"][lang])

        sd = build_spot_dialogues(ch.get("mapId"))
        if sd:
            ch["spotDialogues"] = sd
            spot_count += len(sd)
        else:
            ch.pop("spotDialogues", None)

    WT_PATH.write_text(json.dumps(wt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Cleaned {len(chapters)} walkthrough chapters and attached {spot_count} verified spotDialogues.")


if __name__ == "__main__":
    main()
