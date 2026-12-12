import json
import urllib.error
import urllib.request

import frappe
from paams.paams_core.rent import classify_rent_row
from paams.paams_core.permissions import (
    count_permitted,
    count_permitted_or_zero,
    get_list_all,
    get_list_all_or_empty,
    require_paams_user,
)
from frappe.utils import cint, date_diff, getdate, nowdate

VN_ADMIN_API_BASE = "https://provinces.open-api.vn/api/v2"


@frappe.whitelist()
def get_csrf_token() -> str:
    """Return the active session CSRF token for the PAAMS React SPA."""
    return frappe.sessions.get_csrf_token()


@frappe.whitelist()
def get_workflow_actions(doctype: str, name: str) -> dict:
    """Trạng thái workflow hiện tại và các hành động người dùng hiện tại được phép thực hiện.

    `has_workflow = False` khi DocType không có Workflow đang bật (giao diện dùng nút Submit chung)."""
    from frappe.model.workflow import get_transitions, get_workflow_name

    require_paams_user()
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    workflow_name = get_workflow_name(doctype)
    if not workflow_name:
        return {"has_workflow": False, "state": None, "actions": []}
    state_field = frappe.db.get_value("Workflow", workflow_name, "workflow_state_field")
    seen, actions = set(), []
    for t in get_transitions(doc):
        if t.action in seen:
            continue
        seen.add(t.action)
        actions.append({"action": t.action, "next_state": t.next_state})
    return {
        "has_workflow": True,
        "workflow": workflow_name,
        "state": doc.get(state_field),
        "actions": actions,
    }


@frappe.whitelist(methods=["POST"])
def apply_workflow_action(doctype: str, name: str, action: str) -> dict:
    """Áp dụng một hành động workflow. Frappe kiểm quyền theo transition (vai trò + điều kiện)."""
    from frappe.model.workflow import apply_workflow, get_workflow_name

    require_paams_user()
    if not get_workflow_name(doctype):
        frappe.throw("DocType này không có quy trình phê duyệt (Workflow).")
    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    updated = apply_workflow(doc, action)
    state_field = frappe.db.get_value("Workflow", get_workflow_name(doctype), "workflow_state_field")
    return {"name": updated.name, "state": updated.get(state_field), "docstatus": updated.docstatus}


