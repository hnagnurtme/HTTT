import { frappeClient } from './frappe-client';

export interface VnAdminProvince {
  code: number;
  name: string;
  division_type?: string;
  codename?: string;
  phone_code?: number;
}

export interface SyncVnAdminResult {
  created: number;
  updated: number;
  skipped: number;
  provinces: {
    code: string;
    name: string;
    wards_total: number;
    wards_created: number;
  }[];
}

export interface MapLocationRecord {
  name: string;
  location_name: string;
  parent_location?: string | null;
  is_group?: number;
  latitude?: number | null;
  longitude?: number | null;
  location?: string | null;
}

export interface MapLandParcelRecord {
  name: string;
  to_ban_do: string;
  so_thua: string;
  dia_ban: string;
  unit_type?: string;
  dien_tich: number;
  dien_tich_con_lai?: number | null;
  loai_dat: string;
  is_rice_land?: number;
  legal_status: string;
  physical_status: string;
  vi_tri_mo_ta?: string | null;
  geolocation?: string | null;
  converted_asset?: string | null;
  modified?: string;
  active_lease?: {
    name: string;
    ben_thue?: string;
    ngay_bat_dau?: string;
    ngay_het_han?: string;
    gia_thue_nam?: number;
  } | null;
}

export interface LandTypeSummaryItem {
  loai_dat: string;
  count: number;
  mapped_count: number;
  total_area_m2: number;
  remaining_area_m2: number;
  leased: number;
  vacant: number;
  encroached: number;
  converted: number;
}

export interface LandParcelMapResponse {
  parcels: MapLandParcelRecord[];
  locations: MapLocationRecord[];
  by_land_type: LandTypeSummaryItem[];
  summary: {
    total_parcels: number;
    mapped_parcels: number;
    total_area_m2: number;
    remaining_area_m2: number;
  };
}

export interface LandParcelDetailResponse {
  parcel: MapLandParcelRecord & Record<string, unknown>;
  leases: {
    name: string;
    ben_thue?: string;
    ngay_bat_dau?: string;
    ngay_het_han?: string;
    gia_thue_nam?: number;
    docstatus?: number;
  }[];
  status_changes: {
    name: string;
    ngay_bien_dong?: string;
    hien_trang_cu?: string;
    hien_trang_moi?: string;
    ly_do?: string;
    docstatus?: number;
  }[];
  inspections: {
    name: string;
    ngay_kiem_tra?: string;
    is_rice_land?: number;
    phat_hien_vi_pham?: string;
    ghi_chu?: string;
  }[];
  violations: {
    name: string;
    nhom_vi_pham?: string;
    muc_phat_de_xuat?: number;
    tham_quyen?: string;
    docstatus?: number;
  }[];
  auctions: {
    name: string;
    gia_khoi_diem?: number;
    so_nguoi_hop_le?: number;
    ket_qua_phien?: string;
    docstatus?: number;
  }[];
}

export const gisApi = {
  async fetchVnAdminProvinces(): Promise<VnAdminProvince[]> {
    const res = await frappeClient.get<{ message: VnAdminProvince[] }>(
      '/api/method/paams.paams_core.api.fetch_vn_admin_provinces',
    );
    return res.data.message ?? [];
  },

  async syncVnAdminLocations(payload: {
    province_codes: number[];
    include_wards: boolean;
    parent_location?: string;
  }): Promise<SyncVnAdminResult> {
    const res = await frappeClient.post<{ message: SyncVnAdminResult }>(
      '/api/method/paams.paams_core.api.sync_vn_admin_locations',
      {
        province_codes: JSON.stringify(payload.province_codes),
        include_wards: payload.include_wards ? 1 : 0,
        parent_location: payload.parent_location || undefined,
      },
    );
    return res.data.message;
  },

  async getLandParcelMapData(params?: {
    location?: string;
    loai_dat?: string;
    physical_status?: string;
    legal_status?: string;
  }): Promise<LandParcelMapResponse> {
    const res = await frappeClient.get<{ message: LandParcelMapResponse }>(
      '/api/method/paams.paams_core.api.get_land_parcel_map_data',
      { params },
    );
    return res.data.message;
  },

  async getLandParcelDetail(parcelName: string): Promise<LandParcelDetailResponse> {
    const res = await frappeClient.get<{ message: LandParcelDetailResponse }>(
      '/api/method/paams.paams_core.api.get_land_parcel_detail',
      { params: { parcel_name: parcelName } },
    );
    return res.data.message;
  },
};
