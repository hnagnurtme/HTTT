import type { BadgeTone } from '@/shared/ui';
import type { FrappeDocField, FrappeDocTypeMeta } from '@/types/frappe.types';
import { shouldIncludeFieldInForm } from './field-visibility';
import { getDisplayOptionLabel, getDisplaySectionLabel } from './labels-vi';

const LAYOUT_FIELDTYPES = new Set([
  'Section Break',
  'Column Break',
  'Tab Break',
  'HTML',
  'Button',
  'Fold',
  'Table',
  'Table MultiSelect',
]);

const UNSUPPORTED_LIST_FIELDTYPES = new Set([
  ...LAYOUT_FIELDTYPES,
  'Long Text',
  'Text Editor',
  'Code',
  'Attach',
  'Attach Image',
]);

export function parseSelectOptions(options?: string): string[] {
  if (!options) return [];
  return options
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean);
}

/**
 * Picks columns dynamically from Frappe DocType metadata:
 * 1) Any `pinnedFields` provided by the caller (in order)
 * 2) Fields with `in_list_view === 1`
 * 3) Any Custom Fields (`is_custom_field === 1`) so newly added ERPNext Custom Fields appear automatically
 */
export function getVisibleListFields(
  meta: FrappeDocTypeMeta,
  options?: { pinnedFields?: string[]; maxColumns?: number },
): FrappeDocField[] {
  const maxColumns = options?.maxColumns ?? 7;
  const byName = new Map(meta.fields.map((f) => [f.fieldname, f]));
  const titleField = meta.title_field && meta.title_field !== 'name' ? meta.title_field : undefined;

  const selected: FrappeDocField[] = [];
  const seen = new Set<string>();

  const push = (field?: FrappeDocField) => {
    if (!field) return;
    if (seen.has(field.fieldname)) return;
    if (field.hidden === 1 || UNSUPPORTED_LIST_FIELDTYPES.has(field.fieldtype)) return;
    seen.add(field.fieldname);
    selected.push(field);
  };

  if (titleField) push(byName.get(titleField));
  for (const name of options?.pinnedFields ?? []) {
    push(byName.get(name));
  }
  for (const f of meta.fields) {
    if (f.in_list_view === 1) push(f);
  }
  // Automatically surface Custom Fields added via Frappe UI / fixtures
  for (const f of meta.fields) {
    if (f.is_custom_field === 1) push(f);
  }

  return selected.slice(0, maxColumns);
}

export interface FormSection {
  title: string;
  fields: FrappeDocField[];
}

export function getEditableFormSections(
  meta: FrappeDocTypeMeta,
  options?: {
    mode: 'create' | 'edit';
    docstatus?: 0 | 1 | 2;
    includeCustomFields?: boolean;
  },
): FormSection[] {
  const mode = options?.mode ?? 'create';
  const docstatus = options?.docstatus ?? 0;
  const isSubmitted = mode === 'edit' && docstatus === 1;
  const includeCustom = options?.includeCustomFields ?? true;

  const sections: FormSection[] = [];
  let current: FormSection = { title: 'Thông tin chung', fields: [] };

  for (const f of meta.fields) {
    if (f.fieldtype === 'Section Break' || f.fieldtype === 'Tab Break') {
      if (current.fields.length > 0) sections.push(current);
      current = { title: getDisplaySectionLabel(f.label), fields: [] };
      continue;
    }
    if (LAYOUT_FIELDTYPES.has(f.fieldtype)) continue;
    if (f.hidden === 1 && !(includeCustom && f.is_custom_field === 1)) continue;
    if (!shouldIncludeFieldInForm(meta.name, f)) continue;

    // On create: show required fields, important fields, and custom fields cleanly; keep full form manageable
    if (mode === 'create' && f.read_only === 1 && f.reqd !== 1 && f.is_custom_field !== 1) continue;
    if (isSubmitted && f.read_only === 1 && f.allow_on_submit !== 1 && f.is_custom_field !== 1) continue;

    current.fields.push(f);
  }
  if (current.fields.length > 0) sections.push(current);

  return sections;
}

