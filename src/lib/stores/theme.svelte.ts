export type ThemeMode = 'light';

/**
 * Single classic TearRing Saga Parchment & Gold theme store.
 * Preserved as a light-locked stub for backwards compatibility.
 */
class ThemeStore {
	mode = $state<ThemeMode>('light');

	set(_m: string): void {
		this.mode = 'light';
		this.sync();
	}

	toggle(): void {
		this.sync();
	}

	sync(): void {
		this.mode = 'light';
		if (typeof document !== 'undefined') {
			document.documentElement.classList.remove('dark');
			document.documentElement.style.colorScheme = 'light';
		}
	}
}

export const theme = new ThemeStore();
