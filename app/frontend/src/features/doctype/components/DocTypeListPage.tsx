import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Add, Edit, Search, TrashCan, View } from '@carbon/icons-react';
import { ALL_LOCATIONS } from '@/api/frappe-client';
import { extractFrappeError, type FrappeFilter } from '@/api/doctype.api';
import { useAuth } from '@/hooks/useAuth';
import { useDocList, useDocMutations, useDocTypeMeta, useDocTypePermissions } from '@/features/doctype/hooks/useDocType';
import { getDisplayFieldLabel } from '@/features/doctype/lib/labels-vi';
import {
  formatDocFieldValue,
  getStatusBadge,
  getVisibleListFields,
  hasStatusBadge,
  hasWorkflowStateField,
  isLeaseOverdue,
  toPrimitiveString,
} from '@/features/doctype/lib/schema-helpers';
import { notify } from '@/lib/notify';
import {
  Alert,
  Badge,
  Button,
  DataTable,
  DEFAULT_PAGE_SIZE,
  EmptyState,
  Input,
  PageHeader,
  PageSkeleton,
  Pagination,
  RowActions,
  type RowAction,
  TableToolbar,
  tableStateOf,
  TextCell,
  type TableColumn,
} from '@/shared/ui';
import type { FrappeDocRecord } from '@/types/frappe.types';
import { isImmutableLogDoctype } from '@/features/doctype/lib/schema-helpers';
import { DocTypeFormModal } from './DocTypeFormModal';

