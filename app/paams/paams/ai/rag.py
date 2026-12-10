import hashlib
import json
import math
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
import frappe
from frappe.utils import cint, flt
from paams.ai.footprint import record_footprint
from paams.ai.pii import mask_pii
from paams.ai.policy_guard import strip_accents

EMBEDDING_DIM = 1024

LEGAL_CORPUS_CHUNKS = [
    (
        "LĐĐ 31/2024/QH15 — Đ.179 K.3 & Đ.101, Đ.103, Đ.107",
        6,
        "https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/9/31-2024-qh15_3.pdf#page=6",
        "Đất nông nghiệp sử dụng vào mục đích công ích (quỹ đất 5%) do UBND cấp xã quản lý: cho cá nhân tại địa phương thuê để sản xuất nông nghiệp, nuôi trồng thủy sản theo hình thức đấu giá; thời hạn thuê tối đa không quá 10 năm mỗi lần, trả tiền thuê đất hằng năm (Đ.179 K.3 Luật Đất đai 31/2024/QH15). Không cấp Giấy chứng nhận QSDĐ cho phần đất công ích đang cho thuê. Khi Nhà nước thu hồi đất công ích, người thuê không được bồi thường về đất, chỉ được bồi thường chi phí đầu tư vào đất còn lại và cây trồng vật nuôi hợp pháp chưa thu hoạch (Đ.101, Đ.107).",
    ),
    (
        "LĐĐ 31/2024/QH15 — Đ.124 K.6 & Đ.125 K.6 (Đấu giá & Cửa sổ 12 tháng)",
        33,
        "https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/9/31-2024-qh15_2.pdf#page=33",
        "Các trường hợp đấu giá quyền sử dụng đất không thành theo Khoản 6 Điều 125 LĐĐ 2024 gồm: hết thời hạn đăng ký mà chỉ có 01 người đăng ký; hoặc nhiều người đăng ký nhưng chỉ có 01 người tham gia cuộc đấu giá hoặc chỉ có 01 người trả giá hoặc chỉ có 01 người trả giá hợp lệ. Cấm trao đất khi dưới 2 người dự phiên và trả giá hợp lệ. Theo Khoản 6 Điều 124 LĐĐ 2024, chỉ khi đấu giá 02 lần không thành do không có người tham gia hoặc chỉ có 01 người đăng ký (điểm b K.6 Đ.125) mới được mở cửa sổ 12 tháng để cho thuê không đấu giá kể từ ngày đấu giá không thành lần 2.",
    ),
    (
        "Luật Đấu giá tài sản 37/2024/QH15 — Đ.39, Đ.49, Đ.52, Đ.70, Đ.72 & 46/VBHN Đ.56",
        21,
        "https://datafiles.chinhphu.vn/cpp/files/vbpq/2024/9/37-2024-qh15.pdf#page=21",
        "Đấu giá cho thuê đất công ích 5%: tiền đặt trước từ 5% đến 20% giá khởi điểm; chi phí tổ chức đấu giá không vượt quá 10% giá khởi điểm (Đ.56 46/VBHN-BNNMT). Người trúng đấu giá ký hợp đồng thuê đất với Chủ tịch UBND cấp xã; tiền đặt cọc được đối trừ vào tiền thuê đất kỳ đầu. Nếu người trúng bỏ cọc sẽ hủy kết quả, tịch thu tiền đặt cọc nộp NSNN và bị cấm tham gia đấu giá từ 06 tháng đến 05 năm (Đ.70, Đ.72 Luật 37/2024).",
    ),
    (
        "NQ 254/2025/QH15 Đ.3 & NĐ 88/2024 Đ.17, NĐ 226/2025 (Thu hồi & Bồi thường)",
        18,
        "https://tulieuvankien.dangcongsan.vn/upload/3000006/20251024/324bf64e2f4b60fb0f7c9983da48d28988nd.signed.pdf#page=18",
        "Thu hồi đất nông nghiệp công ích 5%: thông báo thu hồi đất phải gửi chậm nhất 60 ngày trước khi ban hành quyết định thu hồi (Điều 3 Nghị quyết 254/2025/QH15). Chi phí đầu tư vào đất còn lại tính theo công thức Điều 17 NĐ 88/2024 (sửa bởi NĐ 226/2025): P = ((P1 + P2 + P3 + P4) / T1) × T2 quy đổi theo giá thị trường tại thời điểm duyệt phương án (nếu đầu tư sau ngày thuê thì T1 tính từ ngày đầu tư đến hết hạn hợp đồng), cộng hoàn trả tiền thuê trả trước chưa sử dụng và bồi thường cây trồng vật nuôi.",
    ),
    (
        "73/2026/VBHN-NĐ-BNNMT & NĐ 281/2026 — Xử phạt VPHC đất đai (×2 Phường, ×2 Tổ chức, Trần 250tr/500tr)",
        17,
        "https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/7/73-vbhn-bnnmt.signed.pdf#page=17",
        "Xử phạt vi phạm hành chính đất đai theo 73/2026/VBHN-NĐ-BNNMT và NĐ 281/2026 (hiệu lực 31/08/2026): Mức phạt tiền đối với Tổ chức bằng 02 lần (×2) mức phạt tiền đối với Cá nhân có cùng hành vi (K.2 Đ.5 Tr.5); hộ gia đình/vợ chồng chung QSDĐ tính như 1 cá nhân. Tại Phường và Đặc khu đô thị, nhân đôi (×2) mức phạt CHỈ áp dụng cho hành vi lấn chiếm đất (Đ.13 K.6) và chuyển mục đích đất lúa/đất nông nghiệp sang đất phi nông nghiệp (Đ.8 K.4, Đ.10 K.3); KHÔNG nhân đôi địa bàn với hành vi cho thuê lại trái phép (Đ.18) và bỏ hoang đất (Đ.24). Trần thẩm quyền Chủ tịch UBND cấp xã từ 31/08/2026 là 250 triệu đồng (cá nhân) và 500 triệu đồng (tổ chức); vượt trần phải chuyển Chủ tịch UBND cấp tỉnh (Đ.30, Đ.6 NĐ 281). Khi nộp lại số lợi bất hợp pháp (Đ.18) được khấu trừ tiền sử dụng đất/tiền thuê đất đã nộp NSNN (Đ.3 NĐ 281). Đất bỏ hoang Đ.24 có 60 ngày khắc phục; trường hợp bất khả kháng (K.9 Đ.81 LĐĐ) được miễn phạt và nghiêm cấm thu hồi.",
    ),
    (
        "NĐ 103/2024/NĐ-CP Đ.26, Đ.32 & NĐ 112/2024 (Đất trồng lúa & CPI 5 năm)",
        49,
        "https://tulieuvankien.dangcongsan.vn/upload/3000006/20251024/29ac91cd14c7c0d4f2c5c383c2c2d098103-nd.signed.pdf#page=49",
        "Hợp đồng thuê đất trả tiền hằng năm có thời hạn trên 5 năm phải rà soát điều chỉnh đơn giá thuê theo chỉ số giá tiêu dùng CPI chu kỳ 5 năm (nhắc việc tại tháng thứ 57, Đ.32 NĐ 103/2024/NĐ-CP). Kiểm tra đất chuyên trồng lúa theo NĐ 112/2024: diện tích hạ mặt bằng/cải tạo không vượt quá 20% diện tích, độ sâu không quá 120 cm, không ảnh hưởng công trình thủy lợi liền kề và phải đăng ký chuyển đổi cơ cấu cây trồng với UBND cấp xã.",
    ),
]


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


