"""Regression tests for the P0 legal fixes (auction, lease, recovery, violation)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.compliance import run_precheck


def _loc(name="Thon 1", parent="UBND Xa A"):
    if not frappe.db.exists("Location", parent):
        frappe.get_doc({"doctype": "Location", "location_name": parent, "is_group": 1}).insert(
            ignore_permissions=True
        )
    if not frappe.db.exists("Location", name):
        frappe.get_doc(
            {"doctype": "Location", "location_name": name, "is_group": 0, "parent_location": parent}
        ).insert(ignore_permissions=True)
    return name


def _parcel(to_bd, so_thua, dien_tich=1000, unit_type="Xa"):
    loc = _loc("Phuong 1" if unit_type != "Xa" else "Thon 1")
    existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})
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
            "legal_status": "Active_5Percent_Fund",
            "physical_status": "Vacant_Clean",
        }
    ).insert(ignore_permissions=True)


def _lessee(cccd, name):
    existing = frappe.db.exists("PAAMS Lessee", {"cccd": cccd})
    if existing:
        return frappe.get_doc("PAAMS Lessee", existing)
    return frappe.get_doc(
        {"doctype": "PAAMS Lessee", "ho_ten": name, "cccd": cccd, "is_local_individual": 1}
    ).insert(ignore_permissions=True)


def _auction(parcel, bidders, result="Thanh_Cong", winner=None, **extra):
    doc = {
        "doctype": "PAAMS Land Auction",
        "thua_dat": parcel.name,
        "gia_khoi_diem": 10000000,
        "thoi_han_thue_nam": 5,
        "chi_phi_dau_gia": 500000,
        "ty_le_dat_truoc": "10",  # string on purpose: UI may send strings
        "ket_qua_phien": result,
        "nguoi_trung_dau_gia": winner,
        "gia_trung": 12000000 if winner else 0,
        "bidders": bidders,
    }
    doc.update(extra)
    return frappe.get_doc(doc)


def _bid(lessee, price, du_phien=1):
    return {
        "lessee": lessee.name,
        "da_nop_dat_truoc": 1,
        "du_dieu_kien": 1,
        "du_phien": du_phien,
        "gia_tra_cao_nhat": price,
    }


class TestP0LegalFixes(FrappeTestCase):
    def setUp(self):
        self.l1 = _lessee("048090009901", "Nguyen Test Mot")
        self.l2 = _lessee("048090009902", "Nguyen Test Hai")

    # P0-01
    def test_auction_needs_two_valid_bidders(self):
        parcel = _parcel("70", "1")
        one_pays = _auction(
            parcel, [_bid(self.l1, 12000000), _bid(self.l2, 0, du_phien=0)], winner=self.l1.name
        )
        with self.assertRaises(frappe.ValidationError):
            one_pays.insert(ignore_permissions=True)

    def test_auction_accepts_two_valid_bidders_with_string_percent(self):
        parcel = _parcel("70", "2")
        ok = _auction(
            parcel, [_bid(self.l1, 12000000), _bid(self.l2, 11000000)], winner=self.l1.name
        ).insert(ignore_permissions=True)
        self.assertEqual(ok.so_nguoi_hop_le, 2)

    # P0-02
    def test_window_12m_only_counts_zero_or_one_registrant(self):
        parcel = _parcel("70", "3")
        for _ in range(2):
            a = _auction(
                parcel,
                [_bid(self.l1, 11000000), _bid(self.l2, 12000000)],
                result="Khong_Thanh",
                ly_do_khong_thanh="Rut_Gia_Hoac_Ly_Do_Khac",
            ).insert(ignore_permissions=True)
            a.submit()
        third = _auction(
            parcel,
            [_bid(self.l1, 11000000), _bid(self.l2, 12000000)],
            result="Khong_Thanh",
            ly_do_khong_thanh="Rut_Gia_Hoac_Ly_Do_Khac",
        ).insert(ignore_permissions=True)
        self.assertEqual(third.open_12m_window, 0)

    # P0-03
    def test_lease_requires_winning_auction(self):
        parcel = _parcel("70", "4")
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue_lessee": self.l1.name,
                "ngay_bat_dau": "2026-07-01",
                "ngay_het_han": "2036-07-01",
                "gia_thue_nam": 15000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            lease.insert(ignore_permissions=True)

    def test_ten_year_lease_has_exactly_ten_periods(self):
        parcel = _parcel("70", "5")
        auc = _auction(
            parcel, [_bid(self.l1, 12000000), _bid(self.l2, 11000000)], winner=self.l1.name, tien_dat_coc=1000000
        ).insert(ignore_permissions=True)
        auc.submit()
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "tu_dau_gia": auc.name,
                "ben_thue_lessee": self.l1.name,
                "ngay_bat_dau": "2026-07-01",
                "ngay_het_han": "2036-07-01",
                "gia_thue_nam": 15000000,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(len(lease.rent_schedule), 10)
        self.assertEqual(sum(r.so_tien_phai_nop for r in lease.rent_schedule), 150000000)
        self.assertEqual(lease.rent_schedule[0].tien_dat_coc_doi_tru, 1000000)

    # P0-05
    def test_organization_fine_is_doubled_and_escalated(self):
        parcel = _parcel("70", "6", unit_type="Phuong")
        v = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": parcel.name,
                "nhom_vi_pham": "Sai_Muc_Dich_D8_10",
                "loai_chu_the": "To_Chuc",
                "dien_tich_vi_pham_m2": 100,
                "muc_phat_co_ban": "150000000",
                "is_force_majeure": "0",
                "da_chuyen_thu_hoi_d81": "0",
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(v.he_so_chu_the, 2)
        self.assertEqual(v.muc_phat_de_xuat, 600000000)
        self.assertEqual(v.tham_quyen, "Escalate_To_Provincial_Chairman")
        self.assertTrue(run_precheck("PAAMS Land Violation", v.name)["all_passed"])

    def test_unlawful_gain_after_deduction(self):
        parcel = _parcel("70", "7")
        v = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": parcel.name,
                "nhom_vi_pham": "Cho_Thue_Lai_D18",
                "loai_chu_the": "Ca_Nhan",
                "dien_tich_vi_pham_m2": 10,
                "so_loi_bat_hop_phap": 50000000,
                "khau_tru_da_nop_nsnn": 15000000,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(v.so_loi_phai_nop, 35000000)

    # P0-04
    def test_recovery_submit_reduces_fund_and_terminates_lease(self):
        parcel = _parcel("70", "8")
        frappe.flags.skip_auction_link = True
        try:
            lease = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Lease",
                    "thua_dat": parcel.name,
                    "ben_thue_lessee": self.l1.name,
                    "ngay_bat_dau": "2026-01-01",
                    "ngay_het_han": "2030-01-01",
                    "gia_thue_nam": 5000000,
                }
            ).insert(ignore_permissions=True)
            lease.submit()
        finally:
            frappe.flags.skip_auction_link = False

        rec = frappe.get_doc(
            {
                "doctype": "PAAMS Land Recovery",
                "thua_dat": parcel.name,
                "hop_dong": lease.name,
                "ngay_thong_bao": "2026-01-01",
                "ngay_du_kien_thu_hoi": "2026-04-01",
                "calc_mode": "Has_Vouchers",
                "p1_san_lap": "20000000",
                "p2_cai_tao": "0",
                "t1_days": "0",
                "t2_remaining_days": "0",
                "ngay_dau_tu": "2026-01-01",
            }
        ).insert(ignore_permissions=True)
        before_cost = rec.chi_phi_dau_tu_con_lai
        rec.ngay_du_kien_thu_hoi = "2026-09-01"
        rec.save(ignore_permissions=True)
        self.assertLess(rec.chi_phi_dau_tu_con_lai, before_cost)  # T2/P recalculated

        rec.submit()
        parcel.reload()
        self.assertEqual(parcel.dien_tich_con_lai, 0)
        self.assertEqual(parcel.legal_status, "Converted_Public_Facility")
        self.assertEqual(frappe.db.get_value("PAAMS Land Lease", lease.name, "ly_do_ket_thuc"), "Thu_Hoi")
