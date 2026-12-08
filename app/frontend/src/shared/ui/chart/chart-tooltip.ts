import type { ChartTone } from './chart-tones';
import { TONE_COLOUR } from './chart-tones';

export interface TooltipRow { key: string; label: string; value: string; note?: string | null; tone: ChartTone; isDashed?: boolean }

const escape = (text: string) => text.replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

/**
 * The one tooltip of every chart, as the HTML ECharts places: the time or category on top, then
 * one row per series with its swatch. Values lead and stay in text ink; the swatch alone carries the
 * series colour. Every string is escaped: point names come from devices.
 */
export function tooltipHtml(title: string, rows: TooltipRow[]): string {
  if (!rows.length) return '';
  const items = rows.map((r) => {
    const colour = TONE_COLOUR[r.tone];
    const swatch = r.isDashed
      ? `<i class="inline-block h-0.75 w-4 shrink-0 rounded-pill" style="background:repeating-linear-gradient(90deg,${colour} 0 4px,transparent 4px 7px)"></i>`
      : `<i class="inline-block size-2.5 shrink-0 rounded-inner" style="background:${colour}"></i>`;
    const note = r.note ? `<span class="font-normal text-muted-foreground"> (${escape(r.note)})</span>` : '';
    return `<li class="flex items-center gap-2">${swatch}<span class="flex-1 text-foreground-secondary">${escape(r.label)}</span><span class="font-semibold text-foreground tabular-nums">${escape(r.value)}${note}</span></li>`;
  });
  return `<div class="min-w-36 rounded-control border bg-popover px-3 py-2 text-caption text-popover-foreground shadow-overlay"><div class="mb-1.5 font-medium text-foreground-secondary">${escape(title)}</div><ul class="m-0 flex list-none flex-col gap-1 p-0">${items.join('')}</ul></div>`;
}

/** ECharts' own tooltip box steps aside: the HTML above is the whole look. */
export const TOOLTIP_FRAME = { backgroundColor: 'transparent', borderWidth: 0, padding: 0, extraCssText: 'box-shadow:none;' } as const;
