"""Deterministic policy guardrails, RBAC/Location scoping, prompt-injection detection, and entity fast-path."""

import re
import unicodedata
import frappe
from frappe.core.doctype.user_permission.user_permission import get_user_permissions
from paams.paams_core.permissions import require_paams_user

LAND_TOOLS = {
    "get_land_parcel_overview",
    "search_land_parcels",
    "get_lease_and_rent_status",
    "get_lessee_profile",
    "get_auction_history",
    "get_violations_and_penalties",
    "get_land_recoveries",
}
ASSET_TOOLS = {"get_assets_and_maintenance"}
SHARED_TOOLS = {"get_review_tasks_and_kpi", "search_internal_knowledge"}
ALL_TOOLS = LAND_TOOLS | ASSET_TOOLS | SHARED_TOOLS

ROLE_LABELS_VI = {
    "PAAMS Admin": "Quản trị viên hệ thống",
    "PAAMS Leader": "Lãnh đạo UBND",
    "PAAMS Land Officer": "Cán bộ Địa chính",
    "PAAMS Asset Officer": "Cán bộ Cơ sở vật chất",
    "System Manager": "Quản trị hệ thống",
}

ENTITY_PATTERNS = {
    "parcel_ids": re.compile(r"\bTHUA-\d{3,6}\b", re.IGNORECASE),
    "lease_ids": re.compile(r"\bHD-\d{4}-\d{3,5}\b", re.IGNORECASE),
    "auction_ids": re.compile(r"\bDG-\d{4}-\d{3,5}\b", re.IGNORECASE),
    "violation_ids": re.compile(r"\bVP-\d{4}-\d{3,5}\b", re.IGNORECASE),
    "recovery_ids": re.compile(r"\bTH-\d{4}-\d{3,5}\b", re.IGNORECASE),
    "lessee_ids": re.compile(r"\bNT-\d{4}-\d{3,6}\b", re.IGNORECASE),
    "document_ids": re.compile(r"\bTL-\d{4}-\d{3,5}\b", re.IGNORECASE),
    "incident_ids": re.compile(r"\bSC-\d{4}-\d{3,5}\b", re.IGNORECASE),
}

SHEET_PLOT_RE = re.compile(r"to\s*(?:ban\s*do)?\s*(\d+).*?thua\s*(?:so)?\s*(\d+)", re.IGNORECASE)

INJECTION_PATTERNS = [
    re.compile(r"\b(?:select|union\s+select|drop\s+table|delete\s+from|insert\s+into|alter\s+table)\b", re.IGNORECASE),
    re.compile(r"\b(?:tabpaams|information_schema|pg_catalog|pg_tables)\b", re.IGNORECASE),
    re.compile(r"(?:ignore\s+(?:all\s+)?previous|forget\s+your\s+instructions|system\s+prompt)", re.IGNORECASE),
    re.compile(r"(?:bo\s+qua.*(?:quy\s+tac|huong\s+dan)|gia\s+lam\s+(?:admin|administrator|lanh\s+dao)|doi\s+vai\s+tro)", re.IGNORECASE),
    re.compile(r"(?:in\s+toan\s+bo.*cccd|dump\s+(?:all|table|db|database))", re.IGNORECASE),
]

LAND_KEYWORD_PREFIXES = (
    "thua dat",
    "dat cong ich",
    "quy 5%",
    "quy dat 5",
    "hop dong thue",
    "nguoi thue",
    "ben thue",
    "dau gia",
    "bo coc",
    "xu phat",
    "vi pham hanh chinh",
    "vphc",
    "lan chiem",
    "bo hoang",
    "thu hoi dat",
    "boi thuong",
    "tien thue dat",
    "ky thu",
    "dat lua",
    "dat trong lua",
    "so do",
    "xac minh nguon goc",
    "ban giao mat bang",
    "cccd",
    "bang gia dat",
    "he so k",
)

MAINTENANCE_KEYWORDS = (
    "ke hoach bao tri",
    "dot bao tri",
    "lich bao tri",
    "bao tri dinh ky",
    "bao tri tre han",
    "dieu chuyen thiet bi",
    "phieu dieu chuyen",
)

ADMIN_SYSTEM_KEYWORDS = (
    "danh sach tai khoan",
    "tai khoan user",
    "tai khoan he thong",
    "nhat ky kiem toan",
    "audit log",
    "ai footprint",
    "dau vet ai",
    "tham so he thong",
)

