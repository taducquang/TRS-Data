<script lang="ts">
	import { ZoomIn, ZoomOut, RotateCcw } from 'lucide-svelte';
	import { loc } from '$lib/stores/i18n.svelte';
	import { assetUrl } from '$lib/utils/assets';
	import type { Character } from '$lib/types';

	export interface SupportEdgeItem {
		targetId: number;
		supporterId: number;
		bonus: number;
		type?: string;
		relationType?: string;
	}

	interface Props {
		edges: SupportEdgeItem[];
		charsById: Map<number, Character>;
		selectedCharId: number | null;
		onSelectChar: (charId: number | null) => void;
	}

	let { edges, charsById, selectedCharId, onSelectChar }: Props = $props();

	const WIDTH = 960;
	const HEIGHT = 600;

	let svgEl = $state<SVGSVGElement | null>(null);
	let zoom = $state(1);
	let panX = $state(0);
	let panY = $state(0);
	let isDragging = $state(false);
	let dragMoved = $state(false);
	let startX = 0;
	let startY = 0;
	let panStartX = 0;
	let panStartY = 0;
	let hoveredCharId = $state<number | null>(null);

	interface NodePos {
		id: number;
		x: number;
		y: number;
		degree: number;
	}

	// Reset zoom/pan cleanly when visible edge set changes dramatically
	$effect(() => {
		void edges.length;
		zoom = 1;
		panX = 0;
		panY = 0;
	});

	// Deterministic force-directed layout over active group edges so nodes spread spaciously
	let layoutNodes = $derived.by<Map<number, NodePos>>(() => {
		const idSet = new Set<number>();
		const degMap = new Map<number, number>();
		for (const e of edges) {
			idSet.add(e.supporterId);
			idSet.add(e.targetId);
			degMap.set(e.supporterId, (degMap.get(e.supporterId) ?? 0) + 1);
			degMap.set(e.targetId, (degMap.get(e.targetId) ?? 0) + 1);
		}
		if (selectedCharId !== null && idSet.size === 0) {
			idSet.add(selectedCharId);
		}
		const ids = [...idSet].sort((a, b) => a - b);
		const n = ids.length;
		const posMap = new Map<number, NodePos>();
		if (n === 0) return posMap;

		const idxById = new Map<number, number>();
		const xs = new Float64Array(n);
		const ys = new Float64Array(n);
		const vxs = new Float64Array(n);
		const vys = new Float64Array(n);

		const cx = WIDTH / 2;
		const cy = HEIGHT / 2;

		for (let i = 0; i < n; i++) {
			const id = ids[i];
			idxById.set(id, i);
			if (n === 1) {
				xs[i] = cx;
				ys[i] = cy;
			} else {
				const angle = (i / n) * Math.PI * 2;
				const ring = i % 2 === 0 ? Math.min(240, 120 + n * 3) : Math.min(165, 80 + n * 2);
				xs[i] = cx + Math.cos(angle) * ring;
				ys[i] = cy + Math.sin(angle) * ring * 0.78;
			}
		}

		const edgePairs: Array<[number, number]> = [];
		for (const e of edges) {
			const si = idxById.get(e.supporterId);
			const ti = idxById.get(e.targetId);
			if (si !== undefined && ti !== undefined && si !== ti) {
				edgePairs.push([si, ti]);
			}
		}

		const repulsion = n <= 20 ? 7200 : n <= 40 ? 5200 : 3600;
		const springLen = n <= 20 ? 128 : n <= 40 ? 108 : 92;
		const springK = 0.045;
		const gravity = 0.018;

		for (let iter = 0; iter < 180; iter++) {
			for (let i = 0; i < n; i++) {
				let fx = (cx - xs[i]) * gravity;
				let fy = (cy - ys[i]) * gravity;

				for (let j = 0; j < n; j++) {
					if (i === j) continue;
					const dx = xs[i] - xs[j];
					const dy = ys[i] - ys[j];
					const distSq = dx * dx + dy * dy + 36;
					const f = repulsion / distSq;
					const invDist = 1 / Math.sqrt(distSq);
					fx += dx * invDist * f;
					fy += dy * invDist * f;
				}

				vxs[i] = (vxs[i] + fx) * 0.8;
				vys[i] = (vys[i] + fy) * 0.8;
			}

			for (const [si, ti] of edgePairs) {
				const dx = xs[ti] - xs[si];
				const dy = ys[ti] - ys[si];
				const dist = Math.sqrt(dx * dx + dy * dy) || 1;
				const force = (dist - springLen) * springK;
				const fx = (dx / dist) * force;
				const fy = (dy / dist) * force;
				vxs[si] += fx;
				vys[si] += fy;
				vxs[ti] -= fx;
				vys[ti] -= fy;
			}

			for (let i = 0; i < n; i++) {
				xs[i] = Math.max(58, Math.min(WIDTH - 58, xs[i] + vxs[i]));
				ys[i] = Math.max(52, Math.min(HEIGHT - 54, ys[i] + vys[i]));
			}
		}

		for (let i = 0; i < n; i++) {
			const id = ids[i];
			posMap.set(id, { id, x: xs[i], y: ys[i], degree: degMap.get(id) ?? 0 });
		}
		return posMap;
	});

	let activeNodeIds = $derived([...layoutNodes.keys()]);

	let focusId = $derived(hoveredCharId ?? selectedCharId);

	let connectedToFocus = $derived.by(() => {
		const s = new Set<number>();
		if (focusId === null) return s;
		s.add(focusId);
		for (const e of edges) {
			if (e.supporterId === focusId) s.add(e.targetId);
			if (e.targetId === focusId) s.add(e.supporterId);
		}
		return s;
	});

	let pairKeys = $derived.by(() => {
		const set = new Set<string>();
		for (const e of edges) {
			set.add(`${e.supporterId}->${e.targetId}`);
		}
		return set;
	});

	function edgePath(e: SupportEdgeItem, from: NodePos, to: NodePos): { d: string; lx: number; ly: number } {
		const dx = to.x - from.x;
		const dy = to.y - from.y;
		const dist = Math.hypot(dx, dy) || 1;
		const ux = dx / dist;
		const uy = dy / dist;
		const startR = 21;
		const endR = 24;
		const x1 = from.x + ux * startR;
		const y1 = from.y + uy * startR;
		const x2 = to.x - ux * endR;
		const y2 = to.y - uy * endR;

		const hasReverse = pairKeys.has(`${e.targetId}->${e.supporterId}`);
		const curve = hasReverse ? 24 : 10;
		const nx = -uy;
		const ny = ux;
		const cx = (x1 + x2) / 2 + nx * curve;
		const cy = (y1 + y2) / 2 + ny * curve;
		const lx = 0.25 * x1 + 0.5 * cx + 0.25 * x2;
		const ly = 0.25 * y1 + 0.5 * cy + 0.25 * y2;
		return {
			d: `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`,
			lx,
			ly
		};
	}

	function handleWheel(e: WheelEvent) {
		e.preventDefault();
		const factor = e.deltaY < 0 ? 1.14 : 0.88;
		const nextZoom = Math.max(0.4, Math.min(3.5, Number((zoom * factor).toFixed(2))));
		if (nextZoom === zoom) return;
		if (svgEl) {
			const rect = svgEl.getBoundingClientRect();
			const svgX = ((e.clientX - rect.left) / Math.max(1, rect.width)) * WIDTH;
			const svgY = ((e.clientY - rect.top) / Math.max(1, rect.height)) * HEIGHT;
			const ratio = nextZoom / zoom;
			panX = (svgX - WIDTH / 2) * (1 - ratio) + panX * ratio;
			panY = (svgY - HEIGHT / 2) * (1 - ratio) + panY * ratio;
		}
		zoom = nextZoom;
	}

	function handlePointerDown(e: PointerEvent) {
		if (e.button !== 0) return;
		isDragging = true;
		dragMoved = false;
		startX = e.clientX;
		startY = e.clientY;
		panStartX = panX;
		panStartY = panY;
	}

	function handlePointerMove(e: PointerEvent) {
		if (!isDragging) return;
		const dx = e.clientX - startX;
		const dy = e.clientY - startY;
		if (Math.abs(dx) > 4 || Math.abs(dy) > 4) dragMoved = true;
		panX = panStartX + dx;
		panY = panStartY + dy;
	}

	function handlePointerUp() {
		isDragging = false;
	}

	function resetView() {
		zoom = 1;
		panX = 0;
		panY = 0;
	}

	function charPortraitHref(ch: Character | undefined): string {
		if (!ch) return '';
		if (ch.portraitPath) return assetUrl(ch.portraitPath);
		if (ch.portraitId) {
			if (ch.portraitId.startsWith('BF')) {
				return assetUrl(`assets/sprites/portraits_bf/${ch.portraitId}.webp`);
			}
			return assetUrl(`assets/sprites/portraits/${ch.portraitId}/portrait.webp`);
		}
		return '';
	}
