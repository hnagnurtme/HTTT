import type { ReactNode } from 'react';
import { ToggleGroup } from 'radix-ui';
import { cn } from '@/lib/utils';
import { useTr } from '@/i18n/use-tr';

/** Mockup `.seg`: a sunken track with a raised surface on the chosen option (ranges, view modes). */
export function Segmented<T extends string>({
  options,
  value,
  onChange,
  label,
  className,
  disabled,
}: {
  options: { value: T; label: ReactNode }[];
  value: T;
  onChange: (value: T) => void;
  label: string;
  className?: string;
  disabled?: boolean;
}) {
  const tr = useTr();
  return (
    <ToggleGroup.Root
      type="single"
      value={value}
      onValueChange={(v) => { if (v) onChange(v as T); }}
      aria-label={tr(label)}
      disabled={disabled}
      className={cn('inline-flex max-w-full gap-0.5 overflow-x-auto rounded-control bg-sunken p-0.75', className)}
    >
      {options.map((o) => (
        <ToggleGroup.Item
          key={o.value}
          value={o.value}
          className={cn(
            'inline-flex h-7.5 shrink-0 items-center gap-1.5 rounded-inner px-3 text-label font-medium text-foreground-secondary outline-none',
            'hover:text-foreground focus-visible:ring-3 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-60',
            'data-[state=on]:bg-card data-[state=on]:font-semibold data-[state=on]:text-foreground data-[state=on]:shadow-floating',
          )}
        >
          {tr(o.label)}
        </ToggleGroup.Item>
      ))}
    </ToggleGroup.Root>
  );
}
