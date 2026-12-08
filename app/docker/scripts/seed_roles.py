"""
Seed PAAMS Roles, Location tree, and demo users for auth & RBAC testing.
Run inside backend container:
  /home/frappe/frappe-bench/env/bin/python /opt/paams-scripts/seed_roles.py
"""

import os
import frappe

from frappe.permissions import add_permission, update_permission_property

PAAMS_ROLES = [
    "PAAMS Land Officer",
    "PAAMS Asset Officer",
    "PAAMS Leader",
    "PAAMS Admin",
    "PAAMS AI",
]

LOCATION_READ_ROLES = [
    "PAAMS Land Officer",
    "PAAMS Asset Officer",
    "PAAMS Leader",
    "PAAMS Admin",
]

DEMO_LOCATIONS = [
    ("UBND Xa A", True, None),
    ("Thon 1", False, "UBND Xa A"),
    ("Thon 2", False, "UBND Xa A"),
]

DEMO_USERS = [
    {
        "email": "diachinh@xa-a.local",
        "first_name": "Can bo Dia chinh",
        "password": "paams_user_123",
        "roles": ["PAAMS Land Officer", "Desk User"],
        "locations": ["Thon 1"],
    },
    {
        "email": "csvc@xa-a.local",
        "first_name": "Can bo CSVC",
        "password": "paams_user_123",
        "roles": ["PAAMS Asset Officer", "Desk User"],
        "locations": ["Thon 1", "Thon 2"],
    },
    {
        "email": "lanhdao@xa-a.local",
        "first_name": "Chu tich UBND Xa",
        "password": "paams_user_123",
        "roles": ["PAAMS Leader", "Desk User"],
        "locations": [],
    },
    {
        "email": "quantri@xa-a.local",
        "first_name": "Quan tri vien PAAMS",
        "password": "paams_user_123",
        "roles": ["PAAMS Admin", "System Manager"],
        "locations": [],
    },
]


def run_seed(site_name: str | None = None):
    site = site_name or os.environ.get("SITE_NAME", "xa-a.localhost")
    os.chdir("/home/frappe/frappe-bench/sites")
    frappe.init(site=site, sites_path="/home/frappe/frappe-bench/sites")
    frappe.connect()
    frappe.set_user("Administrator")

    try:
        for role_name in PAAMS_ROLES:
            if not frappe.db.exists("Role", role_name):
                frappe.get_doc({
                    "doctype": "Role",
                    "role_name": role_name,
                    "desk_access": 1 if role_name != "PAAMS AI" else 0,
                }).insert(ignore_permissions=True)
                print(f"[CREATED] Role: {role_name}")
            else:
                print(f"[EXISTS ] Role: {role_name}")

        for role_name in LOCATION_READ_ROLES:
            add_permission("Location", role_name, 0)
            update_permission_property("Location", role_name, 0, "read", 1)
            print(f"[PERM   ] Location read -> {role_name}")

        # Quyền trên các DocType ERPNext Assets dùng chung (D2)
        for dt in ("Asset", "Asset Maintenance", "Asset Maintenance Log"):
            add_permission(dt, "PAAMS Asset Officer", 0)
            for p in ("read", "write", "create", "submit"):
                update_permission_property(dt, "PAAMS Asset Officer", 0, p, 1)
            add_permission(dt, "PAAMS Leader", 0)
            for p in ("read", "write", "submit"):
                update_permission_property(dt, "PAAMS Leader", 0, p, 1)
        add_permission("Asset", "PAAMS Land Officer", 0)
        update_permission_property("Asset", "PAAMS Land Officer", 0, "read", 1)
        for master_dt in ("Company", "Item", "Asset Category", "Asset Maintenance Team"):
            add_permission(master_dt, "PAAMS Asset Officer", 0)
            update_permission_property(master_dt, "PAAMS Asset Officer", 0, "read", 1)

        # Custom Field mẫu trên Asset để minh họa React tự động đồng bộ từ DocType metadata
        if not frappe.db.exists("Custom Field", {"dt": "Asset", "fieldname": "paams_muc_xuong_cap"}):
            frappe.get_doc({
                "doctype": "Custom Field",
                "dt": "Asset",
                "fieldname": "paams_muc_xuong_cap",
                "label": "Mức xuống cấp (PAAMS)",
                "fieldtype": "Select",
                "options": "Tốt\nXuống cấp nhẹ\nXuống cấp nghiêm trọng",
                "default": "Tốt",
                "insert_after": "location",
                "in_list_view": 1,
                "allow_on_submit": 1,
            }).insert(ignore_permissions=True)
            print("[CREATED] Custom Field: Asset.paams_muc_xuong_cap")

        for loc_name, is_group, parent in DEMO_LOCATIONS:
            if not frappe.db.exists("Location", loc_name):
                frappe.get_doc({
                    "doctype": "Location",
                    "location_name": loc_name,
                    "is_group": 1 if is_group else 0,
                    "parent_location": parent,
                }).insert(ignore_permissions=True)
                print(f"[CREATED] Location: {loc_name}")
            else:
                print(f"[EXISTS ] Location: {loc_name}")

        for u in DEMO_USERS:
            if not frappe.db.exists("User", u["email"]):
                doc = frappe.get_doc({
                    "doctype": "User",
                    "email": u["email"],
                    "first_name": u["first_name"],
                    "enabled": 1,
                    "send_welcome_email": 0,
                    "new_password": u["password"],
                    "roles": [{"role": r} for r in u["roles"] if frappe.db.exists("Role", r)],
                }).insert(ignore_permissions=True)
                print(f"[CREATED] User: {doc.name} ({', '.join(u['roles'])})")
            else:
                doc = frappe.get_doc("User", u["email"])
                doc.roles = []
                for r in u["roles"]:
                    if frappe.db.exists("Role", r):
                        doc.append("roles", {"role": r})
                doc.save(ignore_permissions=True)
                print(f"[UPDATED] User: {doc.name} ({', '.join(u['roles'])})")

            for loc in u["locations"]:
                exists = frappe.db.exists(
                    "User Permission",
                    {"user": u["email"], "allow": "Location", "for_value": loc},
                )
                if not exists:
                    frappe.get_doc({
                        "doctype": "User Permission",
                        "user": u["email"],
                        "allow": "Location",
                        "for_value": loc,
                    }).insert(ignore_permissions=True)
                    print(f"  + User Permission Location={loc}")

        frappe.db.commit()
        print("\n[DONE] Seeded PAAMS roles, locations, and demo users.")
    finally:
        frappe.destroy()


if __name__ == "__main__":
    run_seed()
