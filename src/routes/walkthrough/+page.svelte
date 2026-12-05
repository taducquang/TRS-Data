<script lang="ts">
	import { onMount } from 'svelte';
	import { base } from '$app/paths';
	import {
		ArrowUp,
		BookOpen,
		ChevronDown,
		ChevronRight,
		ChevronsDownUp,
		ChevronsUpDown,
		ExternalLink,
		Image as ImageIcon,
		Map as MapIcon,
		MapPin,
		MessageSquareText,
		Search,
		Shield,
		Swords,
		Users,
		X
	} from 'lucide-svelte';
	import CharacterHoverCard from '$lib/components/CharacterHoverCard.svelte';
	import CharacterStatusSheet from '$lib/components/CharacterStatusSheet.svelte';
	import DialogueModal from '$lib/components/DialogueModal.svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import { assetUrl, fetchData } from '$lib/utils/assets';
	import { itemIconIndex, skillIconStyle, spriteIconStyle } from '$lib/utils/icons';
	import type {
		Character,
		DialogueIndexEntry,
		LocalizedText,
		MapIndexEntry,
		RelationshipsData,
		TrsClass,
		TrsItem,
		TrsSkill,
		WalkthroughChapter,
		WalkthroughData
	} from '$lib/types';

	type ActId = 'all' | 'act1' | 'act2' | 'act3' | 'act4' | 'endings';
	type RouteFilter = 'all' | 'Pre-split' | 'Runan' | 'Holmes' | 'Merged' | 'Story';

	interface CoordPoint {
		x: number;
		y: number;
	}

	interface CoordHighlight {
		chapterId: string;
		mapId: string;
		title: string;
		from: CoordPoint;
		to: CoordPoint | null;
		area?: { x1: number; y1: number; x2: number; y2: number } | null;
		label: string;
	}

	interface MapUnitPin {
		charId: number;
		name: LocalizedText;
		portraitPath: string | null;
		kind: 'boss' | 'recruit' | 'both';
		x: number;
		y: number;
		offsetX: number;
	}

	let showMapUnitPins = $state(true);

	function buildChapterUnitPins(ch: WalkthroughChapter): MapUnitPin[] {
		const byChar = new Map<
			number,
			{
				charId: number;
				name: LocalizedText;
				portraitPath: string | null;
				kind: 'boss' | 'recruit' | 'both';
				x: number;
				y: number;
			}
		>();

		for (const rec of ch.recruits ?? []) {
			if (rec.isNewRecruit === false) continue;
			if (!rec.charId || rec.mapX == null || rec.mapY == null) continue;
			byChar.set(rec.charId, {
				charId: rec.charId,
				name: rec.name,
				portraitPath: rec.portraitPath,
				kind: 'recruit',
				x: rec.mapX,
				y: rec.mapY
			});
		}

		for (const boss of ch.bosses ?? []) {
			if (!boss.charId || boss.mapX == null || boss.mapY == null) continue;
			const existing = byChar.get(boss.charId);
			if (existing) {
				existing.kind = 'both';
			} else {
				byChar.set(boss.charId, {
					charId: boss.charId,
					name: boss.name,
					portraitPath: boss.portraitPath,
					kind: 'boss',
					x: boss.mapX,
					y: boss.mapY
				});
			}
		}

		const byCoord = new Map<string, number[]>();
		const list = [...byChar.values()];
		for (let i = 0; i < list.length; i++) {
			const k = `${list[i].x},${list[i].y}`;
			const arr = byCoord.get(k);
			if (arr) arr.push(i);
			else byCoord.set(k, [i]);
		}

		return list.map((item, idx) => {
			const group = byCoord.get(`${item.x},${item.y}`) ?? [idx];
			const slotIdx = group.indexOf(idx);
			const offsetX = group.length > 1 ? (slotIdx - (group.length - 1) / 2) * 0.65 : 0;
			return { ...item, offsetX };
		});
	}

	let wtData = $state<WalkthroughData | null>(null);
	let characters = $state<Character[]>([]);
	let classes = $state<TrsClass[]>([]);
	let items = $state<TrsItem[]>([]);
	let skills = $state<TrsSkill[]>([]);
	let relationships = $state<RelationshipsData | null>(null);
	let dialogueMap = $state<Map<string, DialogueIndexEntry>>(new Map());
	let mapIndexMap = $state<Map<string, MapIndexEntry>>(new Map());
	let loading = $state(true);
	let errorMsg = $state('');

	let routeFilter = $state<RouteFilter>('all');
	let actFilter = $state<ActId>('all');
	let searchQuery = $state('');
	let activeChapterId = $state<string>('prologue-bm00-opening-narrative');
	let openChapters = $state<Set<string>>(
		new Set(['prologue-bm00-opening-narrative', 'map-1-bm01-arrival-at-wellt'])
	);
	let inspectedChar = $state<Character | null>(null);
	let activeDialogue = $state<{
		fileId: string;
		title?: LocalizedText | string;
		highlightRecordId?: number | null;
		highlightRecordIds?: number[] | null;
		singleSceneOnly?: boolean;
	} | null>(null);
	let lightboxSrc = $state<string | null>(null);
	let lightboxCaption = $state('');
	let pinnedHighlight = $state<CoordHighlight | null>(null);
	let hoveredHighlight = $state<CoordHighlight | null>(null);
	let activeMapOutOfView = $state(false);

	let activeHighlight = $derived(hoveredHighlight ?? pinnedHighlight);

	function updateActiveMapVisibility() {
		if (typeof window === 'undefined' || !activeHighlight) {
			activeMapOutOfView = false;
			return;
		}
		const el = document.getElementById(`map-banner-${activeHighlight.chapterId}`);
		if (!el) {
			activeMapOutOfView = false;
			return;
		}
		const rect = el.getBoundingClientRect();
		activeMapOutOfView = rect.bottom < 72 || rect.top > window.innerHeight - 60;
	}

	$effect(() => {
		void activeHighlight;
		updateActiveMapVisibility();
	});

	onMount(async () => {
		try {
			const [wt, chars, clss, itms, skls, rels, dlgs, mps] = await Promise.all([
				fetchData<WalkthroughData>('walkthrough.json'),
				fetchData<Character[]>('characters.json'),
				fetchData<TrsClass[]>('classes.json'),
				fetchData<TrsItem[]>('items.json'),
				fetchData<TrsSkill[]>('skills.json'),
				fetchData<RelationshipsData>('relationships.json'),
				fetchData<DialogueIndexEntry[]>('dialogues/index.json'),
				fetchData<MapIndexEntry[]>('maps/index.json')
			]);
			wtData = wt;
			characters = chars;
			classes = clss;
			items = itms;
			skills = skls;
			relationships = rels;
			dialogueMap = new Map(dlgs.map((d) => [d.id, d]));
			mapIndexMap = new Map(mps.map((m) => [m.mapId.toUpperCase(), m]));

			if (typeof window !== 'undefined') {
				const qChapter = new URLSearchParams(window.location.search).get('chapter');
				const targetId = qChapter || (window.location.hash ? window.location.hash.slice(1) : '');
				if (targetId) {
					activeChapterId = targetId;
					openChapters = new Set([...openChapters, targetId]);
					setTimeout(() => {
						document.getElementById(targetId)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
					}, 80);
				}
			}
		} catch (err) {
			errorMsg = err instanceof Error ? err.message : t('app.error');
		} finally {
			loading = false;
		}
	});

	let charById = $derived(new Map(characters.map((c) => [c.id, c])));
	let classById = $derived(new Map(classes.map((c) => [c.id, c])));
	let itemById = $derived(new Map(items.map((i) => [i.id, i])));
	let skillById = $derived(new Map(skills.map((s) => [s.id, s])));

	let charByPortrait = $derived.by(() => {
		const map = new Map<string, Character>();
		for (const c of characters) {
			if (c.portraitId && !map.has(c.portraitId)) {
				map.set(c.portraitId, c);
			}
		}
		return map;
	});

	function resolveChapterAct(ch: WalkthroughChapter): Exclude<ActId, 'all' | 'endings'> {
		const id = ch.id;
		if (
			id.startsWith('prologue-') ||
			id.startsWith('interlude-wellt-') ||
			id.startsWith('interlude-port-torus-')
		) {
			return 'act1';
		}
		if (id.startsWith('second-route-split')) return 'act3';
		if (id.startsWith('third-final-route-split')) return 'act4';
		const m = id.match(/^map-(\d+)/);
		if (m) {
			const n = Number(m[1]);
			if (n <= 10) return 'act1';
			if (n <= 20) return 'act2';
			if (n <= 30) return 'act3';
			return 'act4';
		}
		return 'act1';
	}

	function chapterSortOrder(ch: WalkthroughChapter, originalIdx: number): number {
		if (ch.id === 'second-route-split-after-map-23-clear') return 27.5;
		if (ch.id === 'third-final-route-split-after-map-30-before-map-31-at-lazeria') return 35.5;
		return originalIdx;
	}

	let orderedChapters = $derived.by(() => {
		if (!wtData) return [];
		return wtData.chapters
			.map((ch, idx) => ({ ch, order: chapterSortOrder(ch, idx) }))
			.sort((a, b) => a.order - b.order)
			.map((x) => x.ch);
	});

	let filteredChapters = $derived.by(() => {
		if (actFilter === 'endings') return [];
		const q = searchQuery.trim().toLowerCase();
		return orderedChapters.filter((ch) => {
			if (routeFilter !== 'all' && ch.route !== routeFilter) return false;
			if (actFilter !== 'all' && resolveChapterAct(ch) !== actFilter) return false;
			if (q) {
				const hay = [
					ch.id,
					ch.mapId ?? '',
					ch.route,
					typeof ch.title === 'string' ? ch.title : `${ch.title.en} ${ch.title.ja} ${ch.title.vi}`,
					typeof ch.objective === 'string'
						? ch.objective
						: `${ch.objective.en} ${ch.objective.ja} ${ch.objective.vi}`,
					ch.badges.join(' '),
					ch.tactics ? `${ch.tactics.en} ${ch.tactics.ja} ${ch.tactics.vi}` : ''
				]
					.join(' ')
					.toLowerCase();
				if (!hay.includes(q)) return false;
			}
			return true;
		});
	});

	function resolveDialogueEntry(mapId: string | null): DialogueIndexEntry | null {
		if (!mapId) return null;
		const idxMeta = mapIndexMap.get(mapId.toUpperCase());
		if (idxMeta?.dialogueFileId && dialogueMap.has(idxMeta.dialogueFileId)) {
			return dialogueMap.get(idxMeta.dialogueFileId) ?? null;
		}
		return null;
	}

	function rewriteAssetUrlsInHtml(htmlStr: string): string {
		return htmlStr
			.replace(/\bWellt\b/g, 'Welt')
			.replace(/\bKodda\s*\(Codha\)/gi, 'Codha')
			.replace(/\bCodha\s*\(Kodda\)/gi, 'Codha')
			.replace(/src="assets\/([^"]+)"/g, (_, p1) => `src="${assetUrl(`assets/${p1}`)}"`);
	}

	function escapeRegex(s: string): string {
		return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
	}

	let entityIconLookup = $derived.by(() => {
		const lang = i18n.lang;
		const map = new Map<string, string>();
		const activeItems = items.filter((it) => it.id >= 1 && it.id <= 204);
		const itemByIdLocal = new Map(activeItems.map((it) => [it.id, it]));

		const registerName = (name: string | undefined | null, style: string, minLen = 2) => {
			if (!name) return;
			const clean = name.trim();
			if (clean.length < minLen || clean === 'C7') return;
			if (!map.has(clean)) map.set(clean, style);
			if (
				clean.startsWith('*') ||
				clean.startsWith('☆') ||
				clean.startsWith('★') ||
				clean.startsWith('@')
			) {
				const bare = clean.slice(1).trim();
				if (bare.length >= minLen) {
					for (const star of ['★', '☆', '*', '@']) {
						const variant = `${star}${bare}`;
						if (!map.has(variant)) map.set(variant, style);
					}
					const noBareStarNames = new Set(['Save', 'Reeve', 'Canaan', 'Salia', 'Leda']);
					if (!noBareStarNames.has(bare) && !map.has(bare)) {
						map.set(bare, style);
					}
				}
			}
		};

		for (const it of activeItems) {
			const style = spriteIconStyle(itemIconIndex(it), 1);
			registerName(it.name[lang], style, lang === 'ja' ? 2 : 3);
		}

		// Common fan-translation & alternate EN/VI aliases mapped to ROM item IDs
		if (lang === 'en') {
			const enAliases: Array<[string, number]> = [
				['Dagger', 1],
				['Iron Greatsword', 7],
				['Steel Greatsword', 8],
				['Kill Blade', 9],
				['Killer Blade', 9],
				['Master Sword', 11],
				['Shield Sword', 12],
				['Thunder Sword', 13],
				['Sword Breaker', 14],
				['Armor Killer', 16],
				['Thief Sword', 17],
				['Holy Sword', 19],
				['Mainstar', 21],
				['Sol Sword', 24],
				['Solar Sword', 24],
				['Luna Sword', 25],
				['Stella Sword', 26],
				['Reeve Sword', 27],
				['☆Reeve', 27],
				['Canaan Sword', 28],
				['☆Canaan', 28],
				['Salia Sword', 29],
				['☆Salia', 29],
				['Leda Sword', 30],
				['☆Leda', 30],
				['Master Spear', 36],
				['Needle Spear', 38],
				['Lance', 39],
				['Canaan Lance', 40],
				['Devil Spear', 43],
				['Dragon Spear', 44],
				['Scissor Axe', 51],
				['Hatchet', 52],
				['Pole Axe', 54],
				['Devil Claw', 55],
				['Devil Hand', 58],
				['Shield Axe', 60],
				['Dragon Axe', 61],
				['Master Axe', 62],
				['Shortbow', 64],
				['Short Bow', 64],
				['Hand Bow', 64],
				['Dragon Arrow', 68],
				['Harpy Rod', 69],
				['Master Bow', 70],
				['Long Bow', 71],
				['Repeater Bow', 73],
				['Repeating Bow', 73],
				['Repeat Bow', 73],
				['Arbanrest', 74],
				['Spinning Bow', 75],
				['Gatling Bow', 76],
				['Quin Krane', 77],
				['Quin Crane', 77],
				['Quincrane', 77],
				['Quincrain', 77],
				['Stone Hedge', 78],
				['Stonehenge', 78],
				['Hellfire', 81],
				['Bolganon', 82],
				['Lightning', 86],
				['Brenthunder', 87],
				['God Hand', 88],
				['Evil Thunder', 89],
				['Windergust', 92],
				['Sonnenblume', 95],
				['Prelude', 98],
				['Evil Worm', 100],
				['Janura', 101],
				['Tomaharn', 104],
				['Bau Crash', 109],
				['Bow Crash', 109],
				['Dark Breath', 111],
				['Breath S', 110],
				['Breath L', 112],
				['Long Breath', 112],
				['Heal Staff', 113],
				['Healing Staff', 113],
				['Physic Staff', 114],
				['Far-Healing Staff', 114],
				['Far-Healing', 114],
				['Save Staff', 115],
				['Memory Staff', 115],
				['Repair Staff', 116],
				['Shield Staff', 117],
				['Anti-Evil Staff', 118],
				['Silence Staff', 119],
				['Power Staff', 120],
				['Magic Staff', 121],
				['Zombie Staff', 122],
				['Skeleton Staff', 123],
				['Ogre Staff', 124],
				['Gargoyle Staff', 125],
				['Harpy Staff', 126],
				['Golem Staff', 127],
				['Warp Staff', 128],
				['Salia Tome', 156],
				['Holy Dragon Scale', 159],
				['Holy Scale', 159],
				['Healing Fruit', 130],
				['Healing Drop', 131],
				['Amulet', 132],
				['Amulets', 132],
				['Knight Proof', 133],
				['Hero Proof', 134],
				['Saint Proof', 135],
				['Sage Proof', 135],
				['Dagon Key', 137],
				['Guild Key', 138],
				['☆Guild Key', 138],
				['★Guild Key', 138],
				['POW Plus', 147],
				['SKL Plus', 148],
				['AGI Plus', 149],
				['LUK Plus', 150],
				['DEF Plus', 151],
				['MAG Plus', 152],
				['MHP Plus', 153],
				['MOV Plus', 154],
				['Dragon Mail', 158],
				['Dragon Scale', 159],
				['Gold Bag', 169],
				['Repair Hammer', 170],
				['★Elixir', 172],
				['☆Elixir', 172],
				['Pegasus Flute', 174],
				['Guilty Heart', 188],
				['Move Again Scroll', 191],
				['Move Again Book', 191],
				['Re-Move Manual', 191],
				['Super Proof', 201],
				['Super Scroll', 201],
				["Lan's Mirror", 202],
				["Ran's Mirror", 202],
				['WLV Plus', 203],
				['Dragon Flute', 204]
			];
			for (const [alias, iid] of enAliases) {
				const it = itemByIdLocal.get(iid);
				if (it) registerName(alias, spriteIconStyle(itemIconIndex(it), 1), 3);
			}
			const enSkillAliases: Array<[string, number]> = [
				['Locktouch', 19],
				['Move Again', 17],
				['Re-Move', 17]
			];
			for (const [alias, sid] of enSkillAliases) {
				const sk = skills.find((s) => s.id === sid);
				if (sk) registerName(alias, skillIconStyle(sk.iconIndex ?? 208, 1), 3);
			}
		} else if (lang === 'ja') {
			const seaSkill = skills.find((s) => s.id === 35);
			if (seaSkill) registerName('海戦士', skillIconStyle(seaSkill.iconIndex ?? 16, 1), 2);
			const warpStaff = itemByIdLocal.get(128);
			if (warpStaff) registerName('ワープの杖', spriteIconStyle(itemIconIndex(warpStaff), 1), 2);
		} else if (lang === 'vi') {
			const seaSkill = skills.find((s) => s.id === 35);
			if (seaSkill) registerName('Chiến binh biển', skillIconStyle(seaSkill.iconIndex ?? 16, 1), 3);
		}

		for (const sk of skills) {
			const style = skillIconStyle(sk.iconIndex ?? 208, 1);
			registerName(sk.name[lang], style, lang === 'ja' ? 2 : 3);
		}

		const keys = [...map.keys()].sort((a, b) => b.length - a.length);
		if (keys.length === 0) return { map, regex: null as RegExp | null };
		const body = keys.map(escapeRegex).join('|');
		const regex =
			lang === 'ja'
				? new RegExp(`([★☆*@])?(${body})( ?[*★☆])?`, 'g')
				: new RegExp(
						`(?<![A-Za-zÀ-ỹ0-9_])([★☆*@])?(${body})(?![A-Za-zÀ-ỹ0-9_])( ?[*★☆](?![A-Za-zÀ-ỹ0-9_*]))?`,
						'g'
					);
		return { map, regex };
	});

	function injectEntityIcons(htmlStr: string): string {
		const { map, regex } = entityIconLookup;
		if (!regex || map.size === 0) return htmlStr;
		const stripStars = (s: string) =>
			s
				.replace(/^[★☆*@]/, '')
				.replace(/ ?[*★☆]$/, '')
				.trim();
		// Unwrap redundant <code>ItemName</code> when the whole code span is a single known item/skill
		const normalized = htmlStr.replace(/<code>([^<]{2,45})<\/code>/g, (full, inner) => {
			const trimmed = inner.trim();
			return map.has(trimmed) || map.has(stripStars(trimmed)) ? trimmed : full;
		});
		let insideButton = 0;
		return normalized
			.split(/(<[^>]*>)/g)
			.map((part, idx) => {
				if (idx % 2 === 1) {
					if (/^<button\b/i.test(part)) insideButton++;
					else if (/^<\/button>/i.test(part) && insideButton > 0) insideButton--;
					return part;
				}
				if (insideButton > 0 || !part.trim()) return part;
				regex.lastIndex = 0;
				return part.replace(regex, (m, _pre, base) => {
					const style = map.get(base) ?? map.get(m);
					if (!style) return m;
					return `<span class="wt-entity-chip"><span class="wt-entity-icon pixelated" style="${style}" aria-hidden="true"></span><span>${m}</span></span>`;
				});
			})
			.join('');
	}

	function enhanceProseHtml(htmlStr: string, ch: WalkthroughChapter): string {
		let out = rewriteAssetUrlsInHtml(htmlStr);
		if (ch.mapId) {
			const meta = mapIndexMap.get(ch.mapId.toUpperCase());
			const maxX = meta?.tilesX ?? 64;
			const maxY = meta?.tilesY ?? 64;
			const unwrapped = out
				.replace(
					/<code>\s*(\(\s*\d{1,2}\s*,\s*\d{1,2}\s*\)(?:\s*(?:-|&gt;|→|–)+\s*\(\s*\d{1,2}\s*,\s*\d{1,2}\s*\))?)\s*<\/code>/gi,
					'$1'
				)
				.replace(
					/<code>\s*(\(\s*\d{1,2}\s*,\s*\d{1,2}\s*\))\s*<\/code>\s*–\s*<code>\s*(\(\s*\d{1,2}\s*,\s*\d{1,2}\s*\))\s*<\/code>/gi,
					'$1–$2'
				);
			const coordRe =
				/\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\)(?:\s*((?:-|&gt;|→)+|–)\s*\(\s*(\d{1,2})\s*,\s*(\d{1,2})\s*\))?/g;
			out = unwrapped
				.split(/(<[^>]*>)/g)
				.map((part, idx) => {
					if (idx % 2 === 1) return part;
					return part.replace(coordRe, (full, sx1, sy1, sep, sx2, sy2) => {
						const x1 = Number(sx1);
						const y1 = Number(sy1);
						if (x1 < 0 || y1 < 0 || x1 >= maxX || y1 >= maxY) return full;
						if (sx2 !== undefined && sy2 !== undefined) {
							const x2 = Number(sx2);
							const y2 = Number(sy2);
							if (x2 < 0 || y2 < 0 || x2 >= maxX || y2 >= maxY) return full;
							if (sep === '–') {
								const minX = Math.min(x1, x2);
								const maxAreaX = Math.max(x1, x2);
								const minY = Math.min(y1, y2);
								const maxAreaY = Math.max(y1, y2);
								return `<button type="button" class="wt-coord-btn" data-chapter-id="${ch.id}" data-map-id="${ch.mapId}" data-coord="${minX},${minY}" data-area="${minX},${minY},${maxAreaX},${maxAreaY}">🗺️ (${x1},${y1})–(${x2},${y2})</button>`;
							}
							return `<button type="button" class="wt-coord-btn" data-chapter-id="${ch.id}" data-map-id="${ch.mapId}" data-coord="${x1},${y1}" data-from="${x1},${y1}" data-to="${x2},${y2}">📍 (${x1},${y1}) → (${x2},${y2})</button>`;
						}
						return `<button type="button" class="wt-coord-btn" data-chapter-id="${ch.id}" data-map-id="${ch.mapId}" data-coord="${x1},${y1}">📍 (${x1},${y1})</button>`;
					});
				})
				.join('');
		}

		// Attach interactive House / Event Dialogue pop-up button on spot <li> rows
		const spotDlgs = ch.spotDialogues;
		if (spotDlgs && Object.keys(spotDlgs).length > 0) {
			const dlgLabel = loc({ en: 'Dialogue', ja: '会話', vi: 'Hội thoại' });
			out = out.replace(/<li>([\s\S]*?)<\/li>/g, (full, inner) => {
				if (inner.includes('wt-dlg-btn')) return full;
				const coordMatches = [...inner.matchAll(/data-coord="(\d+,\d+)"/g)];
				for (const cm of coordMatches) {
					const coord = cm[1];
					const sd = spotDlgs[coord];
					if (sd && sd.fileId && sd.sceneIds?.length) {
						const kindAttr = (sd.kind ?? 'Event').replace(/"/g, '&quot;');
						const btn = ` <button type="button" class="wt-dlg-btn" data-dlg-file="${sd.fileId}" data-dlg-scenes="${sd.sceneIds.join(',')}" data-dlg-coord="${coord}" data-dlg-kind="${kindAttr}">💬 ${dlgLabel}</button>`;
						return `<li>${inner}${btn}</li>`;
					}
				}
				return full;
			});
		}

		return injectEntityIcons(out);
	}

	function parseCoordBtn(btn: HTMLElement, ch: WalkthroughChapter): CoordHighlight | null {
		const mapId = btn.dataset.mapId || ch.mapId;
		if (!mapId) return null;
		if (btn.dataset.area) {
			const [ax1, ay1, ax2, ay2] = btn.dataset.area.split(',').map(Number);
			if ([ax1, ay1, ax2, ay2].every(Number.isFinite)) {
				const area = {
					x1: Math.min(ax1, ax2),
					y1: Math.min(ay1, ay2),
					x2: Math.max(ax1, ax2),
					y2: Math.max(ay1, ay2)
				};
				return {
					chapterId: ch.id,
					mapId,
					title: loc(ch.title),
					from: { x: area.x1, y: area.y1 },
					to: null,
					area,
					label: `(${area.x1},${area.y1})–(${area.x2},${area.y2})`
				};
			}
		}
		const rawFrom = btn.dataset.from || btn.dataset.coord || '';
		const [fx, fy] = rawFrom.split(',').map(Number);
		if (!Number.isFinite(fx) || !Number.isFinite(fy)) return null;
		let to: CoordPoint | null = null;
		if (btn.dataset.to) {
			const [tx, ty] = btn.dataset.to.split(',').map(Number);
			if (Number.isFinite(tx) && Number.isFinite(ty)) to = { x: tx, y: ty };
		}
		const label = to ? `(${fx},${fy}) → (${to.x},${to.y})` : `(${fx},${fy})`;
		return {
			chapterId: ch.id,
			mapId,
			title: loc(ch.title),
			from: { x: fx, y: fy },
			to,
			area: null,
			label
		};
	}

	function handleProseMouseOver(e: MouseEvent | FocusEvent, ch: WalkthroughChapter) {
		const btn = (e.target as HTMLElement | null)?.closest('button.wt-coord-btn') as HTMLElement | null;
		if (!btn) return;
		const parsed = parseCoordBtn(btn, ch);
		if (parsed) {
			hoveredHighlight = parsed;
		}
	}

	function handleProseMouseOut(e: MouseEvent | FocusEvent) {
		const btn = (e.target as HTMLElement | null)?.closest('button.wt-coord-btn');
		if (!btn) return;
		const related = (e as MouseEvent).relatedTarget as HTMLElement | null;
		if (related?.closest('button.wt-coord-btn') === btn) return;
		hoveredHighlight = null;
	}

	function handleProseClick(e: MouseEvent, ch: WalkthroughChapter) {
		const dlgBtn = (e.target as HTMLElement | null)?.closest('button.wt-dlg-btn') as HTMLElement | null;
		if (dlgBtn) {
			e.preventDefault();
			e.stopPropagation();
			const fileId = dlgBtn.dataset.dlgFile;
			if (!fileId) return;
			const scenes = (dlgBtn.dataset.dlgScenes ?? '')
				.split(',')
				.map((s) => Number(s.trim()))
				.filter((n) => Number.isFinite(n));
			const coord = dlgBtn.dataset.dlgCoord ?? '';
			const kind = dlgBtn.dataset.dlgKind ?? 'Event';
			const idxEntry = dialogueMap.get(fileId);
			const baseTitle = idxEntry?.title ? loc(idxEntry.title) : fileId;
			activeDialogue = {
				fileId,
				highlightRecordId: scenes[0] ?? null,
				highlightRecordIds: scenes,
				singleSceneOnly: scenes.length > 0,
				title: coord ? `${baseTitle} — ${kind} (${coord})` : baseTitle
			};
			return;
		}
		const btn = (e.target as HTMLElement | null)?.closest('button.wt-coord-btn') as HTMLElement | null;
		if (!btn) return;
		e.preventDefault();
		e.stopPropagation();
		const parsed = parseCoordBtn(btn, ch);
		if (!parsed) return;
		if (
			pinnedHighlight &&
			pinnedHighlight.chapterId === parsed.chapterId &&
			pinnedHighlight.label === parsed.label
		) {
			pinnedHighlight = null;
		} else {
			pinnedHighlight = parsed;
		}
	}

	function clearCoordPin() {
		pinnedHighlight = null;
		hoveredHighlight = null;
		activeMapOutOfView = false;
	}

	function scrollToHighlightMap(chapterId: string) {
		const el = document.getElementById(`map-banner-${chapterId}`);
		el?.scrollIntoView({ behavior: 'smooth', block: 'center' });
	}

	let endingsCardsHtml = $derived.by(() => {
		if (!wtData?.endingsHtml) return '';
		const firstDetails = wtData.endingsHtml.indexOf('<details');
		const raw = firstDetails >= 0 ? wtData.endingsHtml.slice(firstDetails) : '';
		return rewriteAssetUrlsInHtml(raw);
	});

	function toggleChapter(id: string) {
		activeChapterId = id;
		const next = new Set(openChapters);
		if (next.has(id)) {
			next.delete(id);
		} else {
			next.add(id);
		}
		openChapters = next;
	}

	function expandAll() {
		openChapters = new Set(filteredChapters.map((c) => c.id));
	}

	function collapseAll() {
		openChapters = new Set();
	}

	function jumpToChapter(id: string) {
		activeChapterId = id;
		const next = new Set(openChapters);
		next.add(id);
		openChapters = next;
		setTimeout(() => {
			document.getElementById(id)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
		}, 20);
	}

	function routeBadgeStyle(route: string): string {
		switch (route) {
			case 'Pre-split':
				return 'border-amber-700/35 bg-amber-100 text-amber-900';
			case 'Runan':
				return 'border-rose-700/35 bg-rose-100 text-rose-900';
			case 'Holmes':
				return 'border-sky-700/35 bg-sky-100 text-sky-900';
			case 'Merged':
				return 'border-emerald-700/35 bg-emerald-100 text-emerald-900';
			default:
				return 'border-purple-700/35 bg-purple-100 text-purple-900';
		}
	}

	const actLabels: Record<ActId, LocalizedText> = {
		all: { en: 'All Acts', ja: '全章', vi: 'Tất cả' },
		act1: { en: 'Act I (Prologue–10)', ja: '第1部 (序章〜10章)', vi: 'Hồi I (Mở đầu–10)' },
		act2: { en: 'Act II (11–20)', ja: '第2部 (11〜20章)', vi: 'Hồi II (11–20)' },
		act3: { en: 'Act III (21–30)', ja: '第3部 (21〜30章)', vi: 'Hồi III (21–30)' },
		act4: { en: 'Act IV (31–40)', ja: '第4部 (31〜40章)', vi: 'Hồi IV (31–40)' },
		endings: { en: 'Ending Slides', ja: 'エンディング', vi: 'Kết thúc' }
	};

	const routeLabels: Record<RouteFilter, LocalizedText> = {
		all: { en: 'All Routes', ja: '全ルート', vi: 'Mọi tuyến' },
		'Pre-split': { en: 'Pre-split', ja: '合流前', vi: 'Trước chia quân' },
		Runan: { en: 'Runan', ja: 'リュナン隊', vi: 'Runan' },
		Holmes: { en: 'Holmes', ja: 'ホームズ隊', vi: 'Holmes' },
		Merged: { en: 'Merged', ja: '最終合流', vi: 'Hội quân' },
		Story: { en: 'Splits / Choices', ja: '分岐・選択', vi: 'Chia quân / Lựa chọn' }
	};
