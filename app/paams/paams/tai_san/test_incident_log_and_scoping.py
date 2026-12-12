"""P1-5 (sự cố -> đợt bảo trì đột xuất, đợt dời lịch submit được) và P2-5 (lọc theo địa bàn cho tài sản)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate, nowdate

from paams.tai_san.hooks import CORRECTIVE_MAINTENANCE

TEST_USER = "paams-test-scope@nam-phuoc.local"


def _assets_without_plan(n: int = 2):
    """Tài sản đã duyệt, chưa có kế hoạch bảo trì, ở các địa bàn khác nhau."""
    rows = frappe.db.sql(
        """select a.name, a.location, a.company from `tabAsset` a
           left join `tabAsset Maintenance` m on m.name = a.name
           where m.name is null and a.docstatus = 1 and a.location is not null order by a.name""",
        as_dict=True,
    )
    picked, seen = [], set()
    for r in rows:
        if r.location in seen:
            continue
        seen.add(r.location)
        picked.append(r)
        if len(picked) == n:
            break
    return picked


def _make_user(email: str, roles: list[str], locations: list[str]):
    if frappe.db.exists("User", email):
        frappe.delete_doc("User", email, force=True, ignore_permissions=True)
    user = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": "Test Scope",
            "send_welcome_email": 0,
            "enabled": 1,
            "roles": [{"role": r} for r in roles],
        }
    ).insert(ignore_permissions=True)
    for loc in locations:
        frappe.get_doc(
            {"doctype": "User Permission", "user": email, "allow": "Location", "for_value": loc}
        ).insert(ignore_permissions=True)
    return user


def _make_plan(asset):
    team = frappe.db.get_value("Asset Maintenance Team", {"company": asset.company}, "name") or frappe.db.get_value(
        "Asset Maintenance Team", {}, "name"
    )
    member = frappe.db.get_value("Maintenance Team Member", {"parent": team}, "team_member")
    return frappe.get_doc(
        {
            "doctype": "Asset Maintenance",
            "asset_name": asset.name,
            "company": asset.company,
            "maintenance_team": team,
            "asset_maintenance_tasks": [
                {
                    "maintenance_task": "TEST bảo trì định kỳ",
                    "maintenance_type": "Preventive Maintenance",
                    "maintenance_status": "Planned",
                    "start_date": nowdate(),
                    "periodicity": "Quarterly",
                    "assign_to": member,
                }
            ],
        }
    ).insert(ignore_permissions=True)


class TestIncidentMaintenanceLog(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.assets = _assets_without_plan(2)
        if len(self.assets) < 2:
            self.skipTest("Cần ít nhất 2 tài sản ở 2 địa bàn chưa có kế hoạch bảo trì")

    def _incident(self, asset, muc_khan):
        return frappe.get_doc(
            {
                "doctype": "PAAMS Incident",
                "asset": asset.name,
                "muc_khan": muc_khan,
                "ket_luan": "Can_Sua",
                "mo_ta": "TEST sự cố mái dột",
            }
        ).insert(ignore_permissions=True)

    def test_incident_log_is_corrective_with_near_term_due_even_when_plan_is_preventive(self):
        asset = self.assets[0]
        plan = _make_plan(asset)  # dòng công việc Preventive, hạn theo chu kỳ (+3 tháng)
        officer = _make_user(TEST_USER, ["PAAMS Asset Officer"], [asset.location])

        inc = self._incident(asset, "Cao")
        inc.reload()
        self.assertTrue(inc.bao_tri_dot_xuat)
        log = frappe.get_doc("Asset Maintenance Log", inc.bao_tri_dot_xuat)
        self.assertEqual(log.maintenance_type, CORRECTIVE_MAINTENANCE)
        self.assertEqual(getdate(log.due_date), getdate(nowdate()))
        self.assertLess(
            getdate(log.due_date), getdate(frappe.db.get_value("Asset Maintenance Task", log.task, "next_due_date"))
        )

        # Lưu lại / ERPNext đồng bộ kế hoạch không được trả về Preventive hay hạn theo chu kỳ
        log.actions_performed = "cập nhật"
        log.save(ignore_permissions=True)
        plan.reload()
        plan.save(ignore_permissions=True)
        log.reload()
        self.assertEqual(log.maintenance_type, CORRECTIVE_MAINTENANCE)
        self.assertEqual(getdate(log.due_date), getdate(nowdate()))

        task = frappe.db.get_value(
            "PAAMS Review Task",
            {"reference_doctype": "Asset Maintenance Log", "reference_name": log.name},
            ["due_date", "assigned_to", "level"],
            as_dict=True,
        )
        self.assertIsNotNone(task)
        self.assertEqual(getdate(task.due_date), getdate(nowdate()))
        self.assertEqual(task.assigned_to, officer.name)
        self.assertEqual(task.level, "Khan_Cap")

    def test_incident_medium_urgency_due_in_three_days(self):
        asset = self.assets[1]
        _make_plan(asset)
        inc = self._incident(asset, "Trung_Binh")
        inc.reload()
        log = frappe.get_doc("Asset Maintenance Log", inc.bao_tri_dot_xuat)
        self.assertEqual(getdate(log.due_date), getdate(add_days(nowdate(), 3)))
        self.assertEqual(log.maintenance_type, CORRECTIVE_MAINTENANCE)

    def test_incident_on_asset_without_plan_creates_plan_and_single_corrective_log(self):
        asset = self.assets[1]
        self.assertFalse(frappe.db.exists("Asset Maintenance", {"asset_name": asset.name}))
        inc = self._incident(asset, "Cao")
        inc.reload()
        self.assertTrue(inc.bao_tri_dot_xuat, "Sự cố phải sinh được đợt bảo trì đột xuất")
        logs = frappe.get_all("Asset Maintenance Log", filters={"asset_maintenance": asset.name}, pluck="name")
        self.assertEqual(logs, [inc.bao_tri_dot_xuat])
        log = frappe.get_doc("Asset Maintenance Log", inc.bao_tri_dot_xuat)
        self.assertEqual(log.maintenance_type, CORRECTIVE_MAINTENANCE)
        self.assertEqual(getdate(log.due_date), getdate(nowdate()))

    def test_rescheduled_log_can_be_submitted(self):
        """Đợt đã dời lịch (có lý do) rồi nghiệm thu phải submit được; ERPNext tự dời hạn đợt kế tiếp không bị chặn."""
        asset = self.assets[0]
        _make_plan(asset)
        log_name = frappe.db.get_value("Asset Maintenance Log", {"asset_maintenance": asset.name}, "name")
        log = frappe.get_doc("Asset Maintenance Log", log_name)

        # Dời lịch thiếu lý do thì bị chặn
        log.paams_ngay_du_kien_moi = add_days(nowdate(), 5)
        with self.assertRaises(frappe.ValidationError):
            log.save(ignore_permissions=True)
        log.reload()

        log.paams_ngay_du_kien_moi = add_days(nowdate(), 5)
        log.paams_ly_do_doi_huy = "TEST chờ vật tư"
        log.save(ignore_permissions=True)
        self.assertEqual(getdate(log.due_date), getdate(add_days(nowdate(), 5)))

        log.maintenance_status = "Completed"
        log.completion_date = nowdate()
        log.save(ignore_permissions=True)
        log.reload()
        log.submit()
        self.assertEqual(log.docstatus, 1)


class TestAssetLocationScoping(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.assets = _assets_without_plan(2)
        if len(self.assets) < 2:
            self.skipTest("Cần ít nhất 2 tài sản ở 2 địa bàn chưa có kế hoạch bảo trì")

    def test_asset_officer_sees_only_own_location_for_plans_logs_and_movements(self):
        a, b = self.assets
        _make_plan(a)
        _make_plan(b)
        _make_user(TEST_USER, ["PAAMS Asset Officer"], [a.location])

        # Điều chuyển một tài sản ở mỗi địa bàn (nháp)
        movements = {}
        for asset in (a, b):
            mv = frappe.get_doc(
                {
                    "doctype": "Asset Movement",
                    "company": asset.company,
                    "purpose": "Transfer",
                    "transaction_date": nowdate(),
                    "assets": [
                        {
                            "asset": asset.name,
                            "source_location": asset.location,
                            "target_location": a.location if asset is b else b.location,
                        }
                    ],
                }
            ).insert(ignore_permissions=True)
            movements[asset.name] = mv
            self.assertEqual(mv.paams_location, asset.location)

        frappe.set_user(TEST_USER)
        try:
            plans = frappe.get_list("Asset Maintenance", pluck="name", limit_page_length=0)
            self.assertIn(a.name, plans)
            self.assertNotIn(b.name, plans)

            logs = frappe.get_list(
                "Asset Maintenance Log", fields=["asset_maintenance"], limit_page_length=0
            )
            visible_assets = {row.asset_maintenance for row in logs}
            self.assertIn(a.name, visible_assets)
            self.assertNotIn(b.name, visible_assets)

            moves = frappe.get_list("Asset Movement", pluck="name", limit_page_length=0)
            self.assertIn(movements[a.name].name, moves)
            self.assertNotIn(movements[b.name].name, moves)
        finally:
            frappe.set_user("Administrator")
