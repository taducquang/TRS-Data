<script lang="ts">
	import { onDestroy } from 'svelte';
	import {
		Check,
		ChevronDown,
		Copy,
		Dices,
		Flame,
		History,
		Info,
		Pause,
		RotateCcw,
		Search,
		Shield,
		SlidersHorizontal,
		Sparkles,
		Swords,
		Trash2,
		Upload,
		Volume2,
		VolumeX,
		Zap
	} from 'lucide-svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { loc } from '$lib/stores/i18n.svelte';
	import { assetUrl } from '$lib/utils/assets';
	import { itemIconIndex, skillIconStyle, spriteIconStyle, terrainIconIndex } from '$lib/utils/icons';
	import {
		drawPs1BattleScript,
		drawPs1ProjectileImpact,
		drawPs1ProjectileTrack0,
		getPs1ProjectileMeta,
		getRecoloredSpriteSource,
		getScriptActiveMotionDx,
		getScriptDurationTicks,
		getScriptSignalAtTick,
		measureSpriteFootprint,
		type BattleAnimJson,
		type Ps1ProjectileMeta,
		type SpriteFootprint
	} from '$lib/utils/ps1BattleAnim';
	import {
		createBattleAudioController,
		type BattleBgmTrack
	} from '$lib/utils/ps1BattleAudio';
	import {
		DUEL_PRESETS,
		SACRED_WEAPON_VFX,
		computeForecast,
		decodeDuelReplay,
		encodeDuelReplay,
		getFighterSkillIds,
		getSkillVisualProfile,
		isMagicWeapon,
		isWeaponUsable,
		loadDuelHistory,
		projectFighterStats,
		resolveBattleSprite,
		saveDuelHistory,
		simulateDuel,
		type CombatForecast,
		type DuelMode,
		type DuelPreset,
		type DuelReplayPayload,
		type DuelSide,
		type DuelStrike,
		type FighterConfig,
		type FighterStats,
		type SavedDuelHistoryEntry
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

	type ArenaPhase = 'idle' | 'ready' | 'skillCutin' | 'approach' | 'strike' | 'hpDrain' | 'koFade' | 'revive' | 'between' | 'postHold' | 'settled';
	type ProjPhase = 'none' | 'flying' | 'missPass' | 'impact' | 'done';

	interface AfterimageSnapshot {
		script: string;
		tick: number;
		worldX: number;
		hoverDy: number;
	}

	interface ArenaAnimState {
		queue: DuelStrike[];
		queueIdx: number;
		phase: ArenaPhase;
		phaseElapsedMs: number;
		impactFired: boolean;
		attackSfxFired: boolean;
		meleeWhooshFired: boolean;
		projState: ProjPhase;
		projElapsedMs: number;
		projDurMs: number;
		projMissMs: number;
		projImpactTick: number;
		projImpactAccMs: number;
		projStartX: number;
		projStartY: number;
		projEndX: number;
		projEndY: number;
		projX: number;
		projY: number;
		projAngleRad: number;
		projMeta: Ps1ProjectileMeta | null;
		stepSfxAccMs: number;
		swoopSfxFired: boolean;
		approachNeedsMove: boolean;
		approachStartX: number;
		approachTargetX: number;
		approachStartDy: number;
		approachTargetDy: number;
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
		recoilDirL: number;
		recoilDirR: number;
		leftWhiteFlashMs: number;
		rightWhiteFlashMs: number;
		leftHoverDy: number;
		rightHoverDy: number;
		leftAlphaFade: number;
		rightAlphaFade: number;
		drainFromHp: number;
		drainToHp: number;
		drainTargetSide: DuelSide;
		drainAccMs: number;
		leftWorldX: number;
		rightWorldX: number;
		camX: number;
		range1BaseCamX: number;
		flyingSoloStart: boolean;
		flyingHasLanded: boolean;
		bgDimAlpha: number;
		skillTargetDim: number;
		skillCutinDurMs: number;
		skillTintMs: number;
		skillTintSide: DuelSide;
		skillTintBaseRgb: [number, number, number];
		afterimageSide: DuelSide | null;
		afterimageRgb: [number, number, number] | null;
		afterimageStepTicks: number;
		afterimageHistory: AfterimageSnapshot[];
		lastAfterimageSampleTick: number;
		shieldOverlayMs: number;
		shieldOverlaySide: DuelSide;
		pendingDullahanRevive: boolean;
		reviveSide: DuelSide;
		reviveElapsedMs: number;
		reviveTargetHp: number;
		bannerText: string;
		bannerColor: string;
		bannerAgeMs: number;
		shakeMs: number;
		shakeCrit: boolean;
		flashAlpha: number;
		flashColor: string;
		koSide: DuelSide | null;
		popups: FloatingPopup[];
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
	let targetFps = $state<60 | 30>(60);
	let forceCrit = $state<boolean>(false);
	let forceSkill = $state<boolean>(false);
	let bgmTrack = $state<BattleBgmTrack>('normal');
	let audioMuted = $state<boolean>(false);
	const flipLeft = true;
	const flipRight = false;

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
	let previewFocusSide = $state<DuelSide>('left');
	let openPicker = $state<{ side: DuelSide; field: 'char' | 'weapon' | 'terrain' } | null>(null);
	let pickerQuery = $state<string>('');
	let openInfoTip = $state<string | null>(null);

	let battleLog = $state<DuelStrike[]>([]);
	let lastResult = $state<{
		strikes: DuelStrike[];
		winner: DuelSide | null;
	} | null>(null);
	let isPlaying = $state<boolean>(false);
	let duelFinished = $state<boolean>(false);
	let lastSeed = $state<number>(1);
	let lastMode = $state<DuelMode>('ko');
	let lastReplayPayload = $state<DuelReplayPayload | null>(null);
	let lastReplayCode = $state<string>('');
	let copyFeedback = $state<boolean>(false);
	let importCodeInput = $state<string>('');
	let importError = $state<string>('');
	let savedHistory = $state<SavedDuelHistoryEntry[]>(
		typeof document !== 'undefined' ? loadDuelHistory() : []
	);
	const CANVAS_W = 280;
	const CANVAS_H = 175;
	const MAX_CAM_X = 640 - CANVAS_W; // 360px pan range across 640px PS1 backdrop
	const CENTER_CAM_X = Math.round(MAX_CAM_X / 2); // 180
	const GROUND_Y = 156;
	const FLY_HIGH_ALT = -26;
	const FLY_LOW_ALT = 0;
	const FLY_RANGED_ALT = -14;
	const SHAKE_DUR_MS = 200;

	function getStartPositions(r: 1 | 2): { leftX: number; rightX: number } {
		return r === 2 ? { leftX: 76, rightX: 564 } : { leftX: 168, rightX: 472 };
	}

	const PS1_SHAKE_TABLE: readonly [number, number][] = [
		[2, 1],
		[-2, -1],
		[-1, 1],
		[1, -1],
		[1, 1],
		[-1, 0],
		[1, 0],
		[0, 0]
	];
	const PS1_RECOIL_TABLE: readonly number[] = [3, 2, 1, 1, 1, -1, -1, -1, -2, -3];

	let activeBanner = $state<{ text: string; color: string } | null>(null);
	let liveMessage = $state<LocalizedText | null>(null);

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
		meleeWhooshFired: false,
		projState: 'none',
		projElapsedMs: 0,
		projDurMs: 0,
		projMissMs: 0,
		projImpactTick: 0,
		projImpactAccMs: 0,
		projStartX: 0,
		projStartY: 0,
		projEndX: 0,
		projEndY: 0,
		projX: 0,
		projY: 0,
		projAngleRad: 0,
		projMeta: null,
		stepSfxAccMs: 0,
		swoopSfxFired: false,
		approachNeedsMove: true,
		approachStartX: 168,
		approachTargetX: 168,
		approachStartDy: 0,
		approachTargetDy: 0,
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
		recoilDirL: -1,
		recoilDirR: 1,
		leftWhiteFlashMs: 0,
		rightWhiteFlashMs: 0,
		leftHoverDy: 0,
		rightHoverDy: 0,
		leftAlphaFade: 1,
		rightAlphaFade: 1,
		drainFromHp: 0,
		drainToHp: 0,
		drainTargetSide: 'right',
		drainAccMs: 0,
		leftWorldX: 168,
		rightWorldX: 472,
		camX: 80,
		range1BaseCamX: 80,
		flyingSoloStart: false,
		flyingHasLanded: false,
		bgDimAlpha: 0,
		skillTargetDim: 0,
		skillCutinDurMs: 500,
		skillTintMs: 0,
		skillTintSide: 'left',
		skillTintBaseRgb: [0x80, 0x80, 0x80],
		afterimageSide: null,
		afterimageRgb: null,
		afterimageStepTicks: 2,
		afterimageHistory: [],
		lastAfterimageSampleTick: -999,
		shieldOverlayMs: 0,
		shieldOverlaySide: 'right',
		pendingDullahanRevive: false,
		reviveSide: 'left',
		reviveElapsedMs: 0,
		reviveTargetHp: 0,
		bannerText: '',
		bannerColor: '#f6d365',
		bannerAgeMs: 0,
		shakeMs: 0,
		shakeCrit: false,
		flashAlpha: 0,
		flashColor: '#ffffff',
		koSide: null,
		popups: []
	};

	const SKY_ONLY_BGS = new Set(['BG21', 'BG70']);

	const charactersById = $derived(new Map(characters.map((c) => [c.id, c])));
	const classesById = $derived(new Map(classes.map((c) => [c.id, c])));
	const itemsById = $derived(new Map(items.map((i) => [i.id, i])));
	const skillsById = $derived(new Map(skills.map((s) => [s.id, s])));
	const terrainsById = $derived(new Map(terrains.map((tr) => [tr.id, tr])));

	const cleanBgs = $derived(
		animations.battleBackgrounds.filter(
			(bg) => !bg.includes('_layer') && !bg.startsWith('skill_') && !SKY_ONLY_BGS.has(bg)
		)
	);

	function getBgMeta(bgId: string): { terrainId: number; name: LocalizedText; isArena?: boolean } {
		return (
			animations.battleBackgroundMeta?.[bgId] ?? {
				terrainId: 0,
				name: { en: bgId, ja: bgId, vi: bgId }
			}
		);
	}

	function applyStageBg(bgId: string) {
		selectedBg = bgId;
		const meta = getBgMeta(bgId);
		leftConfig = { ...leftConfig, terrainId: meta.terrainId };
		rightConfig = { ...rightConfig, terrainId: meta.terrainId };
	}

	const stageMeta = $derived(getBgMeta(selectedBg));
	const stageTerrain = $derived(terrainsById.get(stageMeta.terrainId) ?? terrains[0] ?? null);
	const stageTerrainLabel = $derived(
		stageMeta.isArena || stageMeta.terrainId === 26
			? { en: 'Arena', ja: '闘技場', vi: 'Đấu trường' }
			: (stageTerrain?.name ?? stageMeta.name)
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

	function togglePicker(side: DuelSide, field: 'char' | 'weapon' | 'terrain') {
		if (openPicker?.side === side && openPicker?.field === field) {
			openPicker = null;
			pickerQuery = '';
		} else {
			openPicker = { side, field };
			pickerQuery = '';
			openInfoTip = null;
		}
	}

	function toggleInfoTip(key: string) {
		openInfoTip = openInfoTip === key ? null : key;
		openPicker = null;
	}

	function filterCharactersByQuery(q: string): Character[] {
		const trimmed = q.trim().toLowerCase();
		if (!trimmed) return selectableCharacters;
		return selectableCharacters.filter((c) => {
			const hay = `${c.name.en} ${c.name.ja} ${c.name.vi} ${c.rosterGroup ?? ''}`.toLowerCase();
			return hay.includes(trimmed);
		});
	}

	function filterWeaponsByQuery(list: TrsItem[], q: string): TrsItem[] {
		const trimmed = q.trim().toLowerCase();
		if (!trimmed) return list;
		return list.filter((w) => `${w.name.en} ${w.name.ja} ${w.name.vi}`.toLowerCase().includes(trimmed));
	}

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
		const ch = charactersById.get(charId);
		const cls = classesById.get(classId);
		const wf = cls?.weaponFlags ?? [];
		const startIds = new Set((ch?.startingWeapons ?? []).map((sw) => sw.itemId));
		return allWeapons.filter((w) => {
			if (w.exclusiveCharId && w.exclusiveCharId !== charId && !(w.exclusiveCharIds?.includes(charId))) {
				return false;
			}
			const classAllows = w.type >= 0 && w.type < wf.length ? Boolean(wf[w.type]) : false;
			return classAllows || startIds.has(w.id);
		});
	}

	const leftChar = $derived(charactersById.get(leftConfig.charId) ?? null);
	const rightChar = $derived(charactersById.get(rightConfig.charId) ?? null);
	const leftClass = $derived(classesById.get(leftConfig.classId) ?? null);
	const rightClass = $derived(classesById.get(rightConfig.classId) ?? null);
	const leftWeapon = $derived(leftConfig.weaponId > 0 ? (itemsById.get(leftConfig.weaponId) ?? null) : null);
	const rightWeapon = $derived(rightConfig.weaponId > 0 ? (itemsById.get(rightConfig.weaponId) ?? null) : null);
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

	const canAnyoneAttack = $derived(leftForecast.canAttack || rightForecast.canAttack);

	const leftSpriteMatch = $derived(
		resolveBattleSprite(
			leftConfig.charId,
			leftConfig.classId,
			leftWeapon,
			animations,
			spriteMap,
			leftChar?.isFemale ?? false,
			leftConfig.spriteOverride || undefined,
			range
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
			rightConfig.spriteOverride || undefined,
			range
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

	// Sync displayed HP bars & idle starting positions / camera when range, first attacker, or fighters change while idle
	$effect(() => {
		const _r = range;
		const _f = firstAttacker;
		const _pf = previewFocusSide;
		const _lCh = leftConfig.charId;
		const _lCl = leftConfig.classId;
		const _rCh = rightConfig.charId;
		const _rCl = rightConfig.classId;
		const _lAs = leftSpriteAssets;
		const _rAs = rightSpriteAssets;
		if (!isPlaying && arena.phase === 'idle') {
			displayLeftHp = leftStats.hp;
			displayRightHp = rightStats.hp;
			arena.leftAlphaFade = leftStats.hp <= 0 ? 0 : 1;
			arena.rightAlphaFade = rightStats.hp <= 0 ? 0 : 1;
			arena.koSide = leftStats.hp <= 0 ? 'left' : rightStats.hp <= 0 ? 'right' : null;
			const lFly = (_lAs?.json?.bset?.moveType === 3 || _lAs?.json?.bset?.moveType === 8 || leftClass?.classType === 2) && _lCh > 0 && _lCl > 0;
			const rFly = (_rAs?.json?.bset?.moveType === 3 || _rAs?.json?.bset?.moveType === 8 || rightClass?.classType === 2) && _rCh > 0 && _rCl > 0;
			applyIdleLayout(_r, _f, lFly, rFly, _pf);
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

	function isSideFlying(cls: TrsClass | null, assets: LoadedSpriteAssets | null): boolean {
		const mt = assets?.json?.bset?.moveType ?? 0;
		return cls?.classType === 2 || mt === 3 || mt === 8;
	}

	function hasGroundedM1Pose(assets: LoadedSpriteAssets | null): boolean {
		const mt = assets?.json?.bset?.moveType ?? 0;
		return (mt === 3 || mt === 8) && hasActiveTracks(assets, 'M1_0');
	}

	function isSideGroundedFlying(side: DuelSide, assets: LoadedSpriteAssets | null): boolean {
		if (range !== 1 || !hasGroundedM1Pose(assets)) return false;
		if (arena.flyingSoloStart && !arena.flyingHasLanded && firstAttacker === side) return false;
		return true;
	}

	function getSideRange1EdgeOffset(
		assets: LoadedSpriteAssets | null,
		weaponId: number,
		groundedFly: boolean
	): number {
		const fp = getFootprintForAssets(assets, weaponId);
		const back = groundedFly ? fp.attackBackExtentX : fp.backExtentX;
		return Math.max(38, Math.min(72, back + 14));
	}

	function getClashDistance(): number {
		const wL = leftSpriteAssets?.json?.bset?.width || 64;
		const wR = rightSpriteAssets?.json?.bset?.width || 64;
		const fpL = getFootprintForAssets(leftSpriteAssets, leftWeapon?.id ?? 0);
		const fpR = getFootprintForAssets(rightSpriteAssets, rightWeapon?.id ?? 0);
		const frontL = hasGroundedM1Pose(leftSpriteAssets) ? fpL.attackFrontExtentX : fpL.frontExtentX;
		const frontR = hasGroundedM1Pose(rightSpriteAssets) ? fpR.attackFrontExtentX : fpR.frontExtentX;
		return Math.max(58, Math.round((wL + wR) / 2), Math.round((frontL + frontR) * 0.85));
	}

	function isRange1FlyingSoloStart(r: 1 | 2, first: DuelSide, lFly: boolean, rFly: boolean): boolean {
		return r === 1 && ((first === 'left' && lFly) || (first === 'right' && rFly));
	}

	function getRange1FocusCamX(focus: DuelSide, lx: number, rx: number): number {
		const raw = focus === 'left' ? lx - 88 : rx - (CANVAS_W - 88);
		return Math.max(0, Math.min(MAX_CAM_X, Math.round(raw)));
	}

	function applyIdleLayout(
		r: 1 | 2,
		first: DuelSide,
		lFly: boolean,
		rFly: boolean,
		focus: DuelSide = first
	) {
		const soloFly = isRange1FlyingSoloStart(r, first, lFly, rFly);
		arena.flyingSoloStart = soloFly;
		arena.flyingHasLanded = false;

		if (r === 2) {
			const pos = getStartPositions(2);
			arena.leftWorldX = pos.leftX;
			arena.rightWorldX = pos.rightX;
			arena.camX = first === 'left' ? 0 : MAX_CAM_X;
			arena.range1BaseCamX = CENTER_CAM_X;
			arena.leftHoverDy = lFly ? FLY_RANGED_ALT : 0;
			arena.rightHoverDy = rFly ? FLY_RANGED_ALT : 0;
			return;
		}

		if (soloFly) {
			const clashDist = getClashDistance();
			if (first === 'right') {
				arena.leftWorldX = 160;
				arena.rightWorldX = 516;
				arena.camX = MAX_CAM_X;
				arena.range1BaseCamX = Math.max(
					0,
					Math.min(MAX_CAM_X, Math.round((160 + (160 + clashDist)) * 0.5 - CANVAS_W / 2))
				);
				arena.leftHoverDy = lFly ? FLY_LOW_ALT : 0;
				arena.rightHoverDy = FLY_HIGH_ALT;
			} else {
				arena.leftWorldX = 124;
				arena.rightWorldX = 480;
				arena.camX = 0;
				arena.range1BaseCamX = Math.max(
					0,
					Math.min(MAX_CAM_X, Math.round((480 - clashDist + 480) * 0.5 - CANVAS_W / 2))
				);
				arena.leftHoverDy = FLY_HIGH_ALT;
				arena.rightHoverDy = rFly ? FLY_LOW_ALT : 0;
			}
			return;
		}

		const edgeL = getSideRange1EdgeOffset(leftSpriteAssets, leftWeapon?.id ?? 0, hasGroundedM1Pose(leftSpriteAssets));
		const edgeR = getSideRange1EdgeOffset(rightSpriteAssets, rightWeapon?.id ?? 0, hasGroundedM1Pose(rightSpriteAssets));
		const lx = edgeL >= 46 ? 160 : 168;
		const rx = edgeR >= 46 ? 480 : 472;
		const camFocus = getRange1FocusCamX(focus, lx, rx);
		arena.leftWorldX = lx;
		arena.rightWorldX = rx;
		arena.camX = camFocus;
		arena.range1BaseCamX = camFocus;
		arena.leftHoverDy = lFly ? FLY_LOW_ALT : 0;
		arena.rightHoverDy = rFly ? FLY_LOW_ALT : 0;
	}

	function resetArenaPositions() {
		applyIdleLayout(
			range,
			firstAttacker,
			isSideFlying(leftClass, leftSpriteAssets),
			isSideFlying(rightClass, rightSpriteAssets),
			previewFocusSide
		);
	}

	function stopPlaybackResetArena(clearLog = false) {
		isPlaying = false;
		if (clearLog) duelFinished = false;
		audioCtrl.stopBgm();
		arena.queue = [];
		arena.queueIdx = 0;
		arena.phase = 'idle';
		arena.phaseElapsedMs = 0;
		arena.impactFired = false;
		arena.attackSfxFired = false;
		arena.meleeWhooshFired = false;
		arena.projState = 'none';
		arena.projElapsedMs = 0;
		arena.projDurMs = 0;
		arena.projMissMs = 0;
		arena.projImpactTick = 0;
		arena.projImpactAccMs = 0;
		arena.projMeta = null;
		arena.stepSfxAccMs = 0;
		arena.swoopSfxFired = false;
		arena.approachNeedsMove = true;
		arena.lastSignalTickL = -1;
		arena.lastSignalTickR = -1;
		arena.leftScript = 'M0_0';
		arena.rightScript = 'M0_0';
		arena.leftTick = 0;
		arena.rightTick = 0;
		arena.leftRecoilMs = 0;
		arena.rightRecoilMs = 0;
		arena.leftWhiteFlashMs = 0;
		arena.rightWhiteFlashMs = 0;
		arena.leftAlphaFade = leftStats.hp <= 0 ? 0 : 1;
		arena.rightAlphaFade = rightStats.hp <= 0 ? 0 : 1;
		resetArenaPositions();
		arena.skillTargetDim = 0;
		arena.skillTintMs = 0;
		arena.afterimageSide = null;
		arena.afterimageRgb = null;
		arena.afterimageHistory = [];
		arena.lastAfterimageSampleTick = -999;
		arena.shieldOverlayMs = 0;
		arena.pendingDullahanRevive = false;
		arena.reviveElapsedMs = 0;
		arena.reviveTargetHp = 0;
		arena.bgDimAlpha = 0;
		arena.bannerText = '';
		arena.bannerAgeMs = 0;
		activeBanner = null;
		liveMessage = null;
		arena.shakeMs = 0;
		arena.shakeCrit = false;
		arena.flashAlpha = 0;
		arena.popups = [];
		if (clearLog) {
			battleLog = [];
			lastResult = null;
			lastReplayCode = '';
			lastReplayPayload = null;
		}
	}

	function formatHistoryLabel(p: DuelReplayPayload, winner: DuelSide | null): string {
		const lName = charactersById.get(p.left.charId)?.name?.en ?? `ID ${p.left.charId}`;
		const rName = charactersById.get(p.right.charId)?.name?.en ?? `ID ${p.right.charId}`;
		const tag = p.mode === 'ko' ? 'KO' : '1R';
		const winTag = winner === 'left' ? ` → ${lName}` : winner === 'right' ? ` → ${rName}` : '';
		return `${lName} vs ${rName} (${tag}${winTag})`;
	}

	function pushHistoryEntry(code: string, payload: DuelReplayPayload, winner: DuelSide | null) {
		const entry: SavedDuelHistoryEntry = {
			id: `${payload.seed}_${Date.now()}`,
			label: formatHistoryLabel(payload, winner),
			code,
			mode: payload.mode,
			winner,
			savedAt: Date.now()
		};
		const next = [entry, ...savedHistory.filter((h) => h.code !== code)].slice(0, 10);
		savedHistory = next;
		saveDuelHistory(next);
	}

	async function copyReplayCode() {
		let code = lastReplayCode;
		if (!code) {
			const payload: DuelReplayPayload = {
				seed: lastSeed || 1,
				mode: lastMode,
				bg: selectedBg,
				range,
				first: firstAttacker,
				forceCrit,
				forceSkill,
				left: { ...leftConfig },
				right: { ...rightConfig }
			};
			code = encodeDuelReplay(payload);
			lastReplayPayload = payload;
			lastReplayCode = code;
		}
		if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
			try {
				await navigator.clipboard.writeText(code);
			} catch {
				// fallback below
			}
		}
		copyFeedback = true;
		setTimeout(() => (copyFeedback = false), 1800);
	}

	function saveCurrentToHistory() {
		if (!lastReplayCode || !lastReplayPayload) {
			const payload: DuelReplayPayload = {
				seed: lastSeed || 1,
				mode: lastMode,
				bg: selectedBg,
				range,
				first: firstAttacker,
				forceCrit,
				forceSkill,
				left: { ...leftConfig },
				right: { ...rightConfig }
			};
			const code = encodeDuelReplay(payload);
			lastReplayPayload = payload;
			lastReplayCode = code;
			pushHistoryEntry(code, payload, lastResult?.winner ?? null);
			return;
		}
		pushHistoryEntry(lastReplayCode, lastReplayPayload, lastResult?.winner ?? null);
	}

	function applyAndWatchReplay(payload: DuelReplayPayload, rawCode?: string, saveToHistory = true) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		selectedBg = payload.bg;
		range = payload.range;
		firstAttacker = payload.first;
		forceCrit = payload.forceCrit;
		forceSkill = payload.forceSkill;
		leftConfig = { ...payload.left };
		rightConfig = { ...payload.right };
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
		const code = rawCode?.trim() || encodeDuelReplay(payload);
		launchDuel(payload.mode, payload.seed, saveToHistory ? code : undefined);
	}

	function importReplayCode() {
		importError = '';
		const parsed = decodeDuelReplay(importCodeInput);
		if (!parsed) {
			importError = loc({
				en: 'Invalid replay code (expected TRS2-... or TRS1-...)',
				ja: '無効なリプレイコードです（TRS2-... / TRS1-...）',
				vi: 'Mã replay không hợp lệ (cần dạng TRS2-... hoặc TRS1-...)'
			});
			return;
		}
		applyAndWatchReplay(parsed, importCodeInput.trim(), true);
	}

	function playHistoryEntry(entry: SavedDuelHistoryEntry) {
		const parsed = decodeDuelReplay(entry.code);
		if (!parsed) {
			removeHistoryEntry(entry.id);
			return;
		}
		applyAndWatchReplay(parsed, entry.code, false);
	}

	function removeHistoryEntry(id: string) {
		const next = savedHistory.filter((h) => h.id !== id);
		savedHistory = next;
		saveDuelHistory(next);
	}

	function onChangeWeapon(side: DuelSide, wid: number) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		previewFocusSide = side;
		if (side === 'left') {
			leftConfig = { ...leftConfig, weaponId: wid, spriteOverride: '' };
		} else {
			rightConfig = { ...rightConfig, weaponId: wid, spriteOverride: '' };
		}
		audioCtrl.playSfx('ui', 0.45);
	}

	function applyPreset(preset: DuelPreset) {
		stopPlaybackResetArena(true);
		activePresetId = preset.id;
		range = preset.range;
		firstAttacker = 'left';
		previewFocusSide = 'left';
		const meta = getBgMeta(preset.bg);
		selectedBg = preset.bg;
		leftConfig = { ...preset.left, terrainId: meta.terrainId };
		rightConfig = { ...preset.right, terrainId: meta.terrainId };
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
	}

	function resetHpOnly() {
		previewFocusSide = firstAttacker;
		stopPlaybackResetArena(true);
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
		arena.koSide = null;
	}

	function swapSides() {
		previewFocusSide = firstAttacker;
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

		const randBg =
			cleanBgs.length > 0 ? cleanBgs[Math.floor(Math.random() * Math.min(25, cleanBgs.length))] : selectedBg;
		const randTid = getBgMeta(randBg).terrainId;

		const makeCfg = (c: Character): FighterConfig => {
			const cls = getSideClasses(c.id)[0];
			const clsId = cls?.id ?? c.defaultClassId ?? 67;
			const wpns = getSideWeapons(c.id, clsId, false);
			const prefOffId = (c.startingWeapons ?? [])
				.map((sw) => sw.itemId)
				.find((id) => wpns.some((w) => w.id === id));
			const wpnId = prefOffId ?? wpns[0]?.id ?? 0;
			return {
				charId: c.id,
				classId: clsId,
				level: Math.max(c.baseLevel ?? 1, 14),
				weaponId: wpnId,
				terrainId: randTid,
				kills: 20,
				supportBonus: 0,
				charisma: false,
				spriteOverride: ''
			};
		};

		stopPlaybackResetArena(true);
		activePresetId = 'random';
		selectedBg = randBg;
		leftConfig = makeCfg(c1);
		rightConfig = makeCfg(c2);
		leftCurrentHp = null;
		rightCurrentHp = null;
		leftDullahanUsed = false;
		rightDullahanUsed = false;
	}

	function onSelectCharacterForSide(side: DuelSide, nextCharId: number) {
		stopPlaybackResetArena(true);
		activePresetId = 'custom';
		previewFocusSide = side;
		const ch = charactersById.get(nextCharId);
		const sideClasses = getSideClasses(nextCharId);
		const clsId = sideClasses[0]?.id ?? ch?.defaultClassId ?? 67;
		const wpns = getSideWeapons(nextCharId, clsId, false);
		const prefOffId = (ch?.startingWeapons ?? [])
			.map((sw) => sw.itemId)
			.find((id) => wpns.some((w) => w.id === id));
		const wpnId = prefOffId ?? wpns[0]?.id ?? 0;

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
		previewFocusSide = side;
		const cfg = side === 'left' ? leftConfig : rightConfig;
		const wpns = getSideWeapons(cfg.charId, nextClassId, false);
		const keepWpn = wpns.some((w) => w.id === cfg.weaponId) ? cfg.weaponId : (wpns[0]?.id ?? 0);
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

	function scriptDurationTicks(assets: LoadedSpriteAssets | null, scriptName: string): number {
		return getScriptDurationTicks(assets?.json, scriptName);
	}

	function getMoveCategory(
		cls: TrsClass | null,
		assets: LoadedSpriteAssets | null
	): 'foot' | 'armor' | 'horse' | 'wing' | 'dragon' {
		const flags = cls?.unitTypeFlags ?? [];
		const cType = cls?.classType ?? 0;
		const moveType = assets?.json?.bset?.moveType ?? 0;
		const enName = (cls?.name?.en ?? '').toLowerCase();
		if (cType === 2 || moveType === 3 || moveType === 8 || flags[3] || flags[4]) {
			return flags[7] || /dragon|wyvern|draco|mamon/.test(enName) ? 'dragon' : 'wing';
		}
		if (cType === 1 || flags[0]) return 'horse';
		if (flags[2] || /armor|general|iron knight|baron|gold knight/.test(enName)) return 'armor';
		return 'foot';
	}

	function playMovementAudioForSide(cls: TrsClass | null, assets: LoadedSpriteAssets | null) {
		const cat = getMoveCategory(cls, assets);
		audioCtrl.playStepSfx(cat);
		if (cat === 'horse' && cls?.unitTypeFlags?.[2]) {
			audioCtrl.playSfx('stepArmor', 0.45);
		}
	}

	function getScriptImpactTick(animJson: BattleAnimJson | null | undefined, scriptName: string): number {
		const bset = animJson?.bset;
		if (bset) {
			if (scriptName === 'M1_0' && (bset.hitFrameM1_0 ?? 0) > 0) return bset.hitFrameM1_0!;
			if (scriptName === 'M1_1' && (bset.hitFrameM1_1 ?? 0) > 0) return bset.hitFrameM1_1!;
			if (scriptName === 'M1_8' && (bset.hitFrameM1_8 ?? 0) > 0) return bset.hitFrameM1_8!;
		}
		const sc = animJson?.scripts?.[scriptName];
		if (sc) {
			let earliest = Infinity;
			for (const tr of sc.tracks ?? []) {
				if (!tr.active || !tr.steps?.length) continue;
				let acc = 0;
				for (const st of tr.steps) {
					if ((st.frameFlags || 0) & 0x01) {
						earliest = Math.min(earliest, acc);
						break;
					}
					acc += Math.max(1, st.durationTicks || 0);
				}
			}
			if (Number.isFinite(earliest) && earliest > 0) return earliest;
		}
		return Math.max(4, Math.floor(getScriptDurationTicks(animJson, scriptName) * 0.48));
	}

	function enterApproachPhase(strike: DuelStrike) {
		arena.phase = 'approach';
		arena.phaseElapsedMs = 0;
		arena.stepSfxAccMs = 0;
		arena.swoopSfxFired = false;
		const atkAssets = strike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
		const atkClass = strike.attacker === 'left' ? leftClass : rightClass;
		const atkWpn = strike.attacker === 'left' ? leftWeapon : rightWeapon;
		const isRangedOrMagic = range === 2 || isMagicWeapon(atkWpn) || atkWpn?.type === 3;
		const dir = strike.attacker === 'left' ? 1 : -1;
		const clashDist = getClashDistance();
		const defX = strike.defender === 'left' ? arena.leftWorldX : arena.rightWorldX;
		const curAtkX = strike.attacker === 'left' ? arena.leftWorldX : arena.rightWorldX;
		const curAtkDy = strike.attacker === 'left' ? arena.leftHoverDy : arena.rightHoverDy;
		const isFlyingAtk = isSideFlying(atkClass, atkAssets);
		const targetAtkX = isRangedOrMagic ? curAtkX : defX - dir * clashDist;
		const travelDist = Math.abs(targetAtkX - curAtkX);
		const needsFlyDescend = isFlyingAtk && curAtkDy < -2;

		arena.approachNeedsMove = !isRangedOrMagic && (travelDist > 4 || needsFlyDescend);
		arena.approachStartX = curAtkX;
		arena.approachTargetX = targetAtkX;
		arena.approachStartDy = isFlyingAtk ? curAtkDy : 0;
		arena.approachTargetDy = 0;

		const approachScript = isRangedOrMagic || !arena.approachNeedsMove
			? 'M0_0'
			: isFlyingAtk
				? pickScriptName(atkAssets, ['M0_10', 'M0_1', 'M0_0'])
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

		if (arena.approachNeedsMove) {
			if (isFlyingAtk) {
				audioCtrl.playSfx('swoop', 0.68);
				arena.swoopSfxFired = true;
			} else {
				playMovementAudioForSide(atkClass, atkAssets);
			}
		}
	}

	function beginStrikeAtIndex(idx: number) {
		if (idx >= arena.queue.length) {
			duelFinished = true;
			arena.phase = 'postHold';
			arena.phaseElapsedMs = 0;
			arena.leftScript = 'M0_0';
			arena.rightScript = 'M0_0';
			arena.leftRecoilMs = 0;
			arena.rightRecoilMs = 0;
			arena.skillTargetDim = 0;
			arena.skillTintMs = 0;
			arena.afterimageSide = null;
			arena.afterimageHistory = [];
			arena.bgDimAlpha = 0;
			if (lastResult?.winner) {
				arena.koSide = lastResult.winner === 'left' ? 'right' : 'left';
				const wName =
					lastResult.winner === 'left'
						? (leftChar?.name ?? { en: 'Left', ja: '左', vi: 'Trái' })
						: (rightChar?.name ?? { en: 'Right', ja: '右', vi: 'Phải' });
				arena.bannerText = `${loc(wName).toUpperCase()} WINS!`;
				arena.bannerColor = '#ffd166';
				arena.bannerAgeMs = 2000;
				activeBanner = { text: arena.bannerText, color: arena.bannerColor };
				liveMessage = {
					en: `${wName.en} wins the duel!`,
					ja: `${wName.ja}の勝利！`,
					vi: `${wName.vi} giành chiến thắng!`
				};
			}
			return;
		}

		const strike = arena.queue[idx];
		arena.queueIdx = idx;
		arena.impactFired = false;
		arena.attackSfxFired = false;
		arena.meleeWhooshFired = false;
		arena.projState = 'none';
		arena.projElapsedMs = 0;
		arena.projDurMs = 0;
		arena.projMissMs = 0;
		arena.projImpactTick = 0;
		arena.projImpactAccMs = 0;
		arena.projMeta = null;
		arena.lastSignalTickL = -1;
		arena.lastSignalTickR = -1;
		arena.afterimageSide = null;
		arena.afterimageRgb = null;
		arena.afterimageHistory = [];
		arena.lastAfterimageSampleTick = -999;

		const atkWpn = strike.attacker === 'left' ? leftWeapon : rightWeapon;
		const atkName =
			strike.attacker === 'left'
				? (leftChar?.name ?? { en: 'P1', ja: 'P1', vi: 'P1' })
				: (rightChar?.name ?? { en: 'P2', ja: 'P2', vi: 'P2' });
		const wpnName = atkWpn?.name ?? { en: 'Weapon', ja: '武器', vi: 'Vũ khí' };
		liveMessage = {
			en: `${atkName.en} attacks with ${wpnName.en}!`,
			ja: `${atkName.ja}の${wpnName.ja}による攻撃！`,
			vi: `${atkName.vi} tấn công bằng ${wpnName.vi}!`
		};

		if (strike.skillProcId !== null || strike.crit) {
			const prof = getSkillVisualProfile(strike.skillProcId, strike.crit);
			arena.skillTintSide = strike.attacker;
			arena.skillTintBaseRgb = prof.tintRgb;
			arena.afterimageSide = strike.skillProcId !== null && prof.afterimageRgb ? strike.attacker : null;
			arena.afterimageRgb = prof.afterimageRgb;
			arena.afterimageStepTicks = prof.afterimageStep || 2;
			arena.skillTargetDim = strike.crit ? 0.24 : prof.bgDimAlpha;
			arena.skillCutinDurMs = prof.cutinMs;
			arena.bgDimAlpha = arena.skillTargetDim;

			const showCutin = strike.showSkillBanner || (strike.crit && strike.skillProcId === null);
			if (showCutin) {
				arena.skillTintMs = strike.skillProcId !== null ? 500 : 0;
				if (strike.skillProcName) {
					arena.bannerText = `★ ${loc(strike.skillProcName).toUpperCase()} ★`;
					arena.bannerColor = prof.bannerColor;
					arena.bannerAgeMs = 1250;
					activeBanner = { text: arena.bannerText, color: arena.bannerColor };
					audioCtrl.playSfx('skill', 0.84);
				} else if (strike.crit) {
					arena.bannerText = '★ CRITICAL! ★';
					arena.bannerColor = prof.bannerColor;
					arena.bannerAgeMs = 1100;
					activeBanner = { text: arena.bannerText, color: arena.bannerColor };
					audioCtrl.playSfx('critFlash', 0.85);
				}

				if (prof.cutinMs > 0) {
					arena.phase = 'skillCutin';
					arena.phaseElapsedMs = 0;
					arena.leftScript = 'M0_0';
					arena.rightScript = 'M0_0';
				} else {
					enterApproachPhase(strike);
				}
			} else {
				arena.skillTintMs = strike.skillProcId !== null ? 360 : 0;
				enterApproachPhase(strike);
			}
		} else {
			arena.skillTargetDim = 0;
			arena.skillTintMs = 0;
			arena.bgDimAlpha = 0;
			enterApproachPhase(strike);
		}

		battleLog = [...battleLog, strike];
	}

	function launchDuel(mode: DuelMode, forcedSeed?: number, saveImportedCode?: string) {
		if (!canAnyoneAttack) {
			liveMessage = {
				en: `Neither fighter can attack at Range ${range}. Switch range or equip a compatible weapon.`,
				ja: `射程${range}では両者とも攻撃できません。射程または武器を変更してください。`,
				vi: `Cả hai đấu sĩ đều không thể tấn công ở tầm ${range}. Hãy đổi tầm hoặc đổi vũ khí.`
			};
			return;
		}
		if (leftStats.hp <= 0 || rightStats.hp <= 0) {
			leftCurrentHp = null;
			rightCurrentHp = null;
			leftDullahanUsed = false;
			rightDullahanUsed = false;
		}

		const prePayloadBase = {
			mode,
			bg: selectedBg,
			range,
			first: firstAttacker,
			forceCrit,
			forceSkill,
			left: {
				...leftConfig,
				...(leftCurrentHp !== null && leftStats.hp < leftStats.maxHp
					? { customStats: { ...(leftConfig.customStats ?? {}), hp: leftStats.hp } }
					: {})
			},
			right: {
				...rightConfig,
				...(rightCurrentHp !== null && rightStats.hp < rightStats.maxHp
					? { customStats: { ...(rightConfig.customStats ?? {}), hp: rightStats.hp } }
					: {})
			}
		};

		audioCtrl.unlock();
		previewFocusSide = firstAttacker;
		resetArenaPositions();
		duelFinished = false;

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
				params: calcParams,
				forceCrit,
				forceSkill,
				seed: forcedSeed
			}
		);

		lastSeed = sim.seed;
		lastMode = mode;
		const fullPayload: DuelReplayPayload = { seed: sim.seed, ...prePayloadBase };
		lastReplayPayload = fullPayload;
		lastReplayCode = encodeDuelReplay(fullPayload);
		if (saveImportedCode) {
			pushHistoryEntry(saveImportedCode, fullPayload, sim.winner);
		}

		lastResult = { strikes: sim.strikes, winner: sim.winner };
		leftDullahanUsed = sim.leftDullahanUsed;
		rightDullahanUsed = sim.rightDullahanUsed;

		arena.queue = sim.strikes;
		arena.koSide = null;
		arena.pendingDullahanRevive = false;
		arena.reviveElapsedMs = 0;
		arena.reviveTargetHp = 0;
		arena.leftAlphaFade = 1;
		arena.rightAlphaFade = 1;
		arena.popups = [];
		battleLog = [];
		isPlaying = sim.strikes.length > 0;
		if (sim.strikes.length > 0) {
			audioCtrl.playBgm(bgmTrack);
			arena.phase = 'ready';
			arena.phaseElapsedMs = 0;
			arena.leftScript = 'M0_0';
			arena.rightScript = 'M0_0';
			arena.leftTick = 0;
			arena.rightTick = 0;
		}
	}

	function replayLast() {
		if (!lastResult || lastResult.strikes.length === 0) {
			launchDuel('ko');
			return;
		}
		audioCtrl.unlock();
		previewFocusSide = firstAttacker;
		resetArenaPositions();
		duelFinished = false;
		audioCtrl.playBgm(bgmTrack);

		const first = lastResult.strikes[0];
		displayLeftHp = first.attacker === 'left' ? first.atkHpBefore : first.defHpBefore;
		displayRightHp = first.attacker === 'right' ? first.atkHpBefore : first.defHpBefore;
		arena.queue = lastResult.strikes;
		arena.koSide = null;
		arena.pendingDullahanRevive = false;
		arena.reviveElapsedMs = 0;
		arena.reviveTargetHp = 0;
		arena.leftAlphaFade = 1;
		arena.rightAlphaFade = 1;
		arena.popups = [];
		battleLog = [];
		isPlaying = true;
		arena.phase = 'ready';
		arena.phaseElapsedMs = 0;
		arena.leftScript = 'M0_0';
		arena.rightScript = 'M0_0';
		arena.leftTick = 0;
		arena.rightTick = 0;
	}

	function spawnImpactEffects(strike: DuelStrike, x: number, y: number, atkWpn: TrsItem | null) {
		liveMessage = strike.log;

		if (strike.miss) {
			audioCtrl.playSfx('dodge', 0.78);
			arena.popups.push({
				id: nextPopupId++,
				x,
				y: y - 36,
				text: 'MISS',
				color: '#e2e8f0',
				age: 0,
				maxAge: 950
			});
			return;
		}

		if (strike.shieldProc) {
			audioCtrl.playSfx('shield', 0.85);
			arena.shieldOverlaySide = strike.defender;
			arena.shieldOverlayMs = 520;
		} else {
			audioCtrl.playHitSfx({
				weaponType: atkWpn?.type ?? 0,
				isMagic: isMagicWeapon(atkWpn),
				crit: strike.crit,
				zeroDamage: strike.damage === 0
			});
		}

		arena.shakeMs = SHAKE_DUR_MS;
		arena.shakeCrit = strike.crit || strike.skillProcId !== null;
		arena.flashAlpha = strike.crit ? 0.52 : strike.skillProcId !== null ? 0.42 : 0.22;
		const sacredVfx = atkWpn ? SACRED_WEAPON_VFX[atkWpn.id] : undefined;
		arena.flashColor = sacredVfx?.secondary ?? (strike.skillProcId !== null ? '#bae6fd' : strike.crit ? '#fef08a' : '#ffffff');

		if (strike.damage === 0) {
			arena.popups.push({
				id: nextPopupId++,
				x,
				y: y - 36,
				text: 'NO DAMAGE',
				color: '#cbd5e1',
				age: 0,
				maxAge: 950
			});
		} else if (strike.shieldProc) {
			arena.popups.push({
				id: nextPopupId++,
				x,
				y: y - 36,
				text: 'SHIELD',
				color: '#93c5fd',
				age: 0,
				maxAge: 950
			});
		}
	}

	const LOOPING_SCRIPTS = new Set(['M0_0', 'M0_1']);

	function getFootprintForAssets(assets: LoadedSpriteAssets | null, weaponId = 0): SpriteFootprint {
		if (!assets?.img) {
			return {
				footOffsetY: 34,
				attackFootOffsetY: 34,
				shadowOffsetX: 0,
				shadowRadiusX: 18,
				attackShadowOffsetX: 0,
				attackShadowRadiusX: 18,
				backExtentX: 20,
				frontExtentX: 24,
				attackBackExtentX: 20,
				attackFrontExtentX: 24,
				riderSaddleDx: 0,
				riderSaddleDy: 0,
				spriteHeight: 72,
				isFloating: false
			};
		}
		const source = getRecoloredSpriteSource(assets.img, assets.meta.id, assets.upalId, palettes, weaponId, 0);
		return measureSpriteFootprint(source, assets.json, assets.meta.id);
	}

	function drawFighterSprite(
		ctx: CanvasRenderingContext2D,
		assets: LoadedSpriteAssets | null,
		weaponId: number,
		glowPhase: number,
		scriptName: string,
		tVal: number,
		centerX: number,
		originY: number,
		flip: boolean,
		tintFilter: string,
		whiteFlash: boolean,
		alpha: number,
		idleMode: 'breathe' | 'ready' | 'combatIdle' | 'holdLast' = 'breathe',
		tintRgb: [number, number, number] | null = null,
		includeChained = true,
		projectileScaleX = 1,
		airborneMount = false,
		riderSaddleDx = 0,
		riderSaddleDy = 0
	) {
		if (!assets?.img || alpha <= 0.01) return;
		const source = getRecoloredSpriteSource(assets.img, assets.meta.id, assets.upalId, palettes, weaponId, glowPhase);
		drawPs1BattleScript(ctx, source, assets.json, scriptName, tVal, centerX, originY, {
			flipX: flip,
			filter: tintFilter,
			whiteFlash,
			alpha,
			includeChained,
			loop: LOOPING_SCRIPTS.has(scriptName),
			idleMode,
			tintRgb,
			projectileScaleX,
			airborneMount,
			riderSaddleDx,
			riderSaddleDy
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
		let frameAccMs = 0;

		const renderFrame = (now: number) => {
			const elapsed = Math.min(180, Math.max(0, now - lastNow));
			lastNow = now;
			if (targetFps === 30) {
				frameAccMs += elapsed;
				if (frameAccMs < 1000 / 30 - 1) {
					rafHandle = requestAnimationFrame(renderFrame);
					return;
				}
			}
			const rawDt = targetFps === 30 ? Math.min(180, frameAccMs || elapsed) : elapsed;
			frameAccMs = 0;
			const dt = rawDt * speed;
			const tickIntervalMs = 1000 / 30;

			if (arena.phase !== 'settled') {
				// Advance sprite script ticks (~30 ticks/s base); freeze once settled after battle end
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

			const sideCamX = (s: DuelSide) => (s === 'left' ? 0 : MAX_CAM_X);
			// Range 1 camera stays strictly static unless defender's M0_4 dodge shifts backward,
			// OR flying-unit first attacker begins solo in the sky and swoops down to the shared 2-unit screen.
			let range1DodgePan = 0;
			if (range === 1 && (!arena.flyingSoloStart || arena.flyingHasLanded)) {
				if (arena.leftScript === 'M0_4') {
					const dxL =
						getScriptActiveMotionDx(leftSpriteAssets?.json, 'M0_4', arena.leftTick, false) *
						(flipLeft ? -1 : 1);
					if (Math.abs(dxL) > 4) range1DodgePan = Math.max(-48, Math.min(48, Math.round(dxL * 0.85)));
				} else if (arena.rightScript === 'M0_4') {
					const dxR =
						getScriptActiveMotionDx(rightSpriteAssets?.json, 'M0_4', arena.rightTick, false) *
						(flipRight ? -1 : 1);
					if (Math.abs(dxR) > 4) range1DodgePan = Math.max(-48, Math.min(48, Math.round(dxR * 0.85)));
				}
			}
			const range1SoloCamX = sideCamX(firstAttacker);
			const range1SharedCamX = Math.max(0, Math.min(MAX_CAM_X, arena.range1BaseCamX + range1DodgePan));
			const range1CamX = arena.flyingSoloStart && !arena.flyingHasLanded ? range1SoloCamX : range1SharedCamX;

			let targetCamX =
				arena.phase === 'settled'
					? arena.camX
					: range === 2
						? sideCamX(firstAttacker)
						: range1CamX;
			let targetDimAlpha = 0;
			let approachProgress = 0;

			const curStrike = arena.queue[arena.queueIdx] ?? null;

			if (arena.phase === 'settled') {
				targetCamX = arena.camX;
				targetDimAlpha = 0;
			} else if (isPlaying && arena.phase === 'ready') {
				arena.phaseElapsedMs += dt;
				targetCamX =
					range === 2 ? sideCamX(curStrike?.attacker ?? firstAttacker) : range1CamX;
				targetDimAlpha = 0;
				if (arena.phaseElapsedMs >= 420) {
					beginStrikeAtIndex(0);
				}
			} else if (isPlaying && arena.phase === 'postHold') {
				arena.phaseElapsedMs += rawDt;
				const lastStrike = arena.queue[arena.queue.length - 1];
				targetCamX =
					range === 2
						? sideCamX(lastStrike?.defender ?? firstAttacker)
						: range1CamX;
				targetDimAlpha = 0;
				if (arena.phaseElapsedMs >= 2000) {
					arena.phase = 'settled';
					arena.phaseElapsedMs = 0;
					isPlaying = false;
					audioCtrl.stopBgm();
				}
			} else if (isPlaying && curStrike) {
				arena.phaseElapsedMs += dt;
				const atkWpn = curStrike.attacker === 'left' ? leftWeapon : rightWeapon;
				const atkClass = curStrike.attacker === 'left' ? leftClass : rightClass;
				const isMagic = isMagicWeapon(atkWpn);
				const isBow = atkWpn?.type === 3;
				const isRangedOrMagic = range === 2 || isMagic || isBow;
				const atkAssets = curStrike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
				const defAssets = curStrike.defender === 'left' ? leftSpriteAssets : rightSpriteAssets;
				const dir = curStrike.attacker === 'left' ? 1 : -1;

				const beginBetweenOrNext = () => {
					if (curStrike.defender === 'left' && arena.leftScript !== 'M0_4') {
						arena.leftScript = 'M0_0';
						arena.leftTick = 0;
					}
					if (curStrike.defender === 'right' && arena.rightScript !== 'M0_4') {
						arena.rightScript = 'M0_0';
						arena.rightTick = 0;
					}
					if (curStrike.attacker === 'left') {
						arena.leftScript = 'M0_0';
						arena.leftTick = 0;
					} else {
						arena.rightScript = 'M0_0';
						arena.rightTick = 0;
					}
					arena.skillTargetDim = 0;
					arena.afterimageSide = null;
					arena.afterimageHistory = [];
					arena.phase = 'between';
					arena.phaseElapsedMs = 0;
				};

				const sampleAfterimage = (scName: string, curTick: number, wx: number, dy: number) => {
					if (arena.afterimageSide !== curStrike.attacker || !arena.afterimageRgb) return;
					if (
						curTick !== arena.lastAfterimageSampleTick &&
						curTick >= 0 &&
						curTick - arena.lastAfterimageSampleTick >= arena.afterimageStepTicks
					) {
						arena.lastAfterimageSampleTick = curTick;
						arena.afterimageHistory = [
							...arena.afterimageHistory.slice(-3),
							{ script: scName, tick: curTick, worldX: wx, hoverDy: dy }
						];
					}
				};

				if (arena.phase === 'skillCutin') {
					targetCamX = range === 2 ? sideCamX(curStrike.attacker) : range1CamX;
					targetDimAlpha = arena.skillTargetDim;
					if (arena.phaseElapsedMs >= arena.skillCutinDurMs) {
						enterApproachPhase(curStrike);
					}
				} else if (arena.phase === 'approach') {
					const isSoloSwoop = range === 1 && arena.flyingSoloStart && !arena.flyingHasLanded;
					const moveDist = Math.abs(arena.approachTargetX - arena.approachStartX);
					const isBurstFollowup = (curStrike.burstIndex ?? 0) > 0 && !arena.approachNeedsMove;
					const approachDur = isBurstFollowup
						? 20
						: isRangedOrMagic
							? 110
							: isSoloSwoop
								? 540
								: arena.approachNeedsMove
									? Math.max(360, Math.min(620, Math.round(280 + moveDist * 1.45)))
									: 110;
					const p = Math.min(1, arena.phaseElapsedMs / approachDur);
					approachProgress = p;
					const isFlyingAtk = isSideFlying(atkClass, atkAssets);

					if (!isRangedOrMagic && arena.approachNeedsMove) {
						const easeP = 1 - Math.pow(1 - p, 2);
						const nextX = arena.approachStartX + (arena.approachTargetX - arena.approachStartX) * easeP;
						const swoopEase = p < 0.5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
						const nextDy = isFlyingAtk
							? arena.approachStartDy + (arena.approachTargetDy - arena.approachStartDy) * swoopEase
							: 0;
						if (curStrike.attacker === 'left') {
							arena.leftWorldX = nextX;
							arena.leftHoverDy = nextDy;
						} else {
							arena.rightWorldX = nextX;
							arena.rightHoverDy = nextDy;
						}

						if (isFlyingAtk) {
							const curSc = curStrike.attacker === 'left' ? arena.leftScript : arena.rightScript;
							if (p >= 0.5 && curSc !== 'M0_2' && hasActiveTracks(atkAssets, 'M0_2')) {
								if (curStrike.attacker === 'left') {
									arena.leftScript = 'M0_2';
									arena.leftTick = 0;
								} else {
									arena.rightScript = 'M0_2';
									arena.rightTick = 0;
								}
							}
						} else {
							arena.stepSfxAccMs += dt;
							if (arena.stepSfxAccMs >= 160 && p < 0.85) {
								arena.stepSfxAccMs -= 160;
								playMovementAudioForSide(atkClass, atkAssets);
							}
						}
					}

					if (range === 2) {
						targetCamX = sideCamX(curStrike.attacker);
					} else if (isSoloSwoop) {
						targetCamX = range1SharedCamX;
					} else if (!isRangedOrMagic && arena.approachNeedsMove) {
						const atkX = curStrike.attacker === 'left' ? arena.leftWorldX : arena.rightWorldX;
						const defX = curStrike.defender === 'left' ? arena.leftWorldX : arena.rightWorldX;
						const clashMidX = (arena.approachTargetX + defX) * 0.5;
						const focusX = atkX * (1 - p * 0.4) + clashMidX * (p * 0.4);
						targetCamX = Math.max(0, Math.min(MAX_CAM_X, Math.round(focusX - CANVAS_W / 2)));
					} else {
						targetCamX = range1CamX;
					}
					targetDimAlpha = arena.skillTargetDim;

					if (arena.phase === 'approach' && arena.approachNeedsMove) {
						sampleAfterimage(
							curStrike.attacker === 'left' ? arena.leftScript : arena.rightScript,
							curStrike.attacker === 'left' ? arena.leftTick : arena.rightTick,
							curStrike.attacker === 'left' ? arena.leftWorldX : arena.rightWorldX,
							curStrike.attacker === 'left' ? arena.leftHoverDy : arena.rightHoverDy
						);
					}

					if (p >= 1) {
						if (isSoloSwoop) arena.flyingHasLanded = true;
						if (!isRangedOrMagic && arena.approachNeedsMove) {
							if (curStrike.attacker === 'left') {
								arena.leftWorldX = arena.approachTargetX;
								arena.leftHoverDy = arena.approachTargetDy;
							} else {
								arena.rightWorldX = arena.approachTargetX;
								arena.rightHoverDy = arena.approachTargetDy;
							}
							if (range === 1) {
								arena.range1BaseCamX = Math.max(
									0,
									Math.min(MAX_CAM_X, Math.round((arena.leftWorldX + arena.rightWorldX) * 0.5 - CANVAS_W / 2))
								);
							}
						}
						arena.phase = 'strike';
						arena.phaseElapsedMs = 0;
						arena.projState = 'none';
						arena.projElapsedMs = 0;
						arena.projDurMs = 0;
						arena.projMissMs = 0;
						arena.projImpactTick = 0;
						arena.projImpactAccMs = 0;
						const preferThrow = range === 2 && Boolean(getPs1ProjectileMeta(atkAssets?.json, 'M1_0')?.hasTr0);
						const skillFallback =
							curStrike.scriptName === 'M0_2'
								? ['M0_2', 'M0_8', 'M1_8', 'M1_0', 'M0_0']
								: curStrike.scriptName === 'M0_8'
									? ['M0_8', 'M0_2', 'M1_8', 'M1_0', 'M0_0']
									: curStrike.scriptName === 'M0_9'
										? ['M0_9', 'M1_8', 'M1_0', 'M0_0']
										: [curStrike.scriptName, 'M1_0', 'M0_0'];
						const sc = pickScriptName(
							atkAssets,
							preferThrow ? ['M1_0', curStrike.scriptName, 'M0_0'] : skillFallback
						);
						arena.projMeta = getPs1ProjectileMeta(atkAssets?.json, sc);
						if (curStrike.attacker === 'left') {
							arena.leftScript = sc;
							arena.leftTick = 0;
						} else {
							arena.rightScript = sc;
							arena.rightTick = 0;
						}
					}
				} else if (arena.phase === 'strike') {
					const activeAtkScript = curStrike.attacker === 'left' ? arena.leftScript : arena.rightScript;
					const strikeTicks = scriptDurationTicks(atkAssets, activeAtkScript);
					const impactTick = getScriptImpactTick(atkAssets?.json, activeAtkScript);
					const strikeDur = Math.max(380, strikeTicks * tickIntervalMs);
					const p = Math.min(1, arena.phaseElapsedMs / strikeDur);
					const projMeta = arena.projMeta ?? (arena.projMeta = getPs1ProjectileMeta(atkAssets?.json, activeAtkScript));
					const isRangedStrike = isRangedOrMagic;

					const triggerStrikeImpact = (defWorldX: number) => {
						if (arena.impactFired) return;
						arena.impactFired = true;
						spawnImpactEffects(curStrike, defWorldX - arena.camX, GROUND_Y - 36, atkWpn);

						if (curStrike.dullahanRevive) {
							arena.pendingDullahanRevive = true;
							arena.reviveSide = curStrike.defender;
							arena.reviveTargetHp = curStrike.defHpAfter;
							if (curStrike.defender === 'left') {
								leftCurrentHp = 0;
								rightCurrentHp = curStrike.atkHpAfter;
							} else {
								rightCurrentHp = 0;
								leftCurrentHp = curStrike.atkHpAfter;
							}
						} else {
							leftCurrentHp =
								curStrike.attacker === 'left' ? curStrike.atkHpAfter : curStrike.defHpAfter;
							rightCurrentHp =
								curStrike.attacker === 'right' ? curStrike.atkHpAfter : curStrike.defHpAfter;
						}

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
							if (curStrike.defender === 'left') {
								arena.leftRecoilMs = 333;
								arena.recoilDirL = dir;
								arena.leftWhiteFlashMs = 110;
							} else {
								arena.rightRecoilMs = 333;
								arena.recoilDirR = dir;
								arena.rightWhiteFlashMs = 110;
							}
						}
					};

					if (arena.skillTargetDim > 0) targetDimAlpha = arena.skillTargetDim;
					else if (curStrike.crit) targetDimAlpha = 0.24;

					const atkTick = curStrike.attacker === 'left' ? arena.leftTick : arena.rightTick;
					sampleAfterimage(
						activeAtkScript,
						atkTick,
						curStrike.attacker === 'left' ? arena.leftWorldX : arena.rightWorldX,
						curStrike.attacker === 'left' ? arena.leftHoverDy : arena.rightHoverDy
					);

					const lastSig = curStrike.attacker === 'left' ? arena.lastSignalTickL : arena.lastSignalTickR;
					if (atkTick !== lastSig) {
						if (curStrike.attacker === 'left') arena.lastSignalTickL = atkTick;
						else arena.lastSignalTickR = atkTick;
						const sig = getScriptSignalAtTick(atkAssets?.json, activeAtkScript, atkTick);
						if (sig.dim && (curStrike.crit || curStrike.scriptName === 'M1_8')) {
							targetDimAlpha = Math.max(targetDimAlpha, 0.30);
						}
						if (sig.flash) {
							arena.flashAlpha = Math.max(arena.flashAlpha, 0.24);
							arena.flashColor = '#ffffff';
						}
						if (sig.impact) arena.shakeMs = Math.max(arena.shakeMs, 75);
						if (sig.clearTint) {
							targetDimAlpha = 0;
						}
					}

					const atkWorldX = curStrike.attacker === 'left' ? arena.leftWorldX : arena.rightWorldX;
					const atkHoverDy = curStrike.attacker === 'left' ? arena.leftHoverDy : arena.rightHoverDy;
					const defWorldX = curStrike.defender === 'left' ? arena.leftWorldX : arena.rightWorldX;
					const defHoverDy = curStrike.defender === 'left' ? arena.leftHoverDy : arena.rightHoverDy;
					let strikeDone = false;

					if (!isRangedStrike) {
						// Pure melee strike
						targetCamX = range === 2 ? sideCamX(curStrike.attacker) : range1CamX;
						// Exact PS1 b_func_801020C0:541-555 melee slash SFX 8 ticks before impact (Sword 0x0C, Axe 0x10; Spear is silent)
						if (!arena.meleeWhooshFired && atkTick >= Math.max(0, impactTick - 8)) {
							arena.meleeWhooshFired = true;
							if (atkWpn?.type === 0) audioCtrl.playSfx('slashSword', 0.66);
							else if (atkWpn?.type === 2) audioCtrl.playSfx('slashAxe', 0.68);
						}
						if (!arena.impactFired && (atkTick >= impactTick || p >= 0.72)) {
							triggerStrikeImpact(defWorldX);
						}
						strikeDone = p >= 1 && arena.impactFired;
					} else {
						// PS1 Ranged / Magic 3-stage lifecycle (windup -> flight -> M0_7 target impact)
						const launchTick = Math.max(2, Math.min(impactTick, Math.max(4, strikeTicks - 4)));

						if (arena.projState === 'none') {
							targetCamX = range === 2 ? sideCamX(curStrike.attacker) : range1CamX;
							if (atkTick >= launchTick || p >= 0.85) {
								if (!arena.attackSfxFired) {
									arena.attackSfxFired = true;
									const clsEn = (atkClass?.name?.en ?? '').toLowerCase();
									const isDragonBreath = Boolean(atkClass?.unitTypeFlags?.[7]) || /dragon|mamon/.test(clsEn);
									if (isMagic && isDragonBreath) audioCtrl.playSfx('breathCast', 0.78);
									else if (isMagic && atkWpn?.type === 7) audioCtrl.playSfx('magicCast', 0.76);
									else if (isBow) audioCtrl.playSfx('bow', 0.74);
									else if (atkWpn?.type === 2) audioCtrl.playSfx('handAxe', 0.76);
									else if (atkWpn?.type === 1) audioCtrl.playSfx('javelin', 0.76);
									else if (atkWpn?.type === 0) audioCtrl.playSfx('swing', 0.72);
								}

								const facingLeft = curStrike.attacker === 'right';
								const lDx = projMeta?.launchDx ?? -20;
								const lDy = projMeta?.launchDy ?? 38;
								arena.projStartX = atkWorldX + (facingLeft ? lDx : -lDx);
								arena.projStartY = GROUND_Y - lDy + atkHoverDy;
								arena.projEndX = defWorldX;
								arena.projEndY = GROUND_Y - 36 + defHoverDy;
								arena.projX = arena.projStartX;
								arena.projY = arena.projStartY;
								arena.projAngleRad = 0;

								const travelDist = Math.max(40, Math.abs(arena.projEndX - arena.projStartX));
								if (projMeta?.hasTr0) {
									arena.projDurMs = Math.max(150, Math.min(640, Math.round((travelDist / 16) * tickIntervalMs)));
								} else if (projMeta?.hasCrossScreenM2) {
									arena.projDurMs = 520;
								} else {
									arena.projDurMs = range === 2 ? 340 : 120;
								}
								arena.projElapsedMs = 0;
								arena.projState = 'flying';
							}
						} else if (arena.projState === 'flying') {
							arena.projElapsedMs += dt;
							const fp = Math.min(1, arena.projElapsedMs / Math.max(1, arena.projDurMs));
							const pType = projMeta?.projType ?? 0;
							const arcH = pType === 1 ? 26 : pType === 2 ? 42 : pType === 3 || pType === 4 ? 46 : 0;
							const dxSpan = arena.projEndX - arena.projStartX;
							const dySpan = arena.projEndY - arena.projStartY;
							arena.projX = arena.projStartX + dxSpan * fp;
							arena.projY = arena.projStartY + dySpan * fp - Math.sin(fp * Math.PI) * arcH;
							const vx = dxSpan;
							const vy = dySpan - Math.PI * Math.cos(fp * Math.PI) * arcH;
							arena.projAngleRad =
								curStrike.attacker === 'left' ? Math.atan2(vy, vx) : Math.atan2(-vy, -vx);

							if (range === 2) {
								if (projMeta?.hasTr0) {
									targetCamX = Math.max(0, Math.min(MAX_CAM_X, Math.round(arena.projX - CANVAS_W / 2)));
								} else {
									targetCamX = fp < 0.2 ? sideCamX(curStrike.attacker) : sideCamX(curStrike.defender);
								}
							} else {
								targetCamX = range1CamX;
							}

							if (fp >= 1) {
								if (projMeta?.hasImpactAnim) {
									arena.projState = 'impact';
									arena.projImpactTick = 0;
									arena.projImpactAccMs = 0;
								} else {
									triggerStrikeImpact(arena.projEndX);
									if (curStrike.miss) {
										arena.projState = 'missPass';
										arena.projMissMs = 0;
									} else {
										arena.projState = 'done';
									}
								}
							}
						} else if (arena.projState === 'missPass') {
							arena.projElapsedMs += dt;
							arena.projMissMs += dt;
							const stepTicks = dt / tickIntervalMs;
							arena.projX += dir * 16 * stepTicks;
							arena.projY += 1.2 * stepTicks;
							targetCamX = range === 2 ? sideCamX(curStrike.defender) : range1CamX;
							if (arena.projMissMs >= 280) {
								arena.projState = 'done';
							}
						} else if (arena.projState === 'impact') {
							targetCamX = range === 2 ? sideCamX(curStrike.defender) : range1CamX;
							arena.projImpactAccMs += dt;
							while (arena.projImpactAccMs >= tickIntervalMs) {
								arena.projImpactAccMs -= tickIntervalMs;
								arena.projImpactTick += 1;
							}
							const impDelay = projMeta?.impactDelayTicks ?? 0;
							if (!arena.impactFired && arena.projImpactTick >= impDelay) {
								triggerStrikeImpact(defWorldX);
							}
							const m07Dur = projMeta?.m07DurTicks ?? 24;
							if (arena.impactFired && arena.projImpactTick >= m07Dur) {
								arena.projState = 'done';
							}
						} else {
							targetCamX = range === 2 ? sideCamX(curStrike.defender) : range1CamX;
						}

						strikeDone = arena.projState === 'done' && arena.impactFired;
					}

					if (strikeDone) {
						arena.projState = 'none';
						const needDrain =
							Math.round(displayLeftHp) !== leftStats.hp ||
							Math.round(displayRightHp) !== rightStats.hp;
						if (needDrain) {
							arena.phase = 'hpDrain';
							arena.phaseElapsedMs = 0;
						} else if (leftStats.hp <= 0 || rightStats.hp <= 0 || arena.pendingDullahanRevive) {
							arena.phase = 'koFade';
							arena.phaseElapsedMs = 0;
							audioCtrl.playSfx('ko', 0.85);
						} else {
							beginBetweenOrNext();
						}
					}
				} else if (arena.phase === 'hpDrain') {
					targetCamX = range === 2 ? sideCamX(curStrike.defender) : range1CamX;
					const drainedDone =
						Math.round(displayLeftHp) === leftStats.hp &&
						Math.round(displayRightHp) === rightStats.hp;
					if (drainedDone || arena.phaseElapsedMs >= 900) {
						if (leftStats.hp <= 0 || rightStats.hp <= 0 || arena.pendingDullahanRevive) {
							arena.phase = 'koFade';
							arena.phaseElapsedMs = 0;
							audioCtrl.playSfx('ko', 0.85);
						} else {
							beginBetweenOrNext();
						}
					}
				} else if (arena.phase === 'koFade') {
					const kp = Math.min(1, arena.phaseElapsedMs / 520);
					if (leftStats.hp <= 0) arena.leftAlphaFade = 1 - kp;
					if (rightStats.hp <= 0) arena.rightAlphaFade = 1 - kp;
					targetCamX = range === 2 ? sideCamX(curStrike.defender) : range1CamX;
					targetDimAlpha = 0;
					if (kp >= 1) {
						if (arena.pendingDullahanRevive) {
							arena.pendingDullahanRevive = false;
							arena.phase = 'revive';
							arena.phaseElapsedMs = 0;
							arena.reviveElapsedMs = 0;
							arena.leftAlphaFade = 1;
							arena.rightAlphaFade = 1;
							arena.leftScript = 'M0_0';
							arena.rightScript = 'M0_0';
							arena.bannerText = '★ *DULLAHAN ★';
							arena.bannerColor = '#7dd3fc';
							arena.bannerAgeMs = 1500;
							activeBanner = { text: arena.bannerText, color: '#7dd3fc' };
							audioCtrl.playSfx('skill', 0.88);
						} else {
							beginBetweenOrNext();
						}
					}
				} else if (arena.phase === 'revive') {
					arena.reviveElapsedMs = arena.phaseElapsedMs;
					targetCamX = range === 2 ? sideCamX(arena.reviveSide) : range1CamX;
					targetDimAlpha = 0;
					if (arena.reviveElapsedMs >= 1500) {
						if (arena.reviveSide === 'left') {
							leftCurrentHp = arena.reviveTargetHp;
						} else {
							rightCurrentHp = arena.reviveTargetHp;
						}
						const revWorldX = arena.reviveSide === 'left' ? arena.leftWorldX : arena.rightWorldX;
						arena.popups.push({
							id: nextPopupId++,
							x: revWorldX - arena.camX,
							y: GROUND_Y - 62,
							text: 'REVIVE!',
							color: '#7dd3fc',
							age: 0,
							maxAge: 1100
						});
						audioCtrl.playSfx('statUp', 0.88);
						arena.phase = 'hpDrain';
						arena.phaseElapsedMs = 0;
					}
				} else if (arena.phase === 'between') {
					const nextStrike = arena.queue[arena.queueIdx + 1] ?? null;
					targetCamX =
						range === 2
							? sideCamX(nextStrike?.attacker ?? curStrike.defender)
							: range1CamX;
					targetDimAlpha = 0;
					const betweenPause = (nextStrike?.burstIndex ?? 0) > 0 ? 85 : 200;
					if (arena.phaseElapsedMs >= betweenPause) {
						beginStrikeAtIndex(arena.queueIdx + 1);
					}
				}
			}

			// Smooth camera & background dimming transitions
			const camLerp =
				range === 2 || arena.phase === 'approach' || (arena.flyingSoloStart && !arena.flyingHasLanded)
					? Math.min(1, rawDt * 0.024)
					: Math.min(1, rawDt * 0.015);
			arena.camX += (targetCamX - arena.camX) * camLerp;
			arena.bgDimAlpha += (targetDimAlpha - arena.bgDimAlpha) * Math.min(1, rawDt * 0.016);
			if (arena.leftRecoilMs > 0) arena.leftRecoilMs = Math.max(0, arena.leftRecoilMs - rawDt);
			if (arena.rightRecoilMs > 0) arena.rightRecoilMs = Math.max(0, arena.rightRecoilMs - rawDt);
			if (arena.leftWhiteFlashMs > 0) arena.leftWhiteFlashMs = Math.max(0, arena.leftWhiteFlashMs - rawDt);
			if (arena.rightWhiteFlashMs > 0) arena.rightWhiteFlashMs = Math.max(0, arena.rightWhiteFlashMs - rawDt);
			if (arena.skillTintMs > 0) arena.skillTintMs = Math.max(0, arena.skillTintMs - rawDt);
			if (arena.shieldOverlayMs > 0) arena.shieldOverlayMs = Math.max(0, arena.shieldOverlayMs - rawDt);

			// PS1 Discrete 1-HP-per-26ms drain + crisp BGM00_46 tick SFX
			const targetL = leftStats.hp;
			const targetR = rightStats.hp;
			if (Math.round(displayLeftHp) !== targetL || Math.round(displayRightHp) !== targetR) {
				arena.drainAccMs += rawDt;
				const stepMs = Math.max(12, 26 / speed);
				while (arena.drainAccMs >= stepMs) {
					arena.drainAccMs -= stepMs;
					let dropped = false;
					const curL = Math.round(displayLeftHp);
					const curR = Math.round(displayRightHp);
					if (curL > targetL) {
						displayLeftHp = curL - 1;
						dropped = true;
					} else if (curL < targetL) {
						displayLeftHp = curL + 1;
					}
					if (curR > targetR) {
						displayRightHp = curR - 1;
						dropped = true;
					} else if (curR < targetR) {
						displayRightHp = curR + 1;
					}
					if (dropped) {
						audioCtrl.playSfx('hpTick', 0.34);
					}
					if (Math.round(displayLeftHp) === targetL && Math.round(displayRightHp) === targetR) break;
				}
			} else {
				arena.drainAccMs = 0;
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

			// --- Draw Arena Canvas (280x175 zoomed 16:10 viewport panning 640x240 PS1 battle BG) ---
			const cw = canvas.width;
			const ch = canvas.height;
			ctx.imageSmoothingEnabled = false;
			ctx.clearRect(0, 0, cw, ch);

			let shakeX = 0;
			let shakeY = 0;
			if (arena.shakeMs > 0) {
				const sIdx = Math.max(0, Math.min(PS1_SHAKE_TABLE.length - 1, Math.floor((SHAKE_DUR_MS - arena.shakeMs) / 25)));
				const sMult = arena.shakeCrit ? 1.25 : 0.75;
				shakeX = Math.round(PS1_SHAKE_TABLE[sIdx][0] * sMult);
				shakeY = Math.round(PS1_SHAKE_TABLE[sIdx][1] * sMult);
			}
			ctx.save();
			ctx.translate(shakeX, shakeY);

			const camCropX = Math.max(0, Math.min(640 - cw, Math.round(arena.camX)));
			if (bgImg) {
				if (bgImg.width >= cw && bgImg.height >= ch) {
					const bgCropY = Math.max(0, Math.min(bgImg.height - ch, 216 - GROUND_Y));
					const padL = Math.min(3, camCropX);
					const padR = Math.min(3, bgImg.width - (camCropX + cw));
					const padT = Math.min(3, bgCropY);
					const padB = Math.min(3, bgImg.height - (bgCropY + ch));
					ctx.drawImage(
						bgImg,
						camCropX - padL,
						bgCropY - padT,
						cw + padL + padR,
						ch + padT + padB,
						-padL,
						-padT,
						cw + padL + padR,
						ch + padT + padB
					);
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

			// Subtle ambient lighting dim on major Saint/Dragon skills, Crit, or Magic (no wrong dark-magic BG swaps)
			if (arena.bgDimAlpha > 0.01) {
				ctx.fillStyle = `rgba(6, 8, 18, ${arena.bgDimAlpha.toFixed(3)})`;
				ctx.fillRect(0, 0, cw, ch);
			}

			const getRecoilShift = (ms: number, rDir: number) => {
				if (ms <= 0) return 0;
				const idx = Math.max(0, Math.min(PS1_RECOIL_TABLE.length - 1, Math.floor((333 - ms) / 33)));
				return PS1_RECOIL_TABLE[idx] * rDir * 2;
			};
			const leftScreenX = Math.round(arena.leftWorldX - camCropX + getRecoilShift(arena.leftRecoilMs, arena.recoilDirL));
			const rightScreenX = Math.round(arena.rightWorldX - camCropX + getRecoilShift(arena.rightRecoilMs, arena.recoilDirR));

			const leftWpnId = leftWeapon?.id ?? 0;
			const rightWpnId = rightWeapon?.id ?? 0;
			const fpL = getFootprintForAssets(leftSpriteAssets, leftWpnId);
			const fpR = getFootprintForAssets(rightSpriteAssets, rightWpnId);
			const groundedFlyL = isSideGroundedFlying('left', leftSpriteAssets);
			const groundedFlyR = isSideGroundedFlying('right', rightSpriteAssets);
			const renderScriptL = groundedFlyL && arena.leftScript === 'M0_0' ? 'M1_0' : arena.leftScript;
			const renderTickL = groundedFlyL && arena.leftScript === 'M0_0' ? 0 : arena.leftTick;
			const includeChainedL = !(groundedFlyL && arena.leftScript === 'M0_0');
			const renderScriptR = groundedFlyR && arena.rightScript === 'M0_0' ? 'M1_0' : arena.rightScript;
			const renderTickR = groundedFlyR && arena.rightScript === 'M0_0' ? 0 : arena.rightTick;
			const includeChainedR = !(groundedFlyR && arena.rightScript === 'M0_0');

			const motDxL =
				getScriptActiveMotionDx(
					leftSpriteAssets?.json,
					renderScriptL,
					renderTickL,
					LOOPING_SCRIPTS.has(renderScriptL)
				) * (flipLeft ? -1 : 1);
			const motDxR =
				getScriptActiveMotionDx(
					rightSpriteAssets?.json,
					renderScriptR,
					renderTickR,
					LOOPING_SCRIPTS.has(renderScriptR)
				) * (flipRight ? -1 : 1);

			const isAtkSc = (sc: string) => sc === 'M1_0' || sc === 'M1_1' || sc === 'M1_8';
			const isGroundedL = range === 1 && (groundedFlyL || isAtkSc(arena.leftScript));
			const isGroundedR = range === 1 && (groundedFlyR || isAtkSc(arena.rightScript));

			const leftAlpha = arena.phase === 'koFade' ? arena.leftAlphaFade : arena.koSide === 'left' || (!isPlaying && leftStats.hp <= 0) ? 0 : 1;
			const rightAlpha = arena.phase === 'koFade' ? arena.rightAlphaFade : arena.koSide === 'right' || (!isPlaying && rightStats.hp <= 0) ? 0 : 1;

			// Realistic PS1 dark ground shadows scaled to each sprite's stance footprint (fades out cleanly on KO)
			const drawGroundShadow = (
				sx: number,
				shadowOffsetX: number,
				radiusX: number,
				flip: boolean,
				isFloating: boolean,
				alpha: number
			) => {
				if (alpha <= 0.01) return;
				const cx = sx + (flip ? -shadowOffsetX : shadowOffsetX);
				const rx = isFloating ? Math.max(12, Math.round(radiusX * 0.78)) : radiusX;
				const ry = isFloating ? 4 : Math.max(4, Math.min(7, Math.round(rx * 0.24)));
				ctx.save();
				ctx.fillStyle = `rgba(10, 8, 6, ${(0.22 * alpha).toFixed(3)})`;
				ctx.beginPath();
				ctx.ellipse(cx, GROUND_Y + 1, rx + 2, ry + 1, 0, 0, Math.PI * 2);
				ctx.fill();
				ctx.fillStyle = `rgba(10, 8, 6, ${(0.46 * alpha).toFixed(3)})`;
				ctx.beginPath();
				ctx.ellipse(cx, GROUND_Y + 1, rx, ry, 0, 0, Math.PI * 2);
				ctx.fill();
				ctx.restore();
			};
			drawGroundShadow(
				leftScreenX + motDxL,
				isGroundedL ? fpL.attackShadowOffsetX : fpL.shadowOffsetX,
				isGroundedL ? fpL.attackShadowRadiusX : fpL.shadowRadiusX,
				flipLeft,
				isGroundedL ? false : fpL.isFloating,
				leftAlpha
			);
			drawGroundShadow(
				rightScreenX + motDxR,
				isGroundedR ? fpR.attackShadowOffsetX : fpR.shadowOffsetX,
				isGroundedR ? fpR.attackShadowRadiusX : fpR.shadowRadiusX,
				flipRight,
				isGroundedR ? false : fpR.isFloating,
				rightAlpha
			);

			const glowPhase = Math.floor((now / 95) % 8);
			const leftGlow = palettes?.glowWeaponIds?.includes(leftWpnId) ? glowPhase : 0;
			const rightGlow = palettes?.glowWeaponIds?.includes(rightWpnId) ? glowPhase : 0;

			// Use M1_0 planted-claw footOffsetY when grounded or attacking at Range 1; Range 2 fliers stay airborne
			const blendFootY = (side: DuelSide, fp: SpriteFootprint, sc: string) => {
				const grounded = side === 'left' ? groundedFlyL : groundedFlyR;
				const sideFly =
					side === 'left'
						? isSideFlying(leftClass, leftSpriteAssets)
						: isSideFlying(rightClass, rightSpriteAssets);
				if (range === 2 && sideFly) return fp.footOffsetY;
				if (isAtkSc(sc) || (grounded && sc === 'M0_0')) return fp.attackFootOffsetY;
				if (arena.phase === 'approach' && curStrike?.attacker === side && sideFly) {
					const t = Math.max(0, Math.min(1, (approachProgress - 0.55) / 0.45));
					return fp.footOffsetY + (fp.attackFootOffsetY - fp.footOffsetY) * t;
				}
				return fp.footOffsetY;
			};
			const leftOriginY = GROUND_Y - blendFootY('left', fpL, arena.leftScript) + arena.leftHoverDy;
			const rightOriginY = GROUND_Y - blendFootY('right', fpR, arena.rightScript) + arena.rightHoverDy;
			const p2BaseFilter = sameSpriteAndPalette ? 'hue-rotate(155deg) saturate(1.15)' : '';

			// PS1 B.BIN b_func_8012D094: skill sprite RGB ramps +4 per frame from D_80163D70 toward 0xFF
			// PS1 B.BIN b_func_8012D538: revive sprite RGB ramps +3 per frame from 0 toward 0xFF
			let activeSkillTint: [number, number, number] | null = null;
			if (arena.skillTintMs > 0) {
				const elapsedFrames = Math.floor((500 - arena.skillTintMs) / (1000 / 60));
				const delta = Math.max(0, elapsedFrames * 4);
				const [br, bg, bb] = arena.skillTintBaseRgb;
				activeSkillTint = [Math.min(255, br + delta), Math.min(255, bg + delta), Math.min(255, bb + delta)];
			}
			let reviveTintRgb: [number, number, number] | null = null;
			if (arena.phase === 'revive') {
				const f = Math.max(0, (arena.reviveElapsedMs / 1000) * 60);
				if (f < 84) {
					const v = Math.min(250, Math.round(f * 3));
					reviveTintRgb = [v, v, v];
				}
			}
			const leftTintRgb =
				arena.phase === 'revive' && arena.reviveSide === 'left'
					? reviveTintRgb
					: arena.skillTintSide === 'left'
						? activeSkillTint
						: null;
			const rightTintRgb =
				arena.phase === 'revive' && arena.reviveSide === 'right'
					? reviveTintRgb
					: arena.skillTintSide === 'right'
						? activeSkillTint
						: null;
			const idlePoseMode: 'breathe' | 'ready' | 'combatIdle' =
				arena.phase === 'idle' ? 'breathe' : arena.phase === 'ready' ? 'ready' : 'combatIdle';
			const projScale = range === 2 ? Math.abs(arena.rightWorldX - arena.leftWorldX) / 280 : 1;
			const airborneL = range === 2 && hasGroundedM1Pose(leftSpriteAssets) && isAtkSc(renderScriptL);
			const airborneR = range === 2 && hasGroundedM1Pose(rightSpriteAssets) && isAtkSc(renderScriptR);

			// PS1 b_func_80151590: 4-ghost sprite afterimages behind activating unit (Earth/Dragon Saint, Blazing Wind, Continue)
			if (arena.afterimageSide && arena.afterimageRgb && arena.afterimageHistory.length > 0) {
				const isLTrail = arena.afterimageSide === 'left';
				const tAssets = isLTrail ? leftSpriteAssets : rightSpriteAssets;
				const tWpnId = isLTrail ? leftWpnId : rightWpnId;
				const tGlow = isLTrail ? leftGlow : rightGlow;
				const tFlip = isLTrail ? flipLeft : flipRight;
				const tFilter = isLTrail ? '' : p2BaseFilter;
				const tFp = isLTrail ? fpL : fpR;
				const tGrounded = isLTrail ? groundedFlyL : groundedFlyR;
				const nHist = arena.afterimageHistory.length;
				for (let hi = 0; hi < nHist; hi++) {
					const snap = arena.afterimageHistory[hi];
					const gX = Math.round(snap.worldX - camCropX);
					const gSc = tGrounded && snap.script === 'M0_0' ? 'M1_0' : snap.script;
					const gTick = tGrounded && snap.script === 'M0_0' ? 0 : snap.tick;
					const gY = GROUND_Y - (isAtkSc(gSc) && !(range === 2 && hasGroundedM1Pose(tAssets)) ? tFp.attackFootOffsetY : tFp.footOffsetY) + snap.hoverDy;
					const gAlpha = 0.25 + ((hi + 1) / (nHist + 1)) * 0.45;
					drawFighterSprite(ctx, tAssets, tWpnId, tGlow, gSc, gTick, gX, gY, tFlip, tFilter, false, gAlpha, idlePoseMode, arena.afterimageRgb, false, 1);
				}
			}

			const attackerIsRight = curStrike?.attacker === 'right';
			if (attackerIsRight) {
				drawFighterSprite(ctx, leftSpriteAssets, leftWpnId, leftGlow, renderScriptL, renderTickL, leftScreenX, leftOriginY, flipLeft, '', arena.leftWhiteFlashMs > 0, leftAlpha, idlePoseMode, leftTintRgb, includeChainedL, 1, airborneL, fpL.riderSaddleDx, fpL.riderSaddleDy);
				drawFighterSprite(ctx, rightSpriteAssets, rightWpnId, rightGlow, renderScriptR, renderTickR, rightScreenX, rightOriginY, flipRight, p2BaseFilter, arena.rightWhiteFlashMs > 0, rightAlpha, idlePoseMode, rightTintRgb, includeChainedR, projScale, airborneR, fpR.riderSaddleDx, fpR.riderSaddleDy);
			} else {
				drawFighterSprite(ctx, rightSpriteAssets, rightWpnId, rightGlow, renderScriptR, renderTickR, rightScreenX, rightOriginY, flipRight, p2BaseFilter, arena.rightWhiteFlashMs > 0, rightAlpha, idlePoseMode, rightTintRgb, includeChainedR, 1, airborneR, fpR.riderSaddleDx, fpR.riderSaddleDy);
				drawFighterSprite(ctx, leftSpriteAssets, leftWpnId, leftGlow, renderScriptL, renderTickL, leftScreenX, leftOriginY, flipLeft, '', arena.leftWhiteFlashMs > 0, leftAlpha, idlePoseMode, leftTintRgb, includeChainedL, projScale, airborneL, fpL.riderSaddleDx, fpL.riderSaddleDy);
			}

			// PS1 B.BIN b_func_8011FFA8: Big Shield (#6) 3 concentric horizontal-halved elliptical rings in D_800CC3DC crimson/gold
			if (arena.shieldOverlayMs > 0) {
				const f = Math.max(0, Math.min(31, Math.floor(((517 - arena.shieldOverlayMs) / 517) * 31)));
				const shSide = arena.shieldOverlaySide;
				const shX = shSide === 'left' ? leftScreenX : rightScreenX;
				const shY = GROUND_Y - 28;
				ctx.save();
				ctx.globalCompositeOperation = 'lighter';
				ctx.translate(shX, shY);
				ctx.scale(0.5, 1);
				const drawRing = (rIn: number, rOut: number, alpha: number, color: string) => {
					const rMid = (rIn + rOut) * 0.5;
					ctx.globalAlpha = Math.max(0, Math.min(1, alpha));
					ctx.strokeStyle = color;
					ctx.lineWidth = Math.max(1.5, rOut - rIn);
					ctx.beginPath();
					ctx.arc(0, 0, rMid, 0, Math.PI * 2);
					ctx.stroke();
				};
				const outerAlpha = (f < 25 ? 0.55 : 0.55 * (1 - (f - 25) / 6));
				drawRing(6, 21, outerAlpha, '#d43828');
				const r1 = 1 + (f % 17);
				drawRing(r1, r1 + 4, 0.72 * (1 - (f % 17) / 17), '#e85d35');
				const r2 = 1 + (Math.floor(f / 2) % 19);
				drawRing(r2, r2 + 2, 0.65 * (1 - (Math.floor(f / 2) % 19) / 19), '#f59e0b');
				ctx.restore();
			}

			// PS1 B.BIN b_func_8011EA4C + b_func_8012D538: *Dullahan 5 collapsing 3D cyan-teal D_800CC424 rings + screen brighten
			if (arena.phase === 'revive') {
				const f = Math.max(0, Math.min(90, (arena.reviveElapsedMs / 1000) * 60));
				const rxScr = arena.reviveSide === 'left' ? leftScreenX : rightScreenX;
				const ryScr = GROUND_Y - 28;
				const baseAng = f * 128;
				const scale = Math.PI * 2 / 4096;
				const ringFade = f <= 75 ? Math.min(1, f / 12) : Math.max(0, 1 - (f - 75) / 15);
				ctx.save();
				ctx.globalCompositeOperation = 'lighter';
				for (let i = 0; i < 5; i++) {
					const rIn = Math.max(4, (90 - f) * (0.68 + i * 0.08));
					const rOut = rIn + 10;
					const ax = (baseAng + i * 256) * scale;
					const ay = (baseAng + i * 512) * scale;
					const az = (baseAng + i * 1024) * scale;
					const cosX = Math.max(0.22, Math.abs(Math.cos(ax)));
					const cosY = Math.max(0.22, Math.abs(Math.cos(ay)));
					ctx.save();
					ctx.translate(rxScr, ryScr);
					ctx.rotate(az);
					ctx.scale(cosX, cosY);
					ctx.globalAlpha = 0.42 * ringFade;
					ctx.strokeStyle = '#68d0d0';
					ctx.lineWidth = rOut - rIn;
					ctx.beginPath();
					ctx.arc(0, 0, (rIn + rOut) * 0.5, 0, Math.PI * 2);
					ctx.stroke();
					ctx.restore();
				}
				ctx.restore();
				const whiteAlpha = f <= 78 ? Math.min(0.38, (f / 78) * 0.38) : Math.max(0, 0.38 * (1 - (f - 78) / 12));
				if (whiteAlpha > 0.01) {
					ctx.save();
					ctx.fillStyle = `rgba(224, 248, 255, ${whiteAlpha.toFixed(3)})`;
					ctx.fillRect(0, 0, ctx.canvas.width, ctx.canvas.height);
					ctx.restore();
				}
			}

			// Authentic PS1 M0_7 Track 0 projectile sprite (spear throw, bow arrow, hand axe, fireball) & M0_7 target impact spell effects
			if (curStrike && (arena.projState === 'flying' || arena.projState === 'missPass' || arena.projState === 'impact')) {
				const atkIsL = curStrike.attacker === 'left';
				const atkA = atkIsL ? leftSpriteAssets : rightSpriteAssets;
				const atkWId = atkIsL ? leftWpnId : rightWpnId;
				const atkG = atkIsL ? leftGlow : rightGlow;
				const atkF = atkIsL ? flipLeft : flipRight;
				const atkFilt = atkIsL ? '' : p2BaseFilter;
				if (atkA?.img && atkA.json) {
					const atkSrc = getRecoloredSpriteSource(atkA.img, atkA.meta.id, atkA.upalId, palettes, atkWId, atkG);
					if ((arena.projState === 'flying' || arena.projState === 'missPass') && arena.projMeta?.hasTr0) {
						const projTick = Math.floor(arena.projElapsedMs / tickIntervalMs);
						drawPs1ProjectileTrack0(
							ctx,
							atkSrc,
							atkA.json,
							projTick,
							arena.projX - camCropX,
							arena.projY,
							{ flipX: atkF, filter: atkFilt, flightAngleRad: arena.projAngleRad }
						);
					} else if (arena.projState === 'impact' && arena.projMeta?.hasImpactAnim) {
						const defScrX = curStrike.defender === 'left' ? leftScreenX : rightScreenX;
						const defOrigY = curStrike.defender === 'left' ? leftOriginY : rightOriginY;
						drawPs1ProjectileImpact(
							ctx,
							atkSrc,
							atkA.json,
							arena.projImpactTick,
							defScrX,
							defOrigY,
							{ flipX: atkF, filter: atkFilt }
						);
					}
				}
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

<svelte:window
	onclick={(e) => {
		const target = e.target as HTMLElement | null;
		if (openPicker && !target?.closest('[data-duel-picker]')) {
			openPicker = null;
			pickerQuery = '';
		}
		if (openInfoTip && !target?.closest('[data-duel-infotip]')) {
			openInfoTip = null;
		}
	}}
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			openPicker = null;
			pickerQuery = '';
			openInfoTip = null;
		}
	}}
/>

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

		<!-- Replay Code Export / Import & Cookie-Saved History Battles -->
		<div class="mt-3 space-y-2.5 border-t border-[#b8a567]/60 pt-3">
			<div class="flex flex-wrap items-center justify-between gap-2">
				<div class="flex flex-wrap items-center gap-2">
					<button
						type="button"
						onclick={copyReplayCode}
						class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1 text-xs font-semibold text-[#4a3418] transition-colors hover:bg-[#e4d8b4]"
					>
						{#if copyFeedback}
							<Check class="size-3.5 text-emerald-700" />
							<span>{loc({ en: 'Copied!', ja: 'コピー完了', vi: 'Đã sao chép!' })}</span>
						{:else}
							<Copy class="size-3.5 text-[#8f661d]" />
							<span>{loc({ en: 'Copy Replay Code', ja: 'リプレイコピー', vi: 'Sao chép mã Replay' })}</span>
						{/if}
					</button>

					<button
						type="button"
						onclick={saveCurrentToHistory}
						disabled={!lastResult}
						class="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1 text-xs font-semibold text-[#4a3418] transition-colors hover:bg-[#e4d8b4] disabled:cursor-not-allowed disabled:opacity-50"
					>
						<History class="size-3.5 text-[#8f661d]" />
						<span>{loc({ en: 'Save Battle', ja: '履歴に保存', vi: 'Lưu trận đấu' })}</span>
					</button>

					{#if lastReplayCode}
						<code class="max-w-[14rem] truncate rounded border border-[#b8a567]/60 bg-[#eee4c4]/70 px-2 py-0.5 font-mono text-[10px] text-[#523e24]" title={lastReplayCode}>
							{lastReplayCode}
						</code>
					{/if}
				</div>

				<form
					class="flex flex-wrap items-center gap-1.5"
					onsubmit={(e) => {
						e.preventDefault();
						importReplayCode();
					}}
				>
					<input
						type="text"
						bind:value={importCodeInput}
						placeholder={loc({
							en: 'Paste TRS2-... / TRS1-... replay code',
							ja: 'TRS2-... / TRS1-... コードを貼り付け',
							vi: 'Dán mã replay TRS2-... / TRS1-...'
						})}
						class="w-48 rounded-lg border border-[#b8a567] bg-[#fdfaf0] px-2.5 py-1 font-mono text-xs text-[#2b1e10] placeholder:text-[#8c7853]"
					/>
					<button
						type="submit"
						class="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-[#8f661d] bg-[#c89a3c] px-2.5 py-1 text-xs font-bold text-white shadow-sm transition-colors hover:bg-[#b5862c]"
					>
						<Upload class="size-3.5" />
						<span>{loc({ en: 'Import & Watch', ja: '読込・再生', vi: 'Nhập & Xem' })}</span>
					</button>
				</form>
			</div>

			{#if importError}
				<div class="text-xs font-semibold text-rose-700">{importError}</div>
			{/if}

			{#if savedHistory.length > 0}
				<div class="flex flex-wrap items-center gap-1.5">
					<span class="inline-flex items-center gap-1 text-[11px] font-bold text-[#6e440c]">
						<History class="size-3 text-[#8f661d]" />
						<span>{loc({ en: 'Saved History:', ja: '保存履歴:', vi: 'Lịch sử đã lưu:' })}</span>
					</span>
					{#each savedHistory as item (item.id)}
						<div class="inline-flex items-center overflow-hidden rounded-lg border border-[#b8a567] bg-[#eee4c4] text-xs text-[#4a3418]">
							<button
								type="button"
								onclick={() => playHistoryEntry(item)}
								class="cursor-pointer px-2 py-1 text-[11px] font-semibold hover:bg-[#e4d8b4]"
								title={item.code}
							>
								{item.label}
							</button>
							<button
								type="button"
								onclick={() => removeHistoryEntry(item.id)}
								class="cursor-pointer border-l border-[#b8a567]/70 px-1.5 py-1 text-[#7c5821] hover:bg-rose-100 hover:text-rose-700"
								title={loc({ en: 'Remove', ja: '削除', vi: 'Xóa' })}
								aria-label="Remove saved battle"
							>
								<Trash2 class="size-3" />
							</button>
						</div>
					{/each}
				</div>
			{/if}
		</div>
	</section>

	<!-- Live Canvas Battle Arena & PS1 HUD -->
	<section class="overflow-hidden rounded-2xl border-2 border-[#b8a567] bg-[#f6efd9] shadow-md">
		<!-- Top Action Controls -->
		<div class="flex flex-wrap items-center justify-between gap-2 border-b border-[#b8a567]/70 bg-[#eee4c4] px-4 py-2.5">
			<div class="flex flex-wrap items-center gap-2">
				<button
					type="button"
					onclick={() => launchDuel('ko')}
					disabled={isPlaying || !canAnyoneAttack}
					class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-rose-800/60 bg-rose-800 px-3.5 py-1.5 text-xs font-bold text-white shadow-sm transition-colors hover:bg-rose-900 disabled:cursor-not-allowed disabled:opacity-55"
				>
					<Swords class="size-3.5" />
					<span>{loc({ en: 'Fight', ja: '戦闘開始', vi: 'Bắt đầu đấu' })}</span>
				</button>

				<label class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-semibold transition-colors {forceCrit
					? 'border-amber-700 bg-amber-100 text-amber-950'
					: 'border-[#b8a567] bg-[#f6efd9] text-[#6e440c] hover:bg-[#e4d8b4]'}">
					<input type="checkbox" bind:checked={forceCrit} disabled={isPlaying} class="accent-[#b45309]" />
					<Flame class="size-3.5 text-amber-700" />
					<span>{loc({ en: 'Force Crit', ja: '必殺強制', vi: 'Ép Chí mạng' })}</span>
				</label>

				<label class="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border px-2.5 py-1.5 text-xs font-semibold transition-colors {forceSkill
					? 'border-sky-700 bg-sky-100 text-sky-950'
					: 'border-[#b8a567] bg-[#f6efd9] text-[#6e440c] hover:bg-[#e4d8b4]'}">
					<input type="checkbox" bind:checked={forceSkill} disabled={isPlaying} class="accent-[#0369a1]" />
					<Sparkles class="size-3.5 text-sky-700" />
					<span>{loc({ en: 'Force Skill', ja: 'スキル強制', vi: 'Ép Kỹ năng' })}</span>
				</label>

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
						onchange={() => {
							previewFocusSide = firstAttacker;
							if (arena.phase === 'settled') stopPlaybackResetArena(false);
						}}
						class="min-w-[5.5rem] cursor-pointer rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value="left">{loc(leftChar?.name ?? { en: 'Left', ja: '左', vi: 'Trái' })}</option>
						<option value="right">{loc(rightChar?.name ?? { en: 'Right', ja: '右', vi: 'Phải' })}</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Range:', ja: '射程:', vi: 'Tầm:' })}</span>
					<select
						bind:value={range}
						onchange={() => {
							if (arena.phase === 'settled') stopPlaybackResetArena(false);
						}}
						class="min-w-[3.75rem] cursor-pointer rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={1}>1</option>
						<option value={2}>2</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Speed:', ja: '速度:', vi: 'Tốc độ:' })}</span>
					<select
						bind:value={speed}
						class="min-w-[4.5rem] cursor-pointer rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={0.5}>0.5×</option>
						<option value={1}>1×</option>
						<option value={1.5}>1.5×</option>
						<option value={2}>2×</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>FPS:</span>
					<select
						bind:value={targetFps}
						class="min-w-[4.75rem] cursor-pointer rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={60}>60 FPS</option>
						<option value={30}>30 FPS</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Stage:', ja: '舞台:', vi: 'Sân:' })}</span>
					<select
						value={selectedBg}
						onchange={(e) => applyStageBg(e.currentTarget.value)}
						class="min-w-[9.5rem] max-w-[14rem] cursor-pointer truncate rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
					>
						{#each cleanBgs as bg (bg)}
							{@const meta = getBgMeta(bg)}
							<option value={bg}>{loc(meta.name)} ({bg})</option>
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
						class="min-w-[5.5rem] cursor-pointer rounded-lg border border-[#b8a567] bg-[#f6efd9] py-1 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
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
			</div>
		</div>

		<!-- Top PS1 Name / Class / Weapon Plates -->
		<div class="grid grid-cols-1 gap-px border-y border-[#c89a3c]/80 bg-[#c89a3c]/50 sm:grid-cols-2">
				{#each [
					{
						side: 'left' as DuelSide,
						ch: leftChar,
						cls: leftClass,
						wpn: leftWeapon,
						terrain: leftTerrain,
						forecast: leftForecast,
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
						forecast: rightForecast,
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
								<div class="flex flex-wrap items-center gap-1.5 truncate text-[11px] text-[#e2d4b7]">
									<span>{topHud.cls ? loc(topHud.cls.name) : '—'}</span>
									{#if topHud.terrain}
										<span class="inline-flex items-center gap-1 text-[10px] text-[#e8d299]">
											·
											<span
												class="inline-block shrink-0 rounded-sm"
												style={skillIconStyle(terrainIconIndex(topHud.terrain.id, topHud.terrain.id === 26), 0.9)}
											></span>
											<span>
												{topHud.terrain.id === 26
													? loc({ en: 'Arena', ja: '闘技場', vi: 'Đấu trường' })
													: loc(topHud.terrain.name)} (+{topHud.terrain.avoid}% / +{topHud.terrain.def})
											</span>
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
								<div class="flex items-center justify-end gap-1.5 font-mono text-[10px] text-[#d6c294]">
									{#if !topHud.forecast.canAttack}
										<span class="rounded bg-rose-900/90 px-1 py-0.2 font-sans text-[9px] font-bold text-rose-200">
											{loc({ en: 'Out of Range', ja: '射程外', vi: 'Ngoài tầm' })}
										</span>
									{/if}
									<span>
										Rng {topHud.wpn.minRange}–{topHud.wpn.maxRange}
										{#if topHud.sprite}
											<span> · {topHud.sprite.id}</span>
										{/if}
									</span>
								</div>
							</div>
						{/if}
					</div>
				{/each}
			</div>

			<!-- 280x175 Zoomed 16:10 Panoramic PS1 Battle Viewport -->
			<div class="relative bg-[#161009]">
				<canvas
					bind:this={canvasEl}
					width={280}
					height={175}
					class="block aspect-[16/10] w-full"
					style="image-rendering: pixelated;"
				></canvas>

					{#if activeBanner}
						<div class="pointer-events-none absolute top-3 left-1/2 -translate-x-1/2 rounded-md border-2 border-[#c89a3c] bg-[#1a1207]/90 px-4 py-1 text-xs font-extrabold tracking-widest shadow-lg" style="color: {activeBanner.color};">
							{activeBanner.text}
						</div>
					{/if}
				</div>

			<!-- Bottom PS1 Live Message Ticker + Segmented Dual-Row HP Gauge & Combat Readout -->
			<div class="border-t-2 border-[#c89a3c]/90 bg-[#1a130b] px-3.5 py-1.5 text-xs">
				<div class="flex flex-wrap items-center justify-between gap-2">
					<div class="flex min-w-0 items-center gap-2 font-mono text-[11px] font-bold text-[#fef3c7]">
						<span class="rounded border border-[#c89a3c]/60 bg-[#2d1f0e] px-1.5 py-0.5 text-[10px] tracking-wider text-[#f6d365]">
							{isPlaying && arena.phase !== 'postHold' ? 'LIVE' : duelFinished && lastResult?.winner ? 'END' : 'READY'}
						</span>
						<span class="truncate">
							{liveMessage
								? loc(liveMessage)
								: loc({
										en: 'Select fighters & weapons, then press Fight to begin.',
										ja: 'ユニットと武器を選択し、戦闘ボタンで開始します。',
										vi: 'Chọn nhân vật & vũ khí rồi nhấn Đấu để bắt đầu.'
									})}
						</span>
					</div>
					<div class="flex items-center gap-2 font-mono text-[10px] text-[#d6be86]">
						<span>
							{loc({ en: 'Range', ja: '射程', vi: 'Tầm' })} {range}
						</span>
						<span>·</span>
						<span>{targetFps} FPS</span>
						<span>·</span>
						<span class="inline-flex items-center gap-1 rounded border border-[#c89a3c]/50 bg-[#2d1f0e]/80 px-1.5 py-0.5 text-[#fef3c7]">
							<span
								class="inline-block shrink-0"
								style={skillIconStyle(terrainIconIndex(stageMeta.terrainId, Boolean(stageMeta.isArena)), 1)}
							></span>
							<span>{loc(stageMeta.name)}</span>
							{#if stageTerrain}
								<span class="text-[#d6be86]">
									({loc(stageTerrainLabel)} +{stageTerrain.avoid}% / +{stageTerrain.def})
								</span>
							{/if}
						</span>
					</div>
				</div>
			</div>

			<div class="grid grid-cols-1 gap-px border-t border-[#c89a3c]/70 bg-[#c89a3c]/50 md:grid-cols-2">
				{#each [
					{
						side: 'left' as DuelSide,
						stats: leftStats,
						dispHp: displayLeftHp,
						forecast: leftForecast,
						wpn: leftWeapon,
						panelBg: 'from-[#172842] to-[#101b2e]',
						labelColor: 'text-sky-200',
						activeRing: 'ring-1 ring-inset ring-amber-300/80'
					},
					{
						side: 'right' as DuelSide,
						stats: rightStats,
						dispHp: displayRightHp,
						forecast: rightForecast,
						wpn: rightWeapon,
						panelBg: 'from-[#421720] to-[#290f15]',
						labelColor: 'text-rose-200',
						activeRing: 'ring-1 ring-inset ring-amber-300/80'
					}
				] as btmHud (btmHud.side)}
					{@const maxPips = Math.max(1, btmHud.stats.maxHp)}
					{@const curPips = Math.max(0, Math.min(maxPips, Math.round(btmHud.dispHp)))}
					{@const isTurnActive = isPlaying && arena.queue[arena.queueIdx]?.attacker === btmHud.side}
					<div class="bg-gradient-to-b {btmHud.panelBg} px-3.5 py-2.5 text-[#f7eed5] {isTurnActive ? btmHud.activeRing : ''}">
						<!-- HIT / ATK / DMG / CRT / AS Strip -->
						<div class="grid grid-cols-5 gap-1 text-center">
							<div class="rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-1 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">ATK</span>
								<span class="font-mono text-xs font-extrabold text-white">{btmHud.forecast.atk}</span>
							</div>
							<div class="rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-1 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">DMG</span>
								<span class="font-mono text-xs font-extrabold text-white">
									{#if !btmHud.forecast.canAttack}
										—
									{:else}
										{btmHud.forecast.dmg}{btmHud.forecast.braveHits > 1 ? `×${btmHud.forecast.braveHits}` : ''}{#if btmHud.forecast.doubleAttack}<span class="text-[10px] text-amber-300">×2</span>{/if}
									{/if}
								</span>
							</div>
							<div class="rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-1 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">HIT</span>
								<span class="font-mono text-xs font-extrabold text-white">
									{btmHud.forecast.canAttack ? `${btmHud.forecast.hit}%` : '—'}
								</span>
							</div>
							<div class="rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-1 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">CRT</span>
								<span class="font-mono text-xs font-extrabold text-white">
									{btmHud.forecast.canAttack ? `${btmHud.forecast.crit}%` : '—'}
								</span>
							</div>
							<div class="rounded border border-[#c89a3c]/45 bg-[#120d07]/75 px-1 py-1">
								<span class="block text-[9px] font-bold tracking-wider text-[#d8be82]">AS</span>
								<span class="font-mono text-xs font-extrabold text-white">{btmHud.forecast.as}</span>
							</div>
						</div>

						<!-- PS1 TearRing Saga Single-Row Yellow-Gold HP Gauge -->
						<div class="mt-2 flex items-center gap-2.5 rounded border border-[#c89a3c]/50 bg-[#120d07]/80 px-2.5 py-1.5">
							<div class="w-20 shrink-0 font-mono text-xs font-extrabold {btmHud.labelColor}">
								HP <span class="text-sm text-white">{curPips}</span><span class="text-[#c7b384]">/{maxPips}</span>
							</div>
							<div class="flex min-w-0 flex-1 items-center gap-[1px]" aria-label="HP Gauge">
								{#each Array.from({ length: maxPips }, (_, pipIdx) => pipIdx) as pipIdx (pipIdx)}
									<span
										class="h-2.5 flex-1 max-w-[6px] rounded-[1px] {pipIdx < curPips
											? 'bg-gradient-to-b from-[#fff9a6] via-[#f7dc59] to-[#c47a12] shadow-[0_0_2px_rgba(250,204,21,0.5)]'
											: 'bg-gradient-to-b from-[#d9534f] to-[#68161a]'}"
									></span>
								{/each}
							</div>
						</div>
					</div>
				{/each}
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
			{@const selWeapon = isLeft ? leftWeapon : rightWeapon}
			{@const selTerrain = isLeft ? leftTerrain : rightTerrain}
			{@const terList = terrains.filter((tr) => tr.id !== 25)}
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
					<!-- Searchable Character Picker with In-Game Portraits (No #ID) -->
					<div class="relative text-xs" data-duel-picker>
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Character', ja: 'キャラクター', vi: 'Nhân vật' })}</span>
						<button
							type="button"
							aria-haspopup="listbox"
							aria-expanded={openPicker?.side === side && openPicker?.field === 'char'}
							onclick={() => togglePicker(side, 'char')}
							class="mt-1 flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-left text-xs font-semibold text-[#2b1e10] hover:bg-[#e7dbb6]"
						>
							<span class="flex min-w-0 items-center gap-2">
								{#if ch?.portraitPath ?? ch?.talkPortraitPath}
									<img
										src={assetUrl(ch?.portraitPath ?? ch?.talkPortraitPath ?? '')}
										alt=""
										class="size-6 shrink-0 rounded border border-[#b8a567]/80 bg-[#efe4c2] object-cover object-top"
									/>
								{/if}
								<span class="truncate">
									{ch ? loc(ch.name) : '—'}
									{#if ch && !ch.isPlayable}
										<span class="ml-1 text-[10px] font-normal text-[#7c5821]">({ch.rosterGroup ?? 'npc'})</span>
									{/if}
								</span>
							</span>
							<ChevronDown class="size-3.5 shrink-0 text-[#7c5821]" />
						</button>

						{#if openPicker?.side === side && openPicker?.field === 'char'}
							{@const filteredChars = filterCharactersByQuery(pickerQuery)}
							<div class="absolute right-0 left-0 z-40 mt-1 overflow-hidden rounded-xl border border-[#b8a567] bg-[#f6efd9] shadow-xl">
								<div class="flex items-center gap-1.5 border-b border-[#b8a567]/60 bg-[#eee4c4] px-2.5 py-1.5">
									<Search class="size-3.5 shrink-0 text-[#7c5821]" />
									<input
										type="text"
										bind:value={pickerQuery}
										placeholder={loc({ en: 'Search character...', ja: 'キャラ検索…', vi: 'Tìm nhân vật...' })}
										class="w-full bg-transparent text-xs text-[#2b1e10] outline-none placeholder:text-[#8c7853]"
									/>
								</div>
								<ul role="listbox" class="max-h-60 overflow-y-auto py-1">
									{#each filteredChars as cand (cand.id)}
										{@const pPath = cand.portraitPath ?? cand.talkPortraitPath ?? null}
										<li>
											<button
												type="button"
												role="option"
												aria-selected={cand.id === cfg.charId}
												onclick={() => {
													onSelectCharacterForSide(side, cand.id);
													openPicker = null;
													pickerQuery = '';
												}}
												class="flex w-full cursor-pointer items-center gap-2 px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-[#e4d8b4] {cand.id === cfg.charId
													? 'bg-[#e4d8b4]/90 font-bold text-[#6e440c]'
													: 'font-medium text-[#2b1e10]'}"
											>
												{#if pPath}
													<img
														src={assetUrl(pPath)}
														alt=""
														class="size-6 shrink-0 rounded border border-[#b8a567]/70 bg-[#efe4c2] object-cover object-top"
													/>
												{:else}
													<span class="size-6 shrink-0 rounded border border-[#b8a567]/60 bg-[#e4d8b4]"></span>
												{/if}
												<span class="min-w-0 flex-1 truncate">{loc(cand.name)}</span>
												{#if !cand.isPlayable}
													<span class="shrink-0 rounded bg-[#eee4c4] px-1.5 py-0.5 text-[10px] text-[#7c5821]">{cand.rosterGroup ?? 'npc'}</span>
												{/if}
											</button>
										</li>
									{:else}
										<li class="px-3 py-2 text-center text-[11px] text-[#7c5821]">
											{loc({ en: 'No matching characters', ja: '該当なし', vi: 'Không tìm thấy nhân vật' })}
										</li>
									{/each}
								</ul>
							</div>
						{/if}
					</div>

					<!-- Class Selector (No #ID) -->
					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Class', ja: 'クラス', vi: 'Lớp nhân vật' })}</span>
						<select
							value={cfg.classId}
							onchange={(e) => onChangeClass(side, Number(e.currentTarget.value))}
							class="mt-1 h-[38px] w-full truncate rounded-xl border border-[#b8a567] bg-[#eee4c4] py-1.5 pr-8 pl-2.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each sideClasses as cl (cl.id)}
								<option value={cl.id}>{loc(cl.name)}</option>
							{/each}
						</select>
					</label>

					<!-- Weapon Picker with In-Game Weapon Icons -->
					<div class="relative text-xs" data-duel-picker>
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
						<button
							type="button"
							aria-haspopup="listbox"
							aria-expanded={openPicker?.side === side && openPicker?.field === 'weapon'}
							onclick={() => togglePicker(side, 'weapon')}
							class="mt-1 flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-left text-xs font-semibold text-[#2b1e10] hover:bg-[#e7dbb6]"
						>
							<span class="flex min-w-0 items-center gap-2">
								{#if selWeapon}
									<span class="shrink-0" style={spriteIconStyle(itemIconIndex(selWeapon), 1.15)}></span>
									<span class="truncate">
										{loc(selWeapon.name)}
										<span class="font-normal text-[#6e5530]">(Mt {selWeapon.atk}, Hit {selWeapon.hit}, Crt {selWeapon.crit})</span>
									</span>
								{:else}
									<span class="text-[#7c5821]">{loc({ en: 'None (Staves cannot attack)', ja: 'なし（杖は攻撃不可）', vi: 'Không có (Gậy không thể tấn công)' })}</span>
								{/if}
							</span>
							<ChevronDown class="size-3.5 shrink-0 text-[#7c5821]" />
						</button>

						{#if openPicker?.side === side && openPicker?.field === 'weapon'}
							{@const filteredWpns = filterWeaponsByQuery(sideWeapons, pickerQuery)}
							<div class="absolute right-0 left-0 z-40 mt-1 overflow-hidden rounded-xl border border-[#b8a567] bg-[#f6efd9] shadow-xl">
								{#if sideWeapons.length > 8}
									<div class="flex items-center gap-1.5 border-b border-[#b8a567]/60 bg-[#eee4c4] px-2.5 py-1.5">
										<Search class="size-3.5 shrink-0 text-[#7c5821]" />
										<input
											type="text"
											bind:value={pickerQuery}
											placeholder={loc({ en: 'Search weapon...', ja: '武器検索…', vi: 'Tìm vũ khí...' })}
											class="w-full bg-transparent text-xs text-[#2b1e10] outline-none placeholder:text-[#8c7853]"
										/>
									</div>
								{/if}
								<ul role="listbox" class="max-h-60 overflow-y-auto py-1">
									{#each filteredWpns as wpn (wpn.id)}
										<li>
											<button
												type="button"
												role="option"
												aria-selected={wpn.id === cfg.weaponId}
												onclick={() => {
													onChangeWeapon(side, wpn.id);
													openPicker = null;
													pickerQuery = '';
												}}
												class="flex w-full cursor-pointer items-center gap-2 px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-[#e4d8b4] {wpn.id === cfg.weaponId
													? 'bg-[#e4d8b4]/90 font-bold text-[#6e440c]'
													: 'font-medium text-[#2b1e10]'}"
											>
												<span class="shrink-0" style={spriteIconStyle(itemIconIndex(wpn), 1.15)}></span>
												<span class="min-w-0 flex-1 truncate">{loc(wpn.name)}</span>
												<span class="shrink-0 font-mono text-[10px] text-[#6e5530]">
													Mt {wpn.atk} · Hit {wpn.hit} · Crt {wpn.crit}
												</span>
											</button>
										</li>
									{:else}
										<li class="px-3 py-2 text-center text-[11px] text-[#7c5821]">
											{loc({ en: 'No matching weapons (Staves cannot attack — enable "Show all weapons" to override)', ja: '該当なし（杖は攻撃不可・「全武器を表示」で変更可）', vi: 'Không có vũ khí phù hợp (Gậy không thể tấn công — bật "Hiện tất cả vũ khí")' })}
										</li>
									{/each}
								</ul>
							</div>
						{/if}
					</div>

					<!-- Terrain Picker with In-Game Terrain Icons -->
					<div class="relative text-xs" data-duel-picker>
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Terrain', ja: '地形', vi: 'Địa hình' })}</span>
						<button
							type="button"
							aria-haspopup="listbox"
							aria-expanded={openPicker?.side === side && openPicker?.field === 'terrain'}
							onclick={() => togglePicker(side, 'terrain')}
							class="mt-1 flex w-full cursor-pointer items-center justify-between gap-2 rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-left text-xs font-semibold text-[#2b1e10] hover:bg-[#e7dbb6]"
						>
							<span class="flex min-w-0 items-center gap-2">
								{#if selTerrain}
									<span
										class="inline-block shrink-0 rounded-sm"
										style={skillIconStyle(terrainIconIndex(selTerrain.id, selTerrain.id === 26), 1.0)}
									></span>
									<span class="truncate">
										{selTerrain.id === 26
											? loc({ en: 'Arena', ja: '闘技場', vi: 'Đấu trường' })
											: loc(selTerrain.name)}
										<span class="font-normal text-[#6e5530]">(+{selTerrain.avoid}% Avo, +{selTerrain.def} Def)</span>
									</span>
								{:else}
									<span>—</span>
								{/if}
							</span>
							<ChevronDown class="size-3.5 shrink-0 text-[#7c5821]" />
						</button>

						{#if openPicker?.side === side && openPicker?.field === 'terrain'}
							<div class="absolute right-0 left-0 z-40 mt-1 overflow-hidden rounded-xl border border-[#b8a567] bg-[#f6efd9] shadow-xl">
								<ul role="listbox" class="max-h-60 overflow-y-auto py-1">
									{#each terList as ter (ter.id)}
										<li>
											<button
												type="button"
												role="option"
												aria-selected={ter.id === cfg.terrainId}
												onclick={() => {
													previewFocusSide = side;
													if (arena.phase === 'settled') stopPlaybackResetArena(false);
													if (isLeft) leftConfig = { ...leftConfig, terrainId: ter.id };
													else rightConfig = { ...rightConfig, terrainId: ter.id };
													openPicker = null;
													pickerQuery = '';
												}}
												class="flex w-full cursor-pointer items-center gap-2 px-2.5 py-1.5 text-left text-xs transition-colors hover:bg-[#e4d8b4] {ter.id === cfg.terrainId
													? 'bg-[#e4d8b4]/90 font-bold text-[#6e440c]'
													: 'font-medium text-[#2b1e10]'}"
											>
												<span
													class="inline-block shrink-0 rounded-sm"
													style={skillIconStyle(terrainIconIndex(ter.id, ter.id === 26), 1.0)}
												></span>
												<span class="min-w-0 flex-1 truncate">
													{ter.id === 26
														? loc({ en: 'Arena', ja: '闘技場', vi: 'Đấu trường' })
														: loc(ter.name)}
												</span>
												<span class="shrink-0 font-mono text-[10px] text-[#6e5530]">
													+{ter.avoid}% Avo · +{ter.def} Def
												</span>
											</button>
										</li>
									{/each}
								</ul>
							</div>
						{/if}
					</div>
				</div>

				<!-- Level / Kills / Support / Sprite row -->
				<div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-[84px_92px_98px_minmax(0,1fr)]">
					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">Level (1–40)</span>
						<input
							type="number"
							min="1"
							max="40"
							value={cfg.level}
							oninput={(e) => {
								const lv = Math.max(1, Math.min(40, Number(e.currentTarget.value) || 1));
								if (arena.phase === 'settled') stopPlaybackResetArena(false);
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

					<div class="relative text-xs">
						<div class="flex items-center gap-1" data-duel-infotip>
							<span class="font-semibold text-[#523e24]">{loc({ en: 'Kills (★)', ja: '撃破数(★)', vi: 'Kill (★)' })}</span>
							<button
								type="button"
								onclick={() => toggleInfoTip(`${side}-kills`)}
								class="inline-flex cursor-pointer items-center text-[#8f661d] hover:text-[#6e440c]"
								aria-label="Kills info"
							>
								<Info class="size-3.5" />
							</button>
							{#if openInfoTip === `${side}-kills`}
								<div class="absolute top-6 left-0 z-40 w-60 rounded-xl border border-[#b8a567] bg-[#f6efd9] p-2.5 text-[11px] leading-snug text-[#2b1e10] shadow-lg">
									{loc({
										en: 'Weapon kill-stars grant +1% CRT per kill above 50★ (capped at +50% CRT at 100★). Nullified if defender has Awareness.',
										ja: '撃破数50★超で1★につき必殺+1%（100★で最大+50%）。見切り持ちには無効。',
										vi: 'Sao tiêu diệt từ 51★ trở lên tăng +1% CRT mỗi sao (tối đa +50% CRT ở 100★). Bị vô hiệu nếu đối thủ có Awareness.'
									})}
								</div>
							{/if}
						</div>
						<input
							type="number"
							min="0"
							max="100"
							value={cfg.kills}
							oninput={(e) => {
								const k = Math.max(0, Math.min(100, Number(e.currentTarget.value) || 0));
								if (arena.phase === 'settled') stopPlaybackResetArena(false);
								if (isLeft) leftConfig = { ...leftConfig, kills: k };
								else rightConfig = { ...rightConfig, kills: k };
							}}
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 font-mono text-xs text-[#2b1e10]"
						/>
					</div>

					<div class="relative text-xs">
						<div class="flex items-center gap-1" data-duel-infotip>
							<span class="font-semibold text-[#523e24]">{loc({ en: 'Support %', ja: '支援 %', vi: 'Hỗ trợ %' })}</span>
							<button
								type="button"
								onclick={() => toggleInfoTip(`${side}-support`)}
								class="inline-flex cursor-pointer items-center text-[#8f661d] hover:text-[#6e440c]"
								aria-label="Support bonus info"
							>
								<Info class="size-3.5" />
							</button>
							{#if openInfoTip === `${side}-support`}
								<div class="absolute top-6 left-0 z-40 w-60 rounded-xl border border-[#b8a567] bg-[#f6efd9] p-2.5 text-[11px] leading-snug text-[#2b1e10] shadow-lg">
									{loc({
										en: 'Adjacent support partners within 3 tiles add +3% to +15% each (up to +30%) to Hit, Avoid, Crit, and Crit Avoid.',
										ja: '周囲3マス以内の支援相手から命中・回避・必殺・必殺回避に各+3%〜+15%（最大+30%）加算。',
										vi: 'Đồng đội hỗ trợ trong phạm vi 3 ô tăng +3% đến +15% mỗi người (tối đa +30%) vào Hit, Avoid, Crit và Crit Avoid.'
									})}
								</div>
							{/if}
						</div>
						<input
							type="number"
							min="0"
							max="30"
							value={cfg.supportBonus}
							oninput={(e) => {
								const s = Math.max(0, Math.min(30, Number(e.currentTarget.value) || 0));
								if (arena.phase === 'settled') stopPlaybackResetArena(false);
								if (isLeft) leftConfig = { ...leftConfig, supportBonus: s };
								else rightConfig = { ...rightConfig, supportBonus: s };
							}}
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-2 py-1 font-mono text-xs text-[#2b1e10]"
						/>
					</div>

					<label class="block text-xs">
						<span class="font-semibold text-[#523e24]">{loc({ en: 'Battle Sprite', ja: '戦闘アニメ', vi: 'Sprite trận' })}</span>
						<select
							value={cfg.spriteOverride}
							onchange={(e) => {
								const ov = e.currentTarget.value;
								if (arena.phase === 'settled') stopPlaybackResetArena(false);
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
					<div class="relative flex flex-wrap items-center gap-1.5" data-duel-infotip>
						<label class="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-[#523e24]">
							<input
								type="checkbox"
								checked={cfg.charisma}
								onchange={(e) => {
									const v = e.currentTarget.checked;
									if (arena.phase === 'settled') stopPlaybackResetArena(false);
									if (isLeft) leftConfig = { ...leftConfig, charisma: v };
									else rightConfig = { ...rightConfig, charisma: v };
								}}
								class="accent-[#8f661d]"
							/>
							<span>Charisma (+5%)</span>
						</label>
						<button
							type="button"
							onclick={() => toggleInfoTip(`${side}-charisma`)}
							class="inline-flex cursor-pointer items-center text-[#8f661d] hover:text-[#6e440c]"
							aria-label="Charisma bonus info"
						>
							<Info class="size-3.5" />
						</button>
						{#if openInfoTip === `${side}-charisma`}
							<div class="absolute bottom-6 left-0 z-40 w-60 rounded-xl border border-[#b8a567] bg-[#f6efd9] p-2.5 text-[11px] leading-snug text-[#2b1e10] shadow-lg">
								{loc({
									en: 'Charisma aura (skill / nearby leader within 3 tiles) grants +5% Hit, Avoid, Crit, and Crit Avoid.',
									ja: 'カリスマ（周囲3マスの味方に命中・回避・必殺・必殺回避+5%）を適用します。',
									vi: 'Hào quang Charisma (kỹ năng / đồng minh trong 3 ô) cộng +5% vào Hit, Avoid, Crit và Crit Avoid.'
								})}
							</div>
						{/if}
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
			{#if duelFinished && lastResult?.winner}
				{@const winnerChar = lastResult.winner === 'left' ? leftChar : rightChar}
				<span class="rounded-full border border-[#8f661d] bg-[#c89a3c] px-2.5 py-0.5 text-xs font-bold text-white">
					{loc({ en: 'Winner:', ja: '勝者:', vi: 'Người thắng:' })} {winnerChar ? loc(winnerChar.name) : lastResult.winner}
				</span>
			{/if}
		</div>

		{#if battleLog.length === 0}
			<p class="text-xs text-[#523e24]">
				{loc({
					en: 'Press "Fight" above to watch the animated battle exchange until KO.',
					ja: '上の「戦闘開始」を押すと、決着まで実機スプライトによる戦闘アニメが再生されます。',
					vi: 'Nhấn "Bắt đầu đấu" ở trên để xem hoạt ảnh giao tranh tới khi hạ gục.'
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
