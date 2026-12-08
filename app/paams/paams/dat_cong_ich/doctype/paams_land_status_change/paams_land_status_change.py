import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class PAAMSLandStatusChange(Document):
    def validate(self):
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        self.dia_ban = parcel.dia_ban
        if not self.hien_trang_cu:
            self.hien_trang_cu = parcel.physical_status

        if not (self.ly_do or "").strip():
            frappe.throw("Bắt buộc nhập lý do biến động hiện trạng thửa đất.")

        # Chặn biến động làm thay đổi hiện trạng hoặc chuyển công trình khi thửa đang có hợp đồng Hiệu lực
        active_filters = {"thua_dat": self.thua_dat, "docstatus": 1}
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            active_filters["workflow_state"] = "Hiệu lực"
        active_lease = frappe.db.get_value("PAAMS Land Lease", active_filters, "name")
        if active_lease and (self.chuyen_sang_cong_trinh or self.hien_trang_moi != "Leased"):
            frappe.throw(
                f"Thửa đất {self.thua_dat} đang có hợp đồng cho thuê hiệu lực ({active_lease}). "
                "Vui lòng thanh lý hoặc kết thúc hợp đồng trước khi thay đổi hiện trạng / chuyển đổi công trình."
            )

        if self.chuyen_sang_cong_trinh:
            area = self.dien_tich_chuyen_doi or 0
            if area <= 0 or area > (parcel.dien_tich_con_lai or 0):
                frappe.throw(
                    f"Diện tích chuyển đổi ({area} m²) phải > 0 và không vượt quá diện tích quỹ 5% còn lại ({parcel.dien_tich_con_lai} m²)."
                )

    def _create_converted_asset(self, parcel) -> str | None:
        company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.db.get_value(
            "Company", {}, "name"
        )
        item_code = frappe.db.get_value("Item", {"is_fixed_asset": 1}, "name")
        if not company or not item_code:
            return None

        asset_cat = frappe.db.get_value("Item", item_code, "asset_category") or frappe.db.get_value(
            "Asset Category", {}, "name"
        )
        asset_payload = {
            "doctype": "Asset",
            "asset_name": (self.get("ten_cong_trinh_moi") or "").strip()
            or f"Công trình công cộng từ {parcel.name}",
            "item_code": item_code,
            "asset_category": asset_cat,
            "company": company,
            "location": parcel.dia_ban,
            "is_existing_asset": 1,
            "calculate_depreciation": 0,
            "gross_purchase_amount": 1,
            "available_for_use_date": self.ngay_bien_dong or nowdate(),
            "purchase_date": self.ngay_bien_dong or nowdate(),
        }
        if frappe.db.has_column("Asset", "paams_loai"):
            asset_payload["paams_loai"] = "Cong_trinh"
        if frappe.db.has_column("Asset", "paams_source_land_parcel"):
            asset_payload["paams_source_land_parcel"] = parcel.name
        if frappe.db.has_column("Asset", "paams_nguon_hinh_thanh"):
            asset_payload["paams_nguon_hinh_thanh"] = "Chuyển đổi đất công ích"
        if frappe.db.has_column("Asset", "paams_dien_tich_san"):
            asset_payload["paams_dien_tich_san"] = self.dien_tich_chuyen_doi or 0

        asset = frappe.get_doc(asset_payload).insert(ignore_permissions=True)
        return asset.name

    def on_submit(self):
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.flags.allow_physical_status_change = True
        parcel.physical_status = self.hien_trang_moi

        if self.hien_trang_moi == "Vacant_Clean" and hasattr(parcel, "vacant_since_date"):
            parcel.vacant_since_date = self.ngay_bien_dong or nowdate()

        if self.chuyen_sang_cong_trinh:
            remaining = max(
                0.0, (parcel.dien_tich_con_lai or parcel.dien_tich) - (self.dien_tich_chuyen_doi or 0)
            )
            parcel.dien_tich_con_lai = remaining
            if remaining == 0:
                parcel.legal_status = "Converted_Public_Facility"

            # BR-L13: Tự động sinh công trình (Asset) bên Module 2 và liên kết ngược về thửa đất
            asset_name = self._create_converted_asset(parcel)
            if asset_name:
                parcel.converted_asset = asset_name

        parcel.save(ignore_permissions=True)

        # BR-L01: Tự động mở luồng Xác minh nguồn gốc nếu phát hiện lấn chiếm trước 01/07/2014
        if (
            self.hien_trang_moi == "Encroached_Pre2014"
            and frappe.db.exists("DocType", "PAAMS Land Origin Review")
            and not frappe.db.exists("PAAMS Land Origin Review", {"thua_dat": self.thua_dat, "docstatus": ["<", 2]})
        ):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Land Origin Review",
                    "thua_dat": self.thua_dat,
                    "dia_ban": parcel.dia_ban,
                    "is_pre_2014": 1,
                    "ho_so_lich_su": f"Tự động mở từ phiếu biến động {self.name}: {self.ly_do}",
                    "ket_luan": "Tiep_Tuc_Theo_Doi",
                }
            ).insert(ignore_permissions=True)

    def on_cancel(self):
        if not self.thua_dat or not frappe.db.exists("PAAMS Land Parcel", self.thua_dat):
            return
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.flags.allow_physical_status_change = True
        if self.hien_trang_cu:
            parcel.physical_status = self.hien_trang_cu
        if self.chuyen_sang_cong_trinh:
            restored = min(
                float(parcel.dien_tich or 0),
                float(parcel.dien_tich_con_lai or 0) + float(self.dien_tich_chuyen_doi or 0),
            )
            parcel.dien_tich_con_lai = restored
            if restored > 0 and parcel.legal_status == "Converted_Public_Facility":
                parcel.legal_status = "Active_5Percent_Fund"
        parcel.save(ignore_permissions=True)
