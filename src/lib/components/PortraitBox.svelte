<script lang="ts">
	import { User } from 'lucide-svelte';
	import { assetUrl } from '$lib/utils/assets';

	type Size = 'xs' | 'sm' | 'md' | 'lg' | 'xl' | 'ps1';
	type Tone = 'gold' | 'boss' | 'ally' | 'neutral';

	interface Props {
		portraitId?: string | null;
		portraitPath?: string | null;
		alt?: string;
		size?: Size;
		variant?: 'portrait' | 'sheet';
		tone?: Tone;
		rounded?: boolean;
		transparentBg?: boolean;
		class?: string;
	}

	let {
		portraitId = null,
		portraitPath = null,
		alt = 'Character portrait',
		size = 'md',
		variant = 'portrait',
		tone = 'gold',
		rounded = true,
		transparentBg = false,
		class: extraClass = ''
	}: Props = $props();

	let imgFailed = $state(false);

	$effect(() => {
		void portraitId;
		void portraitPath;
		void variant;
		imgFailed = false;
	});

	const sizeClasses: Record<Size, string> = {
		xs: 'size-8',
		sm: 'size-11',
		md: 'size-16',
		lg: 'size-22',
		xl: 'size-28',
		ps1: 'size-32'
	};

	const iconSizes: Record<Size, string> = {
		xs: 'size-4',
		sm: 'size-5',
		md: 'size-7',
		lg: 'size-9',
		xl: 'size-11',
		ps1: 'size-14'
	};

	const toneClasses: Record<Tone, string> = {
		gold: 'border-[#8f7a3e]',
		boss: 'border-[#9e2a2b]',
		ally: 'border-[#1d754e]',
		neutral: 'border-[#b8a567]'
	};

	let src = $derived.by(() => {
		if (portraitPath) {
			return assetUrl(portraitPath);
		}
		if (portraitId) {
			if (portraitId.startsWith('BF')) {
				return assetUrl(`assets/sprites/portraits_bf/${portraitId}.webp`);
			}
			return assetUrl(`assets/sprites/portraits/${portraitId}/${variant}.webp`);
		}
		return '';
	});
</script>

<div
	class="relative inline-flex shrink-0 items-center justify-center overflow-hidden select-none {sizeClasses[
		size
	]} {transparentBg
		? 'border-0 bg-transparent'
		: `border-2 bg-[#efe4c4] ${toneClasses[tone]}`} {rounded ? 'rounded-lg' : 'rounded-none'} {extraClass}"
>
	{#if src && !imgFailed}
		<img
			{src}
			{alt}
			loading="lazy"
			class="pixelated h-full w-full object-contain object-center"
			onerror={() => (imgFailed = true)}
		/>
	{:else}
		<User class="{iconSizes[size]} text-[#8f7a3e]/60" aria-hidden="true" />
	{/if}
</div>
