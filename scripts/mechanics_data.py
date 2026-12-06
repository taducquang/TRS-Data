"""Tri-lingual ROM-verified game mechanics builder for static/data/mechanics.json."""

from __future__ import annotations

from typing import Any


def _tr(en: str, ja: str, vi: str) -> dict[str, str]:
    return {"en": en, "ja": ja, "vi": vi}


def build_mechanics_data(
    characters: list[dict[str, Any]],
    items: list[dict[str, Any]],
    skills: list[dict[str, Any]],
    terrains: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build static/data/mechanics.json from verified ROM datasets."""
    char_by_id = {int(c["id"]): c for c in characters}
    item_by_id = {int(it["id"]): it for it in items}
    skill_by_id = {int(sk["id"]): sk for sk in skills}

    # Collect Awareness (#7) innate & conditional learners dynamically from characters.json
    awareness_playable: list[int] = []
    awareness_bosses: list[int] = []
    for ch in characters:
        cid = int(ch["id"])
        has_innate = 7 in (ch.get("innateSkillIds") or [])
        has_cond = any(int(cs.get("skillId", -1)) == 7 for cs in (ch.get("conditionalSkills") or []))
        has_promo = any(int(ps.get("skillId", -1)) == 7 for ps in (ch.get("promotionSkills") or []))
        if has_innate or has_cond or has_promo:
            if ch.get("role") == "playable":
                awareness_playable.append(cid)
            else:
                awareness_bosses.append(cid)
    awareness_all = sorted(set(awareness_playable + awareness_bosses))

    stats: list[dict[str, Any]] = [
        {
            "key": "hp",
            "label": _tr("HP (Hit Points)", "HP（ヒットポイント）", "HP (Sinh lực)"),
            "cap": _tr("60", "60", "60"),
            "summary": _tr(
                "Total vitality before a unit falls. Playable units and enemy classes both hard-cap at 60 HP.",
                "ユニットの生命力。味方・敵ともに上限は60。",
                "Lượng máu của đơn vị. Giới hạn tối đa là 60.",
            ),
            "details": _tr(
                "Class base HP plus personal growths scale up to the universal 60 cap. Missing HP directly boosts the Life or Death critical bonus, and fallen allies can only be revived via the Morse Tower 6F shrine with *Dakruon.",
                "クラス基礎HP＋個人成長で最大60まで上昇。減少HPは「死生の技」の必殺補正に直結し、ロストした味方は☆ダクリュオン所持でモースの塔6F祭壇から最大3名蘇生可能。",
                "Tăng từ chỉ số nền lớp nhân vật tới trần 60. Lượng HP đã mất tăng trực tiếp tỷ lệ chí mạng cho kỹ năng Tử Sinh; đồng minh tử trận chỉ hồi sinh được tại Tháp Morse tầng 6 khi mang ☆Dagruon.",
            ),
        },
        {
            "key": "str",
            "label": _tr("STR (Strength)", "力（ちから）", "STR (Sức mạnh)"),
            "cap": _tr("Class Cap (15–25)", "クラス上限（15〜25）", "Theo lớp (15–25)"),
            "summary": _tr(
                "Adds directly to physical weapon Might. Does NOT reduce Weapon Weight.",
                "物理武器の威力に加算。武器の重さ軽減には影響しない。",
                "Cộng trực tiếp vào Sức công vũ khí vật lý. Không giúp giảm độ nặng vũ khí.",
            ),
            "details": _tr(
                "Physical Attack equals STR + Weapon Might (with Effective Might multiplied ×3). Unlike later Fire Emblem titles, TearRing Saga has no Constitution or Strength weight mitigation — heavy weapons always subtract their full Weight from Agility.",
                "物理攻撃力は「力＋武器威力（特効時は武器威力×3）」。体格や力による重さ相殺は存在しないため、重い武器ほど攻速（AS）がそのまま低下する。",
                "Tấn công vật lý bằng STR + Công vũ khí (nhân 3 Công vũ khí khi Khắc hệ). Khác với các bản Fire Emblem sau này, TRS không dùng STR để gánh độ nặng — toàn bộ Trọng lượng vũ khí bị trừ thẳng vào Nhanh nhẹn.",
            ),
        },
        {
            "key": "mag",
            "label": _tr("MAG (Magic)", "魔力（まりょく）", "MAG (Ma lực)"),
            "cap": _tr("Class Cap (15–25; higher on bosses)", "クラス上限（15〜25・一部ボス例外）", "Theo lớp (15–25; trùm cao hơn)"),
            "summary": _tr(
                "Dual-purpose stat: governs BOTH Magic Attack power AND Magic Defense (Resistance).",
                "魔法攻撃力と魔法防御力（魔防）の両方を兼ねる重要能力値。",
                "Chỉ số kép: quyết định CẢ Sát thương Phép lẫn Kháng Phép.",
            ),
            "details": _tr(
                "TearRing Saga has no separate Resistance stat. Incoming spells compare Attacker (MAG + Tome Might) against Defender (MAG + Terrain Def). High-MAG sages resist enemy siege magic naturally, while low-MAG armor units rely on Magic Shields or *Enarmor.",
                "独立した「魔防」ステータスが存在せず、魔法被ダメは「敵（魔力＋魔法威力） − 自（魔力＋地形防御）」で算出。魔力の高い賢者は魔法壁としても機能する。",
                "TRS không có chỉ số Kháng Phép riêng. Phép thuật so sánh (MAG + Công phép) của người đánh với (MAG + Phòng thủ địa hình) của mục tiêu, vì vậy pháp sư có MAG cao cũng tự kháng phép rất tốt.",
            ),
        },
        {
            "key": "skl",
            "label": _tr("SKL (Skill)", "技（わざ）", "SKL (Kỹ năng)"),
            "cap": _tr("Class Cap (15–25; higher on bosses)", "クラス上限（15〜25・一部ボス例外）", "Theo lớp (15–25; trùm cao hơn)"),
            "summary": _tr(
                "Drives Hit (+3% per point), Critical (+1% per point), and Saint combat skill procs.",
                "命中率（+3%）・必殺率（+1%）・聖星系スキルの発動率を決定。",
                "Quyết định Chính xác (+3%/điểm), Chí mạng (+1%/điểm) và tỷ lệ kích hoạt kỹ năng.",
            ),
            "details": _tr(
                "Skill is dramatically stronger for accuracy than in most SRPGs: each point adds +3% Hit and +1% Crit (not SKL/2). Saint, Blazing Wind, Geomancy, and Rising Dragon proc rates scale at max(0, Attacker SKL − Defender SKL) + 3%.",
                "1ポイントにつき命中+3%、必殺+1%（半減なし）を加算する最重要命中ステータス。聖星・烈風・風水・昇竜などの発動率「max(0, 攻撃側技 − 防御側技) + 3%」も技差で決まる。",
                "Mỗi điểm SKL cộng tới +3% Chính xác và +1% Chí mạng (không bị chia đôi). Các kỹ năng Thánh Tinh, Liệt Phong, Phong Thủy và Thăng Long cũng kích hoạt theo mức max(0, SKL đánh − SKL thủ) + 3%.",
            ),
        },
        {
            "key": "agi",
            "label": _tr("AGI (Agility)", "速さ（はやさ）", "AGI (Nhanh nhẹn)"),
            "cap": _tr("Class Cap (15–25; higher on bosses)", "クラス上限（15〜25・一部ボス例外）", "Theo lớp (15–25; trùm cao hơn)"),
            "summary": _tr(
                "Sets Avoid (AGI × 2) and Attack Speed (AS = AGI − Weight) for double attacks.",
                "回避率（速さ×2）と追撃判定用の攻速（AS＝速さ−重さ）を決定。",
                "Quyết định Né tránh (AGI × 2) và Tốc độ Đánh (AS = AGI − Nặng) để đánh đôi.",
            ),
            "details": _tr(
                "Each point of Agility adds +2% Avoid. For follow-up attacks, Attack Speed is AS = AGI − Weapon Weight, and doubling triggers at an AS advantage of 5 or more. Positive AS also powers Continue's proc rate and Steal checks.",
                "回避基礎値に「速さ×2」を加算。追撃は「攻速＝速さ−武器の重さ」の差が5以上で発生し、「連続」発動率（AS%）や「疾風」先制反撃条件、盗む判定にも関わる。",
                "Mỗi điểm AGI tăng +2% Né tránh. Tốc độ Đánh (AS = AGI − Độ nặng) cần hơn đối thủ từ 5 trở lên mới đánh đôi; đồng thời AS quyết định tỷ lệ Liên Tiếp, kích hoạt Tật Phong và điều kiện Ăn Trộm.",
            ),
        },
        {
            "key": "luk",
            "label": _tr("LUK (Luck)", "幸運（こううん）", "LUK (May mắn)"),
            "cap": _tr("30", "30", "30"),
            "summary": _tr(
                "Adds +1% Avoid and +1% Critical Evasion per point, and lowers Devil weapon backfire.",
                "回避・必殺回避を各+1%上昇させ、デビル系武器の自傷率を下げる。",
                "Tăng +1% Né tránh, +1% Né chí mạng và giảm tỷ lệ tự sát của vũ khí Quỷ.",
            ),
            "details": _tr(
                "Hard-caps at 30 across all playable classes. Every point counters enemy Hit (+1% Avoid) and enemy Crit (+1% Critical Evasion) 1-for-1, while Devil backfire chance drops by 1% per point down from 31 − LUK.",
                "全クラス共通で上限30。1ポイントごとに回避+1%・必殺回避+1%を付与し、デビル系武器の呪い発動率「max(0, 31 − 幸運)%」を軽減する。",
                "Giới hạn chung là 30 ở mọi lớp nhân vật. Mỗi điểm tăng 1% Né tránh và 1% Né chí mạng, đồng thời giảm xác suất phản damage của vũ khí Quỷ theo công thức max(0, 31 − LUK)%.",
            ),
        },
        {
            "key": "def",
            "label": _tr("DEF (Defense)", "守備（しゅび）", "DEF (Phòng thủ)"),
            "cap": _tr("Class Cap (15–25; higher on bosses)", "クラス上限（15〜25・一部ボス例外）", "Theo lớp (15–25; trùm cao hơn)"),
            "summary": _tr(
                "Reduces incoming physical attack power alongside Terrain Defense bonus.",
                "地形防御と合算して物理ダメージを軽減する防御力。",
                "Cộng với Phòng thủ địa hình để trừ thẳng sát thương vật lý.",
            ),
            "details": _tr(
                "Physical Defense = DEF + Terrain Defense. Critical hits double Attack Power before subtracting DEF, meaning high-DEF units remain vulnerable to strong critical hits or Geomancy procs that ignore defense completely.",
                "物理防御＝「守備＋地形防御」。必殺時は「攻撃力×2 − 防御」で計算されるため高守備でも貫通されやすく、また「風水」発動時は防御を完全無視される。",
                "Phòng thủ vật lý = DEF + Phòng thủ địa hình. Đòn chí mạng nhân đôi Sức công trước khi trừ DEF nên giáp dày vẫn có thể bị xuyên thủng, còn kỹ năng Phong Thủy thì bỏ qua toàn bộ DEF.",
            ),
        },
        {
            "key": "wlv",
            "label": _tr("WLV (Weapon Level)", "武器Lv（熟練度）", "WLV (Cấp vũ khí)"),
            "cap": _tr("Class Cap (15–25; max 30)", "クラス上限（15〜25・最大30）", "Theo lớp (15–25; tối đa 30)"),
            "summary": _tr(
                "Determines which weapons, tomes, and staves a unit is skilled enough to equip.",
                "装備可能な武器・魔法・杖のランク制限を決定する。",
                "Quyết định ngưỡng vũ khí, phép thuật và trượng mà đơn vị có thể trang bị.",
            ),
            "details": _tr(
                "A unit can use class-allowed gear whenever Unit WLV ≥ Weapon WLV. Unlike Hit or Crit stats, WLV gives no direct combat bonus, though WLV Plus items permanently unlock higher-rank gear and rare ★ star-rank weapons are character-locked.",
                "装備条件は「ユニット武器Lv ≧ 武器の必要Lv」。命中や必殺への直接補正はないが、熟練度の薬で底上げでき、高ランク武器や☆専用武器（キャラ専用ロックあり）の運用に直結する。",
                "Trang bị được vũ khí phù hợp lớp nếu WLV đơn vị ≥ WLV vũ khí. Chỉ số này không cộng trực tiếp vào Chính xác hay Chí mạng, nhưng rất quan trọng để cầm vũ khí mạnh hoặc dùng bình tăng WLV.",
            ),
        },
        {
            "key": "mov",
            "label": _tr("MOV (Movement)", "移動力（いどうりょく）", "MOV (Di chuyển)"),
            "cap": _tr("12", "12", "12"),
            "summary": _tr(
                "Tiles a unit can traverse per turn (4–8 base by class, hard cap 12).",
                "1ターンに移動できるマス数（クラス基礎4〜8、最大上限12）。",
                "Số ô tối đa đi được mỗi lượt (nền 4–8 theo lớp, trần 12).",
            ),
            "details": _tr(
                "Class promotion and ultra-rare MOV Plus vials (such as Morse Tower chest drops) can push Movement up to 12. Mounted units drop MOV when dismounting indoors, while Cavalry, Fliers, and Re-move holders can spend remaining movement after acting.",
                "クラスチェンジや希少アイテム「移動力プラス」で上限12まで上昇。屋内マップで下馬すると移動力が低下し、騎兵・飛行系および「再移動」持ちは行動後に残余移動力を使える。",
                "Có thể tăng tối đa tới 12 nhờ thăng cấp hoặc bình tăng MOV siêu hiếm ở Tháp Morse. Kỵ binh và đơn vị bay bị giảm MOV khi xuống ngựa trong nhà; kỵ/bay và kỹ năng Tái Di Chuyển dùng tiếp số bước dư sau khi hành động.",
            ),
        },
    ]

    formulas: list[dict[str, Any]] = [
        {
            "id": "attack_speed",
            "category": "speed",
            "title": _tr(
                "Attack Speed (AS) & Double-Attack Threshold",
                "攻速（AS）と追撃発生条件",
                "Tốc độ Đánh (AS) & Ngưỡng Đánh Đôi",
            ),
            "equation": _tr(
                "AS = AGI − Weapon Weight  |  Follow-up Attack if (Attacker AS − Defender AS) ≥ 5",
                "攻速(AS) ＝ 速さ − 武器の重さ  ｜  追撃条件：(攻撃側AS − 防御側AS) ≧ 5",
                "AS = AGI − Độ nặng Vũ khí  |  Đánh đôi khi (AS Công − AS Thủ) ≥ 5",
            ),
            "explanation": _tr(
                "Strength never offsets Weapon Weight in TearRing Saga, so heavy axes, lances, and siege tomes lower AS by their entire weight (even below 0). Doubling requires an AS lead of at least 5. Brave effects (×2) and Gatling Bow (×4) multiply strikes within each attack round.",
                "力による重さ軽減はなく、武器の重さがそのまま速さから引かれる（マイナス値あり）。追撃は攻速差5以上で発生し、連続攻撃武器（2回）やガトリングボウ（4回）は各手番の攻撃回数を倍増させる。",
                "TRS không dùng STR để giảm độ nặng, toàn bộ trọng lượng vũ khí trừ thẳng vào AGI (có thể âm). Cần hơn ít nhất 5 AS mới đánh đôi. Vũ khí đánh liên hoàn (×2) và Gatling Bow (×4) nhân số đòn trong mỗi lượt ra chiêu.",
            ),
            "notes": _tr(
                "Note: Avoid uses base AGI × 2 directly, while AS = AGI − Weight governs doubling, Continue%, and Gale counter priority.",
                "補足：回避には「速さ×2」が直接使われ、AS＝速さ−重さは追撃・連続・疾風の判定に使われる。",
                "Lưu ý: Né tránh tính theo AGI × 2 trực tiếp, còn AS = AGI − Nặng quyết định đánh đôi, tỷ lệ Liên Tiếp và Tật Phong.",
            ),
        },
        {
            "id": "physical_damage",
            "category": "offense",
            "title": _tr(
                "Physical Attack, Defense & Effective Damage",
                "物理攻撃・物理防御・特効倍率",
                "Sát thương Vật lý, Phòng thủ & Khắc hệ",
            ),
            "equation": _tr(
                "Attack = STR + Weapon Might (×3 if Effective)  |  Defense = DEF + Terrain Def  |  Damage = max(0, Attack − Defense)",
                "攻撃力 ＝ 力 ＋ 武器威力（特効時×3）  ｜  防御 ＝ 守備 ＋ 地形防御  ｜  ダメージ ＝ max(0, 攻撃力 − 防御)",
                "Công = STR + Công Vũ khí (×3 nếu Khắc hệ)  |  Thủ = DEF + Thủ Địa hình  |  Sát thương = max(0, Công − Thủ)",
            ),
            "explanation": _tr(
                "Effective weapons (Bows vs Fliers, Horsekillers, Hammers, Dragon-slayers, Anti-Monster weapons) triple Weapon Might only (Might × 3, not total Attack). *Goddess Shield and *Dragon Skin negate effective bonuses. There is NO Sword/Lance/Axe Weapon Triangle.",
                "特効武器や飛行への弓は「武器の威力のみを3倍」する（総攻撃力3倍ではない）。☆めがみのたて・☆聖竜のウロコは特効を無効化。剣・槍・斧の三すくみ補正は一切存在しない。",
                "Vũ khí khắc hệ (Cung bắn quân bay, diệt kỵ/giáp/rồng/quái) nhân 3 phần Công của Vũ khí trước khi cộng STR. ☆Khiên Iote và ☆Vảy Thánh long vô hiệu khắc hệ. Game KHÔNG có tam giác khắc chế Kiếm–Giáo–Rìu.",
            ),
            "notes": _tr(
                "Final damage is halved by *Enarmor status and reduced by 20 when Big Shield triggers.",
                "補足：☆まもりの杖状態では最終ダメージが半減し、大盾発動時は物理ダメージを20軽減する。",
                "Lưu ý: Bùa ☆Gia hộ giảm một nửa sát thương cuối, còn Đại Thuẫn trừ thẳng 20 sát thương vật lý khi kích hoạt.",
            ),
        },
        {
            "id": "magical_damage",
            "category": "offense",
            "title": _tr(
                "Magic Attack & Shared MAG Defense",
                "魔法攻撃と魔力による魔法防御",
                "Sát thương Phép & Kháng Phép bằng MAG",
            ),
            "equation": _tr(
                "Magic Attack = MAG + Tome Might (×3 if Effective)  |  Magic Defense = MAG + Terrain Def  |  Damage = max(0, Magic Attack − Magic Defense)",
                "魔法攻撃 ＝ 魔力 ＋ 魔法威力（特効時×3）  ｜  魔法防御 ＝ 魔力 ＋ 地形防御  ｜  ダメージ ＝ max(0, 魔法攻撃 − 魔法防御)",
                "Công Phép = MAG + Công Sách phép (×3 nếu Khắc hệ)  |  Thủ Phép = MAG + Thủ Địa hình  |  Sát thương = max(0, Công Phép − Thủ Phép)",
            ),
            "explanation": _tr(
                "Because MAG acts as both Magic Attack and Resistance, physical bruisers with 0–3 MAG take nearly full tome might, while Priests, Sages, and Saints take minimal magic damage. Elemental magic has no weapon triangle advantage either.",
                "魔力が攻撃と防御を兼ねるため、魔力の低い重装兵や戦士は大ダメージを受けやすい一方、司祭や賢者は魔法を大幅に軽減できる。火・雷・風・光・闇の魔法間にも三すくみはない。",
                "Vì MAG kiêm luôn Kháng Phép, các lớp giáp nặng hoặc chiến binh có MAG thấp rất sợ phép thuật, trong khi Pháp sư và Tu sĩ tự kháng phép cực tốt. Các hệ phép Lửa–Sét–Gió–Ánh sáng–Hắc ám cũng không có tam giác khắc chế.",
            ),
        },
        {
            "id": "hit_avoid",
            "category": "accuracy",
            "title": _tr(
                "Hit, Avoid & Single-RN True Probability",
                "命中・回避計算式と1RN判定",
                "Chính xác, Né tránh & Xác suất Thật 1RN",
            ),
            "equation": _tr(
                "Hit = SKL × 3 + Weapon Hit + Supports + Charisma + Terrain/Kill-Book Bonuses  |  Avoid = AGI × 2 + LUK + Terrain Avoid + Supports + Charisma + Bonuses  |  Display Hit = clamp(clamp(Hit, 0, 200) − clamp(Avoid, 0, 200), 0, 100)",
                "命中 ＝ 技×3 ＋ 武器命中 ＋ 支援 ＋ カリスマ ＋ 地形/熟練補正  ｜  回避 ＝ 速さ×2 ＋ 幸運 ＋ 地形回避 ＋ 支援 ＋ カリスマ ＋ 補正  ｜  表示命中 ＝ clamp(Hit[0..200] − Avoid[0..200], 0, 100)",
                "Chính xác = SKL × 3 + Chính xác Vũ khí + Hỗ trợ + Uy quyền + Bù kỹ năng  |  Né = AGI × 2 + LUK + Né Địa hình + Hỗ trợ + Uy quyền + Bù  |  Hiển thị = clamp(Hit[0..200] − Né[0..200], 0, 100)",
            ),
            "explanation": _tr(
                "TearRing Saga uses a single 0–99 random roll (1RN): a displayed 70% Hit lands exactly 70% of the time, and a displayed 95% still misses 5% of the time (unlike GBA 2RN averages). Every point of SKL swings Hit by +3%, making Skill far more impactful than weapon weight on accuracy.",
                "乱数判定は2RNではなく純粋な1RN（0〜99の1回判定）。表示命中95%は文字通り5%で外れ、表示20%はそのまま20%で当たる。技×3の命中上昇が非常に大きいため、技の高いユニットは安定性が桁違い。",
                "Game dùng hệ 1RN (tung 1 số ngẫu nhiên 0–99 duy nhất): tỷ lệ hiển thị 95% vẫn có đúng 5% trượt, 20% vẫn trúng đúng 20%, không làm mượt kiểu 2RN. Nhờ SKL × 3 nên chỉ số Kỹ năng kéo Chính xác cực mạnh.",
            ),
        },
        {
            "id": "crit_rate",
            "category": "crit",
            "title": _tr(
                "Critical Rate, Critical Evasion & 50-Kill Star Weapons",
                "必殺率・必殺回避と★武器（50撃破）",
                "Tỷ lệ Chí mạng, Né Chí mạng & Vũ khí Sao (50 Kill)",
            ),
            "equation": _tr(
                "Crit = SKL + Weapon Crit + Kill Star Bonus + Supports + Charisma + Life or Death  |  Crit Eva = LUK + Supports + Charisma  |  Kill Star Bonus = clamp(Kills − 50, 0, 50)% (from 51+ kills)",
                "必殺 ＝ 技 ＋ 武器必殺 ＋ ★撃破補正 ＋ 支援 ＋ カリスマ ＋ 死生の技  ｜  必殺回避 ＝ 幸運 ＋ 支援 ＋ カリスマ  ｜  ★撃破補正 ＝ clamp(撃破数 − 50, 0, 50)%（51体目から加算）",
                "Chí mạng = SKL + Chí mạng Vũ khí + Thưởng Sao + Hỗ trợ + Uy quyền + Tử Sinh  |  Né CM = LUK + Hỗ trợ + Uy quyền  |  Thưởng Sao = clamp(Số Kill − 50, 0, 50)% (từ mạng thứ 51)",
            ),
            "explanation": _tr(
                "Skill adds +1% Crit per point (not SKL/2), directly countered 1-for-1 by defender Luck. Swords, Lances, Axes, and Bows that reach 51 kills gain a Star (★) and add +1% Crit for every kill past 50 (capping at +50% Crit at 100 kills). Awareness, *Goddess Shield, and *Dragon Skin block all criticals.",
                "技1あたり必殺+1%（半減なし）を加算し、敵の幸運1あたり1%打ち消される。剣・槍・斧・弓は撃破51体目で★が付き、50超過分1体ごとに必殺+1%（100体で最大+50%）。「見切り」「☆めがみのたて」「☆聖竜のウロコ」は必殺を完全無効化。",
                "Mỗi điểm SKL cho trọn +1% Chí mạng, bị triệt tiêu 1-1 bởi LUK của mục tiêu. Vũ khí vật lý (Kiếm, Giáo, Rìu, Cung) khi đạt mạng thứ 51 sẽ lên Sao (★), cộng +1% Chí mạng cho mỗi mạng vượt mốc 50 (tối đa +50% ở mốc 100 mạng). Nhìn Thấu, ☆Khiên Iote và ☆Vảy Thánh long chặn hoàn toàn chí mạng.",
            ),
        },
        {
            "id": "crit_damage",
            "category": "crit",
            "title": _tr(
                "Critical Hit Damage Formula (2× Attack Power)",
                "必殺ダメージ計算式（攻撃力2倍）",
                "Công thức Sát thương Chí mạng (×2 Tổng Công)",
            ),
            "equation": _tr(
                "Critical Damage = max(0, (Attack Power × 2) − Defense)",
                "必殺ダメージ ＝ max(0, (攻撃力 × 2) − 防御力)",
                "Sát thương Chí mạng = max(0, (Tổng Sức Công × 2) − Phòng thủ)",
            ),
            "explanation": _tr(
                "CRITICAL RULE: TearRing Saga doubles your TOTAL Attack Power before subtracting Defense — NOT final net damage! Even if a normal strike deals 0 damage against a heavily armored knight, a critical hit doubles Attack Power and frequently punches through.",
                "超重要仕様：TRSの必殺は「最終ダメージ2倍」ではなく「（攻撃力×2）− 防御力」。通常攻撃が通らない高守備相手でも、攻撃力自体が倍加するため一撃で装甲を貫通できる。（昇竜発動時は攻撃力×3 − 防御）",
                "QUY TẮC QUAN TRỌNG: Chí mạng trong TRS nhân đôi TỔNG SỨC CÔNG trước khi trừ Phòng thủ — KHÔNG phải nhân đôi sát thương cuối! Nhờ vậy ngay cả đòn thường đánh 0 máu lên giáp sắt vẫn có thể xuyên thủng khi nổ chí mạng. (Thăng Long nhân 3 Tổng Công.)",
            ),
        },
        {
            "id": "supports_auras",
            "category": "accuracy",
            "title": _tr(
                "3-Tile Support Bonds, Charisma & Mug Aura",
                "3マス以内の支援効果・カリスマ・すりとる",
                "Hỗ trợ 3 ô, Hào quang Uy quyền & Cướp bóc",
            ),
            "equation": _tr(
                "Within 3 Manhattan tiles: Directional Support (+3% to +15%) + Charisma (+5%) + Lan's Mirror (+5%) − Mug (−50% Hit & Avoid)",
                "距離3マス以内：支援(+3〜+15%) ＋ カリスマ(+5%) ＋ ランのてかがみ(+5%) − すりとる(命中・回避 −50%)",
                "Trong phạm vi 3 ô: Hỗ trợ (+3% đến +15%) + Uy quyền (+5%) + Kính của Lan (+5%) − Cướp bóc (−50% Chính xác & Né)",
            ),
            "explanation": _tr(
                "Supports in TearRing Saga are directional (unit A receiving +10% from unit B does not guarantee B receives the same from A) and stack with Charisma (+5% to Hit/Avoid/Crit/CritEva) and Lan's Mirror (+5%). Warning: an ally carrying Mug lowers Hit and Avoid of every friendly unit within 3 tiles by 50%.",
                "支援効果は一方向設定が多く（片思いや主従関係で数値が非対称）、範囲3マス以内で機能する。「カリスマ」と「ランのてかがみ」は各+5%を加算し重複可。ただし「すりとる」持ちは周囲3マスの味方の命中・回避を50%下げる強烈なデメリットがある。",
                "Hỗ trợ trong TRS mang tính một chiều theo cốt truyện (A nhận +10% từ B không đồng nghĩa B nhận giống vậy từ A), kích hoạt trong 3 ô và cộng dồn với Uy quyền (+5%) lẫn Kính của Lan (+5%). Cảnh báo: Cướp bóc (Maerchen) làm giảm 50% Chính xác và Né tránh của mọi đồng minh đứng cách trong 3 ô!",
            ),
        },
        {
            "id": "combat_skill_procs",
            "category": "offense",
            "title": _tr(
                "Saint, Continue, Big Shield & Life or Death Rates",
                "戦闘スキル発動率（聖星・連続・大盾・死生の技）",
                "Tỷ lệ Kích hoạt Kỹ năng Chiến đấu",
            ),
            "equation": _tr(
                "Saint / Wind / Geomancy / Rising Dragon = max(0, Atk SKL − Def SKL) + 3%  |  Continue = max(0, AS)%  |  Big Shield = Unit Level% (−20 physical dmg)  |  Life or Death = floor(100 × (MaxHP − HP) / MaxHP)% Crit",
                "聖星・烈風・風水・昇竜 ＝ max(0, 自技 − 敵技) + 3%  ｜  連続 ＝ max(0, 攻速)%  ｜  大盾 ＝ Lv%（物理−20）  ｜  死生の技 ＝ floor(100×(最大HP−現在HP)/最大HP)%必殺加算",
                "Thánh Tinh / Liệt Phong / Phong Thủy / Thăng Long = max(0, SKL đánh − SKL thủ) + 3%  |  Liên Tiếp = max(0, AS)%  |  Đại Thuẫn = Level% (−20 sát thương vật lý)  |  Tử Sinh = floor(100 × (MaxHP − HP) / MaxHP)% Chí mạng",
            ),
            "explanation": _tr(
                "All six offensive proc skills use the attacker-minus-defender Skill difference plus 3%. Dragon Saint unleashes a 5-hit burst, Rising Dragon deals 3× Attack − Defense (and ignores half-terrain limits), Earth Saint strips Terrain Avoid & guarantees Crit, and Heaven Saint heals for damage dealt. Awareness suppresses all enemy offensive procs.",
                "6種の攻撃系スキルはすべて「(自技 − 敵技) + 3%」で発動。竜の聖星は5連撃、昇竜は攻撃力3倍、地の聖星は地形回避無視＆確定必殺、天の聖星は与ダメ吸収。ただし敵が「見切り」を持つ場合は発動自体が封じられる。",
                "Tất cả 6 kỹ năng tấn công đều dùng công thức chênh lệch SKL + 3%. Long Thánh Tinh đánh 5 đòn liên tiếp, Thăng Long nhân 3 sức công, Địa Thánh Tinh bỏ qua né địa hình và chắc chắn chí mạng, Thiên Thánh Tinh hút máu bằng sát thương gây ra. Kỹ năng Nhìn Thấu sẽ khóa toàn bộ các hiệu ứng này.",
            ),
        },
        {
            "id": "level_caps",
            "category": "progression",
            "title": _tr(
                "Level Caps (20 / 30 / 40) & Promotion",
                "レベル上限（20/30/40）とクラスチェンジの仕様",
                "Giới hạn Cấp (20 / 30 / 40) & Cơ chế Thăng cấp",
            ),
            "equation": _tr(
                "Base Cap = 20  |  After Promotion (Lv ≥ 10) = min(40, Promo Lv + 20)  |  Occult Book = +10 Cap (max 40)",
                "初期上限 ＝ 20  ｜  CC後（Lv10〜）＝ min(40, CC時Lv + 20)  ｜  スーパープルフ ＝ 上限+10（最大40）",
                "Trần gốc = 20  |  Sau Thăng cấp (từ Lv 10) = min(40, Lv lúc thăng + 20)  |  Pháp Hoa kinh = +10 trần (tối đa 40)",
            ),
            "explanation": _tr(
                "Promotion NEVER resets Level back to 1! Instead, your unit stays at their current level, gains class promotion bonuses immediately, and raises their Level Cap by +20 from their current level (so promoting at Lv 15 sets cap to 35; promoting at Lv 20 reaches the hard cap of 40). An Occult Book raises the cap by +10 (max 40).",
                "TRSのクラスチェンジはレベル1に戻らない。現在LvとEXPを維持したままクラス補正を得て、レベル上限が「CC時Lv＋20（最大40）」になる。よってLv20でCCすれば上限40に到達し、早熟CCしたキャラも「スーパープルフ」で上限を+10（最大40まで）拡張できる。",
                "Thăng cấp trong TRS KHÔNG đặt lại cấp về 1! Nhân vật giữ nguyên cấp hiện tại, nhận ngay chỉ số thăng hạng và được cộng thêm 20 vào trần cấp tính từ cấp lúc thăng (ví dụ thăng ở Lv 15 thì trần thành 35; thăng ở Lv 20 chạm trần tối đa 40). Pháp Hoa kinh (Occult Book) cộng thêm 10 trần cấp (tối đa 40).",
            ),
        },
        {
            "id": "exp_formula",
            "category": "progression",
            "title": _tr(
                "Combat EXP Gain & Elite Multiplier",
                "戦闘経験値計算式と「エリート」",
                "Công thức Kinh nghiệm (EXP) & Tinh Anh",
            ),
            "equation": _tr(
                "Hit = clamp(10 + 2×ΔLv, 3, 30)  |  Kill = max(10, 30 + clamp(3×ΔLv, −20, 45) + 25 if Boss)  |  Miss = 1  |  ×2 if Elite",
                "命中 ＝ clamp(10 + 2×Lv差, 3, 30)  ｜  撃破 ＝ max(10, 30 + clamp(3×Lv差, −20, 45) + ボス25)  ｜  空振り ＝ 1  ｜  エリート時×2",
                "Đánh trúng = clamp(10 + 2×ΔLv, 3, 30)  |  Hạ gục = max(10, 30 + clamp(3×ΔLv, −20, 45) + 25 nếu Trùm)  |  Trượt = 1  |  ×2 nếu Tinh Anh",
            ),
            "explanation": _tr(
                "ΔLv is (Opponent Level − Unit Level). Defeating a named boss adds a flat +25 EXP bonus before multipliers. Units with the Elite skill double all combat EXP gained, making Arena/training maps drastically faster.",
                "Lv差は「敵Lv − 自Lv」。ボス撃破時には基礎値へ一律+25が加算される。「エリート」所持時は全戦闘EXPが2倍になるため、闘技場や遭遇戦での育成効率が跳ね上がる。",
                "ΔLv là (Cấp đối thủ − Cấp bản thân). Hạ gục trùm được cộng thêm cố định 25 EXP trước khi nhân hệ số. Đơn vị có kỹ năng Tinh Anh được nhân đôi toàn bộ lượng EXP nhận được trong giao chiến.",
            ),
        },
    ]

    calculator_params: dict[str, Any] = {
        "sklHitMult": 3,
        "asAvoidMult": 2,
        "lukAvoidMult": 1,
        "sklCritDiv": 1,
        "lukCritEvaMult": 1,
        "doubleAttackDiff": 5,
        "critDamageMode": "2x_attack",
        "charismaBonus": 5,
        "starKillThreshold": 50,
        "starCritPerKill": 1,
        "starCritMax": 50,
    }

    skill_groups: list[dict[str, Any]] = [
        {
            "id": "combat_procs",
            "title": _tr("Combat Activation Skills", "戦闘発動系スキル", "Kỹ năng Kích hoạt Trong Trận"),
            "summary": _tr(
                "Probability-based attack bursts, healing hits, and defensive shields rolled during combat.",
                "戦闘中の各攻撃・被弾時に確率で発動し、連続攻撃・防御無視・回復・軽減などをもたらす。",
                "Các kỹ năng tung đòn đặc biệt, hút máu, xuyên giáp hoặc giảm sát thương theo xác suất trong giao tranh.",
            ),
            "skillIds": [0, 1, 2, 3, 4, 10, 9, 6],
            "statEffects": _tr(
                "Saints / Geomancy / Blazing Wind / Rising Dragon: max(0, Atk SKL − Def SKL) + 3%  •  Continue: max(0, AS)%  •  Big Shield: Level% (−20 physical dmg)",
                "聖星・風水・烈風・昇竜：max(0, 攻技−防技)+3%  •  連続：max(0, 攻速)%  •  大盾：Lv%（物理−20）",
                "Thánh Tinh / Phong Thủy / Liệt Phong / Thăng Long: max(0, SKL công − SKL thủ) + 3%  •  Liên Tiếp: AS%  •  Đại Thuẫn: Level% (−20 vật lý)",
            ),
        },
        {
            "id": "combat_passives",
            "title": _tr("Combat Modifiers & Turn Control", "先制・必殺・行動制御スキル", "Kỹ năng Bổ trợ & Kiểm soát Lượt"),
            "summary": _tr(
                "Passive rules that block enemy crits/procs, alter strike order, extend combat rounds, or grant post-action movement.",
                "敵の必殺・スキル封じ、反撃の先制化、HP低下時の必殺上昇、戦闘継続や再移動などを付与する。",
                "Các kỹ năng bị động giúp chống chí mạng/khóa chiêu địch, đánh phủ đầu, tăng chí mạng theo máu mất hoặc tái di chuyển.",
            ),
            "skillIds": [7, 5, 8, 20, 17],
            "statEffects": _tr(
                "Awareness: Blocks Crits & Procs  •  Gale: Preemptive counter if Def AS > Atk AS  •  Life or Death: +Missing HP% Crit  •  Charge: Up to 5 melee rounds  •  Re-move: Spend leftover MOV",
                "見切り：必殺＆スキル無効  •  疾風：AS優位で先制反撃  •  死生の技：減少HP%を必殺加算  •  とつげき：最大5ラウンド  •  再移動：残余移動",
                "Nhìn Thấu: Chặn CM & chiêu  •  Tật Phong: Phản trước nếu AS hơn  •  Tử Sinh: +%CM theo %HP mất  •  Đột Kích: tối đa 5 hiệp  •  Tái Di Chuyển: đi tiếp bước dư",
            ),
        },
        {
            "id": "auras_and_growth",
            "title": _tr("3-Tile Auras & Growth Multiplier", "周囲3マス効果＆成長スキル", "Hào quang 3 ô & Tăng trưởng EXP"),
            "summary": _tr(
                "Friendly or harmful area-of-effect auras projecting within 3 tiles, plus doubled experience gain.",
                "周囲3マス以内の味方に影響するオーラ系スキルと、獲得経験値2倍の育成スキル。",
                "Các hào quang tác động trong bán kính 3 ô lên đồng minh xung quanh cùng kỹ năng nhân đôi kinh nghiệm.",
            ),
            "skillIds": [23, 18, 22],
            "statEffects": _tr(
                "Charisma: +5% Hit / Avoid / Crit / CritEva (3 tiles)  •  Mug: Steal on kill & −50% Hit / Avoid (3 tiles)  •  Elite: ×2 EXP gained",
                "カリスマ：3マス以内 命中/回避/必殺/必避+5%  •  すりとる：撃破時奪取 ＆ 3マス命中/回避−50%  •  エリート：経験値2倍",
                "Uy Quyền: +5% CX/Né/CM/Né CM (3 ô)  •  Cướp Bóc: Trộm khi hạ & −50% CX/Né (3 ô)  •  Tinh Anh: ×2 EXP",
            ),
        },
        {
            "id": "terrain_and_slayers",
            "title": _tr("Terrain Masteries, Anti-Evil & Arena", "地形戦士・破邪・闘技の戦士", "Chiến binh Địa hình, Phá Tà & Võ đài"),
            "summary": _tr(
                "Situational flat combat bonuses tied to map tiles, monster foes, or Arena duels.",
                "特定の地形・魔物戦・闘技場において命中・回避・必殺を大きく底上げするスキル群。",
                "Cộng trực tiếp chỉ số chiến đấu khi đứng đúng địa hình, đánh quái vật hoặc thi đấu tại Võ đài.",
            ),
            "skillIds": [32, 33, 34, 35, 36, 38, 41, 42],
            "statEffects": _tr(
                "6 Terrain Fighters: +10% Hit/Avoid (+Frontier Swamp immunity)  •  Anti-Evil: +20% Hit/Avoid/Crit vs Monsters  •  Arena Fighter: +20% Hit/Avoid in Arenas",
                "各地形戦士：該当マスで命中/回避+10%（辺境は沼無効）  •  破邪：魔物に命中/回避/必殺+20%  •  闘技の戦士：闘技場で命中/回避+20%",
                "6 Chiến binh Địa hình: +10% CX/Né (Biên Cương miễn độc đầm lầy)  •  Phá Tà: +20% CX/Né/CM với Quái  •  Đấu Sĩ Võ Đài: +20% CX/Né ở Võ đài",
            ),
        },
        {
            "id": "command_utility",
            "title": _tr("Field Command & Tactical Utilities", "コマンド・特殊行動スキル", "Kỹ năng Lệnh & Hỗ trợ Chiến thuật"),
            "summary": _tr(
                "Unique map actions covering stealing, teleporting, refreshing allies, summoning, disguises, locks, and stealth.",
                "盗み・転移・再行動・召喚・変身・鍵開け・潜伏など、特定ユニットの役割を形作る特殊コマンド。",
                "Các hành động đặc biệt ngoài trận như ăn trộm, dịch chuyển, hát/múa đi lại lượt, triệu hồi, biến hình, mở khóa và ẩn thân.",
            ),
            "skillIds": [11, 12, 13, 14, 15, 16, 19, 21],
            "statEffects": _tr(
                "Steal / Picklock / Spy: Loot & infiltration  •  Dance / Sing: Extra turn  •  Warp: Free map teleport  •  Summon: Monster allies  •  Transform: Copy target unit",
                "盗む/鍵開け/潜む：奪取と潜入  •  おどる/うたう：再行動  •  ワープ：自由転移  •  しょうかん：魔物召喚  •  へんしん：対象コピー",
                "Trộm/Mở khóa/Ẩn thân: Cướp đồ & thám thính  •  Múa/Hát: Tái lượt  •  Dịch Chuyển: Biến tới bất kỳ ô  •  Triệu Hồi & Biến Hình",
            ),
        },
    ]

    special_notes: list[dict[str, Any]] = [
        {
            "id": "awareness_shield",
            "badge": _tr("Critical & Skill Immunity", "見切り完全耐性", "Miễn Chí mạng & Kỹ năng"),
            "title": _tr(
                "Awareness Carriers — Complete Crit & Proc Protection",
                "「見切り」所持者一覧 ― 必殺・発動スキル完全封殺",
                "Những người sở hữu Nhìn Thấu — Chống Chí mạng & Chiêu",
            ),
            "summary": _tr(
                f"{len(awareness_playable)} playable units gain Awareness (only Zieg starts with it; 9 learn it by leveling) alongside 5 major bosses.",
                f"味方は{len(awareness_playable)}名が習得（初期所持はジークのみ、9名がレベルアップ習得）、さらに重要ボス5名も所持。",
                f"{len(awareness_playable)} nhân vật phe ta có Nhìn Thấu (chỉ Zieg có sẵn, 9 người học theo cấp) cùng 5 trùm lớn.",
            ),
            "details": _tr(
                "Awareness completely negates enemy critical hits (even 100% Crit or Earth Saint/Blazing Wind) and blocks enemy combat procs (Dragon Saint, Rising Dragon, Geomancy, Continue, Gale, Charge, Life or Death). When attacking, Awareness also disables the defender's Big Shield. Late-game bosses Julius, Xyon, Ernst, Barbarossa, and Carla all carry Awareness.",
                "敵からの必殺攻撃と戦闘発動スキル（竜の聖星・昇竜・風水・連続・疾風・とつげき・死生の技など）を完全無効化し、攻撃側なら敵の大盾も封じる。味方ではジーク（初期）のほか、リュナン(Lv35)・ガロ(Lv30)・クライス(Lv37)・ライネル(Lv17)・ナルサス(Lv17)・ビルフォード(Lv26)・サン(Lv40)・ラケル(Lv31)・サムソン(転職後Lv20)が習得。",
                "Nhìn Thấu chặn hoàn toàn chí mạng (kể cả vũ khí ★ hay Địa Thánh Tinh) và vô hiệu mọi kỹ năng kích hoạt của đối phương (kể cả Đại Thuẫn khi bản thân tấn công). Ngoài Zieg có sẵn, các tướng học theo cấp gồm: Runan (35), Garo (30), Kreiss (37), Lionel (17), Narcus (17), Billford (26), San (40), Raquel (31), Samson (20 sau thăng cấp). Cần chú ý 5 trùm Julius, Xyon, Ernst, Barbarossa và Carla cũng có sẵn.",
            ),
            "charIds": awareness_all,
            "skillIds": [7],
            "itemIds": [155, 159],
        },
        {
            "id": "narcus_transform",
            "badge": _tr("Unique Mechanic", "固有スキル", "Kỹ năng Độc nhất"),
            "title": _tr(
                "Narcus — Playable Transform (Copy Any Ally or Enemy)",
                "ナルサス ― 唯一無二の「へんしん」能力",
                "Narcus — Nhân vật duy nhất có Biến Hình",
            ),
            "summary": _tr(
                "Copies an adjacent ally or enemy's class, appearance, and stats for multiple turns while keeping personal skills.",
                "隣接した味方または敵のクラス・姿・能力をコピーして戦える唯一の味方ユニット。",
                "Sao chép lớp, ngoại hình và chỉ số của đồng minh hoặc kẻ địch đứng cạnh trong nhiều lượt.",
            ),
            "details": _tr(
                "Narcus is the only playable character with Transform. Standing next to a strong Paladin, Pegasus Knight, Sage, or even a named boss lets him copy their combat stats and weapon access temporarily while keeping his own level-up skills (Awareness Lv17, Gale Lv25, Continue Lv31).",
                "変身を使えば自軍のエースや飛行兵、さらには強力な敵ユニットのステータスとクラス特性をそのまま借りられる。見切り(Lv17)・疾風(Lv25)・連続(Lv31)など自身のスキルも活用可能。",
                "Chỉ cần đứng cạnh đồng minh hoặc kẻ địch mạnh (kỵ binh, quân bay, hiền giả hay thậm chí một số trùm), Narcus có thể hóa thân mang nguyên bộ chỉ số và trang bị của họ trong nhiều lượt mà vẫn giữ bộ kỹ năng riêng (Nhìn Thấu Lv17, Tật Phong Lv25, Liên Tiếp Lv31).",
            ),
            "charIds": [13],
            "skillIds": [16, 7, 5, 9],
            "itemIds": [],
        },
        {
            "id": "sierra_warp",
            "badge": _tr("Map Mobility & Revival", "全域転移", "Dịch chuyển Toàn bản đồ"),
            "title": _tr(
                "Sierra — Free Turn-by-Turn Warp & Shigen Tie",
                "シエラ ― コスト無しの自由ワープとシゲンイベント",
                "Sierra — Dịch chuyển Miễn phí & Hồi sinh Shigen",
            ),
            "summary": _tr(
                "Teleports anywhere across the battlefield every turn without spending a Warp staff, and links to Shigen's survival.",
                "毎ターン好きなマスへ無制限にワープ移動できるうえ、シゲンとの固有蘇生イベントを持つ。",
                "Có thể Dịch Chuyển tới mọi ô trên bản đồ mỗi lượt không tốn trượng, đồng thời gắn với sự kiện hồi sinh Shigen.",
            ),
            "details": _tr(
                "Unlike the finite *Warp staff, Sierra's Warp skill allows unlimited repositioning across walls, rivers, and mountains before casting Janura/dark magic or Rescue/Heal support. If Shigen falls before the late route convergence, Sierra triggers his unique revival scene.",
                "回数制限のある☆てんそうの杖と異なり、スキル「ワープ」で壁や川を越えて自在に奇襲・支援が可能。シゲンが途中で戦死していた場合も、条件を満たすとシエラによる専用イベントで復活する。",
                "Khác với trượng *Warp giới hạn số lần dùng, kỹ năng Dịch Chuyển giúp Sierra bay vượt tường, núi và sông mỗi lượt để đánh úp hoặc hỗ trợ. Ngoài ra, nếu Shigen tử trận trước đoạn hợp quân cuối, Sierra sẽ kích hoạt sự kiện hồi sinh cho anh.",
            ),
            "charIds": [156, 38],
            "skillIds": [12],
            "itemIds": [128],
        },
        {
            "id": "maerchen_mug",
            "badge": _tr("Positioning Hazard", "要注意オーラ", "Cảnh báo Hào quang"),
            "title": _tr(
                "Maerchen — Mug Aura Lowers Nearby Allies' Hit & Avoid by 50%",
                "メルヘン ― 「すりとる」による周囲3マス−50%の罠",
                "Maerchen — Cướp Bóc trừ 50% Chính xác & Né của đồng minh",
            ),
            "summary": _tr(
                "Standing within 3 tiles of Maerchen cripples allied Hit and Avoid by 50% — deploy him isolated for solo theft.",
                "メルヘンの周囲3マス以内にいる味方は命中と回避が50%も激減するため、本隊から離して運用必須。",
                "Bất kỳ đồng minh nào đứng trong bán kính 3 ô quanh Maerchen đều bị giảm 50% Chính xác và Né tránh.",
            ),
            "details": _tr(
                "While Mug lets Maerchen strip equipment on a killing blow alongside Steal and Picklock, its hidden 3-tile aura inflicts a massive −50 Hit and −50 Avoid penalty on friendly units nearby. Keep him far from your front line or boss killers.",
                "「すりとる」で敵撃破時に所持品を奪える反面、周囲3マスの味方の命中・回避を50%下げる強烈な逆カリスマが発動する。主力部隊の近くに置くのは厳禁。",
                "Dù Cướp Bóc giúp Maerchen lấy đồ khi hạ mục tiêu, hào quang ẩn của nó phạt −50% Chính xác và −50% Né tránh lên mọi đồng minh đứng cách 1–3 ô. Luôn cho anh đi lẻ hoặc đứng tách khỏi đội hình chính.",
            ),
            "charIds": [146],
            "skillIds": [18, 11, 19],
            "itemIds": [],
        },
        {
            "id": "plum_dancer",
            "badge": _tr("Refresher Promotion", "踊り子転職", "Thăng cấp Vũ công"),
            "title": _tr(
                "Plum — Map 14 Dancer Promotion & *Enarmor / Lan's Mirror",
                "プラム ― 14章「おどりこ」CCとまもりの杖",
                "Plum — Sự kiện Chương 14 mở khóa Múa & Bùa hỗ trợ",
            ),
            "summary": _tr(
                "Promote Plum at Map 14 House 4 with Bartz or Holmes to gain Dance, plus exclusive support items.",
                "14章の民家4をバーツかホームズで訪問することで「おどりこ」へCCし、再行動役として覚醒。",
                "Cho Bartz hoặc Holmes vào Nhà 4 ở Chương 14 để Plum hóa Dancer, học kỹ năng Múa đi lại lượt.",
            ),
            "details": _tr(
                "Plum joins without Dance and cannot promote with normal crests. Trigger her story promotion in Map 14 (Town of Oaks) by visiting House 4 with Bartz or Holmes. Combined with her *Enarmor staff (halving damage taken) and Lan's Mirror (+5% aura), she becomes one of the strongest support units in the game.",
                "初期クラスでは「おどりこ」になれないが、14章（オークスの町）の民家4をバーツかホームズで訪問すると専用クラスチェンジが発生。☆まもりの杖（被ダメ半減）やランのてかがみ（周囲+5%）と合わせて屈指の支援役となる。",
                "Plum không thể thăng cấp bằng ấn thường. Hãy đưa Bartz hoặc Holmes vào Nhà 4 ở Chương 14 để kích hoạt sự kiện chuyển sang lớp Dancer (kèm kỹ năng Múa hồi lượt cho đồng minh). Kết hợp với trượng *Gia hộ (giảm 50% sát thương) và Kính của Lan (+5% hào quang 3 ô), cô là hỗ trợ hàng đầu.",
            ),
            "charIds": [65, 8, 17],
            "skillIds": [13],
            "itemIds": [117, 202],
        },
        {
            "id": "lyria_singer",
            "badge": _tr("Song & Power Buff", "歌＆ちからの杖", "Hát & Đại lực"),
            "title": _tr(
                "Lyria — Sing Refresher & *Empower (+10 STR Staff)",
                "リーリエ ― 「うたう」と☆ちからの杖（力+10）",
                "Lyria — Kỹ năng Hát & Trượng *Đại lực",
            ),
            "summary": _tr(
                "The game's sole Singer, pairing turn refreshes with the *Empower staff and a small support bond with Attrom.",
                "唯一の「うたう」使いであり、味方の攻撃力を大幅強化する☆ちからの杖イベントも持つ。",
                "Nhân vật duy nhất sở hữu Hát hồi lượt, gắn liền với trượng *Đại lực tăng sức mạnh cho đồng đội.",
            ),
            "details": _tr(
                "Lyria refreshes adjacent allies with Sing (note: Sing and Plum's Dance follow strict mutual refresh restrictions so two refreshers cannot infinitely loop across the map). Her story scenes also supply *Empower, letting allies temporarily hit +10 STR to break late bosses.",
                "「うたう」で味方を再行動させられる唯一のユニット（おどりこ・うたう同士の無限ループには制限あり）。☆ちからの杖で一時的に力を+10できるため、ボス突破の切り札になる。",
                "Lyria dùng Hát để cấp thêm một lượt hành động cho đồng minh đứng cạnh (hai người có Múa/Hát bị giới hạn để tránh vòng lặp vô hạn). Cô còn liên quan tới sự kiện nhận trượng *Đại lực giúp tăng mạnh STR cho chủ lực.",
            ),
            "charIds": [75, 85],
            "skillIds": [14],
            "itemIds": [120],
        },
        {
            "id": "enteh_katri_dragons",
            "badge": _tr("Dragon Maidens", "巫女と守護竜・腕輪", "Thánh Nữ & Hộ Long"),
            "title": _tr(
                "Four Maidens & Guardian Dragons — Rings & Story Transformations",
                "四巫女と守護竜 ― ユトナの腕輪による竜化と召喚",
                "Tứ Thánh Nữ & Hộ Long — Nhẫn Yutona & Hóa Rồng",
            ),
            "summary": _tr(
                "Enteh (#10) and Katri (#20) cannot use normal promotion crests: Katri transforms into Fire Dragon Neuron via the Ring of Salia (Map 8), Enteh calls Water Dragon Mousa, and Guenchaos abuses the Ring of Canaan on Neyfa (Rachis).",
                "エンテとカトリは通常クラスチェンジ不可。カトリはサリアの腕輪で炎竜ニューロンへ竜化（第8章）、エンテは水竜ムーサと結びつき、ネイファはカナンの腕輪で風竜ラキスへ強制竜化させられる。",
                "Enteh và Katri không thăng cấp bằng ấn thường: Katri dùng Nhẫn Salia hóa thành Hỏa Long Neuron (Màn 8), Enteh gắn với Thủy Long Mousa, còn Neyfa bị Guenchaos dùng Nhẫn Canaan ép hóa Phong Long Rachis.",
            ),
            "details": _tr(
                "Both Saints stay unpromoted (level cap 20, raised up to 40 with Occult Books; Enteh learns Summon at Lv 30). Goddess Yutona forged four Rings (bracelets) so her four Maidens could control the Guardian Dragons bound to them: Ring of Reeve (Enteh ↔ Water Dragon Mousa), Ring of Salia (Katri ↔ Fire Dragon Neuron), Ring of Canaan (Neyfa ↔ Wind Dragon Rachis), and Ring of Leda (Tia’s Earth Maiden lineage ↔ Earth Dragon Kranion).",
                "エンテとカトリは初期職のままレベル上限20（スーパープルフで最大40まで拡張可、エンテはLv30で召喚習得）。ユトナ神が四人の巫女に守護竜を制御させるため鍛えた4つの腕輪（リーヴェ＝エンテ＆水竜ムーサ、サリア＝カトリ＆炎竜ニューロン、カナン＝ネイファ＆風竜ラキス、レダ＝ティーエ達の大地の巫女＆地竜クラニオン）が物語の中核を担う。",
                "Hai Thánh nữ giữ lớp nhân vật gốc (trần Lv 20, nâng tối đa Lv 40 nhờ Pháp Hoa kinh; Enteh học Triệu Hồi ở Lv 30). Nữ thần Yutona rèn 4 chiếc Nhẫn để các Thánh nữ điều khiển Hộ Long tương ứng: Nhẫn Reeve (Enteh ↔ Thủy Long Mousa), Nhẫn Salia (Katri ↔ Hỏa Long Neuron), Nhẫn Canaan (Neyfa ↔ Phong Long Rachis), và Nhẫn Leda (dòng dõi Thánh nữ Đất của Tia ↔ Địa Long Kranion).",
            ),
            "charIds": [10, 20, 48, 49, 252, 253, 251, 254],
            "skillIds": [15],
            "itemIds": [144, 145, 143, 146, 201],
        },
        {
            "id": "sacred_swords_rings",
            "badge": _tr("Sacred Relics", "聖剣と四つの腕輪", "Thánh Kiếm & Nhẫn Thần"),
            "title": _tr(
                "Sacred Swords & Yutona’s Four Rings — Character Locks & Origins",
                "四聖剣とユトナの腕輪 ― 所有者・覚醒条件一覧",
                "Tứ Thánh Kiếm & Bốn Chiếc Nhẫn — Chủ nhân & Nguồn gốc",
            ),
            "summary": _tr(
                "Each Ring of Yutona both governs a Guardian Dragon and unseals a matching Sacred Sword locked to one hero: Runan (*Varunastra), Holmes (*Agneyastra), Sennet (*Vayavyastra), and Tia (*Bhaumastra).",
                "ユトナの四つの腕輪は守護竜の力を操るだけでなく、対応する神殿でリュナン（☆聖剣リーヴェ）、ホームズ（☆聖剣サリア）、セネト（☆聖剣カナン）、ティーエ（☆聖剣レダ）専用の聖剣を覚醒させる。",
                "Mỗi chiếc Nhẫn của Yutona vừa khống chế một Hộ Long vừa mở ấn cho thanh Thánh kiếm riêng tương ứng: Runan (*Varunastra), Holmes (*Agneyastra), Sennet (*Vayavyastra) và Tia (*Bhaumastra).",
            ),
            "details": _tr(
                "Forged by Goddess Yutona for her four maidens: Ring of Reeve (exclusive to Enteh, awakens Runan’s *Varunastra), Ring of Salia (exclusive to Katri, awakens Holmes’s *Agneyastra), Ring of Canaan (exclusive to Neyfa, pairs with Sennet’s *Vayavyastra), and Ring of Leda (exclusive to Tia, pairs with Tia’s *Bhaumastra). While each ring is exclusive to its Maiden, only Katri’s Ring of Salia can be used in battle (Map 8)—the Rings of Canaan, Reeve, and Leda cannot be used in gameplay. Only true single-character locks (such as the four Sacred Swords and Sasha’s *Pegasus Flute) are marked exclusive.",
                "ユトナ神が鍛えた腕輪と聖剣の対応は、リーヴェの腕輪（エンテ専用→リュナン☆聖剣リーヴェ）、サリアの腕輪（カトリ専用→ホームズ☆聖剣サリア）、カナンの腕輪（ネイファ専用→セネト☆聖剣カナン）、レダの腕輪（ティーエ専用→ティーエ☆聖剣レダ）。各腕輪はいずれも対応する巫女専用品ですが、戦闘中に使用できるのは第8章などのカトリのサリアの腕輪のみで、残り3つの腕輪はゲーム中で使用できません（固有装備は聖剣やサーシャの☆天馬の笛など完全専用品のみ）。",
                "Các cặp Nhẫn – Thánh kiếm do Nữ thần Yutona tạo tác gồm: Nhẫn Reeve (độc quyền của Enteh → Runan dùng *Varunastra), Nhẫn Salia (độc quyền của Katri → Holmes dùng *Agneyastra), Nhẫn Canaan (độc quyền của Neyfa → Sennet dùng *Vayavyastra), và Nhẫn Leda (độc quyền của Tia → Tia giữ *Bhaumastra). Dù cả bốn chiếc nhẫn đều là vật phẩm riêng của từng Thánh nữ, chỉ Nhẫn Salia của Katri dùng được trong chiến đấu (Màn 8), còn Nhẫn Canaan, Reeve và Leda không thể sử dụng trong gameplay. Chỉ các trang bị khóa cứng một nhân vật (như 4 Thánh kiếm hay *Pegasus Flute của Sasha) mới gắn nhãn độc quyền.",
            ),
            "charIds": [1, 37, 47, 49, 10, 20, 48, 5],
            "skillIds": [],
            "itemIds": [27, 29, 28, 30, 144, 145, 143, 146, 174],
        },
        {
            "id": "zieg_defection",
            "badge": _tr("Route Warning", "離脱・敵対注意", "Cảnh báo Phản bội"),
            "title": _tr(
                "Zieg — Overpowered Early Ally Who Turns Enemy Later",
                "ジーク ― 序盤最強格ながら終盤に敵対離脱する注意点",
                "Zieg — Chiến thần Đầu game nhưng Rời đội & Hóa Địch",
            ),
            "summary": _tr(
                "Starts with Awareness, Life or Death, Continue, Elite, and Frontier Fighter — but leaves permanently around Chapter 29/30 to fight against you.",
                "見切り・死生・連続・エリート・辺境を持つ破格の戦力だが、29〜30章付近で離脱し以後は敵のダークナイトとして立ちはだかる。",
                "Sở hữu bộ kỹ năng cực khủng ngay đầu game nhưng sẽ rời phe ta vĩnh viễn quanh Chương 29–30 và quay lại làm trùm phe địch.",
            ),
            "details": _tr(
                "Zieg is intentionally over-tuned to tempt players into funneling kills, stat boosters, and rare ★ weapons into him on Holmes's route. Around Chapter 29/30 he defects permanently and reappears as an enemy Dark Knight retaining his invested stats! Strip his valuables before late route splits and avoid feeding him permanent stat boosters.",
                "ホームズ軍で無双できる性能を持つが、ストーリー終盤で裏切り離脱し、育てた能力のまま敵ボスとして再登場する。移動力プラスなどの貴重品や★武器を持たせたままにしないよう要注意。",
                "Zieg được thiết kế quá mạnh để người chơi dễ dồn tài nguyên cho anh ở nhánh Holmes, nhưng tới Chương 29–30 anh sẽ tách nhóm vĩnh viễn và xuất hiện lại ở phe Đế quốc với đúng chỉ số bạn đã luyện! Hãy tháo hết vũ khí Sao và hạn chế dồn bình tăng chỉ số vĩnh viễn cho Zieg.",
            ),
            "charIds": [12],
            "skillIds": [7, 8, 9, 22, 36, 17],
            "itemIds": [],
        },
        {
            "id": "juni_bud_thieves",
            "badge": _tr("Thief Utility", "盗賊スキル運用", "Kỹ năng Đạo tặc"),
            "title": _tr(
                "Juni & Bud — Steal vs Picklock & Late-Game Scaling",
                "ユニ＆バド ― 「盗む」と「かぎあけ」の違い・大器晩成",
                "Juni & Bud — Phân biệt Ăn Trộm / Mở Khóa & Tiềm năng cuối game",
            ),
            "summary": _tr(
                "Juni has Steal without Picklock (needing Door/Chest Keys); Bud starts with Steal + Forest Fighter and learns Elite (Lv10) & Dragon Saint (Lv40).",
                "ユニは鍵開けを持たず鍵アイテムが必要。バドはLv10でエリート、Lv40で竜の聖星を習得する隠れた大器晩成型。",
                "Juni có Ăn Trộm nhưng không có Mở Khóa (phải mang chìa khóa); Bud học Tinh Anh ở Lv 10 và Long Thánh Tinh ở Lv 40.",
            ),
            "details": _tr(
                "Steal triggers in melee combat when the thief's AGI exceeds the defender's, whereas Picklock opens doors and treasure chests without consuming keys. Juni gains Frontier Fighter (Lv12), Continue (Lv28), and Charisma (Lv35). Bud's Elite at Lv10 makes reaching Lv40 Dragon Saint viable.",
                "「盗む」は戦闘時に速さが敵を上回ると確率で持ち物を奪うスキルで、宝箱・扉開錠は「かぎあけ」または鍵が必要。ユニは辺境・連続・カリスマ、バドはエリート(Lv10)と竜の聖星(Lv40)を覚える。",
                "Ăn Trộm cướp vật phẩm khi giao chiến nếu AGI cao hơn mục tiêu, còn mở rương/cửa miễn phí phải cần Mở Khóa (Juni thiếu kỹ năng này nên vẫn cần mang chìa khóa). Juni học thêm Chiến Binh Biên Cương (12), Liên Tiếp (28), Uy Quyền (35); còn Bud có Tinh Anh (10) để cày tới Long Thánh Tinh (40).",
            ),
            "charIds": [53, 32],
            "skillIds": [11, 19, 22, 1, 23],
            "itemIds": [],
        },
        {
            "id": "dismounting_indoors",
            "badge": _tr("Indoor Rules", "下馬仕様", "Quy tắc Trong nhà"),
            "title": _tr(
                "Dismounting Indoors — Movement Loss, No Lances & Lost Weakness",
                "屋内での下馬仕様 ― 槍使用不可・移動低下・特効解除",
                "Xuống ngựa Trong nhà — Mất Giáo, Giảm MOV & Mất Điểm yếu",
            ),
            "summary": _tr(
                "Mounted riders and fliers fight on foot in indoor maps, dropping MOV, losing Lance access (switching to Swords/Bows), and shedding Cavalry/Flier weakness.",
                "屋内マップでは強制（または任意）で下馬し、移動力が下がって槍が使えなくなる一方、騎馬特効や弓特効を受けなくなる。",
                "Ở các màn trong nhà/thành lũy, kỵ binh và quân bay buộc phải xuống ngựa: giảm MOV, không cầm được Giáo (chỉ dùng Kiếm/Cung) nhưng cũng miễn luôn khắc hệ Kỵ/Bay.",
            ),
            "details": _tr(
                "Always train Sword WLV on Lance-primary Cavaliers like Kreiss, Arkis, Raffin, and Lionel before castle and tower chapters (such as Maps 9, 16, 27, 30, and Morse Tower). While dismounted, units cannot use Lances or benefit from horse MOV, but bows no longer deal ×3 effective damage to dismounted Pegasi or Wyverns!",
                "城内・塔マップでは騎兵・天馬・ドラゴンナイトが下馬状態となり槍が装備不可になるため、クライスやラフィンらも剣の熟練度を上げておくと安心。下馬中は飛行特効（弓）や騎馬特効を無効化できる利点もある。",
                "Các màn trong lâu đài/tháp buộc đơn vị cưỡi thú phải xuống đi bộ, khóa toàn bộ vũ khí hệ Giáo — vì vậy hãy luyện sẵn Kiếm cho Kreiss, Arkis, Raffin, Lionel. Bù lại, quân bay khi xuống ngựa sẽ không bị cung bắn ×3 sát thương nữa!",
            ),
            "charIds": [3, 4, 19, 11, 5, 31, 36],
            "skillIds": [17],
            "itemIds": [174, 204],
        },
        {
            "id": "star_weapons_repair",
            "badge": _tr("Endgame Crafting", "★武器育成＆修理", "Rèn Sao & Sửa Vũ khí"),
            "title": _tr(
                "★ 50-Kill Star Weapons, Smith's Hammer & *Hammerne",
                "★武器（50撃破）の育成とリペアハンマー・☆リペアの杖",
                "Vũ khí Sao (50 Kill), Búa Đại tu & Trượng *Đại tu",
            ),
            "summary": _tr(
                "Reach 51+ kills on any physical weapon to earn +1% Crit per extra kill (up to +50%), and preserve durability with Smith's Hammer or *Hammerne.",
                "武器の撃破数が51体を超えると★が付き、以後100体まで必殺率が最大+50%上昇。壊れる前にリペア系で修理しよう。",
                "Cày từ mạng thứ 51 trên vũ khí vật lý để lên Sao (★) và tăng tới +50% Chí mạng, đồng thời giữ đồ bằng Búa Đại tu hoặc Trượng *Đại tu.",
            ),
            "details": _tr(
                "When a Sword, Lance, Axe, or Bow exceeds 50 kills, it gains a ★ icon and adds (Kills − 50)% Crit, peaking at +50% Crit at 100+ kills (capped at 127 recorded kills). Never let a ★ weapon or rare ★-rank Prf blade hit 0 uses — once broken it vanishes permanently! Restore full uses safely with Smith's Hammer or *Hammerne.",
                "剣・槍・斧・弓は撃破数51から★武器となり、100体撃破で必殺+50%の最強武器へ育つ（カウント上限127）。ただし使用回数0になると即座に消滅するため、残り数回のうちに「リペアハンマー」や「☆リペアの杖」で満タンまで修理すること。",
                "Vũ khí vật lý từ 51 mạng trở lên sẽ hiện biểu tượng Sao (★), cộng thêm (Số Kill − 50)% Chí mạng, đạt trần +50% ở mốc 100 mạng. Tuyệt đối không đánh đến hết 0 lần sử dụng vì vũ khí gãy sẽ mất vĩnh viễn — hãy sửa kịp thời bằng Búa Đại tu hoặc Trượng *Đại tu.",
            ),
            "charIds": [],
            "skillIds": [],
            "itemIds": [170, 116],
        },
        {
            "id": "morse_tower_revival",
            "badge": _tr("Secret Resurrection", "死者の蘇生祭壇", "Đàn Hồi sinh Bí mật"),
            "title": _tr(
                "Morse Tower 6F — Revival Shrine & *Dakruon",
                "モースの塔6F ― ☆ダクリュオンの蘇生祭壇",
                "Tháp Morse Tầng 6 — Đàn Hồi sinh & ☆Dagruon",
            ),
            "summary": _tr(
                "Bring *Dakruon to Morse Tower's 6th floor altar on Holmes's route to resurrect up to 3 permanently fallen allies.",
                "ホームズ隊で到達できるモースの塔6Fの祭壇に☆ダクリュオンを持参すると、ロストした味方を最大3人まで蘇生できる。",
                "Mang ☆Dagruon lên Đàn Tế Tầng 6 Tháp Morse ở nhánh Holmes để hồi sinh tối đa 3 đồng minh đã tử trận.",
            ),
            "details": _tr(
                "Morse Tower (6 floors, unlocked on Holmes's route) hides randomized rare chests on 1F–5F (locked per climb once opened, up to 10 tower visits) and a fixed *Goddess Shield + Prelude chest on 6F. Carrying *Dakruon to the 6F Revival Shrine lets you revive up to 3 dead allies — if Krishna took it earlier, reclaim it on 5F by talking with Shigen or Holmes.",
                "モースの塔1F〜5Fでは移動力プラス等のレア宝箱（最大10回まで補充、開けた時点で中身固定）を狙え、最上階6Fには☆めがみのたて・プレリュードの固定宝箱と蘇生祭壇がある。クリシーヌに☆ダクリュオンを奪われていた場合は5Fでシゲンかホームズで話しかけて奪還しよう。",
                "Tháp Morse 6 tầng ở nhánh Holmes cho rương báu ngẫu nhiên từ 1F–5F (giới hạn 10 lần leo) và 2 rương cố định ở 6F gồm ☆Khiên Iote và Prelude. Đem ☆Dagruon tới Đàn Hồi sinh ở 6F để cứu tối đa 3 đồng minh đã hy sinh; nếu trước đó Krishna lấy mất ☆Dagruon, cho Shigen hoặc Holmes nói chuyện với cô ở 5F để lấy lại.",
            ),
            "charIds": [38, 17],
            "skillIds": [],
            "itemIds": [171, 155],
        },
    ]

    # Sanity-check every referenced ID against the live extracted ROM tables
    for g in skill_groups:
        g["skillIds"] = [sid for sid in g["skillIds"] if sid in skill_by_id]
    for sn in special_notes:
        sn["charIds"] = [cid for cid in sn["charIds"] if cid in char_by_id]
        sn["skillIds"] = [sid for sid in sn["skillIds"] if sid in skill_by_id]
        sn["itemIds"] = [iid for iid in sn["itemIds"] if iid in item_by_id]

    return {
        "stats": stats,
        "formulas": formulas,
        "calculatorParams": calculator_params,
        "skillGroups": skill_groups,
        "specialNotes": special_notes,
    }
