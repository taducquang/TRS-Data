<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import { goto } from '$app/navigation';
	import { page } from '$app/state';
	import { pushHash, readHash } from '$lib/utils/hashNav';
	import {
		ArrowRight,
		ChevronRight,
		HeartHandshake,
		Sparkles,
		Users
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DataTable, { type DataTableColumn } from '$lib/components/DataTable.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import SupportGraph, { type SupportEdgeItem } from '$lib/components/SupportGraph.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import type { Character, LocalizedText, RelationshipsData, TrsItem, TrsSkill } from '$lib/types';

	type GroupTab = 'runan' | 'holmes' | 'welt' | 'canaan' | 'leda' | 'ego' | 'all';

	const GROUP_TABS: Array<{ id: GroupTab; label: LocalizedText; ids?: Set<number> }> = [
		{
			id: 'runan',
			label: { en: "Runan's Army", ja: 'リュナン軍', vi: 'Quân Runan' },
			ids: new Set([1, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 17, 18, 19, 21, 23, 28, 31, 40, 41, 43, 44, 45, 65])
		},
		{
			id: 'holmes',
			label: { en: "Holmes's Brigade", ja: 'ホームズ隊', vi: 'Đội Holmes' },
			ids: new Set([2, 20, 22, 29, 30, 32, 35, 36, 37, 38, 53, 69, 72, 75, 84, 85, 146, 156])
		},
		{
			id: 'welt',
			label: { en: 'Welt & Salia', ja: 'ウェルト・サリア', vi: 'Welt & Salia' },
			ids: new Set([5, 6, 10, 15, 24, 25, 27, 33, 34, 40, 41, 45, 68, 73, 74, 77])
		},
		{
			id: 'canaan',
			label: { en: 'Canaan & Reeve', ja: 'カナン・リーヴェ', vi: 'Canaan & Reeve' },
			ids: new Set([1, 22, 35, 36, 37, 47, 48, 49, 83, 88, 127, 129, 131])
		},
		{
			id: 'leda',
			label: { en: 'Leda & Zoa', ja: 'レダ・ゾーア', vi: 'Leda & Zoa' },
			ids: new Set([20, 37, 38, 69, 156, 170, 171, 172, 173, 174])
		},
		{ id: 'ego', label: { en: 'Focused Ego View', ja: '選択キャラ中心', vi: 'Xoay quanh nhân vật' } },
		{ id: 'all', label: { en: 'All (65)', ja: 'すべて (65)', vi: 'Tất cả (65)' } }
	];

	let loading = $state(true);
	let error = $state('');

	let rel = $state<RelationshipsData | null>(null);
	let characters = $state<Character[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let items = $state<TrsItem[]>([]);

	let activeGroup = $state<GroupTab>('runan');
	let selectedCharId = $state<number | null>(null);
	let inspectedChar = $state<Character | null>(null);
	let bonusFilter = $state<'all' | '15' | '10plus' | '5' | 'other'>('all');
	let typeFilter = $state<string>('all');
	let searchQuery = $state('');

	let charsById = $derived(new Map(characters.map((c) => [c.id, c])));
	let skillsById = $derived(new Map(skills.map((s) => [s.id, s])));
	let itemsById = $derived(new Map(items.map((i) => [i.id, i])));

	$effect(() => {
		let cancelled = false;
		(async () => {
			try {
				const [rData, cData, sData, iData] = await Promise.all([
					fetchData<RelationshipsData>('relationships.json'),
					fetchData<Character[]>('characters.json'),
					fetchData<TrsSkill[]>('skills.json'),
					fetchData<TrsItem[]>('items.json')
				]);
				if (cancelled) return;
				rel = rData;
				characters = cData;
				skills = sData;
				items = iData;
			} catch (e) {
				if (!cancelled) error = e instanceof Error ? e.message : t('app.error');
			} finally {
				if (!cancelled) loading = false;
			}
		})();
		return () => {
			cancelled = true;
		};
	});

	$effect(() => {
		const qChar = page.url.searchParams.get('char');
		if (qChar) {
			const parsed = Number(qChar);
			if (Number.isFinite(parsed) && parsed > 0) {
				selectedCharId = parsed;
				activeGroup = 'ego';
			}
		}
	});

	function applyHashFromLocation() {
		const h = readHash();
		if (h && GROUP_TABS.some((g) => g.id === h)) {
			activeGroup = h as GroupTab;
		}
	}

	function selectGroup(group: GroupTab) {
		activeGroup = group;
		pushHash(group);
	}

	onMount(() => {
		applyHashFromLocation();
	});

	function selectChar(charId: number | null) {
		selectedCharId = charId;
		const url = charId ? `${base}/relationships/?char=${charId}` : `${base}/relationships/`;
		goto(url, { replaceState: true, noScroll: true, keepFocus: true });
	}

	let allEdges = $derived<SupportEdgeItem[]>((rel?.edges ?? []) as SupportEdgeItem[]);

	let relationTypes = $derived.by(() => {
		const s = new Set<string>();
		for (const e of allEdges) {
			const rt = e.relationType ?? (e as { type?: string }).type;
			if (rt) s.add(rt);
		}
		return [...s].sort();
	});

	let participatingChars = $derived.by(() => {
		const ids = new Set<number>();
		for (const e of allEdges) {
			ids.add(e.supporterId);
			ids.add(e.targetId);
		}
		return [...ids]
			.map((id) => charsById.get(id))
			.filter((c): c is Character => Boolean(c))
			.sort((a, b) => loc(a.name).localeCompare(loc(b.name)));
	});

	// Filter edges by search / bonus / relation first
	let baseFilteredEdges = $derived.by(() => {
		const q = searchQuery.trim().toLowerCase();
		return allEdges.filter((e) => {
			if (bonusFilter === '15' && e.bonus !== 15) return false;
			if (bonusFilter === '10plus' && e.bonus < 10) return false;
			if (bonusFilter === '5' && e.bonus !== 5) return false;
			if (bonusFilter === 'other' && (e.bonus === 5 || e.bonus >= 10)) return false;

			const rt = e.relationType ?? e.type ?? '';
			if (typeFilter !== 'all' && rt !== typeFilter) return false;

			if (q) {
				const sup = charsById.get(e.supporterId);
				const tgt = charsById.get(e.targetId);
				const hay = [
					sup?.name.en,
					sup?.name.ja,
					sup?.name.vi,
					tgt?.name.en,
					tgt?.name.ja,
					tgt?.name.vi,
					rt,
					formatRelationLabel(rt)
				]
					.filter(Boolean)
					.join(' ')
					.toLowerCase();
				if (!hay.includes(q)) return false;
			}
			return true;
		});
	});

	// Apply active Group Tab to the SVG network graph so nodes are never crammed
	let graphEdges = $derived.by(() => {
		if (activeGroup === 'all') return baseFilteredEdges;
		if (activeGroup === 'ego') {
			const anchor = selectedCharId ?? 1;
			const hop1 = new Set<number>([anchor]);
			for (const e of baseFilteredEdges) {
				if (e.supporterId === anchor) hop1.add(e.targetId);
				if (e.targetId === anchor) hop1.add(e.supporterId);
			}
			return baseFilteredEdges.filter(
				(e) => hop1.has(e.supporterId) && hop1.has(e.targetId)
			);
		}
		const groupDef = GROUP_TABS.find((g) => g.id === activeGroup);
		const ids = groupDef?.ids;
		if (!ids) return baseFilteredEdges;
		return baseFilteredEdges.filter((e) => ids.has(e.supporterId) || ids.has(e.targetId));
	});

	let selectedChar = $derived(selectedCharId !== null ? charsById.get(selectedCharId) ?? null : null);

	let incomingSupports = $derived.by(() => {
		if (selectedCharId === null) return [];
		return allEdges
			.filter((e) => e.targetId === selectedCharId)
			.sort((a, b) => b.bonus - a.bonus);
	});

	let outgoingSupports = $derived.by(() => {
		if (selectedCharId === null) return [];
		return allEdges
			.filter((e) => e.supporterId === selectedCharId)
			.sort((a, b) => b.bonus - a.bonus);
	});

	interface MatrixRow {
		supporterId: number;
		targetId: number;
		supporterName: string;
		targetName: string;
		bonus: number;
		relationType: string;
	}

	let matrixRows = $derived<MatrixRow[]>(
		baseFilteredEdges.map((e) => {
			const s = charsById.get(e.supporterId);
			const tg = charsById.get(e.targetId);
			return {
				supporterId: e.supporterId,
				targetId: e.targetId,
				supporterName: s ? loc(s.name) : `#${e.supporterId}`,
				targetName: tg ? loc(tg.name) : `#${e.targetId}`,
				bonus: e.bonus,
				relationType: e.relationType ?? e.type ?? 'comrade'
			};
		})
	);

	let matrixColumns = $derived<DataTableColumn<MatrixRow>[]>([
		{ key: 'supporterName', label: loc({ en: 'Supporter (Provider)', ja: '支援元', vi: 'Người hỗ trợ' }), sortable: true },
		{ key: 'targetName', label: loc({ en: 'Recipient (Target)', ja: '支援先', vi: 'Người nhận' }), sortable: true },
		{ key: 'bonus', label: loc({ en: 'Bonus (+Hit/Avo/Crt/Eva)', ja: '補正（命中/回避/必殺/必殺回避）', vi: 'Thưởng (+Chính xác/Né/Chí mạng)' }), align: 'center', sortable: true },
		{ key: 'relationType', label: loc({ en: 'Relation', ja: '関係', vi: 'Quan hệ' }), sortable: true }
	]);

	function formatRelationLabel(rt: string | undefined): string {
		if (!rt) return '';
		const clean = rt.trim();
		if (!clean) return '';
		const key = `rel.type.${clean.toLowerCase()}`;
		const translated = t(key);
		if (translated !== key) return translated;
		return clean.charAt(0).toUpperCase() + clean.slice(1);
	}

	function relBadgeClass(rt: string): string {
		switch (rt) {
			case 'lover':
				return 'bg-[#fdf2f0] text-[#9e2a2b] border-[#9e2a2b]/40';
			case 'sibling':
			case 'family':
				return 'bg-[#fdf8e7] text-[#a87212] border-[#a87212]/40';
			case 'retainer':
				return 'bg-[#f0f5fc] text-[#26497a] border-[#26497a]/40';
			case 'rival':
				return 'bg-[#f4f2fa] text-[#4f4675] border-[#4f4675]/40';
			default:
				return 'bg-[#eff8f3] text-[#1d754e] border-[#1d754e]/40';
		}
	}

	function auraDisplay(aura: RelationshipsData['auras'][number]): {
		name: string;
		desc: string;
		source: string;
	} {
		if (aura.key === 'charisma') {
			const sk = aura.skillId !== null ? skillsById.get(aura.skillId) : undefined;
			return {
				name: sk ? loc(sk.name) : 'Charisma',
				desc: sk ? loc(sk.description) : 'Grants +5% Hit/Avoid/Crit/CritEva to allies within 3 tiles.',
				source: `Skill #${aura.skillId ?? 23}`
			};
		}
		if (aura.key === 'rans_mirror') {
			const it = aura.itemId ? itemsById.get(aura.itemId) : undefined;
			return {
				name: it ? loc(it.name) : "Ran's Mirror",
				desc: it ? loc(it.description) : 'Grants +5% Hit/Avoid/Crit/CritEva to allies within 3 tiles while held.',
				source: `Item #${aura.itemId ?? 202}`
			};
		}
		const sk = aura.skillId !== null ? skillsById.get(aura.skillId) : undefined;
		return {
			name: sk ? loc(sk.name) : 'Mug',
			desc: sk ? loc(sk.description) : 'Inflicts -50% Hit/Avoid on enemies within 3 tiles.',
			source: `Skill #${aura.skillId ?? 18}`
		};
	}

	function isBfPath(path?: string | null): boolean {
		return Boolean(path?.includes('portraits_bf'));
	}
</script>

<svelte:head>
	<title>{t('nav.relationships')} | {t('app.title')}</title>
</svelte:head>

<div class="space-y-6" data-lang={i18n.lang}>
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-3 border-b-2 border-trs-border pb-4 sm:flex-row sm:items-center sm:justify-between"
	>
		<div class="space-y-1">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1">
					<li><a href="{base}/" class="text-trs-heading hover:underline">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5 opacity-60" /></li>
					<li class="font-semibold text-trs-ink">{t('nav.relationships')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.relationships')}
			</h1>
			<p class="text-xs text-trs-muted">
				{loc({
					en: `${rel?.recordCount ?? 59} recipient records · ${rel?.edgeCount ?? 127} directional support links within ${rel?.supportRange ?? 3} tiles (${rel?.sourceOffset ?? '0xACF84'}).`,
					ja: `支援先 ${rel?.recordCount ?? 59}名・一方向支援ペア ${rel?.edgeCount ?? 127}組（範囲 ${rel?.supportRange ?? 3}マス／テーブル ${rel?.sourceOffset ?? '0xACF84'}）。`,
					vi: `${rel?.recordCount ?? 59} nhân vật nhận hỗ trợ · ${rel?.edgeCount ?? 127} cặp hỗ trợ một chiều trong phạm vi ${rel?.supportRange ?? 3} ô (${rel?.sourceOffset ?? '0xACF84'}).`
				})}
			</p>
		</div>

		<div class="flex flex-wrap items-center gap-2 text-xs">
			<select
				value={selectedCharId ?? ''}
				onchange={(e) => {
					const v = (e.currentTarget as HTMLSelectElement).value;
					selectChar(v ? Number(v) : null);
				}}
				class="rounded-lg border border-trs-border bg-trs-surface py-2 pr-8 pl-3 font-semibold text-trs-ink focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
			>
				<option value="">{loc({ en: 'Inspect character…', ja: 'キャラクターを選択…', vi: 'Chọn nhân vật để xem…' })}</option>
				{#each participatingChars as ch}
					<option value={ch.id}>{loc(ch.name)} (#{ch.id})</option>
				{/each}
			</select>
		</div>
	</div>

	{#if error}
		<div class="rounded-xl border border-[#9e2a2b]/40 bg-[#fdf2f0] p-4 text-sm text-[#9e2a2b]">
			{error}
		</div>
	{/if}

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else}
		<!-- How Support Bonuses Work Guide -->
		<div class="trs-scroll-frame p-4 text-xs">
			<div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
				<div class="space-y-1.5">
					<div class="flex items-center gap-2 font-display text-sm font-bold text-trs-heading">
						<HeartHandshake class="size-4 text-[#1d754e]" aria-hidden="true" />
						<span>
							{loc({
								en: 'What Do Support Bonuses (+3% to +15%) Do?',
								ja: '支援ボーナス（+3%〜+15%）の効果とは？',
								vi: 'Chỉ Số Hỗ Trợ (+3% đến +15%) Có Tác Dụng Gì?'
							})}
						</span>
					</div>
					<p class="max-w-4xl leading-relaxed text-trs-ink">
						{loc({
							en: 'When a Supporter stands within 3 tiles of their Recipient, the Recipient gains +X% to Hit Rate, Avoid, Critical Rate, and Critical Evasion (for example, +10% adds +10 Hit, +10 Avoid, +10 Crit, and +10 Crit Eva). Bonds are directional (A buffing B does not automatically mean B buffs A) and stack from multiple nearby supporters, plus Charisma (+5%) and Lan’s Mirror (+5%). Warning: an ally with Mug (−50%) reduces Hit and Avoid for nearby allies by 50%.',
							ja: '支援元ユニットが支援先の周囲3マス以内にいると、支援先の「命中率・回避率・必殺率・必殺回避」がそれぞれ+X%上昇します（例：+10%なら命中+10 / 回避+10 / 必殺+10 / 必殺回避+10）。支援は片方向設定も多く、複数人や「カリスマ(+5%)」「ランのてかがみ(+5%)」と重複加算されます（注意：「すりとる」持ちは味方の命中・回避を50%下げます）。',
							vi: 'Khi Người hỗ trợ đứng trong phạm vi 3 ô quanh Người nhận, Người nhận được cộng thêm +X% vào cả 4 chỉ số chiến đấu: Chính xác (Hit), Né tránh (Avoid), Chí mạng (Crit) và Kháng chí mạng (Crit Eva) — ví dụ +10% tức là +10 Hit, +10 Avoid, +10 Crit, +10 Crit Eva. Hỗ trợ mang tính một chiều, cộng dồn từ nhiều đồng minh xung quanh cùng Uy quyền (+5%) và Kính của Lan (+5%). Lưu ý: Cướp bóc (Mug) làm giảm 50% Chính xác & Né của đồng minh trong 3 ô.'
						})}
					</p>
				</div>
				<div class="flex shrink-0 flex-wrap gap-1.5 font-mono text-[11px] font-bold">
					<span class="rounded border border-[#b8a567] bg-trs-surface px-2 py-1 text-[#1d754e]">+X% {loc({ en: 'Hit', ja: '命中', vi: 'Chính xác' })}</span>
					<span class="rounded border border-[#b8a567] bg-trs-surface px-2 py-1 text-[#1d754e]">+X% {loc({ en: 'Avoid', ja: '回避', vi: 'Né tránh' })}</span>
					<span class="rounded border border-[#b8a567] bg-trs-surface px-2 py-1 text-[#26497a]">+X% {loc({ en: 'Crit', ja: '必殺', vi: 'Chí mạng' })}</span>
					<span class="rounded border border-[#b8a567] bg-trs-surface px-2 py-1 text-[#26497a]">+X% {loc({ en: 'Crit Eva', ja: '必殺回避', vi: 'Kháng CM' })}</span>
					<span class="rounded border border-[#8f7a3e] bg-trs-gold-soft px-2 py-1 text-trs-heading">{loc({ en: '3-Tile Range · Stacks', ja: '範囲3マス・重複可', vi: 'Tầm 3 ô · Cộng dồn' })}</span>
				</div>
			</div>
		</div>

		<!-- Faction / Group Tabs -->
		<div class="trs-card space-y-3 p-3 text-xs">
			<div class="flex flex-wrap items-center gap-1.5">
				<span class="mr-1 font-bold text-trs-heading">
					{loc({ en: 'Faction / View:', ja: '勢力・表示:', vi: 'Phe / Góc nhìn:' })}
				</span>
				{#each GROUP_TABS as tab}
					<button
						type="button"
						onclick={() => selectGroup(tab.id)}
						class="rounded-lg border px-2.5 py-1.5 font-bold transition-colors {activeGroup === tab.id
							? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
							: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
					>
						{loc(tab.label)}
					</button>
				{/each}
			</div>

			<div class="flex flex-wrap items-center gap-3 border-t border-trs-border/60 pt-2.5">
				<input
					type="text"
					bind:value={searchQuery}
					placeholder={loc({ en: 'Filter supporter or recipient…', ja: '支援元・支援先・関係で検索…', vi: 'Lọc người hỗ trợ, người nhận hoặc quan hệ…' })}
					class="min-w-48 flex-1 rounded-lg border border-trs-border bg-trs-bg/60 px-3 py-1.5 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
				/>

				<div class="flex flex-wrap items-center gap-1.5">
					<span class="font-semibold text-trs-muted">{loc({ en: 'Bonus:', ja: '補正:', vi: 'Mức thưởng:' })}</span>
					{#each [
						{ id: 'all', label: t('app.all') },
						{ id: '15', label: '+15%' },
						{ id: '10plus', label: '+10%+' },
						{ id: '5', label: '+5%' },
						{ id: 'other', label: loc({ en: 'Other', ja: 'その他', vi: 'Khác' }) }
					] as opt}
						<button
							type="button"
							onclick={() => (bonusFilter = opt.id as typeof bonusFilter)}
							class="rounded-full border px-2.5 py-1 font-semibold transition-colors {bonusFilter === opt.id
								? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
								: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
						>
							{opt.label}
						</button>
					{/each}
				</div>

				<div class="flex flex-wrap items-center gap-1.5">
					<span class="font-semibold text-trs-muted">{loc({ en: 'Relation:', ja: '関係:', vi: 'Quan hệ:' })}</span>
					<select
						bind:value={typeFilter}
						class="rounded-lg border border-trs-border bg-trs-bg/60 py-1 pr-7 pl-2.5 text-xs font-semibold text-trs-ink focus:border-trs-gold"
					>
						<option value="all">{t('app.all')}</option>
						{#each relationTypes as rt}
							<option value={rt}>{formatRelationLabel(rt)}</option>
						{/each}
					</select>
				</div>
			</div>
		</div>

		<!-- Graph + Selected Character Inspector -->
		<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
			<div class="xl:col-span-8">
				<SupportGraph
					edges={graphEdges}
					{charsById}
					{selectedCharId}
					onSelectChar={selectChar}
				/>
			</div>

			<aside class="space-y-4 xl:col-span-4">
				<div class="trs-scroll-frame p-4">
					{#if selectedChar}
						<div class="mb-4 flex items-center justify-between gap-3 border-b border-trs-border pb-3">
							<div class="flex items-center gap-3">
								<PortraitBox
									portraitId={selectedChar.portraitId}
									portraitPath={selectedChar.portraitPath}
									alt={loc(selectedChar.name)}
									size="lg"
									transparentBg={isBfPath(selectedChar.portraitPath)}
									tone={selectedChar.isPlayable ? 'gold' : 'neutral'}
								/>
								<div>
									<h2 class="font-display text-lg font-bold text-trs-heading">
										{loc(selectedChar.name)}
									</h2>
									<div class="mt-1 flex flex-wrap gap-2">
										<button
											type="button"
											onclick={() => (inspectedChar = selectedChar)}
											class="rounded border border-[#2c2010] bg-[#c89a3c] px-2.5 py-1 text-[11px] font-bold text-[#2b1e10] hover:opacity-90"
										>
											{loc({ en: 'Character Info', ja: 'キャラクター情報', vi: 'Thông tin nhân vật' })}
										</button>
									</div>
								</div>
							</div>
							<button
								type="button"
								onclick={() => selectChar(null)}
								class="rounded-md border border-trs-border bg-trs-surface px-2 py-1 text-xs text-trs-muted hover:text-trs-ink"
							>
								{t('app.clear')}
							</button>
						</div>

						<!-- Incoming Supports -->
						<div class="mb-4">
							<h3 class="mb-2 flex items-center gap-1.5 text-xs font-bold tracking-wide text-[#1d754e] uppercase">
								<HeartHandshake class="size-3.5" />
								<span>{t('rel.incoming')} ({incomingSupports.length})</span>
							</h3>
							{#if incomingSupports.length === 0}
								<p class="text-xs text-trs-muted">{loc({ en: 'No incoming support bonuses.', ja: '受ける支援はありません。', vi: 'Không có hỗ trợ nhận vào.' })}</p>
							{:else}
								<ul class="space-y-1.5">
									{#each incomingSupports as e}
										{@const sup = charsById.get(e.supporterId)}
										<li class="flex items-center justify-between rounded-lg border border-trs-border/70 bg-trs-surface-alt/60 px-2.5 py-1.5 text-xs">
											<button
												type="button"
												onclick={() => selectChar(e.supporterId)}
												class="flex items-center gap-2 font-semibold text-trs-ink hover:text-trs-heading"
											>
												<PortraitBox
													portraitId={sup?.portraitId ?? null}
													portraitPath={sup?.portraitPath ?? null}
													transparentBg={isBfPath(sup?.portraitPath)}
													size="sm"
												/>
												<span>{sup ? loc(sup.name) : `#${e.supporterId}`}</span>
											</button>
											<div class="flex items-center gap-1.5">
												<span class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {relBadgeClass(e.relationType ?? e.type ?? '')}">
													{formatRelationLabel(e.relationType ?? e.type)}
												</span>
												<span class="font-mono font-bold text-[#1d754e]">
													+{e.bonus}%
												</span>
											</div>
										</li>
									{/each}
								</ul>
							{/if}
						</div>

						<!-- Outgoing Supports -->
						<div>
							<h3 class="mb-2 flex items-center gap-1.5 text-xs font-bold tracking-wide text-[#26497a] uppercase">
								<Users class="size-3.5" />
								<span>{t('rel.outgoing')} ({outgoingSupports.length})</span>
							</h3>
							{#if outgoingSupports.length === 0}
								<p class="text-xs text-trs-muted">{loc({ en: 'Does not grant support bonuses to other units.', ja: '他ユニットへの支援付与はありません。', vi: 'Không truyền thưởng hỗ trợ cho đơn vị khác.' })}</p>
							{:else}
								<ul class="space-y-1.5">
									{#each outgoingSupports as e}
										{@const tgt = charsById.get(e.targetId)}
										<li class="flex items-center justify-between rounded-lg border border-trs-border/70 bg-trs-surface-alt/60 px-2.5 py-1.5 text-xs">
											<button
												type="button"
												onclick={() => selectChar(e.targetId)}
												class="flex items-center gap-2 font-semibold text-trs-ink hover:text-trs-heading"
											>
												<PortraitBox
													portraitId={tgt?.portraitId ?? null}
													portraitPath={tgt?.portraitPath ?? null}
													transparentBg={isBfPath(tgt?.portraitPath)}
													size="sm"
												/>
												<span>{tgt ? loc(tgt.name) : `#${e.targetId}`}</span>
											</button>
											<div class="flex items-center gap-1.5">
												<span class="rounded-full border px-2 py-0.5 text-[10px] font-semibold {relBadgeClass(e.relationType ?? e.type ?? '')}">
													{formatRelationLabel(e.relationType ?? e.type)}
												</span>
												<span class="font-mono font-bold text-[#26497a]">
													+{e.bonus}%
												</span>
											</div>
										</li>
									{/each}
								</ul>
							{/if}
						</div>
					{:else}
						<div class="py-6 text-center">
							<HeartHandshake class="mx-auto mb-2 size-8 text-trs-gold/70" />
							<h2 class="font-display text-base font-bold text-trs-heading">
								{loc({ en: 'Select a Character Node', ja: 'キャラクターノードを選択', vi: 'Chọn một Nhân vật' })}
							</h2>
							<p class="mt-1 text-xs text-trs-muted">
								{loc({
									en: 'Switch Faction / View tabs above, scroll to zoom, or click any portrait node to highlight directional incoming (green) vs outgoing (blue) +3% to +15% Hit/Avoid/Crit/CritEva bonuses.',
									ja: '上部の勢力タブ切り替えやホイール拡大縮小、顔アイコンのクリックで「受ける支援（緑）」「与える支援（青）」の命中・回避・必殺・必殺回避補正（+3%〜+15%）を確認できます。',
									vi: 'Chuyển tab Phe ở trên, cuộn chuột để thu phóng hoặc nhấn vào chân dung để xem các luồng nhận hỗ trợ (xanh lá) và truyền hỗ trợ (xanh dương) +3% đến +15%.'
								})}
							</p>
						</div>
					{/if}
				</div>

				<!-- Aura Reference -->
				<div class="trs-card p-4">
					<h2 class="mb-3 flex items-center gap-1.5 font-display text-sm font-bold text-trs-heading">
						<Sparkles class="size-4 text-trs-gold" />
						<span>{t('rel.auras')}</span>
					</h2>
					<div class="space-y-2.5">
						{#each rel?.auras ?? [] as aura}
							{@const info = auraDisplay(aura)}
							<div class="rounded-lg border border-trs-border/80 bg-trs-surface-alt/60 p-2.5 text-xs">
								<div class="flex items-center justify-between gap-2">
									<span class="font-bold text-trs-heading">{info.name}</span>
									<span class="font-mono text-[10px] text-trs-muted">
										{info.source} · {aura.range} tiles
									</span>
								</div>
								<p class="mt-1 text-[11px] text-trs-ink/90">{info.desc}</p>
								<div class="mt-1.5 flex flex-wrap gap-1.5 font-mono text-[10px]">
									<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5">
										HIT {aura.hit >= 0 ? `+${aura.hit}` : aura.hit}%
									</span>
									<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5">
										AVO {aura.avoid >= 0 ? `+${aura.avoid}` : aura.avoid}%
									</span>
									<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5">
										CRT {aura.crit >= 0 ? `+${aura.crit}` : aura.crit}%
									</span>
									<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5">
										EVA {aura.critEva >= 0 ? `+${aura.critEva}` : aura.critEva}%
									</span>
								</div>
							</div>
						{/each}
					</div>
				</div>
			</aside>
		</div>

		<!-- Full Sortable Matrix Table -->
		<DataTable
			rows={matrixRows}
			columns={matrixColumns}
			title={loc({ en: 'Directional Support Matrix', ja: '一方向支援テーブル一覧', vi: 'Bảng Ma Trận Hỗ Trợ Một Chiều' })}
			subtitle={loc({ en: 'Click any row to highlight that supporter in the network graph', ja: '行をクリックすると上の相関図で支援元キャラクターを選択します', vi: 'Nhấn vào bất kỳ hàng nào để xem nhân vật hỗ trợ trên sơ đồ phía trên' })}
			pageSize={25}
			initialSortKey="bonus"
			initialSortDir="desc"
			onRowClick={(row) => selectChar(row.supporterId)}
		>
			{#snippet cell(row, col)}
				{#if col.key === 'supporterName'}
					{@const sup = charsById.get(row.supporterId)}
					<div class="flex items-center gap-2 font-medium text-trs-ink">
						<PortraitBox
							portraitId={sup?.portraitId ?? null}
							portraitPath={sup?.portraitPath ?? null}
							transparentBg={isBfPath(sup?.portraitPath)}
							size="sm"
						/>
						<span>{row.supporterName}</span>
						<ArrowRight class="ml-auto size-3.5 text-trs-muted opacity-60" />
					</div>
				{:else if col.key === 'targetName'}
					{@const tgt = charsById.get(row.targetId)}
					<div class="flex items-center gap-2 font-medium text-trs-ink">
						<PortraitBox
							portraitId={tgt?.portraitId ?? null}
							portraitPath={tgt?.portraitPath ?? null}
							transparentBg={isBfPath(tgt?.portraitPath)}
							size="sm"
						/>
						<span>{row.targetName}</span>
					</div>
				{:else if col.key === 'bonus'}
					<span
						class="inline-flex rounded-full border border-trs-gold/40 bg-trs-gold-soft px-2.5 py-0.5 font-mono text-xs font-bold text-trs-heading"
					>
						+{row.bonus}%
					</span>
				{:else if col.key === 'relationType'}
					<span
						class="inline-flex rounded-full border px-2 py-0.5 text-xs font-semibold {relBadgeClass(row.relationType)}"
					>
						{formatRelationLabel(row.relationType)}
					</span>
				{/if}
			{/snippet}
		</DataTable>
	{/if}
</div>

<!-- Character Status Sheet Modal (single Close button rendered by CharacterStatusSheet) -->
<svelte:window
	onhashchange={applyHashFromLocation}
	onkeydown={(e) => {
		if (e.key === 'Escape' && inspectedChar) inspectedChar = null;
	}}
/>
{#if inspectedChar}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center p-4"
		role="dialog"
		aria-modal="true"
		aria-label={loc(inspectedChar.name)}
	>
		<button
			type="button"
			aria-label={t('app.close')}
			onclick={() => (inspectedChar = null)}
			class="fixed inset-0 bg-black/55 backdrop-blur-xs"
		></button>
		<div class="relative z-10 max-h-[92vh] w-full max-w-4xl overflow-x-hidden overflow-y-auto overscroll-contain rounded-xl">
			<CharacterStatusSheet
				character={inspectedChar}
				{itemsById}
				{skillsById}
				charactersById={charsById}
				relationships={rel}
				onSelectCharacter={(id) => {
					const next = charsById.get(id);
					if (next) inspectedChar = next;
				}}
				onClose={() => (inspectedChar = null)}
			/>
		</div>
	</div>
{/if}
