import frappe
from frappe.model.document import Document
from frappe.utils import add_months, nowdate
from paams.paams_core.policy import get_value


class PAAMSLandAuction(Document):
    def validate(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

        max_years = get_value("MAX_LEASE_YEARS", default=10.0)
        max_fee_pct = get_value("MAX_AUCTION_FEE_PCT", default=10.0)
        dep_min = get_value("DEPOSIT_MIN_PCT", default=5.0)
        dep_max = get_value("DEPOSIT_MAX_PCT", default=20.0)

        # BR-L02: Thời hạn thuê <= 10 năm
        if (self.thoi_han_thue_nam or 0) <= 0 or self.thoi_han_thue_nam > max_years:
            frappe.throw(f"Thời hạn cho thuê trong phương án đấu giá phải từ 1 đến {int(max_years)} năm.")

        if (self.gia_khoi_diem or 0) <= 0:
            frappe.throw("Giá khởi điểm phải lớn hơn 0.")

        # BR-L06: Trần phí đấu giá <= 10% giá khởi điểm
        if (self.chi_phi_dau_gia or 0) > (self.gia_khoi_diem * (max_fee_pct / 100.0)):
            frappe.throw(
                f"Chi phí đấu giá vượt trần pháp lý {max_fee_pct}% giá khởi điểm (Đ.56 46/VBHN-BNNMT)."
            )

        # BR-L06: Tỷ lệ đặt trước 5% - 20%
        if not (dep_min <= (self.ty_le_dat_truoc or 0) <= dep_max):
            frappe.throw(f"Tỷ lệ tiền đặt trước phải nằm trong khoảng {dep_min}% đến {dep_max}%.")

        # Kiểm tra danh sách bidders (chặn người bị cấm ĐG và tính số người hợp lệ)
        eligible = 0
        for row in self.bidders or []:
            lessee = frappe.get_doc("PAAMS Lessee", row.lessee)
            if lessee.is_auction_banned:
                frappe.throw(f"Người tham gia {lessee.ho_ten} ({lessee.name}) đang trong thời gian bị cấm đấu giá.")
            if not lessee.is_local_individual:
                frappe.throw(f"Người tham gia {lessee.ho_ten} không phải cá nhân tại địa phương (BR-L03).")
            if row.du_dieu_kien and row.da_nop_dat_truoc:
                eligible += 1

        if self.bidders:
            self.so_nguoi_hop_le = eligible

        # BR-L07: < 2 người hợp lệ -> bắt buộc Khong_Thanh, cấm trao đất 1 người
        if (self.so_nguoi_hop_le or 0) < 2:
            if self.ket_qua_phien == "Thanh_Cong":
                frappe.throw(
                    "Phiên đấu giá có dưới 2 người hợp lệ (< 2) bắt buộc chuyển 'Không thành' — nghiêm cấm trao đất cho 1 người (BR-L07)."
                )
            self.ket_qua_phien = "Khong_Thanh"
            self.nguoi_trung_dau_gia = None

        if self.ket_qua_phien == "Khong_Thanh":
            if (self.failed_auction_count or 0) < 1:
                self.failed_auction_count = 1
            if self.failed_auction_count >= 2:
                self.open_12m_window = 1
        else:
            self.open_12m_window = 0

    def on_submit(self):
        # BR-L08: Bỏ cọc -> tịch thu cọc NSNN & gắn cờ cấm đấu giá 12 tháng trên PAAMS Lessee
        if self.ket_qua_phien == "Bo_Coc" and self.nguoi_trung_dau_gia:
            lessee = frappe.get_doc("PAAMS Lessee", self.nguoi_trung_dau_gia)
            lessee.is_auction_banned = 1
            lessee.ban_until_date = add_months(nowdate(), 12)
            lessee.ban_reason = f"Bỏ cọc phiên đấu giá {self.name} (tịch thu tiền đặt cọc nộp NSNN cấp xã)."
            lessee.save(ignore_permissions=True)
