<script lang="ts">
	import { base } from '$app/paths';
	import {
		AlertTriangle,
		ArrowDown,
		BookOpen,
		HeartHandshake,
		MapPin,
		MessageSquareText,
		Quote,
		ScrollText,
		Shield,
		Sparkles,
		Swords,
		X
	} from 'lucide-svelte';
	import ChibiUnitIcon from './ChibiUnitIcon.svelte';
	import DialogueModal from './DialogueModal.svelte';
	import PortraitBox from './PortraitBox.svelte';
	import SkillBadge from './SkillBadge.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import {
		describeNonMapEncounter,
		isUnusedDialogueScene
	} from '$lib/utils/unused';
	import {
		UNIT_TYPE_LABELS,
		WEAPON_FLAG_ICONS,
		WEAPON_TYPE_LABELS,
		itemIconIndex,
		spriteIconStyle
	} from '$lib/utils/icons';
	import type {
		Character,
		CharacterDialogueRef,
		CharacterItemSlot,
		LocalizedText,
		RelationshipsData,
		TrsClass,
		TrsItem,
		TrsSkill
	} from '$lib/types';

	interface Props {
		character: Character;
		classesById?: Map<number, TrsClass>;
		itemsById?: Map<number, TrsItem>;
		skillsById?: Map<number, TrsSkill>;
		charactersById?: Map<number, Character>;
		relationships?: RelationshipsData | null;
		onSelectCharacter?: (charId: number) => void;
		onClose?: () => void;
	}

	let {
		character,
		classesById,
		itemsById,
		skillsById,
		charactersById,
		relationships = null,
		onSelectCharacter,
		onClose
	}: Props = $props();

	let localClasses = $state<Map<number, TrsClass>>(new Map());
	let localItems = $state<Map<number, TrsItem>>(new Map());
	let localSkills = $state<Map<number, TrsSkill>>(new Map());
	let localChars = $state<Map<number, Character>>(new Map());
	let localRels = $state<RelationshipsData | null>(null);

	let activePortraitIdx = $state(0);
	let selectedWeaponSlotIdx = $state(0);
	let showAllAppearances = $state(false);
	let activeTab = $state<'lore' | 'promotion' | 'growths' | 'supports' | 'appearances' | 'quotes' | 'interactions' | 'facts' | 'dialogues'>('lore');
	let activeDialogue = $state<{
		fileId: string;
		recordId?: number | null;
		title?: { en?: string; ja?: string; vi?: string };
		singleSceneOnly?: boolean;
	} | null>(null);

	let isPlayableHero = $derived(character.role === 'playable' || character.isPlayable);
	let isPortraitOnlyNpc = $derived(Boolean(character.isPortraitOnlyNpc));
	let loreFacts = $derived(character.lore?.facts ?? []);
	let interactionFacts = $derived(loreFacts.filter((f) => f.category === 'interaction'));
	let curatedFacts = $derived(loreFacts.filter((f) => f.category !== 'interaction'));

	function parseFactSegments(
		raw: string
	): Array<
		| { kind: 'text'; value: string }
		| { kind: 'char'; charId: number }
		| { kind: 'item'; itemId: number }
	> {
		const out: Array<
			| { kind: 'text'; value: string }
			| { kind: 'char'; charId: number }
			| { kind: 'item'; itemId: number }
		> = [];
		const re = /\{(char|item):(\d+)\}/g;
		let lastIdx = 0;
		let m: RegExpExecArray | null;
		while ((m = re.exec(raw)) !== null) {
			if (m.index > lastIdx) {
				out.push({ kind: 'text', value: raw.slice(lastIdx, m.index) });
			}
			if (m[1] === 'char') {
				out.push({ kind: 'char', charId: Number(m[2]) });
			} else {
				out.push({ kind: 'item', itemId: Number(m[2]) });
			}
			lastIdx = re.lastIndex;
		}
		if (lastIdx < raw.length) {
			out.push({ kind: 'text', value: raw.slice(lastIdx) });
		}
		return out;
	}

	function resolveFactPlain(raw: string, lang: 'en' | 'ja' | 'vi'): string {
		return raw.replace(/\{(char|item):(\d+)\}/g, (_m, kind: string, idStr: string) => {
			const id = Number(idStr);
			if (kind === 'char') return charMap.get(id)?.name[lang] ?? `#${id}`;
			return itemMap.get(id)?.name[lang] ?? `#${id}`;
		});
	}

	function formatFactPlainTitle(lt: LocalizedText): LocalizedText {
		return {
			en: resolveFactPlain(lt.en, 'en'),
			ja: resolveFactPlain(lt.ja, 'ja'),
			vi: resolveFactPlain(lt.vi, 'vi')
		};
	}

	$effect(() => {
		void character.id;
		activePortraitIdx = 0;
		selectedWeaponSlotIdx = 0;
		showAllAppearances = false;
		activeDialogue = null;
		activeTab = 'lore';
	});

	$effect(() => {
		if (
			isPortraitOnlyNpc &&
			activeTab !== 'lore' &&
			activeTab !== 'quotes' &&
			activeTab !== 'facts' &&
			activeTab !== 'dialogues'
		) {
			activeTab = 'lore';
		}
	});

	$effect(() => {
		let cancelled = false;
		const tasks: Promise<void>[] = [];

		if (!classesById) {
			tasks.push(
				fetchData<TrsClass[]>('classes.json').then((rows) => {
					if (!cancelled) localClasses = new Map(rows.map((r) => [r.id, r]));
				})
			);
		}
		if (!itemsById) {
			tasks.push(
				fetchData<TrsItem[]>('items.json').then((rows) => {
					if (!cancelled) localItems = new Map(rows.map((r) => [r.id, r]));
				})
			);
		}
		if (!skillsById) {
			tasks.push(
				fetchData<TrsSkill[]>('skills.json').then((rows) => {
					if (!cancelled) localSkills = new Map(rows.map((r) => [r.id, r]));
				})
			);
		}
		if (!charactersById) {
			tasks.push(
				fetchData<Character[]>('characters.json').then((rows) => {
					if (!cancelled) localChars = new Map(rows.map((r) => [r.id, r]));
				})
			);
		}
		if (!relationships) {
			tasks.push(
				fetchData<RelationshipsData>('relationships.json').then((r) => {
					if (!cancelled) localRels = r;
				})
			);
		}

		if (tasks.length > 0) {
			void Promise.allSettled(tasks);
		}
		return () => {
			cancelled = true;
		};
	});

	let clsMap = $derived(classesById ?? localClasses);
	let itemMap = $derived(itemsById ?? localItems);
	let skillMap = $derived(skillsById ?? localSkills);
	let charMap = $derived(charactersById ?? localChars);
	let relData = $derived(relationships ?? localRels);

	let portraits = $derived.by(() => {
		if (character.portraits && character.portraits.length > 0) {
			return character.portraits;
		}
		if (character.portraitPath || character.portraitId) {
			return [
				{
					id: character.portraitId ?? 'portrait',
					path: character.portraitPath ?? '',
					label: { en: 'Default', ja: '通常', vi: 'Mặc định' },
					source: 'EM1'
				}
			];
		}
		return [];
	});

	let activePortrait = $derived(portraits[activePortraitIdx] ?? portraits[0] ?? null);
	let activePortraitPath = $derived(activePortrait?.path ?? character.portraitPath ?? '');
	let isTransparentPortrait = $derived(
		activePortraitPath.includes('portraits/EF') ||
			(activePortraitPath.includes('portraits_bf/BF') &&
				(() => {
					const m = activePortraitPath.match(/BF(\d+)/);
					if (!m) return false;
					const n = Number(m[1]);
					return n < 501 || n > 652;
				})())
	);

	function weaponIndicesFor(c: TrsClass | null): number[] {
		if (!c?.weaponFlags) return [];
		return c.weaponFlags
			.map((flag, idx) => (flag ? idx : -1))
			.filter((idx) => idx >= 0 && idx < WEAPON_TYPE_LABELS.length);
	}

	let cls = $derived(character.defaultClassId ? clsMap.get(character.defaultClassId) ?? null : null);

	function normalizeSlots(list: Array<number | CharacterItemSlot> | undefined): CharacterItemSlot[] {
		if (!list) return [];
		return list.map((entry) =>
			typeof entry === 'number' ? { itemId: entry, uses: 0 } : entry
		);
	}

	let weaponSlots = $derived(normalizeSlots(character.startingWeapons));
	let itemSlots = $derived(normalizeSlots(character.startingItems));
	let allGearSlots = $derived([...weaponSlots, ...itemSlots]);

	let equippedSlot = $derived(weaponSlots[selectedWeaponSlotIdx] ?? weaponSlots[0] ?? null);
	let equippedWeapon = $derived(equippedSlot ? itemMap.get(equippedSlot.itemId) ?? null : null);

	let bs = $derived(character.baseStats ?? null);

	let combatStats = $derived.by(() => {
		if (!bs) return null;
		const w = equippedWeapon;
		const isMagic = w ? w.type >= 4 && w.type <= 8 : false;
		const atkBase = isMagic ? bs.mag : bs.str;
		const attack = w ? atkBase + w.atk : atkBase;
		const range = w
			? w.minRange === w.maxRange
				? `${w.minRange}`
				: `${w.minRange}–${w.maxRange}`
			: '—';
		const hit = w ? w.hit + bs.skl * 2 + bs.luk : bs.skl * 2 + bs.luk;
		const avoid = bs.agi * 2 + bs.luk;
		const crit = w ? w.crit + Math.floor(bs.skl / 2) : Math.floor(bs.skl / 2);
		const critEva = bs.luk;
		const as = w ? Math.max(0, bs.agi - w.weight) : bs.agi;
		return {
			attack,
			range,
			hit: `${hit}/${avoid}`,
			critical: `${crit}/${critEva}`,
			defense: `${bs.def}(${bs.mag})`,
			as
		};
	});

	let mergedSkillIds = $derived.by(() => {
		const seen = new Set<number>();
		for (const sid of character.innateSkillIds ?? []) seen.add(sid);
		for (const sid of cls?.skillIds ?? []) seen.add(sid);
		return [...seen];
	});

	let sortedConditionalSkills = $derived(
		[...(character.conditionalSkills ?? [])].sort((a, b) => a.level - b.level)
	);

	let weaponCapsIndices = $derived.by(() => {
		if (!cls?.weaponFlags) return [];
		return cls.weaponFlags
			.map((flag, idx) => (flag ? idx : -1))
			.filter((idx) => idx >= 0 && idx < WEAPON_TYPE_LABELS.length);
	});

	let unitTypeIndices = $derived.by(() => {
		if (!cls?.unitTypeFlags) return [];
		return cls.unitTypeFlags
			.map((flag, idx) => (flag ? idx : -1))
			.filter((idx) => idx >= 0 && idx < UNIT_TYPE_LABELS.length);
	});

	let incomingSupports = $derived.by(() => {
		if (!relData) return [];
		return relData.edges.filter((e) => e.targetId === character.id);
	});

	let outgoingSupports = $derived.by(() => {
		if (!relData) return [];
		return relData.edges.filter((e) => e.supporterId === character.id);
	});

	let promoSkills = $derived(isPlayableHero ? (character.promotionSkills ?? []) : []);

	let promoSkillGroups = $derived.by(() => {
		const map = new Map<
			number,
			{ classId: number; className: { en: string; ja: string; vi: string }; skills: typeof promoSkills }
		>();
		for (const ps of promoSkills) {
			let group = map.get(ps.classId);
			if (!group) {
				group = { classId: ps.classId, className: ps.className, skills: [] };
				map.set(ps.classId, group);
			}
			group.skills.push(ps);
		}
		return [...map.values()];
	});

	function classMapSpriteFor(c: TrsClass | null | undefined): string | null {
		if (!c) return null;
		if (character.isFemale && c.altMapSpritePath) return c.altMapSpritePath;
		return c.mapSpritePath ?? null;
	}

	let baseMapSpritePath = $derived(character.mapSpritePath ?? classMapSpriteFor(cls));

	function formatRelationLabel(rel: string | undefined): string {
		if (!rel) return '';
		const key = `rel.type.${rel.toLowerCase()}`;
		const translated = t(key);
		if (translated !== key) return translated;
		return rel.charAt(0).toUpperCase() + rel.slice(1);
	}

	function relationBadgeClass(rel: string | undefined): string {
		switch ((rel ?? '').toLowerCase()) {
			case 'lover':
				return 'border-rose-700/35 bg-rose-100 text-rose-900';
			case 'sibling':
			case 'family':
				return 'border-amber-700/40 bg-amber-100 text-amber-900';
			case 'retainer':
				return 'border-indigo-700/35 bg-indigo-100 text-indigo-900';
			case 'comrade':
				return 'border-emerald-700/35 bg-emerald-100 text-emerald-900';
			case 'rival':
				return 'border-orange-700/40 bg-orange-100 text-orange-900';
			default:
				return 'border-[#b8a567] bg-[#eee4c4] text-[#6e440c]';
		}
	}

	let dialogueRefs = $derived(character.dialogueRefs ?? []);
	let notableQuotes = $derived(character.lore?.notableQuotes ?? []);
	let allDialoguesUnused = $derived(
		dialogueRefs.length > 0 &&
			dialogueRefs.every((d) => isUnusedDialogueScene(d.fileId, d.recordId))
	);

	function describeDialogueTrigger(fileId: string, recordId?: number | null): LocalizedText | null {
		if (isUnusedDialogueScene(fileId, recordId)) return null;
		if (fileId.startsWith('MG1_GEVMSG')) {
			return { en: 'World Map Interlude', ja: '幕間イベント', vi: 'Sự kiện Bản đồ' };
		}
		if (fileId.startsWith('MB1_DMESPL')) {
			return { en: 'Death Quote', ja: '死亡時台詞', vi: 'Thoại tử trận' };
		}
		if (
			fileId === 'MB1_MB129' ||
			(fileId === 'MB1_MB32' && (recordId ?? 0) <= 2) ||
			(fileId === 'MB1_MB17' && [5, 6, 8].includes(recordId ?? -1)) ||
			(fileId === 'MB1_MB136' && [1, 2, 3, 4].includes(recordId ?? -1)) ||
			(fileId === 'MB1_MB15' && [7, 8].includes(recordId ?? -1))
		) {
			return { en: 'House Visit', ja: '民家訪問', vi: 'Thăm nhà' };
		}
		return null;
	}
	let allAppearancesUnreferenced = $derived(
		character.appearances.length > 0 &&
			character.appearances.every(
				(a) => !a.mapId && describeNonMapEncounter(a.file).isUnreferenced
			)
	);

	let roleBadge = $derived.by(() => {
		const r = character.role ?? (character.isPlayable ? 'playable' : 'npc');
		if (r === 'playable') {
			return { label: t('status.role.playable'), cls: 'bg-[#eff8f3] text-[#1d754e] border-[#1d754e]/40' };
		}
		if (character.rosterGroup === 'trial') {
			return { label: t('status.role.trial'), cls: 'bg-indigo-50 text-indigo-900 border-indigo-700/35' };
		}
		if (r === 'boss') {
			return { label: t('status.role.boss'), cls: 'bg-[#fdf2f0] text-[#9e2a2b] border-[#9e2a2b]/40' };
		}
		return { label: t('status.role.npc'), cls: 'bg-trs-surface-alt text-trs-muted border-trs-border' };
	});

	let tone = $derived<'gold' | 'boss' | 'ally'>(
		character.role === 'boss' ? 'boss' : character.isPlayable ? 'ally' : 'gold'
	);

	let primaryTitle = $derived(
		character.titles && character.titles.length > 0 ? loc(character.titles[0]) : ''
	);

	let hpMax = $derived(character.maxHpCap ?? cls?.maxHpCap ?? 60);
	let luckCap = $derived(character.luckCap ?? cls?.luckCap ?? 30);
	let movCap = $derived(character.movCap ?? cls?.movCap ?? 12);

	const growthRows = $derived(
		character.growths
			? [
					{ key: 'hp', label: t('stats.hp'), val: character.growths.hp },
					{ key: 'str', label: t('stats.str'), val: character.growths.str },
					{ key: 'mag', label: t('stats.mag'), val: character.growths.mag },
					{ key: 'skl', label: t('stats.skl'), val: character.growths.skl },
					{ key: 'agi', label: t('stats.agi'), val: character.growths.agi },
					{ key: 'luk', label: t('stats.luk'), val: character.growths.luk },
					{ key: 'def', label: t('stats.def'), val: character.growths.def },
					{ key: 'wlv', label: t('stats.wlv'), val: character.growths.wlv },
					{ key: 'mov', label: t('stats.mov'), val: character.growths.mov }
				]
			: []
	);
