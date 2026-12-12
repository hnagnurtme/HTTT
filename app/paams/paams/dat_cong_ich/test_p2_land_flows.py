"""P2-1 (cơ sở giá đấu giá), P2-2 (luồng trình tỉnh), P2-3 (kiểm tra -> xử phạt), P2-4 (cờ quá hạn hợp đồng)."""

import json

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from paams.dat_cong_ich.doctype.paams_land_inspection.paams_land_inspection import (
    create_violation_from_inspection,
)
from paams.dat_cong_ich.doctype.paams_land_violation.paams_land_violation import (
    prepare_provincial_submission,
)
from paams.paams_core.api import get_overdue_leases

LOC_A = "Thon 1"
LOC_B = "Thon P2"
RICE = "Đất trồng lúa"
OTHER = "Đất nông nghiệp khác"


def _ensure_locations():
    if not frappe.db.exists("Location", "UBND Xa A"):
        frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(
            ignore_permissions=True
        )
    for name in (LOC_A, LOC_B):
        if not frappe.db.exists("Location", name):
            frappe.get_doc(
                {"doctype": "Location", "location_name": name, "is_group": 0, "parent_location": "UBND Xa A"}
            ).insert(ignore_permissions=True)


def _parcel(so_thua: str, loai: str = RICE, loc: str = LOC_A):
    existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": "P2", "so_thua": so_thua, "dia_ban": loc})
    if existing:
        return frappe.get_doc("PAAMS Land Parcel", existing)
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Parcel",
            "to_ban_do": "P2",
            "so_thua": so_thua,
            "dia_ban": loc,
            "dien_tich": 2000,
            "loai_dat": loai,
            "is_rice_land": 1 if loai == RICE else 0,
        }
    ).insert(ignore_permissions=True)


def _price_table(loai: str, effective_from="2026-01-01", effective_to=None):
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Price Table",
            "tinh_thanh": "TP Test",
            "khu_vuc_vi_tri": "Test",
            "loai_dat": loai,
            "don_gia_m2": 60000,
            "effective_from": effective_from,
            "effective_to": effective_to,
        }
    ).insert(ignore_permissions=True)


def _k_factor(loc: str, year: int, loai: str = RICE):
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Price K Factor",
            "nam_ap_dung": year,
            "dia_ban": loc,
            "loai_dat": loai,
            "he_so_k": 1.1,
            "effective_from": f"{year}-01-01",
        }
    ).insert(ignore_permissions=True)


def _auction(parcel, bang_gia=None, he_so_k=None, ngay="2026-06-15"):
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Auction",
            "thua_dat": parcel.name,
            "ngay_to_chuc": ngay,
            "bang_gia": bang_gia,
            "he_so_k": he_so_k,
            "gia_khoi_diem": 10000000,
            "thoi_han_thue_nam": 5,
            "hinh_thuc_to_chuc": "To_Chuc_Dau_Gia",
            "ty_le_dat_truoc": 10,
            "chi_phi_dau_gia": 100000,
            "ket_qua_phien": "Khong_Thanh",
            "ly_do_khong_thanh": "Khong_Co_Nguoi_Hoac_1_Nguoi_DK",
        }
    )


class TestAuctionPriceBasis(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        _ensure_locations()

    def test_price_basis_must_match_parcel(self):
        parcel = _parcel("A1")
        bg_ok = _price_table(RICE)
        k_ok = _k_factor(LOC_A, 2026)

        # Đúng loại đất, địa bàn, năm: lưu được
        _auction(parcel, bg_ok.name, k_ok.name).insert(ignore_permissions=True)

        # Hệ số K của địa bàn khác (ca DG-2026-0002: K Bình An cho thửa Mỹ Hòa)
        k_other_loc = _k_factor(LOC_B, 2026)
        with self.assertRaises(frappe.ValidationError) as ctx:
            _auction(parcel, bg_ok.name, k_other_loc.name).insert(ignore_permissions=True)
        self.assertIn("địa bàn", str(ctx.exception))

        # Hệ số K của năm khác
        k_other_year = _k_factor(LOC_A, 2025)
        with self.assertRaises(frappe.ValidationError) as ctx:
            _auction(parcel, bg_ok.name, k_other_year.name).insert(ignore_permissions=True)
        self.assertIn("năm", str(ctx.exception))

        # Bảng giá của loại đất khác
        bg_other = _price_table(OTHER)
        with self.assertRaises(frappe.ValidationError) as ctx:
            _auction(parcel, bg_other.name, k_ok.name).insert(ignore_permissions=True)
        self.assertIn("Bảng giá", str(ctx.exception))

        # Bảng giá hết hiệu lực tại ngày tổ chức
        bg_expired = _price_table(RICE, effective_from="2024-01-01", effective_to="2025-12-31")
        with self.assertRaises(frappe.ValidationError):
            _auction(parcel, bg_expired.name, k_ok.name).insert(ignore_permissions=True)

    def test_auction_without_price_basis_is_still_allowed(self):
        parcel = _parcel("A2")
        _auction(parcel).insert(ignore_permissions=True)


def _escalating_violation(parcel, with_report=True):
    # Tổ chức: 300tr x 2 (hệ số chủ thể) = 600tr > trần 500tr -> vượt thẩm quyền cấp xã
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Violation",
            "thua_dat": parcel.name,
            "nhom_vi_pham": "Lan_Chiem_D13",
            "loai_chu_the": "To_Chuc",
            "muc_phat_co_ban": 300000000,
            "dien_tich_vi_pham_m2": 100,
            "bien_ban_vphc": "/private/files/test-bien-ban.pdf" if with_report else None,
        }
    ).insert(ignore_permissions=True)


