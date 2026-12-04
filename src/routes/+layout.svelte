<script lang="ts">
	import type { Snippet } from 'svelte';
	import { onMount } from 'svelte';
	import '../app.css';
	import AppShell from '$lib/components/AppShell.svelte';
	import { i18n } from '$lib/stores/i18n.svelte';

	interface Props {
		children: Snippet;
	}

	let { children }: Props = $props();

	onMount(() => {
		i18n.sync();
	});
</script>

<AppShell>
	{@render children()}
</AppShell>
