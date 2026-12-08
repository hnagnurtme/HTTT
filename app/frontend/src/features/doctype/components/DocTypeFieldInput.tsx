import { useId, useState } from 'react';
import { Controller, type Control } from 'react-hook-form';
import { Checkbox } from '@/components/ui/checkbox';
import { FileAttachControl } from '@/components/file-attach-control';
import { useLinkSearch } from '@/features/doctype/hooks/useDocType';
import { getDisplayFieldLabel, getDisplayOptionLabel } from '@/features/doctype/lib/labels-vi';
import { parseSelectOptions, toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
import { Badge, Field, Input, Select, Textarea } from '@/shared/ui';
import type { FrappeDocField } from '@/types/frappe.types';

const EMPTY_SELECT = '__EMPTY__';

function LinkInput({
  field,
  value,
  onChange,
  disabled,
}: {
  field: FrappeDocField;
  value: string;
  onChange: (val: string) => void;
  disabled: boolean;
}) {
  const listId = useId();
  const [focused, setFocused] = useState(false);
  const { data: suggestions = [] } = useLinkSearch(field.options, value, focused && !disabled);

  return (
    <>
      <Input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onFocus={() => setFocused(true)}
        list={listId}
        disabled={disabled}
        placeholder={field.options ? `Chọn ${field.options}...` : undefined}
      />
      <datalist id={listId}>
        {suggestions.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.description || opt.value}
          </option>
        ))}
      </datalist>
    </>
  );
}

export function DocTypeFieldInput({
  field,
  control,
  disabled,
}: {
  field: FrappeDocField;
  control: Control<Record<string, unknown>>;
  disabled: boolean;
}) {
  const labelText = getDisplayFieldLabel(field);
  const labelNode = (
    <span className="inline-flex items-center gap-1.5">
      <span>
        {labelText}
        {field.reqd === 1 && <span className="ml-0.5 text-danger">*</span>}
      </span>
      {field.is_custom_field === 1 && (
        <Badge variant="label" tone="info">
          Custom
        </Badge>
      )}
    </span>
  );

  if (field.fieldtype === 'Check') {
    return (
      <Controller
        name={field.fieldname}
        control={control}
        render={({ field: rhf }) => (
          <div className="flex items-center gap-2.5 pt-2">
            <Checkbox
              id={`field-${field.fieldname}`}
              checked={Boolean(Number(rhf.value))}
              onCheckedChange={(checked) => rhf.onChange(checked ? 1 : 0)}
              disabled={disabled}
            />
            <label htmlFor={`field-${field.fieldname}`} className="text-label font-medium text-foreground">
              {labelNode}
            </label>
          </div>
        )}
      />
    );
  }

  return (
    <Controller
      name={field.fieldname}
      control={control}
      rules={{
        required: field.reqd === 1 && !disabled ? `Vui lòng nhập ${labelText}` : false,
      }}
      render={({ field: rhf, fieldState }) => {
        const stringVal = toPrimitiveString(rhf.value);
        const errorMsg = fieldState.error?.message;

        if (field.fieldtype === 'Select') {
          const rawOptions = parseSelectOptions(field.options);
          const options = [
            ...(field.reqd !== 1 ? [{ value: EMPTY_SELECT, label: '— Không chọn —' }] : []),
            ...rawOptions.map((o) => ({ value: o, label: getDisplayOptionLabel(o) })),
          ];
          return (
            <Field label={labelNode} hint={field.description} error={errorMsg}>
              <Select
                value={stringVal || (field.reqd !== 1 ? EMPTY_SELECT : undefined)}
                onValueChange={(next) => rhf.onChange(next === EMPTY_SELECT ? '' : next)}
                options={options}
                disabled={disabled}
                placeholder={`Chọn ${labelText}`}
              />
            </Field>
          );
        }

        if (field.fieldtype === 'Attach' || field.fieldtype === 'Attach Image') {
          return (
            <Field label={labelNode} hint={field.description} error={errorMsg}>
              <FileAttachControl
                value={stringVal}
                onChange={rhf.onChange}
                isImage={field.fieldtype === 'Attach Image'}
                disabled={disabled}
                fieldname={field.fieldname}
              />
            </Field>
          );
        }

        if (field.fieldtype === 'Link') {
          return (
            <Field label={labelNode} hint={field.description} error={errorMsg}>
              <LinkInput field={field} value={stringVal} onChange={rhf.onChange} disabled={disabled} />
            </Field>
          );
        }

        if (
          field.fieldtype === 'Text' ||
          field.fieldtype === 'Small Text' ||
          field.fieldtype === 'Long Text' ||
          field.fieldtype === 'Text Editor'
        ) {
          return (
            <Field label={labelNode} hint={field.description} error={errorMsg}>
              <Textarea
                value={stringVal}
                onChange={(e) => rhf.onChange(e.target.value)}
                disabled={disabled}
                rows={3}
              />
            </Field>
          );
        }

        const inputType =
          field.fieldtype === 'Date'
            ? 'date'
            : field.fieldtype === 'Datetime'
              ? 'datetime-local'
              : field.fieldtype === 'Int' ||
                  field.fieldtype === 'Float' ||
                  field.fieldtype === 'Currency' ||
                  field.fieldtype === 'Percent'
                ? 'number'
                : 'text';

        return (
          <Field label={labelNode} hint={field.description} error={errorMsg}>
            <Input
              type={inputType}
              step={field.fieldtype === 'Int' ? '1' : 'any'}
              value={stringVal}
              onChange={(e) => rhf.onChange(e.target.value)}
              disabled={disabled}
            />
          </Field>
        );
      }}
    />
  );
}
