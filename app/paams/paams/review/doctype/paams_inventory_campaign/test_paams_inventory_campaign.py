import frappe
from frappe.tests.utils import FrappeTestCase
from paams.review.tasks import open_periodic_campaign, scan_lease_expiry


class TestPAAMSReviewEngine(FrappeTestCase):
    def setUp(self):
        frappe.flags.skip_auction_link = True

    def tearDown(self):
        frappe.flags.skip_auction_link = False

    def test_scan_lease_expiry_levels_and_dedup(self):
        if not frappe.db.exists("Location", "Thon 1"):
            if not frappe.db.exists("Location", "UBND Xa A"):
                frappe.get_doc({"doctype": "Location", "location_name": "UBND Xa A", "is_group": 1}).insert(
                    ignore_permissions=True
                )
            frappe.get_doc(
                {"doctype": "Location", "location_name": "Thon 1", "is_group": 0, "parent_location": "UBND Xa A"}
            ).insert(ignore_permissions=True)

        parcel = frappe.get_doc(
            {
                "doctype": "PAAMS Land Parcel",
                "to_ban_do": "77",
                "so_thua": "701",
                "dia_ban": "Thon 1",
                "dien_tich": 1000,
                "loai_dat": "Đất trồng lúa",
            }
        ).insert(ignore_permissions=True)

        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel.name,
                "ben_thue": "Le Van Test",
                "is_local_individual": 1,
                "ngay_bat_dau": "2024-01-01",
                "ngay_het_han": "2026-12-31",
                "gia_thue_nam": 4000000,
            }
        ).insert(ignore_permissions=True)
        lease.submit()

        # 80 days before expiry -> Thong_Bao
        t1 = scan_lease_expiry(today="2026-10-12")
        t2 = scan_lease_expiry(today="2026-10-12")
        self.assertEqual(t1, t2)

        # 50 days before expiry -> Canh_Bao (new task)
        t3 = scan_lease_expiry(today="2026-11-11")
        self.assertNotEqual(t1, t3)

        # 10 days after expiry -> Qua_Han + escalated_to_leader=1
        t4 = scan_lease_expiry(today="2027-01-10")
        overdue_task = frappe.get_doc("PAAMS Review Task", t4[-1])
        self.assertEqual(overdue_task.level, "Qua_Han")
        self.assertEqual(overdue_task.escalated_to_leader, 1)

    def test_open_periodic_campaign_idempotent(self):
        # Not trigger day -> empty
        self.assertEqual(open_periodic_campaign(today="2026-03-14"), [])

        # Quarter-end trigger day (15/03/2026 -> 2026-Q1)
        created = open_periodic_campaign(today="2026-03-15")
        # Running again on the same day should not duplicate
        created_again = open_periodic_campaign(today="2026-03-15")
        self.assertEqual(created_again, [])
        if created:
            camp = frappe.get_doc("PAAMS Inventory Campaign", created[0])
            self.assertEqual(camp.ky, "2026-Q1")
