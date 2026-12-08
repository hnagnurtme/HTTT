import frappe
from frappe.utils import add_days, nowdate
from paams.ai.digest import generate_digest_for_user
from paams.review.tasks import open_periodic_campaign, scan_lease_expiry


def run():
    """Idempotent demo seeder for xa-a.localhost (Phase 1 showcase)."""
    frappe.set_user("Administrator")

    # 1. Ensure Locations
    for name, is_group, parent in [
        ("UBND Xa A", 1, None),
        ("Thon 1", 0, "UBND Xa A"),
        ("Thon 2", 0, "UBND Xa A"),
    ]:
        if not frappe.db.exists("Location", name):
            frappe.get_doc(
                {"doctype": "Location", "location_name": name, "is_group": is_group, "parent_location": parent}
            ).insert(ignore_permissions=True)

    # 2. Seed Land Parcels (6 thửa mẫu rải 2 thôn)
    parcels = []
    sample_parcels = [
        ("01", "101", "Thon 1", 2500, "Đất trồng lúa"),
        ("01", "102", "Thon 1", 1800, "Đất nông nghiệp khác"),
        ("01", "103", "Thon 1", 3200, "Đất nuôi trồng thủy sản"),
        ("02", "201", "Thon 2", 1500, "Đất trồng lúa"),
        ("02", "202", "Thon 2", 2100, "Đất nông nghiệp khác"),
        ("02", "203", "Thon 2", 950, "Đất trồng lúa"),
    ]
    for to_bd, so_thua, loc, area, loai in sample_parcels:
        existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})
        if existing:
            parcels.append(existing)
        else:
            p = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Parcel",
                    "to_ban_do": to_bd,
                    "so_thua": so_thua,
                    "dia_ban": loc,
                    "dien_tich": area,
                    "loai_dat": loai,
                }
            ).insert(ignore_permissions=True)
            parcels.append(p.name)

    # 3. Seed 4 Land Leases spread across 90/60/30/overdue bands
    today = nowdate()
    lease_specs = [
        (parcels[0], "Nguyễn Văn Hùng", -12, 6500000),   # Quá hạn
        (parcels[1], "Trần Thị Lan", 20, 4800000),        # Khẩn cấp <= 30
        (parcels[2], "Lê Minh Tuấn", 50, 8200000),        # Cảnh báo <= 60
        (parcels[3], "Phạm Thị Hoa", 82, 3900000),        # Thông báo <= 90
    ]
    for parcel_name, lessee, offset_days, price in lease_specs:
        if frappe.db.exists("PAAMS Land Lease", {"thua_dat": parcel_name, "docstatus": 1}):
            continue
        end_date = add_days(today, offset_days)
        start_date = add_days(end_date, -365 * 3)
        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": parcel_name,
                "ben_thue": lessee,
                "is_local_individual": 1,
                "ngay_bat_dau": start_date,
                "ngay_het_han": end_date,
                "gia_thue_nam": price,
                "rent_schedule": [
                    {
                        "ky_thu": "2026",
                        "han_nop": add_days(today, 30),
                        "so_tien_phai_nop": price,
                        "trang_thai": "Chua_Nop",
                    }
                ],
            }
        ).insert(ignore_permissions=True)
        lease.submit()
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            frappe.db.set_value("PAAMS Land Lease", lease.name, "workflow_state", "Hiệu lực")

    # 4. Run automated review scan + AI Digest (template fallback)
    scan_lease_expiry(today=today)
    open_periodic_campaign(today="2026-12-15")
    if frappe.db.exists("User", "diachinh@xa-a.local"):
        generate_digest_for_user("diachinh@xa-a.local", today=today)

    # 5. Seed one PAAMS Document & Audit Log
    if not frappe.db.exists("PAAMS Document", {"so_hieu": "QĐ-2026/UBND-01"}):
        frappe.get_doc(
            {
                "doctype": "PAAMS Document",
                "loai_tai_lieu": "Quyet_Dinh",
                "so_hieu": "QĐ-2026/UBND-01",
                "ngay_ban_hanh": today,
                "dia_ban": "Thon 1",
                "lien_ket": [{"loai_ho_so": "PAAMS Land Parcel", "ho_so": parcels[0]}],
            }
        ).insert(ignore_permissions=True)

    if not frappe.db.exists("PAAMS Audit Log", {"action": "DEMO_SEED_COMPLETED"}):
        frappe.get_doc(
            {
                "doctype": "PAAMS Audit Log",
                "actor": "Administrator",
                "action": "DEMO_SEED_COMPLETED",
                "details": f"Seeded {len(parcels)} parcels, 4 leases, review tasks and AI digest.",
            }
        ).insert(ignore_permissions=True)

    frappe.db.commit()
    print(f"[DEMO SEED] Done! Parcels: {len(parcels)}")
