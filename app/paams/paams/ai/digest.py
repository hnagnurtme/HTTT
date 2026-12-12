import json
import time
import urllib.error
import urllib.request
import frappe
from frappe.utils import nowdate
from paams.ai.footprint import record_footprint
from paams.ai.pii import mask_pii, unmask_pii

LEVEL_SCORES = {
    "Qua_Han": 100.0,
    "Tre_Han": 95.0,
    "Khan_Cap": 80.0,
    "Canh_Bao": 60.0,
    "Sap_Den_Han": 55.0,
    "Thong_Bao": 30.0,
}

NEXT_ACTION_MAP = {
    "Lease_Expiry": "Kiểm tra hợp đồng, lập kế hoạch thanh lý hoặc chuẩn bị phương án đấu giá chu kỳ mới.",
    "Maintenance_Due": "Kiểm tra hiện trạng công trình, xác nhận lịch thực hiện hoặc cập nhật biên bản nghiệm thu.",
    "Periodic_Inventory": "Thực hiện đối chiếu danh mục thửa đất và tài sản công trong đợt kiểm kê định kỳ.",
    "CPI_Milestone": "Rà soát chỉ số CPI chu kỳ 5 năm và chuẩn bị phụ lục điều chỉnh đơn giá thuê đất.",
    "Idle_Land": "Lập phương án đấu giá cho thuê đất công ích tránh để trống kéo dài.",
    "Compliance_Notice": "Kiểm tra hồ sơ pháp lý và trình Chủ tịch UBND cấp xã xem xét.",
}


def score_task(task: dict) -> float:
    base = LEVEL_SCORES.get(task.get("level"), 20.0)
    if task.get("escalated_to_leader"):
        base += 10.0
    if task.get("reference_doctype") == "Asset Maintenance Log":
        asset_name = frappe.db.get_value("Asset Maintenance Log", task.get("reference_name"), "asset_name")
        if asset_name and frappe.db.has_column("Asset", "paams_muc_xuong_cap"):
            cond = frappe.db.get_value("Asset", asset_name, "paams_muc_xuong_cap")
            if cond == "Xuống cấp nghiêm trọng":
                base += 15.0
    return base


