<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import {
		ArrowDown,
		ArrowUp,
		ArrowUpDown,
		ChevronLeft,
		ChevronRight,
		LayoutGrid,
		List,
		MapPin,
		Mountain,
		Package,
		Search,
		Shield,
		ShoppingBag,
		Sparkles,
		Swords,
		X
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import ChibiUnitIcon from '$lib/components/ChibiUnitIcon.svelte';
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
		LocalizedText,
		ShopMapRef,
		SkillLearnerCharacter,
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
		maps?: ShopMapRef[];
	}

	interface ShopsPayload {
		entries: RuntimeShopEntry[];
		chapterOrder: number[];
		pairs: Array<{ first: number; second: number }>;
	}

	type TabId = 'weapons' | 'items' | 'classes' | 'skills' | 'terrains' | 'shops';
	type PageSizeOption = 5 | 10 | 20;
	type ShopPageSizeOption = 6 | 9 | 12;

	const PAGE_SIZE_OPTIONS: readonly PageSizeOption[] = [5, 10, 20];
	const SHOP_PAGE_SIZE_OPTIONS: readonly ShopPageSizeOption[] = [6, 9, 12];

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
	let weaponExclusiveOnly = $state(false);
	let includeWeaponStubs = $state(false);
	let weaponSortKey = $state<string>('id');
	let weaponSortDir = $state<'asc' | 'desc'>('asc');
	let weaponPageSize = $state<PageSizeOption>(10);
	let weaponPage = $state(1);

	let itemSearch = $state('');
	let itemExclusiveOnly = $state(false);
	let includeItemStubs = $state(false);
	let itemSortKey = $state<string>('id');
	let itemSortDir = $state<'asc' | 'desc'>('asc');
	let itemPageSize = $state<PageSizeOption>(10);
	let itemPage = $state(1);

	let hoveredItem = $state<TrsItem | null>(null);
	let hoverPos = $state({ left: 16, top: 16 });
	let inspectedChar = $state<Character | null>(null);

	let classSearch = $state('');
	let classMoveFilter = $state<number | 'all'>('all');
	let classPageSize = $state<PageSizeOption>(10);

	let skillSearch = $state('');
	let skillCategoryFilter = $state('all');
	let skillViewMode = $state<'list' | 'cards'>('list');

	let terrainSearch = $state('');

	let shopSearch = $state('');
	let shopKindFilter = $state<number | 'all'>('all');
	let shopPageSize = $state<ShopPageSizeOption>(9);
	let shopPage = $state(1);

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

	const VALID_TABS: readonly TabId[] = [
		'weapons',
		'items',
		'classes',
		'skills',
		'terrains',
		'shops'
	];

	function applyHashFromLocation() {
		const h = readHash();
		if (h && (VALID_TABS as readonly string[]).includes(h)) {
			activeTab = h as TabId;
			hoveredItem = null;
			return;
		}
		const qTab = page.url.searchParams.get('tab');
		const qQuery = page.url.searchParams.get('q') ?? '';
		if (qTab && (VALID_TABS as readonly string[]).includes(qTab)) {
			activeTab = qTab as TabId;
			if (qQuery) {
				if (qTab === 'weapons') weaponSearch = qQuery;
				if (qTab === 'items') itemSearch = qQuery;
				if (qTab === 'classes') classSearch = qQuery;
				if (qTab === 'skills') skillSearch = qQuery;
				if (qTab === 'terrains') terrainSearch = qQuery;
				if (qTab === 'shops') shopSearch = qQuery;
			}
		}
	}

	onMount(() => {
		applyHashFromLocation();
	});

	function switchTab(tab: TabId) {
		activeTab = tab;
		hoveredItem = null;
		pushHash(tab);
	}

	function isWeaponItem(it: TrsItem): boolean {
		return it.itemGroup ? it.itemGroup === 'weapon' : it.type <= 9;
	}

	function getItemOwners(it: TrsItem): Character[] {
		const ids = it.exclusiveCharIds?.length
			? it.exclusiveCharIds
			: it.exclusiveCharId
				? [it.exclusiveCharId]
				: [];
		const out: Character[] = [];
		for (const cid of ids) {
			const ch = charsById.get(cid);
			if (ch) out.push(ch);
		}
		return out;
	}

	function weaponTypeLabel(typeIdx: number): string {
		if (typeIdx >= 0 && typeIdx < WEAPON_TYPE_LABELS.length) {
			return loc(WEAPON_TYPE_LABELS[typeIdx]);
		}
		return 'Item';
	}

	function positionHoverCard(target: HTMLElement | null, clientX?: number, clientY?: number) {
		if (typeof window === 'undefined') return;
		const cardW = 360;
		const cardH = 310;
		const pad = 12;
		let left = clientX != null ? clientX + 18 : 16;
		let top = clientY != null ? clientY + 14 : 16;
		if (target && (clientX == null || clientY == null)) {
			const rect = target.getBoundingClientRect();
			left = Math.min(rect.left + 80, window.innerWidth - cardW - pad);
			top = rect.bottom + 6;
		}
		if (left + cardW > window.innerWidth - pad) {
			left = clientX != null ? clientX - cardW - 18 : window.innerWidth - cardW - pad;
		}
		if (left < pad) left = pad;
		if (top + cardH > window.innerHeight - pad) {
			top = Math.max(
				pad,
				clientY != null ? clientY - cardH - 14 : window.innerHeight - cardH - pad
			);
		}
		hoverPos = { left: Math.round(left), top: Math.round(top) };
	}

	function showItemHover(item: TrsItem, e: MouseEvent | FocusEvent) {
		hoveredItem = item;
		const target = e.currentTarget as HTMLElement | null;
		if ('clientX' in e && typeof e.clientX === 'number' && (e.clientX !== 0 || e.clientY !== 0)) {
			positionHoverCard(target, e.clientX, e.clientY);
		} else {
			positionHoverCard(target);
		}
	}

	function moveItemHover(e: MouseEvent) {
		if (!hoveredItem) return;
		positionHoverCard(e.currentTarget as HTMLElement | null, e.clientX, e.clientY);
	}

	function hideItemHover() {
		hoveredItem = null;
	}

	function itemSearchMatch(it: TrsItem, q: string): boolean {
		if (!q) return true;
		const ownerNames = getItemOwners(it)
			.map((c) => `${c.name.en} ${c.name.ja} ${c.name.vi}`)
			.join(' ');
		const usage = it.usageNote ? `${it.usageNote.en} ${it.usageNote.ja} ${it.usageNote.vi}` : '';
		const hay = `${it.id} ${it.name.en} ${it.name.ja} ${it.name.vi} ${it.description.en} ${it.description.ja} ${it.description.vi} ${usage} ${ownerNames} ${weaponTypeLabel(it.type)}`.toLowerCase();
		return hay.includes(q);
	}

	function sortItemRows(
		rows: TrsItem[],
		columns: DataTableColumn<TrsItem>[],
		sortKey: string,
		sortDir: 'asc' | 'desc'
	): TrsItem[] {
		if (!sortKey) return rows;
		const col = columns.find((c) => c.key === sortKey);
		if (!col) return rows;
		const dir = sortDir === 'asc' ? 1 : -1;
		return [...rows].sort((a, b) => {
			const va = col.sortValue ? col.sortValue(a) : a[col.key as keyof TrsItem];
			const vb = col.sortValue ? col.sortValue(b) : b[col.key as keyof TrsItem];
			if (va == null && vb == null) return 0;
			if (va == null) return 1;
			if (vb == null) return -1;
			if (typeof va === 'number' && typeof vb === 'number') {
				return (va - vb) * dir;
			}
			return String(va).localeCompare(String(vb), undefined, { numeric: true }) * dir;
		});
	}

	function pageButtons(current: number, total: number): Array<number | 'ellipsis'> {
		if (total <= 7) {
			return Array.from({ length: total }, (_, i) => i + 1);
		}
		const out: Array<number | 'ellipsis'> = [1];
		const start = Math.max(2, current - 1);
		const end = Math.min(total - 1, current + 1);
		if (start > 2) out.push('ellipsis');
		for (let p = start; p <= end; p++) out.push(p);
		if (end < total - 1) out.push('ellipsis');
		out.push(total);
		return out;
	}

	function showingRangeLabel(current: number, size: number, total: number): string {
		const from = total === 0 ? 0 : (current - 1) * size + 1;
		const to = Math.min(total, current * size);
		return t('db.showingRange')
			.replace('{from}', String(from))
			.replace('{to}', String(to))
			.replace('{total}', String(total));
	}

	let weaponsActiveCount = $derived(items.filter((i) => !i.isStub && isWeaponItem(i)).length);
	let itemsActiveCount = $derived(items.filter((i) => !i.isStub && !isWeaponItem(i)).length);
	let weaponStubCount = $derived(items.filter((i) => i.isStub && isWeaponItem(i)).length);
	let itemStubCount = $derived(items.filter((i) => i.isStub && !isWeaponItem(i)).length);
	let weaponExclusiveCount = $derived(items.filter((i) => !i.isStub && isWeaponItem(i) && i.exclusiveCharId > 0).length);
	let itemExclusiveCount = $derived(items.filter((i) => !i.isStub && !isWeaponItem(i) && i.exclusiveCharId > 0).length);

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

	let filteredWeapons = $derived.by(() => {
		const q = weaponSearch.trim().toLowerCase();
		const matching = items.filter((it) => {
			if (!isWeaponItem(it)) return false;
			if (!includeWeaponStubs && it.isStub) return false;
			if (weaponExclusiveOnly && !it.exclusiveCharId) return false;
			if (weaponTypeFilter !== 'all' && it.type !== weaponTypeFilter) return false;
			return itemSearchMatch(it, q);
		});
		return sortItemRows(matching, weaponColumns, weaponSortKey, weaponSortDir);
	});

	let weaponTotalPages = $derived(Math.max(1, Math.ceil(filteredWeapons.length / weaponPageSize)));
	let pagedWeapons = $derived(
		filteredWeapons.slice((weaponPage - 1) * weaponPageSize, weaponPage * weaponPageSize)
	);

	let filteredItems = $derived.by(() => {
		const q = itemSearch.trim().toLowerCase();
		const matching = items.filter((it) => {
			if (isWeaponItem(it)) return false;
			if (!includeItemStubs && it.isStub) return false;
			if (itemExclusiveOnly && !it.exclusiveCharId) return false;
			return itemSearchMatch(it, q);
		});
		return sortItemRows(matching, consumableColumns, itemSortKey, itemSortDir);
	});

	let itemTotalPages = $derived(Math.max(1, Math.ceil(filteredItems.length / itemPageSize)));
	let pagedItems = $derived(
		filteredItems.slice((itemPage - 1) * itemPageSize, itemPage * itemPageSize)
	);

	$effect(() => {
		void weaponSearch;
		void weaponTypeFilter;
		void weaponExclusiveOnly;
		void includeWeaponStubs;
		void weaponPageSize;
		weaponPage = 1;
	});

	$effect(() => {
		void itemSearch;
		void itemExclusiveOnly;
		void includeItemStubs;
		void itemPageSize;
		itemPage = 1;
	});

	$effect(() => {
		if (weaponPage > weaponTotalPages) weaponPage = 1;
		if (itemPage > itemTotalPages) itemPage = 1;
	});

	function toggleWeaponSort(col: DataTableColumn<TrsItem>) {
		if (col.sortable === false) return;
		if (weaponSortKey === col.key) {
			weaponSortDir = weaponSortDir === 'asc' ? 'desc' : 'asc';
		} else {
			weaponSortKey = col.key;
			weaponSortDir = 'asc';
		}
		weaponPage = 1;
	}

	function toggleItemSort(col: DataTableColumn<TrsItem>) {
		if (col.sortable === false) return;
		if (itemSortKey === col.key) {
			itemSortDir = itemSortDir === 'asc' ? 'desc' : 'asc';
		} else {
			itemSortKey = col.key;
			itemSortDir = 'asc';
		}
		itemPage = 1;
	}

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

	function formatSkillLearnerBadge(lr: SkillLearnerCharacter, reqCl: TrsClass | undefined): string {
		if (lr.source === 'innate' || (lr.level == null && lr.source !== 'promotion' && lr.source !== 'event')) {
			return loc({ en: 'Innate', ja: '初期', vi: 'Sẵn có' });
		}
		if (lr.source === 'promotion') {
			const baseLabel = loc({ en: 'Promo', ja: '昇格', vi: 'Thăng cấp' });
			return reqCl ? `${baseLabel} (${loc(reqCl.name)})` : baseLabel;
		}
		if (lr.source === 'event') {
			return loc({ en: 'Event (Map 14)', ja: 'イベント (14章)', vi: 'Sự kiện (C14)' });
		}
		return `Lv ${lr.level}${reqCl ? ` (${loc(reqCl.name)})` : ''}`;
	}

	function skillLearnerBadgeClass(lr: SkillLearnerCharacter): string {
		if (lr.source === 'innate' || (lr.level == null && lr.source !== 'promotion' && lr.source !== 'event')) {
			return 'text-emerald-800';
		}
		if (lr.source === 'promotion' || lr.source === 'event') {
			return 'text-[#9a5b13]';
		}
		return 'text-trs-heading';
	}

	const SKILL_BOOK_SKILL_ID: Record<number, number> = {
		175: 0, // Earth Saint (Terra)
		176: 1, // Dragon Saint (Astra)
		177: 2, // Heaven Saint (Sol)
		178: 3, // Geomancy (Luna)
		179: 4, // Blazing Wind
		180: 5, // Gale (Vantage)
		181: 6, // Big Shield (Pavise)
		182: 7, // Awareness (Nihil)
		183: 8, // Life or Death (Wrath)
		184: 9, // Continue (Adept)
		185: 10, // Rising Dragon (Draco)
		186: 11, // Steal
		187: 12, // Warp
		188: 18, // Mug
		189: 19, // Picklock (Locktouch)
		190: 20, // Charge (Flurry)
		191: 17, // Re-move (Canto)
		192: 22, // Elite (Paragon)
		193: 41, // Anti-Evil (Slayer)
		194: 32, // Forest Fighter (Forester)
		195: 33, // Plain Fighter (Plainsman)
		196: 34, // Mountain Fighter (Mountaineer)
		197: 35, // Sea Fighter (Seafarer)
		198: 36, // Frontier Fighter (Frontiersman)
		200: 38 // City Fighter (Urbanite)
	};

	function getTaughtSkillInfo(
		itemId: number
	): { iconIndex: number; name: LocalizedText; skill?: TrsSkill } | null {
		if (itemId === 199) {
			return {
				iconIndex: 20,
				name: { en: 'Desert Fighter', ja: '砂漠の戦士', vi: 'Chiến Binh Sa Mạc' }
			};
		}
		const sid = SKILL_BOOK_SKILL_ID[itemId];
		if (sid === undefined) return null;
		const sk = skillsById.get(sid);
		if (!sk) return null;
		return {
			iconIndex: sk.iconIndex ?? 208,
			name: sk.name,
			skill: sk
		};
	}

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
			if (
				(sh.maps ?? []).some((m) =>
					`${m.mapId ?? ''} ${m.label.en} ${m.label.ja} ${m.label.vi} ${m.kind ?? ''}`
						.toLowerCase()
						.includes(q)
				)
			) {
				return true;
			}
			return sh.items.some((id) => {
				const it = itemsById.get(id);
				if (!it) return false;
				return `${it.name.en} ${it.name.ja} ${it.name.vi}`.toLowerCase().includes(q);
			});
		});
	});

	let shopTotalPages = $derived(Math.max(1, Math.ceil(filteredShops.length / shopPageSize)));
	let pagedShops = $derived(
		filteredShops.slice((shopPage - 1) * shopPageSize, shopPage * shopPageSize)
	);

	$effect(() => {
		void shopSearch;
		void shopKindFilter;
		void shopPageSize;
		shopPage = 1;
	});

	$effect(() => {
		if (shopPage > shopTotalPages) shopPage = 1;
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

{#snippet paginationBar(
	currentPage: number,
	totalPages: number,
	totalCount: number,
	pageSize: number,
	onPageChange: (p: number) => void,
	onSizeChange: (s: number) => void,
	sizeOptions: readonly number[] = PAGE_SIZE_OPTIONS
)}
	<div class="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-trs-border/70 pt-3 text-xs">
		<div class="flex flex-wrap items-center gap-3">
			<span class="font-medium text-trs-muted">
				{showingRangeLabel(currentPage, pageSize, totalCount)}
			</span>
			<div class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt px-2 py-1">
				<span class="pr-1 font-semibold text-trs-muted">{t('db.perPage')}:</span>
				{#each sizeOptions as sz}
					<button
						type="button"
						onclick={() => onSizeChange(sz)}
						class="rounded px-2 py-0.5 font-mono font-bold transition-colors {pageSize === sz
							? 'bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
							: 'text-trs-muted hover:text-trs-ink'}"
					>
						{sz}
					</button>
				{/each}
			</div>
		</div>

		{#if totalPages > 1}
			<div class="inline-flex flex-wrap items-center gap-1">
				<button
					type="button"
					disabled={currentPage <= 1}
					onclick={() => onPageChange(Math.max(1, currentPage - 1))}
					class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
				>
					<ChevronLeft class="size-3.5" />
					<span>{t('db.prev')}</span>
				</button>

				{#each pageButtons(currentPage, totalPages) as token}
					{#if token === 'ellipsis'}
						<span class="px-1.5 font-mono text-trs-muted">…</span>
					{:else}
						<button
							type="button"
							onclick={() => onPageChange(token)}
							aria-current={token === currentPage ? 'page' : undefined}
							class="min-w-7 rounded-lg border px-2 py-1 font-mono font-bold transition-colors {token === currentPage
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-trs-border bg-trs-surface text-trs-ink hover:border-trs-gold'}"
						>
							{token}
						</button>
					{/if}
				{/each}

				<button
					type="button"
					disabled={currentPage >= totalPages}
					onclick={() => onPageChange(Math.min(totalPages, currentPage + 1))}
					class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
				>
					<span>{t('db.next')}</span>
					<ChevronRight class="size-3.5" />
				</button>
			</div>
		{/if}
	</div>
{/snippet}

<!-- TAB 1 & 2: Weapons & Magic / Items & Consumables -->
		{#if activeTab === 'weapons' || activeTab === 'items'}
			{@const isWeaponTab = activeTab === 'weapons'}
			{@const activeCols = isWeaponTab ? weaponColumns : consumableColumns}
			{@const activeRows = isWeaponTab ? filteredWeapons : filteredItems}
			{@const activePaged = isWeaponTab ? pagedWeapons : pagedItems}
			{@const activePage = isWeaponTab ? weaponPage : itemPage}
			{@const activeTotalPages = isWeaponTab ? weaponTotalPages : itemTotalPages}
			{@const activePageSize = isWeaponTab ? weaponPageSize : itemPageSize}
			{@const activeSortKey = isWeaponTab ? weaponSortKey : itemSortKey}
			{@const activeSortDir = isWeaponTab ? weaponSortDir : itemSortDir}
			<div class="flex flex-col rounded-xl border border-trs-border bg-trs-surface-alt/80 p-2">
				<div class="flex flex-col gap-2 px-4 pt-2 pb-4 sm:flex-row sm:items-center sm:justify-between">
					<div>
						<h2 class="font-display text-base font-bold text-trs-heading">
							{isWeaponTab ? t('db.weaponsMagic') : t('db.itemsConsumables')}
						</h2>
						<p class="text-xs font-medium text-trs-muted">{t('db.hoverInspectHint')}</p>
					</div>
					<div class="inline-flex items-center gap-1 self-start rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs sm:self-auto">
						<span class="pr-1 font-semibold text-trs-muted">{t('db.perPage')}:</span>
						{#each PAGE_SIZE_OPTIONS as sz}
							<button
								type="button"
								onclick={() => {
									if (isWeaponTab) weaponPageSize = sz;
									else itemPageSize = sz;
								}}
								class="rounded px-2 py-0.5 font-mono font-bold transition-colors {activePageSize === sz
									? 'bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
									: 'text-trs-muted hover:text-trs-ink'}"
							>
								{sz}
							</button>
						{/each}
					</div>
				</div>

				<!-- Search & Filters -->
				<div class="mb-2 rounded-lg border border-trs-border/70 bg-trs-surface p-3 shadow-xs sm:p-4">
					<div class="flex flex-col gap-3 lg:flex-row lg:items-center">
						<div class="relative flex-1">
							<div class="pointer-events-none absolute inset-y-0 left-0 flex w-10 items-center justify-center text-trs-muted">
								<Search class="size-4" aria-hidden="true" />
							</div>
							{#if isWeaponTab}
								<input
									type="text"
									bind:value={weaponSearch}
									placeholder={t('app.search')}
									class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-2 pr-9 pl-10 text-sm text-trs-ink placeholder:text-trs-muted/75 focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
								/>
								{#if weaponSearch}
									<button
										type="button"
										onclick={() => (weaponSearch = '')}
										aria-label={t('app.clear')}
										class="absolute inset-y-0 right-0 flex w-9 items-center justify-center text-trs-muted hover:text-trs-ink"
									>
										<X class="size-4" />
									</button>
								{/if}
							{:else}
								<input
									type="text"
									bind:value={itemSearch}
									placeholder={t('app.search')}
									class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-2 pr-9 pl-10 text-sm text-trs-ink placeholder:text-trs-muted/75 focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
								/>
								{#if itemSearch}
									<button
										type="button"
										onclick={() => (itemSearch = '')}
										aria-label={t('app.clear')}
										class="absolute inset-y-0 right-0 flex w-9 items-center justify-center text-trs-muted hover:text-trs-ink"
									>
										<X class="size-4" />
									</button>
								{/if}
							{/if}
						</div>

						<div class="flex flex-wrap items-center gap-2">
							{#if isWeaponTab}
								<select
									bind:value={weaponTypeFilter}
									class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 text-xs font-semibold text-trs-ink"
								>
									<option value="all">{t('app.all')} Weapon Types</option>
									{#each WEAPON_TYPE_LABELS as lbl, tid}
										<option value={tid}>{loc(lbl)}</option>
									{/each}
								</select>
								<label
									class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors {weaponExclusiveOnly
										? 'border-[#1d754e]/60 bg-[#eff8f3] text-[#1d754e]'
										: 'border-trs-border bg-trs-bg/60 text-trs-ink hover:border-trs-gold'}"
								>
									<input type="checkbox" bind:checked={weaponExclusiveOnly} class="rounded text-[#1d754e]" />
									<span>{loc({ en: 'Exclusive only', ja: '専用のみ', vi: 'Chỉ đồ độc quyền' })} ({weaponExclusiveCount})</span>
								</label>
								{#if weaponStubCount > 0}
									<label class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-bg/60 px-2.5 py-1.5 text-xs font-semibold text-trs-ink">
										<input type="checkbox" bind:checked={includeWeaponStubs} class="rounded text-[#a47418]" />
										<span>Include stubs ({weaponStubCount})</span>
									</label>
								{/if}
							{:else}
								<label
									class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition-colors {itemExclusiveOnly
										? 'border-[#1d754e]/60 bg-[#eff8f3] text-[#1d754e]'
										: 'border-trs-border bg-trs-bg/60 text-trs-ink hover:border-trs-gold'}"
								>
									<input type="checkbox" bind:checked={itemExclusiveOnly} class="rounded text-[#1d754e]" />
									<span>{loc({ en: 'Exclusive only', ja: '専用のみ', vi: 'Chỉ đồ độc quyền' })} ({itemExclusiveCount})</span>
								</label>
								{#if itemStubCount > 0}
									<label class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-bg/60 px-2.5 py-1.5 text-xs font-semibold text-trs-ink">
										<input type="checkbox" bind:checked={includeItemStubs} class="rounded text-[#a47418]" />
										<span>Include stubs ({itemStubCount})</span>
									</label>
								{/if}
							{/if}
						</div>

						<div class="text-xs font-semibold whitespace-nowrap text-trs-muted">
							{activeRows.length} {t('app.results')}
						</div>
					</div>
				</div>

				<!-- Table -->
				<div class="grow rounded-lg border border-trs-border/70 bg-trs-surface p-3 shadow-xs sm:p-4">
					<div class="min-w-full overflow-x-auto rounded-sm">
						<table class="min-w-full align-middle text-sm">
							<thead>
								<tr>
									{#each activeCols as col}
										<th
											class="border-b-2 border-trs-border pb-3 pr-3 pl-2 font-semibold whitespace-nowrap text-trs-heading {col.align === 'right'
												? 'text-right'
												: col.align === 'center'
													? 'text-center'
													: 'text-left'}"
										>
											{#if col.sortable !== false}
												<button
													type="button"
													onclick={() => (isWeaponTab ? toggleWeaponSort(col) : toggleItemSort(col))}
													class="inline-flex items-center gap-1 hover:text-trs-gold focus:outline-none"
												>
													<span>{col.label}</span>
													{#if activeSortKey === col.key}
														{#if activeSortDir === 'asc'}
															<ArrowUp class="size-3.5 text-trs-gold" />
														{:else}
															<ArrowDown class="size-3.5 text-trs-gold" />
														{/if}
													{:else}
														<ArrowUpDown class="size-3.5 opacity-35" />
													{/if}
												</button>
											{:else}
												<span>{col.label}</span>
											{/if}
										</th>
									{/each}
								</tr>
							</thead>
							<tbody>
								{#if activePaged.length === 0}
									<tr>
										<td colspan={activeCols.length} class="py-10 text-center text-sm text-trs-muted">
											{t('app.noResults')}
										</td>
									</tr>
								{:else}
									{#each activePaged as row (row.id)}
										<tr
											tabindex="0"
											onmouseenter={(e) => showItemHover(row, e)}
											onmousemove={moveItemHover}
											onmouseleave={hideItemHover}
											onfocusin={(e) => showItemHover(row, e)}
											onfocusout={hideItemHover}
											class="border-b border-trs-border/60 transition-colors hover:bg-trs-gold-soft/60 focus:bg-trs-gold-soft/60 focus:outline-none"
										>
											{#each activeCols as col}
												<td
													class="py-2.5 pr-3 pl-2 {col.align === 'right'
														? 'text-right'
														: col.align === 'center'
															? 'text-center'
															: 'text-left'}"
												>
													{#if col.key === 'id'}
														<span class="font-mono text-xs text-trs-muted">#{row.id}</span>
													{:else if col.key === 'name'}
														{@const taughtSkill = getTaughtSkillInfo(row.id)}
														{@const ownerChars = getItemOwners(row)}
														<div class="flex items-center gap-3">
															{#if row.artworkPath}
																<img
																	src={assetUrl(row.artworkPath)}
																	alt={loc(row.name)}
																	loading="lazy"
																	class="pixelated size-16 shrink-0 rounded-lg border border-trs-border/70 bg-[#efe4c2]/60 object-contain p-1"
																/>
															{:else}
																<span
																	class="inline-flex size-16 shrink-0 items-center justify-center rounded-lg border border-trs-border/70 bg-[#efe4c2]/60"
																>
																	<span
																		class="pixelated inline-block"
																		style={spriteIconStyle(itemIconIndex(row), 2)}
																		aria-hidden="true"
																	></span>
																</span>
															{/if}
															<div class="min-w-0">
																<div class="flex items-center gap-2 font-semibold text-trs-ink">
																	<span
																		class="pixelated inline-block shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80"
																		style={spriteIconStyle(itemIconIndex(row), 2)}
																		aria-hidden="true"
																	></span>
																	<span>{loc(row.name)}</span>
																	{#if row.isStub}
																		<span class="rounded bg-trs-surface-alt px-1 text-[10px] text-trs-muted">stub</span>
																	{/if}
																</div>
																<div class="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-trs-muted">
																	<span class="max-w-md truncate">{loc(row.description)}</span>
																	{#if taughtSkill}
																		<span
																			class="inline-flex shrink-0 items-center gap-1 rounded border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 text-[10px] font-bold text-[#6e440c]"
																		>
																			<span
																				class="pixelated inline-block shrink-0"
																				style={skillIconStyle(taughtSkill.iconIndex, 1)}
																				aria-hidden="true"
																			></span>
																			<span>{loc(taughtSkill.name)}</span>
																		</span>
																	{/if}
																</div>
																{#if row.usageNote}
																	<p class="mt-1 max-w-xl whitespace-pre-line text-[11px] leading-snug text-trs-ink/85">
																		{loc(row.usageNote)}
																	</p>
																{/if}
																{#if ownerChars.length > 0}
																	<div class="mt-1.5 flex flex-wrap items-center gap-1.5">
																		{#each ownerChars as oc (oc.id)}
																			<button
																				type="button"
																				onclick={(e) => {
																					e.stopPropagation();
																					hideItemHover();
																					inspectedChar = oc;
																				}}
																				class="inline-flex items-center gap-1.5 rounded-full border border-[#1d754e]/45 bg-[#eff8f3] px-2 py-0.5 text-[11px] font-bold text-[#1d754e] hover:border-[#1d754e]"
																			>
																				<PortraitBox
																					portraitId={oc.portraitId}
																					portraitPath={oc.portraitPath}
																					transparentBg={isBfPath(oc.portraitPath)}
																					size="xs"
																				/>
																				<span>{loc(oc.name)}</span>
																			</button>
																		{/each}
																	</div>
																{/if}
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
												</td>
											{/each}
										</tr>
									{/each}
								{/if}
							</tbody>
						</table>
					</div>

					{@render paginationBar(
						activePage,
						activeTotalPages,
						activeRows.length,
						activePageSize,
						(p) => {
							hoveredItem = null;
							if (isWeaponTab) weaponPage = p;
							else itemPage = p;
						},
						(sz) => {
							hoveredItem = null;
							if (isWeaponTab) {
								weaponPageSize = sz as PageSizeOption;
								weaponPage = 1;
							} else {
								itemPageSize = sz as PageSizeOption;
								itemPage = 1;
							}
						}
					)}
				</div>
			</div>

		<!-- TAB 2: Classes -->
		{:else if activeTab === 'classes'}
			<DataTable
				rows={filteredClasses}
				columns={classColumns}
				bind:searchQuery={classSearch}
				searchKeys={(r) => `${r.id} ${r.name.en} ${r.name.ja} ${r.name.vi}`}
				title={t('db.classes')}
				subtitle="All 152 ROM class slots with BF501–BF652 class cards, stat caps, weapon permissions, and innate skills"
				pageSize={classPageSize}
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
					<div class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-bg/60 px-2 py-1 text-xs">
						<span class="pr-1 font-semibold text-trs-muted">{t('db.perPage')}:</span>
						{#each PAGE_SIZE_OPTIONS as sz}
							<button
								type="button"
								onclick={() => (classPageSize = sz)}
								class="rounded px-2 py-0.5 font-mono font-bold transition-colors {classPageSize === sz
									? 'bg-[#c89a3c] text-[#2b1e10]'
									: 'text-trs-muted hover:text-trs-ink'}"
							>
								{sz}
							</button>
						{/each}
					</div>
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
							{#if row.mapSpritePath}
								<ChibiUnitIcon path={row.mapSpritePath} alt={loc(row.name)} size={40} />
							{/if}
							{#if row.altMapSpritePath}
								<ChibiUnitIcon
									path={row.altMapSpritePath}
									alt={`${loc(row.name)} (Alt)`}
									size={40}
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
																		<span class="font-mono text-[10px] {skillLearnerBadgeClass(lr)}">
																			{formatSkillLearnerBadge(lr, reqCl)}
																		</span>
																	</button>
																{/if}
															{/each}
														</div>
													{/if}
													{#if sk.learners.classes.length > 0}
														<div class="flex flex-wrap gap-1.5">
															{#each sk.learners.classes as cid}
																{@const cl = classesById.get(cid)}
																<button
																	type="button"
																	onclick={() => {
																		classSearch = cl ? loc(cl.name) : String(cid);
																		switchTab('classes');
																	}}
																	class="inline-flex items-center gap-1.5 rounded-md border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] font-medium text-trs-ink hover:border-trs-gold"
																>
																	{#if cl?.classPortraitPath}
																		<img
																			src={assetUrl(cl.classPortraitPath)}
																			alt={loc(cl.name)}
																			loading="lazy"
																			class="pixelated size-7 shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80 object-contain"
																		/>
																	{:else if cl?.mapSpritePath}
																		<ChibiUnitIcon path={cl.mapSpritePath} alt={loc(cl.name)} size={24} />
																	{/if}
																	<span>{cl ? loc(cl.name) : `Class #${cid}`}</span>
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
											<p class="text-[11px] text-trs-muted">
												{loc({
													en: 'None (no playable learners).',
													ja: '習得する味方ユニットなし',
													vi: 'Không có tướng điều khiển sở hữu.'
												})}
											</p>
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
															<span class="font-mono text-[10px] {skillLearnerBadgeClass(lr)}">
																{formatSkillLearnerBadge(lr, reqCl)}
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
											<div class="mt-1 flex flex-wrap gap-1.5">
												{#each sk.learners.classes as cid}
													{@const cl = classesById.get(cid)}
													<button
														type="button"
														onclick={() => {
															classSearch = cl ? loc(cl.name) : String(cid);
															switchTab('classes');
														}}
														class="inline-flex items-center gap-1.5 rounded-md border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-medium text-trs-ink hover:border-trs-gold"
													>
														{#if cl?.classPortraitPath}
															<img
																src={assetUrl(cl.classPortraitPath)}
																alt={loc(cl.name)}
																loading="lazy"
																class="pixelated size-7 shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80 object-contain"
															/>
														{:else if cl?.mapSpritePath}
															<ChibiUnitIcon path={cl.mapSpritePath} alt={loc(cl.name)} size={24} />
														{/if}
														<span>{cl ? loc(cl.name) : `Class #${cid}`}</span>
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
						placeholder="Search shop item, map, or key…"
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
					<div class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-bg/60 px-2 py-1">
						<span class="pr-1 font-semibold text-trs-muted">{t('db.perPage')}:</span>
						{#each SHOP_PAGE_SIZE_OPTIONS as sz}
							<button
								type="button"
								onclick={() => (shopPageSize = sz)}
								class="rounded px-2 py-0.5 font-mono font-bold transition-colors {shopPageSize === sz
									? 'bg-[#c89a3c] text-[#2b1e10]'
									: 'text-trs-muted hover:text-trs-ink'}"
							>
								{sz}
							</button>
						{/each}
					</div>
				</div>

				<div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
					{#each pagedShops as sh}
						{@const badge = shopKindLabel(sh.kind)}
						<div class="trs-scroll-frame flex flex-col p-4">
							<div class="mb-2.5 flex items-center justify-between gap-2 border-b border-trs-border pb-2">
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

							<div class="mb-3 space-y-1">
								<div class="text-[10px] font-bold tracking-wide text-trs-muted uppercase">
									{t('db.shopLocations')}
								</div>
								{#if (sh.maps ?? []).length > 0}
									<div class="flex flex-wrap gap-1.5">
										{#each sh.maps ?? [] as m}
											{#if m.mapId}
												<a
													href="{base}/maps/?id={m.mapId}"
													class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e]/60 bg-[#eee4c4] px-2 py-0.5 text-[11px] font-semibold text-[#6e440c] transition hover:border-[#6e440c] hover:bg-[#e4d5a6]"
												>
													<MapPin class="size-3 shrink-0" aria-hidden="true" />
													<span>
														{loc(m.label)}{m.x != null && m.y != null ? ` (${m.x}, ${m.y})` : ''}
													</span>
												</a>
											{:else}
												<span class="inline-flex items-center gap-1 rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] text-trs-muted">
													<MapPin class="size-3 shrink-0" aria-hidden="true" />
													<span>{loc(m.label)}</span>
												</span>
											{/if}
										{/each}
									</div>
								{:else}
									<span class="inline-flex items-center gap-1 rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] text-trs-muted">
										{t('db.shopWorldOrUnused')}
									</span>
								{/if}
							</div>

							<ul class="space-y-1.5 text-xs">
								{#each sh.items as itemId}
									{@const it = itemsById.get(itemId)}
									<li class="flex items-center justify-between gap-2 rounded-lg border border-trs-border/60 bg-trs-surface px-2.5 py-1.5">
										<div class="flex min-w-0 items-center gap-2">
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

				<div class="trs-card px-4 pb-3 pt-1">
					{@render paginationBar(
						shopPage,
						shopTotalPages,
						filteredShops.length,
						shopPageSize,
						(p) => (shopPage = p),
						(sz) => {
							shopPageSize = sz as ShopPageSizeOption;
							shopPage = 1;
						},
						SHOP_PAGE_SIZE_OPTIONS
					)}
				</div>
			</div>
		{/if}
	{/if}
</div>

<!-- Viewport-clamped Item / Weapon Hover Popover (single active language) -->
{#if hoveredItem}
	{@const owners = getItemOwners(hoveredItem)}
	{@const isWeapon = isWeaponItem(hoveredItem)}
	{@const hoveredTaughtSkill = getTaughtSkillInfo(hoveredItem.id)}
	<div
		role="tooltip"
		style="left: {hoverPos.left}px; top: {hoverPos.top}px;"
		class="pointer-events-none fixed z-50 w-[356px] max-w-[calc(100vw-24px)] rounded-xl border-2 border-[#8f7a3e] bg-[#f6efd9] p-3.5 text-xs text-[#2b1e10] shadow-xl"
	>
		<div class="flex items-start gap-3 border-b border-trs-border/80 pb-2.5">
			{#if hoveredItem.artworkPath}
				<img
					src={assetUrl(hoveredItem.artworkPath)}
					alt={loc(hoveredItem.name)}
					class="pixelated size-24 shrink-0 rounded-lg border border-trs-border bg-[#efe4c2]/60 object-contain p-1"
				/>
			{:else}
				<span class="inline-flex size-24 shrink-0 items-center justify-center rounded-lg border border-trs-border bg-[#efe4c2]/60">
					<span
						class="pixelated inline-block"
						style={spriteIconStyle(itemIconIndex(hoveredItem), 3)}
						aria-hidden="true"
					></span>
				</span>
			{/if}
			<div class="min-w-0 flex-1 space-y-1.5">
				<div class="flex items-start justify-between gap-2">
					<div class="flex min-w-0 items-center gap-2">
						<span
							class="pixelated inline-block shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80"
							style={spriteIconStyle(itemIconIndex(hoveredItem), 2)}
							aria-hidden="true"
						></span>
						<h3 class="font-display text-base leading-tight font-bold text-trs-heading">
							{loc(hoveredItem.name)}
						</h3>
					</div>
					<span class="shrink-0 font-mono text-[11px] font-semibold text-trs-muted">
						#{hoveredItem.id}
					</span>
				</div>
				<div class="flex flex-wrap items-center gap-1">
					<span class="rounded-full border border-trs-border bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-trs-heading">
						{weaponTypeLabel(hoveredItem.type)}
					</span>
					{#if hoveredItem.grade > 0}
						<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
							Wlv {hoveredItem.grade}
						</span>
					{/if}
					{#each owners as oc (oc.id)}
						<span class="inline-flex items-center gap-1 rounded-full border border-[#1d754e]/40 bg-[#eff8f3] px-2 py-0.5 text-[10px] font-bold text-[#1d754e]">
							<PortraitBox
								portraitId={oc.portraitId}
								portraitPath={oc.portraitPath}
								transparentBg={isBfPath(oc.portraitPath)}
								size="xs"
							/>
							<span>{loc(oc.name)}</span>
						</span>
					{/each}
				</div>
			</div>
		</div>

		{#if isWeapon}
			<div class="mt-2.5 grid grid-cols-4 gap-1.5 text-center font-mono text-[11px]">
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.atk')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.atk}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.hit')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.hit}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.crit')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.crit}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.wt')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.weight}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.uses')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.uses}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.range')}</div>
					<div class="font-bold text-trs-ink">
						{hoveredItem.minRange === hoveredItem.maxRange
							? hoveredItem.minRange
							: `${hoveredItem.minRange}–${hoveredItem.maxRange}`}
					</div>
				</div>
				<div class="col-span-2 rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.price')}</div>
					<div class="font-bold text-trs-heading">
						{hoveredItem.shopPrice > 0 ? `${hoveredItem.shopPrice}G` : '—'}
					</div>
				</div>
			</div>
		{:else}
			<div class="mt-2.5 grid grid-cols-3 gap-1.5 text-center font-mono text-[11px]">
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.uses')}</div>
					<div class="font-bold text-trs-ink">{hoveredItem.uses}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.price')}</div>
					<div class="font-bold text-trs-heading">
						{hoveredItem.shopPrice > 0 ? `${hoveredItem.shopPrice}G` : '—'}
					</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">Effect</div>
					<div class="font-bold text-trs-ink">
						{hoveredItem.effectId > 0 ? `#${hoveredItem.effectId}` : '—'}
					</div>
				</div>
			</div>
		{/if}

		<div class="mt-2.5 rounded-lg border border-trs-border/70 bg-trs-surface px-2.5 py-2 leading-relaxed text-trs-ink">
			<p>{loc(hoveredItem.description) || '—'}</p>
			{#if hoveredItem.usageNote}
				<p class="mt-1.5 whitespace-pre-line border-t border-trs-border/60 pt-1.5 text-[11px] leading-relaxed text-trs-heading/95">
					{loc(hoveredItem.usageNote)}
				</p>
			{/if}
			{#if hoveredTaughtSkill}
				<div class="mt-2 flex items-start gap-2 border-t border-trs-border/60 pt-2">
					<span class="inline-flex shrink-0 items-center rounded border border-[#b8a567] bg-[#f6efd9] p-0.5">
						<span
							class="pixelated inline-block"
							style={skillIconStyle(hoveredTaughtSkill.iconIndex, 1)}
							aria-hidden="true"
						></span>
					</span>
					<div class="min-w-0">
						<div class="text-[11px] font-bold text-trs-heading">{loc(hoveredTaughtSkill.name)}</div>
						{#if hoveredTaughtSkill.skill}
							<p class="text-[11px] text-trs-muted">{loc(hoveredTaughtSkill.skill.description)}</p>
						{/if}
					</div>
				</div>
			{/if}
		</div>
	</div>
{/if}

<!-- Character Status Sheet Modal (single Close button rendered by CharacterStatusSheet) -->
<svelte:window
	onhashchange={applyHashFromLocation}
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
