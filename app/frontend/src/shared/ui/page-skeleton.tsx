import { cn } from '@/lib/utils';
import { Skeleton, SkeletonLines } from './skeleton';

import type { PageSkeletonKind } from './page-skeleton-kind';

/** Card shell with text lines, the shape most sections take. */
export function CardSkeleton({ lines = 4, className }: { lines?: number; className?: string }) {
  return (
    <div className={cn('rounded-surface border bg-card p-4', className)} aria-hidden>
      <SkeletonLines lines={lines} />
    </div>
  );
}

function KpiRowSkeleton({ count }: { count: number }) {
  return (
    <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-[repeat(auto-fit,minmax(11.875rem,1fr))]">
      {Array.from({ length: count }, (_, n) => (
        <div key={`kpi-${n}`} className="flex flex-col gap-3 rounded-surface border bg-card p-4">
          <div className="flex justify-between"><Skeleton className="h-4 w-24" /><Skeleton className="size-9.5 rounded-well" /></div>
          <Skeleton className="h-7 w-16" />
          <Skeleton className="h-3 w-28" />
        </div>
      ))}
    </div>
  );
}

function TableSkeleton({ rows = 8 }: { rows?: number }) {
  return (
    <div className="overflow-hidden rounded-surface border bg-card">
      <div className="flex gap-2.5 px-4 py-3"><Skeleton className="h-9 w-64" /><Skeleton className="h-9 w-28" /><Skeleton className="h-9 w-28" /></div>
      <div className="h-9.5 border-y bg-muted" />
      {Array.from({ length: rows }, (_, n) => (
        <div key={`row-${n}`} className="flex items-center gap-6 border-b px-4 py-3.5 last:border-b-0">
          <Skeleton className="h-4 w-1/4" /><Skeleton className="h-4 w-1/6" /><Skeleton className="h-4 w-1/6" />
          <Skeleton className="ml-auto h-7.5 w-20" />
        </div>
      ))}
    </div>
  );
}

/**
 * What a route shows while its chunk loads, shaped like the page it stands for so the frame does not
 * jump: a list is a header row plus a table; a detail page a title, a fact strip, tabs and a card; the
 * dashboard a KPI row and cards.
 */
export function PageSkeleton({ kind = 'list' }: { kind?: PageSkeletonKind }) {
  return (
    <div className="min-w-0" aria-busy aria-label="Đang tải trang">
      {kind === 'list' && (
        <>
          <div className="mb-4 flex min-h-10 items-center justify-between gap-4">
            <Skeleton className="h-4 w-80 max-w-full" />
            <div className="flex gap-2"><Skeleton className="h-9 w-24" /><Skeleton className="h-9 w-36" /></div>
          </div>
          <TableSkeleton />
        </>
      )}
      {kind === 'detail' && (
        <>
          <Skeleton className="h-7 w-72 max-w-full" />
          <div className="mt-2 mb-4 flex gap-2"><Skeleton className="h-5.5 w-40" /><Skeleton className="h-5.5 w-20" /></div>
          <div className="mb-4 grid grid-cols-2 gap-px overflow-hidden rounded-surface border bg-border md:grid-cols-4">
            {Array.from({ length: 4 }, (_, n) => (
              <div key={`fact-${n}`} className="flex flex-col gap-2 bg-card px-4 py-3"><Skeleton className="h-3 w-16" /><Skeleton className="h-4 w-28" /></div>
            ))}
          </div>
          <div className="mb-4 flex gap-4 border-b pb-3">{Array.from({ length: 5 }, (_, n) => <Skeleton key={`tab-${n}`} className="h-4 w-20" />)}</div>
          <KpiRowSkeleton count={4} />
          <CardSkeleton lines={6} />
        </>
      )}
      {kind === 'dashboard' && (
        <>
          <Skeleton className="mb-4 h-4 w-80 max-w-full" />
          <KpiRowSkeleton count={5} />
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3"><CardSkeleton lines={6} /><CardSkeleton lines={6} /><CardSkeleton lines={6} /></div>
        </>
      )}
    </div>
  );
}