def _call_ai_gateway(gateway_url: str, model: str, payload: dict, timeout_s: int) -> dict:
    headers = {"Content-Type": "application/json"}
    import os

    token = (frappe.conf.get("paams_ai_gateway_token") or os.environ.get("PAAMS_GATEWAY_TOKEN") or "").strip()
    if token:
        headers["X-Paams-Token"] = token
    req = urllib.request.Request(
        gateway_url,
        data=json.dumps({"model": model, "payload": payload}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _build_template_digest(ranked_tasks: list[dict]) -> tuple[str, list[dict]]:
    lines = [f"<p>Tổng hợp <strong>{len(ranked_tasks)}</strong> việc rà soát cần ưu tiên xử lý:</p><ul>"]
    items = []
    for t in ranked_tasks:
        reason = t.get("notes") or f"Mức độ {t['level']}, hạn xử lý {t['due_date']}."
        action = NEXT_ACTION_MAP.get(t.get("task_type"), "Mở hồ sơ gốc và cập nhật kết quả xử lý.")
        lines.append(
            f"<li><strong>[{t['level']}] {t['name']}</strong> ({t['reference_doctype']} {t['reference_name']}): "
            f"{reason} — <em>Gợi ý:</em> {action}</li>"
        )
        items.append(
            {
                "review_task": t["name"],
                "priority_score": t["priority_score"],
                "vi_sao_gap": reason,
                "nen_lam": action,
            }
        )
    lines.append("</ul>")
    return "".join(lines), items


def _collect_pii_values(ranked_tasks: list[dict]) -> list[str]:
    """Names/addresses of parties referenced by tasks, so they are masked before leaving the VPC."""
    values: set[str] = set()
    for t in ranked_tasks:
        ref_dt, ref_name = t.get("reference_doctype"), t.get("reference_name")
        if ref_dt == "PAAMS Land Lease" and ref_name:
            row = frappe.db.get_value(
                "PAAMS Land Lease", ref_name, ["ben_thue", "dia_chi_ben_thue"], as_dict=True
            )
            if row:
                values.update(v for v in (row.ben_thue, row.dia_chi_ben_thue) if v)
    # Longest first so "Nguyen Van A" is masked before "Nguyen"
    return sorted(values, key=len, reverse=True)


def generate_digest_for_user(user: str, today=None) -> str | None:
    """Generate a PAAMS AI Digest for a single user with PII masking and deterministic template fallback."""
    ref_date = today or nowdate()
    open_tasks = frappe.get_all(
        "PAAMS Review Task",
        filters={"assigned_to": user, "status": ["in", ["Mo", "Dang_Xu_Ly"]]},
        fields=["name", "task_type", "level", "due_date", "reference_doctype", "reference_name", "escalated_to_leader", "notes"],
    )
    if not open_tasks:
        return None

    for t in open_tasks:
        t["priority_score"] = score_task(t)
    ranked = sorted(open_tasks, key=lambda x: (-x["priority_score"], str(x["due_date"])))
    valid_ids = {t["name"] for t in ranked}

    settings = frappe.get_single("PAAMS Settings") if frappe.db.exists("DocType", "PAAMS Settings") else frappe._dict()
    # Dùng cùng cách phân giải URL với chatbot (PAAMS Settings, rồi env PAAMS_AI_GATEWAY_URL) và luôn gọi /v1/digest
    from paams.ai.rag import resolve_gateway_base_url

    base_url = resolve_gateway_base_url()
    gateway_url = f"{base_url}/v1/digest" if base_url else ""
    model_name = (settings.get("ai_model_name") or "").strip()
    timeout_s = int(settings.get("ai_timeout_s") or 15)

    source = "Template"
    error_log = ""
    gateway_request_id = ""
    latency_ms = 0
    pii_masked_count = 0
    masked_input_snapshot = None
    noi_dung, digest_items = _build_template_digest(ranked)

    if gateway_url:
        # Mask PII before sending outside VPC
        extra_pii = _collect_pii_values(ranked)
        raw_payload = {"tasks": []}
        for t in ranked:
            masked_note, note_tokens = mask_pii(t.get("notes") or "", extra_pii)
            pii_masked_count += len(note_tokens)
            raw_payload["tasks"].append(
                {
                    "id": t["name"],
                    "level": t["level"],
                    "due_date": str(t["due_date"]),
                    "type": t["task_type"],
                    "notes": masked_note,
                }
            )
        masked_json_str, token_map = mask_pii(json.dumps(raw_payload, ensure_ascii=False), extra_pii)
        pii_masked_count += len(token_map)
        masked_payload = json.loads(masked_json_str)
        masked_input_snapshot = masked_payload

        start = time.monotonic()
        try:
            resp = _call_ai_gateway(gateway_url, model_name, masked_payload, timeout_s)
            latency_ms = int((time.monotonic() - start) * 1000)
            gateway_request_id = str(resp.get("request_id") or "")
            viec_list = resp.get("viec") or []
            validated_items = []
            score_by_id = {t["name"]: t["priority_score"] for t in ranked}
            for item in viec_list:
                tid = item.get("id")
                if tid in valid_ids:
                    validated_items.append(
                        {
                            "review_task": tid,
                            "priority_score": score_by_id[tid],
                            "vi_sao_gap": unmask_pii(str(item.get("vi_sao_gap") or ""), token_map),
                            "nen_lam": unmask_pii(str(item.get("nen_lam") or ""), token_map),
                        }
                    )
            if validated_items and resp.get("tom_tat"):
                # /v1/digest hiện ghép câu theo quy tắc, không gọi LLM: chỉ nhãn "AI" khi gateway báo model đã dùng
                llm_model = str(resp.get("served_by_model") or "").strip()
                source = "AI" if llm_model else "Rule_Engine"
                model_name = llm_model or "ai-gateway-rule-based"
                noi_dung = unmask_pii(str(resp["tom_tat"]), token_map)
                digest_items = validated_items
            else:
                error_log = "AI response missing valid task IDs or tom_tat; fell back to Template."
        except Exception as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            error_log = f"AI Gateway fallback ({type(exc).__name__}): {exc}"

    digest = frappe.get_doc(
        {
            "doctype": "PAAMS AI Digest",
            "nguoi_nhan": user,
            "ngay_gui": ref_date,
            "source": source,
            "model": model_name if source != "Template" else "deterministic-template",
            "prompt_version": "digest_v1",
            "latency_ms": latency_ms,
            "gateway_request_id": gateway_request_id,
            "noi_dung": noi_dung,
            "error_log": error_log,
            "items": digest_items,
        }
    ).insert(ignore_permissions=True)

    frappe.get_doc(
        {
            "doctype": "Notification Log",
            "for_user": user,
            "type": "Alert",
            "document_type": "PAAMS AI Digest",
            "document_name": digest.name,
            "subject": f"[{ {'AI': 'AI', 'Rule_Engine': 'Quy tắc', 'Template': 'Mẫu'}.get(source, source) }] Bản nhắc rà soát ngày {ref_date} ({len(digest_items)} việc ưu tiên)",
        }
    ).insert(ignore_permissions=True)

    record_footprint(
        operation_type="Digest",
        status="Success" if source in ("AI", "Rule_Engine") else "Fallback",
        source=source,
        target_doctype="PAAMS AI Digest",
        target_name=digest.name,
        model=model_name if source != "Template" else "deterministic-template",
        prompt_version="digest_v1",
        gateway_request_id=gateway_request_id,
        latency_ms=latency_ms,
        pii_masked_count=pii_masked_count,
        masked_input=masked_input_snapshot or [t["name"] for t in ranked],
        output={"digest": digest.name, "item_count": len(digest_items)},
        summary=f"Digest cho {user}: {len(digest_items)} việc ({source}). {error_log}".strip(),
    )

    return digest.name


def enqueue_all(today=None):
    """D3.2: Gom PAAMS Review Task đang mở theo cán bộ và đẩy job lên queue 'long'."""
    users = frappe.get_all(
        "PAAMS Review Task",
        filters={"status": ["in", ["Mo", "Dang_Xu_Ly"]], "assigned_to": ["is", "set"]},
        distinct=True,
        pluck="assigned_to",
    )
    for user in users:
        frappe.enqueue(
            "paams.ai.digest.generate_digest_for_user",
            queue="long",
            user=user,
            today=today,
        )
    return users
