import { Alert } from '../alert';
import { Button } from '../button';
import { ChartEmpty, ChartSkeleton } from './chart-state';
import type { ChartStateProps } from './chart-types';

const EMPTY_TEXT = 'Chưa có dữ liệu trong khoảng này';

/**
 * What a chart shows instead of a plot: the skeleton, the error with a retry, or the outlined
 * "no data" pill over a faint plot outline.
 * Returns null when there is something to draw.
 */
export function chartFallback({ kind, height, hasData, isLoading, error, onRetry, emptyText = EMPTY_TEXT }: ChartStateProps & { kind: 'line' | 'bar' | 'donut'; height: number; hasData: boolean }) {
  if (isLoading) return <ChartSkeleton kind={kind} height={height} />;
  if (error) {
    return (
      <Alert tone="danger" title="Không tải được biểu đồ" action={onRetry && <Button size="sm" variant="secondary" onClick={onRetry}>Thử lại</Button>} />
    );
  }
  if (!hasData) return <ChartEmpty kind={kind} height={height} text={emptyText} />;
  return null;
}
