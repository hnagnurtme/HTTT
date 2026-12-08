import { useState } from 'react';
import type { TableColumn } from './column-def';

const STORAGE_PREFIX = 'table-hidden-columns:';

function read(tableId: string, fallback: readonly string[]): string[] {
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + tableId);
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    return Array.isArray(parsed) && parsed.every((v) => typeof v === 'string') ? parsed : [...fallback];
  } catch {
    return [...fallback];
  }
}

export interface ColumnVisibility<T> {
  /** Pass to `DataTable` in place of the full `columns`. */
  visibleColumns: TableColumn<T>[];
  /** The columns the menu may toggle (`hideable !== false`). */
  hideableColumns: TableColumn<T>[];
  hiddenIds: string[];
  toggle: (columnId: string) => void;
  reset: () => void;
}

/**
 * Which columns a person hid, remembered per table in localStorage (RTS D8): a reading preference,
 * not part of the view a link reproduces. Ids that no longer match a column are dropped on read.
 */
export function useColumnVisibility<T>(tableId: string, columns: TableColumn<T>[], defaultHiddenIds: readonly string[] = []): ColumnVisibility<T> {
  const [stored, setStored] = useState(() => read(tableId, defaultHiddenIds));
  const save = (next: string[]) => {
    setStored(next);
    try { localStorage.setItem(STORAGE_PREFIX + tableId, JSON.stringify(next)); } catch { /* not remembered, still works */ }
  };
  const hideableColumns = columns.filter((c) => c.hideable !== false && c.kind !== 'actions' && c.kind !== 'identity');
  const hideableIds = new Set(hideableColumns.map((c) => c.id));
  const hiddenIds = stored.filter((id) => hideableIds.has(id));
  const hidden = new Set(hiddenIds);
  return {
    visibleColumns: columns.filter((c) => !hidden.has(c.id)),
    hideableColumns,
    hiddenIds,
    toggle: (id) => save(hidden.has(id) ? hiddenIds.filter((h) => h !== id) : [...hiddenIds, id]),
    reset: () => save([...defaultHiddenIds]),
  };
}
