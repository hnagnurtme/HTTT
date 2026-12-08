import frappe
from frappe.model.document import Document
from frappe.utils import getdate, nowdate


class PAAMSLessee(Document):
    def validate(self):
        if self.is_auction_banned and self.ban_until_date and getdate(self.ban_until_date) < getdate(nowdate()):
            self.is_auction_banned = 0
