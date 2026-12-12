import {
  Bot,
  Building,
  Calendar,
  CheckboxChecked,
  Document,
  Earth,
  Home,
  IotPlatform,
  Location,
  Renew,
  Rule,
  Security,
  Settings,
  Task,
  Tools,
  UserMultiple,
} from '@carbon/icons-react';
import type { IconType } from '@/shared/ui/icon';
import type { PaamsRole } from '@/types/auth.types';

export const APP_NAME = 'PAAMS';

export interface NavItem {
  key: string;
  label: string;
  icon: IconType;
  /** Nếu đặt, chỉ hiện với user có ít nhất 1 role nằm trong danh sách (Admin/System Manager luôn thấy). */
  allowedRoles?: PaamsRole[];
}

export interface NavGroup {
  label: string;
  icon: IconType;
  /** Nhóm quản trị ghim xuống đáy sidebar. */
  isPinned?: boolean;
  allowedRoles?: PaamsRole[];
  items: NavItem[];
}

export const HOME_ITEM: NavItem = { key: '/home', icon: Home, label: 'Tổng quan' };

export const NAV_GROUPS: NavGroup[] = [
  {
    label: 'Quỹ đất 5%',
    icon: Earth,
    allowedRoles: ['PAAMS Land Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
    items: [
      { key: '/land-parcels', icon: Location, label: 'Hồ sơ thửa đất 5%' },
      { key: '/land-status', icon: Renew, label: 'Biến động hiện trạng' },
      { key: '/land-lessees', icon: UserMultiple, label: 'Người thuê đất' },
      { key: '/land-leases', icon: Document, label: 'Hợp đồng cho thuê' },
      { key: '/land-handovers', icon: CheckboxChecked, label: 'Biên bản bàn giao' },
      { key: '/land-auctions', icon: Rule, label: 'Đấu giá & Định giá' },
      { key: '/land-price-tables', icon: Rule, label: 'Bảng giá đất' },
      { key: '/land-k-factors', icon: Rule, label: 'Hệ số giá K' },
      { key: '/land-origin-reviews', icon: Document, label: 'Xác minh nguồn gốc' },
      { key: '/land-inspections', icon: CheckboxChecked, label: 'Kiểm tra đất lúa' },
      { key: '/land-recovery', icon: Renew, label: 'Thu hồi & Bồi thường' },
      { key: '/land-compliance', icon: Security, label: 'Xử phạt VPHC' },
    ],
  },
  {
    label: 'Tài sản công',
    icon: Building,
    allowedRoles: ['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
    items: [
      { key: '/infra', icon: Building, label: 'Hạ tầng công cộng' },
      {
        key: '/condition-assessments',
        icon: CheckboxChecked,
        label: 'Đánh giá xuống cấp',
        allowedRoles: ['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
      },
      { key: '/equipment', icon: IotPlatform, label: 'Thiết bị & Tem QR' },
      {
        key: '/asset-movements',
        icon: Renew,
        label: 'Điều chuyển thiết bị',
        allowedRoles: ['PAAMS Asset Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
      },
      {
        key: '/maintenance-plans',
        icon: Calendar,
        label: 'Kế hoạch bảo trì',
        allowedRoles: ['PAAMS Asset Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
      },
      {
        key: '/maintenance-logs',
        icon: Tools,
        label: 'Đợt bảo trì & Sự cố',
        allowedRoles: ['PAAMS Asset Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
      },
      {
        key: '/incidents',
        icon: Security,
        label: 'Báo cáo sự cố',
        allowedRoles: ['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader', 'PAAMS Admin', 'System Manager'],
      },
    ],
  },
  {
    label: 'Rà soát & AI',
    icon: Task,
    items: [
      { key: '/review-tasks', icon: CheckboxChecked, label: 'Việc cần xử lý' },
      { key: '/inventory-campaigns', icon: Calendar, label: 'Kiểm kê định kỳ' },
      { key: '/ai-chat', icon: Bot, label: 'Trợ lý hỏi đáp AI' },
      { key: '/ai-assistant', icon: Bot, label: 'AI Agent nhắc việc' },
      {
        key: '/ai-footprint',
        icon: Security,
        label: 'Dấu vết AI (Footprint)',
        allowedRoles: ['PAAMS Admin', 'PAAMS Leader', 'System Manager'],
      },
      { key: '/documents', icon: Document, label: 'Tài liệu số hóa' },
    ],
  },
  {
    label: 'Quản trị',
    icon: Settings,
    isPinned: true,
    // P2-6: Lãnh đạo xem Địa bàn, Chính sách pháp lý, Nhật ký kiểm toán ở chế độ chỉ đọc (quyền ghi do DocPerm/server quyết định);
    // Tham số và Người dùng vẫn chỉ dành cho Admin.
    allowedRoles: ['PAAMS Admin', 'PAAMS Leader', 'System Manager'],
    items: [
      { key: '/locations', icon: Location, label: 'Danh mục Địa bàn', allowedRoles: ['PAAMS Admin', 'PAAMS Leader', 'System Manager'] },
      { key: '/settings', icon: Settings, label: 'Tham số & Chính sách', allowedRoles: ['PAAMS Admin', 'System Manager'] },
      { key: '/legal-policies', icon: Rule, label: 'Chính sách pháp lý', allowedRoles: ['PAAMS Admin', 'PAAMS Leader', 'System Manager'] },
      { key: '/audit-logs', icon: Security, label: 'Nhật ký kiểm toán', allowedRoles: ['PAAMS Admin', 'PAAMS Leader', 'System Manager'] },
      { key: '/users', icon: UserMultiple, label: 'Người dùng & Phân quyền', allowedRoles: ['PAAMS Admin', 'System Manager'] },
    ],
  },
];

const NAV_INDEX = new Map([
  [HOME_ITEM.key, { group: undefined as string | undefined, ...HOME_ITEM }],
  ...NAV_GROUPS.flatMap((g) => g.items.map((i) => [i.key, { group: g.label, ...i }] as const)),
]);

export const navKeyOf = (pathname: string) =>
  [...NAV_INDEX.keys()].filter((k) => pathname === k || pathname.startsWith(`${k}/`)).sort((a, b) => b.length - a.length)[0];

export const navEntryOf = (pathname: string) => {
  const key = navKeyOf(pathname);
  return key ? NAV_INDEX.get(key) : undefined;
};
