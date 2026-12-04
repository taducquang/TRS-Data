<script lang="ts">
	import {
		ChevronLeft,
		ChevronRight,
		FlipHorizontal2,
		Grid,
		Pause,
		Play,
		RotateCcw
	} from 'lucide-svelte';
	import { assetUrl } from '$lib/utils/assets';
	import type { BattleAnimationManifestItem } from '$lib/types';

	interface TrackStep {
		flags: number;
		seqIndex: number;
		durationTicks: number;
		frameIndex: number;
		frameFlags: number;
	}

	interface AnimTrack {
		trackIndex: number;
		active: boolean;
		anchorX: number;
		anchorY: number;
		steps: TrackStep[];
	}

	interface AnimScript {
		name: string;
		action: string;
		totalDurationTicks: number;
		tracks: AnimTrack[];
	}

	interface BattleAnimJson {
		unitId: string;
		frameWidth: number;
		frameHeight: number;
		cols: number;
		rows: number;
		frameCount: number;
		scripts: Record<string, AnimScript>;
	}

	interface Props {
		unit: BattleAnimationManifestItem;
		battleBg?: string;
	}

	let { unit, battleBg = '' }: Props = $props();

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	let animJson = $state<BattleAnimJson | null>(null);
	let sheetImg = $state<HTMLImageElement | null>(null);
	let bgImg = $state<HTMLImageElement | null>(null);
	let loadError = $state('');

	let activeScriptName = $state('M0_0');
	let playing = $state(true);
	let speed = $state(1);
	let zoom = $state(2);
	let flipX = $state(false);
	let showCrosshair = $state(false);
	let mode = $state<'script' | 'frame'>('script');

	let tick = $state(0);
	let manualFrame = $state(0);

	const SCRIPT_LABELS: Record<string, string> = {
		M0_0: 'M0_0 · Idle',
		M0_1: 'M0_1 · Run / Recoil',
		M0_4: 'M0_4 · Dodge',
		M1_0: 'M1_0 · Attack',
		M1_1: 'M1_1 · Critical',
		M1_8: 'M1_8 · Special',
		M2_0: 'M2_0 · Approach',
		M2_1: 'M2_1 · VFX 1',
		M2_2: 'M2_2 · VFX 2',
		M2_3: 'M2_3 · VFX 3'
	};

	// Load sheet image & animations.json when unit changes
	$effect(() => {
		const u = unit;
		let cancelled = false;
		loadError = '';
		animJson = null;
		sheetImg = null;
		tick = 0;
		manualFrame = 0;

		const img = new Image();
		img.onload = () => {
			if (!cancelled) sheetImg = img;
		};
		img.onerror = () => {
			if (!cancelled) loadError = `Failed to load ${u.sheet}`;
		};
		img.src = assetUrl(u.sheet);

		fetch(assetUrl(u.data))
			.then((r) => {
				if (!r.ok) throw new Error(`HTTP ${r.status}`);
				return r.json() as Promise<BattleAnimJson>;
			})
			.then((data) => {
				if (cancelled) return;
				animJson = data;
				const names = Object.keys(data.scripts ?? {});
				if (!names.includes(activeScriptName)) {
					activeScriptName = names.includes('M0_0') ? 'M0_0' : names[0] ?? 'M0_0';
				}
			})
			.catch((e) => {
				if (!cancelled) loadError = e instanceof Error ? e.message : 'Failed to load animation JSON';
			});

		return () => {
			cancelled = true;
		};
	});

	// Load optional battle background
	$effect(() => {
		const bg = battleBg;
		if (!bg) {
			bgImg = null;
			return;
		}
		let cancelled = false;
		const img = new Image();
		img.onload = () => {
			if (!cancelled) bgImg = img;
		};
		img.onerror = () => {
			if (!cancelled) bgImg = null;
		};
		img.src = assetUrl(`assets/sprites/battle_bg/${bg}.webp`);
		return () => {
			cancelled = true;
		};
	});

	let currentScript = $derived<AnimScript | null>(
		animJson?.scripts?.[activeScriptName] ?? null
	);

	function trackTotalTicks(tr: AnimTrack): number {
		let sum = 0;
		for (const s of tr.steps) sum += Math.max(1, s.durationTicks || 1);
		return sum;
	}

	let scriptDuration = $derived.by(() => {
		if (!currentScript) return 1;
		const maxTrack = Math.max(
			1,
			...(currentScript.tracks ?? []).filter((t) => t.active).map(trackTotalTicks)
		);
		return Math.max(1, currentScript.totalDurationTicks || maxTrack);
	});

	// Animation loop (30 ticks/sec base)
	$effect(() => {
		if (!playing) return;
		if (mode === 'script' && !currentScript) return;
		let rafId = 0;
		let last = performance.now();
		let acc = 0;

		const stepMs = () => 1000 / (30 * speed);

		const loop = (now: number) => {
			const dt = Math.min(100, now - last);
			last = now;
			acc += dt;
			const interval = mode === 'script' ? stepMs() : 1000 / (10 * speed);
			if (acc >= interval) {
				const steps = Math.floor(acc / interval);
				acc -= steps * interval;
				if (mode === 'script') {
					tick = (tick + steps) % scriptDuration;
				} else {
					manualFrame = (manualFrame + steps) % Math.max(1, unit.frameCount);
				}
			}
			rafId = requestAnimationFrame(loop);
		};
		rafId = requestAnimationFrame(loop);
		return () => cancelAnimationFrame(rafId);
	});

	function resolveStepAtTick(tr: AnimTrack, tVal: number): TrackStep | null {
		if (!tr.active || !tr.steps.length) return null;
		const total = trackTotalTicks(tr);
		if (total <= 0) return null;
		let cur = tVal % total;
		for (const st of tr.steps) {
			const dur = Math.max(1, st.durationTicks || 1);
			if (cur < dur) return st;
			cur -= dur;
		}
		return tr.steps[tr.steps.length - 1] ?? null;
	}

	// Render frame to HTML5 Canvas
	$effect(() => {
		const canvas = canvasEl;
		const img = sheetImg;
		const fw = animJson?.frameWidth ?? unit.frameWidth;
		const fh = animJson?.frameHeight ?? unit.frameHeight;
		const cols = animJson?.cols ?? unit.cols;
		const bg = bgImg;
		const curTick = tick;
		const curFrame = manualFrame;
		const curMode = mode;
		const script = currentScript;
		const isFlip = flipX;
		const crosshair = showCrosshair;

		if (!canvas) return;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		const cw = canvas.width;
		const ch = canvas.height;
		ctx.imageSmoothingEnabled = false;
		ctx.clearRect(0, 0, cw, ch);

		// Backdrop
		if (bg) {
			ctx.drawImage(bg, 0, 0, cw, ch);
		} else {
			const grad = ctx.createLinearGradient(0, 0, 0, ch);
			grad.addColorStop(0, '#101522');
			grad.addColorStop(0.72, '#1c2438');
			grad.addColorStop(1, '#111827');
			ctx.fillStyle = grad;
			ctx.fillRect(0, 0, cw, ch);
			ctx.strokeStyle = 'rgba(201, 150, 46, 0.25)';
			ctx.beginPath();
			ctx.moveTo(0, ch * 0.72);
			ctx.lineTo(cw, ch * 0.72);
			ctx.stroke();
		}

		if (!img) return;

		const drawFrameIndex = (frameIdx: number, ox: number, oy: number, stepFlip: boolean) => {
			if (frameIdx < 0 || frameIdx >= unit.frameCount) return;
			const col = frameIdx % cols;
			const row = Math.floor(frameIdx / cols);
			const sx = col * fw;
			const sy = row * fh;
			const dx = Math.round(cw / 2 - fw / 2 + ox);
			const dy = Math.round(ch / 2 - fh / 2 + oy);

			ctx.save();
			if (isFlip !== stepFlip) {
				ctx.translate(cw / 2 + ox, 0);
				ctx.scale(-1, 1);
				ctx.drawImage(img, sx, sy, fw, fh, -fw / 2, dy, fw, fh);
			} else {
				ctx.drawImage(img, sx, sy, fw, fh, dx, dy, fw, fh);
			}
			ctx.restore();
		};

		if (curMode === 'frame') {
			drawFrameIndex(curFrame, 0, 0, false);
		} else if (script) {
			const activeTracks = (script.tracks ?? []).filter((t) => t.active);
			const baseAnchorX = activeTracks[0]?.anchorX ?? fw / 2;
			const baseAnchorY = activeTracks[0]?.anchorY ?? fh / 2;
			for (const tr of activeTracks) {
				const st = resolveStepAtTick(tr, curTick);
				if (!st || st.flags === 0) continue;
				const ox = (tr.anchorX - baseAnchorX) * (isFlip ? -1 : 1);
				const oy = tr.anchorY - baseAnchorY;
				const stepFlip = Boolean(st.frameFlags & 4);
				drawFrameIndex(st.frameIndex, ox, oy, stepFlip);
			}
		}

		if (crosshair) {
			ctx.strokeStyle = 'rgba(242, 207, 120, 0.45)';
			ctx.lineWidth = 1;
			ctx.beginPath();
			ctx.moveTo(cw / 2, 0);
			ctx.lineTo(cw / 2, ch);
			ctx.moveTo(0, ch / 2);
			ctx.lineTo(cw, ch / 2);
			ctx.stroke();
		}
	});

	function stepPrev() {
		playing = false;
		if (mode === 'script') {
			tick = (tick - 1 + scriptDuration) % scriptDuration;
		} else {
			manualFrame = (manualFrame - 1 + unit.frameCount) % unit.frameCount;
		}
	}

	function stepNext() {
		playing = false;
		if (mode === 'script') {
			tick = (tick + 1) % scriptDuration;
		} else {
			manualFrame = (manualFrame + 1) % unit.frameCount;
		}
	}
