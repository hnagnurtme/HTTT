import { describe, expect, it } from 'vitest';
import {
  computeGeoAreaM2,
  extractBounds,
  parseFrappeGeolocation,
  serializeFrappeGeolocation,
} from './geojson';

describe('shared/map/geojson', () => {
  const sampleFc = {
    type: 'FeatureCollection' as const,
    features: [
      {
        type: 'Feature' as const,
        properties: { so_thua: '101' },
        geometry: {
          type: 'Polygon' as const,
          coordinates: [
            [
              [108.13, 16.02],
              [108.131, 16.02],
              [108.131, 16.021],
              [108.13, 16.021],
              [108.13, 16.02],
            ],
          ],
        },
      },
    ],
  };

  it('parses FeatureCollection JSON strings and normalizes single Feature/Geometry', () => {
    const parsed = parseFrappeGeolocation(JSON.stringify(sampleFc));
    expect(parsed?.type).toBe('FeatureCollection');
    expect(parsed?.features).toHaveLength(1);

    const fromFeature = parseFrappeGeolocation(sampleFc.features[0]);
    expect(fromFeature?.features).toHaveLength(1);

    const fromGeometry = parseFrappeGeolocation(sampleFc.features[0].geometry);
    expect(fromGeometry?.features).toHaveLength(1);

    expect(parseFrappeGeolocation('')).toBeNull();
    expect(parseFrappeGeolocation('{invalid json')).toBeNull();
  });

  it('serializes back to Frappe Geolocation string', () => {
    const str = serializeFrappeGeolocation(sampleFc);
    expect(str).toContain('"FeatureCollection"');
    expect(serializeFrappeGeolocation(null)).toBe('');
    expect(serializeFrappeGeolocation({ type: 'FeatureCollection', features: [] })).toBe('');
  });

  it('computes area in square meters and bounding box accurately', () => {
    const areaM2 = computeGeoAreaM2(sampleFc);
    // ~0.001 deg x 0.001 deg near 16N is ~11,800 m2
    expect(areaM2).toBeGreaterThan(10000);
    expect(areaM2).toBeLessThan(13000);

    const bounds = extractBounds(sampleFc);
    expect(bounds).toEqual([
      [16.02, 108.13],
      [16.021, 108.131],
    ]);
  });
});
