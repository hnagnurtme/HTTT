import { describe, expect, it } from 'vitest';
import { isUrgentLevel } from './levels';
import { sourceRecordPath } from './source-route';

describe('sourceRecordPath', () => {
  it('ánh xạ DocType nguồn sang route kèm ?search= đã mã hóa', () => {
    expect(sourceRecordPath('PAAMS Land Lease', 'HD-2026-0001')).toBe('/land-leases?search=HD-2026-0001');
    expect(sourceRecordPath('Asset Maintenance Log', 'ACC-AML-2026-00016')).toBe('/maintenance-logs?search=ACC-AML-2026-00016');
    expect(sourceRecordPath('PAAMS Lessee', 'A B/1')).toBe('/land-lessees?search=A%20B%2F1');
  });
  it('Asset đi theo paams_loai', () => {
    expect(sourceRecordPath('Asset', 'AST-1', 'Thiet_bi')).toBe('/equipment?search=AST-1');
    expect(sourceRecordPath('Asset', 'AST-2', 'Cong_trinh')).toBe('/infra?search=AST-2');
    expect(sourceRecordPath('Asset', 'AST-3')).toBe('/infra?search=AST-3');
  });
  it('null khi thiếu hoặc DocType chưa có trang', () => {
    expect(sourceRecordPath('Sales Invoice', 'X')).toBeNull();
    expect(sourceRecordPath('Asset', '')).toBeNull();
    expect(sourceRecordPath(undefined, 'X')).toBeNull();
  });
});

describe('isUrgentLevel', () => {
  it('nhận mức khẩn', () => {
    expect(isUrgentLevel('Tre_Han')).toBe(true);
    expect(isUrgentLevel('Thong_Bao')).toBe(false);
  });
});
