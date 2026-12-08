import { useQuery } from '@tanstack/react-query';
import { Bot, Building, Earth, Security, Task } from '@carbon/icons-react';
import { ALL_LOCATIONS, frappeClient } from '@/api/frappe-client';
import { extractFrappeError } from '@/api/doctype.api';
import { useAuth } from '@/hooks/useAuth';
import { Alert, Badge, Card, CardBody, CardHeader, DonutChart, KpiCard, KpiGrid, PageHeader } from '@/shared/ui';

interface DashboardSummary {
  land: {
    total_parcels: number;
    leased_parcels: number;
    vacant_parcels: number;
    active_leases: number;
  };
  assets: {
    total_assets: number;
    infra_count: number;
    equip_count: number;
  };
  review: {
    open_tasks: number;
    urgent_tasks: number;
    active_campaigns: number;
    recent_digests: number;
    documents_count: number;
  };
}

export default function HomePage() {
  const { user, locationId, locationName } = useAuth();
  const activeLoc = locationId && locationId !== ALL_LOCATIONS ? locationId : undefined;

  const summaryQuery = useQuery({
    queryKey: ['paams-dashboard-summary', activeLoc ?? 'all'],
    queryFn: async () => {
      const res = await frappeClient.get<{ message: DashboardSummary }>(
        '/api/method/paams.paams_core.api.get_dashboard_summary',
        { params: activeLoc ? { location: activeLoc } : undefined },
      );
      return res.data.message;
    },
  });

  const data = summaryQuery.data;
  const totalParcels = data?.land.total_parcels ?? 0;
  const leasedParcels = data?.land.leased_parcels ?? 0;
  const vacantParcels = data?.land.vacant_parcels ?? 0;
  const otherParcels = Math.max(0, totalParcels - leasedParcels - vacantParcels);
  const urgentTasks = data?.review.urgent_tasks ?? 0;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        description={`Đang đăng nhập với tài khoản ${user?.fullName ?? user?.id ?? ''} · Phạm vi: ${locationName}`}
        actions={<Badge tone="info">{user?.primaryRole ?? 'User'}</Badge>}
      />

      {summaryQuery.isError && !data ? (
        <Alert tone="danger" title="Không tải được số liệu tổng quan">
          {extractFrappeError(summaryQuery.error)}
        </Alert>
      ) : null}

      <KpiGrid>
        <KpiCard
          label="Quỹ đất công ích 5%"
          value={String(totalParcels)}
          hint={`${data?.land.active_leases ?? 0} hợp đồng đang hiệu lực`}
          icon={<Earth />}
          to="/land-parcels"
        />
        <KpiCard
          label="Công trình & Thiết bị"
          value={String(data?.assets.total_assets ?? 0)}
          hint={`${data?.assets.infra_count ?? 0} công trình · ${data?.assets.equip_count ?? 0} thiết bị`}
          icon={<Building />}
          to="/infra"
        />
        <KpiCard
          label="Việc rà soát cần xử lý"
          value={String(data?.review.open_tasks ?? 0)}
          hint={urgentTasks > 0 ? `${urgentTasks} việc khẩn cấp / quá hạn` : `${data?.review.active_campaigns ?? 0} đợt kiểm kê đang mở`}
          icon={<Task />}
          isAlert={urgentTasks > 0}
          to="/review-tasks"
        />
        <KpiCard
          label="Bản nhắc AI Agent"
          value={String(data?.review.recent_digests ?? 0)}
          hint={`${data?.review.documents_count ?? 0} tài liệu số hóa lưu trữ`}
          icon={<Bot />}
          to="/ai-assistant"
        />
      </KpiGrid>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader icon={<Earth />} title="Phân bổ hiện trạng quỹ đất 5%" />
          <CardBody>
            <DonutChart
              label="Hiện trạng quỹ đất"
              centre={`${totalParcels} thửa`}
              caption={locationName}
              isLoading={summaryQuery.isLoading}
              segments={[
                { label: 'Đất sạch chưa thuê', value: vacantParcels, tone: 'ok' },
                { label: 'Đang cho thuê', value: leasedParcels, tone: 'info' },
                { label: 'Khác / Lấn chiếm / Chuyển đổi', value: otherParcels, tone: 'warn' },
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
