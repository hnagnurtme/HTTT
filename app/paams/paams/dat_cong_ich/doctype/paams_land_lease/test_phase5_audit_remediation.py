import frappe
from frappe.tests.utils import FrappeTestCase
from paams.review.tasks import (
    scan_60_day_deadlines,
    scan_cpi_milestone,
    scan_idle_land,
    scan_overdue_rent,
)


def _ensure_loc(name="Thon 1"):
    if not frappe.db.exists("Location", name):
        if not frappe.db.exists("Location", "UBND Xa A"):
            frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(
                ignore_permissions=True
            )
        frappe.get_doc(
            {"doctype": "Location", "location_name": name, "is_group": 0, "parent_location": "UBND Xa A"}
        ).insert(ignore_permissions=True)
    return name


def _make_parcel(to_bd: str, so_thua: str, dien_tich: float = 1200, unit_type: str = "Xa"):
    loc = _ensure_loc()
    existing = frappe.db.exists(
        "PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc}
    )
    if existing:
        frappe.delete_doc("PAAMS Land Parcel", existing, force=True, ignore_permissions=True)
    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Parcel",
            "to_ban_do": to_bd,
            "so_thua": so_thua,
            "dia_ban": loc,
            "unit_type": unit_type,
            "dien_tich": dien_tich,
            "loai_dat": "Đất trồng lúa",
        }
    ).insert(ignore_permissions=True)


