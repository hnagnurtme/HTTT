import { useTranslation } from 'react-i18next';
import { Badge } from '../badge';
import { Skeleton } from '../skeleton';
import { cn } from '@/lib/utils';

const BAR_HEIGHTS = ['h-2/5', 'h-3/5', 'h-1/2', 'h-4/5', 'h-3/5', 'h-full', 'h-2/3'];

/** A placeholder shaped like the plot it stands for, at the plot's height, so nothing jumps. */
export function ChartSkeleton({ kind, height }: { kind: 'line' | 'bar' | 'donut'; height: number }) {
  const { t } = useTranslation();
  return (
    <div role="status" aria-label={t('Đang tải biểu đồ')} className="flex flex-col justify-end gap-2" style={{ height }}>
      {kind === 'donut' ? (
        <div className="flex h-full items-center gap-5">
          <Skeleton className="aspect-square h-full max-h-32 rounded-pill" />
          <div className="flex flex-1 flex-col gap-2.5"><Skeleton className="h-3.5 w-3/4" /><Skeleton className="h-3.5 w-2/3" /><Skeleton className="h-3.5 w-1/2" /></div>
        </div>
      ) : kind === 'bar' ? (
        <div className="flex h-full items-end gap-3 px-2">
          {BAR_HEIGHTS.map((h, n) => <Skeleton key={`bar-${n}`} className={cn('flex-1 rounded-b-none', h)} />)}
        </div>
      ) : (
        <Skeleton className="h-full w-full" />
      )}
    </div>
  );
}

/**
 * Cloudflare's "No data": an outlined pill over a faint, static outline of the plot, at the plot's
 * height, so an empty card keeps its shape and does not read as still loading.
 */
export function ChartEmpty({ kind, height, text }: { kind: 'line' | 'bar' | 'donut'; height: number; text: string }) {
  return (
    <div role="status" className="relative grid place-items-center" style={{ height }}>
      <div aria-hidden className="absolute inset-0 flex flex-col justify-between py-2">
        {kind === 'donut' ? (
          <span className="m-auto aspect-square h-full max-h-32 rounded-pill border-8 border-sunken" />
        ) : (
          ['t', 'm', 'b'].map((k) => <span key={k} className="border-t border-dashed border-border" />)
        )}
      </div>
      <Badge className="relative h-auto min-h-5.5 max-w-full bg-card py-0.5 text-center whitespace-normal">{text}</Badge>
    </div>
  );
}
