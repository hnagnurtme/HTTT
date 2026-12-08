import { formatNumber } from '@/lib/format-number';
import { cn } from '@/lib/utils';
import { TONE_COLOUR, type ChartTone } from './chart-tones';

export interface LegendItem { label: string; tone: ChartTone; shape?: 'dot' | 'line' | 'dash'; count?: number }

/** Mockup `.legend`: swatch and name per series, so identity never rests on colour alone. */
export function ChartLegend({ items, className }: { items: LegendItem[]; className?: string }) {
  return (
    <ul className={cn('m-0 flex list-none flex-wrap gap-x-3.5 gap-y-1.5 p-0 text-caption text-foreground-secondary', className)}>
      {items.map((i) => (
        <li key={i.label} className="inline-flex items-center gap-1.5">
          <Swatch tone={i.tone} shape={i.shape} />
          {i.label}
          {i.count != null && <b className="font-semibold text-foreground tabular-nums">{formatNumber(i.count)}</b>}
        </li>
      ))}
    </ul>
  );
}

/** Series key: a dot for bars and segments, a short line for a line, dashed for a compare line. */
export function Swatch({ tone, shape = 'dot' }: { tone: ChartTone; shape?: 'dot' | 'line' | 'dash' }) {
  const colour = TONE_COLOUR[tone];
  if (shape === 'dot') return <i className="inline-block size-2.5 shrink-0 rounded-inner" style={{ background: colour }} aria-hidden />;
  return (
    <i
      className="inline-block h-0.75 w-4 shrink-0 rounded-pill"
      style={shape === 'dash' ? { background: `repeating-linear-gradient(90deg, ${colour} 0 4px, transparent 4px 7px)` } : { background: colour }}
      aria-hidden
    />
  );
}
