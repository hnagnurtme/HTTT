"""Verified Read-Only Tool Registry for PAAMS AI Chatbot (strict RBAC + Location + permlevel-1 PII)."""

import re
import frappe
from frappe.utils import cint, flt, getdate, nowdate
from paams.ai.policy_guard import LAND_TOOLS, strip_accents
from paams.paams_core.api import get_dashboard_summary
from paams.paams_core.permissions import get_list_all
from paams.paams_core.rent import classify_rent_row

MAX_ROWS = 20

TOOL_SCHEMAS = [
    {
        "name": "get_land_parcel_overview",
        "description": "Tra cứu chi tiết 1 thửa đất 5% (mã THUA-xxxxx hoặc tờ bản đồ + số thửa), gồm hợp đồng đang thuê, thông tin bên thuê (theo quyền), tình trạng công nợ, vi phạm và thu hồi liên quan.",
        "parameters": {
            "parcel_id": "string optional (chỉ truyền khi người dùng nêu rõ mã THUA-xxxxx)",
            "to_ban_do": "string optional",
            "so_thua": "string optional",
        },
    },
    {
        "name": "search_land_parcels",
        "description": "Tìm kiếm và thống kê tổng số lượng, tổng diện tích các thửa đất công ích 5% theo địa bàn, hiện trạng (Vacant_Clean, Leased...), trạng thái pháp lý hoặc loại đất.",
        "parameters": {
            "location": "string optional",
            "legal_status": "string optional (Active_5Percent_Fund | Origin_Unverified | Converted_Public_Facility)",
            "physical_status": "string optional (Vacant_Clean | Leased | Encroached_Pre2014 | Encroached_Post2014 | Expired_Unreturned)",
            "loai_dat": "string optional",
            "unit_type": "string optional (Xa | Phuong | DacKhuDoThi)",
            "limit": "integer optional <= 20",
        },
    },
    {
        "name": "get_lease_and_rent_status",
        "description": "Tra cứu hợp đồng thuê đất công ích (mã HD-YYYY-xxxx, theo thửa đất, tên người thuê, trạng thái hoặc hợp đồng có kỳ thu tiền thuê quá hạn).",
        "parameters": {
            "lease_id": "string optional",
            "parcel_id": "string optional",
            "lessee_query": "string optional",
            "workflow_state": "string optional (Dự thảo | Hiệu lực | Hết hạn | Thanh lý)",
            "only_overdue": "boolean optional",
        },
    },
    {
        "name": "get_lessee_profile",
        "description": "Tra cứu hồ sơ cá nhân thuê đất (PAAMS Lessee), cờ cá nhân địa phương, trạng thái bị cấm đấu giá và các hợp đồng liên quan.",
        "parameters": {
            "lessee_id": "string optional (NT-YYYY-xxxxx)",
            "name_or_cccd": "string optional",
            "only_banned": "boolean optional",
        },
    },
    {
        "name": "get_auction_history",
        "description": "Tra cứu lịch sử phiên đấu giá đất (DG-YYYY-xxxx), giá khởi điểm, số người ĐK & trả giá hợp lệ, lý do không thành, cửa sổ 12 tháng, người trúng.",
        "parameters": {
            "auction_id": "string optional",
            "parcel_id": "string optional",
            "ket_qua_phien": "string optional (Thanh_Cong | Khong_Thanh | Bo_Coc)",
            "open_12m_window": "integer optional (0 or 1)",
        },
    },
    {
        "name": "get_violations_and_penalties",
        "description": "Tra cứu hồ sơ xử phạt VPHC đất đai (VP-YYYY-xxxx), nhóm vi phạm, hệ số địa bàn/chủ thể, mức phạt đề xuất, số lợi phải nộp và thẩm quyền Xã/Tỉnh.",
        "parameters": {
            "violation_id": "string optional",
            "parcel_id": "string optional",
            "nhom_vi_pham": "string optional",
            "tham_quyen": "string optional (Chu_Tich_Cap_Xa | Escalate_To_Provincial_Chairman)",
            "trang_thai_chap_hanh": "string optional",
        },
    },
    {
        "name": "get_land_recoveries",
        "description": "Tra cứu hồ sơ thu hồi đất công ích (TH-YYYY-xxxx), ngày thông báo, ngày thu hồi, T1/T2, chi phí đầu tư còn lại P và tổng chi trả.",
        "parameters": {
            "recovery_id": "string optional",
            "parcel_id": "string optional",
            "hop_dong": "string optional",
        },
    },
    {
        "name": "get_assets_and_maintenance",
        "description": "Tra cứu công trình hạ tầng công cộng, thiết bị tem QR, đánh giá mức xuống cấp, sự cố đang mở và lịch bảo trì (bảo trì chỉ trả cho CSVC/Lãnh đạo/Admin).",
        "parameters": {
            "asset_id_or_name": "string optional",
            "paams_loai": "string optional (Cong_trinh | Thiet_bi)",
            "location": "string optional (1 hoặc nhiều địa bàn, VD: 'Thon 1' hoặc 'Thon 1, Thon 2')",
            "muc_xuong_cap": "string optional (Tốt | Xuống cấp nhẹ | Xuống cấp nghiêm trọng | Xuống cấp)",
            "only_overdue_maintenance": "boolean optional",
        },
    },
    {
        "name": "get_review_tasks_and_kpi",
        "description": "Lấy số liệu KPI tổng hợp đồng bộ Dashboard và danh sách việc rà soát cần xử lý trong phạm vi quyền của cán bộ.",
        "parameters": {
            "location": "string optional",
            "task_type": "string optional",
            "level": "string optional",
            "only_my_tasks": "boolean optional",
        },
    },
    {
        "name": "search_internal_knowledge",
        "description": "Tra cứu tài liệu số hóa nội bộ (PAAMS Document), tham số chính sách (PAAMS Legal Policy) và quy định pháp luật Việt Nam 2026 về đất công ích 5%.",
        "parameters": {
            "query": "string required",
            "source_type": "string optional (Document | Legal)",
            "top_k": "integer optional <= 8",
        },
    },
]


