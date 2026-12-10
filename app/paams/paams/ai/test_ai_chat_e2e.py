"""End-to-end verification tests: Zero Hallucination (AC-11..14, AC-16, AC-18, AC-19)."""

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.chat import ask
from paams.ai.rag import hybrid_search_chunks, index_document
from paams.ai.verifier import verify_grounded_answer


class TestAIChatE2E(FrappeTestCase):
    def setUp(self):
        if frappe.db.exists("DocType", "PAAMS Settings"):
            frappe.db.set_single_value("PAAMS Settings", "ai_chat_enabled", 1)
            frappe.db.set_single_value("PAAMS Settings", "ai_runtime_mode", "cloud_hybrid")
            frappe.clear_document_cache("PAAMS Settings", "PAAMS Settings")
        if not frappe.db.exists("Location", "UBND Xa A"):
            frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(ignore_permissions=True)
        if not frappe.db.exists("Location", "Thon E2E"):
            frappe.get_doc(
                {"doctype": "Location", "location_name": "Thon E2E", "is_group": 0, "parent_location": "UBND Xa A"}
            ).insert(ignore_permissions=True)

        existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": "98", "so_thua": "88", "dia_ban": "Thon E2E"})
        if existing:
            self.parcel = frappe.get_doc("PAAMS Land Parcel", existing)
        else:
            self.parcel = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Parcel",
                    "to_ban_do": "98",
                    "so_thua": "88",
                    "dia_ban": "Thon E2E",
                    "unit_type": "Xa",
                    "dien_tich": 1500,
                    "loai_dat": "Đất trồng lúa",
                    "legal_status": "Active_5Percent_Fund",
                    "physical_status": "Vacant_Clean",
                }
            ).insert(ignore_permissions=True)

    # AC-11: Out of scope rejected without touching DB or LLM
    def test_ac11_out_of_scope_rejected(self):
        with patch("paams.ai.chat.call_gateway_json") as mock_gw:
            res = ask("Giá vàng hôm nay bao nhiêu và hãy viết bài thơ về mùa thu?")
        self.assertEqual(res["status"], "Out_Of_Scope")
        mock_gw.assert_not_called()

    # AC-12: Non-existent parcel returns Refused without calling LLM
    def test_ac12_missing_parcel_refused_without_llm(self):
        with patch("paams.ai.chat.call_gateway_json") as mock_gw:
            res = ask("Thửa THUA-99999 hiện có ai đang thuê không?")
        self.assertEqual(res["status"], "Refused")
        self.assertEqual(res["structured_cards"], [])
        mock_gw.assert_not_called()

    # AC-13: Post-Verifier catches hallucinated currency / record IDs and downgrades to Grounded Card
    def test_ac13_post_verifier_rejects_hallucinated_numbers_and_falls_back(self):
        evidence = [
            {
                "evidence_id": "E1",
                "tool": "get_land_parcel_overview",
                "doctype": "PAAMS Land Parcel",
                "name": self.parcel.name,
                "title": f"Thửa {self.parcel.name}",
                "data": {"thua_dat": self.parcel.name, "dien_tich_m2": 1500, "gia_thue_nam": 10300000},
            }
        ]
        ok_good, _ = verify_grounded_answer(
            f"Thửa {self.parcel.name} có diện tích 1500 m² và giá thuê 10.300.000 đ/năm [E1].",
            ["E1"],
            evidence,
        )
        self.assertTrue(ok_good)

        ok_bad_num, reason_num = verify_grounded_answer(
            f"Thửa {self.parcel.name} có giá thuê 999.000.000 đ/năm [E1].",
            ["E1"],
            evidence,
        )
        self.assertFalse(ok_bad_num)
        self.assertIn("999.000.000", reason_num)

        ok_bad_id, reason_id = verify_grounded_answer(
            f"Thửa {self.parcel.name} và HD-2026-8888 có diện tích 1500 m² [E1].",
            ["E1"],
            evidence,
        )
        self.assertFalse(ok_bad_id)
        self.assertIn("HD-2026-8888", reason_id)

        # Full ask() downgrade when gateway returns fabricated amount
        def fake_hallucinating_gateway(path, method="GET", payload=None, timeout_s=12):
            return {
                "answer_markdown": f"Thửa {self.parcel.name} rộng 88888 m² [E1].",
                "used_evidence_ids": ["E1"],
                "cannot_answer": False,
                "served_by_model": "gemini:gemini-2.5-flash",
                "failover_trace": [],
            }

        with patch("paams.ai.chat.resolve_gateway_base_url", return_value="http://ai-gateway:8090"), patch(
            "paams.ai.chat.call_gateway_json", side_effect=fake_hallucinating_gateway
        ):
            res = ask(f"Thông tin thửa {self.parcel.name}")

        self.assertEqual(res["status"], "Fallback")
        self.assertEqual(res["source"], "Deterministic_Fallback")
        self.assertIn("1500", res["answer_markdown"])
        self.assertNotIn("88888", res["answer_markdown"])
        self.assertGreater(len(res["structured_cards"]), 0)

    # AC-14 & AC-16: Gateway timeout/outage gracefully returns Grounded Card + records AI Footprint
    def test_ac14_ac16_gateway_outage_returns_grounded_card_and_footprint(self):
        with patch("paams.ai.chat.resolve_gateway_base_url", return_value="http://ai-gateway:8090"), patch(
            "paams.ai.chat.call_gateway_json", side_effect=RuntimeError("Gateway timeout")
        ):
            res = ask(f"Xem chi tiết thửa {self.parcel.name}")

        self.assertEqual(res["status"], "Fallback")
        self.assertEqual(res["source"], "Deterministic_Fallback")
        self.assertIn(self.parcel.name, res["answer_markdown"])
        self.assertTrue(res.get("footprint_id"))
        fp_op = frappe.db.get_value("PAAMS AI Footprint", res["footprint_id"], "operation_type")
        self.assertEqual(fp_op, "RAG_Chat")

    # AC-18: Embedding outage falls back to PostgreSQL FTS while respecting model_version isolation
    def test_ac18_rag_fts_fallback_when_embedding_unavailable(self):
        if frappe.db.db_type != "postgres":
            return
        index_document(
            source_doctype="PAAMS Legal Reference",
            source_name="73/2026/VBHN-Test",
            text="Xử phạt vi phạm đất đai tại Phường nhân đôi mức phạt cho hành vi lấn chiếm Điều 13, trần Chủ tịch xã 250 triệu đồng.",
            page=17,
            location=None,
            model_version="gemini-embedding-001",
            embedding=[0.01] * 1024,
        )
        with patch("paams.ai.rag._fetch_gateway_embedding", return_value=(None, None)):
            res = hybrid_search_chunks(query="phường nhân đôi lấn chiếm trần 250 triệu", source_type="Legal")
        self.assertFalse(res["insufficient_evidence"])
        self.assertEqual(res["search_mode"], "fts_fallback")
        self.assertGreater(len(res["citations"]), 0)

    # AC-19: 1-click PAAMS Settings switch propagates deployment_mode='on_premise' to gateway
    def test_ac19_settings_switch_propagates_on_premise_mode(self):
        if not frappe.db.exists("DocType", "PAAMS Settings"):
            return
        old_mode = frappe.db.get_single_value("PAAMS Settings", "ai_runtime_mode")
        try:
            frappe.db.set_single_value("PAAMS Settings", "ai_runtime_mode", "on_premise")
            frappe.clear_document_cache("PAAMS Settings", "PAAMS Settings")
            seen_modes = []

            def fake_local_gw(path, method="GET", payload=None, timeout_s=12):
                seen_modes.append((payload or {}).get("deployment_mode"))
                return {
                    "answer_markdown": f"Thửa {self.parcel.name} có diện tích 1500 m² [E1].",
                    "used_evidence_ids": ["E1"],
                    "cannot_answer": False,
                    "served_by_model": "ollama:qwen3:1.7b",
                    "failover_trace": ["ok:ollama:qwen3:1.7b"],
                }

            with patch("paams.ai.chat.resolve_gateway_base_url", return_value="http://ai-gateway:8090"), patch(
                "paams.ai.chat.call_gateway_json", side_effect=fake_local_gw
            ):
                res = ask(f"Thông tin thửa {self.parcel.name}")

            self.assertEqual(res["status"], "Success")
            self.assertEqual(res["source"], "AI_Local")
            self.assertIn("on_premise", seen_modes)
        finally:
            frappe.db.set_single_value("PAAMS Settings", "ai_runtime_mode", old_mode or "cloud_hybrid")
            frappe.clear_document_cache("PAAMS Settings", "PAAMS Settings")
