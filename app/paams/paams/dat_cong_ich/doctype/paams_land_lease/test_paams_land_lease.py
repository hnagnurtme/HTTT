import frappe
from frappe.tests.utils import FrappeTestCase


def _ensure_test_location():
    if not frappe.db.exists("Location", "Thon 1"):
        if not frappe.db.exists("Location", "UBND Xa A"):
            frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(
                ignore_permissions=True
            )
        frappe.get_doc(
            {"doctype": "Location", "location_name": "Thon 1", "is_group": 0, "parent_location": "UBND Xa A"}
        ).insert(ignore_permissions=True)
    return "Thon 1"


class TestPAAMSLandLease(FrappeTestCase):
    def setUp(self):
        frappe.flags.skip_auction_link = True

    def tearDown(self):
        frappe.flags.skip_auction_link = False

    def _make_parcel(self, to_ban_do="99", so_thua="101"):
        loc = _ensure_test_location()
        existing = frappe.db.exists(
            "PAAMS Land Parcel", {"to_ban_do": to_ban_do, "so_thua": so_thua, "dia_ban": loc}
        )
        if existing:
            return frappe.get_doc("PAAMS Land Parcel", existing)
        return frappe.get_doc(
            {
                "doctype": "PAAMS Land Parcel",
                "to_ban_do": to_ban_do,
                "so_thua": so_thua,
                "dia_ban": loc,
                "dien_tich": 1500,
                "loai_dat": "Đất trồng lúa",
            }
        ).insert(ignore_permissions=True)

    def test_parcel_locks_red_book_and_direct_status_change(self):
        parcel = self._make_parcel("98", "201")
        self.assertEqual(parcel.allow_red_book, 0)
        self.assertEqual(parcel.is_rice_land, 1)

        parcel.physical_status = "Leased"
        with self.assertRaises(frappe.ValidationError):
            parcel.save(ignore_permissions=True)

    def test_status_change_updates_parcel(self):
        parcel = self._make_parcel("98", "202")
        sc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Status Change",
                "thua_dat": parcel.name,
                "ngay_bien_dong": "2026-06-01",
                "hien_trang_moi": "Encroached_Post2014",
                "ly_do": "Kiểm tra thực địa phát hiện lấn chiếm ranh giới",
            }
        ).insert(ignore_permissions=True)
        sc.submit()
        parcel.reload()
        self.assertEqual(parcel.physical_status, "Encroached_Post2014")

    def test_lease_term_limit_and_overlap_prevention(self):
        parcel = self._make_parcel("98", "203")

        # > 10 years must fail
        too_long = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van A",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-01-01",
                "ngay_het_han": "2037-01-02",
                "gia_thue_nam": 5000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            too_long.insert(ignore_permissions=True)

        # Valid <= 10 years lease
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van A",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-01-01",
                "ngay_het_han": "2031-01-01",
                "gia_thue_nam": 5000000,
                "rent_schedule": [
                    {
                        "ky_thu": "2026",
                        "han_nop": "2026-03-31",
                        "so_tien_phai_nop": 5000000,
                        "trang_thai": "Da_Nop",
                        "so_bien_lai_nsnn": "BL-2026-001",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        lease.submit()

        parcel.reload()
        self.assertEqual(parcel.physical_status, "Leased")

        # Overlapping active lease must fail
        lease2 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Tran Thi B",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-06-01",
                "ngay_het_han": "2030-06-01",
                "gia_thue_nam": 6000000,
            }
        )
        with self.assertRaises(frappe.ValidationError):
            lease2.insert(ignore_permissions=True)


class TestLeaseSubmitSeparationOfDuty(FrappeTestCase):
    """Cán bộ địa chính không được tự duyệt (Submit) hợp đồng; Lãnh đạo thì được."""

    OFFICER = "sod-officer@test.local"
    LEADER = "sod-leader@test.local"

    def setUp(self):
        frappe.flags.skip_auction_link = True
        for email, role in ((self.OFFICER, "PAAMS Land Officer"), (self.LEADER, "PAAMS Leader")):
            if not frappe.db.exists("User", email):
                frappe.get_doc(
                    {
                        "doctype": "User",
                        "email": email,
                        "first_name": email.split("@")[0],
                        "enabled": 1,
                        "send_welcome_email": 0,
                        "roles": [{"role": role}],
                    }
                ).insert(ignore_permissions=True)

    def tearDown(self):
        frappe.flags.skip_auction_link = False
        frappe.set_user("Administrator")

    def _draft_lease(self, so_thua):
        loc = _ensure_test_location()
        parcel = frappe.get_doc(
            {
                "doctype": "PAAMS Land Parcel",
                "to_ban_do": "97",
                "so_thua": so_thua,
                "dia_ban": loc,
                "dien_tich": 1000,
                "loai_dat": "Đất trồng lúa",
            }
        ).insert(ignore_permissions=True)
        return frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Nguyen Van B",
                "is_local_individual": 1,
                "ngay_bat_dau": "2026-01-01",
                "ngay_het_han": "2031-01-01",
                "gia_thue_nam": 5000000,
                "rent_schedule": [
                    {
                        "ky_thu": "2026",
                        "han_nop": "2026-03-31",
                        "so_tien_phai_nop": 5000000,
                        "trang_thai": "Da_Nop",
                        "so_bien_lai_nsnn": "BL-SOD-001",
                    }
                ],
            }
        ).insert(ignore_permissions=True)

    def test_land_officer_cannot_submit_lease(self):
        lease = self._draft_lease("301")
        frappe.set_user(self.OFFICER)
        with self.assertRaisesRegex(frappe.PermissionError, "Chỉ Lãnh đạo UBND"):
            lease.submit()

    def test_leader_can_submit_lease(self):
        lease = self._draft_lease("302")
        frappe.set_user(self.LEADER)
        lease.submit()
        self.assertEqual(lease.docstatus, 1)