def _fmt_vnd(val) -> str:
    return f"{int(round(flt(val))):,} đ".replace(",", ".")


def _fmt_area(val) -> str:
    n = flt(val)
    return f"{int(n)} m²" if n == int(n) else f"{round(n, 2)} m²"


def _resolve_locations_filter(requested_loc, profile: dict) -> list[str] | None:
    """Resolve user/planner-supplied single or multi-location filter and enforce User Permission."""
    if isinstance(requested_loc, (list, tuple)):
        req_text = ", ".join(str(x) for x in requested_loc if x)
    else:
        req_text = str(requested_loc or "").strip()
    if not req_text:
        return None

    allowed = profile.get("allowed_locations")
    norm_req = strip_accents(req_text).strip()
    all_locs = frappe.get_all("Location", pluck="name") or []

    matched: list[str] = []
    for loc in all_locs:
        norm_loc = strip_accents(loc).strip()
        if norm_loc == norm_req or norm_req in norm_loc:
            matched.append(loc)
            break

    if not matched:
        for loc in sorted(all_locs, key=len, reverse=True):
            norm_loc = strip_accents(loc).strip()
            if not norm_loc:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(norm_loc)}(?![a-z0-9])", norm_req):
                if loc not in matched:
                    matched.append(loc)

    if not matched:
        return ["__NO_MATCH_LOCATION__"]

    for loc in matched:
        if allowed is not None and loc not in allowed:
            frappe.throw(
                f"Địa bàn '{loc}' nằm ngoài phạm vi được phân quyền.",
                frappe.PermissionError,
            )
    return matched


def _resolve_location_filter(requested_loc: str | None, profile: dict) -> str | None:
    locs = _resolve_locations_filter(requested_loc, profile)
    if not locs:
        return None
    return locs[0]


def _normalize_asset_type(raw: str | None) -> str | None:
    norm = strip_accents(raw or "").strip()
    if not norm:
        return None
    if "cong trinh" in norm or "cong_trinh" in norm or "ha tang" in norm:
        return "Cong_trinh"
    if "thiet bi" in norm or "thiet_bi" in norm:
        return "Thiet_bi"
    return str(raw).strip()


def _normalize_degradation_filter(raw: str | None):
    text = str(raw or "").strip()
    if not text:
        return None
    norm = strip_accents(text)
    if "nghiem trong" in norm and "nhe" not in norm:
        return "Xuống cấp nghiêm trọng"
    if "nhe" in norm and "nghiem trong" not in norm:
        return "Xuống cấp nhẹ"
    if "xuong cap" in norm or "degrad" in norm or "hu hong" in norm:
        return ["in", ["Xuống cấp nhẹ", "Xuống cấp nghiêm trọng"]]
    if "tot" in norm or "good" in norm:
        return "Tốt"
    return ["like", f"%{text}%"]


def _safe_lessee_summary(lessee_id: str | None, fallback_name: str | None, profile: dict) -> tuple[dict, list[str]]:
    pii_values: list[str] = []
    if not lessee_id or not frappe.db.exists("PAAMS Lessee", lessee_id):
        if fallback_name:
            pii_values.append(fallback_name)
        return {"ho_ten": fallback_name or "Chưa gắn hồ sơ"}, pii_values
    if not frappe.has_permission("PAAMS Lessee", "read", lessee_id):
        return {"ma_ben_thue": lessee_id}, pii_values

    doc = frappe.get_doc("PAAMS Lessee", lessee_id)
    summary = {
        "ma_ben_thue": doc.name,
        "ho_ten": doc.ho_ten,
        "dia_ban": doc.dia_ban,
        "is_local_individual": cint(doc.is_local_individual),
        "is_auction_banned": cint(doc.is_auction_banned),
        "ban_until_date": str(doc.ban_until_date) if doc.ban_until_date else None,
    }
    if doc.ho_ten:
        pii_values.append(doc.ho_ten)
    if profile.get("can_read_lessee_pii"):
        summary["cccd"] = doc.cccd
        summary["sdt"] = doc.sdt
        summary["dia_chi_thuong_tru"] = doc.dia_chi_thuong_tru
        for v in (doc.cccd, doc.sdt, doc.dia_chi_thuong_tru):
            if v:
                pii_values.append(str(v))
    return summary, pii_values


def _summarize_lease_rent(lease_doc) -> dict:
    today = getdate(nowdate())
    paid = unpaid = overdue = exempt = 0.0
    overdue_periods: list[str] = []
    unpaid_periods: list[str] = []
    for row in lease_doc.get("rent_schedule") or []:
        bucket, amt = classify_rent_row(row, today)
        if bucket == "paid":
            paid += amt
        elif bucket == "exempt":
            exempt += amt
        elif bucket == "overdue":
            overdue += amt
            overdue_periods.append(f"Kỳ {row.ky_thu} (hạn {row.han_nop}, {_fmt_vnd(amt)})")
        else:
            unpaid += amt
            unpaid_periods.append(f"Kỳ {row.ky_thu} (hạn {row.han_nop}, {_fmt_vnd(amt)})")
    return {
        "da_nop": paid,
        "chua_nop": unpaid,
        "qua_han": overdue,
        "mien_giam": exempt,
        "ky_qua_han": overdue_periods,
        "ky_chua_nop": unpaid_periods,
    }


