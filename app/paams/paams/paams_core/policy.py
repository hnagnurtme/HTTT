import frappe
from frappe.utils import getdate, nowdate

VBPL_BASE = "https://vbpl.vn/TW/Pages/vbpq-timkiem.aspx?Keyword="

DEFAULT_POLICIES = {
    "MAX_LEASE_YEARS": (10.0, "Float", "Đ.179 K.3 LĐĐ 31/2024/QH15", f"{VBPL_BASE}31%2F2024%2FQH15"),
    "CPI_CYCLE_YEARS": (5, "Int", "Đ.32 NĐ 103/2024/NĐ-CP", f"{VBPL_BASE}103%2F2024%2FN%C4%90-CP"),
    "MAX_AUCTION_FEE_PCT": (10.0, "Float", "Đ.56 46/VBHN-BNNMT", f"{VBPL_BASE}46%2FVBHN-BNNMT"),
    "DEPOSIT_MIN_PCT": (5.0, "Float", "Luật Đấu giá tài sản", f"{VBPL_BASE}37%2F2024%2FQH15"),
    "DEPOSIT_MAX_PCT": (20.0, "Float", "Luật Đấu giá tài sản", f"{VBPL_BASE}37%2F2024%2FQH15"),
    "RECOVERY_NOTICE_DAYS": (60, "Int", "Đ.85 LĐĐ 31/2024/QH15", f"{VBPL_BASE}31%2F2024%2FQH15"),
    "ABANDON_FIX_DAYS": (60, "Int", "Đ.24 73/2026/VBHN", f"{VBPL_BASE}123%2F2024%2FN%C4%90-CP"),
    "COMMUNE_FINE_CAP_IND": (250000000.0, "Float", "73/2026/VBHN-NĐ-BNNMT", f"{VBPL_BASE}123%2F2024%2FN%C4%90-CP"),
    "COMMUNE_FINE_CAP_ORG": (500000000.0, "Float", "73/2026/VBHN-NĐ-BNNMT", f"{VBPL_BASE}123%2F2024%2FN%C4%90-CP"),
    "RICE_MAX_LOWER_PCT": (20.0, "Float", "59/VBHN-BNNMT", f"{VBPL_BASE}112%2F2024%2FN%C4%90-CP"),
    "RICE_MAX_DEPTH_CM": (120.0, "Float", "59/VBHN-BNNMT", f"{VBPL_BASE}112%2F2024%2FN%C4%90-CP"),
}


def _cast(raw_val, data_type: str):
    if data_type == "Int":
        return int(float(raw_val))
    if data_type == "Float":
        return float(raw_val)
    if data_type == "Boolean":
        return str(raw_val).strip().lower() in ("1", "true", "yes")
    return str(raw_val)


def get_policy(policy_code: str, on_date=None) -> dict | None:
    """Return full effective policy metadata including value, legal_ref, and legal_url."""
    ref = getdate(on_date or nowdate())
    if frappe.db.exists("DocType", "PAAMS Legal Policy"):
        fields = ["value", "data_type", "legal_ref", "effective_from", "effective_to"]
        if frappe.db.has_column("PAAMS Legal Policy", "legal_url"):
            fields.append("legal_url")
        rows = frappe.get_all(
            "PAAMS Legal Policy",
            filters={
                "policy_code": policy_code,
                "is_active": 1,
                "effective_from": ["<=", ref],
            },
            fields=fields,
            order_by="effective_from desc",
        )
        for row in rows:
            if not row.effective_to or getdate(row.effective_to) >= ref:
                default_url = DEFAULT_POLICIES[policy_code][3] if policy_code in DEFAULT_POLICIES else ""
                return {
                    "policy_code": policy_code,
                    "value": _cast(row.value, row.data_type),
                    "legal_ref": row.legal_ref or "",
                    "legal_url": row.get("legal_url") or default_url,
                }

    if policy_code in DEFAULT_POLICIES:
        val, _, lref, lurl = DEFAULT_POLICIES[policy_code]
        return {
            "policy_code": policy_code,
            "value": val,
            "legal_ref": lref,
            "legal_url": lurl,
        }
    return None


def get_value(policy_code: str, on_date=None, default=None):
    """Fetch effective legal policy value on a given date (Legal Rule Versioning)."""
    pol = get_policy(policy_code, on_date=on_date)
    if pol is not None:
        return pol["value"]
    return default
