<script lang="ts">
	import { base } from '$app/paths';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import {
		ChevronRight,
		LayoutGrid,
		List,
		Mountain,
		Package,
		Shield,
		ShoppingBag,
		Sparkles,
		Swords,
		X
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DataTable, { type DataTableColumn } from '$lib/components/DataTable.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import {
		UNIT_TYPE_LABELS,
		WEAPON_TYPE_LABELS,
		itemIconIndex,
		skillIconStyle,
		spriteIconStyle
	} from '$lib/utils/icons';
	import type {
		Character,
		TrsClass,
		TrsItem,
		TrsSkill,
		TrsTerrain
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
		chapterOrder: number[];
		pairs: Array<{ first: number; second: number }>;
	}

	type TabId = 'weapons' | 'items' | 'classes' | 'skills' | 'terrains' | 'shops';

	const CLASS_TYPE_NAMES: Record<number, string> = {
		0: 'Foot',
		1: 'Mounted',
		2: 'Flying'
	};

	let loading = $state(true);
	let error = $state('');

	let items = $state<TrsItem[]>([]);
	let classes = $state<TrsClass[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let terrains = $state<TrsTerrain[]>([]);
	let shops = $state<ShopsPayload | null>(null);
	let characters = $state<Character[]>([]);

	let activeTab = $state<TabId>('weapons');
	let weaponSearch = $state('');
	let weaponTypeFilter = $state<number | 'all'>('all');
	let includeWeaponStubs = $state(false);
	let itemSearch = $state('');
	let includeItemStubs = $state(false);
	let selectedItem = $state<TrsItem | null>(null);
	let inspectedChar = $state<Character | null>(null);

	let classSearch = $state('');
	let classMoveFilter = $state<number | 'all'>('all');

	let skillSearch = $state('');
	let skillCategoryFilter = $state('all');
	let skillViewMode = $state<'list' | 'cards'>('list');

	let terrainSearch = $state('');

	let shopSearch = $state('');
	let shopKindFilter = $state<number | 'all'>('all');

	let itemsById = $derived(new Map(items.map((i) => [i.id, i])));
	let charsById = $derived(new Map(characters.map((c) => [c.id, c])));
	let classesById = $derived(new Map(classes.map((c) => [c.id, c])));
	let skillsById = $derived(new Map(skills.map((s) => [s.id, s])));

	$effect(() => {
		let cancelled = false;
		(async () => {
			try {
				const [it, cl, sk, tr, sh, ch] = await Promise.all([
					fetchData<TrsItem[]>('items.json'),
					fetchData<TrsClass[]>('classes.json'),
					fetchData<TrsSkill[]>('skills.json'),
					fetchData<TrsTerrain[]>('terrains.json'),
					fetchData<ShopsPayload>('shops.json'),
					fetchData<Character[]>('characters.json')
				]);
				if (cancelled) return;
				items = it;
				classes = cl;
				skills = sk;
				terrains = tr;
				shops = sh;
				characters = ch;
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

	$effect(() => {
		const qTab = page.url.searchParams.get('tab');
		const qQuery = page.url.searchParams.get('q') ?? '';
		if (
			qTab === 'weapons' ||
			qTab === 'items' ||
			qTab === 'classes' ||
			qTab === 'skills' ||
			qTab === 'terrains' ||
			qTab === 'shops'
		) {
			activeTab = qTab;
			if (qQuery) {
				if (qTab === 'weapons') weaponSearch = qQuery;
				if (qTab === 'items') itemSearch = qQuery;
				if (qTab === 'classes') classSearch = qQuery;
				if (qTab === 'skills') skillSearch = qQuery;
				if (qTab === 'terrains') terrainSearch = qQuery;
				if (qTab === 'shops') shopSearch = qQuery;
			}
		}
	});

	function switchTab(tab: TabId) {
		activeTab = tab;
		selectedItem = null;
		goto(`${base}/database/?tab=${tab}`, {
			replaceState: true,
			noScroll: true,
			keepFocus: true
		});
	}

	function isWeaponItem(it: TrsItem): boolean {
		return it.itemGroup ? it.itemGroup === 'weapon' : it.type <= 9;
	}

	function weaponTypeLabel(typeIdx: number): string {
		if (typeIdx >= 0 && typeIdx < WEAPON_TYPE_LABELS.length) {
			return loc(WEAPON_TYPE_LABELS[typeIdx]);
		}
		return 'Item';
	}

	let weaponsActiveCount = $derived(items.filter((i) => !i.isStub && isWeaponItem(i)).length);
	let itemsActiveCount = $derived(items.filter((i) => !i.isStub && !isWeaponItem(i)).length);
	let weaponStubCount = $derived(items.filter((i) => i.isStub && isWeaponItem(i)).length);
	let itemStubCount = $derived(items.filter((i) => i.isStub && !isWeaponItem(i)).length);

	let filteredWeapons = $derived.by(() => {
		return items.filter((it) => {
			if (!isWeaponItem(it)) return false;
			if (!includeWeaponStubs && it.isStub) return false;
			if (weaponTypeFilter !== 'all' && it.type !== weaponTypeFilter) return false;
			return true;
		});
	});

	let filteredItems = $derived.by(() => {
		return items.filter((it) => {
			if (isWeaponItem(it)) return false;
			if (!includeItemStubs && it.isStub) return false;
			return true;
		});
	});

	let weaponColumns = $derived<DataTableColumn<TrsItem>[]>([
		{ key: 'id', label: 'ID', align: 'center', sortable: true },
		{ key: 'name', label: 'Name & Artwork', sortable: true, sortValue: (r) => loc(r.name) },
		{ key: 'type', label: 'Type', sortable: true },
		{ key: 'atk', label: t('stats.atk'), align: 'right', sortable: true },
		{ key: 'hit', label: t('stats.hit'), align: 'right', sortable: true },
		{ key: 'crit', label: t('stats.crit'), align: 'right', sortable: true },
		{ key: 'weight', label: t('stats.wt'), align: 'right', sortable: true },
		{ key: 'uses', label: t('stats.uses'), align: 'right', sortable: true },
		{ key: 'range', label: t('stats.range'), align: 'center', sortable: false },
		{ key: 'shopPrice', label: t('stats.price'), align: 'right', sortable: true }
	]);

	let consumableColumns = $derived<DataTableColumn<TrsItem>[]>([
		{ key: 'id', label: 'ID', align: 'center', sortable: true },
		{ key: 'name', label: 'Name & Artwork', sortable: true, sortValue: (r) => loc(r.name) },
		{ key: 'type', label: 'Category', sortable: false },
		{ key: 'uses', label: t('stats.uses'), align: 'right', sortable: true },
		{ key: 'effectId', label: 'Effect', align: 'center', sortable: true },
		{ key: 'shopPrice', label: t('stats.price'), align: 'right', sortable: true }
	]);

	let filteredClasses = $derived.by(() => {
		return classes.filter((cl) => {
			if (classMoveFilter !== 'all' && cl.classType !== classMoveFilter) return false;
			return true;
		});
	});

	let classColumns = $derived<DataTableColumn<TrsClass>[]>([
		{ key: 'id', label: 'ID', align: 'center', sortable: true },
		{ key: 'name', label: 'Class', sortable: true, sortValue: (r) => loc(r.name) },
		{ key: 'mov', label: t('stats.mov'), align: 'center', sortable: true },
		{ key: 'classType', label: 'Move Type', sortable: true },
		{ key: 'caps', label: 'Stat Caps (STR/SKL/AGI/DEF/MAG/WLV)', sortable: false },
		{ key: 'weapons', label: 'Weapons', sortable: false },
		{ key: 'skills', label: 'Skills & Traits', sortable: false }
	]);

	let skillCategories = $derived.by(() => {
		return [...new Set(skills.map((s) => s.category))].sort();
	});

	let filteredSkills = $derived.by(() => {
		const q = skillSearch.trim().toLowerCase();
		return skills.filter((sk) => {
			if (skillCategoryFilter !== 'all' && sk.category !== skillCategoryFilter) return false;
			if (!q) return true;
			const hay = `${sk.name.en} ${sk.name.ja} ${sk.name.vi} ${sk.key} ${sk.description.en} ${sk.description.ja} ${sk.description.vi} ${sk.formula}`.toLowerCase();
			return hay.includes(q);
		});
	});

	let terrainColumns = $derived<DataTableColumn<TrsTerrain>[]>([
		{ key: 'id', label: 'ID', align: 'center', sortable: true },
		{ key: 'name', label: 'Terrain (Active)', sortable: true, sortValue: (r) => loc(r.name) },
		{ key: 'langs', label: 'EN / JP / VN', sortable: false },
		{ key: 'avoid', label: `${t('stats.avoid')} (%)`, align: 'right', sortable: true },
		{ key: 'def', label: t('stats.def'), align: 'right', sortable: true },
		{ key: 'unk', label: 'Attr Byte', align: 'center', sortable: true }
	]);

	let filteredShops = $derived.by(() => {
		const entries = shops?.entries ?? [];
		const q = shopSearch.trim().toLowerCase();
		return entries.filter((sh) => {
			if (shopKindFilter !== 'all' && sh.kind !== shopKindFilter) return false;
			if (!q) return true;
			if (`#${sh.index} key:${sh.key} ${sh.key}`.includes(q)) return true;
			return sh.items.some((id) => {
				const it = itemsById.get(id);
				if (!it) return false;
				return `${it.name.en} ${it.name.ja} ${it.name.vi}`.toLowerCase().includes(q);
			});
		});
	});

	function shopKindLabel(kind: number): { label: string; cls: string } {
		if (kind === 0) {
			return {
				label: 'Armory (Weapons)',
				cls: 'border-[#9e2a2b]/40 bg-[#fdf2f0] text-[#9e2a2b]'
			};
		}
		if (kind === 3) {
			return {
				label: 'Secret Shop',
				cls: 'border-[#4f4675]/40 bg-[#f4f2fa] text-[#4f4675]'
			};
		}
		return {
			label: 'Vendor (Items)',
			cls: 'border-[#26497a]/40 bg-[#f0f5fc] text-[#26497a]'
		};
	}

	function isBfPath(path?: string | null): boolean {
		return Boolean(path?.includes('portraits_bf'));
	}
</script>

<svelte:head>
	<title>{t('nav.database')} | {t('app.title')}</title>
</svelte:head>

<div class="space-y-6" data-lang={i18n.lang}>
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-3 border-b-2 border-trs-border pb-4 sm:flex-row sm:items-center sm:justify-between"
	>
		<div class="space-y-1">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1">
					<li><a href="{base}/" class="text-trs-heading hover:underline">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5 opacity-60" /></li>
					<li class="font-semibold text-trs-ink">{t('nav.database')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.database')}
			</h1>
			<p class="text-xs text-trs-muted">
				Authoritative SLPS_031.77 tables: {items.length} items, {classes.length} classes, {skills.length} skills, {terrains.length} terrains, and {shops?.entries.length ?? 0} shop inventories.
			</p>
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
		<!-- Warm Olive-Gold Tabs -->
		<div class="flex flex-wrap items-center gap-1.5 border-b border-trs-border pb-2 text-sm">
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'weapons'}
				onclick={() => switchTab('weapons')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'weapons'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Swords class="size-4" />
				<span>{t('db.weaponsMagic')} ({weaponsActiveCount})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'items'}
				onclick={() => switchTab('items')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'items'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Package class="size-4" />
				<span>{t('db.itemsConsumables')} ({itemsActiveCount})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'classes'}
				onclick={() => switchTab('classes')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'classes'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Shield class="size-4" />
				<span>{t('db.classes')} ({classes.length})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'skills'}
				onclick={() => switchTab('skills')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'skills'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Sparkles class="size-4" />
				<span>{t('db.skills')} ({skills.length})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'terrains'}
				onclick={() => switchTab('terrains')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'terrains'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Mountain class="size-4" />
				<span>{t('db.terrains')} ({terrains.length})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'shops'}
				onclick={() => switchTab('shops')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'shops'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<ShoppingBag class="size-4" />
				<span>{t('db.shops')} ({shops?.entries.length ?? 0})</span>
			</button>
		</div>

		<!-- TAB 1 & 2: Weapons & Magic / Items & Consumables -->
		{#if activeTab === 'weapons' || activeTab === 'items'}
			{#if selectedItem}
				{@const owner = selectedItem.exclusiveCharId ? charsById.get(selectedItem.exclusiveCharId) : undefined}
				<div class="trs-scroll-frame p-4">
					<div class="flex flex-wrap items-start justify-between gap-4 border-b border-trs-border pb-3">
						<div class="flex items-center gap-4">
							{#if selectedItem.artworkPath}
								<img
									src={assetUrl(selectedItem.artworkPath)}
									alt={loc(selectedItem.name)}
									class="pixelated size-20 shrink-0 rounded-lg border border-trs-border bg-[#efe4c2]/60 object-contain p-1.5"
								/>
							{/if}
							<div class="flex items-center gap-3">
								<span
									class="inline-flex shrink-0 items-center justify-center rounded-md border border-trs-border/80 bg-[#efe4c2]/80 p-1"
								>
									<span
										class="pixelated inline-block shrink-0"
										style={spriteIconStyle(itemIconIndex(selectedItem), 2)}
										aria-hidden="true"
									></span>
								</span>
								<div>
									<h2 class="font-display text-lg font-bold text-trs-heading">
										{loc(selectedItem.name)}
										<span class="ml-1 font-mono text-xs text-trs-muted">#{selectedItem.id}</span>
									</h2>
									<p class="text-xs text-trs-muted">
										{weaponTypeLabel(selectedItem.type)} · Grade {selectedItem.grade} · Effect #{selectedItem.effectId} · {selectedItem.pricePerUse}G/use
										{#if owner}
											· Exclusive to
											<button
												type="button"
												onclick={() => (inspectedChar = owner)}
												class="font-semibold text-trs-heading underline hover:text-trs-gold"
											>
												{loc(owner.name)}
											</button>
										{/if}
									</p>
								</div>
							</div>
						</div>
						<button
							type="button"
							onclick={() => (selectedItem = null)}
							aria-label={t('app.close')}
							class="rounded-lg border border-trs-border bg-trs-surface p-1.5 text-trs-muted hover:text-trs-ink"
						>
							<X class="size-4" />
						</button>
					</div>
					<div class="mt-3 grid grid-cols-1 gap-3 md:grid-cols-3">
						<div class="trs-scroll-inset p-3 text-xs">
							<div class="mb-1 font-bold text-trs-heading">EN · {selectedItem.name.en}</div>
							<p class="text-trs-ink">{selectedItem.description.en || '—'}</p>
						</div>
						<div class="trs-scroll-inset p-3 text-xs">
							<div class="mb-1 font-bold text-trs-heading">JP · {selectedItem.name.ja}</div>
							<p class="text-trs-ink">{selectedItem.description.ja || '—'}</p>
						</div>
						<div class="trs-scroll-inset p-3 text-xs">
							<div class="mb-1 font-bold text-trs-heading">VN · {selectedItem.name.vi}</div>
							<p class="text-trs-ink">{selectedItem.description.vi || '—'}</p>
						</div>
					</div>
				</div>
			{/if}

			{#if activeTab === 'weapons'}
				<DataTable
					rows={filteredWeapons}
					columns={weaponColumns}
					bind:searchQuery={weaponSearch}
					searchKeys={(r) =>
						`${r.id} ${r.name.en} ${r.name.ja} ${r.name.vi} ${r.description.en} ${r.description.ja} ${r.description.vi}`
					}
					title={t('db.weaponsMagic')}
					subtitle="Click any row to inspect 80×80 transparent PS1 weapon artwork and tri-lingual EN / JP / VN descriptions"
					pageSize={40}
					initialSortKey="id"
					onRowClick={(row) => (selectedItem = row)}
				>
					{#snippet filters()}
						<select
							bind:value={weaponTypeFilter}
							class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 text-xs font-semibold text-trs-ink"
						>
							<option value="all">{t('app.all')} Weapon Types</option>
							{#each WEAPON_TYPE_LABELS as lbl, tid}
								<option value={tid}>{loc(lbl)}</option>
							{/each}
						</select>
						{#if weaponStubCount > 0}
							<label class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-bg/60 px-2.5 py-1.5 text-xs font-semibold text-trs-ink">
								<input type="checkbox" bind:checked={includeWeaponStubs} class="rounded text-[#a47418]" />
								<span>Include stubs ({weaponStubCount})</span>
							</label>
						{/if}
					{/snippet}

					{#snippet cell(row, col)}
						{#if col.key === 'id'}
							<span class="font-mono text-xs text-trs-muted">#{row.id}</span>
						{:else if col.key === 'name'}
							<div class="flex items-center gap-3">
								{#if row.artworkPath}
									<img
										src={assetUrl(row.artworkPath)}
										alt={loc(row.name)}
										loading="lazy"
										class="pixelated size-14 shrink-0 rounded-lg border border-trs-border/70 bg-[#efe4c2]/60 object-contain p-1"
									/>
								{:else}
									<span
										class="inline-flex size-14 shrink-0 items-center justify-center rounded-lg border border-trs-border/70 bg-[#efe4c2]/60"
									>
										<span
											class="pixelated inline-block"
											style={spriteIconStyle(itemIconIndex(row), 2)}
											aria-hidden="true"
										></span>
									</span>
								{/if}
								<div class="min-w-0">
									<div class="flex items-center gap-1.5 font-semibold text-trs-ink">
										<span
											class="pixelated inline-block shrink-0 rounded-xs border border-trs-border/50 bg-[#efe4c2]/80"
											style={spriteIconStyle(itemIconIndex(row), 1)}
											aria-hidden="true"
										></span>
										<span>{loc(row.name)}</span>
										{#if row.isStub}
											<span class="rounded bg-trs-surface-alt px-1 text-[10px] text-trs-muted">stub</span>
										{/if}
									</div>
									<div class="mt-0.5 max-w-xs truncate text-[11px] text-trs-muted">
										{loc(row.description)}
									</div>
								</div>
							</div>
						{:else if col.key === 'type'}
							<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-xs font-semibold text-trs-ink">
								{weaponTypeLabel(row.type)}
							</span>
						{:else if col.key === 'range'}
							<span class="font-mono text-xs text-trs-ink">
								{row.minRange === row.maxRange ? row.minRange : `${row.minRange}–${row.maxRange}`}
							</span>
						{:else if col.key === 'shopPrice'}
							<span class="font-mono text-xs font-semibold text-trs-heading">
								{row.shopPrice > 0 ? `${row.shopPrice}G` : '—'}
							</span>
						{:else}
							<span class="font-mono text-xs text-trs-ink">{row[col.key as keyof TrsItem]}</span>
						{/if}
					{/snippet}
				</DataTable>
			{:else}
				<DataTable
					rows={filteredItems}
					columns={consumableColumns}
					bind:searchQuery={itemSearch}
					searchKeys={(r) =>
						`${r.id} ${r.name.en} ${r.name.ja} ${r.name.vi} ${r.description.en} ${r.description.ja} ${r.description.vi}`
					}
					title={t('db.itemsConsumables')}
					subtitle="Click any row to inspect 80×80 transparent PS1 item artwork and tri-lingual EN / JP / VN descriptions"
					pageSize={40}
					initialSortKey="id"
					onRowClick={(row) => (selectedItem = row)}
				>
					{#snippet filters()}
						{#if itemStubCount > 0}
							<label class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-bg/60 px-2.5 py-1.5 text-xs font-semibold text-trs-ink">
								<input type="checkbox" bind:checked={includeItemStubs} class="rounded text-[#a47418]" />
								<span>Include stubs ({itemStubCount})</span>
							</label>
						{/if}
					{/snippet}

					{#snippet cell(row, col)}
						{#if col.key === 'id'}
							<span class="font-mono text-xs text-trs-muted">#{row.id}</span>
						{:else if col.key === 'name'}
							<div class="flex items-center gap-3">
								{#if row.artworkPath}
									<img
										src={assetUrl(row.artworkPath)}
										alt={loc(row.name)}
										loading="lazy"
										class="pixelated size-14 shrink-0 rounded-lg border border-trs-border/70 bg-[#efe4c2]/60 object-contain p-1"
									/>
								{:else}
									<span
										class="inline-flex size-14 shrink-0 items-center justify-center rounded-lg border border-trs-border/70 bg-[#efe4c2]/60"
									>
										<span
											class="pixelated inline-block"
											style={spriteIconStyle(itemIconIndex(row), 2)}
											aria-hidden="true"
										></span>
									</span>
								{/if}
								<div class="min-w-0">
									<div class="flex items-center gap-1.5 font-semibold text-trs-ink">
										<span
											class="pixelated inline-block shrink-0 rounded-xs border border-trs-border/50 bg-[#efe4c2]/80"
											style={spriteIconStyle(itemIconIndex(row), 1)}
											aria-hidden="true"
										></span>
										<span>{loc(row.name)}</span>
										{#if row.isStub}
											<span class="rounded bg-trs-surface-alt px-1 text-[10px] text-trs-muted">stub</span>
										{/if}
									</div>
									<div class="mt-0.5 max-w-md truncate text-[11px] text-trs-muted">
										{loc(row.description)}
									</div>
								</div>
							</div>
						{:else if col.key === 'type'}
							<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-xs font-semibold text-trs-ink">
								{weaponTypeLabel(row.type)}
							</span>
						{:else if col.key === 'effectId'}
							<span class="font-mono text-xs text-trs-muted">
								{row.effectId > 0 ? `#${row.effectId}` : '—'}
							</span>
						{:else if col.key === 'shopPrice'}
							<span class="font-mono text-xs font-semibold text-trs-heading">
								{row.shopPrice > 0 ? `${row.shopPrice}G` : '—'}
							</span>
						{:else}
							<span class="font-mono text-xs text-trs-ink">{row[col.key as keyof TrsItem]}</span>
						{/if}
					{/snippet}
				</DataTable>
			{/if}

		<!-- TAB 2: Classes -->
		{:else if activeTab === 'classes'}
			<DataTable
				rows={filteredClasses}
				columns={classColumns}
				bind:searchQuery={classSearch}
				searchKeys={(r) => `${r.id} ${r.name.en} ${r.name.ja} ${r.name.vi}`}
				title={t('db.classes')}
				subtitle="All 152 ROM class slots with BF501–BF652 class cards, stat caps, weapon permissions, and innate skills"
				pageSize={40}
				initialSortKey="id"
			>
				{#snippet filters()}
					<select
						bind:value={classMoveFilter}
						class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 text-xs font-semibold text-trs-ink"
					>
						<option value="all">{t('app.all')} Movement</option>
						<option value={0}>Foot (0)</option>
						<option value={1}>Mounted (1)</option>
						<option value={2}>Flying (2)</option>
					</select>
				{/snippet}

				{#snippet cell(row, col)}
					{#if col.key === 'id'}
						<span class="font-mono text-xs text-trs-muted">#{row.id}</span>
					{:else if col.key === 'name'}
						<div class="flex items-center gap-2.5">
							{#if row.classPortraitPath}
								<PortraitBox
									portraitPath={row.classPortraitPath}
									alt={loc(row.name)}
									size="sm"
									rounded={false}
								/>
							{/if}
							<div>
								<div class="font-semibold text-trs-ink">{loc(row.name)}</div>
								{#if row.classBaseHp}
									<div class="font-mono text-[10px] text-trs-muted">Base HP {row.classBaseHp}</div>
								{/if}
							</div>
						</div>
					{:else if col.key === 'mov'}
						<span class="font-mono font-bold text-trs-heading">{row.mov}</span>
					{:else if col.key === 'classType'}
						<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-xs font-semibold text-trs-ink">
							{CLASS_TYPE_NAMES[row.classType] ?? `Type ${row.classType}`}
						</span>
					{:else if col.key === 'caps'}
						<div class="flex flex-wrap gap-1 font-mono text-[11px]">
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">HP {row.maxHpCap ?? 60}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">STR {row.caps.str}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">SKL {row.caps.skl}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">AGI {row.caps.agi}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">DEF {row.caps.def}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">MAG {row.caps.mag}</span>
							<span class="rounded bg-trs-surface-alt px-1.5 py-0.5">WLV {row.caps.wlv}</span>
						</div>
					{:else if col.key === 'weapons'}
						<div class="flex flex-wrap gap-1">
							{#each row.weaponFlags ?? [] as allowed, i}
								{#if allowed && WEAPON_TYPE_LABELS[i]}
									<span class="rounded border border-trs-gold/40 bg-trs-gold-soft px-1.5 py-0.5 text-[10px] font-semibold text-trs-heading">
										{loc(WEAPON_TYPE_LABELS[i])}
									</span>
								{/if}
							{/each}
						</div>
					{:else if col.key === 'skills'}
						<div class="flex flex-wrap items-center gap-1">
							{#each row.skillIds ?? [] as sid}
								{@const sk = skillsById.get(sid)}
								{#if sk}
									<SkillBadge skill={sk} compact />
								{:else}
									<SkillBadge skillId={sid} compact />
								{/if}
							{/each}
							{#each row.unitTypeFlags ?? [] as flag, i}
								{#if flag && UNIT_TYPE_LABELS[i]}
									<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-[10px] text-trs-muted">
										{loc(UNIT_TYPE_LABELS[i])}
									</span>
								{/if}
							{/each}
						</div>
					{/if}
				{/snippet}
			</DataTable>

		<!-- TAB 3: Skills -->
		{:else if activeTab === 'skills'}
			<div class="space-y-4">
				<div class="trs-card flex flex-wrap items-center gap-3 p-3 text-xs">
					<input
						type="text"
						bind:value={skillSearch}
						placeholder="Search skill name, formula, or description…"
						class="min-w-52 flex-1 rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold"
					/>
					<select
						bind:value={skillCategoryFilter}
						class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 text-xs font-semibold text-trs-ink"
					>
						<option value="all">{t('app.all')} Categories ({skills.length})</option>
						{#each skillCategories as cat}
							<option value={cat}>{cat}</option>
						{/each}
					</select>

					<div class="inline-flex rounded-lg border border-trs-border bg-trs-surface-alt p-0.5">
						<button
							type="button"
							onclick={() => (skillViewMode = 'list')}
							class="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-bold transition-colors {skillViewMode === 'list'
								? 'bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
								: 'text-trs-muted hover:text-trs-ink'}"
						>
							<List class="size-3.5" />
							<span>{t('status.viewList')}</span>
						</button>
						<button
							type="button"
							onclick={() => (skillViewMode = 'cards')}
							class="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-xs font-bold transition-colors {skillViewMode === 'cards'
								? 'bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
								: 'text-trs-muted hover:text-trs-ink'}"
						>
							<LayoutGrid class="size-3.5" />
							<span>{t('status.viewCards')}</span>
						</button>
					</div>
				</div>

				{#if skillViewMode === 'list'}
					<div class="trs-card-shell">
						<div class="trs-card-inner overflow-x-auto p-3 sm:p-4">
							<table class="min-w-full align-top text-xs">
								<thead>
									<tr class="border-b-2 border-trs-border text-left text-trs-heading">
										<th class="py-2.5 pr-3 font-semibold">{t('db.skills')}</th>
										<th class="px-3 py-2.5 font-semibold">Effect &amp; Formula</th>
										<th class="px-3 py-2.5 font-semibold">Learners &amp; Classes</th>
									</tr>
								</thead>
								<tbody class="divide-y divide-trs-border/60">
									{#each filteredSkills as sk}
										<tr class="hover:bg-trs-surface-alt/50">
											<td class="py-3 pr-3 whitespace-nowrap">
												<div class="flex items-center gap-2.5">
													<span class="inline-flex shrink-0 items-center justify-center rounded border border-[#b8a567] bg-[#f6efd9] p-1 shadow-2xs">
														<span
															class="pixelated inline-block"
															style={skillIconStyle(sk.iconIndex ?? 208, 2)}
															aria-hidden="true"
														></span>
													</span>
													<div>
														<div class="font-display text-sm font-bold text-trs-heading">
															{loc(sk.name)}
															<span class="ml-1 font-mono text-[11px] font-normal text-trs-muted">#{sk.id}</span>
														</div>
														<div class="mt-0.5 flex items-center gap-1.5">
															<span class="rounded-full border border-trs-gold/40 bg-trs-gold-soft px-2 py-0.5 text-[10px] font-semibold text-trs-heading">
																{sk.category}
															</span>
															<code class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
																{sk.maskHex}
															</code>
														</div>
													</div>
												</div>
											</td>
											<td class="max-w-md px-3 py-3">
												<p class="leading-relaxed text-trs-ink">{loc(sk.description)}</p>
												<div class="mt-1.5 inline-block rounded border border-trs-border/70 bg-trs-surface-alt/80 px-2 py-0.5 font-mono text-[11px] text-trs-heading">
													{sk.formula}
												</div>
											</td>
											<td class="px-3 py-3">
												<div class="space-y-1.5">
													{#if sk.learners.characters.length > 0}
														<div class="flex flex-wrap gap-1.5">
															{#each sk.learners.characters as lr}
																{@const ch = charsById.get(lr.charId)}
																{@const reqCl = lr.requiredClassId ? classesById.get(lr.requiredClassId) : undefined}
																{#if ch}
																	<button
																		type="button"
																		onclick={() => (inspectedChar = ch)}
																		class="inline-flex items-center gap-1.5 rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink hover:border-trs-gold"
																	>
																		<PortraitBox
																			portraitId={ch.portraitId}
																			portraitPath={ch.portraitPath}
																			transparentBg={isBfPath(ch.portraitPath)}
																			size="xs"
																		/>
																		<span>{loc(ch.name)}</span>
																		<span class="font-mono text-[10px] text-trs-heading">
																			Lv {lr.level}{reqCl ? ` (${loc(reqCl.name)})` : ''}
																		</span>
																	</button>
																{/if}
															{/each}
														</div>
													{/if}
													{#if sk.learners.classes.length > 0}
														<div class="flex flex-wrap gap-1">
															{#each sk.learners.classes as cid}
																{@const cl = classesById.get(cid)}
																<button
																	type="button"
																	onclick={() => {
																		classSearch = cl ? loc(cl.name) : String(cid);
																		switchTab('classes');
																	}}
																	class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-[11px] font-medium text-trs-ink hover:border-trs-gold"
																>
																	{cl ? loc(cl.name) : `Class #${cid}`}
																</button>
															{/each}
														</div>
													{/if}
													{#if sk.learners.characters.length === 0 && sk.learners.classes.length === 0}
														<span class="text-[11px] text-trs-muted">—</span>
													{/if}
												</div>
											</td>
										</tr>
									{/each}
								</tbody>
							</table>
						</div>
					</div>
				{:else}
					<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
						{#each filteredSkills as sk}
							<article class="trs-scroll-frame flex flex-col justify-between p-4">
								<div>
									<div class="flex flex-wrap items-start justify-between gap-2 border-b border-trs-border pb-2.5">
										<div class="flex items-center gap-2.5">
											<span class="inline-flex shrink-0 items-center justify-center rounded border border-[#b8a567] bg-[#f6efd9] p-1 shadow-2xs">
												<span
													class="pixelated inline-block"
													style={skillIconStyle(sk.iconIndex ?? 208, 2)}
													aria-hidden="true"
												></span>
											</span>
											<h2 class="font-display text-base font-bold text-trs-heading">
												{loc(sk.name)}
												<span class="ml-1 font-mono text-xs text-trs-muted">#{sk.id}</span>
											</h2>
										</div>
										<div class="flex items-center gap-1.5 text-[11px]">
											<span class="rounded-full border border-trs-gold/40 bg-trs-gold-soft px-2 py-0.5 font-semibold text-trs-heading">
												{sk.category}
											</span>
											<code class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
												{sk.maskHex}
											</code>
										</div>
									</div>

									<p class="mt-2.5 text-xs leading-relaxed text-trs-ink">
										{loc(sk.description)}
									</p>

									<div class="mt-2 rounded-lg border border-trs-border/70 bg-trs-surface-alt/70 px-2.5 py-1.5 font-mono text-[11px] text-trs-heading">
										Formula: {sk.formula}
									</div>
								</div>

								<!-- Learner Reverse-Index -->
								<div class="mt-3 space-y-2 border-t border-trs-border/70 pt-3 text-xs">
									<div>
										<span class="text-[11px] font-bold tracking-wide text-trs-muted uppercase">
											Character Learners ({sk.learners.characters.length})
										</span>
										{#if sk.learners.characters.length === 0}
											<p class="text-[11px] text-trs-muted">None via character level-up.</p>
										{:else}
											<div class="mt-1 flex flex-wrap gap-1.5">
												{#each sk.learners.characters as lr}
													{@const ch = charsById.get(lr.charId)}
													{@const reqCl = lr.requiredClassId ? classesById.get(lr.requiredClassId) : undefined}
													{#if ch}
														<button
															type="button"
															onclick={() => (inspectedChar = ch)}
															class="inline-flex items-center gap-1.5 rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink hover:border-trs-gold"
														>
															<PortraitBox
																portraitId={ch.portraitId}
																portraitPath={ch.portraitPath}
																transparentBg={isBfPath(ch.portraitPath)}
																size="xs"
															/>
															<span>{loc(ch.name)}</span>
															<span class="font-mono text-[10px] text-trs-heading">
																Lv {lr.level}{reqCl ? ` (${loc(reqCl.name)})` : ''}
															</span>
														</button>
													{/if}
												{/each}
											</div>
										{/if}
									</div>

									{#if sk.learners.classes.length > 0}
										<div>
											<span class="text-[11px] font-bold tracking-wide text-trs-muted uppercase">
												Innate Classes ({sk.learners.classes.length})
											</span>
											<div class="mt-1 flex flex-wrap gap-1">
												{#each sk.learners.classes as cid}
													{@const cl = classesById.get(cid)}
													<button
														type="button"
														onclick={() => {
															classSearch = cl ? loc(cl.name) : String(cid);
															switchTab('classes');
														}}
														class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 text-[11px] text-trs-ink hover:border-trs-gold"
													>
														{cl ? loc(cl.name) : `Class #${cid}`}
													</button>
												{/each}
											</div>
										</div>
									{/if}
								</div>
							</article>
						{/each}
					</div>
				{/if}
			</div>

		<!-- TAB 4: Terrains -->
		{:else if activeTab === 'terrains'}
			<DataTable
				rows={terrains}
				columns={terrainColumns}
				bind:searchQuery={terrainSearch}
				searchKeys={(r) => `${r.id} ${r.name.en} ${r.name.ja} ${r.name.vi}`}
				title={t('db.terrains')}
				subtitle="27 ROM terrain entries from 0xA0B08 (linked to /maps/ hover tooltips)"
				pageSize={30}
				initialSortKey="id"
			>
				{#snippet cell(row, col)}
					{#if col.key === 'id'}
						<span class="font-mono text-xs text-trs-muted">#{row.id}</span>
					{:else if col.key === 'name'}
						<span class="font-semibold text-trs-ink">{loc(row.name)}</span>
					{:else if col.key === 'langs'}
						<span class="text-xs text-trs-muted">
							{row.name.en} · {row.name.ja} · {row.name.vi}
						</span>
					{:else if col.key === 'avoid'}
						<span class="font-mono font-semibold text-[#1d754e]">
							+{row.avoid}%
						</span>
					{:else if col.key === 'def'}
						<span class="font-mono font-semibold text-[#26497a]">
							+{row.def}
						</span>
					{:else}
						<span class="font-mono text-xs text-trs-muted">{row.unk}</span>
					{/if}
				{/snippet}
			</DataTable>

		<!-- TAB 5: Shops -->
		{:else}
			<div class="space-y-4">
				<div class="trs-card flex flex-wrap items-center gap-3 p-3 text-xs">
					<input
						type="text"
						bind:value={shopSearch}
						placeholder="Search shop item or key…"
						class="min-w-52 flex-1 rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold"
					/>
					<select
						bind:value={shopKindFilter}
						class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 text-xs font-semibold text-trs-ink"
					>
						<option value="all">{t('app.all')} Shops ({shops?.entries.length ?? 0})</option>
						<option value={0}>Armory (Weapons)</option>
						<option value={1}>Vendor (Items)</option>
						<option value={3}>Secret Shops</option>
					</select>
				</div>

				<div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
					{#each filteredShops as sh}
						{@const badge = shopKindLabel(sh.kind)}
						<div class="trs-scroll-frame flex flex-col p-4">
							<div class="mb-3 flex items-center justify-between gap-2 border-b border-trs-border pb-2">
								<div>
									<span class="font-mono text-xs font-bold text-trs-heading">
										Shop #{sh.index}
									</span>
									<span class="ml-1.5 font-mono text-[11px] text-trs-muted">
										Key {sh.key} · Sub {sh.sub}
									</span>
								</div>
								<span class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {badge.cls}">
									{badge.label}
								</span>
							</div>

							<ul class="space-y-1.5 text-xs">
								{#each sh.items as itemId}
									{@const it = itemsById.get(itemId)}
									<li class="flex items-center justify-between gap-2 rounded-lg border border-trs-border/60 bg-trs-surface px-2.5 py-1.5">
										<div class="flex min-w-0 items-center gap-2">
											{#if it}
												<span
													class="pixelated inline-block shrink-0 rounded-xs border border-trs-border/60 bg-[#efe4c2]/80"
													style={spriteIconStyle(itemIconIndex(it), 1)}
													aria-hidden="true"
												></span>
												<span class="truncate font-semibold text-trs-ink">{loc(it.name)}</span>
											{:else}
												<span class="text-trs-muted">Item #{itemId}</span>
											{/if}
										</div>
										<span class="shrink-0 font-mono text-[11px] font-bold text-trs-heading">
											{it && it.shopPrice > 0 ? `${it.shopPrice}G` : '—'}
										</span>
									</li>
								{/each}
							</ul>
						</div>
					{/each}
				</div>
			</div>
		{/if}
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
		<div class="relative z-10 max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-xl">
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
