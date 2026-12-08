import type { ReactNode } from 'react';
import { Renew } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { IconButton } from '../icon-button';

/**
 * The strip above a list (RTS `TableToolbar`): search, up to four filters, then at the end the
 * column menu, reload and the table's own action. It sits inside the table's card above the header,
 * so filtering reads as part of the table. Search debouncing stays with the caller (the URL is the
 * one source of truth).
 */
export function TableToolbar({
  search,
  filters,
  columnsControl,
  onReload,
  isReloading = false,
  actions,
}: {
  /** The search input (a `DebouncedInput`), sized here. */
  search?: ReactNode;
  filters?: ReactNode;
  /** Slot for `ColumnVisibilityMenu`. */
  columnsControl?: ReactNode;
  onReload?: () => void;
  isReloading?: boolean;
  actions?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center gap-2 border-b px-4 py-3">
      {search && <div className="min-w-0 flex-1 basis-56 sm:max-w-72">{search}</div>}
      {filters}
      <div className="ml-auto flex shrink-0 items-center gap-2">
        {columnsControl}
        {onReload && (
          <IconButton label="Tải lại" isBordered onClick={onReload} disabled={isReloading}>
            <Renew aria-hidden className={cn(isReloading && 'animate-spin')} />
          </IconButton>
        )}
        {actions}
      </div>
    </div>
  );
}
