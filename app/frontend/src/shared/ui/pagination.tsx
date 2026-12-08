import { ChevronLeft, ChevronRight } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { FOCUS_RING } from './control';
import { IconButton } from './icon-button';
import { pageNumbers } from './pagination-pages';
import { PageSizeSelect } from './page-size-select';
import { useTranslation } from 'react-i18next';

/**
 * Offset pagination under a table (RTS `Pagination`): the summary, rows per page, then previous,
 * numbered pages and next. Numbers, not only previous/next: on a 40-page list the reader who knows
 * the row is near the end needs a way to say so. Keyset lists use `Pager`.
 */
export function Pagination({
  page,
  totalPages,
  summary,
  onPageChange,
  pageSize,
  onPageSizeChange,
  pageSizes,
  className,
}: {
  page: number;
  totalPages: number;
  summary: string;
  onPageChange: (page: number) => void;
  pageSize?: number;
  onPageSizeChange?: (size: number) => void;
  pageSizes?: number[];
  className?: string;
}) {
  const { t } = useTranslation();
  const last = Math.max(totalPages, 1);
  return (
    <nav aria-label={t('Phân trang')} className={cn('flex flex-wrap items-center justify-between gap-3 px-4 py-3', className)}>
      <span aria-live="polite" className="text-label text-muted-foreground tabular-nums">{summary}</span>
      <div className="flex flex-wrap items-center gap-3">
        {pageSize !== undefined && onPageSizeChange && <PageSizeSelect pageSize={pageSize} pageSizes={pageSizes} onChange={onPageSizeChange} />}
        <div className="flex items-center gap-1">
          <IconButton size="sm" isBordered label="Trang trước" disabled={page <= 1} onClick={() => onPageChange(page - 1)}><ChevronLeft aria-hidden /></IconButton>
          {pageNumbers(page, last).map((entry, n) =>
            entry === 'gap' ? (
              <span key={`gap-${n}`} aria-hidden className="px-1 text-muted-foreground">…</span>
            ) : (
              <button
                key={entry}
                type="button"
                aria-label={t('Trang {{page}}', { page: entry })}
                aria-current={entry === page ? 'page' : undefined}
                onClick={() => onPageChange(entry)}
                className={cn(
                  'grid size-7.5 place-items-center rounded-inner border border-transparent text-label tabular-nums transition-colors',
                  entry === page ? 'bg-foreground font-semibold text-background' : 'text-muted-foreground hover:bg-muted hover:text-foreground',
                  FOCUS_RING,
                )}
              >
                {entry}
              </button>
            ),
          )}
          <IconButton size="sm" isBordered label="Trang sau" disabled={page >= last} onClick={() => onPageChange(page + 1)}><ChevronRight aria-hidden /></IconButton>
        </div>
      </div>
    </nav>
  );
}
