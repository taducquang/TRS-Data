<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import { ChevronRight, Film, Image as ImageIcon, Smile, Swords, Users } from 'lucide-svelte';
	import BattleAnimPlayer from '$lib/components/BattleAnimPlayer.svelte';
	import MapSpritePlayer from '$lib/components/MapSpritePlayer.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import type {
		AnimationsManifest,
		BattleAnimationManifestItem,
		BattlePalettesData,
		BattleSpriteGroup,
		BattleSpriteMapData,
		Character,
		PortraitAnimEntry
	} from '$lib/types';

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
	let battleSpriteMap = $state<BattleSpriteMapData | null>(null);
	let battlePalettes = $state<BattlePalettesData | null>(null);
	let selectedUpalId = $state(0);

	let activeTab = $state<'battle' | 'units' | 'portraits'>('battle');
	const VALID_TABS = new Set(['battle', 'units', 'portraits']);

	function applyHashFromLocation() {
		const h = readHash();
		if (VALID_TABS.has(h)) {
			activeTab = h as 'battle' | 'units' | 'portraits';
		}
	}

	function selectTab(tab: 'battle' | 'units' | 'portraits') {
		activeTab = tab;
		pushHash(tab);
	}

	onMount(() => {
		applyHashFromLocation();
	});

	// Battle state
	let battleSearch = $state('');
	let battleCategory = $state<'all' | 'class' | 'monster' | 'hero'>('all');
	let selectedGroupId = $state('class-2');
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
				const [animData, charData, smapData, palData] = await Promise.all([
					fetchData<AnimationsManifest>('animations.json'),
					fetchData<Character[]>('characters.json'),
					fetchData<BattleSpriteMapData>('battle_sprites_map.json').catch(() => null),
					fetchData<BattlePalettesData>('battle_palettes.json').catch(() => null)
				]);
				if (cancelled) return;
				manifest = animData;
				characters = charData;
				battleSpriteMap = smapData;
				battlePalettes = palData;
				const defaultGroup =
					animData.battleGroups?.find((g) => g.id === selectedGroupId) ??
					animData.battleGroups?.[0] ??
					null;
				if (defaultGroup) {
					selectedGroupId = defaultGroup.id;
					if (!defaultGroup.variants.includes(selectedBattleId) && defaultGroup.variants.length) {
						selectedBattleId = defaultGroup.variants[0];
					}
				} else if (
					animData.battle.length &&
					!animData.battle.some((b) => b.id === selectedBattleId)
				) {
					selectedBattleId = animData.battle[0].id;
				}
				if (animData.units.length && !animData.units.some((u) => u.id === selectedUnitId)) {
					selectedUnitId = animData.units[0].id;
				}
				const portraitIds = animData.portraitAnims?.length
					? animData.portraitAnims.map((p) => p.id)
					: animData.portraits;
				if (portraitIds.length && !portraitIds.includes(selectedPortraitId)) {
					selectedPortraitId = portraitIds[0];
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

	let battleById = $derived(
		new Map((manifest?.battle ?? []).map((b) => [b.id, b] as [string, BattleAnimationManifestItem]))
	);

	let battleGroupsList = $derived.by<BattleSpriteGroup[]>(() => {
		if (manifest?.battleGroups?.length) return manifest.battleGroups;
		return (manifest?.battle ?? []).map((b) => ({
			id: b.id,
			category: 'class' as const,
			charId: null,
			classId: null,
			name: b.ownerName ?? { en: b.id, ja: b.id, vi: b.id },
			portraitPath: b.preview,
			variants: [b.id]
		}));
	});

	let battleGroupCounts = $derived.by(() => {
		let cls = 0;
		let mon = 0;
		let hero = 0;
		for (const g of battleGroupsList) {
			if (g.category === 'monster') mon += 1;
			else if (g.category === 'hero') hero += 1;
			else cls += 1;
		}
		return { all: battleGroupsList.length, class: cls, monster: mon, hero };
	});

	let filteredBattleGroups = $derived.by(() => {
		const q = battleSearch.trim().toLowerCase();
		return battleGroupsList.filter((g) => {
			if (battleCategory !== 'all' && g.category !== battleCategory) return false;
			if (!q) return true;
			const nameHay = `${g.name.en} ${g.name.ja} ${g.name.vi} ${g.id}`.toLowerCase();
			if (nameHay.includes(q)) return true;
			return g.variants.some((vid) => {
				if (vid.toLowerCase().includes(q)) return true;
				const unit = battleById.get(vid);
				return unit ? unit.scriptNames.some((s) => s.toLowerCase().includes(q)) : false;
			});
		});
	});

	let activeBattleGroup = $derived(
		battleGroupsList.find((g) => g.id === selectedGroupId) ??
			filteredBattleGroups[0] ??
			battleGroupsList[0] ??
			null
	);

	let activeBattleUnit = $derived.by(() => {
		if (activeBattleGroup) {
			const matchInGroup = activeBattleGroup.variants.includes(selectedBattleId)
				? selectedBattleId
				: activeBattleGroup.variants[0];
			if (matchInGroup && battleById.has(matchInGroup)) {
				return battleById.get(matchInGroup) ?? null;
			}
		}
		return battleById.get(selectedBattleId) ?? manifest?.battle[0] ?? null;
	});

	let charsById = $derived(new Map(characters.map((c) => [c.id, c])));

	let activePaletteOptions = $derived.by(() => {
		const opts: Array<{ upalId: number; label: string }> = [{ upalId: 0, label: 'Class Default' }];
		const cid = activeBattleGroup?.classId;
		if (!cid || !battleSpriteMap?.palettes?.[String(cid)]) return opts;
		const seen = new Set<number>([0]);
		for (const p of battleSpriteMap.palettes[String(cid)]) {
			if (seen.has(p.upalId)) continue;
			seen.add(p.upalId);
			const ch = charsById.get(p.charId);
			const cname = ch ? loc(ch.name) : `#${p.charId}`;
			opts.push({ upalId: p.upalId, label: `${cname} (UPAL ${String(p.upalId).padStart(3, '0')})` });
		}
		return opts;
	});

	function selectBattleGroup(group: BattleSpriteGroup) {
		selectedGroupId = group.id;
		selectedUpalId = 0;
		const q = battleSearch.trim().toLowerCase();
		const qMatch = q ? group.variants.find((v) => v.toLowerCase().includes(q)) : undefined;
		selectedBattleId = qMatch ?? group.variants[0] ?? selectedBattleId;
	}

	let filteredUnits = $derived.by(() => {
		const list = manifest?.units ?? [];
		const q = unitSearch.trim().toLowerCase();
		if (!q) return list;
		return list.filter((u) => u.id.toLowerCase().includes(q));
	});

	let activeUnitSprite = $derived(
		manifest?.units.find((u) => u.id === selectedUnitId) ?? manifest?.units[0] ?? null
	);

	let portraitAnimList = $derived.by<PortraitAnimEntry[]>(() => {
		if (manifest?.portraitAnims?.length) return manifest.portraitAnims;
		return (manifest?.portraits ?? []).map((pid) => {
			const owner = charsByPortraitId.get(pid)?.[0];
			return {
				id: pid,
				charId: owner?.id ?? null,
				characterName: owner ? owner.name : { en: pid, ja: pid, vi: pid },
				portraitPath: `assets/sprites/portraits/${pid}/portrait.webp`
			};
		});
	});

	let filteredPortraitAnims = $derived.by(() => {
		const q = portraitSearch.trim().toLowerCase();
		if (!q) return portraitAnimList;
		return portraitAnimList.filter((entry) => {
			if (entry.id.toLowerCase().includes(q)) return true;
			return `${entry.characterName.en} ${entry.characterName.ja} ${entry.characterName.vi}`
				.toLowerCase()
				.includes(q);
		});
	});

	let activePortraitEntry = $derived(
		portraitAnimList.find((p) => p.id === selectedPortraitId) ?? portraitAnimList[0] ?? null
	);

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

<svelte:window onhashchange={applyHashFromLocation} />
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
				onclick={() => selectTab('battle')}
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
				onclick={() => selectTab('units')}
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
				onclick={() => selectTab('portraits')}
				class="inline-flex items-center gap-2 rounded-lg border px-3.5 py-2 font-bold transition-colors {activeTab === 'portraits'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				<Smile class="size-4" />
				<span>
					{t('anim.portraitExpr')} ({manifest?.portraitAnims?.length ?? manifest?.portraits.length ?? 0})
				</span>
			</button>
		</div>

		{#if activeTab === 'battle'}
			<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
				<!-- Left Grouped Battle Sprite Selector -->
				<aside class="xl:col-span-4">
					<div class="trs-card-shell space-y-2">
						<div class="trs-card-inner space-y-2.5 p-3">
							<input
								type="text"
								bind:value={battleSearch}
								placeholder="Search class, monster, BUxxx, or M1_8…"
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							/>
							<div class="flex flex-wrap gap-1 text-xs font-bold">
								<button
									type="button"
									onclick={() => (battleCategory = 'all')}
									class="rounded-md border px-2.5 py-1 transition-colors {battleCategory === 'all'
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
								>
									{t('app.all')} ({battleGroupCounts.all})
								</button>
								<button
									type="button"
									onclick={() => (battleCategory = 'class')}
									class="rounded-md border px-2.5 py-1 transition-colors {battleCategory === 'class'
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
								>
									{t('anim.classes')} ({battleGroupCounts.class})
								</button>
								<button
									type="button"
									onclick={() => (battleCategory = 'monster')}
									class="rounded-md border px-2.5 py-1 transition-colors {battleCategory === 'monster'
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
								>
									{t('anim.monsters')} ({battleGroupCounts.monster})
								</button>
								{#if battleGroupCounts.hero > 0}
									<button
										type="button"
										onclick={() => (battleCategory = 'hero')}
										class="rounded-md border px-2.5 py-1 transition-colors {battleCategory === 'hero'
											? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
											: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
									>
										{t('anim.heroes')} ({battleGroupCounts.hero})
									</button>
								{/if}
							</div>
						</div>

						<div class="trs-card-inner max-h-[540px] divide-y divide-trs-border/60 overflow-x-hidden overflow-y-auto overscroll-contain">
							{#each filteredBattleGroups as group (group.id)}
								{@const active = group.id === activeBattleGroup?.id}
								{@const firstVariant = battleById.get(group.variants[0])}
								{@const thumbSrc = group.portraitPath ?? firstVariant?.preview ?? ''}
								<button
									type="button"
									onclick={() => selectBattleGroup(group)}
									class="flex w-full items-center gap-3 px-3 py-2 text-left text-xs transition-colors {active
										? 'bg-trs-gold-soft font-semibold'
										: 'hover:bg-trs-surface-alt/70'}"
								>
									{#if thumbSrc}
										<img
											src={assetUrl(thumbSrc)}
											alt={loc(group.name)}
											loading="lazy"
											class="pixelated size-12 shrink-0 rounded-md border border-trs-border/70 bg-[#efe4c2] object-contain p-0.5"
										/>
									{/if}
									<div class="min-w-0 flex-1">
										<div class="truncate font-display text-sm font-bold text-trs-heading">
											{loc(group.name)}
										</div>
										<div class="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-trs-muted">
											<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.2 font-semibold capitalize">
												{group.category}
											</span>
											<span class="font-mono">
												{group.variants[0]}{group.variants.length > 1 ? `–${group.variants[group.variants.length - 1]}` : ''}
											</span>
										</div>
									</div>
									<span class="shrink-0 rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 font-mono text-[10px] font-bold text-trs-heading">
										{group.variants.length}
									</span>
								</button>
							{/each}
						</div>
					</div>
				</aside>

				<!-- Right Variant Selector, Background Selector & Battle Canvas -->
				<section class="space-y-4 xl:col-span-8">
					{#if activeBattleGroup}
						<div class="trs-card space-y-2.5 p-3.5 text-xs">
							<div class="flex flex-wrap items-center justify-between gap-2">
								<div class="flex items-center gap-2.5">
									{#if activeBattleGroup.portraitPath}
										<img
											src={assetUrl(activeBattleGroup.portraitPath)}
											alt={loc(activeBattleGroup.name)}
											class="pixelated size-10 shrink-0 rounded-md border border-trs-border bg-[#efe4c2] object-contain p-0.5"
										/>
									{/if}
									<div>
										<div class="font-display text-sm font-bold text-trs-heading">
											{loc(activeBattleGroup.name)}
											{#if activeBattleGroup.classId}
												<span class="ml-1 font-mono text-[11px] font-normal text-trs-muted">
													Class #{activeBattleGroup.classId}
												</span>
											{/if}
										</div>
										<div class="text-[11px] text-trs-muted">
											{t('anim.variants')}: {activeBattleGroup.variants.length}
										</div>
									</div>
								</div>

								<div class="flex flex-wrap items-center gap-2">
									{#if activePaletteOptions.length > 1}
										<select
											bind:value={selectedUpalId}
											aria-label="Character Palette"
											class="rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-3 text-xs font-semibold text-trs-ink focus:border-trs-gold"
										>
											{#each activePaletteOptions as po}
												<option value={po.upalId}>{po.label}</option>
											{/each}
										</select>
									{/if}
									<ImageIcon class="size-4 text-trs-gold" />
									<select
										bind:value={selectedBg}
										aria-label="Battle Background"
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

							<div class="flex flex-wrap gap-1.5 border-t border-trs-border/60 pt-2.5">
								{#each activeBattleGroup.variants as vid}
									{@const variantUnit = battleById.get(vid)}
									{@const isVarActive = vid === activeBattleUnit?.id}
									<button
										type="button"
										onclick={() => (selectedBattleId = vid)}
										class="inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 font-mono text-xs font-bold transition-colors {isVarActive
											? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10] shadow-2xs'
											: 'border-trs-border bg-trs-surface-alt text-trs-ink hover:border-trs-gold'}"
									>
										<span>{vid}</span>
										{#if variantUnit}
											<span class="text-[10px] font-normal opacity-75">
												{variantUnit.frameCount}f
											</span>
										{/if}
									</button>
								{/each}
							</div>
						</div>
					{/if}

					{#if activeBattleUnit}
						<BattleAnimPlayer
							unit={activeBattleUnit}
							battleBg={selectedBg}
							palettes={battlePalettes}
							upalId={selectedUpalId}
						/>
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
						<div class="trs-card-inner max-h-[480px] divide-y divide-trs-border/60 overflow-x-hidden overflow-y-auto overscroll-contain">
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
						<div class="trs-card-inner grid max-h-[540px] grid-cols-3 gap-2 overflow-x-hidden overflow-y-auto overscroll-contain p-2.5 sm:grid-cols-4">
							{#each filteredPortraitAnims as entry (entry.id)}
								{@const active = entry.id === selectedPortraitId}
								<button
									type="button"
									onclick={() => (selectedPortraitId = entry.id)}
									class="flex flex-col items-center gap-1 rounded-lg border p-1.5 text-center transition-colors {active
										? 'border-[#2c2010] bg-trs-gold-soft shadow-2xs'
										: 'border-trs-border/70 bg-trs-surface hover:border-trs-gold/60'}"
								>
									<img
										src={assetUrl(entry.portraitPath)}
										alt={loc(entry.characterName)}
										loading="lazy"
										class="pixelated size-16 rounded-md border border-trs-border/60 bg-[#efe4c2] object-contain p-0.5"
									/>
									<span class="w-full truncate text-[11px] font-bold text-trs-heading">
										{loc(entry.characterName)}
									</span>
									<span class="font-mono text-[10px] text-trs-muted">{entry.id}</span>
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
									{activePortraitEntry ? loc(activePortraitEntry.characterName) : selectedPortraitId}
									<span class="ml-2 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-xs font-semibold text-trs-muted">
										{selectedPortraitId}
									</span>
								</h2>
								<p class="mt-0.5 text-xs text-trs-muted">
									Interactive PS1 expression block compositor (`sheet.webp` + `frames.json`)
								</p>
							</div>
							{#if activePortraitEntry?.charId}
								<a
									href="{base}/characters/?id={activePortraitEntry.charId}"
									class="rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
								>
									Character Sheet →
								</a>
							{:else if (charsByPortraitId.get(selectedPortraitId) ?? [])[0]}
								<a
									href="{base}/characters/?id={(charsByPortraitId.get(selectedPortraitId) ?? [])[0].id}"
									class="rounded-lg border border-trs-border bg-trs-surface px-2.5 py-1 text-xs font-semibold text-trs-heading hover:border-trs-gold"
								>
									Character Sheet →
								</a>
							{/if}
						</div>

						<div class="grid grid-cols-1 gap-4 md:grid-cols-2">
							<div class="flex flex-col items-center justify-center rounded-xl border border-trs-border bg-[#efe4c2] p-4">
								<canvas
									bind:this={portraitCanvas}
									width={128}
									height={128}
									class="pixelated rounded-lg border border-trs-border/70 bg-transparent"
									style="width: 224px; height: 224px;"
								></canvas>

								<div class="mt-3 flex flex-wrap items-center justify-center gap-3 text-xs font-semibold text-trs-ink">
									<label class="inline-flex items-center gap-1.5">
										<input type="checkbox" bind:checked={animateEyes} class="rounded text-[#a47418]" />
										<span>Blink (Eyes)</span>
									</label>
									<label class="inline-flex items-center gap-1.5">
										<input type="checkbox" bind:checked={animateMouth} class="rounded text-[#a47418]" />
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
													? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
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
										class="pixelated w-full rounded-lg border border-trs-border bg-[#efe4c2] p-1"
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
