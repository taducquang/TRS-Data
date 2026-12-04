<script module lang="ts">
	export type { DataTableColumn } from '$lib/types';
</script>

<script lang="ts" generics="T extends Record<string, any>">
	import type { Snippet } from 'svelte';
	import { ArrowDown, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, Search, X } from 'lucide-svelte';
	import { t } from '$lib/stores/i18n.svelte';
	import type { DataTableColumn } from '$lib/types';

	interface Props {
		rows: T[];
		columns: DataTableColumn<T>[];
		title?: string;
		subtitle?: string;
		searchPlaceholder?: string;
		searchKeys?: (row: T) => string;
		searchQuery?: string;
		pageSize?: number;
		initialSortKey?: string;
		initialSortDir?: 'asc' | 'desc';
		emptyText?: string;
		onRowClick?: (row: T) => void;
		filters?: Snippet;
		actions?: Snippet;
		cell?: Snippet<[T, DataTableColumn<T>]>;
	}

	let {
		rows,
		columns,
		title = '',
		subtitle = '',
		searchPlaceholder = t('app.search'),
		searchKeys,
		searchQuery = $bindable(''),
		pageSize = 50,
		initialSortKey = '',
		initialSortDir = 'asc',
		emptyText = t('app.noResults'),
		onRowClick,
		filters,
		actions,
		cell
	}: Props = $props();

	let sortKey = $state('');
	let sortDir = $state<'asc' | 'desc'>('asc');
	let currentPage = $state(1);

	$effect.pre(() => {
		if (!sortKey && initialSortKey) {
			sortKey = initialSortKey;
			sortDir = initialSortDir;
		}
	});

	let filteredRows = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		if (!q) return rows;
		return rows.filter((row) => {
			if (searchKeys) {
				return searchKeys(row).toLowerCase().includes(q);
			}
			return columns.some((c) => {
				const val = row[c.key];
				if (val == null) return false;
				if (typeof val === 'object') return JSON.stringify(val).toLowerCase().includes(q);
				return String(val).toLowerCase().includes(q);
			});
		});
	});

	let sortedRows = $derived.by(() => {
		if (!sortKey) return filteredRows;
		const col = columns.find((c) => c.key === sortKey);
		if (!col) return filteredRows;
		const dir = sortDir === 'asc' ? 1 : -1;
		return [...filteredRows].sort((a, b) => {
			const va = col.sortValue ? col.sortValue(a) : a[col.key];
			const vb = col.sortValue ? col.sortValue(b) : b[col.key];
			if (va == null && vb == null) return 0;
			if (va == null) return 1;
			if (vb == null) return -1;
			if (typeof va === 'number' && typeof vb === 'number') {
				return (va - vb) * dir;
			}
			return String(va).localeCompare(String(vb), undefined, { numeric: true }) * dir;
		});
	});

	let totalPages = $derived(pageSize > 0 ? Math.max(1, Math.ceil(sortedRows.length / pageSize)) : 1);

	$effect(() => {
		// Clamp page when filter changes
		void filteredRows.length;
		if (currentPage > totalPages) currentPage = 1;
	});

	let pagedRows = $derived(
		pageSize > 0
			? sortedRows.slice((currentPage - 1) * pageSize, currentPage * pageSize)
			: sortedRows
	);

	function toggleSort(col: DataTableColumn<T>) {
		if (col.sortable === false) return;
		if (sortKey === col.key) {
			sortDir = sortDir === 'asc' ? 'desc' : 'asc';
		} else {
			sortKey = col.key;
			sortDir = 'asc';
		}
		currentPage = 1;
	}

	function alignClass(align?: 'left' | 'right' | 'center'): string {
		if (align === 'right') return 'text-right';
		if (align === 'center') return 'text-center';
		return 'text-left';
	}
</script>

