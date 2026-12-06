<script lang="ts">
	import { onMount, tick } from 'svelte';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import { pushHash, readHash, scrollToAnchor } from '$lib/utils/hashNav';
	import {
		AlertTriangle,
		Award,
		BookOpen,
		ChevronRight,
		Compass,
		ExternalLink,
		Gem,
		Hammer,
		KeyRound,
		MapPin,
		MessageSquareText,
		ShoppingBag,
		Sparkles,
		Swords,
		TowerControl,
		Users
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DialogueModal from '$lib/components/DialogueModal.svelte';
	import ItemHoverCard, { computeItemHoverPos } from '$lib/components/ItemHoverCard.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
	import type {
		Character,
		LocalizedText,
		MapDetail,
		MapIndexEntry,
		RelationshipsData,
		ShopEntry,
		TrsClass,
		TrsItem,
		TrsSkill,
		WalkthroughData
	} from '$lib/types';

	type SecretTab = 'secrets' | 'treasures' | 'skills' | 'shops' | 'arenas' | 'morse' | 'others';
	type OcusFilter = 'all' | 'top' | 'good' | 'avoid';

	interface ShopsData {
		entries: ShopEntry[];
		chapterOrder: unknown[];
		pairs: unknown[];
	}

	interface MapPinSpec {
		key: string;
		x: number;
		y: number;
		label: string;
		badgeText?: string;
		tone?: 'gold' | 'crimson' | 'emerald' | 'slate';
	}

	interface OcusChestEntry {
		index: number;
		x: number;
		y: number;
		itemId: number;
		tier: 'top' | 'good' | 'avoid';
		note: LocalizedText;
	}

	// Top Priority 7 chests in BM73 Ocus Treasury (Choose 5 of 28)
	const OCUS_TOP_IDS = new Set([172, 133, 134, 135, 73, 114, 168]);

	const OCUS_TIER_NOTES: Record<number, LocalizedText> = {
		172: {
			en: 'Top Pick #1 — Auto-revives holder once upon fatal hit (unique!).',
			ja: '最優先 #1 — 致死ダメージを受けても1度だけ自動復活する超貴重品。',
			vi: 'Ưu tiên #1 — Tự hồi sinh chủ sở hữu 1 lần khi bị hạ gục (cực hiếm!).'
		},
		133: {
			en: 'Top Pick — Promotes Cavalier / Knight classes.',
			ja: '優先 — 騎士系クラスのクラスチェンジ用アイテム。',
			vi: 'Ưu tiên — Thăng cấp cho các nghề Kỵ sĩ.'
		},
		134: {
			en: 'Top Pick — Promotes Fighter / Sword / Axe classes.',
			ja: '優先 — 剣士・戦士系クラスのクラスチェンジ用アイテム。',
			vi: 'Ưu tiên — Thăng cấp cho các nghề Kiếm sĩ / Chiến binh.'
		},
		135: {
			en: 'Top Pick — Promotes Mage / Priest classes.',
			ja: '優先 — 魔道士・シスター系クラスのクラスチェンジ用アイテム。',
			vi: 'Ưu tiên — Thăng cấp cho Pháp sư / Tu sĩ.'
		},
		73: {
			en: 'Top Pick — Brave Crossbow (2x consecutive hits, effective vs Flying).',
			ja: '優先 — 2回連続攻撃＆飛行特効のリピータボウ。',
			vi: 'Ưu tiên — Nỏ tấn công 2 lần liên tiếp, khắc hệ bay.'
		},
		114: {
			en: 'Top Pick — Long-range Physic healing staff (MAG + 10).',
			ja: '優先 — 遠距離から味方を回復できるとおいやしの杖。',
			vi: 'Ưu tiên — Trượng hồi máu tầm xa (Ma lực + 10).'
		},
		168: {
			en: 'Top Pick — Raises Magic Defense (+7) while held.',
			ja: '優先 — 所持中、魔防を+7するまほうのたて。',
			vi: 'Ưu tiên — Tăng +7 Kháng phép khi mang theo.'
		},
		169: {
			en: 'Avoid — Only worth gold; wastes one of your 5 picks.',
			ja: '非推奨 — 金塊のみ。5回の選択枠を消費するため避けよう。',
			vi: 'Không nên lấy — Chỉ là túi tiền, lãng phí 1 trong 5 lượt mở rương.'
		}
	};

	const morseFloors = [
		{ floor: '1F', mapId: 'BM120', note: { en: 'Skeleton & Zombie vanguard', ja: '1F: アンデッド前衛', vi: 'Tầng 1: Tiền quân xác sống' } },
		{ floor: '2F', mapId: 'BM121', note: { en: 'Gargoyles & Stone statues', ja: '2F: ガーゴイル・石像群', vi: 'Tầng 2: Gargoyle & Ma tượng' } },
		{ floor: '3F', mapId: 'BM122', note: { en: 'Dark Mages & Summoners', ja: '3F: 暗黒魔道士・召喚師', vi: 'Tầng 3: Hắc pháp sư & Triệu hồi' } },
		{ floor: '4F', mapId: 'BM123', note: { en: 'Ogres & Demon Dragons', ja: '4F: オーガ・魔竜', vi: 'Tầng 4: Ogre & Ma long' } },
		{ floor: '5F', mapId: 'BM124', note: { en: 'High-tier Monster Gauntlet', ja: '5F: 上級魔物連戦', vi: 'Tầng 5: Quái vật cấp cao' } },
		{ floor: '6F', mapId: 'BM125', note: { en: 'Revival Shrine (revive up to 3 allies)', ja: '6F: 蘇生の神殿 (最大3人蘇生)', vi: 'Tầng 6: Đền Hồi Sinh (tối đa 3 đồng minh)' } }
	];

	const arenaLocations = [
		{
			mapId: 'BM07',
			chapter: { en: 'Map 7 — Liberation of Welt', ja: '第7章 — ウェルト王宮解放戦', vi: 'Chương 7 — Giải phóng Welt' },
			x: 13,
			y: 17,
			note: {
				en: 'First arena in the campaign, inside the southern castle town.',
				ja: '本編初の闘技場。城下町の南西エリアに位置する。',
				vi: 'Đấu trường đầu tiên trong game, nằm ở khu phố phía nam thành Welt.'
			}
		},
		{
			mapId: 'BM55',
			chapter: { en: 'Map 14 — Town of Ocus', ja: '第14章 — オークスの町', vi: 'Chương 14 — Thị trấn Ocus' },
			x: 5,
			y: 6,
			note: {
				en: 'Western town arena on Holmes’s route (also available when revisiting).',
				ja: 'ホームズ隊ルートの西側にある闘技場。',
				vi: 'Đấu trường phía tây thị trấn Ocus trên nhánh quân Holmes.'
			}
		},
		{
			mapId: 'BM72',
			chapter: { en: 'Verge / Senay Hub', ja: 'ヴェルジェ／セネ拠点', vi: 'Trạm Verje / Senay' },
			x: 7,
			y: 8,
			note: {
				en: 'Central town arena accessible during Runan’s mid-game intermissions.',
				ja: '中盤の合間に利用できる街の中央闘技場。',
				vi: 'Đấu trường trung tâm mở trong các chặng nghỉ giữa chiến dịch.'
			}
		},
		{
			mapId: 'BM105',
			chapter: { en: 'Map 29 — Flag of the Sea Lion', ja: '第29章 — 海獅子の旗', vi: 'Chương 29 — Quốc kỳ Hải Sư' },
			x: 11,
			y: 7,
			note: {
				en: 'Granada harbor town arena for late-game Holmes route training.',
				ja: 'グラナダ奪還戦の街中にある終盤闘技場。',
				vi: 'Đấu trường thành cảng Granada cuối tuyến quân Holmes.'
			}
		},
		{
			mapId: 'BM18',
			chapter: { en: 'Map 35 — Julius', ja: '第35章 — ユリウス', vi: 'Chương 35 — Julius' },
			x: 1,
			y: 2,
			note: {
				en: 'Northwest corner arena — pair with the Arena Fighter house at (2, 9)!',
				ja: 'マップ北西隅の闘技場。(2, 9)の「闘技の戦士」道場と相性抜群。',
				vi: 'Đấu trường góc tây bắc — kết hợp cùng nhà học Đấu Sĩ Võ Đài ở (2, 9)!'
			}
		}
	];

	const secretShopNotes: Record<
		number,
		{
			mapId: string;
			text: LocalizedText;
			notice: LocalizedText;
			pins: Array<{ x: number; y: number; label: LocalizedText; tone: 'crimson' | 'gold' }>;
		}
	> = {
		55: {
			mapId: 'BM104',
			text: { en: 'Map 15 (BM104) — Brahd Oasis Secret Shop (Guild Key)', ja: '第15章 (BM104) — ブラードの秘密の店（要ギルドの鍵）', vi: 'Chương 15 (BM104) — Cửa hàng bí mật Brahd (cần Guild Key)' },
			notice: {
				en: 'Requires Guild Key. Hidden entry on Brahd oasis ground tiles around (14,10), (6,17), or (15,17).',
				ja: '要「ギルドのカギ」。オアシス周囲の隠しマス (14,10) / (6,17) / (15,17) 付近から進入。',
				vi: 'Cần Guild Key. Ô vào ẩn quanh ốc đảo Brahd tại (14,10), (6,17) hoặc (15,17).'
			},
			pins: [
				{ x: 14, y: 10, label: { en: 'Secret Shop Spot', ja: '秘密の店候補', vi: 'Ô Bí Mật' }, tone: 'crimson' },
				{ x: 6, y: 17, label: { en: 'Hidden Tile', ja: '隠しマス', vi: 'Ô Ẩn' }, tone: 'gold' },
				{ x: 15, y: 17, label: { en: 'Hidden Tile', ja: '隠しマス', vi: 'Ô Ẩn' }, tone: 'gold' }
			]
		},
		57: {
			mapId: 'BM108',
			text: { en: 'Map 22 (BM108) — Brahd Revisit Secret Shop (Guild Key)', ja: '第22章 (BM108) — ブラード再訪 秘密の店（要ギルドの鍵）', vi: 'Chương 22 (BM108) — Cửa hàng bí mật Brahd lần 2' },
			notice: {
				en: 'Requires Guild Key. Same Brahd layout as Map 15 — last chance for Master weapons before Split 2.',
				ja: '要「ギルドのカギ」。第15章と同一マップ。マスター系武器の最終購入機会。',
				vi: 'Cần Guild Key. Cùng bố cục Brahd Chương 15 — cơ hội cuối mua vũ khí Master.'
			},
			pins: [
				{ x: 14, y: 10, label: { en: 'Secret Shop Spot', ja: '秘密の店候補', vi: 'Ô Bí Mật' }, tone: 'crimson' },
				{ x: 6, y: 17, label: { en: 'Hidden Tile', ja: '隠しマス', vi: 'Ô Ẩn' }, tone: 'gold' },
				{ x: 15, y: 17, label: { en: 'Hidden Tile', ja: '隠しマス', vi: 'Ô Ẩn' }, tone: 'gold' }
			]
		},
		67: {
			mapId: 'BM16',
			text: { en: 'Map 26A (BM16) — Ghost Operation Secret Shop (Guild Key)', ja: '第26章A (BM16) — ゴースト作戦 秘密の店（要ギルドの鍵）', vi: 'Chương 26A (BM16) — Cửa hàng bí mật nhánh Bắc' },
			notice: {
				en: 'Enter the top-rightmost house at (19, 6) while holding the Guild Key.',
				ja: '「ギルドのカギ」を持って北東端の民家 (19, 6) を訪問。',
				vi: 'Mang theo Guild Key vào ngôi nhà ngoài cùng góc trên bên phải tại (19, 6).'
			},
			pins: [{ x: 19, y: 6, label: { en: 'Secret House (19,6)', ja: '秘密の家 (19,6)', vi: 'Nhà bí mật (19,6)' }, tone: 'crimson' }]
		},
		84: {
			mapId: 'BM79',
			text: { en: 'Map 31 (BM79) — Traitor Dark Magic Secret Shop (Guild Key)', ja: '第31章 (BM79) — 闇魔法 秘密の店（要ギルドの鍵）', vi: 'Chương 31 (BM79) — Cửa hàng Ma thuật Hắc ám bí mật' },
			notice: {
				en: 'Requires Guild Key. Visit the town houses at (6, 8) & (17, 7) on Map 31 (only source of Dark tomes!).',
				ja: '要「ギルドのカギ」。民家 (6, 8) / (17, 7) 付近。闇魔法を買える唯一の秘密の店。',
				vi: 'Cần Guild Key. Thăm nhà dân (6, 8) & (17, 7) — nơi duy nhất bán sách phép Hắc ám!'
			},
			pins: [
				{ x: 6, y: 8, label: { en: 'House (6,8)', ja: '民家 (6,8)', vi: 'Nhà (6,8)' }, tone: 'crimson' },
				{ x: 17, y: 7, label: { en: 'House (17,7)', ja: '民家 (17,7)', vi: 'Nhà (17,7)' }, tone: 'gold' }
			]
		},
		24: {
			mapId: 'BM90',
			text: { en: 'Map 9 (BM90) — Rare Frontier Secret House (Guild Key)', ja: '第9章 (BM90) — 砂漠の秘密の家（要ギルドの鍵）', vi: 'Chương 9 (BM90) — Nhà bí mật vùng biên (Guild Key)' },
			notice: {
				en: 'First dig up the Guild Key at (22, 13) [2 tiles east of Narcus], then visit the NW House at (4, 2)!',
				ja: '先にナルサス東2マスの砂地 (22, 13) で「ギルドのカギ」を拾い、北西の民家 (4, 2) へ！',
				vi: 'Đào Guild Key ở ô cát (22, 13) [cách Narcus 2 ô về đông], rồi vào ngôi nhà tây bắc (4, 2)!'
			},
			pins: [
				{ x: 4, y: 2, label: { en: 'Secret Shop House (4,2)', ja: '秘密の店民家 (4,2)', vi: 'Nhà Cửa Hàng (4,2)' }, tone: 'crimson' },
				{ x: 22, y: 13, label: { en: 'Guild Key Tile (22,13)', ja: 'カギ埋蔵 (22,13)', vi: 'Guild Key (22,13)' }, tone: 'gold' }
			]
		},
		49: {
			mapId: 'BM12',
			text: { en: 'Map 18 (BM12) — Black Forest Rare Shop', ja: '第18章 (BM12) — 黒の森 秘密の店', vi: 'Chương 18 (BM12) — Cửa hàng hiếm Hắc Lâm' },
			notice: {
				en: 'Hidden forest spot at (12, 16) just left of the Forest Fighter house (13, 16) — sells Physic & Levin Sword.',
				ja: '森の民家 (13, 16) の左隣 (12, 16) の隠し地点。とおいやしの杖・サンダーソードを販売。',
				vi: 'Ô ẩn trong rừng tại (12, 16) ngay cạnh nhà (13, 16) — bán trượng Physic & Levin Sword.'
			},
			pins: [
				{ x: 12, y: 16, label: { en: 'Hidden Shop (12,16)', ja: '隠し店 (12,16)', vi: 'Cửa hàng ẩn (12,16)' }, tone: 'crimson' },
				{ x: 13, y: 16, label: { en: 'Forest House (13,16)', ja: '森の民家 (13,16)', vi: 'Nhà rừng (13,16)' }, tone: 'gold' }
			]
		},
		64: {
			mapId: 'BM28',
			text: { en: 'Map 25 (BM28) — Desert Rare Staves Shop (Guild Key)', ja: '第25章 (BM28) — 砂漠 レア杖の秘密の店（要ギルドの鍵）', vi: 'Chương 25 (BM28) — Cửa hàng Trượng hiếm Sa mạc' },
			notice: {
				en: 'Visit the leftmost house at (2, 21) in the southern village with the Guild Key (exclusive Monster Summon staves!).',
				ja: '南の村の一番左の民家 (2, 21) を「ギルドのカギ」持ちで訪問（限定召喚杖を販売）。',
				vi: 'Vào ngôi nhà ngoài cùng bên trái tại (2, 21) cùng Guild Key (bán trượng triệu hồi quái vật!).'
			},
			pins: [
				{ x: 2, y: 21, label: { en: 'Secret Shop House (2,21)', ja: '秘密の店 (2,21)', vi: 'Nhà Bí Mật (2,21)' }, tone: 'crimson' },
				{ x: 7, y: 22, label: { en: 'Letena / Rebecca (7,22)', ja: 'レティーナ/リベカ (7,22)', vi: 'Letena / Rebecca (7,22)' }, tone: 'gold' }
			]
		}
	};

	const map30Dojos: Array<{
		index: number;
		x: number;
		y: number;
		skillId: number;
		recordId: number;
		note: LocalizedText;
	}> = [
		{
			index: 1,
			x: 10,
			y: 4,
			skillId: 10,
			recordId: 28,
			note: { en: 'NW Dojo — Deals 3× damage on proc (SKL-based).', ja: '北西道場 — 発動時に大ダメージを与える奥義。', vi: 'Võ đường Tây Bắc — Kích hoạt đòn chí mạng cực mạnh theo SKL.' }
		},
		{
			index: 2,
			x: 17,
			y: 4,
			skillId: 9,
			recordId: 27,
			note: { en: 'NE Dojo — Extra consecutive strike (AS%).', ja: '北東道場 — 攻速に応じて連続攻撃が発生。', vi: 'Võ đường Đông Bắc — Đánh bồi liên tiếp theo Tốc đánh.' }
		},
		{
			index: 3,
			x: 13,
			y: 9,
			skillId: 0,
			recordId: 20,
			note: { en: 'Central Dojo — Terrain-ignoring critical strike.', ja: '中央道場 — 地形を無効化する地聖の技。', vi: 'Võ đường Trung tâm — Đòn Địa Thánh Tinh bỏ qua địa hình.' }
		},
		{
			index: 4,
			x: 20,
			y: 12,
			skillId: 8,
			recordId: 26,
			note: { en: 'East Dojo — Massive damage / crit boost at low HP.', ja: '東道場 — 瀕死時に威力・必殺が跳ね上がる死生の技。', vi: 'Võ đường Đông — Tăng mạnh sát thương/chí mạng khi còn ít máu.' }
		},
		{
			index: 5,
			x: 10,
			y: 17,
			skillId: 3,
			recordId: 23,
			note: { en: 'SW Upper Dojo — Halves enemy DEF on proc (Luna).', ja: '南西上道場 — 敵守備を半減・貫通する風水の技。', vi: 'Võ đường Tây Nam (trên) — Xuyên/giảm phòng thủ địch.' }
		},
		{
			index: 6,
			x: 12,
			y: 17,
			skillId: 2,
			recordId: 22,
			note: { en: 'South-Center Upper — Restores HP equal to damage dealt (Sol).', ja: '南中央上道場 — 与えたダメージ分HPを吸収する天聖の技。', vi: 'Võ đường Nam-Giữa (trên) — Hồi HP theo sát thương gây ra.' }
		},
		{
			index: 7,
			x: 10,
			y: 20,
			skillId: 4,
			recordId: 24,
			note: { en: 'SW Lower Dojo — Blazing Wind strike.', ja: '南西下道場 — 敵の隙を突く烈風の技。', vi: 'Võ đường Tây Nam (dưới) — Kỹ năng Liệt Phong.' }
		},
		{
			index: 8,
			x: 12,
			y: 20,
			skillId: 5,
			recordId: 25,
			note: { en: 'South-Center Lower — Strike first even when attacked (Vantage).', ja: '南中央下道場 — 先制攻撃が可能になる疾風の技。', vi: 'Võ đường Nam-Giữa (dưới) — Ra đòn trước kể cả khi bị tấn công.' }
		},
		{
			index: 9,
			x: 16,
			y: 20,
			skillId: 1,
			recordId: 21,
			note: { en: 'SE Dojo — 5-hit Astra flurry!', ja: '南東道場 — 5回連続攻撃を繰り出す竜聖の技。', vi: 'Võ đường Đông Nam — Tung chuỗi 5 đòn liên hoàn!' }
		}
	];

	const storySkillHouses: Array<{
		mapId: string;
		x: number;
		y: number;
		skillId: number;
		chapter: LocalizedText;
		houseTitle: LocalizedText;
		note: LocalizedText;
		dialogueFileId?: string;
		dialogueSceneIds?: number[];
	}> = [
		{
			mapId: 'BM01',
			x: 16,
			y: 7,
			skillId: 35,
			chapter: { en: 'Map 1 — Arrival at Welt', ja: '第1章 — ウェルト上陸', vi: 'Chương 1 — Cập bến Welt' },
			houseTitle: { en: 'Naval Academy', ja: '海戦指南所', vi: 'Học viện Hải chiến' },
			note: {
				en: 'Free Sea Fighter lesson! Do NOT visit with Garo (he already has it and wastes the house!). Great for Sasha or Kreiss.',
				ja: '無料で「海の戦士」を習得。すでに習得済みのガロで訪問すると無駄になるので注意！',
				vi: 'Dạy miễn phí Chiến Binh Biển! Đừng cho Garo vào (anh đã có sẵn nên sẽ bị từ chối và mất lượt!).'
			},
			dialogueFileId: 'MB1_MB1',
			dialogueSceneIds: [1, 11]
		},
		{
			mapId: 'BM07',
			x: 16,
			y: 19,
			skillId: 42,
			chapter: { en: 'Map 7 — Liberation of Welt', ja: '第7章 — ウェルト解放戦', vi: 'Chương 7 — Giải phóng Welt' },
			houseTitle: { en: 'Welt Gladiator House', ja: '闘技指南の家', vi: 'Nhà Huấn luyện Võ đài' },
			note: {
				en: 'Teaches Arena Fighter (+20% Hit/Avoid inside Arenas). Right next to the Weapon Shop & Map 7 Arena (13, 17).',
				ja: '「闘技の戦士」（闘技場で命中・回避+20%）を習得。第7章の闘技場 (13, 17) で即活用できる。',
				vi: 'Học Đấu Sĩ Võ Đài (+20% Chính xác/Né trong đấu trường). Ngay cạnh Đấu trường (13, 17).'
			}
		},
		{
			mapId: 'BM11',
			x: 17,
			y: 22,
			skillId: 33,
			chapter: { en: 'Map 17 — Warriors of the Plains', ja: '第17章 — 草原の戦士', vi: 'Chương 17 — Chiến binh Thảo nguyên' },
			houseTitle: { en: 'Selba Plains Training Ground', ja: 'セルバ草原道場', vi: 'Trại huấn luyện Thảo nguyên Selba' },
			note: {
				en: 'Teaches Plain Fighter (+10% Hit/Avoid on Plains). Ideal for cavalry or bow units lacking terrain bonuses.',
				ja: '「草原の戦士」を無料習得。騎馬隊や弓兵の機動力・命中補強に最適。',
				vi: 'Dạy miễn phí Chiến Binh Thảo Nguyên. Rất hợp cho kỵ binh và cung thủ.'
			},
			dialogueFileId: 'MB1_MB10',
			dialogueSceneIds: [6, 11]
		},
		{
			mapId: 'BM12',
			x: 13,
			y: 16,
			skillId: 32,
			chapter: { en: 'Map 18 — The Black Forest', ja: '第18章 — 黒の森', vi: 'Chương 18 — Khu Rừng Đen' },
			houseTitle: { en: 'Forest Ranger House', ja: '森の指南所', vi: 'Nhà Chiến Binh Rừng' },
			note: {
				en: 'Teaches Forest Fighter (and opens the hidden castle passage!). Vital for infantry fighting in dense woods.',
				ja: '「森の戦士」を習得し、同時に城への隠し通路も開く重要民家。',
				vi: 'Học Chiến Binh Rừng (đồng thời mở lối bí mật vào thành!).'
			},
			dialogueFileId: 'MB1_MB17',
			dialogueSceneIds: [11, 12, 13]
		},
		{
			mapId: 'BM28',
			x: 4,
			y: 21,
			skillId: 36,
			chapter: { en: 'Map 25 — Desert Storm', ja: '第25章 — 砂漠の嵐', vi: 'Chương 25 — Bão Sa Mạc' },
			houseTitle: { en: 'Desert Martial Arts School', ja: '辺境武術道場', vi: 'Võ đường Biên cương' },
			note: {
				en: 'Middle house of the southern village — teaches Frontier Fighter (sand, swamp & wasteland mobility/combat bonus).',
				ja: '南の村の中央の民家。砂漠・沼地で有利になる「辺境の戦士」を習得。',
				vi: 'Ngôi nhà giữa làng phía nam — dạy Chiến Binh Biên Cương (lợi thế trên cát và đầm lầy).'
			},
			dialogueFileId: 'MB1_MB37',
			dialogueSceneIds: [2, 12, 13]
		},
		{
			mapId: 'BM18',
			x: 2,
			y: 9,
			skillId: 42,
			chapter: { en: 'Map 35 — Julius', ja: '第35章 — ユリウス', vi: 'Chương 35 — Julius' },
			houseTitle: { en: 'Gladiator Barracks', ja: '剣闘士養成所', vi: 'Doanh trại Đấu sĩ' },
			note: {
				en: 'Western town house near the (1, 2) Arena — teaches Arena Fighter (+20% Hit/Avoid in Arenas).',
				ja: '闘技場 (1, 2) 近くの西側民家。「闘技の戦士」を無料で習得できる。',
				vi: 'Ngôi nhà phía tây gần Đấu trường (1, 2) — dạy Đấu Sĩ Võ Đài.'
			},
			dialogueFileId: 'MB1_MB46',
			dialogueSceneIds: [9, 12, 13]
		}
	];

	const brahdPaidGuildSkillIds = [33, 32, 36, 35, 34, 38, 42, 41];

	const blacksmithRecipes = [
		{ tier: 1, ingA: 6, ingB: 164, out: 12 },
		{ tier: 2, ingA: 1, ingB: 168, out: 19 },
		{ tier: 3, ingA: 14, ingB: 169, out: 17 },
		{ tier: 4, ingA: 71, ingB: 172, out: 68 },
		{ tier: 5, ingA: 113, ingB: 170, out: 116 }
	];

	const alchemistRecipes = [
		{ tier: 1, ingA: 203, ingB: 167, out: 151 },
		{ tier: 2, ingA: 4, ingB: 166, out: 164 },
		{ tier: 3, ingA: 11, ingB: 169, out: 134 },
		{ tier: 4, ingA: 131, ingB: 132, out: 172 },
		{ tier: 5, ingA: 17, ingB: 173, out: 138 }
	];

	const fourMaidensRows: Array<{
		charId: number;
		element: LocalizedText;
		ringId: number;
		swordId: number;
		eventNote: LocalizedText;
	}> = [
		{
			charId: 10,
			element: { en: 'Water Maiden / Muse', ja: '水の巫女 / ミューズ', vi: 'Thánh nữ Thủy / Muse' },
			ringId: 144,
			swordId: 27,
			eventNote: { en: 'Map 37 (BM21) — Runan unlocks Temple of Reeve', ja: '37章 (BM21) — リュナンがリーヴェ神殿を解放', vi: 'Chương 37 (BM21) — Runan mở khóa Đền Reeve' }
		},
		{
			charId: 20,
			element: { en: 'Fire Maiden / Neuron', ja: '火の巫女 / ニューロン', vi: 'Thánh nữ Hỏa / Neuron' },
			ringId: 145,
			swordId: 29,
			eventNote: { en: 'Map 33 (BM30) — Holmes unlocks Temple of Salia', ja: '33章 (BM30) — ホームズがサリア神殿を解放', vi: 'Chương 33 (BM30) — Holmes mở khóa Đền Salia' }
		},
		{
			charId: 48,
			element: { en: 'Wind Maiden / Lakis', ja: '風の巫女 / ラキス', vi: 'Thánh nữ Phong / Lakis' },
			ringId: 143,
			swordId: 28,
			eventNote: { en: 'Carried by Sennet on Map 40 (BM27)', ja: '40章 (BM27) でセネトが所持', vi: 'Do Sennet mang theo ở Chương 40 (BM27)' }
		},
		{
			charId: 49,
			element: { en: 'Earth Princess / Kranion', ja: '地・闇の王女 / クラニオン', vi: 'Công chúa Địa / Kranion' },
			ringId: 146,
			swordId: 30,
			eventNote: { en: 'Tia joins wielding it on Map 40 (BM27)', ja: '40章 (BM27) でティーエが装備して参戦', vi: 'Tia gia nhập mang theo ở Chương 40 (BM27)' }
		}
	];

	interface DialogueChoiceGuide {
		id: string;
		title: LocalizedText;
		when: LocalizedText;
		charIds: number[];
		prereq?: LocalizedText;
		prompt: LocalizedText;
		options: Array<{
			label: LocalizedText;
			tone: 'good' | 'warn' | 'danger' | 'neutral';
			effect: LocalizedText;
		}>;
		notice?: LocalizedText;
		dialogues: Array<{
			fileId: string;
			recordIds: number[];
			label: LocalizedText;
		}>;
	}

	const characterDialogueChoices: DialogueChoiceGuide[] = [
		{
			id: 'merlon-volunteers',
			title: {
				en: 'Verje First Pick & Welt Second Pick (Merlon’s Volunteers)',
				ja: 'ヴェルジェ＆ウエルト王宮の志願兵選択',
				vi: 'Chọn Tướng Lần 1 tại Verje & Lần 2 tại Welt'
			},
			when: {
				en: 'After Map 2 (Runan) & Welt Palace (Holmes)',
				ja: '第2章後 / ウエルト王宮',
				vi: 'Sau Chương 2 (Runan) & Hoàng cung Welt (Holmes)'
			},
			charIds: [16, 39, 43, 44, 11, 65, 31, 74],
			prompt: {
				en: '“Please pick only one soldier to join your army.” (Available: Narron, Father Lee, Ezekiel, Luca — plus Lionel on the 2nd pick.)',
				ja: '「残った志願兵の中から1人だけ選んで仲間にせよ」（ナロン／リー／エゼキエル／ルカ、2回目は＋ライネル）',
				vi: '“Hãy chọn 1 người gia nhập quân đội.” (Narron, Cha Lee, Ezekiel, Luca — thêm Lionel ở lần chọn thứ 2.)'
			},
			options: [
				{
					label: { en: 'Pick Narron (#16)', ja: 'ナロン (#16)', vi: 'Chọn Narron (#16)' },
					tone: 'good',
					effect: {
						en: 'Fast-scaling Rookie with Paragon who promotes into an elite Gold Knight.',
						ja: 'エリート持ちで急成長し、最強格のゴールドナイトへ昇格。',
						vi: 'Kỵ sĩ trẻ có Paragon lên cấp cực nhanh thành Gold Knight chủ lực.'
					}
				},
				{
					label: { en: 'Pick Father Lee (#39)', ja: 'リー (#39)', vi: 'Chọn Cha Lee (#39)' },
					tone: 'good',
					effect: {
						en: 'Talk to Plum after Map 2 so he gives Plum the unique Defense Staff (Enarmour).',
						ja: '2章後にプラムへ「まもりの杖」を贈るイベントが発生。',
						vi: 'Tặng riêng gậy Phòng thủ (Defense Staff) cho Plum sau Chương 2.'
					}
				},
				{
					label: { en: 'Pick Ezekiel (#43)', ja: 'エゼキエル (#43)', vi: 'Chọn Ezekiel (#43)' },
					tone: 'warn',
					effect: {
						en: 'REQUIRED if you plan to recruit Letena and keep both Kreiss & Letena during Split 3!',
						ja: 'レティーナ加入後、第3編成でクライス＆レティーナの離脱を防ぐ必須条件！',
						vi: 'BẮT BUỘC phải có nếu bạn định thu phục Letena và giữ cả Kreiss lẫn Letena ở Chia quân 3!'
					}
				},
				{
					label: { en: 'Pick Luca (#44)', ja: 'ルカ (#44)', vi: 'Chọn Luca (#44)' },
					tone: 'warn',
					effect: {
						en: 'Prerequisite to trigger Raquel’s Map 26A lethal-arrow event (and gives Raquel a 30-Crit Hand Bow on Map 4 if talked to).',
						ja: '26章Aでラケルの「とどめ解禁」イベントを起こす必須条件。',
						vi: 'Điều kiện kích hoạt sự kiện gỡ bỏ giới hạn sát thương của Raquel ở Chương 26A.'
					}
				},
				{
					label: { en: 'Pick Lionel (#11, 2nd pick only)', ja: 'ライネル (#11・2回目限定)', vi: 'Chọn Lionel (#11, chỉ lần 2)' },
					tone: 'neutral',
					effect: {
						en: 'Solid Lance Knight / Gold Knight alternative if not prioritizing the secret chains above.',
						ja: '隠しイベントを狙わない場合の堅実な戦力枠。',
						vi: 'Lựa chọn Kỵ binh Thương ổn định nếu không theo chuỗi bí mật.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MB1_MB22',
					recordIds: [3, 4, 5, 6],
					label: { en: 'First Pick (MB1_MB22)', ja: '1回目 (MB1_MB22)', vi: 'Lần 1 (MB1_MB22)' }
				},
				{
					fileId: 'MB1_MB135',
					recordIds: [0, 1, 2, 3, 4, 5, 6, 65543],
					label: { en: 'Second Pick (MB1_MB135)', ja: '2回目 (MB1_MB135)', vi: 'Lần 2 (MB1_MB135)' }
				}
			]
		},
		{
			id: 'julia-garo-sea-breeze',
			title: {
				en: 'Julia & Garo by the Sea (After Map 3)',
				ja: 'ジュリアとガロの海辺の会話（3章後）',
				vi: 'Hội thoại Julia & Garo bên bờ biển (Sau Chương 3)'
			},
			when: {
				en: 'After Map 3 (Welt Coast — Runan Route)',
				ja: '第3章クリア後（リュナン軍）',
				vi: 'Sau Chương 3 (Nhánh Runan)'
			},
			charIds: [9, 2],
			prereq: {
				en: 'Keep both Julia (#9) and Garo (#2) alive through Map 3.',
				ja: '3章クリア時点でジュリアとガロが生存していること。',
				vi: 'Cả Julia (#9) và Garo (#2) còn sống sau Chương 3.'
			},
			prompt: {
				en: 'Julia approaches Garo by the coast: “Such a nice sea breeze… Mind if I talk to you for a bit?”',
				ja: '「潮風が気持ちいいわね。少し話をしてもいいかしら？」',
				vi: 'Julia bắt chuyện với Garo bên bờ biển: “Gió biển dễ chịu quá… Em nói chuyện với anh một chút được không?”'
			},
			options: [
				{
					label: { en: 'Listen to Julia (“…”)', ja: '話を聞く', vi: 'Nghe Julia kể chuyện (Lựa chọn 1)' },
					tone: 'good',
					effect: {
						en: 'Julia recounts how a scarred sailor from Admiral Vals’s fleet saved her from pirates on Yr 15 years ago, uncovering the Julia ↔ Garo connection.',
						ja: 'イル島で海賊に襲われた際、ヴァルス提督配下の男に救われた過去が語られ、ジュリアとガロの繋がりが明らかになる。',
						vi: 'Julia kể lại chuyện được thủy thủ có vết sẹo dưới trướng Đô đốc Vals cứu khỏi hải tặc ở đảo Yr 15 năm trước — xác nhận mối liên hệ giữa Julia và Garo.'
					}
				},
				{
					label: { en: 'Turn away / Decline', ja: '断る・立ち去る', vi: 'Từ chối / Không trò chuyện (Lựa chọn 2)' },
					tone: 'neutral',
					effect: {
						en: 'Julia apologizes (“I understand… Sorry to bother you”) and walks away — the Yr rescue story and connection between them are skipped.',
						ja: 'ジュリアが「そう、わかったわ……」と引き下がり、過去の因縁イベントは発生しない。',
						vi: 'Julia xin lỗi (“Hiểu rồi… Xin lỗi đã làm phiền anh”) rồi rời đi — không mở khóa câu chuyện liên hệ giữa hai người.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MG1_GEVMSG18',
					recordIds: [70, 71, 65608],
					label: { en: 'Julia & Garo Talk (MG1_GEVMSG18)', ja: 'ジュリア＆ガロ会話 (MG1_GEVMSG18)', vi: 'Hội thoại Julia & Garo (MG1_GEVMSG18)' }
				}
			]
		},
		{
			id: 'raffin-flute',
			title: {
				en: 'Raffin’s Wyvern Flute (Promotion Decision)',
				ja: 'ラフィンの竜の笛（クラスチェンジ選択）',
				vi: 'Sáo Rồng của Raffin (Thăng cấp Wyvern Knight)'
			},
			when: {
				en: 'After Map 10 (Runan Route)',
				ja: '第10章クリア後（リュナン軍）',
				vi: 'Sau Chương 10 (Nhánh Runan)'
			},
			charIds: [45, 41],
			prereq: {
				en: 'Recruit Sharon on Map 10 (by keeping Billford/Sharon alive) and keep Raffin in Runan’s party.',
				ja: '第10章でシャロン（＆ビルフォード）を仲間にしてクリア。',
				vi: 'Thu phục Sharon ở Chương 10 và giữ Raffin trong đội Runan.'
			},
			prompt: {
				en: 'Sharon offers Garuda’s Wyvern Flute in the courtyard so Raffin can fly again.',
				ja: 'シャロンがガルーダを呼ぶ竜の笛を差し出す：「よし、ふえをもらおう」／断る',
				vi: 'Sharon đưa cây sáo gọi rồng Garuda cho Raffin để anh trở lại làm Kỵ sĩ Rồng.'
			},
			options: [
				{
					label: { en: 'Accept (“Take the flute” / よし、ふえをもらおう)', ja: '受け取る（「よし、ふえをもらおう」）', vi: 'Nhận sáo (“Chấp nhận”)' },
					tone: 'good',
					effect: {
						en: 'Raffin immediately promotes to Wyvern Knight (flying class + +10 Level Cap) and unlocks his Barge epilogue with Sharon.',
						ja: 'ラフィンがドラゴンナイトへクラスチェンジ（レベル上限+10＆シャロンとバージ再興エンディング）。',
						vi: 'Raffin lập tức thăng cấp Wyvern Knight (hệ bay + tăng +10 giới hạn cấp) và mở kết thúc cùng Sharon.'
					}
				},
				{
					label: { en: 'Refuse (“I can’t go back…”)', ja: '断る（「竜騎士には戻れない」）', vi: 'Từ chối' },
					tone: 'danger',
					effect: {
						en: 'Raffin rejects Garuda, permanently misses his Wyvern promotion, stays a ground/horse knight, and separates from Sharon.',
						ja: 'ドラゴンナイトへの昇格機会を失い、騎馬系のまま進行してシャロンとも別の結末になる。',
						vi: 'Bỏ lỡ vĩnh viễn nghề Wyvern Knight, giữ nguyên dạng kỵ binh thường và chia tay Sharon.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MB1_MB77',
					recordIds: [3, 4, 65546],
					label: { en: 'Read Flute Event (MB1_MB77)', ja: '会話を読む (MB1_MB77)', vi: 'Đọc hội thoại (MB1_MB77)' }
				}
			]
		},
		{
			id: 'shigen-krishna-duel',
			title: {
				en: 'Krishna’s Favor to Shigen (Vega Duel Unlock)',
				ja: 'クリシーヌの頼み（シゲン＆ヴェガ一騎打ち）',
				vi: 'Lời nhờ của Krishna với Shigen (Mở đấu tay đôi Vega)'
			},
			when: {
				en: 'Port Mahl / Senay Coast → Map 14 (Holmes Route)',
				ja: 'セネー海岸 → 第14章（ホームズ軍）',
				vi: 'Bến cảng / Bờ biển Senay → Chương 14 (Holmes)'
			},
			charIds: [87, 38, 14],
			prereq: {
				en: 'Place Vega, Shigen, and Krishna together in Holmes’s party at Split 1 and view Krishna’s prior talk.',
				ja: '第1編成でヴェガ・シゲン・クリシーヌをホームズ隊へ編成。',
				vi: 'Xếp Vega, Shigen và Krishna cùng sang đội Holmes ở Chia quân 1.'
			},
			prompt: {
				en: 'Krishna asks Shigen: “There’s something I need you to do for me. Please, I’ll do anything you ask.”',
				ja: 'クリシーヌ：「あんたに頼みがあるんだ……」（選択肢：「ふーん、まあいいぜ きいてやろう」／断る）',
				vi: 'Krishna nhờ Shigen giúp một chuyện: “Làm ơn, tôi sẽ làm bất cứ điều gì anh muốn.”'
			},
			options: [
				{
					label: { en: 'Hear her out (“Alright, I’ll listen” / ふーん、まあいいぜ きいてやろう)', ja: '聞き入れる（「ふーん、まあいいぜ きいてやろう」）', vi: 'Đồng ý nghe lời nhờ' },
					tone: 'good',
					effect: {
						en: 'Deploy Shigen, Vega, and Krishna on Map 14 to trigger the Shigen vs. Vega duel (both drop to 1 HP & gain permanent mutual support!).',
						ja: '14章に3人出撃でシゲンとヴェガの一騎打ちイベントが発生（両者HP1＆相互支援獲得）。',
						vi: 'Ra trận cả 3 ở Chương 14 để mở màn đấu tay đôi Shigen vs. Vega (cả hai còn 1 HP & nhận Hỗ trợ lẫn nhau!).'
					}
				},
				{
					label: { en: 'Refuse (“Sorry for wasting your time…”)', ja: '断る', vi: 'Từ chối' },
					tone: 'warn',
					effect: {
						en: 'Krishna leaves the conversation; the Map 14 duel and mutual support event are skipped.',
						ja: '一騎打ちイベントおよび相互支援が発生しなくなる。',
						vi: 'Bỏ qua màn đấu tay đôi ở Chương 14 và không kích hoạt hỗ trợ.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MG1_GEVMSG55',
					recordIds: [143, 144, 65681],
					label: { en: 'Krishna’s Request (MG1_GEVMSG55)', ja: '依頼会話 (MG1_GEVMSG55)', vi: 'Lời nhờ (MG1_GEVMSG55)' }
				},
				{
					fileId: 'MB1_MB136',
					recordIds: [5],
					label: { en: 'Map 14 Duel (MB1_MB136)', ja: '一騎打ち (MB1_MB136)', vi: 'Đấu tay đôi (MB1_MB136)' }
				}
			]
		},
		{
			id: 'ocus-milk-choice',
			title: {
				en: 'Ocus Theater: “Would You Like Some Milk?”',
				ja: 'オークス劇場の誘拐イベント（ミルクの選択肢）',
				vi: 'Nhà hát Ocus: Lựa chọn Ly Sữa (Juni vs. Lyria)'
			},
			when: {
				en: 'After Skirmish 4 / Ocus Theater (Holmes Route)',
				ja: '遭遇戦4後・オークス（ホームズ軍）',
				vi: 'Sau Tái chiến 4 / Ocus (Nhánh Holmes)'
			},
			charIds: [53, 29, 75, 85, 37],
			prereq: {
				en: 'Recruit Juni, Xeno, Attrom, and Lyria before liberating Blaad / Split 2.',
				ja: 'ユニ・ゼノ・アトロム・リーリエがホームズ隊に在籍。',
				vi: 'Đã thu phục Juni, Xeno, Attrom và Lyria bên đội Holmes.'
			},
			prompt: {
				en: 'A shady theater owner approaches Juni: “Would you like something to drink? I’ve got some milk here…”',
				ja: '怪しい劇場主がユニにミルクを勧める：「ありがたくいただきます」／「ミルクはきらいです」',
				vi: 'Chủ rạp hát khả nghi mời Juni uống sữa: “Cháu có muốn uống chút sữa không?”'
			},
			options: [
				{
					label: { en: 'Accept Milk (“Really!? Thank you, sir!”)', ja: '飲む（「ありがたくいただきます」）', vi: 'Uống sữa (Juni nhận)' },
					tone: 'good',
					effect: {
						en: 'Juni is drugged and dressed as a Dancer; Xeno & Holmes rescue her, strengthening Xeno ↔ Juni bonding.',
						ja: 'ユニが踊り子にされゼノ＆ホームズが救出。ゼノ↔ユニの掛け合い・支援ルートへ。',
						vi: 'Juni bị chuốc mê và cải trang Vũ nữ; Xeno & Holmes giải cứu, tăng gắn kết Xeno ↔ Juni.'
					}
				},
				{
					label: { en: 'Refuse (“I don’t really like milk”)', ja: '断る（「ミルクはきらいです」）', vi: 'Từ chối (“Cháu ghét uống sữa”)' },
					tone: 'good',
					effect: {
						en: 'Juni walks away safely; Lyria takes her place, triggering Attrom & Holmes to rescue Lyria (Attrom ↔ Lyria focus).',
						ja: 'ユニは難を逃れ、代わりにリーリエが捕まりアトロム＆ホームズが救出（アトロム↔リーリエ重視）。',
						vi: 'Juni rời đi an toàn; Lyria thế chỗ và được Attrom cùng Holmes giải cứu (tăng gắn kết Attrom ↔ Lyria).'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MG1_GEVMSG64',
					recordIds: [174, 175, 176, 177, 178],
					label: { en: 'Theater Event (MG1_GEVMSG64)', ja: '劇場イベント (MG1_GEVMSG64)', vi: 'Sự kiện Rạp hát (MG1_GEVMSG64)' }
				}
			]
		},
		{
			id: 'ligria-shop-clerk',
			title: {
				en: 'Fort Ligria Shopkeeper Offer (Temporary Leave & 50% Discount)',
				ja: 'リグリア砦の店員勧誘（一時離脱＆半額セール）',
				vi: 'Đề nghị Trông Cửa Hàng tại Fort Ligria (Tạm rời đội & Giảm giá 50%)'
			},
			when: {
				en: 'Fort Ligria Armory / Item Shop (Holmes Route)',
				ja: 'リグリア砦・武器屋／道具屋',
				vi: 'Cửa hàng Vũ khí / Vật phẩm Fort Ligria'
			},
			charIds: [37, 20, 38, 31, 3],
			prompt: {
				en: 'The old Armory owner (to male visitors) or Item Shop girl (to female visitors) asks: “How about you work for me here?”',
				ja: '「キミ、ここで店番をやってくれないか？（代わりに仲間には半額で売るよ）」',
				vi: 'Chủ tiệm rủ nhân vật ở lại trông cửa hàng: “Ở lại đây bán hàng giúp ta nhé?”'
			},
			options: [
				{
					label: { en: 'Accept / Stay Behind (up to 2 units: 1 Armory + 1 Item Shop)', ja: '店番を引き受ける（武器屋1名＋道具屋1名まで）', vi: 'Đồng ý trông tiệm (tối đa 2 người: 1 Vũ khí + 1 Vật phẩm)' },
					tone: 'warn',
					effect: {
						en: 'Both chosen characters temporarily leave to grant a 50% discount at those shops, then AUTOMATICALLY REJOIN Holmes in the extra Gargoyle skirmish after Split 3 (MB1_MB128)! (Holmes, Katri, Shigen, and Zieg refuse.)',
						ja: '店番を引き受けた最大2名が一時離脱し各店が半額になるが、第3編成後のリグリア外伝（ガーゴイル遭遇戦 / MB1_MB128）で自動的にホームズ隊へ復帰する！（ホームズ・カトリ・シゲン・ジークは拒否）',
						vi: 'Tối đa 2 nhân vật (1 nam trông tiệm vũ khí, 1 nữ trông tiệm đạo cụ) sẽ tạm rời đội để giảm giá 50%, rồi TỰ ĐỘNG QUAY LẠI đội Holmes ở trận phụ đánh Gargoyle tại Ligria sau Chia quân 3 (MB1_MB128)! (Holmes, Katri, Shigen, Zieg sẽ từ chối.)'
					}
				},
				{
					label: { en: 'Trick: Keep Letena & Kreiss WITHOUT Ezekiel!', ja: '裏技：エゼキエル無しでレティーナ＆クライスを両方残す', vi: 'Mẹo lách luật: Giữ cả Letena & Kreiss KHÔNG CẦN Ezekiel!' },
					tone: 'good',
					effect: {
						en: 'If you recruited Letena without Ezekiel: let Letena die before clearing Map 26, revive her at Morse Tower 6F (*Dakruon), then assign her to tend the Fort Ligria Item Shop. Because she is tending the shop during Split 3, the Kreiss/Letena desertion event is skipped and she rejoins Holmes afterward in the post-Split-3 Gargoyle skirmish — keeping BOTH Kreiss & Letena!',
						ja: 'エゼキエル不在でレティーナを仲間にした場合：26章クリア前にレティーナを一度倒れさせ、モースの塔6Fで蘇生した後にリグリア道具屋の店番にする。第3編成時点で部隊外のため離脱イベントを回避でき、その後のガーゴイル戦でそのまま復帰する！',
						vi: 'Nếu không có Ezekiel mà vẫn muốn giữ cả hai: sau khi thu phục Letena ở C25, hãy để Letena chết trước khi hết C26, hồi sinh tại Tháp Morse tầng 6 (*Dakruon), rồi cho cô vào bán hàng ở Fort Ligria. Do đang trông tiệm lúc Chia quân 3, sự kiện bỏ đi bị bỏ qua và cô tự quay lại đội Holmes ở trận Gargoyle sau Chia quân 3 — giữ trọn cả hai!'
					}
				},
				{
					label: { en: 'Decline (“No thanks”)', ja: '断る', vi: 'Từ chối' },
					tone: 'neutral',
					effect: {
						en: 'Keep full roster immediately and skip the 50% shop discount.',
						ja: '離脱させず手元に戦力を残す（割引は無し）。',
						vi: 'Giữ nguyên quân số ngay lập tức (không có giảm giá 50%).'
					}
				}
			],
			notice: {
				en: 'Support & Trade-Off Notice (No-Ezekiel Bypass): Kreiss ↔ Letena (+15% mutual Hit/Avo/Crit/Crit-Eva) is a built-in static support bond with no unlock event, so it is NOT lost by Morse Tower revival or skipping Split 3. However, without Ezekiel (#43), Letena misses his +15% incoming sibling support (max support drops from +30% to +15%; Letena → Ezekiel +5% outgoing is also unused). Additionally, this uses 1 of 3 Morse Tower revivals, leaves Letena unavailable for Maps 27–30, and rejoins her into Holmes’s army after Split 3—assign Kreiss to Holmes at Split 3 if you want their +15% support active during Maps 31–39.',
				ja: '支援・デメリット補足（エゼキエル無し裏技）：クライス⇔レティーナの相互支援+15%（命中・回避・必殺・必殺回避）は上昇イベント不要の固定値のため、モースの塔での蘇生や第3編成スキップで失われることはありません。ただしエゼキエル（#43）不在のため、レティーナが受ける兄からの支援+15%を失い（最大支援+30%→+15%、レティーナ→エゼキエル+5%も不使用）、モースの塔の蘇生回数を1回消費します。また27〜30章は店番で離脱し、復帰先はホームズ隊固定のため、31〜39章でクライス⇔レティーナ支援を活かすには第3編成でクライスもホームズ隊へ配置してください。',
				vi: 'Lưu ý Hỗ trợ & Đánh đổi (Mẹo không cần Ezekiel): Hỗ trợ hai chiều Kreiss ↔ Letena (+15% Chính xác/Né/Chí mạng/Né chí mạng) là chỉ số hỗ trợ cố định sẵn có, KHÔNG cần sự kiện mở khóa và KHÔNG bị mất khi hồi sinh tại Tháp Morse hay bỏ qua Chia quân 3. Tuy nhiên, vì không có Ezekiel (#43), Letena mất buff hỗ trợ +15% từ anh trai (tổng hỗ trợ nhận tối đa giảm từ +30% xuống +15%, và chiều Letena → Ezekiel +5% cũng không dùng được). Ngoài ra mẹo này tốn 1/3 lượt hồi sinh Tháp Morse, vắng Letena ở C27–C30, và cô tái gia nhập đội Holmes sau Chia quân 3 — nên xếp Kreiss sang đội Holmes ở Chia quân 3 nếu muốn kích hoạt hỗ trợ +15% trong C31–C39.'
			},
			dialogues: [
				{
					fileId: 'MB1_MB111',
					recordIds: [8, 9, 10, 15, 16, 17, 18, 19, 20],
					label: { en: 'Shopkeeper Offers (MB1_MB111)', ja: '店番勧誘 (MB1_MB111)', vi: 'Lời mời trông tiệm (MB1_MB111)' }
				},
				{
					fileId: 'MB1_MB128',
					recordIds: [2, 3],
					label: { en: 'Shopkeepers Rejoin Holmes (MB1_MB128)', ja: '店員キャラ復帰会話 (MB1_MB128)', vi: 'Nhân vật trông tiệm trở lại (MB1_MB128)' }
				}
			]
		},
		{
			id: 'raquel-luca-vow',
			title: {
				en: 'Raquel & Luca’s Vow (Kill Humans vs. Keep Luca)',
				ja: 'ラケルとルカの決断（26章Aクリア後）',
				vi: 'Lời thề của Raquel & Cái chết của Luca (Sau Chương 26A)'
			},
			when: {
				en: 'After Map 26A — Ghost Operation (Runan Route)',
				ja: '第26章Aクリア後（リュナン軍）',
				vi: 'Sau Chương 26A (Nhánh Runan)'
			},
			charIds: [74, 44],
			prereq: {
				en: 'Pick Luca (#44) from Marlon, put BOTH Raquel (#74) and Luca in Runan’s party at Split 2, and deploy both on Map 26A.',
				ja: 'ルカを仲間にし、第2編成でラケル＆ルカをリュナン軍に入れて26章Aを出撃クリア。',
				vi: 'Đã chọn Luca (#44), xếp cả Raquel và Luca sang đội Runan ở Chia quân 2 và cùng ra trận Chương 26A.'
			},
			prompt: {
				en: 'Eugen orders Raquel to leave after she spares a wounded soldier. Choice: “Don’t leave” vs. “Walk away.”',
				ja: 'オイゲンが「とどめを刺せないなら軍を去れ」と迫る：「たちさらない」／「たちさる」',
				vi: 'Eugen ép Raquel rời quân vì không chịu hạ sát tàn binh. Lựa chọn: “Không rời đi” hay “Rời đi”.'
			},
			options: [
				{
					label: { en: 'Stay (“Don’t leave” / たちさらない)', ja: '「たちさらない」', vi: 'Ở lại (“Không rời đi”)' },
					tone: 'danger',
					effect: {
						en: 'The spared enemy ambushes and PERMANENTLY KILLS LUCA; grief breaks Raquel’s vow so she CAN NOW KILL HUMAN ENEMIES.',
						ja: '見逃した敵の反撃でルカが死亡！悲しみからラケルの不殺の誓いが解け、人間にもトドメを刺せるようになる。',
						vi: 'Tên địch đánh lén GIẾT CHẾT LUCA VĨNH VIỄN; Raquel mất anh trai và được gỡ bỏ lời thề (có thể kết liễu kẻ địch người).'
					}
				},
				{
					label: { en: 'Walk away (“たちさる”)', ja: '「たちさる」', vi: 'Rời đi' },
					tone: 'warn',
					effect: {
						en: 'Luca survives, but RAQUEL PERMANENTLY LEAVES the Liberation Army.',
						ja: 'ルカは生存するが、ラケルが軍から永久離脱する。',
						vi: 'Luca sống sót, nhưng RAQUEL SẼ RỜI ĐỘI VĨNH VIỄN.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MB1_MB70',
					recordIds: [0, 1, 2, 3, 4],
					label: { en: 'Map 26A Event (MB1_MB70)', ja: '26章A後イベント (MB1_MB70)', vi: 'Sự kiện Chương 26A (MB1_MB70)' }
				}
			]
		},
		{
			id: 'letena-kreiss-ezekiel',
			title: {
				en: 'Letena’s Plea to Kreiss (Ezekiel Saves Both!)',
				ja: 'レティーナとクライスの離脱分岐（エゼキエル介入）',
				vi: 'Lời cầu xin của Letena & Sự can thiệp của Ezekiel (Chia quân 3)'
			},
			when: {
				en: 'Split 3 Army Organization (if Letena was recruited on Map 25)',
				ja: '第3編成前（レティーナ加入時）',
				vi: 'Trước Chia quân 3 (nếu đã thu phục Letena ở Chương 25)'
			},
			charIds: [31, 3, 43],
			prereq: {
				en: 'Recruit Letena (#31) via her Map 25 chain; have Ezekiel (#43) recruited beforehand to save everyone.',
				ja: '25章でレティーナを加入させ、さらにエゼキエルを仲間にしていること。',
				vi: 'Đã thu phục Letena ở Chương 25; phải có Ezekiel (#43) trong quân để giữ cả hai.'
			},
			prompt: {
				en: 'Letena begs Kreiss to quit fighting: “I want you to leave this army. Please, don’t fight any more!”',
				ja: '「クライス様、軍を抜けてください」→「むりだ、それだけはできない」／「わかった、レティーナのたのみなら……」',
				vi: 'Letena năn nỉ Kreiss giải ngũ: “Xin anh hãy rời quân đội, đừng chiến đấu nữa!”'
			},
			options: [
				{
					label: { en: 'Refuse (“I cannot betray my comrades” / むりだ)', ja: '断る（「むりだ、それだけはできない」）', vi: 'Từ chối (“Tôi không thể phản bội đồng đội”)' },
					tone: 'danger',
					effect: {
						en: 'Letena returns to Verje and PERMANENTLY LEAVES your army; Kreiss stays.',
						ja: 'レティーナのみが永久離脱し、クライスは軍に残る。',
						vi: 'Letena RỜI ĐỘI VĨNH VIỄN; chỉ Kreiss ở lại.'
					}
				},
				{
					label: { en: 'Agree (“Alright…” / わかった) WITH Ezekiel (#43) recruited', ja: '同意（「わかった」）＋ エゼキエル在籍', vi: 'Đồng ý + ĐÃ có Ezekiel (#43)' },
					tone: 'good',
					effect: {
						en: 'TRUE END FOR CHAIN: Letena’s brother Ezekiel steps in, scolds them both, and BOTH Kreiss AND Letena stay permanently!',
						ja: 'ベスト結末：兄エゼキエルが割って入り説得することで、クライスもレティーナも離脱せず両方仲間に残る！',
						vi: 'KẾT QUẢ TỐT NHẤT: Anh trai Ezekiel xuất hiện thuyết phục — CẢ KREISS VÀ LETENA ĐỀU Ở LẠI VĨNH VIỄN!'
					}
				},
				{
					label: { en: 'Agree (“わかった”) WITHOUT Ezekiel', ja: '同意（「わかった」）＋ エゼキエル不在', vi: 'Đồng ý + KHÔNG có Ezekiel' },
					tone: 'danger',
					effect: {
						en: 'Without Ezekiel to stop them, BOTH Kreiss AND Letena desert and leave your army permanently!',
						ja: 'エゼキエルがいないため誰も止められず、クライスとレティーナの両方が永久離脱！',
						vi: 'Không có Ezekiel can ngăn — CẢ HAI KREISS & LETENA RỜI ĐỘI VĨNH VIỄN!'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MG1_GEVMSG66',
					recordIds: [187, 188, 189, 65726],
					label: { en: 'Read Split 3 Plea (MG1_GEVMSG66)', ja: '説得イベント (MG1_GEVMSG66)', vi: 'Đọc thoại Chia quân 3 (MG1_GEVMSG66)' }
				}
			]
		},
		{
			id: 'julia-shigen-banquet',
			title: {
				en: 'Granada Banquet: “Can You Stay a Little Bit Longer?”',
				ja: 'グラナダ祝勝会：ジュリアとシゲンの夜会話',
				vi: 'Tiệc mừng Granada: Lời thì thầm của Julia với Shigen'
			},
			when: {
				en: 'After Map 29 (Holmes Route)',
				ja: '第29章クリア後（ホームズ軍）',
				vi: 'Sau Chương 29 (Nhánh Holmes)'
			},
			charIds: [9, 38, 37, 2],
			prereq: {
				en: 'Keep both Julia (#9) and Shigen (#38) alive in Holmes’s party after liberating Granada on Map 29.',
				ja: '29章クリア時点でジュリアとシゲンがホームズ隊に生存在籍。',
				vi: 'Cả Julia (#9) và Shigen (#38) đều còn sống trong quân Holmes sau Chương 29.'
			},
			prompt: {
				en: 'After Holmes teases Julia until she cries herself to sleep, she asks Shigen: “I don’t want to be alone… Can you stay a little bit longer?”',
				ja: 'ジュリア：「一人にしないで……少しの間そばにいて？」（選択肢：「いいぜ、すこしのあいだなら」／断る）',
				vi: 'Sau khi bị Holmes trêu chọc tới phát khóc, Julia hỏi Shigen: “Anh ở lại thêm chút nữa được không?”'
			},
			options: [
				{
					label: { en: 'Stay (“Alright, for a little while” / いいぜ、すこしのあいだなら)', ja: '残る（「いいぜ、すこしのあいだなら」）', vi: 'Ở lại cùng Julia' },
					tone: 'good',
					effect: {
						en: 'Shigen stays beside Julia and reassures her about her Zoan childhood, deepening their bond and shared Yr ending.',
						ja: 'シゲンがジュリアを慰める特別イベントが発生し、両者の絆・ゾーア帰還展開へ繋がる。',
						vi: 'Shigen ở lại an ủi Julia về tuổi thơ tộc Zoa, mở khóa cảnh gắn kết đặc biệt của hai người.'
					}
				},
				{
					label: { en: 'Leave (“Go back to sleep…”)', ja: '立ち去る', vi: 'Rời đi' },
					tone: 'neutral',
					effect: {
						en: 'Julia says “Never mind, it’s fine…” and skips the follow-up childhood reassurance scene.',
						ja: 'ジュリアが身を引き、追加会話イベントをスキップする。',
						vi: 'Julia nói “Không sao đâu…” và bỏ qua đoạn hồi tưởng tuổi thơ.'
					}
				}
			],
			dialogues: [
				{
					fileId: 'MB1_MB147',
					recordIds: [0, 1, 65538],
					label: { en: 'Granada Banquet (MB1_MB147)', ja: '祝勝会 (MB1_MB147)', vi: 'Tiệc Granada (MB1_MB147)' }
				}
			]
		}
	];

	interface OtherSecretGuide {
		id: string;
		category: 'combat' | 'glitch' | 'trick' | 'unlock';
		badge: LocalizedText;
		title: LocalizedText;
		summary: LocalizedText;
		charIds: number[];
		itemIds?: number[];
		steps: LocalizedText[];
		warning?: LocalizedText;
		credits: Array<{ name: string; url: string }>;
	}

	const otherSecrets: OtherSecretGuide[] = [
		{
			id: 'triangle-attack',
			category: 'combat',
			badge: { en: 'Hidden Combat Art', ja: '隠し必殺技', vi: 'Tuyệt chiêu ẩn' },
			title: {
				en: 'Pegasus Sisters — Triangle Attack',
				ja: 'ペガサス三姉妹 — トライアングルアタック',
				vi: 'Tam Muội Pegasus — Đòn Tấn Công Tam Giác (Triangle Attack)'
			},
			summary: {
				en: 'Although TearRing Saga omits any cut-in animation or skill name for legal reasons, the three Pegasus Sisters preserve the classic hidden Triangle Attack mechanic: surrounding a target guarantees a 100% Critical Hit.',
				ja: '作中に専用演出や技名の表記はありませんが、ペガサス三姉妹（マーテル・フラウ・ヴェーヌ）が敵を囲むと伝統のトライアングルアタックが発動し、確定必殺となります。',
				vi: 'Dù TearRing Saga không hiện tên kỹ năng hay hoạt cảnh riêng, ba chị em Kỵ sĩ Thiên mã (Martel, Frau, Verna) vẫn giữ cơ chế Đòn Tam Giác kinh điển: vây quanh mục tiêu để tung đòn Chí mạng 100%.'
			},
			charIds: [15, 34, 73],
			steps: [
				{
					en: 'Recruit all three sisters: Martel (#15), Frau (#34), and eldest sister Verna (#73, joins on Holmes’s route).',
					ja: 'マーテル・フラウ・ヴェーヌ（ホームズ軍）の3人全員を仲間にする。',
					vi: 'Thu phục đủ cả 3 chị em: Martel (#15), Frau (#34) và chị cả Verna (#73 bên tuyến Holmes).'
				},
				{
					en: 'Move two of the sisters into tiles adjacent to the target enemy so all three form a surrounding triangle around it (opposite or 3 orthogonal sides).',
					ja: '先に2人のペガサス姉妹を敵の隣接マスへ配置し、3人目でその敵を囲む三角形になる位置から攻撃を仕掛ける。',
					vi: 'Đặt 2 chị em đứng áp sát kẻ địch theo thế kẹp, rồi cho người thứ 3 bay vào ô còn lại tạo thế tam giác xung quanh mục tiêu.'
				},
				{
					en: 'Initiate the attack with the 3rd sister to trigger a guaranteed Critical Hit (only nullified if the target possesses Crit Immunity / Awareness).',
					ja: '3人目の攻撃は「必殺無効（見切り）」を持たない敵に対して100%必殺になる。',
					vi: 'Đòn đánh của người thứ 3 tự động kích hoạt Chí mạng chắc chắn 100% (trừ khi địch có Miễn Chí mạng / Awareness).'
				}
			],
			credits: [
				{ name: 'Fire Emblem WoD', url: 'https://www.fireemblemwod.com/trs/ENG_trucos.htm' },
				{ name: 'Fire Emblem Wiki', url: 'https://fireemblemwiki.org/wiki/Triangle_Attack' },
				{ name: 'RRPG.jp', url: 'https://rrpg.jp/trs/etc/ugoha.html' }
			]
		},
		{
			id: 'krisheena-duplication',
			category: 'glitch',
			badge: { en: 'Famous Glitch', ja: '有名バグ・増殖', vi: 'Lỗi kinh điển' },
			title: {
				en: 'Krisheena Clone & Infinite Item Duplication Glitch',
				ja: 'クリシーヌ増殖＆アイテム無限増殖バグ',
				vi: 'Nhân bản Krishna & Nhân đôi Vật phẩm Vô hạn'
			},
			summary: {
				en: 'One of TearRing Saga’s most famous PS1 exploits creates a duplicate Krisheena whose inventory pointer mirrors the original, allowing unlimited duplication of weapons, staves, and stat boosters.',
				ja: '特定手順でクリシーヌを復活・会話させることで2人目のクリシーヌが出現し、編成画面を経由してアイテム・能力上昇薬・☆武器を無限複製できる有名なバグ技です。',
				vi: 'Lỗi nổi tiếng nhất bản PS1: tạo ra một bản sao Krishna dùng chung vùng nhớ túi đồ với bản gốc, giúp nhân bản vô hạn vũ khí sao, trượng và thuốc tăng chỉ số.'
			},
			charIds: [87, 38, 14, 37],
			itemIds: [171],
			steps: [
				{
					en: 'Place Krisheena (#87), Shigen (#38), and Vega (#14) in Holmes’s party at Split 1 and trigger the Shigen–Vega event.',
					ja: '第1編成でクリシーヌ・シゲン・ヴェガをホームズ隊へ入れ、シゲン＆ヴェガのイベントを見る。',
					vi: 'Ở Chia quân 1, xếp Krishna (#87), Shigen (#38) và Vega (#14) vào đội Holmes và kích hoạt sự kiện Shigen – Vega.'
				},
				{
					en: 'Have Krisheena fall in battle before clearing Map 29, then enter Morse Tower 6F and revive her with *Dakruon.',
					ja: '29章以前にクリシーヌを一度戦闘不能（死亡）にし、モースの塔6Fで☆ダクリュオンを使って蘇生する。',
					vi: 'Để Krishna tử trận trước Chương 29, sau đó vào Đền Hồi Sinh tầng 6 Tháp Morse và hồi sinh cô bằng *Dakruon.'
				},
				{
					en: 'Re-enter Morse Tower, climb to 5F with revived Krisheena deployed, and have Shigen (or Holmes) talk to her — a duplicate Krisheena appears at the bottom of your party roster.',
					ja: '再びモースの塔5Fへ進み、復活させたクリシーヌにシゲン（またはホームズ）で話しかけると部隊末尾に2人目が出現する。',
					vi: 'Vào lại Tháp Morse lên tầng 5 cùng Krishna vừa hồi sinh và cho Shigen (hoặc Holmes) nói chuyện — một bản sao Krishna sẽ xuất hiện ở cuối danh sách quân.'
				},
				{
					en: 'To duplicate items safely: put items into the CLONE’s inventory, exit the prep/inventory screen, and pull the items out from the ORIGINAL Krisheena.',
					ja: '複製手順：増殖したいアイテムを「コピー（末尾側）」に預けて編成画面を閉じ、「オリジナル」側から引き出すと両方に残る。',
					vi: 'Cách nhân đồ an toàn: cất đồ vào túi BẢN SAO ở cuối danh sách, thoát màn hình chuẩn bị, rồi rút đồ đó ra từ túi Krishna BẢN GỐC.'
				}
			],
			warning: {
				en: 'Caution: NEVER place items in the original and pull from the clone, and save in a separate slot before trying — reversing the direction can overwrite or erase items.',
				ja: '注意：オリジナルに預けてコピーから引き出す逆手順はデータ上書き・アイテム消失の恐れがあるため厳禁です。必ず別セーブを残して実行してください。',
				vi: 'Cảnh báo: TUYỆT ĐỐI không bỏ vào bản gốc rồi rút từ bản sao (ngược chiều sẽ ghi đè làm mất vật phẩm!). Luôn lưu riêng một file dự phòng trước khi thử.'
			},
			credits: [
				{ name: 'Fire Emblem WoD', url: 'https://www.fireemblemwod.com/trs/ENG_trucos.htm' },
				{ name: 'RRPG.jp', url: 'https://rrpg.jp/trs/etc/ugoha.html' },
				{ name: 'GameFAQs', url: 'https://gamefaqs.gamespot.com/ps/476124-tearring-saga-yutona-eiyuu-senki/faqs' }
			]
		},
		{
			id: 'star-weapon-50-kills',
			category: 'combat',
			badge: { en: 'Hidden Mechanic', ja: '隠し成長・呪い', vi: 'Cơ chế ẩn' },
			title: {
				en: '50-Kill Critical Weapons & Red-Star Curse Mechanic',
				ja: '武器50キル「青★必殺覚醒」＆100キル「赤★呪い」仕様',
				vi: 'Thức tỉnh Sao Xanh 50 mạng & Lời nguyền Sao Đỏ 100 mạng'
			},
			summary: {
				en: 'Inherited from Genealogy of the Holy War, standard weapons track total enemy kills: passing 50 kills awakens a Blue Star that grants up to +50% Crit, while high kills risk turning into a cursed Red Star.',
				ja: '通常武器は撃破数50を超えると青い★が付き、以降の撃破数に応じて最大+50%の必殺補正を得ます。一方100キル付近では使用者に反動を与える赤い呪い★へ変化することがあります。',
				vi: 'Kế thừa từ Mộc Đế 4, vũ khí thường tự đếm số địch hạ gục: vượt mốc 50 mạng sẽ hiện Sao Xanh cộng tối đa +50% Chí mạng, nhưng lên 100 mạng có nguy cơ hóa Sao Đỏ phản dame.'
			},
			charIds: [12],
			steps: [
				{
					en: '50–100 Kills (Blue Star): Once a weapon reaches 50 kills, every additional kill adds +1% Critical Rate (capping at +50% Crit at 100 kills).',
					ja: '青★ボーナス：撃破50以降、1キルごとに必殺+1%（100キルで最大+50%）。アイコンが水色の間は安全。',
					vi: 'Sao Xanh (50–100 mạng): Mỗi mạng hạ thêm từ mốc 50 trở đi cộng +1% Chí mạng (tối đa +50% ở 100 mạng).'
				},
				{
					en: 'Red Star Curse: Upon hitting 100 kills, there is a (50 − Holder’s LUK)% chance the star turns Red (Cursed). In combat, a Red Star weapon has a (31 − LUK)% chance to backfire and damage its wielder.',
					ja: '赤★（呪い）：100キル達成時に (50 - 所持者LUK)% で呪い状態になり、戦闘時 (31 - LUK)% で自傷ダメージが発生する。',
					vi: 'Lời nguyền Sao Đỏ: Đạt 100 mạng có tỷ lệ (50 − LUK)% bị hóa Sao Đỏ; khi đánh có xác suất (31 − LUK)% tự làm bị thương chủ nhân.'
				},
				{
					en: 'Immunity & Tip: Zieg (#12) is immune to Red Star self-damage, and equipping a high-LUK unit (or Miracle Charm) minimizes curse chance.',
					ja: 'ジークは呪い効果を無効化できるほか、高LUKキャラに持たせることで赤★化や自傷率を大幅に抑えられます。',
					vi: 'Mẹo: Zieg (#12) miễn nhiễm phản dame Sao Đỏ; ngoài ra hãy đưa vũ khí chạm mốc 100 cho nhân vật có LUK cao.'
				}
			],
			credits: [
				{ name: 'Fire Emblem Wiki', url: 'https://fireemblemwiki.org/wiki/TearRing_Saga:_Utna_Heroes_Saga' },
				{ name: 'Fire Emblem WoD', url: 'https://www.fireemblemwod.com/trs/' }
			]
		},
		{
			id: 'double-magic-staff',
			category: 'trick',
			badge: { en: 'Item Trick', ja: '2本入手小ネタ', vi: 'Mẹo nhận đồ đôi' },
			title: {
				en: 'Obtain Two Copies of *Ensorcel (Magic Staff)',
				ja: '☆まりょくの杖（Magic Staff）を2本入手する小ネタ',
				vi: 'Mẹo nhận 2 cây trượng *Ensorcel (Tăng Ma lực +7)'
			},
			summary: {
				en: 'During the Mars Temple event on Holmes’s route after Split 1, filling Mel’s inventory triggers an overflow quirk that deposits TWO copies of *Ensorcel (+7 MAG boost) into your Item Bank.',
				ja: '第1編成後のホームズ隊マルス神殿イベントで、メルの持ち物を8個すべて埋めておくと、アイテムバンクに☆まりょくの杖がなぜか2本送られます。',
				vi: 'Khi đến Đền Mars bên tuyến Holmes sau Chia quân 1, nếu túi đồ của Mel đã chật kín 8 ô thì kho đồ (Item Bank) sẽ tự động nhận được tận 2 cây trượng *Ensorcel.'
			},
			charIds: [21, 37],
			itemIds: [121],
			steps: [
				{
					en: 'Place Mel (#21) into Holmes’s squad during Split 1 so she attends the Mars Temple scene.',
					ja: '第1編成でメルをホームズ隊側へ編成しておく。',
					vi: 'Chuyển Mel (#21) sang đội Holmes ở Chia quân 1 để cô tham gia sự kiện Đền Mars.'
				},
				{
					en: 'Before triggering the Mars Temple event, fill all 8 inventory slots on Mel with cheap items or staves.',
					ja: 'マルス神殿のイベントに入る前に、メルのアイテム欄8枠をすべて埋めて満杯にしておく。',
					vi: 'Trước khi vào Đền Mars, nhét đầy cả 8 ô hành trang của Mel bằng bất kỳ vật phẩm nào.'
				},
				{
					en: 'View the Mars Temple cutscene — unable to add to Mel’s hands, the script overflows and stores 2 copies of *Ensorcel in your convoy.',
					ja: 'イベント後、手持ちに入らない処理が重複してバンクに「☆まりょくの杖」が2本格納される。',
					vi: 'Sau đoạn hội thoại, hệ thống xử lý tràn ô túi đồ sẽ gửi hẳn 2 cây *Ensorcel vào kho chung.'
				}
			],
			credits: [{ name: 'RRPG.jp', url: 'https://rrpg.jp/trs/etc/ugoha.html' }]
		},
		{
			id: 'dullahan-revive-arena',
			category: 'trick',
			badge: { en: 'Personal Weapon Secret', ja: '専用武器の隠し効果', vi: 'Hiệu ứng ẩn vũ khí' },
			title: {
				en: 'Shigen’s *Dullahan Auto-Revive & Arena Block',
				ja: 'シゲン専用剣☆デュラハン：自動復活と闘技場の法則',
				vi: 'Kiếm *Dullahan của Shigen: Tự Hồi Sinh & Cấm Đấu Trường'
			},
			summary: {
				en: 'Shigen’s signature sword *Dullahan acts like an extra-charge Miracle Charm: if Shigen takes lethal damage while carrying it, it spends 1 durability to immediately restore him to full HP.',
				ja: 'シゲン専用剣☆デュラハンは所持中に致死ダメージを受けても耐久を1消費してHP全快で即復活する隠し効果があります（エリクサー所持時はそちらを優先消費）。',
				vi: 'Thanh kiếm riêng *Dullahan của Shigen có hiệu ứng ẩn tự động hồi đầy HP ngay khi anh bị hạ gục (tốn 1 độ bền; ưu tiên tiêu thụ Elixir nếu đang mang).'
			},
			charIds: [38],
			itemIds: [23, 131, 132],
			steps: [
				{
					en: 'Priority order: If Shigen also carries an Elixir (131), the game consumes the Elixir instead of a *Dullahan durability point — store spare Elixirs elsewhere if you want *Dullahan to trigger.',
					ja: '消費優先順位：手持ちにエリクサーがある場合はエリクサーが先に消費されます。',
					vi: 'Thứ tự ưu tiên: Nếu Shigen cầm Elixir, game sẽ dùng Elixir trước khi trừ độ bền kiếm.'
				},
				{
					en: 'Arena restriction: Because *Dullahan grants auto-revive, Shigen is blocked from entering any Arena while *Dullahan is in his inventory (deposit it in the supply bank first).',
					ja: '闘技場制限：☆デュラハンを手持ちに入れたままでは闘技場に入場できないため、利用時はバンク等へ預ける必要があります。',
					vi: 'Lưu ý Đấu trường: Khi trong người đang cầm *Dullahan, Shigen không thể bước vào Đấu trường — hãy cất kiếm vào kho trước.'
				}
			],
			credits: [{ name: 'Fire Emblem Wiki', url: 'https://fireemblemwiki.org/wiki/Dullahan' }]
		},
		{
			id: 'narcus-gold-dodge',
			category: 'trick',
			badge: { en: 'Gold Saver', ja: '資金防衛テクニック', vi: 'Mẹo giữ tiền' },
			title: {
				en: 'Map 9 (BM90): Dodging Narcus’s Half-Gold Tax & Guild Key Tile',
				ja: '第9章 ナルサスの所持金半減対策＆ギルドのカギ拾い',
				vi: 'Chương 9 (BM90): Né Thuế Cướp 50% Vàng của Narcus'
			},
			summary: {
				en: 'Recruiting Narcus on Map 9 triggers a scripted end-of-map cutscene where he steals half of Runan’s liquid gold. Plan ahead before finishing the map so you lose almost nothing.',
				ja: '第9章でナルサスを仲間にすると、クリア時にリュナン軍の手持ち資金を半分盗んでいきます。事前に資金を使い切るか換金袋のまま残して被害を防ぎましょう。',
				vi: 'Thu phục Narcus ở Chương 9 sẽ kích hoạt cảnh cuối màn tên trộm này cuỗm mất một nửa tiền mặt của Runan. Hãy tiêu bớt tiền hoặc giữ nguyên Túi vàng trước khi qua màn!'
			},
			charIds: [13, 1],
			itemIds: [138],
			steps: [
				{
					en: 'Before seizing Map 9, spend Runan’s pooled Gold at the Map 9 shop / Secret House (4, 2) or leave Gold Bags unsold in unit inventories.',
					ja: 'クリア前に第9章の武器屋や秘密の店（要カギ）で買い物を済ませ、金塊系アイテムは売らずに保持しておく。',
					vi: 'Trước khi kết thúc Chương 9, tiêu hết tiền tại cửa hàng hoặc giữ nguyên Túi vàng trong rương chưa bán.'
				},
				{
					en: 'Move Narcus 2 tiles east of his starting position to (22, 13) to pick up the hidden *Member Key, then send a unit to NW house (4, 2) for Map 9’s Secret Shop.',
					ja: 'ナルサス加入地点から東へ2マスの砂地 (22, 13) で「☆ギルドのカギ」を拾い、すぐ北西の民家 (4, 2) の秘密の店で所持金を投資する。',
					vi: 'Cho Narcus đi 2 ô về đông tới (22, 13) để nhặt *Member Key (Guild Key), rồi vào ngay ngôi nhà tây bắc (4, 2) mua hàng hiếm.'
				}
			],
			credits: [
				{ name: 'GameFAQs', url: 'https://gamefaqs.gamespot.com/ps/476124-tearring-saga-yutona-eiyuu-senki/faqs' },
				{ name: 'Fire Emblem WoD', url: 'https://www.fireemblemwod.com/trs/' }
			]
		},
		{
			id: 'skill-cap-dakruon-transfer',
			category: 'trick',
			badge: { en: 'Advanced Routing', ja: '上級テクニック', vi: 'Kỹ thuật nâng cao' },
			title: {
				en: '6-Skill Dojo Cap Bypass & *Dakruon Route Transfer',
				ja: 'スキル6枠上限回避（下馬/変身）＆☆ダクリュオン移籍技',
				vi: 'Vượt giới hạn 6 Kỹ năng ở Võ đường & Chuyển quân bằng *Dakruon'
			},
			summary: {
				en: 'Two clever engine quirks: temporarily hiding class-bound skills so 6/6 units can learn Dojo skills, and reviving fallen Runan-route allies to shift them into Holmes’s free-roam squad.',
				ja: '訓練所では「現在表示されているスキル数」のみを参照するため、下馬や変身で空きを作って習得できます。また第3編成前に☆ダクリュオンを使うとリュナン軍キャラもホームズ隊に合流できます。',
				vi: 'Hai mẹo cực hay từ cơ chế game: xuống ngựa/biến hình để tạm ẩn kỹ năng nghề giúp học thêm kỹ năng ở Võ đường, và dùng *Dakruon để chuyển tướng nhánh Runan sang đội Holmes luyện cấp.'
			},
			charIds: [13, 37],
			itemIds: [171],
			steps: [
				{
					en: '6-Skill Bypass: Mounted knights or Narcus when disguised lose innate class skills while transformed/dismounted — freeing a temporary slot to buy a skill at Brahd or learn a Map 30 Dojo art.',
					ja: 'スキル枠圧縮：騎乗系は下馬する、ナルサスは別兵種へ変身することで一時的に個人スキル枠を空け、7つ目のスキルを習得可能。',
					vi: 'Vượt mốc 6 kỹ năng: Kỵ sĩ xuống ngựa (hoặc Narcus hóa thân sang nghề khác) sẽ tạm ẩn kỹ năng mặc định của nghề, tạo ô trống tạm thời để học thêm kỹ năng mới ở Võ đường.'
				},
				{
					en: '*Dakruon Route Transfer: Letting an ally on Runan’s route fall before Map 29 and reviving them at Morse Tower 6F places them in Holmes’s party (enabling World Map & Arena grinding before Split 3).',
					ja: 'ダクリュオン移籍：リュナン軍の育成したいキャラを24〜26章で一度倒れさせ、第3編成前にモースの塔6Fで蘇生するとホームズ隊に加わり、遭遇戦・闘技場で自由に鍛えられる。',
					vi: 'Chuyển nhánh bằng *Dakruon: Để một tướng nhánh Runan tử trận trước Chia quân 3 rồi hồi sinh tại tầng 6 Tháp Morse sẽ đưa họ về đội Holmes để cày cấp tự do.'
				}
			],
			credits: [{ name: 'RRPG.jp', url: 'https://rrpg.jp/trs/etc/ugoha.html' }]
		},
		{
			id: 'true-ending-sound-room',
			category: 'unlock',
			badge: { en: 'Post-Game & Secrets', ja: '隠しセリフ・特典', vi: 'Mở khóa & Hậu truyện' },
			title: {
				en: '“True Genesis of Lieberia” All-Alive Epilogue & Extras',
				ja: '全員生存隠しイベント「真実のリーベリア創世記」＆特典仕様',
				vi: 'Lời thoại ẩn Kết thúc “Khởi nguyên Lieberia” & Tính năng phụ'
			},
			summary: {
				en: 'Clear Map 40 with every recruited playable ally alive (including revived units) to unlock extra world-lore epilogue dialogue from Holmes at West Senay Sea, alongside Clear Data & Sound Room rules.',
				ja: '仲間を1人も失わず（モースの塔での蘇生込みで）最終章をクリアすると、セネー海西のエピローグでホームズが世界の真実を語る追加セリフが解放されます。',
				vi: 'Hoàn thành Chương 40 với toàn bộ đồng minh đã thu phục đều còn sống (tính cả người được hồi sinh bằng *Dakruon) để mở khóa đoạn thoại bí mật của Holmes về nguồn gốc thế giới.'
			},
			charIds: [37, 1, 10, 20],
			steps: [
				{
					en: 'All-Alive Epilogue: Keep all recruited allies alive (any fallen unit revived via *Dakruon counts as alive!). Holmes delivers extra lore dialogue on the continent’s true creation.',
					ja: '隠しエピローグ条件：クリア時点で仲間全員生存（未加入NGだが、蘇生済みならOK）。ホームズの追加セリフが発生。',
					vi: 'Điều kiện mở thoại ẩn: Giữ toàn bộ nhân vật đã thu phục đều còn sống lúc qua Chương 40 (người được hồi sinh bằng *Dakruon vẫn được tính!).'
				},
				{
					en: 'Clear Save & Sound Room: TearRing Saga has no New Game+ stat carry-over, but saving Clear Data unlocks 2-Player VS Mode squads, while Sound Room tracks unlock as you hear them and save.',
					ja: '周回・サウンドテスト：強くてニューゲームは非搭載ですが、クリアデータから2P対戦モード用データを保存でき、サウンドルームは再生後にセーブすることで順次解放されます。',
					vi: 'Clear Save & Sound Room: Game không có chế độ chơi lại giữ cấp (New Game+), nhưng Clear Data dùng để đấu 2P VS Arena và Phòng Nhạc sẽ mở khóa các bản nhạc bạn đã nghe qua rồi lưu game.'
				}
			],
			credits: [
				{ name: 'RRPG.jp', url: 'https://rrpg.jp/trs/etc/ugoha.html' },
				{ name: 'Fire Emblem WoD', url: 'https://www.fireemblemwod.com/trs/ENG_trucos.htm' }
			]
		}
	];

	const communitySources = [
		{
			name: 'Fire Emblem WoD — TearRing Saga Tricks & Secrets (ENG_trucos.htm)',
			note: {
				en: 'Source reference for the Pegasus Triangle Attack, Krisheena cloning exploit, Letena & Raquel chains, and secret maps.',
				ja: 'トライアングルアタック、クリシーヌ増殖技、レティーナ＆ラケル関連の攻略情報元。',
				vi: 'Nguồn tham khảo Đòn Tam Giác Pegasus, lỗi nhân bản Krishna, chuỗi Letena & Raquel và các mẹo bí mật.'
			},
			url: 'https://www.fireemblemwod.com/trs/ENG_trucos.htm'
		},
		{
			name: 'RRPG.jp — 裏技・小ネタ (TearRing Saga Secrets)',
			note: {
				en: 'Japanese community archive covering Double Magic Staff overflow, 6-skill bypass, *Dakruon transfers, and the All-Alive epilogue.',
				ja: '☆まりょくの杖2本入手、スキル枠圧縮、☆ダクリュオン移籍、全員生存エンディング等の詳細情報元。',
				vi: 'Tư liệu cộng đồng Nhật Bản về mẹo 2 trượng Ma lực, vượt giới hạn 6 kỹ năng, chuyển nhánh *Dakruon và thoại kết thúc ẩn.'
			},
			url: 'https://rrpg.jp/trs/etc/ugoha.html'
		},
		{
			name: 'Fire Emblem Wiki — TearRing Saga Mechanics & Items',
			note: {
				en: 'Wiki documentation for *Dullahan auto-revive priority rules, Triangle Attack mechanics, and Star Weapon crit/curse formulas.',
				ja: '☆デュラハン自動復活の優先仕様、トライアングルアタック、撃破数★仕様の解説元。',
				vi: 'Tài liệu chi tiết về cơ chế tự hồi sinh *Dullahan, Đòn Tam Giác và công thức vũ khí 50/100 mạng.'
			},
			url: 'https://fireemblemwiki.org/wiki/TearRing_Saga:_Utna_Heroes_Saga'
		},
		{
			name: 'GameFAQs — TearRing Saga FAQs & Community Guides',
			note: {
				en: 'English community walkthroughs covering Map 9 Narcus tax tricks, Arena tips, and item duplication notes.',
				ja: '第9章ナルサスの所持金対策や闘技場・アイテム関連の海外攻略FAQ。',
				vi: 'Hướng dẫn cộng đồng về mẹo né thuế Narcus Chương 9, đấu trường và các mẹo nhân đồ.'
			},
			url: 'https://gamefaqs.gamespot.com/ps/476124-tearring-saga-yutona-eiyuu-senki/faqs'
		}
	];

	let wtData = $state<WalkthroughData | null>(null);
	let items = $state<TrsItem[]>([]);
	let characters = $state<Character[]>([]);
	let classes = $state<TrsClass[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let relationships = $state<RelationshipsData | null>(null);
	let shopsData = $state<ShopsData | null>(null);
	let mapMetaList = $state<MapIndexEntry[]>([]);
	let bm73Detail = $state<MapDetail | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');
	let activeTab = $state<SecretTab>('secrets');

	let hoveredTreasureIdx = $state<number | null>(null);
	let pinnedTreasureIdx = $state<number | null>(null);

	let ocusFilter = $state<OcusFilter>('all');
	let hoveredOcusIdx = $state<number | null>(null);
	let pinnedOcusIdx = $state<number | null>(null);

	let hoveredDojoIdx = $state<number | null>(null);
	let pinnedDojoIdx = $state<number | null>(null);

	let inspectedChar = $state<Character | null>(null);
	let hoveredItem = $state<TrsItem | null>(null);
	let hoverPos = $state({ left: 16, top: 16 });
	let dialogueModalState = $state<{
		fileId: string;
		highlightRecordId?: number | null;
		highlightRecordIds?: number[] | null;
		title?: string;
	} | null>(null);

	function showItemHover(item: TrsItem, e: MouseEvent | FocusEvent) {
		hoveredItem = item;
		const target = e.currentTarget as HTMLElement | null;
		if ('clientX' in e && typeof e.clientX === 'number' && (e.clientX !== 0 || e.clientY !== 0)) {
			hoverPos = computeItemHoverPos(target, e.clientX, e.clientY);
		} else {
			hoverPos = computeItemHoverPos(target);
		}
	}

	function moveItemHover(e: MouseEvent) {
		if (!hoveredItem) return;
		hoverPos = computeItemHoverPos(e.currentTarget as HTMLElement | null, e.clientX, e.clientY);
	}

	function hideItemHover() {
		hoveredItem = null;
	}

	let activeTreasureIdx = $derived(hoveredTreasureIdx ?? pinnedTreasureIdx);
	let activeOcusIdx = $derived(hoveredOcusIdx ?? pinnedOcusIdx);
	let activeDojoIdx = $derived(hoveredDojoIdx ?? pinnedDojoIdx);

	const VALID_TABS: readonly SecretTab[] = [
		'secrets',
		'treasures',
		'skills',
		'shops',
		'arenas',
		'morse',
		'others'
	];

	const SECTION_TO_TAB: Record<string, SecretTab> = {
		'secret-a': 'secrets',
		'secret-b': 'secrets',
		'secret-c': 'secrets',
		'secret-d': 'secrets',
		'secret-e': 'secrets',
		'secret-f': 'secrets',
		'secret-g': 'secrets',
		'sec-dialogue-choices': 'secrets',
		'treasures-map9': 'treasures',
		'treasures-bm73': 'treasures',
		'treasures-map25': 'treasures',
		'skills-map30': 'skills',
		'skills-story': 'skills',
		'skills-guilds': 'skills',
		'secret-shops': 'shops',
		'arena-locations': 'arenas',
		'arena-rules': 'arenas',
		'arena-enemies': 'arenas',
		'arena-tips': 'arenas',
		'morse-overview': 'morse',
		'morse-floors': 'morse',
		'morse-skirmishes': 'morse',
		'morse-mechanics': 'morse',
		'others-tricks': 'others',
		'others-credits': 'others'
	};

	function selectTab(tab: SecretTab) {
		activeTab = tab;
		hoveredItem = null;
		pushHash(tab);
	}

	async function applyHashFromLocation(scroll = true) {
		hoveredItem = null;
		const h = readHash();
		if (!h) {
			const qTab = page.url.searchParams.get('tab');
			if (qTab && (VALID_TABS as readonly string[]).includes(qTab)) {
				activeTab = qTab as SecretTab;
			}
			return;
		}
		if ((VALID_TABS as readonly string[]).includes(h)) {
			activeTab = h as SecretTab;
			return;
		}
		const mappedTab = SECTION_TO_TAB[h];
		if (mappedTab) {
			activeTab = mappedTab;
			if (scroll) {
				await tick();
				scrollToAnchor(h === 'sec-dialogue-choices' ? 'secret-g' : h);
			}
		}
	}

	onMount(async () => {
		void applyHashFromLocation(false);
		try {
			const [wt, it, sh, ch, cl, sk, rel, mps, b73] = await Promise.all([
				fetchData<WalkthroughData>('walkthrough.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<ShopsData>('shops.json'),
				fetchData<Character[]>('characters.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<RelationshipsData>('relationships.json'),
				fetchData<MapIndexEntry[]>('maps/index.json'),
				fetchData<MapDetail>('maps/BM73.json')
			]);
			wtData = wt;
			items = it;
			shopsData = sh;
			characters = ch;
			classes = cl;
			skills = sk;
			relationships = rel;
			mapMetaList = mps;
			bm73Detail = b73;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
			await applyHashFromLocation(true);
		}
	});

	let itemMap = $derived(new Map(items.map((i) => [i.id, i])));
	let charMap = $derived(new Map(characters.map((c) => [c.id, c])));
	let classMap = $derived(new Map(classes.map((c) => [c.id, c])));
	let skillMap = $derived(new Map(skills.map((s) => [s.id, s])));
	let mapMetaById = $derived(new Map(mapMetaList.map((m) => [m.mapId.toUpperCase(), m])));

	let desertTreasures = $derived(wtData?.desertTreasures ?? []);
	let activeTreasure = $derived(
		activeTreasureIdx != null
			? (desertTreasures.find((d) => d.index === activeTreasureIdx) ?? null)
			: null
	);

	let ocusChests = $derived.by<OcusChestEntry[]>(() => {
		if (!bm73Detail) return [];
		const raw = (bm73Detail.interactiveSpots ?? []).filter(
			(s) => (s.kind ?? '').toLowerCase() === 'chest' && Number(s.itemId ?? 0) > 0
		);
		const tierRank = { top: 0, good: 1, avoid: 2 } as const;
		const mapped = raw.map((s) => {
			const iid = Number(s.itemId ?? 0);
			const tier: 'top' | 'good' | 'avoid' = OCUS_TOP_IDS.has(iid)
				? 'top'
				: iid === 169
					? 'avoid'
					: 'good';
			const note =
				OCUS_TIER_NOTES[iid] ??
				({
					en: 'Permanent stat booster or useful equipment.',
					ja: '能力上昇薬または実用的な装備品。',
					vi: 'Thuốc tăng chỉ số vĩnh viễn hoặc trang bị hữu dụng.'
				} satisfies LocalizedText);
			return {
				index: 0,
				x: Number(s.x ?? 0),
				y: Number(s.y ?? 0),
				itemId: iid,
				tier,
				note
			};
		});
		mapped.sort((a, b) => tierRank[a.tier] - tierRank[b.tier] || a.y - b.y || a.x - b.x);
		return mapped.map((c, idx) => ({ ...c, index: idx + 1 }));
	});

	let filteredOcusChests = $derived(
		ocusFilter === 'all' ? ocusChests : ocusChests.filter((c) => c.tier === ocusFilter)
	);

	let activeOcusChest = $derived(
		activeOcusIdx != null ? (ocusChests.find((c) => c.index === activeOcusIdx) ?? null) : null
	);

	let activeDojo = $derived(
		activeDojoIdx != null ? (map30Dojos.find((d) => d.index === activeDojoIdx) ?? null) : null
	);

	let secretShops = $derived.by(() => {
		if (!shopsData) return [];
		return shopsData.entries.filter((e) => Number(e.kind) === 3 || Number(e.sub) === 4);
	});
</script>

<svelte:head>
	<title>{t('nav.secrets')} — {t('app.title')}</title>
</svelte:head>

<svelte:window
	onhashchange={() => void applyHashFromLocation(true)}
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			if (dialogueModalState) dialogueModalState = null;
			else if (inspectedChar) inspectedChar = null;
			else if (pinnedTreasureIdx !== null) pinnedTreasureIdx = null;
			else if (pinnedOcusIdx !== null) pinnedOcusIdx = null;
			else if (pinnedDojoIdx !== null) pinnedDojoIdx = null;
		}
	}}
/>

{#snippet charChip(cid: number, fallback: string, badge?: string)}
	{@const ch = charMap.get(cid)}
	{#if ch}
		<button
			type="button"
			onclick={() => (inspectedChar = ch)}
			class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-2 py-1 align-middle text-xs font-bold text-trs-heading shadow-2xs transition hover:border-trs-gold hover:bg-trs-gold-soft/60"
		>
			<PortraitBox
				portraitId={ch.portraitId}
				portraitPath={ch.portraitPath ?? ch.portraits?.[0]?.path ?? null}
				alt={loc(ch.name)}
				size="sm"
				transparentBg={true}
				tone={ch.isPlayable ? 'ally' : 'gold'}
				class="size-6!"
			/>
			<span>{loc(ch.name)}</span>
			{#if badge}
				<span class="rounded bg-trs-surface-alt px-1.5 py-0.5 text-[10px] font-semibold text-trs-muted">
					{badge}
				</span>
			{/if}
		</button>
	{:else}
		<span class="font-semibold text-trs-heading">{fallback}</span>
	{/if}
{/snippet}

{#snippet itemChip(iid: number, fallback: string)}
	{@const it = itemMap.get(iid)}
	<a
		href="{base}/database/?tab={it?.itemGroup === 'weapon' ? 'weapons' : 'items'}&q={encodeURIComponent(it ? loc(it.name) : fallback)}"
		class="inline-flex items-center gap-1.5 rounded-md border border-trs-border bg-trs-surface px-2 py-0.5 align-middle text-xs font-semibold text-trs-heading transition hover:border-trs-gold"
	>
		{#if it?.artworkPath}
			<img
				src={assetUrl(it.artworkPath)}
				alt={loc(it.name)}
				loading="lazy"
				class="pixelated size-5 shrink-0 rounded bg-[#efe4c2] object-contain"
			/>
		{:else if it}
			<span
				class="pixelated inline-block shrink-0 rounded bg-[#efe4c2]"
				style={spriteIconStyle(itemIconIndex(it), 0.75)}
			></span>
		{/if}
		<span>{it ? loc(it.name) : fallback}</span>
	</a>
{/snippet}

{#snippet hoverItemChip(iid: number, fallback: string)}
	{@const it = itemMap.get(iid)}
	<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
	<span
		role="group"
		tabindex="0"
		onmouseenter={(e) => it && showItemHover(it, e)}
		onmousemove={moveItemHover}
		onmouseleave={hideItemHover}
		onfocus={(e) => it && showItemHover(it, e)}
		onblur={hideItemHover}
		class="inline-flex cursor-help items-center gap-1.5 rounded-md border border-trs-border bg-trs-surface px-2 py-0.5 align-middle text-xs font-semibold text-trs-heading transition hover:border-trs-gold focus:ring-2 focus:ring-trs-gold/50 focus:outline-none"
	>
		{#if it}
			<span
				class="pixelated inline-block shrink-0 rounded bg-[#efe4c2]"
				style={spriteIconStyle(itemIconIndex(it), 1)}
				aria-hidden="true"
			></span>
		{/if}
		<span>{it ? loc(it.name) : fallback}</span>
	</span>
{/snippet}

{#snippet wholeMapWithPins(mapId: string, pins: MapPinSpec[])}
	{@const meta = mapMetaById.get(mapId.toUpperCase())}
	{@const tilesX = meta?.tilesX ?? 26}
	{@const tilesY = meta?.tilesY ?? 24}
	{@const pixW = meta?.pixelWidth ?? 624}
	{@const pixH = meta?.pixelHeight ?? 480}
	<div class="rounded-xl border border-trs-border bg-[#dfd3ae] p-2">
		<div
			class="relative mx-auto w-full overflow-hidden rounded-lg border border-[#8f7a3e]/80 shadow-sm"
			style="aspect-ratio: {pixW} / {pixH};"
		>
			<img
				src={assetUrl(`maps/${mapId}.webp`)}
				alt="{mapId} whole map"
				loading="lazy"
				class="pixelated block size-full object-fill"
			/>
			{#each pins as pin (pin.key)}
				{@const leftPct = ((pin.x + 0.5) / tilesX) * 100}
				{@const topPct = ((pin.y + 0.5) / tilesY) * 100}
				{@const isCrimson = pin.tone === 'crimson'}
				{@const isEmerald = pin.tone === 'emerald'}
				<div
					style="left: {leftPct}%; top: {topPct}%;"
					class="group pointer-events-auto absolute z-20 -translate-x-1/2 -translate-y-1/2"
					title="{pin.label} ({pin.x}, {pin.y})"
				>
					<span
						class="pointer-events-none absolute -inset-1.5 animate-ping rounded-full {isCrimson
							? 'bg-rose-500/60'
							: isEmerald
								? 'bg-emerald-400/60'
								: 'bg-[#fde047]/65'}"
					></span>
					<span
						class="relative flex min-w-5 items-center justify-center rounded-full border-2 px-1 py-0.5 font-mono text-[10px] font-extrabold shadow-md {isCrimson
							? 'border-[#2b1e10] bg-[#dc2626] text-white'
							: isEmerald
								? 'border-[#2b1e10] bg-[#10b981] text-white'
								: 'border-[#2b1e10] bg-[#fde047] text-[#2b1e10]'}"
					>
						{pin.badgeText ?? '★'}
					</span>
					<div
						class="pointer-events-none absolute left-1/2 z-30 mt-1 hidden -translate-x-1/2 whitespace-nowrap rounded border border-[#8f7a3e] bg-[#faf5e8]/95 px-2 py-0.5 text-[10px] font-bold text-[#2b1e10] shadow-lg group-hover:block {topPct >
						75
							? '-top-7 mt-0'
							: 'top-full'}"
					>
						{pin.label} ({pin.x}, {pin.y})
					</div>
				</div>
			{/each}
		</div>
	</div>
{/snippet}

<div class="space-y-6">
	<!-- Page Heading -->
	<div class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between">
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.secrets')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{loc({
					en: 'Secrets, Treasures & Skill Houses',
					ja: '隠し要素・財宝・スキル道場',
					vi: 'Bí mật, Kho báu & Nhà học Kỹ năng'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'Missable recruitment chains (Letena vs. Rebecca, Plum, Raffin), Dialogue Choices affecting characters, Party Splits 1–3, Ocus Mayor’s Treasury & Map 25 buried treasures, Skill Houses, Secret Shops & Arenas, Morse Tower 1F–6F, and community-discovered tricks.',
					ja: '限定加入ルート（レティーナ／リベカ・プラム・ラフィン）、キャラクター運命分岐会話、部隊編成1〜3、オーカス宝物庫＆25章砂漠の財宝、スキル道場、秘密の店＆闘技場、モースの塔、各種裏技・小ネタを網羅。',
					vi: 'Chuỗi thu phục ẩn (Letena vs. Rebecca, Plum, Raffin), Lựa chọn hội thoại, Chia quân 1–3, Kho báu Ocus & Sa mạc Chương 25, Nhà học Kỹ năng, Cửa hàng Bí mật & Đấu trường, Tháp Morse và các mẹo bí mật cộng đồng.'
				})}
			</p>
		</div>
	</div>

	<!-- Tabs -->
	<div class="flex flex-wrap items-center border-b border-trs-border text-sm">
		<button
			type="button"
			onclick={() => selectTab('secrets')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'secrets'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<KeyRound class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Secrets', ja: '隠し要素', vi: 'Bí mật' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('treasures')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'treasures'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<Gem class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Treasures', ja: '財宝・宝物庫', vi: 'Kho báu' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('skills')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'skills'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<Award class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Skill Houses', ja: 'スキル道場', vi: 'Nhà học Kỹ năng' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('shops')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'shops'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<ShoppingBag class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Secret Shops', ja: '秘密の店', vi: 'Cửa hàng bí mật' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('arenas')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'arenas'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<Swords class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Arenas', ja: '闘技場', vi: 'Đấu trường' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('morse')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'morse'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<TowerControl class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Morse Tower', ja: 'モースの塔', vi: 'Tháp Morse' })}</span>
		</button>
		<button
			type="button"
			onclick={() => selectTab('others')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'others'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<Sparkles class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Others', ja: 'その他・裏技', vi: 'Khác & Mẹo ẩn' })}</span>
		</button>
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if wtData}
		{#if activeTab === 'secrets'}
			<div class="space-y-6">
				<div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-trs-border bg-trs-surface-alt/80 px-4 py-2.5 text-xs text-trs-muted">
					<span class="flex items-center gap-2 font-semibold text-trs-heading">
						<Users class="size-4 text-trs-gold-strong" aria-hidden="true" />
						<span>
							{loc({
								en: 'Click any character portrait below to open their full Status Sheet, stats, and growth rates.',
								ja: '各キャラクターの顔アイコンをクリックするとステータス詳細・成長率を確認できます。',
								vi: 'Nhấn vào chân dung nhân vật bất kỳ bên dưới để xem đầy đủ Bảng chỉ số & Tỷ lệ tăng trưởng.'
							})}
						</span>
					</span>
					<nav class="flex flex-wrap items-center gap-1" aria-label="Secrets sections">
						{#each [
							{ id: 'secret-a', label: 'A' },
							{ id: 'secret-b', label: 'B' },
							{ id: 'secret-c', label: 'C' },
							{ id: 'secret-d', label: 'D' },
							{ id: 'secret-e', label: 'E' },
							{ id: 'secret-f', label: 'F' },
							{ id: 'secret-g', label: 'G' }
						] as secNav}
							<a
								href="#{secNav.id}"
								class="inline-flex items-center rounded border border-trs-border bg-trs-surface px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading transition hover:border-trs-gold hover:bg-trs-gold-soft/60"
							>
								#{secNav.label}
							</a>
						{/each}
					</nav>
				</div>

				<!-- A. Welt Palace Choices -->
				<section id="secret-a" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div>
							<a
								href="#secret-a"
								class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
							>
								<span>{loc({ en: 'Section A', ja: 'A. 選択加入', vi: 'Mục A' })}</span>
								<span class="font-mono text-[10px] text-trs-muted">#</span>
							</a>
							<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
								{loc({
									en: 'Welt Palace Choices — Pick 1 (After Map 1) & Pick 2 (Before Split 1)',
									ja: 'ウェルト王宮の選択加入（1回目：1章後 ／ 2回目：8〜9章後）',
									vi: 'Lựa chọn Hoàng cung Welt — Lượt 1 (Sau Chương 1) & Lượt 2 (Trước Chia quân 1)'
								})}
							</h2>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-5">
						{#each [
							{
								cid: 16,
								badge: { en: 'Top Pick', ja: '最有力', vi: 'Khuyên chọn' },
								tone: 'emerald',
								note: {
									en: 'Lv1 Cavalier with Elite (2× EXP). Promotes at Lv10+ via Knight Crest into Gold Paladin with Blazing Wind, Big Shield & Continue.',
									ja: 'Lv1ソシアルナイト。「エリート」持ちでLv10昇格後のゴールドナイトが圧倒的。',
									vi: 'Kỵ sĩ Lv1 có Tinh Anh (×2 EXP). Lên Gold Paladin ở Lv10+ cực mạnh.'
								}
							},
							{
								cid: 39,
								badge: { en: 'Defense Staff', ja: 'まもりの杖', vi: 'Trượng Bảo Hộ' },
								tone: 'gold',
								note: {
									en: 'Lv15 Bishop. ONLY if Lee is Pick 1, Plum receives the unique Defense Staff (*Enarmor, halves damage) on Map 2!',
									ja: 'Lv15ビショップ。1回目でリーを選ぶと第2章でプラムが「☆まもりの杖」を入手可能。',
									vi: 'Giám mục Lv15. CHỈ khi chọn Lee ở Lượt 1, Plum mới nhận được *Enarmor ở Chương 2!'
								}
							},
							{
								cid: 43,
								badge: { en: 'Needed for Letena', ja: 'レティーナ必須', vi: 'Cần cho Letena' },
								tone: 'crimson',
								note: {
									en: 'Lv4 Axe Knight -> Sergeant. Mandatory in your army by Split 3 if you want to recruit Letena without Kreiss deserting.',
									ja: 'Lv4アクスナイト。第3次編成でレティーナとクライスの離脱を防ぐため必須。',
									vi: 'Kỵ búa Lv4. Bắt buộc phải có trước Chia quân 3 nếu muốn thu phục Letena mà không mất Kreiss.'
								}
							},
							{
								cid: 44,
								badge: { en: 'Pick 1–2', ja: '1〜2回目候補', vi: 'Chọn Lượt 1–2' },
								tone: 'slate',
								note: {
									en: 'Lv2 Bow Fighter -> Sniper (gains City Fighter). Solid early archer, though Raquel & Renee compete later.',
									ja: 'Lv2ボウファイター。スナイパー昇格で「街の戦士」習得。',
									vi: 'Cung thủ Lv2 -> Bắn tỉa (học Chiến Binh Thành Thị).'
								}
							},
							{
								cid: 11,
								badge: { en: 'Pick 2 Only!', ja: '2回目限定', vi: 'Chỉ có ở Lượt 2!' },
								tone: 'gold',
								note: {
									en: 'Lv5 Spear Knight (NOT in Pick 1). Highest-MOV Sergeant candidate if you skip Letena and choose Lionel in Pick 2.',
									ja: 'Lv5ランスナイト（1回目には登場せず2回目限定）。非常に優秀な移動力を持つ。',
									vi: 'Kỵ thương Lv5 (KHÔNG có ở Lượt 1). Tướng giáo cơ động nhất nếu bạn bỏ qua Letena.'
								}
							}
						] as card (card.cid)}
							{@const ch = charMap.get(card.cid)}
							<div class="flex flex-col justify-between rounded-xl border border-trs-border bg-trs-surface p-3.5">
								<div>
									<div class="mb-2 flex items-center justify-between gap-2">
										<span class="rounded-full border border-trs-border bg-trs-gold-soft px-2 py-0.5 text-[10px] font-bold text-trs-heading">
											{loc(card.badge)}
										</span>
									</div>
									{#if ch}
										{@const baseCls = ch.defaultClassId != null ? classMap.get(ch.defaultClassId) : undefined}
										<button
											type="button"
											onclick={() => (inspectedChar = ch)}
											class="mb-2 flex w-full items-center gap-2.5 rounded-lg border border-trs-border/70 bg-trs-surface-alt/70 p-2 text-left transition hover:border-trs-gold"
										>
											<PortraitBox
												portraitId={ch.portraitId}
												portraitPath={ch.portraitPath ?? ch.portraits?.[0]?.path ?? null}
												alt={loc(ch.name)}
												size="md"
												transparentBg={true}
												tone="ally"
											/>
											<div class="min-w-0">
												<div class="truncate font-display text-sm font-bold text-trs-heading">
													{loc(ch.name)}
												</div>
												<div class="truncate text-[11px] text-trs-muted">
													{baseCls ? `${loc(baseCls.name)} · ` : ''}{ch.baseLevel != null ? `Lv ${ch.baseLevel}` : ''}
												</div>
											</div>
										</button>
									{/if}
									<p class="text-xs leading-relaxed text-trs-ink">{loc(card.note)}</p>
								</div>
							</div>
						{/each}
					</div>

					<div class="rounded-lg border border-[#8f7a3e]/60 bg-[#f6efd9] px-4 py-2.5 text-xs text-trs-ink">
						<strong>{loc({ en: 'Recommended Combos:', ja: 'おすすめ組み合わせ:', vi: 'Gợi ý kết hợp:' })}</strong>
						{loc({
							en: 'Narron (Pick 1) + Ezekiel (Pick 2) if recruiting Letena, OR Narron (Pick 1) + Lionel (Pick 2) if recruiting Rebecca.',
							ja: 'レティーナ加入狙いなら「ナロン + エゼキエル」、リベカ加入ルートなら「ナロン + ライネル」が鉄板。',
							vi: 'Narron (Lượt 1) + Ezekiel (Lượt 2) nếu thu phục Letena, HOẶC Narron (Lượt 1) + Lionel (Lượt 2) nếu đi đường Rebecca.'
						})}
					</div>
				</section>

				<!-- B. Letena vs Rebecca Recruitment Chain -->
				<section id="secret-b" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="border-b border-trs-border pb-3">
						<a
							href="#secret-b"
							class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
						>
							<span>{loc({ en: 'Section B', ja: 'B. レティーナ vs リベカ', vi: 'Mục B' })}</span>
							<span class="font-mono text-[10px] text-trs-muted">#</span>
						</a>
						<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
							{loc({
								en: 'Letena vs. Rebecca Recruitment Chain (Map 25)',
								ja: 'レティーナ完全加入ルート（vs リベカ分岐・第25章）',
								vi: 'Chuỗi sự kiện thu phục Letena vs. Rebecca (Chương 25)'
							})}
						</h2>
					</div>

					<!-- Prominent Mutual Exclusivity Callout -->
					<div class="rounded-xl border-2 border-[#9e2a2b]/50 bg-[#fdf2f0] p-4 shadow-xs">
						<div class="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
							<div class="flex items-start gap-3">
								<AlertTriangle class="mt-0.5 size-5 shrink-0 text-[#9e2a2b]" aria-hidden="true" />
								<div class="space-y-1 text-xs leading-relaxed text-[#2b1e10]">
									<div class="text-sm font-bold text-[#9e2a2b]">
										{loc({
											en: 'You CANNOT recruit both Letena and Rebecca in the same playthrough!',
											ja: '同じ周回でレティーナとリベカの両方を仲間にすることはできません！',
											vi: 'Bạn KHÔNG THỂ thu phục cả Letena lẫn Rebecca trong cùng một lần chơi!'
										})}
									</div>
									<p>
										{loc({
											en: 'They are strictly mutually exclusive at Map 25 (BM28) House (7, 22). Completing every step below recruits Letena (and locks out Rebecca). Skipping or failing any step recruits Rebecca instead (and locks out Letena). Also, if you recruit Letena without having Ezekiel by Split 3, both Kreiss and Letena leave permanently!',
											ja: '第25章 (BM28) の民家 (7, 22) で完全な二者択一になります。全条件を満たすとレティーナが加入（リベカは不加入）、1つでも欠けるとリベカが加入します。さらに第3次編成時にエゼキエルがいないとクライスとレティーナの両名が永久離脱します。',
											vi: 'Hai nhân vật này loại trừ nhau hoàn toàn tại Nhà (7, 22) Chương 25 (BM28). Hoàn thành đủ mọi bước bên dưới sẽ thu phục được Letena (mất Rebecca); bỏ lỡ bất kỳ bước nào thì Rebecca sẽ gia nhập thay thế (mất Letena). Ngoài ra, nếu thu phục Letena mà không có Ezekiel ở Chia quân 3, cả Kreiss và Letena sẽ rời đội vĩnh viễn!'
										})}
									</p>
								</div>
							</div>
							<div class="flex shrink-0 items-center gap-2 self-start md:self-center">
								{@render charChip(31, 'Letena')}
								<span class="text-xs font-extrabold text-[#9e2a2b]">VS</span>
								{@render charChip(70, 'Rebecca')}
							</div>
						</div>
					</div>

					<!-- 9 Clean Steps -->
					<div class="grid grid-cols-1 gap-3 md:grid-cols-2">
						{#each [
							{
								step: 1,
								title: { en: 'Pick 1 or Pick 2 — Recruit Ezekiel', ja: '選択1 or 2 — エゼキエルを仲間にする', vi: 'Lượt chọn 1 hoặc 2 — Thu phục Ezekiel' },
								cids: [43],
								items: [],
								body: {
									en: 'Recruit Ezekiel at Verje / Welt Palace (Pick 1 or Pick 2) and keep him alive. He can also visit Verje with Holmes for an optional family intro scene with Ellet & Letena, and he is required at Split 3 to stop Kreiss and Letena from deserting.',
									ja: '選択加入でエゼキエルを迎え、生存させる（第3次編成時の離脱防止イベントに必須）。ホームズ隊でヴェルジェを訪れるとエレット＆レティーナとの家族会話も見られる。',
									vi: 'Chiêu mộ Ezekiel ở Lượt 1 hoặc 2 và giữ anh sống sót. Ezekiel thăm Verje cùng Holmes cũng có đoạn hội thoại gia đình với Ellet & Letena, và anh bắt buộc phải có mặt ở Chia quân 3 để giữ cả Kreiss lẫn Letena.'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG10',
										recordIds: [78],
										label: { en: 'Ezekiel Visits Ellet & Letena (GEVMSG10)', ja: 'エゼキエル帰郷会話 (GEVMSG10)', vi: 'Ezekiel thăm Ellet & Letena (GEVMSG10)' }
									}
								]
							},
							{
								step: 2,
								title: { en: 'Party Split 1 (After Map 8/9)', ja: '第1次部隊編成（8〜9章クリア後）', vi: 'Chia quân 1 (Sau Chương 8/9)' },
								cids: [3, 4, 37],
								items: [],
								body: {
									en: 'Assign BOTH Kreiss and Arkis to Holmes’s army so they can visit Verje together.',
									ja: 'クライスとアーキスの両方をホームズ隊に編入する。',
									vi: 'Xếp CẢ HAI Kreiss và Arkis vào đội của Holmes để kích hoạt các sự kiện ở Verje.'
								},
								dialogues: []
							},
							{
								step: 3,
								title: { en: 'Verje Visit #1 (After Map 10, Before Map 13)', ja: 'ヴェルジェ訪問 1回目（10章後〜13章前）', vi: 'Ghé Verje lần 1 (Sau Ch.10, trước Ch.13)' },
								cids: [37, 3, 4],
								items: [],
								body: {
									en: 'Enter Verje Town with Holmes while both Kreiss and Arkis are alive to trigger the first Letena cutscene.',
									ja: 'クライス＆アーキス生存状態でホームズ隊がヴェルジェに入ると最初のイベントが発生。',
									vi: 'Đưa Holmes vào thị trấn Verje khi Kreiss và Arkis đều còn sống để mở đoạn hội thoại đầu tiên.'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG10',
										recordIds: [79],
										label: { en: 'Verje Visit #1: Brooch & Meeting (GEVMSG10)', ja: 'ヴェルジェ訪問1回目 (GEVMSG10)', vi: 'Ghé Verje lần 1: Trâm cài & Gặp gỡ (GEVMSG10)' }
									}
								]
							},
							{
								step: 4,
								title: { en: 'Verje Visit #2 (After Map 13, Before Map 15)', ja: 'ヴェルジェ訪問 2回目（13章後〜15章前）', vi: 'Ghé Verje lần 2 (Sau Ch.13, trước Ch.15)' },
								cids: [3],
								items: [131],
								body: {
									en: 'Enter Verje with Kreiss carrying an Elixir (consumed in the event).',
									ja: 'クライスに「いやしのしずく」を持たせてヴェルジェに入る（イベントで消費）。',
									vi: 'Để Kreiss mang theo bình Elixir (いやしのしずく) vào Verje (vật phẩm sẽ bị tiêu hao).'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG19',
										recordIds: [81],
										label: { en: 'Verje Visit #2: Elixir Gift (GEVMSG19)', ja: 'ヴェルジェ訪問2回目：いやしのしずく (GEVMSG19)', vi: 'Ghé Verje lần 2: Tặng Elixir (GEVMSG19)' }
									}
								]
							},
							{
								step: 5,
								title: { en: 'Verje Visit #3 (After Map 15, Before Map 16 / Erial)', ja: 'ヴェルジェ訪問 3回目（15章後〜16章前）', vi: 'Ghé Verje lần 3 (Sau Ch.15, trước Ch.16)' },
								cids: [3],
								items: [132],
								body: {
									en: 'Enter Verje with Kreiss carrying a Miracle Charm / Amulet (consumed in the event alongside the wildflowers).',
									ja: 'クライスに「おまもり」を持たせてヴェルジェに入る（花束と共にイベントで消費）。',
									vi: 'Để Kreiss mang theo Miracle Charm / Amulet (おまもり) vào Verje (sẽ bị tiêu hao cùng bó hoa dại).'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG19',
										recordIds: [82],
										label: { en: 'Verje Visit #3: Flowers & Charm (GEVMSG19)', ja: 'ヴェルジェ訪問3回目：花束とおまもり (GEVMSG19)', vi: 'Ghé Verje lần 3: Tặng hoa & Bùa (GEVMSG19)' }
									}
								]
							},
							{
								step: 6,
								title: { en: 'Verje Visit #4 (After Map 19, Before Map 22)', ja: 'ヴェルジェ訪問 4回目（19章後〜22章前）', vi: 'Ghé Verje lần 4 (Sau Ch.19, trước Ch.22)' },
								cids: [3, 37],
								items: [],
								body: {
									en: 'Return to Verje a fourth time with Kreiss in Holmes’s army (no item needed). Ellet warns Kreiss that Letena set out to search for him, and Kreiss vows to find her — required before Split 2 or Letena will not appear on Map 25!',
									ja: '19章クリア後〜22章前に、クライスが同行するホームズ隊で4回目のヴェルジェ訪問を行う（アイテム不要）。エレットからレティーナが旅立ったと聞き、クライスが捜索を決意する必須イベント。',
									vi: 'Quay lại Verje lần thứ 4 khi Kreiss vẫn ở trong quân Holmes (không cần mang vật phẩm). Ellet báo tin Letena đã rời làng đi tìm Kreiss và anh thề sẽ tìm ra cô — bắt buộc kích hoạt trước Chia quân 2 nếu không Letena sẽ không xuất hiện ở Chương 25!'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG19',
										recordIds: [83],
										label: { en: 'Verje Visit #4: Letena Sets Out (GEVMSG19)', ja: 'ヴェルジェ訪問4回目：レティーナ旅立ち (GEVMSG19)', vi: 'Ghé Verje lần 4: Letena lên đường (GEVMSG19)' }
									}
								]
							},
							{
								step: 7,
								title: { en: 'Party Split 2 (After Map 23)', ja: '第2次部隊編成（23章クリア後）', vi: 'Chia quân 2 (Sau Chương 23)' },
								cids: [3, 1],
								items: [],
								body: {
									en: 'Move Kreiss back to Runan’s army so he can deploy on Map 25 (BM28).',
									ja: 'クライスをリュナン隊へ移籍させ、第25章 (BM28) に出撃できるようにする。',
									vi: 'Chuyển Kreiss sang quân của Runan để anh có thể xuất trận ở Chương 25 (BM28).'
								},
								dialogues: []
							},
							{
								step: 8,
								title: { en: 'Map 25 (BM28) — Defeat Mark & Visit (7, 22)', ja: '第25章 (BM28) — ボス「マルコ」撃破＆民家(7,22)', vi: 'Chương 25 (BM28) — Hạ Boss Mark & Thăm nhà (7, 22)' },
								cids: [3, 174, 31, 70],
								items: [],
								body: {
									en: 'Have Kreiss defeat boss Mark (マルコ, shown in some fan notes as "Marco"), then have Kreiss visit the bottom-left house at (7, 22) — Letena joins! (If any step was missed, Rebecca joins instead.)',
									ja: 'クライスでボス「マルコ」を撃破し、南西の民家 (7, 22) をクライスで訪問するとレティーナが加入！',
									vi: 'Cho Kreiss hạ boss Mark (マルコ / Marco), sau đó cho Kreiss vào ngôi nhà góc dưới bên trái (7, 22) — Letena sẽ gia nhập! (Nếu thiếu bước nào, Rebecca sẽ vào thay.)'
								},
								dialogues: [
									{
										fileId: 'MB1_MB142',
										recordIds: [1],
										label: { en: 'Mark Leaves Letena at Village (MB142)', ja: 'マルコとレティーナ (MB142)', vi: 'Mark gửi Letena ở làng (MB142)' }
									},
									{
										fileId: 'MB1_MB37',
										recordIds: [6, 7],
										label: { en: 'Kreiss vs. Mark Duel (MB37)', ja: 'クライス vs マルコ (MB37)', vi: 'Kreiss đấu Mark (MB37)' }
									},
									{
										fileId: 'MB1_MB37',
										recordIds: [8],
										label: { en: 'House (7, 22): Letena Joins (MB37)', ja: '民家(7,22)：レティーナ加入 (MB37)', vi: 'Nhà (7, 22): Thu phục Letena (MB37)' }
									},
									{
										fileId: 'MB1_MB37',
										recordIds: [5],
										label: { en: 'House (7, 22) Alt: Rebecca Joins (MB37)', ja: '民家(7,22)分岐：リベカ加入 (MB37)', vi: 'Nhà (7, 22) Nhánh khác: Thu phục Rebecca (MB37)' }
									}
								]
							},
							{
								step: 9,
								title: { en: 'Party Split 3 (After Map 30)', ja: '第3次部隊編成（30章クリア後）', vi: 'Chia quân 3 (Sau Chương 30)' },
								cids: [31, 3, 43],
								items: [],
								body: {
									en: 'Letena asks Kreiss to leave with her. Because you recruited Ezekiel, he intervenes and both Kreiss & Letena stay in your army.',
									ja: 'レティーナがクライスに離脱を誘うが、エゼキエルが仲間にいれば説得して二人とも残留する。',
									vi: 'Letena rủ Kreiss rời quân ngũ. Nhờ có Ezekiel trong đội, anh sẽ can ngăn và giữ cả Kreiss lẫn Letena ở lại.'
								},
								dialogues: [
									{
										fileId: 'MG1_GEVMSG66',
										recordIds: [187, 188, 189, 65726],
										label: { en: 'Split 3 Plea & All 3 Outcomes (GEVMSG66)', ja: '第3編成：離脱分岐イベント (GEVMSG66)', vi: 'Chia quân 3: Lời cầu xin & 3 kết cục (GEVMSG66)' }
									},
									{
										fileId: 'MG1_GEVMSG42',
										recordIds: [465, 466],
										label: { en: 'Epilogue: Return to Verje (GEVMSG42)', ja: '後日談：ヴェルジェ帰還 (GEVMSG42)', vi: 'Hậu truyện: Trở về Verje (GEVMSG42)' }
									}
								]
							}
						] as st (st.step)}
							<div class="trs-scroll-inset flex flex-col justify-between gap-2.5 p-3.5">
								<div>
									<div class="mb-2 flex items-center gap-2">
										<span class="flex size-6 shrink-0 items-center justify-center rounded-full border border-[#2b1e10] bg-[#c89a3c] font-mono text-xs font-extrabold text-[#2b1e10]">
											{st.step}
										</span>
										<h3 class="font-display text-sm font-bold text-trs-heading">{loc(st.title)}</h3>
									</div>
									<p class="mb-2.5 text-xs leading-relaxed text-trs-ink">{loc(st.body)}</p>
									<div class="flex flex-wrap items-center gap-1.5">
										{#each st.cids as cid (cid)}
											{@render charChip(cid, `#${cid}`)}
										{/each}
										{#each st.items as iid (iid)}
											{@render itemChip(iid, `#${iid}`)}
										{/each}
									</div>
								</div>
								{#if st.dialogues.length > 0}
									<div class="flex flex-wrap items-center gap-1.5 border-t border-trs-border/60 pt-2">
										{#each st.dialogues as dlg (`step-${st.step}-${dlg.fileId}-${dlg.recordIds.join('-')}`)}
											<button
												type="button"
												onclick={() =>
													(dialogueModalState = {
														fileId: dlg.fileId,
														highlightRecordId: dlg.recordIds[0] ?? null,
														highlightRecordIds: dlg.recordIds,
														title: loc(dlg.label)
													})}
												class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#efe4c2] px-2.5 py-1 text-[11px] font-bold text-[#2b1e10] transition hover:border-[#6e440c] hover:bg-[#e5d5a7]"
											>
												<MessageSquareText class="size-3.5 shrink-0 text-trs-gold-strong" aria-hidden="true" />
												<span>{loc(dlg.label)}</span>
											</button>
										{/each}
									</div>
								{/if}
							</div>
						{/each}
					</div>
				</section>

				<!-- C. Plum Secret Events -->
				<section id="secret-c" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="border-b border-trs-border pb-3">
						<a
							href="#secret-c"
							class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
						>
							<span>{loc({ en: 'Section C', ja: 'C. プラム秘密イベント', vi: 'Mục C' })}</span>
							<span class="font-mono text-[10px] text-trs-muted">#</span>
						</a>
						<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
							{loc({
								en: 'Plum’s Secret Events — Lan’s Mirror, Defense Staff & Dancer Class',
								ja: 'プラム関連イベント（ランのてかがみ・まもりの杖・踊り子転職）',
								vi: 'Chuỗi sự kiện Plum — Gương Lan, Trượng Bảo Hộ & Nghề Vũ công'
							})}
						</h2>
					</div>

					<div class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
						<div class="space-y-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
							<div class="font-display text-sm font-bold text-trs-heading">
								{loc({ en: '1. Map 2 (BM02) Houses', ja: '1. 第2章 (BM02) の民家', vi: '1. Nhà dân Chương 2 (BM02)' })}
							</div>
							<p class="leading-relaxed text-trs-ink">
								{loc({
									en: 'Have Enteh visit (23, 22) to recruit Plum. Then visit (24, 22) in strict order: Bartz → Enteh → Plum (Bartz gets Money Bag, Enteh gets Fruit, Plum gets Lan’s Mirror — plus *Enarmor if Lee was Pick 1!).',
									ja: 'エンテで (23, 22) を訪問してプラムを加入。続けて (24, 22) を バーツ → エンテ → プラム の順で訪問するとランのてかがみ等を入手（1回目リー選択時は☆まもりの杖も追加）。',
									vi: 'Cho Enteh vào (23, 22) để thu phục Plum. Sau đó vào (24, 22) theo đúng thứ tự: Bartz → Enteh → Plum để nhận Money Bag, Fruit, Lan’s Mirror (thêm *Enarmor nếu chọn Lee ở Lượt 1!).'
								})}
							</p>
							<div class="flex flex-wrap gap-1.5 pt-1">
								{@render charChip(10, 'Enteh')}
								{@render charChip(65, 'Plum')}
								{@render charChip(8, 'Bartz')}
								{@render itemChip(202, "Lan's Mirror")}
								{@render itemChip(117, '*Enarmor')}
							</div>
						</div>

						<div class="space-y-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
							<div class="font-display text-sm font-bold text-trs-heading">
								{loc({ en: '2. Map 10 (BM10) Abduction', ja: '2. 第10章 (BM10) 誘拐イベント', vi: '2. Bắt cóc tại Chương 10 (BM10)' })}
							</div>
							<p class="leading-relaxed text-trs-ink">
								{loc({
									en: 'Visit the tavern at (10, 15) WITH Plum to trigger her abduction. She temporarily leaves Runan’s party so Holmes can rescue her on Map 14! (Backup: Map 17 BM11 (22, 18) also gives Lan’s Mirror if missed.)',
									ja: '第10章の酒場 (10, 15) にプラム本人が入ると誘拐イベントが発生し、一時離脱して第14章ホームズ隊で救出可能になる。',
									vi: 'Cho Plum tự vào quán rượu (10, 15) để kích hoạt sự kiện bị bắt cóc. Cô tạm rời đội Runan để Holmes giải cứu ở Chương 14!'
								})}
							</p>
							<div class="flex flex-wrap gap-1.5 pt-1">
								{@render charChip(65, 'Plum')}
								<a
									href="{base}/maps/?id=BM10"
									class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface-alt px-2 py-1 font-mono text-[11px] font-bold text-trs-heading hover:border-trs-gold"
								>
									BM10 (10, 15) <ExternalLink class="size-3" />
								</a>
							</div>
						</div>

						<div class="space-y-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
							<div class="font-display text-sm font-bold text-trs-heading">
								{loc({ en: '3. Map 14 (BM55) Dancer Rescue', ja: '3. 第14章 (BM55) 踊り子救出', vi: '3. Giải cứu Vũ công Chương 14 (BM55)' })}
							</div>
							<p class="leading-relaxed text-trs-ink">
								{loc({
									en: 'Have Holmes or Bartz visit House (8, 8) in the Town of Ocus! Plum rejoins permanently and learns the Dance skill (refresh adjacent allies!).',
									ja: 'オークスの民家 (8, 8) をホームズまたはバーツで訪問するとプラムが再加入し、「おどる」スキルを習得！',
									vi: 'Cho Holmes hoặc Bartz vào Nhà (8, 8) ở Ocus! Plum tái gia nhập vĩnh viễn và học kỹ năng Múa (Dance — giúp đồng minh đi lại thêm lượt!).'
								})}
							</p>
							<div class="flex flex-wrap items-center gap-1.5 pt-1">
								{@render charChip(37, 'Holmes')}
								{@render charChip(8, 'Bartz')}
								{@render charChip(65, 'Plum')}
								<SkillBadge skillId={13} skill={skillMap.get(13)} compact={true} />
							</div>
						</div>
					</div>
				</section>

				<!-- D. Party Splits 1, 2, 3 -->
				<section id="secret-d" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div>
							<a
								href="#secret-d"
								class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
							>
								<span>{loc({ en: 'Section D', ja: 'D. 部隊編成', vi: 'Mục D' })}</span>
								<span class="font-mono text-[10px] text-trs-muted">#</span>
							</a>
							<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
								{loc({
									en: 'Party Splits 1, 2 & 3 — Locked Units, Forced Pairs & Critical Assignments',
									ja: '部隊編成 1・2・3 — 固定ユニット・強制ペア・重要配置',
									vi: 'Chia quân 1, 2 & 3 — Đơn vị cố định, Cặp bắt buộc & Sắp xếp quan trọng'
								})}
							</h2>
						</div>
						<span class="rounded-lg border border-trs-border bg-trs-surface px-3 py-1 text-xs font-semibold text-trs-ink">
							{loc({
								en: 'Tip: Transfer items & gold before confirming each split!',
								ja: 'ヒント: 決定前にアイテムや所持金の受け渡しを忘れずに！',
								vi: 'Mẹo: Chuyển trang bị & vàng giữa hai đội trước khi xác nhận!'
							})}
						</span>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-3">
						<!-- Split 1 -->
						<div class="space-y-2.5 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs">
							<div class="font-display text-base font-bold text-trs-heading">
								{loc({ en: 'Split 1 (After Map 8 / 9)', ja: '第1次編成（8〜9章後）', vi: 'Chia quân 1 (Sau Chương 8 / 9)' })}
							</div>
							<div>
								<div class="mb-1 text-[11px] font-bold text-trs-muted uppercase">
									{loc({ en: 'Locked & Forced Pairs', ja: '固定・強制ペア', vi: 'Cố định & Cặp đi chung' })}
								</div>
								<div class="flex flex-wrap gap-1">
									{@render charChip(1, 'Runan', 'Runan')}
									{@render charChip(10, 'Enteh', 'Runan')}
									{@render charChip(37, 'Holmes', 'Holmes')}
									{@render charChip(18, 'Roger', '+Mel')}
									{@render charChip(21, 'Mel', '+Roger')}
								</div>
							</div>
							<p class="leading-relaxed text-trs-ink">
								<strong>{loc({ en: 'Runan:', ja: 'リュナン隊:', vi: 'Quân Runan:' })}</strong>
								{loc({
									en: 'Send Raffin (Map 10 Dragon Knight promo), Plum (if abducting on Map 10), and Luca (if recruited).',
									ja: 'ラフィン（10章ドラゴンナイト昇格）、プラム（10章誘拐用）を同行。',
									vi: 'Đưa Raffin (thăng cấp Dragon Knight ở Ch.10) và Plum (nếu lấy nghề Vũ công).'
								})}
							</p>
							<p class="leading-relaxed text-trs-ink">
								<strong>{loc({ en: 'Holmes:', ja: 'ホームズ隊:', vi: 'Quân Holmes:' })}</strong>
								{loc({
									en: 'MUST take BOTH Kreiss & Arkis for Verje Letena visits, plus Bartz if rescuing Plum on Map 14.',
									ja: 'レティーナ加入のためクライス＋アーキスを必ずホームズ隊へ。',
									vi: 'BẮT BUỘC đưa cả Kreiss & Arkis sang Holmes để đi Verje.'
								})}
							</p>
						</div>

						<!-- Split 2 -->
						<div class="space-y-2.5 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs">
							<div class="font-display text-base font-bold text-trs-heading">
								{loc({ en: 'Split 2 (After Map 23)', ja: '第2次編成（23章後）', vi: 'Chia quân 2 (Sau Chương 23)' })}
							</div>
							<div>
								<div class="mb-1 text-[11px] font-bold text-trs-muted uppercase">
									{loc({ en: 'Locked & Forced Pairs', ja: '固定・強制ペア', vi: 'Cố định & Cặp đi chung' })}
								</div>
								<div class="flex flex-wrap gap-1">
									{@render charChip(1, 'Runan', 'Ch.24–26')}
									{@render charChip(10, 'Enteh', 'Runan')}
									{@render charChip(37, 'Holmes', 'Ch.27–30')}
									{@render charChip(18, 'Roger', '+Mel')}
									{@render charChip(21, 'Mel', '+Roger')}
								</div>
							</div>
							<p class="leading-relaxed text-trs-ink">
								<strong>{loc({ en: 'Runan:', ja: 'リュナン隊:', vi: 'Quân Runan:' })}</strong>
								{loc({
									en: 'Send Meriel & Rishel together so Rishel gifts Meriel the star light tome *Aura Rain before Map 24; send Vega to defeat Map 26 boss Lentzenheimer and claim *Lukuud (+80 Crit star sword); also send Kreiss (Map 25 Letena!), a Thief (Narcus/Juni) for Map 25 buried desert treasures, and Arkis (if taking Map 26B to recruit Lina).',
									ja: 'メリエル＆リシュエル（24章前に「☆オーラレイン」授与イベント）、ヴェガ（26章でレンツェンハイマー撃破により必殺+80の星剣「☆ルクード」獲得！）、クライス（25章レティーナ加入）、盗賊（25章砂漠の財宝）、アーキス（26章Bリィナ加入時）をリュナン隊へ。',
									vi: 'Đưa cả Meriel và Rishel sang Runan để lấy phép sao *Aura Rain (phép cầu vồng) cho Meriel trước C24; đưa Vega sang hạ boss C26 Lentzenheimer để lấy kiếm sao *Lukuud (+80 CRT); kèm theo Kreiss (thu phục Letena ở C25), một Đạo chích (đào 10 kho báu sa mạc C25) và Arkis (nếu đi C26B thu phục Lina).'
								})}
							</p>
							<div class="flex flex-wrap items-center gap-1 pt-0.5">
								{@render charChip(22, 'Meriel')}
								{@render charChip(35, 'Rishel')}
								{@render itemChip(99, '*Aura Rain')}
								{@render charChip(14, 'Vega')}
								{@render itemChip(22, '*Lukuud')}
							</div>
							<div class="flex flex-wrap items-center gap-1.5 pt-1">
								<button
									type="button"
									onclick={() =>
										(dialogueModalState = {
											fileId: 'MG1_GEVMSG24',
											highlightRecordId: 207,
											highlightRecordIds: [207],
											title: loc({ en: 'Rishel Gifts *Aura Rain to Meriel (GEVMSG24)', ja: 'リシュエル→メリエル「☆オーラレイン」(GEVMSG24)', vi: 'Rishel tặng *Aura Rain cho Meriel (GEVMSG24)' })
										})}
									class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#efe4c2] px-2 py-1 text-[10px] font-bold text-[#2b1e10] transition hover:border-[#6e440c]"
								>
									<MessageSquareText class="size-3 text-trs-gold-strong" aria-hidden="true" />
									<span>{loc({ en: '*Aura Rain Event', ja: '☆オーラレイン会話', vi: 'Thoại *Aura Rain' })}</span>
								</button>
								<button
									type="button"
									onclick={() =>
										(dialogueModalState = {
											fileId: 'MB1_MB43',
											highlightRecordId: 7,
											highlightRecordIds: [7],
											title: loc({ en: 'Vega vs. Lentzenheimer (*Lukuud)', ja: 'ヴェガ vs レンツェンハイマー (MB43)', vi: 'Vega đấu Lentzenheimer (*Lukuud)' })
										})}
									class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#efe4c2] px-2 py-1 text-[10px] font-bold text-[#2b1e10] transition hover:border-[#6e440c]"
								>
									<MessageSquareText class="size-3 text-trs-gold-strong" aria-hidden="true" />
									<span>{loc({ en: 'Vega (*Lukuud)', ja: 'ヴェガ (☆ルクード)', vi: 'Vega (*Lukuud)' })}</span>
								</button>
							</div>
						</div>

						<!-- Split 3 -->
						<div class="space-y-2.5 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs">
							<div class="font-display text-base font-bold text-trs-heading">
								{loc({ en: 'Split 3 (After Map 30 — Final)', ja: '第3次編成（30章後・最終）', vi: 'Chia quân 3 (Sau Ch.30 — Cuối)' })}
							</div>
							<div>
								<div class="mb-1 text-[11px] font-bold text-trs-muted uppercase">
									{loc({ en: 'Locked & Forced Pairs', ja: '固定・強制ペア', vi: 'Cố định & Cặp đi chung' })}
								</div>
								<div class="flex flex-wrap gap-1">
									{@render charChip(1, 'Runan', 'Runan')}
									{@render charChip(10, 'Enteh', 'Runan')}
									{@render charChip(37, 'Holmes', 'Holmes')}
									{@render charChip(5, 'Sasha', '+Kate')}
									{@render charChip(6, 'Kate', '+Sasha')}
								</div>
							</div>
							<p class="leading-relaxed text-trs-ink">
								{loc({
									en: 'Permanent split until Endgame Map 40! Send Mintz with Runan (recruits Hagar on Map 34), send a Thief + anti-armor weapons with Runan, keep Ezekiel alive to prevent Kreiss/Letena desertion, and transfer Guild Key to whichever army visits Map 31 (Runan)!',
									ja: '終章まで固定！ミンツをリュナン隊へ（34章ハーガー加入）、エゼキエル生存でクライス＆レティーナ離脱回避、「ギルドのカギ」も31章秘密の店用にリュナン隊へ渡そう。',
									vi: 'Chia vĩnh viễn tới Chương cuối! Đưa Mintz theo Runan (thu phục Hagar ở Ch.34), giữ Ezekiel sống để giữ Kreiss/Letena, và chuyển Guild Key cho quân Runan dùng ở Cửa hàng bí mật Ch.31!'
								})}
							</p>
						</div>
					</div>
				</section>

				<!-- E. Special Promotions & Four Maidens -->
				<section id="secret-e" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="border-b border-trs-border pb-3">
						<a
							href="#secret-e"
							class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
						>
							<span>{loc({ en: 'Section E', ja: 'E. 特殊昇格・四聖剣', vi: 'Mục E' })}</span>
							<span class="font-mono text-[10px] text-trs-muted">#</span>
						</a>
						<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
							{loc({
								en: 'Special Promotions & The Four Maidens / Holy Swords',
								ja: '特殊クラスチェンジ ＆ 4人の巫女・四聖剣',
								vi: 'Thăng cấp Đặc biệt & Tứ Thánh Nữ / Tứ Thánh Kiếm'
							})}
						</h2>
					</div>

					<div class="grid grid-cols-1 gap-3 md:grid-cols-2">
						<div class="space-y-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
							<div class="font-display text-sm font-bold text-trs-heading">
								{loc({ en: 'Story & Special Item Promotions', ja: 'イベント・専用アイテム昇格', vi: 'Thăng cấp theo Cốt truyện & Vật phẩm Riêng' })}
							</div>
							<ul class="space-y-2 text-trs-ink">
								<li class="flex flex-wrap items-center gap-1.5">
									{@render charChip(45, 'Raffin')}
									{@render charChip(41, 'Sharon')}
									<span>
										{loc({
											en: '— Spare/recruit Sharon on Map 10; after seizing (21, 21) choose Yes to promote Raffin -> Dragon Knight!',
											ja: '— 10章でシャロンを仲間にし制圧後に選択肢「はい」でドラゴンナイトへ昇格！',
											vi: '— Thu phục Sharon ở Ch.10; sau khi chiếm thành (21, 21) chọn Có để Raffin lên Dragon Knight!'
										})}
									</span>
								</li>
								<li class="flex flex-wrap items-center gap-1.5">
									{@render charChip(1, 'Runan')}
									<span>
										{loc({
											en: '— Story promotes to Lord after clearing Map 26A or 26B.',
											ja: '— 26章A/Bクリア後にロードへ昇格。',
											vi: '— Thăng cấp thành Lord sau khi qua Chương 26A hoặc 26B.'
										})}
									</span>
								</li>
								<li class="flex flex-wrap items-center gap-1.5">
									{@render charChip(37, 'Holmes')}
									<span>
										{loc({
											en: '— Story promotes to Hide Hunter after clearing Map 29.',
											ja: '— 29章クリア後にハイドハンターへ昇格。',
											vi: '— Thăng cấp thành Hide Hunter sau khi qua Chương 29.'
										})}
									</span>
								</li>
								<li class="flex flex-wrap items-center gap-1.5">
									{@render charChip(5, 'Sasha')}
									{@render charChip(21, 'Mel')}
									{@render itemChip(174, '*Pegasus Flute')}
									{@render itemChip(204, 'Wyvern Flute')}
									<span>
										{loc({
											en: '— Talk to Mel on Map 6 for *Pegasus Flute (wait until Lv10 for Gale & Elite first!).',
											ja: '— 6章でメルと会話して「☆天馬の笛」入手（Lv10でエリート習得後に使用推奨）。',
											vi: '— Nói chuyện với Mel ở Ch.6 nhận *Pegasus Flute (nên đợi Lv10 học Gale & Elite trước!).'
										})}
									</span>
								</li>
							</ul>
						</div>

						<div class="space-y-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
							<div class="font-display text-sm font-bold text-trs-heading">
								{loc({ en: 'The Four Maidens & Four Holy Swords', ja: '4人の巫女と四聖剣', vi: 'Bốn Thánh Nữ & Bốn Thanh Thánh Kiếm' })}
							</div>
							<div class="divide-y divide-trs-border">
								{#each fourMaidensRows as row (row.charId)}
									<div class="flex flex-wrap items-center justify-between gap-2 py-2 first:pt-0 last:pb-0">
										<div class="flex items-center gap-2">
											{@render charChip(row.charId, `#${row.charId}`)}
											<div>
												<div class="font-semibold text-trs-heading">{loc(row.element)}</div>
												<div class="text-[11px] text-trs-muted">{loc(row.eventNote)}</div>
											</div>
										</div>
										<div class="flex flex-wrap items-center gap-1">
											{@render itemChip(row.ringId, `Ring #${row.ringId}`)}
											{@render itemChip(row.swordId, `Sword #${row.swordId}`)}
										</div>
									</div>
								{/each}
							</div>
						</div>
					</div>
				</section>

				<!-- F. Early Sierra (Shigen) & Sequential Crafting Houses -->
				<section id="secret-f" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="border-b border-trs-border pb-3">
						<a
							href="#secret-f"
							class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
						>
							<span>{loc({ en: 'Section F', ja: 'F. シエラ早期加入・合成屋', vi: 'Mục F' })}</span>
							<span class="font-mono text-[10px] text-trs-muted">#</span>
						</a>
						<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
							{loc({
								en: 'Early Sierra via Shigen & Sequential Crafting Houses',
								ja: 'シエラ早期加入（シゲン救出）＆ 武器・道具合成屋',
								vi: 'Thu phục Sierra sớm (Cứu Shigen) & 2 Nhà Ghép Đồ Theo Thứ Tự'
							})}
						</h2>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-12">
						<div class="space-y-2.5 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs lg:col-span-4">
							<div class="flex flex-wrap items-center gap-2">
								{@render charChip(38, 'Shigen')}
								{@render charChip(156, 'Sierra')}
								{@render itemChip(23, '*Dullahan')}
							</div>
							<p class="leading-relaxed text-trs-ink">
								{loc({
									en: 'Shigen joins holding *Dullahan (revives him once on a fatal hit). If Shigen falls in battle BEFORE Split 2 (after *Dullahan breaks), Sierra rescues him and BOTH Shigen & Sierra join/rejoin Holmes together at Split 2 (instead of Map 31). After Split 2, Shigen becomes a mandatory plot-critical unit (white star — his death triggers an instant Game Over), so reviving Shigen at Morse Tower with *Dakruon is impossible in normal gameplay.',
									ja: 'シゲンは「☆デュラハン」を所持（1度だけ致死攻撃で自動復活）。破壊後に第2次編成前でシゲンが倒れるとシエラが救出し、第2次編成時にシゲンとシエラが揃って早期合流する（通常は31章加入）。なお第2次編成以降のシゲンは白星（強制出撃・死亡＝即ゲームオーバー）となるため、モースの塔の「☆ダクリュオン」でシゲンを蘇生することは通常プレイでは起こらない。',
									vi: 'Shigen mang theo *Dullahan (chống chết 1 lần). Nếu Shigen tử trận TRƯỚC Chia quân 2 (sau khi *Dullahan vỡ), Sierra sẽ cứu anh và cả Shigen lẫn Sierra cùng quay lại gia nhập ở Chia quân 2 (thay vì đợi Chương 31). SAU Chia quân 2, Shigen thành nhân vật cốt truyện có sao trắng (chết là Game Over ngay lập tức), nên việc hồi sinh Shigen tại Tháp Morse bằng *Dakruon là không bao giờ xảy ra trong game.'
								})}
							</p>
						</div>

						<div class="space-y-3 rounded-xl border border-trs-border bg-trs-surface p-4 lg:col-span-8">
							<div class="rounded-lg border border-amber-700/35 bg-amber-50/75 px-3 py-2 text-xs font-medium text-amber-950">
								<div class="flex items-center gap-1.5 font-bold">
									<Hammer class="size-4 shrink-0 text-trs-gold-strong" aria-hidden="true" />
									<span>
										{loc({
											en: '2 Separate Crafting Houses — 5 Sequential Tiers Each (Strict Order 1 → 5)',
											ja: '武器屋・道具屋の2軒（各5段階・順番厳守 1 → 5）',
											vi: '2 Nhà Ghép Riêng (1 Nhà Vũ Khí + 1 Nhà Vật Phẩm) — Bắt buộc ghép đúng thứ tự 1 → 5'
										})}
									</span>
								</div>
								<p class="mt-0.5 opacity-95">
									{loc({
										en: 'Each craftsman only unlocks the next recipe after you craft his current request in exact order (1 → 2 → 3 → 4 → 5).',
										ja: '各職人とも、現在提示されている依頼を順番通りに完成させないと次の合成レシピへ進めない。',
										vi: 'Chỉ khi mang đúng cặp nguyên liệu chủ nhà đang yêu cầu để hoàn tất bước hiện tại thì mới mở tiếp lần ghép tiếp theo!'
									})}
								</p>
							</div>

							<div class="grid grid-cols-1 gap-3 md:grid-cols-2">
								<!-- House 1: Weapon Blacksmith -->
								<div class="space-y-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt/45 p-3">
									<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border/60 pb-1.5">
										<span class="font-display text-xs font-bold text-trs-heading uppercase">
											{loc({ en: 'Weapon Forge (MB116)', ja: '武器鍛冶屋 (MB116)', vi: 'Nhà Ghép Vũ Khí (MB116)' })}
										</span>
										<button
											type="button"
											onclick={() =>
												(dialogueModalState = {
													fileId: 'MB1_MB116',
													highlightRecordId: 4,
													highlightRecordIds: [4, 5, 6, 7, 8],
													title: loc({ en: 'Weapon Forge Dialogues (MB1_MB116)', ja: '武器鍛冶屋の会話 (MB1_MB116)', vi: 'Hội thoại Thợ rèn Vũ khí (MB1_MB116)' })
												})}
											class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#efe4c2] px-2 py-0.5 text-[10px] font-bold text-[#2b1e10] hover:border-[#6e440c]"
										>
											<MessageSquareText class="size-3 text-trs-gold-strong" aria-hidden="true" />
											<span>{loc({ en: 'Dialogues', ja: '会話', vi: 'Thoại' })}</span>
										</button>
									</div>
									<div class="space-y-1.5">
										{#each blacksmithRecipes as rec (rec.tier)}
											<div class="flex flex-wrap items-center gap-1 rounded border border-trs-border/60 bg-trs-surface p-1.5 text-xs">
												<span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-[#c89a3c] font-mono text-[10px] font-extrabold text-[#2b1e10]">
													{rec.tier}
												</span>
												{@render itemChip(rec.ingA, `#${rec.ingA}`)}
												<span class="font-bold text-trs-muted">+</span>
												{@render itemChip(rec.ingB, `#${rec.ingB}`)}
												<span class="font-bold text-trs-heading">→</span>
												{@render itemChip(rec.out, `#${rec.out}`)}
											</div>
										{/each}
									</div>
								</div>

								<!-- House 2: Item Alchemist -->
								<div class="space-y-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt/45 p-3">
									<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border/60 pb-1.5">
										<span class="font-display text-xs font-bold text-trs-heading uppercase">
											{loc({ en: 'Item Alchemist (MB134)', ja: '道具錬金屋 (MB134)', vi: 'Nhà Ghép Vật Phẩm (MB134)' })}
										</span>
										<button
											type="button"
											onclick={() =>
												(dialogueModalState = {
													fileId: 'MB1_MB134',
													highlightRecordId: 4,
													highlightRecordIds: [4, 5, 6, 7, 8],
													title: loc({ en: 'Item Alchemist Dialogues (MB1_MB134)', ja: '道具技師の会話 (MB1_MB134)', vi: 'Hội thoại Nhà Giả kim Vật phẩm (MB1_MB134)' })
												})}
											class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#efe4c2] px-2 py-0.5 text-[10px] font-bold text-[#2b1e10] hover:border-[#6e440c]"
										>
											<MessageSquareText class="size-3 text-trs-gold-strong" aria-hidden="true" />
											<span>{loc({ en: 'Dialogues', ja: '会話', vi: 'Thoại' })}</span>
										</button>
									</div>
									<div class="space-y-1.5">
										{#each alchemistRecipes as rec (rec.tier)}
											<div class="flex flex-wrap items-center gap-1 rounded border border-trs-border/60 bg-trs-surface p-1.5 text-xs">
												<span class="flex size-5 shrink-0 items-center justify-center rounded-full bg-[#c89a3c] font-mono text-[10px] font-extrabold text-[#2b1e10]">
													{rec.tier}
												</span>
												{@render itemChip(rec.ingA, `#${rec.ingA}`)}
												<span class="font-bold text-trs-muted">+</span>
												{@render itemChip(rec.ingB, `#${rec.ingB}`)}
												<span class="font-bold text-trs-heading">→</span>
												{@render itemChip(rec.out, `#${rec.out}`)}
											</div>
										{/each}
									</div>
								</div>
							</div>
						</div>
					</div>
				</section>

				<!-- G. Character-Affecting Dialogue Choices -->
				<section id="secret-g" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<span id="sec-dialogue-choices" class="sr-only"></span>
					<div class="flex flex-wrap items-center justify-between gap-3 border-b border-trs-border pb-3">
						<div>
							<a
								href="#secret-g"
								class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#c89a3c]/20 px-2.5 py-0.5 text-[11px] font-bold text-trs-heading hover:border-trs-gold"
							>
								<span>{loc({ en: 'Section G', ja: 'G. キャラクター影響選択肢', vi: 'Mục G' })}</span>
								<span class="font-mono text-[10px] text-trs-muted">#</span>
							</a>
							<h2 class="mt-1 font-display text-lg font-bold text-trs-heading sm:text-xl">
								{loc({
									en: 'Dialogue Choices Affecting Characters & Recruitments',
									ja: 'キャラクター加入・離脱・運命が変わる重要な会話選択肢',
									vi: 'Các Lựa Chọn Hội Thoại Ảnh Hưởng Đến Nhân Vật'
								})}
							</h2>
							<p class="mt-0.5 text-xs text-trs-muted">
								{loc({
									en: 'Every major prompt where your dialogue pick permanently recruits, promotes, kills, dismisses, or alters a character — click any portrait to inspect stats or open the exact ROM script.',
									ja: '会話中の選択で仲間の加入・昇格・死亡・永久離脱・イベント分岐が決まる全シーン一覧。セリフボタンで該当スクリプトを直接開けます。',
									vi: 'Tổng hợp các câu hỏi lựa chọn làm thay đổi số phận, thăng cấp, sống/chết hoặc rời đội vĩnh viễn của nhân vật — nhấn nút Đọc thoại để xem nguyên văn từng nhánh.'
								})}
							</p>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
						{#each characterDialogueChoices as dc (dc.id)}
							<div class="flex flex-col justify-between gap-3 rounded-xl border border-trs-border bg-trs-surface p-4 shadow-2xs">
								<div class="space-y-2.5">
									<div class="flex flex-wrap items-start justify-between gap-2 border-b border-trs-border/70 pb-2.5">
										<h3 class="font-display text-sm font-bold text-trs-heading sm:text-base">
											{loc(dc.title)}
										</h3>
										<span class="shrink-0 rounded-full border border-[#8f7a3e]/70 bg-[#c89a3c]/20 px-2 py-0.5 text-[10px] font-bold text-trs-heading">
											{loc(dc.when)}
										</span>
									</div>

									<div class="flex flex-wrap items-center gap-1.5">
										{#each dc.charIds as cid (cid)}
											{@render charChip(cid, `#${cid}`)}
										{/each}
									</div>

									{#if dc.prereq}
										<div class="rounded-lg border border-trs-border/70 bg-trs-surface-alt/70 px-3 py-1.5 text-[11px] leading-relaxed text-trs-muted">
											<strong class="text-trs-heading">{loc({ en: 'Condition:', ja: '発生条件:', vi: 'Điều kiện:' })}</strong>
											{loc(dc.prereq)}
										</div>
									{/if}

									<p class="rounded-lg border border-[#b8a567]/60 bg-[#faf5e8] px-3 py-2 text-xs font-medium italic text-trs-ink">
										{loc(dc.prompt)}
									</p>

									<div class="space-y-1.5">
										{#each dc.options as opt, oi (`${dc.id}-o-${oi}`)}
											{@const toneCls =
												opt.tone === 'good'
													? 'border-emerald-700/35 bg-emerald-50/75 text-emerald-950'
													: opt.tone === 'danger'
														? 'border-rose-700/40 bg-rose-50/85 text-rose-950'
														: opt.tone === 'warn'
															? 'border-amber-700/40 bg-amber-50/85 text-amber-950'
															: 'border-trs-border bg-trs-surface-alt/55 text-trs-ink'}
											<div class="rounded-lg border px-3 py-2 text-xs leading-relaxed {toneCls}">
												<div class="font-bold">{loc(opt.label)}</div>
												<div class="mt-0.5 opacity-95">{loc(opt.effect)}</div>
											</div>
										{/each}
									</div>

									{#if dc.notice}
										<div class="rounded-lg border border-[#c89a3c]/60 bg-[#f6ebd0] px-3 py-2 text-xs leading-relaxed text-[#4a3210]">
											{loc(dc.notice)}
										</div>
									{/if}
								</div>

								<div class="flex flex-wrap items-center gap-2 border-t border-trs-border/60 pt-2.5">
									{#each dc.dialogues as dlg (`${dc.id}-${dlg.fileId}`)}
										<button
											type="button"
											onclick={() =>
												(dialogueModalState = {
													fileId: dlg.fileId,
													highlightRecordId: dlg.recordIds[0] ?? null,
													highlightRecordIds: dlg.recordIds,
													title: loc(dlg.label)
												})}
											class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#efe4c2] px-2.5 py-1.5 text-[11px] font-bold text-[#2b1e10] transition hover:border-[#6e440c] hover:bg-[#e5d5a7]"
										>
											<MessageSquareText class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
											<span>{loc(dlg.label)}</span>
										</button>
									{/each}
								</div>
							</div>
						{/each}
					</div>
				</section>
			</div>

		{:else if activeTab === 'treasures'}
			<div class="space-y-6">
				<!-- 1. Map 9 (BM90) — Hidden Desert Guild Key -->
				<section id="treasures-map9" class="trs-card scroll-mt-24 grid grid-cols-1 gap-5 p-5 md:grid-cols-12">
					<div class="space-y-2.5 md:col-span-6">
						<div class="flex items-center gap-2">
							<KeyRound class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Map 9 (BM90) — Hidden Desert *Member Key (Guild Key)',
									ja: '第9章 (BM90) — 砂漠の隠しアイテム「☆ギルドのカギ」',
									vi: 'Chương 9 (BM90) — Vật phẩm ẩn *Member Key (Guild Key)'
								})}
							</h2>
						</div>
						<p class="text-xs leading-relaxed text-trs-ink">
							{loc({
								en: 'Wait on tile (22, 13) — 2 tiles east of Narcus at (20, 13) — to unearth the *Member Key (Guild Key), unlocking Secret Shops across the campaign! You can immediately spend it at Map 9’s own NW Secret Shop house at (4, 2).',
								ja: 'ナルサス (20, 13) の東2マスにある砂地 (22, 13) で待機すると「☆ギルドのカギ」を発見！そのまま同じマップ北西の民家 (4, 2) の秘密の店に入店できます。',
								vi: 'Cho đơn vị đứng chờ tại ô cát (22, 13) — cách Narcus (20, 13) 2 ô về hướng đông — để nhặt *Member Key (Guild Key), mở khóa toàn bộ Cửa hàng Bí mật! Dùng được ngay tại ngôi nhà (4, 2) góc tây bắc.'
							})}
						</p>
						<div class="flex flex-wrap items-center gap-2 pt-1">
							{@render itemChip(138, '*Member Key')}
							{@render charChip(13, 'Narcus')}
							<a
								href="{base}/maps/?id=BM90"
								class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
							>
								BM90 <ExternalLink class="size-3" />
							</a>
						</div>
					</div>
					<div class="md:col-span-6">
						{@render wholeMapWithPins('BM90', [
							{ key: 'bm90-key', x: 22, y: 13, label: loc({ en: 'Guild Key', ja: 'ギルドのカギ', vi: 'Guild Key' }), badgeText: '★', tone: 'gold' },
							{ key: 'bm90-shop', x: 4, y: 2, label: loc({ en: 'Secret Shop House', ja: '秘密の店', vi: 'Nhà Bí Mật' }), badgeText: '$', tone: 'crimson' }
						])}
					</div>
				</section>

				<!-- 2. Ocus Mayor's Treasury (BM73) — Choose 5 of 28 Chests -->
				{#if ocusChests.length > 0}
					{@const meta73 = mapMetaById.get('BM73')}
					{@const t73X = meta73?.tilesX ?? 14}
					{@const t73Y = meta73?.tilesY ?? 12}
					{@const p73W = meta73?.pixelWidth ?? 336}
					{@const p73H = meta73?.pixelHeight ?? 240}
					<section id="treasures-bm73" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
						<div class="flex flex-wrap items-start justify-between gap-3 border-b border-trs-border pb-3">
							<div class="space-y-1">
								<div class="flex flex-wrap items-center gap-2">
									<Gem class="size-5 text-trs-gold-strong" aria-hidden="true" />
									<h2 class="font-display text-lg font-bold text-trs-heading sm:text-xl">
										{loc({
											en: 'Ocus Mayor’s Treasury (BM73) — Choose Any 5 of 28 Chests',
											ja: 'オークス町長の宝物庫 (BM73) — 28個の宝箱から5つを選択',
											vi: 'Kho Báu Thị Trưởng Ocus (BM73) — Chọn 5 trong 28 Rương'
										})}
									</h2>
									<span class="rounded-full border border-[#9e2a2b]/40 bg-[#fdf2f0] px-2.5 py-0.5 text-[11px] font-bold text-[#9e2a2b]">
										{loc({ en: 'After Map 14 (BM55)', ja: '14章クリア後', vi: 'Sau Chương 14 (BM55)' })}
									</span>
								</div>
								<p class="text-xs leading-relaxed text-trs-ink">
									{loc({
										en: 'After Holmes liberates Ocus on Map 14 (BM55), the grateful Mayor invites Holmes into the Ocus Treasury (BM73) and allows him to open any 5 chests out of 28. Never waste picks on the 10 Money Bags — prioritize @Azoth, Promotion Crests, Brave Crossbow, Physic, and Magic Shield!',
										ja: '第14章 (BM55) でオークスを解放すると、町長がホームズを宝物庫 (BM73) へ案内し「好きな宝箱を5つまで開けてよい」と申し出ます。10個の金塊袋は避け、★エリクサー・クラスチェンジの証・リピータボウ・とおいやしの杖・まほうのたて等を優先しよう！',
										vi: 'Sau khi Holmes giải phóng thị trấn Ocus ở Chương 14 (BM55), Thị trưởng mời Holmes vào Kho báu Ocus (BM73) và cho phép mở tối đa 5 rương bất kỳ trong số 28 rương. Tránh mở 10 Túi tiền (Money Bag) — hãy ưu tiên @Azoth, Huy hiệu thăng cấp, Brave Crossbow, Physic và Magic Shield!'
									})}
								</p>
							</div>
							<div class="flex flex-wrap items-center gap-2">
								<button
									type="button"
									onclick={() =>
										(dialogueModalState = {
											fileId: 'MB1_MB103',
											highlightRecordId: 0,
											highlightRecordIds: [0, 1],
											title: loc({
												en: 'Ocus Mayor Treasury Dialogue (MB1_MB103)',
												ja: 'オークス町長 宝物庫会話 (MB1_MB103)',
												vi: 'Hội thoại Thị trưởng Kho báu Ocus (MB1_MB103)'
											})
										})}
									class="inline-flex items-center gap-1.5 rounded-lg border border-[#2c2010] bg-[#c89a3c] px-3 py-1.5 text-xs font-bold text-[#2b1e10] transition hover:opacity-90"
								>
									<MessageSquareText class="size-3.5" aria-hidden="true" />
									<span>{loc({ en: 'Read Mayor Dialogue', ja: '町長の会話を読む', vi: 'Đọc thoại Thị trưởng' })}</span>
								</button>
								<a
									href="{base}/maps/?id=BM73"
									class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-trs-surface px-3 py-1.5 text-xs font-semibold text-trs-heading transition hover:border-trs-gold"
								>
									<span>BM73</span>
									<ExternalLink class="size-3.5" aria-hidden="true" />
								</a>
							</div>
						</div>

						<!-- Tier Filter Pills -->
						<div class="flex flex-wrap items-center gap-2 text-xs font-bold">
							{#each [
								{ id: 'all', label: { en: `All Chests (${ocusChests.length})`, ja: `すべて (${ocusChests.length})`, vi: `Tất cả (${ocusChests.length})` } },
								{ id: 'top', label: { en: `Top Picks (${ocusChests.filter((c) => c.tier === 'top').length})`, ja: `最優先 (${ocusChests.filter((c) => c.tier === 'top').length})`, vi: `Ưu tiên hàng đầu (${ocusChests.filter((c) => c.tier === 'top').length})` } },
								{ id: 'good', label: { en: `Stat Boosters & Gear (${ocusChests.filter((c) => c.tier === 'good').length})`, ja: `能力薬・装備 (${ocusChests.filter((c) => c.tier === 'good').length})`, vi: `Thuốc & Trang bị (${ocusChests.filter((c) => c.tier === 'good').length})` } },
								{ id: 'avoid', label: { en: `Avoid: Money Bags (${ocusChests.filter((c) => c.tier === 'avoid').length})`, ja: `非推奨: 金塊 (${ocusChests.filter((c) => c.tier === 'avoid').length})`, vi: `Tránh: Túi tiền (${ocusChests.filter((c) => c.tier === 'avoid').length})` } }
							] as fBtn (fBtn.id)}
								<button
									type="button"
									onclick={() => (ocusFilter = fBtn.id as OcusFilter)}
									class="rounded-lg border px-3 py-1.5 transition {ocusFilter === fBtn.id
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
								>
									{loc(fBtn.label)}
								</button>
							{/each}
						</div>

						<div class="grid grid-cols-1 gap-5 xl:grid-cols-12">
							<!-- Left: Whole BM73 Treasury Map with Interactive Chest Pins -->
							<div class="xl:col-span-5">
								<div class="rounded-xl border border-trs-border bg-[#dfd3ae] p-2.5">
									<div
										class="relative mx-auto w-full overflow-hidden rounded-lg border border-[#8f7a3e]/80 shadow-sm"
										style="aspect-ratio: {p73W} / {p73H};"
									>
										<img
											src={assetUrl('maps/BM73.webp')}
											alt="Ocus Treasury BM73"
											class="pixelated block size-full object-fill"
										/>
										{#each filteredOcusChests as ch (ch.index)}
											{@const leftPct = ((ch.x + 0.5) / t73X) * 100}
											{@const topPct = ((ch.y + 0.5) / t73Y) * 100}
											{@const isActive = activeOcusIdx === ch.index}
											<button
												type="button"
												onmouseenter={() => (hoveredOcusIdx = ch.index)}
												onmouseleave={() => {
													if (hoveredOcusIdx === ch.index) hoveredOcusIdx = null;
												}}
												onfocus={() => (hoveredOcusIdx = ch.index)}
												onblur={() => {
													if (hoveredOcusIdx === ch.index) hoveredOcusIdx = null;
												}}
												onclick={() =>
													(pinnedOcusIdx = pinnedOcusIdx === ch.index ? null : ch.index)}
												aria-label="#{ch.index} ({ch.x},{ch.y})"
												style="left: {leftPct}%; top: {topPct}%;"
												class="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none {isActive
													? 'z-30'
													: 'z-10'}"
											>
												{#if isActive}
													<span class="pointer-events-none absolute -inset-2 animate-ping rounded-full bg-[#fde047]/70"></span>
												{/if}
												<span
													class="relative flex size-5.5 items-center justify-center rounded-full border-2 font-mono text-[10px] font-extrabold shadow-md transition-transform {isActive
														? 'scale-125 border-[#9e2a2b] bg-[#fde047] text-[#2b1e10] ring-2 ring-[#9e2a2b]/50'
														: ch.tier === 'top'
															? 'border-[#2b1e10] bg-[#f59e0b] text-[#2b1e10]'
															: ch.tier === 'good'
																? 'border-[#2b1e10] bg-[#10b981] text-white'
																: 'border-[#2b1e10] bg-[#cbd5e1] text-[#334155]'}"
												>
													{ch.index}
												</span>
											</button>
										{/each}

										{#if activeOcusChest}
											{@const tipIt = itemMap.get(activeOcusChest.itemId)}
											{@const tipLeft = ((activeOcusChest.x + 0.5) / t73X) * 100}
											{@const tipTop = ((activeOcusChest.y + 0.5) / t73Y) * 100}
											<div
												class="pointer-events-none absolute z-40 flex max-w-[230px] -translate-x-1/2 items-center gap-2 rounded-lg border border-[#8f7a3e] bg-[#faf5e8]/95 px-2.5 py-2 text-xs shadow-xl {tipTop <
												35
													? 'translate-y-5'
													: '-translate-y-[calc(100%+18px)]'}"
												style="left: {Math.min(76, Math.max(24, tipLeft))}%; top: {tipTop}%;"
											>
												{#if tipIt?.artworkPath}
													<img
														src={assetUrl(tipIt.artworkPath)}
														alt={loc(tipIt.name)}
														class="pixelated size-8 shrink-0 rounded border border-trs-border bg-[#efe4c2] object-contain"
													/>
												{/if}
												<div class="min-w-0">
													<div class="truncate font-bold text-trs-heading">
														#{activeOcusChest.index} {tipIt ? loc(tipIt.name) : `Item #${activeOcusChest.itemId}`}
													</div>
													<div class="font-mono text-[10px] font-semibold text-[#9e2a2b]">
														({activeOcusChest.x}, {activeOcusChest.y})
													</div>
												</div>
											</div>
										{/if}
									</div>
									<div class="mt-2 flex flex-wrap items-center justify-center gap-3 text-[11px] font-semibold text-trs-ink">
										<span class="inline-flex items-center gap-1">
											<span class="size-3 rounded-full border border-[#2b1e10] bg-[#f59e0b]"></span>
											{loc({ en: 'Top Picks', ja: '最優先', vi: 'Ưu tiên' })}
										</span>
										<span class="inline-flex items-center gap-1">
											<span class="size-3 rounded-full border border-[#2b1e10] bg-[#10b981]"></span>
											{loc({ en: 'Boosters & Gear', ja: '薬・装備', vi: 'Thuốc & Đồ' })}
										</span>
										<span class="inline-flex items-center gap-1">
											<span class="size-3 rounded-full border border-[#2b1e10] bg-[#cbd5e1]"></span>
											{loc({ en: 'Money Bags', ja: '金塊袋', vi: 'Túi tiền' })}
										</span>
									</div>
								</div>
							</div>

							<!-- Right: Interactive Chest Cards -->
							<div class="grid max-h-[460px] grid-cols-1 gap-2 overflow-x-hidden overflow-y-auto overscroll-contain pr-1 sm:grid-cols-2 xl:col-span-7">
								{#each filteredOcusChests as ch (ch.index)}
									{@const it = itemMap.get(ch.itemId)}
									{@const isActive = activeOcusIdx === ch.index}
									<button
										type="button"
										onmouseenter={() => (hoveredOcusIdx = ch.index)}
										onmouseleave={() => {
											if (hoveredOcusIdx === ch.index) hoveredOcusIdx = null;
										}}
										onfocus={() => (hoveredOcusIdx = ch.index)}
										onblur={() => {
											if (hoveredOcusIdx === ch.index) hoveredOcusIdx = null;
										}}
										onclick={() =>
											(pinnedOcusIdx = pinnedOcusIdx === ch.index ? null : ch.index)}
										class="flex items-start gap-2.5 rounded-xl border p-2.5 text-left transition {isActive
											? 'border-[#9e2a2b] bg-[#fde68a]/45 ring-2 ring-[#c89a3c]'
											: ch.tier === 'avoid'
												? 'border-trs-border/70 bg-trs-surface-alt/50 opacity-85 hover:border-trs-gold'
												: 'border-trs-border bg-trs-surface hover:border-trs-gold'}"
									>
										<div class="relative flex size-10 shrink-0 items-center justify-center rounded-lg border border-trs-border bg-[#efe4c2]">
											{#if it?.artworkPath}
												<img
													src={assetUrl(it.artworkPath)}
													alt={loc(it.name)}
													loading="lazy"
													class="pixelated size-8 object-contain"
												/>
											{:else if it}
												<span
													class="pixelated inline-block"
													style={spriteIconStyle(itemIconIndex(it), 1.5)}
												></span>
											{/if}
											<span
												class="absolute -top-1.5 -left-1.5 flex size-4.5 items-center justify-center rounded-full border border-[#2b1e10] font-mono text-[9px] font-extrabold {ch.tier ===
												'top'
													? 'bg-[#f59e0b] text-[#2b1e10]'
													: ch.tier === 'good'
														? 'bg-[#10b981] text-white'
														: 'bg-[#cbd5e1] text-[#334155]'}"
											>
												{ch.index}
											</span>
										</div>
										<div class="min-w-0 flex-1">
											<div class="flex items-center justify-between gap-1.5">
												<span class="truncate text-xs font-bold text-trs-heading">
													{it ? loc(it.name) : `Item #${ch.itemId}`}
												</span>
												<span class="inline-flex shrink-0 items-center gap-0.5 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] font-semibold text-trs-ink">
													({ch.x},{ch.y})
												</span>
											</div>
											<p class="mt-0.5 text-[11px] leading-snug text-trs-muted">
												{loc(ch.note)}
											</p>
										</div>
									</button>
								{/each}
							</div>
						</div>
					</section>
				{/if}

				<!-- 3. Map 25 (BM28) — All 10 Buried Desert Treasures -->
				{#if desertTreasures.length > 0}
					{@const tilesX = mapMetaById.get('BM28')?.tilesX ?? 26}
					{@const tilesY = mapMetaById.get('BM28')?.tilesY ?? 24}
					{@const pixW = mapMetaById.get('BM28')?.pixelWidth ?? 624}
					{@const pixH = mapMetaById.get('BM28')?.pixelHeight ?? 480}
					<section id="treasures-map25" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
						<div class="flex flex-wrap items-start justify-between gap-3 border-b border-trs-border pb-3">
							<div class="space-y-1">
								<div class="flex items-center gap-2">
									<Sparkles class="size-5 text-trs-gold-strong" aria-hidden="true" />
									<h2 class="font-display text-lg font-bold text-trs-heading sm:text-xl">
										{t('secrets.desertTitle')}
									</h2>
								</div>
								<p class="text-xs text-trs-muted">{t('secrets.desertSubtitle')}</p>
								<p class="text-xs font-medium text-trs-heading">{t('secrets.desertHoverHint')}</p>
							</div>
							<a
								href="{base}/maps/?id=BM28"
								class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#c89a3c]/25 px-3 py-1.5 text-xs font-semibold text-trs-heading transition hover:bg-[#c89a3c]/40"
							>
								<span>BM28</span>
								<ExternalLink class="size-3.5" aria-hidden="true" />
							</a>
						</div>

						<div class="grid grid-cols-1 gap-5 xl:grid-cols-12">
							<!-- Left: Interactive BM28 Desert Map with 10 Numbered Golden Pins -->
							<div class="xl:col-span-6">
								<div class="rounded-xl border border-trs-border bg-[#dfd3ae] p-2.5">
									<div
										class="relative mx-auto w-full overflow-hidden rounded-lg border border-[#8f7a3e]/80 shadow-sm"
										style="aspect-ratio: {pixW} / {pixH};"
									>
										<img
											src={assetUrl('maps/BM28.webp')}
											alt="Map 25 BM28 Desert"
											class="pixelated block size-full object-fill"
										/>

										{#each desertTreasures as tr (tr.index)}
											{@const leftPct = ((tr.x + 0.5) / tilesX) * 100}
											{@const topPct = ((tr.y + 0.5) / tilesY) * 100}
											{@const isActive = activeTreasureIdx === tr.index}
											<button
												type="button"
												onmouseenter={() => (hoveredTreasureIdx = tr.index)}
												onmouseleave={() => {
													if (hoveredTreasureIdx === tr.index) hoveredTreasureIdx = null;
												}}
												onfocus={() => (hoveredTreasureIdx = tr.index)}
												onblur={() => {
													if (hoveredTreasureIdx === tr.index) hoveredTreasureIdx = null;
												}}
												onclick={() =>
													(pinnedTreasureIdx = pinnedTreasureIdx === tr.index ? null : tr.index)}
												aria-label="#{tr.index} {loc(tr.itemName)} ({tr.x},{tr.y})"
												style="left: {leftPct}%; top: {topPct}%;"
												class="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none {isActive
													? 'z-30'
													: 'z-10'}"
											>
												{#if isActive}
													<span class="pointer-events-none absolute -inset-2 animate-ping rounded-full bg-[#fde047]/70"></span>
												{/if}
												<span
													class="relative flex size-6 items-center justify-center rounded-full border-2 font-mono text-[11px] font-extrabold shadow-md transition-transform {isActive
														? 'scale-125 border-[#9e2a2b] bg-[#fde047] text-[#2b1e10] ring-2 ring-[#9e2a2b]/50'
														: 'border-[#2b1e10] bg-[#e0b248] text-[#2b1e10] group-hover:scale-110 group-hover:bg-[#fde047]'}"
												>
													{tr.index}
												</span>
											</button>
										{/each}

										{#if activeTreasure}
											{@const tipItem = itemMap.get(activeTreasure.itemId)}
											{@const tipLeft = ((activeTreasure.x + 0.5) / tilesX) * 100}
											{@const tipTop = ((activeTreasure.y + 0.5) / tilesY) * 100}
											<div
												class="pointer-events-none absolute z-40 flex max-w-[230px] -translate-x-1/2 items-center gap-2 rounded-lg border border-[#8f7a3e] bg-[#faf5e8]/95 px-2.5 py-2 text-xs shadow-xl {tipTop <
												30
													? 'translate-y-5'
													: '-translate-y-[calc(100%+18px)]'}"
												style="left: {Math.min(78, Math.max(22, tipLeft))}%; top: {tipTop}%;"
											>
												{#if tipItem?.artworkPath}
													<img
														src={assetUrl(tipItem.artworkPath)}
														alt={loc(activeTreasure.itemName)}
														class="pixelated size-9 shrink-0 rounded border border-trs-border bg-[#efe4c2] object-contain"
													/>
												{:else if tipItem}
													<span
														class="inline-block shrink-0 rounded border border-trs-border bg-[#efe4c2]"
														style={spriteIconStyle(itemIconIndex(tipItem), 1.5)}
													></span>
												{/if}
												<div class="min-w-0">
													<div class="truncate font-bold text-trs-heading">
														#{activeTreasure.index} {loc(activeTreasure.itemName)}
													</div>
													<div class="font-mono text-[10px] font-semibold text-[#9e2a2b]">
														({activeTreasure.x}, {activeTreasure.y})
													</div>
													<div class="line-clamp-2 text-[10px] leading-snug text-trs-muted">
														{loc(activeTreasure.note)}
													</div>
												</div>
											</div>
										{/if}
									</div>
								</div>
							</div>

							<!-- Right: Interactive 10-Treasure Card Grid -->
							<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:col-span-6">
								{#each desertTreasures as tr (tr.index)}
									{@const it = itemMap.get(tr.itemId)}
									{@const isActive = activeTreasureIdx === tr.index}
									<button
										type="button"
										onmouseenter={() => (hoveredTreasureIdx = tr.index)}
										onmouseleave={() => {
											if (hoveredTreasureIdx === tr.index) hoveredTreasureIdx = null;
										}}
										onfocus={() => (hoveredTreasureIdx = tr.index)}
										onblur={() => {
											if (hoveredTreasureIdx === tr.index) hoveredTreasureIdx = null;
										}}
										onclick={() =>
											(pinnedTreasureIdx = pinnedTreasureIdx === tr.index ? null : tr.index)}
										class="flex items-start gap-2.5 rounded-xl border p-2.5 text-left transition {isActive
											? 'border-[#9e2a2b] bg-[#fde68a]/40 ring-2 ring-[#c89a3c]'
											: 'border-trs-border bg-trs-surface hover:border-trs-gold hover:bg-trs-surface-alt/70'}"
									>
										<div class="relative flex size-11 shrink-0 items-center justify-center rounded-lg border border-trs-border bg-[#efe4c2]">
											{#if it?.artworkPath}
												<img
													src={assetUrl(it.artworkPath)}
													alt={loc(tr.itemName)}
													loading="lazy"
													class="pixelated size-9 object-contain"
												/>
											{:else if it}
												<span
													class="pixelated inline-block"
													style={spriteIconStyle(itemIconIndex(it), 2)}
												></span>
											{/if}
											<span
												class="absolute -top-1.5 -left-1.5 flex size-5 items-center justify-center rounded-full border border-[#2b1e10] bg-[#e0b248] font-mono text-[10px] font-extrabold text-[#2b1e10]"
											>
												{tr.index}
											</span>
										</div>
										<div class="min-w-0 flex-1">
											<div class="flex items-center justify-between gap-1.5">
												<span class="truncate text-xs font-bold text-trs-heading">
													{loc(tr.itemName)}
												</span>
												<span class="inline-flex shrink-0 items-center gap-0.5 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] font-semibold text-trs-ink">
													<MapPin class="size-2.5 text-[#9e2a2b]" aria-hidden="true" />
													({tr.x},{tr.y})
												</span>
											</div>
											<p class="mt-0.5 text-[11px] leading-snug text-trs-muted">
												{loc(tr.note)}
											</p>
										</div>
									</button>
								{/each}
							</div>
						</div>
					</section>
				{/if}
			</div>

		{:else if activeTab === 'skills'}
			{@const meta76 = mapMetaById.get('BM76')}
			{@const t76X = meta76?.tilesX ?? 26}
			{@const t76Y = meta76?.tilesY ?? 24}
			{@const p76W = meta76?.pixelWidth ?? 624}
			{@const p76H = meta76?.pixelHeight ?? 480}
			<div class="space-y-6">
				<!-- Rules Banner -->
				<div class="rounded-xl border border-[#8f7a3e]/60 bg-[#f6efd9] p-4 text-xs leading-relaxed text-trs-ink">
					<strong class="text-trs-heading">
						{loc({ en: 'Skill House Rules:', ja: 'スキル道場のルール:', vi: 'Quy tắc Nhà học Kỹ năng:' })}
					</strong>
					{loc({
						en: 'Each character can hold at most 6 learned skills. Units who already have 6 skills or already know the taught skill are turned away (free houses can still be saved for another unit unless rejected after trigger — never send Garo into Map 1’s Sea Fighter house!). Map 30 dojos and free story houses are 1-use per playthrough; Brahd Oasis guilds charge 7,000G per lesson.',
						ja: '習得スキル上限は6個まで（6個満杯または習得済みキャラは断られます）。各民家・第30章道場はそれぞれ1回限り使用可能（第1章「海の戦士」民家にガロで入らないよう注意）。ブラードの訓練所は1回7,000G。',
						vi: 'Mỗi nhân vật giữ tối đa 6 kỹ năng (nếu đã đủ 6 hoặc đã biết kỹ năng đó sẽ bị từ chối). Mỗi nhà miễn phí & võ đường Chương 30 chỉ học được 1 lần duy nhất; các võ đường ở ốc đảo Brahd thu phí 7.000G mỗi lần.'
					})}
				</div>

				<!-- 1. Map 30 (BM76) — 9 Free Master Skill Dojos -->
				<section id="skills-map30" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5 sm:p-6">
					<div class="flex flex-wrap items-start justify-between gap-3 border-b border-trs-border pb-3">
						<div class="space-y-1">
							<div class="flex items-center gap-2">
								<Swords class="size-5 text-trs-gold-strong" aria-hidden="true" />
								<h2 class="font-display text-lg font-bold text-trs-heading sm:text-xl">
									{loc({
										en: 'Map 30 (BM76) — 9 Free Combat Skill Dojos',
										ja: '第30章 (BM76) — 9つの奥義スキル道場（無料・各1回）',
										vi: 'Chương 30 (BM76) — 9 Võ Đường Kỹ Năng Chiến Đấu Miễn Phí'
									})}
								</h2>
							</div>
							<p class="text-xs text-trs-muted">
								{loc({
									en: 'Tip: You can re-enter Map 30 from the World Map before starting Map 31 to hand out any unvisited dojos — but protect the houses from enemy Ogres during the battle!',
									ja: 'ヒント: 31章開始前ならワールドマップから再訪可能。ただし戦闘中に敵オーガに民家を破壊されないよう注意！',
									vi: 'Mẹo: Có thể quay lại Chương 30 từ Bản đồ Thế giới trước Chương 31 để học nốt các nhà còn trống — nhớ chặn Ogre phá nhà!'
								})}
							</p>
						</div>
						<div class="flex flex-wrap items-center gap-2">
							<button
								type="button"
								onclick={() =>
									(dialogueModalState = {
										fileId: 'MB1_MB129',
										highlightRecordId: activeDojo?.recordId ?? 20,
										highlightRecordIds: activeDojo ? [activeDojo.recordId] : null,
										title: loc({
											en: 'Map 30 Skill Dojos Script (MB1_MB129)',
											ja: '30章 スキル道場セリフ (MB1_MB129)',
											vi: 'Hội thoại 9 Võ đường Chương 30 (MB1_MB129)'
										})
									})}
								class="inline-flex items-center gap-1.5 rounded-lg border border-[#2c2010] bg-[#c89a3c] px-3 py-1.5 text-xs font-bold text-[#2b1e10] transition hover:opacity-90"
							>
								<MessageSquareText class="size-3.5" aria-hidden="true" />
								<span>{loc({ en: 'Read Dojo Dialogues', ja: '道場の会話を読む', vi: 'Đọc thoại Võ đường' })}</span>
							</button>
							<a
								href="{base}/maps/?id=BM76"
								class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-trs-surface px-3 py-1.5 text-xs font-semibold text-trs-heading hover:border-trs-gold"
							>
								BM76 <ExternalLink class="size-3.5" />
							</a>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-5 xl:grid-cols-12">
						<div class="xl:col-span-6">
							<div class="rounded-xl border border-trs-border bg-[#dfd3ae] p-2.5">
								<div
									class="relative mx-auto w-full overflow-hidden rounded-lg border border-[#8f7a3e]/80 shadow-sm"
									style="aspect-ratio: {p76W} / {p76H};"
								>
									<img
										src={assetUrl('maps/BM76.webp')}
										alt="Map 30 BM76 Skill Dojos"
										class="pixelated block size-full object-fill"
									/>
									{#each map30Dojos as dj (dj.index)}
										{@const sk = skillMap.get(dj.skillId)}
										{@const leftPct = ((dj.x + 0.5) / t76X) * 100}
										{@const topPct = ((dj.y + 0.5) / t76Y) * 100}
										{@const isActive = activeDojoIdx === dj.index}
										<button
											type="button"
											onmouseenter={() => (hoveredDojoIdx = dj.index)}
											onmouseleave={() => {
												if (hoveredDojoIdx === dj.index) hoveredDojoIdx = null;
											}}
											onfocus={() => (hoveredDojoIdx = dj.index)}
											onblur={() => {
												if (hoveredDojoIdx === dj.index) hoveredDojoIdx = null;
											}}
											onclick={() =>
												(pinnedDojoIdx = pinnedDojoIdx === dj.index ? null : dj.index)}
											aria-label="#{dj.index} {sk ? loc(sk.name) : ''} ({dj.x},{dj.y})"
											style="left: {leftPct}%; top: {topPct}%;"
											class="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none {isActive
												? 'z-30'
												: 'z-10'}"
										>
											{#if isActive}
												<span class="pointer-events-none absolute -inset-2 animate-ping rounded-full bg-[#fde047]/75"></span>
											{/if}
											<span
												class="relative flex size-6 items-center justify-center rounded-full border-2 font-mono text-[11px] font-extrabold shadow-md transition-transform {isActive
													? 'scale-125 border-[#9e2a2b] bg-[#fde047] text-[#2b1e10] ring-2 ring-[#9e2a2b]/50'
													: 'border-[#2b1e10] bg-[#e0b248] text-[#2b1e10] group-hover:scale-110 group-hover:bg-[#fde047]'}"
											>
												{dj.index}
											</span>
										</button>
									{/each}

									{#if activeDojo}
										{@const dsk = skillMap.get(activeDojo.skillId)}
										{@const tipLeft = ((activeDojo.x + 0.5) / t76X) * 100}
										{@const tipTop = ((activeDojo.y + 0.5) / t76Y) * 100}
										<div
											class="pointer-events-none absolute z-40 rounded-lg border border-[#8f7a3e] bg-[#faf5e8]/95 px-2.5 py-1.5 text-xs shadow-xl {tipTop <
											30
												? 'translate-y-5'
												: '-translate-y-[calc(100%+18px)]'}"
											style="left: {Math.min(76, Math.max(24, tipLeft))}%; top: {tipTop}%;"
										>
											<div class="font-bold text-trs-heading">
												#{activeDojo.index} {dsk ? loc(dsk.name) : `Skill #${activeDojo.skillId}`}
											</div>
											<div class="font-mono text-[10px] font-semibold text-[#9e2a2b]">
												({activeDojo.x}, {activeDojo.y})
											</div>
										</div>
									{/if}
								</div>
							</div>
						</div>

						<div class="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:col-span-6">
							{#each map30Dojos as dj (dj.index)}
								{@const sk = skillMap.get(dj.skillId)}
								{@const isActive = activeDojoIdx === dj.index}
								<button
									type="button"
									onmouseenter={() => (hoveredDojoIdx = dj.index)}
									onmouseleave={() => {
										if (hoveredDojoIdx === dj.index) hoveredDojoIdx = null;
									}}
									onfocus={() => (hoveredDojoIdx = dj.index)}
									onblur={() => {
										if (hoveredDojoIdx === dj.index) hoveredDojoIdx = null;
									}}
									onclick={() =>
										(pinnedDojoIdx = pinnedDojoIdx === dj.index ? null : dj.index)}
									class="flex flex-col gap-1.5 rounded-xl border p-2.5 text-left transition {isActive
										? 'border-[#9e2a2b] bg-[#fde68a]/40 ring-2 ring-[#c89a3c]'
										: 'border-trs-border bg-trs-surface hover:border-trs-gold'}"
								>
									<div class="flex items-center justify-between gap-2">
										<div class="flex items-center gap-1.5">
											<span class="flex size-5 shrink-0 items-center justify-center rounded-full border border-[#2b1e10] bg-[#e0b248] font-mono text-[10px] font-extrabold text-[#2b1e10]">
												{dj.index}
											</span>
											<SkillBadge skillId={dj.skillId} skill={sk} compact={true} />
										</div>
										<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] font-semibold text-trs-ink">
											({dj.x},{dj.y})
										</span>
									</div>
									<p class="text-[11px] leading-snug text-trs-muted">{loc(dj.note)}</p>
								</button>
							{/each}
						</div>
					</div>
				</section>

				<!-- 2. Free Story-Map Skill Houses (6 Maps with Whole Maps + Pins) -->
				<section id="skills-story" class="scroll-mt-24 space-y-3">
					<h2 class="font-display text-xl font-bold text-trs-heading">
						{loc({
							en: 'Free Story-Map Skill Houses (Terrain & Arena)',
							ja: '本編マップの無料スキル習得民家（地形・闘技スキル）',
							vi: 'Nhà học Kỹ năng Miễn phí trên Bản đồ Cốt truyện'
						})}
					</h2>
					<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
						{#each storySkillHouses as sh (`${sh.mapId}-${sh.x}-${sh.y}`)}
							{@const sk = skillMap.get(sh.skillId)}
							<div class="trs-scroll-frame space-y-3 p-4">
								<div class="flex flex-wrap items-start justify-between gap-2">
									<div>
										<div class="text-xs font-bold text-trs-muted">{loc(sh.chapter)}</div>
										<h3 class="font-display text-base font-bold text-trs-heading">
											{loc(sh.houseTitle)} — ({sh.x}, {sh.y})
										</h3>
									</div>
									<SkillBadge skillId={sh.skillId} skill={sk} />
								</div>

								{@render wholeMapWithPins(sh.mapId, [
									{
										key: `sh-${sh.mapId}-${sh.x}-${sh.y}`,
										x: sh.x,
										y: sh.y,
										label: loc(sh.houseTitle),
										badgeText: '★',
										tone: 'emerald'
									}
								])}

								<p class="text-xs leading-relaxed text-trs-ink">{loc(sh.note)}</p>

								<div class="flex flex-wrap items-center gap-2">
									<a
										href="{base}/maps/?id={sh.mapId}"
										class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
									>
										{sh.mapId} <ExternalLink class="size-3" />
									</a>
									{#if sh.dialogueFileId}
										<button
											type="button"
											onclick={() =>
												(dialogueModalState = {
													fileId: sh.dialogueFileId!,
													highlightRecordId: sh.dialogueSceneIds?.[0] ?? null,
													highlightRecordIds: sh.dialogueSceneIds ?? null,
													title: `${loc(sh.houseTitle)} (${sh.mapId})`
												})}
											class="inline-flex items-center gap-1 rounded-lg border border-[#2c2010] bg-[#c89a3c] px-2.5 py-1 text-xs font-bold text-[#2b1e10] hover:opacity-90"
										>
											<MessageSquareText class="size-3" />
											<span>{loc({ en: 'Read House Dialogue', ja: '会話を読む', vi: 'Đọc hội thoại' })}</span>
										</button>
									{/if}
								</div>
							</div>
						{/each}
					</div>
				</section>

				<!-- 3. Paid 7,000G Skill Guilds in Brahd Oasis (BM104 / BM108) -->
				<section id="skills-guilds" class="trs-card scroll-mt-24 space-y-4 p-5">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div>
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Brahd Oasis Paid Skill Guilds — 7,000G Each (Map 15 BM104 & Map 22 BM108)',
									ja: 'ブラードの有料スキル訓練所 — 各7,000G（15章 BM104 ／ 22章 BM108）',
									vi: 'Võ Đường Thu Phí 7.000G tại Ốc đảo Brahd (Ch.15 BM104 & Ch.22 BM108)'
								})}
							</h2>
							<p class="text-xs text-trs-muted">
								{loc({
									en: 'Every town house in Brahd Oasis teaches one of the 8 terrain/anti-evil/arena skills for 7,000G (usable repeatedly for multiple units!).',
									ja: 'ブラードの町中の民家では、以下の8種類のスキルを1回7,000Gで何度でも習得できます。',
									vi: 'Các ngôi nhà trong thị trấn Brahd dạy 8 kỹ năng Địa hình / Phá Tà / Võ đài với giá 7.000G mỗi lần (học được nhiều người).'
								})}
							</p>
						</div>
						<div class="flex gap-2">
							<a
								href="{base}/maps/?id=BM104"
								class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
							>
								BM104 <ExternalLink class="size-3" />
							</a>
							<a
								href="{base}/maps/?id=BM108"
								class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
							>
								BM108 <ExternalLink class="size-3" />
							</a>
						</div>
					</div>

					<div class="grid grid-cols-1 items-start gap-4 md:grid-cols-12">
						<div class="md:col-span-5">
							{@render wholeMapWithPins('BM104', [
								{ key: 'b-guilds', x: 14, y: 15, label: loc({ en: 'Brahd Town Guilds', ja: '訓練所街区', vi: 'Khu Võ Đường' }), badgeText: 'G', tone: 'gold' }
							])}
						</div>
						<div class="grid grid-cols-1 content-start gap-2 sm:grid-cols-2 md:col-span-7">
							{#each brahdPaidGuildSkillIds as sid (sid)}
								{@const sk = skillMap.get(sid)}
								<div class="flex items-center justify-between gap-2 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5">
									<SkillBadge skillId={sid} skill={sk} compact={true} />
									<span class="shrink-0 whitespace-nowrap font-mono text-[11px] font-bold text-[#8a5710]">7,000 G</span>
								</div>
							{/each}
						</div>
					</div>
				</section>
			</div>

		{:else if activeTab === 'shops'}
			<div class="space-y-6">
				<!-- Secret Shops & Rare Shops (with Whole Map + House Notice) -->
				<section id="secret-shops" class="scroll-mt-24 space-y-4">
					<div>
						<h2 class="font-display text-xl font-bold text-trs-heading">
							{loc({
								en: 'Secret Shops (Guild Key) & Special Rare Shops',
								ja: '秘密の店（要ギルドの鍵）＆ レアショップ一覧',
								vi: 'Cửa hàng Bí mật (Guild Key) & Cửa hàng Hiếm'
							})}
						</h2>
						<p class="text-xs text-trs-muted">
							{loc({
								en: 'Guild Key sources: Hidden sand tile (22, 13) on Map 9 (BM90) with Narcus, or forge Thief’s Dagger + Bridge Key at Ligria.',
								ja: 'ギルドの鍵入手: 第9章BM90の砂地 (22, 13)、またはリグリア鍛冶でシーフソード＋跳ね橋の鍵を合成。',
								vi: 'Cách lấy Guild Key: Ô cát ẩn (22, 13) ở Chương 9 (BM90), hoặc rèn Thief’s Dagger + Bridge Key tại Ligria.'
							})}
						</p>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
						{#each secretShops as sh, sidx (`shop-${sh.index ?? sidx}`)}
							{@const idxNum = Number(sh.index ?? sidx)}
							{@const isSecret = Number(sh.kind) === 3}
							{@const noteInfo = secretShopNotes[idxNum]}
							{@const fallbackMap = sh.maps?.[0]}
							{@const mapId = noteInfo?.mapId ?? fallbackMap?.mapId ?? null}
							<div class="trs-scroll-frame space-y-3 p-5">
								<div class="flex items-start justify-between gap-2">
									<div>
										<div class="flex flex-wrap items-center gap-2">
											<span class="rounded-full border px-2.5 py-0.5 text-[11px] font-semibold {isSecret
												? 'border-purple-700/35 bg-purple-100 text-purple-900'
												: 'border-amber-700/35 bg-amber-100 text-amber-900'}">
												{isSecret
													? loc({ en: 'Guild Key Secret Shop', ja: '秘密の店', vi: 'Cửa hàng Bí mật' })
													: loc({ en: 'Special Rare Shop', ja: '特殊レア店', vi: 'Cửa hàng Hiếm' })}
											</span>
											{#if mapId}
												<a
													href="{base}/maps/?id={mapId}"
													class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[11px] font-semibold text-trs-heading hover:border-trs-gold"
												>
													<span>{mapId}</span>
													<ExternalLink class="size-3" aria-hidden="true" />
												</a>
											{/if}
										</div>
										<h3 class="mt-1.5 font-display text-sm font-bold text-trs-heading">
											{noteInfo
												? loc(noteInfo.text)
												: fallbackMap
													? loc(fallbackMap.label)
													: loc({ en: 'Special Shop', ja: '特殊ショップ', vi: 'Cửa hàng Đặc biệt' })}
										</h3>
									</div>
								</div>

								{#if mapId && noteInfo}
									{@render wholeMapWithPins(
										mapId,
										noteInfo.pins.map((p, pi) => ({
											key: `${mapId}-${idxNum}-${pi}`,
											x: p.x,
											y: p.y,
											label: loc(p.label),
											badgeText: p.tone === 'crimson' ? '$' : '★',
											tone: p.tone
										}))
									)}
									<div class="flex items-start gap-2 rounded-lg border border-[#9e2a2b]/30 bg-[#fdf2f0] px-3 py-2 text-xs text-[#2b1e10]">
										<MapPin class="mt-0.5 size-3.5 shrink-0 text-[#9e2a2b]" aria-hidden="true" />
										<span>{loc(noteInfo.notice)}</span>
									</div>
								{/if}

								<div class="divide-y divide-trs-border rounded-lg border border-trs-border bg-trs-surface">
									{#each sh.items as itemId}
										{@const it = itemMap.get(itemId)}
										<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
										<div
											role="group"
											tabindex="0"
											onmouseenter={(e) => it && showItemHover(it, e)}
											onmousemove={moveItemHover}
											onmouseleave={hideItemHover}
											onfocus={(e) => it && showItemHover(it, e)}
											onblur={hideItemHover}
											class="flex cursor-help items-center justify-between gap-2 px-3 py-2 text-xs transition-colors hover:bg-trs-gold-soft/60 focus:bg-trs-gold-soft/60 focus:outline-none"
										>
											<div class="flex min-w-0 items-center gap-2 font-semibold text-trs-heading">
												{#if it}
													{#if it.artworkPath}
														<img
															src={assetUrl(it.artworkPath)}
															alt={loc(it.name)}
															loading="lazy"
															class="pixelated size-10 shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/60 object-contain p-0.5"
														/>
													{/if}
													<span
														class="pixelated inline-block shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80"
														style={spriteIconStyle(itemIconIndex(it), 2)}
														aria-hidden="true"
													></span>
												{/if}
												<span class="truncate">{it ? loc(it.name) : '—'}</span>
											</div>
											<div class="flex shrink-0 items-center gap-3 font-mono text-trs-muted">
												{#if it}
													<span>{it.uses} {t('stats.uses')}</span>
													<span class="font-bold text-trs-ink">{it.shopPrice.toLocaleString()} G</span>
												{/if}
											</div>
										</div>
									{/each}
								</div>
							</div>
						{/each}
					</div>
				</section>
			</div>

		{:else if activeTab === 'arenas'}
			<div class="space-y-6">
				<!-- Verified Arenas (with Whole Map + Arena Pin) -->
				<section id="arena-locations" class="trs-card scroll-mt-24 space-y-4 p-5">
					<div>
						<h2 class="font-display text-lg font-bold text-trs-heading">
							{loc({
								en: 'Verified Arena Locations & Rules',
								ja: '闘技場の位置・仕様一覧',
								vi: 'Vị trí Đấu trường & Quy tắc'
							})}
						</h2>
						<p class="text-xs text-trs-muted">
							{loc({
								en: '1v1 wagered combat with permanent death (Miracle Charm / Amulet protects once). Arena Fighter (+20 Hit/Avoid) applies inside.',
								ja: '1対1の賭け試合（敗北時ロスト・お守りで1回保護）。「闘技の戦士」スキルで命中・回避+20%。',
								vi: 'Đấu tay đôi đặt cược có chết vĩnh viễn (Miracle Charm cứu 1 lần). Kỹ năng Arena Fighter tăng +20 Chính xác/Né tránh.'
							})}
						</p>
					</div>

					<div class="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
						{#each arenaLocations as ar (ar.mapId)}
							<div class="space-y-2.5 rounded-xl border border-trs-border bg-trs-surface p-3.5">
								<div class="flex items-start justify-between gap-2">
									<div>
										<div class="font-display text-sm font-bold text-trs-heading">
											{loc(ar.chapter)}
										</div>
										<div class="font-mono text-[11px] font-semibold text-[#1d754e]">
											{ar.mapId} @ ({ar.x}, {ar.y})
										</div>
									</div>
									<a
										href="{base}/maps/?id={ar.mapId}"
										class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[11px] font-semibold text-trs-heading hover:border-trs-gold"
									>
										{ar.mapId} <ExternalLink class="size-3" />
									</a>
								</div>

								{@render wholeMapWithPins(ar.mapId, [
									{
										key: `ar-${ar.mapId}`,
										x: ar.x,
										y: ar.y,
										label: loc({ en: 'Arena', ja: '闘技場', vi: 'Đấu trường' }),
										badgeText: '⚔',
										tone: 'emerald'
									}
								])}

								<p class="text-xs leading-snug text-trs-muted">{loc(ar.note)}</p>
							</div>
						{/each}
					</div>
				</section>

				<!-- 2. Arena Rules, Wagers, Turn Order & Entry Restrictions -->
				<section id="arena-rules" class="trs-card scroll-mt-24 space-y-4 p-5">
					<div class="flex items-center gap-2 border-b border-trs-border pb-3">
						<Swords class="size-5 text-trs-gold-strong" aria-hidden="true" />
						<div>
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'How the Arena Works & Entry Preparation',
									ja: '闘技場の仕組みと挑戦前の準備',
									vi: 'Cơ chế Đấu trường & Chuẩn bị Trước khi Vào'
								})}
							</h2>
							<p class="text-xs text-trs-muted">
								{loc({
									en: 'Understand wagers, turn priority, lifelines, and why a unit may be refused entry.',
									ja: '参加費・先制判定・命綱アイテム・入場制限を事前に確認しておきましょう。',
									vi: 'Nắm rõ tiền cược, thứ tự đánh trước, vật phẩm cứu mạng và các điều kiện bị từ chối vào đấu trường.'
								})}
							</p>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
						<!-- Core Rules & Combat Order -->
						<div class="space-y-3 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs leading-relaxed text-trs-ink">
							<h3 class="font-display text-sm font-bold text-trs-heading">
								{loc({
									en: 'Combat Flow, Wagers & Permadeath Lifelines',
									ja: '基本ルール・賭け金・死亡対策',
									vi: 'Luật Đấu, Tiền Cược & Vật Phẩm Bảo Hiểm'
								})}
							</h3>
							<ul class="list-disc space-y-2 pl-4">
								<li>
									<strong>{loc({ en: 'Wager & Payout:', ja: '参加費と賞金:', vi: 'Tiền cược & Thưởng:' })}</strong>
									{loc({
										en: ' Entry fee equals your unit’s Combat Rating (W.P.) × 5. Winning refunds your wager plus Enemy W.P. × 5.',
										ja: ' 参加費は自軍ユニットの戦闘力 (W.P.) × 5。勝利すると「参加費 + 敵のW.P. × 5」を獲得できます。',
										vi: ' Tiền vào cửa bằng Chỉ số chiến đấu (W.P.) của bạn × 5. Thắng nhận lại tiền cược cộng thêm W.P. địch × 5.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'First Strike Priority:', ja: '先手判定:', vi: 'Quyền Đánh Trước:' })}</strong>
									{loc({
										en: ' Higher MOV attacks first → ties break by higher Attack Speed → ties go to the Player.',
										ja: ' 移動力 (Mv) が高い方が先制 → 同値なら攻速が高い方 → それも同じならプレイヤーが先手です。',
										vi: ' Bên có MOV cao hơn đánh trước → bằng MOV thì xét Tốc độ đánh (AS) → vẫn bằng thì người chơi đánh trước.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Equipment & Rerolls:', ja: '装備消耗とやり直し:', vi: 'Hao mòn Vũ khí & Đổi đối thủ:' })}</strong>
									{loc({
										en: ' Fights consume your own equipped weapon & shield durability. Press Cancel on the wager preview to reroll bad matchups, quit between matches, or reach 10 turns for an automatic draw (wager refunded).',
										ja: ' 自前の武器・盾を使い、通常戦闘と同じく耐久が減ります。対戦前の金額画面でキャンセルを押せば敵の再抽選や棄権ができ、10ターン経過で強制引き分け（参加費返還）になります。',
										vi: ' Dùng chính vũ khí và khiên đang mang (giảm độ bền như bình thường). Nhấn Hủy ở màn hình cược để đổi đối thủ khác, rút lui giữa các trận, hoặc qua 10 lượt sẽ tự động hòa và hoàn tiền.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Permadeath & Lifelines:', ja: 'ロスト対策:', vi: 'Chết vĩnh viễn & Cứu nguy:' })}</strong>
									{loc({
										en: ' Falling inside the Arena permanently kills the unit unless carrying ',
										ja: ' 敗北すると通常通りロストします。ただし ',
										vi: ' Thua trận sẽ chết vĩnh viễn trừ khi mang theo '
									})}
									{@render hoverItemChip(132, 'Miracle Charm')}
									{loc({
										en: ' (survives 1 fatal blow) or ',
										ja: ' （致死ダメージを1度耐える）か ',
										vi: ' (chặn tử vong 1 lần) hoặc '
									})}
									{@render hoverItemChip(131, 'Elixir')}
									{loc({
										en: ' (auto-activates to force a draw & refund your bet).',
										ja: ' （発動すると強制引き分け＋参加費返還）で保険をかけられます。',
										vi: ' (tự kích hoạt để xử hòa và hoàn lại tiền cược).'
									})}
								</li>
							</ul>
						</div>

						<!-- Entry Restrictions -->
						<div class="space-y-3 rounded-xl border border-trs-crimson/35 bg-[#f6e8e4]/70 p-4 text-xs leading-relaxed text-trs-ink">
							<div class="flex items-center gap-2">
								<AlertTriangle class="size-4 shrink-0 text-trs-crimson" aria-hidden="true" />
								<h3 class="font-display text-sm font-bold text-trs-crimson">
									{loc({
										en: 'Why the Arena Refuses Certain Units',
										ja: '闘技場に入場できない（断られる）条件',
										vi: 'Các Trường Hợp Bị Từ Chối Vào Đấu Trường'
									})}
								</h3>
							</div>
							<ul class="list-disc space-y-2 pl-4">
								<li>
									<strong>{loc({ en: 'Holding *Dullahan:', ja: '☆デュラハン所持:', vi: 'Đang giữ *Dullahan:' })}</strong>
									{loc({ en: ' Carrying ', ja: ' ', vi: ' Mang theo ' })}
									{@render hoverItemChip(23, '*Dullahan')}
									{loc({
										en: ' (e.g., Shigen) blocks Arena entry completely to prevent infinite auto-revives.',
										ja: ' を所持していると自動蘇生防止のため入場を拒否されます。',
										vi: ' (như Shigen) sẽ bị cấm vào đấu trường để tránh hồi sinh vô hạn.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Knowing the Mug Skill:', ja: 'スキル「すりとる」習得者:', vi: 'Có kỹ năng Mug:' })}</strong>
									{loc({ en: ' Any unit with ', ja: ' ', vi: ' Nhân vật sở hữu ' })}
									<SkillBadge skillId={18} skill={skillMap.get(18) ?? null} compact={true} />
									{loc({
										en: ' (or Bandit-flag thieves such as Maerchen / Bud) cannot enter the Arena.',
										ja: ' を持つユニットは闘技場を利用できません。',
										vi: ' không được phép tham gia thi đấu.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Unusable or Non-Counter Weapons:', ja: '反撃不可の武器:', vi: 'Vũ khí không thể phản đòn:' })}</strong>
									{loc({
										en: ' Entering unarmed, equipping only a staff, or equipping a weapon that cannot fight back at Arena range disqualifies the unit.',
										ja: ' 武器未装備・杖のみ・反撃できない武器を装備していると参加できません。',
										vi: ' Không có vũ khí, chỉ cầm gậy phép, hoặc cầm vũ khí không thể đánh trả sẽ bị từ chối.'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Combat Rating (W.P.) Ceiling / Floor:', ja: '戦闘力 (W.P.) の上限・下限:', vi: 'Giới hạn W.P. quá cao hoặc quá thấp:' })}</strong>
									{loc({
										en: ' Units whose stats + weapon push W.P. too high (~600+ W.P.) or too low cannot be matched — equip a lighter Iron/Slim weapon to lower W.P. if turned away.',
										ja: ' 強すぎても弱すぎても対戦相手が見つからず断られます（目安 W.P. 600前後が上限）。軽い鉄武器に持ち替えると入れる場合があります。',
										vi: ' Chỉ số + vũ khí đẩy W.P. vượt ngưỡng (~600+ W.P.) hoặc quá yếu sẽ không tìm được đối thủ — hãy đổi sang vũ khí nhẹ hơn để hạ W.P.'
									})}
								</li>
							</ul>
						</div>
					</div>
				</section>

				<!-- 3. Arena Enemy Classes, Danger Matchups & Random Enemy Skills -->
				<section id="arena-enemies" class="trs-card scroll-mt-24 space-y-4 p-5">
					<div class="flex items-center gap-2 border-b border-trs-border pb-3">
						<Award class="size-5 text-trs-gold-strong" aria-hidden="true" />
						<div>
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Arena Enemy Types, Dangerous Matchups & Random Skills',
									ja: '出現する敵クラス・危険な相手・ランダムスキル',
									vi: 'Các Loại Địch, Kèo Nguy Hiểm & Kỹ Năng Địch Trong Đấu Trường'
								})}
							</h2>
							<p class="text-xs text-trs-muted">
								{loc({
									en: 'Opponents scale to your unit’s Combat Rating and can roll dangerous extra skills and defensive shields.',
									ja: '対戦相手は味方のW.P.に比例して変化し、兵種スキルに加えて確率で追加スキルや盾を装備します。',
									vi: 'Đối thủ thay đổi theo W.P. của bạn và có thể ngẫu nhiên mang thêm kỹ năng phụ lẫn khiên phòng thủ.'
								})}
							</p>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
						<!-- Enemy Classes & Matchups -->
						<div class="space-y-3 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs leading-relaxed text-trs-ink">
							<h3 class="font-display text-sm font-bold text-trs-heading">
								{loc({
									en: 'Enemy Scaling, Best Targets & Classes to Cancel',
									ja: '敵の強さ・狙い目クラス・避けるべき相手',
									vi: 'Quy Luật Địch, Mục Tiêu Ngon Ăn & Kèo Cần Bỏ Qua'
								})}
							</h3>
							<ul class="list-disc space-y-2 pl-4">
								<li>
									<strong>{loc({ en: 'Matchmaking Scaling:', ja: '敵の強さの決定方法:', vi: 'Cách chọn sức mạnh địch:' })}</strong>
									{loc({
										en: ' Opponents are generated around 100–200 W.P. below your unit’s current W.P. Low-W.P. units fight unpromoted classes (Fighters, Soldiers, Mercenaries, Archers, Cavaliers, Armor Knights, Mages); high-W.P. units face promoted classes (Heroes, Swordmasters, Paladins, Gold Knights, Generals, Dragon Knights, Sages).',
										ja: ' 概ね自軍より W.P. が 100〜200 低い相手が選出されます。序盤は下級職中心、W.P. が上がるとソードマスター・ドラゴンナイト・ジェネラル・賢者などの上級職が登場します。',
										vi: ' Địch thường có W.P. thấp hơn bạn khoảng 100–200 điểm. W.P. thấp gặp lớp sơ cấp (Fighter, Mercenary, Armor Knight, Mage...); W.P. cao sẽ gặp lớp thăng chức (Swordmaster, Gold Knight, General, Dragon Knight, Sage...).'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Cancel & Reroll These Matchups:', ja: 'キャンセル推奨の危険な相手:', vi: 'Kèo Nguy Hiểm Nên Bấm Hủy Đổi Trận:' })}</strong>
									{loc({
										en: ' Skip Mages & Sages if your unit has low MAG (tomes pierce DEF), Swordmasters (high Avoid + lethal Crit bonuses), and high-MOV Gold Knights / Paladins (hit first + burst damage).',
										ja: ' 魔防の低いユニットにとっての魔道士・賢者、高回避・高必殺のソードマスター、先制・高火力のゴールドナイトは事故率が高いためキャンセルして再抽選しましょう。',
										vi: ' Tránh Pháp sư / Hiền giả (đánh xuyên Giáp), Swordmaster (Né & Chí mạng rất cao), và Gold Knight / Paladin (MOV cao đánh trước, sát thương mạnh).'
									})}
								</li>
								<li>
									<strong>{loc({ en: 'Best Safe Matchups:', ja: '安全な狙い目:', vi: 'Mục Tiêu An Toàn Nhất:' })}</strong>
									{loc({
										en: ' Target slow Armor Knights, Soldiers, or Fighters that you double easily with accurate or armor-effective weapons.',
										ja: ' 鈍足で追撃しやすいアーマーナイトや斧戦士などは命中も安定し、安全に撃破数を稼げます。',
										vi: ' Ưu tiên Armor Knight, Soldier hoặc Fighter chậm chạp để dễ dàng đánh đôi và hạ gục nhanh.'
									})}
								</li>
							</ul>
						</div>

						<!-- Enemy Skills & Shields -->
						<div class="space-y-3 rounded-xl border border-trs-border bg-trs-surface p-4 text-xs leading-relaxed text-trs-ink">
							<h3 class="font-display text-sm font-bold text-trs-heading">
								{loc({
									en: 'Random Enemy Arena Skills & Bonus Shields',
									ja: '敵が所持する追加スキル・装備盾の確率',
									vi: 'Tỷ Lệ Kỹ Năng Ngẫu Nhiên & Khiên Của Địch'
								})}
							</h3>
							<p class="text-trs-muted">
								{loc({
									en: 'Besides innate class skills (e.g., Generals with Big Shield), Arena opponents independently roll the following combat skills and shields:',
									ja: '各兵種固有スキル（例：ジェネラルの「大盾」）に加え、闘技場の敵は以下のスキルや盾を確率で所持します：',
									vi: 'Ngoài kỹ năng mặc định của lớp nhân vật (như Big Shield ở General), địch đấu trường còn có xác suất mang thêm:'
								})}
							</p>
							<div class="space-y-2">
								<div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt px-3 py-2">
									<div class="flex items-center gap-2">
										<SkillBadge skillId={42} skill={skillMap.get(42) ?? null} compact={true} />
										<span class="text-trs-muted">
											{loc({ en: '+20% Hit & Avoid in Arena', ja: '闘技場内で命中・回避+20%', vi: '+20% Chính xác & Né tránh' })}
										</span>
									</div>
									<span class="font-mono font-bold text-[#9e2a2b]">10%</span>
								</div>
								<div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt px-3 py-2">
									<div class="flex items-center gap-2">
										<SkillBadge skillId={9} skill={skillMap.get(9) ?? null} compact={true} />
										<span class="text-trs-muted">
											{loc({ en: 'Surprise consecutive hit', ja: '確率で2回連続攻撃', vi: 'Đánh bồi thêm đòn bất ngờ' })}
										</span>
									</div>
									<span class="font-mono font-bold text-[#9e2a2b]">5%</span>
								</div>
								<div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt px-3 py-2">
									<div class="flex items-center gap-2">
										<SkillBadge skillId={7} skill={skillMap.get(7) ?? null} compact={true} />
										<span class="text-trs-muted">
											{loc({ en: 'Cancels your crits & combat skills', ja: '味方の必殺・発動スキル無効化', vi: 'Kháng chí mạng & khóa kỹ năng' })}
										</span>
									</div>
									<span class="font-mono font-bold text-[#9e2a2b]">3%</span>
								</div>
								<div class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-trs-border/80 bg-trs-surface-alt px-3 py-2">
									<div class="flex items-center gap-2">
										<SkillBadge skillId={6} skill={skillMap.get(6) ?? null} compact={true} />
										<span class="text-trs-muted">
											{loc({ en: 'Class-innate on Generals (negates damage)', ja: 'ジェネラル等の兵種スキル（攻撃無効）', vi: 'Mặc định trên General (chặn sát thương)' })}
										</span>
									</div>
									<span class="font-mono font-bold text-trs-heading">
										{loc({ en: 'Class Skill', ja: '兵種固有', vi: 'Theo lớp' })}
									</span>
								</div>
							</div>
							<div class="flex flex-wrap items-center gap-2 pt-1">
								<span class="font-semibold text-trs-heading">
									{loc({ en: 'Random Shields:', ja: '所持盾:', vi: 'Khiên ngẫu nhiên:' })}
								</span>
								{@render hoverItemChip(167, 'Leather Shield')}
								<span class="font-mono font-semibold text-trs-muted">(7.5%)</span>
								{@render hoverItemChip(166, 'Iron Shield')}
								<span class="font-mono font-semibold text-trs-muted">(2.5%)</span>
							</div>
						</div>
					</div>
				</section>

				<!-- 4. Arena Tips & Weapon Star (50-100 Kills) Training Verdict -->
				<section id="arena-tips" class="trs-scroll-frame scroll-mt-24 space-y-4 p-5">
					<div class="flex items-center gap-2 border-b border-trs-border pb-3">
						<Sparkles class="size-5 text-trs-gold-strong" aria-hidden="true" />
						<div>
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Arena Tips & Training ★ Star Weapons (50–100 Kills)',
									ja: '闘技場攻略のコツ ＆ 武器の★（撃破数50〜100）育成評価',
									vi: 'Mẹo Đấu Trường & Giải Đáp Về Cày Vũ Khí ★ Sao (50–100 Mạng)'
								})}
							</h2>
						</div>
					</div>

					<!-- Direct Verdict Box on Weapon Star Training -->
					<div class="space-y-2.5 rounded-xl border border-[#c89a3c] bg-[#fdf6e2] p-4 text-xs leading-relaxed text-trs-ink">
						<div class="font-display text-sm font-bold text-[#6e440c]">
							{loc({
								en: 'Is the Arena the best place to train ★ Star Weapons?',
								ja: '闘技場は武器の「★（50〜100体撃破）」育成に最適？',
								vi: 'Đấu trường có phải nơi tốt nhất để cày Vũ khí ★ Sao (50–100 mạng) không?'
							})}
						</div>
						<p>
							{loc({
								en: 'Yes, Arena kills DO count toward your weapon’s kill counter (reaching 51+ kills adds +1% Crit per kill up to +50% at 100 kills), as well as weapon, class, and terrain mastery — but whether it is the “best” place depends on which army you are playing:',
								ja: '闘技場での勝利も通常戦と同様に武器の撃破数・武器熟練度・兵種／地形撃破数に加算されます（51体目から必殺+1%、100体で最大+50%）。ただし「最適かどうか」は部隊によって異なります：',
								vi: 'Có — số mạng hạ gục trong Đấu trường ĐƯỢC cộng vào bộ đếm của vũ khí (từ mạng thứ 51 trở đi tăng +1% Chí mạng mỗi mạng, tối đa +50% ở mốc 100 mạng) cũng như độ thông thạo địa hình/vũ khí. Tuy nhiên có “tốt nhất” hay không còn tùy theo đội quân:'
							})}
						</p>
						<ul class="list-disc space-y-1.5 pl-4">
							<li>
								<strong>{loc({ en: 'Runan’s Route (Best Option for Star + Gold Grinding):', ja: 'リュナン隊（★育成・金策・Lv上げの最有力）:', vi: 'Đội Runan (Lựa chọn tốt nhất):' })}</strong>
								{loc({
									en: ' Because Runan cannot enter Morse Tower or free World Map skirmishes, repeatable Arenas — especially Map 7 (with the Arena Fighter house nearby) and Map 14 — are your best infinite source of weapon kills, Gold, and EXP.',
									ja: ' リュナン隊はモースの塔やワールドマップ遭遇戦に入れないため、第7章（近くに「闘技の戦士」の民家あり）や第14章の闘技場が、武器の撃破数稼ぎ・金策・レベル上げを同時にこなせる最良の場になります。',
									vi: ' Vì đội Runan không thể vào Tháp Morse hay các trận giao tranh tự do, Đấu trường ở Chương 7 (cạnh nhà học Arena Fighter) và Chương 14 là nguồn farm mạng vũ khí, vàng và kinh nghiệm tốt nhất.'
								})}
							</li>
							<li>
								<strong>{loc({ en: 'Holmes’s Route (Morse Tower / Skirmishes Are Safer):', ja: 'ホームズ隊（モースの塔・遭遇戦の方が安全＆高効率）:', vi: 'Đội Holmes (Tháp Morse & Giao tranh an toàn hơn):' })}</strong>
								{loc({
									en: ' For grinding 50→100 kills purely on a weapon, Holmes’s army is safer inside Morse Tower or World Map skirmishes (Zombies / Skeletons / Ogres), where weak undead let you farm kills effortlessly without permadeath RNG or enemy Continue/Awareness procs.',
									ja: ' 武器の撃破数を安全に稼ぐだけなら、ホームズ隊はモースの塔や遭遇戦のモンスター／ゾンビ狩りの方がロストの危険や敵「連続」による事故がなく安定して速いです。',
									vi: ' Nếu chỉ muốn cày nhanh từ 50 → 100 mạng cho vũ khí, đội Holmes vào Tháp Morse hoặc đánh quái ngoài bản đồ sẽ an toàn và nhanh hơn hẳn vì không lo chết vĩnh viễn hay địch bất ngờ ra đòn Continue.'
								})}
							</li>
							<li>
								<strong>{loc({ en: 'Critical 100-Kill Warning — Blue ★ vs. Cursed Red ★:', ja: '【重要】100体目の青★／赤★（呪い）判定と修理:', vi: '【Cảnh báo mốc 100 mạng】Sao Xanh ★ và Sao Đỏ ★ Bị Nguyền:' })}</strong>
								{loc({
									en: ' When a weapon reaches its 100th kill, the game rolls whether it turns into a safe Light Blue ★ (+50% Crit) or a Cursed Red ★ (Devil backfire, ~ (50 − Luck)% chance to curse and ~ (31 − Luck)% self-damage rate on non-Dark users). Always save before the 100th kill and finish it with a high-Luck unit, and repair valued ★ weapons early using ',
									ja: ' 100体撃破の瞬間に安全な「青★」か自傷呪い付きの「赤★」かが判定されます（運が低いほど呪われやすい：(50−LUK)%）。必ず99体目でセーブし高LUKキャラで達成させ、耐久0で消滅する前に ',
									vi: ' Ở mạng thứ 100, game sẽ quay tỷ lệ biến vũ khí thành Sao Xanh an toàn hoặc Sao Đỏ bị nguyền tự sát thương (~ (50 − Luck)% tỷ lệ dính nguyền, ~ (31 − Luck)% tự phản đòn). Hãy luôn lưu game ở mạng 99 rồi để nhân vật Luck cao kết liễu, và sửa độ bền trước khi về 0 bằng '
								})}
								{@render hoverItemChip(170, "Smith's Hammer")}
								{loc({ en: ' or ', ja: ' や ', vi: ' hoặc ' })}
								{@render hoverItemChip(116, '*Hammerne')}
								{loc({ en: '.', ja: ' で修理してください。', vi: '.' })}
							</li>
						</ul>
					</div>

					<!-- Practical Prep Tips Grid -->
					<div class="grid grid-cols-1 gap-3 md:grid-cols-2">
						<div class="rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs leading-relaxed text-trs-ink">
							<div class="mb-1 flex items-center gap-1.5 font-bold text-trs-heading">
								<Hammer class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
								{loc({ en: 'Equip Light, Accurate Weapons', ja: '軽くて命中の高い武器でW.P.を抑える', vi: 'Dùng Vũ Khí Nhẹ & Chính Xác Cao' })}
							</div>
							{loc({
								en: 'Heavy high-Mt weapons raise your W.P. (spawning stronger enemies) while lowering Attack Speed. Starred Iron Swords/Lances or accurate weapons win faster and suffer fewer enemy double-attacks.',
								ja: '重く高威力の武器は自軍W.P.を上げて強敵を呼び込むうえ攻速も下がります。鉄系武器や軽量武器なら安全な相手を引きやすく、追撃も取りやすくなります。',
								vi: 'Vũ khí nặng sát thương lớn làm tăng W.P. (gọi địch mạnh hơn) và giảm Tốc độ đánh. Kiếm/Thương Sắt đã lên ★ hoặc vũ khí nhẹ giúp gặp kèo dễ và dễ đánh đôi.'
							})}
						</div>
						<div class="rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs leading-relaxed text-trs-ink">
							<div class="mb-1 flex items-center gap-1.5 font-bold text-trs-heading">
								<Award class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
								{loc({ en: 'Stack Arena Fighter, Elite & Steal', ja: '「闘技の戦士」「エリート」「盗む」の活用', vi: 'Kết Hợp Kỹ Năng Đấu Sĩ, Tinh Anh & Ăn Trộm' })}
							</div>
							<span>
								{loc({ en: 'Learn ', ja: '', vi: 'Học ' })}
								<SkillBadge skillId={42} skill={skillMap.get(42) ?? null} compact={true} />
								{loc({
									en: ' (+20% Hit/Avoid; free on Maps 7 & 34, or 7,000G at Brahd) and pair with ',
									ja: '（第7・34章で無料、またはブラード7,000G）で命中・回避を底上げし、',
									vi: ' (miễn phí ở Màn 7 & 34, hoặc 7.000G tại Brahd), kẹp thêm '
								})}
								<SkillBadge skillId={22} skill={skillMap.get(22) ?? null} compact={true} />
								{loc({ en: ' for double EXP, or bring ', ja: ' で経験値2倍。', vi: ' để nhân đôi EXP, hoặc dùng ' })}
								<SkillBadge skillId={11} skill={skillMap.get(11) ?? null} compact={true} />
								{loc({ en: ' + ', ja: ' ＋ ', vi: ' + ' })}
								{@render hoverItemChip(17, "Thief's Dagger")}
								{loc({
									en: ' to steal rare weapons from Arena foes.',
									ja: ' で敵のレア武器を盗むことも可能です。',
									vi: ' để cướp vũ khí hiếm ngay trong đấu trường.'
								})}
							</span>
						</div>
					</div>
				</section>
			</div>

		{:else if activeTab === 'morse'}
			<div class="space-y-6">
				<!-- Plain-Language Overview Cards -->
				<section id="morse-overview" class="scroll-mt-24 grid grid-cols-1 gap-4 lg:grid-cols-2">
					<div class="trs-card space-y-2 p-5">
						<div class="flex items-center gap-2">
							<TowerControl class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-base font-bold text-trs-heading">
								{t('secrets.morseGuideTitle')}
							</h2>
						</div>
						<p class="text-sm leading-relaxed text-trs-ink">{t('secrets.morseGuideBody')}</p>
						<p class="text-sm leading-relaxed font-bold text-trs-heading">
							{loc({
								en: 'Note: Only Holmes’s army can enter Morse Tower (Runan’s army cannot access Morse Tower or free World Map skirmishes).',
								ja: '注意：モースの塔に入れるのはホームズ隊のみです（リュナン隊はモースの塔やワールドマップ遭遇戦には進入できません）。',
								vi: 'Lưu ý: Chỉ duy nhất đội quân của Holmes mới có thể tiến vào Tháp Morse (đội Runan không thể vào Tháp Morse hay các trận giao tranh tự do trên bản đồ thế giới).'
							})}
						</p>
					</div>
					<div class="trs-card space-y-2 p-5">
						<div class="flex items-center gap-2">
							<Compass class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-base font-bold text-trs-heading">
								{t('secrets.skirmishGuideTitle')}
							</h2>
						</div>
						<p class="text-sm leading-relaxed text-trs-ink">{t('secrets.skirmishGuideBody')}</p>
					</div>
				</section>

				<!-- Morse Tower 1F-6F Floor Cards -->
				<section id="morse-floors" class="trs-scroll-frame scroll-mt-24 p-5">
					<div class="mb-4 flex items-center justify-between border-b border-trs-border pb-3">
						<div class="flex items-center gap-2">
							<Compass class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Morse Tower 1F–6F & Revival Shrine (BM120–BM125)',
									ja: 'モースの塔 1F〜6F ＆ 蘇生の神殿 (BM120–BM125)',
									vi: 'Tháp Morse 1F–6F & Đền Hồi Sinh (BM120–BM125)'
								})}
							</h2>
						</div>
					</div>
					<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
						{#each morseFloors as fl (fl.mapId)}
							<a
								href="{base}/maps/?id={fl.mapId}"
								class="group overflow-hidden rounded-xl border border-trs-border bg-trs-surface transition hover:-translate-y-0.5 hover:border-trs-gold"
							>
								<div class="bg-[#dfd3ae]">
									<img
										src={assetUrl(`maps/${fl.mapId}.webp`)}
										alt="Morse Tower {fl.floor}"
										loading="lazy"
										class="pixelated aspect-4/3 w-full object-contain"
									/>
								</div>
								<div class="flex items-center justify-between gap-2 p-3">
									<div>
										<div class="font-display text-sm font-bold text-trs-heading">
											{loc({
												en: `Morse Tower ${fl.floor}`,
												ja: `モースの塔 ${fl.floor}`,
												vi: `Tháp Morse ${fl.floor}`
											})}
										</div>
										<div class="text-xs text-trs-muted">{loc(fl.note)}</div>
									</div>
									<span class="rounded border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading">
										{fl.mapId}
									</span>
								</div>
							</a>
						{/each}
					</div>
				</section>

				<!-- Localized World Map / Skirmishes / Morse Notes -->
				<div id="others-tricks" class="scroll-mt-24 grid grid-cols-1 gap-5 lg:grid-cols-2">
					<!-- World Map Travel & Skirmishes -->
					<section id="morse-skirmishes" class="trs-card scroll-mt-24 space-y-3 p-5">
						<h3 class="border-b border-trs-border pb-2 font-display text-base font-bold text-trs-heading">
							{loc({
								en: 'World Map Travel & Skirmishes (Chapters 1–10 vs. 11+)',
								ja: '大陸マップ移動＆遭遇戦（1〜10章 vs 11章以降）',
								vi: 'Di chuyển Bản đồ Thế giới & Tái chiến (Chương 1–10 vs. 11+)'
							})}
						</h3>
						<ul class="space-y-2 text-xs leading-relaxed text-trs-ink">
							<li>
								<strong>{loc({ en: 'Chapters 1–10:', ja: '第1〜10章:', vi: 'Chương 1–10:' })}</strong>
								{loc({
									en: 'Strictly linear progression along Runan’s route, punctuated only by scripted palace/harbor stops (Welt Palace after Map 1, Port Torus between Maps 8 and 9).',
									ja: 'リュナン軍のみの一本道進行。第1章後のウェルト王宮や第8〜9章間のトルス港など定型拠点のみ立ち寄ります。',
									vi: 'Hành trình tuyến tính theo đội Runan, chỉ dừng tại các trạm cốt truyện (Hoàng cung Welt sau Chương 1, Cảng Torus giữa Chương 8–9).'
								})}
							</li>
							<li>
								<strong>{loc({ en: 'Chapter 11+:', ja: '第11章以降:', vi: 'Chương 11+:' })}</strong>
								{loc({
									en: 'Holmes unlocks free World Map backtracking between Isla, Brahd, Taurus Coast, and monster caves, enabling repeatable training skirmishes and forge/skill shop visits.',
									ja: '第1編成以降、ホームズ隊はイスラ島・ブラード・トーラス海岸・各地の洞窟を自由に行き来でき、遭遇戦での経験値稼ぎや鍛冶・スキル習得が可能です。',
									vi: 'Từ Chia quân 1 trở đi, quân Holmes được tự do quay lại các thị trấn, đánh quái tái chiến ở đầm lầy/hang động để luyện cấp, rèn đồ và mua kỹ năng.'
								})}
							</li>
						</ul>
					</section>

					<!-- Holmes's Skirmishes & Caves -->
					<section class="trs-card space-y-3 p-5">
						<h3 class="border-b border-trs-border pb-2 font-display text-base font-bold text-trs-heading">
							{loc({
								en: 'Holmes’s Repeatable Skirmishes & Treasure Caves',
								ja: 'ホームズ隊の主な遭遇戦スポット・洞窟',
								vi: 'Các bãi Tái chiến & Hang kho báu của Holmes'
							})}
						</h3>
						<ul class="space-y-2 text-xs leading-relaxed text-trs-ink">
							<li>
								<strong>{loc({ en: 'Taurus Coast & Plains:', ja: 'トーラス海岸・草原:', vi: 'Bờ biển & Thảo nguyên Taurus:' })}</strong>
								{loc({
									en: 'Roaming Taurus bandits and mercenaries carrying Gold Bags and early weapons.',
									ja: '金貨の袋や序盤武器を落とす山賊・傭兵との遭遇戦スポット。',
									vi: 'Lũ cướp và lính đánh thuê mang Túi vàng cùng vũ khí cơ bản.'
								})}
							</li>
							<li>
								<strong>{loc({ en: 'Isla Swamp & Ruined Shrine:', ja: 'イスラ沼地・廃神殿:', vi: 'Đầm lầy Isla & Phế tích:' })}</strong>
								{loc({
									en: 'Repeatable Zombies, Grey Mummies, Skeletons, Harpies, and Gargoyles — the classic EXP and class-training farm on Holmes’s route.',
									ja: 'ゾンビ・マミー・スケルトン・ガーゴイルが繰り返し出現する定番のレベル上げ聖地。',
									vi: 'Bãi luyện cấp kinh điển với Zombie, Xác ướp, Bộ xương, Harpy và Gargoyle.'
								})}
							</li>
							<li>
								<strong>{loc({ en: 'Granite, Mermel & Erial Caves:', ja: 'グラニット／メルメル／エリアール洞窟:', vi: 'Hang Granite, Mermel & Erial:' })}</strong>
								<span class="mr-1">
									{loc({
										en: 'High-level Savages, Dragon Zombies, Arch Ogres, Witches, and Dark Mages; treasure caves contain',
										ja: '上級魔物が出現し、お宝部屋では重要装備を入手可能：',
										vi: 'Quái vật cấp cao (Dragon Zombie, Arch Ogre, Dark Mage); hang kho báu chứa:'
									})}
								</span>
								<span class="inline-flex flex-wrap items-center gap-1.5 align-middle">
									{@render itemChip(155, '*Goddess Shield')}
									{@render itemChip(115, '*Save')}
								</span>
							</li>
							<li>
								<strong>{loc({ en: 'Ligria Bridge & Desert Oasis:', ja: 'リグリア跳ね橋・砂漠のオアシス:', vi: 'Cầu Ligria & Ốc đảo Sa mạc:' })}</strong>
								<span class="mr-1">
									{loc({
										en: 'Optional late-route stops; clearing Desert Oasis unlocks chests with',
										ja: '終盤の寄り道スポット。オアシス制圧で貴重な聖書などを入手：',
										vi: 'Các điểm phụ cuối tuyến; quét sạch Ốc đảo Sa mạc mở rương chứa:'
									})}
								</span>
								<span class="inline-flex flex-wrap items-center gap-1.5 align-middle">
									{@render itemChip(157, '*Reeve Codex')}
								</span>
							</li>
						</ul>
					</section>

					<!-- Morse Tower 1F-6F Mechanics -->
					<section id="morse-mechanics" class="trs-scroll-frame scroll-mt-24 space-y-3 p-5 lg:col-span-2">
						<h3 class="border-b border-trs-border pb-2 font-display text-base font-bold text-trs-heading">
							{loc({
								en: 'Morse Tower 1F–5F Chest Rules & 6F Revival Shrine',
								ja: 'モースの塔 1F〜5Fの仕様 ＆ 6F蘇生の神殿ガイド',
								vi: 'Quy tắc Rương 1F–5F Tháp Morse & Đền Hồi Sinh Tầng 6'
							})}
						</h3>
						<ul class="grid grid-cols-1 gap-3 text-xs leading-relaxed text-trs-ink md:grid-cols-2">
							<li class="rounded-lg border border-trs-border bg-trs-surface p-3">
								<strong class="text-trs-heading">{loc({ en: 'Unlock & Floor Progression:', ja: '解放時期と進み方:', vi: 'Thời điểm mở & Cách leo tháp:' })}</strong>
								<p class="mt-1">
									{loc({
										en: 'Unlocks on Holmes’s route after Map 30. Clearing each floor opens the exit stairs to advance upward or retreat to the World Map.',
										ja: '第30章クリア後にホームズ軍で解放。各階の敵を全滅させると階段が開き、次階層または大陸マップへの帰還を選べます。',
										vi: 'Mở khóa bên nhánh Holmes sau Chương 30. Tiêu diệt hết địch mỗi tầng sẽ mở cầu thang lên tầng tiếp theo hoặc rút về Bản đồ Thế giới.'
									})}
								</p>
							</li>
							<li class="rounded-lg border border-trs-border bg-trs-surface p-3">
								<strong class="text-trs-heading">{loc({ en: 'Chest RNG & 10-Climb Limit:', ja: '宝箱のランダム抽選＆10回上限:', vi: 'Cơ chế Rương ngẫu nhiên & Giới hạn 10 lần:' })}</strong>
								<p class="mt-1">
									{loc({
										en: 'Chests on 1F–5F roll random rare drops (stat boosters, elemental shields, Occult Books, Dragon Flutes, and rare Swift Potion on 5F). Save on the World Map before entering; chests stop refilling after 10 climbs.',
										ja: '1F〜5Fの宝箱は入塔時に中身（各種ドーピング薬・5FのMOVプラス等）が抽選されます。入る前にセーブ必須。また攻略10回目以降は中身が補充されなくなります。',
										vi: 'Rương 1F–5F quay thưởng ngẫu nhiên đồ hiếm (thuốc chỉ số, khiên nguyên tố, Swift Potion / MOV+ ở 5F). Hãy Save ngoài bản đồ trước khi vào; sau 10 lần leo rương sẽ ngừng làm mới.'
									})}
								</p>
								<div class="mt-1.5 flex flex-wrap gap-1.5">
									{@render itemChip(154, 'Swift Potion')}
								</div>
							</li>
							<li class="rounded-lg border border-trs-border bg-trs-surface p-3">
								<strong class="text-trs-heading">{loc({ en: '1F–5F Hazards & Thief Warning:', ja: '1F〜5Fの危険エネミー＆盗賊注意:', vi: 'Mối nguy 1F–5F & Cảnh báo Đạo tặc:' })}</strong>
								<p class="mt-1">
									{loc({
										en: 'Watch for Thieves wielding Thief’s Dagger stealing valuables on 1F–3F/5F, Lv 30 Arch Ogres on 4F, and Lv 30 Priests casting Bolganone on 5F. Talk to Krisheena (#87) on 5F if she took *Dakruon earlier.',
										ja: '1F〜3F・5Fの「シーフソード」持ちによる盗難と、5Fの「ボルガノン」持ち高レベル司祭に警戒。もしクリシーヌが☆ダクリュオンを持って離脱していた場合、5Fでシゲン／ホームズで話しかけて回収できます。',
										vi: 'Cẩn thận trộm cầm Thief’s Dagger giật đồ quý ở 1F–3F/5F và tu sĩ Lv 30 dùng Bolganone ở 5F. Nếu Krishna từng mang *Dakruon bỏ đi, hãy nói chuyện với cô ở 5F bằng Shigen hoặc Holmes để lấy lại.'
									})}
								</p>
								<div class="mt-1.5 flex flex-wrap gap-1.5">
									{@render itemChip(17, "Thief's Dagger")}
									{@render itemChip(82, 'Bolganone')}
									{@render itemChip(171, '*Dakruon')}
								</div>
							</li>
							<li class="rounded-lg border border-trs-border bg-trs-surface p-3">
								<strong class="text-trs-heading">{loc({ en: '6F Revival Shrine (Altar) & Fixed Chests:', ja: '6F 蘇生の神殿＆固定宝箱:', vi: 'Tầng 6: Đền Hồi Sinh & Hai rương cố định:' })}</strong>
								<p class="mt-1">
									{loc({
										en: 'Bring *Dakruon to revive up to 3 fallen allies (also transfers dead Runan-route allies to Holmes if done before Split 3). Two fixed chests contain *Goddess Shield and *Canticle.',
										ja: '「☆ダクリュオン」を持ち込むと死亡した仲間を最大3人まで蘇生可能。奥の固定宝箱2つから「☆めがみのたて」と「☆プレリュード」を確定入手できます。',
										vi: 'Mang *Dakruon lên bàn thờ tầng 6 để hồi sinh tối đa 3 đồng minh đã tử trận. Hai rương cố định chắc chắn cho *Goddess Shield và sách phép *Canticle.'
									})}
								</p>
								<div class="mt-1.5 flex flex-wrap gap-1.5">
									{@render itemChip(171, '*Dakruon')}
									{@render itemChip(155, '*Goddess Shield')}
									{@render itemChip(98, '*Canticle')}
								</div>
							</li>
						</ul>
					</section>
				</div>
			</div>

		{:else}
			<!-- Tab: Others (Researched Secrets, Tricks, Glitches & Community Credits) -->
			<div class="space-y-6">
				<div class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-trs-border bg-trs-surface-alt/80 px-4 py-2.5 text-xs text-trs-muted">
					<span class="flex items-center gap-2 font-semibold text-trs-heading">
						<Sparkles class="size-4 text-trs-gold-strong" aria-hidden="true" />
						<span>
							{loc({
								en: 'Community-discovered combat tricks, glitches, and hidden mechanics — click any portrait or item badge for full details.',
								ja: 'コミュニティで発見された隠し仕様・裏技・小ネタ集。顔アイコンやアイテムバッジをクリックして詳細を確認できます。',
								vi: 'Tổng hợp tuyệt chiêu ẩn, lỗi kinh điển và mẹo chơi được cộng đồng khám phá — nhấn vào chân dung hoặc vật phẩm để xem chi tiết.'
							})}
						</span>
					</span>
				</div>

				<div id="others-tricks" class="scroll-mt-24 grid grid-cols-1 gap-5 lg:grid-cols-2">
					{#each otherSecrets as sec (sec.id)}
						<article class="trs-scroll-frame flex flex-col justify-between space-y-3 p-5">
							<div class="space-y-3">
								<div class="flex flex-wrap items-center justify-between gap-2">
									<span
										class="rounded-full border px-2.5 py-0.5 text-[11px] font-bold {sec.category === 'glitch'
											? 'border-[#9e2a2b]/35 bg-[#fdf2f0] text-[#9e2a2b]'
											: sec.category === 'combat'
												? 'border-[#1d754e]/35 bg-[#eff8f3] text-[#1d754e]'
												: sec.category === 'unlock'
													? 'border-[#26497a]/35 bg-[#f0f5fc] text-[#26497a]'
													: 'border-[#8f7a3e] bg-[#c89a3c]/20 text-trs-heading'}"
									>
										{loc(sec.badge)}
									</span>
									<div class="flex flex-wrap items-center gap-1.5">
										{#each sec.credits as cr (cr.url + '-' + cr.name)}
											<a
												href={cr.url}
												target="_blank"
												rel="noopener noreferrer"
												class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[10px] font-semibold text-trs-muted hover:border-trs-gold hover:text-trs-heading"
											>
												<span>{cr.name}</span>
												<ExternalLink class="size-3" aria-hidden="true" />
											</a>
										{/each}
									</div>
								</div>

								<h2 class="font-display text-lg font-bold text-trs-heading">
									{loc(sec.title)}
								</h2>

								<p class="text-xs leading-relaxed text-trs-ink">
									{loc(sec.summary)}
								</p>

								<!-- Character Portraits & Related Items -->
								<div class="flex flex-wrap items-center gap-1.5 rounded-lg border border-trs-border/70 bg-trs-surface-alt/60 p-2.5">
									{#each sec.charIds as cid (`sec-${sec.id}-c-${cid}`)}
										{@render charChip(cid, `#${cid}`)}
									{/each}
									{#if sec.itemIds && sec.itemIds.length > 0}
										{#each sec.itemIds as iid (`sec-${sec.id}-i-${iid}`)}
											{@render itemChip(iid, `#${iid}`)}
										{/each}
									{/if}
								</div>

								<!-- Step-by-step Instructions -->
								<ol class="list-decimal space-y-1.5 pl-4 text-xs leading-relaxed text-trs-ink">
									{#each sec.steps as step, sidx (`${sec.id}-s-${sidx}`)}
										<li>{loc(step)}</li>
									{/each}
								</ol>

								{#if sec.warning}
									<div class="flex items-start gap-2 rounded-lg border border-[#9e2a2b]/35 bg-[#fdf2f0] px-3 py-2 text-xs text-[#7b1e1f]">
										<AlertTriangle class="mt-0.5 size-4 shrink-0 text-[#9e2a2b]" aria-hidden="true" />
										<span>{loc(sec.warning)}</span>
									</div>
								{/if}
							</div>
						</article>
					{/each}
				</div>

				<!-- Community Sources & Credits Footer Card -->
				<section id="others-credits" class="trs-card scroll-mt-24 space-y-3 p-5">
					<div class="flex items-center gap-2 border-b border-trs-border pb-2.5">
						<BookOpen class="size-4 text-trs-gold-strong" aria-hidden="true" />
						<h2 class="font-display text-base font-bold text-trs-heading">
							{loc({
								en: 'Community Sources & Credits',
								ja: '情報元・コミュニティクレジット',
								vi: 'Nguồn tham khảo & Ghi công Cộng đồng'
							})}
						</h2>
					</div>
					<div class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-4">
						{#each communitySources as src (src.url)}
							<a
								href={src.url}
								target="_blank"
								rel="noopener noreferrer"
								class="flex flex-col justify-between gap-2 rounded-xl border border-trs-border bg-trs-surface p-3.5 transition hover:border-trs-gold hover:bg-trs-surface-alt"
							>
								<div>
									<div class="flex items-start justify-between gap-2 font-display text-xs font-bold text-trs-heading">
										<span>{src.name}</span>
										<ExternalLink class="size-3.5 shrink-0 text-trs-gold-strong" aria-hidden="true" />
									</div>
									<p class="mt-1 text-[11px] leading-relaxed text-trs-muted">{loc(src.note)}</p>
								</div>
								<span class="truncate font-mono text-[10px] text-[#6e440c] underline">{src.url}</span>
							</a>
						{/each}
					</div>
				</section>
			</div>
		{/if}
	{/if}
</div>

<!-- PS1 Character Status Sheet Modal -->
{#if inspectedChar}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-3 backdrop-blur-xs sm:p-6"
		role="dialog"
		aria-modal="true"
		aria-label={loc(inspectedChar.name)}
	>
		<button
			type="button"
			onclick={() => (inspectedChar = null)}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>
		<div class="relative z-10 max-h-[92vh] w-full max-w-5xl overflow-x-hidden overflow-y-auto overscroll-contain">
			<CharacterStatusSheet
				character={inspectedChar}
				classesById={classMap}
				itemsById={itemMap}
				skillsById={skillMap}
				charactersById={charMap}
				{relationships}
				onSelectCharacter={(cid) => {
					const next = charMap.get(cid);
					if (next) inspectedChar = next;
				}}
				onClose={() => (inspectedChar = null)}
			/>
		</div>
	</div>
{/if}

<!-- In-Place Dialogue Modal -->
{#if dialogueModalState}
	<DialogueModal
		fileId={dialogueModalState.fileId}
		highlightRecordId={dialogueModalState.highlightRecordId ?? null}
		highlightRecordIds={dialogueModalState.highlightRecordIds ?? null}
		singleSceneOnly={dialogueModalState.highlightRecordIds != null}
		title={dialogueModalState.title}
		onClose={() => (dialogueModalState = null)}
	/>
{/if}

<ItemHoverCard item={hoveredItem} left={hoverPos.left} top={hoverPos.top} charactersById={charMap} skillsById={skillMap} />
