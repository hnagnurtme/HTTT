import frappe
from frappe.model.document import Document
from frappe.utils import cint, date_diff, flt, getdate
from paams.paams_core.policy import get_value


class PAAMSLandRecovery(Document):
    def validate(self):
        if self.thua_dat and not self.dia_ban:
            self.dia_ban = frappe.db.get_value("PAAMS Land Parcel", self.thua_dat, "dia_ban")

        # BR-L14: Thông báo thu hồi trước >= 60 ngày & khóa bồi thường về đất = 0
        min_notice = cint(get_value("RECOVERY_NOTICE_DAYS", default=60))
        notice_gap = date_diff(getdate(self.ngay_du_kien_thu_hoi), getdate(self.ngay_thong_bao))
        if notice_gap < min_notice:
            frappe.throw(
                f"Thời gian thông báo thu hồi ({notice_gap} ngày) phải tối thiểu {min_notice} ngày trước khi thu hồi."
            )

        self.land_compensation = 0.0
        self._validate_recovery_area()

        # Luôn tính lại T1/T2 khi còn Draft để sửa ngày không làm lệch tiền bồi thường
        if self.docstatus == 0 and self.hop_dong:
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
            total_p = flt(self.gia_tri_quy_doi_thi_truong) or (
                flt(self.p1_san_lap) + flt(self.p2_cai_tao) + flt(self.p3_chong_xoi_mon) + flt(self.p4_khac)
            )
            t1 = cint(self.t1_days)
            t2 = cint(self.t2_remaining_days)
            if t1 > 0:
                self.chi_phi_dau_tu_con_lai = round((total_p / t1) * min(t2, t1), 2)
            else:
                self.chi_phi_dau_tu_con_lai = 0.0
        else:
            self.chi_phi_dau_tu_con_lai = flt(self.dinh_muc_tinh_ap_dung)

        self.tong_chi_tra = round(
            flt(self.chi_phi_dau_tu_con_lai)
            + flt(self.hoan_tra_tien_thue_tra_truoc)
            + flt(self.boi_thuong_cay_trong_vat_nuoi),
            2,
        )

    def _parcel_remaining(self) -> float:
        row = frappe.db.get_value(
            "PAAMS Land Parcel", self.thua_dat, ["dien_tich", "dien_tich_con_lai"], as_dict=True
        )
        if not row:
            return 0.0
        return flt(row.dien_tich_con_lai if row.dien_tich_con_lai is not None else row.dien_tich)

    def _validate_recovery_area(self):
        if self.docstatus != 0 or not self.thua_dat:
            return
        remaining = self._parcel_remaining()
        area = flt(self.get("dien_tich_thu_hoi"))
        if area <= 0:
            self.dien_tich_thu_hoi = remaining
        elif area > remaining:
            frappe.throw(f"Diện tích thu hồi ({area} m²) vượt quá diện tích quỹ 5% còn lại ({remaining} m²).")

    def on_submit(self):
        """QT6: Quyết định thu hồi có hiệu lực -> chấm dứt HĐ thuê, giảm quỹ 5%, ghi vết kiểm toán."""
        area = flt(self.dien_tich_thu_hoi)
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        remaining = flt(parcel.dien_tich_con_lai if parcel.dien_tich_con_lai is not None else parcel.dien_tich)
        new_remaining = max(0.0, remaining - area)

        # Hợp đồng đang thuê kết thúc theo lý do thu hồi
        if self.hop_dong and frappe.db.exists("PAAMS Land Lease", self.hop_dong):
            values = {"ly_do_ket_thuc": "Thu_Hoi"}
            if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
                values["workflow_state"] = "Thanh lý"
            frappe.db.set_value("PAAMS Land Lease", self.hop_dong, values)

        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.flags.allow_physical_status_change = True
        parcel.dien_tich_con_lai = new_remaining
        if new_remaining <= 0:
            parcel.legal_status = "Converted_Public_Facility"
        parcel.physical_status = "Vacant_Clean"
        parcel.save(ignore_permissions=True)

        from paams.review.hooks import _auto_close_tasks

        if self.hop_dong:
            _auto_close_tasks("PAAMS Land Lease", self.hop_dong, "Hợp đồng bị thu hồi đất (QT6).")
        _auto_close_tasks("PAAMS Land Recovery", self.name, "Quyết định thu hồi đã ban hành.")

        self._audit("LAND_RECOVERY_SUBMITTED", f"Thu hồi {area} m² thửa {self.thua_dat}; còn lại {new_remaining} m².")

    def on_cancel(self):
        area = flt(self.dien_tich_thu_hoi)
        parcel = frappe.get_doc("PAAMS Land Parcel", self.thua_dat)
        parcel.dien_tich_con_lai = min(flt(parcel.dien_tich), flt(parcel.dien_tich_con_lai) + area)
        if parcel.legal_status == "Converted_Public_Facility":
            parcel.legal_status = "Active_5Percent_Fund"
        if self.hop_dong and frappe.db.exists("PAAMS Land Lease", self.hop_dong):
            values = {"ly_do_ket_thuc": None}
            if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
                values["workflow_state"] = "Hiệu lực"
            frappe.db.set_value("PAAMS Land Lease", self.hop_dong, values)
            parcel.physical_status = "Leased"
        parcel.flags.allow_physical_status_change = True
        parcel.save(ignore_permissions=True)
        self._audit("LAND_RECOVERY_CANCELLED", f"Hủy QĐ thu hồi {self.name}; hoàn {area} m² cho thửa {self.thua_dat}.")

    def _audit(self, action: str, details: str):
        if not frappe.db.exists("DocType", "PAAMS Audit Log"):
            return
        frappe.get_doc(
            {
                "doctype": "PAAMS Audit Log",
                "actor": frappe.session.user,
                "action": action,
                "target_doctype": "PAAMS Land Recovery",
                "target_name": self.name,
                "details": details,
            }
        ).insert(ignore_permissions=True)
