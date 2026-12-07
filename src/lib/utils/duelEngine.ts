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
	scriptName: 'M1_0' | 'M1_1' | 'M1_8' | 'M0_2' | 'M0_8' | 'M0_9';
	hit: boolean;
	crit: boolean;
	miss: boolean;
	shieldProc: boolean;
	schramHalved: boolean;
	dullahanRevive: boolean;
	devilBackfire?: boolean;
	showSkillBanner: boolean;
	burstIndex?: number;
	burstTotal?: number;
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
	tintRgb: [number, number, number];
	afterimageRgb: [number, number, number] | null;
	afterimageStep: number;
	bannerColor: string;
	bgDimAlpha: number;
	cutinMs: number;
}

/**
 * Exact PS1 B.BIN / SLPS_031.77 skill activation visuals (b_func_80104C7C D_80163D70 + b_func_801013B0 afterimages).
 * No custom halos or rays: PS1 modulates the fighter sprite's RGB from D_80163D70 upward (+4/frame -> 0xFF)
 * for 30 frames (500ms) and attaches 4-ghost sprite afterimages (b_func_80151590) for motion skills.
 */
export const SKILL_VISUAL_PROFILES: Record<number, SkillVisualProfile> = {
	0: {
		tintRgb: [0x46, 0x80, 0x80], // 0x00808046 Earth Saint
		afterimageRgb: [0x30, 0x30, 0x90], // b_func_80103088 0x303090
		afterimageStep: 2,
		bannerColor: '#86efac',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	1: {
		tintRgb: [0x80, 0x80, 0x00], // 0x00008080 Dragon Saint
		afterimageRgb: [0x98, 0x50, 0x50], // b_func_801013B0 0x985050
		afterimageStep: 2,
		bannerColor: '#fca5a5',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	2: {
		tintRgb: [0x80, 0x00, 0x00], // 0x00000080 Heaven Saint
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#fde047',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	3: {
		tintRgb: [0x80, 0x50, 0x46], // 0x00465080 Geomancy (D_80163D70[3] -> 0x800CC428)
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#fdba74',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	4: {
		tintRgb: [0x00, 0x80, 0x00], // 0x00008000 Blazing Wind
		afterimageRgb: [0xa0, 0xa0, 0x50], // b_func_80103088 0xA0A050
		afterimageStep: 2,
		bannerColor: '#fdba74',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	5: {
		tintRgb: [0x80, 0x80, 0x80], // 0x00808080 Gale (bright white flash)
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#7dd3fc',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	6: {
		tintRgb: [0x00, 0xff, 0x00], // 0x0000FF00 Big Shield
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#93c5fd',
		bgDimAlpha: 0,
		cutinMs: 0
	},
	9: {
		tintRgb: [0x46, 0x80, 0x80], // 0x00808046 Continue
		afterimageRgb: [0x70, 0x90, 0x70], // b_func_801013B0 0x709070
		afterimageStep: 3,
		bannerColor: '#fde047',
		bgDimAlpha: 0,
		cutinMs: 500
	},
	10: {
		tintRgb: [0x80, 0x00, 0x80], // 0x00800080 Rising Dragon
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#d8b4fe',
		bgDimAlpha: 0,
		cutinMs: 500
	}
};

export function getSkillVisualProfile(skillProcId: number | null, isCrit: boolean): SkillVisualProfile {
	if (skillProcId !== null && SKILL_VISUAL_PROFILES[skillProcId]) {
		return SKILL_VISUAL_PROFILES[skillProcId];
	}
	if (isCrit) {
		return {
			tintRgb: [0xff, 0xff, 0x90],
			afterimageRgb: null,
			afterimageStep: 0,
			bannerColor: '#fbbf24',
			bgDimAlpha: 0.24,
			cutinMs: 260
		};
	}
	return {
		tintRgb: [0x80, 0x80, 0x80],
		afterimageRgb: null,
		afterimageStep: 0,
		bannerColor: '#7dd3fc',
		bgDimAlpha: 0,
		cutinMs: 500
	};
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

function canPackBinaryFighter(f: FighterConfig): boolean {
	return (
		f.charId >= 0 &&
		f.charId <= 65535 &&
		f.classId >= 0 &&
		f.classId <= 255 &&
		f.weaponId >= 0 &&
		f.weaponId <= 255 &&
		f.level >= 0 &&
		f.level <= 63 &&
		f.terrainId >= 0 &&
		f.terrainId <= 31 &&
		f.supportBonus >= 0 &&
		f.supportBonus <= 31 &&
		f.kills >= 0 &&
		f.kills <= 255 &&
		!f.spriteOverride &&
		!(f.customStats && Object.keys(f.customStats).length > 0)
	);
}

function encodeBgByte(bg: string): number {
	const mBg = /^BG(\d{2})$/.exec(bg);
	if (mBg) {
		const n = Number(mBg[1]);
		if (n >= 0 && n <= 99) return n;
	}
	const mBh = /^BH(\d{2})$/.exec(bg);
	if (mBh) {
		const n = Number(mBh[1]);
		if (n >= 0 && n <= 99) return 100 + n;
	}
	return 255;
}

function decodeBgByte(code: number): string | null {
	if (code >= 0 && code <= 99) return `BG${String(code).padStart(2, '0')}`;
	if (code >= 100 && code <= 199) return `BH${String(code - 100).padStart(2, '0')}`;
	return null;
}

function writeBinaryFighter(buf: Uint8Array, offset: number, f: FighterConfig): void {
	const cid = clamp(f.charId, 0, 65535);
	const lv = clamp(f.level, 0, 63);
	const ter = clamp(f.terrainId, 0, 31);
	const sup = clamp(f.supportBonus, 0, 31);
	const packed = (lv & 0x3f) | ((ter & 0x1f) << 6) | ((sup & 0x1f) << 11);
	buf[offset] = (cid >> 8) & 0xff;
	buf[offset + 1] = cid & 0xff;
	buf[offset + 2] = clamp(f.classId, 0, 255);
	buf[offset + 3] = clamp(f.weaponId, 0, 255);
	buf[offset + 4] = (packed >> 8) & 0xff;
	buf[offset + 5] = packed & 0xff;
	buf[offset + 6] = clamp(f.kills, 0, 255);
}

function readBinaryFighter(buf: Uint8Array, offset: number, charisma: boolean): FighterConfig {
	const charId = (buf[offset] << 8) | buf[offset + 1];
	const classId = buf[offset + 2];
	const weaponId = buf[offset + 3];
	const packed = (buf[offset + 4] << 8) | buf[offset + 5];
	const level = clamp(packed & 0x3f, 1, 40);
	const terrainId = clamp((packed >> 6) & 0x1f, 0, 30);
	const supportBonus = clamp((packed >> 11) & 0x1f, 0, 50);
	const kills = clamp(buf[offset + 6], 0, 255);
	return {
		charId,
		classId,
		level,
		weaponId,
		terrainId,
		kills,
		supportBonus,
		charisma,
		spriteOverride: ''
	};
}

/**
 * Encode duel parameters into a compact ~32-char `TRS2-...` binary replay seed.
 */
export function encodeDuelReplay(payload: DuelReplayPayload): string {
	const bgByte = encodeBgByte(payload.bg || 'BG01');
	const needExtras =
		bgByte === 255 ||
		!canPackBinaryFighter(payload.left) ||
		!canPackBinaryFighter(payload.right);

	const header = new Uint8Array(20);
	const seed = payload.seed >>> 0 || 1;
	header[0] = (seed >>> 24) & 0xff;
	header[1] = (seed >>> 16) & 0xff;
	header[2] = (seed >>> 8) & 0xff;
	header[3] = seed & 0xff;
	header[4] =
		(payload.mode === 'ko' ? 1 : 0) |
		(payload.range === 2 ? 2 : 0) |
		(payload.first === 'right' ? 4 : 0) |
		(payload.forceCrit ? 8 : 0) |
		(payload.forceSkill ? 16 : 0) |
		(payload.left.charisma ? 32 : 0) |
		(payload.right.charisma ? 64 : 0) |
		(needExtras ? 128 : 0);
	header[5] = bgByte;
	writeBinaryFighter(header, 6, payload.left);
	writeBinaryFighter(header, 13, payload.right);

	if (!needExtras) {
		return `TRS2-${bytesToBase64Url(header)}`;
	}

	const extras: Record<string, unknown> = {};
	if (bgByte === 255) extras.bg = payload.bg;
	if (!canPackBinaryFighter(payload.left)) extras.l = packFighterCompact(payload.left);
	if (!canPackBinaryFighter(payload.right)) extras.r = packFighterCompact(payload.right);
	const tail = new TextEncoder().encode(JSON.stringify(extras));
	const combined = new Uint8Array(20 + tail.length);
	combined.set(header, 0);
	combined.set(tail, 20);
	return `TRS2-${bytesToBase64Url(combined)}`;
}

/**
 * Decode compact `TRS2-...` binary or legacy `TRS1-...` JSON replay codes.
 */
export function decodeDuelReplay(raw: string): DuelReplayPayload | null {
	const cleaned = raw.trim();
	if (cleaned.startsWith('TRS2-')) {
		const bytes = base64UrlToBytes(cleaned.slice(5));
		if (!bytes || bytes.length < 20) return null;
		const seed =
			((bytes[0] << 24) | (bytes[1] << 16) | (bytes[2] << 8) | bytes[3]) >>> 0 || 1;
		const flags = bytes[4];
		const mode: DuelMode = flags & 1 ? 'ko' : 'round';
		const range: 1 | 2 = flags & 2 ? 2 : 1;
		const first: DuelSide = flags & 4 ? 'right' : 'left';
		const forceCrit = Boolean(flags & 8);
		const forceSkill = Boolean(flags & 16);
		let bg = decodeBgByte(bytes[5]) ?? 'BG01';
		let left = readBinaryFighter(bytes, 6, Boolean(flags & 32));
		let right = readBinaryFighter(bytes, 13, Boolean(flags & 64));

		if (flags & 128 && bytes.length > 20) {
			try {
				const extras = JSON.parse(new TextDecoder().decode(bytes.slice(20))) as Record<string, unknown>;
				if (typeof extras.bg === 'string' && /^B[GH][0-9A-Za-z_]+$/.test(extras.bg)) {
					bg = extras.bg;
				}
				if (extras.l) {
					const unpackedL = unpackFighterCompact(extras.l);
					if (unpackedL) left = unpackedL;
				}
				if (extras.r) {
					const unpackedR = unpackFighterCompact(extras.r);
					if (unpackedR) right = unpackedR;
				}
			} catch {
				return null;
			}
		}
		return { seed, mode, bg, range, first, forceCrit, forceSkill, left, right };
	}

	if (!cleaned.startsWith('TRS1-')) return null;
	const bytes = base64UrlToBytes(cleaned.slice(5));
	if (!bytes) return null;
	try {
		const parsed = JSON.parse(new TextDecoder().decode(bytes));
		if (!Array.isArray(parsed) || parsed.length < 9 || parsed[0] !== 1) return null;
		const seed = Number(parsed[1]) >>> 0;
		const mode: DuelMode = parsed[2] === 1 ? 'ko' : 'round';
		const bg = typeof parsed[3] === 'string' && /^B[GH][0-9A-Za-z_]+$/.test(parsed[3]) ? parsed[3] : 'BG01';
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

const COMBAT_PROC_SKILL_IDS = [0, 1, 2, 3, 4, 10] as const; // Earth, Dragon, Heaven, Geomancy, Blazing Wind, Rising Dragon
const BIOME_AVOID_MASKS = [64, 64, 0, 2, 1, 4, 16, 16, 8, 1024] as const;

function clamp(v: number, lo: number, hi: number): number {
	return Math.max(lo, Math.min(hi, v));
}

function getWeaponBurstMultiplier(weapon: TrsItem | null | undefined): number {
	if (!weapon) return 1;
	if (weapon.effectId === 1) return 2; // Brave Sword/Lance/Axe/Bow/Crossbow/*Salia Spear/*Dire Thunder
	if (weapon.effectId === 28) return 4; // Chu-ko-nu
	return 1;
}

/**
 * Combat weapon eligibility (SLPS_031.77 / B.BIN combat.c):
 * Types 0..8 (Sword, Lance, Axe, Bow, Fire, Thunder, Wind, Light, Dark) are combat weapons;
 * Type 9 (Staves) and Type 10 (Items) cannot initiate or counter attacks.
 */
export function isWeaponUsable(it: TrsItem | null | undefined): boolean {
	return Boolean(it && !it.isStub && it.itemGroup === 'weapon' && it.type >= 0 && it.type <= 8 && it.maxRange > 0);
}

export function isMagicWeapon(it: TrsItem | null | undefined): boolean {
	return Boolean(it && ((it.type >= 4 && it.type <= 8) || it.effectId === 8));
}

function getBiomeIndexForTerrain(terrainId: number): number {
	switch (terrainId) {
		case 0:
			return 3; // Plains -> Plain Fighter (#33)
		case 1:
		case 5:
		case 6:
		case 7:
		case 8:
		case 9:
		case 10:
		case 11:
			return 0; // Castle / Town / Indoor -> City Fighter (#38)
		case 24:
			return 1; // Fort -> City Fighter (#38)
		case 12:
		case 13:
			return 4; // Forest / Dense Forest -> Forest Fighter (#32)
		case 16:
		case 17:
			return 5; // Mountain / Cliff -> Mountain Fighter (#34)
		case 18:
			return 6; // Wasteland -> Frontier Fighter (#36)
		case 20:
		case 21:
			return 7; // Sand / Swamp -> Frontier Fighter (#36)
		case 14:
		case 15:
		case 19:
			return 8; // River / Shallows / Sea -> Sea Fighter (#35)
		case 26:
			return 9; // Arena -> Arena Fighter (#42)
		default:
			return 2;
	}
}

function getBiomeHitAvoidBonus(skills: number[], terrainId: number): number {
	const biomeIdx = getBiomeIndexForTerrain(terrainId);
	if (biomeIdx === 9) {
		return skills.includes(42) ? 20 : 0;
	}
	const mask = BIOME_AVOID_MASKS[biomeIdx] ?? 0;
	if (!mask) return 0;
	let bonus = 0;
	if ((mask & (1 << 0)) !== 0 && skills.includes(32)) bonus += 10; // Forest Fighter
	if ((mask & (1 << 1)) !== 0 && skills.includes(33)) bonus += 10; // Plain Fighter
	if ((mask & (1 << 2)) !== 0 && skills.includes(34)) bonus += 10; // Mountain Fighter
	if ((mask & (1 << 3)) !== 0 && skills.includes(35)) bonus += 10; // Sea Fighter
	if ((mask & (1 << 4)) !== 0 && skills.includes(36)) bonus += 10; // Frontier Fighter
	if ((mask & (1 << 6)) !== 0 && skills.includes(38)) bonus += 10; // City Fighter
	return bonus;
}

function getAntiEvilBonus(skills: number[], targetClass: TrsClass | null | undefined): number {
	return skills.includes(41) && Boolean(targetClass?.unitTypeFlags?.[9]) ? 20 : 0;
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
 * Determine if an attack deals 3x effective weapon might against a target class
 * using SLPS_031.77 func_8002CF24 unitTypeFlags bit indices:
 *  [0] Cavalry (0x001), [2] Armor (0x004), [7] Dragon/Wyvern (0x080), [8] Flying (0x100), [9] Monster (0x200)
 */
function computeEffectiveMultiplier(
	weapon: TrsItem | null | undefined,
	defClass: TrsClass | null | undefined
): number {
	if (!weapon || !defClass) return 1;
	const flags = defClass.unitTypeFlags ?? [];
	const isCavalry = Boolean(flags[0]);
	const isArmor = Boolean(flags[2]);
	const isDragon = Boolean(flags[7]);
	const isFlying = Boolean(flags[8] || defClass.classType === 2);
	const isMonster = Boolean(flags[9]);

	if (weapon.type === 3 && isFlying) {
		return 3; // Bows are effective vs Flying
	}
	switch (weapon.effectId) {
		case 2:
			return isArmor ? 3 : 1; // Estoc, Armorslayer, Hammer
		case 3:
			return isCavalry || isArmor ? 3 : 1; // Rapier, Mainstar
		case 4:
			return isCavalry ? 3 : 1; // Halberd, Horseslayer
		case 5:
		case 19:
			return isDragon ? 3 : 1; // Wyrmslayer & Sacred Dragon-slayers (*Varunastra/*Vayavyastra/*Agneyastra/*Bhaumastra)
		case 6:
			return isFlying || isDragon ? 3 : 1; // Flying/Wing slayer
		case 7:
		case 11:
		case 12:
			return weapon.effectId === 11 || weapon.effectId === 12 ? (isMonster ? 3 : 1) : isMonster ? 3 : 1;
		default:
			break;
	}
	const descEn = (weapon.description?.en ?? '').toLowerCase();
	if (descEn.includes('monster') && isMonster) return 3;
	return 1;
}

/**
 * Resolve PS1 B.BIN exact weapon ID and category key for sprite lookup (b_func_8014D2A0).
 * 1-2 range weapons only switch to ranged throw sprites (13/37/48) at range 2 (or minRange >= 2).
 */
function resolvePs1WeaponKeys(weapon: TrsItem | null | undefined, range: 1 | 2 = 1): { wId: number; catKey: number } {
	if (!weapon) return { wId: 0, catKey: 0 };
	let wId = weapon.id;
	const useRangedVariant = range === 2 || weapon.minRange >= 2;
	if (useRangedVariant) {
		if (weapon.type === 0 && (weapon.maxRange >= 2 || isMagicWeapon(weapon))) {
			wId = 13; // Magic / ranged sword (Levin Sword beam at range 2)
		} else if (weapon.type === 1 && weapon.maxRange >= 2) {
			wId = 37; // Javelin / ranged spear throw at range 2
		} else if (weapon.type === 2 && weapon.maxRange >= 2) {
			wId = 48; // Hand Axe / ranged axe throw at range 2
		}
	}
	if (wId >= 73 && wId <= 76) {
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
	overrideBuId?: string,
	range: 1 | 2 = 1
): { item: BattleAnimationManifestItem | null; upalId: number; candidates: BattleAnimationManifestItem[] } {
	const upalId = resolveCharacterUpal(charId, classId, spriteMap);
	if (!anims?.battle?.length) {
		return { item: null, upalId, candidates: [] };
	}
	const byId = new Map<string, BattleAnimationManifestItem>();
	for (const b of anims.battle) byId.set(b.id, b);
	for (const eb of Object.values(spriteMap?.extraBattle ?? {})) {
		if (!byId.has(eb.id)) byId.set(eb.id, eb);
	}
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

	const rawEntries = spriteMap?.classes?.[String(classId)] ?? [];
	const entries =
		rawEntries.length > 0
			? rawEntries
			: [146, 148, 150, 152].includes(classId)
				? (spriteMap?.classes?.['110'] ?? [])
				: [];
	const { wId, catKey } = resolvePs1WeaponKeys(weapon, range);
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

	// 7) remaining entries IN THIS CLASS preferring matching/unisex gender (BEFORE cross-class fallback!)
	for (const e of entries) if ((e.gender ?? 2) === fem || (e.gender ?? 2) === 2) pushId(e.buId);
	for (const e of entries) pushId(e.buId);

	// 8) Cross-class fallback ONLY if this class genuinely has zero battle sprite entries in B.BIN
	if (candidates.length === 0 && weapon && spriteMap?.classes) {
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
	const canAtkRange = Boolean(
		isWeaponUsable(atkWeapon) && atkWeapon && range >= atkWeapon.minRange && range <= atkWeapon.maxRange
	);
	const canCounter = Boolean(
		isWeaponUsable(defWeapon) && defWeapon && range >= defWeapon.minRange && range <= defWeapon.maxRange
	);

	const offenseStat = magic ? atkStats.mag : atkStats.str;
	const effMult = computeEffectiveMultiplier(atkWeapon, defClass);
	const wMt = (atkWeapon?.atk ?? 0) * effMult;
	const atkPower = offenseStat + wMt;

	const defBase = magic ? Math.floor(defStats.mag / 2) : defStats.def;
	const terrDef = defTerrain?.def ?? 0;
	const defTotal = defBase + terrDef;

	const schramFactor = defWeapon?.effectId === 12 ? 0.5 : 1; // *Schram / *Leda Spear / *Dolharken halve incoming damage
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

	const atkBiome = getBiomeHitAvoidBonus(atkSkills, atkConfig.terrainId);
	const defBiome = getBiomeHitAvoidBonus(defSkills, defTerrain?.id ?? defConfig.terrainId);
	const atkAntiEvil = getAntiEvilBonus(atkSkills, defClass);
	const defAntiEvil = getAntiEvilBonus(defSkills, atkClass);

	const rawHit =
		(atkWeapon?.hit ?? 0) +
		atkStats.skl * params.sklHitMult +
		atkConfig.supportBonus +
		atkCharismaBonus +
		atkBiome +
		atkAntiEvil;
	const rawAvoid =
		Math.max(0, defAS) * params.asAvoidMult +
		defStats.luk * params.lukAvoidMult +
		(defTerrain?.avoid ?? 0) +
		defConfig.supportBonus +
		defCharismaBonus +
		defBiome +
		defAntiEvil;
	const hit = canAtkRange ? clamp(clamp(rawHit, 0, 200) - clamp(rawAvoid, 0, 200), 0, 100) : 0;

	const defAwareness = defSkills.includes(7);
	const atkAwareness = atkSkills.includes(7);
	const kills = clamp(atkConfig.kills, 0, 100);
	const starBonus =
		kills > params.starKillThreshold
			? Math.min(params.starCritMax, (kills - params.starKillThreshold) * params.starCritPerKill)
			: 0;
	const lifeOrDeath =
		!defAwareness && atkSkills.includes(8) && atkStats.maxHp > 0
			? Math.floor((100 * (atkStats.maxHp - atkStats.hp)) / atkStats.maxHp)
			: 0;
	const rawCrit =
		Math.floor(atkStats.skl / Math.max(1, params.sklCritDiv)) +
		(atkWeapon?.crit ?? 0) +
		starBonus +
		atkConfig.supportBonus +
		atkCharismaBonus +
		atkAntiEvil +
		lifeOrDeath;
	const critEva =
		defStats.luk * params.lukCritEvaMult + defConfig.supportBonus + defCharismaBonus;
	const crit = !canAtkRange || defAwareness ? 0 : clamp(rawCrit - critEva, 0, 100);

	const braveHits = getWeaponBurstMultiplier(atkWeapon);

	const skillProcs: CombatForecast['skillProcs'] = [];
	if (!defAwareness) {
		for (const sid of COMBAT_PROC_SKILL_IDS) {
			if (atkSkills.includes(sid)) {
				if (sid === 1 && magic) continue; // Dragon Saint is physical only
				if (sid === 4 && (range !== 1 || magic || atkWeapon?.effectId === 8)) continue; // Blazing Wind melee physical only
				if (sid === 10 && (range !== 1 || magic || (atkClass?.classType ?? 0) !== 0)) continue; // Rising Dragon foot melee physical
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
	if (!atkAwareness && !magic && atkWeapon?.effectId !== 8 && defSkills.includes(6)) {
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
 * Simulate one round or a full fight to KO using exact PS1 B.BIN (b_func_8010BD94 / b_func_8010F8F0) rules.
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
		Boolean(isWeaponUsable(w) && w && options.range >= w.minRange && options.range <= w.maxRange);

	const strikes: DuelStrike[] = [];
	const maxRounds = options.mode === 'ko' ? 200 : 1;
	let forcedCritUsed = false;
	let forcedSkillUsed = false;
	const atkSwingCount: Record<DuelSide, number> = { left: 0, right: 0 };

	const getSkillName = (sid: number): LocalizedText => {
		const found = options.skillsById.get(sid)?.name;
		if (found) return found;
		switch (sid) {
			case 0:
				return { en: 'Earth Saint', ja: '地の聖星', vi: 'Địa Thánh Tinh' };
			case 1:
				return { en: 'Dragon Saint', ja: '竜の聖星', vi: 'Long Thánh Tinh' };
			case 2:
				return { en: 'Heaven Saint', ja: '天の聖星', vi: 'Thiên Thánh Tinh' };
			case 3:
				return { en: 'Geomancy', ja: '風水', vi: 'Phong Thủy' };
			case 4:
				return { en: 'Blazing Wind', ja: '烈風', vi: 'Liệt Phong' };
			case 5:
				return { en: 'Gale', ja: '疾風', vi: 'Tật Phong' };
			case 6:
				return { en: 'Big Shield', ja: '大盾', vi: 'Đại Thuẫn' };
			case 9:
				return { en: 'Continue', ja: '連続', vi: 'Liên Kích' };
			case 10:
				return { en: 'Rising Dragon', ja: '昇竜', vi: 'Thăng Long' };
			default:
				return { en: `Skill ${sid}`, ja: `スキル ${sid}`, vi: `Kỹ năng ${sid}` };
		}
	};

	const sideCanEverDealDamage = (atkSide: DuelSide, defSide: DuelSide): boolean => {
		const atk = state[atkSide];
		const def = state[defSide];
		if (!canUseAtRange(atk.weapon)) return false;
		const fc = computeForecast(
			atk.stats,
			def.stats,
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
		if (fc.hit <= 0) return false;
		if (fc.dmg > 0 || (fc.crit > 0 && fc.critDmg > 0)) return true;
		if (!def.skills.includes(7)) {
			if (atk.skills.includes(3) || atk.skills.includes(10) || atk.skills.includes(0) || atk.skills.includes(4)) {
				return true;
			}
		}
		return false;
	};
	const stalemate =
		options.mode === 'ko' && !sideCanEverDealDamage('left', 'right') && !sideCanEverDealDamage('right', 'left');
	const effectiveMaxRounds = stalemate ? 1 : maxRounds;

	const roll100 = () => Math.floor(rng() * 100);

	interface BurstSkillState {
		primarySkillId: number | null;
		burstCount: number;
		earthSaint: boolean;
		dragonSaint: boolean;
		heavenSaint: boolean;
		geomancy: boolean;
		blazingWind: boolean;
		risingDragon: boolean;
		continueActive: boolean;
	}

	const executeOneStrike = (
		round: number,
		atkSide: DuelSide,
		defSide: DuelSide,
		burstIdx: number,
		burstTotal: number,
		burstState: BurstSkillState,
		vantageSkillId: number | null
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
		const isForcedSkillHit = Boolean(options.forceSkill) && burstState.primarySkillId !== null;
		const defAwareness = def.skills.includes(7);
		const atkAwareness = atk.skills.includes(7);

		// In PS1 b_func_8010BD94, Continue/Dragon Saint persist across all hits of the burst;
		// Earth/Heaven/Geomancy/Blazing Wind/Rising Dragon apply cleanly on strike 0 (or guaranteed on forced hit).
		const applySaintOnThisHit = burstIdx === 0;
		const earthSaint = applySaintOnThisHit && burstState.earthSaint;
		const heavenSaint = applySaintOnThisHit && burstState.heavenSaint;
		const geomancy = applySaintOnThisHit && burstState.geomancy;
		const blazingWind = applySaintOnThisHit && burstState.blazingWind;
		const risingDragon = applySaintOnThisHit && burstState.risingDragon;

		const effectiveHit = earthSaint
			? clamp(forecast.hit + (def.terrain?.avoid ?? 0), 0, 100)
			: forecast.hit;

		const rollHit = isForcedCrit || (isForcedSkillHit && burstIdx === 0) ? 0 : roll100();
		const hit = effectiveHit > 0 && rollHit < effectiveHit;

		const rollCrit = isForcedCrit ? 0 : roll100();
		const guaranteedCrit = !defAwareness && (earthSaint || blazingWind);
		const crit = hit && !defAwareness && (isForcedCrit || guaranteedCrit || rollCrit < forecast.crit);
		if (isForcedCrit) forcedCritUsed = true;

		let skillProcId: number | null = burstState.primarySkillId;
		if (skillProcId === null && burstIdx === 0 && vantageSkillId !== null) {
			skillProcId = vantageSkillId;
		}
		// Only show the skill banner/SFX/cutin pause on strike 0 of the burst (or standalone vantage)
		const showSkillBanner =
			skillProcId !== null && (burstIdx === 0 || (skillProcId !== 9 && skillProcId !== 1));
		const skillProcName: LocalizedText | null = skillProcId !== null ? getSkillName(skillProcId) : null;

		const shieldProc =
			hit &&
			!forecast.isMagic &&
			atk.weapon?.effectId !== 8 &&
			!atkAwareness &&
			def.skills.includes(6) &&
			!isForcedCrit &&
			!isForcedSkillHit &&
			roll100() < clamp(def.config.level, 0, 100);

		let damage = 0;
		const atkHpBefore = atk.curHp;
		const defHpBefore = def.curHp;
		let atkHpAfter = atkHpBefore;
		let defHpAfter = defHpBefore;
		let schramHalved = false;
		let dullahanRevive = false;
		let devilBackfire = false;

		if (hit) {
			// Check Devil Lance / Devil backfire (b_func_8010BD94 lines 776-847)
			const isDevilWeapon = atk.weapon?.effectId === 22;
			const devilImmune = Boolean(atk.cls && [31, 32, 44, 64].includes(atk.cls.id));
			if (isDevilWeapon && !devilImmune && roll100() < clamp(31 - atk.stats.luk, 0, 100)) {
				devilBackfire = true;
				const selfDef = forecast.isMagic ? atk.stats.mag : atk.stats.def;
				damage = Math.max(0, forecast.atk - selfDef);
				atkHpAfter = Math.max(0, atkHpBefore - Math.min(atkHpBefore, damage));
				atk.curHp = atkHpAfter;
			} else {
				const lunaOrGeomancy = geomancy || atk.weapon?.effectId === 13;
				const appliedDef = lunaOrGeomancy ? 0 : forecast.def;
				const critMult = crit ? 2 : 1;
				const rdMult = risingDragon ? 3 : 1;
				let dmgVal = Math.max(0, forecast.atk * critMult * rdMult - appliedDef);

				if (shieldProc) {
					dmgVal = Math.max(0, dmgVal - 20);
				}
				if (def.weapon?.effectId === 7 && !forecast.isMagic && atk.weapon?.effectId !== 8) {
					// Shieldblade flat physical reduction 1..20 (b_func_8010BD94 line 735)
					dmgVal = Math.max(0, dmgVal - (1 + Math.floor(rng() * 20)));
				}
				if (def.weapon?.effectId === 11 && forecast.isMagic) {
					// Wardblade / *Lukuud magic reduction -7 (line 738)
					dmgVal = Math.max(0, dmgVal - 7);
				}
				if (def.weapon?.effectId === 12) {
					// *Schram / *Leda Spear / *Dolharken halves incoming damage (line 752)
					dmgVal = Math.floor(dmgVal / 2);
					schramHalved = true;
				}

				damage = Math.min(defHpBefore, Math.max(0, dmgVal));
				defHpAfter = Math.max(0, defHpBefore - damage);

				// Heaven Saint (#2) or Lifesteal weapon (effectId 27: *Sol, *Canaan Spear, Moonlight, Nosferatu)
				if ((heavenSaint || atk.weapon?.effectId === 27) && damage > 0) {
					atkHpAfter = Math.min(atk.stats.maxHp, atkHpBefore + damage);
				}

				// *Dullahan (itemId 23 / effectId 15) auto-revive once on lethal blow
				if (defHpAfter === 0 && (def.weapon?.id === 23 || def.weapon?.effectId === 15) && !def.dullahanUsed) {
					def.dullahanUsed = true;
					dullahanRevive = true;
					defHpAfter = def.stats.maxHp;
				}

				atk.curHp = atkHpAfter;
				def.curHp = defHpAfter;
			}
		}

		// Exact PS1 b_func_8010108C attack script selection
		const swingIdx = atkSwingCount[atkSide]++;
		let scriptName: DuelStrike['scriptName'] = swingIdx % 2 === 1 ? 'M1_1' : 'M1_0';
		if (risingDragon) scriptName = 'M0_2';
		else if (geomancy) scriptName = 'M0_8';
		else if (blazingWind) scriptName = 'M0_9';
		else if (crit || earthSaint || heavenSaint) scriptName = 'M1_8';

		// Build localized summary log
		const tagPartsEn: string[] = [];
		const tagPartsJa: string[] = [];
		const tagPartsVi: string[] = [];
		if (skillProcName) {
			const suffixBurst = burstTotal > 1 ? ` ${burstIdx + 1}/${burstTotal}` : '';
			tagPartsEn.push(`${skillProcName.en}${suffixBurst}`);
			tagPartsJa.push(`${skillProcName.ja}${suffixBurst}`);
			tagPartsVi.push(`${skillProcName.vi}${suffixBurst}`);
		}
		if (devilBackfire) {
			tagPartsEn.push('Devil Backfire');
			tagPartsJa.push('悪魔の呪い');
			tagPartsVi.push('Phản sát thương');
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
		if (schramHalved && hit && !devilBackfire) {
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

		const log: LocalizedText = devilBackfire
			? {
					en: `${atk.name.en} suffers ${damage} Devil Backfire damage!${suffixEn}`,
					ja: `${atk.name.ja}にデビル効果で${damage}ダメージ！${suffixJa}`,
					vi: `${atk.name.vi} tự nhận ${damage} sát thương phản lại!${suffixVi}`
				}
			: !hit
				? {
						en: `${atk.name.en} attacks — ${def.name.en} dodges! (Roll ${rollHit} ≥ ${effectiveHit}%)${suffixEn}`,
						ja: `${atk.name.ja}の攻撃 — ${def.name.ja}が回避！（乱数 ${rollHit} ≧ ${effectiveHit}%）${suffixJa}`,
						vi: `${atk.name.vi} tấn công — ${def.name.vi} né được! (Roll ${rollHit} ≥ ${effectiveHit}%)${suffixVi}`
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
			devilBackfire,
			showSkillBanner,
			burstIndex: burstIdx,
			burstTotal,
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
	};

	const runAttackBurst = (
		round: number,
		atkSide: DuelSide,
		defSide: DuelSide,
		vantageSkillId: number | null = null
	) => {
		const atk = state[atkSide];
		const def = state[defSide];
		if (atk.curHp <= 0 || def.curHp <= 0 || !canUseAtRange(atk.weapon)) return;

		const magic = isMagicWeapon(atk.weapon);
		const atkAS = atk.stats.agi - (atk.weapon?.weight ?? 0);
		const sklProcRate = clamp(Math.max(0, atk.stats.skl - def.stats.skl) + 3, 3, 100);
		const defAwareness = def.skills.includes(7);

		const burstState: BurstSkillState = {
			primarySkillId: null,
			burstCount: 1,
			earthSaint: false,
			dragonSaint: false,
			heavenSaint: false,
			geomancy: false,
			blazingWind: false,
			risingDragon: false,
			continueActive: false
		};

		if (!defAwareness) {
			const canRisingDragon =
				atk.skills.includes(10) && !magic && options.range === 1 && (atk.cls?.classType ?? 0) === 0;
			const canDragonSaint = atk.skills.includes(1) && !magic;
			const canBlazingWind =
				atk.skills.includes(4) && !magic && options.range === 1 && atk.weapon?.effectId !== 8;

			if (options.forceSkill && !forcedSkillUsed) {
				forcedSkillUsed = true;
				if (canDragonSaint) {
					burstState.dragonSaint = true;
					burstState.burstCount = 5;
					burstState.primarySkillId = 1;
				} else if (atk.skills.includes(9)) {
					burstState.continueActive = true;
					burstState.burstCount = 2;
					burstState.primarySkillId = 9;
				} else if (canRisingDragon) {
					burstState.risingDragon = true;
					burstState.primarySkillId = 10;
				} else if (atk.skills.includes(0)) {
					burstState.earthSaint = true;
					burstState.primarySkillId = 0;
				} else if (atk.skills.includes(2)) {
					burstState.heavenSaint = true;
					burstState.primarySkillId = 2;
				} else if (atk.skills.includes(3)) {
					burstState.geomancy = true;
					burstState.primarySkillId = 3;
				} else if (canBlazingWind) {
					burstState.blazingWind = true;
					burstState.primarySkillId = 4;
				} else {
					burstState.heavenSaint = true;
					burstState.primarySkillId = 2;
				}
			} else {
				// Exact PS1 b_func_8010BD94 lines 349-480 skill roll order
				if (atk.skills.includes(9) && roll100() < clamp(atkAS, 0, 100)) {
					burstState.continueActive = true;
					burstState.burstCount = 2;
					burstState.primarySkillId = 9;
				}
				if (atk.skills.includes(0) && roll100() < sklProcRate) {
					burstState.earthSaint = true;
					burstState.dragonSaint = false;
					burstState.risingDragon = false;
					burstState.continueActive = false;
					burstState.burstCount = 1;
					burstState.primarySkillId = 0;
				}
				if (canDragonSaint && roll100() < sklProcRate) {
					burstState.dragonSaint = true;
					burstState.earthSaint = false;
					burstState.risingDragon = false;
					burstState.continueActive = false;
					burstState.burstCount = 5;
					burstState.primarySkillId = 1;
				}
				if (canRisingDragon && roll100() < sklProcRate) {
					burstState.risingDragon = true;
					burstState.dragonSaint = false;
					burstState.earthSaint = false;
					burstState.continueActive = false;
					burstState.burstCount = 1;
					burstState.primarySkillId = 10;
				}
				if (atk.skills.includes(2) && roll100() < sklProcRate) {
					burstState.heavenSaint = true;
					burstState.primarySkillId ??= 2;
				}
				if (atk.skills.includes(3) && roll100() < sklProcRate) {
					burstState.geomancy = true;
					burstState.primarySkillId ??= 3;
				}
				if (
					canBlazingWind &&
					!burstState.continueActive &&
					!burstState.dragonSaint &&
					roll100() < sklProcRate
				) {
					burstState.blazingWind = true;
					burstState.primarySkillId ??= 4;
				}
			}
		}

		// Brave (effectId 1 -> 2x) / Chu-ko-nu (effectId 28 -> 4x) multiply burstCount (lines 475-480)
		const weaponMult = getWeaponBurstMultiplier(atk.weapon);
		const totalHits = burstState.burstCount * weaponMult;

		for (let b = 0; b < totalHits; b++) {
			if (atk.curHp <= 0 || def.curHp <= 0) break;
			executeOneStrike(round, atkSide, defSide, b, totalHits, burstState, vantageSkillId);
		}
	};

	for (let round = 1; round <= effectiveMaxRounds; round++) {
		if (state.left.curHp <= 0 || state.right.curHp <= 0) break;

		const initSide: DuelSide = options.firstAttacker;
		const respSide: DuelSide = initSide === 'left' ? 'right' : 'left';

		const initCanAttack = canUseAtRange(state[initSide].weapon);
		const respCanAttack = canUseAtRange(state[respSide].weapon);
		if (!initCanAttack && !respCanAttack) break;

		const initAS = state[initSide].stats.agi - (state[initSide].weapon?.weight ?? 0);
		const respAS = state[respSide].stats.agi - (state[respSide].weapon?.weight ?? 0);

		const initAwareness = state[initSide].skills.includes(7);
		const respAwareness = state[respSide].skills.includes(7);

		// Charge (#20): melee vs able defender extends round up to 2..5 sub-exchanges (b_func_8010F8F0 line 254)
		const hasCharge =
			options.range === 1 &&
			initCanAttack &&
			respCanAttack &&
			!respAwareness &&
			state[initSide].skills.includes(20);
		const subExchanges = hasCharge ? 2 + Math.floor(rng() * 4) : 1;

		for (let ex = 0; ex < subExchanges; ex++) {
			if (state.left.curHp <= 0 || state.right.curHp <= 0) break;

			// Gale (#5 / Vantage): B.BIN b_func_8010F8F0 lines 260-295 (sp24 == 0) triggers ONLY ONCE
			// on the opening exchange of the match when Defender AS > Attacker AS (never again in Round 2+)
			const respGaleFirst =
				round === 1 &&
				ex === 0 &&
				respCanAttack &&
				initCanAttack &&
				!initAwareness &&
				state[respSide].skills.includes(5) &&
				respAS > initAS;

			if (respGaleFirst) {
				runAttackBurst(round, respSide, initSide, 5);
				if (state[initSide].curHp > 0 && state[respSide].curHp > 0) {
					runAttackBurst(round, initSide, respSide);
				}
			} else {
				if (initCanAttack) {
					runAttackBurst(round, initSide, respSide);
				}
				if (respCanAttack && state[initSide].curHp > 0 && state[respSide].curHp > 0) {
					runAttackBurst(round, respSide, initSide);
				}
			}

			// Follow-up double attacks (|AS1 - AS2| >= doubleAttackDiff)
			if (state[initSide].curHp > 0 && state[respSide].curHp > 0) {
				if (initCanAttack && initAS - respAS >= params.doubleAttackDiff) {
					runAttackBurst(round, initSide, respSide);
				} else if (respCanAttack && respAS - initAS >= params.doubleAttackDiff) {
					runAttackBurst(round, respSide, initSide);
				}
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
