import { Select } from './field';
import { PAGE_SIZES } from './page-sizes';
import { useTranslation } from 'react-i18next';

/** "Số dòng" with its select; shared by `Pagination` and `Pager` so both footers read the same. */
export function PageSizeSelect({ pageSize, pageSizes = PAGE_SIZES, onChange }: { pageSize: number; pageSizes?: number[]; onChange: (size: number) => void }) {
  const { t } = useTranslation();
  const sizes = [...new Set([...pageSizes, pageSize])].sort((a, b) => a - b);
  return (
    <div className="flex items-center gap-2 text-label whitespace-nowrap text-muted-foreground">
      {t('Số dòng')}
      <Select
        size="sm"
        label="Số dòng mỗi trang"
        value={String(pageSize)}
        onValueChange={(v) => onChange(Number(v))}
        options={sizes.map((s) => ({ value: String(s), label: String(s) }))}
        className="w-20"
      />
    </div>
  );
}
