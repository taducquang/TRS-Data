<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ChevronLeft,
		ChevronRight,
		FileCode2,
		Filter,
		HardDrive,
		Image as ImageIcon,
		Search,
		Sparkles,
		X
	} from 'lucide-svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';

	interface IdGapEntry {
		directory: string;
		pattern: string;
		foundCount: number;
		minId: number;
		maxId: number;
		missingRanges: string[];
		specialFiles: string[];
		notes: string;
	}

	interface FullUnusedItem {
		id: string;
		category: string;
		name: string;
		discPath: string;
		imageRelPath: string | null;
		sizeBytes: number;
		width: number;
		height: number;
		status: string;
		hypothesis: string;
		tags?: string[];
		pixelHash?: string;
		duplicateGroup?: string | null;
		notes?: string;
		meta?: Record<string, unknown>;
	}

	interface FullUnusedReport {
		volumeId?: string;
		bootExecutable?: string;
		exeSha256?: string;
		totalDiscFiles?: number;
		categoryCounts?: Record<string, number>;
		anomalousCounts?: Record<string, number>;
		idGaps?: IdGapEntry[];
		directoryFileCounts?: Record<string, number>;
		items: FullUnusedItem[];
	}

	const PAGE_SIZE = 48;

	let report = $state<FullUnusedReport | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

	let selectedCategory = $state<string>('All');
	let selectedStatus = $state<string>('All');
	let selectedReason = $state<string>('All');
	let onlyWithImages = $state(false);
	let searchQuery = $state('');
	let currentPage = $state(1);
	let inspectedItem = $state<FullUnusedItem | null>(null);
	let showIdGaps = $state(false);

	onMount(async () => {
		try {
			report = await fetchData<FullUnusedReport>('unused.json');
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let categories = $derived.by(() => {
		if (!report?.categoryCounts) return [];
		return Object.entries(report.categoryCounts).sort((a, b) => b[1] - a[1]);
	});

	let reasons = $derived.by(() => {
		if (!report) return [];
		const counts = new Map<string, number>();
		for (const it of report.items) {
			const r = it.hypothesis || 'Other';
			counts.set(r, (counts.get(r) ?? 0) + 1);
		}
		return [...counts.entries()].sort((a, b) => b[1] - a[1]);
	});

	let suspectCount = $derived(
		report ? report.items.filter((i) => i.status === 'Suspect').length : 0
	);
	let stubCount = $derived(report ? report.items.filter((i) => i.status === 'Stub').length : 0);

	let filteredItems = $derived.by(() => {
		if (!report) return [];
		const q = searchQuery.trim().toLowerCase();
		return report.items.filter((it) => {
			if (selectedCategory !== 'All' && it.category !== selectedCategory) return false;
			if (selectedStatus !== 'All' && it.status !== selectedStatus) return false;
			if (selectedReason !== 'All' && it.hypothesis !== selectedReason) return false;
			if (onlyWithImages && !it.imageRelPath) return false;
			if (q) {
				const hay = [
					it.id,
					it.name,
					it.category,
					it.discPath,
					it.status,
					it.hypothesis,
					it.notes ?? '',
					(it.tags ?? []).join(' '),
					it.duplicateGroup ?? ''
				]
					.join(' ')
					.toLowerCase();
				if (!hay.includes(q)) return false;
			}
			return true;
		});
	});

	let totalPages = $derived(Math.max(1, Math.ceil(filteredItems.length / PAGE_SIZE)));

	$effect(() => {
		void filteredItems.length;
		if (currentPage > totalPages) currentPage = 1;
	});

	let pagedItems = $derived(
		filteredItems.slice((currentPage - 1) * PAGE_SIZE, currentPage * PAGE_SIZE)
	);

	function statusBadgeClass(status: string): string {
		if (status === 'Stub') return 'border-rose-700/35 bg-rose-100 text-rose-900';
		return 'border-amber-700/35 bg-amber-100 text-amber-900';
	}

	function formatBytes(bytes: number): string {
		if (!bytes) return '0 B';
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
	}

	function setCategory(cat: string) {
		selectedCategory = cat;
		currentPage = 1;
	}

	function setStatus(st: string) {
		selectedStatus = st;
		currentPage = 1;
	}
</script>

<svelte:head>
	<title>{t('nav.unused')} — {t('app.title')}</title>
</svelte:head>

<svelte:window
	onkeydown={(e) => {
		if (e.key === 'Escape' && inspectedItem) {
			inspectedItem = null;
		}
	}}
/>

<div class="space-y-6">
	<!-- Page Heading -->
	<div class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between">
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.unused')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{loc({
					en: 'Unused Content & Cut Asset Explorer',
					ja: '未使用データ・没資産エクスプローラー',
					vi: 'Trình khám phá Tài nguyên Bị cắt & Chưa dùng'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: `Filtered exclusively to genuine cut, unreferenced, orphaned, stub, and debug PS1 assets (${report ? report.items.length.toLocaleString() : '627'} Suspect/Stub items, zero active BF/Standard files) plus 12 missing ID gap analyses.`,
					ja: `現役ファイル（BF501..652・BF801..976・BF214・BF499等）を完全除外し、真に未使用・未参照・孤立・欠番の資産${report ? report.items.length.toLocaleString() : '627'}件と欠番ID解析12種のみを厳選収録。`,
					vi: `Chỉ liệt kê ${report ? report.items.length.toLocaleString() : '627'} tài nguyên thực sự bị cắt, không tham chiếu, mồ côi hoặc rỗng (loại bỏ toàn bộ tệp đang dùng) cùng 12 phân tích khoảng trống ID.`
				})}
			</p>
		</div>

		{#if report}
			<div class="flex flex-wrap items-center gap-2 text-xs">
				<span class="rounded-full border border-trs-border bg-trs-surface px-3 py-1 font-mono font-semibold text-trs-ink">
					{report.totalDiscFiles?.toLocaleString() ?? '7,526'} disc scanned
				</span>
				<span class="rounded-full border border-trs-gold/50 bg-trs-gold-soft px-3 py-1 font-mono font-semibold text-trs-heading">
					{report.items.length.toLocaleString()} unused/stub
				</span>
			</div>
		{/if}
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if report}
		<!-- Truthful Status / ID Gaps Strip -->
		<div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
			<button
				type="button"
				onclick={() => setStatus('All')}
				class="trs-card flex flex-col items-start p-3.5 text-left transition {selectedStatus === 'All'
					? 'ring-2 ring-trs-gold'
					: 'hover:border-trs-gold/60'}"
			>
				<span class="text-[11px] font-bold tracking-wider text-trs-muted uppercase">
					{loc({ en: 'All Unused / Cut', ja: '未使用・没データ計', vi: 'Tổng chưa dùng' })}
				</span>
				<span class="mt-1 text-2xl font-bold text-trs-heading">
					{report.items.length.toLocaleString()}
				</span>
			</button>

			<button
				type="button"
				onclick={() => setStatus('Suspect')}
				class="trs-card flex flex-col items-start p-3.5 text-left transition {selectedStatus === 'Suspect'
					? 'ring-2 ring-trs-gold'
					: 'hover:border-trs-gold/60'}"
			>
				<span class="text-[11px] font-bold tracking-wider text-amber-800 uppercase">
					{loc({ en: 'Suspect / Unreferenced', ja: '未参照・未使用候補', vi: 'Nghi ngờ / Không tham chiếu' })}
				</span>
				<span class="mt-1 text-2xl font-bold text-trs-ink">
					{suspectCount.toLocaleString()}
				</span>
			</button>

			<button
				type="button"
				onclick={() => setStatus('Stub')}
				class="trs-card flex flex-col items-start p-3.5 text-left transition {selectedStatus === 'Stub'
					? 'ring-2 ring-trs-gold'
					: 'hover:border-trs-gold/60'}"
			>
				<span class="text-[11px] font-bold tracking-wider text-rose-800 uppercase">
					{loc({ en: 'Stub / Empty Slot', ja: '空スロット・スタブ', vi: 'Ô trống / Stub' })}
				</span>
				<span class="mt-1 text-2xl font-bold text-trs-ink">
					{stubCount.toLocaleString()}
				</span>
			</button>

			<button
				type="button"
				onclick={() => (showIdGaps = !showIdGaps)}
				class="trs-card flex flex-col items-start p-3.5 text-left transition {showIdGaps
					? 'ring-2 ring-trs-gold'
					: 'hover:border-trs-gold/60'}"
			>
				<span class="flex items-center gap-1 text-[11px] font-bold tracking-wider text-trs-heading uppercase">
					<HardDrive class="size-3.5" aria-hidden="true" />
					<span>{loc({ en: 'ID Gap Analyses', ja: '欠番ID解析', vi: 'Khoảng trống ID' })}</span>
				</span>
				<span class="mt-1 text-2xl font-bold text-trs-ink">
					{report.idGaps?.length ?? 0}
				</span>
			</button>
		</div>

		<!-- Search, Reason Filter & Category Filter Card -->
		<div class="trs-card space-y-4 p-4">
			<div class="flex flex-col gap-3 lg:flex-row lg:items-center">
				<div class="relative flex-1">
					<Search
						class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-trs-muted"
						aria-hidden="true"
					/>
					<input
						type="text"
						bind:value={searchQuery}
						oninput={() => (currentPage = 1)}
						placeholder={loc({
							en: 'Search by asset name, disc path (/BM1/, /EM1/), reason, or tag…',
							ja: '資産名・ディスクパス・理由・タグで検索…',
							vi: 'Tìm theo tên, đường dẫn đĩa (/BM1/, /EM1/), lý do hoặc thẻ…'
						})}
						class="w-full rounded-lg border border-trs-border bg-trs-bg/60 py-2 pr-9 pl-9 text-sm text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
					/>
					{#if searchQuery}
						<button
							type="button"
							onclick={() => {
								searchQuery = '';
								currentPage = 1;
							}}
							class="absolute top-1/2 right-2.5 -translate-y-1/2 text-trs-muted hover:text-trs-ink"
							aria-label={t('app.clear')}
						>
							<X class="size-4" />
						</button>
					{/if}
				</div>

				<select
					bind:value={selectedReason}
					onchange={() => (currentPage = 1)}
					aria-label={loc({ en: 'Filter by reason', ja: '理由で絞り込み', vi: 'Lọc theo lý do' })}
					class="rounded-lg border border-trs-border bg-trs-surface-alt px-3 py-2 text-xs font-semibold text-trs-ink focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
				>
					<option value="All">
						{loc({ en: 'All Reasons', ja: 'すべての理由', vi: 'Mọi lý do' })} ({report.items.length})
					</option>
					{#each reasons as [reason, count] (reason)}
						<option value={reason}>{reason} ({count})</option>
					{/each}
				</select>

				<label class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-trs-border bg-trs-surface-alt px-3 py-2 text-xs font-semibold text-trs-ink">
					<input
						type="checkbox"
						bind:checked={onlyWithImages}
						onchange={() => (currentPage = 1)}
						class="rounded border-trs-border text-trs-gold focus:ring-trs-gold"
					/>
					<ImageIcon class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
					<span>{loc({ en: 'Visual previews only', ja: '画像ありのみ', vi: 'Chỉ hiện có ảnh' })}</span>
				</label>
			</div>

			<!-- Category Pills -->
			<div class="flex flex-wrap items-center gap-1.5 border-t border-trs-border/70 pt-3">
				<span class="mr-1 inline-flex items-center gap-1 text-xs font-semibold text-trs-muted">
					<Filter class="size-3.5" aria-hidden="true" />
				</span>
				<button
					type="button"
					onclick={() => setCategory('All')}
					class="rounded-md border px-2.5 py-1 text-xs font-semibold transition {selectedCategory === 'All'
						? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
						: 'border-transparent bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
				>
					{t('app.all')}
				</button>
				{#each categories as [cat, count] (cat)}
					<button
						type="button"
						onclick={() => setCategory(cat)}
						class="rounded-md border px-2.5 py-1 text-xs font-semibold transition {selectedCategory === cat
							? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
							: 'border-transparent bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
					>
						{cat}
						<span class="ml-1 opacity-80">({count})</span>
					</button>
				{/each}

				<span class="ml-auto text-xs font-semibold text-trs-muted">
					{filteredItems.length.toLocaleString()} {t('app.results')}
				</span>
			</div>
		</div>

		<!-- Collapsible ID Gaps & Disc Directory Summary -->
		{#if showIdGaps && report.idGaps}
			<section class="trs-scroll-frame space-y-4 p-5">
				<div class="flex items-center justify-between border-b border-trs-border pb-2">
					<h2 class="font-display text-base font-bold text-trs-heading">
						{loc({
							en: 'Missing Disc ID Gaps & Archive Bounds',
							ja: 'ディスク連番の欠番レンジ解析',
							vi: 'Phân tích dải ID bị thiếu trên đĩa'
						})}
					</h2>
					<button
						type="button"
						onclick={() => (showIdGaps = false)}
						class="text-xs font-semibold text-trs-muted hover:text-trs-ink"
					>
						{t('app.close')}
					</button>
				</div>
				<div class="grid grid-cols-1 gap-3 md:grid-cols-2">
					{#each report.idGaps as gap}
						<div class="rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs space-y-1.5">
							<div class="flex items-center justify-between">
								<span class="font-mono font-bold text-trs-heading">{gap.directory} ({gap.pattern})</span>
								<span class="font-mono text-trs-muted">{gap.foundCount} files [{gap.minId}..{gap.maxId}]</span>
							</div>
							<p class="text-trs-ink">{gap.notes}</p>
							{#if gap.missingRanges.length > 0}
								<div class="flex flex-wrap gap-1 pt-1">
									<span class="font-semibold text-trs-muted">Missing:</span>
									{#each gap.missingRanges.slice(0, 18) as mr}
										<span class="rounded border border-rose-200 bg-rose-50 px-1.5 py-0.5 font-mono text-[10px] text-rose-800">
											{mr}
										</span>
									{/each}
									{#if gap.missingRanges.length > 18}
										<span class="text-[10px] text-trs-muted">+{gap.missingRanges.length - 18} more</span>
									{/if}
								</div>
							{/if}
						</div>
					{/each}
				</div>
			</section>
		{/if}

		<!-- Asset Cards Grid (Larger 96px+ crisp previews) -->
		{#if pagedItems.length === 0}
			<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.noResults')}</div>
		{:else}
			<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4">
				{#each pagedItems as item (item.id)}
					<button
						type="button"
						onclick={() => (inspectedItem = item)}
						class="trs-card group flex flex-col overflow-hidden text-left transition hover:-translate-y-0.5 hover:border-trs-gold"
					>
						<div class="relative flex h-48 w-full items-center justify-center overflow-hidden border-b border-trs-border bg-[#dfd3ae] p-3">
							{#if item.imageRelPath}
								<img
									src={assetUrl(item.imageRelPath)}
									alt={item.name}
									loading="lazy"
									class="pixelated min-h-24 min-w-24 max-h-40 max-w-full object-contain transition duration-200 group-hover:scale-105"
								/>
							{:else}
								<div class="flex flex-col items-center gap-2 text-[#6e440c]">
									<FileCode2 class="size-9 text-[#8a5710]" aria-hidden="true" />
									<span class="font-mono text-[11px] font-semibold text-[#2b1e10]">{item.discPath}</span>
								</div>
							{/if}
							<span
								class="absolute top-2 right-2 rounded-full border px-2 py-0.5 text-[10px] font-bold {statusBadgeClass(
									item.status
								)}"
							>
								{item.status}
							</span>
							<span class="absolute bottom-2 left-2 rounded border border-[#b8a567] bg-[#faf5e8]/95 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#2b1e10]">
								{item.category}
							</span>
						</div>

						<div class="flex flex-1 flex-col justify-between gap-2 p-3.5">
							<div>
								<h3 class="truncate font-display text-sm font-bold text-trs-heading group-hover:text-trs-gold-strong">
									{item.name}
								</h3>
								<div class="truncate font-mono text-[11px] text-trs-muted">{item.discPath}</div>
								<p class="mt-1.5 line-clamp-2 text-xs font-medium text-trs-ink">{item.hypothesis}</p>
							</div>
							<div class="flex items-center justify-between border-t border-trs-border/60 pt-2 font-mono text-[10px] text-trs-muted">
								<span>
									{item.width > 0 ? `${item.width}×${item.height}` : formatBytes(item.sizeBytes)}
								</span>
								{#if item.duplicateGroup}
									<span class="font-semibold text-purple-800">
										{item.duplicateGroup}
									</span>
								{/if}
							</div>
						</div>
					</button>
				{/each}
			</div>

			<!-- Pagination Bar -->
			{#if totalPages > 1}
				<div class="trs-card flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs text-trs-muted">
					<span>
						{t('app.page')} {currentPage} {t('app.of')} {totalPages}
						• {filteredItems.length.toLocaleString()} {t('app.results')}
					</span>
					<div class="flex items-center gap-2">
						<button
							type="button"
							disabled={currentPage <= 1}
							onclick={() => {
								currentPage = Math.max(1, currentPage - 1);
								window.scrollTo({ top: 0, behavior: 'smooth' });
							}}
							class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-3 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
						>
							<ChevronLeft class="size-3.5" aria-hidden="true" />
							<span>{t('app.prev')}</span>
						</button>
						<button
							type="button"
							disabled={currentPage >= totalPages}
							onclick={() => {
								currentPage = Math.min(totalPages, currentPage + 1);
								window.scrollTo({ top: 0, behavior: 'smooth' });
							}}
							class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-3 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
						>
							<span>{t('app.next')}</span>
							<ChevronRight class="size-3.5" aria-hidden="true" />
						</button>
					</div>
				</div>
			{/if}
		{/if}
	{/if}
</div>

<!-- Lightbox & Metadata Modal -->
{#if inspectedItem}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
		role="dialog"
		aria-modal="true"
		aria-label={inspectedItem.name}
	>
		<button
			type="button"
			onclick={() => (inspectedItem = null)}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>

		<div class="trs-scroll-frame relative z-10 flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden">
			<div class="flex items-center justify-between gap-3 border-b border-trs-border bg-trs-surface-alt px-5 py-4">
				<div class="min-w-0">
					<div class="flex flex-wrap items-center gap-2">
						<span class="rounded-full border px-2 py-0.5 text-[11px] font-bold {statusBadgeClass(inspectedItem.status)}">
							{inspectedItem.status}
						</span>
						<span class="rounded bg-trs-bg px-2 py-0.5 font-mono text-xs text-trs-muted">
							{inspectedItem.category}
						</span>
						<span class="font-mono text-xs text-trs-muted">{inspectedItem.discPath}</span>
					</div>
					<h2 class="mt-1 truncate font-display text-lg font-bold text-trs-heading">
						{inspectedItem.name}
					</h2>
				</div>
				<button
					type="button"
					onclick={() => (inspectedItem = null)}
					class="rounded-lg border border-trs-border bg-trs-surface p-2 text-trs-muted hover:border-trs-gold hover:text-trs-ink"
					aria-label={t('app.close')}
				>
					<X class="size-5" />
				</button>
			</div>

			<div class="grid flex-1 grid-cols-1 gap-5 overflow-y-auto p-5 md:grid-cols-12">
				<div class="flex items-center justify-center rounded-xl border border-trs-border bg-[#dfd3ae] p-4 md:col-span-6">
					{#if inspectedItem.imageRelPath}
						<img
							src={assetUrl(inspectedItem.imageRelPath)}
							alt={inspectedItem.name}
							class="pixelated min-h-32 min-w-32 max-h-96 w-auto object-contain"
						/>
					{:else}
						<div class="flex flex-col items-center gap-3 py-12 text-center text-[#6e440c]">
							<Sparkles class="size-10 text-[#8a5710]" aria-hidden="true" />
							<div class="font-mono text-xs font-semibold text-[#2b1e10]">{inspectedItem.discPath}</div>
							<div class="text-xs text-trs-muted">Non-raster binary / text record</div>
						</div>
					{/if}
				</div>

				<div class="space-y-4 text-xs md:col-span-6">
					<div class="trs-scroll-inset space-y-1.5 p-3.5">
						<div class="font-bold text-trs-muted uppercase">
							{loc({ en: 'Hypothesis & Notes', ja: '仮説・解析メモ', vi: 'Giả thuyết & Ghi chú' })}
						</div>
						<p class="text-sm font-semibold text-trs-heading">{inspectedItem.hypothesis}</p>
						{#if inspectedItem.notes}
							<p class="leading-relaxed text-trs-ink">{inspectedItem.notes}</p>
						{/if}
					</div>

					<dl class="grid grid-cols-2 gap-2">
						<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
							<dt class="text-[10px] font-bold text-trs-muted uppercase">Asset ID</dt>
							<dd class="mt-0.5 truncate font-mono font-semibold text-trs-ink">{inspectedItem.id}</dd>
						</div>
						<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
							<dt class="text-[10px] font-bold text-trs-muted uppercase">Dimensions / Size</dt>
							<dd class="mt-0.5 font-mono font-semibold text-trs-ink">
								{inspectedItem.width > 0 ? `${inspectedItem.width}×${inspectedItem.height} • ` : ''}
								{formatBytes(inspectedItem.sizeBytes)}
							</dd>
						</div>
						{#if inspectedItem.pixelHash}
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
								<dt class="text-[10px] font-bold text-trs-muted uppercase">Pixel Hash</dt>
								<dd class="mt-0.5 font-mono text-trs-ink">{inspectedItem.pixelHash}</dd>
							</div>
						{/if}
						{#if inspectedItem.duplicateGroup}
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
								<dt class="text-[10px] font-bold text-trs-muted uppercase">Duplicate Group</dt>
								<dd class="mt-0.5 font-mono font-bold text-purple-800">
									{inspectedItem.duplicateGroup}
								</dd>
							</div>
						{/if}
					</dl>

					{#if inspectedItem.tags && inspectedItem.tags.length > 0}
						<div class="flex flex-wrap gap-1.5">
							{#each inspectedItem.tags as tag}
								<span class="rounded-full border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[10px] text-trs-muted">
									#{tag}
								</span>
							{/each}
						</div>
					{/if}

					{#if inspectedItem.meta && Object.keys(inspectedItem.meta).length > 0}
						<div class="rounded-xl border border-trs-border bg-trs-surface-alt p-3">
							<div class="mb-2 font-bold text-trs-muted uppercase">Metadata</div>
							<pre class="max-h-40 overflow-auto font-mono text-[11px] leading-relaxed text-trs-ink">{JSON.stringify(
									inspectedItem.meta,
									null,
									2
								)}</pre>
						</div>
					{/if}
				</div>
			</div>
		</div>
	</div>
{/if}
