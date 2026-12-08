import turfArea from '@turf/area';
import type { Feature, FeatureCollection, Geometry, Position } from 'geojson';

export function parseFrappeGeolocation(raw: unknown): FeatureCollection | null {
  if (!raw) return null;
  let parsed: unknown = raw;
  if (typeof raw === 'string') {
    const trimmed = raw.trim();
    if (!trimmed) return null;
    try {
      parsed = JSON.parse(trimmed);
    } catch {
      return null;
    }
  }
  if (!parsed || typeof parsed !== 'object') return null;

  const obj = parsed as { type?: string; features?: unknown[]; geometry?: Geometry; properties?: Record<string, unknown> };

  if (obj.type === 'FeatureCollection' && Array.isArray(obj.features)) {
    const validFeatures = obj.features.filter(
      (f): f is Feature => Boolean(f && typeof f === 'object' && (f as Feature).type === 'Feature' && (f as Feature).geometry),
    );
    if (validFeatures.length === 0) return null;
    return { type: 'FeatureCollection', features: validFeatures };
  }

  if (obj.type === 'Feature' && obj.geometry) {
    return {
      type: 'FeatureCollection',
      features: [{ type: 'Feature', properties: obj.properties ?? {}, geometry: obj.geometry }],
    };
  }

  if (
    obj.type === 'Polygon' ||
    obj.type === 'MultiPolygon' ||
    obj.type === 'LineString' ||
    obj.type === 'MultiLineString' ||
    obj.type === 'Point' ||
    obj.type === 'MultiPoint'
  ) {
    return {
      type: 'FeatureCollection',
      features: [{ type: 'Feature', properties: {}, geometry: obj as unknown as Geometry }],
    };
  }

  return null;
}

export function serializeFrappeGeolocation(fc: FeatureCollection | null): string {
  if (!fc?.features || fc.features.length === 0) return '';
  return JSON.stringify(fc);
}

export function computeGeoAreaM2(fc: FeatureCollection | null): number {
  if (!fc || fc.features.length === 0) return 0;
  try {
    const m2 = turfArea(fc);
    if (!Number.isFinite(m2) || m2 < 0) return 0;
    return Math.round(m2 * 10) / 10;
  } catch {
    return 0;
  }
}

function collectPositions(coords: unknown, out: Position[]) {
  if (!Array.isArray(coords)) return;
  if (coords.length >= 2 && typeof coords[0] === 'number' && typeof coords[1] === 'number') {
    out.push([coords[0], coords[1]]);
    return;
  }
  for (const item of coords) {
    collectPositions(item, out);
  }
}

export function extractBounds(fc: FeatureCollection | null): [[number, number], [number, number]] | null {
  if (!fc || fc.features.length === 0) return null;
  const positions: Position[] = [];
  for (const f of fc.features) {
    const geom = f.geometry;
    if (geom && 'coordinates' in geom) {
      collectPositions(geom.coordinates, positions);
    }
  }
  if (positions.length === 0) return null;
  let minLon = Infinity;
  let maxLon = -Infinity;
  let minLat = Infinity;
  let maxLat = -Infinity;
  for (const [lon, lat] of positions) {
    if (lon < minLon) minLon = lon;
    if (lon > maxLon) maxLon = lon;
    if (lat < minLat) minLat = lat;
    if (lat > maxLat) maxLat = lat;
  }
  return [
    [minLat, minLon],
    [maxLat, maxLon],
  ];
}

export function readCssToken(tokenName: string, fallback: string): string {
  if (typeof window === 'undefined' || typeof document === 'undefined') return fallback;
  const val = getComputedStyle(document.documentElement).getPropertyValue(tokenName).trim();
  return val || fallback;
}

import type { BadgeTone } from '@/shared/ui';

export interface MapColorSpec {
  stroke: string;
  fill: string;
  label: string;
  tone: BadgeTone;
}

export function getLandTypeColor(loaiDat?: string | null): MapColorSpec {
  const key = (loaiDat ?? '').trim();
  if (key === 'Đất trồng lúa') {
    const c = readCssToken('--success-solid', 'var(--success-solid)');
    return { stroke: c, fill: c, label: 'Đất trồng lúa', tone: 'ok' };
  }
  if (key === 'Đất nuôi trồng thủy sản') {
    const c = readCssToken('--info-solid', 'var(--info-solid)');
    return { stroke: c, fill: c, label: 'Đất nuôi trồng thủy sản', tone: 'info' };
  }
  if (key === 'Đất nông nghiệp khác') {
    const c = readCssToken('--warning-solid', 'var(--warning-solid)');
    return { stroke: c, fill: c, label: 'Đất nông nghiệp khác', tone: 'warn' };
  }
  const c = readCssToken('--primary', 'var(--primary)');
  return { stroke: c, fill: c, label: key || 'Khác', tone: 'neutral' };
}

export function getParcelStatusColor(physicalStatus?: string | null, legalStatus?: string | null): MapColorSpec {
  if (legalStatus === 'Converted_Public_Facility') {
    const c = readCssToken('--maint-solid', 'var(--maint-solid)');
    return { stroke: c, fill: c, label: 'Đã chuyển công trình công cộng', tone: 'maint' };
  }
  if (physicalStatus === 'Leased') {
    const c = readCssToken('--success-solid', 'var(--success-solid)');
    return { stroke: c, fill: c, label: 'Đang cho thuê', tone: 'ok' };
  }
  if (physicalStatus === 'Vacant_Clean') {
    const c = readCssToken('--info-solid', 'var(--info-solid)');
    return { stroke: c, fill: c, label: 'Đất trống sạch', tone: 'info' };
  }
  if (physicalStatus === 'Encroached_Pre2014' || physicalStatus === 'Encroached_Post2014') {
    const c = readCssToken('--danger-solid', 'var(--danger-solid)');
    return {
      stroke: c,
      fill: c,
      label: physicalStatus === 'Encroached_Pre2014' ? 'Lấn chiếm trước 2014' : 'Lấn chiếm sau 2014',
      tone: 'crit',
    };
  }
  if (physicalStatus === 'Expired_Unreturned') {
    const c = readCssToken('--warning-solid', 'var(--warning-solid)');
    return { stroke: c, fill: c, label: 'Hết hạn chưa bàn giao', tone: 'warn' };
  }
  const c = readCssToken('--primary', 'var(--primary)');
  return { stroke: c, fill: c, label: physicalStatus || 'Chưa xác định', tone: 'neutral' };
}
