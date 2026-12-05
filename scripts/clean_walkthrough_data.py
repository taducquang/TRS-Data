#!/usr/bin/env python3
"""
Clean developer/ROM-extraction jargon from static/data/walkthrough.json,
normalize EN/JA/VI guide blocks (turn events, event houses, no duplicated
summary paragraphs), and attach verified map spot dialogue triggers
(`spotDialogues`) from static/data/maps/BM*.json.

Idempotent & repo-relative: safe to re-run at any time.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "static" / "data"
WT_PATH = DATA_DIR / "walkthrough.json"
MAPS_DIR = DATA_DIR / "maps"
CHARS_PATH = DATA_DIR / "characters.json"


def balance_inline_code_tags(text_html: str) -> str:
    """Ensure every <code> inside each HTML block has a matching </code>."""
    parts = re.split(r"(</?(?:li|p|div|h[1-6]|ol|ul|td|th)\b[^>]*>)", text_html)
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


def _replace_turn_event_li(match: re.Match[str]) -> str:
    """Convert raw `turnEvents: [(1, 82), ...]` list items into readable summaries."""
    block = match.group(0)
    plain = re.sub(r"<[^>]+>", " ", block)
    if "Lofal" in plain:
        return "<li><strong>Turn 1 &amp; Story Event:</strong> Map start and Lofal (Raphael) recruitment/survival event on Seize.</li>"
    if "Maerchen" in plain:
        return "<li><strong>Story Event:</strong> Map start and Maerchen encounter/recruitment event triggers.</li>"
    if "Katri" in plain or "Holmes" in plain:
        return "<li><strong>Story Event:</strong> Map start event checking Katri and Holmes.</li>"
    if "Shigen" in plain:
        return "<li><strong>Story Event:</strong> Map start event checking Shigen.</li>"
    if block.startswith("<p>"):
        return "<p>Chapter events trigger on map start and victory.</p>"
    return "<li>Chapter events trigger on map start and victory.</li>"


def clean_text_or_html(text: str, *, is_prose: bool = False) -> str:
    """Strip reverse-engineering jargon while preserving player-facing guide text."""
    if not text:
        return text

    s = text

    # 1. Remove unclosed or closed <details class="ghidra-mini"> blocks & Extractor Notes
    s = re.sub(r'<details class="ghidra-mini">.*?(?:</details>|$)', "", s, flags=re.S)
    s = re.sub(r"<li><em>Extractor Note:</em>.*?</li>", "", s, flags=re.S | re.I)

    # 2. Remove standalone BMxx filenames, .tmj, EVENT*.json, bbin_tables.json
    s = re.sub(r"<p>\s*\(?(?:<code>)?BM\d+\.meta\.json(?:</code>)?\)?:?\s*</p>\s*", "", s, flags=re.I)
    s = re.sub(
        r"<code>BM\d+\.meta\.json</code>\s*lists\s+unused/cutscene\s+spots[^.<]*(?:\([^)]*\))?[^.<]*\.\s*",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*<em>\(\s*;?\s*in\s*<code>BM\d+\.meta\.json</code>\s*\)</em>", "", s, flags=re.I)
    s = re.sub(r"\s*\(?\s*(?:<code>)?(?:BM\d+)?\.(?:meta\.json|events\.json|tmj)(?:</code>)?\s*\)?", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*in\s*(?:<code>)?event[\d/]+\.json(?:</code>)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?(?:EVENT|event)[\*\d/]*\.json(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?event\*\.dat(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*not\s+in\s*\)", "", s, flags=re.I)
    s = re.sub(r"<em>\s*not\s+in\s*\)\s*</em>", "", s, flags=re.I)
    s = re.sub(r"\s*in\s*(?:<code>)?bbin_tables\.json(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\s*in\s*(?:<code>)?bbin(?:_tables)?(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"—\s*confirm\s*with[^<)]*", "", s, flags=re.I)

    # 3. Clean headings & slps.* / interactiveSpots=[] / Gaps notes
    s = re.sub(r"(?:,\s*)*(?:<code>)?\bslps(?:_tables|\.[A-Za-z_]+)(?:</code>)?\)?", "", s, flags=re.I)
    s = re.sub(
        r"\s*\(\s*(?:<code>)?slps\[['\"]shops['\"]\][^)<]*(?:</code>)?(?:\s*<code>[^)<]*</code>)*\s*(?:,[^)]*)?\)",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"(?:<code>)?slps\[['\"]shops['\"]\](?:\[\d+\])?(?:</code>)?\s*(?:key=\d+\s*(?:-|&gt;|→)+\s*)?", "", s, flags=re.I)
    s = re.sub(r",?\s*(?:<code>)?shop/?(?:\[\d+\])?(?:</code>)?\s*(?:<code>)?key=[\d/]+(?:</code>)?", "", s, flags=re.I)
    s = s.replace("WeaponShop", "Weapon Shop").replace("ItemShop", "Item Shop").replace("SecretShop", "Secret Shop")
    s = re.sub(r"<strong>None</strong>\s*(?:<code>)?interactiveSpots=\[\](?:</code>)?\s*\)?\.", "None on this map.", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?(?:ev|tmj)\.spots=\[\](?:</code>)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?interactiveSpots(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*[-—–]?\s*see\s*(?:<strong>)?Gaps(?:</strong>)?[^<\.]*", "", s, flags=re.I)
    s = re.sub(r";\s*see\s*(?:<strong>)?Gaps(?:</strong>)?\)", ")", s, flags=re.I)
    s = re.sub(r"Zero Houses, zero Chests, zero Shops[^.<]*\.", "No Houses, Chests, or Shops on this map.", s, flags=re.I)
    s = re.sub(r"<strong>\s*ROM\s*(?:&amp;|&)?\s*:?\s*</strong>", "<strong>Reinforcements:</strong>", s, flags=re.I)

    # 4. Collapse `Seize_6_12 ((6,12))`, `Weapon Shop_12_2 ((12,2),)` & standalone `House_10_15` / `Door_10_11`
    spot_kinds = r"Seize|Weapon\s*Shop|Item\s*Shop|Secret\s*Shop|House|Chest|Arena|Event|Shop|Village|Church|Guild|Armory|Door"
    s = re.sub(
        rf"(?:<code>)?({spot_kinds})_(\d+)_(\d+)(?:</code>)?\s*\(\s*(?:<code>)?\(\2,\s*\3\)(?:</code>)?\s*,?\s*\)",
        r"<strong>\1</strong> <code>(\2,\3)</code>",
        s,
    )
    s = re.sub(
        rf"(?:<strong>|<code>)*({spot_kinds})_(\d+)_(\d+)(?:</code>|</strong>)*",
        r"<strong>\1</strong> <code>(\2,\3)</code>",
        s,
    )
    # Collapse `ROM (24,1) / (24,22)` dual coordinates in Maps 24 & 30 to just `(24,1)` and bare `ROM (x,y)`
    s = re.sub(
        r"\(\s*(?:<code>)?ROM\s*\((\d+,\s*\d+)\)(?:</code>)?\s*/\s*(?:<code>)?\(\d+,\s*\d+\)(?:</code>)?\s*\)",
        r"(<code>(\1)</code>)",
        s,
        flags=re.I,
    )
    s = re.sub(r"(?:<code>)?ROM\s*\((\d+,\s*\d+)\)(?:</code>)?", r"<code>(\1)</code>", s, flags=re.I)

    # 5. Clean turnEvents / placementGroups / tuple dumps into plain-English labels
    s = re.sub(
        r"<(?:li|p)>(?:<code>)?turnEvents(?:</code>)?:?\s*(?:<code>)?\[(?:\(\d+,\s*\d+\)(?:,\s*)?)+\](?:</code>)?.*?</(?:li|p)>",
        _replace_turn_event_li,
        s,
        flags=re.S | re.I,
    )
    s = re.sub(
        r"<p>(?:<code>)?\[(?:\(\d+,\s*\d+\)(?:,\s*)?)+\](?:</code>)?\.?</p>",
        _replace_turn_event_li,
        s,
        flags=re.S | re.I,
    )
    s = re.sub(
        r"<li><em>\s*\(Note:\s*(?:<code>)?turnEvents(?:</code>)?.*?</li>",
        "",
        s,
        flags=re.S | re.I,
    )
    s = re.sub(
        r"\(\s*(?:<code>)?turnEvents(?:</code>)?\s+trigger\s+(?:<code>)?turn:\s*\d+(?:</code>)?\s*/\s*proximity trigger[^)]*\)",
        "(proximity trigger)",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"\bturn\s+37\s*\(([^)]+)\)",
        lambda m: f"Story Event ({m.group(1)})",
        s,
        flags=re.I,
    )
    s = re.sub(r",\s*turn\s+239\s*", ", ", s, flags=re.I)
    s = re.sub(
        r"(?:<code>)?(?:meta\.)?placementGroups(?:</code>)?\s*:?",
        "<strong>Spawn &amp; Reinforcement Tiles:</strong>",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"(?:<code>)?PlacementGroup\s*\d+(?:\s*(?:&amp;|&)\s*\d+)?(?:</code>)?\s*(?::|both\s+list\s+the\s+7\s+monster\s+positions:)?",
        "<strong>Spawn Tiles</strong>",
        s,
        flags=re.I,
    )
    # Unwrap coordinate tuple lists like `[(9, 1)]` or `[(0, 22), (0, 1)]`
    s = re.sub(r"\[(\(\d+,\s*\d+\)(?:,\s*\(\d+,\s*\d+\))*)\]", r"\1", s)
    s = re.sub(r"\(\s*has\s*(\(\d+,\s*\d+\)[^)]*)\)", r"(spawn tiles \1)", s, flags=re.I)
    s = re.sub(r"<strong>Reinforcement\s*/?\s*Spawn\s*Tiles:?</strong>\s*:\s*", "<strong>Spawn Tiles:</strong> ", s)

    # 6. Strip evType / evScene / spotCode / script opcodes / item id prefixes / (uN)
    s = re.sub(
        r"\s*\(\s*(?:<code>)?\s*evType\s*=\s*-?\d+(?:\s*,\s*evScene\s*=\s*-?\d+)?\s*(?:</code>)?(?:\s*(?:-|&gt;|→)+\s*(?:</code>)?)?\s*\)?",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*\[\s*(?:<code>)?\s*evType\s*=\s*-?\d+(?:\s*,\s*spot\s+\d+\.\.\d+)?\s*(?:</code>)?\s*\]", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?spot\s+\d+\.\.\d+(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?spotCode(?:s)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"—\s*ROM\s*<code>spotCode</code>\s*\+\s*Web WoD", "", s, flags=re.I)
    s = re.sub(r"\b(?:evType|evScene|chKey|chId|typeNibble)\s*=\s*-?\d+", "", s, flags=re.I)
    s = re.sub(r",?\s*\b(?:sub|kind)\s*=\s*\d+", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?(?:sc|spot|code)=\d+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?spot\s+\d+(?:\s*(?:-|&gt;|→)+\s*)?(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?code\s+\d+(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?Sk=\d+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?msg=[\d,\s]+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"(?:,\s*)*<code>\.\.\d+</code>", "", s)
    s = re.sub(r"\btm\s*j\.|\btmj\.", "", s, flags=re.I)

    # Map DIALOGUE / msg / opcodes / item idNN
    s = re.sub(
        r"Triggers\s*\(\s*Sasha\s*(?:<code>)?DIALOGUE\s+msg=\d+(?:</code>)?\s*\)",
        "Triggers Sasha's event dialogue",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s*(?:<code>)?DIALOGUE\s+msg=\d+(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\(\s*msg=[^)]*\)", "", s, flags=re.I)
    s = re.sub(r",?\s*(?:/)?\s*dialogue\s*<code>msg\s+\d+</code>\s*(?:triggers)?", "", s, flags=re.I)
    s = re.sub(r"\s*(?:<code>)?msg\s*\d+(?:\.\.\d+)?(?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\s*\(\s*(?:<code>)?MOVE_UNIT_16\([^)]*\)(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"(?:<code>)?MOVE_UNIT_16\s*(?:-|&gt;|→)+\s*(\(\d+,\s*\d+\))(?:</code>)?", r"moves to \1", s, flags=re.I)
    s = re.sub(r"\bSPAWN_UNIT\s*(\(\d+,\s*\d+\))\s*\+\s*move(?:,\s*\(\d+\))?", r"Spawns at \1", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?IF_COND\s+[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"(?:<code>)?IF_COND(?:</code>)?\s+checks\s+([A-Za-z]+)", r"(requires \1)", s, flags=re.I)
    s = re.sub(r"\bIF_COND\s+0x?[0-9a-fA-F.]+", "", s, flags=re.I)
    s = re.sub(r"\s*\(?(?:when triggered\s*)?\(\s*checks\s+Mintz\s*\)\)?", "", s, flags=re.I)
    s = re.sub(r"\(u1\)", "(1 use)", s)
    s = re.sub(r"\(u(\d+)\)", r"(\1 uses)", s)
    s = re.sub(r"\bid(\d{1,3})\s+", "", s)
    s = re.sub(r"\s*(?:&amp;|&|\+)\s*calls\s*\([a-f0-9]+\)", "", s, flags=re.I)
    s = re.sub(r"\bcalls\s*\([a-f0-9]+\)\s*(?:and|&amp;|&)?\s*", "", s, flags=re.I)
    s = re.sub(r"\(\s*\([a-f0-9]{4}\)\s*\)", "", s, flags=re.I)
    s = re.sub(r",\s*\(0234\)", "", s)
    s = re.sub(r"\bFLAG\s*\d+\s*==\s*\d+", "if Letena is recruited", s, flags=re.I)
    s = re.sub(r"\bLeteena\b", "Letena", s)
    s = re.sub(r"\(\s*\d{6,}\s*\)", "", s)
    s = re.sub(r"\(\s*68\s*\)\s*happens\s*in\s*on\s*", "joins automatically on ", s, flags=re.I)
    s = re.sub(r"\bskills\s*\[\s*\d+\s*([^,\]]+),\s*\d+\s*([^\]]+)\]", r"Skills: \1, \2", s, flags=re.I)
    s = re.sub(r"at\s+\(11,3\)\s+joins\s+automatically", "at (11,3) (joins automatically", s)
    s = re.sub(r"<em>\(\s*per\s+guide\s*\)</em>", "", s, flags=re.I)
    s = re.sub(r"\b(?:<code>)?01018500008901(?:</code>)?", "", s)
    s = re.sub(r"\s*<em>\(\s*web-verified\s*\)</em>", "", s, flags=re.I)
    s = s.replace("corresponds to web-verified ", "").replace("web-verified ", "")

    # Strip remaining Web WoD / Web Guides / MES / hex flags / raw bracket indices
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

    s = re.sub(r"\(\s*triggering rejection text\s*(?:<code>)?\[\d+\.\.\d+\](?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r",?\s*triggering rejection text\s*(?:<code>)?\[\d+\.\.\d+\](?:</code>)?", "", s, flags=re.I)
    s = re.sub(r"\[(\d+)\](?=(?:</a>|</code>|</strong>|\s|,|\.|\)|$))", "", s)
    s = re.sub(r"(?:<code>)?\[\d+(?:\.\.\d+)?\](?:</code>)?", "", s)
    s = re.sub(r"\(\s*<code>\[\d+(?:,\d+)*\]</code>\s*\)", "", s)
    s = re.sub(r"\s*(?:<code>)?\b(?:PG|Group)\s*\d*(?:\[\d+(?:\.\.\d+)?\])?(?:</code>)?", "", s)
    s = re.sub(r"\bG\d{1,2}\b\s*(?:\(\s*Slots[^)]*\))?", "", s)
    s = re.sub(r"\bBL\s+(?=\()", "", s)
    s = re.sub(r"\b0x[0-9a-fA-F]{2,}\b", "", s)
    s = re.sub(r"\bCOND\d+\([^)]*\)", "", s)
    s = re.sub(r"\bTurnEv\s+turn=\d+", "", s, flags=re.I)
    s = re.sub(r"\bevtDispatch\b|\bbmDispatch\b|\bscript_region\b|\bchar-triggered\b", "", s, flags=re.I)
    s = re.sub(r"\b(?:<code>)?C\d{1,3}(?:</code>)?", "", s)
    s = re.sub(r"\(\s*\d+,\s*\d+,\s*100\s*\)", "", s)

    # 7. Strip leftover internal `..` ROM/scene/flag debug notes & convert coordinate ranges
    s = re.sub(r"\(\s*<code>Marlon</code>,\s*<code>\.\.</code>\s*in\)", "(Marlon)", s, flags=re.I)
    s = re.sub(r"\(\s*<code>\.\.</code>\s*\)", "", s)
    s = re.sub(r"\(\s*1,\s*1\.\.15\s*\)", "", s)
    s = re.sub(r"\(\s*Note\s*/\s*/\s*\.\.\d+\s+are dispatched onto Brahd's town houses\s*(?=</li>)", "", s, flags=re.I)
    s = re.sub(r"(?:,\s*<code>,?\s*\.\.\d+</code>)+", "", s)
    s = re.sub(r"\(\s*(?:<code>)?Scenes\s+\d+\.\.[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*Note:\s*Battle/talk\s+Scenes\s+\d+\.\.[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*Exact per-coordinate\s+<code>\d+\.\.\d+</code>[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(leaves the map\s+\d+\.\.\d+\)", "(leaves the map)", s, flags=re.I)
    s = re.sub(r"\(\s*clears flags\s+\d+\.\.\d+[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*<code>\d+\.\.\d+</code>\s*\)", "", s)
    s = re.sub(r"\(\s*(?:<code>)?BM\d+(?:</code>)?\s*\+\s*<code>Scenes\s+\d+\.\.\d+</code>[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?Scenes\s+\d+\.\.\d+(?:</code>)?[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?FLAG\s+\d+\.\.\d+[^)]*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*100% ROM Verified\.\.[^)]*\)", "(ROM verified)", s, flags=re.I)
    s = re.sub(
        r"(?:<code>)?weaponFlags(?:</code>)?\s*Sword/Lance/Axe\?\s*Actually\s+Lance/Axe;\s*Wait\s*(?:<code>)?\[[^\]]*\](?:</code>)?",
        "Lance/Axe",
        s,
        flags=re.I,
    )
    s = re.sub(r"\(\s*<code>700</code>\s*\)\s*\[\s*,\s*<code>spot\s+\d+\.\.\d+</code>\s*\]", "", s, flags=re.I)
    s = re.sub(r"from\s*\(\s*12\.\.15,\s*16\.(?!\d)", "from (12,16)–(15,21).", s)

    # Convert special axis/level ranges
    s = re.sub(
        r"(?:<code>)?x\s*=\s*(\d+)\.\.(\d+),\s*y\s*=\s*(\d+)\.\.(\d+)(?:</code>)?",
        r"<code>(\1,\3)–(\2,\4)</code>",
        s,
    )
    s = re.sub(
        r"\(\s*(?:<code>)?x\s*=\s*11,\s*16,\s*y\s*=\s*7\.\.8(?:</code>)?\s*\)",
        "<code>(11,7)–(11,8)</code> &amp; <code>(16,7)–(16,8)</code>",
        s,
    )
    s = re.sub(
        r"\(\s*(?:<code>)?x\s*=\s*24,\s*y\s*=\s*7\.\.9,\s*13\.\.15(?:</code>)?\s*\)",
        "<code>(24,7)–(24,9)</code> &amp; <code>(24,13)–(24,15)</code>",
        s,
    )
    s = re.sub(r"\(\s*(?:<code>)?x\s*=\s*(\d+)\.\.(\d+)(?:</code>)?\s*\)", r"(columns \1–\2)", s)
    s = re.sub(r"\(\s*(?:<code>)?y\s*=\s*(\d+)\.\.(\d+)(?:</code>)?\s*\)", r"(rows \1–\2)", s)
    s = re.sub(r"Lv\s*(\d+)\.\.(\d+)", r"Lv \1–\2", s)

    # Convert coordinate range notations into clear rectangular `(x1,y1)–(x2,y2)` ranges
    # Format A: `(x1..x2, y1..y2)` -> `(x1,y1)–(x2,y2)`
    s = re.sub(
        r"\(\s*(\d{1,2})\.\.(\d{1,2})\s*,\s*(\d{1,2})\.\.(\d{1,2})\s*\)",
        r"(\1,\3)–(\2,\4)",
        s,
    )
    # Format B: `(x1..x2, y)` -> `(x1,y)–(x2,y)`
    s = re.sub(
        r"\(\s*(\d{1,2})\.\.(\d{1,2})\s*,\s*(\d{1,2})\s*\)",
        r"(\1,\3)–(\2,\3)",
        s,
    )
    # Format C: `(x, y1..y2)` -> `(x,y1)–(x,y2)`
    s = re.sub(
        r"\(\s*(\d{1,2})\s*,\s*(\d{1,2})\.\.(\d{1,2})\s*\)",
        r"(\1,\2)–(\1,\3)",
        s,
    )
    # Format D: `(x1, y1)..(x2, y2)` -> `(x1,y1)–(x2,y2)`
    s = re.sub(
        r"\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)\s*\.\.\s*\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)",
        r"(\1,\2)–(\3,\4)",
        s,
    )

    # Clean empty/broken punctuation left after removals
    for _ in range(2):
        s = re.sub(r"<code>\s*,*\s*</code>", "", s)
        s = re.sub(r"<strong>\s*</strong>", "", s)
        s = re.sub(r"<em>\s*</em>", "", s)
        s = re.sub(r"(?:,\s*)+\)", ")", s)
        s = re.sub(r"\(\s*(?:,\s*)+", "(", s)
        s = re.sub(r",,\s*", ", ", s)
        s = re.sub(r"(\(\s*\d+,\s*\d+\))\s*,\s*\)", r"\1)", s)
        s = re.sub(r"\(<code>(\(\d+,\s*\d+\))</code>\s*,\s*\)", r"(<code>\1</code>)", s)
        s = re.sub(r"<code>(\(\d+,\s*\d+\))</code>\s*,\s*\)", r"<code>\1</code>)", s)
        s = re.sub(r"\(\s*(?:-&gt;|->|:|;|,|/|\+|&amp;)*\s*\)", "", s)
        s = re.sub(r"(?:,\s*)+</h4>", "</h4>", s)
    s = re.sub(r"\(\s*:\s*", "(", s)
    s = re.sub(r"\(\s*/\s*", "(", s)
    s = re.sub(r"\s*/\s*\)", ")", s)
    s = re.sub(r"—\s*/\s*:", "—", s)
    s = re.sub(r"</strong>\s*:\s*—", "</strong>:", s)
    s = re.sub(r"</strong>\s+:", "</strong>:", s)
    s = re.sub(r",\s*</h4>", "</h4>", s)
    s = re.sub(r"\s*[,]+\s*</h4>", "</h4>", s)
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
    en = re.sub(
        r"<li><code>\(19,5\)</code>\s*<strong>House</strong>.*?</li>",
        "<li><code>(19,5)</code> <strong>House</strong>: Villager hint about the southern drawbridge lowering with the tide (no item reward).</li>",
        en,
        flags=re.S,
    )
    en = re.sub(
        r"<li><code>\(16,7\)</code>\s*<strong>House</strong>.*?</li>",
        "<li><code>(16,7)</code> <strong>House</strong>: Naval Academy — teaches the <strong>Sea Fighter</strong> skill. Do <strong>NOT</strong> visit with Garo (who already knows how to fight at sea).</li>",
        en,
        flags=re.S,
    )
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


def build_localized_turns_block(
    map_data: dict[str, Any],
    chars_by_id: dict[int, dict[str, Any]],
    lang: str,
) -> str:
    """Build localized `blk-turns` HTML from verified map turnEvents."""
    turn_events = map_data.get("turnEvents") or []
    if not turn_events:
        return ""

    heading = "ターンイベント・増援" if lang == "ja" else "Sự kiện lượt &amp; Viện binh"
    bullets: list[str] = []
    seen: set[str] = set()

    for te in turn_events:
        kind = te.get("triggerKind")
        turn_val = te.get("turn")
        if kind == 1:
            txt = "<strong>マップ開始時</strong>: 章の導入イベントが発生。" if lang == "ja" else "<strong>Bắt đầu màn</strong>: Sự kiện mở đầu chương."
        elif kind == 4:
            txt = "<strong>拠点制圧</strong>: 拠点制圧でクリアイベント。" if lang == "ja" else "<strong>Chiếm cứ điểm</strong>: Kích hoạt sự kiện hoàn thành màn."
        elif kind == 2:
            txt = "<strong>敵全滅</strong>: 敵を全滅させるとクリアイベント。" if lang == "ja" else "<strong>Tiêu diệt hết địch</strong>: Hoàn thành chương."
        elif kind == 5 and isinstance(turn_val, int):
            txt = (
                f"<strong>第{turn_val}ターン開始時</strong>: 増援・ストーリーイベントが発生。"
                if lang == "ja"
                else f"<strong>Đầu Lượt {turn_val}</strong>: Kích hoạt sự kiện / viện binh."
            )
        elif kind == 3 and isinstance(turn_val, int):
            ch_obj = chars_by_id.get(turn_val)
            cname = html.escape(((ch_obj.get("name") or {}).get(lang) or (ch_obj.get("name") or {}).get("en") or "")) if ch_obj else ""
            if cname:
                txt = (
                    f"<strong>人物イベント</strong>: {cname}の撃破／離脱関連イベント。"
                    if lang == "ja"
                    else f"<strong>Sự kiện nhân vật</strong>: Liên quan đến {cname}."
                )
            else:
                txt = "<strong>ユニット関連イベント</strong>: 特定キャラの離脱・会話イベント。" if lang == "ja" else "<strong>Sự kiện đơn vị</strong>: Kích hoạt khi nhân vật liên quan rút lui / tử trận."
        elif kind == 0:
            txt = "<strong>会話・地点イベント</strong>: マップ上の会話または地点トリガー。" if lang == "ja" else "<strong>Sự kiện nói chuyện / địa điểm</strong>: Kích hoạt khi tương tác hoặc đối thoại."
        else:
            continue

        if txt not in seen:
            seen.add(txt)
            bullets.append(f"<li>{txt}</li>")

    if not bullets:
        return ""
    return f'<div class="sblk blk-turns"><h4>{heading}</h4><ul>{"".join(bullets)}</ul></div>'


def enrich_ja_vi_chapter(
    ch: dict[str, Any],
    map_cache: dict[str, dict[str, Any]],
    chars_by_id: dict[int, dict[str, Any]],
) -> None:
    """Remove duplicated tactics summary paragraph and add localized turns + event spots in JA/VI."""
    prose = ch.get("prose") or {}
    mid = ch.get("mapId")
    spot_dlgs = ch.get("spotDialogues") or {}
    map_data = map_cache.get(mid) if mid and mid != "BM00" else None

    for lang in ("ja", "vi"):
        txt = prose.get(lang)
        if not isinstance(txt, str) or not txt.strip():
            continue

        # 1. Remove duplicated <p><strong>攻略のポイント:</strong> ...</p> / <strong>Chiến thuật đề xuất:</strong>
        strat_label = "攻略のポイント:" if lang == "ja" else "Chiến thuật đề xuất:"
        # If the blk-strat <p>...</p> merely repeats objective + summary, remove that redundant <p>
        strat_match = re.search(rf"<p><strong>{re.escape(strat_label)}</strong>\s*(.*?)</p>", txt, flags=re.S)
        if strat_match:
            inner_strat = html.unescape(strat_match.group(1)).strip()
            obj_val = ((ch.get("objective") or {}).get(lang, "") if isinstance(ch.get("objective"), dict) else "").strip()
            sum_val = ((ch.get("summary") or {}).get(lang, "") if isinstance(ch.get("summary"), dict) else "").strip()
            combined = f"{obj_val} {sum_val}".strip()
            if inner_strat == combined or inner_strat == obj_val or inner_strat == sum_val:
                txt = txt.replace(strat_match.group(0), "")

        # 2. Ensure spotDialogues Houses/Events appear inside blk-loot so JA/VI show dialogue buttons
        if spot_dlgs:
            missing_lis: list[str] = []
            for coord, sd in spot_dlgs.items():
                if f"({coord})" in txt:
                    continue
                kind = sd.get("kind") or "Event"
                if kind not in ("House", "Event", "Church", "Village"):
                    continue
                if lang == "ja":
                    desc = "イベント・会話発生" if kind == "Event" else "民家会話イベント"
                    klabel = "イベント" if kind == "Event" else kind
                else:
                    desc = "Sự kiện hội thoại" if kind == "Event" else "Nhà dân / Hội thoại sự kiện"
                    klabel = "Sự kiện" if kind == "Event" else "Nhà dân"
                missing_lis.append(f"<li><code>({coord})</code> {html.escape(klabel)}: {desc}</li>")

            if missing_lis:
                if "blk-loot" in txt:
                    txt = re.sub(
                        r'(<div class="sblk blk-loot"><h4>.*?</h4><ul>)(.*?)(</ul></div>)',
                        lambda m: f"{m.group(1)}{m.group(2)}{''.join(missing_lis)}{m.group(3)}",
                        txt,
                        count=1,
                        flags=re.S,
                    )
                else:
                    loot_h = "宝箱・民家・ショップ" if lang == "ja" else "Rương báu, Nhà dân &amp; Cửa hàng"
                    txt += f'<div class="sblk blk-loot"><h4>{loot_h}</h4><ul>{"".join(missing_lis)}</ul></div>'

        # 3. Add localized blk-turns if missing & map has turnEvents
        if map_data and "blk-turns" not in txt:
            turns_blk = build_localized_turns_block(map_data, chars_by_id, lang)
            if turns_blk:
                txt += turns_blk

        prose[lang] = txt

    ch["prose"] = prose


def build_spot_dialogues(map_data: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Extract verified house/event spot dialogue triggers for a chapter's map."""
    if not map_data:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for sp in (map_data.get("interactiveSpots") or []) + (map_data.get("spotEvents") or []):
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
    chars_list = json.loads(CHARS_PATH.read_text("utf-8"))
    chars_by_id = {int(c["id"]): c for c in chars_list}

    map_cache: dict[str, dict[str, Any]] = {}
    for mp_path in sorted(MAPS_DIR.glob("BM*.json")):
        if mp_path.stem == "BM00":
            continue
        map_cache[mp_path.stem] = json.loads(mp_path.read_text("utf-8"))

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

        mid = ch.get("mapId")
        sd = build_spot_dialogues(map_cache.get(mid) if mid else None)
        if sd:
            ch["spotDialogues"] = sd
            spot_count += len(sd)
        else:
            ch.pop("spotDialogues", None)

        enrich_ja_vi_chapter(ch, map_cache, chars_by_id)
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

    WT_PATH.write_text(json.dumps(wt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Cleaned {len(chapters)} walkthrough chapters and attached {spot_count} verified spotDialogues.")


if __name__ == "__main__":
    main()
