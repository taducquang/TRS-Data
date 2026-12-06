import { version } from '$app/environment';
import { base } from '$app/paths';

const dataCache = new Map<string, Promise<unknown>>();

/**
 * Resolve a repo-relative asset path against the SvelteKit `base` path.
 * Accepts paths such as `"assets/maps/BM01.webp"`, `"/assets/maps/BM01.webp"`,
 * or `"backgrounds/ebg/title.webp"`.
 */
export function assetUrl(relPath: string): string {
	if (!relPath) return '';
	if (/^(https?:|data:|blob:)/i.test(relPath)) return relPath;

	const clean = relPath.replace(/^\/+/, '');
	if (
		clean.startsWith('assets/') ||
		clean.startsWith('data/') ||
		clean === 'favicon.png' ||
		clean === 'favicon.ico'
	) {
		return `${base}/${clean}`;
	}
	if (/^(backgrounds|maps|sprites|ui|unused|world)\//.test(clean)) {
		return `${base}/assets/${clean}`;
	}
	return `${base}/${clean}`;
}

/**
 * Fetch and cache JSON data from `${base}/data/${relPath}`.
 * Concurrent calls to the same path share the in-flight promise.
 */
export function fetchData<T>(relPath: string): Promise<T> {
	const clean = relPath.replace(/^\/+/, '').replace(/^data\//, '');
	const url = `${base}/data/${clean}?v=${encodeURIComponent(version)}`;

	const cached = dataCache.get(url);
	if (cached) {
		return cached as Promise<T>;
	}

	const promise = fetch(url).then((res) => {
		if (!res.ok) {
			dataCache.delete(url);
			throw new Error(`Failed to fetch ${url}: ${res.status} ${res.statusText}`);
		}
		return res.json() as Promise<T>;
	});

	dataCache.set(url, promise);
	return promise;
}
