<script lang="ts">
	import { ZoomIn, ZoomOut, RotateCcw, Maximize2 } from 'lucide-svelte';
	import { assetUrl } from '$lib/utils/assets';
	import { loc } from '$lib/stores/i18n.svelte';
	import type {
		Character,
		LocalizedText,
		MapRosterSpawn,
		TrsItem,
		TrsTerrain
	} from '$lib/types';

	export interface MapSlotMarker {
		groupIndex: number;
		role: string;
		slotIndex: number;
		flag: number;
		x: number;
		y: number;
	}

	export interface MapSpotMarker {
		x: number;
		y: number;
		terrainId?: number;
		spotCode?: number;
		kind?: string;
		eventType?: number;
		itemId?: number;
		eventSceneId?: number;
		sceneId?: number;
		shopId?: number | null;
		dialogueFileId?: string | null;
		verifiedSceneId?: number | null;
		verifiedSceneIds?: number[] | null;
		itemName?: LocalizedText | null;
		source: 'spot' | 'event';
	}

	export interface MapObjectMarker {
		index: number;
		type: number;
		id: number;
		x: number;
		y: number;
		width: number;
		height: number;
		isChestOrHouseOverlay?: boolean;
	}

	export interface MapDataPayload {
		mapId: string;
		chapterOrder?: number | null;
		image: string;
		pixelWidth: number;
		pixelHeight: number;
		tilesX: number;
		tilesY: number;
		dialogueFileId?: string | null;
		placementGroups: Array<{
			groupIndex: number;
			role: string;
			slots: Array<{ slotIndex: number; flag: number; x: number; y: number }>;
		}>;
		interactiveSpots: Array<Record<string, unknown>>;
		objects: Array<Record<string, unknown>>;
		spotEvents: Array<Record<string, unknown>>;
		terrainGrid: number[];
		scriptRegion: number[];
		rosters?: MapRosterSpawn[];
	}

	export type SelectedSelection =
		| { type: 'slot'; data: MapSlotMarker }
		| { type: 'roster'; data: MapRosterSpawn }
		| { type: 'spot'; data: MapSpotMarker }
		| { type: 'object'; data: MapObjectMarker }
		| { type: 'tile'; x: number; y: number; terrainId: number; scriptVal: number }
		| null;

	interface Props {
		map: MapDataPayload;
		terrainsById: Map<number, TrsTerrain>;
		itemsById: Map<number, TrsItem>;
		charsById?: Map<number, Character>;
		showGrid?: boolean;
		showPlacements?: boolean;
		showSpots?: boolean;
		showObjects?: boolean;
		selected?: SelectedSelection;
		onSelect?: (sel: SelectedSelection) => void;
	}

	let {
		map,
		terrainsById,
		itemsById,
		charsById = new Map<number, Character>(),
		showGrid = true,
		showPlacements = true,
		showSpots = true,
		showObjects = false,
		selected = null,
		onSelect
	}: Props = $props();

	let viewportEl = $state<HTMLDivElement | null>(null);
	let scale = $state(1.25);
	let panX = $state(16);
	let panY = $state(16);
	let isDragging = $state(false);
	let dragMoved = $state(false);
	let dragStartX = 0;
	let dragStartY = 0;
	let panStartX = 0;
	let panStartY = 0;

	let hoverTile = $state<{ x: number; y: number; terrainId: number; scriptVal: number } | null>(null);

	let tileW = $derived(map.tilesX > 0 ? map.pixelWidth / map.tilesX : 24);
	let tileH = $derived(map.tilesY > 0 ? map.pixelHeight / map.tilesY : 20);

	// Fit map cleanly inside viewport whenever mapId changes
	$effect(() => {
		void map.mapId;
		fitToViewport();
		hoverTile = null;
	});

	export function fitToViewport() {
		if (!viewportEl) {
			scale = 1.25;
			panX = 16;
			panY = 16;
			return;
		}
		const rect = viewportEl.getBoundingClientRect();
		if (rect.width <= 0 || rect.height <= 0) return;
		const sx = (rect.width - 32) / map.pixelWidth;
		const sy = (rect.height - 32) / map.pixelHeight;
		const nextScale = Math.max(0.5, Math.min(3, Math.min(sx, sy)));
		scale = Number(nextScale.toFixed(2));
		panX = Math.round((rect.width - map.pixelWidth * scale) / 2);
		panY = Math.round((rect.height - map.pixelHeight * scale) / 2);
	}

	function zoomBy(delta: number) {
		if (!viewportEl) {
			scale = Math.max(0.4, Math.min(5, Number((scale + delta).toFixed(2))));
			return;
		}
		const rect = viewportEl.getBoundingClientRect();
		const cx = rect.width / 2;
		const cy = rect.height / 2;
		zoomAt(cx, cy, scale + delta);
	}

	function zoomAt(clientLocalX: number, clientLocalY: number, nextScaleRaw: number) {
		const nextScale = Math.max(0.4, Math.min(5, Number(nextScaleRaw.toFixed(2))));
		if (nextScale === scale) return;
		const worldX = (clientLocalX - panX) / scale;
		const worldY = (clientLocalY - panY) / scale;
		scale = nextScale;
		panX = Math.round(clientLocalX - worldX * nextScale);
		panY = Math.round(clientLocalY - worldY * nextScale);
	}

	function handleWheel(e: WheelEvent) {
		e.preventDefault();
		if (!viewportEl) return;
		const rect = viewportEl.getBoundingClientRect();
		const lx = e.clientX - rect.left;
		const ly = e.clientY - rect.top;
		const factor = e.deltaY < 0 ? 1.15 : 0.87;
		zoomAt(lx, ly, scale * factor);
	}

	function handlePointerDown(e: PointerEvent) {
		if (e.button !== 0) return;
		isDragging = true;
		dragMoved = false;
		dragStartX = e.clientX;
		dragStartY = e.clientY;
		panStartX = panX;
		panStartY = panY;
	}

	function handlePointerMove(e: PointerEvent) {
		if (viewportEl) {
			const rect = viewportEl.getBoundingClientRect();
			const wx = (e.clientX - rect.left - panX) / scale;
			const wy = (e.clientY - rect.top - panY) / scale;
			const tx = Math.floor(wx / tileW);
			const ty = Math.floor(wy / tileH);
			if (tx >= 0 && ty >= 0 && tx < map.tilesX && ty < map.tilesY) {
				const idx = ty * map.tilesX + tx;
				hoverTile = {
					x: tx,
					y: ty,
					terrainId: map.terrainGrid[idx] ?? 0,
					scriptVal: map.scriptRegion?.[idx] ?? 0
				};
			} else {
				hoverTile = null;
			}
		}

		if (!isDragging) return;
		const dx = e.clientX - dragStartX;
		const dy = e.clientY - dragStartY;
		if (!dragMoved && (Math.abs(dx) > 3 || Math.abs(dy) > 3)) {
			dragMoved = true;
			try {
				(e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
			} catch {
				// Ignore if pointer already released
			}
		}
		if (dragMoved) {
			panX = panStartX + dx;
			panY = panStartY + dy;
		}
	}

	function handlePointerUp(e: PointerEvent) {
		if (!isDragging) return;
		isDragging = false;
		try {
			(e.currentTarget as HTMLElement).releasePointerCapture(e.pointerId);
		} catch {
			// Ignore if not captured
		}
		const targetEl = e.target as Element | null;
		if (!dragMoved && hoverTile && !targetEl?.closest?.('[role="button"]')) {
			onSelect?.({ type: 'tile', ...hoverTile });
		}
	}

	let flatSlots = $derived.by<MapSlotMarker[]>(() => {
		const out: MapSlotMarker[] = [];
		for (const g of map.placementGroups ?? []) {
			for (const s of g.slots ?? []) {
				out.push({
					groupIndex: g.groupIndex,
					role: g.role,
					slotIndex: s.slotIndex,
					flag: s.flag,
					x: s.x,
					y: s.y
				});
			}
		}
		return out;
	});

	let mergedSpots = $derived.by<MapSpotMarker[]>(() => {
		const byCoord = new Map<string, MapSpotMarker>();
		for (const raw of map.interactiveSpots ?? []) {
			const x = Number(raw.x ?? 0);
			const y = Number(raw.y ?? 0);
			const key = `${x},${y}`;
			byCoord.set(key, {
				x,
				y,
				terrainId: raw.terrainId as number | undefined,
				spotCode: raw.spotCode as number | undefined,
				kind: String(raw.kind ?? 'Spot'),
				eventType: raw.eventType as number | undefined,
				itemId: raw.itemId as number | undefined,
				eventSceneId: raw.eventSceneId as number | undefined,
				shopId: (raw.shopId as number | null | undefined) ?? null,
				dialogueFileId: (raw.dialogueFileId as string | null | undefined) ?? null,
				verifiedSceneId: (raw.verifiedSceneId as number | null | undefined) ?? null,
				verifiedSceneIds: (raw.verifiedSceneIds as number[] | null | undefined) ?? null,
				itemName: (raw.itemName as LocalizedText | null | undefined) ?? null,
				source: 'spot'
			});
		}
		for (const raw of map.spotEvents ?? []) {
			const x = Number(raw.x ?? 0);
			const y = Number(raw.y ?? 0);
			const key = `${x},${y}`;
			const existing = byCoord.get(key);
			byCoord.set(key, {
				...existing,
				x,
				y,
				spotCode: (raw.spotCode as number | undefined) ?? existing?.spotCode,
				kind: String(raw.kind ?? existing?.kind ?? 'Event'),
				eventType: (raw.eventType as number | undefined) ?? existing?.eventType,
				itemId: (raw.itemId as number | undefined) || existing?.itemId,
				sceneId: raw.sceneId as number | undefined,
				eventSceneId: existing?.eventSceneId ?? (raw.sceneId as number | undefined),
				shopId: (raw.shopId as number | null | undefined) ?? existing?.shopId ?? null,
				dialogueFileId:
					(raw.dialogueFileId as string | null | undefined) ?? existing?.dialogueFileId ?? null,
				verifiedSceneId:
					(raw.verifiedSceneId as number | null | undefined) ??
					existing?.verifiedSceneId ??
					null,
				verifiedSceneIds:
					(raw.verifiedSceneIds as number[] | null | undefined) ??
					existing?.verifiedSceneIds ??
					null,
				itemName: (raw.itemName as LocalizedText | null | undefined) ?? existing?.itemName ?? null,
				source: 'event'
			});
		}
		return [...byCoord.values()];
	});

	let coordRosterSpawns = $derived.by<MapRosterSpawn[]>(() => {
		return (map.rosters ?? []).filter((r) => r.x != null && r.y != null);
	});

	function factionMarkerStyle(faction?: 'player' | 'npc' | 'enemy'): {
		fill: string;
		stroke: string;
		tag: string;
	} {
		if (faction === 'player') return { fill: '#2563eb', stroke: '#ffffff', tag: 'P' };
		if (faction === 'npc') return { fill: '#10b981', stroke: '#fde047', tag: 'N' };
		return { fill: '#dc2626', stroke: '#ffffff', tag: 'E' };
	}

	function slotMarkerStyle(slot: MapSlotMarker): {
		shape: 'circle' | 'rect';
		fill: string;
		stroke: string;
		label: string;
		title: string;
	} {
		const role = slot.role;
		if (role === 'Ally' || slot.groupIndex <= 3) {
			return {
				shape: 'circle',
				fill: '#2563eb',
				stroke: '#ffffff',
				label: `A${slot.slotIndex + 1}`,
				title: `Player Deployment (G${slot.groupIndex} · Slot ${slot.slotIndex + 1}) at (${slot.x},${slot.y})`
			};
		}
		if (role === 'Npc') {
			return {
				shape: 'circle',
				fill: '#059669',
				stroke: '#fde047',
				label: `N${slot.slotIndex + 1}`,
				title: `NPC / Neutral Placement (G${slot.groupIndex} · Slot ${slot.slotIndex + 1}) at (${slot.x},${slot.y})`
			};
		}
		if (role === 'PlayerEntry' || slot.groupIndex === 12) {
			return {
				shape: 'rect',
				fill: '#0284c7',
				stroke: '#e0f2fe',
				label: 'IN',
				title: `Player Army Entry Point (G12) at (${slot.x},${slot.y}) — Allies march onto map from here`
			};
		}
		if (role === 'EscapeExit' || slot.groupIndex === 13) {
			return {
				shape: 'rect',
				fill: '#d97706',
				stroke: '#fef3c7',
				label: 'ESC',
				title: `Enemy Escape / Exit Tile (G13) at (${slot.x},${slot.y})`
			};
		}
		return {
			shape: 'circle',
			fill: '#b91c1c',
			stroke: '#ffffff',
			label: `G${slot.groupIndex}`,
			title: `Enemy Placement (G${slot.groupIndex} · Slot ${slot.slotIndex + 1}) at (${slot.x},${slot.y})`
		};
	}

	let objectMarkers = $derived.by<MapObjectMarker[]>(() =>
		(map.objects ?? []).map((o) => ({
			index: Number(o.index ?? 0),
			type: Number(o.type ?? 0),
			id: Number(o.id ?? 0),
			x: Number(o.x ?? 0),
			y: Number(o.y ?? 0),
			width: Number(o.width ?? tileW),
			height: Number(o.height ?? tileH),
			isChestOrHouseOverlay: Boolean(o.isChestOrHouseOverlay)
		}))
	);

	function spotColor(kind?: string): { fill: string; stroke: string; tag: string } {
		const k = (kind ?? '').toLowerCase();
		if (k.includes('weapon') || k.includes('armory')) {
			return { fill: '#dc2626', stroke: '#fef2f2', tag: 'W' };
		}
		if (k.includes('item') || k.includes('vendor') || k.includes('shop')) {
			return { fill: '#0284c7', stroke: '#f0f9ff', tag: 'S' };
		}
		if (k.includes('chest')) {
			return { fill: '#d97706', stroke: '#fffbeb', tag: 'C' };
		}
		if (k.includes('house') || k.includes('village')) {
			return { fill: '#16a34a', stroke: '#f0fdf4', tag: 'H' };
		}
		if (k.includes('arena')) {
			return { fill: '#9333ea', stroke: '#faf5ff', tag: 'A' };
		}
		return { fill: '#c9962e', stroke: '#1e1b18', tag: 'E' };
	}

	let hoveredTerrain = $derived(
		hoverTile ? terrainsById.get(hoverTile.terrainId) ?? null : null
	);
</script>

<div class="flex flex-col overflow-hidden rounded-xl border border-trs-border bg-trs-surface shadow-xs">
	<!-- Canvas Toolbar -->
	<div
		class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt/80 px-3 py-2 text-xs"
	>
		<div class="flex flex-wrap items-center gap-2">
			<span class="font-mono font-bold text-trs-heading">{map.mapId}</span>
			<span class="text-trs-muted">
				{map.tilesX}×{map.tilesY} tiles ({map.pixelWidth}×{map.pixelHeight}px)
			</span>
			{#if hoverTile}
				<span
					class="inline-flex items-center gap-1.5 rounded-md border border-trs-border bg-trs-surface px-2 py-0.5 font-medium text-trs-ink"
				>
					<span class="font-mono text-trs-gold">({hoverTile.x}, {hoverTile.y})</span>
					<span>
						{hoveredTerrain ? loc(hoveredTerrain.name) : `Terrain #${hoverTile.terrainId}`}
					</span>
					{#if hoveredTerrain}
						<span class="text-trs-muted">
							AVO +{hoveredTerrain.avoid} · DEF +{hoveredTerrain.def}
						</span>
					{/if}
				</span>
			{/if}
		</div>

		<div class="flex items-center gap-1">
			<button
				type="button"
				onclick={() => zoomBy(-0.25)}
				aria-label="Zoom out"
				class="inline-flex items-center justify-center rounded-md border border-trs-border bg-trs-surface p-1.5 text-trs-ink hover:border-trs-gold"
			>
				<ZoomOut class="size-3.5" />
			</button>
			<span class="w-12 text-center font-mono text-xs font-semibold text-trs-ink">
				{Math.round(scale * 100)}%
			</span>
			<button
				type="button"
				onclick={() => zoomBy(0.25)}
				aria-label="Zoom in"
				class="inline-flex items-center justify-center rounded-md border border-trs-border bg-trs-surface p-1.5 text-trs-ink hover:border-trs-gold"
			>
				<ZoomIn class="size-3.5" />
			</button>
			<button
				type="button"
				onclick={fitToViewport}
				title="Fit map"
				aria-label="Fit map"
				class="inline-flex items-center justify-center rounded-md border border-trs-border bg-trs-surface p-1.5 text-trs-ink hover:border-trs-gold"
			>
				<Maximize2 class="size-3.5" />
			</button>
			<button
				type="button"
				onclick={() => {
					scale = 1;
					panX = 16;
					panY = 16;
				}}
				title="1:1 Pixel Zoom"
				aria-label="Reset zoom"
				class="inline-flex items-center justify-center rounded-md border border-trs-border bg-trs-surface p-1.5 text-trs-ink hover:border-trs-gold"
			>
				<RotateCcw class="size-3.5" />
			</button>
		</div>
	</div>

	<!-- Interactive Pan/Zoom Stage -->
	<div
		bind:this={viewportEl}
		role="region"
		aria-label="Interactive Chapter Map Viewport"
		onwheel={handleWheel}
		onpointerdown={handlePointerDown}
		onpointermove={handlePointerMove}
		onpointerup={handlePointerUp}
		onpointerleave={() => {
			hoverTile = null;
		}}
		class="relative h-[460px] w-full cursor-grab overflow-hidden bg-[#0e131e] select-none active:cursor-grabbing sm:h-[560px] lg:h-[620px]"
	>
		<div
			class="absolute top-0 left-0 origin-top-left will-change-transform"
			style="width: {map.pixelWidth}px; height: {map.pixelHeight}px; transform: translate3d({panX}px, {panY}px, 0) scale({scale});"
		>
			<img
				src={assetUrl(map.image)}
				alt={map.mapId}
				width={map.pixelWidth}
				height={map.pixelHeight}
				draggable="false"
				class="pixelated pointer-events-none block h-full w-full"
			/>

			<svg
				viewBox="0 0 {map.pixelWidth} {map.pixelHeight}"
				width={map.pixelWidth}
				height={map.pixelHeight}
				class="absolute inset-0 h-full w-full"
			>
				<!-- Optional Grid Lines -->
				{#if showGrid}
					<g stroke="rgba(255,255,255,0.16)" stroke-width="0.6" pointer-events="none">
						{#each Array.from({ length: map.tilesX + 1 }, (_, i) => i) as gx}
							<line x1={gx * tileW} y1="0" x2={gx * tileW} y2={map.pixelHeight} />
						{/each}
						{#each Array.from({ length: map.tilesY + 1 }, (_, i) => i) as gy}
							<line x1="0" y1={gy * tileH} x2={map.pixelWidth} y2={gy * tileH} />
						{/each}
					</g>
				{/if}

				<!-- Hovered Tile Highlight -->
				{#if hoverTile}
					<rect
						x={hoverTile.x * tileW}
						y={hoverTile.y * tileH}
						width={tileW}
						height={tileH}
						fill="rgba(229, 188, 91, 0.22)"
						stroke="#f2cf78"
						stroke-width="1.5"
						pointer-events="none"
					/>
				{/if}

				<!-- Map Objects Overlay -->
				{#if showObjects}
					{#each objectMarkers as obj}
						<rect
							x={obj.x}
							y={obj.y}
							width={Math.max(8, obj.width)}
							height={Math.max(8, obj.height)}
							fill={obj.isChestOrHouseOverlay
								? 'rgba(245, 158, 11, 0.24)'
								: 'rgba(148, 163, 184, 0.22)'}
							stroke={obj.isChestOrHouseOverlay ? '#fbbf24' : '#94a3b8'}
							stroke-width="1"
							class="cursor-pointer"
							role="button"
							tabindex="0"
							aria-label={`Object ${obj.id}`}
							onclick={(e) => {
								e.stopPropagation();
								onSelect?.({ type: 'object', data: obj });
							}}
							onkeydown={(e) => {
								if (e.key === 'Enter' || e.key === ' ') {
									e.stopPropagation();
									onSelect?.({ type: 'object', data: obj });
								}
							}}
						/>
					{/each}
				{/if}

				<!-- Interactive Spots & Spot Events -->
				{#if showSpots}
					{#each mergedSpots as spot}
						{@const style = spotColor(spot.kind)}
						{@const cx = (spot.x + 0.5) * tileW}
						{@const cy = (spot.y + 0.5) * tileH}
						{@const isSelected =
							selected?.type === 'spot' &&
							selected.data.x === spot.x &&
							selected.data.y === spot.y}
						<g
							class="cursor-pointer"
							role="button"
							tabindex="0"
							aria-label={`${spot.kind ?? 'Spot'} at ${spot.x},${spot.y}`}
							onclick={(e) => {
								e.stopPropagation();
								onSelect?.({ type: 'spot', data: spot });
							}}
							onkeydown={(e) => {
								if (e.key === 'Enter' || e.key === ' ') {
									e.stopPropagation();
									onSelect?.({ type: 'spot', data: spot });
								}
							}}
						>
							{#if isSelected}
								<circle cx={cx} cy={cy} r={tileW * 0.52} fill="none" stroke="#fde047" stroke-width="2" />
							{/if}
							<rect
								x={spot.x * tileW + 2}
								y={spot.y * tileH + 2}
								width={tileW - 4}
								height={tileH - 4}
								rx="3"
								fill={style.fill}
								fill-opacity="0.88"
								stroke={style.stroke}
								stroke-width="1.2"
							/>
							<text
								x={cx}
								y={cy + 3.5}
								text-anchor="middle"
								fill="#ffffff"
								font-size="9.5"
								font-weight="700"
								font-family="monospace"
								pointer-events="none"
							>
								{style.tag}
							</text>
							{#if spot.itemId && itemsById.get(spot.itemId)}
								<title>
									{spot.kind} ({spot.x},{spot.y}) — {loc(itemsById.get(spot.itemId)?.name)}
								</title>
							{:else}
								<title>{spot.kind} ({spot.x},{spot.y})</title>
							{/if}
						</g>
					{/each}
				{/if}

				<!-- Placement Group Slots -->
				{#if showPlacements}
					{#each flatSlots as slot}
						{@const sStyle = slotMarkerStyle(slot)}
						{@const cx = (slot.x + 0.5) * tileW}
						{@const cy = (slot.y + 0.5) * tileH}
						{@const isSelected =
							selected?.type === 'slot' &&
							selected.data.groupIndex === slot.groupIndex &&
							selected.data.slotIndex === slot.slotIndex}
						<g
							class="cursor-pointer"
							role="button"
							tabindex="0"
							aria-label={sStyle.title}
							onclick={(e) => {
								e.stopPropagation();
								onSelect?.({ type: 'slot', data: slot });
							}}
							onkeydown={(e) => {
								if (e.key === 'Enter' || e.key === ' ') {
									e.stopPropagation();
									onSelect?.({ type: 'slot', data: slot });
								}
							}}
						>
							{#if isSelected}
								<circle cx={cx} cy={cy} r={tileW * 0.48} fill="none" stroke="#fde047" stroke-width="2" />
							{/if}
							{#if sStyle.shape === 'rect'}
								{@const rw = Math.min(tileW, tileH) * 0.74}
								<rect
									x={cx - rw / 2}
									y={cy - rw / 2}
									width={rw}
									height={rw}
									rx="3"
									fill={sStyle.fill}
									fill-opacity="0.92"
									stroke={sStyle.stroke}
									stroke-width="1.3"
								/>
							{:else}
								<circle
									cx={cx}
									cy={cy}
									r={Math.min(tileW, tileH) * 0.34}
									fill={sStyle.fill}
									fill-opacity="0.88"
									stroke={sStyle.stroke}
									stroke-width="1.2"
								/>
							{/if}
							<text
								x={cx}
								y={cy + 3}
								text-anchor="middle"
								fill="#ffffff"
								font-size={sStyle.label.length >= 3 ? '6.5' : '7.5'}
								font-weight="700"
								font-family="monospace"
								pointer-events="none"
							>
								{sStyle.label}
							</text>
							<title>{sStyle.title}</title>
						</g>
					{/each}

					<!-- Event / NPC / Faction Coordinate Spawns -->
					{#each coordRosterSpawns as rsp}
						{@const style = factionMarkerStyle(rsp.faction)}
						{@const cx = (Number(rsp.x) + 0.5) * tileW}
						{@const cy = (Number(rsp.y) + 0.5) * tileH}
						{@const ch = charsById.get(rsp.charId)}
						{@const isSelected =
							selected?.type === 'roster' &&
							selected.data.udataFile === rsp.udataFile &&
							selected.data.index === rsp.index &&
							selected.data.charId === rsp.charId}
						<g
							class="cursor-pointer"
							role="button"
							tabindex="0"
							aria-label={`${ch ? loc(ch.name) : `Char #${rsp.charId}`} (${rsp.faction ?? 'enemy'}) at ${rsp.x},${rsp.y}`}
							onclick={(e) => {
								e.stopPropagation();
								onSelect?.({ type: 'roster', data: rsp });
							}}
							onkeydown={(e) => {
								if (e.key === 'Enter' || e.key === ' ') {
									e.stopPropagation();
									onSelect?.({ type: 'roster', data: rsp });
								}
							}}
						>
							{#if isSelected}
								<circle cx={cx} cy={cy} r={tileW * 0.52} fill="none" stroke="#fde047" stroke-width="2.2" />
							{/if}
							<circle
								cx={cx}
								cy={cy}
								r={Math.min(tileW, tileH) * 0.38}
								fill={style.fill}
								fill-opacity="0.94"
								stroke={style.stroke}
								stroke-width="1.6"
							/>
							<text
								x={cx}
								y={cy + 3}
								text-anchor="middle"
								fill="#ffffff"
								font-size="8"
								font-weight="800"
								font-family="monospace"
								pointer-events="none"
							>
								{style.tag}
							</text>
							<title>
								{ch ? loc(ch.name) : `Char #${rsp.charId}`} (Lv {rsp.level} · {(rsp.faction ?? 'enemy').toUpperCase()}) ({rsp.x},{rsp.y}){rsp.spawnNote ? ` — ${rsp.spawnNote}` : ''}
							</title>
						</g>
					{/each}
				{/if}
			</svg>
		</div>

		<!-- Bottom Floating Terrain / Legend Pill -->
		<div
			class="pointer-events-none absolute right-3 bottom-3 left-3 flex flex-wrap items-center justify-between gap-2 text-[11px]"
		>
			<div
				class="flex flex-wrap items-center gap-2 rounded-lg border border-white/15 bg-slate-950/80 px-2.5 py-1.5 text-slate-200 backdrop-blur-xs"
			>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-full bg-blue-600 ring-1 ring-white"></span> Player
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-full bg-emerald-500 ring-1 ring-yellow-300"></span> NPC / Neutral
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-full bg-red-600 ring-1 ring-white"></span> Enemy
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-sky-600 ring-1 ring-sky-100"></span> Entry (IN)
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-amber-600 ring-1 ring-amber-100"></span> Exit (ESC)
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-red-600"></span> Armory (W)
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-sky-600"></span> Shop (S)
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-emerald-600"></span> House (H)
				</span>
				<span class="inline-flex items-center gap-1">
					<span class="size-2.5 rounded-xs bg-amber-600"></span> Chest (C)
				</span>
			</div>
			<div
				class="rounded-lg border border-white/15 bg-slate-950/80 px-2.5 py-1 text-slate-300 backdrop-blur-xs"
			>
				Drag to pan · Scroll to zoom · Click tile or marker
			</div>
		</div>
	</div>
</div>
