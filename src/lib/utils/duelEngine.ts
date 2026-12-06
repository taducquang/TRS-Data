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

export type DuelSide = 'left' | 'right';
export type DuelMode = 'round' | 'ko';

export interface FighterStats {
	hp: number;
	maxHp: number;
	str: number;
	mag: number;
	skl: number;
	agi: number;
	luk: number;
	def: number;
}

export interface FighterConfig {
	charId: number;
	classId: number;
	level: number;
	weaponId: number;
	terrainId: number;
	kills: number;
	supportBonus: number;
	charisma: boolean;
	spriteOverride: string;
	customStats?: Partial<FighterStats>;
}

export interface CombatForecast {
	atk: number;
	def: number;
	dmg: number;
	critDmg: number;
	hit: number;
	crit: number;
	as: number;
	doubleAttack: boolean;
	canAttack: boolean;
	canCounter: boolean;
	isMagic: boolean;
	braveHits: number;
	skillProcs: Array<{ skillId: number; name: LocalizedText; rate: number }>;
}

export interface DuelStrike {
	index: number;
	round: number;
	attacker: DuelSide;
	defender: DuelSide;
	scriptName: 'M1_0' | 'M1_1' | 'M1_8';
	hit: boolean;
	crit: boolean;
	miss: boolean;
	shieldProc: boolean;
	schramHalved: boolean;
	dullahanRevive: boolean;
	skillProcId: number | null;
	skillProcName: LocalizedText | null;
	damage: number;
	rollHit: number;
	rollCrit: number;
	atkHpBefore: number;
	atkHpAfter: number;
	defHpBefore: number;
	defHpAfter: number;
	log: LocalizedText;
}

export interface DuelPreset {
	id: string;
	label: LocalizedText;
	subtitle: LocalizedText;
	bg: string;
	range: 1 | 2;
	left: FighterConfig;
	right: FighterConfig;
}

export const DEFAULT_DUEL_PARAMS: MechanicsCalculatorParams = {
	sklHitMult: 3,
	asAvoidMult: 2,
	lukAvoidMult: 1,
	sklCritDiv: 1,
	lukCritEvaMult: 1,
	doubleAttackDiff: 5,
	critDamageMode: '2x_attack',
	charismaBonus: 5,
	starKillThreshold: 50,
	starCritPerKill: 1,
	starCritMax: 50
};

export const DUEL_PRESETS: DuelPreset[] = [
	{
		id: 'shigen_vs_vega',
		label: {
			en: 'Shigen vs Vega',
			ja: 'シゲン vs ヴェガ',
			vi: 'Shigen vs Vega'
		},
		subtitle: {
			en: '*Dullahan vs *Schram · Rivalry of Swordmasters',
			ja: '☆デュラハン vs ☆シュラム・剣士対決',
			vi: '*Dullahan vs *Schram · Cuộc đối đầu Kiếm sĩ'
		},
		bg: 'BG01',
		range: 1,
		left: {
			charId: 38,
			classId: 92,
			level: 16,
			weaponId: 23, // *Dullahan
			terrainId: 0,
			kills: 35,
			supportBonus: 10,
			charisma: true,
			spriteOverride: ''
		},
		right: {
			charId: 14,
			classId: 92,
			level: 16,
			weaponId: 20, // *Schram
			terrainId: 0,
			kills: 35,
			supportBonus: 5,
			charisma: false,
			spriteOverride: ''
		}
	},
	{
		id: 'runan_vs_holmes',
		label: {
			en: 'Runan vs Holmes',
			ja: 'リュナン vs ホームズ',
			vi: 'Runan vs Holmes'
		},
		subtitle: {
			en: '*Varunastra vs *Agneyastra · Twin Heroes',
			ja: '☆聖剣リーヴェ vs ☆聖剣サリア',
			vi: '*Varunastra vs *Agneyastra · Hai Anh hùng'
		},
		bg: 'BG06',
		range: 1,
		left: {
			charId: 1,
			classId: 67,
			level: 20,
			weaponId: 27, // *Varunastra
			terrainId: 0,
			kills: 55,
			supportBonus: 15,
			charisma: true,
			spriteOverride: ''
		},
		right: {
			charId: 37,
			classId: 69,
			level: 20,
			weaponId: 29, // *Agneyastra
			terrainId: 0,
			kills: 55,
			supportBonus: 10,
			charisma: true,
			spriteOverride: ''
		}
	},
	{
		id: 'sennet_vs_tia',
		label: {
			en: 'Sennet vs Tia',
			ja: 'セネト vs ティーエ',
			vi: 'Sennet vs Tia'
		},
		subtitle: {
			en: '*Vayavyastra vs *Bhaumastra · Sacred Blades',
			ja: '☆聖剣カナン vs ☆聖剣レダ',
			vi: '*Vayavyastra vs *Bhaumastra · Song Thánh kiếm'
		},
		bg: 'BG12',
		range: 1,
		left: {
			charId: 47,
			classId: 70,
			level: 22,
			weaponId: 28, // *Vayavyastra
			terrainId: 0,
			kills: 50,
			supportBonus: 10,
			charisma: true,
			spriteOverride: ''
		},
		right: {
			charId: 49,
			classId: 81,
			level: 22,
			weaponId: 30, // *Bhaumastra
			terrainId: 0,
			kills: 50,
			supportBonus: 10,
			charisma: false,
			spriteOverride: ''
		}
	},
	{
		id: 'zieg_vs_runan',
		label: {
			en: 'Zieg vs Runan',
			ja: 'ジーク vs リュナン',
			vi: 'Zieg vs Runan'
		},
		subtitle: {
			en: 'Silver Lance vs Rapier · Dark Knight Showdown',
			ja: 'ぎんのやり vs レイピア・宿命の対決',
			vi: 'Thương Bạc vs Rapier · Đối đầu Kỵ sĩ Bóng tối'
		},
		bg: 'BG08',
		range: 1,
		left: {
			charId: 12,
			classId: 31,
			level: 20,
			weaponId: 35, // Silver Lance
			terrainId: 0,
			kills: 40,
			supportBonus: 0,
			charisma: false,
			spriteOverride: ''
		},
		right: {
			charId: 1,
			classId: 68,
			level: 20,
			weaponId: 5, // Rapier (effective vs cavalry!)
			terrainId: 0,
			kills: 60,
			supportBonus: 15,
			charisma: true,
			spriteOverride: ''
		}
	},
	{
		id: 'maruj_vs_rishel',
		label: {
			en: 'Maruj vs Rishel',
			ja: 'マリュージュ vs リシェル',
			vi: 'Maruj vs Rishel'
		},
		subtitle: {
			en: '*Wundergust vs *Sunflame · Wind & Fire Sages',
			ja: '☆ヴンダーガスト vs ☆サンフレイム・賢者戦',
			vi: '*Wundergust vs *Sunflame · Hiền triết Gió & Lửa'
		},
		bg: 'BG15',
		range: 2,
		left: {
			charId: 7,
			classId: 107,
			level: 18,
			weaponId: 92, // *Wundergust
			terrainId: 0,
			kills: 58,
			supportBonus: 10,
			charisma: false,
			spriteOverride: ''
		},
		right: {
			charId: 35,
			classId: 107,
			level: 18,
			weaponId: 95, // *Sunflame
			terrainId: 0,
			kills: 50,
			supportBonus: 10,
			charisma: false,
			spriteOverride: ''
		}
	},
	{
		id: 'bud_vs_andrew',
		label: {
			en: 'Bud vs Andrew',
			ja: 'バド vs アンドリュー',
			vi: 'Bud vs Andrew'
		},
		subtitle: {
			en: 'Thief vs Wyvern Knight · Aerial & Ground Test',
			ja: 'シーフ vs ドラゴンナイト・空中戦',
			vi: 'Đạo chích vs Long Kỵ · Thử nghiệm trên không'
		},
		bg: 'BG02',
		range: 1,
		left: {
			charId: 32,
			classId: 96,
			level: 12,
			weaponId: 4, // Steel Sword
			terrainId: 0,
			kills: 20,
			supportBonus: 5,
			charisma: false,
			spriteOverride: ''
		},
		right: {
			charId: 171,
			classId: 29,
			level: 18,
			weaponId: 3, // Silver Sword (BU565 wyvern wings + rider test)
			terrainId: 0,
			kills: 15,
			supportBonus: 0,
			charisma: false,
			spriteOverride: ''
		}
	}
];

