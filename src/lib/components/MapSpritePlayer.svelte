<script lang="ts">
	import { Pause, Play, RotateCcw } from 'lucide-svelte';
	import { assetUrl } from '$lib/utils/assets';
	import type { UnitSpriteManifestItem } from '$lib/types';

	interface UnitStep {
		FrameIndex: number;
		OffsetX: number;
		OffsetY: number;
		DurationTicks: number;
	}

	interface UnitAnimJson {
		animation: string;
		frameWidth: number;
		frameHeight: number;
		cols: number;
		rows: number;
		steps: UnitStep[];
	}

	interface Props {
		unit: UnitSpriteManifestItem;
	}

	let { unit }: Props = $props();

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	let animData = $state<UnitAnimJson | null>(null);
	let sheetImg = $state<HTMLImageElement | null>(null);
	let loadError = $state('');

	let activeAnim = $state('s_d');
	let playing = $state(true);
	let zoom = $state(4);
	let speed = $state(1);
	let stepIdx = $state(0);

	const ACTION_LABELS: Record<string, string> = {
		s: 'Stand',
		m: 'Move',
		a: 'Attack',
		b: 'Ranged',
		d: 'Hurt',
		v: 'Evade'
	};

	const DIRS = [
		{ id: 'u_l', label: '↖' },
		{ id: 'u', label: '↑' },
		{ id: 'u_r', label: '↗' },
		{ id: 'l', label: '←' },
		{ id: 'center', label: '•' },
		{ id: 'r', label: '→' },
		{ id: 'd_l', label: '↙' },
		{ id: 'd', label: '↓' },
		{ id: 'd_r', label: '↘' }
	];

	let availableActions = $derived.by(() => {
		const prefixes = new Set<string>();
		for (const a of unit.animations) {
			const idx = a.indexOf('_');
			if (idx > 0) prefixes.add(a.slice(0, idx));
		}
		return ['s', 'm', 'a', 'b', 'v', 'd'].filter((p) => prefixes.has(p));
	});

	let currentAction = $derived(activeAnim.split('_')[0] ?? 's');
	let currentDir = $derived(activeAnim.includes('_') ? activeAnim.slice(activeAnim.indexOf('_') + 1) : 'd');

	// Ensure activeAnim exists in unit.animations when unit changes
	$effect(() => {
		const list = unit.animations;
		if (!list.includes(activeAnim)) {
			activeAnim = list.includes('s_d') ? 's_d' : list.includes('m_d') ? 'm_d' : list[0] ?? '';
		}
	});

	// Load JSON & WebP for activeAnim
	$effect(() => {
		const uid = unit.id;
		const anim = activeAnim;
		if (!uid || !anim) return;
		let cancelled = false;
		loadError = '';
		animData = null;
		sheetImg = null;
		stepIdx = 0;

		const img = new Image();
		img.onload = () => {
			if (!cancelled) sheetImg = img;
		};
		img.onerror = () => {
			if (!cancelled) loadError = `Failed to load ${uid}/${anim}.webp`;
		};
		img.src = assetUrl(`assets/sprites/units/${uid}/${anim}.webp`);

		fetch(assetUrl(`assets/sprites/units/${uid}/${anim}.json`))
			.then((r) => {
				if (!r.ok) throw new Error(`HTTP ${r.status}`);
				return r.json() as Promise<UnitAnimJson>;
			})
			.then((d) => {
				if (!cancelled) animData = d;
			})
			.catch((e) => {
				if (!cancelled) loadError = e instanceof Error ? e.message : 'Load failed';
			});

		return () => {
			cancelled = true;
		};
	});

	// Playback timer based on step DurationTicks (~30 ticks/sec)
	$effect(() => {
		if (!playing || !animData || animData.steps.length <= 1) return;
		const steps = animData.steps;
		const cur = steps[stepIdx % steps.length];
		const ms = Math.max(40, Math.round(((cur?.DurationTicks || 8) * 1000) / (30 * speed)));
		const timer = setTimeout(() => {
			stepIdx = (stepIdx + 1) % steps.length;
		}, ms);
		return () => clearTimeout(timer);
	});

	// Draw current step onto canvas
	$effect(() => {
		const canvas = canvasEl;
		const data = animData;
		const img = sheetImg;
		const idx = stepIdx;
		if (!canvas) return;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		ctx.imageSmoothingEnabled = false;
		ctx.clearRect(0, 0, canvas.width, canvas.height);

		// Subtle tile base
		ctx.fillStyle = '#151c2c';
		ctx.fillRect(0, 0, canvas.width, canvas.height);
		ctx.strokeStyle = 'rgba(201, 150, 46, 0.2)';
		ctx.strokeRect(12, 18, 24, 20);

		if (!data || !img || !data.steps.length) return;
		const st = data.steps[idx % data.steps.length];
		const col = st.FrameIndex % data.cols;
		const row = Math.floor(st.FrameIndex / data.cols);
		const sx = col * data.frameWidth;
		const sy = row * data.frameHeight;
		const dx = Math.round(canvas.width / 2 - data.frameWidth / 2 + (st.OffsetX ?? 0));
		const dy = Math.round(canvas.height / 2 - data.frameHeight / 2 + (st.OffsetY ?? 0));

		ctx.drawImage(
			img,
			sx,
			sy,
			data.frameWidth,
			data.frameHeight,
			dx,
			dy,
			data.frameWidth,
			data.frameHeight
		);
	});

	function chooseAction(act: string) {
		const candidate = `${act}_${currentDir}`;
		if (unit.animations.includes(candidate)) {
			activeAnim = candidate;
			return;
		}
		const fallback = unit.animations.find((a) => a.startsWith(`${act}_`));
		if (fallback) activeAnim = fallback;
	}

	function chooseDir(dir: string) {
		const candidate = `${currentAction}_${dir}`;
		if (unit.animations.includes(candidate)) {
			activeAnim = candidate;
			return;
		}
		const fallback = unit.animations.find((a) => a.endsWith(`_${dir}`));
		if (fallback) activeAnim = fallback;
	}