def resolve_gateway_base_url() -> str:
    url = ""
    if frappe.db.exists("DocType", "PAAMS Settings"):
        url = (frappe.db.get_value("PAAMS Settings", None, "ai_gateway_url") or "").strip()
    if not url:
        url = (os.environ.get("PAAMS_AI_GATEWAY_URL") or "").strip()
    if not url:
        return ""
    for suffix in ("/v1/digest", "/v1/chat/plan", "/v1/chat/synthesize", "/v1/embed", "/"):
        if url.endswith(suffix) and suffix != "/":
            url = url[: -len(suffix)]
    return url.rstrip("/")


def call_gateway_json(path: str, method: str = "GET", payload: dict | None = None, timeout_s: int = 12) -> dict:
    base_url = resolve_gateway_base_url()
    if not base_url:
        raise RuntimeError("AI Gateway URL chưa được cấu hình.")
    headers = {"Content-Type": "application/json"}
    token = (frappe.conf.get("paams_ai_gateway_token") or os.environ.get("PAAMS_GATEWAY_TOKEN") or "").strip()
    if token:
        headers["X-Paams-Token"] = token
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_gateway_embedding(text: str, deployment_mode: str | None = None) -> tuple[list[float] | None, str | None]:
    clean = (text or "").strip()
    if not clean:
        return None, None
    mode = deployment_mode or "cloud_hybrid"
    cache_key = f"paams:emb:{mode}:{hashlib.sha256(clean.encode('utf-8')).hexdigest()}"
    try:
        cached = frappe.cache().get_value(cache_key)
        if cached and isinstance(cached, dict) and len(cached.get("embedding") or []) == EMBEDDING_DIM:
            return cached["embedding"], cached.get("model_version")
    except Exception:
        pass

    base_url = resolve_gateway_base_url()
    if not base_url:
        return None, None
    try:
        resp = call_gateway_json(
            "/v1/embed",
            method="POST",
            payload={"text": clean, "deployment_mode": mode},
            timeout_s=8,
        )
        vec = resp.get("embedding") or []
        ver = resp.get("model_version")
        if len(vec) == EMBEDDING_DIM and ver:
            try:
                frappe.cache().set_value(cache_key, {"embedding": vec, "model_version": ver}, expires_in_sec=86400)
            except Exception:
                pass
            return vec, ver
    except Exception:
        return None, None
    return None, None


