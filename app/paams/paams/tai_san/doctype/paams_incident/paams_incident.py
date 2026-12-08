import frappe
from frappe.model.document import Document
from frappe.utils import nowdate
from paams.review.common import create_task


class PAAMSIncident(Document):
    def validate(self):
        if self.asset and not self.location:
            self.location = frappe.db.get_value("Asset", self.asset, "location")

    def on_update(self):
        if self.ket_luan != "Can_Sua" or not self.asset:
            return

        # Nếu sự cố mức Cao -> cập nhật mức xuống cấp công trình thành Nghiêm trọng
        if self.muc_khan == "Cao" and frappe.db.has_column("Asset", "paams_muc_xuong_cap"):
            frappe.db.set_value("Asset", self.asset, "paams_muc_xuong_cap", "Xuống cấp nghiêm trọng")

        # Tạo việc rà soát bảo trì đột xuất (chống trùng theo dedup_key)
        level = "Khan_Cap" if self.muc_khan == "Cao" else "Sap_Den_Han"
        create_task(
            task_type="Maintenance_Due",
            reference_doctype="PAAMS Incident",
            reference_name=self.name,
            level=level,
            due_date=nowdate(),
            dia_ban=self.location,
            notes=f"Sự cố {self.name} trên {self.asset} cần sửa chữa đột xuất: {self.mo_ta}",
        )
