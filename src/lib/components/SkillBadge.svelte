<script lang="ts">
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import { skillIconStyle } from '$lib/utils/icons';
	import type { TrsClass, TrsSkill } from '$lib/types';

	interface Props {
		skill?: TrsSkill | null;
		skillId?: number;
		learnLevel?: number | null;
		requiredClass?: TrsClass | null;
		requiredClassId?: number | null;
		compact?: boolean;
	}

	let {
		skill = null,
		skillId,
		learnLevel = null,
		requiredClass = null,
		requiredClassId = null,
		compact = false
	}: Props = $props();

	let hovered = $state(false);
	let triggerEl = $state<HTMLElement | null>(null);
	let popoverStyle = $state('');
	let loadedSkill = $state<TrsSkill | null>(null);
	let loadedReqClass = $state<TrsClass | null>(null);

	let resolvedSkill = $derived(skill ?? loadedSkill);
	let resolvedReqClass = $derived(requiredClass ?? loadedReqClass);

	$effect(() => {
		if (skill || skillId == null) return;
		let cancelled = false;
		void fetchData<TrsSkill[]>('skills.json').then((rows) => {
			if (!cancelled) {
				loadedSkill = rows.find((s) => s.id === skillId) ?? null;
			}
		});
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		if (requiredClass || !requiredClassId) return;
		let cancelled = false;
		void fetchData<TrsClass[]>('classes.json').then((rows) => {
			if (!cancelled) {
				loadedReqClass = rows.find((c) => c.id === requiredClassId) ?? null;
			}
		});
		return () => {
			cancelled = true;
		};
	});

	function updatePosition() {
		if (typeof window === 'undefined' || !triggerEl) return;
		const rect = triggerEl.getBoundingClientRect();
		const popWidth = 288;
		const estHeight = 175;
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
		updatePosition();
	}

	function hideHover() {
		hovered = false;
	}

	let iconIdx = $derived(resolvedSkill?.iconIndex ?? 208);
	let labelName = $derived(
		resolvedSkill ? loc(resolvedSkill.name) : skillId != null ? `Skill #${skillId}` : 'Skill'
	);
</script>

<!-- svelte-ignore a11y_no_noninteractive_tabindex -->
<span
	bind:this={triggerEl}
	role="group"
	tabindex="0"
	data-lang={i18n.lang}
	onmouseenter={showHover}
	onmouseleave={hideHover}
	onfocus={showHover}
	onblur={hideHover}
	class="inline-flex cursor-help items-center gap-1.5 rounded border transition focus:ring-2 focus:ring-trs-gold/50 focus:outline-none {learnLevel !=
	null
		? 'border-[#b8a567] bg-[#f6efd9] text-[#2b1e10] hover:border-[#6e440c]'
		: 'border-[#c89a3c] bg-[#fdf8e7] text-[#6e440c] hover:border-[#2c2010]'} {compact
		? 'px-1.5 py-0.5 text-[11px]'
		: 'px-2 py-0.5 text-xs'} font-semibold shadow-2xs"
>
	<span
		class="pixelated inline-block shrink-0"
		style={skillIconStyle(iconIdx, 1)}
		aria-hidden="true"
	></span>
	<span>{labelName}</span>
	{#if learnLevel != null}
		<span
			class="rounded border border-[#b8a567] bg-[#eee4c4] px-1 py-0 font-mono text-[10px] font-bold text-[#6e440c]"
		>
			Lv {learnLevel}
		</span>
	{/if}
	{#if resolvedReqClass}
		<span class="text-[10px] font-medium text-trs-muted">
			({loc(resolvedReqClass.name)})
		</span>
	{/if}
</span>

{#if hovered && resolvedSkill && popoverStyle}
	<div
		role="tooltip"
		style={popoverStyle}
		class="trs-scroll-frame pointer-events-none fixed z-[95] w-72 p-3 text-xs shadow-2xl"
	>
		<div class="flex items-start gap-2.5">
			<div
				class="flex size-10 shrink-0 items-center justify-center rounded border border-[#b8a567] bg-[#eee4c4] shadow-inner"
			>
				<span
					class="pixelated inline-block shrink-0"
					style={skillIconStyle(iconIdx, 2)}
					aria-hidden="true"
				></span>
			</div>
			<div class="min-w-0 flex-1">
				<div class="font-display text-sm font-bold text-[#2b1e10]">
					{loc(resolvedSkill.name)}
				</div>
				<div class="mt-0.5 flex flex-wrap items-center gap-1.5">
					<span
						class="rounded border border-[#b8a567] bg-[#eee4c4] px-1.5 py-0.5 text-[10px] font-bold text-[#6e440c]"
					>
						{resolvedSkill.category}
					</span>
					{#if resolvedSkill.formula}
						<span class="font-mono text-[10px] font-semibold text-trs-muted">
							{resolvedSkill.formula}
						</span>
					{/if}
				</div>
			</div>
		</div>

		<p class="mt-2 rounded border border-[#d6c797] bg-[#faf4e2] p-2 text-xs leading-relaxed text-[#2b1e10]">
			{loc(resolvedSkill.description)}
		</p>

		<div class="mt-2 flex flex-wrap items-center justify-between gap-1 text-[10px] font-semibold text-trs-muted">
			<span>
				{#if learnLevel != null}
					{t('status.learnAt')} {learnLevel}
					{#if resolvedReqClass}
						• {t('status.requiredClass')}: {loc(resolvedReqClass.name)}
					{/if}
				{:else}
					{t('status.innate')}
				{/if}
			</span>
			<span class="font-mono">{resolvedSkill.maskHex}</span>
		</div>
	</div>
{/if}
