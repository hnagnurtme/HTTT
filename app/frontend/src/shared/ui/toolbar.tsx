import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';

/** Mockup `.toolbar`: search and filters over a table, inside its card; wraps on narrow screens. */
export function Toolbar({ children, end, className }: { children: ReactNode; end?: ReactNode; className?: string }) {
  return (
    <div className={cn('flex flex-wrap items-center gap-2.5 px-4 py-3', className)}>
      {children}
      {end && <div className="ml-auto flex flex-wrap items-center gap-2">{end}</div>}
    </div>
  );
}
