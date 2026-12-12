"""Orchestrator & Whitelisted APIs for PAAMS Verified AI Chatbot (RBAC + PII Masking + Zero Hallucination)."""

import json
import os
import re
import time
import frappe
from frappe.utils import cint, now_datetime
from paams.ai.footprint import record_footprint
from paams.ai.pii import mask_pii, unmask_pii
from paams.ai.policy_guard import (
    check_domain_access_and_scope,
    deterministic_route_fallback,
    extract_entities_and_fast_path,
    get_user_access_profile,
)
from paams.ai.rag import call_gateway_json, resolve_gateway_base_url
from paams.ai.tools import execute_tool, get_allowed_tool_schemas
from paams.ai.verifier import (
    build_citations,
    build_deterministic_fallback_markdown,
    build_structured_cards,
    verify_grounded_answer,
)


def _get_ai_settings() -> dict:
    if not frappe.db.exists("DocType", "PAAMS Settings"):
        return {
            "ai_chat_enabled": 1,
            "ai_runtime_mode": os.environ.get("PAAMS_DEPLOYMENT_MODE", "cloud_hybrid"),
            "ai_local_model": "qwen3:1.7b",
            "ai_max_history_turns": 6,
            "ai_timeout_s": 15,
        }
    s = frappe.get_single("PAAMS Settings")
    raw_enabled = frappe.db.get_value("Singles", {"doctype": "PAAMS Settings", "field": "ai_chat_enabled"}, "value", order_by=None)
    return {
        "ai_chat_enabled": 1 if raw_enabled is None else cint(raw_enabled),
        "ai_runtime_mode": (s.get("ai_runtime_mode") or os.environ.get("PAAMS_DEPLOYMENT_MODE") or "cloud_hybrid").strip(),
        "ai_local_model": (s.get("ai_local_model") or "qwen3:1.7b").strip(),
        "ai_max_history_turns": max(1, min(cint(s.get("ai_max_history_turns") or 6), 12)),
        "ai_timeout_s": max(5, cint(s.get("ai_timeout_s") or 15)),
    }


def _load_or_create_session(session_id: str | None, user: str, first_title: str):
    if not frappe.db.exists("DocType", "PAAMS AI Chat Session"):
        return None
    if session_id:
        if not frappe.db.exists("PAAMS AI Chat Session", session_id):
            frappe.throw("Phiên hỏi đáp không tồn tại.", frappe.DoesNotExistError)
        doc = frappe.get_doc("PAAMS AI Chat Session", session_id)
        roles = set(frappe.get_roles(user))
        if doc.user != user and user != "Administrator" and not roles & {"PAAMS Admin", "System Manager"}:
            frappe.throw("Bạn không có quyền truy cập phiên hỏi đáp của người dùng khác.", frappe.PermissionError)
        return doc
    return frappe.get_doc(
        {
            "doctype": "PAAMS AI Chat Session",
            "user": user,
            "title": (first_title or "Hội thoại mới")[:120],
            "started_at": now_datetime(),
            "last_message_at": now_datetime(),
        }
    )


def _persist_turn(
    session_doc,
    user_message: str,
    reply_payload: dict,
) -> str | None:
    if session_doc is None:
        return None
    now = now_datetime()
    session_doc.last_message_at = now
    session_doc.append(
        "messages",
        {
            "role": "User",
            "status": "Success",
            "source": "Guardrail",
            "content": user_message,
            "created_at": now,
        },
    )
    session_doc.append(
        "messages",
        {
            "role": "Assistant",
            "status": reply_payload["status"],
            "source": reply_payload["source"],
            "served_by_model": reply_payload.get("served_by_model") or "",
            "tools_called": ", ".join(reply_payload.get("tools_called") or []),
            "citations_json": json.dumps(reply_payload.get("citations") or [], ensure_ascii=False),
            "structured_cards_json": json.dumps(reply_payload.get("structured_cards") or [], ensure_ascii=False),
            "footprint_id": reply_payload.get("footprint_id"),
            "latency_ms": cint(reply_payload.get("latency_ms") or 0),
            "content": reply_payload["answer_markdown"],
            "created_at": now,
        },
    )
    session_doc.save(ignore_permissions=True)
    return session_doc.name


