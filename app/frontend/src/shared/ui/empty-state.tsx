import type { ReactNode } from 'react';
import { Box } from '@carbon/icons-react';
import type { IconType } from './icon';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';

/** Mockup `.empty`: a 56 px icon tile, a 16 px title, one line of help and at most one action. */
export function EmptyState({
  icon: Icon = Box,
  title,
  description,
  action,
  isCompact = false,
  className,
}: {
  icon?: IconType;
  title: ReactNode;
  description?: ReactNode;
  action?: ReactNode;
  /** Inside a card or a table: less padding. */
  isCompact?: boolean;
  className?: string;
}) {
  const tr = useTr();
  return (
    <div className={cn('flex flex-col items-center gap-2.5 px-6 text-center text-foreground-secondary', isCompact ? 'py-10' : 'py-14', className)}>
      <span className="grid size-14 place-items-center rounded-overlay bg-sunken text-muted-foreground" aria-hidden>
        <Icon className="size-6" />
      </span>
      <h3 className="m-0 mt-1 text-subheading text-foreground">{tr(title)}</h3>
      {description && <p className="m-0 max-w-prose text-label">{tr(description)}</p>}
      {action && <div className="mt-1 flex flex-wrap items-center justify-center gap-2">{action}</div>}
    </div>
  );
}
