import frappe
from frappe.model.document import Document


class PAAMSConditionAssessment(Document):
    def validate(self):
        if self.asset and not self.location:
            self.location = frappe.db.get_value("Asset", self.asset, "location")

    def on_update(self):
        if not self.asset or not frappe.db.exists("Asset", self.asset):
            return

        if frappe.db.has_column("Asset", "paams_muc_xuong_cap"):
            frappe.db.set_value("Asset", self.asset, "paams_muc_xuong_cap", self.muc_xuong_cap)

        # D2.1.3: Nếu Xuống cấp nghiêm trọng và chưa có Asset Maintenance đang mở -> tạo Notification Log gợi ý bảo trì
        if self.muc_xuong_cap == "Xuống cấp nghiêm trọng":
            has_plan = frappe.db.exists("Asset Maintenance", {"asset_name": self.asset})
            if not has_plan:
                target_user = self.nguoi_danh_gia or frappe.session.user
                frappe.get_doc(
                    {
                        "doctype": "Notification Log",
                        "for_user": target_user,
                        "type": "Alert",
                        "document_type": "Asset",
                        "document_name": self.asset,
                        "subject": f"Công trình {self.asset} xuống cấp nghiêm trọng — đề nghị lập Kế hoạch bảo trì.",
                    }
                ).insert(ignore_permissions=True)
