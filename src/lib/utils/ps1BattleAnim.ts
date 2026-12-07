import type { BattlePalettesData } from '$lib/types';

export interface TrackStep {
	flags: number;
	seqIndex: number;
	nextStep?: number;
	durationTicks: number;
	u3?: number;
	u4?: number;
	u5?: number;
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
	loopMotion?: number;
	splineMode?: number;
	motionCount?: number;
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
	flags?: number;
	startX?: number;
	startY?: number;
	width?: number;
	height?: number;
	moveType?: number;
	moveSpeed?: number;
	bgFadeSpeed?: number;
	projType?: number;
	hitFrameM1_0?: number;
	hitFrameM1_1?: number;
	hitFrameM1_8?: number;
	skillBgId?: number;
	bgTint?: number;
	hitFrameSpecial8?: number;
	hitFrameSpecial2?: number;
	rawWords?: number[];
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
const RECOLOR_CACHE_LIMIT = 140;
const footprintCache = new Map<string, SpriteFootprint>();

export interface SpriteFootprint {
	footOffsetY: number;
	attackFootOffsetY: number;
	shadowOffsetX: number;
	shadowRadiusX: number;
	attackShadowOffsetX: number;
	attackShadowRadiusX: number;
	backExtentX: number;
	frontExtentX: number;
	attackBackExtentX: number;
	attackFrontExtentX: number;
	riderSaddleDx: number;
	riderSaddleDy: number;
	spriteHeight: number;
	isFloating: boolean;
}

export interface ScriptSignal {
	impact: boolean;
	flash: boolean;
	sfx: boolean;
	clearTint: boolean;
	dim: boolean;
	pause: boolean;
}

export interface TrackEvalState {
	step: TrackStep | null;
	stepIndex: number;
	finished: boolean;
	impact: boolean;
	flash: boolean;
	sfx: boolean;
	clearTint: boolean;
	dim: boolean;
	pause: boolean;
}

export function decodeBase64U16(b64: string): Uint16Array {
	const cached = u16ArrayCache.get(b64);
	if (cached) return cached;
	const bin = atob(b64);
	const len = Math.floor(bin.length / 2);
	const out = new Uint16Array(len);
	for (let i = 0; i < len; i++) {
		out[i] = bin.charCodeAt(i * 2) | (bin.charCodeAt(i * 2 + 1) << 8);
	}
	u16ArrayCache.set(b64, out);
	return out;
}

/**
 * Convert a PS1 ABGR1555 value to exact WebP/PNG floor-quantized RGB tuple.
 */
export function abgr1555ToRgbFloor(c15: number): [number, number, number] {
	return [
		Math.floor(((c15 & 0x1f) * 255) / 31),
		Math.floor((((c15 >> 5) & 0x1f) * 255) / 31),
		Math.floor((((c15 >> 10) & 0x1f) * 255) / 31)
	];
}

function hexToRgbTuple(hex: string): [number, number, number] {
	const clean = hex.startsWith('#') ? hex.slice(1) : hex;
	return [
		parseInt(clean.slice(0, 2), 16) || 0,
		parseInt(clean.slice(2, 4), 16) || 0,
		parseInt(clean.slice(4, 6), 16) || 0
	];
}

function rgbKey(r: number, g: number, b: number): number {
	return (r << 16) | (g << 8) | b;
}

function cacheRecoloredCanvas(key: string, canvas: HTMLCanvasElement) {
	if (recoloredSheetCache.size >= RECOLOR_CACHE_LIMIT) {
		const oldest = recoloredSheetCache.keys().next().value;
		if (oldest !== undefined) recoloredSheetCache.delete(oldest);
	}
	recoloredSheetCache.set(key, canvas);
}

/**
 * Recolor a battle sprite sheet with a character's PS1 UPAL palette (indices 0..207)
 * AND index-exact PS1 WPNPAL.AR weapon palette (indices 208..223 encoded in alpha 239..254).
 */
export function getRecoloredSpriteSource(
	img: HTMLImageElement,
	buId: string,
	upalId: number,
	palettes: BattlePalettesData | null | undefined,
	weaponId = 0,
	glowPhase = 0
): HTMLImageElement | HTMLCanvasElement {
	if (!palettes) return img;
	const baseB64 = palettes.buCluts?.[buId];
	if (!baseB64) return img;

	const upalB64 = upalId > 0 ? palettes.upals?.[String(upalId)] : undefined;
	const wpnpal = weaponId > 0 ? palettes.wpnpals?.[String(weaponId)] : undefined;
	const isGlowWeapon = Boolean(weaponId > 0 && palettes.glowWeaponIds?.includes(weaponId));
	const phase = isGlowWeapon ? ((glowPhase % 4) + 4) % 4 : 0;

	const cacheKey = `${buId}:${upalB64 ? upalId : 0}:${wpnpal ? weaponId : 0}:g${phase}`;
	const cached = recoloredSheetCache.get(cacheKey);
	if (cached) return cached;

	const base = decodeBase64U16(baseB64);
	const upal = upalB64 ? decodeBase64U16(upalB64) : null;
	const map = new Map<number, [number, number, number]>();

	// 1) UPAL body/hair/armor recoloring ONLY (indices 1..207)
	if (upal) {
		const limit = Math.min(208, base.length, upal.length);
		for (let i = 1; i < limit; i++) {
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
	}

	// 2) Index-exact 16-color WPNPAL lookup (CLUT indices 208..223) + PS1 sacred shimmer
	const weaponLut: Array<[number, number, number]> = [];
	const boost = phase === 1 ? 26 : phase === 2 ? 48 : phase === 3 ? 22 : 0;
	for (let j = 0; j < 16; j++) {
		const b15 = 208 + j < base.length ? base[208 + j] : 0;
		let [dr, dg, db] =
			wpnpal && wpnpal[j]
				? hexToRgbTuple(wpnpal[j])
				: b15 !== 0
					? abgr1555ToRgbFloor(b15)
					: [0, 0, 0];
		if (boost > 0 && j >= 2) {
			dr = Math.min(255, dr + boost);
			dg = Math.min(255, dg + boost);
			db = Math.min(255, db + boost);
		}
		weaponLut.push([dr, dg, db]);
	}

	const w = img.naturalWidth || img.width;
	const h = img.naturalHeight || img.height;
	if (!w || !h) return img;

	const canvas = document.createElement('canvas');
	canvas.width = w;
	canvas.height = h;
	const ctx = canvas.getContext('2d');
	if (!ctx) return img;

	ctx.drawImage(img, 0, 0);
	const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
	const data = imageData.data;
	for (let p = 0; p < data.length; p += 4) {
		const a = data[p + 3];
		if (a === 0) continue;
		if (a >= 239 && a <= 254) {
			const wRgb = weaponLut[a - 239];
			data[p] = wRgb[0];
			data[p + 1] = wRgb[1];
			data[p + 2] = wRgb[2];
			data[p + 3] = 255;
		} else if (map.size > 0) {
			const dst = map.get(rgbKey(data[p], data[p + 1], data[p + 2]));
			if (dst) {
				data[p] = dst[0];
				data[p + 1] = dst[1];
				data[p + 2] = dst[2];
			}
		}
	}
	ctx.putImageData(imageData, 0, 0);
	cacheRecoloredCanvas(cacheKey, canvas);
	return canvas;
}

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

function toSigned8(v: number): number {
	const b = v & 0xff;
	return b >= 128 ? b - 256 : b;
}

/**
 * Exact PS1 3-mode motion spline evaluator (b_func_8014EB2C + b_func_8014EEB8):
 *  - splineMode 0: Cubic Bezier (p[idx..idx+3], stride 3)
 *  - splineMode 1: Catmull-Rom (p[idx-1..idx+2], stride 1)
 *  - splineMode 2: Linear (p[idx..idx+1], stride 1)
 */
export function evaluateMotionAtTick(
	motions: TrackMotion[] | undefined,
	tick: number,
	splineMode = 0,
	loopMotion = 0
): { dx: number; dy: number; rotRad: number } {
	if (!motions || motions.length === 0) {
		return { dx: 0, dy: 0, rotRad: 0 };
	}

	const count = motions.length;
	const minPoints = splineMode === 2 ? 2 : 4;
	if (count < minPoints) {
		const m0 = motions[0];
		return {
			dx: m0.dx || 0,
			dy: m0.durationTicks || 0,
			rotRad: ((m0.velOrY || 0) * Math.PI * 2) / 4096
		};
	}

	const stride = splineMode === 0 ? 3 : 1;
	let idx = 0;
	let acc = 0;
	const stepsToRun = Math.max(0, Math.floor(tick));

	for (let t = 0; t < stepsToRun; t++) {
		const nextIdx = idx + stride;
		if (nextIdx < count) {
			const rate = Math.abs(motions[idx]?.endOrEasing || 3276) || 3276;
			acc += rate;
			if (acc > 0x7fff) {
				acc -= 0x7fff;
				idx = nextIdx;
			}
		} else if (loopMotion !== 0) {
			idx = 0;
			acc = 0;
		} else {
			break;
		}
	}

	const u = Math.min(1, Math.max(0, acc / 32767));
	const lastIdx = count - 1;

	const interpRot = (rA: number, rB: number, t: number): number => {
		let targetB = rB;
		if (Math.abs(rA - rB) > 0x800) {
			targetB = rB - 0x1000;
		}
		return ((rA + (targetB - rA) * t) * Math.PI * 2) / 4096;
	};

	if (splineMode === 0) {
		if (idx + 3 >= count) {
			const mLast = motions[lastIdx];
			return {
				dx: mLast.dx || 0,
				dy: mLast.durationTicks || 0,
				rotRad: ((mLast.velOrY || 0) * Math.PI * 2) / 4096
			};
		}
		const p0 = motions[idx];
		const p1 = motions[idx + 1];
		const p2 = motions[idx + 2];
		const p3 = motions[idx + 3];
		const inv = 1 - u;
		const b0 = inv * inv * inv;
		const b1 = 3 * inv * inv * u;
		const b2 = 3 * inv * u * u;
		const b3 = u * u * u;
		return {
			dx: b0 * p0.dx + b1 * p1.dx + b2 * p2.dx + b3 * p3.dx,
			dy: b0 * p0.durationTicks + b1 * p1.durationTicks + b2 * p2.durationTicks + b3 * p3.durationTicks,
			rotRad: interpRot(p0.velOrY, p3.velOrY, u)
		};
	}

	if (splineMode === 2) {
		if (idx >= lastIdx) {
			const mLast = motions[lastIdx];
			return {
				dx: mLast.dx || 0,
				dy: mLast.durationTicks || 0,
				rotRad: ((mLast.velOrY || 0) * Math.PI * 2) / 4096
			};
		}
		const p0 = motions[idx];
		const p1 = motions[idx + 1];
		return {
			dx: p0.dx + (p1.dx - p0.dx) * u,
			dy: p0.durationTicks + (p1.durationTicks - p0.durationTicks) * u,
			rotRad: interpRot(p0.velOrY, p1.velOrY, u)
		};
	}

	// splineMode === 1: Catmull-Rom
	if (idx >= lastIdx) {
		const mLast = motions[lastIdx];
		return {
			dx: mLast.dx || 0,
			dy: mLast.durationTicks || 0,
			rotRad: ((mLast.velOrY || 0) * Math.PI * 2) / 4096
		};
	}
	const p0 = motions[Math.max(0, idx - 1)];
	const p1 = motions[idx];
	const p2 = motions[idx + 1];
	const p3 = motions[Math.min(lastIdx, idx + 2)];
	const catmull = (a: number, b: number, c: number, d: number, t: number): number => {
		const t2 = t * t;
		const t3 = t2 * t;
		return 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
	};
	return {
		dx: catmull(p0.dx, p1.dx, p2.dx, p3.dx, u),
		dy: catmull(p0.durationTicks, p1.durationTicks, p2.durationTicks, p3.durationTicks, u),
		rotRad: interpRot(p1.velOrY, p2.velOrY, u)
	};
}

function trackHasExplicitLoop(tr: AnimTrack): boolean {
	for (let i = 0; i < tr.steps.length; i++) {
		const s = tr.steps[i];
		const nxt = (s.nextStep ?? s.seqIndex ?? 0) - 1;
		if (nxt >= 0 && nxt <= i) return true;
	}
	return false;
}

function trackEndsWithHold(tr: AnimTrack): boolean {
	if (!tr.steps?.length || trackHasExplicitLoop(tr)) return false;
	return tr.steps.some((s) => (s.nextStep ?? s.seqIndex ?? 0) === 0);
}

/**
 * Exact PS1 b_func_8014EBFC track step simulator:
 *  - Plays step `stepIdx` for `durationTicks` frames (transitions when countdown reaches 0).
 *  - Supports sub-looping opcode (frameFlags & 0x04): jumps back `u4` steps `u3` times.
 *  - Supports explicit step-index jumps (`nextStep - 1`), including skipping blank slots (Andrew BU565!).
 *  - `nextStep === 0` holds the current step (never disappearing on transition).
 */
export function evaluateTrackAtTick(
	tr: AnimTrack,
	targetTick: number,
	mode: 'normal' | 'breathe' | 'ready' | 'combatIdle' | 'holdLast' = 'normal'
): TrackEvalState {
	const empty: TrackEvalState = {
		step: null,
		stepIndex: 0,
		finished: true,
		impact: false,
		flash: false,
		sfx: false,
		clearTint: false,
		dim: false,
		pause: false
	};
	if (!tr.active || !tr.steps?.length) return empty;

	const steps = tr.steps;
	const evalTick = Math.max(0, Math.floor(targetTick));
	const subLoopIdx = steps.findIndex((s) => Boolean((s.frameFlags || 0) & 0x04));

	// One-shot M0_0 tracks without an explicit loop (e.g. Krishna BU580):
	// stand still in frame 0 while idle ('breathe'), or hold final ready stance while waiting in combat ('combatIdle').
	if (subLoopIdx < 0 && trackEndsWithHold(tr)) {
		if (mode === 'breathe') {
			const st0 = steps.find((s) => (s.flags & 0x01) !== 0) ?? steps[0];
			const idx0 = Math.max(0, steps.indexOf(st0));
			return { ...empty, step: st0, stepIndex: idx0, finished: false };
		}
		if (mode === 'combatIdle') {
			let lastVisIdx = 0;
			for (let i = steps.length - 1; i >= 0; i--) {
				if ((steps[i].flags & 0x01) !== 0) {
					lastVisIdx = i;
					break;
				}
			}
			return { ...empty, step: steps[lastVisIdx], stepIndex: lastVisIdx, finished: false };
		}
	}

	let stepIdx = mode === 'ready' && subLoopIdx >= 0 && subLoopIdx + 1 < steps.length ? subLoopIdx + 1 : 0;
	let countdown = steps[stepIdx].durationTicks || 0;
	const loopCounters = new Int32Array(steps.length);

	let impact = Boolean((steps[stepIdx].frameFlags || 0) & 0x01);
	let flash = Boolean((steps[stepIdx].frameFlags || 0) & 0x02);
	let sfx = Boolean((steps[stepIdx].frameFlags || 0) & 0x08);
	let pause = Boolean((steps[stepIdx].frameFlags || 0) & 0x10);
	let clearTint = Boolean((steps[stepIdx].frameFlags || 0) & 0x20);
	let dim = Boolean((steps[stepIdx].frameFlags || 0) & 0x40);
	let finished = false;

	for (let t = 0; t < evalTick; t++) {
		impact = false;
		flash = false;
		sfx = false;
		pause = false;
		clearTint = false;
		dim = false;

		if (countdown > 0) {
			countdown -= 1;
			continue;
		}

		const cur = steps[stepIdx];
		if (!cur) {
			finished = true;
			break;
		}
		const ff = cur.frameFlags || 0;
		const nxtRaw = cur.nextStep ?? cur.seqIndex ?? 0;
		let nextIdx = nxtRaw - 1;

		// Sub-loop opcode (b_func_8014EBFC lines 28-39)
		if (ff & 0x04) {
			if (mode === 'breathe' || mode === 'combatIdle') {
				nextIdx = Math.max(0, stepIdx - (cur.u4 ?? 0));
			} else if (loopCounters[stepIdx] === 0) {
				loopCounters[stepIdx] = cur.u3 ?? 0;
				nextIdx = stepIdx - (cur.u4 ?? 0);
			} else {
				loopCounters[stepIdx] -= 1;
				if (loopCounters[stepIdx] !== 0) {
					nextIdx = stepIdx - (cur.u4 ?? 0);
				}
			}
		}

		if (nextIdx >= 0 && nextIdx < steps.length) {
			stepIdx = nextIdx;
			const nextStep = steps[stepIdx];
			countdown = nextStep.durationTicks || 0;
			const nff = nextStep.frameFlags || 0;
			if (nff & 0x01) impact = true;
			if (nff & 0x02) flash = true;
			if (nff & 0x08) sfx = true;
			if (nff & 0x10) pause = true;
			if (nff & 0x20) clearTint = true;
			if (nff & 0x40) dim = true;
		} else if (mode !== 'normal' && nxtRaw === 0) {
			// Hold final body pose cleanly when PS1 track terminates via nextStep===0 (var_s1 === -1)
			break;
		} else if (mode === 'ready' || mode === 'combatIdle') {
			break;
		} else {
			finished = true;
			break;
		}
	}

	return {
		step: steps[stepIdx] ?? null,
		stepIndex: stepIdx,
		finished,
		impact,
		flash,
		sfx,
		clearTint,
		dim,
		pause
	};
}

export function resolvePs1StepAtTick(tr: AnimTrack, tick: number): TrackStep | null {
	return evaluateTrackAtTick(tr, tick).step;
}

/**
 * Inspect PS1 b_func_8014EBFC step frameFlags at the given tick for battle VFX/SFX triggers.
 */
export function getScriptSignalAtTick(
	animJson: BattleAnimJson | null | undefined,
	scriptName: string,
	tick: number
): ScriptSignal {
	const out: ScriptSignal = { impact: false, flash: false, sfx: false, clearTint: false, dim: false, pause: false };
	const sc = animJson?.scripts?.[scriptName];
	if (!sc) return out;
	const evalTick = Math.max(0, Math.floor(tick));
	for (const tr of sc.tracks ?? []) {
		if (!tr.active || !tr.steps?.length) continue;
		const st = evaluateTrackAtTick(tr, evalTick);
		if (st.impact && tr.trackIndex < 3 && ((st.step?.flags ?? 0) & 0x01) !== 0) out.impact = true;
		if (st.flash) out.flash = true;
		if (st.sfx) out.sfx = true;
		if (st.clearTint) out.clearTint = true;
		if (st.dim) out.dim = true;
		if (st.pause) out.pause = true;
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
	const resolvedName = sc.name || scriptName;
	const primary = (sc.tracks ?? []).find((t) => t.active && t.steps?.length);
	if (!primary?.motions?.length) return 0;
	if (resolvedName === 'M0_0' && (primary.loopMotion ?? 0) === 0 && primary.motions.length >= 2) {
		return evaluateMotionAtTick(primary.motions, 0, primary.splineMode ?? 0, 0).dx;
	}
	const totalDur = getScriptDurationTicks(animJson, resolvedName);
	const evalTick = loop ? ((Math.floor(tick) % totalDur) + totalDur) % totalDur : Math.max(0, Math.floor(tick));
	return evaluateMotionAtTick(primary.motions, evalTick, primary.splineMode ?? 0, primary.loopMotion ?? 0).dx;
}

/**
 * Map a POS.EXT logical frameIndex to the extracted spritesheet cell index.
 * 185/530 PS1 battle archives have a trailing blank sentinel at `basFrameCount` (`frameCount === totalFrameCount + 2`),
 * shifting all POS.EXT frames (`>= basFrameCount`) by +1 in the extracted `sheet.webp`.
 */
export function resolveSheetFrameIndex(
	animJson: BattleAnimJson | null | undefined,
	frameIndex: number
): number {
	const bas = animJson?.bset?.basFrameCount ?? 0;
	const tot = animJson?.bset?.totalFrameCount ?? 0;
	const fc = animJson?.frameCount ?? 0;
	if (bas > 0 && tot > 0 && fc === tot + 2 && frameIndex >= bas) {
		return frameIndex + 1;
	}
	return frameIndex;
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
	const moveType = animJson?.bset?.moveType ?? 0;
	const fallbackFootY = pivY >= 86 ? 46 : 34;
	const fallbackBackX = pivY >= 86 ? 48 : 20;
	const fallbackFrontX = pivY >= 86 ? 54 : 24;
	const fallback: SpriteFootprint = {
		footOffsetY: fallbackFootY,
		attackFootOffsetY: fallbackFootY,
		shadowOffsetX: 0,
		shadowRadiusX: pivY >= 86 ? 30 : 18,
		attackShadowOffsetX: 0,
		attackShadowRadiusX: pivY >= 86 ? 30 : 18,
		backExtentX: fallbackBackX,
		frontExtentX: fallbackFrontX,
		attackBackExtentX: fallbackBackX,
		attackFrontExtentX: fallbackFrontX,
		riderSaddleDx: 0,
		riderSaddleDy: 0,
		spriteHeight: 72,
		isFloating: moveType === 3 || moveType === 8 || (fh <= 128 && pivY >= 120)
	};

	if (typeof document === 'undefined' || !animJson?.scripts?.['M0_0']) {
		return fallback;
	}

	const size = Math.max(192, Math.max(fw, fh) + 128);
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
		const st = evaluateTrackAtTick(tr, 0).step ?? tr.steps.find((s) => (s.flags & 0x01) !== 0);
		if (!st || (st.flags & 0x01) === 0) continue;
		const fi = resolveSheetFrameIndex(animJson, st.frameIndex);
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

	const scanBounds = (buf: Uint8ClampedArray) => {
		let minY = size;
		let maxY = -1;
		let minXAll = size;
		let maxXAll = -1;
		for (let y = 0; y < size; y++) {
			for (let x = 0; x < size; x++) {
				if (buf[(y * size + x) * 4 + 3] > 24) {
					if (y < minY) minY = y;
					if (y > maxY) maxY = y;
					if (x < minXAll) minXAll = x;
					if (x > maxXAll) maxXAll = x;
				}
			}
		}
		if (maxY < 0) return null;
		const lowerThresholdY = maxY - Math.max(10, Math.round((maxY - minY) * 0.35));
		let minXLow = size;
		let maxXLow = -1;
		for (let y = lowerThresholdY; y <= maxY; y++) {
			for (let x = 0; x < size; x++) {
				if (buf[(y * size + x) * 4 + 3] > 24) {
					if (x < minXLow) minXLow = x;
					if (x > maxXLow) maxXLow = x;
				}
			}
		}
		const sMinX = maxXLow >= minXLow ? minXLow : minXAll;
		const sMaxX = maxXLow >= minXLow ? maxXLow : maxXAll;
		return { minY, maxY, sMinX, sMaxX, minXAll, maxXAll };
	};

	const idleBounds = scanBounds(cctx.getImageData(0, 0, size, size).data);
	if (!idleBounds) {
		footprintCache.set(buId, fallback);
		return fallback;
	}

	const spriteHeight = Math.max(24, idleBounds.maxY - idleBounds.minY + 1);
	const isFloating = moveType === 3 || moveType === 8;
	const footOffsetY = idleBounds.maxY - origin;
	const shadowOffsetX = Math.round((idleBounds.sMinX + idleBounds.sMaxX) / 2 - origin);
	const shadowRadiusX = Math.max(13, Math.min(38, Math.round((idleBounds.sMaxX - idleBounds.sMinX + 1) * 0.44)));
	const backExtentX = Math.max(10, idleBounds.maxXAll - origin);
	const frontExtentX = Math.max(12, origin - idleBounds.minXAll);

	// Measure planted M1_0 attack claws/feet Y & shadow (grounds flying riders like BU565 Andrew)
	let attackFootOffsetY = footOffsetY;
	let attackShadowOffsetX = shadowOffsetX;
	let attackShadowRadiusX = shadowRadiusX;
	let attackBackExtentX = backExtentX;
	let attackFrontExtentX = frontExtentX;
	const atkSc = animJson.scripts['M1_0'];
	if (atkSc?.tracks?.length) {
		cctx.clearRect(0, 0, size, size);
		const atkActive = [...atkSc.tracks].filter((t) => t.active && t.steps?.length);
		atkActive.sort((a, b) => ((b.stepCount ?? 0) - (a.stepCount ?? 0)) || (b.trackIndex - a.trackIndex));
		let drewAtk = false;
		for (const tr of atkActive) {
			const st = evaluateTrackAtTick(tr, 0).step ?? tr.steps.find((s) => (s.flags & 0x01) !== 0);
			if (!st || (st.flags & 0x01) === 0) continue;
			const fi = resolveSheetFrameIndex(animJson, st.frameIndex);
			if (fi < 0 || fi >= (animJson.frameCount ?? 98)) continue;
			cctx.drawImage(
				sheetSource,
				(fi % cols) * fw,
				Math.floor(fi / cols) * fh,
				fw,
				fh,
				origin - toSigned8(tr.anchorX),
				origin - toSigned8(tr.anchorY),
				fw,
				fh
			);
			drewAtk = true;
		}
		if (drewAtk) {
			const atkBounds = scanBounds(cctx.getImageData(0, 0, size, size).data);
			if (atkBounds) {
				attackFootOffsetY = atkBounds.maxY - origin;
				attackShadowOffsetX = Math.round((atkBounds.sMinX + atkBounds.sMaxX) / 2 - origin);
				attackShadowRadiusX = Math.max(13, Math.min(40, Math.round((atkBounds.sMaxX - atkBounds.sMinX + 1) * 0.44)));
				attackBackExtentX = Math.max(10, atkBounds.maxXAll - origin);
				attackFrontExtentX = Math.max(12, origin - atkBounds.minXAll);
			}
		}
	}

	// Measure saddle offset between airborne M0_0 rider (tr1) and M1_0 attack rider (tr1) for flying ranged attacks
	let riderSaddleDx = 0;
	let riderSaddleDy = 0;
	if ((moveType === 3 || moveType === 8) && atkSc?.tracks?.length) {
		const m0Tr1 = sc.tracks.find((t) => t.trackIndex === 1 && t.active && t.steps?.length);
		const m1Tr1 = atkSc.tracks.find((t) => t.trackIndex === 1 && t.active && t.steps?.length);
		const m0Step = m0Tr1?.steps.find((s) => (s.flags & 0x01) !== 0);
		const m1Step = m1Tr1?.steps.find((s) => (s.flags & 0x01) !== 0);
		if (m0Tr1 && m1Tr1 && m0Step && m1Step) {
			const fi0 = resolveSheetFrameIndex(animJson, m0Step.frameIndex);
			const fi1 = resolveSheetFrameIndex(animJson, m1Step.frameIndex);
			if (fi0 >= 0 && fi0 < (animJson.frameCount ?? 98) && fi1 >= 0 && fi1 < (animJson.frameCount ?? 98)) {
				cctx.clearRect(0, 0, size, size);
				cctx.drawImage(sheetSource, (fi0 % cols) * fw, Math.floor(fi0 / cols) * fh, fw, fh, origin - toSigned8(m0Tr1.anchorX), origin - toSigned8(m0Tr1.anchorY), fw, fh);
				const b0 = scanBounds(cctx.getImageData(0, 0, size, size).data);
				cctx.clearRect(0, 0, size, size);
				cctx.drawImage(sheetSource, (fi1 % cols) * fw, Math.floor(fi1 / cols) * fh, fw, fh, origin - toSigned8(m1Tr1.anchorX), origin - toSigned8(m1Tr1.anchorY), fw, fh);
				const b1 = scanBounds(cctx.getImageData(0, 0, size, size).data);
				if (b0 && b1) {
					riderSaddleDx = Math.round(((b0.minXAll + b0.maxXAll) * 0.5) - ((b1.minXAll + b1.maxXAll) * 0.5));
					riderSaddleDy = Math.round(b0.maxY - b1.maxY);
				}
			}
		}
	}

	const result: SpriteFootprint = {
		footOffsetY,
		attackFootOffsetY,
		shadowOffsetX,
		shadowRadiusX,
		attackShadowOffsetX,
		attackShadowRadiusX,
		backExtentX,
		frontExtentX,
		attackBackExtentX,
		attackFrontExtentX,
		riderSaddleDx,
		riderSaddleDy,
		spriteHeight,
		isFloating
	};
	footprintCache.set(buId, result);
	return result;
}

function computeTrackEffectiveDuration(tr: AnimTrack): number {
	if (!tr.active || !tr.steps?.length) return 0;
	const steps = tr.steps;
	let stepIdx = 0;
	let countdown = steps[0].durationTicks || 0;
	const loopCounters = new Int32Array(steps.length);
	let total = 0;
	for (let t = 0; t < 240; t++) {
		total = t + 1;
		if (countdown > 0) {
			countdown -= 1;
			continue;
		}
		const cur = steps[stepIdx];
		if (!cur) break;
		const ff = cur.frameFlags || 0;
		const nxtRaw = cur.nextStep ?? cur.seqIndex ?? 0;
		let nextIdx = nxtRaw - 1;
		if (ff & 0x04) {
			if (loopCounters[stepIdx] === 0) {
				loopCounters[stepIdx] = cur.u3 ?? 0;
				nextIdx = stepIdx - (cur.u4 ?? 0);
			} else {
				loopCounters[stepIdx] -= 1;
				if (loopCounters[stepIdx] !== 0) {
					nextIdx = stepIdx - (cur.u4 ?? 0);
				}
			}
		}
		if (nextIdx >= 0 && nextIdx < steps.length) {
			if (nextIdx <= stepIdx && !(ff & 0x04)) {
				// Pure cyclic track loop reached
				break;
			}
			stepIdx = nextIdx;
			countdown = steps[stepIdx].durationTicks || 0;
		} else {
			break;
		}
	}
	return Math.max(1, total);
}

export function getScriptDurationTicks(animJson: BattleAnimJson | null | undefined, scriptName: string): number {
	const sc = animJson?.scripts?.[scriptName];
	if (!sc) return 28;
	let dur = sc.totalDurationTicks && sc.totalDurationTicks > 0 ? sc.totalDurationTicks : 0;
	if (!dur) {
		dur = Math.max(
			1,
			...(sc.tracks ?? []).filter((t) => t.active).map((t) => computeTrackEffectiveDuration(t))
		);
	}
	const bset = animJson?.bset;
	if (bset) {
		const resolved = sc.name || scriptName;
		if (resolved === 'M1_0' && (bset.hitFrameM1_0 ?? 0) > 0) {
			dur = Math.max(dur, (bset.hitFrameM1_0 ?? 0) + 6);
		} else if (resolved === 'M1_1' && (bset.hitFrameM1_1 ?? 0) > 0) {
			dur = Math.max(dur, (bset.hitFrameM1_1 ?? 0) + 6);
		} else if (resolved === 'M1_8' && (bset.hitFrameM1_8 ?? 0) > 0) {
			dur = Math.max(dur, (bset.hitFrameM1_8 ?? 0) + 6);
		} else if (resolved === 'M0_2' && (bset.hitFrameSpecial2 ?? 0) > 0) {
			dur = Math.max(dur, (bset.hitFrameSpecial2 ?? 0) + 6);
		} else if ((resolved === 'M0_8' || resolved === 'M0_9') && (bset.hitFrameSpecial8 ?? 0) > 0) {
			dur = Math.max(dur, (bset.hitFrameSpecial8 ?? 0) + 6);
		}
	}
	return Math.max(1, dur);
}

export interface DrawBattleScriptOptions {
	flipX?: boolean;
	alpha?: number;
	filter?: string;
	whiteFlash?: boolean;
	includeChained?: boolean;
	loop?: boolean;
	overrideOriginYOffset?: number;
	idleMode?: 'breathe' | 'ready' | 'combatIdle' | 'holdLast';
	tintRgb?: [number, number, number] | null;
	projectileScaleX?: number;
	airborneMount?: boolean;
	riderSaddleDx?: number;
	riderSaddleDy?: number;
}

export interface Ps1ProjectileMeta {
	hasTr0: boolean;
	hasTr1: boolean;
	m07ChainedNames: string[];
	hasImpactAnim: boolean;
	hasCrossScreenM2: boolean;
	projType: number;
	launchDx: number;
	launchDy: number;
	launchAngleUnits: number;
	hasMotionSpin: boolean;
	impactDelayTicks: number;
	m07DurTicks: number;
}

interface ResolvedRenderStep {
	track: AnimTrack;
	step: TrackStep;
	zOrder: number;
	chainOrder: number;
	motTick: number;
	anchorShiftX?: number;
	anchorShiftY?: number;
}

let tintScratchCanvas: HTMLCanvasElement | null = null;
let tintScratchCtx: CanvasRenderingContext2D | null = null;

function getModulatedFrameCanvas(
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	sx: number,
	sy: number,
	fw: number,
	fh: number,
	tintRgb: [number, number, number]
): HTMLCanvasElement | null {
	if (typeof document === 'undefined') return null;
	if (!tintScratchCanvas) {
		tintScratchCanvas = document.createElement('canvas');
		tintScratchCtx = tintScratchCanvas.getContext('2d', { willReadFrequently: true });
	}
	if (!tintScratchCtx) return null;
	if (tintScratchCanvas.width !== fw || tintScratchCanvas.height !== fh) {
		tintScratchCanvas.width = fw;
		tintScratchCanvas.height = fh;
	}
	tintScratchCtx.clearRect(0, 0, fw, fh);
	tintScratchCtx.drawImage(sheetSource, sx, sy, fw, fh, 0, 0, fw, fh);
	const imgData = tintScratchCtx.getImageData(0, 0, fw, fh);
	const data = imgData.data;
	const [tr, tg, tb] = tintRgb;
	for (let p = 0; p < data.length; p += 4) {
		if (data[p + 3] === 0) continue;
		data[p] = Math.min(255, (data[p] * tr) >> 7);
		data[p + 1] = Math.min(255, (data[p + 1] * tg) >> 7);
		data[p + 2] = Math.min(255, (data[p + 2] * tb) >> 7);
	}
	tintScratchCtx.putImageData(imgData, 0, 0);
	return tintScratchCanvas;
}

const nonEmptyFramesCache = new WeakMap<BattleAnimJson, Set<number>>();

function getNonEmptyFrames(
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	animJson: BattleAnimJson,
	fw: number,
	fh: number,
	cols: number,
	frameCount: number
): Set<number> | null {
	const cached = nonEmptyFramesCache.get(animJson);
	if (cached) return cached;
	if (typeof document === 'undefined') return null;

	const w = sheetSource instanceof HTMLImageElement ? sheetSource.naturalWidth : sheetSource.width;
	const h = sheetSource instanceof HTMLImageElement ? sheetSource.naturalHeight : sheetSource.height;
	if (!w || !h) return null;

	const probe = document.createElement('canvas');
	probe.width = w;
	probe.height = h;
	const pctx = probe.getContext('2d', { willReadFrequently: true });
	if (!pctx) return null;

	pctx.drawImage(sheetSource, 0, 0);
	const data = pctx.getImageData(0, 0, w, h).data;
	const nonEmpty = new Set<number>();

	for (let fi = 0; fi < frameCount; fi++) {
		const cx = (fi % cols) * fw;
		const cy = Math.floor(fi / cols) * fh;
		let hasPixel = false;
		for (let y = cy; y < Math.min(h, cy + fh) && !hasPixel; y += 2) {
			const rowOff = y * w;
			for (let x = cx; x < Math.min(w, cx + fw); x += 2) {
				if (data[(rowOff + x) * 4 + 3] > 8) {
					hasPixel = true;
					break;
				}
			}
		}
		if (hasPixel) nonEmpty.add(fi);
	}

	nonEmptyFramesCache.set(animJson, nonEmpty);
	return nonEmpty;
}

function findNearestVisibleStep(
	tr: AnimTrack,
	fromIdx: number,
	frameCount: number,
	nonEmpty: Set<number> | null,
	animJson: BattleAnimJson | null | undefined
): TrackStep | null {
	const steps = tr.steps;
	for (let i = fromIdx + 1; i < steps.length; i++) {
		const s = steps[i];
		const sheetFi = resolveSheetFrameIndex(animJson, s.frameIndex);
		if ((s.flags & 0x01) !== 0 && sheetFi >= 0 && sheetFi < frameCount && (!nonEmpty || nonEmpty.has(sheetFi))) {
			return s;
		}
	}
	for (let i = fromIdx - 1; i >= 0; i--) {
		const s = steps[i];
		const sheetFi = resolveSheetFrameIndex(animJson, s.frameIndex);
		if ((s.flags & 0x01) !== 0 && sheetFi >= 0 && sheetFi < frameCount && (!nonEmpty || nonEmpty.has(sheetFi))) {
			return s;
		}
	}
	return null;
}

/**
 * Render a PS1 battle animation script (and chained M2_* overlays) matching
 * b_func_8014EBFC + b_func_8014EEB8 + b_func_8014F22C + b_func_80150164 1:1.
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
	const resolvedName = script.name || scriptName;
	const evalMode: 'normal' | 'breathe' | 'ready' | 'combatIdle' | 'holdLast' =
		resolvedName === 'M0_0' ? (opts.idleMode ?? 'normal') : 'holdLast';
	const rawTick = Math.max(0, Math.floor(tick));
	const nonEmpty = animJson ? getNonEmptyFrames(sheetSource, animJson, fw, fh, cols, frameCount) : null;

	const resolved: ResolvedRenderStep[] = [];
	const m00Idle = animJson?.scripts?.['M0_0'];
	const useAirborneMount = Boolean(opts.airborneMount && resolvedName !== 'M0_0' && m00Idle?.tracks?.length);

	if (useAirborneMount && m00Idle) {
		const m00Dur = getScriptDurationTicks(animJson, 'M0_0');
		for (const tr of m00Idle.tracks ?? []) {
			if (!tr.active || !tr.steps?.length || tr.trackIndex === 1) continue;
			const mtTick = !trackHasExplicitLoop(tr) && !trackEndsWithHold(tr) ? rawTick % Math.max(1, m00Dur) : rawTick;
			const evalRes = evaluateTrackAtTick(tr, mtTick, 'breathe');
			if (evalRes.finished) continue;
			let st = evalRes.step;
			if (st && (st.flags & 0x01) !== 0) {
				let sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				if (sheetFi < 0 || sheetFi >= frameCount || (nonEmpty && !nonEmpty.has(sheetFi))) {
					st = tr.trackIndex === 0 ? findNearestVisibleStep(tr, evalRes.stepIndex, frameCount, nonEmpty, animJson) : null;
					if (st) sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				}
				if (st && sheetFi >= 0 && sheetFi < frameCount) {
					const freezeMt = (tr.loopMotion ?? 0) === 0 && (tr.motions?.length ?? 0) >= 2;
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: 0,
						motTick: freezeMt ? 0 : mtTick
					});
				}
			}
		}
		const shiftX = opts.riderSaddleDx ?? 0;
		const shiftY = opts.riderSaddleDy ?? 0;
		const m00Tr1Z = m00Idle.tracks?.find((t) => t.trackIndex === 1)?.stepCount;
		for (const tr of script.tracks ?? []) {
			if (!tr.active || !tr.steps?.length || (tr.trackIndex !== 1 && tr.trackIndex !== 2)) continue;
			const evalRes = evaluateTrackAtTick(tr, rawTick, 'holdLast');
			if (evalRes.finished) continue;
			let st = evalRes.step;
			if (st && (st.flags & 0x01) !== 0) {
				let sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				if (sheetFi < 0 || sheetFi >= frameCount || (nonEmpty && !nonEmpty.has(sheetFi))) {
					st = findNearestVisibleStep(tr, evalRes.stepIndex, frameCount, nonEmpty, animJson);
					if (st) sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				}
				if (st && sheetFi >= 0 && sheetFi < frameCount) {
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.trackIndex === 1 && m00Tr1Z !== undefined ? m00Tr1Z : (tr.stepCount ?? 0),
						chainOrder: 0,
						motTick: rawTick,
						anchorShiftX: shiftX,
						anchorShiftY: shiftY
					});
				}
			}
		}
	} else {
		for (const tr of script.tracks ?? []) {
			if (!tr.active || !tr.steps?.length) continue;
			// Tracks with explicit loops loop cleanly without modulo seams; one-shot hold tracks hold their stance.
			const hasSubLoop = tr.steps.some((s) => Boolean((s.frameFlags || 0) & 0x04));
			const trackTick =
				opts.loop && !trackHasExplicitLoop(tr) && !trackEndsWithHold(tr) && !(evalMode !== 'normal' && hasSubLoop)
					? rawTick % Math.max(1, totalDur)
					: rawTick;
			const evalRes = evaluateTrackAtTick(tr, trackTick, evalMode);
			if (evalRes.finished) continue;
			let st = evalRes.step;
			if (st && (st.flags & 0x01) !== 0) {
				let sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				if (sheetFi < 0 || sheetFi >= frameCount || (nonEmpty && !nonEmpty.has(sheetFi))) {
					// Prevent PS1 placeholder empty BAS cells from blinking unit invisible
					st = tr.trackIndex === 0 ? findNearestVisibleStep(tr, evalRes.stepIndex, frameCount, nonEmpty, animJson) : null;
					if (st) sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				}
				if (st && sheetFi >= 0 && sheetFi < frameCount) {
					// BU565 & all 18 Dragon Knights have unsynced non-looping wing splines in M0_0 (tr0 swings out 13px from tr1/2/3).
					// Freeze M0_0 track motion at tick 0 when loopMotion===0 && >=2 points so dragon wings stay firmly attached.
					const freezeIdleMotion =
						resolvedName === 'M0_0' && (tr.loopMotion ?? 0) === 0 && (tr.motions?.length ?? 0) >= 2;
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: 0,
						motTick: freezeIdleMotion ? 0 : trackTick
					});
				}
			}
		}
	}

	// Never drop to blank air if a script's setup/tail step has flags===0 (fallback to M0_0 idle pose)
	if (resolved.length === 0 && scriptName !== 'M0_0' && animJson?.scripts?.['M0_0']) {
		for (const tr of animJson.scripts['M0_0'].tracks ?? []) {
			if (!tr.active || !tr.steps?.length) continue;
			const evalRes = evaluateTrackAtTick(tr, 0);
			if (evalRes.finished) continue;
			let st = evalRes.step;
			if (st && (st.flags & 0x01) !== 0) {
				let sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				if (sheetFi < 0 || sheetFi >= frameCount || (nonEmpty && !nonEmpty.has(sheetFi))) {
					st = findNearestVisibleStep(tr, evalRes.stepIndex, frameCount, nonEmpty, animJson);
					if (st) sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
				}
				if (st && sheetFi >= 0 && sheetFi < frameCount) {
					resolved.push({
						track: tr,
						step: st,
						zOrder: tr.stepCount ?? 0,
						chainOrder: 0,
						motTick: 0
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
				const evalRes = evaluateTrackAtTick(tr, rawTick);
				if (evalRes.finished) continue;
				const st = evalRes.step;
				if (st && (st.flags & 0x01) !== 0) {
					const sheetFi = resolveSheetFrameIndex(animJson, st.frameIndex);
					if (sheetFi >= 0 && sheetFi < frameCount) {
						resolved.push({
							track: tr,
							step: st,
							zOrder: tr.stepCount ?? 0,
							chainOrder: cIdx + 1,
							motTick: rawTick
						});
					}
				}
			}
		});
	}

	// PS1 ClearOTagR + LIFO AddPrim draw order: higher zOrder renders behind lower zOrder
	resolved.sort((a, b) => {
		if (b.zOrder !== a.zOrder) return b.zOrder - a.zOrder;
		if (b.chainOrder !== a.chainOrder) return b.chainOrder - a.chainOrder;
		return b.track.trackIndex - a.track.trackIndex;
	});

	for (const { track, step: st, chainOrder, motTick, anchorShiftX = 0, anchorShiftY = 0 } of resolved) {
		const frameIdx = resolveSheetFrameIndex(animJson, st.frameIndex);
		const col = frameIdx % cols;
		const row = Math.floor(frameIdx / cols);
		const sx = col * fw;
		const sy = row * fh;

		const mot = evaluateMotionAtTick(
			track.motions,
			motTick,
			track.splineMode ?? 0,
			track.loopMotion ?? 0
		);
		const ax = toSigned8(track.anchorX);
		const ay = toSigned8(track.anchorY);
		const scale = st.flags & 0x08 && st.param ? Math.max(0.15, st.param / 4096) : 1;
		const hFlipStep = Boolean(st.flags & 0x40);
		const vFlipStep = Boolean(st.flags & 0x80);
		const isSemi = Boolean(st.flags & 0x04);
		const abr = (st.flags >> 4) & 0x03; // PS1 GPU ABR: 0=50/50, 1=add100%, 2=sub, 3=add25%
		const multiCount = st.flags & 0x02 ? Math.max(1, st.u3 ?? 1) : 1;
		const copyDx = st.flags & 0x02 ? toSigned8(st.u4 ?? 0) : 0;
		const copyDy = st.flags & 0x02 ? toSigned8(st.u5 ?? 0) : 0;

		const maxAbsDx =
			chainOrder > 0 && track.motions?.length
				? Math.max(0, ...track.motions.map((m) => Math.abs(m.dx || 0)))
				: 0;
		const baseOriginX = originX;
		const baseOriginY = originY + (opts.overrideOriginYOffset ?? 0);
		const projScaleX =
			chainOrder > 0 && maxAbsDx >= 120 && opts.projectileScaleX && opts.projectileScaleX !== 1
				? opts.projectileScaleX
				: 1;
		const effDx = mot.dx * projScaleX;

		for (let copy = multiCount - 1; copy >= 0; copy--) {
			const copyAlpha = copy === 0 ? 1 : Math.max(0.18, 1 - copy * 0.28);
			let blendComp: GlobalCompositeOperation = 'source-over';
			let semiAlphaMult = 1;
			if (isSemi) {
				if (abr === 1) {
					blendComp = 'lighter';
					semiAlphaMult = 0.78;
				} else if (abr === 2) {
					blendComp = 'multiply';
					semiAlphaMult = 0.42;
				} else if (abr === 3) {
					blendComp = 'lighter';
					semiAlphaMult = 0.24;
				} else {
					semiAlphaMult = 0.52;
				}
			}

			const activeTint = chainOrder === 0 && !opts.whiteFlash ? opts.tintRgb ?? null : null;
			const modulatedCell =
				activeTint && (activeTint[0] !== 128 || activeTint[1] !== 128 || activeTint[2] !== 128)
					? getModulatedFrameCanvas(sheetSource, sx, sy, fw, fh, activeTint)
					: null;

			ctx.save();
			ctx.globalCompositeOperation = blendComp;
			ctx.globalAlpha = baseAlpha * semiAlphaMult * copyAlpha;

			if (opts.whiteFlash) {
				ctx.filter = 'brightness(3.2) contrast(1.4)';
			} else if (opts.filter) {
				ctx.filter = opts.filter;
			}

			ctx.translate(Math.round(baseOriginX), Math.round(baseOriginY));
			if (flipX) ctx.scale(-1, 1);
			if (effDx !== 0 || mot.dy !== 0 || copy > 0) {
				ctx.translate(effDx + copy * copyDx, -mot.dy - copy * copyDy);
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

			if (modulatedCell) {
				ctx.drawImage(modulatedCell, 0, 0, fw, fh, -ax + anchorShiftX, -ay + anchorShiftY, fw, fh);
			} else {
				ctx.drawImage(sheetSource, sx, sy, fw, fh, -ax + anchorShiftX, -ay + anchorShiftY, fw, fh);
			}
			ctx.restore();
		}
	}
}

/**
 * Inspect PS1 B.BIN M0_7 projectile tracks, M2_* impact chains, and bset timings for a battle script.
 */
export function getPs1ProjectileMeta(
	animJson: BattleAnimJson | null | undefined,
	scriptName: string
): Ps1ProjectileMeta | null {
	if (!animJson?.scripts) return null;
	const bset = animJson.bset;
	const m07 = animJson.scripts['M0_7'];
	const tr0 = m07?.tracks?.find((t) => t.trackIndex === 0 && t.active && (t.steps?.length ?? 0) > 0) ?? null;
	const tr1 = m07?.tracks?.find((t) => t.trackIndex === 1 && t.active && (t.steps?.length ?? 0) > 0) ?? null;
	const m07ChainedNames = getChainedScriptNames(m07);

	const atkSc = animJson.scripts[scriptName] ?? animJson.scripts['M1_0'];
	const atkChains = getChainedScriptNames(atkSc);
	let hasCrossScreenM2 = false;
	for (const cn of atkChains) {
		const m2 = animJson.scripts[cn];
		if (!m2) continue;
		for (const tr of m2.tracks ?? []) {
			if (!tr.active || !tr.motions?.length) continue;
			if (tr.motions.some((m) => Math.abs(m.dx || 0) >= 120)) {
				hasCrossScreenM2 = true;
				break;
			}
		}
		if (hasCrossScreenM2) break;
	}

	const m07DurRaw = m07 ? getScriptDurationTicks(animJson, 'M0_7') : 24;
	const rawWords = bset?.rawWords;
	const rawDelay = rawWords && rawWords.length > 2 ? rawWords[2] & 0xff : 0;
	const impactDelayTicks =
		rawDelay > 0 && rawDelay < m07DurRaw
			? rawDelay
			: rawDelay >= m07DurRaw
				? Math.max(0, Math.min(12, Math.floor(m07DurRaw * 0.25)))
				: 0;

	const m0 = tr0?.motions?.[0];
	return {
		hasTr0: Boolean(tr0),
		hasTr1: Boolean(tr1),
		m07ChainedNames,
		hasImpactAnim: Boolean(tr1) || m07ChainedNames.length > 0,
		hasCrossScreenM2,
		projType: bset?.projType ?? 0,
		launchDx: m0?.dx ?? -20,
		launchDy: m0?.durationTicks ?? 36,
		launchAngleUnits: m0?.velOrY ?? 0,
		hasMotionSpin: (tr0?.motions?.length ?? 0) >= 2,
		impactDelayTicks,
		m07DurTicks: Math.max(12, Math.min(200, m07DurRaw))
	};
}

/**
 * Draw exact PS1 M0_7 Track 0 projectile sprite (arrow, thrown spear, spinning hand axe, fireball)
 * at screen coordinates with ROM trajectory rotation or spline spin.
 */
export function drawPs1ProjectileTrack0(
	ctx: CanvasRenderingContext2D,
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	animJson: BattleAnimJson | null | undefined,
	tick: number,
	screenX: number,
	screenY: number,
	opts: { flipX?: boolean; filter?: string; flightAngleRad?: number } = {}
): void {
	const m07 = animJson?.scripts?.['M0_7'];
	if (!m07 || !animJson) return;
	const tr0 = m07.tracks?.find((t) => t.trackIndex === 0 && t.active && (t.steps?.length ?? 0) > 0);
	if (!tr0) return;

	const evalRes = evaluateTrackAtTick(tr0, Math.max(0, Math.floor(tick)), 'breathe');
	const st = evalRes.step ?? tr0.steps.find((s) => (s.flags & 0x01) !== 0);
	if (!st || (st.flags & 0x01) === 0) return;

	const fw = animJson.frameWidth ?? 128;
	const fh = animJson.frameHeight ?? 128;
	const cols = animJson.cols ?? 8;
	const frameCount = animJson.frameCount ?? 98;
	const frameIdx = resolveSheetFrameIndex(animJson, st.frameIndex);
	if (frameIdx < 0 || frameIdx >= frameCount) return;

	const sx = (frameIdx % cols) * fw;
	const sy = Math.floor(frameIdx / cols) * fh;
	const ax = toSigned8(tr0.anchorX);
	const ay = toSigned8(tr0.anchorY);
	const isSemi = Boolean(st.flags & 0x04);
	const abr = (st.flags >> 4) & 0x03;

	ctx.save();
	if (isSemi) {
		ctx.globalCompositeOperation = abr === 2 ? 'multiply' : 'lighter';
		ctx.globalAlpha = abr === 1 ? 0.82 : abr === 3 ? 0.28 : 0.6;
	}
	if (opts.filter) ctx.filter = opts.filter;

	ctx.translate(Math.round(screenX), Math.round(screenY));
	if ((tr0.motions?.length ?? 0) >= 2) {
		const mot = evaluateMotionAtTick(tr0.motions, Math.max(0, Math.floor(tick)), tr0.splineMode ?? 0, tr0.loopMotion ?? 0);
		if (opts.flipX) ctx.scale(-1, 1);
		if (mot.rotRad !== 0) ctx.rotate(mot.rotRad);
	} else {
		if (opts.flightAngleRad) ctx.rotate(opts.flightAngleRad);
		if (opts.flipX) ctx.scale(-1, 1);
	}
	ctx.drawImage(sheetSource, sx, sy, fw, fh, -ax, -ay, fw, fh);
	ctx.restore();
}

/**
 * Draw exact PS1 M0_7 Track 1 + chained M2_* target-side impact effect anchored at the defender.
 */
export function drawPs1ProjectileImpact(
	ctx: CanvasRenderingContext2D,
	sheetSource: HTMLImageElement | HTMLCanvasElement,
	animJson: BattleAnimJson | null | undefined,
	tick: number,
	defScreenX: number,
	defOriginY: number,
	opts: { flipX?: boolean; filter?: string } = {}
): void {
	const m07 = animJson?.scripts?.['M0_7'];
	if (!m07 || !animJson) return;

	const fw = animJson.frameWidth ?? 128;
	const fh = animJson.frameHeight ?? 128;
	const cols = animJson.cols ?? 8;
	const frameCount = animJson.frameCount ?? 98;
	const flipX = Boolean(opts.flipX);
	const rawTick = Math.max(0, Math.floor(tick));
	const resolved: ResolvedRenderStep[] = [];

	// Optional M0_7 Track 1 (e.g. Fire / basic spell target explosion)
	const tr1 = m07.tracks?.find((t) => t.trackIndex === 1 && t.active && (t.steps?.length ?? 0) > 0);
	if (tr1) {
		const ev = evaluateTrackAtTick(tr1, rawTick);
		if (!ev.finished && ev.step && (ev.step.flags & 0x01) !== 0) {
			const fi = resolveSheetFrameIndex(animJson, ev.step.frameIndex);
			if (fi >= 0 && fi < frameCount) {
				resolved.push({ track: tr1, step: ev.step, zOrder: tr1.stepCount ?? 0, chainOrder: 0, motTick: rawTick });
			}
		}
	}

	// Chained M2_* target impact scripts
	const chained = getChainedScriptNames(m07);
	chained.forEach((cName, cIdx) => {
		const cScript = animJson.scripts[cName];
		if (!cScript) return;
		for (const tr of cScript.tracks ?? []) {
			if (!tr.active || !tr.steps?.length) continue;
			const ev = evaluateTrackAtTick(tr, rawTick);
			if (ev.finished) continue;
			const st = ev.step;
			if (st && (st.flags & 0x01) !== 0) {
				const fi = resolveSheetFrameIndex(animJson, st.frameIndex);
				if (fi >= 0 && fi < frameCount) {
					resolved.push({ track: tr, step: st, zOrder: tr.stepCount ?? 0, chainOrder: cIdx + 1, motTick: rawTick });
				}
			}
		}
	});

	resolved.sort((a, b) => {
		if (b.zOrder !== a.zOrder) return b.zOrder - a.zOrder;
		if (b.chainOrder !== a.chainOrder) return b.chainOrder - a.chainOrder;
		return b.track.trackIndex - a.track.trackIndex;
	});

	for (const { track, step: st, motTick } of resolved) {
		const frameIdx = resolveSheetFrameIndex(animJson, st.frameIndex);
		const sx = (frameIdx % cols) * fw;
		const sy = Math.floor(frameIdx / cols) * fh;
		const mot = evaluateMotionAtTick(track.motions, motTick, track.splineMode ?? 0, track.loopMotion ?? 0);
		const ax = toSigned8(track.anchorX);
		const ay = toSigned8(track.anchorY);
		const scale = st.flags & 0x08 && st.param ? Math.max(0.15, st.param / 4096) : 1;
		const hFlipStep = Boolean(st.flags & 0x40);
		const vFlipStep = Boolean(st.flags & 0x80);
		const isSemi = Boolean(st.flags & 0x04);
		const abr = (st.flags >> 4) & 0x03;
		const multiCount = st.flags & 0x02 ? Math.max(1, st.u3 ?? 1) : 1;
		const copyDx = st.flags & 0x02 ? toSigned8(st.u4 ?? 0) : 0;
		const copyDy = st.flags & 0x02 ? toSigned8(st.u5 ?? 0) : 0;

		for (let copy = multiCount - 1; copy >= 0; copy--) {
			const copyAlpha = copy === 0 ? 1 : Math.max(0.18, 1 - copy * 0.28);
			let blendComp: GlobalCompositeOperation = 'source-over';
			let semiAlphaMult = 1;
			if (isSemi) {
				if (abr === 1) {
					blendComp = 'lighter';
					semiAlphaMult = 0.78;
				} else if (abr === 2) {
					blendComp = 'multiply';
					semiAlphaMult = 0.42;
				} else if (abr === 3) {
					blendComp = 'lighter';
					semiAlphaMult = 0.24;
				} else {
					semiAlphaMult = 0.52;
				}
			}
			ctx.save();
			ctx.globalCompositeOperation = blendComp;
			ctx.globalAlpha = semiAlphaMult * copyAlpha;
			if (opts.filter) ctx.filter = opts.filter;
			ctx.translate(Math.round(defScreenX), Math.round(defOriginY));
			if (flipX) ctx.scale(-1, 1);
			if (mot.dx !== 0 || mot.dy !== 0 || copy > 0) {
				ctx.translate(mot.dx + copy * copyDx, -mot.dy - copy * copyDy);
			}
			if (mot.rotRad !== 0) ctx.rotate(mot.rotRad);
			if (scale !== 1) ctx.scale(scale, scale);
			if (hFlipStep || vFlipStep) ctx.scale(hFlipStep ? -1 : 1, vFlipStep ? -1 : 1);
			ctx.drawImage(sheetSource, sx, sy, fw, fh, -ax, -ay, fw, fh);
			ctx.restore();
		}
	}
}
