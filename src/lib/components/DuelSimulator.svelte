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
		Zap
	} from 'lucide-svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SkillBadge from '$lib/components/SkillBadge.svelte';
	import { loc } from '$lib/stores/i18n.svelte';
	import { assetUrl } from '$lib/utils/assets';
	import { itemIconIndex, spriteIconStyle } from '$lib/utils/icons';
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
		calcParams?: MechanicsCalculatorParams;
		onSelectCharacter?: (ch: Character) => void;
	}

	interface TrackStep {
		flags: number;
		seqIndex: number;
		durationTicks: number;
		frameIndex: number;
		frameFlags: number;
	}

	interface AnimTrack {
		trackIndex: number;
		active: boolean;
		anchorX: number;
		anchorY: number;
		steps: TrackStep[];
	}

	interface AnimScript {
		name: string;
		action: string;
		totalDurationTicks: number;
		tracks: AnimTrack[];
	}

	interface BattleAnimJson {
		unitId: string;
		frameWidth: number;
		frameHeight: number;
		cols: number;
		rows: number;
		frameCount: number;
		scripts: Record<string, AnimScript>;
	}

	interface LoadedSpriteAssets {
		meta: BattleAnimationManifestItem;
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
		leftScript: string;
		rightScript: string;
		leftTick: number;
		rightTick: number;
		leftAccMs: number;
		rightAccMs: number;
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
	let flipLeft = $state<boolean>(true);
	let flipRight = $state<boolean>(false);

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
		leftScript: 'M0_0',
		rightScript: 'M0_0',
		leftTick: 0,
		rightTick: 0,
		leftAccMs: 0,
		rightAccMs: 0,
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
			rightConfig.spriteOverride || undefined
		)
	);

	const sameSpriteSheet = $derived(
		Boolean(
			leftSpriteMatch.item &&
				rightSpriteMatch.item &&
				leftSpriteMatch.item.id === rightSpriteMatch.item.id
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
			setter({ meta: item, json, img });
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
			setter({ meta: item, json: loadedJson, img: loadedImg });
		}
	}

	$effect(() => {
		const item = leftSpriteMatch.item;
		let cancelled = false;
		loadSpriteAssets(
			item,
			(v) => (leftSpriteAssets = v),
			() => cancelled
		);
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		const item = rightSpriteMatch.item;
		let cancelled = false;
		loadSpriteAssets(
			item,
			(v) => (rightSpriteAssets = v),
			() => cancelled
		);
		return () => {
			cancelled = true;
		};
	});

	function stopPlaybackResetArena(clearLog = false) {
		isPlaying = false;
		arena.queue = [];
		arena.queueIdx = 0;
		arena.phase = 'idle';
		arena.phaseElapsedMs = 0;
		arena.impactFired = false;
		arena.leftScript = 'M0_0';
		arena.rightScript = 'M0_0';
		arena.leftTick = 0;
		arena.rightTick = 0;
		arena.bannerText = '';
		arena.bannerAgeMs = 0;
		arena.shakeMs = 0;
		arena.flashAlpha = 0;
		arena.popups = [];
		arena.sparks = [];
		if (clearLog) {
			battleLog = [];
			lastResult = null;
		}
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

	function pickScriptName(assets: LoadedSpriteAssets | null, preferred: string[]): string {
		const scripts = assets?.json?.scripts ?? {};
		for (const k of preferred) {
			if (scripts[k]?.tracks?.some((t) => t.active && t.steps.length > 0)) {
				return k;
			}
		}
		return 'M0_0';
	}

	function scriptDurationTicks(assets: LoadedSpriteAssets | null, scriptName: string): number {
		const sc = assets?.json?.scripts?.[scriptName];
		if (!sc) return 28;
		const maxTr = Math.max(
			1,
			...(sc.tracks ?? [])
				.filter((t) => t.active)
				.map((t) => t.steps.reduce((acc, s) => acc + Math.max(1, s.durationTicks || 1), 0))
		);
		return Math.max(16, sc.totalDurationTicks || maxTr);
	}

	function beginStrikeAtIndex(idx: number) {
		if (idx >= arena.queue.length) {
			arena.phase = 'idle';
			arena.phaseElapsedMs = 0;
			arena.leftScript = 'M0_0';
			arena.rightScript = 'M0_0';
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
			}
			return;
		}

		const strike = arena.queue[idx];
		arena.queueIdx = idx;
		arena.phase = 'approach';
		arena.phaseElapsedMs = 0;
		arena.impactFired = false;

		const atkAssets = strike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
		const approachScript = pickScriptName(atkAssets, ['M2_0', 'M0_1', 'M0_0']);
		if (strike.attacker === 'left') {
			arena.leftScript = approachScript;
			arena.leftTick = 0;
			arena.rightScript = 'M0_0';
		} else {
			arena.rightScript = approachScript;
			arena.rightTick = 0;
			arena.leftScript = 'M0_0';
		}

		if (strike.skillProcName) {
			arena.bannerText = `★ ${loc(strike.skillProcName).toUpperCase()} ★`;
			arena.bannerColor = '#7dd3fc';
			arena.bannerAgeMs = 1200;
		} else if (strike.crit) {
			arena.bannerText = '★ CRITICAL! ★';
			arena.bannerColor = '#fbbf24';
			arena.bannerAgeMs = 1000;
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
			beginStrikeAtIndex(0);
		}
	}

	function replayLast() {
		if (!lastResult || lastResult.strikes.length === 0) {
			launchDuel('round');
			return;
		}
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

		arena.shakeMs = strike.crit || strike.skillProcId !== null ? 280 : 150;
		arena.flashAlpha = strike.crit ? 0.52 : strike.skillProcId !== null ? 0.42 : 0.25;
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
			arena.bannerText = '*DULLAHAN REVIVE!';
			arena.bannerColor = '#facc15';
			arena.bannerAgeMs = 1350;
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

	function resolveStepAtTick(tr: AnimTrack, tVal: number): TrackStep | null {
		if (!tr.active || !tr.steps.length) return null;
		const total = tr.steps.reduce((acc, s) => acc + Math.max(1, s.durationTicks || 1), 0);
		if (total <= 0) return null;
		let cur = tVal % total;
		for (const st of tr.steps) {
			const dur = Math.max(1, st.durationTicks || 1);
			if (cur < dur) return st;
			cur -= dur;
		}
		return tr.steps[tr.steps.length - 1] ?? null;
	}

	function drawFighterSprite(
		ctx: CanvasRenderingContext2D,
		assets: LoadedSpriteAssets | null,
		scriptName: string,
		tVal: number,
		centerX: number,
		groundY: number,
		flip: boolean,
		tintFilter: string,
		alpha: number
	) {
		if (!assets?.img || alpha <= 0.01) return;
		const fw = assets.json?.frameWidth ?? assets.meta.frameWidth;
		const fh = assets.json?.frameHeight ?? assets.meta.frameHeight;
		const cols = assets.json?.cols ?? assets.meta.cols;
		const frameCount = assets.json?.frameCount ?? assets.meta.frameCount;

		const script = assets.json?.scripts?.[scriptName] ?? assets.json?.scripts?.['M0_0'];
		const drawSingle = (frameIdx: number, ox: number, oy: number, stepFlip: boolean) => {
			if (frameIdx < 0 || frameIdx >= frameCount) return;
			const col = frameIdx % cols;
			const row = Math.floor(frameIdx / cols);
			const sx = col * fw;
			const sy = row * fh;
			// Anchor sprite feet near groundY (pivotY in TRS sprites is around 92px of 128px)
			const baseDrawY = groundY - 94 + oy;

			ctx.save();
			ctx.globalAlpha = alpha;
			if (tintFilter) ctx.filter = tintFilter;
			if (flip !== stepFlip) {
				ctx.translate(Math.round(centerX + ox), 0);
				ctx.scale(-1, 1);
				ctx.drawImage(assets.img!, sx, sy, fw, fh, -fw / 2, baseDrawY, fw, fh);
			} else {
				ctx.drawImage(assets.img!, sx, sy, fw, fh, Math.round(centerX - fw / 2 + ox), baseDrawY, fw, fh);
			}
			ctx.restore();
		};

		if (!script) {
			drawSingle(0, 0, 0, false);
			return;
		}

		const activeTracks = (script.tracks ?? []).filter((t) => t.active);
		const baseAx = activeTracks[0]?.anchorX ?? fw / 2;
		const baseAy = activeTracks[0]?.anchorY ?? fh / 2;
		for (const tr of activeTracks) {
			const st = resolveStepAtTick(tr, tVal);
			if (!st || st.flags === 0) continue;
			const ox = (tr.anchorX - baseAx) * (flip ? -1 : 1);
			const oy = tr.anchorY - baseAy;
			const stepFlip = Boolean(st.frameFlags & 4);
			drawSingle(st.frameIndex, ox, oy, stepFlip);
		}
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

			// Compute fighter screen coordinates (480x240 logical arena)
			const baseLeftX = 148;
			const baseRightX = 332;
			const groundY = 176;
			let leftX = baseLeftX;
			let rightX = baseRightX;
			let projectileProgress: number | null = null;
			let projectileFrom: DuelSide = 'left';
			let projectileMagic = false;

			const curStrike = arena.queue[arena.queueIdx] ?? null;

			if (isPlaying && curStrike) {
				arena.phaseElapsedMs += dt;
				const atkWpn = curStrike.attacker === 'left' ? leftWeapon : rightWeapon;
				const isRangedStrike = range === 2 || isMagicWeapon(atkWpn) || atkWpn?.type === 3;
				const atkAssets = curStrike.attacker === 'left' ? leftSpriteAssets : rightSpriteAssets;
				const defAssets = curStrike.defender === 'left' ? leftSpriteAssets : rightSpriteAssets;

				const approachDur = isRangedStrike ? 220 : 340;
				const strikeTicks = scriptDurationTicks(atkAssets, curStrike.scriptName);
				const strikeDur = Math.max(580, strikeTicks * tickIntervalMs);
				const returnDur = isRangedStrike ? 180 : 300;
				const meleeReach = 96; // Brings fighters nose-to-nose at strike point

				if (arena.phase === 'approach') {
					const p = Math.min(1, arena.phaseElapsedMs / approachDur);
					const dash = isRangedStrike ? p * 14 : p * meleeReach;
					if (curStrike.attacker === 'left') leftX = baseLeftX + dash;
					else rightX = baseRightX - dash;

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
					}
				} else if (arena.phase === 'strike') {
					const p = Math.min(1, arena.phaseElapsedMs / strikeDur);
					const holdOffset = isRangedStrike ? 14 : meleeReach;
					if (curStrike.attacker === 'left') leftX = baseLeftX + holdOffset;
					else rightX = baseRightX - holdOffset;

					if (isRangedStrike && p >= 0.28 && p <= 0.72) {
						projectileProgress = (p - 0.28) / 0.44;
						projectileFrom = curStrike.attacker;
						projectileMagic = isMagicWeapon(atkWpn);
					}

					// Trigger impact once at ~52% of attack animation
					if (!arena.impactFired && p >= 0.52) {
						arena.impactFired = true;
						const defX = curStrike.defender === 'left' ? leftX : rightX;
						spawnImpactEffects(curStrike, defX, groundY - 40);

						// Apply HP change to actual fighter state and defender reaction script
						leftCurrentHp =
							curStrike.attacker === 'left' ? curStrike.atkHpAfter : curStrike.defHpAfter;
						rightCurrentHp =
							curStrike.attacker === 'right' ? curStrike.atkHpAfter : curStrike.defHpAfter;

						const reactScript = curStrike.miss
							? pickScriptName(defAssets, ['M0_4', 'M0_1', 'M0_0'])
							: pickScriptName(defAssets, ['M0_1', 'M0_0']);
						if (curStrike.defender === 'left') {
							arena.leftScript = reactScript;
							arena.leftTick = 0;
						} else {
							arena.rightScript = reactScript;
							arena.rightTick = 0;
						}
					}

					if (p >= 1) {
						arena.phase = 'return';
						arena.phaseElapsedMs = 0;
						const retScript = pickScriptName(atkAssets, ['M0_1', 'M0_0']);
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
					const dash = (isRangedStrike ? 14 : meleeReach) * (1 - p);
					if (curStrike.attacker === 'left') leftX = baseLeftX + dash;
					else rightX = baseRightX - dash;

					if (p >= 1) {
						beginStrikeAtIndex(arena.queueIdx + 1);
					}
				}
			}

			// Smooth HP drain toward actual current HP
			const targetL = leftStats.hp;
			const targetR = rightStats.hp;
			displayLeftHp += (targetL - displayLeftHp) * Math.min(1, rawDt * 0.015);
			displayRightHp += (targetR - displayRightHp) * Math.min(1, rawDt * 0.015);
			if (Math.abs(targetL - displayLeftHp) < 0.08) displayLeftHp = targetL;
			if (Math.abs(targetR - displayRightHp) < 0.08) displayRightHp = targetR;

			// Decay VFX timers
			if (arena.shakeMs > 0) arena.shakeMs = Math.max(0, arena.shakeMs - rawDt);
			if (arena.flashAlpha > 0) arena.flashAlpha = Math.max(0, arena.flashAlpha - rawDt * 0.0022);
			if (arena.bannerAgeMs > 0) {
				arena.bannerAgeMs = Math.max(0, arena.bannerAgeMs - rawDt);
				if (arena.bannerAgeMs === 0) arena.bannerText = '';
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

			// --- Draw Arena Canvas ---
			const cw = canvas.width;
			const ch = canvas.height;
			ctx.imageSmoothingEnabled = false;
			ctx.clearRect(0, 0, cw, ch);

			const shakeX = arena.shakeMs > 0 ? Math.round((Math.random() - 0.5) * 8) : 0;
			const shakeY = arena.shakeMs > 0 ? Math.round((Math.random() - 0.5) * 6) : 0;
			ctx.save();
			ctx.translate(shakeX, shakeY);

			// Background
			if (bgImg) {
				ctx.drawImage(bgImg, 0, 0, cw, ch);
				ctx.fillStyle = 'rgba(20, 14, 8, 0.14)';
				ctx.fillRect(0, 0, cw, ch);
			} else {
				const grad = ctx.createLinearGradient(0, 0, 0, ch);
				grad.addColorStop(0, '#1e293b');
				grad.addColorStop(0.68, '#334155');
				grad.addColorStop(1, '#292524');
				ctx.fillStyle = grad;
				ctx.fillRect(0, 0, cw, ch);
			}

			// Grounded unit pedestal shadows
			const drawShadow = (sx: number, color: string) => {
				ctx.save();
				ctx.fillStyle = color;
				ctx.beginPath();
				ctx.ellipse(sx, groundY + 4, 28, 7, 0, 0, Math.PI * 2);
				ctx.fill();
				ctx.restore();
			};
			drawShadow(leftX, 'rgba(37, 99, 235, 0.35)');
			drawShadow(rightX, 'rgba(220, 38, 38, 0.35)');

			const leftAlpha = arena.koSide === 'left' || (!isPlaying && leftStats.hp <= 0) ? 0.25 : 1;
			const rightAlpha = arena.koSide === 'right' || (!isPlaying && rightStats.hp <= 0) ? 0.25 : 1;
			const p2Filter = distinctTint && sameSpriteSheet ? 'hue-rotate(155deg) saturate(1.15)' : '';

			const attackerIsRight = curStrike?.attacker === 'right';
			if (attackerIsRight) {
				drawFighterSprite(ctx, leftSpriteAssets, arena.leftScript, arena.leftTick, leftX, groundY, flipLeft, '', leftAlpha);
				drawFighterSprite(ctx, rightSpriteAssets, arena.rightScript, arena.rightTick, rightX, groundY, flipRight, p2Filter, rightAlpha);
			} else {
				drawFighterSprite(ctx, rightSpriteAssets, arena.rightScript, arena.rightTick, rightX, groundY, flipRight, p2Filter, rightAlpha);
				drawFighterSprite(ctx, leftSpriteAssets, arena.leftScript, arena.leftTick, leftX, groundY, flipLeft, '', leftAlpha);
			}

			// Ranged projectile / spell orb
			if (projectileProgress !== null) {
				const sx = projectileFrom === 'left' ? leftX + 20 : rightX - 20;
				const ex = projectileFrom === 'left' ? rightX - 10 : leftX + 10;
				const px = sx + (ex - sx) * projectileProgress;
				const py = groundY - 46 - Math.sin(projectileProgress * Math.PI) * (projectileMagic ? 12 : 24);
				ctx.save();
				ctx.fillStyle = projectileMagic ? '#38bdf8' : '#fef08a';
				ctx.beginPath();
				ctx.arc(px, py, projectileMagic ? 8 : 4, 0, Math.PI * 2);
				ctx.fill();
				ctx.strokeStyle = '#ffffff';
				ctx.lineWidth = 2;
				ctx.stroke();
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

			// Cut-in / Victory banner
			if (arena.bannerText) {
				ctx.save();
				ctx.fillStyle = 'rgba(20, 14, 6, 0.78)';
				ctx.fillRect(cw * 0.18, 16, cw * 0.64, 24);
				ctx.strokeStyle = arena.bannerColor;
				ctx.lineWidth = 1.5;
				ctx.strokeRect(cw * 0.18, 16, cw * 0.64, 24);
				ctx.fillStyle = arena.bannerColor;
				ctx.font = 'bold 12px sans-serif';
				ctx.textAlign = 'center';
				ctx.textBaseline = 'middle';
				ctx.fillText(arena.bannerText, cw / 2, 28);
				ctx.restore();
			}

			// Floating damage / miss popups
			for (const pp of arena.popups) {
				ctx.save();
				ctx.globalAlpha = Math.max(0, 1 - Math.pow(pp.age / pp.maxAge, 1.8));
				ctx.font = 'bold 16px sans-serif';
				ctx.textAlign = 'center';
				ctx.lineWidth = 3.5;
				ctx.strokeStyle = '#1a1106';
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
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-xs font-semibold text-[#2b1e10]"
					>
						<option value="left">{loc(leftChar?.name ?? { en: 'Left', ja: '左', vi: 'Trái' })}</option>
						<option value="right">{loc(rightChar?.name ?? { en: 'Right', ja: '右', vi: 'Phải' })}</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Range:', ja: '射程:', vi: 'Tầm:' })}</span>
					<select
						bind:value={range}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-xs font-semibold text-[#2b1e10]"
					>
						<option value={1}>1</option>
						<option value={2}>2</option>
					</select>
				</label>

				<label class="inline-flex items-center gap-1.5 font-semibold text-[#523e24]">
					<span>{loc({ en: 'Speed:', ja: '速度:', vi: 'Tốc độ:' })}</span>
					<select
						bind:value={speed}
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-xs font-semibold text-[#2b1e10]"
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
						class="rounded-lg border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-xs font-semibold text-[#2b1e10]"
					>
						{#each cleanBgs as bg (bg)}
							<option value={bg}>{bg}</option>
						{/each}
					</select>
				</label>

				<label class="inline-flex cursor-pointer items-center gap-1.5 font-semibold text-[#523e24]">
					<input type="checkbox" bind:checked={distinctTint} class="accent-[#8f661d]" />
					<span>{loc({ en: 'Distinct P2 Tint', ja: '2P色分け', vi: 'Đổi màu P2' })}</span>
				</label>
			</div>
		</div>

		<!-- HTML5 2D Battle Canvas -->
		<div class="relative bg-[#1b150e]">
			<canvas
				bind:this={canvasEl}
				width={480}
				height={240}
				class="block aspect-[2/1] w-full"
				style="image-rendering: pixelated;"
			></canvas>
		</div>

		<!-- Dual PS1-Style Live HUD Cards (HP + Combat Forecast) -->
		<div class="grid gap-3 border-t border-[#b8a567]/80 bg-[#eee4c4] p-3.5 md:grid-cols-2">
			{#each [
				{
					side: 'left' as DuelSide,
					ch: leftChar,
					cls: leftClass,
					wpn: leftWeapon,
					stats: leftStats,
					dispHp: displayLeftHp,
					forecast: leftForecast,
					sprite: leftSpriteMatch.item,
					accent: 'border-sky-800/40 bg-[#f6efd9]',
					bar: 'bg-sky-700',
					badge: 'bg-sky-900 text-sky-50'
				},
				{
					side: 'right' as DuelSide,
					ch: rightChar,
					cls: rightClass,
					wpn: rightWeapon,
					stats: rightStats,
					dispHp: displayRightHp,
					forecast: rightForecast,
					sprite: rightSpriteMatch.item,
					accent: 'border-rose-800/40 bg-[#f6efd9]',
					bar: 'bg-rose-700',
					badge: 'bg-rose-900 text-rose-50'
				}
			] as hud (hud.side)}
				{@const hpPct = hud.stats.maxHp > 0 ? Math.max(0, Math.min(100, (hud.dispHp / hud.stats.maxHp) * 100)) : 0}
				<div class="rounded-xl border p-3 {hud.accent}">
					<div class="flex items-start justify-between gap-3">
						<div class="flex min-w-0 items-center gap-2.5">
							{#if hud.ch}
								<button
									type="button"
									onclick={() => hud.ch && onSelectCharacter?.(hud.ch)}
									class="shrink-0 cursor-pointer transition-transform hover:scale-105"
									title={loc(hud.ch.name)}
								>
									<PortraitBox
										portraitPath={hud.ch.portraitPath ?? hud.ch.talkPortraitPath ?? null}
										portraitId={hud.ch.portraitId}
										alt={loc(hud.ch.name)}
										size="sm"
										transparentBg={Boolean(hud.ch.portraitPath)}
									/>
								</button>
							{/if}
							<div class="min-w-0">
								<div class="flex flex-wrap items-center gap-1.5">
									<span class="rounded px-1.5 py-0.5 text-[10px] font-bold {hud.badge}">
										{hud.side === 'left' ? 'P1' : 'P2'}
									</span>
									<span class="truncate text-sm font-bold text-[#6e440c]">
										{hud.ch ? loc(hud.ch.name) : '—'}
									</span>
									<span class="text-xs font-semibold text-[#523e24]">
										Lv {hud.side === 'left' ? leftConfig.level : rightConfig.level}
									</span>
								</div>
								<div class="text-xs text-[#523e24]">
									{hud.cls ? loc(hud.cls.name) : '—'}
									{#if hud.sprite}
										<span class="ml-1 font-mono text-[10px] text-[#7a5d32]">({hud.sprite.id})</span>
									{/if}
								</div>
								{#if hud.wpn}
									<div class="mt-0.5 inline-flex items-center gap-1 text-xs font-semibold text-[#2b1e10]">
										<span style={spriteIconStyle(itemIconIndex(hud.wpn), 1.2)}></span>
										<span>{loc(hud.wpn.name)}</span>
									</div>
								{/if}
							</div>
						</div>

						<!-- HP Readout -->
						<div class="w-28 shrink-0 text-right">
							<div class="font-mono text-sm font-extrabold text-[#2b1e10]">
								HP {Math.round(hud.dispHp)}/{hud.stats.maxHp}
							</div>
							<div class="mt-1 h-2.5 w-full overflow-hidden rounded-full border border-[#b8a567] bg-[#dfd3ac]">
								<div
									class="h-full transition-all duration-75 {hud.bar}"
									style="width: {hpPct}%"
								></div>
							</div>
						</div>
					</div>

					<!-- Combat Forecast Strip -->
					<div class="mt-2.5 grid grid-cols-4 gap-1.5 border-t border-[#c89a3c]/40 pt-2 text-center text-xs">
						<div class="rounded-lg border border-[#b8a567]/60 bg-[#eee4c4] py-1">
							<div class="text-[10px] font-semibold text-[#6e440c]">DMG</div>
							<div class="font-mono font-bold text-[#2b1e10]">
								{hud.forecast.dmg}{hud.forecast.braveHits > 1 ? `×${hud.forecast.braveHits}` : ''}
								{#if hud.forecast.doubleAttack}
									<span class="text-[10px] text-amber-800">×2</span>
								{/if}
							</div>
						</div>
						<div class="rounded-lg border border-[#b8a567]/60 bg-[#eee4c4] py-1">
							<div class="text-[10px] font-semibold text-[#6e440c]">HIT</div>
							<div class="font-mono font-bold text-[#2b1e10]">{hud.forecast.hit}%</div>
						</div>
						<div class="rounded-lg border border-[#b8a567]/60 bg-[#eee4c4] py-1">
							<div class="text-[10px] font-semibold text-[#6e440c]">CRT</div>
							<div class="font-mono font-bold text-[#2b1e10]">{hud.forecast.crit}%</div>
						</div>
						<div class="rounded-lg border border-[#b8a567]/60 bg-[#eee4c4] py-1">
							<div class="text-[10px] font-semibold text-[#6e440c]">AS</div>
							<div class="font-mono font-bold text-[#2b1e10]">{hud.forecast.as}</div>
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
							class="mt-1 w-full rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-xs font-semibold text-[#2b1e10]"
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
							class="mt-1 w-full rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-xs font-semibold text-[#2b1e10]"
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
							onchange={(e) => {
								stopPlaybackResetArena(true);
								const wid = Number(e.currentTarget.value);
								if (isLeft) leftConfig = { ...leftConfig, weaponId: wid };
								else rightConfig = { ...rightConfig, weaponId: wid };
							}}
							class="mt-1 w-full rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-xs font-semibold text-[#2b1e10]"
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
							class="mt-1 w-full rounded-xl border border-[#b8a567] bg-[#eee4c4] px-2.5 py-1.5 text-xs font-semibold text-[#2b1e10]"
						>
							{#each terrains as ter (ter.id)}
								<option value={ter.id}>{loc(ter.name)} (+{ter.avoid}% Avo, +{ter.def} Def)</option>
							{/each}
						</select>
					</label>
				</div>

				<!-- Level / Kills / Support / Sprite / Facing row -->
				<div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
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
							class="mt-1 w-full rounded-lg border border-[#b8a567] bg-[#eee4c4] px-1.5 py-1 font-mono text-[11px] text-[#2b1e10]"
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