@frappe.whitelist()
def get_dashboard_summary(location: str | None = None) -> dict:
    """Return rich executive KPI, finance, breakdown, and action-queue summary for PAAMS HomePage."""
    require_paams_user()
    frappe.flags.paams_restricted_doctypes = []
    loc_filter = {"dia_ban": location} if location else {}
    asset_loc_filter = {"location": location} if location else {}
    today = getdate(nowdate())

    # 1. Land Parcels breakdown & by_location
    parcels = get_list_all_or_empty(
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
    leases = get_list_all_or_empty(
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
    all_submitted_leases = get_list_all_or_empty(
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
        for sched in schedules:
            bucket, amt = classify_rent_row(sched, today)
            if bucket == "paid":
                rent_paid += amt
            elif bucket == "exempt":
                rent_exempt += amt
            elif bucket == "overdue":
                rent_overdue += amt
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
    assets = get_list_all_or_empty("Asset", filters={**asset_loc_filter, "docstatus": ["<", 2]}, fields=asset_fields)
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

    maint_filters: dict = {"docstatus": ["<", 2]}
    if location:
        loc_assets = get_list_all_or_empty("Asset", filters={"location": location}, pluck="name")
        maint_filters["asset_name"] = ["in", loc_assets or ["__none__"]]
    maint_logs = get_list_all_or_empty(
        "Asset Maintenance Log",
        filters=maint_filters,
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
        count_permitted_or_zero(
            "PAAMS Incident", {**asset_loc_filter, "ket_luan": ["in", ["Cho_Xac_Minh", "Can_Sua"]]}
        )
        if frappe.db.exists("DocType", "PAAMS Incident")
        else 0
    )
    violations_open = (
        count_permitted_or_zero(
            "PAAMS Land Violation",
            {**loc_filter, "docstatus": ["<", 2], "trang_thai_chap_hanh": ["in", ["Chua_Nop_Phat", "Chuyen_Tinh"]]},
        )
        if frappe.db.exists("DocType", "PAAMS Land Violation")
        else 0
    )
    violations_escalated = (
        count_permitted_or_zero(
            "PAAMS Land Violation",
            {
                **loc_filter,
                "docstatus": ["<", 2],
                "tham_quyen": "Escalate_To_Provincial_Chairman",
                "trang_thai_chap_hanh": ["in", ["Chua_Nop_Phat", "Chuyen_Tinh"]],
            },
        )
        if frappe.db.exists("DocType", "PAAMS Land Violation")
        else 0
    )

    # 5. Review tasks, Urgent queue, Campaigns & AI Digest
    open_tasks = count_permitted_or_zero("PAAMS Review Task", {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]]})
    urgent_tasks = count_permitted_or_zero(
        "PAAMS Review Task",
        {**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]], "level": ["in", ["Qua_Han", "Tre_Han", "Khan_Cap"]]},
    )
    urgent_queue = get_list_all_or_empty(
        "PAAMS Review Task",
        filters={**loc_filter, "status": ["in", ["Mo", "Dang_Xu_Ly"]]},
        fields=["name", "task_type", "level", "due_date", "reference_doctype", "reference_name", "dia_ban", "notes"],
        order_by="due_date asc",
        limit_page_length=6,
    )
    active_campaigns = count_permitted_or_zero("PAAMS Inventory Campaign", {**loc_filter, "trang_thai": "Dang_Ra_Soat"})
    latest_campaigns = get_list_all_or_empty(
        "PAAMS Inventory Campaign",
        filters=loc_filter,
        fields=["name", "ky", "dia_ban", "trang_thai", "ty_le_hoan_thanh", "so_sai_lech"],
        order_by="ngay_lap desc",
        limit_page_length=4,
    )
    recent_digests = count_permitted_or_zero("PAAMS AI Digest")
    latest_digests = get_list_all_or_empty(
        "PAAMS AI Digest",
        fields=["name", "ngay_gui", "source", "model", "nguoi_nhan"],
        order_by="ngay_gui desc, creation desc",
        limit_page_length=1,
    )
    documents_count = count_permitted_or_zero("PAAMS Document", loc_filter)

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
        # DocType mà người dùng không có quyền đọc: khối KPI tương ứng chỉ trả 0, không làm hỏng cả trang.
        "restricted_doctypes": list(frappe.flags.paams_restricted_doctypes),
    }


def _http_get_json(url: str, timeout: int = 12):
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "PAAMS-Frappe/1.0", "Accept": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        frappe.throw(
            f"Không kết nối được API đơn vị hành chính Việt Nam ({url}): {exc}",
            title="Lỗi kết nối API hành chính",
        )


def _require_location_admin():
    roles = set(frappe.get_roles(frappe.session.user))
    if not roles.intersection({"System Manager", "PAAMS Admin"}):
        frappe.throw(
            "Chỉ Quản trị hệ thống (PAAMS Admin / System Manager) mới được đồng bộ đơn vị hành chính.",
            frappe.PermissionError,
        )


@frappe.whitelist()
def fetch_vn_admin_provinces() -> list[dict]:
    """Fetch Vietnam's 2-tier (post-2025) provinces/cities list from provinces.open-api.vn/api/v2."""
    data = _http_get_json(f"{VN_ADMIN_API_BASE}/p/")
    if not isinstance(data, list):
        return []
    out = []
    for item in data:
        out.append(
            {
                "code": item.get("code"),
                "name": item.get("name"),
                "division_type": item.get("division_type"),
                "codename": item.get("codename"),
                "phone_code": item.get("phone_code"),
            }
        )
    out.sort(key=lambda x: str(x.get("name") or ""))
    return out


