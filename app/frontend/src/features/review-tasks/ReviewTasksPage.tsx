import { toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Launch } from '@carbon/icons-react';
import { useDocList } from '@/features/doctype/hooks/useDocType';
import { getDisplayOptionLabel } from '@/features/doctype/lib/labels-vi';
import { ExtendedListPage } from '@/features/shared/ExtendedListPage';
import { DueDateCell } from '@/features/maintenance/DueDateCell';
import { prioritizeColumn } from '@/features/maintenance/prioritize-column';
import { Chip, ChipGroup, TextCell } from '@/shared/ui';
import type { FrappeDocRecord } from '@/types/frappe.types';
import { ALL_LEVELS } from './levels';
import { sourceRecordPath } from './source-route';

const DONE_STATUSES = new Set(['Da_Xong', 'Bo_Qua']);
const NO_ROWS: FrappeDocRecord[] = [];

export function ReviewTasksPage() {
  const [level, setLevel] = useState<string | null>(null);
  const [rows, setRows] = useState<FrappeDocRecord[]>(NO_ROWS);

  // Asset tham chiếu: tra paams_loai để mở đúng trang Hạ tầng hay Thiết bị.
  const assetNames = [...new Set(rows.filter((r) => r.reference_doctype === 'Asset').map((r) => toPrimitiveString(r.reference_name)))];
  const assets = useDocList('Asset', {
    fields: ['name', 'paams_loai'],
    filters: [['name', 'in', assetNames]],
    page: 1,
    pageSize: Math.max(assetNames.length, 1),
    enabled: assetNames.length > 0,
  });
  const loaiByAsset = new Map((assets.data?.rows ?? []).map((a) => [a.name, toPrimitiveString(a.paams_loai)]));

  return (
    <ExtendedListPage
      doctype="PAAMS Review Task"
      title="Việc cần xử lý (Rà soát tự động)"
      description="Danh sách việc rà soát hạn hợp đồng (90/60/30/quá hạn), lịch bảo trì (≤ 15 ngày/trễ hạn) và kiểm kê định kỳ."
      pinnedFields={['task_type', 'level', 'status', 'due_date', 'reference_name', 'assigned_to']}
      locationField="dia_ban"
      baseFilters={level ? [['level', '=', level]] : undefined}
      extraFields={['reference_doctype', 'reference_name', 'due_date', 'status']}
      searchFields={['reference_name']}
      extraFilterActive={level !== null}
      onRowsChange={setRows}
      toolbarFilters={
        <ChipGroup label="Lọc theo mức độ">
          <Chip isActive={level === null} onClick={() => setLevel(null)}>
            Mọi mức độ
          </Chip>
          {ALL_LEVELS.map((l) => (
            <Chip key={l} isActive={level === l} onClick={() => setLevel(level === l ? null : l)}>
              {getDisplayOptionLabel(l)}
            </Chip>
          ))}
        </ChipGroup>
      }
      decorateColumns={(cols) =>
        prioritizeColumn(
          cols.map((c) => {
            if (c.id === 'due_date') {
              return {
                ...c,
                header: 'Ngày đến hạn',
                kind: 'datetime' as const,
                hideable: false,
                cell: (row: FrappeDocRecord) => <DueDateCell value={row.due_date} isDone={DONE_STATUSES.has(toPrimitiveString(row.status))} />,
              };
            }
            if (c.id === 'reference_name') {
              return {
                ...c,
                header: 'Hồ sơ gốc',
                cell: (row: FrappeDocRecord) => {
                  const name = toPrimitiveString(row.reference_name);
                  const to = sourceRecordPath(row.reference_doctype, name, loaiByAsset.get(name));
                  if (!to) return <TextCell value={name} sub={toPrimitiveString(row.reference_doctype)} />;
                  return (
                    <Link to={to} className="inline-flex max-w-60 items-center gap-1 font-medium text-primary-ink hover:underline" title="Mở hồ sơ gốc">
                      <span className="truncate">{name}</span>
                      <Launch size={14} aria-hidden />
                    </Link>
                  );
                },
              };
            }
            return c;
          }),
          'due_date',
        )
      }
    />
  );
}

export default ReviewTasksPage;
