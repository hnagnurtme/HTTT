import frappe


def validate_asset(doc, method=None):
    """Ensure unique paams_serial_no for equipment and populate paams_qr_code_url."""
    serial = (doc.get("paams_serial_no") or "").strip()
    if serial:
        dup = frappe.db.exists(
            "Asset",
            {
                "paams_serial_no": serial,
                "name": ["!=", doc.name],
            },
        )
        if dup:
            frappe.throw(f"Số serial '{serial}' đã tồn tại trên tài sản {dup}.")

    if doc.name and not doc.get("paams_qr_code_url") and frappe.db.has_column("Asset", "paams_qr_code_url"):
        doc.paams_qr_code_url = f"/app/asset/{doc.name}"


def validate_maintenance_log(doc, method=None):
    """Require paams_ly_do_doi_huy when rescheduling due_date or cancelling maintenance log."""
    if doc.is_new():
        return

    reason = (doc.get("paams_ly_do_doi_huy") or "").strip()
    old_due_date = frappe.db.get_value("Asset Maintenance Log", doc.name, "due_date")
    if old_due_date and doc.due_date and str(doc.due_date) != str(old_due_date) and not reason:
        frappe.throw("Vui lòng nhập lý do dời lịch (paams_ly_do_doi_huy) khi thay đổi ngày đến hạn bảo trì.")

    if doc.maintenance_status == "Cancelled" and not reason:
        frappe.throw("Vui lòng nhập lý do hủy đợt bảo trì (paams_ly_do_doi_huy).")
