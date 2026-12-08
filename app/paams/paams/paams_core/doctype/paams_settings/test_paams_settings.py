import frappe
from frappe.tests.utils import FrappeTestCase


class TestPAAMSSettings(FrappeTestCase):
    def test_defaults_and_validation(self):
        settings = frappe.get_single("PAAMS Settings")
        self.assertEqual(settings.lease_notice_days, 90)
        self.assertEqual(settings.lease_warning_days, 60)
        self.assertEqual(settings.lease_urgent_days, 30)
        self.assertEqual(settings.maintenance_due_days, 15)

        settings.lease_warning_days = 100
        with self.assertRaises(frappe.ValidationError):
            settings.save()
        frappe.db.rollback()
