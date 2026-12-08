import frappe


def validate_asset(doc, method=None):
    """Ensure unique paams_serial_no, enforce Leader approval for disposal (D2.2.6), and set React QR URL."""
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

    # D2.2.6: Chỉ Lãnh đạo UBND / Quản trị viên được duyệt chuyển trạng thái sang 'Đã thanh lý'
    if (
        not doc.is_new()
        and frappe.db.has_column("Asset", "paams_tinh_trang_su_dung")
        and doc.get("paams_tinh_trang_su_dung") == "Đã thanh lý"
    ):
        old_status = frappe.db.get_value("Asset", doc.name, "paams_tinh_trang_su_dung")
        if old_status != "Đã thanh lý":
            roles = set(frappe.get_roles(frappe.session.user))
            if not roles.intersection({"PAAMS Leader", "PAAMS Admin", "System Manager", "Administrator"}):
                frappe.throw(
                    "Chỉ Lãnh đạo UBND (PAAMS Leader) mới có thẩm quyền phê duyệt chuyển thiết bị sang 'Đã thanh lý' (D2.2.6)."
                )

    # D2.2.5: Sinh đường dẫn QR trỏ thẳng về React PAAMS UI
    if doc.name and frappe.db.has_column("Asset", "paams_qr_code_url"):
        route = "infra" if doc.get("paams_loai") == "Cong_trinh" else "equipment"
        expected_url = f"/#/{route}?search={doc.name}"
        if not doc.get("paams_qr_code_url") or str(doc.get("paams_qr_code_url")).startswith("/app/asset/"):
            doc.paams_qr_code_url = expected_url


def validate_maintenance_log(doc, method=None):
    """Sync paams_ngay_du_kien_moi -> due_date and require paams_ly_do_doi_huy when rescheduling or cancelling."""
    if doc.is_new():
        return

    reason = (doc.get("paams_ly_do_doi_huy") or "").strip()
    new_due = doc.get("paams_ngay_du_kien_moi")
    if new_due and str(new_due) != str(doc.due_date):
        doc.due_date = new_due

    old_due_date = frappe.db.get_value("Asset Maintenance Log", doc.name, "due_date")
    if old_due_date and doc.due_date and str(doc.due_date) != str(old_due_date) and not reason:
        frappe.throw("Vui lòng nhập lý do dời lịch (paams_ly_do_doi_huy) khi thay đổi ngày đến hạn bảo trì.")

    if doc.maintenance_status == "Cancelled" and not reason:
        frappe.throw("Vui lòng nhập lý do hủy đợt bảo trì (paams_ly_do_doi_huy).")