</script>

<div class="space-y-3" data-lang={i18n.lang}>
	{#if onClose}
		<!-- Dedicated Modal Bar ABOVE the Scroll Frame so Close NEVER overlaps Weapon Icon -->
		<div
			class="flex items-center justify-between gap-2 rounded-md border-2 border-[#2c2010] bg-gradient-to-b from-[#e6dcba] to-[#d6c797] px-3 py-1.5 shadow-xs"
		>
			<div class="flex min-w-0 items-center gap-2">
				<span class="font-display truncate text-sm font-bold text-[#2b1e10]">
					{loc(character.name)}
				</span>
				<span class="font-mono text-xs font-semibold text-[#5f4b32]">#{character.id}</span>
			</div>
			<button
				type="button"
				onclick={onClose}
				aria-label={t('app.close')}
				class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#f6efd9] px-2.5 py-0.5 text-xs font-bold text-[#2b1e10] shadow-xs transition hover:border-[#9e2a2b] hover:text-[#9e2a2b]"
			>
				<X class="size-3.5" />
				<span>{t('app.close')}</span>
			</button>
		</div>
	{/if}

	<!-- TOP PS1 SCROLL FRAME -->
	<div class="trs-scroll-frame relative p-3 sm:p-4">
		<div class="grid grid-cols-1 items-center gap-3 md:grid-cols-12">
			<!-- Left: Title, Gender + Name, Healthy 100% HP Bar or Story NPC Identity -->
			<div class="trs-scroll-inset flex flex-col justify-between gap-2 p-3 md:col-span-5">
				<div class="space-y-1">
					<div class="flex flex-wrap items-center justify-between gap-2">
						<span class="font-display text-xs font-semibold tracking-wide text-trs-muted">
							{#if isPortraitOnlyNpc}
								{loc({ en: 'Story NPC', ja: 'ストーリーNPC', vi: 'NPC Cốt truyện' })}
							{:else}
								{primaryTitle || `#${character.id}`}
							{/if}
						</span>
						<span class="rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase {roleBadge.cls}">
							{roleBadge.label}
						</span>
					</div>

					<div class="flex items-center gap-2">
						<span
							class="inline-flex size-6 shrink-0 items-center justify-center rounded border border-[#8f7a3e] bg-[#eee4c4] text-xs font-bold {character.isFemale
								? 'text-[#9e2a2b]'
								: 'text-[#26497a]'}"
							title={character.isFemale ? 'Female' : 'Male'}
						>
							{character.isFemale ? '♀' : '♂'}
						</span>
						<h2 class="font-display truncate text-xl font-bold text-[#2b1e10]">
							{loc(character.name)}
						</h2>
					</div>
				</div>

				{#if isPortraitOnlyNpc}
					<div class="space-y-1.5">
						{#if character.lore?.roleSummary}
							<p class="text-xs leading-snug font-semibold text-[#2b1e10]">
								{loc(character.lore.roleSummary)}
							</p>
						{/if}
						<div class="flex flex-wrap items-center justify-between gap-2 border-t border-[#d8c8a0] pt-1.5">
							<span class="font-display text-xs font-bold text-[#6e440c]">
								{character.lore?.origin ? loc(character.lore.origin) : '—'}
							</span>
							<span class="font-mono text-xs font-bold text-[#2b1e10]">
								{dialogueRefs.length} {loc({ en: 'Scenes', ja: 'シーン', vi: 'Cảnh' })}
							</span>
						</div>
					</div>
				{:else}
					<!-- Full Healthy Green PS1 HP Bar -->
					<div class="space-y-1">
						<div class="flex items-center gap-2">
							<span class="font-display text-xs font-bold tracking-wider text-trs-heading">
								{t('status.hp')}
							</span>
							<div class="trs-hp-track flex-1">
								<div class="trs-hp-fill" style="width: {bs ? '100%' : '0%'}"></div>
							</div>
							<span class="font-mono text-sm font-bold text-[#2b1e10]">
								{bs ? bs.hp : '—'}
							</span>
						</div>
					</div>

					<div class="flex flex-wrap items-baseline justify-between gap-2 border-t border-[#d8c8a0] pt-1.5">
						<span class="font-display text-sm font-bold text-[#6e440c]">
							{cls ? loc(cls.name) : '—'}
						</span>
						<div class="flex items-center gap-3 font-mono text-xs font-bold text-[#2b1e10]">
							<span>{t('status.lv')} {character.baseLevel ?? '—'}</span>
							<span>{t('status.mv')} {bs?.mov ?? cls?.mov ?? '—'}</span>
						</div>
					</div>
				{/if}
			</div>

			<!-- Center: Crisp 128x128 Portrait + Variant Switcher -->
			<div class="flex flex-col items-center justify-center gap-2 md:col-span-3">
				<PortraitBox
					portraitId={activePortrait?.id ?? character.portraitId}
					portraitPath={activePortrait?.path ?? character.portraitPath}
					alt={loc(character.name)}
					size="ps1"
					{tone}
					rounded={false}
					transparentBg={isTransparentPortrait}
				/>
				{#if portraits.length > 1}
					<div class="flex flex-wrap items-center justify-center gap-1" aria-label={t('status.portraits')}>
						{#each portraits as pv, idx (pv.id + idx)}
							<button
								type="button"
								onclick={() => (activePortraitIdx = idx)}
								class="rounded border px-2 py-0.5 text-[11px] font-semibold transition {idx ===
								activePortraitIdx
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-[#b8a567] bg-[#f6efd9] text-[#5f4b32] hover:border-[#6e440c]'}"
							>
								{loc(pv.label)}
							</button>
						{/each}
					</div>
				{/if}
			</div>

			<!-- Right: Combat Stats + Equipped Weapon Pixel Icon (or Story NPC Summary) -->
			<div class="trs-scroll-inset flex items-start justify-between gap-2 p-3 md:col-span-4">
				{#if isPortraitOnlyNpc}
					<div class="flex w-full flex-col justify-between gap-2 text-xs">
						<div class="font-display font-bold tracking-wide text-[#6e440c] uppercase">
							{loc({
								en: 'Non-Combat Story Character',
								ja: '非戦闘ストーリーNPC',
								vi: 'Nhân vật Cốt truyện (Phi chiến đấu)'
							})}
						</div>
						<dl class="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
							<dt class="font-semibold text-trs-muted">
								{loc({ en: 'Portraits', ja: '顔グラID', vi: 'Mã chân dung' })}
							</dt>
							<dd class="text-right font-mono font-bold text-[#2b1e10]">
								{portraits.map((p) => p.id).join(' / ') || '—'}
							</dd>
							<dt class="font-semibold text-trs-muted">
								{loc({ en: 'Dialogues', ja: '会話シーン', vi: 'Số hội thoại' })}
							</dt>
							<dd class="text-right font-mono font-bold text-[#2b1e10]">
								{dialogueRefs.length}
							</dd>
						</dl>
						<p class="border-t border-[#d8c8a0] pt-1.5 text-[11px] leading-snug text-trs-muted">
							{loc({
								en: 'Appears in story cutscenes and town/interlude events rather than tactical map deployment rosters.',
								ja: '戦闘マップの出撃データには含まれず、物語イベントや拠点会話に登場する重要キャラクターです。',
								vi: 'Nhân vật này không tham gia đội hình chiến đấu trên bản đồ mà chỉ xuất hiện trong các sự kiện và hội thoại cốt truyện.'
							})}
						</p>
					</div>
				{:else}
					<dl class="grid flex-1 grid-cols-[auto_1fr] gap-x-4 gap-y-0.5 text-sm">
						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.attack')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.attack : '—'}
						</dd>

						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.range')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.range : '—'}
						</dd>

						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.hit')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.hit : '—'}
						</dd>

						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.critical')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.critical : '—'}
						</dd>

						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.defense')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.defense : '—'}
						</dd>

						<dt class="font-display text-xs font-semibold text-trs-muted">{t('status.as')}</dt>
						<dd class="font-mono text-right font-bold text-[#2b1e10]">
							{combatStats ? combatStats.as : '—'}
						</dd>
					</dl>

					<div class="flex flex-col items-center gap-1 pt-0.5">
						{#if equippedWeapon}
							<div
								title={loc(equippedWeapon.name)}
								class="flex size-10 items-center justify-center rounded border border-[#b8a567] bg-[#eee4c4] shadow-inner"
							>
								<span
									class="pixelated inline-block shrink-0"
									style={spriteIconStyle(itemIconIndex(equippedWeapon), 2)}
								></span>
							</div>
							<span class="max-w-18 truncate text-center text-[10px] font-semibold text-trs-muted">
								{loc(equippedWeapon.name)}
							</span>
						{:else}
							<div
								class="flex size-10 items-center justify-center rounded border border-dashed border-[#b8a567] bg-[#eee4c4] text-trs-muted/50"
							>
								<Swords class="size-4" />
							</div>
						{/if}
					</div>
				{/if}
			</div>
		</div>
	</div>

	<!-- BOTTOM PS1 SCROLL FRAME -->
	<div class="trs-scroll-frame p-3 sm:p-4">
		<div class="grid grid-cols-1 gap-3 lg:grid-cols-12">
			{#if !isPortraitOnlyNpc}
				<!-- Left Column: 2x4 Core Stats + Type / Weapons / Innate & Level-Up Skills -->
				<div class="trs-scroll-inset flex flex-col gap-3 p-3.5 lg:col-span-6">
				{#if bs}
					<div class="space-y-1.5">
						<div class="grid grid-cols-2 gap-x-6 gap-y-1.5 text-sm">
							<div class="space-y-1.5">
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.strength')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.str}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.str}</span>{/if}
									</span>
								</div>
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.skill')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.skl}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.skl}</span>{/if}
									</span>
								</div>
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.speed')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.agi}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.agi}</span>{/if}
									</span>
								</div>
								<div class="flex items-center justify-between">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.defense')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.def}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.def}</span>{/if}
									</span>
								</div>
							</div>

							<div class="space-y-1.5">
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.magic')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.mag}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.mag}</span>{/if}
									</span>
								</div>
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.luck')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.luk}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{luckCap}</span>
									</span>
								</div>
								<div class="flex items-center justify-between border-b border-[#dfd1ad] pb-0.5">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.mastery')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.wlv}{#if cls}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{cls.caps.wlv}</span>{/if}
									</span>
								</div>
								<div class="flex items-center justify-between">
									<span class="font-display text-xs font-semibold text-trs-heading">{t('status.move')}</span>
									<span class="font-mono font-bold text-[#2b1e10]">
										{bs.mov}<span class="ml-1 text-[10px] font-normal text-trs-muted">/{movCap}</span>
									</span>
								</div>
							</div>
						</div>
						<p class="text-[10px] text-trs-muted">{t('status.capsNote')}</p>
					</div>
				{:else}
					<p class="py-4 text-center text-xs text-trs-muted">
						No active UDATA deployment record; see Growths or Dialogues.
					</p>
				{/if}

				<div class="trs-ornament-divider" aria-hidden="true">❖ ✦ ❖</div>

				<!-- Type, Class Chibi, Weapons, Skills & Starting Gear -->
				<div class="space-y-2.5 text-xs">
					<div class="flex flex-wrap items-center gap-2">
						<span class="font-display w-24 shrink-0 font-bold text-trs-heading">{t('status.type')}</span>
						{#if unitTypeIndices.length > 0}
							<div class="flex flex-wrap gap-1">
								{#each unitTypeIndices as uidx}
									<span
										class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 font-semibold text-[#2b1e10]"
									>
										<Shield class="size-3 text-[#6e440c]" />
										{loc(UNIT_TYPE_LABELS[uidx])}
									</span>
								{/each}
							</div>
						{:else}
							<span class="text-trs-muted">—</span>
						{/if}
					</div>

					<div class="flex flex-wrap items-center gap-2">
						<span class="font-display w-24 shrink-0 font-bold text-trs-heading">{t('status.classUnit')}</span>
						<div class="flex min-w-0 items-center gap-2.5">
							<ChibiUnitIcon
								path={baseMapSpritePath}
								metaPath={character.mapSpriteMetaPath ?? null}
								alt={cls ? loc(cls.name) : loc(character.name)}
								size={56}
								animate={true}
							/>
							<span class="font-display text-xs font-bold text-[#6e440c]">
								{cls ? loc(cls.name) : '—'}
							</span>
						</div>
					</div>

					<div class="flex flex-wrap items-center gap-2">
						<span class="font-display w-24 shrink-0 font-bold text-trs-heading">{t('status.weapons')}</span>
						{#if weaponCapsIndices.length > 0}
							<div class="flex flex-wrap gap-1.5">
								{#each weaponCapsIndices as widx}
									<span
										title={loc(WEAPON_TYPE_LABELS[widx])}
										class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 font-semibold text-[#2b1e10]"
									>
										<span
											class="pixelated inline-block shrink-0"
											style={spriteIconStyle(WEAPON_FLAG_ICONS[widx] ?? 0, 1)}
										></span>
										<span>{loc(WEAPON_TYPE_LABELS[widx])}</span>
									</span>
								{/each}
							</div>
						{:else}
							<span class="text-trs-muted">—</span>
						{/if}
					</div>

					<div class="flex flex-wrap items-start gap-2">
						<span class="font-display w-24 shrink-0 pt-0.5 font-bold text-trs-heading">
							{t('status.innateSkills')}
						</span>
						{#if mergedSkillIds.length > 0}
							<div class="flex flex-1 flex-wrap gap-1.5">
								{#each mergedSkillIds as sid (sid)}
									<SkillBadge skill={skillMap.get(sid) ?? null} skillId={sid} />
								{/each}
							</div>
						{:else}
							<span class="pt-0.5 text-trs-muted">{t('status.noSkills')}</span>
						{/if}
					</div>

					{#if sortedConditionalSkills.length > 0}
						<div class="flex flex-wrap items-start gap-2">
							<span class="font-display w-24 shrink-0 pt-0.5 font-bold text-trs-heading">
								{t('status.learnableSkills')}
							</span>
							<div class="flex flex-1 flex-wrap gap-1.5">
								{#each sortedConditionalSkills as cs (cs.skillId + '-' + cs.level + '-' + cs.requiredClassId)}
									<SkillBadge
										skill={skillMap.get(cs.skillId) ?? null}
										skillId={cs.skillId}
										learnLevel={cs.level}
										requiredClass={cs.requiredClassId ? clsMap.get(cs.requiredClassId) ?? null : null}
										requiredClassId={cs.requiredClassId || null}
									/>
								{/each}
							</div>
						</div>
					{/if}

					{#if promoSkills.length > 0}
						<div class="flex flex-wrap items-start gap-2">
							<span class="font-display w-24 shrink-0 pt-0.5 font-bold text-trs-heading">
								{t('status.promotionSkills')}
							</span>
							<div class="flex flex-1 flex-wrap gap-1.5">
								{#each promoSkills as ps (ps.classId + '-' + ps.skillId + '-' + (ps.level ?? 'innate'))}
									<SkillBadge
										skill={skillMap.get(ps.skillId) ?? null}
										skillId={ps.skillId}
										learnLevel={ps.level}
										requiredClass={clsMap.get(ps.classId) ?? null}
										requiredClassId={ps.classId}
									/>
								{/each}
							</div>
						</div>
					{/if}
				</div>

				<div class="trs-ornament-divider" aria-hidden="true">❖ ✦ ❖</div>

				<div>
					<div class="font-display mb-1.5 text-xs font-bold tracking-wide text-trs-heading uppercase">
						{t('status.inventory')}
					</div>
					{#if allGearSlots.length > 0}
						<div class="space-y-1">
							{#each allGearSlots as slot, idx (slot.itemId + '-' + idx)}
								{@const item = itemMap.get(slot.itemId)}
								{@const isWeaponSlot = idx < weaponSlots.length}
								<button
									type="button"
									disabled={!isWeaponSlot}
									onclick={() => {
										if (isWeaponSlot) selectedWeaponSlotIdx = idx;
									}}
									class="flex w-full items-center justify-between gap-2 rounded border px-2 py-1 text-left text-sm transition {isWeaponSlot &&
									selectedWeaponSlotIdx === idx
										? 'border-[#c89a3c] bg-[#f7eccd]'
										: 'border-transparent hover:border-[#b8a567] hover:bg-[#faf4e2]'}"
								>
									<span class="flex min-w-0 items-center gap-2">
										{#if item}
											<span
												class="pixelated inline-block shrink-0"
												style={spriteIconStyle(itemIconIndex(item), 1.5)}
											></span>
										{/if}
										<span class="truncate font-semibold text-[#2b1e10]">
											{item ? loc(item.name) : `Item #${slot.itemId}`}
										</span>
										{#if slot.dropFlag}
											<span
												class="rounded bg-[#eff8f3] px-1.5 py-0.5 text-[10px] font-bold text-[#1d754e]"
											>
												Drop
											</span>
										{/if}
									</span>
									<span class="font-mono text-xs font-bold text-trs-muted">
										{slot.uses || item?.uses || '—'}
									</span>
								</button>
							{/each}
						</div>
					{:else}
						<p class="py-1 text-xs text-trs-muted">{t('status.noItems')}</p>
					{/if}
				</div>
			</div>
			{/if}

			<!-- Right Column: Purposeful Detail Tabs -->
			<div class="trs-scroll-inset flex flex-col gap-3 p-3.5 {isPortraitOnlyNpc ? 'lg:col-span-12' : 'lg:col-span-6'}">
				<!-- Purposeful Detail Sub-tabs -->
				<div class="flex flex-wrap gap-1 border-b border-[#b8a567] pb-1.5">
					<button
						type="button"
						onclick={() => (activeTab = 'lore')}
						class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'lore'
							? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
							: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
					>
						{t('status.tab.lore')}
					</button>
					{#if !isPortraitOnlyNpc}
						{#if isPlayableHero}
							<button
								type="button"
								onclick={() => (activeTab = 'promotion')}
								class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'promotion'
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
							>
								{t('status.tab.promotion')}
							</button>
						{:else}
							<button
								type="button"
								onclick={() => (activeTab = 'appearances')}
								class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'appearances'
									? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
									: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
							>
								{t('status.tab.encounters')} ({character.appearances.length})
							</button>
						{/if}

						<button
							type="button"
							onclick={() => (activeTab = 'growths')}
							class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'growths'
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
						>
							{t('status.tab.growthsSkills')}
						</button>
						<button
							type="button"
							onclick={() => (activeTab = 'supports')}
							class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'supports'
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
						>
							{t('status.tab.supports')} ({incomingSupports.length + outgoingSupports.length})
						</button>
					{/if}
					{#if notableQuotes.length > 0}
						<button
							type="button"
							onclick={() => (activeTab = 'quotes')}
							class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'quotes'
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
						>
							{t('status.tab.quotes')} ({notableQuotes.length})
						</button>
					{/if}
					{#if interactionFacts.length > 0}
						<button
							type="button"
							onclick={() => (activeTab = 'interactions')}
							class="inline-flex items-center gap-1 rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'interactions'
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
						>
							<Swords class="size-3" aria-hidden="true" />
							<span>{loc({ en: 'Interactions', ja: '戦闘イベント', vi: 'Tương tác' })} ({interactionFacts.length})</span>
						</button>
					{/if}
					{#if curatedFacts.length > 0}
						<button
							type="button"
							onclick={() => (activeTab = 'facts')}
							class="inline-flex items-center gap-1 rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'facts'
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
						>
							<Sparkles class="size-3" aria-hidden="true" />
							<span>{loc({ en: 'Facts', ja: '豆知識', vi: 'Sự thật' })} ({curatedFacts.length})</span>
						</button>
					{/if}
					<button
						type="button"
						onclick={() => (activeTab = 'dialogues')}
						class="rounded border px-2 py-1 text-xs font-bold transition {activeTab === 'dialogues'
							? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
							: 'border-transparent text-trs-muted hover:bg-[#eee4c4] hover:text-trs-ink'}"
					>
						{t('status.tab.dialogues')} ({dialogueRefs.length})
					</button>
				</div>

				<div class="min-h-40 text-xs">
					{#if activeTab === 'lore'}
						{@const lore = character.lore}
						<div class="space-y-2.5">
							<!-- Identity Banner -->
							<div class="rounded-md border border-[#b8a567] bg-[#f6efd9] p-2.5">
								<div class="flex flex-wrap items-center gap-1.5">
									{#if primaryTitle}
										<span class="rounded border border-[#c89a3c] bg-[#fdf8e7] px-2 py-0.5 font-display text-[11px] font-bold text-[#6e440c]">
											{primaryTitle}
										</span>
									{/if}
									{#if lore?.origin}
										<span class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 text-[11px] font-semibold text-[#2b1e10]">
											<Shield class="size-3 text-[#6e440c]" aria-hidden="true" />
											<span>{loc(lore.origin)}</span>
										</span>
									{/if}
								</div>
								{#if lore?.roleSummary}
									<p class="mt-1.5 text-xs font-semibold leading-snug text-[#2b1e10]">
										{loc(lore.roleSummary)}
									</p>
								{/if}
							</div>

							<!-- Join Chapter Card -->
							{#if character.joinInfo}
								<div class="flex flex-wrap items-center justify-between gap-2 rounded-md border border-[#b8a567] bg-[#f6efd9] px-3 py-2">
									<div class="min-w-0 flex-1">
										<span class="font-bold text-trs-heading">{t('status.joinChapter')}:</span>
										<span class="ml-1 text-[#2b1e10]">{loc(character.joinInfo.text)}</span>
									</div>
									<div class="flex shrink-0 items-center gap-1.5">
										{#if character.joinInfo.chapterId}
											<a
												href="{base}/walkthrough/?chapter={encodeURIComponent(character.joinInfo.chapterId)}"
												class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#eee4c4] px-2 py-0.5 text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
											>
												<BookOpen class="size-3" />
												<span>{t('nav.walkthrough')}</span>
											</a>
										{/if}
										{#if character.joinInfo.mapId}
											<a
												href="{base}/maps/?id={encodeURIComponent(character.joinInfo.mapId)}"
												class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#eee4c4] px-2 py-0.5 text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
											>
												<MapPin class="size-3" />
												<span>{character.joinInfo.mapId}</span>
											</a>
										{/if}
									</div>
								</div>
							{/if}

							<!-- Biography Card -->
							{#if lore?.biography}
								<div class="rounded-md border border-[#d5c59b] bg-[#faf4e2] p-2.5">
									<div class="mb-1 flex items-center gap-1.5 font-display text-[11px] font-bold tracking-wide text-trs-heading uppercase">
										<ScrollText class="size-3.5 text-[#6e440c]" aria-hidden="true" />
										<span>{t('status.loreBiography')}</span>
									</div>
									<p class="text-xs leading-relaxed text-[#2b1e10]">
										{loc(lore.biography)}
									</p>
								</div>
							{/if}

							<!-- Campaign Role Card -->
							{#if lore?.storyArc}
								<div class="rounded-md border border-[#d5c59b] bg-[#f6efd9] p-2.5">
									<div class="mb-1 font-display text-[11px] font-bold tracking-wide text-trs-heading uppercase">
										{t('status.loreStoryArc')}
									</div>
									<p class="text-xs leading-relaxed text-[#2b1e10]">
										{loc(lore.storyArc)}
									</p>
								</div>
							{/if}

							<!-- Epilogue & Fate Card -->
							{#if lore?.endingNote}
								<div class="rounded-md border border-[#c89a3c]/70 bg-[#fdf8e7] p-2.5">
									<div class="mb-1 font-display text-[11px] font-bold tracking-wide text-[#6e440c] uppercase">
										{t('status.loreEnding')}
									</div>
									<p class="text-xs leading-relaxed text-[#2b1e10]">
										{loc(lore.endingNote)}
									</p>
								</div>
							{/if}
						</div>
					{:else if activeTab === 'promotion' && isPlayableHero}
						<div class="space-y-3">
							<!-- Vertical Class Progression Timeline -->
							<div class="rounded-lg border border-[#b8a567] bg-[#f6efd9] p-3">
								<div class="flex flex-col items-stretch">
									<!-- Step 0: Base Class Card -->
									<div class="flex items-center gap-3 rounded-md border border-[#b8a567] bg-[#faf4e2] p-2.5 shadow-2xs">
										<ChibiUnitIcon
											path={baseMapSpritePath}
											metaPath={character.mapSpriteMetaPath ?? null}
											alt={cls ? loc(cls.name) : loc(character.name)}
											size={52}
											animate={true}
										/>
										<div class="min-w-0 flex-1">
											<div class="flex flex-wrap items-center justify-between gap-2">
												<span class="font-display text-sm font-bold text-[#2b1e10]">
													{cls ? loc(cls.name) : '—'}
												</span>
												<span class="rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 font-mono text-[10px] font-bold text-[#6e440c]">
													{t('status.lv')} {character.baseLevel ?? 1}
												</span>
											</div>
											{#if weaponCapsIndices.length > 0}
												<div class="mt-1 flex flex-wrap gap-1">
													{#each weaponCapsIndices as widx}
														<span class="inline-flex items-center gap-1 rounded border border-[#d6c797] bg-[#f6efd9] px-1.5 py-0.5 text-[10px] font-semibold text-[#5f4b32]">
															<span
																class="pixelated inline-block shrink-0"
																style={spriteIconStyle(WEAPON_FLAG_ICONS[widx] ?? 0, 1)}
															></span>
															<span>{loc(WEAPON_TYPE_LABELS[widx])}</span>
														</span>
													{/each}
												</div>
											{/if}
										</div>
									</div>

									{#if character.promotion && character.promotion.steps.length > 0}
										{#each character.promotion.steps as step, sidx (sidx)}
											{@const promoItem = step.itemId ? itemMap.get(step.itemId) ?? null : null}
											{@const targetCls = step.targetClassId ? clsMap.get(step.targetClassId) ?? null : null}
											{@const targetWeapons = weaponIndicesFor(targetCls)}

											<!-- Vertical Connector with Inline Promotion Requirement -->
											<div class="flex flex-col items-center">
												<div class="h-2.5 w-0.5 bg-[#b8a567]"></div>
												<div class="flex flex-wrap items-center justify-center gap-2 rounded-full border border-[#c89a3c] bg-[#fdf8e7] px-3 py-1 shadow-2xs">
													<ArrowDown class="size-3.5 shrink-0 text-[#9c721f]" aria-hidden="true" />
													{#if step.method === 'item' && promoItem}
														{#if promoItem.artworkPath}
															<img
																src={assetUrl(promoItem.artworkPath)}
																alt={loc(promoItem.name)}
																class="pixelated size-8 shrink-0 object-contain"
															/>
														{:else}
															<span
																class="pixelated inline-block shrink-0"
																style={spriteIconStyle(itemIconIndex(promoItem), 1.5)}
															></span>
														{/if}
														<span class="text-xs font-bold text-[#6e440c]">
															{loc(promoItem.name)}
														</span>
													{:else}
														<span class="text-xs font-bold text-[#6e440c]">
															{t('status.storyPromotion')}
														</span>
													{/if}
													{#if step.minLevel}
														<span class="rounded border border-[#b8a567] bg-[#eee4c4] px-1.5 py-0.5 font-mono text-[10px] font-bold text-[#2b1e10]">
															Lv {step.minLevel}+
														</span>
													{/if}
												</div>
												<div class="h-2.5 w-0.5 bg-[#b8a567]"></div>
											</div>

											<!-- Promoted Class Card -->
											<div class="flex items-center gap-3 rounded-md border border-[#c89a3c] bg-[#fdf8e7] p-2.5 shadow-2xs">
												<ChibiUnitIcon
													path={step.mapSpritePath ?? classMapSpriteFor(targetCls)}
													metaPath={step.mapSpriteMetaPath ?? null}
													alt={loc(step.targetClassName)}
													size={52}
													animate={true}
													class="border-[#c89a3c]"
												/>
												<div class="min-w-0 flex-1">
													<div class="font-display text-sm font-bold text-[#6e440c]">
														{loc(step.targetClassName)}
													</div>
													{#if loc(step.note)}
														<p class="mt-0.5 text-[11px] leading-snug text-[#5f4b32]">
															{loc(step.note)}
														</p>
													{/if}
													{#if targetWeapons.length > 0}
														<div class="mt-1 flex flex-wrap gap-1">
															{#each targetWeapons as widx}
																<span class="inline-flex items-center gap-1 rounded border border-[#d6c797] bg-[#f6efd9] px-1.5 py-0.5 text-[10px] font-semibold text-[#5f4b32]">
																	<span
																		class="pixelated inline-block shrink-0"
																		style={spriteIconStyle(WEAPON_FLAG_ICONS[widx] ?? 0, 1)}
																	></span>
																	<span>{loc(WEAPON_TYPE_LABELS[widx])}</span>
																</span>
															{/each}
														</div>
													{/if}
												</div>
											</div>
										{/each}
									{:else}
										<div class="mt-2 rounded border border-[#d6c797] bg-[#eee4c4]/75 px-3 py-1.5 text-center text-[11px] font-semibold text-[#5f4b32]">
											{character.promotion ? loc(character.promotion.summary) : t('status.prepromoted')}
										</div>
									{/if}
								</div>
							</div>

							<!-- Class Stat Caps 4-col Stat Pill Grid -->
							{#if cls}
								<div class="rounded-md border border-[#d5c59b] bg-[#faf4e2] p-2.5">
									<div class="mb-2 font-bold text-trs-heading">{t('status.statCaps')}</div>
									<div class="grid grid-cols-3 gap-1.5 sm:grid-cols-5">
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.hp')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{hpMax}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.str')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.str}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.mag')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.mag}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.skl')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.skl}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.agi')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.agi}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.def')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.def}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.wlv')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{cls.caps.wlv}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.luk')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{luckCap}</span>
										</div>
										<div class="flex items-center justify-between rounded border border-[#d6c797] bg-[#f6efd9] px-2 py-1">
											<span class="text-[10px] font-bold text-trs-muted">{t('stats.mov')}</span>
											<span class="font-mono text-xs font-bold text-[#2b1e10]">{movCap}</span>
										</div>
									</div>
								</div>
							{/if}
						</div>
					{:else if activeTab === 'growths'}
						<div class="space-y-3">
							{#if growthRows.length > 0}
								<div class="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
									{#each growthRows as gr (gr.key)}
										<div class="flex items-center gap-2">
											<span class="w-10 font-mono font-bold text-trs-heading">{gr.label}</span>
											<div class="h-2 flex-1 overflow-hidden rounded-full bg-[#e3d6ba]">
												<div
													class="h-full rounded-full bg-[#c89a3c]"
													style="width: {Math.min(100, gr.val)}%"
												></div>
											</div>
											<span class="w-9 text-right font-mono font-bold text-[#2b1e10]">{gr.val}%</span>
										</div>
									{/each}
								</div>
							{:else}
								<p class="py-2 text-trs-muted">No growth rate table for this unit.</p>
							{/if}

							{#if mergedSkillIds.length > 0}
								<div class="border-t border-[#d5c59b] pt-2">
									<div class="mb-1.5 font-bold text-trs-heading">{t('status.innateSkills')}</div>
									<div class="flex flex-wrap gap-1.5">
										{#each mergedSkillIds as sid (sid)}
											<SkillBadge skill={skillMap.get(sid) ?? null} skillId={sid} />
										{/each}
									</div>
								</div>
							{/if}

							{#if sortedConditionalSkills.length > 0}
								<div class="border-t border-[#d5c59b] pt-2">
									<div class="mb-1.5 font-bold text-trs-heading">{t('status.learnableSkills')}</div>
									<div class="flex flex-wrap gap-1.5">
										{#each sortedConditionalSkills as cs (cs.skillId + '-' + cs.level + '-' + cs.requiredClassId)}
											<SkillBadge
												skill={skillMap.get(cs.skillId) ?? null}
												skillId={cs.skillId}
												learnLevel={cs.level}
												requiredClass={cs.requiredClassId ? clsMap.get(cs.requiredClassId) ?? null : null}
												requiredClassId={cs.requiredClassId || null}
											/>
										{/each}
									</div>
								</div>
							{/if}

							{#if promoSkillGroups.length > 0}
								<div class="border-t border-[#d5c59b] pt-2 space-y-2">
									<div class="font-bold text-trs-heading">{t('status.promotionSkills')}</div>
									{#each promoSkillGroups as group (group.classId)}
										{@const targetCls = clsMap.get(group.classId) ?? null}
										<div class="rounded border border-[#d5c59b] bg-[#faf4e2] p-2">
											<div class="mb-1.5 flex items-center gap-2">
												<ChibiUnitIcon
													path={classMapSpriteFor(targetCls)}
													alt={loc(group.className)}
													size={24}
												/>
												<span class="font-display text-xs font-bold text-[#6e440c]">
													{loc(group.className)}
												</span>
											</div>
											<div class="flex flex-wrap gap-1.5">
												{#each group.skills as ps (ps.classId + '-' + ps.skillId + '-' + (ps.level ?? 'innate'))}
													<SkillBadge
														skill={skillMap.get(ps.skillId) ?? null}
														skillId={ps.skillId}
														learnLevel={ps.level}
														requiredClass={targetCls}
														requiredClassId={ps.classId}
													/>
												{/each}
											</div>
										</div>
									{/each}
								</div>
							{/if}
						</div>
					{:else if activeTab === 'supports'}
						<div class="space-y-2.5">
							<div class="flex items-center justify-end">
								<a
									href="{base}/relationships/?char={character.id}"
									class="inline-flex items-center gap-1 font-semibold text-[#26497a] hover:underline"
								>
									<HeartHandshake class="size-3.5" />
									<span>{t('status.viewNetwork')}</span>
								</a>
							</div>

							{#if incomingSupports.length === 0 && outgoingSupports.length === 0}
								<p class="text-trs-muted">{t('status.noSupports')}</p>
							{:else}
								<div class="grid grid-cols-1 gap-2 sm:grid-cols-2">
									<div>
										<div class="mb-1 font-bold text-[#1d754e]">{t('rel.incoming')}</div>
										{#each incomingSupports as edge}
											{@const peer = charMap.get(edge.supporterId)}
											{@const relLabel = formatRelationLabel(edge.relationType ?? edge.type)}
											<button
												type="button"
												onclick={() => onSelectCharacter?.(edge.supporterId)}
												class="mb-1 flex w-full items-center justify-between gap-2 rounded border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-left hover:border-[#6e440c]"
											>
												<span class="flex min-w-0 items-center gap-1.5 font-semibold text-[#2b1e10]">
													<span class="truncate">{peer ? loc(peer.name) : `#${edge.supporterId}`}</span>
													{#if relLabel}
														<span class="inline-flex shrink-0 items-center rounded-full border px-1.5 py-0.5 text-[10px] font-bold leading-none {relationBadgeClass(edge.relationType ?? edge.type)}">
															{relLabel}
														</span>
													{/if}
												</span>
												<span class="shrink-0 font-mono font-bold text-[#1d754e]">+{edge.bonus}%</span>
											</button>
										{:else}
											<span class="text-trs-muted">—</span>
										{/each}
									</div>
									<div>
										<div class="mb-1 font-bold text-[#26497a]">{t('rel.outgoing')}</div>
										{#each outgoingSupports as edge}
											{@const peer = charMap.get(edge.targetId)}
											{@const relLabel = formatRelationLabel(edge.relationType ?? edge.type)}
											<button
												type="button"
												onclick={() => onSelectCharacter?.(edge.targetId)}
												class="mb-1 flex w-full items-center justify-between gap-2 rounded border border-[#b8a567] bg-[#f6efd9] px-2 py-1 text-left hover:border-[#6e440c]"
											>
												<span class="flex min-w-0 items-center gap-1.5 font-semibold text-[#2b1e10]">
													<span class="truncate">{peer ? loc(peer.name) : `#${edge.targetId}`}</span>
													{#if relLabel}
														<span class="inline-flex shrink-0 items-center rounded-full border px-1.5 py-0.5 text-[10px] font-bold leading-none {relationBadgeClass(edge.relationType ?? edge.type)}">
															{relLabel}
														</span>
													{/if}
												</span>
												<span class="shrink-0 font-mono font-bold text-[#26497a]">+{edge.bonus}%</span>
											</button>
										{:else}
											<span class="text-trs-muted">—</span>
										{/each}
									</div>
								</div>
							{/if}
						</div>
					{:else if activeTab === 'appearances' && !isPlayableHero}
						{#if allAppearancesUnreferenced || allDialoguesUnused}
							<div class="mb-2.5 flex items-start gap-2 rounded-md border border-amber-700/45 bg-amber-50/90 p-2.5 text-[11px] leading-relaxed text-amber-950">
								<AlertTriangle class="mt-0.5 size-3.5 shrink-0 text-amber-800" aria-hidden="true" />
								<div class="space-y-1">
									{#if allAppearancesUnreferenced}
										<p>
											{loc({
												en: 'Unreferenced Roster Notice: This character does not appear on any playable campaign map. Their encounter data comes from an unused/cut unit roster on the PS1 disc.',
												ja: '未使用データの注意：このキャラクターは本編の攻略マップには登場しません。記載されている配置データ（例：UDATAA03等）はディスク内の未参照・没部隊データ由来のものです。',
												vi: 'Lưu ý dữ liệu ẩn: Nhân vật này không xuất hiện trên bất kỳ bản đồ chiến dịch nào. Dữ liệu chạm trán bên dưới lấy từ tệp đội hình bị cắt/chưa dùng trên đĩa PS1.'
											})}
										</p>
									{/if}
									{#if allDialoguesUnused}
										<p>
											{loc({
												en: 'Unused Dialogues Notice: All dialogues linked to this character are unused/cut scripts not triggered in normal gameplay (archived under Dialogues → Unused).',
												ja: '未使用台詞の注意：このキャラクターに紐付く会話シーンはすべて通常プレイ未発生の没・未使用スクリプトです（「会話集 → 未使用」に収録）。',
												vi: 'Lưu ý hội thoại: Toàn bộ các cảnh hội thoại gắn với nhân vật này đều là kịch bản bị cắt / chưa từng xuất hiện trong game (lưu tại mục Hội thoại → Chưa dùng).'
											})}
										</p>
									{/if}
									<div class="flex flex-wrap gap-2 pt-0.5 font-bold">
										{#if allAppearancesUnreferenced}
											<a href="{base}/unused/" class="text-amber-900 underline hover:text-[#6e440c]">
												{t('nav.unused')} →
											</a>
										{/if}
										{#if allDialoguesUnused}
											<a href="{base}/dialogues/" class="text-amber-900 underline hover:text-[#6e440c]">
												{t('nav.dialogues')} →
											</a>
										{/if}
									</div>
								</div>
							</div>
						{/if}

						{#if character.appearances.length > 0}
							{@const shownAppearances = showAllAppearances ? character.appearances : character.appearances.slice(0, 6)}
							<div class="space-y-1.5">
								{#each shownAppearances as app, idx (app.file + '-' + idx)}
									{@const appCls = clsMap.get(app.classId)}
									{@const nonMapInfo = !app.mapId ? describeNonMapEncounter(app.file) : null}
									<div class="rounded border border-[#d5c59b] bg-[#f6efd9] px-2.5 py-1.5">
										<div class="flex flex-wrap items-center justify-between gap-2">
											<div class="min-w-0 flex-1">
												<div class="truncate font-semibold text-[#2b1e10]">
													{app.chapterTitle ? loc(app.chapterTitle) : app.file}
												</div>
												<div class="text-[11px] text-trs-muted">
													{appCls ? loc(appCls.name) : `Class #${app.classId}`} • Lv {app.level}
												</div>
											</div>
											{#if app.mapId}
												<a
													href="{base}/maps/?id={app.mapId}"
													class="inline-flex shrink-0 items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
												>
													<MapPin class="size-3" />
													<span>{app.mapId}</span>
												</a>
											{:else if nonMapInfo}
												{#if nonMapInfo.isUnreferenced}
													<a
														href="{base}/unused/"
														class="inline-flex shrink-0 items-center gap-1 rounded border border-amber-700/45 bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900 transition hover:border-[#6e440c] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
													>
														<span>{loc(nonMapInfo.badge)}</span>
													</a>
												{:else}
													<span
														class="inline-flex shrink-0 items-center rounded border px-2 py-0.5 text-[10px] font-bold {nonMapInfo.category === 'trial'
															? 'border-indigo-700/35 bg-indigo-50 text-indigo-900'
															: nonMapInfo.category === 'vs'
																? 'border-sky-700/35 bg-sky-50 text-sky-900'
																: 'border-[#b8a567] bg-[#eee4c4] text-[#6e440c]'}"
													>
														{loc(nonMapInfo.badge)}
													</span>
												{/if}
											{/if}
										</div>
										{#if nonMapInfo}
											<p class="mt-1 border-t border-[#d8c8a0]/70 pt-1 text-[10px] leading-snug text-trs-muted">
												{loc(nonMapInfo.explanation)}
											</p>
										{/if}
									</div>
								{/each}
								{#if character.appearances.length > 6}
									<button
										type="button"
										onclick={() => (showAllAppearances = !showAllAppearances)}
										class="w-full rounded border border-[#b8a567] bg-[#eee4c4]/80 py-1 text-center text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
									>
										{showAllAppearances
											? loc({ en: 'Show less', ja: '折りたたむ', vi: 'Thu gọn' })
											: loc({
													en: `Show all (${character.appearances.length})`,
													ja: `すべて表示 (${character.appearances.length})`,
													vi: `Xem tất cả (${character.appearances.length})`
												})}
									</button>
								{/if}
							</div>
						{:else}
							<p class="text-trs-muted">
								{loc({
									en: 'No map encounters recorded.',
									ja: 'マップ配置データは記録されていません。',
									vi: 'Không có dữ liệu xuất hiện trên bản đồ.'
								})}
							</p>
						{/if}
					{:else if activeTab === 'quotes'}
						<!-- Notable ROM Quotes Tab -->
						{#if notableQuotes.length > 0}
							<div class="space-y-2">
								<div class="flex items-center gap-1.5 font-display text-[11px] font-bold tracking-wide text-trs-heading uppercase">
									<Quote class="size-3.5 text-[#6e440c]" aria-hidden="true" />
									<span>{t('status.loreQuotes')}</span>
								</div>
								{#each notableQuotes as q, qidx (q.fileId + '-' + q.sceneId + '-' + qidx)}
									<blockquote class="rounded-md border border-[#b8a567] border-l-4 border-l-[#c89a3c] bg-[#faf4e2] p-2.5">
										<p class="whitespace-pre-line text-xs italic leading-relaxed text-[#2b1e10]">
											"{loc(q.text)}"
										</p>
										<div class="mt-1.5 flex flex-wrap items-center justify-between gap-2">
											<span class="text-[10px] font-semibold text-trs-muted">
												— {loc(q.context)}
											</span>
											<button
												type="button"
												onclick={() =>
													(activeDialogue = {
														fileId: q.fileId,
														recordId: q.sceneId,
														title: q.context,
														singleSceneOnly: true
													})}
												class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
											>
												<MessageSquareText class="size-3" />
												<span>{t('status.loreReadScene')}</span>
											</button>
										</div>
									</blockquote>
								{/each}
							</div>
						{/if}
					{:else if activeTab === 'interactions' || activeTab === 'facts'}
						{@const isInterTab = activeTab === 'interactions'}
						{@const activeItems = isInterTab ? interactionFacts : curatedFacts}
						{#if activeItems.length > 0}
							<div class="space-y-2.5">
								<div class="flex items-center gap-1.5 font-display text-[11px] font-bold tracking-wide text-trs-heading uppercase">
									{#if isInterTab}
										<Swords class="size-3.5 text-[#9e2a2b]" aria-hidden="true" />
										<span>{loc({ en: 'In-Battle Interactions & Special Duels', ja: '戦闘中の特殊イベント・会話', vi: 'Tương tác Chiến đấu & Đấu tay đôi' })}</span>
									{:else}
										<Sparkles class="size-3.5 text-[#c89a3c]" aria-hidden="true" />
										<span>{loc({ en: 'Secrets, Event Chains & Facts', ja: '秘話・隠しイベント・豆知識', vi: 'Bí mật, Chuỗi sự kiện & Sự thật' })}</span>
									{/if}
								</div>
								{#each activeItems as fact, fidx (fidx)}
									<div class="space-y-2 rounded-md border border-[#b8a567] border-l-4 {isInterTab ? 'border-l-[#9e2a2b]' : 'border-l-[#c89a3c]'} bg-[#faf4e2] p-2.5">
										<div class="flex items-start gap-1.5 font-display text-xs font-bold text-[#6e440c]">
											{#if isInterTab}
												<Swords class="mt-0.5 size-3.5 shrink-0 text-[#9e2a2b]" aria-hidden="true" />
											{:else}
												<Sparkles class="mt-0.5 size-3.5 shrink-0 text-[#c89a3c]" aria-hidden="true" />
											{/if}
											<span class="leading-snug">
												{#each parseFactSegments(loc(fact.title)) as tseg, tsidx (tsidx)}
													{#if tseg.kind === 'text'}
														<span>{tseg.value}</span>
													{:else if tseg.kind === 'char'}
														{@const tChar = charMap.get(tseg.charId)}
														<span>{tChar ? loc(tChar.name) : `#${tseg.charId}`}</span>
													{:else}
														{@const tItem = itemMap.get(tseg.itemId)}
														{#if tItem}
															{@const tTab = tItem.itemGroup === 'weapon' || (!tItem.itemGroup && tItem.type <= 9) ? 'weapons' : 'items'}
															<a
																href="{base}/database/?tab={tTab}&q={encodeURIComponent(tItem.name.en)}"
																title={loc(tItem.description) || loc(tItem.name)}
																class="mx-0.5 inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 align-middle font-sans text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#eee4c4]"
															>
																<span
																	class="pixelated inline-block shrink-0"
																	style={spriteIconStyle(itemIconIndex(tItem), 1)}
																	aria-hidden="true"
																></span>
																<span>{loc(tItem.name)}</span>
															</a>
														{:else}
															<span>#{tseg.itemId}</span>
														{/if}
													{/if}
												{/each}
											</span>
										</div>
										<div class="text-xs leading-relaxed text-[#2b1e10]">
											{#each parseFactSegments(loc(fact.text)) as seg, sidx (sidx)}
												{#if seg.kind === 'text'}
													<span>{seg.value}</span>
												{:else if seg.kind === 'item'}
													{@const refItem = itemMap.get(seg.itemId)}
													{#if refItem}
														{@const iTab = refItem.itemGroup === 'weapon' || (!refItem.itemGroup && refItem.type <= 9) ? 'weapons' : 'items'}
														<a
															href="{base}/database/?tab={iTab}&q={encodeURIComponent(refItem.name.en)}"
															title={loc(refItem.description) || loc(refItem.name)}
															class="mx-0.5 inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 align-middle text-[11px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#eee4c4]"
														>
															<span
																class="pixelated inline-block shrink-0"
																style={spriteIconStyle(itemIconIndex(refItem), 1)}
																aria-hidden="true"
															></span>
															<span>{loc(refItem.name)}</span>
														</a>
													{:else}
														<span class="font-semibold">#{seg.itemId}</span>
													{/if}
												{:else}
													{@const refChar = charMap.get(seg.charId)}
													{#if refChar}
														{@const refPath = refChar.portraitPath ?? refChar.portraits?.[0]?.path ?? null}
														{#if onSelectCharacter}
															<button
																type="button"
																onclick={() => onSelectCharacter?.(refChar.id)}
																class="mx-0.5 inline-flex items-center gap-1 rounded-full border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 align-middle text-[11px] font-bold text-[#2b1e10] transition hover:border-[#2c2010] hover:bg-[#eee4c4]"
															>
																<PortraitBox
																	portraitId={refChar.portraitId}
																	portraitPath={refPath}
																	alt={loc(refChar.name)}
																	size="xs"
																	transparentBg={Boolean((refPath ?? '').includes('portraits_bf'))}
																	tone={refChar.rosterGroup === 'boss'
																		? 'boss'
																		: refChar.isPlayable
																			? 'ally'
																			: 'gold'}
																/>
																<span>{loc(refChar.name)}</span>
															</button>
														{:else}
															<a
																href="{base}/characters/?char={refChar.id}"
																class="mx-0.5 inline-flex items-center gap-1 rounded-full border border-[#b8a567] bg-[#f6efd9] px-1.5 py-0.5 align-middle text-[11px] font-bold text-[#2b1e10] transition hover:border-[#2c2010] hover:bg-[#eee4c4]"
															>
																<PortraitBox
																	portraitId={refChar.portraitId}
																	portraitPath={refPath}
																	alt={loc(refChar.name)}
																	size="xs"
																	transparentBg={Boolean((refPath ?? '').includes('portraits_bf'))}
																	tone={refChar.rosterGroup === 'boss'
																		? 'boss'
																		: refChar.isPlayable
																			? 'ally'
																			: 'gold'}
																/>
																<span>{loc(refChar.name)}</span>
															</a>
														{/if}
													{:else}
														<span class="font-semibold">#{seg.charId}</span>
													{/if}
												{/if}
											{/each}
										</div>
										{#if fact.dialogueRef}
											{@const dref = fact.dialogueRef}
											<div class="flex justify-end pt-0.5">
												<button
													type="button"
													onclick={() =>
														(activeDialogue = {
															fileId: dref.fileId,
															recordId: dref.sceneId,
															title: formatFactPlainTitle(fact.title),
															singleSceneOnly: true
														})}
													class="inline-flex items-center gap-1 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-[#6e440c] transition hover:border-[#2c2010] hover:bg-[#c89a3c] hover:text-[#2b1e10]"
												>
													<MessageSquareText class="size-3" />
													<span>{t('status.loreReadScene')}</span>
												</button>
											</div>
										{/if}
									</div>
								{/each}
							</div>
						{/if}
					{:else}
						<!-- Dialogues Tab -->
						{#if allDialoguesUnused}
							<div class="mb-2.5 flex items-start gap-2 rounded-md border border-amber-700/45 bg-amber-50/90 p-2.5 text-[11px] leading-relaxed text-amber-950">
								<AlertTriangle class="mt-0.5 size-3.5 shrink-0 text-amber-800" aria-hidden="true" />
								<p>
									{loc({
										en: 'All dialogue scenes listed here are unused/cut ROM scripts not reachable in normal gameplay (archived under Dialogues → Unused).',
										ja: 'このキャラクターに紐付く会話はすべて本編未発生の未使用／没スクリプトです（「会話集 → 未使用」にも分類されています）。',
										vi: 'Tất cả các cảnh thoại bên dưới đều là kịch bản bị cắt / chưa dùng trong bản chính thức (được lưu ở mục Hội thoại → Chưa dùng).'
									})}
									{#if character.id === 111}
										{' '}
										{loc({
											en: 'Note: #111 Felip is only linked here because he shares portrait ID 16 (EF016) with the cut character Flit.',
											ja: '※#111フィリップは没キャラ「フリッツ」と顔グラID 16（EF016）を共有しているため紐付いています。',
											vi: 'Lưu ý: #111 Felip chỉ được liên kết do dùng chung mã chân dung 16 (EF016) với nhân vật bị cắt Flit.'
										})}
									{/if}
								</p>
							</div>
						{/if}

						{#if dialogueRefs.length > 0}
							<div class="max-h-[340px] space-y-1.5 overflow-y-auto overscroll-contain pr-1">
								{#each dialogueRefs as dref, idx (dref.fileId + '-' + dref.recordId + '-' + idx)}
									{@const previewText = loc(dref.preview)}
									{@const isCutScene = isUnusedDialogueScene(dref.fileId, dref.recordId)}
									{@const triggerBadge = describeDialogueTrigger(dref.fileId, dref.recordId)}
									<button
										type="button"
										onclick={() =>
											(activeDialogue = {
												fileId: dref.fileId,
												recordId: dref.recordId,
												title: dref.title,
												singleSceneOnly: true
											})}
										class="flex w-full items-start justify-between gap-2 rounded border border-[#d5c59b] bg-[#f6efd9] px-2.5 py-1.5 text-left transition hover:border-[#c89a3c] hover:bg-[#faf4e2]"
									>
										<div class="min-w-0 flex-1">
											<div class="flex items-center gap-1.5">
												<MessageSquareText class="size-3.5 shrink-0 text-[#6e440c]" />
												<span class="truncate font-semibold text-[#2b1e10]">
													{loc(dref.title)}
												</span>
												{#if isCutScene}
													<span class="shrink-0 rounded-full border border-amber-700/40 bg-amber-100 px-1.5 py-0.5 text-[9px] font-bold text-amber-900">
														{loc({ en: 'Unused / Unlinked', ja: '未使用', vi: 'Chưa dùng' })}
													</span>
												{:else if triggerBadge}
													<span class="shrink-0 rounded-full border border-[#b8a567] bg-[#eee4c4] px-1.5 py-0.5 text-[9px] font-bold text-[#6e440c]">
														{loc(triggerBadge)}
													</span>
												{/if}
											</div>
											{#if previewText}
												<p class="mt-0.5 truncate text-[11px] text-trs-muted">
													"{previewText}"
												</p>
											{/if}
										</div>
										<span
											class="shrink-0 rounded border border-[#b8a567] bg-[#eee4c4] px-2 py-0.5 text-[10px] font-bold text-[#6e440c]"
										>
											{t('status.openScene')}
										</span>
									</button>
								{/each}
							</div>
						{:else}
							<p class="text-trs-muted">{t('status.noDialogues')}</p>
						{/if}
					{/if}
				</div>
			</div>
		</div>
	</div>
</div>

{#if activeDialogue}
	<DialogueModal
		fileId={activeDialogue.fileId}
		highlightRecordId={activeDialogue.recordId}
		title={activeDialogue.title}
		singleSceneOnly={activeDialogue.singleSceneOnly ?? true}
		onClose={() => (activeDialogue = null)}
	/>
{/if}
