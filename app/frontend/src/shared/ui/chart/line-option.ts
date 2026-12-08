import dayjs from 'dayjs';
import { formatNumber } from '@/lib/format-number';
import { formatBucketDay, timeTickFormat, TOOLTIP_TIME, withUnit } from './chart-format';
import type { ChartPalette } from './chart-palette';
import { lineTone } from './chart-tones';
import { tooltipHtml, TOOLTIP_FRAME, type TooltipRow } from './chart-tooltip';
import type { ChartPoint, ChartReference, LineSeries } from './chart-types';
import { bandSeries, gapRegions, hasBand, withGaps } from './series-band';
import type { ChartBucket } from './time-axis';

export interface LineOptionInput {
  series: LineSeries[];
  unit?: string | null;
  reference?: ChartReference[];
  fromZero?: boolean;
  bucket?: ChartBucket;
  isZoomable?: boolean;
  /** The window asked for; the axis spans it even where readings stop short (RTS: `window`). */
  window?: { from: string; to: string };
}

/** Axis labels are reference, not content: `text-caption`. */
const AXIS_FONT = 12;

/**
 * The ECharts option of a time series (RTS area chart, reduced to the device-service case): the
 * main series as a line over its min-max band (aggregated buckets) or over a faint wash (raw), a
 * compare series dashed, reference lines with labels, the latest reading marked, missing buckets as
 * breaks with a shaded gap, and an optional zoom strip. Pure, so it is tested without a canvas.
 */
