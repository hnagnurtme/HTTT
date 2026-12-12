import { Add, TrashCan } from '@carbon/icons-react';
import { useFieldArray, type Control } from 'react-hook-form';
import { useDocTypeMeta } from '@/features/doctype/hooks/useDocType';
import { getDisplayFieldLabel } from '@/features/doctype/lib/labels-vi';
import { resolveFieldDefault } from '@/features/doctype/lib/schema-helpers';
import { Alert, Button, IconButton, SkeletonLines } from '@/shared/ui';
import type { FrappeDocField } from '@/types/frappe.types';
import { DocTypeFieldInput } from './DocTypeFieldInput';

const SKIP_FIELDTYPES = new Set([
  'Section Break', 'Column Break', 'Tab Break', 'HTML', 'Button', 'Fold', 'Table', 'Table MultiSelect', 'Geolocation',
]);

export function getChildEditableFields(fields: FrappeDocField[]): FrappeDocField[] {
  return fields.filter((f) => !SKIP_FIELDTYPES.has(f.fieldtype) && f.hidden !== 1 && f.read_only !== 1);
}

/** Bảng con (child table) của Frappe: thêm/xóa dòng, mỗi dòng là một nhóm ô nhập dựng từ meta của DocType con. */
export function ChildTableEditor({
  field,
  control,
  disabled,
  userId,
}: {
  field: FrappeDocField;
  control: Control<Record<string, unknown>>;
  disabled: boolean;
  userId?: string;
}) {
  const childDoctype = field.options ?? '';
  const { data: childMeta, isLoading, isError } = useDocTypeMeta(childDoctype);
  const { fields: rows, append, remove } = useFieldArray({ control, name: field.fieldname as never, keyName: '_rowKey' });
  const label = getDisplayFieldLabel(field);

  if (isLoading) return <SkeletonLines lines={2} />;
  if (isError || !childMeta) return <Alert tone="danger" title={`Không tải được cấu trúc bảng ${label}`} />;

  const childFields = getChildEditableFields(childMeta.fields);

  const addRow = () => {
    const row: Record<string, unknown> = {};
    for (const f of childFields) {
      if (f.default !== undefined) row[f.fieldname] = resolveFieldDefault(f.default, userId);
    }
    append(row);
  };

  return (
    <div className="flex flex-col gap-3 md:col-span-2" data-testid={`child-table-${field.fieldname}`}>
      <div className="flex items-center justify-between gap-2">
        <span className="text-label font-medium text-foreground">
          {label} <span className="text-muted-foreground">({rows.length} dòng)</span>
        </span>
        {!disabled && (
          <Button type="button" size="sm" variant="secondary" onClick={addRow}>
            <Add size={14} aria-hidden /> Thêm dòng
          </Button>
        )}
      </div>
      {rows.length === 0 && (
        <div className="rounded-control border border-dashed border-border px-3 py-4 text-caption text-muted-foreground">
          Chưa có dòng nào{disabled ? '.' : '. Bấm "Thêm dòng" để nhập.'}
        </div>
      )}
      {rows.map((row, index) => (
        <div key={row._rowKey} className="rounded-control border border-border p-3" data-testid="child-row">
          <div className="mb-2 flex items-center justify-between">
            <span className="text-caption font-medium text-muted-foreground">Dòng {index + 1}</span>
            {!disabled && (
              <IconButton label={`Xóa dòng ${index + 1}`} size="sm" onClick={() => remove(index)}>
                <TrashCan size={14} aria-hidden />
              </IconButton>
            )}
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            {childFields.map((cf) => (
              <DocTypeFieldInput
                key={cf.fieldname}
                field={{ ...cf, fieldname: `${field.fieldname}.${index}.${cf.fieldname}` }}
                control={control}
                disabled={disabled}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
