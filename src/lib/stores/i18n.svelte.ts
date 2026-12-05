import en from '$lib/i18n/en';
import ja from '$lib/i18n/ja';
import vi from '$lib/i18n/vi';
import type { Lang, LocalizedInput } from '$lib/types';

const STORAGE_KEY = 'trs-lang';
const COOKIE_KEY = 'trs_lang';
const dictionaries: Record<Lang, Record<string, string>> = { en, ja, vi };

function readCookieLang(): Lang | null {
	if (typeof document === 'undefined') return null;
	try {
		const parts = document.cookie ? document.cookie.split('; ') : [];
		for (const part of parts) {
			const eq = part.indexOf('=');
			if (eq === -1) continue;
			if (part.slice(0, eq).trim() === COOKIE_KEY) {
				const val = decodeURIComponent(part.slice(eq + 1).trim());
				if (val === 'en' || val === 'ja' || val === 'vi') {
					return val;
				}
			}
		}
	} catch {
		// Ignore cookie errors
	}
	return null;
}

function readInitialLang(): Lang {
	const fromCookie = readCookieLang();
	if (fromCookie) return fromCookie;
	if (typeof window !== 'undefined') {
		try {
			const saved = window.localStorage.getItem(STORAGE_KEY);
			if (saved === 'en' || saved === 'ja' || saved === 'vi') {
				return saved;
			}
		} catch {
			// Ignore storage errors
		}
	}
	return 'en';
}

class I18nStore {
	lang = $state<Lang>(readInitialLang());

	constructor() {
		if (typeof document !== 'undefined') {
			document.documentElement.lang = this.lang;
		}
	}

	setLang(l: Lang): void {
		this.lang = l;
		if (typeof document !== 'undefined') {
			try {
				document.cookie = `${COOKIE_KEY}=${encodeURIComponent(l)}; path=/; max-age=31536000; SameSite=Lax`;
			} catch {
				// Ignore cookie errors
			}
			document.documentElement.lang = l;
		}
		if (typeof window !== 'undefined') {
			try {
				window.localStorage.setItem(STORAGE_KEY, l);
			} catch {
				// Ignore storage errors
			}
		}
	}

	sync(): void {
		const initial = readInitialLang();
		this.lang = initial;
		if (typeof document !== 'undefined') {
			document.documentElement.lang = initial;
		}
	}
}

export const i18n = new I18nStore();

/**
 * Translate a UI key according to the active `i18n.lang`.
 */
export function t(key: string): string {
	const dict = dictionaries[i18n.lang] ?? dictionaries.en;
	return dict[key] ?? dictionaries.en[key] ?? key;
}

/**
 * Resolve a tri-lingual object `{ en, ja, vi }` or plain string for the active language.
 */
export function loc(val: LocalizedInput): string {
	if (val == null) return '';
	if (typeof val === 'string') return val;
	const current = i18n.lang;
	return val[current] || val.en || val.ja || val.vi || '';
}

/**
 * Return the fallback language code (`'EN'` | `'JP'` | `'VN'`) when `val`
 * lacks text for the active `i18n.lang` and falls back to another language,
 * or `null` when the active language has its own non-empty text (or all are empty).
 */
export function fallbackLangTag(val: LocalizedInput): string | null {
	if (val == null || typeof val === 'string') return null;
	const current = i18n.lang;
	if (val[current]?.trim()) return null;
	if (val.en?.trim()) return 'EN';
	if (val.ja?.trim()) return 'JP';
	if (val.vi?.trim()) return 'VN';
	return null;
}
