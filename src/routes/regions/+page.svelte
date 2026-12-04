<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ChevronRight,
		Compass,
		Eye,
		EyeOff,
		Flag,
		Globe,
		Layers,
		MapPin,
		Shield
	} from 'lucide-svelte';
	import DataTable from '$lib/components/DataTable.svelte';
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import type { DataTableColumn, FactionEntry, RegionsData } from '$lib/types';

	interface TeamRecord {
		index: number;
		teamId: number;
		gold: number;
		flags: number;
		udataFileName: string;
	}

	interface TeamsJson {
		recordCount: number;
		teams: TeamRecord[];
	}

	let regionsData = $state<RegionsData | null>(null);
	let teamsData = $state<TeamsJson | null>(null);
	let loading = $state(true);
	let errorMsg = $state('');

	let selectedRegionId = $state('wellt');
	let showRegionOverlay = $state(true);
	let showAllOverlays = $state(false);
	let showPins = $state(true);
	let showCloseupInInspector = $state(false);
	let teamSearch = $state('');

	onMount(async () => {
		try {
			const [reg, tm] = await Promise.all([
				fetchData<RegionsData>('regions.json'),
				fetchData<TeamsJson>('teams.json')
			]);
			regionsData = reg;
			teamsData = tm;
			if (reg.regions.length > 0) {
				selectedRegionId = reg.regions[0].id;
			}
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let factionMap = $derived(
		new Map<string, FactionEntry>((regionsData?.factions ?? []).map((f) => [f.id, f]))
	);

	let selectedRegion = $derived(
		regionsData?.regions.find((r) => r.id === selectedRegionId) ?? regionsData?.regions[0] ?? null
	);

	function overlayMaskPath(overlayPath: string): string {
		return overlayPath.replace(/\.webp$/i, 'R.webp');
	}

	function resolveFaction(factionId: string): FactionEntry | null {
		return factionMap.get(factionId) ?? null;
	}

	let teamColumns = $derived<DataTableColumn<TeamRecord>[]>([
		{ key: 'index', label: '#', sortValue: (r) => r.index },
		{ key: 'teamId', label: 'Team / Ch ID', sortValue: (r) => r.teamId },
		{ key: 'udataFileName', label: 'UDATA File', sortValue: (r) => r.udataFileName },
		{ key: 'gold', label: 'Gold', align: 'right', sortValue: (r) => r.gold },
		{ key: 'flags', label: 'Flags', align: 'right', sortValue: (r) => r.flags }
	]);
</script>

<svelte:head>
	<title>{t('nav.regions')} — {t('app.title')}</title>
</svelte:head>

<div class="space-y-8">
	<!-- Page Heading -->
	<div class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between">
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.regions')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{loc({
					en: 'Lieberia World Map, Regions & Factions',
					ja: 'リーベリア大陸・地域と勢力図鑑',
					vi: 'Bản đồ Lieberia, Vùng đất & Phe phái'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'Interactive PS1 continent map with toggleable GM*.webp region overlays, clickable campaign realm pins, and ROM TEAMDT.DAT faction registry.',
					ja: 'リーベリア大陸全図にGM*.webp地域オーバーレイと各王国・勢力解説、ROMのTEAMDT.DAT（78部隊）を収録。',
					vi: 'Bản đồ lục địa Lieberia với lớp phủ vùng GM*.webp bật/tắt được, điểm mốc chiến dịch và bảng 78 đội quân TEAMDT.DAT.'
				})}
			</p>
		</div>

		<!-- Map Layer Controls -->
		<div class="flex flex-wrap items-center gap-2">
			<button
				type="button"
				onclick={() => (showRegionOverlay = !showRegionOverlay)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showRegionOverlay
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				<Layers class="size-3.5" aria-hidden="true" />
				<span>
					{loc({
						en: 'Active Region Overlay',
						ja: '選択地域ハイライト',
						vi: 'Lớp phủ vùng đang chọn'
					})}
				</span>
			</button>
			<button
				type="button"
				onclick={() => (showAllOverlays = !showAllOverlays)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showAllOverlays
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				<Globe class="size-3.5" aria-hidden="true" />
				<span>
					{loc({ en: 'All GM* Overlays', ja: '全地域オーバーレイ', vi: 'Tất cả lớp GM*' })}
				</span>
			</button>
			<button
				type="button"
				onclick={() => (showPins = !showPins)}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition {showPins
					? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
					: 'border-trs-border bg-trs-surface text-trs-muted'}"
			>
				{#if showPins}
					<Eye class="size-3.5" aria-hidden="true" />
				{:else}
					<EyeOff class="size-3.5" aria-hidden="true" />
				{/if}
				<span>{loc({ en: 'Region Pins', ja: '地域ピン', vi: 'Đánh dấu vùng' })}</span>
			</button>
		</div>
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if regionsData}
		<!-- Interactive World Map + Selected Region Inspector -->
		<section class="grid grid-cols-1 gap-6 xl:grid-cols-12">
			<!-- World Map Canvas -->
			<div class="trs-scroll-frame overflow-hidden xl:col-span-8">
				<div class="flex items-center justify-between border-b border-trs-border bg-trs-surface-alt px-4 py-3">
					<div class="flex items-center gap-2">
						<Compass class="size-4 text-trs-gold-strong" aria-hidden="true" />
						<span class="font-display text-sm font-bold text-trs-heading">
							world_map.webp (960×720)
						</span>
					</div>
					{#if selectedRegion}
						<span class="rounded-full bg-trs-gold-soft px-2.5 py-0.5 font-mono text-[11px] font-semibold text-trs-heading">
							{selectedRegion.overlay.split('/').pop()}
						</span>
					{/if}
				</div>

				<div class="relative aspect-4/3 w-full overflow-hidden bg-[#dfd3ae]">
					<img
						src={assetUrl('world/world_map.webp')}
						alt="Continent of Lieberia"
						class="pixelated h-full w-full object-contain"
					/>

					{#if showAllOverlays}
						{#each regionsData.regions as reg (reg.id)}
							<img
								src={assetUrl(overlayMaskPath(reg.overlay))}
								alt=""
								aria-hidden="true"
								class="pixelated pointer-events-none absolute inset-0 h-full w-full object-contain opacity-65"
							/>
						{/each}
					{:else if showRegionOverlay && selectedRegion}
						<img
							src={assetUrl(overlayMaskPath(selectedRegion.overlay))}
							alt=""
							aria-hidden="true"
							class="pixelated pointer-events-none absolute inset-0 h-full w-full object-contain opacity-85 transition-opacity"
						/>
					{/if}

					{#if showPins}
						{#each regionsData.regions as reg (reg.id)}
							{@const isActive = reg.id === selectedRegion?.id}
							<button
								type="button"
								onclick={() => (selectedRegionId = reg.id)}
								style="left: {reg.x}%; top: {reg.y}%;"
								class="group absolute -translate-x-1/2 -translate-y-1/2 focus:outline-none"
								aria-label={loc(reg.name)}
							>
								<span
									class="flex items-center gap-1 rounded-full border px-2 py-0.5 text-[11px] font-bold shadow-md transition {isActive
										? 'scale-110 border-[#2c2010] bg-[#c89a3c] text-[#2b1e10] ring-4 ring-[#c89a3c]/40'
										: 'border-[#8f7a3e] bg-[#faf5e8]/95 text-[#2b1e10] hover:scale-105 hover:border-[#6e440c] hover:bg-[#eee4c4]'}"
								>
									<MapPin class="size-3 shrink-0" aria-hidden="true" />
									<span class="whitespace-nowrap">{loc(reg.name)}</span>
								</span>
							</button>
						{/each}
					{/if}
				</div>
			</div>

			<!-- Selected Region Detail & Quick Region List -->
			<div class="space-y-4 xl:col-span-4">
				{#if selectedRegion}
					{@const fac = resolveFaction(selectedRegion.factionId)}
					<div class="trs-scroll-frame overflow-hidden">
						<div class="border-b border-trs-border bg-trs-surface-alt p-4">
							<div class="flex items-center justify-between gap-2">
								<span class="rounded-full bg-trs-gold-soft px-2.5 py-0.5 font-mono text-[11px] font-bold text-trs-heading">
									{selectedRegion.chapters}
								</span>
								<button
									type="button"
									onclick={() => (showCloseupInInspector = !showCloseupInInspector)}
									class="rounded border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink hover:border-trs-gold"
								>
									{showCloseupInInspector
										? loc({ en: 'Hide GM* Map', ja: '地域図を隠す', vi: 'Ẩn ảnh vùng' })
										: loc({ en: 'Show GM* Map', ja: '地域図を表示', vi: 'Xem ảnh vùng' })}
								</button>
							</div>
							<h2 class="mt-2 font-display text-xl font-bold text-trs-heading">
								{loc(selectedRegion.name)}
							</h2>
						</div>

						{#if showCloseupInInspector}
							<div class="border-b border-trs-border bg-[#dfd3ae] p-2">
								<img
									src={assetUrl(selectedRegion.overlay)}
									alt={loc(selectedRegion.name)}
									class="pixelated aspect-4/3 w-full rounded object-contain"
								/>
							</div>
						{/if}

						<div class="space-y-3 p-4">
							<p class="text-sm leading-relaxed text-trs-ink">{loc(selectedRegion.summary)}</p>

							{#if fac}
								<div class="trs-scroll-inset p-3">
									<div class="flex items-center gap-2">
										<span
											class="size-3 rounded-full"
											style="background-color: {fac.color}"
										></span>
										<span class="text-xs font-bold text-trs-heading">{loc(fac.name)}</span>
									</div>
									<div class="mt-1 text-xs text-trs-muted">
										{loc({ en: 'Leader:', ja: '指導者:', vi: 'Thủ lĩnh:' })} {fac.leader}
									</div>
								</div>
							{/if}
						</div>
					</div>
				{/if}

				<!-- Region Selector List -->
				<div class="trs-card p-3">
					<h3 class="mb-2 px-1 font-display text-xs font-bold tracking-wider text-trs-muted uppercase">
						{loc({ en: '9 Regions of Lieberia', ja: 'リーベリア9地域', vi: '9 Vùng đất Lieberia' })}
					</h3>
					<div class="grid grid-cols-1 gap-1.5 sm:grid-cols-2 xl:grid-cols-1">
						{#each regionsData.regions as reg (reg.id)}
							<button
								type="button"
								onclick={() => (selectedRegionId = reg.id)}
								class="flex items-center justify-between gap-2 rounded-lg border px-3 py-2 text-left text-xs transition {selectedRegion?.id ===
								reg.id
									? 'border-trs-gold bg-trs-gold-soft font-bold text-trs-heading'
									: 'border-trs-border/70 bg-trs-surface hover:border-trs-gold/60'}"
							>
								<span class="truncate">{loc(reg.name)}</span>
								<span class="shrink-0 font-mono text-[10px] text-trs-muted">{reg.chapters}</span>
							</button>
						{/each}
					</div>
				</div>
			</div>
		</section>

		<!-- Kingdoms & Factions Directory -->
		<section class="space-y-4">
			<div class="flex items-center gap-2">
				<Flag class="size-5 text-trs-gold-strong" aria-hidden="true" />
				<h2 class="font-display text-xl font-bold text-trs-heading">
					{loc({
						en: 'Kingdoms & Military Factions',
						ja: '主要王国・軍事勢力',
						vi: 'Các Vương quốc & Phe phái Quân sự'
					})}
				</h2>
			</div>

			<div class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
				{#each regionsData.factions as fac (fac.id)}
					<article class="trs-card overflow-hidden">
						<div class="h-1.5 w-full" style="background-color: {fac.color}"></div>
						<div class="space-y-2.5 p-5">
							<div class="flex items-start justify-between gap-2">
								<h3 class="font-display text-lg font-bold text-trs-heading">
									{loc(fac.name)}
								</h3>
								<span class="inline-flex items-center gap-1 rounded-full border border-trs-border bg-trs-surface-alt px-2.5 py-0.5 text-[11px] font-semibold text-trs-ink">
									<Shield class="size-3 text-trs-gold-strong" aria-hidden="true" />
									{fac.leader}
								</span>
							</div>
							<p class="text-sm leading-relaxed text-trs-muted">{loc(fac.summary)}</p>
							<div class="flex flex-wrap gap-1.5 pt-1">
								{#each regionsData.regions.filter((r) => r.factionId === fac.id) as linkedReg}
									<button
										type="button"
										onclick={() => {
											selectedRegionId = linkedReg.id;
											window.scrollTo({ top: 0, behavior: 'smooth' });
										}}
										class="rounded-md border border-trs-border bg-trs-surface-alt px-2 py-0.5 text-[11px] font-semibold text-trs-heading hover:border-trs-gold"
									>
										{loc(linkedReg.name)}
									</button>
								{/each}
							</div>
						</div>
					</article>
				{/each}
			</div>
		</section>

		<!-- ROM Team Registry (teams.json) -->
		{#if teamsData}
			<section class="space-y-3">
				<DataTable
					title={loc({
						en: `ROM Team Table (TEAMDT.DAT — ${teamsData.recordCount} entries)`,
						ja: `ROM部隊テーブル (TEAMDT.DAT — ${teamsData.recordCount}件)`,
						vi: `Bảng Đội quân ROM (TEAMDT.DAT — ${teamsData.recordCount} mục)`
					})}
					subtitle={loc({
						en: 'Authoritative SLPS_031.77 / TEAMDT.DAT chapter team IDs, starting gold, flags, and UDATA bindings.',
						ja: 'SLPS_031.77 / TEAMDT.DAT の部隊ID・初期資金・フラグ・UDATAファイル対応表。',
						vi: 'Bảng ánh xạ mã đội, ngân sách khởi đầu, cờ trạng thái và tệp UDATA từ TEAMDT.DAT.'
					})}
					rows={teamsData.teams}
					columns={teamColumns}
					bind:searchQuery={teamSearch}
					pageSize={20}
				>
					{#snippet cell(row, col)}
						{#if col.key === 'index'}
							<span class="font-mono text-xs text-trs-muted">#{row.index}</span>
						{:else if col.key === 'teamId'}
							<span class="rounded bg-trs-gold-soft px-2 py-0.5 font-mono text-xs font-bold text-trs-heading">
								{row.teamId}
							</span>
						{:else if col.key === 'udataFileName'}
							<span class="font-mono text-xs font-semibold text-trs-ink">{row.udataFileName}</span>
						{:else if col.key === 'gold'}
							<span class="font-mono text-xs text-trs-ink">{row.gold.toLocaleString()} G</span>
						{:else if col.key === 'flags'}
							<span class="font-mono text-xs text-trs-muted">0x{row.flags.toString(16).toUpperCase()}</span>
						{/if}
					{/snippet}
				</DataTable>
			</section>
		{/if}
	{/if}
</div>
