import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Building,
  Calendar,
  Currency,
  Earth,
  Security,
  Task,
  Tools,
} from '@carbon/icons-react';
import { ALL_LOCATIONS, frappeClient } from '@/api/frappe-client';
import { extractFrappeError } from '@/api/doctype.api';
import { getDisplayOptionLabel } from '@/features/doctype/lib/labels-vi';
import { useAuth } from '@/hooks/useAuth';
import {
  Alert,
  Badge,
  BarChart,
  Button,
  Card,
  CardBody,
  CardHeader,
  DonutChart,
  FactStrip,
  KpiCard,
  KpiGrid,
  PageHeader,
  type BadgeTone,
} from '@/shared/ui';

interface UrgentTaskItem {
  name: string;
  task_type: string;
  level: string;
  due_date: string;
  reference_doctype: string;
  reference_name: string;
  dia_ban?: string;
  notes?: string;
}

interface CampaignProgressItem {
  name: string;
  ky: string;
  dia_ban: string;
  trang_thai: string;
  ty_le_hoan_thanh: number;
  so_sai_lech: number;
}

interface DashboardSummary {
  land: {
    total_parcels: number;
    leased_parcels: number;
    vacant_parcels: number;
    encroached_parcels: number;
    converted_parcels: number;
    total_area_m2: number;
    remaining_area_m2: number;
    active_leases: number;
    expiry_buckets: {
      overdue: number;
      urgent_30: number;
      warning_60: number;
      notice_90: number;
      safe: number;
    };
    by_location: {
      location: string;
      leased: number;
      vacant: number;
      encroached: number;
      other: number;
    }[];
  };
  finance: {
    rent_paid: number;
    rent_unpaid: number;
    rent_overdue: number;
    rent_exempt: number;
    collection_rate_pct: number;
    maintenance_cost_total: number;
    violations_open: number;
    violations_escalated: number;
  };
  assets: {
    total_assets: number;
    infra_count: number;
    equip_count: number;
    infra_condition: {
      good: number;
      minor: number;
      severe: number;
    };
    maintenance_status: {
      planned: number;
      overdue: number;
      completed: number;
    };
    open_incidents: number;
  };
  review: {
    open_tasks: number;
    urgent_tasks: number;
    active_campaigns: number;
    recent_digests: number;
    documents_count: number;
    urgent_queue: UrgentTaskItem[];
    latest_campaigns: CampaignProgressItem[];
    latest_digest: {
      name: string;
      ngay_gui: string;
      source: string;
      model: string;
      nguoi_nhan: string;
    } | null;
  };
}

function formatMillionsVnd(amount: number): string {
  if (amount <= 0) return '0 đ';
  if (amount >= 1_000_000_000) return `${(amount / 1_000_000_000).toFixed(2)} tỷ`;
  if (amount >= 1_000_000) return `${(amount / 1_000_000).toFixed(1)} tr`;
  return `${new Intl.NumberFormat('vi-VN').format(Math.round(amount))} đ`;
}

function formatAreaHa(m2: number): string {
  if (m2 <= 0) return '0 m²';
  if (m2 >= 10_000) return `${(m2 / 10_000).toFixed(2)} ha`;
  return `${new Intl.NumberFormat('vi-VN').format(Math.round(m2))} m²`;
}

