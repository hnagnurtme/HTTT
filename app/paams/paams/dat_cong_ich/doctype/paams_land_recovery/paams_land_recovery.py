import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, getdate
from paams.paams_core.policy import get_value


class PAAMSLandRecovery(Document):
    def validate(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

        # BR-L14: Thông báo thu hồi trước >= 60 ngày & khóa bồi thường về đất = 0
        min_notice = int(get_value("RECOVERY_NOTICE_DAYS", default=60))
        notice_gap = date_diff(getdate(self.ngay_du_kien_thu_hoi), getdate(self.ngay_thong_bao))
        if notice_gap < min_notice:
            frappe.throw(
                f"Thời gian thông báo thu hồi ({notice_gap} ngày) phải tối thiểu {min_notice} ngày trước khi thu hồi."
            )

        self.land_compensation = 0.0

        if self.hop_dong and (not self.t1_days or not self.t2_remaining_days):
            lease = frappe.db.get_value(
                "PAAMS Land Lease", self.hop_dong, ["ngay_bat_dau", "ngay_het_han"], as_dict=True
            )
            if lease and lease.ngay_bat_dau and lease.ngay_het_han:
                invest_start = max(
                    getdate(self.ngay_dau_tu) if self.ngay_dau_tu else getdate(lease.ngay_bat_dau),
                    getdate(lease.ngay_bat_dau),
                )
                lease_end = getdate(lease.ngay_het_han)
                self.t1_days = max(1, date_diff(lease_end, invest_start))
                self.t2_remaining_days = max(0, date_diff(lease_end, getdate(self.ngay_du_kien_thu_hoi)))

        if self.calc_mode == "Has_Vouchers":
            total_p = self.gia_tri_quy_doi_thi_truong or (
                (self.p1_san_lap or 0)
                + (self.p2_cai_tao or 0)
                + (self.p3_chong_xoi_mon or 0)
                + (self.p4_khac or 0)
            )
            t1 = self.t1_days or 0
            t2 = self.t2_remaining_days or 0
            if t1 > 0:
                self.chi_phi_dau_tu_con_lai = round((total_p / t1) * min(t2, t1), 2)
            else:
                self.chi_phi_dau_tu_con_lai = 0.0
        else:
            self.chi_phi_dau_tu_con_lai = float(self.dinh_muc_tinh_ap_dung or 0)

        self.tong_chi_tra = round(
            float(self.chi_phi_dau_tu_con_lai or 0)
            + float(self.hoan_tra_tien_thue_tra_truoc or 0)
            + float(self.boi_thuong_cay_trong_vat_nuoi or 0),
            2,
        )
