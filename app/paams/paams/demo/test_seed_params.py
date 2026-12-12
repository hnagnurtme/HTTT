"""P2-10 (Legal Policy phiên bản 2027) và P3-9 (seed hai site khác nhau về quy mô)."""

import frappe
from frappe.tests.utils import FrappeTestCase

import paams.demo.seed as seed
from paams.paams_core.policy import DEFAULT_POLICIES, get_value


class TestSeedParams(FrappeTestCase):
    def test_two_sites_differ_in_scale_and_names(self):
        np_cfg = seed.load_cfg("nam-phuoc")
        dx_cfg = seed.load_cfg("duy-xuyen")
        scale = lambda c: (
            int(c.get("so_thua", seed.N_PARCELS)),
            int(c.get("so_lessees", seed.N_LESSEES)),
            int(c.get("so_tai_san_muc_tieu", seed.N_EQUIPMENT_TARGET_TOTAL_ASSETS)),
        )
        self.assertNotEqual(scale(np_cfg), scale(dx_cfg))
        # Đủ chỗ cho các chỉ số cố định mà seed dùng (parcels[39], lessees[19])
        for cfg in (np_cfg, dx_cfg):
            self.assertGreaterEqual(scale(cfg)[0], 40)
            self.assertGreaterEqual(scale(cfg)[1], 20)
        self.assertNotEqual(np_cfg["thon_loc"], dx_cfg["thon_loc"])
        self.assertNotEqual(
            [p[0] for p in seed.gen_people(np_cfg, 5)], [p[0] for p in seed.gen_people(dx_cfg, 5)]
        )
        self.assertNotEqual(np_cfg.get("so_qd_bang_gia"), dx_cfg.get("so_qd_bang_gia"))

    def test_sample_policy_version_2027_is_seeded_idempotently(self):
        code = "MAX_AUCTION_FEE_PCT"
        if not frappe.db.exists("PAAMS Legal Policy", {"policy_code": code, "effective_from": "2026-01-01"}):
            self.skipTest("Chưa có chính sách mặc định 2026 (chạy bench migrate)")
        seed._seed_sample_policy_version()
        seed._seed_sample_policy_version()
        rows = frappe.get_all(
            "PAAMS Legal Policy", filters={"policy_code": code, "effective_from": "2027-03-01"}, pluck="name"
        )
        self.assertEqual(len(rows), 1)
        # Phiên bản mẫu giữ nguyên giá trị nên không đổi hành vi, nhưng get_value đọc đúng theo ngày hiệu lực
        self.assertEqual(get_value(code, on_date="2027-03-02"), DEFAULT_POLICIES[code][0])
        self.assertEqual(get_value(code, on_date="2026-12-01"), DEFAULT_POLICIES[code][0])
