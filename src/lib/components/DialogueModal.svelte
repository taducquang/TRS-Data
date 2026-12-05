<script lang="ts">
	import { base } from '$app/paths';
	import { Columns3, ExternalLink, MessageSquareText, ScrollText, X } from 'lucide-svelte';
	import PortraitBox from './PortraitBox.svelte';
	import { fallbackLangTag, i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import type { DialogueFile, DialogueTurn, LocalizedInput } from '$lib/types';

	interface Props {
		fileId: string;
		highlightRecordId?: number | null;
		highlightRecordIds?: number[] | null;
		title?: LocalizedInput;
		singleSceneOnly?: boolean;
		onClose: () => void;
	}

	let {
		fileId,
		highlightRecordId = null,
		highlightRecordIds = null,
		title,
		singleSceneOnly,
		onClose
	}: Props = $props();

	let loading = $state(true);
	let error = $state('');
	let data = $state<DialogueFile | null>(null);
	let compareMode = $state(false);
	let viewSingleScene = $state(false);
	let scrollContainer = $state<HTMLDivElement | null>(null);

	let highlightSet = $derived.by(() => {
		const s = new Set<number>();
		if (highlightRecordId != null) s.add(highlightRecordId);
		for (const id of highlightRecordIds ?? []) {
			if (id != null) s.add(id);
		}
		return s;
	});

	$effect(() => {
		void fileId;
		viewSingleScene = singleSceneOnly ?? (highlightSet.size > 0);
	});

	$effect(() => {
		let cancelled = false;
		loading = true;
		error = '';
		void fetchData<DialogueFile>(`dialogues/files/${fileId}.json`)
			.then((res) => {
				if (!cancelled) {
					data = res;
				}
			})
			.catch((e) => {
				if (!cancelled) {
					error = e instanceof Error ? e.message : t('app.error');
				}
			})
			.finally(() => {
				if (!cancelled) loading = false;
			});
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		if (!loading && data && highlightSet.size > 0 && scrollContainer) {
			const firstId = [...highlightSet][0];
			const el = scrollContainer.querySelector(`[data-record-id="${firstId}"]`);
			if (el instanceof HTMLElement) {
				el.scrollIntoView({ behavior: 'smooth', block: 'center' });
			}
		}
	});

	let resolvedTitle = $derived.by(() => {
		if (title) return loc(title);
		if (data?.title) return loc(data.title);
		return data?.file ?? fileId;
	});

	let visibleEntries = $derived(
		(data?.entries ?? []).filter((e) => !e.isMetadata)
	);

	let hasMatchingScene = $derived(
		highlightSet.size > 0 && visibleEntries.some((e) => highlightSet.has(e.recordId))
	);

	let displayedEntries = $derived(
		viewSingleScene && hasMatchingScene
			? visibleEntries.filter((e) => highlightSet.has(e.recordId))
			: visibleEntries
	);

	interface RenderedTurn {
		key: string;
		recordId: number;
		side: 'left' | 'right';
		turn: DialogueTurn;
	}

	let renderedTurns = $derived.by<RenderedTurn[]>(() => {
		const out: RenderedTurn[] = [];
		let lastSpeakerKey = '';
		let currentSide: 'left' | 'right' = 'left';

		for (const entry of displayedEntries) {
			const firstSpeaker: unknown = entry.speakers?.[0];
			const fallbackPortraitId =
				typeof firstSpeaker === 'string'
					? firstSpeaker
					: typeof firstSpeaker === 'number'
						? `EF${String(firstSpeaker).padStart(3, '0')}`
						: null;
			const fallbackEfId =
				fallbackPortraitId && fallbackPortraitId.startsWith('BF')
					? `EF${fallbackPortraitId.slice(2)}`
					: fallbackPortraitId;
			const turns: DialogueTurn[] =
				entry.turns && entry.turns.length > 0
					? entry.turns
					: [
							{
								speakerPortraitId: fallbackPortraitId,
								speakerPortraitPath: fallbackEfId
									? `assets/sprites/portraits/${fallbackEfId}/portrait.webp`
									: null,
								speakerCharId: null,
								speakerName: null,
								text: entry.text
							}
						];

			turns.forEach((turn, ti) => {
				const sk =
					turn.speakerPortraitId ??
					turn.speakerName?.en ??
					`anon-${entry.recordId}-${ti}`;
				if (lastSpeakerKey && sk !== lastSpeakerKey) {
					currentSide = currentSide === 'left' ? 'right' : 'left';
				}
				lastSpeakerKey = sk;
				out.push({
					key: `${entry.index}-${ti}`,
					recordId: entry.recordId,
					side: currentSide,
					turn
				});
			});
		}
		return out;
	});

	function handleKeydown(e: KeyboardEvent) {
		if (e.key === 'Escape') {
			e.preventDefault();
			e.stopPropagation();
			e.stopImmediatePropagation();
			onClose();
		}
	}
</script>

<svelte:window onkeydowncapture={handleKeydown} />

<div
	role="dialog"
	aria-modal="true"
	aria-label={resolvedTitle}
	class="fixed inset-0 z-[80] flex items-center justify-center p-3 sm:p-6"
	data-lang={i18n.lang}
>
	<button
		type="button"
		tabindex="-1"
		aria-label={t('app.close')}
		onclick={onClose}
		class="fixed inset-0 bg-black/55 backdrop-blur-xs"
	></button>

	<div class="trs-scroll-frame relative z-10 flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden shadow-2xl">
		<!-- Dedicated Modal Header -->
		<div
			class="flex flex-wrap items-center justify-between gap-2 border-b border-[#b8a567] bg-gradient-to-b from-[#e6dcba] to-[#d6c797] px-4 py-2.5"
		>
			<div class="flex min-w-0 items-center gap-2">
				<MessageSquareText class="size-4.5 shrink-0 text-[#6e440c]" aria-hidden="true" />
				<div class="min-w-0">
					<h3 class="font-display truncate text-sm font-bold text-[#2b1e10] sm:text-base">
						{resolvedTitle}
					</h3>
					{#if data?.file}
						<span class="font-mono text-[11px] font-semibold text-[#5f4b32]">{data.file}</span>
					{/if}
				</div>
			</div>

			<div class="flex flex-wrap items-center gap-2">
				{#if hasMatchingScene && visibleEntries.length > 1}
					<button
						type="button"
						onclick={() => (viewSingleScene = !viewSingleScene)}
						class="inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-bold transition {viewSingleScene
							? 'border-[#8f7a3e] bg-[#f6efd9] text-[#2b1e10] hover:border-[#2c2010]'
							: 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'}"
					>
						<ScrollText class="size-3.5" />
						<span>
							{viewSingleScene
								? `${t('status.showFullScript')} (${visibleEntries.length})`
								: t('status.singleScene')}
						</span>
					</button>
				{/if}

				<button
					type="button"
					onclick={() => (compareMode = !compareMode)}
					class="inline-flex items-center gap-1.5 rounded border px-2.5 py-1 text-xs font-bold transition {compareMode
						? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
						: 'border-[#8f7a3e] bg-[#f6efd9] text-[#2b1e10] hover:border-[#2c2010]'}"
				>
					<Columns3 class="size-3.5" />
					<span>{compareMode ? t('dlg.compare') : t('dlg.single')}</span>
				</button>

				<a
					href="{base}/dialogues/?file={encodeURIComponent(fileId)}"
					class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#f6efd9] px-2.5 py-1 text-xs font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#faf4e2]"
				>
					<ExternalLink class="size-3.5" />
					<span class="hidden sm:inline">{t('dlg.openBrowser')}</span>
				</a>

				<button
					type="button"
					onclick={onClose}
					aria-label={t('app.close')}
					class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#f6efd9] px-2 py-1 text-xs font-bold text-[#2b1e10] transition hover:border-[#9e2a2b] hover:text-[#9e2a2b]"
				>
					<X class="size-4" />
					<span class="hidden sm:inline">{t('app.close')}</span>
				</button>
			</div>
		</div>

		<!-- Scrollable Dialogue Body -->
		<div bind:this={scrollContainer} class="flex-1 space-y-2.5 overflow-x-hidden overflow-y-auto overscroll-contain p-4">
			{#if loading}
				<p class="py-12 text-center text-sm font-medium text-trs-muted">{t('app.loading')}</p>
			{:else if error}
				<p class="py-8 text-center text-sm font-semibold text-[#9e2a2b]">{error}</p>
			{:else if renderedTurns.length === 0}
				<p class="py-8 text-center text-sm text-trs-muted">{t('app.noResults')}</p>
			{:else}
				{#each renderedTurns as item (item.key)}
					{@const isHighlight = highlightSet.has(item.recordId)}
					{@const isRight = item.side === 'right'}
					{@const modalPortraitPath = item.turn.speakerPortraitPath ?? item.turn.portraitPath ?? null}
					{@const modalIsBf = Boolean(modalPortraitPath?.includes('portraits_bf'))}
					{@const modalSpeakerLabel = item.turn.speakerName
						? loc(item.turn.speakerName)
						: loc({ en: 'Narrator', ja: 'ナレーション', vi: 'Dẫn chuyện' })}
					<div
						data-record-id={item.recordId}
						class="trs-scroll-inset flex items-start gap-3 p-3 transition {isRight
							? 'flex-row-reverse text-right'
							: 'flex-row text-left'} {isHighlight
							? 'border-[#c89a3c] bg-[#fdf4d7] ring-2 ring-[#c89a3c]'
							: ''}"
					>
						<!-- Uniform w-20 Speaker Portrait Column -->
						<div class="flex w-20 shrink-0 flex-col items-center gap-1">
							<PortraitBox
								portraitId={item.turn.speakerPortraitId}
								portraitPath={modalPortraitPath}
								alt={modalSpeakerLabel}
								size="md"
								transparentBg={modalIsBf}
								tone={isHighlight ? 'gold' : 'neutral'}
							/>
							{#if item.turn.speakerName}
								<span class="w-full truncate text-center text-[11px] font-bold text-[#6e440c]">
									{modalSpeakerLabel}
								</span>
							{/if}
						</div>

						<!-- Dialogue Bubble Text -->
						<div class="min-w-0 flex-1 space-y-1.5">
							<div class="flex items-center gap-2 {isRight ? 'justify-end' : 'justify-start'}">
								<span class="font-mono text-[10px] font-semibold text-trs-muted">
									#{item.recordId}
								</span>
							</div>

							{#if compareMode}
								<div class="grid grid-cols-1 gap-2 text-left md:grid-cols-3">
									<div class="rounded border border-[#d6c797] bg-[#faf4e2] p-2">
										<div class="mb-0.5 text-[10px] font-bold text-trs-muted uppercase">EN</div>
										<p class="whitespace-pre-line text-xs leading-relaxed text-[#2b1e10]">
											{item.turn.text.en || '—'}
										</p>
									</div>
									<div class="rounded border border-[#d6c797] bg-[#faf4e2] p-2">
										<div class="mb-0.5 text-[10px] font-bold text-trs-muted uppercase">JP</div>
										<p class="whitespace-pre-line text-xs leading-relaxed text-[#2b1e10]">
											{item.turn.text.ja || '—'}
										</p>
									</div>
									<div class="rounded border border-[#d6c797] bg-[#faf4e2] p-2">
										<div class="mb-0.5 text-[10px] font-bold text-trs-muted uppercase">VN</div>
										<p class="whitespace-pre-line text-xs leading-relaxed text-[#2b1e10]">
											{item.turn.text.vi || '—'}
										</p>
									</div>
								</div>
							{:else}
								{@const fbTag = fallbackLangTag(item.turn.text)}
								{#if fbTag}
									<span
										title={loc({
											en: `Original ${fbTag} text shown (not translated in ROM/patch)`,
											ja: `未翻訳のため ${fbTag} 原文を表示しています`,
											vi: `Hiển thị bản ${fbTag} do ROM/bản dịch không có nội dung cho mục này`
										})}
										class="inline-block rounded border border-[#b8a567] bg-[#efe4c2] px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-[#6e440c]"
									>
										{fbTag}
									</span>
								{/if}
								<p class="whitespace-pre-line text-sm leading-relaxed text-[#2b1e10]">
									{loc(item.turn.text) || '—'}
								</p>
							{/if}
						</div>
					</div>
				{/each}
			{/if}
		</div>
	</div>
</div>
