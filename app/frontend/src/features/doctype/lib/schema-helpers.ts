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

/** Bảng con do hệ thống sinh (nhật ký AI): không cho người dùng nhập tay. */
const NON_EDITABLE_CHILD_DOCTYPES = new Set(['PAAMS AI Digest Item', 'PAAMS AI Chat Message']);

export function isEditableChildTable(field: FrappeDocField): boolean {
  return field.fieldtype === 'Table' && Boolean(field.options) && !NON_EDITABLE_CHILD_DOCTYPES.has(field.options ?? '');
}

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
    if (LAYOUT_FIELDTYPES.has(f.fieldtype) && !isEditableChildTable(f)) continue;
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
  // Trạng thái phê duyệt chỉ đổi qua nút hành động workflow (backend kiểm quyền theo transition), không sửa tay.
  if (field.fieldname === 'workflow_state') return true;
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

/** Màu theo trạng thái workflow (Workflow State của Frappe). Khóa so khớp không dấu, không phân biệt hoa thường. */
const WORKFLOW_STATE_TONE: Record<string, BadgeTone> = {
  'hieu luc': 'ok',
  'da duyet': 'ok',
  'cho duyet ky': 'warn',
  'cho duyet thanh ly': 'warn',
  'cho lanh dao duyet': 'warn',
  'du thao': 'neutral',
  'het han': 'warn',
  'thanh ly': 'crit',
  'luu tru': 'off',
};

function foldVi(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/đ/g, 'd')
    .replace(/Đ/g, 'D')
    .toLowerCase()
    .trim();
}

export function getWorkflowStateTone(state: string): BadgeTone {
  const key = foldVi(state);
  const exact = WORKFLOW_STATE_TONE[key];
  if (exact) return exact;
  if (key.startsWith('cho ')) return 'warn';
  if (key.startsWith('tu choi') || key.startsWith('huy')) return 'crit';
  return 'neutral';
}

export interface StatusBadgeOptions {
  /** Giá trị `workflow_state` của bản ghi (ưu tiên cao nhất khi có). */
  workflowState?: unknown;
  /** DocType có `is_submittable`: chỉ khi đó `docstatus` mới có nghĩa "Dự thảo / Đã duyệt". Mặc định true. */
  isSubmittable?: boolean;
}

export function getStatusBadge(
  docstatus: number | undefined,
  status?: unknown,
  options?: StatusBadgeOptions,
): { label: string; tone: BadgeTone } {
  const wf = typeof options?.workflowState === 'string' ? options.workflowState.trim() : '';
  if (wf) {
    return { label: getDisplayOptionLabel(wf), tone: getWorkflowStateTone(wf) };
  }
  const submittable = options?.isSubmittable !== false;
  const text = typeof status === 'string' && status.trim() ? status.trim() : undefined;
  const displayText = text ? getDisplayOptionLabel(text) : undefined;
  if (docstatus === 2 || text === 'Cancelled' || text === 'Scrapped') {
    return { label: displayText ?? 'Đã hủy', tone: 'crit' };
  }
  if (text === 'Overdue' || text === 'Quá hạn' || text === 'Trễ hạn' || text === 'Qua_Han' || text === 'Tre_Han') {
    return { label: displayText ?? 'Quá hạn', tone: 'crit' };
  }
  if (text === 'Draft' || (submittable && docstatus === 0)) {
    return { label: displayText ?? 'Dự thảo', tone: 'warn' };
  }
  if (text === 'Completed' || text === 'Submitted' || text === 'Active' || (submittable && docstatus === 1)) {
    return { label: displayText ?? 'Đã duyệt', tone: 'ok' };
  }
  if (text === 'In Maintenance' || text === 'Planned') {
    return { label: displayText ?? 'Đang bảo trì', tone: 'info' };
  }
  return { label: displayText ?? 'Đang mở', tone: 'neutral' };
}

/** Có nên hiện huy hiệu trạng thái cho DocType này không (tránh "Dự thảo" trên User, Legal Policy, Audit Log). */
export function hasStatusBadge(meta: FrappeDocTypeMeta): boolean {
  return (
    meta.is_submittable === 1 ||
    meta.fields.some((f) => f.fieldname === 'status' || f.fieldname === 'workflow_state')
  );
}