def get_allowed_tool_schemas(profile: dict) -> list[dict]:
    allowed = set(profile.get("allowed_tools") or [])
    schemas = []
    for s in TOOL_SCHEMAS:
        if s["name"] not in allowed:
            continue
        item = dict(s)
        if s["name"] == "get_assets_and_maintenance" and not profile.get("can_read_maintenance"):
            item["description"] = "Tra cứu công trình hạ tầng, thiết bị, đánh giá xuống cấp và sự cố (chỉ xem)."
        schemas.append(item)
    return schemas


def tool_get_land_parcel_overview(args: dict, profile: dict) -> list[dict]:
    parcel_id = (args.get("parcel_id") or "").strip().upper()
    filters: dict = {}
    if parcel_id:
        filters["name"] = parcel_id
    else:
        if args.get("to_ban_do"):
            filters["to_ban_do"] = str(args["to_ban_do"]).strip()
        if args.get("so_thua"):
            filters["so_thua"] = str(args["so_thua"]).strip()
    if not filters:
        return []

    parcels = get_list_all(
        "PAAMS Land Parcel",
        filters=filters,
        fields=[
            "name", "to_ban_do", "so_thua", "dia_ban", "unit_type", "dien_tich",
            "dien_tich_con_lai", "loai_dat", "is_rice_land", "legal_status",
            "physical_status", "failed_auction_count", "allow_red_book", "converted_asset",
        ],
        limit_page_length=5,
    )
    if not parcels:
        return []

    blocks: list[dict] = []
    for p in parcels:
        pii_vals: list[str] = []
        lease_filters = {"thua_dat": p.name, "docstatus": 1}
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            lease_filters["workflow_state"] = "Hiệu lực"
        active_leases = get_list_all(
            "PAAMS Land Lease",
            filters=lease_filters,
            fields=["name", "ben_thue_lessee", "ben_thue", "ngay_bat_dau", "ngay_het_han", "gia_thue_nam", "workflow_state"],
            limit_page_length=2,
        )
        lease_info = None
        lessee_info = None
        rent_summary = None
        if active_leases:
            l_row = active_leases[0]
            lease_doc = frappe.get_doc("PAAMS Land Lease", l_row.name)
            rent_summary = _summarize_lease_rent(lease_doc)
            lessee_info, l_pii = _safe_lessee_summary(l_row.ben_thue_lessee, l_row.ben_thue, profile)
            pii_vals.extend(l_pii)
            lease_info = {
                "ma_hop_dong": l_row.name,
                "trang_thai": l_row.get("workflow_state") or "Đã duyệt",
                "ngay_bat_dau": str(l_row.ngay_bat_dau),
                "ngay_het_han": str(l_row.ngay_het_han),
                "gia_thue_nam": flt(l_row.gia_thue_nam),
                "gia_thue_nam_text": _fmt_vnd(l_row.gia_thue_nam),
                "cong_no": rent_summary,
            }

        open_violations = len(get_list_all("PAAMS Land Violation", filters={"thua_dat": p.name, "docstatus": ["<", 2]}, fields=["name"]))
        recoveries = len(get_list_all("PAAMS Land Recovery", filters={"thua_dat": p.name, "docstatus": ["<", 2]}, fields=["name"]))

        facts = [
            {"label": "Địa bàn", "value": f"{p.dia_ban or '—'} ({p.unit_type or 'Xa'})"},
            {"label": "Tờ / Số thửa", "value": f"Tờ {p.to_ban_do} · Thửa {p.so_thua}"},
            {"label": "Diện tích / Quỹ còn lại", "value": f"{_fmt_area(p.dien_tich)} / {_fmt_area(p.dien_tich_con_lai)}"},
            {"label": "Loại đất", "value": p.loai_dat or "—"},
            {"label": "Pháp lý / Hiện trạng", "value": f"{p.legal_status} / {p.physical_status}"},
        ]
        if lease_info:
            facts.append({"label": "Hợp đồng hiệu lực", "value": f"{lease_info['ma_hop_dong']} ({lease_info['ngay_bat_dau']} → {lease_info['ngay_het_han']})"})
            facts.append({"label": "Người đang thuê", "value": lessee_info.get("ho_ten") or lessee_info.get("ma_ben_thue") or "—"})
            facts.append({"label": "Giá thuê/năm", "value": lease_info["gia_thue_nam_text"]})
            if rent_summary and rent_summary["qua_han"] > 0:
                facts.append({"label": "Nợ quá hạn", "value": _fmt_vnd(rent_summary["qua_han"])})
        else:
            facts.append({"label": "Tình trạng cho thuê", "value": "Hiện không có hợp đồng đang hiệu lực"})

        blocks.append(
            {
                "tool": "get_land_parcel_overview",
                "doctype": "PAAMS Land Parcel",
                "name": p.name,
                "title": f"Thửa đất {p.name} (Tờ {p.to_ban_do}, Thửa {p.so_thua})",
                "route": f"/land-parcels?search={p.name}",
                "data": {
                    "thua_dat": p.name,
                    "to_ban_do": p.to_ban_do,
                    "so_thua": p.so_thua,
                    "dia_ban": p.dia_ban,
                    "unit_type": p.unit_type,
                    "dien_tich_m2": flt(p.dien_tich),
                    "dien_tich_con_lai_m2": flt(p.dien_tich_con_lai),
                    "loai_dat": p.loai_dat,
                    "legal_status": p.legal_status,
                    "physical_status": p.physical_status,
                    "hop_dong_hieu_luc": lease_info,
                    "nguoi_thue": lessee_info,
                    "so_ho_so_vi_pham": open_violations,
                    "so_ho_so_thu_hoi": recoveries,
                },
                "card_items": facts,
                "pii_values": pii_vals,
            }
        )
    return blocks


