import frappe
from frappe.model.document import Document


class PAAMSLandStatusChange(Document):
    def validate(self):
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        self.dia_ban = parcel.dia_ban
        if not self.hien_trang_cu:
            self.hien_trang_cu = parcel.physical_status

        if not (self.ly_do or "").strip():
            frappe.throw("Bắt buộc nhập lý do biến động hiện trạng thửa đất.")

        if self.chuyen_sang_cong_trinh:
            area = self.dien_tich_chuyen_doi or 0
            if area <= 0 or area > (parcel.dien_tich_con_lai or 0):
                frappe.throw(
                    f"Diện tích chuyển đổi ({area} m²) phải > 0 và không vượt quá diện tích quỹ 5% còn lại ({parcel.dien_tich_con_lai} m²)."
                )

    def on_submit(self):
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.flags.allow_physical_status_change = True
        parcel.physical_status = self.hien_trang_moi

        if self.chuyen_sang_cong_trinh:
            remaining = max(0.0, (parcel.dien_tich_con_lai or parcel.dien_tich) - (self.dien_tich_chuyen_doi or 0))
            parcel.dien_tich_con_lai = remaining
            if remaining == 0:
                parcel.legal_status = "Converted_Public_Facility"

        parcel.save(ignore_permissions=True)
