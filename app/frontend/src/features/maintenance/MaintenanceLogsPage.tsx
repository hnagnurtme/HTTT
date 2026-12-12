import { toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
import { DueDateCell } from './DueDateCell';
import { prioritizeColumn } from './prioritize-column';
import { ExtendedListPage } from '@/features/shared/ExtendedListPage';

const DONE_STATUSES = new Set(['Completed', 'Cancelled']);

export function MaintenanceLogsPage() {
  return (
    <ExtendedListPage
      doctype="Asset Maintenance Log"
      title="Đợt bảo trì & Nghiệm thu"
      pinnedFields={['asset_name', 'task_name', 'maintenance_status', 'due_date']}
      extraFields={['due_date', 'maintenance_status']}
      locationField="__none__"
      decorateColumns={(cols) =>
        prioritizeColumn(
          cols.map((c) =>
            c.id === 'due_date'
              ? {
                  ...c,
                  header: 'Ngày đến hạn',
                  kind: 'datetime' as const,
                  hideable: false,
                  cell: (row) => <DueDateCell value={row.due_date} isDone={DONE_STATUSES.has(toPrimitiveString(row.maintenance_status))} />,
                }
              : c,
          ),
          'due_date',
        )
      }
    />
  );
}

export default MaintenanceLogsPage;