def _recent_history_summary(session_doc, max_turns: int) -> list[dict[str, str]]:
    if not session_doc or not session_doc.get("messages"):
        return []
    rows = session_doc.messages[-(max_turns * 2) :]
    out = []
    for r in rows:
        masked_txt, _ = mask_pii(str(r.content or "")[:300])
        out.append({"role": str(r.role), "content": masked_txt})
    return out


def _unmask_recursive(obj, token_map: dict[str, str]):
    if not token_map:
        return obj
    if isinstance(obj, str):
        return unmask_pii(obj, token_map)
    if isinstance(obj, list):
        return [_unmask_recursive(x, token_map) for x in obj]
    if isinstance(obj, dict):
        return {k: _unmask_recursive(v, token_map) for k, v in obj.items()}
    return obj


@frappe.whitelist()
def ask(
    message: str,
    session_id: str | None = None,
    context_doctype: str | None = None,
    context_name: str | None = None,
) -> dict:
    """Ask PAAMS internal Verified AI Chatbot across realtime DB Tools + Hybrid RAG."""
    start = time.monotonic()
    profile = get_user_access_profile()
    settings = _get_ai_settings()
    if not settings["ai_chat_enabled"]:
        frappe.throw("Tính năng AI Chatbot hiện đang được tắt trong Tham số vận hành (PAAMS Settings).")

    raw_question = (message or "").strip()
    session_doc = _load_or_create_session(session_id, profile["user"], raw_question)
    deployment_mode = settings["ai_runtime_mode"]
    local_model = settings["ai_local_model"]

    # Layer 1: Deterministic RBAC / Location / Injection / Out-of-Scope Gate
    guard = check_domain_access_and_scope(raw_question, profile)
    if guard["decision"] != "Allow":
        masked_q, q_tokens = mask_pii(raw_question)
        latency = int((time.monotonic() - start) * 1000)
        fp_id = record_footprint(
            operation_type="RAG_Chat",
            status=guard["decision"],
            source="Guardrail",
            target_doctype=context_doctype,
            target_name=context_name,
            model="policy-guard-v1",
            latency_ms=latency,
            pii_masked_count=len(q_tokens),
            masked_input={"question": masked_q, "role": profile["primary_role"]},
            output={"decision": guard["decision"]},
            summary=f"Chatbot {guard['decision']} ({profile['primary_role']}): {guard['reason'][:180]}",
        )
        payload = {
            "session_id": session_doc.name if session_doc else None,
            "status": guard["decision"],
            "source": "Guardrail",
            "answer_markdown": guard["reason"],
            "structured_cards": [],
            "citations": [],
            "tools_called": [],
            "served_by_model": "policy-guard-v1",
            "failover_trace": [],
            "deployment_mode": deployment_mode,
            "pii_masked_count": len(q_tokens),
            "latency_ms": latency,
            "footprint_id": fp_id,
        }
        sid = _persist_turn(session_doc, raw_question, payload)
        if sid:
            payload["session_id"] = sid
        return payload

    # Layer 2: Fast-Path Entity Extractor + Optional LLM Planner + Read-Only Tool Execution
    fp_info = extract_entities_and_fast_path(raw_question, profile, context_doctype, context_name)
    planned_calls = fp_info["fast_path_calls"]
    history_summary = _recent_history_summary(session_doc, settings["ai_max_history_turns"])
    masked_q_only, q_tokens = mask_pii(raw_question)
    plan_trace: list[str] = []

    if not planned_calls:
        gw_url = resolve_gateway_base_url()
        if gw_url:
            try:
                plan_resp = call_gateway_json(
                    "/v1/chat/plan",
                    method="POST",
                    payload={
                        "deployment_mode": deployment_mode,
                        "local_model": local_model,
                        "masked_question": masked_q_only,
                        "detected_entities": fp_info["detected_entities"],
                        "history_summary": history_summary,
                        "allowed_tools": get_allowed_tool_schemas(profile),
                    },
                    timeout_s=settings["ai_timeout_s"],
                )
                plan_trace = list(plan_resp.get("failover_trace") or [])
                if plan_resp.get("out_of_scope"):
                    latency = int((time.monotonic() - start) * 1000)
                    fp_id = record_footprint(
                        operation_type="RAG_Chat",
                        status="Out_Of_Scope",
                        source="AI_Hybrid" if deployment_mode == "cloud_hybrid" else "AI_Local",
                        model=plan_resp.get("served_by_model") or "planner",
                        latency_ms=latency,
                        pii_masked_count=len(q_tokens),
                        masked_input={"question": masked_q_only},
                        output={"out_of_scope": True},
                        summary="Chatbot từ chối do câu hỏi ngoài phạm vi PAAMS.",
                    )
                    payload = {
                        "session_id": session_doc.name if session_doc else None,
                        "status": "Out_Of_Scope",
                        "source": "Guardrail",
                        "answer_markdown": (
                            "Trợ lý PAAMS chỉ hỗ trợ tra cứu dữ liệu nội bộ dự án (Quỹ đất công ích 5%, Hợp đồng, "
                            "Đấu giá, Thu hồi, Xử phạt VPHC, Tài sản công, Kiểm kê và Khung pháp lý 2026)."
                        ),
                        "structured_cards": [],
                        "citations": [],
                        "tools_called": [],
                        "served_by_model": plan_resp.get("served_by_model") or "",
                        "failover_trace": plan_trace,
                        "deployment_mode": deployment_mode,
                        "pii_masked_count": len(q_tokens),
                        "latency_ms": latency,
                        "footprint_id": fp_id,
                    }
                    sid = _persist_turn(session_doc, raw_question, payload)
                    if sid:
                        payload["session_id"] = sid
                    return payload
                raw_planned = plan_resp.get("tool_calls") or []
                allowed_ctx_upper = (raw_question + " " + json.dumps(history_summary, ensure_ascii=False)).upper()
                sanitized_calls: list[dict] = []
                for tc in raw_planned:
                    if not isinstance(tc, dict) or not tc.get("name"):
                        continue
                    targs = dict(tc.get("args") or {})
                    for id_key in ("parcel_id", "lease_id", "auction_id", "violation_id", "recovery_id", "lessee_id"):
                        val = targs.get(id_key)
                        if val and str(val).strip().upper() not in allowed_ctx_upper:
                            targs.pop(id_key, None)
                    # LLM nhỏ hay trả giá trị rác ("{}", "null") hoặc tên địa bàn không tồn tại: bỏ để không lọc ra 0 kết quả
                    for arg_key, arg_val in list(targs.items()):
                        if isinstance(arg_val, str) and arg_val.strip().lower() in ("", "{}", "[]", "null", "none"):
                            targs.pop(arg_key, None)
                    if targs.get("location") and not frappe.db.exists("Location", targs["location"]):
                        targs.pop("location", None)
                    # Planner nhỏ hay bỏ trống `query`: tra cứu văn bản luôn dùng câu hỏi (đã che PII) làm truy vấn
                    if tc["name"] == "search_internal_knowledge" and not (targs.get("query") or "").strip():
                        targs["query"] = masked_q_only
                    if tc["name"] == "get_land_parcel_overview" and not any(
                        targs.get(k) for k in ("parcel_id", "to_ban_do", "so_thua")
                    ):
                        continue
                    sanitized_calls.append({"name": tc["name"], "args": targs})
                planned_calls = sanitized_calls
            except Exception as exc:
                plan_trace.append(f"plan_fallback:{type(exc).__name__}")

        if not planned_calls:
            planned_calls = deterministic_route_fallback(raw_question, profile, fp_info["detected_entities"])

    raw_blocks: list[dict] = []
    tools_called: list[str] = []
    all_pii_values: set[str] = set()
    permission_denied_msg = ""

    for call in planned_calls[:3]:
        tname = call.get("name")
        targs = call.get("args") or {}
        if not tname:
            continue
        try:
            res_blocks = execute_tool(tname, targs, profile, deployment_mode=deployment_mode)
            tools_called.append(tname)
            for b in res_blocks:
                for pv in b.get("pii_values") or []:
                    if pv:
                        all_pii_values.add(str(pv))
                raw_blocks.append(b)
        except frappe.PermissionError as exc:
            permission_denied_msg = str(exc)

    if permission_denied_msg and not raw_blocks:
        latency = int((time.monotonic() - start) * 1000)
        fp_id = record_footprint(
            operation_type="RAG_Chat",
            status="Access_Denied",
            source="Guardrail",
            model="rbac-tool-gate",
            latency_ms=latency,
            pii_masked_count=len(q_tokens),
            masked_input={"question": masked_q_only, "tools": tools_called},
            output={"error": permission_denied_msg},
            summary=f"Chatbot chặn tại Tool RBAC: {permission_denied_msg[:180]}",
        )
        payload = {
            "session_id": session_doc.name if session_doc else None,
            "status": "Access_Denied",
            "source": "Guardrail",
            "answer_markdown": permission_denied_msg,
            "structured_cards": [],
            "citations": [],
            "tools_called": tools_called,
            "served_by_model": "rbac-tool-gate",
            "failover_trace": plan_trace,
            "deployment_mode": deployment_mode,
            "pii_masked_count": len(q_tokens),
            "latency_ms": latency,
            "footprint_id": fp_id,
        }
        sid = _persist_turn(session_doc, raw_question, payload)
        if sid:
            payload["session_id"] = sid
        return payload

    # Layer 2b: Evidence Sufficiency Gate (0 evidence -> Refuse without calling LLM)
    if not raw_blocks:
        latency = int((time.monotonic() - start) * 1000)
        msg = (
            "Không tìm thấy dữ liệu hoặc văn bản phù hợp trong phạm vi quyền truy cập hiện tại của bạn. "
            "Hệ thống từ chối suy đoán để đảm bảo không sai lệch số liệu."
        )
        fp_id = record_footprint(
            operation_type="RAG_Chat",
            status="Refused",
            source="Deterministic_Fallback",
            model="evidence-gate-v1",
            latency_ms=latency,
            pii_masked_count=len(q_tokens),
            masked_input={"question": masked_q_only, "tools": tools_called},
            output={"insufficient_evidence": True},
            summary=f"Chatbot từ chối do không có bằng chứng (tools={tools_called}).",
        )
        payload = {
            "session_id": session_doc.name if session_doc else None,
            "status": "Refused",
            "source": "Deterministic_Fallback",
            "answer_markdown": msg,
            "structured_cards": [],
            "citations": [],
            "tools_called": tools_called,
            "served_by_model": "evidence-gate-v1",
            "failover_trace": plan_trace,
            "deployment_mode": deployment_mode,
            "pii_masked_count": len(q_tokens),
            "latency_ms": latency,
            "footprint_id": fp_id,
        }
        sid = _persist_turn(session_doc, raw_question, payload)
        if sid:
            payload["session_id"] = sid
        return payload

    # Deduplicate and assign E1..En evidence IDs
    evidence_blocks: list[dict] = []
    seen_ev: set[tuple] = set()
    for b in raw_blocks:
        sig = (b.get("tool"), b.get("doctype"), b.get("name"), b.get("page"))
        if sig in seen_ev:
            continue
        seen_ev.add(sig)
        item = dict(b)
        item["evidence_id"] = f"E{len(evidence_blocks) + 1}"
        evidence_blocks.append(item)
        if len(evidence_blocks) >= 10:
            break

    # Layer 3: Mask ALL PII before calling AI Gateway
    extra_pii = sorted(all_pii_values, key=len, reverse=True)
    masked_q, q_map = mask_pii(raw_question, extra_pii)
    ev_for_llm = [
        {
            "evidence_id": b["evidence_id"],
            "tool": b["tool"],
            "doctype": b["doctype"],
            "name": b["name"],
            "title": b["title"],
            "data": b["data"],
        }
        for b in evidence_blocks
    ]
    masked_ev_str, ev_map = mask_pii(json.dumps(ev_for_llm, ensure_ascii=False, default=str), extra_pii)
    token_map = {**ev_map, **q_map}
    masked_ev_list = json.loads(masked_ev_str)
    pii_count = len(token_map)

    # Layer 4: Synthesize + Deterministic Post-Verification + Graceful Fallback
    status = "Fallback"
    source = "Deterministic_Fallback"
    served_by_model = "deterministic-card"
    failover_trace = list(plan_trace)
    answer_markdown = ""

    gw_url = resolve_gateway_base_url()
    if gw_url:
        try:
            synth = call_gateway_json(
                "/v1/chat/synthesize",
                method="POST",
                payload={
                    "deployment_mode": deployment_mode,
                    "local_model": local_model,
                    "masked_question": masked_q,
                    "evidence_blocks": masked_ev_list,
                    "history_summary": history_summary,
                },
                timeout_s=settings["ai_timeout_s"] + 4,
            )
            served_by_model = str(synth.get("served_by_model") or served_by_model)
            failover_trace.extend(synth.get("failover_trace") or [])
            if synth.get("cannot_answer"):
                status = "Refused"
                answer_markdown = build_deterministic_fallback_markdown(
                    evidence_blocks,
                    notice="Dữ liệu hiện có chưa đủ kết luận trọn vẹn câu hỏi; hiển thị thông tin gốc đã xác thực:",
                )
            else:
                ans_md = str(synth.get("answer_markdown") or "").strip()
                used_ids = [str(x) for x in (synth.get("used_evidence_ids") or [])]
                valid_ids = {b["evidence_id"] for b in masked_ev_list}
                inline_ids = [f"E{m}" for m in re.findall(r"\[E(\d+)\]", ans_md) if f"E{m}" in valid_ids]
                if not used_ids and inline_ids:
                    used_ids = list(dict.fromkeys(inline_ids))
                elif ans_md and not inline_ids:
                    valid_used = [i for i in dict.fromkeys(used_ids) if i in valid_ids]
                    if valid_used:
                        ans_md = ans_md + " " + " ".join(f"[{i}]" for i in valid_used)

                ok, reason = verify_grounded_answer(
                    ans_md,
                    used_ids,
                    masked_ev_list,
                )
                if ok:
                    status = "Success"
                    source = "AI_Local" if deployment_mode == "on_premise" else "AI_Hybrid"
                    answer_markdown = unmask_pii(ans_md, token_map)
                else:
                    failover_trace.append(f"verifier_rejected:{reason}")
                    answer_markdown = build_deterministic_fallback_markdown(
                        evidence_blocks,
                        notice="Hệ thống phát hiện sai lệch khi đối chiếu chéo số liệu nên tự động hiển thị trực tiếp dữ liệu xác thực từ CSDL:",
                    )
        except Exception as exc:
            failover_trace.append(f"gateway_fallback:{type(exc).__name__}")
            answer_markdown = build_deterministic_fallback_markdown(
                evidence_blocks,
                notice="AI Gateway đang tạm gián đoạn; hiển thị trực tiếp dữ liệu xác thực từ CSDL PAAMS:",
            )
    else:
        answer_markdown = build_deterministic_fallback_markdown(
            evidence_blocks,
            notice="Chưa cấu hình AI Gateway; hiển thị trực tiếp dữ liệu xác thực từ CSDL PAAMS:",
        )

    cards = build_structured_cards(evidence_blocks)
    citations = build_citations(evidence_blocks)
    latency = int((time.monotonic() - start) * 1000)

    fp_id = record_footprint(
        operation_type="RAG_Chat",
        status=status,
        source=source,
        target_doctype=context_doctype,
        target_name=context_name,
        model=served_by_model,
        prompt_version=f"chat_v1_{deployment_mode}",
        latency_ms=latency,
        pii_masked_count=pii_count,
        masked_input={"question": masked_q, "tools": tools_called, "evidence_ids": [b["evidence_id"] for b in evidence_blocks]},
        output={"status": status, "served_by_model": served_by_model, "failover_trace": failover_trace},
        summary=f"Chatbot {status} ({served_by_model}, tools={','.join(tools_called)}, PII={pii_count}).",
    )

    payload = {
        "session_id": session_doc.name if session_doc else None,
        "status": status,
        "source": source,
        "answer_markdown": answer_markdown,
        "structured_cards": cards,
        "citations": citations,
        "tools_called": tools_called,
        "served_by_model": served_by_model,
        "failover_trace": failover_trace,
        "deployment_mode": deployment_mode,
        "pii_masked_count": pii_count,
        "latency_ms": latency,
        "footprint_id": fp_id,
    }
    sid = _persist_turn(session_doc, raw_question, payload)
    if sid:
        payload["session_id"] = sid
    return payload