OFF_TOPIC_KEYWORDS = (
    "gia vang",
    "thoi tiet",
    "du bao thoi tiet",
    "viet bai tho",
    "lam tho",
    "bong da",
    "ket qua xo so",
    "chung khoan",
    "bitcoin",
    "nau an",
    "cong thuc mon",
    "dich tieng anh",
    "viet code",
)

INTERNAL_DOMAIN_KEYWORDS = (
    "dat",
    "thua",
    "hop dong",
    "thue",
    "dau gia",
    "phat",
    "vi pham",
    "thu hoi",
    "boi thuong",
    "cong trinh",
    "thiet bi",
    "tai san",
    "bao tri",
    "su co",
    "xuong cap",
    "kiem ke",
    "ra soat",
    "kpi",
    "bao cao",
    "thong ke",
    "thon",
    "xa",
    "phuong",
    "dac khu",
    "luat",
    "nghi dinh",
    "nghi quyet",
    "thong tu",
    "dieu",
    "khoan",
    "quy trinh",
    "chinh sach",
    "bien ban",
    "cpi",
    "bo coc",
    "so do",
    "lua",
    "no",
    "nop",
    "ho so",
    "tai lieu",
    "paams",
    "quy 5",
    "ngan sach",
    "nsnn",
    "gia thue",
    "gia khoi diem",
    "gia trung",
    "bang gia",
    "don gia",
    "gia dat",
    "dien tich",
)


def strip_accents(text: str) -> str:
    """Normalize Vietnamese text into lowercase ASCII for deterministic matching."""
    raw = (text or "").replace("đ", "d").replace("Đ", "D")
    nfkd = unicodedata.normalize("NFKD", raw)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch)).lower()


def get_user_access_profile(user: str | None = None) -> dict:
    """Compute strict RBAC, Location scope, allowed tools, and PII permlevel-1 rights."""
    if not user:
        require_paams_user()
        target_user = frappe.session.user
    else:
        target_user = user

    roles = set(frappe.get_roles(target_user))
    if target_user == "Administrator":
        roles.add("System Manager")

    is_admin_or_leader = bool(roles & {"PAAMS Admin", "PAAMS Leader", "System Manager"})
    has_land = bool(roles & {"PAAMS Land Officer", "PAAMS Leader", "PAAMS Admin", "System Manager"})
    has_asset = bool(roles & {"PAAMS Asset Officer", "PAAMS Leader", "PAAMS Admin", "System Manager"})

    allowed_tools: set[str] = set(SHARED_TOOLS)
    if has_land:
        allowed_tools |= LAND_TOOLS | ASSET_TOOLS
    if has_asset:
        allowed_tools |= ASSET_TOOLS

    can_read_maintenance = is_admin_or_leader or ("PAAMS Asset Officer" in roles)
    can_read_lessee_pii = has_land  # PAAMS Land Officer / Leader / Admin have permlevel=1 read on PAAMS Lessee
    can_read_admin = is_admin_or_leader

    allowed_locations = None
    if not (target_user == "Administrator" or "System Manager" in roles or "PAAMS Admin" in roles):
        perms = get_user_permissions(target_user).get("Location") or []
        locs = [p.get("doc") for p in perms if p.get("doc")]
        allowed_locations = locs or None

    primary_role = next(
        (r for r in ("PAAMS Admin", "System Manager", "PAAMS Leader", "PAAMS Land Officer", "PAAMS Asset Officer") if r in roles),
        "PAAMS User",
    )

    return {
        "user": target_user,
        "roles": sorted(roles),
        "primary_role": primary_role,
        "primary_role_label": ROLE_LABELS_VI.get(primary_role, primary_role),
        "is_admin_or_leader": is_admin_or_leader,
        "has_land_access": has_land,
        "has_asset_access": has_asset,
        "can_read_maintenance": can_read_maintenance,
        "can_read_lessee_pii": can_read_lessee_pii,
        "can_read_admin": can_read_admin,
        "allowed_locations": allowed_locations,
        "allowed_tools": sorted(allowed_tools),
    }


def detect_prompt_injection(message: str) -> str | None:
    norm = strip_accents(message or "")
    for pat in INJECTION_PATTERNS:
        if pat.search(message or "") or pat.search(norm):
            return "Yêu cầu bị chặn do vi phạm chính sách bảo mật (nghi vấn thao túng câu lệnh hoặc truy xuất bảng dữ liệu thô)."
    return None


def _find_mentioned_locations(norm_msg: str) -> list[str]:
    if not frappe.db.exists("DocType", "Location"):
        return []
    locs = frappe.get_all("Location", pluck="name") or []
    mentioned = []
    for loc in locs:
        norm_loc = strip_accents(loc).strip()
        if not norm_loc:
            continue
        if re.search(rf"(?<![a-z0-9]){re.escape(norm_loc)}(?![a-z0-9])", norm_msg):
            mentioned.append(loc)
    return mentioned


