import { useEffect, useId, useState } from 'react';
import { Warning } from '@carbon/icons-react';
import { useForm, useWatch } from 'react-hook-form';
import { extractFrappeError } from '@/api/doctype.api';
import { useDocDetail, useDocMutations } from '@/features/doctype/hooks/useDocType';
import { getDisplayDoctypeLabel } from '@/features/doctype/lib/labels-vi';
import {
  coerceFieldValue,
  getEditableFormSections,
  getStatusBadge,
  isFieldDisabled,
  isFieldVisible,
} from '@/features/doctype/lib/schema-helpers';
import { notify } from '@/lib/notify';
import { Alert, Badge, Button, Modal, SkeletonLines } from '@/shared/ui';
import type { FrappeDocTypeMeta } from '@/types/frappe.types';
import { DocTypeFieldInput } from './DocTypeFieldInput';

export function DocTypeFormModal({
  open,
  onOpenChange,
  meta,
  docName,
  defaultValues,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  meta: FrappeDocTypeMeta;
  /** null = tạo mới; string = xem/sửa bản ghi hiện có */
  docName: string | null;
  defaultValues?: Record<string, unknown>;
}) {
  const formId = useId();
  const mode = docName ? 'edit' : 'create';
  const { data: detail, isLoading: loadingDetail, isError: loadError, error: detailErr } = useDocDetail(meta.name, open ? docName : null);
  const { createMutation, updateMutation, submitMutation } = useDocMutations(meta.name);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const form = useForm<Record<string, unknown>>({ defaultValues: defaultValues ?? {} });
  const watchedValues = useWatch({ control: form.control });

  useEffect(() => {
    if (!open) return;
    if (mode === 'create') {
      const initial: Record<string, unknown> = { ...(defaultValues ?? {}) };
      for (const f of meta.fields) {
        if (f.default !== undefined && initial[f.fieldname] === undefined) {
          initial[f.fieldname] = f.default === 'Today' ? new Date().toISOString().slice(0, 10) : f.default;
        }
      }
      form.reset(initial);
    } else if (detail) {
      form.reset(detail);
    }
  }, [open, mode, detail, defaultValues, meta.fields, form]);

  const handleOpenChange = (nextOpen: boolean) => {
    if (!nextOpen) setSubmitError(null);
    onOpenChange(nextOpen);
  };

  const docstatus = detail?.docstatus ?? 0;
  const sections = getEditableFormSections(meta, { mode, docstatus });
  const isBusy = createMutation.isPending || updateMutation.isPending || submitMutation.isPending;

  const onSave = form.handleSubmit(async (values) => {
    setSubmitError(null);
    const payload: Record<string, unknown> = {};
    for (const section of sections) {
      for (const f of section.fields) {
        if (!isFieldDisabled(f, mode, docstatus) && values[f.fieldname] !== undefined) {
          payload[f.fieldname] = coerceFieldValue(f.fieldtype, values[f.fieldname]);
        }
      }
    }

    try {
      if (mode === 'create') {
        const created = await createMutation.mutateAsync(payload);
        notify.success(`Đã tạo ${meta.name}: ${created.name}`);
      } else if (docName) {
        const updated = await updateMutation.mutateAsync({ name: docName, payload });
        notify.success(`Đã cập nhật ${updated.name}`);
      }
      onOpenChange(false);
    } catch (err) {
      setSubmitError(extractFrappeError(err));
    }
  });

  const handleSubmitDoc = async () => {
    if (!detail) return;
    setSubmitError(null);
    try {
      await submitMutation.mutateAsync(detail);
      notify.success(`Đã kích hoạt (Submit) ${detail.name}`);
      onOpenChange(false);
    } catch (err) {
      setSubmitError(extractFrappeError(err));
    }
  };

  const statusInfo = mode === 'edit' && detail ? getStatusBadge(detail.docstatus, detail.status) : null;
  const canSubmitDoc = mode === 'edit' && meta.is_submittable === 1 && detail?.docstatus === 0;
  const canEditAnyField =
    mode === 'create' ||
    docstatus === 0 ||
    sections.some((s) => s.fields.some((f) => !isFieldDisabled(f, mode, docstatus)));

  const doctypeLabel = getDisplayDoctypeLabel(meta.name);
  const schemaTooltip = `Schema đồng bộ trực tiếp từ Frappe DocType (${meta.name} · ${meta.fields.length} trường)`;

  return (
    <Modal
      open={open}
      onOpenChange={handleOpenChange}
      size="wide"
      title={
        <span className="inline-flex items-center gap-2">
          <span>{mode === 'create' ? `Tạo mới ${doctypeLabel}` : `${doctypeLabel}: ${docName}`}</span>
          {statusInfo && <Badge tone={statusInfo.tone}>{statusInfo.label}</Badge>}
          <span
            className="group relative inline-flex cursor-help items-center text-muted-foreground hover:text-foreground"
            title={schemaTooltip}
            aria-label={schemaTooltip}
          >
            <Warning size={15} aria-hidden />
            <span
              role="tooltip"
              className="pointer-events-none invisible absolute left-1/2 top-full z-50 mt-1.5 w-max max-w-xs -translate-x-1/2 rounded-control border border-border bg-popover px-2.5 py-1.5 text-caption font-normal text-popover-foreground opacity-0 shadow-floating transition-opacity group-hover:visible group-hover:opacity-100"
            >
              {schemaTooltip}
            </span>
          </span>
        </span>
      }
      footer={
        <>
          <Button onClick={() => handleOpenChange(false)} disabled={isBusy}>
            Đóng
          </Button>
          {canSubmitDoc && (
            <Button variant="secondary" onClick={() => void handleSubmitDoc()} isLoading={submitMutation.isPending}>
              Phê duyệt / Kích hoạt
            </Button>
          )}
          {canEditAnyField && (
            <Button type="submit" form={formId} variant="primary" isLoading={createMutation.isPending || updateMutation.isPending}>
              {mode === 'create' ? 'Tạo mới' : 'Lưu thay đổi'}
            </Button>
          )}
        </>
      }
    >
      {mode === 'edit' && loadingDetail ? (
        <SkeletonLines lines={6} />
      ) : mode === 'edit' && loadError ? (
        <Alert tone="danger" title="Không tải được chi tiết hồ sơ">
          {extractFrappeError(detailErr)}
        </Alert>
      ) : (
        <form id={formId} onSubmit={(e) => void onSave(e)} className="flex flex-col gap-5" noValidate>
          {submitError && <Alert tone="danger" title={submitError} />}
          {sections.map((section) => {
            const visibleFields = section.fields.filter((f) => isFieldVisible(f, watchedValues));
            if (visibleFields.length === 0) return null;
            return (
              <div key={section.title} className="flex flex-col gap-3 border-b pb-4 last:border-b-0 last:pb-0">
                <h3 className="m-0 text-subheading text-foreground">{section.title}</h3>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {visibleFields.map((field) => {
                    const hasAreaField = meta?.fields.some((f) => f.fieldname === 'dien_tich');
                    return (
                      <DocTypeFieldInput
                        key={field.fieldname}
                        field={field}
                        control={form.control}
                        disabled={isFieldDisabled(field, mode, docstatus)}
                        onApplyGeoArea={
                          field.fieldtype === 'Geolocation' && hasAreaField
                            ? (areaM2) => form.setValue('dien_tich', areaM2, { shouldDirty: true })
                            : undefined
                        }
                      />
                    );
                  })}
                </div>
              </div>
            );
          })}
        </form>
      )}
    </Modal>
  );
}
