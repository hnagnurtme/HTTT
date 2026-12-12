import { buildTree, type TreeNode } from '@/lib/tree';

export interface LocationNodeData {
  name: string;
  location_name: string;
  parent_location?: string | null;
  is_group?: number | boolean | null;
}

export interface FlatLocationRow<T extends LocationNodeData> {
  item: T;
  depth: number;
  childCount: number;
  /** Số thôn/khu vực lá nằm dưới nút này (0 với lá). */
  leafCount: number;
  isExpanded: boolean;
}

export const buildLocationTree = <T extends LocationNodeData>(items: T[]): TreeNode<T>[] =>
  buildTree(items, (l) => l.name, (l) => l.parent_location || null);

function countLeaves<T>(node: TreeNode<T>): number {
  return node.children.length === 0 ? 0 : node.children.reduce((n, c) => n + (c.children.length === 0 ? 1 : countLeaves(c)), 0);
}

/**
 * Làm phẳng cây thành danh sách dòng để vẽ. Khi có `query`, chỉ giữ nút khớp và tổ tiên của nó
 * (tự mở các nhánh đó); không có query thì tôn trọng `expanded`.
 */
export function flattenLocationTree<T extends LocationNodeData>(
  roots: TreeNode<T>[],
  expanded: ReadonlySet<string>,
  query = '',
): FlatLocationRow<T>[] {
  const q = query.trim().toLowerCase();
  const matches = (n: TreeNode<T>): boolean =>
    n.item.location_name.toLowerCase().includes(q) || n.item.name.toLowerCase().includes(q) || n.children.some(matches);
  const out: FlatLocationRow<T>[] = [];
  const walk = (nodes: TreeNode<T>[], depth: number) => {
    for (const node of nodes) {
      if (q && !matches(node)) continue;
      const isExpanded = q ? true : expanded.has(node.item.name);
      out.push({ item: node.item, depth, childCount: node.children.length, leafCount: countLeaves(node), isExpanded });
      if (isExpanded) walk(node.children, depth + 1);
    }
  };
  walk(roots, 0);
  return out;
}

/** Tên cấp theo vị trí: nút gốc/nhóm là đơn vị hành chính (Xã), nút lá là Thôn/Khu vực. */
export function locationLevelLabel(row: { depth: number; childCount: number }): string {
  if (row.childCount === 0) return row.depth === 0 ? 'Địa bàn độc lập' : 'Thôn / Khu vực';
  return row.depth === 0 ? 'Xã / Phường / Đặc khu' : 'Nhóm địa bàn';
}

/** Mọi nút có con, để "Mở tất cả". */
export function groupNames<T extends LocationNodeData>(roots: TreeNode<T>[]): string[] {
  const out: string[] = [];
  const walk = (nodes: TreeNode<T>[]) => {
    for (const n of nodes) {
      if (n.children.length) out.push(n.item.name);
      walk(n.children);
    }
  };
  walk(roots);
  return out;
}