</script>

<div class="trs-card overflow-hidden">
	<!-- Player Header -->
	<div
		class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt/80 px-4 py-2.5 text-xs"
	>
		<div class="flex items-center gap-2">
			<span class="font-mono text-sm font-bold text-trs-heading">{unit.id}</span>
			<span class="rounded-full border border-trs-border bg-trs-surface px-2 py-0.5 font-mono text-[11px] text-trs-muted">
				{unit.frameCount} frames · {unit.frameWidth}×{unit.frameHeight}
			</span>
		</div>

		<div class="flex flex-wrap items-center gap-1.5">
			<button
				type="button"
				onclick={() => (mode = 'script')}
				class="rounded-md border px-2.5 py-1 font-semibold {mode === 'script'
					? 'border-trs-gold bg-trs-gold text-slate-950'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				Script Playback
			</button>
			<button
				type="button"
				onclick={() => (mode = 'frame')}
				class="rounded-md border px-2.5 py-1 font-semibold {mode === 'frame'
					? 'border-trs-gold bg-trs-gold text-slate-950'
					: 'border-trs-border bg-trs-surface text-trs-muted hover:text-trs-ink'}"
			>
				Raw Frames (0–{unit.frameCount - 1})
			</button>
		</div>
	</div>

	<!-- Script Selector Pills -->
	{#if mode === 'script'}
		<div class="flex flex-wrap items-center gap-1.5 border-b border-trs-border bg-trs-surface px-4 py-2 text-xs">
			{#each unit.scriptNames as sname}
				<button
					type="button"
					onclick={() => {
						activeScriptName = sname;
						tick = 0;
						playing = true;
					}}
					class="rounded-full border px-2.5 py-1 font-mono text-[11px] font-semibold transition-colors {activeScriptName === sname
						? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
						: 'border-trs-border bg-trs-surface-alt/60 text-trs-muted hover:text-trs-ink'}"
				>
					{SCRIPT_LABELS[sname] ?? sname}
				</button>
			{/each}
		</div>
	{/if}

	<!-- Canvas Stage -->
	<div class="flex flex-col items-center justify-center bg-[#0b0f19] p-4">
		{#if loadError}
			<p class="py-12 text-xs text-rose-400">{loadError}</p>
		{:else}
			<div class="overflow-auto rounded-lg border border-trs-border/50 shadow-inner">
				<canvas
					bind:this={canvasEl}
					width={256}
					height={192}
					class="pixelated block"
					style="width: {256 * zoom}px; height: {192 * zoom}px;"
				></canvas>
			</div>
		{/if}
	</div>

	<!-- Transport & Scrubber Bar -->
	<div class="space-y-3 border-t border-trs-border bg-trs-surface p-3 text-xs">
		<div class="flex flex-wrap items-center justify-between gap-2">
			<div class="flex items-center gap-1.5">
				<button
					type="button"
					onclick={() => (playing = !playing)}
					class="inline-flex items-center gap-1 rounded-lg border border-trs-gold bg-trs-gold px-3 py-1.5 font-semibold text-slate-950 hover:opacity-90"
				>
					{#if playing}
						<Pause class="size-3.5" />
						<span>Pause</span>
					{:else}
						<Play class="size-3.5" />
						<span>Play</span>
					{/if}
				</button>
				<button
					type="button"
					onclick={stepPrev}
					aria-label="Previous frame"
					class="rounded-lg border border-trs-border bg-trs-surface-alt p-1.5 text-trs-ink hover:border-trs-gold"
				>
					<ChevronLeft class="size-4" />
				</button>
				<button
					type="button"
					onclick={stepNext}
					aria-label="Next frame"
					class="rounded-lg border border-trs-border bg-trs-surface-alt p-1.5 text-trs-ink hover:border-trs-gold"
				>
					<ChevronRight class="size-4" />
				</button>
				<button
					type="button"
					onclick={() => {
						tick = 0;
						manualFrame = 0;
					}}
					aria-label="Restart animation"
					class="rounded-lg border border-trs-border bg-trs-surface-alt p-1.5 text-trs-ink hover:border-trs-gold"
				>
					<RotateCcw class="size-4" />
				</button>
			</div>

			<div class="flex flex-wrap items-center gap-2">
				<label class="inline-flex items-center gap-1 font-semibold text-trs-muted">
					<span>Speed</span>
					<select
						bind:value={speed}
						class="rounded-md border border-trs-border bg-trs-bg/60 py-1 pr-6 pl-2 text-xs font-semibold text-trs-ink"
					>
						<option value={0.25}>0.25×</option>
						<option value={0.5}>0.5×</option>
						<option value={1}>1×</option>
						<option value={1.5}>1.5×</option>
						<option value={2}>2×</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1 font-semibold text-trs-muted">
					<span>Zoom</span>
					<select
						bind:value={zoom}
						class="rounded-md border border-trs-border bg-trs-bg/60 py-1 pr-6 pl-2 text-xs font-semibold text-trs-ink"
					>
						<option value={1}>1×</option>
						<option value={1.5}>1.5×</option>
						<option value={2}>2×</option>
						<option value={3}>3×</option>
					</select>
				</label>

				<button
					type="button"
					onclick={() => (flipX = !flipX)}
					class="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 font-semibold {flipX
						? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
						: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
				>
					<FlipHorizontal2 class="size-3.5" />
					<span>Flip</span>
				</button>

				<button
					type="button"
					onclick={() => (showCrosshair = !showCrosshair)}
					class="inline-flex items-center gap-1 rounded-lg border px-2.5 py-1.5 font-semibold {showCrosshair
						? 'border-trs-gold bg-trs-gold-soft text-trs-heading'
						: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
				>
					<Grid class="size-3.5" />
					<span>Axis</span>
				</button>
			</div>
		</div>

		<!-- Scrubber -->
		<div class="flex items-center gap-3">
			{#if mode === 'script'}
				<span class="w-24 font-mono text-[11px] text-trs-muted">
					Tick {tick + 1}/{scriptDuration}
				</span>
				<input
					type="range"
					min="0"
					max={Math.max(0, scriptDuration - 1)}
					bind:value={tick}
					oninput={() => (playing = false)}
					class="flex-1 accent-amber-500"
				/>
			{:else}
				<span class="w-24 font-mono text-[11px] text-trs-muted">
					Frame {manualFrame}/{unit.frameCount - 1}
				</span>
				<input
					type="range"
					min="0"
					max={Math.max(0, unit.frameCount - 1)}
					bind:value={manualFrame}
					oninput={() => (playing = false)}
					class="flex-1 accent-amber-500"
				/>
			{/if}
		</div>
	</div>
</div>
