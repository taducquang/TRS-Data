<script lang="ts">
	import type { Snippet } from 'svelte';
	import { base } from '$app/paths';
	import { page } from '$app/state';
	import {
		ArchiveRestore,
		BookOpen,
		Database,
		Film,
		Globe,
		HeartHandshake,
		Home,
		KeyRound,
		Map as MapIcon,
		Menu,
		MessageSquareText,
		RefreshCw,
		Scale,
		Search,
		Shield,
		Users,
		X
	} from 'lucide-svelte';
	import { i18n, loc, t } from '$lib/stores/i18n.svelte';
	import type { Lang } from '$lib/types';
	import CommandPalette from './CommandPalette.svelte';

	interface Props {
		children: Snippet;
		updateAvailable?: boolean;
		onReload?: () => void;
	}

	let { children, updateAvailable = false, onReload }: Props = $props();

	let mobileMenuOpen = $state(false);
	let commandOpen = $state(false);

	interface NavItem {
		path: string;
		labelKey: string;
		icon: typeof Home;
	}

	const navItems: NavItem[] = [
		{ path: '/', labelKey: 'nav.home', icon: Home },
		{ path: '/walkthrough', labelKey: 'nav.walkthrough', icon: BookOpen },
		{ path: '/maps', labelKey: 'nav.maps', icon: MapIcon },
		{ path: '/characters', labelKey: 'nav.characters', icon: Users },
		{ path: '/regions', labelKey: 'nav.regions', icon: Globe },
		{ path: '/relationships', labelKey: 'nav.relationships', icon: HeartHandshake },
		{ path: '/database', labelKey: 'nav.database', icon: Database },
		{ path: '/mechanics', labelKey: 'nav.mechanics', icon: Scale },
		{ path: '/dialogues', labelKey: 'nav.dialogues', icon: MessageSquareText },
		{ path: '/animations', labelKey: 'nav.animations', icon: Film },
		{ path: '/secrets', labelKey: 'nav.secrets', icon: KeyRound },
		{ path: '/unused', labelKey: 'nav.unused', icon: ArchiveRestore }
	];

	const langs: Array<{ code: Lang; labelKey: string }> = [
		{ code: 'en', labelKey: 'lang.en' },
		{ code: 'ja', labelKey: 'lang.ja' },
		{ code: 'vi', labelKey: 'lang.vi' }
	];

	function routeHref(path: string): string {
		return path === '/' ? `${base}/` : `${base}${path}/`;
	}

	function isActive(path: string): boolean {
		const current = page.url.pathname.replace(/\/+$/, '') || '/';
		const target = (path === '/' ? `${base}` : `${base}${path}`).replace(/\/+$/, '') || '/';
		return current === target;
	}

	$effect(() => {
		void page.url.pathname;
		mobileMenuOpen = false;
	});
</script>

