import { assetUrl } from './assets';

export type BattleBgmTrack = 'normal' | 'boss' | 'arena' | 'off';

export type BattleSfxCue =
	| 'ui'
	| 'step'
	| 'swing'
	| 'critSwing'
	| 'hit'
	| 'heavyHit'
	| 'quickHit'
	| 'crit'
	| 'bow'
	| 'critBoom'
	| 'magic'
	| 'dodge'
	| 'shield'
	| 'skill'
	| 'ko'
	| 'hpTick';

const BGM_PATHS: Record<Exclude<BattleBgmTrack, 'off'>, string> = {
	normal: 'assets/audio/bgm/battle_normal.ogg',
	boss: 'assets/audio/bgm/battle_boss.ogg',
	arena: 'assets/audio/bgm/battle_arena.ogg'
};

const DEFAULT_SFX_PATHS: Record<BattleSfxCue, string> = {
	ui: 'assets/audio/sfx/ui.ogg',
	step: 'assets/audio/sfx/step.ogg',
	swing: 'assets/audio/sfx/swing.ogg',
	critSwing: 'assets/audio/sfx/critSwing.ogg',
	hit: 'assets/audio/sfx/hit.ogg',
	heavyHit: 'assets/audio/sfx/heavyHit.ogg',
	quickHit: 'assets/audio/sfx/quickHit.ogg',
	crit: 'assets/audio/sfx/crit.ogg',
	bow: 'assets/audio/sfx/bow.ogg',
	critBoom: 'assets/audio/sfx/critBoom.ogg',
	magic: 'assets/audio/sfx/magic.ogg',
	dodge: 'assets/audio/sfx/dodge.ogg',
	shield: 'assets/audio/sfx/shield.ogg',
	skill: 'assets/audio/sfx/skill.ogg',
	ko: 'assets/audio/sfx/ko.ogg',
	hpTick: 'assets/audio/sfx/hpTick.ogg'
};

export interface BattleAudioController {
	unlock: () => void;
	setMuted: (muted: boolean) => void;
	setBgmTrack: (track: BattleBgmTrack) => void;
	playBgm: (trackOverride?: BattleBgmTrack) => void;
	stopBgm: () => void;
	playSfx: (cue: BattleSfxCue, volume?: number) => void;
	destroy: () => void;
}

/**
 * Web Audio + looping OGG controller playing extracted PS1 TearRing Saga SFX and Battle BGMs.
 * Includes a retro synthesized fallback tone/noise generator if browser audio decoding fails.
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
		const vol = Math.max(0.05, Math.min(0.4, volume * 0.25));
		gain.gain.setValueAtTime(vol, now);

		if (cue === 'hpTick') {
			osc.type = 'square';
			osc.frequency.setValueAtTime(880, now);
			gain.gain.exponentialRampToValueAtTime(0.001, now + 0.035);
			osc.connect(gain).connect(ctx.destination);
			osc.start(now);
			osc.stop(now + 0.04);
			return;
		}
		if (cue === 'skill') {
			osc.type = 'triangle';
			osc.frequency.setValueAtTime(520, now);
			osc.frequency.exponentialRampToValueAtTime(1180, now + 0.16);
			gain.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
			osc.connect(gain).connect(ctx.destination);
			osc.start(now);
			osc.stop(now + 0.23);
			return;
		}
		osc.type = cue === 'magic' ? 'sine' : 'sawtooth';
		osc.frequency.setValueAtTime(cue === 'crit' || cue === 'ko' ? 190 : 320, now);
		osc.frequency.exponentialRampToValueAtTime(75, now + 0.14);
		gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
		osc.connect(gain).connect(ctx.destination);
		osc.start(now);
		osc.stop(now + 0.16);
	}

	function unlock() {
		ensureCtx();
		void loadManifestOnce();
		// Pre-warm core battle cues silently
		for (const cue of ['swing', 'hit', 'crit', 'dodge', 'skill', 'magic', 'ko', 'hpTick'] as BattleSfxCue[]) {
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
		destroy
	};
}
