import type { ReactNode } from 'react';
import { ChevronLeft, ChevronRight } from '@carbon/icons-react';
import { cn } from '@/lib/utils';
import { IconButton } from './icon-button';
import { PageSizeSelect } from './page-size-select';
import { useTranslation } from 'react-i18next';

const nf = new Intl.NumberFormat('vi-VN');

/**
 * Keyset pagination under a table: a cursor only knows whether a page exists before and after, so
 * there are no page numbers. Drawn like `Pagination` (summary left, bordered icon arrows right) so
 * every list ends the same way.
 */
export function Pager({
  summary,
  hasPrevious,
  hasNext,
  onPrevious,
  onNext,
  page,
  isBusy = false,
  pageSize,
  pageSizes,
  onPageSizeChange,
  className,
}: {
  summary?: ReactNode;
  hasPrevious: boolean;
  hasNext: boolean;
  onPrevious: () => void;
  onNext: () => void;
  page?: number;
  isBusy?: boolean;
  pageSize?: number;
  pageSizes?: number[];
  onPageSizeChange?: (size: number) => void;
  className?: string;
}) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('Phân trang')} className={cn('flex flex-wrap items-center justify-between gap-3 px-4 py-3', className)}>
      <span aria-live="polite" className="text-label text-muted-foreground tabular-nums">{summary}</span>
      <div className="flex flex-wrap items-center gap-3">
        {pageSize !== undefined && onPageSizeChange && <PageSizeSelect pageSize={pageSize} pageSizes={pageSizes} onChange={onPageSizeChange} />}
        <div className="flex items-center gap-1">
        <IconButton size="sm" isBordered label="Trang trước" disabled={!hasPrevious || isBusy} onClick={onPrevious}><ChevronLeft aria-hidden /></IconButton>
        {page !== undefined && (
          <span aria-current="page" className="grid h-7.5 min-w-7.5 place-items-center rounded-inner bg-foreground px-2 text-label font-semibold text-background tabular-nums">
            {nf.format(page)}
          </span>
        )}
        <IconButton size="sm" isBordered label="Trang sau" disabled={!hasNext || isBusy} onClick={onNext}><ChevronRight aria-hidden /></IconButton>
        </div>
      </div>
    </nav>
  );
}
