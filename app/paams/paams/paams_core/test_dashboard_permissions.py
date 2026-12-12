import frappe
from frappe.tests.utils import FrappeTestCase

from paams.paams_core.api import get_dashboard_summary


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


class TestDashboardPermissions(FrappeTestCase):
    """Dashboard không được đổ lỗi khi vai trò không đọc được một nhóm DocType."""

    def tearDown(self):
        frappe.set_user("Administrator")

    def _summary_as(self, email: str, role: str) -> dict:
        _ensure_user(email, role)
        frappe.set_user(email)
        return get_dashboard_summary()

    def test_land_officer_gets_summary_without_error(self):
        data = self._summary_as("dash-land@test.local", "PAAMS Land Officer")
        self.assertIn("land", data)
        self.assertIn("assets", data)
        self.assertIsInstance(data["restricted_doctypes"], list)

    def test_asset_officer_gets_summary_without_error(self):
        data = self._summary_as("dash-asset@test.local", "PAAMS Asset Officer")
        self.assertEqual(data["land"]["active_leases"], 0)
        self.assertIn("PAAMS Land Lease", data["restricted_doctypes"])

    def test_leader_has_no_restricted_blocks(self):
        data = self._summary_as("dash-leader@test.local", "PAAMS Leader")
        self.assertEqual(data["restricted_doctypes"], [])
