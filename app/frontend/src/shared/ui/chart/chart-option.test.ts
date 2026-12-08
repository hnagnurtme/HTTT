import { describe, expect, it } from 'vitest';
import { buildBarOption } from './bar-option';
import { formatBucketDay } from './chart-format';
import { readChartPalette } from './chart-palette';
import { buildLineOption, lineKeyboard } from './line-option';
import { withGaps } from './series-band';

// Tokens resolve to their own names, so an assertion reads which token a mark wears.
const palette = readChartPalette((token) => token);

interface Series { id: string; type: string; data: unknown[]; stack?: string; stackStrategy?: string; areaStyle?: unknown; lineStyle?: { type?: unknown; width?: number }; markPoint?: { data: { coord: unknown[] }[] }; markLine?: { data: { yAxis: number; label: { formatter: string; color: string } }[] }; markArea?: { data: unknown[] } }
const seriesOf = (option: { series: unknown[] }) => option.series as Series[];
const tooltip = (option: { tooltip: unknown }, params: unknown) => (option.tooltip as { formatter: (p: unknown) => string }).formatter(params);

const hourly = [
  { t: '2026-11-24T07:00:00Z', v: 21.5, min: 20, max: 23 },
  { t: '2026-11-24T08:00:00Z', v: 24.5, min: 24, max: 26 },
  // 09:00 and 10:00 missing.
  { t: '2026-11-24T11:00:00Z', v: 22, min: 21, max: 23.5 },
];

describe('buildLineOption', () => {
  it('draws hourly buckets as a min-max band stacked with stackStrategy "all", under the average line', () => {
    const [min, range, line] = seriesOf(buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }], bucket: '1h' }, palette));
    expect([min.stack, range.stack]).toEqual(['band-v', 'band-v']);
    expect(range.stackStrategy).toBe('all');
    expect(range.data[0]).toEqual([Date.parse(hourly[0].t), 3]);
    expect(line.areaStyle).toBeUndefined();
  });

  it('breaks the line where buckets are missing and shades the gap', () => {
    const line = seriesOf(buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }], bucket: '1h' }, palette)).at(-1)!;
    expect(line.data).toContainEqual([Date.parse('2026-11-24T09:00:00.000Z'), null]);
    expect(line.markArea?.data).toEqual([[{ xAxis: Date.parse('2026-11-24T09:00:00Z') }, { xAxis: Date.parse('2026-11-24T11:00:00Z') }]]);
  });

  it('marks every isolated reading without joining missing buckets', () => {
    const points = [hourly[0], hourly[2]];
    const line = seriesOf(buildLineOption({ series: [{ id: 'v', label: 'T', points }], bucket: '1h' }, palette)).at(-1);
    expect(line?.markPoint?.data.map((mark) => mark.coord)).toEqual(points.map(({ t, v }) => [Date.parse(t), v]));
  });

  it('uses dates when the requested window spans days even if the readings are close together', () => {
    const option = buildLineOption({
      series: [{ id: 'v', label: 'T', points: hourly.slice(0, 2) }],
      window: { from: '2026-11-20T00:00:00', to: '2026-11-27T00:00:00' },
    }, palette);
    expect(option.xAxis.axisLabel.formatter(new Date('2026-11-24T00:00:00').getTime())).toBe('24/11');
  });

  it('draws raw readings as one line over a wash, with no band and no gaps', () => {
    const drawn = seriesOf(buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }] }, palette));
    expect(drawn).toHaveLength(1);
    expect(drawn[0].areaStyle).toEqual({ color: '--chart-1', opacity: 0.1 });
    expect(drawn[0].data).toHaveLength(3);
  });

  it('marks the latest reading, dashes a compare series and labels a reference line', () => {
    const drawn = seriesOf(buildLineOption({
      series: [{ id: 'today', label: 'Hôm nay', points: hourly }, { id: 'yday', label: 'Hôm qua', isCompare: true, points: hourly }],
      reference: [{ value: 25, label: 'Ngưỡng rule' }],
    }, palette));
    const today = drawn.find((s) => s.id === 'today')!;
    const yday = drawn.find((s) => s.id === 'yday')!;
    expect(today.markPoint?.data).toEqual([{ coord: [Date.parse(hourly[2].t), 22], symbolSize: 9 }]);
    expect(today.markLine?.data[0]).toMatchObject({ yAxis: 25, label: { formatter: 'Ngưỡng rule', color: '--danger' } });
    expect(yday.lineStyle).toMatchObject({ type: [5, 5], width: 1.5 });
    expect(yday.markPoint).toBeUndefined();
  });

  it('says "từ lệnh" in the tooltip for a value taken from a command, and the bucket range', () => {
    const option = buildLineOption({
      series: [{ id: 'v', label: 'fan_state', points: [{ t: '2026-11-24T08:00:00Z', v: 1, note: 'từ lệnh' }, { t: '2026-11-24T09:00:00Z', v: 0, min: 0, max: 1 }] }],
      unit: '%',
    }, palette);
    expect(tooltip(option, [{ axisValue: Date.parse('2026-11-24T08:00:00Z') }])).toContain('1 %<span class="font-normal text-muted-foreground"> (từ lệnh)</span>');
    expect(tooltip(option, [{ axisValue: Date.parse('2026-11-24T09:00:00Z') }])).toContain('0 %<span class="font-normal text-muted-foreground"> (0 - 1)</span>');
  });

  it('escapes point names in the tooltip', () => {
    const option = buildLineOption({ series: [{ id: 'v', label: '<b>x</b>', points: [{ t: '2026-11-24T08:00:00Z', v: 1 }] }] }, palette);
    expect(tooltip(option, [{ axisValue: Date.parse('2026-11-24T08:00:00Z') }])).toContain('&#60;b&#62;x&#60;/b&#62;');
  });

  it('adds the zoom strip only when asked', () => {
    expect(buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }] }, palette)).not.toHaveProperty('dataZoom');
    expect(buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }], isZoomable: true }, palette).dataZoom).toMatchObject([{ type: 'slider' }]);
  });

  it('walks the main line with the keyboard, past its band', () => {
    const option = buildLineOption({ series: [{ id: 'v', label: 'T', points: hourly }], bucket: '1h' }, palette);
    expect(lineKeyboard(option, 'v')).toEqual({ seriesIndex: 2, dataIndices: [0, 1, 3] });
  });

  it('names a daily bucket by the database day (Asia/Ho_Chi_Minh), whatever zone the browser is in', () => {
    // Midnight of 24/11 in Ho Chi Minh is 17:00 UTC on the 23rd.
    const t = '2026-11-23T17:00:00Z';
    const option = buildLineOption({ series: [{ id: 'v', label: 'T', points: [{ t, v: 1 }] }], bucket: '1d' }, palette);
    expect(tooltip(option, [{ axisValue: Date.parse(t) }])).toContain('24/11/2026');
    expect(option.xAxis.axisLabel.formatter(Date.parse(t))).toBe('24/11');
  });
});

