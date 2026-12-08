import { useTranslation } from 'react-i18next';
import type { ReactNode } from 'react';
import { ChartLegend } from './chart-legend';
import { chartFallback } from './chart-fallback';
import { summarizeDonut } from './chart-summary';
import { CHART_INK, TONE_COLOUR, type ChartTone } from './chart-tones';
import type { ChartStateProps } from './chart-types';

export interface DonutSegment { label: string; value: number; tone: ChartTone }

const R = 54;
const C = 2 * Math.PI * R;

/**
 * Parts of one whole (mockup "Thiết bị theo trạng thái", "Công việc theo bước"): a ring with the
 * headline in the middle and a legend with counts beside it. Plain SVG: no recharts to load.
 */
export function DonutChart({
  segments,
  centre,
  caption,
  label,
  ...state
}: ChartStateProps & {
  segments: DonutSegment[];
  /** The headline in the ring: a total or a share ("78%"). */
  centre: ReactNode;
  caption: string;
  label: string;
}) {
  const { t } = useTranslation();
  const total = segments.reduce((sum, s) => sum + s.value, 0);
  const fallback = chartFallback({ ...state, kind: 'donut', height: 132, hasData: total > 0 });
  if (fallback) return fallback;
  // Where each segment starts along the ring: the sum of the segments before it.
  const starts = segments.map((_, n) => segments.slice(0, n).reduce((sum, s) => sum + (s.value / total) * C, 0));
  return (
    <div className="flex items-center gap-5">
      <svg viewBox="0 0 140 140" className="size-33 shrink-0" role="img" aria-label={summarizeDonut(label, segments, t)}>
        <circle cx="70" cy="70" r={R} fill="none" stroke="var(--sunken)" strokeWidth="16" />
        {segments.map((s, n) => {
          const length = (s.value / total) * C;
          // A 2 px surface gap between segments, unless one segment is the whole ring.
          const gap = s.value === total ? 0 : 2;
          return (
            <circle
              key={s.label} data-segment={s.label} cx="70" cy="70" r={R} fill="none" stroke={TONE_COLOUR[s.tone]} strokeWidth="16"
              strokeDasharray={`${Math.max(length - gap, 0)} ${C}`} strokeDashoffset={-starts[n]} transform="rotate(-90 70 70)"
            />
          );
        })}
        <text x="70" y="72" textAnchor="middle" fontSize="24" fontWeight="700" fill="var(--foreground)" className="tabular-nums">{centre}</text>
        <text x="70" y="92" textAnchor="middle" fontSize="12" fill={CHART_INK.tick}>{caption}</text>
      </svg>
      <ChartLegend className="flex-1 flex-col flex-nowrap gap-2 text-label [&_li]:flex [&_li>b]:ml-auto" items={segments.map((s) => ({ label: s.label, tone: s.tone, count: s.value }))} />
    </div>
  );
}
