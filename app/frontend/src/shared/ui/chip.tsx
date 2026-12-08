import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { FOCUS_RING } from './control';

/** A 32 px pill filter; `isActive` turns it solid (foreground fill), so the choice is plain to see. */
export function Chip({
  isActive = false,
  count,
  icon,
  onClick,
  children,
  className,
}: {
  isActive?: boolean;
  count?: number;
  icon?: ReactNode;
  onClick: () => void;
  children: ReactNode;
  className?: string;
}) {
  return (
    <button
      type="button"
      aria-pressed={isActive}
      onClick={onClick}
      className={cn(
        'inline-flex h-8 shrink-0 items-center gap-1.5 rounded-pill border px-3 text-label font-medium transition-colors [&_svg]:size-3.5',
        isActive ? 'border-foreground bg-foreground font-semibold text-background' : 'border-border-strong bg-card text-foreground hover:bg-sunken',
        FOCUS_RING,
        className,
      )}
    >
      {icon}
      {children}
      {count !== undefined && <span className={cn('text-caption tabular-nums', isActive ? 'opacity-80' : 'text-muted-foreground')}>{count}</span>}
    </button>
  );
}

/** A labelled row of chips; wraps on narrow screens. */
export function ChipGroup({ label, children, className }: { label: string; children: ReactNode; className?: string }) {
  return (
    <div role="group" aria-label={label} className={cn('flex flex-wrap items-center gap-2', className)}>
      {children}
    </div>
  );
}
