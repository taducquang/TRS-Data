<script lang="ts">
	import { base } from '$app/paths';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import {
		BookOpen,
		ChevronRight,
		Eye,
		Gift,
		Grid,
		Home,
		Layers,
		MapPin,
		MessageSquareText,
		Search,
		Shield,
		ShoppingBag,
		Sparkles,
		Users
	} from 'lucide-svelte';
	import CharacterHoverCard from '$lib/components/CharacterHoverCard.svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DialogueModal from '$lib/components/DialogueModal.svelte';
	import ItemHoverCard, { computeItemHoverPos } from '$lib/components/ItemHoverCard.svelte';
	import MapViewerCanvas, {
		type MapDataPayload,
		type MapSpotMarker,
		type SelectedSelection
	} from '$lib/components/MapViewerCanvas.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
	import type {
		Character,
		DialogueIndexEntry,
		LocalizedText,
		MapIndexEntry,
		MapRosterSpawn,
		TrsClass,
		TrsItem,
		TrsSkill,
		TrsTerrain,
		WalkthroughData
	} from '$lib/types';

	interface RuntimeShopEntry {
		index: number;
		key: number;
		sub: number;
		kind: number;
		count: number;
		items: number[];
	}

	interface ShopsPayload {
		entries: RuntimeShopEntry[];
	}

	interface RosterItemEntry {
		itemId: number;
		uses?: number;
	}

	interface FullMapDetail extends MapDataPayload {
		chapterOrder?: number | null;
		turnEvents: Array<{
			eventId?: number;
			chapterId?: number;
			mapId?: string;
			turn?: number;
			sceneId?: number;
			triggerKind?: number;
			triggerName?: string;
		}>;
		udataFiles: string[];
		rosters: MapRosterSpawn[];
	}

	let loading = $state(true);
	let mapLoading = $state(false);
	let error = $state('');

	let mapIndex = $state<MapIndexEntry[]>([]);
	let terrains = $state<TrsTerrain[]>([]);
	let characters = $state<Character[]>([]);
	let classes = $state<TrsClass[]>([]);
	let items = $state<TrsItem[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let shops = $state<ShopsPayload | null>(null);
	let walkthrough = $state<WalkthroughData | null>(null);
	let dialogueIndex = $state<DialogueIndexEntry[]>([]);

	let activeMapId = $state('BM01');
	let activeMap = $state<FullMapDetail | null>(null);
	let selected = $state<SelectedSelection>(null);
	let inspectedChar = $state<Character | null>(null);
	let hoveredItem = $state<TrsItem | null>(null);
	let itemHoverPos = $state({ left: 16, top: 16 });
	let dialogueModalState = $state<{
		fileId: string;
		highlightRecordId?: number | null;
		highlightRecordIds?: number[] | null;
		singleSceneOnly?: boolean;
		title?: string;
	} | null>(null);

	function showItemHover(item: TrsItem, e: MouseEvent | FocusEvent) {
		hoveredItem = item;
		const target = e.currentTarget as HTMLElement | null;
		if ('clientX' in e && typeof e.clientX === 'number' && (e.clientX !== 0 || e.clientY !== 0)) {
			itemHoverPos = computeItemHoverPos(target, e.clientX, e.clientY);
		} else {
			itemHoverPos = computeItemHoverPos(target);
		}
	}

	function moveItemHover(e: MouseEvent) {
		if (!hoveredItem) return;
		itemHoverPos = computeItemHoverPos(e.currentTarget as HTMLElement | null, e.clientX, e.clientY);
	}

	function hideItemHover() {
		hoveredItem = null;
	}

	let mapSearch = $state('');
	let mapCategory = $state<'all' | 'story' | 'other'>('all');
	let udataFilter = $state<string>('ALL');
	let factionFilter = $state<'all' | 'player' | 'npc' | 'enemy'>('all');
	let rosterSearch = $state('');

	let showGrid = $state(true);
	let showPlacements = $state(true);
	let showSpots = $state(true);
	let showObjects = $state(false);

	let terrainsById = $derived(new Map(terrains.map((tr) => [tr.id, tr])));
	let charsById = $derived(new Map(characters.map((c) => [c.id, c])));
	let classesById = $derived(new Map(classes.map((c) => [c.id, c])));
	let itemsById = $derived(new Map(items.map((it) => [it.id, it])));
	let skillsById = $derived(new Map(skills.map((s) => [s.id, s])));
	let shopsById = $derived(new Map((shops?.entries ?? []).map((s) => [s.index, s])));
	let dialoguesById = $derived(new Map(dialogueIndex.map((d) => [d.id, d])));

	let chapterByMapId = $derived.by(() => {
		const m = new Map<string, WalkthroughData['chapters'][number]>();
		for (const ch of walkthrough?.chapters ?? []) {
			if (ch.mapId) m.set(ch.mapId, ch);
		}
		return m;
	});

	let activeChapter = $derived(chapterByMapId.get(activeMapId) ?? null);

	let matchingDialogueEntry = $derived.by(() => {
		if (activeMap?.dialogueFileId) {
			return dialoguesById.get(activeMap.dialogueFileId) ?? null;
		}
		const idxEntry = mapIndex.find((m) => m.mapId === activeMapId);
		if (idxEntry?.dialogueFileId) {
			return dialoguesById.get(idxEntry.dialogueFileId) ?? null;
		}
		return null;
	});

	let mergedMapSpots = $derived.by<MapSpotMarker[]>(() => {
		if (!activeMap) return [];
		const byCoord = new Map<string, MapSpotMarker>();
		for (const raw of activeMap.interactiveSpots ?? []) {
			const x = Number(raw.x ?? 0);
			const y = Number(raw.y ?? 0);
			byCoord.set(`${x},${y}`, {
				x,
				y,
				terrainId: raw.terrainId as number | undefined,
				spotCode: raw.spotCode as number | undefined,
				kind: String(raw.kind ?? 'Spot'),
				eventType: raw.eventType as number | undefined,
				itemId: raw.itemId as number | undefined,
				eventSceneId: raw.eventSceneId as number | undefined,
				shopId: (raw.shopId as number | null | undefined) ?? null,
				dialogueFileId: (raw.dialogueFileId as string | null | undefined) ?? null,
				verifiedSceneId: (raw.verifiedSceneId as number | null | undefined) ?? null,
				verifiedSceneIds: (raw.verifiedSceneIds as number[] | null | undefined) ?? null,
				itemName: (raw.itemName as LocalizedText | null | undefined) ?? null,
				source: 'spot'
			});
		}
		for (const raw of activeMap.spotEvents ?? []) {
			const x = Number(raw.x ?? 0);
			const y = Number(raw.y ?? 0);
			const key = `${x},${y}`;
			const existing = byCoord.get(key);
			byCoord.set(key, {
				...existing,
				x,
				y,
				spotCode: (raw.spotCode as number | undefined) ?? existing?.spotCode,
				kind: String(raw.kind ?? existing?.kind ?? 'Event'),
				eventType: (raw.eventType as number | undefined) ?? existing?.eventType,
				itemId: (raw.itemId as number | undefined) || existing?.itemId,
				sceneId: raw.sceneId as number | undefined,
				eventSceneId: existing?.eventSceneId ?? (raw.sceneId as number | undefined),
				shopId: (raw.shopId as number | null | undefined) ?? existing?.shopId ?? null,
				dialogueFileId:
					(raw.dialogueFileId as string | null | undefined) ?? existing?.dialogueFileId ?? null,
				verifiedSceneId:
					(raw.verifiedSceneId as number | null | undefined) ??
					existing?.verifiedSceneId ??
					null,
				verifiedSceneIds:
					(raw.verifiedSceneIds as number[] | null | undefined) ??
					existing?.verifiedSceneIds ??
					null,
				itemName: (raw.itemName as LocalizedText | null | undefined) ?? existing?.itemName ?? null,
				source: 'event'
			});
		}
		return [...byCoord.values()];
	});

	function isShopSpot(sp: MapSpotMarker): boolean {
		if (sp.shopId !== null && sp.shopId !== undefined) return true;
		const k = (sp.kind ?? '').toLowerCase();
		return k.includes('shop') || k.includes('armory') || k.includes('vendor');
	}

	function shopKindBadge(kind: number): string {
		if (kind === 0) return loc({ en: 'Armory', ja: '武器屋', vi: 'Tiệm vũ khí' });
		if (kind === 3) return loc({ en: 'Secret Shop', ja: '秘密の店', vi: 'Cửa hàng bí mật' });
		return loc({ en: 'Item Shop', ja: '道具屋', vi: 'Tiệm đạo cụ' });
	}

	function openSpotDialogue(sp: MapSpotMarker) {
		const fileId = sp.dialogueFileId;
		if (!fileId || sp.verifiedSceneId == null) return;
		const dlgEntry = dialoguesById.get(fileId);
		const baseTitle = dlgEntry?.title ? loc(dlgEntry.title) : fileId;
		dialogueModalState = {
			fileId,
			highlightRecordId: sp.verifiedSceneId,
			highlightRecordIds: sp.verifiedSceneIds ?? [sp.verifiedSceneId],
			singleSceneOnly: true,
			title: `${baseTitle} — ${sp.kind ?? 'Event'} (${sp.x}, ${sp.y})`
		};
	}

	const bmCollator = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });

	function isStoryMap(entry: MapIndexEntry): boolean {
		if (entry.chapterOrder !== undefined) {
			return entry.chapterOrder !== null;
		}
		const m = /^BM(\d+)$/.exec(entry.mapId);
		if (!m) return false;
		const num = Number(m[1]);
		return num >= 0 && num <= 40;
	}

	function compareMapEntries(a: MapIndexEntry, b: MapIndexEntry): number {
		const ao = a.chapterOrder;
		const bo = b.chapterOrder;
		if (ao != null && bo != null) return ao - bo;
		if (ao != null) return -1;
		if (bo != null) return 1;
		return bmCollator.compare(a.mapId, b.mapId);
	}

	let sortedMapIndex = $derived([...mapIndex].sort(compareMapEntries));

	let storyMapCount = $derived(mapIndex.filter((e) => isStoryMap(e)).length);
	let extraMapCount = $derived(mapIndex.length - storyMapCount);

	let filteredMapIndex = $derived.by(() => {
		const q = mapSearch.trim().toLowerCase();
		return sortedMapIndex.filter((entry) => {
			const story = isStoryMap(entry);
			if (mapCategory === 'story' && !story) return false;
			if (mapCategory === 'other' && story) return false;
			if (!q) return true;
			const ch = chapterByMapId.get(entry.mapId);
			const chTitle = ch ? loc(ch.title).toLowerCase() : '';
			return entry.mapId.toLowerCase().includes(q) || chTitle.includes(q);
		});
	});

	$effect(() => {
		let cancelled = false;
		(async () => {
			try {
				const [idx, terr, chars, cls, itms, sks, shps, wt, dlgIdx] = await Promise.all([
					fetchData<MapIndexEntry[]>('maps/index.json'),
					fetchData<TrsTerrain[]>('terrains.json'),
					fetchData<Character[]>('characters.json'),
					fetchData<TrsClass[]>('classes.json'),
					fetchData<TrsItem[]>('items.json'),
					fetchData<TrsSkill[]>('skills.json'),
					fetchData<ShopsPayload>('shops.json'),
					fetchData<WalkthroughData>('walkthrough.json'),
					fetchData<DialogueIndexEntry[]>('dialogues/index.json')
				]);
				if (cancelled) return;
				mapIndex = idx;
				terrains = terr;
				characters = chars;
				classes = cls;
				items = itms;
				skills = sks;
				shops = shps;
				walkthrough = wt;
				dialogueIndex = dlgIdx;
			} catch (e) {
				if (!cancelled) error = e instanceof Error ? e.message : t('app.error');
			} finally {
				if (!cancelled) loading = false;
			}
		})();
		return () => {
			cancelled = true;
		};
	});

	// Sync ?id=BMxx deep-link from URL
	$effect(() => {
		const qId = page.url.searchParams.get('id');
		if (qId && qId !== activeMapId) {
			if (mapIndex.length === 0 || mapIndex.some((m) => m.mapId === qId)) {
				activeMapId = qId;
			}
		}
	});

	// Load selected map JSON
	$effect(() => {
		const id = activeMapId;
		if (!id) return;
		let cancelled = false;
		mapLoading = true;
		selected = null;
		udataFilter = 'ALL';
		factionFilter = 'all';
		rosterSearch = '';
		fetchData<FullMapDetail>(`maps/${id}.json`)
			.then((data) => {
				if (!cancelled) activeMap = data;
			})
			.catch((e) => {
				if (!cancelled) error = e instanceof Error ? e.message : t('app.error');
			})
			.finally(() => {
				if (!cancelled) mapLoading = false;
			});
		return () => {
			cancelled = true;
		};
	});

	function selectMap(mapId: string) {
		activeMapId = mapId;
		goto(`${base}/maps/?id=${encodeURIComponent(mapId)}`, {
			replaceState: true,
			noScroll: true,
			keepFocus: true
		});
	}

	let uniqueUdataFiles = $derived.by(() => {
		if (!activeMap?.rosters?.length) return [];
		return [...new Set(activeMap.rosters.map((r) => r.udataFile))];
	});

	let factionCounts = $derived.by(() => {
		const rows = activeMap?.rosters ?? [];
		let player = 0;
		let npc = 0;
		let enemy = 0;
		for (const r of rows) {
			if (r.faction === 'player') player += 1;
			else if (r.faction === 'npc') npc += 1;
			else enemy += 1;
		}
		return { all: rows.length, player, npc, enemy };
	});

	let filteredRosters = $derived.by(() => {
		const rows = activeMap?.rosters ?? [];
		const q = rosterSearch.trim().toLowerCase();
		return rows.filter((r) => {
			const fac = r.faction ?? 'enemy';
			if (factionFilter !== 'all' && fac !== factionFilter) return false;
			if (udataFilter !== 'ALL' && r.udataFile !== udataFilter) return false;
			if (!q) return true;
			const ch = charsById.get(r.charId);
			const cl = classesById.get(r.classId);
			const cName = ch ? `${ch.name.en} ${ch.name.ja} ${ch.name.vi}`.toLowerCase() : '';
			const clName = cl ? `${cl.name.en} ${cl.name.ja} ${cl.name.vi}`.toLowerCase() : '';
			const note = (r.spawnNote ?? '').toLowerCase();
			return (
				cName.includes(q) ||
				clName.includes(q) ||
				r.udataFile.toLowerCase().includes(q) ||
				note.includes(q) ||
				String(r.charId) === q
			);
		});
	});

	function slotRoleLabel(role: string, groupIndex: number): string {
		if (role === 'PlayerEntry' || groupIndex === 12) {
			return loc({
				en: 'Player Army Entry (March-In)',
				ja: '味方軍進軍開始地点',
				vi: 'Điểm xuất phát hành quân (Phe ta)'
			});
		}
		if (role === 'EscapeExit' || groupIndex === 13) {
			return loc({
				en: 'Enemy Escape / Exit Tile',
				ja: '敵ユニット離脱・脱出地点',
				vi: 'Ô thoát chạy của địch'
			});
		}
		if (role === 'Npc') {
			return loc({
				en: 'NPC / Neutral Placement',
				ja: '中立・NPC初期配置',
				vi: 'Vị trí xuất hiện NPC / Trung lập'
			});
		}
		if (role === 'Ally' || groupIndex <= 3) {
			return loc({
				en: 'Player Deployment',
				ja: '味方初期配置',
				vi: 'Vị trí triển khai phe ta'
			});
		}
		return loc({
			en: 'Enemy Deployment',
			ja: '敵・その他初期配置',
			vi: 'Vị trí triển khai phe địch'
		});
	}

	function factionLabel(faction?: 'player' | 'npc' | 'enemy'): string {
		if (faction === 'player') return t('maps.factionPlayer');
		if (faction === 'npc') return t('maps.factionNpc');
		return t('maps.factionEnemy');
	}

	function factionBadgeClass(faction?: 'player' | 'npc' | 'enemy'): string {
		if (faction === 'player') return 'border-[#26497a]/40 bg-[#f0f5fc] text-[#26497a]';
		if (faction === 'npc') return 'border-[#1d754e]/45 bg-[#eff8f3] text-[#1d754e]';
		return 'border-[#9e2a2b]/40 bg-[#fdf2f0] text-[#9e2a2b]';
	}

	let sortedTurnEvents = $derived.by(() => {
		return [...(activeMap?.turnEvents ?? [])].sort(
			(a, b) => (a.turn ?? 0) - (b.turn ?? 0) || (a.eventId ?? 0) - (b.eventId ?? 0)
		);
	});

	function formatItemEntry(entry: RosterItemEntry | number): string {
		const id = typeof entry === 'number' ? entry : entry.itemId;
		const uses = typeof entry === 'number' ? undefined : entry.uses;
		const item = itemsById.get(id);
		const label = item ? loc(item.name) : `Item #${id}`;
		return uses ? `${label} (${uses})` : label;
	}
