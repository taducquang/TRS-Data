export function readHash(): string {
	if (typeof window === 'undefined') return '';
	try {
		return decodeURIComponent(window.location.hash.replace(/^#/, '')).trim();
	} catch {
		return window.location.hash.replace(/^#/, '').trim();
	}
}

export function pushHash(hash: string): void {
	if (typeof window === 'undefined') return;
	const clean = hash.replace(/^#/, '').trim();
	const encoded = clean ? encodeURIComponent(clean).replace(/%2F/gi, '/') : '';
	const target = encoded ? `#${encoded}` : '';
	if (window.location.hash === target) return;
	window.location.hash = encoded;
}

export function scrollToAnchor(id: string): void {
	if (typeof document === 'undefined' || !id) return;
	const el = document.getElementById(id);
	if (el) {
		el.scrollIntoView({ behavior: 'smooth', block: 'start' });
	}
}
