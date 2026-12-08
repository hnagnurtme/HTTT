import type { FrappeDocField } from '@/types/frappe.types';

/**
 * Danh sách trường trọng tâm cần hiển thị trên form đối với các DocType lõi của Frappe/ERPNext
 * (lược bỏ các trường kế toán doanh nghiệp, khấu hao, bảo hiểm, cài đặt Desk thừa).
 * Các Custom Field `paams_*` luôn được giữ tự động.
 */
export const DOCTYPE_VISIBLE_FIELDS: Record<string, ReadonlySet<string>> = {
  Asset: new Set([
    'asset_name',
    'asset_category',
    'item_code',
    'company',
    'location',
    'custodian',
    'department',
    'is_existing_asset',
    'gross_purchase_amount',
    'purchase_date',
    'available_for_use_date',
    'paams_loai',
    'paams_loai_cong_trinh',
    'paams_dien_tich_san',
    'paams_so_phong',
    'paams_nam_su_dung',
    'paams_muc_xuong_cap',
    'paams_source_land_parcel',
    'paams_serial_no',
    'paams_tinh_trang_su_dung',
    'paams_qr_code_url',
  ]),
  'Asset Maintenance': new Set([
    'asset_name',
    'company',
    'asset_category',
    'maintenance_team',
    'maintenance_manager',
    'maintenance_manager_name',
    'paams_chi_phi_du_kien',
  ]),
  'Asset Maintenance Log': new Set([
    'asset_maintenance',
    'asset_name',
    'task',
    'task_name',
    'maintenance_type',
    'periodicity',
    'maintenance_status',
    'due_date',
    'completion_date',
    'assign_to_name',
    'actions_performed',
    'paams_chi_phi',
    'paams_ngay_du_kien_moi',
    'paams_ly_do_doi_huy',
    'paams_bien_ban_nghiem_thu',
  ]),
  User: new Set([
    'email',
    'first_name',
    'last_name',
    'full_name',
    'username',
    'enabled',
    'mobile_no',
    'language',
    'user_type',
    'role_profile_name',
    'new_password',
  ]),
};

/** Các trường nội bộ của Frappe không cần hiện trên form nghiệp vụ PAAMS. */
const INTERNAL_HIDDEN_FIELDS = new Set(['amended_from', 'naming_series']);

export function shouldIncludeFieldInForm(doctype: string, field: FrappeDocField): boolean {
  if (INTERNAL_HIDDEN_FIELDS.has(field.fieldname)) return false;

  const allowlist = DOCTYPE_VISIBLE_FIELDS[doctype];
  if (!allowlist) return true;

  if (field.is_custom_field === 1 && field.fieldname.startsWith('paams_')) return true;
  return allowlist.has(field.fieldname);
}
