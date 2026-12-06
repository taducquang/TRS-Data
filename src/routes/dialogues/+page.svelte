<script lang="ts">
	import { tick } from 'svelte';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import { pushHash, readHash, scrollToAnchor } from '$lib/utils/hashNav';
	import {
		Archive,
		ChevronRight,
		Columns3,
		FileText,
		Languages,
		MessageSquareText,
		Search
	} from 'lucide-svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import PortraitBox from '$lib/components/PortraitBox.svelte';
	import { fallbackLangTag, i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { fetchData } from '$lib/utils/assets';
	import {
		getUnusedDialogueInfo,
		isFullyUnusedDialogue,
		isInUnusedDialogueTab,
		isUnusedDialogueScene
	} from '$lib/utils/unused';
	import type { Character, DialogueFile, DialogueIndexEntry, DialogueTurn } from '$lib/types';

	type DialogueGroup = 'ALL' | 'story' | 'world' | 'system' | 'unused';

	let loading = $state(true);
	let fileLoading = $state(false);
	let error = $state('');

	let dialogueIndex = $state<DialogueIndexEntry[]>([]);
	let characters = $state<Character[]>([]);
	let activeFileId = $state('MB1_MB0');
	let activeFile = $state<DialogueFile | null>(null);
	let activeSceneNum = $state<number | null>(null);
	let pendingScrollScene = $state<number | null>(null);
	let inspectedChar = $state<Character | null>(null);

	let fileSearch = $state('');
	let groupFilter = $state<DialogueGroup>('ALL');
	let entrySearch = $state('');
	let viewMode = $state<'single' | 'compare'>('single');
	let showMetadata = $state(false);

	let charsById = $derived(new Map(characters.map((c) => [c.id, c])));

	$effect(() => {
		let cancelled = false;
		(async () => {
			try {
				const [idx, chars] = await Promise.all([
					fetchData<DialogueIndexEntry[]>('dialogues/index.json'),
					fetchData<Character[]>('characters.json')
				]);
				if (cancelled) return;
				dialogueIndex = idx;
				characters = chars;
				if (idx.length > 0 && !idx.some((d) => d.id === activeFileId)) {
					activeFileId = idx[0].id;
				}
				applyHashFromLocation();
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

	function resolveFileQuery(q: string, idx: DialogueIndexEntry[]): string | null {
		if (!q || idx.length === 0) return null;
		const clean = q.trim();
		const upper = clean.toUpperCase();
		const exact = idx.find((d) => d.id.toUpperCase() === upper || d.file.toUpperCase() === upper);
		if (exact) return exact.id;
		const noExt = upper.replace(/\.MES$/i, '');
		const stripZero = noExt.replace(/^MB0+(\d+)$/, 'MB$1').replace(/^MG0+(\d+)$/, 'MG$1');
		const byStem = idx.find((d) => {
			const stem = d.file.replace(/\.MES$/i, '').toUpperCase();
			return (
				stem === noExt ||
				stem === stripZero ||
				d.id.toUpperCase() === `MB1_${stripZero}` ||
				d.id.toUpperCase() === `MG1_${stripZero}`
			);
		});
		return byStem?.id ?? null;
	}

	function applyHashFromLocation() {
		if (dialogueIndex.length === 0) return;
		const h = readHash();
		if (!h) {
			const qFile = page.url.searchParams.get('file');
			if (qFile) {
				const resolved = resolveFileQuery(qFile, dialogueIndex);
				if (resolved) activeFileId = resolved;
			}
			activeSceneNum = null;
			return;
		}
		const lower = h.toLowerCase();
		if (lower === 'all') {
			groupFilter = 'ALL';
			return;
		}
		if (lower === 'story' || lower === 'world' || lower === 'system' || lower === 'unused') {
			groupFilter = lower as DialogueGroup;
			return;
		}
		const bareScene = /^scene-(\d+)$/i.exec(h);
		if (bareScene) {
			const sn = Number(bareScene[1]);
			activeSceneNum = sn;
			pendingScrollScene = sn;
			return;
		}
		const fileScene = /^([^/]+)\/scene-(\d+)$/i.exec(h);
		if (fileScene) {
			const resolved = resolveFileQuery(fileScene[1], dialogueIndex);
			const sn = Number(fileScene[2]);
			if (resolved) activeFileId = resolved;
			activeSceneNum = sn;
			pendingScrollScene = sn;
			return;
		}
		const resolvedFile = resolveFileQuery(h, dialogueIndex);
		if (resolvedFile) {
			activeFileId = resolvedFile;
			activeSceneNum = null;
		}
	}

	$effect(() => {
		if (!fileLoading && activeFile && pendingScrollScene != null) {
			const targetId = `scene-${pendingScrollScene}`;
			pendingScrollScene = null;
			void tick().then(() => scrollToAnchor(targetId));
		}
	});

	$effect(() => {
		const id = activeFileId;
		if (!id) return;
		let cancelled = false;
		fileLoading = true;
		entrySearch = '';
		fetchData<DialogueFile>(`dialogues/files/${id}.json`)
			.then((df) => {
				if (!cancelled) activeFile = df;
			})
			.catch((e) => {
				if (!cancelled) error = e instanceof Error ? e.message : t('app.error');
			})
			.finally(() => {
				if (!cancelled) fileLoading = false;
			});
		return () => {
			cancelled = true;
		};
	});

	function selectGroup(grp: DialogueGroup) {
		groupFilter = grp;
		pushHash(grp === 'ALL' ? 'all' : grp);
	}

	function selectFile(id: string) {
		activeFileId = id;
		activeSceneNum = null;
		pushHash(id);
	}

	function selectScene(sceneNum: number) {
		activeSceneNum = sceneNum;
		pushHash(`${activeFileId}/scene-${sceneNum}`);
		scrollToAnchor(`scene-${sceneNum}`);
	}

	function classifyFile(d: DialogueIndexEntry): Exclude<DialogueGroup, 'ALL'> {
		if (isFullyUnusedDialogue(d.id)) return 'unused';
		const f = d.file.toUpperCase();
		if (f.startsWith('DMESP') || f.includes('KANJI') || f.startsWith('GM')) {
			if (f.startsWith('GMOP')) return 'story';
			return 'system';
		}
		const mbMatch = /^MB(\d+)\.MES$/i.exec(f);
		if (mbMatch) {
			const n = Number(mbMatch[1]);
			return n <= 99 ? 'story' : 'world';
		}
		if (f.startsWith('GEVMSG') || f.startsWith('EV')) return 'world';
		return 'world';
	}

	let unusedCount = $derived(dialogueIndex.filter((d) => isInUnusedDialogueTab(d.id)).length);

	const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: 'base' });

	function filePrefixRank(d: DialogueIndexEntry): number {
		const f = d.file.toUpperCase();
		if (/^MB\d+\.MES$/.test(f)) {
			const n = Number(f.slice(2, -4));
			return n <= 99 ? 0 : 2;
		}
		if (f.startsWith('GMOP')) return 1;
		if (f.startsWith('GEVMSG')) return 3;
		if (f.startsWith('MBSHOP') || f.startsWith('EV')) return 4;
		if (f.startsWith('DMESP')) return 5;
		if (f.startsWith('GM')) return 6;
		return 7;
	}

	let filteredFiles = $derived.by(() => {
		const q = fileSearch.trim().toLowerCase();
		return dialogueIndex
			.filter((d) => {
				if (groupFilter === 'unused') {
					if (!isInUnusedDialogueTab(d.id)) return false;
				} else if (groupFilter !== 'ALL' && classifyFile(d) !== groupFilter) {
					return false;
				}
				if (!q) return true;
				const titleText = d.title ? `${d.title.en} ${d.title.ja} ${d.title.vi}` : '';
				const prevText =
					typeof d.preview === 'string'
						? d.preview
						: d.preview
							? `${d.preview.en} ${d.preview.ja} ${d.preview.vi}`
							: '';
				return (
					d.id.toLowerCase().includes(q) ||
					d.file.toLowerCase().includes(q) ||
					titleText.toLowerCase().includes(q) ||
					prevText.toLowerCase().includes(q)
				);
			})
			.sort((a, b) => {
				const ra = filePrefixRank(a);
				const rb = filePrefixRank(b);
				if (ra !== rb) return ra - rb;
				return collator.compare(a.file, b.file);
			});
	});

	let activeIndexMeta = $derived(dialogueIndex.find((d) => d.id === activeFileId) ?? null);
	let activeUnusedInfo = $derived(getUnusedDialogueInfo(activeFileId));

	let visibleEntries = $derived.by(() => {
		const entries = activeFile?.entries ?? [];
		const q = entrySearch.trim().toLowerCase();
		return entries.filter((e) => {
			if (!showMetadata && e.isMetadata) return false;
			if (!q) return true;
			const turnText = (e.turns ?? [])
				.map((tr) =>
					`${tr.text.en} ${tr.text.ja} ${tr.text.vi} ${tr.speakerName?.en ?? ''} ${tr.speakerName?.ja ?? ''} ${tr.speakerName?.vi ?? ''}`
				)
				.join(' ');
			const hay = `${e.text.en} ${e.text.ja} ${e.text.vi} ${turnText} ${e.recordId}`.toLowerCase();
			return hay.includes(q);
		});
	});

	interface AlignedTurn {
		side: 'left' | 'right';
		turn: DialogueTurn;
	}

	function getAlignedTurns(entry: DialogueFile['entries'][number], q: string): AlignedTurn[] {
		const rawTurns: DialogueTurn[] =
			entry.turns && entry.turns.length > 0
				? entry.turns
				: [
						{
							speakerPortraitId: null,
							speakerPortraitPath: null,
							speakerCharId: entry.speakers?.[0] ?? null,
							speakerName: null,
							text: entry.text
						}
					];

		const out: AlignedTurn[] = [];
		let lastSpeaker = '';
		let side: 'left' | 'right' = 'left';

		for (let i = 0; i < rawTurns.length; i++) {
			const turn = rawTurns[i];
			const sk =
				turn.speakerPortraitId ??
				turn.speakerName?.en ??
				`anon-${entry.recordId}-${i}`;
			if (lastSpeaker && sk !== lastSpeaker) {
				side = side === 'left' ? 'right' : 'left';
			}
			lastSpeaker = sk;

			if (q) {
				const hay = `${turn.text.en} ${turn.text.ja} ${turn.text.vi} ${turn.speakerName?.en ?? ''} ${turn.speakerName?.ja ?? ''} ${turn.speakerName?.vi ?? ''}`.toLowerCase();
				if (!hay.includes(q)) continue;
			}
			out.push({ side, turn });
		}
		return out;
	}

	function resolvePortraitPath(turn: DialogueTurn, char: Character | null): string | null {
		if (turn.speakerPortraitPath) return turn.speakerPortraitPath;
		if (turn.portraitPath) return turn.portraitPath;
		if (char?.talkPortraitPath) return char.talkPortraitPath;
		if (char?.portraitPath) return char.portraitPath;
		if (turn.speakerPortraitId) {
			const pid = String(turn.speakerPortraitId);
			if (pid.startsWith('BF')) return `assets/sprites/portraits_bf/${pid}.webp`;
			if (pid.startsWith('EF')) return `assets/sprites/portraits/${pid}/portrait.webp`;
			const num = Number(pid);
			if (Number.isFinite(num) && num > 0) {
				return `assets/sprites/portraits/EF${String(num).padStart(3, '0')}/portrait.webp`;
			}
		}
		return null;
	}

	let activeTitle = $derived(
		activeFile?.title
			? loc(activeFile.title)
			: activeIndexMeta?.title
				? loc(activeIndexMeta.title)
				: activeFile?.file ?? activeFileId
	);
</script>

<svelte:head>
	<title>{activeTitle} — {t('nav.dialogues')} | {t('app.title')}</title>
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
					<li>{t('nav.dialogues')}</li>
					{#if activeIndexMeta}
						<li><ChevronRight class="size-3.5 opacity-60" /></li>
						<li class="font-mono font-semibold text-trs-ink">{activeIndexMeta.file}</li>
					{/if}
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{t('nav.dialogues')}
			</h1>
			<p class="text-xs text-trs-muted">
				{loc({
					en: `${dialogueIndex.length} aligned MB1 / MG1 script archives across English (v1.04), Japanese (SLPS_031.77), and Vietnamese.`,
					ja: `MB1 / MG1 会話スクリプト全${dialogueIndex.length}件（英語 v1.04・日本語 SLPS_031.77・ベトナム語対応）。`,
					vi: `${dialogueIndex.length} tệp kịch bản MB1 / MG1 đối chiếu 3 ngôn ngữ Anh (v1.04), Nhật (SLPS_031.77) và Việt.`
				})}
			</p>
		</div>

		<!-- View Mode Switcher -->
		<div class="flex flex-wrap items-center gap-2 text-xs">
			<button
				type="button"
				onclick={() => (viewMode = 'single')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 font-bold transition-colors {viewMode === 'single'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-[#8f7a3e] bg-[#f6efd9] text-[#2b1e10] hover:border-[#2c2010]'}"
			>
				<Languages class="size-4" />
				<span>{t('dlg.single')}</span>
			</button>
			<button
				type="button"
				onclick={() => (viewMode = 'compare')}
				class="inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 font-bold transition-colors {viewMode === 'compare'
					? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
					: 'border-[#8f7a3e] bg-[#f6efd9] text-[#2b1e10] hover:border-[#2c2010]'}"
			>
				<Columns3 class="size-4" />
				<span>{t('dlg.compare')}</span>
			</button>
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
		<div class="grid grid-cols-1 gap-6 xl:grid-cols-12">
			<!-- Left Script File Sidebar -->
			<aside class="xl:sticky xl:top-20 xl:col-span-4 xl:self-start">
				<div class="trs-card-shell flex flex-col gap-2">
					<div class="trs-card-inner space-y-2.5 p-3">
						<div class="relative">
							<Search class="pointer-events-none absolute top-2.5 left-3 size-4 text-trs-muted" />
							<input
								type="text"
								bind:value={fileSearch}
								placeholder={loc({
									en: 'Search chapter, title, or line…',
									ja: '章・タイトル・台詞で検索…',
									vi: 'Tìm theo chương, tiêu đề hoặc câu thoại…'
								})}
								class="block w-full rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-3 pl-9 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
							/>
						</div>
						<div class="flex flex-wrap gap-1 text-xs font-bold">
							{#each [
								{ id: 'ALL', label: `${t('app.all')} (${dialogueIndex.length})` },
								{ id: 'story', label: loc({ en: 'Story Chapters', ja: '本編会話', vi: 'Cốt truyện' }) },
								{ id: 'world', label: loc({ en: 'World & Events', ja: 'ワールド・イベント', vi: 'Thế giới & Sự kiện' }) },
								{ id: 'system', label: loc({ en: 'Death & System', ja: '死亡・システム', vi: 'Hệ thống & Khác' }) },
								{ id: 'unused', label: loc({ en: `Unused (${unusedCount})`, ja: `未使用 (${unusedCount})`, vi: `Chưa dùng (${unusedCount})` }) }
							] as grp}
								<button
									type="button"
									onclick={() => selectGroup(grp.id as DialogueGroup)}
									class="rounded-md border px-2 py-1 transition-colors {groupFilter === grp.id
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
								>
									{grp.label}
								</button>
							{/each}
						</div>
					</div>

					<div class="trs-card-inner max-h-[640px] xl:max-h-[calc(100vh-14rem)] divide-y divide-trs-border/60 overflow-x-hidden overflow-y-auto overscroll-contain">
						{#each filteredFiles as df}
							{@const isActive = df.id === activeFileId}
							{@const dfUnused = getUnusedDialogueInfo(df.id)}
							<button
								type="button"
								onclick={() => selectFile(df.id)}
								class="flex w-full flex-col gap-1 px-3 py-2.5 text-left transition-colors {isActive
									? 'bg-trs-gold-soft'
									: 'hover:bg-trs-surface-alt/70'}"
							>
								<div class="flex items-start justify-between gap-2 text-xs">
									<span class="font-semibold leading-snug {isActive ? 'text-trs-heading' : 'text-trs-ink'}">
										{df.title ? loc(df.title) : df.file}
									</span>
									<span class="shrink-0 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
										{df.file}
									</span>
								</div>
								<div class="flex items-center justify-between gap-2 text-[10px] font-semibold">
									<span class="truncate text-trs-muted">{loc(df.preview) || `${df.entryCount} scenes`}</span>
									<div class="flex shrink-0 items-center gap-1">
										{#if dfUnused}
											<span class="rounded border border-amber-700/40 bg-amber-100 px-1.5 py-0.5 text-amber-900">
												{dfUnused.scope === 'partial'
													? loc({ en: 'Partial Cut', ja: '一部未使用', vi: '1 phần cắt' })
													: loc({ en: 'Unused', ja: '未使用', vi: 'Chưa dùng' })}
											</span>
										{/if}
										<span class="rounded bg-trs-surface-alt px-1.5 py-0.5 text-trs-muted">
											{df.entryCount}
										</span>
										{#if df.hasEn}
											<span class="rounded bg-[#eff8f3] px-1 text-[#1d754e]">EN</span>
										{/if}
										{#if df.hasVi}
											<span class="rounded bg-[#f0f5fc] px-1 text-[#26497a]">VN</span>
										{/if}
									</div>
								</div>
							</button>
						{/each}
					</div>
				</div>
			</aside>

			<!-- Right Script Reader -->
			<section class="space-y-4 xl:col-span-8">
				<div class="trs-card flex flex-wrap items-center justify-between gap-3 p-3 text-xs">
					<div class="flex min-w-0 items-center gap-2">
						<FileText class="size-4 shrink-0 text-trs-gold" />
						<span class="truncate font-display text-sm font-bold text-trs-heading">
							{activeTitle}
						</span>
						<span class="shrink-0 rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 font-mono text-[10px] text-trs-muted">
							{activeFile?.file ?? activeFileId}
						</span>
						<span class="shrink-0 text-trs-muted">
							({visibleEntries.length} {loc({ en: 'scenes', ja: '件', vi: 'cảnh' })})
						</span>
					</div>

					<div class="flex flex-wrap items-center gap-2">
						<div class="relative">
							<Search class="pointer-events-none absolute top-2 left-2.5 size-3.5 text-trs-muted" />
							<input
								type="text"
								bind:value={entrySearch}
								placeholder={loc({
									en: 'Search inside script…',
									ja: 'スクリプト内を検索…',
									vi: 'Tìm trong kịch bản…'
								})}
								class="w-52 rounded-lg border border-trs-border bg-trs-bg/60 py-1.5 pr-3 pl-8 text-xs text-trs-ink placeholder:text-trs-muted focus:border-trs-gold"
							/>
						</div>
						<label class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface-alt px-2.5 py-1.5 font-semibold text-trs-ink">
							<input type="checkbox" bind:checked={showMetadata} class="rounded text-[#a47418]" />
							<span>{loc({ en: 'Metadata', ja: 'メタデータ', vi: 'Dữ liệu phụ' })}</span>
						</label>
					</div>
				</div>

				{#if activeUnusedInfo}
					<div class="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-amber-700/45 bg-amber-50/90 px-4 py-3 text-xs text-amber-950">
						<div class="flex min-w-0 flex-1 items-start gap-2.5">
							<Archive class="mt-0.5 size-4 shrink-0 text-amber-800" aria-hidden="true" />
							<div class="space-y-0.5">
								<div class="font-display font-bold text-amber-900">
									{loc(activeUnusedInfo.badge)}
								</div>
								<p class="leading-relaxed">
									{loc(activeUnusedInfo.reason)}
								</p>
							</div>
						</div>
						<a
							href="{base}/unused/"
							class="shrink-0 rounded-lg border border-amber-700/40 bg-[#efe4c2] px-2.5 py-1 text-[11px] font-bold text-[#2b1e10] transition hover:border-[#6e440c] hover:bg-[#c89a3c]"
						>
							{t('nav.unused')} →
						</a>
					</div>
				{/if}

				{#if fileLoading}
					<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
				{:else if visibleEntries.length === 0}
					<div class="trs-card p-10 text-center text-sm text-trs-muted">
						<MessageSquareText class="mx-auto mb-2 size-7 text-trs-gold/60" />
						{t('app.noResults')}
					</div>
				{:else}
					{#if visibleEntries.length > 1}
						<div class="trs-card flex flex-wrap items-center gap-1.5 px-3 py-2 text-xs">
							<span class="mr-1 font-bold tracking-wide text-trs-muted uppercase">
								{loc({ en: 'Scenes:', ja: 'シーン:', vi: 'Cảnh:' })}
							</span>
							{#each visibleEntries as entry}
								{@const sNum = entry.index + 1}
								<a
									href="#{activeFileId}/scene-{sNum}"
									onclick={(e) => {
										e.preventDefault();
										selectScene(sNum);
									}}
									class="rounded border px-2 py-0.5 font-mono text-[11px] font-bold transition {activeSceneNum === sNum
										? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
										: 'border-trs-border bg-trs-surface text-trs-heading hover:border-trs-gold hover:bg-trs-gold-soft/60'}"
								>
									#{sNum}
								</a>
							{/each}
						</div>
					{/if}
					<div class="space-y-4">
						{#each visibleEntries as entry}
							{@const alignedTurns = getAlignedTurns(entry, entrySearch.trim().toLowerCase())}
							{#if alignedTurns.length > 0}
								{@const sNum = entry.index + 1}
								<article
									id="scene-{sNum}"
									class="trs-scroll-frame scroll-mt-24 overflow-hidden p-4 {activeSceneNum === sNum
										? 'ring-2 ring-trs-gold'
										: ''} {entry.isMetadata
										? 'opacity-75'
										: ''}"
								>
									<div class="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-trs-border pb-2">
										<div class="flex flex-wrap items-center gap-2">
											<a
												href="#{activeFileId}/scene-{sNum}"
												onclick={(e) => {
													e.preventDefault();
													selectScene(sNum);
												}}
												class="inline-flex items-center gap-1 font-display text-xs font-bold tracking-wide text-trs-heading uppercase hover:underline"
												title="Jump / copy #{activeFileId}/scene-{sNum}"
											>
												<span>Scene #{sNum}</span>
												<span class="font-mono text-[11px] text-trs-muted">#</span>
											</a>
											{#if isUnusedDialogueScene(activeFileId, entry.recordId)}
												<span class="rounded-full border border-amber-700/45 bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-900">
													{loc({ en: 'Unused / Cut Scene', ja: '未使用・没シーン', vi: 'Cảnh bị cắt / Chưa dùng' })}
												</span>
											{/if}
										</div>
										<div class="flex items-center gap-1.5 font-mono text-[11px] text-trs-muted">
											<span>Record {entry.recordId}</span>
											<span>·</span>
											<span>{alignedTurns.length} {alignedTurns.length === 1 ? 'line' : 'turns'}</span>
											{#if entry.isMetadata}
												<span class="rounded border border-trs-border bg-trs-surface-alt px-1.5 py-0.5 text-[10px]">
													meta
												</span>
											{/if}
										</div>
									</div>

									<!-- Alternating Left / Right PS1 Conversation Stage -->
									<div class="space-y-3">
										{#each alignedTurns as { side, turn }}
											{@const char = turn.speakerCharId ? charsById.get(turn.speakerCharId) ?? null : null}
											{@const portraitPath = resolvePortraitPath(turn, char)}
											{@const speakerLabel = turn.speakerName
												? loc(turn.speakerName)
												: char
													? loc(char.name)
													: loc({ en: 'Narrator', ja: 'ナレーション', vi: 'Dẫn chuyện' })}
											{@const isBf = Boolean(portraitPath?.includes('portraits_bf'))}
											<div
												class="flex items-start gap-3 {side === 'right'
													? 'flex-row-reverse'
													: 'flex-row'}"
											>
												<!-- Uniform Aligned Portrait Column (w-20 shrink-0) -->
												<div class="flex w-20 shrink-0 flex-col items-center gap-1 text-center">
													{#if char}
														<button
															type="button"
															onclick={() => (inspectedChar = char)}
															title={t('status.clickDetails')}
															class="group flex flex-col items-center gap-1 focus:outline-none"
														>
															<PortraitBox
																portraitId={char.portraitId}
																{portraitPath}
																alt={speakerLabel}
																size="md"
																transparentBg={isBf}
																tone={char.role === 'boss' ? 'boss' : char.isPlayable ? 'ally' : 'gold'}
																class="transition group-hover:scale-105 group-hover:ring-2 group-hover:ring-trs-gold"
															/>
															<span class="w-20 truncate text-[11px] font-bold text-trs-heading group-hover:underline">
																{speakerLabel}
															</span>
														</button>
													{:else}
														<PortraitBox
															{portraitPath}
															alt={speakerLabel}
															size="md"
															transparentBg={isBf}
															tone="gold"
														/>
														<span class="w-20 truncate text-[11px] font-bold text-trs-heading">
															{speakerLabel}
														</span>
													{/if}
												</div>

												<!-- Speech Bubble -->
												<div class="trs-scroll-inset min-w-0 flex-1 p-3">
													{#if viewMode === 'single'}
														{@const fbTag = fallbackLangTag(turn.text)}
														{#if fbTag}
															<span
																title={loc({
																	en: `Original ${fbTag} text shown (not translated in ROM/patch)`,
																	ja: `未翻訳のため ${fbTag} 原文を表示しています`,
																	vi: `Hiển thị bản ${fbTag} do ROM/bản dịch không có nội dung cho mục này`
																})}
																class="mb-1 inline-block rounded border border-[#b8a567] bg-[#efe4c2] px-1.5 py-0.5 text-[10px] font-bold tracking-wider text-[#6e440c]"
															>
																{fbTag}
															</span>
														{/if}
														<p class="text-[15px] leading-relaxed whitespace-pre-line text-trs-ink">
															{loc(turn.text) || '—'}
														</p>
													{:else}
														<div class="grid grid-cols-1 gap-2.5 md:grid-cols-3">
															<div class="rounded border border-trs-border/70 bg-trs-surface p-2">
																<div class="mb-0.5 text-[10px] font-bold tracking-wider text-trs-heading uppercase">
																	English
																</div>
																<p class="text-xs leading-relaxed whitespace-pre-line text-trs-ink">
																	{turn.text.en || '—'}
																</p>
															</div>
															<div class="rounded border border-trs-border/70 bg-trs-surface p-2">
																<div class="mb-0.5 text-[10px] font-bold tracking-wider text-trs-heading uppercase">
																	日本語 (JP)
																</div>
																<p class="text-xs leading-relaxed whitespace-pre-line text-trs-ink">
																	{turn.text.ja || '—'}
																</p>
															</div>
															<div class="rounded border border-trs-border/70 bg-trs-surface p-2">
																<div class="mb-0.5 text-[10px] font-bold tracking-wider text-trs-heading uppercase">
																	Tiếng Việt (VN)
																</div>
																<p class="text-xs leading-relaxed whitespace-pre-line text-trs-ink">
																	{turn.text.vi || '—'}
																</p>
															</div>
														</div>
													{/if}
												</div>
											</div>
										{/each}
									</div>
								</article>
							{/if}
						{/each}
					</div>
				{/if}
			</section>
		</div>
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
				charactersById={charsById}
				onSelectCharacter={(id) => {
					const next = charsById.get(id);
					if (next) inspectedChar = next;
				}}
				onClose={() => (inspectedChar = null)}
			/>
		</div>
	</div>
{/if}
