<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import {
		ChevronLeft,
		ChevronRight,
		ExternalLink,
		FileCode2,
		Filter,
		HardDrive,
		Image as ImageIcon,
		MapPin,
		MessageSquareText,
		Search,
		Sparkles,
		Users,
		X
	} from 'lucide-svelte';
	import ChibiUnitIcon from '$lib/components/ChibiUnitIcon.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { spriteIconStyle } from '$lib/utils/icons';
	import type { UnusedItem, UnusedReportData } from '$lib/types';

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

	const PER_PAGE_OPTIONS = [8, 12, 16] as const;

	let report = $state<UnusedReportData | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

	let selectedCategory = $state<string>('All');
	let selectedStatus = $state<string>('All');
	let selectedReason = $state<string>('All');
	let hideEmptyStubs = $state(true);
	let onlyWithImages = $state(false);
	let searchQuery = $state('');
	let perPage = $state<number>(12);
	let currentPage = $state(1);
	let inspectedItem = $state<UnusedItem | null>(null);
	let showIdGaps = $state(false);

	function applyHashFromLocation() {
		const h = readHash();
		if (!h) return;
		if (h.toLowerCase() === 'all') {
			selectedCategory = 'All';
			currentPage = 1;
			return;
		}
		if (report) {
			const match = categories.find(([cat]) => cat.toLowerCase() === h.toLowerCase());
			if (match) {
				selectedCategory = match[0];
				currentPage = 1;
			}
		} else {
			selectedCategory = h;
		}
	}

	onMount(async () => {
		applyHashFromLocation();
		try {
			report = await fetchData<UnusedReportData>('unused.json');
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
			applyHashFromLocation();
		}
	});

	function itemName(it: UnusedItem): string {
		if (it.localizedName) return loc(it.localizedName);
		return it.name ?? it.title ?? it.id ?? '—';
	}

	function itemSummary(it: UnusedItem): string {
		if (it.summary) return loc(it.summary);
		return it.hypothesis ?? '';
	}

	function itemHasVisual(it: UnusedItem): boolean {
		return Boolean(
			it.imageRelPath ||
				(it.category === 'Items' && (it.wpic !== undefined || it.iconIndex !== undefined)) ||
				(it.previewUnits && it.previewUnits.length > 0) ||
				(it.previewLines && it.previewLines.length > 0)
		);
	}

	let basePool = $derived.by(() => {
		if (!report) return [];
		if (!hideEmptyStubs) return report.items;
		return report.items.filter((it) => !it.isEmptyStub);
	});

	let categories = $derived.by(() => {
		const counts = new Map<string, number>();
		for (const it of basePool) {
			const c = it.category || 'Other';
			counts.set(c, (counts.get(c) ?? 0) + 1);
		}
		return [...counts.entries()].sort((a, b) => b[1] - a[1]);
	});

	let reasons = $derived.by(() => {
		const counts = new Map<string, number>();
		for (const it of basePool) {
			const r = it.hypothesis || 'Other';
			counts.set(r, (counts.get(r) ?? 0) + 1);
		}
		return [...counts.entries()].sort((a, b) => b[1] - a[1]);
	});

	let suspectCount = $derived(basePool.filter((i) => i.status === 'Suspect').length);
	let stubCount = $derived(
		report ? report.items.filter((i) => i.isEmptyStub || i.status === 'Stub').length : 0
	);
	let idGapsList = $derived((report?.idGaps ?? []) as IdGapEntry[]);

	let filteredItems = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return basePool.filter((it) => {
			if (selectedCategory !== 'All' && it.category !== selectedCategory) return false;
			if (selectedStatus !== 'All' && it.status !== selectedStatus) return false;
			if (selectedReason !== 'All' && it.hypothesis !== selectedReason) return false;
			if (onlyWithImages && !itemHasVisual(it)) return false;
			if (q) {
				const unitText = (it.previewUnits ?? [])
					.map((u) => `${u.name.en} ${u.name.ja} ${u.name.vi} ${u.className.en}`)
					.join(' ');
				const lineText = (it.previewLines ?? [])
					.map((ln) => `${ln.en} ${ln.ja} ${ln.vi}`)
					.join(' ');
				const hay = [
					it.id ?? '',
					it.name ?? '',
					it.localizedName ? `${it.localizedName.en} ${it.localizedName.ja} ${it.localizedName.vi}` : '',
					it.localizedDesc ? `${it.localizedDesc.en} ${it.localizedDesc.ja} ${it.localizedDesc.vi}` : '',
					it.summary ? `${it.summary.en} ${it.summary.ja} ${it.summary.vi}` : '',
					it.category ?? '',
					it.discPath ?? '',
					it.mapId ?? '',
					it.dialogueFileId ?? '',
					it.status ?? '',
					it.hypothesis ?? '',
					unitText,
					lineText,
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

	let totalPages = $derived(Math.max(1, Math.ceil(filteredItems.length / perPage)));

	$effect(() => {
		void filteredItems.length;
		void perPage;
		if (currentPage > totalPages) currentPage = 1;
	});

	$effect(() => {
		if (!report) return;
		if (
			selectedCategory !== 'All' &&
			!categories.some(([cat]) => cat.toLowerCase() === selectedCategory.toLowerCase())
		) {
			selectedCategory = 'All';
		}
	});

	let pagedItems = $derived(
		filteredItems.slice((currentPage - 1) * perPage, currentPage * perPage)
	);

	let showingFrom = $derived(filteredItems.length === 0 ? 0 : (currentPage - 1) * perPage + 1);
	let showingTo = $derived(Math.min(filteredItems.length, currentPage * perPage));
	let showingRangeLabel = $derived(
		t('db.showingRange')
			.replace('{from}', showingFrom.toLocaleString())
			.replace('{to}', showingTo.toLocaleString())
			.replace('{total}', filteredItems.length.toLocaleString())
	);

	function statusBadgeClass(it: UnusedItem): string {
		if (it.isEmptyStub || it.status === 'Stub') return 'border-rose-700/35 bg-rose-100 text-rose-900';
		return 'border-amber-700/35 bg-amber-100 text-amber-900';
	}

	function formatBytes(bytes?: number): string {
		if (!bytes) return '0 B';
		if (bytes < 1024) return `${bytes} B`;
		if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
		return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
	}

	function setCategory(cat: string) {
		selectedCategory = cat;
		currentPage = 1;
		pushHash(cat.toLowerCase());
	}

	function setStatus(st: string) {
		selectedStatus = st;
		if (st === 'Stub') hideEmptyStubs = false;
		currentPage = 1;
	}
</script>

<svelte:head>
	<title>{t('nav.unused')} — {t('app.title')}</title>
</svelte:head>

<svelte:window
	onhashchange={applyHashFromLocation}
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
					en: `Inspect cut portraits, unused items/weapons with stats & art, unreferenced battle maps, UDATA enemy formations, decoded text scripts, and battle VFX (${report ? report.items.length.toLocaleString() : '527'} genuine unused/stub entries).`,
					ja: `未使用顔グラ・没アイテム（能力・画像付き）・未採用マップ・未使用部隊データ・解読済みスクリプト・VFX全${report ? report.items.length.toLocaleString() : '527'}件を収録。`,
					vi: `Khám phá chân dung thử nghiệm, vật phẩm bị cắt, bản đồ ẩn, đội hình UDATA, kịch bản đã giải mã và hiệu ứng VFX (${report ? report.items.length.toLocaleString() : '527'} mục).`
				})}
			</p>
		</div>

		{#if report}
			<div class="flex flex-wrap items-center gap-2 text-xs">
				<span class="rounded-full border border-trs-border bg-trs-surface px-3 py-1 font-mono font-semibold text-trs-ink">
					{report.totalDiscFiles?.toLocaleString() ?? '7,526'} disc scanned
				</span>
				<span class="rounded-full border border-trs-gold/50 bg-trs-gold-soft px-3 py-1 font-mono font-semibold text-trs-heading">
					{basePool.length.toLocaleString()} shown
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
		<!-- Summary KPI Cards -->
		<div class="grid grid-cols-2 gap-3 sm:grid-cols-4">
			<button
				type="button"
				onclick={() => setStatus('All')}
				class="trs-card flex flex-col items-start p-3.5 text-left transition {selectedStatus === 'All'
					? 'ring-2 ring-trs-gold'
					: 'hover:border-trs-gold/60'}"
			>
				<span class="text-[11px] font-bold tracking-wider text-trs-muted uppercase">
					{loc({ en: 'Active View', ja: '表示対象', vi: 'Đang hiển thị' })}
				</span>
				<span class="mt-1 text-2xl font-bold text-trs-heading">
					{basePool.length.toLocaleString()}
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
					{loc({ en: 'Cut / Unreferenced', ja: '未参照・没データ', vi: 'Chưa dùng / Bị cắt' })}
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
					{t('unused.emptyStubBadge')}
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
					{idGapsList.length}
				</span>
			</button>
		</div>

		<!-- Search, Filters & Category Pills -->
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
							en: 'Search by asset name, character, item, map ID, or text snippet…',
							ja: '名前・キャラ・アイテム・マップID・台詞で検索…',
							vi: 'Tìm theo tên, nhân vật, vật phẩm, mã bản đồ hoặc lời thoại…'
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
						{loc({ en: 'All Reasons', ja: 'すべての理由', vi: 'Mọi lý do' })} ({basePool.length})
					</option>
					{#each reasons as [reason, count] (reason)}
						<option value={reason}>{reason} ({count})</option>
					{/each}
				</select>

				<label class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-trs-border bg-trs-surface-alt px-3 py-2 text-xs font-semibold text-trs-ink">
					<input
						type="checkbox"
						bind:checked={hideEmptyStubs}
						onchange={() => (currentPage = 1)}
						class="rounded border-trs-border text-trs-gold focus:ring-trs-gold"
					/>
					<span>{t('unused.hideEmptyStubs')}</span>
				</label>

				<label class="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-trs-border bg-trs-surface-alt px-3 py-2 text-xs font-semibold text-trs-ink">
					<input
						type="checkbox"
						bind:checked={onlyWithImages}
						onchange={() => (currentPage = 1)}
						class="rounded border-trs-border text-trs-gold focus:ring-trs-gold"
					/>
					<ImageIcon class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
					<span>{loc({ en: 'Visuals only', ja: 'プレビューあり', vi: 'Chỉ có xem trước' })}</span>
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

				<div class="ml-auto flex flex-wrap items-center gap-3">
					<div class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface-alt p-1 text-xs">
						<span class="px-1.5 font-semibold text-trs-muted">{t('db.perPage')}:</span>
						{#each PER_PAGE_OPTIONS as opt (opt)}
							<button
								type="button"
								onclick={() => {
									perPage = opt;
									currentPage = 1;
								}}
								aria-pressed={perPage === opt}
								class="rounded px-2 py-0.5 font-semibold transition {perPage === opt
									? 'bg-[#c89a3c] text-[#2b1e10] shadow-xs'
									: 'text-trs-muted hover:text-trs-ink'}"
							>
								{opt}
							</button>
						{/each}
					</div>
					<span class="text-xs font-semibold text-trs-muted">
						{filteredItems.length.toLocaleString()} {t('app.results')}
					</span>
				</div>
			</div>
		</div>

		<!-- Collapsible ID Gaps Summary -->
		{#if showIdGaps && idGapsList.length > 0}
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
					{#each idGapsList as gap}
						<div class="space-y-1.5 rounded-xl border border-trs-border bg-trs-surface p-3.5 text-xs">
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

		{#snippet paginationBar(scrollToTop: boolean)}
			<div class="trs-card flex flex-wrap items-center justify-between gap-3 px-4 py-2.5 text-xs text-trs-muted">
				<span class="font-semibold text-trs-ink">{showingRangeLabel}</span>
				<div class="flex items-center gap-2">
					<button
						type="button"
						disabled={currentPage <= 1}
						onclick={() => {
							currentPage = Math.max(1, currentPage - 1);
							if (scrollToTop) window.scrollTo({ top: 0, behavior: 'smooth' });
						}}
						class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-3 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
					>
						<ChevronLeft class="size-3.5" aria-hidden="true" />
						<span>{t('db.prev')}</span>
					</button>
					<span class="px-1.5 font-semibold text-trs-heading">
						{t('app.page')} {currentPage} / {totalPages}
					</span>
					<button
						type="button"
						disabled={currentPage >= totalPages}
						onclick={() => {
							currentPage = Math.min(totalPages, currentPage + 1);
							if (scrollToTop) window.scrollTo({ top: 0, behavior: 'smooth' });
						}}
						class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-3 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
					>
						<span>{t('db.next')}</span>
						<ChevronRight class="size-3.5" aria-hidden="true" />
					</button>
				</div>
			</div>
		{/snippet}

		<!-- Rich Visual Asset Cards Grid -->
		{#if pagedItems.length === 0}
			<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.noResults')}</div>
		{:else}
			{@render paginationBar(false)}

			<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-4">
				{#each pagedItems as item, idx (item.id ?? `${item.category}-${idx}`)}
					{@const dispName = itemName(item)}
					{@const dispSummary = itemSummary(item)}
					{@const iconId = item.wpic ?? item.iconIndex}
					{@const hasUnits = Boolean(item.previewUnits && item.previewUnits.length > 0)}
					{@const hasLines = Boolean(item.previewLines && item.previewLines.length > 0)}
					<button
						type="button"
						onclick={() => (inspectedItem = item)}
						class="trs-card group flex flex-col overflow-hidden text-left transition hover:-translate-y-0.5 hover:border-trs-gold"
					>
						<!-- Card Preview Stage -->
						<div
							class="relative flex h-48 w-full flex-col items-center justify-center overflow-hidden border-b border-trs-border p-3 {item.category === 'Maps'
								? 'bg-[#dfd3ae]'
								: 'bg-[#efe4c2]'}"
						>
							{#if item.isEmptyStub}
								<div class="flex flex-col items-center gap-2 text-center text-[#6e440c]">
									<FileCode2 class="size-8 text-[#8a5710]/70" aria-hidden="true" />
									<span class="rounded-full border border-rose-700/30 bg-rose-100/90 px-2.5 py-0.5 text-[11px] font-bold text-rose-900">
										{t('unused.emptyStubBadge')}
									</span>
									<span class="max-w-full truncate font-mono text-[10px] text-trs-muted">{item.discPath ?? ''}</span>
								</div>
							{:else if item.category === 'Units' && hasUnits && item.previewUnits}
								<div class="flex w-full flex-col gap-1.5 px-1">
									<div class="flex items-center justify-between text-[10px] font-bold tracking-wider text-trs-heading uppercase">
										<span class="inline-flex items-center gap-1">
											<Users class="size-3" aria-hidden="true" />
											{t('unused.unitsInside')}
										</span>
										<span class="font-mono">{item.totalUnits ?? item.previewUnits.length}</span>
									</div>
									<div class="grid grid-cols-2 gap-1.5">
										{#each item.previewUnits.slice(0, 4) as u, ui (`${ui}-${u.name.en}`)}
											<div class="flex items-center gap-1.5 rounded-lg border border-trs-border bg-[#faf5e8]/95 px-1.5 py-1 text-[10px]">
												{#if u.portraitPath}
													<PortraitBox
														portraitPath={u.portraitPath}
														alt={loc(u.name)}
														size="sm"
														transparentBg={true}
														class="size-7!"
													/>
												{:else}
													<ChibiUnitIcon path={u.mapSpritePath} alt={loc(u.name)} size={26} />
												{/if}
												<div class="min-w-0 flex-1">
													<div class="truncate font-bold text-trs-ink">{loc(u.name)}</div>
													<div class="truncate text-[9px] text-trs-muted">
														{loc(u.className)}{u.level ? ` • Lv ${u.level}` : ''}
													</div>
												</div>
											</div>
										{/each}
									</div>
								</div>
							{:else if (item.category === 'Scripts' || item.category === 'Events') && hasLines && item.previewLines}
								<div class="flex w-full flex-col gap-1.5 px-1 text-left">
									<div class="flex items-center gap-1 text-[10px] font-bold tracking-wider text-trs-heading uppercase">
										<MessageSquareText class="size-3" aria-hidden="true" />
										<span>{t('unused.dialoguePreview')}</span>
									</div>
									{#each item.previewLines.slice(0, 2) as line, li (`ln-${li}`)}
										<p class="line-clamp-2 rounded-md border border-trs-border bg-[#faf5e8]/95 px-2.5 py-1.5 text-[11px] leading-snug text-trs-ink">
											“{loc(line)}”
										</p>
									{/each}
								</div>
							{:else if item.imageRelPath}
								<img
									src={assetUrl(item.imageRelPath)}
									alt={dispName}
									loading="lazy"
									class="pixelated min-h-20 min-w-20 max-h-36 max-w-full object-contain transition duration-200 group-hover:scale-105"
								/>
							{:else if item.category === 'Items' && iconId !== undefined}
								<div class="flex flex-col items-center gap-2">
									<span
										class="pixelated inline-block rounded-lg border border-[#b8a567] bg-[#faf5e8] shadow-xs transition duration-200 group-hover:scale-110"
										style={spriteIconStyle(iconId, 3)}
									></span>
								</div>
							{:else}
								<div class="flex flex-col items-center gap-2 text-center text-[#6e440c]">
									<FileCode2 class="size-9 text-[#8a5710]" aria-hidden="true" />
									<span class="font-mono text-[11px] font-semibold text-[#2b1e10]">{item.discPath ?? ''}</span>
								</div>
							{/if}

							<span
								class="absolute top-2 right-2 rounded-full border px-2 py-0.5 text-[10px] font-bold {statusBadgeClass(
									item
								)}"
							>
								{item.isEmptyStub ? t('unused.emptyStubBadge') : item.status}
							</span>
							<span class="absolute bottom-2 left-2 rounded border border-[#b8a567] bg-[#faf5e8]/95 px-2 py-0.5 font-mono text-[10px] font-semibold text-[#2b1e10]">
								{item.category}
							</span>
							{#if item.category === 'Maps' && item.tilesX && item.tilesY}
								<span class="absolute right-2 bottom-2 rounded border border-[#b8a567] bg-[#faf5e8]/95 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#6e440c]">
									{item.tilesX}×{item.tilesY}
								</span>
							{/if}
						</div>

						<!-- Card Metadata Body -->
						<div class="flex flex-1 flex-col justify-between gap-2 p-3.5">
							<div>
								<h3 class="truncate font-display text-sm font-bold text-trs-heading group-hover:text-trs-gold-strong">
									{dispName}
								</h3>
								{#if item.category === 'Items' && item.itemStats && !item.isEmptyStub}
									<div class="mt-1.5 flex flex-wrap gap-1 font-mono text-[10px]">
										{#if item.itemStats.atk !== undefined && item.itemStats.itemGroup === 'weapon'}
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-trs-ink">
												ATK {item.itemStats.atk}
											</span>
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-trs-ink">
												HIT {item.itemStats.hit ?? 0}
											</span>
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-trs-ink">
												CRT {item.itemStats.crt ?? 0}
											</span>
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-trs-ink">
												WT {item.itemStats.wt ?? 0}
											</span>
										{/if}
										{#if item.itemStats.uses !== undefined}
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-trs-muted">
												{item.itemStats.uses} {t('stats.uses')}
											</span>
										{/if}
									</div>
									{#if item.localizedDesc}
										<p class="mt-1.5 line-clamp-2 text-xs leading-snug text-trs-muted">
											{loc(item.localizedDesc)}
										</p>
									{/if}
								{:else}
									<div class="truncate font-mono text-[10px] text-trs-muted">{item.discPath ?? ''}</div>
									<p class="mt-1.5 line-clamp-2 text-xs font-medium text-trs-ink">{dispSummary}</p>
								{/if}
							</div>
							<div class="flex items-center justify-between border-t border-trs-border/60 pt-2 font-mono text-[10px] text-trs-muted">
								<span>
									{#if item.width && item.height}
										{item.width}×{item.height}
									{:else if item.totalUnits !== undefined}
										{item.totalUnits} units
									{:else}
										{formatBytes(item.sizeBytes)}
									{/if}
								</span>
								{#if item.mapId}
									<span class="inline-flex items-center gap-0.5 font-semibold text-trs-heading">
										<MapPin class="size-2.5" aria-hidden="true" />
										{item.mapId}
									</span>
								{:else if item.dialogueFileId}
									<span class="font-semibold text-trs-heading">{item.dialogueFileId}</span>
								{:else if item.duplicateGroup}
									<span class="font-semibold text-purple-800">{item.duplicateGroup}</span>
								{/if}
							</div>
						</div>
					</button>
				{/each}
			</div>

			<!-- Bottom Pagination Bar -->
			{@render paginationBar(true)}
		{/if}
	{/if}
</div>

<!-- Rich Detail Inspector Modal -->
{#if inspectedItem}
	{@const modalName = itemName(inspectedItem)}
	{@const modalSummary = itemSummary(inspectedItem)}
	{@const modalIconId = inspectedItem.wpic ?? inspectedItem.iconIndex}
	{@const modalHasUnits = Boolean(inspectedItem.previewUnits && inspectedItem.previewUnits.length > 0)}
	{@const modalHasLines = Boolean(inspectedItem.previewLines && inspectedItem.previewLines.length > 0)}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-xs"
		role="dialog"
		aria-modal="true"
		aria-label={modalName}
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
						<span class="rounded-full border px-2 py-0.5 text-[11px] font-bold {statusBadgeClass(inspectedItem)}">
							{inspectedItem.isEmptyStub ? t('unused.emptyStubBadge') : inspectedItem.status}
						</span>
						<span class="rounded bg-trs-bg px-2 py-0.5 font-mono text-xs text-trs-muted">
							{inspectedItem.category}
						</span>
						<span class="font-mono text-xs text-trs-muted">{inspectedItem.discPath ?? ''}</span>
					</div>
					<h2 class="mt-1 truncate font-display text-lg font-bold text-trs-heading">
						{modalName}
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

			<div class="grid flex-1 grid-cols-1 gap-5 overflow-x-hidden overflow-y-auto overscroll-contain p-5 md:grid-cols-12">
				<!-- Left Visual Stage -->
				<div
					class="flex flex-col justify-center rounded-xl border border-trs-border p-4 md:col-span-6 {inspectedItem.category === 'Maps'
						? 'bg-[#dfd3ae]'
						: 'bg-[#efe4c2]'}"
				>
					{#if inspectedItem.imageRelPath}
						<img
							src={assetUrl(inspectedItem.imageRelPath)}
							alt={modalName}
							class="pixelated mx-auto min-h-32 min-w-32 max-h-96 w-auto object-contain"
						/>
					{:else if inspectedItem.category === 'Items' && modalIconId !== undefined}
						<div class="flex flex-col items-center gap-3 py-8">
							<span
								class="pixelated inline-block rounded-xl border border-[#b8a567] bg-[#faf5e8] p-2 shadow-sm"
								style={spriteIconStyle(modalIconId, 4)}
							></span>
						</div>
					{:else if modalHasUnits && inspectedItem.previewUnits}
						<div class="space-y-2">
							<div class="text-xs font-bold tracking-wider text-trs-heading uppercase">
								{t('unused.unitsInside')} ({inspectedItem.totalUnits ?? inspectedItem.previewUnits.length})
							</div>
							{#each inspectedItem.previewUnits as u, ui (`mu-${ui}-${u.name.en}`)}
								<div class="flex items-start gap-2.5 rounded-lg border border-trs-border bg-[#faf5e8] p-2.5 text-xs">
									{#if u.portraitPath}
										<PortraitBox
											portraitPath={u.portraitPath}
											alt={loc(u.name)}
											size="sm"
											transparentBg={true}
											class="size-10!"
										/>
									{:else}
										<ChibiUnitIcon path={u.mapSpritePath} alt={loc(u.name)} size={36} />
									{/if}
									<div class="min-w-0 flex-1">
										<div class="flex flex-wrap items-center justify-between gap-1">
											<span class="font-bold text-trs-heading">{loc(u.name)}</span>
											{#if u.level}
												<span class="rounded bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] font-bold text-trs-ink">
													Lv {u.level}
												</span>
											{/if}
										</div>
										<div class="text-[11px] font-medium text-trs-muted">{loc(u.className)}</div>
										{#if u.items && u.items.length > 0}
											<div class="mt-1 flex flex-wrap gap-1">
												{#each u.items as gear, gi (`g-${gi}`)}
													<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 text-[10px] text-trs-ink">
														{loc(gear)}
													</span>
												{/each}
											</div>
										{/if}
									</div>
								</div>
							{/each}
						</div>
					{:else if modalHasLines && inspectedItem.previewLines}
						<div class="space-y-2">
							<div class="text-xs font-bold tracking-wider text-trs-heading uppercase">
								{t('unused.dialoguePreview')}
							</div>
							{#each inspectedItem.previewLines as line, li (`ml-${li}`)}
								<blockquote class="rounded-lg border border-trs-border bg-[#faf5e8] px-3 py-2 text-xs leading-relaxed text-trs-ink">
									“{loc(line)}”
								</blockquote>
							{/each}
						</div>
					{:else}
						<div class="flex flex-col items-center gap-3 py-12 text-center text-[#6e440c]">
							<Sparkles class="size-10 text-[#8a5710]" aria-hidden="true" />
							<div class="font-mono text-xs font-semibold text-[#2b1e10]">{inspectedItem.discPath ?? ''}</div>
							<div class="text-xs text-trs-muted">{modalSummary}</div>
						</div>
					{/if}
				</div>

				<!-- Right Metadata & Navigation Stage -->
				<div class="space-y-4 text-xs md:col-span-6">
					<div class="trs-scroll-inset space-y-2 p-3.5">
						<div class="font-bold text-trs-muted uppercase">
							{loc({ en: 'Summary & Details', ja: '概要・詳細', vi: 'Tóm tắt & Chi tiết' })}
						</div>
						<p class="text-sm font-semibold text-trs-heading">{modalSummary}</p>
						{#if inspectedItem.localizedDesc}
							<p class="leading-relaxed text-trs-ink">{loc(inspectedItem.localizedDesc)}</p>
						{/if}
						{#if inspectedItem.hypothesis}
							<div class="text-[11px] font-medium text-trs-muted">{inspectedItem.hypothesis}</div>
						{/if}
					</div>

					<!-- Direct Cross-Links (Maps / Dialogues) -->
					{#if inspectedItem.mapId || inspectedItem.dialogueFileId}
						<div class="flex flex-wrap gap-2">
							{#if inspectedItem.mapId}
								<a
									href="{base}/maps/?id={inspectedItem.mapId}"
									class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#c89a3c] px-3.5 py-2 text-xs font-bold text-[#2b1e10] transition hover:bg-[#d5aa4e]"
								>
									<span>{t('unused.openMap')} ({inspectedItem.mapId})</span>
									<ExternalLink class="size-3.5" aria-hidden="true" />
								</a>
							{/if}
							{#if inspectedItem.dialogueFileId}
								<a
									href="{base}/dialogues/?file={inspectedItem.dialogueFileId}"
									class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#c89a3c] px-3.5 py-2 text-xs font-bold text-[#2b1e10] transition hover:bg-[#d5aa4e]"
								>
									<span>{t('unused.openDialogue')}</span>
									<ExternalLink class="size-3.5" aria-hidden="true" />
								</a>
							{/if}
						</div>
					{/if}

					<!-- Item Stats Grid -->
					{#if inspectedItem.category === 'Items' && inspectedItem.itemStats && !inspectedItem.isEmptyStub}
						{@const st = inspectedItem.itemStats}
						<div class="grid grid-cols-3 gap-2 font-mono">
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.atk')}</div>
								<div class="font-bold text-trs-ink">{st.atk ?? 0}</div>
							</div>
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.hit')}</div>
								<div class="font-bold text-trs-ink">{st.hit ?? 0}</div>
							</div>
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.crit')}</div>
								<div class="font-bold text-trs-ink">{st.crt ?? 0}</div>
							</div>
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.wt')}</div>
								<div class="font-bold text-trs-ink">{st.wt ?? 0}</div>
							</div>
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.uses')}</div>
								<div class="font-bold text-trs-ink">{st.uses ?? 0}</div>
							</div>
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2 text-center">
								<div class="text-[10px] font-bold text-trs-muted">{t('stats.price')}</div>
								<div class="font-bold text-trs-ink">{(st.price ?? 0).toLocaleString()} G</div>
							</div>
						</div>
					{/if}

					<!-- Secondary Preview if image occupied the left stage -->
					{#if inspectedItem.imageRelPath && modalHasUnits && inspectedItem.previewUnits}
						<div class="space-y-1.5 rounded-xl border border-trs-border bg-trs-surface-alt p-3">
							<div class="font-bold text-trs-heading uppercase">
								{t('unused.unitsInside')} ({inspectedItem.previewUnits.length})
							</div>
							<div class="flex flex-wrap gap-1.5">
								{#each inspectedItem.previewUnits as u, ui (`su-${ui}`)}
									<span class="rounded border border-trs-border bg-trs-surface px-2 py-0.5 font-medium text-trs-ink">
										{loc(u.name)} ({loc(u.className)})
									</span>
								{/each}
							</div>
						</div>
					{/if}

					<dl class="grid grid-cols-2 gap-2">
						{#if inspectedItem.id}
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
								<dt class="text-[10px] font-bold text-trs-muted uppercase">Asset ID</dt>
								<dd class="mt-0.5 truncate font-mono font-semibold text-trs-ink">{inspectedItem.id}</dd>
							</div>
						{/if}
						<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
							<dt class="text-[10px] font-bold text-trs-muted uppercase">Dimensions / Size</dt>
							<dd class="mt-0.5 font-mono font-semibold text-trs-ink">
								{inspectedItem.width && inspectedItem.height
									? `${inspectedItem.width}×${inspectedItem.height} • `
									: ''}
								{formatBytes(inspectedItem.sizeBytes)}
							</dd>
						</div>
						{#if inspectedItem.tilesX && inspectedItem.tilesY}
							<div class="rounded-lg border border-trs-border bg-trs-surface-alt p-2.5">
								<dt class="text-[10px] font-bold text-trs-muted uppercase">Map Grid</dt>
								<dd class="mt-0.5 font-mono font-semibold text-trs-ink">
									{inspectedItem.tilesX}×{inspectedItem.tilesY}
								</dd>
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
				</div>
			</div>
		</div>
	</div>
{/if}