function levelTone(level: string): BadgeTone {
  if (level === 'Qua_Han' || level === 'Tre_Han') return 'crit';
  if (level === 'Khan_Cap' || level === 'Canh_Bao') return 'warn';
  return 'info';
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
  const encroachedParcels = data?.land.encroached_parcels ?? 0;
  const urgentTasks = data?.review.urgent_tasks ?? 0;
  const severeInfra = data?.assets.infra_condition.severe ?? 0;
  const overdueMaint = data?.assets.maintenance_status.overdue ?? 0;
  const rentPaid = data?.finance.rent_paid ?? 0;
  const rentUnpaid = data?.finance.rent_unpaid ?? 0;
  const rentOverdue = data?.finance.rent_overdue ?? 0;
  const rentExempt = data?.finance.rent_exempt ?? 0;
  const collectionRate = data?.finance.collection_rate_pct ?? 0;

  const byLocationBars = (data?.land.by_location ?? []).map((loc) => ({
    label: loc.location,
    values: {
      leased: loc.leased,
      vacant: loc.vacant,
      encroached: loc.encroached,
    },
  }));

  const expiry = data?.land.expiry_buckets ?? { overdue: 0, urgent_30: 0, warning_60: 0, notice_90: 0, safe: 0 };
  const expiryBars = [
    { label: 'Quá hạn', values: { count: expiry.overdue } },
    { label: '≤ 30 ngày', values: { count: expiry.urgent_30 } },
    { label: '≤ 60 ngày', values: { count: expiry.warning_60 } },
    { label: '≤ 90 ngày', values: { count: expiry.notice_90 } },
    { label: '> 90 ngày', values: { count: expiry.safe } },
  ];

  const urgentQueue = data?.review.urgent_queue ?? [];
  const latestCampaigns = data?.review.latest_campaigns ?? [];
  const latestDigest = data?.review.latest_digest ?? null;

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        description={`Xin chào ${user?.fullName ?? user?.id ?? ''} · Phạm vi điều hành: ${locationName}`}
        actions={
          <div className="flex items-center gap-2">
            <Link to="/review-tasks">
              <Button variant="secondary" size="sm" icon={<Task size={15} />}>
                Việc cần xử lý ({data?.review.open_tasks ?? 0})
              </Button>
            </Link>
            <Link to="/ai-assistant">
              <Button variant="primary" size="sm" icon={<Bot size={15} />}>
                Bản nhắc AI
              </Button>
            </Link>
          </div>
        }
      />

      {summaryQuery.isError && !data ? (
        <Alert tone="danger" title="Không tải được số liệu điều hành">
          {extractFrappeError(summaryQuery.error)}
        </Alert>
      ) : null}

      {/* Tầng 1: 4 KPI cốt lõi phục vụ Ban Lãnh đạo UBND */}
      <KpiGrid>
        <KpiCard
          label="Quỹ đất công ích 5%"
          value={`${totalParcels} thửa`}
          hint={`${formatAreaHa(data?.land.remaining_area_m2 ?? 0)} còn quỹ · ${data?.land.active_leases ?? 0} HĐ hiệu lực`}
          icon={<Earth />}
          to="/land-parcels"
        />
        <KpiCard
          label="Thu tiền thuê đất (NSNN)"
          value={formatMillionsVnd(rentPaid)}
          hint={
            rentOverdue > 0
              ? `Đạt ${collectionRate}% · Quá hạn ${formatMillionsVnd(rentOverdue)}`
              : `Tỷ lệ thu đạt ${collectionRate}%`
          }
          icon={<Currency />}
          isAlert={rentOverdue > 0}
          to="/land-leases"
        />
        <KpiCard
          label="Hạ tầng & Bảo trì công cộng"
          value={`${data?.assets.total_assets ?? 0} tài sản`}
          hint={
            severeInfra > 0 || overdueMaint > 0
              ? `${severeInfra} xuống cấp nặng · ${overdueMaint} bảo trì trễ hạn`
              : `${data?.assets.infra_count ?? 0} công trình · ${data?.assets.equip_count ?? 0} thiết bị`
          }
          icon={<Building />}
          isAlert={severeInfra > 0 || overdueMaint > 0}
          to="/infra"
        />
        <KpiCard
          label="Cảnh báo & Rà soát tự động"
          value={String(data?.review.open_tasks ?? 0)}
          hint={
            urgentTasks > 0
              ? `${urgentTasks} việc khẩn cấp / quá hạn cần xử lý`
              : `${data?.review.active_campaigns ?? 0} đợt kiểm kê đang mở`
          }
          icon={<Task />}
          isAlert={urgentTasks > 0}
          to="/review-tasks"
        />
      </KpiGrid>

      {/* Tầng 2: Dải chỉ số điều hành nhanh (Governance Pulse) */}
      <FactStrip
        className="mb-0"
        facts={[
          { label: 'Tổng diện tích quỹ 5%', value: formatAreaHa(data?.land.total_area_m2 ?? 0) },
          {
            label: 'Thửa lấn chiếm / chưa trả',
            value: (
              <span className={encroachedParcels > 0 ? 'text-danger' : undefined}>
                {encroachedParcels} thửa
              </span>
            ),
          },
          {
            label: 'Công nợ thuê quá hạn',
            value: (
              <span className={rentOverdue > 0 ? 'text-danger' : undefined}>
                {formatMillionsVnd(rentOverdue)}
              </span>
            ),
          },
          { label: 'Chi phí bảo trì đã chi', value: formatMillionsVnd(data?.finance.maintenance_cost_total ?? 0) },
          {
            label: 'VPHC chuyển UBND Tỉnh',
            value: `${data?.finance.violations_escalated ?? 0} / ${data?.finance.violations_open ?? 0} hồ sơ`,
          },
          { label: 'Sự cố tài sản đang mở', value: `${data?.assets.open_incidents ?? 0} sự cố` },
        ]}
      />

      {/* Tầng 3: Biểu đồ phân tích trực quan (Quỹ đất theo địa bàn + Thu NSNN + Hạn hợp đồng) */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            icon={<Earth />}
            title="Phân bổ quỹ đất 5% theo địa bàn (Thôn / Tổ)"
            action={
              <Link to="/land-parcels">
                <Button variant="ghost" size="sm">
                  Xem danh mục <ArrowRight size={14} />
                </Button>
              </Link>
            }
          />
          <CardBody>
            <BarChart
              label="Phân bổ quỹ đất 5% theo địa bàn"
              unit="thửa"
              height={210}
              isLoading={summaryQuery.isLoading}
              bars={byLocationBars}
              series={[
                { id: 'leased', label: 'Đang cho thuê', tone: 'info' },
                { id: 'vacant', label: 'Đất sạch chưa thuê', tone: 'ok' },
                { id: 'encroached', label: 'Lấn chiếm / Quá hạn', tone: 'crit' },
              ]}
            />
          </CardBody>
        </Card>

        <Card>
          <CardHeader icon={<Currency />} title="Tiến độ thu tiền thuê đất (NSNN)" />
          <CardBody>
            <DonutChart
              label="Tiến độ thu tiền thuê đất nộp NSNN"
              centre={`${collectionRate}%`}
              caption="Tỷ lệ đã thu"
              isLoading={summaryQuery.isLoading}
              segments={[
                { label: 'Đã nộp NSNN', value: Math.round(rentPaid / 1_000_000), tone: 'ok' },
                { label: 'Chờ nộp', value: Math.round(rentUnpaid / 1_000_000), tone: 'info' },
                { label: 'Quá hạn nộp', value: Math.round(rentOverdue / 1_000_000), tone: 'crit' },
                { label: 'Miễn / Giảm', value: Math.round(rentExempt / 1_000_000), tone: 'neutral' },
              ]}
            />
          </CardBody>
        </Card>
      </div>

      {/* Tầng 4: Rà soát hạn hợp đồng & Tình trạng hạ tầng công cộng */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader
            icon={<Calendar />}
            title="Phân nhóm hạn hợp đồng thuê đất (Mốc 90 / 60 / 30 ngày)"
            action={
              <Link to="/land-leases">
                <Button variant="ghost" size="sm">
                  Chi tiết HĐ <ArrowRight size={14} />
                </Button>
              </Link>
            }
          />
          <CardBody>
            <BarChart
              label="Phân nhóm hạn hợp đồng cho thuê đất"
              unit="HĐ"
              height={190}
              isLoading={summaryQuery.isLoading}
              bars={expiryBars}
              series={[{ id: 'count', label: 'Số hợp đồng', tone: 'warn' }]}
              highlightIndex={expiry.overdue > 0 ? 0 : undefined}
            />
          </CardBody>
        </Card>

        <Card>
          <CardHeader
            icon={<Tools />}
            title="Tình trạng hạ tầng & Bảo trì định kỳ"
            action={
              <Link to="/maintenance-logs">
                <Button variant="ghost" size="sm">
                  Lịch bảo trì <ArrowRight size={14} />
                </Button>
              </Link>
            }
          />
          <CardBody>
            <DonutChart
              label="Mức độ xuống cấp công trình hạ tầng"
              centre={`${data?.assets.infra_count ?? 0} CT`}
              caption={`${overdueMaint} đợt trễ hạn`}
              isLoading={summaryQuery.isLoading}
              segments={[
                { label: 'Tốt', value: data?.assets.infra_condition.good ?? 0, tone: 'ok' },
                { label: 'Xuống cấp nhẹ', value: data?.assets.infra_condition.minor ?? 0, tone: 'warn' },
                { label: 'Xuống cấp nghiêm trọng', value: severeInfra, tone: 'crit' },
              ]}
            />
          </CardBody>
        </Card>
      </div>

      {/* Tầng 5: Trung tâm hành động — Hàng đợi khẩn cấp & Kiểm kê + AI Agent */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            icon={<Security />}
            title="Hàng đợi việc rà soát ưu tiên cần xử lý ngay"
            action={
              <Link to="/review-tasks">
                <Button variant="ghost" size="sm">
                  Mở tất cả <ArrowRight size={14} />
                </Button>
              </Link>
            }
          />
          <CardBody className="flex flex-col divide-y divide-border p-0">
            {urgentQueue.length === 0 ? (
              <div className="px-5 py-6 text-body text-muted-foreground">
                Không có việc rà soát tồn đọng trong địa bàn {locationName}.
              </div>
            ) : (
              urgentQueue.map((item) => (
                <div key={item.name} className="flex items-start justify-between gap-3 px-5 py-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge tone={levelTone(item.level)}>{getDisplayOptionLabel(item.level)}</Badge>
                      <span className="text-body font-medium text-foreground">
                        {getDisplayOptionLabel(item.task_type)}
                      </span>
                      <span className="font-mono text-caption text-muted-foreground">{item.reference_name}</span>
                    </div>
                    {item.notes && (
                      <p className="m-0 mt-1 line-clamp-1 text-caption text-foreground-secondary">{item.notes}</p>
                    )}
                  </div>
                  <div className="flex shrink-0 flex-col items-end gap-1 text-right">
                    <span className="text-caption font-medium text-foreground">Hạn: {item.due_date}</span>
                    {item.dia_ban && <span className="text-caption text-muted-foreground">{item.dia_ban}</span>}
                  </div>
                </div>
              ))
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader
            icon={<Bot />}
            title="Kiểm kê định kỳ & AI Agent"
            action={
              <Link to="/inventory-campaigns">
                <Button variant="ghost" size="sm">
                  Kiểm kê <ArrowRight size={14} />
                </Button>
              </Link>
            }
          />
          <CardBody className="flex flex-col gap-4">
            <div className="flex flex-col gap-2.5">
              <div className="text-caption font-semibold uppercase tracking-wide text-muted-foreground">
                Tiến độ đợt kiểm kê gần nhất
              </div>
              {latestCampaigns.length === 0 ? (
                <div className="text-caption text-muted-foreground">Chưa có đợt kiểm kê nào.</div>
              ) : (
                latestCampaigns.map((c) => (
                  <div key={c.name} className="flex flex-col gap-1 rounded-control border border-border p-2.5">
                    <div className="flex items-center justify-between gap-2 text-caption">
                      <span className="font-medium text-foreground">
                        {c.ky} · {c.dia_ban}
                      </span>
                      <span className="font-mono font-semibold text-foreground">{c.ty_le_hoan_thanh}%</span>
                    </div>
                    <div className="h-1.5 w-full overflow-hidden rounded-pill bg-muted">
                      <div
                        className="h-full rounded-pill bg-primary transition-all"
                        style={{ width: `${Math.min(100, Math.max(0, c.ty_le_hoan_thanh))}%` }}
                      />
                    </div>
                    <div className="flex items-center justify-between text-caption text-muted-foreground">
                      <span>{getDisplayOptionLabel(c.trang_thai)}</span>
                      <span>{c.so_sai_lech > 0 ? `${c.so_sai_lech} sai lệch` : 'Khớp toàn bộ'}</span>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="border-t pt-3">
              <div className="mb-1.5 text-caption font-semibold uppercase tracking-wide text-muted-foreground">
                Bản nhắc AI Agent mới nhất
              </div>
              {latestDigest ? (
                <div className="flex items-center justify-between gap-2 rounded-control border border-border bg-muted/40 p-2.5">
                  <div className="min-w-0">
                    <div className="truncate text-caption font-medium text-foreground">
                      {latestDigest.name} ({latestDigest.ngay_gui})
                    </div>
                    <div className="truncate text-caption text-muted-foreground">
                      Nguồn: {getDisplayOptionLabel(latestDigest.source)} · {data?.review.documents_count ?? 0} tài liệu số
                    </div>
                  </div>
                  <Link to="/ai-assistant">
                    <Button variant="secondary" size="sm">
                      Xem
                    </Button>
                  </Link>
                </div>
              ) : (
                <div className="text-caption text-muted-foreground">Chưa có bản nhắc AI nào.</div>
              )}
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
