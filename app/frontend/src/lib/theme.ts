import { useCallback, useSyncExternalStore } from 'react';

export type ThemeMode = 'light' | 'dark' | 'system';

export const THEME_STORAGE_KEY = 'app.theme';
const DARK_QUERY = '(prefers-color-scheme: dark)';

const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

// Storage can throw (private mode, blocked site data); the theme then just follows the system.
const readMode = (): ThemeMode => {
  try {
    const v = localStorage.getItem(THEME_STORAGE_KEY);
    return v === 'light' || v === 'dark' ? v : 'system';
  } catch {
    return 'system';
  }
};

const systemDark = () => typeof window !== 'undefined' && window.matchMedia(DARK_QUERY).matches;

/** The theme actually shown for a mode. */
export const resolveTheme = (mode: ThemeMode, prefersDark = systemDark()): 'light' | 'dark' =>
  mode === 'system' ? (prefersDark ? 'dark' : 'light') : mode;

const applyClass = () => {
  document.documentElement.classList.toggle('dark', resolveTheme(readMode()) === 'dark');
};

let subscribedToSystem = false;
const subscribe = (cb: () => void) => {
  listeners.add(cb);
  if (!subscribedToSystem) {
    subscribedToSystem = true;
    applyClass();
    window.matchMedia(DARK_QUERY).addEventListener('change', () => { applyClass(); emit(); });
    // A choice made in another tab reaches this one.
    window.addEventListener('storage', (e) => { if (e.key === THEME_STORAGE_KEY) { applyClass(); emit(); } });
  }
  return () => { listeners.delete(cb); };
};

export const setThemeMode = (mode: ThemeMode) => {
  try { localStorage.setItem(THEME_STORAGE_KEY, mode); } catch { /* not remembered */ }
  applyClass();
  emit();
};

/**
 * Theme mode (light / dark / system) persisted in localStorage and mirrored as `.dark` on <html>.
 * index.html applies the same rule before first paint, so there is no flash.
 */
export function useThemeMode() {
  const mode = useSyncExternalStore<ThemeMode>(subscribe, readMode, () => 'system');
  const resolved = useSyncExternalStore<'light' | 'dark'>(subscribe, () => resolveTheme(readMode()), () => 'light');
  const setMode = useCallback((next: ThemeMode) => setThemeMode(next), []);
  return { mode, setMode, resolved, isDark: resolved === 'dark' };
}
