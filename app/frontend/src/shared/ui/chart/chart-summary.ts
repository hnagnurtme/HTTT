import dayjs from 'dayjs';
import type { TFunction } from 'i18next';
import i18n from '@/i18n';
import { formatNumber } from '@/lib/format-number';
import { formatBucketDay, withUnit } from './chart-format';
import type { BarDatum, BarSeries, ChartPoint, LineSeries } from './chart-types';
import type { ChartBucket } from './time-axis';

/*
 * The accessible name of a chart: what it shows and the numbers a sighted reader takes from it
 * (range, latest, total), so a screen reader gets the chart's point without the plot.
 */

function seriesSummary(label: string, points: ChartPoint[], unit: string | null | undefined, bucket: ChartBucket, t: TFunction): string {
  const read = points.filter((p): p is ChartPoint & { v: number } => p.v != null);
  if (!read.length) return t('{{label}}: chưa có dữ liệu', { label });
  const min = Math.min(...read.map((p) => bucket === 'raw' ? p.v : p.min ?? p.v));
  const max = Math.max(...read.map((p) => bucket === 'raw' ? p.v : p.max ?? p.v));
  const last = read[read.length - 1];
  const date = bucket === '1d' ? formatBucketDay(last.t) : dayjs(last.t).format('HH:mm DD/MM');
  return t('{{label}}: thấp nhất {{min}}, cao nhất {{max}}, gần nhất {{latest}} lúc {{date}}, {{count}} giá trị', {
    label, min: withUnit(min, unit), max: withUnit(max, unit), latest: withUnit(last.v, unit), date, count: read.length,
  });
}

export function summarizeLine(label: string, series: LineSeries[], unit?: string | null, bucket: ChartBucket = 'raw', t = i18n.t): string {
  return [label, ...series.map((s) => seriesSummary(s.label, s.points, unit, bucket, t))].join('. ');
}

export function summarizeBars(label: string, bars: BarDatum[], series: BarSeries[], unit?: string | null, t = i18n.t): string {
  const totals = bars.map((b) => series.reduce((sum, s) => sum + (b.values[s.id] ?? 0), 0));
  const total = totals.reduce((a, b) => a + b, 0);
  if (!bars.length) return t('{{label}}: chưa có dữ liệu', { label });
  const top = totals.indexOf(Math.max(...totals));
  const parts = [
    t('{{label}}: tổng {{value}}', { label, value: withUnit(total, unit) }),
    t('cao nhất {{label}} với {{value}}', { label: bars[top].title ?? bars[top].label, value: withUnit(totals[top], unit) }),
  ];
  if (series.length > 1) parts.push(series.map((s) => `${s.label} ${formatNumber(bars.reduce((sum, b) => sum + (b.values[s.id] ?? 0), 0))}`).join(', '));
  return parts.join('; ');
}

export function summarizeDonut(label: string, segments: { label: string; value: number }[], t = i18n.t): string {
  const total = segments.reduce((sum, s) => sum + s.value, 0);
  return t('{{label}}: {{segments}}; tổng {{value}}', {
    label, segments: segments.map((s) => `${s.label} ${formatNumber(s.value)}`).join(', '), value: formatNumber(total),
  });
}
