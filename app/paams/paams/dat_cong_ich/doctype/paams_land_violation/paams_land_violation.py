import frappe
from frappe.model.document import Document
from frappe.utils import add_days, getdate, nowdate
from paams.paams_core.policy import get_value

URBAN_DOUBLE_GROUPS = {"Lan_Chiem_D13", "Sai_Muc_Dich_D8_10"}


class PAAMSLandViolation(Document):
    def validate(self):
        if self.thua_dat:
            parcel = frappe.db.get_value(
                "PAAMS Land Parcel", self.thua_dat, ["dia_ban", "unit_type"], as_dict=True
            )
            if parcel:
                self.dia_ban = parcel.dia_ban
                self.unit_type = parcel.unit_type or "Xa"

        fix_days = int(get_value("ABANDON_FIX_DAYS", default=60))
        if self.ngay_bat_dau_60_ngay_khac_phuc:
            self.ngay_het_han_60_ngay = add_days(self.ngay_bat_dau_60_ngay_khac_phuc, fix_days)

        # BR-L16: Bất khả kháng -> miễn phạt & chặn thu hồi
        if self.is_force_majeure:
            self.he_so_dia_ban = 1
            self.muc_phat_de_xuat = 0.0
            self.tham_quyen = "Chu_Tich_Cap_Xa"
            if self.da_chuyen_thu_hoi_d81:
                frappe.throw(
                    "Đất thuộc diện bất khả kháng (K.9 Đ.81) — nghiêm cấm chuyển thu hồi đất do vi phạm (BR-L16)."
                )
            return

        # BR-L16: Đ.24 bỏ hoang phải đủ 60 ngày khắc phục mới cho thu hồi
        if self.nhom_vi_pham == "Bo_Hoang_D24" and self.da_chuyen_thu_hoi_d81:
            if not self.ngay_het_han_60_ngay or getdate(nowdate()) <= getdate(self.ngay_het_han_60_ngay):
                frappe.throw(
                    f"Vi phạm bỏ hoang Đ.24 chỉ được chuyển thu hồi sau khi hết thời hạn {fix_days} ngày buộc đưa đất vào sử dụng (BR-L16)."
                )

        # BR-L15: Chỉ nhân đôi (x2) tại Phường/Đặc khu với Đ.8, Đ.10, Đ.13 (KHÔNG x2 với Đ.18, Đ.24)
        is_urban = (self.unit_type or "Xa") != "Xa"
        if is_urban and self.nhom_vi_pham in URBAN_DOUBLE_GROUPS:
            self.he_so_dia_ban = 2
        else:
            self.he_so_dia_ban = 1

        self.muc_phat_de_xuat = round(float(self.muc_phat_co_ban or 0) * self.he_so_dia_ban, 2)

        # BR-L15: Vo_Chong_Chung_QSDD gom như 1 cá nhân (trần 250tr); To_Chuc trần 500tr
        cap_ind = float(get_value("COMMUNE_FINE_CAP_IND", default=250000000.0))
        cap_org = float(get_value("COMMUNE_FINE_CAP_ORG", default=500000000.0))
        cap = cap_org if self.loai_chu_the == "To_Chuc" else cap_ind

        if self.muc_phat_de_xuat > cap:
            self.tham_quyen = "Escalate_To_Provincial_Chairman"
        else:
            self.tham_quyen = "Chu_Tich_Cap_Xa"
