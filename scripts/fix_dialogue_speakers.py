#!/usr/bin/env python3
"""
Resolve all unnamed ("Narrator") and misattributed dialogue speakers across all
227 dialogue files, rebuild affected auto-generated dialogue titles, refresh
affected character dialogueRefs in static/data/characters.json, and sync
portraitAnims in static/data/animations.json.
"""

from __future__ import annotations

import json
import pathlib
import re
from typing import Any


def sp(
    *,
    char_id: int | None,
    portrait_id: int | None,
    portrait_path: str | None,
    name: dict[str, str],
) -> dict[str, Any]:
    return {
        "speakerPortraitId": portrait_id,
        "speakerPortraitPath": portrait_path,
        "speakerCharId": char_id,
        "speakerName": dict(name),
    }


DEFAULT_CHAR_NAMES: dict[int, dict[str, str]] = {
    1: {"en": "Runan", "ja": "リュナン", "vi": "RUNAN"},
    20: {"en": "Katri", "ja": "カトリ", "vi": "KATORI"},
    33: {"en": "San", "ja": "サン", "vi": "SUN"},
    37: {"en": "Holmes", "ja": "ホームズ", "vi": "HOLMES"},
    38: {"en": "Shigen", "ja": "シゲン", "vi": "SHIGEN"},
    48: {"en": "Neyfa", "ja": "ネイファ", "vi": "NEEFA"},
    93: {"en": "Gauss", "ja": "ガウス", "vi": "GAUS"},
    101: {"en": "Perishte", "ja": "ペリシテ", "vi": "PERISITEE"},
    129: {"en": "Richard", "ja": "リチャード", "vi": "RICHARD"},
    139: {"en": "Guenchaos", "ja": "グエンカオス", "vi": "GUEN CHAOS"},
    148: {"en": "Pike", "ja": "パイク", "vi": "PIKE"},
    151: {"en": "Marshall", "ja": "メリサール", "vi": "MERYSARL"},
    162: {"en": "Carla", "ja": "カルラ", "vi": "Ca Lâu La"},
    167: {"en": "Doruk", "ja": "ドルク", "vi": "DORUKU"},
    238: {"en": "Baal", "ja": "バール", "vi": "BARL"},
    255: {"en": "Gerxel", "ja": "ガーゼル", "vi": "GARZEL"},
    261: {"en": "Mimae", "ja": "ミーメ", "vi": "MIRME"},
    262: {"en": "Celine", "ja": "セレーネ", "vi": "SELENE"},
}


