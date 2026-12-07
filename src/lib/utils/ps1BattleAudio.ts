import { assetUrl } from './assets';

export type BattleBgmTrack = 'normal' | 'boss' | 'arena' | 'off';

export type BattleSfxCue =
	| 'ui'
	| 'bowDraw'
	| 'handAxe'
	| 'bow'
	| 'hitSword'
	| 'critSword'
	| 'hitSpear'
	| 'critSpear'
	| 'hitMagic'
	| 'dodge'
	| 'noDamage'
	| 'skill'
	| 'critFlash'
	| 'recoil'
	| 'statUp'
	| 'ko'
	| 'stepFoot'
	| 'stepArmor'
	| 'stepWing'
	| 'stepDragon'
	| 'stepHorse'
	| 'hpTick'
	| 'javelin'
	| 'shield'
	| 'swoop'
	| 'slashSword'
	| 'slashAxe'
	| 'swing'
	| 'magicCast'
	| 'breathCast';

const BGM_PATHS: Record<Exclude<BattleBgmTrack, 'off'>, string> = {
	normal: 'assets/audio/bgm/battle_normal.ogg',
	boss: 'assets/audio/bgm/battle_boss.ogg',
	arena: 'assets/audio/bgm/battle_arena.ogg'
};

const DEFAULT_SFX_PATHS: Record<BattleSfxCue, string> = {
	ui: 'assets/audio/sfx/ui.ogg',
	bowDraw: 'assets/audio/sfx/bowDraw.ogg',
	handAxe: 'assets/audio/sfx/handAxe.ogg',
	bow: 'assets/audio/sfx/bow.ogg',
	hitSword: 'assets/audio/sfx/hitSword.ogg',
	critSword: 'assets/audio/sfx/critSword.ogg',
	hitSpear: 'assets/audio/sfx/hitSpear.ogg',
	critSpear: 'assets/audio/sfx/critSpear.ogg',
	hitMagic: 'assets/audio/sfx/hitMagic.ogg',
	dodge: 'assets/audio/sfx/dodge.ogg',
	noDamage: 'assets/audio/sfx/noDamage.ogg',
	skill: 'assets/audio/sfx/skill.ogg',
	critFlash: 'assets/audio/sfx/critFlash.ogg',
	recoil: 'assets/audio/sfx/recoil.ogg',
	statUp: 'assets/audio/sfx/statUp.ogg',
	ko: 'assets/audio/sfx/ko.ogg',
	stepFoot: 'assets/audio/sfx/stepFoot.ogg',
	stepArmor: 'assets/audio/sfx/stepArmor.ogg',
	stepWing: 'assets/audio/sfx/stepWing.ogg',
	stepDragon: 'assets/audio/sfx/stepDragon.ogg',
	stepHorse: 'assets/audio/sfx/stepHorse.ogg',
	hpTick: 'assets/audio/sfx/hpTick.ogg',
	javelin: 'assets/audio/sfx/javelin.ogg',
	shield: 'assets/audio/sfx/shield.ogg',
	swoop: 'assets/audio/sfx/swoop.ogg',
	slashSword: 'assets/audio/sfx/slashSword.ogg',
	slashAxe: 'assets/audio/sfx/slashAxe.ogg',
	swing: 'assets/audio/sfx/swing.ogg',
	magicCast: 'assets/audio/sfx/magicCast.ogg',
	breathCast: 'assets/audio/sfx/breathCast.ogg'
};

export interface BattleAudioController {
	unlock: () => void;
	setMuted: (muted: boolean) => void;
	setBgmTrack: (track: BattleBgmTrack) => void;
	playBgm: (trackOverride?: BattleBgmTrack) => void;
	stopBgm: () => void;
	playSfx: (cue: BattleSfxCue, volume?: number) => void;
	playHitSfx: (opts: { weaponType: number; isMagic: boolean; crit: boolean; zeroDamage: boolean }) => void;
	playStepSfx: (moveCategory: 'foot' | 'armor' | 'horse' | 'wing' | 'dragon') => void;
	destroy: () => void;
}

/**
 * Web Audio + looping OGG controller playing exact PS1 B.BIN / BGM00.AR SFX and Battle BGMs.
 */
