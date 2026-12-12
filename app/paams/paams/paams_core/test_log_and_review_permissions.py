import frappe
from frappe.tests.utils import FrappeTestCase


class TestOriginReviewAndLogPermissions(FrappeTestCase):
    def _roles_with(self, doctype, ptype):
        return {
            p.role
            for p in frappe.get_meta(doctype).permissions
            if p.get(ptype) and p.permlevel == 0
        }

    def test_origin_review_submit_only_for_leader_and_admin(self):
        roles = self._roles_with("PAAMS Land Origin Review", "submit")
        self.assertEqual(roles, {"PAAMS Leader", "PAAMS Admin"})

    def test_audit_and_footprint_have_no_write_or_delete(self):
        for dt in ("PAAMS Audit Log", "PAAMS AI Footprint"):
            for ptype in ("write", "delete", "cancel", "submit"):
                self.assertEqual(self._roles_with(dt, ptype), set(), f"{dt} must not grant {ptype}")

    def test_db_rejects_update_and_delete_on_audit_log(self):
        name = frappe.get_all("PAAMS Audit Log", limit=1, pluck="name")
        if not name:
            self.skipTest("no audit log row")
        for sql in (
            "UPDATE \"tabPAAMS Audit Log\" SET owner = owner WHERE name = %s",
            "DELETE FROM \"tabPAAMS Audit Log\" WHERE name = %s",
        ):
            with self.assertRaises(Exception):
                frappe.db.sql(sql, (name[0],))
            frappe.db.rollback()
