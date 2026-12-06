<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import { browser, dev, version } from '$app/environment';
	import { beforeNavigate } from '$app/navigation';
	import { base } from '$app/paths';
	import { updated } from '$app/state';
	import '../app.css';
	import AppShell from '$lib/components/AppShell.svelte';
	import { i18n } from '$lib/stores/i18n.svelte';

	interface Props {
		children: Snippet;
	}

	let { children }: Props = $props();
	let updateAvailable = $state(false);
	let remoteVersion = $state<string | null>(null);

	function reloadWithGuard() {
		try {
			if (remoteVersion) {
				sessionStorage.setItem(`trs_reloaded_${window.location.pathname}`, remoteVersion);
			}
		} catch {
			// Ignore storage failures in restricted contexts
		}
		window.location.reload();
	}

	async function checkForUpdate(autoReloadIfStale: boolean) {
		if (!browser || dev) return;
		try {
			const res = await fetch(`${base}/_app/version.json?t=${Date.now()}`, {
				cache: 'no-store'
			});
			if (!res.ok) return;
			const data = (await res.json()) as { version?: string };
			if (data.version && data.version !== version) {
				remoteVersion = data.version;
				updateAvailable = true;
				if (autoReloadIfStale) {
					const reloadKey = `trs_reloaded_${window.location.pathname}`;
					try {
						if (sessionStorage.getItem(reloadKey) !== data.version) {
							sessionStorage.setItem(reloadKey, data.version);
							window.location.reload();
						}
					} catch {
						window.location.reload();
					}
				}
			}
		} catch {
			// Ignore transient network errors when checking version
		}
	}

	onMount(() => {
		i18n.sync();
		void checkForUpdate(true);
		const onVisible = () => {
			if (document.visibilityState === 'visible') {
				void checkForUpdate(false);
			}
		};
		document.addEventListener('visibilitychange', onVisible);
		return () => document.removeEventListener('visibilitychange', onVisible);
	});

	$effect(() => {
		if (updated.current) {
			updateAvailable = true;
		}
	});

	beforeNavigate(({ willUnload, to }) => {
		if ((updateAvailable || updated.current) && !willUnload && to?.url) {
			window.location.href = to.url.href;
		}
	});
</script>

<AppShell {updateAvailable} onReload={reloadWithGuard}>
	{@render children()}
</AppShell>
