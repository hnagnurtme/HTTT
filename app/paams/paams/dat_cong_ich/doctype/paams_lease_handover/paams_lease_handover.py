import frappe
from frappe.model.document import Document


class PAAMSLeaseHandover(Document):
    def validate(self):
        if self.hop_dong and not self.thua_dat:
            self.thua_dat = frappe.db.get_value("PAAMS Land Lease", self.hop_dong, "thua_dat")

    def before_submit(self):
        if not self.da_ky_2_ben:
            frappe.throw("Biên bản bàn giao bắt buộc phải có xác nhận đã ký đủ 2 bên trước khi Submit.")