describe('formatBucketDay', () => {
  it('reads the instant in the bucket zone', () => {
    expect(formatBucketDay('2026-12-31T17:00:00Z')).toBe('01/01');
    expect(formatBucketDay('2026-12-31T16:59:00Z', true)).toBe('31/12/2026');
  });
});

describe('withGaps', () => {
  it('leaves raw samples alone', () => {
    expect(withGaps(hourly, 'raw')).toHaveLength(3);
  });
});

describe('buildBarOption', () => {
  const bars = ['20/11', '21/11', '22/11'].map((label, n) => ({ key: `2026-11-${20 + n}`, label, title: `Ngày ${label}`, values: { v: n + 1 } }));

  it('draws the highlighted bar solid, the others soft, and bolds its label', () => {
    const option = buildBarOption({ bars, series: [{ id: 'v', label: 'Cảnh báo' }], highlightIndex: 2 }, palette);
    const data = seriesOf(option)[0].data as { itemStyle: { opacity: number } }[];
    expect(data.map((d) => d.itemStyle.opacity)).toEqual([0.72, 0.72, 1]);
    const format = (option.xAxis.axisLabel.formatter);
    expect([format('', 0), format('', 2)]).toEqual(['20/11', '{strong|22/11}']);
  });

  it('extends the axis to include an outlying reference line', () => {
    const option = buildBarOption({ bars, series: [{ id: 'v', label: 'Cảnh báo' }], reference: [{ label: 'Threshold', value: 100 }] }, palette);
    expect(option.yAxis.min?.({ min: 1 })).toBe(0);
    expect(option.yAxis.max?.({ max: 3 })).toBe(100);
    expect(seriesOf(option)[0].markLine?.data[0]?.yAxis).toBe(100);
  });

  it('stacks several series with only the top rounded', () => {
    const option = buildBarOption({ bars, series: [{ id: 'c', label: 'Nghiêm trọng', tone: 'crit' }, { id: 'w', label: 'Cảnh báo', tone: 'warn' }] }, palette);
    const [crit, warn] = option.series;
    expect([crit.stack, warn.stack]).toEqual(['stack', 'stack']);
    expect([crit.itemStyle.borderRadius, warn.itemStyle.borderRadius]).toEqual([0, [4, 4, 0, 0]]);
    expect(crit.itemStyle.color).toBe('--danger-solid');
  });

  it('titles the tooltip with the bar title and lists each series', () => {
    const option = buildBarOption({ bars, series: [{ id: 'v', label: 'Cảnh báo' }], unit: 'lần' }, palette);
    const html = tooltip(option, [{ dataIndex: 1 }]);
    expect(html).toContain('Ngày 21/11');
    expect(html).toContain('2 lần');
  });
});
