import { useEffect, useMemo, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import {
  Add,
  Close,
  Earth,
  Edit,
  FitToScreen,
  Grid,
  List,
  Location,
  Search,
  TrashCan,
  View,
} from '@carbon/icons-react';
import { extractFrappeError } from '@/api/doctype.api';
import { ALL_LOCATIONS } from '@/api/frappe-client';
import {
  gisApi,
  type LandTypeSummaryItem,
  type MapLandParcelRecord,
  type MapLocationRecord,
} from '@/api/gis.api';
import { DocTypeFormModal } from '@/features/doctype/components/DocTypeFormModal';
import { useDocMutations, useDocTypeMeta } from '@/features/doctype/hooks/useDocType';
import { getDisplayOptionLabel } from '@/features/doctype/lib/labels-vi';
import { useAuth } from '@/hooks/useAuth';
import { notify } from '@/lib/notify';
import {
  DEFAULT_VN_CENTER,
  DEFAULT_VN_ZOOM,
  computeGeoAreaM2,
  extractBounds,
  getAvailableBasemaps,
  getLandTypeColor,
  getParcelStatusColor,
  parseFrappeGeolocation,
  readCssToken,
  type BasemapId,
} from '@/shared/map';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardBody,
  CardHeader,
  Chip,
  ChipGroup,
  DataTable,
  EmptyState,
  FactStrip,
  IconButton,
  Input,
  KpiCard,
  KpiGrid,
  PageHeader,
  RowActions,
  Segmented,
  TableToolbar,
  TextCell,
  tableStateOf,
  type TableColumn,
} from '@/shared/ui';

type ViewMode = 'map' | 'types' | 'table';
type ColorByMode = 'land_type' | 'status';

const LAND_TYPE_OPTIONS = ['Đất trồng lúa', 'Đất nông nghiệp khác', 'Đất nuôi trồng thủy sản'] as const;

