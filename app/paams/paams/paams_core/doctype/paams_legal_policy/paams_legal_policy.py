import frappe
from frappe.model.document import Document
from frappe.utils import getdate


class PAAMSLegalPolicy(Document):
    def validate(self):
        if self.effective_to and getdate(self.effective_to) < getdate(self.effective_from):
            frappe.throw("Ngày hết hiệu lực (effective_to) không được trước ngày bắt đầu hiệu lực.")
