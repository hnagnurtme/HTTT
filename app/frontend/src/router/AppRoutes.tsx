import { lazy, Suspense, type ReactNode } from 'react';
import { HashRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Alert } from '@/shared/ui';
import type { PaamsRole } from '@/types/auth.types';

const AppLayout = lazy(() => import('@/layout/AppLayout').then(({ AppLayout }) => ({ default: AppLayout })));
const LoginPage = lazy(() => import('@/features/auth/pages/LoginPage'));
const HomePage = lazy(() => import('@/features/home/pages/HomePage'));
const ModulePlaceholderPage = lazy(() => import('@/features/shared/ModulePlaceholderPage'));
const DocTypeListPage = lazy(() =>
  import('@/features/doctype/components/DocTypeListPage').then(({ DocTypeListPage }) => ({ default: DocTypeListPage })),
);

function RequireAuth({ children }: { children: ReactNode }) {
  const { user, isCheckingSession } = useAuth();
  const location = useLocation();
  if (isCheckingSession) {
    return <div className="min-h-dvh bg-card" aria-busy />;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return children;
}

function RequireRole({ allowed, children }: { allowed?: PaamsRole[]; children: ReactNode }) {
  const { hasAnyRole } = useAuth();
  if (!hasAnyRole(allowed)) {
    return (
      <Alert tone="danger" title="Không có quyền truy cập">
        Tài khoản hiện tại không có vai trò phù hợp để mở phân hệ này.
      </Alert>
    );
  }
  return children;
}

const fallback = <div className="min-h-dvh bg-card" aria-busy />;

export function AppRoutes() {
  return (
    <HashRouter>
      <Suspense fallback={fallback}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <RequireAuth>
                <AppLayout />
              </RequireAuth>
            }
          >
            <Route path="/home" element={<HomePage />} />

            {/* Module 1: Quỹ đất công ích 5% */}
            <Route
              path="/land-parcels"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <ModulePlaceholderPage
                    title="Hồ sơ thửa đất 5%"
                    moduleCode="M1 · PAAMS Land"
                    sprint="Sprint 2"
                    description="Quản lý danh mục thửa đất công ích 5%, trạng thái pháp lý và hiện trạng sử dụng."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-status"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <ModulePlaceholderPage
                    title="Biến động hiện trạng & Nguồn gốc"
                    moduleCode="M1 · PAAMS Land"
                    sprint="Sprint 2"
                    description="Ghi nhận biến động có lý do/biên bản, xác minh nguồn gốc trước 01/07/2014 và Asset Conversion."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-leases"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <ModulePlaceholderPage
                    title="Hợp đồng cho thuê đất công ích"
                    moduleCode="M1 · PAAMS Land"
                    sprint="Sprint 2"
                    description="Hợp đồng ≤ 10 năm, chu kỳ đơn giá CPI 5 năm, thu tiền NSNN và thanh lý."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-auctions"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <ModulePlaceholderPage
                    title="Đấu giá & Bảng giá đất"
                    moduleCode="M1 · PAAMS Land"
                    sprint="Phase 2"
                    description="Bảng giá đất + Hệ số K, phương án đấu giá Điều 56, chặn < 2 người hợp lệ và xử lý bỏ cọc."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-compliance"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <ModulePlaceholderPage
                    title="Thu hồi & Xử phạt VPHC"
                    moduleCode="M1 · PAAMS Land"
                    sprint="Phase 2"
                    description="Thu hồi bồi thường chi phí đầu tư (NĐ 88) và xử phạt VPHC Xã vs Phường ×2 (NĐ 123 & 281)."
                  />
                </RequireRole>
              }
            />

            {/* Module 2: Tài sản công (kết nối trực tiếp ERPNext Assets qua DocType metadata) */}
            <Route
              path="/infra"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="Asset"
                    title="Hạ tầng công cộng"
                    pinnedFields={['asset_name', 'asset_category', 'location']}
                    createDefaults={{ is_existing_asset: 1, calculate_depreciation: 0 }}
                  />
                </RequireRole>
              }
            />
            <Route
              path="/equipment"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="Asset"
                    title="Thiết bị, dụng cụ"
                    pinnedFields={['asset_name', 'asset_category', 'location', 'custodian']}
                    createDefaults={{ is_existing_asset: 1, calculate_depreciation: 0 }}
                  />
                </RequireRole>
              }
            />
            <Route
              path="/maintenance-plans"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="Asset Maintenance"
                    title="Kế hoạch bảo trì định kỳ"
                    pinnedFields={['asset_name', 'asset_category', 'maintenance_team']}
                    locationField="__none__"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/maintenance-logs"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="Asset Maintenance Log"
                    title="Đợt bảo trì & Sự cố"
                    pinnedFields={['asset_name', 'task_name', 'maintenance_status', 'due_date']}
                    locationField="__none__"
                  />
                </RequireRole>
              }
            />

            {/* Module 3, 4, 5 */}
            <Route
              path="/review-tasks"
              element={
                <ModulePlaceholderPage
                  title="Việc cần xử lý (Rà soát tự động)"
                  moduleCode="M3 · PAAMS Review (Lõi)"
                  sprint="Sprint 4"
                  description="Danh sách việc rà soát hạn hợp đồng (90/60/30/quá hạn) và lịch bảo trì (≤ 15 ngày/trễ hạn)."
                />
              }
            />
            <Route
              path="/inventory-campaigns"
              element={
                <ModulePlaceholderPage
                  title="Đợt kiểm kê tài sản định kỳ"
                  moduleCode="M3 · PAAMS Review (Lõi)"
                  sprint="Sprint 4"
                  description="Tự động lập đợt kiểm kê Quý/Năm gom cả Đất + Công trình + Thiết bị theo địa bàn."
                />
              }
            />
            <Route
              path="/ai-assistant"
              element={
                <ModulePlaceholderPage
                  title="AI Agent nhắc việc & Tiền kiểm"
                  moduleCode="M4 · PAAMS AI Agent"
                  sprint="Sprint 5"
                  description="Bản nhắc ưu tiên qua AI Gateway che PII (có mẫu cố định fallback) và tiền kiểm 6 chốt chặn."
                />
              }
            />
            <Route
              path="/documents"
              element={
                <ModulePlaceholderPage
                  title="Tài liệu số hóa & Toàn vẹn SHA-256"
                  moduleCode="M5 · PAAMS Core"
                  sprint="Sprint 6"
                  description="Lưu trữ biên bản, hợp đồng, quyết định gắn đa hồ sơ và kiểm tra toàn vẹn tệp."
                />
              }
            />
            <Route
              path="/settings"
              element={
                <RequireRole allowed={['PAAMS Admin']}>
                  <ModulePlaceholderPage
                    title="Tham số vận hành & Legal Policy"
                    moduleCode="M5 · PAAMS Governance"
                    sprint="Sprint 1 / Phase 2"
                    description="Cấu hình PAAMS Settings và bảng chính sách pháp lý theo hiệu lực PAAMS Legal Policy."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/users"
              element={
                <RequireRole allowed={['PAAMS Admin']}>
                  <ModulePlaceholderPage
                    title="Người dùng & Phân quyền địa bàn"
                    moduleCode="M5 · PAAMS Governance"
                    sprint="Sprint 6"
                    description="Quản trị tài khoản, Role PAAMS và phạm vi địa bàn Location."
                  />
                </RequireRole>
              }
            />
          </Route>
          <Route path="*" element={<Navigate to="/home" replace />} />
        </Routes>
      </Suspense>
    </HashRouter>
  );
}
