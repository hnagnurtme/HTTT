import { useEffect, useId, useState } from 'react';
import { Warning } from '@carbon/icons-react';
import { useQueryClient } from '@tanstack/react-query';
import { isAxiosError } from 'axios';
import { useForm, useWatch } from 'react-hook-form';
import { doctypeApi, extractFrappeError } from '@/api/doctype.api';
import { useDocDetail, useDocMutations, useDocTypePermissions, useWorkflowActions } from '@/features/doctype/hooks/useDocType';
import { getDisplayDoctypeLabel } from '@/features/doctype/lib/labels-vi';
import {
  coerceChildRows,
  coerceFieldValue,
  isEditableChildTable,
  getEditableFormSections,
  getStatusBadge,
  hasStatusBadge,
  hasViolationFinding,
  isFieldDisabled,
  isFieldVisible,
  isImmutableLogDoctype,
  isReadOnlyChildTable,
  resolveFieldDefault,
} from '@/features/doctype/lib/schema-helpers';
import { useAuth } from '@/hooks/useAuth';
import { notify } from '@/lib/notify';
import { Alert, Badge, Button, Modal, SkeletonLines } from '@/shared/ui';
import type { FrappeDocTypeMeta } from '@/types/frappe.types';
import { ChildTableEditor } from './ChildTableEditor';
import { DocTypeFieldInput } from './DocTypeFieldInput';
import { UserPermissionsPanel } from './UserPermissionsPanel';
import { WorkflowActions } from './WorkflowActions';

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
  const queryClient = useQueryClient();
  const { user: authUser } = useAuth();
  const mode = docName ? 'edit' : 'create';
  const { data: detail, isLoading: loadingDetail, isError: loadError, error: detailErr } = useDocDetail(meta.name, open ? docName : null);
  const { createMutation, updateMutation, submitMutation } = useDocMutations(meta.name);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const perms = useDocTypePermissions(meta.name);
  const [creatingViolation, setCreatingViolation] = useState(false);
  const { data: workflowInfo } = useWorkflowActions(meta.name, docName, open && Boolean(docName));

  const form = useForm<Record<string, unknown>>({ defaultValues: defaultValues ?? {} });
  const watchedValues = useWatch({ control: form.control });

  useEffect(() => {
    if (!open) return;
    if (mode === 'create') {
      const initial: Record<string, unknown> = { ...(defaultValues ?? {}) };
      for (const f of meta.fields) {
        if (f.default !== undefined && initial[f.fieldname] === undefined) {
          initial[f.fieldname] = resolveFieldDefault(f.default, authUser?.id);
        }
      }
      form.reset(initial);
    } else if (detail) {
      form.reset(detail);
    }
  }, [open, mode, detail, defaultValues, meta.fields, form, authUser?.id]);

  const handleOpenChange = (nextOpen: boolean) => {
    if (!nextOpen) setSubmitError(null);
    onOpenChange(nextOpen);
  };

  const docstatus = detail?.docstatus ?? 0;
  const immutableLog = isImmutableLogDoctype(meta.name);
  const sections = getEditableFormSections(meta, { mode, docstatus });
  const isBusy = createMutation.isPending || updateMutation.isPending || submitMutation.isPending;

  const onSave = form.handleSubmit(async (values) => {
    setSubmitError(null);
    const payload: Record<string, unknown> = {};
    for (const section of sections) {
      for (const f of section.fields) {
        if (isFieldDisabled(f, mode, docstatus) || values[f.fieldname] === undefined) continue;
        if (isReadOnlyChildTable(meta.name, f.fieldname)) continue;
        if (isEditableChildTable(f)) {
          const childMeta = queryClient.getQueryData<FrappeDocTypeMeta>(['doctype-meta', f.options]);
          payload[f.fieldname] = coerceChildRows(childMeta?.fields ?? [], values[f.fieldname]);
        } else {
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

  // P2-3: phiếu kiểm tra có phát hiện vi phạm -> lập hồ sơ xử phạt nháp (backend điền sẵn thửa).
  const canCreateViolation =
    meta.name === 'PAAMS Land Inspection' && mode === 'edit' && hasViolationFinding(detail?.phat_hien_vi_pham);

  const handleCreateViolation = async () => {
    if (!docName) return;
    setSubmitError(null);
    setCreatingViolation(true);
    try {
      const res = await doctypeApi.createViolationFromInspection(docName);
      void queryClient.invalidateQueries({ queryKey: ['doctype-list', 'PAAMS Land Violation'] });
      notify.success(`Đã lập hồ sơ xử phạt nháp ${res.name}. Mở mục Xử phạt VPHC để hoàn thiện.`);
    } catch (err) {
      if (isAxiosError(err) && (err.response?.status === 404 || /not found|does not exist|AttributeError/i.test(JSON.stringify(err.response?.data ?? '')))) {
        setSubmitError('Chức năng lập hồ sơ xử phạt tự động chưa được triển khai trên máy chủ này.');
      } else {
        setSubmitError(extractFrappeError(err));
      }
    } finally {
      setCreatingViolation(false);
    }
  };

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

  // P3-8: chỉ DocType có trạng thái (submittable / status / workflow_state) mới có huy hiệu; User, Legal Policy, Audit Log thì không.
  const statusInfo =
    mode === 'edit' && detail && hasStatusBadge(meta)
      ? getStatusBadge(detail.docstatus, detail.status, {
          workflowState: detail.workflow_state,
          isSubmittable: meta.is_submittable === 1,
        })
      : null;
  // DocType có Workflow: duyệt/ký/thanh lý đi qua nút hành động (backend kiểm quyền theo transition),
  // không dùng nút Submit chung vì nó bỏ qua chuỗi phê duyệt.
  // P3-5: ẩn nút Lưu/Submit khi thiếu quyền (server vẫn kiểm quyền ở mọi thao tác ghi).
  const hasWritePermission = mode === 'create' ? perms.canCreate : perms.canWrite;
  const hasWorkflow = workflowInfo?.has_workflow === true;
  const canSubmitDoc =
    hasWritePermission &&
    mode === 'edit' && meta.is_submittable === 1 && detail?.docstatus === 0 && workflowInfo !== undefined && !hasWorkflow;
  const canEditAnyField =
    !immutableLog &&
    hasWritePermission &&
    (mode === 'create' ||
    docstatus === 0 ||
    sections.some((s) => s.fields.some((f) => !isFieldDisabled(f, mode, docstatus))));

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
          {canCreateViolation && (
            <Button
              variant="secondary"
              onClick={() => void handleCreateViolation()}
              isLoading={creatingViolation}
              disabled={isBusy || form.formState.isDirty}
              title={form.formState.isDirty ? 'Lưu thay đổi trước khi lập hồ sơ xử phạt' : 'Tạo hồ sơ xử phạt VPHC nháp từ phiếu kiểm tra này'}
            >
              Lập hồ sơ xử phạt
            </Button>
          )}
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
          {mode === 'edit' && docName && hasWorkflow && (
            <WorkflowActions
              doctype={meta.name}
              name={docName}
              dirty={form.formState.isDirty}
              onError={setSubmitError}
              onApplied={() => form.reset(form.getValues())}
            />
          )}
          {sections.map((section) => {
            const visibleFields = section.fields.filter((f) => isFieldVisible(f, watchedValues));
            if (visibleFields.length === 0) return null;
            return (
              <div key={section.title} className="flex flex-col gap-3 border-b pb-4 last:border-b-0 last:pb-0">
                <h3 className="m-0 text-subheading text-foreground">{section.title}</h3>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  {visibleFields.map((field) => {
                    if (isEditableChildTable(field)) {
                      return (
                        <ChildTableEditor
                          key={field.fieldname}
                          field={field}
                          control={form.control}
                          disabled={
                            immutableLog ||
                            !hasWritePermission ||
                            isReadOnlyChildTable(meta.name, field.fieldname) ||
                            isFieldDisabled(field, mode, docstatus)
                          }
                          userId={authUser?.id}
                        />
                      );
                    }
                    const hasAreaField = meta?.fields.some((f) => f.fieldname === 'dien_tich');
                    return (
                      <DocTypeFieldInput
                        key={field.fieldname}
                        field={field}
                        control={form.control}
                        disabled={immutableLog || !hasWritePermission || isFieldDisabled(field, mode, docstatus)}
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
          {meta.name === 'User' && docName && <UserPermissionsPanel userId={docName} />}
        </form>
      )}
    </Modal>
  );
}