def tool_search_land_parcels(args: dict, profile: dict) -> list[dict]:
    filters: dict = {}
    locs = _resolve_locations_filter(args.get("location"), profile)
    if locs == ["__NO_MATCH_LOCATION__"]:
        return []
    if locs:
        filters["dia_ban"] = locs[0] if len(locs) == 1 else ["in", locs]
    for key in ("legal_status", "physical_status", "loai_dat", "unit_type"):
        if args.get(key):
            filters[key] = args[key]

    rows = get_list_all(
        "PAAMS Land Parcel",
        filters=filters,
        fields=["name", "to_ban_do", "so_thua", "dia_ban", "unit_type", "dien_tich", "dien_tich_con_lai", "loai_dat", "legal_status", "physical_status"],
        order_by="name asc",
    )
    if not rows:
        return []

    total_count = len(rows)
    total_area = round(sum(flt(r.dien_tich) for r in rows), 2)
    total_rem = round(sum(flt(r.dien_tich_con_lai) for r in rows), 2)
    limit = max(1, min(cint(args.get("limit") or MAX_ROWS), MAX_ROWS))
    sample = [
        {
            "ma_thua": r.name,
            "dia_ban": r.dia_ban,
            "dien_tich_m2": flt(r.dien_tich),
            "dien_tich_con_lai_m2": flt(r.dien_tich_con_lai),
            "loai_dat": r.loai_dat,
            "physical_status": r.physical_status,
        }
        for r in rows[:limit]
    ]
    return [
        {
            "tool": "search_land_parcels",
            "doctype": "PAAMS Land Parcel",
            "name": rows[0].name,
            "title": f"Thống kê {total_count} thửa đất 5% phù hợp",
            "route": "/land-parcels",
            "data": {
                "tong_so_thua": total_count,
                "tong_dien_tich_m2": total_area,
                "tong_dien_tich_con_lai_m2": total_rem,
                "bo_loc": filters,
                "danh_sach_mau": sample,
            },
            "card_items": [
                {"label": "Tổng số thửa khớp", "value": f"{total_count} thửa"},
                {"label": "Tổng diện tích gốc", "value": _fmt_area(total_area)},
                {"label": "Tổng quỹ 5% còn lại", "value": _fmt_area(total_rem)},
                {"label": "Thửa tiêu biểu", "value": ", ".join(r.name for r in rows[:5])},
            ],
            "pii_values": [],
        }
    ]


def tool_get_lease_and_rent_status(args: dict, profile: dict) -> list[dict]:
    filters: dict = {"docstatus": ["<", 2]}
    if args.get("lease_id"):
        filters["name"] = str(args["lease_id"]).strip().upper()
    if args.get("parcel_id"):
        filters["thua_dat"] = str(args["parcel_id"]).strip().upper()
    if args.get("workflow_state") and frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
        filters["workflow_state"] = args["workflow_state"]

    leases = get_list_all(
        "PAAMS Land Lease",
        filters=filters,
        fields=["name", "thua_dat", "dia_ban", "tu_dau_gia", "ben_thue_lessee", "ben_thue", "ngay_bat_dau", "ngay_het_han", "gia_thue_nam", "workflow_state", "ly_do_ket_thuc", "docstatus"],
        order_by="modified desc",
        limit_page_length=MAX_ROWS,
    )
    lessee_q = strip_accents(args.get("lessee_query") or "").strip()
    only_overdue = bool(args.get("only_overdue"))
    blocks: list[dict] = []

    for row in leases:
        if lessee_q and lessee_q not in strip_accents(row.ben_thue or ""):
            continue
        doc = frappe.get_doc("PAAMS Land Lease", row.name)
        rent = _summarize_lease_rent(doc)
        if only_overdue and rent["qua_han"] <= 0:
            continue

        lessee_info, pii_vals = _safe_lessee_summary(row.ben_thue_lessee, row.ben_thue, profile)
        facts = [
            {"label": "Thửa đất", "value": row.thua_dat},
            {"label": "Bên thuê", "value": lessee_info.get("ho_ten") or lessee_info.get("ma_ben_thue") or "—"},
            {"label": "Thời hạn", "value": f"{row.ngay_bat_dau} → {row.ngay_het_han}"},
            {"label": "Giá thuê/năm", "value": _fmt_vnd(row.gia_thue_nam)},
            {"label": "Trạng thái", "value": row.get("workflow_state") or ("Đã duyệt" if row.docstatus == 1 else "Dự thảo")},
            {"label": "Đã nộp / Quá hạn", "value": f"{_fmt_vnd(rent['da_nop'])} / {_fmt_vnd(rent['qua_han'])}"},
        ]
        blocks.append(
            {
                "tool": "get_lease_and_rent_status",
                "doctype": "PAAMS Land Lease",
                "name": row.name,
                "title": f"Hợp đồng {row.name} ({row.thua_dat})",
                "route": f"/land-leases?search={row.name}",
                "data": {
                    "ma_hop_dong": row.name,
                    "thua_dat": row.thua_dat,
                    "dia_ban": row.dia_ban,
                    "tu_dau_gia": row.tu_dau_gia,
                    "nguoi_thue": lessee_info,
                    "ngay_bat_dau": str(row.ngay_bat_dau),
                    "ngay_het_han": str(row.ngay_het_han),
                    "gia_thue_nam": flt(row.gia_thue_nam),
                    "trang_thai": row.get("workflow_state") or "Dự thảo",
                    "ly_do_ket_thuc": row.ly_do_ket_thuc,
                    "lich_thu_tien_thue": rent,
                },
                "card_items": facts,
                "pii_values": pii_vals,
            }
        )
        if len(blocks) >= 8:
            break
    return blocks


