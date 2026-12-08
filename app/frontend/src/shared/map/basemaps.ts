export type BasemapId = 'satellite' | 'street' | 'vietmap' | 'goong';

export interface BasemapConfig {
  id: BasemapId;
  label: string;
  url: string;
  attribution: string;
  maxZoom: number;
}

export const DEFAULT_VN_CENTER: [number, number] = [16.02, 108.134];
export const DEFAULT_VN_ZOOM = 15;

export function getAvailableBasemaps(): BasemapConfig[] {
  const list: BasemapConfig[] = [
    {
      id: 'satellite',
      label: 'Vệ tinh',
      url: 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      attribution: 'Tiles &copy; Esri World Imagery',
      maxZoom: 19,
    },
    {
      id: 'street',
      label: 'Đường phố',
      url: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    },
  ];

  const vietmapKey = import.meta.env.VITE_VIETMAP_API_KEY as string | undefined;
  if (vietmapKey?.trim()) {
    list.push({
      id: 'vietmap',
      label: 'VietMap',
      url: `https://maps.vietmap.vn/api/tm/{z}/{x}/{y}.png?apikey=${encodeURIComponent(vietmapKey.trim())}`,
      attribution: '&copy; VietMap',
      maxZoom: 19,
    });
  }

  const goongKey = import.meta.env.VITE_GOONG_API_KEY as string | undefined;
  if (goongKey?.trim()) {
    list.push({
      id: 'goong',
      label: 'Goong',
      url: `https://tiles.goong.io/assets/goong_map_web/{z}/{x}/{y}.png?api_key=${encodeURIComponent(goongKey.trim())}`,
      attribution: '&copy; Goong Maps',
      maxZoom: 19,
    });
  }

  return list;
}
