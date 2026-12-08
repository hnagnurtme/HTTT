import { Close } from '@carbon/icons-react';
import { Button } from '../button';
import { useTranslation } from 'react-i18next';

export interface ActiveFilter {
  key: string;
  /** Already includes the value, e.g. "Giao thức: LoRaWAN". */
  label: string;
  onRemove: () => void;
}

/**
 * Which filters are on, one click to turn each off (RTS `FilterChips`). Without it a narrowed list
 * looks like a short one. Renders nothing when no filter is active.
 */
export function FilterChips({ filters, onClearAll }: { filters: readonly ActiveFilter[]; onClearAll: () => void }) {
  const { t } = useTranslation();
  if (filters.length === 0) return null;
  return (
    <div className="flex flex-wrap items-center gap-2 border-b px-4 py-2">
      {filters.map((f) => (
        <span key={f.key} className="inline-flex h-6 items-center gap-1 rounded-inner border bg-muted pr-1 pl-2.5 text-caption text-foreground-secondary">
          {f.label}
          <button
            type="button"
            aria-label={t('Bỏ lọc {{filter}}', { filter: f.label })}
            onClick={f.onRemove}
            className="rounded-inner p-0.5 outline-none transition-colors hover:bg-sunken hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring"
          >
            <Close aria-hidden className="size-3" />
          </button>
        </span>
      ))}
      <Button variant="ghost" onClick={onClearAll}>{t('Xoá bộ lọc')}</Button>
    </div>
  );
}
