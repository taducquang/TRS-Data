<script lang="ts">
	import PortraitBox from './PortraitBox.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import { itemIconIndex, skillIconStyle, spriteIconStyle } from '$lib/utils/icons';
	import type { Character, LocalizedInput, TrsClass, TrsItem, TrsSkill } from '$lib/types';

	interface Props {
		character?: Character | null;
		charId?: number;
		portraitPath?: string | null;
		nameOverride?: LocalizedInput;
		roleLabel?: string;
		levelOverride?: number | null;
		classNameOverride?: LocalizedInput;
		size?: 'sm' | 'md';
		tone?: 'gold' | 'boss' | 'ally' | 'neutral';
		block?: boolean;
		onclick?: (char: Character) => void;
	}

	let {
		character = null,
		charId,
		portraitPath = null,
		nameOverride,
		roleLabel,
		levelOverride,
		classNameOverride,
		size = 'sm',
		tone,
		block = false,
		onclick
	}: Props = $props();

	let hovered = $state(false);
	let triggerEl = $state<HTMLElement | null>(null);
	let popoverStyle = $state('');
	let loadedChar = $state<Character | null>(null);
	let loadedClass = $state<TrsClass | null>(null);
	let loadedItems = $state<Map<number, TrsItem>>(new Map());
	let loadedSkills = $state<Map<number, TrsSkill>>(new Map());

	let resolvedChar = $derived(character ?? loadedChar);

	function updatePopoverPosition() {
		if (typeof window === 'undefined' || !triggerEl) return;
		const rect = triggerEl.getBoundingClientRect();
		const popWidth = 288; // w-72 = 18rem = 288px
		const estHeight = 200;
		const margin = 10;

		let left = rect.left;
		if (left + popWidth > window.innerWidth - margin) {
			left = Math.max(margin, window.innerWidth - popWidth - margin);
		}
		if (left < margin) left = margin;

		const showAbove = rect.top > estHeight + margin;
		if (showAbove) {
			const bottom = window.innerHeight - rect.top + 8;
			popoverStyle = `left:${Math.round(left)}px;bottom:${Math.round(bottom)}px;`;
		} else {
			const top = Math.min(window.innerHeight - estHeight - margin, rect.bottom + 8);
			popoverStyle = `left:${Math.round(left)}px;top:${Math.round(Math.max(margin, top))}px;`;
		}
	}

	function showHover() {
		hovered = true;
		updatePopoverPosition();
	}

	function hideHover() {
		hovered = false;
	}

	$effect(() => {
		if (character || !charId) return;
		let cancelled = false;
		void fetchData<Character[]>('characters.json').then((rows) => {
			if (!cancelled) {
				loadedChar = rows.find((c) => c.id === charId) ?? null;
			}
		});
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		if (!hovered || !resolvedChar) return;
		let cancelled = false;
		const cid = resolvedChar.defaultClassId;
		void Promise.allSettled([
			cid ? fetchData<TrsClass[]>('classes.json') : Promise.resolve([]),
			fetchData<TrsItem[]>('items.json'),
			fetchData<TrsSkill[]>('skills.json')
		]).then(([clsRes, itemRes, skillRes]) => {
			if (cancelled) return;
			if (clsRes.status === 'fulfilled' && cid) {
				loadedClass = clsRes.value.find((c) => c.id === cid) ?? null;
			}
			if (itemRes.status === 'fulfilled') {
				loadedItems = new Map(itemRes.value.map((i) => [i.id, i]));
			}
			if (skillRes.status === 'fulfilled') {
				loadedSkills = new Map(skillRes.value.map((s) => [s.id, s]));
			}
		});
		return () => {
			cancelled = true;
		};
	});

	let resolvedTone = $derived<'gold' | 'boss' | 'ally' | 'neutral'>(
		tone ??
			(resolvedChar?.role === 'boss'
				? 'boss'
				: resolvedChar?.isPlayable
					? 'ally'
					: 'gold')
	);

	let displayName = $derived(
		nameOverride ? loc(nameOverride) : resolvedChar ? loc(resolvedChar.name) : `#${charId ?? '?'}`
	);

	let displayPortraitPath = $derived(
		portraitPath ?? resolvedChar?.portraitPath ?? resolvedChar?.portraits?.[0]?.path ?? null
	);

	let displayLevel = $derived(
		levelOverride === null ? null : (levelOverride ?? resolvedChar?.baseLevel ?? null)
	);
	let displayClass = $derived(
		classNameOverride ? loc(classNameOverride) : loadedClass ? loc(loadedClass.name) : ''
	);

	let firstWeapon = $derived.by(() => {
		const wSlot = resolvedChar?.startingWeapons?.[0];
		const wId = typeof wSlot === 'number' ? wSlot : wSlot?.itemId;
		return wId ? loadedItems.get(wId) ?? null : null;
	});

	let skillNames = $derived.by(() => {
		const ids = resolvedChar?.innateSkillIds ?? [];
		return ids
			.map((id) => loadedSkills.get(id))
			.filter((s): s is TrsSkill => Boolean(s))
			.slice(0, 4);
	});

	let boxSize = $derived<'sm' | 'md'>(size === 'md' ? 'md' : 'sm');
</script>

<div
	bind:this={triggerEl}
	role="group"
	class="relative {block ? 'block w-full' : 'inline-block'}"
	data-lang={i18n.lang}
	onmouseenter={showHover}
	onmouseleave={hideHover}
	onfocusin={showHover}
	onfocusout={hideHover}