def tool_get_lessee_profile(args: dict, profile: dict) -> list[dict]:
    filters: dict = {}
    if args.get("lessee_id"):
        filters["name"] = str(args["lessee_id"]).strip().upper()
    if args.get("only_banned"):
        filters["is_auction_banned"] = 1

    rows = get_list_all(
        "PAAMS Lessee",
        filters=filters,
        fields=["name", "ho_ten", "dia_ban", "is_local_individual", "is_auction_banned", "ban_until_date", "ban_reason"],
        limit_page_length=50,
    )
    q = strip_accents(args.get("name_or_cccd") or "").strip()
    blocks: list[dict] = []
    for r in rows:
        summary, pii_vals = _safe_lessee_summary(r.name, r.ho_ten, profile)
        if q:
            cccd_val = str(summary.get("cccd") or "")
            if q not in strip_accents(r.ho_ten or "") and q != cccd_val:
                continue
        leases = get_list_all(
            "PAAMS Land Lease",
            filters={"ben_thue_lessee": r.name, "docstatus": ["<", 2]},
            fields=["name", "thua_dat", "ngay_bat_dau", "ngay_het_han", "workflow_state"],
            limit_page_length=10,
        )
        facts = [
            {"label": "Họ tên", "value": summary.get("ho_ten") or r.name},
            {"label": "Địa bàn", "value": r.dia_ban or "—"},
            {"label": "Cá nhân địa phương", "value": "Có" if cint(r.is_local_individual) else "Không"},
            {"label": "Cấm đấu giá", "value": f"Đang cấm đến {r.ban_until_date}" if cint(r.is_auction_banned) else "Không"},
            {"label": "Số hợp đồng", "value": f"{len(leases)} hợp đồng"},
        ]
        blocks.append(
            {
                "tool": "get_lessee_profile",
                "doctype": "PAAMS Lessee",
                "name": r.name,
                "title": f"Người thuê đất {r.name}",
                "route": f"/land-lessees?search={r.name}",
                "data": {**summary, "hop_dong": [dict(l) for l in leases], "ban_reason": r.ban_reason},
                "card_items": facts,
                "pii_values": pii_vals,
            }
        )
        if len(blocks) >= 8:
            break
    return blocks


def tool_get_auction_history(args: dict, profile: dict) -> list[dict]:
    filters: dict = {"docstatus": ["<", 2]}
    if args.get("auction_id"):
        filters["name"] = str(args["auction_id"]).strip().upper()
    if args.get("parcel_id"):
        filters["thua_dat"] = str(args["parcel_id"]).strip().upper()
    if args.get("ket_qua_phien"):
        filters["ket_qua_phien"] = args["ket_qua_phien"]
    if args.get("open_12m_window") is not None:
        filters["open_12m_window"] = cint(args["open_12m_window"])

    rows = get_list_all(
        "PAAMS Land Auction",
        filters=filters,
        fields=[
            "name", "thua_dat", "dia_ban", "ngay_to_chuc", "gia_khoi_diem", "thoi_han_thue_nam",
            "so_nguoi_dang_ky_hop_le", "so_nguoi_hop_le", "ket_qua_phien", "ly_do_khong_thanh",
            "open_12m_window", "window_12m_expires_on", "nguoi_trung_dau_gia", "gia_trung", "docstatus",
        ],
        order_by="modified desc",
        limit_page_length=10,
    )
    blocks: list[dict] = []
    for r in rows:
        pii_vals: list[str] = []
        winner_name = None
        if r.nguoi_trung_dau_gia:
            w_info, w_pii = _safe_lessee_summary(r.nguoi_trung_dau_gia, None, profile)
            winner_name = w_info.get("ho_ten") or r.nguoi_trung_dau_gia
            pii_vals.extend(w_pii)
        facts = [
            {"label": "Thửa đất", "value": r.thua_dat},
            {"label": "Giá khởi điểm", "value": _fmt_vnd(r.gia_khoi_diem)},
            {"label": "ĐK / Dự & trả giá hợp lệ", "value": f"{cint(r.get('so_nguoi_dang_ky_hop_le'))} / {cint(r.so_nguoi_hop_le)} người"},
            {"label": "Kết quả phiên", "value": r.ket_qua_phien or "—"},
            {"label": "Cửa sổ 12 tháng", "value": f"Đang mở đến {r.window_12m_expires_on}" if cint(r.open_12m_window) else "Không mở"},
        ]
        if r.gia_trung:
            facts.append({"label": "Giá trúng", "value": _fmt_vnd(r.gia_trung)})
        blocks.append(
            {
                "tool": "get_auction_history",
                "doctype": "PAAMS Land Auction",
                "name": r.name,
                "title": f"Phiên đấu giá {r.name} ({r.thua_dat})",
                "route": f"/land-auctions?search={r.name}",
                "data": {**dict(r), "nguoi_trung_ho_ten": winner_name},
                "card_items": facts,
                "pii_values": pii_vals,
            }
        )
    return blocks


