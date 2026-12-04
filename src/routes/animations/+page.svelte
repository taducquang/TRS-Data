<script lang="ts">
	import { base } from '$app/paths';
	import { ChevronRight, Film, Image as ImageIcon, Smile, Swords, Users } from 'lucide-svelte';
	import BattleAnimPlayer from '$lib/components/BattleAnimPlayer.svelte';
	import MapSpritePlayer from '$lib/components/MapSpritePlayer.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import type { AnimationsManifest, Character } from '$lib/types';

	interface PortraitExprFrame {
		u: number;
		v: number;
		w: number;
		h: number;
		durationTicks: number;
	}

	interface PortraitBlock {
		index: number;
		eyeDestX: number;
		eyeDestY: number;
		mouthDestX: number;
		mouthDestY: number;
		eyeFrames: PortraitExprFrame[];
		mouthFrames: PortraitExprFrame[];
		extra?: {
			enabled: boolean;
			destX: number;
			destY: number;
			u: number;
			v: number;
			w: number;
			h: number;
		};
	}

	interface PortraitFramesJson {
		id: string;
		portraitWidth: number;
		portraitHeight: number;
		blocks: PortraitBlock[];
	}

	let loading = $state(true);
	let error = $state('');
	let manifest = $state<AnimationsManifest | null>(null);
	let characters = $state<Character[]>([]);

	let activeTab = $state<'battle' | 'units' | 'portraits'>('battle');

	// Battle state
	let battleSearch = $state('');
	let selectedBattleId = $state('BU002');
	let selectedBg = $state('BG01');

	// Unit sprite state
	let unitSearch = $state('');
	let selectedUnitId = $state('U001');

	// Portrait expression state
	let portraitSearch = $state('');
	let selectedPortraitId = $state('EF000');
	let portraitFrames = $state<PortraitFramesJson | null>(null);
	let portraitSheetImg = $state<HTMLImageElement | null>(null);
	let portraitCanvas = $state<HTMLCanvasElement | null>(null);
	let selectedBlockIdx = $state(0);
	let animateEyes = $state(true);
	let animateMouth = $state(true);
	let eyeTick = $state(0);
	let mouthTick = $state(0);

	$effect(() => {
		let cancelled = false;
		(async () => {
			try {
				const [animData, charData] = await Promise.all([
					fetchData<AnimationsManifest>('animations.json'),
					fetchData<Character[]>('characters.json')
				]);
				if (cancelled) return;
				manifest = animData;
				characters = charData;
				if (animData.battle.length && !animData.battle.some((b) => b.id === selectedBattleId)) {
					selectedBattleId = animData.battle[0].id;
				}
				if (animData.units.length && !animData.units.some((u) => u.id === selectedUnitId)) {
					selectedUnitId = animData.units[0].id;
				}
				if (animData.portraits.length && !animData.portraits.includes(selectedPortraitId)) {
					selectedPortraitId = animData.portraits[0];
				}
			} catch (e) {
				if (!cancelled) error = e instanceof Error ? e.message : t('app.error');
			} finally {
				if (!cancelled) loading = false;
			}
		})();
		return () => {
			cancelled = true;
		};
	});

	let charsByPortraitId = $derived.by(() => {
		const map = new Map<string, Character[]>();
		for (const c of characters) {
			if (!c.portraitId) continue;
			const list = map.get(c.portraitId) ?? [];
			list.push(c);
			map.set(c.portraitId, list);
		}
		return map;
	});

	let filteredBattle = $derived.by(() => {
		const list = manifest?.battle ?? [];
		const q = battleSearch.trim().toLowerCase();
		if (!q) return list;
		return list.filter(
			(b) =>
				b.id.toLowerCase().includes(q) ||
				b.scriptNames.some((s) => s.toLowerCase().includes(q))
		);
	});

	let activeBattleUnit = $derived(
		manifest?.battle.find((b) => b.id === selectedBattleId) ?? manifest?.battle[0] ?? null
	);

	let filteredUnits = $derived.by(() => {
		const list = manifest?.units ?? [];
		const q = unitSearch.trim().toLowerCase();
		if (!q) return list;
		return list.filter((u) => u.id.toLowerCase().includes(q));
	});

	let activeUnitSprite = $derived(
		manifest?.units.find((u) => u.id === selectedUnitId) ?? manifest?.units[0] ?? null
	);

	let filteredPortraits = $derived.by(() => {
		const list = manifest?.portraits ?? [];
		const q = portraitSearch.trim().toLowerCase();
		if (!q) return list;
		return list.filter((pid) => {
			if (pid.toLowerCase().includes(q)) return true;
			const owners = charsByPortraitId.get(pid) ?? [];
			return owners.some((c) =>
				`${c.name.en} ${c.name.ja} ${c.name.vi}`.toLowerCase().includes(q)
			);
		});
	});

	// Load EFxxx frames.json & sheet.webp when portrait tab is active & selectedPortraitId changes
	$effect(() => {
		if (activeTab !== 'portraits') return;
		const pid = selectedPortraitId;
		if (!pid) return;
		let cancelled = false;
		portraitFrames = null;
		portraitSheetImg = null;
		selectedBlockIdx = 0;
		eyeTick = 0;
		mouthTick = 0;

		const img = new Image();
		img.onload = () => {
			if (!cancelled) portraitSheetImg = img;
		};
		img.src = assetUrl(`assets/sprites/portraits/${pid}/sheet.webp`);

		fetch(assetUrl(`assets/sprites/portraits/${pid}/frames.json`))
			.then((r) => (r.ok ? (r.json() as Promise<PortraitFramesJson>) : null))
			.then((d) => {
				if (!cancelled && d) portraitFrames = d;
			})
			.catch(() => {
				// Fallback to portrait.webp if frames.json missing
			});

		return () => {
			cancelled = true;
		};
	});

	// Blink & talk loop for EFxxx canvas
	$effect(() => {
		if (activeTab !== 'portraits' || (!animateEyes && !animateMouth)) return;
		const timer = setInterval(() => {
			if (animateEyes) eyeTick += 1;
			if (animateMouth) mouthTick += 1;
		}, 160);
		return () => clearInterval(timer);
	});

	$effect(() => {
		const canvas = portraitCanvas;
		const img = portraitSheetImg;
		const frames = portraitFrames;
		const bIdx = selectedBlockIdx;
		const eT = eyeTick;
		const mT = mouthTick;
		const doEyes = animateEyes;
		const doMouth = animateMouth;

		if (!canvas || !img) return;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;
		ctx.imageSmoothingEnabled = false;
		ctx.clearRect(0, 0, canvas.width, canvas.height);

		// Base portrait (0,0,128,128)
		ctx.drawImage(img, 0, 0, 128, 128, 0, 0, 128, 128);

		const block = frames?.blocks?.[bIdx];
		if (!block) return;

		if (block.extra?.enabled && block.extra.w > 0 && block.extra.h > 0) {
			ctx.drawImage(
				img,
				block.extra.u,
				block.extra.v,
				block.extra.w,
				block.extra.h,
				block.extra.destX,
				block.extra.destY,
				block.extra.w,
				block.extra.h
			);
		}

		const validEyes = block.eyeFrames.filter((f) => f.w > 0 && f.h > 0);
		if (doEyes && validEyes.length > 0) {
			const ef = validEyes[eT % validEyes.length];
			ctx.drawImage(img, ef.u, ef.v, ef.w, ef.h, block.eyeDestX, block.eyeDestY, ef.w, ef.h);
		}

		const validMouths = block.mouthFrames.filter((f) => f.w > 0 && f.h > 0);
		if (doMouth && validMouths.length > 0) {
			const mf = validMouths[mT % validMouths.length];
			ctx.drawImage(img, mf.u, mf.v, mf.w, mf.h, block.mouthDestX, block.mouthDestY, mf.w, mf.h);
		}
	});