def index_document(
    *,
    source_doctype: str,
    source_name: str,
    text: str,
    page: int = 1,
    location: str | None = None,
    model_version: str = "local-hash-v1",
    embedding: list[float] | None = None,
    external_url: str | None = None,
) -> int:
    """Index a text chunk into PostgreSQL paams_chunk (pgvector HNSW + FTS tsvector)."""
    if frappe.db.db_type != "postgres":
        frappe.throw("RAG paams_chunk yêu cầu PostgreSQL + pgvector.")

    vec = embedding
    if vec is None:
        gw_vec, gw_ver = _fetch_gateway_embedding(text)
        if gw_vec is not None and gw_ver:
            vec = gw_vec
            model_version = gw_ver
        else:
            vec = _local_hash_embedding(text)

    if len(vec) != EMBEDDING_DIM:
        frappe.throw(f"Embedding phải có đúng {EMBEDDING_DIM} chiều.")

    content_hash = hashlib.sha256((text or "").encode("utf-8")).hexdigest()
    existing = frappe.db.sql(
        """
        SELECT id FROM paams_chunk
        WHERE source_doctype = %s AND source_name = %s AND page = %s
          AND content_hash = %s AND coalesce(model_version, '') = %s
        LIMIT 1;
        """,
        (source_doctype, source_name, int(page), content_hash, model_version),
    )
    if existing:
        return int(existing[0][0])

    vec_str = _vec_literal(vec)
    tsv_text = f"{text or ''} {strip_accents(text or '')}".strip()

    row = frappe.db.sql(
        """
        INSERT INTO paams_chunk (
            source_doctype, source_name, page, content, content_hash,
            model_version, location, embedding, search_tsv, external_url
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector, to_tsvector('simple', %s), %s)
        RETURNING id;
        """,
        (source_doctype, source_name, int(page), text, content_hash, model_version, location, vec_str, tsv_text, external_url),
    )
    return int(row[0][0])


def _is_row_permitted(row: dict) -> bool:
    src_dt = row.get("source_doctype")
    src_name = row.get("source_name")
    if src_dt in ("PAAMS Legal Reference", "PAAMS Legal Policy"):
        if src_dt == "PAAMS Legal Policy":
            return not frappe.db.exists("PAAMS Legal Policy", src_name) or frappe.has_permission("PAAMS Legal Policy", "read", src_name)
        return True
    if not src_dt or not src_name:
        return False
    if not frappe.db.exists(src_dt, src_name):
        return False
    return bool(frappe.has_permission(src_dt, "read", src_name))


