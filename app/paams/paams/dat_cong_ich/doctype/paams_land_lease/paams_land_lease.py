import frappe
from frappe.model.document import Document
from frappe.utils import add_months, cint, date_diff, flt, getdate, nowdate
from paams.paams_core.policy import get_value


class PAAMSLandLease(Document):
    def validate(self):
        self._sync_location()
        self._sync_lessee_info()
        self._validate_parcel_eligibility()
        self._validate_dates_and_terms()
        self._validate_auction_link()
        self._auto_generate_rent_schedule()
        self._validate_rent_schedule()
        self._validate_no_overlapping_active_lease()

    def _sync_location(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

    def _sync_lessee_info(self):
        lessee_id = self.get("ben_thue_lessee")
        if lessee_id and frappe.db.exists("PAAMS Lessee", lessee_id):
            lessee = frappe.get_doc("PAAMS Lessee", lessee_id)
            if lessee.is_auction_banned:
                frappe.throw(
                    f"Cá nhân {lessee.ho_ten} ({lessee.name}) đang trong thời hạn bị cấm đấu giá / thuê đất công ích "
                    f"(đến {lessee.ban_until_date or 'không xác định'})."
                )
            self.ben_thue = lessee.ho_ten
            self.cccd_ben_thue = lessee.cccd
            self.sdt_ben_thue = lessee.sdt
            self.dia_chi_ben_thue = lessee.dia_chi_thuong_tru
            self.is_local_individual = lessee.is_local_individual

    def _validate_parcel_eligibility(self):
        if not self.thua_dat or self.docstatus != 0:
            return
        parcel = frappe.db.get_value(
            "PAAMS Land Parcel",
            self.thua_dat,
            ["legal_status", "physical_status", "dien_tich_con_lai", "dien_tich"],
            as_dict=True,
        )
        if not parcel:
            return

        if parcel.legal_status != "Active_5Percent_Fund":
            frappe.throw(
                f"Thửa đất {self.thua_dat} có trạng thái pháp lý '{parcel.legal_status}' — "
                "chỉ được lập hợp đồng cho thuê đối với thửa thuộc quỹ đất 5% hợp lệ (Active_5Percent_Fund)."
            )

        if parcel.physical_status != "Vacant_Clean":
            frappe.throw(
                f"Thửa đất {self.thua_dat} hiện đang ở trạng thái '{parcel.physical_status}' — "
                "chỉ được lập hợp đồng cho thuê đối với đất sạch đang trống (Vacant_Clean)."
            )

        area = float(self.get("dien_tich_cho_thue") or 0)
        avail = float(parcel.dien_tich_con_lai if parcel.dien_tich_con_lai is not None else (parcel.dien_tich or 0))
        if area > 0 and area > avail:
            frappe.throw(
                f"Diện tích cho thuê ({area} m²) vượt quá diện tích quỹ 5% còn lại của thửa đất ({avail} m²)."
            )

    def _validate_dates_and_terms(self):
        start = getdate(self.ngay_bat_dau)
        end = getdate(self.ngay_het_han)
        if end <= start:
            frappe.throw("Ngày hết hạn hợp đồng phải sau ngày bắt đầu.")

        days = date_diff(end, start)
        self.lease_term_years = round(days / 365.25, 2)

        # BR-L02: Thời hạn cho thuê đất công ích <= MAX_LEASE_YEARS (từ PAAMS Legal Policy)
        max_years = float(get_value("MAX_LEASE_YEARS", on_date=start, default=10.0))
        if self.lease_term_years > max_years:
            frappe.throw(
                f"Thời hạn thuê đất công ích ({self.lease_term_years} năm) vượt quá giới hạn pháp lý tối đa {int(max_years)} năm (Đ.179 LĐĐ 2024)."
            )

        if self.payment_mode != "Annual":
            frappe.throw("Đất công ích 5% chỉ cho phép hình thức trả tiền thuê hằng năm (Annual).")

        # BR-L03: Bên thuê phải là cá nhân tại địa phương
        if not cint(self.is_local_individual):
            frappe.throw("Bên thuê đất công ích 5% phải là cá nhân tại địa phương.")

        if flt(self.gia_thue_nam) <= 0:
            frappe.throw("Giá thuê hằng năm phải lớn hơn 0.")

    def _validate_auction_link(self):
        """K.3 Đ.179 LĐĐ 2024: thuê đất công ích 5% theo hình thức đấu giá; ngoại lệ cửa sổ 12 tháng (K.6 Đ.124)."""
        if self.docstatus != 0 or self.flags.skip_auction_link or frappe.flags.skip_auction_link:
            return

        if cint(self.get("cho_thue_khong_dau_gia_12m")):
            if not (self.get("so_vb_chap_thuan_khong_dg") or "").strip():
                frappe.throw("Thuê không đấu giá phải nhập số văn bản chấp thuận cho thuê không đấu giá.")
            window = frappe.db.get_value(
                "PAAMS Land Auction",
                {"thua_dat": self.thua_dat, "docstatus": 1, "open_12m_window": 1},
                "window_12m_expires_on",
            )
            if not window:
                frappe.throw(
                    f"Thửa đất {self.thua_dat} chưa có phiên đấu giá không thành lần 2 hợp lệ nên không được thuê không đấu giá (K.6 Đ.124)."
                )
            if getdate(self.ngay_bat_dau) > getdate(window):
                frappe.throw(f"Đã quá hạn cửa sổ 12 tháng cho thuê không đấu giá (đến {window}).")
            return

        if not self.tu_dau_gia:
            frappe.throw("Hợp đồng thuê đất công ích 5% bắt buộc phải từ một phiên đấu giá thành công (K.3 Đ.179 LĐĐ 2024).")

        auction = frappe.db.get_value(
            "PAAMS Land Auction",
            self.tu_dau_gia,
            ["docstatus", "ket_qua_phien", "thua_dat", "nguoi_trung_dau_gia", "gia_trung"],
            as_dict=True,
        )
        if not auction or auction.docstatus != 1 or auction.ket_qua_phien != "Thanh_Cong":
            frappe.throw(f"Phiên đấu giá {self.tu_dau_gia} chưa được duyệt hoặc không ở trạng thái Thành công.")
        if auction.thua_dat != self.thua_dat:
            frappe.throw(f"Phiên đấu giá {self.tu_dau_gia} không thuộc thửa đất {self.thua_dat}.")
        if self.get("ben_thue_lessee") != auction.nguoi_trung_dau_gia:
            frappe.throw("Bên thuê phải là người trúng đấu giá của phiên đã chọn (K.5 Đ.56 46/VBHN-BNNMT).")

        used = frappe.db.get_value(
            "PAAMS Land Lease",
            {"tu_dau_gia": self.tu_dau_gia, "docstatus": ["<", 2], "name": ["!=", self.name]},
            "name",
        )
        if used:
            frappe.throw(f"Phiên đấu giá {self.tu_dau_gia} đã được dùng cho hợp đồng {used}.")

        if not flt(self.gia_thue_nam) and flt(auction.gia_trung):
            self.gia_thue_nam = auction.gia_trung

    def _auto_generate_rent_schedule(self):
        if self.docstatus != 0 or self.rent_schedule:
            return
        if not self.ngay_bat_dau or not self.ngay_het_han or not flt(self.gia_thue_nam):
            return
        start = getdate(self.ngay_bat_dau)
        end = getdate(self.ngay_het_han)
        deposit = 0.0
        if self.tu_dau_gia:
            deposit = flt(frappe.db.get_value("PAAMS Land Auction", self.tu_dau_gia, "tien_dat_coc"))

        # Kỳ thu theo chu kỳ tròn năm tính từ ngày bắt đầu hợp đồng; kỳ cuối tính tỷ lệ theo số ngày thực tế
        idx = 0
        while True:
            period_start = getdate(add_months(start, 12 * idx))
            if period_start >= end:
                break
            period_end = getdate(add_months(start, 12 * (idx + 1)))
            amount = flt(self.gia_thue_nam)
            if period_end > end:
                amount = round(amount * date_diff(end, period_start) / 365.25, 2)
            due = start if idx == 0 else period_start
            offset = min(amount, deposit) if idx == 0 and deposit > 0 else 0.0
            self.append(
                "rent_schedule",
                {
                    "ky_thu": str(idx + 1),
                    "han_nop": due,
                    "so_tien_phai_nop": amount,
                    "tien_dat_coc_doi_tru": offset,
                    "so_tien_thuc_nop": max(0.0, amount - offset),
                    "trang_thai": "Chua_Nop",
                },
            )
            idx += 1

    def _validate_rent_schedule(self):
        # BR-L09: Chặn chuyển Da_Nop nếu thiếu so_bien_lai_nsnn; Mien_Giam bắt buộc rent_exemption_decision_id
        for row in self.rent_schedule or []:
            row.so_tien_thuc_nop = max(0.0, flt(row.so_tien_phai_nop) - flt(row.get("tien_dat_coc_doi_tru")))
            if row.trang_thai == "Da_Nop" and not (row.so_bien_lai_nsnn or "").strip():
                frappe.throw(
                    f"Kỳ thu {row.ky_thu}: Không thể chuyển trạng thái 'Đã nộp' khi thiếu số biên lai NSNN."
                )
            if row.trang_thai == "Mien_Giam" and not (row.rent_exemption_decision_id or "").strip():
                frappe.throw(
                    f"Kỳ thu {row.ky_thu}: Trạng thái 'Miễn/Giảm' bắt buộc phải có số Quyết định miễn/giảm."
                )

    def _validate_no_overlapping_active_lease(self):
        # BR-L11: Một thửa chỉ có tối đa 1 hợp đồng đang Hiệu lực
        active_filters = {
            "thua_dat": self.thua_dat,
            "docstatus": 1,
            "name": ["!=", self.name],
        }
        has_workflow = frappe.db.has_column("PAAMS Land Lease", "workflow_state")
        if has_workflow:
            active_filters["workflow_state"] = "Hiệu lực"

        existing = frappe.db.get_value("PAAMS Land Lease", active_filters, "name")
        if existing:
            frappe.throw(
                f"Thửa đất {self.thua_dat} đã có hợp đồng đang hiệu lực ({existing}). "
                "Không thể tạo hoặc kích hoạt thêm hợp đồng thứ hai."
            )

    def _has_clean_handover(self) -> bool:
        if not frappe.db.exists("DocType", "PAAMS Lease Handover"):
            return True
        return bool(
            frappe.db.exists(
                "PAAMS Lease Handover",
                {
                    "hop_dong": self.name,
                    "loai_ban_giao": "Thu_Hoi_Mat_Bang_Sach",
                    "docstatus": 1,
                },
            )
        )

    def before_submit(self):
        # Tách nhiệm vụ: Cán bộ địa chính lập và trình ký; chỉ Lãnh đạo/Quản trị mới được duyệt (Submit) hợp đồng.
        approvers = {"PAAMS Leader", "PAAMS Admin", "System Manager"}
        if frappe.session.user != "Administrator" and not approvers.intersection(
            frappe.get_roles(frappe.session.user)
        ):
            frappe.throw(
                "Chỉ Lãnh đạo UBND hoặc Quản trị viên mới được duyệt ký hợp đồng. "
                "Cán bộ địa chính vui lòng trình ký (chuyển sang 'Chờ duyệt ký').",
                frappe.PermissionError,
            )

    def on_submit(self):
        self._update_parcel_status("Leased")

    def on_update_after_submit(self):
        self._validate_rent_schedule()
        state = getattr(self, "workflow_state", None)
        before = self.get_doc_before_save()
        old_state = getattr(before, "workflow_state", None) if before else None
        if state not in ("Hết hạn", "Thanh lý", "Lưu trữ"):
            return
        # Chỉ xử lý khi có chuyển trạng thái; lưu lại field khác (đính kèm, biên lai...) không được đổi thửa đất
        if state == old_state:
            return

        unpaid = [
            row.ky_thu
            for row in (self.rent_schedule or [])
            if row.trang_thai in ("Chua_Nop", "Qua_Han")
        ]
        has_handover = self._has_clean_handover()

        if state == "Thanh lý":
            if unpaid:
                frappe.throw(
                    f"Không thể thanh lý hợp đồng khi còn kỳ thu chưa nộp NSNN: {', '.join(unpaid)}."
                )
            if not has_handover and self.ly_do_ket_thuc != "Thu_Hoi":
                frappe.throw(
                    "Không thể thanh lý hợp đồng khi chưa có Biên bản bàn giao mặt bằng sạch "
                    "(PAAMS Lease Handover đã Submit, BR-L11)."
                )
            self._update_parcel_status("Vacant_Clean")
        elif state == "Hết hạn":
            if not unpaid and has_handover:
                self._update_parcel_status("Vacant_Clean")
            else:
                self._update_parcel_status("Expired_Unreturned")

    def on_cancel(self):
        self._update_parcel_status("Vacant_Clean")

    def _other_active_lease(self):
        filters = {"thua_dat": self.thua_dat, "docstatus": 1, "name": ["!=", self.name]}
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            filters["workflow_state"] = "Hiệu lực"
        return frappe.db.get_value("PAAMS Land Lease", filters, "name")

    def _update_parcel_status(self, new_status: str):
        if not self.thua_dat or not frappe.db.exists("PAAMS Land Parcel", self.thua_dat):
            return
        # Không ghi đè trạng thái nếu thửa đã thuộc hợp đồng hiệu lực khác (BR-L11)
        if new_status != "Leased" and self._other_active_lease():
            return
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        if parcel.physical_status == new_status:
            return
        parcel.flags.allow_physical_status_change = True
        parcel.physical_status = new_status
        if new_status == "Vacant_Clean" and hasattr(parcel, "vacant_since_date"):
            parcel.vacant_since_date = nowdate()
        parcel.save(ignore_permissions=True)
