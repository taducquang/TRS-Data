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
		const dur = Math.max(1, st.durationTicks || 1);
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

interface RenderableTrackItem {
	track: AnimTrack;
	zOrder: number;
	chainOrder: number;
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
	const evalTick = opts.loop ? ((Math.floor(tick) % totalDur) + totalDur) % totalDur : Math.max(0, Math.floor(tick));

	const items: RenderableTrackItem[] = [];
	for (const tr of script.tracks ?? []) {
		if (!tr.active || !tr.steps?.length) continue;
		items.push({ track: tr, zOrder: tr.stepCount ?? 0, chainOrder: 0 });
	}

	if (includeChained && animJson?.scripts) {
		const chained = getChainedScriptNames(script);
		chained.forEach((cName, cIdx) => {
			const cScript = animJson.scripts[cName];
			if (!cScript) return;
			for (const tr of cScript.tracks ?? []) {
				if (!tr.active || !tr.steps?.length) continue;
				items.push({ track: tr, zOrder: tr.stepCount ?? 0, chainOrder: cIdx + 1 });
			}
		});
	}

	// PS1 ClearOTagR + LIFO AddPrim draw order: higher zOrder renders behind lower zOrder;
	// at equal zOrder, higher chainOrder / higher trackIndex renders first (behind Track 0).
	items.sort((a, b) => {
		if (b.zOrder !== a.zOrder) return b.zOrder - a.zOrder;
		if (b.chainOrder !== a.chainOrder) return b.chainOrder - a.chainOrder;
		return b.track.trackIndex - a.track.trackIndex;
	});

	for (const { track } of items) {
		const st = resolvePs1StepAtTick(track, evalTick);
		if (!st || (st.flags & 0x01) === 0) continue;
		const frameIdx = st.frameIndex;
		if (frameIdx < 0 || frameIdx >= frameCount) continue;

		const col = frameIdx % cols;
		const row = Math.floor(frameIdx / cols);
		const sx = col * fw;
		const sy = row * fh;

		const mot = evaluateMotionAtTick(track.motions, evalTick);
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
