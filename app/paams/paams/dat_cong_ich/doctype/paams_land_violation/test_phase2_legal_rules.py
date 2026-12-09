import frappe
from frappe.tests.utils import FrappeTestCase
from paams.ai.compliance import run_precheck
from paams.paams_core.policy import get_value
from paams.review.tasks import scan_cpi_milestone, scan_idle_land


def _make_parcel(to_bd: str, so_thua: str, unit_type: str = "Xa", is_rice: int = 1):
    if not frappe.db.exists("Location", "Thon 1"):
        if not frappe.db.exists("Location", "UBND Xa A"):
            frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(
                ignore_permissions=True
            )
        frappe.get_doc(
            {"doctype": "Location", "location_name": "Thon 1", "is_group": 0, "parent_location": "UBND Xa A"}
        ).insert(ignore_permissions=True)

    existing = frappe.db.exists(
        "PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": "Thon 1"}
    )
    if existing:
        doc = frappe.get_doc("PAAMS Land Parcel", existing)
        doc.unit_type = unit_type
        doc.is_rice_land = is_rice
        doc.save(ignore_permissions=True)
        return doc

    return frappe.get_doc(
        {
            "doctype": "PAAMS Land Parcel",
            "to_ban_do": to_bd,
            "so_thua": so_thua,
            "dia_ban": "Thon 1",
            "unit_type": unit_type,
            "dien_tich": 2000,
            "loai_dat": "Đất trồng lúa" if is_rice else "Đất nông nghiệp khác",
            "is_rice_land": is_rice,
        }
    ).insert(ignore_permissions=True)


