import frappe
from frappe.model.document import Document
from paams.paams_core.policy import get_value


class PAAMSLandInspection(Document):
    def validate(self):
        if self.thua_dat:
            parcel = frappe.db.get_value(
                "PAAMS Land Parcel", self.thua_dat, ["dia_ban", "is_rice_land"], as_dict=True
            )
            if parcel:
                self.dia_ban = parcel.dia_ban
                self.is_rice_land = parcel.is_rice_land

        # BR-L12: Kiểm tra checklist đất chuyên trồng lúa (59/VBHN-BNNMT)
        if self.is_rice_land:
            max_pct = get_value("RICE_MAX_LOWER_PCT", default=20.0)
            max_depth = get_value("RICE_MAX_DEPTH_CM", default=120.0)
            if (self.ty_le_ha_mat_bang or 0) > max_pct or (self.do_sau_cm or 0) > max_depth or self.anh_thuy_loi_lien_ke:
                if self.phat_hien_vi_pham == "Khong":
                    self.phat_hien_vi_pham = "Sai_Muc_Dich"


# phat_hien_vi_pham (kiểm tra) -> nhom_vi_pham (hồ sơ xử phạt)
INSPECTION_TO_VIOLATION_GROUP = {
    "Lan_Chiem": "Lan_Chiem_D13",
    "Sai_Muc_Dich": "Sai_Muc_Dich_D8_10",
    "Cho_Thue_Lai": "Cho_Thue_Lai_D18",
    "Bo_Hoang": "Bo_Hoang_D24",
}


@frappe.whitelist(methods=["POST"])
def create_violation_from_inspection(inspection: str) -> dict:
    """Lập hồ sơ xử phạt (PAAMS Land Violation, Dự thảo) từ một biên bản kiểm tra có phát hiện vi phạm.

    Điền sẵn thửa đất, nhóm vi phạm và đối tượng (bên thuê của hợp đồng nếu có). Mức phạt cơ bản, diện tích vi phạm
    và biên bản VPHC để cán bộ nhập sau: hệ thống không tự đề xuất mức phạt [CẦN KIỂM khung phạt pháp lý].
    Idempotent: đã có hồ sơ Dự thảo/đã duyệt cùng thửa và nhóm thì trả lại hồ sơ đó (created=False).
    """
    doc = frappe.get_doc("PAAMS Land Inspection", inspection)
    doc.check_permission("read")
    if not frappe.has_permission("PAAMS Land Violation", "create"):
        frappe.throw("Bạn không có quyền lập hồ sơ xử phạt.", frappe.PermissionError)
    group = INSPECTION_TO_VIOLATION_GROUP.get(doc.phat_hien_vi_pham)
    if not group:
        frappe.throw("Biên bản kiểm tra chưa ghi nhận vi phạm nên không thể lập hồ sơ xử phạt.")

    existing = frappe.db.get_value(
        "PAAMS Land Violation",
        {"thua_dat": doc.thua_dat, "nhom_vi_pham": group, "docstatus": ["<", 2]},
        "name",
    )
    if existing:
        return {"name": existing, "created": False}

    lessee = None
    if doc.hop_dong:
        lessee = frappe.db.get_value("PAAMS Land Lease", doc.hop_dong, "ben_thue_lessee")
    violation = frappe.get_doc(
        {
            "doctype": "PAAMS Land Violation",
            "thua_dat": doc.thua_dat,
            "nhom_vi_pham": group,
            "loai_chu_the": "Ca_Nhan",
            "doi_tuong": lessee,
            "ngay_lap_bien_ban": doc.ngay_kiem_tra,
        }
    )
    violation.insert()
    return {"name": violation.name, "created": True}
