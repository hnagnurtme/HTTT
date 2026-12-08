/**
 * Chart colours are design tokens. The DOM (legend, tooltip, donut) reads them as CSS variables;
 * the canvas gets them resolved by `chart-palette.ts`. The accent is the main data hue; status
 * families mean status only.
 */
export type ChartTone = 'primary' | 'ok' | 'warn' | 'crit' | 'off' | 'info' | 'maint' | 'compare';

export const TONE_COLOUR: Record<ChartTone, string> = {
  primary: 'var(--chart-1)',
  ok: 'var(--success-solid)',
  warn: 'var(--warning-solid)',
  crit: 'var(--danger-solid)',
  off: 'var(--neutral-solid)',
  info: 'var(--info-solid)',
  maint: 'var(--maint-solid)',
  compare: 'var(--muted-foreground)',
};

/** The donut's caption ink (SVG reads CSS variables directly). */
export const CHART_INK = { tick: 'var(--muted-foreground)' } as const;

export const lineTone = (s: { tone?: ChartTone; isCompare?: boolean }): ChartTone => s.tone ?? (s.isCompare ? 'compare' : 'primary');