function ParcelDetailPanel({
  parcelName,
  onClose,
  onEdit,
}: {
  parcelName: string;
  onClose: () => void;
  onEdit: (name: string) => void;
}) {
  const detailQuery = useQuery({
    queryKey: ['land-parcel-detail', parcelName],
    queryFn: () => gisApi.getLandParcelDetail(parcelName),
  });

  const detail = detailQuery.data;
  const parcel = detail?.parcel;

  return (
    <Card className="h-fit">
      <CardHeader
        icon={<Location size={18} aria-hidden />}
        title={parcel ? `Tờ ${parcel.to_ban_do} · Thửa ${parcel.so_thua}` : parcelName}
        description={parcel ? `${parcel.name} · ${parcel.dia_ban}` : 'Đang tải hồ sơ thửa đất...'}
        actions={
          <div className="flex items-center gap-1">
            <Button size="sm" variant="default" onClick={() => onEdit(parcelName)}>
              <Edit size={15} aria-hidden />
              Sửa / Vẽ ranh
            </Button>
            <IconButton label="Đóng chi tiết" size="sm" onClick={onClose}>
              <Close size={15} />
            </IconButton>
          </div>
        }
      />
      <CardBody className="flex flex-col gap-4">
        {detailQuery.isLoading ? (
          <p className="text-caption text-muted-foreground">Đang tải thông tin chi tiết thửa đất...</p>
        ) : detailQuery.isError ? (
          <Alert tone="danger" title="Không tải được chi tiết thửa đất">
            {extractFrappeError(detailQuery.error)}
          </Alert>
        ) : parcel ? (
          <>
            <div className="flex flex-wrap gap-1.5">
              <Badge variant="label" tone={getLandTypeColor(parcel.loai_dat).tone}>
                {parcel.loai_dat}
              </Badge>
              <Badge variant="status" tone={getParcelStatusColor(parcel.physical_status, parcel.legal_status).tone}>
                {getParcelStatusColor(parcel.physical_status, parcel.legal_status).label}
              </Badge>
              {Boolean(parcel.is_rice_land) && (
                <Badge variant="label" tone="ok">
                  Đất chuyên trồng lúa
                </Badge>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2.5">
              <div className="rounded-control border border-border bg-muted px-3 py-2.5">
                <div className="text-caption text-muted-foreground">Diện tích gốc</div>
                <div className="mt-0.5 text-subheading font-semibold tabular-nums text-foreground">
                  {Number(parcel.dien_tich || 0).toLocaleString('vi-VN')} m²
                </div>
              </div>
              <div className="rounded-control border border-border bg-muted px-3 py-2.5">
                <div className="text-caption text-muted-foreground">Diện tích còn lại</div>
                <div className="mt-0.5 text-subheading font-semibold tabular-nums text-foreground">
                  {Number(parcel.dien_tich_con_lai ?? parcel.dien_tich ?? 0).toLocaleString('vi-VN')} m²
                </div>
              </div>
              <div className="rounded-control border border-border bg-muted px-3 py-2.5">
                <div className="text-caption text-muted-foreground">Pháp lý</div>
                <div className="mt-0.5 text-label font-semibold text-foreground">
                  {getDisplayOptionLabel(parcel.legal_status)}
                </div>
              </div>
              <div className="rounded-control border border-border bg-muted px-3 py-2.5">
                <div className="text-caption text-muted-foreground">Đường bao bản đồ</div>
                <div className="mt-0.5 text-label font-semibold tabular-nums text-foreground">
                  {parseFrappeGeolocation(parcel.geolocation)
                    ? `${computeGeoAreaM2(parseFrappeGeolocation(parcel.geolocation)).toLocaleString('vi-VN')} m²`
                    : 'Chưa vẽ'}
                </div>
              </div>
            </div>

            {parcel.vi_tri_mo_ta && (
              <div className="rounded-control border border-border bg-muted p-2.5 text-caption text-foreground">
                <span className="font-medium">Vị trí / Tứ cận:</span> {parcel.vi_tri_mo_ta}
              </div>
            )}

            <div className="flex flex-col gap-2 border-t pt-3">
              <h4 className="m-0 text-label font-semibold text-foreground">
                Hợp đồng thuê ({detail.leases.length})
              </h4>
              {detail.leases.length === 0 ? (
                <p className="m-0 text-caption text-muted-foreground">Chưa có hợp đồng cho thuê nào.</p>
              ) : (
                <div className="flex flex-col gap-1.5">
                  {detail.leases.slice(0, 3).map((lease) => (
                    <div
                      key={lease.name}
                      className="flex flex-col gap-0.5 rounded-control border border-border px-3 py-2 text-caption"
                    >
                      <span className="truncate font-medium text-foreground">
                        {lease.name} · {lease.ben_thue || '—'}
                      </span>
                      <span className="tabular-nums text-muted-foreground">
                        Thời hạn: {lease.ngay_bat_dau ?? '—'} → {lease.ngay_het_han ?? '—'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2 border-t pt-3 text-caption">
              <div className="rounded-control border border-border px-2.5 py-2">
                <div className="text-muted-foreground">Biến động hiện trạng</div>
                <div className="text-subheading font-semibold tabular-nums text-foreground">
                  {detail.status_changes.length}
                </div>
              </div>
              <div className="rounded-control border border-border px-2.5 py-2">
                <div className="text-muted-foreground">Kiểm tra thực địa</div>
                <div className="text-subheading font-semibold tabular-nums text-foreground">
                  {detail.inspections.length}
                </div>
              </div>
              <div className="rounded-control border border-border px-2.5 py-2">
                <div className="text-muted-foreground">Hồ sơ vi phạm VPHC</div>
                <div className="text-subheading font-semibold tabular-nums text-foreground">
                  {detail.violations.length}
                </div>
              </div>
              <div className="rounded-control border border-border px-2.5 py-2">
                <div className="text-muted-foreground">Phiên đấu giá</div>
                <div className="text-subheading font-semibold tabular-nums text-foreground">
                  {detail.auctions.length}
                </div>
              </div>
            </div>
          </>
        ) : null}
      </CardBody>
    </Card>
  );
}

function LandParcelMapCanvas({
  parcels,
  locations,
  colorBy,
  selectedParcelName,
  onSelectParcel,
}: {
  parcels: MapLandParcelRecord[];
  locations: MapLocationRecord[];
  colorBy: ColorByMode;
  selectedParcelName: string | null;
  onSelectParcel: (name: string) => void;
}) {
  const basemaps = useMemo(() => getAvailableBasemaps(), []);
  const [basemapId, setBasemapId] = useState<BasemapId>('satellite');
  const [showLocations, setShowLocations] = useState(true);

  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const locGroupRef = useRef<L.FeatureGroup | null>(null);
  const parcelGroupRef = useRef<L.FeatureGroup | null>(null);
  const hasAutoFittedRef = useRef(false);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const map = L.map(el, { center: DEFAULT_VN_CENTER, zoom: DEFAULT_VN_ZOOM });
    mapRef.current = map;

    const initial = basemaps[0];
    if (initial) {
      tileRef.current = L.tileLayer(initial.url, {
        attribution: initial.attribution,
        maxZoom: initial.maxZoom,
      }).addTo(map);
    }

    locGroupRef.current = L.featureGroup().addTo(map);
    parcelGroupRef.current = L.featureGroup().addTo(map);

    const timer = window.setTimeout(() => map.invalidateSize(), 120);
    return () => {
      window.clearTimeout(timer);
      map.remove();
      mapRef.current = null;
      tileRef.current = null;
      locGroupRef.current = null;
      parcelGroupRef.current = null;
      hasAutoFittedRef.current = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const cfg = basemaps.find((b) => b.id === basemapId) ?? basemaps[0];
    if (!cfg) return;
    if (tileRef.current) map.removeLayer(tileRef.current);
    tileRef.current = L.tileLayer(cfg.url, { attribution: cfg.attribution, maxZoom: cfg.maxZoom }).addTo(map);
  }, [basemapId, basemaps]);

  // Render Location boundary overlay
  useEffect(() => {
    const group = locGroupRef.current;
    if (!group) return;
    group.clearLayers();
    if (!showLocations) return;

    const borderColor = readCssToken('--foreground', 'var(--foreground)');
    for (const loc of locations) {
      const fc = parseFrappeGeolocation(loc.location);
      if (!fc) continue;
      const geoLayer = L.geoJSON(fc, {
        interactive: false,
        style: {
          color: borderColor,
          fillOpacity: 0,
          weight: loc.is_group ? 2 : 1.5,
          dashArray: '6 5',
          opacity: 0.7,
        },
      });
      geoLayer.addTo(group);
    }
  }, [locations, showLocations]);

  // Render Land Parcel polygons
  useEffect(() => {
    const map = mapRef.current;
    const group = parcelGroupRef.current;
    if (!map || !group) return;
    group.clearLayers();

    const allBounds: L.LatLngBounds[] = [];

    for (const p of parcels) {
      const fc = parseFrappeGeolocation(p.geolocation);
      if (!fc) continue;

      const colorSpec =
        colorBy === 'land_type'
          ? getLandTypeColor(p.loai_dat)
          : getParcelStatusColor(p.physical_status, p.legal_status);
      const isSelected = p.name === selectedParcelName;

      const geoLayer = L.geoJSON(fc, {
        style: {
          color: colorSpec.stroke,
          fillColor: colorSpec.fill,
          fillOpacity: isSelected ? 0.62 : 0.36,
          weight: isSelected ? 3.5 : 2,
        },
      });

      geoLayer.bindTooltip(
        `Tờ ${p.to_ban_do} · Thửa ${p.so_thua} (${p.dia_ban}) — ${p.loai_dat} · ${Number(p.dien_tich || 0).toLocaleString('vi-VN')} m²`,
        { sticky: true },
      );

      geoLayer.on('click', () => onSelectParcel(p.name));
      geoLayer.addTo(group);

      const b = extractBounds(fc);
      if (b) allBounds.push(L.latLngBounds(b[0], b[1]));
    }

    if (allBounds.length > 0 && !hasAutoFittedRef.current) {
      const combined = allBounds.reduce(
        (acc, item) => acc.extend(item),
        L.latLngBounds(allBounds[0].getSouthWest(), allBounds[0].getNorthEast()),
      );
      map.fitBounds(combined, { padding: [24, 24], maxZoom: 17 });
      hasAutoFittedRef.current = true;
    }
  }, [parcels, colorBy, selectedParcelName, onSelectParcel]);

  const handleFitAll = () => {
    const map = mapRef.current;
    const group = parcelGroupRef.current;
    if (!map || !group) return;
    const b = group.getBounds();
    if (b.isValid()) map.fitBounds(b, { padding: [24, 24], maxZoom: 17 });
    else map.setView(DEFAULT_VN_CENTER, DEFAULT_VN_ZOOM);
  };

  const legendItems = useMemo(() => {
    if (colorBy === 'land_type') {
      return LAND_TYPE_OPTIONS.map((lt) => {
        const spec = getLandTypeColor(lt);
        const count = parcels.filter((p) => p.loai_dat === lt).length;
        return { key: lt, label: spec.label, tone: spec.tone, count };
      });
    }
    const groups = [
      { key: 'Leased', label: 'Đang cho thuê', tone: 'ok' as const, fn: (p: MapLandParcelRecord) => p.physical_status === 'Leased' && p.legal_status !== 'Converted_Public_Facility' },
      { key: 'Vacant_Clean', label: 'Đất trống sạch', tone: 'info' as const, fn: (p: MapLandParcelRecord) => p.physical_status === 'Vacant_Clean' && p.legal_status !== 'Converted_Public_Facility' },
      { key: 'Encroached', label: 'Lấn chiếm', tone: 'crit' as const, fn: (p: MapLandParcelRecord) => p.physical_status === 'Encroached_Pre2014' || p.physical_status === 'Encroached_Post2014' },
      { key: 'Expired', label: 'Hết hạn chưa trả', tone: 'warn' as const, fn: (p: MapLandParcelRecord) => p.physical_status === 'Expired_Unreturned' },
      { key: 'Converted', label: 'Chuyển công trình công cộng', tone: 'maint' as const, fn: (p: MapLandParcelRecord) => p.legal_status === 'Converted_Public_Facility' },
    ];
    return groups.map((g) => ({ key: g.key, label: g.label, tone: g.tone, count: parcels.filter(g.fn).length }));
  }, [colorBy, parcels]);

  return (
    <Card>
      <CardHeader
        icon={<Earth size={18} aria-hidden />}
        title="Bản đồ thửa đất công ích 5%"
        description="Bấm vào từng đường bao thửa đất trên bản đồ để xem hồ sơ tổng hợp hoặc chỉnh sửa ranh giới."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Segmented
              label="Chọn lớp nền bản đồ"
              value={basemapId}
              onChange={(v) => setBasemapId(v)}
              options={basemaps.map((b) => ({ value: b.id, label: b.label }))}
            />
            <Button
              size="sm"
              variant={showLocations ? 'default' : 'ghost'}
              onClick={() => setShowLocations((prev) => !prev)}
            >
              {showLocations ? 'Ẩn ranh địa bàn' : 'Hiện ranh địa bàn'}
            </Button>
            <Button size="sm" variant="default" onClick={handleFitAll}>
              <FitToScreen size={15} aria-hidden />
              Canh khung
            </Button>
          </div>
        }
      />
      <CardBody className="flex flex-col gap-3 p-3">
        <div
          ref={containerRef}
          className="relative z-0 isolate w-full overflow-hidden rounded-control border border-border bg-muted"
          style={{ height: 540 }}
        />
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-caption font-medium text-muted-foreground">Chú giải:</span>
          {legendItems.map((item) => (
            <Badge key={item.key} variant="status" tone={item.tone}>
              {item.label} ({item.count})
            </Badge>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}

export function LandParcelsPage() {
  const qc = useQueryClient();
  const { locationId } = useAuth();
  const activeLoc = locationId && locationId !== ALL_LOCATIONS ? locationId : undefined;

  const [viewMode, setViewMode] = useState<ViewMode>('map');
  const [colorBy, setColorBy] = useState<ColorByMode>('land_type');
  const [selectedLandType, setSelectedLandType] = useState<string>('ALL');
  const [selectedStatus, setSelectedStatus] = useState<string>('ALL');
  const [searchText, setSearchText] = useState('');
  const [selectedParcelName, setSelectedParcelName] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingDocName, setEditingDocName] = useState<string | null>(null);

  const metaQuery = useDocTypeMeta('PAAMS Land Parcel');
  const mapQuery = useQuery({
    queryKey: ['land-parcel-map', activeLoc ?? 'ALL'],
    queryFn: () => gisApi.getLandParcelMapData(activeLoc ? { location: activeLoc } : undefined),
  });

  const { deleteMutation } = useDocMutations('PAAMS Land Parcel');

  const allParcels = useMemo(() => mapQuery.data?.parcels ?? [], [mapQuery.data?.parcels]);
  const locations = useMemo(() => mapQuery.data?.locations ?? [], [mapQuery.data?.locations]);
  const byLandType = useMemo(() => mapQuery.data?.by_land_type ?? [], [mapQuery.data?.by_land_type]);
  const summary = mapQuery.data?.summary;

  const filteredParcels = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    return allParcels.filter((p) => {
      if (selectedLandType !== 'ALL' && p.loai_dat !== selectedLandType) return false;
      if (selectedStatus === 'VACANT' && p.physical_status !== 'Vacant_Clean') return false;
      if (selectedStatus === 'LEASED' && p.physical_status !== 'Leased') return false;
      if (
        selectedStatus === 'ISSUE' &&
        !['Encroached_Pre2014', 'Encroached_Post2014', 'Expired_Unreturned'].includes(p.physical_status)
      ) {
        return false;
      }
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        String(p.to_ban_do).toLowerCase().includes(q) ||
        String(p.so_thua).toLowerCase().includes(q) ||
        (p.dia_ban ?? '').toLowerCase().includes(q) ||
        (p.loai_dat ?? '').toLowerCase().includes(q)
      );
    });
  }, [allParcels, selectedLandType, selectedStatus, searchText]);

  const openEditModal = (name: string | null) => {
    setEditingDocName(name);
    setModalOpen(true);
  };

  const columns: TableColumn<MapLandParcelRecord>[] = [
    {
      id: 'identity',
      header: 'Tờ / Thửa',
      kind: 'identity',
      sticky: true,
      cell: (row) => (
        <div className="flex flex-col">
          <Button variant="link" size="sm" onClick={() => setSelectedParcelName(row.name)}>
            Tờ {row.to_ban_do} · Thửa {row.so_thua}
          </Button>
          <span className="text-caption text-muted-foreground">{row.name}</span>
        </div>
      ),
    },
    {
      id: 'dia_ban',
      header: 'Địa bàn',
      cell: (row) => <TextCell value={row.dia_ban} />,
    },
    {
      id: 'loai_dat',
      header: 'Loại đất',
      cell: (row) => (
        <Badge variant="label" tone={getLandTypeColor(row.loai_dat).tone}>
          {row.loai_dat}
        </Badge>
      ),
    },
    {
      id: 'dien_tich',
      header: 'Diện tích (m²)',
      kind: 'number',
      cell: (row) => (
        <span className="tabular-nums font-medium text-foreground">
          {Number(row.dien_tich || 0).toLocaleString('vi-VN')}
        </span>
      ),
    },
    {
      id: 'physical_status',
      header: 'Hiện trạng',
      cell: (row) => {
        const st = getParcelStatusColor(row.physical_status, row.legal_status);
        return (
          <Badge variant="status" tone={st.tone}>
            {st.label}
          </Badge>
        );
      },
    },
    {
      id: 'gis',
      header: 'Đường bao',
      cell: (row) => {
        const fc = parseFrappeGeolocation(row.geolocation);
        return fc ? (
          <Badge variant="status" tone="ok">
            Đã vẽ
          </Badge>
        ) : (
          <Badge variant="status" tone="neutral">
            Chưa vẽ
          </Badge>
        );
      },
    },
    {
      id: 'actions',
      header: 'Thao tác',
      kind: 'actions',
      sticky: true,
      cell: (row) => (
        <RowActions
          actions={[
            {
              label: 'Xem hồ sơ thửa đất',
              icon: View,
              onClick: () => setSelectedParcelName(row.name),
            },
            {
              label: 'Sửa & vẽ đường bao',
              icon: Edit,
              onClick: () => openEditModal(row.name),
            },
            {
              label: 'Xóa thửa đất',
              icon: TrashCan,
              tone: 'danger',
              confirm: {
                title: `Xóa thửa đất ${row.name}?`,
                description: 'Thao tác này không thể hoàn tác.',
                confirmLabel: 'Xóa',
              },
              onClick: () =>
                deleteMutation.mutate(row.name, {
                  onSuccess: () => {
                    notify.success(`Đã xóa thửa đất ${row.name}.`);
                    void qc.invalidateQueries({ queryKey: ['land-parcel-map'] });
                  },
                  onError: (err) => notify.error(extractFrappeError(err)),
                }),
            },
          ]}
        />
      ),
    },
  ];

  const tableState = tableStateOf({
    isPending: mapQuery.isPending,
    isFetching: mapQuery.isFetching,
    isError: mapQuery.isError,
    hasData: Boolean(mapQuery.data),
    rowCount: filteredParcels.length,
    hasFilters: Boolean(searchText.trim() || selectedLandType !== 'ALL' || selectedStatus !== 'ALL'),
  });

  const mappedPct =
    summary && summary.total_parcels > 0
      ? Math.round((summary.mapped_parcels / summary.total_parcels) * 100)
      : 0;

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        description="Quản lý danh mục thửa đất công ích 5%, trực quan hóa đường bao ranh giới trên bản đồ vệ tinh và phân loại theo mẫu đất."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Segmented
              label="Chế độ xem thửa đất"
              value={viewMode}
              onChange={(v) => setViewMode(v)}
              options={[
                {
                  value: 'map',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <Earth size={15} aria-hidden />
                      Bản đồ thửa đất
                    </span>
                  ),
                },
                {
                  value: 'types',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <Grid size={15} aria-hidden />
                      Theo loại đất
                    </span>
                  ),
                },
                {
                  value: 'table',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <List size={15} aria-hidden />
                      Danh sách
                    </span>
                  ),
                },
              ]}
            />
            <Button variant="primary" onClick={() => openEditModal(null)}>
              <Add size={16} aria-hidden />
              Thêm thửa đất
            </Button>
          </div>
        }
      />

      <KpiGrid className="md:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="Tổng số thửa đất 5%"
          value={summary?.total_parcels ?? allParcels.length}
          hint={`Đang hiển thị ${filteredParcels.length} thửa theo bộ lọc`}
          icon={<Location size={18} aria-hidden />}
        />
        <KpiCard
          label="Tổng diện tích quỹ đất"
          value={`${(summary?.total_area_m2 ?? 0).toLocaleString('vi-VN')} m²`}
          hint="Tổng diện tích pháp lý ban đầu"
          icon={<Grid size={18} aria-hidden />}
        />
        <KpiCard
          label="Diện tích quỹ 5% còn lại"
          value={`${(summary?.remaining_area_m2 ?? 0).toLocaleString('vi-VN')} m²`}
          hint="Sau trừ phần chuyển công trình công cộng"
          icon={<Earth size={18} aria-hidden />}
        />
        <KpiCard
          label="Đã vẽ ranh giới"
          value={`${summary?.mapped_parcels ?? 0} (${mappedPct}%)`}
          hint="Lưu chuẩn GeoJSON trên nền bản đồ"
          icon={<Edit size={18} aria-hidden />}
        />
      </KpiGrid>

      <Card>
        <CardBody className="flex flex-col gap-3 p-3.5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-60 flex-1">
              <Input
                icon={<Search size={15} aria-hidden />}
                placeholder="Tìm theo tờ bản đồ, số thửa, mã hồ sơ, địa bàn..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
              />
            </div>

            {viewMode === 'map' && (
              <div className="flex items-center gap-2">
                <span className="text-caption text-muted-foreground">Tô màu theo:</span>
                <Segmented
                  label="Chế độ tô màu bản đồ"
                  value={colorBy}
                  onChange={(v) => setColorBy(v)}
                  options={[
                    { value: 'land_type', label: 'Loại đất' },
                    { value: 'status', label: 'Hiện trạng' },
                  ]}
                />
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2">
            <ChipGroup label="Lọc theo loại đất">
              <Chip isActive={selectedLandType === 'ALL'} onClick={() => setSelectedLandType('ALL')}>
                Tất cả loại đất
              </Chip>
              {LAND_TYPE_OPTIONS.map((lt) => (
                <Chip key={lt} isActive={selectedLandType === lt} onClick={() => setSelectedLandType(lt)}>
                  {lt}
                </Chip>
              ))}
            </ChipGroup>

            <ChipGroup label="Lọc theo hiện trạng">
              <Chip isActive={selectedStatus === 'ALL'} onClick={() => setSelectedStatus('ALL')}>
                Mọi hiện trạng
              </Chip>
              <Chip isActive={selectedStatus === 'LEASED'} onClick={() => setSelectedStatus('LEASED')}>
                Đang cho thuê
              </Chip>
              <Chip isActive={selectedStatus === 'VACANT'} onClick={() => setSelectedStatus('VACANT')}>
                Đất trống sạch
              </Chip>
              <Chip isActive={selectedStatus === 'ISSUE'} onClick={() => setSelectedStatus('ISSUE')}>
                Lấn chiếm / Hết hạn
              </Chip>
            </ChipGroup>
          </div>
        </CardBody>
      </Card>

      {mapQuery.isError && (
        <Alert tone="danger" title="Không tải được dữ liệu bản đồ thửa đất">
          {extractFrappeError(mapQuery.error)}
        </Alert>
      )}

      {viewMode === 'map' && (
        <div className={selectedParcelName ? 'grid grid-cols-1 gap-4 xl:grid-cols-3' : 'flex flex-col gap-4'}>
          <div className={selectedParcelName ? 'xl:col-span-2' : ''}>
            <LandParcelMapCanvas
              parcels={filteredParcels}
              locations={locations}
              colorBy={colorBy}
              selectedParcelName={selectedParcelName}
              onSelectParcel={(name) => setSelectedParcelName(name)}
            />
          </div>
          {selectedParcelName && (
            <ParcelDetailPanel
              parcelName={selectedParcelName}
              onClose={() => setSelectedParcelName(null)}
              onEdit={(name) => openEditModal(name)}
            />
          )}
        </div>
      )}

      {viewMode === 'types' && (
        <div className="flex flex-col gap-4">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {byLandType.map((item: LandTypeSummaryItem) => {
              const colorSpec = getLandTypeColor(item.loai_dat);
              const isSelected = selectedLandType === item.loai_dat;
              return (
                <Card key={item.loai_dat} className={isSelected ? 'border-primary' : undefined}>
                  <CardHeader
                    icon={<Grid size={18} aria-hidden />}
                    title={item.loai_dat}
                    description={`${item.count} thửa · ${item.mapped_count} đã vẽ ranh giới`}
                    actions={
                      <Button
                        size="sm"
                        variant={isSelected ? 'primary' : 'default'}
                        onClick={() => setSelectedLandType(isSelected ? 'ALL' : item.loai_dat)}
                      >
                        {isSelected ? 'Đang lọc' : 'Lọc loại này'}
                      </Button>
                    }
                  />
                  <CardBody className="flex flex-col gap-3">
                    <FactStrip
                      facts={[
                        { label: 'Tổng diện tích', value: `${item.total_area_m2.toLocaleString('vi-VN')} m²` },
                        { label: 'Còn lại 5%', value: `${item.remaining_area_m2.toLocaleString('vi-VN')} m²` },
                      ]}
                    />
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant="status" tone={colorSpec.tone}>
                        Đang thuê: {item.leased}
                      </Badge>
                      <Badge variant="status" tone="info">
                        Trống sạch: {item.vacant}
                      </Badge>
                      {item.encroached > 0 && (
                        <Badge variant="status" tone="crit">
                          Lấn chiếm/Hết hạn: {item.encroached}
                        </Badge>
                      )}
                      {item.converted > 0 && (
                        <Badge variant="label" tone="neutral">
                          Chuyển đổi: {item.converted}
                        </Badge>
                      )}
                    </div>
                  </CardBody>
                </Card>
              );
            })}
          </div>

          <div className={selectedParcelName ? 'grid grid-cols-1 gap-4 xl:grid-cols-3' : 'flex flex-col gap-4'}>
            <Card className={selectedParcelName ? 'xl:col-span-2' : ''}>
              <TableToolbar />
              <DataTable
                label="Danh sách thửa đất theo loại đất"
                columns={columns}
                rows={filteredParcels}
                getRowId={(r) => r.name}
                state={tableState}
                onRetry={() => void mapQuery.refetch()}
                emptyState={
                  <EmptyState
                    isCompact
                    icon={Location}
                    title="Chưa có thửa đất phù hợp"
                    description="Thay đổi bộ lọc loại đất / hiện trạng hoặc thêm mới thửa đất."
                  />
                }
              />
            </Card>
            {selectedParcelName && (
              <ParcelDetailPanel
                parcelName={selectedParcelName}
                onClose={() => setSelectedParcelName(null)}
                onEdit={(name) => openEditModal(name)}
              />
            )}
          </div>
        </div>
      )}

      {viewMode === 'table' && (
        <div className={selectedParcelName ? 'grid grid-cols-1 gap-4 xl:grid-cols-3' : 'flex flex-col gap-4'}>
          <Card className={selectedParcelName ? 'xl:col-span-2' : ''}>
            <DataTable
              label="Danh sách thửa đất 5%"
              columns={columns}
              rows={filteredParcels}
              getRowId={(r) => r.name}
              state={tableState}
              onRetry={() => void mapQuery.refetch()}
              emptyState={
                <EmptyState
                  isCompact
                  icon={Location}
                  title="Chưa có thửa đất nào"
                  description="Bấm Thêm thửa đất để tạo mới và vẽ đường bao trên bản đồ."
                  action={
                    <Button variant="primary" onClick={() => openEditModal(null)}>
                      <Add size={16} aria-hidden />
                      Thêm thửa đất
                    </Button>
                  }
                />
              }
            />
          </Card>
          {selectedParcelName && (
            <ParcelDetailPanel
              parcelName={selectedParcelName}
              onClose={() => setSelectedParcelName(null)}
              onEdit={(name) => openEditModal(name)}
            />
          )}
        </div>
      )}

      {metaQuery.data && (
        <DocTypeFormModal
          meta={metaQuery.data}
          docName={editingDocName}
          open={modalOpen}
          onOpenChange={(nextOpen) => {
            setModalOpen(nextOpen);
            if (!nextOpen) {
              void qc.invalidateQueries({ queryKey: ['land-parcel-map'] });
              if (selectedParcelName) {
                void qc.invalidateQueries({ queryKey: ['land-parcel-detail', selectedParcelName] });
              }
            }
          }}
        />
      )}
    </div>
  );
}

export default LandParcelsPage;
