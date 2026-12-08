import { Column } from '@carbon/icons-react';
import {
  DropdownMenu, DropdownMenuCheckboxItem, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { IconButton } from '../icon-button';
import type { ColumnVisibility } from './use-column-visibility';
import { useTr } from '@/i18n/use-tr';

/**
 * A checkbox per hideable column (RTS `ColumnVisibilityMenu`). Selecting does not close the menu,
 * so showing three columns is one trip, not three. Radix handles focus, Escape and positioning.
 */
export function ColumnVisibilityMenu<T>({ hideableColumns, hiddenIds, toggle, reset }: Pick<ColumnVisibility<T>, 'hideableColumns' | 'hiddenIds' | 'toggle' | 'reset'>) {
  const tr = useTr();
  const hidden = new Set(hiddenIds);
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <IconButton label="Chọn cột hiển thị" isBordered><Column aria-hidden /></IconButton>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="min-w-52">
        <DropdownMenuLabel className="text-caption text-muted-foreground">{tr('Cột hiển thị')}</DropdownMenuLabel>
        {hideableColumns.map((c) => (
          <DropdownMenuCheckboxItem key={c.id} checked={!hidden.has(c.id)} onCheckedChange={() => toggle(c.id)} onSelect={(e) => e.preventDefault()}>
            {tr(c.header)}
          </DropdownMenuCheckboxItem>
        ))}
        {hiddenIds.length > 0 && (
          <>
            <DropdownMenuSeparator />
            <DropdownMenuItem onSelect={reset} className="text-muted-foreground">{tr('Hiện tất cả cột')}</DropdownMenuItem>
          </>
        )}
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
