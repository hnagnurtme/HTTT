import hashlib
import math
import re
import time
import frappe
from paams.ai.footprint import record_footprint
from paams.ai.pii import mask_pii

EMBEDDING_DIM = 1024


def _local_hash_embedding(text: str, dim: int = EMBEDDING_DIM) -> list[float]:
    """Deterministic bag-of-tokens L2-normalized embedding fallback (no external API required)."""
    vec = [0.0] * dim
    tokens = re.findall(r"\w+", (text or "").lower())
    for tok in tokens:
        h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest(), 16)
        idx = h % dim
        sign = 1.0 if ((h >> 8) & 1) == 0 else -1.0
        vec[idx] += sign

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def _allowed_locations() -> list[str] | None:
    """Locations the user is restricted to via User Permission; None = unrestricted."""
    from frappe.core.doctype.user_permission.user_permission import get_user_permissions

    if frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles():
        return None
    perms = get_user_permissions(frappe.session.user).get("Location") or []
    return [p.get("doc") for p in perms if p.get("doc")] or None


def _vec_literal(vec: list[float]) -> str:
    return "[" + ",".join(f"{float(x):.6f}" for x in vec) + "]"


def index_document(
    *,
    source_doctype: str,
    source_name: str,
    text: str,
    page: int = 1,
    location: str | None = None,
    model_version: str = "local-hash-v1",
    embedding: list[float] | None = None,
) -> int:
    """Index a text chunk into PostgreSQL paams_chunk (pgvector HNSW)."""
    if frappe.db.db_type != "postgres":
        frappe.throw("RAG paams_chunk yêu cầu PostgreSQL + pgvector.")

    vec = embedding or _local_hash_embedding(text)
    if len(vec) != EMBEDDING_DIM:
        frappe.throw(f"Embedding phải có đúng {EMBEDDING_DIM} chiều.")

    content_hash = hashlib.sha256((text or "").encode("utf-8")).hexdigest()
    vec_str = _vec_literal(vec)

    row = frappe.db.sql(
        """
        INSERT INTO paams_chunk (source_doctype, source_name, page, content, content_hash, model_version, location, embedding)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
        RETURNING id;
        """,
        (source_doctype, source_name, int(page), text, content_hash, model_version, location, vec_str),
    )
    return int(row[0][0])


@frappe.whitelist()
def search_chunks(
    query: str,
    location: str | None = None,
    top_k: int = 5,
    min_score: float = 0.15,
    query_embedding: list[float] | None = None,
) -> dict:
    """D3.7: Truy hồi văn bản có lọc quyền (Location + frappe.has_permission), trích trang & từ chối khi thiếu căn cứ."""
    start = time.monotonic()
    masked_query, pii_tokens = mask_pii(query or "")
    if frappe.db.db_type != "postgres":
        return {"insufficient_evidence": True, "citations": [], "message": "pgvector không khả dụng."}

    if query_embedding is not None and len(query_embedding) != EMBEDDING_DIM:
        frappe.throw(f"query_embedding phải có đúng {EMBEDDING_DIM} chiều.")
    # Nhúng truy vấn đã che PII, không nhúng văn bản gốc
    vec = query_embedding or _local_hash_embedding(masked_query)
    vec_str = _vec_literal(vec)
    limit = max(1, min(int(top_k or 5) * 10, 100))

    # Phạm vi địa bàn lấy từ User Permission của người dùng, không tin tham số client
    allowed = _allowed_locations()
    scope = [location] if location else None
    if allowed is not None:
        scope = [loc for loc in (scope or allowed) if loc in allowed]
        if not scope:
            return {
                "insufficient_evidence": True,
                "citations": [],
                "message": "Không tìm thấy căn cứ văn bản trong phạm vi quyền truy cập hiện tại.",
            }

    if scope:
        rows = frappe.db.sql(
            """
            SELECT id, source_doctype, source_name, page, content, location,
                   (1 - (embedding <=> %s::vector)) AS score
            FROM paams_chunk
            WHERE location IN %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (vec_str, tuple(scope), vec_str, limit),
            as_dict=True,
        )
    else:
        rows = frappe.db.sql(
            """
            SELECT id, source_doctype, source_name, page, content, location,
                   (1 - (embedding <=> %s::vector)) AS score
            FROM paams_chunk
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (vec_str, vec_str, limit),
            as_dict=True,
        )

    citations = []
    for r in rows:
        score = float(r.get("score") or 0.0)
        if score < float(min_score):
            continue
        # Bắt buộc kiểm tra frappe.has_permission trước khi đưa kết quả ra ngoài
        if not frappe.db.exists(r["source_doctype"], r["source_name"]):
            continue
        if not frappe.has_permission(r["source_doctype"], "read", r["source_name"]):
            continue
        citations.append(
            {
                "id": r["id"],
                "source_doctype": r["source_doctype"],
                "source_name": r["source_name"],
                "page": r["page"],
                "citation": f"{r['source_doctype']} {r['source_name']}#page={r['page']}",
                "score": round(score, 4),
                "excerpt": r["content"][:400],
            }
        )
        if len(citations) >= int(top_k or 5):
            break

    if not citations:
        result = {
            "insufficient_evidence": True,
            "citations": [],
            "message": "Không tìm thấy căn cứ văn bản đạt ngưỡng tin cậy trong phạm vi quyền truy cập hiện tại.",
        }
        record_footprint(
            operation_type="RAG_Search",
            status="Refused",
            source="pgvector_RAG",
            model="local-hash-v1",
            latency_ms=int((time.monotonic() - start) * 1000),
            pii_masked_count=len(pii_tokens),
            masked_input={"query": masked_query, "location": location},
            output=result,
            summary=f"RAG từ chối do thiếu căn cứ đạt ngưỡng {min_score} (location={location or 'all'}).",
        )
        return result

    result = {
        "insufficient_evidence": False,
        "citations": citations,
        "message": f"Tìm thấy {len(citations)} trích dẫn phù hợp.",
    }
    record_footprint(
        operation_type="RAG_Search",
        status="Success",
        source="pgvector_RAG",
        model="local-hash-v1",
        latency_ms=int((time.monotonic() - start) * 1000),
        pii_masked_count=len(pii_tokens),
        masked_input={"query": masked_query, "location": location},
        output={"citation_count": len(citations), "citations": [c["citation"] for c in citations]},
        summary=f"RAG trả về {len(citations)} trích dẫn hợp lệ (location={location or 'all'}).",
    )
    return result
