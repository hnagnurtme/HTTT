import frappe
from frappe.tests.utils import FrappeTestCase

from paams.paams_core.api import apply_workflow_action, get_workflow_actions
from paams.dat_cong_ich.doctype.paams_land_lease.test_paams_land_lease import _ensure_test_location


def _ensure_user(email: str, role: str):
    if frappe.db.exists("User", email):
        return
    frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": email.split("@")[0],
            "enabled": 1,
            "send_welcome_email": 0,
            "roles": [{"role": role}],
        }
    ).insert(ignore_permissions=True)


class TestWorkflowActions(FrappeTestCase):
    OFFICER = "wf-officer@test.local"
    LEADER = "wf-leader@test.local"

    def setUp(self):
        frappe.flags.skip_auction_link = True
        _ensure_user(self.OFFICER, "PAAMS Land Officer")
        _ensure_user(self.LEADER, "PAAMS Leader")

    def tearDown(self):
        frappe.flags.skip_auction_link = False
        frappe.set_user("Administrator")

    def _draft_lease(self, so_thua):
        loc = _ensure_test_location()
        parcel = frappe.get_doc(
            {
                "doctype": "PAAMS Land Parcel",
                "to_ban_do": "96",
                "so_thua": so_thua,
                "dia_ban": loc,
                "dien_tich": 1000,
                "loai_dat": "Đất trồng lúa",
            }
        ).insert(ignore_permissions=True)
        return frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van C",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-01-01",
                "ngay_het_han": "2031-01-01",
                "gia_thue_nam": 5000000,
                "rent_schedule": [
                    {
                        "ky_thu": "2026",
                        "han_nop": "2026-03-31",
                        "so_tien_phai_nop": 5000000,
                        "trang_thai": "Da_Nop",
                        "so_bien_lai_nsnn": "BL-WF-001",
                    }
                ],
            }
        ).insert(ignore_permissions=True)

    def test_doctype_without_workflow_reports_none(self):
        parcel = frappe.get_all("PAAMS Land Parcel", limit=1, pluck="name")
        if not parcel:
            self.skipTest("no parcel")
        res = get_workflow_actions("PAAMS Land Parcel", parcel[0])
        self.assertFalse(res["has_workflow"])

    def test_officer_sees_only_submit_for_approval(self):
        lease = self._draft_lease("401")
        frappe.set_user(self.OFFICER)
        res = get_workflow_actions("PAAMS Land Lease", lease.name)
        self.assertTrue(res["has_workflow"])
        self.assertEqual(res["state"], "Dự thảo")
        self.assertEqual([a["action"] for a in res["actions"]], ["Trình duyệt ký"])

    def test_full_chain_officer_submits_leader_approves(self):
        lease = self._draft_lease("402")
        frappe.set_user(self.OFFICER)
        out = apply_workflow_action("PAAMS Land Lease", lease.name, "Trình duyệt ký")
        self.assertEqual(out["state"], "Chờ duyệt ký")
        self.assertEqual(out["docstatus"], 0)

        # Cán bộ không có hành động duyệt ở bước này, và gọi thẳng cũng bị chặn
        res = get_workflow_actions("PAAMS Land Lease", lease.name)
        self.assertEqual(res["actions"], [])
        with self.assertRaises(frappe.ValidationError):
            apply_workflow_action("PAAMS Land Lease", lease.name, "Phê duyệt & Ký HĐ")

        frappe.set_user(self.LEADER)
        res = get_workflow_actions("PAAMS Land Lease", lease.name)
        self.assertEqual({a["action"] for a in res["actions"]}, {"Phê duyệt & Ký HĐ", "Trả lại sửa"})
        out = apply_workflow_action("PAAMS Land Lease", lease.name, "Phê duyệt & Ký HĐ")
        self.assertEqual(out["state"], "Hiệu lực")
        self.assertEqual(out["docstatus"], 1)
        self.assertEqual(frappe.db.get_value("PAAMS Land Parcel", lease.thua_dat, "physical_status"), "Leased")