export function isFieldDisabled(field: FrappeDocField, mode: 'create' | 'edit', docstatus: 0 | 1 | 2): boolean {
  if (field.read_only === 1) return true;
  if (mode === 'edit' && docstatus === 1 && field.allow_on_submit !== 1) return true;
  if (mode === 'edit' && docstatus === 2) return true;
  return false;
}

export function toPrimitiveString(val: unknown): string {
  if (typeof val === 'string') return val;
  if (typeof val === 'number' || typeof val === 'boolean') return String(val);
  return '';
}

/** Evaluates simple Frappe `depends_on` expressions like `doc.is_existing_asset` or `eval:doc.paams_loai=='Cong_trinh'`. */
export function isFieldVisible(field: FrappeDocField, values: Record<string, unknown>): boolean {
  if (!field.depends_on) return true;
  const expr = field.depends_on.trim();
  const simpleTruthy = /^doc\.([a-zA-Z0-9_]+)$/.exec(expr);
  if (simpleTruthy) {
    return Boolean(values[simpleTruthy[1]]);
  }
  const eqMatch = /^eval:\s*doc\.([a-zA-Z0-9_]+)\s*===?\s*['"]([^'"]*)['"]\s*$/.exec(expr);
  if (eqMatch) {
    return toPrimitiveString(values[eqMatch[1]]) === eqMatch[2];
  }
  const neqMatch = /^eval:\s*doc\.([a-zA-Z0-9_]+)\s*!==?\s*['"]([^'"]*)['"]\s*$/.exec(expr);
  if (neqMatch) {
    return toPrimitiveString(values[neqMatch[1]]) !== neqMatch[2];
  }
  return true;
}

export function getStatusBadge(docstatus: number | undefined, status?: unknown): { label: string; tone: BadgeTone } {
  const text = typeof status === 'string' && status.trim() ? status.trim() : undefined;
  const displayText = text ? getDisplayOptionLabel(text) : undefined;
  if (docstatus === 2 || text === 'Cancelled' || text === 'Scrapped') {
    return { label: displayText ?? 'Đã hủy', tone: 'crit' };
  }
  if (text === 'Overdue' || text === 'Quá hạn' || text === 'Trễ hạn' || text === 'Qua_Han' || text === 'Tre_Han') {
    return { label: displayText ?? 'Quá hạn', tone: 'crit' };
  }
  if (text === 'Draft' || docstatus === 0) {
    return { label: displayText ?? 'Dự thảo', tone: 'warn' };
  }
  if (text === 'Completed' || text === 'Submitted' || text === 'Active' || docstatus === 1) {
    return { label: displayText ?? 'Đã duyệt', tone: 'ok' };
  }
  if (text === 'In Maintenance' || text === 'Planned') {
    return { label: displayText ?? 'Đang bảo trì', tone: 'info' };
  }
  return { label: displayText ?? 'Đang mở', tone: 'neutral' };
}

export function formatDocFieldValue(value: unknown, field: FrappeDocField): string {
  if (value === null || value === undefined || value === '') return '';
  if (field.fieldtype === 'Check') return Number(value) ? 'Có' : 'Không';
  if (field.fieldtype === 'Currency') {
    const n = Number(value);
    return Number.isFinite(n) ? new Intl.NumberFormat('vi-VN').format(n) : toPrimitiveString(value);
  }
  const str = toPrimitiveString(value);
  if (field.fieldtype === 'Select') return getDisplayOptionLabel(str);
  return str;
}

const NUMERIC_FIELDTYPES = new Set(['Int', 'Float', 'Currency', 'Percent']);

/**
 * Normalizes a form value to the type Frappe expects so the backend never receives
 * strings like "0" for Check (truthy in Python) or numeric fields.
 */
export function coerceFieldValue(fieldtype: string, value: unknown): unknown {
  if (fieldtype === 'Check') {
    if (typeof value === 'string') return value === '1' || value.toLowerCase() === 'true' ? 1 : 0;
    return value ? 1 : 0;
  }
  if (NUMERIC_FIELDTYPES.has(fieldtype)) {
    if (value === '' || value === null || value === undefined) return 0;
    const n = typeof value === 'number' ? value : Number(typeof value === 'string' ? value.replace(/,/g, '') : NaN);
    return Number.isFinite(n) ? n : 0;
  }
  return value;
}