def tool_get_violations_and_penalties(args: dict, profile: dict) -> list[dict]:
    filters: dict = {"docstatus": ["<", 2]}
    for k, f in (("violation_id", "name"), ("parcel_id", "thua_dat"), ("nhom_vi_pham", "nhom_vi_pham"), ("tham_quyen", "tham_quyen"), ("trang_thai_chap_hanh", "trang_thai_chap_hanh")):
        if args.get(k):
            filters[f] = str(args[k]).strip().upper() if k in ("violation_id", "parcel_id") else args[k]

    rows = get_list_all(
        "PAAMS Land Violation",
        filters=filters,
        fields=[
            "name", "thua_dat", "dia_ban", "unit_type", "nhom_vi_pham", "loai_chu_the",
            "dien_tich_vi_pham_m2", "muc_phat_co_ban", "he_so_dia_ban", "he_so_chu_the",
            "muc_phat_de_xuat", "so_loi_bat_hop_phap", "khau_tru_da_nop_nsnn", "so_loi_phai_nop",
            "tham_quyen", "trang_thai_chap_hanh", "is_force_majeure",
        ],
        order_by="modified desc",
        limit_page_length=10,
    )
    blocks: list[dict] = []
    for r in rows:
        facts = [
            {"label": "Thửa đất / Địa bàn", "value": f"{r.thua_dat} ({r.dia_ban or '—'}, {r.unit_type or 'Xa'})"},
            {"label": "Nhóm vi phạm / Chủ thể", "value": f"{r.nhom_vi_pham} · {r.loai_chu_the}"},
            {"label": "Diện tích vi phạm", "value": _fmt_area(r.dien_tich_vi_pham_m2)},
            {"label": "Hệ số (Địa bàn × Chủ thể)", "value": f"×{cint(r.he_so_dia_ban or 1)} × ×{cint(r.get('he_so_chu_the') or 1)}"},
            {"label": "Mức phạt đề xuất", "value": _fmt_vnd(r.muc_phat_de_xuat)},
            {"label": "Thẩm quyền / Chấp hành", "value": f"{r.tham_quyen} · {r.trang_thai_chap_hanh}"},
        ]
        if flt(r.get("so_loi_phai_nop")) > 0:
            facts.append({"label": "Số lợi phải nộp NSNN", "value": _fmt_vnd(r.get("so_loi_phai_nop"))})
        blocks.append(
            {
                "tool": "get_violations_and_penalties",
                "doctype": "PAAMS Land Violation",
                "name": r.name,
                "title": f"Hồ sơ VPHC {r.name} ({r.thua_dat})",
                "route": f"/land-compliance?search={r.name}",
                "data": dict(r),
                "card_items": facts,
                "pii_values": [],
            }
        )
    return blocks


def tool_get_land_recoveries(args: dict, profile: dict) -> list[dict]:
    filters: dict = {"docstatus": ["<", 2]}
    if args.get("recovery_id"):
        filters["name"] = str(args["recovery_id"]).strip().upper()
    if args.get("parcel_id"):
        filters["thua_dat"] = str(args["parcel_id"]).strip().upper()
    if args.get("hop_dong"):
        filters["hop_dong"] = str(args["hop_dong"]).strip().upper()

    rows = get_list_all(
        "PAAMS Land Recovery",
        filters=filters,
        fields=[
            "name", "thua_dat", "hop_dong", "dia_ban", "ngay_thong_bao", "ngay_du_kien_thu_hoi",
            "dien_tich_thu_hoi", "calc_mode", "t1_days", "t2_remaining_days",
            "chi_phi_dau_tu_con_lai", "hoan_tra_tien_thue_tra_truoc", "boi_thuong_cay_trong_vat_nuoi", "tong_chi_tra",
        ],
        order_by="modified desc",
        limit_page_length=10,
    )
    blocks: list[dict] = []
    for r in rows:
        facts = [
            {"label": "Thửa đất / Hợp đồng", "value": f"{r.thua_dat} · {r.hop_dong or 'Không có HĐ'}"},
            {"label": "Thông báo → Thu hồi", "value": f"{r.ngay_thong_bao} → {r.ngay_du_kien_thu_hoi}"},
            {"label": "Diện tích thu hồi", "value": _fmt_area(r.get("dien_tich_thu_hoi"))},
            {"label": "Thời hạn T1 / Còn lại T2", "value": f"{cint(r.t1_days)} / {cint(r.t2_remaining_days)} ngày"},
            {"label": "Chi phí đầu tư còn lại (P)", "value": _fmt_vnd(r.chi_phi_dau_tu_con_lai)},
            {"label": "Tổng chi trả", "value": _fmt_vnd(r.tong_chi_tra)},
        ]
        blocks.append(
            {
                "tool": "get_land_recoveries",
                "doctype": "PAAMS Land Recovery",
                "name": r.name,
                "title": f"Thu hồi đất {r.name} ({r.thua_dat})",
                "route": f"/land-recovery?search={r.name}",
                "data": dict(r),
                "card_items": facts,
                "pii_values": [],
            }
        )
    return blocks


