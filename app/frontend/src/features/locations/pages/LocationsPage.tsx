import { useEffect, useMemo, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { Add, CloudDownload, Earth, Edit, FitToScreen, List, ListBulleted, Location, Search, TrashCan } from '@carbon/icons-react';
import { extractFrappeError } from '@/api/doctype.api';
import { gisApi, type MapLocationRecord } from '@/api/gis.api';
import { Checkbox } from '@/components/ui/checkbox';
import { LocationsTreeView } from '../LocationsTreeView';
import { DocTypeFormModal } from '@/features/doctype/components/DocTypeFormModal';
import { useDocList, useDocMutations, useDocTypeMeta } from '@/features/doctype/hooks/useDocType';
import { notify } from '@/lib/notify';
import {
  DEFAULT_VN_CENTER,
  DEFAULT_VN_ZOOM,
  computeGeoAreaM2,
  extractBounds,
  getAvailableBasemaps,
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
  DataTable,
  EmptyState,
  Input,
  KpiCard,
  KpiGrid,
  Modal,
  PageHeader,
  RowActions,
  Segmented,
  TableToolbar,
  TextCell,
  tableStateOf,
  type TableColumn,
} from '@/shared/ui';

function LocationsMapView({
  locations,
  onSelectLocation,
}: {
  locations: MapLocationRecord[];
  onSelectLocation: (name: string) => void;
}) {
  const basemaps = useMemo(() => getAvailableBasemaps(), []);
  const [basemapId, setBasemapId] = useState<BasemapId>('satellite');
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const layerGroupRef = useRef<L.FeatureGroup | null>(null);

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
    layerGroupRef.current = L.featureGroup().addTo(map);
    const t = window.setTimeout(() => map.invalidateSize(), 120);
    return () => {
      window.clearTimeout(t);
      map.remove();
      mapRef.current = null;
      tileRef.current = null;
      layerGroupRef.current = null;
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

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;
    group.clearLayers();

    const primaryColor = readCssToken('--primary', 'var(--primary)');
    const infoColor = readCssToken('--info-solid', 'var(--info-solid)');
    const allBounds: L.LatLngBounds[] = [];

    for (const loc of locations) {
      const fc = parseFrappeGeolocation(loc.location);
      if (!fc) continue;
      const color = loc.is_group ? primaryColor : infoColor;
      const areaM2 = computeGeoAreaM2(fc);
      const geoLayer = L.geoJSON(fc, {
        style: {
          color,
          fillColor: color,
          fillOpacity: loc.is_group ? 0.08 : 0.22,
          weight: loc.is_group ? 2.5 : 2,
          dashArray: loc.is_group ? '6 4' : undefined,
        },
      });
      geoLayer.bindTooltip(
        `${loc.location_name}${areaM2 > 0 ? ` (${areaM2.toLocaleString('vi-VN')} m²)` : ''}`,
        { sticky: true },
      );
      geoLayer.on('click', () => onSelectLocation(loc.name));
      geoLayer.addTo(group);
      const b = extractBounds(fc);
      if (b) allBounds.push(L.latLngBounds(b[0], b[1]));
    }

    if (allBounds.length > 0) {
      const combined = allBounds.reduce((acc, item) => acc.extend(item), L.latLngBounds(allBounds[0].getSouthWest(), allBounds[0].getNorthEast()));
      map.fitBounds(combined, { padding: [28, 28], maxZoom: 16 });
    }
  }, [locations, onSelectLocation]);

  const handleFitAll = () => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    if (!map || !group) return;
    const b = group.getBounds();
    if (b.isValid()) map.fitBounds(b, { padding: [28, 28], maxZoom: 16 });
    else map.setView(DEFAULT_VN_CENTER, DEFAULT_VN_ZOOM);
  };

  return (
    <Card>
      <CardHeader
        icon={<Earth size={18} aria-hidden />}
        title="Bản đồ ranh giới địa bàn"
        description="Bấm vào đường bao địa bàn để chỉnh sửa thông tin hoặc vẽ lại ranh giới GeoJSON."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Segmented
              label="Chọn lớp nền bản đồ"
              value={basemapId}
              onChange={(v) => setBasemapId(v)}
              options={basemaps.map((b) => ({ value: b.id, label: b.label }))}
            />
            <Button size="sm" variant="default" onClick={handleFitAll}>
              <FitToScreen size={15} aria-hidden />
              Toàn địa bàn
            </Button>
          </div>
        }
      />
      <CardBody className="p-3">
        <div
          ref={containerRef}
          className="relative z-0 isolate w-full overflow-hidden rounded-control border border-border bg-muted"
          style={{ height: 520 }}
        />
      </CardBody>
    </Card>
  );
}

