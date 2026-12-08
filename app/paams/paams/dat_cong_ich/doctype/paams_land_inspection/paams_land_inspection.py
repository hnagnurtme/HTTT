import frappe
from frappe.model.document import Document
from paams.paams_core.policy import get_value


class PAAMSLandInspection(Document):
    def validate(self):
        if self.thua_dat:
            parcel = frappe.db.get_value(
                "PAAMS Land Parcel", self.thua_dat, ["dia_ban", "is_rice_land"], as_dict=True
            )
            if parcel:
                self.dia_ban = parcel.dia_ban
                self.is_rice_land = parcel.is_rice_land

        # BR-L12: Kiểm tra checklist đất chuyên trồng lúa (59/VBHN-BNNMT)
        if self.is_rice_land:
            max_pct = get_value("RICE_MAX_LOWER_PCT", default=20.0)
            max_depth = get_value("RICE_MAX_DEPTH_CM", default=120.0)
            if (self.ty_le_ha_mat_bang or 0) > max_pct or (self.do_sau_cm or 0) > max_depth or self.anh_thuy_loi_lien_ke:
                if self.phat_hien_vi_pham == "Khong":
                    self.phat_hien_vi_pham = "Sai_Muc_Dich"
