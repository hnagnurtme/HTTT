export type PageSkeletonKind = 'list' | 'detail' | 'dashboard';

/** Which skeleton a path gets: `/home` the dashboard, `/section/:id` a detail page, the rest a list. */
export function skeletonKindOf(pathname: string): PageSkeletonKind {
  if (pathname === '/home') return 'dashboard';
  // Two segments is an entity page, except the ingestion and api-docs sections, which are lists.
  const parts = pathname.split('/').filter(Boolean);
  if (parts.length === 2 && !['ingestion', 'api-docs'].includes(parts[0])) return 'detail';
  return 'list';
}
