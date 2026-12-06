<script lang="ts">
	import { onMount } from 'svelte';
	import { browser } from '$app/environment';
	import { goto } from '$app/navigation';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import {
		Award,
		ChevronRight,
		Images,
		LayoutGrid,
		Search,
		Shield,
		Skull,
		Swords,
		Table as TableIcon,
		Tag,
		Users,
		X
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DataTable from '$lib/components/DataTable.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import type {
		Character,
		CharacterGrowths,
		CharacterRosterGroup,
		DataTableColumn,
		RelationshipsData,
		TrsClass,
		TrsItem,
		TrsSkill
	} from '$lib/types';

	type RoleTab = CharacterRosterGroup | 'all';
	type ViewMode = 'grid' | 'table';

	let characters = $state<Character[]>([]);
	let classes = $state<TrsClass[]>([]);
	let items = $state<TrsItem[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let relationships = $state<RelationshipsData | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

	let roleTab = $state<RoleTab>('playable');
	let viewMode = $state<ViewMode>('grid');
	let searchQuery = $state('');

	onMount(async () => {
		try {
			const [ch, cl, it, sk, rel] = await Promise.all([
				fetchData<Character[]>('characters.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<RelationshipsData>('relationships.json')
			]);
			characters = ch;
			classes = cl;
			items = it;
			skills = sk;
			relationships = rel;
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let classMap = $derived(new Map(classes.map((c) => [c.id, c])));
	let itemMap = $derived(new Map(items.map((i) => [i.id, i])));
	let skillMap = $derived(new Map(skills.map((s) => [s.id, s])));
	let charMap = $derived(new Map(characters.map((c) => [c.id, c])));

	let selectedCharId = $derived.by(() => {
		if (!browser) return null;
		const raw = page.url.searchParams.get('id');
		if (!raw) return null;
		const parsed = Number(raw);
		return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
	});

	let selectedChar = $derived(selectedCharId ? (charMap.get(selectedCharId) ?? null) : null);

	const VALID_ROLE_TABS: readonly RoleTab[] = [
		'playable',
		'boss',
		'npc',
		'trial',
		'common_enemy',
		'named_no_portrait',
		'all'
	];

	function applyHashFromLocation() {
		if (!browser) return;
		const h = readHash();
		if (h === 'unused') {
			roleTab = 'named_no_portrait';
			return;
		}
		if (h && (VALID_ROLE_TABS as readonly string[]).includes(h)) {
			roleTab = h as RoleTab;
			return;
		}
		const rawTab = page.url.searchParams.get('tab') ?? page.url.searchParams.get('role');
		if (rawTab === 'unused') {
			roleTab = 'named_no_portrait';
			return;
		}
		if (rawTab && (VALID_ROLE_TABS as readonly string[]).includes(rawTab)) {
			roleTab = rawTab as RoleTab;
		}
	}

	onMount(() => {
		applyHashFromLocation();
	});

	function selectRoleTab(tab: RoleTab) {
		roleTab = tab;
		pushHash(tab);
	}

	function getRosterGroup(ch: Character): CharacterRosterGroup {
		if (ch.rosterGroup) return ch.rosterGroup;
		if (ch.role === 'playable' || ch.isPlayable) return 'playable';
		if (ch.role === 'boss') return 'boss';
		return 'npc';
	}

	let playableCount = $derived(
		characters.filter((c) => getRosterGroup(c) === 'playable').length
	);
	let bossCount = $derived(characters.filter((c) => getRosterGroup(c) === 'boss').length);
	let npcCount = $derived(characters.filter((c) => getRosterGroup(c) === 'npc').length);
	let trialCount = $derived(characters.filter((c) => getRosterGroup(c) === 'trial').length);
	let commonEnemyCount = $derived(
		characters.filter((c) => getRosterGroup(c) === 'common_enemy').length
	);
	let namedNoPortraitCount = $derived(
		characters.filter((c) => getRosterGroup(c) === 'named_no_portrait').length
	);

	let roleFiltered = $derived.by(() => {
		if (roleTab === 'playable') {
			return [...characters]
				.filter((c) => getRosterGroup(c) === 'playable')
				.sort((a, b) => (a.rosterOrder ?? 999) - (b.rosterOrder ?? 999));
		}
		if (roleTab === 'all') return characters;
		return characters.filter((c) => getRosterGroup(c) === roleTab);
	});

	let gridFiltered = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		if (!q) return roleFiltered;
		return roleFiltered.filter((ch) => charSearchText(ch).includes(q));
	});

	function charSearchText(ch: Character): string {
		const clsName = ch.defaultClassId ? classMap.get(ch.defaultClassId) : null;
		const titleText = ch.titles.map((ti) => `${ti.en} ${ti.ja} ${ti.vi}`).join(' ');
		return [
			String(ch.id),
			ch.name.en,
			ch.name.ja,
			ch.name.vi,
			clsName ? `${clsName.name.en} ${clsName.name.ja} ${clsName.name.vi}` : '',
			titleText,
			ch.lore?.origin ? `${ch.lore.origin.en} ${ch.lore.origin.ja} ${ch.lore.origin.vi}` : '',
			ch.lore?.roleSummary ? `${ch.lore.roleSummary.en} ${ch.lore.roleSummary.ja} ${ch.lore.roleSummary.vi}` : ''
		]
			.join(' ')
			.toLowerCase();
	}

	function resolveClassName(classId: number | null): string {
		if (!classId) return '—';
		const cl = classMap.get(classId);
		return cl ? loc(cl.name) : `Class #${classId}`;
	}

	function openCharacter(charId: number) {
		const params = new URLSearchParams(page.url.searchParams);
		params.set('id', String(charId));
		void goto(`${base}/characters/?${params.toString()}`, { noScroll: true, keepFocus: true });
	}

	function closeCharacter() {
		const params = new URLSearchParams(page.url.searchParams);
		params.delete('id');
		const qs = params.toString();
		void goto(qs ? `${base}/characters/?${qs}` : `${base}/characters/`, {
			replaceState: true,
			noScroll: true,
			keepFocus: true
		});
	}

	function growthSum(g: CharacterGrowths): number {
		return g.hp + g.str + g.skl + g.agi + g.luk + g.def + g.wlv + g.mag + g.mov;
	}

	function roleTone(group: CharacterRosterGroup): 'ally' | 'boss' | 'gold' {
		if (group === 'playable') return 'ally';
		if (group === 'boss' || group === 'common_enemy') return 'boss';
		return 'gold';
	}

	function roleBadgeClasses(group: CharacterRosterGroup): string {
		if (group === 'playable') return 'border-emerald-700/35 bg-emerald-100 text-emerald-900';
		if (group === 'boss') return 'border-rose-700/35 bg-rose-100 text-rose-900';
		if (group === 'trial') return 'border-indigo-700/35 bg-indigo-50 text-indigo-900';
		if (group === 'common_enemy') return 'border-stone-500/40 bg-stone-100 text-stone-800';
		if (group === 'named_no_portrait') return 'border-amber-800/35 bg-amber-50 text-amber-900';
		return 'border-amber-700/35 bg-amber-100 text-amber-900';
	}

	function roleLabel(group: CharacterRosterGroup): string {
		if (group === 'playable') return loc({ en: 'Hero', ja: '味方', vi: 'Đồng minh' });
		if (group === 'boss') return loc({ en: 'Boss', ja: 'ボス', vi: 'Boss' });
		if (group === 'trial') return loc({ en: 'Trial', ja: 'トライアル', vi: 'Thử thách' });
		if (group === 'common_enemy') return loc({ en: 'Enemy', ja: '一般敵', vi: 'Địch' });
		if (group === 'named_no_portrait') return loc({ en: 'Unused', ja: '未使用', vi: 'Chưa dùng' });
		return loc({ en: 'NPC', ja: 'NPC', vi: 'NPC' });
	}

	let columns = $derived<DataTableColumn<Character>[]>([
		{
			key: 'id',
			label: '#',
			align: 'left',
			sortValue: (row) => (roleTab === 'playable' ? (row.rosterOrder ?? row.id) : row.id)
		},
		{
			key: 'name',
			label: loc({ en: 'Character', ja: 'キャラクター', vi: 'Nhân vật' }),
			sortValue: (row) => loc(row.name)
		},
		{
			key: 'defaultClassId',
			label: loc({ en: 'Class', ja: 'クラス', vi: 'Lớp' }),
			sortValue: (row) => resolveClassName(row.defaultClassId)
		},
		{
			key: 'baseLevel',
			label: 'Lv',
			align: 'center',
			sortValue: (row) => row.baseLevel ?? 0
		},
		{
			key: 'growths',
			label: loc({ en: 'Growth Total', ja: '成長率計', vi: 'Tổng tăng trưởng' }),
			align: 'right',
			sortValue: (row) => (row.growths ? growthSum(row.growths) : 0)
		},
		{
			key: 'titles',
			label: loc({ en: 'Role & Title', ja: '区分・称号', vi: 'Vai trò & Danh hiệu' }),
			sortable: false
		}
	]);
</script>

<svelte:head>
	<title>
		{selectedChar ? `${loc(selectedChar.name)} — ` : ''}{t('nav.characters')} — {t('app.title')}
	</title>
</svelte:head>

<svelte:window
	onhashchange={applyHashFromLocation}
	onkeydown={(e) => {
		if (e.key === 'Escape' && selectedChar) {
			closeCharacter();
		}
	}}
/>

<div class="space-y-6">
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between"
	>
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.characters')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.characters')}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: `All ${characters.length || 283} archive entries including 62 playable heroes, bosses, ROM units, and key story NPCs with PS1 status sheets, portrait variants, base stats, growth rates, skills, and dialogues.`,
					ja: `SLPS_031.77登録の全ユニットと物語重要NPC（全${characters.length || 283}名・味方62名・ボス・NPC）のPS1ステータスシート、顔グラ差分、能力、成長率、習得スキル、会話を収録。`,
					vi: `Danh bạ ${characters.length || 283} nhân vật gồm 62 anh hùng điều khiển, boss, đơn vị ROM và các NPC cốt truyện quan trọng kèm bảng chỉ số chuẩn PS1, chân dung, kỹ năng và hội thoại.`
				})}
			</p>
		</div>

		<!-- View Switcher -->
		<div class="inline-flex self-start rounded-lg border border-trs-border bg-trs-surface p-1">
			<button
				type="button"
				onclick={() => (viewMode = 'grid')}
				class="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition {viewMode ===
				'grid'
					? 'bg-trs-gold-soft text-trs-heading'
					: 'text-trs-muted hover:text-trs-ink'}"
			>
				<LayoutGrid class="size-4" aria-hidden="true" />
				<span>{loc({ en: 'Portrait Grid', ja: 'グリッド', vi: 'Lưới chân dung' })}</span>
			</button>
			<button
				type="button"
				onclick={() => (viewMode = 'table')}
				class="inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-xs font-semibold transition {viewMode ===
				'table'
					? 'bg-trs-gold-soft text-trs-heading'
					: 'text-trs-muted hover:text-trs-ink'}"
			>
				<TableIcon class="size-4" aria-hidden="true" />
				<span>{loc({ en: 'Data Table', ja: 'テーブル', vi: 'Bảng dữ liệu' })}</span>
			</button>
		</div>
	</div>

	<!-- Role Tabs & Search -->
	<div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
		<div class="flex flex-wrap items-center gap-2" role="tablist" aria-label={t('nav.characters')}>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'playable'}
				onclick={() => selectRoleTab('playable')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'playable'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Users class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabPlayable')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{playableCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'boss'}
				onclick={() => selectRoleTab('boss')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'boss'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Swords class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabBoss')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{bossCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'npc'}
				onclick={() => selectRoleTab('npc')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'npc'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Shield class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabNpc')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{npcCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'trial'}
				onclick={() => selectRoleTab('trial')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'trial'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Award class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabTrial')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{trialCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'common_enemy'}
				onclick={() => selectRoleTab('common_enemy')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'common_enemy'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Skull class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabCommonEnemy')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{commonEnemyCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'named_no_portrait'}
				onclick={() => selectRoleTab('named_no_portrait')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'named_no_portrait'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Tag class="size-3.5" aria-hidden="true" />
				<span>{t('chars.tabNamedNoPortrait')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{namedNoPortraitCount}
				</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={roleTab === 'all'}
				onclick={() => selectRoleTab('all')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {roleTab ===
				'all'
					? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<span>{t('chars.tabAll')}</span>
				<span class="rounded-full bg-trs-surface/80 px-1.5 py-0.5 font-mono text-[10px] text-[#2b1e10]">
					{characters.length}
				</span>
			</button>
		</div>

		{#if viewMode === 'grid'}
			<div class="relative w-full lg:max-w-xs">
				<Search
					class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-trs-muted"
					aria-hidden="true"
				/>
				<input
					type="text"
					bind:value={searchQuery}
					placeholder={loc({
						en: 'Search name, class, title, #ID…',
						ja: '名前・クラス・称号・IDで検索…',
						vi: 'Tìm tên, lớp, danh hiệu, #ID…'
					})}
					class="w-full rounded-lg border border-trs-border bg-trs-surface py-1.5 pr-8 pl-9 text-sm text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
				/>
				{#if searchQuery}
					<button
						type="button"
						onclick={() => (searchQuery = '')}
						class="absolute top-1/2 right-2.5 -translate-y-1/2 text-trs-muted hover:text-trs-ink"
						aria-label={t('app.clear')}
					>
						<X class="size-4" />
					</button>
				{/if}
			</div>
		{/if}
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if viewMode === 'grid'}
		<!-- Portrait Grid (80x80 crisp portraits, clean single-language name, multi-portrait badge) -->
		{#if gridFiltered.length === 0}
			<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.noResults')}</div>
		{:else}
			<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
				{#each gridFiltered as ch (ch.id)}
					{@const role = getRosterGroup(ch)}
					{@const portraitCount = ch.portraits?.length ?? 0}
					<button
						type="button"
						onclick={() => openCharacter(ch.id)}
						class="trs-card group flex flex-col justify-between overflow-hidden text-left transition hover:-translate-y-0.5 hover:border-trs-gold"
					>
						<div class="flex items-start gap-3.5 p-4">
							<PortraitBox
								portraitId={ch.portraitId}
								portraitPath={ch.portraitPath ?? ch.portraits?.[0]?.path ?? null}
								alt={loc(ch.name)}
								size="lg"
								class="size-20!"
								transparentBg={true}
								tone={roleTone(role)}
							/>
							<div class="min-w-0 flex-1 space-y-1">
								<div class="flex flex-wrap items-center justify-between gap-1">
									<span class="font-mono text-[11px] font-bold text-trs-muted">
										#{ch.id}
									</span>
									<span
										class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {roleBadgeClasses(
											role
										)}"
									>
										{roleLabel(role)}
									</span>
								</div>

								<h3
									class="truncate font-display text-base font-bold text-trs-heading group-hover:text-trs-gold-strong"
								>
									{loc(ch.name)}
								</h3>

								<p class="truncate text-xs font-medium text-trs-ink">
									{#if ch.isPortraitOnlyNpc}
										{ch.lore?.origin ? loc(ch.lore.origin) : loc({ en: 'Story NPC', ja: 'ストーリーNPC', vi: 'NPC Cốt truyện' })}
									{:else}
										{resolveClassName(ch.defaultClassId)}
										{#if ch.baseLevel}
											<span class="font-mono text-trs-muted">• Lv {ch.baseLevel}</span>
										{/if}
									{/if}
								</p>

								<div class="flex flex-wrap items-center gap-1 pt-0.5">
									{#if ch.isPortraitOnlyNpc}
										<span class="truncate rounded bg-trs-surface-alt px-1.5 py-0.5 text-[10px] font-medium text-trs-muted">
											{loc({ en: 'Story NPC', ja: 'ストーリーNPC', vi: 'NPC Cốt truyện' })}
										</span>
									{:else if ch.titles.length > 0}
										<span class="truncate rounded bg-trs-surface-alt px-1.5 py-0.5 text-[10px] font-medium text-trs-muted">
											{loc(ch.titles[0])}
										</span>
									{/if}
									{#if portraitCount > 1}
										<span
											class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-[#6e440c]"
										>
											<Images class="size-2.5" aria-hidden="true" />
											<span>
												{loc({
													en: `${portraitCount} Portraits`,
													ja: `${portraitCount}種`,
													vi: `${portraitCount} ảnh`
												})}
											</span>
										</span>
									{/if}
								</div>
							</div>
						</div>

						{#if ch.baseStats}
							<div
								class="grid grid-cols-4 border-t border-trs-border bg-trs-surface-alt/80 px-3 py-2 text-center text-[11px]"
							>
								<div>
									<div class="font-mono font-bold text-trs-ink">
										{ch.baseStats.hp}/{ch.maxHpCap ?? 60}
									</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">HP</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">
										{ch.baseStats.mag > ch.baseStats.str ? ch.baseStats.mag : ch.baseStats.str}
									</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">
										{ch.baseStats.mag > ch.baseStats.str ? 'MAG' : 'STR'}
									</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.baseStats.skl}</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">SKL</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.baseStats.agi}</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">AGI</div>
								</div>
							</div>
						{:else if ch.growths}
							<div
								class="grid grid-cols-4 border-t border-trs-border bg-trs-surface-alt/80 px-3 py-2 text-center text-[11px]"
							>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.growths.hp}%</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">HP</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.growths.str}%</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">STR</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.growths.skl}%</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">SKL</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.growths.agi}%</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">AGI</div>
								</div>
							</div>
						{:else if ch.isPortraitOnlyNpc}
							<div
								class="grid grid-cols-2 border-t border-trs-border bg-trs-surface-alt/80 px-3 py-2 text-center text-[11px]"
							>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.dialogueRefs?.length ?? 0}</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">
										{loc({ en: 'Dialogues', ja: '会話', vi: 'Hội thoại' })}
									</div>
								</div>
								<div>
									<div class="font-mono font-bold text-trs-ink">{ch.portraitId ?? '—'}</div>
									<div class="text-[9px] font-semibold text-trs-muted uppercase">
										{loc({ en: 'Portrait', ja: '顔グラ', vi: 'Chân dung' })}
									</div>
								</div>
							</div>
						{/if}
					</button>
				{/each}
			</div>
		{/if}
	{:else}
		<!-- DataTable View -->
		<DataTable
			rows={roleFiltered}
			{columns}
			bind:searchQuery
			searchKeys={charSearchText}
			searchPlaceholder={loc({
				en: 'Search character name, class, title, #ID…',
				ja: 'キャラ名・クラス・称号・IDで検索…',
				vi: 'Tìm tên nhân vật, lớp, danh hiệu, #ID…'
			})}
			pageSize={50}
			onRowClick={(row) => openCharacter(row.id)}
		>
			{#snippet cell(row, col)}
				{@const role = getRosterGroup(row)}
				{@const portraitCount = row.portraits?.length ?? 0}
				{#if col.key === 'id'}
					<span class="font-mono text-xs font-bold text-trs-muted">#{row.id}</span>
				{:else if col.key === 'name'}
					<div class="flex items-center gap-3">
						<PortraitBox
							portraitId={row.portraitId}
							portraitPath={row.portraitPath ?? row.portraits?.[0]?.path ?? null}
							alt={loc(row.name)}
							size="md"
							transparentBg={true}
							tone={roleTone(role)}
						/>
						<div class="flex items-center gap-2">
							<span class="font-semibold text-trs-heading">{loc(row.name)}</span>
							{#if portraitCount > 1}
								<span
									class="inline-flex items-center gap-1 rounded-full border border-[#8f7a3e] bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-[#6e440c]"
								>
									<Images class="size-2.5" aria-hidden="true" />
									<span>
										{loc({
											en: `${portraitCount} Portraits`,
											ja: `${portraitCount}種`,
											vi: `${portraitCount} ảnh`
										})}
									</span>
								</span>
							{/if}
						</div>
					</div>
				{:else if col.key === 'defaultClassId'}
					<span class="text-xs font-medium text-trs-ink">
						{row.isPortraitOnlyNpc
							? loc({ en: 'Story NPC', ja: 'ストーリーNPC', vi: 'NPC Cốt truyện' })
							: resolveClassName(row.defaultClassId)}
					</span>
				{:else if col.key === 'baseLevel'}
					<span class="font-mono text-xs text-trs-ink">{row.baseLevel ?? '—'}</span>
				{:else if col.key === 'growths'}
					<span class="font-mono text-xs font-semibold text-trs-heading">
						{row.growths ? `${growthSum(row.growths)}%` : '—'}
					</span>
				{:else if col.key === 'titles'}
					<div class="flex flex-wrap gap-1">
						<span class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {roleBadgeClasses(role)}">
							{roleLabel(role)}
						</span>
						{#if row.isPortraitOnlyNpc && row.lore?.origin}
							<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[10px] font-medium text-trs-ink">
								{loc(row.lore.origin)}
							</span>
						{/if}
						{#each row.titles as ti}
							<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[10px] font-medium text-trs-ink">
								{loc(ti)}
							</span>
						{/each}
					</div>
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</div>

<!-- PS1 Character Status Sheet Modal (?id=<charId>) -->
{#if selectedChar}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-3 backdrop-blur-xs sm:p-6"
		role="dialog"
		aria-modal="true"
		aria-label={loc(selectedChar.name)}
	>
		<button
			type="button"
			onclick={closeCharacter}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>

		<div class="relative z-10 max-h-[92vh] w-full max-w-5xl overflow-x-hidden overflow-y-auto overscroll-contain">
			<CharacterStatusSheet
				character={selectedChar}
				classesById={classMap}
				itemsById={itemMap}
				skillsById={skillMap}
				charactersById={charMap}
				{relationships}
				onSelectCharacter={(cid) => openCharacter(cid)}
				onClose={closeCharacter}
			/>
		</div>
	</div>
{/if}
