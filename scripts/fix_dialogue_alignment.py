#!/usr/bin/env python3
"""Fix dialogue turn alignment and missing translations across static/data/dialogues/.

Usage:
    python scripts/fix_dialogue_alignment.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

FILES_DIR = Path("static/data/dialogues/files")
INDEX_PATH = Path("static/data/dialogues/index.json")

# Proper-name / term triplets (en_sub, ja_sub, vi_sub) used as alignment anchors
ANCHOR_PAIRS: list[tuple[str, str, str]] = [
    ("runan", "リュナン", "runan"),
    ("kreiss", "クライス", "claiss"),
    ("letena", "レティーナ", "letina"),
    ("ezekiel", "エゼキエル", "ezekiel"),
    ("sasha", "サーシャ", "sasha"),
    ("holmes", "ホームズ", "holmes"),
    ("katri", "アトリ", "katori"),
    ("shigen", "シゲン", "shigen"),
    ("julia", "ジュリフ", "julia"),
    ("raffin", "ラフィン", "lafin"),
    ("sharon", "シャロン", "sharon"),
    ("maruj", "マルジュ", "maruju"),
    ("enteh", "エンテ", "enteh"),
    ("maeve", "メーヴェ", "mowe"),
    ("eugen", "オイゲン", "oigen"),
    ("narcus", "ナルサス", "narsus"),
    ("sennet", "セネト", "seneth"),
    ("tia", "ティフ", "tia"),
    ("richard", "リシャール", "richard"),
    ("eisenbach", "エーゼン", "eisen"),
    ("zachariah", "ザカリ", "zakaria"),
    ("salia", "サリフ", "saria"),
    ("canaan", "アナン", "canaan"),
    ("verje", "ヴェルジェ", "verge"),
    ("reeve", "リーヴェ", "reeve"),
    ("zoa", "ゾーフ", "zoa"),
    ("berom", "ベロム", "berom"),
    ("codha", "コッダ", "codda"),
    ("marlon", "ワーロン", "marlon"),
    ("gerxel", "ガーゼル", "garzel"),
    ("garo", "ガロ", "garo"),
    ("xeno", "ゼノ", "xeno"),
    ("juni", "ユニ", "yuni"),
    ("kate", "ケイト", "kate"),
    ("plum", "プラム", "plum"),
    ("lionheart", "レオンハート", "leonhart"),
    ("mark", "ワルコ", "marco"),
    ("zieg", "ジーク", "zieg"),
    ("rebecca", "レベッカ", "rebecca"),
    ("meriel", "メリエル", "meriel"),
    ("norton", "ノートン", "norton"),
    ("bartz", "バーツ", "bartz"),
    ("raquel", "ラケル", "laquel"),
    ("luca", "ルア", "luca"),
    ("alfred", "フフリード", "afreed"),
    ("liza", "リーザ", "liza"),
    ("leda", "レダ", "leda"),
    ("granada", "グラナダ", "granada"),
    ("razelia", "ラゼリフ", "lazeria"),
    ("barge", "バージェ", "barge"),
    ("black rain", "ブラックレイン", "mưa đen"),
    ("ahab", "フハブ", "ahabu"),
    ("yutona", "ユトナ", "yuthna"),
    ("gramud", "グラムド", "glamdo"),
    ("varunastra", "バルムンク", "varunastra"),
    ("sieg", "ジーク", "zieg"),
    ("sylph", "シルフィード", "holsety"),
    ("krisheena", "クリシーヌ", "krishina"),
    ("vortex", "ボルテックス", "vortex"),
    ("guenchaos", "グエンカオス", "guen"),
    ("barbarossa", "バルバロッサ", "barbarossa"),
    ("rene", "レネ", "rene"),
    ("sun", "サン", "sun"),
    ("fraus", "フラウス", "fraus"),
    ("leyfa", "レイファ", "leyfa"),
]


def split_paras(text: str) -> list[str]:
    """Split text into non-empty double-newline paragraphs."""
    return [p.strip() for p in text.split("\n\n") if p.strip()]


def collect_lang_paras(entry: dict[str, Any], lang: str) -> list[str]:
    """Collect ordered paragraphs for `lang`, preserving all non-empty text."""
    turns = entry.get("turns", [])
    turn_paras: list[str] = []
    for t in turns:
        txt = (t.get("text") or {}).get(lang, "")
        if txt.strip():
            turn_paras.extend(split_paras(txt))
    entry_txt = (entry.get("text") or {}).get(lang, "")
    entry_paras = split_paras(entry_txt) if entry_txt.strip() else []
    if len(entry_paras) >= len(turn_paras):
        return entry_paras
    return turn_paras


def is_ellipsis(txt: str) -> bool:
    s = re.sub(r"[\s.…・,、。!?！？\-]+", "", txt)
    return len(s) == 0


def dp_align_paragraphs(
    en_turns_texts: list[str],
    target_paras: list[str],
    lang: str,
) -> list[str]:
    """Globally align M >= N target paragraphs onto N reference turns using 2D DP."""
    n = len(en_turns_texts)
    m = len(target_paras)
    if n == 0:
        return []
    if m == 0:
        return [""] * n
    if m == n:
        return list(target_paras)
    if n == 1:
        return ["\n\n".join(target_paras)]
    if m < n:
        out = [""] * n
        for idx, p in enumerate(target_paras):
            out[min(idx, n - 1)] = p
        return out

    en_lens = [max(1, len(re.sub(r"\s+", "", t))) for t in en_turns_texts]
    total_en = sum(en_lens) or 1
    en_fracs = [x / total_en for x in en_lens]
    en_pcnts = [max(1, len(split_paras(t))) for t in en_turns_texts]

    p_lens = [max(1, len(re.sub(r"\s+", "", p))) for p in target_paras]
    total_p = sum(p_lens) or 1
    pref_len = [0] * (m + 1)
    for k in range(m):
        pref_len[k + 1] = pref_len[k] + p_lens[k]

    en_lower = [t.lower() for t in en_turns_texts]
    p_lower = [p.lower() for p in target_paras]

    def slice_score(i: int, a: int, b: int) -> float:
        cnt = b - a
        seg_len = pref_len[b] - pref_len[a]
        seg_frac = seg_len / total_p
        e_frac = en_fracs[i]

        cost = 22.0 * abs(seg_frac - e_frac)
        cost += 1.6 * abs(cnt - en_pcnts[i])
        if en_lens[i] <= 20 and cnt > 1:
            cost += 5.0 * (cnt - 1)
        if en_lens[i] <= 10 and seg_len > 40:
            cost += 6.0

        en_t = en_turns_texts[i]
        seg_joined = "\n\n".join(target_paras[a:b])
        en_el = is_ellipsis(en_t)
        seg_el = is_ellipsis(seg_joined)
        if en_el and seg_el:
            cost -= 8.0
        elif en_el and not seg_el:
            cost += 12.0 + 0.15 * seg_len
        elif not en_el and seg_el and en_lens[i] > 18:
            cost += 9.0

        e_strip = en_t.strip()
        s_strip = seg_joined.strip()
        if e_strip and s_strip:
            e_q = "?" in e_strip or "？" in e_strip
            s_q = "?" in s_strip or "？" in s_strip
            if e_q and s_q:
                cost -= 1.2
            elif e_q != s_q and en_lens[i] <= 60:
                cost += 0.8
            e_ex = "!" in e_strip or "！" in e_strip
            s_ex = "!" in s_strip or "！" in s_strip
            if e_ex and s_ex:
                cost -= 0.8

        el = en_lower[i]
        sl = " ".join(p_lower[a:b])
        for a_en, a_ja, a_vi in ANCHOR_PAIRS:
            tgt_kw = a_ja if lang == "ja" else a_vi
            in_en = a_en in el
            in_seg = tgt_kw in sl
            if in_en and in_seg:
                cost -= 3.5
            elif in_en != in_seg:
                cost += 1.2

        return cost

    INF = 1e18
    dp = [[INF] * (m + 1) for _ in range(n + 1)]
    parent = [[-1] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0.0

    for i in range(1, n + 1):
        b_min = i
        b_max = m - (n - i)
        for b in range(b_min, b_max + 1):
            a_min = i - 1
            a_max = b - 1
            best_c = INF
            best_a = -1
            for a in range(a_min, a_max + 1):
                if dp[i - 1][a] >= INF * 0.5:
                    continue
                c = dp[i - 1][a] + slice_score(i - 1, a, b)
                if c < best_c:
                    best_c = c
                    best_a = a
            dp[i][b] = best_c
            parent[i][b] = best_a

    bounds: list[tuple[int, int]] = []
    cur = m
    for i in range(n, 0, -1):
        prev = parent[i][cur]
        bounds.append((prev, cur))
        cur = prev
    bounds.reverse()
    return ["\n\n".join(target_paras[a:b]) for a, b in bounds]


def sync_entry_text(entry: dict[str, Any]) -> None:
    """Recompute entry.text.{en,ja,vi} from turns."""
    turns = entry.get("turns", [])
    if not turns:
        return
    for lang in ("en", "ja", "vi"):
        parts = [t["text"].get(lang, "").strip() for t in turns if t["text"].get(lang, "").strip()]
        entry["text"][lang] = "\n\n".join(parts)


# 22 M >= N partial-mismatch targets solved cleanly via 2D DP
# (MG1_GEVMSG66 idx=3, MB1_MB70 idx=4, MB1_MB102 idx=1, MB1_MB71 idx=1/2,
#  MG1_GEVMSG30 idx=4, MB1_MB65 idx=2/3 VI&JA use audited explicit maps below.)
PARTIAL_GE_TARGETS: list[tuple[str, int, str]] = [
    ("MB1_MB130.json", 2, "vi"),
    ("MB1_MB146.json", 0, "vi"),
    ("MB1_MB147.json", 0, "ja"),
    ("MB1_MB15.json", 6, "vi"),
    ("MB1_MB4.json", 10, "vi"),
    ("MB1_MB70.json", 0, "ja"),
    ("MB1_MB71.json", 3, "vi"),
    ("MG1_GEVMSG05.json", 1, "vi"),
    ("MG1_GEVMSG10.json", 1, "vi"),
    ("MG1_GEVMSG12.json", 1, "ja"),
    ("MG1_GEVMSG12.json", 1, "vi"),
    ("MG1_GEVMSG32.json", 4, "vi"),
    ("MG1_GEVMSG32.json", 5, "vi"),
    ("MG1_GEVMSG32.json", 6, "vi"),
    ("MG1_GEVMSG35.json", 11, "vi"),
    ("MG1_GEVMSG45.json", 0, "vi"),
    ("MG1_GEVMSG66.json", 0, "vi"),
]

# Hidden non-empty speaker-shifted cram entries
CRAM_SHIFT_TARGETS: list[tuple[str, int, str]] = [
    ("MB1_MB133.json", 8, "vi"),
    ("MG1_GEVMSG01.json", 2, "vi"),
]


def apply_slice_override(
    entry: dict[str, Any],
    lang: str,
    paras: list[str],
    mapping: list[tuple[str, Any]],
) -> None:
    """Apply an explicit per-turn mapping of ('p', idx_or_list) or ('lit', str)."""
    turns = entry["turns"]
    assert len(mapping) == len(turns), f"mapping len {len(mapping)} != {len(turns)}"
    for ti, (kind, val) in enumerate(mapping):
        if kind == "p":
            if isinstance(val, int):
                turns[ti]["text"][lang] = paras[val]
            else:
                turns[ti]["text"][lang] = "\n\n".join(paras[idx] for idx in val)
        elif kind == "lit":
            turns[ti]["text"][lang] = val
        else:
            raise ValueError(f"Unknown kind: {kind}")
    sync_entry_text(entry)


def main() -> int:
    modified_files: set[str] = set()
    cache: dict[str, dict[str, Any]] = {}

    def get_file(fname: str) -> dict[str, Any]:
        if fname not in cache:
            cache[fname] = json.loads((FILES_DIR / fname).read_text("utf-8"))
        return cache[fname]

    def mark_dirty(fname: str) -> None:
        modified_files.add(fname)

    # 1. Fix MB1_MB70.json idx=4 spurious T00 (en=',', speakerPortraitId=None)
    #    Collect JA (5 paras) & VI (6 paras) BEFORE dropping T00 so nothing is lost.
    mb70 = get_file("MB1_MB70.json")
    e70_4 = mb70["entries"][4]
    if e70_4["turns"] and e70_4["turns"][0]["text"]["en"].strip() == ",":
        p70_ja = collect_lang_paras(e70_4, "ja")
        p70_vi = collect_lang_paras(e70_4, "vi")
        e70_4["turns"] = e70_4["turns"][1:]
        assert len(e70_4["turns"]) == 5
        assert len(p70_ja) == 5 and len(p70_vi) == 6
        apply_slice_override(
            e70_4,
            "ja",
            p70_ja,
            [("p", 0), ("p", 1), ("p", 2), ("p", 3), ("p", 4)],
        )
        apply_slice_override(
            e70_4,
            "vi",
            p70_vi,
            [("p", 0), ("p", 1), ("p", 2), ("p", 3), ("p", [4, 5])],
        )
        mark_dirty("MB1_MB70.json")
        print("Fixed MB1_MB70.json idx=4 (dropped spurious ',' T00 & aligned 5 JA / 6 VI paras)")

    # 2. Run 2D DP alignment on M >= N partial targets + clean cram-shifts
    for fname, idx, lang in PARTIAL_GE_TARGETS + CRAM_SHIFT_TARGETS:
        entry = get_file(fname)["entries"][idx]
        turns = entry["turns"]
        en_texts = [t["text"]["en"] for t in turns]
        paras = collect_lang_paras(entry, lang)
        aligned = dp_align_paragraphs(en_texts, paras, lang)
        for ti, val in enumerate(aligned):
            turns[ti]["text"][lang] = val
        sync_entry_text(entry)
        mark_dirty(fname)

    # 3. Audited manual 1:1 fixes for MG1_GEVMSG66 idx=3, 7 M<N entries, and 4 special cram-shifts

    # 3a. MG1_GEVMSG66 idx=3 (Scene #4: Letena / Kreiss / Ezekiel)
    e66_3 = get_file("MG1_GEVMSG66.json")["entries"][3]
    p66_3 = collect_lang_paras(e66_3, "vi")
    apply_slice_override(
        e66_3,
        "vi",
        p66_3,
        [
            ("p", 0),              # T00 Kreiss
            ("p", [1, 2]),         # T01 Letena
            ("p", 3),              # T02 Kreiss
            ("p", 4),              # T03 Letena
            ("p", [5, 6]),         # T04 Kreiss
            ("p", 7),              # T05 Letena
            ("p", 8),              # T06 Ezekiel
            ("p", 9),              # T07 Letena
            ("p", 10),             # T08 Ezekiel
            ("p", 11),             # T09 Letena
            ("p", [12, 13]),       # T10 Ezekiel
            ("p", 14),             # T11 Letena
            ("p", [15, 16, 17]),   # T12 Ezekiel
            ("lit", "Á..."),       # T13 Letena ("No..." / "あ……") — omitted before P18 in VN
            ("p", [18, 19]),       # T14 Ezekiel
            ("p", 20),             # T15 Letena ("No... Sir Kreiss, I'm so sorry...!")
            ("p", 21),             # T16 Kreiss ("No, Letena, it's all right...")
            ("p", 22),             # T17 Ezekiel
            ("p", 23),             # T18 Kreiss
        ],
    )
    mark_dirty("MG1_GEVMSG66.json")

    # 3b. MB1_MB100 idx=3 (vi: 6 turns, 5 paras)
    e100_3 = get_file("MB1_MB100.json")["entries"][3]
    p100_3 = collect_lang_paras(e100_3, "vi")
    apply_slice_override(
        e100_3,
        "vi",
        p100_3,
        [("p", 0), ("p", 1), ("p", 2), ("p", 3), ("p", 4), ("lit", "Vâng...")],
    )
    mark_dirty("MB1_MB100.json")

    # 3c. MB1_MB46 idx=8 (vi: 11 turns, 10 paras where P00 combined T00 + T01)
    e46_8 = get_file("MB1_MB46.json")["entries"][8]
    p46_8 = collect_lang_paras(e46_8, "vi")
    assert len(p46_8) == 10
    apply_slice_override(
        e46_8,
        "vi",
        p46_8,
        [
            ("lit", "Hừm. Bọn Đế quốc quá tệ.\nChỉ phòng thủ trước quân đồng minh Yuthna thôi."),
            ("lit", "Tất cả đều là vì bọn ta chiến đấu giải phóng tổ quốc.\nTrước khi quân đồng minh tới thì quân số của chúng đã giảm nhiều rồi.\nHãy cảm ơn tụi này đi."),
            ("p", 1),   # T02
            ("p", 2),   # T03
            ("p", 3),   # T04
            ("p", 4),   # T05 ......
            ("p", 5),   # T06 Cái tiệm này phục dụ kém quá...
            ("p", 6),   # T07 Chớ có phách lối!...
            ("p", 7),   # T08 ...Cái giề!?
            ("p", 8),   # T09 Hn! Đằng kia có tên đồng minh...
            ("p", 9),   # T10 Tặc...Mày nhớ nghe con!
        ],
    )
    mark_dirty("MB1_MB46.json")

    # 3d. MB1_MB61 idx=0 (vi: 18 turns, 17 paras; T03, T04, T10 omitted in VN)
    e61_0 = get_file("MB1_MB61.json")["entries"][0]
    p61_0 = collect_lang_paras(e61_0, "vi")
    assert len(p61_0) == 17
    apply_slice_override(
        e61_0,
        "vi",
        p61_0,
        [
            ("p", 0),            # T00 Runan
            ("p", 1),            # T01 Lionheart
            ("p", 2),            # T02 Runan
            ("lit", "Thuở trẻ ta từng chịu ơn ngài,\nĐại công còn từng cứu mạng ta nữa."),
            ("lit", "Cứu mạng ngài sao?..."),
            ("p", 3),            # T05 Lionheart
            ("p", 4),            # T06 Runan
            ("p", [5, 6]),       # T07 Lionheart
            ("p", 7),            # T08 Runan
            ("p", 8),            # T09 Lionheart
            ("lit", "Vậy 6 vị hiền giả là những ai?"),
            ("p", 9),            # T11 Lionheart
            ("p", 10),           # T12 Runan
            ("p", 11),           # T13 Lionheart
            ("p", 12),           # T14 Runan
            ("p", [13, 14]),     # T15 Lionheart
            ("p", 15),           # T16 Runan
            ("p", 16),           # T17 Lionheart
        ],
    )
    mark_dirty("MB1_MB61.json")

    # 3e. MG1_GEVMSG04 idx=0 (vi: 13 turns, 11 paras; T08 & T09 are silence '......')
    e04_0 = get_file("MG1_GEVMSG04.json")["entries"][0]
    p04_0 = collect_lang_paras(e04_0, "vi")
    assert len(p04_0) == 11
    apply_slice_override(
        e04_0,
        "vi",
        p04_0,
        [
            ("p", 0),
            ("p", 1),
            ("p", 2),
            ("p", 3),
            ("p", 4),
            ("p", 5),
            ("p", 6),
            ("p", 7),
            ("lit", "......"),
            ("lit", "......"),
            ("p", 8),
            ("p", 9),
            ("p", 10),
        ],
    )
    mark_dirty("MG1_GEVMSG04.json")

    # 3f. MG1_GEVMSG31 idx=13 (vi: 8 turns, 7 paras; T06 omitted before T07 '......')
    e31_13 = get_file("MG1_GEVMSG31.json")["entries"][13]
    p31_13 = collect_lang_paras(e31_13, "vi")
    assert len(p31_13) == 7
    apply_slice_override(
        e31_13,
        "vi",
        p31_13,
        [
            ("p", 0),
            ("p", 1),
            ("p", 2),
            ("p", 3),
            ("p", 4),
            ("p", 5),
            ("lit", "Xin lỗi... Sharon..."),
            ("p", 6),
        ],
    )
    mark_dirty("MG1_GEVMSG31.json")

    # 3g. MG1_GEVMSG35 idx=3 (vi: 4 turns, 3 paras; T03 = 'Shigen...')
    e35_3 = get_file("MG1_GEVMSG35.json")["entries"][3]
    p35_3 = collect_lang_paras(e35_3, "vi")
    assert len(p35_3) == 3
    apply_slice_override(
        e35_3,
        "vi",
        p35_3,
        [("p", 0), ("p", 1), ("p", 2), ("lit", "Shigen...")],
    )
    mark_dirty("MG1_GEVMSG35.json")

    # 3h. MB1_MB5 idx=11 (ja: 13 turns, 11 paras; T08/T09 flute exchange omitted in JP variant)
    e5_11 = get_file("MB1_MB5.json")["entries"][11]
    p5_11 = collect_lang_paras(e5_11, "ja")
    assert len(p5_11) == 11
    apply_slice_override(
        e5_11,
        "ja",
        p5_11,
        [
            ("p", 0),
            ("p", 1),
            ("p", 2),
            ("p", 3),
            ("p", 4),
            ("p", 5),
            ("p", 6),
            ("p", 7),
            ("lit", "それから、この笛を\n王女様に渡してくれと預かってきました"),
            ("lit", "この笛を？\nわかった、後で渡しておこう"),
            ("p", 8),
            ("p", 9),
            ("p", 10),
        ],
    )
    mark_dirty("MB1_MB5.json")

    # 3i. MB1_MB141 idx=2 (vi shifted at T10..T19)
    e141_2 = get_file("MB1_MB141.json")["entries"][2]
    p141_2 = collect_lang_paras(e141_2, "vi")
    # Re-align T10..T19 accurately while keeping T00..T09 untouched
    apply_slice_override(
        e141_2,
        "vi",
        p141_2,
        [
            ("p", 0),              # T00 Holmes
            ("p", 1),              # T01 Katri
            ("p", 2),              # T02 Holmes
            ("p", 3),              # T03 Katri
            ("p", 4),              # T04 Holmes
            ("p", [5, 6, 7]),      # T05 Katri
            ("p", 8),              # T06 Zachariah
            ("p", 9),              # T07 Katri
            ("p", 10),             # T08 Zachariah
            ("p", 11),             # T09 Katri
            ("p", [12, 14]),       # T10 Zachariah: "!...! Chiếc vòng tay này...!" + "Vậy à... Thật may quá..."
            ("p", 13),             # T11 Katri: "Là sao vậy?"
            ("p", 16),             # T12 Zachariah: "Quý cô đây là Vương nữ Maria..."
            ("p", [15, 17]),       # T13 Katri/Holmes question: "Này, là như thế nào vậy!" + "Sao...?"
            ("p", [18, 19, 20, 21]),  # T14 Zachariah: 15 years ago story + apology (4 paras)
            ("p", [22, 23]),       # T15 Holmes: "Lão già lại bẻm mép rồi... + Katori cứ nghĩ..."
            ("p", 24),             # T16 Zachariah: "Không,cả Quốc vương và Vương phi đều vẫn còn tại thế."
            ("p", 25),             # T17 Holmes: "Lão già nói gì!?"
            ("p", [26, 27, 28, 29]),  # T18 Zachariah: secret dungeon details
            ("p", 30),             # T19 Holmes: final exclamation
        ],
    )
    mark_dirty("MB1_MB141.json")

    # 3j. MB1_MB2 idx=6 (vi shifted at T13..T17)
    e2_6 = get_file("MB1_MB2.json")["entries"][6]
    p2_6 = collect_lang_paras(e2_6, "vi")
    apply_slice_override(
        e2_6,
        "vi",
        p2_6,
        [
            ("p", 0),               # T00 Runan
            ("p", [1, 2]),          # T01 Julia
            ("p", 3),               # T02 Runan
            ("p", [4, 5]),          # T03 Julia
            ("p", 6),               # T04 Runan ('.........')
            ("p", [7, 8, 9]),       # T05 Julia
            ("p", 10),              # T06 Runan
            ("p", [11, 12]),        # T07 Julia
            ("p", 13),              # T08 Runan
            ("p", [14, 15, 16]),    # T09 Julia
            ("p", 17),              # T10 Runan
            ("p", 18),              # T11 Julia
            ("p", [19, 20, 21]),    # T12 Runan (includes sword school banter)
            ("p", [22, 23, 24, 25, 26, 27]),  # T13 Julia (half a year mercenary + story)
            ("p", 28),              # T14 Runan ("Đa tạ,nhưng tại sao?")
            ("p", [29, 30]),        # T15 Julia ("Hẳn Công tử sẽ quay về Lazeria?...")
            ("p", 31),              # T16 Runan ("Ta hiểu rồi. Vậy ta thuê cô làm lính đánh thuê")
            ("p", 32),              # T17 Julia ("Vâng. Chỉ cần cho ăn no...")
        ],
    )
    mark_dirty("MB1_MB2.json")

    # 3k. MG1_GEVMSG09 idx=0 (vi shifted Garo/Runan/Holmes T06..T11)
    e09_0 = get_file("MG1_GEVMSG09.json")["entries"][0]
    p09_0 = collect_lang_paras(e09_0, "vi")
    apply_slice_override(
        e09_0,
        "vi",
        p09_0,
        [
            ("p", 0),                          # T00 Runan
            ("p", 1),                          # T01 Eugen
            ("p", 2),                          # T02 Holmes
            ("p", 3),                          # T03 Runan
            ("p", [4, 5]),                     # T04 Holmes
            ("p", 6),                          # T05 Runan
            ("p", [7, 8, 9, 10, 11, 12, 13]),  # T06 Holmes (up through "Garo,xuống đây đi!")
            ("p", 14),                         # T07 Garo: "Hiểu rồi,thưa cậu trẻ..."
            ("p", 15),                         # T08 Holmes: "Đúng rồi,cứ giúp hắn một tay."
            ("p", 16),                         # T09 Runan: "Phiền ngươi nhé,Holmes... Và cả Garo nữa..."
            ("p", 17),                         # T10 Holmes: "Thôi đến giờ chia tay rồi,Runan..."
            ("p", 18),                         # T11 Runan: "Các ngươi cũng hãy bảo trọng nhé Holmes!"
        ],
    )
    mark_dirty("MG1_GEVMSG09.json")

    # 3l. MB1_MB60 idx=9 (vi shifted T05..T09)
    e60_9 = get_file("MB1_MB60.json")["entries"][9]
    p60_9 = collect_lang_paras(e60_9, "vi")
    apply_slice_override(
        e60_9,
        "vi",
        p60_9,
        [
            ("p", 0),            # T00 Claris
            ("p", 1),            # T01 Runan
            ("p", 2),            # T02 Eugen
            ("p", 3),            # T03 Claris
            ("p", 4),            # T04 Eugen
            ("p", [5, 6, 7]),    # T05 Claris
            ("p", 8),            # T06 Eugen: "Thế nào là tam thiên đại thiên thế giới?"
            ("p", [9, 10, 11, 12]),  # T07 Claris: explanation + ancient records of Black Rain
            ("p", [13, 14]),     # T08 Eugen: admiration + horror ("Thật là ghê gớm...")
            ("p", [15, 16]),     # T09 Claris: "Công tử Runan,hãy hiệp sức..."
        ],
    )
    mark_dirty("MB1_MB60.json")

    # 3m. MB1_MB48 idx=0 (vi shifted T02..T05): keep Runan/Theodora alternating cleanly
    e48_0 = get_file("MB1_MB48.json")["entries"][0]
    p48_0 = collect_lang_paras(e48_0, "vi")
    apply_slice_override(
        e48_0,
        "vi",
        p48_0,
        [
            ("p", 0),                       # T00 Theodora
            ("p", 1),                       # T01 Eugen
            ("p", [2, 3, 4, 5, 6, 7, 8, 9]),  # T02 Runan (+ parry banter up to "Mà Theodra,cô cần ta có việc gì?")
            ("p", 10),                      # T03 Theodora: "Công tử có thể trao lại thi hài của ngài Julius được chăng?..."
            ("p", 11),                      # T04 Runan: "Ra là vậy à... Được thôi.Ta sẽ giao thi hài cho cô..."
            ("p", 12),                      # T05 Theodora: "Vâng,xin cảm tạ ân đức của Công tử..."
        ],
    )
    mark_dirty("MB1_MB48.json")

    # 3n. MB1_MB102 idx=1 (vi: Katri T03 omitted in VN; realign T04..T06 to Holmes/Katri/Holmes)
    e102_1 = get_file("MB1_MB102.json")["entries"][1]
    p102_1 = collect_lang_paras(e102_1, "vi")
    assert len(p102_1) == 8
    apply_slice_override(
        e102_1,
        "vi",
        p102_1,
        [
            ("p", 0),            # T00 Holmes
            ("p", 1),            # T01 Katri
            ("p", 2),            # T02 Holmes
            ("lit", "Xin lỗi..."),  # T03 Katri ("Holmes!" / "ごめんなさい……")
            ("p", 3),            # T04 Holmes
            ("p", 4),            # T05 Katri ("Melhen,hải tặc Isura nhỉ.")
            ("p", [5, 6, 7]),    # T06 Holmes
        ],
    )
    mark_dirty("MB1_MB102.json")

    # 3o. MG1_GEVMSG30 idx=4 (vi: Meriel T02 ends with P3, Enteh T03 = "Meriel...")
    e30_4 = get_file("MG1_GEVMSG30.json")["entries"][4]
    p30_4 = collect_lang_paras(e30_4, "vi")
    assert len(p30_4) == 4
    apply_slice_override(
        e30_4,
        "vi",
        p30_4,
        [
            ("p", 0),
            ("p", 1),
            ("p", [2, 3]),
            ("lit", "Meriel..."),
        ],
    )
    mark_dirty("MG1_GEVMSG30.json")

    # 3p. MB1_MB71 idx=1 & idx=2 (JA & VI exact 1:1 speaker alignment)
    e71_1 = get_file("MB1_MB71.json")["entries"][1]
    p71_1_ja = collect_lang_paras(e71_1, "ja")
    p71_1_vi = collect_lang_paras(e71_1, "vi")
    assert len(p71_1_ja) == 20 and len(p71_1_vi) == 21
    apply_slice_override(
        e71_1,
        "ja",
        p71_1_ja,
        [
            ("p", 0), ("p", 1), ("p", 2), ("p", [3, 4]),
            ("p", 5), ("p", [6, 7]), ("p", 8), ("p", 9),
            ("p", [10, 11, 12]), ("p", 13), ("p", 14), ("p", 15),
            ("p", 16), ("p", 17), ("p", 18), ("p", 19),
            ("lit", "少し出過ぎた真似をしたか……"),
        ],
    )
    apply_slice_override(
        e71_1,
        "vi",
        p71_1_vi,
        [
            ("p", 0), ("p", 1), ("p", 2), ("p", [3, 4]),
            ("p", [5, 6]), ("p", 7), ("p", 8), ("p", 9),
            ("p", [10, 11, 12]), ("p", 13), ("p", [14, 15]), ("p", 16),
            ("p", 17), ("p", 18), ("p", 19), ("p", 20),
            ("lit", "Có lẽ ta đã hơi đường đột..."),
        ],
    )

    e71_2 = get_file("MB1_MB71.json")["entries"][2]
    p71_2_ja = collect_lang_paras(e71_2, "ja")
    p71_2_vi = collect_lang_paras(e71_2, "vi")
    assert len(p71_2_ja) == 11 and len(p71_2_vi) == 12
    apply_slice_override(
        e71_2,
        "ja",
        p71_2_ja,
        [
            ("p", 0), ("p", 1), ("p", 2), ("p", [3, 4]),
            ("p", 5), ("p", 6), ("p", 7), ("p", 8),
            ("p", 9), ("p", 10),
            ("lit", "少し出過ぎた真似をしたか……"),
        ],
    )
    apply_slice_override(
        e71_2,
        "vi",
        p71_2_vi,
        [
            ("p", 0), ("p", 1), ("p", 2), ("p", [3, 4]),
            ("p", [5, 6]), ("p", 7), ("p", 8), ("p", 9),
            ("p", 10), ("p", 11),
            ("lit", "Có lẽ ta đã hơi đường đột..."),
        ],
    )
    mark_dirty("MB1_MB71.json")

    # 3q. MB1_MB65 idx=2 & idx=3 (JA & VI exact 1:1 speaker alignment)
    e65_2 = get_file("MB1_MB65.json")["entries"][2]
    p65_2_ja = collect_lang_paras(e65_2, "ja")
    p65_2_vi = collect_lang_paras(e65_2, "vi")
    assert len(p65_2_ja) == 39 and len(p65_2_vi) == 47
    apply_slice_override(
        e65_2,
        "ja",
        p65_2_ja,
        [
            ("p", 0), ("p", 1), ("p", [2, 3]), ("p", [4, 5, 6]),
            ("p", 7), ("p", 8), ("p", 9), ("p", 10),
            ("p", 11), ("p", 12), ("p", 13), ("lit", "オイゲン！"),
            ("p", [14, 15, 16]), ("p", 17), ("p", 18), ("p", 19),
            ("p", 20), ("p", 21), ("p", 22), ("p", 23),
            ("p", 24), ("p", 25), ("p", 26), ("p", 27),
            ("p", 28), ("p", [29, 30]), ("lit", "サーシャ……"), ("p", 31),
            ("p", 32), ("p", 33), ("lit", "お母様……"), ("p", 34),
            ("p", 35), ("p", [36, 37]), ("p", 38),
        ],
    )
    apply_slice_override(
        e65_2,
        "vi",
        p65_2_vi,
        [
            ("p", 0), ("p", 1), ("p", [2, 3]), ("p", [4, 5, 6, 7, 8]),
            ("p", 9), ("p", 10), ("p", 11), ("p", 12),
            ("p", 13), ("p", 14), ("p", 15), ("lit", "Oigen!"),
            ("p", [16, 17, 18, 19]), ("p", 20), ("p", 21), ("p", 22),
            ("p", 23), ("p", 24), ("p", 25), ("p", [26, 27]),
            ("p", 28), ("p", 29), ("p", 30), ("p", 31),
            ("p", 32), ("p", [33, 34]), ("lit", "Sasha..."), ("p", 35),
            ("p", 36), ("p", [37, 38]), ("lit", "Mẫu thân..."), ("p", 39),
            ("p", [40, 41]), ("p", [42, 43, 44, 45]), ("p", 46),
        ],
    )

    e65_3 = get_file("MB1_MB65.json")["entries"][3]
    p65_3_ja = collect_lang_paras(e65_3, "ja")
    p65_3_vi = collect_lang_paras(e65_3, "vi")
    assert len(p65_3_ja) == 28 and len(p65_3_vi) == 32
    apply_slice_override(
        e65_3,
        "ja",
        p65_3_ja,
        [
            ("p", 0), ("p", 1), ("p", [2, 3]), ("p", [4, 5, 6]),
            ("p", 7), ("p", 8), ("p", 9), ("p", 10),
            ("p", 11), ("p", 12), ("p", 13), ("lit", "オイゲン！"),
            ("p", [14, 15, 16]), ("p", 17), ("p", 18), ("p", 19),
            ("p", 20), ("p", 21), ("p", 22), ("p", 23),
            ("p", 24), ("p", 25), ("p", 26), ("p", 27),
        ],
    )
    apply_slice_override(
        e65_3,
        "vi",
        p65_3_vi,
        [
            ("p", 0), ("p", 1), ("p", [2, 3]), ("p", [4, 5, 6, 7, 8]),
            ("p", 9), ("p", 10), ("p", 11), ("p", 12),
            ("p", 13), ("p", 14), ("p", 15), ("lit", "Oigen!"),
            ("p", [16, 17, 18, 19]), ("p", 20), ("p", 21), ("p", 22),
            ("p", 23), ("p", 24), ("p", 25), ("p", [26, 27]),
            ("p", 28), ("p", 29), ("p", 30), ("p", 31),
        ],
    )
    mark_dirty("MB1_MB65.json")

    # 4. Whole-entry missing translations
    # 4a. MG1_GMBGM.json (100 entries)
    bgm = get_file("MG1_GMBGM.json")
    for idx, entry in enumerate(bgm["entries"]):
        val = "Bản đồ mặc định" if idx == 0 else entry["text"]["en"].strip() or str(idx)
        entry["text"]["vi"] = val
        for t in entry.get("turns", []):
            t["text"]["vi"] = val
    mark_dirty("MG1_GMBGM.json")

    # 4b. MG1_GMCHAP01.json (20 chapter title entries)
    tales_vi = {
        "Runan": "Runan",
        "Theo": "Theo",
        "Cyril": "Cyril",
        "Sennet": "Sennet",
    }
    chap01 = get_file("MG1_GMCHAP01.json")
    for entry in chap01["entries"]:
        en_t = entry["text"]["en"].strip()
        m = re.match(r"^(Chapter (\d+)|Final Chapter) - (\w+)'s Tale$", en_t)
        if m:
            chap_part = "Chương cuối" if m.group(1) == "Final Chapter" else f"Chương {m.group(2)}"
            hero = tales_vi.get(m.group(3), m.group(3))
            vi_t = f"{chap_part} - Truyện của {hero}"
            entry["text"]["vi"] = vi_t
            for t in entry.get("turns", []):
                t["text"]["vi"] = vi_t
    mark_dirty("MG1_GMCHAP01.json")

    # 4c. MG1_GMGUIDE.json
    guide = get_file("MG1_GMGUIDE.json")
    for entry in guide["entries"]:
        if not entry["text"]["vi"].strip():
            vi_t = "Tổ chức lại đội hình bên kia?"
            entry["text"]["vi"] = vi_t
            for t in entry.get("turns", []):
                t["text"]["vi"] = vi_t
    mark_dirty("MG1_GMGUIDE.json")

    # 4d. MG1_GMPVP.json (entry[0])
    pvp = get_file("MG1_GMPVP.json")
    if not pvp["entries"][0]["text"]["vi"].strip():
        vi_t = "Vui lòng chọn một mục."
        pvp["entries"][0]["text"]["vi"] = vi_t
        for t in pvp["entries"][0].get("turns", []):
            t["text"]["vi"] = vi_t
        mark_dirty("MG1_GMPVP.json")

    # 4e. MB1_MB53.json (2 boss entries missing EN)
    mb53 = get_file("MB1_MB53.json")
    en_mb53 = [
        "Heh heh heh...\nOur long-cherished wish will soon be fulfilled.\nI won't let the likes of you get in our way!",
        "The awakening of our god Gerxel is near at hand...\nBefore that happens, I shall offer your souls\nas a sacrifice to Lord Gerxel!",
    ]
    for idx, en_t in enumerate(en_mb53):
        mb53["entries"][idx]["text"]["en"] = en_t
        for t in mb53["entries"][idx].get("turns", []):
            t["text"]["en"] = en_t
    mark_dirty("MB1_MB53.json")

    # 4f. MB1_MBSHOP00.json idx=89 (1 entry missing EN)
    shop00 = get_file("MB1_MBSHOP00.json")
    en_shop = "You don't seem experienced enough\nto handle this yet. Still want to buy it?"
    shop00["entries"][89]["text"]["en"] = en_shop
    for t in shop00["entries"][89].get("turns", []):
        t["text"]["en"] = en_shop
    mark_dirty("MB1_MBSHOP00.json")

    # 5. Save modified files (matching single-line JSON convention under files/) and refresh index.json
    for fname in sorted(modified_files):
        (FILES_DIR / fname).write_text(
            json.dumps(cache[fname], ensure_ascii=False),
            encoding="utf-8",
        )

    index_data = json.loads(INDEX_PATH.read_text("utf-8"))
    for item in index_data:
        fpath = FILES_DIR / item["file"]
        if not fpath.exists():
            continue
        fdata = cache.get(item["file"]) or json.loads(fpath.read_text("utf-8"))
        entries = [e for e in fdata.get("entries", []) if not e.get("isMetadata")]
        item["hasEn"] = any(e["text"].get("en", "").strip() for e in entries)
        item["hasJa"] = any(e["text"].get("ja", "").strip() for e in entries)
        item["hasVi"] = any(e["text"].get("vi", "").strip() for e in entries)

    INDEX_PATH.write_text(
        json.dumps(index_data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Updated {len(modified_files)} dialogue files and refreshed index.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
