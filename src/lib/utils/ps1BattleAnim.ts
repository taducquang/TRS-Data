import type { BattlePalettesData } from '$lib/types';

export interface TrackStep {
	flags: number;
	seqIndex: number;
	durationTicks: number;
	frameIndex: number;
	frameFlags: number;
	param?: number;
}

export interface TrackMotion {
	dx: number;
	durationTicks: number;
	velOrY: number;
	endOrEasing: number;
}

export interface AnimTrack {
	trackIndex: number;
	active: boolean;
	anchorX: number;
	anchorY: number;
	stepCount?: number;
	steps: TrackStep[];
	motions?: TrackMotion[];
}

export interface AnimScript {
	name: string;
	action: string;
	totalDurationTicks: number;
	chainedScripts?: string | number[];
	tracks: AnimTrack[];
}

export interface BattleUnitBset {
	anchorX?: number;
	pivotX?: number;
	pivotY?: number;
	basFrameCount?: number;
	maxTileId?: number;
	totalFrameCount?: number;
}

export interface BattleAnimJson {
	unitId: string;
	frameWidth: number;
	frameHeight: number;
	cols: number;
	rows: number;
	frameCount: number;
	bset?: BattleUnitBset;
	scripts: Record<string, AnimScript>;
}

const u16ArrayCache = new Map<string, Uint16Array>();
const recoloredSheetCache = new Map<string, HTMLCanvasElement>();
const footprintCache = new Map<string, SpriteFootprint>();

export interface SpriteFootprint {
	footOffsetY: number;
	shadowOffsetX: number;
	shadowRadiusX: number;
	spriteHeight: number;
	isFloating: boolean;
}

export interface ScriptSignal {
	impact: boolean;
	flash: boolean;
	dim: boolean;
	sfx: boolean;
	shake: boolean;
}

/**
 * Decode a base64 string of little-endian uint16 PS1 ABGR1555 palette colors.
 */
export function decodeBase64U16(b64: string): Uint16Array {
	const cached = u16ArrayCache.get(b64);
	if (cached) return cached;
	const bin = atob(b64);
	const len = Math.floor(bin.length / 2);
	const out = new Uint16Array(len);
	for (let i = 0; i < len; i++) {
		const lo = bin.charCodeAt(i * 2);
		const hi = bin.charCodeAt(i * 2 + 1);
		out[i] = lo | (hi << 8);
	}
	u16ArrayCache.set(b64, out);
	return out;
}

/**
 * Convert a PS1 ABGR1555 value to exact WebP/PNG floor-quantized RGB tuple.
 * Matches TRS.Extractor TimImage.Abgr1555ToRgba: (channel5 * 255) / 31 truncated.
 */
export function abgr1555ToRgbFloor(c15: number): [number, number, number] {
	return [
		Math.floor(((c15 & 0x1f) * 255) / 31),
		Math.floor((((c15 >> 5) & 0x1f) * 255) / 31),
		Math.floor((((c15 >> 10) & 0x1f) * 255) / 31)
	];
}

/**
 * Pack an RGB triplet into a 24-bit integer key for O(1) Uint32Array LUT lookup.
 */
function rgbKey(r: number, g: number, b: number): number {
	return (r << 16) | (g << 8) | b;
}

/**
 * Recolor a battle sprite sheet with a character's PS1 UPAL palette (indices 0..207).
 * Returns the original HTMLImageElement if upalId is 0 or palette data is unavailable.
 */
