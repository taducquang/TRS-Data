<script module lang="ts">
	export function computeItemHoverPos(
		target: HTMLElement | null,
		clientX?: number,
		clientY?: number
	): { left: number; top: number } {
		if (typeof window === 'undefined') return { left: 16, top: 16 };
		const cardW = 360;
		const cardH = 270;
		const pad = 12;
		let left = clientX != null ? clientX + 18 : 16;
		let top = clientY != null ? clientY + 14 : 16;
		if (target && (clientX == null || clientY == null)) {
			const rect = target.getBoundingClientRect();
			left = Math.min(rect.left + 80, window.innerWidth - cardW - pad);
			top = rect.bottom + 6;
		}
		if (left + cardW > window.innerWidth - pad) {
			left = clientX != null ? clientX - cardW - 18 : window.innerWidth - cardW - pad;
		}
		if (left < pad) left = pad;
		if (top + cardH > window.innerHeight - pad) {
			top = Math.max(
				pad,
				clientY != null ? clientY - cardH - 14 : window.innerHeight - cardH - pad
			);
		}
		return { left: Math.round(left), top: Math.round(top) };
	}
</script>

<script lang="ts">
	import { loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl } from '$lib/utils/assets';
	import {
		WEAPON_TYPE_LABELS,
		itemIconIndex,
		skillIconStyle,
		spriteIconStyle
	} from '$lib/utils/icons';
	import type { Character, LocalizedText, TrsItem, TrsSkill } from '$lib/types';

	interface Props {
		item: TrsItem | null;
		left: number;
		top: number;
		charactersById?: Map<number, Character>;
		skillsById?: Map<number, TrsSkill>;
	}

	let {
		item,
		left,
		top,
		charactersById = new Map(),
		skillsById = new Map()
	}: Props = $props();

	const SKILL_BOOK_SKILL_ID: Record<number, number> = {
		175: 0, // Earth Saint (Terra)
		176: 1, // Dragon Saint (Astra)
		177: 2, // Heaven Saint (Sol)
		178: 3, // Geomancy (Luna)
		179: 4, // Blazing Wind
		180: 5, // Gale (Vantage)
		181: 6, // Big Shield (Pavise)
		182: 7, // Awareness (Nihil)
		183: 8, // Life or Death (Wrath)
		184: 9, // Continue (Adept)
		185: 10, // Rising Dragon (Draco)
		186: 11, // Steal
		187: 12, // Warp
		188: 18, // Mug
		189: 19, // Picklock (Locktouch)
		190: 20, // Charge (Flurry)
		191: 17, // Re-move (Canto)
		192: 22, // Elite (Paragon)
		193: 41, // Anti-Evil (Slayer)
		194: 32, // Forest Fighter (Forester)
		195: 33, // Plain Fighter (Plainsman)
		196: 34, // Mountain Fighter (Mountaineer)
		197: 35, // Sea Fighter (Seafarer)
		198: 36, // Frontier Fighter (Frontiersman)
		200: 38 // City Fighter (Urbanite)
	};

	function isWeaponItem(it: TrsItem): boolean {
		return it.itemGroup ? it.itemGroup === 'weapon' : it.type <= 9;
	}

	function weaponTypeLabel(typeIdx: number): string {
		if (typeIdx >= 0 && typeIdx < WEAPON_TYPE_LABELS.length) {
			return loc(WEAPON_TYPE_LABELS[typeIdx]);
		}
		return 'Item';
	}

	function getTaughtSkillInfo(
		itemId: number
	): { iconIndex: number; name: LocalizedText; skill?: TrsSkill } | null {
		if (itemId === 199) {
			return {
				iconIndex: 20,
				name: { en: 'Desert Fighter', ja: '砂漠の戦士', vi: 'Chiến Binh Sa Mạc' }
			};
		}
		const sid = SKILL_BOOK_SKILL_ID[itemId];
		if (sid === undefined) return null;
		const sk = skillsById.get(sid);
		if (!sk) return null;
		return {
			iconIndex: sk.iconIndex ?? 208,
			name: sk.name,
			skill: sk
		};
	}
</script>

