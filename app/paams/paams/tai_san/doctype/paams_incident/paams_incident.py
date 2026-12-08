import frappe
from frappe.model.document import Document
from frappe.utils import add_days, nowdate
from paams.review.common import create_task


class PAAMSIncident(Document):
    def validate(self):
        if self.asset and not self.location:
            self.location = frappe.db.get_value("Asset", self.asset, "location")

    def _create_emergency_maintenance_log(self) -> str | None:
        """D2.5.3: Chuyển sự cố thành đợt bảo trì đột xuất (Asset Maintenance Log) dùng lại luồng D2.3 & D2.4."""
        if self.bao_tri_dot_xuat and frappe.db.exists("Asset Maintenance Log", self.bao_tri_dot_xuat):
            return self.bao_tri_dot_xuat

        plan_name = frappe.db.get_value("Asset Maintenance", {"asset_name": self.asset}, "name")
        if not plan_name:
            company = frappe.db.get_value("Asset", self.asset, "company") or frappe.db.get_value("Company", {}, "name")
            team = frappe.db.get_value("Asset Maintenance Team", {}, "name")
            if not team and company:
                team_doc = frappe.get_doc(
                    {
                        "doctype": "Asset Maintenance Team",
                        "maintenance_team_name": "Tổ bảo trì UBND",
                        "company": company,
                    }
                ).insert(ignore_permissions=True)
                team = team_doc.name
            if company and team:
                plan = frappe.get_doc(
                    {
                        "doctype": "Asset Maintenance",
                        "asset_name": self.asset,
                        "company": company,
                        "maintenance_team": team,
                        "asset_maintenance_tasks": [
                            {
                                "maintenance_task": f"Sửa chữa sự cố {self.name}",
                                "maintenance_type": "Corrective",
                                "maintenance_status": "Planned",
                                "start_date": nowdate(),
                                "periodicity": "Monthly",
                                "next_due_date": nowdate(),
                            }
                        ],
                    }
                ).insert(ignore_permissions=True)
                plan_name = plan.name

        if not plan_name:
            return None

        due_date = nowdate() if self.muc_khan == "Cao" else add_days(nowdate(), 3)
        task_row_name = frappe.db.get_value("Asset Maintenance Task", {"parent": plan_name}, "name")
        log = frappe.get_doc(
            {
                "doctype": "Asset Maintenance Log",
                "asset_maintenance": plan_name,
                "asset_name": self.asset,
                "task": task_row_name,
                "task_name": f"Bảo trì đột xuất sự cố {self.name}",
                "maintenance_type": "Corrective",
                "maintenance_status": "Planned",
                "due_date": due_date,
                "actions_performed": self.mo_ta,
            }
        ).insert(ignore_permissions=True)
        self.db_set("bao_tri_dot_xuat", log.name, update_modified=False)
        return log.name

    def on_update(self):
        if self.ket_luan != "Can_Sua" or not self.asset:
            return

        # D2.5.4: Nếu sự cố mức Cao -> cập nhật mức xuống cấp công trình thành Nghiêm trọng
        if self.muc_khan == "Cao" and frappe.db.has_column("Asset", "paams_muc_xuong_cap"):
            frappe.db.set_value("Asset", self.asset, "paams_muc_xuong_cap", "Xuống cấp nghiêm trọng")

        # D2.5.3: Sinh đợt bảo trì đột xuất (Asset Maintenance Log) để chảy chung luồng D2.3 & D2.4
        log_name = self._create_emergency_maintenance_log()
        level = "Khan_Cap" if self.muc_khan == "Cao" else "Sap_Den_Han"
        if log_name:
            create_task(
                task_type="Maintenance_Due",
                reference_doctype="Asset Maintenance Log",
                reference_name=log_name,
                level=level,
                due_date=nowdate() if self.muc_khan == "Cao" else add_days(nowdate(), 3),
                dia_ban=self.location,
                notes=f"Đợt bảo trì đột xuất {log_name} từ sự cố {self.name} trên {self.asset}: {self.mo_ta}",
            )
        else:
            create_task(
                task_type="Maintenance_Due",
                reference_doctype="PAAMS Incident",
                reference_name=self.name,
                level=level,
                due_date=nowdate(),
                dia_ban=self.location,
                notes=f"Sự cố {self.name} trên {self.asset} cần sửa chữa đột xuất: {self.mo_ta}",
            )