</script>

<svelte:head>
	<title>{t('nav.walkthrough')} — {t('app.title')}</title>
</svelte:head>

{#snippet coordOverlay(hl: CoordHighlight, meta: MapIndexEntry, markerSuffix: string)}
	<svg
		viewBox="0 0 {meta.tilesX} {meta.tilesY}"
		preserveAspectRatio="none"
		class="pointer-events-none absolute inset-0 size-full"
	>
		<defs>
			<marker
				id="wt-arrow-{markerSuffix}"
				viewBox="0 0 10 10"
				refX="7"
				refY="5"
				markerWidth="4.5"
				markerHeight="4.5"
				orient="auto-start-reverse"
			>
				<path d="M 0 1 L 10 5 L 0 9 z" fill="#f59e0b" stroke="#2b1e10" stroke-width="1" />
			</marker>
		</defs>
		{#if hl.area}
			<rect
				x={hl.area.x1 - 0.12}
				y={hl.area.y1 - 0.12}
				width={hl.area.x2 - hl.area.x1 + 1.24}
				height={hl.area.y2 - hl.area.y1 + 1.24}
				rx="0.2"
				fill="none"
				stroke="#fde047"
				stroke-width="2.5"
				vector-effect="non-scaling-stroke"
			/>
			<rect
				x={hl.area.x1}
				y={hl.area.y1}
				width={hl.area.x2 - hl.area.x1 + 1}
				height={hl.area.y2 - hl.area.y1 + 1}
				fill="rgba(220, 38, 38, 0.28)"
				stroke="#ef4444"
				stroke-width="2.5"
				vector-effect="non-scaling-stroke"
			/>
		{:else if hl.to}
			<rect
				x={hl.from.x}
				y={hl.from.y}
				width="1"
				height="1"
				fill="rgba(245, 158, 11, 0.35)"
				stroke="#f59e0b"
				stroke-width="2"
				vector-effect="non-scaling-stroke"
			/>
			<line
				x1={hl.from.x + 0.5}
				y1={hl.from.y + 0.5}
				x2={hl.to.x + 0.5}
				y2={hl.to.y + 0.5}
				stroke="#2b1e10"
				stroke-width="5"
				stroke-linecap="round"
				vector-effect="non-scaling-stroke"
			/>
			<line
				x1={hl.from.x + 0.5}
				y1={hl.from.y + 0.5}
				x2={hl.to.x + 0.5}
				y2={hl.to.y + 0.5}
				stroke="#f59e0b"
				stroke-width="2.5"
				stroke-linecap="round"
				marker-end="url(#wt-arrow-{markerSuffix})"
				vector-effect="non-scaling-stroke"
			/>
			<rect
				x={hl.to.x}
				y={hl.to.y}
				width="1"
				height="1"
				fill="rgba(220, 38, 38, 0.4)"
				stroke="#ef4444"
				stroke-width="3"
				vector-effect="non-scaling-stroke"
			/>
		{:else}
			<rect
				x={hl.from.x - 0.15}
				y={hl.from.y - 0.15}
				width="1.3"
				height="1.3"
				rx="0.2"
				fill="none"
				stroke="#fde047"
				stroke-width="2.5"
				vector-effect="non-scaling-stroke"
			/>
			<rect
				x={hl.from.x}
				y={hl.from.y}
				width="1"
				height="1"
				fill="rgba(220, 38, 38, 0.38)"
				stroke="#ef4444"
				stroke-width="2.5"
				vector-effect="non-scaling-stroke"
			/>
		{/if}
	</svg>
{/snippet}

<svelte:window
	onscroll={updateActiveMapVisibility}
	onresize={updateActiveMapVisibility}
	onkeydown={(e) => {
		if (e.key === 'Escape') {
			if (activeDialogue) activeDialogue = null;
			else if (inspectedChar) inspectedChar = null;
			else if (lightboxSrc) lightboxSrc = null;
			else if (pinnedHighlight || hoveredHighlight) clearCoordPin();
		}
	}}
/>

<div class="space-y-6">
	<!-- Page Heading -->
	<div
		class="flex flex-col gap-4 border-b border-trs-border pb-5 lg:flex-row lg:items-end lg:justify-between"
	>
		<div class="space-y-1.5">
			<nav class="text-xs font-medium text-trs-muted">
				<ol class="flex items-center gap-1.5">
					<li><a href="{base}/" class="hover:text-trs-heading">{t('nav.home')}</a></li>
					<li><ChevronRight class="size-3.5" aria-hidden="true" /></li>
					<li class="text-trs-heading">{t('nav.walkthrough')}</li>
				</ol>
			</nav>
			<h1 class="font-display text-2xl font-bold text-trs-heading sm:text-3xl">
				{loc({
					en: '40-Chapter Campaign Walkthrough',
					ja: '全40章 完全攻略ガイド',
					vi: 'Hướng dẫn Chiến dịch 40 Chương'
				})}
			</h1>
			<p class="max-w-3xl text-sm text-trs-muted">
				{loc({
					en: 'ROM-verified chapter objectives, featured recruits & bosses with interactive status sheets, popup script viewer, shops, and buried treasures.',
					ja: 'SLPS_031.77 / B.BIN検証済みの勝利条件・味方・ボス（ホバー＆ステータスシート対応）・台詞モーダル・ショップ・埋蔵品データ。',
					vi: 'Mục tiêu chương, đồng minh & boss kèm thẻ xem nhanh chỉ số, đọc thoại trực tiếp, cửa hàng và kho báu.'
				})}
			</p>
		</div>

		<div class="flex flex-wrap items-center gap-2">
			<button
				type="button"
				onclick={expandAll}
				class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-3 py-2 text-xs font-semibold text-trs-ink transition hover:border-trs-gold"
			>
				<ChevronsUpDown class="size-4 text-trs-gold-strong" aria-hidden="true" />
				<span>{loc({ en: 'Expand All', ja: 'すべて展開', vi: 'Mở tất cả' })}</span>
			</button>
			<button
				type="button"
				onclick={collapseAll}
				class="inline-flex items-center gap-1.5 rounded-lg border border-trs-border bg-trs-surface px-3 py-2 text-xs font-semibold text-trs-ink transition hover:border-trs-gold"
			>
				<ChevronsDownUp class="size-4 text-trs-gold-strong" aria-hidden="true" />
				<span>{loc({ en: 'Collapse All', ja: 'すべて折りたたむ', vi: 'Thu gọn' })}</span>
			</button>
		</div>
	</div>

	<!-- Filter Toolbar -->
	<div class="trs-card space-y-3 p-4">
		<div class="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
			<div class="relative flex-1">
				<Search
					class="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-trs-muted"
					aria-hidden="true"
				/>
				<input
					type="text"
					bind:value={searchQuery}
					placeholder={loc({
						en: 'Filter chapters by title, BMxx map ID, boss, recruit, or objective…',
						ja: '章タイトル、BMxx、ボス名、加入キャラで絞り込み…',
						vi: 'Lọc chương theo tên, mã bản đồ BMxx, boss hoặc nhân vật thu phục…'
					})}
					class="w-full rounded-lg border border-trs-border bg-trs-bg/60 py-2 pr-9 pl-9 text-sm text-trs-ink placeholder:text-trs-muted focus:border-trs-gold focus:ring-2 focus:ring-trs-gold/30"
				/>
				{#if searchQuery}
					<button
						type="button"
						onclick={() => (searchQuery = '')}
						class="absolute top-1/2 right-2.5 -translate-y-1/2 text-trs-muted hover:text-trs-ink"
						aria-label={t('app.clear')}
					>
						<X class="size-4" />
					</button>
				{/if}
			</div>

			<!-- Route Filters -->
			<div class="flex flex-wrap items-center gap-1.5">
				{#each ['all', 'Pre-split', 'Runan', 'Holmes', 'Merged', 'Story'] as RouteFilter[] as rt}
					<button
						type="button"
						onclick={() => {
							routeFilter = rt;
							if (actFilter === 'endings') actFilter = 'all';
						}}
						class="rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition {routeFilter === rt
							? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10]'
							: 'border-trs-border bg-trs-surface text-trs-muted hover:border-trs-gold/60 hover:text-trs-ink'}"
					>
						{loc(routeLabels[rt])}
					</button>
				{/each}
			</div>
		</div>

		<!-- Act Tabs -->
		<div class="flex flex-wrap items-center gap-1.5 border-t border-trs-border/70 pt-3">
			{#each ['all', 'act1', 'act2', 'act3', 'act4', 'endings'] as ActId[] as aid}
				<button
					type="button"
					onclick={() => (actFilter = aid)}
					class="rounded-md border px-3 py-1.5 text-xs font-semibold transition {actFilter === aid
						? 'border-[#8f7a3e] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
						: 'border-transparent bg-trs-surface-alt text-trs-muted hover:text-trs-ink'}"
				>
					{loc(actLabels[aid])}
				</button>
			{/each}
			<span class="ml-auto text-xs font-medium text-trs-muted">
				{filteredChapters.length} {t('app.results')}
			</span>
		</div>
	</div>

	{#if loading}
		<div class="trs-card p-10 text-center text-sm text-trs-muted">{t('app.loading')}</div>
	{:else if errorMsg}
		<div class="rounded-xl border border-rose-700/40 bg-rose-50 p-6 text-sm text-rose-900">
			{errorMsg}
		</div>
	{:else if wtData}
		<div class="flex flex-col gap-6 lg:flex-row lg:items-start">
			<!-- Sticky Chapter Sidebar (Single activeChapterId highlight!) -->
			<aside
				class="trs-scroll-frame w-full shrink-0 p-3 lg:sticky lg:top-20 lg:max-h-[calc(100vh-6rem)] lg:w-72 lg:overflow-x-hidden lg:overflow-y-auto lg:overscroll-contain"
				aria-label="Chapter Index"
			>
				<div class="mb-2 flex items-center justify-between border-b border-trs-border px-1 pb-2">
					<span class="text-xs font-bold tracking-wider text-trs-heading uppercase">
						{loc({ en: 'Chapter Index', ja: '章インデックス', vi: 'Mục lục chương' })}
					</span>
					<BookOpen class="size-3.5 text-trs-gold-strong" aria-hidden="true" />
				</div>
				<nav class="space-y-0.5">
					{#each filteredChapters as ch (ch.id)}
						{@const isSelected = activeChapterId === ch.id}
						<button
							type="button"
							onclick={() => jumpToChapter(ch.id)}
							aria-current={isSelected ? 'location' : undefined}
							class="flex w-full items-center justify-between gap-2 rounded-md border px-2 py-1.5 text-left text-xs transition {isSelected
								? 'border-[#8f7a3e] bg-[#c89a3c] font-bold text-[#2b1e10] shadow-xs'
								: 'border-transparent text-trs-ink hover:bg-trs-surface-alt'}"
						>
							<span class="truncate">{loc(ch.title)}</span>
							{#if ch.mapId}
								<span
									class="shrink-0 font-mono text-[10px] {isSelected
										? 'font-bold text-[#2b1e10]'
										: 'text-trs-muted'}"
								>
									{ch.mapId}
								</span>
							{/if}
						</button>
					{/each}
					<button
						type="button"
						onclick={() => {
							actFilter = 'all';
							activeChapterId = 'act-endings';
							setTimeout(() => {
								document.getElementById('act-endings')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
							}, 20);
						}}
						class="mt-2 flex w-full items-center justify-between rounded-md border-t border-trs-border/70 px-2 pt-2.5 pb-1 text-xs font-semibold {activeChapterId ===
						'act-endings'
							? 'text-[#6e440c] underline'
							: 'text-trs-heading hover:underline'}"
					>
						<span>{loc(actLabels.endings)}</span>
						<span class="font-mono text-[10px] text-trs-muted">6</span>
					</button>
				</nav>
			</aside>

			<!-- Main Chapter Cards + Ending Slides -->
			<div class="min-w-0 flex-1 space-y-4">
				{#each filteredChapters as ch (ch.id)}
					{@const isOpen = openChapters.has(ch.id)}
					{@const isActive = activeChapterId === ch.id}
					{@const dlgEntry = resolveDialogueEntry(ch.mapId)}
					{@const recruits = ch.recruits ?? []}
					{@const bosses = ch.bosses ?? []}
					{@const resolvedStoryChars = ch.portraits
						.map((pid) => charByPortrait.get(pid))
						.filter((c): c is Character => Boolean(c))}
					<article
						id={ch.id}
						class="trs-card scroll-mt-20 overflow-hidden transition {isActive
							? 'ring-2 ring-[#c89a3c]'
							: isOpen
								? 'ring-1 ring-[#b8a567]'
								: ''}"
					>
						<button
							type="button"
							onclick={() => toggleChapter(ch.id)}
							aria-expanded={isOpen}
							class="flex w-full items-start justify-between gap-4 p-4 text-left transition hover:bg-trs-surface-alt/60 sm:p-5"
						>
							<div class="min-w-0 space-y-1.5">
								<div class="flex flex-wrap items-center gap-2">
									<span class="rounded-full border px-2.5 py-0.5 text-[11px] font-semibold {routeBadgeStyle(ch.route)}">
										{routeLabels[ch.route as RouteFilter] ? loc(routeLabels[ch.route as RouteFilter]) : ch.route}
									</span>
									{#if ch.mapId}
										<span class="rounded-md border border-trs-border bg-trs-surface-alt px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading">
											{ch.mapId}
										</span>
									{/if}
									{#if ch.kind === 'interlude'}
										<span class="rounded-md border border-purple-700/30 bg-purple-100 px-2 py-0.5 text-[11px] font-semibold text-purple-900">
											{loc({ en: 'Interlude / Split', ja: '幕間・部隊編成', vi: 'Chuyển đoạn' })}
										</span>
									{/if}
								</div>
								<h2 class="font-display text-lg font-bold text-trs-heading sm:text-xl">
									{loc(ch.title)}
								</h2>
								{#if ch.objective}
									<p class="text-xs font-medium text-trs-ink sm:text-sm">
										<span class="text-trs-muted">
											{loc({ en: 'Objective:', ja: '勝利条件:', vi: 'Mục tiêu:' })}
										</span>
										{loc(ch.objective)}
									</p>
								{/if}
								{#if ch.summary}
									<p class="text-xs leading-relaxed text-trs-muted">{loc(ch.summary)}</p>
								{/if}
							</div>

							<span class="mt-1 shrink-0 rounded-lg border border-trs-border bg-trs-surface-alt p-1.5 text-trs-muted">
								{#if isOpen}
									<ChevronDown class="size-4" aria-hidden="true" />
								{:else}
									<ChevronRight class="size-4" aria-hidden="true" />
								{/if}
							</span>
						</button>

						{#if isOpen}
							<div class="space-y-4 border-t border-trs-border p-4 sm:p-5">
								<!-- Deep Action Links (Map + In-Place DialogueModal Popup) -->
								{#if ch.mapId || dlgEntry}
									<div class="flex flex-wrap items-center gap-2">
										{#if ch.mapId}
											<a
												href="{base}/maps/?id={ch.mapId}"
												class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-[#c89a3c]/25 px-3 py-1.5 text-xs font-semibold text-trs-heading transition hover:bg-[#c89a3c]/40"
											>
												<MapIcon class="size-3.5" aria-hidden="true" />
												<span>
													{loc({
														en: `Inspect Map ${ch.mapId}`,
														ja: `マップ ${ch.mapId} を開く`,
														vi: `Xem bản đồ ${ch.mapId}`
													})}
												</span>
												<ExternalLink class="size-3" aria-hidden="true" />
											</a>
										{/if}
										{#if dlgEntry}
											<button
												type="button"
												onclick={() =>
													(activeDialogue = {
														fileId: dlgEntry.id,
														title: dlgEntry.title,
														singleSceneOnly: false
													})}
												class="inline-flex items-center gap-1.5 rounded-lg border border-[#8f7a3e] bg-trs-surface-alt px-3 py-1.5 text-xs font-semibold text-trs-heading transition hover:bg-[#c89a3c]/25"
											>
												<MessageSquareText class="size-3.5 text-[#8a5710]" aria-hidden="true" />
												<span>
													{loc({
														en: `Read Script: ${dlgEntry.title ? loc(dlgEntry.title) : dlgEntry.file}`,
														ja: `台詞を読む: ${dlgEntry.title ? loc(dlgEntry.title) : dlgEntry.file}`,
														vi: `Đọc thoại: ${dlgEntry.title ? loc(dlgEntry.title) : dlgEntry.file}`
													})}
												</span>
											</button>
										{/if}
									</div>
								{/if}

								<!-- Uniform Grid Featured Allies / Recruits & Chapter Bosses -->
								{#if recruits.length > 0 || bosses.length > 0}
									<div class="space-y-3">
										{#if recruits.length > 0}
											<div class="trs-scroll-inset p-3.5">
												<div class="mb-2.5 flex items-center gap-1.5 text-xs font-bold tracking-wider text-[#1d754e] uppercase">
													<Users class="size-3.5" aria-hidden="true" />
													<span>
														{t('wt.newRecruits')} ({recruits.length})
													</span>
												</div>
												<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-3">
													{#each recruits as rec, ridx (`rec-${rec.charId}-${ridx}`)}
														{@const isNewRecruit = rec.isNewRecruit !== false}
														{@const effectiveLevel = isNewRecruit ? (rec.recruitLevel ?? rec.level) : null}
														{@const lvlNum = typeof effectiveLevel === 'number' && effectiveLevel > 0 ? effectiveLevel : null}
														<CharacterHoverCard
															character={charById.get(rec.charId) ?? null}
															charId={rec.charId || undefined}
															portraitPath={rec.portraitPath}
															nameOverride={rec.name}
															levelOverride={lvlNum}
															classNameOverride={rec.className}
															roleLabel={rec.className
																? lvlNum !== null
																	? `${loc(rec.className)} • Lv ${lvlNum}`
																	: loc(rec.className)
																: lvlNum !== null
																	? `Lv ${lvlNum}`
																	: undefined}
															size="md"
															tone="ally"
															block={true}
															onclick={(c) => (inspectedChar = c)}
														/>
													{/each}
												</div>
											</div>
										{/if}

										{#if bosses.length > 0}
											<div class="trs-scroll-inset p-3.5">
												<div class="mb-2.5 flex items-center gap-1.5 text-xs font-bold tracking-wider text-[#9e2a2b] uppercase">
													<Swords class="size-3.5" aria-hidden="true" />
													<span>
														{loc({
															en: `Chapter Bosses & Commanders (${bosses.length})`,
															ja: `敵ボス・指揮官 (${bosses.length})`,
															vi: `Boss & Chỉ huy địch (${bosses.length})`
														})}
													</span>
												</div>
												<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-3">
													{#each bosses as boss, bidx (`boss-${boss.charId}-${bidx}`)}
														<CharacterHoverCard
															character={charById.get(boss.charId) ?? null}
															charId={boss.charId || undefined}
															portraitPath={boss.portraitPath}
															nameOverride={boss.name}
															levelOverride={boss.level}
															classNameOverride={boss.className}
															roleLabel={boss.className
																? `${loc(boss.className)} • Lv ${boss.level}`
																: `Lv ${boss.level}`}
															size="md"
															tone="boss"
															block={true}
															onclick={(c) => (inspectedChar = c)}
														/>
													{/each}
												</div>
											</div>
										{/if}
									</div>
								{:else if resolvedStoryChars.length > 0}
									<div class="trs-scroll-inset p-3.5">
										<div class="mb-2.5 flex items-center gap-1.5 text-xs font-bold tracking-wider text-trs-heading uppercase">
											<Shield class="size-3.5" aria-hidden="true" />
											<span>
												{loc({
													en: 'Featured Story Characters',
													ja: '登場キャラクター',
													vi: 'Nhân vật xuất hiện'
												})}
											</span>
										</div>
										<div class="grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-3">
											{#each resolvedStoryChars as linkedChar, sidx (`story-${linkedChar.id}-${sidx}`)}
												{@const linkedClass = linkedChar.defaultClassId
													? classById.get(linkedChar.defaultClassId)
													: undefined}
												<CharacterHoverCard
													character={linkedChar}
													levelOverride={null}
													roleLabel={linkedClass ? loc(linkedClass.name) : undefined}
													size="md"
													tone={linkedChar.isPlayable ? 'ally' : 'gold'}
													block={true}
													onclick={(c) => (inspectedChar = c)}
												/>
											{/each}
										</div>
									</div>
								{/if}

								<!-- Full-Width Stacked Map Banner + Interactive Coordinate Overlays + Full-Width Prose -->
								<div class="space-y-4">
									{#if ch.mapId}
										{@const chMapMeta = mapIndexMap.get(ch.mapId.toUpperCase()) ?? null}
										{@const unitPins = buildChapterUnitPins(ch)}
										{@const hasDualPin = unitPins.some((p) => p.kind === 'both')}
										{@const chHighlight =
											activeHighlight && activeHighlight.chapterId === ch.id ? activeHighlight : null}
										{@const pinTarget = chHighlight
											? chHighlight.area
												? { x: (chHighlight.area.x1 + chHighlight.area.x2) / 2, y: chHighlight.area.y1 }
												: (chHighlight.to ?? chHighlight.from)
											: null}
										<figure
											id="map-banner-{ch.id}"
											class="scroll-mt-24 overflow-hidden rounded-xl border border-trs-border bg-[#dfd3ae]"
										>
											<div
												class="flex flex-wrap items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt/95 px-3.5 py-2 text-xs"
											>
												<div class="flex flex-wrap items-center gap-2">
													<span
														class="rounded border border-trs-border bg-trs-surface px-2 py-0.5 font-mono text-[11px] font-bold text-trs-heading"
													>
														{ch.mapId}
													</span>
													{#if chMapMeta}
														<span class="font-mono text-[11px] text-trs-muted">
															{chMapMeta.tilesX}×{chMapMeta.tilesY}
														</span>
													{/if}
													<span class="text-[11px] text-trs-muted">
														{t('wt.clickCoordHint')}
													</span>
												</div>
												<div class="flex flex-wrap items-center gap-1.5">
													{#if unitPins.length > 0}
														<button
															type="button"
															onclick={() => (showMapUnitPins = !showMapUnitPins)}
															aria-pressed={showMapUnitPins}
															class="inline-flex items-center gap-1.5 rounded-md border px-2.5 py-0.5 text-[11px] font-bold transition {showMapUnitPins
																? 'border-[#2c2010] bg-[#c89a3c] text-[#2b1e10]'
																: 'border-[#8f7a3e] bg-[#faf5e8] text-[#5f4b32] hover:border-[#6e440c]'}"
														>
															<Users class="size-3" aria-hidden="true" />
															<span>
																{loc({
																	en: `Unit Pins (${unitPins.length})`,
																	ja: `ユニット表示 (${unitPins.length})`,
																	vi: `Biểu tượng (${unitPins.length})`
																})}
															</span>
														</button>
														{#if showMapUnitPins}
															<span class="hidden items-center gap-2 text-[10px] font-semibold text-trs-muted sm:inline-flex">
																<span class="inline-flex items-center gap-1">
																	<span class="size-2 rounded-full bg-[#1d754e]"></span>
																	{loc({ en: 'Recruit', ja: '仲間', vi: 'Thu phục' })}
																</span>
																<span class="inline-flex items-center gap-1">
																	<span class="size-2 rounded-full bg-[#9e2a2b]"></span>
																	{loc({ en: 'Boss', ja: 'ボス', vi: 'Boss' })}
																</span>
																{#if hasDualPin}
																	<span class="inline-flex items-center gap-1">
																		<span class="size-2 rounded-full bg-[#d97706]"></span>
																		{loc({ en: 'Recruitable Boss', ja: '説得ボス', vi: 'Boss thu phục' })}
																	</span>
																{/if}
															</span>
														{/if}
													{/if}
													{#if chHighlight}
														<span
															class="inline-flex items-center gap-1 rounded-full border border-[#9e2a2b]/45 bg-[#fdf2f0] px-2.5 py-0.5 font-mono text-[11px] font-bold text-[#9e2a2b]"
														>
															<MapPin class="size-3" aria-hidden="true" />
															<span>{chHighlight.label}</span>
														</span>
														{#if pinnedHighlight && pinnedHighlight.chapterId === ch.id}
															<button
																type="button"
																onclick={clearCoordPin}
																class="inline-flex items-center gap-1 rounded-md border border-trs-border bg-trs-surface px-2 py-0.5 text-[11px] font-semibold text-trs-ink transition hover:border-[#9e2a2b] hover:text-[#9e2a2b]"
															>
																<X class="size-3" aria-hidden="true" />
																<span>{t('wt.clearPin')}</span>
															</button>
														{/if}
													{/if}
													<button
														type="button"
														onclick={() => {
															lightboxSrc = assetUrl(`maps/${ch.mapId}.webp`);
															lightboxCaption = `${loc(ch.title)} (${ch.mapId})`;
														}}
														class="inline-flex items-center gap-1 rounded-md border border-[#8f7a3e] bg-[#faf5e8] px-2.5 py-0.5 text-[11px] font-bold text-[#2b1e10] transition hover:bg-[#c89a3c]"
													>
														<span>{loc({ en: 'Zoom', ja: '拡大', vi: 'Phóng to' })}</span>
													</button>
												</div>
											</div>

											<div class="flex justify-center bg-[#dfd3ae] p-3">
												<div
													class="relative max-h-[420px] max-w-full overflow-hidden rounded-lg border border-[#8f7a3e]/80 shadow-sm"
													style="aspect-ratio: {chMapMeta
														? `${chMapMeta.pixelWidth} / ${chMapMeta.pixelHeight}`
														: '4 / 3'}; height: {chMapMeta && chMapMeta.pixelHeight < 420
														? `${chMapMeta.pixelHeight}px`
														: 'min(420px, 58vw)'};"
												>
													<img
														src={assetUrl(`maps/${ch.mapId}.webp`)}
														alt="{ch.mapId} map"
														loading="lazy"
														class="pixelated block size-full object-fill"
													/>
													{#if showMapUnitPins && chMapMeta && unitPins.length > 0}
														{#each unitPins as pin (`pin-${ch.id}-${pin.charId}`)}
															{@const leftPct = Math.min(
																97,
																Math.max(3, ((pin.x + 0.5 + pin.offsetX) / chMapMeta.tilesX) * 100)
															)}
															{@const topPct = Math.min(
																96,
																Math.max(4, ((pin.y + 0.5) / chMapMeta.tilesY) * 100)
															)}
															{@const ringCls =
																pin.kind === 'recruit'
																	? 'border-2 border-[#1d754e] bg-[#eff8f3] ring-1 ring-black/65'
																	: pin.kind === 'both'
																		? 'border-2 border-[#d97706] bg-[#fef3c7] ring-2 ring-[#1d754e]'
																		: 'border-2 border-[#9e2a2b] bg-[#fdf2f0] ring-1 ring-black/65'}
															{@const kindText =
																pin.kind === 'recruit'
																	? loc({ en: 'New Recruit', ja: '新加入', vi: 'Thu phục mới' })
																	: pin.kind === 'both'
																		? loc({ en: 'Recruitable Boss', ja: '加入ボス', vi: 'Boss thu phục được' })
																		: loc({ en: 'Boss', ja: 'ボス', vi: 'Boss' })}
															<button
																type="button"
																onclick={() => {
																	const c = charById.get(pin.charId);
																	if (c) inspectedChar = c;
																}}
																aria-label="{loc(pin.name)} ({kindText}) ({pin.x},{pin.y})"
																class="group absolute z-10 -translate-x-1/2 -translate-y-1/2 focus:z-30 hover:z-30 focus:outline-none"
																style="left: {leftPct}%; top: {topPct}%;"
															>
																<span
																	class="block size-6 overflow-hidden rounded-full shadow-md transition-transform duration-150 group-hover:scale-125 group-focus-visible:scale-125 sm:size-7 {ringCls}"
																>
																	{#if pin.portraitPath}
																		<img
																			src={assetUrl(pin.portraitPath)}
																			alt={loc(pin.name)}
																			loading="lazy"
																			class="pixelated size-full object-cover object-top"
																		/>
																	{:else}
																		<span class="flex size-full items-center justify-center font-display text-[10px] font-bold text-[#2b1e10]">
																			{loc(pin.name).slice(0, 1)}
																		</span>
																	{/if}
																</span>
																<span
																	class="pointer-events-none absolute left-1/2 -translate-x-1/2 whitespace-nowrap rounded border border-[#2c2010] bg-[#2b1e10]/95 px-2 py-0.5 text-[10px] font-semibold text-[#f6efd9] opacity-0 shadow-md transition-opacity duration-150 group-hover:opacity-100 group-focus-visible:opacity-100 {topPct < 18
																		? 'top-full mt-1'
																		: 'bottom-full mb-1'}"
																>
																	{loc(pin.name)} • {kindText} ({pin.x},{pin.y})
																</span>
															</button>
														{/each}
													{/if}
													{#if chHighlight && chMapMeta}
														{@render coordOverlay(chHighlight, chMapMeta, ch.id)}
														{#if pinTarget}
															{@const leftPct = ((pinTarget.x + 0.5) / chMapMeta.tilesX) * 100}
															{@const topPct = ((pinTarget.y + 0.5) / chMapMeta.tilesY) * 100}
															<div
																class="pointer-events-none absolute -translate-x-1/2 {topPct < 18
																	? 'translate-y-3'
																	: '-translate-y-7'} rounded border border-[#2b1e10] bg-[#fde047] px-1.5 py-0.5 font-mono text-[10px] font-bold whitespace-nowrap text-[#2b1e10] shadow-md"
																style="left: {Math.min(90, Math.max(10, leftPct))}%; top: {topPct}%;"
															>
																{chHighlight.label}
															</div>
														{/if}
													{/if}
												</div>
											</div>
										</figure>
									{/if}

									<!-- Full-Width Guide Content -->
									<!-- svelte-ignore a11y_no_static_element_interactions -->
									<!-- svelte-ignore a11y_click_events_have_key_events -->
									<div
										class="prose-trs min-w-0 overflow-x-auto"
										onmouseover={(e) => handleProseMouseOver(e, ch)}
										onmouseout={handleProseMouseOut}
										onfocusin={(e) => handleProseMouseOver(e, ch)}
										onfocusout={handleProseMouseOut}
										onclick={(e) => handleProseClick(e, ch)}
									>
										{@html enhanceProseHtml(ch.prose ? loc(ch.prose) : ch.proseHtml, ch)}
									</div>
								</div>
							</div>
						{/if}
					</article>
				{/each}

				<!-- Ending Slides & Endgame Systems -->
				{#if actFilter === 'all' || actFilter === 'endings'}
					<section id="act-endings" class="trs-scroll-frame scroll-mt-20 space-y-5 p-5 sm:p-6">
						<div class="flex items-center justify-between border-b border-trs-border pb-3">
							<div class="flex items-center gap-2">
								<ImageIcon class="size-5 text-trs-gold-strong" aria-hidden="true" />
								<h2 class="font-display text-xl font-bold text-trs-heading">
									{loc({
										en: 'Endgame Systems, Holy Swords & Ending Slides',
										ja: '終盤システム・四聖剣・エンディングスライド',
										vi: 'Hệ thống cuối game, Thánh kiếm & Ảnh kết thúc'
									})}
								</h2>
							</div>
							<span class="rounded-full bg-trs-gold-soft px-2.5 py-0.5 text-xs font-semibold text-trs-heading">
								SXAEND (6)
							</span>
						</div>

						<div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
							{#each wtData.endingSlides as slide, idx (slide.image)}
								<figure class="overflow-hidden rounded-xl border border-trs-border bg-trs-surface">
									<button
										type="button"
										onclick={() => {
											lightboxSrc = assetUrl(slide.image);
											lightboxCaption = loc(slide.caption);
										}}
										class="block w-full cursor-zoom-in bg-[#dfd3ae]"
									>
										<img
											src={assetUrl(slide.image)}
											alt={loc(slide.caption)}
											loading="lazy"
											class="aspect-4/3 w-full object-cover transition hover:scale-[1.02]"
										/>
									</button>
									<figcaption class="px-3 py-2 text-center text-xs font-semibold text-trs-ink">
										{loc(slide.caption)} (#{idx})
									</figcaption>
								</figure>
							{/each}
						</div>

						{#if endingsCardsHtml}
							<div class="prose-trs overflow-x-auto">
								{@html endingsCardsHtml}
							</div>
						{/if}
					</section>
				{/if}
			</div>
		</div>
	{/if}
</div>

<!-- PS1 Character Status Sheet Modal -->
{#if inspectedChar}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-3 backdrop-blur-xs sm:p-6"
		role="dialog"
		aria-modal="true"
		aria-label={loc(inspectedChar.name)}
	>
		<button
			type="button"
			onclick={() => (inspectedChar = null)}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>
		<div class="relative z-10 max-h-[92vh] w-full max-w-5xl overflow-x-hidden overflow-y-auto overscroll-contain">
			<CharacterStatusSheet
				character={inspectedChar}
				classesById={classById}
				itemsById={itemById}
				skillsById={skillById}
				charactersById={charById}
				{relationships}
				onSelectCharacter={(cid) => {
					const next = charById.get(cid);
					if (next) inspectedChar = next;
				}}
				onClose={() => (inspectedChar = null)}
			/>
		</div>
	</div>
{/if}

<!-- In-Place Dialogue Script Popup -->
{#if activeDialogue}
	<DialogueModal
		fileId={activeDialogue.fileId}
		highlightRecordId={activeDialogue.highlightRecordId ?? null}
		highlightRecordIds={activeDialogue.highlightRecordIds ?? null}
		singleSceneOnly={activeDialogue.singleSceneOnly}
		title={activeDialogue.title}
		onClose={() => (activeDialogue = null)}
	/>
{/if}

<!-- Lightbox Modal -->
{#if lightboxSrc}
	<div
		class="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-4 backdrop-blur-xs"
		role="dialog"
		aria-modal="true"
		aria-label={lightboxCaption}
	>
		<button
			type="button"
			onclick={() => (lightboxSrc = null)}
			class="absolute inset-0 cursor-default"
			aria-label={t('app.close')}
		></button>
		<div class="trs-scroll-frame relative z-10 max-h-[90vh] max-w-5xl overflow-hidden shadow-2xl">
			<div class="flex items-center justify-between border-b border-trs-border bg-trs-surface-alt px-4 py-3">
				<h3 class="font-display text-sm font-bold text-trs-heading">{lightboxCaption}</h3>
				<button
					type="button"
					onclick={() => (lightboxSrc = null)}
					class="rounded-lg p-1 text-trs-muted hover:bg-trs-surface hover:text-trs-ink"
					aria-label={t('app.close')}
				>
					<X class="size-5" />
				</button>
			</div>
			<div class="max-h-[80vh] overflow-auto bg-[#dfd3ae] p-4">
				<img src={lightboxSrc} alt={lightboxCaption} class="pixelated mx-auto max-h-[74vh] w-auto" />
			</div>
		</div>
	</div>
{/if}

<!-- Floating Corner Mini-Map Pin Card (shown when highlighted chapter map is scrolled out of view) -->
{#if activeHighlight && activeMapOutOfView}
	{@const miniMeta = mapIndexMap.get(activeHighlight.mapId.toUpperCase()) ?? null}
	{@const focusPt = activeHighlight.area
		? {
				x: (activeHighlight.area.x1 + activeHighlight.area.x2) / 2,
				y: (activeHighlight.area.y1 + activeHighlight.area.y2) / 2
			}
		: activeHighlight.to
			? { x: (activeHighlight.from.x + activeHighlight.to.x) / 2, y: (activeHighlight.from.y + activeHighlight.to.y) / 2 }
			: activeHighlight.from}
	{@const originX = miniMeta ? ((focusPt.x + 0.5) / miniMeta.tilesX) * 100 : 50}
	{@const originY = miniMeta ? ((focusPt.y + 0.5) / miniMeta.tilesY) * 100 : 50}
	<aside
		class="trs-scroll-frame fixed right-4 bottom-4 z-40 w-72 overflow-hidden shadow-2xl sm:w-80"
		aria-label="{activeHighlight.mapId} mini-map"
	>
		<div class="flex items-center justify-between gap-2 border-b border-trs-border bg-trs-surface-alt px-3 py-2 text-xs">
			<div class="flex min-w-0 items-center gap-1.5">
				<span class="rounded border border-trs-border bg-trs-surface px-1.5 py-0.5 font-mono text-[10px] font-bold text-trs-heading">
					{activeHighlight.mapId}
				</span>
				<span class="inline-flex items-center gap-1 truncate font-mono text-[11px] font-bold text-[#9e2a2b]">
					<MapPin class="size-3 shrink-0" aria-hidden="true" />
					<span>{activeHighlight.label}</span>
				</span>
			</div>
			<div class="flex shrink-0 items-center gap-1">
				<button
					type="button"
					onclick={() => activeHighlight && scrollToHighlightMap(activeHighlight.chapterId)}
					class="inline-flex items-center gap-1 rounded border border-[#8f7a3e] bg-[#c89a3c] px-2 py-0.5 text-[10px] font-bold text-[#2b1e10] transition hover:bg-[#d5aa4e]"
					title={t('wt.jumpToMap')}
				>
					<ArrowUp class="size-3" aria-hidden="true" />
					<span>{t('wt.jumpToMap')}</span>
				</button>
				<button
					type="button"
					onclick={clearCoordPin}
					class="rounded p-0.5 text-trs-muted transition hover:bg-trs-surface hover:text-trs-ink"
					aria-label={t('wt.clearPin')}
					title={t('wt.clearPin')}
				>
					<X class="size-3.5" />
				</button>
			</div>
		</div>
		<div class="relative aspect-4/3 w-full overflow-hidden bg-[#dfd3ae]">
			<div
				class="relative size-full"
				style="transform: scale(2); transform-origin: {originX}% {originY}%;"
			>
				<img
					src={assetUrl(`maps/${activeHighlight.mapId}.webp`)}
					alt="{activeHighlight.mapId} mini-map"
					class="pixelated block size-full object-fill"
				/>
				{#if miniMeta}
					{@render coordOverlay(activeHighlight, miniMeta, 'mini')}
				{/if}
			</div>
		</div>
	</aside>
{/if}

<style>
	:global(.prose-trs .wt-coord-btn) {
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
		border-radius: 0.375rem;
		border: 1px solid #b8a567;
		background-color: #f6efd9;
		padding: 0.05rem 0.4rem;
		font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
		font-size: 0.75rem;
		font-weight: 700;
		line-height: 1.35;
		color: #6e440c;
		cursor: pointer;
		transition: background-color 120ms ease, border-color 120ms ease, color 120ms ease;
	}
	:global(.prose-trs .wt-coord-btn:hover),
	:global(.prose-trs .wt-coord-btn:focus-visible) {
		border-color: #9e2a2b;
		background-color: #fde68a;
		color: #2b1e10;
		outline: none;
	}
	:global(.prose-trs .wt-entity-chip) {
		display: inline-flex;
		align-items: center;
		gap: 0.25rem;
		border-radius: 0.3rem;
		border: 1px solid #d5c593;
		background-color: #faf5e8;
		padding: 0.02rem 0.35rem;
		font-weight: 600;
		line-height: 1.35;
		color: #2b1e10;
		vertical-align: baseline;
	}
	:global(.prose-trs .wt-entity-icon) {
		display: inline-block;
		flex-shrink: 0;
		background-repeat: no-repeat;
	}
	:global(.prose-trs .wt-dlg-btn) {
		display: inline-flex;
		align-items: center;
		gap: 0.2rem;
		margin-left: 0.35rem;
		border-radius: 0.375rem;
		border: 1px solid #8f7a3e;
		background-color: #eee4c4;
		padding: 0.05rem 0.45rem;
		font-size: 0.72rem;
		font-weight: 700;
		line-height: 1.35;
		color: #6e440c;
		cursor: pointer;
		transition: background-color 120ms ease, border-color 120ms ease;
	}
	:global(.prose-trs .wt-dlg-btn:hover),
	:global(.prose-trs .wt-dlg-btn:focus-visible) {
		border-color: #6e440c;
		background-color: #e2cfa0;
		color: #2b1e10;
		outline: none;
	}
</style>