export function buildLineOption(input: LineOptionInput, palette: ChartPalette) {
  const { series, unit, reference = [], fromZero = false, bucket = 'raw', isZoomable = false, window } = input;
  const main = series.find((s) => !s.isCompare) ?? series[0];
  const times = series.flatMap((s) => s.points.map((p) => p.t)).sort();
  const tickFormat = timeTickFormat(window ? [window.from, window.to] : times);
  const isDaily = bucket === '1d';
  const tickLabel = (value: number) => (isDaily ? formatBucketDay(value) : dayjs(value).format(tickFormat));
  // Point lookup for the tooltip: ECharts hands back the axis instant, the rows come from here.
  const byTime = new Map(series.map((s) => [s.id, new Map(s.points.map((p) => [Date.parse(p.t), p]))]));
  const refs = reference.map((r) => r.value);

  const drawn = series.flatMap((s) => {
    const colour = palette.tone[lineTone(s)];
    const slots = withGaps(s.points, bucket);
    const isMain = s === main;
    const withBand = isMain && bucket !== 'raw' && hasBand(s.points);
    const latest = isMain ? [...s.points].reverse().find((p) => p.v != null) : undefined;
    const gaps = isMain ? gapRegions(s.points, bucket) : [];
    const markers = slots.flatMap((point, index) => {
      if (point.v == null) return [];
      const isLatest = point === latest;
      const isIsolated = slots[index - 1]?.v == null && slots[index + 1]?.v == null;
      return isLatest || isIsolated
        ? [{ coord: [Date.parse(point.t), point.v], symbolSize: isLatest ? 9 : 7 }]
        : [];
    });
    const line = {
      type: 'line', id: s.id, name: s.label,
      data: slots.map((p) => [Date.parse(p.t), p.v]),
      showSymbol: false, symbolSize: 8, connectNulls: false, animation: false, z: 3,
      lineStyle: { width: s.isCompare ? 1.5 : 2, type: s.isCompare ? [5, 5] : 'solid', color: colour, cap: 'round', join: 'round' },
      itemStyle: { color: colour, borderColor: palette.surface, borderWidth: 2 },
      emphasis: { disabled: true },
      // A wash under a raw line; an aggregated line has its band instead.
      ...(isMain && !withBand ? { areaStyle: { color: colour, opacity: 0.1 } } : {}),
      ...(markers.length ? {
        markPoint: {
          silent: true, animation: false, symbol: 'circle', symbolSize: 9, label: { show: false },
          itemStyle: { color: colour, borderColor: palette.surface, borderWidth: 2 },
          data: markers,
        },
      } : {}),
      ...(isMain && reference.length ? {
        markLine: {
          silent: true, symbol: 'none', animation: false,
          data: reference.map((r) => ({
            yAxis: r.value,
            lineStyle: { color: palette.tone[r.tone ?? 'crit'], type: [6, 5], width: 1 },
            label: { show: true, position: 'insideStartTop', formatter: r.label, color: palette.ink[r.tone ?? 'crit'], fontSize: AXIS_FONT },
          })),
        },
      } : {}),
      ...(gaps.length ? {
        markArea: { silent: true, itemStyle: { color: palette.hover }, data: gaps.map((g) => [{ xAxis: g.from }, { xAxis: g.to }]) },
      } : {}),
    };
    return withBand ? [...bandSeries(slots, s.id, colour), line] : [line];
  });

  const tooltipRows = (instant: number): TooltipRow[] =>
    series.flatMap((s) => {
      const p: ChartPoint | undefined = byTime.get(s.id)?.get(instant);
      if (p?.v == null) return [];
      const range = p.min != null && p.max != null && p.min !== p.max ? `${formatNumber(p.min)} - ${formatNumber(p.max)}` : null;
      return [{ key: s.id, label: s.label, value: withUnit(p.v, unit), note: [p.note, range].filter(Boolean).join(', ') || null, tone: lineTone(s), isDashed: s.isCompare }];
    });

  return {
    animation: false,
    textStyle: { fontFamily: palette.fontFamily, color: palette.tick },
    grid: { top: 16, right: 12, bottom: isZoomable ? 64 : 28, left: 52 },
    tooltip: {
      trigger: 'axis', ...TOOLTIP_FRAME,
      axisPointer: { type: 'line', lineStyle: { color: palette.cursor } },
      formatter: (params: unknown) => {
        const first = (params as { axisValue?: number }[])[0];
        const instant = Number(first?.axisValue);
        return tooltipHtml(isDaily ? formatBucketDay(instant, true) : dayjs(instant).format(TOOLTIP_TIME), tooltipRows(instant));
      },
    },
    xAxis: {
      type: 'time',
      // Four or five instants across: a label every five minutes reads as noise.
      splitNumber: 4,
      axisLine: { show: false }, axisTick: { show: false }, splitLine: { show: false },
      axisLabel: { color: palette.tick, fontSize: AXIS_FONT, hideOverlap: true, formatter: tickLabel },
      ...(window
        ? { min: Date.parse(window.from), max: Date.parse(window.to) }
        : times.length ? { min: Date.parse(times[0]), max: Date.parse(times[times.length - 1]) } : {}),
    },
    yAxis: {
      type: 'value',
      // Sensor values are read against their own range; consumption from zero.
      scale: !fromZero,
      splitNumber: 3,
      axisLine: { show: false }, axisTick: { show: false },
      splitLine: { lineStyle: { color: palette.grid } },
      axisLabel: { color: palette.tick, fontSize: AXIS_FONT, formatter: (value: number) => formatNumber(value) },
      // A reference outside the readings still shows: the axis stretches to hold it.
      ...(refs.length ? {
        min: (extent: { min: number }) => (fromZero ? 0 : Math.min(extent.min, ...refs)),
        max: (extent: { max: number }) => Math.max(extent.max, ...refs),
      } : {}),
    },
    ...(isZoomable ? {
      dataZoom: [
        {
          // A quiet strip: the readings in outline, the chosen span tinted, thin handles.
          type: 'slider', filterMode: 'none', height: 20, bottom: 8, showDetail: false, brushSelect: false,
          borderColor: palette.border, backgroundColor: 'transparent', fillerColor: palette.hover,
          dataBackground: { lineStyle: { color: palette.grid }, areaStyle: { color: palette.grid, opacity: 0.4 } },
          selectedDataBackground: { lineStyle: { color: palette.tick }, areaStyle: { color: palette.tick, opacity: 0.15 } },
          handleSize: '70%', handleStyle: { color: palette.surface, borderColor: palette.cursor },
          moveHandleSize: 0, textStyle: { color: palette.tick, fontSize: AXIS_FONT },
        },
      ],
    } : {}),
    series: drawn,
  };
}

/** Where the arrow keys walk: the main line in the built option, after any band series drawn before it. */
export function lineKeyboard(option: { series: { id?: string; data: (number | null)[][] }[] }, mainId: string) {
  const seriesIndex = option.series.findIndex((s) => s.id === mainId);
  const dataIndices = option.series[seriesIndex]?.data.flatMap(([, value], index) => value == null ? [] : [index]) ?? [];
  return { seriesIndex, dataIndices };
}

/** The series the arrow keys and the latest-point marker belong to. */
export const mainSeriesId = (series: LineSeries[]) => (series.find((s) => !s.isCompare) ?? series[0]).id;
