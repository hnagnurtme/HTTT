import { type ReactNode, useEffect, useId, useState } from 'react';
import { useForm, useWatch } from 'react-hook-form';
import { Save } from '@carbon/icons-react';
import { extractFrappeError } from '@/api/doctype.api';
import { useDocDetail, useDocMutations, useDocTypeMeta } from '@/features/doctype/hooks/useDocType';
import { coerceFieldValue, getEditableFormSections, isFieldDisabled, isFieldVisible } from '@/features/doctype/lib/schema-helpers';
import { notify } from '@/lib/notify';
import { Alert, Button, Card, CardBody, CardHeader, PageHeader, PageSkeleton } from '@/shared/ui';
import { DocTypeFieldInput } from './DocTypeFieldInput';

export function SingleDocTypePage({
  doctype,
  title,
  description,
  headerExtra,
}: {
  doctype: string;
  title: string;
  description?: string;
  headerExtra?: ReactNode;
}) {
  const formId = useId();
  const metaQuery = useDocTypeMeta(doctype);
  const detailQuery = useDocDetail(doctype, doctype);
  const { updateMutation } = useDocMutations(doctype);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const form = useForm<Record<string, unknown>>({ defaultValues: {} });
  const watchedValues = useWatch({ control: form.control });

  useEffect(() => {
    if (detailQuery.data) {
      form.reset(detailQuery.data);
    }
  }, [detailQuery.data, form]);

  if (metaQuery.isLoading || detailQuery.isLoading) {
    return <PageSkeleton kind="detail" />;
  }

  if (metaQuery.isError || detailQuery.isError || !metaQuery.data) {
    const err = metaQuery.error ?? detailQuery.error;
    return (
      <Alert tone="danger" title="Không tải được cấu hình">
        {extractFrappeError(err)}
      </Alert>
    );
  }

  const meta = metaQuery.data;
  const sections = getEditableFormSections(meta, { mode: 'edit', docstatus: 0 });

  const onSave = form.handleSubmit(async (values) => {
    setSubmitError(null);
    const payload: Record<string, unknown> = {};
    for (const section of sections) {
      for (const f of section.fields) {
        if (!isFieldDisabled(f, 'edit', 0) && values[f.fieldname] !== undefined) {
          payload[f.fieldname] = coerceFieldValue(f.fieldtype, values[f.fieldname]);
        }
      }
    }

    try {
      await updateMutation.mutateAsync({ name: doctype, payload });
      notify.success(`Đã lưu ${title}`);
    } catch (err) {
      setSubmitError(extractFrappeError(err));
    }
  });

  return (
    <div className="space-y-6">
      <PageHeader
        description={description}
        actions={
          <Button type="submit" form={formId} variant="primary" isLoading={updateMutation.isPending}>
            <Save className="size-4" />
            Lưu cấu hình
          </Button>
        }
      />

      {headerExtra}

      {submitError ? (
        <Alert tone="danger" title="Không thể lưu cấu hình">
          {submitError}
        </Alert>
      ) : null}

      <form id={formId} onSubmit={onSave} className="space-y-6">
        {sections.map((section, idx) => {
          const visibleFields = section.fields.filter((f) => isFieldVisible(f, watchedValues));
          if (visibleFields.length === 0) return null;
          return (
            <Card key={section.title || idx}>
              {section.title ? <CardHeader title={section.title} /> : null}
              <CardBody>
                <div className="grid gap-4 md:grid-cols-2">
                  {visibleFields.map((field) => (
                    <DocTypeFieldInput
                      key={field.fieldname}
                      field={field}
                      control={form.control}
                      disabled={isFieldDisabled(field, 'edit', 0)}
                    />
                  ))}
                </div>
              </CardBody>
            </Card>
          );
        })}
      </form>
    </div>
  );
}
