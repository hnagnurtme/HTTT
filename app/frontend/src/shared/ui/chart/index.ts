/*
 * Chart kit (VEEP mockup chart screens; the time-series drawing is ported from RTS). The components
 * here import no ECharts: each draws its states, then loads its ECharts plot on demand, so pages need
 * no lazy() or Suspense of their own and the library stays out of the entry chunk.
 */
export { BarChart, type BarChartProps } from './bar-chart';
export { formatBucketDay } from './chart-format';
export { ChartCard, ChartFigures, type ChartFigure } from './chart-card';
export { ChartLegend, Swatch, type LegendItem } from './chart-legend';
export { ChartSkeleton } from './chart-state';
export type { ChartTone } from './chart-tones';
export type { BarDatum, BarSeries, ChartPoint, ChartReference, LineSeries } from './chart-types';
export { DonutChart, type DonutSegment } from './donut-chart';
export { LineChart, type LineChartProps } from './line-chart';
export { bucketOf, type ChartBucket } from './time-axis';
