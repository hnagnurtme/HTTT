import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { EMPTY_CELL } from '../control';

/**
 * The row's name as a real link: the only way a row navigates (no row click), so it works with the
 * keyboard, middle-click and "open in new tab". A mono id sits under it (mockup `.mono`).
 */
export function IdentityCell({ to, name, code, extra }: { to: string; name: ReactNode; code?: ReactNode; extra?: ReactNode }) {
  return (
    <div className="min-w-0">
      <Link to={to} className="block max-w-60 truncate font-semibold text-foreground outline-none hover:text-primary-ink focus-visible:underline">
        {name}
      </Link>
      {(code || extra) && (
        <div className="flex items-center gap-1 text-caption text-muted-foreground">
          {code && <span className="truncate font-mono">{code}</span>}
          {extra}
        </div>
      )}
    </div>
  );
}

/** A value with an optional grey second line; a missing value shows a dash, never a blank. */
export function TextCell({ value, sub, className }: { value: ReactNode; sub?: ReactNode; className?: string }) {
  if (value === null || value === undefined || value === '') return <span className="text-muted-foreground">{EMPTY_CELL}</span>;
  return (
    <div className={cn('min-w-0', className)}>
      <div className="truncate">{value}</div>
      {sub && <div className="truncate text-caption text-muted-foreground">{sub}</div>}
    </div>
  );
}