export interface SacredVfxProfile {
	primary: string;
	secondary: string;
	skillBg: string;
}

export const SACRED_WEAPON_VFX: Record<number, SacredVfxProfile> = {
	27: { primary: '#5ea8ff', secondary: '#c7e9ff', skillBg: 'skill_BG11_EP1' }, // *Varunastra (Water / Sea)
	28: { primary: '#38d989', secondary: '#c6ffe3', skillBg: 'skill_BG18_EP1' }, // *Vayavyastra (Wind / Gale)
	29: { primary: '#ff5e4d', secondary: '#ffd5a8', skillBg: 'skill_BG22_EP1' }, // *Agneyastra (Fire / Flame)
	30: { primary: '#f6c844', secondary: '#fff3ba', skillBg: 'skill_BG16_EP1' }, // *Bhaumastra (Earth / Light)
	20: { primary: '#b56eff', secondary: '#eed6ff', skillBg: 'skill_BG22_EP1' }, // *Schram
	21: { primary: '#ffd24c', secondary: '#fff8cc', skillBg: 'skill_BG16_EP1' }, // *Sol
	22: { primary: '#e04f7d', secondary: '#ffc7d9', skillBg: 'skill_BG40_EP1' }, // *Lukuud
	23: { primary: '#9b72ff', secondary: '#dfd4ff', skillBg: 'skill_BG14_EP1' }, // *Dullahan
	40: { primary: '#63b3ff', secondary: '#d4ecff', skillBg: 'skill_BG41_EP1' }, // *Canaan Spear
	45: { primary: '#ff705c', secondary: '#ffd8cc', skillBg: 'skill_BG22_EP1' }, // *Salia Spear
	46: { primary: '#ffd659', secondary: '#fff5c4', skillBg: 'skill_BG16_EP1' }  // *Leda Spear
};

export function resolveSkillCutinBg(_skillProcId: number | null, _weaponId: number): string | null {
	// Keep the actual battle stage background intact (never overwrite physical skills with dark-magic star BGs)
	return null;
}

export interface SkillVisualProfile {
	glowColor: string;
	bannerColor: string;
	bgDimAlpha: number;
	cutinMs: number;
}

export const SKILL_VISUAL_PROFILES: Record<number, SkillVisualProfile> = {
	0: { glowColor: '#4ade80', bannerColor: '#86efac', bgDimAlpha: 0.28, cutinMs: 380 }, // Earth Saint
	1: { glowColor: '#f87171', bannerColor: '#fca5a5', bgDimAlpha: 0.34, cutinMs: 400 }, // Dragon Saint
	2: { glowColor: '#fef08a', bannerColor: '#fde047', bgDimAlpha: 0.34, cutinMs: 400 }, // Heaven Saint
	4: { glowColor: '#fb923c', bannerColor: '#fdba74', bgDimAlpha: 0.30, cutinMs: 380 }, // Blazing Wind
	5: { glowColor: '#7dd3fc', bannerColor: '#7dd3fc', bgDimAlpha: 0, cutinMs: 280 }, // Gale
	6: { glowColor: '#93c5fd', bannerColor: '#93c5fd', bgDimAlpha: 0, cutinMs: 0 }, // Big Shield
	9: { glowColor: '#fde047', bannerColor: '#fde047', bgDimAlpha: 0, cutinMs: 300 }, // Continue (yellow glow, no dark BG)
	10: { glowColor: '#c084fc', bannerColor: '#d8b4fe', bgDimAlpha: 0.36, cutinMs: 400 } // Rising Dragon
};

export function getSkillVisualProfile(skillProcId: number | null, isCrit: boolean): SkillVisualProfile {
	if (skillProcId !== null && SKILL_VISUAL_PROFILES[skillProcId]) {
		return SKILL_VISUAL_PROFILES[skillProcId];
	}
	if (isCrit) {
		return { glowColor: '#fef08a', bannerColor: '#fbbf24', bgDimAlpha: 0.26, cutinMs: 320 };
	}
	return { glowColor: '#fde047', bannerColor: '#7dd3fc', bgDimAlpha: 0, cutinMs: 280 };
}

/**
 * Deterministic 32-bit PRNG (Mulberry32) so every duel can be exported & replayed bit-for-bit.
 */