@frappe.whitelist()
def list_sessions(limit: int = 30) -> list[dict]:
    profile = get_user_access_profile()
    if not frappe.db.exists("DocType", "PAAMS AI Chat Session"):
        return []
    return frappe.get_all(
        "PAAMS AI Chat Session",
        filters={"user": profile["user"]},
        fields=["name", "title", "started_at", "last_message_at"],
        order_by="last_message_at desc",
        limit_page_length=max(1, min(cint(limit or 30), 100)),
    )


@frappe.whitelist()
def get_session_messages(session_id: str) -> dict:
    profile = get_user_access_profile()
    if not frappe.db.exists("PAAMS AI Chat Session", session_id):
        frappe.throw("Không tìm thấy phiên hỏi đáp.", frappe.DoesNotExistError)
    doc = frappe.get_doc("PAAMS AI Chat Session", session_id)
    roles = set(frappe.get_roles(profile["user"]))
    if doc.user != profile["user"] and profile["user"] != "Administrator" and not roles & {"PAAMS Admin", "System Manager"}:
        frappe.throw("Bạn không có quyền đọc phiên hỏi đáp của cán bộ khác.", frappe.PermissionError)

    msgs = []
    for m in doc.get("messages") or []:
        msgs.append(
            {
                "role": m.role,
                "status": m.status,
                "source": m.source,
                "served_by_model": m.served_by_model,
                "tools_called": [x.strip() for x in (m.tools_called or "").split(",") if x.strip()],
                "citations": json.loads(m.citations_json) if m.citations_json else [],
                "structured_cards": json.loads(m.structured_cards_json) if m.structured_cards_json else [],
                "footprint_id": m.footprint_id,
                "latency_ms": cint(m.latency_ms),
                "content": m.content,
                "created_at": str(m.created_at) if m.created_at else None,
            }
        )
    return {
        "session_id": doc.name,
        "title": doc.title,
        "user": doc.user,
        "messages": msgs,
    }


