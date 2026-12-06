import adapter from '@sveltejs/adapter-static';
import { vitePreprocess } from '@sveltejs/vite-plugin-svelte';

/** @type {import('@sveltejs/kit').Config} */
const config = {
	preprocess: vitePreprocess(),
	kit: {
		adapter: adapter({
			pages: 'build',
			assets: 'build',
			fallback: '404.html',
			precompress: false,
			strict: false
		}),
		paths: {
			base: process.env.BASE_PATH || ''
		},
		version: {
			name: process.env.GITHUB_SHA ? process.env.GITHUB_SHA.slice(0, 12) : Date.now().toString(),
			pollInterval: 60_000
		},
		prerender: {
			handleHttpError: 'warn',
			handleMissingId: 'ignore'
		}
	}
};

export default config;
