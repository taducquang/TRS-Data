<script lang="ts">
	import { goto } from '$app/navigation';
	import { base } from '$app/paths';
	import {
		BookOpen,
		Compass,
		Database,
		Film,
		Globe,
		HeartHandshake,
		Home,
		KeyRound,
		Map as MapIcon,
		MessageSquareText,
		Search,
		Sparkles,
		Swords,
		Users
	} from 'lucide-svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import type {
		Character,
		DialogueIndexEntry,
		MapIndexEntry,
		TrsClass,
		TrsItem,
		TrsSkill
	} from '$lib/types';

	interface Props {
		open?: boolean;
	}

	let { open = $bindable(false) }: Props = $props();

	interface PaletteEntry {
		id: string;
		group: string;
		label: string;
		sublabel?: string;
		searchText: string;
		href: string;
		badge?: string;
	}

	let query = $state('');
	let selectedIndex = $state(0);
	let inputEl = $state<HTMLInputElement | null>(null);
	let indexLoaded = $state(false);
	let loadingIndex = $state(false);

	let characters = $state<Character[]>([]);
	let maps = $state<MapIndexEntry[]>([]);
	let items = $state<TrsItem[]>([]);
	let classes = $state<TrsClass[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let dialogues = $state<DialogueIndexEntry[]>([]);

	async function ensureSearchIndex() {
		if (indexLoaded || loadingIndex) return;
		loadingIndex = true;
		try {
			const [charsRes, mapsRes, itemsRes, classesRes, skillsRes, dlgRes] = await Promise.allSettled([
				fetchData<Character[]>('characters.json'),
				fetchData<MapIndexEntry[]>('maps/index.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<DialogueIndexEntry[]>('dialogues/index.json')
			]);
			if (charsRes.status === 'fulfilled') characters = charsRes.value;
			if (mapsRes.status === 'fulfilled') maps = mapsRes.value;
			if (itemsRes.status === 'fulfilled') items = itemsRes.value.filter((x) => !x.isStub);
			if (classesRes.status === 'fulfilled') classes = classesRes.value;
			if (skillsRes.status === 'fulfilled') skills = skillsRes.value;
			if (dlgRes.status === 'fulfilled') dialogues = dlgRes.value;
			indexLoaded = true;
		} finally {
			loadingIndex = false;
		}
	}

	$effect(() => {
		if (open) {
			query = '';
			selectedIndex = 0;
			void ensureSearchIndex();
			queueMicrotask(() => inputEl?.focus());
		}
	});

	let routeEntries = $derived<PaletteEntry[]>([
		{
			id: 'route-home',
			group: t('cmd.routes'),
			label: t('nav.home'),
			sublabel: '/',
			searchText: `${t('nav.home')} home hub archive overview`,
			href: '/'
		},
		{
			id: 'route-walkthrough',
			group: t('cmd.routes'),
			label: t('nav.walkthrough'),
			sublabel: '/walkthrough',
			searchText: `${t('nav.walkthrough')} walkthrough chapters 40 ending slides`,
			href: '/walkthrough'
		},
		{
			id: 'route-maps',
			group: t('cmd.routes'),
			label: t('nav.maps'),
			sublabel: '/maps',
			searchText: `${t('nav.maps')} maps chapters skirmishes udata terrain`,
			href: '/maps'
		},
		{
			id: 'route-characters',
			group: t('cmd.routes'),
			label: t('nav.characters'),
			sublabel: '/characters',
			searchText: `${t('nav.characters')} characters roster heroes bosses growths`,
			href: '/characters'
		},
		{
			id: 'route-regions',
			group: t('cmd.routes'),
			label: t('nav.regions'),
			sublabel: '/regions',
			searchText: `${t('nav.regions')} regions factions lieberia world map`,
			href: '/regions'
		},
		{
			id: 'route-relationships',
			group: t('cmd.routes'),
			label: t('nav.relationships'),
			sublabel: '/relationships',
			searchText: `${t('nav.relationships')} supports relationships aura charisma mug`,
			href: '/relationships'
		},
		{
			id: 'route-database',
			group: t('cmd.routes'),
			label: t('nav.database'),
			sublabel: '/database',
			searchText: `${t('nav.database')} weapons items classes skills terrains shops compendium`,
			href: '/database'
		},
		{
			id: 'route-mechanics',
			group: t('cmd.routes'),
			label: t('nav.mechanics'),
			sublabel: '/mechanics',
			searchText: `${t('nav.mechanics')} mechanics stats crit critical formula calculator awareness skills`,
			href: '/mechanics'
		},
		{
			id: 'route-dialogues',
			group: t('cmd.routes'),
			label: t('nav.dialogues'),
			sublabel: '/dialogues',
			searchText: `${t('nav.dialogues')} dialogues script mb1 mg1 translation`,
			href: '/dialogues'
		},
		{
			id: 'route-animations',
			group: t('cmd.routes'),
			label: t('nav.animations'),
			sublabel: '/animations',
			searchText: `${t('nav.animations')} animations battle sprites portraits`,
			href: '/animations'
		},
		{
			id: 'route-secrets',
			group: t('cmd.routes'),
			label: t('nav.secrets'),
			sublabel: '/secrets',
			searchText: `${t('nav.secrets')} secrets treasures ocus chests skill houses dojo letena rebecca mark plum morse tower`,
			href: '/secrets'
		},
		{
			id: 'route-unused',
			group: t('cmd.routes'),
			label: t('nav.unused'),
			sublabel: '/unused',
			searchText: `${t('nav.unused')} unused cut content explorer`,
			href: '/unused'
		}
	]);

	let results = $derived.by<PaletteEntry[]>(() => {
		const q = query.trim().toLowerCase();
		if (!q) {
			return routeEntries;
		}

		const matched: PaletteEntry[] = [];
		for (const r of routeEntries) {
			if (r.searchText.toLowerCase().includes(q) || r.label.toLowerCase().includes(q)) {
				matched.push(r);
			}
		}

		for (const ch of characters) {
			const hay = `${ch.name.en} ${ch.name.ja} ${ch.name.vi} ${ch.id}`.toLowerCase();
			if (hay.includes(q)) {
				matched.push({
					id: `char-${ch.id}`,
					group: t('cmd.characters'),
					label: loc(ch.name),
					sublabel: `#${ch.id} • ${ch.name.en} / ${ch.name.ja}`,
					searchText: hay,
					href: `/characters?id=${ch.id}`,
					badge:
						ch.role === 'playable' || ch.isPlayable
							? 'Hero'
							: ch.role === 'boss'
								? 'Boss'
								: 'NPC'
				});
			}
			if (matched.length >= 30) break;
		}

		for (const m of maps) {
			if (m.mapId.toLowerCase().includes(q)) {
				matched.push({
					id: `map-${m.mapId}`,
					group: t('cmd.maps'),
					label: m.mapId,
					sublabel: `${m.tilesX}×${m.tilesY} tiles`,
					searchText: m.mapId.toLowerCase(),
					href: `/maps?id=${m.mapId}`,
					badge: 'Map'
				});
			}
			if (matched.length >= 40) break;
		}

		for (const it of items) {
			const hay = `${it.name.en} ${it.name.ja} ${it.name.vi} ${it.id}`.toLowerCase();
			if (hay.includes(q)) {
				matched.push({
					id: `item-${it.id}`,
					group: t('cmd.items'),
					label: loc(it.name),
					sublabel: `${it.name.en} / ${it.name.ja}`,
					searchText: hay,
					href: `/database?tab=items&q=${encodeURIComponent(loc(it.name))}`,
					badge: `#${it.id}`
				});
			}
			if (matched.length >= 50) break;
		}

		for (const cl of classes) {
			const hay = `${cl.name.en} ${cl.name.ja} ${cl.name.vi}`.toLowerCase();
			if (hay.includes(q)) {
				matched.push({
					id: `class-${cl.id}`,
					group: t('cmd.classes'),
					label: loc(cl.name),
					sublabel: `${cl.name.en} / ${cl.name.ja}`,
					searchText: hay,
					href: `/database?tab=classes&q=${encodeURIComponent(loc(cl.name))}`,
					badge: `MOV ${cl.mov}`
				});
			}
			if (matched.length >= 58) break;
		}

		for (const sk of skills) {
			const hay = `${sk.name.en} ${sk.name.ja} ${sk.name.vi} ${sk.key}`.toLowerCase();
			if (hay.includes(q)) {
				matched.push({
					id: `skill-${sk.id}`,
					group: t('cmd.skills'),
					label: loc(sk.name),
					sublabel: sk.formula,
					searchText: hay,
					href: `/database?tab=skills&q=${encodeURIComponent(loc(sk.name))}`,
					badge: sk.category
				});
			}
			if (matched.length >= 64) break;
		}

		for (const d of dialogues) {
			const tEn = d.title?.en ?? '';
			const tJa = d.title?.ja ?? '';
			const tVi = d.title?.vi ?? '';
			const prevAll =
				typeof d.preview === 'string'
					? d.preview
					: d.preview
						? `${d.preview.en} ${d.preview.ja} ${d.preview.vi}`
						: '';
			const hay = `${d.id} ${d.file} ${tEn} ${tJa} ${tVi} ${prevAll}`.toLowerCase();
			if (hay.includes(q)) {
				const prevLoc = loc(d.preview);
				matched.push({
					id: `dlg-${d.id}`,
					group: t('cmd.dialogues'),
					label: d.title ? loc(d.title) : d.file,
					sublabel: prevLoc ? `${d.file} • ${prevLoc}` : d.file,
					searchText: hay,
					href: `/dialogues?file=${encodeURIComponent(d.id)}`,
					badge: d.category
				});
			}
			if (matched.length >= 70) break;
		}

		return matched;
	});

	$effect(() => {
		if (selectedIndex >= results.length) {
			selectedIndex = Math.max(0, results.length - 1);
		}
	});

	function selectEntry(entry: PaletteEntry) {
		open = false;
		const [rawPath, qs] = entry.href.split('?');
		const normalizedPath = rawPath === '/' ? '/' : `${rawPath.replace(/\/+$/, '')}/`;
		const target = qs ? `${base}${normalizedPath}?${qs}` : `${base}${normalizedPath}`;
		void goto(target);
	}

	function handleGlobalKeydown(e: KeyboardEvent) {
		if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
			e.preventDefault();
			open = !open;
			return;
		}
		if (!open) return;

		if (e.key === 'Escape') {
			e.preventDefault();
			e.stopPropagation();
			e.stopImmediatePropagation();
			open = false;
		} else if (e.key === 'ArrowDown') {
			e.preventDefault();
			if (results.length > 0) {
				selectedIndex = (selectedIndex + 1) % results.length;
			}
		} else if (e.key === 'ArrowUp') {
			e.preventDefault();
			if (results.length > 0) {
				selectedIndex = (selectedIndex - 1 + results.length) % results.length;
			}
		} else if (e.key === 'Enter' && results[selectedIndex]) {
			e.preventDefault();
			selectEntry(results[selectedIndex]);
		}
	}

	function iconForGroup(group: string) {
		if (group === t('cmd.characters')) return Users;
		if (group === t('cmd.maps')) return MapIcon;
		if (group === t('cmd.items')) return Swords;
		if (group === t('cmd.classes')) return Compass;
		if (group === t('cmd.skills')) return Sparkles;
		if (group === t('cmd.dialogues')) return MessageSquareText;
		return BookOpen;
	}
</script>

<svelte:window onkeydowncapture={handleGlobalKeydown} />

{#if open}
	<!-- Adapted from Tailkit a-c-command-palettes-01 -->
	<div
		class="fixed inset-0 z-90 overflow-x-hidden overflow-y-auto p-4 md:py-10 lg:px-8 lg:py-16"
		tabindex="-1"
		role="dialog"
		aria-modal="true"
		aria-label={t('cmd.title')}
	>
		<button
			type="button"
			tabindex="-1"
			aria-label={t('app.close')}
			onclick={() => (open = false)}
			class="fixed inset-0 bg-black/55 backdrop-blur-xs"
		></button>
		<div class="relative z-10 mx-auto flex w-full max-w-2xl flex-col" role="document">
			<!-- Search Input -->
			<div
				class="relative flex w-full items-center rounded-xl border border-trs-border bg-trs-surface px-3.5 shadow-2xl"
			>
				<Search class="size-5 shrink-0 text-trs-gold" aria-hidden="true" />
				<input
					bind:this={inputEl}
					bind:value={query}
					type="text"
					class="w-full border-none bg-transparent py-3.5 pr-2 pl-3 text-sm text-trs-ink placeholder:text-trs-muted focus:ring-0 focus:outline-hidden"
					placeholder={t('cmd.placeholder')}
					role="combobox"
					aria-expanded="true"
					aria-controls="trs-cmd-listbox"
					aria-autocomplete="list"
				/>
				{#if loadingIndex}
					<span class="mr-2 text-xs text-trs-muted">…</span>
				{/if}
				<button
					type="button"
					onclick={() => (open = false)}
					class="inline-flex items-center justify-center rounded-md border border-trs-border bg-trs-surface-alt px-2 py-1 text-xs font-semibold text-trs-ink hover:border-trs-gold"
				>
					<span class="text-[#9e2a2b]">ESC</span>
				</button>
			</div>

			<!-- Listbox -->
			{#if results.length > 0}
				<ul
					id="trs-cmd-listbox"
					class="mt-2 max-h-96 overflow-auto rounded-xl border border-trs-border bg-trs-surface py-2 shadow-2xl"
					role="listbox"
				>
					{#each results as item, idx (item.id)}
						{@const Icon = iconForGroup(item.group)}
						<li role="none">
							<button
								type="button"
								role="option"
								aria-selected={idx === selectedIndex}
								onmouseenter={() => (selectedIndex = idx)}
								onclick={() => selectEntry(item)}
								class="flex w-full cursor-pointer items-center justify-between gap-3 px-3.5 py-2 text-left text-sm transition-colors {idx ===
								selectedIndex
									? 'bg-trs-gold-soft text-trs-ink'
									: 'text-trs-muted hover:bg-trs-surface-alt'}"
							>
								<div class="flex min-w-0 items-center gap-2.5">
									<Icon class="size-4 shrink-0 text-trs-gold" aria-hidden="true" />
									<div class="min-w-0">
										<div class="truncate font-semibold text-trs-ink">{item.label}</div>
										{#if item.sublabel}
											<div class="truncate text-xs text-trs-muted">{item.sublabel}</div>
										{/if}
									</div>
								</div>
								<div class="flex shrink-0 items-center gap-1.5">
									{#if item.badge}
										<span
											class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] font-semibold text-trs-heading"
										>
											{item.badge}
										</span>
									{/if}
									<span class="text-[11px] font-medium text-trs-muted">{item.group}</span>
								</div>
							</button>
						</li>
					{/each}
				</ul>
			{:else}
				<div class="mt-2 rounded-xl border border-trs-border bg-trs-surface p-4 shadow-xl">
					<p class="text-center text-sm text-trs-muted">{t('app.noResults')}</p>
				</div>
			{/if}

			<div
				class="mt-2 flex items-center justify-between px-2 text-xs text-white/80"
				data-lang={i18n.lang}
			>
				<span>{t('cmd.hint')}</span>
			</div>
		</div>
	</div>
{/if}