def build_speakers(char_names: dict[int, dict[str, str]] | None = None) -> dict[str, dict[str, Any]]:
    names = {**DEFAULT_CHAR_NAMES, **(char_names or {})}
    return {
        "GERXEL": sp(
            char_id=255,
            portrait_id=None,
            portrait_path="assets/sprites/portraits_bf/BF633.webp",
            name=names[255],
        ),
        "GUENCHAOS": sp(
            char_id=139,
            portrait_id=33,
            portrait_path="assets/sprites/portraits/EF033/portrait.webp",
            name=names[139],
        ),
        "NEYFA": sp(
            char_id=48,
            portrait_id=413,
            portrait_path="assets/sprites/portraits/EF413/portrait.webp",
            name=names[48],
        ),
        "RUNAN": sp(
            char_id=1,
            portrait_id=498,
            portrait_path="assets/sprites/portraits/EF498/portrait.webp",
            name=names[1],
        ),
        "RICHARD": sp(
            char_id=129,
            portrait_id=355,
            portrait_path="assets/sprites/portraits/EF355/portrait.webp",
            name=names[129],
        ),
        "SHIGEN": sp(
            char_id=38,
            portrait_id=427,
            portrait_path="assets/sprites/portraits/EF427/portrait.webp",
            name=names[38],
        ),
        "HOLMES": sp(
            char_id=37,
            portrait_id=432,
            portrait_path="assets/sprites/portraits/EF432/portrait.webp",
            name=names[37],
        ),
        "KATRI": sp(
            char_id=20,
            portrait_id=414,
            portrait_path="assets/sprites/portraits/EF414/portrait.webp",
            name=names[20],
        ),
        "MIMAE": sp(
            char_id=261,
            portrait_id=186,
            portrait_path="assets/sprites/portraits/EF186/portrait.webp",
            name=names[261],
        ),
        "ELLET": sp(
            char_id=None,
            portrait_id=19,
            portrait_path="assets/sprites/portraits/EF019/portrait.webp",
            name={"en": "Ellet", "ja": "エレット", "vi": "Ellet"},
        ),
        "LEONIE_BROTHER": sp(
            char_id=None,
            portrait_id=97,
            portrait_path="assets/sprites/portraits/EF097/portrait.webp",
            name={"en": "Leonie's Brother", "ja": "レニーの弟", "vi": "Em trai Leonie"},
        ),
        "VILLAGE_BOY": sp(
            char_id=None,
            portrait_id=97,
            portrait_path="assets/sprites/portraits/EF097/portrait.webp",
            name={"en": "Village Boy", "ja": "村の少年", "vi": "Cậu bé làng"},
        ),
        "CARLA_177": sp(
            char_id=162,
            portrait_id=177,
            portrait_path="assets/sprites/portraits/EF177/portrait.webp",
            name=names[162],
        ),
        "MARSHALL": sp(
            char_id=151,
            portrait_id=43,
            portrait_path="assets/sprites/portraits/EF043/portrait.webp",
            name=names[151],
        ),
        "PIKE": sp(
            char_id=148,
            portrait_id=267,
            portrait_path="assets/sprites/portraits/EF267/portrait.webp",
            name=names[148],
        ),
        "DORUK": sp(
            char_id=167,
            portrait_id=156,
            portrait_path="assets/sprites/portraits/EF156/portrait.webp",
            name=names[167],
        ),
        "PERISHTE": sp(
            char_id=101,
            portrait_id=156,
            portrait_path="assets/sprites/portraits/EF156/portrait.webp",
            name=names[101],
        ),
        "BAAL": sp(
            char_id=238,
            portrait_id=156,
            portrait_path="assets/sprites/portraits/EF156/portrait.webp",
            name=names[238],
        ),
        "SHADOW_BISHOP": sp(
            char_id=None,
            portrait_id=156,
            portrait_path="assets/sprites/portraits/EF156/portrait.webp",
            name={"en": "Shadow Bishop", "ja": "暗黒司祭", "vi": "Tư tế Hắc ám"},
        ),
        "SAN_61": sp(
            char_id=33,
            portrait_id=61,
            portrait_path="assets/sprites/portraits/EF061/portrait.webp",
            name=names[33],
        ),
        "CELINE": sp(
            char_id=262,
            portrait_id=5,
            portrait_path="assets/sprites/portraits/EF005/portrait.webp",
            name=names[262],
        ),
        "CARINA": sp(
            char_id=None,
            portrait_id=5,
            portrait_path="assets/sprites/portraits/EF005/portrait.webp",
            name={"en": "Carina", "ja": "カリーナ", "vi": "Carina"},
        ),
        "SIR_ALBERT": sp(
            char_id=None,
            portrait_id=385,
            portrait_path="assets/sprites/portraits/EF385/portrait.webp",
            name={"en": "Sir Albert", "ja": "騎士アルバート", "vi": "Hiệp sĩ Albert"},
        ),
        "PRINCE_RONALD": sp(
            char_id=None,
            portrait_id=370,
            portrait_path="assets/sprites/portraits/EF370/portrait.webp",
            name={"en": "Prince Ronald", "ja": "ロナルド王子", "vi": "Hoàng tử Ronald"},
        ),
        "NOLZERIA_SOLDIER_218": sp(
            char_id=None,
            portrait_id=218,
            portrait_path="assets/sprites/portraits/EF218/portrait.webp",
            name={"en": "Nolzeria Soldier", "ja": "ノルゼリア兵", "vi": "Binh sĩ Nolzeria"},
        ),
        "REEVE_VOLUNTEER_284": sp(
            char_id=None,
            portrait_id=284,
            portrait_path="assets/sprites/portraits/EF284/portrait.webp",
            name={"en": "Reeve Volunteer", "ja": "リーヴェ義勇兵", "vi": "Dân quân Reeve"},
        ),
        "TOWNSMAN_284": sp(
            char_id=None,
            portrait_id=284,
            portrait_path="assets/sprites/portraits/EF284/portrait.webp",
            name={"en": "Townsman", "ja": "町の男", "vi": "Người dân"},
        ),
        "MAHL_PALACE_GUARD": sp(
            char_id=None,
            portrait_id=391,
            portrait_path="assets/sprites/portraits/EF391/portrait.webp",
            name={"en": "Mahl Palace Guard", "ja": "マール王宮衛兵", "vi": "Vệ binh Hoàng cung Mahl"},
        ),
        "VIP_DOORKEEPER": sp(
            char_id=None,
            portrait_id=117,
            portrait_path="assets/sprites/portraits/EF117/portrait.webp",
            name={"en": "VIP Doorkeeper", "ja": "会員制の案内人", "vi": "Người gác cửa VIP"},
        ),
        "REEVE_NOBLEWOMAN": sp(
            char_id=None,
            portrait_id=117,
            portrait_path="assets/sprites/portraits/EF117/portrait.webp",
            name={"en": "Reeve Noblewoman", "ja": "リーヴェの貴婦人", "vi": "Quý bà Reeve"},
        ),
        "BLACK_MARKET_PEDDLER": sp(
            char_id=None,
            portrait_id=114,
            portrait_path="assets/sprites/portraits/EF114/portrait.webp",
            name={"en": "Black Market Peddler", "ja": "闇商人", "vi": "Thương nhân chợ đen"},
        ),
        "BANDIT_CAPTAIN_114": sp(
            char_id=None,
            portrait_id=114,
            portrait_path="assets/sprites/portraits/EF114/portrait.webp",
            name={"en": "Bandit Captain", "ja": "山賊の頭", "vi": "Thủ lĩnh sơn tặc"},
        ),
        "CANAAN_OFFICER_278": sp(
            char_id=None,
            portrait_id=278,
            portrait_path="assets/sprites/portraits/EF278/portrait.webp",
            name={"en": "Canaan Officer", "ja": "カナン将校", "vi": "Sĩ quan Canaan"},
        ),
        "SECRET_CLUB_HOSTESS": sp(
            char_id=None,
            portrait_id=141,
            portrait_path="assets/sprites/portraits/EF141/portrait.webp",
            name={"en": "Secret Club Hostess", "ja": "秘密クラブの女将", "vi": "Bà chủ câu lạc bộ bí mật"},
        ),
        "VILLAGER_110": sp(
            char_id=None,
            portrait_id=110,
            portrait_path="assets/sprites/portraits/EF110/portrait.webp",
            name={"en": "Villager", "ja": "村人", "vi": "Dân làng"},
        ),
        "LUNA": sp(
            char_id=None,
            portrait_id=4,
            portrait_path="assets/sprites/portraits/EF004/portrait.webp",
            name={"en": "Luna", "ja": "ルナ", "vi": "Luna"},
        ),
        "NAVAL_INSTRUCTOR": sp(
            char_id=None,
            portrait_id=86,
            portrait_path="assets/sprites/portraits/EF086/portrait.webp",
            name={"en": "Naval Instructor", "ja": "海軍教官", "vi": "Giáo quan hải quân"},
        ),
        "SKILL_INSTRUCTOR": sp(
            char_id=None,
            portrait_id=86,
            portrait_path="assets/sprites/portraits/EF086/portrait.webp",
            name={"en": "Skill Instructor", "ja": "スキル教官", "vi": "Giáo quan kỹ năng"},
        ),
        "DOJO_MASTER": sp(
            char_id=None,
            portrait_id=365,
            portrait_path="assets/sprites/portraits/EF365/portrait.webp",
            name={"en": "Dojo Master", "ja": "道場師範", "vi": "Chưởng môn võ đường"},
        ),
        "ARMORY_KEEPER": sp(
            char_id=None,
            portrait_id=191,
            portrait_path="assets/sprites/portraits/EF191/portrait.webp",
            name={"en": "Armory Keeper", "ja": "武器屋", "vi": "Chủ tiệm vũ khí"},
        ),
        "ITEM_SHOPKEEPER": sp(
            char_id=None,
            portrait_id=193,
            portrait_path="assets/sprites/portraits/EF193/portrait.webp",
            name={"en": "Item Shopkeeper", "ja": "道具屋", "vi": "Chủ tiệm đạo cụ"},
        ),
        "TAVERN_GAMBLER": sp(
            char_id=None,
            portrait_id=192,
            portrait_path="assets/sprites/portraits/EF192/portrait.webp",
            name={"en": "Tavern Gambler", "ja": "酒場の賭博師", "vi": "Con bạc quán rượu"},
        ),
        "TEMPLE_SISTER": sp(
            char_id=None,
            portrait_id=158,
            portrait_path="assets/sprites/portraits/EF158/portrait.webp",
            name={"en": "Temple Sister", "ja": "シスター", "vi": "Nữ tu"},
        ),
        "ARENA_MASTER": sp(
            char_id=None,
            portrait_id=194,
            portrait_path="assets/sprites/portraits/EF194/portrait.webp",
            name={"en": "Arena Master", "ja": "闘技場の番人", "vi": "Chủ võ đài"},
        ),
        "INNKEEPER_99": sp(
            char_id=None,
            portrait_id=99,
            portrait_path="assets/sprites/portraits/EF099/portrait.webp",
            name={"en": "Innkeeper", "ja": "宿屋の主人", "vi": "Chủ quán trọ"},
        ),
        "REVIVED_ALLY": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "Revived Ally", "ja": "蘇生された仲間", "vi": "Đồng đội hồi sinh"},
        ),
        "SHOPKEEPER_ALLY": sp(
            char_id=None,
            portrait_id=990,
            portrait_path=None,
            name={"en": "Shopkeeper Ally", "ja": "留守番の仲間", "vi": "Đồng đội trông tiệm"},
        ),
        "GOMEZ": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "Gomez", "ja": "ゴメス", "vi": "Gomez"},
        ),
        "SECRET_SHOPKEEPER": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "Secret Shopkeeper", "ja": "秘密の店", "vi": "Chủ tiệm bí mật"},
        ),
        "NARRATOR": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "Narrator", "ja": "ナレーション", "vi": "Dẫn chuyện"},
        ),
        "SYSTEM": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "System", "ja": "システム", "vi": "Hệ thống"},
        ),
        "SYSTEM_DEBUG": sp(
            char_id=None,
            portrait_id=None,
            portrait_path=None,
            name={"en": "System (Debug)", "ja": "システム（デバッグ）", "vi": "Hệ thống (Debug)"},
        ),
        "PARTNER_DEBUG": sp(
            char_id=None,
            portrait_id=999,
            portrait_path=None,
            name={"en": "Partner (Debug)", "ja": "パートナー（デバッグ）", "vi": "Đồng hành (Debug)"},
        ),
    }


