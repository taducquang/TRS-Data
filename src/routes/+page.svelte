<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ArrowRight,
		BookOpen,
		Compass,
		Database,
		Film,
		Globe,
		HeartHandshake,
		KeyRound,
		Map as MapIcon,
		MessageSquareText,
		Scale,
		ShieldAlert,
		Sparkles,
		Swords,
		Users
	} from 'lucide-svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import type {
		Character,
		DialogueIndexEntry,
		LocalizedText,
		MapIndexEntry,
		RelationshipsData,
		UnusedReportData,
		WalkthroughData
	} from '$lib/types';

	interface FlowNode {
		id: string;
		anchor: string;
		army: 'presplit' | 'split' | 'runan' | 'holmes' | 'merged';
		stage: LocalizedText;
		subtitle: LocalizedText;
		maps: string;
		highlights: LocalizedText;
	}

	const flowNodes: FlowNode[] = [
		{
			id: 'pre-1',
			anchor: 'map-1-bm01-arrival-at-wellt',
			army: 'presplit',
			stage: { en: 'Prologue & Map 1', ja: '序章・第1章', vi: 'Mở đầu & Chương 1' },
			subtitle: { en: 'Arrival at Welt', ja: 'ウェルトへ', vi: 'Đặt chân tới Welt' },
			maps: 'BM00 → BM01',
			highlights: {
				en: 'Unified vanguard escapes Granada to Welt. Runan, Kreiss, Arkis, Garo, Sasha, and Kate form the initial party.',
				ja: 'グラナダ陥落後、ウェルトへ逃れたリュナン軍の初陣。リュナン、クライス、アーキス、ガロ、サーシャ、ケイトが参戦。',
				vi: 'Đội tiên phong rút khỏi Granada tới Welt. Runan, Kreiss, Arkis, Garo, Sasha và Kate gia nhập đội hình đầu tiên.'
			}
		},
		{
			id: 'pick-1',
			anchor: 'interlude-wellt-palace-first-pick-post-map-1-pre-map-2',
			army: 'split',
			stage: { en: 'Welt 1st Pick', ja: 'ウェルト第1選択', vi: 'Chọn tướng lần 1' },
			subtitle: { en: '1 of 4 Recruits', ja: '4人から1人選択', vi: 'Chọn 1 trong 4' },
			maps: 'First Pick',
			highlights: {
				en: 'Choose 1: Narron (Elite meta), Lee (unlocks Defense Staff for Plum), Ezekiel (required for Letena), or Luca.',
				ja: 'ナロン（エリート）、リー（プラムの守りの杖）、エゼキエル（レティーナ必須）、ルカから1名を選択。',
				vi: 'Chọn 1: Narron (Elite), Lee (mở Trượng Phòng Thủ cho Plum), Ezekiel (bắt buộc cho Letena) hoặc Luca.'
			}
		},
		{
			id: 'pre-2-8',
			anchor: 'map-2-bm02-subduing-the-bandits',
			army: 'presplit',
			stage: { en: 'Maps 2–8', ja: '第2章〜第8章', vi: 'Chương 2–8' },
			subtitle: { en: 'Unified Army', ja: '本隊統一編', vi: 'Quân đoàn thống nhất' },
			maps: 'BM02 → BM08',
			highlights: {
				en: "Plum + Lan's Mirror (M2), Raquel & Vega (M4), Zieg & Maruj (M5), Mel + Pegasus Flute (M6), Tom & Roger (M7), Katri/Xeno/Juni (M8).",
				ja: 'プラム（2章）、ラケル＆ベガ（4章）、ジーク＆マルジュ（5章）、メル（6章）、トマス＆ロジャー（7章）、カトリ達（8章）が加入。',
				vi: 'Plum + Gương Lan (C2), Raquel & Vega (C4), Zieg & Maruj (C5), Mel (C6), Tom & Roger (C7), Katri/Xeno/Juni (C8).'
			}
		},
		{
			id: 'split-1',
			anchor: 'interlude-port-torus-first-party-split-post-map-8-pre-map-9',
			army: 'split',
			stage: { en: '1st Party Split', ja: '第1回部隊編成', vi: 'Chia quân lần 1' },
			subtitle: { en: 'Port Torus', ja: '港町トーラス', vi: 'Cảng Torus' },
			maps: 'Post-Map 8',
			highlights: {
				en: 'Send Raffin to Runan (Map 10 Dragon Knight promo) and both Kreiss + Arkis to Holmes (Verje visits for Letena).',
				ja: 'ラフィンはリュナン隊（10章でドラゴンナイト昇格）、クライスとアーキスはホームズ隊（ヴェルジェ訪問）へ編成。',
				vi: 'Đưa Raffin theo Runan (thăng cấp Dragon Knight ở C10) và Kreiss + Arkis theo Holmes (thăm Verje cho chuỗi Letena).'
			}
		},
		{
			id: 'runan-9-10',
			anchor: 'map-9-bm90-not-bm09-two-paths',
			army: 'runan',
			stage: { en: 'Maps 9–10', ja: '第9章〜第10章', vi: 'Chương 9–10' },
			subtitle: { en: 'Runan Route', ja: 'リュナン隊', vi: 'Tuyến Runan' },
			maps: 'BM90 → BM10',
			highlights: {
				en: 'True Map 9 is BM90 (not BM09): recruit Narcus & grab Guild Key on sand; Map 10 spares Sharon/Mintz/Billford & promotes Raffin.',
				ja: '真の第9章はBM90（ナルサス加入・砂地のギルドの鍵）。第10章ではシャロン・ミンツ・ビルフォード仲間化＆ラフィン昇格。',
				vi: 'Bản đồ thật Chương 9 là BM90 (Narcus & Chìa khóa Hội); Chương 10 thu phục Sharon/Mintz/Billford và thăng cấp Raffin.'
			}
		},
		{
			id: 'holmes-11-16',
			anchor: 'map-11-the-mage-of-leda-taurus-caves',
			army: 'holmes',
			stage: { en: 'Maps 11–16 + WM1', ja: '第11章〜第16章', vi: 'Chương 11–16' },
			subtitle: { en: 'Holmes & Brahd', ja: 'ホームズ隊・ブラード', vi: 'Holmes & Brahd' },
			maps: 'BM61 → BM69',
			highlights: {
				en: 'Free World Map skirmishes unlock! Samson/Alicia (M11), Attrom (M12), Krishna/Maerchen (M13), Plum Dancer rescue (M14), Brahd Forge (M15).',
				ja: 'フリーマップ遭遇戦が解禁。サムソン/アリシア(11章)、アトロム(12章)、クリシーヌ(13章)、プラム踊り子化(14章)、ブラード鍛冶(15章)。',
				vi: 'Mở khóa giao chiến tự do! Samson/Alicia (C11), Attrom (C12), Krishna (C13), giải cứu Plum thành Dancer (C14), Lò rèn Brahd (C15).'
			}
		},
		{
			id: 'runan-17-19',
			anchor: 'map-17-warriors-of-the-plains-selba-plains',
			army: 'runan',
			stage: { en: 'Maps 17–19', ja: '第17章〜第19章', vi: 'Chương 17–19' },
			subtitle: { en: 'Selba & Black Forest', ja: 'セルバ平原・黒の森', vi: 'Selba & Hắc Lâm' },
			maps: 'BM11 → BM92',
			highlights: {
				en: 'Recruit Rennie (M17), defeat General Barbarossa in Black Forest (M18, BM12), and rescue King Lofal (M19, BM92).',
				ja: 'レニー加入（17章）、黒の森のバルバロッサ戦（18章 BM12）、ロファール王救出（19章 BM92）。',
				vi: 'Thu phục Rennie (C17), hạ tướng Barbarossa tại Hắc Lâm (C18, BM12), giải cứu Vua Lofal (C19, BM92).'
			}
		},
		{
			id: 'holmes-20-23',
			anchor: 'map-20-frontier-battle',
			army: 'holmes',
			stage: { en: 'Maps 20–23', ja: '第20章〜第23章', vi: 'Chương 20–23' },
			subtitle: { en: 'Reunion Frontier', ja: '国境戦〜ブラード再訪', vi: 'Biên giới & Brahd' },
			maps: 'BM25 → BM103',
			highlights: {
				en: 'Frontier Battle (M20), Kranion & Dakruon (M21), Lionheart & Zachariah at Brahd (M22), and Rishel at Temple of Mars (M23).',
				ja: '国境防衛（20章）、ダクリュオン入手（21章）、ライオンハート＆ザカリア加入（22章）、リシュエル救出（23章）。',
				vi: 'Trận Biên giới (C20), lấy Dakruon (C21), Lionheart & Zachariah tại Brahd (C22), giải cứu Rishel ở Thần điện Mars (C23).'
			}
		},
		{
			id: 'split-2',
			anchor: 'second-route-split-after-map-23-clear',
			army: 'split',
			stage: { en: '2nd Party Split', ja: '第2回部隊編成', vi: 'Chia quân lần 2' },
			subtitle: { en: 'Brahd Reunion', ja: 'ブラード合流', vi: 'Hội quân Brahd' },
			maps: 'Post-Map 23',
			highlights: {
				en: 'Assign Kreiss to Runan (Map 25 Letena) and Arkis to Runan if taking 26B for Lina. Keep Attrom, Shigen, Juni, Julia with Holmes.',
				ja: 'クライスはリュナン隊（25章レティーナ）、26Bへ行くならアーキスもリュナン隊へ。アトロムやシゲンはホームズ隊。',
				vi: 'Chuyển Kreiss sang Runan (Letena ở C25) và Arkis nếu đi 26B lấy Lina. Giữ Attrom, Shigen, Juni, Julia ở đội Holmes.'
			}
		},
		{
			id: 'runan-24-26',
			anchor: 'map-24-the-river-of-leeve-leeve-river',
			army: 'runan',
			stage: { en: 'Maps 24–26A/B', ja: '第24章〜第26章A/B', vi: 'Chương 24–26A/B' },
			subtitle: { en: 'Desert & Branch', ja: '砂漠・南北分岐', vi: 'Sa mạc & Phân nhánh' },
			maps: 'BM13, BM28, BM16/19',
			highlights: {
				en: 'Unearth all 10 buried treasures & Letena in Map 25 (BM28). North seize → 26A (Secret Shop); South seize → 26B (MOV Plus, Lina). Runan promotes to Lord.',
				ja: '25章砂漠で埋蔵品10種＆レティーナ加入。北制圧で26A（秘密の店）、南制圧で26B（移動+1・リナ）。クリア後リュナン昇格。',
				vi: 'Đào đủ 10 kho báu sa mạc & thu Letena ở C25. Chiếm Bắc → 26A (Shop bí mật); chiếm Nam → 26B (MOV Plus, Lina). Runan thăng Lord.'
			}
		},
		{
			id: 'holmes-27-30',
			anchor: 'map-27-the-lion-of-the-sea',
			army: 'holmes',
			stage: { en: 'Maps 27–30 + Morse', ja: '第27章〜30章・モースの塔', vi: 'C27–30 & Tháp Morse' },
			subtitle: { en: 'Granada & Tower', ja: 'グラナダ海戦・蘇生の神殿', vi: 'Hải chiến & Tháp hồi sinh' },
			maps: 'BM112 → BM76 + BM120..125',
			highlights: {
				en: 'Liberate Granada, acquire Warp Staff (Renee, M29), Holmes promotes to Hide Hunter, Yoda joins (M30), and clear Morse Tower 1F–6F Revival Shrine.',
				ja: 'グラナダ奪還、ワープの杖入手＆ホームズ昇格（29章）、ヨーダ加入（30章）、モースの塔1F〜6Fで最大3人蘇生可能。',
				vi: 'Giải phóng Granada, nhận Trượng Warp (C29) & Holmes thăng cấp, Yoda gia nhập (C30), chinh phục Tháp Morse 1F–6F.'
			}
		},
		{
			id: 'split-3',
			anchor: 'third-final-route-split-after-map-30-before-map-31-at-lazeria',
			army: 'split',
			stage: { en: '3rd Split (Final)', ja: '第3回編成（最終）', vi: 'Chia quân lần 3 (Cuối)' },
			subtitle: { en: 'Point of No Return', ja: '最終決戦までの固定編成', vi: 'Không thể hoàn tác' },
			maps: 'Post-Map 30',
			highlights: {
				en: 'Locked until Map 40! Pair Sasha + Kate in the same army, send Mintz to Runan (Map 34 Hagar), and keep Ezekiel alive to prevent desertion.',
				ja: '最終章まで変更不可！サーシャ＆ケイトは同隊、ミンツはリュナン隊(34章ハガル加入)へ。エゼキエル生存で離脱を阻止。',
				vi: 'Cố định tới Chương 40! Giữ Sasha + Kate cùng đội, đưa Mintz cho Runan (thu Hagar C34), giữ Ezekiel sống để tránh rời đội.'
			}
		},
		{
			id: 'merged-31-40',
			anchor: 'map-31-traitor',
			army: 'merged',
			stage: { en: 'Maps 31–40', ja: '第31章〜最終章', vi: 'Chương 31–40' },
			subtitle: { en: 'Holy Swords & Gerxel', ja: '聖剣集結・ガーゼル決戦', vi: 'Thánh kiếm & Gerxel' },
			maps: 'BM79 → BM27',
			highlights: {
				en: 'Alternating endgame (31–33 Holmes: Sierra & Salia Sword; 34–37 Runan: Ernst, Julius, Reeve Sword; 38–39) culminating in Map 40 Sanctum of Gerxel.',
				ja: '両軍交互に進撃し（シエラ加入、サリア＆リーヴェの聖剣覚醒）、最終章BM27でリュナン・ホームズ・セネト・ティーアの4聖剣が集結。',
				vi: 'Hai cánh quân luân phiên tiến công (Sierra, Thánh kiếm Salia & Reeve) và hội tụ đủ 4 Thánh kiếm tại Thánh địa Gerxel (Chương 40).'
			}
		}
	];

	let wtData = $state<WalkthroughData | null>(null);
	let charsCount = $state(282);
	let playableCount = $state(62);
	let mapsCount = $state(130);
	let supportPairsCount = $state(127);
	let supportRecordsCount = $state(59);
	let dialoguesCount = $state(227);
	let unusedCount = $state(534);
	let unusedGapsCount = $state(12);
	let selectedFlowId = $state('pre-1');

	let selectedFlow = $derived(flowNodes.find((n) => n.id === selectedFlowId) ?? flowNodes[0]);

	onMount(async () => {
		const [wtRes, chRes, mpRes, relRes, dlgRes, unRes] = await Promise.allSettled([
			fetchData<WalkthroughData>('walkthrough.json'),
			fetchData<Character[]>('characters.json'),
			fetchData<MapIndexEntry[]>('maps/index.json'),
			fetchData<RelationshipsData>('relationships.json'),
			fetchData<DialogueIndexEntry[]>('dialogues/index.json'),
			fetchData<UnusedReportData>('unused.json')
		]);
		if (wtRes.status === 'fulfilled') wtData = wtRes.value;
		if (chRes.status === 'fulfilled') {
			charsCount = chRes.value.length;
			playableCount = chRes.value.filter((c) => c.isPlayable).length;
		}
		if (mpRes.status === 'fulfilled') mapsCount = mpRes.value.length;
		if (relRes.status === 'fulfilled') {
			supportPairsCount = relRes.value.edgeCount;
			supportRecordsCount = relRes.value.recordCount;
		}
		if (dlgRes.status === 'fulfilled') dialoguesCount = dlgRes.value.length;
		if (unRes.status === 'fulfilled') {
			unusedCount = unRes.value.items.length;
			unusedGapsCount = unRes.value.idGaps?.length ?? 12;
		}
	});

	function armyBadgeClasses(army: FlowNode['army']): string {
		switch (army) {
			case 'presplit':
				return 'border-amber-700/35 bg-amber-100 text-amber-900';
			case 'split':
				return 'border-purple-700/35 bg-purple-100 text-purple-900';
			case 'runan':
				return 'border-rose-700/35 bg-rose-100 text-rose-900';
			case 'holmes':
				return 'border-sky-700/35 bg-sky-100 text-sky-900';
			case 'merged':
				return 'border-emerald-700/35 bg-emerald-100 text-emerald-900';
		}
	}

	function armyBorderClasses(army: FlowNode['army'], active: boolean): string {
		const ring = active ? 'ring-2 ring-[#c89a3c] shadow-md' : 'hover:border-[#c89a3c]';
		switch (army) {
			case 'presplit':
				return `border-amber-700/40 bg-trs-surface ${ring}`;
			case 'split':
				return `border-purple-700/40 bg-purple-50/75 ${ring}`;
			case 'runan':
				return `border-rose-700/40 bg-rose-50/75 ${ring}`;
			case 'holmes':
				return `border-sky-700/40 bg-sky-50/75 ${ring}`;
			case 'merged':
				return `border-emerald-700/40 bg-emerald-50/75 ${ring}`;
		}
	}

	const modules = [
		{
			href: '/walkthrough',
			icon: BookOpen,
			title: () => t('nav.walkthrough'),
			badge: '40 Maps',
			desc: {
				en: 'Full campaign chronicle with route/act filters, map unit pins, zone highlights, inline item/skill icons, house dialogue popups, and ending slides.',
				ja: '全40章の攻略チャート、マップ上の仲間・ボス位置、範囲ハイライト、アイテム・スキルアイコン、民家会話ポップアップ、EDスライドを網羅。',
				vi: 'Hướng dẫn 40 chương kèm vị trí boss/tướng, tô sáng khu vực, biểu tượng vật phẩm/kỹ năng, hội thoại nhà dân và ảnh kết thúc.'
			}
		},
		{
			href: '/maps',
			icon: MapIcon,
			title: () => t('nav.maps'),
			badge: '130 Maps',
			desc: {
				en: 'Interactive pixel-crisp map inspector with unit spawns, shops & house dialogues, chests, turn events, and terrain grid.',
				ja: '敵味方配置、ショップ・民家会話ポップアップ、宝箱、ターンイベント、地形グリッドを調べるマップビューア。',
				vi: 'Trình xem bản đồ tương tác kèm vị trí quân, cửa hàng & hội thoại nhà dân, rương báu, sự kiện lượt và ô địa hình.'
			}
		},
		{
			href: '/characters',
			icon: Users,
			title: () => t('nav.characters'),
			badge: '282 Chars',
			desc: {
				en: '62 playable heroes plus 220 bosses, Trial units, story NPCs & enemies with transparent BFxxx/EFxxx portraits, PS1 status sheets, growths, lore, and dialogue quotes.',
				ja: '味方62名＋ボス・トライアル・NPC・一般敵220名の透過BFxxx/EFxxx顔グラ、PS1準拠ステータス、成長率、人物伝・名台詞を収録。',
				vi: '62 nhân vật điều khiển cùng 220 boss, nhân vật thử thách, NPC cốt truyện & quân địch kèm chân dung, chỉ số PS1, tiểu sử và trích dẫn.'
			}
		},
		{
			href: '/regions',
			icon: Globe,
			title: () => t('nav.regions'),
			badge: '9 Realms',
			desc: {
				en: 'Interactive continent of Lieberia map with toggleable GM*.webp region overlays, clickable pins, and ROM faction teams.',
				ja: 'リーベリア大陸のワールドマップにGM*.webp地域オーバーレイと勢力・部隊データを重ねて探索。',
				vi: 'Bản đồ lục địa Lieberia với lớp phủ vùng GM*.webp, điểm mốc tương tác và danh mục vương quốc/phe phái.'
			}
		},
		{
			href: '/relationships',
			icon: HeartHandshake,
			title: () => t('nav.relationships'),
			badge: '127 Pairs',
			desc: {
				en: "Directional support graph from SLPS 0xACF84 (59 records, 127 pairs) plus Charisma, Lan's Mirror, and Mug aura ranges.",
				ja: 'SLPS 0xACF84解析の支援テーブル（59枠・127組）とカリスマ・ランの手鏡・すり取るオーラの可視化。',
				vi: 'Mạng lưới hỗ trợ có hướng từ SLPS 0xACF84 (59 bản ghi, 127 cặp) và hào quang Uy Quyền / Gương Lan.'
			}
		},
		{
			href: '/database',
			icon: Database,
			title: () => t('nav.database'),
			badge: 'Compendium',
			desc: {
				en: 'Weapons & items with artwork & icon sheet, 152 classes & caps, 32 skills with formulas & learner reverse-index, 27 terrains, 85 shops.',
				ja: '武器・道具232種、クラス152種、スキル32種（習得者逆引き）、地形27種、ショップ85件の総合データ辞典。',
				vi: 'Kho dữ liệu 232 vũ khí/vật phẩm, 152 lớp nhân vật, 32 kỹ năng, 27 địa hình và 85 cửa hàng.'
			}
		},
		{
			href: '/mechanics',
			icon: Scale,
			title: () => t('nav.mechanics'),
			badge: 'Formulas & Calc',
			desc: {
				en: 'ROM-verified unit stats, critical hit & combat formulas, interactive combat calculator, skill proc rates, and Awareness notes.',
				ja: 'ROM検証済みの能力値・必殺計算式、戦闘シミュレータ、スキル発動率、見切りや特殊キャラ仕様の解説。',
				vi: 'Giải thích chỉ số, công thức chiến đấu & chí mạng, máy tính mô phỏng trận đấu và lưu ý nhân vật đặc biệt.'
			}
		},
		{
			href: '/dialogues',
			icon: MessageSquareText,
			title: () => t('nav.dialogues'),
			badge: '227 Scripts',
			desc: {
				en: 'PS1 left/right speaker-turn script reader across all 227 MB1/MG1 files with localized titles and EN | JP | VN comparison.',
				ja: 'MB1・MG1全227ファイルをタイトル一覧＆左右会話ステージ形式で閲覧し、日・英・越の並列比較にも対応。',
				vi: 'Trình đọc 227 tệp thoại MB1/MG1 đối thoại trái/phải theo lượt kèm tiêu đề và đối chiếu Anh | Nhật | Việt.'
			}
		},
		{
			href: '/animations',
			icon: Film,
			title: () => t('nav.animations'),
			badge: '530 BUxxx',
			desc: {
				en: 'Canvas playback of verified >=90-frame BUxxx battle sprites (M0/M1/M2 scripts), Uxxx map units, and EFxxx expressions.',
				ja: '90フレーム以上の正規BUxxx戦闘アニメ、Uxxxマップユニット、EFxxx表情差分を再生するビューア。',
				vi: 'Trình phát Canvas hoạt ảnh chiến đấu BUxxx (>=90 khung hình), sprite bản đồ Uxxx và biểu cảm EFxxx.'
			}
		},
		{
			href: '/secrets',
			icon: KeyRound,
			title: () => t('nav.secrets'),
			badge: '6 Tabs',
			desc: {
				en: 'Letena vs. Rebecca & Plum chains, Party Splits 1–3, Ocus Treasury & Map 25 buried treasures, Skill Houses, Secret Shops & Arenas, and Morse Tower 1F–6F.',
				ja: 'レティーナ／リベカ分岐、プラム、部隊編成1〜3、オーカス宝物庫＆25章砂漠の財宝、スキル道場、秘密の店・闘技場、モースの塔。',
				vi: 'Chuỗi Letena vs. Rebecca & Plum, Chia quân 1–3, Kho báu Ocus & Sa mạc C25, Nhà học Kỹ năng, Cửa hàng Bí mật & Đấu trường, Tháp Morse 1F–6F.'
			}
		},
		{
			href: '/unused',
			icon: Sparkles,
			title: () => t('nav.unused'),
			badge: '534 Cut/Stub',
			desc: {
				en: 'Rich visual explorer of unused portraits, beta items, cut maps, unreferenced UDATA formations, scripts, and battle VFX.',
				ja: '未使用顔グラ・没アイテム・未採用マップ・未使用部隊編成・スクリプト・VFXのビジュアルカタログ。',
				vi: 'Danh mục trực quan chân dung thử nghiệm, vật phẩm bị cắt, bản đồ ẩn, đội hình UDATA và hiệu ứng VFX.'
			}
		}
	];
