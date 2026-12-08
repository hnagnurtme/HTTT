import { useSyncExternalStore } from 'react';
import type { ChartTone } from './chart-tones';

/*
 * ECharts paints on a canvas, which cannot read `var(--x)`. So the palette is the design tokens,
 * resolved from the document at render and read again when `.dark` flips: charts keep one source of
 * colour (index.css) instead of RTS's own hex table.
 */

export interface ChartPalette {
  tone: Record<ChartTone, string>;
  /** Status ink for text on the surface (reference labels). */
  ink: Record<ChartTone, string>;
  grid: string;
  tick: string;
  tickStrong: string;
  cursor: string;
  surface: string;
  hover: string;
  popover: string;
  popoverText: string;
  border: string;
  fontFamily: string;
}

const TONE_TOKEN: Record<ChartTone, string> = {
  primary: '--chart-1', ok: '--success-solid', warn: '--warning-solid', crit: '--danger-solid',
  off: '--neutral-solid', info: '--info-solid', maint: '--maint-solid', compare: '--muted-foreground',
};
const INK_TOKEN: Record<ChartTone, string> = {
  primary: '--primary-ink', ok: '--success', warn: '--warning', crit: '--danger',
  off: '--neutral', info: '--info', maint: '--maint', compare: '--muted-foreground',
};

function mapTones(read: (token: string) => string, tokens: Record<ChartTone, string>) {
  return Object.fromEntries(Object.entries(tokens).map(([tone, token]) => [tone, read(token)])) as Record<ChartTone, string>;
}

/** The palette as painted now. Exported for tests, which pass their own reader. */
export function readChartPalette(read: (token: string) => string): ChartPalette {
  return {
    tone: mapTones(read, TONE_TOKEN),
    ink: mapTones(read, INK_TOKEN),
    grid: read('--border'),
    tick: read('--muted-foreground'),
    tickStrong: read('--foreground'),
    cursor: read('--border-strong'),
    surface: read('--card'),
    hover: read('--muted'),
    popover: read('--popover'),
    popoverText: read('--popover-foreground'),
    border: read('--border'),
    fontFamily: read('--font-sans') || 'sans-serif',
  };
}

function subscribe(onChange: () => void) {
  const observer = new MutationObserver(onChange);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class', 'data-theme'] });
  return () => observer.disconnect();
}

// The theme is the snapshot; a palette is resolved once per theme and reused, so the chart option
// stays equal between renders and ECharts is not reset for nothing.
const themeSnapshot = () => (document.documentElement.classList.contains('dark') ? 'dark' : 'light');
const resolved = new Map<string, ChartPalette>();

function paletteFor(theme: string): ChartPalette {
  let palette = resolved.get(theme);
  if (!palette) {
    const style = getComputedStyle(document.documentElement);
    palette = readChartPalette((token) => style.getPropertyValue(token).trim());
    resolved.set(theme, palette);
  }
  return palette;
}

export function useChartPalette(): ChartPalette {
  return paletteFor(useSyncExternalStore(subscribe, themeSnapshot));
}
