import { useSyncExternalStore } from 'react';

/** Breakpoints the shell and tables agree on. `rail` is where the icon rail gives way to the menu button. */
export const BREAKPOINTS = { md: 768, rail: 860, lg: 1024 } as const;
export type Breakpoint = keyof typeof BREAKPOINTS;

const queryOf = (bp: Breakpoint) => `(min-width: ${BREAKPOINTS[bp]}px)`;

/** True when the viewport matches `query`; re-renders when it changes. */
export function useMediaQuery(query: string) {
  return useSyncExternalStore(
    (cb) => {
      const mql = window.matchMedia(query);
      mql.addEventListener('change', cb);
      return () => mql.removeEventListener('change', cb);
    },
    () => window.matchMedia(query).matches,
    () => false,
  );
}

/** True when the viewport is at least `bp` wide. */
export const useMinWidth = (bp: Breakpoint) => useMediaQuery(queryOf(bp));
