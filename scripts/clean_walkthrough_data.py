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
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from walkthrough_i18n_data import WALKTHROUGH_I18N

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

    # 7b. Global cleanup of remaining AI/flag/bytecode/source jargon & DROP tags across all 46 chapters
    # Strip "reused from the earlier Oaks map" & broken "Nonehas 0 interactive spots!"
    s = re.sub(
        r"<p>\s*Nonehas\s*(?:<code>)?0(?:</code>)?\s*interactive spots!\)\s*(?:\.\s*<em>\(Note:\s*(?:<code>)?\s*contains Oaks Mayor[^<]*(?:</code>)?\s*</em>(?:</code>)?|\.)?\s*</p>",
        "<p>No Houses, Villages, Chests, Shops, or Arenas on this map.</p>",
        s,
        flags=re.S | re.I,
    )
    s = re.sub(r"<em>\(Note:\s*<code>\s*contains Oaks Mayor.*?</em>(?:</code>)?", "", s, flags=re.S | re.I)

    # Normalize DROP tags into clean player-facing "(drops)" text
    s = re.sub(r"\(\s*(?:<code>)?DROP(?:</code>)?\s*,\s*([^)]+?)\s*\)", lambda m: f"<em>(drops, {m.group(1).rstrip('!')})</em>", s)
    s = re.sub(r"<code>([^<]+?)\s*\((\d+)\)\s*\(DROP\)</code>", r"\1 (\2 uses, <em>drops</em>)", s)
    s = re.sub(r"<code>([^<]+?)\s*\(DROP\)</code>", r"\1 <em>(drops)</em>", s)
    s = re.sub(r"<code>([^<]+?)\s+DROP</code>", r"\1 <em>(drops)</em>", s)
    s = re.sub(r"\(\s*(?:<code>)?DROP(?:</code>)?\s*\)", " <em>(drops)</em>", s)
    s = re.sub(r"<strong>DROP\s+(?:<code>)?([^<]+)(?:</code>)?</strong>", r"<strong>drops \1</strong>", s)

    # Normalize stat key=val snippets & @coords
    s = re.sub(r"\batk=(\d+)\s+hit=(\d+)\s+wt=(\d+)\s+rng=([\d\-–]+)", r"Atk \1, Hit \2, Wt \3, Rng \4", s, flags=re.I)
    s = re.sub(r"\batk=(\d+)\s+hit=(\d+)\s+wt=(\d+)", r"Atk \1, Hit \2, Wt \3", s, flags=re.I)
    s = re.sub(r"\batk=(\d+)\s+hit=(\d+)", r"Atk \1, Hit \2", s, flags=re.I)
    s = re.sub(r"\batk=(\d+)\s+rng=([\d\-–]+)", r"Atk \1, Rng \2", s, flags=re.I)
    s = re.sub(r"\bfrom\s+@(\(\d+,\s*\d+\))", r"from \1", s)
    s = re.sub(r"\bat\s+@(\(\d+,\s*\d+\))", r"at \1", s)
    s = re.sub(r"@(\(\d+,\s*\d+(?:\)–\(\d+,\s*\d+)?\))", r"\1", s)

    # Strip FE WoD / WoD / RRPG / game engine / extractor notes & raw IDs
    s = re.sub(r"<li><em>\(Extractor artifacts.*?</li>", "", s, flags=re.S | re.I)
    s = re.sub(r"<em>\(Note\s*(?:<code>)?t=\d+[^<]*extractor artifact\.?\)</em>", "", s, flags=re.S | re.I)
    s = re.sub(r"\s*\(FE\s*WoD notes enemies stay passive until provoked\s*/\s*conditional movement!?\)", " (many initial enemies remain passive until provoked)", s, flags=re.I)
    s = re.sub(r"\s*\(\s*FE\s*WoD(?:/RRPG)?(?:\s*confirmed)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*\((?:RRPG)\)", "", s, flags=re.I)
    s = re.sub(r"\s*\+\s*WoD!?", "", s)
    s = re.sub(r"\s*\+\s*SE house FE WoD!?", " &amp; SE house", s)
    s = re.sub(r"\b(?:rrpg\.jp\s*/\s*)?(?:FE\s*WoD/RRPG|FE\s*WoD|Web-Cited|RRPG)\b[:\s]*", "", s)
    s = re.sub(r"\s*(?:\(?ai=0\s+Armors|\bai=0\b)", lambda m: "(stationary Armors" if "Armors" in m.group(0) else "passive", s)
    s = re.sub(r"\s*with\s*(?:<code>)?ai=\d+(?:</code>)?", "", s)
    s = re.sub(r"\s*\(\s*(?:<code>)?aiTarget=\d+(?:</code>)?\s*\)", "", s)
    s = re.sub(r"\s*No drops flagged\.?\s*(?:<code>\.</code>)?", "", s)
    s = re.sub(r"\s*\(\s*(?:<code>)?req verification(?:</code>)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\s*\(exact turn table in game engine\)\.?", "", s, flags=re.I)
    s = re.sub(r"\(Earth Saint, etc\.\)", "(Earth Saint, Gale)", s)
    s = re.sub(r"\bleaves the map\s*(?:\(\d+\)|\d+\b)", "leaves the map", s)
    s = re.sub(r"\b(?:Swarm|Nosferatu|Tumahann)\s+id\d{2,3}\b", lambda m: m.group(0).split()[0], s)
    s = re.sub(r",\s*<code>\.\.</code>\s*", " ", s)
    s = re.sub(r"<code>\.\.</code>", "", s)
    s = re.sub(r"\s*\[\s*(?:<code>)?spot\s+\d+(?:</code>)?\s*\]", "", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?spot\s+\d+\s*(?:-|&gt;|→)+\s*(?:</code>)?\s*([^)]+)\)", r"(\1)", s, flags=re.I)
    s = re.sub(r"\(\s*(?:<code>)?\d+\s*(?:-|&gt;|→)+\s*(?:</code>)?\s*\)", "", s)
    s = re.sub(r"(\(\d+,\s*\d+\))\s*/\s*\(\d+,\s*\d+\)", r"\1", s)
    s = re.sub(r"\b0x[0-9a-fA-F]{2,}\b|\b01090400000400\b", "", s)
    s = re.sub(r"\bADD_ALLY\(\d+\)(?:\s*\(\d+\))?", "adds Lina to your party", s)
    s = re.sub(r"\bCL\d+\b", "", s)
    s = re.sub(r"\(\s*faction\s+\d+(?:\s+Civilian)?\s*\)", "", s, flags=re.I)
    s = re.sub(r"\(\s*\[0,\s*1,\s*513\]\s*\)", "", s)
    s = re.sub(r"\s*\(\s*<code>\s*tgt=\d+\s*</code>\s*\)", "", s, flags=re.I)
    s = re.sub(r"\btgt=\d+\s*", "", s, flags=re.I)
    s = re.sub(r"\(\s*Scenes\s+[\d,\s/]+\)", "", s, flags=re.I)
    s = re.sub(r"\bScenes\s+[\d,\s/]+", "", s, flags=re.I)
    s = re.sub(r"<code>\.</code>", "", s)
    s = re.sub(r",\s*<code>\s*432\s*</code>", "", s)
    s = re.sub(r"\(<code>shop</code>\)", "(Secret Shop)", s, flags=re.I)

    # Clean mangled spacing & stray punctuation left by earlier cleanup
    s = s.replace("if if Letena", "if Letena")
    s = s.replace("=(", "(").replace(",=(", ", (").replace("from(16 ", "from (16) ")
    s = s.replace("<strong>Spawn Tiles</strong>defines", "<strong>Spawn Tiles:</strong> defines")
    s = s.replace("<strong>Spawn Tiles</strong>has", "<strong>Spawn Tiles:</strong> has")
    s = s.replace("<strong>Spawn Tiles</strong> ", "<strong>Spawn Tiles:</strong> ")
    s = re.sub(r"\s*\(checks\s+Mintz\)?|\bchecks\s+Mintz\b", "", s, flags=re.I)

    # Unwrap all remaining <code> tags in prose after coordinate/item cleanup
    if is_prose:
        s = s.replace("<code>", "").replace("</code>", "")
        s = re.sub(r"<p>\s*</p>", "", s)
        s = re.sub(r"<li>\s*(?:</em>|</strong>)?\s*</li>", "", s)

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
        r"<li>(?:<code>)?\(19,5\)(?:</code>)?\s*<strong>House</strong>.*?</li>",
        "<li>(19,5) <strong>House</strong>: Villager hint about the southern drawbridge lowering with the tide (no item reward).</li>",
        en,
        flags=re.S,
    )
    en = re.sub(
        r"<li>(?:<code>)?\(16,7\)(?:</code>)?\s*<strong>House</strong>.*?</li>",
        "<li>(16,7) <strong>House</strong>: Naval Academy — teaches the <strong>Sea Fighter</strong> skill. Do <strong>NOT</strong> visit with Garo (who already knows how to fight at sea).</li>",
        en,
        flags=re.S,
    )
    en = en.replace(
        "to (19,5) for <strong>Sea Fighter</strong>",
        "to (16,7) for <strong>Sea Fighter</strong>",
    )
    en = en.replace(
        "to <code>(19,5)</code> for <strong>Sea Fighter</strong>",
        "to (16,7) for <strong>Sea Fighter</strong>",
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
                missing_lis.append(f"<li>({coord}) {html.escape(klabel)}: {desc}</li>")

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

        # 3. Replace / insert full localized blk-turns & blk-strat from WALKTHROUGH_I18N
        wt_i18n = (WALKTHROUGH_I18N.get(ch.get("id") or "") or {}).get(lang)
        if wt_i18n:
            # Separate concise Objective/Summary card cleanly from tactical steps
            txt = re.sub(
                r'<div class="sblk (?:blk-strat|blk-rom)">(<h4>(?:勝利・敗北条件|Điều kiện Thắng))',
                r'<div class="sblk">\1',
                txt,
            )
            txt = re.sub(r'<div class="sblk blk-turns">.*?</div>', "", txt, flags=re.S)
            txt = re.sub(
                r'<div class="sblk blk-strat"><h4>(?:攻略手順|Hướng dẫn Chiến thuật).*?</div>',
                "",
                txt,
                flags=re.S,
            )
            txt += f'<div class="sblk blk-turns">{wt_i18n["turns"]}</div>'
            txt += f'<div class="sblk blk-strat">{wt_i18n["strat"]}</div>'
        elif map_data and "blk-turns" not in txt:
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


def polish_specific_chapters(ch: dict[str, Any]) -> None:
    """Fix specific mangled HTML fragments, internal turn IDs, and tile/flag notes across chapters."""
    cid = ch.get("id") or ""
    prose = ch.get("prose") or {}
    en = prose.get("en", "")
    if not en:
        return

    # 1. Replace internal engine event IDs (`turn 37`, `turn=37`, `turn 252`, etc.) globally in EN
    en = re.sub(r"\bBM(00|01/02|01|09|10|13|16|19|27|28|61|69|76|79|103|104|106)\b", lambda m: {
        "00": "Prologue",
        "01/02": "Maps 1–2",
        "01": "Map 1",
        "09": "unused Marl Harbor",
        "10": "Map 10",
        "13": "Map 24",
        "16": "Route 26A",
        "19": "Route 26B",
        "27": "Final Chapter",
        "28": "Map 25",
        "61": "Map 11",
        "69": "Map 16",
        "76": "Map 30",
        "79": "Map 31",
        "103": "Map 23",
        "104": "Map 15",
        "106": "Map 13",
    }[m.group(1)], en)

    # 2. Targeted clean rewrites for mangled bullets found across chapters
    replacements: dict[str, list[tuple[str, str]]] = {
        "interlude-wellt-palace-first-pick-post-map-1-pre-map-2": [
            (r"<li><strong>Raffin &amp; Esther Join \([^)]*\):</strong>.*?</li>",
             "<li><strong>Raffin &amp; Esther Join (Pre-Map 2):</strong> <strong>Raffin</strong> (Commando Knight) and <strong>Esther</strong> (Rook Knight, Count Marlon's daughter) join before Map 2 begins.</li>"),
        ],
        "map-2-bm02-subduing-the-bandits": [
            (r"<li><strong>Turns 5 &amp; 6,\(10,4\),\(22,7\) &amp; \(1,13\)–\(1,15\) match:",
             "<li><strong>Turns 5 &amp; 6</strong> at (10,4), (22,7) &amp; (1,13)–(1,15):"),
        ],
        "map-5-bm05-beyond-the-legend": [
            (r" <em>\(Note t=263[^<]*\)</em>", ""),
            (r"<li><strong>Zieg</strong> \(10,7\), Shadow Knight Dark Knight Lv 5\): <strong>Runan talks to Zieg</strong> mid-map <em> Civilian, Mage Lv1 toward Enteh, Wind \(44\), Miracle Charm \(1\): <strong>Enteh talks to Maruju</strong> OR keep Maruju alive through Clear \(unconditionally runs \(7\)!\)\.</li>",
             "<li><strong>Zieg</strong> (10,7), Dark Knight Lv 5: Have <strong>Runan talk to Zieg</strong> mid-map to recruit him.</li><li><strong>Maruju</strong> (Mage Lv 1, Wind (44), Miracle Charm (1)): Moves toward Enteh — have <strong>Enteh talk to Maruju</strong> or keep him alive until chapter clear.</li>"),
        ],
        "interlude-port-torus-first-party-split-post-map-8-pre-map-9": [
            (r"<li><strong>Party Split 1[^<]*</strong>.*?<ul>",
             "<li><strong>Party Split 1 (Port Torus):</strong><ul>"),
            (r"<li>\s*removes Neuron,",
             "<li>Runan travels to Port Torus, "),
            (r"triggers <strong>Division 1 \+\)</strong>",
             "triggering <strong>Party Split 1</strong>"),
            (r"<strong>Marl Harbor \(unused Marl Harbor 20x24,\s*— Town Stop for Runan Pre-Map 9\):</strong><ul><li> spawns <strong>Meriel</strong>",
             "<strong>Marl Harbor (Town Stop for Runan Pre-Map 9):</strong><ul><li><strong>Meriel</strong> joins automatically"),
            (r"\(is empty 0 records\) shows Marl Harbor also holds shops \(key=123 -&gt;\s*([^)]+)\), an Arena \(9,11\), and unused unused Marl Harbor battle/house spots[^<]*",
             r"Marl Harbor also holds shops (\1) and an Arena at (9,11)."),
        ],
        "map-9-bm90-not-bm09-two-paths": [
            (r"<strong>NW \(1,2\)–\(1,6\)</strong> \( and <strong>SW beach \(1,15\)–\(4,16\)</strong> \(",
             "<strong>NW (1,2)–(1,6)</strong> and <strong>SW beach (1,15)–(4,16)</strong>"),
            (r"\(20,13\)\s*<strong>", "(20,13)</strong> ("),
        ],
        "map-10-bm10-freedom-and-justice": [
            (r"she is kidnapped \(65\) removes her temporarily;\s*</strong>\),\s*allowing",
             "she is kidnapped and leaves your party temporarily, allowing"),
            (r"in <strong>Map 14 with the Dance skill</strong>",
             "in <strong>Map 14</strong> with the <strong>Dance</strong> skill"),
        ],
        "map-12-the-youth-from-brahd-mars-harbor": [
            (r"<li><em>Terrain note</em>:.*?</li>",
             "<li><em>Terrain note:</em> Watch the drawbridge tiles at the top of the map and the extra harbor spot at (3,9).</li>"),
        ],
        "map-13-the-sea-serpent-of-senay": [
            (r"<li>:\s*26 non-zero trigger tiles \(.*?</li>",
             "<li>Board across the four gangplank tiles at (11,7), (16,7), (11,8), and (16,8) to fight across the enemy deck line (6,2)–(22,5).</li>"),
            (r"<li>tile 4 \(4 gangplank/drawbridge tiles at.*?\)\.?</li>", ""),
        ],
        "map-14-holmes-the-hero-town-of-oaks": [
            (r"<strong>Shigen vs\. Vega Duel / Support\s*</strong>:\s*At turn=37 \(or map script hook\), if Shigen, Vega, and Krishna are active with, triggers granting",
             "<strong>Shigen vs. Vega Duel / Support:</strong> If Shigen, Vega, and Krishna are deployed together, an in-map scene grants"),
            (r"\(plus unused tile 6 spots [^)]+\)", ""),
        ],
        "map-15-the-oasis-brahd": [
            (r"<strong>Secret Shop</strong> \(— accessed with.*?\(15,17\):",
             "<strong>Secret Shop</strong> (requires <strong>Guild Key</strong> — hidden desert tiles at (14,10), (6,17), (15,17)):"),
        ],
        "map-18-the-black-forest": [
            (r"<li><em>Terrain Secret Spot</em>:.*?</li>",
             "<li><em>Hidden Spot</em> <strong>(12,16)</strong>: Step on the hidden tile for secret shop access (Physic, Javelin, Long Bow, Thunder Sword).</li>"),
            (r"along y=1 \([^)]+\)", "along row 1 at (3,1), (6,1), (9,1), (19,1)"),
        ],
        "map-20-frontier-battle": [
            (r"<li>Lava / volcano / wasteland tiles \(.*?\) dominate the map!</li>",
             "<li>Volcanic wasteland and lava terrain dominate the central battlefield — bring flyers or foot units with good mobility.</li>"),
        ],
        "map-22-old-general-zachariah": [
            (r"<em>\(ROM checks char 25 alive/status for vs 1413 and -&gt; leaves the map; — <strong>flag/deploy handling needs </strong>;\s*confirm.*?\.\)</em>",
             "<em>(Joins automatically outside the central building at map start.)</em>"),
            (r"\(BL y = 23 - y\)", ""),
            (r"<li>TurnEv:.*?</li>",
             "<li><strong>Map Start &amp; Boss Events:</strong> Lionheart–Zachariah opening check and Zachariah defeat/recruitment on victory.</li>"),
            (r"<strong>Zachariah</strong>: <strong>Joins upon clearing Map 22</strong> \([^)]+\) -&gt; \(\d+\) adds Zachariah to party as, General Lv23!\)\.",
             "<strong>Zachariah</strong>: <strong>Joins upon clearing Map 22</strong> as a General Lv 23 if Lionheart is alive."),
            (r"<strong>Zachariah</strong>: <strong>Joins upon clearing Map 22</strong> \(checks Lionheart alive;.*?General Lv23!\)\.",
             "<strong>Zachariah</strong>: <strong>Joins upon clearing Map 22</strong> as a General Lv 23 if Lionheart is alive."),
        ],
        "map-23-tears-of-the-maiden": [
            (r"<li><strong>Narcus &amp; Bud:</strong>.*?</li>",
             "<li><strong>Narcus &amp; Bud:</strong> On Turn 6 (if Narcus was recruited earlier and Rishel is alive), <strong>Narcus</strong> appears at (18,0) to speak with Holmes, then <strong>Bud</strong> appears at (12,1); both move to (18,1)–(19,1) before Narcus departs until Chapter 25.</li>"),
            (r"<li><strong>Start / Clear:</strong>:.*?</li>",
             "<li><strong>Start / Clear:</strong> Map intro and victory events.</li>"),
            (r"<li><strong>Boss Fight:</strong>.*?</li>",
             "<li><strong>Boss Fight:</strong> Battle dialogue when engaging Ahab.</li>"),
            (r"<li><strong>Turn 6:</strong>.*?</li>",
             "<li><strong>Turn 6:</strong> Narcus &amp; Bud event scene (if conditions are met).</li>"),
            (r"<li><strong>Reinforcements[^<]*</strong>.*?</li>",
             "<li><strong>Reinforcements:</strong> Dragon Riders (Lv 12, Pilum / Lance) and Horsemen (Lv 12, Steel Bow) reinforce from (9,3)–(11,3), (19,15)–(19,18), and (1,1)–(2,2).</li>"),
            (r"from \(16 already have 3 Dragon Riders\)\.", "and northern approaches."),
            (r"\(passive Armors", "(stationary Armors"),
            (r"Skills: Earth Saint, Gale \(Earth Saint, Gale\)", "Skills: Earth Saint, Gale"),
            (r"Use terrain \(10,5\) and forest/castle walls\) to funnel Armors \(Armor Killer Knight !\)\.",
             "Use the terrain around (10,5) and the forest/castle walls to funnel Armors (watch for Armor Killer Knights)."),
        ],
        "map-24-the-river-of-leeve-leeve-river": [
            (r"\(\s*lowers bridge\)", "(lowers drawbridge)"),
        ],
        "map-25-desert-storm": [
            (r"<em>\(only spawns/flies to \(22,22\) in if FLAG 1033 is ON — i\.e\., Letena prerequisites met!\)</em>",
             "<em>(Only spawns and flies to (22,22) if the Letena prerequisites from earlier chapters were met.)</em>"),
            (r"<li>Spawns on map \(\(13,18\) if previously recruited \(Turn 2 checks FLAG 1033 &amp; — exact talk trigger flag needs\)\.",
             "<li>Spawns at (13,18) on Turn 2 if previously recruited."),
            (r"Spawns on map \(13,18\) if previously recruited \(Turn 2 checks FLAG 1033 &amp; — exact talk trigger flag needs\)\.",
             "Spawns at (13,18) on Turn 2 if previously recruited."),
            (r"Standing Narcus/thief per Check spots recovers ★Member Key if missing \(: wait 2 tiles right of Narcus\)\.",
             "Step on the hidden sand tiles near Narcus (or Wait 2 tiles right of him) to recover the <strong>★Member Key</strong> if missed earlier."),
            (r"\(setting <strong>FLAG 573 = 1</strong> — if Letena is recruited when Kreiss visits, plays rejection!\)",
             "(which permanently locks out Letena even if Kreiss later visits the house!)"),
            (r"\(FLAG 558=0, 573=0, 559=1\)", "(Letena survival event)"),
            (r"<strong>Golem Golem Staff</strong>", "<strong>Golem Staff</strong>"),
            (r"<li><strong>Rebecca joins IF:</strong> if Letena is recruited \(in\)\. Spawns <strong>Rebecca</strong> \(Priest Lv3, Skills: Summon, <strong>Golem Staff</strong>, Heal\)\. <em>\(Anyone can visit \(7,22\) for Rebecca if 1033 == 0\.\)</em></li>",
             "<li><strong>Rebecca (Alternative):</strong> If Letena's prerequisites were <em>not</em> met, any unit can visit the house at (7,22) to recruit <strong>Rebecca</strong> (Priest Lv3, Summon, <strong>Golem Staff</strong>, Heal).</li>"),
            (r"<strong>Seize North Castle \(24,2\)\s*\(tempFlag 1200 == 0\):</strong> Plays (?:REQ_FLAG)?\(365\) -&gt;",
             "<strong>Seize North Castle (24,2):</strong> Triggers northern victory -&gt;"),
            (r"<strong>Seize South Castle \(22,21\)\s*\(tempFlag 1200 != 0\):</strong> Clears FLAG 561=0, plays (?:REQ_FLAG)?\(379\) \(if Arkis alive, triggers Arkis Lina-hostage departure!\)",
             "<strong>Seize South Castle (22,21):</strong> Triggers southern victory (if Arkis is alive, Lina is taken hostage)"),
            (r"\(setting\s+Letena is recruited", "(if Letena is recruited"),
        ],
        "map-26a-ghost-operation": [
            (r"\(note triggers 43, 187, 188\)", ""),
            (r"note thieves move toward chests/exit first!?", "Thieves move toward the chests and exit first."),
        ],
        "map-26b-the-black-scion": [
            (r"<strong>Boss ☆Lukuud:</strong>:\s*\.", "<strong>Boss ☆Lukuud:</strong> Obtained when Vega or Julia fights/defeats the boss."),
        ],
        "map-27-the-lion-of-the-sea": [
            (r"Guards NW deck \(5,4\)\s*\(\(5,4\)\.", "Guards the NW deck at (5,4)."),
        ],
        "map-28-the-naval-battle-of-granada": [
            (r" <em>\(Note: has another Challan = Shion Lv25 on Map 29[^)]*\)</em>", ""),
            (r"<li>:\s*\(Start: Holmes\), turn=135: \(Praeva defeat/clear\)\.</li>",
             "<li><strong>Start / Clear:</strong> Map start (Holmes) and victory event upon defeating Praeva.</li>"),
        ],
        "map-29-flag-of-the-sea-lion": [
            (r"Checks Shion \(133\) alive \(\) -&gt; Theodora \(78\) spawns \(7,0\)",
             "If Shion is alive, Theodora arrives at (7,0)"),
            (r"\(etc\.\) / triggers <strong>Krishna Dakruon departure flag</strong> \(FLAG 1452=0 / FLAG 1327 check -&gt;",
             "to Hide Hunter and prepares Krishna's Dakruon event ("),
            (r"\(\s*\(moves to \(7,0\) &amp; leaves the map\)\)", "(all move to (7,0) and withdraw)"),
        ],
        "map-30-the-legendary-swordsman": [
            (r"<strong>House</strong> \(16,20\) \(\(16,20\), 1345\):",
             "<strong>House</strong> (16,20):"),
            (r"Skill ID 1 = Dragon Saint \(竜聖の技\) <em>\(verified Yoda/Temujin/Golgoda &amp; SE house!\)</em>",
             "Teaches the <strong>Dragon Saint</strong> (竜聖の技) skill."),
            (r"<strong>Other House \(<strong>House</strong> \(7,9\), \(7,9\)\):</strong>",
             "<strong>House (7,9):</strong>"),
        ],
        "map-31-traitor": [
            (r"<strong>Reinforcements:</strong> Story Event \(intro: Holmes/Shigen learn dark troops ambush; sets Zieg state\), turn 12 \(Sierra spawn / Kate departure\), \(Nebka withdraws to \(25, 4\)\. Note <strong>Spawn Tiles:</strong> defines",
             "<strong>Story &amp; Turn Events:</strong> Map start (Holmes &amp; Shigen discover the ambush), Turn 12 (Sierra arrives / Kate departs), and Nebka withdraws to (25, 4) after combat. <strong>Spawn Tiles</strong> define"),
        ],
        "map-32-temple-of-salia": [
            (r"<strong>Reinforcements:</strong> turn 37 \(map intro checking\), turn 37 \(Seize victory\)\.",
             "<strong>Story Events:</strong> Map intro and victory cutscene on Seize."),
        ],
        "map-33-sacred-sword-salia": [
            (r"<strong>Reinforcements:</strong> turn 37 \(Clarice warns Holmes about the dormant sword of Salia inside the temple\), turn 37 \(Holmes extracts Salia Sword\)\.",
             "<strong>Story Events:</strong> Clarice warns Holmes about the dormant sword inside the temple; Holmes awakens ★Agneyastra upon victory."),
        ],
        "map-34-total-war": [
            (r"Wardblade\(16 uses\), Miracle Charm,\s*\)\.", "Wardblade (16 uses), Miracle Charm)."),
            (r"<li>turn 10: Hagar spawns at \(20, 3\)\.</li>",
             "<li><strong>Turn 10:</strong> Hagar spawns at (20, 3).</li>"),
            (r"<li>turn 143: Ernst defeat dialogue \(212\)\.</li>",
             "<li><strong>Boss Defeat:</strong> Ernst defeat dialogue on clearing his line.</li>"),
        ],
        "map-35-julius": [
            (r"Julius's AI \(\) leaves his post to chase/fight them! Wait until he switches weapons or chip him during his descent while preventing him from healing off ★Canaan Spear",
             "Julius leaves his post to chase them — engage him during his descent while preventing him from healing with <strong>★Canaan Spear</strong>"),
            (r"<li>turn 1: Julius sends Theodora back to Canaan/Annan \(461\),",
             "<li><strong>Turn 1:</strong> Julius sends Theodora back to Canaan,"),
            (r"<li>turn 2:", "<li><strong>Turn 2:</strong>"),
            (r"<li>turn 3:", "<li><strong>Turn 3:</strong>"),
            (r"<li>turn 63: Removes reinforcements, Theodora \(24, 6\) brings news \(731/481/482\), <strong>Julius retreats\s*</strong>, and Runan claims victory!</li>",
             "<li><strong>Victory Event:</strong> Theodora returns at (24, 6) with urgent news, reinforcements withdraw, Julius retreats, and Runan claims victory!</li>"),
        ],
        "map-36-city-of-love-sorrow": [
            (r"transformed into <strong>Muse</strong> \(<strong>Lv 1 Mist Dragon</strong>,\s*, ★Fierce Breath, ★Breath, ★Dragon Skin\) as an <strong>Ally</strong> unit to duel/occupy Rakis\. <em>\(If Muse dies -&gt; turn 252 -&gt; Game Over!\)</em>",
             "transformed into <strong>Muse</strong> (<strong>Lv 1 Mist Dragon</strong>, ★Fierce Breath, ★Breath, ★Dragon Skin) as an <strong>Ally</strong> unit to occupy Rakis. <em>(If Muse falls, it is Game Over!)</em>"),
            (r"in the end cutscene \(273\)", "in the end cutscene"),
            (r"at \(18,7\), \(16,2\), \(18,18\), \(6,2\), \(18,14\) \+ <strong>Muse \(\)</strong>\.",
             "at (18,7), (16,2), (18,18), (6,2), (18,14) along with <strong>Muse</strong>."),
            (r"<li>turn 1:", "<li><strong>Turn 1:</strong>"),
            (r"<li>turn 251: End of 5-turn survival / Rakis event — Sennet arrives \(510 -&gt; \"Ring of Annan\"\),",
             "<li><strong>End of 5-Turn Survival:</strong> Sennet arrives (\"Ring of Annan\" scene),"),
            (r"<li>turn 252: If Muse dies -&gt; Game Over\.</li>",
             "<li><strong>Defeat Condition:</strong> If Muse dies -&gt; Game Over.</li>"),
            (r"targets <strong>Muse\s*</strong>, while <strong>Muse's survival is mandatory</strong> \(turn 252 = Game Over\)\.",
             "targets <strong>Muse</strong>, whose survival is mandatory (Game Over if Muse falls)."),
        ],
        "map-38-fading-life": [
            (r"<strong>Reinforcements:</strong> turn 37 \(Carla withdraws/1331\); turn 37 &amp; turn 100 \(exit trigger\)\. defines",
             "<strong>Story Events:</strong> Opening scene (Carla withdraws) and map exit triggers; defines"),
        ],
        "map-39-within-the-darkness": [
            (r"<strong>Reinforcements:</strong> turn 1 \(Carla-&gt;Zieg backstory, Zieg moves to \(12, 2\), Runan urges caution\); turn 12 / victory \(Zieg defeat check, 0158, 02050c, sets chapter clear\)\.",
             "<strong>Story Events:</strong> Turn 1 (Carla and Zieg speak before Zieg moves to (12, 2)) and Turn 12 / victory check upon defeating Zieg."),
            (r"shared past \(-&gt; \) and <strong>withdraws at map start</strong>\. <em>\(After Zieg falls in,\s*/ plays if triggered: Carla tries to save/say goodbye to Zieg\.\)</em>",
             "shared past and <strong>withdraws at map start</strong>. <em>(When Zieg falls in battle, Carla returns for a tragic farewell scene.)</em>"),
        ],
        "map-40-evil-god-and-goddess": [
            (r"via turn 139 —Guenchaos", "upon early defeat — Guenchaos"),
            (r"<li><strong>Final Ritual \(Sanctum of Gerxel\):</strong>.*?(?=Must <strong>surround)",
             "<li><strong>Final Ritual (Sanctum of Gerxel):</strong> "),
            (r"If any of Sennet \(turn 47\) or Tia \(turn 49\) dies",
             "If either Sennet or Tia dies"),
            (r"<li>turn 2: Guenchaos moves \(14, 9\), executes <strong>Neyfa \(\)</strong>;",
             "<li><strong>Turn 2:</strong> Guenchaos moves to (14, 9) and strikes down <strong>Neyfa</strong>;"),
            (r"<li>turn 3: Guenchaos moves \(13, 9\), executes <strong>Enteh \(\)</strong>;",
             "<li><strong>Turn 3:</strong> Guenchaos moves to (13, 9) and strikes down <strong>Enteh</strong>;"),
            (r"<li>turn 4: Richard \(\) sacrifices himself to give <strong>Tia ★Bhaumastra</strong> \(\(10, 9\)\), Guenchaos summons <strong>18 Opus </strong>, transforms into <strong>Gerxel \(\)</strong> at \(12, 10\)\.</li>",
             "<li><strong>Turn 4:</strong> Richard sacrifices himself to entrust <strong>★Bhaumastra</strong> to <strong>Tia</strong> at (10, 9); Guenchaos summons <strong>18 Opus</strong> and transforms into <strong>Gerxel</strong> at (12, 10).</li>"),
            (r"<li>turns 16, 19, 21:", "<li><strong>Turns 16, 19, 21:</strong>"),
            (r"<li>turn 47 / 49\s*:\s*Sennet / Tia defeat",
             "<li><strong>Defeat Condition:</strong> Sennet or Tia falling in battle"),
            (r"<li>turn 139: If Guenchaos is defeated early, transforms into Gerxel\.</li>",
             "<li><strong>Early Transform:</strong> If Guenchaos is defeated before Turn 4, he immediately transforms into Gerxel.</li>"),
            (r"<li>turn 255: Gerxel defeated! If ritual/4-Lord fails -&gt; Bad Ending; otherwise <strong>Miradona \(Goddess\)</strong> descends and <strong>revives Neyfa, Katri, Enteh, and briefly Richard\s*</strong>, triggering the ending\.</li>",
             "<li><strong>Victory Event:</strong> Upon defeating Gerxel (if all 4 Holy Sword wielders survived and completed the ritual), <strong>Miradona</strong> descends and revives <strong>Neyfa</strong>, <strong>Katri</strong>, <strong>Enteh</strong>, and briefly <strong>Richard</strong>, triggering the true ending.</li>"),
            (r"<li>turn 0:", "<li><strong>Turn 0:</strong>"),
        ],
    }

    for pat, repl in replacements.get(cid, []):
        en = re.sub(pat, repl, en, flags=re.S)

    # Final cleanup pass on EN whitespace/stray punctuation
    en = re.sub(r"<strong>:\s*</strong>", "", en)
    en = re.sub(r"\(\s*\)", "", en)
    en = re.sub(r"[ \t]{2,}", " ", en)
    prose["en"] = en.strip()
    ch["prose"] = prose

    # Clean tactics.en too
    tactics = ch.get("tactics") or {}
    ten = tactics.get("en", "")
    if ten:
        ten = re.sub(r"\s*\(FE\s*WoD\)|FE\s*WoD:?\s*", "", ten, flags=re.I)
        ten = re.sub(r"\(ai=0\s+Armors", "(stationary Armors", ten)
        ten = re.sub(r"@(\(\d+,\s*\d+\))", r"\1", ten)
        ten = ten.replace("<code>", "").replace("</code>", "")
        ten = re.sub(r"[ \t]{2,}", " ", ten).strip()
        tactics["en"] = ten
        ch["tactics"] = tactics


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
        polish_specific_chapters(ch)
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