export function createSeededRng(seed: number): () => number {
	let state = seed >>> 0 || 1;
	return () => {
		state = (state + 0x6d2b79f5) >>> 0;
		let t = state;
		t = Math.imul(t ^ (t >>> 15), t | 1);
		t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

export interface DuelReplayPayload {
	seed: number;
	mode: DuelMode;
	bg: string;
	range: 1 | 2;
	first: DuelSide;
	forceCrit: boolean;
	forceSkill: boolean;
	left: FighterConfig;
	right: FighterConfig;
}

export interface SavedDuelHistoryEntry {
	id: string;
	label: string;
	code: string;
	mode: DuelMode;
	winner: DuelSide | null;
	savedAt: number;
}

const DUEL_HISTORY_KEY = 'trs_duel_history';

function packFighterCompact(f: FighterConfig): unknown[] {
	const arr: unknown[] = [
		f.charId,
		f.classId,
		f.level,
		f.weaponId,
		f.terrainId,
		f.kills,
		f.supportBonus,
		f.charisma ? 1 : 0
	];
	if (f.customStats && Object.keys(f.customStats).length > 0) {
		arr.push(f.spriteOverride || '', f.customStats);
	} else if (f.spriteOverride) {
		arr.push(f.spriteOverride);
	}
	return arr;
}

function unpackFighterCompact(raw: unknown): FighterConfig | null {
	if (!Array.isArray(raw) || raw.length < 8) return null;
	const charId = Number(raw[0]);
	const classId = Number(raw[1]);
	const level = clamp(Number(raw[2]) || 1, 1, 40);
	const weaponId = Number(raw[3]);
	const terrainId = clamp(Number(raw[4]) || 0, 0, 30);
	const kills = clamp(Number(raw[5]) || 0, 0, 255);
	const supportBonus = clamp(Number(raw[6]) || 0, 0, 50);
	const charisma = Boolean(raw[7]);
	if (!Number.isFinite(charId) || !Number.isFinite(classId) || !Number.isFinite(weaponId)) return null;
	const spriteOverride = typeof raw[8] === 'string' ? raw[8] : '';
	const customStats =
		raw[9] && typeof raw[9] === 'object' && !Array.isArray(raw[9])
			? (raw[9] as Partial<FighterStats>)
			: undefined;
	return {
		charId,
		classId,
		level,
		weaponId,
		terrainId,
		kills,
		supportBonus,
		charisma,
		spriteOverride,
		...(customStats ? { customStats } : {})
	};
}

function bytesToBase64Url(bytes: Uint8Array): string {
	let bin = '';
	for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
	return btoa(bin).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function base64UrlToBytes(b64u: string): Uint8Array | null {
	try {
		let b64 = b64u.replace(/-/g, '+').replace(/_/g, '/');
		while (b64.length % 4) b64 += '=';
		const bin = atob(b64);
		const out = new Uint8Array(bin.length);
		for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
		return out;
	} catch {
		return null;
	}
}

export function encodeDuelReplay(payload: DuelReplayPayload): string {
	const compact = [
		1,
		payload.seed >>> 0,
		payload.mode === 'ko' ? 1 : 0,
		payload.bg || 'BG01',
		payload.range === 2 ? 2 : 1,
		payload.first === 'right' ? 1 : 0,
		(payload.forceCrit ? 1 : 0) | (payload.forceSkill ? 2 : 0),
		packFighterCompact(payload.left),
		packFighterCompact(payload.right)
	];
	const jsonStr = JSON.stringify(compact);
	const bytes = new TextEncoder().encode(jsonStr);
	return `TRS1-${bytesToBase64Url(bytes)}`;
}

export function decodeDuelReplay(raw: string): DuelReplayPayload | null {
	const cleaned = raw.trim();
	if (!cleaned.startsWith('TRS1-')) return null;
	const bytes = base64UrlToBytes(cleaned.slice(5));
	if (!bytes) return null;
	try {
		const parsed = JSON.parse(new TextDecoder().decode(bytes));
		if (!Array.isArray(parsed) || parsed.length < 9 || parsed[0] !== 1) return null;
		const seed = Number(parsed[1]) >>> 0;
		const mode: DuelMode = parsed[2] === 1 ? 'ko' : 'round';
		const bg = typeof parsed[3] === 'string' && /^BG[0-9A-Za-z_]+$/.test(parsed[3]) ? parsed[3] : 'BG01';
		const range: 1 | 2 = parsed[4] === 2 ? 2 : 1;
		const first: DuelSide = parsed[5] === 1 ? 'right' : 'left';
		const flags = Number(parsed[6]) || 0;
		const left = unpackFighterCompact(parsed[7]);
		const right = unpackFighterCompact(parsed[8]);
		if (!left || !right) return null;
		return {
			seed: seed || 1,
			mode,
			bg,
			range,
			first,
			forceCrit: Boolean(flags & 1),
			forceSkill: Boolean(flags & 2),
			left,
			right
		};
	} catch {
		return null;
	}
}

export function loadDuelHistory(): SavedDuelHistoryEntry[] {
	if (typeof document === 'undefined') return [];
	const parseList = (raw: string | null): SavedDuelHistoryEntry[] | null => {
		if (!raw) return null;
		try {
			const parsed = JSON.parse(raw);
			if (!Array.isArray(parsed)) return null;
			return parsed.filter(
				(e): e is SavedDuelHistoryEntry =>
					Boolean(e && typeof e.id === 'string' && typeof e.code === 'string' && decodeDuelReplay(e.code))
			);
		} catch {
			return null;
		}
	};

	const prefix = `${DUEL_HISTORY_KEY}=`;
	for (const part of document.cookie.split(';')) {
		const trimmed = part.trim();
		if (trimmed.startsWith(prefix)) {
			try {
				const fromCookie = parseList(decodeURIComponent(trimmed.slice(prefix.length)));
				if (fromCookie && fromCookie.length > 0) return fromCookie;
			} catch {
				// fallback to localStorage below
			}
		}
	}

	try {
		return parseList(localStorage.getItem(DUEL_HISTORY_KEY)) ?? [];
	} catch {
		return [];
	}
}

export function saveDuelHistory(entries: SavedDuelHistoryEntry[]): void {
	if (typeof document === 'undefined') return;
	const capped = entries.slice(0, 10);
	try {
		localStorage.setItem(DUEL_HISTORY_KEY, JSON.stringify(capped));
	} catch {
		// ignore quota errors
	}
	const forCookie = [...capped];
	while (forCookie.length > 0 && encodeURIComponent(JSON.stringify(forCookie)).length > 3200) {
		forCookie.pop();
	}
	const encoded = encodeURIComponent(JSON.stringify(forCookie));
	document.cookie = `${DUEL_HISTORY_KEY}=${encoded}; SameSite=Lax; path=/; max-age=31536000`;
}

const COMBAT_PROC_SKILL_IDS = [0, 1, 2, 4, 10] as const; // Earth, Dragon, Heaven, Blazing Wind, Rising Dragon
const BRAVE_WEAPON_IDS = new Set([12, 38, 53, 68, 87]); // Master Sword/Spear/Axe/Bow + *Dire Thunder

function clamp(v: number, lo: number, hi: number): number {
	return Math.max(lo, Math.min(hi, v));
}

export function isWeaponUsable(it: TrsItem): boolean {
	return !it.isStub && it.itemGroup === 'weapon' && it.type >= 0 && it.type <= 7 && it.maxRange > 0;
}

export function isMagicWeapon(it: TrsItem | null | undefined): boolean {
	return Boolean(it && it.type >= 4 && it.type <= 7);
}

/**
 * Project a unit's battle stats from baseStats + ROM growth rates at `targetLevel`,
 * clamped to the selected class caps (and applying optional user overrides).
 */
export function projectFighterStats(
	ch: Character | null | undefined,
	cls: TrsClass | null | undefined,
	targetLevel: number,
	custom?: Partial<FighterStats>
): FighterStats {
	const base = ch?.baseStats;
	const baseLv = Math.max(1, ch?.baseLevel ?? 1);
	const lvDiff = Math.max(0, targetLevel - baseLv);
	const g = ch?.growths;

	const hpCap = ch?.maxHpCap ?? cls?.maxHpCap ?? 60;
	const lukCap = ch?.luckCap ?? cls?.luckCap ?? 30;
	const caps = cls?.caps;

	const baseHp = base?.hp ?? cls?.classBaseHp ?? 24;
	const rawHp = baseHp + Math.round((lvDiff * (g?.hp ?? 45)) / 100);
	const rawStr = (base?.str ?? 8) + Math.round((lvDiff * (g?.str ?? 30)) / 100);
	const rawMag = (base?.mag ?? 3) + Math.round((lvDiff * (g?.mag ?? 15)) / 100);
	const rawSkl = (base?.skl ?? 9) + Math.round((lvDiff * (g?.skl ?? 35)) / 100);
	const rawAgi = (base?.agi ?? 10) + Math.round((lvDiff * (g?.agi ?? 35)) / 100);
	const rawLuk = (base?.luk ?? 5) + Math.round((lvDiff * (g?.luk ?? 25)) / 100);
	const rawDef = (base?.def ?? 6) + Math.round((lvDiff * (g?.def ?? 25)) / 100);

	const maxHp = clamp(custom?.maxHp ?? rawHp, 1, hpCap);
	const hp = clamp(custom?.hp ?? maxHp, 0, maxHp);

	return {
		hp,
		maxHp,
		str: clamp(custom?.str ?? rawStr, 0, caps?.str ?? 25),
		mag: clamp(custom?.mag ?? rawMag, 0, caps?.mag ?? 25),
		skl: clamp(custom?.skl ?? rawSkl, 0, caps?.skl ?? 25),
		agi: clamp(custom?.agi ?? rawAgi, 0, caps?.agi ?? 25),
		luk: clamp(custom?.luk ?? rawLuk, 0, lukCap),
		def: clamp(custom?.def ?? rawDef, 0, caps?.def ?? 25)
	};
}

/**
 * Resolve all active skills for a unit at the given class and level.
 */
export function getFighterSkillIds(
	ch: Character | null | undefined,
	cls: TrsClass | null | undefined,
	level: number
): number[] {
	const set = new Set<number>();
	for (const id of ch?.innateSkillIds ?? []) set.add(id);
	for (const cs of ch?.conditionalSkills ?? []) {
		if (cs.level <= level && (cs.requiredClassId === 0 || !cls || cs.requiredClassId === cls.id)) {
			set.add(cs.skillId);
		}
	}
	for (const ps of ch?.promotionSkills ?? []) {
		if (!cls || ps.classId === cls.id) {
			set.add(ps.skillId);
		}
	}
	for (const id of cls?.skillIds ?? []) set.add(id);
	return [...set];
}

/**
 * Determine if an attack deals 3x effective weapon might against a target class.
 * Based on ROM weapon effectId / unitTypeFlags heuristics:
 *  - effectId 3 (Rapier): effective vs Cavalry [1]/[2] & Armor [0]
 *  - effectId 19 (Sacred Dragon-slayers *Varunastra/*Vayavyastra/*Agneyastra/*Bhaumastra) or Wyrmslayer: vs Dragons [7]/[9]
 *  - Monster-effective tomes (*Schram, *Sunflame, *Starlight, Light): vs Monsters [9]/[10]
 */
function computeEffectiveMultiplier(
	weapon: TrsItem | null | undefined,
	defClass: TrsClass | null | undefined
): number {
	if (!weapon || !defClass) return 1;
	const flags = defClass.unitTypeFlags ?? [];
	const descEn = (weapon.description?.en ?? '').toLowerCase();
	const isArmor = Boolean(flags[0]);
	const isCavalry = Boolean(flags[1] || flags[2] || flags[5]);
	const isFlying = Boolean(flags[3] || flags[4]);
	const isMonster = Boolean(flags[9] || flags[10]);

	if (weapon.effectId === 3 || descEn.includes('armor')) {
		if (isArmor || isCavalry) return 3;
	}
	if (descEn.includes('flying') || descEn.includes('wing')) {
		if (isFlying) return 3;
	}
	if (descEn.includes('monster') && isMonster) {
		return 3;
	}
	if (weapon.type === 3 && isFlying) {
		// Bows deal 3x effective damage to fliers in TRS
		return 3;
	}
	return 1;
}

/**
 * Resolve PS1 B.BIN exact weapon ID and category key for sprite lookup (b_func_8014D2A0).
 */
function resolvePs1WeaponKeys(weapon: TrsItem | null | undefined): { wId: number; catKey: number } {
	if (!weapon) return { wId: 0, catKey: 0 };
	let wId = weapon.id;
	if (weapon.type === 0 && (weapon.maxRange >= 2 || isMagicWeapon(weapon))) {
		wId = 13; // Magic / ranged sword (Levin Sword, etc.)
	} else if (weapon.type === 1 && weapon.maxRange >= 2) {
		wId = 37; // Javelin / ranged spear
	} else if (weapon.type === 2 && weapon.maxRange >= 2) {
		wId = 48; // Hand Axe / ranged axe
	} else if (wId >= 73 && wId <= 76) {
		wId = 72; // Crossbow / Repeating Crossbow / Arbalest
	}
	const catKey = 233 + weapon.type;
	return { wId, catKey };
}

/**
 * Resolve PS1 UPAL palette ID for a character in a class from B.BIN D_8016611C (b_func_80151830).
 */
export function resolveCharacterUpal(
	charId: number,
	classId: number,
	spriteMap: BattleSpriteMapData | null | undefined
): number {
	const palEntries = spriteMap?.palettes?.[String(classId)] ?? [];
	for (const p of palEntries) {
		if (p.charId === charId) return p.upalId;
	}
	// Fallback 0xBF (191 = Imperial generic) for enemy generics >= 180
	if (charId >= 180) {
		for (const p of palEntries) {
			if (p.charId === 191) return p.upalId;
		}
	}
	return 0;
}

/**
 * Find the exact PS1 >=90-frame BUxxx battle sprite and UPAL palette via B.BIN 6-pass lookup (b_func_8014D2A0).
 */
export function resolveBattleSprite(
	charId: number,
	classId: number,
	weapon: TrsItem | null | undefined,
	anims: AnimationsManifest | null,
	spriteMap: BattleSpriteMapData | null,
	isFemale = false,
	overrideBuId?: string
): { item: BattleAnimationManifestItem | null; upalId: number; candidates: BattleAnimationManifestItem[] } {
	const upalId = resolveCharacterUpal(charId, classId, spriteMap);
	if (!anims?.battle?.length) {
		return { item: null, upalId, candidates: [] };
	}
	const byId = new Map(anims.battle.map((b) => [b.id, b]));
	const candidates: BattleAnimationManifestItem[] = [];
	const seenIds = new Set<string>();
	const pushId = (id: string | undefined) => {
		if (!id || seenIds.has(id)) return;
		const item = byId.get(id);
		if (item) {
			seenIds.add(id);
			candidates.push(item);
		}
	};

	const entries = spriteMap?.classes?.[String(classId)] ?? [];
	const { wId, catKey } = resolvePs1WeaponKeys(weapon);
	const fem = isFemale ? 1 : 0;

	// Exact PS1 b_func_8014D2A0 6-pass priority search within class:
	// 1) exact charId + specific weaponId
	for (const e of entries) if (e.charId === charId && e.weaponKey === wId) pushId(e.buId);
	// 2) exact charId + weapon category key (233 + type)
	for (const e of entries) if (e.charId === charId && e.weaponKey === catKey) pushId(e.buId);
	// 3) generic (charId=0) + matching gender + specific weaponId
	for (const e of entries) if (e.charId === 0 && (e.gender ?? 2) === fem && e.weaponKey === wId) pushId(e.buId);
	// 4) generic (charId=0) + matching gender + weapon category key
	for (const e of entries) if (e.charId === 0 && (e.gender ?? 2) === fem && e.weaponKey === catKey) pushId(e.buId);
	// 5) generic (charId=0) + unisex (gender=2) or any + specific weaponId
	for (const e of entries) if (e.charId === 0 && (e.gender ?? 2) === 2 && e.weaponKey === wId) pushId(e.buId);
	for (const e of entries) if (e.charId === 0 && e.weaponKey === wId) pushId(e.buId);
	// 6) generic (charId=0) + unisex (gender=2) or any + weapon category key
	for (const e of entries) if (e.charId === 0 && (e.gender ?? 2) === 2 && e.weaponKey === catKey) pushId(e.buId);
	for (const e of entries) if (e.charId === 0 && e.weaponKey === catKey) pushId(e.buId);

	// Cross-class fallback if user equipped an off-class weapon via "Show all weapons"
	const hasWeaponInClass = Boolean(
		weapon && entries.some((e) => e.weaponKey === wId || e.weaponKey === catKey)
	);
	if (!hasWeaponInClass && weapon && spriteMap?.classes) {
		const allLists = Object.values(spriteMap.classes);
		for (const list of allLists) {
			for (const e of list) if ((e.gender ?? 2) === fem && e.weaponKey === wId) pushId(e.buId);
		}
		for (const list of allLists) {
			for (const e of list) if ((e.gender ?? 2) === fem && e.weaponKey === catKey) pushId(e.buId);
		}
		for (const list of allLists) {
			for (const e of list) if (e.weaponKey === wId || e.weaponKey === catKey) pushId(e.buId);
		}
	}

	// 7) remaining entries in class preferring matching/unisex gender
	for (const e of entries) if ((e.gender ?? 2) === fem || (e.gender ?? 2) === 2) pushId(e.buId);
	for (const e of entries) pushId(e.buId);

	// Also surface character-specific entries from related classes in candidate list (after primary class matches)
	if (charId > 0 && spriteMap?.classes) {
		for (const list of Object.values(spriteMap.classes)) {
			for (const e of list) {
				if (e.charId === charId && (e.weaponKey === wId || e.weaponKey === catKey)) pushId(e.buId);
			}
		}
		for (const list of Object.values(spriteMap.classes)) {
			for (const e of list) {
				if (e.charId === charId) pushId(e.buId);
			}
		}
	}

	const group = anims.battleGroups?.find((g) => g.classId === classId);
	for (const v of group?.variants ?? []) pushId(v);

	if (overrideBuId && byId.has(overrideBuId)) {
		pushId(overrideBuId);
		return { item: byId.get(overrideBuId) ?? null, upalId, candidates };
	}

	if (candidates.length > 0) {
		return { item: candidates[0], upalId, candidates };
	}

	// Fallback sprite by weapon category if a special class lacks battle sheets (e.g. Demon Dragon)
	const fallbackId =
		weapon?.type === 3
			? 'BU264'
			: weapon && weapon.type >= 4
				? 'BU338'
				: 'BU224';
	pushId(fallbackId);
	return { item: candidates[0] ?? anims.battle[0] ?? null, upalId, candidates };
}

/**
 * Compute authentic TearRing Saga combat forecast for Attacker -> Defender.
 */
export function computeForecast(
	atkStats: FighterStats,
	defStats: FighterStats,
	atkWeapon: TrsItem | null | undefined,
	defWeapon: TrsItem | null | undefined,
	atkConfig: FighterConfig,
	defConfig: FighterConfig,
	atkSkills: number[],
	defSkills: number[],
	atkClass: TrsClass | null | undefined,
	defClass: TrsClass | null | undefined,
	defTerrain: TrsTerrain | null | undefined,
	skillsById: Map<number, TrsSkill>,
	range: 1 | 2,
	params: MechanicsCalculatorParams = DEFAULT_DUEL_PARAMS
): CombatForecast {
	const magic = isMagicWeapon(atkWeapon);
	const canAtkRange = Boolean(atkWeapon && range >= atkWeapon.minRange && range <= atkWeapon.maxRange);
	const canCounter = Boolean(defWeapon && range >= defWeapon.minRange && range <= defWeapon.maxRange);

	const offenseStat = magic ? atkStats.mag : atkStats.str;
	const effMult = computeEffectiveMultiplier(atkWeapon, defClass);
	const wMt = (atkWeapon?.atk ?? 0) * effMult;
	const atkPower = offenseStat + wMt;

	const defBase = magic ? defStats.mag : defStats.def;
	const terrDef = defTerrain?.def ?? 0;
	const defTotal = defBase + terrDef;

	const schramFactor = defWeapon?.id === 20 ? 0.5 : 1; // *Schram halves incoming damage
	const rawDmg = Math.max(0, atkPower - defTotal);
	const rawCritDmg =
		params.critDamageMode === '2x_attack'
			? Math.max(0, atkPower * 2 - defTotal)
			: Math.max(0, rawDmg * 2);

	const dmg = Math.floor(rawDmg * schramFactor);
	const critDmg = Math.floor(rawCritDmg * schramFactor);

	const atkAS = atkStats.agi - (atkWeapon?.weight ?? 0);
	const defAS = defStats.agi - (defWeapon?.weight ?? 0);
	const doubleAttack = canAtkRange && atkAS - defAS >= params.doubleAttackDiff;

	const atkCharismaBonus = atkConfig.charisma ? params.charismaBonus : 0;
	const defCharismaBonus = defConfig.charisma ? params.charismaBonus : 0;

	const rawHit =
		(atkWeapon?.hit ?? 0) +
		atkStats.skl * params.sklHitMult +
		atkConfig.supportBonus +
		atkCharismaBonus;
	const rawAvoid =
		defStats.agi * params.asAvoidMult +
		defStats.luk * params.lukAvoidMult +
		(defTerrain?.avoid ?? 0) +
		defConfig.supportBonus +
		defCharismaBonus;
	const hit = canAtkRange ? clamp(clamp(rawHit, 0, 200) - clamp(rawAvoid, 0, 200), 0, 100) : 0;

	const defAwareness = defSkills.includes(7);
	const kills = clamp(atkConfig.kills, 0, 100);
	const starBonus =
		kills > params.starKillThreshold
			? Math.min(params.starCritMax, (kills - params.starKillThreshold) * params.starCritPerKill)
			: 0;
	const lifeOrDeath =
		atkSkills.includes(8) && atkStats.maxHp > 0
			? Math.floor((100 * (atkStats.maxHp - atkStats.hp)) / atkStats.maxHp)
			: 0;
	const rawCrit =
		Math.floor(atkStats.skl / Math.max(1, params.sklCritDiv)) +
		(atkWeapon?.crit ?? 0) +
		starBonus +
		atkConfig.supportBonus +
		atkCharismaBonus +
		lifeOrDeath;
	const critEva =
		defStats.luk * params.lukCritEvaMult + defConfig.supportBonus + defCharismaBonus;
	const crit = !canAtkRange || defAwareness ? 0 : clamp(rawCrit - critEva, 0, 100);

	const braveHits = atkWeapon && BRAVE_WEAPON_IDS.has(atkWeapon.id) ? 2 : 1;

	const skillProcs: CombatForecast['skillProcs'] = [];
	if (!defAwareness) {
		for (const sid of COMBAT_PROC_SKILL_IDS) {
			if (atkSkills.includes(sid)) {
				const sk = skillsById.get(sid);
				if (sk) {
					skillProcs.push({
						skillId: sid,
						name: sk.name,
						rate: clamp(Math.max(0, atkStats.skl - defStats.skl) + 3, 3, 100)
					});
				}
			}
		}
		if (atkSkills.includes(9)) {
			const sk = skillsById.get(9);
			if (sk) {
				skillProcs.push({ skillId: 9, name: sk.name, rate: clamp(atkAS, 0, 100) });
			}
		}
	}
	if (defSkills.includes(6)) {
		const sk = skillsById.get(6);
		if (sk) {
			skillProcs.push({ skillId: 6, name: sk.name, rate: clamp(defConfig.level, 0, 100) });
		}
	}

	return {
		atk: atkPower,
		def: defTotal,
		dmg,
		critDmg,
		hit,
		crit,
		as: atkAS,
		doubleAttack,
		canAttack: canAtkRange,
		canCounter,
		isMagic: magic,
		braveHits,
		skillProcs
	};
}

export interface SimulateSideInput {
	name: LocalizedText;
	config: FighterConfig;
	stats: FighterStats;
	weapon: TrsItem | null;
	cls: TrsClass | null;
	terrain: TrsTerrain | null;
	skills: number[];
	dullahanUsed?: boolean;
}

/**
 * Simulate one round or a full fight to KO, generating per-strike animation commands & logs.
 */
export function simulateDuel(
	leftInput: SimulateSideInput,
	rightInput: SimulateSideInput,
	options: {
		mode: DuelMode;
		firstAttacker: DuelSide;
		range: 1 | 2;
		skillsById: Map<number, TrsSkill>;
		params?: MechanicsCalculatorParams;
		forceCrit?: boolean;
		forceSkill?: boolean;
		seed?: number;
	}
): {
	seed: number;
	strikes: DuelStrike[];
	finalLeftHp: number;
	finalRightHp: number;
	leftDullahanUsed: boolean;
	rightDullahanUsed: boolean;
	winner: DuelSide | null;
} {
	const seed =
		options.seed !== undefined
			? options.seed >>> 0 || 1
			: ((Date.now() ^ Math.floor(Math.random() * 0x7fffffff)) >>> 0) || 1;
	const rng = createSeededRng(seed);
	const params = options.params ?? DEFAULT_DUEL_PARAMS;
	const state: Record<DuelSide, SimulateSideInput & { curHp: number; dullahanUsed: boolean }> = {
		left: { ...leftInput, curHp: leftInput.stats.hp, dullahanUsed: Boolean(leftInput.dullahanUsed) },
		right: { ...rightInput, curHp: rightInput.stats.hp, dullahanUsed: Boolean(rightInput.dullahanUsed) }
	};

	const canUseAtRange = (w: TrsItem | null | undefined): boolean =>
		Boolean(w && options.range >= w.minRange && options.range <= w.maxRange);

	const strikes: DuelStrike[] = [];
	const maxRounds = options.mode === 'ko' ? 20 : 1;
	let forcedCritUsed = false;
	let forcedSkillUsed = false;
	const atkSwingCount: Record<DuelSide, number> = { left: 0, right: 0 };

	const roll100 = () => Math.floor(rng() * 100);

	const runSingleAttack = (
		round: number,
		atkSide: DuelSide,
		defSide: DuelSide,
		overrideTriggerSkillId: number | null = null
	) => {
		const atk = state[atkSide];
		const def = state[defSide];
		if (atk.curHp <= 0 || def.curHp <= 0) return;
		if (!canUseAtRange(atk.weapon)) return;

		const atkLiveStats: FighterStats = { ...atk.stats, hp: atk.curHp };
		const defLiveStats: FighterStats = { ...def.stats, hp: def.curHp };
		const forecast = computeForecast(
			atkLiveStats,
			defLiveStats,
			atk.weapon,
			def.weapon,
			atk.config,
			def.config,
			atk.skills,
			def.skills,
			atk.cls,
			def.cls,
			def.terrain,
			options.skillsById,
			options.range,
			params
		);
		if (!forecast.canAttack) return;

		const isForcedCrit = Boolean(options.forceCrit) && !forcedCritUsed;
		const isForcedSkill = Boolean(options.forceSkill) && !forcedSkillUsed;

		const rollHit = isForcedCrit || isForcedSkill ? 0 : roll100();
		const hit = forecast.hit > 0 && rollHit < forecast.hit;

		const rollCrit = isForcedCrit ? 0 : roll100();
		const crit = hit && !def.skills.includes(7) && (isForcedCrit || rollCrit < forecast.crit);

		// Check offensive combat skill proc
		let skillProcId: number | null = null;
		let skillProcName: LocalizedText | null = null;
		let triggerForcedContinue = false;
		if (!def.skills.includes(7)) {
			const available = atk.skills.filter((id) => (COMBAT_PROC_SKILL_IDS as readonly number[]).includes(id));
			if (isForcedSkill) {
				const chosen = available[0] ?? (atk.skills.includes(9) ? 9 : atk.skills.includes(5) ? 5 : 2);
				skillProcId = chosen;
				skillProcName =
					options.skillsById.get(chosen)?.name ??
					(chosen === 9
						? { en: 'Continue', ja: '連続', vi: 'Liên kích' }
						: { en: 'Heaven Saint', ja: '天聖星', vi: 'Thiên Thánh' });
				if (chosen === 9) triggerForcedContinue = true;
				forcedSkillUsed = true;
			} else if (hit && available.length > 0) {
				const procRate = clamp(Math.max(0, atk.stats.skl - def.stats.skl) + 3, 3, 100);
				if (roll100() < procRate) {
					skillProcId = available[0];
					skillProcName = options.skillsById.get(skillProcId)?.name ?? null;
				}
			}
		}
		if (skillProcId === null && overrideTriggerSkillId !== null) {
			skillProcId = overrideTriggerSkillId;
			skillProcName =
				options.skillsById.get(overrideTriggerSkillId)?.name ??
				(overrideTriggerSkillId === 9
					? { en: 'Continue', ja: '連続', vi: 'Liên kích' }
					: overrideTriggerSkillId === 5
						? { en: 'Gale', ja: '疾風', vi: 'Tật Phong' }
						: null);
		}
		if (isForcedCrit) forcedCritUsed = true;

		// Big Shield (#6) check for defender (physical hits only)
		const shieldProc =
			hit &&
			!forecast.isMagic &&
			def.skills.includes(6) &&
			!isForcedCrit &&
			!isForcedSkill &&
			roll100() < clamp(def.config.level, 0, 100);

		let damage = 0;
		const atkHpBefore = atk.curHp;
		const defHpBefore = def.curHp;
		let atkHpAfter = atkHpBefore;
		let defHpAfter = defHpBefore;
		let schramHalved = false;
		let dullahanRevive = false;

		if (hit) {
			const schram = def.weapon?.id === 20;
			let baseRaw = forecast.atk;
			const effDef = forecast.def;
			if (skillProcId === 2 || skillProcId === 10) {
				baseRaw *= 2;
			} else if (skillProcId === 4) {
				baseRaw += atk.stats.agi;
			}
			const appliedDef = skillProcId === 1 || skillProcId === 10 ? 0 : effDef;
			let dmgVal = crit ? forecast.critDmg : Math.max(0, baseRaw - appliedDef);
			if (skillProcId !== null && (COMBAT_PROC_SKILL_IDS as readonly number[]).includes(skillProcId) && crit) {
				dmgVal = Math.max(0, baseRaw * 2 - appliedDef);
			}
			if (shieldProc) {
				dmgVal = Math.max(0, dmgVal - 20);
			}
			if (schram) {
				// computeForecast already halved non-proc damage; re-apply consistently if skill boosted
				if (skillProcId !== null || shieldProc) {
					dmgVal = Math.floor(dmgVal / 2);
				}
				schramHalved = true;
			}
			damage = Math.max(0, dmgVal);
			defHpAfter = Math.max(0, defHpBefore - damage);

			// Earth Saint (#0) lifesteal
			if (skillProcId === 0 && damage > 0) {
				const healed = Math.min(damage, defHpBefore);
				atkHpAfter = Math.min(atk.stats.maxHp, atkHpBefore + healed);
			}

			// *Dullahan (#23) auto-revive once on lethal blow
			if (defHpAfter === 0 && def.weapon?.id === 23 && !def.dullahanUsed) {
				def.dullahanUsed = true;
				dullahanRevive = true;
				defHpAfter = def.stats.maxHp;
			}

			atk.curHp = atkHpAfter;
			def.curHp = defHpAfter;
		}

		const swingIdx = atkSwingCount[atkSide]++;
		const isMajorProc =
			skillProcId !== null && (COMBAT_PROC_SKILL_IDS as readonly number[]).includes(skillProcId);
		const scriptName: DuelStrike['scriptName'] =
			isMajorProc || crit ? 'M1_8' : swingIdx % 2 === 1 ? 'M1_1' : 'M1_0';

		// Build localized summary log
		const tagPartsEn: string[] = [];
		const tagPartsJa: string[] = [];
		const tagPartsVi: string[] = [];
		if (skillProcName) {
			tagPartsEn.push(skillProcName.en);
			tagPartsJa.push(skillProcName.ja);
			tagPartsVi.push(skillProcName.vi);
		}
		if (crit) {
			tagPartsEn.push('CRITICAL');
			tagPartsJa.push('必殺');
			tagPartsVi.push('CHÍ MẠNG');
		}
		if (shieldProc) {
			tagPartsEn.push('Big Shield −20');
			tagPartsJa.push('大盾 −20');
			tagPartsVi.push('Đại Thuẫn −20');
		}
		if (schramHalved && hit) {
			tagPartsEn.push('*Schram ½');
			tagPartsJa.push('☆シュラム半減');
			tagPartsVi.push('*Schram ½');
		}
		if (dullahanRevive) {
			tagPartsEn.push('*Dullahan Revive!');
			tagPartsJa.push('☆デュラハン復活！');
			tagPartsVi.push('*Dullahan hồi sinh!');
		}

		const suffixEn = tagPartsEn.length ? ` (${tagPartsEn.join(', ')})` : '';
		const suffixJa = tagPartsJa.length ? `（${tagPartsJa.join('・')}）` : '';
		const suffixVi = tagPartsVi.length ? ` (${tagPartsVi.join(', ')})` : '';

		const log: LocalizedText = !hit
			? {
					en: `${atk.name.en} attacks — ${def.name.en} dodges! (Roll ${rollHit} ≥ ${forecast.hit}%)${suffixEn}`,
					ja: `${atk.name.ja}の攻撃 — ${def.name.ja}が回避！（乱数 ${rollHit} ≧ ${forecast.hit}%）${suffixJa}`,
					vi: `${atk.name.vi} tấn công — ${def.name.vi} né được! (Roll ${rollHit} ≥ ${forecast.hit}%)${suffixVi}`
				}
			: {
					en: `${atk.name.en} strikes ${def.name.en} for ${damage} dmg${suffixEn}.`,
					ja: `${atk.name.ja}が${def.name.ja}に${damage}ダメージ${suffixJa}。`,
					vi: `${atk.name.vi} gây ${damage} sát thương lên ${def.name.vi}${suffixVi}.`
				};

		strikes.push({
			index: strikes.length,
			round,
			attacker: atkSide,
			defender: defSide,
			scriptName,
			hit,
			crit,
			miss: !hit,
			shieldProc,
			schramHalved,
			dullahanRevive,
			skillProcId,
			skillProcName,
			damage,
			rollHit,
			rollCrit,
			atkHpBefore,
			atkHpAfter,
			defHpBefore,
			defHpAfter,
			log
		});

		return triggerForcedContinue;
	};

	const runBraveBundle = (
		round: number,
		atkSide: DuelSide,
		defSide: DuelSide,
		vantageSkillId: number | null = null
	) => {
		const w = state[atkSide].weapon;
		const count = w && BRAVE_WEAPON_IDS.has(w.id) ? 2 : 1;
		for (let i = 0; i < count; i++) {
			const forcedCont = runSingleAttack(round, atkSide, defSide, i === 0 ? vantageSkillId : null);
			// Continue (#9) bonus strike check
			if (
				state[atkSide].curHp > 0 &&
				state[defSide].curHp > 0 &&
				state[atkSide].skills.includes(9) &&
				!state[defSide].skills.includes(7)
			) {
				const atkAS = state[atkSide].stats.agi - (w?.weight ?? 0);
				if (forcedCont || roll100() < clamp(atkAS, 0, 100)) {
					runSingleAttack(round, atkSide, defSide, 9);
				}
			}
		}
	};

	for (let round = 1; round <= maxRounds; round++) {
		if (state.left.curHp <= 0 || state.right.curHp <= 0) break;

		const initSide: DuelSide = options.firstAttacker;
		const respSide: DuelSide = initSide === 'left' ? 'right' : 'left';

		const initCanAttack = canUseAtRange(state[initSide].weapon);
		const respCanAttack = canUseAtRange(state[respSide].weapon);
		if (!initCanAttack && !respCanAttack) break;

		const initAS = state[initSide].stats.agi - (state[initSide].weapon?.weight ?? 0);
		const respAS = state[respSide].stats.agi - (state[respSide].weapon?.weight ?? 0);

		// Gale (#5) vantage check if defender strikes first
		const respGaleFirst =
			respCanAttack &&
			initCanAttack &&
			state[respSide].skills.includes(5) &&
			roll100() < clamp(respAS, 0, 100);

		if (respGaleFirst) {
			runBraveBundle(round, respSide, initSide, 5);
			if (state[initSide].curHp > 0 && state[respSide].curHp > 0) {
				runBraveBundle(round, initSide, respSide);
			}
		} else {
			if (initCanAttack) {
				runBraveBundle(round, initSide, respSide);
			}
			if (respCanAttack && state[initSide].curHp > 0 && state[respSide].curHp > 0) {
				runBraveBundle(round, respSide, initSide);
			}
		}

		// Follow-up double attacks (|AS1 - AS2| >= doubleAttackDiff)
		if (state[initSide].curHp > 0 && state[respSide].curHp > 0) {
			if (initCanAttack && initAS - respAS >= params.doubleAttackDiff) {
				runBraveBundle(round, initSide, respSide);
			} else if (respCanAttack && respAS - initAS >= params.doubleAttackDiff) {
				runBraveBundle(round, respSide, initSide);
			}
		}
	}

	const winner: DuelSide | null =
		state.left.curHp <= 0 ? 'right' : state.right.curHp <= 0 ? 'left' : null;

	return {
		seed,
		strikes,
		finalLeftHp: state.left.curHp,
		finalRightHp: state.right.curHp,
		leftDullahanUsed: state.left.dullahanUsed,
		rightDullahanUsed: state.right.dullahanUsed,
		winner
	};
}
