import { assetUrl } from '$lib/utils/assets';
import type { LocalizedText, TrsItem } from '$lib/types';

export const WEAPON_TYPE_LABELS: LocalizedText[] = [
	{ en: 'Sword', ja: '剣', vi: 'Kiếm' },
	{ en: 'Lance', ja: '槍', vi: 'Thương' },
	{ en: 'Axe', ja: '斧', vi: 'Rìu' },
	{ en: 'Bow', ja: '弓', vi: 'Cung' },
	{ en: 'Fire', ja: '炎', vi: 'Hỏa' },
	{ en: 'Thunder', ja: '雷', vi: 'Lôi' },
	{ en: 'Wind', ja: '風', vi: 'Phong' },
	{ en: 'Light', ja: '光', vi: 'Quang' },
	{ en: 'Dark', ja: '闇', vi: 'Ám' },
	{ en: 'Staff', ja: '杖', vi: 'Trượng' }
];

export const WEAPON_FLAG_ICONS = [1, 32, 48, 64, 79, 84, 89, 96, 99, 112];

export const UNIT_TYPE_LABELS: LocalizedText[] = [
	{ en: 'Cavalry', ja: '騎馬', vi: 'Kỵ binh' },
	{ en: 'Foot', ja: '徒歩', vi: 'Bộ binh' },
	{ en: 'Armored', ja: '重装', vi: 'Giáp nặng' },
	{ en: 'Raider', ja: '略奪', vi: 'Đột kích' },
	{ en: 'Infantry', ja: '歩兵', vi: 'Chiến binh' },
	{ en: 'Mage', ja: '魔道', vi: 'Pháp sư' },
	{ en: 'Cleric', ja: '聖職', vi: 'Tu sĩ' },
	{ en: 'Dragon', ja: '竜', vi: 'Rồng' },
	{ en: 'Flying', ja: '飛行', vi: 'Không quân' },
	{ en: 'Monster', ja: '魔物', vi: 'Quái vật' }
];

/**
 * Resolve the 16x16 glyph index inside `assets/ui/icons/items_sheet.webp`.
 */
export function itemIconIndex(item: Pick<TrsItem, 'id' | 'type' | 'name' | 'iconIndex'>): number {
	if (typeof item.iconIndex === 'number' && Number.isFinite(item.iconIndex) && item.iconIndex >= 0) {
		return item.iconIndex;
	}
	const id = item.id;
	if (id >= 1 && id <= 174) return id - 1;
	if (id >= 175 && id <= 201) return 174;
	if (id === 202) return 175;
	if (id === 203) return 150;
	if (id === 204) return 173;
	return 174;
}

/**
 * Build inline CSS background-image/position for a 16x16 item icon at `scale` (1 = 16px, 1.5 = 24px, 2 = 32px).
 */
export function spriteIconStyle(idx: number, scale = 1): string {
	const tile = 16 * scale;
	const sheet = 256 * scale;
	const col = idx % 16;
	const row = Math.floor(idx / 16);
	return `width:${tile}px;height:${tile}px;background-image:url('${assetUrl('ui/icons/items_sheet.webp')}');background-position:-${col * tile}px -${row * tile}px;background-size:${sheet}px ${sheet}px;`;
}

/**
 * Build inline CSS background-image/position for a 16x16 PS1 skill icon from `assets/ui/icons/skills_sheet.webp`.
 */
export function skillIconStyle(iconIndex: number, scale = 1): string {
	const idx = Number.isFinite(iconIndex) && iconIndex >= 0 ? iconIndex : 208;
	const tile = 16 * scale;
	const sheet = 256 * scale;
	const col = idx % 16;
	const row = Math.floor(idx / 16);
	return `width:${tile}px;height:${tile}px;background-image:url('${assetUrl('ui/icons/skills_sheet.webp')}');background-position:-${col * tile}px -${row * tile}px;background-size:${sheet}px ${sheet}px;`;
}

/**
 * Resolve the in-game PS1 terrain skill icon index inside `assets/ui/icons/skills_sheet.webp`.
 */
export function terrainIconIndex(terrainId: number, isArena = false): number {
	if (isArena || terrainId === 26) return 25;
	if (terrainId === 12 || terrainId === 13) return 14;
	if (terrainId === 0 || terrainId === 2) return 15;
	if (terrainId === 14 || terrainId === 15 || terrainId === 19) return 16;
	if (terrainId === 18 || terrainId === 20) return 17;
	if (terrainId === 21) return 18;
	if (terrainId === 16 || terrainId === 17) return 19;
	if (
		terrainId === 3 ||
		terrainId === 4 ||
		terrainId === 5 ||
		terrainId === 7 ||
		terrainId === 8 ||
		terrainId === 9
	) {
		return 21;
	}
	if (terrainId === 6) return 23;
	if (
		terrainId === 1 ||
		terrainId === 10 ||
		terrainId === 11 ||
		terrainId === 22 ||
		terrainId === 23 ||
		terrainId === 24
	) {
		return 24;
	}
	return 15;
}
