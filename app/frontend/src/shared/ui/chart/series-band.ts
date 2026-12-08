import { bucketSpanMs, type ChartBucket } from './time-axis';
import type { ChartPoint } from './chart-types';

/*
 * Ported from RTS `shared/ui/chart/series-band.ts`: the min-max band under the average line, and
 * the gaps that break the line where buckets are missing.
 */

/** A slot on the bucket grid: a reading, or `null` where a bucket is missing. */
export type ChartSlot = ChartPoint & { isGap?: boolean };

/**
 * Inserts an explicit hole wherever a bucket is missing. The API omits a bucket with no samples, so
 * the two readings either side would be joined; a `null` between them breaks the line, which is the
 * difference between "nothing happened" and "nobody knows".
 */
export function withGaps(points: readonly ChartPoint[], bucket: ChartBucket): ChartSlot[] {
  const span = bucketSpanMs(bucket);
  if (span === 0 || points.length < 2) return [...points];
  const filled: ChartSlot[] = [];
  for (const [index, point] of points.entries()) {
    const previous = points[index - 1];
    if (previous && Date.parse(point.t) - Date.parse(previous.t) > span * 1.5) {
      filled.push({ t: new Date(Date.parse(previous.t) + span).toISOString(), v: null, min: null, max: null, isGap: true });
    }
    filled.push(point);
  }
  return filled;
}

/** Gaps of two buckets or more, as `[from, to]` instants to shade. */
export function gapRegions(points: readonly ChartPoint[], bucket: ChartBucket): { from: number; to: number }[] {
  const span = bucketSpanMs(bucket);
  if (span === 0) return [];
  const regions: { from: number; to: number }[] = [];
  for (const [index, point] of points.entries()) {
    const previous = points[index - 1];
    if (!previous) continue;
    const from = Date.parse(previous.t) + span;
    const to = Date.parse(point.t);
    if (to - from >= span * 2) regions.push({ from, to });
  }
  return regions;
}

/** True when the series carries a spread worth drawing: some bucket's max differs from its min. */
export const hasBand = (points: readonly ChartPoint[]) => points.some((p) => p.min != null && p.max != null && p.max !== p.min);

/**
 * The band as RTS draws it: an invisible `min` line with the `max - min` width stacked on it.
 * `stackStrategy: 'all'` is load-bearing: ECharts otherwise stacks on the running total of the same
 * sign, so a band below zero (RSSI, a freezer) would float around 0 instead of hugging its line.
 */
export function bandSeries(slots: readonly ChartSlot[], id: string, colour: string) {
  const common = { type: 'line' as const, stack: `band-${id}`, stackStrategy: 'all' as const, showSymbol: false, connectNulls: false, silent: true, animation: false, lineStyle: { opacity: 0 }, tooltip: { show: false }, z: 1 };
  return [
    { ...common, id: `${id}-min`, data: slots.map((p) => [Date.parse(p.t), p.min ?? null]) },
    {
      ...common, id: `${id}-range`, areaStyle: { color: colour, opacity: 0.16 },
      data: slots.map((p) => [Date.parse(p.t), p.max == null || p.min == null ? null : p.max - p.min]),
    },
  ];
}