@frappe.whitelist()
def sync_vn_admin_locations(
    province_codes: str | list | None = None,
    include_wards: int | str = 1,
    parent_location: str | None = None,
) -> dict:
    """Sync selected Vietnam 2-tier provinces and their wards/communes into ERPNext Location tree."""
    _require_location_admin()

    if isinstance(province_codes, str):
        codes = json.loads(province_codes) if province_codes.strip().startswith("[") else [
            c.strip() for c in province_codes.split(",") if c.strip()
        ]
    elif isinstance(province_codes, list):
        codes = province_codes
    else:
        codes = []

    if not codes:
        frappe.throw("Vui lòng chọn ít nhất 01 Tỉnh/Thành phố để đồng bộ.")

    with_wards = bool(cint(include_wards))
    root_parent = parent_location or None
    if root_parent and not frappe.db.exists("Location", root_parent):
        frappe.throw(f"Địa bàn cha '{root_parent}' không tồn tại.")

    created = 0
    updated = 0
    skipped = 0
    synced_provinces: list[dict] = []

    for raw_code in codes:
        code = str(raw_code).strip()
        if not code:
            continue
        if not code.isdigit():
            frappe.throw(f"Mã tỉnh/thành không hợp lệ: {code!r}.")
        depth_q = "?depth=2" if with_wards else ""
        prov = _http_get_json(f"{VN_ADMIN_API_BASE}/p/{code}{depth_q}")
        prov_name = (prov.get("name") or "").strip()
        if not prov_name:
            continue

        wards = prov.get("wards") or []
        if not frappe.db.exists("Location", prov_name):
            frappe.get_doc(
                {
                    "doctype": "Location",
                    "location_name": prov_name,
                    "is_group": 1,
                    "parent_location": root_parent,
                }
            ).insert(ignore_permissions=True)
            created += 1
        else:
            existing_is_group = frappe.db.get_value("Location", prov_name, "is_group")
            if with_wards and not existing_is_group:
                frappe.db.set_value("Location", prov_name, "is_group", 1)
                updated += 1
            else:
                skipped += 1

        ward_created = 0
        if with_wards:
            for ward in wards:
                ward_name = (ward.get("name") or "").strip()
                if not ward_name:
                    continue
                # Disambiguate duplicate ward names across provinces using "Xã/Phường (Tỉnh)"
                target_name = ward_name
                if frappe.db.exists("Location", target_name):
                    existing_parent = frappe.db.get_value("Location", target_name, "parent_location")
                    if existing_parent == prov_name:
                        skipped += 1
                        continue
                    target_name = f"{ward_name} ({prov_name})"
                    if frappe.db.exists("Location", target_name):
                        skipped += 1
                        continue

                frappe.get_doc(
                    {
                        "doctype": "Location",
                        "location_name": target_name,
                        "is_group": 1,
                        "parent_location": prov_name,
                    }
                ).insert(ignore_permissions=True)
                created += 1
                ward_created += 1

        synced_provinces.append(
            {
                "code": code,
                "name": prov_name,
                "wards_total": len(wards) if with_wards else 0,
                "wards_created": ward_created,
            }
        )

    frappe.db.commit()
    return {
        "created": created,
        "updated": updated,
        "skipped": skipped,
        "provinces": synced_provinces,
    }


