import { formatNumber } from '@/lib/format-number';
import { withUnit } from './chart-format';
import type { ChartPalette } from './chart-palette';
import { tooltipHtml, TOOLTIP_FRAME } from './chart-tooltip';
import type { BarDatum, BarSeries, ChartReference } from './chart-types';

export interface BarOptionInput {
  bars: BarDatum[];
  series: BarSeries[];
  unit?: string | null;
  reference?: ChartReference[];
  highlightIndex?: number;
}

const AXIS_FONT = 12;

/**
 * The ECharts option of amounts per period: bars from zero, at most 24 px wide with a 4 px rounded
 * top, stacked bottom to top when there are several series (a surface gap between segments), the
 * highlighted bar solid and the others soft, its axis label in strong ink. Pure, tested without a canvas.
 */
export const SOFT_BAR_OPACITY = 0.72;

export function buildBarOption({ bars, series, unit, reference = [], highlightIndex }: BarOptionInput, palette: ChartPalette) {
  const isStacked = series.length > 1;
  const top = series[series.length - 1];
  const isSoft = (n: number) => highlightIndex != null && !isStacked && n !== highlightIndex;

  return {
    animation: false,
    textStyle: { fontFamily: palette.fontFamily, color: palette.tick },
    grid: { top: 16, right: 12, bottom: 28, left: 44 },
    tooltip: {
      trigger: 'axis', ...TOOLTIP_FRAME,
      axisPointer: { type: 'shadow', shadowStyle: { color: palette.hover, opacity: 1 } },
      formatter: (params: unknown) => {
        const bar = bars[(params as { dataIndex: number }[])[0]?.dataIndex ?? -1];
        if (!bar) return '';
        const rows = series.flatMap((s) => {
          const v = bar.values[s.id];
          return v == null ? [] : [{ key: s.id, label: s.label, value: withUnit(v, unit), tone: s.tone ?? 'primary' }];
        });
        return tooltipHtml(bar.title ?? bar.label, rows);
      },
    },
    xAxis: {
      type: 'category',
      data: bars.map((b) => b.key),
      axisLine: { show: false }, axisTick: { show: false },
      axisLabel: {
        color: palette.tick, fontSize: AXIS_FONT, hideOverlap: true,
        // Every label while they fit (a week, a day of hours); longer runs thin out.
        interval: bars.length <= 12 ? 0 : 'auto',
        formatter: (_: string, n: number) => (n === highlightIndex ? `{strong|${bars[n].label}}` : bars[n]?.label ?? ''),
        rich: { strong: { color: palette.tickStrong, fontWeight: 600, fontSize: AXIS_FONT } },
      },
    },
    yAxis: {
      type: 'value', splitNumber: 3,
      ...(reference.length ? {
        min: ({ min }: { min: number }) => Math.min(0, min, ...reference.map((r) => r.value)),
        max: ({ max }: { max: number }) => Math.max(0, max, ...reference.map((r) => r.value)),
      } : {}),
      axisLine: { show: false }, axisTick: { show: false },
      splitLine: { lineStyle: { color: palette.grid } },
      axisLabel: { color: palette.tick, fontSize: AXIS_FONT, formatter: (value: number) => formatNumber(value) },
    },
    series: series.map((s) => ({
      type: 'bar', id: s.id, name: s.label, animation: false,
      stack: isStacked ? 'stack' : undefined,
      barMaxWidth: 24, barCategoryGap: '30%',
      emphasis: { disabled: true },
      itemStyle: {
        color: palette.tone[s.tone ?? 'primary'],
        // Only the top of a stack is rounded; a 2 px surface gap separates stacked segments.
        borderRadius: s === top ? [4, 4, 0, 0] : 0,
        ...(isStacked ? { borderColor: palette.surface, borderWidth: 1 } : {}),
      },
      // 0.72, not lower: a soft bar is still data and needs 3:1 against the card in both themes (WCAG 1.4.11).
      data: bars.map((b, n) => ({ value: b.values[s.id] ?? null, itemStyle: { opacity: isSoft(n) ? SOFT_BAR_OPACITY : 1 } })),
      ...(s === series[0] && reference.length ? {
        markLine: {
          silent: true, symbol: 'none', animation: false,
          data: reference.map((r) => ({
            yAxis: r.value,
            lineStyle: { color: palette.tone[r.tone ?? 'crit'], type: [6, 5], width: 1 },
            label: { show: true, position: 'insideEndTop', formatter: r.label, color: palette.ink[r.tone ?? 'crit'], fontSize: AXIS_FONT },
          })),
        },
      } : {}),
    })),
  };
}