class TestPhase5AuditRemediation(FrappeTestCase):
    def setUp(self):
        frappe.flags.skip_auction_link = True

    def tearDown(self):
        frappe.flags.skip_auction_link = False

    def test_p0_idle_and_cpi_scanners_no_daily_duplicates(self):
        parcel = _make_parcel("55", "501")
        frappe.db.set_value("PAAMS Land Parcel", parcel.name, "vacant_since_date", "2026-01-01")

        # Day 100 and Day 101 must produce the exact same deduped task
        t_day100 = scan_idle_land(today="2026-04-11")
        t_day101 = scan_idle_land(today="2026-04-12")
        self.assertEqual(set(t_day100), set(t_day101))

        # CPI milestone across 2 consecutive days must not duplicate
        lease_parcel = _make_parcel("55", "502")
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": lease_parcel.name,
                "ben_thue": "Nguyen Van CPI",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-01-01",
                "ngay_het_han": "2034-01-01",
                "gia_thue_nam": 5000000,
            }
        ).insert(ignore_permissions=True)
        # Auto-generated rent schedule must exist
        self.assertGreaterEqual(len(lease.rent_schedule), 8)
        lease.submit()

        c1 = scan_cpi_milestone(today="2030-10-15")
        c2 = scan_cpi_milestone(today="2030-10-16")
        self.assertEqual(set(c1), set(c2))

    def test_p0_lease_blocks_non_vacant_and_banned_lessee(self):
        parcel = _make_parcel("55", "503")
        sc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Status Change",
                "thua_dat": parcel.name,
                "ngay_bien_dong": "2026-02-01",
                "hien_trang_moi": "Encroached_Post2014",
                "ly_do": "Lấn chiếm thực địa",
            }
        ).insert(ignore_permissions=True)
        sc.submit()

        # Cannot lease encroached parcel
        bad_lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van Loi",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-03-01",
                "ngay_het_han": "2029-03-01",
                "gia_thue_nam": 4000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            bad_lease.insert(ignore_permissions=True)

        # Cancel status change restores parcel to Vacant_Clean
        sc.cancel()
        parcel.reload()
        self.assertEqual(parcel.physical_status, "Vacant_Clean")

        # Banned lessee cannot lease
        banned = frappe.get_doc(
            {
                "doctype": "PAAMS Lessee",
                "ho_ten": "Tran Van Cam",
                "cccd": "048090005599",
                "is_local_individual": 1,
                "is_auction_banned": 1,
                "ban_until_date": "2028-01-01",
            }
        ).insert(ignore_permissions=True)
        bad_lessee_lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue_lessee": banned.name,
                "ben_thue": banned.ho_ten,
                "ngay_bat_dau": "2026-03-01",
                "ngay_het_han": "2029-03-01",
                "gia_thue_nam": 4000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            bad_lessee_lease.insert(ignore_permissions=True)

    def test_p0_violation_blocks_submit_above_commune_cap_and_validates_m2(self):
        urban_parcel = _make_parcel("55", "504", dien_tich=1000, unit_type="Phuong")

        # Area m2 > parcel area must fail
        bad_area = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": urban_parcel.name,
                "nhom_vi_pham": "Lan_Chiem_D13",
                "loai_chu_the": "Ca_Nhan",
                "dien_tich_vi_pham_m2": 1500,
                "muc_phat_co_ban": 50000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            bad_area.insert(ignore_permissions=True)

        # Exceeds commune cap -> submit blocked
        over_cap = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": urban_parcel.name,
                "nhom_vi_pham": "Lan_Chiem_D13",
                "loai_chu_the": "Ca_Nhan",
                "dien_tich_vi_pham_m2": 500,
                "muc_phat_co_ban": 150000000,  # x2 = 300tr > 250tr
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(over_cap.dien_tich_vi_pham_ha, 0.05)
        self.assertEqual(over_cap.tham_quyen, "Escalate_To_Provincial_Chairman")
        with self.assertRaises(frappe.ValidationError):
            over_cap.submit()

    def test_p1_asset_conversion_creates_asset_and_restores_on_cancel(self):
        parcel = _make_parcel("55", "505", dien_tich=800)
        sc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Status Change",
                "thua_dat": parcel.name,
                "ngay_bien_dong": "2026-05-01",
                "hien_trang_moi": "Vacant_Clean",
                "chuyen_sang_cong_trinh": 1,
                "dien_tich_chuyen_doi": 800,
                "ten_cong_trinh_moi": "Nhà văn hóa Thôn Test P5",
                "ly_do": "Chuyển đổi xây dựng nhà văn hóa thôn",
            }
        ).insert(ignore_permissions=True)
        sc.submit()
        parcel.reload()
        self.assertEqual(parcel.dien_tich_con_lai, 0)
        self.assertEqual(parcel.legal_status, "Converted_Public_Facility")
        if frappe.db.exists("Item", {"is_fixed_asset": 1}):
            self.assertTrue(parcel.converted_asset)
            self.assertEqual(
                frappe.db.get_value("Asset", parcel.converted_asset, "paams_source_land_parcel"),
                parcel.name,
            )

        sc.cancel()
        parcel.reload()
        self.assertEqual(parcel.dien_tich_con_lai, 800)
        self.assertEqual(parcel.legal_status, "Active_5Percent_Fund")

    def test_p2_auction_db_failed_count_and_p2_scanners(self):
        parcel = _make_parcel("55", "506", dien_tich=1000)
        # Attempt to manually tamper failed_auction_count = 2 on first failed auction
        a1 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": parcel.name,
                "gia_khoi_diem": 10000000,
                "thoi_han_thue_nam": 5,
                "chi_phi_dau_gia": 500000,
                "ty_le_dat_truoc": 10,
                "so_nguoi_hop_le": 1,
                "ket_qua_phien": "Khong_Thanh",
                "ly_do_khong_thanh": "Khong_Co_Nguoi_Hoac_1_Nguoi_DK",
                "failed_auction_count": 2,
            }
        ).insert(ignore_permissions=True)
        # Must be overridden to 1 (computed from DB), open_12m_window = 0
        self.assertEqual(a1.failed_auction_count, 1)
        self.assertEqual(a1.open_12m_window, 0)

        # New P2 scanners run cleanly
        self.assertIsInstance(scan_overdue_rent(today="2027-06-01"), list)
        self.assertIsInstance(scan_60_day_deadlines(today="2027-06-01"), list)
