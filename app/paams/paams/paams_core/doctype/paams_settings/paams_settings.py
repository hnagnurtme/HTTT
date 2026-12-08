import frappe
from frappe.model.document import Document


class PAAMSSettings(Document):
    def validate(self):
        if not (self.lease_notice_days > self.lease_warning_days > self.lease_urgent_days > 0):
            frappe.throw("Mốc nhắc hạn hợp đồng phải giảm dần: Thông báo > Cảnh báo > Khẩn cấp > 0.")
        if self.maintenance_due_days <= 0:
            frappe.throw("Số ngày nhắc bảo trì trước hạn phải lớn hơn 0.")
        if not (1 <= self.campaign_day <= 28):
            frappe.throw("Ngày kích hoạt kiểm kê phải nằm trong khoảng 1 đến 28.")
        if self.ai_timeout_s <= 0:
            frappe.throw("Timeout AI Gateway phải lớn hơn 0 giây.")
