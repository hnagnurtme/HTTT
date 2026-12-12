import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.rag import _local_hash_embedding, index_document, search_chunks
from paams.paams_core.integrity import verify_documents_integrity
from paams.paams_core.reports import (
    asset_overview_report,
    inventory_progress_report,
    land_status_report,
    lease_expiry_report,
    maintenance_cost_report,
    rent_collection_report,
)


class TestPhase3Extensions(FrappeTestCase):
    def test_incident_creates_review_task_when_needs_repair(self):
        any_asset = frappe.db.get_value("Asset", {}, "name")
        if not any_asset:
            return
        inc = frappe.get_doc(
            {
                "doctype": "PAAMS Incident",
                "asset": any_asset,
                "muc_khan": "Cao",
                "ket_luan": "Can_Sua",
                "mo_ta": "Mái nhà văn hóa bị dột nghiêm trọng sau mưa bão",
            }
        ).insert(ignore_permissions=True)

        inc.reload()
        if inc.bao_tri_dot_xuat:
            task_exists = frappe.db.exists(
                "PAAMS Review Task",
                {"reference_doctype": "Asset Maintenance Log", "reference_name": inc.bao_tri_dot_xuat},
            )
        else:
            task_exists = frappe.db.exists(
                "PAAMS Review Task",
                {"reference_doctype": "PAAMS Incident", "reference_name": inc.name},
            )
        self.assertTrue(task_exists)

    def test_rag_pgvector_indexing_citation_and_refusal(self):
        if frappe.db.db_type != "postgres":
            return

        # Test tự tạo địa bàn, không phụ thuộc dữ liệu seed của xã nào
        if not frappe.db.exists("Location", "Thon 1"):
            frappe.get_doc({"doctype": "Location", "location_name": "Thon 1", "is_group": 0}).insert(ignore_permissions=True)
        doc = frappe.get_doc(
            {
                "doctype": "PAAMS Document",
                "loai_tai_lieu": "Quyet_Dinh",
                "so_hieu": "QĐ-RAG-TEST-2026",
                "dia_ban": "Thon 1",
            }
        ).insert(ignore_permissions=True)

        text = "Quy định đấu giá cho thuê quỹ đất công ích 5 phần trăm thời hạn tối đa 10 năm theo Luật Đất đai 2024."
        # search_chunks dùng embedding băm cục bộ: index cùng loại để so khớp, không phụ thuộc gateway/Gemini
        chunk_id = index_document(
            source_doctype="PAAMS Document",
            source_name=doc.name,
            text=text,
            page=4,
            location=doc.dia_ban,
            embedding=_local_hash_embedding(text),
        )
        self.assertGreater(chunk_id, 0)

        res = search_chunks(
            query="thời hạn đấu giá cho thuê đất công ích 10 năm",
            location=doc.dia_ban,
            min_score=0.1,
        )
        self.assertFalse(res["insufficient_evidence"])
        self.assertTrue(any("#page=4" in c["citation"] for c in res["citations"]))

        # Unrelated query with high threshold must refuse cleanly
        refused = search_chunks(
            query="zzz_khong_ton_tai_xyz_99999",
            location=doc.dia_ban,
            min_score=0.95,
        )
        self.assertTrue(refused["insufficient_evidence"])

    def test_integrity_job_and_six_leader_reports(self):
        integrity = verify_documents_integrity()
        self.assertIn("checked", integrity)
        self.assertIsInstance(land_status_report(), list)
        self.assertIsInstance(lease_expiry_report(), list)
        self.assertIn("paid", rent_collection_report())
        self.assertIn("total_cost", maintenance_cost_report())
        self.assertIsInstance(inventory_progress_report(), list)
        self.assertIn("land_parcels", asset_overview_report())