</script>

<div class="trs-card overflow-hidden">
	<div
		class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt/80 px-4 py-2.5 text-xs"
	>
		<div class="flex items-center gap-2">
			<span class="font-mono text-sm font-bold text-trs-heading">{unit.id}</span>
			<span class="rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 font-mono text-[11px] text-trs-muted">
				{activeAnim} · {animData?.steps?.length ?? 0} steps
			</span>
		</div>
		<div class="flex items-center gap-1.5">
			{#each availableActions as act}
				<button
					type="button"
					onclick={() => chooseAction(act)}
					class="rounded-full border px-2.5 py-0.5 text-[11px] font-semibold {currentAction === act
						? 'border-trs-gold bg-trs-gold text-slate-950'
						: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
				>
					{ACTION_LABELS[act] ?? act}
				</button>
			{/each}
		</div>
	</div>

	<div class="grid grid-cols-1 gap-4 p-4 sm:grid-cols-12">
		<!-- Canvas Stage -->
		<div class="flex flex-col items-center justify-center rounded-xl bg-[#0e131e] p-4 sm:col-span-7">
			{#if loadError}
				<p class="text-xs text-rose-400">{loadError}</p>
			{:else}
				<canvas
					bind:this={canvasEl}
					width={48}
					height={48}
					class="pixelated rounded-lg border border-trs-border/40"
					style="width: {48 * zoom}px; height: {48 * zoom}px;"
				></canvas>
			{/if}

			<div class="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs">
				<button
					type="button"
					onclick={() => (playing = !playing)}
					class="inline-flex items-center gap-1 rounded-lg bg-trs-gold px-2.5 py-1 font-semibold text-slate-950"
				>
					{#if playing}
						<Pause class="size-3.5" /> Pause
					{:else}
						<Play class="size-3.5" /> Play
					{/if}
				</button>
				<button
					type="button"
					onclick={() => (stepIdx = 0)}
					aria-label="Reset map sprite"
					class="rounded-lg border border-white/20 px-2 py-1 text-slate-200 hover:border-trs-gold"
				>
					<RotateCcw class="size-3.5" />
				</button>
				<select
					bind:value={speed}
					class="rounded-md border border-white/20 bg-slate-900 py-1 pr-6 pl-2 text-xs text-slate-200"
				>
					<option value={0.5}>0.5×</option>
					<option value={1}>1×</option>
					<option value={2}>2×</option>
				</select>
				<select
					bind:value={zoom}
					class="rounded-md border border-white/20 bg-slate-900 py-1 pr-6 pl-2 text-xs text-slate-200"
				>
					<option value={2}>2×</option>
					<option value={3}>3×</option>
					<option value={4}>4×</option>
					<option value={6}>6×</option>
				</select>
			</div>
		</div>

		<!-- Directional Compass & Raw Anim List -->
		<div class="flex flex-col justify-between gap-3 sm:col-span-5">
			<div>
				<p class="mb-2 text-xs font-semibold text-trs-heading">8-Way Direction</p>
				<div class="grid w-36 grid-cols-3 gap-1.5">
					{#each DIRS as d}
						{#if d.id === 'center'}
							<div class="flex h-9 items-center justify-center rounded-md border border-trs-border/40 bg-trs-surface-alt text-xs font-bold text-trs-gold">
								{currentAction.toUpperCase()}
							</div>
						{:else}
							{@const exists = unit.animations.includes(`${currentAction}_${d.id}`)}
							{@const active = currentDir === d.id}
							<button
								type="button"
								disabled={!exists}
								onclick={() => chooseDir(d.id)}
								class="flex h-9 items-center justify-center rounded-md border text-sm font-bold transition-colors {active
									? 'border-trs-gold bg-trs-gold text-slate-950'
									: exists
										? 'border-trs-border bg-trs-surface-alt text-trs-ink hover:border-trs-gold'
										: 'cursor-not-allowed border-trs-border/30 bg-trs-bg/40 text-trs-muted/30'}"
							>
								{d.label}
							</button>
						{/if}
					{/each}
				</div>
			</div>

			<div>
				<label class="block text-xs font-semibold text-trs-heading">
					All Clips ({unit.animations.length})
					<select
						bind:value={activeAnim}
						class="mt-1 block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-8 pl-2.5 font-mono text-xs text-trs-ink"
					>
						{#each unit.animations as a}
							<option value={a}>{a}</option>
						{/each}
					</select>
				</label>
			</div>
		</div>
	</div>
</div>
