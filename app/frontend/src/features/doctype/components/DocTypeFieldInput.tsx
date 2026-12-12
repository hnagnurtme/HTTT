import { useEffect, useRef, useState } from 'react';
import { ChevronDown, Close, Link as LinkIcon, Warning } from '@carbon/icons-react';
import { Controller, useWatch, type Control } from 'react-hook-form';
import { Checkbox } from '@/components/ui/checkbox';
import { FileAttachControl } from '@/components/file-attach-control';
import { useLinkSearch } from '@/features/doctype/hooks/useDocType';
import {
  getDisplayDoctypeLabel,
  getDisplayFieldLabel,
  getDisplayOptionLabel,
  splitFieldLabelAndNote,
} from '@/features/doctype/lib/labels-vi';
import { looksLikeHtml, sanitizeRichText } from '@/features/doctype/lib/rich-text';
import { parseSelectOptions, toDatetimeLocalValue, toPrimitiveString } from '@/features/doctype/lib/schema-helpers';
import { GeoBoundaryEditor } from '@/shared/map';
import { Badge, Button, Field, IconButton, Input, Select, Textarea } from '@/shared/ui';
import type { FrappeDocField } from '@/types/frappe.types';

const EMPTY_SELECT = '__EMPTY__';

function RichTextView({ html, className }: { html: string; className?: string }) {
  return (
    <div
      className={[
        'rounded-well border border-border bg-muted/30 px-3 py-2 text-body leading-relaxed',
        '[&_p]:my-1 [&_ul]:my-1 [&_ul]:list-disc [&_ul]:pl-5 [&_ol]:my-1 [&_ol]:list-decimal [&_ol]:pl-5',
        '[&_li]:my-0.5 [&_strong]:font-semibold [&_a]:underline',
        className,
      ]
        .filter(Boolean)
        .join(' ')}
      // HTML qua sanitizeRichText (allowlist thẻ, bỏ mọi thuộc tính trừ href an toàn).
      dangerouslySetInnerHTML={{ __html: sanitizeRichText(html) }}
    />
  );
}

