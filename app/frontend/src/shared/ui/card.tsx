import type { HTMLAttributes, ReactNode } from 'react';
import { cn } from '@/lib/utils';

/** Mockup `.card`: surface, 1 px border, 12 px radius, no shadow. */
export function Card({ className, children, ...props }: HTMLAttributes<HTMLElement>) {
  return (
    <section className={cn('min-w-0 rounded-surface border bg-card text-card-foreground', className)} {...props}>
      {children}
    </section>
  );
}

/** Mockup `.card-h`: title (with an optional icon) on the left, actions on the right, a rule under it. */
export function CardHeader({
  title,
  icon,
  description,
  actions,
  className,
}: {
  title: ReactNode;
  icon?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <div className={cn('flex items-center justify-between gap-3 border-b px-4 py-3.5', className)}>
      <div className="min-w-0">
        <h3 className="m-0 flex items-center gap-2 text-body font-semibold [&_svg]:size-4 [&_svg]:text-foreground-secondary">
          {icon}
          {title}
        </h3>
        {description && <p className="m-0 mt-0.5 text-caption text-muted-foreground">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </div>
  );
}

export function CardBody({ className, children }: { className?: string; children: ReactNode }) {
  return <div className={cn('p-4', className)}>{children}</div>;
}
