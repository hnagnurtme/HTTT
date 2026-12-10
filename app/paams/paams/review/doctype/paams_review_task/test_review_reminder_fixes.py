import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, getdate

from paams.review.common import create_task
from paams.review.hooks import close_stale_maintenance_tasks
from paams.review.tasks import _remind_overdue_weekly


def _ref_location() -> str:
    return "UBND Xa A" if frappe.db.exists("Location", "UBND Xa A") else "All Locations"


def _insert_maintenance_task(log_name: str, level: str, due_date: str) -> str:
    """Insert a task pointing at a fake maintenance log (links not validated)."""
    doc = frappe.get_doc(
        {
            "doctype": "PAAMS Review Task",
            "task_type": "Maintenance_Due",
            "reference_doctype": "Asset Maintenance Log",
            "reference_name": log_name,
            "level": level,
            "due_date": due_date,
            "status": "Mo",
        }
    )
    doc.flags.ignore_links = True
    doc.insert(ignore_permissions=True)
    return doc.name


class _FakeLog:
    """Minimal stand-in for an Asset Maintenance Log being saved."""

    def __init__(self, name, old_due, new_due):
        self.name = name
        self.due_date = new_due
        self._before = frappe._dict(due_date=old_due)

    def get_doc_before_save(self):
        return self._before


class TestReviewReminderFixes(FrappeTestCase):
    def test_overdue_lease_is_reminded_once_per_iso_week(self):
        task_name = create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name=_ref_location(),
            level="Qua_Han",
            due_date="2026-01-31",
            assigned_to="Administrator",
        )
        # Task created two weeks ago, so this week needs a fresh reminder.
        frappe.db.set_value(
            "PAAMS Review Task", task_name, "creation", add_days(getdate("2026-03-02"), -14), update_modified=False
        )
        ref_date = getdate("2026-03-02")

        def reminders():
            return frappe.get_all(
                "Notification Log",
                filters={
                    "document_name": task_name,
                    "subject": ["like", "[QUÁ HẠN - nhắc lại 2026-W10]%"],
                },
                pluck="name",
            )

        _remind_overdue_weekly(task_name, "HD-TEST", 30, ref_date)
        first = reminders()
        self.assertTrue(first)

        _remind_overdue_weekly(task_name, "HD-TEST", 31, add_days(ref_date, 1))
        self.assertEqual(len(reminders()), len(first))

    def test_no_reminder_when_task_closed(self):
        task_name = create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name=_ref_location(),
            level="Qua_Han",
            due_date="2026-02-28",
            assigned_to="Administrator",
        )
        frappe.db.set_value("PAAMS Review Task", task_name, "status", "Bo_Qua", update_modified=False)
        _remind_overdue_weekly(task_name, "HD-TEST", 10, getdate("2026-04-20"))
        self.assertFalse(
            frappe.db.exists("Notification Log", {"document_name": task_name, "subject": ["like", "[QUÁ HẠN - nhắc lại%"]})
        )

    def test_reschedule_closes_task_for_old_due_date_only(self):
        log_name = "AML-TEST-RESCHEDULE"
        old_task = _insert_maintenance_task(log_name, "Sap_Den_Han", "2026-05-10")
        current_task = _insert_maintenance_task(log_name, "Sap_Den_Han", "2026-05-25")

        close_stale_maintenance_tasks(_FakeLog(log_name, "2026-05-10", "2026-05-25"))

        self.assertEqual(frappe.db.get_value("PAAMS Review Task", old_task, "status"), "Bo_Qua")
        self.assertEqual(frappe.db.get_value("PAAMS Review Task", current_task, "status"), "Mo")

    def test_save_without_reschedule_keeps_tasks(self):
        log_name = "AML-TEST-NO-RESCHEDULE"
        task = _insert_maintenance_task(log_name, "Khan_Cap", "2026-06-01")
        close_stale_maintenance_tasks(_FakeLog(log_name, "2026-06-03", "2026-06-03"))
        self.assertEqual(frappe.db.get_value("PAAMS Review Task", task, "status"), "Mo")
