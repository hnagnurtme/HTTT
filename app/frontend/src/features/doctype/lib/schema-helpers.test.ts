import { describe, expect, it } from 'vitest';
import {
  coerceFieldValue,
  getEditableFormSections,
  getStatusBadge,
  getVisibleListFields,
  isFieldVisible,
  parseSelectOptions,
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
