import frappe
from frappe.model.document import Document
from frappe.utils import getdate


class PAAMSLandOriginReview(Document):
    def validate(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")
        if self.moc_su_dung_tu:
            self.is_pre_2014 = 1 if getdate(self.moc_su_dung_tu) < getdate("2014-07-01") else 0

    def on_submit(self):
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        if self.ket_luan == "Du_DK_Cap_So_Giam_Quy":
            parcel.dien_tich_con_lai = 0
            parcel.save(ignore_permissions=True)
        elif self.ket_luan == "Thuoc_Quy_5_Chuyen_Xu_Phat":
            parcel.legal_status = "Active_5Percent_Fund"
            parcel.save(ignore_permissions=True)
