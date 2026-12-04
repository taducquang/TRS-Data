<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ChevronRight,
		Compass,
		ExternalLink,
		KeyRound,
		MapPin,
		ShieldAlert,
		ShoppingBag,
		Sparkles,
		TowerControl,
		Users
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
	import type {
		Character,
		LocalizedText,
		MapIndexEntry,
		RelationshipsData,
		ShopEntry,
		TrsClass,
		TrsItem,
		TrsSkill,
		WalkthroughData
	} from '$lib/types';

	type SecretTab = 'secrets' | 'morse' | 'shops' | 'audit';

	interface ShopsData {
		entries: ShopEntry[];
		chapterOrder: unknown[];
		pairs: unknown[];
	}

	const keyCharacterGroups: Array<{ title: LocalizedText; charIds: number[] }> = [
		{
			title: { en: 'Welt Palace Choices (Picks 1 & 2)', ja: 'ウェルト選択加入候補', vi: 'Lựa chọn Hoàng cung Welt' },
			charIds: [16, 39, 43, 44, 11]
		},
		{
			title: { en: 'Letena & Plum Chains', ja: 'レティーナ・プラム関連', vi: 'Chuỗi sự kiện Letena & Plum' },
			charIds: [31, 70, 3, 4, 65, 8, 10]
		},
		{
			title: { en: 'Splits & Secret Events', ja: '部隊分岐・特殊イベント', vi: 'Chia quân & Sự kiện ẩn' },
			charIds: [45, 41, 28, 5, 6, 156, 38, 87]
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
		{ mapId: 'BM72', chapter: 'Verge Hub', coords: '(7, 8)', note: { en: 'Verge / Senay Hub Arena', ja: 'ヴェルジェ/セネ 闘技場', vi: 'Đấu trường Verje / Senay' } },
		{ mapId: 'BM105', chapter: 'Map 29', coords: '(11, 7)', note: { en: 'Granada Endgame Arena', ja: 'グラナダ奪還戦 闘技場', vi: 'Đấu trường Granada C29' } },
		{ mapId: 'BM18', chapter: 'Map 35', coords: '(1, 2)', note: { en: 'Late-Game Julius Map Arena', ja: '35章ユリウス戦 闘技場', vi: 'Đấu trường Chương 35' } }
	];

	const secretShopNotes: Record<number, { mapId: string; text: LocalizedText }> = {
		55: {
			mapId: 'BM104',
			text: { en: 'Map 15 (BM104) — Brahd Oasis Secret Shop (Guild Key)', ja: '15章 (BM104) ブラードの秘密の店（要ギルドの鍵）', vi: 'Chương 15 (BM104) — Cửa hàng bí mật Brahd (cần Guild Key)' }
		},
		57: {
			mapId: 'BM108',
			text: { en: 'Map 22 (BM108) — Brahd Revisit Secret Shop (Guild Key)', ja: '22章 (BM108) ブラード再訪 秘密の店（要ギルドの鍵）', vi: 'Chương 22 (BM108) — Cửa hàng bí mật Brahd lần 2' }
		},
		67: {
			mapId: 'BM16',
			text: { en: 'Map 26A (BM16) — Ghost Operation Secret Shop (Guild Key)', ja: '26章A (BM16) ゴースト作戦 秘密の店（要ギルドの鍵）', vi: 'Chương 26A (BM16) — Cửa hàng bí mật nhánh Bắc' }
		},
		84: {
			mapId: 'BM79',
			text: { en: 'Map 31 (BM79) — Traitor Dark Magic Secret Shop (Guild Key)', ja: '31章 (BM79) 闇魔法 秘密の店（要ギルドの鍵）', vi: 'Chương 31 (BM79) — Cửa hàng Ma thuật Hắc ám bí mật' }
		},
		24: {
			mapId: 'BM90',
			text: { en: 'Map 9 (BM90) — Rare Frontier Shop', ja: '9章 (BM90) レアショップ', vi: 'Chương 9 (BM90) — Cửa hàng hiếm' }
		},
		49: {
			mapId: 'BM12',
			text: { en: 'Map 18 (BM12) — Black Forest Rare Shop', ja: '18章 (BM12) 黒の森 レアショップ', vi: 'Chương 18 (BM12) — Cửa hàng hiếm Hắc Lâm' }
		},
		64: {
			mapId: 'BM28',
			text: { en: 'Map 25 (BM28) — Desert Rare Staves Shop', ja: '25章 (BM28) 砂漠 レア杖ショップ', vi: 'Chương 25 (BM28) — Cửa hàng Trượng hiếm Sa mạc' }
		}
	};

	let wtData = $state<WalkthroughData | null>(null);
	let items = $state<TrsItem[]>([]);
	let characters = $state<Character[]>([]);
	let classes = $state<TrsClass[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let relationships = $state<RelationshipsData | null>(null);
	let shopsData = $state<ShopsData | null>(null);
	let bm28Meta = $state<MapIndexEntry | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');
	let activeTab = $state<SecretTab>('secrets');

	let hoveredTreasureIdx = $state<number | null>(null);
	let pinnedTreasureIdx = $state<number | null>(null);
	let inspectedChar = $state<Character | null>(null);

	let activeTreasureIdx = $derived(hoveredTreasureIdx ?? pinnedTreasureIdx);

	onMount(async () => {
		try {
			const [wt, it, sh, ch, cl, sk, rel, mps] = await Promise.all([
				fetchData<WalkthroughData>('walkthrough.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<ShopsData>('shops.json'),
				fetchData<Character[]>('characters.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<RelationshipsData>('relationships.json'),
				fetchData<MapIndexEntry[]>('maps/index.json')
			]);
			wtData = wt;
			items = it;
			shopsData = sh;
			characters = ch;
			classes = cl;
			skills = sk;
			relationships = rel;
			bm28Meta = mps.find((m) => m.mapId.toUpperCase() === 'BM28') ?? null;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let itemMap = $derived(new Map(items.map((i) => [i.id, i])));
	let charMap = $derived(new Map(characters.map((c) => [c.id, c])));
	let classMap = $derived(new Map(classes.map((c) => [c.id, c])));
	let skillMap = $derived(new Map(skills.map((s) => [s.id, s])));

	let desertTreasures = $derived(wtData?.desertTreasures ?? []);
	let activeTreasure = $derived(
		activeTreasureIdx != null
			? (desertTreasures.find((d) => d.index === activeTreasureIdx) ?? null)
			: null
	);

	let secretShops = $derived.by(() => {
		if (!shopsData) return [];
		return shopsData.entries.filter((e) => Number(e.kind) === 3 || Number(e.sub) === 4);
	});

	function rewriteAssetUrlsInHtml(htmlStr: string, isAudit = false): string {
		let out = htmlStr
			.replace(/<div class="section-head">[\s\S]*?<\/div>/, '')
			.replace(/\bWellt\b/g, 'Welt')
			.replace(/\bKodda\s*\(Codha\)/gi, 'Codha')
			.replace(/\bCodha\s*\(Kodda\)/gi, 'Codha')
			.replace(/src="assets\/([^"]+)"/g, (_, p1) => `src="${assetUrl(`assets/${p1}`)}"`);

		if (!isAudit) {
			out = out
				.replace(/<details[^>]*id="sec-m25-treasures"[^>]*>[\s\S]*?<\/details>/, '')
				.replace(
					/<div class="vis-box">\s*<h3>Morse Tower 1F[\s\S]*?<\/h3>[\s\S]*?<\/figure>\s*<\/div>\s*<\/div>/,
					''
				)
				.replace(
					/<div class="vis-box">\s*<h3>Holmes[\s\S]*?Key Nodes[\s\S]*?<\/h3>[\s\S]*?<\/figure>\s*<\/div>\s*<\/div>/,
					''
				);
		}
		return out;
	}
</script>

<svelte:head>
	<title>{t('nav.secrets')} — {t('app.title')}</title>
</svelte:head>

<svelte:window
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			if (inspectedChar) inspectedChar = null;
			else if (pinnedTreasureIdx !== null) pinnedTreasureIdx = null;
		}
	}}
/>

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
					en: 'Secrets, Desert Treasures & Morse Tower',
					ja: '隠し要素・砂漠の財宝・モースの塔',
					vi: 'Bí mật, Kho báu Sa mạc & Tháp Morse'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'Interactive Map 25 buried treasures, missable recruitment chains (Leteena, Plum, Raffin), Party Splits 1–3, Morse Tower 1F–6F Revival Shrine, Secret Shops & Arenas, and ROM verification audit.',
					ja: '25章砂漠の埋蔵アイテムマップ、取り返しのつかない加入条件（レティーナ・プラム・ラフィン）、3回の部隊編成、モースの塔1F〜6F、秘密の店、ROM監査資料。',
					vi: 'Bản đồ tương tác 10 kho báu sa mạc Chương 25, chuỗi thu phục (Leteena, Plum, Raffin), Chia quân 1–3, Tháp Morse 1F–6F, Cửa hàng bí mật & Hồ sơ kiểm toán ROM.'
				})}
			</p>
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
			<span>{loc({ en: 'Desert Treasures & Secrets', ja: '砂漠の財宝・隠し要素', vi: 'Kho báu & Bí mật' })}</span>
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
				<!-- Interactive Map 25 (BM28) — All 10 Buried Desert Treasures -->
				{#if desertTreasures.length > 0}
					{@const tilesX = bm28Meta?.tilesX ?? 26}
					{@const tilesY = bm28Meta?.tilesY ?? 24}
					{@const pixW = bm28Meta?.pixelWidth ?? 624}
					{@const pixH = bm28Meta?.pixelHeight ?? 480}
					<section class="trs-scroll-frame space-y-4 p-5 sm:p-6">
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
													<span
														class="pointer-events-none absolute -inset-2 animate-ping rounded-full bg-[#fde047]/70"
													></span>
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

				<!-- Key Missable & Chain Characters Strip (Clickable Status Sheets) -->
				{#if characters.length > 0}
					<section class="trs-card space-y-3 p-5">
						<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-2.5">
							<div class="flex items-center gap-2">
								<Users class="size-4 text-trs-gold-strong" aria-hidden="true" />
								<h2 class="font-display text-base font-bold text-trs-heading">
									{loc({
										en: 'Key Missable & Event Characters',
										ja: '主要な分岐・限定加入キャラクター',
										vi: 'Nhân vật Sự kiện & Chia quân Quan trọng'
									})}
								</h2>
							</div>
							<span class="text-xs text-trs-muted">{t('status.clickDetails')}</span>
						</div>

						<div class="grid grid-cols-1 gap-3 lg:grid-cols-3">
							{#each keyCharacterGroups as grp (grp.title.en)}
								<div class="rounded-lg border border-trs-border bg-trs-surface-alt/70 p-3">
									<div class="mb-2 text-[11px] font-bold tracking-wider text-trs-heading uppercase">
										{loc(grp.title)}
									</div>
									<div class="flex flex-wrap gap-1.5">
										{#each grp.charIds as cid (cid)}
											{@const ch = charMap.get(cid)}
											{#if ch}
												<button
													type="button"
													onclick={() => (inspectedChar = ch)}
													class="flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-2 py-1 text-xs font-semibold text-trs-ink transition hover:border-trs-gold hover:bg-trs-gold-soft/50"
												>
													<PortraitBox
														portraitId={ch.portraitId}
														portraitPath={ch.portraitPath ?? ch.portraits?.[0]?.path ?? null}
														alt={loc(ch.name)}
														size="sm"
														transparentBg={true}
														tone={ch.isPlayable ? 'ally' : 'gold'}
														class="size-7!"
													/>
													<span>{loc(ch.name)}</span>
												</button>
											{/if}
										{/each}
									</div>
								</div>
							{/each}
						</div>
					</section>
				{/if}

				<!-- Detailed Secrets A-G Reference -->
				<section class="trs-card p-5 sm:p-6">
					<div class="prose-trs overflow-x-auto">
						{@html rewriteAssetUrlsInHtml(wtData.secretsHtml)}
					</div>
				</section>
			</div>
		{:else if activeTab === 'morse'}
			<div class="space-y-6">
				<!-- Plain-Language Overview Cards -->
				<section class="grid grid-cols-1 gap-4 lg:grid-cols-2">
					<div class="trs-card space-y-2 p-5">
						<div class="flex items-center gap-2">
							<TowerControl class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-base font-bold text-trs-heading">
								{t('secrets.morseGuideTitle')}
							</h2>
						</div>
						<p class="text-sm leading-relaxed text-trs-ink">{t('secrets.morseGuideBody')}</p>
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

				<!-- World Map / Skirmishes / Morse Notes (Plain Human Language) -->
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
								en: 'Guild Key sources: Hidden sand tile on Map 9 (BM90) with Narsus, or forge Thief Sword + Bridge Key at Ligria.',
								ja: 'ギルドの鍵入手: 第9章BM90の砂地（ナルサス）、またはリグリア鍛冶でシーフソード＋跳ね橋の鍵を合成。',
								vi: 'Cách lấy Guild Key: Ô cát ẩn ở Chương 9 (BM90) bằng Narsus, hoặc rèn Thief Sword + Bridge Key tại Ligria.'
							})}
						</p>
					</div>

					<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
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

								<div class="divide-y divide-trs-border rounded-lg border border-trs-border bg-trs-surface">
									{#each sh.items as itemId}
										{@const it = itemMap.get(itemId)}
										<div class="flex items-center justify-between gap-2 px-3 py-2 text-xs">
											<a
												href="{base}/database/?tab={it?.itemGroup === 'weapon' ? 'weapons' : 'items'}&q={encodeURIComponent(it ? loc(it.name) : '')}"
												class="flex min-w-0 items-center gap-2 font-semibold text-trs-heading hover:underline"
											>
												{#if it?.artworkPath}
													<img
														src={assetUrl(it.artworkPath)}
														alt={loc(it.name)}
														loading="lazy"
														class="pixelated size-6 shrink-0 rounded border border-trs-border bg-[#efe4c2] object-contain"
													/>
												{:else if it}
													<span
														class="pixelated inline-block shrink-0 rounded border border-trs-border bg-[#efe4c2]"
														style={spriteIconStyle(itemIconIndex(it), 1)}
													></span>
												{/if}
												<span class="truncate">{it ? loc(it.name) : '—'}</span>
											</a>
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
					{@html rewriteAssetUrlsInHtml(wtData.auditHtml, true)}
				</div>
			</section>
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
		<div class="relative z-10 max-h-[92vh] w-full max-w-5xl overflow-y-auto">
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
