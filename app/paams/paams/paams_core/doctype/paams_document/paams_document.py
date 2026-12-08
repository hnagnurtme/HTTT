import hashlib
import os
import frappe
from frappe.model.document import Document


class PAAMSDocument(Document):
    def validate(self):
        if self.file:
            self._compute_sha256()

    def _compute_sha256(self):
        file_doc = frappe.db.get_value(
            "File",
            {"file_url": self.file},
            ["name", "is_private", "file_url"],
            as_dict=True,
        )
        if not file_doc:
            return
        file_path = frappe.get_site_path(
            "private" if file_doc.is_private else "public",
            "files",
            os.path.basename(file_doc.file_url),
        )
        if os.path.exists(file_path):
            h = hashlib.sha256()
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(65536), b""):
                    h.update(chunk)
            self.sha256 = h.hexdigest()
            self.integrity_status = "Hop_Le"
        else:
            self.integrity_status = "Thieu_File"
