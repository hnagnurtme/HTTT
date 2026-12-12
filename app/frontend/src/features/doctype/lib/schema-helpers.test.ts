import { describe, expect, it } from 'vitest';
import {
  coerceFieldValue,
  fromDatetimeLocalValue,
  hasStatusBadge,
  hasViolationFinding,
  isLeaseOverdue,
  isReadOnlyChildTable,
  toDatetimeLocalValue,
  getEditableFormSections,
  getStatusBadge,
  getVisibleListFields,
  isFieldVisible,
  parseSelectOptions,
  resolveFieldDefault,
} from './schema-helpers';
import type { FrappeDocTypeMeta } from '@/types/frappe.types';

const SAMPLE_META: FrappeDocTypeMeta = {
  name: 'Asset',
  title_field: 'asset_name',
  is_submittable: 1,
  fields: [
    { fieldname: 'asset_name', label: 'Asset Name', fieldtype: 'Data', reqd: 1, in_list_view: 1 },
    { fieldname: 'location', label: 'Location', fieldtype: 'Link', options: 'Location', reqd: 1, in_list_view: 1 },
    { fieldname: 'sec_1', label: 'Chi tiết', fieldtype: 'Section Break' },
    {
      fieldname: 'paams_muc_xuong_cap',
      label: 'Mức xuống cấp',
      fieldtype: 'Select',
      options: 'Tốt\nXuống cấp nhẹ\nXuống cấp nghiêm trọng',
      is_custom_field: 1,
      allow_on_submit: 1,
    },
    {
      fieldname: 'serial_no',
      label: 'Số Serial',
      fieldtype: 'Data',
      is_custom_field: 1,
      depends_on: "eval:doc.paams_loai=='Thiet_bi'",
    },
  ],
};

describe('schema-helpers', () => {
  it('automatically includes Custom Fields in visible list columns', () => {
    const cols = getVisibleListFields(SAMPLE_META);
    const names = cols.map((c) => c.fieldname);
    expect(names).toContain('asset_name');
    expect(names).toContain('location');
    expect(names).toContain('paams_muc_xuong_cap');
    expect(names).toContain('serial_no');
  });

  it('groups fields into sections and preserves allow_on_submit custom fields on submitted docs', () => {
    const sections = getEditableFormSections(SAMPLE_META, { mode: 'edit', docstatus: 1 });
    expect(sections).toHaveLength(2);
    expect(sections[1].title).toBe('Chi tiết');
    expect(sections[1].fields.map((f) => f.fieldname)).toContain('paams_muc_xuong_cap');
  });

  it('evaluates Frappe depends_on expressions', () => {
    const serialField = SAMPLE_META.fields.find((f) => f.fieldname === 'serial_no')!;
    expect(isFieldVisible(serialField, { paams_loai: 'Cong_trinh' })).toBe(false);
    expect(isFieldVisible(serialField, { paams_loai: 'Thiet_bi' })).toBe(true);
  });

  it('parses newline-separated Select options and status badges', () => {
    expect(parseSelectOptions('A\nB\n')).toEqual(['A', 'B']);
    expect(getStatusBadge(1, 'Submitted').tone).toBe('ok');
    expect(getStatusBadge(0, 'Draft').tone).toBe('warn');
    expect(getStatusBadge(2, 'Cancelled').tone).toBe('crit');
  });
});

describe('coerceFieldValue', () => {
  it('turns "0"/"1" strings of Check fields into 0/1', () => {
    expect(coerceFieldValue('Check', '0')).toBe(0);
    expect(coerceFieldValue('Check', '1')).toBe(1);
    expect(coerceFieldValue('Check', true)).toBe(1);
    expect(coerceFieldValue('Check', false)).toBe(0);
  });
  it('turns numeric strings into numbers and empty into 0', () => {
    expect(coerceFieldValue('Currency', '20000000')).toBe(20000000);
    expect(coerceFieldValue('Int', '')).toBe(0);
    expect(coerceFieldValue('Float', 'abc')).toBe(0);
  });
  it('leaves other field types untouched', () => {
    expect(coerceFieldValue('Data', '0')).toBe('0');
  });
});

describe('resolveFieldDefault', () => {
  it('resolves __user to the signed-in user id', () => {
    expect(resolveFieldDefault('__user', 'csvc@nam-phuoc.local')).toBe('csvc@nam-phuoc.local');
    expect(resolveFieldDefault('__user', undefined)).toBe('');
  });
  it('resolves Today to an ISO date and passes other values through', () => {
    expect(resolveFieldDefault('Today')).toMatch(/^\d{4}-\d{2}-\d{2}$/);
    expect(resolveFieldDefault('Cao')).toBe('Cao');
  });
});

describe('coerceChildRows', () => {
  it('coerces cells by child field type and tolerates non-array input', async () => {
    const { coerceChildRows } = await import('./schema-helpers');
    const fields = [
      { fieldname: 'gia', fieldtype: 'Currency' },
      { fieldname: 'ok', fieldtype: 'Check' },
    ] as import('@/types/frappe.types').FrappeDocField[];
    expect(coerceChildRows(fields, [{ gia: '1,500', ok: true, name: 'x' }])).toEqual([{ gia: 1500, ok: 1, name: 'x' }]);
    expect(coerceChildRows(fields, undefined)).toEqual([]);
  });
});

