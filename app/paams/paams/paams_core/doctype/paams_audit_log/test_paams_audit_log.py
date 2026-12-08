import frappe
from frappe.tests.utils import FrappeTestCase
from paams.paams_core.api import get_dashboard_summary


class TestPAAMSAuditAndDashboard(FrappeTestCase):
    def test_audit_log_is_immutable_on_postgres(self):
        entry = frappe.get_doc(
            {
                "doctype": "PAAMS Audit Log",
                "actor": "Administrator",
                "action": "TEST_IMMUTABLE",
                "details": "Kiểm thử trigger chặn sửa/xóa",
            }
        ).insert(ignore_permissions=True)

        if frappe.db.db_type == "postgres":
            with self.assertRaises(Exception):
                frappe.db.sql(
                    'DELETE FROM "tabPAAMS Audit Log" WHERE name = %s',
                    (entry.name,),
                )
            frappe.db.rollback()

    def test_dashboard_summary_structure(self):
        summary = get_dashboard_summary()
        self.assertIn("land", summary)
        self.assertIn("assets", summary)
        self.assertIn("review", summary)
        self.assertIsInstance(summary["land"]["total_parcels"], int)