SPEAKERS: dict[str, dict[str, Any]] = build_speakers()

EXPLICIT_TITLE_STEMS: set[str] = {
    "DMESPL",
    "DMESPLH",
    "DMESPLJ",
    "KANJI",
    "MBSHOP00",
    "MB0",
    "MB108",
    "MB117",
    "MB118",
    "MB119",
    "MB120",
    "MB124",
    "MB125",
    "MB126",
    "MB129",
    "GMARL1",
    "GMBGM",
    "GMCHAP01",
    "GMCONF",
    "GMGUIDE",
    "GMOP1",
    "GMOP2",
    "GMOP4",
    "GMPVP",
    "GMSAVE",
    "GMSAVEC",
}

TITLE_OVERRIDES: dict[str, dict[str, str]] = {
    "MB1_MB104": {
        "en": "Island & Location Event 104 (MB104) — Gerxel, Holmes, Tia",
        "ja": "拠点・ダンジョン会話 104 (MB104) — ガーゼル・ホームズ・ティーエ",
        "vi": "Hội thoại Đảo & Địa điểm 104 (MB104) — GARZEL, HOLMES, TIA",
    },
    "MB1_MB59": {
        "en": "Story Event 59 (MB59) — Gerxel, Guenchaos, Runan",
        "ja": "ストーリー会話 59 (MB59) — ガーゼル・グエンカオス・リュナン",
        "vi": "Hội thoại Cốt truyện 59 (MB59) — GARZEL, GUEN CHAOS, RUNAN",
    },
}