</script>

<svelte:head>
	<title>{t('app.title')} — {t('app.subtitle')}</title>
</svelte:head>

<div class="space-y-8">
	<!-- Warm Olive-Gold & Antique Parchment Hero Banner -->
	<section class="trs-scroll-frame relative overflow-hidden">
		<img
			src={assetUrl('backgrounds/ebg/title.webp')}
			alt="TearRing Saga Title Tapestry"
			class="absolute inset-0 h-full w-full object-cover object-center opacity-22"
		/>
		<div
			class="absolute inset-0 bg-gradient-to-r from-[#f6efd9]/95 via-[#eee4c4]/90 to-[#e4d8b4]/78"
		></div>

		<div
			class="relative z-10 flex flex-col gap-6 p-6 sm:p-8 lg:flex-row lg:items-center lg:justify-between lg:p-10"
		>
			<div class="max-w-3xl space-y-4">
				<div class="flex flex-wrap items-center gap-2">
					<span
						class="inline-flex items-center gap-1.5 rounded-full border border-[#8f7a3e] bg-[#e6dcba] px-3 py-1 text-xs font-bold tracking-wider text-[#6e440c] uppercase"
					>
						<Swords class="size-3.5" aria-hidden="true" />
						{t('app.romId')}
					</span>
					<span
						class="inline-flex items-center rounded-full border border-[#b8a567] bg-[#faf5e8] px-2.5 py-1 text-xs font-semibold text-[#2b1e10]"
					>
						{loc({
							en: 'Tri-Lingual: EN • JP • VN',
							ja: '3言語対応: EN • JP • VN',
							vi: 'Đa ngữ: EN • JP • VN'
						})}
						<span class="ml-1.5 rounded bg-[#c89a3c]/30 px-1.5 py-0.5 text-[10px] font-bold uppercase text-[#6e440c]">
							{i18n.lang}
						</span>
					</span>
				</div>

				<div>
					<p class="text-xs font-bold tracking-[0.2em] text-[#8a5710] uppercase">
						{t('home.heroKicker')}
					</p>
					<h1 class="mt-1 font-display text-3xl font-extrabold tracking-tight text-[#6e440c] sm:text-4xl lg:text-5xl">
						{t('app.title')}
					</h1>
					<p class="mt-1 font-display text-base font-semibold text-[#8a5710] sm:text-lg">
						{t('app.subtitle')}
					</p>
				</div>

				<p class="max-w-2xl text-sm leading-relaxed text-[#2b1e10] sm:text-base">
					{t('home.heroDesc')}
				</p>

				<div class="flex flex-wrap items-center gap-3 pt-1">
					<a
						href="{base}/walkthrough/"
						class="inline-flex items-center gap-2 rounded-lg border border-[#8f7a3e] bg-[#c89a3c] px-4 py-2.5 text-sm font-bold text-[#2b1e10] shadow-xs transition hover:bg-[#d5aa4e]"
					>
						<BookOpen class="size-4" aria-hidden="true" />
						<span>{t('home.openWalkthrough')}</span>
						<ArrowRight class="size-4" aria-hidden="true" />
					</a>
					<a
						href="{base}/maps/"
						class="inline-flex items-center gap-2 rounded-lg border border-[#8f7a3e] bg-[#faf5e8] px-4 py-2.5 text-sm font-semibold text-[#2b1e10] transition hover:bg-[#eee4c4]"
					>
						<MapIcon class="size-4 text-[#6e440c]" aria-hidden="true" />
						<span>{t('home.openMaps')}</span>
					</a>
					<a
						href="{base}/characters/"
						class="inline-flex items-center gap-2 rounded-lg border border-[#b8a567] bg-[#e6dcba] px-4 py-2.5 text-sm font-semibold text-[#6e440c] transition hover:bg-[#d6c797]"
					>
						<Users class="size-4" aria-hidden="true" />
						<span>{t('nav.characters')}</span>
					</a>
				</div>
			</div>

			<!-- Hero Side Scroll Note -->
			<div class="trs-scroll-inset w-full max-w-sm shrink-0 p-4 text-[#2b1e10]">
				<div class="mb-2 flex items-center justify-between border-b border-trs-border pb-1.5 text-xs font-bold tracking-wider text-[#6e440c] uppercase">
					<span>
						{loc({
							en: 'ROM Ground Truth',
							ja: 'ROM検証基準',
							vi: 'Dữ liệu chuẩn ROM'
						})}
					</span>
					<span class="font-mono text-[11px] text-trs-muted">B.BIN + SLPS</span>
				</div>
				<ul class="space-y-2 text-xs leading-relaxed text-[#2b1e10]">
					<li class="flex items-start gap-2">
						<span class="mt-1.5 size-1.5 shrink-0 rounded-full bg-[#c89a3c]"></span>
						<span>
							{loc({
								en: '40 story battles mapped to true chapterOrder + bmDispatch IDs (Map 9 = BM90, Map 18 = BM12).',
								ja: '全40章の戦闘をSLPS正規マップ順・bmDispatchに準拠（第9章=BM90、第18章=BM12）。',
								vi: '40 trận cốt truyện ánh xạ chính xác theo chapterOrder + bmDispatch (Chương 9 = BM90, C18 = BM12).'
							})}
						</span>
					</li>
					<li class="flex items-start gap-2">
						<span class="mt-1.5 size-1.5 shrink-0 rounded-full bg-[#1d754e]"></span>
						<span>
							{loc({
								en: 'PS1-computed base stats, transparent BFxxx status portraits, and 0xACF84 support pairs.',
								ja: 'PS1基礎ステータス計算値、透過BFxxx顔グラ、0xACF84支援ペアを網羅。',
								vi: 'Chỉ số gốc chuẩn PS1, chân dung BFxxx nền trong suốt và mạng lưới hỗ trợ 0xACF84.'
							})}
						</span>
					</li>
					<li class="flex items-start gap-2">
						<span class="mt-1.5 size-1.5 shrink-0 rounded-full bg-[#26497a]"></span>
						<span>
							{loc({
								en: 'Clean EN, JP, and VN dialogue turns across all 227 MB1/MG1 story scripts.',
								ja: 'MB1・MG1全227スクリプトの話者別・3言語対応セリフを収録。',
								vi: 'Lời thoại sạch chia theo lượt nhân vật cho toàn bộ 227 kịch bản Anh–Nhật–Việt.'
							})}
						</span>
					</li>
				</ul>
			</div>
		</div>
	</section>

	<!-- Parchment Stat Cards -->
	<section aria-label="Archive statistics">
		<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
			<div class="trs-card-shell">
				<div class="flex items-center justify-between px-3 pt-1 pb-2">
					<span class="text-xs font-semibold tracking-wider text-trs-muted uppercase">
						{loc({ en: 'Campaign Chapters', ja: 'ストーリー章数', vi: 'Chiến dịch' })}
					</span>
					<BookOpen class="size-4 text-[#8a5710]" aria-hidden="true" />
				</div>
				<div class="trs-card-inner flex items-center justify-between border border-trs-border/60 p-4 shadow-xs">
					<dl>
						<dt class="text-2xl font-bold text-trs-heading">
							{wtData ? wtData.chapters.filter((c) => c.kind === 'map').length : 41}
						</dt>
						<dd class="text-xs font-medium text-trs-muted">
							{loc({
								en: 'Prologue + 40 Story Maps (46 entries)',
								ja: '序章＋本編40章（全46セクション）',
								vi: 'Mở đầu + 40 bản đồ (46 mục)'
							})}
						</dd>
					</dl>
					<span class="rounded-full bg-trs-gold-soft px-2.5 py-1 text-xs font-semibold text-trs-heading">
						26A / 26B
					</span>
				</div>
			</div>

			<div class="trs-card-shell">
				<div class="flex items-center justify-between px-3 pt-1 pb-2">
					<span class="text-xs font-semibold tracking-wider text-trs-muted uppercase">
						{loc({ en: 'Characters & Roster', ja: 'キャラクター総数', vi: 'Nhân vật & Tướng' })}
					</span>
					<Users class="size-4 text-[#8a5710]" aria-hidden="true" />
				</div>
				<div class="trs-card-inner flex items-center justify-between border border-trs-border/60 p-4 shadow-xs">
					<dl>
						<dt class="text-2xl font-bold text-trs-heading">{playableCount}</dt>
						<dd class="text-xs font-medium text-trs-muted">
							{loc({
								en: `Playable Heroes (${charsCount} total entries)`,
								ja: `味方ユニット（全${charsCount}名）`,
								vi: `Tướng điều khiển (${charsCount} nhân vật)`
							})}
						</dd>
					</dl>
					<span class="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-900">
						EN / JP / VN
					</span>
				</div>
			</div>

			<div class="trs-card-shell">
				<div class="flex items-center justify-between px-3 pt-1 pb-2">
					<span class="text-xs font-semibold tracking-wider text-trs-muted uppercase">
						{loc({ en: 'Maps & Supports', ja: 'マップ・支援関係', vi: 'Bản đồ & Hỗ trợ' })}
					</span>
					<HeartHandshake class="size-4 text-[#8a5710]" aria-hidden="true" />
				</div>
				<div class="trs-card-inner flex items-center justify-between border border-trs-border/60 p-4 shadow-xs">
					<dl>
						<dt class="text-2xl font-bold text-trs-heading">{mapsCount}</dt>
						<dd class="text-xs font-medium text-trs-muted">
							{loc({
								en: `Maps • ${supportPairsCount} support edges (${supportRecordsCount} targets)`,
								ja: `マップ • 支援${supportPairsCount}組（${supportRecordsCount}名）`,
								vi: `Bản đồ • ${supportPairsCount} cặp hỗ trợ`
							})}
						</dd>
					</dl>
					<span class="rounded-full bg-sky-100 px-2.5 py-1 text-xs font-semibold text-sky-900">
						0xACF84
					</span>
				</div>
			</div>

			<div class="trs-card-shell">
				<div class="flex items-center justify-between px-3 pt-1 pb-2">
					<span class="text-xs font-semibold tracking-wider text-trs-muted uppercase">
						{loc({ en: 'Scripts & Unused Assets', ja: '台詞・未使用データ', vi: 'Thoại & Tài nguyên ẩn' })}
					</span>
					<Sparkles class="size-4 text-[#8a5710]" aria-hidden="true" />
				</div>
				<div class="trs-card-inner flex items-center justify-between border border-trs-border/60 p-4 shadow-xs">
					<dl>
						<dt class="text-2xl font-bold text-trs-heading">{dialoguesCount}</dt>
						<dd class="text-xs font-medium text-trs-muted">
							{loc({
								en: `Scripts • ${unusedCount.toLocaleString()} unused/stub + ${unusedGapsCount} ID gaps`,
								ja: `台詞ファイル • 未使用・欠番${unusedCount.toLocaleString()}件＋ID欠番${unusedGapsCount}件`,
								vi: `Tệp thoại • ${unusedCount.toLocaleString()} mục ẩn/rỗng + ${unusedGapsCount} khoảng trống ID`
							})}
						</dd>
					</dl>
					<span class="rounded-full bg-purple-100 px-2.5 py-1 text-xs font-semibold text-purple-900">
						SLPS_031.77
					</span>
				</div>
			</div>
		</div>
	</section>

	<!-- Interactive Campaign Route Flow Diagram (PS1 Scroll Frame) -->
	<section class="trs-scroll-frame p-5 sm:p-6">
		<div class="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
			<div>
				<h2 class="font-display text-xl font-bold text-trs-heading">{t('home.campaignFlow')}</h2>
				<p class="text-xs text-trs-muted">
					{loc({
						en: 'Click any stage node to inspect key missables, army assignments, and jump directly to that chapter.',
						ja: '各ノードをクリックすると分岐条件や見逃し要素を確認し、該当章へ直接移動できます。',
						vi: 'Nhấn vào từng chặng để xem điều kiện chia quân, bí mật dễ bỏ lỡ và mở nhanh chương tương ứng.'
					})}
				</p>
			</div>
			<div class="flex flex-wrap items-center gap-2 text-[11px] font-semibold">
				<span class="rounded-full border border-amber-700/35 bg-amber-100 px-2 py-0.5 text-amber-900">
					{loc({ en: 'Pre-split', ja: '合流前', vi: 'Trước chia quân' })}
				</span>
				<span class="rounded-full border border-purple-700/35 bg-purple-100 px-2 py-0.5 text-purple-900">
					{loc({ en: 'Choice / Split', ja: '選択・編成', vi: 'Lựa chọn / Chia quân' })}
				</span>
				<span class="rounded-full border border-rose-700/35 bg-rose-100 px-2 py-0.5 text-rose-900">
					Runan
				</span>
				<span class="rounded-full border border-sky-700/35 bg-sky-100 px-2 py-0.5 text-sky-900">
					Holmes
				</span>
				<span class="rounded-full border border-emerald-700/35 bg-emerald-100 px-2 py-0.5 text-emerald-900">
					{loc({ en: 'Merged', ja: '最終合流', vi: 'Hội quân' })}
				</span>
			</div>
		</div>

		<!-- Flow Node Strip -->
		<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5">
			{#each flowNodes as node, idx (node.id)}
				<button
					type="button"
					onclick={() => (selectedFlowId = node.id)}
					class="group flex flex-col justify-between rounded-xl border p-3 text-left transition {armyBorderClasses(
						node.army,
						selectedFlowId === node.id
					)}"
				>
					<div class="flex items-center justify-between gap-2">
						<span class="font-mono text-[10px] font-bold text-trs-muted">
							{String(idx + 1).padStart(2, '0')}
						</span>
						<span class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {armyBadgeClasses(node.army)}">
							{node.maps}
						</span>
					</div>
					<div class="mt-2">
						<div class="text-sm font-bold text-trs-ink group-hover:text-trs-heading">
							{loc(node.stage)}
						</div>
						<div class="text-xs text-trs-muted">{loc(node.subtitle)}</div>
					</div>
				</button>
			{/each}
		</div>

		<!-- Active Stage Detail Panel -->
		<div
			class="trs-scroll-inset mt-4 flex flex-col gap-4 p-4 sm:flex-row sm:items-center sm:justify-between"
		>
			<div class="space-y-1">
				<div class="flex flex-wrap items-center gap-2">
					<span class="rounded-full border px-2.5 py-0.5 text-xs font-semibold {armyBadgeClasses(selectedFlow.army)}">
						{selectedFlow.maps}
					</span>
					<h3 class="font-display text-base font-bold text-trs-heading">
						{loc(selectedFlow.stage)} — {loc(selectedFlow.subtitle)}
					</h3>
				</div>
				<p class="text-sm leading-relaxed text-trs-ink">{loc(selectedFlow.highlights)}</p>
			</div>
			<div class="flex shrink-0 flex-wrap gap-2">
				<a
					href="{base}/walkthrough/?chapter={selectedFlow.anchor}"
					class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#c89a3c] px-3.5 py-2 text-xs font-bold text-[#2b1e10] transition hover:bg-[#d5aa4e]"
				>
					<BookOpen class="size-4" aria-hidden="true" />
					<span>
						{loc({ en: 'Open in Walkthrough', ja: '攻略ページへ', vi: 'Mở trong Hướng dẫn' })}
					</span>
					<ArrowRight class="size-3.5" aria-hidden="true" />
				</a>
				<a
					href="{base}/secrets/"
					class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-3.5 py-2 text-xs font-semibold text-trs-ink transition hover:border-[#c89a3c]"
				>
					<KeyRound class="size-4" aria-hidden="true" />
					<span>{t('nav.secrets')}</span>
				</a>
			</div>
		</div>
	</section>

	<!-- Quick Module Cards -->
	<section class="space-y-4">
		<div class="flex flex-wrap items-center justify-between gap-2">
			<h2 class="font-display text-xl font-bold text-trs-heading">{t('home.modules')}</h2>
			<span class="text-xs font-medium text-trs-muted">
				{loc({
					en: 'Press Ctrl+K anywhere to jump to any entry',
					ja: 'どこからでも Ctrl+K で即座に検索ジャンプ',
					vi: 'Nhấn Ctrl+K ở mọi trang để nhảy nhanh tới dữ liệu'
				})}
			</span>
		</div>

		<div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
			{#each modules as mod (mod.href)}
				{@const Icon = mod.icon}
				<a
					href="{base}{mod.href}/"
					class="trs-card group flex flex-col justify-between p-5 transition hover:-translate-y-0.5 hover:border-[#c89a3c]"
				>
					<div>
						<div class="flex items-start justify-between gap-3">
							<div class="flex items-center gap-3">
								<span
									class="inline-flex size-10 shrink-0 items-center justify-center rounded-lg border border-[#8f7a3e]/50 bg-[#eee4c4] text-[#6e440c] transition group-hover:bg-[#c89a3c] group-hover:text-[#2b1e10]"
								>
									<Icon class="size-5" aria-hidden="true" />
								</span>
								<h3 class="font-display text-base font-bold text-trs-heading">
									{mod.title()}
								</h3>
							</div>
							<span
								class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[11px] font-semibold text-trs-muted"
							>
								{mod.href === '/characters'
									? `${charsCount} Chars`
									: mod.href === '/unused'
										? `${unusedCount} Cut/Stub`
										: mod.badge}
							</span>
						</div>
						<p class="mt-3 text-sm leading-relaxed text-trs-muted">{loc(mod.desc)}</p>
					</div>
					<div class="mt-4 flex items-center gap-1 text-xs font-semibold text-trs-heading group-hover:text-[#8a5710]">
						<span>{t('app.view')}</span>
						<ArrowRight class="size-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
					</div>
				</a>
			{/each}
		</div>
	</section>

	<!-- Bottom 2-Column Highlight: Lieberia Map Preview & Myths Debunked -->
	<section class="grid grid-cols-1 gap-6 lg:grid-cols-2">
		<div class="trs-card overflow-hidden">
			<div class="flex items-center justify-between border-b border-trs-border bg-trs-surface-alt px-5 py-3.5">
				<div class="flex items-center gap-2">
					<Compass class="size-4 text-[#8a5710]" aria-hidden="true" />
					<h3 class="font-display text-base font-bold text-trs-heading">
						{loc({
							en: 'Continent of Lieberia',
							ja: 'リーベリア大陸全図',
							vi: 'Lục địa Lieberia'
						})}
					</h3>
				</div>
				<a
					href="{base}/regions/"
					class="text-xs font-semibold text-trs-heading hover:underline"
				>
					{loc({ en: 'Interactive Map →', ja: 'マップを開く →', vi: 'Mở bản đồ tương tác →' })}
				</a>
			</div>
			<a href="{base}/regions/" class="block bg-[#dfd3ae]">
				<img
					src={assetUrl('world/world_map.webp')}
					alt="Continent of Lieberia World Map"
					loading="lazy"
					class="pixelated h-60 w-full object-cover object-center transition duration-300 hover:scale-[1.02]"
				/>
			</a>
		</div>

		<div class="trs-card p-5">
			<div class="mb-3 flex items-center gap-2">
				<ShieldAlert class="size-5 text-[#9e2a2b]" aria-hidden="true" />
				<h3 class="font-display text-base font-bold text-trs-heading">
					{loc({
						en: 'Common Fan-Lore Myths Debunked by ROM',
						ja: 'ROM解析で訂正された主な誤伝・俗説',
						vi: 'Những lầm tưởng phổ biến được ROM đính chính'
					})}
				</h3>
			</div>
			<ul class="space-y-3 text-sm leading-relaxed text-trs-ink">
				<li class="rounded-lg border border-trs-border bg-trs-surface-alt p-3">
					<strong class="text-trs-heading">
						{loc({
							en: '"Bizarre Doll" does not exist:',
							ja: '「ビザールドール」は存在しない:',
							vi: 'Không hề có vật phẩm "Bizarre Doll":'
						})}
					</strong>
					{loc({
						en: "Zero matches in PS1 text tables. Plum receives Lan's Mirror in Map 2 and promotes to Dancer when rescued on Map 14.",
						ja: 'PS1テキストテーブルに該当なし。プラムは2章で「ランの手鏡」を入手し、14章救出イベントで踊り子になります。',
						vi: "Không xuất hiện trong bảng chữ PS1. Plum nhận Gương của Lan ở Chương 2 và thăng Dancer khi được cứu ở Chương 14."
					})}
				</li>
				<li class="rounded-lg border border-trs-border bg-trs-surface-alt p-3">
					<strong class="text-trs-heading">
						{loc({
							en: 'Yoda & Lionheart are allies, not bosses:',
							ja: 'ヨーダとライオンハートは敵ボスではない:',
							vi: 'Yoda & Lionheart là đồng minh, không phải boss:'
						})}
					</strong>
					{loc({
						en: 'Lionheart joins Holmes on Map 22 (BM108); Yoda joins after clearing Map 30 (BM76). Barbarossa commands Map 18 (BM12) and Ernst commands Map 34 (BM17).',
						ja: 'ライオンハートは22章、ヨーダは30章クリア後に加入。バルバロッサは18章(BM12)、エルンストは34章(BM17)のボスです。',
						vi: 'Lionheart gia nhập ở C22 (BM108); Yoda gia nhập sau C30 (BM76). Barbarossa là boss C18 (BM12) và Ernst là boss C34 (BM17).'
					})}
				</li>
				<li class="rounded-lg border border-trs-border bg-trs-surface-alt p-3">
					<strong class="text-trs-heading">
						{loc({
							en: 'True Story Map Order (BMxx):',
							ja: '正規の章マップ対応表 (BMxx):',
							vi: 'Thứ tự bản đồ cốt truyện thực tế (BMxx):'
						})}
					</strong>
					{loc({
						en: 'Map 9 is BM90 (not BM09), Map 11 is BM61, Map 14 is BM55, and Map 40 is BM27. See the ROM & Ghidra Audit tab for all 41 slots.',
						ja: '第9章はBM90（BM09ではない）、11章はBM61、14章はBM55、最終40章はBM27です。詳細は監査ページへ。',
						vi: 'Chương 9 là BM90 (không phải BM09), C11 là BM61, C14 là BM55 và C40 là BM27. Xem bảng đối chiếu đầy đủ ở mục Bí mật & Kiểm toán.'
					})}
				</li>
			</ul>
		</div>
	</section>

	<!-- Credits -->
	<section class="trs-scroll-frame p-5 sm:p-6">
		<div class="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
			<div class="flex items-center gap-2">
				<Globe class="size-5 text-trs-gold-strong" aria-hidden="true" />
				<h2 class="font-display text-lg font-bold text-trs-heading">
					{t('home.creditsTitle')}
				</h2>
			</div>
			<span class="rounded-full border border-trs-gold/40 bg-trs-gold-soft px-2.5 py-0.5 font-mono text-[11px] font-semibold text-trs-heading">
				SLPS_031.77 • EN / JA / VI
			</span>
		</div>

		<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
			<a
				href="https://forums.serenesforest.net/topic/53111-tearring-saga-new-translation-finished-v104/"
				target="_blank"
				rel="noopener noreferrer"
				class="group flex flex-col justify-between rounded-xl border border-trs-border bg-trs-surface p-4 transition hover:border-[#c89a3c]"
			>
				<div>
					<div class="flex items-center justify-between gap-2">
						<span class="rounded-full border border-sky-700/35 bg-sky-100 px-2.5 py-0.5 text-[11px] font-bold text-sky-900">
							{t('home.creditsEn')}
						</span>
						<ArrowRight class="size-4 text-trs-muted transition-transform group-hover:translate-x-0.5 group-hover:text-trs-heading" aria-hidden="true" />
					</div>
					<h3 class="mt-2 font-display text-base font-bold text-trs-heading">
						Aethin — Serenes Forest
					</h3>
					<p class="mt-1 text-xs leading-relaxed text-trs-muted">
						{loc({
							en: 'Complete English script, menus, items, classes, and character dialogue translation for TearRing Saga (v1.04).',
							ja: 'ティアリングサーガ英語版（v1.04）のストーリー・メニュー・アイテム・会話テキスト一式の翻訳を担当。',
							vi: 'Bản dịch tiếng Anh hoàn chỉnh (v1.04) cho toàn bộ cốt truyện, giao diện, vật phẩm và hội thoại TearRing Saga.'
						})}
					</p>
				</div>
				<div class="mt-3 font-mono text-[11px] text-trs-heading underline decoration-trs-border underline-offset-2 group-hover:decoration-[#c89a3c]">
					forums.serenesforest.net/topic/53111
				</div>
			</a>

			<a
				href="https://www.facebook.com/SuperFamicom65816/posts/tear-ring-saga-t%C3%AAn-ban-%C4%91%E1%BA%A7u-l%C3%A0-emblem-saga-%C4%91%C6%B0%E1%BB%A3c-r%E1%BA%A5t-nhi%E1%BB%81u-tay-ch%C6%A1i-game-vi%E1%BB%87t-nam/407995081814809/"
				target="_blank"
				rel="noopener noreferrer"
				class="group flex flex-col justify-between rounded-xl border border-trs-border bg-trs-surface p-4 transition hover:border-[#c89a3c]"
			>
				<div>
					<div class="flex items-center justify-between gap-2">
						<span class="rounded-full border border-emerald-700/35 bg-emerald-100 px-2.5 py-0.5 text-[11px] font-bold text-emerald-900">
							{t('home.creditsVi')}
						</span>
						<ArrowRight class="size-4 text-trs-muted transition-transform group-hover:translate-x-0.5 group-hover:text-trs-heading" aria-hidden="true" />
					</div>
					<h3 class="mt-2 font-display text-base font-bold text-trs-heading">
						Sufami (SuperFamicom65816)
					</h3>
					<p class="mt-1 text-xs leading-relaxed text-trs-muted">
						{loc({
							en: 'Vietnamese localization patch covering dialogue scripts, UI terminology, and campaign storytelling.',
							ja: 'ティアリングサーガのベトナム語化パッチ（会話スクリプト・UI用語）の翻訳を担当。',
							vi: 'Nhóm thực hiện bản Việt hóa hoàn chỉnh hội thoại, thuật ngữ và cốt truyện TearRing Saga (Mộc Đế PS1).'
						})}
					</p>
				</div>
				<div class="mt-3 font-mono text-[11px] text-trs-heading underline decoration-trs-border underline-offset-2 group-hover:decoration-[#c89a3c]">
					facebook.com/SuperFamicom65816
				</div>
			</a>
		</div>

		<div class="mt-4 border-t border-trs-border/70 pt-4">
			<a
				href="https://www.facebook.com/nam.nguyen.731430/"
				target="_blank"
				rel="noopener noreferrer"
				class="group flex flex-col justify-between rounded-xl border border-trs-border bg-trs-surface p-4 transition hover:border-[#c89a3c]"
			>
				<div>
					<div class="flex items-center justify-between gap-2">
						<span class="rounded-full border border-amber-700/35 bg-amber-100 px-2.5 py-0.5 text-[11px] font-bold text-amber-900">
							{loc({
								en: 'Community Contributor & Fact-Checker',
								ja: 'コミュニティ協力・攻略検証',
								vi: 'Đóng góp Cộng đồng & Hiệu đính'
							})}
						</span>
						<ArrowRight class="size-4 text-trs-muted transition-transform group-hover:translate-x-0.5 group-hover:text-trs-heading" aria-hidden="true" />
					</div>
					<h3 class="mt-2 font-display text-base font-bold text-trs-heading">
						Nam Nguyen
					</h3>
					<p class="mt-1 text-xs leading-relaxed text-trs-muted">
						{loc({
							en: 'Helped verify and correct key Secrets & Events guides: Party Split 2 item routing (Meriel/Rishel *Aura Rain, Vega *Lukuud), Shigen’s Sierra rescue & White Star mechanics, sequential Weapon/Item Crafting houses, Fort Ligria shopkeeper rejoin & the no-Ezekiel Letena + Kreiss bypass trick, and the Julia & Garo by the Sea choice (After Map 3).',
							ja: '隠し要素・イベント攻略の検証と修正に協力：第2編成の推奨配置（メリエル＆リシェル／ヴェガ）、シゲンのシエラ救出・白星仕様、武器・道具合成屋の順番条件、リグリア砦の店番復帰およびエゼキエル無しレティーナ＆クライス残留技、第3章後のジュリア＆ガロ会話分岐など。',
							vi: 'Hỗ trợ kiểm chứng và hiệu đính các hướng dẫn Bí mật & Sự kiện: Chia quân 2 (Meriel/Rishel lấy phép *Aura Rain, Vega lấy kiếm *Lukuud), cơ chế hồi sinh Shigen (Sierra & sao trắng), thứ tự ghép đồ 2 nhà chế tạo, sự kiện trông tiệm Fort Ligria & mẹo giữ Letena + Kreiss không cần Ezekiel, và hội thoại lựa chọn Julia & Garo bên bờ biển (Sau Chương 3).'
						})}
					</p>
				</div>
				<div class="mt-3 font-mono text-[11px] text-trs-heading underline decoration-trs-border underline-offset-2 group-hover:decoration-[#c89a3c]">
					facebook.com/nam.nguyen.731430
				</div>
			</a>
		</div>
	</section>
</div>
