<script module lang="ts">
	interface UnitAnimMeta {
		frameWidth: number;
		frameHeight: number;
		cols: number;
		rows: number;
		steps?: Array<{ FrameIndex: number }>;
	}

	const metaCache = new Map<string, Promise<UnitAnimMeta | null>>();

	function loadUnitMeta(url: string): Promise<UnitAnimMeta | null> {
		const cached = metaCache.get(url);
		if (cached) return cached;
		const req = fetch(url)
			.then((res) => (res.ok ? (res.json() as Promise<UnitAnimMeta>) : null))
			.catch(() => null);
		metaCache.set(url, req);
		return req;
	}
</script>

<script lang="ts">
	import { Shield } from 'lucide-svelte';
	import { assetUrl } from '$lib/utils/assets';

	interface Props {
		path?: string | null;
		alt?: string;
		size?: number;
		class?: string;
	}

	let {
		path = null,
		alt = 'Map unit sprite',
		size = 36,
		class: extraClass = ''
	}: Props = $props();

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	let loadedImg = $state<HTMLImageElement | null>(null);
	let loadedMeta = $state<UnitAnimMeta | null>(null);
	let imgFailed = $state(false);

	let src = $derived(path ? assetUrl(path) : '');
	let metaSrc = $derived(path && path.endsWith('.webp') ? assetUrl(`${path.slice(0, -5)}.json`) : '');
	let iconPx = $derived(Math.max(14, Math.round(size * 0.5)));

	$effect(() => {
		const imgUrl = src;
		const jsonUrl = metaSrc;
		loadedImg = null;
		loadedMeta = null;
		imgFailed = false;

		if (!imgUrl) return;
		let cancelled = false;

		const img = new Image();
		img.onload = () => {
			if (!cancelled) loadedImg = img;
		};
		img.onerror = () => {
			if (!cancelled) imgFailed = true;
		};
		img.src = imgUrl;

		if (jsonUrl) {
			void loadUnitMeta(jsonUrl).then((meta) => {
				if (!cancelled) loadedMeta = meta;
			});
		}

		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		const canvas = canvasEl;
		const img = loadedImg;
		const meta = loadedMeta;
		const box = size;
		if (!canvas || !img) return;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		ctx.clearRect(0, 0, box, box);
		ctx.imageSmoothingEnabled = false;

		const nw = img.naturalWidth || 1;
		const nh = img.naturalHeight || 1;
		let cols = meta?.cols ?? 1;
		let rows = meta?.rows ?? 1;
		let fw = meta?.frameWidth ?? Math.floor(nw / cols);
		let fh = meta?.frameHeight ?? Math.floor(nh / rows);

		if (!meta && nw > nh * 1.4) {
			// Fallback slice heuristic when no frame metadata JSON is present
			const estCols = Math.max(1, Math.round(nw / Math.min(nh, 24)));
			cols = estCols;
			fw = Math.floor(nw / cols);
			fh = nh;
		}

		const frameIdx = meta?.steps?.[0]?.FrameIndex ?? 0;
		const col = frameIdx % Math.max(1, cols);
		const row = Math.floor(frameIdx / Math.max(1, cols));
		const sx = col * fw;
		const sy = row * fh;

		const pad = 2;
		const avail = Math.max(8, box - pad * 2);
		const intScale = Math.floor(avail / Math.max(1, fw, fh));
		const scale = intScale >= 1 && Math.max(fw, fh) * intScale >= avail * 0.65
			? intScale
			: Math.min(avail / Math.max(1, fw), avail / Math.max(1, fh));

		const dw = Math.max(1, Math.round(fw * scale));
		const dh = Math.max(1, Math.round(fh * scale));
		const dx = Math.round((box - dw) / 2);
		const dy = Math.round((box - dh) / 2);

		ctx.drawImage(img, sx, sy, fw, fh, dx, dy, dw, dh);
	});
</script>

<div
	style="width:{size}px;height:{size}px;"
	class="relative inline-flex shrink-0 items-center justify-center overflow-hidden rounded border border-[#b8a567] bg-[#efe4c2] select-none shadow-2xs {extraClass}"
	title={alt}
>
	{#if src && !imgFailed}
		<canvas
			bind:this={canvasEl}
			width={size}
			height={size}
			aria-label={alt}
			class="pixelated block h-full w-full"
			style="image-rendering: pixelated;"
		></canvas>
	{:else}
		<Shield
			style="width:{iconPx}px;height:{iconPx}px;"
			class="text-[#6e440c]/75"
			aria-hidden="true"
		/>
	{/if}
</div>
