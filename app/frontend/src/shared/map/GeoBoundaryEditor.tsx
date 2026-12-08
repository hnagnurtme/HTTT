import { useEffect, useMemo, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import '@geoman-io/leaflet-geoman-free';
import '@geoman-io/leaflet-geoman-free/dist/leaflet-geoman.css';
import type { Feature, FeatureCollection } from 'geojson';
import { FitToScreen, LocationCurrent, TrashCan } from '@carbon/icons-react';
import { notify } from '@/lib/notify';
import { Button, Segmented } from '@/shared/ui';
import { DEFAULT_VN_CENTER, DEFAULT_VN_ZOOM, getAvailableBasemaps, type BasemapId } from './basemaps';
import {
  computeGeoAreaM2,
  extractBounds,
  parseFrappeGeolocation,
  readCssToken,
  serializeFrappeGeolocation,
} from './geojson';

export function GeoBoundaryEditor({
  value,
  onChange,
  disabled = false,
  height = 340,
  onApplyArea,
}: {
  value?: string | null;
  onChange: (nextGeoJson: string, areaM2: number) => void;
  disabled?: boolean;
  height?: number;
  onApplyArea?: (areaM2: number) => void;
}) {
  const basemaps = useMemo(() => getAvailableBasemaps(), []);
  const [basemapId, setBasemapId] = useState<BasemapId>('satellite');
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const tileRef = useRef<L.TileLayer | null>(null);
  const drawnGroupRef = useRef<L.FeatureGroup | null>(null);
  const lastEmittedRef = useRef<string>(value ?? '');
  const onChangeRef = useRef(onChange);
  useEffect(() => {
    onChangeRef.current = onChange;
  }, [onChange]);

  const parsedFc = useMemo(() => parseFrappeGeolocation(value), [value]);
  const estimatedAreaM2 = useMemo(() => computeGeoAreaM2(parsedFc), [parsedFc]);

  // Initialize Leaflet map + Geoman controls once
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const map = L.map(el, {
      center: DEFAULT_VN_CENTER,
      zoom: DEFAULT_VN_ZOOM,
      zoomControl: true,
    });
    mapRef.current = map;

    const initialBasemap = basemaps[0];
    if (initialBasemap) {
      tileRef.current = L.tileLayer(initialBasemap.url, {
        attribution: initialBasemap.attribution,
        maxZoom: initialBasemap.maxZoom,
      }).addTo(map);
    }

    const drawnGroup = L.featureGroup().addTo(map);
    drawnGroupRef.current = drawnGroup;

    const emitFromGroup = () => {
      const features: Feature[] = [];
      drawnGroup.eachLayer((layer) => {
        if ('toGeoJSON' in layer && typeof (layer as L.Polygon).toGeoJSON === 'function') {
          const gj = (layer as L.Polygon).toGeoJSON() as Feature | FeatureCollection;
          if (gj.type === 'Feature') {
            features.push(gj);
          } else if (gj.type === 'FeatureCollection') {
            features.push(...gj.features);
          }
        }
      });
      const fc: FeatureCollection | null = features.length > 0 ? { type: 'FeatureCollection', features } : null;
      const serialized = serializeFrappeGeolocation(fc);
      lastEmittedRef.current = serialized;
      onChangeRef.current(serialized, computeGeoAreaM2(fc));
    };

    const primaryColor = readCssToken('--primary', 'var(--primary)');

    if (!disabled) {
      map.pm.setGlobalOptions({
        layerGroup: drawnGroup,
        pathOptions: {
          color: primaryColor,
          fillColor: primaryColor,
          fillOpacity: 0.25,
          weight: 2.5,
        },
      });
      map.pm.addControls({
        position: 'topleft',
        drawMarker: true,
        drawCircleMarker: false,
        drawPolyline: false,
        drawCircle: false,
        drawText: false,
        drawPolygon: true,
        drawRectangle: true,
        editMode: true,
        dragMode: true,
        cutPolygon: true,
        removalMode: true,
        rotateMode: false,
      });

      map.on('pm:create', (e) => {
        const layer = e.layer;
        if (!drawnGroup.hasLayer(layer)) {
          drawnGroup.addLayer(layer);
        }
        layer.on('pm:edit', emitFromGroup);
        layer.on('pm:dragend', emitFromGroup);
        layer.on('pm:cut', emitFromGroup);
        emitFromGroup();
      });

      map.on('pm:remove', () => {
        emitFromGroup();
      });
    }

    // Ensure proper tile rendering inside modals/tabs
    const timer = window.setTimeout(() => {
      map.invalidateSize();
    }, 120);

    return () => {
      window.clearTimeout(timer);
      map.remove();
      mapRef.current = null;
      tileRef.current = null;
      drawnGroupRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [disabled]);

  // Switch basemap tile layer
  useEffect(() => {
    const map = mapRef.current;
    if (!map) return;
    const cfg = basemaps.find((b) => b.id === basemapId) ?? basemaps[0];
    if (!cfg) return;
    if (tileRef.current) {
      map.removeLayer(tileRef.current);
    }
    tileRef.current = L.tileLayer(cfg.url, {
      attribution: cfg.attribution,
      maxZoom: cfg.maxZoom,
    }).addTo(map);
  }, [basemapId, basemaps]);

  // Sync external value into drawnGroup when value changes from outside
  useEffect(() => {
    const map = mapRef.current;
    const drawnGroup = drawnGroupRef.current;
    if (!map || !drawnGroup) return;

    const incoming = value ?? '';
    if (incoming === lastEmittedRef.current && drawnGroup.getLayers().length > 0) {
      return;
    }

    drawnGroup.clearLayers();
    const fc = parseFrappeGeolocation(incoming);
    if (!fc) return;

    const primaryColor = readCssToken('--primary', 'var(--primary)');
    const emitFromGroup = () => {
      const features: Feature[] = [];
      drawnGroup.eachLayer((layer) => {
        if ('toGeoJSON' in layer && typeof (layer as L.Polygon).toGeoJSON === 'function') {
          const gj = (layer as L.Polygon).toGeoJSON() as Feature | FeatureCollection;
          if (gj.type === 'Feature') features.push(gj);
          else if (gj.type === 'FeatureCollection') features.push(...gj.features);
        }
      });
      const nextFc: FeatureCollection | null = features.length > 0 ? { type: 'FeatureCollection', features } : null;
      const serialized = serializeFrappeGeolocation(nextFc);
      lastEmittedRef.current = serialized;
      onChangeRef.current(serialized, computeGeoAreaM2(nextFc));
    };

    const geoLayer = L.geoJSON(fc, {
      style: {
        color: primaryColor,
        fillColor: primaryColor,
        fillOpacity: 0.25,
        weight: 2.5,
      },
    });
    geoLayer.eachLayer((sub) => {
      drawnGroup.addLayer(sub);
      if (!disabled) {
        sub.on('pm:edit', emitFromGroup);
        sub.on('pm:dragend', emitFromGroup);
        sub.on('pm:cut', emitFromGroup);
      }
    });

    const bounds = extractBounds(fc);
    if (bounds) {
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 18 });
    }
  }, [value, disabled]);

  const handleFitBounds = () => {
    const map = mapRef.current;
    if (!map) return;
    const bounds = extractBounds(parsedFc);
    if (bounds) {
      map.fitBounds(bounds, { padding: [24, 24], maxZoom: 18 });
    } else {
      map.setView(DEFAULT_VN_CENTER, DEFAULT_VN_ZOOM);
    }
  };

  const handleClear = () => {
    drawnGroupRef.current?.clearLayers();
    lastEmittedRef.current = '';
    onChange('', 0);
  };

  const handleLocateMe = () => {
    const map = mapRef.current;
    if (!map) return;
    if (!navigator.geolocation) {
      notify.error('Trình duyệt không hỗ trợ định vị GPS.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        const lat = pos.coords.latitude;
        const lng = pos.coords.longitude;
        map.setView([lat, lng], 17);
        const drawnGroup = drawnGroupRef.current;
        if (!disabled && drawnGroup) {
          const marker = L.circleMarker([lat, lng], {
            radius: 7,
            color: readCssToken('--primary', 'var(--primary)'),
            fillColor: readCssToken('--primary', 'var(--primary)'),
            fillOpacity: 0.7,
            weight: 2,
          });
          drawnGroup.addLayer(marker);
          const features: Feature[] = [];
          drawnGroup.eachLayer((layer) => {
            if ('toGeoJSON' in layer && typeof (layer as L.Polygon).toGeoJSON === 'function') {
              const gj = (layer as L.Polygon).toGeoJSON() as Feature | FeatureCollection;
              if (gj.type === 'Feature') features.push(gj);
              else if (gj.type === 'FeatureCollection') features.push(...gj.features);
            }
          });
          const fc: FeatureCollection = { type: 'FeatureCollection', features };
          const serialized = serializeFrappeGeolocation(fc);
          lastEmittedRef.current = serialized;
          onChange(serialized, computeGeoAreaM2(fc));
        }
      },
      () => notify.error('Không lấy được vị trí GPS (hãy cấp quyền truy cập vị trí trên trình duyệt).'),
      { enableHighAccuracy: true, timeout: 8000 },
    );
  };

  return (
    <div className="flex flex-col gap-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Segmented
          label="Chọn lớp nền bản đồ"
          value={basemapId}
          onChange={(v) => setBasemapId(v)}
          options={basemaps.map((b) => ({ value: b.id, label: b.label }))}
        />

        <div className="flex flex-wrap items-center gap-1.5">
          {estimatedAreaM2 > 0 && (
            <span className="rounded-control border border-border bg-muted px-2.5 py-1 text-caption tabular-nums text-foreground">
              Diện tích đường bao: <strong>{estimatedAreaM2.toLocaleString('vi-VN')} m²</strong>
            </span>
          )}
          {!disabled && onApplyArea && estimatedAreaM2 > 0 && (
            <Button size="sm" variant="default" onClick={() => onApplyArea(estimatedAreaM2)}>
              Điền vào Diện tích
            </Button>
          )}
          {!disabled && (
            <Button size="sm" variant="ghost" onClick={handleLocateMe}>
              <LocationCurrent size={15} aria-hidden />
              Vị trí GPS
            </Button>
          )}
          <Button size="sm" variant="ghost" onClick={handleFitBounds}>
            <FitToScreen size={15} aria-hidden />
            Canh khung
          </Button>
          {!disabled && parsedFc && (
            <Button size="sm" variant="danger" onClick={handleClear}>
              <TrashCan size={15} aria-hidden />
              Xóa ranh giới
            </Button>
          )}
        </div>
      </div>

      <div
        ref={containerRef}
        className="relative z-0 isolate w-full overflow-hidden rounded-control border border-border bg-muted"
        style={{ height }}
      />

      {!disabled && (
        <p className="text-caption text-muted-foreground">
          Dùng thanh công cụ góc trái để chấm điểm vị trí (Marker), vẽ đa giác (Polygon), hình chữ nhật, kéo sửa đỉnh hoặc bấm Vị trí GPS. Dữ liệu lưu chuẩn GeoJSON (WGS84).
        </p>
      )}
    </div>
  );
}