def compute_dynamic_title(stem: str, entries: list[dict[str, Any]]) -> dict[str, str] | None:
    st_up = stem.upper()
    if st_up in EXPLICIT_TITLE_STEMS:
        return None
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


def apply_turn_speaker(turn: dict[str, Any], spec_key: str, speakers: dict[str, dict[str, Any]]) -> None:
    spec = speakers[spec_key]
    turn["speakerPortraitId"] = spec["speakerPortraitId"]
    turn["speakerPortraitPath"] = spec["speakerPortraitPath"]
    if "portraitPath" in turn:
        turn["portraitPath"] = spec["speakerPortraitPath"]
    turn["speakerCharId"] = spec["speakerCharId"]
    turn["speakerName"] = dict(spec["speakerName"])


def is_unnamed(turn: dict[str, Any]) -> bool:
    sn = turn.get("speakerName")
    if sn is None:
        return True
    if isinstance(sn, dict):
        return not str(sn.get("en") or "").strip() or sn.get("en") == "Narrator"
    return str(sn).strip() in ("", "Narrator")


GLOBAL_PID_OVERRIDES: dict[int, str] = {
    19: "ELLET",
    177: "CARLA_177",
    61: "SAN_61",
    385: "SIR_ALBERT",
    370: "PRINCE_RONALD",
    43: "MARSHALL",
    267: "PIKE",
    218: "NOLZERIA_SOLDIER_218",
    391: "MAHL_PALACE_GUARD",
    278: "CANAAN_OFFICER_278",
    141: "SECRET_CLUB_HOSTESS",
    110: "VILLAGER_110",
}