function VnAdminSyncModal({
  open,
  onOpenChange,
  onSynced,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSynced: () => void;
}) {
  const [search, setSearch] = useState('');
  const [selectedCodes, setSelectedCodes] = useState<number[]>([]);
  const [includeWards, setIncludeWards] = useState(true);

  const provincesQuery = useQuery({
    queryKey: ['vn-admin-provinces'],
    queryFn: () => gisApi.fetchVnAdminProvinces(),
    enabled: open,
    staleTime: 1000 * 60 * 30,
  });

  const syncMutation = useMutation({
    mutationFn: () =>
      gisApi.syncVnAdminLocations({
        province_codes: selectedCodes,
        include_wards: includeWards,
      }),
    onSuccess: (res) => {
      notify.success(
        `Đã đồng bộ ${res.provinces.length} tỉnh/thành (tạo mới ${res.created}, cập nhật ${res.updated}, bỏ qua ${res.skipped}).`,
      );
      setSelectedCodes([]);
      onSynced();
      onOpenChange(false);
    },
    onError: (err) => notify.error(extractFrappeError(err)),
  });

  const provinces = useMemo(() => provincesQuery.data ?? [], [provincesQuery.data]);
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return provinces;
    return provinces.filter(
      (p) => p.name.toLowerCase().includes(q) || String(p.code).includes(q) || (p.codename ?? '').includes(q),
    );
  }, [provinces, search]);

  const toggleCode = (code: number) => {
    setSelectedCodes((prev) => (prev.includes(code) ? prev.filter((c) => c !== code) : [...prev, code]));
  };

  return (
    <Modal
      open={open}
      onOpenChange={onOpenChange}
      size="wide"
      title="Đồng bộ đơn vị hành chính 2 cấp Việt Nam"
      description="Nguồn dữ liệu: provinces.open-api.vn/api/v2 (34 Tỉnh/Thành phố trực thuộc TW → Xã/Phường/Đặc khu)."
      footer={
        <>
          <Button variant="default" onClick={() => onOpenChange(false)}>
            Đóng
          </Button>
          <Button
            variant="primary"
            disabled={selectedCodes.length === 0}
            isLoading={syncMutation.isPending}
            onClick={() => syncMutation.mutate()}
          >
            <CloudDownload size={16} aria-hidden />
            Đồng bộ {selectedCodes.length > 0 ? `(${selectedCodes.length} tỉnh/thành)` : ''}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-3">
        {provincesQuery.isError && (
          <Alert tone="danger" title="Không tải được danh sách tỉnh/thành">
            {extractFrappeError(provincesQuery.error)}
          </Alert>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0 flex-1">
            <Input
              icon={<Search size={15} aria-hidden />}
              placeholder="Tìm tên tỉnh/thành phố (vd: Đà Nẵng, Hà Nội, Hồ Chí Minh)..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="flex items-center gap-2">
            <Checkbox
              id="sync-include-wards"
              checked={includeWards}
              onCheckedChange={(checked) => setIncludeWards(Boolean(checked))}
            />
            <label htmlFor="sync-include-wards" className="text-label text-foreground">
              Đồng bộ kèm Xã / Phường / Đặc khu
            </label>
          </div>
        </div>

        <div className="flex items-center justify-between text-caption text-muted-foreground">
          <span>
            Hiển thị {filtered.length} / {provinces.length} tỉnh/thành phố
          </span>
          {selectedCodes.length > 0 && (
            <Button size="sm" variant="ghost" onClick={() => setSelectedCodes([])}>
              Bỏ chọn tất cả ({selectedCodes.length})
            </Button>
          )}
        </div>

        <div className="max-h-80 overflow-y-auto rounded-control border border-border p-2">
          {provincesQuery.isLoading ? (
            <div className="p-4 text-center text-caption text-muted-foreground">Đang tải danh mục tỉnh/thành từ API...</div>
          ) : filtered.length === 0 ? (
            <div className="p-4 text-center text-caption text-muted-foreground">Không tìm thấy tỉnh/thành phù hợp.</div>
          ) : (
            <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
              {filtered.map((prov) => {
                const checked = selectedCodes.includes(prov.code);
                return (
                  <label
                    key={prov.code}
                    className="flex cursor-pointer items-center gap-2.5 rounded-control border border-border px-2.5 py-2 hover:bg-muted"
                  >
                    <Checkbox checked={checked} onCheckedChange={() => toggleCode(prov.code)} />
                    <span className="min-w-0 flex-1 truncate text-label text-foreground">{prov.name}</span>
                    <Badge variant="label" tone="neutral">
                      #{prov.code}
                    </Badge>
                  </label>
                );
              })}
            </div>
          )}
        </div>
      </div>
    </Modal>
  );
}

export function LocationsPage() {
  const qc = useQueryClient();
  const [viewMode, setViewMode] = useState<'tree' | 'list' | 'map'>('tree');
  const [searchText, setSearchText] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [selectedName, setSelectedName] = useState<string | null>(null);
  const [syncOpen, setSyncOpen] = useState(false);

  const metaQuery = useDocTypeMeta('Location');
  const listQuery = useDocList('Location', {
    fields: ['name', 'location_name', 'parent_location', 'is_group', 'latitude', 'longitude', 'location', 'modified'],
    page: 1,
    pageSize: 500,
  });

  const { deleteMutation } = useDocMutations('Location');

  const allLocations = useMemo(
    () => (listQuery.data?.rows ?? []) as unknown as MapLocationRecord[],
    [listQuery.data?.rows],
  );

  const filteredLocations = useMemo(() => {
    const q = searchText.trim().toLowerCase();
    if (!q) return allLocations;
    return allLocations.filter(
      (loc) =>
        loc.location_name.toLowerCase().includes(q) ||
        (loc.parent_location ?? '').toLowerCase().includes(q),
    );
  }, [allLocations, searchText]);

  const mappedCount = useMemo(
    () => allLocations.filter((l) => Boolean(parseFrappeGeolocation(l.location))).length,
    [allLocations],
  );
  const groupCount = useMemo(() => allLocations.filter((l) => Number(l.is_group) === 1).length, [allLocations]);

  const openEdit = (name: string) => {
    setSelectedName(name);
    setModalOpen(true);
  };

  const rowActions = (row: MapLocationRecord) => (
    <RowActions
      actions={[
        { label: 'Sửa & vẽ đường bao', icon: Edit, onClick: () => openEdit(row.name) },
        {
          label: 'Xóa địa bàn',
          icon: TrashCan,
          tone: 'danger',
          confirm: {
            title: `Xóa địa bàn "${row.location_name}"?`,
            description: 'Chỉ xóa được địa bàn không còn địa bàn con hoặc hồ sơ liên kết.',
            confirmLabel: 'Xóa',
          },
          onClick: () =>
            deleteMutation.mutate(row.name, {
              onSuccess: () => notify.success(`Đã xóa địa bàn ${row.location_name}.`),
              onError: (err) => notify.error(extractFrappeError(err)),
            }),
        },
      ]}
    />
  );

  const columns: TableColumn<MapLocationRecord>[] = [
    {
      id: 'location_name',
      header: 'Tên địa bàn',
      kind: 'identity',
      sticky: true,
      cell: (row) => (
        <Button variant="link" size="sm" onClick={() => openEdit(row.name)}>
          {row.location_name}
        </Button>
      ),
    },
    {
      id: 'parent_location',
      header: 'Thuộc địa bàn cha',
      cell: (row) => <TextCell value={row.parent_location || 'Cấp gốc'} />,
    },
    {
      id: 'is_group',
      header: 'Phân cấp',
      cell: (row) =>
        Number(row.is_group) === 1 ? (
          <Badge variant="label" tone="info">
            Nhóm / Đơn vị hành chính
          </Badge>
        ) : (
          <Badge variant="label" tone="neutral">
            Địa bàn lá (Thôn / Khu vực)
          </Badge>
        ),
    },
    {
      id: 'gis',
      header: 'Ranh giới bản đồ',
      cell: (row) => {
        const fc = parseFrappeGeolocation(row.location);
        if (!fc) {
          return (
            <Badge variant="status" tone="neutral">
              Chưa vẽ ranh giới
            </Badge>
          );
        }
        const areaM2 = computeGeoAreaM2(fc);
        return (
          <Badge variant="status" tone="ok">
            {areaM2 > 0 ? `Đã vẽ · ${areaM2.toLocaleString('vi-VN')} m²` : 'Đã có tọa độ'}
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
              label: 'Sửa & vẽ đường bao',
              icon: Edit,
              onClick: () => openEdit(row.name),
            },
            {
              label: 'Xóa địa bàn',
              icon: TrashCan,
              tone: 'danger',
              confirm: {
                title: `Xóa địa bàn "${row.location_name}"?`,
                description: 'Chỉ xóa được địa bàn không còn địa bàn con hoặc hồ sơ liên kết.',
                confirmLabel: 'Xóa',
              },
              onClick: () =>
                deleteMutation.mutate(row.name, {
                  onSuccess: () => notify.success(`Đã xóa địa bàn ${row.location_name}.`),
                  onError: (err) => notify.error(extractFrappeError(err)),
                }),
            },
          ]}
        />
      ),
    },
  ];

  const tableState = tableStateOf({
    isPending: listQuery.isPending,
    isFetching: listQuery.isFetching,
    isError: listQuery.isError,
    hasData: Boolean(listQuery.data),
    rowCount: filteredLocations.length,
    hasFilters: Boolean(searchText.trim()),
  });

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        description="Quản lý cây Địa bàn (Tỉnh/TP → Xã/Phường/Đặc khu → Thôn/Khu vực), đồng bộ đơn vị hành chính 2 cấp mới và vẽ ranh giới trên bản đồ."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Segmented
              label="Chế độ xem địa bàn"
              value={viewMode}
              onChange={(v) => setViewMode(v)}
              options={[
                {
                  value: 'tree',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <ListBulleted size={15} aria-hidden />
                      Cây Xã → Thôn
                    </span>
                  ),
                },
                {
                  value: 'list',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <List size={15} aria-hidden />
                      Danh sách
                    </span>
                  ),
                },
                {
                  value: 'map',
                  label: (
                    <span className="inline-flex items-center gap-1.5">
                      <Earth size={15} aria-hidden />
                      Bản đồ ranh giới
                    </span>
                  ),
                },
              ]}
            />
            <Button variant="default" onClick={() => setSyncOpen(true)}>
              <CloudDownload size={16} aria-hidden />
              Đồng bộ hành chính VN
            </Button>
            <Button
              variant="primary"
              onClick={() => {
                setSelectedName(null);
                setModalOpen(true);
              }}
            >
              <Add size={16} aria-hidden />
              Thêm địa bàn
            </Button>
          </div>
        }
      />

      <KpiGrid className="md:grid-cols-3">
        <KpiCard
          label="Tổng số địa bàn"
          value={allLocations.length}
          hint={`${groupCount} đơn vị nhóm · ${allLocations.length - groupCount} thôn/khu vực`}
          icon={<Location size={18} aria-hidden />}
        />
        <KpiCard
          label="Đã vẽ ranh giới"
          value={mappedCount}
          hint={
            allLocations.length > 0
              ? `Đạt ${Math.round((mappedCount / allLocations.length) * 100)}% tổng địa bàn`
              : 'Chưa có dữ liệu'
          }
          icon={<Earth size={18} aria-hidden />}
        />
        <KpiCard
          label="Chưa có ranh giới"
          value={Math.max(0, allLocations.length - mappedCount)}
          hint="Bấm vào từng địa bàn để vẽ đường bao Polygon"
          icon={<Edit size={18} aria-hidden />}
        />
      </KpiGrid>

      {viewMode === 'map' ? (
        <LocationsMapView locations={filteredLocations} onSelectLocation={openEdit} />
      ) : viewMode === 'tree' ? (
        <Card>
          <TableToolbar
            search={
              <Input
                icon={<Search size={15} aria-hidden />}
                placeholder="Tìm tên địa bàn..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
              />
            }
          />
          {listQuery.isPending ? (
            <div className="p-6 text-center text-caption text-muted-foreground">Đang tải cây địa bàn...</div>
          ) : (
            <LocationsTreeView locations={allLocations} query={searchText} onEdit={openEdit} renderActions={rowActions} />
          )}
        </Card>
      ) : (
        <Card>
          <TableToolbar
            search={
              <Input
                icon={<Search size={15} aria-hidden />}
                placeholder="Tìm tên địa bàn hoặc địa bàn cha..."
                value={searchText}
                onChange={(e) => setSearchText(e.target.value)}
              />
            }
          />
          <DataTable
            label="Danh sách địa bàn"
            columns={columns}
            rows={filteredLocations}
            getRowId={(r) => r.name}
            state={tableState}
            onRetry={() => void listQuery.refetch()}
            emptyState={
              <EmptyState
                isCompact
                icon={Location}
                title="Chưa có địa bàn nào"
                description="Đồng bộ đơn vị hành chính 2 cấp Việt Nam hoặc thêm mới địa bàn thủ công."
                action={
                  <Button variant="primary" onClick={() => setSyncOpen(true)}>
                    <CloudDownload size={16} aria-hidden />
                    Đồng bộ hành chính VN
                  </Button>
                }
              />
            }
          />
        </Card>
      )}

      {metaQuery.data && (
        <DocTypeFormModal
          meta={metaQuery.data}
          docName={selectedName}
          open={modalOpen}
          onOpenChange={setModalOpen}
        />
      )}

      <VnAdminSyncModal
        open={syncOpen}
        onOpenChange={setSyncOpen}
        onSynced={() => {
          void qc.invalidateQueries({ queryKey: ['doctype', 'Location'] });
          void listQuery.refetch();
        }}
      />
    </div>
  );
}

export default LocationsPage;