export function getRecoloredSpriteSource(
	img: HTMLImageElement,
	buId: string,
	upalId: number,
	palettes: BattlePalettesData | null | undefined
): HTMLImageElement | HTMLCanvasElement {
	if (!upalId || upalId <= 0 || !palettes) return img;
	const baseB64 = palettes.buCluts?.[buId];
	const upalB64 = palettes.upals?.[String(upalId)];
	if (!baseB64 || !upalB64) return img;

	const cacheKey = `${buId}:${upalId}`;
	const cached = recoloredSheetCache.get(cacheKey);
	if (cached) return cached;

	const base = decodeBase64U16(baseB64);
	const upal = decodeBase64U16(upalB64);
	const limit = Math.min(208, base.length, upal.length);

	// Build RGB->RGB replacement map. If multiple CLUT indices share an RGB,
	// prefer slots where UPAL actually alters the color.
	const map = new Map<number, [number, number, number]>();
	for (let i = 0; i < limit; i++) {
		const b15 = base[i];
		if (b15 === 0) continue;
		const u15 = upal[i];
		const [sr, sg, sb] = abgr1555ToRgbFloor(b15);
		const [dr, dg, db] = u15 !== 0 ? abgr1555ToRgbFloor(u15) : [sr, sg, sb];
		const sk = rgbKey(sr, sg, sb);
		const prev = map.get(sk);
		if (!prev || (prev[0] === sr && prev[1] === sg && prev[2] === sb && (dr !== sr || dg !== sg || db !== sb))) {
			map.set(sk, [dr, dg, db]);
		}
	}

	const canvas = document.createElement('canvas');
	canvas.width = img.naturalWidth || img.width;
	canvas.height = img.naturalHeight || img.height;
	const ctx = canvas.getContext('2d');
	if (!ctx) return img;

	ctx.drawImage(img, 0, 0);
	const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
	const data = imageData.data;
	for (let p = 0; p < data.length; p += 4) {
		if (data[p + 3] === 0) continue;
		const dst = map.get(rgbKey(data[p], data[p + 1], data[p + 2]));
		if (dst) {
			data[p] = dst[0];
			data[p + 1] = dst[1];
			data[p + 2] = dst[2];
		}
	}
	ctx.putImageData(imageData, 0, 0);
	recoloredSheetCache.set(cacheKey, canvas);
	return canvas;
}

/**
 * Decode PS1 4-byte chained M2_* script indices at script + 0x4A4.
 */
export function getChainedScriptNames(script: AnimScript | null | undefined): string[] {
	const raw = script?.chainedScripts;
	if (!raw) return [];
	const bytes: number[] = [];
	if (typeof raw === 'string') {
		try {
			const bin = atob(raw);
			for (let i = 0; i < bin.length; i++) bytes.push(bin.charCodeAt(i));
		} catch {
			return [];
		}
	} else if (Array.isArray(raw)) {
		for (const v of raw) bytes.push(Number(v) || 0);
	}
	const out: string[] = [];
	for (const b of bytes) {
		if (b > 0) {
			const name = `M2_${b - 1}`;
			if (!out.includes(name)) out.push(name);
		}
	}
	return out;
}

/**
 * Convert unsigned byte to signed int8 (-128..127), matching PS1 lbu+sra.
 */
function toSigned8(v: number): number {
	const b = v & 0xff;
	return b >= 128 ? b - 256 : b;
}

/**
 * Compute linear / Catmull-Rom spline evaluation matching PS1 b_func_8014EEB8 & b_func_8014EB2C.
 */
export function evaluateMotionAtTick(
	motions: TrackMotion[] | undefined,
	tick: number
): { dx: number; dy: number; rotRad: number } {
	if (!motions || motions.length === 0) {
		return { dx: 0, dy: 0, rotRad: 0 };
	}
	if (motions.length < 4) {
		const m0 = motions[0];
		return {
			dx: m0.dx || 0,
			dy: m0.durationTicks || 0,
			rotRad: ((m0.velOrY || 0) * Math.PI * 2) / 4096
		};
	}

	let idx = 0;
	let acc = 0;
	const maxIdx = Math.max(0, motions.length - 1);
	const stepsToRun = Math.max(0, Math.floor(tick));
	for (let t = 0; t < stepsToRun; t++) {
		const rate = Math.abs(motions[idx]?.endOrEasing || 3276) || 3276;
		acc += rate;
		while (acc > 0x7fff && idx < maxIdx) {
			acc -= 0x7fff;
			idx += 1;
		}
		if (idx >= maxIdx) {
			acc = 0;
			break;
		}
	}

	const u = Math.min(1, Math.max(0, acc / 32768));
	const p0 = motions[Math.max(0, idx - 1)];
	const p1 = motions[idx];
	const p2 = motions[Math.min(maxIdx, idx + 1)];
	const p3 = motions[Math.min(maxIdx, idx + 2)];

	const catmull = (a: number, b: number, c: number, d: number, t: number): number => {
		const t2 = t * t;
		const t3 = t2 * t;
		return (
			0.5 *
			(2 * b +
				(-a + c) * t +
				(2 * a - 5 * b + 4 * c - d) * t2 +
				(-a + 3 * b - 3 * c + d) * t3)
		);
	};

	const dx = catmull(p0.dx, p1.dx, p2.dx, p3.dx, u);
	const dy = catmull(p0.durationTicks, p1.durationTicks, p2.durationTicks, p3.durationTicks, u);
	const rot = p1.velOrY + (p2.velOrY - p1.velOrY) * u;
	return {
		dx,
		dy,
		rotRad: (rot * Math.PI * 2) / 4096
	};
}

