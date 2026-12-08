import frappe
from frappe.utils import date_diff, getdate, nowdate


@frappe.whitelist()
def get_csrf_token() -> str:
    """Return the active session CSRF token for the PAAMS React SPA."""
    return frappe.sessions.get_csrf_token()


@frappe.whitelist()
def get_dashboard_summary(location: str | None = None) -> dict:
    """Return rich executive KPI, finance, breakdown, and action-queue summary for PAAMS HomePage."""
    loc_filter = {"dia_ban": location} if location else {}
    asset_loc_filter = {"location": location} if location else {}
    today = getdate(nowdate())

    # 1. Land Parcels breakdown & by_location
    parcels = frappe.get_all(
        "PAAMS Land Parcel",
        filters=loc_filter,
        fields=["name", "dia_ban", "dien_tich", "dien_tich_con_lai", "legal_status", "physical_status"],
    )
    parcel_total = len(parcels)
    parcel_leased = 0
    parcel_vacant = 0
    parcel_encroached = 0
    parcel_converted = 0
    total_area_m2 = 0.0
    remaining_area_m2 = 0.0
    by_loc_map: dict[str, dict] = {}

    for p in parcels:
        total_area_m2 += float(p.dien_tich or 0)
        remaining_area_m2 += float(p.dien_tich_con_lai or 0)
        loc_key = p.dia_ban or "Chưa phân bổ"
        bucket = by_loc_map.setdefault(
            loc_key, {"location": loc_key, "leased": 0, "vacant": 0, "encroached": 0, "other": 0}
        )
        if p.legal_status == "Converted_Public_Facility":
            parcel_converted += 1
            bucket["other"] += 1
        elif p.physical_status == "Leased":
            parcel_leased += 1
            bucket["leased"] += 1
        elif p.physical_status == "Vacant_Clean":
            parcel_vacant += 1
            bucket["vacant"] += 1
        elif p.physical_status in ("Encroached_Pre2014", "Encroached_Post2014", "Expired_Unreturned"):
            parcel_encroached += 1
            bucket["encroached"] += 1
        else:
            bucket["other"] += 1

    # 2. Active Leases & Expiry buckets (90/60/30/Overdue)
    lease_filters = {**loc_filter, "docstatus": 1}
    if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        lease_filters["workflow_state"] = "Hiệu lực"
    leases = frappe.get_all(
        "PAAMS Land Lease",
        filters=lease_filters,
        fields=["name", "ngay_het_han"],
    )
    active_leases = len(leases)
    expiry_buckets = {"overdue": 0, "urgent_30": 0, "warning_60": 0, "notice_90": 0, "safe": 0}
    for l in leases:
        if not l.ngay_het_han:
            expiry_buckets["safe"] += 1
            continue
        days_left = date_diff(getdate(l.ngay_het_han), today)
        if days_left < 0:
            expiry_buckets["overdue"] += 1
        elif days_left <= 30:
            expiry_buckets["urgent_30"] += 1
        elif days_left <= 60:
            expiry_buckets["warning_60"] += 1
        elif days_left <= 90:
            expiry_buckets["notice_90"] += 1
        else:
            expiry_buckets["safe"] += 1

    # 3. Finance: Rent collection NSNN & Maintenance cost & Violations
    all_submitted_leases = frappe.get_all(
        "PAAMS Land Lease", filters={**loc_filter, "docstatus": 1}, pluck="name"
    )
    rent_paid = 0.0
    rent_unpaid = 0.0
    rent_overdue = 0.0
    rent_exempt = 0.0
    if all_submitted_leases:
        schedules = frappe.get_all(
            "PAAMS Rent Schedule",
            filters={"parent": ["in", all_submitted_leases]},
            fields=["trang_thai", "so_tien_phai_nop", "tien_cham_nop", "han_nop"],
        )
        for s in schedules:
            amt = float(s.so_tien_phai_nop or 0)
            if s.trang_thai == "Da_Nop":
                rent_paid += amt
            elif s.trang_thai == "Mien_Giam":
                rent_exempt += amt
            elif s.trang_thai == "Qua_Han" or (
                s.trang_thai == "Chua_Nop" and s.han_nop and getdate(s.han_nop) < today
            ):
                rent_overdue += amt + float(s.tien_cham_nop or 0)
            else:
                rent_unpaid += amt

    collectible = rent_paid + rent_unpaid + rent_overdue
    collection_rate_pct = round((rent_paid / collectible) * 100.0, 1) if collectible > 0 else 0.0

    # 4. Public Assets, Condition & Maintenance
    has_loai = frappe.db.has_column("Asset", "paams_loai")
    has_cond = frappe.db.has_column("Asset", "paams_muc_xuong_cap")
    asset_fields = ["name"]
    if has_loai:
        asset_fields.append("paams_loai")
    if has_cond:
        asset_fields.append("paams_muc_xuong_cap")
    assets = frappe.get_all("Asset", filters={**asset_loc_filter, "docstatus": ["<", 2]}, fields=asset_fields)
    asset_total = len(assets)
    infra_count = 0
    equip_count = 0
    infra_condition = {"good": 0, "minor": 0, "severe": 0}
    for a in assets:
        if a.get("paams_loai") == "Cong_trinh":
            infra_count += 1
            cond = a.get("paams_muc_xuong_cap") or "Tốt"
            if cond == "Xuống cấp nghiêm trọng":
                infra_condition["severe"] += 1
            elif cond == "Xuống cấp nhẹ":
                infra_condition["minor"] += 1
            else:
                infra_condition["good"] += 1
        elif a.get("paams_loai") == "Thiet_bi":
            equip_count += 1

    maint_logs = frappe.get_all(
        "Asset Maintenance Log",
        filters={"docstatus": ["<", 2]},
        fields=["maintenance_status", "due_date", "paams_chi_phi"],
    )
    maint_status = {"planned": 0, "overdue": 0, "completed": 0}
    maint_cost_total = 0.0
    for m in maint_logs:
        maint_cost_total += float(m.get("paams_chi_phi") or 0)
        st = m.maintenance_status or "Planned"
        if st == "Completed":
            maint_status["completed"] += 1
        elif st == "Cancelled":
            continue
        elif st == "Overdue" or (m.due_date and getdate(m.due_date) < today):
            maint_status["overdue"] += 1
        else:
            maint_status["planned"] += 1

    open_incidents = (
        frappe.db.count(
            "PAAMS Incident", {**asset_loc_filter, "ket_luan": ["in", ["Cho_Xac_Minh", "Can_Sua"]]}
        )
        if frappe.db.exists("DocType", "PAAMS Incident")
        else 0
    )
    violations_open = (
        frappe.db.count("PAAMS Land Violation", {**loc_filter, "docstatus": ["<", 2]})
        if frappe.db.exists("DocType", "PAAMS Land Violation")
        else 0
    )
    violations_escalated = (
        frappe.db.count(
            "PAAMS Land Violation",
            {**loc_filter, "docstatus": ["<", 2], "tham_quyen": "Escalate_To_Provincial_Chairman"},
        )
        if frappe.db.exists("DocType", "PAAMS Land Violation")
        else 0
    )

    # 5. Review tasks, Urgent queue, Campaigns & AI Digest
    open_tasks = frappe.db.count("PAAMS Review Task", {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]]})
    urgent_tasks = frappe.db.count(
        "PAAMS Review Task",
        {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]], "level": ["in", ["Qua_Han", "Tre_Han", "Khan_Cap"]]},
    )
    urgent_queue = frappe.get_all(
        "PAAMS Review Task",
        filters={**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]]},
        fields=["name", "task_type", "level", "due_date", "reference_doctype", "reference_name", "dia_ban", "notes"],
        order_by="due_date asc",
        limit_page_length=6,
    )
    active_campaigns = frappe.db.count("PAAMS Inventory Campaign", {**loc_filter, "trang_thai": "Dang_Ra_Soat"})
    latest_campaigns = frappe.get_all(
        "PAAMS Inventory Campaign",
        filters=loc_filter,
        fields=["name", "ky", "dia_ban", "trang_thai", "ty_le_hoan_thanh", "so_sai_lech"],
        order_by="ngay_lap desc",
        limit_page_length=4,
    )
    recent_digests = frappe.db.count("PAAMS AI Digest")
    latest_digests = frappe.get_all(
        "PAAMS AI Digest",
        fields=["name", "ngay_gui", "source", "model", "nguoi_nhan"],
        order_by="ngay_gui desc, creation desc",
        limit_page_length=1,
    )
    documents_count = frappe.db.count("PAAMS Document", loc_filter)

    return {
        "land": {
            "total_parcels": parcel_total,
            "leased_parcels": parcel_leased,
            "vacant_parcels": parcel_vacant,
            "encroached_parcels": parcel_encroached,
            "converted_parcels": parcel_converted,
            "total_area_m2": round(total_area_m2, 1),
            "remaining_area_m2": round(remaining_area_m2, 1),
            "active_leases": active_leases,
            "expiry_buckets": expiry_buckets,
            "by_location": sorted(by_loc_map.values(), key=lambda x: x["location"]),
        },
        "finance": {
            "rent_paid": round(rent_paid, 0),
            "rent_unpaid": round(rent_unpaid, 0),
            "rent_overdue": round(rent_overdue, 0),
            "rent_exempt": round(rent_exempt, 0),
            "collection_rate_pct": collection_rate_pct,
            "maintenance_cost_total": round(maint_cost_total, 0),
            "violations_open": violations_open,
            "violations_escalated": violations_escalated,
        },
        "assets": {
            "total_assets": asset_total,
            "infra_count": infra_count,
            "equip_count": equip_count,
            "infra_condition": infra_condition,
            "maintenance_status": maint_status,
            "open_incidents": open_incidents,
        },
        "review": {
            "open_tasks": open_tasks,
            "urgent_tasks": urgent_tasks,
            "active_campaigns": active_campaigns,
            "recent_digests": recent_digests,
            "documents_count": documents_count,
            "urgent_queue": urgent_queue,
            "latest_campaigns": latest_campaigns,
            "latest_digest": latest_digests[0] if latest_digests else None,
        },
    }