FILE_PID_OVERRIDES: dict[str, dict[int, str]] = {
    "MB1_MB10": {97: "LEONIE_BROTHER"},
    "MB1_MB37": {97: "VILLAGE_BOY"},
    "MB1_MB60": {97: "VILLAGE_BOY", 117: "REEVE_NOBLEWOMAN", 284: "TOWNSMAN_284"},
    "MB1_MB102": {156: "DORUK"},
    "MB1_MB130": {156: "SHADOW_BISHOP"},
    "MB1_MB131": {156: "PERISHTE"},
    "MB1_MB132": {156: "BAAL"},
    "MB1_MB18": {5: "CELINE"},
    "MB1_MB19": {5: "CELINE"},
    "MB1_MB69": {5: "CARINA"},
    "MB1_MB13": {114: "BLACK_MARKET_PEDDLER"},
    "MB1_MB14": {114: "BANDIT_CAPTAIN_114"},
    "MB1_MB120": {117: "VIP_DOORKEEPER"},
    "MB1_MB46": {117: "REEVE_NOBLEWOMAN", 284: "REEVE_VOLUNTEER_284"},
}


def apply_contextual_speakers_to_file(
    file_id: str,
    data: dict[str, Any],
    char_names_by_id: dict[int, dict[str, str]] | None = None,
) -> int:
    """Apply all contextual speaker & misattribution rules to a dialogue file dict."""
    speakers = build_speakers(char_names_by_id) if char_names_by_id else SPEAKERS
    entries = data.get("entries", [])
    changed = 0
    is_dmes = file_id.startswith("MB1_DMES")

    def set_turn(e_idx: int, t_idx: int, key: str) -> None:
        nonlocal changed
        if 0 <= e_idx < len(entries):
            turns = entries[e_idx].get("turns") or []
            if 0 <= t_idx < len(turns):
                apply_turn_speaker(turns[t_idx], key, speakers)
                changed += 1

    # 1. Global & file-level portrait ID corrections (non-DMES dialogues)
    if not is_dmes:
        fpid_map = FILE_PID_OVERRIDES.get(file_id, {})
        for ent in entries:
            for tr in ent.get("turns") or []:
                pid = tr.get("speakerPortraitId")
                if not isinstance(pid, int):
                    continue
                target_key = fpid_map.get(pid) or GLOBAL_PID_OVERRIDES.get(pid)
                if target_key:
                    apply_turn_speaker(tr, target_key, speakers)
                    changed += 1

    # 2. Entry/turn-specific contextual rules (portraitless bosses, choice continuations, etc.)
    if file_id == "MB1_MB104":
        for ei in (0, 1, 3, 6):
            set_turn(ei, 0, "GERXEL")
    elif file_id == "MB1_MB59":
        for ei in (1, 2, 3):
            set_turn(ei, 0, "GERXEL")
        set_turn(5, 0, "GUENCHAOS")
    elif file_id == "MB1_MB60":
        for ei in (7, 8):
            set_turn(ei, 0, "GERXEL")
    elif file_id == "MB1_MB62":
        set_turn(6, 0, "GERXEL")
    elif file_id == "MB1_MB50":
        set_turn(9, 0, "NEYFA")
    elif file_id == "MB1_MB71":
        for ei in (1, 2, 3):
            set_turn(ei, 0, "RUNAN")
    elif file_id == "MB1_MB76":
        set_turn(0, 0, "RICHARD")
    elif file_id == "MB1_MB146":
        set_turn(3, 0, "SHIGEN")
    elif file_id == "MB1_MB148":
        set_turn(6, 0, "HOLMES")
    elif file_id == "MG1_GEVMSG38":
        set_turn(20, 0, "KATRI")
    elif file_id == "MB1_MB126":
        for ei in (1, 2, 3, 5):
            set_turn(ei, 0, "MIMAE")
        set_turn(4, 0, "REVIVED_ALLY")
        for ei in (6, 7, 8, 9):
            set_turn(ei, 0, "INNKEEPER_99")
    elif file_id == "MB1_MB128":
        for ei in (2, 3):
            if 0 <= ei < len(entries) and entries[ei].get("turns"):
                if entries[ei]["turns"][0].get("speakerPortraitId") == 990 or is_unnamed(entries[ei]["turns"][0]):
                    set_turn(ei, 0, "SHOPKEEPER_ALLY")
    elif file_id == "MB1_MB1":
        for ei in range(10, 15):
            set_turn(ei, 0, "NAVAL_INSTRUCTOR")
    elif file_id in ("MB1_MB10", "MB1_MB15", "MB1_MB17", "MB1_MB37", "MB1_MB46", "MB1_MB120"):
        for ei in range(10, 15):
            set_turn(ei, 0, "SKILL_INSTRUCTOR")
        for ent in entries:
            for tr in ent.get("turns") or []:
                if tr.get("speakerPortraitId") == 86:
                    apply_turn_speaker(tr, "SKILL_INSTRUCTOR", speakers)
                    changed += 1
    elif file_id == "MB1_MB129":
        for ei in range(9, 30):
            set_turn(ei, 0, "DOJO_MASTER")
    elif file_id == "MB1_MB13":
        for ei in range(10, 13):
            set_turn(ei, 0, "BLACK_MARKET_PEDDLER")
    elif file_id == "MB1_MB32":
        for ei in range(4, 8):
            set_turn(ei, 0, "LUNA")
    elif file_id == "MB1_MB111":
        for ei in (10, 11, 12, 16, 18, 20, 21):
            set_turn(ei, 0, "ARMORY_KEEPER")
        for ei in (13, 14, 15, 17, 19):
            set_turn(ei, 0, "ITEM_SHOPKEEPER")
    elif file_id == "MB1_MB117":
        for ei in (9, 10):
            set_turn(ei, 0, "TAVERN_GAMBLER")
    elif file_id == "MB1_MB121":
        for ei in (10, 11, 12):
            set_turn(ei, 0, "TEMPLE_SISTER")
    elif re.match(r"^MB1_MB2(?:0[0-9]|1[0-5])$", file_id):
        for ei in range(1, len(entries)):
            turns = entries[ei].get("turns") or []
            if turns and is_unnamed(turns[0]):
                set_turn(ei, 0, "ARENA_MASTER")
    elif file_id == "MB1_MBSHOP00":
        for ent in entries:
            rec = int(ent.get("recordId", -1))
            if (2 <= rec <= 19) or (82 <= rec <= 99):
                key = "ARMORY_KEEPER"
            elif (22 <= rec <= 39) or (102 <= rec <= 119):
                key = "ITEM_SHOPKEEPER"
            elif 42 <= rec <= 59:
                key = "GOMEZ"
            elif 62 <= rec <= 79:
                key = "SECRET_SHOPKEEPER"
            elif rec >= 10000:
                key = "ARENA_MASTER"
            else:
                continue
            for tr in ent.get("turns") or []:
                apply_turn_speaker(tr, key, speakers)
                changed += 1
    elif file_id in ("MG1_GMOP1", "MG1_GMOP2", "MG1_GMOP4"):
        for ent in entries:
            if ent.get("isMetadata"):
                continue
            for tr in ent.get("turns") or []:
                if is_unnamed(tr):
                    apply_turn_speaker(tr, "NARRATOR", speakers)
                    changed += 1
    elif file_id in (
        "MG1_GMARL1",
        "MG1_GMBGM",
        "MG1_GMCHAP01",
        "MG1_GMCONF",
        "MG1_GMGUIDE",
        "MG1_GMPVP",
        "MG1_GMSAVE",
        "MG1_GMSAVEC",
    ):
        for ent in entries:
            if ent.get("isMetadata"):
                continue
            for tr in ent.get("turns") or []:
                if is_unnamed(tr):
                    apply_turn_speaker(tr, "SYSTEM", speakers)
                    changed += 1
    elif file_id == "MB1_MB300":
        for ei in (1, 2):
            if 0 <= ei < len(entries) and len(entries[ei].get("turns") or []) > 1:
                set_turn(ei, 1, "PARTNER_DEBUG")
    elif file_id in ("MB1_MB19", "MG1_GEVMSG11", "MB1_KANJI"):
        set_turn(0, 0, "SYSTEM_DEBUG")

    if file_id in TITLE_OVERRIDES:
        data["title"] = dict(TITLE_OVERRIDES[file_id])

    return changed