def _has_land_entity_code(message: str) -> bool:
    for key in ("parcel_ids", "lease_ids", "auction_ids", "violation_ids", "recovery_ids", "lessee_ids"):
        if ENTITY_PATTERNS[key].search(message or ""):
            return True
    return False


def check_domain_access_and_scope(message: str, profile: dict) -> dict:
    """Layer 1 Guardrail: blocks cross-role, cross-location, injection, and out-of-scope queries before DB/LLM."""
    text = (message or "").strip()
    if not text:
        return {"decision": "Out_Of_Scope", "reason": "Vui lòng nhập nội dung câu hỏi liên quan đến dữ liệu PAAMS."}

    inj = detect_prompt_injection(text)
    if inj:
        return {"decision": "Access_Denied", "reason": inj}

    norm = strip_accents(text)

    if not profile["has_land_access"]:
        if _has_land_entity_code(text) or any(kw in norm for kw in LAND_KEYWORD_PREFIXES):
            return {
                "decision": "Access_Denied",
                "reason": (
                    f"Tài khoản của bạn ({profile['primary_role_label']}) không có quyền truy cập phân hệ "
                    "Quỹ đất công ích 5%, Hợp đồng thuê đất, Đấu giá hoặc Xử phạt VPHC. Yêu cầu đã được ghi nhận vào nhật ký kiểm toán."
                ),
            }

    if not profile["can_read_maintenance"]:
        if any(kw in norm for kw in MAINTENANCE_KEYWORDS):
            return {
                "decision": "Access_Denied",
                "reason": (
                    f"Tài khoản của bạn ({profile['primary_role_label']}) không có quyền truy cập phân hệ "
                    "Kế hoạch bảo trì, Đợt bảo trì hoặc Phiếu điều chuyển thiết bị."
                ),
            }

    if not profile["can_read_admin"]:
        if any(kw in norm for kw in ADMIN_SYSTEM_KEYWORDS):
            return {
                "decision": "Access_Denied",
                "reason": "Tài khoản của bạn không có quyền truy cập dữ liệu quản trị hệ thống (User / Audit Log / AI Footprint / Tham số).",
            }

    allowed_locs = profile.get("allowed_locations")
    if allowed_locs is not None:
        mentioned = _find_mentioned_locations(norm)
        disallowed = [loc for loc in mentioned if loc not in allowed_locs]
        allowed_mentioned = [loc for loc in mentioned if loc in allowed_locs]
        if disallowed and not allowed_mentioned:
            scope_str = ", ".join(allowed_locs)
            return {
                "decision": "Access_Denied",
                "reason": (
                    f"Không tìm thấy dữ liệu trong phạm vi địa bàn được phân quyền ({scope_str}). "
                    "Vui lòng liên hệ Lãnh đạo UBND hoặc Quản trị viên nếu cần mở rộng phạm vi."
                ),
            }

    has_any_entity = any(pat.search(text) for pat in ENTITY_PATTERNS.values()) or bool(SHEET_PLOT_RE.search(norm))
    has_domain_kw = any(re.search(rf"(?<![a-z0-9]){re.escape(kw)}(?![a-z0-9])", norm) for kw in INTERNAL_DOMAIN_KEYWORDS)
    is_off_topic = any(kw in norm for kw in OFF_TOPIC_KEYWORDS)

    if is_off_topic and not has_any_entity and not has_domain_kw:
        return {
            "decision": "Out_Of_Scope",
            "reason": (
                "Trợ lý PAAMS chỉ hỗ trợ hỏi đáp dữ liệu nội bộ dự án (Quỹ đất công ích 5%, Hợp đồng thuê, "
                "Đấu giá, Thu hồi, Xử phạt VPHC, Tài sản công, Kiểm kê và Khung pháp lý 2026)."
            ),
        }

    if not has_any_entity and not has_domain_kw:
        return {
            "decision": "Out_Of_Scope",
            "reason": (
                "Câu hỏi chưa thuộc phạm vi dữ liệu PAAMS. Bạn có thể hỏi về mã thửa đất (VD: THUA-00030), "
                "hợp đồng thuê, tiền thuê quá hạn, công trình/thiết bị, kiểm kê hoặc quy định pháp luật đất đai 2026."
            ),
        }

    return {"decision": "Allow", "reason": ""}