@frappe.whitelist()
def delete_session(session_id: str) -> dict:
    profile = get_user_access_profile()
    if not frappe.db.exists("PAAMS AI Chat Session", session_id):
        return {"deleted": False}
    doc = frappe.get_doc("PAAMS AI Chat Session", session_id)
    roles = set(frappe.get_roles(profile["user"]))
    if doc.user != profile["user"] and profile["user"] != "Administrator" and not roles & {"PAAMS Admin", "System Manager"}:
        frappe.throw("Bạn không có quyền xóa phiên hỏi đáp của cán bộ khác.", frappe.PermissionError)
    frappe.delete_doc("PAAMS AI Chat Session", session_id, ignore_permissions=True)
    return {"deleted": True, "session_id": session_id}


@frappe.whitelist()
def get_gateway_status() -> dict:
    profile = get_user_access_profile()
    settings = _get_ai_settings()
    gw_url = resolve_gateway_base_url()
    gateway_health = {
        "deployment_mode": settings["ai_runtime_mode"],
        "lock_on_premise": False,
        "embedding_provider": "postgresql:tsvector_fts" if not gw_url else "gemini:gemini-embedding-001",
        "tiers": [],
        "gateway_reachable": False,
    }
    if gw_url:
        try:
            resp = call_gateway_json(
                f"/v1/health/providers?deployment_mode={settings['ai_runtime_mode']}&local_model={settings['ai_local_model']}",
                method="GET",
                timeout_s=4,
            )
            gateway_health = {**resp, "gateway_reachable": True}
        except Exception:
            gateway_health["gateway_reachable"] = False

    return {
        **gateway_health,
        "ai_chat_enabled": bool(settings["ai_chat_enabled"]),
        "ai_runtime_mode": settings["ai_runtime_mode"],
        "ai_local_model": settings["ai_local_model"],
        "user_scope": {
            "user": profile["user"],
            "primary_role": profile["primary_role"],
            "primary_role_label": profile["primary_role_label"],
            "allowed_locations": profile["allowed_locations"],
            "has_land_access": profile["has_land_access"],
            "has_asset_access": profile["has_asset_access"],
            "can_read_maintenance": profile["can_read_maintenance"],
            "can_read_lessee_pii": profile["can_read_lessee_pii"],
        },
    }