def tool_get_assets_and_maintenance(args: dict, profile: dict) -> list[dict]:
    filters: dict = {"docstatus": ["<", 2]}
    locs = _resolve_locations_filter(args.get("location"), profile)
    if locs == ["__NO_MATCH_LOCATION__"]:
        return []
    if locs:
        filters["location"] = locs[0] if len(locs) == 1 else ["in", locs]
    norm_loai = _normalize_asset_type(args.get("paams_loai"))
    if norm_loai and frappe.db.has_column("Asset", "paams_loai"):
        filters["paams_loai"] = norm_loai
    deg_filter = _normalize_degradation_filter(args.get("muc_xuong_cap"))
    if deg_filter and frappe.db.has_column("Asset", "paams_muc_xuong_cap"):
        filters["paams_muc_xuong_cap"] = deg_filter

    asset_fields = ["name", "asset_name", "asset_category", "location", "status"]
    for col in ("paams_loai", "paams_muc_xuong_cap", "paams_serial_no"):
        if frappe.db.has_column("Asset", col):
            asset_fields.append(col)

    assets = get_list_all("Asset", filters=filters, fields=asset_fields, limit_page_length=50)
    q = strip_accents(args.get("asset_id_or_name") or "").strip()
    if q:
        assets = [a for a in assets if q in strip_accents(a.name) or q in strip_accents(a.asset_name or "")]

    today = getdate(nowdate())
    maint_by_asset: dict[str, list[dict]] = {}
    if profile.get("can_read_maintenance") and assets:
        asset_names = [a.name for a in assets]
        logs = get_list_all(
            "Asset Maintenance Log",
            filters={"asset_name": ["in", asset_names], "docstatus": ["<", 2]},
            fields=["name", "asset_name", "task_name", "maintenance_status", "due_date", "paams_chi_phi"],
            order_by="due_date asc",
        )
        for m in logs:
            is_overdue = m.maintenance_status == "Overdue" or (
                m.maintenance_status not in ("Completed", "Cancelled") and m.due_date and getdate(m.due_date) < today
            )
            if args.get("only_overdue_maintenance") and not is_overdue:
                continue
            maint_by_asset.setdefault(m.asset_name, []).append(
                {
                    "ma_dot": m.name,
                    "hang_muc": m.task_name,
                    "trang_thai": "Quá hạn" if is_overdue else m.maintenance_status,
                    "han": str(m.due_date) if m.due_date else None,
                    "chi_phi": flt(m.get("paams_chi_phi")),
                }
            )

    blocks: list[dict] = []
    for a in assets:
        m_logs = maint_by_asset.get(a.name, [])
        if args.get("only_overdue_maintenance") and not m_logs:
            continue
        is_infra = a.get("paams_loai") == "Cong_trinh"
        route = f"/{'infra' if is_infra else 'equipment'}?search={a.name}"
        incidents = get_list_all(
            "PAAMS Incident",
            filters={"asset": a.name, "ket_luan": ["in", ["Cho_Xac_Minh", "Can_Sua"]]},
            fields=["name", "muc_khan", "ket_luan", "mo_ta"],
        ) if frappe.db.exists("DocType", "PAAMS Incident") else []

        facts = [
            {"label": "Danh mục / Địa bàn", "value": f"{a.asset_category or '—'} · {a.location or '—'}"},
            {"label": "Loại tài sản", "value": "Công trình hạ tầng" if is_infra else "Thiết bị"},
            {"label": "Mức xuống cấp", "value": a.get("paams_muc_xuong_cap") or a.status or "—"},
        ]
        if profile.get("can_read_maintenance"):
            facts.append({"label": "Đợt bảo trì liên quan", "value": f"{len(m_logs)} đợt" if m_logs else "Không có đợt trễ/sắp tới"})
        if incidents:
            facts.append({"label": "Sự cố đang mở", "value": f"{len(incidents)} sự cố ({incidents[0].name})"})

        blocks.append(
            {
                "tool": "get_assets_and_maintenance",
                "doctype": "Asset",
                "name": a.name,
                "title": f"{a.asset_name} ({a.name})",
                "route": route,
                "data": {
                    **dict(a),
                    "bao_tri": m_logs if profile.get("can_read_maintenance") else "Bị ẩn theo phân quyền vai trò",
                    "su_co_dang_mo": [dict(i) for i in incidents],
                },
                "card_items": facts,
                "pii_values": [],
            }
        )
        if len(blocks) >= 10:
            break
    return blocks


