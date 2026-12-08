export interface TreeNode<T> { item: T; children: TreeNode<T>[] }

/**
 * Builds a tree from a flat list with `parentId`s; roots are the items whose parent is missing.
 * Sibling order is the input order. A node already placed on the current path is not visited
 * again, so a parent cycle (which the server never produces) cannot recurse forever.
 */
export function buildTree<T>(items: T[], getId: (t: T) => string, getParentId: (t: T) => string | null): TreeNode<T>[] {
  const ids = new Set(items.map(getId));
  const byParent = new Map<string | null, T[]>();
  for (const it of items) {
    const parent = getParentId(it);
    const key = parent && ids.has(parent) ? parent : null;
    const siblings = byParent.get(key);
    if (siblings) siblings.push(it);
    else byParent.set(key, [it]);
  }
  const build = (parent: string | null, path: Set<string>): TreeNode<T>[] =>
    (byParent.get(parent) ?? [])
      .filter((item) => !path.has(getId(item)))
      .map((item) => ({ item, children: build(getId(item), new Set(path).add(getId(item))) }));
  return build(null, new Set());
}