@frappe.whitelist()
def get_land_parcel_map_data(
    location: str | None = None,
    loai_dat: str | None = None,
    physical_status: str | None = None,
    legal_status: str | None = None,
) -> dict:
    """Return land parcels with GeoJSON boundaries, location boundaries, and land-type rollups."""
    require_paams_user()
    filters: dict = {}
    if location:
        filters["dia_ban"] = location
    if loai_dat:
        filters["loai_dat"] = loai_dat
    if physical_status:
        filters["physical_status"] = physical_status
    if legal_status:
        filters["legal_status"] = legal_status

    parcels = get_list_all(
        "PAAMS Land Parcel",
        filters=filters,
        fields=[
            "name",
            "to_ban_do",
            "so_thua",
            "dia_ban",
            "unit_type",
            "dien_tich",
            "dien_tich_con_lai",
            "loai_dat",
            "is_rice_land",
            "legal_status",
            "physical_status",
            "vi_tri_mo_ta",
            "geolocation",
            "converted_asset",
            "modified",
        ],
        order_by="dia_ban asc, to_ban_do asc, so_thua asc",
        limit_page_length=1000,
    )

    parcel_names = [p.name for p in parcels]
    active_lease_by_parcel: dict[str, dict] = {}
    if parcel_names:
        lease_filters: dict = {"thua_dat": ["in", parcel_names], "docstatus": 1}
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            lease_filters["workflow_state"] = "Hiệu lực"
        leases = get_list_all(
            "PAAMS Land Lease",
            filters=lease_filters,
            fields=["name", "thua_dat", "ben_thue", "ngay_bat_dau", "ngay_het_han", "gia_thue_nam"],
            order_by="ngay_het_han desc",
        )
        for lease in leases:
            if lease.thua_dat not in active_lease_by_parcel:
                active_lease_by_parcel[lease.thua_dat] = lease

    by_type_map: dict[str, dict] = {}
    mapped_count = 0
    total_area = 0.0
    remaining_area = 0.0

    for p in parcels:
        area = float(p.dien_tich or 0)
        rem = float(p.dien_tich_con_lai if p.dien_tich_con_lai is not None else area)
        total_area += area
        remaining_area += rem
        has_geo = bool((p.geolocation or "").strip())
        if has_geo:
            mapped_count += 1

        p["active_lease"] = active_lease_by_parcel.get(p.name)

        lt_key = p.loai_dat or "Chưa phân loại"
        bucket = by_type_map.setdefault(
            lt_key,
            {
                "loai_dat": lt_key,
                "count": 0,
                "mapped_count": 0,
                "total_area_m2": 0.0,
                "remaining_area_m2": 0.0,
                "leased": 0,
                "vacant": 0,
                "encroached": 0,
                "converted": 0,
            },
        )
        bucket["count"] += 1
        if has_geo:
            bucket["mapped_count"] += 1
        bucket["total_area_m2"] += area
        bucket["remaining_area_m2"] += rem

        if p.legal_status == "Converted_Public_Facility":
            bucket["converted"] += 1
        elif p.physical_status == "Leased":
            bucket["leased"] += 1
        elif p.physical_status == "Vacant_Clean":
            bucket["vacant"] += 1
        elif p.physical_status in ("Encroached_Pre2014", "Encroached_Post2014", "Expired_Unreturned"):
            bucket["encroached"] += 1

    for b in by_type_map.values():
        b["total_area_m2"] = round(b["total_area_m2"], 1)
        b["remaining_area_m2"] = round(b["remaining_area_m2"], 1)

    loc_filters = {"name": location} if location else {}
    locations = get_list_all(
        "Location",
        filters=loc_filters,
        fields=["name", "location_name", "parent_location", "is_group", "latitude", "longitude", "location"],
        order_by="is_group desc, location_name asc",
        limit_page_length=500,
    )

    return {
        "parcels": parcels,
        "locations": locations,
        "by_land_type": sorted(by_type_map.values(), key=lambda x: -x["total_area_m2"]),
        "summary": {
            "total_parcels": len(parcels),
            "mapped_parcels": mapped_count,
            "total_area_m2": round(total_area, 1),
            "remaining_area_m2": round(remaining_area, 1),
        },
    }


