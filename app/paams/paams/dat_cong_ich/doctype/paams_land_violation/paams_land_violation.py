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

    def before_save(self):
        self._guard_provincial_state()

    def before_update_after_submit(self):
        self._guard_provincial_state()

    def _guard_provincial_state(self):
        """Chuyen_Tinh chỉ đặt được qua prepare_provincial_submission (kiểm thẩm quyền, ghi ngày và người lập)."""
        if self.flags.via_provincial_submission:
            return
        if self.trang_thai_chap_hanh == "Chuyen_Tinh" and self.has_value_changed("trang_thai_chap_hanh"):
            frappe.throw(
                "Trạng thái 'Chuyển tỉnh' chỉ được đặt bằng thao tác 'Lập hồ sơ trình tỉnh' "
                "(chỉ áp dụng khi mức phạt vượt thẩm quyền cấp xã).",
                frappe.ValidationError,
            )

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
                "Chủ tịch UBND cấp xã không được ban hành QĐ xử phạt — bắt buộc chuyển hồ sơ lên Chủ tịch UBND cấp tỉnh "
                "(dùng thao tác 'Lập hồ sơ trình tỉnh')."
            )


@frappe.whitelist(methods=["POST"])
def prepare_provincial_submission(name: str, so_cong_van: str | None = None, ghi_chu: str | None = None) -> dict:
    """Lập hồ sơ trình Chủ tịch UBND tỉnh cho vi phạm có mức phạt vượt trần cấp xã (BR-L15).

    Đặt trang_thai_chap_hanh = Chuyen_Tinh, ghi ngày và người lập, trả về bộ thông tin hồ sơ để in/đính kèm.
    Không tính lại mức phạt, không sinh khung phạt theo bậc diện tích: bảng khung phạt cần dữ liệu pháp lý đã
    xác nhận [CẦN KIỂM] nên chưa đưa vào hệ thống.
    """
    doc = frappe.get_doc("PAAMS Land Violation", name)
    doc.check_permission("write")
    if doc.docstatus != 0:
        frappe.throw("Chỉ lập hồ sơ trình tỉnh cho vi phạm còn ở trạng thái Dự thảo.")
    if cint(doc.is_force_majeure):
        frappe.throw("Vi phạm thuộc diện bất khả kháng được miễn phạt (K.9 Đ.81), không có hồ sơ trình tỉnh.")
    doc.run_method("validate")  # tính lại tham_quyen theo dữ liệu hiện tại
    if doc.tham_quyen != "Escalate_To_Provincial_Chairman":
        frappe.throw(
            "Mức phạt đề xuất nằm trong thẩm quyền Chủ tịch UBND cấp xã nên không cần trình tỉnh."
        )
    if not doc.bien_ban_vphc:
        frappe.throw("Cần đính kèm biên bản vi phạm hành chính (bien_ban_vphc) trước khi lập hồ sơ trình tỉnh.")

    doc.trang_thai_chap_hanh = "Chuyen_Tinh"
    doc.ngay_chuyen_ho_so_tinh = nowdate()
    doc.nguoi_chuyen_ho_so_tinh = frappe.session.user
    if so_cong_van:
        doc.so_cong_van_trinh_tinh = so_cong_van
    if ghi_chu:
        doc.ghi_chu_trinh_tinh = ghi_chu
    doc.flags.via_provincial_submission = True
    doc.save()

    cap = flt(get_value("COMMUNE_FINE_CAP_ORG" if doc.loai_chu_the == "To_Chuc" else "COMMUNE_FINE_CAP_IND", default=0))
    return {
        "name": doc.name,
        "trang_thai_chap_hanh": doc.trang_thai_chap_hanh,
        "ngay_chuyen_ho_so_tinh": str(doc.ngay_chuyen_ho_so_tinh),
        "ho_so": {
            "thua_dat": doc.thua_dat,
            "dia_ban": doc.dia_ban,
            "nhom_vi_pham": doc.nhom_vi_pham,
            "loai_chu_the": doc.loai_chu_the,
            "doi_tuong": doc.doi_tuong,
            "dien_tich_vi_pham_m2": doc.dien_tich_vi_pham_m2,
            "muc_phat_co_ban": doc.muc_phat_co_ban,
            "he_so_dia_ban": doc.he_so_dia_ban,
            "he_so_chu_the": doc.he_so_chu_the,
            "muc_phat_de_xuat": doc.muc_phat_de_xuat,
            "tran_tham_quyen_cap_xa": cap,
            "bien_ban_vphc": doc.bien_ban_vphc,
        },
        "luu_y": "Khung phạt theo bậc diện tích chưa được số hóa: cần dữ liệu pháp lý đã xác nhận [CẦN KIỂM].",
    }