{#if item}
	{@const owner = item.exclusiveCharId ? charactersById.get(item.exclusiveCharId) : undefined}
	{@const isWeapon = isWeaponItem(item)}
	{@const taughtSkill = getTaughtSkillInfo(item.id)}
	<div
		role="tooltip"
		style="left: {left}px; top: {top}px;"
		class="pointer-events-none fixed z-50 w-[356px] max-w-[calc(100vw-24px)] rounded-xl border-2 border-[#8f7a3e] bg-[#f6efd9] p-3.5 text-xs text-[#2b1e10] shadow-xl"
	>
		<div class="flex items-start gap-3 border-b border-trs-border/80 pb-2.5">
			{#if item.artworkPath}
				<img
					src={assetUrl(item.artworkPath)}
					alt={loc(item.name)}
					class="pixelated size-24 shrink-0 rounded-lg border border-trs-border bg-[#efe4c2]/60 object-contain p-1"
				/>
			{:else}
				<span class="inline-flex size-24 shrink-0 items-center justify-center rounded-lg border border-trs-border bg-[#efe4c2]/60">
					<span
						class="pixelated inline-block"
						style={spriteIconStyle(itemIconIndex(item), 3)}
						aria-hidden="true"
					></span>
				</span>
			{/if}
			<div class="min-w-0 flex-1 space-y-1.5">
				<div class="flex items-start justify-between gap-2">
					<div class="flex min-w-0 items-center gap-2">
						<span
							class="pixelated inline-block shrink-0 rounded border border-trs-border/60 bg-[#efe4c2]/80"
							style={spriteIconStyle(itemIconIndex(item), 2)}
							aria-hidden="true"
						></span>
						<h3 class="font-display text-base leading-tight font-bold text-trs-heading">
							{loc(item.name)}
						</h3>
					</div>
					<span class="shrink-0 font-mono text-[11px] font-semibold text-trs-muted">
						#{item.id}
					</span>
				</div>
				<div class="flex flex-wrap items-center gap-1">
					<span class="rounded-full border border-trs-border bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-trs-heading">
						{weaponTypeLabel(item.type)}
					</span>
					{#if item.grade > 0}
						<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
							Wlv {item.grade}
						</span>
					{/if}
					{#if owner}
						<span class="rounded-full border border-[#1d754e]/40 bg-[#eff8f3] px-2 py-0.5 text-[10px] font-bold text-[#1d754e]">
							{loc(owner.name)}
						</span>
					{/if}
				</div>
			</div>
		</div>

		{#if isWeapon}
			<div class="mt-2.5 grid grid-cols-4 gap-1.5 text-center font-mono text-[11px]">
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.atk')}</div>
					<div class="font-bold text-trs-ink">{item.atk}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.hit')}</div>
					<div class="font-bold text-trs-ink">{item.hit}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.crit')}</div>
					<div class="font-bold text-trs-ink">{item.crit}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.wt')}</div>
					<div class="font-bold text-trs-ink">{item.weight}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.uses')}</div>
					<div class="font-bold text-trs-ink">{item.uses}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.range')}</div>
					<div class="font-bold text-trs-ink">
						{item.minRange === item.maxRange ? item.minRange : `${item.minRange}–${item.maxRange}`}
					</div>
				</div>
				<div class="col-span-2 rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.price')}</div>
					<div class="font-bold text-trs-heading">
						{item.shopPrice > 0 ? `${item.shopPrice}G` : '—'}
					</div>
				</div>
			</div>
		{:else}
			<div class="mt-2.5 grid grid-cols-3 gap-1.5 text-center font-mono text-[11px]">
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.uses')}</div>
					<div class="font-bold text-trs-ink">{item.uses}</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">{t('stats.price')}</div>
					<div class="font-bold text-trs-heading">
						{item.shopPrice > 0 ? `${item.shopPrice}G` : '—'}
					</div>
				</div>
				<div class="rounded border border-trs-border/70 bg-[#eee4c4]/70 px-1.5 py-1">
					<div class="text-[9px] font-bold text-trs-muted">Effect</div>
					<div class="font-bold text-trs-ink">
						{item.effectId > 0 ? `#${item.effectId}` : '—'}
					</div>
				</div>
			</div>
		{/if}

		<div class="mt-2.5 rounded-lg border border-trs-border/70 bg-trs-surface px-2.5 py-2 leading-relaxed text-trs-ink">
			<p>{loc(item.description) || '—'}</p>
			{#if taughtSkill}
				<div class="mt-2 flex items-start gap-2 border-t border-trs-border/60 pt-2">
					<span class="inline-flex shrink-0 items-center rounded border border-[#b8a567] bg-[#f6efd9] p-0.5">
						<span
							class="pixelated inline-block"
							style={skillIconStyle(taughtSkill.iconIndex, 1)}
							aria-hidden="true"
						></span>
					</span>
					<div class="min-w-0">
						<div class="text-[11px] font-bold text-trs-heading">{loc(taughtSkill.name)}</div>
						{#if taughtSkill.skill}
							<p class="text-[11px] text-trs-muted">{loc(taughtSkill.skill.description)}</p>
						{/if}
					</div>
				</div>
			{/if}
		</div>
	</div>
{/if}
