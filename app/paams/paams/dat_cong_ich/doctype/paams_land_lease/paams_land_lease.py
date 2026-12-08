import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, getdate

MAX_LEASE_TERM_YEARS = 10.0


class PAAMSLandLease(Document):
    def validate(self):
        self._sync_location()
        self._validate_dates_and_terms()
        self._validate_rent_schedule()
        self._validate_no_overlapping_active_lease()

    def _sync_location(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

    def _validate_dates_and_terms(self):
        start = getdate(self.ngay_bat_dau)
        end = getdate(self.ngay_het_han)
        if end <= start:
            frappe.throw("Ngày hết hạn hợp đồng phải sau ngày bắt đầu.")

        days = date_diff(end, start)
        self.lease_term_years = round(days / 365.25, 2)

        # BR-L02: Thời hạn cho thuê đất công ích <= 10 năm, trả tiền hằng năm
        if self.lease_term_years > MAX_LEASE_TERM_YEARS:
            frappe.throw(
                f"Thời hạn thuê đất công ích ({self.lease_term_years} năm) vượt quá giới hạn pháp lý tối đa 10 năm (Đ.179 LĐĐ 2024)."
            )

        if self.payment_mode != "Annual":
            frappe.throw("Đất công ích 5% chỉ cho phép hình thức trả tiền thuê hằng năm (Annual).")

        # BR-L03: Bên thuê phải là cá nhân tại địa phương
        if not self.is_local_individual:
            frappe.throw("Bên thuê đất công ích 5% phải là cá nhân tại địa phương.")

        if (self.gia_thue_nam or 0) <= 0:
            frappe.throw("Giá thuê hằng năm phải lớn hơn 0.")

    def _validate_rent_schedule(self):
        # BR-L09: Chặn chuyển Da_Nop nếu thiếu so_bien_lai_nsnn; Mien_Giam bắt buộc rent_exemption_decision_id
        for row in self.rent_schedule or []:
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

    def on_submit(self):
        self._update_parcel_status("Leased")

    def on_update_after_submit(self):
        self._validate_rent_schedule()
        state = getattr(self, "workflow_state", None)
        if state in ("Hết hạn", "Thanh lý", "Lưu trữ"):
            # Kiểm tra nợ chưa nộp trước khi đóng/thanh lý
            unpaid = [
                row.ky_thu
                for row in (self.rent_schedule or [])
                if row.trang_thai in ("Chua_Nop", "Qua_Han")
            ]
            if unpaid and state == "Thanh lý":
                frappe.throw(
                    f"Không thể thanh lý hợp đồng khi còn kỳ thu chưa nộp NSNN: {', '.join(unpaid)}."
                )
            self._update_parcel_status("Vacant_Clean")

    def on_cancel(self):
        self._update_parcel_status("Vacant_Clean")

    def _update_parcel_status(self, new_status: str):
        if not self.thua_dat or not frappe.db.exists("PAAMS Land Parcel", self.thua_dat):
            return
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.flags.allow_physical_status_change = True
        parcel.physical_status = new_status
        parcel.save(ignore_permissions=True)
