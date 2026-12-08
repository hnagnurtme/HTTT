import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.footprint import get_footprint_stats, record_footprint
from paams.ai.rag import search_chunks


class TestPAAMSAIFootprint(FrappeTestCase):
    def test_record_footprint_and_immutability(self):
        fp_name = record_footprint(
            operation_type="Digest",
            status="Fallback",
            source="Template",
            model="deterministic-template",
            prompt_version="digest_v1",
            latency_ms=42,
            pii_masked_count=3,
            masked_input={"tasks": ["RT-2026-00001"]},
            output={"item_count": 1},
            summary="Test footprint record without raw PII",
        )
        self.assertIsNotNone(fp_name)
        fp = frappe.get_doc("PAAMS AI Footprint", fp_name)
        self.assertEqual(len(fp.input_hash), 64)
        self.assertEqual(len(fp.output_hash), 64)
        self.assertEqual(fp.pii_masked_count, 3)

        if frappe.db.db_type == "postgres":
            with self.assertRaises(Exception):
                frappe.db.sql('DELETE FROM "tabPAAMS AI Footprint" WHERE name = %s', (fp_name,))
            frappe.db.rollback()

    def test_rag_records_footprint_and_stats(self):
        if frappe.db.db_type != "postgres":
            return
        before = frappe.db.count("PAAMS AI Footprint", {"operation_type": "RAG_Search"})
        search_chunks(query="tra cứu CCCD 048090001234 SĐT 0912345678", min_score=0.99)
        after = frappe.db.count("PAAMS AI Footprint", {"operation_type": "RAG_Search"})
        self.assertEqual(after, before + 1)

        latest = frappe.get_all(
            "PAAMS AI Footprint",
            filters={"operation_type": "RAG_Search"},
            fields=["status", "pii_masked_count"],
            order_by="creation desc",
            limit_page_length=1,
        )[0]
        self.assertEqual(latest.status, "Refused")
        self.assertGreaterEqual(latest.pii_masked_count, 2)

        stats = get_footprint_stats()
        self.assertGreaterEqual(stats["total_events"], 1)
        self.assertIn("RAG_Search", stats["by_operation"])
