
/** DocType nguồn của việc rà soát -> route danh sách đang hiển thị DocType đó (khớp AppRoutes). */
export const DOCTYPE_ROUTE: Record<string, string> = {
  'PAAMS Land Parcel': '/land-parcels',
  'PAAMS Land Status Change': '/land-status',
  'PAAMS Land Lease': '/land-leases',
  'PAAMS Land Auction': '/land-auctions',
  'PAAMS Land Violation': '/land-compliance',
  'PAAMS Land Recovery': '/land-recovery',
  'PAAMS Lessee': '/land-lessees',
  'PAAMS Land Origin Review': '/land-origin-reviews',
  'PAAMS Land Inspection': '/land-inspections',
  'PAAMS Lease Handover': '/land-handovers',
  'PAAMS Land Price Table': '/land-price-tables',
  'PAAMS Land Price K Factor': '/land-k-factors',
  Asset: '/infra',
  'Asset Maintenance': '/maintenance-plans',
  'Asset Maintenance Log': '/maintenance-logs',
  'PAAMS Incident': '/incidents',
  'PAAMS Condition Assessment': '/condition-assessments',
  'Asset Movement': '/asset-movements',
  'PAAMS Inventory Campaign': '/inventory-campaigns',
  'PAAMS Document': '/documents',
  Location: '/locations',
};

/**
 * Đường dẫn (trong HashRouter) tới hồ sơ gốc; trang đích đọc `?search=` nên chỉ còn đúng bản ghi.
 * Asset phân biệt hạ tầng/thiết bị bằng `paams_loai`. DocType lạ trả null (không có trang để mở).
 */
export function sourceRecordPath(refDoctype: unknown, refName: unknown, assetLoai?: string | null): string | null {
  if (typeof refDoctype !== 'string' || typeof refName !== 'string' || !refDoctype || !refName) return null;
  const base = refDoctype === 'Asset' ? (assetLoai === 'Thiet_bi' ? '/equipment' : '/infra') : DOCTYPE_ROUTE[refDoctype];
  if (!base) return null;
  return `${base}?search=${encodeURIComponent(refName)}`;
}

