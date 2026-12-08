import { useTranslation } from 'react-i18next';
import { lazy, Suspense } from 'react';
import { chartFallback } from './chart-fallback';
import { ChartSkeleton } from './chart-state';
import { summarizeBars } from './chart-summary';
import type { BarDatum, BarSeries, ChartReference, ChartStateProps } from './chart-types';

const BarPlot = lazy(() => import('./bar-plot'));

export interface BarChartProps extends ChartStateProps {
  bars: BarDatum[];
  /** One series, or several stacked bottom to top (status families for levels). */
  series: BarSeries[];
  label: string;
  unit?: string | null;
  reference?: ChartReference[];
  /** The bar that matters now (today, the current hour): solid, the others soft. Single series only. */
  highlightIndex?: number;
  height?: number;
}

/** Amounts per period from zero (mockup "Cảnh báo 7 ngày", consumption per hour or day). */
export function BarChart(props: BarChartProps) {
  const { t } = useTranslation();
  const height = props.height ?? 180;
  const hasData = props.bars.some((b) => props.series.some((s) => b.values[s.id] != null));
  const fallback = chartFallback({ ...props, kind: 'bar', height, hasData });
  if (fallback) return fallback;
  return (
    <div role="img" aria-label={summarizeBars(props.label, props.bars, props.series, props.unit, t)} className="min-w-0">
      <Suspense fallback={<ChartSkeleton kind="bar" height={height} />}>
        <BarPlot {...props} height={height} />
      </Suspense>
    </div>
  );
}
