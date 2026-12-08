import { Bot, Building, Earth, Security, Task } from '@carbon/icons-react';
import { useAuth } from '@/hooks/useAuth';
import { Badge, Card, CardBody, CardHeader, DonutChart, KpiCard, KpiGrid, PageHeader } from '@/shared/ui';

export default function HomePage() {
  const { user, locationName } = useAuth();

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        description={`Đang đăng nhập với tài khoản ${user?.fullName ?? user?.id ?? ''} · Phạm vi: ${locationName}`}
        actions={<Badge tone="info">{user?.primaryRole ?? 'User'}</Badge>}
      />

      <KpiGrid>
        <KpiCard label="Quỹ đất công ích 5%" value="0" hint="Sẵn sàng kết nối Module M1 (Sprint 2)" icon={<Earth />} to="/land-parcels" />
        <KpiCard label="Công trình & Thiết bị" value="1" hint="Đã kiểm chứng trên PostgreSQL (Sprint 0)" icon={<Building />} to="/infra" />
        <KpiCard label="Việc rà soát cần xử lý" value="0" hint="Bộ máy quét D1.4 · D2.4 · D3.1 (Sprint 4)" icon={<Task />} to="/review-tasks" />
        <KpiCard label="Bản nhắc AI Agent" value="0" hint="AI Gateway + Fallback mẫu cố định (Sprint 5)" icon={<Bot />} to="/ai-assistant" />
      </KpiGrid>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader icon={<Earth />} title="Phân bổ hiện trạng quỹ đất (mẫu khởi tạo)" />
          <CardBody>
            <DonutChart
              label="Hiện trạng quỹ đất"
              centre="0 thửa"
              caption="Dữ liệu mẫu Sprint 2"
              segments={[
                { label: 'Đất sạch chưa thuê', value: 0, tone: 'ok' },
                { label: 'Đang cho thuê', value: 0, tone: 'info' },
                { label: 'Cần xác minh / Lấn chiếm', value: 0, tone: 'warn' },
              ]}
            />
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={<Security />} title="Quyền truy cập phiên hiện tại (Frappe RBAC)" />
          <CardBody className="flex flex-col gap-3">
            <div className="text-body text-foreground-secondary">
              Danh sách Role được gán từ Frappe cho tài khoản <span className="font-mono font-medium text-foreground">{user?.id}</span>:
            </div>
            <div className="flex flex-wrap gap-2">
              {(user?.roles ?? []).map((role) => (
                <Badge key={role} variant="label" tone="neutral">
                  {role}
                </Badge>
              ))}
            </div>
            <div className="mt-2 border-t pt-3 text-caption text-muted-foreground">
              Các mục điều hướng ở Sidebar tự động lọc theo vai trò PAAMS và phạm vi địa bàn (User Permission) từ Backend Frappe.
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
