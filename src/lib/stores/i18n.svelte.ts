import en from '$lib/i18n/en';
import ja from '$lib/i18n/ja';
import vi from '$lib/i18n/vi';
import type { Lang, LocalizedInput } from '$lib/types';

const STORAGE_KEY = 'trs-lang';
const dictionaries: Record<Lang, Record<string, string>> = { en, ja, vi };

function readInitialLang(): Lang {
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

	setLang(l: Lang): void {
		this.lang = l;
		if (typeof window !== 'undefined') {
			try {
				window.localStorage.setItem(STORAGE_KEY, l);
			} catch {
				// Ignore storage errors
			}
			document.documentElement.lang = l;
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
