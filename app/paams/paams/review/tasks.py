import frappe
from frappe.utils import date_diff, getdate, nowdate
from paams.review.common import create_task


def _get_settings():
    if frappe.db.exists("DocType", "PAAMS Settings"):
        return frappe.get_single("PAAMS Settings")
    return frappe._dict(
        lease_notice_days=90,
        lease_warning_days=60,
        lease_urgent_days=30,
        maintenance_due_days=15,
        campaign_period="Quy",
        campaign_day=15,
    )


def _find_assignee_for_role_and_location(role: str, location: str | None = None) -> str | None:
    """Return an enabled user with the given role (preferring one scoped to location)."""
    role_users = frappe.get_all(
        "Has Role",
        filters={"role": role, "parenttype": "User"},
        pluck="parent",
    )
    enabled = [
        u
        for u in role_users
        if u not in ("Administrator", "Guest")
        and frappe.db.get_value("User", u, "enabled")
    ]
    if not enabled:
        return None
    if location:
        for u in enabled:
            if frappe.db.exists("User Permission", {"user": u, "allow": "Location", "for_value": location}):
                return u
    return enabled[0]


def scan_lease_expiry(today=None) -> list[str]:
    """D1.4: Quét hạn hợp đồng thuê đất hằng ngày theo mốc 90/60/30/quá hạn."""
    ref_date = getdate(today or nowdate())
    settings = _get_settings()
    notice_days = int(settings.get("lease_notice_days") or 90)
    warning_days = int(settings.get("lease_warning_days") or 60)
    urgent_days = int(settings.get("lease_urgent_days") or 30)

    filters = {"docstatus": 1}
    if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        filters["workflow_state"] = "Hiệu lực"

    leases = frappe.get_all(
        "PAAMS Land Lease",
        filters=filters,
        fields=["name", "thua_dat", "dia_ban", "ngay_het_han"],
    )

    created_tasks: list[str] = []
    for lease in leases:
        if not lease.ngay_het_han:
            continue
        days_left = date_diff(getdate(lease.ngay_het_han), ref_date)

        level = None
        escalate = False
        due_key_date = lease.ngay_het_han
        if days_left < 0:
            level = "Qua_Han"
            escalate = True
            # Nhắc lại theo tuần khi quá hạn: gắn năm-tuần vào due_date hoặc giữ ngày hết hạn
            iso_year, iso_week, _ = ref_date.isocalendar()
            due_key_date = f"{lease.ngay_het_han}"
            notes = f"Hợp đồng {lease.name} đã quá hạn {abs(days_left)} ngày (tuần {iso_year}-W{iso_week:02d})."
        elif days_left <= urgent_days:
            level = "Khan_Cap"
            notes = f"Hợp đồng {lease.name} còn {days_left} ngày đến hạn (mốc khẩn cấp ≤ {urgent_days} ngày)."
        elif days_left <= warning_days:
            level = "Canh_Bao"
            notes = f"Hợp đồng {lease.name} còn {days_left} ngày đến hạn (mốc cảnh báo ≤ {warning_days} ngày)."
        elif days_left <= notice_days:
            level = "Thong_Bao"
            notes = f"Hợp đồng {lease.name} còn {days_left} ngày đến hạn (mốc thông báo ≤ {notice_days} ngày)."

        if not level:
            continue

        assignee = _find_assignee_for_role_and_location("PAAMS Land Officer", lease.dia_ban)
        task_name = create_task(
            task_type="Lease_Expiry",
            reference_doctype="PAAMS Land Lease",
            reference_name=lease.name,
            level=level,
            due_date=due_key_date,
            dia_ban=lease.dia_ban,
            assigned_to=assignee,
            escalated_to_leader=escalate,
            notes=notes,
        )
        created_tasks.append(task_name)

        if escalate:
            leader = _find_assignee_for_role_and_location("PAAMS Leader")
            if leader and leader != assignee:
                frappe.get_doc(
                    {
                        "doctype": "Notification Log",
                        "for_user": leader,
                        "type": "Alert",
                        "document_type": "PAAMS Review Task",
                        "document_name": task_name,
                        "subject": f"[QUÁ HẠN] Hợp đồng thuê đất {lease.name} đã quá hạn {abs(days_left)} ngày",
                    }
                ).insert(ignore_permissions=True)

    return created_tasks


