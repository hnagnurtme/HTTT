import frappe
from frappe.desk.form import assign_to


def build_dedup_key(reference_doctype: str, reference_name: str, level: str, due_date) -> str:
    return f"{reference_doctype}|{reference_name}|{level}|{due_date}"


def create_task(
    *,
    task_type: str,
    reference_doctype: str,
    reference_name: str,
    level: str,
    due_date,
    dia_ban: str | None = None,
    assigned_to: str | None = None,
    escalated_to_leader: bool = False,
    notes: str | None = None,
    subject: str | None = None,
) -> str:
    """Idempotently create a PAAMS Review Task keyed by dedup_key.

    Returns the existing or newly created PAAMS Review Task name.
    """
    dedup_key = build_dedup_key(reference_doctype, reference_name, level, due_date)
    existing = frappe.db.get_value("PAAMS Review Task", {"dedup_key": dedup_key}, "name")
    if existing:
        return existing

    doc = frappe.get_doc(
        {
            "doctype": "PAAMS Review Task",
            "task_type": task_type,
            "reference_doctype": reference_doctype,
            "reference_name": reference_name,
            "dia_ban": dia_ban,
            "level": level,
            "due_date": due_date,
            "status": "Mo",
            "assigned_to": assigned_to,
            "escalated_to_leader": 1 if escalated_to_leader else 0,
            "notes": notes,
            "dedup_key": dedup_key,
        }
    )
    try:
        doc.insert(ignore_permissions=True)
    except frappe.DuplicateEntryError:
        existing = frappe.db.get_value("PAAMS Review Task", {"dedup_key": dedup_key}, "name")
        if existing:
            return existing
        raise

    if assigned_to:
        assign_to.add(
            {
                "assign_to": [assigned_to],
                "doctype": "PAAMS Review Task",
                "name": doc.name,
                "description": subject or f"[{level}] {reference_doctype}: {reference_name}",
            }
        )
        frappe.get_doc(
            {
                "doctype": "Notification Log",
                "for_user": assigned_to,
                "type": "Alert",
                "document_type": "PAAMS Review Task",
                "document_name": doc.name,
                "subject": subject or f"[{level}] Cần rà soát {reference_doctype} {reference_name}",
            }
        ).insert(ignore_permissions=True)

    return doc.name
