import frappe
from frappe.model.document import Document


class PAAMSInventoryCampaign(Document):
    def validate(self):
        dup = frappe.db.exists(
            "PAAMS Inventory Campaign",
            {"dia_ban": self.dia_ban, "ky": self.ky, "name": ["!=", self.name]},
        )
        if dup:
            frappe.throw(f"Đợt kiểm kê kỳ {self.ky} cho địa bàn {self.dia_ban} đã tồn tại ({dup}).")

        items = self.inventory_items or []
        total = len(items)
        if total == 0:
            self.ty_le_hoan_thanh = 0.0
            self.so_sai_lech = 0
        else:
            checked = sum(1 for row in items if row.ket_qua and row.ket_qua != "Chua_Kiem")
            mismatches = sum(1 for row in items if row.ket_qua in ("Sai_Lech", "Khong_Tim_Thay"))
            self.ty_le_hoan_thanh = round((checked / total) * 100.0, 2)
            self.so_sai_lech = mismatches
            if checked == total and self.trang_thai == "Dang_Ra_Soat":
                self.trang_thai = "Hoan_Thanh"
