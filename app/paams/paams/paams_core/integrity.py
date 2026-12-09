import hashlib
import os
import frappe


def _audit_missing(name: str):
    frappe.get_doc(
        {
            "doctype": "PAAMS Audit Log",
            "actor": "Administrator",
            "action": "DOCUMENT_FILE_MISSING",
            "target_doctype": "PAAMS Document",
            "target_name": name,
            "details": "Không tìm thấy tệp gốc khi đối soát SHA-256.",
        }
    ).insert(ignore_permissions=True)


def verify_documents_integrity() -> dict:
    """D3.4.3: Đối soát SHA-256 định kỳ của toàn bộ PAAMS Document để phát hiện tệp bị sửa trái phép."""
    docs = frappe.get_all(
        "PAAMS Document",
        filters={"file": ["is", "set"]},
        fields=["name", "file", "sha256", "integrity_status"],
    )

    checked = 0
    mismatched = []
    missing = []

    for d in docs:
        checked += 1
        file_doc = frappe.db.get_value(
            "File", {"file_url": d.file}, ["name", "is_private", "file_url"], as_dict=True
        )
        if not file_doc:
            missing.append(d.name)
            frappe.db.set_value("PAAMS Document", d.name, "integrity_status", "Thieu_File")
            _audit_missing(d.name)
            continue

        file_path = frappe.get_site_path(
            "private" if file_doc.is_private else "public",
            "files",
            os.path.basename(file_doc.file_url),
        )
        if not os.path.exists(file_path):
            missing.append(d.name)
            frappe.db.set_value("PAAMS Document", d.name, "integrity_status", "Thieu_File")
            _audit_missing(d.name)
            continue

        h = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                h.update(chunk)
        actual_hash = h.hexdigest()

        if not d.sha256:
            # Chưa có hash gốc: lưu lại để các lần sau đối soát được, đánh dấu riêng thay vì 'Hợp lệ'
            frappe.db.set_value(
                "PAAMS Document", d.name, {"sha256": actual_hash, "integrity_status": "Chua_Co_Hash"}
            )
            continue

        if actual_hash != d.sha256:
            mismatched.append(d.name)
            frappe.db.set_value("PAAMS Document", d.name, "integrity_status", "Sai_Lech")
            frappe.get_doc(
                {
                    "doctype": "PAAMS Audit Log",
                    "actor": "Administrator",
                    "action": "DOCUMENT_INTEGRITY_MISMATCH",
                    "target_doctype": "PAAMS Document",
                    "target_name": d.name,
                    "details": f"SHA-256 sai lệch: expected={d.sha256}, actual={actual_hash}",
                }
            ).insert(ignore_permissions=True)
        else:
            frappe.db.set_value("PAAMS Document", d.name, "integrity_status", "Hop_Le")

    return {"checked": checked, "mismatched": mismatched, "missing": missing}
