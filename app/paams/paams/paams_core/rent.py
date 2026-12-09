"""Shared rent-schedule bucket logic so dashboard and reports always agree."""

from frappe.utils import flt, getdate


def classify_rent_row(row, today) -> tuple[str, float]:
    """Return (bucket, amount) with bucket in paid/exempt/overdue/unpaid."""
    amount = flt(row.get("so_tien_phai_nop"))
    status = row.get("trang_thai")
    if status == "Da_Nop":
        return "paid", amount
    if status == "Mien_Giam":
        return "exempt", amount
    due = row.get("han_nop")
    if status == "Qua_Han" or (status == "Chua_Nop" and due and getdate(due) < getdate(today)):
        return "overdue", amount + flt(row.get("tien_cham_nop"))
    return "unpaid", amount
