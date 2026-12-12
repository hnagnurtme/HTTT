import { useEffect, useState, type ReactNode } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Add, Edit, Search, TrashCan, View } from '@carbon/icons-react';
import { ALL_LOCATIONS } from '@/api/frappe-client';
import { extractFrappeError, type FrappeFilter } from '@/api/doctype.api';
import { useAuth } from '@/hooks/useAuth';
import { DocTypeFormModal } from '@/features/doctype/components/DocTypeFormModal';
import { useDocList, useDocMutations, useDocTypeMeta } from '@/features/doctype/hooks/useDocType';
import { getDisplayFieldLabel } from '@/features/doctype/lib/labels-vi';
import { formatDocFieldValue, getStatusBadge, getVisibleListFields, toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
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
  TableToolbar,
  tableStateOf,
  TextCell,
  type RowAction,
  type TableColumn,
} from '@/shared/ui';
import type { FrappeDocRecord } from '@/types/frappe.types';

/**
 * Trang danh sách DocType có thêm điểm mở rộng cho từng màn hình (cột ưu tiên, bộ lọc, hành động dòng).
 * Hành vi nền (tìm, ?search=, lọc địa bàn, phân trang, Tạo/Sửa/Xóa) giống DocTypeListPage; file này nằm
 * ngoài features/doctype nên không đụng tới thành phần dùng chung.
 */
export function ExtendedListPage({
  doctype,
  title,
  description,
  pinnedFields,
  baseFilters,
  createDefaults,
  locationField = 'location',
  extraFields,
  searchFields,
  toolbarFilters,
  extraFilterActive,
  decorateColumns,
  extraRowActions,
  onRowsChange,
}: {
  doctype: string;
  title: string;
  description?: string;
  pinnedFields?: string[];
  baseFilters?: FrappeFilter[];
  createDefaults?: Record<string, unknown>;
  locationField?: string;
  /** Trường lấy thêm từ server dù không thành cột. */
  extraFields?: string[];
  /** Trường khớp thêm khi tìm (ngoài name và title_field). */
  searchFields?: string[];
  toolbarFilters?: ReactNode;
  /** Có bộ lọc thanh công cụ đang bật (để trạng thái rỗng nói "không khớp bộ lọc"). */
  extraFilterActive?: boolean;
  decorateColumns?: (columns: TableColumn<FrappeDocRecord>[], rows: FrappeDocRecord[]) => TableColumn<FrappeDocRecord>[];
  extraRowActions?: (row: FrappeDocRecord) => RowAction[];
  onRowsChange?: (rows: FrappeDocRecord[]) => void;
}) {
  const { locationId } = useAuth();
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
    const names = new Set(['name', 'modified', ...(extraFields ?? [])]);
    if (meta?.is_submittable === 1) names.add('docstatus');
    if (meta?.title_field) names.add(meta.title_field);
    if (meta?.fields.some((f) => f.fieldname === 'status')) names.add('status');
    for (const f of listFields) names.add(f.fieldname);
    return [...names];
  })();

  const hasLocationField = Boolean(meta?.fields.some((f) => f.fieldname === locationField));
  const filters: FrappeFilter[] = [...(baseFilters ?? [])];
  if (hasLocationField && locationId && locationId !== ALL_LOCATIONS) filters.push([locationField, '=', locationId]);

  const orFilters: FrappeFilter[] | undefined = (() => {
    const q = searchText.trim();
    if (!q) return undefined;
    const out: FrappeFilter[] = [['name', 'like', `%${q}%`]];
    if (meta?.title_field && meta.title_field !== 'name') out.push([meta.title_field, 'like', `%${q}%`]);
    for (const f of searchFields ?? []) out.push([f, 'like', `%${q}%`]);
    return out;
  })();

  const listQuery = useDocList(doctype, { fields: queryFieldNames, filters, orFilters, page, pageSize, enabled: Boolean(meta) });
  const { deleteMutation } = useDocMutations(doctype);
  const rows = listQuery.data?.rows ?? [];
  const total = listQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const hasFilters = Boolean(searchText.trim()) || Boolean(extraFilterActive);

  const openRow = (name: string | null) => {
    setSelectedDocName(name);
    setModalOpen(true);
  };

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
      if (f.fieldname === titleField || f.fieldname === 'status') continue;
      cols.push({
        id: f.fieldname,
        header: getDisplayFieldLabel(f),
        kind: f.fieldtype === 'Int' || f.fieldtype === 'Float' || f.fieldtype === 'Currency' ? 'number' : 'text',
        hideable: true,
        cell: (row) => <TextCell value={formatDocFieldValue(row[f.fieldname], f)} />,
      });
    }
    if (meta.is_submittable === 1 || meta.fields.some((f) => f.fieldname === 'status')) {
      cols.push({
        id: '_status',
        header: 'Trạng thái',
        cell: (row) => {
          const info = getStatusBadge(row.docstatus, row.status);
          return <Badge tone={info.tone}>{info.label}</Badge>;
        },
      });
    }
    cols.push({
      id: '_actions',
      header: 'Thao tác',
      kind: 'actions',
      cell: (row) => (
        <RowActions
          actions={[
            ...(extraRowActions?.(row) ?? []),
            {
              label: row.docstatus === 1 ? 'Xem chi tiết' : 'Sửa',
              icon: row.docstatus === 1 ? View : Edit,
              onClick: () => openRow(row.name),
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
          ] as RowAction[]}
        />
      ),
    });
    return decorateColumns ? decorateColumns(cols, rows) : cols;
  })();

  // Cho trang cha biết các dòng đang hiển thị (vd tra paams_loai của Asset tham chiếu).
  useEffect(() => {
    onRowsChange?.(listQuery.data?.rows ?? []);
  }, [listQuery.data?.rows, onRowsChange]);

  // Đổi bộ lọc nền thì về trang 1 (state chỉ chỉnh khi render, không effect).
  const filterKey = JSON.stringify(baseFilters ?? []);
  const [lastFilterKey, setLastFilterKey] = useState(filterKey);
  if (filterKey !== lastFilterKey) {
    setLastFilterKey(filterKey);
    setPage(1);
  }

  if (metaQuery.isLoading) return <PageSkeleton kind="list" />;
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
        description={description ?? `DocType: ${doctype}`}
        actions={
          <div className="flex items-center gap-2">
            <Badge variant="label" tone="info">
              DocType: {doctype}
            </Badge>
            <Button variant="primary" onClick={() => openRow(null)}>
              <Add aria-hidden /> Tạo mới
            </Button>
          </div>
        }
      />
      <DataTable
        label={title}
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
            title={`Chưa có ${title}`}
            description="Không có bản ghi phù hợp. Đổi bộ lọc hoặc nhấn Tạo mới."
            action={
              <Button variant="primary" onClick={() => openRow(null)}>
                <Add aria-hidden /> Tạo mới
              </Button>
            }
          />
        }
        toolbar={(columnsControl) => (
          <TableToolbar
            search={
              <Input
                icon={<Search aria-hidden />}
                placeholder="Tìm theo mã, tên hoặc hồ sơ gốc..."
                value={searchText}
                onChange={(e) => {
                  setSearchText(e.target.value);
                  setPage(1);
                }}
              />
            }
            filters={toolbarFilters}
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
      <DocTypeFormModal open={modalOpen} onOpenChange={setModalOpen} meta={meta} docName={selectedDocName} defaultValues={createDefaults} />
    </div>
  );
}