def _location_sql_clause(scope: list[str] | None, include_shared_legal: bool) -> tuple[str, list]:
    if not scope:
        return "TRUE", []
    if include_shared_legal:
        return "(location IN %s OR (location IS NULL AND source_doctype IN ('PAAMS Legal Reference', 'PAAMS Legal Policy')))", [tuple(scope)]
    return "location IN %s", [tuple(scope)]


def _fts_candidates(masked_query: str, loc_sql: str, loc_params: list, src_filter_sql: str, limit: int) -> list[dict]:
    norm_q = strip_accents(masked_query)
    combined_q = f"{masked_query} {norm_q}".strip()
    tokens = [t for t in re.findall(r"[a-z0-9]{2,}", norm_q) if t not in {"cua", "cho", "nhu", "the", "nao", "bao", "nhieu", "khong", "duoc", "theo", "quy", "dinh", "hoi", "ve", "la", "gi", "co"}]
    ts_query_expr = " | ".join(tokens[:12])

    rows = []
    if ts_query_expr:
        rows = frappe.db.sql(
            f"""
            SELECT id, source_doctype, source_name, page, content, location, external_url,
                   ts_rank_cd(coalesce(search_tsv, to_tsvector('simple', coalesce(content, ''))), to_tsquery('simple', %s)) AS fts_score
            FROM paams_chunk
            WHERE {loc_sql} {src_filter_sql}
              AND coalesce(search_tsv, to_tsvector('simple', coalesce(content, ''))) @@ to_tsquery('simple', %s)
            ORDER BY fts_score DESC
            LIMIT %s;
            """,
            (ts_query_expr, *loc_params, ts_query_expr, limit),
            as_dict=True,
        )
    if not rows:
        rows = frappe.db.sql(
            f"""
            SELECT id, source_doctype, source_name, page, content, location, external_url,
                   ts_rank_cd(to_tsvector('simple', coalesce(content, '')), plainto_tsquery('simple', %s)) AS fts_score
            FROM paams_chunk
            WHERE {loc_sql} {src_filter_sql}
              AND to_tsvector('simple', coalesce(content, '')) @@ plainto_tsquery('simple', %s)
            ORDER BY fts_score DESC
            LIMIT %s;
            """,
            (combined_q, *loc_params, combined_q, limit),
            as_dict=True,
        )
    return rows


