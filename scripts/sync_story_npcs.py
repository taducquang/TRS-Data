#!/usr/bin/env python3
"""
Synchronize portrait-only Story NPCs (#1001-#1015) into static/data/characters.json,
link their speakerCharId values in static/data/dialogues/files/*.json, and fix
discovered mislabeled story speaker names in dialogues and animations.json.

Safe & idempotent: uses only repo-relative paths and can be re-run cleanly.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from character_lore_data import CHARACTER_FACTS

REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = REPO_ROOT / "static"
DATA_DIR = STATIC_DIR / "data"
DLG_DIR = DATA_DIR / "dialogues" / "files"
DLG_INDEX_PATH = DATA_DIR / "dialogues" / "index.json"
CHARS_PATH = DATA_DIR / "characters.json"
ANIMS_PATH = DATA_DIR / "animations.json"
WALKTHROUGH_PATH = DATA_DIR / "walkthrough.json"
MAPS_INDEX_PATH = DATA_DIR / "maps" / "index.json"

# Ground-truth UDATA*.DAT -> BMxx mapping (matching EXPLICIT_BM_UDATA in extract_trilingual_data.py)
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

EF_NUM_RE = re.compile(r"EF(\d+)")
BF_NUM_RE = re.compile(r"BF(\d+)")

# ---------------------------------------------------------------------------
# 15 Canonically Important Portrait-Only Story NPCs (IDs 1001..1015)
# All verified to have both portraits_bf/BFxxx.webp and portraits/EFxxx/portrait.webp.
# ---------------------------------------------------------------------------
STORY_NPCS: list[dict[str, Any]] = [
    {
        "id": 1001,
        "portraitNum": 132,
        "isFemale": False,
        "name": {"en": "Eugen", "ja": "オイゲン", "vi": "Oigen"},
        "origin": {"en": "Kingdom of Razelia", "ja": "ラゼリア公国", "vi": "Công quốc Razelia"},
        "roleSummary": {
            "en": "Royal Strategist & Advisor to Runan",
            "ja": "ラゼリアの老軍師・リュナンの補佐役",
            "vi": "Quân sư hoàng gia & Tham mưu của Runan",
        },
        "biography": {
            "en": "Veteran tactician and longtime retainer of House Razelia who accompanies Runan from his childhood escape to the liberation of Lieberia, briefing the army before battles and counsel-guiding every major campaign decision.",
            "ja": "ラゼリア公国に仕える老練の軍師。帝国侵攻で祖国を落ち延びたリュナンを長年支え続け、序章から最終決戦まで作戦立案や助言で解放軍を導く。",
            "vi": "Quân sư lão luyện trung thành của gia tộc Razelia, đồng hành cùng Runan từ thuở lưu vong cho đến ngày giải phóng Lieberia, trực tiếp chỉ dẫn chiến lược và ngoại giao cho toàn quân.",
        },
        "storyArc": {
            "en": "Appears in pre-battle and post-battle campaign briefings across ~70 story and interlude scenes alongside Runan from Prologue (BM00) through Map 40 (BM27).",
            "ja": "序章 (BM00) から第40章 (BM27) まで約70の戦闘前後イベント・幕間会議に登場し、リュナン軍の中枢を担う。",
            "vi": "Xuất hiện trong hơn 70 phân cảnh họp bàn trước/sau trận đấu và chuyển tiếp bên cạnh Runan từ Mở đầu (BM00) đến Chương 40 (BM27).",
        },
        "endingNote": {
            "en": "Remains by Runan's side as trusted senior counselor during the restoration of Razelia and Reeve.",
            "ja": "戦後もリュナンの傍らでラゼリアおよびリーヴェの再建を支えた。",
            "vi": "Tiếp tục ở lại phò tá Runan trong công cuộc tái thiết Razelia và vương quốc Reeve sau chiến tranh.",
        },
    },
    {
        "id": 1002,
        "portraitNum": 143,
        "isFemale": True,
        "name": {"en": "Queen Liza", "ja": "リーザ王妃", "vi": "Vương hậu Liza"},
        "origin": {"en": "Kingdom of Welt", "ja": "ウェルト王国", "vi": "Vương quốc Welt"},
        "roleSummary": {
            "en": "Queen Regent of Welt & Mother of Sasha",
            "ja": "ウェルト王国の王妃・サーシャの母",
            "vi": "Nhiếp chính Vương hậu Welt & Mẹ của Sasha",
        },
        "biography": {
            "en": "Rightful queen of Welt and mother of Princess Sasha. After Chancellor Codha usurped the throne with imperial backing, Liza was confined at Welt Palace while Sasha escaped until Runan liberated the capital.",
            "ja": "ウェルト王国の王妃にしてサーシャの母。皇帝を後ろ盾に謀反を起こしたコッダに王宮へ幽閉されていたが、サーシャとリュナン率いる解放軍によって救出され王都を取り戻す。",
            "vi": "Vương hậu hợp pháp của Welt và là mẹ của Công chúa Sasha. Sau cuộc phản loạn của tể tướng Codha, bà bị giam tại Hoàng cung Welt cho tới khi Sasha cùng quân Runan trở về giải cứu.",
        },
        "storyArc": {
            "en": "Appears in World Map Interludes (MG1_GEVMSG02/03/44/53) between battles and in the post-battle liberation cutscene at Welt Palace after Map 7 (MB1_MB65).",
            "ja": "各章合間のワールドマップ幕間（GEVMSG02/03/44/53）および第7章（BM07）クリア後のウェルト王宮解放イベント（MB65）に登場。",
            "vi": "Xuất hiện trong các sự kiện chuyển tiếp trên Bản đồ Thế giới (GEVMSG02/03/44/53) và cắt cảnh giải phóng Hoàng cung Welt ngay sau Chương 7 (MB1_MB65).",
        },
        "endingNote": {
            "en": "Governs a restored Welt alongside her daughter Sasha and loyal royal knights.",
            "ja": "解放されたウェルト王国を、成長したサーシャや忠臣たちと共に治めた。",
            "vi": "Cùng Công chúa Sasha và các trung thần tiếp tục trị vì vương quốc Welt thanh bình trở lại.",
        },
    },
    {
        "id": 1003,
        "portraitNum": 22,
        "isFemale": False,
        "name": {"en": "Admiral Vals", "ja": "ヴァルス提督", "vi": "Đô đốc Vals"},
        "origin": {"en": "Archduchy of Granada", "ja": "グラナダ大公国", "vi": "Đại công quốc Granada"},
        "roleSummary": {
            "en": "Lord Admiral of Granada & Father of Holmes",
            "ja": "グラナダ提督・ホームズの父",
            "vi": "Đô đốc Hải quân Granada & Cha của Holmes",
        },
        "biography": {
            "en": "Stern yet fiercely devoted admiral of Granada and father of Holmes. Gravely wounded covering Holmes's escape during the imperial assault, he recovers quietly outside Granada and finally hands his ancestral knightly arms to his son.",
            "ja": "グラナダを統べる名提督にしてホームズの父。かつて帝国の襲撃からホームズを逃がす際に重傷を負いながらも生き延び、再会時に息子へ大公の剣と鎧を託して後を任せる。",
            "vi": "Vị đô đốc cương nghị của Granada và là cha ruột của Holmes. Từng bị thương nặng khi mở đường cho con trai trốn thoát khỏi Đế quốc, ông hồi phục âm thầm và trao lại thanh kiếm cùng chiến giáp truyền thống để Holmes gánh vác Granada.",
        },
        "storyArc": {
            "en": "Appears only in the post-battle cutscene after clearing Map 29 (BM105 — Liberation of Granada) when Holmes and Shigen visit him inside Granada Castle (MB1_MB146).",
            "ja": "第29章（BM105・グラナダ解放戦）クリア後の城内イベント（MB146）にて、シゲンに導かれたホームズと再会する。",
            "vi": "Chỉ xuất hiện trong cắt cảnh hậu chiến sau khi vượt qua Chương 29 (BM105 — Giải phóng Granada) khi Holmes và Shigen vào thành gặp lại ông (MB1_MB146).",
        },
        "endingNote": {
            "en": "Steps back into quiet retirement while entrusting Granada's rule and sea defense to Holmes.",
            "ja": "グラナダの統治をホームズに託し、表舞台から退いて穏やかな余生を送った。",
            "vi": "Rút lui về nghỉ ngơi, hoàn toàn tin tưởng trao trọng trách lãnh đạo Granada lại cho Holmes.",
        },
    },
    {
        "id": 1004,
        "portraitNum": 367,
        "isFemale": False,
        "name": {"en": "Bishop Law", "ja": "ロウ司祭", "vi": "Tư tế Law"},
        "origin": {"en": "Church of Yutona / Mahl Temple", "ja": "マール教会・ワール教会", "vi": "Giáo hội Yutona / Đền Mahl"},
        "roleSummary": {
            "en": "Scholarly Priest & Adoptive Father of Katri",
            "ja": "マール教会の司祭・アトリの養父",
            "vi": "Tư tế uyên bác & Cha nuôi của Katri",
        },
        "biography": {
            "en": "Devout elder priest who raised Katri after rescuing her as an infant and safeguards ancient chronicles of the Jugudi migration, the Four Priestesses, and the Dragon Kranion. He repeatedly advises Holmes across Lieberia.",
            "ja": "赤子だったアトリを拾い育てた教会の司祭。ジューグド人の渡来や四人の皇女、聖竜クラニオンなど古代リーベリアの正史に精通し、ホームズに数々の歴史を語り聞かせる。",
            "vi": "Vị tư tế nhân hậu đã cưu mang nuôi dưỡng Katri từ thuở lọt lòng, đồng thời là học giả am tường sử ký cổ đại về người Jugudi, Tứ Thánh Nữ và Thần long Kranion, thường xuyên giải đáp nghi vấn cho Holmes.",
        },
        "storyArc": {
            "en": "Appears during World Map Interludes between battles across Mahl, Oasis, and Salia (MG1_GEVMSG25, 40, 57–58, 61–63, 68).",
            "ja": "各章合間のワールドマップ幕間（GEVMSG25/40/57〜58/61〜63/68）にて、マール・オアシス・サリアでアトリとホームズを導く。",
            "vi": "Xuất hiện trong các sự kiện Bản đồ Thế giới giữa các chương tại Mahl, Sa mạc và Salia (MG1_GEVMSG25, 40, 57–58, 61–63, 68).",
        },
        "endingNote": {
            "en": "Returns to tend his parish in peace, grateful that Katri has found her place and true companions.",
            "ja": "アトリの成長と居場所を見届け、自らの教会へ戻って静かに祈りを捧げた。",
            "vi": "Trở về giáo đường tiếp tục cuộc sống tu hành thanh tịnh khi thấy Katri đã trưởng thành và bình yên.",
        },
    },
    {
        "id": 1005,
        "portraitNum": 19,
        "isFemale": True,
        "name": {"en": "Ellet", "ja": "エレット", "vi": "Ellet"},
        "origin": {"en": "Town of Verje", "ja": "ヴェルジェの街", "vi": "Thị trấn Verje"},
        "roleSummary": {
            "en": "Ezekiel's Wife & Letena's Sister-in-Law",
            "ja": "エゼキエルの妻・レティナの義姉",
            "vi": "Vợ của Ezekiel & Chị dâu của Letena",
        },
        "biography": {
            "en": "Warmhearted wife of Ezekiel and close confidante of Letena living in Verje. She serves as the vital bridge in the multi-stage Letena recruitment chain, relaying letters and reuniting Letena with Kreiss.",
            "ja": "ヴェルジェに暮らすエゼキエルの妻であり、レティナの良き理解者（義姉）。クライスとレティナを結ぶ長い仲介イベントの要となる人物。",
            "vi": "Người vợ hiền hậu của Ezekiel và là chị dâu thân thiết của Letena tại thị trấn Verje. Bà giữ vai trò cầu nối then chốt trong chuỗi sự kiện gửi thư phức tạp giúp thu phục Letena về với Kreiss.",
        },
        "storyArc": {
            "en": "Appears during World Map Visit Events when entering Verje between chapters (MG1_GEVMSG10 after Map 7 & MG1_GEVMSG19) to relay Letena's letters.",
            "ja": "第7章クリア後などのワールドマップ立ち寄りイベント（ヴェルジェ訪問：GEVMSG10・GEVMSG19）にて手紙を仲介する。",
            "vi": "Xuất hiện khi ghé thị trấn Verje trên Bản đồ Thế giới giữa các chương (GEVMSG10 sau C7 & GEVMSG19) để chuyển thư giúp Letena.",
        },
        "endingNote": {
            "en": "Welcomes Ezekiel home safely to Verje once the war ends, glad to see Kreiss and Letena together.",
            "ja": "終戦後、無事に帰還したエゼキエルを迎え、クライスとレティナの行く末を見守った。",
            "vi": "Đón Ezekiel bình an trở về Verje sau ngày hòa bình và vui mừng chúc phúc cho Kreiss cùng Letena.",
        },
    },
    {
        "id": 1006,
        "portraitNum": 383,
        "isFemale": False,
        "name": {"en": "Count Tatus", "ja": "タトゥス公爵", "vi": "Công tước Tatous"},
        "origin": {"en": "Kingdom of Reeve", "ja": "リーヴェ王国", "vi": "Vương quốc Reeve"},
        "roleSummary": {
            "en": "Senior Nobleman of Reeve & Guardian of Princess Maeve",
            "ja": "リーヴェ王国の重臣・メーヴ王女の庇護者",
            "vi": "Đại công tước Reeve & Người bảo hộ Công chúa Maeve",
        },
        "biography": {
            "en": "Steadfast elder statesman of Reeve who survived the fall of the royal palace while sheltering Princess Maeve. When Runan liberates Rimne and Reeve, he formally greets the Liberation Army and entrusts Maeve to their care.",
            "ja": "リーヴェ王国滅亡後もメーヴ王女を守り抜いた忠義の重臣。リムネー市や王都の解放後、リュナン公子の功績を称えてメーヴ王女を託し、祖国再建を願う。",
            "vi": "Bậc lão thần trung nghĩa của Vương quốc Reeve, người đã bảo vệ Công chúa Maeve vượt qua biến cố mất nước. Khi Runan giải phóng Rimne và kinh đô Reeve, ông thay mặt hoàng tộc nghênh đón và gửi gắm công chúa.",
        },
        "storyArc": {
            "en": "Appears in the post-battle Reeve liberation cutscene after Map 35 (BM18, MB1_MB48) and the following World Map Interlude (MG1_GEVMSG33).",
            "ja": "第35章（BM18・リーヴェ解放）後の会話イベント（MB48）およびワールドマップ幕間33（GEVMSG33）にてメーヴ王女と共に登場。",
            "vi": "Xuất hiện trong cắt cảnh sau trận Chương 35 (BM18, MB1_MB48) và Sự kiện Bản đồ Thế giới tiếp theo (MG1_GEVMSG33) cùng Công chúa Maeve.",
        },
        "endingNote": {
            "en": "Helps rebuild Reeve's shattered court and restore order across the restored royal provinces.",
            "ja": "荒廃したリーヴェ王宮の復興と秩序の再建に尽力した。",
            "vi": "Góp sức trùng hưng triều chính Reeve và ổn định đời sống dân chúng sau chiến tranh.",
        },
    },
    {
        "id": 1008,
        "portraitNum": 385,
        "isFemale": False,
        "name": {"en": "Sir Albert", "ja": "騎士アルバート", "vi": "Hiệp sĩ Albert"},
        "origin": {"en": "Kingdom of Mahl", "ja": "マール王国", "vi": "Vương quốc Mahl"},
        "roleSummary": {
            "en": "Royal Knight of Mahl Serving Prince Richard",
            "ja": "リチャード王子に仕えるマールの騎士",
            "vi": "Kỵ sĩ Hoàng gia Mahl dưới trướng Hoàng tử Richard",
        },
        "biography": {
            "en": "Disciplined knight in Prince Richard's service who fights beside General Lawrence during the siege to retake Mahl Castle and escorts Lord Runan of Razelia to his audience with the prince.",
            "ja": "マール王国のリチャード王子に仕える忠実な騎士。ロレンス将軍と共に王城奪還戦を戦い抜き、救援に駆けつけたリュナンをリチャード王子の元へ案内する。",
            "vi": "Kỵ sĩ tận tụy dưới trướng Hoàng tử Richard của vương quốc Mahl. Ông sát cánh cùng Tướng Lawrence giành lại thành Mahl và làm cầu nối đón tiếp Runan vào yết kiến hoàng tử.",
        },
        "storyArc": {
            "en": "Appears during World Map Interludes between chapters around the siege and liberation of Mahl Castle (MG1_GEVMSG11 & MG1_GEVMSG20).",
            "ja": "各章合間のワールドマップ幕間（GEVMSG11・GEVMSG20）のマール王城奪還イベントにてリチャード王子の補佐として登場。",
            "vi": "Xuất hiện trong các sự kiện Bản đồ Thế giới giữa các chương xoay quanh chiến dịch giải phóng thành Mahl (MG1_GEVMSG11 & MG1_GEVMSG20).",
        },
        "endingNote": {
            "en": "Continues serving Mahl's royal court after the downfall of the Zoa Empire.",
            "ja": "ゾーア帝国崩壊後もマール王家の騎士として仕え続けた。",
            "vi": "Tiếp tục phụng sự vương thất Mahl sau ngày Đế chế Zoa sụp đổ.",
        },
    },
    {
        "id": 1009,
        "portraitNum": 370,
        "isFemale": False,
        "name": {"en": "Prince Ronald", "ja": "ロナルド王子", "vi": "Hoàng tử Ronald"},
        "origin": {"en": "Canaan / Imperial Faction", "ja": "カナン帝国", "vi": "Đế chế Canaan"},
        "roleSummary": {
            "en": "Imperial Commander Opposite Prince Richard at Mahl",
            "ja": "マール防衛を指揮した帝国側の公子",
            "vi": "Hoàng tử chỉ huy lực lượng đối đầu Richard tại Mahl",
        },
        "biography": {
            "en": "Noble commander overseeing the garrison at Mahl during Prince Richard's liberation assault. Seeing General Lawrence breach the western wall and the battle lost, he reluctantly orders his remaining forces to retreat.",
            "ja": "マール王都を占領・防衛していた帝国側の指揮官の一人。リチャード王子の猛攻とロレンス将軍の突破を受け、敗勢を悟って全軍に撤退を命じる。",
            "vi": "Vị chỉ huy quý tộc trấn giữ thành Mahl khi Hoàng tử Richard tổng phản công. Trước sức tiến công mãnh liệt làm vỡ tuyến phòng thủ phía tây, ông đành hạ lệnh rút toàn quân để bảo toàn lực lượng.",
        },
        "storyArc": {
            "en": "Appears once during a World Map Interlude between chapters commanding the opposing garrison at Mahl (MG1_GEVMSG20).",
            "ja": "ワールドマップ幕間イベント20（GEVMSG20）のマール攻防戦にて帝国側指揮官として一度だけ登場する。",
            "vi": "Xuất hiện một lần trong Sự kiện Bản đồ Thế giới 20 (MG1_GEVMSG20) khi chỉ huy quân đồn trú đối đầu Richard tại Mahl.",
        },
        "endingNote": {
            "en": "Retreats beyond Mahl as Richard reclaims the capital; his later fate goes unrecorded.",
            "ja": "マール陥落に伴い撤退して以降の消息は語られていない。",
            "vi": "Rút lui khỏi chiến trường sau khi thành Mahl thất thủ và không còn được sử sách nhắc tới về sau.",
        },
    },
    {
        "id": 1010,
        "portraitNum": 5,
        "isFemale": True,
        "rosterGroup": "named_no_portrait",
        "name": {"en": "Carina", "ja": "カリーナ", "vi": "Carina"},
        "origin": {"en": "Kingdom of Mahl / Senay", "ja": "マール／セネー", "vi": "Vương quốc Mahl / Senay"},
        "roleSummary": {
            "en": "Newlywed Wife of the Hunter Felip (Flit)",
            "ja": "マールの猟師フリッツの妻",
            "vi": "Vợ mới cưới của thợ săn Felip (Flit)",
        },
        "biography": {
            "en": "Newlywed wife of the Mahl hunter Felip (Flit), abducted on their wedding day by Governor Pyron in Senay. After Runan's army rescues Felip from execution, Carina welcomes him back safely and proudly sends him off to fight alongside the Liberation Army.",
            "ja": "結婚当日にセネー総督パイロンへ連れ去られ、処刑されかけた夫フリッツと共に解放軍へ救われた女性。無事に再会した後は、義憤に駆られリュナン軍への従軍を誓ったフリッツを誇らしく送り出す。",
            "vi": "Người vợ mới cưới của thợ săn Felip (Flit) xứ Mahl, bị Tổng trấn Pyron bắt cóc ngay trong ngày cưới tại Senay. Sau khi được quân Runan giải cứu khỏi pháp trường, Carina tự hào tiễn chồng lên đường gia nhập Quân Giải phóng.",
        },
        "storyArc": {
            "en": "Unused / Cut Story Event: Appears only in unreferenced cut-character recruitment dialogue MB1_MB69 (#65536) and cut pre-chapter scene MG1_GEVMSG05 (#22) for the cut hunter Flit; never triggers in normal gameplay.",
            "ja": "未使用／没イベント専用：没キャラ「フリッツ」の加入会話（MB69 #65536）および没幕間シーン（GEVMSG05 #22）にのみ登場し、通常プレイでは発生しません。",
            "vi": "Sự kiện bị cắt / chưa dùng: Chỉ xuất hiện trong thoại chiêu mộ nhân vật bị cắt Flit (MB1_MB69 #65536) và cảnh cắt MG1_GEVMSG05 (#22); không bao giờ xảy ra khi chơi bình thường.",
        },
        "endingNote": {
            "en": "Waits faithfully at home for Felip's promised return after the war.",
            "ja": "必ず帰ると誓ったフリッツの無事を祈りながら待ち続けた。",
            "vi": "Ở lại quê nhà chờ đợi ngày Felip bình an trở về như lời hứa.",
        },
    },
    {
        "id": 1011,
        "portraitNum": 4,
        "isFemale": True,
        "rosterGroup": "named_no_portrait",
        "name": {"en": "Luna", "ja": "ルナ", "vi": "Luna"},
        "origin": {"en": "Wandering Fortune-Teller", "ja": "各地を旅する星占い師", "vi": "Thầy bói du hành"},
        "roleSummary": {
            "en": "Fortune-Teller Reading Support Bonds for 1,000G",
            "ja": "1000Gで支援相性を占う星占い師",
            "vi": "Nữ chiêm tinh xem duyên hỗ trợ giá 1.000G",
        },
        "biography": {
            "en": "Cheerful wandering astrologer whose dialogue appears inside Map 19's script bank (MB1_MB32), offering to divine which ally shares a 'red string of fate' (support bond) with the visiting unit for 1,000 Gold—though her house tile is never wired up on any map in the finished game.",
            "ja": "第19章 (BM92) 用スクリプト（MB32）に収録されている陽気な星占い師。1000Gで支援相手を占う民家イベントの台詞が用意されているが、製品版のどのマップにもこの民家は接続されていない。",
            "vi": "Nữ chiêm tinh vui tính có lời thoại nằm trong tệp hội thoại của Chương 19 (MB1_MB32), nhận xem quẻ 'sợi tơ hồng định mệnh' (quan hệ Hỗ trợ) với giá 1.000 vàng — nhưng thực tế nhà của cô không được gắn vào bất kỳ ô nhà nào trên bản đồ trong bản phát hành.",
        },
        "storyArc": {
            "en": "Unused / Unlinked House Event (Map 19 Script Bank — MB1_MB32 #3–7): While entries #0–2 trigger at the 3 visitable houses during Map 19 (BM92), Luna's Fortune-Teller house (#3–7) is not linked to any house tile on Map 19 or any other map in the game.",
            "ja": "未接続／未使用の民家イベント（第19章スクリプト MB32 #3〜7）：同ファイル内の #0〜2 は第19章（BM92）の訪問可能な民家3軒で使われますが、ルナの占い館（#3〜7）は製品版マップ上のどの民家とも紐付いていません。",
            "vi": "Sự kiện nhà dân chưa gắn / bị cắt (nằm trong MB1_MB32 của Chương 19, cảnh #3–7): Trong khi cảnh #0–2 thuộc về 3 căn nhà có thể ghé thăm trong trận Chương 19 (BM92), nhà xem bói của Luna (#3–7) không gắn với bất kỳ ô nhà nào trên Chương 19 hay bản đồ nào khác.",
        },
        "endingNote": {
            "en": "Continues reading the stars and revealing destined bonds for travelers across Lieberia.",
            "ja": "戦乱が過ぎた後も、各地で迷える人々の運命の糸を占い続けた。",
            "vi": "Tiếp tục hành trình gieo quẻ xem duyên phận cho lữ khách khắp lục địa Lieberia.",
        },
    },
    {
        "id": 1012,
        "portraitNum": 546,
        "dialoguePortraitOnly": True,
        "isFemale": True,
        "name": {"en": "Martha", "ja": "マルタ", "vi": "Martha"},
        "origin": {"en": "Fort Balt Village (Map 18)", "ja": "バルト砦の村（第18章）", "vi": "Làng gần Pháo đài Balt (Chương 18)"},
        "roleSummary": {
            "en": "Mintz's Fiery Old Flame & Keeper of His Gear",
            "ja": "ミンツの旧知・彼の預かり物を守っていた女性",
            "vi": "Người cũ đanh đá của Mintz giữ hộ đồ quý",
        },
        "biography": {
            "en": "Outspoken acquaintance of the black knight Mintz who angrily chews him out for disappearing for months before begrudgingly tossing back the Canto Scroll she kept safe for him in Map 18 (Fort Balt).",
            "ja": "第18章（バルト砦）にて、数ヶ月ぶりにひょっこり現れた黒騎士ミンツを「ろくでなし！」と一喝しつつも、預かっていた再移動の書を手渡してくれる気風のいい女性。",
            "vi": "Người quen cũ thẳng tính của hắc kỵ sĩ Mintz. Dù mắng anh té tát vì bặt vô âm tín nhiều tháng trời, bà vẫn giữ gìn cẩn thận cuốn sách Canto Scroll anh gửi gắm và trao lại khi Mintz ghé nhà ở Chương 18.",
        },
        "storyArc": {
            "en": "House Visit During Map 18 (BM12): Appears when Mintz visits House (12, 12) during Map 18 (The Black Forest / Fort Balt) in MB1_MB17 #6, granting a Canto Scroll.",
            "ja": "第18章（BM12・黒い森）の戦闘中にミンツで民家 (12, 12) を訪問した際に発生（MB17 #6）。再移動の書を入手できます。",
            "vi": "Thăm nhà trong trận Chương 18 (BM12 — Rừng Đen): Xuất hiện khi cho Mintz vào thăm nhà tại tọa độ (12, 12) giữa trận Chương 18 (MB1_MB17 #6), nhận được Canto Scroll.",
        },
        "endingNote": {
            "en": "Continues her quiet village life after seeing Mintz off—still grumbling about his nerve.",
            "ja": "颯爽と去っていったミンツに愚痴をこぼしながらも、村で平穏に暮らした。",
            "vi": "Ở lại ngôi làng yên bình sinh sống, thỉnh thoảng vẫn cằn nhằn mỗi khi nhắc đến cái tên Mintz.",
        },
    },
    {
        "id": 1013,
        "portraitNum": 41,
        "isFemale": False,
        "name": {"en": "Dance Master", "ja": "踊りの師匠", "vi": "Bậc thầy vũ đạo"},
        "origin": {"en": "Welt / Harbor Troupe Underworld", "ja": "ウェルト周辺・興行一座", "vi": "Vùng Welt / Gánh hát ngầm"},
        "roleSummary": {
            "en": "Unscrupulous Theater Boss Who Captures Plum",
            "ja": "プラムを連れ去り踊らせようとした一座の男",
            "vi": "Ông chủ gánh hát gian xảo bắt cóc Plum",
        },
        "biography": {
            "en": "Greedy underworld theater impresario who lures young runaways like Plum, Lyria, and Juni with false kindness to force them onto his stage. He tries to intimidate Plum into dancing until Barts and the Liberation Army rescue her.",
            "ja": "甘い言葉で街娘やプラム、リーリエ、ユニらを誘い出して自らの芝居小屋で働かせようとする悪徳興行主。プラムを脅して踊らせようとしたところをバーツらに阻止される。",
            "vi": "Tên bầu sô gánh hát xảo quyệt chuyên dùng lời đường mật dụ dỗ các cô gái trẻ như Plum, Lyria hay Juni nhằm ép lên sân khấu mua vui. Hắn cưỡng ép Plum luyện múa cho tới khi bị Barts và quân giải phóng chặn đứng.",
        },
        "storyArc": {
            "en": "House Visits During Maps 10–18 & Interludes: Triggers during house/town events on Map 10 (BM10), Map 14 (BM55 House (8, 8) kidnapping Plum), Map 17 (BM11), Map 18 (BM12), and World Map Interlude 64 (MG1_GEVMSG64).",
            "ja": "戦闘中の民家訪問・拠点イベント：第10章 (BM10)、第14章 (BM55・民家(8,8)のプラム誘拐)、第17章 (BM11)、第18章 (BM12)、および幕間64 (GEVMSG64) に登場。",
            "vi": "Thăm nhà giữa trận & Sự kiện: Xuất hiện trong các sự kiện nhà dân tại Chương 10 (BM10), Chương 14 (BM55 nhà (8,8) bắt cóc Plum), Chương 17 (BM11), Chương 18 (BM12) và Sự kiện Bản đồ 64 (GEVMSG64).",
        },
        "endingNote": {
            "en": "Thwarted from exploiting Plum and the other girls thanks to Barts and Holmes's company.",
            "ja": "バーツやホームズ隊の介入により悪事は挫かれ、少女たちは無事に守り抜かれた。",
            "vi": "Âm mưu trục lợi bị Barts và đội quân của Holmes phá tan, giúp các cô gái thoát khỏi kiếp ép buộc.",
        },
    },
    {
        "id": 1014,
        "portraitNum": 247,
        "isFemale": False,
        "rosterGroup": "named_no_portrait",
        "name": {"en": "Boyce", "ja": "ボイス", "vi": "Boyce"},
        "origin": {"en": "Verje / Mercenary Guild", "ja": "ヴェルジェの傭兵", "vi": "Lính đánh thuê tại Verje"},
        "roleSummary": {
            "en": "Hired Mercenary Swordsman Specializing in Speed",
            "ja": "素早い剣技を売りにする雇われ傭兵",
            "vi": "Kiếm sĩ đánh thuê chuyên kiếm pháp tốc độ",
        },
        "biography": {
            "en": "Cocky freelance mercenary swordsman Runan encounters during the Verje recruitment event. Introducing himself as a specialist in lightning-fast sword arts, he stands among the sell-swords seeking a contract.",
            "ja": "ヴェルジェのイベントでリュナンに名乗りを上げる雇われの傭兵剣士。「スピードを活かした剣の技」を自負し、腕利きを求める主人に自らを売り込む。",
            "vi": "Kiếm sĩ đánh thuê tự do xuất hiện trước Runan trong sự kiện tại Verje. Tự hào với kiếm pháp tốc độ chớp nhoáng, anh tìm cách chào mời kỹ năng chiến đấu của mình cho quân đội đang cần nhân lực.",
        },
        "storyArc": {
            "en": "Unused / Cut Candidate in Post-Map 2 Event (MB1_MB22 #7): While MB1_MB22 is the Verje recruitment choice event triggered after clearing Map 2 (BM02) for Narron/Luca/Lee/Ezekiel, Boyce (#7) is an unselectable leftover candidate never offered to the player.",
            "ja": "第2章 (BM02) クリア後のヴェルジェ仲間選択イベント（MB22）内の没候補（#7）：同イベントの本編選択肢はナロン・ルカ・リー・エゼキエルの4名で、ボイスは実際には選べない未使用候補です。",
            "vi": "Ứng viên bị cắt trong Sự kiện sau Chương 2 (MB1_MB22 #7): Sự kiện chọn quân tại Verje sau Chương 2 (BM02) chỉ cho chọn Narron/Luca/Lee/Ezekiel; thoại của Boyce (#7) là phương án bị cắt không thể chọn.",
        },
        "endingNote": {
            "en": "Continues taking mercenary contracts across the borderlands.",
            "ja": "その後も各地を巡る傭兵として剣を振るい続けた。",
            "vi": "Tiếp tục cuộc đời kiếm sĩ đánh thuê phiêu bạt khắp các vùng biên ải.",
        },
    },
    {
        "id": 1015,
        "portraitNum": 365,
        "isFemale": False,
        "name": {"en": "Dojo Master", "ja": "道場師範", "vi": "Chưởng môn võ đường"},
        "origin": {"en": "Il Village Martial Dojos", "ja": "イルの村の道場", "vi": "Các Võ đường Làng Il"},
        "roleSummary": {
            "en": "Grandmaster Teaching the Secret Saint Sword Techniques",
            "ja": "聖剣の秘技（地聖・竜聖・天聖など）を授ける道場師範",
            "vi": "Sư phụ truyền thụ các Tuyệt kỹ Kiếm Thánh bí truyền",
        },
        "biography": {
            "en": "Revered martial grandmaster who maintains a training dojo dedicated to passing down rare combat mastery—teaching Earth Saint, Dragon Saint, Sky Saint, and other elite personal skills to warriors who prove their worth.",
            "ja": "武の求道者のための道場を営む老師範。地聖・竜聖・天聖・暗黒聖など、失われつつある数々の聖剣の奥義を素質ある戦士たちに伝授してくれる重要人物。",
            "vi": "Vị tôn sư võ học ẩn cư gìn giữ các bí kỹ chiến đấu thất truyền. Ông sẵn sàng truyền thụ những kỹ năng thượng thừa như Địa Thánh, Long Thánh, Thiên Thánh... cho những chiến binh xứng đáng ghé thăm võ đường.",
        },
        "storyArc": {
            "en": "House Visits During Map 30 (BM76 — Village of Il): Appears inside each of the 9 Skill Dojo houses during Map 30 (MB1_MB129) to teach one secret skill once per house.",
            "ja": "第30章（BM76・イルの村）の戦闘中における9軒のスキル道場訪問イベント（MB129）に登場し、各道場1回限りで奥義を伝授します。",
            "vi": "Thăm Võ đường trong trận Chương 30 (BM76 — Làng Il): Xuất hiện bên trong cả 9 ngôi nhà Võ đường (MB1_MB129) khi cho nhân vật ghé thăm trong trận để truyền thụ bí kỹ (mỗi nhà 1 lần).",
        },
        "endingNote": {
            "en": "Preserves the ancient Saint martial arts at his dojo for future generations of knights.",
            "ja": "道場に留まり、後進の戦士たちへ古の秘技を伝え続けた。",
            "vi": "Tiếp tục lưu truyền tinh hoa võ học cổ đại cho các thế hệ hiệp sĩ đời sau.",
        },
    },
]

# Corrected tri-lingual names for previously mislabeled story portrait speakers
# Format: portrait_num -> {"name": {...}, "char_id": int | None, "exclude": set[(file_id, record_id)], "override_in": ...}
FIXED_PORTRAIT_SPEAKERS: dict[int, dict[str, Any]] = {
    22: {
        "name": {"en": "Admiral Vals", "ja": "ヴァルス提督", "vi": "Đô đốc Vals"},
        "charId": 1003,
    },
    367: {
        "name": {"en": "Bishop Law", "ja": "ロウ司祭", "vi": "Tư tế Law"},
        "charId": 1004,
        # MB1_MB146 rec=5 is a Granada townsman ("Hey gramps, I can't find Krishna anywhere")
        "exclude": {("MB1_MB146", 5)},
        "excludeName": {"en": "Harbor Elder", "ja": "港の老人", "vi": "Cụ già bến cảng"},
    },
    383: {
        "name": {"en": "Count Tatus", "ja": "タトゥス公爵", "vi": "Công tước Tatous"},
        "charId": 1006,
    },
    393: {
        "name": {"en": "Mayor of Rimne", "ja": "リムネー市長", "vi": "Thị trưởng Rimne"},
        "charId": None,
    },
    546: {
        "name": {"en": "Martha", "ja": "マルタ", "vi": "Martha"},
        "charId": 1012,
    },
}

# Title substring replacements for dialogues/index.json and dialogue file headers
TITLE_REPLACEMENTS: dict[str, list[tuple[str, str]]] = {
    "en": [
        ("Fleet Captain", "Bishop Law"),
        ("Royal Envoy", "Count Tatus"),
        ("Royal Advisor", "Mayor of Rimne"),
    ],
    "ja": [
        ("船長", "ロウ司祭"),
        ("王室使者", "タトゥス公爵"),
        ("王室参謀", "リムネー市長"),
    ],
    "vi": [
        ("Thuyền trưởng", "Tư tế Law"),
        ("Sứ giả hoàng gia", "Công tước Tatous"),
        ("Cố vấn hoàng gia", "Thị trưởng Rimne"),
    ],
}


def extract_portrait_num(turn: dict[str, Any]) -> int | None:
    """Return integer portrait ID from speakerPortraitId or portraitPath."""
    pid = turn.get("speakerPortraitId")
    if isinstance(pid, int):
        return pid
    if isinstance(pid, str):
        m = re.search(r"(\d+)", pid)
        if m:
            return int(m.group(1))
    pp = turn.get("portraitPath") or ""
    m = EF_NUM_RE.search(pp) or BF_NUM_RE.search(pp)
    return int(m.group(1)) if m else None


def clean_preview(text: str, limit: int = 100) -> str:
    return re.sub(r"\s+", " ", (text or "").replace("\n", " ")).strip()[:limit]


def apply_title_fixes(title_obj: dict[str, str] | None) -> bool:
    if not isinstance(title_obj, dict):
        return False
    changed = False
    for lang, pairs in TITLE_REPLACEMENTS.items():
        val = title_obj.get(lang, "")
        new_val = val
        for old, new in pairs:
            if old in new_val:
                new_val = new_val.replace(old, new)
        if new_val != val:
            title_obj[lang] = new_val
            changed = True
    return changed


def build_npc_record(
    spec: dict[str, Any],
    dialogue_refs: list[dict[str, Any]],
    notable_quotes: list[dict[str, Any]],
) -> dict[str, Any]:
    num = spec["portraitNum"]
    bf_id = f"BF{num:03d}"
    ef_id = f"EF{num:03d}"
    bf_path = f"assets/sprites/portraits_bf/{bf_id}.webp"
    ef_path = f"assets/sprites/portraits/{ef_id}/portrait.webp"

    dialogue_only = bool(spec.get("dialoguePortraitOnly"))
    if not dialogue_only and not (STATIC_DIR / bf_path).exists():
        raise FileNotFoundError(f"Missing portrait: {bf_path}")
    if not (STATIC_DIR / ef_path).exists():
        raise FileNotFoundError(f"Missing talk portrait: {ef_path}")

    ef_entry = {
        "id": ef_id,
        "path": ef_path,
        "label": {
            "en": "Dialogue Portrait",
            "ja": "会話顔グラ",
            "vi": "Chân dung hội thoại",
        },
        "source": "IE1",
    }
    portraits = (
        [ef_entry]
        if dialogue_only
        else [
            {
                "id": bf_id,
                "path": bf_path,
                "label": {
                    "en": "Status Portrait",
                    "ja": "ステータス顔",
                    "vi": "Chân dung trạng thái",
                },
                "source": "EM1",
            },
            ef_entry,
        ]
    )

    lore_obj: dict[str, Any] = {
        "origin": spec["origin"],
        "roleSummary": spec["roleSummary"],
        "biography": spec["biography"],
        "storyArc": spec["storyArc"],
        "endingNote": spec["endingNote"],
        "notableQuotes": notable_quotes,
    }
    if CHARACTER_FACTS.get(spec["id"]):
        lore_obj["facts"] = CHARACTER_FACTS[spec["id"]]

    return {
        "id": spec["id"],
        "name": spec["name"],
        "role": "npc",
        "rosterGroup": spec.get("rosterGroup", "npc"),
        "isPlayable": False,
        "isPortraitOnlyNpc": True,
        "isFemale": spec["isFemale"],
        "rosterOrder": None,
        "portraitId": ef_id if dialogue_only else bf_id,
        "portraitPath": ef_path if dialogue_only else bf_path,
        "talkPortraitPath": ef_path,
        "portraits": portraits,
        "mapSpriteId": None,
        "mapSpritePath": None,
        "mapSpriteMetaPath": None,
        "titles": [],
        "defaultClassId": None,
        "baseLevel": None,
        "baseStats": None,
        "maxHpCap": 60,
        "luckCap": 30,
        "movCap": 12,
        "innateSkillIds": [],
        "promotionSkills": [],
        "startingWeapons": [],
        "startingItems": [],
        "appearances": [],
        "dialogueRefs": dialogue_refs,
        "growths": None,
        "conditionalSkills": [],
        "promotion": None,
        "joinInfo": None,
        "walkthrough": None,
        "lore": lore_obj,
    }


def main() -> None:
    npc_by_pnum = {spec["portraitNum"]: spec for spec in STORY_NPCS}
    npc_by_id = {spec["id"]: spec for spec in STORY_NPCS}

    # 1. Update dialogues/index.json titles where fixed speaker names appear
    dlg_index = json.loads(DLG_INDEX_PATH.read_text("utf-8"))
    index_changed = False
    file_order: list[str] = []
    for item in dlg_index:
        file_order.append(item["id"])
        if apply_title_fixes(item.get("title")):
            index_changed = True
    if index_changed:
        DLG_INDEX_PATH.write_text(
            json.dumps(dlg_index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    # 2. Scan and update all dialogue files: link speakerCharId and fix speaker names
    refs_by_npc: dict[int, list[dict[str, Any]]] = {spec["id"]: [] for spec in STORY_NPCS}
    quote_candidates: dict[int, list[dict[str, Any]]] = {spec["id"]: [] for spec in STORY_NPCS}

    dlg_files_by_id = {p.stem: p for p in DLG_DIR.glob("*.json")}
    ordered_fids = [fid for fid in file_order if fid in dlg_files_by_id] + sorted(
        fid for fid in dlg_files_by_id if fid not in file_order
    )

    updated_files = 0
    for fid in ordered_fids:
        fpath = dlg_files_by_id[fid]
        data = json.loads(fpath.read_text("utf-8"))
        changed = apply_title_fixes(data.get("title"))

        file_title = data.get("title") or {"en": fid, "ja": fid, "vi": fid}
        file_name = data.get("file") or f"{fid}.MES"

        for entry in data.get("entries", []):
            rec_id = entry.get("recordId", 0)
            sc_idx = entry.get("index", 0)
            is_meta = bool(entry.get("isMetadata"))

            first_turn_by_npc: dict[int, dict[str, Any]] = {}

            for turn in entry.get("turns", []):
                pnum = extract_portrait_num(turn)
                if pnum is None:
                    continue

                # Apply speaker name / exclusion fixes
                fix = FIXED_PORTRAIT_SPEAKERS.get(pnum)
                target_npc_id: int | None = None

                if fix:
                    excluded = (fid, rec_id) in fix.get("exclude", set())
                    desired_name = fix["excludeName"] if excluded else fix["name"]
                    desired_cid = None if excluded else fix["charId"]
                    if turn.get("speakerName") != desired_name:
                        turn["speakerName"] = dict(desired_name)
                        changed = True
                    if turn.get("speakerCharId") != desired_cid:
                        turn["speakerCharId"] = desired_cid
                        changed = True
                    target_npc_id = desired_cid
                elif pnum in npc_by_pnum:
                    spec = npc_by_pnum[pnum]
                    # EF005 is shared between Celine (#262 in MB18/MB19) and Carina (#1010 in MB1_MB69)
                    if pnum == 5:
                        if fid == "MB1_MB69" and turn.get("speakerCharId") in (None, spec["id"]):
                            if turn.get("speakerCharId") != spec["id"]:
                                turn["speakerCharId"] = spec["id"]
                                changed = True
                            target_npc_id = spec["id"]
                    else:
                        if turn.get("speakerCharId") in (None, spec["id"]):
                            if turn.get("speakerCharId") != spec["id"]:
                                turn["speakerCharId"] = spec["id"]
                                changed = True
                            target_npc_id = spec["id"]

                if target_npc_id and not is_meta:
                    if target_npc_id not in first_turn_by_npc:
                        first_turn_by_npc[target_npc_id] = turn
                    txt = turn.get("text") or {}
                    en_txt = (txt.get("en") or "").strip()
                    if len(en_txt) >= 28 and (txt.get("ja") or "").strip() and (txt.get("vi") or "").strip():
                        quote_candidates[target_npc_id].append(
                            {
                                "fileId": fid,
                                "sceneId": rec_id,
                                "context": {
                                    "en": f"{file_title.get('en', fid)} — Scene #{rec_id}",
                                    "ja": f"{file_title.get('ja', fid)} — シーン #{rec_id}",
                                    "vi": f"{file_title.get('vi', fid)} — Cảnh #{rec_id}",
                                },
                                "text": {
                                    "en": en_txt,
                                    "ja": (txt.get("ja") or "").strip(),
                                    "vi": (txt.get("vi") or "").strip(),
                                },
                            }
                        )

            for nid, fturn in first_turn_by_npc.items():
                txt = fturn.get("text") or {}
                refs_by_npc[nid].append(
                    {
                        "fileId": fid,
                        "file": file_name,
                        "title": file_title,
                        "recordId": rec_id,
                        "sceneIndex": sc_idx,
                        "preview": {
                            "en": clean_preview(txt.get("en", "")),
                            "ja": clean_preview(txt.get("ja", "")),
                            "vi": clean_preview(txt.get("vi", "")),
                        },
                    }
                )

        if changed:
            fpath.write_text(
                json.dumps(data, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
            updated_files += 1

    # 3. Pick up to 3 distinct notable quotes per Story NPC
    quotes_by_npc: dict[int, list[dict[str, Any]]] = {}
    for nid, cands in quote_candidates.items():
        picked: list[dict[str, Any]] = []
        seen_scenes: set[tuple[str, int]] = set()
        # Prefer richer/medium-length lines (50..240 chars) from distinct scenes
        ranked = sorted(
            cands,
            key=lambda q: (
                0 if 50 <= len(q["text"]["en"]) <= 240 else 1,
                -min(len(q["text"]["en"]), 200),
            ),
        )
        for q in ranked:
            key = (q["fileId"], q["sceneId"])
            if key in seen_scenes:
                continue
            seen_scenes.add(key)
            picked.append(q)
            if len(picked) >= 3:
                break
        if not picked and cands:
            picked.append(cands[0])
        quotes_by_npc[nid] = picked

    # 4. Update animations.json portraitAnims names & charId for story NPCs
    anims = json.loads(ANIMS_PATH.read_text("utf-8"))
    anims_changed = False
    for pa in anims.get("portraitAnims", []):
        m = EF_NUM_RE.search(pa.get("id", ""))
        if not m:
            continue
        pnum = int(m.group(1))
        if pnum in FIXED_PORTRAIT_SPEAKERS:
            fix = FIXED_PORTRAIT_SPEAKERS[pnum]
            if pa.get("characterName") != fix["name"]:
                pa["characterName"] = dict(fix["name"])
                anims_changed = True
            if pa.get("charId") != fix["charId"]:
                pa["charId"] = fix["charId"]
                anims_changed = True
        elif pnum in npc_by_pnum and pnum != 5:  # EF005 is shared (Celine / Carina)
            spec = npc_by_pnum[pnum]
            if pa.get("charId") != spec["id"]:
                pa["charId"] = spec["id"]
                anims_changed = True
    if anims_changed:
        ANIMS_PATH.write_text(
            json.dumps(anims, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    # 5. Update static/data/characters.json:
    #    - strip existing >= 1001
    #    - reclassify #228 Civilian out of npc
    #    - remap UDATA -> BMxx using ground-truth UDATA_TO_BM_MAP & deduplicate appearances
    #    - append 1001..1015 Story NPCs
    wt_data = json.loads(WALKTHROUGH_PATH.read_text("utf-8"))
    wt_title_by_map = {
        ch["mapId"]: ch["title"]
        for ch in wt_data.get("chapters", [])
        if ch.get("mapId") and isinstance(ch.get("title"), dict)
    }
    maps_idx = json.loads(MAPS_INDEX_PATH.read_text("utf-8"))
    bm_order = {
        m["mapId"]: (m["chapterOrder"] if m.get("chapterOrder") is not None else 999)
        for m in maps_idx
        if m.get("mapId")
    }

    chars = json.loads(CHARS_PATH.read_text("utf-8"))
    base_chars = [c for c in chars if int(c["id"]) < 1001]
    raw_app_total = 0
    dedup_app_total = 0
    NON_ENEMY_NPC_IDS = {79, 80, 81, 127, 129, 179, 252, 253}
    for bc in base_chars:
        if bc["id"] == 228:
            bc["rosterGroup"] = "common_enemy"
        elif bc["id"] in NON_ENEMY_NPC_IDS:
            bc["role"] = "npc"
            bc["rosterGroup"] = "npc"
        apps = bc.get("appearances") or []
        raw_app_total += len(apps)
        dedup_map: dict[tuple[str, int, int], dict[str, Any]] = {}
        for ap in apps:
            uf = str(ap.get("file", "")).upper()
            ap_copy = dict(ap)
            new_bm = UDATA_TO_BM_MAP[uf] if uf in UDATA_TO_BM_MAP else ap_copy.get("mapId")
            ap_copy["mapId"] = new_bm
            if new_bm and new_bm in wt_title_by_map:
                ap_copy["chapterTitle"] = wt_title_by_map[new_bm]
            elif new_bm:
                ap_copy["chapterTitle"] = {
                    "en": f"Map {new_bm}",
                    "ja": f"マップ {new_bm}",
                    "vi": f"Bản đồ {new_bm}",
                }
            dk = (ap_copy.get("mapId") or uf, int(ap_copy.get("classId") or 0), int(ap_copy.get("level") or 0))
            prev = dedup_map.get(dk)
            if prev is None or len(ap_copy.get("items") or []) > len(prev.get("items") or []):
                dedup_map[dk] = ap_copy
        sorted_apps = sorted(
            dedup_map.values(),
            key=lambda a: (
                0 if a.get("mapId") else 1,
                bm_order.get(a.get("mapId") or "", 999),
                str(a.get("file", "")),
                int(a.get("level") or 0),
            ),
        )
        bc["appearances"] = sorted_apps
        dedup_app_total += len(sorted_apps)
    print(f"Appearances remapped & deduplicated across {len(base_chars)} ROM units: {raw_app_total} -> {dedup_app_total}.")
    new_npcs = [
        build_npc_record(spec, refs_by_npc[spec["id"]], quotes_by_npc.get(spec["id"], []))
        for spec in STORY_NPCS
    ]
    merged_chars = base_chars + new_npcs
    CHARS_PATH.write_text(
        json.dumps(merged_chars, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(
        f"Synced {len(new_npcs)} portrait-only Story NPCs (#1001..#1015); "
        f"total characters={len(merged_chars)}, updated dialogue files={updated_files}, "
        f"index_changed={index_changed}, anims_changed={anims_changed}."
    )
    for npc in new_npcs:
        print(
            f"  #{npc['id']} {npc['name']['en']} ({npc['portraitId']}): "
            f"refs={len(npc['dialogueRefs'])}, quotes={len(npc['lore']['notableQuotes'])}"
        )


if __name__ == "__main__":
    main()
