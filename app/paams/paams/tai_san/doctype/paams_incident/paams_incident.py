import frappe
from frappe.model.document import Document
from frappe.utils import nowdate
from paams.review.common import create_task
from paams.review.tasks import _find_assignee_for_role_and_location
from paams.tai_san.hooks import CORRECTIVE_MAINTENANCE, incident_due_date


class PAAMSIncident(Document):
    def validate(self):
        if self.asset and not self.location:
            self.location = frappe.db.get_value("Asset", self.asset, "location")

    def _create_emergency_maintenance_log(self) -> str | None:
        """D2.5.3: Chuyển sự cố thành đợt bảo trì đột xuất (Asset Maintenance Log) dùng lại luồng D2.3 & D2.4."""
        if self.bao_tri_dot_xuat and frappe.db.exists("Asset Maintenance Log", self.bao_tri_dot_xuat):
            return self.bao_tri_dot_xuat

        plan_name = frappe.db.get_value("Asset Maintenance", {"asset_name": self.asset}, "name")
        created_plan = False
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
            # ERPNext bắt buộc mỗi dòng công việc có người phụ trách thuộc tổ bảo trì
            member = frappe.db.get_value("Maintenance Team Member", {"parent": team}, "team_member") if team else None
            if company and team and member:
                plan = frappe.get_doc(
                    {
                        "doctype": "Asset Maintenance",
                        "asset_name": self.asset,
                        "company": company,
                        "maintenance_team": team,
                        "asset_maintenance_tasks": [
                            {
                                "maintenance_task": f"Sửa chữa sự cố {self.name}",
                                "maintenance_type": CORRECTIVE_MAINTENANCE,
                                "maintenance_status": "Planned",
                                "start_date": nowdate(),
                                "periodicity": "Monthly",
                                "next_due_date": nowdate(),
                                "assign_to": member,
                            }
                        ],
                    }
                ).insert(ignore_permissions=True)
                plan_name = plan.name
                created_plan = True

        if not plan_name:
            return None

        due_date = incident_due_date({"creation": self.creation, "muc_khan": self.muc_khan})
        task_row_name = frappe.db.get_value("Asset Maintenance Task", {"parent": plan_name}, "name")
        if created_plan:
            # Kế hoạch vừa tạo đã được ERPNext tự sinh sẵn một đợt cho dòng sửa chữa: dùng lại, không tạo đợt trùng
            auto_log = frappe.db.get_value(
                "Asset Maintenance Log",
                {"asset_maintenance": plan_name, "task": task_row_name, "maintenance_status": ["in", ["Planned", "Overdue"]]},
                "name",
            )
            if auto_log:
                log = frappe.get_doc("Asset Maintenance Log", auto_log)
                log.task_name = f"Bảo trì đột xuất sự cố {self.name}"
                log.actions_performed = self.mo_ta
                log.flags.paams_incident = {"name": self.name, "creation": self.creation, "muc_khan": self.muc_khan}
                log.save(ignore_permissions=True)
                self.db_set("bao_tri_dot_xuat", log.name, update_modified=False)
                return log.name

        log = frappe.get_doc(
            {
                "doctype": "Asset Maintenance Log",
                "asset_maintenance": plan_name,
                "asset_name": self.asset,
                "task": task_row_name,
                "task_name": f"Bảo trì đột xuất sự cố {self.name}",
                "maintenance_type": CORRECTIVE_MAINTENANCE,
                "maintenance_status": "Planned",
                "due_date": due_date,
                "actions_performed": self.mo_ta,
            }
        )
        # ERPNext fetch_from ghi đè maintenance_type/due_date theo dòng công việc của kế hoạch (Preventive,
        # hạn theo chu kỳ); cờ này báo cho hook validate đặt lại đúng giá trị sửa chữa đột xuất.
        log.flags.paams_incident = {"name": self.name, "creation": self.creation, "muc_khan": self.muc_khan}
        log.insert(ignore_permissions=True)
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
        # Người phụ trách: cán bộ tài sản của địa bàn; không có thì người báo sự cố nếu có vai trò phù hợp
        assignee = _find_assignee_for_role_and_location("PAAMS Asset Officer", self.location)
        if not assignee and self.owner and "PAAMS Asset Officer" in frappe.get_roles(self.owner):
            assignee = self.owner
        task_due = incident_due_date({"creation": self.creation, "muc_khan": self.muc_khan})
        if log_name:
            create_task(
                task_type="Maintenance_Due",
                reference_doctype="Asset Maintenance Log",
                reference_name=log_name,
                level=level,
                due_date=task_due,
                dia_ban=self.location,
                assigned_to=assignee,
                notes=f"Đợt bảo trì đột xuất {log_name} từ sự cố {self.name} trên {self.asset}: {self.mo_ta}",
            )
        else:
            create_task(
                task_type="Maintenance_Due",
                reference_doctype="PAAMS Incident",
                reference_name=self.name,
                level=level,
                due_date=task_due,
                dia_ban=self.location,
                assigned_to=assignee,
                notes=f"Sự cố {self.name} trên {self.asset} cần sửa chữa đột xuất: {self.mo_ta}",
            )