@frappe.whitelist()
def hybrid_search_chunks(
    query: str,
    location: str | None = None,
    top_k: int = 5,
    min_score: float | None = None,
    source_type: str | None = None,
    deployment_mode: str | None = None,
) -> dict:
    """Hybrid Vector (strict model_version isolation) + PostgreSQL FTS (RRF) with automatic 429/on_premise FTS fallback."""
    start = time.monotonic()
    masked_query, pii_tokens = mask_pii(query or "")
    if frappe.db.db_type != "postgres":
        return {"insufficient_evidence": True, "citations": [], "search_mode": "unavailable", "message": "pgvector không khả dụng."}

    allowed = _allowed_locations()
    scope = [location] if location else None
    if allowed is not None:
        scope = [loc for loc in (scope or allowed) if loc in allowed]
        if not scope:
            return {
                "insufficient_evidence": True,
                "citations": [],
                "search_mode": "blocked",
                "message": "Không tìm thấy căn cứ văn bản trong phạm vi quyền truy cập hiện tại.",
            }

    src_filter_sql = ""
    if source_type == "Legal":
        src_filter_sql = "AND source_doctype IN ('PAAMS Legal Reference', 'PAAMS Legal Policy')"
    elif source_type == "Document":
        src_filter_sql = "AND source_doctype = 'PAAMS Document'"

    include_shared = source_type != "Document"
    loc_sql, loc_params = _location_sql_clause(scope, include_shared_legal=include_shared)
    fetch_limit = max(1, min(cint(top_k or 5) * 8, 60))

    vec, active_model = _fetch_gateway_embedding(masked_query, deployment_mode=deployment_mode)
    vec_rows: list[dict] = []
    if vec is not None and active_model:
        vec_str = _vec_literal(vec)
        vec_rows = frappe.db.sql(
            f"""
            SELECT id, source_doctype, source_name, page, content, location, external_url,
                   (1 - (embedding <=> %s::vector)) AS vec_score
            FROM paams_chunk
            WHERE {loc_sql} {src_filter_sql}
              AND coalesce(model_version, '') = %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s;
            """,
            (vec_str, *loc_params, active_model, vec_str, fetch_limit),
            as_dict=True,
        )

    fts_rows = _fts_candidates(masked_query, loc_sql, loc_params, src_filter_sql, fetch_limit)

    # Reciprocal Rank Fusion (RRF k=60)
    rrf_k = 60.0
    by_id: dict[int, dict] = {}
    scores: dict[int, float] = {}

    effective_min = flt(min_score if min_score is not None else 0.30)
    for rank, r in enumerate(vec_rows, start=1):
        if flt(r.get("vec_score")) < effective_min:
            continue
        rid = int(r["id"])
        by_id[rid] = r
        scores[rid] = scores.get(rid, 0.0) + (1.0 / (rrf_k + rank)) + flt(r.get("vec_score")) * 0.1

    for rank, r in enumerate(fts_rows, start=1):
        rid = int(r["id"])
        by_id.setdefault(rid, r)
        scores[rid] = scores.get(rid, 0.0) + (1.0 / (rrf_k + rank)) + min(0.5, flt(r.get("fts_score"))) * 0.1

    ranked_ids = sorted(scores.keys(), key=lambda rid: scores[rid], reverse=True)
    citations = []
    for rid in ranked_ids:
        r = by_id[rid]
        if not _is_row_permitted(r):
            continue
        citations.append(
            {
                "id": rid,
                "source_doctype": r["source_doctype"],
                "source_name": r["source_name"],
                "page": r["page"],
                "citation": f"{r['source_name']}#page={r['page']}"
                if r["source_doctype"] == "PAAMS Legal Reference"
                else f"{r['source_doctype']} {r['source_name']}#page={r['page']}",
                "external_url": r.get("external_url"),
                "score": round(scores[rid], 4),
                "excerpt": (r["content"] or "")[:650],
            }
        )
        if len(citations) >= cint(top_k or 5):
            break

    search_mode = "hybrid_rrf" if vec_rows else "fts_fallback"
    if not citations:
        return {
            "insufficient_evidence": True,
            "citations": [],
            "search_mode": search_mode,
            "latency_ms": int((time.monotonic() - start) * 1000),
            "message": "Không tìm thấy căn cứ văn bản đạt ngưỡng tin cậy trong phạm vi quyền truy cập hiện tại.",
        }

    return {
        "insufficient_evidence": False,
        "citations": citations,
        "search_mode": search_mode,
        "latency_ms": int((time.monotonic() - start) * 1000),
        "message": f"Tìm thấy {len(citations)} trích dẫn phù hợp ({search_mode}).",
    }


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
    vec = query_embedding or _local_hash_embedding(masked_query)
    vec_str = _vec_literal(vec)
    limit = max(1, min(int(top_k or 5) * 10, 100))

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
        if not _is_row_permitted(r):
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


def _chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if not clean:
        return []
    chunks = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + max_chars)
        chunks.append(clean[start:end])
        if end >= len(clean):
            break
        start = max(end - overlap, start + 1)
    return chunks


