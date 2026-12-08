import frappe
from frappe.model.document import Document


class PAAMSReviewTask(Document):
    def validate(self):
        if not self.dedup_key:
            self.dedup_key = f"{self.reference_doctype}|{self.reference_name}|{self.level}|{self.due_date}"

        if self.status == "Da_Xong" and self.task_type == "Lease_Expiry":
            if not self.flags.auto_closed and not self.outcome:
                frappe.throw("Vui lòng chọn kết quả xử lý (outcome) trước khi đóng việc rà soát hợp đồng.")

        if self.status == "Bo_Qua" and not (self.skip_reason or "").strip():
            frappe.throw("Vui lòng nhập lý do bỏ qua (skip_reason).")