class TestProvincialSubmission(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        _ensure_locations()

    def test_chuyen_tinh_only_through_prepare_method(self):
        parcel = _parcel("V1")
        v = _escalating_violation(parcel)
        self.assertEqual(v.tham_quyen, "Escalate_To_Provincial_Chairman")

        v.trang_thai_chap_hanh = "Chuyen_Tinh"
        with self.assertRaises(frappe.ValidationError):
            v.save(ignore_permissions=True)
        v.reload()

        res = prepare_provincial_submission(v.name, so_cong_van="CV-TEST/UBND", ghi_chu="Trình tỉnh")
        self.assertEqual(res["trang_thai_chap_hanh"], "Chuyen_Tinh")
        self.assertEqual(res["ho_so"]["muc_phat_de_xuat"], 600000000)
        self.assertIn("CẦN KIỂM", res["luu_y"])
        v.reload()
        self.assertEqual(v.trang_thai_chap_hanh, "Chuyen_Tinh")
        self.assertEqual(str(v.ngay_chuyen_ho_so_tinh), nowdate())
        self.assertEqual(v.nguoi_chuyen_ho_so_tinh, "Administrator")
        self.assertEqual(v.so_cong_van_trinh_tinh, "CV-TEST/UBND")
        self.assertEqual(v.docstatus, 0)  # cấp xã không ban hành QĐ

        # Cấp xã vẫn không submit được QĐ xử phạt vượt trần
        with self.assertRaises(frappe.ValidationError):
            v.submit()

    def test_prepare_rejects_in_commune_authority_and_missing_report(self):
        parcel = _parcel("V2")
        small = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": parcel.name,
                "nhom_vi_pham": "Lan_Chiem_D13",
                "loai_chu_the": "Ca_Nhan",
                "muc_phat_co_ban": 10000000,
                "bien_ban_vphc": "/private/files/test-bien-ban.pdf",
            }
        ).insert(ignore_permissions=True)
        with self.assertRaises(frappe.ValidationError):
            prepare_provincial_submission(small.name)

        parcel2 = _parcel("V3")
        big = _escalating_violation(parcel2, with_report=False)
        with self.assertRaises(frappe.ValidationError):
            prepare_provincial_submission(big.name)


class TestInspectionToViolation(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        _ensure_locations()

    def _inspection(self, parcel, finding):
        return frappe.get_doc(
            {
                "doctype": "PAAMS Land Inspection",
                "thua_dat": parcel.name,
                "ngay_kiem_tra": nowdate(),
                "phat_hien_vi_pham": finding,
            }
        ).insert(ignore_permissions=True)

    def test_creates_prefilled_draft_violation_once(self):
        parcel = _parcel("K1")
        insp = self._inspection(parcel, "Sai_Muc_Dich")
        res = create_violation_from_inspection(insp.name)
        self.assertTrue(res["created"])
        v = frappe.get_doc("PAAMS Land Violation", res["name"])
        self.assertEqual((v.thua_dat, v.nhom_vi_pham, v.docstatus), (parcel.name, "Sai_Muc_Dich_D8_10", 0))
        self.assertEqual(v.dia_ban, parcel.dia_ban)
        self.assertEqual(str(v.ngay_lap_bien_ban), nowdate())

        again = create_violation_from_inspection(insp.name)
        self.assertEqual((again["name"], again["created"]), (res["name"], False))

    def test_rejects_inspection_without_violation(self):
        parcel = _parcel("K2")
        insp = self._inspection(parcel, "Khong")
        with self.assertRaises(frappe.ValidationError):
            create_violation_from_inspection(insp.name)


class TestLeaseOverdueFlag(FrappeTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        frappe.flags.skip_auction_link = True
        _ensure_locations()

    def tearDown(self):
        frappe.flags.skip_auction_link = False

    def _lease(self, parcel, start, end):
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van P2",
                "is_local_individual": 1,
                "ngay_bat_dau": start,
                "ngay_het_han": end,
                "gia_thue_nam": 5000000,
            }
        )
        lease.flags.skip_auction_link = True
        lease.insert(ignore_permissions=True)
        lease.submit()
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            frappe.db.set_value("PAAMS Land Lease", lease.name, "workflow_state", "Hiệu lực")
        return lease.name

    def test_overdue_flag_is_computed_and_does_not_change_state(self):
        overdue = self._lease(_parcel("L1"), add_days(nowdate(), -400), add_days(nowdate(), -5))
        active = self._lease(_parcel("L2"), add_days(nowdate(), -100), add_days(nowdate(), 200))

        res = get_overdue_leases(json.dumps([overdue, active]))
        self.assertIn(overdue, res["overdue"])
        self.assertNotIn(active, res["overdue"])
        self.assertEqual(res["overdue"][overdue]["days_overdue"], 5)
        self.assertEqual(res["overdue"][overdue]["is_overdue"], 1)

        # Không tự đổi trạng thái hợp đồng
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            self.assertEqual(frappe.db.get_value("PAAMS Land Lease", overdue, "workflow_state"), "Hiệu lực")
        self.assertEqual(frappe.db.get_value("PAAMS Land Lease", overdue, "docstatus"), 1)

        # Không truyền names: vẫn có hợp đồng quá hạn, và hợp đồng còn hạn thì không
        all_res = get_overdue_leases()
        self.assertIn(overdue, all_res["overdue"])
        self.assertNotIn(active, all_res["overdue"])
