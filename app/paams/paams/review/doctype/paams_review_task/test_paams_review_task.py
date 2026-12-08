import frappe
from frappe.tests.utils import FrappeTestCase
from paams.review.common import create_task


class TestPAAMSReviewTask(FrappeTestCase):
    def test_create_task_dedup(self):
        first = create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name="UBND Xa A" if frappe.db.exists("Location", "UBND Xa A") else "All Locations",
            level="Canh_Bao",
            due_date="2026-12-31",
        )
        second = create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name="UBND Xa A" if frappe.db.exists("Location", "UBND Xa A") else "All Locations",
            level="Canh_Bao",
            due_date="2026-12-31",
        )
        self.assertEqual(first, second)

    def test_outcome_and_skip_reason_required(self):
        ref = "UBND Xa A" if frappe.db.exists("Location", "UBND Xa A") else "All Locations"
        task_name = create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name=ref,
            level="Khan_Cap",
            due_date="2026-11-30",
        )
        task = frappe.get_doc("PAAMS Review Task", task_name)
        task.status = "Da_Xong"
        with self.assertRaises(frappe.ValidationError):
            task.save()

        task.reload()
        task.status = "Bo_Qua"
        with self.assertRaises(frappe.ValidationError):
            task.save()

        task.reload()
        task.status = "Bo_Qua"
        task.skip_reason = "Đã xử lý ngoài hệ thống"
        task.save()
        self.assertEqual(task.status, "Bo_Qua")