function LinkInput({
  targetDoctype,
  value,
  onChange,
  disabled,
}: {
  targetDoctype?: string;
  value: string;
  onChange: (val: string) => void;
  disabled: boolean;
}) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [open, setOpen] = useState(false);
  const [dirty, setDirty] = useState(false);

  useEffect(() => {
    if (!open) return;
    const handleOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
        setDirty(false);
      }
    };
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, [open]);

  const searchTxt = open && dirty ? value : '';
  const { data: suggestions = [], isFetching } = useLinkSearch(targetDoctype, searchTxt, open && !disabled);
  const targetLabel = getDisplayDoctypeLabel(targetDoctype);

  return (
    <div ref={containerRef} className="relative">
      <Input
        icon={<LinkIcon size={15} aria-hidden />}
        value={value}
        onChange={(e) => {
          onChange(e.target.value);
          setDirty(true);
          if (!open) setOpen(true);
        }}
        onFocus={() => {
          if (!disabled && targetDoctype) {
            setDirty(false);
            setOpen(true);
          }
        }}
        disabled={disabled || !targetDoctype}
        placeholder={targetDoctype ? `Chọn ${targetLabel}...` : 'Chọn loại hồ sơ trước...'}
        autoComplete="off"
        trailing={
          !disabled && targetDoctype ? (
            <span className="inline-flex items-center gap-0.5">
              {value && (
                <IconButton
                  label="Xóa lựa chọn"
                  size="sm"
                  onClick={() => {
                    onChange('');
                    setDirty(false);
                  }}
                >
                  <Close size={14} />
                </IconButton>
              )}
              <IconButton
                label={`Mở danh sách ${targetLabel}`}
                size="sm"
                onClick={() => {
                  setDirty(false);
                  setOpen((prev) => !prev);
                }}
              >
                <ChevronDown size={15} className={open ? 'rotate-180 transition-transform' : 'transition-transform'} />
              </IconButton>
            </span>
          ) : undefined
        }
      />

      {open && !disabled && targetDoctype && (
        <div
          role="listbox"
          className="absolute left-0 right-0 z-50 mt-1 max-h-56 overflow-y-auto rounded-control border border-border bg-popover p-1 shadow-floating"
        >
          {isFetching && suggestions.length === 0 ? (
            <div className="px-2.5 py-2 text-caption text-muted-foreground">Đang tải danh sách {targetLabel}...</div>
          ) : suggestions.length === 0 ? (
            <div className="px-2.5 py-2 text-caption text-muted-foreground">Không tìm thấy {targetLabel} phù hợp</div>
          ) : (
            suggestions.map((opt) => {
              const selected = opt.value === value;
              return (
                <Button
                  key={opt.value}
                  variant="ghost"
                  size="sm"
                  role="option"
                  aria-selected={selected}
                  onMouseDown={(e) => {
                    e.preventDefault();
                    onChange(opt.value);
                    setDirty(false);
                    setOpen(false);
                  }}
                  className={`h-auto w-full flex-col items-start justify-start gap-0.5 px-2.5 py-1.5 text-left font-normal ${
                    selected ? 'bg-accent/15 font-medium text-foreground' : ''
                  }`}
                >
                  <span className="w-full truncate text-body">{opt.value}</span>
                  {opt.description && opt.description !== opt.value && (
                    <span className="w-full truncate text-caption text-muted-foreground">{opt.description}</span>
                  )}
                </Button>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}

function DynamicLinkInput({
  field,
  control,
  value,
  onChange,
  disabled,
}: {
  field: FrappeDocField;
  control: Control<Record<string, unknown>>;
  value: string;
  onChange: (val: string) => void;
  disabled: boolean;
}) {
  const dynamicDoctype = useWatch({
    control,
    name: field.options || '__missing_doctype__',
  });
  const targetDoctype = typeof dynamicDoctype === 'string' && dynamicDoctype.trim() ? dynamicDoctype.trim() : undefined;
  return <LinkInput targetDoctype={targetDoctype} value={value} onChange={onChange} disabled={disabled} />;
}

export function DocTypeFieldInput({
  field,
  control,
  disabled,
  onApplyGeoArea,
}: {
  field: FrappeDocField;
  control: Control<Record<string, unknown>>;
  disabled: boolean;
  onApplyGeoArea?: (areaM2: number) => void;
}) {
  const rawLabelText = getDisplayFieldLabel(field);
  const { label: labelText, note: parenNote } = splitFieldLabelAndNote(rawLabelText);
  const tooltipText = [parenNote, field.description].filter(Boolean).join(' — ') || undefined;
  const labelNode = (
    <span className="inline-flex items-center gap-1.5">
      <span>
        {labelText}
        {field.reqd === 1 && <span className="ml-0.5 text-danger">*</span>}
      </span>
      {tooltipText && (
        <span
          className="group relative inline-flex cursor-help items-center text-muted-foreground hover:text-foreground"
          title={tooltipText}
          aria-label={tooltipText}
        >
          <Warning size={14} aria-hidden />
          <span
            role="tooltip"
            className="pointer-events-none invisible absolute bottom-full left-1/2 z-50 mb-1.5 w-max max-w-xs -translate-x-1/2 rounded-control border border-border bg-popover px-2.5 py-1.5 text-caption font-normal text-popover-foreground opacity-0 shadow-floating transition-opacity group-hover:visible group-hover:opacity-100"
          >
            {tooltipText}
          </span>
        </span>
      )}
      {field.is_custom_field === 1 && (
        <Badge variant="label" tone="info">
          PAAMS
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
            <Field label={labelNode} error={errorMsg}>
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
            <Field label={labelNode} error={errorMsg}>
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
            <Field label={labelNode} error={errorMsg}>
              <LinkInput
                targetDoctype={field.options}
                value={stringVal}
                onChange={rhf.onChange}
                disabled={disabled}
              />
            </Field>
          );
        }

        if (field.fieldtype === 'Dynamic Link') {
          return (
            <Field label={labelNode} error={errorMsg}>
              <DynamicLinkInput
                field={field}
                control={control}
                value={stringVal}
                onChange={rhf.onChange}
                disabled={disabled}
              />
            </Field>
          );
        }

        if (field.fieldtype === 'Geolocation') {
          return (
            <div className="md:col-span-2">
              <Field label={labelNode} error={errorMsg}>
                <GeoBoundaryEditor
                  value={stringVal}
                  onChange={(nextJson) => rhf.onChange(nextJson)}
                  disabled={disabled}
                  onApplyArea={onApplyGeoArea}
                />
              </Field>
            </div>
          );
        }

        if (field.fieldtype === 'Text Editor') {
          const isHtml = looksLikeHtml(stringVal);
          return (
            <div className="md:col-span-2">
              <Field label={labelNode} error={errorMsg}>
                {!disabled && (
                  <Textarea
                    value={stringVal}
                    onChange={(e) => rhf.onChange(e.target.value)}
                    rows={isHtml ? 4 : 3}
                  />
                )}
                {(disabled || isHtml) && stringVal && (
                  <RichTextView html={stringVal} className={disabled ? undefined : 'mt-2'} />
                )}
              </Field>
            </div>
          );
        }

        if (
          field.fieldtype === 'Text' ||
          field.fieldtype === 'Small Text' ||
          field.fieldtype === 'Long Text'
        ) {
          return (
            <Field label={labelNode} error={errorMsg}>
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
              value={field.fieldtype === 'Datetime' ? toDatetimeLocalValue(stringVal) : stringVal}
              onChange={(e) => rhf.onChange(e.target.value)}
              disabled={disabled}
            />
          </Field>
        );
      }}
    />
  );
}
