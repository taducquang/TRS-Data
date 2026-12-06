<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		Anchor,
		Building2,
		ChevronRight,
		Compass,
		Crown,
		ExternalLink,
		Eye,
		EyeOff,
		Flag,
		Globe,
		Home,
		Landmark,
		Layers,
		Lock,
		MapPin,
		Mountain,
		Shield,
		Sparkles,
		TowerControl,
		Users
	} from 'lucide-svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import type {
		Character,
		FactionEntry,
		RegionPlaceKind,
		RegionsData,
		RelationshipsData,
		TrsClass,
		TrsItem,
		TrsSkill
	} from '$lib/types';

	let regionsData = $state<RegionsData | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

	let selectedRegionId = $state('welt');
	let showRegionOverlay = $state(true);
	let showAllOverlays = $state(false);
	let showPins = $state(true);
	let showRegionFacts = $state(false);

	let hoveredPlaceId = $state<string | null>(null);
	let pinnedPlaceId = $state<string | null>(null);

	let charMap = $state<Map<number, Character>>(new Map());
	let classMap = $state<Map<number, TrsClass>>(new Map());
	let itemMap = $state<Map<number, TrsItem>>(new Map());
	let skillMap = $state<Map<number, TrsSkill>>(new Map());
	let relationships = $state<RelationshipsData | null>(null);
	let inspectedChar = $state<Character | null>(null);
	let roleFilter = $state<'all' | 'playable' | 'boss' | 'npc'>('all');

	function applyHashFromLocation() {
		const raw = readHash();
		if (!raw || !regionsData) return;
		const normalized = raw === 'wellt' ? 'welt' : raw;
		const match = regionsData.regions.find((r) => r.id === normalized);
		if (match) {
			selectedRegionId = match.id;
			roleFilter = 'all';
			hoveredPlaceId = null;
			pinnedPlaceId = null;
		}
	}

	function selectRegion(id: string) {
		selectedRegionId = id;
		roleFilter = 'all';
		hoveredPlaceId = null;
		pinnedPlaceId = null;
		pushHash(id);
	}

	onMount(async () => {
		try {
			const [reg, chars, classes, items, skills, rels] = await Promise.all([
				fetchData<RegionsData>('regions.json'),
				fetchData<Character[]>('characters.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<RelationshipsData>('relationships.json')
			]);
			regionsData = reg;
			charMap = new Map(chars.map((c) => [c.id, c]));
			classMap = new Map(classes.map((c) => [c.id, c]));
			itemMap = new Map(items.map((i) => [i.id, i]));
			skillMap = new Map(skills.map((s) => [s.id, s]));
			relationships = rels;
			if (reg.regions.length > 0) {
				selectedRegionId = reg.regions[0].id;
			}
			applyHashFromLocation();
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let factionMap = $derived(
		new Map<string, FactionEntry>((regionsData?.factions ?? []).map((f) => [f.id, f]))
	);

	let selectedRegion = $derived(
		regionsData?.regions.find((r) => r.id === selectedRegionId) ?? regionsData?.regions[0] ?? null
	);

	let regionCharacters = $derived.by(() => {
		if (!selectedRegion?.characterIds) return [] as Character[];
		const list: Character[] = [];
		for (const cid of selectedRegion.characterIds) {
			const ch = charMap.get(cid);
			if (ch && (ch.rosterGroup === 'playable' || ch.rosterGroup === 'boss' || ch.rosterGroup === 'npc')) {
				list.push(ch);
			}
		}
		return list;
	});

	let roleCounts = $derived.by(() => ({
		all: regionCharacters.length,
		playable: regionCharacters.filter((c) => c.rosterGroup === 'playable').length,
		boss: regionCharacters.filter((c) => c.rosterGroup === 'boss').length,
		npc: regionCharacters.filter((c) => c.rosterGroup === 'npc').length
	}));

	let filteredRegionCharacters = $derived(
		roleFilter === 'all'
			? regionCharacters
			: regionCharacters.filter((c) => c.rosterGroup === roleFilter)
	);

	let regionPlaces = $derived(selectedRegion?.places ?? []);
	let regionViewport = $derived(selectedRegion?.viewport ?? { x: 0, y: 0, w: 100, h: 100 });
	let mapPlaces = $derived(regionPlaces.filter((p) => p.x != null && p.y != null));
	let activePlaceId = $derived(hoveredPlaceId ?? pinnedPlaceId);
	let activePlace = $derived(
		activePlaceId ? (regionPlaces.find((p) => p.id === activePlaceId) ?? null) : null
	);
	let accessiblePlacesCount = $derived(regionPlaces.filter((p) => p.accessible).length);
	let inaccessiblePlacesCount = $derived(regionPlaces.filter((p) => !p.accessible).length);

	function overlayMaskPath(overlayPath: string): string {
		return overlayPath.replace(/\.webp$/i, 'R.webp');
	}

	function resolveFaction(factionId: string): FactionEntry | null {
		return factionMap.get(factionId) ?? null;
	}

	function placeKindLabel(kind: RegionPlaceKind): string {
		switch (kind) {
			case 'capital':
				return loc({ en: 'Capital', ja: '王都・要塞', vi: 'Kinh đô' });
			case 'city':
				return loc({ en: 'City', ja: '都市', vi: 'Thành thị' });
			case 'town':
				return loc({ en: 'Town', ja: '町・村', vi: 'Thị trấn' });
			case 'port':
				return loc({ en: 'Port', ja: '港', vi: 'Bến cảng' });
			case 'fort':
				return loc({ en: 'Fort', ja: '砦', vi: 'Pháo đài' });
			case 'shrine':
				return loc({ en: 'Shrine', ja: '神殿・塔', vi: 'Thần điện' });
			case 'wilds':
				return loc({ en: 'Wilds', ja: '戦場・洞窟', vi: 'Địa hình' });
		}
	}

	function shortPlaceName(name: string): string {
		let s = name.replace(/\s*[（(][^()（）]*[)）]\s*/g, '').trim();
		if (s.length > 20 && s.includes(' & ')) {
			s = s.split(' & ')[0].trim();
		} else if (s.length > 16 && s.includes('・')) {
			s = s.split('・')[0].trim();
		}
		return s;
	}

	function charRoleBadge(ch: Character): { label: string; cls: string } {
		if (ch.rosterGroup === 'playable') {
			return {
				label: loc({ en: 'Hero', ja: '仲間', vi: 'Tướng' }),
				cls: 'border-[#2f6f44]/40 bg-[#e2f0e5] text-[#1f5130]'
			};
		}
		if (ch.rosterGroup === 'boss') {
			return {
				label: loc({ en: 'Boss', ja: 'ボス', vi: 'Trùm' }),
				cls: 'border-trs-crimson/40 bg-[#f6e0dc] text-trs-crimson'
			};
		}
		return {
			label: loc({ en: 'NPC', ja: 'NPC', vi: 'NPC' }),
			cls: 'border-trs-gold/60 bg-trs-gold-soft text-trs-heading'
		};
	}
</script>

<svelte:window
	onhashchange={applyHashFromLocation}
	onkeydown={(e) => {
		if (e.key === 'Escape' && inspectedChar) {
			inspectedChar = null;
		}
	}}
/>

<svelte:head>
	<title>{t('nav.regions')} — {t('app.title')}</title>
</svelte:head>

<div class="space-y-8">
	<!-- Page Heading -->
	<div class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between">
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.regions')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{loc({
					en: 'Lieberia World Map, Regions & Factions',
					ja: 'リーベリア大陸・地域と勢力図鑑',
					vi: 'Bản đồ Lieberia, Vùng đất & Phe phái'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'Interactive continent map with toggleable region highlights, clickable realm pins, and kingdoms & factions lore.',
					ja: 'リーベリア大陸全図に各地域のハイライト表示、クリック可能な領地ピン、王国・勢力解説を収録。',
					vi: 'Bản đồ lục địa Lieberia với lớp phủ vùng bật/tắt được, điểm mốc các vương quốc và thông tin phe phái.'
				})}
			</p>
		</div>

		<!-- Map Layer Controls -->
		<div class="flex flex-wrap items-center gap-2">
			<button
				type="button"
				onclick={() => (showRegionOverlay = !showRegionOverlay)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showRegionOverlay
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				<Layers class="size-3.5" aria-hidden="true" />
				<span>
					{loc({
						en: 'Active Region Overlay',
						ja: '選択地域ハイライト',
						vi: 'Lớp phủ vùng đang chọn'
					})}
				</span>
			</button>
			<button
				type="button"
				onclick={() => (showAllOverlays = !showAllOverlays)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showAllOverlays
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				<Globe class="size-3.5" aria-hidden="true" />
				<span>
					{loc({ en: 'All Region Overlays', ja: '全地域ハイライト', vi: 'Tất cả lớp phủ vùng' })}
				</span>
			</button>
			<button
				type="button"
				onclick={() => (showPins = !showPins)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showPins
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				{#if showPins}
					<Eye class="size-3.5" aria-hidden="true" />
				{:else}
					<EyeOff class="size-3.5" aria-hidden="true" />
				{/if}
				<span>{loc({ en: 'Region Pins', ja: '地域ピン', vi: 'Đánh dấu vùng' })}</span>
			</button>
		</div>
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if regionsData}
		<!-- Interactive World Map + Selected Region Inspector -->
		<section class="grid grid-cols-1 items-start gap-6 xl:grid-cols-12">
			<!-- World Map Canvas -->
			<div class="trs-scroll-frame overflow-hidden xl:sticky xl:top-20 xl:col-span-8">
				<div class="flex items-center justify-between border-b border-trs-border bg-trs-surface-alt px-4 py-3">
					<div class="flex items-center gap-2">
						<Compass class="size-4 text-trs-gold-strong" aria-hidden="true" />
						<span class="font-display text-sm font-bold text-trs-heading">
							{loc({
								en: 'Continent of Lieberia',
								ja: 'リーベリア大陸',
								vi: 'Lục địa Lieberia'
							})}
						</span>
					</div>
				</div>

				<div class="relative aspect-4/3 w-full overflow-hidden bg-[#dfd3ae]">
					<img
						src={assetUrl('world/world_map.webp')}
						alt="Continent of Lieberia"
						class="pixelated h-full w-full object-contain"
					/>

					{#if showAllOverlays}
						{#each regionsData.regions as reg (reg.id)}
							<img
								src={assetUrl(overlayMaskPath(reg.overlay))}
								alt=""
								aria-hidden="true"
								class="pixelated pointer-events-none absolute inset-0 h-full w-full object-contain opacity-65"
							/>
						{/each}
					{:else if showRegionOverlay && selectedRegion}
						<img
							src={assetUrl(overlayMaskPath(selectedRegion.overlay))}
							alt=""
							aria-hidden="true"
							class="pixelated pointer-events-none absolute inset-0 h-full w-full object-contain opacity-85 transition-opacity"
						/>
					{/if}

					{#if showPins}
						{#each regionsData.regions as reg (reg.id)}
							{@const isActive = reg.id === selectedRegion?.id}
							<button
								type="button"
								onclick={() => selectRegion(reg.id)}
								style="left: {reg.x}%; top: {reg.y}%;"
								class="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none"
								aria-label={loc(reg.name)}
							>
								<span
									class="flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-bold shadow-md transition {isActive
										? 'scale-110 border-[#2c2010] bg-[#c89a3c] text-[#2b1e10] ring-4 ring-[#c89a3c]/40'
										: 'border-[#8f7a3e] bg-[#faf5e8]/95 text-[#2b1e10] hover:scale-105 hover:border-[#6e440c] hover:bg-[#eee4c4]'}"
								>
									<MapPin class="size-3 shrink-0" aria-hidden="true" />
									<span class="whitespace-nowrap">{loc(reg.name)}</span>
								</span>
							</button>
						{/each}
					{/if}
				</div>
			</div>

			<!-- Selected Region Detail & Quick Region List -->
			<div class="space-y-4 xl:col-span-4">
				{#if selectedRegion}
					{@const fac = resolveFaction(selectedRegion.factionId)}
					<div class="trs-scroll-frame overflow-hidden">
						<div class="border-b border-trs-border bg-trs-surface-alt p-4">
							<div class="flex items-center justify-between gap-2">
								<span class="rounded-full bg-trs-gold-soft px-2.5 py-0.5 font-mono text-[11px] font-bold text-trs-heading">
									{selectedRegion.chapters}
								</span>
								{#if selectedRegion.facts && selectedRegion.facts.length > 0}
									<button
										type="button"
										onclick={() => (showRegionFacts = !showRegionFacts)}
										class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink transition hover:border-trs-gold {showRegionFacts
											? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
											: ''}"
									>
										<Sparkles class="size-3 text-trs-gold-strong" aria-hidden="true" />
										<span>
											{showRegionFacts
												? loc({ en: 'Hide Region Facts', ja: '地域解説を隠す', vi: 'Ẩn sự thật vùng' })
												: loc({ en: 'Show Region Facts', ja: '地域解説を表示', vi: 'Xem sự thật vùng' })}
										</span>
									</button>
								{/if}
							</div>
							<h2 class="mt-2 font-display text-xl font-bold text-trs-heading">
								{loc(selectedRegion.name)}
							</h2>
						</div>

						<div class="space-y-3 p-4">
							<p class="text-sm leading-relaxed text-trs-ink">{loc(selectedRegion.summary)}</p>

							{#if fac}
								<div class="trs-scroll-inset p-3">
									<div class="flex items-center gap-2">
										<span
											class="size-3 rounded-full"
											style="background-color: {fac.color}"
										></span>
										<span class="text-xs font-bold text-trs-heading">{loc(fac.name)}</span>
									</div>
									<div class="mt-2 flex flex-wrap items-center gap-1.5">
										<span class="text-[11px] text-trs-muted">
											{loc({ en: 'Leaders:', ja: '指導者:', vi: 'Thủ lĩnh:' })}
										</span>
										{#each fac.leaderIds ?? [] as lid (lid)}
											{@const leaderChar = charMap.get(lid)}
											{#if leaderChar}
												{@const lp = leaderChar.portraitPath ?? leaderChar.portraits?.[0]?.path ?? null}
												<button
													type="button"
													onclick={() => (inspectedChar = leaderChar)}
													class="inline-flex items-center gap-1.5 rounded-full border border-trs-border bg-trs-surface px-1.5 py-0.5 text-[11px] font-semibold text-trs-heading hover:border-trs-gold"
												>
													<PortraitBox
														portraitId={leaderChar.portraitId}
														portraitPath={lp}
														alt={loc(leaderChar.name)}
														size="xs"
														transparentBg={Boolean((lp ?? '').includes('portraits_bf'))}
														tone={leaderChar.rosterGroup === 'boss'
															? 'boss'
															: leaderChar.isPlayable
																? 'ally'
																: 'gold'}
													/>
													<span>{loc(leaderChar.name)}</span>
												</button>
											{/if}
										{/each}
									</div>
								</div>
							{/if}

							{#if showRegionFacts && selectedRegion.facts && selectedRegion.facts.length > 0}
								<div class="space-y-2 rounded-lg border border-[#c89a3c]/50 bg-[#fdf6e2]/90 p-3">
									<div class="flex items-center gap-1.5 text-[11px] font-bold tracking-wide text-[#6e440c] uppercase">
										<Sparkles class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
										<span>
											{loc({
												en: 'Region Lore & Facts',
												ja: '地域の豆知識・歴史背景',
												vi: 'Sự thật & Lịch sử Vùng'
											})}
										</span>
									</div>
									<ul class="list-disc space-y-1.5 pl-4 text-xs leading-relaxed text-trs-ink">
										{#each selectedRegion.facts as fact}
											<li>{loc(fact)}</li>
										{/each}
									</ul>
								</div>
							{/if}
						</div>
					</div>
				{/if}

				<!-- Region Selector List -->
				<div class="trs-card p-3">
					<h3 class="mb-2 px-1 font-display text-xs font-bold tracking-wider text-trs-muted uppercase">
						{loc({ en: '9 Regions of Lieberia', ja: 'リーベリア9地域', vi: '9 Vùng đất Lieberia' })}
					</h3>
					<div class="grid grid-cols-1 gap-1.5 sm:grid-cols-2 xl:grid-cols-1">
						{#each regionsData.regions as reg (reg.id)}
							<button
								type="button"
								onclick={() => selectRegion(reg.id)}
								class="flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left text-xs transition {selectedRegion?.id ===
								reg.id
									? 'border-trs-gold bg-trs-gold-soft font-bold text-trs-heading'
									: 'border-trs-border/70 bg-trs-surface hover:border-trs-gold/60'}"
							>
								<span class="truncate">{loc(reg.name)}</span>
								<span class="shrink-0 font-mono text-[10px] text-trs-muted">{reg.chapters}</span>
							</button>
						{/each}
					</div>
				</div>
			</div>
		</section>

		{#if selectedRegion}
			<!-- Centered Region Map with Tight Place Icon Pins + Places List Directly Below -->
			<section class="space-y-6">
				<!-- Centered Zoomed Region Map -->
				<div class="trs-scroll-frame mx-auto w-full max-w-4xl overflow-hidden">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt px-4 py-3">
						<div class="flex items-center gap-2">
							<Compass class="size-4 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-sm font-bold tracking-wider text-trs-heading uppercase">
								{loc(selectedRegion.name)} — {loc({
									en: 'Region Map',
									ja: '地域マップ',
									vi: 'Bản đồ Vùng'
								})}
							</h2>
						</div>
						<span class="text-[11px] font-medium text-trs-muted">
							{mapPlaces.length} {loc({ en: 'mapped landmarks', ja: '拠点ピン', vi: 'địa danh trên bản đồ' })}
						</span>
					</div>

					<div class="bg-[#dfd3ae] p-3">
						<div
							class="relative w-full overflow-hidden rounded-lg border border-[#8f7a3e] bg-[#2b1e10] shadow-inner"
							style="aspect-ratio: {regionViewport.w * 4} / {regionViewport.h * 3};"
						>
							<img
								src={assetUrl('world/world_map.webp')}
								alt="{loc(selectedRegion.name)} Region Map"
								class="pixelated pointer-events-none absolute max-w-none select-none"
								style="width: {(100 / regionViewport.w) * 100}%; height: {(100 / regionViewport.h) * 100}%; left: {(-regionViewport.x / regionViewport.w) * 100}%; top: {(-regionViewport.y / regionViewport.h) * 100}%;"
							/>

							{#each mapPlaces as place (place.id)}
								{@const px = place.x ?? 50}
								{@const py = place.y ?? 50}
								{@const leftPct = ((px - regionViewport.x) / regionViewport.w) * 100}
								{@const topPct = ((py - regionViewport.y) / regionViewport.h) * 100}
								{@const isActive = activePlaceId === place.id}
								<button
									type="button"
									aria-label={loc(place.name)}
									onmouseenter={() => (hoveredPlaceId = place.id)}
									onmouseleave={() => {
										if (hoveredPlaceId === place.id) hoveredPlaceId = null;
									}}
									onfocus={() => (hoveredPlaceId = place.id)}
									onblur={() => {
										if (hoveredPlaceId === place.id) hoveredPlaceId = null;
									}}
									onclick={() =>
										(pinnedPlaceId = pinnedPlaceId === place.id ? null : place.id)}
									style="left: {leftPct}%; top: {topPct}%;"
									class="group absolute z-20 flex -translate-x-1/2 -translate-y-1/2 flex-col items-center focus:outline-none"
								>
									<span
										class="inline-flex size-7 shrink-0 items-center justify-center rounded-full border shadow-lg transition-all {place.accessible
											? isActive
												? 'scale-125 border-[#2b1e10] bg-[#c89a3c] text-[#2b1e10] ring-4 ring-[#fde68a]/70'
												: 'border-[#2c2010] bg-[#faf5e8]/95 text-[#6e440c] hover:scale-110 hover:bg-[#f6e8c2]'
											: isActive
												? 'scale-125 border-dashed border-[#9e2a2b] bg-[#f6e0dc] text-[#9e2a2b] ring-4 ring-[#fca5a5]/60'
												: 'border-dashed border-[#9e2a2b] bg-[#fdf2f0]/95 text-[#9e2a2b] hover:scale-110'}"
									>
										{#if place.id === 'isla_morse'}
											<TowerControl class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'capital'}
											<Crown class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'city'}
											<Building2 class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'town'}
											<Home class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'port'}
											<Anchor class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'fort'}
											<Shield class="size-3.5" aria-hidden="true" />
										{:else if place.kind === 'shrine'}
											<Landmark class="size-3.5" aria-hidden="true" />
										{:else}
											<Mountain class="size-3.5" aria-hidden="true" />
										{/if}
									</span>
									<span
										class="pointer-events-none mt-1 hidden max-w-[140px] truncate rounded border border-[#8f7a3e] bg-[#2b1e10]/90 px-1.5 py-0.5 text-[10px] font-bold text-[#faf5e8] shadow sm:inline-block {isActive
											? 'ring-1 ring-[#c89a3c]'
											: ''}"
									>
										{shortPlaceName(loc(place.name))}
									</span>
								</button>
							{/each}

							{#if activePlace && activePlace.x != null && activePlace.y != null}
								{@const tipLeft = ((activePlace.x - regionViewport.x) / regionViewport.w) * 100}
								{@const tipTop = ((activePlace.y - regionViewport.y) / regionViewport.h) * 100}
								<div
									class="pointer-events-none absolute z-30 max-w-[240px] -translate-x-1/2 rounded-lg border border-[#8f7a3e] bg-[#faf5e8]/95 px-2.5 py-1.5 text-xs shadow-xl {tipTop <
									28
										? 'translate-y-7'
										: '-translate-y-[calc(100%+20px)]'}"
									style="left: {Math.min(78, Math.max(22, tipLeft))}%; top: {tipTop}%;"
								>
									<div class="flex items-center gap-1.5">
										<span class="rounded bg-[#eee4c4] px-1 py-0.5 text-[9px] font-bold uppercase text-[#6e440c]">
											{placeKindLabel(activePlace.kind)}
										</span>
										{#if activePlace.mapId}
											<span class="font-mono text-[10px] font-bold text-[#1d754e]">
												{activePlace.mapId}
											</span>
										{:else}
											<span class="text-[10px] font-bold text-[#9e2a2b]">
												{loc({ en: 'Unfinished Story', ja: '未開放', vi: 'Chưa thể tới' })}
											</span>
										{/if}
									</div>
									<div class="mt-0.5 font-bold leading-snug text-trs-heading">
										{loc(activePlace.name)}
									</div>
								</div>
							{/if}
						</div>

						<!-- Map Icon Legend -->
						<div class="mt-2.5 flex flex-wrap items-center justify-center gap-x-3 gap-y-1.5 rounded-lg border border-trs-border/70 bg-trs-surface/90 px-3 py-2 text-[11px] font-medium text-trs-ink">
							<span class="inline-flex items-center gap-1"><Crown class="size-3 text-[#6e440c]" /> {placeKindLabel('capital')}</span>
							<span class="inline-flex items-center gap-1"><Building2 class="size-3 text-[#6e440c]" /> {placeKindLabel('city')}</span>
							<span class="inline-flex items-center gap-1"><Home class="size-3 text-[#6e440c]" /> {placeKindLabel('town')}</span>
							<span class="inline-flex items-center gap-1"><Anchor class="size-3 text-[#6e440c]" /> {placeKindLabel('port')}</span>
							<span class="inline-flex items-center gap-1"><Shield class="size-3 text-[#6e440c]" /> {placeKindLabel('fort')}</span>
							<span class="inline-flex items-center gap-1"><Landmark class="size-3 text-[#6e440c]" /> {placeKindLabel('shrine')}</span>
							<span class="inline-flex items-center gap-1"><Mountain class="size-3 text-[#6e440c]" /> {placeKindLabel('wilds')}</span>
							<span class="inline-flex items-center gap-1 text-[#9e2a2b]"><Lock class="size-3" /> {loc({ en: 'Unfinished Story', ja: '未開放', vi: 'Chưa thể tới' })}</span>
						</div>
					</div>
				</div>

				<!-- Places (Cities, Towns, Forts & Unfinished-Story Areas) Below Region Map -->
				<div class="trs-card space-y-4 p-5">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div class="flex items-center gap-2">
							<MapPin class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Places',
									ja: '場所・都市一覧',
									vi: 'Các Địa điểm'
								})}
							</h2>
						</div>
						<div class="flex flex-wrap items-center gap-1.5 text-[11px] font-semibold">
							<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-trs-heading">
								{accessiblePlacesCount} {loc({ en: 'Accessible', ja: '訪問可能', vi: 'Khả dụng' })}
							</span>
							{#if inaccessiblePlacesCount > 0}
								<span class="rounded-full border border-trs-crimson/40 bg-[#f6e0dc] px-2 py-0.5 text-trs-crimson">
									{inaccessiblePlacesCount} {loc({ en: 'Unfinished Story', ja: '未開放', vi: 'Chưa thể tới' })}
								</span>
							{/if}
						</div>
					</div>

					{#if inaccessiblePlacesCount > 0}
						<div class="flex items-start gap-2 rounded-lg border border-dashed border-trs-crimson/40 bg-[#f3e3ca]/80 p-3 text-xs leading-relaxed text-trs-ink">
							<Lock class="mt-0.5 size-3.5 shrink-0 text-trs-crimson" aria-hidden="true" />
							<span>
								{loc({
									en: 'Places marked Inaccessible belong to cut multi-route tales (such as Theo, Cyril, and Sennet routes in MG1_GMCHAP01), pre-war ruins (such as Norzelia and Lazeria), or unreferenced ROM maps.',
									ja: '「未開放」の場所は、開戦前に滅びた都市（ノルゼリアやラゼリア等）、開発中に削減されたルート（MG1_GMCHAP01 の未実装編）、または未使用マップです。',
									vi: 'Các địa danh đánh dấu "Chưa thể tới" là vùng bị tàn phá trước chiến tranh (như Norzelia, Lazeria), tuyến truyện bị cắt (MG1_GMCHAP01) hoặc bản đồ ROM chưa hoàn thiện.'
								})}
							</span>
						</div>
					{/if}

					<div class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
						{#each regionPlaces as place (place.id)}
							{@const isHighlighted = activePlaceId === place.id}
							<div
								role="button"
								onmouseenter={() => (hoveredPlaceId = place.id)}
								onmouseleave={() => {
									if (hoveredPlaceId === place.id) hoveredPlaceId = null;
								}}
								onclick={() => (pinnedPlaceId = pinnedPlaceId === place.id ? null : place.id)}
								onkeydown={(e) => {
									if (e.key === 'Enter' || e.key === ' ') {
										e.preventDefault();
										pinnedPlaceId = pinnedPlaceId === place.id ? null : place.id;
									}
								}}
								tabindex="0"
								class="flex cursor-pointer flex-col justify-between gap-2 rounded-lg border p-3 transition {place.accessible
									? isHighlighted
										? 'border-trs-gold bg-trs-gold-soft/50 ring-2 ring-trs-gold/40'
										: 'border-trs-border/80 bg-trs-surface-alt/70 hover:border-trs-gold'
									: isHighlighted
										? 'border-dashed border-trs-crimson bg-[#f6e0dc]/70 ring-2 ring-trs-crimson/30'
										: 'border-dashed border-trs-crimson/40 bg-[#f1e1c6]/70'}"
							>
								<div>
									<div class="flex flex-wrap items-start justify-between gap-2">
										<div class="flex flex-wrap items-center gap-1.5">
											<span class="inline-flex items-center gap-1 rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 text-[10px] font-bold uppercase text-trs-muted">
												{#if place.id === 'isla_morse'}
													<TowerControl class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'capital'}
													<Crown class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'city'}
													<Building2 class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'town'}
													<Home class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'port'}
													<Anchor class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'fort'}
													<Shield class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else if place.kind === 'shrine'}
													<Landmark class="size-3 text-[#6e440c]" aria-hidden="true" />
												{:else}
													<Mountain class="size-3 text-[#6e440c]" aria-hidden="true" />
												{/if}
												{placeKindLabel(place.kind)}
											</span>
											<h3 class="text-sm font-bold text-trs-heading">{loc(place.name)}</h3>
										</div>

										{#if place.accessible && place.mapId}
											<a
												href="{base}/maps/?id={place.mapId}"
												onclick={(e) => e.stopPropagation()}
												class="inline-flex shrink-0 items-center gap-1 rounded border border-trs-gold/70 bg-trs-gold-soft px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading hover:bg-trs-gold/30"
											>
												<span>{place.mapId}</span>
												<ExternalLink class="size-3" aria-hidden="true" />
											</a>
										{:else if !place.accessible}
											<span class="inline-flex shrink-0 items-center gap-1 rounded border border-trs-crimson/40 bg-[#f6e0dc] px-2 py-0.5 text-[10px] font-bold text-trs-crimson">
												<Lock class="size-3" aria-hidden="true" />
												{loc({
													en: 'Inaccessible',
													ja: '進入不可',
													vi: 'Chưa thể tới'
												})}
											</span>
										{/if}
									</div>
									<p class="mt-1.5 text-xs leading-relaxed text-trs-muted">{loc(place.note)}</p>
								</div>

								{#if place.fact}
									<div class="flex items-start gap-1.5 rounded border border-[#c89a3c]/40 bg-[#fdf6e2]/90 px-2.5 py-1.5 text-[11px] leading-snug text-trs-ink">
										<Sparkles class="mt-0.5 size-3 shrink-0 text-trs-gold-strong" aria-hidden="true" />
										<span>{loc(place.fact)}</span>
									</div>
								{/if}
							</div>
						{/each}
					</div>
				</div>
			</section>

			<!-- Regional Characters Showcase (Heroes, Bosses & NPCs Only) -->
			<section class="trs-card space-y-4 p-5">
				<div class="flex flex-wrap items-center justify-between gap-3 border-b border-trs-border pb-3">
					<div class="flex items-center gap-2">
						<Users class="size-5 text-trs-gold-strong" aria-hidden="true" />
						<h2 class="font-display text-lg font-bold text-trs-heading">
							{loc({
								en: 'Characters of this Region',
								ja: 'この地域の登場人物',
								vi: 'Nhân vật thuộc vùng này'
							})}
						</h2>
					</div>

					<!-- Role Filter Pills (Heroes / Bosses / NPCs Only) -->
					<div class="flex flex-wrap items-center gap-1.5">
						{#each [
							{ id: 'all' as const, label: loc({ en: 'All', ja: '全員', vi: 'Tất cả' }), count: roleCounts.all },
							{ id: 'playable' as const, label: loc({ en: 'Heroes', ja: '仲間', vi: 'Tướng' }), count: roleCounts.playable },
							{ id: 'boss' as const, label: loc({ en: 'Bosses', ja: 'ボス', vi: 'Trùm' }), count: roleCounts.boss },
							{ id: 'npc' as const, label: loc({ en: 'NPCs', ja: 'NPC', vi: 'NPC' }), count: roleCounts.npc }
						] as tab (tab.id)}
							<button
								type="button"
								onclick={() => (roleFilter = tab.id)}
								class="rounded-full border px-2.5 py-0.5 text-xs font-semibold transition {roleFilter === tab.id
									? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
									: 'border-trs-border bg-trs-surface text-trs-muted hover:border-trs-gold/60'}"
							>
								{tab.label} ({tab.count})
							</button>
						{/each}
					</div>
				</div>

				{#if filteredRegionCharacters.length === 0}
					<div class="rounded-lg border border-trs-border/60 bg-trs-surface-alt/50 p-6 text-center text-sm text-trs-muted">
						{loc({
							en: 'No characters in this category for the selected region.',
							ja: 'この地域の該当区分にキャラクターは登録されていません。',
							vi: 'Không có nhân vật nào trong nhóm này tại vùng đất đã chọn.'
						})}
					</div>
				{:else}
					<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
						{#each filteredRegionCharacters as ch (ch.id)}
							{@const badge = charRoleBadge(ch)}
							{@const pPath = ch.portraitPath ?? ch.portraits?.[0]?.path ?? null}
							{@const subLabel = ch.titles?.[0]
								? loc(ch.titles[0])
								: ch.defaultClassId != null && classMap.get(ch.defaultClassId)
									? loc(classMap.get(ch.defaultClassId)!.name)
									: ''}
							{@const joinText = ch.joinInfo?.text
								? loc(ch.joinInfo.text)
								: ch.lore?.origin
									? loc(ch.lore.origin)
									: ''}
							<button
								type="button"
								onclick={() => (inspectedChar = ch)}
								class="group flex items-center gap-3 rounded-lg border border-trs-border/80 bg-trs-surface-alt/70 p-2.5 text-left transition hover:border-trs-gold hover:bg-trs-gold-soft/40"
							>
								<PortraitBox
									portraitId={ch.portraitId}
									portraitPath={pPath}
									alt={loc(ch.name)}
									size="sm"
									transparentBg={Boolean((pPath ?? '').includes('portraits_bf'))}
									tone={ch.rosterGroup === 'boss' ? 'boss' : ch.isPlayable ? 'ally' : 'gold'}
								/>
								<div class="min-w-0 flex-1">
									<div class="flex items-center justify-between gap-1.5">
										<span class="truncate text-sm font-bold text-trs-heading group-hover:underline">
											{loc(ch.name)}
										</span>
										<span class="shrink-0 rounded-full border px-1.5 py-0.5 text-[10px] font-bold {badge.cls}">
											{badge.label}
										</span>
									</div>
									{#if subLabel}
										<div class="truncate text-[11px] font-medium text-trs-muted">
											{subLabel}
										</div>
									{/if}
									{#if joinText}
										<div class="mt-0.5 truncate text-[10px] text-trs-muted">
											{joinText}
										</div>
									{/if}
								</div>
							</button>
						{/each}
					</div>
				{/if}
			</section>
		{/if}

		<!-- Kingdoms & Factions Directory -->
		<section class="space-y-4">
			<div class="flex items-center gap-2">
				<Flag class="size-5 text-trs-gold-strong" aria-hidden="true" />
				<h2 class="font-display text-xl font-bold text-trs-heading">
					{loc({
						en: 'Kingdoms & Military Factions',
						ja: '主要王国・軍事勢力',
						vi: 'Các Vương quốc & Phe phái Quân sự'
					})}
				</h2>
			</div>

			<div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
				{#each regionsData.factions as fac (fac.id)}
					<article class="trs-card overflow-hidden">
						<div class="h-1.5 w-full" style="background-color: {fac.color}"></div>
						<div class="space-y-3 p-5">
							<div class="flex flex-wrap items-start justify-between gap-2">
								<h3 class="font-display text-lg font-bold text-trs-heading">
									{loc(fac.name)}
								</h3>
							</div>

							<!-- Clickable Faction Leaders with Portrait Icons -->
							{#if (fac.leaderIds ?? []).length > 0}
								<div class="flex flex-wrap items-center gap-1.5">
									{#each fac.leaderIds ?? [] as lid (lid)}
										{@const leaderChar = charMap.get(lid)}
										{#if leaderChar}
											{@const lp = leaderChar.portraitPath ?? leaderChar.portraits?.[0]?.path ?? null}
											<button
												type="button"
												onclick={() => (inspectedChar = leaderChar)}
												class="inline-flex items-center gap-1.5 rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] font-semibold text-trs-ink transition hover:border-trs-gold hover:bg-trs-gold-soft/60"
											>
												<PortraitBox
													portraitId={leaderChar.portraitId}
													portraitPath={lp}
													alt={loc(leaderChar.name)}
													size="xs"
													transparentBg={Boolean((lp ?? '').includes('portraits_bf'))}
													tone={leaderChar.rosterGroup === 'boss'
														? 'boss'
														: leaderChar.isPlayable
															? 'ally'
															: 'gold'}
												/>
												<span>{loc(leaderChar.name)}</span>
											</button>
										{/if}
									{/each}
								</div>
							{:else}
								<span class="inline-flex items-center gap-1 rounded-full border border-trs-border bg-trs-surface-alt px-2.5 py-0.5 text-[11px] font-semibold text-trs-ink">
									<Shield class="size-3 text-trs-gold-strong" aria-hidden="true" />
									{fac.leader}
								</span>
							{/if}

							<p class="text-sm leading-relaxed text-trs-muted">{loc(fac.summary)}</p>
							<div class="flex flex-wrap gap-1.5 pt-1">
								{#each regionsData.regions.filter((r) => r.factionId === fac.id) as linkedReg}
									<button
										type="button"
										onclick={() => {
											selectRegion(linkedReg.id);
											window.scrollTo({ top: 0, behavior: 'smooth' });
										}}
										class="rounded-md border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] font-semibold text-trs-heading hover:border-trs-gold"
									>
										{loc(linkedReg.name)}
									</button>
								{/each}
							</div>
						</div>
					</article>
				{/each}
			</div>
		</section>
	{/if}
</div>

{#if inspectedChar}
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
{/if}