def _extract_pages_from_file(file_url: str) -> list[tuple[int, str]]:
    if not file_url:
        return []
    rel = file_url.lstrip("/")
    site_path = Path(frappe.get_site_path(rel))
    if not site_path.exists():
        alt = Path(frappe.get_site_path("private", "files", Path(rel).name))
        if alt.exists():
            site_path = alt
        else:
            pub = Path(frappe.get_site_path("public", "files", Path(rel).name))
            if not pub.exists():
                return []
            site_path = pub

    ext = site_path.suffix.lower()
    if ext in (".txt", ".md", ".csv"):
        return [(1, site_path.read_text(encoding="utf-8", errors="ignore"))]
    if ext == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(site_path))
            return [(i + 1, p.extract_text() or "") for i, p in enumerate(reader.pages) if (p.extract_text() or "").strip()]
        except Exception:
            return []
    if ext == ".docx":
        try:
            import docx

            doc = docx.Document(str(site_path))
            txt = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            return [(1, txt)] if txt else []
        except Exception:
            return []
    return []


def ingest_paams_document(doc_name: str) -> int:
    """Re-index a PAAMS Document attachment into paams_chunk with Location scope."""
    if frappe.db.db_type != "postgres" or not frappe.db.exists("PAAMS Document", doc_name):
        return 0
    doc = frappe.get_doc("PAAMS Document", doc_name)
    frappe.db.sql(
        "DELETE FROM paams_chunk WHERE source_doctype = 'PAAMS Document' AND source_name = %s;",
        (doc.name,),
    )
    pages = _extract_pages_from_file(doc.file)
    inserted = 0
    for page_no, page_text in pages:
        for chunk in _chunk_text(page_text):
            index_document(
                source_doctype="PAAMS Document",
                source_name=doc.name,
                text=f"[{doc.loai_tai_lieu} {doc.so_hieu or doc.name}] {chunk}",
                page=page_no,
                location=doc.dia_ban,
            )
            inserted += 1
    if not pages and doc.so_hieu:
        index_document(
            source_doctype="PAAMS Document",
            source_name=doc.name,
            text=f"Tài liệu {doc.loai_tai_lieu} số hiệu {doc.so_hieu}, ban hành {doc.ngay_ban_hanh}, địa bàn {doc.dia_ban or 'Chung'}.",
            page=1,
            location=doc.dia_ban,
        )
        inserted += 1
    return inserted


def enqueue_document_ingest(doc, method=None):
    if frappe.flags.in_test or frappe.db.db_type != "postgres":
        return
    frappe.enqueue("paams.ai.rag.ingest_paams_document", queue="long", doc_name=doc.name)


@frappe.whitelist()
def ingest_legal_corpus() -> dict:
    """Nạp toàn bộ khung pháp lý 2026 & bảng PAAMS Legal Policy vào paams_chunk."""
    if frappe.db.db_type != "postgres":
        frappe.throw("RAG yêu cầu PostgreSQL + pgvector.")

    count = 0
    frappe.db.sql("DELETE FROM paams_chunk WHERE source_doctype IN ('PAAMS Legal Reference', 'PAAMS Legal Policy');")

    for src_name, page_no, ext_url, text in LEGAL_CORPUS_CHUNKS:
        index_document(
            source_doctype="PAAMS Legal Reference",
            source_name=src_name,
            text=text,
            page=page_no,
            location=None,
            external_url=ext_url,
        )
        count += 1

    if frappe.db.exists("DocType", "PAAMS Legal Policy"):
        policies = frappe.get_all(
            "PAAMS Legal Policy",
            filters={"is_active": 1},
            fields=["name", "policy_code", "value", "legal_ref", "legal_url", "effective_from", "effective_to"],
        )
        for p in policies:
            txt = (
                f"Chính sách pháp lý {p.policy_code}: giá trị áp dụng = {p.value}. "
                f"Căn cứ: {p.legal_ref or 'PAAMS Legal Policy'}. Hiệu lực từ {p.effective_from}"
                + (f" đến {p.effective_to}." if p.effective_to else ".")
            )
            index_document(
                source_doctype="PAAMS Legal Policy",
                source_name=p.name,
                text=txt,
                page=1,
                location=None,
                external_url=p.legal_url,
            )
            count += 1

    docs = frappe.get_all("PAAMS Document", pluck="name") if frappe.db.exists("DocType", "PAAMS Document") else []
    doc_chunks = 0
    for dname in docs:
        doc_chunks += ingest_paams_document(dname)

    frappe.db.commit()
    return {"legal_chunks": count, "document_chunks": doc_chunks}
