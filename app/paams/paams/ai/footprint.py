import hashlib
import json
import frappe
from frappe.utils import now_datetime


def _sha256_of(value) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def record_footprint(
    *,
    operation_type: str,
    status: str = "Success",
    source: str = "Rule_Engine",
    target_doctype: str | None = None,
    target_name: str | None = None,
    model: str | None = None,
    prompt_version: str | None = None,
    gateway_request_id: str | None = None,
    latency_ms: int = 0,
    pii_masked_count: int = 0,
    masked_input=None,
    output=None,
    summary: str | None = None,
) -> str | None:
    """Append an immutable AI Footprint record for observability & legal auditability."""
    if not frappe.db.exists("DocType", "PAAMS AI Footprint"):
        return None

    doc = frappe.get_doc(
        {
            "doctype": "PAAMS AI Footprint",
            "operation_type": operation_type,
            "status": status,
            "source": source,
            "actor": frappe.session.user or "Administrator",
            "event_time": now_datetime(),
            "target_doctype": target_doctype,
            "target_name": target_name,
            "model": model or "",
            "prompt_version": prompt_version or "",
            "gateway_request_id": gateway_request_id or "",
            "latency_ms": int(latency_ms or 0),
            "pii_masked_count": int(pii_masked_count or 0),
            "input_hash": _sha256_of(masked_input),
            "output_hash": _sha256_of(output),
            "summary": (summary or "")[:500],
        }
    ).insert(ignore_permissions=True)
    return doc.name


@frappe.whitelist()
def get_footprint_stats() -> dict:
    """Return aggregate AI observability metrics for governance & leader oversight."""
    from paams.paams_core.permissions import require_paams_user

    require_paams_user()
    rows = frappe.get_all(
        "PAAMS AI Footprint",
        fields=["operation_type", "status", "latency_ms", "pii_masked_count"],
    )
    total = len(rows)
    by_op: dict[str, int] = {}
    by_status: dict[str, int] = {}
    total_pii = 0
    total_latency = 0

    for r in rows:
        op = r.operation_type or "Unknown"
        st = r.status or "Unknown"
        by_op[op] = by_op.get(op, 0) + 1
        by_status[st] = by_status.get(st, 0) + 1
        total_pii += int(r.pii_masked_count or 0)
        total_latency += int(r.latency_ms or 0)

    return {
        "total_events": total,
        "by_operation": by_op,
        "by_status": by_status,
        "total_pii_masked": total_pii,
        "avg_latency_ms": round(total_latency / total, 2) if total else 0.0,
    }
