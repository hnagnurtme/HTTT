"""
Seed demo Locations and demo Users for PAAMS on xa-a.localhost.
Roles, baseline Permissions, and Custom Fields are managed by the `paams` app.

Run inside backend container:
  /home/frappe/frappe-bench/env/bin/python /opt/paams-scripts/seed_roles.py
"""

import os
import frappe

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
        # Ensure paams roles & permissions exist if called standalone
        if "paams" in frappe.get_installed_apps():
            from paams.paams_core.setup.install import ensure_roles_and_permissions

            ensure_roles_and_permissions()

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
        print("\n[DONE] Seeded demo locations and demo users.")
    finally:
        frappe.destroy()


if __name__ == "__main__":
    run_seed()
