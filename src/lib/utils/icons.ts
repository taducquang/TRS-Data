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

export const WEAPON_FLAG_ICONS = [0, 25, 54, 38, 64, 68, 72, 75, 79, 88];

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
export function itemIconIndex(item: Pick<TrsItem, 'id' | 'type' | 'name'>): number {
	const id = item.id;
	switch (item.type) {
		case 0:
			return Math.min(24, Math.max(0, id - 1));
		case 1:
			return 25 + Math.min(11, Math.max(0, id - 32));
		case 2:
			return 54 + Math.min(9, Math.max(0, id - 48));
		case 3:
			return 38 + Math.min(15, Math.max(0, id - 64));
		case 4:
			return 64 + Math.min(3, Math.max(0, id - 80));
		case 5:
			return 68 + Math.min(3, Math.max(0, id - 85));
		case 6:
			return 72 + Math.min(2, Math.max(0, id - 90));
		case 7:
			return 75 + Math.min(3, Math.max(0, id - 96));
		case 8:
			return 79 + Math.min(8, Math.max(0, id - 100));
		case 9:
			return 88 + Math.min(11, Math.max(0, id - 113));
		default: {
			const n = (item.name?.en ?? '').toLowerCase();
			if (n.includes('key')) return 105;
			if (n.includes('ring') || n.includes('charm') || n.includes('mirror')) return 100;
			if (n.includes('crest') || n.includes('proof')) return 118;
			if (n.includes('elixir') || n.includes('potion') || n.includes('tonic')) return 116;
			if (n.includes('herb') || n.includes('fruit')) return 114;
			if (n.includes('shield')) return 131;
			return 119;
		}
	}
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
