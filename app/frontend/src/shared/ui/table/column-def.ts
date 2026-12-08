import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';

/**
 * What a column holds. The kind sets alignment and figures: numbers and actions end-aligned in
 * tabular figures, booleans centred, everything else from the start (RTS D7).
 */
export type ColumnKind = 'text' | 'identity' | 'code' | 'number' | 'datetime' | 'boolean' | 'status' | 'actions';

export interface TableColumn<T> {
  id: string;
  header: ReactNode;
  cell: (row: T) => ReactNode;
  kind?: ColumnKind;
  /** Fixed width in px; otherwise the column sizes to its content. */
  width?: number;
  /** Hidden below this breakpoint (from `md`; phones stack every column). */
  hideBelow?: 'md' | 'lg' | 'xl';
  /** Pin the leading column while a wide table scrolls. */
  sticky?: boolean;
  /** False keeps it out of the column menu. Identity and actions columns are never hideable. */
  hideable?: boolean;
  className?: string;
}

export function columnAlignClass(kind: ColumnKind | undefined): string {
  if (kind === 'number') return 'text-right tabular-nums';
  if (kind === 'actions') return 'text-right';
  if (kind === 'boolean') return 'text-center';
  // A status is a dot and a short phrase: broken over three lines it stops reading as one value,
  // and the table already scrolls sideways when the columns do not fit.
  if (kind === 'code' || kind === 'datetime' || kind === 'status') return 'whitespace-nowrap';
  return '';
}

/**
 * The actions column stays on screen while a wide table scrolls sideways, from `md` up (mockup v3,
 * RTS `columnStickyClass`). The cell is opaque, and row hover and highlight repaint it, so rows never
 * show through it. Below `md` it scrolls with the row.
 */
export function columnStickyClass(kind: ColumnKind | undefined, part: 'head' | 'cell'): string {
  if (kind !== 'actions') return '';
  return cn(
    'md:sticky md:right-0 md:z-1 md:edge-start',
    part === 'head' ? 'md:bg-card' : 'md:bg-card md:group-hover:bg-muted md:group-data-highlighted:bg-selected',
  );
}
