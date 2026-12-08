import frappe


def _auto_close_tasks(reference_doctype: str, reference_name: str, note: str):
    open_tasks = frappe.get_all(
        "PAAMS Review Task",
        filters={
            "reference_doctype": reference_doctype,
            "reference_name": reference_name,
            "status": ["in", ["Mo", "Dang_Xu_Ly"]],
        },
        pluck="name",
    )
    for task_name in open_tasks:
        task = frappe.get_doc("PAAMS Review Task", task_name)
        task.flags.auto_closed = True
        task.status = "Da_Xong"
        task.notes = f"{task.notes or ''}\n[Tự đóng] {note}".strip()
        task.save(ignore_permissions=True)


def close_tasks_if_lease_ended(doc, method=None):
    state = getattr(doc, "workflow_state", None)
    if state in ("Hết hạn", "Thanh lý", "Lưu trữ") or doc.docstatus == 2:
        _auto_close_tasks("PAAMS Land Lease", doc.name, f"Hợp đồng chuyển sang trạng thái {state or 'Cancelled'}.")


def close_tasks_if_maintenance_done(doc, method=None):
    if doc.maintenance_status in ("Completed", "Cancelled") or doc.docstatus == 2:
        _auto_close_tasks(
            "Asset Maintenance Log",
            doc.name,
            f"Đợt bảo trì chuyển sang {doc.maintenance_status or 'Cancelled'}.",
        )


def close_tasks_if_campaign_done(doc, method=None):
    if doc.trang_thai == "Hoan_Thanh":
        _auto_close_tasks(
            "PAAMS Inventory Campaign",
            doc.name,
            f"Đợt kiểm kê định kỳ {doc.ky} đã hoàn thành ({doc.ty_le_hoan_thanh}%).",
        )


def close_tasks_if_incident_resolved(doc, method=None):
    if doc.ket_luan in ("Khong_Can_Sua", "Trung_Lap"):
        _auto_close_tasks(
            "PAAMS Incident",
            doc.name,
            f"Sự cố đã được xác minh: {doc.ket_luan}.",
        )
