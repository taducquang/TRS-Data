#!/usr/bin/env python3
"""
Verification suite for TearRing Saga Wiki tri-lingual datasets and WebP assets.

Validates:
1. EN/JA/VI coverage across characters, classes, items, terrains, titles,
   item descriptions, skills, walkthrough chapters, and >90% MB1/MG1 alignment.
2. relationships.json has 59 records and 127 directional pairs from FO 0xACF84
   with valid ROM-grounded relationship types.
3. animations.json battle entries all have frameCount >= 90 (zero <90 headers).
4. Total static/ size < 250 MB and max single file < 25 MB.
5. Zero hardcoded Windows drive letters, user home directories, or local URI schemes in tracked files.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

from PIL import Image

VALID_REL_TYPES = {"lover", "sibling", "family", "retainer", "comrade", "rival"}
FORBIDDEN_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_\[])[A-Za-z]:[/\\](?!d\+)|(?<![A-Za-z0-9_])" + "Users" + r"[/\\]|" + "file:" + "//",
    re.I,
)


def assert_trilingual_field(obj: dict, label: str, errors: list[str]) -> None:
    if not isinstance(obj, dict):
        errors.append(f"{label}: expected tri-lingual dict, got {type(obj).__name__}")
        return
    for lang in ("en", "ja", "vi"):
        val = obj.get(lang)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{label}: missing/empty '{lang}'")


def main() -> int:
    ap = argparse.ArgumentParser(description="Verify extracted TRS static/data and static/assets.")
    ap.add_argument("--data", default="static/data", help="Path to static/data")
    ap.add_argument("--static", default="static", help="Path to static root")
    ap.add_argument("--repo", default=".", help="Path to repository root for hygiene scan")
    args = ap.parse_args()

    data_dir = pathlib.Path(args.data)
    static_dir = pathlib.Path(args.static)
    repo_dir = pathlib.Path(args.repo)
    errors: list[str] = []

    # 1. Characters, titles, playable count
    chars = json.loads((data_dir / "characters.json").read_text("utf-8"))
    playable = [c for c in chars if c.get("isPlayable")]
    if len(chars) < 260:
        errors.append(f"characters.json: expected >=260 records, got {len(chars)}")
    if len(playable) != 62:
        errors.append(f"characters.json: expected 62 playable characters, got {len(playable)}")
    char_by_id = {c["id"]: c for c in chars}
    if char_by_id.get(1, {}).get("name", {}).get("en") != "Runan":
        errors.append(f"characters.json: id=1 expected 'Runan', got {char_by_id.get(1, {}).get('name')}")
    if char_by_id.get(37, {}).get("name", {}).get("en") != "Holmes":
        errors.append(f"characters.json: id=37 expected 'Holmes', got {char_by_id.get(37, {}).get('name')}")
    title_count = sum(len(c.get("titles") or []) for c in chars)
    if title_count != 75:
        errors.append(f"characters.json: expected 75 titles across characters, got {title_count}")
    expected_titles = {
        1: "Heir to Razelia",
        2: "Granadan Pirate",
        5: "Young Princess",
        14: "Reaper of Schram",
        25: "Lord of Selba",
        37: "The Sea Lion",
        47: "Lost Prince",
        162: "Dark Witch",
    }
    for t_cid, exp_en in expected_titles.items():
        actual_t = [t.get("en") for t in (char_by_id.get(t_cid, {}).get("titles") or [])]
        if exp_en not in actual_t:
            errors.append(f"characters.json: #{t_cid} expected ROM title '{exp_en}', got {actual_t}")
    if any("Wellt" in (t.get("en") or "") for c in chars for t in (c.get("titles") or [])):
        errors.append("characters.json: found stale 'Wellt' typo in character titles")

    seen_playable_bios: set[str] = set()
    for c in chars:
        assert_trilingual_field(c.get("name"), f"character#{c.get('id')}.name", errors)
        for idx_t, t in enumerate(c.get("titles") or []):
            assert_trilingual_field(t, f"character#{c.get('id')}.titles[{idx_t}]", errors)
        lore = c.get("lore")
        if not isinstance(lore, dict):
            errors.append(f"characters.json: #{c.get('id')} missing lore object")
        else:
            for lf in ("origin", "roleSummary", "biography", "storyArc"):
                assert_trilingual_field(lore.get(lf), f"character#{c.get('id')}.lore.{lf}", errors)
            if lore.get("endingNote") is not None:
                assert_trilingual_field(lore.get("endingNote"), f"character#{c.get('id')}.lore.endingNote", errors)
            quotes = lore.get("notableQuotes")
            if not isinstance(quotes, list):
                errors.append(f"characters.json: #{c.get('id')} lore.notableQuotes must be list")
            else:
                for q_i, q in enumerate(quotes):
                    if not q.get("fileId") or not isinstance(q.get("sceneId"), int):
                        errors.append(f"characters.json: #{c.get('id')} lore.notableQuotes[{q_i}] invalid fileId/sceneId")
                    assert_trilingual_field(q.get("context"), f"character#{c.get('id')}.lore.notableQuotes[{q_i}].context", errors)
                    assert_trilingual_field(q.get("text"), f"character#{c.get('id')}.lore.notableQuotes[{q_i}].text", errors)
            if "Wellt" in (lore.get("biography") or {}).get("en", ""):
                errors.append(f"characters.json: #{c.get('id')} lore.biography contains stale 'Wellt'")
        if c.get("isPlayable"):
            if not c.get("portraitPath") or not (static_dir / c["portraitPath"]).exists():
                errors.append(f"characters.json: playable #{c.get('id')} missing portraitPath {c.get('portraitPath')}")
            if not c.get("baseStats"):
                errors.append(f"characters.json: playable #{c.get('id')} missing baseStats")
            if isinstance(lore, dict):
                bio_en = str((lore.get("biography") or {}).get("en") or "")
                if len(bio_en) < 100:
                    errors.append(f"characters.json: playable #{c.get('id')} lore.biography.en < 100 chars ({len(bio_en)})")
                if bio_en in seen_playable_bios:
                    errors.append(f"characters.json: duplicate playable biography for #{c.get('id')}")
                seen_playable_bios.add(bio_en)
                if not lore.get("endingNote"):
                    errors.append(f"characters.json: playable #{c.get('id')} missing lore.endingNote")
    # Specific canonical & #46 checks (Runan, Sasha, Maruj, Holmes, Zieg, Bandit, Gram Soldier, caps, transparency)
    if char_by_id.get(1, {}).get("defaultClassId") != 67 or char_by_id.get(1, {}).get("baseLevel") != 2:
        errors.append(f"characters.json: Runan expected classId=67 lv=2, got {char_by_id.get(1, {}).get('defaultClassId')} lv={char_by_id.get(1, {}).get('baseLevel')}")
    if char_by_id.get(5, {}).get("defaultClassId") != 54 or char_by_id.get(5, {}).get("baseLevel") != 1:
        errors.append(f"characters.json: Sasha expected classId=54 lv=1, got {char_by_id.get(5, {}).get('defaultClassId')} lv={char_by_id.get(5, {}).get('baseLevel')}")
    if char_by_id.get(7, {}).get("defaultClassId") != 109 or char_by_id.get(7, {}).get("baseLevel") != 1:
        errors.append(f"characters.json: Maruj expected classId=109 (Mage) lv=1, got {char_by_id.get(7, {}).get('defaultClassId')} lv={char_by_id.get(7, {}).get('baseLevel')}")

    runan = char_by_id.get(1, {})
    runan_pids = [p.get("id") for p in runan.get("portraits") or []]
    runan_prev = runan["dialogueRefs"][0].get("preview") if runan.get("dialogueRefs") else None
    if (
        "BF499" not in runan_pids
        or not runan.get("talkPortraitPath")
        or not runan.get("dialogueRefs")
        or not isinstance(runan_prev, dict)
        or not all((runan_prev.get(l) or "").strip() for l in ("en", "ja", "vi"))
    ):
        errors.append(f"characters.json: Runan expected BF499 portrait, talkPortraitPath & tri-lingual dialogueRefs preview; got portraits={runan_pids}, talk={runan.get('talkPortraitPath')}, prev={runan_prev!r}")
    katri = char_by_id.get(20, {})
    katri_prev = katri["dialogueRefs"][0].get("preview") if katri.get("dialogueRefs") else None
    if not isinstance(katri_prev, dict) or not all((katri_prev.get(l) or "").strip() for l in ("en", "ja", "vi")):
        errors.append(f"characters.json: Katri expected tri-lingual dialogueRefs preview, got {katri_prev!r}")

    holmes = char_by_id.get(37, {})
    holmes_pids = [p.get("id") for p in holmes.get("portraits") or []]
    if "BF214" not in holmes_pids or not holmes.get("talkPortraitPath") or not holmes.get("dialogueRefs"):
        errors.append(f"characters.json: Holmes expected BF214 portrait, talkPortraitPath & dialogueRefs; got portraits={holmes_pids}, talk={holmes.get('talkPortraitPath')}, refs={len(holmes.get('dialogueRefs') or [])}")

    zieg = char_by_id.get(12, {})
    zieg_pv = zieg.get("portraits") or []
    zieg_pids = [p.get("id") for p in zieg_pv]
    if (
        zieg.get("defaultClassId") != 31
        or zieg.get("baseLevel") != 5
        or zieg.get("portraitId") != "BF029"
        or len(zieg_pv) < 2
        or zieg_pv[0].get("id") != "BF029"
        or zieg_pv[0].get("label", {}).get("en") != "Zieg"
        or zieg_pv[1].get("id") != "BF044"
        or zieg_pv[1].get("label", {}).get("en") != "Dark Knight"
    ):
        errors.append(f"characters.json: Zieg expected primary BF029 ('Zieg') + alt BF044 ('Dark Knight'), got primary={zieg.get('portraitId')} portraits={zieg_pv}")

    bandit = char_by_id.get(181, {})
    if bandit.get("portraitId") != "BF601":
        errors.append(f"characters.json: Bandit (181) expected primary portrait BF601, got {bandit.get('portraitId')}")
    gram_soldier = char_by_id.get(211, {})
    gram_pids = [p.get("id") for p in gram_soldier.get("portraits") or []]
    if "BF561" not in gram_pids:
        errors.append(f"characters.json: Gram Soldier (211) expected BF561 in portraits[], got {gram_pids}")

    for c in chars:
        if c.get("maxHpCap") != 60 or c.get("luckCap") != 30 or c.get("movCap") != 12:
            errors.append(f"characters.json: #{c.get('id')} missing stat caps (60/30/12)")
            break
        for idx_a, ap in enumerate(c.get("appearances") or []):
            assert_trilingual_field(ap.get("chapterTitle"), f"character#{c.get('id')}.appearances[{idx_a}].chapterTitle", errors)
            if errors:
                break

    udata_chars = [c for c in chars if c.get("appearances")]
    if sum(1 for c in udata_chars if c.get("baseStats")) < 215:
        errors.append(f"characters.json: expected >=215 UDATA chars with baseStats, got {sum(1 for c in udata_chars if c.get('baseStats'))}")
    bf_files = list((static_dir / "assets/sprites/portraits_bf").glob("BF*.webp"))
    if len(bf_files) < 641:
        errors.append(f"portraits_bf: expected 641 BF*.webp files, got {len(bf_files)}")
    # Transparency checks on unframed vs framed TIM portraits + ABGR1555 Lionheart / Item / EF checks
    for bf_name, want_transparent in (("BF001.webp", True), ("BF029.webp", True), ("BF231.webp", True), ("BF801.webp", True), ("BF501.webp", False)):
        bf_p = static_dir / "assets/sprites/portraits_bf" / bf_name
        if bf_p.exists():
            with Image.open(bf_p) as im_bf:
                im_rgba = im_bf.convert("RGBA")
                alpha0 = im_rgba.getpixel((0, 0))[3]
                if want_transparent and alpha0 != 0:
                    errors.append(f"portraits_bf/{bf_name}: expected corner alpha=0 (transparent), got {alpha0}")
                if not want_transparent and alpha0 != 255:
                    errors.append(f"portraits_bf/{bf_name}: expected corner alpha=255 (opaque), got {alpha0}")
                if bf_name == "BF231.webp":
                    # Side hair locks in 64x64 Lionheart portrait must be 100% opaque (no alpha=0 holes from clut[0]!=0)
                    w_b, h_b = im_rgba.size
                    hair_crop = im_rgba.crop((int(w_b * 0.16), int(h_b * 0.55), int(w_b * 0.32), int(h_b * 0.75)))
                    hair_px = list(hair_crop.get_flattened_data())
                    opaque_hair = sum(1 for px in hair_px if px[3] == 255)
                    if opaque_hair < len(hair_px) * 0.9:
                        errors.append(f"portraits_bf/BF231.webp: Lionheart hair region has white/transparent holes ({opaque_hair}/{len(hair_px)} opaque)")
    for ef_check in ("EF001/portrait.webp", "EF002/portrait.webp"):
        ef_p = static_dir / "assets/sprites/portraits" / ef_check
        if ef_p.exists():
            with Image.open(ef_p) as im_ef:
                alpha_ef = im_ef.convert("RGBA").getpixel((0, 0))[3]
                if alpha_ef != 0:
                    errors.append(f"portraits/{ef_check}: expected corner alpha=0 (transparent), got {alpha_ef}")

    # Alternate & story portrait checks (including BF650+classId isFemale cards & EF500..535 story variants)
    for alt_cid, alt_bf in (
        (1, "BF012"), (1, "EF502"), (1, "EF503"),
        (4, "BF135"), (4, "EF135"),
        (5, "BF334"), (5, "EF504"),
        (10, "EF521"),
        (12, "BF386"), (12, "EF532"), (12, "EF533"),
        (20, "EF501"), (20, "EF527"),
        (21, "BF006"),
        (22, "BF346"), (22, "EF509"),
        (33, "BF058"),
        (37, "EF513"), (37, "EF514"), (37, "EF530"),
        (47, "EF500"),
        (49, "BF417"), (49, "EF525"),
        (63, "EF000"),
        (65, "EF524"),
        (74, "EF526"),
        (76, "EF505"), (78, "EF506"),
        (89, "BF364"), (129, "BF202"), (129, "EF202"), (132, "BF430"),
        (146, "EF559"),
        (152, "BF100"), (156, "EF510"), (162, "EF534"),
        (206, "BF768"), (228, "BF790"), (266, "BF052"),
    ):
        ch_a = char_by_id.get(alt_cid, {})
        if alt_bf not in [p.get("id") for p in ch_a.get("portraits") or []]:
            errors.append(f"characters.json: char#{alt_cid} missing portrait {alt_bf}")
    if not char_by_id.get(12, {}).get("talkPortraitPath"):
        errors.append("characters.json: Zieg (#12) missing talkPortraitPath (expected EF533)")
    plum_pids = {p.get("id") for p in char_by_id.get(65, {}).get("portraits") or []}
    for bad_plum_pid in ("BF243", "EF243", "EF511"):
        if bad_plum_pid in plum_pids:
            errors.append(f"characters.json: Plum (#65) should NOT contain cut Dancer portrait {bad_plum_pid}")
    miradona = char_by_id.get(132, {})
    miradona_pids = {p.get("id") for p in miradona.get("portraits") or []}
    if miradona.get("portraitId") != "BF430" or miradona.get("talkPortraitPath") != "assets/sprites/portraits/EF430/portrait.webp":
        errors.append(f"characters.json: Miradona (#132) expected BF430/EF430, got {miradona.get('portraitId')!r} / {miradona.get('talkPortraitPath')!r}")
    if "BF123" in miradona_pids or "EF123" in miradona_pids:
        errors.append(f"characters.json: Miradona (#132) must NOT carry Ocus Villager portrait BF123/EF123")
    miradona_dfiles = {d.get("fileId") for d in miradona.get("dialogueRefs") or []}
    if "MB1_MB74" not in miradona_dfiles or "MG1_GEVMSG56" in miradona_dfiles or "MB1_MB12" in miradona_dfiles:
        errors.append(f"characters.json: Miradona (#132) unexpected dialogueRefs={sorted(miradona_dfiles)}")
    for ch_u in chars:
        if ch_u.get("isPortraitOnlyNpc"):
            continue
        msp = ch_u.get("mapSpritePath")
        msmp = ch_u.get("mapSpriteMetaPath")
        if not ch_u.get("mapSpriteId") or not msp or not (static_dir / msp).exists():
            errors.append(f"characters.json: char#{ch_u['id']} invalid/missing mapSpritePath {msp!r}")
            break
        if not msmp or not (static_dir / msmp).exists():
            errors.append(f"characters.json: char#{ch_u['id']} invalid/missing mapSpriteMetaPath {msmp!r}")
            break
        if ch_u.get("isPlayable") and "units_chars/" not in str(msp):
            errors.append(f"characters.json: playable #{ch_u['id']} expected units_chars/ personal sprite, got {msp!r}")
            break
    units_chars_cnt = len(list((static_dir / "assets/sprites/units_chars").glob("*.webp")))
    if units_chars_cnt < 100:
        errors.append(f"units_chars: expected >=100 personal character sprites, got {units_chars_cnt}")
    if char_by_id.get(5, {}).get("mapSpriteId") != "U054":
        errors.append(f"characters.json: Sasha (#5) expected mapSpriteId='U054', got {char_by_id.get(5, {}).get('mapSpriteId')!r}")
    if char_by_id.get(33, {}).get("mapSpriteId") != "U209":
        errors.append(f"characters.json: San (#33) expected mapSpriteId='U209', got {char_by_id.get(33, {}).get('mapSpriteId')!r}")
    for non_pc in (c for c in chars if not c.get("isPlayable")):
        if non_pc.get("promotionSkills"):
            errors.append(f"characters.json: non-playable char#{non_pc['id']} unexpectedly has promotionSkills")
            break
    for pc_u in chars:
        pr_u = pc_u.get("promotion")
        if pr_u and pr_u.get("status") == "none" and pr_u.get("superProofEligible"):
            errors.append(f"characters.json: non-promotable char#{pc_u['id']} has superProofEligible=True")
            break
    narron_ps = {(ps.get("classId"), ps.get("skillId")) for ps in char_by_id.get(16, {}).get("promotionSkills") or []}
    if not ({(15, 6), (15, 9)}.issubset(narron_ps)):
        errors.append(f"characters.json: Narron (#16) missing Gold Paladin Continue/Big Shield promotionSkills, got {narron_ps}")
    for c_pv in chars:
        pvs = c_pv.get("portraits") or []
        for l_c in ("en", "ja", "vi"):
            lbl_vals = [(pv.get("label") or {}).get(l_c) for pv in pvs]
            if len(lbl_vals) != len(set(lbl_vals)):
                errors.append(f"characters.json: char#{c_pv['id']} duplicate portraits[].label[{l_c}]: {lbl_vals}")
                break
    carla_en_lbls = [(pv.get("label") or {}).get("en") for pv in char_by_id.get(162, {}).get("portraits") or []]
    if carla_en_lbls != ["Witch", "Story / Casual", "Dark Witch Cloak"]:
        errors.append(f"characters.json: Carla (#162) expected ['Witch', 'Story / Casual', 'Dark Witch Cloak'], got {carla_en_lbls}")
    enteh_pvs = char_by_id.get(10, {}).get("portraits") or []
    enteh_ids = [pv.get("id") for pv in enteh_pvs]
    for bad_ep in ("BF008", "BF416", "BF425", "EF507", "EF508"):
        if bad_ep in enteh_ids:
            errors.append(f"characters.json: Enteh (#10) should not contain {bad_ep}, got {enteh_ids}")
    runan_ids = [p.get("id") for p in char_by_id.get(1, {}).get("portraits") or []]
    if "EF012" in runan_ids:
        errors.append(f"characters.json: Runan (#1) should not contain EF012, got {runan_ids}")
    valid_roster_groups = {"playable", "boss", "npc", "trial", "common_enemy", "named_no_portrait"}
    rg_counts: dict[str, int] = {k: 0 for k in valid_roster_groups}
    for c_rg in chars:
        rg = c_rg.get("rosterGroup")
        if rg not in valid_roster_groups:
            errors.append(f"characters.json: char#{c_rg['id']} invalid/missing rosterGroup {rg!r}")
        else:
            rg_counts[rg] += 1
    for rg_k, rg_cnt in rg_counts.items():
        if rg_cnt == 0:
            errors.append(f"characters.json: rosterGroup {rg_k!r} is empty")
    if rg_counts.get("trial") != 33:
        errors.append(f"characters.json: expected 33 trial characters, got {rg_counts.get('trial')}")
    for tr_cid in (46, 166):
        if char_by_id.get(tr_cid, {}).get("rosterGroup") != "trial":
            errors.append(f"characters.json: char#{tr_cid} expected rosterGroup='trial', got {char_by_id.get(tr_cid, {}).get('rosterGroup')!r}")
    katri_pvs = {pv.get("id"): (pv.get("label") or {}).get("en") for pv in (char_by_id.get(20, {}).get("portraits") or [])}
    if katri_pvs.get("EF501") != "Full Portrait" or katri_pvs.get("EF527") != "Tearful Full Portrait":
        errors.append(f"characters.json: Katri (#20) portrait labels mismatch: {katri_pvs}")
    ef521_enteh = next((pv for pv in enteh_pvs if pv.get("id") == "EF521"), None)
    if not ef521_enteh or (ef521_enteh.get("label") or {}) != {"en": "Full Portrait", "ja": "立ち絵（全身）", "vi": "Chân dung toàn thân"}:
        errors.append(f"characters.json: Enteh (#10) EF521 expected Full Portrait, got {ef521_enteh}")
    ef425_enteh = next((pv for pv in enteh_pvs if pv.get("id") == "EF425"), None)
    if not ef425_enteh or (ef425_enteh.get("label") or {}).get("en") != "Princess Maeve":
        errors.append(f"characters.json: Enteh (#10) expected EF425 Princess Maeve portrait, got {ef425_enteh}")
    enteh_ref_files = {d.get("fileId") for d in (char_by_id.get(10, {}).get("dialogueRefs") or [])}
    if not {"MB1_MB48", "MG1_GEVMSG33"}.issubset(enteh_ref_files):
        errors.append(f"characters.json: Enteh (#10) dialogueRefs missing MB1_MB48/MG1_GEVMSG33, got {sorted(enteh_ref_files)}")
    if 1007 in char_by_id:
        errors.append("characters.json: duplicate Story NPC #1007 (Princess Maeve) must be merged into Enteh (#10)")

    # 1b. Portrait-Only Story NPCs (#1001..#1015, excluding merged #1007) & corrected dialogue speaker names
    rom_chars = [c for c in chars if not c.get("isPortraitOnlyNpc")]
    if len(rom_chars) != 268:
        errors.append(f"characters.json: expected 268 ROM unit records, got {len(rom_chars)}")
    story_npcs = [c for c in chars if c.get("isPortraitOnlyNpc")]
    if len(story_npcs) != 14:
        errors.append(f"characters.json: expected 14 portrait-only Story NPCs, got {len(story_npcs)}")
    for snpc in story_npcs:
        expected_rg = "named_no_portrait" if snpc.get("id") in (1010, 1011, 1014) else "npc"
        if snpc.get("rosterGroup") != expected_rg or snpc.get("role") != "npc" or snpc.get("isPlayable"):
            errors.append(f"characters.json: Story NPC #{snpc.get('id')} invalid rosterGroup/role/isPlayable (got {snpc.get('rosterGroup')!r}, expected {expected_rg!r})")
        if snpc.get("titles"):
            errors.append(f"characters.json: Story NPC #{snpc.get('id')} must have empty titles list")
        pp = snpc.get("portraitPath")
        tp = snpc.get("talkPortraitPath")
        if not pp or not (static_dir / pp).exists() or not tp or not (static_dir / tp).exists():
            errors.append(f"characters.json: Story NPC #{snpc.get('id')} missing BF/EF portrait file ({pp!r} / {tp!r})")
        if not snpc.get("dialogueRefs"):
            errors.append(f"characters.json: Story NPC #{snpc.get('id')} has empty dialogueRefs")
    for non_enemy_cid in (79, 80, 81, 127, 129, 179, 252, 253):
        ne_ch = char_by_id.get(non_enemy_cid, {})
        if ne_ch.get("rosterGroup") != "npc" or ne_ch.get("role") != "npc":
            errors.append(f"characters.json: #{non_enemy_cid} expected rosterGroup='npc' & role='npc', got {ne_ch.get('rosterGroup')!r} / {ne_ch.get('role')!r}")
    for sn_id, exp_en, exp_bf, min_refs in (
        (1001, "Eugen", "BF132", 60),
        (1002, "Queen Liza", "BF143", 5),
        (1003, "Admiral Vals", "BF022", 1),
        (1004, "Bishop Law", "BF367", 8),
        (1005, "Ellet", "BF019", 2),
        (1006, "Count Tatus", "BF383", 2),
    ):
        got_sn = char_by_id.get(sn_id, {})
        if (got_sn.get("name") or {}).get("en") != exp_en or got_sn.get("portraitId") != exp_bf:
            errors.append(f"characters.json: Story NPC #{sn_id} expected ({exp_en}, {exp_bf}), got ({(got_sn.get('name') or {}).get('en')!r}, {got_sn.get('portraitId')!r})")
        if len(got_sn.get("dialogueRefs") or []) < min_refs:
            errors.append(f"characters.json: Story NPC #{sn_id} expected >= {min_refs} dialogueRefs, got {len(got_sn.get('dialogueRefs') or [])}")
    carina_files = {d.get("fileId") for d in (char_by_id.get(1010, {}).get("dialogueRefs") or [])}
    if carina_files != {"MB1_MB69"}:
        errors.append(f"characters.json: Carina (#1010) expected dialogueRefs={{'MB1_MB69'}}, got {sorted(carina_files)}")
    if char_by_id.get(228, {}).get("rosterGroup") != "common_enemy":
        errors.append(f"characters.json: Civilian (#228) must be removed from npc tab (expected common_enemy), got {char_by_id.get(228, {}).get('rosterGroup')!r}")
    marlon = char_by_id.get(122, {})
    if marlon.get("rosterGroup") != "npc" or marlon.get("role") != "npc":
        errors.append(f"characters.json: Marlon (#122) expected rosterGroup='npc' and role='npc', got rosterGroup={marlon.get('rosterGroup')!r} role={marlon.get('role')!r}")
    for npc_chk in (c for c in chars if c.get("rosterGroup") == "npc"):
        if npc_chk.get("id") in (252, 253):
            continue
        if not npc_chk.get("dialogueRefs"):
            errors.append(f"characters.json: NPC #{npc_chk.get('id')} has no dialogueRefs")
    martha = char_by_id.get(1012, {})
    martha_pids = [p.get("id") for p in (martha.get("portraits") or [])]
    if martha.get("portraitId") != "EF546" or martha.get("portraitPath") != "assets/sprites/portraits/EF546/portrait.webp" or martha_pids != ["EF546"]:
        errors.append(f"characters.json: Martha (#1012) expected EF546 dialogue-only portrait, got pid={martha.get('portraitId')!r} path={martha.get('portraitPath')!r} variants={martha_pids}")
    for fid_chk, bad_lbl in (
        ("MB1_MB146", "Elder Woman"),
        ("MG1_GEVMSG40", "Fleet Captain"),
        ("MG1_GEVMSG33", "Royal Envoy"),
    ):
        df_chk = (data_dir / f"dialogues/files/{fid_chk}.json").read_text("utf-8")
        if bad_lbl in df_chk:
            errors.append(f"dialogues/files/{fid_chk}.json: still contains mislabeled speaker {bad_lbl!r}")

    # 1c. Appearances deduplication & true UDATA -> BMxx map accuracy
    for c_ap in chars:
        seen_ap: set[tuple[str, int, int]] = set()
        for ap in c_ap.get("appearances") or []:
            ak = (str(ap.get("mapId") or ap.get("file")), int(ap.get("classId") or 0), int(ap.get("level") or 0))
            if ak in seen_ap:
                errors.append(f"characters.json: #{c_ap['id']} duplicate appearance {ak}")
                break
            seen_ap.add(ak)
    golgotha_maps = [a.get("mapId") for a in (char_by_id.get(116, {}).get("appearances") or []) if a.get("mapId")]
    if golgotha_maps != ["BM19"]:
        errors.append(f"characters.json: Golgotha (#116) expected mapIds=['BM19'], got {golgotha_maps}")
    lentz_maps = [a.get("mapId") for a in (char_by_id.get(175, {}).get("appearances") or []) if a.get("mapId")]
    if lentz_maps != ["BM16", "BM19"]:
        errors.append(f"characters.json: Lentzenheimer (#175) expected mapIds=['BM16', 'BM19'], got {lentz_maps}")
    poem_maps = [a.get("mapId") for a in (char_by_id.get(168, {}).get("appearances") or []) if a.get("mapId")]
    if poem_maps != ["BM11"]:
        errors.append(f"characters.json: Poem (#168) expected mapIds=['BM11'], got {poem_maps}")
    zepp_maps = [a.get("mapId") for a in (char_by_id.get(169, {}).get("appearances") or []) if a.get("mapId")]
    if zepp_maps != ["BM28"]:
        errors.append(f"characters.json: Zepp (#169) expected mapIds=['BM28'], got {zepp_maps}")

    # 2. Classes
    classes = json.loads((data_dir / "classes.json").read_text("utf-8"))
    if len(classes) != 152:
        errors.append(f"classes.json: expected 152 classes, got {len(classes)}")
    for cl_u in classes:
        cmsp = cl_u.get("mapSpritePath")
        if not cl_u.get("mapSpriteId") or not cmsp or not (static_dir / cmsp).exists():
            errors.append(f"classes.json: class#{cl_u['id']} invalid/missing mapSpritePath {cmsp!r}")
            break
    cls_by_id = {c["id"]: c for c in classes}
    if cls_by_id.get(4, {}).get("name", {}).get("en") != "Mage":
        errors.append(f"classes.json: id=4 expected 'Mage', got {cls_by_id.get(4, {}).get('name')}")
    cls_with_card = sum(1 for cl in classes if cl.get("classPortraitPath"))
    if cls_with_card < 107:
        errors.append(f"classes.json: expected >=107 valid (non-placeholder) classPortraitPath entries, got {cls_with_card}")
    cls_with_alt = sum(1 for cl in classes if cl.get("altClassPortraitPath"))
    if cls_with_alt < 30:
        errors.append(f"classes.json: expected >=30 valid BF653..BF792 altClassPortraitPath entries, got {cls_with_alt}")
    if cls_by_id.get(5, {}).get("classPortraitPath") != "assets/sprites/portraits_bf/BF655.webp":
        errors.append(f"classes.json: Troubadour (#5) expected BF655, got {cls_by_id.get(5, {}).get('classPortraitPath')}")
    if cls_by_id.get(142, {}).get("classPortraitPath") != "assets/sprites/portraits_bf/BF792.webp":
        errors.append(f"classes.json: Queen (#142) expected BF792, got {cls_by_id.get(142, {}).get('classPortraitPath')}")
    xbox_md5s: set[str] = set()
    import hashlib
    for xb_name in ("BF533.webp", "BF505.webp"):
        xb_p = static_dir / "assets/sprites/portraits_bf" / xb_name
        if xb_p.exists():
            with Image.open(xb_p) as im_xb:
                xbox_md5s.add(hashlib.md5(im_xb.convert("RGBA").tobytes()).hexdigest())
    for cl in classes:
        assert_trilingual_field(cl.get("name"), f"class#{cl.get('id')}.name", errors)
        if cl.get("classBaseHp") is None or cl.get("maxHpCap") != 60 or cl.get("luckCap") != 30 or cl.get("movCap") != 12:
            errors.append(f"classes.json: class#{cl.get('id')} missing classBaseHp or caps (60/30/12)")
            break
        for cp in (cl.get("classPortraitPath"), cl.get("altClassPortraitPath")):
            if cp and xbox_md5s:
                with Image.open(static_dir / cp) as im_c:
                    if hashlib.md5(im_c.convert("RGBA").tobytes()).hexdigest() in xbox_md5s:
                        errors.append(f"classes.json: class#{cl.get('id')} references X-box placeholder {cp}")
                        break

    # 3. Items & item descriptions
    items = json.loads((data_dir / "items.json").read_text("utf-8"))
    active_items = [i for i in items if not i.get("isStub")]
    if len(items) != 232 or len(active_items) != 204:
        errors.append(f"items.json: expected 232 total / 204 active, got {len(items)} / {len(active_items)}")
    items_with_art = sum(1 for it in active_items if it.get("artworkPath"))
    if items_with_art < 170:
        errors.append(f"items.json: expected >=170 active items with artworkPath, got {items_with_art}")
    weapon_grp_cnt = sum(1 for it in items if it.get("itemGroup") == "weapon")
    item_grp_cnt = sum(1 for it in items if it.get("itemGroup") == "item")
    if weapon_grp_cnt != 128 or item_grp_cnt != 104:
        errors.append(f"items.json: expected 128 weapon + 104 item itemGroup split, got {weapon_grp_cnt} / {item_grp_cnt}")
    item_by_id_chk = {it["id"]: it for it in items}
    for chk_id, exp_art in ((1, "assets/sprites/portraits_bf/BF801.webp"), (129, "assets/sprites/portraits_bf/BF925.webp"), (133, "assets/sprites/portraits_bf/BF929.webp"), (188, "assets/sprites/portraits_bf/BF971.webp"), (202, "assets/sprites/portraits_bf/BF974.webp"), (204, "assets/sprites/portraits_bf/BF976.webp"), (47, None), (175, None)):
        got_art = item_by_id_chk.get(chk_id, {}).get("artworkPath")
        if got_art != exp_art:
            errors.append(f"items.json: item#{chk_id} expected artworkPath={exp_art!r}, got {got_art!r}")
    for it in active_items:
        assert_trilingual_field(it.get("name"), f"item#{it.get('id')}.name", errors)
        assert_trilingual_field(it.get("description"), f"item#{it.get('id')}.description", errors)
    for ring_id, ring_owner in ((143, 48), (144, 10), (145, 20), (146, 49)):
        r_row = item_by_id_chk.get(ring_id, {})
        if r_row.get("exclusiveCharId") != ring_owner:
            errors.append(f"items.json: ring#{ring_id} expected exclusiveCharId={ring_owner}, got {r_row.get('exclusiveCharId')!r}")
        if r_row.get("relatedCharIds"):
            errors.append(f"items.json: ring#{ring_id} must not set relatedCharIds")
        assert_trilingual_field(r_row.get("usageNote"), f"item#{ring_id}.usageNote", errors)
        if ring_id in (143, 144, 146) and "cannot be used" not in str((r_row.get("usageNote") or {}).get("en") or "").lower():
            errors.append(f"items.json: non-usable ring#{ring_id} usageNote must state it cannot be used")
    leda_ring_en = str(((item_by_id_chk.get(146) or {}).get("usageNote") or {}).get("en") or "")
    if "Princess Tita" not in leda_ring_en or "never uses" not in leda_ring_en.lower():
        errors.append("items.json: ring#146 (Ring of Leda) usageNote must state Tia never uses it and note Princess Tita")
    for sw_id, sw_owner in ((27, 1), (28, 47), (29, 37), (30, 49)):
        s_row = item_by_id_chk.get(sw_id, {})
        if s_row.get("exclusiveCharId") != sw_owner:
            errors.append(f"items.json: sacredSword#{sw_id} expected exclusiveCharId={sw_owner}, got {s_row.get('exclusiveCharId')!r}")
        if s_row.get("relatedCharIds"):
            errors.append(f"items.json: sacredSword#{sw_id} must not set relatedCharIds")
        assert_trilingual_field(s_row.get("usageNote"), f"item#{sw_id}.usageNote", errors)
    if item_by_id_chk.get(174, {}).get("exclusiveCharId") != 5 or item_by_id_chk.get(174, {}).get("relatedCharIds"):
        errors.append("items.json: item#174 (*Pegasus Flute) expected exclusiveCharId=5 and no relatedCharIds")
    assert_trilingual_field(item_by_id_chk.get(174, {}).get("usageNote"), "item#174.usageNote", errors)
    for non_excl_id in (201, 202, 204):
        ne_row = item_by_id_chk.get(non_excl_id, {})
        if ne_row.get("exclusiveCharId") or ne_row.get("relatedCharIds") or ne_row.get("usageNote"):
            errors.append(f"items.json: non-exclusive item#{non_excl_id} must not have exclusiveCharId, relatedCharIds, or usageNote")
    rapier_row = item_by_id_chk.get(5, {})
    if rapier_row.get("exclusiveCharId") != 1 or rapier_row.get("relatedCharIds"):
        errors.append(f"items.json: item#5 (Rapier) expected exclusiveCharId=1 and no relatedCharIds, got {rapier_row}")
    assert_trilingual_field(rapier_row.get("usageNote"), "item#5.usageNote", errors)
    r_note_en = str((rapier_row.get("usageNote") or {}).get("en") or "")
    if "Runan" not in r_note_en or "Sennet" not in r_note_en or "BM93" not in r_note_en:
        errors.append("items.json: item#5 (Rapier) usageNote must mention Runan, Sennet, and BM93")
    wundergust_row = item_by_id_chk.get(92, {})
    if wundergust_row.get("exclusiveCharId") != 7 or wundergust_row.get("exclusiveCharIds") != [7, 50]:
        errors.append(f"items.json: item#92 (*Wundergust) expected exclusiveCharId=7 and exclusiveCharIds=[7, 50], got {wundergust_row}")
    assert_trilingual_field(wundergust_row.get("usageNote"), "item#92.usageNote", errors)
    w_note_en = str((wundergust_row.get("usageNote") or {}).get("en") or "")
    if "Eisenbach" not in w_note_en or "Maruj" not in w_note_en:
        errors.append("items.json: item#92 (*Wundergust) usageNote must mention both Eisenbach and Maruj")

    # 3b. Authentic PS1 items_sheet.webp & exact iconIndex checks
    item_sheet_p = static_dir / "assets/ui/icons/items_sheet.webp"
    if not item_sheet_p.exists():
        errors.append(f"items_sheet: missing {item_sheet_p}")
    else:
        with Image.open(item_sheet_p) as im_it:
            if im_it.size != (256, 256):
                errors.append(f"items_sheet: expected 256x256, got {im_it.size}")
            else:
                im_it_rgba = im_it.convert("RGBA")
                for slot_idx in range(176):
                    tx, ty = (slot_idx % 16) * 16, (slot_idx // 16) * 16
                    tile_im = im_it_rgba.crop((tx, ty, tx + 16, ty + 16))
                    if not any(px[3] > 0 for px in tile_im.get_flattened_data()):
                        errors.append(f"items_sheet: slot {slot_idx} is completely transparent")
                        break
                for br_slot in (109, 110):
                    bx, by = (br_slot % 16) * 16, (br_slot // 16) * 16
                    if im_it_rgba.getpixel((bx, by))[3] != 0:
                        errors.append(f"items_sheet: breath slot {br_slot} corner (0,0) must be transparent")
    for it_row in items:
        ii_val = it_row.get("iconIndex")
        if not isinstance(ii_val, int) or not (0 <= ii_val <= 175):
            errors.append(f"items.json: item#{it_row.get('id')} invalid iconIndex {ii_val!r}")
            break
    for chk_iid, exp_icon in (
        (1, 0), (13, 12), (14, 13), (25, 24), (27, 26), (31, 30),
        (47, 46), (63, 62), (74, 73), (79, 78), (80, 79), (98, 97),
        (110, 109), (111, 110), (112, 111), (113, 112), (129, 128), (138, 137),
        (169, 168), (170, 169), (174, 173), (175, 174), (188, 174),
        (202, 175), (203, 150), (204, 173),
    ):
        got_icon = item_by_id_chk.get(chk_iid, {}).get("iconIndex")
        if got_icon != exp_icon:
            errors.append(f"items.json: item#{chk_iid} expected iconIndex={exp_icon}, got {got_icon!r}")

    # 4. Terrains
    terrains = json.loads((data_dir / "terrains.json").read_text("utf-8"))
    if len(terrains) != 27:
        errors.append(f"terrains.json: expected 27 terrains, got {len(terrains)}")
    terr_by_id = {t["id"]: t for t in terrains}
    if terr_by_id.get(0, {}).get("name", {}).get("en") != "Plains":
        errors.append(f"terrains.json: id=0 expected 'Plains', got {terr_by_id.get(0, {}).get('name')}")
    if terr_by_id.get(24, {}).get("name", {}).get("en") != "Fort":
        errors.append(f"terrains.json: id=24 expected 'Fort', got {terr_by_id.get(24, {}).get('name')}")
    for tr in terrains:
        assert_trilingual_field(tr.get("name"), f"terrain#{tr.get('id')}.name", errors)

    # 5. Skills & PS1 skills_sheet.webp
    skills = json.loads((data_dir / "skills.json").read_text("utf-8"))
    if len(skills) != 32:
        errors.append(f"skills.json: expected 32 skills, got {len(skills)}")
    skill_sheet_p = static_dir / "assets/ui/icons/skills_sheet.webp"
    if not skill_sheet_p.exists():
        errors.append(f"skills_sheet: missing {skill_sheet_p}")
    else:
        with Image.open(skill_sheet_p) as im_sk:
            if im_sk.size != (256, 256):
                errors.append(f"skills_sheet: expected 256x256, got {im_sk.size}")
            else:
                # Verify Charisma tile #26 (col 10, row 1) uses authentic olive-green + gold palette (not blue)
                tile_charisma = im_sk.convert("RGBA").crop((10 * 16, 1 * 16, 11 * 16, 2 * 16))
                opaque_px = [px for px in tile_charisma.get_flattened_data() if px[3] > 0]
                blue_px = sum(1 for r, g, b, _ in opaque_px if b > g + 40 and b > r + 40)
                if not opaque_px or blue_px > len(opaque_px) // 4:
                    errors.append(f"skills_sheet: Charisma tile#26 looks blue instead of olive-green/gold (blue_px={blue_px}/{len(opaque_px)})")
    skill_by_id_chk: dict[int, dict[str, Any]] = {}
    for sk in skills:
        sid = sk.get("id")
        skill_by_id_chk[sid] = sk
        assert_trilingual_field(sk.get("name"), f"skill#{sid}.name", errors)
        assert_trilingual_field(sk.get("description"), f"skill#{sid}.description", errors)
        ic_idx = sk.get("iconIndex")
        if not isinstance(ic_idx, int) or not (0 <= ic_idx <= 255):
            errors.append(f"skills.json: skill#{sid} invalid iconIndex {ic_idx!r}")
        seen_lr_cids: set[int] = set()
        for lr in (sk.get("learners") or {}).get("characters") or []:
            l_cid = lr.get("charId")
            if l_cid in seen_lr_cids:
                errors.append(f"skills.json: skill#{sid} duplicate learner char#{l_cid}")
                break
            seen_lr_cids.add(l_cid)
            l_ch = char_by_id.get(l_cid, {})
            if l_ch.get("role") != "playable" or l_cid in (26, 42):
                errors.append(f"skills.json: skill#{sid} non-playable learner char#{l_cid} ({l_ch.get('name')})")
                break
        for l_clsid in (sk.get("learners") or {}).get("classes") or []:
            l_cls = cls_by_id.get(l_clsid, {})
            cl_en = ((l_cls.get("name") or {}).get("en") or "").strip()
            cl_ja = ((l_cls.get("name") or {}).get("ja") or "").strip()
            if cl_en in ("", "-", "—") or cl_ja in ("", "ー", "-", "—"):
                errors.append(f"skills.json: skill#{sid} placeholder/unnamed class#{l_clsid} ({l_cls.get('name')})")
    # Every playable hero's innate, level-up, and promotion skills must appear in skills.json learners
    for p_ch in char_by_id.values():
        if not p_ch.get("isPlayable"):
            continue
        p_cid = p_ch["id"]
        expected_sids = set(p_ch.get("innateSkillIds") or [])
        expected_sids |= {cs["skillId"] for cs in (p_ch.get("conditionalSkills") or [])}
        expected_sids |= {ps["skillId"] for ps in (p_ch.get("promotionSkills") or []) if ps.get("skillId") is not None}
        for e_sid in sorted(expected_sids):
            if e_sid in skill_by_id_chk:
                listed_cids = {x.get("charId") for x in (skill_by_id_chk[e_sid].get("learners") or {}).get("characters") or []}
                if p_cid not in listed_cids:
                    errors.append(f"skills.json: skill#{e_sid} missing playable learner char#{p_cid} ({p_ch.get('name', {}).get('en')})")
                    break
    # Spot-check key innate/promotion/event additions (Yoda Dragon Saint, Plum Dance, Runan/Holmes Charisma)
    if 69 not in {x.get("charId") for x in (skill_by_id_chk.get(1, {}).get("learners") or {}).get("characters") or []}:
        errors.append("skills.json: Dragon Saint (#1) must include Yoda (#69)")
    if 65 not in {x.get("charId") for x in (skill_by_id_chk.get(13, {}).get("learners") or {}).get("characters") or []}:
        errors.append("skills.json: Dance (#13) must include Plum (#65)")
    charisma_cids = {x.get("charId") for x in (skill_by_id_chk.get(23, {}).get("learners") or {}).get("characters") or []}
    if not ({1, 37} <= charisma_cids):
        errors.append(f"skills.json: Charisma (#23) must include Runan (#1) and Holmes (#37), got {sorted(charisma_cids)}")
    arena_skill = skill_by_id_chk.get(42, {})
    if 86 in ((arena_skill.get("learners") or {}).get("classes") or []):
        errors.append("skills.json: Arena Fighter (#42) must not include unused placeholder class #86")

    # 5b. Shops & map/town location refs
    shops_data = json.loads((data_dir / "shops.json").read_text("utf-8"))
    shop_entries_chk = shops_data.get("entries", [])
    if len(shop_entries_chk) != 85:
        errors.append(f"shops.json: expected 85 entries, got {len(shop_entries_chk)}")
    shops_with_map = 0
    for sh_c in shop_entries_chk:
        m_refs = sh_c.get("maps")
        if not isinstance(m_refs, list) or not m_refs:
            errors.append(f"shops.json: shop#{sh_c.get('index')} missing non-empty maps array")
            break
        for mr in m_refs:
            assert_trilingual_field(mr.get("label"), f"shop#{sh_c.get('index')}.maps.label", errors)
        if any(mr.get("mapId") for mr in m_refs):
            shops_with_map += 1
    if shops_with_map < 37:
        errors.append(f"shops.json: expected >=37 shops with verified mapId links, got {shops_with_map}")

    # 6. Walkthrough tri-lingual chapters & ending slides
    wt = json.loads((data_dir / "walkthrough.json").read_text("utf-8"))
    chapters = wt.get("chapters", [])
    wt_chapter_ids = {ch.get("id") for ch in chapters if ch.get("id")}
    item_ids_set = {it["id"] for it in items}
    for pc in playable:
        pcid = pc["id"]
        pr = pc.get("promotion")
        if not isinstance(pr, dict) or pr.get("status") not in ("none", "item", "story", "special"):
            errors.append(f"characters.json: playable #{pcid} invalid promotion {pr!r}")
        else:
            if not isinstance(pr.get("superProofEligible"), bool):
                errors.append(f"characters.json: playable #{pcid} missing superProofEligible bool")
            assert_trilingual_field(pr.get("summary"), f"character#{pcid}.promotion.summary", errors)
            for s_i, st in enumerate(pr.get("steps") or []):
                assert_trilingual_field(st.get("targetClassName"), f"character#{pcid}.promotion.steps[{s_i}].targetClassName", errors)
                assert_trilingual_field(st.get("note"), f"character#{pcid}.promotion.steps[{s_i}].note", errors)
                if st.get("targetClassId") is not None and st["targetClassId"] not in cls_by_id:
                    errors.append(f"characters.json: playable #{pcid} unknown targetClassId {st['targetClassId']}")
                if st.get("itemId") is not None and st["itemId"] not in item_ids_set:
                    errors.append(f"characters.json: playable #{pcid} unknown promotion itemId {st['itemId']}")
                st_msp = st.get("mapSpritePath")
                st_msmp = st.get("mapSpriteMetaPath")
                if st.get("targetClassId") is not None:
                    if not st_msp or not (static_dir / st_msp).exists() or "units_chars/" not in str(st_msp):
                        errors.append(f"characters.json: playable #{pcid} promo step[{s_i}] invalid/missing mapSpritePath {st_msp!r}")
                    if not st_msmp or not (static_dir / st_msmp).exists():
                        errors.append(f"characters.json: playable #{pcid} promo step[{s_i}] invalid/missing mapSpriteMetaPath {st_msmp!r}")
        ji = pc.get("joinInfo")
        if not isinstance(ji, dict) or ji.get("chapterId") not in wt_chapter_ids:
            errors.append(f"characters.json: playable #{pcid} invalid joinInfo {ji!r}")
        else:
            assert_trilingual_field(ji.get("text"), f"character#{pcid}.joinInfo.text", errors)
    # Sasha (id=5) dual-step promotion check
    sasha_steps = (char_by_id.get(5, {}).get("promotion") or {}).get("steps") or []
    if len(sasha_steps) != 2 or sasha_steps[0].get("itemId") != 174 or sasha_steps[1].get("itemId") != 204:
        errors.append(f"characters.json: Sasha (5) expected 2-step promotion (item 174 -> 204), got {sasha_steps}")

    # Curated Character Facts & Interactions validation ({char:ID} refs & dialogueRef integrity)
    fact_chars_cnt = 0
    fact_dlg_cache: dict[str, set[int]] = {}
    fact_jargon_pat = re.compile(r"0x[0-9A-Fa-f]+|b_func_|D_800|SLPS_|TRS-Remake|\bflag\s+", re.IGNORECASE)
    for ch_f in chars:
        f_list = (ch_f.get("lore") or {}).get("facts") or []
        if not f_list:
            continue
        fact_chars_cnt += 1
        for fi, ft in enumerate(f_list):
            f_cat = ft.get("category")
            if f_cat not in (None, "fact", "interaction"):
                errors.append(f"character#{ch_f['id']}.lore.facts[{fi}]: unexpected category {f_cat!r}")
            assert_trilingual_field(ft.get("title"), f"character#{ch_f['id']}.lore.facts[{fi}].title", errors)
            assert_trilingual_field(ft.get("text"), f"character#{ch_f['id']}.lore.facts[{fi}].text", errors)
            for lang_k in ("en", "ja", "vi"):
                for fld in ("title", "text"):
                    txt_val = str((ft.get(fld) or {}).get(lang_k) or "")
                    if fact_jargon_pat.search(txt_val):
                        errors.append(f"character#{ch_f['id']}.lore.facts[{fi}].{fld}.{lang_k}: leaked ROM/decomp jargon in {txt_val!r}")
                    for cm in re.finditer(r"\{char:(\d+)\}", txt_val):
                        ref_cid = int(cm.group(1))
                        if ref_cid not in char_by_id:
                            errors.append(f"character#{ch_f['id']}.lore.facts[{fi}].{fld}: unknown inline char ref {ref_cid}")
                    for im in re.finditer(r"\{item:(\d+)\}", txt_val):
                        ref_iid = int(im.group(1))
                        if ref_iid not in item_ids_set:
                            errors.append(f"character#{ch_f['id']}.lore.facts[{fi}].{fld}: unknown inline item ref {ref_iid}")
            dr = ft.get("dialogueRef")
            if dr:
                dfid = str(dr.get("fileId") or "")
                dsid = dr.get("sceneId")
                dfpath = data_dir / f"dialogues/files/{dfid}.json"
                if not dfid or not dfpath.exists():
                    errors.append(f"character#{ch_f['id']}.lore.facts[{fi}]: missing dialogue file {dfid!r}")
                else:
                    if dfid not in fact_dlg_cache:
                        d_raw = json.loads(dfpath.read_text("utf-8"))
                        fact_dlg_cache[dfid] = {int(e["recordId"]) for e in d_raw.get("entries", []) if not e.get("isMetadata") and e.get("recordId") is not None}
                    if dsid not in fact_dlg_cache[dfid]:
                        errors.append(f"character#{ch_f['id']}.lore.facts[{fi}]: missing recordId {dsid} in {dfid}")
    # Facts vs Interactions categorization regression checks
    for fonly_cid in (31, 65, 44, 1012):
        flist = (char_by_id.get(fonly_cid, {}).get("lore") or {}).get("facts") or []
        f_cnt = sum(1 for f in flist if f.get("category") != "interaction")
        i_cnt = sum(1 for f in flist if f.get("category") == "interaction")
        if f_cnt < 1 or i_cnt != 0:
            errors.append(f"characters.json: #{fonly_cid} must have >=1 fact and 0 interactions, got facts={f_cnt}, interactions={i_cnt}")
    for both_cid in (6, 12, 3, 4, 28, 74):
        flist = (char_by_id.get(both_cid, {}).get("lore") or {}).get("facts") or []
        f_cnt = sum(1 for f in flist if f.get("category") != "interaction")
        i_cnt = sum(1 for f in flist if f.get("category") == "interaction")
        if f_cnt < 1 or i_cnt < 1:
            errors.append(f"characters.json: #{both_cid} must have >=1 fact AND >=1 interaction, got facts={f_cnt}, interactions={i_cnt}")
    for inter_cid in (
        12, 6, 162, 38, 14, 175, 9, 69, 18, 21, 74, 174, 3, 13, 19, 5,
        24, 41, 35, 32, 30, 15, 34, 73, 143, 239, 1, 37, 47, 49, 255,
    ):
        flist = (char_by_id.get(inter_cid, {}).get("lore") or {}).get("facts") or []
        i_cnt = sum(1 for f in flist if f.get("category") == "interaction")
        if i_cnt < 1:
            errors.append(f"characters.json: #{inter_cid} expected >=1 battle interaction, got {i_cnt}")
    yoda_facts = (char_by_id.get(69, {}).get("lore") or {}).get("facts") or []
    for y_idx, yf in enumerate(yoda_facts):
        if (yf.get("dialogueRef") or {}).get("fileId") == "MB1_MB136":
            errors.append(f"characters.json: #69 Yoda lore.facts[{y_idx}] still has copy-pasted MB1_MB136 Shigen/Vega duel ref")
    if fact_chars_cnt < 20:
        errors.append(f"characters.json: expected >=20 characters with curated lore.facts, got {fact_chars_cnt}")
    for req_fcid in (
        37, 5, 1002, 38, 156, 10, 20, 47, 49, 88, 89, 266, 1004,
        25, 9, 162, 72, 33, 131, 48, 50, 263, 15, 34, 73, 127, 81, 79, 139,
        251, 252, 253, 254,
    ):
        if not ((char_by_id.get(req_fcid, {}).get("lore") or {}).get("facts")):
            errors.append(f"characters.json: expected curated lore.facts on character #{req_fcid}")
    for m_cid in (10, 20, 48, 49):
        m_facts = (char_by_id.get(m_cid, {}).get("lore") or {}).get("facts") or []
        if len(m_facts) < 2:
            errors.append(f"characters.json: Maiden #{m_cid} expected >=2 facts, got {len(m_facts)}")
    katri_facts = (char_by_id.get(20, {}).get("lore") or {}).get("facts") or []
    katri_text_blob = " ".join(str((ft.get("text") or {}).get("en") or "") for ft in katri_facts)
    if len(katri_facts) < 2 or not all(tag in katri_text_blob for tag in ("{char:89}", "{char:266}", "{char:1004}", "{item:145}")):
        errors.append(f"characters.json: Katri (#20) must have >=2 facts referencing {{char:89}}, {{char:266}}, {{char:1004}}, and {{item:145}}, got {katri_facts}")
    tia_facts = (char_by_id.get(49, {}).get("lore") or {}).get("facts") or []
    tia_blob = " ".join(f"{(ft.get('title') or {}).get(lk, '')} {(ft.get('text') or {}).get(lk, '')}" for ft in tia_facts for lk in ("en", "ja", "vi"))
    if "{item:30}" not in tia_blob or "{item:146}" not in tia_blob or "*Salia" in tia_blob or "聖剣サリア" in tia_blob:
        errors.append("characters.json: Tia (#49) facts must reference {item:30} and {item:146} without stale *Salia text")
    law_facts = (char_by_id.get(1004, {}).get("lore") or {}).get("facts") or []
    if len(law_facts) < 2:
        errors.append(f"characters.json: Bishop Law (#1004) expected >=2 facts, got {len(law_facts)}")
    if len(chapters) != 46:
        errors.append(f"walkthrough.json: expected 46 chapters, got {len(chapters)}")
    if len(wt.get("roster", [])) != 62:
        errors.append(f"walkthrough.json: expected 62 roster entries, got {len(wt.get('roster', []))}")
    jargon_pat = re.compile(
        r"sk=\[|team=|OP_2D|MasterCatalog\.cs|dropFlag=|blk-rom|ROM\s*/\s*Notes|terrainId=|eventSceneId=|Skills:\s*\[\]|\(\(\d+\s+uses\)\)|Baal\s*\(Baal\)|event\s*&amp;\)|slps\['shops'\]|\bslps\.[A-Za-z_]+|evType=|evScene=|\.(?:meta\.json|events\.json|tmj)\b|DIALOGUE\s+msg=|ghidra-mini|Item #205|M[BG]1?\d*\.MES|Web WoD|FE\s*WoD|Web Guides|\bRRPG\b|\b(?:Seize|Weapon ?Shop|Item ?Shop|Secret ?Shop|House|Chest|Arena|Event|Shop|Village|Church|Guild|Armory)_\d+_\d+\b|\b(?:turnEvents|spotEvents|placementGroups|PlacementGroup|interactiveSpots)\b|\[\(\d+,\s*\d+\)|\b(?:MOVE_UNIT_16|SPAWN_UNIT|IF_COND|char-triggered|ADD_ALLY|REQ_FLAG|tempFlag)\b|\(u\d+\)|\d\.\.\d|weaponFlags|Scenes\s+\d+|Nonehas|interactive spots|\bai=\d+|\baiTarget=|\bFLAG\s*\d+|CL144|\bid10[014]\b|\bDROP\b|<code>|</code>"
    )
    stale_en_pat = re.compile(r"\b(?:Wellt|Kodda|Roose|Ruka|Domes|Dolk|Dorm|Ellis|Andere|Karla|Gwenchaos)\b|\(Codha\)|Pegasus Knight\s+Pegasus Knight")
    map_rosters_cache: dict[str, set[int]] = {}
    map_meta_wh: dict[str, tuple[int, int]] = {}
    for ch in chapters:
        cid = ch.get("id", "?")
        assert_trilingual_field(ch.get("title"), f"walkthrough.{cid}.title", errors)
        assert_trilingual_field(ch.get("objective"), f"walkthrough.{cid}.objective", errors)
        assert_trilingual_field(ch.get("summary"), f"walkthrough.{cid}.summary", errors)
        assert_trilingual_field(ch.get("tactics"), f"walkthrough.{cid}.tactics", errors)
        assert_trilingual_field(ch.get("prose"), f"walkthrough.{cid}.prose", errors)
        prose_obj = ch.get("prose") or {}
        tactics_obj = ch.get("tactics") or {}
        if prose_obj.get("ja") == prose_obj.get("en") or prose_obj.get("vi") == prose_obj.get("en"):
            errors.append(f"walkthrough.{cid}: prose ja/vi identical to en")
        ph = ch.get("proseHtml") or ""
        if not ph.strip():
            errors.append(f"walkthrough.{cid}: empty proseHtml")
        if jargon_pat.search(ph):
            errors.append(f"walkthrough.{cid}: raw developer jargon or blk-rom found in proseHtml ({jargon_pat.search(ph).group(0)!r})")
        for p_lang in ("en", "ja", "vi"):
            p_txt = prose_obj.get(p_lang) or ""
            if jargon_pat.search(p_txt):
                errors.append(f"walkthrough.{cid}: raw developer jargon found in prose.{p_lang} ({jargon_pat.search(p_txt).group(0)!r})")
            t_txt = tactics_obj.get(p_lang) or ""
            if jargon_pat.search(t_txt):
                errors.append(f"walkthrough.{cid}: raw developer jargon found in tactics.{p_lang} ({jargon_pat.search(t_txt).group(0)!r})")
        if stale_en_pat.search(ph):
            errors.append(f"walkthrough.{cid}: stale/duplicate EN naming in proseHtml")
        for r_idx, rec in enumerate(ch.get("recruits") or []):
            if not rec.get("isNewRecruit") or rec.get("recruitLevel") is None:
                errors.append(f"walkthrough.{cid}.recruits[{r_idx}]: missing isNewRecruit/recruitLevel")
                break
            assert_trilingual_field(rec.get("notes"), f"walkthrough.{cid}.recruits[{r_idx}].notes", errors)
        ch_mid = ch.get("mapId")
        if ch_mid and ch_mid not in map_meta_wh:
            ch_mp = data_dir / "maps" / f"{ch_mid}.json"
            if ch_mp.exists():
                m_obj = json.loads(ch_mp.read_text("utf-8"))
                map_meta_wh[ch_mid] = (int(m_obj.get("tilesX") or 0), int(m_obj.get("tilesY") or 0))
                if ch_mid not in map_rosters_cache:
                    map_rosters_cache[ch_mid] = {int(r["charId"]) for r in m_obj.get("rosters", [])}
        for u_list, u_lbl in ((ch.get("bosses") or [], "bosses"), (ch.get("recruits") or [], "recruits")):
            for u_i, u_ent in enumerate(u_list):
                mx, my = u_ent.get("mapX"), u_ent.get("mapY")
                if (mx is None) != (my is None):
                    errors.append(f"walkthrough.{cid}.{u_lbl}[{u_i}]: partial mapX/mapY ({mx!r}, {my!r})")
                elif mx is not None and ch_mid in map_meta_wh:
                    tw, th = map_meta_wh[ch_mid]
                    if not (0 <= int(mx) < tw and 0 <= int(my) < th):
                        errors.append(f"walkthrough.{cid}.{u_lbl}[{u_i}]: out-of-bounds ({mx},{my}) for {ch_mid} {tw}x{th}")
        for b_idx, bss in enumerate(ch.get("bosses") or []):
            assert_trilingual_field(bss.get("notes"), f"walkthrough.{cid}.bosses[{b_idx}].notes", errors)
            if bss.get("level") is None:
                errors.append(f"walkthrough.{cid}.bosses[{b_idx}]: boss {bss.get('name')} has level=None")
            if ch_mid and bss.get("charId") not in map_rosters_cache.get(ch_mid, set()):
                errors.append(f"walkthrough.{cid}.bosses[{b_idx}]: {bss.get('name')} missing from {ch_mid} UDATA rosters")
    wt_by_cid = {c.get("id"): c for c in chapters}
    map2_bosses = [(b.get("name") or {}).get("en") for b in (wt_by_cid.get("map-2-bm02-subduing-the-bandits", {}).get("bosses") or [])]
    if map2_bosses != ["Yazam"]:
        errors.append(f"walkthrough: Map 2 bosses expected ['Yazam'], got {map2_bosses}")
    bm01_rec_ids = [r.get("charId") for r in (wt_by_cid.get("map-1-bm01-arrival-at-wellt", {}).get("recruits") or [])]
    if 10 in bm01_rec_ids:
        errors.append(f"walkthrough: Map 1 must not list Enteh (#10) as a recruit, got {bm01_rec_ids}")
    bm02_rec_xy = {
        r.get("charId"): (r.get("mapX"), r.get("mapY"))
        for r in (wt_by_cid.get("map-2-bm02-subduing-the-bandits", {}).get("recruits") or [])
    }
    if not all(isinstance(v, int) for pair in (bm02_rec_xy.get(8), bm02_rec_xy.get(10)) if pair for v in pair) or 8 not in bm02_rec_xy or 10 not in bm02_rec_xy:
        errors.append(f"walkthrough: Map 2 must pin both Bartz (#8) and Enteh (#10), got Bartz={bm02_rec_xy.get(8)} Enteh={bm02_rec_xy.get(10)}")
    enteh_ji = (char_by_id.get(10) or {}).get("joinInfo") or {}
    if enteh_ji.get("mapId") != "BM02" or enteh_ji.get("chapterId") != "map-2-bm02-subduing-the-bandits":
        errors.append(f"characters.json: Enteh (#10) joinInfo expected BM02 / map-2-bm02-subduing-the-bandits, got {enteh_ji!r}")
    bm01_sd = wt_by_cid.get("map-1-bm01-arrival-at-wellt", {}).get("spotDialogues") or {}
    if "16,7" not in bm01_sd or "16,10" not in bm01_sd:
        errors.append(f"walkthrough: Map 1 expected spotDialogues keys '16,7' & '16,10', got {sorted(bm01_sd.keys())}")
    bm02_sd = wt_by_cid.get("map-2-bm02-subduing-the-bandits", {}).get("spotDialogues") or {}
    if "23,22" not in bm02_sd or "24,20" not in bm02_sd:
        errors.append(f"walkthrough: Map 2 expected spotDialogues keys '23,22' & '24,20', got {sorted(bm02_sd.keys())}")
    bm19_boss_xy = {b.get("charId"): (b.get("mapX"), b.get("mapY")) for b in (wt_by_cid.get("map-26b-the-black-scion", {}).get("bosses") or [])}
    if bm19_boss_xy.get(116) != (7, 3):
        errors.append(f"walkthrough: Map 26B Golgotha (#116) expected (7, 3), got {bm19_boss_xy.get(116)}")
    bm28_ch = wt_by_cid.get("map-25-desert-storm", {})
    bm28_zepp = next(((b.get("mapX"), b.get("mapY")) for b in (bm28_ch.get("bosses") or []) if b.get("charId") == 169), None)
    bm28_letena = next(((r.get("mapX"), r.get("mapY")) for r in (bm28_ch.get("recruits") or []) if r.get("charId") == 31), None)
    if bm28_zepp != (24, 2) or bm28_letena != (7, 22):
        errors.append(f"walkthrough: Map 25 pins expected Zepp=(24, 2) Letena=(7, 22), got {bm28_zepp} / {bm28_letena}")
    for empty_rec_cid in ("map-3-bm03-the-encounter", "map-14-holmes-the-hero-town-of-oaks", "map-33-sacred-sword-salia", "map-38-fading-life", "map-39-within-the-darkness"):
        if wt_by_cid.get(empty_rec_cid, {}).get("recruits"):
            errors.append(f"walkthrough.{empty_rec_cid}: expected recruits == [], got {[r.get('charId') for r in wt_by_cid[empty_rec_cid]['recruits']]}")
    for idx_s, sl in enumerate(wt.get("endingSlides", [])):
        assert_trilingual_field(sl.get("caption"), f"walkthrough.endingSlides[{idx_s}].caption", errors)
        if "Ending Slide #" in (sl.get("caption") or {}).get("en", ""):
            errors.append(f"walkthrough.endingSlides[{idx_s}]: generic placeholder caption")
    dt_list = wt.get("desertTreasures") or []
    if len(dt_list) != 10:
        errors.append(f"walkthrough.json: expected 10 desertTreasures on BM28, got {len(dt_list)}")
    for idx_dt, dt in enumerate(dt_list):
        if not isinstance(dt.get("x"), int) or not isinstance(dt.get("y"), int) or dt.get("itemId") not in item_ids_set:
            errors.append(f"walkthrough.desertTreasures[{idx_dt}]: invalid coordinates or itemId {dt!r}")
            break
        assert_trilingual_field(dt.get("note"), f"walkthrough.desertTreasures[{idx_dt}].note", errors)
    for pf_field in ("secretsHtml", "worldHtml", "splitsHtml", "overviewHtml"):
        pf_val = wt.get(pf_field) or ""
        if "`" in pf_val or (pf_field != "worldHtml" and "<code>" in pf_val):
            errors.append(f"walkthrough.{pf_field}: contains raw backtick or <code> tag")
        for bad_tok in ("slps_tables.json", "udataMapTable.secondary", "subId 1..17", "16 Narron", "(item 153)", "Holmes's Second World Map Key Nodes", "Holmes&rsquo;s Second World Map Key Nodes"):
            if bad_tok in pf_val:
                errors.append(f"walkthrough.{pf_field}: contains forbidden player-facing jargon/ID {bad_tok!r}")

    # 7. Dialogues >90% alignment (file-level & record-level for EN and VI)
    dlg_idx = json.loads((data_dir / "dialogues/index.json").read_text("utf-8"))
    total_dlg_files = len(dlg_idx)
    files_en = sum(1 for x in dlg_idx if x.get("hasEn"))
    files_vi = sum(1 for x in dlg_idx if x.get("hasVi"))
    rec_total = 0
    rec_ja = 0
    rec_en = 0
    rec_vi = 0
    leak_pat = re.compile(r"PaP8PaZ|\bPHey\b|\bPUgh\b")
    ja_box_leaks = 0
    ja_g_leaks = 0
    for c in chars:
        for ref in c.get("dialogueRefs") or []:
            prev_obj = ref.get("preview")
            if not isinstance(prev_obj, dict):
                errors.append(f"characters.json: char#{c['id']} dialogueRef {ref.get('fileId')} preview is not LocalizedText dict")
                break
            for prev_s in prev_obj.values():
                prev_s = prev_s or ""
                if "□" in prev_s:
                    ja_box_leaks += 1
                if "[G:" in prev_s:
                    ja_g_leaks += 1
    # Verify natural numeric sort in dialogues/index.json (MB2 precedes MB10, MB9 precedes MB10)
    mb_files = [d["file"].upper() for d in dlg_idx if d.get("category") == "MB1"]
    if "MB2.MES" in mb_files and "MB10.MES" in mb_files and mb_files.index("MB2.MES") > mb_files.index("MB10.MES"):
        errors.append("dialogues/index.json: MB2.MES does not precede MB10.MES (natural sort broken)")
    # Verify canonical EN names across dialogues & data (zero Wellt/Kodda/Roose)
    for item in dlg_idx:
        assert_trilingual_field(item.get("title"), f"dialogues.{item.get('id')}.title", errors)
        fpath = data_dir / "dialogues/files" / f"{item['id']}.json"
        if item["id"] in ("MB1_DMESPL", "MB1_DMESPLH", "MB1_DMESPLJ") and fpath.exists():
            d_obj = json.loads(fpath.read_text("utf-8"))
            for d_ent in d_obj.get("entries", []):
                if d_ent.get("isMetadata"):
                    continue
                for tr_d in d_ent.get("turns") or []:
                    sp_nm = (tr_d.get("speakerName") or {}).get("en", "")
                    if not tr_d.get("speakerCharId") or sp_nm == "Narrator":
                        errors.append(f"dialogues.{item['id']}: recordId={d_ent.get('recordId')} has speaker {sp_nm!r} (expected real character)")
                        break
        if not fpath.exists():
            errors.append(f"dialogues: missing file {fpath}")
            continue
        fjson = json.loads(fpath.read_text("utf-8"))
        for ent in fjson.get("entries", []):
            en_s_chk = (ent.get("text") or {}).get("en") or ""
            if stale_en_pat.search(en_s_chk):
                errors.append(f"dialogues: stale EN spelling in {item['id']} record {ent.get('recordId')}")
                break
            ja_s = (ent.get("text") or {}).get("ja") or ""
            if "□" in ja_s:
                ja_box_leaks += ja_s.count("□")
            if "[G:" in ja_s:
                ja_g_leaks += ja_s.count("[G:")
            for tr in ent.get("turns") or []:
                if tr.get("speakerCharId") == 1007:
                    errors.append(f"dialogues.{item['id']}: recordId={ent.get('recordId')} still references merged #1007")
                ja_t = (tr.get("text") or {}).get("ja") or ""
                if "□" in ja_t:
                    ja_box_leaks += ja_t.count("□")
                if "[G:" in ja_t:
                    ja_g_leaks += ja_t.count("[G:")
            if ent.get("isMetadata"):
                continue
            rec_total += 1
            txt = ent.get("text", {})
            if item["file"] != "KANJI.MES" and leak_pat.search(txt.get("en") or ""):
                errors.append(f"dialogues: opcode leak in {item['id']} record {ent.get('recordId')}")
            if (txt.get("ja") or "").strip():
                rec_ja += 1
            if (txt.get("en") or "").strip():
                rec_en += 1
            if (txt.get("vi") or "").strip():
                rec_vi += 1
            turns = ent.get("turns") or []
            if len(turns) > 1:
                has_t_vi = any((t.get("text") or {}).get("vi", "").strip() for t in turns)
                has_t_ja = any((t.get("text") or {}).get("ja", "").strip() for t in turns)
                has_t_en = any((t.get("text") or {}).get("en", "").strip() for t in turns)
                if has_t_vi and any((t.get("text") or {}).get("en", "").strip() and not (t.get("text") or {}).get("vi", "").strip() for t in turns):
                    errors.append(f"dialogues: partial VI turns in {item['id']} record {ent.get('recordId')}")
                if has_t_ja and any((t.get("text") or {}).get("en", "").strip() and not (t.get("text") or {}).get("ja", "").strip() for t in turns):
                    errors.append(f"dialogues: partial JA turns in {item['id']} record {ent.get('recordId')}")
                if has_t_en and any((t.get("text") or {}).get("ja", "").strip() and not (t.get("text") or {}).get("en", "").strip() for t in turns):
                    errors.append(f"dialogues: partial EN turns in {item['id']} record {ent.get('recordId')}")
            for tr in turns:
                sn_t = tr.get("speakerName")
                if not isinstance(sn_t, dict) or not str(sn_t.get("en") or "").strip() or not str(sn_t.get("ja") or "").strip() or not str(sn_t.get("vi") or "").strip():
                    errors.append(f"dialogues: missing tri-lingual speakerName in {item['id']} record {ent.get('recordId')}")
                    break
                for l_chk in ("vi", "ja"):
                    t_val = (tr.get("text") or {}).get(l_chk) or ""
                    if len(re.findall(r"\b(?:the|and|with|that|have|for|not|this|are|but|his|her|you|they|from|she|will|would|could|should|sorry|forgive|please)\b", t_val, re.I)) >= 3:
                        errors.append(f"dialogues: untranslated EN prose inside {l_chk} turn in {item['id']} record {ent.get('recordId')}")
    if ja_box_leaks or ja_g_leaks:
        errors.append(f"dialogues: unresolved JA glyphs found (□={ja_box_leaks}, [G:={ja_g_leaks})")

    # Spot-checks for dialogue turn alignment & newly filled EN/VI entries
    gev66 = json.loads((data_dir / "dialogues/files/MG1_GEVMSG66.json").read_text("utf-8"))
    e66_3_turns = gev66["entries"][3]["turns"]
    if len(e66_3_turns) != 19 or any(not (t["text"].get("en", "").strip() and t["text"].get("ja", "").strip() and t["text"].get("vi", "").strip()) for t in e66_3_turns):
        errors.append("MG1_GEVMSG66.json idx=3: expected 19 fully tri-lingual turns")
    elif "Muội xin lỗi" not in e66_3_turns[15]["text"]["vi"] or "Claiss" not in e66_3_turns[15]["text"]["vi"]:
        errors.append(f"MG1_GEVMSG66.json idx=3 T15 mismatch: {e66_3_turns[15]['text']['vi']!r}")
    gev10 = json.loads((data_dir / "dialogues/files/MG1_GEVMSG10.json").read_text("utf-8"))
    if len(gev10["entries"][1]["turns"]) != 22 or any(not t["text"].get("vi", "").strip() for t in gev10["entries"][1]["turns"]):
        errors.append("MG1_GEVMSG10.json idx=1: expected 22 non-empty VI turns")
    mb70 = json.loads((data_dir / "dialogues/files/MB1_MB70.json").read_text("utf-8"))
    e70_4_turns = mb70["entries"][4]["turns"]
    if len(e70_4_turns) != 5 or any(t["text"].get("en", "").strip() == "," for t in e70_4_turns) or any(not (t["text"].get("en", "").strip() and t["text"].get("ja", "").strip() and t["text"].get("vi", "").strip()) for t in e70_4_turns):
        errors.append("MB1_MB70.json idx=4: expected 5 clean tri-lingual turns without spurious ','")
    for fn_vi in ("MG1_GMBGM.json", "MG1_GMCHAP01.json", "MG1_GMGUIDE.json", "MG1_GMPVP.json"):
        fd = json.loads((data_dir / "dialogues/files" / fn_vi).read_text("utf-8"))
        if any(not e["text"].get("vi", "").strip() for e in fd.get("entries", []) if not e.get("isMetadata")):
            errors.append(f"{fn_vi}: found empty VI entry")
    for fn_en in ("MB1_MB53.json", "MB1_MBSHOP00.json"):
        fd = json.loads((data_dir / "dialogues/files" / fn_en).read_text("utf-8"))
        if any(not e["text"].get("en", "").strip() for e in fd.get("entries", []) if not e.get("isMetadata")):
            errors.append(f"{fn_en}: found empty EN entry")
    gev56 = json.loads((data_dir / "dialogues/files/MG1_GEVMSG56.json").read_text("utf-8"))
    if any(t.get("speakerCharId") == 132 for ent in gev56.get("entries", []) for t in ent.get("turns", [])):
        errors.append("MG1_GEVMSG56.json: Ocus Villager (pid=123) must NOT be attributed to Miradona (charId=132)")
    # Verify MB0 speakers resolve to Runan (498 -> charId 1) and Eugen (132 -> Eugen)
    mb0_json = json.loads((data_dir / "dialogues/files/MB1_MB0.json").read_text("utf-8"))
    mb0_turns = [t for ent in mb0_json.get("entries", []) for t in ent.get("turns", [])]
    mb0_names = {(t.get("speakerPortraitId"), (t.get("speakerName") or {}).get("en")) for t in mb0_turns}
    if (498, "Runan") not in mb0_names or (132, "Eugen") not in mb0_names:
        errors.append(f"MB1_MB0.json: expected Runan(498) & Eugen(132) turns, got {sorted(x for x in mb0_names if x[0] in (498, 132))}")

    # Verify contextual boss / NPC speaker attributions (Gerxel, Guenchaos, Mimae)
    mb104_json = json.loads((data_dir / "dialogues/files/MB1_MB104.json").read_text("utf-8"))
    for ei_g, rec_g in ((0, 0), (1, 1), (3, 3), (6, 65543)):
        ent_g = mb104_json["entries"][ei_g]
        t_g = ent_g["turns"][0]
        if ent_g.get("recordId") != rec_g or t_g.get("speakerCharId") != 255 or t_g.get("speakerPortraitPath") != "assets/sprites/portraits_bf/BF633.webp":
            errors.append(f"MB1_MB104.json e[{ei_g}] expected Gerxel (#255) + BF633.webp, got rec={ent_g.get('recordId')} cid={t_g.get('speakerCharId')} path={t_g.get('speakerPortraitPath')!r}")
    mb59_json = json.loads((data_dir / "dialogues/files/MB1_MB59.json").read_text("utf-8"))
    for ei_g in (1, 2, 3):
        if mb59_json["entries"][ei_g]["turns"][0].get("speakerCharId") != 255:
            errors.append(f"MB1_MB59.json e[{ei_g}] expected Gerxel (#255)")
    if mb59_json["entries"][5]["turns"][0].get("speakerCharId") != 139:
        errors.append("MB1_MB59.json e[5] expected Guenchaos (#139)")
    mb60_json = json.loads((data_dir / "dialogues/files/MB1_MB60.json").read_text("utf-8"))
    for ei_g in (7, 8):
        if mb60_json["entries"][ei_g]["turns"][0].get("speakerCharId") != 255:
            errors.append(f"MB1_MB60.json e[{ei_g}] expected Gerxel (#255)")
    mb62_json = json.loads((data_dir / "dialogues/files/MB1_MB62.json").read_text("utf-8"))
    if mb62_json["entries"][6]["turns"][0].get("speakerCharId") != 255:
        errors.append("MB1_MB62.json e[6] expected Gerxel (#255)")
    mb126_json = json.loads((data_dir / "dialogues/files/MB1_MB126.json").read_text("utf-8"))
    if mb126_json["entries"][1]["turns"][0].get("speakerCharId") != 261:
        errors.append(f"MB1_MB126.json e[1] expected Mimae (#261), got {mb126_json['entries'][1]['turns'][0].get('speakerCharId')}")
    if len(char_by_id.get(255, {}).get("dialogueRefs") or []) < 10:
        errors.append(f"characters.json: Gerxel (#255) expected >=10 dialogueRefs, got {len(char_by_id.get(255, {}).get('dialogueRefs') or [])}")
    if len(char_by_id.get(261, {}).get("dialogueRefs") or []) < 4:
        errors.append(f"characters.json: Mimae (#261) expected >=4 dialogueRefs, got {len(char_by_id.get(261, {}).get('dialogueRefs') or [])}")

    # Verify Ellet (pid=19), Village Boy (pid=97), Empress Carla (pid=177), San (pid=61), Marshall (pid=43), Pike (pid=267), Shadow Bishop split (pid=156), Celine (pid=5), Sir Albert (pid=385), Prince Ronald (pid=370)
    for fn_el in ("MG1_GEVMSG10.json", "MG1_GEVMSG19.json"):
        fd_el = json.loads((data_dir / "dialogues/files" / fn_el).read_text("utf-8"))
        for ent_el in fd_el.get("entries", []):
            for tr_el in ent_el.get("turns") or []:
                if tr_el.get("speakerPortraitId") == 19:
                    if tr_el.get("speakerCharId") != 1005 or (tr_el.get("speakerName") or {}).get("en") != "Ellet":
                        errors.append(f"{fn_el}: pid=19 must be Ellet (cid=1005), got cid={tr_el.get('speakerCharId')} name={tr_el.get('speakerName')!r}")
                        break
    mb10_json = json.loads((data_dir / "dialogues/files/MB1_MB10.json").read_text("utf-8"))
    for tr_10 in (t for ent in mb10_json.get("entries", []) for t in ent.get("turns", [])):
        if tr_10.get("speakerPortraitId") == 97 and tr_10.get("speakerCharId") == 65:
            errors.append("MB1_MB10.json: pid=97 must NOT be Plum (#65)")
        if tr_10.get("speakerPortraitId") == 43 and tr_10.get("speakerCharId") != 151:
            errors.append(f"MB1_MB10.json: pid=43 expected Marshall (#151), got {tr_10.get('speakerCharId')}")
    mb31_json = json.loads((data_dir / "dialogues/files/MB1_MB31.json").read_text("utf-8"))
    for tr_31 in (t for ent in mb31_json.get("entries", []) for t in ent.get("turns", [])):
        if tr_31.get("speakerPortraitId") == 177 and tr_31.get("speakerCharId") != 162:
            errors.append(f"MB1_MB31.json: pid=177 expected Carla (#162), got {tr_31.get('speakerCharId')}")
    mb145_json = json.loads((data_dir / "dialogues/files/MB1_MB145.json").read_text("utf-8"))
    for tr_145 in (t for ent in mb145_json.get("entries", []) for t in ent.get("turns", [])):
        if tr_145.get("speakerPortraitId") == 267 and tr_145.get("speakerCharId") != 148:
            errors.append(f"MB1_MB145.json: pid=267 expected Pike (#148), got {tr_145.get('speakerCharId')}")
    for fn_sb, exp_sb in (("MB1_MB102.json", 167), ("MB1_MB131.json", 101), ("MB1_MB132.json", 238), ("MB1_MB133.json", 100)):
        fd_sb = json.loads((data_dir / "dialogues/files" / fn_sb).read_text("utf-8"))
        for tr_sb in (t for ent in fd_sb.get("entries", []) for t in ent.get("turns", [])):
            if tr_sb.get("speakerPortraitId") == 156 and tr_sb.get("speakerCharId") != exp_sb:
                errors.append(f"{fn_sb}: pid=156 expected charId={exp_sb}, got {tr_sb.get('speakerCharId')}")
                break
    mb140_json = json.loads((data_dir / "dialogues/files/MB1_MB140.json").read_text("utf-8"))
    if not any(t.get("speakerPortraitId") == 61 and t.get("speakerCharId") == 33 for ent in mb140_json.get("entries", []) for t in ent.get("turns", [])):
        errors.append("MB1_MB140.json: expected pid=61 -> San (#33)")
    gev20_json = json.loads((data_dir / "dialogues/files/MG1_GEVMSG20.json").read_text("utf-8"))
    gev20_turns = [t for ent in gev20_json.get("entries", []) for t in ent.get("turns", [])]
    if any(t.get("speakerPortraitId") == 385 and (t.get("speakerName") or {}).get("en") != "Sir Albert" for t in gev20_turns):
        errors.append("MG1_GEVMSG20.json: pid=385 expected 'Sir Albert'")
    if any(t.get("speakerPortraitId") == 370 and (t.get("speakerName") or {}).get("en") != "Prince Ronald" for t in gev20_turns):
        errors.append("MG1_GEVMSG20.json: pid=370 expected 'Prince Ronald'")
    mb19_json = json.loads((data_dir / "dialogues/files/MB1_MB19.json").read_text("utf-8"))
    if not any(t.get("speakerPortraitId") == 5 and t.get("speakerCharId") == 262 for ent in mb19_json.get("entries", []) for t in ent.get("turns", [])):
        errors.append("MB1_MB19.json: expected pid=5 -> Celine (#262)")

    file_en_pct = (files_en * 100.0 / total_dlg_files) if total_dlg_files else 0.0
    file_vi_pct = (files_vi * 100.0 / total_dlg_files) if total_dlg_files else 0.0
    rec_en_pct = (rec_en * 100.0 / rec_total) if rec_total else 0.0
    rec_vi_pct = (rec_vi * 100.0 / rec_total) if rec_total else 0.0
    if file_en_pct <= 90.0 or file_vi_pct <= 90.0:
        errors.append(f"dialogues file alignment <=90%: EN={file_en_pct:.1f}%, VI={file_vi_pct:.1f}%")
    if rec_en_pct <= 90.0 or rec_vi_pct <= 90.0:
        errors.append(f"dialogues record alignment <=90%: EN={rec_en_pct:.1f}%, VI={rec_vi_pct:.1f}%")

    # 8. Relationships (59 records, 127 edges, valid types)
    rel = json.loads((data_dir / "relationships.json").read_text("utf-8"))
    if rel.get("recordCount") != 59 or len(rel.get("records", [])) != 59:
        errors.append(f"relationships.json: expected 59 records, got {rel.get('recordCount')} / {len(rel.get('records', []))}")
    if rel.get("edgeCount") != 127 or len(rel.get("edges", [])) != 127:
        errors.append(f"relationships.json: expected 127 edges, got {rel.get('edgeCount')} / {len(rel.get('edges', []))}")
    for idx_e, edge in enumerate(rel.get("edges", [])):
        etype = edge.get("type")
        if etype not in VALID_REL_TYPES:
            errors.append(f"relationships.json: edge[{idx_e}] invalid type {etype!r}")

    # 9. Animations (all battle >= 90 frames, battleGroups cover 100%, mapped portraitAnims)
    anims = json.loads((data_dir / "animations.json").read_text("utf-8"))
    battle = anims.get("battle", [])
    battle_groups = anims.get("battleGroups", [])
    portrait_anims = anims.get("portraitAnims", [])
    if not battle:
        errors.append("animations.json: empty battle list")
    bad_bgs = [bg for bg in anims.get("battleBackgrounds", []) if "_layer" in bg or bg.startswith("skill_")]
    if bad_bgs:
        errors.append(f"animations.json: battleBackgrounds has polluted layers/skill BGs: {bad_bgs[:10]}")
    if len(anims.get("skillBackgrounds") or []) < 16:
        errors.append(f"animations.json: expected >=16 skillBackgrounds, got {len(anims.get('skillBackgrounds') or [])}")
    bad_battle = [b["id"] for b in battle if b.get("frameCount", 0) < 90]
    if bad_battle:
        errors.append(f"animations.json: battle entries with frameCount < 90: {bad_battle[:10]}")
    if not battle_groups:
        errors.append("animations.json: missing battleGroups")
    grouped_vars = {v for g in battle_groups for v in g.get("variants") or []}
    if grouped_vars != {b["id"] for b in battle}:
        errors.append(f"animations.json: battleGroups variants ({len(grouped_vars)}) != battle ({len(battle)})")
    if len(portrait_anims) != len(anims.get("portraits", [])) or not portrait_anims:
        errors.append(f"animations.json: portraitAnims ({len(portrait_anims)}) mismatch portraits ({len(anims.get('portraits', []))})")
    pa_by_id = {pa["id"]: pa for pa in portrait_anims}
    raw_ef_names = [pa["id"] for pa in portrait_anims if re.match(r"^EF\d+$", (pa.get("characterName") or {}).get("en", ""))]
    if raw_ef_names:
        errors.append(f"animations.json: portraitAnims with bare EFxxx fallback names: {raw_ef_names[:10]}")
    for exp_eid, exp_cname in (
        ("EF006", "Mel"), ("EF012", "Cut Cavalier Prototype (EF012)"), ("EF058", "San"), ("EF334", "Sasha"), ("EF346", "Meriel"),
        ("EF386", "Zieg"), ("EF417", "Tia"), ("EF499", "Runan"), ("EF500", "Sennet"),
        ("EF425", "Enteh (Princess Maeve)"), ("EF504", "Sasha"), ("EF505", "Stephanie"), ("EF506", "Theodora"), ("EF507", "Cut Royal Princess Prototype (EF507)"),
        ("EF513", "Holmes"), ("EF521", "Enteh"), ("EF525", "Tia"), ("EF533", "Zieg"), ("EF534", "Carla"),
    ):
        got_cname = (pa_by_id.get(exp_eid, {}).get("characterName") or {}).get("en")
        if got_cname != exp_cname:
            errors.append(f"animations.json: {exp_eid} expected characterName={exp_cname!r}, got {got_cname!r}")
    if pa_by_id.get("EF425", {}).get("charId") != 10:
        errors.append(f"animations.json: EF425 expected charId=10 (Enteh), got {pa_by_id.get('EF425', {}).get('charId')!r}")
    for grp in battle_groups:
        gp = grp.get("portraitPath")
        if gp and xbox_md5s:
            with Image.open(static_dir / gp) as im_g:
                if hashlib.md5(im_g.convert("RGBA").tobytes()).hexdigest() in xbox_md5s:
                    errors.append(f"animations.json: battleGroup {grp.get('id')} references X-box placeholder {gp}")
                    break

    # 10. Maps index, per-map UDATA rosters & shop/dialogue/item spot links
    maps_idx = json.loads((data_dir / "maps/index.json").read_text("utf-8"))
    if len(maps_idx) < 40:
        errors.append(f"maps/index.json: expected >=40 maps, got {len(maps_idx)}")
    maps_with_rosters = 0
    for m in maps_idx:
        mp_f = data_dir / "maps" / f"{m['mapId']}.json"
        if not mp_f.exists():
            errors.append(f"maps: missing {m['mapId']}.json")
            continue
        if (m.get("rosterCount") or 0) > 0:
            maps_with_rosters += 1
    if maps_with_rosters < 45:
        errors.append(f"maps: expected >=45 maps with UDATA rosters, got {maps_with_rosters}")
    ch_orders = {m["mapId"]: m.get("chapterOrder") for m in maps_idx}
    if ch_orders.get("BM00") != 0 or ch_orders.get("BM01") != 1 or ch_orders.get("BM27") != 40:
        errors.append(f"maps/index.json: unexpected chapterOrder for BM00/BM01/BM27: {ch_orders.get('BM00')}/{ch_orders.get('BM01')}/{ch_orders.get('BM27')}")
    for req_bm in ("BM61", "BM65", "BM69", "BM108", "BM112"):
        if not any(m["mapId"] == req_bm and (m.get("rosterCount") or 0) > 0 for m in maps_idx):
            errors.append(f"maps/{req_bm}.json: expected non-empty UDATA rosters")
    bm01 = json.loads((data_dir / "maps/BM01.json").read_text("utf-8"))
    if not (5 <= len(bm01.get("rosters", [])) <= 25):
        errors.append(f"maps/BM01.json: expected 5..25 rosters (UDATA01+UDATAE01+events), got {len(bm01.get('rosters', []))}")
    bm01_npcs = {int(r["charId"]) for r in bm01.get("rosters", []) if r.get("faction") == "npc"}
    if not ({5, 6}.issubset(bm01_npcs)):
        errors.append(f"maps/BM01.json: expected Sasha (#5) & Kate (#6) with faction=='npc', got {bm01_npcs}")
    bm01_shops = [sp.get("shopId") for sp in bm01.get("interactiveSpots", []) if sp.get("kind") == "WeaponShop"]
    if not bm01_shops or bm01_shops[0] is None:
        errors.append(f"maps/BM01.json: WeaponShop spot missing shopId ({bm01_shops})")
    bm01_houses = [sp for sp in bm01.get("interactiveSpots", []) if sp.get("kind") == "House"]
    if not bm01_houses or any(sp.get("verifiedSceneId") is None for sp in bm01_houses):
        errors.append(f"maps/BM01.json: House spots must have non-null verifiedSceneId ({[(sp.get('x'), sp.get('y'), sp.get('verifiedSceneId')) for sp in bm01_houses]})")
    bm01_academy = next((sp for sp in bm01_houses if sp.get("x") == 16 and sp.get("y") == 7), {})
    if (bm01_academy.get("itemName") or {}).get("en") == "Item #205":
        errors.append("maps/BM01.json: (16,7) House must not still have placeholder 'Item #205'")
    bm02 = json.loads((data_dir / "maps/BM02.json").read_text("utf-8"))
    bm02_players = {int(r["charId"]) for r in bm02.get("rosters", []) if r.get("faction") == "player"}
    if not ({8, 9, 10, 65}.issubset(bm02_players)):
        errors.append(f"maps/BM02.json: expected Bartz(#8), Julia(#9), Enteh(#10), Plum(#65) with faction=='player', got {sorted(bm02_players)}")
    bm04 = json.loads((data_dir / "maps/BM04.json").read_text("utf-8"))
    bm04_houses = [sp for sp in bm04.get("interactiveSpots", []) if sp.get("x") == 2 and sp.get("y") == 2]
    if not bm04_houses or bm04_houses[0].get("dialogueFileId") != "MB1_MB4":
        errors.append(f"maps/BM04.json: (2,2) House missing dialogueFileId=MB1_MB4 ({bm04_houses})")

    # Verify BM90 (Map 9) & all key chapter map dialogue links + spot dialogue integrity across all maps
    expected_map_dlgs = {
        "BM90": "MB1_MB15",
        "BM104": "MB1_MB137",
        "BM55": "MB1_MB136",
        "BM73": "MB1_MB103",
        "BM76": "MB1_MB124",
        "BM28": "MB1_MB36",
        "BM16": "MB1_MB39",
        "BM18": "MB1_MB46",
        "BM27": "MB1_MB56",
        "BM79": "MB1_MB130",
        "BM78": "MB1_MB131",
        "BM92": "MB1_MB30",
    }
    for exp_mid, exp_fid in expected_map_dlgs.items():
        mp_chk = json.loads((data_dir / "maps" / f"{exp_mid}.json").read_text("utf-8"))
        if mp_chk.get("dialogueFileId") != exp_fid:
            errors.append(f"maps/{exp_mid}.json: expected dialogueFileId={exp_fid!r}, got {mp_chk.get('dialogueFileId')!r}")
    bm90 = json.loads((data_dir / "maps/BM90.json").read_text("utf-8"))
    bm90_house = [sp for sp in bm90.get("interactiveSpots", []) if sp.get("x") == 4 and sp.get("y") == 2]
    if (
        not bm90_house
        or bm90_house[0].get("dialogueFileId") != "MB1_MB15"
        or bm90_house[0].get("verifiedSceneId") != 7
        or bm90_house[0].get("verifiedSceneIds") != [7, 8]
        or bm90_house[0].get("shopId") != 24
    ):
        errors.append(f"maps/BM90.json: (4,2) House expected MB1_MB15 [7,8] & shopId=24, got {bm90_house}")

    bm73 = json.loads((data_dir / "maps/BM73.json").read_text("utf-8"))
    bm73_chests = [sp for sp in bm73.get("interactiveSpots", []) if sp.get("kind") == "Chest"]
    if len(bm73_chests) != 28 or any(sp.get("dialogueFileId") or sp.get("verifiedSceneId") is not None for sp in bm73_chests):
        errors.append(f"maps/BM73.json: expected 28 Chest spots with zero dialogue links (got {len(bm73_chests)})")

    bm76 = json.loads((data_dir / "maps/BM76.json").read_text("utf-8"))
    bm76_dojos = [sp for sp in bm76.get("interactiveSpots", []) if sp.get("kind") == "House" and sp.get("dialogueFileId") == "MB1_MB129"]
    if len(bm76_dojos) != 9:
        errors.append(f"maps/BM76.json: expected 9 Skill Dojo houses mapped to MB1_MB129, got {len(bm76_dojos)}")

    bm07 = json.loads((data_dir / "maps/BM07.json").read_text("utf-8"))
    bm07_houses = {(sp.get("x"), sp.get("y")): sp for sp in bm07.get("interactiveSpots", []) if sp.get("kind") == "House"}
    for xy, exp_fid in (((10, 4), "MB1_MB13"), ((16, 17), "MB1_MB13"), ((17, 17), "MB1_MB13"), ((16, 19), "MB1_MB46")):
        sp_chk = bm07_houses.get(xy) or {}
        if sp_chk.get("dialogueFileId") != exp_fid or sp_chk.get("verifiedSceneId") is None:
            errors.append(f"maps/BM07.json: house {xy} expected dialogueFileId={exp_fid!r} with verifiedSceneId, got {sp_chk}")

    bm13 = json.loads((data_dir / "maps/BM13.json").read_text("utf-8"))
    bm13_houses = {(sp.get("x"), sp.get("y")): sp for sp in bm13.get("interactiveSpots", []) if sp.get("kind") == "House"}
    for xy in ((23, 4), (24, 4), (24, 1)):
        sp_chk = bm13_houses.get(xy) or {}
        if sp_chk.get("dialogueFileId") != "MB1_MB35" or sp_chk.get("verifiedSceneId") is None:
            errors.append(f"maps/BM13.json: house {xy} expected MB1_MB35, got {sp_chk}")

    bm92 = json.loads((data_dir / "maps/BM92.json").read_text("utf-8"))
    bm92_houses = {(sp.get("x"), sp.get("y")): sp for sp in bm92.get("interactiveSpots", []) if sp.get("kind") == "House"}
    for xy in ((11, 3), (13, 10), (10, 3)):
        sp_chk = bm92_houses.get(xy) or {}
        if sp_chk.get("dialogueFileId") != "MB1_MB32" or sp_chk.get("verifiedSceneId") is None:
            errors.append(f"maps/BM92.json: house {xy} expected MB1_MB32, got {sp_chk}")

    for mid_sh, xy_sh, exp_sid in (("BM79", (6, 8), 84), ("BM104", (12, 19), 55), ("BM108", (12, 19), 57)):
        mp_sh = json.loads((data_dir / "maps" / f"{mid_sh}.json").read_text("utf-8"))
        sp_sh = next((s for s in mp_sh.get("interactiveSpots", []) if (s.get("x"), s.get("y")) == xy_sh), {})
        if sp_sh.get("shopId") != exp_sid:
            errors.append(f"maps/{mid_sh}.json: spot {xy_sh} expected shopId={exp_sid}, got {sp_sh.get('shopId')!r}")

    bm73 = json.loads((data_dir / "maps/BM73.json").read_text("utf-8"))
    if bm73.get("rosters") or "UDATAS01.DAT" in (bm73.get("udataFiles") or []):
        errors.append(f"maps/BM73.json: expected empty rosters (no UDATAS01 dragon dump), got {len(bm73.get('rosters') or [])}")

    bm27 = json.loads((data_dir / "maps/BM27.json").read_text("utf-8"))
    bm27_rows = bm27.get("rosters") or []
    bm27_by_cid: dict[int, list[dict[str, Any]]] = {}
    for row27 in bm27_rows:
        bm27_by_cid.setdefault(int(row27["charId"]), []).append(row27)
    if 4 in bm27_by_cid:
        errors.append(f"maps/BM27.json: bogus #4 Arkis Mother Dragon must not appear in rosters ({bm27_by_cid[4]})")
    if len(bm27_by_cid.get(129, [])) != 1 or bm27_by_cid[129][0].get("faction") != "npc":
        errors.append(f"maps/BM27.json: Richard (#129) expected single 'npc' entry, got {bm27_by_cid.get(129)}")
    if len(bm27_by_cid.get(49, [])) != 1 or bm27_by_cid[49][0].get("faction") != "npc":
        errors.append(f"maps/BM27.json: Tia (#49) expected single 'npc' entry, got {bm27_by_cid.get(49)}")
    for req_en27 in (139, 162, 255):
        if not any(r.get("faction") == "enemy" for r in bm27_by_cid.get(req_en27, [])):
            errors.append(f"maps/BM27.json: missing enemy boss #{req_en27}")
    for req_pl27 in (47, 83):
        if not any(r.get("faction") == "player" for r in bm27_by_cid.get(req_pl27, [])):
            errors.append(f"maps/BM27.json: missing player #{req_pl27}")
    for req_np27 in (10, 20, 48, 49, 127, 129, 132):
        if not any(r.get("faction") == "npc" for r in bm27_by_cid.get(req_np27, [])):
            errors.append(f"maps/BM27.json: missing npc #{req_np27}")
    bm27_pgs = {int(pg["groupIndex"]): pg for pg in (bm27.get("placementGroups") or [])}
    if (bm27_pgs.get(5) or {}).get("role") != "Npc":
        errors.append(f"maps/BM27.json: placementGroup 5 expected role='Npc', got {bm27_pgs.get(5)}")
    g12_coords_27 = {(s["x"], s["y"]) for s in ((bm27_pgs.get(12) or {}).get("slots") or [])}
    if (bm27_pgs.get(12) or {}).get("role") != "PlayerEntry" or g12_coords_27 != {(12, 23), (0, 10)}:
        errors.append(f"maps/BM27.json: placementGroup 12 expected role='PlayerEntry' at {{(12,23),(0,10)}}, got {bm27_pgs.get(12)}")

    bm18 = json.loads((data_dir / "maps/BM18.json").read_text("utf-8"))
    if any(int(r["charId"]) == 36 for r in bm18.get("rosters") or []):
        errors.append("maps/BM18.json: unspawned #36 Lina Lv 1 must not appear in rosters")
    bm19 = json.loads((data_dir / "maps/BM19.json").read_text("utf-8"))
    if any(int(r["charId"]) == 4 for r in bm19.get("rosters") or []):
        errors.append("maps/BM19.json: bogus #4 Arkis Shadow Lancer must not appear in rosters")

    dlg_rec_cache: dict[str, set[int]] = {}
    no_dlg_spot_kinds = {"Chest", "Door", "WeaponShop", "ItemShop", "SecretShop", "Arena", "GuildShop", "Storage", "Armory", "Vendor"}
    player_entry_maps = 0
    escape_exit_maps = 0
    for mp_file in sorted((data_dir / "maps").glob("BM*.json")):
        mp_obj = json.loads(mp_file.read_text("utf-8"))
        for pg_m in mp_obj.get("placementGroups") or []:
            gi_m = int(pg_m.get("groupIndex", -1))
            if gi_m == 12:
                if pg_m.get("role") != "PlayerEntry":
                    errors.append(f"{mp_file.name}: placementGroup 12 must have role='PlayerEntry', got {pg_m.get('role')!r}")
                if pg_m.get("slots"):
                    player_entry_maps += 1
            elif gi_m == 13:
                if pg_m.get("role") != "EscapeExit":
                    errors.append(f"{mp_file.name}: placementGroup 13 must have role='EscapeExit', got {pg_m.get('role')!r}")
                if pg_m.get("slots"):
                    escape_exit_maps += 1
        mp_by_cid: dict[int, list[dict[str, Any]]] = {}
        for r_mp in mp_obj.get("rosters") or []:
            mp_by_cid.setdefault(int(r_mp["charId"]), []).append(r_mp)
        for m_cid, m_rows in mp_by_cid.items():
            m_facs = {r.get("faction") for r in m_rows}
            m_rg = (char_by_id.get(m_cid) or {}).get("rosterGroup")
            if len(m_facs) > 1 or (m_rg in ("playable", "boss", "npc") and len(m_rows) > 1):
                errors.append(f"{mp_file.name}: duplicate or multi-faction char #{m_cid} ({m_rg}) -> {[(r.get('faction'), r.get('udataFile')) for r in m_rows]}")
        for sp_list_name in ("interactiveSpots", "spotEvents"):
            for sp in mp_obj.get(sp_list_name, []):
                v_sid = sp.get("verifiedSceneId")
                if v_sid is not None:
                    if sp.get("kind") in no_dlg_spot_kinds:
                        errors.append(f"{mp_file.name}: {sp_list_name} {sp.get('kind')} ({sp.get('x')},{sp.get('y')}) must not have verifiedSceneId")
                        break
                    s_fid = sp.get("dialogueFileId")
                    if not s_fid or not (data_dir / "dialogues/files" / f"{s_fid}.json").exists():
                        errors.append(f"{mp_file.name}: {sp_list_name} ({sp.get('x')},{sp.get('y')}) invalid dialogueFileId {s_fid!r}")
                        break
                    if s_fid not in dlg_rec_cache:
                        d_obj = json.loads((data_dir / "dialogues/files" / f"{s_fid}.json").read_text("utf-8"))
                        dlg_rec_cache[s_fid] = {int(e["recordId"]) for e in d_obj.get("entries", []) if not e.get("isMetadata") and e.get("recordId") is not None}
                    check_ids = list(sp.get("verifiedSceneIds") or [v_sid])
                    if v_sid not in check_ids:
                        check_ids.append(v_sid)
                    missing_ids = [rid for rid in check_ids if rid not in dlg_rec_cache[s_fid]]
                    if missing_ids:
                        errors.append(f"{mp_file.name}: {sp_list_name} ({sp.get('x')},{sp.get('y')}) missing recordIds {missing_ids} in {s_fid}")
                        break
    if player_entry_maps != 73 or escape_exit_maps != 9:
        errors.append(f"maps/*.json: expected 73 PlayerEntry and 9 EscapeExit maps, got {player_entry_maps}/{escape_exit_maps}")

    # 10b. Unused.json truthfulness, portrait attribution & rich metadata across all categories
    unused_json = json.loads((data_dir / "unused.json").read_text("utf-8"))
    unused_items = unused_json.get("items", [])
    bad_unused = [x.get("status") for x in unused_items if x.get("status") not in ("Suspect", "Stub")]
    if bad_unused:
        errors.append(f"unused.json: found {len(bad_unused)} non-(Suspect|Stub) items")
    unused_ids_set = {x.get("id") for x in unused_items}
    for exp_removed_p in ("ie1:EF000", "portrait:BF135", "ie1:EF135", "ie1:EF526", "ie1:EF559", "portrait:BF202", "ie1:EF202", "portrait:BF028", "ie1:EF028", "item:27", "item:29", "item:21"):
        if exp_removed_p in unused_ids_set:
            errors.append(f"unused.json: active/obtainable {exp_removed_p!r} should be removed from unused.json")
    for un_it in unused_items:
        cat_chk = un_it.get("category")
        if cat_chk == "Portraits":
            if un_it.get("id") == "portrait:BF012" and ("Runan" not in str(un_it.get("name", "")) or "Beta Portrait" not in str(un_it.get("name", ""))):
                errors.append(f"unused.json: portrait:BF012 must be labeled Runan (Beta Portrait), got {un_it.get('name')!r}")
            if un_it.get("id") == "ie1:EF012" and "Cut Cavalier Prototype" not in str(un_it.get("name", "")):
                errors.append(f"unused.json: ie1:EF012 must be labeled Cut Cavalier Prototype, got {un_it.get('name')!r}")
        elif cat_chk == "Items":
            if not isinstance(un_it.get("localizedName"), dict) or (not un_it.get("imageRelPath") and un_it.get("iconIndex") is None):
                errors.append(f"unused.json: item {un_it.get('id')} missing localizedName or visual path/iconIndex")
                break
        elif cat_chk == "Maps":
            mp_rel = un_it.get("imageRelPath")
            if not mp_rel or not (static_dir / mp_rel).exists():
                errors.append(f"unused.json: map {un_it.get('id')} invalid/missing imageRelPath {mp_rel!r}")
                break
        elif cat_chk == "Units":
            if not un_it.get("isEmptyStub") and not un_it.get("previewUnits"):
                errors.append(f"unused.json: non-empty unit {un_it.get('id')} missing previewUnits")
                break
        elif cat_chk == "Scripts":
            for pl_s in un_it.get("previewLines") or []:
                if "[G:" in str(pl_s.get("ja", "")):
                    errors.append(f"unused.json: script {un_it.get('id')} previewLines contains [G: leak")
                    break
        elif cat_chk == "Events":
            for pl_e in un_it.get("previewLines") or []:
                if "[G:" in str(pl_e.get("ja", "")):
                    errors.append(f"unused.json: event {un_it.get('id')} previewLines contains [G: leak")
                    break
    unused_by_id = {x.get("id"): x for x in unused_items}
    for exp_un_id, exp_un_icon in (("item:47", 46), ("item:63", 62), ("item:79", 78), ("item:175", 174), ("item:204", 173)):
        if exp_un_id in unused_by_id and unused_by_id[exp_un_id].get("iconIndex") != exp_un_icon:
            errors.append(f"unused.json: {exp_un_id} expected iconIndex={exp_un_icon}, got {unused_by_id[exp_un_id].get('iconIndex')!r}")
    xbox_card_ids = {505, 508, 512, 514, 516, 518, 526, 533, 536, 583, 642, 656, 684}
    forbidden_unused_bf = (
        (set(range(501, 800)) - xbox_card_ids)
        | set(range(801, 977))
        | {214, 499, 6, 8, 48, 52, 56, 58, 100, 170, 331, 333, 334, 344, 346, 364, 386, 414, 417, 425, 426, 430, 431, 432, 498}
    )
    forbidden_unused_ef = {
        8, 52, 331, 333, 334, 344, 346, 364, 386, 414, 417, 425, 426, 430, 431, 432, 498,
        500, 501, 502, 503, 504, 505, 506, 509, 510, 512, 513, 514, 520, 521, 522, 523,
        524, 525, 527, 528, 529, 530, 532, 533, 534, 535,
    }
    leaked_active_bf: list[str] = []
    missing_unused_imgs: list[str] = []
    for x in unused_items:
        rel_u = x.get("imageRelPath")
        if rel_u and not (static_dir / rel_u).exists():
            missing_unused_imgs.append(rel_u)
        if x.get("category") == "Portraits":
            iid_u = str(x.get("id") or "")
            m_bf = re.search(r"(?:BF|EF)(\d+)", str(x.get("name") or iid_u))
            if m_bf:
                p_u = int(m_bf.group(1))
                if iid_u.startswith("ie1:") or "EF" in str(x.get("name") or ""):
                    if p_u in forbidden_unused_ef:
                        leaked_active_bf.append(str(x.get("name")))
                elif p_u in forbidden_unused_bf:
                    leaked_active_bf.append(str(x.get("name")))
    if leaked_active_bf:
        errors.append(f"unused.json: active portraits leaked into unused list: {leaked_active_bf[:10]}")
    if missing_unused_imgs:
        errors.append(f"unused.json: missing imageRelPath files on disk: {missing_unused_imgs[:10]}")

    # 10b. Mechanics & Calculator Parameters (static/data/mechanics.json)
    mech_path = data_dir / "mechanics.json"
    mech_stats = mech_formulas = mech_groups = mech_notes = 0
    if not mech_path.exists():
        errors.append("mechanics.json: missing static/data/mechanics.json")
    else:
        mech = json.loads(mech_path.read_text("utf-8"))
        m_stats = mech.get("stats") or []
        m_formulas = mech.get("formulas") or []
        m_calc = mech.get("calculatorParams") or {}
        m_groups = mech.get("skillGroups") or []
        m_notes = mech.get("specialNotes") or []
        mech_stats = len(m_stats)
        mech_formulas = len(m_formulas)
        mech_groups = len(m_groups)
        mech_notes = len(m_notes)
        expected_stat_keys = {"hp", "str", "mag", "skl", "agi", "luk", "def", "wlv", "mov"}
        got_stat_keys = {s.get("key") for s in m_stats}
        if len(m_stats) != 9 or got_stat_keys != expected_stat_keys:
            errors.append(f"mechanics.json: expected 9 stats {sorted(expected_stat_keys)}, got {got_stat_keys}")
        for st_m in m_stats:
            assert_trilingual_field(st_m.get("label"), f"mechanics.stat.{st_m.get('key')}.label", errors)
            assert_trilingual_field(st_m.get("cap"), f"mechanics.stat.{st_m.get('key')}.cap", errors)
            assert_trilingual_field(st_m.get("summary"), f"mechanics.stat.{st_m.get('key')}.summary", errors)
            assert_trilingual_field(st_m.get("details"), f"mechanics.stat.{st_m.get('key')}.details", errors)
        if len(m_formulas) < 8:
            errors.append(f"mechanics.json: expected >=8 formulas, got {len(m_formulas)}")
        valid_fcats = {"offense", "accuracy", "crit", "speed", "progression"}
        for fm_m in m_formulas:
            fid_m = fm_m.get("id", "?")
            if fm_m.get("category") not in valid_fcats:
                errors.append(f"mechanics.json: formula.{fid_m} invalid category {fm_m.get('category')!r}")
            assert_trilingual_field(fm_m.get("title"), f"mechanics.formula.{fid_m}.title", errors)
            assert_trilingual_field(fm_m.get("equation"), f"mechanics.formula.{fid_m}.equation", errors)
            assert_trilingual_field(fm_m.get("explanation"), f"mechanics.formula.{fid_m}.explanation", errors)
            if fm_m.get("notes") is not None:
                assert_trilingual_field(fm_m.get("notes"), f"mechanics.formula.{fid_m}.notes", errors)
        req_calc_num = ("sklHitMult", "asAvoidMult", "lukAvoidMult", "sklCritDiv", "lukCritEvaMult", "doubleAttackDiff", "charismaBonus", "starKillThreshold", "starCritPerKill", "starCritMax")
        for ck in req_calc_num:
            if not isinstance(m_calc.get(ck), (int, float)):
                errors.append(f"mechanics.json: calculatorParams.{ck} missing/non-numeric ({m_calc.get(ck)!r})")
        if m_calc.get("critDamageMode") != "2x_attack":
            errors.append(f"mechanics.json: expected calculatorParams.critDamageMode='2x_attack', got {m_calc.get('critDamageMode')!r}")
        if len(m_groups) < 4:
            errors.append(f"mechanics.json: expected >=4 skillGroups, got {len(m_groups)}")
        skill_id_set = {sk["id"] for sk in skills}
        for sg in m_groups:
            gid = sg.get("id", "?")
            assert_trilingual_field(sg.get("title"), f"mechanics.skillGroup.{gid}.title", errors)
            assert_trilingual_field(sg.get("summary"), f"mechanics.skillGroup.{gid}.summary", errors)
            assert_trilingual_field(sg.get("statEffects"), f"mechanics.skillGroup.{gid}.statEffects", errors)
            if not sg.get("skillIds"):
                errors.append(f"mechanics.json: skillGroup.{gid} empty skillIds")
            for sid in sg.get("skillIds") or []:
                if sid not in skill_id_set:
                    errors.append(f"mechanics.json: skillGroup.{gid} unknown skillId {sid}")
        if len(m_notes) < 7:
            errors.append(f"mechanics.json: expected >=7 specialNotes, got {len(m_notes)}")
        for sn in m_notes:
            nid = sn.get("id", "?")
            assert_trilingual_field(sn.get("badge"), f"mechanics.specialNote.{nid}.badge", errors)
            assert_trilingual_field(sn.get("title"), f"mechanics.specialNote.{nid}.title", errors)
            assert_trilingual_field(sn.get("summary"), f"mechanics.specialNote.{nid}.summary", errors)
            assert_trilingual_field(sn.get("details"), f"mechanics.specialNote.{nid}.details", errors)
            for cid in sn.get("charIds") or []:
                if cid not in char_by_id:
                    errors.append(f"mechanics.json: specialNote.{nid} unknown charId {cid}")
            for sid in sn.get("skillIds") or []:
                if sid not in skill_id_set:
                    errors.append(f"mechanics.json: specialNote.{nid} unknown skillId {sid}")
            for iid in sn.get("itemIds") or []:
                if iid not in item_ids_set:
                    errors.append(f"mechanics.json: specialNote.{nid} unknown itemId {iid}")
        note_by_id = {sn.get("id"): sn for sn in m_notes}
        if "sacred_swords_rings" not in note_by_id:
            errors.append("mechanics.json: missing specialNote 'sacred_swords_rings'")
        enteh_katri_note = note_by_id.get("enteh_katri_dragons") or {}
        if "White Dragon" in str((enteh_katri_note.get("summary") or {}).get("en") or "") or 253 not in (enteh_katri_note.get("charIds") or []) or 145 not in (enteh_katri_note.get("itemIds") or []):
            errors.append("mechanics.json: specialNote 'enteh_katri_dragons' must reference Fire Dragon Neuron (#253) and Ring of Salia (#145)")
        mech_raw = mech_path.read_text("utf-8")
        if re.search(r"SLPS_031\.77|0x[0-9A-Fa-f]{4,}|TRS-Remake|MasterCatalog\.cs|CombatResolver\.cs", mech_raw):
            errors.append("mechanics.json: contains developer/ROM jargon")

    # 10b. Regions enrichment (welt ID, viewports, facts, places w/ map coords + playable/boss/npc characters)
    reg_path = data_dir / "regions.json"
    reg_data = json.loads(reg_path.read_text("utf-8")) if reg_path.exists() else {}
    reg_list = reg_data.get("regions") or []
    fac_list = reg_data.get("factions") or []
    map_id_set = {m.get("mapId") for m in maps_idx if m.get("mapId")}
    inaccessible_count = 0
    if len(reg_list) != 9:
        errors.append(f"regions.json: expected 9 regions, got {len(reg_list)}")
    reg_ids = {r.get("id") for r in reg_list}
    if "welt" not in reg_ids or "wellt" in reg_ids:
        errors.append(f"regions.json: expected 'welt' region id and zero 'wellt' typos (got {sorted(reg_ids)})")
    for f in fac_list:
        if f.get("id") == "wellt":
            errors.append("regions.json: faction has disallowed 'wellt' typo")
        lids = f.get("leaderIds") or []
        if not lids:
            errors.append(f"regions.json: faction {f.get('id')} missing leaderIds")
        for lid in lids:
            if lid not in char_by_id:
                errors.append(f"regions.json: faction {f.get('id')} unknown leaderId {lid}")
    for r in reg_list:
        rid = r.get("id", "?")
        if r.get("factionId") == "wellt":
            errors.append(f"regions.json: {rid} has disallowed 'wellt' factionId")
        assert_trilingual_field(r.get("name"), f"regions.{rid}.name", errors)
        assert_trilingual_field(r.get("summary"), f"regions.{rid}.summary", errors)
        vp = r.get("viewport") or {}
        if not all(isinstance(vp.get(k), (int, float)) for k in ("x", "y", "w", "h")):
            errors.append(f"regions.json: {rid} missing valid viewport")
        else:
            if not (0 <= vp["x"] < 100 and 0 <= vp["y"] < 100 and 1 <= vp["w"] <= 100 and 1 <= vp["h"] <= 100):
                errors.append(f"regions.json: {rid} out-of-range viewport {vp}")
        facts = r.get("facts") or []
        if len(facts) < 2:
            errors.append(f"regions.json: {rid} expected >= 2 region facts, got {len(facts)}")
        for fi, ft in enumerate(facts):
            assert_trilingual_field(ft, f"regions.{rid}.facts[{fi}]", errors)
        cids = r.get("characterIds") or []
        places = r.get("places") or []
        if not cids:
            errors.append(f"regions.json: {rid} has empty characterIds")
        if not places:
            errors.append(f"regions.json: {rid} has empty places")
        for cid in cids:
            ch = char_by_id.get(cid)
            if not ch:
                errors.append(f"regions.json: {rid} unknown charId {cid}")
            elif ch.get("rosterGroup") not in ("playable", "boss", "npc"):
                errors.append(f"regions.json: {rid} disallowed rosterGroup '{ch.get('rosterGroup')}' for charId {cid}")
        populated_places = 0
        roster_rank = {"playable": 0, "boss": 1, "npc": 2}
        for p in places:
            pid = p.get("id", "?")
            assert_trilingual_field(p.get("name"), f"regions.{rid}.places.{pid}.name", errors)
            assert_trilingual_field(p.get("note"), f"regions.{rid}.places.{pid}.note", errors)
            if p.get("fact") is not None:
                assert_trilingual_field(p.get("fact"), f"regions.{rid}.places.{pid}.fact", errors)
            pname_en = (p.get("name") or {}).get("en") or ""
            if "(BM" in pname_en or "Unfinished" in pname_en:
                errors.append(f"regions.json: {rid}.places.{pid} name contains raw/unfinished label '{pname_en}'")
            px, py = p.get("x"), p.get("y")
            if not isinstance(px, (int, float)) or not isinstance(py, (int, float)):
                errors.append(f"regions.json: {rid}.places.{pid} missing numeric x/y coords")
            elif isinstance(vp.get("x"), (int, float)) and isinstance(vp.get("w"), (int, float)):
                if not (vp["x"] <= px <= vp["x"] + vp["w"] and vp["y"] <= py <= vp["y"] + vp["h"]):
                    errors.append(f"regions.json: {rid}.places.{pid} coords ({px},{py}) outside viewport {vp}")
            if p.get("accessible") is False:
                inaccessible_count += 1
            mid = p.get("mapId")
            if mid is not None and mid not in map_id_set:
                errors.append(f"regions.json: {rid}.places.{pid} unknown mapId {mid}")
            pcids = p.get("characterIds") or []
            if pcids:
                populated_places += 1
            prev_rank = -1
            for cid in pcids:
                ch = char_by_id.get(cid)
                if not ch:
                    errors.append(f"regions.json: {rid}.places.{pid} unknown charId {cid}")
                elif ch.get("rosterGroup") not in ("playable", "boss", "npc"):
                    errors.append(f"regions.json: {rid}.places.{pid} disallowed rosterGroup '{ch.get('rosterGroup')}' for charId {cid}")
                else:
                    rk = roster_rank[ch.get("rosterGroup")]
                    if rk < prev_rank:
                        errors.append(f"regions.json: {rid}.places.{pid} characterIds not sorted playable -> boss -> npc (charId {cid})")
                    prev_rank = rk
    if inaccessible_count < 5:
        errors.append(f"regions.json: expected >= 5 inaccessible/unfinished-story places, got {inaccessible_count}")
    all_place_cids = {
        cid
        for r in reg_list
        for pl in (r.get("places") or [])
        for cid in (pl.get("characterIds") or [])
    }
    total_populated = sum(
        1
        for r in reg_list
        for pl in (r.get("places") or [])
        if (pl.get("characterIds") or [])
    )
    if total_populated < 30:
        errors.append(f"regions.json: expected >= 30 places with native characterIds, got {total_populated}")
    missing_playable_origins = sorted(
        ch["id"]
        for ch in chars
        if ch.get("rosterGroup") == "playable" and ch["id"] not in all_place_cids
    )
    if missing_playable_origins:
        errors.append(f"regions.json: playable characters missing from place origins: {missing_playable_origins}")
    missing_boss_places = sorted(
        ch["id"]
        for ch in chars
        if ch.get("rosterGroup") == "boss" and ch["id"] not in all_place_cids
    )
    if missing_boss_places:
        errors.append(f"regions.json: boss characters missing from places: {missing_boss_places}")
    reg_by_id = {r.get("id"): r for r in reg_list}
    welt_places = {pl.get("id"): pl for pl in (reg_by_id.get("welt", {}).get("places") or [])}
    saura_pl = welt_places.get("welt_saura") or {}
    verje_pl = welt_places.get("welt_verje") or {}
    bv_pl = welt_places.get("welt_bandit_valley") or {}
    taurus_pl = welt_places.get("welt_taurus_caves") or {}
    mars_harbor_pl = welt_places.get("welt_mars_harbor") or {}
    welt_castle_pl = welt_places.get("welt_castle") or {}
    loto_pl = welt_places.get("welt_loto_forest") or {}
    if saura_pl.get("mapId") != "BM01" or (saura_pl.get("x"), saura_pl.get("y")) != (40.6, 72.1) or (saura_pl.get("name") or {}).get("en") != "Port Saura":
        errors.append(f"regions.json: welt.welt_saura expected 'Port Saura' BM01 at (40.6, 72.1), got {saura_pl}")
    if any(cid in (saura_pl.get("characterIds") or []) for cid in (1, 3, 4, 1001)):
        errors.append(f"regions.json: welt.welt_saura must not include visiting Razelians (1, 3, 4, 1001), got {saura_pl.get('characterIds')}")
    if (verje_pl.get("x"), verje_pl.get("y")) != (45.0, 82.0) or verje_pl.get("mapId") is not None or 122 not in (verje_pl.get("characterIds") or []):
        errors.append(f"regions.json: welt.welt_verje expected (45.0, 82.0) with mapId=None and Marlon (#122), got {verje_pl}")
    if bv_pl.get("mapId") != "BM02" or (bv_pl.get("x"), bv_pl.get("y")) != (46.8, 86.0):
        errors.append(f"regions.json: welt.welt_bandit_valley expected BM02 at (46.8, 86.0), got {bv_pl}")
    if taurus_pl.get("mapId") != "BM61" or (taurus_pl.get("x"), taurus_pl.get("y")) != (43.3, 87.5):
        errors.append(f"regions.json: welt.welt_taurus_caves expected BM61 at (43.3, 87.5), got {taurus_pl}")
    if mars_harbor_pl.get("mapId") != "BM65" or (mars_harbor_pl.get("x"), mars_harbor_pl.get("y")) != (24.8, 75.3):
        errors.append(f"regions.json: welt.welt_mars_harbor expected BM65 at (24.8, 75.3), got {mars_harbor_pl}")
    for cid in (5, 68, 1002):
        if cid not in (welt_castle_pl.get("characterIds") or []):
            errors.append(f"regions.json: welt.welt_castle missing native charId {cid}")
    if 17 not in (loto_pl.get("characterIds") or []) or 37 in (loto_pl.get("characterIds") or []):
        errors.append(f"regions.json: welt.welt_loto_forest must include Tom (#17) and exclude Holmes (#37), got {loto_pl.get('characterIds')}")
    if any(pl.get("mapId") == "BM08" for pl in welt_places.values()):
        errors.append("regions.json: welt must not contain Shrine of Neuron (BM08)")
    granada_places = {pl.get("id"): pl for pl in (reg_by_id.get("granada", {}).get("places") or [])}
    granada_citadel = granada_places.get("granada_citadel") or {}
    if granada_citadel.get("mapId") != "BM105" or (granada_citadel.get("x"), granada_citadel.get("y")) != (79.2, 63.3):
        errors.append(f"regions.json: granada.granada_citadel expected BM105 at (79.2, 63.3), got {granada_citadel}")
    for cid in (37, 1003, 2, 29, 53):
        if cid not in (granada_citadel.get("characterIds") or []):
            errors.append(f"regions.json: granada.granada_citadel missing native charId {cid}")
    all_place_ids = {
        pl.get("id")
        for r in reg_list
        for pl in (r.get("places") or [])
    }
    for removed_pid in ("granada_inland", "canaan_east_provinces", "reeve_north_frontier", "zoa_imperial_capital"):
        if removed_pid in all_place_ids:
            errors.append(f"regions.json: disallowed/removed placeId '{removed_pid}' still present")
    salia_reg = reg_by_id.get("salia") or {}
    salia_places = {pl.get("id"): pl for pl in (salia_reg.get("places") or [])}
    salia_senay = salia_places.get("salia_senay") or {}
    if 1010 in (salia_reg.get("characterIds") or []) or 1010 in (salia_senay.get("characterIds") or []) or "carina" in str((salia_senay.get("note") or {}).get("en") or "").lower():
        errors.append("regions.json: Carina (#1010) must be removed from Salia / salia_senay")
    salia_village = salia_places.get("salia_village") or {}
    if 1011 in (salia_reg.get("characterIds") or []) or 1011 in (salia_village.get("characterIds") or []):
        errors.append("regions.json: unused Luna (#1011) must be removed from Salia / salia_village")
    welt_reg = reg_by_id.get("welt") or {}
    welt_places = {pl.get("id"): pl for pl in (welt_reg.get("places") or [])}
    welt_verje = welt_places.get("welt_verje") or {}
    if 1014 in (welt_reg.get("characterIds") or []) or 1014 in (welt_verje.get("characterIds") or []):
        errors.append("regions.json: unused Boyce (#1014) must be removed from Welt / welt_verje")
    isla_places = {pl.get("id"): pl for pl in (reg_by_id.get("isla", {}).get("places") or [])}
    if "isla_taurus" in isla_places or any(pl.get("mapId") == "BM61" for pl in isla_places.values()):
        errors.append("regions.json: isla must not contain Taurus Caverns (BM61)")
    if "isla_mermel" in isla_places or any(pl.get("mapId") == "BM69" for pl in isla_places.values()):
        errors.append("regions.json: isla must not contain Mermel Caverns (BM69)")
    swamp_pl = isla_places.get("isla_swamp") or {}
    if swamp_pl.get("accessible") is not True or (swamp_pl.get("x"), swamp_pl.get("y")) != (49.2, 61.1):
        errors.append(f"regions.json: isla.isla_swamp expected accessible=True at (49.2, 61.1), got {swamp_pl}")
    il_pl = isla_places.get("isla_il_village") or {}
    if il_pl.get("mapId") != "BM76" or (il_pl.get("x"), il_pl.get("y")) != (77.5, 85.6):
        errors.append(f"regions.json: isla.isla_il_village expected BM76 at (77.5, 85.6), got {il_pl}")
    for cid in (69, 38, 9):
        if cid not in (il_pl.get("characterIds") or []):
            errors.append(f"regions.json: isla.isla_il_village missing native charId {cid}")
    neuron_pl = isla_places.get("isla_neuron") or {}
    if neuron_pl.get("mapId") != "BM08" or (neuron_pl.get("x"), neuron_pl.get("y")) != (44.2, 65.6):
        errors.append(f"regions.json: isla.isla_neuron expected BM08 at (44.2, 65.6), got {neuron_pl}")
    reeve_reg = reg_by_id.get("reeve", {})
    reeve_places = {pl.get("id"): pl for pl in (reeve_reg.get("places") or [])}
    zems_pl = reeve_places.get("reeve_zemselia") or {}
    if zems_pl.get("mapId") != "BM13" or (zems_pl.get("x"), zems_pl.get("y")) != (59.2, 50.0):
        errors.append(f"regions.json: reeve.reeve_zemselia expected BM13 at (59.2, 50.0), got {zems_pl}")
    halpha_pl = reeve_places.get("reeve_halpha") or {}
    if halpha_pl.get("mapId") != "BM28" or (halpha_pl.get("x"), halpha_pl.get("y")) != (62.5, 54.4):
        errors.append(f"regions.json: reeve.reeve_halpha expected BM28 at (62.5, 54.4), got {halpha_pl}")
    razelia_pl = reeve_places.get("reeve_razelia") or {}
    if razelia_pl.get("mapId") != "BM16" or (razelia_pl.get("x"), razelia_pl.get("y")) != (67.5, 56.7):
        errors.append(f"regions.json: reeve.reeve_razelia expected BM16 at (67.5, 56.7), got {razelia_pl}")
    for cid in (1, 3, 4, 1001):
        if cid not in (razelia_pl.get("characterIds") or []):
            errors.append(f"regions.json: reeve.reeve_razelia missing native charId {cid}")
    river_pl = reeve_places.get("reeve_river") or {}
    if river_pl.get("mapId") != "BM17" or (river_pl.get("x"), river_pl.get("y")) != (69.2, 47.8):
        errors.append(f"regions.json: reeve.reeve_river expected BM17 at (69.2, 47.8), got {river_pl}")
    reeve_pal = reeve_places.get("reeve_palace") or {}
    if reeve_pal.get("mapId") != "BM18" or (reeve_pal.get("x"), reeve_pal.get("y")) != (69.2, 45.6):
        errors.append(f"regions.json: reeve.reeve_palace expected BM18 at (69.2, 45.6), got {reeve_pal}")
    if 122 in (reeve_reg.get("characterIds") or []) or any((pl.get("mapId") == "BM108") for pl in (reeve_reg.get("places") or [])):
        errors.append("regions.json: reeve must not include Marlon (#122) or BM108")
    zoa_places = {pl.get("id"): pl for pl in (reg_by_id.get("zoa", {}).get("places") or [])}
    fire_pl = zoa_places.get("zoa_fire_temple") or {}
    if (fire_pl.get("x"), fire_pl.get("y")) != (57.1, 14.3):
        errors.append(f"regions.json: zoa.zoa_fire_temple expected (57.1, 14.3), got {fire_pl}")
    gerxel_pl = zoa_places.get("zoa_gerxel_altar") or {}
    if (gerxel_pl.get("x"), gerxel_pl.get("y")) != (66.0, 16.9):
        errors.append(f"regions.json: zoa.zoa_gerxel_altar expected (66.0, 16.9), got {gerxel_pl}")
    if "zoa_zemselia" in zoa_places:
        errors.append("regions.json: zoa must not contain zoa_zemselia (moved to reeve.reeve_zemselia)")
    salia_places = {pl.get("id"): pl for pl in (reg_by_id.get("salia", {}).get("places") or [])}
    if 88 not in ((salia_places.get("salia_brahd") or {}).get("characterIds") or []):
        errors.append("regions.json: salia.salia_brahd must include General Zachariah (#88)")
    canaan_places = {pl.get("id"): pl for pl in (reg_by_id.get("canaan", {}).get("places") or [])}
    if "canaan_yoda_village" in canaan_places:
        errors.append("regions.json: canaan must not contain canaan_yoda_village (moved to isla_il_village)")
    canaan_cap = canaan_places.get("canaan_capital") or {}
    if canaan_cap.get("accessible") is not False or (canaan_cap.get("x"), canaan_cap.get("y")) != (85.8, 38.9):
        errors.append(f"regions.json: canaan.canaan_capital expected accessible=False at (85.8, 38.9), got {canaan_cap}")
    leda_places = {pl.get("id"): pl for pl in (reg_by_id.get("leda", {}).get("places") or [])}
    if any(pl.get("mapId") == "BM65" for pl in leda_places.values()):
        errors.append("regions.json: leda must not contain Port Mars (BM65)")
    if 37 in ((leda_places.get("leda_ligria") or {}).get("characterIds") or []):
        errors.append("regions.json: leda.leda_ligria must not include visiting Holmes (#37)")
    mermel_pl = leda_places.get("leda_mermel") or {}
    if mermel_pl.get("mapId") != "BM69" or (mermel_pl.get("x"), mermel_pl.get("y")) != (40.8, 21.1) or 105 not in (mermel_pl.get("characterIds") or []):
        errors.append(f"regions.json: leda.leda_mermel expected BM69 at (40.8, 21.1) with #105, got {mermel_pl}")

    # 10c. Anti-hallucination lore, region origin & joinInfo.mapId regression checks
    welt_places = {pl.get("id"): pl for pl in (reg_by_id.get("welt", {}).get("places") or [])}
    marl_places = {pl.get("id"): pl for pl in (reg_by_id.get("marl", {}).get("places") or [])}
    mars_cids = set((welt_places.get("welt_mars_temple") or {}).get("characterIds") or [])
    oaks_cids = set((marl_places.get("marl_oaks") or {}).get("characterIds") or [])
    for cid in (50, 263):
        if cid not in mars_cids or cid in oaks_cids:
            errors.append(f"regions.json: #{cid} must belong to welt.welt_mars_temple, not marl.marl_oaks")
        bio_en = str(((char_by_id.get(cid) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
        if "Temple of Mars" not in bio_en or any(bad in bio_en for bad in ("Oaks", "traffick", "Map 14")):
            errors.append(f"characters.json: #{cid} biography contains stale/fabricated Oaks lore or misses Temple of Mars")

    neyfa_bio = str(((char_by_id.get(48) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
    canaan_cap_cids = set((canaan_places.get("canaan_capital") or {}).get("characterIds") or [])
    if 48 not in canaan_cap_cids or 48 in set((marl_places.get("marl_selba") or {}).get("characterIds") or []):
        errors.append("regions.json: Neyfa (#48) must belong to canaan.canaan_capital, not marl.marl_selba")
    if "Sennet" not in neyfa_bio or any(bad in neyfa_bio for bad in ("Lionheart", "betrothed")):
        errors.append("characters.json: Neyfa (#48) biography must reference Sennet, not Lionheart/betrothed")

    for cid in (89, 266):
        mb_bio = str(((char_by_id.get(cid) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
        if ("Maria" not in mb_bio and "Katri" not in mb_bio) or any(bad in mb_bio for bad in ("Tia", "slain")):
            errors.append(f"characters.json: #{cid} biography must reference Maria/Katri, not Tia/slain")

    silva_bio = str(((char_by_id.get(131) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
    if 131 not in set((salia_places.get("salia_brahd") or {}).get("characterIds") or []) or "mother" not in silva_bio.lower():
        errors.append("regions/characters: Silva (#131) must belong to salia.salia_brahd and note San's mother")

    if 261 not in set((isla_places.get("isla_morse") or {}).get("characterIds") or []):
        errors.append("regions.json: Mimae (#261) must belong to isla.isla_morse")

    for cid in (169, 170, 171, 172, 173, 174):
        c_bio = str(((char_by_id.get(cid) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
        if "Map 25" not in c_bio or any(bad in c_bio for bad in ("Map 14", "Oaks", "Eisenbach")):
            errors.append(f"characters.json: #{cid} biography must reference Map 25, not Map 14/Oaks/Eisenbach")

    lentz_bio = str(((char_by_id.get(175) or {}).get("lore") or {}).get("biography", {}).get("en") or "")
    if "Map 26" not in lentz_bio or any(bad in lentz_bio for bad in ("Map 25", "Crown Prince")):
        errors.append("characters.json: Lentzenheimer (#175) biography must reference Map 26, not Map 25/Crown Prince")

    for cid in (38, 156):
        for ft in (((char_by_id.get(cid) or {}).get("lore") or {}).get("facts") or []):
            ft_all = f"{(ft.get('title') or {}).get('en', '')} {(ft.get('text') or {}).get('en', '')}"
            if "half-sister" in ft_all.lower() or "half sister" in ft_all.lower():
                errors.append(f"characters.json: #{cid} lore.facts must not claim Half-Sister")

    expected_join_maps = {
        7: "BM05",
        14: "BM04",
        15: "BM04",
        19: "BM06",
        21: "BM06",
        25: "BM11",
        30: "BM105",
        35: "BM103",
        37: "BM08",
        68: "BM92",
        69: "BM76",
        72: "BM61",
        74: "BM04",
        84: "BM61",
        85: "BM65",
        87: "BM106",
        88: "BM108",
    }
    for jcid, exp_map in expected_join_maps.items():
        got_map = ((char_by_id.get(jcid) or {}).get("joinInfo") or {}).get("mapId")
        if got_map != exp_map:
            errors.append(f"characters.json: #{jcid} joinInfo.mapId expected {exp_map!r}, got {got_map!r}")

    # Unused Arena units (#111-#114) must be in named_no_portrait ("Unused"), not Bosses or Brahd
    brahd_cids = set((salia_places.get("salia_brahd") or {}).get("characterIds") or [])
    for un_cid in (111, 112, 113, 114):
        un_ch = char_by_id.get(un_cid) or {}
        if un_ch.get("rosterGroup") != "named_no_portrait":
            errors.append(f"characters.json: #{un_cid} expected rosterGroup='named_no_portrait', got {un_ch.get('rosterGroup')!r}")
        if un_cid in brahd_cids or un_cid in all_place_cids:
            errors.append(f"regions.json: unused unit #{un_cid} must not appear in salia_brahd or any region place")

    norzelia_pl = reeve_places.get("reeve_norzelia") or {}
    if norzelia_pl.get("accessible") is not True or norzelia_pl.get("mapId") != "BM29" or (norzelia_pl.get("x"), norzelia_pl.get("y")) != (77.5, 47.8):
        errors.append(f"regions.json: reeve.reeve_norzelia expected accessible=True BM29 at (77.5, 47.8), got {norzelia_pl}")
    marl_pal = marl_places.get("marl_palace") or {}
    if marl_pal.get("accessible") is not False or (marl_pal.get("x"), marl_pal.get("y")) != (22.5, 50.0) or 129 not in (marl_pal.get("characterIds") or []):
        errors.append(f"regions.json: marl.marl_palace expected accessible=False at (22.5, 50.0) with #129, got {marl_pal}")
    salia_arsos = salia_places.get("salia_arsos") or {}
    if salia_arsos.get("accessible") is not False or salia_arsos.get("mapId") is not None or (salia_arsos.get("x"), salia_arsos.get("y")) != (47.5, 34.4):
        errors.append(f"regions.json: salia.salia_arsos expected accessible=False mapId=None at (47.5, 34.4), got {salia_arsos}")
    salia_ruin = salia_places.get("salia_unnamed_ruin") or {}
    if salia_ruin.get("accessible") is not False or salia_ruin.get("mapId") is not None or (salia_ruin.get("x"), salia_ruin.get("y")) != (51.0, 20.9):
        errors.append(f"regions.json: salia.salia_unnamed_ruin expected accessible=False mapId=None at (51.0, 20.9), got {salia_ruin}")

    # Guardian Dragons BM29 cleanup + Kranion / Tia / Guenchaos Princess Tita lore checks
    bm29_data = json.loads((data_dir / "maps/BM29.json").read_text("utf-8"))
    bm29_cids = [r.get("charId") for r in (bm29_data.get("rosters") or [])]
    if 251 not in bm29_cids or 252 not in bm29_cids:
        errors.append(f"BM29.json: expected spawned dragons #251 Rachis and #252 Mousa, got {bm29_cids}")
    if 253 in bm29_cids or 254 in bm29_cids or bm29_cids.count(251) > 1:
        errors.append("BM29.json: unspawned UDATAS01.DAT dragons (#253/#254 or duplicate #251) must be excluded")
    neuron_apps = {(a.get("file"), a.get("mapId")) for a in ((char_by_id.get(253) or {}).get("appearances") or [])}
    if ("UDATAS01.DAT", "BM08") not in neuron_apps or any(m == "BM29" for _, m in neuron_apps):
        errors.append(f"characters.json: #253 Neuron appearances expected BM08 and no BM29, got {neuron_apps}")
    kranion_apps = {(a.get("file"), a.get("mapId")) for a in ((char_by_id.get(254) or {}).get("appearances") or [])}
    if ("UDATA54.DAT", "BM102") not in kranion_apps or any(m == "BM29" for _, m in kranion_apps):
        errors.append(f"characters.json: #254 Kranion appearances expected BM102 and no BM29, got {kranion_apps}")
    for t_cid in (49, 139, 254):
        t_facts = ((char_by_id.get(t_cid) or {}).get("lore") or {}).get("facts") or []
        for tf in t_facts:
            for ltxt in ((tf.get("title") or {}).get("en", ""), (tf.get("text") or {}).get("en", "")):
                low = ltxt.lower()
                if any(bad in low for bad in ("{char:139}’s younger sister", "{char:139}'s younger sister", "{char:139}’s own sister", "{char:139}'s own sister", "his sister tita")):
                    errors.append(f"characters.json: #{t_cid} lore fact must refer to Tita as {{char:139}}'s wife, not sister: {ltxt[:100]}")
    kran_facts = ((char_by_id.get(254) or {}).get("lore") or {}).get("facts") or []
    kran_blob = " ".join((tf.get("text") or {}).get("en", "") for tf in kran_facts)
    if len(kran_facts) < 2 or "Princess Tita" not in kran_blob or "Map 21" not in kran_blob or "eternal rest" not in kran_blob:
        errors.append("characters.json: #254 Kranion must have >=2 facts explaining Princess Tita in Map 21 and eternal rest (MB1_MB74)")

    expected_dragon_gear = {
        251: (8, None, [110, 112], [159]),
        252: (1, None, [112, 110], [159]),
        253: (1, None, [112, 110], [159]),
        254: (30, {"hp": 60, "str": 18, "mag": 10, "skl": 17, "agi": 17, "luk": 3, "def": 17, "wlv": 1, "mov": 4}, [110, 112], [159]),
        255: (30, None, [111, 105], [159, 158]),
    }
    for d_cid, (exp_lv, exp_stats, exp_weaps, exp_items) in expected_dragon_gear.items():
        d_ch = char_by_id.get(d_cid) or {}
        d_weaps = [w.get("itemId") for w in (d_ch.get("startingWeapons") or [])]
        d_items = [it.get("itemId") for it in (d_ch.get("startingItems") or [])]
        if d_ch.get("baseLevel") != exp_lv or d_weaps != exp_weaps or d_items != exp_items:
            errors.append(
                f"characters.json: #{d_cid} expected lv={exp_lv} weapons={exp_weaps} items={exp_items}, "
                f"got lv={d_ch.get('baseLevel')} weapons={d_weaps} items={d_items}"
            )
        if d_cid == 251 and 158 in d_items:
            errors.append("characters.json: #251 Rachis must not carry unused UDATAS07 #158 *Dragon Scute")
        if exp_stats is not None and d_ch.get("baseStats") != exp_stats:
            errors.append(f"characters.json: #{d_cid} expected baseStats={exp_stats}, got {d_ch.get('baseStats')}")

    # Battle sprite map & UPAL palettes checks (B.BIN 0x75114)
    bsmap = json.loads((data_dir / "battle_sprites_map.json").read_text("utf-8"))
    cls9_bus = {(e.get("charId"), e.get("weaponKey"), e.get("gender"), e.get("buId")) for e in (bsmap.get("classes", {}).get("9") or [])}
    if (0, 234, 1, "BU056") not in cls9_bus or (0, 233, 1, "BU603") not in cls9_bus:
        errors.append(f"battle_sprites_map.json: class 9 missing female Cavalier entries BU056/BU603, got {sorted(cls9_bus)}")
    cls92_bus = {(e.get("charId"), e.get("weaponKey"), e.get("buId")) for e in (bsmap.get("classes", {}).get("92") or [])}
    if (38, 233, "BU227") not in cls92_bus or (14, 233, "BU227") not in cls92_bus:
        errors.append("battle_sprites_map.json: class 92 missing Shigen (#38) or Vega (#14) BU227 entries")
    cls92_pals = {(p.get("charId"), p.get("upalId")) for p in (bsmap.get("palettes", {}).get("92") or [])}
    if (38, 57) not in cls92_pals:
        errors.append(f"battle_sprites_map.json: class 92 missing Shigen (#38) UPAL 57 palette, got {sorted(cls92_pals)}")
    bpal = json.loads((data_dir / "battle_palettes.json").read_text("utf-8"))
    if len(bpal.get("upals") or {}) < 180 or len(bpal.get("buCluts") or {}) < 530:
        errors.append(f"battle_palettes.json: expected >=180 upals and >=530 buCluts, got {len(bpal.get('upals') or {})}/{len(bpal.get('buCluts') or {})}")
    if len(bpal.get("wpnpals") or {}) < 75 or len(bpal.get("glowWeaponIds") or []) != 14:
        errors.append(f"battle_palettes.json: expected >=75 wpnpals and 14 glowWeaponIds, got {len(bpal.get('wpnpals') or {})}/{len(bpal.get('glowWeaponIds') or [])}")

    # Battle audio BGM & SFX assets check
    audio_dir = static_dir / "assets" / "audio"
    for bgm_name in ("battle_normal.ogg", "battle_boss.ogg", "battle_arena.ogg"):
        if not (audio_dir / "bgm" / bgm_name).exists():
            errors.append(f"Missing exported battle BGM asset: static/assets/audio/bgm/{bgm_name}")
    sfx_manifest_path = audio_dir / "sfx" / "manifest.json"
    if not sfx_manifest_path.exists():
        errors.append("Missing battle SFX manifest: static/assets/audio/sfx/manifest.json")
    else:
        sfx_man = json.loads(sfx_manifest_path.read_text("utf-8"))
        for cue, sfx_rel in (sfx_man.get("sfx") or {}).items():
            if not (static_dir / sfx_rel).exists():
                errors.append(f"Missing battle SFX file for {cue}: static/{sfx_rel}")

    # Character Interactions checks (#14 Vega, #38 Shigen, #175 Lentzenheimer)
    for icid in (14, 38, 175):
        cfacts = ((char_by_id.get(icid) or {}).get("lore") or {}).get("facts") or []
        inters = [f for f in cfacts if f.get("category") == "interaction"]
        if not inters:
            errors.append(f"characters.json: #{icid} missing category=='interaction' events")
        for inf in inters:
            dref = inf.get("dialogueRef") or {}
            if not dref.get("fileId") or dref.get("sceneId") is None:
                errors.append(f"characters.json: #{icid} interaction missing dialogueRef: {inf.get('title')}")
            for lang in ("en", "ja", "vi"):
                if not ((inf.get("title") or {}).get(lang) or "").strip() or not ((inf.get("text") or {}).get(lang) or "").strip():
                    errors.append(f"characters.json: #{icid} interaction missing {lang} localization")

    # Stephanie (#76) -> Runan (#1) Wardblade ({item:19}) fact & dialogueRef integrity across all characters
    for wcid in (76, 1):
        cfacts = ((char_by_id.get(wcid) or {}).get("lore") or {}).get("facts") or []
        has_wardblade = any(
            f.get("category") == "fact"
            and "{item:19}" in ((f.get("title") or {}).get("en") or "")
            and f.get("dialogueRef") == {"fileId": "MG1_GEVMSG17", "sceneId": 64}
            for f in cfacts
        )
        if not has_wardblade:
            errors.append(f"characters.json: #{wcid} missing Stephanie -> Runan {{item:19}} fact with MG1_GEVMSG17#64")

    dlg_record_cache: dict[str, set[int]] = {}
    for ch in chars:
        for cf in ((ch.get("lore") or {}).get("facts") or []):
            dref = cf.get("dialogueRef")
            if dref:
                fid = dref.get("fileId")
                sid = dref.get("sceneId")
                if fid not in dlg_record_cache:
                    df = data_dir / "dialogues" / "files" / f"{fid}.json"
                    if not df.exists():
                        dlg_record_cache[fid] = set()
                    else:
                        ddata = json.loads(df.read_text("utf-8"))
                        dlg_record_cache[fid] = {
                            e.get("recordId") for e in ddata.get("entries", []) if e.get("recordId") is not None
                        }
                if not dlg_record_cache[fid]:
                    errors.append(f"characters.json: #{ch.get('id')} fact references missing dialogue file {fid}")
                elif sid not in dlg_record_cache[fid]:
                    errors.append(f"characters.json: #{ch.get('id')} fact references missing sceneId {sid} in {fid}")

    # Walkthrough Turn Events & Step-by-Step Tactical Walkthrough coverage across EN / JA / VI
    for ch in chapters:
        prose = ch.get("prose") or {}
        en_html = prose.get("en") or ""
        has_turns_en = "blk-turns" in en_html
        has_ol_en = bool(re.search(r'<div class="sblk blk-strat"><h4>[^<]+</h4><ol>', en_html))
        for lang in ("ja", "vi"):
            lhtml = prose.get(lang) or ""
            if has_turns_en and "blk-turns" not in lhtml:
                errors.append(f"walkthrough.json: {ch.get('id')} missing blk-turns in {lang}")
            if has_ol_en and not re.search(r'<div class="sblk blk-strat"><h4>[^<]+</h4><ol>', lhtml):
                errors.append(f"walkthrough.json: {ch.get('id')} missing <ol> blk-strat tactical walkthrough in {lang}")

    # 11. Size budgets (<250 MB total static/, <25 MB max single file)
    total_bytes = 0
    max_file = ("", 0)
    for p in static_dir.rglob("*"):
        if p.is_file():
            sz = p.stat().st_size
            total_bytes += sz
            if sz > max_file[1]:
                max_file = (str(p.relative_to(repo_dir)), sz)
    total_mb = total_bytes / (1024 * 1024)
    max_mb = max_file[1] / (1024 * 1024)
    if total_mb >= 250.0:
        errors.append(f"static/ size {total_mb:.2f} MB exceeds 250 MB budget")
    if max_mb >= 25.0:
        errors.append(f"max single file {max_file[0]} ({max_mb:.2f} MB) exceeds 25 MB limit")

    # 12. Strict repo hygiene scan (zero hardcoded Windows drive letters, user dirs, or local URIs)
    scan_roots = ["src", "scripts", "docs", "README.md", "AGENTS.md", "unused-report/index.html", "package.json", "svelte.config.js", "vite.config.js"]
    scan_exts = {".py", ".ts", ".js", ".svelte", ".md", ".html", ".json", ".css", ".yml", ".yaml"}
    hygiene_hits: list[str] = []
    for root_rel in scan_roots:
        rp = repo_dir / root_rel
        if not rp.exists():
            continue
        targets = [rp] if rp.is_file() else [f for f in rp.rglob("*") if f.is_file() and f.suffix.lower() in scan_exts]
        for tf in targets:
            txt = tf.read_text("utf-8", errors="ignore")
            for ln_no, line in enumerate(txt.splitlines(), start=1):
                if FORBIDDEN_PATH_RE.search(line):
                    hygiene_hits.append(f"{tf.relative_to(repo_dir)}:{ln_no}: {line.strip()[:120]}")
    if hygiene_hits:
        errors.append(f"Repo hygiene violation(s) found:\n  " + "\n  ".join(hygiene_hits[:10]))

    # Summary output
    print("=== TRS Data & Hygiene Verification ===")
    print(f"Characters : {len(chars)} total, {len(playable)} playable, {title_count} titles")
    print(f"Classes    : {len(classes)}")
    print(f"Items      : {len(items)} total, {len(active_items)} active")
    print(f"Terrains   : {len(terrains)}")
    print(f"Skills     : {len(skills)}")
    print(f"Walkthrough: {len(chapters)} chapters, {len(wt.get('roster', []))} roster, {len(wt.get('endingSlides', []))} ending slides")
    print(f"Dialogues  : {total_dlg_files} files (EN={files_en}/{total_dlg_files} {file_en_pct:.1f}%, VI={files_vi}/{total_dlg_files} {file_vi_pct:.1f}%; JA □={ja_box_leaks}, [G:={ja_g_leaks})")
    print(f"Records    : {rec_total} non-meta (JA={rec_ja}, EN={rec_en} {rec_en_pct:.1f}%, VI={rec_vi} {rec_vi_pct:.1f}%)")
    print(f"Relations  : {rel.get('recordCount')} records, {rel.get('edgeCount')} directional edges")
    print(f"Animations : {len(battle)} battle (min frameCount={min((b['frameCount'] for b in battle), default=0)}), {len(anims.get('units', []))} units, {len(anims.get('portraits', []))} portraits, {len(anims.get('battleBackgrounds', []))} BGs")
    print(f"Maps       : {len(maps_idx)}")
    print(f"Mechanics  : {mech_stats} stats, {mech_formulas} formulas, {mech_groups} skillGroups, {mech_notes} specialNotes")
    print(f"Unused     : {len(unused_items)} items, {len(unused_json.get('idGaps', []))} ID gaps (Portraits={unused_json.get('categoryCounts', {}).get('Portraits', 0)})")
    print(f"Static Size: {total_mb:.2f} MB total, max file {max_file[0]} ({max_mb:.2f} MB)")
    print(f"Hygiene    : {'PASS (0 local paths)' if not hygiene_hits else f'FAIL ({len(hygiene_hits)} hits)'}")

    if errors:
        print("\nFAILURES:")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("\nALL VERIFICATION CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