>
	{#if onclick && resolvedChar}
		<button
			type="button"
			onclick={() => resolvedChar && onclick(resolvedChar)}
			class="group flex {block
				? 'w-full'
				: ''} items-center gap-2.5 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5 text-left transition hover:border-trs-gold hover:bg-trs-surface-alt focus:ring-2 focus:ring-trs-gold/40 focus:outline-none"
		>
			<div class="flex w-12 shrink-0 items-center justify-center">
				<PortraitBox
					portraitId={resolvedChar?.portraitId}
					portraitPath={displayPortraitPath}
					alt={displayName}
					size={boxSize}
					tone={resolvedTone}
				/>
			</div>
			<div class="min-w-0 flex-1 pr-1">
				<div class="truncate text-xs font-bold text-trs-ink group-hover:text-trs-heading">
					{displayName}
				</div>
				{#if roleLabel}
					<div class="truncate text-[10px] font-semibold text-trs-muted">{roleLabel}</div>
				{:else if displayLevel}
					<div class="font-mono text-[10px] font-semibold text-trs-muted">Lv {displayLevel}</div>
				{/if}
			</div>
		</button>
	{:else}
		<div
			class="flex {block
				? 'w-full'
				: ''} items-center gap-2.5 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5"
		>
			<div class="flex w-12 shrink-0 items-center justify-center">
				<PortraitBox
					portraitId={resolvedChar?.portraitId}
					portraitPath={displayPortraitPath}
					alt={displayName}
					size={boxSize}
					tone={resolvedTone}
				/>
			</div>
			<div class="min-w-0 flex-1 pr-1">
				<div class="truncate text-xs font-bold text-trs-ink">{displayName}</div>
				{#if roleLabel}
					<div class="truncate text-[10px] font-semibold text-trs-muted">{roleLabel}</div>
				{:else if displayLevel}
					<div class="font-mono text-[10px] font-semibold text-trs-muted">Lv {displayLevel}</div>
				{/if}
			</div>
		</div>
	{/if}

	{#if hovered && resolvedChar && popoverStyle}
		<div
			role="tooltip"
			style={popoverStyle}
			class="trs-scroll-frame pointer-events-none fixed z-[90] w-72 p-2.5 text-xs shadow-2xl"
		>
			<div class="flex items-start gap-2.5">
				<PortraitBox
					portraitId={resolvedChar.portraitId}
					portraitPath={displayPortraitPath}
					alt={displayName}
					size="md"
					tone={resolvedTone}
					rounded={false}
				/>
				<div class="min-w-0 flex-1">
					{#if resolvedChar.titles?.length}
						<div class="truncate text-[10px] font-semibold text-trs-muted">
							{loc(resolvedChar.titles[0])}
						</div>
					{/if}
					<div class="font-display truncate text-sm font-bold text-[#2b1e10]">
						{resolvedChar.isFemale ? '♀' : '♂'} {displayName}
					</div>
					<div class="text-[11px] font-semibold text-trs-heading">
						{#if displayClass}{displayClass}{/if}
						{#if displayLevel} • Lv {displayLevel}{/if}
					</div>
				</div>
			</div>

			{#if resolvedChar.baseStats}
				<div
					class="mt-2 grid grid-cols-5 gap-1 rounded border border-[#b8a567] bg-[#faf4e2] px-1.5 py-1 text-center font-mono text-[10px]"
				>
					<div>
						<span class="block text-[9px] text-trs-muted">{t('stats.hp')}</span>
						<b class="text-[#2b1e10]">{resolvedChar.baseStats.hp}</b>
					</div>
					<div>
						<span class="block text-[9px] text-trs-muted">{t('stats.str')}</span>
						<b class="text-[#2b1e10]">{resolvedChar.baseStats.str}</b>
					</div>
					<div>
						<span class="block text-[9px] text-trs-muted">{t('stats.skl')}</span>
						<b class="text-[#2b1e10]">{resolvedChar.baseStats.skl}</b>
					</div>
					<div>
						<span class="block text-[9px] text-trs-muted">{t('stats.agi')}</span>
						<b class="text-[#2b1e10]">{resolvedChar.baseStats.agi}</b>
					</div>
					<div>
						<span class="block text-[9px] text-trs-muted">{t('stats.def')}</span>
						<b class="text-[#2b1e10]">{resolvedChar.baseStats.def}</b>
					</div>
				</div>
			{/if}

			{#if firstWeapon || skillNames.length > 0}
				<div class="mt-2 flex flex-wrap items-center gap-1">
					{#if firstWeapon}
						<span
							class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-1.5 py-0.5 text-[10px] font-semibold text-[#2b1e10]"
						>
							<span
								class="pixelated inline-block shrink-0"
								style={spriteIconStyle(itemIconIndex(firstWeapon), 1)}
							></span>
							<span>{loc(firstWeapon.name)}</span>
						</span>
					{/if}
					{#each skillNames as sk}
						<span
							class="inline-flex items-center gap-1 rounded border border-[#c89a3c]/60 bg-[#fdf8e7] px-1.5 py-0.5 text-[10px] font-semibold text-[#6e440c]"
						>
							<span
								class="pixelated inline-block shrink-0"
								style={skillIconStyle(sk.iconIndex ?? 208, 1)}
							></span>
							<span>{loc(sk.name)}</span>
						</span>
					{/each}
				</div>
			{/if}

			{#if onclick}
				<div class="mt-1.5 text-[10px] font-semibold text-trs-muted">
					{t('status.clickDetails')}
				</div>
			{/if}
		</div>
	{/if}
</div>