export function hasWorkflowStateField(meta: FrappeDocTypeMeta | undefined): boolean {
  return Boolean(meta?.fields.some((f) => f.fieldname === 'workflow_state'));
}

/** Hợp đồng thuê đất đang "Hiệu lực" nhưng ngày hết hạn đã qua: chỉ HIỂN THỊ cờ, không đổi state (backend/scanner chỉ nhắc). */
export function isLeaseOverdue(
  doctype: string,
  row: { workflow_state?: unknown; ngay_het_han?: unknown },
  today: string = new Date().toISOString().slice(0, 10),
): boolean {
  if (doctype !== 'PAAMS Land Lease') return false;
  if (typeof row.workflow_state !== 'string' || foldVi(row.workflow_state) !== 'hieu luc') return false;
  const end = typeof row.ngay_het_han === 'string' ? row.ngay_het_han.slice(0, 10) : '';
  return /^\d{4}-\d{2}-\d{2}$/.test(end) && end < today;
}

/** Phiếu kiểm tra đất có phát hiện vi phạm thật (Select `phat_hien_vi_pham`, "Khong" hoặc rỗng = không vi phạm). */
export function hasViolationFinding(value: unknown): boolean {
  return typeof value === 'string' && value.trim() !== '' && value !== 'Khong';
}

/** Datetime của Frappe ("2026-12-08 12:42:00.123456") -> giá trị cho <input type="datetime-local"> ("2026-12-08T12:42:00"). */
export function toDatetimeLocalValue(value: unknown): string {
  if (typeof value !== 'string' || !value) return '';
  const m = /^(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2})(:\d{2})?/.exec(value.trim());
  if (!m) return value;
  return `${m[1]}T${m[2]}${m[3] ?? ':00'}`;
}

/** Ngược lại: gửi lên Frappe dạng "YYYY-MM-DD HH:mm:ss". */
export function fromDatetimeLocalValue(value: string): string {
  const m = /^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2})(:\d{2})?/.exec(value);
  return m ? `${m[1]} ${m[2]}${m[3] ?? ':00'}` : value;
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
/** Giữ các dòng bảng con có dữ liệu; ép kiểu từng ô theo meta của bảng con. */
export function coerceChildRows(childFields: FrappeDocField[], rows: unknown): Record<string, unknown>[] {
  if (!Array.isArray(rows)) return [];
  const byName = new Map(childFields.map((f) => [f.fieldname, f]));
  return rows.map((row) => {
    const out: Record<string, unknown> = {};
    for (const [key, val] of Object.entries(row as Record<string, unknown>)) {
      const f = byName.get(key);
      out[key] = f ? coerceFieldValue(f.fieldtype, val) : val;
    }
    return out;
  });
}

export function coerceFieldValue(fieldtype: string, value: unknown): unknown {
  if (fieldtype === 'Datetime' && typeof value === 'string') return fromDatetimeLocalValue(value);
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

/** Frappe dùng `__user` / `Today` làm giá trị mặc định đặc biệt; React phải tự giải mã. */
export function resolveFieldDefault(value: unknown, userId?: string): unknown {
  if (value === 'Today') return new Date().toISOString().slice(0, 10);
  if (value === '__user') return userId ?? '';
  if (value === 'Now') {
    const d = new Date();
    const pad = (n: number) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
  }
  return value;
}

/** Nhật ký bất biến (DB có trigger chặn UPDATE/DELETE): giao diện chỉ cho xem, không Tạo/Sửa/Xóa. */
const IMMUTABLE_LOG_DOCTYPES = new Set(['PAAMS Audit Log', 'PAAMS AI Footprint']);

export function isImmutableLogDoctype(doctype: string): boolean {
  return IMMUTABLE_LOG_DOCTYPES.has(doctype);
}

/** Bảng con chỉ xem trên giao diện (P2-7): vai trò của User gán qua Desk/Role Profile, không sửa tay ở đây. */
const READ_ONLY_CHILD_TABLES = new Set(['User.roles']);

export function isReadOnlyChildTable(doctype: string, fieldname: string): boolean {
  return READ_ONLY_CHILD_TABLES.has(`${doctype}.${fieldname}`);
}