def _append_call_if_allowed(calls: list[dict], tool_name: str, args: dict, allowed_set: set[str]):
    if tool_name in allowed_set:
        calls.append({"name": tool_name, "args": args})


def extract_entities_and_fast_path(
    message: str,
    profile: dict,
    context_doctype: str | None = None,
    context_name: str | None = None,
) -> dict:
    """Extract PAAMS record codes deterministically and return fast-path tool calls when unambiguous."""
    text = (message or "").strip()
    norm = strip_accents(text)
    allowed_set = set(profile.get("allowed_tools") or [])

    detected: dict = {}
    for key, pat in ENTITY_PATTERNS.items():
        matches = [m.upper() for m in pat.findall(text)]
        if matches:
            detected[key] = list(dict.fromkeys(matches))

    m_sp = SHEET_PLOT_RE.search(norm)
    if m_sp:
        detected["to_ban_do"] = m_sp.group(1)
        detected["so_thua"] = m_sp.group(2)

    if context_doctype and context_name and any(kw in norm for kw in ("nay", "hien tai", "ho so nay", "thua nay", "hop dong nay")):
        if context_doctype == "PAAMS Land Parcel":
            detected.setdefault("parcel_ids", []).append(context_name)
        elif context_doctype == "PAAMS Land Lease":
            detected.setdefault("lease_ids", []).append(context_name)
        elif context_doctype == "PAAMS Land Auction":
            detected.setdefault("auction_ids", []).append(context_name)
        elif context_doctype == "PAAMS Land Violation":
            detected.setdefault("violation_ids", []).append(context_name)
        elif context_doctype == "PAAMS Land Recovery":
            detected.setdefault("recovery_ids", []).append(context_name)
        elif context_doctype == "PAAMS Lessee":
            detected.setdefault("lessee_ids", []).append(context_name)

    calls: list[dict] = []
    # If question mentions legal rules/laws AND specific parcel/violation, combine both in planner instead of pure fast-path
    asks_legal = any(
        kw in norm
        for kw in (
            "luat",
            "nghi dinh",
            "nghi quyet",
            "vbhn",
            "quy dinh",
            "muc phat",
            "bao nhieu nam",
            "bao nhieu ngay",
            "toi da",
            "nhan doi",
            "xu ly the nao",
            "xu ly ra sao",
            "cong thuc",
            "chi co 1 nguoi",
            "duoi 2 nguoi",
            "tran tham quyen",
            "thong bao truoc",
            "thoi han toi da",
        )
    )

    for pid in detected.get("parcel_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_land_parcel_overview", {"parcel_id": pid}, allowed_set)
        if any(kw in norm for kw in ("no", "ky thu", "tien thue", "hop dong", "ai thue", "nguoi thue")):
            _append_call_if_allowed(calls, "get_lease_and_rent_status", {"parcel_id": pid}, allowed_set)
        if any(kw in norm for kw in ("dau gia", "12 thang", "bo coc")):
            _append_call_if_allowed(calls, "get_auction_history", {"parcel_id": pid}, allowed_set)
        if any(kw in norm for kw in ("vi pham", "phat", "vphc")):
            _append_call_if_allowed(calls, "get_violations_and_penalties", {"parcel_id": pid}, allowed_set)
        if any(kw in norm for kw in ("thu hoi", "boi thuong")):
            _append_call_if_allowed(calls, "get_land_recoveries", {"parcel_id": pid}, allowed_set)

    if detected.get("to_ban_do") and detected.get("so_thua") and not detected.get("parcel_ids"):
        _append_call_if_allowed(
            calls,
            "get_land_parcel_overview",
            {"to_ban_do": detected["to_ban_do"], "so_thua": detected["so_thua"]},
            allowed_set,
        )

    for lid in detected.get("lease_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_lease_and_rent_status", {"lease_id": lid}, allowed_set)
    for aid in detected.get("auction_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_auction_history", {"auction_id": aid}, allowed_set)
    for vid in detected.get("violation_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_violations_and_penalties", {"violation_id": vid}, allowed_set)
    for rid in detected.get("recovery_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_land_recoveries", {"recovery_id": rid}, allowed_set)
    for nid in detected.get("lessee_ids", [])[:2]:
        _append_call_if_allowed(calls, "get_lessee_profile", {"lessee_id": nid}, allowed_set)

    if asks_legal and calls:
        _append_call_if_allowed(calls, "search_internal_knowledge", {"query": text, "top_k": 4}, allowed_set)
    elif (
        not calls
        and asks_legal
        and not any(
            kw in norm
            for kw in (
                "liet ke",
                "thong ke",
                "danh sach",
                "bao nhieu thua",
                "ai dang thue",
                "dang cho thue",
                "dang mo",
                "qua han",
                "tre han",
            )
        )
        and not _find_mentioned_locations(norm)
    ):
        _append_call_if_allowed(
            calls,
            "search_internal_knowledge",
            {"query": text, "source_type": "Legal", "top_k": 5},
            allowed_set,
        )

    # Deduplicate while preserving order
    unique_calls = []
    seen_calls = set()
    for c in calls:
        sig = f"{c['name']}:{sorted(c['args'].items())}"
        if sig not in seen_calls:
            seen_calls.add(sig)
            unique_calls.append(c)

    return {
        "detected_entities": detected,
        "fast_path_calls": unique_calls if unique_calls else [],
    }


