import frappe
from frappe.model.document import Document
from frappe.utils import add_days, cint, flt, getdate, nowdate
from paams.paams_core.policy import get_value

URBAN_DOUBLE_GROUPS = {"Lan_Chiem_D13", "Sai_Muc_Dich_D8_10"}


class PAAMSLandViolation(Document):
    def validate(self):
        parcel = None
        if self.thua_dat:
            parcel = frappe.db.get_value(
                "PAAMS Land Parcel",
                self.thua_dat,
                ["dia_ban", "unit_type", "dien_tich", "legal_status", "physical_status"],
                as_dict=True,
            )
            if parcel:
                self.dia_ban = parcel.dia_ban
                self.unit_type = parcel.unit_type or "Xa"

        # Đồng bộ đơn vị diện tích vi phạm m² <-> ha và kiểm tra không vượt diện tích thửa đất
        m2 = flt(self.get("dien_tich_vi_pham_m2"))
        ha = flt(self.get("dien_tich_vi_pham_ha"))
        if m2 > 0:
            self.dien_tich_vi_pham_ha = round(m2 / 10000.0, 4)
        elif ha > 0 and hasattr(self, "dien_tich_vi_pham_m2"):
            self.dien_tich_vi_pham_m2 = round(ha * 10000.0, 2)
            m2 = self.dien_tich_vi_pham_m2

        if parcel and parcel.dien_tich and m2 > flt(parcel.dien_tich):
            frappe.throw(
                f"Diện tích vi phạm ({m2} m²) không được vượt quá diện tích thửa đất ({parcel.dien_tich} m²)."
            )

        fix_days = cint(get_value("ABANDON_FIX_DAYS", default=60))
        if self.ngay_bat_dau_60_ngay_khac_phuc:
            self.ngay_het_han_60_ngay = add_days(self.ngay_bat_dau_60_ngay_khac_phuc, fix_days)

        # Số lợi bất hợp pháp phải nộp NSNN sau khấu trừ (Đ.3 NĐ 281/2026)
        self.so_loi_phai_nop = max(0.0, flt(self.get("so_loi_bat_hop_phap")) - flt(self.get("khau_tru_da_nop_nsnn")))

        # BR-L15: hệ số chủ thể độc lập hệ số địa bàn (K.2 Đ.5: tổ chức = 2 lần cá nhân)
        self.he_so_chu_the = 2 if self.loai_chu_the == "To_Chuc" else 1

        # BR-L16: Bất khả kháng -> miễn phạt & chặn thu hồi
        if cint(self.is_force_majeure):
            self.he_so_dia_ban = 1
            self.muc_phat_de_xuat = 0.0
            self.tham_quyen = "Chu_Tich_Cap_Xa"
            if cint(self.da_chuyen_thu_hoi_d81):
                frappe.throw(
                    "Đất thuộc diện bất khả kháng (K.9 Đ.81) — nghiêm cấm chuyển thu hồi đất do vi phạm (BR-L16)."
                )
            return

        # BR-L16: Đ.24 bỏ hoang phải đủ 60 ngày khắc phục mới cho thu hồi
        if self.nhom_vi_pham == "Bo_Hoang_D24" and cint(self.da_chuyen_thu_hoi_d81):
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

        self.muc_phat_de_xuat = round(flt(self.muc_phat_co_ban) * self.he_so_dia_ban * self.he_so_chu_the, 2)

        # BR-L15: Vo_Chong_Chung_QSDD gom như 1 cá nhân (trần 250tr); To_Chuc trần 500tr
        cap_ind = flt(get_value("COMMUNE_FINE_CAP_IND", default=250000000.0))
        cap_org = flt(get_value("COMMUNE_FINE_CAP_ORG", default=500000000.0))
        cap = cap_org if self.loai_chu_the == "To_Chuc" else cap_ind

        if self.muc_phat_de_xuat > cap:
            self.tham_quyen = "Escalate_To_Provincial_Chairman"
        else:
            self.tham_quyen = "Chu_Tich_Cap_Xa"

    def before_submit(self):
        # BR-L01: Chặn ban hành QĐ xử phạt/cưỡng chế trên thửa chưa xác minh nguồn gốc hoặc lấn chiếm trước 01/07/2014
        if self.thua_dat:
            parcel = frappe.db.get_value(
                "PAAMS Land Parcel", self.thua_dat, ["legal_status", "physical_status"], as_dict=True
            )
            if parcel and (
                parcel.legal_status == "Origin_Unverified" or parcel.physical_status == "Encroached_Pre2014"
            ):
                has_review = frappe.db.exists(
                    "PAAMS Land Origin Review",
                    {
                        "thua_dat": self.thua_dat,
                        "docstatus": 1,
                        "ket_luan": "Thuoc_Quy_5_Chuyen_Xu_Phat",
                    },
                )
                if not has_review:
                    frappe.throw(
                        "Thửa đất thuộc diện chưa rõ nguồn gốc hoặc lấn chiếm trước 01/07/2014 (BR-L01). "
                        "Bắt buộc hoàn thành Xác minh nguồn gốc (PAAMS Land Origin Review) trước khi ban hành QĐ xử phạt."
                    )

        # BR-L15: Khóa nút ban hành QĐ xử phạt cấp xã nếu vượt trần 250tr/500tr
        if (
            self.tham_quyen == "Escalate_To_Provincial_Chairman"
            and not self.flags.allow_provincial_escalation
        ):
            frappe.throw(
                "Mức phạt đề xuất vượt trần thẩm quyền cấp xã/phường (250 triệu cá nhân / 500 triệu tổ chức). "
                "Chủ tịch UBND cấp xã không được ban hành QĐ xử phạt — bắt buộc chuyển hồ sơ lên Chủ tịch UBND cấp tỉnh."
            )
