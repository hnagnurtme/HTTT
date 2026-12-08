import frappe
from frappe.model.document import Document
from frappe.utils import nowdate


class PAAMSLandParcel(Document):
    def validate(self):
        if (self.dien_tich or 0) <= 0:
            frappe.throw("Diện tích thửa đất phải lớn hơn 0 m².")

        if self.is_new() or self.dien_tich_con_lai is None:
            self.dien_tich_con_lai = self.dien_tich

        if self.dien_tich_con_lai < 0:
            frappe.throw("Diện tích quỹ 5% còn lại không được âm.")

        if self.physical_status == "Vacant_Clean" and not self.get("vacant_since_date"):
            self.vacant_since_date = nowdate()

        # BR-L01: Khóa cứng allow_red_book = 0 đối với đất thuộc quỹ 5% hoặc đang cho thuê
        if self.legal_status == "Active_5Percent_Fund" or self.physical_status == "Leased":
            self.allow_red_book = 0

        # Đồng bộ 2 chiều is_rice_land theo loai_dat
        self.is_rice_land = 1 if self.loai_dat == "Đất trồng lúa" else 0

        # Unique (to_ban_do, so_thua, dia_ban)
        duplicate = frappe.db.exists(
            "PAAMS Land Parcel",
            {
                "to_ban_do": self.to_ban_do,
                "so_thua": self.so_thua,
                "dia_ban": self.dia_ban,
                "name": ["!=", self.name],
            },
        )
        if duplicate:
            frappe.throw(
                f"Thửa đất Tờ {self.to_ban_do}, Thửa {self.so_thua} tại {self.dia_ban} đã tồn tại ({duplicate})."
            )

        # Không cho phép sửa trực tiếp physical_status trên form khi không có flag từ Status Change / Lease
        if not self.is_new() and not self.flags.allow_physical_status_change:
            old_status = frappe.db.get_value("PAAMS Land Parcel", self.name, "physical_status")
            if old_status and self.physical_status != old_status:
                frappe.throw(
                    "Không được sửa trực tiếp Hiện trạng thực tế trên hồ sơ thửa đất. "
                    "Hãy lập phiếu Biến động hiện trạng (PAAMS Land Status Change) hoặc thông qua Hợp đồng thuê đất."
                )
