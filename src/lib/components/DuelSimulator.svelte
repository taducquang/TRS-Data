<script lang="ts">
	import { onDestroy } from 'svelte';
	import {
		Dices,
		Flame,
		Pause,
		Play,
		RotateCcw,
		Shield,
		SlidersHorizontal,
		Sparkles,
		Swords,
		Volume2,
		VolumeX,
		Zap
	} from 'lucide-svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { loc } from '$lib/stores/i18n.svelte';
	import { assetUrl } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
	import {
		drawPs1BattleScript,
		getRecoloredSpriteSource,
		getScriptActiveMotionDx,
		getScriptDurationTicks,
		getScriptSignalAtTick,
		measureSpriteFootprint,
		type BattleAnimJson,
		type SpriteFootprint
	} from '$lib/utils/ps1BattleAnim';
	import {
		createBattleAudioController,
		type BattleBgmTrack
	} from '$lib/utils/ps1BattleAudio';
	import {
		DUEL_PRESETS,
		computeForecast,
		getFighterSkillIds,
		isMagicWeapon,
		isWeaponUsable,
		projectFighterStats,
		resolveBattleSprite,
		simulateDuel,
		type CombatForecast,
		type DuelMode,
		type DuelPreset,
		type DuelSide,
		type DuelStrike,
		type FighterConfig,
		type FighterStats
	} from '$lib/utils/duelEngine';
	import type {
		AnimationsManifest,
		BattleAnimationManifestItem,
		BattlePalettesData,
		BattleSpriteMapData,
		Character,
		LocalizedText,
		MechanicsCalculatorParams,
		TrsClass,
		TrsItem,
		TrsSkill,
		TrsTerrain
	} from '$lib/types';

	interface Props {
		characters: Character[];
		classes: TrsClass[];
		items: TrsItem[];
		skills: TrsSkill[];
		terrains: TrsTerrain[];
		animations: AnimationsManifest;
		spriteMap: BattleSpriteMapData;
		palettes?: BattlePalettesData | null;
		calcParams?: MechanicsCalculatorParams;
		onSelectCharacter?: (ch: Character) => void;
	}

	interface LoadedSpriteAssets {
		meta: BattleAnimationManifestItem;
		upalId: number;
		json: BattleAnimJson | null;
		img: HTMLImageElement | null;
	}

	interface FloatingPopup {
		id: number;
		x: number;
		y: number;
		text: string;
		color: string;
		age: number;
		maxAge: number;
	}

	interface SparkParticle {
		x: number;
		y: number;
		vx: number;
		vy: number;
		color: string;
		size: number;
		age: number;
		maxAge: number;
	}

	type ArenaPhase = 'idle' | 'approach' | 'strike' | 'return';

	interface ArenaAnimState {
		queue: DuelStrike[];
		queueIdx: number;
		phase: ArenaPhase;
		phaseElapsedMs: number;
		impactFired: boolean;
		attackSfxFired: boolean;
		lastSignalTickL: number;
		lastSignalTickR: number;
		leftScript: string;
		rightScript: string;
		leftTick: number;
		rightTick: number;
		leftAccMs: number;
		rightAccMs: number;
		leftRecoilMs: number;
		rightRecoilMs: number;
		camX: number;
		bgDimAlpha: number;
		skillAuraMs: number;
		skillAuraSide: DuelSide;
		bannerText: string;
		bannerColor: string;
		bannerAgeMs: number;
		shakeMs: number;
		flashAlpha: number;
		flashColor: string;
		koSide: DuelSide | null;
		popups: FloatingPopup[];
		sparks: SparkParticle[];
	}

	let {
		characters,
		classes,
		items,
		skills,
		terrains,
		animations,
		spriteMap,
		palettes = null,
		calcParams,
		onSelectCharacter
	}: Props = $props();

	const initialPreset = DUEL_PRESETS[0];

	let activePresetId = $state<string>(initialPreset.id);
	let selectedBg = $state<string>(initialPreset.bg);
	let range = $state<1 | 2>(initialPreset.range);
	let firstAttacker = $state<DuelSide>('left');
	let speed = $state<number>(1);
	let distinctTint = $state<boolean>(true);
	let bgmTrack = $state<BattleBgmTrack>('normal');
	let audioMuted = $state<boolean>(false);
	let flipLeft = $state<boolean>(true);
	let flipRight = $state<boolean>(false);

	const audioCtrl = createBattleAudioController();

	let leftConfig = $state<FighterConfig>({ ...initialPreset.left });
	let rightConfig = $state<FighterConfig>({ ...initialPreset.right });
	let leftCurrentHp = $state<number | null>(null);
	let rightCurrentHp = $state<number | null>(null);
	let displayLeftHp = $state<number>(35);
	let displayRightHp = $state<number>(35);
	let leftDullahanUsed = $state<boolean>(false);
	let rightDullahanUsed = $state<boolean>(false);

	let showLeftStatTune = $state<boolean>(false);
	let showRightStatTune = $state<boolean>(false);
	let showAllWeaponsLeft = $state<boolean>(false);
	let showAllWeaponsRight = $state<boolean>(false);

	let battleLog = $state<DuelStrike[]>([]);
	let lastResult = $state<{
		strikes: DuelStrike[];
		winner: DuelSide | null;
	} | null>(null);
	let isPlaying = $state<boolean>(false);
	let activeBanner = $state<{ text: string; color: string } | null>(null);

	let canvasEl = $state<HTMLCanvasElement | null>(null);
	let bgImg = $state<HTMLImageElement | null>(null);
	let leftSpriteAssets = $state<LoadedSpriteAssets | null>(null);
	let rightSpriteAssets = $state<LoadedSpriteAssets | null>(null);

	let nextPopupId = 1;
	const spriteJsonCache = new Map<string, BattleAnimJson>();
	const spriteImgCache = new Map<string, HTMLImageElement>();

	const arena: ArenaAnimState = {
		queue: [],
		queueIdx: 0,
		phase: 'idle',
		phaseElapsedMs: 0,
		impactFired: false,
		attackSfxFired: false,
		lastSignalTickL: -1,
		lastSignalTickR: -1,
		leftScript: 'M0_0',
		rightScript: 'M0_0',
		leftTick: 0,
		rightTick: 0,
		leftAccMs: 0,
		rightAccMs: 0,
		leftRecoilMs: 0,
		rightRecoilMs: 0,
		camX: 128,
		bgDimAlpha: 0,
		skillAuraMs: 0,
		skillAuraSide: 'left',
		bannerText: '',
		bannerColor: '#f6d365',
		bannerAgeMs: 0,
		shakeMs: 0,
		flashAlpha: 0,
		flashColor: '#ffffff',
		koSide: null,
		popups: [],
		sparks: []
	};

	const charactersById = $derived(new Map(characters.map((c) => [c.id, c])));
	const classesById = $derived(new Map(classes.map((c) => [c.id, c])));
	const itemsById = $derived(new Map(items.map((i) => [i.id, i])));
	const skillsById = $derived(new Map(skills.map((s) => [s.id, s])));
	const terrainsById = $derived(new Map(terrains.map((tr) => [tr.id, tr])));

	const cleanBgs = $derived(
		animations.battleBackgrounds.filter((bg) => !bg.includes('_layer'))
	);

	const selectableCharacters = $derived.by(() => {
		return [...characters]
			.filter((c) => c.rosterGroup !== 'common_enemy' && (c.portraitPath || c.isPlayable || c.rosterGroup === 'boss'))
			.sort((a, b) => {
				if (a.isPlayable !== b.isPlayable) return a.isPlayable ? -1 : 1;
				return a.id - b.id;
			});
	});

	const allWeapons = $derived(items.filter(isWeaponUsable));

	function getSideClasses(charId: number): TrsClass[] {
		const ch = charactersById.get(charId);
		const ids = new Set<number>();
		if (ch?.defaultClassId) ids.add(ch.defaultClassId);
		for (const step of ch?.promotion?.steps ?? []) {
			if (step.targetClassId) ids.add(step.targetClassId);
		}
		if (charId === 37) ids.add(69); // Holmes promotion
		if (charId === 1) ids.add(68);
		const matched = [...ids].map((id) => classesById.get(id)).filter((c): c is TrsClass => Boolean(c));
		return matched.length > 0 ? matched : classes.filter((c) => !c.unitTypeFlags?.[9]).slice(0, 35);
	}

	function getSideWeapons(charId: number, classId: number, includeAll: boolean): TrsItem[] {
		if (includeAll) return allWeapons;
		const cls = classesById.get(classId);
		const wf = cls?.weaponFlags ?? [];
		const list = allWeapons.filter((w) => {
			if (w.exclusiveCharId && w.exclusiveCharId !== charId && !(w.exclusiveCharIds?.includes(charId))) {
				return false;
			}
			return w.type >= 0 && w.type < wf.length ? Boolean(wf[w.type]) : true;
		});
		return list.length > 0 ? list : allWeapons.slice(0, 30);
	}

	const leftChar = $derived(charactersById.get(leftConfig.charId) ?? null);
	const rightChar = $derived(charactersById.get(rightConfig.charId) ?? null);
	const leftClass = $derived(classesById.get(leftConfig.classId) ?? null);
	const rightClass = $derived(classesById.get(rightConfig.classId) ?? null);
	const leftWeapon = $derived(itemsById.get(leftConfig.weaponId) ?? allWeapons[0] ?? null);
	const rightWeapon = $derived(itemsById.get(rightConfig.weaponId) ?? allWeapons[0] ?? null);
	const leftTerrain = $derived(terrainsById.get(leftConfig.terrainId) ?? terrains[0] ?? null);
	const rightTerrain = $derived(terrainsById.get(rightConfig.terrainId) ?? terrains[0] ?? null);

	const leftStats = $derived.by(() => {
		const proj = projectFighterStats(leftChar, leftClass, leftConfig.level, leftConfig.customStats);
		const hp = leftCurrentHp === null ? proj.maxHp : Math.max(0, Math.min(proj.maxHp, leftCurrentHp));
		return { ...proj, hp };
	});

	const rightStats = $derived.by(() => {
		const proj = projectFighterStats(rightChar, rightClass, rightConfig.level, rightConfig.customStats);
		const hp = rightCurrentHp === null ? proj.maxHp : Math.max(0, Math.min(proj.maxHp, rightCurrentHp));
		return { ...proj, hp };
	});

	const leftSkillIds = $derived(getFighterSkillIds(leftChar, leftClass, leftConfig.level));
	const rightSkillIds = $derived(getFighterSkillIds(rightChar, rightClass, rightConfig.level));

	const leftForecast = $derived<CombatForecast>(
		computeForecast(
			leftStats,
			rightStats,
			leftWeapon,
			rightWeapon,
			leftConfig,
			rightConfig,
			leftSkillIds,
			rightSkillIds,
			leftClass,
			rightClass,
			rightTerrain,
			skillsById,
			range,
			calcParams
		)
	);

	const rightForecast = $derived<CombatForecast>(
		computeForecast(
			rightStats,
			leftStats,
			rightWeapon,
			leftWeapon,
			rightConfig,
			leftConfig,
			rightSkillIds,
			leftSkillIds,
			rightClass,
			leftClass,
			leftTerrain,
			skillsById,
			range,
			calcParams
		)
	);

	const leftSpriteMatch = $derived(
		resolveBattleSprite(
			leftConfig.charId,
			leftConfig.classId,
			leftWeapon,
			animations,
			spriteMap,
			leftChar?.isFemale ?? false,
			leftConfig.spriteOverride || undefined
		)
	);

	const rightSpriteMatch = $derived(
		resolveBattleSprite(
			rightConfig.charId,
			rightConfig.classId,
			rightWeapon,
			animations,
			spriteMap,
			rightChar?.isFemale ?? false,
			rightConfig.spriteOverride || undefined
		)
	);

	const sameSpriteAndPalette = $derived(
		Boolean(
			leftSpriteMatch.item &&
				rightSpriteMatch.item &&
				leftSpriteMatch.item.id === rightSpriteMatch.item.id &&
				leftSpriteMatch.upalId === rightSpriteMatch.upalId
		)
	);

	// Sync displayed HP bars when idle & stats change
	$effect(() => {
		if (!isPlaying && arena.phase === 'idle') {
			displayLeftHp = leftStats.hp;
			displayRightHp = rightStats.hp;
			arena.koSide = leftStats.hp <= 0 ? 'left' : rightStats.hp <= 0 ? 'right' : null;
		}
	});

	// Load background image
	$effect(() => {
		const bg = selectedBg;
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

	async function loadSpriteAssets(
		item: BattleAnimationManifestItem | null,
		upalId: number,
		setter: (v: LoadedSpriteAssets | null) => void,
		isCancelled: () => boolean
	) {
		if (!item) {
			setter(null);
			return;
		}
		let img = spriteImgCache.get(item.id) ?? null;
		let json = spriteJsonCache.get(item.id) ?? null;

		if (img && json) {
			setter({ meta: item, upalId, json, img });
			return;
		}

		const imgPromise = img
			? Promise.resolve(img)
			: new Promise<HTMLImageElement | null>((resolve) => {
					const el = new Image();
					el.onload = () => {
						spriteImgCache.set(item.id, el);
						resolve(el);
					};
					el.onerror = () => resolve(null);
					el.src = assetUrl(item.sheet);
				});

		const jsonPromise = json
			? Promise.resolve(json)
			: fetch(assetUrl(item.data))
					.then((r) => (r.ok ? (r.json() as Promise<BattleAnimJson>) : null))
					.then((d) => {
						if (d) spriteJsonCache.set(item.id, d);
						return d;
					})
					.catch(() => null);

		const [loadedImg, loadedJson] = await Promise.all([imgPromise, jsonPromise]);
		if (!isCancelled()) {
			setter({ meta: item, upalId, json: loadedJson, img: loadedImg });
		}
	}

	$effect(() => {
		const item = leftSpriteMatch.item;
		const upalId = leftSpriteMatch.upalId;
		let cancelled = false;
		loadSpriteAssets(
			item,
			upalId,
			(v) => (leftSpriteAssets = v),
			() => cancelled
		);
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		const item = rightSpriteMatch.item;
		const upalId = rightSpriteMatch.upalId;
		let cancelled = false;
		loadSpriteAssets(
			item,
			upalId,
			(v) => (rightSpriteAssets = v),
			() => cancelled
		);
		return () => {
			cancelled = true;
		};
	});

	function stopPlaybackResetArena(clearLog = false) {
		isPlaying = false;
		audioCtrl.stopBgm();
		arena.queue = [];
		arena.queueIdx = 0;
		arena.phase = 'idle';
		arena.phaseElapsedMs = 0;
		arena.impactFired = false;
		arena.attackSfxFired = false;
		arena.lastSignalTickL = -1;
		arena.lastSignalTickR = -1;
		arena.leftScript = 'M0_0';
		arena.rightScript = 'M0_0';
		arena.leftTick = 0;
		arena.rightTick = 0;
		arena.leftRecoilMs = 0;
		arena.rightRecoilMs = 0;
		arena.skillAuraMs = 0;
		arena.bgDimAlpha = 0;
		arena.bannerText = '';
		arena.bannerAgeMs = 0;
		activeBanner = null;
		arena.shakeMs = 0;
		arena.flashAlpha = 0;
		arena.popups = [];
		arena.sparks = [];
		if (clearLog) {
			battleLog = [];
			lastResult = null;
		}
	}

	function onChangeWeapon(side: DuelSide, wid: number) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		const w = itemsById.get(wid) ?? null;
		if (side === 'left') {
			leftConfig = { ...leftConfig, weaponId: wid, spriteOverride: '' };
		} else {
			rightConfig = { ...rightConfig, weaponId: wid, spriteOverride: '' };
		}
		if (w) {
			if (range < w.minRange && w.minRange <= 2) {
				range = 2;
			} else if (range > w.maxRange && w.maxRange >= 1) {
				range = 1;
			}
		}
		audioCtrl.playSfx('ui', 0.45);
	}

	function applyPreset(preset: DuelPreset) {
		stopPlaybackResetArena(true);
		activePresetId = preset.id;
		selectedBg = preset.bg;
		range = preset.range;
		firstAttacker = 'left';
		flipLeft = true;
		flipRight = false;
		leftConfig = { ...preset.left };
		rightConfig = { ...preset.right };
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
	}

	function resetHpOnly() {
		stopPlaybackResetArena(true);
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
		arena.koSide = null;
	}

	function swapSides() {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		const prevLeft = leftConfig;
		const prevLeftHp = leftCurrentHp;
		const prevLeftDul = leftDullahanUsed;
		leftConfig = rightConfig;
		rightConfig = prevLeft;
		leftCurrentHp = rightCurrentHp;
		rightCurrentHp = prevLeftHp;
		leftDullahanUsed = rightDullahanUsed;
		rightDullahanUsed = prevLeftDul;
	}

	function pickRandomDuel() {
		const pool = selectableCharacters.filter((c) => c.isPlayable || c.rosterGroup === 'boss');
		if (pool.length < 2) return;
		const pickOne = () => pool[Math.floor(Math.random() * pool.length)];
		const c1 = pickOne();
		let c2 = pickOne();
		if (c2.id === c1.id) c2 = pool[(pool.indexOf(c1) + 1) % pool.length];

		const makeCfg = (c: Character): FighterConfig => {
			const cls = getSideClasses(c.id)[0];
			const clsId = cls?.id ?? c.defaultClassId ?? 67;
			const wpns = getSideWeapons(c.id, clsId, false);
			const wpnId = c.startingWeapons?.[0]?.itemId ?? wpns[0]?.id ?? allWeapons[0]?.id ?? 1;
			return {
				charId: c.id,
				classId: clsId,
				level: Math.max(c.baseLevel ?? 1, 14),
				weaponId: wpnId,
				terrainId: 0,
				kills: 20,
				supportBonus: 0,
				charisma: false,
				spriteOverride: ''
			};
		};

		stopPlaybackResetArena(true);
		activePresetId = 'random';
		leftConfig = makeCfg(c1);
		rightConfig = makeCfg(c2);
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
		if (cleanBgs.length > 0) {
			selectedBg = cleanBgs[Math.floor(Math.random() * Math.min(25, cleanBgs.length))];
		}
	}

	function onSelectCharacterForSide(side: DuelSide, nextCharId: number) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		const ch = charactersById.get(nextCharId);
		const sideClasses = getSideClasses(nextCharId);
		const clsId = sideClasses[0]?.id ?? ch?.defaultClassId ?? 67;
		const wpns = getSideWeapons(nextCharId, clsId, false);
		const prefWpnId = ch?.startingWeapons?.[0]?.itemId;
		const wpnId =
			prefWpnId && wpns.some((w) => w.id === prefWpnId)
				? prefWpnId
				: wpns[0]?.id ?? allWeapons[0]?.id ?? 1;

		const nextCfg: FighterConfig = {
			charId: nextCharId,
			classId: clsId,
			level: Math.max(ch?.baseLevel ?? 1, 12),
			weaponId: wpnId,
			terrainId: 0,
			kills: 25,
			supportBonus: 0,
			charisma: getFighterSkillIds(ch, classesById.get(clsId), 15).includes(23),
			spriteOverride: ''
		};
		if (side === 'left') {
			leftConfig = nextCfg;
			leftCurrentHp = null;
			leftDullahanUsed = false;
		} else {
			rightConfig = nextCfg;
			rightCurrentHp = null;
			rightDullahanUsed = false;
		}
	}

	function onChangeClass(side: DuelSide, nextClassId: number) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		const cfg = side === 'left' ? leftConfig : rightConfig;
		const wpns = getSideWeapons(cfg.charId, nextClassId, false);
		const keepWpn = wpns.some((w) => w.id === cfg.weaponId) ? cfg.weaponId : (wpns[0]?.id ?? cfg.weaponId);
		const updated: FighterConfig = {
			...cfg,
			classId: nextClassId,
			weaponId: keepWpn,
			spriteOverride: '',
			customStats: undefined
		};
		if (side === 'left') {
			leftConfig = updated;
			leftCurrentHp = null;
		} else {
			rightConfig = updated;
			rightCurrentHp = null;
		}
	}

	function updateCustomStat(side: DuelSide, key: keyof FighterStats, value: number) {
		stopPlaybackResetArena(false);
		const cfg = side === 'left' ? leftConfig : rightConfig;
		const updated: FighterConfig = {
			...cfg,
			customStats: {
				...(cfg.customStats ?? {}),
				[key]: Math.max(0, value)
			}
		};
		if (side === 'left') {
			leftConfig = updated;
			if (key === 'maxHp' || key === 'hp') leftCurrentHp = null;
		} else {
			rightConfig = updated;
			if (key === 'maxHp' || key === 'hp') rightCurrentHp = null;
		}
	}

	function hasActiveTracks(assets: LoadedSpriteAssets | null, scriptName: string): boolean {
		const sc = assets?.json?.scripts?.[scriptName];
		return Boolean(sc?.tracks?.some((t) => t.active && t.steps.length > 0));
	}

	function pickScriptName(assets: LoadedSpriteAssets | null, preferred: string[]): string {
		for (const k of preferred) {
			if (hasActiveTracks(assets, k)) {
				return k;
			}
		}
		return 'M0_0';
	}

	function scriptHasChainedOverlay(assets: LoadedSpriteAssets | null, scriptName: string): boolean {
		const chained = assets?.json?.scripts?.[scriptName]?.chainedScripts;
		if (!chained) return false;
		if (Array.isArray(chained)) return chained.some((b) => Number(b) > 0);
		if (typeof chained === 'string') {
			try {
				const bin = atob(chained);
				for (let i = 0; i < bin.length; i++) if (bin.charCodeAt(i) > 0) return true;
			} catch {
				return false;
			}
		}
		return false;
	}

	function scriptDurationTicks(assets: LoadedSpriteAssets | null, scriptName: string): number {
		return getScriptDurationTicks(assets?.json, scriptName);
	}

	function beginStrikeAtIndex(idx: number) {
		if (idx >= arena.queue.length) {
			arena.phase = 'idle';
			arena.phaseElapsedMs = 0;
			arena.leftScript = 'M0_0';
			arena.rightScript = 'M0_0';
			arena.leftRecoilMs = 0;
			arena.rightRecoilMs = 0;
			isPlaying = false;
			if (lastResult?.winner) {
				arena.koSide = lastResult.winner === 'left' ? 'right' : 'left';
				const wName =
					lastResult.winner === 'left'
						? loc(leftChar?.name ?? { en: 'Left', ja: '左', vi: 'Trái' })
						: loc(rightChar?.name ?? { en: 'Right', ja: '右', vi: 'Phải' });
				arena.bannerText = `${wName.toUpperCase()} WINS!`;
				arena.bannerColor = '#ffd166';
				arena.bannerAgeMs = 1800;
				activeBanner = { text: arena.bannerText, color: arena.bannerColor };
				audioCtrl.playSfx('ko', 0.8);
			}
			audioCtrl.stopBgm();
			return;
		}

		const strike = arena.queue[idx];
		arena.queueIdx = idx;
		arena.phase = 'approach';
		arena.phaseElapsedMs = 0;
		arena.impactFired = false;
		arena.attackSfxFired = false;
		arena.lastSignalTickL = -1;
		arena.lastSignalTickR = -1;

		const atkAssets = strike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
		const atkWpn = strike.attacker === 'left' ? leftWeapon : rightWeapon;
		const isRangedOrMagic = range === 2 || isMagicWeapon(atkWpn) || atkWpn?.type === 3;
		const approachScript = isRangedOrMagic
			? 'M0_0'
			: pickScriptName(atkAssets, ['M0_1', 'M0_0']);
		if (strike.attacker === 'left') {
			arena.leftScript = approachScript;
			arena.leftTick = 0;
			arena.rightScript = 'M0_0';
		} else {
			arena.rightScript = approachScript;
			arena.rightTick = 0;
			arena.leftScript = 'M0_0';
		}
		if (!isRangedOrMagic) {
			audioCtrl.playSfx('step', 0.45);
		}

		if (strike.skillProcName) {
			arena.bannerText = `★ ${loc(strike.skillProcName).toUpperCase()} ★`;
			arena.bannerColor = '#7dd3fc';
			arena.bannerAgeMs = 1300;
			activeBanner = { text: arena.bannerText, color: arena.bannerColor };
			arena.skillAuraMs = 950;
			arena.skillAuraSide = strike.attacker;
			audioCtrl.playSfx('skill', 0.8);
		} else if (strike.crit) {
			arena.bannerText = '★ CRITICAL! ★';
			arena.bannerColor = '#fbbf24';
			arena.bannerAgeMs = 1000;
			activeBanner = { text: arena.bannerText, color: arena.bannerColor };
		}

		battleLog = [...battleLog, strike];
	}

	function launchDuel(mode: DuelMode) {
		if (leftStats.hp <= 0 || rightStats.hp <= 0) {
			leftCurrentHp = null;
			rightCurrentHp = null;
			leftDullahanUsed = false;
			rightDullahanUsed = false;
		}

		audioCtrl.unlock();

		const sim = simulateDuel(
			{
				name: leftChar?.name ?? { en: 'Left Fighter', ja: '左ユニット', vi: 'Đấu sĩ Trái' },
				config: leftConfig,
				stats: leftStats,
				weapon: leftWeapon,
				cls: leftClass,
				terrain: leftTerrain,
				skills: leftSkillIds,
				dullahanUsed: leftDullahanUsed
			},
			{
				name: rightChar?.name ?? { en: 'Right Fighter', ja: '右ユニット', vi: 'Đấu sĩ Phải' },
				config: rightConfig,
				stats: rightStats,
				weapon: rightWeapon,
				cls: rightClass,
				terrain: rightTerrain,
				skills: rightSkillIds,
				dullahanUsed: rightDullahanUsed
			},
			{
				mode,
				firstAttacker,
				range,
				skillsById,
				params: calcParams
			}
		);

		lastResult = { strikes: sim.strikes, winner: sim.winner };
		leftDullahanUsed = sim.leftDullahanUsed;
		rightDullahanUsed = sim.rightDullahanUsed;

		arena.queue = sim.strikes;
		arena.koSide = null;
		arena.popups = [];
		arena.sparks = [];
		battleLog = [];
		isPlaying = sim.strikes.length > 0;
		if (sim.strikes.length > 0) {
			const autoTrack =
				bgmTrack === 'normal' &&
				(leftChar?.rosterGroup === 'boss' || rightChar?.rosterGroup === 'boss')
					? 'boss'
					: bgmTrack;
			audioCtrl.playBgm(autoTrack);
			beginStrikeAtIndex(0);
		}
	}

	function replayLast() {
		if (!lastResult || lastResult.strikes.length === 0) {
			launchDuel('round');
			return;
		}
		audioCtrl.unlock();
		const autoTrack =
			bgmTrack === 'normal' &&
			(leftChar?.rosterGroup === 'boss' || rightChar?.rosterGroup === 'boss')
				? 'boss'
				: bgmTrack;
		audioCtrl.playBgm(autoTrack);

		const first = lastResult.strikes[0];
		displayLeftHp = first.attacker === 'left' ? first.atkHpBefore : first.defHpBefore;
		displayRightHp = first.attacker === 'right' ? first.atkHpBefore : first.defHpBefore;
		arena.queue = lastResult.strikes;
		arena.koSide = null;
		arena.popups = [];
		arena.sparks = [];
		battleLog = [];
		isPlaying = true;
		beginStrikeAtIndex(0);
	}

	function spawnImpactEffects(strike: DuelStrike, x: number, y: number) {
		if (strike.miss) {
			audioCtrl.playSfx('dodge', 0.65);
			arena.popups.push({
				id: nextPopupId++,
				x,
				y: y - 42,
				text: 'MISS',
				color: '#e2e8f0',
				age: 0,
				maxAge: 950
			});
			return;
		}

		if (strike.crit) {
			audioCtrl.playSfx('crit', 0.85);
			audioCtrl.playSfx('critBoom', 0.65);
		} else if (strike.shieldProc) {
			audioCtrl.playSfx('shield', 0.8);
		} else if (strike.damage >= 16 || strike.skillProcId !== null) {
			audioCtrl.playSfx('heavyHit', 0.78);
		} else {
			audioCtrl.playSfx('hit', 0.75);
		}

		arena.shakeMs = strike.crit || strike.skillProcId !== null ? 300 : 160;
		arena.flashAlpha = strike.crit ? 0.56 : strike.skillProcId !== null ? 0.44 : 0.24;
		arena.flashColor = strike.skillProcId !== null ? '#bae6fd' : strike.crit ? '#fef08a' : '#ffffff';

		const count = strike.crit || strike.skillProcId !== null ? 18 : 10;
		for (let i = 0; i < count; i++) {
			const ang = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.4;
			const spd = (strike.crit ? 95 : 65) + Math.random() * 85;
			arena.sparks.push({
				x,
				y: y - 16,
				vx: Math.cos(ang) * spd,
				vy: Math.sin(ang) * spd - 20,
				color:
					strike.skillProcId !== null
						? '#38bdf8'
						: strike.crit
							? '#facc15'
							: '#fb923c',
				size: strike.crit ? 3 : 2,
				age: 0,
				maxAge: 360 + Math.random() * 140
			});
		}

		const label = strike.crit
			? `CRIT -${strike.damage}!`
			: strike.shieldProc
				? `SHIELD -${strike.damage}`
				: strike.schramHalved
					? `-${strike.damage} (½)`
					: `-${strike.damage}`;
		arena.popups.push({
			id: nextPopupId++,
			x,
			y: y - 44,
			text: label,
			color: strike.crit ? '#fde047' : strike.shieldProc ? '#93c5fd' : '#fca5a5',
			age: 0,
			maxAge: 1050
		});

		if (strike.dullahanRevive) {
			audioCtrl.playSfx('skill', 0.85);
			arena.bannerText = '*DULLAHAN REVIVE!';
			arena.bannerColor = '#facc15';
			arena.bannerAgeMs = 1350;
			activeBanner = { text: arena.bannerText, color: arena.bannerColor };
			arena.popups.push({
				id: nextPopupId++,
				x,
				y: y - 64,
				text: 'REVIVE!',
				color: '#fde047',
				age: 0,
				maxAge: 1200
			});
		}
	}

	const LOOPING_SCRIPTS = new Set(['M0_0', 'M0_1']);

	function getFootprintForAssets(assets: LoadedSpriteAssets | null): SpriteFootprint {
		if (!assets?.img) {
			return {
				footOffsetY: 34,
				shadowOffsetX: 0,
				shadowRadiusX: 18,
				spriteHeight: 72,
				isFloating: false
			};
		}
		const source = getRecoloredSpriteSource(assets.img, assets.meta.id, assets.upalId, palettes);
		return measureSpriteFootprint(source, assets.json, assets.meta.id);
	}

	function drawFighterSprite(
		ctx: CanvasRenderingContext2D,
		assets: LoadedSpriteAssets | null,
		scriptName: string,
		tVal: number,
		centerX: number,
		originY: number,
		flip: boolean,
		tintFilter: string,
		alpha: number
	) {
		if (!assets?.img || alpha <= 0.01) return;
		const source = getRecoloredSpriteSource(assets.img, assets.meta.id, assets.upalId, palettes);
		drawPs1BattleScript(ctx, source, assets.json, scriptName, tVal, centerX, originY, {
			flipX: flip,
			filter: tintFilter,
			alpha,
			includeChained: true,
			loop: LOOPING_SCRIPTS.has(scriptName)
		});
	}

	// Main 60fps Battle Canvas Loop
	let rafHandle = 0;

	$effect(() => {
		const canvas = canvasEl;
		if (!canvas) return;
		const ctx = canvas.getContext('2d');
		if (!ctx) return;

		let lastNow = performance.now();

		const renderFrame = (now: number) => {
			const rawDt = Math.min(80, now - lastNow);
			lastNow = now;
			const dt = rawDt * speed;
			const tickIntervalMs = 1000 / 30;

			// Advance sprite script ticks (~30 ticks/s base)
			arena.leftAccMs += dt;
			while (arena.leftAccMs >= tickIntervalMs) {
				arena.leftAccMs -= tickIntervalMs;
				arena.leftTick += 1;
			}
			arena.rightAccMs += dt;
			while (arena.rightAccMs >= tickIntervalMs) {
				arena.rightAccMs -= tickIntervalMs;
				arena.rightTick += 1;
			}

			// Revert defender dodge animation cleanly back to idle M0_0 once finished
			if (arena.leftScript === 'M0_4' && leftSpriteAssets) {
				const dDur = scriptDurationTicks(leftSpriteAssets, 'M0_4');
				if (arena.leftTick >= dDur) {
					arena.leftScript = 'M0_0';
					arena.leftTick = 0;
				}
			}
			if (arena.rightScript === 'M0_4' && rightSpriteAssets) {
				const dDur = scriptDurationTicks(rightSpriteAssets, 'M0_4');
				if (arena.rightTick >= dDur) {
					arena.rightScript = 'M0_0';
					arena.rightTick = 0;
				}
			}

			// World coordinates on 640x240 PS1 battle BG stage (visible camera viewport 384x240, idle camX=128)
			const baseLeftWorldX = 250;
			const baseRightWorldX = 390;
			const groundY = 192;
			let leftWorldX = baseLeftWorldX;
			let rightWorldX = baseRightWorldX;
			let targetCamX = 128;
			let targetDimAlpha = 0;
			let arrowProgress: number | null = null;
			let arrowFrom: DuelSide = 'left';
			let arrowKind: 'bow' | 'thrown' = 'bow';

			const curStrike = arena.queue[arena.queueIdx] ?? null;

			if (isPlaying && curStrike) {
				arena.phaseElapsedMs += dt;
				const atkWpn = curStrike.attacker === 'left' ? leftWeapon : rightWeapon;
				const isMagic = isMagicWeapon(atkWpn);
				const isBow = atkWpn?.type === 3;
				const isRangedOrMagic = range === 2 || isMagic || isBow;
				const atkAssets = curStrike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
				const defAssets = curStrike.defender === 'left' ? leftSpriteAssets : rightSpriteAssets;
				const dir = curStrike.attacker === 'left' ? 1 : -1;

				const approachDur = isRangedOrMagic ? 150 : 320;
				const strikeTicks = scriptDurationTicks(atkAssets, curStrike.scriptName);
				const strikeDur = Math.max(380, strikeTicks * tickIntervalMs);
				const returnDur = isRangedOrMagic ? 150 : 280;
				const meleeReach = 92; // Leaves authentic PS1 weapon clash separation without overlapping torsos

				if (arena.phase === 'approach') {
					const p = Math.min(1, arena.phaseElapsedMs / approachDur);
					const dash = isRangedOrMagic ? 0 : p * meleeReach;
					if (curStrike.attacker === 'left') leftWorldX = baseLeftWorldX + dash;
					else rightWorldX = baseRightWorldX - dash;

					targetCamX = isRangedOrMagic ? 128 - dir * 24 : 128 + dir * 32 * p;
					if (curStrike.skillProcId !== null) targetDimAlpha = 0.42;
					else if (curStrike.crit) targetDimAlpha = 0.25;

					if (p >= 1) {
						arena.phase = 'strike';
						arena.phaseElapsedMs = 0;
						const sc = pickScriptName(atkAssets, [curStrike.scriptName, 'M1_0', 'M0_0']);
						if (curStrike.attacker === 'left') {
							arena.leftScript = sc;
							arena.leftTick = 0;
						} else {
							arena.rightScript = sc;
							arena.rightTick = 0;
						}
						if (!arena.attackSfxFired) {
							arena.attackSfxFired = true;
							if (isMagic) audioCtrl.playSfx('magic', 0.72);
							else if (isBow) audioCtrl.playSfx('bow', 0.72);
							else if (curStrike.crit) audioCtrl.playSfx('critSwing', 0.72);
							else audioCtrl.playSfx('swing', 0.65);
						}
					}
				} else if (arena.phase === 'strike') {
					const p = Math.min(1, arena.phaseElapsedMs / strikeDur);
					const holdOffset = isRangedOrMagic ? 0 : meleeReach;
					if (curStrike.attacker === 'left') leftWorldX = baseLeftWorldX + holdOffset;
					else rightWorldX = baseRightWorldX - holdOffset;

					// Smooth camera pan: focus target on ranged/magic or follow melee engagement + dodge
					const dodgePan = curStrike.miss && p >= 0.45 ? dir * 14 : 0;
					targetCamX = isRangedOrMagic
						? 128 + (p < 0.35 ? -dir * 22 : dir * 34) + dodgePan
						: 128 + dir * 36 + dodgePan;

					if (curStrike.skillProcId !== null) targetDimAlpha = 0.52;
					else if (curStrike.crit || isMagic) targetDimAlpha = 0.36;

					// PS1 B.BIN frameFlags signal processing for flashes/dimming/shake
					const atkTick = curStrike.attacker === 'left' ? arena.leftTick : arena.rightTick;
					const lastSig = curStrike.attacker === 'left' ? arena.lastSignalTickL : arena.lastSignalTickR;
					if (atkTick !== lastSig) {
						if (curStrike.attacker === 'left') arena.lastSignalTickL = atkTick;
						else arena.lastSignalTickR = atkTick;
						const sig = getScriptSignalAtTick(atkAssets?.json, curStrike.scriptName, atkTick);
						if (sig.dim) targetDimAlpha = Math.max(targetDimAlpha, 0.45);
						if (sig.flash) {
							arena.flashAlpha = Math.max(arena.flashAlpha, 0.25);
							arena.flashColor = '#ffffff';
						}
						if (sig.shake) arena.shakeMs = Math.max(arena.shakeMs, 110);
					}

					// Only draw physical arrow/javelin projectile when the script has no M2_* spell/overlay
					const hasM2Overlay = scriptHasChainedOverlay(atkAssets, curStrike.scriptName);
					if (
						isRangedOrMagic &&
						!isMagic &&
						!hasM2Overlay &&
						p >= 0.28 &&
						p <= 0.68
					) {
						arrowProgress = (p - 0.28) / 0.4;
						arrowFrom = curStrike.attacker;
						arrowKind = isBow ? 'bow' : 'thrown';
					}

					// Trigger impact once at ~52% of attack animation
					if (!arena.impactFired && p >= 0.52) {
						arena.impactFired = true;
						const defWorldX = curStrike.defender === 'left' ? leftWorldX : rightWorldX;
						spawnImpactEffects(curStrike, defWorldX - arena.camX, groundY - 40);

						// Apply HP change to actual fighter state
						leftCurrentHp =
							curStrike.attacker === 'left' ? curStrike.atkHpAfter : curStrike.defHpAfter;
						rightCurrentHp =
							curStrike.attacker === 'right' ? curStrike.atkHpAfter : curStrike.defHpAfter;

						if (curStrike.miss) {
							const dodgeScript = pickScriptName(defAssets, ['M0_4', 'M0_0']);
							if (curStrike.defender === 'left') {
								arena.leftScript = dodgeScript;
								arena.leftTick = 0;
							} else {
								arena.rightScript = dodgeScript;
								arena.rightTick = 0;
							}
						} else {
							// Crisp PS1 hit-recoil without swapping to run animation
							if (curStrike.defender === 'left') arena.leftRecoilMs = 200;
							else arena.rightRecoilMs = 200;
						}
					}

					if (p >= 1) {
						arena.phase = 'return';
						arena.phaseElapsedMs = 0;
						if (curStrike.defender === 'left' && arena.leftScript !== 'M0_4') arena.leftScript = 'M0_0';
						if (curStrike.defender === 'right' && arena.rightScript !== 'M0_4') arena.rightScript = 'M0_0';
						const retScript = isRangedOrMagic
							? 'M0_0'
							: pickScriptName(atkAssets, ['M0_7', 'M0_1', 'M0_0']);
						if (curStrike.attacker === 'left') {
							arena.leftScript = retScript;
							arena.leftTick = 0;
						} else {
							arena.rightScript = retScript;
							arena.rightTick = 0;
						}
					}
				} else if (arena.phase === 'return') {
					const p = Math.min(1, arena.phaseElapsedMs / returnDur);
					const dash = isRangedOrMagic ? 0 : meleeReach * (1 - p);
					if (curStrike.attacker === 'left') leftWorldX = baseLeftWorldX + dash;
					else rightWorldX = baseRightWorldX - dash;

					targetCamX = 128 + (arena.camX - 128) * (1 - p);
					targetDimAlpha = 0;

					if (p >= 1) {
						beginStrikeAtIndex(arena.queueIdx + 1);
					}
				}
			}

			// Smooth camera & background dimming transitions
			arena.camX += (targetCamX - arena.camX) * Math.min(1, rawDt * 0.012);
			arena.bgDimAlpha += (targetDimAlpha - arena.bgDimAlpha) * Math.min(1, rawDt * 0.014);
			if (arena.leftRecoilMs > 0) arena.leftRecoilMs = Math.max(0, arena.leftRecoilMs - rawDt);
			if (arena.rightRecoilMs > 0) arena.rightRecoilMs = Math.max(0, arena.rightRecoilMs - rawDt);
			if (arena.skillAuraMs > 0) arena.skillAuraMs = Math.max(0, arena.skillAuraMs - rawDt);

			// Smooth PS1 segmented HP drain + subtle tick audio
			const prevDispL = Math.round(displayLeftHp);
			const prevDispR = Math.round(displayRightHp);
			const targetL = leftStats.hp;
			const targetR = rightStats.hp;
			displayLeftHp += (targetL - displayLeftHp) * Math.min(1, rawDt * 0.018);
			displayRightHp += (targetR - displayRightHp) * Math.min(1, rawDt * 0.018);
			if (Math.abs(targetL - displayLeftHp) < 0.08) displayLeftHp = targetL;
			if (Math.abs(targetR - displayRightHp) < 0.08) displayRightHp = targetR;
			if (Math.round(displayLeftHp) < prevDispL || Math.round(displayRightHp) < prevDispR) {
				audioCtrl.playSfx('hpTick', 0.28);
			}

			// Decay VFX timers
			if (arena.shakeMs > 0) arena.shakeMs = Math.max(0, arena.shakeMs - rawDt);
			if (arena.flashAlpha > 0) arena.flashAlpha = Math.max(0, arena.flashAlpha - rawDt * 0.0022);
			if (arena.bannerAgeMs > 0) {
				arena.bannerAgeMs = Math.max(0, arena.bannerAgeMs - rawDt);
				if (arena.bannerAgeMs === 0) {
					arena.bannerText = '';
					activeBanner = null;
				}
			}
			arena.popups = arena.popups
				.map((pp) => ({ ...pp, age: pp.age + rawDt, y: pp.y - rawDt * 0.025 }))
				.filter((pp) => pp.age < pp.maxAge);
			arena.sparks = arena.sparks
				.map((sp) => ({
					...sp,
					age: sp.age + rawDt,
					x: sp.x + (sp.vx * rawDt) / 1000,
					y: sp.y + (sp.vy * rawDt) / 1000,
					vy: sp.vy + rawDt * 0.22
				}))
				.filter((sp) => sp.age < sp.maxAge);

			// --- Draw Arena Canvas (384x240 logical viewport panning 640x240 PS1 battle BG) ---
			const cw = canvas.width;
			const ch = canvas.height;
			ctx.imageSmoothingEnabled = false;
			ctx.clearRect(0, 0, cw, ch);

			const shakeX = arena.shakeMs > 0 ? Math.round((Math.random() - 0.5) * 6) : 0;
			const shakeY = arena.shakeMs > 0 ? Math.round((Math.random() - 0.5) * 4) : 0;
			ctx.save();
			ctx.translate(shakeX, shakeY);

			const camCropX = Math.max(0, Math.min(640 - cw, Math.round(arena.camX)));
			if (bgImg) {
				if (bgImg.width >= cw && bgImg.height >= ch) {
					ctx.drawImage(bgImg, camCropX, 0, cw, ch, 0, 0, cw, ch);
				} else {
					ctx.drawImage(bgImg, 0, 0, cw, ch);
				}
			} else {
				const grad = ctx.createLinearGradient(0, 0, 0, ch);
				grad.addColorStop(0, '#1e293b');
				grad.addColorStop(0.68, '#334155');
				grad.addColorStop(1, '#292524');
				ctx.fillStyle = grad;
				ctx.fillRect(0, 0, cw, ch);
			}

			// PS1 Skill / Magic / Critical background darkening layer (below fighters & spell VFX)
			if (arena.bgDimAlpha > 0.01) {
				ctx.fillStyle = `rgba(6, 8, 18, ${arena.bgDimAlpha.toFixed(3)})`;
				ctx.fillRect(0, 0, cw, ch);
			}

			const recoilShiftL = arena.leftRecoilMs > 0 ? -Math.sin((arena.leftRecoilMs / 200) * Math.PI) * 7 : 0;
			const recoilShiftR = arena.rightRecoilMs > 0 ? Math.sin((arena.rightRecoilMs / 200) * Math.PI) * 7 : 0;
			const leftScreenX = Math.round(leftWorldX - camCropX + recoilShiftL);
			const rightScreenX = Math.round(rightWorldX - camCropX + recoilShiftR);

			const fpL = getFootprintForAssets(leftSpriteAssets);
			const fpR = getFootprintForAssets(rightSpriteAssets);
			const motDxL =
				getScriptActiveMotionDx(
					leftSpriteAssets?.json,
					arena.leftScript,
					arena.leftTick,
					LOOPING_SCRIPTS.has(arena.leftScript)
				) * (flipLeft ? -1 : 1);
			const motDxR =
				getScriptActiveMotionDx(
					rightSpriteAssets?.json,
					arena.rightScript,
					arena.rightTick,
					LOOPING_SCRIPTS.has(arena.rightScript)
				) * (flipRight ? -1 : 1);

			// Realistic PS1 dark ground shadows scaled to each sprite's stance footprint
			const drawGroundShadow = (
				sx: number,
				shadowOffsetX: number,
				radiusX: number,
				flip: boolean,
				isFloating: boolean
			) => {
				const cx = sx + (flip ? -shadowOffsetX : shadowOffsetX);
				const rx = isFloating ? Math.max(12, Math.round(radiusX * 0.78)) : radiusX;
				const ry = isFloating ? 4 : Math.max(4, Math.min(7, Math.round(rx * 0.24)));
				ctx.save();
				ctx.fillStyle = 'rgba(10, 8, 6, 0.22)';
				ctx.beginPath();
				ctx.ellipse(cx, groundY + 1, rx + 2, ry + 1, 0, 0, Math.PI * 2);
				ctx.fill();
				ctx.fillStyle = 'rgba(10, 8, 6, 0.46)';
				ctx.beginPath();
				ctx.ellipse(cx, groundY + 1, rx, ry, 0, 0, Math.PI * 2);
				ctx.fill();
				ctx.restore();
			};
			drawGroundShadow(leftScreenX + motDxL, fpL.shadowOffsetX, fpL.shadowRadiusX, flipLeft, fpL.isFloating);
			drawGroundShadow(rightScreenX + motDxR, fpR.shadowOffsetX, fpR.shadowRadiusX, flipRight, fpR.isFloating);

			// Skill activation speed-line aura behind triggering unit
			if (arena.skillAuraMs > 0) {
				const ax = arena.skillAuraSide === 'left' ? leftScreenX : rightScreenX;
				const ay = groundY - 36;
				const p = arena.skillAuraMs / 950;
				ctx.save();
				ctx.globalCompositeOperation = 'lighter';
				ctx.globalAlpha = Math.min(0.85, p * 1.1);
				const grad = ctx.createRadialGradient(ax, ay, 4, ax, ay, 66);
				grad.addColorStop(0, 'rgba(186, 230, 253, 0.85)');
				grad.addColorStop(0.5, 'rgba(56, 189, 248, 0.35)');
				grad.addColorStop(1, 'rgba(56, 189, 248, 0)');
				ctx.fillStyle = grad;
				ctx.beginPath();
				ctx.arc(ax, ay, 66, 0, Math.PI * 2);
				ctx.fill();
				ctx.strokeStyle = 'rgba(224, 242, 254, 0.85)';
				ctx.lineWidth = 1.5;
				for (let i = 0; i < 8; i++) {
					const a = (Math.PI * 2 * i) / 8 + (1 - p) * 2.2;
					ctx.beginPath();
					ctx.moveTo(ax + Math.cos(a) * 18, ay + Math.sin(a) * 18);
					ctx.lineTo(ax + Math.cos(a) * 58, ay + Math.sin(a) * 58);
					ctx.stroke();
				}
				ctx.restore();
			}

			const leftAlpha = arena.koSide === 'left' || (!isPlaying && leftStats.hp <= 0) ? 0.25 : 1;
			const rightAlpha = arena.koSide === 'right' || (!isPlaying && rightStats.hp <= 0) ? 0.25 : 1;
			const leftOriginY = groundY - fpL.footOffsetY - (fpL.isFloating ? 12 : 0);
			const rightOriginY = groundY - fpR.footOffsetY - (fpR.isFloating ? 12 : 0);
			const leftHitFilter = arena.leftRecoilMs > 110 ? 'brightness(2.2) contrast(1.15)' : '';
			const p2BaseFilter = distinctTint && sameSpriteAndPalette ? 'hue-rotate(155deg) saturate(1.15)' : '';
			const rightHitFilter =
				arena.rightRecoilMs > 110
					? `${p2BaseFilter} brightness(2.2) contrast(1.15)`.trim()
					: p2BaseFilter;

			const attackerIsRight = curStrike?.attacker === 'right';
			if (attackerIsRight) {
				drawFighterSprite(ctx, leftSpriteAssets, arena.leftScript, arena.leftTick, leftScreenX, leftOriginY, flipLeft, leftHitFilter, leftAlpha);
				drawFighterSprite(ctx, rightSpriteAssets, arena.rightScript, arena.rightTick, rightScreenX, rightOriginY, flipRight, rightHitFilter, rightAlpha);
			} else {
				drawFighterSprite(ctx, rightSpriteAssets, arena.rightScript, arena.rightTick, rightScreenX, rightOriginY, flipRight, rightHitFilter, rightAlpha);
				drawFighterSprite(ctx, leftSpriteAssets, arena.leftScript, arena.leftTick, leftScreenX, leftOriginY, flipLeft, leftHitFilter, leftAlpha);
			}

			// Crisp physical arrow/thrown spear streak ONLY when an animation lacks its own M2_* projectile
			if (arrowProgress !== null) {
				const sx = arrowFrom === 'left' ? leftScreenX + 18 : rightScreenX - 18;
				const ex = arrowFrom === 'left' ? rightScreenX - 8 : leftScreenX + 8;
				const px = sx + (ex - sx) * arrowProgress;
				const py = groundY - 40 - Math.sin(arrowProgress * Math.PI) * 14;
				const dirArrow = arrowFrom === 'left' ? 1 : -1;
				ctx.save();
				ctx.strokeStyle = arrowKind === 'bow' ? '#f5f5f4' : '#d6d3d1';
				ctx.lineWidth = 2;
				ctx.beginPath();
				ctx.moveTo(px - dirArrow * 8, py);
				ctx.lineTo(px + dirArrow * 6, py);
				ctx.stroke();
				ctx.fillStyle = '#fde68a';
				ctx.fillRect(Math.round(px + dirArrow * 5), Math.round(py - 1), 3, 3);
				ctx.restore();
			}

			// Impact particles
			for (const sp of arena.sparks) {
				ctx.save();
				ctx.globalAlpha = Math.max(0, 1 - sp.age / sp.maxAge);
				ctx.fillStyle = sp.color;
				ctx.fillRect(Math.round(sp.x), Math.round(sp.y), sp.size, sp.size);
				ctx.restore();
			}

			// Impact flash
			if (arena.flashAlpha > 0) {
				ctx.save();
				ctx.globalAlpha = arena.flashAlpha;
				ctx.fillStyle = arena.flashColor;
				ctx.fillRect(0, 0, cw, ch);
				ctx.restore();
			}

			// Floating damage / miss popups
			for (const pp of arena.popups) {
				ctx.save();
				ctx.globalAlpha = Math.max(0, 1 - Math.pow(pp.age / pp.maxAge, 1.8));
				ctx.font = 'bold 15px monospace';
				ctx.textAlign = 'center';
				ctx.lineWidth = 3.5;
				ctx.strokeStyle = '#120b04';
				ctx.strokeText(pp.text, Math.round(pp.x), Math.round(pp.y));
				ctx.fillStyle = pp.color;
				ctx.fillText(pp.text, Math.round(pp.x), Math.round(pp.y));
				ctx.restore();
			}

			ctx.restore();
			rafHandle = requestAnimationFrame(renderFrame);
		};

		rafHandle = requestAnimationFrame(renderFrame);
		return () => cancelAnimationFrame(rafHandle);
	});

	onDestroy(() => {
		if (rafHandle) cancelAnimationFrame(rafHandle);
		audioCtrl.destroy();
	});
