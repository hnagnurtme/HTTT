import { lazy, Suspense, type ReactNode } from 'react';
import { HashRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useAuth } from '@/hooks/useAuth';
import { Alert } from '@/shared/ui';
import type { PaamsRole } from '@/types/auth.types';

const AppLayout = lazy(() => import('@/layout/AppLayout').then(({ AppLayout }) => ({ default: AppLayout })));
const LoginPage = lazy(() => import('@/features/auth/pages/LoginPage'));
const HomePage = lazy(() => import('@/features/home/pages/HomePage'));
const DocTypeListPage = lazy(() =>
  import('@/features/doctype/components/DocTypeListPage').then(({ DocTypeListPage }) => ({ default: DocTypeListPage })),
);
const SingleDocTypePage = lazy(() =>
  import('@/features/doctype/components/SingleDocTypePage').then(({ SingleDocTypePage }) => ({ default: SingleDocTypePage })),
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
                  <DocTypeListPage
                    doctype="PAAMS Land Parcel"
                    title="Hồ sơ thửa đất 5%"
                    description="Quản lý danh mục thửa đất công ích 5%, trạng thái pháp lý và hiện trạng thực tế."
                    pinnedFields={['to_ban_do', 'so_thua', 'dia_ban', 'dien_tich', 'physical_status']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-status"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Land Status Change"
                    title="Biến động hiện trạng & Chuyển đổi công ích"
                    description="Ghi nhận biến động hiện trạng thửa đất có lý do/biên bản và chuyển đổi sang công trình công cộng."
                    pinnedFields={['thua_dat', 'dia_ban', 'ngay_bien_dong', 'hien_trang_cu', 'hien_trang_moi']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-leases"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Land Lease"
                    title="Hợp đồng cho thuê đất công ích"
                    description="Hợp đồng cho thuê đất công ích ≤ 10 năm, trả tiền hằng năm vào NSNN và vòng đời thanh lý."
                    pinnedFields={['thua_dat', 'ben_thue', 'ngay_bat_dau', 'ngay_het_han', 'gia_thue_nam']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-auctions"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Land Auction"
                    title="Đấu giá cho thuê đất công ích (Đ.56)"
                    description="Phương án đấu giá Điều 56, trần phí ≤ 10%, chặn < 2 người hợp lệ và xử lý bỏ cọc."
                    pinnedFields={['thua_dat', 'gia_khoi_diem', 'thoi_han_thue_nam', 'so_nguoi_hop_le', 'ket_qua_phien']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-compliance"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Land Violation"
                    title="Xử phạt VPHC & Thẩm quyền Xã / Phường ×2"
                    description="Xử phạt VPHC 4 nhóm vi phạm (73/2026/VBHN), tự nhân đôi Phường/Đặc khu cho Đ.8/10/13 và chuyển tỉnh vượt trần."
                    pinnedFields={['thua_dat', 'unit_type', 'nhom_vi_pham', 'muc_phat_de_xuat', 'tham_quyen']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/land-recovery"
              element={
                <RequireRole allowed={['PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Land Recovery"
                    title="Thu hồi đất & Bồi thường (NĐ 88)"
                    description="Thông báo thu hồi ≥ 60 ngày, khóa bồi thường về đất = 0 và tính chi phí đầu tư còn lại."
                    pinnedFields={['thua_dat', 'ngay_thong_bao', 'ngay_du_kien_thu_hoi', 'chi_phi_dau_tu_con_lai', 'tong_chi_tra']}
                    locationField="dia_ban"
                  />
                </RequireRole>
              }
            />

            {/* Module 2: Tài sản công (ERPNext Assets + Custom Fields PAAMS) */}
            <Route
              path="/infra"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="Asset"
                    title="Hạ tầng công cộng"
                    pinnedFields={['asset_name', 'asset_category', 'location', 'paams_muc_xuong_cap']}
                    baseFilters={[['paams_loai', '=', 'Cong_trinh']]}
                    createDefaults={{ paams_loai: 'Cong_trinh', is_existing_asset: 1, calculate_depreciation: 0 }}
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
                    title="Thiết bị, dụng cụ & Tem QR"
                    pinnedFields={['asset_name', 'asset_category', 'location', 'paams_serial_no', 'custodian']}
                    baseFilters={[['paams_loai', '=', 'Thiet_bi']]}
                    createDefaults={{ paams_loai: 'Thiet_bi', is_existing_asset: 1, calculate_depreciation: 0 }}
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
                    pinnedFields={['asset_name', 'asset_category', 'maintenance_team', 'paams_chi_phi_du_kien']}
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
                    title="Đợt bảo trì & Nghiệm thu"
                    pinnedFields={['asset_name', 'task_name', 'maintenance_status', 'due_date']}
                    locationField="__none__"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/incidents"
              element={
                <RequireRole allowed={['PAAMS Asset Officer', 'PAAMS Land Officer', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Incident"
                    title="Báo cáo & Xử lý sự cố"
                    description="Tiếp nhận sự cố hỏng hóc công trình/thiết bị và tự động sinh việc bảo trì đột xuất."
                    pinnedFields={['asset', 'location', 'muc_khan', 'ket_luan', 'ngay_bao']}
                    locationField="location"
                  />
                </RequireRole>
              }
            />

            {/* Module 3, 4, 5 */}
            <Route
              path="/review-tasks"
              element={
                <DocTypeListPage
                  doctype="PAAMS Review Task"
                  title="Việc cần xử lý (Rà soát tự động)"
                  description="Danh sách việc rà soát hạn hợp đồng (90/60/30/quá hạn), lịch bảo trì (≤ 15 ngày/trễ hạn) và kiểm kê định kỳ."
                  pinnedFields={['task_type', 'level', 'status', 'due_date', 'reference_name', 'assigned_to']}
                  locationField="dia_ban"
                />
              }
            />
            <Route
              path="/inventory-campaigns"
              element={
                <DocTypeListPage
                  doctype="PAAMS Inventory Campaign"
                  title="Đợt kiểm kê tài sản định kỳ"
                  description="Tự động lập đợt kiểm kê Quý/Năm gom cả Quỹ đất 5% + Hạ tầng + Thiết bị theo địa bàn."
                  pinnedFields={['ky', 'loai_ky', 'dia_ban', 'trang_thai', 'ty_le_hoan_thanh', 'so_sai_lech']}
                  locationField="dia_ban"
                />
              }
            />
            <Route
              path="/ai-assistant"
              element={
                <DocTypeListPage
                  doctype="PAAMS AI Digest"
                  title="AI Agent nhắc việc thông minh"
                  description="Bản nhắc gom việc & xếp ưu tiên qua AI Gateway che PII (tự động fallback mẫu cố định khi LLM lỗi)."
                  pinnedFields={['nguoi_nhan', 'ngay_gui', 'source', 'model', 'latency_ms']}
                  locationField="__none__"
                />
              }
            />
            <Route
              path="/ai-footprint"
              element={
                <RequireRole allowed={['PAAMS Admin', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS AI Footprint"
                    title="Dấu vết kiểm toán AI (AI Footprint)"
                    description="Nhật ký bất biến truy vết mọi tác vụ AI (Digest, Tiền kiểm 6 chốt, RAG), số PII đã che và SHA-256 đầu vào/đầu ra."
                    pinnedFields={['operation_type', 'status', 'source', 'pii_masked_count', 'latency_ms', 'event_time']}
                    locationField="__none__"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/documents"
              element={
                <DocTypeListPage
                  doctype="PAAMS Document"
                  title="Tài liệu số hóa & Toàn vẹn SHA-256"
                  description="Lưu trữ biên bản, hợp đồng, quyết định private gắn đa hồ sơ và kiểm tra mã băm SHA-256."
                  pinnedFields={['loai_tai_lieu', 'so_hieu', 'ngay_ban_hanh', 'dia_ban', 'integrity_status']}
                  locationField="dia_ban"
                />
              }
            />
            <Route
              path="/settings"
              element={
                <RequireRole allowed={['PAAMS Admin']}>
                  <SingleDocTypePage
                    doctype="PAAMS Settings"
                    title="Tham số vận hành PAAMS"
                    description="Cấu hình các ngưỡng rà soát hợp đồng, bảo trì, kiểm kê định kỳ và AI Gateway."
                  />
                </RequireRole>
              }
            />
            <Route
              path="/legal-policies"
              element={
                <RequireRole allowed={['PAAMS Admin', 'PAAMS Leader']}>
                  <DocTypeListPage
                    doctype="PAAMS Legal Policy"
                    title="Chính sách pháp lý theo hiệu lực"
                    description="Quản trị Legal Rule Versioning (2026 → 01/03/2027 → 01/07/2027) không cần sửa code."
                    pinnedFields={['policy_code', 'value', 'legal_ref', 'effective_from', 'is_active']}
                    locationField="__none__"
                  />
                </RequireRole>
              }
            />
            <Route
              path="/users"
              element={
                <RequireRole allowed={['PAAMS Admin']}>
                  <DocTypeListPage
                    doctype="User"
                    title="Người dùng & Phân quyền"
                    description="Quản trị tài khoản cán bộ, vai trò PAAMS và trạng thái kích hoạt."
                    pinnedFields={['email', 'full_name', 'enabled']}
                    locationField="__none__"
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
