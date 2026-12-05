#!/usr/bin/env python3
"""
Resolve all unnamed ("Narrator") turns across all 227 dialogue files,
fix Narca -> Mimae attribution in MB1_MB126, update affected dialogue titles,
and refresh affected character dialogueRefs in static/data/characters.json.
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


SPEAKERS: dict[str, dict[str, Any]] = {
    "GERXEL": sp(
        char_id=255,
        portrait_id=None,
        portrait_path="assets/sprites/portraits_bf/BF633.webp",
        name={"en": "Gerxel", "ja": "ガーゼル", "vi": "GARZEL"},
    ),
    "GUENCHAOS": sp(
        char_id=139,
        portrait_id=33,
        portrait_path="assets/sprites/portraits/EF033/portrait.webp",
        name={"en": "Guenchaos", "ja": "グエンカオス", "vi": "GUEN CHAOS"},
    ),
    "NEYFA": sp(
        char_id=48,
        portrait_id=413,
        portrait_path="assets/sprites/portraits/EF413/portrait.webp",
        name={"en": "Neyfa", "ja": "ネイファ", "vi": "NEEFA"},
    ),
    "RUNAN": sp(
        char_id=1,
        portrait_id=498,
        portrait_path="assets/sprites/portraits/EF498/portrait.webp",
        name={"en": "Runan", "ja": "リュナン", "vi": "RUNAN"},
    ),
    "RICHARD": sp(
        char_id=129,
        portrait_id=355,
        portrait_path="assets/sprites/portraits/EF355/portrait.webp",
        name={"en": "Richard", "ja": "リチャード", "vi": "RICHARD"},
    ),
    "SHIGEN": sp(
        char_id=38,
        portrait_id=427,
        portrait_path="assets/sprites/portraits/EF427/portrait.webp",
        name={"en": "Shigen", "ja": "シゲン", "vi": "SHIGEN"},
    ),
    "HOLMES": sp(
        char_id=37,
        portrait_id=432,
        portrait_path="assets/sprites/portraits/EF432/portrait.webp",
        name={"en": "Holmes", "ja": "ホームズ", "vi": "HOLMES"},
    ),
    "KATRI": sp(
        char_id=20,
        portrait_id=414,
        portrait_path="assets/sprites/portraits/EF414/portrait.webp",
        name={"en": "Katri", "ja": "カトリ", "vi": "KATORI"},
    ),
    "MIMAE": sp(
        char_id=261,
        portrait_id=186,
        portrait_path="assets/sprites/portraits/EF186/portrait.webp",
        name={"en": "Mimae", "ja": "ミーメ", "vi": "MIRME"},
    ),
    "GAUSS": sp(
        char_id=93,
        portrait_id=114,
        portrait_path="assets/sprites/portraits/EF114/portrait.webp",
        name={"en": "Gauss", "ja": "ガウス", "vi": "GAUS"},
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


def apply_turn_speaker(turn: dict[str, Any], spec_key: str) -> None:
    spec = SPEAKERS[spec_key]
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


def apply_contextual_speakers_to_file(file_id: str, data: dict[str, Any]) -> int:
    """Apply all contextual speaker rules to a single dialogue file dict. Returns updated turn count."""
    entries = data.get("entries", [])
    changed = 0

    def set_turn(e_idx: int, t_idx: int, key: str) -> None:
        nonlocal changed
        if 0 <= e_idx < len(entries):
            turns = entries[e_idx].get("turns") or []
            if 0 <= t_idx < len(turns):
                apply_turn_speaker(turns[t_idx], key)
                changed += 1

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
                    apply_turn_speaker(tr, "SKILL_INSTRUCTOR")
                    changed += 1
    elif file_id == "MB1_MB129":
        for ei in range(9, 30):
            set_turn(ei, 0, "DOJO_MASTER")
    elif file_id == "MB1_MB13":
        for ei in range(10, 13):
            set_turn(ei, 0, "GAUSS")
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
                apply_turn_speaker(tr, key)
                changed += 1
    elif file_id in ("MG1_GMOP1", "MG1_GMOP2", "MG1_GMOP4"):
        for ent in entries:
            if ent.get("isMetadata"):
                continue
            for tr in ent.get("turns") or []:
                if is_unnamed(tr):
                    apply_turn_speaker(tr, "NARRATOR")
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
                    apply_turn_speaker(tr, "SYSTEM")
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

    dlg_index: list[dict[str, Any]] = json.loads(idx_path.read_text("utf-8"))
    chars: list[dict[str, Any]] = json.loads(chars_path.read_text("utf-8"))

    total_updated = 0
    files_modified = 0

    for item in dlg_index:
        fid = item["id"]
        fpath = dlg_dir / f"{fid}.json"
        if not fpath.exists():
            continue
        fjson = json.loads(fpath.read_text("utf-8"))
        before = json.dumps(fjson, ensure_ascii=False)
        cnt = apply_contextual_speakers_to_file(fid, fjson)
        if fid in TITLE_OVERRIDES:
            item["title"] = dict(TITLE_OVERRIDES[fid])
        after = json.dumps(fjson, ensure_ascii=False)
        if before != after:
            fpath.write_text(after, "utf-8")
            files_modified += 1
            total_updated += cnt

    idx_path.write_text(json.dumps(dlg_index, ensure_ascii=False, indent=2), "utf-8")

    # Rebuild dialogueRefs for all affected characters + sync titles on existing refs
    affected_cids = {1, 20, 37, 38, 48, 67, 93, 129, 139, 255, 261}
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
                if ref.get("fileId") in TITLE_OVERRIDES:
                    ref["title"] = dict(TITLE_OVERRIDES[ref["fileId"]])

    chars_path.write_text(json.dumps(chars, ensure_ascii=False, indent=2), "utf-8")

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

    print(f"Modified {files_modified} dialogue files ({total_updated} turns updated).")
    print(f"Gerxel (#255) dialogueRefs: {len(rebuilt_refs[255])}")
    print(f"Mimae  (#261) dialogueRefs: {len(rebuilt_refs[261])}")
    print(f"Narca  (#67)  dialogueRefs: {len(rebuilt_refs[67])}")
    print(f"Remaining unnamed non-meta turns: {len(remaining)}")
    for r in remaining[:20]:
        print("  REMAINING:", r)


if __name__ == "__main__":
    main()