</script>

<div class="space-y-5">
	<!-- Presets Bar -->
	<section class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-4 shadow-sm">
		<div class="flex flex-wrap items-center justify-between gap-2 pb-3">
			<div class="flex items-center gap-2">
				<Swords class="size-4 text-[#8f661d]" />
				<h2 class="text-sm font-bold text-[#6e440c]">
					{loc({ en: 'Iconic Battle Presets', ja: '名勝負プリセット', vi: 'Các trận đấu mẫu kinh điển' })}
				</h2>
			</div>
			<div class="flex flex-wrap items-center gap-2">
				<button
					type="button"
					onclick={pickRandomDuel}
					class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3 py-1.5 text-xs font-semibold text-[#4a3418] transition-colors hover:bg-[#e4d8b4]"
				>
					<Dices class="size-3.5" />
					<span>{loc({ en: 'Random Matchup', ja: 'ランダム対戦', vi: 'Ngẫu nhiên' })}</span>
				</button>
				<button
					type="button"
					onclick={swapSides}
					class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-3 py-1.5 text-xs font-semibold text-[#4a3418] transition-colors hover:bg-[#e4d8b4]"
				>
					<span>⇄ {loc({ en: 'Swap Sides', ja: '左右入替', vi: 'Đổi bên' })}</span>
				</button>
			</div>
		</div>

		<div class="flex flex-wrap gap-2">
			{#each DUEL_PRESETS as preset (preset.id)}
				<button
					type="button"
					onclick={() => applyPreset(preset)}
					class="cursor-pointer rounded-xl border px-3 py-1.5 text-left transition-colors {activePresetId ===
					preset.id
						? 'border-[#8f661d] bg-[#c89a3c] text-white shadow-sm'
						: 'border-[#b8a567] bg-[#eee4c4] text-[#4a3418] hover:bg-[#e4d8b4]'}"
				>
					<div class="text-xs font-bold">{loc(preset.label)}</div>
					<div class="text-[10px] opacity-85">{loc(preset.subtitle)}</div>
				</button>
			{/each}
		</div>
	</section>

	<!-- Live Canvas Battle Arena & PS1 HUD -->
	<section class="overflow-hidden rounded-2xl border-2 border-[#b8a567] bg-[#f6efd9] shadow-md">
		<!-- Top Action Controls -->
		<div class="flex flex-wrap items-center justify-between gap-2 border-b border-[#b8a567]/70 bg-[#eee4c4] px-4 py-2.5">
			<div class="flex flex-wrap items-center gap-2">
				<button
					type="button"
					onclick={() => launchDuel('round')}
					disabled={isPlaying}
					class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-[#8f661d] bg-[#c89a3c] px-3.5 py-1.5 text-xs font-bold text-white shadow-sm transition-colors hover:bg-[#b5862c] disabled:cursor-not-allowed disabled:opacity-55"
				>
					<Play class="size-3.5" />
					<span>{loc({ en: 'Fight (1 Round)', ja: '1ターン戦闘', vi: 'Đấu 1 hiệp' })}</span>
				</button>

				<button
					type="button"
					onclick={() => launchDuel('ko')}
					disabled={isPlaying}
					class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-rose-800/60 bg-rose-800 px-3.5 py-1.5 text-xs font-bold text-white shadow-sm transition-colors hover:bg-rose-900 disabled:cursor-not-allowed disabled:opacity-55"
				>
					<Swords class="size-3.5" />
					<span>{loc({ en: 'Fight to KO', ja: '決着まで戦う', vi: 'Đấu tới hạ gục' })}</span>
				</button>

				<button
					type="button"
					onclick={() => launchDuel('crit')}
					disabled={isPlaying}
					class="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#b8a567] bg-[#f6efd9] px-2.5 py-1.5 text-xs font-semibold text-[#6e440c] hover:bg-[#e4d8b4] disabled:opacity-55"
				>
					<Flame class="size-3.5 text-amber-700" />
					<span>{loc({ en: 'Force Crit', ja: '必殺テスト', vi: 'Thử Chí mạng' })}</span>
				</button>

				<button
					type="button"
					onclick={() => launchDuel('skill')}
					disabled={isPlaying}
					class="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#b8a567] bg-[#f6efd9] px-2.5 py-1.5 text-xs font-semibold text-[#6e440c] hover:bg-[#e4d8b4] disabled:opacity-55"
				>
					<Sparkles class="size-3.5 text-sky-700" />
					<span>{loc({ en: 'Force Skill', ja: 'スキル発動', vi: 'Thử Kỹ năng' })}</span>
				</button>

				{#if isPlaying}
					<button
						type="button"
						onclick={() => stopPlaybackResetArena(false)}
						class="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#b8a567] bg-[#f6efd9] px-2.5 py-1.5 text-xs font-semibold text-[#6e440c] hover:bg-[#e4d8b4]"
					>
						<Pause class="size-3.5" />
						<span>{loc({ en: 'Stop', ja: '停止', vi: 'Dừng' })}</span>
					</button>
				{:else if lastResult}
					<button
						type="button"
						onclick={replayLast}
						class="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#b8a567] bg-[#f6efd9] px-2.5 py-1.5 text-xs font-semibold text-[#6e440c] hover:bg-[#e4d8b4]"
					>
						<RotateCcw class="size-3.5" />
						<span>{loc({ en: 'Replay', ja: '再生', vi: 'Xem lại' })}</span>
					</button>
				{/if}

				<button
					type="button"
					onclick={resetHpOnly}
					class="inline-flex cursor-pointer items-center gap-1 rounded-xl border border-[#b8a567] bg-[#f6efd9] px-2.5 py-1.5 text-xs font-semibold text-[#4a3418] hover:bg-[#e4d8b4]"
				>
					<RotateCcw class="size-3.5" />
					<span>{loc({ en: 'Reset HP', ja: 'HP全快', vi: 'Hồi đầy HP' })}</span>
				</button>
			</div>

			<div class="flex flex-wrap items-center gap-2 text-xs">
				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'First:', ja: '先攻:', vi: 'Đánh trước:' })}</span>
					<select
						bind:value={firstAttacker}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value="left">{loc(leftChar?.name ?? { en: 'Left', ja: '左', vi: 'Trái' })}</option>
						<option value="right">{loc(rightChar?.name ?? { en: 'Right', ja: '右', vi: 'Phải' })}</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Range:', ja: '射程:', vi: 'Tầm:' })}</span>
					<select
						bind:value={range}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={1}>1</option>
						<option value={2}>2</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Speed:', ja: '速度:', vi: 'Tốc độ:' })}</span>
					<select
						bind:value={speed}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={0.5}>0.5×</option>
						<option value={1}>1×</option>
						<option value={1.5}>1.5×</option>
						<option value={2}>2×</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'BG:', ja: '背景:', vi: 'Nền:' })}</span>
					<select
						bind:value={selectedBg}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						{#each cleanBgs as bg (bg)}
							<option value={bg}>{bg}</option>
						{/each}
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>BGM:</span>
					<select
						value={bgmTrack}
						onchange={(e) => {
							const tr = e.currentTarget.value as BattleBgmTrack;
							bgmTrack = tr;
							audioCtrl.unlock();
							audioCtrl.setBgmTrack(tr);
						}}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value="normal">{loc({ en: 'Battle', ja: '通常戦', vi: 'Trận thường' })}</option>
						<option value="boss">{loc({ en: 'Boss', ja: 'ボス戦', vi: 'Đấu Boss' })}</option>
						<option value="arena">{loc({ en: 'Arena', ja: '闘技場', vi: 'Đấu trường' })}</option>
						<option value="off">{loc({ en: 'Off', ja: 'なし', vi: 'Tắt nhạc' })}</option>
					</select>
				</label>

				<button
					type="button"
					onclick={() => {
						audioMuted = !audioMuted;
						audioCtrl.setMuted(audioMuted);
					}}
					class="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-xs font-semibold text-[#4a3418] hover:bg-[#e4d8b4]"
					title={audioMuted
						? loc({ en: 'Unmute Audio', ja: '音声オン', vi: 'Bật âm thanh' })
						: loc({ en: 'Mute Audio', ja: '音声オフ', vi: 'Tắt âm thanh' })}
				>
					{#if audioMuted}
						<VolumeX class="size-3.5 text-rose-700" />
						<span>{loc({ en: 'Muted', ja: '消音', vi: 'Tắt âm' })}</span>
					{:else}
						<Volume2 class="size-3.5 text-[#8f661d]" />
						<span>{loc({ en: 'SFX', ja: '効果音', vi: 'Âm thanh' })}</span>
					{/if}
				</button>

				<label class="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-[#523e24]">
					<input type="checkbox" bind:checked={distinctTint} class="accent-[#8f661d]" />
					<span>{loc({ en: 'Distinct P2 Tint', ja: '2P色分け', vi: 'Đổi màu P2' })}</span>
				</label>
			</div>
		</div>

		<!-- Authentic PS1 TearRing Saga Battle Frame: Top Nameplates + 384x240 Panoramic Canvas + Bottom HP/Stat Gauge -->
		<div class="border-y-2 border-[#2c2010] bg-[#161009]">
			<!-- Top PS1 Name / Class / Weapon Plates -->
			<div class="grid grid-cols-1 gap-px border-b-2 border-[#c89a3c]/80 bg-[#c89a3c]/50 sm:grid-cols-2">
				{#each [
					{
						side: 'left' as DuelSide,
						ch: leftChar,
						cls: leftClass,
						wpn: leftWeapon,
						terrain: leftTerrain,
						lv: leftConfig.level,
						sprite: leftSpriteMatch.item,
						grad: 'from-[#162b4a] via-[#1f3b64] to-[#172c4a]',
						tagBg: 'bg-sky-400/20 text-sky-200 border-sky-300/40'
					},
					{
						side: 'right' as DuelSide,
						ch: rightChar,
						cls: rightClass,
						wpn: rightWeapon,
						terrain: rightTerrain,
						lv: rightConfig.level,
						sprite: rightSpriteMatch.item,
						grad: 'from-[#4d141c] via-[#6b1d28] to-[#4a141b]',
						tagBg: 'bg-rose-400/20 text-rose-200 border-rose-300/40'
					}
				] as topHud (topHud.side)}
					<div class="flex items-center justify-between gap-2.5 bg-gradient-to-b {topHud.grad} px-3.5 py-2 text-[#f9f1dc]">
						<div class="flex min-w-0 items-center gap-2.5">
							{#if topHud.ch}
								<button
									type="button"
									onclick={() => topHud.ch && onSelectCharacter?.(topHud.ch)}
									class="shrink-0 cursor-pointer rounded border border-[#c89a3c]/70 bg-[#23190c]/60 p-0.5 transition-transform hover:scale-105"
									title={loc(topHud.ch.name)}
								>
									<PortraitBox
										portraitPath={topHud.ch.portraitPath ?? topHud.ch.talkPortraitPath ?? null}
										portraitId={topHud.ch.portraitId}
										alt={loc(topHud.ch.name)}
										size="xs"
										transparentBg={Boolean(topHud.ch.portraitPath)}
									/>
								</button>
							{/if}
							<div class="min-w-0">
								<div class="flex flex-wrap items-center gap-1.5">
									<span class="rounded border px-1 py-0.5 font-mono text-[9px] font-bold {topHud.tagBg}">
										{topHud.side === 'left' ? 'P1' : 'P2'}
									</span>
									<span class="truncate text-sm font-bold tracking-wide text-[#fef6dc]">
										{topHud.ch ? loc(topHud.ch.name) : '—'}
									</span>
									<span class="font-mono text-[11px] font-semibold text-[#e5cfa0]">
										Lv {topHud.lv}
									</span>
								</div>
								<div class="truncate text-[11px] text-[#e2d4b7]">
									{topHud.cls ? loc(topHud.cls.name) : '—'}
									{#if topHud.terrain}
										<span class="ml-1.5 text-[10px] text-[#d6be86]">
											· {loc(topHud.terrain.name)} (+{topHud.terrain.avoid}% / +{topHud.terrain.def})
										</span>
									{/if}
								</div>
							</div>
						</div>

						{#if topHud.wpn}
							<div class="shrink-0 rounded-md border border-[#c89a3c]/60 bg-[#1a130b]/65 px-2 py-1 text-right">
								<div class="flex items-center justify-end gap-1.5 text-xs font-bold text-[#fef3c7]">
									<span style={spriteIconStyle(itemIconIndex(topHud.wpn), 1.15)}></span>
									<span>{loc(topHud.wpn.name)}</span>
								</div>
								<div class="font-mono text-[10px] text-[#d6c294]">
									Rng {topHud.wpn.minRange}–{topHud.wpn.maxRange}
									{#if topHud.sprite}
										<span> · {topHud.sprite.id}</span>
									{/if}
								</div>
							</div>
						{/if}
					</div>
				{/each}
			</div>

			<!-- 384x240 PS1 Panoramic Viewport -->
			<div class="relative bg-[#161009]">
				<canvas
					bind:this={canvasEl}
					width={384}
					height={240}
					class="block aspect-[16/10] w-full"
					style="image-rendering: pixelated;"
				></canvas>

				{#if activeBanner}
					<div class="pointer-events-none absolute top-3 left-1/2 -translate-x-1/2 rounded-md border-2 border-[#c89a3c] bg-[#1a1207]/90 px-4 py-1 text-xs font-extrabold tracking-widest shadow-lg" style="color: {activeBanner.color};">
						{activeBanner.text}
					</div>
				{/if}
			</div>

			<!-- Bottom PS1 Segmented HP Tick Gauge & Combat Readout Bar -->
			<div class="grid grid-cols-1 gap-px border-t-2 border-[#c89a3c]/80 bg-[#c89a3c]/50 md:grid-cols-2">
				{#each [
					{
						side: 'left' as DuelSide,
						stats: leftStats,
						dispHp: displayLeftHp,
						forecast: leftForecast,
						panelBg: 'from-[#172538] to-[#121c2b]',
						labelColor: 'text-sky-200'
					},
					{
						side: 'right' as DuelSide,
						stats: rightStats,
						dispHp: displayRightHp,
						forecast: rightForecast,
						panelBg: 'from-[#38161d] to-[#261015]',
						labelColor: 'text-rose-200'
					}
				] as btmHud (btmHud.side)}
					{@const maxPips = Math.max(1, btmHud.stats.maxHp)}
					{@const curPips = Math.max(0, Math.min(maxPips, Math.round(btmHud.dispHp)))}
					<div class="bg-gradient-to-b {btmHud.panelBg} px-3.5 py-2.5 text-[#f7eed5]">
						<!-- HIT / DMG / CRT / AS Strip -->
						<div class="grid grid-cols-4 gap-1.5 text-center">
							<div class="rounded border border-[#c89a3c]/50 bg-[#120d07]/70 px-1.5 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">HIT</span>
								<span class="font-mono text-xs font-extrabold text-white">{btmHud.forecast.hit}%</span>
							</div>
							<div class="rounded border border-[#c89a3c]/50 bg-[#120d07]/70 px-1.5 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">DMG</span>
								<span class="font-mono text-xs font-extrabold text-white">
									{btmHud.forecast.dmg}{btmHud.forecast.braveHits > 1 ? `×${btmHud.forecast.braveHits}` : ''}
									{#if btmHud.forecast.doubleAttack}
										<span class="text-[10px] text-amber-300">×2</span>
									{/if}
								</span>
							</div>
							<div class="rounded border border-[#c89a3c]/50 bg-[#120d07]/70 px-1.5 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">CRT</span>
								<span class="font-mono text-xs font-extrabold text-white">{btmHud.forecast.crit}%</span>
							</div>
							<div class="rounded border border-[#c89a3c]/50 bg-[#120d07]/70 px-1.5 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">AS</span>
								<span class="font-mono text-xs font-extrabold text-white">{btmHud.forecast.as}</span>
							</div>
						</div>

						<!-- PS1 Segmented HP Ticks + Numeric Counter -->
						<div class="mt-2 flex items-center gap-2.5 rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-2.5 py-1.5">
							<div class="shrink-0 font-mono text-xs font-extrabold {btmHud.labelColor}">
								HP <span class="text-sm text-white">{curPips}</span><span class="text-[#c7b384]">/{maxPips}</span>
							</div>
							<div class="flex min-w-0 flex-1 flex-wrap gap-[2px]" aria-label="HP Gauge">
								{#each Array.from({ length: maxPips }, (_, pipIdx) => pipIdx) as pipIdx (pipIdx)}
									<span
										class="h-3 w-[4px] rounded-[1px] {pipIdx < curPips
											? 'bg-[#4ade80] shadow-[0_0_2px_rgba(74,222,128,0.65)]'
											: 'bg-[#5c161b]'}"
									></span>
								{/each}
							</div>
						</div>
					</div>
				{/each}
			</div>
		</div>
	</section>

	<!-- Two-Column Fighter Configuration -->
	<div class="grid gap-4 lg:grid-cols-2">
		{#each ['left', 'right'] as DuelSide[] as side (side)}
			{@const isLeft = side === 'left'}
			{@const cfg = isLeft ? leftConfig : rightConfig}
			{@const ch = isLeft ? leftChar : rightChar}
			{@const stats = isLeft ? leftStats : rightStats}
			{@const skillIds = isLeft ? leftSkillIds : rightSkillIds}
			{@const showAllWpns = isLeft ? showAllWeaponsLeft : showAllWeaponsRight}
			{@const showStatTune = isLeft ? showLeftStatTune : showRightStatTune}
			{@const sideClasses = getSideClasses(cfg.charId)}
			{@const sideWeapons = getSideWeapons(cfg.charId, cfg.classId, showAllWpns)}
			{@const spriteMatch = isLeft ? leftSpriteMatch : rightSpriteMatch}
			<section class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-4 shadow-sm">
				<div class="flex items-center justify-between border-b border-[#c89a3c]/40 pb-2.5">
					<h3 class="text-sm font-bold text-[#6e440c]">
						{isLeft
							? loc({ en: 'Left Fighter (P1)', ja: '左ユニット (P1)', vi: 'Đấu sĩ Trái (P1)' })
							: loc({ en: 'Right Fighter (P2)', ja: '右ユニット (P2)', vi: 'Đấu sĩ Phải (P2)' })}
					</h3>
					<button
						type="button"
						onclick={() => {
							if (isLeft) showLeftStatTune = !showLeftStatTune;
							else showRightStatTune = !showRightStatTune;
						}}
						class="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 text-[11px] font-semibold text-[#4a3418] hover:bg-[#e4d8b4]"
					>
						<SlidersHorizontal class="size-3" />
						<span>{loc({ en: 'Fine-tune Stats', ja: 'ステータス調整', vi: 'Chỉnh chỉ số' })}</span>
					</button>
				</div>

				<div class="mt-3 grid gap-3 sm:grid-cols-2">
					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Character', ja: 'キャラクター', vi: 'Nhân vật' })}</span>
						<select
							value={cfg.charId}
							onchange={(e) => onSelectCharacterForSide(side, Number(e.currentTarget.value))}
							class="mt-1 w-full truncate rounded-xl border border-[#b8a567] bg-[#eee4c4] py-1.5 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each selectableCharacters as cand (cand.id)}
								<option value={cand.id}>
									#{cand.id} {loc(cand.name)} {cand.isPlayable ? '' : `(${cand.rosterGroup ?? 'npc'})`}
								</option>
							{/each}
						</select>
					</label>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Class', ja: 'クラス', vi: 'Lớp nhân vật' })}</span>
						<select
							value={cfg.classId}
							onchange={(e) => onChangeClass(side, Number(e.currentTarget.value))}
							class="mt-1 w-full truncate rounded-xl border border-[#b8a567] bg-[#eee4c4] py-1.5 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each sideClasses as cl (cl.id)}
								<option value={cl.id}>#{cl.id} {loc(cl.name)}</option>
							{/each}
						</select>
					</label>

					<label class="block text-xs">
						<div class="flex items-center justify-between">
							<span class="font-semibold text-[#523e24]">{loc({ en: 'Weapon', ja: '武器', vi: 'Vũ khí' })}</span>
							<button
								type="button"
								onclick={() => {
									if (isLeft) showAllWeaponsLeft = !showAllWeaponsLeft;
									else showAllWeaponsRight = !showAllWeaponsRight;
								}}
								class="cursor-pointer text-[10px] font-semibold text-[#8f661d] underline"
							>
								{showAllWpns
									? loc({ en: 'Class only', ja: 'クラス限定', vi: 'Theo lớp' })
									: loc({ en: 'Show all weapons', ja: '全武器を表示', vi: 'Hiện tất cả' })}
							</button>
						</div>
						<select
							value={cfg.weaponId}
							onchange={(e) => onChangeWeapon(side, Number(e.currentTarget.value))}
							class="mt-1 w-full truncate rounded-xl border border-[#b8a567] bg-[#eee4c4] py-1.5 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each sideWeapons as wpn (wpn.id)}
								<option value={wpn.id}>
									{loc(wpn.name)} (Mt {wpn.atk}, Hit {wpn.hit}, Crt {wpn.crit})
								</option>
							{/each}
						</select>
					</label>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Terrain', ja: '地形', vi: 'Địa hình' })}</span>
						<select
							value={cfg.terrainId}
							onchange={(e) => {
								const tid = Number(e.currentTarget.value);
								if (isLeft) leftConfig = { ...leftConfig, terrainId: tid };
								else rightConfig = { ...rightConfig, terrainId: tid };
							}}
							class="mt-1 w-full truncate rounded-xl border border-[#b8a567] bg-[#eee4c4] py-1.5 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each terrains as ter (ter.id)}
								<option value={ter.id}>{loc(ter.name)} (+{ter.avoid}% Avo, +{ter.def} Def)</option>
							{/each}
						</select>
					</label>
				</div>

				<!-- Level / Kills / Support / Sprite / Facing row -->
				<div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-[78px_78px_86px_minmax(0,1fr)]">
					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">Level (1–40)</span>
						<input
							type="number"
							min="1"
							max="40"
							value={cfg.level}
							oninput={(e) => {
								const lv = Math.max(1, Math.min(40, Number(e.currentTarget.value) || 1));
								if (isLeft) {
									leftConfig = { ...leftConfig, level: lv, customStats: undefined };
									leftCurrentHp = null;
								} else {
									rightConfig = { ...rightConfig, level: lv, customStats: undefined };
									rightCurrentHp = null;
								}
							}}
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 font-mono text-xs text-[#2b1e10]"
						/>
					</label>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Kills (★)', ja: '撃破数(★)', vi: 'Kill (★)' })}</span>
						<input
							type="number"
							min="0"
							max="100"
							value={cfg.kills}
							oninput={(e) => {
								const k = Math.max(0, Math.min(100, Number(e.currentTarget.value) || 0));
								if (isLeft) leftConfig = { ...leftConfig, kills: k };
								else rightConfig = { ...rightConfig, kills: k };
							}}
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 font-mono text-xs text-[#2b1e10]"
						/>
					</label>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Support %', ja: '支援 %', vi: 'Hỗ trợ %' })}</span>
						<input
							type="number"
							min="0"
							max="30"
							value={cfg.supportBonus}
							oninput={(e) => {
								const s = Math.max(0, Math.min(30, Number(e.currentTarget.value) || 0));
								if (isLeft) leftConfig = { ...leftConfig, supportBonus: s };
								else rightConfig = { ...rightConfig, supportBonus: s };
							}}
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 font-mono text-xs text-[#2b1e10]"
						/>
					</label>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Battle Sprite', ja: '戦闘アニメ', vi: 'Sprite trận' })}</span>
						<select
							value={cfg.spriteOverride}
							onchange={(e) => {
								const ov = e.currentTarget.value;
								if (isLeft) leftConfig = { ...leftConfig, spriteOverride: ov };
								else rightConfig = { ...rightConfig, spriteOverride: ov };
							}}
							class="mt-1 w-full truncate rounded-lg border border-[#b8a567] bg-[#eee4c4] py-1 pr-8 pl-2 font-mono text-[11px] text-[#2b1e10]"
						>
							<option value="">Auto ({spriteMatch.item?.id ?? '—'})</option>
							{#each spriteMatch.candidates as cand (cand.id)}
								<option value={cand.id}>{cand.id} ({cand.ownerName ? loc(cand.ownerName) : '—'})</option>
							{/each}
						</select>
					</label>
				</div>

				<div class="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
					<div class="flex flex-wrap items-center gap-3">
						<label class="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-[#523e24]">
							<input
								type="checkbox"
								checked={cfg.charisma}
								onchange={(e) => {
									const v = e.currentTarget.checked;
									if (isLeft) leftConfig = { ...leftConfig, charisma: v };
									else rightConfig = { ...rightConfig, charisma: v };
								}}
								class="accent-[#8f661d]"
							/>
							<span>Charisma (+5%)</span>
						</label>

						<label class="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-[#523e24]">
							<input
								type="checkbox"
								checked={isLeft ? flipLeft : flipRight}
								onchange={(e) => {
									if (isLeft) flipLeft = e.currentTarget.checked;
									else flipRight = e.currentTarget.checked;
								}}
								class="accent-[#8f661d]"
							/>
							<span>{loc({ en: 'Flip Sprite', ja: '左右反転', vi: 'Lật Sprite' })}</span>
						</label>
					</div>

					<!-- Compact Stat Summary -->
					<div class="font-mono text-[11px] font-semibold text-[#523e24]">
						STR {stats.str} · MAG {stats.mag} · SKL {stats.skl} · AGI {stats.agi} · LUK {stats.luk} · DEF {stats.def}
					</div>
				</div>

				<!-- Active Skills -->
				{#if skillIds.length > 0}
					<div class="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-[#c89a3c]/30 pt-2">
						{#each skillIds as sid (sid)}
							<SkillBadge skill={skillsById.get(sid) ?? null} skillId={sid} />
						{/each}
					</div>
				{/if}

				<!-- Expandable Stat Fine-Tuning Drawer -->
				{#if showStatTune}
					<div class="mt-3 grid grid-cols-4 gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] p-2.5 sm:grid-cols-7">
						{#each [
							['maxHp', 'MHP', stats.maxHp],
							['str', 'STR', stats.str],
							['mag', 'MAG', stats.mag],
							['skl', 'SKL', stats.skl],
							['agi', 'AGI', stats.agi],
							['luk', 'LUK', stats.luk],
							['def', 'DEF', stats.def]
						] as [statKey, statLabel, statVal] (statKey)}
							<label class="block text-center text-[10px]">
								<span class="font-bold text-[#6e440c]">{statLabel}</span>
								<input
									type="number"
									min="0"
									max="60"
									value={statVal}
									oninput={(e) => updateCustomStat(side, statKey as keyof FighterStats, Number(e.currentTarget.value) || 0)}
									class="mt-0.5 w-full rounded border border-[#b8a567] bg-[#f6efd9] px-1 py-0.5 text-center font-mono text-xs text-[#2b1e10]"
								/>
							</label>
						{/each}
					</div>
				{/if}
			</section>
		{/each}
	</div>

	<!-- Combat Exchange Log -->
	<section class="rounded-2xl border border-[#b8a567] bg-[#f6efd9] p-4 shadow-sm">
		<div class="flex items-center justify-between gap-2 pb-2.5">
			<div class="flex items-center gap-2">
				<Zap class="size-4 text-[#8f661d]" />
				<h3 class="text-sm font-bold text-[#6e440c]">
					{loc({ en: 'Combat Log', ja: '戦闘ログ', vi: 'Nhật ký Giao tranh' })}
				</h3>
			</div>
			{#if lastResult?.winner}
				{@const winnerChar = lastResult.winner === 'left' ? leftChar : rightChar}
				<span class="rounded-full border border-[#8f661d] bg-[#c89a3c] px-2.5 py-0.5 text-xs font-bold text-white">
					{loc({ en: 'Winner:', ja: '勝者:', vi: 'Người thắng:' })} {winnerChar ? loc(winnerChar.name) : lastResult.winner}
				</span>
			{/if}
		</div>

		{#if battleLog.length === 0}
			<p class="text-xs text-[#523e24]">
				{loc({
					en: 'Press "Fight (1 Round)" or "Fight to KO" above to watch the animated battle exchange.',
					ja: '上の「1ターン戦闘」または「決着まで戦う」を押すと、実機スプライトによる戦闘アニメが始まります。',
					vi: 'Nhấn "Đấu 1 hiệp" hoặc "Đấu tới hạ gục" ở trên để xem hoạt ảnh giao tranh trực tiếp.'
				})}
			</p>
		{:else}
			<ol class="space-y-1.5 text-xs">
				{#each battleLog as st (st.index)}
					<li class="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#b8a567]/60 bg-[#eee4c4] px-3 py-1.5">
						<div class="flex items-center gap-2">
							<span class="rounded bg-[#6e440c]/15 px-1.5 py-0.5 font-mono text-[10px] font-bold text-[#6e440c]">
								R{st.round}·#{st.index + 1}
							</span>
							<span class="font-medium text-[#2b1e10]">{loc(st.log)}</span>
						</div>
						<div class="flex items-center gap-2 font-mono text-[11px] text-[#523e24]">
							{#if st.shieldProc}
								<Shield class="size-3.5 text-sky-700" />
							{/if}
							<span>
								{st.defender === 'left' ? 'P1' : 'P2'} HP: {st.defHpBefore} → {st.defHpAfter}
							</span>
						</div>
					</li>
				{/each}
			</ol>
		{/if}
	</section>
</div>
