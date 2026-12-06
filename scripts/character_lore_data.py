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
        ("Verje / Kingdom of Welt", "ヴェルジェ", "Verje / Vương quốc Welt"),
        ("Apprentice Wind Mage & Grandson of Eisenbach", "アイゼンバッハ司祭の孫・見習い魔道士", "Pháp sư gió tập sự & Cháu của Tư tế Eisenbach"),
        (
            "Grandson and apprentice of Bishop Eisenbach of the Mars Shrine in Verje. Though inexperienced and timid at first, he carries his grandfather's cherished Sylphid wind tome into battle after tragedy strikes the temple.",
            "ヴェルジェのマルス神殿を預かるアイゼンバッハ司祭の孫にして弟子。気弱な少年ながら、神殿に迫る悲劇を前に祖父から託された風の聖書シルフィードを手に立ち上がる。",
            "Cháu trai và đệ tử của Tư tế trưởng Eisenbach tại Thần điện Mars vùng Verje. Dù ban đầu còn rụt rè, cậu đã kế thừa cuốn ma pháp gió Sylphid sau biến cố tại thần điện."
        ),
        (
            "Joins alongside Zieg on Turn 1 of Map 5 when Dagon's imperial forces storm Eisenbach's shrine.",
            "第5章1ターン目にジークと共に加入。祖父アイゼンバッハの想いを継ぎ、魔道ユニットとして成長していく。",
            "Gia nhập ở Lượt 1 Chương 5 cùng Zieg khi quân Dagon tấn công Thần điện Mars."
        ),
        (
            "Succeeds Eisenbach as steward of Verje's shrine and becomes a renowned scholar of wind magic.",
            "戦後は祖父の後を継いでヴェルジェの神殿を守り、高名な風魔道士として慕われた。",
            "Kế nhiệm ông nội trông coi thần điện tại Verje và trở thành bậc hiền triết ma pháp gió nổi danh."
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
        ("Taurus / Reeve Border", "トーラス周辺", "Vùng biên giới Taurus"),
        ("Crimson-Haired Swordswoman Seeking Vengeance", "赤い髪の女剣士", "Nữ kiếm sĩ tóc đỏ tìm đường báo thù"),
        (
            "A solitary, fierce swordfighter roaming Welt while searching for the brigands who destroyed her life. Her fiery skill with a blade masks deep loyalty once she places trust in allies like Enteh and Vega.",
            "かつての仇を追いながらウェルトを放浪していた赤髪の女剣士。口数は少なく鋭い剣技を誇るが、エンテやヴェガとの交流を通じて次第に心を開いていく。",
            "Nữ kiếm sĩ tóc đỏ đơn độc lang bạt khắp Welt để truy tìm kẻ thù năm xưa. Đằng sau những đường kiếm sắc lạnh là trái tim trượng nghĩa khi tìm thấy đồng đội như Enteh và Vega."
        ),
        (
            "Joins Runan on Map 2 with Bartz and is mandatory for recruiting the deadly mercenary Vega in Map 4.",
            "第2章でバーツらと共に加入。第4章では強敵ヴェガを説得・仲間にするための必須キャラクターとなる。",
            "Gia nhập quân Runan ở Chương 2 cùng Bartz và là nhân vật bắt buộc để thuyết phục kiếm sĩ Vega tại Chương 4."
        ),
        (
            "Travels Lieberia as a wandering swordmaster, occasionally crossing blades with fellow duelists such as Vega and Yoda.",
            "戦後は旅の剣士として各地を巡り、ヴェガやヨーダら名だたる剣豪と剣を交えたという。",
            "Tiếp tục hành trình kiếm khách khắp Lieberia, đôi khi so tài cùng các cao thủ như Vega hay Yoda."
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
        ("Ambitious Spearman of Welt Palace", "ウェルト王宮の若き槍使い", "Thương binh trẻ đầy hoài bão của Hoàng cung Welt"),
        (
            "One of four palace retainers offered to Runan by Queen Liza after Map 1. Eager to prove himself beyond garrison drills, he wields lances on foot with surprising agility and dreams of rising to command.",
            "第1章クリア後にリーザ王妃から選べる4人の家臣の一人。単調な城番を抜け出し実戦で名を上げることを望む野心的な槍兵で、歩兵ながら高い機動力と成長力を誇る。",
            "Một trong bốn cận thần tại Hoàng cung Welt được Vương hậu Liza cử đi theo Runan. Ôm khát vọng lập công ngoài chiến trường, anh sử dụng thương thành thạo với tốc độ ấn tượng."
        ),
        (
            "Recruitable either during the First Pick at Welt Palace after Map 1 or at the later Second Pick interlude.",
            "第1章後のウェルト王宮（または第2回選択）で4名の中から1人として選択加入可能。",
            "Có thể chiêu mộ ở Lựa chọn Đầu tiên tại Hoàng cung Welt sau Chương 1 hoặc ở lần chọn thứ hai."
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
        ("Eager Young Knight of Welt", "ウェルトの若き新米騎士", "Tân binh Kỵ sĩ trẻ xứ Welt"),
        (
            "An untested yet astonishingly gifted squire serving Queen Liza at Welt Palace. Though mocked as green by veteran knights, his natural talent and elite growth allow him to blossom into the finest Gold Knight in the realm.",
            "ウェルト王宮の若き見習い騎士。当初は未熟と見なされていたが、「エリート」の資質による圧倒的な成長力を秘めており、鍛え上げれば大陸最強格のゴールドナイトへ大成する。",
            "Chàng cận vệ trẻ tuổi tại Hoàng cung Welt. Dù khởi đầu còn non nớt, cậu sở hữu thiên phú Elite hiếm có giúp thăng tiến vượt bậc thành Gold Knight hùng mạnh bậc nhất toàn game."
        ),
        (
            "One of the four First Pick candidates offered by Queen Liza after Map 1 at Welt Palace.",
            "第1章クリア後のウェルト王宮で選べる4名の有力候補の1人として加入。",
            "Là một trong bốn lựa chọn sáng giá nhất tại Hoàng cung Welt sau Chương 1."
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
            "Must be spared on both Map 4 and Map 6 before Mel speaks with him on Map 7 to secure his loyalty.",
            "第4章・第6章では倒さずに見逃す必要があり、第7章でメルが話しかけることで正式に仲間となる。",
            "Phải giữ mạng cho ông ở cả Chương 4 và Chương 6, rồi dùng Mel nói chuyện ở Chương 7 để thu phục."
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
        ("Daughter of Silva & Proud Knight of Brahd", "シルバの娘・ブラードの騎士", "Con gái của Silva & Nữ kỵ sĩ xứ Brahd"),
        (
            "Daughter of General Silva of Brahd and twin-spirited rival to Frau among the younger knights. Proud and eager to win her father's approval, she rides into Holmes's ranks alongside her friend Frau.",
            "ブラードの名将シルバの娘。フラウの良き友人にしてライバルであり、父に認められる一人前の騎士となるべくホームズ隊で奮闘する。",
            "Con gái của tướng Silva xứ Brahd và là bạn đồng môn của Frau. Kiêu hãnh và khao khát chứng tỏ bản thân trước cha, cô gia nhập Hải đoàn Holmes."
        ),
        (
            "Recruitable at Brahd Oasis in Map 15 by having Frau speak to her.",
            "第15章オアシスの街ブラードにて、フラウで話しかけることで仲間に加わる。",
            "Có thể chiêu mộ tại Ốc đảo Brahd ở Chương 15 khi cho Frau nói chuyện."
        ),
        (
            "Takes her rightful place among Brahd's chevaliers, carrying forward General Silva's proud legacy.",
            "戦後は父シルバの名誉を継ぎ、ブラード騎士団を牽引する一人前の騎士へと成長した。",
            "Tiếp bước danh tiếng của cha Silva, trở thành nữ kỵ sĩ trụ cột bảo vệ vùng Brahd."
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
            "A serene, scholarly bishop from Verje among the four retainers offered at Welt Palace. Bringing rare Defense/Enarmor support staves and steady healing, he stabilizes Runan's vanguard through punishing mid-game maps.",
            "ウェルト王宮の選択候補の中で唯一の司祭。「まもりの杖」などの希少な補助杖と安定した回復能力で、難所の続く中盤のリュナン軍を鉄壁に支える。",
            "Vị giám mục điềm đạm từ Verje trong bốn tùy tùng tại Hoàng cung Welt. Sở hữu cây gậy ★Enarmor tăng phòng thủ hiếm có, ông giúp đội hình Runan trụ vững qua nhiều ải khó."
        ),
        (
            "Select at the First Pick in Welt Palace (after Map 1) or Second Pick interlude to obtain him and his Defense Staff.",
            "第1章後（または第2回選択）のウェルト王宮で選択すると、貴重な「まもりの杖」と共に仲間にできる。",
            "Có thể chọn tại Hoàng cung Welt sau Chương 1 hoặc lần chọn thứ hai để nhận gậy ★Enarmor quý giá."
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
            "Automatically joins Runan's army on Turn 2 of Map 4 alongside Raffin.",
            "第4章2ターン目にラフィンと共にリュナン軍の援軍として自動加入する。",
            "Tự động gia nhập cùng Raffin ở Lượt 2 Chương 4."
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
            "A brooding, principled knight from Verje carrying quiet sorrow over his sister Letena's fate. Mastering axes on horseback and dismounted, he awaits a chance to confront the mercenaries who wronged his family.",
            "妹レティーナの身の上を案じ、静かな怒りを胸に秘めるヴェルジェの斧騎士。不遇の境遇からウェルト王宮に仕えており、やがて再会を誓う。",
            "Chàng kỵ sĩ rìu trầm tính xứ Verje luôn day dứt về tung tích em gái Letena. Dù trầm mặc ít nói, sức chiến đấu bền bỉ của anh giúp ích rất lớn trên tiền tuyến."
        ),
        (
            "Available during the Welt Palace First Pick (after Map 1) or Second Pick interlude.",
            "第1章後（または第2回選択）のウェルト王宮で4名の候補の中から選択して仲間にできる。",
            "Có mặt trong danh sách lựa chọn tại Hoàng cung Welt sau Chương 1 hoặc lần chọn thứ hai."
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
            "Available at Welt Palace (First or Second Pick); rewards a special +30 Crit bow if he visits Raquel's Map 4 house first.",
            "ウェルト王宮での選択加入候補。仲間にした状態で第4章(2,2)の民家を訪れると特別な弓を入手できる。",
            "Có thể chọn tại Hoàng cung Welt; kích hoạt quà tặng cung đặc biệt nếu ghé nhà Raquel ở Chương 4."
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
            "Joins automatically on Turn 2 of Map 4 together with Esther.",
            "第4章2ターン目にエステルと共にリュナン軍へ自動加入する。",
            "Tự động gia nhập ở Lượt 2 Chương 4 cùng Esther."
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
            "A timid yet resilient young girl sheltered by Bartz after escaping cruel slavers. Initially serving as a humble healer, she awakens her hidden talent as a Dancer after encountering an inspiring mentor in Town of Oaks.",
            "人攫いから逃げ出しバーツに保護された気弱な少女。序盤は回復役のシスターとして旅を共にするが、第14章オークスの街での出会いを経て仲間を再行動させる「踊り子」へと開花する。",
            "Cô gái nhút nhát được Bartz cứu thoát và bảo bọc. Khởi đầu là một nữ tu trị thương, nhưng biến cố tại Thị trấn Oaks (Chương 14) giúp cô thức tỉnh tài năng Vũ công tái lượt cho đồng đội."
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
        ("Zoa / Temple Guardians", "ゾーアの剣聖", "Kiếm thánh xứ Zoa"),
        ("Legendary Master Swordsman", "伝説の剣聖・ヨーダ", "Kiếm thánh huyền thoại"),
        (
            "An enigmatic, peerless Swordmaster revered across Zoa and Lieberia whose past ties back to Shigen's training and forgotten blades. Testing Holmes's resolve in Map 30, he lends his unmatched Astra/Luna skill to the final march.",
            "ゾーアに名を轟かせた伝説の剣聖であり、シゲンとも深い因縁を持つ孤高の達人。第30章でホームズの器量を見届けた後、老いてなお衰えぬ神業の剣を解放軍へと託す。",
            "Bậc thầy Kiếm thánh lừng danh khắp Zoa và Lieberia, mang mối liên hệ sâu xa với Shigen. Sau khi chứng kiến bản lĩnh của Holmes ở Chương 30, ông gia nhập góp sức cho chặng cuối."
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
        ("Kingdom of Leda", "レダ王国", "Vương quốc Leda"),
        ("Fierce Thunder Mage of Taurus", "雷の魔道士・エリシャ", "Nữ pháp sư Lôi hệ xứ Leda"),
        (
            "A sharp-witted, independent Thunder Mage from Leda who gets cornered inside the bandit-infested Taurus Caves while searching for clues about her homeland. Saved by Holmes and Samson, she blasts monsters apart with lightning.",
            "祖国レダの異変を調べる途上でトーラス洞窟の盗賊に襲われていた気丈な雷魔道士。ホームズとサムソンに救出された後、強力な雷魔法と毒舌でホームズ隊を支える。",
            "Nữ pháp sư Lôi hệ thông minh, sắc sảo từ xứ Leda bị vây hãm trong hang Taurus khi đang điều tra biến cố quê hương. Được Holmes và Samson cứu giúp, cô gia nhập làm hỏa lực phép chủ lực."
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
        ("Youngest of the Three Pegasus Sisters", "ペガサス三姉妹の末妹", "Cô em út trong Tam tỷ muội Thiên mã"),
        (
            "The determined youngest sister of Martel and Frau, separated from her family when Kranion's dark vanguard swept across the border. Reunited through her sisters' pleas, she transforms into a mighty Dragon Knight.",
            "マーテルとフラウの末妹。戦乱の中で姉たちと離れ離れとなっていたが、魔竜クラニオン戦での再会を通じて姉妹の絆を取り戻し、解放軍へと合流する。",
            "Em út trong ba chị em Thiên mã cùng Martel và Frau, từng bị chia cắt trong chiến loạn. Nhờ tiếng gọi của hai chị gái ở trận Kranion, cô trở lại chiến đấu như một Kỵ sĩ Rồng thiện chiến."
        ),
        (
            "Joins via Map 21 / Temple of Salia sibling encounter when Martel or Frau speaks with her.",
            "第21章またはサリアの神殿イベントにて、姉のマーテルやフラウとの再会を経て仲間となる。",
            "Gia nhập qua cuộc hội ngộ với chị gái Martel hoặc Frau ở Chương 21 / Thần điện Salia."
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
        "origin": {"en": "Duchy of Selba / Gerxel Cult", "ja": "セルバ公国／ガーゼル教団", "vi": "Công quốc Selba / Giáo phái Gerxel"},
        "roleSummary": {"en": "Lost Shaman of Lieberia, Lionheart's Betrothed", "ja": "セルバ領主レオンハートの許嫁・謎の祈祷師", "vi": "Pháp sư mất tích, hôn thê của Lionheart"},
        "biography": {
            "en": "The rightful lady and betrothed of Lionheart of Selba, Neyfa was abducted and raised within the Gerxel Cult as a vessel capable of controlling dark magic. Though she appears briefly on the Selba Plains and later in Barge, Holmes and Lionheart never manage to break her captivity before Guenchaos spirits her toward Canaan.",
            "ja": "セルバ領主レオンハートの許嫁でありながら幼少期にガーゼル教団へ連れ去られた悲劇の女性。セルバ草原やバルジで姿を見せるものの、救出は叶わずグエンカオスによってカナンの地へと連れ去られます。",
            "vi": "Là hôn thê của lãnh chúa Lionheart xứ Selba nhưng bị Giáo phái Gerxel bắt cóc làm vật chứa hắc ma pháp từ nhỏ. Dù thoáng xuất hiện tại thảo nguyên Selba và thành Barge, Holmes lẫn Lionheart đều lỡ nhịp giải cứu trước khi nàng bị Guenchaos đưa về Canaan.",
        },
        "storyArc": {
            "en": "Appears under guard in Map 17 (Selba Plains) and Map 36 (Barge); remains captive in Guenchaos's hands until the final climax.",
            "ja": "第17章セルバ草原・第36章バルジに登場し、最終決戦直前まで教団に幽閉されます。",
            "vi": "Xuất hiện ở Chương 17 (Thảo nguyên Selba) và Chương 36 (Barge); bị giam giữ cho tới cao trào cuối cùng.",
        },
        "endingNote": {
            "en": "After Gerxel's defeat, her lingering trace spurs Lionheart on a lifelong quest across the continent to reunite with her.",
            "ja": "邪神ガーゼル滅亡後も行方は定かではなく、レオンハートは生涯をかけて彼女を捜し続ける旅に出ます。",
            "vi": "Sau khi Gerxel sụp đổ, tung tích nàng thúc đẩy Lionheart dấn thân vào hành trình tìm kiếm suốt phần đời còn lại.",
        },
    },
    50: {
        "origin": {"en": "Town of Oaks, Free City-States", "ja": "自由都市オークス", "vi": "Thị trấn Oaks, Liên minh Tự do"},
        "roleSummary": {"en": "Corrupt Bishop & Secret Slave Trafficker of Oaks", "ja": "オークスを裏で操る堕落司祭", "vi": "Giám mục sa đọa buôn nô lệ ở Oaks"},
        "biography": {
            "en": "Posing as a devout clergyman in the town of Oaks, Eisenbach covertly traffics orphaned girls—including Enteh's sisterly friend Katri—to the Gerxel Cult and mercenary slavers. Holmes confronts him in Map 14 after exposing the town's secret auction ring.",
            "ja": "オークスの街で聖職者を装いながら、裏ではエンテやカトリら孤児をガーゼル教団や奴隷商へ売り渡していた偽善の司祭。第14章でホームズの怒りを買い討たれます。",
            "vi": "Đội lốt giáo sĩ mộ đạo tại thị trấn Oaks nhưng ngấm ngầm buôn bán trẻ mồ côi và thiếu nữ cho Giáo phái Gerxel. Hắn bị Holmes vạch trần và trừng trị tại Chương 14.",
        },
        "storyArc": {
            "en": "Map 14 (BM55) boss in the Town of Oaks alongside Sylphis and five Wyvern Knights.",
            "ja": "第14章（BM55）オークスの街のボス。",
            "vi": "Boss Chương 14 (BM55) tại thị trấn Oaks.",
        },
        "endingNote": None,
    },
    63: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Third Prince of Canaan & Black Dragon Knight Commander", "ja": "カナン第三王子・黒竜騎士団長", "vi": "Tam hoàng tử Canaan, Tổng chỉ huy Hắc Long Kỵ sĩ"},
        "biography": {
            "en": "The prideful yet deeply devoted youngest son of Emperor Bahanuk and younger brother of Barbarossa and Richard. Unbeknownst to Canaan's court, Julius loves Tia—whom Runan must guard—yet obeys the dark scheme to slay her to uphold his father's throne, leading his elite Wyvern Corps until the tragic clash at Barge Castle.",
            "ja": "バハヌーク帝の三男にして黒竜騎士団を率いる若き英雄。ランの守護対象であるティーエと心を通わせながらも、父帝とカナンへの忠義から彼女を討つ運命を選び、バルジ城の戦いで散る悲劇の敵将です。",
            "vi": "Tam hoàng tử kiêu hãnh của Canaan và thủ lĩnh Hắc Long Kỵ sĩ đoàn. Trớ trêu thay, Julius đem lòng yêu Tia—người được giao cho Runan bảo vệ—nhưng vẫn chọn gươm giáo vì phụ hoàng và vương triều, dẫn đến cái kết bi tráng tại thành Barge.",
        },
        "storyArc": {
            "en": "Recurring aerial rival in Maps 8, 22, 30, and decisive Map 35 (BM18) showdown; also fights Runan in Map 35 where Tia mourns him.",
            "ja": "第8章・第22章・第30章などで度々戦場へ現れ、第35章バルジ城の決戦でリュナン軍と雌雄を決します。",
            "vi": "Đối thủ xuyên suốt qua các Chương 8, 22, 30 và quyết chiến sinh tử tại thành Barge Chương 35 (BM18).",
        },
        "endingNote": None,
    },
    76: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Princess of Canaan & Sister to the Four Princes", "ja": "カナン王女", "vi": "Công chúa vương quốc Canaan"},
        "biography": {
            "en": "A gentle princess of the Canaan royal house whose lineage places her at the heart of the imperial succession crisis alongside Julius, Richard, and her brothers. She appears in court and event scenes surrounding Barge and Canaan's royal family.",
            "ja": "カナン王家の血を引く王女で、バハヌーク帝の子どもたちを巡る悲劇の陰で王宮の運命を見守る存在です。",
            "vi": "Công chúa hoàng gia Canaan, mang dòng máu hoàng tộc gắn liền với bi kịch tranh đoạt và sụp đổ của vương triều Bahanuk.",
        },
        "storyArc": {
            "en": "Story NPC in Canaan royal scenes during the Barge and Canaan Liberation chapters.",
            "ja": "バルジ・カナン解放戦の王宮イベントに登場します。",
            "vi": "Nhân vật cốt truyện trong các cảnh hoàng cung chiến dịch Canaan.",
        },
        "endingNote": None,
    },
    78: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Commander of the Red Dragon Knights & Julius's Confidante", "ja": "赤竜騎士団長・ジュリアスの忠臣", "vi": "Thống lĩnh Xích Long Kỵ sĩ, tâm phúc của Julius"},
        "biography": {
            "en": "A fierce Wyvern Knight fiercely loyal to Prince Julius, Theodora leads Canaan's Red Dragon wing and watches in quiet anguish as Julius marches toward doom over Tia. She stands guard with him at the gates of Barge in Map 35, ready to die beside her lord.",
            "ja": "ジュリアス王子に密かな想いと揺るぎない忠誠を捧げる赤竜騎士団の女将軍。ティーエとの愛に苦悩する主君を最後まで支え、第35章バルジ城で命を懸けて戦います。",
            "vi": "Nữ tướng Xích Long Kỵ sĩ hết mực trung thành và thầm thương Hoàng tử Julius. Nàng sát cánh bên chủ nhân tới tận trận tử chiến bảo vệ thành Barge ở Chương 35.",
        },
        "storyArc": {
            "en": "Co-boss beside Julius in Map 35 (BM18) — Julius.",
            "ja": "第35章（BM18）でジュリアスと共に立ちはだかります。",
            "vi": "Cùng Julius trấn giữ Chương 35 (BM18).",
        },
        "endingNote": None,
    },
    79: {
        "origin": {"en": "Kingdom of Canaan / Empire of Zemselia", "ja": "カナン王国／ゼムセリア帝国", "vi": "Canaan / Đế quốc Zemselia"},
        "roleSummary": {"en": "Royal Knight & Senior Imperial Officer", "ja": "王宮騎士・カナン高官", "vi": "Kỵ sĩ Hoàng gia, võ tướng Canaan"},
        "biography": {
            "en": "A proud senior Royal Knight serving Emperor Bahanuk and the Canaan high command during the continental war. Barker clashes with Runan's forces in royal court and defensive operations late in the campaign.",
            "ja": "バハヌーク帝に仕えるカナン王国の老練な王宮騎士。帝国・カナン間の動乱において王命に従い戦場へ赴きます。",
            "vi": "Kỵ sĩ Hoàng gia kỳ cựu phục vụ Hoàng đế Bahanuk trong hàng ngũ chỉ huy Canaan.",
        },
        "storyArc": {
            "en": "Story antagonist and late-game Royal Knight officer in the Canaan theatre.",
            "ja": "カナン戦線終盤のイベントおよび戦闘部隊に登場します。",
            "vi": "Nhân vật phản diện và tướng lĩnh xuất hiện ở tuyến Canaan cuối game.",
        },
        "endingNote": None,
    },
    80: {
        "origin": {"en": "Kingdom of Canaan / Dragon Knights", "ja": "カナン竜騎士団", "vi": "Long Kỵ sĩ đoàn Canaan"},
        "roleSummary": {"en": "Wyvern Knight & Rival Sky Captain", "ja": "カナン竜騎士・シオンの戦友", "vi": "Nữ Long Kỵ sĩ Canaan"},
        "biography": {
            "en": "A seasoned Wyvern Knight of Canaan deployed in aerial interception and border skirmishes, tied closely to the internal loyalties splitting the kingdom's dragon corps.",
            "ja": "カナン竜騎士団に所属する精鋭竜騎士。王国上空の防空戦や辺境戦線に関わります。",
            "vi": "Nữ Long Kỵ sĩ tinh nhuệ của Canaan tham gia phòng tuyến bầu trời và các sự kiện nội bộ quân đoàn rồng.",
        },
        "storyArc": {
            "en": "Appears in BM93 and dragon-corps story dialogues alongside Temujin.",
            "ja": "BM93および竜騎士関連の会話イベントに登場します。",
            "vi": "Xuất hiện tại BM93 và các đoạn thoại của kỵ sĩ rồng.",
        },
        "endingNote": None,
    },
    81: {
        "origin": {"en": "Eastern Borderlands / Selba", "ja": "東方辺境／セルバ", "vi": "Biên ải phương Đông / Selba"},
        "roleSummary": {"en": "Wandering Swordmaster & Vega/Shigen Event Rival", "ja": "孤高のソードマスター", "vi": "Kiếm thánh lang bạt"},
        "biography": {
            "en": "A formidable wandering Swordmaster encountered in special skirmish events and Canaan border duels, carrying fierce blade discipline and testing Runan's finest swordsmen.",
            "ja": "特殊戦（BM93）などで姿を見せる凄腕のソードマスター。剣の道を極めた強敵として一行の前に立ちはだかります。",
            "vi": "Kiếm thánh lừng danh xuất hiện tại trận đặc biệt BM93, đối thủ xứng tầm thách thức những kiếm sĩ mạnh nhất trong đoàn quân.",
        },
        "storyArc": {
            "en": "Boss/duelist in special map BM93 alongside Resshea.",
            "ja": "特殊マップBM93のボス級剣豪。",
            "vi": "Boss kiếm sĩ tại bản đồ đặc biệt BM93.",
        },
        "endingNote": None,
    },
    86: {
        "origin": {"en": "Grand Duchy of Welt / Pirates", "ja": "ウェルト公国周辺", "vi": "Vùng biển Đại công quốc Welt"},
        "roleSummary": {"en": "Legendary Masked Duelist / Arena & Story Alias", "ja": "伝説の仮面剣士エルコンドル", "vi": "Huyền thoại kiếm sĩ mặt nạ"},
        "biography": {
            "en": "A storied masked figure celebrated in songs and tall tales across Welt and Granada, often cited in lore and banter between mercenaries.",
            "ja": "ウェルトやグラナダ各地の酒場・伝説で語られる謎めいた人物。",
            "vi": "Nhân vật truyền kỳ thường được nhắc tới trong các câu chuyện và lời đồn dọc vùng Welt và Granada.",
        },
        "storyArc": {
            "en": "Background lore and character-table alias with no battle map spawn.",
            "ja": "背景設定上の存在であり直接の出撃マップはありません。",
            "vi": "Nhân vật thuộc phần truyền thuyết nền, không xuất chiến trực tiếp.",
        },
        "endingNote": None,
    },
    89: {
        "origin": {"en": "Kingdom of Salia", "ja": "サリア王国", "vi": "Vương quốc Salia"},
        "roleSummary": {"en": "Martyred King of Salia, Tia's Father", "ja": "サリア国王ダグネル（ティーエの父）", "vi": "Vua Dagnell xứ Salia, phụ thân của Tia"},
        "biography": {
            "en": "The noble ruler of Salia and father of Princess Tia and Queen Liza's court. When the Zemselian Empire and Gerxel Cult invaded Salia, King Dagnell was slain defending his realm, entrusting the Salian royal bloodline and the sacred dragon's secret to Runan and Holmes.",
            "ja": "サリア王国を治めていた気高き国王にしてティーエの父。ゼムセリア帝国とガーゼル教団の侵略に抗って命を落とし、王家の血脈と未来を次代へ託しました。",
            "vi": "Quân vương anh minh của vương quốc Salia và là phụ thân của Công chúa Tia. Ngài ngã xuống khi bảo vệ đất nước trước Đế quốc Zemselia và Giáo phái Gerxel, để lại sứ mệnh phục quốc cho hậu duệ.",
        },
        "storyArc": {
            "en": "Deceased backstory sovereign whose fall drives the Salia liberation and Tia's arc.",
            "ja": "物語開始前の悲劇の王としてサリア解放戦の背景を成します。",
            "vi": "Quốc vương quá cố làm nền tảng cho tuyến truyện giải phóng Salia của Tia.",
        },
        "endingNote": None,
    },
    90: {
        "origin": {"en": "Duchy of Barge / Zemselia", "ja": "バルジ／ゼムセリア", "vi": "Công quốc Barge / Zemselia"},
        "roleSummary": {"en": "Archival Noble Figure", "ja": "歴史設定人物", "vi": "Nhân vật lịch sử nền"},
        "biography": {
            "en": "Nietzsche sits in the royal backstory block alongside King Dagnell of Salia without an active battle unit record, preserving a historical or royal family reference in the ROM table.",
            "ja": "サリア王ダグネル付近の人物テーブルに置かれた歴史設定人物で、戦闘ユニットとしての登場はありません。",
            "vi": "Nhân vật nằm cạnh Quốc vương Dagnell trong bảng nhân vật lịch sử, giữ vai trò bối cảnh không trực tiếp xuất trận.",
        },
        "storyArc": {
            "en": "Archival backstory character slot.",
            "ja": "設定・歴史資料上の人物枠。",
            "vi": "Ô nhân vật bối cảnh lịch sử.",
        },
        "endingNote": None,
    },
    99: {
        "origin": {"en": "Tower of Morse", "ja": "モースの塔", "vi": "Tháp Morse"},
        "roleSummary": {"en": "Ancient Sorcerer of the Six-Story Tower of Morse", "ja": "モースの塔を築いた伝説の大魔道士", "vi": "Đại pháp sư cổ đại của Tháp Morse"},
        "biography": {
            "en": "The ancient archmage who erected the towering six-floor sanctuary of Morse across Lieberia, sealing monsters, trials of resurrection, and forbidden relics inside its dark halls for Holmes's expedition to brave.",
            "ja": "六層からなる試練の塔「モースの塔」を築き上げた太古の大魔道士。最深部には蘇生の秘法と魔物の試練が残されています。",
            "vi": "Đại pháp sư cổ đại đã dựng nên ngọn Tháp Morse sáu tầng chứa đầy quái vật, thánh tích bị phong ấn và bí thuật hồi sinh chờ đoàn quân Holmes chinh phục.",
        },
        "storyArc": {
            "en": "Namesake founder of the optional Tower of Morse dungeon explored by Holmes.",
            "ja": "ホームズ隊が挑む「モースの塔」に名を残す伝説の術者。",
            "vi": "Người sáng lập Tháp Morse, hầm ngục thử thách nổi tiếng ở tuyến Holmes.",
        },
        "endingNote": None,
    },
    100: {
        "origin": {"en": "Gerxel Cult / Kingdom of Salia", "ja": "ガーゼル教団／サリア占領軍", "vi": "Giáo phái Gerxel / Salia"},
        "roleSummary": {"en": "Shadow Bishop Guarding the Sacred Sword Salia", "ja": "聖剣サリアの聖地を穢す暗黒司祭", "vi": "Hắc giám mục chiếm giữ Thánh kiếm Salia"},
        "biography": {
            "en": "A cruel Shadow Bishop of the Gerxel Cult who desecrates the royal shrine of Salia in Map 33, summoning monsters and slaughtering faithful defenders until Runan breaches the temple to claim the Sacred Sword Salia.",
            "ja": "サリアの神殿を占拠したガーゼル教団の暗黒司祭。第33章で聖剣サリアの封印を守り、リュナン軍を闇の呪法と配下で迎え撃ちます。",
            "vi": "Hắc giám mục tàn nhẫn của Giáo phái Gerxel chiếm đóng thánh địa Salia tại Chương 33, ngăn cản Runan đoạt lại Thánh kiếm Salia.",
        },
        "storyArc": {
            "en": "Boss of Map 33 (BM30) — Sacred Sword Salia.",
            "ja": "第33章（BM30）「聖剣サリア」のボス。",
            "vi": "Boss Chương 33 (BM30) — Thánh kiếm Salia.",
        },
        "endingNote": None,
    },
    101: {
        "origin": {"en": "Gerxel Cult / Salia Ruins", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop of the Temple of Salia", "ja": "サリア神殿の守備暗黒司祭", "vi": "Hắc giám mục Đền thờ Salia"},
        "biography": {
            "en": "Commanding dark acolytes and undead legions within the outer Temple of Salia, Perishte defends the cult's foothold in Map 32 before Runan advances toward the Sacred Sword sanctuary.",
            "ja": "第32章サリア神殿でアンデッドと教団兵を率い、リュナン軍の進軍を阻む暗黒司祭です。",
            "vi": "Hắc giám mục chỉ huy tà tăng và quân bất tử canh giữ Đền thờ Salia ở Chương 32 trước khi Runan tiến vào nội điện.",
        },
        "storyArc": {
            "en": "Boss of Map 32 (BM78) — Temple of Salia.",
            "ja": "第32章（BM78）「サリア神殿」のボス。",
            "vi": "Boss Chương 32 (BM78) — Đền thờ Salia.",
        },
        "endingNote": None,
    },
    105: {
        "origin": {"en": "Mermel Caves", "ja": "メーメルの洞窟", "vi": "Hang động Mermel"},
        "roleSummary": {"en": "Ancient Arch Mogall Ruling Mermel Caves", "ja": "メーメルの洞窟に巣食う邪眼の主", "vi": "Chúa tể Ma nhãn tại Hang động Mermel"},
        "biography": {
            "en": "A monstrous Arch Mogall brooding in the lightless depths of Mermel Caves. In Map 16, it guards dark treasures and ambushes Holmes's party alongside hordes of cavern beasts.",
            "ja": "第16章メーメルの洞窟の深奥に棲む巨大なアークオープス。洞窟の魔物を統べ、侵入したホームズ隊に襲いかかります。",
            "vi": "Con Arch Mogall khổng lồ ngự trị tầng sâu Hang động Mermel, dẫn dắt bầy quái vật bóng tối phục kích đoàn quân Holmes ở Chương 16.",
        },
        "storyArc": {
            "en": "Boss of Map 16 (BM69) — Monsters from the Darkness / Mermel Caves.",
            "ja": "第16章（BM69）「闇よりの魔物／メーメルの洞窟」のボス。",
            "vi": "Boss Chương 16 (BM69) — Hang động Mermel.",
        },
        "endingNote": None,
    },
    115: {
        "origin": {"en": "Kingdom of Reeve", "ja": "リーベ王国", "vi": "Vương quốc Reeve"},
        "roleSummary": {"en": "Archival Noble / Reeve Reference", "ja": "リーベ関連人物枠", "vi": "Nhân vật nền xứ Reeve"},
        "biography": {
            "en": "Caluf is a background royal-court figure listed in the character table without a map spawn or combat portrait.",
            "ja": "人物テーブルに名を残す背景人物で、戦闘マップでの出撃はありません。",
            "vi": "Nhân vật bối cảnh ghi trong bảng nhân vật nhưng không xuất hiện trực tiếp trên bản đồ.",
        },
        "storyArc": {
            "en": "Story-table background name without battle map deployment.",
            "ja": "本編未出撃の設定人物。",
            "vi": "Nhân vật dữ liệu nền, không tham chiến.",
        },
        "endingNote": None,
    },
    116: {
        "origin": {"en": "Canaan / Zemselian Border", "ja": "カナン／ゼムセリア辺境", "vi": "Biên giới Canaan / Zemselia"},
        "roleSummary": {"en": "Desert Swordmaster Fighting Under Lentzenheimer", "ja": "砂嵐の砂漠で戦う剣豪", "vi": "Kiếm thánh phục vụ dưới trướng Lentzenheimer"},
        "biography": {
            "en": "A deadly Swordmaster stationed amid the scorching dunes of Map 25, Golgotha executes precision ambushes against Runan's desert march alongside Prince Lentzenheimer's forces.",
            "ja": "第25章「砂嵐」の砂漠戦に配された隻腕級の猛将ソードマスター。レンツェンハイマー軍の一翼としてリュナン軍を待ち受けます。",
            "vi": "Kiếm thánh tinh nhuệ án ngữ giữa bão cát Chương 25, sát cánh cùng Hoàng tử Lentzenheimer phục kích đoàn quân Runan.",
        },
        "storyArc": {
            "en": "Sub-boss Swordmaster in Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の強敵。",
            "vi": "Phó tướng Kiếm thánh tại Chương 25 (BM28).",
        },
        "endingNote": None,
    },
    122: {
        "origin": {"en": "County of Verje, Kingdom of Welt", "ja": "ウェルト王国・ヴェルジェ領", "vi": "Lãnh địa Verje, Vương quốc Welt"},
        "roleSummary": {"en": "Count of Verje & Leader of the Welt Liberation Army", "ja": "ヴェルジェ領主・ウェルト解放軍の重鎮", "vi": "Bá tước xứ Verje & Thủ lĩnh Quân Giải phóng Welt"},
        "biography": {
            "en": "Loyal eastern noble of the Kingdom of Welt and steadfast supporter of Queen Liza and Princess Sasha against Chancellor Codha's tyranny. Count Marlon gives Runan's exiles sanctuary at Verje after Map 1, forms the Verje–Welt Liberation Army, and invites Runan to recruit his first reinforcement knight (Narron, Lee, Ezekiel, or Luca) during the Welt Palace / Verje First Pick interlude.",
            "ja": "ウェルト王国東部の領主であり、宰相コッダの専横に抗うリーザ王妃とサーシャ王女の忠臣。第1章後にリュナン一行をヴェルジェへ迎え入れてウェルト解放軍を組織し、最初の志願兵選択（ナロン・リー・エゼキエル・ルカ）を仲介します。",
            "vi": "Quý tộc trung thành miền Đông Vương quốc Welt, hết lòng phò tá Vương hậu Liza và Công chúa Sasha chống lại tể tướng Codha. Bá tước Marlon tiếp đón đoàn quân Runan tại Verje sau Màn 1, lập Quân Giải phóng Welt và cho phép chọn một trong bốn tướng tiếp viện đầu tiên (Narron, Lee, Ezekiel hoặc Luca).",
        },
        "storyArc": {
            "en": "Key Welt allied NPC in Verje (Welt First Pick Interlude) and Welt liberation campaign.",
            "ja": "ウェルト王宮・ヴェルジェ最初の選択（インターミッション）ほか序盤の重要味方NPC。",
            "vi": "NPC đồng minh chủ chốt tại Verje (màn chọn tướng đầu tiên) và chiến dịch giải phóng Welt.",
        },
        "endingNote": None,
    },
    127: {
        "origin": {"en": "Kingdom of Salia / Imperial Vassals", "ja": "サリア／帝国側", "vi": "Salia / Phe Đế quốc"},
        "roleSummary": {"en": "Elite Swordmaster Guarding Gerxel's Inner Sanctum", "ja": "最終決戦の剣豪カティナ", "vi": "Nữ Kiếm thánh canh giữ nội điện Gerxel"},
        "biography": {
            "en": "A lethal Swordmaster stationed inside the Temple of Gerxel during Map 40. Katrina faces Runan and Holmes's combined liberation armies in the final battle against the Pretender God.",
            "ja": "最終章・ガーゼル神殿の決戦に立ちはだかる凄腕のソードマスター。邪神復活の儀式を守る精鋭として戦います。",
            "vi": "Nữ Kiếm thánh thiện chiến trấn giữ Thánh điện Gerxel ở Chương 40, đối đầu trực diện hai cánh quân Runan và Holmes trong trận chiến cuối cùng.",
        },
        "storyArc": {
            "en": "Final-map elite Swordmaster in Map 40 (BM27) — Evil God and Goddess.",
            "ja": "第40章（BM27）「邪神と女神」の精鋭ボス。",
            "vi": "Tướng tinh nhuệ Chương 40 (BM27) — Tà thần và Nữ thần.",
        },
        "endingNote": None,
    },
    129: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "First Prince of Canaan & Husband of Tia's Sister / Tia's Rival", "ja": "カナン第一王子リチャード", "vi": "Đại hoàng tử Canaan"},
        "biography": {
            "en": "Eldest son of Emperor Bahanuk and reluctant regent caught between Canaan's dark alliance with Zemselia and his love for his homeland. Though burdened by court intrigue and Gerxel's shadow over his brothers, Richard steps forward in the final war to confront the truth behind Canaan's ruin.",
            "ja": "バハヌーク帝の長男でありながら、父帝や弟たちと異なる立場でカナン王国の行く末に苦悩した第一王子。最終戦の場でも王家の責任と誇りを背負い続けます。",
            "vi": "Đại hoàng tử của Canaan, người anh cả luôn giằng xé trước dã tâm của phụ hoàng Bahanuk và bóng tối từ Zemselia. Đến trận cuối cùng, Richard vẫn đối diện trách nhiệm vương thất.",
        },
        "storyArc": {
            "en": "Story leader in Canaan political scenes and deployed ally/boss entry in Map 40 (BM27).",
            "ja": "カナン王宮の重要人物として物語を通じ登場し、最終章BM27にも名を連ねます。",
            "vi": "Nhân vật trọng yếu tuyến chính trị Canaan, góp mặt tới tận Chương 40 (BM27).",
        },
        "endingNote": None,
    },
    130: {
        "origin": {"en": "Kingdom of Salia / Razelia", "ja": "サリア王家／ラゼリア", "vi": "Hoàng tộc Salia / Razelia"},
        "roleSummary": {"en": "High Saint & Guardian of Ancient Bloodlines", "ja": "大聖女クラリス", "vi": "Đại Thánh nữ giữ bí mật cổ đại"},
        "biography": {
            "en": "A revered Saint holding deep knowledge of the four holy dragons—Rachis, Mousa, Neuron, and Kranion—as well as the lineage of Yutona's chosen maidens. Claris guides Runan, Enteh, and Tia through the sacred mysteries binding Lieberia.",
            "ja": "四聖竜とユトナの巫女たちにまつわる古代の真実を知る高潔な聖女。リュナンやエンテらに女神と邪神の秘密を解き明かします。",
            "vi": "Bậc Thánh nữ nắm giữ chân lý về Tứ Thánh Long và dòng máu các Vu nữ của Yutona, dẫn lối Runan, Enteh và Tia khám phá bí mật cổ xưa của Lieberia.",
        },
        "storyArc": {
            "en": "Pivotal lore Saint appearing in sacred-shrine dialogues and story pools across Acts 2–4.",
            "ja": "中盤〜終盤の神殿イベントで真実を語る重要人物。",
            "vi": "Nhân vật then chốt tiết lộ chân lý thần thoại trong các chương cuối.",
        },
        "endingNote": None,
    },
    131: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Black Paladin & Tragic Champion of Zemselia", "ja": "ゼムセリアの黒騎士シルヴァ", "vi": "Hắc Kỵ sĩ Silva xứ Zemselia"},
        "biography": {
            "en": "A formidable Black Paladin of Zemselia riding alongside Kranion's awakening at Map 21. Bound by knightly duty and dark military orders, Silva crosses lances with Runan's vanguard before the Demon Dragon's altar.",
            "ja": "第21章「魔竜クラニオン」にて黒き鎧を纏い立ちはだかるゼムセリアの騎士。邪竜覚醒の激戦区でリュナン軍を迎え撃ちます。",
            "vi": "Hắc Kỵ sĩ lừng danh của Zemselia xuất trận bảo vệ tế đàn thức tỉnh Ma Long Kranion tại Chương 21.",
        },
        "storyArc": {
            "en": "Major Black Paladin boss in Map 21 (BM102) — The Demon Dragon Kranion.",
            "ja": "第21章（BM102）「魔竜クラニオン」の主要ボス。",
            "vi": "Boss chủ chốt Chương 21 (BM102) — Ma Long Kranion.",
        },
        "endingNote": None,
    },
    132: {
        "origin": {"en": "Four Holy Dragons / Yutona Shrine", "ja": "聖神／ユトナの系譜", "vi": "Thánh thần / Truyền thuyết Yutona"},
        "roleSummary": {"en": "Ancient Goddess & Divine Counterpart to Gerxel", "ja": "光の女神ミラドナ", "vi": "Nữ thần Ánh sáng Miradona"},
        "biography": {
            "en": "A radiant divine figure manifested in the final clash against Gerxel at Map 40, holding the unique Goddess class and sacred starlight power capable of opposing the Pretender God's darkness.",
            "ja": "最終章「邪神と女神」の頂上決戦に関わる神秘の存在ミラドナ。邪神ガーゼルに対峙する女神の力を体現します。",
            "vi": "Hóa thân Thần nữ huyền bí mang lớp nhân vật Nữ thần độc nhất, đối trọng ánh sáng thiêng liêng trước Tà thần Gerxel trong trận chiến cuối ở Chương 40.",
        },
        "storyArc": {
            "en": "Divine figure linked to Map 40 (BM27) — Evil God and Goddess.",
            "ja": "第40章（BM27）「邪神と女神」の象徴的存在。",
            "vi": "Nhân vật thần thánh gắn với Chương 40 (BM27) — Tà thần và Nữ thần.",
        },
        "endingNote": None,
    },
    133: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Canaan Wyvern Knight & Frontier Commander", "ja": "カナン竜騎士シオン", "vi": "Long Kỵ sĩ tiền tuyến Xyon"},
        "biography": {
            "en": "An honorable Wyvern Knight commanding Canaan's frontier garrison in Map 20. Xyon clashes with Runan's vanguard as the Liberation Army pushes toward the imperial border.",
            "ja": "第20章「国境の攻防」を守備するカナン竜騎士団の隊長。解放軍との激しい国境戦を指揮します。",
            "vi": "Chỉ huy Long Kỵ sĩ trấn giữ biên giới Canaan ở Chương 20, trực tiếp giao chiến với tiên phong của Runan.",
        },
        "storyArc": {
            "en": "Boss of Map 20 (BM25) — Frontier Battle.",
            "ja": "第20章（BM25）「国境の攻防」のボス。",
            "vi": "Boss Chương 20 (BM25) — Chiến trận biên ải.",
        },
        "endingNote": None,
    },
    134: {
        "origin": {"en": "Kingdom of Canaan / Zemselia", "ja": "カナン竜騎士団", "vi": "Long Kỵ sĩ Canaan"},
        "roleSummary": {"en": "Wyvern Knight Reinforcement Captain", "ja": "カナン竜騎士団・増援隊長シャルラン", "vi": "Đội trưởng viện binh Long Kỵ sĩ"},
        "biography": {
            "en": "A flying captain leading Canaan's wyvern reinforcement wing in late-campaign engagements, swooping in to pressure Runan's flanks.",
            "ja": "終盤の増援竜騎士隊を率いて空から解放軍を挟撃するカナン軍将校。",
            "vi": "Sĩ quan chỉ huy phi đội viện binh rồng tấn công tập hậu quân giải phóng ở giai đoạn cuối chiến dịch.",
        },
        "storyArc": {
            "en": "Reinforcement Wyvern Knight commander in UDATAE90.",
            "ja": "増援部隊（UDATAE90）の指揮官。",
            "vi": "Chỉ huy quân tăng viện UDATAE90.",
        },
        "endingNote": None,
    },
    135: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Imperial General Executing the Ghost Operation", "ja": "帝国将軍プラエバ", "vi": "Tướng Đế quốc chỉ huy Chiến dịch Bóng ma"},
        "biography": {
            "en": "A cold, calculating Zemselian General who orchestrates the deceptive night maneuver in Map 26A—staging phantom decoys and heavy siege lines to trap Runan's army.",
            "ja": "第26章A「ゴースト作戦」を指揮する帝国将軍。偽装部隊と巧妙な包囲網でリュナン軍を翻弄します。",
            "vi": "Vị tướng mưu mô của Zemselia chỉ huy Chiến dịch Bóng ma ở Chương 26A, dùng quân giả và hỏa lực vây hãm quân Runan.",
        },
        "storyArc": {
            "en": "Boss of Map 26A (BM16) — Ghost Operation.",
            "ja": "第26章A（BM16）「ゴースト作戦」のボス。",
            "vi": "Boss Chương 26A (BM16) — Chiến dịch Bóng ma.",
        },
        "endingNote": None,
    },
    136: {
        "origin": {"en": "Empire of Zemselia / Imperial Fleet", "ja": "ゼムセリア帝国海軍", "vi": "Hải quân Đế quốc Zemselia"},
        "roleSummary": {"en": "Naval Commander at the Battle of Granada", "ja": "グラナダ海戦の帝国指揮官", "vi": "Chỉ huy hạm đội tại Hải chiến Granada"},
        "biography": {
            "en": "A hard-bitten Imperial Sergeant commanding boarding bridges and coastal artillery during the fierce sea battle off Granada in Map 28.",
            "ja": "第28章「グラナダの海戦」で帝国艦隊を指揮し、ホームズ艦隊の上陸を迎え撃つ指揮官。",
            "vi": "Chỉ huy lực lượng hải quân Đế quốc trong trận thủy chiến ác liệt tại vùng biển Granada ở Chương 28.",
        },
        "storyArc": {
            "en": "Boss of Map 28 (BM107) — The Naval Battle of Granada.",
            "ja": "第28章（BM107）「グラナダの海戦」のボス。",
            "vi": "Boss Chương 28 (BM107) — Hải chiến Granada.",
        },
        "endingNote": None,
    },
    137: {
        "origin": {"en": "Taurus Mountains, Welt", "ja": "ウェルト山岳地帯", "vi": "Vùng núi Taurus, Welt"},
        "roleSummary": {"en": "Mountain Bandit Chief Preying on Welt Villages", "ja": "山賊の頭目ヤーザム", "vi": "Thủ lĩnh sơn tặc vùng Welt"},
        "biography": {
            "en": "A ruthless brigand chieftain terrorizing Welt's frontier villages after the Kingdom's collapse. Yazam captures Enteh and blocks Runan's road in Map 2 until the liberation band storms his mountain gate.",
            "ja": "ウェルト動乱に乗じて村々を襲う山賊団の首領。第2章で砦に立てこもり、エンテ救出と討伐に駆け付けたリュナンに討たれます。",
            "vi": "Tên trùm sơn tặc lợi dụng thời loạn cướp phá làng mạc xứ Welt. Hắn cố thủ ở Chương 2 và bị đội quân non trẻ của Runan tiêu diệt.",
        },
        "storyArc": {
            "en": "Boss of Map 2 (BM02) — Subduing the Bandits.",
            "ja": "第2章（BM02）「山賊討伐」のボス。",
            "vi": "Boss Chương 2 (BM02) — Tiễu trừ sơn tặc.",
        },
        "endingNote": None,
    },
    138: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop & Guenchaos's Right Hand", "ja": "グエンカオスの腹心・暗黒司祭ダゴン", "vi": "Hắc giám mục, tâm phúc của Guenchaos"},
        "biography": {
            "en": "An obsessive high priest of the Gerxel Cult who executes Guenchaos's kidnappings of sacred maidens across Welt and Salia. Dagon corners Runan at the cliffside fortress in Map 5 while seeking Enteh's hidden lineage.",
            "ja": "教皇グエンカオスの側近としてユトナの巫女狩りを実行する冷酷な暗黒司祭。第5章「伝説を越えて」でリュナン軍の前に立ち塞がります。",
            "vi": "Hắc giám mục tàn ác, cánh tay phải của Guenchaos trong âm mưu săn lùng các Vu nữ Yutona. Hắn chặn đánh Runan ở Chương 5.",
        },
        "storyArc": {
            "en": "Boss of Map 5 (BM05) — Beyond the Legend.",
            "ja": "第5章（BM05）「伝説を越えて」のボス。",
            "vi": "Boss Chương 5 (BM05) — Vượt qua huyền thoại.",
        },
        "endingNote": None,
    },
    139: {
        "origin": {"en": "Gerxel Cult", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Supreme Pontiff of Gerxel & Primary Antagonist", "ja": "ガーゼル教団教皇グエンカオス", "vi": "Giáo hoàng tối cao Giáo phái Gerxel"},
        "biography": {
            "en": "The cunning, manipulative Pontiff of the Gerxel Cult pulling the strings behind Zemselia's invasion and Canaan's civil strife. Desperate to shatter the ancient seal and resurrect the Pretender God Gerxel using the blood of the four maidens, Guenchaos orchestrates tragedies across the entire continent until his final defeat in Map 40.",
            "ja": "ゼムセリア帝国とカナン王国を裏から操り、四人の巫女の力を奪って邪神ガーゼル復活を目論む教団最高指導者。物語全編を通じた最大の宿敵であり、第40章ガーゼル神殿で決着を迎えます。",
            "vi": "Kẻ chủ mưu tối cao giật dây Đế quốc Zemselia và cuộc chiến toàn lục địa nhằm cướp đoạt huyết thống bốn Vu nữ để hồi sinh Tà thần Gerxel. Guenchaos là đối thủ truyền kiếp từ Chương 5 tới tận trận chiến cuối Chương 40.",
        },
        "storyArc": {
            "en": "Main antagonist orchestrating the dark cult from Map 5 through the final confrontation in Map 40 (BM27).",
            "ja": "第5章から最終章（BM27）まで大陸の裏で暗躍し続ける最大の黒幕。",
            "vi": "Trùm phản diện xuyên suốt từ Chương 5 tới trận chiến cuối Chương 40 (BM27).",
        },
        "endingNote": None,
    },
    140: {
        "origin": {"en": "Grand Duchy of Welt (Usurper Faction)", "ja": "ウェルト公国（コッダ派）", "vi": "Đại công quốc Welt (Phe phản nghịch)"},
        "roleSummary": {"en": "Turncoat General Guarding the Welt River Crossing", "ja": "ドメス将軍", "vi": "Tướng phản bội trấn giữ bến sông Welt"},
        "biography": {
            "en": "A ruthless general serving Duke Codha's treasonous regime in Welt, Dommes commands heavy knights along the river fortifications in Map 6 to block Runan and Sasha from reaching the capital.",
            "ja": "コッダ公に組してウェルト王都への道を閉ざす将軍。第6章「川を越えて」の橋頭堡を守り、リュナンとサシャの前進を阻みます。",
            "vi": "Tướng dưới trướng Công tước Codha án ngữ phòng tuyến sông tại Chương 6 nhằm ngăn Runan và Công chúa Sasha trở về thủ đô Welt.",
        },
        "storyArc": {
            "en": "Boss of Map 6 (BM06) — Across the River.",
            "ja": "第6章（BM06）「川を越えて」のボス。",
            "vi": "Boss Chương 6 (BM06) — Vượt sông.",
        },
        "endingNote": None,
    },
    141: {
        "origin": {"en": "Grand Duchy of Welt", "ja": "ウェルト公国", "vi": "Đại công quốc Welt"},
        "roleSummary": {"en": "Treacherous Minister Who Usurped the Throne of Welt", "ja": "ウェルト公国の簒奪者コッダ公", "vi": "Công tước phản thần cướp ngôi xứ Welt"},
        "biography": {
            "en": "Duke Codha exploited King Raphael's prolonged absence to stage a coup in Welt with Zemselian backing, forcing Princess Sasha and Queen Liza into exile. Runan liberates the capital in Map 7, breaking Codha's tyranny.",
            "ja": "ゼムセリア帝国と通じ、国王ロファール不在の隙を突いてウェルトの政権を簒奪した逆臣。第7章「ウェルト解放」にてリュナンとサシャに王都を奪還され滅びます。",
            "vi": "Kẻ phản thần cấu kết với Đế quốc, lợi dụng lúc Quốc vương Raphael vắng mặt để đảo chính chiếm quyền xứ Welt, khiến Sasha và Hoàng hậu Liza phải lưu vong. Hắn bị lật đổ khi Runan giải phóng kinh thành ở Chương 7.",
        },
        "storyArc": {
            "en": "Primary Act 1 antagonist defeated in Map 7 (BM07) — Liberation of Welt.",
            "ja": "第1部ウェルト編の宿敵。第7章（BM07）「ウェルト解放」のボス。",
            "vi": "Phản diện chính Hồi 1, bị tiêu diệt ở Chương 7 (BM07) — Giải phóng Welt.",
        },
        "endingNote": None,
    },
    142: {
        "origin": {"en": "Grand Duchy of Welt", "ja": "ウェルト公国", "vi": "Đại công quốc Welt"},
        "roleSummary": {"en": "Bishop Complicit in Welt's Intrigue", "ja": "ウェルトの司祭レーニン", "vi": "Giám mục phe biến loạn ở Welt"},
        "biography": {
            "en": "A worldly Bishop tied to the Welt court crisis and early trial skirmishes, dispensing dark diplomacy alongside Codha's retainers.",
            "ja": "ウェルト動乱やトライアル部隊に名を連ねる司祭。",
            "vi": "Giám mục dính líu tới chính biến tại Welt và xuất hiện trong đội hình thử thách UDATAT10.",
        },
        "storyArc": {
            "en": "Story dialogue speaker and Bishop opponent in UDATAT10.",
            "ja": "ウェルト関連イベントおよびトライアルマップ（UDATAT10）に登場。",
            "vi": "Nhân vật đối thoại tuyến Welt và đội hình thử thách UDATAT10.",
        },
        "endingNote": None,
    },
    143: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Chivalrous Gold Paladin of Zemselia, Brother-in-Arms to Garo & Holmes", "ja": "帝国聖騎士エルンスト", "vi": "Thánh Kỵ sĩ Vàng của Đế quốc Zemselia"},
        "biography": {
            "en": "A deeply honorable Gold Paladin sworn to the Zemselian throne yet disgusted by Governor Pavlov's brutality against coastal towns. Despite holding an ancient bond with his fallen comrade and honoring chivalry above all, Ernst dies dutifully defending Map 10 under the black standard of his empire.",
            "ja": "非道な総督パブロフを軽蔑しながらも、祖国の騎士としての誇りと忠義を貫き通したゼムセリアの聖騎士。第10章「自由と正義」にて、自らの信念のままリュナン軍と全力で刃を交え散ります。",
            "vi": "Vị Thánh Kỵ sĩ Vàng đầy nghĩa khí của Zemselia. Dù khinh ghét sự tàn bạo của Tổng trấn Pavlov, Ernst vẫn giữ trọn lời thề trung quân, ngã xuống đầy bi tráng trong trận chiến Chương 10.",
        },
        "storyArc": {
            "en": "Noble tragic enemy boss of Map 10 (BM10) — Freedom and Justice.",
            "ja": "第10章（BM10）「自由と正義」における誇り高き宿敵ボス。",
            "vi": "Đối thủ bi tráng đầy nghĩa khí tại Chương 10 (BM10) — Tự do và Công lý.",
        },
        "endingNote": None,
    },
    144: {
        "origin": {"en": "Empire of Zemselia (Senay Garrison)", "ja": "ゼムセリア帝国・セネー占領軍", "vi": "Đế quốc Zemselia (Đồn trú Senay)"},
        "roleSummary": {"en": "Corrupt Duke Governing Senay", "ja": "セネー総督パブロフ", "vi": "Tổng trấn tham lam cai trị cảng Senay"},
        "biography": {
            "en": "The cowardly, cruel Zemselian governor ruling the occupied port of Senay with heavy taxes and terror. While forcing knights like Ernst to do his dirty work, Pavlov flees or falls when Runan breaks the Senay blockade in Map 10.",
            "ja": "占領下のセネーで圧政を敷く卑劣な帝国総督。高潔なエルンストを前線へ送り出しながら自らの保身を図り、第10章で敗北します。",
            "vi": "Tổng trấn hèn nhát và tàn bạo bóc lột dân chúng cảng Senay, đẩy những kỵ sĩ nghĩa khí như Ernst ra trận tuyến trước khi sụp đổ ở Chương 10.",
        },
        "storyArc": {
            "en": "Co-antagonist of Map 10 (BM10) — Freedom and Justice.",
            "ja": "第10章（BM10）「自由と正義」の占領軍総督。",
            "vi": "Tổng trấn phản diện tại Chương 10 (BM10).",
        },
        "endingNote": None,
    },
    145: {
        "origin": {"en": "Duchy of Selba / Canaan", "ja": "セルバ／カナン軍", "vi": "Selba / Quân Canaan"},
        "roleSummary": {"en": "Duke & Selba Plains Garrison Commander", "ja": "セルバ草原の支配者カーネル", "vi": "Công tước chỉ huy chiến tuyến Thảo nguyên Selba"},
        "biography": {
            "en": "A tyrannical noble commander holding Selba Plains in Map 17 alongside bandits and Canaan soldiers while keeping Neyfa under heavy watch until Holmes arrives to aid Lionheart.",
            "ja": "第17章セルバ草原でネイファの身柄を巡り戦うカナン・傭兵混成軍の指揮官。",
            "vi": "Tướng chỉ huy đồn trú kiểm soát Thảo nguyên Selba ở Chương 17, đối đầu trực diện liên quân Holmes và Lionheart.",
        },
        "storyArc": {
            "en": "Boss of Map 17 (BM11) — Warriors of the Plains / Selba Plains.",
            "ja": "第17章（BM11）「草原の勇者／セルバ草原」のボス。",
            "vi": "Boss Chương 17 (BM11) — Thảo nguyên Selba.",
        },
        "endingNote": None,
    },
    147: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Fourth Prince of Canaan & Mighty General of the Black Forest", "ja": "カナン第四王子・怪力の将バルバロッサ", "vi": "Tứ hoàng tử Canaan, Đại tướng Rừng Đen"},
        "biography": {
            "en": "Known for immense physical might and straightforward soldier's honor, Prince Barbarossa is the brother of Julius and Richard who commands the Black Forest blockade in Map 18. Trapped by Zemselian machinations, he falls defending his kingdom's border.",
            "ja": "バハヌーク帝の息子でジュリアスやリチャードの兄弟にあたる猛将。愚直なまでに武人としての誇りを貫き、第18章「黒い森」でリュナン軍と激突して戦死します。",
            "vi": "Tứ hoàng tử Canaan nổi danh với sức mạnh vô song và khí phách võ biền ngay thẳng. Ông chỉ huy phòng tuyến Rừng Đen ở Chương 18 và tử trận khi bảo vệ biên cương vương quốc.",
        },
        "storyArc": {
            "en": "Boss of Map 18 (BM12) — The Black Forest.",
            "ja": "第18章（BM12）「黒い森」のボス。",
            "vi": "Boss Chương 18 (BM12) — Rừng Đen.",
        },
        "endingNote": None,
    },
    148: {
        "origin": {"en": "Kingdom of Canaan / Frontier", "ja": "カナン王国国境軍", "vi": "Quân biên phòng Canaan"},
        "roleSummary": {"en": "Frontier Garrison Sergeant", "ja": "国境部隊長パイク", "vi": "Đội trưởng tiền đồn biên giới"},
        "biography": {
            "en": "An armored border officer serving under Xyon along Canaan's frontier defenses in Map 20, holding choke points with heavy lances.",
            "ja": "第20章「国境の攻防」でシオン隊の前衛を支えるカナン軍部隊長。",
            "vi": "Sĩ quan giáp binh bảo vệ cửa ngõ biên giới dưới quyền Xyon trong Chương 20.",
        },
        "storyArc": {
            "en": "Sub-boss officer in Map 20 (BM25) — Frontier Battle.",
            "ja": "第20章（BM25）「国境の攻防」の部隊長。",
            "vi": "Phó tướng tại Chương 20 (BM25).",
        },
        "endingNote": None,
    },
    150: {
        "origin": {"en": "Grand Duchy of Welt", "ja": "ウェルト公国", "vi": "Đại công quốc Welt"},
        "roleSummary": {"en": "Bronze Paladin Serving the Gram Usurpation", "ja": "ウェルト辺境守備騎士エリッツ", "vi": "Kỵ sĩ Đồng phục vụ phe cướp ngôi Welt"},
        "biography": {
            "en": "Commanding a cavalry and bow detachment in Map 3, Eritz guards the road out of Welt's frontier while Runan recruits Julia, Enteh, and Kreiss/Arkis.",
            "ja": "第3章「出会い」で街道を封鎖し、ウェルトを出立しようとするリュナン一行を阻む騎馬隊長。",
            "vi": "Chỉ huy đội kỵ binh chặn đường tiến quân của Runan tại Chương 3.",
        },
        "storyArc": {
            "en": "Boss of Map 3 (BM03) — The Encounter.",
            "ja": "第3章（BM03）「出会い」のボス。",
            "vi": "Boss Chương 3 (BM03) — Cuộc gặp gỡ.",
        },
        "endingNote": None,
    },
    151: {
        "origin": {"en": "Gerxel Cult / Selba Plains", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Bishop Guarding Selba Shrine", "ja": "セルバ平原の司祭メリサール", "vi": "Giám mục trấn giữ khu vực Selba"},
        "biography": {
            "en": "A dark-aligned Bishop operating on the Selba Plains in Map 17 alongside Carnell and Neyfa's captors.",
            "ja": "第17章セルバ草原に配置された教団側司祭。",
            "vi": "Giám mục phe địch phối hợp với Carnell trong trận chiến Thảo nguyên Selba Chương 17.",
        },
        "storyArc": {
            "en": "Sub-boss Bishop in Map 17 (BM11) — Selba Plains.",
            "ja": "第17章（BM11）の敵司祭。",
            "vi": "Phó tướng Giám mục tại Chương 17 (BM11).",
        },
        "endingNote": None,
    },
    152: {
        "origin": {"en": "Welt Borderland", "ja": "ウェルト辺境砦", "vi": "Pháo đài biên giới Welt"},
        "roleSummary": {"en": "Armor Knight Captain of Map 1", "ja": "第1章の重騎士ルース", "vi": "Kỵ sĩ Thiết giáp trấn giữ Chương 1"},
        "biography": {
            "en": "An armored garrison captain occupying the starting border fort of Welt in Map 1. Serving as Runan's very first boss battle, Russ falls when Kreiss, Arkis, and Garo breach the gate.",
            "ja": "第1章「ウェルト到着」の砦を守るアーマーナイト。リュナンにとって初陣の相手となる指揮官です。",
            "vi": "Đội trưởng Thiết giáp binh trấn giữ pháo đài đầu tiên tại Chương 1, đối thủ trùm mở màn hành trình của Runan.",
        },
        "storyArc": {
            "en": "First boss of the campaign in Map 1 (BM01) — Arrival at Welt.",
            "ja": "第1章（BM01）「ウェルト到着」の最初のボス。",
            "vi": "Boss đầu tiên của chiến dịch tại Chương 1 (BM01) — Đặt chân tới Welt.",
        },
        "endingNote": None,
    },
    154: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Imperial Commander Referenced in Army Rosters", "ja": "帝国将軍パイロン", "vi": "Tướng Đế quốc Pyron"},
        "biography": {
            "en": "Commander Pyron lends his name to the Imperial Pyron Corps active in mid-to-late continental campaigns.",
            "ja": "帝国軍「パイロン軍団」を率いる帝国将校として設定に名を連ねます。",
            "vi": "Vị tướng Đế quốc gắn tên với quân đoàn Pyron trong dữ liệu lực lượng Zemselia.",
        },
        "storyArc": {
            "en": "Commander figure of the Pyron Imperial Corps.",
            "ja": "パイロン軍団の指揮官枠。",
            "vi": "Nhân vật chỉ huy danh nghĩa quân đoàn Pyron.",
        },
        "endingNote": None,
    },
    155: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Duke & Sea-Serpent Commander of Senay Fortress", "ja": "セネー砦の猛将アハブ公", "vi": "Công tước chỉ huy pháo đài biển Senay"},
        "biography": {
            "en": "A fierce Zemselian noble holding the coastal fortress of Senay in Map 13, commanding pegasus knights and pirates to contest Holmes's fleet.",
            "ja": "第13章「セネーの海蛇」で沿岸砦を固め、ホームズ隊の前に立ちはだかる帝国公爵。",
            "vi": "Công tước Zemselia chỉ huy pháo đài ven biển Senay ở Chương 13, đối đầu trực diện hải đội Holmes.",
        },
        "storyArc": {
            "en": "Boss of Map 13 (BM106) — The Sea Serpent of Senay.",
            "ja": "第13章（BM106）「セネーの海蛇」のボス。",
            "vi": "Boss Chương 13 (BM106) — Hải xà thành Senay.",
        },
        "endingNote": None,
    },
    158: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "General Holding the Two Paths of Canaan", "ja": "第9章の敵将ケイモス", "vi": "Tướng trấn ải ngã rẽ Chương 9"},
        "biography": {
            "en": "A veteran General commanding armored Canaan knights at the mountain divide in Map 9, defending the eastern approach shortly before the first party split.",
            "ja": "第9章「ふたつの道」の要衝を守備し、リュナン軍の進路を塞ぐ重鎮将軍。",
            "vi": "Đại tướng dày dạn trấn giữ cửa ải phân nhánh Chương 9 trước đợt chia quân đầu tiên.",
        },
        "storyArc": {
            "en": "Boss of Map 9 (BM90) — Two Paths.",
            "ja": "第9章（BM90）「ふたつの道」のボス。",
            "vi": "Boss Chương 9 (BM90) — Hai ngả đường.",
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
        "origin": {"en": "Gerxel Cult / Taurus Caves", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop of the Taurus Underground", "ja": "トーラス洞窟の暗黒司祭クヌード", "vi": "Hắc giám mục Hang động Taurus"},
        "biography": {
            "en": "A fanatical Shadow Bishop leading cult summoners inside the dark Taurus Caves in Map 11, opposing Holmes's expedition.",
            "ja": "第11章「レダの魔導師／トーラスの洞窟」で暗黒魔法と召喚術を操る教団の司祭。",
            "vi": "Hắc giám mục cuồng tín chỉ huy triệu hồi sư trong Hang động Taurus ở Chương 11, chặn bước đoàn quân Holmes.",
        },
        "storyArc": {
            "en": "Boss of Map 11 (BM61) — The Mage of Leda / Taurus Caves.",
            "ja": "第11章（BM61）のボス。",
            "vi": "Boss Chương 11 (BM61) — Hang động Taurus.",
        },
        "endingNote": None,
    },
    162: {
        "origin": {"en": "Gerxel Cult / Canaan", "ja": "ガーゼル教団／カナン", "vi": "Giáo phái Gerxel / Canaan"},
        "roleSummary": {"en": "Dark Witch & Former Guardian/Captor Around Rishel and Maerchen", "ja": "暗黒の魔女カルラ", "vi": "Ma nữ Hắc ám Carla"},
        "biography": {
            "en": "A dangerous Dark Witch of the Gerxel Cult who wields black magic in Map 26B alongside Canaan's defenders, haunting the dark lineage secrets surrounding Rishel and the cult's bloodline experiments.",
            "ja": "「暗黒の魔女」の異名を持つガーゼル教団の魔女。第26章B「黒の御子」にて邪悪な呪法を操り、解放軍の前に立ち塞がります。",
            "vi": "Phù thủy hắc ám mang danh hiệu 'Ma nữ Hắc ám' của Giáo phái Gerxel, thống lĩnh ma thuật tà ác tại Chương 26B — Đứa con của Bóng tối.",
        },
        "storyArc": {
            "en": "Boss of Map 26B (BM19) — The Black Scion.",
            "ja": "第26章B（BM19）「黒の御子」のボス。",
            "vi": "Boss Chương 26B (BM19) — Hậu duệ Bóng tối.",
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
        "origin": {"en": "Gerxel Cult / Brahd", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Summoner Supporting Mars Harbor Defenders", "ja": "マルス港の召喚師ドルク", "vi": "Triệu hồi sư yểm trợ cảng Mars"},
        "biography": {
            "en": "A cult Summoner deployed alongside General Zepp at Mars Harbor in Map 12, reinforcing the garrison with summoned creatures.",
            "ja": "第12章「マルスの港」でゼップ将軍に同行し、魔物を呼び出す暗黒召喚師。",
            "vi": "Triệu hồi sư phối hợp cùng Tướng Zepp trấn giữ Cảng Mars trong Chương 12.",
        },
        "storyArc": {
            "en": "Sub-boss Summoner in Map 12 (BM65) — Mars Harbor.",
            "ja": "第12章（BM65）の敵召喚師。",
            "vi": "Phó tướng Triệu hồi sư Chương 12 (BM65).",
        },
        "endingNote": None,
    },
    168: {
        "origin": {"en": "Selba Plains", "ja": "セルバ草原", "vi": "Thảo nguyên Selba"},
        "roleSummary": {"en": "Bandit Chief Raiding Selba Plains", "ja": "セルバ草原の盗賊頭ポエム", "vi": "Thủ lĩnh phỉ cướp Thảo nguyên Selba"},
        "biography": {
            "en": "A opportunistic bandit chief leading mounted raiders across Selba Plains during the Map 17 battle.",
            "ja": "第17章セルバ草原の混乱に乗じて出現する馬賊・山賊の頭目。",
            "vi": "Thủ lĩnh thảo khấu hoành hành trên Thảo nguyên Selba ở Chương 17.",
        },
        "storyArc": {
            "en": "Sub-boss Chief in Map 17 (BM11) — Selba Plains.",
            "ja": "第17章（BM11）の盗賊頭。",
            "vi": "Phó tướng sơn tặc Chương 17 (BM11).",
        },
        "endingNote": None,
    },
    169: {
        "origin": {"en": "Empire of Zemselia (Mars Harbor)", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "General Occupying Mars Harbor", "ja": "マルス港の司令官ゼップ", "vi": "Tướng Đế quốc chiếm giữ Cảng Mars"},
        "biography": {
            "en": "The armored Zemselian General commanding the Mars Harbor garrison in Map 12. Defeated when Holmes and Attrom liberate the port from imperial control.",
            "ja": "第12章「ブラードの青年／マルスの港」の守備総督。ホームズとアトロムの前に敗北します。",
            "vi": "Tổng chỉ huy Đế quốc giữ cảng Mars ở Chương 12, bại trận trước cuộc tập kích của Holmes và Attrom.",
        },
        "storyArc": {
            "en": "Boss of Map 12 (BM65) — The Youth from Brahd / Mars Harbor.",
            "ja": "第12章（BM65）「ブラードの青年／マルスの港」のボス。",
            "vi": "Boss Chương 12 (BM65) — Cảng Mars.",
        },
        "endingNote": None,
    },
    170: {
        "origin": {"en": "Zemselian / Cult Vanguard", "ja": "竜騎士小隊", "vi": "Phi đội Long Kỵ sĩ"},
        "roleSummary": {"en": "Wyvern Knight Captain at Town of Oaks", "ja": "オークスの竜騎士シモン", "vi": "Đội trưởng Long Kỵ sĩ tại Oaks"},
        "biography": {
            "en": "Leader of the five Wyvern Knight brothers guarding Eisenbach in the Town of Oaks in Map 14, striking from the air with killer lances.",
            "ja": "第14章オークスの街で司祭エーゼンバッハを護衛する五人竜騎士部隊の筆頭。",
            "vi": "Thủ lĩnh năm anh em Long Kỵ sĩ hộ tống Giám mục Eisenbach trong trận chiến thị trấn Oaks Chương 14.",
        },
        "storyArc": {
            "en": "Aerial captain in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）の竜騎士隊長。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 14 (BM55).",
        },
        "endingNote": None,
    },
    171: {
        "origin": {"en": "Zemselian / Cult Vanguard", "ja": "竜騎士小隊", "vi": "Phi đội Long Kỵ sĩ"},
        "roleSummary": {"en": "Wyvern Knight Guarding Town of Oaks", "ja": "オークスの竜騎士アンデレ", "vi": "Long Kỵ sĩ tại Oaks"},
        "biography": {
            "en": "One of the five Wyvern Knight captains supporting Eisenbach above the roofs of Oaks in Map 14.",
            "ja": "第14章オークスの街でシモンらと連携してホームズ隊を襲う竜騎士の一人。",
            "vi": "Một trong năm thủ lĩnh Long Kỵ sĩ bảo vệ Eisenbach tại thị trấn Oaks Chương 14.",
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 14 (BM55).",
        },
        "endingNote": None,
    },
    172: {
        "origin": {"en": "Zemselian / Cult Vanguard", "ja": "竜騎士小隊", "vi": "Phi đội Long Kỵ sĩ"},
        "roleSummary": {"en": "Wyvern Knight Guarding Town of Oaks", "ja": "オークスの竜騎士ピリポ", "vi": "Long Kỵ sĩ tại Oaks"},
        "biography": {
            "en": "A Wyvern Knight captain of the Oaks aerial squadron protecting Eisenbach in Map 14.",
            "ja": "第14章オークスの街を守備する五人竜騎士部隊の一角。",
            "vi": "Thành viên phi đội năm Long Kỵ sĩ bảo vệ Eisenbach ở Chương 14.",
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 14 (BM55).",
        },
        "endingNote": None,
    },
    173: {
        "origin": {"en": "Zemselian / Cult Vanguard", "ja": "竜騎士小隊", "vi": "Phi đội Long Kỵ sĩ"},
        "roleSummary": {"en": "Wyvern Knight Guarding Town of Oaks", "ja": "オークスの竜騎士トマス", "vi": "Long Kỵ sĩ tại Oaks"},
        "biography": {
            "en": "One of the five aerial mercenaries hired to shield Eisenbach's slave ring at the Town of Oaks in Map 14.",
            "ja": "第14章オークスの街に出現する竜騎士隊長の一人。",
            "vi": "Một trong năm thủ lĩnh Long Kỵ sĩ đánh thuê canh gác thị trấn Oaks Chương 14.",
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 14 (BM55).",
        },
        "endingNote": None,
    },
    174: {
        "origin": {"en": "Zemselian / Cult Vanguard", "ja": "竜騎士小隊", "vi": "Phi đội Long Kỵ sĩ"},
        "roleSummary": {"en": "Wyvern Knight Guarding Town of Oaks", "ja": "オークスの竜騎士マルコ", "vi": "Long Kỵ sĩ tại Oaks"},
        "biography": {
            "en": "The fifth Wyvern Knight captain flying over the Town of Oaks in Map 14 to cover Eisenbach's escape.",
            "ja": "第14章オークスの街で他4名の竜騎士と共に空を駆ける指揮官。",
            "vi": "Long Kỵ sĩ thứ năm trong phi đội hộ vệ Eisenbach tại trận Oaks Chương 14.",
        },
        "storyArc": {
            "en": "Sub-boss Wyvern Knight in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）の竜騎士。",
            "vi": "Phó tướng Long Kỵ sĩ Chương 14 (BM55).",
        },
        "endingNote": None,
    },
    175: {
        "origin": {"en": "Empire of Zemselia", "ja": "ゼムセリア帝国", "vi": "Đế quốc Zemselia"},
        "roleSummary": {"en": "Crown Prince of the Zemselian Empire & Commander of the Imperial Army", "ja": "ゼムセリア帝国皇太子レンツェンハイマー", "vi": "Thái tử Đế quốc Zemselia"},
        "biography": {
            "en": "The ruthless Crown Prince of the Zemselian Empire who spearheads the invasion of Reeve and Canaan. In Map 25 (Desert Storm), Lentzenheimer takes personal command of the imperial desert host, unleashing overwhelming cavalry and bow knights against Runan's forces.",
            "ja": "リーベとカナンを蹂躙するゼムセリア帝国の冷酷な皇太子。第25章「砂嵐」では自ら帝国主力を率い、リュナン軍の進撃を食い止めんと激突します。",
            "vi": "Thái tử kiêu ngạo và tàn nhẫn của Đế quốc Zemselia, kẻ trực tiếp chỉ huy đại quân xâm lược Reeve và Canaan. Ngài thân chinh đối đầu Runan giữa bão cát Chương 25.",
        },
        "storyArc": {
            "en": "Primary Imperial Prince and boss of Map 25 (BM28) — Desert Storm.",
            "ja": "第25章（BM28）「砂嵐」の総大将。",
            "vi": "Tổng chỉ huy địch tại Chương 25 (BM28) — Bão sa mạc.",
        },
        "endingNote": None,
    },
    179: {
        "origin": {"en": "Kingdom of Canaan", "ja": "カナン王国", "vi": "Vương quốc Canaan"},
        "roleSummary": {"en": "Emperor of Canaan, Father of Richard, Aris, Julius & Barbarossa", "ja": "カナン皇帝バハヌーク", "vi": "Hoàng đế Bahanuk xứ Canaan"},
        "biography": {
            "en": "The aging Emperor of Canaan whose bitter submission to Zemselia and fear of the Dark Cult cost his sons their lives. Though once a proud monarch, Bahanuk's tragic political gambit plunges his dynasty and kingdom into ruin before the final awakening of Gerxel.",
            "ja": "カナン帝国を統べる老帝にしてリチャード・ジュリアス・バルバロッサらの父。ゼムセリアと教団の圧力の下で苦渋の決断を下し続け、一族の悲劇を見届けることになります。",
            "vi": "Hoàng đế già nua của Canaan, phụ hoàng của Richard, Julius và Barbarossa. Vì khuất phục trước Zemselia và Giáo phái Gerxel, ông gián tiếp đẩy các hoàng tử và cả vương triều vào bi kịch diệt vong.",
        },
        "storyArc": {
            "en": "Emperor of Canaan in Act 3–4 court scenes and event squad UDATAE74.",
            "ja": "第3〜4部のカナン王宮イベントに君臨する老皇帝。",
            "vi": "Hoàng đế Canaan trong các màn đối thoại chính trị Hồi 3–4.",
        },
        "endingNote": None,
    },
    238: {
        "origin": {"en": "Gerxel Cult / Final Sanctum", "ja": "ガーゼル教団", "vi": "Giáo phái Gerxel"},
        "roleSummary": {"en": "Shadow Bishop of Fading Life", "ja": "第38章の暗黒司祭バール", "vi": "Hắc giám mục Chương 38"},
        "biography": {
            "en": "A ruthless Shadow Bishop holding the approaches to the ancient ruins in Map 38 (Fading Life), sacrificing loyal cultists and monsters to buy time for Gerxel's revival.",
            "ja": "第38章「消えゆく命」でガーゼル教団の最前線を守り、儀式の時間を稼ぐ暗黒司祭。",
            "vi": "Hắc giám mục trấn giữ tiền đồn Chương 38 (Sinh mệnh lụi tàn), trì hoãn bước tiến của liên quân để nghi lễ hồi sinh Gerxel hoàn tất.",
        },
        "storyArc": {
            "en": "Boss/officer in Map 38 (BM32) — Fading Life.",
            "ja": "第38章（BM32）「消えゆく命」の敵将。",
            "vi": "Chỉ huy địch Chương 38 (BM32) — Sinh mệnh lụi tàn.",
        },
        "endingNote": None,
    },
    239: {
        "origin": {"en": "Gerxel Cult / Barge", "ja": "ガーゼル教団／バルジ", "vi": "Giáo phái Gerxel / Barge"},
        "roleSummary": {"en": "Sorcerer Overseeing Barge's Occult Conclave", "ja": "バルジの暗黒術師ネブカ", "vi": "Pháp sư tà thuật tại Barge"},
        "biography": {
            "en": "A calculating Sorcerer appearing in the tragic events of Map 36 (City of Love & Sorrow) around Barge, tied closely to Neyfa's captivity and the cult's dark sorceresses.",
            "ja": "第36章「愛と悲しみの街」に登場し、バルジで暗黒魔道と魔女部隊を統べる術者。",
            "vi": "Pháp sư hắc ám xuất hiện tại thành Barge Chương 36 — Thành phố của Yêu thương & Bi thương, liên quan tới nhóm phù thủy và vụ giam giữ Neyfa.",
        },
        "storyArc": {
            "en": "Key antagonist Sorcerer in Map 36 (BM29) — City of Love & Sorrow.",
            "ja": "第36章（BM29）「愛と悲しみの街」の主要人物。",
            "vi": "Nhân vật phản diện Chương 36 (BM29).",
        },
        "endingNote": None,
    },
    251: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Wind Dragon — One of the Four Holy Dragons", "ja": "四聖竜の一柱・風竜ラキス", "vi": "Phong Long Rachis — Một trong Tứ Thánh Long"},
        "biography": {
            "en": "One of the four ancient Holy Dragons alongside Mousa, Neuron, and Kranion who safeguarded Lieberia alongside Saint Yutona. Rachis wields tempestuous breath within the dragon mythos and appears as a mythic dragon encounter.",
            "ja": "ユトナと共に大地を守護した四聖竜の一柱、風を司る聖竜ラキス。",
            "vi": "Một trong Tứ Thánh Long cổ đại bên cạnh Mousa, Neuron và Kranion từng cùng Thánh nữ Yutona bảo hộ lục địa Lieberia.",
        },
        "storyArc": {
            "en": "Mythic Wind Dragon of the Four Holy Dragons lore; arena dragon entry in UDATAA12.",
            "ja": "四聖竜の一体であり、闘技・特殊データ（UDATAA12）に登録されています。",
            "vi": "Thần thú thuộc Tứ Thánh Long cổ đại, góp mặt trong dữ liệu đặc biệt UDATAA12.",
        },
        "endingNote": None,
    },
    252: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Water Dragon — One of the Four Holy Dragons", "ja": "四聖竜の一柱・水竜ミュース", "vi": "Thủy Long Mousa — Một trong Tứ Thánh Long"},
        "biography": {
            "en": "The primordial Water Dragon among Lieberia's Four Holy Dragons, bound to the sacred shrine of Reeve and remembered as guardian of the sea and rain alongside Rachis, Neuron, and Kranion.",
            "ja": "四聖竜の一柱として水と海を司る水竜ミュース。",
            "vi": "Thủy Long nguyên thủy trong Tứ Thánh Long xứ Lieberia, biểu tượng bảo hộ nguồn nước cùng Rachis, Neuron và Kranion.",
        },
        "storyArc": {
            "en": "Mythic Water Dragon of the Four Holy Dragons lore; appears in UDATAA12.",
            "ja": "四聖竜の水竜（UDATAA12登録）。",
            "vi": "Thần thú Thủy Long trong Tứ Thánh Long (UDATAA12).",
        },
        "endingNote": None,
    },
    253: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Fire Dragon — Corrupted Holy Dragon Awakened in Map 8", "ja": "四聖竜の一柱・炎竜ネウロン", "vi": "Hỏa Long Neuron — Thánh Long bị cuồng hóa tại Chương 8"},
        "biography": {
            "en": "The ancient Fire Dragon of the Four Holy Dragons, twisted out of slumber by the Gerxel Cult's forbidden rituals at Map 8. Enteh and Runan must overcome or pacify Neuron's scorching wrath at the temple.",
            "ja": "第8章「聖竜ネウロン」にて教団の術で覚醒・暴走させられた炎の聖竜。リュナン軍は神殿でその炎と対峙することになります。",
            "vi": "Hỏa Long cổ đại trong Tứ Thánh Long bị nghi thức tà ác của Giáo phái Gerxel đánh thức trong điên loạn tại Chương 8.",
        },
        "storyArc": {
            "en": "Boss of Map 8 (BM08) — Holy Dragon Neuron.",
            "ja": "第8章（BM08）「聖竜ネウロン」のボス。",
            "vi": "Boss Chương 8 (BM08) — Thánh Long Neuron.",
        },
        "endingNote": None,
    },
    254: {
        "origin": {"en": "Four Holy Dragons of Lieberia", "ja": "リベリア四聖竜", "vi": "Tứ Thánh Long xứ Lieberia"},
        "roleSummary": {"en": "Earth Dragon — Demon Dragon Kranion of Map 21", "ja": "四聖竜の一柱・地竜クラニオン", "vi": "Địa Long Kranion — Ma Long tại Chương 21"},
        "biography": {
            "en": "Originally the Earth Dragon of the Four Holy Dragons, Kranion degenerated into a terrifying Demon Dragon after the ancient schism. Driven into madness by the Gerxel Cult in Map 21, Kranion guards the dark altar with devastating dragon breath.",
            "ja": "本来は四聖竜の一柱である地竜でありながら、魔竜と化して第21章で蘇る圧倒的脅威。邪竜の息吹でリュナン軍を脅かします。",
            "vi": "Vốn là Địa Long trong Tứ Thánh Long nhưng bị sa đọa thành Ma Long kinh hoàng. Dưới sự kích động của Giáo phái Gerxel ở Chương 21, Kranion trút hơi thở hủy diệt xuống đoàn quân Runan.",
        },
        "storyArc": {
            "en": "Boss of Map 21 (BM102) — The Demon Dragon Kranion.",
            "ja": "第21章（BM102）「魔竜クラニオン」のボス。",
            "vi": "Boss Chương 21 (BM102) — Ma Long Kranion.",
        },
        "endingNote": None,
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
        "origin": {"en": "Kingdom of Salia / Canaan", "ja": "サリア／カナン", "vi": "Salia / Canaan"},
        "roleSummary": {"en": "Story Shaman Linked to Holmes & Event Pool", "ja": "イベント祈祷師ミーメ", "vi": "Pháp sư sự kiện Mimae"},
        "biography": {
            "en": "A Shaman registered inside the Holmes Squad and Event Party Pool (`UDATAE00`), representing a story-linked shaman figure connected to late-game maiden lore.",
            "ja": "ホームズ隊・イベント待機枠（UDATAE00）に高レベルで登録されている祈祷師。",
            "vi": "Pháp sư được lưu trong dữ liệu sự kiện đội Holmes (`UDATAE00`) gắn với các mạch truyện hậu kỳ.",
        },
        "storyArc": {
            "en": "Event pool Shaman character in `UDATAE00`.",
            "ja": "イベント枠（UDATAE00）の祈祷師。",
            "vi": "Nhân vật sự kiện lớp Shaman trong `UDATAE00`.",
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
        "origin": {"en": "Town of Oaks / Free City-States", "ja": "オークス／自由都市", "vi": "Thị trấn Oaks"},
        "roleSummary": {"en": "Saint & Ally of Katri/Holmes at Town of Oaks", "ja": "オークスの聖女シルフィーゼ", "vi": "Thánh nữ Sylphis tại Oaks"},
        "biography": {
            "en": "A compassionate Saint standing inside the Town of Oaks during Map 14, aiding Holmes and Katri against Eisenbach's human-trafficking ring.",
            "ja": "第14章オークスの街でホームズらに協力し、孤児やカトリを助けようとする清廉な聖女。",
            "vi": "Thánh nữ nhân hậu tại thị trấn Oaks trong Chương 14, sát cánh vạch trần tội ác buôn người của Giám mục Eisenbach.",
        },
        "storyArc": {
            "en": "Allied Saint NPC in Map 14 (BM55) — Town of Oaks.",
            "ja": "第14章（BM55）オークスの街の味方NPC。",
            "vi": "Đồng minh NPC tại Chương 14 (BM55) — Thị trấn Oaks.",
        },
        "endingNote": None,
    },
    264: {
        "origin": {"en": "Town of Oaks", "ja": "オークス", "vi": "Thị trấn Oaks"},
        "roleSummary": {"en": "Mayor of Ocus Appearing in Town Events", "ja": "オークス市長", "vi": "Thị trưởng thị trấn Oaks"},
        "biography": {
            "en": "The civic leader of Ocus (Oaks) who confronts Holmes during the town crisis in Map 14 / event scenes.",
            "ja": "オークスの街を治める市長。街を巡る事件でホームズらと対話します。",
            "vi": "Thị trưởng đứng đầu thị trấn Oaks (Ocus), xuất hiện trong các cảnh đối thoại giải quyết biến cố tại địa phương.",
        },
        "storyArc": {
            "en": "Town Mayor NPC in event squad UDATAE51.",
            "ja": "イベント部隊（UDATAE51）に登場する市長NPC。",
            "vi": "NPC Thị trưởng xuất hiện ở sự kiện UDATAE51.",
        },
        "endingNote": None,
    },
    266: {
        "origin": {"en": "Kingdom of Salia", "ja": "サリア王国", "vi": "Vương quốc Salia"},
        "roleSummary": {"en": "Queen of Salia, Mother of Princess Tia", "ja": "サリア王妃（ティーエの母）", "vi": "Hoàng hậu xứ Salia, mẫu thân của Tia"},
        "biography": {
            "en": "The tragic Queen of Salia and mother of Tia. Her heartbreak and noble sacrifice amid Salia's fall echo deeply in Tia's memory and late-game revelations.",
            "ja": "ティーエの母にしてサリア王国の王妃。王国滅亡と娘を想う悲劇の王妃として終盤の回想・イベントに姿を見せます。",
            "vi": "Hoàng hậu đáng kính của vương quốc Salia và là mẫu thân Công chúa Tia, xuất hiện trong các cảnh sự kiện hồi ức cảm động về vận mệnh Salia.",
        },
        "storyArc": {
            "en": "Royal mother NPC appearing in event dialogues and UDATAE98.",
            "ja": "終盤イベント（UDATAE98）に登場する王妃。",
            "vi": "Hoàng hậu xuất hiện trong chuỗi hội thoại và sự kiện UDATAE98.",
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
) -> dict[str, Any]:
    out: dict[str, Any] = {
        "title": {"en": title[0], "ja": title[1], "vi": title[2]},
        "text": {"en": text[0], "ja": text[1], "vi": text[2]},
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
            ("Heir of Salia & *Agneyastra", "サリア王家の血脈と聖剣アグネアストラ", "Huyết thống Salia & Thánh kiếm *Agneyastra"),
            (
                "On Map 33 at the Temple of Salia, {char:37} draws the Sacred Sword *Agneyastra and fights beside {char:1}, {char:47}, and {char:49} to shatter {char:255}’s barrier in Map 40.",
                "第33章のサリア神殿で聖剣アグネアストラを引き抜き、最終決戦では{char:1}・{char:47}・{char:49}と共に{char:255}の結界を打ち破ります。",
                "Ở Màn 33 tại Thần điện Salia, {char:37} rút thanh *Agneyastra và cùng {char:1}, {char:47}, {char:49} phá lá chắn của {char:255} ở Màn 40.",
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
            ("Secret Half-Sister Sierra", "異母妹・シエラとの幼少期の記憶", "Em gái cùng cha khác mẹ Sierra"),
            (
                "{char:156} is actually {char:38}’s younger half-sister from their father’s side — back in Il Village she once sang lullabies to calm young {char:38} when bullies teased his Zoan heritage.",
                "{char:156}は同じ父を持つ異母妹であり、幼い頃に村でいじめられた{char:38}へ子守唄を歌ってくれた存在です。",
                "{char:156} thực chất là em gái cùng cha khác mẹ của {char:38} — thuở nhỏ từng hát ru an ủi anh khi bị bạn bè trêu chọc gốc gác Zoa.",
            ),
            "MB1_MB147",
            1,
        ),
        _fact(
            ("Son of Swordmaster Yoda & *Dullahan Revival", "剣聖ヨーダの息子と魔剣デュラハン", "Con trai Kiếm Thánh Yoda & Kiếm *Dullahan"),
            (
                "Il Village’s legendary master {char:69} is {char:38}’s father; if {char:38} falls carrying *Dullahan without {char:156} in the army, she triggers a secret resurrection arc!",
                "イルの村の達人{char:69}は{char:38}の父。もし{char:156}未加入の状態で魔剣デュラハンを持って戦死すると特別な蘇生イベントが発生します。",
                "Kiếm Thánh {char:69} ở làng Il là cha của {char:38}; nếu {char:38} tử trận khi cầm *Dullahan mà chưa có {char:156}, sự kiện hồi sinh ẩn sẽ kích hoạt.",
            ),
            "MB1_MB124",
            1,
        ),
    ],
    156: [
        _fact(
            ("Half-Sister of Shigen & Maios’s Elder Daughter", "シゲンの異母妹・マイオスの長女", "Em gái cùng cha khác mẹ của Shigen"),
            (
                "Shares a father with {char:38} and grew up alongside {char:22} as the elder daughter of High Priest Maios of the Holy Water Shrine before mastering Zoa black-magic Rewarp.",
                "{char:38}の異母妹であり、水の神殿の大司祭マイオスの娘（{char:22}の姉または縁者）としての背景も持ちます。",
                "Là em gái cùng cha khác mẹ của {char:38} và là trưởng nữ của Đại tư tế Maios tại Thần điện Nước trước khi học phép dịch chuyển Rewarp.",
            ),
            "MB1_MB52",
            4,
        ),
    ],
    69: [
        _fact(
            ("Father of Shigen & Mentor of 9 Skill Dojos", "シゲンの父・9スキル道場の師", "Cha của Shigen & Võ sư của 9 Võ Đường"),
            (
                "Revealed on Map 30 in Il Village to be the quiet swordmaster father of {char:38}, passing down Astra and guarding the 9 combat-skill training halls.",
                "第30章のイルの村で{char:38}の父親であることが明かされ、秘剣・流星の使い手にして9つの奥義道場を守護しています。",
                "Ở Màn 30 tại làng Il, {char:69} được tiết lộ là cha ruột của {char:38}, truyền lại tuyệt kỹ Astra và canh giữ 9 võ đường.",
            ),
            "MB1_MB124",
            1,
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
    ],
    1: [
        _fact(
            ("Wielder of *Varunastra & Childhood Friends", "聖剣バルナストラと幼馴染の絆", "Chủ nhân *Varunastra & Tình bạn thời thơ ấu"),
            (
                "Lifelong friends with {char:37} and guided by faithful retainer {char:1001}, {char:1} claims *Varunastra in Map 37 and unites with {char:37}, {char:47}, and {char:49} to vanquish {char:255}.",
                "{char:37}とは無二の親友であり、忠臣{char:1001}に支えられながら第37章で聖剣バルナストラを覚醒させ{char:255}に挑みます。",
                "Là bạn tri kỷ từ nhỏ của {char:37} dưới sự phò tá của {char:1001}, {char:1} rút thanh *Varunastra ở Màn 37 và cùng {char:37}, {char:47}, {char:49} hạ {char:255}.",
            ),
        ),
    ],
    7: [
        _fact(
            ("Son of Sage Alfred & Brother of Mel", "賢者アルフレッドの息子・メルの兄", "Con trai Hiền triết Alfred & Anh của Mel"),
            (
                "Late-game interludes reveal Sage {char:83} is the biological father of both {char:7} and Troubadour {char:21} — grandfather Eisenbach raised them in Welt after {char:83} vanished.",
                "終盤イベントで賢者{char:83}が{char:7}と{char:21}の実父であったことが判明し、親子・兄妹の感動的な再会が描かれました。",
                "Ở hồi cuối, Hiền triết {char:83} được xác nhận chính là cha ruột của cả {char:7} lẫn {char:21}.",
            ),
            "MG1_GEVMSG37",
            372,
        ),
    ],
    21: [
        _fact(
            ("Daughter of Alfred & Sister of Maruj", "アルフレッドの娘・マリュージュの妹", "Con gái Hiền triết Alfred & Em gái Maruj"),
            (
                "Discovers on the continent that legendary Sage {char:83} is her father alongside older brother {char:7}; visiting her grandfather’s Mars Temple with {char:21} also unlocks a *Magic Staff event.",
                "実父が賢者{char:83}で{char:7}が兄であると知り、マルス神殿イベントを通じて☆魔力の杖も入手できます。",
                "Phát hiện mình là con gái của Hiền triết {char:83} và em gái của {char:7}; đồng thời có sự kiện tại Đền Mars nhận gậy *Magic Staff.",
            ),
            "MG1_GEVMSG37",
            372,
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
            ("Dancer Transformation & *Defense Staff Chain", "踊り子イベント・☆守護の杖", "Chuỗi sự kiện Vũ công & Gậy *Defense Staff"),
            (
                "Rescuing {char:65} with {char:8} on Map 2, rescuing her again in Oaks’ tavern (Map 14), and returning to Verje unlocks her unique Dancer class and the priceless *Defense Staff.",
                "第2章での救出後、第14章オークス酒場とヴェルジェでの連続イベントを経ることで踊り子への転職と☆守護の杖を習得できます。",
                "Cứu {char:65} cùng {char:8} ở Màn 2, giải thoát lần nữa tại Oaks (Màn 14) rồi quay lại Verje sẽ giúp cô thăng cấp Vũ công và nhận *Defense Staff.",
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
    ],
    31: [
        _fact(
            ("Most Intricate Secret Chain in Lieberia", "リーベリア最難関の隠し加入イベント", "Chuỗi chiêu mộ ẩn phức tạp nhất game"),
            (
                "Recruiting {char:31} requires buying Verje’s *Herb / *Gold Amulet, gifting through {char:3} and {char:4}, rescuing her family’s village in Map 23, and surviving Map 25 — though {char:3} can also depart with her after Razelia!",
                "{char:3}や{char:4}を通じてお守りイベントを進め第23章の村を救う必要があり、ラゼリア解放後に{char:3}が彼女と共に離脱する分岐も存在します。",
                "Chiêu mộ {char:31} đòi hỏi một chuỗi dài tặng bùa qua {char:3} và {char:4}, cứu làng ở Màn 23; sau giải phóng Razelia, {char:3} có thể chọn rời quân cùng cô.",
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
    ],
    74: [
        _fact(
            ("Non-Lethal Vow & Luca’s Bonus Bow", "不殺の誓いと弟ルカからのボーナス", "Lời thề bất sát & Cây cung tặng kèm của Luca"),
            (
                "Never finishes off human foes (Always leaves them at 1 HP!), making {char:74} safe for weakening bosses cleanly. Have her brother {char:44} visit Map 4 house (2, 2) first for a Wooden Bow before {char:5} recruits her!",
                "人間敵にトドメを刺せない固有仕様（HP1残し）を持つため削り役に最適。第4章の民家(2, 2)は先に弟{char:44}で訪れるのが得策です。",
                "{char:74} luôn chừa lại 1 HP cho kẻ địch là con người nên cực tốt để nhường EXP. Ở Màn 4, hãy cho em trai {char:44} ghé nhà (2, 2) trước rồi dùng {char:5} thu phục cô!",
            ),
        ),
    ],
    44: [
        _fact(
            ("Younger Brother of Raquel", "弓聖ラケルの弟", "Em trai của nữ cung thủ Raquel"),
            (
                "Sending {char:44} into house (2, 2) on Map 4 earns a free Wooden Bow from {char:74} without ending the recruitment trigger — {char:5} or {char:1} can recruit her right after.",
                "第4章の民家(2, 2)へ姉{char:74}の勧誘前に訪問すると、追加で木の弓を受け取ることができます。",
                "Nếu cho {char:44} ghé nhà (2, 2) ở Màn 4 trước khi {char:5} hoặc {char:1} tới, chị gái {char:74} sẽ tặng riêng một cây cung Wooden Bow.",
            ),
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
            ("Fort Balt Canto Scroll & Map 34 Recruitment", "バルト再移動の書・ハガー説得", "Sách Canto Scroll & Thu phục Hagar"),
            (
                "Visiting {char:1012} at Map 18 house (12, 12) with {char:28} rewards a precious Canto Scroll (Re-Move), and on Map 34 {char:28} personally recruits ballistician {char:77}.",
                "第18章(12, 12)の{char:1012}の家を{char:28}で訪ねると「再移動の書」を授かり、第34章では旧友{char:77}の説得にも不可欠です。",
                "Đưa {char:28} ghé nhà của {char:1012} tại (12, 12) Màn 18 sẽ nhận sách Canto Scroll; tới Màn 34 {char:28} cũng là người duy nhất thu phục được {char:77}.",
            ),
            "MB1_MB17",
            6,
        ),
    ],
    1012: [
        _fact(
            ("Fort Balt’s Canto Scroll Housekeeper", "バルトの民家で再移動の書を託す女性", "Chủ nhân ngôi nhà tặng Canto Scroll ở Balt"),
            (
                "Gives {char:28} a piece of her mind when he turns up at her Map 18 house (12, 12), yet still hands over the prized Canto Scroll (Re-Move) for his troop.",
                "第18章(12, 12)の民家へ{char:28}が顔を出した際、皮肉を言いつつも貴重な「再移動の書」を託してくれます。",
                "Ghé thăm nhà {char:1012} tại (12, 12) Màn 18 bằng {char:28} sẽ được nghe màn trách móc thẳng thắn trước khi nhận sách kỹ năng Canto Scroll.",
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
    ],
    35: [
        _fact(
            ("Younger Brother of Meriel & *Sunflame Owner", "メリエルの弟・専用魔法★サンフレイム", "Em trai của Meriel & Chủ nhân phép *Sunflame"),
            (
                "A proud Salian noble saved by {char:37} and {char:13} in Map 23; {char:35} wields the exclusive *Sunflame tome (grants massive +Def!) alongside his sister {char:22}.",
                "第23章で{char:37}や{char:13}に救出され、姉{char:22}と合流。守備大幅上昇の専用魔法★サンフレイムを操ります。",
                "Sau khi được {char:37} và {char:13} giải cứu ở Màn 23, {char:35} đoàn tụ với chị gái {char:22} cùng quyển phép *Sunflame tăng thủ cực mạnh.",
            ),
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
    ],
    20: [
        _fact(
            ("Fire Dragon Maiden Sheltered by Pirates", "炎の竜の巫女・ホームズ隊の家族", "Thánh nữ Hỏa Long của hải đoàn Holmes"),
            (
                "Watched over like family by {char:37}, {char:29}, and {char:53}, {char:20} holds the Fire Dragon’s seal — and if she uses her *Salia ring recklessly early on, dragons burn through enemies in Map 8!",
                "{char:37}・{char:29}・{char:53}らに見守られて育った炎の巫女。第8章で危険を顧みずサリアの指輪に祈る象徴的な場面を持ちます。",
                "Được {char:37}, {char:29} và {char:53} chở che như người nhà, {char:20} mang ấn ký Hỏa Long thức tỉnh vào thời khắc sinh tử.",
            ),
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
    ],
    49: [
        _fact(
            ("Earth Maiden & Co-Star of Sennet’s Tale", "地の竜の巫女・幻のセネト編ヒロイン", "Thánh nữ Địa Long bên cạnh Sennet"),
            (
                "Protected since infancy by sage {char:83} alongside {char:47}, joining at the climax with her Sacred Sword *Salia to seal {char:255}.",
                "大賢者{char:83}の庇護のもと{char:47}と共に成長し、最終決戦では聖剣サリアを携えて{char:255}に立ち向かいます。",
                "Lớn lên dưới sự bảo bọc của hiền triết {char:83} cùng {char:47}, tham gia trận cuối cùng thanh Thánh kiếm *Salia.",
            ),
        ),
    ],
    63: [
        _fact(
            ("Three Royal Princes of Canaan", "カナン三兄弟の末弟", "Em út trong Tam Hoàng tử xứ Canaan"),
            (
                "Youngest son of King {char:179} and brother to {char:129} and {char:147}, choosing a tragic soldier’s stand in Map 35 rather than surrendering to {char:139}’s schemes.",
                "{char:179}王の末子にして{char:129}・{char:147}の弟。{char:139}の陰謀に抗いながら第35章リーヴェ王宮で誇りある最期を選びます。",
                "Hoàng tử út của Vua {char:179} (em của {char:129} và {char:147}), chấp nhận tử chiến kiêu hãnh ở Màn 35 trước mưu đồ của {char:139}.",
            ),
        ),
    ],
    147: [
        _fact(
            ("Canaan’s Unyielding Shield Brother", "カナンの盾・バルバロッサ将軍", "Lá chắn thép của Hoàng gia Canaan"),
            (
                "Brother to {char:129} and {char:63} under King {char:179}; commands Fort Balt with his Black Knights on Map 18 out of strict duty rather than cruelty.",
                "{char:129}や{char:63}の兄弟であり{char:179}王への忠誠を貫く武人。第18章バルト要塞で堂々たる防衛戦を展開します。",
                "Anh em cùng dòng máu với {char:129} và {char:63} dưới trướng Vua {char:179}; trấn giữ Pháo đài Balt ở Màn 18 vì danh dự kỵ sĩ.",
            ),
        ),
    ],
    129: [
        _fact(
            ("Crown Prince of Canaan & Father’s War", "カナン長兄・バハヌーク王の遺志", "Thái tử Canaan bị kẹt giữa chữ Hiếu và Chiến tranh"),
            (
                "Eldest son of {char:179} and brother of {char:147} and {char:63}, striving behind the scenes to preserve peace even as {char:139} drags Canaan to war.",
                "{char:179}王の長男・{char:147}や{char:63}の兄として、{char:139}の暗躍による悲劇を食い止めようと奔走しました。",
                "Trưởng tử của Vua {char:179} (anh của {char:147} và {char:63}), nỗ lực tìm đường hòa giải dù {char:139} đẩy Canaan vào vòng xoáy chiến tranh.",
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
