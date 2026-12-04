<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		CheckCircle2,
		ChevronRight,
		Circle,
		Compass,
		ExternalLink,
		KeyRound,
		RotateCcw,
		ShieldAlert,
		ShoppingBag,
		TowerControl
	} from 'lucide-svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import type { LocalizedText, TrsItem, WalkthroughData } from '$lib/types';

	type SecretTab = 'secrets' | 'morse' | 'shops' | 'audit';

	interface RuntimeShopEntry {
		index: number;
		key: number;
		sub: number;
		kind: number;
		count: number;
		items: number[];
	}

	interface ShopsData {
		entries: RuntimeShopEntry[];
		chapterOrder: unknown[];
		pairs: unknown[];
	}

	interface ChecklistItem {
		id: string;
		group: 'picks' | 'leteena' | 'plum' | 'splits' | 'treasures';
		label: LocalizedText;
		mapId?: string;
	}

	const STORAGE_KEY = 'trs-secrets-checklist-v1';

	const checklistItems: ChecklistItem[] = [
		{
			id: 'pick1-narron-or-lee',
			group: 'picks',
			label: {
				en: 'Welt 1st Pick (Post-Map 1): Choose Narron (Elite), Lee (Defense Staff), Ezekiel (Leteena), or Ruka',
				ja: 'ウェルト第1選択（1章後）: ナロン・リー（守りの杖）・エゼキエル（レティーナ）・ルカから選択',
				vi: 'Chọn tướng lần 1 (Sau C1): Narron, Lee (Trượng phòng thủ), Ezekiel (Leteena) hoặc Ruka'
			}
		},
		{
			id: 'pick2-brahd',
			group: 'picks',
			label: {
				en: 'Welt/Brahd 2nd Pick (Pre-Split 1): Pick Ezekiel (if needed for Leteena) or Lionel (Spear Knight)',
				ja: '第2選択（第1分岐前）: レティーナ目的ならエゼキエル、戦力重視ならライオネルを選択',
				vi: 'Chọn tướng lần 2 (Trước chia quân 1): Chọn Ezekiel (nếu lấy Leteena) hoặc Lionel'
			}
		},
		{
			id: 'plum-m2-mirror',
			group: 'plum',
			label: {
				en: "Map 2 (BM02): Enteh visits (23,22) for Plum; Barts → Enteh → Plum visit (24,22) for Lan's Mirror",
				ja: '第2章(BM02): エンテで(23,22)訪問しプラム加入→バーツ→エンテ→プラム順で(24,22)訪問しランの手鏡入手',
				vi: 'Chương 2 (BM02): Enteh vào nhà (23,22) thu Plum; Barts → Enteh → Plum vào (24,22) lấy Gương Lan'
			},
			mapId: 'BM02'
		},
		{
			id: 'plum-m14-dancer',
			group: 'plum',
			label: {
				en: 'Map 14 (BM55): Have Barts or Holmes visit House 4 to rescue Plum & promote to Dancer',
				ja: '第14章(BM55): バーツまたはホームズで4番の家を訪れ、プラムを救出して踊り子に昇格',
				vi: 'Chương 14 (BM55): Dùng Barts hoặc Holmes vào Nhà số 4 giải cứu Plum thành Dancer'
			},
			mapId: 'BM55'
		},
		{
			id: 'let-split1',
			group: 'leteena',
			label: {
				en: 'Leteena Step 1–2: Recruit Ezekiel + send BOTH Kreiss & Arkis to Holmes at Split 1 (Post-Map 8)',
				ja: 'レティーナ条件1-2: エゼキエル加入＋第1分岐(8章後)でクライス＆アーキスの両方をホームズ隊へ',
				vi: 'Leteena Bước 1–2: Thu Ezekiel + đưa cả Kreiss và Arkis theo Holmes ở Chia quân 1'
			}
		},
		{
			id: 'let-verje-123',
			group: 'leteena',
			label: {
				en: 'Leteena Step 3–5: Visit Verje 3 times (Both alive → Healing Drop on Kreiss → Amulet on Kreiss)',
				ja: 'レティーナ条件3-5: ヴェルジェを3回訪問（両者生存→クライスに癒しの雫→クライスにお守り）',
				vi: 'Leteena Bước 3–5: Thăm Verje 3 lần (Cả 2 còn sống → Healing Drop → Amulet trên Kreiss)'
			}
		},
		{
			id: 'let-m25-recruit',
			group: 'leteena',
			label: {
				en: 'Leteena Step 6–8: Send Kreiss to Runan (Split 2), defeat Marco & visit (7,22) in Map 25; keep Ezekiel alive at Split 3',
				ja: 'レティーナ条件6-8: 第2分岐でクライスをリュナン隊へ→25章でマルコ撃破＆(7,22)訪問→第3分岐でエゼキエル生存',
				vi: 'Leteena Bước 6–8: Chuyển Kreiss sang Runan (Chia 2), hạ Marco & thăm (7,22) ở C25; giữ Ezekiel sống ở Chia 3'
			},
			mapId: 'BM28'
		},
		{
			id: 'split1-raffin',
			group: 'splits',
			label: {
				en: 'Split 1: Send Raffin to Runan for Map 10 (BM10) Dragon Knight promotion with Sharon',
				ja: '第1分岐: ラフィンをリュナン隊へ送り、10章(BM10)クリア時にシャロン生存でドラゴンナイト昇格',
				vi: 'Chia quân 1: Đưa Raffin theo Runan để thăng Dragon Knight ở Chương 10 (BM10) cùng Sharon'
			},
			mapId: 'BM10'
		},
		{
			id: 'split2-26ab',
			group: 'splits',
			label: {
				en: 'Split 2: Send Kreiss (+ Arkis if going South to 26B for Rina) to Runan',
				ja: '第2分岐: クライス（南の26Bでリナ加入を狙うならアーキスも）をリュナン隊へ',
				vi: 'Chia quân 2: Đưa Kreiss (+ Arkis nếu đi nhánh Nam 26B thu Rina) sang đội Runan'
			}
		},
		{
			id: 'split3-final',
			group: 'splits',
			label: {
				en: 'Split 3 (Final): Pair Sasha + Kate; send Mintz to Runan (Map 34 Hagaru) + Thief + Anti-Armor gear',
				ja: '第3分岐(最終): サーシャ＆ケイトを同隊に。ミンツはリュナン隊(34章ハガル加入)＋盗賊・特効武器',
				vi: 'Chia quân 3 (Cuối): Giữ Sasha + Kate cùng đội; đưa Mintz cho Runan (C34 Hagaru) + đạo chích'
			}
		},
		{
			id: 'm25-t1',
			group: 'treasures',
			label: { en: 'Map 25 (14,12) — MHP Plus', ja: '25章 (14,12) — MHPプラス', vi: 'C25 (14,12) — MHP Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t2',
			group: 'treasures',
			label: { en: 'Map 25 (22,12) — Guilty Heart (Mug)', ja: '25章 (22,12) — ギルティハート', vi: 'C25 (22,12) — Guilty Heart' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t3',
			group: 'treasures',
			label: { en: 'Map 25 (9,15) — Move Again Book', ja: '25章 (9,15) — 再移動の書', vi: 'C25 (9,15) — Sách Tái Di Chuyển' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t4',
			group: 'treasures',
			label: { en: 'Map 25 (16,16) — AGI Plus', ja: '25章 (16,16) — AGIプラス', vi: 'C25 (16,16) — AGI Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t5',
			group: 'treasures',
			label: { en: 'Map 25 (7,17) — LUK Plus', ja: '25章 (7,17) — LUKプラス', vi: 'C25 (7,17) — LUK Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t6',
			group: 'treasures',
			label: { en: 'Map 25 (12,17) — MAG Plus', ja: '25章 (12,17) — MAGプラス', vi: 'C25 (12,17) — MAG Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t7',
			group: 'treasures',
			label: { en: 'Map 25 (17,19) — POW Plus', ja: '25章 (17,19) — POWプラス', vi: 'C25 (17,19) — POW Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t8',
			group: 'treasures',
			label: { en: 'Map 25 (13,21) — SKL Plus', ja: '25章 (13,21) — SKLプラス', vi: 'C25 (13,21) — SKL Plus' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t9',
			group: 'treasures',
			label: { en: 'Map 25 (11,22) — Super Proof', ja: '25章 (11,22) — スーパープルーフ', vi: 'C25 (11,22) — Super Proof' },
			mapId: 'BM28'
		},
		{
			id: 'm25-t10',
			group: 'treasures',
			label: { en: 'Map 25 (22,22) — DEF Plus', ja: '25章 (22,22) — DEFプラス', vi: 'C25 (22,22) — DEF Plus' },
			mapId: 'BM28'
		}
	];

	const morseFloors = [
		{ floor: '1F', mapId: 'BM120', note: { en: 'Skeleton & Zombie vanguard', ja: '1F: アンデッド前衛', vi: 'Tầng 1: Tiền quân xác sống' } },
		{ floor: '2F', mapId: 'BM121', note: { en: 'Gargoyles & Stone statues', ja: '2F: ガーゴイル・石像群', vi: 'Tầng 2: Gargoyle & Ma tượng' } },
		{ floor: '3F', mapId: 'BM122', note: { en: 'Dark Mages & Summoners', ja: '3F: 暗黒魔道士・召喚師', vi: 'Tầng 3: Hắc pháp sư & Triệu hồi' } },
		{ floor: '4F', mapId: 'BM123', note: { en: 'Ogres & Demon Dragons', ja: '4F: オーガ・魔竜', vi: 'Tầng 4: Ogre & Ma long' } },
		{ floor: '5F', mapId: 'BM124', note: { en: 'High-tier Monster Gauntlet', ja: '5F: 上級魔物連戦', vi: 'Tầng 5: Quái vật cấp cao' } },
		{ floor: '6F', mapId: 'BM125', note: { en: 'Revival Shrine (revive up to 3 allies)', ja: '6F: 蘇生の神殿 (最大3人蘇生)', vi: 'Tầng 6: Đền Hồi Sinh (tối đa 3 đồng minh)' } }
	];

	const arenaLocations = [
		{ mapId: 'BM07', chapter: 'Map 7', coords: '(13, 17)', note: { en: 'Welt Liberation Arena', ja: 'ウェルト解放戦 闘技場', vi: 'Đấu trường Giải phóng Welt' } },
		{ mapId: 'BM55', chapter: 'Map 14', coords: '(5, 6)', note: { en: 'Brahd / Oaks Arena', ja: 'オークス/ブラード 闘技場', vi: 'Đấu trường Thị trấn Oaks' } },
		{ mapId: 'BM72', chapter: 'Verge Hub', coords: '(7, 8)', note: { en: 'Verge / Senay Hub Arena (also BM96)', ja: 'ヴェルジェ/セネ 闘技場 (BM96共通)', vi: 'Đấu trường Verje / Senay' } },
		{ mapId: 'BM105', chapter: 'Map 29', coords: '(11, 7)', note: { en: 'Granada Endgame Arena', ja: 'グラナダ奪還戦 闘技場', vi: 'Đấu trường Granada C29' } },
		{ mapId: 'BM18', chapter: 'Map 35', coords: '(1, 2)', note: { en: 'Late-Game Julius Map Arena', ja: '35章ユリウス戦 闘技場', vi: 'Đấu trường Chương 35' } }
	];

	const secretShopNotes: Record<number, LocalizedText> = {
		55: { en: 'Map 15 (BM104) — Brahd Oasis Secret Shop (requires Guild Key)', ja: '15章 (BM104) ブラードの秘密の店（要ギルドの鍵）', vi: 'Chương 15 (BM104) — Cửa hàng bí mật Brahd (cần Guild Key)' },
		57: { en: 'Map 22 (BM108) — Brahd Revisit Secret Shop (requires Guild Key)', ja: '22章 (BM108) ブラード再訪 秘密の店（要ギルドの鍵）', vi: 'Chương 22 (BM108) — Cửa hàng bí mật Brahd lần 2' },
		67: { en: 'Map 26A (BM16) — Ghost Operation Secret Shop (requires Guild Key)', ja: '26章A (BM16) ゴースト作戦 秘密の店（要ギルドの鍵）', vi: 'Chương 26A (BM16) — Cửa hàng bí mật nhánh Bắc' },
		84: { en: 'Map 31 (BM79) — Traitor Dark Magic Secret Shop (requires Guild Key)', ja: '31章 (BM79) 闇魔法 秘密の店（要ギルドの鍵）', vi: 'Chương 31 (BM79) — Cửa hàng Ma thuật Hắc ám bí mật' },
		24: { en: 'Map 9 (BM90) — Rare Frontier Shop (sub=4, kind=0)', ja: '9章 (BM90) レアショップ', vi: 'Chương 9 (BM90) — Cửa hàng hiếm' },
		49: { en: 'Map 18 (BM12) — Black Forest Rare Shop (sub=4, kind=0)', ja: '18章 (BM12) 黒の森 レアショップ', vi: 'Chương 18 (BM12) — Cửa hàng hiếm Hắc Lâm' },
		64: { en: 'Map 25 (BM28) — Desert Rare Staves Shop (sub=4, kind=0)', ja: '25章 (BM28) 砂漠 レア杖ショップ', vi: 'Chương 25 (BM28) — Cửa hàng Trượng hiếm Sa mạc' }
	};

	let wtData = $state<WalkthroughData | null>(null);
	let items = $state<TrsItem[]>([]);
	let shopsData = $state<ShopsData | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');
	let activeTab = $state<SecretTab>('secrets');
	let checkedIds = $state<Set<string>>(new Set());

	onMount(async () => {
		try {
			const saved = localStorage.getItem(STORAGE_KEY);
			if (saved) {
				const arr = JSON.parse(saved);
				if (Array.isArray(arr)) checkedIds = new Set(arr);
			}
		} catch {
			// Ignore storage errors
		}

		try {
			const [wt, it, sh] = await Promise.all([
				fetchData<WalkthroughData>('walkthrough.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<ShopsData>('shops.json')
			]);
			wtData = wt;
			items = it;
			shopsData = sh;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let itemMap = $derived(new Map(items.map((i) => [i.id, i])));

	let secretShops = $derived.by(() => {
		if (!shopsData) return [];
		return shopsData.entries.filter((e) => e.kind === 3 || e.sub === 4);
	});

	function toggleChecklist(id: string) {
		const next = new Set(checkedIds);
		if (next.has(id)) next.delete(id);
		else next.add(id);
		checkedIds = next;
		try {
			localStorage.setItem(STORAGE_KEY, JSON.stringify([...next]));
		} catch {
			// Ignore storage errors
		}
	}

	function resetChecklist() {
		checkedIds = new Set();
		try {
			localStorage.removeItem(STORAGE_KEY);
		} catch {
			// Ignore storage errors
		}
	}

	function rewriteAssetUrlsInHtml(htmlStr: string): string {
		return htmlStr
			.replace(/<div class="section-head">[\s\S]*?<\/div>/, '')
			.replace(
				/<div class="vis-box">\s*<h3>Morse Tower 1F[\s\S]*?<\/h3>[\s\S]*?<\/figure>\s*<\/div>\s*<\/div>/,
				''
			)
			.replace(/\bWellt\b/g, 'Welt')
			.replace(/\bKodda\s*\(Codha\)/gi, 'Codha')
			.replace(/\bCodha\s*\(Kodda\)/gi, 'Codha')
			.replace(/src="assets\/([^"]+)"/g, (_, p1) => `src="${assetUrl(`assets/${p1}`)}"`);
	}

	let completedCount = $derived(checkedIds.size);
</script>

<svelte:head>
	<title>{t('nav.secrets')} — {t('app.title')}</title>
</svelte:head>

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
					en: 'Secrets A–G, Morse Tower & ROM Audit',
					ja: '隠し要素 A–G・モースの塔・ROM監査',
					vi: 'Bí mật A–G, Tháp Morse & Kiểm toán ROM'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'Missable recruitment chains (Leteena, Plum, Raffin), Party Splits 1–3, Morse Tower 1F–6F Revival Shrine, Secret Shops & Arenas, and SLPS_031.77 / Ghidra verification notes.',
					ja: '取り返しのつかない加入条件（レティーナ・プラム・ラフィン）、3回の部隊編成、モースの塔1F〜6F蘇生の神殿、秘密の店、ROM検証資料。',
					vi: 'Chuỗi thu phục dễ bỏ lỡ (Leteena, Plum, Raffin), Chia quân 1–3, Tháp Morse 1F–6F, Cửa hàng bí mật & Đấu trường, cùng hồ sơ kiểm toán ROM.'
				})}
			</p>
		</div>

		<div class="flex items-center gap-2">
			<span class="rounded-full border border-trs-gold/50 bg-trs-gold-soft px-3 py-1 text-xs font-semibold text-trs-heading">
				{completedCount} / {checklistItems.length}
				{loc({ en: 'checked', ja: '達成', vi: 'đã đánh dấu' })}
			</span>
			{#if completedCount > 0}
				<button
					type="button"
					onclick={resetChecklist}
					class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs font-semibold text-trs-muted hover:border-trs-gold hover:text-trs-ink"
				>
					<RotateCcw class="size-3.5" aria-hidden="true" />
					<span>{t('app.reset')}</span>
				</button>
			{/if}
		</div>
	</div>

	<!-- Tabs -->
	<div class="flex flex-wrap items-center border-b border-trs-border text-sm">
		<button
			type="button"
			onclick={() => (activeTab = 'secrets')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'secrets'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<KeyRound class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Secrets A–G & Splits', ja: '隠し要素 A–G・分岐', vi: 'Bí mật A–G & Chia quân' })}</span>
		</button>
		<button
			type="button"
			onclick={() => (activeTab = 'morse')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'morse'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<TowerControl class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Morse Tower 1F–6F & Skirmishes', ja: 'モースの塔・遭遇戦', vi: 'Tháp Morse 1F–6F' })}</span>
		</button>
		<button
			type="button"
			onclick={() => (activeTab = 'shops')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'shops'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<ShoppingBag class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'Secret Shops & Arenas', ja: '秘密の店・闘技場', vi: 'Cửa hàng bí mật & Đấu trường' })}</span>
		</button>
		<button
			type="button"
			onclick={() => (activeTab = 'audit')}
			class="-mb-px flex items-center gap-2 border-b-2 px-4 py-3 font-semibold transition {activeTab ===
			'audit'
				? 'border-trs-gold text-trs-heading'
				: 'border-transparent text-trs-muted hover:border-trs-border-strong hover:text-trs-ink'}"
		>
			<ShieldAlert class="size-4" aria-hidden="true" />
			<span>{loc({ en: 'ROM & Ghidra Audit', ja: 'ROM・Ghidra監査', vi: 'Kiểm toán ROM & Ghidra' })}</span>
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
				<!-- Interactive Playthrough Progress Checklist -->
				<section class="trs-scroll-frame p-5">
					<div class="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div>
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Interactive Missables & Desert Treasure Tracker',
									ja: '取り返し要素・砂漠埋蔵品チェックリスト',
									vi: 'Danh sách Theo dõi Bí mật & Kho báu Sa mạc'
								})}
							</h2>
							<p class="text-xs text-trs-muted">
								{loc({
									en: 'Saved automatically in browser localStorage.',
									ja: 'ブラウザのlocalStorageに自動保存されます。',
									vi: 'Tự động lưu vào localStorage trên trình duyệt.'
								})}
							</p>
						</div>
					</div>

					<div class="grid grid-cols-1 gap-2 md:grid-cols-2">
						{#each checklistItems as item (item.id)}
							{@const checked = checkedIds.has(item.id)}
							<div
								class="flex items-start justify-between gap-2 rounded-lg border px-3 py-2.5 transition {checked
									? 'border-emerald-700/40 bg-emerald-50/90'
									: 'border-trs-border bg-trs-surface hover:border-trs-gold'}"
							>
								<button
									type="button"
									onclick={() => toggleChecklist(item.id)}
									class="flex flex-1 items-start gap-2.5 text-left text-xs"
								>
									{#if checked}
										<CheckCircle2 class="mt-0.5 size-4 shrink-0 text-emerald-700" aria-hidden="true" />
									{:else}
										<Circle class="mt-0.5 size-4 shrink-0 text-trs-muted" aria-hidden="true" />
									{/if}
									<span class={checked ? 'text-trs-muted line-through' : 'font-medium text-trs-ink'}>
										{loc(item.label)}
									</span>
								</button>
								{#if item.mapId}
									<a
										href="{base}/maps/?id={item.mapId}"
										class="shrink-0 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] font-semibold text-trs-heading hover:border-trs-gold"
									>
										{item.mapId}
									</a>
								{/if}
							</div>
						{/each}
					</div>
				</section>

				<!-- Detailed ROM-Verified Secrets A-G Reference -->
				<section class="trs-card p-5 sm:p-6">
					<div class="prose-trs overflow-x-auto">
						{@html rewriteAssetUrlsInHtml(wtData.secretsHtml)}
					</div>
				</section>
			</div>
		{:else if activeTab === 'morse'}
			<div class="space-y-6">
				<!-- Morse Tower 1F-6F Floor Cards -->
				<section class="trs-scroll-frame p-5">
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
											Morse Tower {fl.floor}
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

				<!-- Detailed World Map / Skirmishes / Morse Notes -->
				<section class="trs-card p-5 sm:p-6">
					<div class="prose-trs overflow-x-auto">
						{@html rewriteAssetUrlsInHtml(wtData.worldHtml)}
					</div>
				</section>
			</div>
		{:else if activeTab === 'shops'}
			<div class="space-y-6">
				<!-- Secret Shops & Rare Shops -->
				<section class="space-y-4">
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
								en: 'Guild Key sources: (1) Hidden sand tile on Map 9 (BM90) with Narsus, or (2) Forge Thief Sword + Bridge Key at Ligria.',
								ja: 'ギルドの鍵入手: (1) 第9章BM90の砂地（ナルサス）、または (2) リグリア鍛冶でシーフソード＋跳ね橋の鍵を合成。',
								vi: 'Cách lấy Guild Key: (1) Ô cát ẩn ở Chương 9 (BM90) bằng Narsus, hoặc (2) Rèn Thief Sword + Bridge Key tại Ligria.'
							})}
						</p>
					</div>

					<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
						{#each secretShops as sh (sh.index)}
							<div class="trs-scroll-frame space-y-3 p-5">
								<div class="flex items-start justify-between gap-2">
									<div>
										<div class="flex flex-wrap items-center gap-2">
											<span class="rounded-full border px-2.5 py-0.5 text-[11px] font-semibold {sh.kind === 3
												? 'border-purple-700/35 bg-purple-100 text-purple-900'
												: 'border-amber-700/35 bg-amber-100 text-amber-900'}">
												{sh.kind === 3
													? loc({ en: 'Secret Shop (kind=3)', ja: '秘密の店 (kind=3)', vi: 'Shop Bí mật (kind=3)' })
													: loc({ en: 'Special Rare Shop', ja: '特殊レア店', vi: 'Shop Hiếm Đặc biệt' })}
											</span>
											<span class="font-mono text-xs text-trs-muted">
												shop[{sh.index}] • chId={sh.key}
											</span>
										</div>
										<h3 class="mt-1.5 font-display text-sm font-bold text-trs-heading">
											{secretShopNotes[sh.index]
												? loc(secretShopNotes[sh.index])
												: `Shop #${sh.index} (Key ${sh.key})`}
										</h3>
									</div>
								</div>

								<div class="divide-y divide-trs-border rounded-lg border border-trs-border bg-trs-surface">
									{#each sh.items as itemId}
										{@const it = itemMap.get(itemId)}
										<div class="flex items-center justify-between gap-2 px-3 py-2 text-xs">
											<a
												href="{base}/database/?tab=items&q={encodeURIComponent(it ? loc(it.name) : '')}"
												class="font-semibold text-trs-heading hover:underline"
											>
												{it ? loc(it.name) : `Item #${itemId}`}
											</a>
											<div class="flex items-center gap-3 font-mono text-trs-muted">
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

				<!-- Verified Arenas -->
				<section class="trs-card space-y-4 p-5">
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
								en: '1v1 wagered combat with permanent death (Amulet protects once). Arena Fighter (+20 Hit/Avoid) applies inside.',
								ja: '1対1の賭け試合（敗北時ロスト・お守りで1回保護）。「闘技の戦士」スキルで命中・回避+20%。',
								vi: 'Đấu tay đôi đặt cược có chết vĩnh viễn (Amulet cứu 1 lần). Kỹ năng Arena Fighter tăng +20 Chính xác/Né tránh.'
							})}
						</p>
					</div>

					<div class="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
						{#each arenaLocations as ar (ar.mapId)}
							<a
								href="{base}/maps/?id={ar.mapId}"
								class="flex items-center justify-between gap-3 rounded-xl border border-trs-border bg-trs-surface-alt p-3.5 transition hover:border-trs-gold"
							>
								<div>
									<div class="text-xs font-bold text-trs-heading">{ar.chapter} — {loc(ar.note)}</div>
									<div class="mt-0.5 font-mono text-xs text-trs-muted">
										{ar.mapId} @ {ar.coords}
									</div>
								</div>
								<ExternalLink class="size-4 shrink-0 text-trs-gold-strong" aria-hidden="true" />
							</a>
						{/each}
					</div>
				</section>
			</div>
		{:else}
			<!-- ROM & Ghidra Audit -->
			<section class="trs-card p-5 sm:p-6">
				<div class="prose-trs overflow-x-auto">
					{@html rewriteAssetUrlsInHtml(wtData.auditHtml)}
				</div>
			</section>
		{/if}
	{/if}
</div>

<style>
	:global(.prose-trs details.card) {
		background-color: var(--trs-surface-alt);
		border: 1px solid var(--trs-border);
		border-radius: 0.75rem;
		margin: 0.85rem 0;
		overflow: hidden;
	}
	:global(.prose-trs details.card > summary) {
		display: flex;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		padding: 0.75rem 1rem;
		cursor: pointer;
		font-weight: 700;
		background-color: var(--trs-surface);
		border-bottom: 1px solid var(--trs-border);
	}
	:global(.prose-trs details.card > .cb) {
		padding: 1rem;
	}
	:global(.prose-trs .badge),
	:global(.prose-trs .tag) {
		display: inline-block;
		border-radius: 9999px;
		padding: 0.125rem 0.55rem;
		font-size: 0.7rem;
		font-weight: 700;
		background-color: var(--trs-gold-soft);
		color: var(--trs-heading);
		border: 1px solid var(--trs-border);
	}
	:global(.prose-trs tr.mismatch td) {
		background-color: var(--trs-boss-bg);
	}
	:global(.prose-trs .vis-box),
	:global(.prose-trs .morse-strip) {
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(170px, 1fr));
		gap: 0.65rem;
		margin: 0.75rem 0;
	}
	:global(.prose-trs .vis-box h3) {
		grid-column: 1 / -1;
		margin: 0.25rem 0;
	}
	:global(.prose-trs figure.mapfig) {
		margin: 0;
	}
	:global(.prose-trs figure.mapfig img) {
		width: 100%;
		border-radius: 0.5rem;
		border: 1px solid var(--trs-border);
		image-rendering: pixelated;
	}
	:global(.prose-trs .map-pins) {
		display: none;
	}
</style>
