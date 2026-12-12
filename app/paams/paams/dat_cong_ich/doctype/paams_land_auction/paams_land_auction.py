import frappe
from frappe.model.document import Document
from frappe.utils import add_months, cint, flt, getdate, nowdate
from paams.paams_core.policy import get_value


class PAAMSLandAuction(Document):
    def validate(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

        self._validate_price_basis()

        # Tự động tính giá khởi điểm từ Bảng giá đất × Hệ số K × Diện tích nếu chưa nhập tay
        if (not self.gia_khoi_diem or self.gia_khoi_diem <= 0) and self.bang_gia and self.he_so_k and self.thua_dat:
            don_gia = float(frappe.db.get_value("PAAMS Land Price Table", self.bang_gia, "don_gia_m2") or 0)
            he_so = float(frappe.db.get_value("PAAMS Land Price K Factor", self.he_so_k, "he_so_k") or 1)
            dien_tich = float(frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dien_tich_con_lai") or 0)
            if don_gia > 0 and dien_tich > 0:
                self.gia_khoi_diem = round(don_gia * he_so * dien_tich, 2)

        max_years = flt(get_value("MAX_LEASE_YEARS", default=10.0))
        max_fee_pct = flt(get_value("MAX_AUCTION_FEE_PCT", default=10.0))
        dep_min = flt(get_value("DEPOSIT_MIN_PCT", default=5.0))
        dep_max = flt(get_value("DEPOSIT_MAX_PCT", default=20.0))

        gia_khoi_diem = flt(self.gia_khoi_diem)
        term_years = flt(self.thoi_han_thue_nam)

        # BR-L02: Thời hạn thuê <= 10 năm
        if term_years <= 0 or term_years > max_years:
            frappe.throw(f"Thời hạn cho thuê trong phương án đấu giá phải từ 1 đến {int(max_years)} năm.")

        if gia_khoi_diem <= 0:
            frappe.throw("Giá khởi điểm phải lớn hơn 0.")

        # BR-L06: Trần phí đấu giá <= 10% giá khởi điểm
        if flt(self.chi_phi_dau_gia) > gia_khoi_diem * (max_fee_pct / 100.0):
            frappe.throw(
                f"Chi phí đấu giá vượt trần pháp lý {max_fee_pct}% giá khởi điểm (Đ.56 46/VBHN-BNNMT)."
            )

        # BR-L06: Tỷ lệ đặt trước 5% - 20%
        if not (dep_min <= flt(self.ty_le_dat_truoc) <= dep_max):
            frappe.throw(f"Tỷ lệ tiền đặt trước phải nằm trong khoảng {dep_min}% đến {dep_max}%.")

        # Danh sách người tham gia: chặn người bị cấm, đếm số người đăng ký & số người dự phiên trả giá hợp lệ
        registered = 0
        eligible = 0
        eligible_lessees: set[str] = set()
        seen: set[str] = set()
        for row in self.bidders or []:
            if row.lessee in seen:
                frappe.throw(f"Người tham gia {row.lessee} bị khai báo trùng trong danh sách.")
            seen.add(row.lessee)
            lessee = frappe.get_doc("PAAMS Lessee", row.lessee)
            if lessee.is_auction_banned:
                frappe.throw(f"Người tham gia {lessee.ho_ten} ({lessee.name}) đang trong thời gian bị cấm đấu giá.")
            if not lessee.is_local_individual:
                frappe.throw(f"Người tham gia {lessee.ho_ten} không phải cá nhân tại địa phương (BR-L03).")
            if cint(row.du_dieu_kien) and cint(row.da_nop_dat_truoc):
                registered += 1
                # Điều 125 K.6 Luật Đất đai 2024: phải dự phiên và trả giá hợp lệ (>= giá khởi điểm)
                if cint(row.get("du_phien")) and flt(row.gia_tra_cao_nhat) >= gia_khoi_diem:
                    eligible += 1
                    eligible_lessees.add(row.lessee)

        if self.bidders:
            self.so_nguoi_dang_ky_hop_le = registered
            self.so_nguoi_hop_le = eligible

        # BR-L07: < 2 người trả giá hợp lệ -> không được Thanh_Cong; Bo_Coc giữ nguyên để áp cấm đấu giá
        if cint(self.so_nguoi_hop_le) < 2 and self.ket_qua_phien == "Thanh_Cong":
            frappe.throw(
                "Phiên đấu giá có dưới 2 người dự phiên và trả giá hợp lệ (< 2) bắt buộc chuyển 'Không thành' "
                "— nghiêm cấm trao đất cho 1 người (BR-L07, K.6 Đ.125 Luật Đất đai 2024)."
            )

        if self.ket_qua_phien == "Thanh_Cong":
            if not self.nguoi_trung_dau_gia:
                frappe.throw("Phiên đấu giá thành công phải chọn người trúng đấu giá.")
            if self.bidders and self.nguoi_trung_dau_gia not in eligible_lessees:
                frappe.throw("Người trúng đấu giá phải nằm trong danh sách người trả giá hợp lệ.")
            if flt(self.gia_trung) < gia_khoi_diem:
                frappe.throw("Giá trúng đấu giá không được thấp hơn giá khởi điểm.")
        elif self.ket_qua_phien == "Khong_Thanh":
            self.nguoi_trung_dau_gia = None
            if not self.ly_do_khong_thanh:
                frappe.throw("Phiên không thành phải chọn lý do không thành (K.6 Đ.125).")
            if self.ly_do_khong_thanh == "Khong_Co_Nguoi_Hoac_1_Nguoi_DK" and registered >= 2:
                frappe.throw(
                    "Không thể chọn lý do '0 hoặc 1 người đăng ký' khi đã có từ 2 người đăng ký hợp lệ trở lên."
                )

        # Chỉ phiên không thành do 0/1 người đăng ký (điểm b K.6 Đ.125) mới được cộng dồn mở cửa sổ 12 tháng (K.6 Đ.124)
        prior_qualifying = frappe.db.count(
            "PAAMS Land Auction",
            {
                "thua_dat": self.thua_dat,
                "docstatus": 1,
                "ket_qua_phien": "Khong_Thanh",
                "ly_do_khong_thanh": "Khong_Co_Nguoi_Hoac_1_Nguoi_DK",
                "name": ["!=", self.name],
            },
        )
        prior_failed = frappe.db.count(
            "PAAMS Land Auction",
            {
                "thua_dat": self.thua_dat,
                "docstatus": 1,
                "ket_qua_phien": "Khong_Thanh",
                "name": ["!=", self.name],
            },
        )
        self.window_12m_expires_on = None
        if self.ket_qua_phien == "Khong_Thanh":
            self.failed_auction_count = prior_failed + 1
            qualifying = prior_qualifying + (1 if self.ly_do_khong_thanh == "Khong_Co_Nguoi_Hoac_1_Nguoi_DK" else 0)
            self.open_12m_window = 1 if qualifying >= 2 else 0
            if self.open_12m_window:
                self.window_12m_expires_on = add_months(self.ngay_to_chuc or nowdate(), 12)
        else:
            self.failed_auction_count = prior_failed
            self.open_12m_window = 0

    def _validate_price_basis(self):
        """Bảng giá đất và Hệ số K phải đúng loại đất, địa bàn và năm của thửa đem đấu giá (P2-1)."""
        if self.docstatus != 0 or not self.thua_dat or not (self.bang_gia or self.he_so_k):
            return
        parcel = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, ["dia_ban", "loai_dat"], as_dict=True)
        if not parcel:
            return
        ref_date = getdate(self.ngay_to_chuc or nowdate())

        if self.bang_gia:
            pt = frappe.db.get_value(
                "PAAMS Land Price Table",
                self.bang_gia,
                ["loai_dat", "effective_from", "effective_to"],
                as_dict=True,
            )
            if pt:
                if parcel.loai_dat and pt.loai_dat and pt.loai_dat != parcel.loai_dat:
                    frappe.throw(
                        f"Bảng giá {self.bang_gia} áp dụng cho '{pt.loai_dat}' nhưng thửa {self.thua_dat} là '{parcel.loai_dat}'."
                    )
                if (pt.effective_from and getdate(pt.effective_from) > ref_date) or (
                    pt.effective_to and getdate(pt.effective_to) < ref_date
                ):
                    frappe.throw(f"Bảng giá {self.bang_gia} không có hiệu lực tại ngày {ref_date}.")

        if self.he_so_k:
            k = frappe.db.get_value(
                "PAAMS Land Price K Factor",
                self.he_so_k,
                ["dia_ban", "nam_ap_dung", "loai_dat", "effective_from", "effective_to"],
                as_dict=True,
            )
            if k:
                if k.dia_ban and parcel.dia_ban and k.dia_ban != parcel.dia_ban:
                    frappe.throw(
                        f"Hệ số K {self.he_so_k} thuộc địa bàn '{k.dia_ban}' nhưng thửa {self.thua_dat} thuộc '{parcel.dia_ban}'."
                    )
                if k.nam_ap_dung and int(k.nam_ap_dung) != ref_date.year:
                    frappe.throw(
                        f"Hệ số K {self.he_so_k} áp dụng cho năm {k.nam_ap_dung}, không khớp năm {ref_date.year} của phiên đấu giá."
                    )
                if parcel.loai_dat and k.loai_dat and k.loai_dat != parcel.loai_dat:
                    frappe.throw(
                        f"Hệ số K {self.he_so_k} áp dụng cho '{k.loai_dat}' nhưng thửa {self.thua_dat} là '{parcel.loai_dat}'."
                    )

    def on_submit(self):
        # Đồng bộ số lần ĐG không thành lên PAAMS Land Parcel
        if self.thua_dat and frappe.db.has_column("PAAMS Land Parcel", "failed_auction_count"):
            total_failed = frappe.db.count(
                "PAAMS Land Auction",
                {"thua_dat": self.thua_dat, "docstatus": 1, "ket_qua_phien": "Khong_Thanh"},
            )
            frappe.db.set_value("PAAMS Land Parcel", self.thua_dat, "failed_auction_count", total_failed)

        # BR-L08: Bỏ cọc -> tịch thu cọc NSNN & gắn cờ cấm đấu giá 12 tháng trên PAAMS Lessee
        if self.ket_qua_phien == "Bo_Coc" and self.nguoi_trung_dau_gia:
            lessee = frappe.get_doc("PAAMS Lessee", self.nguoi_trung_dau_gia)
            lessee.is_auction_banned = 1
            lessee.ban_until_date = add_months(self.ngay_to_chuc or nowdate(), 12)
            lessee.ban_reason = f"Bỏ cọc phiên đấu giá {self.name} (tịch thu tiền đặt cọc nộp NSNN cấp xã)."
            lessee.save(ignore_permissions=True)