export function DocTypeListPage({
  doctype,
  title,
  description,
  pinnedFields,
  baseFilters,
  createDefaults,
  locationField = 'location',
}: {
  doctype: string;
  title?: string;
  description?: string;
  pinnedFields?: string[];
  baseFilters?: FrappeFilter[];
  createDefaults?: Record<string, unknown>;
  locationField?: string;
}) {
  const { locationId } = useAuth();
  const immutableLog = isImmutableLogDoctype(doctype);
  const perms = useDocTypePermissions(doctype);
  const showCreate = !immutableLog && perms.canCreate;
  // ?search= comes from asset QR codes (D2.2.5): prefill so the scanned record shows directly.
  const [searchParams] = useSearchParams();
  const [searchText, setSearchText] = useState(() => searchParams.get('search') ?? '');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(DEFAULT_PAGE_SIZE);
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedDocName, setSelectedDocName] = useState<string | null>(null);

  const metaQuery = useDocTypeMeta(doctype);
  const meta = metaQuery.data;

  const listFields = meta ? getVisibleListFields(meta, { pinnedFields, maxColumns: 6 }) : [];

  const queryFieldNames = (() => {
    const names = new Set(['name', 'modified']);
    if (meta?.is_submittable === 1) names.add('docstatus');
    if (meta?.title_field) names.add(meta.title_field);
    if (meta?.fields.some((f) => f.fieldname === 'status')) names.add('status');
    // P3-1: cột Trạng thái ưu tiên workflow_state nên truy vấn phải xin trường này.
    if (hasWorkflowStateField(meta)) names.add('workflow_state');
    // P2-4: cờ "Quá hạn" của hợp đồng thuê tính phía client từ ngày hết hạn.
    if (doctype === 'PAAMS Land Lease') names.add('ngay_het_han');
    for (const f of listFields) names.add(f.fieldname);
    return [...names];
  })();

  const hasLocationField = Boolean(meta?.fields.some((f) => f.fieldname === locationField));

  const filters: FrappeFilter[] = [...(baseFilters ?? [])];
  if (hasLocationField && locationId && locationId !== ALL_LOCATIONS) {
    filters.push([locationField, '=', locationId]);
  }

  const orFilters: FrappeFilter[] | undefined = (() => {
    const q = searchText.trim();
    if (!q) return undefined;
    const out: FrappeFilter[] = [['name', 'like', `%${q}%`]];
    if (meta?.title_field && meta.title_field !== 'name') {
      out.push([meta.title_field, 'like', `%${q}%`]);
    }
    return out;
  })();

  const listQuery = useDocList(doctype, {
    fields: queryFieldNames,
    filters,
    orFilters,
    page,
    pageSize,
    enabled: Boolean(meta),
  });

  const { deleteMutation } = useDocMutations(doctype);

  const rows = listQuery.data?.rows ?? [];
  const total = listQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const hasFilters = Boolean(searchText.trim());

  const customFieldCount = meta?.fields.filter((f) => f.is_custom_field === 1).length ?? 0;

  const columns: TableColumn<FrappeDocRecord>[] = (() => {
    if (!meta) return [];
    const titleField = meta.title_field && meta.title_field !== 'name' ? meta.title_field : undefined;

    const cols: TableColumn<FrappeDocRecord>[] = [
      {
        id: 'identity',
        header: (() => {
          const tf = titleField ? meta.fields.find((f) => f.fieldname === titleField) : undefined;
          return tf ? getDisplayFieldLabel(tf) : 'Mã hồ sơ';
        })(),
        kind: 'identity',
        sticky: true,
        cell: (row) => {
          const primary = titleField && row[titleField] ? toPrimitiveString(row[titleField]) : row.name;
          return (
            <div className="min-w-0">
              <div className="max-w-60 truncate font-semibold text-foreground">{primary}</div>
              {titleField && <div className="truncate font-mono text-caption text-muted-foreground">{row.name}</div>}
            </div>
          );
        },
      },
    ];

    for (const f of listFields) {
      if (f.fieldname === titleField || f.fieldname === 'status' || f.fieldname === 'workflow_state') continue;
      cols.push({
        id: f.fieldname,
        header: getDisplayFieldLabel(f),
        kind: f.fieldtype === 'Int' || f.fieldtype === 'Float' || f.fieldtype === 'Currency' ? 'number' : 'text',
        hideable: true,
        cell: (row) => <TextCell value={formatDocFieldValue(row[f.fieldname], f)} />,
      });
    }

    if (hasStatusBadge(meta)) {
      cols.push({
        id: '_status',
        header: 'Trạng thái',
        cell: (row) => {
          const info = getStatusBadge(row.docstatus, row.status, {
            workflowState: row.workflow_state,
            isSubmittable: meta.is_submittable === 1,
          });
          const overdue = isLeaseOverdue(doctype, { workflow_state: row.workflow_state, ngay_het_han: row.ngay_het_han });
          return (
            <span className="inline-flex flex-wrap items-center gap-1">
              <Badge tone={info.tone}>{info.label}</Badge>
              {overdue && (
                <Badge tone="crit" variant="solid">
                  Quá hạn
                </Badge>
              )}
            </span>
          );
        },
      });
    }

    cols.push({
      id: '_actions',
      header: 'Thao tác',
      kind: 'actions',
      cell: (row) => {
        const viewOnly = row.docstatus === 1 || immutableLog || !perms.canWrite;
        return (
        <RowActions
          actions={([
            {
              label: viewOnly ? 'Xem chi tiết' : 'Sửa',
              icon: viewOnly ? View : Edit,
              onClick: () => {
                setSelectedDocName(row.name);
                setModalOpen(true);
              },
            },
            {
              label: 'Xoá',
              icon: TrashCan,
              tone: 'danger',
              disabled: row.docstatus === 1,
              tooltip: row.docstatus === 1 ? 'Chứng từ đã Submit không thể xóa trực tiếp' : 'Xoá hồ sơ',
              confirm: {
                title: `Xoá ${row.name}?`,
                description: 'Hành động này sẽ xóa bản ghi khỏi cơ sở dữ liệu Frappe.',
                confirmLabel: 'Xoá',
              },
              onClick: async () => {
                try {
                  await deleteMutation.mutateAsync(row.name);
                  notify.success(`Đã xoá ${row.name}`);
                } catch (err) {
                  notify.error(extractFrappeError(err));
                }
              },
            },
          ] as RowAction[]).filter((a) => !((immutableLog || !perms.canDelete) && a.label === 'Xoá'))}
        />
        );
      },
    });

    return cols;
  })();

  if (metaQuery.isLoading) {
    return <PageSkeleton kind="list" />;
  }

  if (metaQuery.isError || !meta) {
    return (
      <Alert tone="danger" title={`Không tải được schema DocType "${doctype}"`}>
        {extractFrappeError(metaQuery.error)}
      </Alert>
    );
  }

  const state = tableStateOf({
    isPending: listQuery.isPending,
    isFetching: listQuery.isFetching,
    isError: listQuery.isError,
    hasData: listQuery.data !== undefined,
    rowCount: rows.length,
    hasFilters,
  });

  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(total, page * pageSize);

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        description={description ?? `DocType: ${doctype} · Tự động đồng bộ ${meta.fields.length} trường (${customFieldCount} Custom Field)`}
        actions={
          <div className="flex items-center gap-2">
            <Badge variant="label" tone="info">
              DocType: {doctype}
            </Badge>
            {showCreate && (
              <Button
                variant="primary"
                onClick={() => {
                  setSelectedDocName(null);
                  setModalOpen(true);
                }}
              >
                <Add aria-hidden /> Tạo mới
              </Button>
            )}
          </div>
        }
      />

      <DataTable
        label={title ?? doctype}
        tableId={`paams-${doctype.toLowerCase().replace(/\s+/g, '-')}`}
        columns={columns}
        rows={rows}
        getRowId={(r) => r.name}
        state={state}
        errorMessage={listQuery.isError ? extractFrappeError(listQuery.error) : undefined}
        onRetry={() => void listQuery.refetch()}
        emptyState={
          <EmptyState
            isCompact
            title={`Chưa có ${title ?? doctype}`}
            description={
              immutableLog
                ? 'Nhật ký này do hệ thống tự ghi, không nhập tay.'
                : showCreate
                  ? 'Nhấn Tạo mới để nhập bản ghi đầu tiên trực tiếp vào Frappe.'
                  : 'Chưa có bản ghi nào trong phạm vi của bạn.'
            }
            action={
              !showCreate ? undefined : (
              <Button
                variant="primary"
                onClick={() => {
                  setSelectedDocName(null);
                  setModalOpen(true);
                }}
              >
                <Add aria-hidden /> Tạo mới
              </Button>
              )
            }
          />
        }
        toolbar={(columnsControl) => (
          <TableToolbar
            search={
              <Input
                icon={<Search aria-hidden />}
                placeholder={`Tìm theo mã / tên ${doctype}...`}
                value={searchText}
                onChange={(e) => {
                  setSearchText(e.target.value);
                  setPage(1);
                }}
              />
            }
            columnsControl={columnsControl}
            onReload={() => void listQuery.refetch()}
            isReloading={listQuery.isFetching}
          />
        )}
        footer={
          total > 0 ? (
            <Pagination
              page={page}
              totalPages={totalPages}
              summary={`${from}–${to} trong ${total} mục`}
              onPageChange={setPage}
              pageSize={pageSize}
              onPageSizeChange={(next) => {
                setPageSize(next);
                setPage(1);
              }}
            />
          ) : undefined
        }
      />

      <DocTypeFormModal
        open={modalOpen}
        onOpenChange={setModalOpen}
        meta={meta}
        docName={selectedDocName}
        defaultValues={createDefaults}
      />
    </div>
  );
}
