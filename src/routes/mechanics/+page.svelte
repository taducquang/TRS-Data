<script lang="ts">
	import { onMount } from 'svelte';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import {
		BookOpen,
		Calculator,
		RotateCcw,
		Scale,
		ShieldAlert,
		Sparkles,
		Swords,
		Zap
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DuelSimulator from '$lib/components/DuelSimulator.svelte';
	import ItemHoverCard, { computeItemHoverPos } from '$lib/components/ItemHoverCard.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
	import type {
		AnimationsManifest,
		BattlePalettesData,
		BattleSpriteMapData,
		Character,
		LocalizedText,
		MechanicsCalculatorParams,
		MechanicsData,
		MechanicsFormula,
		RelationshipsData,
		TrsClass,
		TrsItem,
		TrsSkill,
		TrsTerrain
	} from '$lib/types';

	type MechTab = 'stats' | 'calculator' | 'skills' | 'special' | 'duel';
	type FormulaCategory = 'all' | MechanicsFormula['category'];

	const DEFAULT_CALC_PARAMS: MechanicsCalculatorParams = {
		sklHitMult: 3,
		asAvoidMult: 2,
		lukAvoidMult: 1,
		sklCritDiv: 1,
		lukCritEvaMult: 1,
		doubleAttackDiff: 5,
		critDamageMode: '2x_attack',
		charismaBonus: 5,
		starKillThreshold: 50,
		starCritPerKill: 1,
		starCritMax: 50
	};

	const FORMULA_CAT_LABELS: Record<FormulaCategory, LocalizedText> = {
		all: { en: 'All Formulas', ja: 'すべて', vi: 'Tất cả' },
		speed: { en: 'Attack Speed', ja: '攻速・追撃', vi: 'Tốc độ & Đánh đôi' },
		offense: { en: 'Offense & Defense', ja: '攻撃・防御', vi: 'Tấn công & Phòng thủ' },
		accuracy: { en: 'Hit & Avoid', ja: '命中・回避', vi: 'Chính xác & Né' },
		crit: { en: 'Critical Rate', ja: '必殺率', vi: 'Tỷ lệ Chí mạng' },
		progression: { en: 'Level & Procs', ja: '育成・発動率', vi: 'Cấp độ & Kích hoạt' }
	};

	const STAT_KEY_ACCENTS: Record<string, string> = {
		hp: 'bg-emerald-800/12 text-emerald-950 border-emerald-700/35',
		str: 'bg-rose-800/12 text-rose-950 border-rose-700/35',
		mag: 'bg-indigo-800/12 text-indigo-950 border-indigo-700/35',
		skl: 'bg-sky-800/12 text-sky-950 border-sky-700/35',
		agi: 'bg-amber-700/15 text-[#5b3808] border-[#c89a3c]/50',
		luk: 'bg-yellow-700/15 text-[#5b3808] border-[#c89a3c]/50',
		def: 'bg-stone-700/15 text-stone-900 border-stone-600/35',
		wlv: 'bg-orange-800/12 text-orange-950 border-orange-700/35',
		mov: 'bg-teal-800/12 text-teal-950 border-teal-700/35'
	};

	let loading = $state(true);
	let error = $state<string | null>(null);

	let mechanics = $state<MechanicsData | null>(null);
	let skills = $state<TrsSkill[]>([]);
	let characters = $state<Character[]>([]);
	let items = $state<TrsItem[]>([]);
	let classes = $state<TrsClass[]>([]);
	let relationships = $state<RelationshipsData | null>(null);

	let duelLoading = $state(false);
	let duelError = $state<string | null>(null);
	let duelTerrains = $state<TrsTerrain[] | null>(null);
	let duelAnimations = $state<AnimationsManifest | null>(null);
	let duelSpriteMap = $state<BattleSpriteMapData | null>(null);
	let duelPalettes = $state<BattlePalettesData | null>(null);

	let activeTab = $state<MechTab>('stats');
	let formulaFilter = $state<FormulaCategory>('all');
	let selectedCharacter = $state<Character | null>(null);
	let hoveredItem = $state<TrsItem | null>(null);
	let hoverPos = $state({ left: 16, top: 16 });

	function showItemHover(item: TrsItem, e: MouseEvent | FocusEvent) {
		hoveredItem = item;
		const target = e.currentTarget as HTMLElement | null;
		if ('clientX' in e && typeof e.clientX === 'number' && (e.clientX !== 0 || e.clientY !== 0)) {
			hoverPos = computeItemHoverPos(target, e.clientX, e.clientY);
		} else {
			hoverPos = computeItemHoverPos(target);
		}
	}

	function moveItemHover(e: MouseEvent) {
		if (!hoveredItem) return;
		hoverPos = computeItemHoverPos(e.currentTarget as HTMLElement | null, e.clientX, e.clientY);
	}

	function hideItemHover() {
		hoveredItem = null;
	}

	// Combat Calculator reactive state
	let atkOffenseStat = $state(14);
	let atkSkl = $state(15);
	let atkAgi = $state(18);
	let atkWeaponMt = $state(9);
	let atkWeaponHit = $state(80);
	let atkWeaponCrit = $state(10);
	let atkWeaponWt = $state(4);
	let atkKills = $state(62);
	let atkSupport = $state(10);
	let atkCharisma = $state(true);
	let magicAttack = $state(false);
	let effectiveMt = $state(false);

	let defDefenseStat = $state(8);
	let defSkl = $state(10);
	let defAgi = $state(12);
	let defWeaponWt = $state(6);
	let defLuk = $state(6);
	let defTerrainAvoid = $state(10);
	let defTerrainDef = $state(1);
	let defAwareness = $state(false);

	function resetCalculator() {
		atkOffenseStat = 14;
		atkSkl = 15;
		atkAgi = 18;
		atkWeaponMt = 9;
		atkWeaponHit = 80;
		atkWeaponCrit = 10;
		atkWeaponWt = 4;
		atkKills = 62;
		atkSupport = 10;
		atkCharisma = true;
		magicAttack = false;
		effectiveMt = false;

		defDefenseStat = 8;
		defSkl = 10;
		defAgi = 12;
		defWeaponWt = 6;
		defLuk = 6;
		defTerrainAvoid = 10;
		defTerrainDef = 1;
		defAwareness = false;
	}

	const VALID_MECH_TABS: readonly MechTab[] = ['stats', 'calculator', 'skills', 'special', 'duel'];

	async function ensureDuelDataLoaded() {
		if ((duelTerrains && duelAnimations && duelSpriteMap) || duelLoading) return;
		duelLoading = true;
		duelError = null;
		try {
			const [terrData, animData, spriteMapData, palettesData] = await Promise.all([
				fetchData<TrsTerrain[]>('terrains.json'),
				fetchData<AnimationsManifest>('animations.json'),
				fetchData<BattleSpriteMapData>('battle_sprites_map.json'),
				fetchData<BattlePalettesData>('battle_palettes.json').catch(() => null)
			]);
			duelTerrains = terrData;
			duelAnimations = animData;
			duelSpriteMap = spriteMapData;
			duelPalettes = palettesData;
		} catch (e) {
			duelError = e instanceof Error ? e.message : t('app.error');
		} finally {
			duelLoading = false;
		}
	}

	function setTab(next: MechTab) {
		activeTab = next;
		hoveredItem = null;
		pushHash(next);
		if (next === 'duel') {
			void ensureDuelDataLoaded();
		}
	}

	function applyHashFromLocation() {
		const h = readHash();
		if (h && (VALID_MECH_TABS as readonly string[]).includes(h)) {
			activeTab = h as MechTab;
			hoveredItem = null;
			if (activeTab === 'duel') void ensureDuelDataLoaded();
			return;
		}
		if (typeof window !== 'undefined') {
			const tabParam = new URLSearchParams(window.location.search).get('tab');
			if (tabParam && (VALID_MECH_TABS as readonly string[]).includes(tabParam)) {
				activeTab = tabParam as MechTab;
				hoveredItem = null;
				if (activeTab === 'duel') void ensureDuelDataLoaded();
			}
		}
	}

	onMount(async () => {
		applyHashFromLocation();

		try {
			const [mechData, skillsData, charsData, itemsData, classesData, relsData] =
				await Promise.all([
					fetchData<MechanicsData>('mechanics.json'),
					fetchData<TrsSkill[]>('skills.json'),
					fetchData<Character[]>('characters.json'),
					fetchData<TrsItem[]>('items.json'),
					fetchData<TrsClass[]>('classes.json'),
					fetchData<RelationshipsData>('relationships.json')
				]);
			mechanics = mechData;
			skills = skillsData;
			characters = charsData;
			items = itemsData;
			classes = classesData;
			relationships = relsData;
		} catch (e) {
			error = e instanceof Error ? e.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let skillsById = $derived(new Map(skills.map((s) => [s.id, s])));
	let charactersById = $derived(new Map(characters.map((c) => [c.id, c])));
	let itemsById = $derived(new Map(items.map((i) => [i.id, i])));
	let classesById = $derived(new Map(classes.map((c) => [c.id, c])));

	let filteredFormulas = $derived.by(() => {
		const list = mechanics?.formulas ?? [];
		if (formulaFilter === 'all') return list;
		return list.filter((f) => f.category === formulaFilter);
	});

	let calcParams = $derived(mechanics?.calculatorParams ?? DEFAULT_CALC_PARAMS);

	let calcResult = $derived.by(() => {
		const p = calcParams;
		const weaponMt = Math.max(0, Number(atkWeaponMt) || 0);
		const effWeaponMt = effectiveMt ? weaponMt * 3 : weaponMt;
		const atkPower = (Number(atkOffenseStat) || 0) + effWeaponMt;
		const defTotal = (Number(defDefenseStat) || 0) + (Number(defTerrainDef) || 0);

		const normalDamage = Math.max(0, atkPower - defTotal);
		const critDamage =
			p.critDamageMode === '2x_attack'
				? Math.max(0, atkPower * 2 - defTotal)
				: Math.max(0, normalDamage * 2);

		const atkAS = (Number(atkAgi) || 0) - (Number(atkWeaponWt) || 0);
		const defAS = (Number(defAgi) || 0) - (Number(defWeaponWt) || 0);
		const asDiff = atkAS - defAS;
		const canDouble = asDiff >= p.doubleAttackDiff;

		const kills = Math.max(0, Math.min(100, Number(atkKills) || 0));
		const starBonus =
			kills > p.starKillThreshold
				? Math.min(p.starCritMax, (kills - p.starKillThreshold) * p.starCritPerKill)
				: 0;

		const supBonus = Math.max(0, Number(atkSupport) || 0);
		const charismaVal = atkCharisma ? p.charismaBonus : 0;

		const rawHit =
			(Number(atkWeaponHit) || 0) +
			(Number(atkSkl) || 0) * p.sklHitMult +
			supBonus +
			charismaVal;
		const rawAvoid =
			(Number(defAgi) || 0) * p.asAvoidMult +
			(Number(defLuk) || 0) * p.lukAvoidMult +
			(Number(defTerrainAvoid) || 0);

		const clampedHit = Math.max(0, Math.min(200, rawHit));
		const clampedAvoid = Math.max(0, Math.min(200, rawAvoid));
		const netHit = Math.max(0, Math.min(100, clampedHit - clampedAvoid));

		const rawCrit =
			(Number(atkWeaponCrit) || 0) +
			Math.floor((Number(atkSkl) || 0) / Math.max(1, p.sklCritDiv)) +
			starBonus +
			supBonus +
			charismaVal;
		const critAvoid = Math.max(0, (Number(defLuk) || 0) * p.lukCritEvaMult);
		const netCrit = defAwareness ? 0 : Math.max(0, Math.min(100, rawCrit - critAvoid));

		const skillProcRate = defAwareness
			? 0
			: Math.max(0, (Number(atkSkl) || 0) - (Number(defSkl) || 0)) + 3;

		return {
			effWeaponMt,
			atkPower,
			defTotal,
			normalDamage,
			critDamage,
			atkAS,
			defAS,
			asDiff,
			canDouble,
			starBonus,
			hitRate: clampedHit,
			avoidRate: clampedAvoid,
			netHit,
			critRate: rawCrit,
			critAvoid,
			netCrit,
			skillProcRate
		};
	});

	function clampStat(val: number, min: number, max: number): number {
		if (Number.isNaN(val)) return min;
		return Math.max(min, Math.min(max, Math.round(val)));
	}
</script>

<svelte:window
	onhashchange={applyHashFromLocation}
	onkeydown={(e) => {
		if (e.key === 'Escape' && selectedCharacter) {
			selectedCharacter = null;
		}
	}}
/>

<svelte:head>
	<title>{t('mech.title')} — {t('app.title')}</title>
</svelte:head>

<div class="space-y-6">
	<!-- Page Header -->
	<section class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm sm:p-6">
		<div class="flex flex-wrap items-start justify-between gap-4">
			<div class="max-w-3xl space-y-1.5">
				<div class="inline-flex items-center gap-2 rounded-full border border-[#c89a3c]/60 bg-[#eee4c4] px-3 py-1 text-xs font-semibold text-[#6e440c]">
					<Scale class="size-3.5" />
					<span>{t('app.romId')}</span>
				</div>
				<h1 class="text-2xl font-bold tracking-tight text-[#6e440c] sm:text-3xl">
					{t('mech.title')}
				</h1>
				<p class="text-sm leading-relaxed text-[#523e24]">
					{t('mech.subtitle')}
				</p>
			</div>

			{#if mechanics}
				<div class="grid grid-cols-2 gap-2 text-center sm:grid-cols-4">
					<div class="rounded-xl border border-[#b8a567]/70 bg-[#eee4c4] px-3 py-2">
						<div class="text-lg font-bold text-[#6e440c]">{mechanics.stats.length}</div>
						<div class="text-[11px] font-medium text-[#523e24]">{t('mech.unitStats')}</div>
					</div>
					<div class="rounded-xl border border-[#b8a567]/70 bg-[#eee4c4] px-3 py-2">
						<div class="text-lg font-bold text-[#6e440c]">{mechanics.formulas.length}</div>
						<div class="text-[11px] font-medium text-[#523e24]">{t('mech.combatFormulas')}</div>
					</div>
					<div class="rounded-xl border border-[#b8a567]/70 bg-[#eee4c4] px-3 py-2">
						<div class="text-lg font-bold text-[#6e440c]">{skills.length}</div>
						<div class="text-[11px] font-medium text-[#523e24]">{t('db.skills')}</div>
					</div>
					<div class="rounded-xl border border-[#b8a567]/70 bg-[#eee4c4] px-3 py-2">
						<div class="text-lg font-bold text-[#6e440c]">{mechanics.specialNotes.length}</div>
						<div class="text-[11px] font-medium text-[#523e24]">{t('mech.tab.special')}</div>
					</div>
				</div>
			{/if}
		</div>

		<!-- Sub-navigation Tabs -->
		<div class="mt-5 flex flex-wrap gap-2 border-t border-[#c89a3c]/40 pt-4" role="tablist">
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'stats'}
				onclick={() => setTab('stats')}
				class="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition-colors {activeTab ===
				'stats'
					? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
					: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
			>
				<BookOpen class="size-4" />
				<span>{t('mech.tab.stats')}</span>
			</button>

			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'calculator'}
				onclick={() => setTab('calculator')}
				class="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition-colors {activeTab ===
				'calculator'
					? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
					: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
			>
				<Calculator class="size-4" />
				<span>{t('mech.tab.calculator')}</span>
			</button>

			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'skills'}
				onclick={() => setTab('skills')}
				class="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition-colors {activeTab ===
				'skills'
					? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
					: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
			>
				<Zap class="size-4" />
				<span>{t('mech.tab.skills')}</span>
			</button>

			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'special'}
				onclick={() => setTab('special')}
				class="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition-colors {activeTab ===
				'special'
					? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
					: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
			>
				<Sparkles class="size-4" />
				<span>{t('mech.tab.special')}</span>
			</button>

			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'duel'}
				onclick={() => setTab('duel')}
				class="inline-flex cursor-pointer items-center gap-2 rounded-xl border px-3.5 py-2 text-sm font-semibold transition-colors {activeTab ===
				'duel'
					? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
					: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
			>
				<Swords class="size-4" />
				<span>{t('mech.tab.duel')}</span>
			</button>
		</div>
	</section>

	{#if loading}
		<div class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-10 text-center text-sm font-medium text-[#523e24]">
			{t('app.loading')}
		</div>
	{:else if error}
		<div class="rounded-2xl border border-rose-700/40 bg-rose-100/70 p-6 text-sm font-medium text-rose-900">
			{error}
		</div>
	{:else if mechanics}
		<!-- TAB 1: STATS & FORMULAS -->
		{#if activeTab === 'stats'}
			<section class="space-y-4">
				<div class="flex items-center justify-between gap-2">
					<h2 class="text-xl font-bold text-[#6e440c]">{t('mech.unitStats')}</h2>
					<span class="rounded-full border border-[#b8a567] bg-[#eee4c4] px-2.5 py-0.5 text-xs font-semibold text-[#6e440c]">
						{mechanics.stats.length}
					</span>
				</div>

				<div class="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
					{#each mechanics.stats as stat (stat.key)}
						<article class="flex flex-col justify-between rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-4 shadow-sm">
							<div class="space-y-2.5">
								<div class="flex items-start justify-between gap-2">
									<div class="flex items-center gap-2.5">
										<span
											class="inline-flex h-8 min-w-12 items-center justify-center rounded-lg border px-2 font-mono text-sm font-extrabold tracking-wider {STAT_KEY_ACCENTS[
												stat.key
											] ?? 'border-[#b8a567] bg-[#eee4c4] text-[#6e440c]'}"
										>
											{stat.key.toUpperCase()}
										</span>
										<h3 class="text-base font-bold text-[#2b1e10]">{loc(stat.label)}</h3>
									</div>
									<span class="shrink-0 rounded-full border border-[#c89a3c]/50 bg-[#eee4c4] px-2.5 py-0.5 text-[11px] font-semibold text-[#6e440c]">
										{t('mech.cap')}: {loc(stat.cap)}
									</span>
								</div>

								<p class="text-sm font-semibold text-[#5b3808]">{loc(stat.summary)}</p>
								<p class="text-xs leading-relaxed text-[#43321c]">{loc(stat.details)}</p>
							</div>
						</article>
					{/each}
				</div>
			</section>

			<section class="space-y-4">
				<div class="flex flex-wrap items-center justify-between gap-3">
					<h2 class="text-xl font-bold text-[#6e440c]">{t('mech.combatFormulas')}</h2>
					<div class="flex flex-wrap gap-1.5">
						{#each Object.keys(FORMULA_CAT_LABELS) as catKey}
							{@const cat = catKey as FormulaCategory}
							<button
								type="button"
								onclick={() => (formulaFilter = cat)}
								class="cursor-pointer rounded-lg border px-2.5 py-1 text-xs font-semibold transition-colors {formulaFilter ===
								cat
									? 'border-[#8f661d] bg-[#c89a3c] text-white'
									: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
							>
								{loc(FORMULA_CAT_LABELS[cat])}
							</button>
						{/each}
					</div>
				</div>

				<div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
					{#each filteredFormulas as formula (formula.id)}
						<article class="flex flex-col gap-3 rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<h3 class="text-base font-bold text-[#6e440c]">{loc(formula.title)}</h3>
								<span class="rounded-full border border-[#c89a3c]/60 bg-[#eee4c4] px-2.5 py-0.5 text-[11px] font-semibold text-[#6e440c]">
									{loc(FORMULA_CAT_LABELS[formula.category])}
								</span>
							</div>

							<div class="rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3.5 py-2.5 font-mono text-xs font-bold leading-relaxed text-[#2b1e10] sm:text-sm">
								{loc(formula.equation)}
							</div>

							<p class="text-sm leading-relaxed text-[#3a2a16]">{loc(formula.explanation)}</p>

							{#if formula.notes && loc(formula.notes)}
								<div class="rounded-xl border border-[#c89a3c]/50 bg-[#efe4c2] px-3 py-2 text-xs leading-relaxed text-[#5b3808]">
									{loc(formula.notes)}
								</div>
							{/if}
						</article>
					{/each}
				</div>
			</section>

		<!-- TAB 2: INTERACTIVE COMBAT & CRIT CALCULATOR -->
		{:else if activeTab === 'calculator'}
			<section class="space-y-5">
				<!-- Live Computed Combat Preview Banner -->
				<div class="rounded-2xl border-2 border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
					<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
						<div class="flex items-center gap-2">
							<Swords class="size-5 text-[#6e440c]" />
							<h2 class="text-lg font-bold text-[#6e440c]">{t('mech.tab.calculator')}</h2>
						</div>
						<button
							type="button"
							onclick={resetCalculator}
							class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#b8a567] bg-[#eee4c4] px-3 py-1.5 text-xs font-semibold text-[#4a3418] hover:bg-[#e4d8b4]"
						>
							<RotateCcw class="size-3.5" />
							<span>{t('mech.resetDefaults')}</span>
						</button>
					</div>

					<div class="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
						<!-- Normal Damage -->
						<div class="rounded-xl border border-[#b8a567] bg-[#eee4c4] p-3">
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.normalDamage')}
							</div>
							<div class="mt-1 text-2xl font-extrabold text-[#2b1e10]">
								{calcResult.normalDamage}
							</div>
							<div class="mt-0.5 font-mono text-[11px] text-[#523e24]">
								{calcResult.atkPower} − {calcResult.defTotal}
							</div>
						</div>

						<!-- Crit Damage -->
						<div
							class="rounded-xl border p-3 {defAwareness
								? 'border-amber-700/50 bg-amber-100/70'
								: 'border-[#b8a567] bg-[#eee4c4]'}"
						>
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.critDamage')}
							</div>
							{#if defAwareness}
								<div class="mt-1 text-2xl font-extrabold text-[#7f2d14]">—</div>
								<div class="mt-0.5 text-[11px] font-semibold text-[#7f2d14]">
									{t('mech.nullifiedAwareness')}
								</div>
							{:else}
								<div class="mt-1 text-2xl font-extrabold text-[#8a3210]">
									{calcResult.critDamage}
								</div>
								<div class="mt-0.5 font-mono text-[11px] text-[#523e24]">
									({calcResult.atkPower} × 2) − {calcResult.defTotal}
								</div>
							{/if}
						</div>

						<!-- Net Hit -->
						<div class="rounded-xl border border-[#b8a567] bg-[#eee4c4] p-3">
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.netHit')}
							</div>
							<div class="mt-1 text-2xl font-extrabold text-[#1f4d28]">
								{calcResult.netHit}%
							</div>
							<div class="mt-0.5 text-[11px] text-[#523e24]">
								{t('mech.hitRate')} {calcResult.hitRate} − {t('mech.avoid')} {calcResult.avoidRate}
							</div>
						</div>

						<!-- Net Crit -->
						<div
							class="rounded-xl border p-3 {defAwareness
								? 'border-amber-700/50 bg-amber-100/70'
								: 'border-[#b8a567] bg-[#eee4c4]'}"
						>
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.netCrit')}
							</div>
							{#if defAwareness}
								<div class="mt-1 text-2xl font-extrabold text-[#7f2d14]">0%</div>
								<div class="mt-0.5 text-[11px] font-semibold text-[#7f2d14]">
									{t('mech.nullifiedAwareness')}
								</div>
							{:else}
								<div class="mt-1 text-2xl font-extrabold text-[#8a3210]">
									{calcResult.netCrit}%
								</div>
								<div class="mt-0.5 text-[11px] text-[#523e24]">
									{t('mech.critRate')} {calcResult.critRate} − {t('mech.critAvoid')} {calcResult.critAvoid}
								</div>
							{/if}
						</div>

						<!-- Double Attack -->
						<div class="rounded-xl border border-[#b8a567] bg-[#eee4c4] p-3">
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.doubleAttack')}
							</div>
							<div
								class="mt-1 text-lg font-extrabold {calcResult.canDouble
									? 'text-[#1f4d28]'
									: 'text-[#523e24]'}"
							>
								{calcResult.canDouble ? t('mech.yesDouble') : t('mech.no')}
							</div>
							<div class="mt-0.5 font-mono text-[11px] text-[#523e24]">
								AS {calcResult.atkAS} vs {calcResult.defAS} ({calcResult.asDiff >= 0
									? `+${calcResult.asDiff}`
									: calcResult.asDiff})
							</div>
						</div>

						<!-- Skill Proc Rate -->
						<div
							class="rounded-xl border p-3 {defAwareness
								? 'border-amber-700/50 bg-amber-100/70'
								: 'border-[#b8a567] bg-[#eee4c4]'}"
						>
							<div class="text-[11px] font-semibold uppercase tracking-wide text-[#6e440c]">
								{t('mech.skillProcRate')}
							</div>
							{#if defAwareness}
								<div class="mt-1 text-2xl font-extrabold text-[#7f2d14]">0%</div>
								<div class="mt-0.5 text-[11px] font-semibold text-[#7f2d14]">
									{t('mech.nullifiedAwareness')}
								</div>
							{:else}
								<div class="mt-1 text-2xl font-extrabold text-[#6e440c]">
									{calcResult.skillProcRate}%
								</div>
								<div class="mt-0.5 font-mono text-[11px] text-[#523e24]">
									max(0, {atkSkl} − {defSkl}) + 3%
								</div>
							{/if}
						</div>
					</div>
				</div>

				<!-- Attacker & Defender Panels -->
				<div class="grid grid-cols-1 gap-5 lg:grid-cols-2">
					<!-- ATTACKER PANEL -->
					<div class="space-y-4 rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
						<div class="flex items-center justify-between border-b border-[#c89a3c]/40 pb-3">
							<h3 class="text-lg font-bold text-[#6e440c]">{t('mech.attacker')}</h3>
							<span class="rounded-full border border-[#b8a567] bg-[#eee4c4] px-2.5 py-0.5 text-xs font-semibold text-[#6e440c]">
								{t('mech.attackSpeed')}: {calcResult.atkAS}
							</span>
						</div>

						<div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{magicAttack ? t('stats.mag') : t('stats.str')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={atkOffenseStat}
									onblur={() => (atkOffenseStat = clampStat(atkOffenseStat, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('stats.skl')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={atkSkl}
									onblur={() => (atkSkl = clampStat(atkSkl, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('stats.agi')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={atkAgi}
									onblur={() => (atkAgi = clampStat(atkAgi, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.weaponMt')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={atkWeaponMt}
									onblur={() => (atkWeaponMt = clampStat(atkWeaponMt, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.weaponHit')}</span>
								<input
									type="number"
									min="0"
									max="150"
									bind:value={atkWeaponHit}
									onblur={() => (atkWeaponHit = clampStat(atkWeaponHit, 0, 150))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.weaponCrit')}</span>
								<input
									type="number"
									min="0"
									max="100"
									bind:value={atkWeaponCrit}
									onblur={() => (atkWeaponCrit = clampStat(atkWeaponCrit, 0, 100))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.weaponWt')}</span>
								<input
									type="number"
									min="0"
									max="30"
									bind:value={atkWeaponWt}
									onblur={() => (atkWeaponWt = clampStat(atkWeaponWt, 0, 30))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.supportBonus')} (%)</span>
								<input
									type="number"
									min="0"
									max="50"
									bind:value={atkSupport}
									onblur={() => (atkSupport = clampStat(atkSupport, 0, 50))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>
						</div>

						<!-- Star Weapon Kills Slider -->
						<div class="rounded-xl border border-[#b8a567] bg-[#eee4c4] p-3.5">
							<div class="mb-2 flex items-center justify-between gap-2">
								<label for="star-kills-range" class="text-xs font-bold text-[#6e440c]">
									{t('mech.starKills')} (0–100)
								</label>
								<div class="flex items-center gap-2">
									<span class="rounded-full border border-[#c89a3c] bg-[#f6efd9] px-2.5 py-0.5 text-xs font-bold text-[#6e440c]">
										★ {t('mech.starBonus')}: +{calcResult.starBonus}%
									</span>
									<input
										type="number"
										min="0"
										max="100"
										bind:value={atkKills}
										onblur={() => (atkKills = clampStat(atkKills, 0, 100))}
										class="w-16 rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-center text-xs font-bold text-[#2b1e10]"
									/>
								</div>
							</div>
							<input
								id="star-kills-range"
								type="range"
								min="0"
								max="100"
								bind:value={atkKills}
								class="w-full accent-[#8f661d]"
							/>
						</div>

						<!-- Attacker Modifiers -->
						<div class="flex flex-wrap gap-2.5">
							<label class="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3 py-2 text-xs font-semibold text-[#2b1e10]">
								<input type="checkbox" bind:checked={atkCharisma} class="size-4 accent-[#8f661d]" />
								<span>{t('mech.charismaAura')} (+{calcParams.charismaBonus}%)</span>
							</label>

							<label class="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3 py-2 text-xs font-semibold text-[#2b1e10]">
								<input type="checkbox" bind:checked={magicAttack} class="size-4 accent-[#8f661d]" />
								<span>{t('mech.magicAttack')}</span>
							</label>

							<label class="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3 py-2 text-xs font-semibold text-[#2b1e10]">
								<input type="checkbox" bind:checked={effectiveMt} class="size-4 accent-[#8f661d]" />
								<span>{t('mech.effectiveMt')}</span>
							</label>
						</div>
					</div>

					<!-- DEFENDER PANEL -->
					<div class="space-y-4 rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
						<div class="flex items-center justify-between border-b border-[#c89a3c]/40 pb-3">
							<h3 class="text-lg font-bold text-[#6e440c]">{t('mech.defender')}</h3>
							<span class="rounded-full border border-[#b8a567] bg-[#eee4c4] px-2.5 py-0.5 text-xs font-semibold text-[#6e440c]">
								{t('mech.attackSpeed')}: {calcResult.defAS}
							</span>
						</div>

						<div class="grid grid-cols-2 gap-3 sm:grid-cols-3">
							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{magicAttack ? t('stats.mag') : t('stats.def')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={defDefenseStat}
									onblur={() => (defDefenseStat = clampStat(defDefenseStat, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('stats.skl')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={defSkl}
									onblur={() => (defSkl = clampStat(defSkl, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('stats.agi')}</span>
								<input
									type="number"
									min="0"
									max="40"
									bind:value={defAgi}
									onblur={() => (defAgi = clampStat(defAgi, 0, 40))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.weaponWt')}</span>
								<input
									type="number"
									min="0"
									max="30"
									bind:value={defWeaponWt}
									onblur={() => (defWeaponWt = clampStat(defWeaponWt, 0, 30))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('stats.luk')}</span>
								<input
									type="number"
									min="0"
									max="30"
									bind:value={defLuk}
									onblur={() => (defLuk = clampStat(defLuk, 0, 30))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.terrainAvoid')}</span>
								<input
									type="number"
									min="0"
									max="60"
									bind:value={defTerrainAvoid}
									onblur={() => (defTerrainAvoid = clampStat(defTerrainAvoid, 0, 60))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>

							<label class="block space-y-1 text-xs font-semibold text-[#4a3418]">
								<span>{t('mech.terrainDef')}</span>
								<input
									type="number"
									min="0"
									max="20"
									bind:value={defTerrainDef}
									onblur={() => (defTerrainDef = clampStat(defTerrainDef, 0, 20))}
									class="w-full rounded-lg border border-[#b8a567] bg-[#efe4c2] px-2.5 py-1.5 text-sm font-bold text-[#2b1e10] focus:border-[#6e440c] focus:outline-none"
								/>
							</label>
						</div>

						<!-- Awareness Guard Box -->
						<label
							class="flex cursor-pointer items-center justify-between gap-3 rounded-xl border-2 p-3.5 transition-colors {defAwareness
								? 'border-amber-700/70 bg-amber-100/80'
								: 'border-[#b8a567] bg-[#eee4c4]'}"
						>
							<div class="flex items-center gap-2.5">
								<ShieldAlert class="size-5 text-[#7f2d14]" />
								<div>
									<div class="text-sm font-bold text-[#2b1e10]">{t('mech.awareness')}</div>
									<div class="text-xs text-[#523e24]">
										{t('mech.nullifiedAwareness')}
									</div>
								</div>
							</div>
							<input
								type="checkbox"
								bind:checked={defAwareness}
								class="size-5 shrink-0 accent-[#8f661d]"
							/>
						</label>
					</div>
				</div>
			</section>

		<!-- TAB 3: SKILLS & STAT EFFECTS -->
		{:else if activeTab === 'skills'}
			<section class="space-y-4">
				{#each mechanics.skillGroups as group (group.id)}
					<article class="space-y-3.5 rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
						<div class="flex flex-wrap items-start justify-between gap-2">
							<div class="space-y-1">
								<h2 class="text-lg font-bold text-[#6e440c]">{loc(group.title)}</h2>
								<p class="text-sm text-[#43321c]">{loc(group.summary)}</p>
							</div>
							<span class="rounded-full border border-[#b8a567] bg-[#eee4c4] px-2.5 py-0.5 text-xs font-semibold text-[#6e440c]">
								{group.skillIds.length} {t('db.skills')}
							</span>
						</div>

						<div class="rounded-xl border border-[#c89a3c]/60 bg-[#eee4c4] px-3.5 py-2 text-xs font-semibold text-[#5b3808]">
							{loc(group.statEffects)}
						</div>

						<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
							{#each group.skillIds as skillId (skillId)}
								{@const sk = skillsById.get(skillId)}
								<div class="flex flex-col gap-1.5 rounded-xl border border-[#b8a567]/70 bg-[#efe4c2] p-3">
									<div class="flex items-center justify-between gap-2">
										<SkillBadge skill={sk ?? null} {skillId} />
										{#if sk?.formula}
											<span class="truncate font-mono text-[11px] font-semibold text-[#6e440c]">
												{sk.formula}
											</span>
										{/if}
									</div>
									{#if sk}
										<p class="text-xs leading-relaxed text-[#43321c]">
											{loc(sk.description)}
										</p>
									{/if}
								</div>
							{/each}
						</div>
					</article>
				{/each}
			</section>

		<!-- TAB 4: SPECIAL CHARACTERS & NOTES -->
		{:else if activeTab === 'special'}
			<section class="grid grid-cols-1 gap-5 lg:grid-cols-2">
				{#each mechanics.specialNotes as note (note.id)}
					<article class="flex flex-col justify-between gap-4 rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-5 shadow-sm">
						<div class="space-y-3">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<span class="rounded-full border border-[#c89a3c] bg-[#eee4c4] px-2.5 py-0.5 text-xs font-bold text-[#6e440c]">
									{loc(note.badge)}
								</span>
							</div>

							<h2 class="text-lg font-bold text-[#6e440c]">{loc(note.title)}</h2>
							<p class="text-sm font-semibold text-[#4a3418]">{loc(note.summary)}</p>
							<p class="text-xs leading-relaxed text-[#43321c]">{loc(note.details)}</p>
						</div>

						<div class="space-y-3 border-t border-[#c89a3c]/40 pt-3">
							{#if note.skillIds.length > 0}
								<div class="space-y-1.5">
									<div class="text-[11px] font-bold uppercase tracking-wide text-[#6e440c]">
										{t('mech.relatedSkills')}
									</div>
									<div class="flex flex-wrap gap-1.5">
										{#each note.skillIds as skillId (skillId)}
											<SkillBadge skill={skillsById.get(skillId) ?? null} {skillId} />
										{/each}
									</div>
								</div>
							{/if}

							{#if note.itemIds.length > 0}
								<div class="space-y-1.5">
									<div class="text-[11px] font-bold uppercase tracking-wide text-[#6e440c]">
										{t('mech.relatedItems')}
									</div>
									<div class="flex flex-wrap gap-2">
										{#each note.itemIds as itemId (itemId)}
											{@const item = itemsById.get(itemId)}
											{#if item}
												<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
												<span
													role="group"
													tabindex="0"
													onmouseenter={(e) => showItemHover(item, e)}
													onmousemove={moveItemHover}
													onmouseleave={hideItemHover}
													onfocus={(e) => showItemHover(item, e)}
													onblur={hideItemHover}
													class="inline-flex cursor-help items-center gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-xs font-semibold text-[#2b1e10] transition-colors hover:border-[#8f661d] hover:bg-[#e4d8b4] focus:ring-2 focus:ring-trs-gold/50 focus:outline-none"
												>
													{#if item.artworkPath}
														<span class="flex size-8 shrink-0 items-center justify-center rounded-md border border-[#b8a567]/70 bg-[#efe4c2]">
															<img
																src={assetUrl(item.artworkPath)}
																alt={loc(item.name)}
																class="size-7 object-contain"
																style="image-rendering: pixelated;"
															/>
														</span>
													{:else}
														<span class="flex size-8 shrink-0 items-center justify-center rounded-md border border-[#b8a567]/70 bg-[#efe4c2]">
															<span style={spriteIconStyle(itemIconIndex(item), 2)}></span>
														</span>
													{/if}
													<span>{loc(item.name)}</span>
												</span>
											{/if}
										{/each}
									</div>
								</div>
							{/if}

							{#if note.charIds.length > 0}
								<div class="space-y-1.5">
									<div class="text-[11px] font-bold uppercase tracking-wide text-[#6e440c]">
										{t('mech.featuredChars')}
									</div>
									<div class="flex flex-wrap gap-2">
										{#each note.charIds as charId (charId)}
											{@const ch = charactersById.get(charId)}
											{#if ch}
												<button
													type="button"
													onclick={() => (selectedCharacter = ch)}
													class="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2 py-1 text-left text-xs font-semibold text-[#2b1e10] transition-colors hover:border-[#8f661d] hover:bg-[#e4d8b4]"
												>
													<PortraitBox
														portraitPath={ch.portraitPath ?? ch.talkPortraitPath ?? null}
														portraitId={ch.portraitId}
														alt={loc(ch.name)}
														size="xs"
														transparentBg={Boolean(ch.portraitPath)}
													/>
													<span class="pr-1">{loc(ch.name)}</span>
												</button>
											{/if}
										{/each}
									</div>
								</div>
							{/if}
						</div>
					</article>
				{/each}
			</section>
		{:else if activeTab === 'duel'}
			{#if duelLoading}
				<div class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-10 text-center text-sm font-medium text-[#523e24]">
					{t('app.loading')}
				</div>
			{:else if duelError}
				<div class="rounded-2xl border border-rose-700/40 bg-rose-100/70 p-6 text-sm font-medium text-rose-900">
					{duelError}
				</div>
			{:else if duelTerrains && duelAnimations && duelSpriteMap}
				<DuelSimulator
					{characters}
					{classes}
					{items}
					{skills}
					terrains={duelTerrains}
					animations={duelAnimations}
					spriteMap={duelSpriteMap}
					palettes={duelPalettes}
					{calcParams}
					onSelectCharacter={(ch) => (selectedCharacter = ch)}
				/>
			{/if}
		{/if}
	{/if}
</div>

{#if selectedCharacter}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-3 backdrop-blur-xs sm:p-6"
		role="dialog"
		aria-modal="true"
		aria-label={loc(selectedCharacter.name)}
	>
		<button
			type="button"
			onclick={() => (selectedCharacter = null)}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>

		<div class="relative z-10 max-h-[92vh] w-full max-w-5xl overflow-x-hidden overflow-y-auto overscroll-contain">
			<CharacterStatusSheet
				character={selectedCharacter}
				{classesById}
				{itemsById}
				{skillsById}
				{charactersById}
				{relationships}
				onSelectCharacter={(id) => {
					const next = charactersById.get(id);
					if (next) selectedCharacter = next;
				}}
				onClose={() => (selectedCharacter = null)}
			/>
		</div>
	</div>
{/if}

<ItemHoverCard item={hoveredItem} left={hoverPos.left} top={hoverPos.top} {charactersById} {skillsById} />
