import type { ChartTone } from './chart-tones';

/**
 * One reading or bucket on a time axis. `v` is the value (a bucket's average); `min` and `max` give
 * the band around it. `note` is said after the value in the tooltip ("từ lệnh").
 */
export interface ChartPoint { t: string; v: number | null; min?: number | null; max?: number | null; note?: string | null }

export interface LineSeries {
  id: string;
  label: string;
  points: ChartPoint[];
  /** Defaults to `primary` for the main series and `compare` for a compare series. */
  tone?: ChartTone;
  /** A baseline to compare against (yesterday, last week): drawn dashed and thin, no fill, no marker. */
  isCompare?: boolean;
}

/** A dashed horizontal rule with its label (a rule threshold, a limit). */
export interface ChartReference { value: number; label: string; tone?: ChartTone }

export interface BarSeries { id: string; label: string; tone?: ChartTone }

/** One bar (or one stack): its axis label, an optional longer tooltip title, a value per series. */
export interface BarDatum { key: string; label: string; title?: string; values: Record<string, number | null> }

/** States every chart draws inside its frame, so a page never shows a blank plot. */
export interface ChartStateProps {
  isLoading?: boolean;
  /** Pass the query error only when there is no data to show (`isError && !data`). */
  error?: unknown;
  onRetry?: () => void;
  emptyText?: string;
}
