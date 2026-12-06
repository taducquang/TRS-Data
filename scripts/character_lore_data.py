"""ROM-grounded tri-lingual (EN / JA / VI) character lore & dialogue quote builder for TearRing Saga."""

from __future__ import annotations

import json
import pathlib
import re
from pathlib import Path
from typing import Any

# Each playable hero entry:
#   charId -> (origin_tuple, role_tuple, bio_tuple, arc_tuple, ending_tuple)
# where each tuple is (en, ja, vi).
PLAYABLE_LORE: dict[int, tuple[tuple[str, str, str], tuple[str, str, str], tuple[str, str, str], tuple[str, str, str], tuple[str, str, str]]] = {
    1: (
        ("Kingdom of Reeve / Duchy of Razelia", "リーヴェ王国・ラゼリア公国", "Vương quốc Reeve / Công quốc Razelia"),
        ("Heir to Razelia & Commander of the Liberation Army", "ラゼリアの公子・解放軍総大将", "Công tử Razelia & Tổng chỉ huy Quân Giải phóng"),
        (
            "Son of Duke Gramud of Razelia and rightful heir to the house of Reeve. After the Zoa Empire and its Canaan allies shattered his homeland, Runan escaped with Holmes across the sea and spent a year defending Port Granada before sailing to Welt to rebuild an army.",
            "ラゼリア公グラムドの息子にしてリーヴェ王家の正統な血を引く若き公子。ゾーア帝国とカナン軍の侵攻で祖国を失い、親友ホームズらとグラナダ港を一年間守り抜いたのちウェルト島へ渡って反攻の機会を窺う。",
            "Con trai của Công tước Gramud xứ Razelia và là người thừa kế chính thống của dòng tộc Reeve. Sau khi Đế quốc Zoa và quân Canaan tàn phá cố quốc, Runan cùng Holmes cố thủ cảng Granada suốt một năm trước khi vượt biển sang Welt gây dựng lại lực lượng giải phóng."
        ),
        (
            "Leads the primary Liberation Army campaign from Map 1 at Port Saura through Welt, Salia, Reeve, Canaan, and the final convergence against Gerxel.",
            "第1章のサウル港上陸からウェルト解放、サリア・リーヴェ・カナン進軍、そして第40章の邪神ガーゼル決戦まで解放軍本隊を率いる主人公。",
            "Dẫn dắt cánh quân chính từ Chương 1 tại cảng Saura qua các chiến trường Welt, Salia, Reeve, Canaan cho tới trận quyết chiến cuối cùng chống lại Tà thần Gerxel."
        ),
        (
            "Reclaims the throne of Reeve and ushers in a peaceful era across Lieberia alongside his trusted retainers.",
            "リーヴェの王座を復興し、忠実な仲間たちと共にリベリア大陸の平和な新時代を築いた。",
            "Khôi phục ngai vàng Vương quốc Reeve và mở ra kỷ nguyên hòa bình mới cho toàn lục địa Lieberia."
        ),
    ),
    2: (
        ("Port Granada / Reeve Coast", "グラナダ港", "Cảng Granada"),
        ("Veteran Privateer & Sworn Protector", "グラナダのベテラン海賊・忠義の斧使い", "Hải tặc kỳ cựu xứ Granada & Chiến binh hộ vệ"),
        (
            "A gruff yet deeply loyal privateer from Port Granada who answered Holmes's request to escort Runan to safety. Preferring heavy axes in battle, he treats the young lords like family and rarely backs down from a tough fight.",
            "ホームズの依頼でリュナンの護衛を務めたグラナダ港の豪快な海賊。巨大な斧を振るう剛腕の戦士であり、若いリュナンやホームズを家族のように支え続ける義理堅い兄貴分。",
            "Một cướp biển dày dạn kinh nghiệm vùng Granada nhận lời Holmes hộ tống Runan vượt biển an toàn. Dù vẻ ngoài thô ráp và ưa dùng trọng rìu, ông cực kỳ trung nghĩa và luôn che chở các chiến hữu trẻ tuổi."
        ),
        (
            "Deploys right beside Runan on Turn 1 of Map 1 in Welt, offering essential early-game durability and high-might axe swings.",
            "第1章開始時からリュナンの側で出撃し、序盤の貴重な前衛壁役・斧火力として解放軍を支える。",
            "Xuất trận ngay đầu Chương 1 tại Welt bên cạnh Runan, đóng vai trò tiên phong chịu đòn và gây sát thương rìu chủ lực giai đoạn đầu."
        ),
        (
            "Returns to Granada's seas as a respected captain guarding merchant lanes in peacetime.",
            "戦後はグラナダの海へ戻り、平和な航路を守る尊敬される船長として暮らした。",
            "Sau chiến tranh, ông trở về vùng biển Granada làm vị thuyền trưởng được kính trọng bảo vệ các tuyến hàng hải."
        ),
    ),
    3: (
        ("Duchy of Razelia", "ラゼリア公国", "Công quốc Razelia"),
        ("Earnest Knight of Razelia", "真面目なラゼリア騎士", "Kỵ sĩ nghiêm cẩn xứ Razelia"),
        (
            "One of two loyal Razelian squires who followed Runan through the fall of Granada into exile in Welt. Thoughtful and disciplined where Arkis is impulsive, he holds a quiet torch for Letena of Selba.",
            "祖国の陥落からリュナンに従い続けた二人の若きラゼリア騎士の一人。直情径行なアーキスの良き相棒であり、落ち着きある性格の裏にレティーナへの一途な想いを秘める。",
            "Một trong hai kỵ sĩ trẻ xứ Razelia theo chân Runan từ lúc cố quốc sụp đổ tới ngày tị nạn tại Welt. Điềm đạm và kỷ luật hơn hẳn người bạn Arkis, anh luôn ấp ủ tình cảm sâu sắc dành cho Letena."
        ),
        (
            "Starts with Runan on Map 1 and unlocks the intricate Letena recruitment chain (leading to a choice between Letena or Rebecca on Map 25).",
            "第1章の初期配置から参戦。長いレティーナ加入イベントの鍵を握り、第25章での仲間分岐に直結する。",
            "Khởi đầu cùng Runan từ Chương 1 và là mắt xích then chốt trong chuỗi sự kiện chiêu mộ Letena tại Chương 25."
        ),
        (
            "Serves Razelia's reconstruction and watches over the quiet frontier villages if Letena stays by his side.",
            "戦後はラゼリアの復興に尽力し、レティーナ生存時には彼女と共に穏やかな日々を歩んだ。",
            "Phục vụ công cuộc tái thiết Razelia và sống cuộc đời bình yên bên Letena nếu chuỗi sự kiện hoàn thành."
        ),
    ),
    4: (
        ("Duchy of Razelia", "ラゼリア公国", "Công quốc Razelia"),
        ("Bold Knight of Razelia", "熱血漢のラゼリア騎士", "Kỵ sĩ nhiệt huyết xứ Razelia"),
        (
            "Kreiss's childhood friend and fellow Razelian cavalryman. Bold, flirtatious, and fiercely protective of his comrades, Arkis cares deeply for Lina, whose family stayed behind on the occupied mainland.",
            "クライスの幼馴染であるラゼリアの槍騎士。陽気でお調子者な一面もあるが仲間想いで、本土に残された幼馴染リィナの安否を何よりも案じている。",
            "Bạn thuở nhỏ của Kreiss và là kỵ sĩ thương cận vệ của Runan. Bộc trực, sôi nổi nhưng hết lòng vì đồng đội, Arkis luôn canh cánh nỗi lo cho cô bạn gái Lina còn mắc kẹt tại đại lục."
        ),
        (
            "Starts with Runan on Map 1 and must later cross into Runan's Map 26A/B party to rescue and recruit Lina.",
            "第1章から初期参戦。第26章A/Bで捕らわれたリィナを救出するため、第2回部隊編成でリュナン隊へ残す必要がある。",
            "Xuất trận từ Chương 1 và bắt buộc có mặt trong đội Runan ở Chương 26A/B để giải cứu và chiêu mộ Lina."
        ),
        (
            "Rebuilds Razelia's knightly order and fulfills his promise to Lina once peace returns to Reeve.",
            "戦後はラゼリア騎士団の再建を担い、平和となったリーヴェでリィナとの約束を果たした。",
            "Tái lập kỵ sĩ đoàn Razelia và thực hiện lời hứa trọn đời bên Lina khi hòa bình trở lại."
        ),
    ),
    5: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Princess of the House of Welt", "ウェルト王国の王女", "Công chúa Vương quốc Welt"),
        (
            "Younger daughter of King Raphael and Queen Liza of Welt. Though sheltered at court, she takes up arms with courage when imperial intrigue and brigands threaten her kingdom, inspiring her knights across every battle.",
            "ウェルト王ロファールとリーザ王妃の娘。宮廷育ちの可憐な王女ながら、祖国の危機に自ら剣を取って立ち向かう芯の強さと周囲を鼓舞するカリスマを持つ。",
            "Công chúa của Vua Raphael và Vương hậu Liza xứ Welt. Dù lớn lên trong hoàng cung êm ấm, nàng vẫn quả cảm cầm kiếm sát cánh cùng Quân Giải phóng và truyền cảm hứng mạnh mẽ cho toàn quân."
        ),
        (
            "Auto-joins alongside her sworn guard Kate on Turn 1 of Map 1, providing rare Charisma aura support and two possible pegasus/wyvern promotion quests.",
            "第1章1ターン目にケイトと共に加入。貴重なスキル「カリスマ」を持ち、ペガサスナイト・ドラゴンナイトへの二段階昇格イベントを備える。",
            "Tự động gia nhập ở Lượt 1 Chương 1 cùng Kate, sở hữu hào quang Charisma quý giá và chuỗi thăng cấp hai nấc lên Pegasus/Wyvern Knight."
        ),
        (
            "Succeeds to Welt's stewardship alongside her reunited parents and strengthens the alliance with Reeve.",
            "戦後は両親と再会してウェルト王家を支え、リーヴェとの末永い同盟関係を築いた。",
            "Đoàn tụ cùng Quốc vương và Vương hậu xứ Welt, giữ vững mối bang giao bền chặt với Reeve."
        ),
    ),
    6: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Sworn Shield of Princess Sasha", "サーシャ王女の護衛騎士", "Nữ kỵ sĩ hộ vệ Công chúa Sasha"),
        (
            "A composed, duty-bound Bow Knight serving in Princess Sasha's personal guard. Unknown to most of the army, she harbors lingering feelings for Zieg, the dark knight who joined Runan at the Mars shrine.",
            "サーシャ王女の身の回りを警護する沈着冷静な弓騎士。任務に忠実な裏で、かつての戦友でありマルス神殿で合流した黒騎士ジークへ複雑な想いを抱き続けている。",
            "Nữ Cung Kỵ Sĩ điềm tĩnh giữ trọng trách bảo vệ Công chúa Sasha. Phía sau vẻ ngoài nghiêm trang vì nghĩa vụ là mối tình trắc trở dành cho hắc kỵ sĩ Zieg."
        ),
        (
            "Joins on Turn 1 of Map 1 with Sasha; depending on which squad she enters at Lazeria, she triggers a critical late-game rescue arc on Map 38 or Map 39.",
            "第1章1ターン目にサーシャと共に参戦。最終分岐での所属部隊に応じ、第38章または第39章でジークを巡る重要な救出イベントが発生する。",
            "Gia nhập ở Lượt 1 Chương 1 cùng Sasha; tùy thuộc sự phân bổ quân ở lần chia thứ 3, cô sẽ kích hoạt sự kiện giải cứu kịch tính tại Chương 38 hoặc 39."
        ),
        (
            "Remains Sasha's steadfast confidante in Welt, quietly carrying the memory of Zieg's tragic fate.",
            "戦後はサーシャの傍らに仕え続け、ジークの悲劇的な記憶を胸にウェルトの騎士団を率いた。",
            "Tiếp tục làm cận thần trung thành bên Công chúa Sasha tại Welt, mang theo ký ức day dứt về Zieg."
        ),
    ),
    7: (
        ("Temple of Mars / Kingdom of Welt", "マルス神殿／ウェルト王国", "Thần điện Mars / Vương quốc Welt"),
        ("Apprentice Wind Mage & Grandson of Eisenbach", "アイゼンバッハ司祭の孫・見習い魔道士", "Pháp sư gió tập sự & Cháu của Hiền triết Eisenbach"),
        (
            "Grandson and apprentice of Master Eisenbach of the Temple of Mars in Welt, and son of Sylphis and Sage Alfred. Carrying his grandfather's cherished Sylphid wind tome, he joins Runan after the temple is attacked.",
            "ウェルトのマルス神殿を守る賢者アイゼンバッハの孫であり、シルフィーゼとアルフレッドの息子。神殿を襲った悲劇のあと、祖父が託した風の聖書シルフィードを手にリュナン軍に加わる。",
            "Cháu ngoại của Hiền triết Eisenbach tại Thần điện Mars ở Welt, đồng thời là con trai của Sylphis và Hiền triết Alfred. Mang theo ma pháp gió Sylphid do ông truyền lại, cậu gia nhập Runan sau khi thần điện bị tập kích."
        ),
        (
            "Joins alongside Zieg on Turn 1 of Map 5 when Dagon's cult forces storm the Temple of Mars.",
            "第5章1ターン目にジークと共に加入。祖父アイゼンバッハの遺志を継ぎ、風魔道士として戦う。",
            "Gia nhập ở Lượt 1 Chương 5 cùng Zieg khi quân Dagon tấn công Thần điện Mars."
        ),
        (
            "Returns to his mother Sylphis at the Temple of Mars after the war and reunites with his father Alfred.",
            "戦後は母シルフィーゼの待つマルス神殿へ戻り、生還した父アルフレッドとの再会を果たす。",
            "Sau chiến tranh, cậu trở về Thần điện Mars bên mẹ Sylphis và đoàn tụ cùng cha ruột Alfred."
        ),
    ),
    8: (
        ("Port Torus / Welt", "ウェルトの村", "Vùng thôn quê Welt"),
        ("Kindhearted Woodsman & Protector of Plum", "心優しき木こり・プラムの保護者", "Tiều phu nhân hậu & Người bảo vệ Plum"),
        (
            "A big-hearted, soft-spoken woodsman from the outskirts of Welt who watched over the young priestess Plum after she fled hardship. Despite his gentle nature, he swings a battle axe with startling power to shield the innocent.",
            "ウェルトの辺境で暮らしていた心優しい木こり。孤児同然だったプラムを妹のように庇護しており、温和な人柄とは裏腹に戦場では豪快な斧の一撃で仲間を守る。",
            "Chàng tiều phu hiền lành nơi vùng quê Welt từng che chở cô tu nữ trẻ Plum khỏi cảnh cơ hàn. Trái ngược tính tình điềm đạm, anh sở hữu sức vóc phi thường với lưỡi rìu chiến."
        ),
        (
            "Joins on Map 2 alongside Enteh, Julia, and Plum; required alive to recruit Tom on Map 7 and to guide Plum's Dancer event on Map 14.",
            "第2章でエンテ・ジュリア・プラムと共に加入。第7章のトムス説得や第14章のプラム踊り子イベントにも関わる。",
            "Gia nhập ở Chương 2 cùng Enteh, Julia và Plum; đồng thời giúp thu phục Tom ở Chương 7 và mở sự kiện của Plum ở Chương 14."
        ),
        (
            "Returns to his quiet woodland village with Plum, trading the battlefield back for peace and carpentry.",
            "戦後はプラムと共に故郷の村へ戻り、再び木こりとして穏やかな暮らしを送った。",
            "Trở về ngôi làng rừng yên bình cùng Plum, gác lại chiến chinh để sống cuộc đời thanh thản."
        ),
    ),
    9: (
        ("Il Village", "イルの村", "Làng Il"),
        ("Daughter of Yoda & Wandering Swordswoman", "ヨーダの娘・流浪の女剣士", "Con gái Kiếm thánh Yoda & Nữ kiếm sĩ"),
        (
            "Daughter of Swordmaster Yoda who left Il Island behind to hone her sword across Welt while befriending Torus villagers and Enteh. Raised alongside Shigen as an honorary sibling, she fights beside both Runan and Holmes.",
            "剣聖ヨーダの実娘。イル島を飛び出してトーラス村の人々やエンテに恩義を感じて剣を振るう女剣士で、同じ門下で育ったシゲンとは兄妹同然の間柄。",
            "Con gái ruột của Kiếm thánh Yoda, rời Đảo Il sang Welt rèn luyện kiếm thuật và giúp đỡ dân làng Torus cùng Enteh. Lớn lên thân thiết như anh em cùng Shigen, cô chiến đấu qua cả hai tuyến."
        ),
        (
            "Joins Runan on Map 2 with Bartz and is required to recruit the mercenary Vega in Map 4.",
            "第2章でバーツらと共に加入。第4章では傭兵ヴェガを説得・仲間にするための必須キャラクターとなる。",
            "Gia nhập quân Runan ở Chương 2 cùng Bartz và là người duy nhất thuyết phục được Vega tại Chương 4."
        ),
        (
            "Returns to Il Island alongside Shigen once peace returns to Lieberia.",
            "戦後はシゲンと共に故郷イル島へと帰り、修業と穏やかな日々を送った。",
            "Cùng Shigen trở về quê hương Đảo Il khi hòa bình lập lại trên lục địa."
        ),
    ),
    10: (
        ("Kingdom of Leda / Water Temple", "水の神殿", "Thần điện Nước / Xứ Leda"),
        ("Maiden of the Water Dragon Mousa", "水の巫女・リュナンの理解者", "Thánh nữ Thủy Long Mousa"),
        (
            "One of the four Maidens carrying the sacred bloodline of Yutona, though raised humbly as a village sister in Welt to stay hidden from the Gerxel cult. Her devotion to Runan anchors the entire liberation campaign.",
            "ユトナの四人の巫女の一人でありながら、教団の目を逃れるためウェルトの修道女として育った清らかな少女。リュナンを陰日向に支え続け、物語終盤には水の竜モーサの力を覚醒させる。",
            "Một trong bốn Thánh nữ mang huyết mạch thiêng liêng Yutona, nhưng được nuôi dưỡng ẩn danh như một nữ tu bình dị ở Welt để tránh sự truy lùng của giáo phái Gerxel."
        ),
        (
            "Joins on Map 2 as Runan's primary healer and tactical co-lead (her survival is required for victory), awakening in Map 36 as the Maiden of Water.",
            "第2章で加入し死亡即敗北の重要人物となる。第36章では水の巫女モーサとしての覚醒イベントを迎える。",
            "Gia nhập ở Chương 2 với vai trò trị thương chủ lực (nếu tử trận sẽ thua cuộc) và thức tỉnh sức mạnh Thánh nữ ở Chương 36."
        ),
        (
            "Stands beside King Runan after sealing Gerxel, helping heal the scars left across Reeve and Lieberia.",
            "邪神封印後はリーヴェの復興を支え、傷ついた人々を癒やす道を選んだ。",
            "Sát cánh cùng Quốc vương Runan hàn gắn vết thương chiến tranh trên toàn cõi Reeve và Lieberia."
        ),
    ),
    11: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Ambitious Spearman of Verje", "ヴェルジェの若き槍使い", "Thương binh trẻ đầy hoài bão xứ Verje"),
        (
            "One of four Verje volunteers offered by Count Marlon to assist Runan's campaign. Eager to prove himself beyond garrison drills, he wields lances on foot with high agility and dreams of rising to command.",
            "マーロン伯から選べる4人の志願兵の一人。退屈な守備隊を抜け出し実戦で名を上げることを望む野心的な槍兵で、歩兵ながら高い機動力と成長力を誇る。",
            "Một trong bốn tình nguyện viên tại Verje được Bá tước Marlon tiến cử cho chiến dịch. Ôm khát vọng lập công ngoài chiến trường, anh sử dụng thương thành thạo với tốc độ ấn tượng."
        ),
        (
            "Recruitable from Count Marlon's Verje pool at the First Pick (after Map 1) or Second Pick interlude.",
            "第1章後のヴェルジェ（または第2回選択）で4名の中から1人として選択加入可能。",
            "Có thể chọn từ nhóm quân Verje của Bá tước Marlon ở Lựa chọn Đầu tiên hoặc Thứ hai."
        ),
        (
            "Serves with distinction in Welt's reformed royal army and earns the knighthood he fought to achieve.",
            "戦後はウェルト王国軍の中核として活躍し、念願の騎士の称号を授けられた。",
            "Cống hiến xuất sắc trong quân đội Hoàng gia Welt và đạt được danh vị kỵ sĩ hằng mong ước."
        ),
    ),
    12: (
        ("Mars Shrine / Dark Knight Order", "マルス神殿・黒騎士", "Thần điện Mars / Hắc Kỵ Sĩ"),
        ("Enigmatic Dark Knight of Tragedy", "正体を秘めた哀しみの黒騎士", "Hắc Kỵ Sĩ bí ẩn mang bi kịch"),
        (
            "A brooding, extraordinarily skilled Dark Knight who infiltrates Eisenbach's shrine to aid Runan while secretly bound to the Gerxel cult's dark resurrection plot. His true allegiance tears at Kate, Sasha, and his comrades.",
            "マルス神殿でリュナン軍に合流した圧倒的実力を持つ黒騎士。表面上は忠実な戦友として振る舞うが、その胸にはガーゼル教団に絡む過酷な宿命とケイトへの想いが交錯する。",
            "Hắc Kỵ Sĩ bí ẩn sở hữu thực lực phi thường gia nhập tại Thần điện Mars. Dù chiến đấu hết mình cùng Quân Giải phóng, ông bị trói buộc bởi lời thề nghiệt ngã với giáo phái Gerxel."
        ),
        (
            "Joins on Turn 1 of Map 5 as a powerhouse Dark Knight, betrays the party in Map 31 if assigned to Holmes, and serves as a tragic boss in Map 39.",
            "第5章で圧倒的な即戦力として加入。第31章でホームズ隊にいれば離反し、第39章では敵将として立ち塞がる。",
            "Gia nhập ở Chương 5 như một chiến tướng cực mạnh, sau đó phản bội ở Chương 31 và trở thành đối thủ bi tráng tại Chương 39."
        ),
        (
            "Falls in Map 39 seeking atonement in death, leaving behind only Kate's enduring sorrow and his redeemed honor.",
            "第39章で自らの罪を償うように散り、ケイトの胸に深い悲しみだけを残した。",
            "Ngã xuống tại Chương 39 như một sự chuộc lỗi, để lại niềm tiếc thương khôn nguôi trong lòng Kate."
        ),
    ),
    13: (
        ("Reeve / Thief Guild", "リーヴェ・盗賊ギルド", "Reeve / Hội Đạo tặc"),
        ("Master of Disguise & Guild Informant", "変装の達人・盗賊ギルドの男", "Bậc thầy cải trang & Tình báo Hội Đạo tặc"),
        (
            "A shrewd, silver-tongued rogue tied to the underground Thief Guild across Reeve and Salia. Skilled in disguise and reconnaissance, he guides Holmes's and Runan's armies toward hidden allies like Bud and Rishel.",
            "リーヴェからサリアにかけて暗躍する盗賊ギルドの情報通。変装術に長けた飄々とした男で、その軽口の裏でパドやリシュエルら仲間との橋渡し役を担う。",
            "Tên trộm tinh ranh thuộc Hội Đạo tặc ngầm vùng Reeve và Salia. Nhờ tài cải trang bậc thầy, gã nhiều lần dẫn đường và kết nối các đồng minh bí mật như Bud và Rishel."
        ),
        (
            "Triggered via the House visit on Map 3 by Runan, allowing recruitment at the Map 9 tavern before moving between squads.",
            "第3章でリュナンが民家を訪問しておくと第9章の酒場で加入し、第23章など各地の特殊イベントにも登場する。",
            "Được mở khóa khi Runan ghé nhà ở Chương 3 để chiêu mộ tại quán rượu Chương 9."
        ),
        (
            "Vanishes back into the guild shadows once Reeve is liberated, though rumors place his footprints beside Bud's.",
            "リーヴェ解放後は再びギルドの闇へ姿を消したが、バドの傍らでその影を見たという噂が絶えない。",
            "Biến mất vào bóng tối hội đạo tặc sau khi Reeve được giải phóng, tiếp tục đồng hành thầm lặng cùng Bud."
        ),
    ),
    14: (
        ("Schram Assassin Guild", "シュラムの暗殺者", "Sát thủ phái Schram"),
        ("Reaper of Schram", "シュラムの死神", "Tử thần phái kiếm Schram"),
        (
            "A stoic, feared mercenary carrying the cursed blade Schram, known across the continent as the Reaper of Schram. Drawn into combat with Julia, he chooses to abandon cold contract killing for a worthy duel and loyal comrades.",
            "妖剣シュラムを携え「シュラムの死神」と恐れられた孤高の剣士。ジュリアとの刃の交わりを契機に無意味な殺戮を捨て、自らの剣をリュナン軍のために振るう。",
            "Kiếm sĩ đánh thuê lạnh lùng mang theo thanh yêu kiếm Schram, nổi danh khắp lục địa với biệt hiệu Tử thần. Cuộc chạm trán với Julia khiến anh từ bỏ kiếp sát thủ để đứng về phía lẽ phải."
        ),
        (
            "Spawns Turn 2 of Map 4 to challenge Julia; having Julia talk to him recruits him cleanly along with his iconic Schram sword.",
            "第4章2ターン目に敵として登場しジュリアを追うが、ジュリアで話しかけると専用武器★シュラムごと仲間に加わる。",
            "Xuất hiện ở Lượt 2 Chương 4 hướng về phía Julia; cho Julia nói chuyện để thu phục anh cùng thanh kiếm trấn phái ★Schram."
        ),
        (
            "Continues wandering in search of worthy blades, forever remembered as one of the Liberation Army's deadliest duelists.",
            "戦後はさらなる強者を求めて旅を続け、解放軍随一の剣豪として語り継がれた。",
            "Tiếp tục chu du tìm kiếm đối thủ xứng tầm và lưu danh như một trong những kiếm sĩ đáng gờm nhất Quân Giải phóng."
        ),
    ),
    15: (
        ("Kingdom of Leda / Pegasus Corps", "レダ・ペガサス騎士団", "Xứ Leda / Đội Kỵ sĩ Thiên mã"),
        ("Eldest of the Three Pegasus Sisters", "ペガサス三姉妹の長女", "Chị cả trong Tam tỷ muội Thiên mã"),
        (
            "The gentle, resolute eldest sister of Frau and Verna. After their Pegasus squadron scattered during the war, she sails with Runan to Welt hoping to reunite her younger sisters and protect the skies of Lieberia.",
            "フラウとフェルナの頼れる長姉。戦火で散り散りになった妹たちを案じながら、愛馬の天馬と共にリュナン軍に加わり各地の空を駆ける。",
            "Người chị cả dịu dàng nhưng kiên cường của Frau và Verna. Sau khi phi đội thiên mã ly tán vì chiến tranh, cô sát cánh cùng Runan để tìm lại hai người em gái."
        ),
        (
            "Joins automatically on Turn 1 of Map 4 as Runan's first flying unit, later able to speak with and recruit Frau and Verna.",
            "第4章1ターン目に自軍初の飛行ユニットとして加入。のちに妹のフラウやフェルナとの会話イベントも担う。",
            "Tự động gia nhập ở Lượt 1 Chương 4 như đơn vị bay đầu tiên của đội, về sau tham gia đối thoại thu phục Frau và Verna."
        ),
        (
            "Reunites with Frau and Verna to rebuild the proud Pegasus Order after Gerxel's defeat.",
            "戦後はフラウとフェルナと共に天馬騎士団を再興し、平和な空を守り続けた。",
            "Đoàn tụ cùng Frau và Verna để tái lập Đội Kỵ sĩ Thiên mã huyền thoại trong thời bình."
        ),
    ),
    16: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Eager Young Knight of Verje", "ヴェルジェの若き新米騎士", "Tân binh Kỵ sĩ trẻ xứ Verje"),
        (
            "An untested yet astonishingly gifted squire serving Count Marlon in Verje. Though underestimated at first, his natural talent and Paragon skill allow him to blossom into one of the finest Gold Knights in Lieberia.",
            "マーロン伯のもとで鍛錬を積むヴェルジェの若き見習い騎士。当初は未熟と見なされていたが、「エリート」の資質による圧倒的な成長力を秘めており、鍛え上げれば屈指のゴールドナイトへ大成する。",
            "Chàng cận vệ trẻ dưới trướng Bá tước Marlon tại Verje. Dù khởi đầu còn non nớt, cậu sở hữu kỹ năng Elite hiếm có giúp thăng tiến vượt bậc thành Gold Knight hùng mạnh."
        ),
        (
            "One of Count Marlon's four First Pick candidates offered in Verje after Map 1 (or Second Pick later).",
            "第1章クリア後のヴェルジェでマーロン伯から選べる4名の候補の1人として加入。",
            "Là một trong bốn ứng viên tại Verje được Bá tước Marlon giới thiệu sau Chương 1 (hoặc lần chọn 2)."
        ),
        (
            "Earns renown as Welt's foremost Gold Knight, proving that talent paired with perseverance conquers any doubt.",
            "戦後はウェルト屈指のゴールドナイトとして名を馳せ、若手騎士たちの憧れとなった。",
            "Trở thành Gold Knight trứ danh bậc nhất Vương quốc Welt và là tấm gương cho thế hệ kỵ sĩ kế cận."
        ),
    ),
    17: (
        ("Welt / Lot Border Woods", "ロット地方", "Vùng biên giới Lot / Welt"),
        ("Outspoken Woodsman & Friend of Bartz", "バーツの親友の弓使い", "Cung thủ thẳng tính & Bạn thân của Bartz"),
        (
            "A sharp-tongued but loyal hunter from Welt and longtime friend of Bartz. Initially pressured into defending the occupied border town alongside Zoa sympathizers, he eagerly switches sides as soon as Bartz talks sense into him.",
            "バーツの旧友であるロット地方の猟師。一時は成り行きから敵陣営に組み込まれていたが、バーツの説得を受けると即座に解放軍へと寝返る気さくな弓使い。",
            "Thợ săn thẳng tính vùng Lot và là bạn thân lâu năm của Bartz. Từng bị ép chiến đấu ở tiền tuyến Welt, anh lập tức quay sang theo Quân Giải phóng ngay khi Bartz thuyết phục."
        ),
        (
            "Appears as an enemy on Map 7; deploy Bartz and speak with him to recruit him with his Iron Bow.",
            "第7章で敵として配置されているが、バーツを出撃させて話しかけることで仲間にできる。",
            "Xuất hiện bên phía địch ở Chương 7; hãy đưa Bartz ra trận và nói chuyện để chiêu mộ."
        ),
        (
            "Heads back to Welt's forests alongside Bartz and Plum, trading military marches for hunting trails.",
            "戦後はバーツたちと共に故郷の森へ戻り、元の自由な猟師生活へと戻った。",
            "Cùng Bartz trở về những cánh rừng quê nhà tại Welt, tiếp tục cuộc sống tự do của người thợ săn."
        ),
    ),
    18: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Chivalrous Paladin of Welt", "誇り高きウェルトの聖騎士", "Thánh Kỵ Sĩ chính trực xứ Welt"),
        (
            "A honorable Paladin of Welt reluctantly ordered to guard the border forts against Runan's forces while his beloved Mel stands nearby. Rather than break his knightly code or raise a hand against innocents, he chooses love and justice.",
            "恋人のメルと共にウェルト国境の守備を命じられた誇り高きパラディン。無意味な戦いを嫌い、のちにメルの説得を受けてリュナン軍の正義へと身を投じる。",
            "Vị Paladin trọng danh dự của Welt bị điều động trấn giữ tiền tuyến cùng người yêu Mel. Từ chối làm hại dân lành, ông chọn đứng về phía công lý và tình yêu khi Mel thuyết phục."
        ),
        (
            "Must be spared on Map 4 before Mel speaks with him on Map 7 to secure his loyalty.",
            "第4章では倒さずに見逃す必要があり、第7章でメルが話しかけることで正式に仲間となる。",
            "Phải giữ mạng cho ông ở Chương 4, rồi dùng Mel nói chuyện ở Chương 7 để thu phục."
        ),
        (
            "Marries Mel once peace returns to Welt and becomes one of Queen Sasha's pillar knights.",
            "戦後は恋人のメルと結ばれ、ウェルト王国を支える重臣として平和な時代を守り抜いた。",
            "Kết duyên cùng Mel sau chiến tranh và trở thành trụ cột bảo vệ Vương quốc Welt."
        ),
    ),
    19: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Duty-Bound Armored Knight of Welt", "忠義に厚いウェルトの重騎士", "Trọng Kỵ Sĩ trung nghĩa xứ Welt"),
        (
            "A stubborn yet decent Armor Knight commanding Welt's river patrol until he meets Princess Sasha in person. Learning that Runan fights to restore Welt rather than conquer it, he pledges his heavy shield to the princess.",
            "ウェルトの河岸警備を任されていた実直なアーマーナイト。当初は王女の身を案じてリュナン軍を疑っていたが、サーシャ本人と語らい誤解が解けると忠誠を誓う。",
            "Hiệp sĩ Giáp nặng cương trực được giao tuần tra bờ sông Welt. Ban đầu nghi ngờ Quân Giải phóng, ông lập tức quy thuận khi đích thân gặp Công chúa Sasha."
        ),
        (
            "Encountered on Map 6 across the river; Sasha can talk to him directly, or he joins if left alive at victory.",
            "第6章の対岸に配置されており、サーシャで会話する（または生存クリア）ことで仲間になる。",
            "Xuất hiện bên kia sông ở Chương 6; cho Sasha nói chuyện (hoặc giữ ông sống sót) để thu phục."
        ),
        (
            "Returns to castle garrison service in Welt, trusted completely by Sasha and Roger.",
            "戦後はウェルト王城の守備隊長としてサーシャとロジャーの信頼に応え続けた。",
            "Tiếp tục chỉ huy đội cận vệ hoàng thành Welt, được Sasha và Roger hết mực tin cậy."
        ),
    ),
    20: (
        ("Kingdom of Leda / Temple of Fire", "レダ・火の神殿", "Xứ Leda / Thần điện Lửa"),
        ("Maiden of the Fire Dragon Neuron", "火の巫女・ホームズと行動を共にする少女", "Thánh nữ Hỏa Long Neuron"),
        (
            "One of the four Yutona Maidens bearing the emblem of the Fire Dragon. Sheltered by Holmes's pirate crew since childhood, she looks upon Holmes as family while bravely confronting the dark priests hunting her power.",
            "火竜ニューロンの力を宿す四人の巫女のひとり。幼い頃からホームズたちの海賊船団に保護されており、過酷な運命に翻弄されながらも明るい笑顔で一行を和ませる。",
            "Một trong bốn Thánh nữ Yutona mang ấn ký Hỏa Long. Được băng hải đoàn của Holmes che chở từ nhỏ, cô gái hiền hậu này luôn vững vàng trước âm mưu săn đuổi của hắc giáo phái."
        ),
        (
            "Debuts on Map 8 alongside Holmes and becomes a vital healer and dragon-summoning Maiden across Holmes's campaign.",
            "第8章でホームズらと共に登場。以後はホームズ隊の主軸ヒーラー兼、物語上の重要人物として同行する。",
            "Xuất hiện ở Chương 8 cùng Holmes và trở thành nhân vật cốt lõi của Hải đoàn Holmes suốt chiến dịch."
        ),
        (
            "Overcomes the Fire Dragon's trial at last and stays close to Holmes and Xeno in peaceful Granada.",
            "戦後は苛烈な宿命から解き放たれ、ホームズやゼノと共に平和なグラナダで穏やかに暮らした。",
            "Thoát khỏi số phận trói buộc của Hỏa Long và an yên bên Holmes cùng Xeno tại Granada."
        ),
    ),
    21: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Gentle Troubadour & Beloved of Roger", "心優しい神官騎士・ロジャーの恋人", "Nữ tu kỵ sĩ dịu dàng & Người yêu của Roger"),
        (
            "A compassionate Troubadour who followed her beloved Roger onto the frontier battlefield out of concern for his safety. Even amid enemy archers, she heals wounded soldiers and pleads for reconciliation over bloodshed.",
            "恋人ロジャーを案じて戦場へと同行した慈愛深いトルバドール。無益な争いを悲しみ、リュナン軍に加わった後はロジャーを説得すべく戦場を駆ける。",
            "Nữ tu kỵ sĩ giàu lòng trắc ẩn theo chân người yêu Roger ra chiến trường. Sau khi được Runan bảo vệ, cô trở thành cầu nối thuyết phục Roger đứng về phía chính nghĩa."
        ),
        (
            "Appears on Map 4 healing Roger (must not be killed!) and is protected and recruited during Map 6 Turn 2.",
            "第4章ではロジャーの傍で敵として登場するため撃破厳禁。続く第6章で保護すると正式に仲間となる。",
            "Xuất hiện ở Chương 4 hỗ trợ Roger (tuyệt đối không được hạ) và được bảo vệ gia nhập ở Chương 6."
        ),
        (
            "Marries Roger and opens a quiet sanctuary tending to war orphans and travelers in Welt.",
            "戦後はロジャーと結ばれ、ウェルトの地で戦災孤児や旅人を癒やす穏やかな日々を送った。",
            "Kết hôn cùng Roger và mở một tu viện nhỏ chăm sóc thương binh, trẻ mồ côi tại Welt."
        ),
    ),
    22: (
        ("Principality of Salia / Academy", "サリア公国・魔道学院", "Công quốc Salia / Học viện Ma pháp"),
        ("Prodigy of Light & Sister of Rishel", "光の魔道士・リシュエルの姉", "Thần đồng Quang Ma pháp & Chị gái Rishel"),
        (
            "An intellectual mage of noble Salian heritage and older sister of the famed fire prodigy Rishel. Carrying the sacred Starlight tome, she joins Runan to steer her impulsive brother away from self-destructive pride.",
            "サリアの名門出身の才女にして、炎の魔道士リシュエルの姉。秘蔵の星魔法スターライトを携えてリュナン軍に合流し、暴走しがちな弟を導こうと戦場を駆ける。",
            "Nữ pháp sư tài hoa xuất thân danh gia vọng tộc Salia và là chị gái của thiên tài hỏa pháp Rishel. Cô mang theo phép thánh Starlight gia nhập Runan để ngăn em trai lầm đường."
        ),
        (
            "Joins automatically prior to Map 9 with Starlight, and is required later on Map 23 to talk sense into Rishel.",
            "第9章開始前にスターライト携行で自動加入。第23章では弟リシュエルを説得・仲間にする役割を担う。",
            "Tự động gia nhập trước Chương 9 cùng Starlight và chịu trách nhiệm thuyết phục em trai Rishel ở Chương 23."
        ),
        (
            "Founds a renewed academy of magic in Salia alongside Rishel, reconciling their family's scholarly legacy.",
            "戦後はリシュエルと和解し、サリアの魔道研究の発展に生涯を捧げた。",
            "Hòa giải với em trai Rishel và cùng nhau phục hưng học viện ma pháp tại Salia."
        ),
    ),
    23: (
        ("Selba / Black Knight Corps", "セルバ・カナン軍", "Thảo nguyên Selba / Quân đoàn Canaan"),
        ("Fierce Bowwoman Devoted to Mintz", "ミンツを慕う誇り高き弓兵", "Nữ cung thủ kiêu hãnh gắn bó với Mintz"),
        (
            "A sharp-eyed, uncompromising archer serving under Mintz in the Canaan vanguard. Beneath her prickly pride lies fierce loyalty to Mintz and Lionheart, fighting to protect Selba's plains from imperial exploitation.",
            "カナン前衛部隊のミンツに仕える誇り高き女弓兵。気丈で素直になれない性格ながらミンツへの信頼は厚く、セルバの民を守るため戦う。",
            "Nữ cung thủ sắc sảo phục vụ dưới trướng Mintz tại tiền tuyến Canaan. Bên dưới vẻ ngoài bướng bỉnh là lòng trung thành tuyệt đối dành cho Mintz và mảnh đất Selba."
        ),
        (
            "Must survive Map 10 without falling in battle so both she and Mintz join Runan's army.",
            "第10章では敵として登場するが撃破せず生存させることで加入し、のちのミンツ加入条件にも直結する。",
            "Phải giữ mạng cho cô ở Chương 10 để thu phục và mở khóa điều kiện chiêu mộ Mintz ở Chương 17."
        ),
        (
            "Rides across the Selba Plains at Mintz's side once peace frees their homeland from Canaan's harsh commanders.",
            "戦後はミンツの傍らでセルバ草原の平穏を守り、新たな騎馬弓兵たちを育てた。",
            "Sát cánh cùng Mintz bảo vệ thảo nguyên Selba bình yên sau khi ách thống trị tàn bạo chấm dứt."
        ),
    ),
    24: (
        ("Balt / Canaan Knights", "バルト・カナン", "Balt / Hiệp sĩ Canaan"),
        ("Steadfast Armored Veteran & Friend of Sharon", "シャロンの同僚の重騎士", "Trọng Kỵ Sĩ trầm tĩnh & Đồng đội của Sharon"),
        (
            "A quiet, towering General/Armor Knight sworn to guard Lady Sharon on the treacherous western front. Though slow on foot, his iron defense anchors bottlenecks while protecting those he cares for.",
            "シャロンの護衛として前線に配属された寡黙な巨漢の重騎士。不器用ながらも誰よりもシャロンの身を案じており、鉄壁の守りで味方の盾となる。",
            "Trọng Kỵ Sĩ cao lớn ít nói luôn kề vai sát cánh bảo vệ nữ kỵ sĩ Sharon nơi tiền tuyến. Tấm khiên thép vững chãi của ông là chỗ dựa an toàn cho đồng đội."
        ),
        (
            "Joins alongside Sharon on Map 10 when Runan liberates the border castle without killing them.",
            "第10章でシャロン共々撃破せずに城を制圧することで、解放軍へ加入する。",
            "Gia nhập cùng Sharon tại Chương 10 nếu giữ mạng cho cả hai cho tới khi chiếm thành."
        ),
        (
            "Remains by Sharon's side rebuilding their shattered garrison and guarding the western border.",
            "戦後もシャロンの傍らで国境の守備を固め、変わらぬ忠義を貫いた。",
            "Tiếp tục ở bên Sharon tái thiết đội quân biên phòng và giữ vững vùng biên viễn phía Tây."
        ),
    ),
    25: (
        ("Selba Plains / Brahd Border", "セルバ草原", "Thảo nguyên Selba"),
        ("Lord of Selba & Lion of the Plains", "セルバの領主・平原の獅子", "Lãnh chúa Thảo nguyên Selba"),
        (
            "Wise, chivalrous ruler of the Selba Plains and adoptive lord to Shirou, Mintz, and Leonie. Caught between Canaan's overwhelming military might and his conscience, he allies with both Runan and Holmes to free his people.",
            "セルバ草原を治める高潔な領主であり、シロウやミンツらが慕う義父のような存在。カナン軍の圧力に苦しみながらも、リュナンとホームズ双方に協力して草原の誇りを守り抜く。",
            "Vị lãnh chúa hào hiệp cai quản Thảo nguyên Selba, là người cha tinh thần của Shirou, Mintz và Leonie. Dù chịu áp lực từ Đế quốc, ông kiên quyết liên minh cùng Runan và Holmes giải phóng quê hương."
        ),
        (
            "Aids Runan on Map 17 with Shirou and later marches with Holmes from Map 22 onward as an elite mounted commander.",
            "第17章でシロウと共にリュナン隊を援護し、第22章以降はホームズ隊の頼れる重騎兵として活躍する。",
            "Chi viện cho Runan ở Chương 17 cùng Shirou và sát cánh cùng đội Holmes từ Chương 22."
        ),
        (
            "Governs a prosperous, independent Selba Plains, uniting nomad clans and border knights in harmony.",
            "戦後は自由を取り戻したセルバ草原の復興に尽くし、民から深く敬愛される領主となった。",
            "Tiếp tục cai trị vùng Thảo nguyên Selba phồn thịnh và độc lập, được muôn dân kính trọng."
        ),
    ),
    27: (
        ("Selba Plains", "セルバ草原", "Thảo nguyên Selba"),
        ("Swift Bow Nomad of Selba", "セルバの騎馬弓兵", "Du mục Cung kỵ sĩ xứ Selba"),
        (
            "A swift, level-headed nomad archer raised on the Selba Plains under Lord Lionheart's care. Exceptionally loyal to his lord, he brings hit-and-run mounted archery to both Runan's and Holmes's hardest battles.",
            "ライオンハートの許で育ったセルバ草原の遊牧弓兵。高い機動力と正確な弓術で主君ライオンハートを支え、草原の民の自由のために戦う。",
            "Cung kỵ sĩ du mục nhanh nhẹn lớn lên trên Thảo nguyên Selba dưới sự dìu dắt của Lãnh chúa Lionheart. Kỹ năng bắn cung trên lưng ngựa giúp anh hỗ trợ đắc lực cả hai đạo quân."
        ),
        (
            "Rides alongside Lionheart during Map 17 on Selba Plains and stays across the mainland campaign.",
            "第17章セルバ草原にてライオンハートと共に参戦し、以後は機動弓兵として前線を支援する。",
            "Xuất trận cùng Lionheart ở Chương 17 trên Thảo nguyên Selba."
        ),
        (
            "Returns to ride the open grass of Selba at Lionheart's right hand as captain of the plains watch.",
            "戦後はライオンハートの右腕としてセルバ草原の平和を見守り続けた。",
            "Trở thành cánh tay phải của Lionheart bảo vệ thảo nguyên Selba yên bình."
        ),
    ),
    28: (
        ("Kingdom of Arless / Canaan Vanguard", "アーレス・カナン", "Xứ Arless / Tiên phong Canaan"),
        ("Knight of Arless", "アーレスの騎士", "Kỵ sĩ xứ Arless"),
        (
            "A noble Black Knight from Arless serving Canaan under protest while his comrade Leonie is held hostage as leverage. Torn between military oaths and protecting Renee and Leonie, he defects once Runan spares him.",
            "アーレス出身の誇り高き黒騎士。人質同様のレニーや仲間を守るためカナン軍に身を置いていたが、レニーの安全が確保された第17章で解放軍へ合流する。",
            "Vị Hắc Kỵ Sĩ chính trực xuất thân từ Arless, buộc phải phục tùng Canaan khi Leonie bị khống chế. Ngay khi biết tin Leonie an toàn, anh lập tức gia nhập Runan chống lại sự tàn bạo."
        ),
        (
            "Must be spared at Map 10 alongside Leonie before joining Runan on Map 17; also talks to Hagar on Map 34.",
            "第10章でレニー共々生存させると第17章で加入し、第34章では旧知のハガル将軍を説得できる。",
            "Cần tha mạng ở Chương 10 cùng Leonie để anh gia nhập ở Chương 17; đồng thời thu phục được Hagar ở Chương 34."
        ),
        (
            "Settles beside Leonie after the fall of Zoa and helps restore honor to Canaan's surviving knights.",
            "戦後はレニーと共に穏やかな暮らしを選び、傷ついたカナン騎士団の名誉回復に努めた。",
            "Ổn định cuộc sống bên Leonie sau chiến tranh và góp phần khôi phục thanh danh cho các kỵ sĩ chân chính."
        ),
    ),
    29: (
        ("Port Granada", "グラナダ港", "Cảng Granada"),
        ("Young Privateer of Holmes's Crew", "グラナダ兵・ホームズの部下", "Chiến binh trẻ thuộc Hải đoàn Holmes"),
        (
            "A brave, energetic youth among Holmes's Granada crew who takes great care of Katri and Juni during their sea voyages. Quick on his feet as a rookie fighter, he matures into a capable Hero on the front line.",
            "ホームズの海賊団に所属する明朗快活な若者。カトリやユニの兄貴分として船員たちをまとめ、軽快な剣さばきで実戦を駆け抜ける。",
            "Chàng trai trẻ nhiệt huyết trong đoàn quân Granada của Holmes, luôn chăm sóc tận tình cho Katri và Juni trên các chuyến hải trình."
        ),
        (
            "Debuts on Map 8 alongside Holmes, Katri, and Juni, staying with Holmes's sea brigade.",
            "第8章でホームズやカトリらと共に登場し、以降はホームズ隊の頼れる歩兵戦力となる。",
            "Xuất trận từ Chương 8 cùng Holmes, Katri và Juni trong suốt tuyến đường biển."
        ),
        (
            "Stays aboard Holmes's fleet as a trusted first mate sailing the freed southern seas.",
            "戦後はホームズの船団で頼れる幹部となり、自由な海を駆け巡った。",
            "Tiếp tục giữ vai trò phó thuyền trưởng tin cậy trên hạm đội của Holmes."
        ),
    ),
    30: (
        ("Brahd / Verje", "ブラード", "Vùng Brahd"),
        ("Beacon of Hope & Attrom's Sister", "アトロムの姉・希望の灯火", "Ngọn hải đăng Hy vọng & Chị gái Attrom"),
        (
            "Attrom's gentle older sister, abducted from Brahd by traffickers and rescued in time to wield her rare Warp staff. Her quiet strength and kindness bring light to Mintz, Attrom, and the entire Holmes brigade.",
            "ブラードで人攫いに遭い連れ去られていたアトロムの姉。ワープの杖を使いこなす希少なシスターであり、弟アトロムとの再会を経てホームズ隊の大きな支えとなる。",
            "Người chị gái dịu dàng của Attrom từng bị bọn buôn người bắt cóc khỏi Brahd. Sở hữu cây gậy Warp quý hiếm, cô mang lại ánh sáng hy vọng cho em trai và toàn Hải đoàn Holmes."
        ),
        (
            "Spawns at Turn 1 of Map 29 in Granada; have Attrom speak to her to recruit her and her exclusive Warp Staff.",
            "第29章1ターン目に登場し、弟アトロムで話しかけることで希少な「ワープの杖」と共に仲間となる。",
            "Xuất hiện ở Lượt 1 Chương 29; cho Attrom nói chuyện để thu phục cùng cây gậy ★Warp độc quyền."
        ),
        (
            "Reunites permanently with Attrom in peaceful Brahd, devoting her healing magic to those scarred by war.",
            "戦後はアトロムと共に故郷ブラードへ戻り、戦火に傷ついた人々を癒やし続けた。",
            "Đoàn tụ mãi mãi với Attrom tại ốc đảo Brahd yên bình."
        ),
    ),
    31: (
        ("Selba Oasis", "セルバ・オアシス", "Ốc đảo Selba"),
        ("Pure-Hearted Cleric & Maiden of Silence", "純真なシスター・沈黙の乙女", "Nữ tu thuần khiết của vùng Selba"),
        (
            "A soft-spoken, blind cleric of Selba who shares a poignant bond with Kreiss. Through patient healing and an elusive series of quiet meetings across the mainland, she regains her voice and courage.",
            "声を失いながらも清らかな心を持つシスター。クライスとの静かな交流を通じて少しずつ心を通わせ、過酷な旅路の果てに彼の下へと辿り着く。",
            "Nữ tu sĩ mang trái tim thuần khiết tại vùng Selba. Qua những cuộc gặp gỡ đầy trắc ẩn với Kreiss dọc chiến dịch, cô tìm lại được niềm tin và giọng nói của mình."
        ),
        (
            "Requires completing the exact multi-map Letena chain with Kreiss (and having Kreiss clear Map 25's southern route / House 7,22), replacing Rebecca.",
            "クライスによる複数マップの連続イベントと第25章でのボス撃破・民家(7,22)訪問を達成すると加入（レベッカと択一）。",
            "Yêu cầu hoàn thành chuỗi sự kiện dài của Kreiss và hạ boss trước khi vào nhà (7,22) ở Chương 25 (thay thế Rebecca)."
        ),
        (
            "Finds quiet peace at Kreiss's side in Razelia, free at last from sorrow and isolation.",
            "戦後はクライスに寄り添い、ラゼリアの地で静かで幸福な余生を送った。",
            "Tìm thấy bình yên trọn vẹn bên Kreiss tại vùng đất Razelia."
        ),
    ),
    32: (
        ("Reeve / Thief Guild", "リーヴェ・盗賊ギルド", "Reeve / Hội Đạo tặc"),
        ("Clever Orphan Pickpocket", "盗賊ギルドの少女・パド", "Nữ đạo chích tinh nghịch"),
        (
            "An energetic, streetwise girl thief mentored by Narcus who specializes in slipping through locked forts and liberating enemy treasure chests. Her cheerful banter hides genuine bravery.",
            "ナルサスと行動を共にする小柄な盗賊の少女。素早い身のこなしと鍵開け技術で前線の宝箱回収を一手に引き受け、明るい性格で部隊の空気を和ませる。",
            "Cô bé đạo tặc lanh lợi được Narcus dìu dắt, chuyên trách mở khóa rương báu và thám thính giữa trận địa hiểm nguy."
        ),
        (
            "Joins on Map 23 alongside Rishel & Narcus when Holmes liberates the occupied castle.",
            "第23章でナルサスやリシュエルと連動して加入し、宝箱回収役として活躍する。",
            "Gia nhập ở Chương 23 cùng sự kiện của Narcus và Rishel."
        ),
        (
            "Continues working alongside Narcus after the war, though she limits her 'acquisitions' to corrupt nobles.",
            "戦後もナルサスの相棒として各地を巡り、悪徳貴族相手の義賊として名を馳せたという。",
            "Tiếp tục đồng hành cùng Narcus sau chiến tranh như một hiệp đạo chỉ nhắm vào giới quý tộc tham lam."
        ),
    ),
    33: (
        ("Brahd Desert", "ブラード", "Sa mạc Brahd"),
        ("Daughter of General Silva & Knight of Brahd", "シルヴァの娘・ブラードの騎士", "Con gái Tướng Silva & Nữ kỵ sĩ xứ Brahd"),
        (
            "Daughter of General Silva of Brahd and friend and rival to Frau among the younger knights. Proud and eager to earn her mother's recognition on the battlefield, she joins Holmes's ranks alongside Frau.",
            "ブラードの名将シルヴァ（母）の娘。フラウの良き友人にしてライバルであり、母に認められる一人前の騎士となるべくホームズ隊で奮闘する。",
            "Con gái của nữ tướng Silva xứ Brahd và là bạn đồng môn của Frau. Kiêu hãnh và khao khát được mẹ công nhận trên chiến trường, cô gia nhập đội Holmes cùng Frau."
        ),
        (
            "Recruitable at Brahd Oasis in Map 15 by having Frau speak to her.",
            "第15章オアシスの街ブラードにて、フラウで話しかけることで仲間に加わる。",
            "Có thể chiêu mộ tại Ốc đảo Brahd ở Chương 15 khi cho Frau nói chuyện."
        ),
        (
            "Takes her rightful place among Brahd's chevaliers, carrying forward General Silva's proud legacy.",
            "戦後は母シルヴァの名誉を継ぎ、ブラード騎士団を牽引する一人前の騎士へと成長した。",
            "Tiếp bước danh tiếng của mẹ Silva, trở thành nữ kỵ sĩ trụ cột bảo vệ vùng Brahd."
        ),
    ),
    34: (
        ("Kingdom of Leda / Pegasus Corps", "レダ・ペガサス騎士団", "Xứ Leda / Đội Kỵ sĩ Thiên mã"),
        ("Middle Sister of the Pegasus Order", "ペガサス三姉妹の次女", "Cô em thứ hai trong Tam tỷ muội Thiên mã"),
        (
            "Middle sister of Martel and Verna, training at Brahd alongside San. Cheerful and fiercely loyal to her sisters, she bridges Holmes's and Runan's wings in hopes of rescuing Verna.",
            "マーテルの妹でフェルナの姉にあたる天馬三姉妹の次女。サンと切磋琢磨しながらホームズ隊に加わり、離れ離れになった末妹フェルナとの再会を願い続ける。",
            "Người em gái thứ hai của Martel và chị của Verna, từng tu nghiệp tại Brahd cùng San. Tính tình lạc quan, cô gia nhập Holmes với hy vọng đoàn tụ với em út Verna."
        ),
        (
            "Recruited in Map 15 at Brahd Oasis via dialogue with Martel (or automatically), then unlocks San's recruitment.",
            "第15章ブラードにてマーテルで話しかけると加入し、さらに親友サンを仲間に迎える橋渡し役となる。",
            "Gia nhập tại Chương 15 ở Brahd thông qua đối thoại với Martel và giúp chiêu mộ San."
        ),
        (
            "Flies once more beside Martel and Verna over a peaceful Lieberia.",
            "戦後は姉マーテル・妹フェルナと再び三姉妹揃って大空を翔けた。",
            "Tái hợp cùng chị Martel và em gái Verna trên bầu trời thanh bình."
        ),
    ),
    35: (
        ("Principality of Salia", "サリア公国", "Công quốc Salia"),
        ("Brash Fire Prodigy & Brother of Meriel", "炎の天才魔道士・メリエルの弟", "Thiên tài Hỏa pháp & Em trai Meriel"),
        (
            "A cocky yet brilliant young fire mage and younger brother of Meriel. Though captured and pressured while confronting imperial forces, he jumps at the chance to test his flames alongside Holmes once his sister calls him out.",
            "メリエルの弟にして天賦の才能を持つ若き炎魔道士。自信過剰な言動の裏に繊細な誇りを持ち、第23章で姉メリエルの言葉を受けてホームズ隊へ加わる。",
            "Pháp sư hỏa hệ thiên tài kiêu ngạo và là em trai của Meriel. Sau cuộc đối thoại với chị gái ở Chương 23, anh gia nhập Hải đoàn Holmes và tỏa sáng bằng ngọn lửa chiến trường."
        ),
        (
            "Recruited during Map 23 when Meriel talks to him (also tied to Sunflame's fiery firepower).",
            "第23章で姉のメリエルが話しかけることで加入し、強力な専用炎魔法を振るう。",
            "Gia nhập ở Chương 23 khi cho chị gái Meriel nói chuyện."
        ),
        (
            "Studies magical theory beside Meriel in Salia, finally tempering his arrogance into true mastery.",
            "戦後はメリエルと共にサリアで魔道研究に励み、名実ともに一流の魔道士となった。",
            "Cùng chị gái Meriel nghiên cứu ma pháp tại Salia, rèn giũa tài năng thành bậc thầy thực thụ."
        ),
    ),
    36: (
        ("Duchy of Razelia", "ラゼリア公国", "Công quốc Razelia"),
        ("Childhood Sweetheart of Arkis", "アーキスの幼馴染・ラゼリアの少女", "Bạn thanh mai trúc mã của Arkis"),
        (
            "A brave young woman of Razelia trapped behind Zoa's lines until Arkis fights his way back to rescue her. Though initially lacking battlefield training, her spirit shines when mounted as a Paladin of Razelia.",
            "占領下のラゼリアに取り残されていたアーキスの幼馴染。戦火の中で救出されたのち自ら馬に跨がり、アーキスと共に故国の未来を切り開くために戦う。",
            "Cô gái dũng cảm xứ Razelia bị mắc kẹt sau chiến tuyến Zoa cho tới khi được Arkis giải cứu. Nàng tự nguyện lên ngựa chiến đấu sát cánh cùng người thương."
        ),
        (
            "Recruited in either Map 26A (House 7,6) or Map 26B (eastern cell) when Arkis or Kreiss visits/rescues her.",
            "第26章Aの民家(7,6)または第26章Bの牢屋にて、アーキス（またはクライス）で救出することで加入。",
            "Được chiêu mộ tại Chương 26A (nhà 7,6) hoặc Chương 26B (nhà giam phía Đông) nhờ Arkis hoặc Kreiss."
        ),
        (
            "Builds a warm, peaceful home with Arkis in restored Razelia.",
            "戦後は復興したラゼリアでアーキスと結ばれ、穏やかな家庭を築いた。",
            "Nên duyên cùng Arkis tại quê hương Razelia thanh bình."
        ),
    ),
    37: (
        ("Port Granada", "グラナダ港", "Cảng Granada"),
        ("The Sea Lion & Co-Protagonist of TearRing Saga", "海獅子・グラナダの若き提督", "Hải Sư & Đồng nhân vật chính"),
        (
            "Son of Duke Valus of Granada and lifelong best friend of Runan. Unconventional, brash, and fiercely compassionate, he takes up the mantle of Sea Lion to lead the second half of the liberation campaign across Brahd, Isla, and Leda.",
            "グラナダ領主ヴァルスの息子にしてリュナン無二の親友。「海獅子」の異名を持つ豪胆かつ情に厚い青年で、第8章での合流後はもう一人の主人公としてホームズ隊を率いる。",
            "Con trai của Công tước Valus xứ Granada và là tri kỷ sống chết cùng Runan. Mang biệt danh Hải Sư phóng khoáng và trượng nghĩa, anh dẫn dắt cánh quân thứ hai quét sạch hải tặc và giáo phái Gerxel."
        ),
        (
            "Debuts on Map 8 to relieve Runan and commands Maps 11–16, 20–23, 27–33, and 38 alongside Shigen and Katri.",
            "第8章で窮地のリュナンを救う形で登場し、以降は第11〜16章・第20〜23章・第27〜33章・第38章の主人公として隊を指揮する。",
            "Xuất hiện giải cứu Runan ở Chương 8 và trực tiếp chỉ huy toàn bộ tuyến đường biển cùng cánh quân Holmes."
        ),
        (
            "Sails out to liberate Granada's shores and stands beside Katri in a hard-won peace.",
            "戦後はカトリと共に故郷グラナダの海を見守り、自由で活気ある港町を再建した。",
            "Tái thiết cảng Granada phồn vinh và giữ vững hòa bình bên cạnh Katri."
        ),
    ),
    38: (
        ("Kingdom of Yr / Port Granada", "ユール・グラナダ", "Xứ Yr / Cảng Granada"),
        ("Swordsman of Yr & Holmes's First Mate", "ユールの剣士・ホームズの右腕", "Kiếm sĩ xứ Yr & Cánh tay phải của Holmes"),
        (
            "A cynical, laid-back swordmaster from the distant land of Yr who serves as Holmes's trusted first mate and older brother figure. Carrying the cursed Dullahan blade and deeply bound to Sierra, he hides old wounds behind dry humor.",
            "辺境ユール出身の飄々とした剣士にしてホームズの頼れる相棒。魔剣デュラハンを振るい、魔女シエラとの奇妙な縁を背負いながらホームズ隊の前衛を支える。",
            "Kiếm sĩ phóng khoáng đến từ vùng đất Yr và là phó chỉ huy thân tín của Holmes. Sử dụng thanh ma kiếm ★Dullahan, anh mang trong mình mối nhân duyên sâu sắc với nữ phù thủy Sierra."
        ),
        (
            "Appears with Holmes on Map 8; if Shigen falls before Map 31, Sierra arrives early via the Dullahan resurrection tie.",
            "第8章でホームズと共に参戦。魔剣デュラハンや魔女シエラを巡る隠しイベントを持つ重要キャラクター。",
            "Xuất chiến từ Chương 8 cùng Holmes; có sự kiện đặc biệt gắn liền với ma kiếm Dullahan và phù thủy Sierra."
        ),
        (
            "Departs peacefully after the final battle alongside Sierra if both survive, leaving Granada in safe hands.",
            "戦後はシエラが生存していれば彼女と共に旅立ち、かつての因縁を越えた静かな道を選んだ。",
            "Cùng Sierra rời đi tìm cuộc sống bình yên sau trận chiến cuối cùng nếu cả hai sống sót."
        ),
    ),
    39: (
        ("Kingdom of Verje", "ヴェルジェ", "Vương quốc Verje"),
        ("Gentle Bishop of Verje", "ヴェルジェの温厚な司祭", "Giám mục nhân từ xứ Verje"),
        (
            "A serene minister in service of Count Marlon at Verje, offered among the four First Pick volunteers after Map 1. Bringing rare Defense/Enarmor support staves and steady healing, he stabilizes Runan's vanguard.",
            "マーロン伯に仕えるヴェルジェの温厚な司祭。選択候補の中で希少な「まもりの杖」と安定した回復能力を持ち、難所の続く中盤のリュナン軍を鉄壁に支える。",
            "Vị tư tế điềm đạm phụng sự Bá tước Marlon tại Verje, một trong bốn tùy tùng tình nguyện sau Chương 1. Sở hữu cây gậy ★Enarmor tăng thủ quý giá, ông giúp đội hình Runan trụ vững qua nhiều ải khó."
        ),
        (
            "Select from Count Marlon's First Pick in Verje (after Map 1) or Second Pick interlude for Lee and his Defense Staff.",
            "第1章後（または第2回選択）のヴェルジェで選択すると、貴重な「まもりの杖」と共に仲間にできる。",
            "Có thể chọn tại Verje sau Chương 1 hoặc lần chọn thứ hai để nhận gậy ★Enarmor quý giá."
        ),
        (
            "Returns to rebuild Verje's battered churches and tend to the faithful in peace.",
            "戦後は戦災を受けたヴェルジェの教会を修復し、静かな祈りの日々へと戻った。",
            "Trở về trùng tu các thánh đường tại Verje và chăm lo cho người dân trong hòa bình."
        ),
    ),
    40: (
        ("Kingdom of Verje", "ヴェルジェ", "Vương quốc Verje"),
        ("Proud Young Cavalier of Verje", "ヴェルジェの誇り高き女騎士", "Nữ kỵ sĩ trẻ kiêu hãnh xứ Verje"),
        (
            "A spirited young noblewoman and lancer of Verje who idolizes her commander Raffin and competes playfully for his attention. Brave even when outmatched, she grows rapidly once deployed on the front lines.",
            "ラフィン隊長を深く敬愛し、一人前の騎士として認められたい一心で戦場に立つヴェルジェの女騎士。未熟ながらも素直な努力家。",
            "Nữ kỵ sĩ trẻ đầy nhiệt huyết xứ Verje luôn hết lòng ngưỡng mộ và muốn chứng tỏ bản thân trước đội trưởng Raffin."
        ),
        (
            "Automatically joins Runan's army at Verje after Map 1 / before Map 2 alongside Raffin.",
            "第1章クリア後のヴェルジェにて、ラフィンと共にリュナン軍へ自動加入する。",
            "Tự động gia nhập cùng Raffin tại Verje sau Chương 1 / trước Chương 2."
        ),
        (
            "Remains an enthusiastic knight in Verje's restored chivalry at Raffin's side.",
            "戦後もラフィンの傍らでヴェルジェ騎士団の復興に励み、念願の成長を遂げた。",
            "Tiếp tục kề vai sát cánh cùng Raffin trong hàng ngũ kỵ sĩ xứ Verje."
        ),
    ),
    41: (
        ("Principality of Barge", "バージェ", "Xứ Barge"),
        ("Stern Female Commander of Barge", "バージェの誇り高き女将軍", "Nữ tướng nghiêm nghị xứ Barge"),
        (
            "A disciplined, aristocratic Paladin from Barge forced onto the front lines alongside her faithful retainer Billford. Once freed from imperial coercion at Map 10, she fights wholeheartedly for justice.",
            "部下ビルフォードを従えるバージェの厳格な女騎士。帝国の圧政に不本意ながら従っていたが、第10章で解放された後はリュナン軍の頼れる騎兵として戦う。",
            "Nữ Paladin nghiêm khắc xuất thân quý tộc xứ Barge, buộc phải ra trận cùng cận vệ Billford dưới sức ép Đế quốc cho tới khi được giải thoát ở Chương 10."
        ),
        (
            "Avoid defeating her or Billford in Map 10; she joins automatically as soon as Runan seizes the castle.",
            "第10章でビルフォードと共に撃破せず城を制圧することで、解放軍へ加入する。",
            "Không hạ cô hay Billford ở Chương 10; cả hai tự động gia nhập khi Runan chiếm thành."
        ),
        (
            "Returns to restore order in Barge with Billford serving loyally at her shoulder.",
            "戦後はビルフォードを伴って故郷バージェへ戻り、秩序と誇りある領地を再建した。",
            "Trở về khôi phục trật tự tại quê nhà Barge cùng sự phò tá tận tụy của Billford."
        ),
    ),
    43: (
        ("Kingdom of Verje", "ヴェルジェ", "Vương quốc Verje"),
        ("Vengeful Axe Knight of Verje", "誇り高きヴェルジェの斧騎士", "Kỵ sĩ Rìu quả cảm xứ Verje"),
        (
            "A brooding, principled knight from Verje carrying quiet sorrow over his sister Letena's fate. Mastering axes on horseback and dismounted, he volunteers under Count Marlon to aid Runan's army.",
            "妹レティーナの身の上を案じ、静かな怒りを胸に秘めるヴェルジェの斧騎士。マーロン伯のもとから志願兵として名乗りを上げ、やがて妹との再会を果たす。",
            "Chàng kỵ sĩ rìu trầm tính xứ Verje luôn day dứt về em gái Letena. Anh tình nguyện gia nhập dưới lời tiến cử của Bá tước Marlon để tìm đường đoàn tụ cùng em gái."
        ),
        (
            "Available from Count Marlon's First Pick in Verje (after Map 1) or Second Pick interlude.",
            "第1章後（または第2回選択）のヴェルジェで4名の候補の中から選択して仲間にできる。",
            "Có mặt trong danh sách lựa chọn tại Verje sau Chương 1 hoặc lần chọn thứ hai."
        ),
        (
            "Reconciles with his past and rebuilds Verje's lands if Letena finds happiness.",
            "戦後は過去の因縁に決着をつけ、故郷ヴェルジェの地で静かに生き抜いた。",
            "Khép lại nỗi buồn quá khứ và góp sức tái thiết quê hương Verje."
        ),
    ),
    44: (
        ("Gram / Kingdom of Welt", "グラム", "Vùng Gram / Welt"),
        ("Dedicated Youth & Brother of Raquel", "ラケルの弟・純朴な弓兵", "Cung thủ chất phác & Em trai Raquel"),
        (
            "Raquel's earnest younger brother from Gram who joined the palace guard so his gentle sister would never have to draw a lethal arrow again. Visiting House (2,2) in Map 4 with him triggers a touching sibling gift.",
            "不殺の誓いを立てた姉ラケルを支えるため自ら弓を取った弟。第4章の民家(2,2)に先に入ると姉から特製の弓を託される微笑ましい一幕がある。",
            "Em trai tận tụy của nữ cung thủ Raquel, tình nguyện gia nhập quân ngũ để bảo vệ chị gái. Cho cậu ghé nhà (2,2) ở Chương 4 trước sẽ nhận được cây cung gỗ đặc biệt."
        ),
        (
            "Available at Verje (First or Second Pick); rewards a Wooden Bow if he visits Raquel's Map 4 house first.",
            "ヴェルジェでの選択加入候補。仲間にした状態で第4章(2,2)の民家を訪れると特別な弓を入手できる。",
            "Có thể chọn tại Verje; kích hoạt quà tặng cung đặc biệt nếu ghé nhà Raquel ở Chương 4 trước."
        ),
        (
            "Watches over Gram's peaceful villages alongside Raquel once the war ends.",
            "戦後は姉ラケルと共に故郷グラムへ帰り、平和な狩猟の日々を取り戻した。",
            "Cùng chị gái Raquel trở về vùng Gram thanh bình."
        ),
    ),
    45: (
        ("Principality of Barge", "バージェ", "Xứ Barge"),
        ("Chivalrous Captain of Barge", "バージェの忠臣・竜騎士候補", "Đội trưởng Kỵ sĩ chính trực xứ Barge"),
        (
            "A seasoned, noble cavalier from Barge who accompanies young Esther while guarding Princess Sasha's allies. Versatile enough to ride either a warhorse or promote into a soaring Dragon Knight, he epitomizes chivalry.",
            "エステルを導くバージェ出身の騎士道精神あふれる将校。地上戦のみならずクラスチェンジ後はドラゴンナイトとして空を翔ける万能の騎士。",
            "Vị kỵ sĩ mẫu mực từ Barge đồng hành cùng Esther giúp đỡ Quân Giải phóng. Đáng tin cậy ở mọi chiến địa và có thể thăng cấp thành Kỵ sĩ Rồng."
        ),
        (
            "Joins automatically at Verje after Map 1 / before Map 2 together with Esther.",
            "第1章クリア後のヴェルジェにてエステルと共にリュナン軍へ自動加入する。",
            "Tự động gia nhập ở Verje sau Chương 1 / trước Chương 2 cùng Esther."
        ),
        (
            "Helps unite Barge and Verje's chivalric orders in the post-war peace, mentoring Esther with pride.",
            "戦後はバージェとヴェルジェの騎士団をまとめ上げ、成長したエステルを誇りに見守った。",
            "Cùng Esther cống hiến cho nền hòa bình lâu dài giữa Barge và Verje."
        ),
    ),
    47: (
        ("Kingdom of Canaan", "カナン王国", "Vương quốc Canaan"),
        ("Lost Prince of Canaan & Hero of Yutona", "カナンの失われた王子・英雄", "Hoàng tử thất lạc của Canaan & Anh hùng Yutona"),
        (
            "Long-lost heir to Canaan's royal house and older brother of Neyfa, hidden for years under sage Alfred's protection after palace betrayal. Appearing alongside Tia at Kranion and the final shrine, he wields Canaan's Holy Sword.",
            "かつて王宮の陰謀で姿を消したカナン王家の正統な王子にしてネイファの兄。賢者アルフレッドに守られて育ち、終盤の決戦ではティーエと共に4人の英雄の1人として邪神に立ち向かう。",
            "Hoàng tử thất lạc của vương triều Canaan và là anh trai của Thánh nữ Neyfa, được hiền triết Alfred nuôi dưỡng bí mật suốt nhiều năm trước khi cầm Thánh kiếm Canaan chiến đấu ở trận cuối."
        ),
        (
            "Appears as an allied guest in Map 21 and joins permanently in Map 40 alongside Tia and Alfred for the endgame against Gerxel.",
            "第21章にNPC援軍として現れた後、第40章最終決戦でティーエ・アルフレッドと共に正式加入する。",
            "Xuất hiện hỗ trợ ở Chương 21 rồi chính thức tham chiến trong đội hình Chương 40 đối đầu Tà thần Gerxel."
        ),
        (
            "Restores honor to a shattered Canaan alongside his surviving kin and Tia, turning a martial kingdom toward peace.",
            "邪神討伐後は荒廃したカナン王国の再建を担い、武門の国を平和へと導いた。",
            "Lãnh trách nhiệm tái thiết Vương quốc Canaan sau khi Tà thần bị phong ấn, đưa đất nước hướng về hòa bình."
        ),
    ),
    49: (
        ("Leda / Lost Royal Bloodline", "ユトナ・大地の巫女", "Dòng dõi Thánh nữ Đất"),
        ("Maiden of the Earth Dragon Kranion", "大地の巫女・気高き剣姫", "Thánh nữ Địa Long Kranion"),
        (
            "Strong-willed, regal Maiden of the Earth Dragon Kranion who fights with both sword and royal grace at Sennet's side. Raised by Richard and Alfred away from Gerxel's grasp, she returns in Endgame to shatter the dark seal.",
            "大地の竜クラニオンの血を継ぐ気高き巫女にして剣姫。リチャードやセネトに守られながら成長し、第40章では聖剣レダを携えて邪神ガーゼルとの最終決戦に臨む。",
            "Thánh nữ mang ấn ký Địa Long Kranion, sở hữu khí chất vương giả và tài kiếm pháp xuất chúng. Lớn lên dưới sự bảo hộ của Richard và Alfred, nàng sát cánh cùng Sennet trong trận chiến cuối."
        ),
        (
            "Briefly aids Holmes as an NPC in Map 21, then joins Runan & Holmes in Map 40 with Sennet and Alfred.",
            "第21章でセネトらと援軍登場し、第40章で最終決戦メンバーとして正式参戦する。",
            "Xuất hiện chi viện ở Chương 21 và chính thức gia nhập ở Chương 40."
        ),
        (
            "Stands beside Sennet as one of the four guardians who brought Lieberia's long war to a close.",
            "戦後はセネトの傍らで新たな大陸の平和を見守り、4人の巫女の使命を全うした。",
            "Sát cánh cùng Sennet kiến tạo kỷ nguyên mới sau khi hoàn thành sứ mệnh của Tứ Đại Thánh nữ."
        ),
    ),
    53: (
        ("Port Granada", "グラナダ港", "Cảng Granada"),
        ("Spunky Orphan Thief of Holmes's Ship", "元気な少年盗賊・ユニ", "Cậu nhóc đạo chích lanh lợi"),
        (
            "An upbeat young orphan rescued by Holmes and adopted onto his ship alongside Xeno and Katri. Though small, his nimble lockpicking and fearless loyalty make him indispensable on treasure-laden raids.",
            "ホームズに拾われ海賊船の一員となった快活な少年盗賊。小柄ながら度胸が据わっており、ゼノやカトリを慕いながら鍵開けや偵察で隊に貢献する。",
            "Cậu bé mồ côi lém lỉnh được Holmes cưu mang cùng Xeno và Katri. Nhỏ con nhưng gan dạ và nhanh nhẹn, cậu đảm nhận việc mở khóa và trinh sát cho hải đoàn."
        ),
        (
            "Joins on Map 8 alongside Holmes, Katri, and Xeno, serving as Holmes's primary early Thief.",
            "第8章でホームズやゼノらと共に加入し、ホームズ隊の頼れる盗賊役を担う。",
            "Gia nhập từ Chương 8 cùng Holmes, Katri và Xeno."
        ),
        (
            "Grows up aboard Granada's bustling docks under Holmes and Xeno's watchful eyes.",
            "戦後はグラナダの港でホームズやゼノに見守られながら逞しく成長した。",
            "Trưởng thành khỏe mạnh tại cảng Granada dưới sự dìu dắt của Holmes và Xeno."
        ),
    ),
    65: (
        ("Taurus Frontier", "トーラス", "Vùng Taurus"),
        ("Gentle Priestess & Rescued Dancer", "心優しきシスター・プラム", "Nữ tu nhân hậu & Vũ công của đội"),
        (
            "A timid yet resilient young girl raised by Bartz and their grandfather in Torus Village—later revealed to be Lord Lionheart's missing daughter. Initially a modest priestess, she awakens her Dance talent after surviving the theater master in Oaks (Map 14).",
            "トーラス村でバーツと祖父に育てられた気弱な少女（実はレオンハートの娘）。序盤は回復役のシスターとして旅を共にするが、第14章オークスで踊りの師匠に囚われた事件を経て「踊り子」へと転身する。",
            "Cô gái nhút nhát được Bartz và ông nội nuôi lớn tại Làng Torus, về sau được hé lộ là con gái thất lạc của Lionheart. Khởi đầu là tu nữ trị thương, cô thức tỉnh kỹ năng Vũ công sau sự kiện thoát khỏi tên bầu sô ở Oaks (Chương 14)."
        ),
        (
            "Joins alongside Bartz at Map 2 and gains the Dance ability via the House (8,8) event in Map 14.",
            "第2章でバーツらと共に加入。第14章オークスの民家イベントにより唯一無二の「踊る」能力を得る。",
            "Gia nhập ở Chương 2 cùng Bartz và mở khóa kỹ năng Vũ công độc nhất tại Chương 14."
        ),
        (
            "Lives peacefully back in Welt with Bartz, dancing only to celebrate harvests and festivals.",
            "戦後はバーツと共にウェルトへ帰り、祭りの日に笑顔で舞う平穏な日々を送った。",
            "Sống bình yên bên anh nuôi Bartz tại Welt, nhảy múa trong những ngày hội mùa."
        ),
    ),
    68: (
        ("Kingdom of Welt", "ウェルト王国", "Vương quốc Welt"),
        ("Missing King of Welt", "行方不明だったウェルト国王", "Quốc vương mất tích của Welt"),
        (
            "Sasha's father and the rightful King of Welt, presumed lost years ago during the catastrophic Balt campaign. Returning disguised as a rugged general, he rejoins Runan on the road to Reeve to liberate their kingdoms together.",
            "かつてバルト戦役で行方不明とされていたサーシャの父・ウェルト国王ロファール。長年の潜伏を経て素性を明かし、娘サーシャやリュナンと共に祖国と大陸の解放へ立ち上がる。",
            "Quốc vương mất tích của Vương quốc Welt và là cha của Công chúa Sasha. Sau nhiều năm ẩn danh từ sau chiến dịch Balt, ngài trở lại sát cánh cùng Runan và con gái trong trận chiến giải phóng đại lục."
        ),
        (
            "Automatically spawns on Turn 1 of Map 19 and joins Runan's army with a Knight Crest.",
            "第19章1ターン目にリュナン軍へ自動合流し、強力な上級騎士として即戦力となる。",
            "Tự động xuất hiện ở Lượt 1 Chương 19 và gia nhập cùng vật phẩm Knight Crest."
        ),
        (
            "Reclaims his crown in Welt alongside Queen Liza and Princess Sasha, guiding the realm into prosperity.",
            "戦後はリーザ王妃とサーシャ王女の下へ戻り、名君としてウェルト王国を治めた。",
            "Đoàn tụ cùng Vương hậu Liza và Công chúa Sasha, tiếp tục trị vì Welt hưng thịnh."
        ),
    ),
    69: (
        ("Il Village", "イルの村", "Làng Il"),
        ("Legendary Master Swordsman (Yoda the Runeblade)", "伝説の剣聖・ヨーダ", "Kiếm thánh huyền thoại"),
        (
            "Known as Yoda the Runeblade, the peerless Swordmaster of Il Village who fathered Julia and raised Shigen after Carla abandoned him. Testing Holmes's mettle in Map 30, he joins with unmatched Astra mastery.",
            "「魔剣のヨーダ」の異名を持ち、イルの村の道場を守ってきた伝説の剣聖。ジュリアの実父であり、カルラに手放されたシゲンを引き取って育てた師匠として第30章からホームズ隊へ加わる。",
            "Danh trấn với hiệu Yoda Ma Kiếm, bậc Kiếm thánh tại Làng Il, cha ruột của Julia và ân sư nuôi dưỡng Shigen từ nhỏ. Sau khi thử thách Holmes ở Chương 30, ông chính thức nhập đội."
        ),
        (
            "Joins Holmes automatically upon clearing Map 30, bringing elite Swordmaster stats and Astra/Luna prowess.",
            "第30章クリア後にホームズ隊へ正式加入し、剣聖の名に恥じない圧倒的剣技を発揮する。",
            "Tự động gia nhập đội Holmes sau khi hoàn thành Chương 30."
        ),
        (
            "Vanishes quietly once Gerxel falls, returning to mountain solitude as a living myth.",
            "邪神討伐を見届けた後は再び人里離れた修行の地へと戻り、生ける伝説として語り継がれた。",
            "Ẩn cư trở lại nơi núi non sau chiến thắng cuối cùng, lưu danh như một huyền thoại sống."
        ),
    ),
    70: (
        ("Arcana / Desert Oasis", "アルカナ", "Xứ Arcana"),
        ("Wandering Cleric of the Desert Sands", "砂漠を旅する癒やしのシスター", "Nữ tu lang thang vùng sa mạc"),
        (
            "A compassionate cleric wandering the harsh Arcana frontier to heal travelers caught in the war. She offers her gentle service at House (7,22) in Map 25 whenever Letena is not seeking sanctuary there.",
            "戦乱に荒れる辺境を旅して人々を癒やしていたアルカナのシスター。レティーナのイベントが発生しない場合、第25章の民家(7,22)でホームズやリュナンに同行を申し出る。",
            "Nữ tu sĩ nhân hậu vùng Arcana chu du khắp vùng sa mạc chữa trị cho người dân. Cô sẵn sàng gia nhập từ nhà (7,22) ở Chương 25 nếu không thực hiện chuỗi sự kiện Letena."
        ),
        (
            "Recruited at House (7,22) on Map 25 if the Letena recruitment chain was skipped or missed.",
            "第25章でレティーナの条件を満たしていない場合、民家(7,22)を訪問することで仲間に加わる。",
            "Chiêu mộ tại nhà (7,22) Chương 25 nếu không làm chuỗi sự kiện của Letena."
        ),
        (
            "Continues traveling Lieberia's deserts as a tireless healer bringing comfort to remote settlements.",
            "戦後も辺境の村々を巡り歩き、癒やしの杖で砂漠の民を支え続けた。",
            "Tiếp tục hành trình chữa bệnh cho dân nghèo khắp các vùng sa mạc xa xôi."
        ),
    ),
    72: (
        ("Temple of Trente", "トレントの神殿", "Thần điện Trente"),
        ("Thunder Priestess of Trente", "トレント神殿の雷魔道士・エリシャ", "Nữ tu Lôi pháp xứ Trente"),
        (
            "A sharp-witted Thunder Mage and priestess from the Temple of Trente, daughter of Nina, raised in Mahl alongside Sage Alfred, and captured by bandits while traveling toward the Temple of Mars. Rescued by Samson and Holmes in Map 11, she brings thunder magic to the fleet.",
            "トレント神殿出身の気丈な雷魔道士（ニーナの娘で、マールで賢者アルフレッドと共に育った）。マルス神殿へ向かう途上で山賊に捕らわれていたところをサムソンとホームズに救出され、強力な雷魔法で仲間を支える。",
            "Nữ tu sĩ Lôi hệ thông minh xuất thân từ Thần điện Trente, con gái của Nina và lớn lên tại Mahl bên Hiền triết Alfred. Bị sơn tặc bắt khi đang trên đường tới Thần điện Mars, cô được Samson và Holmes giải cứu ở Chương 11."
        ),
        (
            "Starts trapped in Map 11 Taurus Caves; rescue and keep her alive to retain her in Holmes's squad.",
            "第11章トーラス洞窟で孤立しているところを救出するとホームズ隊に加わる。",
            "Giải cứu và giữ cô an toàn trong hang Taurus ở Chương 11 để gia nhập đội Holmes."
        ),
        (
            "Helps restore Leda's scholarly temples and refuses to let Samson outwork her even in peacetime.",
            "戦後は荒廃したレダ王国の再興に携わり、サムソンらと交流を続けながら魔道を究めた。",
            "Góp phần phục hưng Leda và tiếp tục giữ mối quan hệ gắn bó với Samson."
        ),
    ),
    73: (
        ("Kingdom of Leda / Pegasus Corps", "レダ・ペガサス騎士団", "Xứ Leda / Đội Kỵ sĩ Thiên mã"),
        ("Eldest of the Three Pegasus Sisters", "ペガサス三姉妹の長姉", "Chị cả trong Tam tỷ muội Thiên mã"),
        (
            "The determined eldest sister of Martel and Frau, separated from her family when Kranion's dark vanguard swept across the border. Reunited through her sisters' pleas, she transforms into a mighty Dragon Knight.",
            "マーテルとフラウの長姉。戦乱の中で妹たちと離れ離れとなっていたが、魔竜クラニオン戦での再会を通じて姉妹の絆を取り戻し、解放軍へと合流する。",
            "Chị cả trong ba chị em Thiên mã cùng Martel và Frau, từng bị chia cắt trong chiến loạn. Nhờ tiếng gọi của hai cô em gái ở trận Kranion, cô trở lại chiến đấu như một Kỵ sĩ Rồng thiện chiến."
        ),
        (
            "Appears as an NPC in Map 21 and joins Runan's army in Map 34 Total War.",
            "第21章でNPCとして登場したのち、第34章総力戦にてリュナン軍へ正式加入する。",
            "Xuất hiện dưới dạng NPC ở Chương 21 và chính thức gia nhập quân Runan tại Chương 34."
        ),
        (
            "Celebrates her long-awaited reunion with Martel and Frau, soaring proudly across freed skies.",
            "戦後は姉二人との再会を喜びながら、再び三姉妹仲良く祖国の大空を守った。",
            "Đoàn tụ hạnh phúc bên hai chị gái Martel và Frau trên bầu trời hòa bình."
        ),
    ),
    74: (
        ("Village of Gram / Welt", "グラムの村", "Làng Gram"),
        ("Child of Brigid & Non-Lethal Master Archer", "ブリギッドの娘・不殺の名射手", "Nữ thần tiễn giữ lời thề bất sát"),
        (
            "A somber, supremely gifted Sniper from Gram whose past tragedy led her to swear never to take a human life. Her Master Bow leaves human foes at 1 HP for training comrades—though she strikes monsters without mercy.",
            "過去の悲劇から「人を殺めない」誓いを立てたグラムの凄腕狙撃手。敵の人間は必ずHP1で残す特殊仕様を持つため育成の削り役に最適で、魔物相手には容赦ない必殺の矢を放つ。",
            "Nữ xạ thủ thiên tài vùng Gram từng thề không bao giờ tước đoạt mạng người sau bi kịch gia đình. Mũi tên của cô luôn chừa đối thủ còn 1 HP (rất tiện luyện cấp), nhưng tiêu diệt ma thú không chút khoan nhượng."
        ),
        (
            "Recruited at the NW House (2,2) in Map 4 (let Luca visit first for his Wooden Bow, then visit with Sasha or Runan).",
            "第4章北西の民家(2,2)で加入。先にルカで訪ねて弓を受け取ってからサーシャ等で訪問すると完璧。",
            "Chiêu mộ tại nhà Tây Bắc (2,2) Chương 4 (cho Luca ghé trước lấy cung rồi dùng Sasha/Runan thu phục)."
        ),
        (
            "Watches quietly over Gram alongside her younger brother Luca, grateful she never broke her sacred vow.",
            "戦後は弟ルカと共に故郷グラムの村へ戻り、不殺の誓いを守り抜いたまま静かに暮らした。",
            "Trở về quê hương Gram cùng em trai Luca, giữ trọn lời thề bất sát suốt đời."
        ),
    ),
    75: (
        ("Oasis Brahd / Leda", "ブラード・レダ", "Ốc đảo Brahd / Leda"),
        ("Cheerful Traveling Songstress", "歌姫・旅のシスター", "Nữ tu ca hát lạc quan"),
        (
            "A radiant, carefree young cleric in Brahd whose melodic voice and Power Staff lift weary soldiers' spirits. Traveling with Holmes's fleet, she turns every tense siege into a battle worth singing about.",
            "ブラードで出会う明るく陽気な少女シスター。美しい歌声と魔力・攻撃支援の杖でホームズ隊の士気を高め、シビアな戦場に温かな彩りを与える。",
            "Nữ tu sĩ trẻ yêu ca hát gặp gỡ tại ốc đảo Brahd. Giọng hát trong trẻo cùng cây gậy cường hóa giúp cô trở thành nguồn cổ vũ tinh thần quý giá cho đội Holmes."
        ),
        (
            "Joins automatically during Map 15 at Brahd Oasis alongside Frau and San.",
            "第15章オアシスの街ブラードにて、フラウやサンと同時期にホームズ隊へ加わる。",
            "Tự động gia nhập trong Chương 15 tại Ốc đảo Brahd cùng Frau và San."
        ),
        (
            "Travels Lieberia as a beloved songstress spreading hope and melodies through rebuilt towns.",
            "戦後は歌姫として各地の街を巡り、美しい歌声で復興する人々に笑顔を届けた。",
            "Chu du khắp các thị trấn tái thiết như một ca sĩ mang tiếng hát xoa dịu lòng người."
        ),
    ),
    77: (
        ("Principality of Arless / Canaan", "アーレス・カナン", "Xứ Arless / Canaan"),
        ("The Panther & Veteran Ballistician", "黒豹・アーレスの弩騎兵", "Chiến xa pháo thủ biệt hiệu Báo Đen"),
        (
            "A gruff, veteran Wood Shooter / Ballistician and old comrade-in-arms of Mintz from Arless. Though hesitant to turn against Canaan's orders at first, a frank talk from Mintz persuades him to bring his long-range siege bow to Runan.",
            "「黒豹」の通り名を持つアーレス出身の老練なシューター。ミンツの旧友であり、第34章の総力戦の最中にミンツの説得を受けてカナン軍から解放軍へと寝返る。",
            "Pháo thủ kỳ cựu biệt hiệu Báo Đen và là chiến hữu lâu năm của Mintz. Giữa trận đại chiến Chương 34, cuộc trò chuyện với Mintz đã thuyết phục ông quay nòng pháo hỗ trợ Quân Giải phóng."
        ),
        (
            "Spawns on Turn 10 of Map 34 Total War; deploy Mintz and speak with him to recruit him.",
            "第34章10ターン目に出現するため、ミンツを出撃させて話しかけることで仲間に迎えられる。",
            "Xuất hiện ở Lượt 10 Chương 34; đưa Mintz nói chuyện để chiêu mộ."
        ),
        (
            "Retires peacefully to Arless with Mintz and Leonie, swapping siege engines for quiet fields.",
            "戦後はミンツやレニーと共にアーレスへ戻り、戦火を離れた穏やかな余生を送った。",
            "Nghỉ hưu thanh thản tại quê hương Arless cùng vợ chồng Mintz và Leonie."
        ),
    ),
    83: (
        ("Leda / Sanctuary Scholars", "ユトナの賢者", "Hiền triết cổ đại"),
        ("Repentant Sage & Guardian of Sennet", "悔悟の賢者・セネトの後見人", "Hiền triết hối lỗi & Người bảo hộ Sennet"),
        (
            "An ancient, remorseful Sage who once watched tragedy consume the royal bloodlines and swore to protect Prince Sennet and Princess Tia in exile. Entering the final sanctuary in Map 40, he lends legendary forbidden magic to finish Gerxel.",
            "かつての過ちを悔い、幼いセネトとティーエを守り抜いた孤高の大賢者。第40章最終決戦でセネトらと共に参戦し、禁断の上位魔法で邪神ガーゼル撃破の要となる。",
            "Bậc đại hiền triết từng mang mặc cảm lỗi lầm quá khứ, nguyện dành phần đời bảo vệ Sennet và Tia trong bí mật. Ông xuất trận ở Chương 40 với kho ma pháp tối thượng giúp tiêu diệt Tà thần."
        ),
        (
            "Joins automatically at Map 40 alongside Sennet and Tia for the final battle against Guenchaos and Gerxel.",
            "第40章でセネト・ティーエと共に参戦し、終盤の魔道火力と回復を一手に担う。",
            "Gia nhập tự động ở Chương 40 cùng Sennet và Tia cho trận chiến cuối cùng."
        ),
        (
            "Finds long-sought absolution after Gerxel's seal is restored and passes his wisdom on to younger scholars.",
            "邪神封印を見届けて長年の罪悪感から救われ、次世代へ叡智を伝えて静かに余生を終えた。",
            "Thanh thản chuộc lại lỗi lầm khi Tà thần bị đánh bại và truyền thụ tri thức cho thế hệ sau."
        ),
    ),
    84: (
        ("Erial Mercenaries", "エリアルの傭兵", "Lính đánh thuê xứ Erial"),
        ("Warrior of Erial & Chivalrous Axe Veteran", "エリアルの闘士・義理堅き斧使い", "Chiến binh xứ Erial trượng nghĩa"),
        (
            "A tough, honor-bound Axe Fighter from Erial hired by Alicia to explore Taurus Caves. Outnumbered by monsters yet refusing to abandon his young client, he gladly signs on with Holmes's crew for steady action.",
            "エリシャの護衛として雇われていたエリアル出身の豪胆な斧戦士。報酬以上に義理を重んじる男で、魔物の巣窟トーラス洞窟でも最後までエリシャを守り抜いた。",
            "Chiến binh rìu gan dạ từ Erial được Alicia thuê bảo vệ vào hang Taurus. Trọng nghĩa hơn tiền bạc, anh thà liều mạng chứ không bỏ rơi thân chủ, rồi gia nhập luôn đội của Holmes."
        ),
        (
            "Joins on Turn 1 of Map 11 in Taurus Caves alongside Holmes to rescue Alicia.",
            "第11章トーラス洞窟の開幕時にホームズ隊へ参戦し、孤立するエリシャの救出に奔走する。",
            "Gia nhập ngay Lượt 1 Chương 11 tại hang Taurus để giải cứu Alicia."
        ),
        (
            "Remains a fiercely dependable mercenary and close friend of Alicia long after Taurus Caves.",
            "戦後もエリシャとの縁を保ちながら各地を巡り、義に厚い傭兵として名を残した。",
            "Tiếp tục giữ tình bằng hữu bền chặt với Alicia và lưu danh lính đánh thuê nghĩa hiệp."
        ),
    ),
    85: (
        ("Brahd Oasis", "ブラードの街", "Ốc đảo Brahd"),
        ("Youth of Brahd Searching for His Sister", "姉レネを捜すブラードの少年", "Thiếu niên xứ Brahd đi tìm chị gái"),
        (
            "A courageous teenage swordsman from Brahd who risks everything on Mars Harbor in desperate pursuit of his kidnapped sister Renee. Inspired by Holmes's solidarity, he trains tirelessly until he finds her in Granada.",
            "連れ去られた姉レネを追い求めてマルス港まで辿り着いたブラードの少年剣士。ホームズに救われて仲間となり、第29章でついに姉との再会を果たす。",
            "Chàng kiếm sĩ trẻ dũng cảm rời quê nhà Brahd để tìm người chị gái Renee bị bắt cóc. Được Holmes giúp đỡ ở cảng Mars, cậu bền bỉ chiến đấu cho tới ngày gặp lại chị ở Granada."
        ),
        (
            "Spawns at the vanguard of Map 12; protect him and speak with Holmes, then use him to talk to Renee in Map 29.",
            "第12章マルス港で孤立しているためホームズで話しかけて救出・加入させ、第29章では姉レネを説得する。",
            "Được Holmes giải cứu và thu phục ở Chương 12 tại Cảng Mars; sau đó trực tiếp chiêu mộ chị gái Renee ở Chương 29."
        ),
        (
            "Walks home to Brahd beside Renee, stronger and wiser for every trial along Holmes's voyage.",
            "戦後は再会した姉レネと共に故郷ブラードへ戻り、頼もしい青年へと成長した。",
            "Trở về quê hương Brahd bình yên bên chị gái Renee."
        ),
    ),
    87: (
        ("Senay Seas / Thief Guild", "セネーの海", "Vùng biển Senay"),
        ("Shigen's Devoted & Sharp-Witted Rival Thief", "シゲンを追い回す女盗賊", "Nữ đạo tặc sắc sảo & Người si mê Shigen"),
        (
            "A theatrical, nimble Myrmidon/Thief serving temporarily under bandit boss Maerchen while harboring an obsessive crush on Shigen. Once Shigen calls her out aboard the Senay ships, she gleefully turns on the pirates.",
            "シゲンにぞっこんで彼を追いかけて海賊メルヘンの船に紛れ込んでいた変り種の女盗賊。第13章でシゲンやホームズに話しかけられると大喜びで寝返る。",
            "Nữ đạo chích lắm chiêu từng trà trộn lên tàu hải tặc của Maerchen chỉ vì... theo đuổi Shigen. Ngay khi Shigen hoặc Holmes bắt chuyện ở Chương 13, cô lập tức đổi phe đầy hào hứng."
        ),
        (
            "Appears on the enemy deck during Map 13; talk to her with Shigen or Holmes to recruit her.",
            "第13章セネイの海竜にて敵船に登場。シゲンまたはホームズで会話すると仲間に加わる。",
            "Xuất hiện trên boong tàu địch ở Chương 13; dùng Shigen hoặc Holmes nói chuyện để chiêu mộ."
        ),
        (
            "Continues trailing Shigen's adventures—or opening her own lively guild—depending on how Shigen's story ends.",
            "戦後はシゲンの背中を追い続けながら、自らの才覚で華麗に生き抜いたという。",
            "Tiếp tục dõi theo hành trình của Shigen hoặc tự gây dựng tên tuổi riêng sau chiến tranh."
        ),
    ),
    88: (
        ("Principality of Salia", "サリア公国", "Công quốc Salia"),
        ("Defender of Salia & Veteran General", "老将ザカリア・サリアの重鎮", "Lão tướng trung kiên xứ Salia"),
        (
            "A stoic, battle-scarred General defending Salia who once sheltered young Katri in secret before being forced back onto the lines. Seeing Katri alive and safe beside Holmes moves the old soldier to lay down his hostility.",
            "かつて幼いカトリを密かに庇護していたサリアの老将軍。帝国の命令で第22章の防衛戦に立たされるが、カトリと再会することで誇り高き古兵としてホームズ隊へ加わる。",
            "Vị lão tướng dày dạn trận mạc xứ Salia từng âm thầm che chở cho Katri thuở nhỏ. Dù bị ép trấn giữ phòng tuyến Chương 22, cuộc hội ngộ với Katri khiến ông đặt niềm tin vào đội Holmes."
        ),
        (
            "Boss of Map 22; do NOT kill him—bring Katri into range to talk and recruit this tanky General.",
            "第22章のボスとして登場するが倒さずにカトリで話しかけると仲間になる。",
            "Là tướng trấn giữ Chương 22; tuyệt đối không hạ ông mà hãy đưa Katri lại gần để thuyết phục gia nhập."
        ),
        (
            "Retires peacefully in restored Salia, watching over Katri like a proud grandfather.",
            "戦後は復興したサリアで静かに余生を送り、成長したカトリを孫のように見守り続けた。",
            "Nghỉ hưu thanh bình tại Công quốc Salia và dõi theo Katri như người ông hiền từ."
        ),
    ),
    146: (
        ("Senay Seas / Bandit Fleet", "セネー海域", "Vùng biển Senay"),
        ("Notorious Pirate Boss & Comic Opportunist", "大海賊メルヘン", "Tên trùm Hải tặc khét tiếng & Cơ hội"),
        (
            "A blustering pirate captain commanding the Senay and Mars Harbor fleets who values gold far above loyalty to Zoa. Outwitted repeatedly by Holmes, he slyly joins up if spared and cornered at the right moment.",
            "マルス港やセネイ海域を荒らし回っていた大海賊の頭目。悪名高い海賊ながらどこか憎めない俗物で、第13章から第16章にかけて追い詰めるとあっさり解放軍へ鞍替えする。",
            "Tên đầu sỏ hải tặc hoành hành vùng cảng Mars và biển Senay, coi trọng vàng bạc hơn mọi lời thề. Liên tục bị Holmes đánh bại, gã sẵn sàng quay sang phục vụ nếu giữ mạng đúng thời điểm."
        ),
        (
            "Recruitable along Holmes's route (Maps 13–20) via sparing and talking chains; grants the rare Mug skill aura.",
            "ホームズ編第13〜20章での特殊手順を経て加入。敵を弱体化させる固有スキル「やましい心」を持つ異色のユニット。",
            "Có thể chiêu mộ dọc tuyến Holmes (Chương 13–20) nếu tha mạng và nói chuyện; sở hữu kỹ năng Mug độc đáo."
        ),
        (
            "Claims to have gone straight as a merchant skipper—though few coastal treasurers sleep easily around him.",
            "戦後は表向き商船の船長に転身したというが、昔の悪癖が抜けたかどうかは定かではない。",
            "Tự nhận hoàn lương làm thương nhân đường biển, dù giới quý tộc vẫn luôn dè chừng."
        ),
    ),
    156: (
        ("Kingdom of Zoa / Gerxel Cult", "ゾーア・魔女", "Đế quốc Zoa / Phù thủy"),
        ("Wandering Witch Tied to Shigen", "シゲンを想うゾーアの魔女", "Nữ phù thủy xứ Zoa gắn bó với Shigen"),
        (
            "A mysterious Zoa Witch possessing rare inherent Rewarp/Warp mobility across any terrain. Long bound to Shigen through shared tragedy and bloodlines, she chooses love over the Gerxel cult's dark orders.",
            "全地形を自在にワープする稀有な能力「転移」を備えたゾーアの魔女。かつての過去からシゲンを深く愛しており、ガーゼル教団の呪縛を振り切って解放軍の戦列に加わる。",
            "Nữ phù thủy bí ẩn xứ Zoa sở hữu phép dịch chuyển Rewarp/Warp vượt mọi địa hình. Mang tình cảm sâu nặng với Shigen từ quá khứ, cô dứt bỏ giáo phái Gerxel để đứng về phía anh."
        ),
        (
            "Visits Holmes via Map 31 House—or arrives far earlier in Holmes's route if Shigen fell while holding Dullahan.",
            "通常は第31章の民家で加入するが、シゲンが魔剣デュラハンを携えて倒れた場合は早期に現れて彼を蘇生・加入する。",
            "Gia nhập tại nhà dân Chương 31 (hoặc xuất hiện sớm hơn nếu Shigen tử trận khi cầm ma kiếm Dullahan)."
        ),
        (
            "Leaves Lieberia alongside Shigen at war's end, finally free from Zoa's dark priesthood.",
            "戦後はゾーアの呪縛から完全に解放され、シゲンと共に新たな天地へと旅立った。",
            "Rời khỏi ách trói buộc của hắc giáo phái để cùng Shigen bắt đầu cuộc sống mới."
        ),
    ),
}

STORY_BOSS_LORE: dict[int, dict[str, Any]] = {
    26: {
        "origin": {"en": "Kingdom of Reeve (Mentioned)", "ja": "リーベ王国（設定人物）", "vi": "Vương quốc Reeve (Nhắc tới)"},
        "roleSummary": {"en": "Story-referenced character (Non-deployed)", "ja": "設定・会話言及枠（非出撃）", "vi": "Nhân vật cốt truyện (Không xuất chiến)"},
        "biography": {
            "en": "Theo occupies an early character table slot in the Kingdom of Reeve roster group without a battle map deployment, surviving in the ROM as an unused or background story character entry.",
            "ja": "テオはリーベ王国側の初期人物テーブルに枠のみ存在するキャラクターで、実戦マップには出撃しない設定・没枠の人物です。",
            "vi": "Theo chiếm một vị trí sớm trong bảng nhân vật phe Reeve nhưng không xuất hiện trực tiếp trên bản đồ chiến đấu, tồn tại như dữ liệu nền hoặc bị lược bỏ trong ROM.",
        },
        "storyArc": {
            "en": "Unused or background story character slot linked to early Reeve nobility records.",
            "ja": "初期のリーベ貴族関連データに残された設定人物枠。",
            "vi": "Ô nhân vật nền hoặc bị lược bỏ gắn với tuyến quý tộc Reeve đầu game.",
        },
        "endingNote": None,
    },
    42: {
        "origin": {"en": "Archival Character Table", "ja": "人物テーブル記録枠", "vi": "Bảng dữ liệu nhân vật"},
        "roleSummary": {"en": "Early unplaced character slot (Non-deployed)", "ja": "初期未配置キャラクター枠", "vi": "Ô nhân vật chưa sử dụng"},
        "biography": {
            "en": "Joshua holds a low-index character ID between Holmes's initial recruits and Sennet without a combat deployment or portrait assignment, reflecting an early cut or background figure in TearRing Saga's development.",
            "ja": "ヨシュアは序盤の仲間枠付近に番号が置かれているものの、顔グラフィックやマップ配置を持たない初期開発段階の没・設定枠です。",
            "vi": "Joshua nằm ở nhóm ID đầu tiên giữa các đồng đội của Holmes và Sennet nhưng không có chân dung hay bản đồ xuất hiện, là dấu tích nhân vật bị cắt từ giai đoạn phát triển.",
        },
        "storyArc": {
            "en": "Unused ROM character slot with no active battle map deployment.",
            "ja": "実戦データを持たないROM内の未実装人物枠。",
            "vi": "Ô nhân vật chưa kích hoạt trong bản đồ chiến dịch.",
        },
        "endingNote": None,
    },
    48: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Lost Shaman of Canaan & Younger Sister of Prince Sennet", "ja": "カナンの巫女・セネト王子の妹", "vi": "Thánh nữ Canaan & Em gái Hoàng tử Sennet"},
        "biography": {
            "en": "Younger sister of Prince Sennet of Canaan, abducted by Pontiff Guenchaos and raised within the Gerxel Cult to channel the Guardian Dragon Rachis. Appearing across Maps 17, 21, 36, 38, and 40, she surrenders the Ring of Canaan back to Sennet at Map 36 despite her captivity.",
            "ja": "カナン王子セネトの妹でありながらグエンカオスに連れ去られ、守護竜ラキスを操る風の巫女として利用された悲劇の少女。第17章・第21章・第36章などに姿を見せ、第36章ではカナンの指輪をセネトに託します。",
            "vi": "Em gái ruột của Hoàng tử Sennet xứ Canaan, bị Giáo hoàng Guenchaos bắt giữ từ nhỏ để thao túng Thánh Long Rachis. Nàng xuất hiện qua các Chương 17, 21, 36, 38, 40 và lén trao lại Nhẫn Canaan cho Sennet ở Chương 36."
        },
        "storyArc": {
            "en": "Captive Shaman tied to Rachis in Maps 17 (BM11), 21 (BM102), 36 (BM29), 38 (BM32), and 40 (BM27).",
            "ja": "第17章（BM11）・第21章（BM102）・第36章（BM29）・第38章・第40章に登場する竜の巫女。",
            "vi": "Thánh nữ gắn với rồng Rachis qua các Chương 17, 21, 36, 38 và 40."
        },
        "endingNote": None,
    },
    50: {
        "origin": {"en": "Temple of Mars, Kingdom of Welt", "ja": "ウェルト王国・マルス神殿", "vi": "Thần điện Mars, Vương quốc Welt"},
        "roleSummary": {"en": "Sage of the Temple of Mars & Father of Sylphis", "ja": "マルス神殿の賢者・シルフィーゼの父", "vi": "Hiền triết Thần điện Mars & Cha của Sylphis"},
        "biography": {
            "en": "Revered Sage presiding over the Temple of Mars in Welt, father of Sylphis, grandfather of Maruj and Mel, and protector who sheltered Enteh. Mortally wounded when Guenchaos's dark sorcerers raid the Temple of Mars in Map 5, he entrusts Enteh and Sylphid to his family before passing in peace.",
            "ja": "ウェルトのマルス神殿を守り続けてきた高潔な賢者。シルフィーゼの父でありマルジュとメルの祖父にあたり、エンテを温かく庇護していましたが、第5章のガーゼル教団襲撃で致命傷を負い、エンテの無事を見届けて安らかに旅立ちます。",
            "vi": "Bậc hiền triết đức độ trông coi Thần điện Mars ở Welt, cha của Sylphis, ông ngoại của Maruj và Mel, đồng thời từng cưu mang Enteh. Khi giáo phái Gerxel đột kích Thần điện Mars ở Chương 5, ông tử nạn trong thanh thản sau khi thấy Enteh an toàn."
        },
        "storyArc": {
            "en": "Mentor at the Temple of Mars slain in Guenchaos's raid (Map 5, BM05; MB1_MB24).",
            "ja": "第5章（BM05）マルス神殿襲撃で命を落とす賢者（MB1_MB24）。",
            "vi": "Hiền triết Thần điện Mars hy sinh trong cuộc tập kích Chương 5 (BM05)."
        },
        "endingNote": None,
    },
    63: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Prince of Canaan & Black Dragon Knight Commander", "ja": "カナンの王子・黒竜騎士団長", "vi": "Hoàng tử Canaan, Chỉ huy Hắc Long Kỵ sĩ"},
        "biography": {
            "en": "Prideful youngest son of Emperor Bahanuk, brother of Prince Barker, and uncle to Prince Sennet. Defending Canaan's sovereignty amid Zoa's betrayal and refusing to abandon his father's house, Julius commands his army at Reeve Royal Palace in Map 35, entrusting Canaan to Barker and Sennet as he falls.",
            "ja": "バハヌーク帝の末子、バルカ王子の弟、そしてセネトの叔父にあたるカナン王家の将。父帝と王家の誇りを背負い第35章リーヴェ王宮でリュナン軍を迎え撃ち、最期はバルカとセネトにカナンを託して散ります。",
            "vi": "Hoàng tử út kiêu hãnh của Hoàng đế Bahanuk, em trai Hoàng tử Barker và chú của Sennet. Trấn giữ Hoàng cung Reeve tại Chương 35, ngài tử trận đầy bi tráng sau khi gửi gắm vận mệnh Canaan lại cho Barker và Sennet."
        },
        "storyArc": {
            "en": "Major Canaan commander and tragic boss of Map 35 (BM18) — Reeve Royal Palace.",
            "ja": "第35章（BM18）リーヴェ王宮で立ち塞がるカナン軍の主将。",
            "vi": "Tướng chỉ huy và trùm bi tráng tại Hoàng cung Reeve Chương 35 (BM18)."
        },
        "endingNote": None,
    },
    76: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Princess of Canaan, Daughter of Barker & Niece of Barbarossa", "ja": "バルカの娘・カナン王女", "vi": "Công chúa Canaan, con gái Hoàng tử Barker"},
        "biography": {
            "en": "Gentle princess of Canaan, daughter of Prince Barker and niece of General Barbarossa. Sheltered under Barbarossa's watch at Fort Balt in Map 18 and later present at Castle Canaan in Map 34, she grieves as war consumes her noble house.",
            "ja": "バルカ王子の娘でありバルバロッサ将軍の姪にあたるカナン王女。第18章バルト要塞や第34章カナン王城に姿を見せ、戦火に呑まれていく一族の運命を見守ります。",
            "vi": "Công chúa nhân hậu của Canaan, con gái Hoàng tử Barker và cháu gái Tướng Barbarossa. Xuất hiện tại Pháo đài Balt (Chương 18) và Thành Canaan (Chương 34)."
        },
        "storyArc": {
            "en": "Royal NPC at Fort Balt in Map 18 (BM12) and Castle Canaan in Map 34 (BM17).",
            "ja": "第18章バルト要塞（BM12）および第34章（BM17）王城の物語NPC。",
            "vi": "Nhân vật cốt truyện tại Pháo đài Balt Chương 18 và Thành Canaan Chương 34."
        },
        "endingNote": None,
    },
    78: {
        "origin": {"en": "Sophia / Kingdom of Canaan", "ja": "ソフィア／カナン王国", "vi": "Sophia / Vương quốc Canaan"},
        "roleSummary": {"en": "Dragon Knight Commander & Older Sister of Xyon", "ja": "シオンの姉・ジュリアスの忠臣", "vi": "Nữ Long Kỵ sĩ, chị gái của Xyon"},
        "biography": {
            "en": "Older sister of General Xyon from Sophia and fiercely devoted retainer of Prince Julius. After calling Xyon back in Map 29 to fight for Sophia's independence under Princess Resshea, she stands beside Julius to the bitter end at Reeve Royal Palace in Map 35.",
            "ja": "ソフィア出身のシオン将軍の姉であり、ジュリアス王子に揺るぎない忠誠を捧げる竜騎士の将。第29章でシオンにソフィア独立を伝えたのち、第35章リーヴェ王宮ではジュリアスと運命を共にします。",
            "vi": "Chị gái của Tướng Xyon xứ Sophia và cận thần trung thành tuyệt đối với Hoàng tử Julius. Sau khi gọi Xyon quay về phục vụ nền độc lập Sophia ở Chương 29, nàng chiến đấu bên cạnh Julius tới giờ phút cuối ở Hoàng cung Reeve Chương 35."
        },
        "storyArc": {
            "en": "Appears at Granada in Map 29 (BM105) and beside Julius at Reeve Palace in Map 35 (BM18).",
            "ja": "第29章（BM105）および第35章（BM18）リーヴェ王宮に登場。",
            "vi": "Xuất hiện ở Chương 29 (BM105) và sát cánh bên Julius tại Chương 35 (BM18)."
        },
        "endingNote": None,
    },
    79: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Prince of Canaan, Brother of Arless & Julius, Father of Stephanie", "ja": "カナン王子・エステファーネの父", "vi": "Hoàng tử Canaan, cha của Stephanie"},
        "biography": {
            "en": "Prince of Canaan, father of Stephanie, and one of the renowned 'Three Stars of Canaan' alongside his brothers Arless and Julius. Opposing the Gerxel Cult's grip over his father's court, Barker is framed by the witch Carla for Emperor Bahanuk's murder during the Empire's collapse.",
            "ja": "エステファーネの父にして「カナンの三ツ星」と称えられたカナン王家の中核。ガーゼル教団の暗躍を警戒しながら戦局を支えましたが、最期は魔女カルラの謀略により皇帝殺害の濡れ衣を着せられます。",
            "vi": "Hoàng tử Canaan, cha của Stephanie và là một trong 'Tam Tinh xứ Canaan' bên cạnh hai anh em Arless và Julius. Ông kiên quyết chống lại ảnh hưởng của Giáo phái Gerxel trước khi bị phù thủy Carla vu oan sát hại Hoàng đế."
        },
        "storyArc": {
            "en": "Commanding prince in Canaan war councils and the tragic court betrayal scenes (MB1_MB49).",
            "ja": "カナン陣営の指揮官であり、第4部の宮廷陰謀（MB1_MB49）で非業の死を遂げる王子。",
            "vi": "Thống soái hoàng gia trong các cảnh hội nghị và bi kịch triều đình Canaan (MB1_MB49)."
        },
        "endingNote": None,
    },
    80: {
        "origin": {"en": "Sophia / Allied Forces", "ja": "ソフィア王国", "vi": "Vương quốc Sophia"},
        "roleSummary": {"en": "Princess of Sophia Leading the Revolt Against the Empire", "ja": "ソフィア王女レシエ", "vi": "Công chúa Resshea xứ Sophia"},
        "biography": {
            "en": "Princess Resshea of Sophia, who declares Sophia's independence from the Empire and allies with the Liberation forces. Riding beside Prince Sennet, Verna, and Raffin's former comrades, she fights as an allied Wyvern Knight at Mt. Kranion in Map 21.",
            "ja": "帝国からのソフィア独立を宣言し、解放軍側と手を結んだ気高き王女。第21章ではセネトやフェルナと共に援軍の竜騎士として駆け付けます。",
            "vi": "Công chúa xứ Sophia tuyên bố độc lập khỏi Đế quốc và liên minh với lực lượng Giải phóng. Nàng sát cánh chiến đấu cùng Sennet và Verna dưới dạng đồng minh ở Chương 21."
        },
        "storyArc": {
            "en": "Allied NPC Wyvern Knight in Map 21 (BM102) and Sennet's special event scenes (BM93).",
            "ja": "第21章（BM102）のNPC援軍および特殊イベント（BM93）に登場。",
            "vi": "Kỵ sĩ Rồng NPC đồng minh tại Chương 21 (BM102) và sự kiện BM93."
        },
        "endingNote": None,
    },
    81: {
        "origin": {"en": "Erial / Fort Ligria", "ja": "エリアル・リグリア砦", "vi": "Erial / Pháo đài Ligria"},
        "roleSummary": {"en": "Lord of Erial & Samson's Commander", "ja": "エリアルの領主テムジン", "vi": "Lãnh chúa xứ Erial & Chủ tướng của Samson"},
        "biography": {
            "en": "Lord Temujin of Erial, commander of Fort Ligria and liege to Samson. Fighting to hold Erial's mountain passes against monsters and dark cultists, he joins Prince Sennet's vanguard as an allied Swordmaster in Map 21.",
            "ja": "エリアル地方およびリグリア砦を治める領主にして、サムソンの主君。魔物や教団の脅威から領民を守り抜き、第21章ではセネト王子の前衛で剣を振るう味方NPCとして参戦します。",
            "vi": "Lãnh chúa xứ Erial kiêm chủ tướng của Samson tại Pháo đài Ligria. Ngài bảo vệ vùng núi Erial khỏi quái vật và tham chiến hỗ trợ Hoàng tử Sennet dưới dạng đồng minh Kiếm thánh ở Chương 21."
        },
        "storyArc": {
            "en": "Allied Swordmaster NPC in Sennet's company (Map 21, BM102) and Erial garrison events.",
            "ja": "第21章（BM102）でセネト隊に同行する味方NPC剣豪。",
            "vi": "Kiếm thánh đồng minh đi cùng đội Sennet ở Chương 21 (BM102)."
        },
        "endingNote": None,
    },
    89: {
        "origin": {"en": "Kingdom of Salia", "ja": "サリア王国", "vi": "Vương quốc Salia"},
        "roleSummary": {"en": "Captive King of Salia & Father of Katri (Maria)", "ja": "サリア国王ダグネル（カトリ＝マリアの父）", "vi": "Vua Dagnell xứ Salia (Cha của Katri / Maria)"},
        "biography": {
            "en": "Rightful King of Salia, husband of Queen Maria, and father of Princess Maria (Katri). Imprisoned beneath Old Castle Salia by the traitor Viceroy Ahab for years, he is rescued alive alongside his queen when Holmes and Katri liberate the castle in Map 23.",
            "ja": "サリア国王にしてマリア王妃の夫、そして生き別れた王女マリア（カトリ）の実父。反逆者アハブによってサリア古城の地下牢へ長年幽閉されていましたが、第23章でホームズとカトリの手によって無事救出されます。",
            "vi": "Quốc vương hợp pháp của Salia, phu quân Vương hậu Maria và là cha ruột của Công chúa Maria (Katri). Bị tên phản thần Ahab giam cầm dưới ngục tối Thành cổ Salia suốt nhiều năm trước khi được Holmes và Katri giải cứu sống sót ở Chương 23."
        },
        "storyArc": {
            "en": "Rescued alive alongside Queen Maria in Old Castle Salia's dungeon (Map 23, BM103; MB1_MB122).",
            "ja": "第23章（BM103）サリア古城の地下牢で生還を果たし、娘カトリと涙の再会を迎えます。",
            "vi": "Được giải cứu sống sót cùng Vương hậu tại ngục tối Thành cổ Salia ở Chương 23 (BM103)."
        },
        "endingNote": None,
    },
    100: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop of Map 38 (Temple of Fire)", "ja": "第38章・炎の神殿の暗黒司祭", "vi": "Hắc giám mục Đền Lửa Chương 38"},
        "biography": {
            "en": "A fanatical Shadow Bishop of the Gerxel Cult serving directly under Lady Carla inside the Temple of Fire. In Map 38 (Fading Life), Ezrael commands the outer cult defense trying to hold back Holmes's army.",
            "ja": "炎の神殿で魔女カルラの指揮下にあるガーゼル教団の暗黒司祭。第38章「消えゆく命」にてホームズ隊の前に立ち塞がります。",
            "vi": "Hắc giám mục dưới trướng Ma nữ Carla trấn giữ Đền Lửa ở Chương 38 (Sinh mệnh lụi tàn) nhằm ngăn cản đoàn quân Holmes."
        },
        "storyArc": {
            "en": "Boss of Map 38 (BM32) — Fading Life (Temple of Fire).",
            "ja": "第38章（BM32）「消えゆく命」のボス。",
            "vi": "Boss Chương 38 (BM32) — Sinh mệnh lụi tàn."
        },
        "endingNote": None,
    },
    116: {
        "origin": {"en": "Mercenary / Razelia Front", "ja": "傭兵・ラゼリア占領軍", "vi": "Lính đánh thuê / Chiến trường Razelia"},
        "roleSummary": {"en": "Swordmaster Defending Occupied Razelia", "ja": "ラゼリア防衛の雇われ剣豪", "vi": "Kiếm thánh đánh thuê trấn giữ Razelia"},
        "biography": {
            "en": "A ruthless hired Swordmaster fighting for pay under Lentzenheimer's command in Map 26B (The Black Scion), blocking Runan's assault on Razelia.",
            "ja": "第26章B「黒の御子」にて雇い主の命に従い、ラゼリア城へ迫るリュナン軍を待ち受ける凄腕の剣豪。",
            "vi": "Kiếm thánh đánh thuê phục vụ dưới quyền Lentzenheimer tại Chương 26B — Hậu duệ Bóng tối, chặn đường tấn công vào thành Razelia."
        },
        "storyArc": {
            "en": "Sub-boss Swordmaster in Map 26B (BM19) — The Black Scion.",
            "ja": "第26章B（BM19）「黒の御子」の敵剣豪。",
            "vi": "Phó tướng Kiếm thánh tại Chương 26B (BM19)."
        },
        "endingNote": None,
    },
    127: {
        "origin": {"en": "Allied Forces / Sennet's Company", "ja": "連合軍／セネト隊", "vi": "Quân đồng minh / Đội Sennet"},
        "roleSummary": {"en": "Allied Swordmaster in Sennet's Guard & Samson's Partner", "ja": "セネト隊の女剣豪・サムソンの恋人", "vi": "Nữ Kiếm thánh đội Sennet & Bạn gái Samson"},
        "biography": {
            "en": "A skilled allied Swordmaster serving in Prince Sennet's company and longtime romantic partner of the Erial mercenary Samson (greeting him warmly during their travels and even gifting him a well-made axe). She appears alongside Sennet in Map 21 and deploys with the final party in Map 40.",
            "ja": "セネト王子に付き従う頼もしい女剣豪であり、エリアルの傭兵サムソンの恋人。第21章で援軍として姿を見せ、最終決戦（第40章）でも味方側ユニットとして戦列に並びます。",
            "vi": "Nữ Kiếm thánh đồng minh đi cùng Hoàng tử Sennet và là người thương lâu năm của lính đánh thuê Samson (MB1_MB149). Cô hỗ trợ ở Chương 21 và đứng cùng đội hình đồng minh trong trận chiến cuối Chương 40."
        },
        "storyArc": {
            "en": "Allied NPC in Map 21 (BM102) and player-side unit entry in Map 40 (BM27).",
            "ja": "第21章（BM102）のNPCおよび第40章（BM27）の味方側参加枠。",
            "vi": "Đồng minh NPC Chương 21 (BM102) và đơn vị phe ta Chương 40 (BM27)."
        },
        "endingNote": None,
    },
    129: {
        "origin": {"en": "Kingdom of Mahl", "ja": "マール王国", "vi": "Vương quốc Mahl"},
        "roleSummary": {"en": "Prince of Mahl & Protector of Princess Tia", "ja": "マール王国王子リチャード", "vi": "Hoàng tử Vương quốc Mahl"},
        "biography": {
            "en": "Prince Richard of the Kingdom of Mahl, who rallies his forces with General Lawrence and Sir Albert to liberate Mahl from the tyrant Pyron before marching alongside Princess Tia and Prince Sennet against the Gerxel Cult in Maps 21, 38, and 40.",
            "ja": "ロレンス将軍やアルバート騎士らを率いて祖国マールを解放した王子。その後はティエ王女やセネト王子と行動を共にし、第21章・第38章・第40章を通じてガーゼル教団に抗う同盟軍の中核を担います。",
            "vi": "Hoàng tử Vương quốc Mahl, người cùng Tướng Lawrence và Hiệp sĩ Albert giải phóng quê hương khỏi ách thống trị của Pyron trước khi liên minh với Công chúa Tia và Hoàng tử Sennet chống lại Giáo phái Gerxel suốt các Chương 21, 38 và 40."
        },
        "storyArc": {
            "en": "Prince of Mahl (GEVMSG11/20) and allied NPC/leader alongside Tia and Sennet in Maps 21, 38, and 40.",
            "ja": "マール解放戦（GEVMSG11/20）および第21・38・40章でティエやセネトと共闘する重要人物。",
            "vi": "Hoàng tử Mahl (GEVMSG11/20) đồng hành chiến đấu cùng Tia và Sennet qua Chương 21, 38, 40."
        },
        "endingNote": None,
    },
    130: {
        "origin": {"en": "Kingdom of Salia / Temple of Salia", "ja": "サリア王国・炎の神殿", "vi": "Vương quốc Salia / Đền Lửa"},
        "roleSummary": {"en": "High Priestess & Mother of Martel, Frau & Verna", "ja": "大聖女・天馬三姉妹の母", "vi": "Đại Thánh nữ & Mẹ của Tam tỷ muội Thiên mã"},
        "biography": {
            "en": "Revered High Priestess of the Fire Shrine in Salia, mother of the three Pegasus sisters Martel, Frau, and Verna, and keeper of lore concerning the Four Holy Dragons and Yutona's chosen maidens. She safeguards Katri during the Salian crisis and illuminates the legends of Agneyastra and Gerxel.",
            "ja": "サリア神殿を守る高潔な大聖女であり、マーテル・フラウ・フェルナ三姉妹の母。四聖竜とユトナの巫女たちの真実を伝え、サリア動乱の中でカトリや解放軍を導きます。",
            "vi": "Đại Thánh nữ canh giữ Đền Lửa Salia, mẹ của ba chị em Thiên mã Martel, Frau, Verna và người nắm giữ sử tích Tứ Thánh Long cùng Thánh kiếm *Agneyastra."
        },
        "storyArc": {
            "en": "High Priestess in Salia & Temple dialogues across Acts 2–4 (MB1_MB110, MB1_MB132).",
            "ja": "中盤〜終盤のサリア神殿・救出イベント（MB1_MB110・MB132）の重要人物。",
            "vi": "Đại Thánh nữ xuất hiện trong chuỗi hội thoại Thần điện Salia ở Hồi 2–4."
        },
        "endingNote": None,
    },
    131: {
        "origin": {"en": "Brahd / Kingdom of Salia", "ja": "ブラード／サリア王国", "vi": "Brahd / Vương quốc Salia"},
        "roleSummary": {"en": "General Silva, Mother of San & Guardian of Tia", "ja": "サン（ブラード騎士）の母・女将軍シルヴァ", "vi": "Nữ tướng Silva, mẹ ruột của San"},
        "biography": {
            "en": "Stern female General from Brahd and biological mother of San, riding alongside Princess Tia and Prince Sennet as an allied NPC Paladin at Mt. Kranion in Map 21. During their emotional battlefield reunion, she reminds San that on the field they stand solely as proud soldiers.",
            "ja": "ブラード出身の誇り高き女将軍にしてサンの実母。第21章ではティーエ王女とセネト王子を護衛する味方NPCとして駆け付け、再会した娘サンに「戦場に母娘はない」と厳しい軍人の矜持を示します。",
            "vi": "Nữ tướng uy nghiêm xứ Brahd và là mẹ ruột của San. Tại Chương 21, bà hộ tống Công chúa Tia và Hoàng tử Sennet dưới dạng đồng minh NPC và căn dặn San phải giữ vững kỷ luật chiến trường."
        },
        "storyArc": {
            "en": "Allied NPC Black Paladin guarding Princess Tia and speaking with San in Map 21 (BM102).",
            "ja": "第21章（BM102）でティーエを守りサンと再会する味方NPC将軍。",
            "vi": "Nữ tướng đồng minh bảo vệ Tia và hội ngộ con gái San ở Chương 21 (BM102)."
        },
        "endingNote": None,
    },
    133: {
        "origin": {"en": "Sophia / Kingdom of Canaan", "ja": "ソフィア／カナン軍", "vi": "Sophia / Quân Canaan"},
        "roleSummary": {"en": "Canaan Wyvern Knight General & Brother of Theodora", "ja": "シオン将軍・セオドラの弟", "vi": "Đại tướng Long Kỵ sĩ, em trai Theodora"},
        "biography": {
            "en": "Honorable Wyvern Knight General from Sophia and younger brother of Theodora. Stationed in Map 29 (Flag of the Sea Lion) to defend occupied Granada, Xyon holds his post with soldier's pride even as Holmes breaks through the harbor and Theodora arrives with word of Sophia's rebellion.",
            "ja": "ソフィア出身の竜騎士将軍でありセオドラの弟。第29章「海獅子の旗」でグラナダ港を防衛し、ホームズ軍との激闘の中で姉セオドラからソフィア独立の報せを受けます。",
            "vi": "Đại tướng Long Kỵ sĩ xuất thân từ Sophia và là em trai của Theodora. Ông chỉ huy phòng tuyến tại cảng Granada ở Chương 29 (Lá cờ Hải Sư) trước cuộc tổng tấn công của Holmes."
        },
        "storyArc": {
            "en": "Boss of Map 29 (BM105) — Flag of the Sea Lion (Granada).",
            "ja": "第29章（BM105）「海獅子の旗」のボス。",
            "vi": "Boss Chương 29 (BM105) — Lá cờ Hải Sư."
        },
        "endingNote": None,
    },
    134: {
        "origin": {"en": "Sophia / Imperial Fleet", "ja": "ソフィア竜騎士隊", "vi": "Không quân Sophia"},
        "roleSummary": {"en": "Wyvern Knight Reinforcement Captain from Sophia", "ja": "ソフィア出身の竜騎士隊長シャルラン", "vi": "Đội trưởng Long Kỵ sĩ viện binh xứ Sophia"},
        "biography": {
            "en": "A fierce Wyvern Knight captain crying 'For Sophia!' as he leads a pincer aerial reinforcement squad against Holmes's ships during the Naval Battle of Granada in Map 28.",
            "ja": "第28章「グラナダの海戦」にて「ソフィアのために！」と叫びながらホームズ艦隊を挟撃する増援竜騎士隊長。",
            "vi": "Đội trưởng Long Kỵ sĩ hô vang danh dự quê hương Sophia khi dẫn phi đội đánh kẹp hạm đội Holmes trong trận Hải chiến Granada ở Chương 28."
        },
        "storyArc": {
            "en": "Aerial reinforcement captain in Map 28 (BM107) — The Naval Battle of Granada.",
            "ja": "第28章（BM107）「グラナダの海戦」の増援隊長。",
            "vi": "Chỉ huy viện binh không chiến Chương 28 (BM107)."
        },
        "endingNote": None,
    },
    135: {
        "origin": {"en": "Empire of Zemselia / Imperial Navy", "ja": "ゼムセリア帝国海軍", "vi": "Hải quân Đế quốc Zemselia"},
        "roleSummary": {"en": "General Commanding the Imperial Warships at Granada", "ja": "グラナダ海戦の帝国将軍プラエバ", "vi": "Tướng chỉ huy Hạm đội tại Hải chiến Granada"},
        "biography": {
            "en": "Zemselian General commanding the heavily armed Imperial naval convoy off Granada in Map 28, facing Holmes's privateers at sea before falling aboard his flagship.",
            "ja": "第28章「グラナダの海戦」で帝国艦隊を指揮し、ホームズ率いる海賊船団を海上で迎え撃つ帝国将軍。",
            "vi": "Đại tướng Zemselia chỉ huy đoàn chiến hạm Đế quốc ngoài khơi Granada ở Chương 28, giao chiến ác liệt với thủy quân của Holmes."
        },
        "storyArc": {
            "en": "Boss of Map 28 (BM107) — The Naval Battle of Granada.",
            "ja": "第28章（BM107）「グラナダの海戦」のボス。",
            "vi": "Boss Chương 28 (BM107) — Hải chiến Granada."
        },
        "endingNote": None,
    },
    136: {
        "origin": {"en": "Kingdom of Canaan / Imperial Fleet", "ja": "カナン／帝国輸送船団", "vi": "Canaan / Hạm đội Đế quốc"},
        "roleSummary": {"en": "Sergeant Guarding the Imperial Supply Ships", "ja": "西セネー海の守将ビスマルク", "vi": "Chỉ huy đoàn tàu tiếp vận Chương 27"},
        "biography": {
            "en": "Dutiful Sergeant guarding the Imperial cargo fleet across the West Senay Sea in Map 27 (The Lion of the Sea), giving his life crying 'Long live Canaan!' as Holmes storms his ships.",
            "ja": "第27章「海の獅子」で西セネー海を行く帝国輸送船団を守備し、「カナンに栄光あれ！」と叫んで散る忠義の守将。",
            "vi": "Sĩ quan trung thành bảo vệ đoàn tàu tiếp vận trên Tây Biển Senay ở Chương 27 (Hải Sư), ngã xuống cùng tiếng hô 'Canaan vạn tuế!'."
        },
        "storyArc": {
            "en": "Boss of Map 27 (BM112) — The Lion of the Sea.",
            "ja": "第27章（BM112）「海の獅子」のボス。",
            "vi": "Boss Chương 27 (BM112) — Hải Sư."
        },
        "endingNote": None,
    },
    143: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Gold Paladin Known as the 'Sword of Canaan'", "ja": "「カナンの剣」・黄金聖騎士エルンスト", "vi": "Hoàng Kim Thánh Kỵ Sĩ — 'Thanh kiếm của Canaan'"},
        "biography": {
            "en": "Chivalrous Gold Paladin known as the Sword of Canaan, deeply ashamed of Duke Pavlov's extortion at Fort Senay. Obeying Prince Barker's orders to withdraw from Map 10, Ernst later guards the gate of Castle Canaan in Map 34, dying proudly for Prince Barker, Julius, and Canaan's honor.",
            "ja": "「カナンの剣」と称えられる高潔なゴールドナイト。第10章では総督パブロフの非道を恥じつつバルカ王子の命で撤退し、第34章「総力戦」ではカナン城門を死守して壮絶な最期を遂げます。",
            "vi": "Hoàng Kim Thánh Kỵ Sĩ đầy khí phách mang danh hiệu 'Thanh kiếm của Canaan'. Sau khi rút quân theo lệnh Hoàng tử Barker ở Chương 10, Ernst dốc trọn tính mạng bảo vệ cổng thành Canaan tại Chương 34 cho tới hơi thở cuối cùng."
        },
        "storyArc": {
            "en": "Appears as northern commander in Map 10 (BM10) and dies heroically guarding Castle Canaan in Map 34 (BM17).",
            "ja": "第10章（BM10）で撤退したのち、第34章（BM17）「総力戦」の城門を守る誇り高き敵将。",
            "vi": "Rút lui ở Chương 10 (BM10) và làm trùm bảo vệ cổng thành Canaan đầy bi tráng tại Chương 34 (BM17)."
        },
        "endingNote": None,
    },
    147: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "General Known as the 'Shield of Canaan' & Stephanie's Uncle", "ja": "「カナンの盾」バルバロッサ将軍", "vi": "Đại tướng — 'Lá chắn của Canaan'"},
        "biography": {
            "en": "Towering General revered as the Shield of Canaan, uncle to Princess Stephanie and faithful comrade to Prince Barker. Defending Fort Balt in Map 18 with unwavering knightly resolve even against overwhelming odds, he refuses to yield an inch until his last breath.",
            "ja": "「カナンの盾」と謳われた剛勇の将軍であり、エステファーネ王女の叔父、バルカ王子の忠友。第18章「黒い森」バルト要塞で退路を断ちながら最期まで砦を守り抜きました。",
            "vi": "Đại tướng lừng danh với danh hiệu 'Lá chắn của Canaan', chú của Công chúa Stephanie và bằng hữu thân tín của Hoàng tử Barker. Ông tử thủ Pháo đài Balt ở Chương 18 tới hơi thở cuối vì danh dự quân nhân."
        },
        "storyArc": {
            "en": "Boss of Map 18 (BM12) — The Black Forest (Fort Balt).",
            "ja": "第18章（BM12）「黒い森」バルト要塞のボス。",
            "vi": "Boss Chương 18 (BM12) — Pháo đài Balt trong Rừng Đen."
        },
        "endingNote": None,
    },
    148: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Major Pike the Storm Under General Xyon", "ja": "シオン配下の部隊長パイク", "vi": "Thiếu tá Pike dưới quyền Tướng Xyon"},
        "biography": {
            "en": "Called 'Pike the Storm, Knight of Canaan', an armored officer serving under General Xyon at the western gate of Granada in Map 29, cut off from the main harbor when local citizens lock the gate.",
            "ja": "「嵐のパイク」を名乗るカナンの将校。第29章「海獅子の旗」でシオン将軍の下でグラナダ西門を守り、ホームズ隊を迎え撃ちます。",
            "vi": "Sĩ quan tự xưng 'Bão tố Pike, Kỵ sĩ xứ Canaan' phục vụ dưới trướng Tướng Xyon tại cổng tây cảng Granada trong trận Chương 29."
        },
        "storyArc": {
            "en": "Sub-boss officer in Map 29 (BM105) — Flag of the Sea Lion.",
            "ja": "第29章（BM105）「海獅子の旗」の敵将。",
            "vi": "Phó tướng tại Chương 29 (BM105)."
        },
        "endingNote": None,
    },
    155: {
        "origin": {"en": "Empire of Zemselia / Occupied Salia", "ja": "ゼムセリア帝国・サリア執政", "vi": "Đế quốc Zemselia / Thống đốc Salia"},
        "roleSummary": {"en": "Viceroy Ruling Old Castle Salia", "ja": "サリア古城の支配者アハブ", "vi": "Thống đốc Ahab chiếm giữ Thành cổ Salia"},
        "biography": {
            "en": "Usurping Zemselian Viceroy ruling occupied Old Castle Salia in Map 23 (Tears of the Maiden), keeping King Dagnell and Queen Maria locked in the castle dungeons while holding Rishel hostage until Holmes breaks in.",
            "ja": "第23章「王女の涙」でサリア古城を支配していた帝国の執政アハブ。ダグネル国王と王妃を地下牢に幽閉しリシュエルを脅迫していましたが、ホームズ隊に討たれます。",
            "vi": "Viên thống đốc tàn bạo chiếm đóng Thành cổ Salia ở Chương 23 (Giọt lệ Công chúa), giam giữ Vua Dagnell và Vương hậu dưới ngục tối cho tới khi bị Holmes tiêu diệt."
        },
        "storyArc": {
            "en": "Boss of Map 23 (BM103) — Tears of the Maiden (Old Castle Salia).",
            "ja": "第23章（BM103）「王女の涙」サリア古城のボス。",
            "vi": "Boss Chương 23 (BM103) — Thành cổ Salia."
        },
        "endingNote": None,
    },
    158: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "General Holding the Two Paths After Split 1", "ja": "第9章の敵将ケイモス", "vi": "Đại tướng trấn giữ Chương 9"},
        "biography": {
            "en": "Veteran General commanding Canaan knights along the frontier pass in Map 9 (Two Paths) right after the first army split. He despises Bishop Dagon's dark cult sorcery yet fights loyally for Canaan until his fall.",
            "ja": "第1回部隊編成後の第9章「ふたつの道」を守備するカナン将軍。ダゴン司祭の暗黒魔道を嫌悪しながらもカナンへの忠義を貫いて戦います。",
            "vi": "Đại tướng dày dạn trấn giữ Chương 9 (Hai ngả đường) ngay sau đợt chia quân đầu tiên. Dù khinh miệt tà thuật của Dagon, ông vẫn chiến đấu trung thành với Canaan."
        },
        "storyArc": {
            "en": "Boss of Map 9 (BM90) — Two Paths.",
            "ja": "第9章（BM90）「ふたつの道」のボス。",
            "vi": "Boss Chương 9 (BM90) — Hai ngả đường."
        },
        "endingNote": None,
    },
    160: {
        "origin": {"en": "Grand Duchy of Welt", "ja": "ウェルト公国（コッダ派）", "vi": "Đại công quốc Welt (Phe Codha)"},
        "roleSummary": {"en": "General Guarding the Inner Wall of Welt", "ja": "ウェルト王城の守将ベロム", "vi": "Tướng giữ nội thành Welt"},
        "biography": {
            "en": "Serving as Duke Codha's foremost shield inside Welt Capital in Map 7, General Berom holds the castle gate alongside heavy imperial reinforcements.",
            "ja": "第7章「ウェルト解放」にてコッダ公の盾となり、王都の城門を死守する重騎士将軍。",
            "vi": "Đại tướng thân cận của Codha trấn giữ cổng thành nội đô Welt trong trận giải phóng Chương 7.",
        },
        "storyArc": {
            "en": "Frontline General in Map 7 (BM07) — Liberation of Welt.",
            "ja": "第7章（BM07）「ウェルト解放」の前衛将軍。",
            "vi": "Đại tướng tiền tuyến Chương 7 (BM07).",
        },
        "endingNote": None,
    },
    161: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop of Salia Border Village (Map 19)", "ja": "第19章サリアの村の暗黒司祭クヌード", "vi": "Hắc giám mục tại Làng biên giới Salia (Chương 19)"},
        "biography": {
            "en": "Shadow Bishop of the Gerxel Cult commanding dark cultists alongside Sierra's Sonnenblume squadron at Salia Border Village in Map 19 (A Chance Encounter), where he is scolded by Sierra and slain by Runan's vanguard.",
            "ja": "第19章「思いがけぬ出会い」でシエラ率いるゾネンブルーメと連携し、サリアの村を襲撃するガーゼル教団の暗黒司祭。",
            "vi": "Hắc giám mục của Giáo phái Gerxel chỉ huy tà tăng phối hợp cùng đội Sonnenblume của Sierra tấn công Làng biên giới Salia ở Chương 19."
        },
        "storyArc": {
            "en": "Boss of Map 19 (BM92) — A Chance Encounter (Salia Border Village).",
            "ja": "第19章（BM92）「思いがけぬ出会い」のボス。",
            "vi": "Boss Chương 19 (BM92) — Cuộc hội ngộ tình cờ."
        },
        "endingNote": None,
    },
    162: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Dark Witch & Shigen's Biological Mother", "ja": "暗黒の魔女カルラ・シゲンの実母", "vi": "Ma nữ Hắc ám Carla & Mẹ ruột của Shigen"},
        "biography": {
            "en": "Dangerous Dark Witch of the Gerxel Cult, biological mother of Shigen (whom she knew as Teo before leaving him on Yr), and longtime figure in Zieg's life. Having assassinated Emperor Bahanuk and framed Prince Barker, Carla commands Gerxel's inner sanctum in Maps 38, 39, and 40.",
            "ja": "「暗黒の魔女」と恐れられるガーゼル教団の幹部であり、かつてユールへ置いてきたシゲン（テオ）の実母にしてジークの縁者。カナン皇帝バハヌークを暗殺してバルカに罪を着せ、第38〜40章の神殿決戦で立ち塞がります。",
            "vi": "Phù thủy hắc ám của Giáo phái Gerxel, đồng thời là mẹ ruột của Shigen (từng đặt tên anh là Teo) và người gắn bó quá khứ với Zieg. Sau khi hạ sát Hoàng đế Bahanuk và vu oan cho Barker, ả trấn giữ nội điện Gerxel suốt các Chương 38, 39 và 40."
        },
        "storyArc": {
            "en": "Cult Witch appearing in Maps 38 (BM32), 39 (BM31), and 40 (BM27) and confronting Shigen.",
            "ja": "第38章（BM32）・第39章（BM31）・第40章（BM27）に登場する魔女。",
            "vi": "Ma nữ xuất hiện tại Chương 38, 39 và 40, có đối thoại trực tiếp với Shigen."
        },
        "endingNote": None,
    },
    163: {
        "origin": {"en": "Gerxel Cult / Black Forest", "ja": "ガーゼル教団／黒い森", "vi": "Giáo phái Gerxel / Rừng Đen"},
        "roleSummary": {"en": "Summoner Lurking Beneath the Black Forest", "ja": "黒い森の召喚師マホバ", "vi": "Triệu hồi sư ẩn náu trong Rừng Đen"},
        "biography": {
            "en": "A dark Summoner conjuring monsters to bolster Barbarossa's rear guard amid the mists of the Black Forest in Map 18.",
            "ja": "第18章「黒い森」でモンスターを召喚し、バルバロッサ軍を支援する教団の祈祷師。",
            "vi": "Triệu hồi sư tà đạo gọi quái vật tiếp ứng cho đại quân Barbarossa giữa sương mù Rừng Đen Chương 18.",
        },
        "storyArc": {
            "en": "Sub-boss Summoner in Map 18 (BM12) — The Black Forest.",
            "ja": "第18章（BM12）の召喚師。",
            "vi": "Phó tướng Triệu hồi sư Chương 18 (BM12).",
        },
        "endingNote": None,
    },
    164: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Duke Holding the River of Reeve", "ja": "リーベの川を守るドルム公", "vi": "Công tước trấn giữ Sông Reeve"},
        "biography": {
            "en": "An Imperial Duke fortifying the bridge and riverbanks of Reeve in Map 24, shelling Runan's vanguard with catapults as the Liberation Army pushes back into Runan's ancestral homeland.",
            "ja": "第24章「リーベの川」で重砲兵隊を率い、故国リーベへ帰還せんとするリュナン軍を阻む帝国公爵。",
            "vi": "Công tước Zemselia dựng phòng tuyến pháo binh dọc sông Reeve ở Chương 24 nhằm chặn Runan quay về giải phóng cố hương.",
        },
        "storyArc": {
            "en": "Boss of Map 24 (BM13) — The River of Reeve.",
            "ja": "第24章（BM13）「リーベの川」のボス。",
            "vi": "Boss Chương 24 (BM13) — Dòng sông Reeve.",
        },
        "endingNote": None,
    },
    167: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Summoner Leading the Port Mars Vanguard", "ja": "マルス港の召喚師ドルク", "vi": "Triệu hồi sư trấn giữ Cảng Mars"},
        "biography": {
            "en": "Gerxel Cult Summoner reinforcing the occupied Port Mars garrison in Map 12, conjuring skeletons and monsters against Holmes's landing force.",
            "ja": "第12章「ブラードの青年／マルスの港」にて、占拠されたマルスの港へ増援として現れ魔物を召喚する暗黒召喚師。",
            "vi": "Triệu hồi sư của Giáo phái Gerxel xuất hiện chi viện tại Cảng Mars ở Chương 12, triệu hồi ma vật ngăn chặn đội Holmes."
        },
        "storyArc": {
            "en": "Reinforcement Summoner boss in Map 12 (BM65) — Port Mars.",
            "ja": "第12章（BM65）マルス港の増援ボス。",
            "vi": "Trùm Triệu hồi sư tăng viện Chương 12 (BM65)."
        },
        "endingNote": None,
    },
    168: {
        "origin": {"en": "Selba Plains / Bandit Fleet", "ja": "セルバ草原", "vi": "Thảo nguyên Selba"},
        "roleSummary": {"en": "Bandit Chief & Brother of Maerchen", "ja": "セルバ草原の盗賊頭・メルヘンの兄弟", "vi": "Thủ lĩnh phỉ cướp & Anh em của Maerchen"},
        "biography": {
            "en": "Opportunistic bandit chief and proud brother of the pirate Maerchen, leading raiders across Selba Plains during Map 17.",
            "ja": "第17章セルバ草原に出現する盗賊団の頭目であり、大海賊メルヘンの兄弟。",
            "vi": "Thủ lĩnh thảo khấu hoành hành trên Thảo nguyên Selba ở Chương 17 và là anh em của hải tặc Maerchen."
        },
        "storyArc": {
            "en": "Sub-boss Chief in Map 17 (BM11) — Selba Plains.",
            "ja": "第17章（BM11）の盗賊頭。",
            "vi": "Phó tướng sơn tặc Chương 17 (BM11)."
        },
        "endingNote": None,
    },
    169: {
        "origin": {"en": "Empire of Zemselia / Fort Halfa", "ja": "ゼムセリア帝国・ハルファ砦", "vi": "Đế quốc Zemselia / Pháo đài Halfa"},
        "roleSummary": {"en": "General Commanding Fort Halfa in the Arcana Desert", "ja": "ハルファ砦の司令官ゼップ", "vi": "Tướng Đế quốc trấn giữ Pháo đài Halfa"},
        "biography": {
            "en": "Armored Zemselian General eager for battle who commands Fort Halfa in the Arcana Desert during Map 25 (Desert Storm), leading the Condor Wyvern Squad against Runan's desert march.",
            "ja": "第25章「砂嵐」のアルカナ砂漠・ハルファ砦を守るゼムセリア将軍。戦場への復帰に逸りながら、シモンらコンドル小隊を率いてリュナン軍を迎え撃ちます。",
            "vi": "Tướng Zemselia trấn giữ Pháo đài Halfa giữa Sa mạc Arcana ở Chương 25 (Bão sa mạc), chỉ huy Phi đội Condor chặn bước đoàn quân Runan."
        },
        "storyArc": {
            "en": "Boss of Map 25 (BM28) — Desert Storm (Arcana Desert & Fort Halfa).",
            "ja": "第25章（BM28）「砂嵐」（アルカナ砂漠・ハルファ砦）のボス。",
            "vi": "Boss Chương 25 (BM28) — Bão sa mạc."
        },
        "endingNote": None,
    },
    170: {
        "origin": {"en": "Sophia / Condor Squad", "ja": "ソフィア・コンドル小隊", "vi": "Sophia / Phi đội Condor"},
        "roleSummary": {"en": "Leader of the Five-Man Condor Wyvern Squad (Map 25)", "ja": "コンドル小隊隊長・竜騎士シモン", "vi": "Đội trưởng Phi đội Long Kỵ sĩ Condor (Chương 25)"},
        "biography": {
            "en": "Captain of the five-brother Condor Squad of Wyvern Knights from Sophia serving under General Zepp at Fort Halfa in Map 25 (Desert Storm).",
            "ja": "第25章「砂嵐」でゼップ将軍の指揮下に入り、空からリュナン軍に襲いかかるソフィア出身の竜騎士部隊「コンドル小隊」隊長。",
            "vi": "Đội trưởng Phi đội Condor gồm năm anh em Long Kỵ sĩ xứ Sophia chiến đấu dưới trướng Tướng Zepp ở Chương 25 (Bão sa mạc)."
        },
        "storyArc": {
            "en": "Aerial captain in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の竜騎士隊長。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 25 (BM28)."
        },
        "endingNote": None,
    },
    171: {
        "origin": {"en": "Sophia / Condor Squad", "ja": "ソフィア・コンドル小隊", "vi": "Sophia / Phi đội Condor"},
        "roleSummary": {"en": "Wyvern Knight of the Condor Squad (Map 25)", "ja": "コンドル小隊の竜騎士アンデレ", "vi": "Long Kỵ sĩ Phi đội Condor (Chương 25)"},
        "biography": {
            "en": "One of the five Condor Squad Wyvern Knights serving under Captain Simon and General Zepp in the Arcana Desert in Map 25.",
            "ja": "第25章アルカナ砂漠の決戦でシモン隊長・ゼップ将軍と共に戦うコンドル小隊の竜騎士。",
            "vi": "Một trong năm Long Kỵ sĩ Phi đội Condor chiến đấu cùng Đội trưởng Simon giữa Sa mạc Arcana Chương 25."
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 25 (BM28)."
        },
        "endingNote": None,
    },
    172: {
        "origin": {"en": "Sophia / Condor Squad", "ja": "ソフィア・コンドル小隊", "vi": "Sophia / Phi đội Condor"},
        "roleSummary": {"en": "Wyvern Knight of the Condor Squad (Map 25)", "ja": "コンドル小隊の竜騎士ピリポ", "vi": "Long Kỵ sĩ Phi đội Condor (Chương 25)"},
        "biography": {
            "en": "Wyvern Knight of Captain Simon's Condor Squad deployed over the Arcana Desert in Map 25, wryly remarking on Zepp's eagerness to fight.",
            "ja": "第25章「砂嵐」でシモン小隊の一員として砂漠上空を飛ぶ竜騎士。",
            "vi": "Thành viên Phi đội Condor của Simon xuất kích trên bầu trời Sa mạc Arcana ở Chương 25."
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 25 (BM28)."
        },
        "endingNote": None,
    },
    173: {
        "origin": {"en": "Sophia / Condor Squad", "ja": "ソフィア・コンドル小隊", "vi": "Sophia / Phi đội Condor"},
        "roleSummary": {"en": "Wyvern Knight of the Condor Squad (Map 25)", "ja": "コンドル小隊の竜騎士トマス", "vi": "Long Kỵ sĩ Phi đội Condor (Chương 25)"},
        "biography": {
            "en": "Homesick Wyvern Knight of Captain Simon's Condor Squad fighting in the Arcana Desert during Map 25, wishing to return home to Sophia before he falls.",
            "ja": "第25章「砂嵐」に出撃するコンドル小隊の竜騎士。故郷ソフィアへの帰還を願いながら戦場で散ります。",
            "vi": "Long Kỵ sĩ thuộc Phi đội Condor xuất chiến tại Sa mạc Arcana Chương 25, luôn mong ngày trở về quê hương Sophia."
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 25 (BM28)."
        },
        "endingNote": None,
    },
    174: {
        "origin": {"en": "Sophia / Condor Squad", "ja": "ソフィア・コンドル小隊", "vi": "Sophia / Phi đội Condor"},
        "roleSummary": {"en": "Compassionate Wyvern Knight of the Condor Squad (Map 25)", "ja": "コンドル小隊の竜騎士マルコ", "vi": "Long Kỵ sĩ Phi đội Condor (Chương 25)"},
        "biography": {
            "en": "Fifth Wyvern Knight of the Condor Squad in Map 25 who kindly escorts a stranded girl to safety and pays for her room and board at the village before joining battle in the Arcana Desert.",
            "ja": "第25章「砂嵐」で出撃する前に迷子の少女を村へ送り届け、宿代まで気前よく払った心優しいコンドル小隊の竜騎士。",
            "vi": "Long Kỵ sĩ thứ năm của Phi đội Condor ở Chương 25, người ân cần đưa một cô gái đi lạc về làng tá túc an toàn trước khi xung trận."
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 25 (BM28)."
        },
        "endingNote": None,
    },
    175: {
        "origin": {"en": "Occupied Razelia / House Dholm", "ja": "ラゼリア占領軍／ドルム侯爵家", "vi": "Quân chiếm đóng Razelia / Gia tộc Dholm"},
        "roleSummary": {"en": "Son of Marquis Dholm & Occupier of Razelia", "ja": "ドルム侯爵の息子・ラゼリア占領軍将", "vi": "Con trai Hầu tước Dholm & Kẻ chiếm đóng Razelia"},
        "biography": {
            "en": "Arrogant son of Marquis Dholm who occupies Runan's ancestral homeland of Razelia in Map 26A (BM16) and Map 26B (BM19), wielding the cursed blade *Lukuud until Runan or Vega cuts him down.",
            "ja": "第24章の将軍ドルム（父）の息子であり、リュナンの故郷ラゼリアを占領していた尊大な将校。第26章A・Bにて魔剣ルクーアドを携え、祖国奪還に迫るリュナン軍と対決します。",
            "vi": "Đứa con ngạo mạn của Hầu tước Dholm, kẻ chiếm đóng cố hương Razelia của Runan suốt Chương 26A (BM16) và 26B (BM19) với thanh ma kiếm *Lukuud."
        },
        "storyArc": {
            "en": "Boss of Map 26A (BM16) Ghost Operation and Map 26B (BM19) The Black Scion.",
            "ja": "第26章A（BM16）および第26章B（BM19）のボス。",
            "vi": "Boss Chương 26A (BM16) và Chương 26B (BM19)."
        },
        "endingNote": None,
    },
    179: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Aging Emperor of Canaan, Father of Arless, Barker & Julius", "ja": "カナン皇帝バハヌーク", "vi": "Hoàng đế Bahanuk xứ Canaan"},
        "biography": {
            "en": "Aging Emperor of Canaan and father of the Three Stars of Canaan (Arless, Barker, and Julius) as well as grandfather of Sennet and Stephanie. Submission to Zemselia and fear of the Gerxel Cult doom his dynasty until Carla assassinates him in court.",
            "ja": "カナンを統べる老皇帝にしてアレス・バルカ・ジュリアスの父、セネトとエステファーネの祖父。ゼムセリアと教団の圧力に屈した結果、一族の悲劇の末にカルラの手で暗殺されます。",
            "vi": "Hoàng đế già nua của Canaan, phụ hoàng của ba anh em Arless, Barker, Julius và ông nội của Sennet, Stephanie. Việc khuất phục trước Zemselia và Giáo phái Gerxel khiến triều đại sụp đổ trước khi ông bị Carla sát hại."
        },
        "storyArc": {
            "en": "Emperor of Canaan in Act 3–4 court scenes leading up to his assassination (MB1_MB49).",
            "ja": "第3〜4部のカナン王宮イベントに君臨し、暗殺劇（MB1_MB49）へと至る老皇帝。",
            "vi": "Hoàng đế Canaan trong các cảnh triều đình Hồi 3–4 và vụ ám sát ở MB1_MB49."
        },
        "endingNote": None,
    },
    238: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop Guarding the Sword *Agneyastra (Map 33)", "ja": "第33章・聖剣サリアの暗黒司祭バール", "vi": "Hắc giám mục giữ Thánh kiếm *Agneyastra (Chương 33)"},
        "biography": {
            "en": "Ruthless Shadow Bishop of the Gerxel Cult holding the inner shrine pedestal in Map 33 (Sacred Sword Salia), guarding the flame blade *Agneyastra until Holmes defeats him.",
            "ja": "第33章「聖剣サリア」の神殿奥に陣取り、聖剣アグネアストラの台座を守備するガーゼル教団の暗黒司祭。",
            "vi": "Hắc giám mục của Giáo phái Gerxel trấn giữ bệ thờ Thánh kiếm *Agneyastra ở Chương 33 (Thánh kiếm Salia) trước khi bị Holmes hạ gục."
        },
        "storyArc": {
            "en": "Boss of Map 33 (BM30) — Sacred Sword Salia.",
            "ja": "第33章（BM30）「聖剣サリア」のボス。",
            "vi": "Boss Chương 33 (BM30) — Thánh kiếm Salia."
        },
        "endingNote": None,
    },
    239: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Father Nevkha, High Cultist of Map 31 & Map 37", "ja": "ガーゼル教団幹部・ネブカ司祭", "vi": "Cha Nevkha, Giáo sĩ cấp cao Chương 31 & 37"},
        "biography": {
            "en": "High-ranking Gerxel Cult bishop ('Father Nevkha') who orders Zieg and his knights to pursue traitors at Map 31 (BM79) and personally commands the defense of the Holy Water Shrine in Map 37 (Sacred Sword Reeve).",
            "ja": "第31章「裏切り者…」でジークに追撃を命じ、第37章「聖剣リーヴェ」で水の神殿を守護するガーゼル教団の上位司祭ネブカ。",
            "vi": "Giáo sĩ cấp cao ('Cha Nevkha') ra lệnh cho Zieg truy đuổi ở Chương 31 (BM79) và trực tiếp trấn giữ Thần điện Nước trong trận Chương 37 — Thánh kiếm Reeve."
        },
        "storyArc": {
            "en": "Cult commander in Map 31 (BM79) and boss of Map 37 (BM21) — Sacred Sword Reeve.",
            "ja": "第31章（BM79）および第37章（BM21）「聖剣リーヴェ」のボス。",
            "vi": "Chỉ huy tà giáo Chương 31 (BM79) và boss Chương 37 (BM21)."
        },
        "endingNote": None,
    },
    251: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Wind / Guardian Dragon of Canaan — One of the Four Holy Dragons", "ja": "四聖竜の一柱・カナン守護竜ラキス", "vi": "Thánh Long Rachis — Hộ thần xứ Canaan"},
        "biography": {
            "en": "One of the four ancient Guardian Dragons alongside Mousa, Neuron, and Kranion, bound specifically to the Kingdom of Canaan and its shaman Neyfa. Driven into dark battle at Selba Plains (Map 17) and Map 36, she reluctantly fights until Neyfa returns the Ring of Canaan.",
            "ja": "ミューズ・ネウロン・クラニオンと並ぶ四聖竜の一柱にして、カナン王国と巫女ネイファに連なる守護竜。第17章セルバ草原や第36章では教団に操られ悲しげに戦場に現れます。",
            "vi": "Một trong Tứ Thánh Long cổ đại bên cạnh Mousa, Neuron và Kranion, gắn liền với Vương quốc Canaan và Thánh nữ Neyfa. Bị tà giáo khống chế xuất trận ở Chương 17 và Chương 36."
        },
        "storyArc": {
            "en": "Guardian Dragon of Canaan invoked in Maps 17 (BM11) and 36 (BM29).",
            "ja": "第17章（BM11）および第36章（BM29）に現れるカナン守護竜。",
            "vi": "Thánh Long hộ quốc Canaan xuất hiện ở Chương 17 (BM11) và Chương 36 (BM29)."
        },
        "endingNote": None,
    },
    252: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Guardian Dragon of Water & Reeve — One of the Four Holy Dragons", "ja": "四聖竜の一柱・リーヴェ守護竜ミュース", "vi": "Thủy Long Mousa — Hộ thần xứ Reeve"},
        "biography": {
            "en": "Guardian Dragon of Water and protector of Reeve bound to Princess Maeve (Enteh), whose rampage during the Tragedy of Norzelia reduced Norzelia to ashes before Enteh's awakening at the Holy Water Shrine.",
            "ja": "メーヴ王女（エンテ）とリーヴェ王国に連なる水の守護竜。かつてノルゼリアの悲劇を引き起こしたのち、第36章「愛と悲しみの街」の戦場にも現れます。",
            "vi": "Thủy Long hộ quốc xứ Reeve gắn liền với Công chúa Maeve (Enteh), từng hủy diệt Norzelia trong thảm kịch hai năm trước và xuất hiện trở lại tại Chương 36."
        },
        "storyArc": {
            "en": "Guardian Dragon of Water & Reeve central to Enteh's past and Map 36 (BM29).",
            "ja": "エンテの過去（ノルゼリア）および第36章（BM29）に関わる水の守護竜。",
            "vi": "Thánh Long gắn liền với quá khứ của Enteh (Norzelia) và Chương 36 (BM29)."
        },
        "endingNote": None,
    },
    253: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Guardian Dragon of Fire & Salia — Awakened in Map 8", "ja": "四聖竜の一柱・サリア守護竜ネウロン", "vi": "Hỏa Long Neuron — Hộ thần xứ Salia"},
        "biography": {
            "en": "Ancient Fire Guardian Dragon of Salia bound to Princess Maria (Katri). Awakened in a frenzy at the Shrine of Neuron in Map 8 (BM08) when Guenchaos traps Katri inside the island altar, threatening both armies with scorching flame.",
            "ja": "サリア王女マリア（カトリ）に連なる炎の守護竜。第8章「聖竜ネウロン」にてグエンカオスの策により暴走し、神殿を灼熱の炎で包みます。",
            "vi": "Hỏa Long hộ quốc xứ Salia gắn liền với Công chúa Maria (Katri). Bị Guenchaos ép thức tỉnh cuồng loạn tại Đền Neuron ở Chương 8 (BM08)."
        },
        "storyArc": {
            "en": "Guardian Dragon of Fire & Salia featured in Map 8 (BM08) — Holy Dragon Neuron.",
            "ja": "第8章（BM08）「聖竜ネウロン」の守護竜。",
            "vi": "Thánh Long xứ Salia xuất hiện tại Chương 8 (BM08) — Thánh Long Neuron."
        },
        "endingNote": None,
    },
    254: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Earth Dragon — Witch Dragon Kranion (Princess Tita of Leda)", "ja": "四聖竜の一柱・地竜（魔竜）クラニオン（レダ王女ティータ）", "vi": "Địa Long Kranion — Ma Long (Công chúa Tita xứ Leda)"},
        "biography": {
            "en": "Originally Leda’s Earth Guardian Dragon, transformed from 15-year-old Princess Tita—King Grauss’s youngest daughter, Tia’s great-aunt, and Guenchaos’s wife—when Grauss forced her into the forbidden summoning curse forty years ago. Permanently trapped without her mind as the Witch Dragon, she clashes with Holmes in Map 21 before Guenchaos calls her away.",
            "ja": "本来はレダを守護する大地の竜。40年前の破壊戦争でグラウス王が15歳の末娘ティータ（ティーエの大叔母にしてグエンカオスの妻）を禁呪で強制竜化させた姿であり、人の心と姿を失ったまま「魔竜」として第21章でホームズ隊の前に立ち塞がります。",
            "vi": "Vốn là Thần Long Đất bảo hộ Leda, do Công chúa Tita năm 15 tuổi—con gái út Vua Grauss, bà cố họ của Tia và là vợ của Guenchaos—bị ép chịu lời nguyền triệu hồi bốn mươi năm trước. Mắc kẹt vĩnh viễn trong hình hài Ma Long mất trí nhớ, cô đụng độ đội Holmes ở Chương 21 trước khi Guenchaos gọi rút lui."
        },
        "storyArc": {
            "en": "Boss of Map 21 (BM102) — The Demon Dragon Kranion (retreats when Guenchaos calls her away).",
            "ja": "第21章（BM102）「魔竜クラニオン」のボス（グエンカオスの呼びかけで撤退）。",
            "vi": "Boss Chương 21 (BM102) — Ma Long Kranion (rút lui khi được Guenchaos gọi về)."
        },
        "endingNote": {
            "en": "Following Gerxel’s defeat in Map 40, Earth Mother Miradona purifies the Dark Temple and grants both Guenchaos and Tita their eternal rest (MB1_MB74).",
            "ja": "最終決戦でガーゼルが倒れた後、大地の母ミラドナが神殿を浄化し、グエンカオスとティータに永遠の安らぎを与えます（MB1_MB74）。",
            "vi": "Sau khi Gerxel bị đánh bại ở Màn 40, Đất Mẹ Miradona thanh tẩy Thánh điện Bóng tối và ban cho cả Guenchaos lẫn Tita giấc ngủ ngàn thu (MB1_MB74)."
        },
    },
    255: {
        "origin": {"en": "Ancient Lieberia / Dark Sanctum", "ja": "暗黒神殿", "vi": "Thánh điện Bóng tối"},
        "roleSummary": {"en": "The Pretender God — Final Boss of TearRing Saga", "ja": "邪神ガーゼル（最終ボス）", "vi": "Ngụy Tà thần Gerxel — Trùm cuối TearRing Saga"},
        "biography": {
            "en": "The malevolent Pretender God who shattered Lieberia in ages past before being sealed by Saint Yutona's four sacred swords. Resurrected by Pontiff Guenchaos in Map 40 using dark dragon magic, Gerxel commands absolute terror and can only be felled when the four legendary blades—Salia, Reeve, Leda, and Canaan—unite against him.",
            "ja": "太古の戦乱で大陸を滅亡の淵へ追い込み、四本の聖剣によって封印された邪神。第40章「邪神と女神」にてついに復活を遂げ、四聖剣を携えたリュナンとホームズ達の総力戦を迎え撃つ本作の最終ボスです。",
            "vi": "Ngụy Tà thần cổ đại từng đẩy Lieberia tới bờ vực diệt vong trước khi bị bốn thanh thánh kiếm của Yutona phong ấn. Được Guenchaos hồi sinh ở Chương 40, Gerxel là trùm cuối tối thượng chỉ có thể bị tiêu diệt khi bốn thanh thánh kiếm Salia, Reeve, Leda và Canaan hợp lực.",
        },
        "storyArc": {
            "en": "Final Boss of the entire campaign in Map 40 (BM27) — Evil God and Goddess.",
            "ja": "最終章（BM27）「邪神と女神」のラスボス。",
            "vi": "Trùm cuối toàn bộ chiến dịch tại Chương 40 (BM27) — Tà thần và Nữ thần.",
        },
        "endingNote": None,
    },
    260: {
        "origin": {"en": "Ancient Lieberia / Final Sanctum", "ja": "神殿の最奥", "vi": "Hậu điện Cổ đại"},
        "roleSummary": {"en": "Mother Dragon Awakening Alongside Gerxel", "ja": "マザードラゴン（ナーガドラゴン）", "vi": "Long Mẫu Naga Dragon"},
        "biography": {
            "en": "An immense Mother Dragon guarding the ancient sanctum in Map 40 alongside Gerxel, breathing ancient draconic fire across the final battlefield.",
            "ja": "最終章・第40章に出現する伝説級の母竜。邪神の傍らで圧倒的な竜の力を振るいます。",
            "vi": "Loài Long Mẫu tối cổ xuất hiện sát cánh bên Gerxel ở trận chiến cuối cùng Chương 40.",
        },
        "storyArc": {
            "en": "Final-map Mother Dragon ally/guardian in Map 40 (BM27).",
            "ja": "第40章（BM27）に出現する伝説の竜。",
            "vi": "Rồng hộ vệ tại trận cuối Chương 40 (BM27).",
        },
        "endingNote": None,
    },
    261: {
        "origin": {"en": "Tower of Morse", "ja": "モースの塔", "vi": "Tháp Morse"},
        "roleSummary": {"en": "Apprentice of the White Sage at Tower of Morse", "ja": "白賢者モースの弟子ミーメ", "vi": "Đệ tử Hiền triết Trắng tại Tháp Morse"},
        "biography": {
            "en": "Apprentice of the White Sage Morse stationed inside the Tower of Morse, welcoming Holmes's party while Morse travels across parallel worlds and performing the Crystal of Resurrection ritual to revive fallen allies.",
            "ja": "白賢者モースの弟子としてモースの塔を守る女性。師の不在中に訪れたホームズ隊を迎え入れ、蘇生の結晶を用いた復活の儀式を執り行います。",
            "vi": "Đệ tử của Hiền triết Trắng Morse trông coi Tháp Morse, đón tiếp đoàn quân Holmes trong lúc sư phụ vắng mặt và thực hiện nghi thức Pha lê Hồi sinh."
        },
        "storyArc": {
            "en": "Keeper of the Revival Shrine inside the Tower of Morse (MB1_MB126).",
            "ja": "モースの塔・蘇生の神殿イベント（MB1_MB126）の案内役。",
            "vi": "Người thực hiện nghi thức hồi sinh tại Tháp Morse (MB1_MB126)."
        },
        "endingNote": None,
    },
    262: {
        "origin": {"en": "Grand Duchy of Welt / Salia", "ja": "サリア／ウェルト", "vi": "Salia / Welt"},
        "roleSummary": {"en": "Background Royal / Noble Character", "ja": "設定人物セレーネ", "vi": "Nhân vật cốt truyện Celine"},
        "biography": {
            "en": "Celine holds a late-table character slot adjacent to Mimae and Sylphis without an active battle map sprite.",
            "ja": "ミーメやシルフィーゼ付近に配置された設定上の人物枠。",
            "vi": "Nhân vật nền xếp cạnh Mimae và Sylphis trong bảng nhân vật cuối game.",
        },
        "storyArc": {
            "en": "Background story character slot.",
            "ja": "設定上の人物枠。",
            "vi": "Ô nhân vật nền.",
        },
        "endingNote": None,
    },
    263: {
        "origin": {"en": "Temple of Mars, Kingdom of Welt", "ja": "ウェルト王国・マルス神殿", "vi": "Thần điện Mars, Vương quốc Welt"},
        "roleSummary": {"en": "Eisenbach's Daughter, Wife of Alfred & Mother of Maruj and Mel", "ja": "マルス神殿の聖女・マルジュとメルの母", "vi": "Con gái Eisenbach, Vợ Alfred & Mẹ của Maruj và Mel"},
        "biography": {
            "en": "Daughter of Master Eisenbach, wife of Sage Alfred, and mother of Maruj and Mel at the Temple of Mars in Welt. After Eisenbach's death, she passes his sacred wind tome to Maruj and later rushes to Port Saura to reunite with Alfred.",
            "ja": "マルス神殿の賢者アイゼンバッハの娘にしてアルフレッドの妻、マルジュとメルの母。父の死後は息子マルジュへ書を託し、戦後には生きていた夫アルフレッドを出迎えるためソラの港へ駆け付けます。",
            "vi": "Con gái của Hiền triết Eisenbach, vợ của Alfred và là mẹ của Maruj và Mel tại Thần điện Mars ở Welt. Sau biến cố của cha, bà trao lại sách phép cho con trai và vội vã tới Cảng Saura đón chồng đoàn tụ vào cuối chiến tranh."
        },
        "storyArc": {
            "en": "Mother at the Temple of Mars appearing in MB1_MB24, MG1_GEVMSG06, and MG1_GEVMSG42.",
            "ja": "マルス神殿の聖女（MB1_MB24・GEVMSG06・GEVMSG42）に登場。",
            "vi": "Xuất hiện trong các cảnh tại Thần điện Mars và Cảng Saura (MB1_MB24, GEVMSG06, GEVMSG42)."
        },
        "endingNote": None,
    },
    264: {
        "origin": {"en": "Town of Oaks", "ja": "オークスの街", "vi": "Thị trấn Oaks"},
        "roleSummary": {"en": "Grateful Mayor of Ocus (Oaks)", "ja": "オークス市長", "vi": "Thị trưởng thị trấn Oaks"},
        "biography": {
            "en": "The civic leader of Ocus (Oaks) who expresses heartfelt thanks to Holmes for driving out the ruffians plagueing the town and grants his army access to the renowned Ocus Treasury.",
            "ja": "オークスの街を治める市長。街を荒らすならず者を追い払ったホームズに深く感謝し、オークスの宝物庫へと案内してくれます。",
            "vi": "Thị trưởng thị trấn Oaks (Ocus), người hết lời cảm ơn Holmes đã quét sạch bọn du côn khỏi thị trấn và mở cửa Kho báu Oaks đón tiếp đoàn quân."
        },
        "storyArc": {
            "en": "Mayor welcoming Holmes into Ocus Treasury in MB1_MB103 and MB1_MB136.",
            "ja": "MB1_MB103・MB1_MB136にてホームズを宝物庫へ迎える市長。",
            "vi": "Thị trưởng đón tiếp Holmes tại Kho báu Oaks trong MB1_MB103 và MB1_MB136."
        },
        "endingNote": None,
    },
    266: {
        "origin": {"en": "Kingdom of Salia", "ja": "サリア王国", "vi": "Vương quốc Salia"},
        "roleSummary": {"en": "Captive Queen of Salia & Mother of Katri (Maria)", "ja": "サリア王妃マリア（カトリ＝マリアの母）", "vi": "Vương hậu Salia & Mẹ ruột của Katri (Maria)"},
        "biography": {
            "en": "Rightful Queen of Salia (also named Maria) and mother of Princess Maria (Katri). Held captive in the dungeons beneath Old Castle Salia alongside King Dagnell until Holmes and Katri defeat Ahab in Map 23, she immediately recognizes her long-lost daughter and is rescued alive.",
            "ja": "サリア王ダグネルの妃にしてマリア（カトリ）の実母。サリア古城の地下牢に長年監禁されていましたが、第23章でアハブを討ったホームズとカトリによって無事救出され、生き別れた娘と劇的な再会を果たします。",
            "vi": "Vương hậu xứ Salia và là mẹ ruột của Công chúa Maria (Katri). Bị giam cầm cùng Vua Dagnell trong ngục tối Thành cổ Salia, bà được Holmes giải cứu sống sót ở Chương 23 và lập tức nhận ra con gái thất lạc."
        },
        "storyArc": {
            "en": "Rescued alive alongside King Dagnell beneath Old Castle Salia (Map 23, BM103; MB1_MB122).",
            "ja": "第23章（BM103）サリア古城の地下牢から生還する王妃（MB1_MB122）。",
            "vi": "Được giải cứu sống sót cùng Vua Dagnell tại ngục tối Thành cổ Salia Chương 23 (BM103)."
        },
        "endingNote": None,
    },
}


def _infer_faction_region_from_char(ch: dict[str, Any], class_name: dict[str, str]) -> tuple[dict[str, str], dict[str, str]]:
    """Build ROM-grounded tri-lingual origin and roleSummary from appearances, class, and name."""
    en_name = ch["name"]["en"]
    ja_name = ch["name"]["ja"]
    vi_name = ch["name"]["vi"]
    apps = ch.get("appearances") or []
    first_app = apps[0] if apps else None
    uf = str(first_app.get("file", "")) if first_app else ""

    if uf.startswith("UDATAA"):
        origin = {"en": "Lieberia Grand Arena", "ja": "闘技場", "vi": "Đấu trường Lieberia"}
        role_sum = {
            "en": f"Arena {class_name['en']} challenger",
            "ja": f"闘技場の対戦相手（{class_name['ja']}）",
            "vi": f"Đối thủ đấu trường ({class_name['vi']})",
        }
        return origin, role_sum
    if uf.startswith("UDATAT"):
        origin = {"en": "Trial / Bonus Skirmish Mode", "ja": "トライアル／ボーナス戦", "vi": "Chế độ Thử thách / Bonus"}
        role_sum = {
            "en": f"Trial squad {class_name['en']} officer",
            "ja": f"トライアル部隊の{class_name['ja']}",
            "vi": f"Chỉ huy đội thử thách ({class_name['vi']})",
        }
        return origin, role_sum
    if any(k in en_name for k in ("Zemsellian", "Imperial", "1st Corpsman", "3rd Corpsman", "14th Corpsman", "15th Corpsman", "21st Corpsman", "Halpha")):
        origin = {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"}
    elif any(k in en_name for k in ("Canaanite", "Wyvern Corps")):
        origin = {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"}
    elif any(k in en_name for k in ("Gram Soldier", "Razelian", "Salian", "Selban", "Mars Cleric")):
        origin = {"en": "Allied Kingdoms of Lieberia", "ja": "リベリア諸王国", "vi": "Liên minh các vương quốc Lieberia"}
    elif any(k in en_name for k in ("Cultist", "Lost ", "Sonnenblume")):
        origin = {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"}
    elif any(k in en_name for k in ("Bandit", "Pirate", "Isura", "Senay Pirate", "Ruffian", "Malcontent", "Savage", "Thief", "Sea Lion")):
        origin = {"en": "Lawless Frontier & Seas", "ja": "辺境・海域のアウトロー", "vi": "Vùng biên ải & Hải phận tự do"}
    elif any(k in en_name for k in ("Zombie", "Skeleton", "Ogre", "Gargoyle", "Harpy", "Golem", "Mogall", "Dracozombie", "Monster", "Guardian")):
        origin = {"en": "Dark Summoned Beasts of Lieberia", "ja": "闇の魔物群", "vi": "Ma vật bóng tối Lieberia"}
    elif first_app and first_app.get("chapterTitle"):
        origin = first_app["chapterTitle"]
    else:
        origin = {"en": "Lieberia Continent", "ja": "リベリア大陸", "vi": "Lục địa Lieberia"}

    role_label_en = "Boss Captain" if ch.get("role") == "boss" else "Field Unit / NPC"
    role_label_ja = "敵将・小隊長" if ch.get("role") == "boss" else "一般兵・NPC"
    role_label_vi = "Chỉ huy địch" if ch.get("role") == "boss" else "Binh chủng / NPC"
    cls_str_en = f" ({class_name['en']})" if class_name["en"] != "Unknown" else ""
    cls_str_ja = f"（{class_name['ja']}）" if class_name["ja"] != "不明" else ""
    cls_str_vi = f" ({class_name['vi']})" if class_name["vi"] != "Không rõ" else ""
    return origin, {
        "en": f"{en_name} — {role_label_en}{cls_str_en}",
        "ja": f"{ja_name} — {role_label_ja}{cls_str_ja}",
        "vi": f"{vi_name} — {role_label_vi}{cls_str_vi}",
    }


def _build_generic_or_minor_lore(ch: dict[str, Any], class_by_id: dict[int, dict[str, Any]]) -> dict[str, Any]:
    """Generate clean, ROM-grounded tri-lingual lore for generic troops, arena, trial, and unused slots."""
    cid = ch["id"]
    en_name = ch["name"]["en"]
    ja_name = ch["name"]["ja"]
    vi_name = ch["name"]["vi"]
    cls_obj = class_by_id.get(ch.get("defaultClassId") or 0)
    class_name = cls_obj["name"] if cls_obj else {"en": "Unknown", "ja": "不明", "vi": "Không rõ"}
    apps = ch.get("appearances") or []

    if en_name.startswith("Unused"):
        return {
            "origin": {"en": "ROM Character Table", "ja": "ROM人物テーブル", "vi": "Bảng nhân vật ROM"},
            "roleSummary": {"en": "Unused character slot (Unplaced in campaign)", "ja": "未使用キャラクター枠", "vi": "Ô nhân vật chưa sử dụng"},
            "biography": {
                "en": f"Character slot #{cid} ({en_name} / {ja_name}) is an empty placeholder entry reserved inside SLPS_031.77's character table with no battle map deployment, portrait, or story script.",
                "ja": f"人物ID#{cid}（{ja_name}）はSLPS_031.77の人物テーブル内に確保された未使用プレースホルダ枠であり、マップ出撃や会話イベントには使用されていません。",
                "vi": f"Vị trí nhân vật #{cid} ({en_name} / {ja_name}) là ô trống dự phòng trong bảng nhân vật SLPS_031.77, không có dữ liệu ra trận, chân dung hay lời thoại.",
            },
            "storyArc": {
                "en": "Unused ROM placeholder entry without campaign appearances.",
                "ja": "本編未登場の没データ枠。",
                "vi": "Ô dữ liệu trống không xuất hiện trong chiến dịch.",
            },
            "endingNote": None,
        }

    origin, role_sum = _infer_faction_region_from_char(ch, class_name)
    titles = ch.get("titles") or []
    t0 = (titles[0].get("name") if isinstance(titles[0], dict) and "name" in titles[0] else titles[0]) if titles else None
    title_note_en = f" bearing the title '{t0['en']}'" if t0 else ""
    title_note_ja = f"（「{t0['ja']}」の称号持ち）" if t0 else ""
    title_note_vi = f" mang danh hiệu '{t0['vi']}'" if t0 else ""

    if apps:
        ch_list_en = ", ".join(dict.fromkeys(a["chapterTitle"]["en"] for a in apps[:3]))
        ch_list_ja = "・".join(dict.fromkeys(a["chapterTitle"]["ja"] for a in apps[:3]))
        ch_list_vi = ", ".join(dict.fromkeys(a["chapterTitle"]["vi"] for a in apps[:3]))
        more_en = f" and {len(apps) - 3} more deployment(s)" if len(apps) > 3 else ""
        more_ja = f"ほか全{len(apps)}隊" if len(apps) > 3 else f"（全{len(apps)}隊）"
        more_vi = f" và {len(apps) - 3} lần xuất hiện khác" if len(apps) > 3 else ""
        cls_phrase_en = f" as a {class_name['en']}" if class_name["en"] != "Unknown" else ""
        cls_phrase_ja = f"の{class_name['ja']}として" if class_name["ja"] != "不明" else "として"
        cls_phrase_vi = f" thuộc lớp {class_name['vi']}" if class_name["vi"] != "Không rõ" else ""
        bio = {
            "en": f"{en_name}{title_note_en} deploys across TearRing Saga's battle rosters{cls_phrase_en}, fighting in {ch_list_en}{more_en}.",
            "ja": f"{ja_name}{title_note_ja}は戦場データ上{cls_phrase_ja}登場するキャラクター・部隊で、{ch_list_ja}{more_ja}に配置されています。",
            "vi": f"{vi_name}{title_note_vi} là đơn vị chiến đấu{cls_phrase_vi}, tham gia đối đầu tại {ch_list_vi}{more_vi}.",
        }
        arc = {
            "en": f"Appears in {len(apps)} roster deployment(s), starting at {apps[0]['chapterTitle']['en']}.",
            "ja": f"{apps[0]['chapterTitle']['ja']}をはじめ計{len(apps)}件の部隊データに登場。",
            "vi": f"Xuất hiện trong {len(apps)} đội hình chiến đấu, mở đầu tại {apps[0]['chapterTitle']['vi']}.",
        }
    else:
        bio = {
            "en": f"{en_name} ({ja_name}) is a named character slot in TearRing Saga's ROM table whose presence serves lore, cutscenes, or reserve battle scripting.",
            "ja": f"{ja_name}は人物テーブルに登録されたキャラクターで、物語上の言及や設定・予備スクリプト等に関わる人物枠です。",
            "vi": f"{vi_name} ({ja_name}) là nhân vật được định danh trong bảng dữ liệu ROM của TearRing Saga, phục vụ bối cảnh cốt truyện hoặc kịch bản dự phòng.",
        }
        arc = {
            "en": "Registered in SLPS_031.77 character table without an active map squad placement.",
            "ja": "SLPS_031.77人物テーブル登録枠（マップ部隊配置なし）。",
            "vi": "Có mặt trong bảng nhân vật SLPS_031.77 nhưng không xếp đội hình bản đồ.",
        }

    return {
        "origin": origin,
        "roleSummary": role_sum,
        "biography": bio,
        "storyArc": arc,
        "endingNote": None,
    }


def _clean_quote_text(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("\r", " ").replace("\n", " ")).strip()


def _fact(
    title: tuple[str, str, str],
    text: tuple[str, str, str],
    file_id: str | None = None,
    scene_id: int | None = None,
    category: str = "fact",
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "title": {"en": title[0], "ja": title[1], "vi": title[2]},
        "text": {"en": text[0], "ja": text[1], "vi": text[2]},
        "category": category,
    }
    if file_id and scene_id is not None:
        out["dialogueRef"] = {"fileId": file_id, "sceneId": scene_id}
    return out


CHARACTER_FACTS: dict[int, list[dict[str, Any]]] = {
    37: [
        _fact(
            ("Secret Maternal Half-Sister", "隠し姉妹・サーシャとの血縁", "Em gái cùng mẹ khác cha bí mật"),
            (
                "In the epilogue farewell, {char:5} notices {char:37} wears a pendant matching {char:1002}’s — revealing {char:37} is the son of {char:1003} and {char:1002} from years before {char:1002} married {char:68}, making {char:5} his younger half-sister.",
                "エンディングで{char:5}が{char:37}のペンダントに気づき、{char:1003}と{char:1002}のかつての仲から生まれた異父兄妹であることが明かされます。",
                "Ở màn kết, {char:5} nhận ra mặt dây chuyền của {char:37} giống hệt của {char:1002} — hé lộ {char:37} là con của {char:1003} và {char:1002}, tức anh trai cùng mẹ khác cha của {char:5}.",
            ),
            "MG1_GEVMSG44",
            65993,
        ),
        _fact(
            ("Heir of Salia & {item:29}", "サリア王家の血脈と{item:29}", "Huyết thống Salia & Thánh kiếm {item:29}"),
            (
                "On Map 33 at the Temple of Salia, {char:37} draws the Sacred Sword {item:29} and fights beside {char:1}, {char:47}, and {char:49} to shatter {char:255}’s barrier in Map 40.",
                "第33章のサリア神殿で{item:29}を引き抜き、最終決戦では{char:1}・{char:47}・{char:49}と共に{char:255}の結界を打ち破ります。",
                "Ở Màn 33 tại Thần điện Salia, {char:37} rút thanh {item:29} và cùng {char:1}, {char:47}, {char:49} phá lá chắn của {char:255} ở Màn 40.",
            ),
        ),
        _fact(
            ("Exclusive World Map & Morse Tower", "フリー遭遇戦・モースの塔の専権", "Đặc quyền Tháp Morse & Giao tranh tự do"),
            (
                "Only {char:37}’s brigade can enter repeatable World Map monster skirmishes and the 6-floor Morse Tower (Revival Shrine), safely grinding EXP and weapon ★ stars.",
                "ワールドマップの遭遇戦および全6層のモースの塔（蘇生の神殿）に挑戦できるのは{char:37}隊だけです。",
                "Chỉ duy nhất đạo quân của {char:37} mới vào được Tháp Morse 6 tầng và các trận giao tranh quái vật tự do.",
            ),
        ),
        _fact(
            ("Map 29 Rival Duel: Holmes vs Xyon", "第29章 グラナダの対決：ホームズ対シオン", "Đấu tay đôi Màn 29: Holmes vs Xyon"),
            (
                "Crossing blades with Imperial General {char:133} during the liberation of Granada in Map 29 triggers unique battle and defeat exchanges between two proud commanders.",
                "第29章グラナダ解放戦で帝国将軍{char:133}と刃を交えると、互いを認め合う専用の戦闘・撃破会話が発生します。",
                "Khi giao chiến với Tướng Đế quốc {char:133} tại Granada ở Màn 29, cả hai sẽ nổ ra hội thoại đối đầu và bại trận đặc biệt.",
            ),
            "MB1_MB145",
            8,
            category="interaction",
        ),
        _fact(
            ("Shattering Gerxel’s Barrier (4 Sacred Swords)", "4聖剣によるガーゼルの結界破壊", "Phá kết giới Gerxel bằng 4 Thánh kiếm"),
            (
                "In Map 40, positioning {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}), and {char:49} ({item:30}) on the four cardinal tiles directly surrounding {char:255} shatters his invincible barrier.",
                "第40章では{char:1}（{item:27}）・{char:37}（{item:29}）・{char:47}（{item:28}）・{char:49}（{item:30}）の4人で{char:255}の上下左右を包囲することで無敵の結界を破れます。",
                "Ở Màn 40, xếp {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}) và {char:49} ({item:30}) đứng vào 4 ô kề xung quanh {char:255} sẽ phá tan kết giới bất tử của hắn.",
            ),
            category="interaction",
        ),
    ],
    5: [
        _fact(
            ("Secret Older Half-Brother", "隠し兄・ホームズとの関係", "Người anh cùng mẹ khác cha bí mật"),
            (
                "At the end of the war, {char:5} realizes {char:37} carries the same pendant as her mother {char:1002} — making {char:37} (son of {char:1003} and {char:1002}) her older maternal half-brother.",
                "エンディングで{char:37}のペンダントが母{char:1002}のものと同じだと見抜き、彼と異父兄妹である真実に気づきます。",
                "Sau chiến tranh, {char:5} phát hiện chiếc dây chuyền của {char:37} y hệt của mẹ mình {char:1002} — xác nhận {char:37} là anh trai cùng mẹ khác cha.",
            ),
            "MG1_GEVMSG44",
            447,
        ),
        _fact(
            ("Missing Father & Key Recruitments", "行方不明の父と重要説得", "Người cha mất tích & Các màn thu phục"),
            (
                "Her missing father King Lofal returns alive as {char:68}, and {char:5} personally unlocks key allies including {char:74}, {char:21}’s friend {char:25}, and rescuing {char:6} on Map 38.",
                "行方不明だった父ロファール王は{char:68}として生還。さらに{char:74}・{char:25}・{char:6}ら主要キャラの加入・救出に大きく関わります。",
                "Vua cha Lofal thất lạc thực chất vẫn sống dưới tên {char:68}; ngoài ra {char:5} giữ vai trò then chốt khi chiêu mộ {char:74}, {char:25} và giải cứu {char:6}.",
            ),
            "MG1_GEVMSG44",
            451,
        ),
        _fact(
            ("Protected on Map 6 & by Roger’s Chivalry", "第6章ノートンの攻撃回避＆ロジャーの騎士道", "Được Norton kiêng dè ở Màn 6 & Luật hiệp sĩ của Roger"),
            (
                "Enemy commander {char:19} refuses to attack young Princess {char:5} on Map 6 so she can approach and recruit him mid-battle; likewise, {char:18} refuses to strike and always misses her on Maps 4 and 7.",
                "第6章の{char:19}は幼い{char:5}へ決して攻撃を仕掛けないため安全に説得でき、第4・7章の{char:18}も騎士道から攻撃せず命中率0%になります。",
                "Ở Màn 6, tướng địch {char:19} từ chối tấn công Công chúa {char:5} giúp cô an toàn tiếp cận thu phục; tương tự ở Màn 4 & 7, {char:18} cũng không ra đòn và luôn đánh hụt cô.",
            ),
            "MB1_MB6",
            1,
            category="interaction",
        ),
        _fact(
            ("Map 6 Flight Promotion: {item:174}", "第6章 ペガサス昇格イベント：{item:174}", "Thăng chức Phi mã ở Màn 6: {item:174}"),
            (
                "Talk to {char:21} on Map 6 to receive Queen {char:1002}’s {item:174} (delivered by {char:13}), allowing {char:5} to promote into a Pegasus Knight. Wait until Lv 10 to learn Gale & Elite first before transforming.",
                "第6章で{char:21}に話しかけると{char:13}経由で母{char:1002}の{item:174}を受け取りペガサスナイトへ昇格可能。疾風とエリートの習得を待ってLv10以降に使うのが定石です。",
                "Nói chuyện với {char:21} ở Màn 6 để nhận {item:174} của Hoàng hậu {char:1002} (qua tay {char:13}), giúp {char:5} chuyển nghề thành Kỵ sĩ Phi mã. Nên đợi đạt Lv 10 học xong Gale & Elite rồi mới dùng.",
            ),
            "MB1_MB6",
            0,
        ),
    ],
    1002: [
        _fact(
            ("Mother of Both Sasha & Holmes", "サーシャとホームズ二人の母", "Mẹ ruột của cả Sasha lẫn Holmes"),
            (
                "Before marrying {char:68} (King Lofal) and raising {char:5}, {char:1002} had a past romance with {char:1003} — making her the biological mother of {char:37} as well.",
                "{char:68}（ロファール王）に嫁ぎ{char:5}を産む前、若き日の{char:1003}との間に{char:37}を授かっていたため、二人の実母にあたります。",
                "Trước khi kết hôn cùng {char:68} và sinh ra {char:5}, {char:1002} từng có mối tình với {char:1003} — bà chính là mẹ ruột của cả {char:37}.",
            ),
            "MG1_GEVMSG44",
            455,
        ),
    ],
    1003: [
        _fact(
            ("Father of Holmes & Old Flame of Queen Liza", "ホームズの父にしてリーザ王妃の元恋人", "Cha ruột của Holmes & Mối tình xưa với Liza"),
            (
                "Though stern toward {char:37} in public (to the amusement of {char:38}), {char:1003} quietly treasures his son; his past bond with {char:1002} makes {char:5} {char:37}’s younger half-sister.",
                "表向きは{char:37}に厳しい態度をとりますが誇りに思っており、かつて愛した{char:1002}との間に{char:37}をもうけています。",
                "Ngoài mặt nghiêm khắc với {char:37} (như {char:38} hay trêu), {char:1003} rất tự hào về con trai; mối tình năm xưa với {char:1002} cũng nối huyết thống giữa {char:37} và {char:5}.",
            ),
            "MB1_MB147",
            0,
        ),
    ],
    38: [
        _fact(
            ("Biological Son of Witch Carla & Lover of Sierra", "魔女カルラの実子とシエラとの絆", "Con ruột Ma nữ Carla & Mối tình với Sierra"),
            (
                "Named 'Teo' at birth by his mother, Gerxel Dark Witch {char:162}, {char:38} was raised by Swordmaster {char:69} alongside {char:9} on Il Island — and shares a deep romantic bond with {char:156}, who can resurrect him via the {item:23} event.",
                "母である魔女{char:162}から「テオ」と名付けられた後、イル島の剣聖{char:69}に{char:9}と共に育てられました。また{char:156}とは深い恋愛関係にあり、{item:23}を巡る蘇生イベントで結ばれます。",
                "Vốn được mẹ ruột là Ma nữ {char:162} đặt tên 'Teo', {char:38} được Kiếm thánh {char:69} nuôi lớn cùng {char:9} trên Đảo Il — và có mối tình sâu đậm với {char:156}, người có thể hồi sinh anh qua sự kiện kiếm {item:23}.",
            ),
            "MB1_MB62",
            65544,
        ),
        _fact(
            ("Raised by Yoda & {item:23} Revival", "剣聖ヨーダの養子と{item:23}", "Con nuôi Kiếm thánh Yoda & Kiếm {item:23}"),
            (
                "Il Village’s legendary master {char:69} raised {char:38} and taught him his blade; if {char:38} falls carrying {item:23} without {char:156} in the army, she triggers a secret resurrection arc!",
                "イルの村の達人{char:69}が{char:38}を育てて剣を授けました。もし{char:156}未加入の状態で{item:23}を持って戦死すると特別な蘇生イベントが発生します。",
                "Kiếm Thánh {char:69} ở làng Il đã nuôi dưỡng và truyền kiếm cho {char:38}; nếu {char:38} tử trận khi cầm {item:23} mà chưa có {char:156}, sự kiện hồi sinh ẩn sẽ kích hoạt.",
            ),
            "MB1_MB124",
            1,
        ),
        _fact(
            ("Equal-Footing Scimitar Duel vs Vega", "ヴェガとのシミター対決イベント", "Trận đấu kiếm Scimitar tay đôi cùng Vega"),
            (
                "During an interlude confrontation witnessed by {char:87}, {char:38} asks rival {char:14} to set aside their prf blades {item:23} and {item:20} so they can duel purely on skill with matching Scimitars—neither fighter can be killed during this scripted duel before {char:87} breaks it up.",
                "{char:87}を証人に立て、互いに愛剣{item:23}と{item:20}を封印して市販のシミターのみで立ち会う名勝負シーン。脚本上の決闘のため相討ちにはならず、互いの実力を認め合ったところで{char:87}が止めに入ります。",
                "Trước sự chứng kiến của {char:87}, {char:38} đề nghị kỳ phùng địch thủ {char:14} cất hai thanh kiếm trấn phái {item:23} và {item:20} để phân tài cao thấp công bằng bằng Scimitar — cả hai đều không thể bị hạ sát trong trận đấu kịch bản này trước khi {char:87} can ngăn.",
            ),
            "MB1_MB136",
            5,
            category="interaction",
        ),
        _fact(
            ("Cannot Be Killed by Mother Carla & {item:23} Revival", "実母カルラからの不殺判定＆{item:23}による蘇生", "Mẹ ruột Carla không thể giết & Hồi sinh nhờ {item:23}"),
            (
                "In combat, {char:162} can never kill {char:38} (her biological son)—any lethal hit she lands is prevented, accompanied by emotional battle and defeat dialogues. Additionally, falling while carrying {item:23} prevents permanent death and triggers {char:156}’s early revival event if she has not joined yet.",
                "実戦において実母{char:162}は息子{char:38}に対して絶対にトドメを刺すことができず、専用の戦闘・撃破会話が発生します。また{item:23}を所持して倒れた場合は戦死リストに入らず、未加入なら{char:156}による蘇生イベントへ繋がります。",
                "Trong giao chiến, {char:162} tuyệt đối không thể hạ sát {char:38} (con ruột của bà) — mọi đòn chí tử đều bị chặn lại kèm lời thoại đầy bi kịch. Ngoài ra, nếu ngã xuống khi đang giữ {item:23}, {char:38} miễn nhiễm tử trận vĩnh viễn và kích hoạt cảnh hồi sinh cùng {char:156}.",
            ),
            "MB1_MB62",
            7,
            category="interaction",
        ),
    ],
    156: [
        _fact(
            ("Elder Daughter of High Priest Maios & Sister of Meriel", "水の神殿マイオスの長女・メリエルの姉", "Trưởng nữ Đại tư tế Maios & Chị gái Meriel"),
            (
                "Grew up alongside younger sister {char:22} as the elder daughter of High Priest Maios of the Holy Water Shrine before being captured by {char:139}, later reuniting with her lover {char:38} in Holmes's army.",
                "水の神殿の大司祭マイオスの長女で{char:22}の姉にあたり、かつて{char:139}に囚われた後に愛する{char:38}のもとへ合流します。",
                "Là trưởng nữ của Đại tư tế Maios tại Thần điện Nước và là chị gái ruột của {char:22}; sau biến cố bị {char:139} bắt giữ, cô đứng về phía người yêu {char:38} trong đội Holmes.",
            ),
            "MB1_MB52",
            4,
        ),
        _fact(
            ("Secret Split 2 Early Recruitment", "第2回編成時の早期加入裏技", "Mẹo chiêu mộ sớm ở Đợt chia quân 2"),
            (
                "Although {char:156} normally joins much later, letting {char:38} fall in battle before Split 2 (with {item:23} unequipped so it cannot auto-revive him) triggers {char:156} to join {char:37}’s army early; {char:38} can later be revived at Morse Tower 6F with {item:171}.",
                "本来は終盤加入の{char:156}ですが、第2回部隊編成前に{char:38}から{item:23}を外した状態で撃破させておくと{char:37}軍へ早期加入します（{char:38}は後にモースの塔6Fの{item:171}で蘇生可能）。",
                "Thông thường {char:156} gia nhập rất muộn, nhưng nếu để {char:38} tử trận trước Đợt chia quân 2 (nhớ tháo {item:23} để kiếm không tự hồi sinh), {char:156} sẽ gia nhập sớm phe {char:37}; sau này vẫn hồi sinh được {char:38} tại Tầng 6 Tháp Morse bằng {item:171}.",
            ),
        ),
    ],
    69: [
        _fact(
            ("Adoptive Father of Shigen & Biological Father of Julia", "シゲンの養父・ジュリアの実父・9道場の師", "Cha nuôi Shigen, Cha ruột Julia & Võ sư 9 Võ Đường"),
            (
                "Revealed on Map 30 in Il Village to be the quiet swordmaster who raised {char:38} as his adoptive son alongside biological daughter {char:9}, passing down Astra and guarding the 9 combat-skill training halls.",
                "第30章のイルの村で実娘{char:9}と共に養子{char:38}を育て上げた剣豪の父であることが明かされ、秘剣・流星の使い手として9つの奥義道場を守護しています。",
                "Ở Màn 30 tại làng Il, {char:69} được tiết lộ là cha ruột của {char:9} và là cha nuôi đã nuôi nấng {char:38}, truyền lại tuyệt kỹ Astra và canh giữ 9 võ đường.",
            ),
            "MB1_MB124",
            1,
        ),
        _fact(
            ("Map 30 Astra Training Duel vs Julia", "第30章 ジュリアとの流星修得イベント戦", "Trận đấu truyền thụ Astra cùng Julia ở Màn 30"),
            (
                "During Map 30 at Il Village, {char:69} tests his daughter {char:9} in a scripted sword duel to help her awaken Astra; neither combatant can be killed during this duel.",
                "第30章イルの村で実娘{char:9}の腕を試すために行う秘剣・流星修得のイベント戦。この脚本対決中は双方が致命傷を受けないよう保護されています。",
                "Tại làng Il ở Màn 30, {char:69} trực tiếp thử kiếm cùng con gái {char:9} để giúp cô thức tỉnh tuyệt kỹ Astra; cả hai đều được bảo vệ bất tử trong trận tỷ thí kịch bản này.",
            ),
            "MB1_MB124",
            5,
            category="interaction",
        ),
        _fact(
            ("Old-Acquaintance Confrontation vs Vega", "ヴェガとの因縁の戦闘会話", "Cuộc chạm trán trên chiến trường với Vega"),
            (
                "If {char:14} faces {char:69} in combat, the two master swordsmen recognize each other from the past and exchange a unique pre-battle dialogue.",
                "{char:14}と{char:69}が戦場で剣を交えると、かつての因縁を知る者同士として専用の戦闘会話が発生します。",
                "Nếu {char:14} giao chiến với {char:69} trên chiến trường, hai bậc thầy kiếm thuật nhận ra nhau từ quá khứ và kích hoạt hội thoại riêng.",
            ),
            "MB1_MB31",
            65545,
            category="interaction",
        ),
    ],
    10: [
        _fact(
            ("True Identity: Princess Maeve", "正体はリーヴェ王女メーヴ", "Thân thế thật: Công chúa Maeve xứ Reeve"),
            (
                "Though disguised as a modest priestess beside {char:8} and {char:65} on Map 2, {char:10} is Princess Maeve of Reeve — one of the Four Maidens of Yutona linked to {char:1}.",
                "第2章では{char:8}・{char:65}と暮らすシスターを装っていますが、真の正体は{char:1}と縁深いリーヴェのメーヴ王女です。",
                "Dù ẩn thân làm nữ tu bên {char:8} và {char:65} ở Màn 2, {char:10} thực chất là Công chúa Maeve xứ Reeve và là một trong Tứ Thánh Nữ.",
            ),
            "MG1_GEVMSG33",
            334,
        ),
        _fact(
            ("Water Dragon Maiden & {item:144}", "水の竜の巫女・{item:144}と{item:27}", "Thánh nữ Thủy Long & {item:144}"),
            (
                "One of Yutona’s four daughters chosen as the Water Maiden and bound to Water Dragon {char:252} through the {item:144} forged by Yutona; after {char:139} seized her from the Water Shrine until {char:50} and Octavus rescued her, she entrusts the Ring to {char:1} to awaken {item:27} and calls upon {char:252} in crisis.",
                "ユトナの四巫女の一人として水の神殿を守り、{item:144}を通じて水竜{char:252}と結ばれています。一度は{char:139}に囚われ腕輪を奪われるも{char:50}らに救出され、後に{item:27}を蘇らせるため腕輪を{char:1}へ託しました。",
                "Là một trong Tứ Thánh Nữ của Yutona mang ấn Thủy Long {char:252} qua chiếc {item:144} do chính Yutona rèn. Từng bị {char:139} bắt giữ từ Thần điện Nước trước khi được {char:50} và Octavus giải cứu, cô trao Nhẫn lại cho {char:1} để thức tỉnh {item:27}.",
            ),
            "MB1_MB30",
            65545,
        ),
    ],
    1: [
        _fact(
            ("Wielder of {item:27} & Childhood Friends", "{item:27}と幼馴染の絆", "Chủ nhân {item:27} & Tình bạn thời thơ ấu"),
            (
                "Lifelong friends with {char:37} and guided by faithful retainer {char:1001}, {char:1} claims {item:27} in Map 37 and unites with {char:37}, {char:47}, and {char:49} to vanquish {char:255}.",
                "{char:37}とは無二の親友であり、忠臣{char:1001}に支えられながら第37章で{item:27}を覚醒させ{char:255}に挑みます。",
                "Là bạn tri kỷ từ nhỏ của {char:37} dưới sự phò tá của {char:1001}, {char:1} rút thanh {item:27} ở Màn 37 và cùng {char:37}, {char:47}, {char:49} hạ {char:255}.",
            ),
        ),
        _fact(
            ("Saving Stephanie on Map 34 → {item:19}", "第34章の説得とバルカの遺品{item:19}", "Cứu Stephanie ở Màn 34 → {item:19}"),
            (
                "On Map 34 (BM17), have {char:1} talk to Princess {char:76} instead of defeating her so she is taken safely into custody and escorted by {char:73} to {char:47}. After Map 36, {char:76} reconciles with {char:1} and gifts him her late father {char:79}’s {item:19} (+7 MAG/MDEF while equipped).",
                "第34章で敵として現れる{char:76}を倒さずに{char:1}で説得して保護すると、{char:73}の護衛で{char:47}のもとへ送られます。第36章クリア後、和解した{char:76}から亡父{char:79}の形見である{item:19}（装備中MDEF+7）を譲り受けます。",
                "Ở Màn 34 (BM17), cho {char:1} nói chuyện thu phục/bảo hộ Công chúa {char:76} thay vì hạ gục cô để {char:73} đưa cô về với {char:47}. Sau Màn 36, {char:76} làm hòa và trao tặng {char:1} thanh {item:19} (+7 MAG/Kháng phép khi cầm) — di vật của cha cô {char:79}.",
            ),
            "MG1_GEVMSG17",
            64,
        ),
        _fact(
            ("Shattering Gerxel’s Barrier (4 Sacred Swords)", "4聖剣によるガーゼルの結界破壊", "Phá kết giới Gerxel bằng 4 Thánh kiếm"),
            (
                "In Map 40, positioning {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}), and {char:49} ({item:30}) on the four cardinal tiles adjacent to {char:255} shatters {char:255}’s invincible barrier.",
                "第40章で{char:1}（{item:27}）・{char:37}（{item:29}）・{char:47}（{item:28}）・{char:49}（{item:30}）が{char:255}の上下左右を囲むと無敵の結界が砕け散ります。",
                "Ở Màn 40, đặt {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}) và {char:49} ({item:30}) ở bốn ô kề xung quanh {char:255} để phá tan lớp kết giới bất khả xâm phạm.",
            ),
            category="interaction",
        ),
        _fact(
            ("Map 35 Duel vs Julius & Confrontations with Stephanie / Zepp", "第35章ジュリアス決闘＆エステファーネ・ゼップ戦", "Đấu tay đôi Julius Màn 35 & Chạm trán Stephanie / Zepp"),
            (
                "Facing Prince {char:63} at Reeve Royal Palace in Map 35 triggers a pivotal duel, alongside special combat/encounter exchanges against Princess {char:76} (Map 34) and former vassal {char:169} (Map 26).",
                "第35章リーヴェ王宮での{char:63}との直接対決をはじめ、第34章の{char:76}や第26章の元家臣{char:169}との専用会話が用意されています。",
                "Đối đầu Hoàng tử {char:63} tại Hoàng cung Reeve ở Màn 35 sẽ kích hoạt màn thoại kịch tính, bên cạnh các cuộc chạm trán riêng với {char:76} (Màn 34) và kẻ phản bội {char:169} (Màn 26).",
            ),
            "MB1_MB47",
            65545,
            category="interaction",
        ),
    ],
    7: [
        _fact(
            ("Son of Sage Alfred & Brother of Mel", "賢者アルフレッドの息子・メルの弟", "Con trai Hiền triết Alfred & Em trai Mel"),
            (
                "Late-game interludes reveal Sage {char:83} is the biological father of both {char:7} and older sister {char:21} — grandfather {char:50} and mother {char:263} raised them in Welt after {char:83} vanished.",
                "終盤イベントで賢者{char:83}が{char:7}と姉{char:21}の実父であったことが判明し、ウェルトで祖父{char:50}と母{char:263}に育てられた親子の感動的な再会が描かれました。",
                "Ở hồi cuối, Hiền triết {char:83} được xác nhận là cha ruột của cả {char:7} và chị gái {char:21}, sau khi hai chị em được ông ngoại {char:50} và mẹ {char:263} nuôi lớn tại Welt.",
            ),
            "MG1_GEVMSG37",
            372,
        ),
        _fact(
            ("Cousin of Prince Sennet & Princess Neyfa", "セネト王子・ネイファ王女の従兄弟", "Anh em họ của Hoàng tử Sennet & Công chúa Neyfa"),
            (
                "Because his mother {char:263} and the late Lady Selene were sisters from Wind Sage {char:50}'s family, {char:7} and {char:21} are first cousins to {char:47} and {char:48}.",
                "母{char:263}と亡きセレーネ妃が風の賢者{char:50}の家系の姉妹であるため、{char:7}と{char:21}は{char:47}および{char:48}と従兄弟にあたります。",
                "Vì mẹ {char:263} và cố Công nương Selene là chị em ruột trong gia tộc Hiền triết Gió {char:50}, nên {char:7} và {char:21} là anh em họ gần với {char:47} và {char:48}.",
            ),
            "MG1_GEVMSG32",
            326,
        ),
    ],
    21: [
        _fact(
            ("Daughter of Alfred & Older Sister of Maruj", "アルフレッドの娘・マリュージュの姉", "Con gái Hiền triết Alfred & Chị gái Maruj"),
            (
                "Discovers on the continent that legendary Sage {char:83} is her father alongside younger brother {char:7}; visiting her grandfather {char:50}’s Mars Temple with {char:21} also unlocks an {item:121} staff event.",
                "実父が賢者{char:83}で{char:7}が弟であると知り、祖父{char:50}のマルス神殿イベントを通じて{item:121}も入手できます。",
                "Phát hiện mình là con gái của Hiền triết {char:83} và chị gái của {char:7}; đồng thời có sự kiện tại Đền Mars của ông ngoại {char:50} nhận gậy {item:121}.",
            ),
            "MG1_GEVMSG37",
            372,
        ),
        _fact(
            ("Cousin of Prince Sennet & Princess Neyfa", "セネト王子・ネイファ王女の従姉", "Chị họ của Hoàng tử Sennet & Công chúa Neyfa"),
            (
                "In Interlude 32, {char:47} and {char:48} address {char:21} and {char:7} as cousins because {char:48} and {char:47}’s late mother Selene was {char:263}’s sister.",
                "幕間32では、{char:47}と{char:48}の母セレーネと{char:263}が姉妹であることから、{char:21}と{char:7}に「いとこ」として親しく語りかけます。",
                "Trong hoạt cảnh 32, {char:47} và {char:48} gọi {char:21} và {char:7} là anh chị em họ vì cố phu nhân Selene là chị em ruột với mẹ {char:263}.",
            ),
            "MG1_GEVMSG32",
            326,
        ),
        _fact(
            ("Protected by Roger’s Chivalry on Maps 4 & 7", "第4・7章 ロジャーの騎士道による攻撃無効化", "Được che chở bởi Luật Hiệp sĩ của Roger ở Màn 4 & 7"),
            (
                "Enemy Paladin {char:18} refuses to initiate attacks AND automatically misses (0% hit) against {char:21} (as well as 8 other early heroines), letting {char:21} safely approach and recruit him on Map 7.",
                "敵対時の{char:18}は{char:21}（および女性陣8名）に対して攻撃を仕掛けず、反撃時でも必ず命中0%で外れるため、第7章で安全に近づいて説得できます。",
                "Khi còn ở phe địch tại Màn 4 và 7, {char:18} từ chối chủ động tấn công và luôn đánh trượt (0% chính xác) trước {char:21} cùng 8 nữ anh hùng khác, giúp cô dễ dàng áp sát thu phục anh ở Màn 7.",
            ),
            "MB1_MB7",
            65543,
            category="interaction",
        ),
        _fact(
            ("Delivers {item:174} for {char:5} (Map 6)", "第6章 {char:5}への{item:174}届け役", "Người trao {item:174} cho {char:5} ở Màn 6"),
            (
                "On Map 6, {char:21} delivers Queen {char:1002}’s {item:174} (entrusted by {char:13}) when {char:5} speaks to her, enabling {char:5}’s Pegasus Knight promotion.",
                "第6章で{char:13}から預かった{char:1002}の{item:174}を所持して登場し、{char:5}に話しかけられることでそれを手渡します。",
                "Xuất hiện ở Màn 6 cùng cây {item:174} do {char:13} chuyển giao từ Hoàng hậu {char:1002}, trao lại cho {char:5} khi cô đến nói chuyện.",
            ),
            "MB1_MB6",
            0,
        ),
        _fact(
            ("Double {item:121} Trick at Mars Temple", "マルス神殿での{item:121}二重入手技", "Mẹo nhận hai gậy {item:121} tại Đền Mars"),
            (
                "Before triggering grandfather {char:50}’s Mars Temple event with {char:21}, filling all 8 inventory slots on {char:21} overflows the reward cleanly to grant a second copy of the rare {item:121} staff.",
                "祖父{char:50}のマルス神殿イベントを起こす前に{char:21}の持ち物8枠をすべて埋めておくと、アイテム溢れ処理により希少な{item:121}をもう1本余分に入手できます。",
                "Trước khi kích hoạt sự kiện Đền Mars của ông ngoại {char:50}, hãy lấp đầy cả 8 ô túi đồ của {char:21} để kích hoạt tràn kho nhận thêm một cây gậy {item:121} thứ hai.",
            ),
        ),
    ],
    83: [
        _fact(
            ("Secret Father of Maruj & Mel", "マリュージュとメルの実父", "Cha ruột bí mật của Maruj & Mel"),
            (
                "Decades of guarding {char:47} and mourning old tragedies kept {char:83} apart from his children {char:7} and {char:21} until their reunion late in the war.",
                "{char:47}を守りながら過去の過ちを背負っていたため長らく離れて暮らしていましたが、終盤で実子{char:7}と{char:21}に再会します。",
                "Vì mải bảo hộ {char:47} và mang mặc cảm quá khứ nên {char:83} phải xa cách hai con ruột {char:7} và {char:21} tới tận cuối cuộc chiến.",
            ),
            "MG1_GEVMSG37",
            372,
        ),
    ],
    68: [
        _fact(
            ("True King Lofal of Welt", "行方不明のウェルト王ロファール", "Vua Lofal mất tích của vương quốc Welt"),
            (
                "Believed killed at the Battle of Balt, King Lofal survived in disguise as {char:68} — eventually reuniting with daughter {char:5} and wife {char:1002} at the war’s end.",
                "バルト戦役で戦死したと思われていましたが{char:68}として生き延びており、終戦時に愛娘{char:5}と妃{char:1002}の元へ帰還します。",
                "Từng bị cho là đã tử trận ở Balt, Vua Lofal vẫn sống sót dưới thân phận {char:68} và đoàn tụ cùng công chúa {char:5} và vương hậu {char:1002}.",
            ),
            "MG1_GEVMSG44",
            451,
        ),
    ],
    65: [
        _fact(
            ("Dancer Transformation & {item:117} Chain", "踊り子イベント・{item:117}", "Chuỗi sự kiện Vũ công & Gậy {item:117}"),
            (
                "Rescuing {char:65} with {char:8} on Map 2, rescuing her again in Oaks’ tavern (Map 14), and returning to Verje unlocks her unique Dancer class and the priceless {item:117}.",
                "第2章での救出後、第14章オークス酒場とヴェルジェでの連続イベントを経ることで踊り子への転職と{item:117}を習得できます。",
                "Cứu {char:65} cùng {char:8} ở Màn 2, giải thoát lần nữa tại Oaks (Màn 14) rồi quay lại Verje sẽ giúp cô thăng cấp Vũ công và nhận {item:117}.",
            ),
        ),
    ],
    8: [
        _fact(
            ("Sworn Protector of Plum & Julia", "プラムとジュリアの護衛役", "Người bảo hộ tận tụy của Plum & Julia"),
            (
                "Braves Yazam’s bandits on Map 2 to safeguard {char:65} and train {char:9}, anchoring several hidden Verje and Oaks events for {char:65}.",
                "第2章で山賊から{char:65}や{char:9}を守り抜き、以降もヴェルジェやオークスでの{char:65}関連イベントに関わります。",
                "Lăn xả cứu {char:65} khỏi sơn tặc ở Màn 2 bên cạnh {char:9}, đóng vai trò kích hoạt nhiều cảnh sự kiện của {char:65}.",
            ),
        ),
        _fact(
            ("Map 7 Recruiter of {char:17} & Map 18 {item:54} Bonus", "第7章の{char:17}説得役＆第18章{item:54}入手", "Thu phục {char:17} Màn 7 & Nhận {item:54} Màn 18"),
            (
                "Deploying {char:8} on Map 7 lets him talk {char:17} out of his southeast ballista post to join the army; later in Map 18, having {char:8} visit house (15, 13) yields a bonus {item:54}.",
                "第7章で{char:8}を出撃させて南東のシューター{char:17}に話しかけると仲間にでき、第18章の民家(15, 13)を{char:8}で訪れると{item:54}を獲得できます。",
                "Ra quân {char:8} ở Màn 7 giúp anh trò chuyện thu phục pháo thủ {char:17} ở góc đông nam; ngoài ra ghé nhà (15, 13) ở Màn 18 bằng {char:8} còn nhận thêm rìu {item:54}.",
            ),
            "MB1_MB6",
            3,
        ),
    ],
    12: [
        _fact(
            ("Scripted Betrayal & Secret Impact on Kate", "離反とケイトへの影響", "Sự kiện phản bội & Ảnh hưởng tới Kate"),
            (
                "Despite joining Runan on Map 5, {char:12} betrays the army before Map 31 as a boss. Crucially, if {char:6} is sent to {char:37}’s squad at Split 3, she defects with {char:12} until {char:5} rescues her on Map 38!",
                "第31章で裏切り敵将となりますが、第3回分岐で{char:6}を{char:37}隊へ入れておくと彼女も連動離脱し、第38章で{char:5}による救出が必要になります。",
                "Đến Màn 31, {char:12} phản bội theo tà giáo. Lưu ý cực quan trọng: nếu giao {char:6} cho đội {char:37} ở lần chia quân 3, cô sẽ bỏ đi theo {char:12} tới tận Màn 38.",
            ),
        ),
        _fact(
            ("Cannot Kill Kate in Map 39 & Early Retreat Protection", "第39章ケイトへの不殺判定＆裏切り前の撤退保護", "Không thể giết Kate ở Màn 39 & Bảo vệ rút lui đầu game"),
            (
                "In Map 39, Dark Knight {char:12} refuses to initiate attacks against {char:6} — and even if {char:6} attacks him first, {char:12} cannot kill her on counterattack (any lethal blow is prevented), triggering heartbreaking battle and defeat lines. Before Map 31, {char:12} also retreats instead of dying permanently if defeated.",
                "第39章の暗黒騎士{char:12}は{char:6}へ攻撃を仕掛けず、{char:6}から挑んだ場合でも反撃で絶対に彼女を殺せない仕様となっています（専用の戦闘・撃破会話あり）。また第31章離反前は倒されても戦死せず撤退します。",
                "Ở Màn 39, {char:12} không chủ động tấn công {char:6} — và ngay cả khi {char:6} chủ động đánh trước, đòn phản công của {char:12} tuyệt đối không thể hạ sát cô, đi kèm hội thoại đầy xót xa. Trước Màn 31, {char:12} cũng chỉ rút lui chứ không chết vĩnh viễn.",
            ),
            "MB1_MB55",
            7,
            category="interaction",
        ),
    ],
    6: [
        _fact(
            ("Split 3 Route Trap with Zieg", "第3回編成分岐の重要注意点", "Bẫy chia quân lần 3 liên quan tới Zieg"),
            (
                "Keep {char:6} in {char:1}’s army at Split 3 unless you want a challenge: if placed with {char:37}, she leaves after {char:12}’s betrayal and spawns endangered on Map 38 needing {char:5} to talk to her.",
                "{char:12}の裏切り後に{char:37}隊へ配置していると一時離脱し、第38章で{char:5}で話しかけて救出する展開になります。",
                "Nếu xếp {char:6} sang đội {char:37} ở lần chia quân 3, cô sẽ rời đội theo {char:12} và xuất hiện trong tình thế nguy cấp tại Màn 38 (cần {char:5} thu phục lại).",
            ),
        ),
        _fact(
            ("Map 39 Confrontation vs Zieg (Zieg Cannot Kill Kate)", "第39章ジークとの対決（ジークから不殺）", "Đối đầu Zieg ở Màn 39 (Zieg không thể hạ sát Kate)"),
            (
                "If {char:6} battles betrayed {char:12} in Map 39, {char:12} refuses to initiate attacks and cannot kill her on counterattack (lethal blows are stopped), unlocking emotional duel dialogues.",
                "第39章で裏切った{char:12}と{char:6}を戦わせると、{char:12}は彼女へトドメを刺すことができず、愛憎が交錯する専用会話が発生します。",
                "Khi cho {char:6} giao chiến với {char:12} ở Màn 39, {char:12} từ chối ra đòn trước và không thể giết chết cô kể cả khi phản công, mở ra chuỗi thoại bi kịch.",
            ),
            "MB1_MB55",
            65544,
            category="interaction",
        ),
    ],
    31: [
        _fact(
            ("Most Intricate Secret Chain in Lieberia", "リーベリア最難関の隠し加入イベント", "Chuỗi chiêu mộ ẩn phức tạp nhất game"),
            (
                "Recruiting {char:31} requires buying Verje’s {item:129} / {item:132}, gifting through {char:3} and {char:4}, rescuing her family’s village in Map 23, and surviving Map 25 — though {char:3} can also depart with her after Razelia!",
                "{char:3}や{char:4}を通じて{item:129}・{item:132}イベントを進め第23章の村を救う必要があり、ラゼリア解放後に{char:3}が彼女と共に離脱する分岐も存在します。",
                "Chiêu mộ {char:31} đòi hỏi một chuỗi dài tặng {item:129} và {item:132} qua {char:3} và {char:4}, cứu làng ở Màn 23; sau giải phóng Razelia, {char:3} có thể chọn rời quân cùng cô.",
            ),
            "MG1_GEVMSG66",
            65726,
        ),
    ],
    3: [
        _fact(
            ("Optional Razelia Departure for Letena", "レティーナのためのラゼリア離脱分岐", "Nhánh rời quân vì Letena sau Razelia"),
            (
                "If you complete every step of {char:31}’s secret quest, {char:3} asks to leave the Liberation Army peacefully once his homeland Razelia is freed so he can stay with {char:31}.",
                "{char:31}加入イベントを完遂していると、故郷ラゼリア奪還後に彼女を守るため軍を離れる感動的なイベントが発生します。",
                "Nếu hoàn tất chuỗi sự kiện của {char:31}, ngay sau khi quê nhà Razelia giải phóng, {char:3} có thể xin xuất ngũ để chăm sóc cho {char:31}.",
            ),
            "MG1_GEVMSG66",
            65726,
        ),
        _fact(
            ("Map 25 Clash vs Mark (Mark Cannot Kill Kreiss)", "第25章マークとの一騎打ち（マークから不殺）", "Đụng độ Mark ở Màn 25 (Mark không thể giết Kreiss)"),
            (
                "When clashing with Sophian Condor Squad knight {char:174} during Map 25, {char:174} cannot land a lethal blow against {char:3} in their initial duel, triggering respectful battle and defeat exchanges.",
                "第25章でソフィアコンドル隊の{char:174}と戦うと、騎士としての敬意から{char:174}は{char:3}にトドメを刺せず専用の戦闘・敗北会話が発生します。",
                "Khi giao chiến với hiệp sĩ {char:174} của Đội Condor Sophia ở Màn 25, {char:174} giữ tay không hạ sát {char:3}, kích hoạt hội thoại đầy trân trọng.",
            ),
            "MB1_MB37",
            6,
            category="interaction",
        ),
    ],
    4: [
        _fact(
            ("Secret Gift Helper for Kreiss & Letena", "クライスとレティーナへの橋渡し", "Cầu nối giữa Kreiss và Letena"),
            (
                "Helps rival friend {char:3} deliver Verje gifts in {char:31}’s recruitment chain and joins {char:3} outside Razelia to recruit {char:36} on Map 26A house (7, 6).",
                "{char:3}をからかいながらも{char:31}イベントを支え、第26章Aでは民家(7, 6)で{char:36}を仲間にできます。",
                "Luôn kề vai sát cánh cùng {char:3} trong chuỗi quà tặng cho {char:31} và giúp chiêu mộ {char:36} tại nhà (7, 6) Màn 26A.",
            ),
        ),
        _fact(
            ("Holds Back & Always Misses Lina", "リーナに対して攻撃せず必ず外れる", "Từ chối tấn công & luôn đánh hụt Lina"),
            (
                "In combat against {char:36}, {char:4} refuses to initiate attacks and his strikes automatically miss (0% hit).",
                "戦闘において{char:4}は{char:36}へ攻撃を仕掛けず、対峙しても命中率0%で絶対に攻撃が当たりません。",
                "Nếu đối đầu {char:36} trên chiến trường, {char:4} từ chối chủ động tấn công và mọi đòn đánh đều trượt (0% chính xác).",
            ),
            category="interaction",
        ),
    ],
    74: [
        _fact(
            ("Luca’s Bonus {item:64} on Map 4", "第4章 弟ルカへの{item:64}贈り物", "Cây {item:64} tặng thêm qua em trai Luca ở Màn 4"),
            (
                "Have her younger brother {char:44} visit Map 4 house (2, 2) first for a free {item:64} before {char:5} or {char:1} recruits {char:74}.",
                "第4章の民家(2, 2)へ{char:5}たちより先に弟{char:44}で訪れると、追加の{item:64}を受け取ることができます。",
                "Ở Màn 4, hãy cho em trai {char:44} ghé nhà (2, 2) nhận miễn phí một cây {item:64} trước rồi mới dùng {char:5} hoặc {char:1} thu phục cô.",
            ),
        ),
        _fact(
            ("Non-Lethal Combat Vow (Leaves Human Foes at 1 HP)", "不殺の誓い（人間敵は必ずHP1残し）", "Lời thề bất sát (Luôn chừa kẻ địch người ở 1 HP)"),
            (
                "In combat, {char:74} refuses to take human lives: any lethal hit against a non-monster enemy is clamped to leave them at 1 HP (making her ideal for feeding EXP), while monsters are slain normally. Only {char:44}’s Map 26A tragedy can lift this vow.",
                "戦闘時、魔物以外の人間敵に対してトドメを刺せず必ずHP1で止める固有仕様を持ちます（育成の削り役に最適）。第26章Aの{char:44}の悲劇を経た場合のみ誓いが解かれます。",
                "Trong chiến đấu, {char:74} thề không giết người: mọi đòn chí tử lên kẻ địch không phải quái vật đều dừng lại ở 1 HP (cực hữu ích để nhường EXP), còn ma thú vẫn bị tiêu diệt bình thường. Lời thề chỉ gỡ bỏ nếu xảy ra bi kịch với {char:44} ở Màn 26A.",
            ),
            "MB1_MB70",
            0,
            category="interaction",
        ),
        _fact(
            ("Map 26A Tragedy That Breaks Her Vow", "第26章A ルカ犠牲と不殺の誓い解除", "Bi kịch Màn 26A gỡ bỏ lời thề bất sát"),
            (
                "Deploying both {char:74} and {char:44} on {char:1}’s route in Map 26A and choosing “Don’t leave” leads the spared soldier to ambush and permanently kill {char:44} — shattering {char:74}’s vow so she can kill humans thereafter.",
                "第26章Aに{char:74}と弟{char:44}を出撃させてクリア後の選択で「たちさらない」を選ぶと、見逃した敵の逆襲で{char:44}が命を落とし、{char:74}の人間敵への不殺の誓いが解かれます。",
                "Đưa cả {char:74} lẫn {char:44} theo quân {char:1} ở Màn 26A rồi chọn “Không rời đi” khiến tên lính được tha quay lại sát hại vĩnh viễn {char:44}, phá bỏ lời thề bất sát để {char:74} có thể hạ sát con người.",
            ),
            "MB1_MB70",
            0,
        ),
    ],
    44: [
        _fact(
            ("Younger Brother of Raquel", "弓聖ラケルの弟", "Em trai của nữ cung thủ Raquel"),
            (
                "Sending {char:44} into house (2, 2) on Map 4 earns a free {item:64} (+30 Crit) from {char:74} without ending the recruitment trigger — {char:5} or {char:1} can recruit her right after.",
                "第4章の民家(2, 2)へ姉{char:74}の勧誘前に訪問すると、追加で{item:64}（必殺+30）を受け取ることができます。",
                "Nếu cho {char:44} ghé nhà (2, 2) ở Màn 4 trước khi {char:5} hoặc {char:1} tới, chị gái {char:74} sẽ tặng riêng một cây {item:64} (+30 Chí mạng).",
            ),
        ),
        _fact(
            ("Map 26A Sacrifice for {char:74}’s Vow", "第26章Aにおける姉{char:74}との別れ", "Sự hy sinh ở Màn 26A liên quan tới {char:74}"),
            (
                "If both {char:44} and {char:74} deploy in Map 26A and you pick “Don’t leave” during the post-battle scene, a spared soldier strikes back and permanently kills {char:44}, lifting {char:74}’s 1 HP non-lethal restriction.",
                "第26章Aで{char:74}と共に出撃し戦闘後に「たちさらない」を選ぶと、{char:44}が戦死する代わりに{char:74}が人間敵にトドメを刺せるようになります。",
                "Nếu cùng {char:74} xuất kích Màn 26A và chọn ở lại sau trận đấu, {char:44} sẽ trúng đòn phục kích tử trận vĩnh viễn, giải phóng lời thề không giết người của {char:74}.",
            ),
            "MB1_MB70",
            0,
        ),
    ],
    13: [
        _fact(
            ("30,000G Tax Warning on Map 9!", "第9章での30,000G半分盗難トラップ", "Cảnh báo mất 50% ngân quỹ ở Màn 9!"),
            (
                "Hold less than 30,000G before finishing Map 9 if recruiting {char:13}, or he pockets half of your gold on the spot! His unique Transform command also lets him copy any ally’s sprite and class temporarily.",
                "第9章で所持金30,000G以上のまま仲間にすると半分持っていかれる仕掛けあり。「へんしん」で一時的に仲間のクラスへ化けることも可能です。",
                "Nhớ tiêu bớt dưới 30.000G trước khi thu phục {char:13} ở Màn 9 kẻo bị anh chàng lấy nửa số tiền! Kỹ năng Transform cho phép hóa trang thành đồng minh khác.",
            ),
        ),
        _fact(
            ("Hidden Map 9 {item:138} Pickup (22, 13)", "第9章 隠された{item:138}の拾得イベント", "Nhặt {item:138} ẩn tại ô (22, 13) Màn 9"),
            (
                "Moving {char:13} two tiles east of his Map 9 starting tile to (22, 13) uncovers a hidden {item:138}, letting you enter the northwest (4, 2) Secret Shop.",
                "第9章開始位置から2マス東の座標(22, 13)へ移動させると隠しアイテムの{item:138}を拾うことができ、北西(4, 2)の秘密の店に入店可能になります。",
                "Di chuyển {char:13} sang phải 2 ô tới tọa độ (22, 13) ở Màn 9 sẽ nhặt được {item:138} ẩn để mở khóa Cửa hàng Bí mật tại (4, 2).",
            ),
        ),
        _fact(
            ("Sophian Condor Squad Holds Fire on Map 25", "第25章 ソフィアコンドル隊がナーカスを攻撃しない", "Đội Kỵ sĩ Rồng Sophia không tấn công Narcus ở Màn 25"),
            (
                "On Map 25, all five Wyvern Knights of the Sophian Condor Squad — {char:170}, {char:171}, {char:172}, {char:173}, and {char:174} — refuse to initiate attacks against {char:13}.",
                "第25章に登場するソフィアコンドル隊の竜騎士5名（{char:170}・{char:171}・{char:172}・{char:173}・{char:174}）は全員{char:13}に対して攻撃を仕掛けてきません。",
                "Ở Màn 25, cả năm Kỵ sĩ Rồng thuộc Đội Condor Sophia ({char:170}, {char:171}, {char:172}, {char:173} và {char:174}) đều từ chối chủ động tấn công {char:13}.",
            ),
            category="interaction",
        ),
    ],
    122: [
        _fact(
            ("Hosts the First Verje Army Pick", "第1回・ヴェルジェ志願兵選択の仲介者", "Người chủ trì màn chọn tướng Verje đầu tiên"),
            (
                "After welcoming {char:1} and {char:5} to Verje following Map 1, {char:122} grants you one pick from four loyal recruits: {char:16}, {char:39}, {char:43}, or {char:44}.",
                "第1章後、{char:1}と{char:5}をヴェルジェへ迎え入れ、{char:16}・{char:39}・{char:43}・{char:44}の4人から1名を選ぶ最初の分岐を提供します。",
                "Sau Màn 1, {char:122} đón {char:1} và {char:5} về Verje rồi mời chọn 1 trong 4 tướng tiếp viện đầu tiên: {char:16}, {char:39}, {char:43}, hoặc {char:44}.",
            ),
        ),
    ],
    28: [
        _fact(
            ("Fort Balt’s {item:191} House with Martha", "第18章バルト要塞・マーサの民家で{item:191}", "Nhà của Martha tặng {item:191} ở Pháo đài Balt"),
            (
                "Visiting {char:1012} at Map 18 house (12, 12) with {char:28} rewards a precious {item:191} (Re-Move) after a candid scolding.",
                "第18章の民家(12, 12)を{char:28}で訪ねると、{char:1012}からの小言のあとに貴重な{item:191}を授かります。",
                "Đưa {char:28} ghé nhà {char:1012} tại (12, 12) Màn 18 sẽ nhận sách kỹ năng quý {item:191}.",
            ),
            "MB1_MB17",
            6,
        ),
        _fact(
            ("Map 10 Clash vs Ernst & Pavlov / Map 34 Recruiting Hagar", "第10章エルンスト・パブロフ戦＆第34章ハガー説得", "Đấu Ernst & Pavlov Màn 10 / Thu phục Hagar Màn 34"),
            (
                "On Map 10, {char:28} has special battle exchanges with old comrade {char:143} and vile {char:144} (after sneaking off to free {char:23}). On Map 34, talking mid-battle with {char:77} persuades his veteran friend to defect.",
                "第10章では旧友{char:143}や{char:144}との専用戦闘会話があり、第34章の総力戦では戦場にいる{char:77}へ直接話しかけて仲間に引き込めます。",
                "Ở Màn 10, {char:28} có thoại đụng độ riêng với chiến hữu cũ {char:143} và tên {char:144}; sang Màn 34, việc nói chuyện giữa trận với {char:77} sẽ thuyết phục bạn cũ đổi phe.",
            ),
            "MB1_MB9",
            3,
            category="interaction",
        ),
    ],
    1012: [
        _fact(
            ("Fort Balt’s {item:191} Housekeeper", "バルトの民家で{item:191}を託す女性", "Chủ nhân ngôi nhà tặng {item:191} ở Balt"),
            (
                "Gives {char:28} a piece of her mind when he turns up at her Map 18 house (12, 12), yet still hands over the prized {item:191} (Re-Move) for his troop.",
                "第18章(12, 12)の民家へ{char:28}が顔を出した際、皮肉を言いつつも貴重な{item:191}を託してくれます。",
                "Ghé thăm nhà {char:1012} tại (12, 12) Màn 18 bằng {char:28} sẽ được nghe màn trách móc thẳng thắn trước khi nhận sách kỹ năng {item:191}.",
            ),
            "MB1_MB17",
            6,
        ),
    ],
    22: [
        _fact(
            ("Older Sister of Fire Prodigy Rishel", "炎の天才魔道士リシェルの姉", "Chị gái của thiên tài Hỏa pháp sư Rishel"),
            (
                "Braves exile across Granada and Welt to watch over her hotheaded younger brother {char:35} and track news of their missing friend Maeve ({char:10}).",
                "やんちゃな弟{char:35}や幼馴染メーヴ（{char:10}）を案じながら、リュナン軍の主戦魔道士として戦線を支えます。",
                "Là người chị điềm đạm luôn dõi theo em trai nóng nảy {char:35} và cùng đi tìm tin tức công chúa Maeve ({char:10}).",
            ),
        ),
        _fact(
            ("Receives Exclusive {item:99} from {char:35}", "弟{char:35}から専用光魔法{item:99}を継承", "Nhận phép ánh sáng độc quyền {item:99} từ {char:35}"),
            (
                "Keeping both {char:22} and {char:35} in {char:1}’s party before reaching Rimne (after Split 3) triggers an interlude scene where {char:35} gifts {char:22} her exclusive map-wide {item:99} tome.",
                "第3回編成以降、リムネー到着前に{char:1}軍へ{char:22}と{char:35}を一緒に編入しておくと、イベントで専用全体攻撃光魔法{item:99}を贈られます。",
                "Đưa cả {char:22} lẫn {char:35} theo đạo quân {char:1} trước khi tới Rimne sau Đợt chia quân 3 sẽ mở cảnh {char:35} tặng chị mình quyển phép {item:99} đánh toàn bản đồ.",
            ),
            "MG1_GEVMSG24",
            207,
        ),
    ],
    35: [
        _fact(
            ("Younger Brother of Meriel & {item:95} Owner", "メリエルの弟・専用魔法{item:95}", "Em trai của Meriel & Chủ nhân phép {item:95}"),
            (
                "A proud Salian noble saved by {char:37} and {char:13} in Map 23; {char:35} wields the exclusive {item:95} tome (grants massive +Def!) alongside his sister {char:22}.",
                "第23章で{char:37}や{char:13}に救出され、姉{char:22}と合流。守備大幅上昇の専用魔法{item:95}を操ります。",
                "Sau khi được {char:37} và {char:13} giải cứu ở Màn 23, {char:35} đoàn tụ với chị gái {char:22} cùng quyển phép {item:95} tăng thủ cực mạnh.",
            ),
        ),
        _fact(
            ("Gifts {item:99} to Sister {char:22}", "姉{char:22}へ光魔法{item:99}を手渡すイベント", "Tặng phép ánh sáng {item:99} cho chị {char:22}"),
            (
                "When placed in {char:1}’s brigade alongside {char:22} before the Rimne Water Shrine approach, {char:35} hands over the unique light tome {item:99} exclusively for {char:22}.",
                "リムネーの水の神殿に向かう途中で{char:22}と同じ{char:1}隊にいると、{char:35}から姉への贈り物として固有魔法{item:99}を渡す会話が発生します。",
                "Khi đi chung đội {char:1} với {char:22} trước lúc tiến vào Thần điện Nước Rimne, {char:35} sẽ trao tặng chị gái quyển phép độc quyền {item:99}.",
            ),
            "MG1_GEVMSG24",
            207,
        ),
        _fact(
            ("Refuses to Attack & Always Misses Bud on Map 23", "第23章 バドに対して攻撃せず必ず外れる", "Không tấn công & luôn đánh hụt Bud ở Màn 23"),
            (
                "When temporarily on opposite sides during Map 23, {char:35} refuses to initiate attacks AND automatically misses (0% hit) against {char:32}, letting {char:32} approach and recruit him cleanly.",
                "第23章で未加入の{char:35}は{char:32}に対して攻撃を仕掛けず、戦闘になっても必ず命中0%で外れるため安全に話しかけて加入させられます。",
                "Khi còn chưa gia nhập ở Màn 23, {char:35} từ chối chủ động tấn công và luôn đánh trượt (0% chính xác) trước {char:32}, giúp cô an toàn tiếp cận chiêu mộ anh.",
            ),
            "MB1_MB122",
            7,
            category="interaction",
        ),
    ],
    85: [
        _fact(
            ("Devoted Brother Seeking Sister Renee", "姉レネを捜し続けるブラードの剣士", "Người em trai tìm chị Renee suốt hành trình"),
            (
                "Crosses seas with {char:37} solely to rescue his abducted sister {char:30} — finally reuniting after freeing Granada on Map 29.",
                "さらわれた姉{char:30}を救い出すためだけに{char:37}の船へ乗り込み、第29章のグラナダ奪還でついに再会を果たします。",
                "Lên tàu cùng {char:37} với tâm nguyện duy nhất là cứu chị gái {char:30}, cuối cùng đoàn tụ sau trận giải phóng Granada ở Màn 29.",
            ),
            "MB1_MB146",
            3,
        ),
        _fact(
            ("Map 29 Battlefield Reunion & Recruiting Renee", "第29章 戦場でのレネとの再会・説得", "Hội ngộ & Chiêu mộ chị gái Renee giữa trận Màn 29"),
            (
                "Speaking with {char:30} mid-battle in Granada (Map 29) brings her immediately back to the Liberation Army — while Imperial guards hold fire against her.",
                "第29章の戦場で姉{char:30}に話しかけることで、感動的な再会とともにそのまま彼女を自軍へ迎え入れられます。",
                "Nói chuyện với {char:30} ngay trên chiến trường Granada (Màn 29) sẽ lập tức đưa cô gia nhập đội hình khi lính Đế quốc đều kiêng dè không dám đánh cô.",
            ),
            "MB1_MB145",
            3,
            category="interaction",
        ),
    ],
    30: [
        _fact(
            ("Younger Sister Lyria & Brother Attrom", "妹リリアと弟アトロムの姉", "Chị gái của Lyria và Attrom"),
            (
                "Protects villagers along Leda alongside younger sister {char:75}, tearing up joyfully when reunited with brother {char:85} after Map 29.",
                "妹{char:75}と共に人々のために祈り続け、第29章後に弟{char:85}との感動的な再会を遂げます。",
                "Cầu nguyện và bảo vệ dân làng bên em gái {char:75}, rồi vỡ òa khi gặp lại em trai {char:85} sau Màn 29.",
            ),
            "MB1_MB146",
            3,
        ),
        _fact(
            ("Map 29 Imperial Ceasefire (Xyon & Pike Hold Fire)", "第29章 帝国軍がレネを攻撃しない特別仕様", "Lệnh kiêng dè của Đế quốc ở Màn 29 (Xyon & Pike không tấn công)"),
            (
                "On Map 29 in Granada, Imperial commanders {char:133}, {char:148}, and their soldiers refuse to attack {char:30}, letting {char:85} reunite with her safely before recruiting her.",
                "第29章グラナダでは{char:133}や{char:148}をはじめ帝国兵が{char:30}を一切攻撃しないため、{char:85}で安全に合流・説得できます。",
                "Tại Granada Màn 29, các tướng Đế quốc gồm {char:133}, {char:148} và quân lính đều từ chối tấn công {char:30}, tạo điều kiện để {char:85} an toàn tiếp cận chiêu mộ chị gái.",
            ),
            "MB1_MB145",
            5,
            category="interaction",
        ),
    ],
    20: [
        _fact(
            ("Fire Dragon Maiden Sheltered by Pirates", "炎の竜の巫女・ホームズ隊の家族", "Thánh nữ Hỏa Long của hải đoàn Holmes"),
            (
                "Watched over like family by {char:37}, {char:29}, and {char:53}, {char:20} holds the Fire Dragon’s seal — and if she uses her {item:145} recklessly early on, dragons burn through enemies in Map 8!",
                "{char:37}・{char:29}・{char:53}らに見守られて育った炎の巫女。第8章で危険を顧みず{item:145}に祈る象徴的な場面を持ちます。",
                "Được {char:37}, {char:29} và {char:53} chở che như người nhà, {char:20} mang ấn ký Hỏa Long thức tỉnh qua chiếc {item:145} vào thời khắc sinh tử ở Màn 8.",
            ),
        ),
        _fact(
            ("True Identity: Princess Maria of Salia", "真の正体はサリア王女マリア", "Thân thế thật: Công chúa Maria xứ Salia"),
            (
                "{char:20} is actually Princess Maria, daughter of King {char:89} and Queen {char:266} and niece of {char:25}. Fifteen years before the war, General {char:88} defied {char:155}’s execution order, gave her the {item:145}, and entrusted her to {char:1004}, who raised her as 'Katri' before {char:37} freed her parents in Map 23.",
                "真の正体は{char:89}王と{char:266}王妃の実娘（{char:25}の姪）であるサリア王女マリア。15年前に{char:155}の暗殺命令に背いた{char:88}が{item:145}と共に救い出し、{char:1004}に「カトリ」として託された後、第23章で{char:37}と共に牢の両親と再会しました。",
                "{char:20} thực chất là Công chúa Maria, con gái ruột của Vua {char:89} và Hoàng hậu {char:266}, đồng thời là cháu gái của {char:25}. Mười lăm năm trước, Tướng {char:88} trái lệnh xử tử của {char:155}, mang theo {item:145} gửi gắm cô cho {char:1004} nuôi dưỡng dưới tên 'Katri', rồi đoàn tụ cha mẹ ở Màn 23 cùng {char:37}.",
            ),
            "MB1_MB122",
            3,
        ),
        _fact(
            ("{item:145} & Transforming into Fire Dragon Neuron", "{item:145}と炎の竜ニューロンへの竜化", "{item:145} & Hóa thân thành Hỏa Long Neuron"),
            (
                "Bound by blood to Fire Dragon {char:253} and entrusted by {char:88} with Yutona’s {item:145}; using the bracelet transforms {char:20} into {char:253} to incinerate foes (as in Map 8), until Claris reveals in Map 23 that Yutona forged the Rings so shamans could control their dragons—and {char:20} entrusts it to {char:37} to awaken {item:29}.",
                "ユトナが巫女に守護竜を操らせるために鍛えた{item:145}を{char:88}から託されており、第8章などで祈りを捧げると炎の守護竜{char:253}へと変身します。第23章でクラリスから真実を知らされた後、{item:29}を覚醒させるため腕輪を{char:37}へ託しました。",
                "Mang {item:145} do Yutona rèn (được {char:88} trao từ thuở nhỏ) để chế ngự sức mạnh của Hỏa Long {char:253}. Khi cầu nguyện bên chiếc nhẫn trong cơn nguy cấp (như ở Màn 8), {char:20} hóa thân thành {char:253} thiêu rụi kẻ địch, rồi sau đó trao Nhẫn cho {char:37} thức tỉnh {item:29}.",
            ),
            "MB1_MB132",
            2,
        ),
        _fact(
            ("Map 22 Battlefield Reunion & Recruiting Zachariah", "第22章 ザカリアとの再会・説得イベント", "Hội ngộ & Thu phục Tướng quân Zachariah ở Màn 22"),
            (
                "Do not defeat General {char:88} on Map 22 — move {char:20} into range to speak with her childhood protector mid-battle, triggering his defection to Holmes’s army.",
                "第22章の敵将{char:88}は倒さずに{char:20}で話しかけることで、15年前の真実が語られ味方へ寝返ります。",
                "Đừng hạ gục Tướng {char:88} ở Màn 22 — hãy đưa {char:20} tới bắt chuyện giữa trận để hé lộ bí mật 15 năm trước và chiêu mộ ông.",
            ),
            "MB1_MB141",
            2,
            category="interaction",
        ),
    ],
    47: [
        _fact(
            ("Cut 3rd Protagonist in MG1_GMCHAP01", "幻の第3主人公・セネト編の名残", "Nhân vật chính tuyến thứ 3 bị cắt trong ROM"),
            (
                "Banner strings inside MG1_GMCHAP01 reveal {char:47} and {char:49} once had a 5-chapter playable campaign of their own before arriving fully promoted with {char:83} in Map 40.",
                "ROM内の章見出しデータ（MG1_GMCHAP01）には、最終章で{char:83}・{char:49}と共に現れる{char:47}専用の「セネト編」構想が残っています。",
                "Dữ liệu chương còn sót trong MG1_GMCHAP01 cho thấy {char:47} và {char:49} từng có 5 chương truyện riêng trước khi nhập hội cùng {char:83} ở Màn 40.",
            ),
            "MG1_GMCHAP01",
            31,
        ),
        _fact(
            ("Son of Prince Arless & Raised by Katrina in Erial", "アレス皇太子の遺児・カトリーナに育てられた過去", "Con trai Thái tử Arless & Được Katrina nuôi lớn tại Erial"),
            (
                "Son of Canaan’s late Crown Prince Arless and Lady Selene (nephew of {char:79} and {char:63}, cousin to {char:21} and {char:7}); after {char:162} murdered Selene, he and {char:48} were spirited away to Erial and raised by {char:127} and {char:81}.",
                "亡きカナン皇太子アレスとセレーネ妃の遺児（{char:79}・{char:63}の甥、{char:21}・{char:7}の従兄弟）。{char:162}の襲撃から乳母に託され、イリアルの{char:127}と{char:81}のもとで{char:48}と共に育てられました。",
                "Con trai của cố Thái tử Arless và Phu nhân Selene (cháu ruột của {char:79} và {char:63}, anh em họ với {char:21} và {char:7}); sau vụ ám sát do {char:162} cầm đầu, cậu và {char:48} được đưa sang Erial nhờ {char:127} và {char:81} nuôi lớn.",
            ),
            "MG1_GEVMSG16",
            65596,
        ),
        _fact(
            ("Shattering Gerxel’s Barrier (4 Sacred Swords)", "4聖剣によるガーゼルの結界破壊", "Phá kết giới Gerxel bằng 4 Thánh kiếm"),
            (
                "In Map 40, positioning {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}), and {char:49} ({item:30}) on the four cardinal tiles adjacent to {char:255} shatters {char:255}’s invincible dark barrier.",
                "第40章では{char:1}（{item:27}）・{char:37}（{item:29}）・{char:47}（{item:28}）・{char:49}（{item:30}）で{char:255}の四方を囲むことで無敵の結界を解除できます。",
                "Ở Màn 40, xếp {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}) và {char:49} ({item:30}) đứng vào 4 ô kề quanh {char:255} để phá tan kết giới bất tử.",
            ),
            category="interaction",
        ),
    ],
    49: [
        _fact(
            ("Earth Maiden & Co-Star of Sennet’s Tale", "地の竜の巫女・幻のセネト編ヒロイン", "Thánh nữ Địa Long bên cạnh Sennet"),
            (
                "Protected since infancy by sage {char:83} alongside {char:47}, joining at the climax with her Sacred Sword {item:30} to seal {char:255}.",
                "大賢者{char:83}の庇護のもと{char:47}と共に成長し、最終決戦では{item:30}を携えて{char:255}に立ち向かいます。",
                "Lớn lên dưới sự bảo bọc của hiền triết {char:83} cùng {char:47}, tham gia trận cuối cùng với thanh Thánh kiếm {item:30}.",
            ),
        ),
        _fact(
            ("Ancestral Link to Guenchaos’s Wife Tita", "グエンカオスの妻ティータとの血縁", "Mối liên hệ huyết thống với Tita — vợ của Guenchaos"),
            (
                "When confronting {char:139} in Map 40, {char:49} reveals that a portrait her grandmother saved during Leda Castle’s fall depicted her grandmother’s younger sister Tita alongside her husband—the young Earth Shrine priest who became {char:139}.",
                "最終章で{char:139}と対峙した際、幼い頃に祖母が見せた「レダ城炎上時に持ち出した絵」には祖母の妹ティータと、その夫であった若き日の{char:139}が描かれていたと明かします。",
                "Khi đối mặt {char:139} ở Màn 40, {char:49} kể lại bức chân dung bà ngoại cô giữ từ ngày thành Leda sụp đổ vẽ em gái bà là Tita bên cạnh người chồng—chính là vị tu sĩ Đền Đất trẻ tuổi sau này thành {char:139}.",
            ),
            "MB1_MB58",
            0,
        ),
        _fact(
            ("Earth Maiden Bound to Kranion & {item:146}", "大地の巫女・魔竜クラニオンと{item:146}", "Thánh nữ Đất, Ma Long Kranion & {item:146}"),
            (
                "Descendant of Leda’s royal line bound to Earth Dragon {char:254} and the {item:146}. Unlike her great-aunt Princess Tita ({char:139}’s wife, whom King Grauss forced into becoming {char:254} 40 years earlier), {char:49} never transforms into {char:254} and instead wields {item:30} in Map 40.",
                "レダ王家に連なる大地の巫女であり、{item:146}と守護竜{char:254}の宿命を受け継ぐ存在。40年前にグラウス王によって{char:254}へ強制竜化された大叔母ティータ（{char:139}の妻）とは異なり、{char:49}自身は竜化せず最終決戦で{item:30}を振るいます。",
                "Hậu duệ hoàng tộc Leda mang sứ mệnh Thánh nữ Đất gắn với {item:146} và Địa Long {char:254}. Khác với bà cố họ Công chúa Tita (vợ của {char:139}, bị Vua Grauss ép hóa thành {char:254} 40 năm trước), bản thân {char:49} chưa bao giờ hóa rồng mà cầm {item:30} chiến đấu ở Màn 40.",
            ),
            "MG1_GEVMSG63",
            65708,
        ),
        _fact(
            ("Shattering Gerxel’s Barrier & Showdown vs Guenchaos", "ガーゼルの結界破壊＆グエンカオスとの決戦会話", "Phá kết giới Gerxel & Đối đầu Guenchaos ở Màn 40"),
            (
                "On Map 40, positioning {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}), and {char:49} ({item:30}) on the 4 tiles surrounding {char:255} breaks his barrier; {char:49} also shares a dramatic combat showdown with {char:139} alongside {char:129}.",
                "第40章では{char:1}・{char:37}・{char:47}と共に4聖剣で{char:255}を囲み結界を破る要となり、さらに{char:129}から{item:30}を託されて{char:139}との専用戦闘会話が発生します。",
                "Ở Màn 40, cùng {char:1}, {char:37} và {char:47} bao vây 4 phía {char:255} để phá kết giới; ngoài ra {char:49} còn nhận {item:30} từ {char:129} và kích hoạt đối thoại quyết chiến với {char:139}.",
            ),
            "MB1_MB58",
            3,
            category="interaction",
        ),
    ],
    63: [
        _fact(
            ("One of the Three Stars of Canaan", "カナンの三ツ星の一人・ジュリアス", "Một trong Tam Tinh xứ Canaan"),
            (
                "Youngest son of Emperor {char:179}, brother to {char:79} and Arless, and uncle to {char:47}, making a tragic stand at Reeve Palace in Map 35 while entrusting Canaan to {char:79} and {char:47}.",
                "{char:179}帝の末子であり{char:79}やアレスの弟、{char:47}の叔父。第35章リーヴェ王宮で誇りある最期を選び、カナンを{char:79}と{char:47}に託します。",
                "Hoàng tử út của Hoàng đế {char:179} (em của {char:79} và Arless, chú của {char:47}), tử chiến kiêu hãnh ở Màn 35 tại Hoàng cung Reeve và gửi gắm Canaan lại cho {char:79} cùng {char:47}.",
            ),
        ),
        _fact(
            ("Map 35 Duel vs Runan at Reeve Royal Palace", "第35章 リーヴェ王宮でのリュナンとの決闘", "Trận đấu tay đôi với Runan tại Hoàng cung Reeve Màn 35"),
            (
                "When {char:1} engages Prince {char:63} at Reeve Royal Palace in Map 35, the two commanders exchange solemn battle quotes before {char:63} makes his final stand.",
                "第35章リーヴェ王宮で{char:1}と対峙すると、互いに国の命運を背負った将として専用の戦闘会話が発生します。",
                "Khi {char:1} giao chiến với Hoàng tử {char:63} ở Hoàng cung Reeve (Màn 35), hai vị tướng nổ ra màn đối thoại trang nghiêm trước giờ tử chiến.",
            ),
            "MB1_MB47",
            65545,
            category="interaction",
        ),
    ],
    147: [
        _fact(
            ("Canaan’s Shield & Comrade of Prince Barker", "カナンの盾・バルカ王子の忠友", "Lá chắn của Canaan & Bằng hữu của Hoàng tử Barker"),
            (
                "Uncle of {char:76} and devoted comrade of Prince {char:79} under Emperor {char:179}; defends Fort Balt in Map 18 as the Shield of Canaan out of soldierly honor.",
                "{char:76}の叔父にあたり{char:79}王子の頼れる同志として{char:179}帝に仕えた名将。第18章バルト要塞で「カナンの盾」として堂々たる防衛戦を展開します。",
                "Chú của {char:76} và chiến hữu thân tín của Hoàng tử {char:79} dưới trướng Hoàng đế {char:179}; trấn giữ Pháo đài Balt ở Màn 18 vì danh dự quân nhân.",
            ),
        ),
    ],
    129: [
        _fact(
            ("Prince of Mahl & Protector of Tia", "マール王国王子とティーエの同盟", "Hoàng tử Mahl & Đồng minh của Công chúa Tia"),
            (
                "Liberated Mahl with {char:1008} before marching alongside Princess {char:49} and Prince {char:47} across Maps 21, 38, and Endgame against {char:139}.",
                "{char:1008}らと共にマール王国を解放したのち、{char:49}や{char:47}と協力して第21章・第38章・最終章まで{char:139}と戦い抜きました。",
                "Giải phóng Vương quốc Mahl cùng {char:1008} trước khi sát cánh cùng Công chúa {char:49} và Hoàng tử {char:47} suốt các Màn 21, 38 và 40 chống lại {char:139}.",
            ),
        ),
        _fact(
            ("Map 40 Defending Tia Against Guenchaos", "第40章 ティーエを庇いグエンカオスへ挑む決戦", "Xông pha bảo vệ Tia trước Guenchaos ở Màn 40"),
            (
                "In Map 40, {char:129} rushes forward to shield {char:49} from {char:139}’s wrath, passing {item:30} back to her in an intense scripted battle exchange.",
                "第40章で{char:49}を守るため単身{char:139}へ挑みかかり、{item:30}を彼女へ託す専用の戦闘シーンが発生します。",
                "Ở Màn 40, {char:129} lao lên che chắn cho {char:49} trước {char:139} và trao lại thanh {item:30} cho cô trong cảnh giao chiến kịch tính.",
            ),
            "MB1_MB58",
            1,
            category="interaction",
        ),
    ],
    89: [
        _fact(
            ("Father of Katri (Princess Maria)", "カトリ（マリア王女）の実父・ダグネル王", "Cha ruột của Katri (Công chúa Maria)"),
            (
                "Rightful King of Salia and husband of Queen {char:266}; imprisoned for 15 years beneath Castle Salia after {char:155}’s coup, kept alive only by General {char:88} until {char:37} and {char:20} rescued them in Map 23.",
                "サリア王国の正当な国王にして{char:266}王妃の夫。{char:155}の簒奪後15年間地下牢に幽閉されていましたが、{char:88}の密かな支援で生き延び、第23章で{char:37}と実娘{char:20}に救出されました。",
                "Quốc vương hợp pháp của Salia và chồng của Hoàng hậu {char:266}; bị giam cầm suốt 15 năm dưới ngục thành Salia sau cuộc đảo chính của {char:155}, nhờ {char:88} lén tiếp tế mà sống sót tới khi được {char:37} và {char:20} giải cứu ở Màn 23.",
            ),
            "MB1_MB122",
            3,
        ),
    ],
    266: [
        _fact(
            ("Mother of Katri & Sister of Lionheart", "カトリ（マリア王女）の母・ライオンハートの姉", "Mẹ ruột của Katri & Chị gái Lionheart"),
            (
                "Queen Maria of Salia, wife of King {char:89} and sister of {char:25}; survived 15 years of imprisonment thanks to {char:88} and immediately recognized her daughter {char:20} upon their Map 23 reunion.",
                "{char:89}王の妃であり{char:25}の姉妹。{char:88}に支えられて15年の幽閉を耐え抜き、第23章の地下牢で成長した愛娘{char:20}（マリア）を一目で見抜きました。",
                "Hoàng hậu Maria xứ Salia, vợ Vua {char:89} và là chị em ruột với {char:25}; sống sót qua 15 năm lao ngục nhờ {char:88} và nhận ra ngay con gái {char:20} trong cuộc đoàn tụ ở Màn 23.",
            ),
            "MG1_GEVMSG59",
            163,
        ),
    ],
    88: [
        _fact(
            ("Savior of Infant Princess Maria (Katri)", "幼きマリア王女（カトリ）を救った忠将", "Ân nhân cứu Công chúa Maria (Katri) thuở sơ sinh"),
            (
                "Fifteen years before the story, {char:88} defied King’s brother {char:155}’s order to kill newborn {char:20}, stole the {item:145}, and entrusted her to priest {char:1004} while secretly keeping {char:89} and {char:266} alive in Castle Salia’s dungeons.",
                "15年前、赤子の{char:20}を殺せという{char:155}の命に背いて{item:145}ごと彼女を逃がし、{char:1004}に託した張本人。幽閉された{char:89}夫妻の命も15年間密かに守り続けました。",
                "Mười lăm năm trước, {char:88} cãi lệnh sát hại bé {char:20} của {char:155}, mang theo {item:145} gửi cô cho {char:1004}, đồng thời âm thầm tiếp tế giữ mạng cho vợ chồng Vua {char:89} và {char:266} suốt 15 năm.",
            ),
            "MB1_MB121",
            2,
        ),
        _fact(
            ("Map 22 Mercy & Reunion with Katri", "第22章 カトリとの再会・投降イベント", "Hội ngộ & Chiêu mộ cùng Katri ở Màn 22"),
            (
                "Appears as the boss defending Salia in Map 22, but holds back if confronted by {char:20} — talking to him mid-battle reveals he saved her as an infant and turns him to Holmes’s side.",
                "第22章の敵将として登場しますが倒さずに{char:20}で近づいて会話すると、15年前に彼女を救った過去が明かされ自軍に加入します。",
                "Là tướng trấn thủ Màn 22 nhưng tuyệt đối không nên hạ gục: cho {char:20} tiến lại bắt chuyện sẽ hé lộ việc ông cứu cô năm xưa và đưa ông về phe Holmes.",
            ),
            "MB1_MB141",
            2,
            category="interaction",
        ),
    ],
    1004: [
        _fact(
            ("Foster Father of Katri", "カトリの育ての親・ロウ司祭", "Cha nuôi của Katri"),
            (
                "Received newborn Princess Maria from General {char:88} fifteen years prior, named her 'Katri', raised her at an isolated shrine, and declined {char:37}’s invitation to Salia so {char:20} could bond freely with {char:89} and {char:266}.",
                "15年前に{char:88}から託されたマリア王女に「カトリ」の名を授けて育て上げた養父。解放後は実の両親{char:89}・{char:266}との絆を優先させるため、{char:37}からのサリア同行を辞退しました。",
                "Người tiếp nhận Công chúa Maria sơ sinh từ tay Tướng {char:88} mười lăm năm trước, đặt tên là 'Katri' và nuôi dạy cô trong thánh đường; sau chiến thắng, ông từ chối lời mời của {char:37} để {char:20} trọn vẹn bên cha mẹ ruột {char:89} và {char:266}.",
            ),
            "MG1_GEVMSG58",
            157,
        ),
        _fact(
            ("Secret Identity: White Sage Morse in Disguise", "正体のヒント：モースの賢者が姿を変えていた", "Bí mật thân phận: Bạch Hiền triết Morse hóa thân"),
            (
                "In the original Japanese (and Vietnamese) script, when {char:37} visits Mahl Church in Interlude 40, {char:1004} has no memory of sailing to Granada — proving he remained safely at the church while White Sage Morse (reported absent by apprentice {char:261} and hinting \"visit the Tower and ask him yourself\" in Interlude 63) borrowed {char:1004}’s guise to guide {char:37} and protect {char:20}. Note: Aethin’s EN v1.04 fan patch instead rewrites this scene so an entity animates his corpse after an attack by {char:146}’s men.",
                "原作日本語版（およびベトナム語版）の幕間40では、{char:1004}はグラナダへ航海した記憶がなく「ずっとマール教会にいた」と語ります。このことから、旅先で{char:37}を導き{char:20}を見守り、第63話で「モースの塔を訪れて聞いてみよ」と示唆した「物知りなロウ司祭」の正体は、弟子{char:261}が不在を語っていた大賢者モースその人であることが窺えます（※英語ファンパッチv1.04では{char:146}一味に殺害された体を操る別存在として改変訳されています）。",
                "Trong bản gốc tiếng Nhật (và tiếng Việt) ở hoạt cảnh 40, {char:1004} hoàn toàn không nhớ từng ra khơi tới Granada mà khẳng định mình luôn ở giáo đường Mahl — hé lộ vị tăng lữ thông thái đồng hành dẫn dắt {char:37} và bảo hộ {char:20} (người mà đồ đệ {char:261} nói đang đi xa và chính ông gợi ý ở cảnh 63 \"hãy tới Tháp Morse mà hỏi\") thực chất là Bạch Hiền triết Morse hóa thân (bản dịch fan EN v1.04 lại viết lại thành thực thể nhập xác sau vụ tập kích của {char:146}).",
            ),
            "MG1_GEVMSG40",
            415,
        ),
        _fact(
            ("The Emiyu Lore Continuation with Runan & Holmes", "モースの語る「エミユ族」の真相は幕間36へ続く", "Mạch thoại nối tiếp về cổ tộc Emiyu ở hoạt cảnh 36"),
            (
                "What {char:37} learns after his \"one last thing\" prompt at the end of Interlude 40 is told directly to {char:1} in Interlude 36: there {char:37} recounts the 1,500-year history of the ancient near-immortal Emiyu race and {char:132} — explicitly naming White Sage Morse as the source who told him the secret in the original Japanese script.",
                "幕間40の最後で{char:37}が問いかけた先の話題は幕間36へと繋がっており、{char:37}は神々の祭壇の{char:132}と1500年前の古代種族「エミユ」の真実を{char:1}へ語ります（日本語原作ではその話の出所が「モースから聞いた話」と明言されています）。",
                "Câu chuyện dang dở cuối hoạt cảnh 40 được {char:37} kể tiếp cho {char:1} ở hoạt cảnh 36: tại đây {char:37} hé lộ lịch sử 1.500 năm của cổ tộc bất tử Emiyu cùng công chúa {char:132} — và trong nguyên tác tiếng Nhật, {char:37} nói thẳng người kể bí mật đó cho anh chính là Bạch Hiền triết Morse.",
            ),
            "MG1_GEVMSG36",
            369,
        ),
    ],
    25: [
        _fact(
            ("Brother of Queen Maria & Uncle of Katri", "マリア王妃の弟・カトリの伯父", "Em trai Hoàng hậu Maria & Cậu của Katri"),
            (
                "Brother-in-law of King {char:89} and maternal uncle of {char:20}; refuses to crown himself king over Salia and instead helps {char:37} topple {char:155} and restore his sister {char:266}’s royal house.",
                "{char:266}王妃の実弟にして{char:89}王の義弟、{char:20}の叔父にあたります。{char:37}にサリア王位への即位を打診されても固辞し、{char:155}打倒と王家再興に尽くしました。",
                "Em trai ruột của Hoàng hậu {char:266} và cậu ruột của {char:20}; ông từ chối lên ngôi thay thế mà dốc sức cùng {char:37} đánh đổ {char:155} để khôi phục vương triều Salia.",
            ),
            "MG1_GEVMSG59",
            163,
        ),
        _fact(
            ("Map 23 Vengeance Clash vs Ahab", "第23章 宿敵アハブへの15年越しの復讐戦", "Quyết đấu báo thù Ahab sau 15 năm ở Màn 23"),
            (
                "Deploying {char:25} to face usurper Viceroy {char:155} at Old Castle Salia in Map 23 triggers a fiery vengeance battle dialogue for 15 years of tyranny.",
                "第23章サリア古城で簒奪者{char:155}と{char:25}を交戦させると、15年越しの怒りが爆発する専用の戦闘会話が発生します。",
                "Ở Màn 23 tại Thành cổ Salia, cho {char:25} trực tiếp đối đầu tên phản thần {char:155} sẽ kích hoạt hội thoại đòi lại công lý suốt 15 năm.",
            ),
            "MB1_MB122",
            8,
            category="interaction",
        ),
    ],
    9: [
        _fact(
            ("Daughter of Yoda & Childhood Sister to Shigen", "ヨーダの実娘・シゲンと兄妹同然の幼馴染", "Con gái ruột của Yoda & Em gái thuở nhỏ của Shigen"),
            (
                "Biological daughter of Il Village Swordmaster {char:69}, who raised orphaned {char:38} beside her; {char:38} comforted {char:9} when mainland rumors terrified her as a child, forging a lifelong protective bond.",
                "イルの村の剣豪{char:69}の実娘であり、幼少期から共に育てられた{char:38}を兄のように慕っています。",
                "Con gái ruột của kiếm sư {char:69} tại làng Il, lớn lên bên anh nuôi {char:38} từ thuở ấu thơ và luôn được {char:38} chở che khỏi những lời đồn đại.",
            ),
            "MB1_MB147",
            1,
        ),
        _fact(
            ("Recruiting Vega (Map 4) & Confronting Lentzenheimer (Map 26B)", "第4章でのヴェガ説得＆第26章Bレンツェンハイマー戦", "Thu phục Vega (Màn 4) & Đấu Lentzenheimer (Màn 26B)"),
            (
                "Wait on Map 4 for {char:14} to spawn on Turn 2, then have {char:9} cross blades or speak with him to break his assassination contract with {char:175}—and later bring {char:9} to Castle Razelia on Map 26B for her score-settling duel against {char:175}.",
                "第4章で2ターン目に出現する刺客{char:14}と{char:9}が刃を交える（または会話する）ことで和解し自軍に加わります。第26章Bでも黒幕{char:175}との専用戦闘会話が発生します。",
                "Ở Màn 4 khi {char:14} xuất hiện ở Lượt 2, hãy cho {char:9} đối thoại hoặc giao chiến để hóa giải hợp đồng ám sát của {char:175}; sau đó tại Màn 26B, {char:9} cũng có thoại đụng độ riêng với {char:175}.",
            ),
            "MB1_MB25",
            0,
            category="interaction",
        ),
        _fact(
            ("Map 30 Astra Training Duel vs Father Yoda", "第30章 父ヨーダとの秘剣・流星修得決闘", "Tỷ thí cùng cha Yoda nhận tuyệt kỹ Astra ở Màn 30"),
            (
                "In Map 30 at Il Village, {char:9} crosses swords with her father {char:69} in a protected scripted duel until landing a hit to master Astra.",
                "第30章イルの村で父{char:69}と手合わせを行い、一撃を当てることで秘剣・流星を会得します（このイベント戦中は双方とも倒れません）。",
                "Tại làng Il Màn 30, {char:9} tỷ thí cùng cha {char:69} trong trận đấu được bảo vệ bất tử cho tới khi đánh trúng một đòn để lĩnh ngộ tuyệt kỹ Astra.",
            ),
            "MB1_MB124",
            3,
            category="interaction",
        ),
    ],
    14: [
        _fact(
            ("Kill Lentzenheimer for the Cursed Blade {item:22}", "レンツェンハイマー撃破で魔剣{item:22}入手", "Hạ Lentzenheimer nhận ma kiếm {item:22}"),
            (
                "If {char:14} confronts and defeats his treacherous former employer {char:175} in Map 26A/26B after learning {char:175} deceived him into hunting an innocent girl ({char:9}), {char:14} triggers a special pre-battle exchange and claims the Res-boosting cursed sword {item:22}.",
                "第26章A/Bラゼリア戦にて、かつて自分を欺いて無垢な{char:9}を狙わせた元雇い主{char:175}へ{char:14}で止めを刺すと、因縁の戦闘会話とともに専用級の魔剣{item:22}を入手できます。",
                "Ở Màn 26A/26B tại thành Razelia, nếu dùng {char:14} trực tiếp đối mặt và hạ gục chủ cũ gian xảo {char:175} (kẻ từng lừa anh đi ám sát {char:9}), hai bên sẽ nổ ra thoại riêng và {char:14} đoạt được ma kiếm {item:22}.",
            ),
            "MB1_MB70",
            6,
            category="interaction",
        ),
        _fact(
            ("Equal-Footing Scimitar Duel vs Shigen", "シゲンとのシミター対決イベント", "Trận đấu kiếm Scimitar tay đôi với Shigen"),
            (
                "In a special interlude duel witnessed by {char:87}, {char:14} and {char:38} both temporarily sheath {item:20} and {item:23} to clash purely on technique using identical Scimitars—neither can be killed during this scripted duel, revealing each other as the Reaper of Schram and the Runeblade of Zoa.",
                "{char:87}を証人として{char:38}と立ち会う決闘イベント。愛剣{item:20}と{item:23}を預け、同じシミターで純粋な剣技を競い合い、脚本上の決闘として決着前にお互いの素性を認め合います。",
                "Trong màn so tài đặc biệt có {char:87} làm chứng, cả {char:14} lẫn {char:38} cùng cất thanh {item:20} và {item:23} để đọ kiếm công bằng bằng Scimitar — cả hai đều bất tử trong trận đấu kịch bản này và nhận ra thân phận Tử thần Schram cùng Ma kiếm sĩ Zoa của nhau.",
            ),
            "MB1_MB136",
            5,
            category="interaction",
        ),
        _fact(
            ("The Reaper of Schram & Map 4 Contract with Julia", "シュラムの死神と第4章ジュリアとの契約破棄", "Tử thần Schram & Giao kèo Màn 4 với Julia"),
            (
                "Spawned on Turn 2 of Map 4 under {char:175}’s orders to assassinate {char:9}; instead of fighting blindly, letting {char:9} face or speak with him turns the feared Reaper of Schram into one of Runan’s strongest Swordmasters.",
                "第4章2ターン目に{char:9}暗殺の命を受けて登場しますが、{char:9}が対峙・会話することで潔く契約を破棄し、リュナン軍屈指の剣士として加勢します。",
                "Xuất hiện ở Lượt 2 Màn 4 theo lệnh {char:175} ám sát {char:9}; khi chạm trán {char:9}, sát thủ mang danh Tử thần Schram lập tức hủy bỏ khế ước và gia nhập quân Runan.",
            ),
            "MB1_MB25",
            0,
            category="interaction",
        ),
        _fact(
            ("Old-Acquaintance Clash vs Yoda", "剣聖ヨーダとの因縁の戦闘会話", "Chạm trán cố nhân cùng Kiếm thánh Yoda"),
            (
                "Engaging master swordsman {char:69} in combat triggers a knowing pre-battle dialogue between the Reaper of Schram and the Runeblade.",
                "大剣豪{char:69}と戦場で対峙すると、かつての顔見知り同士による緊張感ある戦闘会話が発生します。",
                "Khi đụng độ Kiếm thánh {char:69} trên chiến trường, cả hai kích hoạt màn thoại đối đầu đầy duyên nợ giữa Tử thần Schram và bậc thầy kiếm thuật.",
            ),
            "MB1_MB31",
            65545,
            category="interaction",
        ),
    ],
    175: [
        _fact(
            ("Deceiving Vega & Dropping {item:22} in Map 26A/26B", "ヴェガへの背信と魔剣{item:22}ドロップイベント", "Âm mưu lừa Vega & Rơi ma kiếm {item:22} ở Màn 26"),
            (
                "Having tricked {char:14} into hunting {char:9} back on Map 4, {char:175} panics when {char:14} or {char:9} corners him in Castle Razelia. Both trigger special combat lines, and defeating {char:175} with {char:14} grants {item:22} outright in Map 26A/26B.",
                "第4章で{char:14}を騙して{char:9}を狙わせた張本人。第26章ラゼリア戦で{char:14}や{char:9}をぶつけると専用イベントが発生し、{char:14}で撃破することで魔剣{item:22}を入手できます。",
                "Từng lừa {char:14} đi ám sát {char:9} ở Màn 4, {char:175} hoảng loạn khi giáp mặt {char:14} hoặc {char:9} tại thành Razelia Màn 26A/26B. Dùng {char:14} tiêu diệt {char:175} sẽ đoạt được ma kiếm {item:22}.",
            ),
            "MB1_MB70",
            6,
            category="interaction",
        ),
    ],
    87: [
        _fact(
            ("Witness to Shigen vs Vega’s Scimitar Duel", "シゲン対ヴェガの決闘の立会人", "Nhân chứng trận đấu Scimitar giữa Shigen và Vega"),
            (
                "Chosen by {char:38} as witness to ensure nobody interferes during his equal-weapon Scimitar duel with {char:14}; she intervenes right as the fierce exchange threatens to become fatal.",
                "{char:38}から「男同士の戦いの証人」を任され、愛剣を封じてシミターで激突する{char:38}と{char:14}の真剣勝負を間近で見届け、相討ち寸前で二人を止めに入ります。",
                "Được {char:38} tin cậy chọn làm chứng nhân cho cuộc so tài kiếm Scimitar tay đôi với {char:14}; chính cô ra mặt ngăn cả hai trước khi trận đấu hóa sinh tử.",
            ),
            "MB1_MB136",
            6,
        ),
        _fact(
            ("Morse Tower 6F {item:171} Cloning Quirk", "モースの塔6Fの{item:171}蘇生コピー現象", "Mẹo nhân bản đồ tại Tầng 6 Tháp Morse với {item:171}"),
            (
                "Placing {char:87}, {char:38}, and {char:14} in {char:37}’s brigade at Split 1 and letting {char:87} fall in battle after their Granada sword duel lets Morse Tower 6F’s {item:171} revive her while retaining a copy of her equipped inventory.",
                "第1回編成で{char:87}・{char:38}・{char:14}を{char:37}軍に入れ、グラナダの決闘イベント後に戦死させた{char:87}をモースの塔6Fの{item:171}で蘇生すると所持品複製バグが発生する裏技で知られます。",
                "Xếp {char:87}, {char:38} và {char:14} vào quân {char:37} ở Đợt chia quân 1 và để {char:87} tử trận sau sự kiện đấu kiếm, sau đó hồi sinh bằng {item:171} ở Tầng 6 Tháp Morse sẽ nhân bản nguyên vẹn hành trang của cô.",
            ),
        ),
    ],
    162: [
        _fact(
            ("Biological Mother of Shigen & Assassin of Lady Selene", "シゲンの実母・セレーネ妃襲撃の実行犯", "Mẹ ruột của Shigen & Kẻ sát hại Phu nhân Selene"),
            (
                "Consort who killed Arless’s wife Selene while trying to abduct newborn {char:48}, and abandoned her own son {char:38} (whom she called 'Teo') on Il Island after murdering her husband before {char:69} raised him.",
                "かつて幼い{char:48}を奪おうとしてセレーネ妃を殺害し、夫を手にかけた後に我が子{char:38}（出生名テオ）をイル島に残した人物。息子は{char:69}に育てられました。",
                "Từng sát hại Phu nhân Selene khi âm mưu bắt cóc {char:48}, và bỏ lại con trai ruột {char:38} (tên khai sinh 'Teo') trên đảo Il trước khi kiếm sư {char:69} nhận nuôi.",
            ),
            "MB1_MB62",
            65544,
        ),
        _fact(
            ("Unconditionally Cannot Kill Her Son Shigen in Combat", "戦闘中、実子シゲンに絶対にトドメを刺せない", "Không bao giờ có thể hạ sát con ruột Shigen khi giao chiến"),
            (
                "In combat against {char:38}, Dark Witch {char:162} can never land a fatal blow on her son — any lethal damage is unconditionally prevented, triggering emotional battle and defeat dialogues revealing their blood tie.",
                "どれほど追い詰めても、{char:162}の攻撃で実子{char:38}のHPを0にすることは絶対にできず（不殺判定）、戦闘・撃破時に母子の真実を語る専用会話が流れます。",
                "Dù ra đòn mạnh đến đâu, {char:162} tuyệt đối không bao giờ có thể giết chết con ruột {char:38} trong giao tranh — mọi đòn kết liễu đều bị chặn lại kèm thoại hé lộ huyết thống mẹ con.",
            ),
            "MB1_MB62",
            65544,
            category="interaction",
        ),
    ],
    72: [
        _fact(
            ("Raised by Nina Alongside Sage Alfred", "ニーナと賢者アルフレッドに育てられた過去", "Lớn lên bên mẹ Nina và Hiền triết Alfred"),
            (
                "After her real father died early, {char:72} lived in Mahl with her mother Nina and Sage {char:83} from ages 4 to 17; she later explained {char:83}’s grief-stricken exile to {char:21} and inherited stewardship of the Earth Shrine.",
                "実父を早くに亡くした後、4歳から17歳まで母ニーナと賢者{char:83}と共にマールで暮らしました。後に{char:21}とも和解し、大地の神殿を託されます。",
                "Sau khi cha ruột qua đời sớm, {char:72} sống tại Mahl cùng mẹ Nina và Hiền triết {char:83} từ năm 4 đến năm 17 tuổi; về sau cô giảng hòa với {char:21} và tiếp quản Thần điện Đất.",
            ),
            "MG1_GEVMSG37",
            65909,
        ),
    ],
    50: [
        _fact(
            ("Grandfather of Mel & Maruj & Former Disciple of Morse", "メル・マリュージュの祖父にしてモースの門下生", "Ông ngoại của Mel & Maruj, đồng môn cũ của Guenchaos"),
            (
                "Wind Sage of Temple of Mars, father of {char:263} and grandfather of {char:21} and {char:7} (and maternal grandfather of {char:47} and {char:48}); he once trained alongside {char:139} as a fellow apprentice of White Sage Morse.",
                "マルス神殿の風の賢者にして{char:263}の父、{char:21}・{char:7}（さらに{char:47}・{char:48}）の祖父。若き日は{char:139}と共に白の賢者モースに師事していました。",
                "Hiền triết Gió tại Đền Mars, cha của {char:263} và ông ngoại của {char:21}, {char:7}, {char:47}, {char:48}; thuở trẻ từng cùng {char:139} tu học dưới trướng Bạch Hiền triết Morse.",
            ),
            "MG1_GEVMSG63",
            65708,
        ),
    ],
    263: [
        _fact(
            ("Mother of Mel & Maruj & Aunt of Sennet & Neyfa", "メル・マリュージュの母／セネト・ネイファの伯母", "Mẹ của Mel & Maruj, Dì của Sennet & Neyfa"),
            (
                "Daughter of Wind Sage {char:50} and estranged wife of Sage {char:83}; she kept her late sister Selene’s children {char:47} and {char:48} in her family prayers alongside her own children {char:21} and {char:7}.",
                "風の賢者{char:50}の娘であり賢者{char:83}の妻。実子{char:21}と{char:7}を育て上げただけでなく、亡き妹セレーネの遺児{char:47}と{char:48}にとっての伯母でもあります。",
                "Con gái Hiền triết Gió {char:50} và phu nhân của {char:83}; không chỉ nuôi dạy hai con {char:21} và {char:7}, bà còn là người dì ruột được {char:47} và {char:48} luôn mong được gặp lại.",
            ),
            "MG1_GEVMSG32",
            326,
        ),
    ],
    48: [
        _fact(
            ("Princess of Canaan & Cousin of Mel & Maruj", "カナン王女・メル＆マリュージュの従妹", "Công chúa Canaan & Em họ của Mel và Maruj"),
            (
                "Orphaned daughter of Crown Prince Arless and Lady Selene (sister of {char:47}, raised in Erial by {char:127} and {char:81} after {char:162}’s raid), and cousin to {char:21} and {char:7} through Aunt {char:263}.",
                "亡きアレス皇太子とセレーネ妃の娘（{char:47}の妹）。{char:162}の襲撃後は{char:127}と{char:81}に育てられ、伯母{char:263}を通じて{char:21}・{char:7}ともいとこ関係にあります。",
                "Con gái cố Thái tử Arless và Phu nhân Selene (em gái của {char:47}, được {char:127} và {char:81} nuôi lớn sau cuộc tập kích của {char:162}), đồng thời là em họ của {char:21} và {char:7} bên phía dì {char:263}.",
            ),
            "MG1_GEVMSG32",
            326,
        ),
        _fact(
            ("Wind Dragon Maiden Forced to Become Rachis", "風の竜の巫女・ラキスへ強制竜化された宿命", "Thánh nữ Phong Long bị ép hóa thành Rachis"),
            (
                "One of Yutona’s four shamans, bound to the {item:143} and Wind Dragon {char:251}; abducted by {char:139}, who uses Yutona’s bracelet to force {char:48} into {char:251} during Maps 17 and 36 until {char:47} breaks her free and claims {item:28}.",
                "{item:143}を通じて風竜{char:251}の力を宿す風の巫女。{char:139}に連れ去られ、第17章や第36章で腕輪の力によって{char:251}へと変身させられてしまいますが、兄{char:47}の呼びかけと{item:28}の力で救い出されます。",
                "Một trong Tứ Thánh Nữ mang {item:143} và sức mạnh Phong Long {char:251}. Bị {char:139} bắt giữ và lợi dụng chiếc nhẫn để ép biến thành {char:251} tại Màn 17 và Màn 36, cho đến khi anh trai {char:47} giành lại Nhẫn và thức tỉnh {item:28}.",
            ),
            "MB1_MB51",
            1,
        ),
    ],
    33: [
        _fact(
            ("Daughter of General Silva", "サリアの名将シルヴァの娘", "Con gái của Nữ tướng Silva"),
            (
                "Serves proudly in the Brahd defense alongside her strict mother, General {char:131}, striving to prove herself as a worthy Salian knight on Map 21.",
                "第21章で再会する実母・{char:131}将軍の厳格な背中を追い、誇りある騎士としてブラード防衛戦に臨みます。",
                "Sát cánh bảo vệ Brahd ở Màn 21 dưới sự chỉ huy nghiêm khắc của mẹ ruột mình là Nữ tướng {char:131}.",
            ),
            "MB1_MB140",
            2,
        ),
        _fact(
            ("Map 15 Arrival Evasion Protection", "第15章 登場直後の攻撃回避補正", "Miễn nhiễm đòn đánh khi mới xuất trận Màn 15"),
            (
                "During her Turn 1 arrival alongside {char:34} at Brahd Oasis in Map 15, enemies automatically miss {char:33} until the opening ambush phase resolves.",
                "第15章オアシスの街ブラードの登場直後、{char:34}と共に序盤の敵攻撃をすべて回避する特殊保護がかかっています。",
                "Trong lượt đầu tiên xuất hiện tại Ốc đảo Brahd ở Màn 15 cùng {char:34}, kẻ địch luôn đánh trượt {char:33} để đảm bảo an toàn khi mở màn.",
            ),
            category="interaction",
        ),
    ],
    131: [
        _fact(
            ("Mother of San & Comrade of Duke Gramud", "サンの実母・グラムド公の戦友", "Mẹ của San & Chiến hữu của Đại Công tước Gramud"),
            (
                "Commanding knight of Brahd and biological mother of {char:33}; respected long ago by {char:1}’s late father Duke Gramud of Razelia.",
                "ブラードを守る誇り高き女将軍にして{char:33}の実母。{char:1}の父グラムド公からも生前深く敬愛されていた戦友です。",
                "Nữ tướng trấn giữ Brahd và mẹ ruột của {char:33}; từng là chiến hữu lừng danh được thân phụ của {char:1} là Công tước Gramud kính trọng.",
            ),
            "MB1_MB140",
            2,
        ),
    ],
    73: [
        _fact(
            ("Eldest of the Three Pegasus Sisters", "ペガサス三姉妹の長姉・ネイファの護衛", "Chị cả trong Tam tỷ muội Thiên mã"),
            (
                "Entrusted by her grandfather before his death to watch over {char:48}, eldest sister {char:73} stands above {char:15} and {char:34} while struggling with guilt after {char:48}’s abduction.",
                "祖父の遺命により{char:48}の護衛を任された三姉妹の長姉。{char:15}や{char:34}を率い、{char:48}奪還に命を懸けます。",
                "Chị cả của {char:15} và {char:34}, được ông giao trọng trách bảo vệ {char:48} trước khi ông qua đời.",
            ),
            "MG1_GEVMSG17",
            62,
        ),
        _fact(
            ("Pegasus Sisters Triangle Attack", "天馬三姉妹のトライアングルアタック", "Đòn hợp kích Tam Giác của Tam tỷ muội Thiên mã"),
            (
                "Surrounding an enemy with all three Pegasus sisters — {char:73}, {char:15}, and {char:34} — unlocks a guaranteed critical Triangle Attack!",
                "{char:73}・{char:15}・{char:34}の三姉妹で敵を囲んで攻撃すると、必殺確定の連携奥義「トライアングルアタック」が発動します。",
                "Khi cả ba chị em {char:73}, {char:15} và {char:34} bao vây cùng một kẻ địch, đòn đánh sẽ kích hoạt Tuyệt kỹ Tam Giác chắc chắn chí mạng!",
            ),
            category="interaction",
        ),
    ],
    15: [
        _fact(
            ("Middle of the Three Pegasus Sisters", "ペガサス三姉妹の次姉・エンテの護衛", "Chị hai trong Tam tỷ muội Thiên mã"),
            (
                "Tasked by her grandfather with guarding {char:10}, middle sister {char:15} links the Pegasus Corps between eldest sister {char:73} and youngest sister {char:34}.",
                "祖父の遺志で{char:10}の守護を託された三姉妹の次女。長姉{char:73}と末妹{char:34}を結ぶ存在です。",
                "Chị thứ hai giữa {char:73} và {char:34}, được giao trọng trách hộ vệ {char:10} theo di nguyện của ông.",
            ),
            "MG1_GEVMSG17",
            62,
        ),
        _fact(
            ("Pegasus Sisters Triangle Attack", "天馬三姉妹のトライアングルアタック", "Đòn hợp kích Tam Giác của Tam tỷ muội Thiên mã"),
            (
                "Surrounding an enemy alongside {char:73} and {char:34} triggers a guaranteed critical Triangle Attack!",
                "{char:73}・{char:15}・{char:34}の三姉妹で敵を囲んで攻撃すると、必殺確定の「トライアングルアタック」が発動します。",
                "Cùng {char:73} và {char:34} bao vây một kẻ địch sẽ kích hoạt đòn hợp kích Tam Giác chắc chắn chí mạng!",
            ),
            category="interaction",
        ),
    ],
    34: [
        _fact(
            ("Youngest of the Three Pegasus Sisters", "ペガサス三姉妹の末妹・マリア王女の護衛", "Em út trong Tam tỷ muội Thiên mã"),
            (
                "Too young when her sisters received their vows, {char:34} learns in Interlude 17 that her grandfather privately intended Princess Maria ({char:20}) to be placed under her protection.",
                "幼さゆえ当初は任務を授かりませんでしたが、幕間17で祖父が「いずれマリア王女（{char:20}）の護衛を任せるつもりだった」と姉{char:73}・{char:15}から知らされます。",
                "Ban đầu còn quá nhỏ để nhận mật lệnh như hai chị {char:73} và {char:15}, nhưng ở hoạt cảnh 17 cô biết ông vốn định giao cho mình bảo vệ Công chúa Maria ({char:20}).",
            ),
            "MG1_GEVMSG17",
            62,
        ),
        _fact(
            ("Pegasus Sisters Triangle Attack & Map 15 Evasion", "トライアングルアタック＆第15章回避保護", "Hợp kích Tam Giác & Né đòn đầu Màn 15"),
            (
                "Surrounding a foe with {char:73} and {char:15} unleashes a guaranteed critical Triangle Attack; additionally, enemies automatically miss {char:34} (and {char:33}) right when they arrive at Brahd Oasis on Map 15.",
                "{char:73}・{char:15}と共に敵を囲むと必殺確定のトライアングルアタックが発動。また第15章登場直後は{char:33}と共に敵の攻撃を必ず回避します。",
                "Cùng {char:73} và {char:15} bao vây địch để tung Tuyệt kỹ Tam Giác chắc chắn chí mạng; ngoài ra ở lượt mở màn Chương 15, kẻ địch luôn đánh hụt {char:34} và {char:33}.",
            ),
            category="interaction",
        ),
    ],
    127: [
        _fact(
            ("Daughter of Lord Temujin & Foster Mother of Sennet & Neyfa", "テムジン卿の娘・セネトとネイファの育ての母", "Con gái Tướng quân Temujin & Mẹ nuôi của Sennet và Neyfa"),
            (
                "Returned home to Erial with {char:47} and {char:48} after saving them from {char:162}’s assassins, raising both Canaanite royal heirs alongside her father {char:81}.",
                "{char:162}の手の者から逃れた{char:47}と{char:48}を引き取り、父{char:81}のもとで実子のように育て上げたイリアルの女剣士です。",
                "Nữ kiếm sĩ vùng Erial, người từng nhận nuôi và che chở cho {char:47} và {char:48} khỏi sát thủ của {char:162} bên cạnh cha mình là {char:81}.",
            ),
            "MG1_GEVMSG16",
            65596,
        ),
    ],
    81: [
        _fact(
            ("Father of Katrina & Protector of Sennet & Neyfa", "カトリーナの父・セネト兄妹を育てた盟友", "Cha của Katrina & Người bảo hộ Sennet và Neyfa"),
            (
                "Sworn friend of {char:1}’s late father Duke Gramud and father of {char:127}; sheltered {char:47} and {char:48} in Erial without even realizing their royal blood until the war erupted.",
                "{char:1}の父グラムド公の盟友であり{char:127}の父。娘が連れ帰った{char:47}と{char:48}の正体を知らぬまま、立派な若者へと育て上げました。",
                "Bạn chí cốt của cố Công tước Gramud (cha {char:1}) và là cha của {char:127}; từng bảo bọc {char:47} và {char:48} ở Erial suốt nhiều năm mà không hay thân thế hoàng tộc của hai đứa trẻ.",
            ),
            "MG1_GEVMSG16",
            65596,
        ),
    ],
    79: [
        _fact(
            ("Uncle of Sennet & Neyfa & Brother of Julius", "セネトとネイファの叔父・ジュリアスの兄", "Bác ruột của Sennet và Neyfa & Anh của Julius"),
            (
                "Second Star of Canaan and brother of Arless and {char:63}; joins Princess Resshea and {char:63} in uncovering {char:162}’s murder of Lady Selene and the survival of {char:47} and {char:48}.",
                "アレス皇太子や{char:63}の兄弟にしてカナンの三ツ星の一人。{char:162}によるセレーネ妃殺害と、甥{char:47}・姪{char:48}の生存を知る数少ない人物です。",
                "Một trong Tam Tinh xứ Canaan (anh của {char:63} và em của Arless), người biết được sự thật {char:162} sát hại Phu nhân Selene và việc hai cháu {char:47}, {char:48} vẫn còn sống.",
            ),
            "MG1_GEVMSG16",
            65596,
        ),
    ],
    139: [
        _fact(
            ("Former Disciple of Sage Morse & Husband of Princess Tita", "モースの元弟子・ティータ王女の夫", "Cựu đệ tử của Morse & Chồng của Công chúa Tita"),
            (
                "Formerly trained alongside Wind Sage {char:50} under White Sage Morse as Leda’s next Earth Sage, until King Grauss forced {char:139}’s wife Princess Tita ({char:49}’s great-aunt) into becoming {char:254}—wiping out the Earth Shrine clerics and trapping Tita forever in dragon form.",
                "かつて風の賢者{char:50}と共に白の賢者モースの門下で修業した大地の賢者候補でしたが、グラウス王が妻ティータ王女（{char:49}の大叔母）を{char:254}へ強制竜化させたことで大地の神殿は全滅し、闇へ墜ちました。",
                "Xưa từng đồng môn với Hiền triết Gió {char:50} dưới trướng Bạch Hiền triết Morse với tư cách ứng viên Hiền triết Đất, cho đến khi Vua Grauss ép vợ ông là Công chúa Tita (bà cố họ của {char:49}) hóa thành {char:254}, hủy diệt Đền Đất và giam cầm Tita vĩnh viễn trong hình hài rồng.",
            ),
            "MB1_MB56",
            2,
        ),
        _fact(
            ("Map 40 Clash vs Richard & Tia", "第40章 リチャード＆ティーエとの決戦会話", "Đối đầu Richard & Tia ở Màn 40"),
            (
                "Confronting {char:129} and {char:49} during Map 40 triggers intense battle scenes as {char:129} protects {char:49} and passes her {item:30} to fight back.",
                "第40章では{char:49}を庇う{char:129}との激突や、{item:30}を手にした{char:49}との因縁深い戦闘会話が発生します。",
                "Trong Màn 40, khi giao chiến với {char:129} và {char:49}, {char:129} lao ra bảo vệ {char:49} rồi trao lại thanh {item:30} để cô nghênh chiến.",
            ),
            "MB1_MB58",
            3,
            category="interaction",
        ),
    ],
    251: [
        _fact(
            ("Wind Guardian Dragon Bound to Neyfa", "風の守護竜・ネイファと{item:143}", "Phong Hộ Long gắn với Neyfa & {item:143}"),
            (
                "Wind Guardian Dragon tied to Yutona’s {item:143} and Wind Maiden {char:48}; {char:139} weaponizes the bracelet to force {char:48} to transform into {char:251} in Maps 17 and 36 until {char:47} recovers the Ring and awakens {item:28}.",
                "{item:143}と風の巫女{char:48}に結びつく風の守護竜。{char:139}は腕輪の力で第17章・第36章において{char:48}を{char:251}へと強制竜化させますが、{char:47}が腕輪を取り戻して{item:28}を覚醒させることで解放されます。",
                "Phong Hộ Long gắn liền với {item:143} do Yutona rèn và Thánh nữ Gió {char:48}. Bị {char:139} lợi dụng chiếc nhẫn để ép {char:48} hóa thành {char:251} trong Màn 17 và Màn 36, cho tới khi {char:47} đoạt lại Nhẫn và rút thanh {item:28}.",
            ),
            "MB1_MB51",
            1,
        ),
    ],
    252: [
        _fact(
            ("Water Guardian Dragon Bound to Enteh", "水の守護竜・エンテと{item:144}", "Thủy Hộ Long gắn với Enteh & {item:144}"),
            (
                "Water Guardian Dragon bound to Water Maiden {char:10} and Yutona’s {item:144}; protects the Water Shrine and appears beside {char:10} in crisis (and Ruins of Norzelia, Map 27), while the ring later unseals {item:27} for {char:1}.",
                "{item:144}と水の巫女{char:10}に結びつく水の守護竜。水の神殿を守護し、第27章ノーザリアの遺跡などで{char:10}の危機に応じて顕現するほか、腕輪は{char:1}の{item:27}覚醒にも用いられます。",
                "Thủy Hộ Long gắn với Thánh nữ Nước {char:10} và {item:144} do Yutona tạo ra; hộ vệ Thần điện Nước, hiển linh khi {char:10} gặp nguy hiểm (kể cả tại Màn 27) và chiếc nhẫn là chìa khóa khai ấn {item:27} cho {char:1}.",
            ),
            "MB1_MB54",
            1,
        ),
    ],
    253: [
        _fact(
            ("Fire Guardian Dragon & Katri’s Transformation", "炎の守護竜・カトリの竜化と{item:145}", "Hỏa Hộ Long & Biến hình của Katri qua {item:145}"),
            (
                "Fire Guardian Dragon bound to Fire Maiden {char:20} via the {item:145}; forged by Yutona as one of four bracelets allowing her maidens to command the Guardian Dragons ({char:20} transforms directly into {char:253} on Map 8), before it awakens {item:29} for {char:37}.",
                "ユトナが巫女に守護竜の力を振るわせるために鍛えた{item:145}を通じて、炎の巫女{char:20}と結びつく炎の守護竜。第8章では{char:20}自身が{char:253}へと変身し、後に腕輪の力で{char:37}が{item:29}を覚醒させます。",
                "Hỏa Hộ Long gắn với Thánh nữ Lửa {char:20} qua {item:145}—một trong bốn chiếc nhẫn Yutona rèn để các Thánh nữ điều khiển Hộ Long. Ở Màn 8, {char:20} dùng nhẫn hóa thành chính {char:253}, và sau đó nhẫn mở phong ấn {item:29} cho {char:37}.",
            ),
            "MB1_MB132",
            2,
        ),
    ],
    254: [
        _fact(
            ("Map 21 Kranion Is Princess Tita (Not Tia)", "第21章のクラニオンはティータ王女（ティーエではない）", "Kranion ở Màn 21 là Công chúa Tita (không phải Tia)"),
            (
                "The Earth Dragon {char:254} fought on Map 21 (BM102) is 15-year-old Princess Tita of Leda ({char:49}’s great-aunt and {char:139}’s wife)—not {char:49}, who appears separately as an allied NPC on the same map. Forced by King Grauss into the {item:146} summoning curse 40 years ago, Tita instantly slew Grauss and remained permanently trapped in dragon form without her mind.",
                "第21章（BM102）に現れる地竜{char:254}の正体は、40年前にグラウス王によって{item:146}の禁呪で強制竜化された15歳のレダ王女ティータ（{char:49}の大叔母・{char:139}の妻）であり、同じマップにNPCとして登場する{char:49}本人ではありません。術者グラウスが即死したため人へ戻れず、理性を失ったまま魔竜となりました。",
                "Địa Long {char:254} xuất hiện ở Màn 21 (BM102) chính là Công chúa Tita năm 15 tuổi xứ Leda (bà cố họ của {char:49} và là vợ của {char:139})—không phải {char:49}, người cùng lúc xuất hiện riêng với tư cách NPC đồng minh ngay trên bản đồ đó. Bị Vua Grauss ép chịu lời nguyền {item:146} cách đó 40 năm, Tita lập tức sát hại Grauss và bị giam vĩnh viễn trong lốt Ma Long mất lý trí.",
            ),
            "MB1_MB113",
            1,
        ),
        _fact(
            ("Fate After Map 21 & Miradona’s Eternal Rest", "第21章以降の行方とミラドナによる安息", "Số phận sau Màn 21 & Giấc ngủ ngàn thu từ Miradona"),
            (
                "Mid-battle on Map 21, {char:139} gently calls Tita away ({char:254} retreats rather than dying there) and watches over her while attempting to ascend alongside her as gods (MB1_MB56). Kranion never fights again—after Gerxel’s defeat in Map 40, {char:132} purifies the Dark Temple and grants both {char:139} and Tita their eternal rest.",
                "第21章の戦闘中、{char:139}の優しい呼びかけに応じてティータは戦場を離脱し、以後戦闘には再登場しません。40年間彼女を見守り続けた{char:139}は共に神となることを望みましたが（MB1_MB56）、第40章でガーゼルが倒された後、{char:132}によって{char:139}とティータに永遠の安らぎが与えられます。",
                "Giữa trận Màn 21, {char:139} dịu dàng gọi Tita rút lui ({char:254} rời chiến trường chứ không bị giết tại đó) và tiếp tục dõi theo cô trong kế hoạch cùng nhau thành thần (MB1_MB56). Kranion không bao giờ tái chiến nữa—sau khi Gerxel bị hạ ở Màn 40, {char:132} thanh tẩy Thánh điện Bóng tối và ban cho cả {char:139} lẫn Tita sự yên nghỉ vĩnh hằng.",
            ),
            "MB1_MB74",
            65536,
        ),
    ],
    18: [
        _fact(
            ("Chivalry Vow: Refuses to Attack & Always Misses 9 Heroines", "騎士道の誓い：女性キャラ9名へ攻撃せず命中0%", "Lời thề hiệp sĩ: Từ chối đánh & luôn trượt trước 9 nữ anh hùng"),
            (
                "As an enemy on Maps 4 and 7, {char:18} refuses to initiate attacks AND automatically misses (0% hit) even on counterattacks against 9 early female heroes: {char:21}, {char:5}, {char:6}, {char:40}, {char:9}, {char:10}, {char:65}, {char:15}, and {char:74}!",
                "第4・7章で敵対している間、{char:18}は{char:21}・{char:5}・{char:6}・{char:40}・{char:9}・{char:10}・{char:65}・{char:15}・{char:74}の女性9名に対して一切攻撃を仕掛けず、反撃時も必ず命中0%で外れます。",
                "Khi còn ở phe địch tại Màn 4 và 7, {char:18} từ chối chủ động tấn công VÀ luôn đánh trượt (0% chính xác) cả khi phản công trước 9 nữ nhân vật đầu game: {char:21}, {char:5}, {char:6}, {char:40}, {char:9}, {char:10}, {char:65}, {char:15} và {char:74}!",
            ),
            "MB1_MB7",
            65543,
            category="interaction",
        ),
        _fact(
            ("Map 10 Clash with Old Rival Raffin", "第10章 宿敵ラフィンとの再戦会話", "Đụng độ đối thủ cũ Raffin ở Màn 10"),
            (
                "Confronting {char:45} in Map 10 triggers a special battle dialogue recalling their fierce capital tournament duel.",
                "第10章で{char:45}と剣を交えると、かつて王都の武闘大会で競い合った因縁を語る専用の戦闘会話が発生します。",
                "Nếu chạm trán {char:45} ở Màn 10, cả hai sẽ kích hoạt hội thoại nhắc lại trận đấu kinh điển ở đại hội võ thuật kinh đô năm xưa.",
            ),
            "MB1_MB9",
            4,
            category="interaction",
        ),
        _fact(
            ("Map 10 {item:204} Wyvern Knight Promotion", "第10章 {item:204}によるドラゴンナイト昇格", "Thăng chức Long Kỵ bằng {item:204} ở Màn 10"),
            (
                "Recruiting {char:41} on Map 10 while {char:45} is in {char:1}’s army unlocks a courtyard scene where {char:41} returns Garuda’s {item:204}. Accepting promotes {char:45} to Wyvern Knight (+10 Level Cap) and unlocks their shared epilogue; refusing permanently forfeits his flight promotion.",
                "第10章で{char:41}を仲間にした状態でマップ後イベントを迎えるとガルーダの{item:204}を差し出されます。「よし、ふえをもらおう」を選ぶと即ドラゴンナイトへ昇格（上限+10）し共通エンディングへ進みます。",
                "Thu phục {char:41} ở Màn 10 khi {char:45} ở đội {char:1} sẽ mở cảnh sân thành cô trả lại {item:204}. Đồng ý nhận sáo sẽ thăng chức ngay cho {char:45} thành Long Kỵ (+10 giới hạn cấp) và mở kết thúc chung; từ chối sẽ mất vĩnh viễn nghề bay.",
            ),
            "MB1_MB77",
            3,
        ),
    ],
    45: [
        _fact(
            ("Capital Tournament Rivalry vs Roger", "王都武闘大会でのロジャーとの因縁対決", "Duyên nợ đại hội võ thuật với Roger"),
            (
                "Crossing blades with {char:18} in Map 10 unlocks a special pre-battle exchange revisiting their capital tournament rivalry.",
                "第10章で敵対する{char:18}と交戦すると、かつて王都の武闘大会で戦った二人の専用会話が発生します。",
                "Khi giao chiến với {char:18} ở Màn 10, hai hiệp sĩ kích hoạt đoạn thoại riêng nhắc lại màn tỷ thí ở đại hội võ thuật kinh đô.",
            ),
            "MB1_MB9",
            4,
            category="interaction",
        ),
        _fact(
            ("Map 10 {item:204} Wyvern Knight Promotion", "第10章 {item:204}によるドラゴンナイト昇格", "Thăng chức Long Kỵ bằng {item:204} ở Màn 10"),
            (
                "Recruiting {char:41} on Map 10 while {char:45} is in {char:1}’s army unlocks a courtyard scene where {char:41} returns Garuda’s {item:204}. Accepting promotes {char:45} to Wyvern Knight (+10 Level Cap) and unlocks their shared epilogue; refusing permanently forfeits his flight promotion.",
                "第10章で{char:41}を仲間にした状態でマップ後イベントを迎えるとガルーダの{item:204}を差し出されます。「よし、ふえをもらおう」を選ぶと即ドラゴンナイトへ昇格（上限+10）し共通エンディングへ進みます。",
                "Thu phục {char:41} ở Màn 10 khi {char:45} ở đội {char:1} sẽ mở cảnh sân thành cô trả lại {item:204}. Đồng ý nhận sáo sẽ thăng chức ngay cho {char:45} thành Long Kỵ (+10 giới hạn cấp) và mở kết thúc chung; từ chối sẽ mất vĩnh viễn nghề bay.",
            ),
            "MB1_MB77",
            3,
        ),
    ],
    174: [
        _fact(
            ("Map 25 Clash vs Kreiss (Mark Cannot Kill Kreiss)", "第25章 クライスへの不殺判定（マークは殺せない）", "Đấu tay đôi với Kreiss ở Màn 25 (Không thể giết Kreiss)"),
            (
                "During their opening clash in Map 25, {char:174} cannot deal a lethal blow to {char:3} out of knightly respect — lethal hits are stopped and followed by honorable battle and defeat lines. Also refuses to attack {char:13}.",
                "第25章の初戦において、{char:174}は騎士への敬意から{char:3}に対してトドメを刺すことができず、専用の戦闘・敗北会話が発生します。また{char:13}にも攻撃を仕掛けません。",
                "Trong màn chạm trán ở Màn 25, {char:174} giữ trọn tinh thần hiệp sĩ nên tuyệt đối không thể tung đòn kết liễu {char:3} (kèm lời thoại trân trọng). Anh cũng không tấn công {char:13}.",
            ),
            "MB1_MB37",
            7,
            category="interaction",
        ),
    ],
    170: [
        _fact(
            ("Sophian Condor Squad Holds Fire vs Narcus", "第25章 ナーカスに対して攻撃しない", "Không tấn công Narcus ở Màn 25"),
            (
                "Alongside fellow Condor Squad knights {char:171}, {char:172}, {char:173}, and {char:174} on Map 25, {char:170} refuses to initiate attacks against {char:13}.",
                "第25章にてソフィアコンドル隊の仲間（{char:171}・{char:172}・{char:173}・{char:174}）と共に、{char:13}に対しては攻撃を仕掛けてきません。",
                "Cùng các đồng đội Đội Condor Sophia ({char:171}, {char:172}, {char:173} và {char:174}) tại Màn 25, {char:170} từ chối chủ động tấn công {char:13}.",
            ),
            category="interaction",
        ),
    ],
    171: [
        _fact(
            ("Sophian Condor Squad Holds Fire vs Narcus", "第25章 ナーカスに対して攻撃しない", "Không tấn công Narcus ở Màn 25"),
            (
                "Alongside fellow Condor Squad knights {char:170}, {char:172}, {char:173}, and {char:174} on Map 25, {char:171} refuses to initiate attacks against {char:13}.",
                "第25章にてソフィアコンドル隊の仲間（{char:170}・{char:172}・{char:173}・{char:174}）と共に、{char:13}に対しては攻撃を仕掛けてきません。",
                "Cùng các đồng đội Đội Condor Sophia ({char:170}, {char:172}, {char:173} và {char:174}) tại Màn 25, {char:171} từ chối chủ động tấn công {char:13}.",
            ),
            category="interaction",
        ),
    ],
    172: [
        _fact(
            ("Sophian Condor Squad Holds Fire vs Narcus", "第25章 ナーカスに対して攻撃しない", "Không tấn công Narcus ở Màn 25"),
            (
                "Alongside fellow Condor Squad knights {char:170}, {char:171}, {char:173}, and {char:174} on Map 25, {char:172} refuses to initiate attacks against {char:13}.",
                "第25章にてソフィアコンドル隊の仲間（{char:170}・{char:171}・{char:173}・{char:174}）と共に、{char:13}に対しては攻撃を仕掛けてきません。",
                "Cùng các đồng đội Đội Condor Sophia ({char:170}, {char:171}, {char:173} và {char:174}) tại Màn 25, {char:172} từ chối chủ động tấn công {char:13}.",
            ),
            category="interaction",
        ),
    ],
    173: [
        _fact(
            ("Sophian Condor Squad Holds Fire vs Narcus", "第25章 ナーカスに対して攻撃しない", "Không tấn công Narcus ở Màn 25"),
            (
                "Alongside fellow Condor Squad knights {char:170}, {char:171}, {char:172}, and {char:174} on Map 25, {char:173} refuses to initiate attacks against {char:13}.",
                "第25章にてソフィアコンドル隊の仲間（{char:170}・{char:171}・{char:172}・{char:174}）と共に、{char:13}に対しては攻撃を仕掛けてきません。",
                "Cùng các đồng đội Đội Condor Sophia ({char:170}, {char:171}, {char:172} và {char:174}) tại Màn 25, {char:173} từ chối chủ động tấn công {char:13}.",
            ),
            category="interaction",
        ),
    ],
    19: [
        _fact(
            ("Refuses to Attack Princess Sasha on Map 6", "第6章 サーシャ王女を攻撃しない", "Từ chối tấn công Công chúa Sasha ở Màn 6"),
            (
                "As a boss on Map 6, {char:19} refuses to initiate attacks against young Princess {char:5}, letting her safely walk up and recruit him mid-battle.",
                "第6章のボスとして登場しますが幼い{char:5}王女へは決して攻撃を仕掛けないため、安全に近づいて話しかけることで仲間にできます。",
                "Là tướng địch ở Màn 6 nhưng {char:19} kiên quyết không tấn công Công chúa nhỏ {char:5}, giúp cô an toàn tiến lại thuyết phục anh đầu quân.",
            ),
            "MB1_MB6",
            1,
            category="interaction",
        ),
        _fact(
            ("Map 6 Flight Promotion: {item:174}", "第6章 ペガサス昇格イベント：{item:174}", "Thăng chức Phi mã ở Màn 6: {item:174}"),
            (
                "Talk to {char:21} on Map 6 to receive Queen {char:1002}’s {item:174} (delivered by {char:13}), allowing {char:5} to promote into a Pegasus Knight. Wait until Lv 10 to learn Gale & Elite first before transforming.",
                "第6章で{char:21}に話しかけると{char:13}経由で母{char:1002}の{item:174}を受け取りペガサスナイトへ昇格可能。疾風とエリートの習得を待ってLv10以降に使うのが定石です。",
                "Nói chuyện với {char:21} ở Màn 6 để nhận {item:174} của Hoàng hậu {char:1002} (qua tay {char:13}), giúp {char:5} chuyển nghề thành Kỵ sĩ Phi mã. Nên đợi đạt Lv 10 học xong Gale & Elite rồi mới dùng.",
            ),
            "MB1_MB6",
            0,
        ),
    ],
    24: [
        _fact(
            ("Refuses to Attack & Always Misses Sharon (Plus Narron Quirk)", "シャロンへ攻撃せず命中0%（＆ナロンへの例外保護）", "Không tấn công & luôn trượt Sharon (Kèm luật ẩn với Narron)"),
            (
                "During Map 10, {char:24} refuses to initiate attacks AND automatically misses (0% hit) against Lady {char:41}. Due to a hidden AI rule, neither {char:24} nor {char:41} will initiate attacks against {char:16} either.",
                "第10章で敵軍にいる際、{char:24}は主君である{char:41}へ攻撃を仕掛けず必ず命中0%になります。さらに特殊な設定により{char:24}と{char:41}は{char:16}にも攻撃を仕掛けません。",
                "Tại Màn 10, {char:24} từ chối chủ động tấn công và luôn đánh trượt (0% chính xác) khi gặp tiểu thư {char:41}. Ngoài ra, cả {char:24} lẫn {char:41} đều có quy tắc ẩn không tấn công {char:16}.",
            ),
            "MB1_MB9",
            2,
            category="interaction",
        ),
    ],
    41: [
        _fact(
            ("Protected by Billford & Holds Fire vs Narron on Map 10", "第10章 ビルフォードの庇護＆ナロンへ攻撃しない", "Được Billford kiêng dè & Không tấn công Narron ở Màn 10"),
            (
                "On Map 10, {char:24} refuses to attack and always misses {char:41} (0% hit). Both {char:41} and {char:24} also share a hidden rule preventing them from attacking {char:16}.",
                "第10章において{char:24}は{char:41}を攻撃せず必ず命中0%で外れます。また{char:41}と{char:24}の双方が{char:16}へ攻撃を仕掛けない隠し仕様を持ちます。",
                "Ở Màn 10, {char:24} từ chối đánh và luôn đánh trượt {char:41} (0% chính xác). Bên cạnh đó, cả {char:41} và {char:24} đều không chủ động tấn công {char:16}.",
            ),
            "MB1_MB9",
            2,
            category="interaction",
        ),
        _fact(
            ("Offers Garuda’s {item:204} to {char:45}", "第10章後 {char:45}に{item:204}を贈る", "Trao sáo {item:204} cho {char:45} sau Màn 10"),
            (
                "Joining alongside {char:24} on Map 10 while {char:45} serves in {char:1}’s party triggers the Senay courtyard event where {char:41} hands over {item:204}, granting his Wyvern Knight promotion and ending bond.",
                "第10章で{char:24}と共に仲間になり、{char:1}隊の{char:45}にガルーダの{item:204}を返還するイベントを発生させ、彼の竜騎士昇格とペアエンドの鍵を握ります。",
                "Gia nhập cùng {char:24} ở Màn 10 khi {char:45} ở phe {char:1} giúp kích hoạt cảnh {char:41} trả lại {item:204} cho Garuda, mở khóa nghề Long Kỵ và đoạn kết đôi.",
            ),
            "MB1_MB77",
            3,
        ),
    ],
    16: [
        _fact(
            ("Verje Volunteer Standout (Elite & Gold Knight Path)", "ヴェルジェの志願兵エース（エリート＆ゴールドナイト）", "Ứng viên Verje nổi bật (Elite & Gold Knight)"),
            (
                "One of four recruits offered at Marlon’s Verje pick after Map 2, {char:16} joins at Lv 1 with Elite (2× EXP) and promotes via Knight Proof into a powerhouse Gold Knight boasting Blazing Wind, Big Shield, and Continue.",
                "第2章後のヴェルジェ第1・第2志願兵の筆頭候補。Lv1からエリート持ちで育ちやすく、ナイトの証で迅速・大盾・連続を備えた最強クラスのゴールドナイトへ昇格します。",
                "Là ứng viên sáng giá nhất trong Đợt tuyển quân Verje sau Màn 2: {char:16} mang sẵn kỹ năng Elite (x2 EXP) từ Lv 1 và thăng chức thành Gold Knight cực mạnh với Blazing Wind, Big Shield và Continue.",
            ),
        ),
        _fact(
            ("Spared by Billford & Sharon in Battle", "ビルフォードとシャロンから攻撃されない", "Được Billford và Sharon kiêng dè trên chiến trường"),
            (
                "Due to a hidden targeting rule in the game, neither {char:24} nor {char:41} will initiate attacks against {char:16} when facing him in battle.",
                "ゲーム内部の特殊なターゲット設定により、敵対時の{char:24}と{char:41}は{char:16}に対して攻撃を仕掛けてきません。",
                "Nhờ một quy tắc nhắm mục tiêu ẩn trong game, cả {char:24} lẫn {char:41} đều không chủ động tấn công {char:16} trên chiến trường.",
            ),
            category="interaction",
        ),
    ],
    32: [
        _fact(
            ("Safe from Rishel’s Fire Magic on Map 23", "第23章 リシェルの攻撃無効化（命中0%）", "Được Rishel né đòn & miễn nhiễm ở Màn 23"),
            (
                "During Map 23, {char:35} refuses to initiate attacks AND automatically misses (0% hit) against {char:32}, allowing her to walk straight up and recruit him safely.",
                "第23章で{char:35}は{char:32}へ攻撃を仕掛けず、対峙しても必ず命中0%で外れるため、安全に接近して仲間にできます。",
                "Tại Màn 23, {char:35} từ chối chủ động tấn công và luôn đánh trượt (0% chính xác) trước {char:32}, giúp cô an toàn tiến lại thu phục anh.",
            ),
            "MB1_MB122",
            7,
            category="interaction",
        ),
    ],
    36: [
        _fact(
            ("Spared by Arkis (0% Hit) in Combat", "アーキスがリーナを攻撃せず必ず外れる", "Arkis không tấn công & luôn đánh trượt Lina"),
            (
                "If confronted on opposite sides, {char:4} refuses to initiate attacks against {char:36} and automatically misses (0% hit).",
                "対峙した際、{char:4}は{char:36}へ攻撃を仕掛けず命中率も0%になる保護仕様を持ちます。",
                "Khi đối đầu trên chiến trường, {char:4} từ chối ra đòn trước và luôn đánh trượt (0% chính xác) với {char:36}.",
            ),
            category="interaction",
        ),
    ],
    133: [
        _fact(
            ("Map 29 Ceasefire vs Renee & Rival Duel vs Holmes", "第29章 レネへの攻撃回避＆ホームズとの決闘会話", "Kiêng dè Renee & Đấu tay đôi với Holmes ở Màn 29"),
            (
                "In Map 29 at Granada, {char:133} refuses to attack Lady {char:30} despite battlefield orders — while crossing swords with {char:37} unlocks memorable battle and defeat dialogues.",
                "第29章グラナダでは任務に反して{char:30}へ一切攻撃を仕掛けない一方、敵将{char:37}との交戦時には誇り高き専用の戦闘・敗北会話が展開します。",
                "Ở Màn 29 tại Granada, {char:133} từ chối tấn công tiểu thư {char:30}; đồng thời khi chạm trán {char:37}, hai vị tướng nổ ra màn đối đáp xuất sắc lúc giao chiến và bại trận.",
            ),
            "MB1_MB145",
            65545,
            category="interaction",
        ),
    ],
    148: [
        _fact(
            ("Map 29 Imperial Ceasefire vs Renee", "第29章 グラナダでレネを攻撃しない", "Từ chối tấn công Renee ở Màn 29"),
            (
                "On Map 29, Imperial commander {char:148} and his forces refuse to attack {char:30}, urging her to flee the battlefield safely with {char:85}.",
                "第29章グラナダ戦では、帝国指揮官{char:148}をはじめ帝国軍が{char:30}へ攻撃を仕掛けず、{char:85}と共に戦場を離れるよう促します。",
                "Tại trận Granada Màn 29, chỉ huy {char:148} và quân Đế quốc không tấn công {char:30} mà khuyên cô mau rút lui an toàn cùng {char:85}.",
            ),
            "MB1_MB145",
            4,
            category="interaction",
        ),
    ],
    143: [
        _fact(
            ("Survives Map 10 Defeat & Duels Old Friend Mintz", "第10章不死保護＆旧友ミンツとの戦闘会話", "Bất tử ở Màn 10 & Đấu thoại với bạn cũ Mintz"),
            (
                "During Map 10, {char:143} cannot be killed — any lethal blow forces a tactical retreat so he returns to command the Total War in Map 34. Fighting him with old comrade {char:28} also triggers a unique dialogue.",
                "第10章の{char:143}は絶対に戦死しない保護が設定されており、撃破されても第34章へ向け撤退します。また旧友{char:28}で交戦すると専用の戦闘会話が発生します。",
                "Ở Màn 10, {char:143} được bảo vệ không thể bị hạ sát hẳn — khi thua trận ông sẽ rút lui để tái xuất chỉ huy ở Màn 34. Giao chiến bằng bạn cũ {char:28} cũng mở ra thoại riêng.",
            ),
            "MB1_MB9",
            1,
            category="interaction",
        ),
    ],
    239: [
        _fact(
            ("Cannot Be Killed During Map 31 Encounter", "第31章の初戦では撃破不可（生存保護）", "Không thể bị hạ gục hẳn trong lần gặp ở Màn 31"),
            (
                "During his early appearance in Map 31, dark bishop {char:239} cannot be slain in combat — lethal hits are prevented so he survives for his decisive stand in Map 37.",
                "第31章に先行登場した際の{char:239}は戦闘で致命傷を受けない保護がかかっており、第37章の本決戦に向けて必ず生き延びます。",
                "Trong lần chạm trán sớm ở Màn 31, {char:239} được bảo vệ bất tử trước các đòn kết liễu để sống sót tới trận quyết chiến tại Màn 37.",
            ),
            category="interaction",
        ),
    ],
    77: [
        _fact(
            ("Map 34 Mid-Battle Recruitment by Mintz", "第34章 ミンツの説得による戦場寝返り", "Đổi phe giữa trận Màn 34 nhờ Mintz thuyết phục"),
            (
                "Arrives as enemy reinforcements in Map 34, but speaking with his old comrade {char:28} mid-battle convinces this veteran ballistician to defect immediately.",
                "第34章で敵増援として出現しますが、旧友{char:28}で話しかけることで戦場の最中に味方へ寝返ります。",
                "Xuất hiện làm quân tiếp viện địch ở Màn 34, nhưng khi bạn cũ {char:28} tới nói chuyện giữa trận, ông lập tức đổi phe gia nhập.",
            ),
            "MB1_MB44",
            4,
            category="interaction",
        ),
    ],
    255: [
        _fact(
            ("Barrier Broken Only by the 4 Sacred Sword Bearers", "4聖剣の担い手による包囲でのみ結界が解除される", "Chỉ 4 chủ nhân Thánh kiếm vây quanh mới phá được kết giới"),
            (
                "In Map 40, {char:255}’s impenetrable barrier only shatters once {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}), and {char:49} ({item:30}) stand simultaneously on his four adjacent cardinal tiles.",
                "第40章における{char:255}の絶対結界は、{char:1}（{item:27}）・{char:37}（{item:29}）・{char:47}（{item:28}）・{char:49}（{item:30}）の4名が上下左右の隣接マスへ同時に並ぶことで初めて解除されます。",
                "Ở Màn 40, lớp kết giới bất khả xâm phạm của {char:255} chỉ vỡ tan khi {char:1} ({item:27}), {char:37} ({item:29}), {char:47} ({item:28}) và {char:49} ({item:30}) đồng thời đứng tại 4 ô kề xung quanh hắn.",
            ),
            category="interaction",
        ),
    ],
    76: [
        _fact(
            ("Map 34 Vengeance Clash vs Runan", "第34章 リュナンに対する復讐の戦闘会話", "Đối đầu đòi trả thù Runan ở Màn 34"),
            (
                "Seeking vengeance for her uncle {char:147}, Princess {char:76} triggers a tense battlefield confrontation if she engages {char:1} in Map 34.",
                "叔父{char:147}の仇を討つため第34章に出陣した{char:76}が{char:1}と対峙すると、痛切な専用会話が発生します。",
                "Mang nỗi hận mất chú {char:147}, Công chúa {char:76} sẽ kích hoạt hội thoại đầy day dứt nếu giáp mặt {char:1} trên chiến trường Màn 34.",
            ),
            "MB1_MB44",
            3,
            category="interaction",
        ),
        _fact(
            ("Saving Stephanie on Map 34 → {item:19}", "第34章の救出・保護と{item:19}の贈り物", "Cứu Stephanie ở Màn 34 → Tặng {item:19} cho Runan"),
            (
                "On Map 34 (BM17), have {char:1} speak to {char:76} instead of defeating her in battle so {char:73} can escort her safely to {char:47}. After Map 36, {char:76} apologizes to {char:1} and presents him with her father {char:79}’s sword {item:19} (+7 MAG/MDEF while equipped).",
                "第34章に出撃する{char:76}を撃破せず{char:1}で話しかけて保護すると{char:73}の案内で{char:47}のもとへ合流します。第36章クリア後、{char:1}と和解した彼女から亡父{char:79}の剣{item:19}（装備中MDEF+7）が贈られます。",
                "Ở Màn 34 (BM17), cho {char:1} nói chuyện cứu {char:76} thay vì đánh bại cô để {char:73} hộ tống cô về gặp {char:47}. Sau Màn 36, {char:76} xin lỗi {char:1} và trao lại thanh {item:19} (+7 MAG/Kháng phép) từng thuộc về cha cô {char:79}.",
            ),
            "MG1_GEVMSG17",
            64,
        ),
    ],
    169: [
        _fact(
            ("Map 26A/B Confrontation vs Former Liege Runan", "第26章 主君リュナンとの対峙会話", "Đối mặt chủ cũ Runan ở Màn 26"),
            (
                "Facing his betrayed lord {char:1} in Castle Razelia triggers a sharp rebuke as {char:1} disowns him outright.",
                "第26章ラゼリア戦でかつて仕えた{char:1}と対峙すると、裏切りを断罪する専用の戦闘会話が発生します。",
                "Khi đối mặt chủ cũ {char:1} tại thành Razelia ở Màn 26, kẻ phản bội {char:169} bị {char:1} thẳng thừng cự tuyệt trong màn thoại riêng.",
            ),
            "MB1_MB18",
            8,
            category="interaction",
        ),
    ],
    155: [
        _fact(
            ("Map 23 Salia Liberation Vengeance Clash vs Lionheart", "第23章 ライオンハートとの因縁の対決会話", "Quyết đấu định mệnh với Lionheart ở Màn 23"),
            (
                "Facing {char:25} at Old Castle Salia in Map 23 triggers a bitter confrontation settling 15 years of Salian betrayal.",
                "第23章サリア古城で{char:25}と交戦すると、15年間に及ぶ簒奪の罪を問う専用の戦闘会話が発生します。",
                "Khi giao chiến với {char:25} ở Thành cổ Salia Màn 23, cả hai kích hoạt đoạn đối thoại quyết liệt khép lại 15 năm phản quốc.",
            ),
            "MB1_MB122",
            8,
            category="interaction",
        ),
    ],
    39: [
        _fact(
            ("Exclusive Verje Pick 1 Gift: {item:117}", "ヴェルジェ第1選択限定：{item:117}", "Quà độc quyền Chọn 1 tại Verje: {item:117}"),
            (
                "Choosing {char:39} in Marlon’s First Verje Army Pick is the only way {char:65} obtains the unique Defense Staff {item:117} (halves incoming damage) at the end of Map 2 once {char:8} and {char:65} complete the village elder visits.",
                "第2章後のヴェルジェ第1選択で{char:39}を仲間にした時のみ、第2章の村長・民家訪問条件と合わせて{char:65}が被ダメージ半減の専用杖{item:117}を入手できます。",
                "Chỉ khi chọn {char:39} làm đồng đội đầu tiên ở Verje (kết hợp cho {char:8} và {char:65} thăm nhà trưởng làng ở Màn 2), {char:65} mới nhận được cây gậy phòng ngự độc nhất {item:117} giảm một nửa sát thương.",
            ),
            "MG1_GEVMSG10",
            65616,
        ),
    ],
    43: [
        _fact(
            ("Essential Key to Keep {char:3} & {char:31}", "{char:3}＆{char:31}の離脱を防ぐ必須キーマン", "Chìa khóa giữ lại cả {char:3} & {char:31}"),
            (
                "Recruiting {char:43} during either Verje pick is mandatory for the true {char:31} ending: when {char:31} asks {char:3} to leave the army in Split 3, {char:43} steps in as her elder brother and convinces both {char:31} and {char:3} to stay permanently.",
                "第1・第2選択で{char:43}を仲間にしていると、第3回編成で妹{char:31}が{char:3}に軍を去るよう求めた際に仲裁役として登場し、二人とも正式に自軍へ残すことができます。",
                "Tuyển {char:43} ở Đợt chọn 1 hoặc 2 tại Verje là điều kiện bắt buộc để giữ cặp đôi {char:31} – {char:3}: ở Đợt chia quân 3, anh trai {char:43} sẽ ra mặt khuyên giải giúp cả hai ở lại vĩnh viễn.",
            ),
            "MG1_GEVMSG66",
            189,
        ),
    ],
    70: [
        _fact(
            ("Mutually Exclusive vs {char:31} (Map 25 House 7, 22)", "第25章民家(7, 22) {char:31}との二者択一", "Tuyển chọn Màn 25: Đối lập với {char:31}"),
            (
                "If you did NOT complete {char:31}’s multi-map Verje secret chain, visiting Map 25 house (7, 22) with {char:3} recruits young archer {char:70} instead — it is impossible to recruit both {char:70} and {char:31} in a single run.",
                "{char:31}の隠し加入イベントを満たしていない場合、第25章の民家(7, 22)を{char:3}で訪れると代わりに{char:70}が加入します（同一プレイでの両立は不可）。",
                "Nếu không làm chuỗi sự kiện {char:31}, cho {char:3} ghé nhà (7, 22) ở Màn 25 sẽ thu phục nữ cung thủ {char:70} thay thế — không thể có cả {char:70} và {char:31} trong cùng một lượt chơi.",
            ),
            "MB1_MB37",
            5,
        ),
    ],
    53: [
        _fact(
            ("Blaad Theater Event & Thief Trio", "ブラード劇場イベント＆盗賊団トリオ", "Sự kiện Nhà hát Blaad & Bộ ba Đạo tặc"),
            (
                "Recruiting {char:53}, {char:29}, {char:85}, and {char:75} before liberating Blaad and Split 2 unlocks the comedic Blaad Theater kidnapping escape scene in the capital.",
                "ブラード解放・第2回編成前に{char:53}・{char:29}・{char:85}・{char:75}を揃えておくと、劇場の怪しい男をめぐるブラード劇場イベントを見ることができます。",
                "Thu phục đủ {char:53}, {char:29}, {char:85} và {char:75} trước khi giải phóng Blaad và Đợt chia quân 2 sẽ mở khóa hoạt cảnh hài tại Nhà hát Blaad.",
            ),
            "MG1_GEVMSG64",
            174,
        ),
    ],
    29: [
        _fact(
            ("Blaad Theater Event Co-Star", "ブラード劇場イベント＆ユニとの絆", "Đồng hành Sự kiện Nhà hát Blaad"),
            (
                "Appears alongside {char:53} and {char:37} in the secret Blaad Theater event when {char:53}, {char:29}, {char:85}, and {char:75} are recruited before Split 2.",
                "第2回編成前に{char:53}・{char:29}・{char:85}・{char:75}が加入していると発生するブラード劇場イベントで{char:53}を案じて駆けつけます。",
                "Cùng {char:53} và {char:37} góp mặt trong sự kiện ẩn Nhà hát Blaad nếu chiêu mộ đủ {char:53}, {char:29}, {char:85} và {char:75} trước Đợt chia quân 2.",
            ),
            "MG1_GEVMSG64",
            174,
        ),
    ],
    75: [
        _fact(
            ("Blaad Theater Singer & {item:120} Carrier", "ブラード劇場イベント＆{item:120}の使い手", "Ca sĩ Nhà hát Blaad & Chủ nhân {item:120}"),
            (
                "Recruiting {char:75} on Map 20 alongside {char:53}, {char:29}, and {char:85} triggers the Blaad Theater side event before Split 2; she also provides valuable {item:120} (+5 ATK) and Singing buffs.",
                "第2回編成前に{char:53}・{char:29}・{char:85}らと共に在籍しているとブラード劇場イベントが発生。固有の「うた」や{item:120}による味方強化で活躍します。",
                "Chiêu mộ {char:75} ở Màn 20 cùng {char:53}, {char:29}, {char:85} trước Đợt chia quân 2 sẽ kích hoạt sự kiện Nhà hát Blaad; cô còn sở hữu gậy {item:120} (+5 ATK) rất hữu dụng.",
            ),
            "MG1_GEVMSG64",
            177,
        ),
    ],
    17: [
        _fact(
            ("First Woodshooter Recruited by {char:8} on Map 7", "第7章 {char:8}で説得できる最初のシューター", "Pháo thủ đầu tiên được {char:8} thu phục ở Màn 7"),
            (
                "Stationed in the southeast corner of Map 7 (BM07); deploy his old pal {char:8} and have him walk over to recruit {char:17} cleanly — otherwise you risk losing him to counterattacks.",
                "第7章の南東に配置されており、旧友{char:8}を出撃させて話しかけることで自軍初のシューターとして安全に仲間に加えられます。",
                "Đóng quân ở góc đông nam Màn 7 (BM07); hãy ra quân người bạn cũ {char:8} đến bắt chuyện để thu phục pháo thủ Woodshooter đầu tiên của quân đội.",
            ),
            "MB1_MB6",
            3,
        ),
    ],
    146: [
        _fact(
            ("Innate Mug Skill & Arena Restriction", "固有スキル「強盗」と闘技場出禁ルール", "Kỹ năng Cướp đồ (Mug) & Lệnh cấm Đấu trường"),
            (
                "Thanks to his innate Mug skill, {char:146} automatically strips unused items from foes he defeats — though any thief/bandit unit with Mug ({char:146} and {char:32}) is barred from entering Arenas.",
                "「強盗」スキルにより撃破した敵の所持品を丸ごと奪える反面、ゲーム仕様により{char:146}や{char:32}は各地の闘技場へ出場できません。",
                "Nhờ kỹ năng Mug bẩm sinh, {char:146} tự động cướp trang bị của kẻ địch bị anh hạ gục — bù lại các đơn vị có Mug ({char:146} và {char:32}) bị cấm tham gia Đấu trường.",
            ),
        ),
    ],
    11: [
        _fact(
            ("Second Verje Pick Spear Knight Option", "ヴェルジェ第2選択での槍騎兵候補", "Lựa chọn Thương Kỵ ở Đợt tuyển Verje 2"),
            (
                "Added alongside {char:16}, {char:39}, and {char:43} at Marlon’s Second Verje Army Pick as a balanced spearman alternative if you already skipped {char:43}’s {char:31} chain.",
                "ヴェルジェ第2選択から候補に加わるランスナイト。{char:43}を経由する{char:31}ルートを取らない編成での堅実な前衛候補となります。",
                "Xuất hiện thêm trong Đợt tuyển quân Verje 2 bên cạnh {char:16}, {char:39} và {char:43} — phương án Thương Kỵ cân bằng nếu bạn không theo chuỗi thu phục {char:31}.",
            ),
        ),
    ],
}


def extract_notable_quotes(
    ch: dict[str, Any],
    dlg_files_dir: Path,
    dlg_cache: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Extract 1-3 aligned, clean tri-lingual notable quotes spoken by this character."""
    cid = ch["id"]
    refs = ch.get("dialogueRefs") or []
    if not refs:
        return []

    candidates: list[tuple[int, int, str, int, dict[str, str], dict[str, str]]] = []
    seen_scene_keys: set[tuple[str, int]] = set()

    for ref in refs:
        fid = str(ref.get("fileId") or "")
        if not fid:
            continue
        if fid not in dlg_cache:
            fpath = dlg_files_dir / f"{fid}.json"
            if not fpath.exists():
                dlg_cache[fid] = {}
            else:
                dlg_cache[fid] = json.loads(fpath.read_text("utf-8"))
        ddata = dlg_cache[fid]
        if not ddata:
            continue
        file_title = ddata.get("title") or {"en": fid, "ja": fid, "vi": fid}
        is_mb = 0 if str(ddata.get("category") or "").upper() == "MB1" else 1

        for ent in ddata.get("entries") or []:
            sid = int(ent.get("recordId") or ent.get("index") or 0)
            for tr in ent.get("turns") or []:
                if tr.get("speakerCharId") != cid:
                    continue
                txt = tr.get("text") or {}
                en_q = _clean_quote_text(txt.get("en", ""))
                ja_q = _clean_quote_text(txt.get("ja", ""))
                vi_q = _clean_quote_text(txt.get("vi", ""))
                if not (en_q and ja_q and vi_q):
                    continue
                if len(en_q) < 24 or len(en_q) > 220:
                    continue
                if any(tok in en_q for tok in ("□", "[G:", "http", "POINTER", "//")):
                    continue
                if re.fullmatch(r"[\W\d.!?…\-]+", en_q):
                    continue
                if (fid, sid) in seen_scene_keys:
                    continue
                seen_scene_keys.add((fid, sid))
                # Prefer mid-length expressive story lines (45..160 chars) in MB1 over terse combat yells
                ideal_penalty = abs(len(en_q) - 95)
                candidates.append((is_mb, ideal_penalty, fid, sid, file_title, {"en": en_q, "ja": ja_q, "vi": vi_q}))
                break

    candidates.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    quotes: list[dict[str, Any]] = []
    for _is_mb, _pen, fid, sid, ftitle, qtxt in candidates[:3]:
        quotes.append(
            {
                "fileId": fid,
                "sceneId": sid,
                "context": {
                    "en": f"{ftitle.get('en', fid)} — Scene #{sid}",
                    "ja": f"{ftitle.get('ja', fid)} — シーン #{sid}",
                    "vi": f"{ftitle.get('vi', fid)} — Cảnh #{sid}",
                },
                "text": qtxt,
            }
        )
    return quotes


def attach_character_lore(
    characters: list[dict[str, Any]],
    class_by_id: dict[int, dict[str, Any]],
    dlg_files_dir: Path,
) -> tuple[int, int]:
    """Populate rich tri-lingual lore + notableQuotes on every character (268/268)."""
    dlg_cache: dict[str, dict[str, Any]] = {}
    quote_chars = 0
    total_quotes = 0
    for ch in characters:
        cid = ch["id"]
        if cid in PLAYABLE_LORE:
            orig_t, role_t, bio_t, arc_t, end_t = PLAYABLE_LORE[cid]
            base = {
                "origin": {"en": orig_t[0], "ja": orig_t[1], "vi": orig_t[2]},
                "roleSummary": {"en": role_t[0], "ja": role_t[1], "vi": role_t[2]},
                "biography": {"en": bio_t[0], "ja": bio_t[1], "vi": bio_t[2]},
                "storyArc": {"en": arc_t[0], "ja": arc_t[1], "vi": arc_t[2]},
                "endingNote": {"en": end_t[0], "ja": end_t[1], "vi": end_t[2]} if end_t else None,
            }
        elif cid in STORY_BOSS_LORE:
            base = STORY_BOSS_LORE[cid]
        else:
            base = _build_generic_or_minor_lore(ch, class_by_id)

        quotes = extract_notable_quotes(ch, dlg_files_dir, dlg_cache)
        if quotes:
            quote_chars += 1
            total_quotes += len(quotes)

        facts = CHARACTER_FACTS.get(cid)
        lore_obj: dict[str, Any] = {
            "origin": base["origin"],
            "roleSummary": base["roleSummary"],
            "biography": base["biography"],
            "storyArc": base["storyArc"],
            "endingNote": base.get("endingNote"),
            "notableQuotes": quotes,
        }
        if facts:
            lore_obj["facts"] = facts
        ch["lore"] = lore_obj
    return quote_chars, total_quotes


def sync_character_facts(chars_path: Path) -> tuple[int, int, int]:
    """Sync CHARACTER_FACTS directly into static/data/characters.json without altering other fields."""
    chars = json.loads(chars_path.read_text("utf-8"))
    chars_with_facts = 0
    total_facts = 0
    total_interactions = 0
    for ch in chars:
        cid = int(ch["id"])
        lore_obj = ch.setdefault("lore", {})
        facts = CHARACTER_FACTS.get(cid)
        if facts:
            lore_obj["facts"] = facts
            chars_with_facts += 1
            total_facts += sum(1 for f in facts if f.get("category") != "interaction")
            total_interactions += sum(1 for f in facts if f.get("category") == "interaction")
        else:
            lore_obj.pop("facts", None)
    chars_path.write_text(json.dumps(chars, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return chars_with_facts, total_facts, total_interactions


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="TRS character lore utilities")
    parser.add_argument("--sync-facts", type=Path, help="Sync CHARACTER_FACTS into characters.json")
    args = parser.parse_args()
    if args.sync_facts:
        c_cnt, f_cnt, i_cnt = sync_character_facts(args.sync_facts)
        print(f"Synced facts into {args.sync_facts}: {c_cnt} characters ({f_cnt} facts, {i_cnt} interactions)")

