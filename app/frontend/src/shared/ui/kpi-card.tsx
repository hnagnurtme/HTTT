import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { cn } from '@/lib/utils';
import { Skeleton } from '@/components/ui/skeleton';
import { FOCUS_RING } from './control';
import { useTr } from '@/i18n/use-tr';

export type KpiTone = 'neutral' | 'ok' | 'warn' | 'crit' | 'info' | 'maint';

/** The icon sits bare in muted ink (Cloudflare cards carry no tinted tiles); the tone shows in the hint. */
const HINT: Record<KpiTone, string> = {
  neutral: 'text-muted-foreground',
  ok: 'text-success',
  warn: 'text-warning',
  crit: 'text-danger',
  info: 'text-info',
  maint: 'text-maint',
};

/**
 * An analytics card (Cloudflare): label on top, the figure at 28/700, one hint line under it. No
 * tinted tile: `isAlert` (the one count that needs action now, "Mất kết nối") draws the border and
 * the figure in danger.
 */
export function KpiCard({
  label,
  value,
  hint,
  icon,
  hintTone,
  isAlert = false,
  isLoading = false,
  to,
  className,
}: {
  label: ReactNode;
  value: ReactNode;
  hint?: ReactNode;
  icon?: ReactNode;
  /** Kept for call sites: the icon no longer sits on a tinted tile, so tone draws nothing. */
  tone?: KpiTone;
  /** Colour of the hint line; defaults to grey. */
  hintTone?: KpiTone;
  isAlert?: boolean;
  isLoading?: boolean;
  to?: string;
  className?: string;
}) {
  const tr = useTr();
  const body = (
    <>
      <div className="flex items-start justify-between gap-2">
        <span className="text-label text-foreground-secondary">{tr(label)}</span>
        {icon && <span className="shrink-0 text-muted-foreground [&_svg]:size-4" aria-hidden>{icon}</span>}
      </div>
      {isLoading ? <Skeleton className="h-8 w-20" /> : <div className={cn('text-metric tabular-nums', isAlert && 'text-danger')}>{value}</div>}
      {hint && <div className={cn('text-caption', HINT[hintTone ?? 'neutral'])}>{tr(hint)}</div>}
    </>
  );
  const classes = cn(
    'flex min-w-0 flex-col gap-1 rounded-surface border p-4 text-left text-card-foreground',
    isAlert ? 'border-danger-solid bg-card' : 'bg-card',
    to && cn('transition-colors hover:border-primary-border', FOCUS_RING),
    className,
  );
  return to ? <Link to={to} className={classes}>{body}</Link> : <div className={classes}>{body}</div>;
}

/** Mockup `.kgrid`: tiles in a row that wraps at 190 px. */
export function KpiGrid({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn('mb-4 grid grid-cols-2 gap-3 lg:grid-cols-[repeat(auto-fit,minmax(11.875rem,1fr))]', className)}>{children}</div>;
}