def scan_maintenance_due(today=None) -> list[str]:
    """D2.4: Quét đợt bảo trì chưa hoàn thành/chưa hủy (≤ 15 ngày hoặc trễ hạn)."""
    ref_date = getdate(today or nowdate())
    settings = _get_settings()
    due_days = int(settings.get("maintenance_due_days") or 15)

    logs = frappe.get_all(
        "Asset Maintenance Log",
        filters={
            "docstatus": ["<", 2],
            "maintenance_status": ["not in", ["Completed", "Cancelled"]],
        },
        fields=["name", "asset_name", "task_name", "due_date", "maintenance_status"],
    )

    created_tasks: list[str] = []
    for log in logs:
        if not log.due_date:
            continue
        days_left = date_diff(getdate(log.due_date), ref_date)

        level = None
        escalate = False
        if days_left < 0:
            level = "Tre_Han"
            escalate = True
            notes = f"Đợt bảo trì {log.name} ({log.asset_name}) trễ hạn {abs(days_left)} ngày."
        elif days_left <= due_days:
            level = "Sap_Den_Han"
            notes = f"Đợt bảo trì {log.name} ({log.asset_name}) sắp đến hạn trong {days_left} ngày."

        if not level:
            continue

        location = frappe.db.get_value("Asset", log.asset_name, "location") if log.asset_name else None
        assignee = _find_assignee_for_role_and_location("PAAMS Asset Officer", location)
        task_name = create_task(
            task_type="Maintenance_Due",
            reference_doctype="Asset Maintenance Log",
            reference_name=log.name,
            level=level,
            due_date=log.due_date,
            dia_ban=location,
            assigned_to=assignee,
            escalated_to_leader=escalate,
            notes=notes,
        )
        created_tasks.append(task_name)

        if escalate:
            leader = _find_assignee_for_role_and_location("PAAMS Leader")
            if leader and leader != assignee:
                frappe.get_doc(
                    {
                        "doctype": "Notification Log",
                        "for_user": leader,
                        "type": "Alert",
                        "document_type": "PAAMS Review Task",
                        "document_name": task_name,
                        "subject": f"[TRỄ HẠN BẢO TRÌ] {log.asset_name} - {log.task_name or log.name}",
                    }
                ).insert(ignore_permissions=True)

    return created_tasks


def open_periodic_campaign(today=None) -> list[str]:
    """D3.1: Đúng ngày cấu hình tự lập 1 đợt kiểm kê/kỳ/địa bàn gom Đất + Công trình + Thiết bị."""
    ref_date = getdate(today or nowdate())
    settings = _get_settings()
    period_type = settings.get("campaign_period") or "Quy"
    trigger_day = int(settings.get("campaign_day") or 15)

    if ref_date.day != trigger_day:
        return []

    if period_type == "Quy":
        if ref_date.month not in (3, 6, 9, 12):
            return []
        quarter = ref_date.month // 3
        ky = f"{ref_date.year}-Q{quarter}"
    else:
        if ref_date.month != 12:
            return []
        ky = f"{ref_date.year}"

    locations = frappe.get_all("Location", filters={"is_group": 0}, pluck="name")
    created_campaigns: list[str] = []

    for loc in locations:
        if frappe.db.exists("PAAMS Inventory Campaign", {"dia_ban": loc, "ky": ky}):
            continue

        parcels = frappe.get_all(
            "PAAMS Land Parcel",
            filters={"dia_ban": loc},
            fields=["name", "to_ban_do", "so_thua"],
        )
        assets = frappe.get_all(
            "Asset",
            filters={"location": loc, "docstatus": ["<", 2]},
            fields=["name", "asset_name"],
        )

        items = []
        for p in parcels:
            items.append(
                {
                    "loai_tai_san": "PAAMS Land Parcel",
                    "tai_san": p.name,
                    "ten_hien_thi": f"Tờ {p.to_ban_do} - Thửa {p.so_thua}",
                    "ket_qua": "Chua_Kiem",
                }
            )
        for a in assets:
            items.append(
                {
                    "loai_tai_san": "Asset",
                    "tai_san": a.name,
                    "ten_hien_thi": a.asset_name or a.name,
                    "ket_qua": "Chua_Kiem",
                }
            )

        campaign = frappe.get_doc(
            {
                "doctype": "PAAMS Inventory Campaign",
                "ky": ky,
                "loai_ky": period_type,
                "dia_ban": loc,
                "ngay_lap": ref_date,
                "trang_thai": "Dang_Ra_Soat",
                "inventory_items": items,
            }
        ).insert(ignore_permissions=True)
        created_campaigns.append(campaign.name)

        assignee = _find_assignee_for_role_and_location("PAAMS Land Officer", loc)
        create_task(
            task_type="Periodic_Inventory",
            reference_doctype="PAAMS Inventory Campaign",
            reference_name=campaign.name,
            level="Thong_Bao",
            due_date=ref_date,
            dia_ban=loc,
            assigned_to=assignee,
            notes=f"Đợt kiểm kê định kỳ {ky} địa bàn {loc} ({len(parcels)} thửa đất, {len(assets)} tài sản).",
        )

    return created_campaigns


