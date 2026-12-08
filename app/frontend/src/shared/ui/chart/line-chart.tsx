import { useTranslation } from 'react-i18next';
import { lazy, Suspense } from 'react';
import { chartFallback } from './chart-fallback';
import { ChartSkeleton } from './chart-state';
import { summarizeLine } from './chart-summary';
import type { ChartReference, ChartStateProps, LineSeries } from './chart-types';
import type { ChartBucket } from './time-axis';

// ECharts loads with the first chart on screen, never with the entry chunk.
const LinePlot = lazy(() => import('./line-plot'));

export interface LineChartProps extends ChartStateProps {
  /** One main series (accent, area wash, latest point marked) and optional compare series. */
  series: LineSeries[];
  /** Accessible name; the aria summary adds the range and the latest value. */
  label: string;
  unit?: string | null;
  reference?: ChartReference[];
  /** Consumption-style series start the Y axis at 0. */
  fromZero?: boolean;
  /**
   * What one point stands for: `raw` readings, or `1h` / `1d` buckets. Buckets draw their min-max
   * band, break the line where a bucket is missing, and `1d` reads dates instead of 00:00.
   */
  bucket?: ChartBucket;
  /** A zoom strip under the plot, for long histories. */
  isZoomable?: boolean;
  /** The window asked for: the time axis spans it even where readings stop short. */
  window?: { from: string; to: string };
  height?: number;
}

/** Values over time (mockup "Công suất điện toàn khu", device "Dữ liệu 24 giờ"). */
export function LineChart(props: LineChartProps) {
  const { t } = useTranslation();
  const height = props.height ?? 180;
  const hasData = props.series.some((s) => s.points.some((p) => p.v != null));
  const fallback = chartFallback({ ...props, kind: 'line', height, hasData });
  if (fallback) return fallback;
  return (
    <div role="img" aria-label={summarizeLine(props.label, props.series, props.unit, props.bucket, t)} className="min-w-0">
      <Suspense fallback={<ChartSkeleton kind="line" height={height} />}>
        <LinePlot {...props} height={height} />
      </Suspense>
    </div>
  );
}
