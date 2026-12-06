<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ChevronRight,
		Compass,
		ExternalLink,
		Eye,
		EyeOff,
		Flag,
		Globe,
		Layers,
		Lock,
		MapPin,
		Shield,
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

	let selectedRegionId = $state('wellt');
	let showRegionOverlay = $state(true);
	let showAllOverlays = $state(false);
	let showPins = $state(true);
	let showCloseupInInspector = $state(false);

	let charMap = $state<Map<number, Character>>(new Map());
	let classMap = $state<Map<number, TrsClass>>(new Map());
	let itemMap = $state<Map<number, TrsItem>>(new Map());
	let skillMap = $state<Map<number, TrsSkill>>(new Map());
	let relationships = $state<RelationshipsData | null>(null);
	let inspectedChar = $state<Character | null>(null);
	let roleFilter = $state<'all' | 'playable' | 'boss' | 'npc'>('all');

	function applyHashFromLocation() {
		const h = readHash();
		if (!h || !regionsData) return;
		const match = regionsData.regions.find((r) => r.id === h);
		if (match) {
			selectedRegionId = match.id;
			roleFilter = 'all';
		}
	}

	function selectRegion(id: string) {
		selectedRegionId = id;
		roleFilter = 'all';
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
								<button
									type="button"
									onclick={() => (showCloseupInInspector = !showCloseupInInspector)}
									class="rounded border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink hover:border-trs-gold"
								>
									{showCloseupInInspector
										? loc({ en: 'Hide Region Closeup', ja: '地域図を隠す', vi: 'Ẩn cận cảnh vùng' })
										: loc({ en: 'Show Region Closeup', ja: '地域図を表示', vi: 'Xem cận cảnh vùng' })}
								</button>
							</div>
							<h2 class="mt-2 font-display text-xl font-bold text-trs-heading">
								{loc(selectedRegion.name)}
							</h2>
						</div>

						{#if showCloseupInInspector}
							<div class="border-b border-trs-border bg-[#dfd3ae] p-2">
								<div class="relative aspect-4/3 w-full overflow-hidden rounded border border-trs-border/70 bg-[#2b1e10]">
									<div
										class="relative h-full w-full transition-transform duration-300"
										style="transform: scale(1.9); transform-origin: {selectedRegion.x}% {selectedRegion.y}%;"
									>
										<img
											src={assetUrl('world/world_map.webp')}
											alt={loc(selectedRegion.name)}
											class="pixelated block h-full w-full object-cover"
										/>
										<img
											src={assetUrl(overlayMaskPath(selectedRegion.overlay))}
											alt=""
											aria-hidden="true"
											class="pixelated pointer-events-none absolute inset-0 h-full w-full object-cover opacity-80 mix-blend-screen"
										/>
									</div>
									<span
										class="pointer-events-none absolute h-3.5 w-3.5 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-[#fff7dc] bg-trs-gold shadow-[0_0_10px_rgba(200,154,60,0.95)]"
										style="left: {selectedRegion.x}%; top: {selectedRegion.y}%;"
									></span>
								</div>
							</div>
						{/if}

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
									<div class="mt-1 text-xs text-trs-muted">
										{loc({ en: 'Leader:', ja: '指導者:', vi: 'Thủ lĩnh:' })} {fac.leader}
									</div>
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
			<!-- Named Places & Regional Characters Showcase -->
			<section class="grid grid-cols-1 items-start gap-6 xl:grid-cols-12">
				<!-- Named Places (Cities, Towns, Forts & Unfinished-Story Areas) -->
				<div class="trs-card space-y-4 p-5 xl:col-span-5">
					<div class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
						<div class="flex items-center gap-2">
							<MapPin class="size-5 text-trs-gold-strong" aria-hidden="true" />
							<h2 class="font-display text-lg font-bold text-trs-heading">
								{loc({
									en: 'Named Places',
									ja: '地域の都市・拠点一覧',
									vi: 'Các Địa danh & Thành trì'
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
									en: 'Places marked Inaccessible belong to cut multi-route tales (such as Theo, Cyril, and Sennet routes in MG1_GMCHAP01), lore-only realms, or unreferenced ROM maps.',
									ja: '「未開放」の場所は、開発中に削減されたルート（MG1_GMCHAP01 の未実装編）や会話設定のみの都市・未使用マップです。',
									vi: 'Các địa danh đánh dấu "Chưa thể tới" thuộc tuyến truyện bị cắt (như tuyến Theo, Cyril, Sennet trong MG1_GMCHAP01), bối cảnh thoại hoặc bản đồ ROM chưa hoàn thiện.'
								})}
							</span>
						</div>
					{/if}

					<div class="space-y-2.5">
						{#each regionPlaces as place (place.id)}
							<div
								class="rounded-lg border p-3 transition {place.accessible
									? 'border-trs-border/80 bg-trs-surface-alt/70 hover:border-trs-gold'
									: 'border-dashed border-trs-crimson/40 bg-[#f1e1c6]/70'}"
							>
								<div class="flex flex-wrap items-start justify-between gap-2">
									<div class="flex flex-wrap items-center gap-1.5">
										<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 text-[10px] font-bold uppercase text-trs-muted">
											{placeKindLabel(place.kind)}
										</span>
										<h3 class="text-sm font-bold text-trs-heading">{loc(place.name)}</h3>
									</div>

									{#if place.accessible && place.mapId}
										<a
											href="{base}/maps/?id={place.mapId}"
											class="inline-flex shrink-0 items-center gap-1 rounded border border-trs-gold/70 bg-trs-gold-soft px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading hover:bg-trs-gold/30"
										>
											<span>{place.mapId}</span>
											<ExternalLink class="size-3" aria-hidden="true" />
										</a>
									{:else if !place.accessible}
										<span class="inline-flex shrink-0 items-center gap-1 rounded border border-trs-crimson/40 bg-[#f6e0dc] px-2 py-0.5 text-[10px] font-bold text-trs-crimson">
											<Lock class="size-3" aria-hidden="true" />
											{loc({
												en: 'Inaccessible — Unfinished Story',
												ja: '進入不可（未実装）',
												vi: 'Chưa thể tới — Truyện dang dở'
											})}
										</span>
									{/if}
								</div>
								<p class="mt-1.5 text-xs leading-relaxed text-trs-muted">{loc(place.note)}</p>
							</div>
						{/each}
					</div>
				</div>

				<!-- Characters of This Region (Heroes, Bosses & NPCs Only) -->
				<div class="trs-card space-y-4 p-5 xl:col-span-7">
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
						<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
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
				</div>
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
						<div class="space-y-2.5 p-5">
							<div class="flex items-start justify-between gap-2">
								<h3 class="font-display text-lg font-bold text-trs-heading">
									{loc(fac.name)}
								</h3>
								<span class="inline-flex items-center gap-1 rounded-full border border-trs-border bg-trs-surface-alt px-2.5 py-0.5 text-[11px] font-semibold text-trs-ink">
									<Shield class="size-3 text-trs-gold-strong" aria-hidden="true" />
									{fac.leader}
								</span>
							</div>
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
