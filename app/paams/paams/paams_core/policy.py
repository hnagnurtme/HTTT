import frappe
from frappe.utils import getdate, nowdate

DEFAULT_POLICIES = {
    "MAX_LEASE_YEARS": (10.0, "Float", "Đ.179 K.3 LĐĐ 31/2024/QH15"),
    "CPI_CYCLE_YEARS": (5, "Int", "Đ.32 NĐ 103/2024/NĐ-CP"),
    "MAX_AUCTION_FEE_PCT": (10.0, "Float", "Đ.56 46/VBHN-BNNMT"),
    "DEPOSIT_MIN_PCT": (5.0, "Float", "Luật Đấu giá tài sản"),
    "DEPOSIT_MAX_PCT": (20.0, "Float", "Luật Đấu giá tài sản"),
    "RECOVERY_NOTICE_DAYS": (60, "Int", "Đ.85 LĐĐ 31/2024/QH15"),
    "ABANDON_FIX_DAYS": (60, "Int", "Đ.24 73/2026/VBHN"),
    "COMMUNE_FINE_CAP_IND": (250000000.0, "Float", "73/2026/VBHN-NĐ-BNNMT"),
    "COMMUNE_FINE_CAP_ORG": (500000000.0, "Float", "73/2026/VBHN-NĐ-BNNMT"),
    "RICE_MAX_LOWER_PCT": (20.0, "Float", "59/VBHN-BNNMT"),
    "RICE_MAX_DEPTH_CM": (120.0, "Float", "59/VBHN-BNNMT"),
}


def _cast(raw_val, data_type: str):
    if data_type == "Int":
        return int(float(raw_val))
    if data_type == "Float":
        return float(raw_val)
    if data_type == "Boolean":
        return str(raw_val).strip().lower() in ("1", "true", "yes")
    return str(raw_val)


def get_value(policy_code: str, on_date=None, default=None):
    """Fetch effective legal policy value on a given date (Legal Rule Versioning)."""
    ref = getdate(on_date or nowdate())
    if frappe.db.exists("DocType", "PAAMS Legal Policy"):
        rows = frappe.get_all(
            "PAAMS Legal Policy",
            filters={
                "policy_code": policy_code,
                "is_active": 1,
                "effective_from": ["<=", ref],
            },
            fields=["value", "data_type", "effective_from", "effective_to"],
            order_by="effective_from desc",
        )
        for row in rows:
            if not row.effective_to or getdate(row.effective_to) >= ref:
                return _cast(row.value, row.data_type)

    if policy_code in DEFAULT_POLICIES:
        return DEFAULT_POLICIES[policy_code][0]
    return default