<div id="page-container" class="flex min-h-dvh w-full flex-col bg-transparent text-[#2b1e10]">
	<!-- Single Sticky Authentic PS1 Olive-Gold & Antique Parchment Top Navigation Bar -->
	<header
		id="page-header"
		class="sticky top-0 z-40 border-b-2 border-[#2c2010] bg-gradient-to-b from-[#e6dcba] to-[#d6c797] text-[#2b1e10] shadow-[inset_0_-2px_0_#8f7a3e,0_3px_12px_rgba(43,30,16,0.14)]"
	>
		<div class="mx-auto flex w-full max-w-[1380px] flex-col px-4 sm:px-6">
			<!-- Top Utility Row: Brand + Search + EN/JP/VN Switcher -->
			<div class="flex h-14 items-center justify-between gap-3">
				<div class="flex min-w-0 items-center gap-2.5">
					<button
						type="button"
						onclick={() => (mobileMenuOpen = !mobileMenuOpen)}
						aria-label={mobileMenuOpen ? t('app.close') : 'Open navigation menu'}
						aria-expanded={mobileMenuOpen}
						class="inline-flex items-center justify-center rounded-lg border border-[#8f7a3e] bg-[#f6efd9] p-1.5 text-[#2b1e10] shadow-xs transition hover:border-[#2c2010] hover:bg-[#faf4e2] xl:hidden"
					>
						{#if mobileMenuOpen}
							<X class="size-5" />
						{:else}
							<Menu class="size-5" />
						{/if}
					</button>

					<a href={routeHref('/')} class="group flex min-w-0 items-center gap-2.5">
						<span
							class="flex size-8 shrink-0 items-center justify-center rounded-md border-2 border-[#2c2010] bg-gradient-to-b from-[#e0bc66] to-[#c89a3c] text-[#2b1e10] shadow-xs transition group-hover:brightness-105"
						>
							<Shield class="size-4.5" aria-hidden="true" />
						</span>
						<div class="min-w-0">
							<span class="font-display block truncate text-sm font-bold tracking-wide text-[#2b1e10] sm:text-base">
								{t('app.title')}
							</span>
							<span class="hidden text-[11px] font-semibold leading-none text-[#5f4b32] sm:block">
								{t('app.subtitle')} • {t('app.romId')}
							</span>
						</div>
					</a>
				</div>

				<div class="flex items-center gap-2">
					<!-- Ctrl+K Search Trigger -->
					<button
						type="button"
						onclick={() => (commandOpen = true)}
						class="group inline-flex items-center gap-2 rounded-lg border border-[#8f7a3e] bg-[#f6efd9]/95 px-2.5 py-1.5 text-xs font-medium text-[#5f4b32] shadow-inner transition hover:border-[#2c2010] hover:bg-[#faf4e2] hover:text-[#2b1e10] sm:min-w-52 lg:min-w-64"
					>
						<Search class="size-3.5 shrink-0 text-[#6e440c]" aria-hidden="true" />
						<span class="hidden grow truncate text-left sm:inline">{t('app.searchPlaceholder')}</span>
						<span class="truncate text-left sm:hidden">{t('app.search')}</span>
						<kbd
							class="hidden rounded border border-[#b8a567] bg-[#eee4c4] px-1.5 py-0.5 font-mono text-[10px] font-bold text-[#6e440c] sm:inline-block"
						>
							Ctrl+K
						</kbd>
					</button>

					<!-- EN / JP / VN Switcher -->
					<div
						role="group"
						aria-label={t('lang.label')}
						class="inline-flex shrink-0 rounded-lg border border-[#8f7a3e] bg-[#eee4c4] p-0.5 shadow-inner"
					>
						{#each langs as item}
							<button
								type="button"
								onclick={() => i18n.setLang(item.code)}
								aria-pressed={i18n.lang === item.code}
								class="rounded-md px-2 py-1 text-xs font-bold transition {i18n.lang === item.code
									? 'border border-[#2c2010] bg-[#c89a3c] text-[#2b1e10] shadow-xs'
									: 'border border-transparent text-[#5f4b32] hover:text-[#2b1e10]'}"
							>
								{t(item.labelKey)}
							</button>
						{/each}
					</div>
				</div>
			</div>

			<!-- Desktop Navigation Tabs Row (12 Routes) -->
			<nav
				aria-label="Primary Navigation"
				class="hidden flex-wrap items-center gap-1 border-t border-[#8f7a3e]/45 py-1.5 xl:flex"
			>
				{#each navItems as item}
					{@const Icon = item.icon}
					{@const active = isActive(item.path)}
					<a
						href={routeHref(item.path)}
						aria-current={active ? 'page' : undefined}
						class="inline-flex shrink-0 items-center gap-1 rounded-md border px-1.5 py-1 text-[11px] font-semibold whitespace-nowrap transition {active
							? 'border-[#2c2010] bg-[#c89a3c] font-bold text-[#2b1e10] shadow-xs'
							: 'border-transparent text-[#4b3822] hover:border-[#8f7a3e]/60 hover:bg-[#f6efd9]/80 hover:text-[#2b1e10]'}"
					>
						<Icon class="size-3.5 shrink-0" aria-hidden="true" />
						<span>{t(item.labelKey)}</span>
					</a>
				{/each}
			</nav>
		</div>

		<!-- Mobile & Tablet Navigation Drawer -->
		{#if mobileMenuOpen}
			<div class="border-t border-[#8f7a3e] bg-[#eee4c4] px-4 py-3 xl:hidden">
				<nav aria-label="Mobile Navigation" class="grid grid-cols-1 gap-1.5 sm:grid-cols-2 md:grid-cols-3">
					{#each navItems as item}
						{@const Icon = item.icon}
						{@const active = isActive(item.path)}
						<a
							href={routeHref(item.path)}
							aria-current={active ? 'page' : undefined}
							class="flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-semibold transition {active
								? 'border-[#2c2010] bg-[#c89a3c] font-bold text-[#2b1e10]'
								: 'border-[#b8a567] bg-[#f6efd9] text-[#2b1e10] hover:border-[#6e440c]'}"
						>
							<Icon class="size-4 shrink-0" aria-hidden="true" />
							<span class="truncate">{t(item.labelKey)}</span>
						</a>
					{/each}
				</nav>
			</div>
		{/if}
	</header>

	{#if updateAvailable}
		<div
			role="status"
			class="border-b border-[#b8a567] bg-[#f6efd9] px-4 py-2 text-xs text-[#2b1e10] shadow-xs sm:px-6"
		>
			<div class="mx-auto flex w-full max-w-[1380px] flex-wrap items-center justify-between gap-2">
				<span class="font-medium">
					{loc({
						en: 'A new wiki update is available.',
						ja: 'Wikiの新しいアップデートがあります。',
						vi: 'Đã có bản cập nhật mới cho wiki.'
					})}
				</span>
				<button
					type="button"
					onclick={() => onReload?.()}
					class="inline-flex items-center gap-1.5 rounded-md border border-[#2c2010] bg-[#c89a3c] px-2.5 py-1 text-[11px] font-bold text-[#2b1e10] transition hover:bg-[#d8aa4a]"
				>
					<RefreshCw class="size-3" aria-hidden="true" />
					<span>
						{loc({
							en: 'Refresh now',
							ja: '今すぐ更新',
							vi: 'Tải lại ngay'
						})}
					</span>
				</button>
			</div>
		</div>
	{/if}

	<!-- Centered Reading Container -->
	<main id="page-content" class="mx-auto w-full max-w-[1380px] flex-1 px-4 py-6 sm:px-6">
		{@render children()}
	</main>

	<!-- Page Footer -->
	<footer id="page-footer" class="border-t border-[#b8a567] bg-[#eee4c4]/90">
		<div
			class="mx-auto flex w-full max-w-[1380px] flex-col gap-1 px-4 py-4 text-center text-xs text-[#5f4b32] sm:px-6 md:flex-row md:items-center md:justify-between md:text-left"
		>
			<div>
				<span class="font-display font-bold text-[#6e440c]">{t('app.title')}</span>
				<span class="mx-1.5">•</span>
				<span>{t('app.romId')}</span>
			</div>
			<div>{t('app.footerNote')}</div>
		</div>
	</footer>
</div>

<CommandPalette bind:open={commandOpen} />