</script>

<div class="trs-scroll-frame flex flex-col overflow-hidden">
	<!-- Controls Bar -->
	<div
		class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt/90 px-3 py-2 text-xs"
	>
		<div class="flex flex-wrap items-center gap-3">
			<span class="font-bold text-trs-heading">
				{activeNodeIds.length} {loc({ en: 'nodes', ja: '名', vi: 'nhân vật' })} · {edges.length} {loc({ en: 'directional links', ja: '本の支援リンク', vi: 'liên kết hỗ trợ' })}
			</span>
			<div class="flex flex-wrap items-center gap-2 text-[11px] font-medium text-trs-muted">
				<span class="inline-flex items-center gap-1">
					<span class="inline-block h-0.5 w-3.5 bg-[#1d754e]"></span> {loc({ en: 'Incoming (buffs selected)', ja: '受ける支援（緑）', vi: 'Nhận vào (tăng cho người chọn)' })}
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="inline-block h-0.5 w-3.5 bg-[#26497a]"></span> {loc({ en: 'Outgoing (selected buffs)', ja: '与える支援（青）', vi: 'Truyền đi (người chọn hỗ trợ)' })}
				</span>
			</div>
		</div>

		<div class="flex items-center gap-1">
			{#if selectedCharId !== null}
				<button
					type="button"
					onclick={() => onSelectChar(null)}
					class="mr-1 rounded border border-[#8f7a3e] bg-[#f6efd9] px-2 py-1 text-[11px] font-bold text-[#2b1e10] hover:border-[#2c2010]"
				>
					{loc({ en: 'Clear selection', ja: '選択解除', vi: 'Bỏ chọn' })}
				</button>
			{/if}
			<button
				type="button"
				onclick={() => (zoom = Math.max(0.4, Number((zoom - 0.2).toFixed(2))))}
				aria-label="Zoom out graph"
				class="rounded border border-trs-border bg-trs-surface p-1 text-trs-ink hover:border-trs-gold"
			>
				<ZoomOut class="size-3.5" />
			</button>
			<span class="w-12 text-center font-mono text-[11px] font-semibold text-trs-ink">
				{Math.round(zoom * 100)}%
			</span>
			<button
				type="button"
				onclick={() => (zoom = Math.min(3.5, Number((zoom + 0.2).toFixed(2))))}
				aria-label="Zoom in graph"
				class="rounded border border-trs-border bg-trs-surface p-1 text-trs-ink hover:border-trs-gold"
			>
				<ZoomIn class="size-3.5" />
			</button>
			<button
				type="button"
				onclick={resetView}
				aria-label="Reset graph view"
				class="rounded border border-trs-border bg-trs-surface p-1 text-trs-ink hover:border-trs-gold"
			>
				<RotateCcw class="size-3.5" />
			</button>
		</div>
	</div>

	<!-- SVG Network Canvas -->
	<div
		role="region"
		aria-label="Support Relationship Network Graph"
		onwheel={handleWheel}
		onpointerdown={handlePointerDown}
		onpointermove={handlePointerMove}
		onpointerup={handlePointerUp}
		onpointerleave={handlePointerUp}
		class="relative h-[540px] w-full cursor-grab overflow-hidden bg-gradient-to-b from-[#f7f0db] to-[#eee3c3] select-none active:cursor-grabbing"
	>
		<svg
			bind:this={svgEl}
			viewBox="0 0 {WIDTH} {HEIGHT}"
			class="h-full w-full"
			onclick={() => {
				if (!dragMoved) onSelectChar(null);
			}}
			role="presentation"
		>
			<defs>
				<marker id="arrow-muted" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
					<path d="M 0 1 L 10 5 L 0 9 z" fill="#8f7a3e" />
				</marker>
				<marker id="arrow-in" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
					<path d="M 0 1 L 10 5 L 0 9 z" fill="#1d754e" />
				</marker>
				<marker id="arrow-out" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
					<path d="M 0 1 L 10 5 L 0 9 z" fill="#26497a" />
				</marker>
			</defs>

			<g transform="translate({panX}, {panY}) translate({WIDTH / 2}, {HEIGHT / 2}) scale({zoom}) translate({-WIDTH / 2}, {-HEIGHT / 2})">
				<!-- Edges -->
				{#each edges as e}
					{@const from = layoutNodes.get(e.supporterId)}
					{@const to = layoutNodes.get(e.targetId)}
					{#if from && to}
						{@const geom = edgePath(e, from, to)}
						{@const isIncoming = focusId !== null && e.targetId === focusId}
						{@const isOutgoing = focusId !== null && e.supporterId === focusId}
						{@const isRelated = isIncoming || isOutgoing}
						{@const dimmed = focusId !== null && !isRelated}
						<g opacity={dimmed ? 0.16 : isRelated ? 1 : 0.65}>
							<path
								d={geom.d}
								fill="none"
								stroke={isIncoming ? '#1d754e' : isOutgoing ? '#26497a' : '#8f7a3e'}
								stroke-width={isRelated ? (e.bonus >= 15 ? 3 : 2.2) : 1.25}
								marker-end={isIncoming ? 'url(#arrow-in)' : isOutgoing ? 'url(#arrow-out)' : 'url(#arrow-muted)'}
							/>
							{#if isRelated}
								<rect
									x={geom.lx - 14}
									y={geom.ly - 7.5}
									width="28"
									height="15"
									rx="4"
									fill={isIncoming ? '#1d754e' : '#26497a'}
								/>
								<text
									x={geom.lx}
									y={geom.ly + 3.5}
									text-anchor="middle"
									fill="#ffffff"
									font-size="8.5"
									font-weight="700"
									font-family="monospace"
								>
									+{e.bonus}%
								</text>
							{/if}
						</g>
					{/if}
				{/each}

				<!-- Nodes -->
				{#each activeNodeIds as id}
					{@const pos = layoutNodes.get(id)}
					{@const ch = charsById.get(id)}
					{#if pos}
						{@const isSelected = selectedCharId === id}
						{@const isFocused = focusId === id}
						{@const isNeighbor = focusId !== null && connectedToFocus.has(id)}
						{@const dimmed = focusId !== null && !isNeighbor}
						<g
							transform="translate({pos.x}, {pos.y})"
							opacity={dimmed ? 0.28 : 1}
							class="cursor-pointer"
							role="button"
							tabindex="0"
							aria-label={ch ? loc(ch.name) : `Character ${id}`}
							onpointerenter={() => (hoveredCharId = id)}
							onpointerleave={() => {
								if (hoveredCharId === id) hoveredCharId = null;
							}}
							onclick={(ev) => {
								ev.stopPropagation();
								if (!dragMoved) onSelectChar(isSelected ? null : id);
							}}
							onkeydown={(ev) => {
								if (ev.key === 'Enter' || ev.key === ' ') {
									ev.stopPropagation();
									onSelectChar(isSelected ? null : id);
								}
							}}
						>
							<clipPath id="clip-node-{id}">
								<circle cx="0" cy="0" r="18" />
							</clipPath>
							<circle
								cx="0"
								cy="0"
								r={isSelected ? 21.5 : 19.5}
								fill="#f6efd9"
								stroke={isSelected ? '#2c2010' : isFocused ? '#26497a' : '#8f7a3e'}
								stroke-width={isSelected ? 3 : 1.8}
							/>
							{#if charPortraitHref(ch)}
								<image
									href={charPortraitHref(ch)}
									x="-18"
									y="-18"
									width="36"
									height="36"
									preserveAspectRatio="xMidYMin slice"
									clip-path="url(#clip-node-{id})"
								/>
							{:else}
								<text
									x="0"
									y="3.5"
									text-anchor="middle"
									fill="#2b1e10"
									font-size="9"
									font-weight="700"
								>
									{id}
								</text>
							{/if}
							<rect
								x="-36"
								y="20"
								width="72"
								height="14"
								rx="3"
								fill={isSelected ? '#c89a3c' : '#efe4c4'}
								stroke={isSelected ? '#2c2010' : '#b8a567'}
								stroke-width="0.9"
							/>
							<text
								x="0"
								y="30"
								text-anchor="middle"
								fill="#2b1e10"
								font-size="8.5"
								font-weight={isSelected || isFocused ? '700' : '600'}
							>
								{(ch ? loc(ch.name) : `#${id}`).slice(0, 12)}
							</text>
						</g>
					{/if}
				{/each}
			</g>
		</svg>

		<div
			class="pointer-events-none absolute right-3 bottom-3 rounded border border-[#b8a567] bg-[#f6efd9]/90 px-2.5 py-1 text-[11px] font-medium text-[#5f4b32]"
		>
			{loc({
				en: 'Scroll wheel to zoom · Drag to pan · Click node to inspect',
				ja: 'ホイールで拡大縮小 · ドラッグで移動 · ノードクリックで詳細',
				vi: 'Cuộn chuột thu phóng · Kéo để di chuyển · Nhấn nhân vật để xem'
			})}
		</div>
	</div>
</div>