def scan_cpi_milestone(today=None) -> list[str]:
    """Phase 2 (BR-L10): Nhắc mốc điều chỉnh đơn giá CPI 5 năm vào tháng thứ 57 với HĐ > 5 năm."""
    ref_date = getdate(today or nowdate())
    settings = _get_settings()
    remind_month = int(settings.get("cpi_remind_month") or 57)

    filters = {"docstatus": 1, "lease_term_years": [">", 5], "cpi_review_month_57_done": 0}
    if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        filters["workflow_state"] = "Hiệu lực"

    leases = frappe.get_all(
        "PAAMS Land Lease",
        filters=filters,
        fields=["name", "dia_ban", "ngay_bat_dau", "ngay_het_han"],
    )

    created: list[str] = []
    for lease in leases:
        if not lease.ngay_bat_dau:
            continue
        elapsed_months = date_diff(ref_date, getdate(lease.ngay_bat_dau)) / 30.4375
        if elapsed_months >= remind_month:
            assignee = _find_assignee_for_role_and_location("PAAMS Land Officer", lease.dia_ban)
            tname = create_task(
                task_type="CPI_Milestone",
                reference_doctype="PAAMS Land Lease",
                reference_name=lease.name,
                level="Canh_Bao",
                due_date=ref_date,
                dia_ban=lease.dia_ban,
                assigned_to=assignee,
                notes=f"Hợp đồng {lease.name} đã đạt tháng thứ {int(elapsed_months)} (≥ {remind_month}) — cần rà soát điều chỉnh đơn giá theo CPI chu kỳ 5 năm (Đ.32 NĐ 103/2024).",
            )
            created.append(tname)
    return created


def scan_idle_land(today=None) -> list[str]:
    """Phase 2: Phát hiện thửa đất Vacant_Clean để trống > idle_land_days (mặc định 90 ngày)."""
    ref_date = getdate(today or nowdate())
    settings = _get_settings()
    idle_days = int(settings.get("idle_land_days") or 90)

    parcels = frappe.get_all(
        "PAAMS Land Parcel",
        filters={"legal_status": "Active_5Percent_Fund", "physical_status": "Vacant_Clean"},
        fields=["name", "dia_ban", "modified"],
    )

    created: list[str] = []
    for p in parcels:
        vacant_days = date_diff(ref_date, getdate(p.modified))
        if vacant_days >= idle_days:
            assignee = _find_assignee_for_role_and_location("PAAMS Land Officer", p.dia_ban)
            tname = create_task(
                task_type="Idle_Land",
                reference_doctype="PAAMS Land Parcel",
                reference_name=p.name,
                level="Canh_Bao",
                due_date=ref_date,
                dia_ban=p.dia_ban,
                assigned_to=assignee,
                notes=f"Thửa đất sạch {p.name} để trống {vacant_days} ngày (≥ {idle_days} ngày) chưa có phương án đấu giá.",
            )
            created.append(tname)
    return created
