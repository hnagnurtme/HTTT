import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import { EMPTY_CELL } from './control';

export interface Fact { label: string; value: ReactNode }

/**
 * Mockup `.kvi` strip under a detail title: the facts a reader checks first, as label over value in
 * a bordered card split by hairlines (two per row on phones, up to six from `lg`). A missing value
 * shows a dash.
 */
export function FactStrip({ facts, className }: { facts: Fact[]; className?: string }) {
  return (
    <dl className={cn('mb-4 grid grid-cols-2 gap-px overflow-hidden rounded-surface border bg-border md:grid-cols-3 lg:grid-cols-6', className)}>
      {facts.map((f) => (
        <div key={f.label} className="flex min-w-0 flex-col gap-1 bg-card px-4 py-3">
          <dt className="text-caption text-muted-foreground">{f.label}</dt>
          <dd className="m-0 font-medium wrap-anywhere">{f.value ?? EMPTY_CELL}</dd>
        </div>
      ))}
    </dl>
  );
}
