import { describe, expect, it } from 'vitest';
import { buildLocationTree, flattenLocationTree, groupNames, locationLevelLabel } from './locations-tree';

const L = (name: string, parent?: string) => ({ name, location_name: name, parent_location: parent ?? null });
const data = [L('Nam Phước'), L('Thôn 1', 'Nam Phước'), L('Thôn 2', 'Nam Phước'), L('Duy Xuyên'), L('Thôn A', 'Duy Xuyên')];

describe('locations tree', () => {
  const roots = buildLocationTree(data);

  it('dựng Xã -> Thôn', () => {
    expect(roots.map((r) => r.item.name)).toEqual(['Nam Phước', 'Duy Xuyên']);
    expect(roots[0].children.map((c) => c.item.name)).toEqual(['Thôn 1', 'Thôn 2']);
  });

  it('thu gọn chỉ hiện gốc, mở rộng hiện con kèm depth', () => {
    expect(flattenLocationTree(roots, new Set()).map((r) => r.item.name)).toEqual(['Nam Phước', 'Duy Xuyên']);
    const rows = flattenLocationTree(roots, new Set(['Nam Phước']));
    expect(rows.map((r) => [r.item.name, r.depth])).toEqual([['Nam Phước', 0], ['Thôn 1', 1], ['Thôn 2', 1], ['Duy Xuyên', 0]]);
    expect(rows[0]).toMatchObject({ childCount: 2, leafCount: 2, isExpanded: true });
  });

  it('tìm kiếm giữ tổ tiên và tự mở nhánh', () => {
    expect(flattenLocationTree(roots, new Set(), 'thôn a').map((r) => r.item.name)).toEqual(['Duy Xuyên', 'Thôn A']);
  });

  it('cha không tồn tại thì thành gốc; nhãn cấp', () => {
    const r = buildLocationTree([L('Mồ côi', 'Không có')]);
    expect(r).toHaveLength(1);
    expect(locationLevelLabel({ depth: 0, childCount: 2 })).toBe('Xã / Phường / Đặc khu');
    expect(locationLevelLabel({ depth: 1, childCount: 0 })).toBe('Thôn / Khu vực');
  });

  it('groupNames liệt kê nút có con', () => {
    expect(groupNames(roots)).toEqual(['Nam Phước', 'Duy Xuyên']);
  });
});