/**
 * Resolve active step of a PS1 battle track at tick, matching b_func_8014EBFC:
 * - seqIndex === 0 holds the current step (rather than wrapping endlessly).
 * - seqIndex >= 1 transitions to stepIndex = seqIndex - 1; >= steps.length hides track.
 */
export function resolvePs1StepAtTick(
	tr: AnimTrack,
	tick: number
): TrackStep | null {
	if (!tr.active || !tr.steps?.length) return null;
	let stepIdx = 0;
	let rem = Math.max(0, Math.floor(tick));
	// Safety cap avoids infinite cycle on self-looping steps (e.g. M0_0 T0 seq=1)
	let safety = 0;
	while (safety++ < 512) {
		const st = tr.steps[stepIdx];
		if (!st) return null;
		const dur = st.durationTicks > 0 ? st.durationTicks : st.seqIndex === 0 ? 1 : 0;
		if (st.seqIndex === 0) {
			return st;
		}
		if (rem < dur) {
			return st;
		}
		rem -= dur;
		const nextIdx = st.seqIndex - 1;
		if (nextIdx >= tr.steps.length) {
			return null;
		}
		if (nextIdx === stepIdx) {
			return st;
		}
		stepIdx = nextIdx;
	}
	return tr.steps[stepIdx] ?? tr.steps[0] ?? null;
}

/**
 * Inspect PS1 b_func_8014EBFC step frameFlags at the given tick for battle VFX/SFX triggers.
 */
export function getScriptSignalAtTick(
	animJson: BattleAnimJson | null | undefined,
	scriptName: string,
	tick: number
): ScriptSignal {
	const out: ScriptSignal = { impact: false, flash: false, dim: false, sfx: false, shake: false };
	const sc = animJson?.scripts?.[scriptName];
	if (!sc) return out;
	const evalTick = Math.max(0, Math.floor(tick));
	for (const tr of sc.tracks ?? []) {
		if (!tr.active || !tr.steps?.length) continue;
		const st = resolvePs1StepAtTick(tr, evalTick);
		if (!st) continue;
		const ff = st.frameFlags || 0;
		if (ff & 0x01) out.impact = true;
		if (ff & 0x02) out.flash = true;
		if (ff & 0x10) out.dim = true;
		if (ff & 0x20) out.sfx = true;
		if (ff & 0x40) out.shake = true;
	}
	return out;
}

/**
 * Return horizontal PS1 Track 0 spline motion offset at tick (for shadow tracking).
 */
export function getScriptActiveMotionDx(
	animJson: BattleAnimJson | null | undefined,
	scriptName: string,
	tick: number,
	loop = false
): number {
	const sc = animJson?.scripts?.[scriptName] ?? animJson?.scripts?.['M0_0'];
	if (!sc) return 0;
	const totalDur = getScriptDurationTicks(animJson, sc.name || scriptName);
	const evalTick = loop ? ((Math.floor(tick) % totalDur) + totalDur) % totalDur : Math.max(0, Math.floor(tick));
	const primary = (sc.tracks ?? []).find((t) => t.active && t.steps?.length);
	if (!primary?.motions?.length) return 0;
	return evaluateMotionAtTick(primary.motions, evalTick).dx;
}