class TestPhase2LegalRules(FrappeTestCase):
    def test_legal_policy_versioning(self):
        self.assertEqual(get_value("MAX_LEASE_YEARS", on_date="2026-06-01"), 10.0)
        self.assertEqual(get_value("COMMUNE_FINE_CAP_IND", on_date="2026-06-01"), 250000000.0)

        # Future policy effective 2027-07-01
        pol = frappe.get_doc(
            {
                "doctype": "PAAMS Legal Policy",
                "policy_code": "MAX_LEASE_YEARS",
                "value": "12",
                "data_type": "Float",
                "legal_ref": "Test Luật 2026",
                "effective_from": "2027-07-01",
                "is_active": 1,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(get_value("MAX_LEASE_YEARS", on_date="2026-12-31"), 10.0)
        self.assertEqual(get_value("MAX_LEASE_YEARS", on_date="2027-07-02"), 12.0)
        pol.delete(ignore_permissions=True)

    def test_auction_rules_fee_bidders_and_bo_coc(self):
        parcel = _make_parcel("88", "801")
        lessee1 = frappe.get_doc(
            {
                "doctype": "PAAMS Lessee",
                "ho_ten": "Nguyen Van Mot",
                "cccd": "048090008801",
                "is_local_individual": 1,
            }
        ).insert(ignore_permissions=True)
        lessee2 = frappe.get_doc(
            {
                "doctype": "PAAMS Lessee",
                "ho_ten": "Tran Van Hai",
                "cccd": "048090008802",
                "is_local_individual": 1,
            }
        ).insert(ignore_permissions=True)

        # Fee > 10% must fail
        bad_fee = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": parcel.name,
                "gia_khoi_diem": 10000000,
                "thoi_han_thue_nam": 5,
                "chi_phi_dau_gia": 1500000,
                "ty_le_dat_truoc": 10,
                "so_nguoi_hop_le": 2,
                "ket_qua_phien": "Thanh_Cong",
            }
        )
        with self.assertRaises(frappe.ValidationError):
            bad_fee.insert(ignore_permissions=True)

        # < 2 bidders cannot be Thanh_Cong (BR-L07)
        one_bidder = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": parcel.name,
                "gia_khoi_diem": 10000000,
                "thoi_han_thue_nam": 5,
                "chi_phi_dau_gia": 500000,
                "ty_le_dat_truoc": 10,
                "so_nguoi_hop_le": 1,
                "ket_qua_phien": "Thanh_Cong",
            }
        )
        with self.assertRaises(frappe.ValidationError):
            one_bidder.insert(ignore_permissions=True)

        # Bo_Coc bans winner (BR-L08) + compliance pre-check passes
        bo_coc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": parcel.name,
                "gia_khoi_diem": 10000000,
                "thoi_han_thue_nam": 5,
                "chi_phi_dau_gia": 500000,
                "ty_le_dat_truoc": 10,
                "ket_qua_phien": "Bo_Coc",
                "nguoi_trung_dau_gia": lessee1.name,
                "bidders": [
                    {"lessee": lessee1.name, "da_nop_dat_truoc": 1, "du_dieu_kien": 1, "du_phien": 1, "gia_tra_cao_nhat": 11000000},
                    {"lessee": lessee2.name, "da_nop_dat_truoc": 1, "du_dieu_kien": 1, "du_phien": 1, "gia_tra_cao_nhat": 10000000},
                ],
            }
        ).insert(ignore_permissions=True)
        precheck = run_precheck("PAAMS Land Auction", bo_coc.name)
        self.assertTrue(precheck["all_passed"])
        bo_coc.submit()
        lessee1.reload()
        self.assertEqual(lessee1.is_auction_banned, 1)

    def test_recovery_nd88_calculation(self):
        parcel = _make_parcel("88", "802")

        # Notice < 60 days must fail
        short_notice = frappe.get_doc(
            {
                "doctype": "PAAMS Land Recovery",
                "thua_dat": parcel.name,
                "ngay_thong_bao": "2026-06-01",
                "ngay_du_kien_thu_hoi": "2026-07-01",
                "calc_mode": "Has_Vouchers",
            }
        )
        with self.assertRaises(frappe.ValidationError):
            short_notice.insert(ignore_permissions=True)

        rec = frappe.get_doc(
            {
                "doctype": "PAAMS Land Recovery",
                "thua_dat": parcel.name,
                "ngay_thong_bao": "2026-01-01",
                "ngay_du_kien_thu_hoi": "2026-04-01",
                "land_compensation": 999999,  # must be forced to 0
                "calc_mode": "Has_Vouchers",
                "p1_san_lap": 6000000,
                "p2_cai_tao": 4000000,
                "t1_days": 1000,
                "t2_remaining_days": 400,
                "hoan_tra_tien_thue_tra_truoc": 1000000,
                "boi_thuong_cay_trong_vat_nuoi": 2000000,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(rec.land_compensation, 0.0)
        self.assertEqual(rec.chi_phi_dau_tu_con_lai, 4000000.0)
        self.assertEqual(rec.tong_chi_tra, 7000000.0)

    def test_violation_urban_x2_cap_escalation_and_safeguards(self):
        urban_parcel = _make_parcel("88", "803", unit_type="Phuong")

        # Phuong + Lan_Chiem_D13 + Vo_Chong_Chung_QSDD -> x2 = 300tr > 250tr cap -> Escalate
        v1 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": urban_parcel.name,
                "nhom_vi_pham": "Lan_Chiem_D13",
                "loai_chu_the": "Vo_Chong_Chung_QSDD",
                "muc_phat_co_ban": 150000000,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(v1.he_so_dia_ban, 2)
        self.assertEqual(v1.muc_phat_de_xuat, 300000000.0)
        self.assertEqual(v1.tham_quyen, "Escalate_To_Provincial_Chairman")
        self.assertTrue(run_precheck("PAAMS Land Violation", v1.name)["all_passed"])

        # Phuong + Cho_Thue_Lai_D18 -> MUST NOT x2 (he_so_dia_ban == 1)
        v2 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": urban_parcel.name,
                "nhom_vi_pham": "Cho_Thue_Lai_D18",
                "loai_chu_the": "Ca_Nhan",
                "muc_phat_co_ban": 50000000,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(v2.he_so_dia_ban, 1)
        self.assertEqual(v2.muc_phat_de_xuat, 50000000.0)
        self.assertEqual(v2.tham_quyen, "Chu_Tich_Cap_Xa")

        # Force majeure -> fine = 0 and blocks recovery
        v3 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Violation",
                "thua_dat": urban_parcel.name,
                "nhom_vi_pham": "Bo_Hoang_D24",
                "is_force_majeure": 1,
                "muc_phat_co_ban": 20000000,
                "da_chuyen_thu_hoi_d81": 1,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            v3.insert(ignore_permissions=True)

    def test_rice_inspection_and_p2_scanners_and_pgvector(self):
        parcel = _make_parcel("88", "804", is_rice=1)
        insp = frappe.get_doc(
            {
                "doctype": "PAAMS Land Inspection",
                "thua_dat": parcel.name,
                "ty_le_ha_mat_bang": 25,
                "do_sau_cm": 150,
            }
        ).insert(ignore_permissions=True)
        self.assertEqual(insp.phat_hien_vi_pham, "Sai_Muc_Dich")

        # Scanners run cleanly
        self.assertIsInstance(scan_cpi_milestone(today="2031-01-01"), list)
        self.assertIsInstance(scan_idle_land(today="2027-06-01"), list)

        if frappe.db.db_type == "postgres":
            exists = frappe.db.sql("SELECT to_regclass('public.paams_chunk');")[0][0]
            self.assertEqual(exists, "paams_chunk")
