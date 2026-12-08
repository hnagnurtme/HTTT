/*
 * Buckets on the time axis (ported from RTS `shared/ui/chart/time-axis.ts`). The history API
 * answers `raw`, `hourly` or `daily`; a daily bucket is labelled with a date, never 00:00, which
 * would invite the reader to think the figure describes midnight.
 */
export type ChartBucket = 'raw' | '1h' | '1d';

export const bucketOf = (resolution: 'raw' | 'hourly' | 'daily' | undefined): ChartBucket =>
  resolution === 'daily' ? '1d' : resolution === 'hourly' ? '1h' : 'raw';

/** Milliseconds one bucket spans. `raw` has no width: a sample is an instant. */
export function bucketSpanMs(bucket: ChartBucket): number {
  if (bucket === '1h') return 3_600_000;
  if (bucket === '1d') return 86_400_000;
  return 0;
}
