import frappe
from paams.paams_core.rent import classify_rent_row
from paams.paams_core.permissions import count_permitted, get_list_all, require_paams_user
from frappe.utils import date_diff, getdate, nowdate


@frappe.whitelist()
def land_status_report(location: str | None = None) -> list[dict]:
    """Báo cáo 1: Thống kê hiện trạng quỹ đất 5% (số thửa & tổng diện tích)."""
    require_paams_user()
    filters = {"dia_ban": location} if location else {}
    rows = get_list_all(
        "PAAMS Land Parcel",
        filters=filters,
        fields=["physical_status", "dien_tich", "dien_tich_con_lai"],
    )
    grouped: dict[str, dict] = {}
    for r in rows:
        st = r.physical_status or "Unknown"
        bucket = grouped.setdefault(st, {"physical_status": st, "count": 0, "total_area": 0.0, "remaining_area": 0.0})
        bucket["count"] += 1
        bucket["total_area"] += float(r.dien_tich or 0)
        bucket["remaining_area"] += float(r.dien_tich_con_lai or 0)
    return list(grouped.values())


@frappe.whitelist()
def lease_expiry_report(location: str | None = None) -> list[dict]:
    """Báo cáo 2: Tình hình hợp đồng thuê đất & phân nhóm hạn thuê."""
    require_paams_user()
    filters = {"docstatus": 1}
    if location:
        filters["dia_ban"] = location
    leases = get_list_all(
        "PAAMS Land Lease",
        filters=filters,
        fields=["name", "thua_dat", "dia_ban", "ben_thue", "ngay_het_han", "gia_thue_nam"],
    )
    today = getdate(nowdate())
    result = []
    for l in leases:
        days_left = date_diff(getdate(l.ngay_het_han), today) if l.ngay_het_han else None
        result.append({**l, "days_left": days_left})
    return result


@frappe.whitelist()
def rent_collection_report(location: str | None = None) -> dict:
    """Báo cáo 3: Thu tiền thuê đất nộp NSNN & công nợ chậm nộp."""
    require_paams_user()
    filters = {"docstatus": 1}
    if location:
        filters["dia_ban"] = location
    lease_names = get_list_all("PAAMS Land Lease", filters=filters, pluck="name")
    if not lease_names:
        return {"paid": 0.0, "unpaid": 0.0, "exempt": 0.0, "overdue": 0.0}

    schedules = frappe.get_all(
        "PAAMS Rent Schedule",
        filters={"parent": ["in", lease_names]},
        fields=["trang_thai", "so_tien_phai_nop", "tien_cham_nop", "han_nop"],
    )
    totals = {"paid": 0.0, "unpaid": 0.0, "exempt": 0.0, "overdue": 0.0}
    today = getdate(nowdate())
    for sched in schedules:
        bucket, amt = classify_rent_row(sched, today)
        totals[bucket] += amt
    return totals


@frappe.whitelist()
def maintenance_cost_report() -> dict:
    """Báo cáo 4: Tình hình bảo trì & chi phí thực hiện."""
    require_paams_user()
    logs = get_list_all(
        "Asset Maintenance Log",
        filters={"docstatus": ["<", 2]},
        fields=["maintenance_status", "paams_chi_phi"],
    )
    by_status: dict[str, int] = {}
    total_cost = 0.0
    for l in logs:
        st = l.maintenance_status or "Planned"
        by_status[st] = by_status.get(st, 0) + 1
        total_cost += float(l.get("paams_chi_phi") or 0)
    return {"by_status": by_status, "total_cost": total_cost}


@frappe.whitelist()
def inventory_progress_report(location: str | None = None) -> list[dict]:
    """Báo cáo 5: Tiến độ & sai lệch các đợt kiểm kê định kỳ."""
    require_paams_user()
    filters = {"dia_ban": location} if location else {}
    return get_list_all(
        "PAAMS Inventory Campaign",
        filters=filters,
        fields=["name", "ky", "dia_ban", "trang_thai", "ty_le_hoan_thanh", "so_sai_lech"],
        order_by="ngay_lap desc",
    )


@frappe.whitelist()
def asset_overview_report(location: str | None = None) -> dict:
    """Báo cáo 6: Tổng quan tài sản toàn xã (Đất + Công trình + Thiết bị + Sự cố)."""
    require_paams_user()
    loc_land = {"dia_ban": location} if location else {}
    loc_asset = {"location": location} if location else {}
    return {
        "land_parcels": count_permitted("PAAMS Land Parcel", loc_land),
        "public_assets": count_permitted("Asset", {**loc_asset, "docstatus": ["<", 2]}),
        "open_incidents": count_permitted("PAAMS Incident", {**loc_asset, "ket_luan": ["in", ["Cho_Xac_Minh", "Can_Sua"]]}),
        "open_review_tasks": count_permitted("PAAMS Review Task", {**loc_land, "status": ["in", ["Mo", "Dang_Xu_Ly"]]}),
    }
