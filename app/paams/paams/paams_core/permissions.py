"""Permission helpers for whitelisted PAAMS APIs (respect Role + User Permission on Location)."""

import frappe

PAAMS_ROLES = {
    "PAAMS Land Officer",
    "PAAMS Asset Officer",
    "PAAMS Leader",
    "PAAMS Admin",
    "PAAMS AI",
    "System Manager",
}


def require_paams_user():
    """Throw unless the current user holds a PAAMS role (or System Manager)."""
    if not PAAMS_ROLES.intersection(frappe.get_roles(frappe.session.user)):
        frappe.throw("Bạn không có quyền truy cập dữ liệu PAAMS.", frappe.PermissionError)


def get_list_all(doctype: str, **kwargs):
    """Permission-aware replacement for frappe.get_all (no implicit 20-row limit)."""
    kwargs.setdefault("limit_page_length", 0)
    return frappe.get_list(doctype, **kwargs)


def count_permitted(doctype: str, filters=None) -> int:
    """Count only records the current user may read (frappe.db.count ignores permissions)."""
    return len(frappe.get_list(doctype, filters=filters or {}, pluck="name", limit_page_length=0))


def get_list_all_or_empty(doctype: str, **kwargs):
    """Like get_list_all, but return [] (and record the DocType) when the user has no read access.

    Dùng cho dashboard tổng hợp: một vai trò không đọc được DocType nào đó thì chỉ mất khối KPI đó,
    không làm hỏng cả trang."""
    if not frappe.has_permission(doctype, "read"):
        _note_restricted(doctype)
        return []
    return get_list_all(doctype, **kwargs)


def count_permitted_or_zero(doctype: str, filters=None) -> int:
    if not frappe.has_permission(doctype, "read"):
        _note_restricted(doctype)
        return 0
    return count_permitted(doctype, filters)


def _note_restricted(doctype: str):
    restricted = frappe.flags.setdefault("paams_restricted_doctypes", [])
    if doctype not in restricted:
        restricted.append(doctype)