</script>

<svelte:head>
	<title>{t('nav.animations')} | {t('app.title')}</title>
</svelte:head>

<div class="space-y-6" data-lang={i18n.lang}>
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-3 border-b-2 border-trs-border pb-4 sm:flex-row sm:items-center sm:justify-between"
	>
		<div class="space-y-1">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1">
					<li><a href="{base}/" class="text-trs-heading hover:underline">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5 opacity-60" /></li>
					<li class="font-semibold text-trs-ink">{t('nav.animations')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.animations')}
			</h1>
			<p class="text-xs text-trs-muted">
				Verified PS1 sprite theater: {manifest?.battle.length ?? 530} battle animations (≥90 frames), {manifest?.units.length ?? 175} map units, and {manifest?.portraits.length ?? 356} animated expression portraits.
			</p>
		</div>
	</div>

	{#if error}
		<div class="rounded-xl border border-[#9e2a2b]/40 bg-[#fdf2f0] p-4 text-sm text-[#9e2a2b]">
			{error}
		</div>
	{/if}

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else}
		<!-- Warm Olive-Gold Tabs -->
		<div class="flex flex-wrap items-center gap-1.5 border-b border-trs-border pb-2 text-sm">
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'battle'}
				onclick={() => (activeTab = 'battle')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'battle'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Swords class="size-4" />
				<span>Battle Sprites ({manifest?.battle.length ?? 0})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'units'}
				onclick={() => (activeTab = 'units')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'units'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Users class="size-4" />
				<span>Map Units ({manifest?.units.length ?? 0})</span>
			</button>
			<button
				type="button"
				role="tab"
				aria-selected={activeTab === 'portraits'}
				onclick={() => (activeTab = 'portraits')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'portraits'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Smile class="size-4" />
				<span>Portrait Expressions ({manifest?.portraits.length ?? 0})</span>
			</button>
		</div>

		{#if activeTab === 'battle'}
			<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
				<!-- Left BUxxx Selector -->
				<aside class="xl:col-span-4">
					<div class="trs-card-shell space-y-2">
						<div class="trs-card-inner p-3">
							<input
								type="text"
								bind:value={battleSearch}
								placeholder="Search BUxxx or script (M1_8)…"
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							/>
						</div>
						<div class="trs-card-inner grid max-h-[540px] grid-cols-2 gap-2 overflow-y-auto p-2.5 sm:grid-cols-3 xl:grid-cols-2">
							{#each filteredBattle as item}
								{@const active = item.id === activeBattleUnit?.id}
								<button
									type="button"
									onclick={() => (selectedBattleId = item.id)}
									class="flex flex-col items-center gap-1.5 rounded-lg border p-2 text-center transition-colors {active
										? 'border-trs-gold bg-trs-gold-soft'
										: 'border-trs-border/70 bg-trs-surface hover:border-trs-gold/60'}"
								>
									<img
										src={assetUrl(item.preview)}
										alt={item.id}
										loading="lazy"
										class="pixelated h-16 w-16 rounded bg-[#0e131e] object-contain"
									/>
									<div class="w-full">
										<div class="font-mono text-xs font-bold text-trs-heading">{item.id}</div>
										<div class="text-[10px] text-trs-muted">{item.frameCount}f</div>
									</div>
								</button>
							{/each}
						</div>
					</div>
				</aside>

				<!-- Right Battle Canvas & Background Selector -->
				<section class="space-y-4 xl:col-span-8">
					<div class="trs-card flex flex-wrap items-center justify-between gap-3 p-3 text-xs">
						<div class="flex items-center gap-2">
							<ImageIcon class="size-4 text-trs-gold" />
							<span class="font-semibold text-trs-heading">Battle Background (`battle_bg/`)</span>
						</div>
						<div class="flex items-center gap-2">
							<select
								bind:value={selectedBg}
								class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-3 font-mono text-xs text-trs-ink focus:border-trs-gold"
							>
								<option value="">None (Dark Arena Grid)</option>
								{#each manifest?.battleBackgrounds ?? [] as bg}
									<option value={bg}>{bg}</option>
								{/each}
							</select>
							{#if selectedBg}
								<button
									type="button"
									onclick={() => (selectedBg = '')}
									class="rounded-md border border-trs-border px-2 py-1 text-xs text-trs-muted hover:text-trs-ink"
								>
									{t('app.clear')}
								</button>
							{/if}
						</div>
					</div>

					{#if activeBattleUnit}
						<BattleAnimPlayer unit={activeBattleUnit} battleBg={selectedBg} />
					{/if}
				</section>
			</div>
		{:else if activeTab === 'units'}
			<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
				<aside class="xl:col-span-4">
					<div class="trs-card-shell space-y-2">
						<div class="trs-card-inner p-3">
							<input
								type="text"
								bind:value={unitSearch}
								placeholder="Search Uxxx…"
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold"
							/>
						</div>
						<div class="trs-card-inner max-h-[480px] divide-y divide-trs-border/60 overflow-y-auto">
							{#each filteredUnits as u}
								{@const active = u.id === activeUnitSprite?.id}
								<button
									type="button"
									onclick={() => (selectedUnitId = u.id)}
									class="flex w-full items-center justify-between px-3 py-2 text-left text-xs {active
										? 'bg-trs-gold-soft font-bold text-trs-heading'
										: 'hover:bg-trs-surface-alt/60 text-trs-ink'}"
								>
									<span class="font-mono">{u.id}</span>
									<span class="text-[11px] text-trs-muted">{u.animations.length} clips</span>
								</button>
							{/each}
						</div>
					</div>
				</aside>

				<section class="xl:col-span-8">
					{#if activeUnitSprite}
						<MapSpritePlayer unit={activeUnitSprite} />
					{/if}
				</section>
			</div>
		{:else}
			<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
				<!-- Portrait Grid -->
				<aside class="xl:col-span-5">
					<div class="trs-card-shell space-y-2">
						<div class="trs-card-inner p-3">
							<input
								type="text"
								bind:value={portraitSearch}
								placeholder="Search EFxxx or character name…"
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold"
							/>
						</div>
						<div class="trs-card-inner grid max-h-[540px] grid-cols-3 gap-2 overflow-y-auto p-2.5 sm:grid-cols-4">
							{#each filteredPortraits as pid}
								{@const owners = charsByPortraitId.get(pid) ?? []}
								{@const active = pid === selectedPortraitId}
								<button
									type="button"
									onclick={() => (selectedPortraitId = pid)}
									class="flex flex-col items-center gap-1 rounded-lg border p-1.5 text-center transition-colors {active
										? 'border-trs-gold bg-trs-gold-soft'
										: 'border-trs-border/70 bg-trs-surface hover:border-trs-gold/60'}"
								>
									<img
										src={assetUrl(`assets/sprites/portraits/${pid}/portrait.webp`)}
										alt={pid}
										loading="lazy"
										class="pixelated size-16 rounded bg-[#10141f] object-cover object-top"
									/>
									<span class="font-mono text-[10px] font-bold text-trs-heading">{pid}</span>
									{#if owners[0]}
										<span class="w-full truncate text-[10px] text-trs-muted">
											{loc(owners[0].name)}
										</span>
									{/if}
								</button>
							{/each}
						</div>
					</div>
				</aside>

				<!-- Portrait Expression Composer -->
				<section class="space-y-4 xl:col-span-7">
					<div class="trs-scroll-frame p-4">
						<div class="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-3">
							<div>
								<h2 class="font-display text-lg font-bold text-trs-heading">
									{selectedPortraitId}
									{#if (charsByPortraitId.get(selectedPortraitId) ?? []).length > 0}
										<span class="ml-2 text-sm font-semibold text-trs-ink">
											— {(charsByPortraitId.get(selectedPortraitId) ?? []).map((c) => loc(c.name)).join(', ')}
										</span>
									{/if}
								</h2>
								<p class="text-xs text-trs-muted">
									Interactive PS1 expression block compositor (`sheet.webp` + `frames.json`)
								</p>
							</div>
							{#if (charsByPortraitId.get(selectedPortraitId) ?? [])[0]}
								<a
									href="{base}/characters/?id={(charsByPortraitId.get(selectedPortraitId) ?? [])[0].id}"
									class="rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
								>
									Character Sheet →
								</a>
							{/if}
						</div>

						<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
							<div class="flex flex-col items-center justify-center rounded-xl bg-[#0e131e] p-4">
								<canvas
									bind:this={portraitCanvas}
									width={128}
									height={128}
									class="pixelated rounded-lg border-2 border-trs-gold/60"
									style="width: 224px; height: 224px;"
								></canvas>

								<div class="mt-3 flex flex-wrap items-center justify-center gap-2 text-xs text-slate-200">
									<label class="inline-flex items-center gap-1.5">
										<input type="checkbox" bind:checked={animateEyes} class="rounded text-amber-500" />
										<span>Blink (Eyes)</span>
									</label>
									<label class="inline-flex items-center gap-1.5">
										<input type="checkbox" bind:checked={animateMouth} class="rounded text-amber-500" />
										<span>Talk (Mouth)</span>
									</label>
								</div>
							</div>

							<div class="space-y-3">
								<div>
									<p class="mb-1.5 text-xs font-semibold text-trs-heading">
										Expression Block ({portraitFrames?.blocks?.length ?? 0})
									</p>
									<div class="flex flex-wrap gap-1.5">
										{#each portraitFrames?.blocks ?? [] as blk}
											<button
												type="button"
												onclick={() => (selectedBlockIdx = blk.index)}
												class="rounded-lg border px-2.5 py-1 font-mono text-xs font-semibold {selectedBlockIdx === blk.index
													? 'border-trs-gold bg-trs-gold text-slate-950'
													: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
											>
												Block {blk.index}
											</button>
										{/each}
									</div>
								</div>

								<div>
									<p class="mb-1.5 flex items-center gap-1 text-xs font-semibold text-trs-heading">
										<Film class="size-3.5 text-trs-gold" />
										<span>Raw Expression Atlas (`sheet.webp`)</span>
									</p>
									<img
										src={assetUrl(`assets/sprites/portraits/${selectedPortraitId}/sheet.webp`)}
										alt="{selectedPortraitId} sheet"
										class="pixelated w-full rounded-lg border border-trs-border bg-[#0e131e]"
									/>
								</div>
							</div>
						</div>
					</div>
				</section>
			</div>
		{/if}
	{/if}
</div>
