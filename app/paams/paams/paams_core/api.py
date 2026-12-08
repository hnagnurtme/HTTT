import frappe


@frappe.whitelist()
def get_dashboard_summary(location: str | None = None) -> dict:
    """Return real-time KPI summary for the PAAMS HomePage dashboard."""
    loc_filter = {"dia_ban": location} if location else {}
    asset_loc_filter = {"location": location} if location else {}

    parcel_total = frappe.db.count("PAAMS Land Parcel", loc_filter)
    parcel_leased = frappe.db.count("PAAMS Land Parcel", {**loc_filter, "physical_status": "Leased"})
    parcel_vacant = frappe.db.count("PAAMS Land Parcel", {**loc_filter, "physical_status": "Vacant_Clean"})

    lease_filters = {**loc_filter, "docstatus": 1}
    if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        lease_filters["workflow_state"] = "Hiệu lực"
    active_leases = frappe.db.count("PAAMS Land Lease", lease_filters)

    asset_total = frappe.db.count("Asset", {**asset_loc_filter, "docstatus": ["<", 2]})
    infra_count = (
        frappe.db.count("Asset", {**asset_loc_filter, "docstatus": ["<", 2], "paams_loai": "Cong_trinh"})
        if frappe.db.has_column("Asset", "paams_loai")
        else 0
    )
    equip_count = (
        frappe.db.count("Asset", {**asset_loc_filter, "docstatus": ["<", 2], "paams_loai": "Thiet_bi"})
        if frappe.db.has_column("Asset", "paams_loai")
        else 0
    )

    open_tasks = frappe.db.count("PAAMS Review Task", {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]]})
    urgent_tasks = frappe.db.count(
        "PAAMS Review Task",
        {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]], "level": ["in", ["Qua_Han", "Tre_Han", "Khan_Cap"]]},
    )
    active_campaigns = frappe.db.count("PAAMS Inventory Campaign", {**loc_filter, "trang_thai": "Dang_Ra_Soat"})
    recent_digests = frappe.db.count("PAAMS AI Digest")
    documents_count = frappe.db.count("PAAMS Document", loc_filter)

    return {
        "land": {
            "total_parcels": parcel_total,
            "leased_parcels": parcel_leased,
            "vacant_parcels": parcel_vacant,
            "active_leases": active_leases,
        },
        "assets": {
            "total_assets": asset_total,
            "infra_count": infra_count,
            "equip_count": equip_count,
        },
        "review": {
            "open_tasks": open_tasks,
            "urgent_tasks": urgent_tasks,
            "active_campaigns": active_campaigns,
            "recent_digests": recent_digests,
            "documents_count": documents_count,
        },
    }