/**
 * Measure exact rendered pixel footprint of M0_0 frame 0 so units stand on the true ground plane
 * and cast accurately centered shadows matching their stance width.
 */
export function measureSpriteFootprint(
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	animJson: BattleAnimJson | null | undefined,
	buId: string
): SpriteFootprint {
	const cached = footprintCache.get(buId);
	if (cached) return cached;

	const fw = animJson?.frameWidth ?? 128;
	const fh = animJson?.frameHeight ?? 128;
	const cols = animJson?.cols ?? 8;
	const pivY = animJson?.bset?.pivotY ?? 64;
	const fallback: SpriteFootprint = {
		footOffsetY: pivY >= 86 ? 46 : 34,
		shadowOffsetX: 0,
		shadowRadiusX: pivY >= 86 ? 30 : 18,
		spriteHeight: 72,
		isFloating: pivY >= 120
	};

	if (typeof document === 'undefined' || !animJson?.scripts?.['M0_0']) {
		return fallback;
	}

	const size = 192;
	const origin = size / 2;
	const c = document.createElement('canvas');
	c.width = size;
	c.height = size;
	const cctx = c.getContext('2d');
	if (!cctx) return fallback;

	const sc = animJson.scripts['M0_0'];
	const active = [...(sc.tracks ?? [])].filter((t) => t.active && t.steps?.length);
	active.sort((a, b) => {
		const za = a.stepCount ?? 0;
		const zb = b.stepCount ?? 0;
		if (zb !== za) return zb - za;
		return b.trackIndex - a.trackIndex;
	});

	let drewAny = false;
	for (const tr of active) {
		const st = resolvePs1StepAtTick(tr, 0) ?? tr.steps.find((s) => (s.flags & 0x01) !== 0);
		if (!st || (st.flags & 0x01) === 0) continue;
		const fi = st.frameIndex;
		if (fi < 0 || fi >= (animJson.frameCount ?? 98)) continue;
		const sx = (fi % cols) * fw;
		const sy = Math.floor(fi / cols) * fh;
		const ax = toSigned8(tr.anchorX);
		const ay = toSigned8(tr.anchorY);
		cctx.drawImage(sheetSource, sx, sy, fw, fh, origin - ax, origin - ay, fw, fh);
		drewAny = true;
	}
	if (!drewAny) {
		footprintCache.set(buId, fallback);
		return fallback;
	}

	const imgData = cctx.getImageData(0, 0, size, size).data;
	let minY = size;
	let maxY = -1;
	let minXAll = size;
	let maxXAll = -1;
	for (let y = 0; y < size; y++) {
		for (let x = 0; x < size; x++) {
			if (imgData[(y * size + x) * 4 + 3] > 24) {
				if (y < minY) minY = y;
				if (y > maxY) maxY = y;
				if (x < minXAll) minXAll = x;
				if (x > maxXAll) maxXAll = x;
			}
		}
	}
	if (maxY < 0) {
		footprintCache.set(buId, fallback);
		return fallback;
	}

	// Scan the lower body/boots region to avoid wide spears/capes skewing the ground shadow center
	const lowerThresholdY = maxY - Math.max(10, Math.round((maxY - minY) * 0.35));
	let minXLow = size;
	let maxXLow = -1;
	for (let y = lowerThresholdY; y <= maxY; y++) {
		for (let x = 0; x < size; x++) {
			if (imgData[(y * size + x) * 4 + 3] > 24) {
				if (x < minXLow) minXLow = x;
				if (x > maxXLow) maxXLow = x;
			}
		}
	}
	const sMinX = maxXLow >= minXLow ? minXLow : minXAll;
	const sMaxX = maxXLow >= minXLow ? maxXLow : maxXAll;
	const spriteHeight = Math.max(24, maxY - minY + 1);
	const isFloating = pivY >= 120 || spriteHeight >= 112;

	const result: SpriteFootprint = {
		footOffsetY: maxY - origin,
		shadowOffsetX: Math.round((sMinX + sMaxX) / 2 - origin),
		shadowRadiusX: Math.max(13, Math.min(36, Math.round(((sMaxX - sMinX + 1) * 0.44)))),
		spriteHeight,
		isFloating
	};
	footprintCache.set(buId, result);
	return result;
}