export function createBattleAudioController(): BattleAudioController {
	let audioCtx: AudioContext | null = null;
	let bgmEl: HTMLAudioElement | null = null;
	let currentTrack: BattleBgmTrack = 'normal';
	let loadedTrackUrl = '';
	let muted = false;
	let destroyed = false;
	let manifestLoaded = false;
	const sfxPaths: Record<BattleSfxCue, string> = { ...DEFAULT_SFX_PATHS };
	const bufferCache = new Map<string, AudioBuffer>();
	const loadingBuffers = new Map<string, Promise<AudioBuffer | null>>();

	function ensureCtx(): AudioContext | null {
		if (destroyed || typeof window === 'undefined') return null;
		if (!audioCtx) {
			const Ctor =
				window.AudioContext ||
				(window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext;
			if (!Ctor) return null;
			audioCtx = new Ctor();
		}
		if (audioCtx.state === 'suspended') {
			void audioCtx.resume().catch(() => {});
		}
		return audioCtx;
	}

	async function loadManifestOnce(): Promise<void> {
		if (manifestLoaded || typeof window === 'undefined') return;
		manifestLoaded = true;
		try {
			const res = await fetch(assetUrl('assets/audio/sfx/manifest.json'));
			if (!res.ok) return;
			const data = (await res.json()) as { sfx?: Record<string, string> };
			if (data?.sfx) {
				for (const [k, v] of Object.entries(data.sfx)) {
					if (k in sfxPaths && typeof v === 'string') {
						sfxPaths[k as BattleSfxCue] = v;
					}
				}
			}
		} catch {
			// Default OGG paths remain active
		}
	}

	async function loadSfxBuffer(cue: BattleSfxCue): Promise<AudioBuffer | null> {
		await loadManifestOnce();
		const rel = sfxPaths[cue];
		if (!rel) return null;
		const cached = bufferCache.get(rel);
		if (cached) return cached;
		const existing = loadingBuffers.get(rel);
		if (existing) return existing;

		const ctx = ensureCtx();
		if (!ctx) return null;

		const promise = fetch(assetUrl(rel))
			.then((r) => (r.ok ? r.arrayBuffer() : null))
			.then((arr) => (arr && !destroyed ? ctx.decodeAudioData(arr) : null))
			.then((decoded) => {
				if (decoded) bufferCache.set(rel, decoded);
				return decoded;
			})
			.catch(() => null)
			.finally(() => {
				loadingBuffers.delete(rel);
			});
		loadingBuffers.set(rel, promise);
		return promise;
	}

	function playSynthFallback(cue: BattleSfxCue, volume: number) {
		const ctx = ensureCtx();
		if (!ctx || muted) return;
		const now = ctx.currentTime;
		const gain = ctx.createGain();
		const osc = ctx.createOscillator();
		const vol = Math.max(0.04, Math.min(0.35, volume * 0.2));
		gain.gain.setValueAtTime(vol, now);

		if (cue === 'hpTick') {
			osc.type = 'square';
			osc.frequency.setValueAtTime(920, now);
			gain.gain.exponentialRampToValueAtTime(0.001, now + 0.03);
			osc.connect(gain).connect(ctx.destination);
			osc.start(now);
			osc.stop(now + 0.035);
			return;
		}
		if (cue === 'skill' || cue === 'critFlash') {
			osc.type = 'triangle';
			osc.frequency.setValueAtTime(520, now);
			osc.frequency.exponentialRampToValueAtTime(1180, now + 0.16);
			gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
			osc.connect(gain).connect(ctx.destination);
			osc.start(now);
			osc.stop(now + 0.23);
			return;
		}
		osc.type = cue === 'magicCast' || cue === 'hitMagic' ? 'sine' : 'sawtooth';
		osc.frequency.setValueAtTime(cue === 'critSword' || cue === 'ko' ? 190 : 320, now);
		osc.frequency.exponentialRampToValueAtTime(75, now + 0.13);
		gain.gain.exponentialRampToValueAtTime(0.001, now + 0.14);
		osc.connect(gain).connect(ctx.destination);
		osc.start(now);
		osc.stop(now + 0.15);
	}

	function unlock() {
		ensureCtx();
		void loadManifestOnce();
		for (const cue of [
			'swing',
			'hitSword',
			'critSword',
			'hitSpear',
			'critSpear',
			'hitMagic',
			'dodge',
			'noDamage',
			'skill',
			'critFlash',
			'shield',
			'ko',
			'hpTick',
			'stepFoot',
			'stepArmor',
			'stepHorse',
			'stepWing',
			'stepDragon',
			'swoop',
			'slashSword',
			'slashAxe',
			'bowDraw',
			'bow',
			'javelin',
			'handAxe',
			'magicCast',
			'breathCast'
		] as BattleSfxCue[]) {
			void loadSfxBuffer(cue);
		}
	}

	function playSfx(cue: BattleSfxCue, volume = 0.72) {
		if (destroyed || muted) return;
		const ctx = ensureCtx();
		if (!ctx) return;

		const rel = sfxPaths[cue];
		const cached = bufferCache.get(rel);
		if (cached) {
			const src = ctx.createBufferSource();
			src.buffer = cached;
			const gain = ctx.createGain();
			gain.gain.value = Math.max(0, Math.min(1, volume));
			src.connect(gain).connect(ctx.destination);
			src.start();
			return;
		}

		void loadSfxBuffer(cue).then((buf) => {
			if (destroyed || muted) return;
			if (buf && audioCtx) {
				const src = audioCtx.createBufferSource();
				src.buffer = buf;
				const gain = audioCtx.createGain();
				gain.gain.value = Math.max(0, Math.min(1, volume));
				src.connect(gain).connect(audioCtx.destination);
				src.start();
			} else {
				playSynthFallback(cue, volume);
			}
		});
	}

	/**
	 * Exact PS1 b_func_80156270(weapon, isCrit) hit SFX dispatcher.
	 */
	function playHitSfx(opts: { weaponType: number; isMagic: boolean; crit: boolean; zeroDamage: boolean }) {
		if (opts.zeroDamage) {
			playSfx('noDamage', 0.75);
			return;
		}
		if (opts.isMagic || opts.weaponType >= 4) {
			playSfx('hitMagic', opts.crit ? 0.9 : 0.78);
			return;
		}
		if (opts.weaponType === 1 || opts.weaponType === 3) {
			playSfx(opts.crit ? 'critSpear' : 'hitSpear', opts.crit ? 0.9 : 0.78);
			return;
		}
		playSfx(opts.crit ? 'critSword' : 'hitSword', opts.crit ? 0.9 : 0.78);
	}

	/**
	 * Exact PS1 b_func_8010031C / b_func_80103088 movement footstep / wingbeat SFX dispatcher.
	 */
	function playStepSfx(moveCategory: 'foot' | 'armor' | 'horse' | 'wing' | 'dragon') {
		switch (moveCategory) {
			case 'armor':
				playSfx('stepArmor', 0.6);
				break;
			case 'horse':
				playSfx('stepHorse', 0.6);
				break;
			case 'wing':
				playSfx('stepWing', 0.62);
				break;
			case 'dragon':
				playSfx('stepDragon', 0.65);
				break;
			default:
				playSfx('stepFoot', 0.58);
				break;
		}
	}

	function stopBgm() {
		if (bgmEl) {
			bgmEl.pause();
			bgmEl.currentTime = 0;
		}
	}

	function playBgm(trackOverride?: BattleBgmTrack) {
		if (destroyed || typeof window === 'undefined') return;
		if (trackOverride) currentTrack = trackOverride;
		if (muted || currentTrack === 'off') {
			stopBgm();
			return;
		}
		const targetUrl = assetUrl(BGM_PATHS[currentTrack]);
		if (!bgmEl) {
			bgmEl = new Audio();
			bgmEl.loop = true;
		}
		bgmEl.volume = 0.34;
		if (loadedTrackUrl !== targetUrl) {
			loadedTrackUrl = targetUrl;
			bgmEl.src = targetUrl;
		}
		void bgmEl.play().catch(() => {});
	}

	function setBgmTrack(track: BattleBgmTrack) {
		currentTrack = track;
		if (track === 'off') {
			stopBgm();
		} else if (bgmEl && !bgmEl.paused) {
			playBgm(track);
		}
	}

	function setMuted(nextMuted: boolean) {
		muted = nextMuted;
		if (muted) {
			stopBgm();
		}
	}

	function destroy() {
		destroyed = true;
		stopBgm();
		if (bgmEl) {
			bgmEl.src = '';
			bgmEl = null;
		}
		if (audioCtx) {
			void audioCtx.close().catch(() => {});
			audioCtx = null;
		}
		bufferCache.clear();
		loadingBuffers.clear();
	}

	return {
		unlock,
		setMuted,
		setBgmTrack,
		playBgm,
		stopBgm,
		playSfx,
		playHitSfx,
		playStepSfx,
		destroy
	};
}