def tool_get_review_tasks_and_kpi(args: dict, profile: dict) -> list[dict]:
    locs = _resolve_locations_filter(args.get("location"), profile)
    if locs == ["__NO_MATCH_LOCATION__"]:
        return []
    summary_loc = locs[0] if locs and len(locs) == 1 else None
    summary = get_dashboard_summary(location=summary_loc)

    kpi_scoped: dict = {"review": summary.get("review")}
    if profile.get("has_land_access"):
        kpi_scoped["land"] = summary.get("land")
        kpi_scoped["finance"] = summary.get("finance")
    if profile.get("has_asset_access"):
        kpi_scoped["assets"] = summary.get("assets")
        if profile.get("can_read_maintenance"):
            kpi_scoped["maintenance_cost_total"] = summary.get("finance", {}).get("maintenance_cost_total")

    task_filters: dict = {"status": ["in", ["Mo", "Dang_Xu_Ly"]]}
    if locs:
        task_filters["dia_ban"] = locs[0] if len(locs) == 1 else ["in", locs]
    if args.get("task_type"):
        task_filters["task_type"] = args["task_type"]
    if args.get("level"):
        task_filters["level"] = args["level"]
    if args.get("only_my_tasks"):
        task_filters["assigned_to"] = profile["user"]

    tasks = get_list_all(
        "PAAMS Review Task",
        filters=task_filters,
        fields=["name", "task_type", "level", "status", "due_date", "reference_doctype", "reference_name", "dia_ban", "notes"],
        order_by="due_date asc",
        limit_page_length=12,
    )
    if not profile.get("has_land_access"):
        land_dts = {"PAAMS Land Parcel", "PAAMS Land Lease", "PAAMS Land Violation", "PAAMS Land Recovery", "PAAMS Land Auction"}
        tasks = [t for t in tasks if t.reference_doctype not in land_dts]

    facts = []
    if "land" in kpi_scoped:
        land = kpi_scoped["land"]
        fin = kpi_scoped["finance"]
        facts.append({"label": "Tổng thửa đất / Đang thuê / Trống", "value": f"{land['total_parcels']} / {land['leased_parcels']} / {land['vacant_parcels']}"})
        facts.append({"label": "Tiền thuê đã thu / Quá hạn", "value": f"{_fmt_vnd(fin['rent_paid'])} / {_fmt_vnd(fin['rent_overdue'])}"})
    if "assets" in kpi_scoped:
        assets = kpi_scoped["assets"]
        facts.append({"label": "Công trình / Thiết bị / Sự cố mở", "value": f"{assets['infra_count']} / {assets['equip_count']} / {assets['open_incidents']}"})
    facts.append({"label": "Việc rà soát đang mở / Khẩn cấp", "value": f"{kpi_scoped['review']['open_tasks']} / {kpi_scoped['review']['urgent_tasks']}"})

    return [
        {
            "tool": "get_review_tasks_and_kpi",
            "doctype": "PAAMS Review Task",
            "name": "KPI-SUMMARY",
            "title": f"Số liệu KPI & Việc rà soát ({', '.join(locs) if locs else 'Phạm vi được phân quyền'})",
            "route": "/home",
            "data": {"kpi": kpi_scoped, "viec_can_xu_ly": [dict(t) for t in tasks[:10]]},
            "card_items": facts,
            "pii_values": [],
        }
    ]


def tool_search_internal_knowledge(args: dict, profile: dict) -> list[dict]:
    from paams.ai.rag import hybrid_search_chunks

    query = (args.get("query") or "").strip()
    if not query:
        return []
    top_k = max(1, min(cint(args.get("top_k") or 5), 8))
    res = hybrid_search_chunks(
        query=query,
        top_k=top_k,
        source_type=args.get("source_type"),
        deployment_mode=args.get("_deployment_mode"),
    )
    if res.get("insufficient_evidence") or not res.get("citations"):
        return []

    blocks: list[dict] = []
    for c in res["citations"]:
        src_dt = c.get("source_doctype") or "PAAMS Document"
        src_name = c.get("source_name") or ""
        url = c.get("external_url") or (f"/documents?search={src_name}" if src_dt == "PAAMS Document" else "/legal-policies")
        blocks.append(
            {
                "tool": "search_internal_knowledge",
                "doctype": src_dt,
                "name": src_name,
                "page": c.get("page"),
                "title": c.get("citation") or src_name,
                "route": url,
                "data": {
                    "nguon": c.get("citation"),
                    "trang": c.get("page"),
                    "diem_tin_cay": c.get("score"),
                    "search_mode": res.get("search_mode"),
                    "noi_dung_trich": c.get("excerpt"),
                },
                "card_items": [
                    {"label": "Nguồn trích dẫn", "value": c.get("citation") or src_name},
                    {"label": "Nội dung", "value": (c.get("excerpt") or "")[:240]},
                ],
                "pii_values": [],
            }
        )
    return blocks


TOOL_HANDLERS = {
    "get_land_parcel_overview": tool_get_land_parcel_overview,
    "search_land_parcels": tool_search_land_parcels,
    "get_lease_and_rent_status": tool_get_lease_and_rent_status,
    "get_lessee_profile": tool_get_lessee_profile,
    "get_auction_history": tool_get_auction_history,
    "get_violations_and_penalties": tool_get_violations_and_penalties,
    "get_land_recoveries": tool_get_land_recoveries,
    "get_assets_and_maintenance": tool_get_assets_and_maintenance,
    "get_review_tasks_and_kpi": tool_get_review_tasks_and_kpi,
    "search_internal_knowledge": tool_search_internal_knowledge,
}


def execute_tool(tool_name: str, args: dict | None, profile: dict, deployment_mode: str | None = None) -> list[dict]:
    """Execute an allowlisted read-only tool under strict user RBAC."""
    if tool_name not in (profile.get("allowed_tools") or []):
        frappe.throw(
            f"Công cụ '{tool_name}' không nằm trong phạm vi phân quyền của vai trò {profile.get('primary_role_label')}.",
            frappe.PermissionError,
        )
    handler = TOOL_HANDLERS.get(tool_name)
    if not handler:
        return []
    safe_args = dict(args or {})
    if deployment_mode and tool_name == "search_internal_knowledge":
        safe_args["_deployment_mode"] = deployment_mode
    return handler(safe_args, profile)
