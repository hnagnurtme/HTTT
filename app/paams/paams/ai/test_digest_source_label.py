"""P2-9: nhãn nguồn của Digest phải trung thực: gateway ghép câu theo quy tắc thì không được ghi là AI."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from paams.ai.digest import generate_digest_for_user
from paams.review.common import create_task


class TestDigestSourceLabel(FrappeTestCase):
    def _task_for_admin(self):
        loc = frappe.db.get_value("Location", {}, "name")
        if not loc:
            frappe.get_doc({"doctype": "Location", "location_name": "Thon Digest", "is_group": 0}).insert(
                ignore_permissions=True
            )
            loc = "Thon Digest"
        return create_task(
            task_type="Lease_Expiry",
            reference_doctype="Location",
            reference_name=loc,
            level="Qua_Han",
            due_date="2026-01-15",
            assigned_to="Administrator",
            escalated_to_leader=True,
            notes="Test nhãn nguồn digest",
        )

    def _digest(self, gateway_response):
        task = self._task_for_admin()
        resp = {"request_id": "req-1", "tom_tat": "<p>Tóm tắt</p>", "viec": [{"id": task, "vi_sao_gap": "a", "nen_lam": "b"}]}
        resp.update(gateway_response)
        with patch("paams.ai.rag.resolve_gateway_base_url", return_value="http://gateway.test"), patch(
            "paams.ai.digest._call_ai_gateway", return_value=resp
        ):
            name = generate_digest_for_user("Administrator", today="2026-02-01")
        return frappe.get_doc("PAAMS AI Digest", name)

    def test_rule_based_gateway_response_is_not_labelled_ai(self):
        digest = self._digest({})
        self.assertEqual(digest.source, "Rule_Engine")
        self.assertEqual(digest.model, "ai-gateway-rule-based")
        self.assertNotEqual(digest.source, "AI")

    def test_llm_response_is_labelled_ai(self):
        digest = self._digest({"served_by_model": "gemini:test-model"})
        self.assertEqual(digest.source, "AI")
        self.assertEqual(digest.model, "gemini:test-model")
