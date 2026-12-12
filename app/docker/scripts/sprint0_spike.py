"""
Sprint 0 Spike: Kiểm chứng ERPNext v15 (module Assets) + pgvector trên PostgreSQL 16.
Chạy trong container backend:
  bench --site nam-phuoc.localhost console < /opt/paams-scripts/sprint0_spike.py
Hoặc chạy trực tiếp bằng python trong env của bench.
"""

import os
import sys
import traceback
import frappe
from frappe.utils import add_days, today


def run_spike(site_name: str | None = None):
    site = site_name or os.environ.get("SITE_NAME", "nam-phuoc.localhost")
    results = []

    def record(step: str, ok: bool, detail: str = ""):
        status = "PASS" if ok else "FAIL"
        results.append((step, status, detail))
        print(f"[{status}] {step}: {detail}")

    os.chdir("/home/frappe/frappe-bench/sites")
    frappe.init(site=site, sites_path="/home/frappe/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")

    try:
        db_type = frappe.conf.get("db_type", "mariadb")
        record("0. Check DB Engine", True, f"db_type={db_type}")

        # 1. Setup Wizard (nếu site mới tạo chưa có Company)
        company_name = "UBND Xa A Spike"
        if not frappe.db.exists("Company", company_name):
            from erpnext.setup.setup_wizard.setup_wizard import setup_complete

            if not frappe.db.exists("Company", {"company_name": company_name}):
                setup_complete(frappe._dict({
                    "country": "Vietnam",
                    "currency": "VND",
                    "company_name": company_name,
                    "company_abbr": "XAS",
                    "chart_of_accounts": "Standard",
                    "domain": "Services",
                    "fy_start_date": "2026-01-01",
                    "fy_end_date": "2026-12-31",
                    "bank_account": "Kho bac Nha nuoc Xa A",
                    "language": "en",
                }))
                frappe.db.commit()
        record("1. ERPNext Setup Wizard + Company", True, company_name)

        cwip_acc = frappe.db.get_value(
            "Account",
            {"company": company_name, "account_type": "Capital Work in Progress", "is_group": 0},
            "name",
        )
        fa_acc = frappe.db.get_value(
            "Account",
            {"company": company_name, "account_type": "Fixed Asset", "is_group": 0},
            "name",
        )
        if not fa_acc:
            parent_asset = frappe.db.get_value(
                "Account",
                {"company": company_name, "root_type": "Asset", "is_group": 1},
                "name",
            )
            acc = frappe.get_doc({
                "doctype": "Account",
                "account_name": "Tai San Cong Spike",
                "parent_account": parent_asset,
                "company": company_name,
                "account_type": "Fixed Asset",
                "is_group": 0,
            }).insert(ignore_permissions=True)
            fa_acc = acc.name
            frappe.db.commit()

        # 2. Asset Category + Item (is_fixed_asset=1) + Location
        cat_name = "Nha van hoa Spike"
        if not frappe.db.exists("Asset Category", cat_name):
            cat = frappe.get_doc({
                "doctype": "Asset Category",
                "asset_category_name": cat_name,
                "enable_cwip_accounting": 0,
                "accounts": [{
                    "company_name": company_name,
                    "fixed_asset_account": fa_acc,
                }],
            }).insert(ignore_permissions=True)
            frappe.db.commit()
        record("2. Asset Category", True, cat_name)

        item_code = "PAAMS-INFRA-SPIKE"
        if not frappe.db.exists("Item", item_code):
            frappe.get_doc({
                "doctype": "Item",
                "item_code": item_code,
                "item_name": "Cong trinh ha tang mau",
                "item_group": "All Item Groups",
                "is_stock_item": 0,
                "is_fixed_asset": 1,
                "asset_category": cat_name,
            }).insert(ignore_permissions=True)
            frappe.db.commit()
        record("3. Fixed Asset Item", True, item_code)

        loc_1 = "Thon 1 Spike"
        loc_2 = "Thon 2 Spike"
        for loc in (loc_1, loc_2):
            if not frappe.db.exists("Location", loc):
                frappe.get_doc({
                    "doctype": "Location",
                    "location_name": loc,
                }).insert(ignore_permissions=True)
        frappe.db.commit()
        record("4. Location", True, f"{loc_1}, {loc_2}")

        # 3. Asset (is_existing_asset=1, calculate_depreciation=0) + submit
        asset = frappe.get_doc({
            "doctype": "Asset",
            "asset_name": "Nha van hoa Thon 1 Spike",
            "item_code": item_code,
            "company": company_name,
            "location": loc_1,
            "is_existing_asset": 1,
            "available_for_use_date": today(),
            "purchase_date": today(),
            "gross_purchase_amount": 1,
            "calculate_depreciation": 0,
            "maintenance_required": 1,
        }).insert(ignore_permissions=True)
        asset.submit()
        frappe.db.commit()
        record("5. Asset Insert + Submit", True, asset.name)

        # 4. Asset Movement
        mv = frappe.get_doc({
            "doctype": "Asset Movement",
            "company": company_name,
            "purpose": "Transfer",
            "transaction_date": today(),
            "assets": [{
                "asset": asset.name,
                "source_location": loc_1,
                "target_location": loc_2,
            }],
        }).insert(ignore_permissions=True)
        mv.submit()
        frappe.db.commit()
        record("6. Asset Movement Submit", True, mv.name)

        # 5. Test User + Asset Maintenance Team + Asset Maintenance + Asset Maintenance Log
        test_user = "canbo@xa-a.local"
        if not frappe.db.exists("User", test_user):
            frappe.get_doc({
                "doctype": "User",
                "email": test_user,
                "first_name": "Can bo CSVC",
                "enabled": 1,
                "send_welcome_email": 0,
                "roles": [{"role": "System Manager"}],
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        team_name = "To Bao Tri Xa A"
        if not frappe.db.exists("Asset Maintenance Team", team_name):
            frappe.get_doc({
                "doctype": "Asset Maintenance Team",
                "maintenance_team_name": team_name,
                "company": company_name,
                "maintenance_manager": test_user,
                "maintenance_team_members": [{
                    "team_member": test_user,
                    "maintenance_role": "Maintenance Manager",
                }],
            }).insert(ignore_permissions=True)
            frappe.db.commit()

        maint = frappe.get_doc({
            "doctype": "Asset Maintenance",
            "asset_name": asset.name,
            "company": company_name,
            "maintenance_team": team_name,
            "asset_maintenance_tasks": [{
                "maintenance_task": "Kiem tra mai va he thong dien",
                "maintenance_type": "Preventive Maintenance",
                "maintenance_status": "Planned",
                "start_date": today(),
                "end_date": add_days(today(), 365),
                "periodicity": "Quarterly",
                "assign_to": test_user,
            }],
        }).insert(ignore_permissions=True)
        frappe.db.commit()
        record("7. Asset Maintenance", True, maint.name)

        logs = frappe.get_all(
            "Asset Maintenance Log",
            filters={"asset_maintenance": maint.name},
            fields=["name", "maintenance_status", "due_date"],
        )
        record("8. Auto-generated Maintenance Log", len(logs) > 0, str(logs))

        if logs:
            log_doc = frappe.get_doc("Asset Maintenance Log", logs[0]["name"])
            log_doc.maintenance_status = "Completed"
            log_doc.completion_date = today()
            log_doc.actions_performed = "Spike test completed"
            log_doc.save(ignore_permissions=True)
            log_doc.submit()
            frappe.db.commit()
            record("9. Maintenance Log Complete + Submit", True, log_doc.name)

        # 6. pgvector HNSW test (nếu DB là postgres)
        if db_type == "postgres":
            frappe.db.sql("CREATE EXTENSION IF NOT EXISTS vector;")
            frappe.db.sql("""
                CREATE TABLE IF NOT EXISTS paams_spike_vec (
                    id bigserial PRIMARY KEY,
                    location text NOT NULL,
                    embedding vector(4) NOT NULL
                );
            """)
            frappe.db.sql("""
                CREATE INDEX IF NOT EXISTS paams_spike_vec_hnsw
                ON paams_spike_vec USING hnsw (embedding vector_cosine_ops);
            """)
            frappe.db.sql(
                "INSERT INTO paams_spike_vec (location, embedding) VALUES (%s, %s::vector);",
                ("Thon-1", "[0.1, 0.2, 0.3, 0.4]"),
            )
            rows = frappe.db.sql(
                "SELECT id, location, (embedding <=> %s::vector) AS dist FROM paams_spike_vec ORDER BY dist LIMIT 1;",
                ("[0.1, 0.2, 0.3, 0.4]",),
            )
            frappe.db.commit()
            record("10. pgvector HNSW Query", len(rows) > 0, str(rows))

    except Exception as exc:
        traceback.print_exc()
        record("ERROR", False, repr(exc))
    finally:
        frappe.destroy()

    print("\n=== SPRINT 0 SPIKE SUMMARY ===")
    has_fail = False
    for step, status, detail in results:
        print(f" - {status:4s} | {step}: {detail}")
        if status == "FAIL":
            has_fail = True
    if has_fail:
        sys.exit(1)


if __name__ == "__main__":
    run_spike()
