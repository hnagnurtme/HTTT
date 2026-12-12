import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { ENUM_LABEL_VI, getDisplayOptionLabel } from './labels-vi';

const PAAMS_ROOT = resolve(process.cwd(), '../paams/paams');

function collectJson(dir: string, out: string[] = []): string[] {
  for (const entry of readdirSync(dir)) {
    const full = join(dir, entry);
    if (statSync(full).isDirectory()) collectJson(full, out);
    else if (entry.endsWith('.json')) out.push(full);
  }
  return out;
}

interface SelectRef {
  file: string;
  fieldname: string;
  option: string;
}

function collectSelectOptions(): SelectRef[] {
  const refs: SelectRef[] = [];
  for (const file of collectJson(PAAMS_ROOT)) {
    let parsed: unknown;
    try {
      parsed = JSON.parse(readFileSync(file, 'utf8'));
    } catch {
      continue;
    }
    const items = Array.isArray(parsed) ? parsed : [parsed];
    for (const item of items as Record<string, unknown>[]) {
      const fields = (item.doctype === 'DocType' ? item.fields : item.fieldtype === 'Select' ? [item] : []) as
        | Record<string, unknown>[]
        | undefined;
      for (const f of fields ?? []) {
        if (f.fieldtype !== 'Select' || typeof f.options !== 'string') continue;
        for (const raw of f.options.split('\n')) {
          const option = raw.trim();
          if (option) refs.push({ file: file.replace(PAAMS_ROOT, ''), fieldname: String(f.fieldname), option });
        }
      }
    }
  }
  return refs;
}

/** Mã thô = chỉ chữ ASCII/số/gạch dưới (ví dụ `Khong_Thanh`, `Draft`); nhãn tiếng Việt đã có dấu hoặc là câu có khoảng trắng. */
const RAW_CODE = /^[A-Za-z0-9_]+$/;
/** Tiếng Anh chuẩn do Frappe quản, hiển thị trung tính được: chỉ cho phép khi không có `_`. */
const IGNORED = new Set<string>([]);

describe('labels-vi: Select option labels', () => {
  it('labels the auction failure reasons shown raw before (ly_do_khong_thanh)', () => {
    expect(getDisplayOptionLabel('Khong_Co_Nguoi_Hoac_1_Nguoi_DK')).not.toContain('_');
    expect(getDisplayOptionLabel('Chi_1_Nguoi_Du_Hoac_Tra_Gia')).not.toContain('_');
    expect(getDisplayOptionLabel('Rut_Gia_Hoac_Ly_Do_Khac')).not.toContain('_');
  });

  it('labels every parcel physical_status value', () => {
    for (const v of ['Vacant_Clean', 'Leased', 'Encroached_Pre2014', 'Encroached_Post2014', 'Expired_Unreturned']) {
      expect(ENUM_LABEL_VI[v], v).toBeTruthy();
    }
  });

  it.skipIf(!existsSync(PAAMS_ROOT))('has a Vietnamese label for every raw-code Select option in the app metadata', () => {
    const refs = collectSelectOptions();
    expect(refs.length).toBeGreaterThan(50);
    const missing = refs
      .filter((r) => RAW_CODE.test(r.option) && !IGNORED.has(r.option) && !(r.option in ENUM_LABEL_VI))
      .map((r) => `${r.file}:${r.fieldname} = ${r.option}`);
    expect([...new Set(missing)]).toEqual([]);
  });
});
