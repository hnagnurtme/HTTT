import { Fragment, useState, type CSSProperties, type ReactNode } from 'react';
import { ChevronDown, Search, Warning } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { Alert } from '../alert';
import { Button } from '../button';
import { IconButton } from '../icon-button';
import { EmptyState } from '../empty-state';
import { Skeleton } from '../skeleton';
import { columnAlignClass, columnStickyClass, type TableColumn } from './column-def';
import { ColumnVisibilityMenu } from './column-visibility-menu';
import { TableToolbar } from './table-toolbar';
import type { TableState } from './table-state';
import { useColumnVisibility } from './use-column-visibility';
import { useTr } from '@/i18n/use-tr';
import i18n from '@/i18n';

const SKELETON_ROWS = 6;

/**
 * Mockup `table.t` inside its card: an 11 px uppercase header on a `surface-2` band (the mockup wins
 * over the taste rule here, see the wave plan), 12/10 px cells with 16 px outer padding, hover
 * `surface-2`, the highlighted row in the selection grey, the actions column last and sticky.
 *
 * Rows do not navigate on click: the identity cell is a link (RTS D8). The table shows its own six
 * states (`table-state.ts`) so the toolbar above and the pager below never jump.
 */
export function DataTable<T>({
  label,
  columns,
  rows,
  getRowId,
  state,
  onRetry,
  errorMessage,
  emptyState,
  noResultsState,
  toolbar,
  footer,
  minWidth = 900,
  highlightedRowId,
  className,
  tableId,
  onReload,
  renderExpanded,
  canExpand,
  maxHeight,
  skeletonRows = SKELETON_ROWS,
}: {
  /** Accessible name of the table. */
  label: string;
  columns: TableColumn<T>[];
  rows: T[];
  getRowId: (row: T) => string;
  state: TableState;
  onRetry?: () => void;
  /** A failed refetch keeps the current result and surfaces this as a warning. */
  errorMessage?: string;
  /** Nothing exists yet: say what goes here and how to add one. */
  emptyState?: ReactNode;
  /** Nothing matches: offer to clear the filters. */
  noResultsState?: ReactNode;
  /** `TableToolbar`/`FilterBar`; a function receives the column menu to place in it. */
  toolbar?: ReactNode | ((columnsControl: ReactNode) => ReactNode);
  /** Usually a Pagination or Pager. */
  footer?: ReactNode;
  /** From `md` up, below this width the table scrolls sideways inside its card (mockup `.tw`). */
  minWidth?: number;
  highlightedRowId?: string;
  className?: string;
  /** Turns on the column menu; hidden columns are kept per id in localStorage (RTS D8). */
  tableId?: string;
  /** Reload button in the default toolbar (the one shown when `toolbar` is not given). */
  onReload?: () => void;
  /** A detail row under a row, opened by a chevron in a leading column. */
  renderExpanded?: (row: T) => ReactNode;
  canExpand?: (row: T) => boolean;
  /** Scroll the body inside this height with the header pinned. */
  maxHeight?: number;
  skeletonRows?: number;
}) {
  const tr = useTr();
  const visibility = useColumnVisibility(tableId ?? '', columns);
  const visible = tableId ? visibility.visibleColumns : columns;
  const columnsControl = tableId && visibility.hideableColumns.length > 1 ? <ColumnVisibilityMenu {...visibility} /> : null;
  const toolbarNode = typeof toolbar === 'function'
    ? toolbar(columnsControl)
    : toolbar ?? ((columnsControl || onReload) && <TableToolbar columnsControl={columnsControl} onReload={onReload} isReloading={state === 'reloading'} />);
  const [expanded, setExpanded] = useState<ReadonlySet<string>>(() => new Set());
  const toggle = (id: string) => setExpanded((prev) => {
    const next = new Set(prev);
    if (next.has(id)) next.delete(id); else next.add(id);
    return next;
  });
  const isExpandable = Boolean(renderExpanded);
  const colCount = visible.length + (isExpandable ? 1 : 0);
  const message = messageFor(state, { onRetry, errorMessage, emptyState, noResultsState });

  return (
    <div className={cn('relative min-w-0 overflow-hidden rounded-surface border bg-card', className)}>
      {toolbarNode}
      {errorMessage && state !== 'error' && (
        <Alert
          tone="warning" className="m-3" title={tr('Chưa cập nhật được dữ liệu')}
          action={onRetry && <Button onClick={onRetry}>{tr('Thử lại')}</Button>}
        >
          {errorMessage}
        </Alert>
      )}
      {state === 'reloading' && (
        <div className="absolute inset-x-0 top-0 z-2 h-0.5 overflow-hidden bg-sunken" role="progressbar" aria-label={tr('Đang tải lại')}>
          <div className="h-full w-1/3 animate-pulse bg-primary" />
        </div>
      )}
      <div className="overflow-x-auto" style={maxHeight ? { maxHeight, overflowY: 'auto' } : undefined}>
        <table
          aria-label={label && tr(label)}
          aria-busy={state === 'loading' || state === 'reloading'}
          // Phones: one row becomes a label/value stack (RTS D7, `table[data-stacked]` in index.css).
          data-stacked
          className="w-full border-collapse md:min-w-(--table-min)"
          style={{ '--table-min': `${minWidth}px` } as CSSProperties}
        >
          <thead className={cn(maxHeight && 'sticky top-0 z-2 bg-card')}>
            <tr>
              {isExpandable && <th scope="col" className="w-12 border-b pl-2 md:sticky md:left-0 md:z-2 md:bg-card"><span className="sr-only">{tr('Mở rộng')}</span></th>}
              {visible.map((c) => (
                <th
                  key={c.id}
                  scope="col"
                  // `width` alone is a hint the auto table layout shrinks below; the floor keeps dates on one line.
                  style={c.width ? { width: c.width, minWidth: c.width } : undefined}
                  className={cn(
                    'border-b px-2.5 py-2.75 text-left text-overline whitespace-nowrap text-foreground-secondary uppercase first:pl-4 last:pr-4',
                    columnAlignClass(c.kind),
                    columnStickyClass(c.kind, 'head'),
                    leadingStickyClass(c.sticky, isExpandable, true),
                    hideClass(c.hideBelow),
                    c.className,
                  )}
                >
                  {tr(c.header)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {state === 'loading'
              ? Array.from({ length: skeletonRows }, (_, n) => (
                  <tr key={`skeleton-${n}`} aria-hidden>
                    {isExpandable && <td className="border-b" />}
                    {visible.map((c) => (
                      <td key={c.id} className={cn('border-b px-2.5 py-3 first:pl-4 last:pr-4', hideClass(c.hideBelow))}>
                        <Skeleton className={cn('h-4', c.kind === 'actions' ? 'ml-auto w-20' : 'w-3/4')} />
                      </td>
                    ))}
                  </tr>
                ))
              : message
                ? (
                    <tr>
                      <td colSpan={colCount} className="border-b">{message}</td>
                    </tr>
                  )
                : rows.map((row) => {
                    const id = getRowId(row);
                    const isHighlighted = id === highlightedRowId;
                    const isOpen = expanded.has(id);
                    const mayExpand = isExpandable && (canExpand ? canExpand(row) : true);
                    return (
                      <Fragment key={id}>
                      <tr
                        data-row-id={id}
                        data-highlighted={isHighlighted || undefined}
                        className={cn('group border-b transition-colors hover:bg-muted md:border-b-0', isHighlighted && 'bg-selected hover:bg-selected')}
                      >
                        {isExpandable && (
                          <td className="w-12 px-2 align-middle md:sticky md:left-0 md:z-1 md:border-b md:bg-card md:group-hover:bg-muted md:group-data-highlighted:bg-selected">
                            {mayExpand && (
                              <IconButton label={isOpen ? tr('Thu gọn') : tr('Mở rộng')} aria-expanded={isOpen} onClick={() => toggle(id)}>
                                <ChevronDown className={cn('transition-transform', isOpen && 'rotate-180')} />
                              </IconButton>
                            )}
                          </td>
                        )}
                        {visible.map((c) => (
                          <td
                            key={c.id}
                            data-label={typeof c.header === 'string' && c.kind !== 'identity' ? tr(c.header) : undefined}
                            className={cn(
                              'px-4 py-1.5 align-middle md:border-b md:px-2.5 md:py-3 md:first:pl-4 md:last:pr-4',
                              columnAlignClass(c.kind),
                              columnStickyClass(c.kind, 'cell'),
                              leadingStickyClass(c.sticky, isExpandable, false),
                              hideClass(c.hideBelow),
                              c.className,
                            )}
                          >
                            {c.cell(row)}
                          </td>
                        ))}
                      </tr>
                      {isOpen && renderExpanded && (
                        <tr className="bg-muted">
                          <td colSpan={colCount} className="border-b px-4 py-4">{renderExpanded(row)}</td>
                        </tr>
                      )}
                      </Fragment>
                    );
                  })}
          </tbody>
        </table>
      </div>
      {footer}
    </div>
  );
}

/** A low-priority column waits for room (RTS `columnPriorityClass`); phones stack every column back in. */
function hideClass(hideBelow: TableColumn<unknown>['hideBelow']): string {
  if (hideBelow === 'md') return 'hidden md:table-cell';
  if (hideBelow === 'lg') return 'hidden lg:table-cell';
  if (hideBelow === 'xl') return 'hidden xl:table-cell';
  return '';
}

function leadingStickyClass(sticky: boolean | undefined, expandable: boolean, header: boolean) {
  if (!sticky) return undefined;
  return cn(
    'md:sticky',
    expandable ? 'md:left-12' : 'md:left-0',
    header ? 'md:z-2 md:bg-card' : 'md:z-1 md:bg-card md:group-hover:bg-muted md:group-data-highlighted:bg-selected',
  );
}

function messageFor(
  state: TableState,
  { onRetry, errorMessage, emptyState, noResultsState }: { onRetry?: () => void; errorMessage?: string; emptyState?: ReactNode; noResultsState?: ReactNode },
): ReactNode {
  if (state === 'error') {
    return (
      <div role="alert">
        <EmptyState
          isCompact
          icon={Warning}
          title={i18n.t('Không tải được dữ liệu')}
          description={errorMessage ?? i18n.t('Kiểm tra kết nối rồi thử lại.')}
          action={onRetry && <Button onClick={onRetry}>{i18n.t('Thử lại')}</Button>}
        />
      </div>
    );
  }
  if (state === 'no-results') {
    return noResultsState ?? <EmptyState isCompact icon={Search} title="Không có kết quả" description="Thử đổi hoặc xoá bộ lọc." />;
  }
  if (state === 'empty') return emptyState ?? <EmptyState isCompact title="Chưa có dữ liệu" />;
  return null;
}