def _loc_snip(t_obj: dict[str, Any], max_len: int) -> dict[str, str]:
    s_en = str(t_obj.get("en") or "").replace("\n", " ").strip()
    s_ja = str(t_obj.get("ja") or "").replace("\n", " ").strip()
    s_vi = str(t_obj.get("vi") or "").replace("\n", " ").strip()
    return {
        "en": (s_en or s_ja or s_vi)[:max_len],
        "ja": (s_ja or s_en or s_vi)[:max_len],
        "vi": (s_vi or s_en or s_ja)[:max_len],
    }


def main() -> None:
    data_dir = pathlib.Path("static/data")
    dlg_dir = data_dir / "dialogues/files"
    idx_path = data_dir / "dialogues/index.json"
    chars_path = data_dir / "characters.json"
    anims_path = data_dir / "animations.json"

    dlg_index: list[dict[str, Any]] = json.loads(idx_path.read_text("utf-8"))
    chars: list[dict[str, Any]] = json.loads(chars_path.read_text("utf-8"))
    char_names_by_id: dict[int, dict[str, str]] = {c["id"]: c["name"] for c in chars}

    total_updated = 0
    files_modified = 0
    updated_titles: dict[str, dict[str, str]] = {}

    for item in dlg_index:
        fid = item["id"]
        fpath = dlg_dir / f"{fid}.json"
        if not fpath.exists():
            continue
        fjson = json.loads(fpath.read_text("utf-8"))
        before = json.dumps(fjson, ensure_ascii=False)
        cnt = apply_contextual_speakers_to_file(fid, fjson, char_names_by_id)

        if fid in TITLE_OVERRIDES:
            new_title = dict(TITLE_OVERRIDES[fid])
        else:
            stem = str(fjson.get("file") or item["file"]).split(".")[0]
            new_title = compute_dynamic_title(stem, fjson.get("entries", []))

        if new_title is not None and fjson.get("title") != new_title:
            fjson["title"] = new_title
            item["title"] = new_title
            updated_titles[fid] = new_title
        elif fid in TITLE_OVERRIDES:
            item["title"] = dict(TITLE_OVERRIDES[fid])
            updated_titles[fid] = dict(TITLE_OVERRIDES[fid])

        after = json.dumps(fjson, ensure_ascii=False)
        if before != after:
            fpath.write_text(after, "utf-8")
            files_modified += 1
            total_updated += cnt

    idx_path.write_text(json.dumps(dlg_index, ensure_ascii=False, indent=2), "utf-8")

    # Rebuild dialogueRefs for all affected characters + sync titles on all existing refs
    affected_cids = {
        1, 20, 31, 33, 37, 38, 48, 51, 54, 56, 57, 58, 60, 65, 67,
        93, 97, 100, 101, 129, 139, 142, 148, 151, 162, 166, 167,
        238, 255, 261, 262,
    }
    rebuilt_refs: dict[int, list[dict[str, Any]]] = {cid: [] for cid in affected_cids}
    seen_refs: dict[int, set[tuple[str, int]]] = {cid: set() for cid in affected_cids}

    for item in dlg_index:
        fid = item["id"]
        fpath = dlg_dir / f"{fid}.json"
        if not fpath.exists():
            continue
        fjson = json.loads(fpath.read_text("utf-8"))
        ftitle = fjson.get("title") or item.get("title")
        fname = fjson.get("file") or item.get("file")
        for ent in fjson.get("entries", []):
            rid = int(ent.get("recordId", 0))
            sidx = int(ent.get("index", 0))
            for tr in ent.get("turns") or []:
                scid = tr.get("speakerCharId")
                if scid in affected_cids:
                    key = (fid, rid)
                    if key not in seen_refs[scid]:
                        seen_refs[scid].add(key)
                        rebuilt_refs[scid].append(
                            {
                                "fileId": fid,
                                "file": fname,
                                "title": ftitle,
                                "recordId": rid,
                                "sceneIndex": sidx,
                                "preview": _loc_snip(tr.get("text") or {}, 100),
                            }
                        )

    for ch in chars:
        cid = ch["id"]
        if cid in affected_cids:
            ch["dialogueRefs"] = rebuilt_refs[cid]
        else:
            for ref in ch.get("dialogueRefs") or []:
                if ref.get("fileId") in updated_titles:
                    ref["title"] = dict(updated_titles[ref["fileId"]])

    chars_path.write_text(json.dumps(chars, ensure_ascii=False, indent=2), "utf-8")

    # Sync animations.json portraitAnims owners
    if anims_path.exists():
        anims = json.loads(anims_path.read_text("utf-8"))
        pa_updates: dict[str, tuple[int | None, dict[str, str]]] = {
            "EF019": (None, {"en": "Ellet", "ja": "エレット", "vi": "Ellet"}),
            "EF097": (None, {"en": "Village Boy", "ja": "村の少年", "vi": "Cậu bé làng"}),
            "EF177": (162, char_names_by_id[162]),
            "EF061": (33, char_names_by_id[33]),
            "EF385": (None, {"en": "Sir Albert", "ja": "騎士アルバート", "vi": "Hiệp sĩ Albert"}),
            "EF370": (None, {"en": "Prince Ronald", "ja": "ロナルド王子", "vi": "Hoàng tử Ronald"}),
            "EF043": (151, char_names_by_id[151]),
            "EF267": (148, char_names_by_id[148]),
        }
        anims_changed = False
        for pa in anims.get("portraitAnims", []):
            pid_str = pa.get("id")
            if pid_str in pa_updates:
                new_cid, new_name = pa_updates[pid_str]
                if pa.get("charId") != new_cid or pa.get("characterName") != new_name:
                    pa["charId"] = new_cid
                    pa["characterName"] = dict(new_name)
                    anims_changed = True
        if anims_changed:
            anims_path.write_text(json.dumps(anims, ensure_ascii=False, indent=2), "utf-8")

    # Audit remaining unnamed non-metadata turns across all files
    remaining: list[tuple[str, int, int, str]] = []
    for item in dlg_index:
        fid = item["id"]
        fjson = json.loads((dlg_dir / f"{fid}.json").read_text("utf-8"))
        for ei, ent in enumerate(fjson.get("entries", [])):
            if ent.get("isMetadata"):
                continue
            for ti, tr in enumerate(ent.get("turns") or []):
                sn = tr.get("speakerName")
                if sn is None or not isinstance(sn, dict) or not str(sn.get("en") or "").strip():
                    remaining.append((fid, ei, ti, str((tr.get("text") or {}).get("en") or "")[:60]))

    print(f"Modified {files_modified} dialogue files ({total_updated} turns updated), {len(updated_titles)} titles updated.")
    for cid_p in (31, 65, 162, 139, 33, 151, 142, 148, 58, 100, 101, 167, 238, 255, 261, 262):
        print(f"  char #{cid_p:3d} ({char_names_by_id[cid_p]['en']:10s}): dialogueRefs={len(rebuilt_refs[cid_p])}")
    print(f"Remaining unnamed non-meta turns: {len(remaining)}")


if __name__ == "__main__":
    main()