@frappe.whitelist()
def get_land_parcel_detail(parcel_name: str) -> dict:
    """Return consolidated profile of a single PAAMS Land Parcel and its related records."""
    require_paams_user()
    if not parcel_name or not frappe.db.exists("PAAMS Land Parcel", parcel_name):
        frappe.throw(f"Không tìm thấy thửa đất '{parcel_name}'.")

    parcel_doc = frappe.get_doc("PAAMS Land Parcel", parcel_name)
    parcel_doc.check_permission("read")
    parcel = parcel_doc.as_dict()

    leases = get_list_all(
        "PAAMS Land Lease",
        filters={"thua_dat": parcel_name, "docstatus": ["<", 2]},
        fields=["name", "ben_thue", "ngay_bat_dau", "ngay_het_han", "gia_thue_nam", "docstatus"],
        order_by="ngay_bat_dau desc",
        limit_page_length=20,
    )
    status_changes = get_list_all(
        "PAAMS Land Status Change",
        filters={"thua_dat": parcel_name},
        fields=["name", "ngay_bien_dong", "hien_trang_cu", "hien_trang_moi", "ly_do", "docstatus"],
        order_by="ngay_bien_dong desc",
        limit_page_length=20,
    )
    inspections = get_list_all(
        "PAAMS Land Inspection",
        filters={"thua_dat": parcel_name},
        fields=["name", "ngay_kiem_tra", "is_rice_land", "phat_hien_vi_pham", "ghi_chu"],
        order_by="ngay_kiem_tra desc",
        limit_page_length=20,
    )
    violations = get_list_all(
        "PAAMS Land Violation",
        filters={"thua_dat": parcel_name},
        fields=["name", "nhom_vi_pham", "muc_phat_de_xuat", "tham_quyen", "docstatus"],
        order_by="creation desc",
        limit_page_length=20,
    )
    auctions = get_list_all(
        "PAAMS Land Auction",
        filters={"thua_dat": parcel_name},
        fields=["name", "gia_khoi_diem", "so_nguoi_hop_le", "ket_qua_phien", "docstatus"],
        order_by="creation desc",
        limit_page_length=20,
    )

    return {
        "parcel": parcel,
        "leases": leases,
        "status_changes": status_changes,
        "inspections": inspections,
        "violations": violations,
        "auctions": auctions,
    }


@frappe.whitelist()
def get_overdue_leases(names: str | list | None = None) -> dict:
    """P2-4: cờ "Quá hạn" cho hợp đồng thuê đất, KHÔNG đổi trạng thái hợp đồng.

    Hợp đồng đang Hiệu lực mà ngay_het_han < hôm nay là quá hạn. Trạng thái chỉ đổi bằng thao tác nghiệp vụ
    (Đánh dấu Hết hạn / Thanh lý). Chỉ trả hợp đồng người dùng được đọc. `names` (JSON list hoặc list) giới hạn
    phạm vi, ví dụ các dòng đang hiện trong danh sách.

    Trả {"today": ..., "overdue": {<name>: {"is_overdue": 1, "days_overdue": n, "ngay_het_han": ...}}}.
    Frontend: gọi một lần cho trang danh sách rồi tra theo name; hợp đồng không có trong `overdue` là chưa quá hạn.
    """
    require_paams_user()
    today = getdate(nowdate())
    filters: dict = {"docstatus": 1, "ngay_het_han": ["<", today]}
    if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        filters["workflow_state"] = "Hiệu lực"
    if isinstance(names, str):
        names = json.loads(names) if names.strip().startswith("[") else [n for n in names.split(",") if n]
    if names:
        filters["name"] = ["in", names]
    rows = get_list_all_or_empty("PAAMS Land Lease", filters=filters, fields=["name", "ngay_het_han"])
    return {
        "today": str(today),
        "overdue": {
            r.name: {
                "is_overdue": 1,
                "days_overdue": date_diff(today, getdate(r.ngay_het_han)),
                "ngay_het_han": str(r.ngay_het_han),
            }
            for r in rows
        },
    }
