import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.digest import generate_digest_for_user
from paams.ai.pii import mask_pii, unmask_pii
from paams.review.common import create_task


class TestPAAMSAIDigest(FrappeTestCase):
    def test_pii_masking_and_unmasking(self):
        raw = "Ông Nguyễn Văn An, CCCD 048090001234, SĐT 0912345678, địa chỉ Thôn 1 Xã A."
        masked, token_map = mask_pii(raw, ["Nguyễn Văn An", "Thôn 1 Xã A"])
        self.assertNotIn("Nguyễn Văn An", masked)
        self.assertNotIn("048090001234", masked)
        self.assertNotIn("0912345678", masked)
        self.assertNotIn("Thôn 1 Xã A", masked)
        self.assertEqual(unmask_pii(masked, token_map), raw)

    def test_digest_fallback_to_template_when_gateway_unavailable(self):
        user = "diachinh@xa-a.local" if frappe.db.exists("User", "diachinh@xa-a.local") else "Administrator"
        ref = "UBND Xa A" if frappe.db.exists("Location", "UBND Xa A") else "All Locations"
        create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name=ref,
            level="Qua_Han",
            due_date="2026-01-15",
            assigned_to=user,
            escalated_to_leader=True,
            notes="Test overdue task for AI Digest fallback",
        )

        # Configure unreachable gateway URL to verify DoD-5 fallback
        settings = frappe.get_single("PAAMS Settings")
        old_url = settings.ai_gateway_url
        settings.ai_gateway_url = "http://127.0.0.1:59999/nonexistent"
        settings.ai_timeout_s = 1
        settings.save(ignore_permissions=True)

        try:
            digest_name = generate_digest_for_user(user, today="2026-02-01")
            self.assertIsNotNone(digest_name)
            digest = frappe.get_doc("PAAMS AI Digest", digest_name)
            self.assertEqual(digest.source, "Template")
            self.assertGreaterEqual(len(digest.items), 1)
            self.assertIn("AI Gateway fallback", digest.error_log)
        finally:
            settings.reload()
            settings.ai_gateway_url = old_url
            settings.ai_timeout_s = 15
            settings.save(ignore_permissions=True)

    def test_paams_ai_role_cannot_write_land_lease(self):
        # DoD-6: PAAMS AI role has read-only permission on PAAMS Land Lease
        perms = frappe.get_meta("PAAMS Land Lease").permissions
        ai_perms = [p for p in perms if p.role == "PAAMS AI"]
        self.assertEqual(len(ai_perms), 1)
        self.assertEqual(ai_perms[0].read, 1)
        self.assertEqual(ai_perms[0].write, 0)
        self.assertEqual(ai_perms[0].create, 0)
        self.assertEqual(ai_perms[0].submit, 0)
