import { useRef, useState, type ReactNode } from 'react';
import { Tabs as TabsPrimitive } from 'radix-ui';
import { useTr } from '@/i18n/use-tr';
import { cn } from '@/lib/utils';
import { useFillMain } from './use-fill-main';

export type VerticalTabTone = 'danger' | 'warning' | 'ok';

export interface VerticalTabItem<T extends string> {
  key: T;
  label: ReactNode;
  /** Short state under the label ("3/4 khớp", "2 mục cần xem"); a plain string is translated. */
  hint?: ReactNode;
  count?: number;
  /** Colours the hint and adds a dot, so a section that needs work stands out in the list. */
  tone?: VerticalTabTone;
  content: ReactNode;
}

const NO_ELEMENT = { current: null };

const DOT: Record<VerticalTabTone, string> = { danger: 'bg-destructive', warning: 'bg-warning', ok: 'bg-success' };
const HINT: Record<VerticalTabTone, string> = { danger: 'text-destructive', warning: 'text-warning', ok: 'text-success' };

/**
 * Sections of one long panel as a list on the left, one section open at a time. Below `md` the list
 * turns into a scrolling row above the content. Like `Tabs`, a pane mounts on first visit and then
 * stays (hidden); `mountAll` mounts every pane up front, for a form whose fields live in several.
 *
 * `fill` makes it a workspace on desktop: it ends at the bottom of the page, so the page header and
 * tabs above stay put, the list and the `footer` (a try/save bar) stay in view, and only the open
 * pane scrolls.
 */
export function VerticalTabs<T extends string>({
  tabs,
  value,
  onChange,
  label,
  mountAll = false,
  fill = false,
  footer,
  className,
}: {
  tabs: VerticalTabItem<T>[];
  value: T;
  onChange: (key: T) => void;
  /** Accessible name of the list. */
  label: string;
  mountAll?: boolean;
  fill?: boolean;
  /** Under the panes, outside their scroll. */
  footer?: ReactNode;
  className?: string;
}) {
  const tr = useTr();
  const root = useRef<HTMLDivElement>(null);
  const fillStyle = useFillMain(fill ? root : NO_ELEMENT);
  const filled = fillStyle !== undefined;
  const [visited, setVisited] = useState<Set<string>>(() => new Set([value]));
  if (!visited.has(value)) setVisited((v) => new Set(v).add(value));
  return (
    <div ref={root} style={fillStyle} className={cn('flex flex-col', className)}>
      <TabsPrimitive.Root
        value={value} onValueChange={(v) => onChange(v as T)} orientation="vertical"
        className={cn('grid gap-4 md:grid-cols-[13rem_minmax(0,1fr)] md:gap-x-6', filled && 'min-h-0 flex-1', filled && footer && 'md:grid-rows-[minmax(0,1fr)_auto] md:gap-y-0')}
      >
        <TabsPrimitive.List
          aria-label={tr(label)}
          className={cn(
            'flex max-w-full gap-1 self-start overflow-x-auto border-b md:flex-col md:border-b-0 md:border-l',
            filled ? 'md:row-span-2 md:max-h-full md:overflow-y-auto' : 'md:sticky md:top-4 md:overflow-visible',
          )}
        >
          {tabs.map((t) => (
            <TabsPrimitive.Trigger
              key={t.key}
              value={t.key}
              className={cn(
                '-mb-px flex shrink-0 flex-col items-start gap-0.5 border-b-2 border-transparent px-3 py-2 text-left font-medium whitespace-nowrap text-foreground-secondary outline-none',
                'md:mb-0 md:-ml-px md:border-b-0 md:border-l-2 md:whitespace-normal',
                'hover:bg-muted hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring focus-visible:ring-inset',
                'data-[state=active]:border-foreground data-[state=active]:font-semibold data-[state=active]:text-foreground md:data-[state=active]:bg-muted',
              )}
            >
              <span className="flex w-full items-center gap-2">
                {t.tone && <span aria-hidden className={cn('size-2 shrink-0 rounded-pill', DOT[t.tone])} />}
                <span className="min-w-0 flex-1">{tr(t.label)}</span>
                {t.count !== undefined && (
                  <span className="rounded-pill border border-border-strong px-1.5 text-caption font-medium text-foreground-secondary tabular-nums">{t.count}</span>
                )}
              </span>
              {t.hint && <span className={cn('text-caption font-normal text-muted-foreground', t.tone && HINT[t.tone])}>{tr(t.hint)}</span>}
            </TabsPrimitive.Trigger>
          ))}
        </TabsPrimitive.List>
        {/* The pane scrolls on its own in a workspace; a little right padding keeps its scrollbar off the cards. */}
        <div className={cn('min-w-0', filled && 'min-h-0 overflow-y-auto overscroll-contain pr-1')}>
          {tabs.map((t) => (mountAll || visited.has(t.key)) && (
            <TabsPrimitive.Content key={t.key} value={t.key} forceMount className="outline-none data-[state=inactive]:hidden">
              {t.content}
            </TabsPrimitive.Content>
          ))}
        </div>
        {/* In the pane's column, so it lines up with the open pane rather than the list. */}
        {footer && <div className="min-w-0 md:col-start-2">{footer}</div>}
      </TabsPrimitive.Root>
    </div>
  );
}
