import { Skeleton } from '@/components/ui/skeleton';
import { cn } from '@/lib/utils';

export { Skeleton };

/** Text lines of a card body while it loads. */
export function SkeletonLines({ lines = 4, className }: { lines?: number; className?: string }) {
  return (
    <div className={cn('flex flex-col gap-3', className)} aria-hidden>
      {Array.from({ length: lines }, (_, n) => <Skeleton key={`line-${n}`} className={cn('h-4', n % 3 === 2 ? 'w-1/2' : 'w-full')} />)}
    </div>
  );
}