</script>

<svelte:head>
	<title>{activeMapId} — {t('nav.maps')} | {t('app.title')}</title>
</svelte:head>

<div class="space-y-6" data-lang={i18n.lang}>
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-4 border-b-2 border-trs-border pb-4 sm:flex-row sm:items-center sm:justify-between"
	>
		<div class="space-y-1">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1">
					<li><a href="{base}/" class="text-trs-heading hover:underline">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5 opacity-60" /></li>
					<li>{t('nav.maps')}</li>
					<li><ChevronRight class="size-3.5 opacity-60" /></li>
					<li class="font-mono font-semibold text-trs-ink">{activeMapId}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.maps')}: {activeMapId}
				{#if activeChapter}
					<span class="block text-base font-semibold text-trs-ink sm:ml-2 sm:inline">
						— {loc(activeChapter.title)}
					</span>
				{/if}
			</h1>
			{#if activeChapter?.objective}
				<p class="text-xs font-medium text-trs-muted">{loc(activeChapter.objective)}</p>
			{/if}
		</div>

		<div class="flex flex-wrap items-center gap-2">
			{#if activeChapter}
				<a
					href="{base}/walkthrough/?chapter={activeChapter.id}"
					class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-3 py-2 text-xs font-semibold text-trs-ink hover:border-trs-gold"
				>
					<BookOpen class="size-4 text-trs-gold" />
					<span>{t('nav.walkthrough')}</span>
				</a>
			{/if}
			{#if matchingDialogueEntry}
				<button
					type="button"
					onclick={() => {
						if (matchingDialogueEntry) {
							dialogueModalState = {
								fileId: matchingDialogueEntry.id,
								title: matchingDialogueEntry.title
									? loc(matchingDialogueEntry.title)
									: matchingDialogueEntry.file
							};
						}
					}}
					class="inline-flex items-center gap-1.5 rounded-lg border border-[#2c2010] bg-[#c89a3c] px-3 py-2 text-xs font-bold text-[#2b1e10] transition hover:opacity-90"
				>
					<MessageSquareText class="size-4" />
					<span>{t('nav.dialogues')}</span>
				</button>
			{/if}
		</div>
	</div>

	{#if error}
		<div class="rounded-xl border border-[#9e2a2b]/40 bg-[#fdf2f0] p-4 text-sm text-[#9e2a2b]">
			{error}
		</div>
	{/if}

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else}
		<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
			<!-- Left Map Browser -->
			<aside class="xl:col-span-3">
				<div class="trs-card-shell flex flex-col gap-2">
					<div class="trs-card-inner space-y-2.5 p-3">
						<div class="relative">
							<Search class="pointer-events-none absolute top-2.5 left-3 size-4 text-trs-muted" />
							<input
								type="text"
								bind:value={mapSearch}
								placeholder="BM01, Chapter..."
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-3 pl-9 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							/>
						</div>
						<div class="grid grid-cols-3 gap-1 text-xs font-bold">
							<button
								type="button"
								onclick={() => (mapCategory = 'all')}
								class="rounded-md border px-2 py-1 {mapCategory === 'all'
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
							>
								{t('app.all')} ({mapIndex.length})
							</button>
							<button
								type="button"
								onclick={() => (mapCategory = 'story')}
								class="rounded-md border px-2 py-1 {mapCategory === 'story'
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
							>
								Ch. 1–40 ({storyMapCount})
							</button>
							<button
								type="button"
								onclick={() => (mapCategory = 'other')}
								class="rounded-md border px-2 py-1 {mapCategory === 'other'
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
							>
								Extra ({extraMapCount})
							</button>
						</div>
					</div>

					<div class="trs-card-inner max-h-[540px] divide-y divide-trs-border/60 overflow-x-hidden overflow-y-auto overscroll-contain">
						{#each filteredMapIndex as entry}
							{@const ch = chapterByMapId.get(entry.mapId)}
							{@const isActive = entry.mapId === activeMapId}
							<button
								type="button"
								onclick={() => selectMap(entry.mapId)}
								class="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs transition-colors {isActive
									? 'bg-trs-gold-soft font-semibold text-trs-heading'
									: 'text-trs-ink hover:bg-trs-surface-alt/70'}"
							>
								<div class="min-w-0">
									<div class="flex items-center gap-1.5">
										<span class="font-mono font-bold text-trs-heading">{entry.mapId}</span>
										{#if ch}
											<span class="truncate">{loc(ch.title)}</span>
										{/if}
									</div>
									<div class="mt-0.5 text-[11px] text-trs-muted">
										{entry.tilesX}×{entry.tilesY} · {entry.spotCount} spots · {entry.turnEventCount} events
									</div>
								</div>
								{#if entry.udataFiles.length > 0}
									<span
										class="shrink-0 rounded-full border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] text-trs-muted"
									>
										{entry.udataFiles.length}U
									</span>
								{/if}
							</button>
						{/each}
					</div>
				</div>
			</aside>

			<!-- Center Canvas & Layer Toggles -->
			<section class="space-y-4 xl:col-span-6">
				<div class="trs-card flex flex-wrap items-center justify-between gap-2 px-3 py-2.5 text-xs">
					<span class="inline-flex items-center gap-1.5 font-semibold text-trs-heading">
						<Layers class="size-4 text-trs-gold" />
						<span>ROM Layers</span>
					</span>
					<div class="flex flex-wrap items-center gap-1.5">
						<button
							type="button"
							onclick={() => (showPlacements = !showPlacements)}
							class="inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-semibold transition-colors {showPlacements
								? 'border-[#26497a]/50 bg-[#f0f5fc] text-[#26497a]'
								: 'border-trs-border bg-trs-surface-alt text-trs-muted'}"
						>
							<Users class="size-3.5" />
							<span>Spawns ({activeMap?.placementGroups?.reduce((a, g) => a + g.slots.length, 0) ?? 0})</span>
						</button>
						<button
							type="button"
							onclick={() => (showSpots = !showSpots)}
							class="inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-semibold transition-colors {showSpots
								? 'border-[#1d754e]/50 bg-[#eff8f3] text-[#1d754e]'
								: 'border-trs-border bg-trs-surface-alt text-trs-muted'}"
						>
							<MapPin class="size-3.5" />
							<span>Spots ({activeMap?.interactiveSpots?.length ?? 0})</span>
						</button>
						<button
							type="button"
							onclick={() => (showGrid = !showGrid)}
							class="inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-semibold transition-colors {showGrid
								? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
								: 'border-trs-border bg-trs-surface-alt text-trs-muted'}"
						>
							<Grid class="size-3.5" />
							<span>Grid</span>
						</button>
						<button
							type="button"
							onclick={() => (showObjects = !showObjects)}
							class="inline-flex items-center gap-1 rounded-full border px-2.5 py-1 font-semibold transition-colors {showObjects
								? 'border-[#b8600d]/50 bg-[#fef5ea] text-[#b8600d]'
								: 'border-trs-border bg-trs-surface-alt text-trs-muted'}"
						>
							<Eye class="size-3.5" />
							<span>Objects ({activeMap?.objects?.length ?? 0})</span>
						</button>
					</div>
				</div>

				{#if mapLoading || !activeMap}
					<div class="trs-card flex h-[480px] items-center justify-center text-sm text-trs-muted">
						{t('app.loading')}
					</div>
				{:else}
					<MapViewerCanvas
						map={activeMap}
						{terrainsById}
						{itemsById}
						{charsById}
						{showGrid}
						{showPlacements}
						{showSpots}
						{showObjects}
						{selected}
						onSelect={(sel) => (selected = sel)}
					/>
				{/if}
			</section>

			<!-- Right Inspector Panel -->
			<aside class="space-y-4 xl:col-span-3">
				<!-- Interactive Spots List -->
				<div class="trs-card p-4">
					<h2 class="mb-2 flex items-center gap-1.5 font-display text-sm font-bold text-trs-heading">
						<MapPin class="size-4 text-[#1d754e]" />
						<span>Interactive Spots ({mergedMapSpots.length})</span>
					</h2>
					{#if mergedMapSpots.length === 0}
						<p class="text-xs text-trs-muted">No interactive spots recorded for {activeMapId}.</p>
					{:else}
						<ul class="max-h-60 space-y-1.5 overflow-x-hidden overflow-y-auto overscroll-contain pr-1 text-xs">
							{#each mergedMapSpots as sp}
								{@const isSel = selected?.type === 'spot' && selected.data.x === sp.x && selected.data.y === sp.y}
								{@const rewardIt = sp.itemId ? itemsById.get(sp.itemId) : undefined}
								<li>
									<button
										type="button"
										onclick={() => (selected = { type: 'spot', data: sp })}
										class="flex w-full items-center justify-between gap-2 rounded-lg border px-2.5 py-2 text-left transition-colors {isSel
											? 'border-[#2c2010] bg-trs-gold-soft font-semibold'
											: 'border-trs-border/70 bg-trs-surface-alt/60 hover:border-trs-gold'}"
									>
										<div class="min-w-0">
											<div class="flex items-center gap-1.5">
												<span class="font-semibold text-trs-heading">{sp.kind ?? 'Spot'}</span>
												<span class="font-mono text-[10px] text-trs-muted">({sp.x}, {sp.y})</span>
											</div>
											{#if sp.shopId !== null && sp.shopId !== undefined}
												<div class="mt-0.5 text-[11px] text-[#9e2a2b]">
													{t('maps.shopInventory')} #{sp.shopId}
												</div>
											{:else if rewardIt}
												<div class="mt-0.5 truncate text-[11px] text-[#1d754e]">
													{loc(rewardIt.name)}
												</div>
											{:else if sp.itemName}
												<div class="mt-0.5 truncate text-[11px] text-[#1d754e]">
													{loc(sp.itemName)}
												</div>
											{:else if sp.dialogueFileId && sp.verifiedSceneId != null}
												<div class="mt-0.5 font-mono text-[10px] text-trs-muted">
													{sp.dialogueFileId} #{sp.verifiedSceneId}
												</div>
											{/if}
										</div>
										<ChevronRight class="size-3.5 shrink-0 text-trs-muted" />
									</button>
								</li>
							{/each}
						</ul>
					{/if}
				</div>

				<div class="trs-scroll-frame p-4">
					<h2 class="mb-2 flex items-center gap-1.5 font-display text-sm font-bold text-trs-heading">
						<Shield class="size-4 text-trs-gold" />
						<span>Tile & Marker Inspector</span>
					</h2>

					{#if !selected}
						<p class="text-xs text-trs-muted">
							Hover any tile for terrain stats, or click a tile, spawn marker, or interactive spot on the map to inspect its ROM payload.
						</p>
					{:else if selected.type === 'tile'}
						{@const terr = terrainsById.get(selected.terrainId)}
						<dl class="space-y-2 text-xs">
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Coordinates</dt>
								<dd class="font-mono font-bold text-trs-ink">({selected.x}, {selected.y})</dd>
							</div>
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Terrain</dt>
								<dd class="font-semibold text-trs-ink">
									{terr ? loc(terr.name) : `ID ${selected.terrainId}`} (#{selected.terrainId})
								</dd>
							</div>
							{#if terr}
								<div class="flex justify-between border-b border-trs-border/60 pb-1">
									<dt class="text-trs-muted">Avoid / Def</dt>
									<dd class="font-mono font-semibold text-trs-heading">
										+{terr.avoid}% AVO · +{terr.def} DEF
									</dd>
								</div>
							{/if}
							<div class="flex justify-between">
								<dt class="text-trs-muted">Script Region Byte</dt>
								<dd class="font-mono text-trs-ink">{selected.scriptVal}</dd>
							</div>
						</dl>
					{:else if selected.type === 'spot'}
						{@const sp = selected.data}
						{@const item = sp.itemId ? itemsById.get(sp.itemId) : undefined}
						{@const shopEntry = sp.shopId !== null && sp.shopId !== undefined ? shopsById.get(sp.shopId) : undefined}
						{@const hasVerifiedDlg = Boolean(sp.dialogueFileId && sp.verifiedSceneId != null)}
						{@const isChest = (sp.kind ?? '').toLowerCase() === 'chest'}
						<div class="space-y-3 text-xs">
							<dl class="space-y-2">
								<div class="flex justify-between border-b border-trs-border/60 pb-1">
									<dt class="text-trs-muted">Kind</dt>
									<dd class="font-bold text-trs-heading">{sp.kind ?? 'Interactive Spot'}</dd>
								</div>
								<div class="flex justify-between border-b border-trs-border/60 pb-1">
									<dt class="text-trs-muted">Tile</dt>
									<dd class="font-mono text-trs-ink">({sp.x}, {sp.y})</dd>
								</div>
								{#if sp.spotCode !== undefined}
									<div class="flex justify-between border-b border-trs-border/60 pb-1">
										<dt class="text-trs-muted">Spot Code</dt>
										<dd class="font-mono text-trs-ink">{sp.spotCode}</dd>
									</div>
								{/if}
							</dl>

							{#if shopEntry}
								<div class="rounded-lg border border-trs-border bg-trs-surface-alt/70 p-2.5">
									<div class="mb-2 flex items-center justify-between gap-2 border-b border-trs-border/60 pb-1.5">
										<span class="inline-flex items-center gap-1.5 font-display text-xs font-bold text-trs-heading">
											<ShoppingBag class="size-3.5 text-[#9e2a2b]" />
											<span>{t('maps.shopInventory')} #{shopEntry.index}</span>
										</span>
										<span class="rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 text-[10px] font-semibold text-trs-ink">
											{shopKindBadge(shopEntry.kind)}
										</span>
									</div>
									<ul class="space-y-1.5">
										{#each shopEntry.items as itemId}
											{@const shopIt = itemsById.get(itemId)}
											<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
											<li
												tabindex="0"
												onmouseenter={(e) => shopIt && showItemHover(shopIt, e)}
												onmousemove={moveItemHover}
												onmouseleave={hideItemHover}
												onfocus={(e) => shopIt && showItemHover(shopIt, e)}
												onblur={hideItemHover}
												class="flex cursor-help items-center justify-between gap-2 rounded-md border border-trs-border/60 bg-trs-surface px-2 py-1.5 transition-colors hover:border-trs-gold hover:bg-trs-gold-soft/50 focus:border-trs-gold focus:bg-trs-gold-soft/50 focus:outline-none"
											>
												<div class="flex min-w-0 items-center gap-1.5">
													{#if shopIt?.artworkPath}
														<img
															src={assetUrl(shopIt.artworkPath)}
															alt={loc(shopIt.name)}
															class="pixelated size-7 shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80 object-contain p-0.5"
														/>
													{/if}
													{#if shopIt}
														<span
															class="pixelated inline-block shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80"
															style={spriteIconStyle(itemIconIndex(shopIt), 1.5)}
															aria-hidden="true"
														></span>
													{/if}
													<div class="min-w-0">
														<div class="truncate font-semibold text-trs-ink">
															{shopIt ? loc(shopIt.name) : `Item #${itemId}`}
														</div>
														{#if shopIt && shopIt.uses > 0}
															<div class="font-mono text-[10px] text-trs-muted">
																{shopIt.uses} {t('stats.uses')}
															</div>
														{/if}
													</div>
												</div>
												<span class="shrink-0 font-mono text-[11px] font-bold text-trs-heading">
													{shopIt && shopIt.shopPrice > 0 ? `${shopIt.shopPrice}G` : '—'}
												</span>
											</li>
										{/each}
									</ul>
								</div>
							{/if}

							{#if !isShopSpot(sp) || hasVerifiedDlg || (sp.itemId && (item || sp.itemName))}
								<div class="space-y-2 rounded-lg border border-trs-border bg-trs-surface-alt/70 p-2.5">
									<div class="flex items-center justify-between gap-2 border-b border-trs-border/60 pb-1.5">
										<span class="inline-flex items-center gap-1.5 font-display text-xs font-bold text-trs-heading">
											{#if isChest}
												<Gift class="size-3.5 text-[#8a5710]" />
												<span>{loc({ en: 'Chest / Treasure', ja: '宝箱', vi: 'Rương báu' })}</span>
											{:else}
												<Home class="size-3.5 text-[#1d754e]" />
												<span>{t('maps.houseVisit')}</span>
											{/if}
										</span>
										{#if hasVerifiedDlg}
											<span class="rounded-full bg-[#eff8f3] px-2 py-0.5 font-mono text-[10px] font-bold text-[#1d754e]">
												Scene #{sp.verifiedSceneId}
											</span>
										{/if}
									</div>

									{#if sp.itemId && (item || sp.itemName)}
										<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
										<div
											role="group"
											tabindex="0"
											onmouseenter={(e) => item && showItemHover(item, e)}
											onmousemove={moveItemHover}
											onmouseleave={hideItemHover}
											onfocus={(e) => item && showItemHover(item, e)}
											onblur={hideItemHover}
											class="flex cursor-help items-center gap-2 rounded-md border border-[#1d754e]/35 bg-[#eff8f3]/70 p-2 transition-colors hover:border-trs-gold focus:border-trs-gold focus:outline-none"
										>
											{#if item?.artworkPath}
												<img
													src={assetUrl(item.artworkPath)}
													alt={loc(item.name)}
													class="pixelated size-9 shrink-0 rounded border border-trs-border bg-[#efe4c2]/80 object-contain p-0.5"
												/>
											{/if}
											{#if item}
												<span
													class="pixelated inline-block shrink-0 rounded border border-trs-border bg-[#efe4c2]/80"
													style={spriteIconStyle(itemIconIndex(item), 1.5)}
													aria-hidden="true"
												></span>
											{:else}
												<Gift class="size-4 shrink-0 text-[#1d754e]" />
											{/if}
											<div class="min-w-0">
												<div class="text-[10px] font-bold tracking-wide text-[#1d754e] uppercase">
													{t('maps.rewardItem')}
												</div>
												<div class="truncate font-semibold text-trs-ink">
													{item ? loc(item.name) : sp.itemName ? loc(sp.itemName) : `Item #${sp.itemId}`}
													<span class="ml-1 font-mono text-[10px] text-trs-muted">#{sp.itemId}</span>
												</div>
											</div>
										</div>
									{/if}

									{#if hasVerifiedDlg && sp.dialogueFileId}
										<button
											type="button"
											onclick={() => openSpotDialogue(sp)}
											class="inline-flex w-full items-center justify-center gap-1.5 rounded-lg border border-[#2c2010] bg-[#c89a3c] px-3 py-1.5 text-xs font-bold text-[#2b1e10] transition hover:opacity-90"
										>
											<MessageSquareText class="size-3.5" />
											<span>{t('maps.openDialogue')} ({sp.dialogueFileId})</span>
										</button>
									{:else if !isChest && !sp.itemId && sp.spotCode === 518}
										<p class="rounded-md border border-trs-border/60 bg-trs-surface/70 px-2.5 py-1.5 text-[11px] text-trs-muted">
											{loc({
												en: 'Empty house — no event or dialogue in ROM.',
												ja: '空き家 — ROM内にイベント・会話なし。',
												vi: 'Nhà trống — không có sự kiện hay hội thoại trong ROM.'
											})}
										</p>
									{/if}
								</div>
							{/if}
						</div>
					{:else if selected.type === 'roster'}
						{@const rsp = selected.data}
						{@const ch = charsById.get(rsp.charId)}
						{@const cl = classesById.get(rsp.classId)}
						<div class="space-y-3 text-xs">
							{#if ch}
								<CharacterHoverCard
									character={ch}
									levelOverride={rsp.level}
									classNameOverride={cl?.name}
									size="sm"
									onclick={(c) => (inspectedChar = c)}
								/>
							{/if}
							<dl class="space-y-2">
								<div class="flex justify-between border-b border-trs-border/60 pb-1">
									<dt class="text-trs-muted">Faction</dt>
									<dd>
										<span class="rounded-full border px-2 py-0.5 text-[10px] font-bold {factionBadgeClass(rsp.faction)}">
											{factionLabel(rsp.faction)}
										</span>
									</dd>
								</div>
								<div class="flex justify-between border-b border-trs-border/60 pb-1">
									<dt class="text-trs-muted">Tile</dt>
									<dd class="font-mono text-trs-ink">({rsp.x}, {rsp.y})</dd>
								</div>
								{#if rsp.spawnNote}
									<div class="flex justify-between border-b border-trs-border/60 pb-1">
										<dt class="text-trs-muted">Spawn Event</dt>
										<dd class="font-semibold text-trs-heading">{rsp.spawnNote}</dd>
									</div>
								{/if}
								<div class="flex justify-between">
									<dt class="text-trs-muted">UDATA</dt>
									<dd class="font-mono text-trs-ink">{rsp.udataFile} #{rsp.index}</dd>
								</div>
							</dl>
						</div>
					{:else if selected.type === 'slot'}
						{@const sl = selected.data}
						<dl class="space-y-2 text-xs">
							<div class="flex justify-between gap-2 border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Faction Role</dt>
								<dd class="text-right font-bold text-trs-heading">{slotRoleLabel(sl.role, sl.groupIndex)}</dd>
							</div>
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Group / Slot</dt>
								<dd class="font-mono text-trs-ink">
									Group {sl.groupIndex} · Slot {sl.slotIndex}
								</dd>
							</div>
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Tile</dt>
								<dd class="font-mono text-trs-ink">({sl.x}, {sl.y})</dd>
							</div>
							<div class="flex justify-between">
								<dt class="text-trs-muted">Flag</dt>
								<dd class="font-mono text-trs-ink">{sl.flag}</dd>
							</div>
						</dl>
					{:else if selected.type === 'object'}
						{@const ob = selected.data}
						<dl class="space-y-2 text-xs">
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Object ID / Type</dt>
								<dd class="font-mono font-bold text-trs-heading">
									#{ob.id} (type {ob.type})
								</dd>
							</div>
							<div class="flex justify-between border-b border-trs-border/60 pb-1">
								<dt class="text-trs-muted">Pixel Rect</dt>
								<dd class="font-mono text-trs-ink">
									({ob.x}, {ob.y}) {ob.width}×{ob.height}
								</dd>
							</div>
							<div class="flex justify-between">
								<dt class="text-trs-muted">Overlay</dt>
								<dd class="text-trs-ink">{ob.isChestOrHouseOverlay ? 'Chest / House' : 'Map Tile Object'}</dd>
							</div>
						</dl>
					{/if}
				</div>

				<!-- Turn Events -->
				<div class="trs-card p-4">
					<h2 class="mb-2 flex items-center gap-1.5 font-display text-sm font-bold text-trs-heading">
						<Sparkles class="size-4 text-trs-gold" />
						<span>Turn & Map Events ({sortedTurnEvents.length})</span>
					</h2>
					{#if sortedTurnEvents.length === 0}
						<p class="text-xs text-trs-muted">No ROM turn events recorded for {activeMapId}.</p>
					{:else}
						<ul class="max-h-72 space-y-1.5 overflow-x-hidden overflow-y-auto overscroll-contain pr-1 text-xs">
							{#each sortedTurnEvents as ev}
								<li class="rounded-lg border border-trs-border/70 bg-trs-surface-alt/60 px-2.5 py-2">
									<div class="flex items-center justify-between gap-2">
										<span class="font-semibold text-trs-ink">
											{ev.triggerName ?? `Trigger #${ev.triggerKind}`}
										</span>
										<span class="rounded-full bg-trs-gold-soft px-2 py-0.5 font-mono text-[10px] font-bold text-trs-heading">
											Turn {ev.turn ?? '?'}
										</span>
									</div>
									<div class="mt-0.5 font-mono text-[11px] text-trs-muted">
										Event #{ev.eventId ?? '?'} · Scene #{ev.sceneId ?? '?'}
									</div>
								</li>
							{/each}
						</ul>
					{/if}
				</div>
			</aside>
		</div>

		<!-- UDATA Unit Spawns Roster -->
		<section class="trs-card-shell">
			<div class="trs-card-inner p-4">
				<div class="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
					<div>
						<h2 class="font-display text-lg font-bold text-trs-heading">
							{t('maps.unitSpawns')} ({filteredRosters.length})
						</h2>
						<p class="text-xs text-trs-muted">
							{#if uniqueUdataFiles.length > 0}
								Hover any unit to preview stats or click to open their full PS1 Status Sheet.
							{:else}
								This map uses dynamic or empty UDATA roster files ({activeMap?.udataFiles?.length ?? 0} linked).
							{/if}
						</p>
					</div>

					{#if (activeMap?.rosters?.length ?? 0) > 0}
						<div class="flex flex-wrap items-center gap-2">
							<div class="flex flex-wrap items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt p-0.5 text-xs font-bold">
								<button
									type="button"
									onclick={() => (factionFilter = 'all')}
									class="rounded-md px-2.5 py-1 transition-colors {factionFilter === 'all'
										? 'bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
										: 'text-trs-muted hover:text-trs-ink'}"
								>
									{t('maps.factionAll')} ({factionCounts.all})
								</button>
								<button
									type="button"
									onclick={() => (factionFilter = 'player')}
									class="rounded-md px-2.5 py-1 transition-colors {factionFilter === 'player'
										? 'bg-[#26497a] text-white shadow-2xs'
										: 'text-trs-muted hover:text-trs-ink'}"
								>
									{t('maps.factionPlayer')} ({factionCounts.player})
								</button>
								<button
									type="button"
									onclick={() => (factionFilter = 'npc')}
									class="rounded-md px-2.5 py-1 transition-colors {factionFilter === 'npc'
										? 'bg-[#1d754e] text-white shadow-2xs'
										: 'text-trs-muted hover:text-trs-ink'}"
								>
									{t('maps.factionNpc')} ({factionCounts.npc})
								</button>
								<button
									type="button"
									onclick={() => (factionFilter = 'enemy')}
									class="rounded-md px-2.5 py-1 transition-colors {factionFilter === 'enemy'
										? 'bg-[#9e2a2b] text-white shadow-2xs'
										: 'text-trs-muted hover:text-trs-ink'}"
								>
									{t('maps.factionEnemy')} ({factionCounts.enemy})
								</button>
							</div>
							<select
								bind:value={udataFilter}
								class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-3 text-xs font-semibold text-trs-ink focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							>
								<option value="ALL">All UDATA ({activeMap?.rosters?.length ?? 0})</option>
								{#each uniqueUdataFiles as uf}
									<option value={uf}>{uf}</option>
								{/each}
							</select>
							<input
								type="text"
								bind:value={rosterSearch}
								placeholder="Filter unit, class, or event..."
								class="rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							/>
						</div>
					{/if}
				</div>

				{#if filteredRosters.length > 0}
					<div class="overflow-x-auto">
						<table class="min-w-full align-middle text-xs">
							<thead>
								<tr class="border-b-2 border-trs-border text-left text-trs-heading">
									<th class="py-2 pr-3 font-semibold">UDATA / Spawn</th>
									<th class="px-3 py-2 font-semibold">Faction</th>
									<th class="px-3 py-2 font-semibold">Unit</th>
									<th class="px-3 py-2 font-semibold">Class</th>
									<th class="px-3 py-2 text-center font-semibold">Lv</th>
									<th class="px-3 py-2 text-center font-semibold">AI</th>
									<th class="px-3 py-2 font-semibold">Inventory</th>
								</tr>
							</thead>
							<tbody class="divide-y divide-trs-border/60">
								{#each filteredRosters.slice(0, 150) as row}
									{@const ch = charsById.get(row.charId)}
									{@const cl = classesById.get(row.classId)}
									<tr class="hover:bg-trs-surface-alt/50">
										<td class="py-2 pr-3 font-mono text-[11px] text-trs-muted">
											<div>{row.udataFile} #{row.index}</div>
											{#if row.x != null && row.y != null}
												<div class="text-[10px] text-trs-heading">
													({row.x}, {row.y}){row.spawnNote ? ` · ${row.spawnNote}` : ''}
												</div>
											{:else if row.spawnNote}
												<div class="text-[10px] text-trs-heading">{row.spawnNote}</div>
											{/if}
										</td>
										<td class="px-3 py-2 whitespace-nowrap">
											<span class="rounded-full border px-2 py-0.5 text-[10px] font-bold {factionBadgeClass(row.faction)}">
												{factionLabel(row.faction)}
											</span>
										</td>
										<td class="px-3 py-2">
											{#if ch}
												<CharacterHoverCard
													character={ch}
													levelOverride={row.level}
													classNameOverride={cl?.name}
													size="sm"
													onclick={(c) => (inspectedChar = c)}
												/>
											{:else}
												<span class="font-mono text-trs-muted">Char #{row.charId}</span>
											{/if}
										</td>
										<td class="px-3 py-2 text-trs-ink">
											{cl ? loc(cl.name) : `Class #${row.classId}`}
										</td>
										<td class="px-3 py-2 text-center font-mono font-semibold text-trs-ink">
											{row.level}
										</td>
										<td class="px-3 py-2 text-center font-mono text-trs-muted">
											0x{row.aiByte.toString(16).padStart(2, '0').toUpperCase()}
										</td>
										<td class="px-3 py-2">
											<div class="flex flex-wrap gap-1">
												{#each row.items ?? [] as it}
													<span
														class="rounded-md border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-[11px] text-trs-ink"
													>
														{formatItemEntry(it)}
													</span>
												{/each}
											</div>
										</td>
									</tr>
								{/each}
							</tbody>
						</table>
						{#if filteredRosters.length > 150}
							<p class="mt-2 text-center text-xs text-trs-muted">
								Showing first 150 of {filteredRosters.length} spawns — narrow with UDATA or search filter.
							</p>
						{/if}
					</div>
				{/if}
			</div>
		</section>
	{/if}
</div>

<!-- Character Status Sheet Modal (single Close button rendered by CharacterStatusSheet) -->
<svelte:window
	onkeydown={(e) => {
		if (e.key === 'Escape' && inspectedChar) inspectedChar = null;
	}}
/>
{#if inspectedChar}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4"
		role="dialog"
		aria-modal="true"
		aria-label={loc(inspectedChar.name)}
	>
		<button
			type="button"
			aria-label={t('app.close')}
			onclick={() => (inspectedChar = null)}
			class="fixed inset-0 bg-black/55 backdrop-blur-xs"
		></button>
		<div class="relative z-10 max-h-[92vh] w-full max-w-4xl overflow-x-hidden overflow-y-auto overscroll-contain rounded-xl">
			<CharacterStatusSheet
				character={inspectedChar}
				{classesById}
				{itemsById}
				{skillsById}
				charactersById={charsById}
				onSelectCharacter={(id) => {
					const next = charsById.get(id);
					if (next) inspectedChar = next;
				}}
				onClose={() => (inspectedChar = null)}
			/>
		</div>
	</div>
{/if}

<!-- In-place Dialogue Modal -->
{#if dialogueModalState}
	<DialogueModal
		fileId={dialogueModalState.fileId}
		highlightRecordId={dialogueModalState.highlightRecordId ?? null}
		highlightRecordIds={dialogueModalState.highlightRecordIds ?? null}
		singleSceneOnly={dialogueModalState.singleSceneOnly ?? false}
		title={dialogueModalState.title}
		onClose={() => (dialogueModalState = null)}
	/>
{/if}

<ItemHoverCard
	item={hoveredItem}
	left={itemHoverPos.left}
	top={itemHoverPos.top}
	charactersById={charsById}
	{skillsById}
/>