/**
 * Compute effective script playback duration in PS1 30fps ticks.
 */
export function getScriptDurationTicks(animJson: BattleAnimJson | null | undefined, scriptName: string): number {
	const sc = animJson?.scripts?.[scriptName];
	if (!sc) return 28;
	if (sc.totalDurationTicks && sc.totalDurationTicks > 0) {
		return sc.totalDurationTicks;
	}
	const maxTr = Math.max(
		1,
		...(sc.tracks ?? [])
			.filter((t) => t.active)
			.map((t) => t.steps.reduce((acc, s) => acc + Math.max(1, s.durationTicks || 1), 0))
	);
	return Math.max(1, maxTr);
}

export interface DrawBattleScriptOptions {
	flipX?: boolean;
	alpha?: number;
	filter?: string;
	includeChained?: boolean;
	loop?: boolean;
	overrideOriginYOffset?: number;
}

interface ResolvedRenderStep {
	track: AnimTrack;
	step: TrackStep;
	zOrder: number;
	chainOrder: number;
	motTick: number;
}

/**
 * Find a guaranteed visible step for a base body track when an animation step hides or ends,
 * preventing single-frame fighter disappearance.
 */
function findFallbackVisibleStep(tr: AnimTrack, tick: number): TrackStep | null {
	if (!tr.steps?.length) return null;
	// First walk back from steps around tick, preferring the most recent visible frame
	const vis = tr.steps.filter((s) => (s.flags & 0x01) !== 0 && s.frameIndex >= 0);
	if (vis.length === 0) return null;
	return vis[Math.min(vis.length - 1, Math.max(0, Math.floor(tick / 4)))] ?? vis[vis.length - 1];
}

/**
 * Render a PS1 battle animation script (and its chained M2_* overlays) at `tick`
 * with exact PS1 anchor subtraction (-anchorX, -anchorY), LIFO Z-order sorting,
 * H/V step flips (flags & 0x40 / 0x80), scale (flags & 0x08), and blending.
 */