describe('isImmutableLogDoctype', () => {
  it('flags audit and AI footprint logs only', async () => {
    const { isImmutableLogDoctype } = await import('./schema-helpers');
    expect(isImmutableLogDoctype('PAAMS Audit Log')).toBe(true);
    expect(isImmutableLogDoctype('PAAMS AI Footprint')).toBe(true);
    expect(isImmutableLogDoctype('PAAMS Land Lease')).toBe(false);
  });
});

describe('getStatusBadge: workflow_state (P3-1) and non-submittable (P3-8)', () => {
  it('prefers workflow_state over docstatus', () => {
    expect(getStatusBadge(1, undefined, { workflowState: 'Hiệu lực' })).toEqual({ label: 'Hiệu lực', tone: 'ok' });
    expect(getStatusBadge(0, undefined, { workflowState: 'Chờ duyệt ký' }).tone).toBe('warn');
    expect(getStatusBadge(0, undefined, { workflowState: 'Chờ duyệt thanh lý' }).tone).toBe('warn');
    expect(getStatusBadge(0, undefined, { workflowState: 'Chờ Lãnh đạo duyệt' }).tone).toBe('warn');
    expect(getStatusBadge(0, undefined, { workflowState: 'Dự thảo' }).tone).toBe('neutral');
    expect(getStatusBadge(1, undefined, { workflowState: 'Hết hạn' }).tone).toBe('warn');
    expect(getStatusBadge(1, undefined, { workflowState: 'Thanh lý' }).tone).toBe('crit');
    expect(getStatusBadge(1, undefined, { workflowState: 'Lưu trữ' }).tone).toBe('off');
    expect(getStatusBadge(1, undefined, { workflowState: 'Đã duyệt' }).tone).toBe('ok');
  });

  it('keeps docstatus behaviour without workflow_state', () => {
    expect(getStatusBadge(0).label).toBe('Dự thảo');
    expect(getStatusBadge(1).label).toBe('Đã duyệt');
  });

  it('does not call a non-submittable record a draft', () => {
    const info = getStatusBadge(0, undefined, { isSubmittable: false });
    expect(info.label).not.toBe('Dự thảo');
  });

  it('hasStatusBadge: only submittable or status/workflow_state doctypes', () => {
    const base = { name: 'X', fields: [] } as FrappeDocTypeMeta;
    expect(hasStatusBadge(base)).toBe(false);
    expect(hasStatusBadge({ ...base, is_submittable: 1 })).toBe(true);
    expect(
      hasStatusBadge({ ...base, fields: [{ fieldname: 'workflow_state', label: 'S', fieldtype: 'Link' }] }),
    ).toBe(true);
  });
});

describe('isLeaseOverdue (P2-4)', () => {
  const lease = 'PAAMS Land Lease';
  it('flags Hiệu lực leases past ngay_het_han', () => {
    expect(isLeaseOverdue(lease, { workflow_state: 'Hiệu lực', ngay_het_han: '2026-01-01' }, '2026-12-13')).toBe(true);
  });
  it('does not flag future, other states or other doctypes', () => {
    expect(isLeaseOverdue(lease, { workflow_state: 'Hiệu lực', ngay_het_han: '2027-01-01' }, '2026-12-13')).toBe(false);
    expect(isLeaseOverdue(lease, { workflow_state: 'Hiệu lực', ngay_het_han: '2026-12-13' }, '2026-12-13')).toBe(false);
    expect(isLeaseOverdue(lease, { workflow_state: 'Thanh lý', ngay_het_han: '2026-01-01' }, '2026-12-13')).toBe(false);
    expect(isLeaseOverdue('Asset', { workflow_state: 'Hiệu lực', ngay_het_han: '2026-01-01' }, '2026-12-13')).toBe(false);
  });
});

describe('Datetime and violation helpers', () => {
  it('converts Frappe datetimes for datetime-local inputs and back', () => {
    expect(toDatetimeLocalValue('2026-12-08 12:42:00.123456')).toBe('2026-12-08T12:42:00');
    expect(fromDatetimeLocalValue('2026-12-08T12:42')).toBe('2026-12-08 12:42:00');
    expect(coerceFieldValue('Datetime', '2026-12-08T12:42')).toBe('2026-12-08 12:42:00');
    expect(coerceFieldValue('Datetime', '2026-12-08 12:42:00.5')).toBe('2026-12-08 12:42:00.5');
    expect(toDatetimeLocalValue('')).toBe('');
  });
  it("resolves the 'Now' default", () => {
    expect(String(resolveFieldDefault('Now'))).toMatch(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/);
  });
  it('hasViolationFinding ignores Khong/empty', () => {
    expect(hasViolationFinding('Lan_Chiem')).toBe(true);
    expect(hasViolationFinding('Khong')).toBe(false);
    expect(hasViolationFinding('')).toBe(false);
    expect(hasViolationFinding(undefined)).toBe(false);
  });
});

describe('isReadOnlyChildTable (P2-7)', () => {
  it('User.roles is view-only', () => {
    expect(isReadOnlyChildTable('User', 'roles')).toBe(true);
    expect(isReadOnlyChildTable('PAAMS Land Parcel', 'roles')).toBe(false);
  });
});
