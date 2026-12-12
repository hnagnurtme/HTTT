import frappe

from paams.tai_san.qr import asset_ui_path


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

    # D2.2.5: Đường dẫn QR trỏ thẳng về React PAAMS UI; luôn tính lại để khớp
    # với get_qr_svg kể cả khi đổi loại tài sản (công trình <-> thiết bị).
    if doc.name and frappe.db.has_column("Asset", "paams_qr_code_url"):
        doc.paams_qr_code_url = asset_ui_path(doc.name, doc.get("paams_loai"))


CORRECTIVE_MAINTENANCE = "Corrective Maintenance"


def _incident_for_log(doc):
    """Return the PAAMS Incident that spawned this maintenance log (or None).

    A log inserted by PAAMS Incident carries ``flags.paams_incident`` (the incident is not yet linked
    through ``bao_tri_dot_xuat`` at that point); later saves look the incident up by that link.
    """
    flagged = doc.flags.get("paams_incident")
    if flagged:
        return flagged
    if doc.name:
        return frappe.db.get_value(
            "PAAMS Incident",
            {"bao_tri_dot_xuat": doc.name},
            ["name", "creation", "muc_khan"],
            as_dict=True,
        )
    return None


def incident_due_date(incident):
    """D2.5.3: mức Cao hạn trong ngày báo sự cố, mức khác +3 ngày. Tính từ ngày tạo sự cố nên ổn định qua các lần lưu."""
    from frappe.utils import add_days, getdate

    base = getdate(incident.get("creation"))
    return base if incident.get("muc_khan") == "Cao" else getdate(add_days(base, 3))


def _apply_incident_defaults(doc):
    """Đợt bảo trì sinh từ sự cố là sửa chữa đột xuất, hạn ngắn.

    ERPNext fetch_from kéo maintenance_type và due_date từ dòng công việc của kế hoạch (thường là
    Preventive, hạn theo chu kỳ) nên ghi đè lên giá trị đặt khi tạo; hook validate chạy sau bước fetch
    nên đặt lại ở đây để mọi lần lưu đều đúng.
    """
    incident = _incident_for_log(doc)
    if not incident:
        return
    doc.maintenance_type = CORRECTIVE_MAINTENANCE
    if doc.docstatus == 0 and not doc.get("paams_ngay_du_kien_moi"):
        doc.due_date = incident_due_date(incident)


def validate_maintenance_log(doc, method=None):
    """Sync paams_ngay_du_kien_moi -> due_date and require paams_ly_do_doi_huy when the user reschedules or cancels."""
    _apply_incident_defaults(doc)
    if doc.is_new():
        return

    reason = (doc.get("paams_ly_do_doi_huy") or "").strip()
    new_due = doc.get("paams_ngay_du_kien_moi")
    old_due_date = frappe.db.get_value("Asset Maintenance Log", doc.name, "due_date")

    if new_due and str(new_due) != str(doc.due_date):
        doc.due_date = new_due

    # Chỉ đòi lý do khi NGƯỜI DÙNG dời lịch (ngày dự kiến mới khác ngày đã lưu). Khi ERPNext tự tính lại
    # hạn của đợt kế tiếp sau lúc nghiệm thu đợt trước (on_submit -> Asset Maintenance.save), ngày dự kiến mới
    # trống và đây không phải dời lịch: trước đây hook chặn nhầm khiến đợt đã dời lịch không submit được.
    user_rescheduled = bool(new_due) and old_due_date and str(new_due) != str(old_due_date)
    if user_rescheduled and not reason:
        frappe.throw("Vui lòng nhập lý do dời lịch (paams_ly_do_doi_huy) khi thay đổi ngày đến hạn bảo trì.")

    if doc.maintenance_status == "Cancelled" and not reason:
        frappe.throw("Vui lòng nhập lý do hủy đợt bảo trì (paams_ly_do_doi_huy).")


def set_paams_location(doc, method=None):
    """P2-5: gắn địa bàn (paams_location) cho kế hoạch bảo trì, đợt bảo trì, điều chuyển tài sản.

    ERPNext không có trường Link tới Location trên 3 DocType này nên User Permission theo Location không có
    chỗ để lọc: cán bộ Thôn Hà Nam thấy cả của thôn khác. Trường Link paams_location (Custom Field) làm điểm
    áp User Permission; giá trị lấy từ tài sản (điều chuyển: địa điểm nguồn của dòng đầu tiên).
    """
    if not doc.meta.has_field("paams_location"):
        return
    doc.paams_location = resolve_paams_location(doc)


def resolve_paams_location(doc) -> str | None:
    if doc.doctype == "Asset Movement":
        for row in doc.get("assets") or []:
            loc = row.get("source_location") or row.get("target_location")
            if loc:
                return loc
            if row.get("asset"):
                loc = frappe.db.get_value("Asset", row.asset, "location")
                if loc:
                    return loc
        return None
    asset = doc.get("asset_name")
    if asset:
        return frappe.db.get_value("Asset", asset, "location")
    return None


def backfill_paams_location():
    """Điền paams_location cho bản ghi có sẵn (idempotent, chỉ ghi dòng còn trống)."""
    for dt in ("Asset Maintenance", "Asset Maintenance Log", "Asset Movement"):
        if not frappe.db.has_column(dt, "paams_location"):
            continue
        for name in frappe.get_all(dt, filters={"paams_location": ["is", "not set"]}, pluck="name"):
            doc = frappe.get_doc(dt, name)
            loc = resolve_paams_location(doc)
            if loc:
                frappe.db.set_value(dt, name, "paams_location", loc, update_modified=False)
