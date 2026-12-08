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
