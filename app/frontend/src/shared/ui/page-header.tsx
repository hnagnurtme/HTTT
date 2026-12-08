import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';

/**
 * Mockup `.phead`. The page name lives in the topbar breadcrumb, so a list page's header is the
 * one-line description with the actions on the right. A detail page passes `title` (22/600) with
 * `meta` (mono id, status badges) under it.
 */
export function PageHeader({
  title,
  description,
  meta,
  actions,
  className,
}: {
  title?: ReactNode;
  description?: ReactNode;
  meta?: ReactNode;
  actions?: ReactNode;
  className?: string;
}) {
  const tr = useTr();
  return (
    <header className={cn('mb-4 flex min-h-10 flex-wrap items-center justify-between gap-x-4 gap-y-3', className)}>
      <div className="min-w-0 flex-1 basis-72">
        {title && <h1 className="m-0 text-title text-balance">{tr(title)}</h1>}
        {meta && <div className={cn('flex flex-wrap items-center gap-2 text-caption', title && 'mt-1.5')}>{meta}</div>}
        {description && <p className={cn('m-0 text-foreground-secondary', (title || meta) && 'mt-1')}>{tr(description)}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}
