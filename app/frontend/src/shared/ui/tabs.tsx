import { useState, type ReactNode } from 'react';
import { Tabs as TabsPrimitive } from 'radix-ui';
import { cn } from '@/lib/utils';

export interface TabItem<T extends string> { key: T; label: ReactNode; count?: number; content: ReactNode }

/**
 * Underline tabs on a full-width rule; the open tab is foreground ink with a 2 px foreground bar.
 * The open tab comes from the caller, usually `useTabParam`, so a link can open a tab directly.
 * Radix unmounts inactive panes, which would throw away a half-edited form; panes mount on first
 * visit and then stay (hidden), so each tab still loads lazily.
 */
export function Tabs<T extends string>({
  tabs,
  value,
  onChange,
  className,
}: {
  tabs: TabItem<T>[];
  value: T;
  onChange: (key: T) => void;
  className?: string;
}) {
  const [visited, setVisited] = useState<Set<string>>(() => new Set([value]));
  if (!visited.has(value)) setVisited((v) => new Set(v).add(value));
  return (
    <TabsPrimitive.Root value={value} onValueChange={(v) => onChange(v as T)} className={cn('flex flex-col gap-4', className)}>
      <TabsPrimitive.List className="flex max-w-full gap-1 overflow-x-auto border-b">
        {tabs.map((t) => (
          <TabsPrimitive.Trigger
            key={t.key}
            value={t.key}
            className={cn(
              '-mb-px inline-flex h-10 shrink-0 items-center gap-2 border-b-2 border-transparent px-3 font-medium whitespace-nowrap text-foreground-secondary outline-none',
              'hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring focus-visible:ring-inset',
              'data-[state=active]:border-foreground data-[state=active]:font-semibold data-[state=active]:text-foreground',
            )}
          >
            {t.label}
            {t.count !== undefined && (
              <span className="rounded-pill border border-border-strong px-1.5 text-caption font-medium text-foreground-secondary tabular-nums">{t.count}</span>
            )}
          </TabsPrimitive.Trigger>
        ))}
      </TabsPrimitive.List>
      {tabs.map((t) => visited.has(t.key) && (
        <TabsPrimitive.Content key={t.key} value={t.key} forceMount className="outline-none data-[state=inactive]:hidden">
          {t.content}
        </TabsPrimitive.Content>
      ))}
    </TabsPrimitive.Root>
  );
}
