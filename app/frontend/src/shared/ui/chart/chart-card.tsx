import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { Card, CardHeader } from '../card';

export interface ChartFigure { label: string; value: ReactNode; isMuted?: boolean }

/** Mockup figures above a plot ("Hiện tại", "Đỉnh hôm nay", "Hôm qua cùng giờ"): label over value. */
export function ChartFigures({ items, className }: { items: ChartFigure[]; className?: string }) {
  return (
    <dl className={cn('m-0 flex flex-wrap gap-x-6 gap-y-2', className)}>
      {items.map((f) => (
        <div key={f.label} className="min-w-0">
          <dt className="text-caption text-muted-foreground">{f.label}</dt>
          <dd className={cn('m-0 text-heading font-bold tabular-nums', f.isMuted ? 'text-foreground-secondary' : 'text-foreground')}>{f.value}</dd>
        </div>
      ))}
    </dl>
  );
}

/**
 * The frame of a chart: card header (title, icon, a range control or link in `actions`), the
 * figures, the plot and its legend. Pages compose this instead of hand-rolling the card.
 */
export function ChartCard({
  title,
  icon,
  description,
  actions,
  figures,
  legend,
  children,
  className,
}: {
  title: ReactNode;
  icon?: ReactNode;
  description?: ReactNode;
  actions?: ReactNode;
  figures?: ChartFigure[];
  legend?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <Card className={cn('flex flex-col', className)}>
      <CardHeader title={title} icon={icon} description={description} actions={actions} />
      <div className="flex flex-1 flex-col gap-3 p-4">
        {figures && figures.length > 0 && <ChartFigures items={figures} />}
        {children}
        {legend}
      </div>
    </Card>
  );
}