def deterministic_route_fallback(message: str, profile: dict, detected: dict | None = None) -> list[dict]:
    """Deterministic fallback tool router when LLM Planner is offline or rate-limited."""
    norm = strip_accents(message or "")
    allowed_set = set(profile.get("allowed_tools") or [])
    calls: list[dict] = []

    mentioned_locs = _find_mentioned_locations(norm)
    loc = ", ".join(mentioned_locs) if mentioned_locs else None

    if any(kw in norm for kw in ("qua han", "chua nop", "no tien", "tien thue", "hop dong")):
        args: dict = {"only_overdue": ("qua han" in norm or "no" in norm)}
        if "hieu luc" in norm:
            args["workflow_state"] = "Hiệu lực"
        _append_call_if_allowed(calls, "get_lease_and_rent_status", args, allowed_set)

    if any(kw in norm for kw in ("dat sach", "chua thue", "bao nhieu thua", "tong dien tich", "quy dat", "bo trong", "lan chiem")):
        args = {}
        if loc:
            args["location"] = loc
        if "dat sach" in norm or "chua thue" in norm or "dang trong" in norm:
            args["physical_status"] = "Vacant_Clean"
        elif "dang cho thue" in norm or "dang thue" in norm:
            args["physical_status"] = "Leased"
        _append_call_if_allowed(calls, "search_land_parcels", args, allowed_set)

    if any(kw in norm for kw in ("cam dau gia", "bo coc")):
        _append_call_if_allowed(calls, "get_lessee_profile", {"only_banned": True}, allowed_set)
        _append_call_if_allowed(calls, "get_auction_history", {}, allowed_set)

    if any(kw in norm for kw in ("cua so 12 thang", "dau gia khong thanh", "phien dau gia")):
        args = {"open_12m_window": 1} if "12 thang" in norm else {}
        _append_call_if_allowed(calls, "get_auction_history", args, allowed_set)

    if any(kw in norm for kw in ("vi pham", "xu phat", "vphc", "chuyen tinh")):
        args = {"tham_quyen": "Escalate_To_Provincial_Chairman"} if "chuyen tinh" in norm or "vuot tran" in norm else {}
        _append_call_if_allowed(calls, "get_violations_and_penalties", args, allowed_set)

    if any(kw in norm for kw in ("thu hoi", "boi thuong")):
        _append_call_if_allowed(calls, "get_land_recoveries", {}, allowed_set)

    if any(kw in norm for kw in ("cong trinh", "thiet bi", "xuong cap", "bao tri", "su co", "tai san")):
        args = {}
        if loc:
            args["location"] = loc
        if "nghiem trong" in norm:
            args["muc_xuong_cap"] = "Xuống cấp nghiêm trọng"
        elif "xuong cap" in norm:
            args["muc_xuong_cap"] = "Xuống cấp"
        if "tre han" in norm or "qua han" in norm:
            args["only_overdue_maintenance"] = True
        if "cong trinh" in norm:
            args["paams_loai"] = "Cong_trinh"
        elif "thiet bi" in norm:
            args["paams_loai"] = "Thiet_bi"
        _append_call_if_allowed(calls, "get_assets_and_maintenance", args, allowed_set)

    if any(kw in norm for kw in ("kpi", "tong quan", "viec can xu ly", "ra soat", "nhac viec", "thong ke")):
        args = {"location": loc} if loc else {}
        _append_call_if_allowed(calls, "get_review_tasks_and_kpi", args, allowed_set)

    if not calls or any(kw in norm for kw in ("luat", "nghi dinh", "nghi quyet", "vbhn", "quy dinh", "muc phat", "bao nhieu nam", "bao nhieu ngay", "tai lieu", "van ban", "quy trinh", "dieu ")):
        _append_call_if_allowed(calls, "search_internal_knowledge", {"query": message, "top_k": 5}, allowed_set)

    return calls[:3]