export function drawPs1BattleScript(
	ctx: CanvasRenderingContext2D,
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	animJson: BattleAnimJson | null | undefined,
	scriptName: string,
	tick: number,
	originX: number,
	originY: number,
	opts: DrawBattleScriptOptions = {}
): void {
	const fw = animJson?.frameWidth ?? 128;
	const fh = animJson?.frameHeight ?? 128;
	const cols = animJson?.cols ?? 8;
	const frameCount = animJson?.frameCount ?? 98;
	const flipX = Boolean(opts.flipX);
	const baseAlpha = opts.alpha ?? 1;
	const includeChained = opts.includeChained ?? true;

	const script = animJson?.scripts?.[scriptName] ?? animJson?.scripts?.['M0_0'];
	if (!script) {
		ctx.save();
		ctx.globalAlpha = baseAlpha;
		if (opts.filter) ctx.filter = opts.filter;
		ctx.translate(Math.round(originX), Math.round(originY));
		if (flipX) ctx.scale(-1, 1);
		ctx.drawImage(sheetSource, 0, 0, fw, fh, -64, -84, fw, fh);
		ctx.restore();
		return;
	}

	const totalDur = getScriptDurationTicks(animJson, script.name || scriptName);
	const evalTick = opts.loop
		? ((Math.floor(tick) % totalDur) + totalDur) % totalDur
		: Math.max(0, Math.floor(tick));

	const resolved: ResolvedRenderStep[] = [];
	let baseVisibleCount = 0;

	for (const tr of script.tracks ?? []) {
		if (!tr.active || !tr.steps?.length) continue;
		const st = resolvePs1StepAtTick(tr, evalTick);
		if (st && (st.flags & 0x01) !== 0 && st.frameIndex >= 0 && st.frameIndex < frameCount) {
			resolved.push({
				track: tr,
				step: st,
				zOrder: tr.stepCount ?? 0,
				chainOrder: 0,
				motTick: evalTick
			});
			baseVisibleCount += 1;
		}
	}

	// Never let a unit disappear for a frame due to end-of-script or blank track transitions
	if (baseVisibleCount === 0) {
		const idleScript = animJson?.scripts?.['M0_0'];
		let restored = false;
		if (idleScript) {
			for (const tr of idleScript.tracks ?? []) {
				if (!tr.active || !tr.steps?.length) continue;
				const st = resolvePs1StepAtTick(tr, 0) ?? findFallbackVisibleStep(tr, 0);
				if (st && st.frameIndex >= 0 && st.frameIndex < frameCount) {
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: 0,
						motTick: 0
					});
					restored = true;
				}
			}
		}
		if (!restored) {
			for (const tr of script.tracks ?? []) {
				if (!tr.active || !tr.steps?.length) continue;
				const st = findFallbackVisibleStep(tr, evalTick);
				if (st && st.frameIndex < frameCount) {
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: 0,
						motTick: evalTick
					});
				}
			}
		}
	}

	if (includeChained && animJson?.scripts) {
		const chained = getChainedScriptNames(script);
		chained.forEach((cName, cIdx) => {
			const cScript = animJson.scripts[cName];
			if (!cScript) return;
			for (const tr of cScript.tracks ?? []) {
				if (!tr.active || !tr.steps?.length) continue;
				const st = resolvePs1StepAtTick(tr, evalTick);
				if (st && (st.flags & 0x01) !== 0 && st.frameIndex >= 0 && st.frameIndex < frameCount) {
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: cIdx + 1,
						motTick: evalTick
					});
				}
			}
		});
	}

	// PS1 ClearOTagR + LIFO AddPrim draw order: higher zOrder renders behind lower zOrder;
	// at equal zOrder, higher chainOrder / higher trackIndex renders first (behind Track 0).
	resolved.sort((a, b) => {
		if (b.zOrder !== a.zOrder) return b.zOrder - a.zOrder;
		if (b.chainOrder !== a.chainOrder) return b.chainOrder - a.chainOrder;
		return b.track.trackIndex - a.track.trackIndex;
	});

	for (const { track, step: st, motTick } of resolved) {
		const frameIdx = st.frameIndex;
		const col = frameIdx % cols;
		const row = Math.floor(frameIdx / cols);
		const sx = col * fw;
		const sy = row * fh;

		const mot = evaluateMotionAtTick(track.motions, motTick);
		const ax = toSigned8(track.anchorX);
		const ay = toSigned8(track.anchorY);
		const scale = st.flags & 0x08 && st.param ? Math.max(0.15, st.param / 4096) : 1;
		const hFlipStep = Boolean(st.flags & 0x40);
		const vFlipStep = Boolean(st.flags & 0x80);
		const isSemi = Boolean(st.flags & 0x04);
		const isAdditive = Boolean(st.flags & 0x10);

		ctx.save();
		ctx.globalAlpha = isSemi ? baseAlpha * 0.65 : baseAlpha;
		if (isSemi && isAdditive) {
			ctx.globalCompositeOperation = 'lighter';
		}
		if (opts.filter) ctx.filter = opts.filter;

		ctx.translate(Math.round(originX), Math.round(originY + (opts.overrideOriginYOffset ?? 0)));
		if (flipX) ctx.scale(-1, 1);
		if (mot.dx !== 0 || mot.dy !== 0) {
			ctx.translate(mot.dx, -mot.dy);
		}
		if (mot.rotRad !== 0) {
			ctx.rotate(mot.rotRad);
		}
		if (scale !== 1) {
			ctx.scale(scale, scale);
		}
		if (hFlipStep || vFlipStep) {
			ctx.scale(hFlipStep ? -1 : 1, vFlipStep ? -1 : 1);
		}

		ctx.drawImage(sheetSource, sx, sy, fw, fh, -ax, -ay, fw, fh);
		ctx.restore();
	}
}