<!-- Adapted from Tailkit a-c-tables-15 -->
<div class="flex flex-col rounded-xl border border-trs-border bg-trs-surface-alt/80 p-2">
	{#if title || subtitle || actions}
		<div
			class="flex flex-col gap-3 px-4 pt-2 pb-4 text-center sm:flex-row sm:items-center sm:justify-between sm:text-left"
		>
			<div>
				{#if title}
					<h3 class="font-display text-base font-bold text-trs-heading">{title}</h3>
				{/if}
				{#if subtitle}
					<p class="text-xs font-medium text-trs-muted">{subtitle}</p>
				{/if}
			</div>
			{#if actions}
				<div class="flex flex-wrap items-center justify-center gap-2 sm:justify-end">
					{@render actions()}
				</div>
			{/if}
		</div>
	{/if}

	<!-- Search & Filters -->
	<div class="mb-2 rounded-lg border border-trs-border/70 bg-trs-surface p-3 shadow-xs sm:p-4">
		<div class="flex flex-col gap-3 lg:flex-row lg:items-center">
			<div class="relative flex-1">
				<div
					class="pointer-events-none absolute inset-y-0 left-0 flex w-10 items-center justify-center text-trs-muted"
				>
					<Search class="size-4" aria-hidden="true" />
				</div>
				<input
					type="text"
					bind:value={searchQuery}
					oninput={() => (currentPage = 1)}
					placeholder={searchPlaceholder}
					class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-2 pr-9 pl-10 text-sm text-trs-ink placeholder:text-trs-muted/75 focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
				/>
				{#if searchQuery}
					<button
						type="button"
						onclick={() => {
							searchQuery = '';
							currentPage = 1;
						}}
						aria-label={t('app.clear')}
						class="absolute inset-y-0 right-0 flex w-9 items-center justify-center text-trs-muted hover:text-trs-ink"
					>
						<X class="size-4" />
					</button>
				{/if}
			</div>

			{#if filters}
				<div class="flex flex-wrap items-center gap-2">
					{@render filters()}
				</div>
			{/if}

			<div class="text-xs font-semibold whitespace-nowrap text-trs-muted">
				{sortedRows.length} {t('app.results')}
			</div>
		</div>
	</div>

	<!-- Table Container -->
	<div class="grow rounded-lg border border-trs-border/70 bg-trs-surface p-3 shadow-xs sm:p-4">
		<div class="min-w-full overflow-x-auto rounded-sm">
			<table class="min-w-full align-middle text-sm">
				<thead>
					<tr>
						{#each columns as col}
							<th
								class="border-b-2 border-trs-border pb-3 pr-3 pl-2 font-semibold whitespace-nowrap text-trs-heading {alignClass(
									col.align
								)} {col.headerClass ?? ''}"
							>
								{#if col.sortable !== false}
									<button
										type="button"
										onclick={() => toggleSort(col)}
										class="inline-flex items-center gap-1 hover:text-trs-gold focus:outline-none"
									>
										<span>{col.label}</span>
										{#if sortKey === col.key}
											{#if sortDir === 'asc'}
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
					{#if pagedRows.length === 0}
						<tr>
							<td colspan={columns.length} class="py-10 text-center text-sm text-trs-muted">
								{emptyText}
							</td>
						</tr>
					{:else}
						{#each pagedRows as row}
							<tr
								class="border-b border-trs-border/60 transition-colors {onRowClick
									? 'cursor-pointer hover:bg-trs-gold-soft/60'
									: 'hover:bg-trs-surface-alt/60'}"
								onclick={() => onRowClick?.(row)}
							>
								{#each columns as col}
									<td
										class="py-2.5 pr-3 pl-2 {alignClass(col.align)} {col.cellClass ?? ''}"
									>
										{#if cell}
											{@render cell(row, col)}
										{:else}
											{row[col.key] ?? '—'}
										{/if}
									</td>
								{/each}
							</tr>
						{/each}
					{/if}
				</tbody>
			</table>
		</div>

		{#if pageSize > 0 && totalPages > 1}
			<div
				class="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-trs-border/70 pt-3 text-xs text-trs-muted"
			>
				<span>
					{t('app.page')} {currentPage} {t('app.of')} {totalPages}
				</span>
				<div class="inline-flex items-center gap-1.5">
					<button
						type="button"
						disabled={currentPage <= 1}
						onclick={() => (currentPage = Math.max(1, currentPage - 1))}
						class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
					>
						<ChevronLeft class="size-3.5" />
						<span>{t('app.prev')}</span>
					</button>
					<button
						type="button"
						disabled={currentPage >= totalPages}
						onclick={() => (currentPage = Math.min(totalPages, currentPage + 1))}
						class="inline-flex items-center gap-1 rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1.5 font-semibold text-trs-ink hover:border-trs-gold disabled:cursor-not-allowed disabled:opacity-40"
					>
						<span>{t('app.next')}</span>
						<ChevronRight class="size-3.5" />
					</button>
				</div>
			</div>
		{/if}
	</div>
</div>
