import time
import frappe
from frappe.utils import cint, flt, getdate, nowdate
from paams.ai.footprint import record_footprint
from paams.paams_core.policy import VBPL_BASE, get_policy, get_value

URBAN_DOUBLE_GROUPS = {"Lan_Chiem_D13", "Sai_Muc_Dich_D8_10"}


@frappe.whitelist()
def run_precheck(doctype: str, name: str) -> dict:
    """DOC.md 4.3 #6: Tiền kiểm pháp lý 6 chốt chặn trước khi trình Chủ tịch UBND xã ký."""
    start = time.monotonic()
    if doctype not in ("PAAMS Land Auction", "PAAMS Land Violation"):
        frappe.throw("Tiền kiểm pháp lý chỉ áp dụng cho PAAMS Land Auction hoặc PAAMS Land Violation.")

    doc = frappe.get_doc(doctype, name)
    doc.check_permission("read")
    checks: list[dict] = []

    if doctype == "PAAMS Land Auction":
        max_fee_pct = float(get_value("MAX_AUCTION_FEE_PCT", default=10.0))
        max_years = float(get_value("MAX_LEASE_YEARS", default=10.0))

        fee_pol = get_policy("MAX_AUCTION_FEE_PCT") or {}
        lease_pol = get_policy("MAX_LEASE_YEARS") or {}
        deposit_pol = get_policy("DEPOSIT_MIN_PCT") or {}

        fee_ok = (doc.chi_phi_dau_gia or 0) <= (doc.gia_khoi_diem or 0) * (max_fee_pct / 100.0)
        checks.append(
            {
                "code": "CHECK_1_AUCTION_FEE",
                "passed": fee_ok,
                "legal_ref": fee_pol.get("legal_ref") or "Đ.56 46/VBHN-BNNMT",
                "legal_url": fee_pol.get("legal_url") or f"{VBPL_BASE}46%2FVBHN-BNNMT",
                "message": "Chi phí đấu giá hợp lệ (≤ 10% giá khởi điểm)." if fee_ok else "Vượt trần chi phí đấu giá 10%.",
            }
        )

        term_ok = 0 < (doc.thoi_han_thue_nam or 0) <= max_years
        checks.append(
            {
                "code": "CHECK_2_LEASE_TERM",
                "passed": term_ok,
                "legal_ref": lease_pol.get("legal_ref") or "Đ.179 K.3 LĐĐ 31/2024",
                "legal_url": lease_pol.get("legal_url") or f"{VBPL_BASE}31%2F2024%2FQH15",
                "message": f"Thời hạn thuê {doc.thoi_han_thue_nam} năm hợp lệ (≤ {int(max_years)} năm)."
                if term_ok
                else f"Thời hạn thuê vượt trần {int(max_years)} năm.",
            }
        )

        bidders_ok = not (flt(doc.so_nguoi_hop_le) < 2 and doc.ket_qua_phien == "Thanh_Cong")
        checks.append(
            {
                "code": "CHECK_3_MIN_BIDDERS",
                "passed": bidders_ok,
                "legal_ref": "BR-L07 / Luật Đấu giá TS",
                "legal_url": deposit_pol.get("legal_url") or f"{VBPL_BASE}37%2F2024%2FQH15",
                "message": "Đủ ≥ 2 người dự phiên & trả giá hợp lệ hoặc đã chuyển Không thành."
                if bidders_ok
                else "Cấm trao đất khi có < 2 người hợp lệ.",
            }
        )

    elif doctype == "PAAMS Land Violation":
        fine_pol = get_policy("COMMUNE_FINE_CAP_IND") or {}
        land_law_url = (get_policy("MAX_LEASE_YEARS") or {}).get("legal_url") or f"{VBPL_BASE}31%2F2024%2FQH15"
        fine_law_url = fine_pol.get("legal_url") or f"{VBPL_BASE}123%2F2024%2FN%C4%90-CP"

        is_urban = (doc.unit_type or "Xa") != "Xa"
        expected_mult = 2 if (is_urban and doc.nhom_vi_pham in URBAN_DOUBLE_GROUPS) else 1
        expected_subject = 2 if doc.loai_chu_the == "To_Chuc" else 1
        mult_ok = bool(cint(doc.is_force_majeure)) or (
            cint(doc.he_so_dia_ban or 1) == expected_mult and cint(doc.he_so_chu_the or 1) == expected_subject
        )
        checks.append(
            {
                "code": "CHECK_4_URBAN_MULTIPLIER",
                "passed": mult_ok,
                "legal_ref": "73/2026/VBHN (Đ.8, Đ.10, Đ.13)",
                "legal_url": fine_law_url,
                "message": f"Hệ số địa bàn ({doc.he_so_dia_ban}) và hệ số chủ thể ({doc.he_so_chu_the}) khớp địa bàn {doc.unit_type}, nhóm {doc.nhom_vi_pham}, chủ thể {doc.loai_chu_the}."
                if mult_ok
                else f"Sai hệ số: địa bàn phải là {expected_mult} (chỉ ×2 tại Phường/Đặc khu cho Đ.8, Đ.10, Đ.13), chủ thể phải là {expected_subject} (Tổ chức ×2, K.2 Đ.5).",
            }
        )

        cap_ind = float(get_value("COMMUNE_FINE_CAP_IND", default=250000000.0))
        cap_org = float(get_value("COMMUNE_FINE_CAP_ORG", default=500000000.0))
        cap = cap_org if doc.loai_chu_the == "To_Chuc" else cap_ind
        # CHECK_5: trần theo loại chủ thể (vợ chồng chung QSDĐ gom như 1 cá nhân; tổ chức 500tr) phải khớp thẩm quyền
        spouse_ok = bool(cint(doc.is_force_majeure)) or (
            (doc.tham_quyen == "Escalate_To_Provincial_Chairman") == (flt(doc.muc_phat_de_xuat) > cap)
        )
        checks.append(
            {
                "code": "CHECK_5_SPOUSE_AS_INDIVIDUAL",
                "passed": spouse_ok,
                "legal_ref": "BR-L15",
                "legal_url": fine_law_url,
                "message": "Áp dụng trần cá nhân (250tr) cho Cá nhân / Vợ chồng chung QSDĐ; trần 500tr cho Tổ chức; thẩm quyền khớp mức phạt."
                if spouse_ok
                else "Thẩm quyền xử phạt không khớp trần theo loại chủ thể (250tr cá nhân/vợ chồng, 500tr tổ chức).",
            }
        )

        exceeds_cap = flt(doc.muc_phat_de_xuat) > cap
        escalation_ok = (not exceeds_cap) or (doc.tham_quyen == "Escalate_To_Provincial_Chairman")
        force_majeure_ok = not (doc.is_force_majeure and (doc.da_chuyen_thu_hoi_d81 or (doc.muc_phat_de_xuat or 0) > 0))
        d24_ok = not (
            doc.nhom_vi_pham == "Bo_Hoang_D24"
            and doc.da_chuyen_thu_hoi_d81
            and (not doc.ngay_het_han_60_ngay or getdate(nowdate()) <= getdate(doc.ngay_het_han_60_ngay))
        )
        ch6_ok = escalation_ok and force_majeure_ok and d24_ok
        checks.append(
            {
                "code": "CHECK_6_CAP_AND_SAFEGUARDS",
                "passed": ch6_ok,
                "legal_ref": "BR-L15 & BR-L16 (K.7, K.9 Đ.81)",
                "legal_url": land_law_url,
                "message": "Thẩm quyền cấp xã/chuyển tỉnh, ngoại lệ bất khả kháng và mốc 60 ngày Đ.24 đều hợp lệ."
                if ch6_ok
                else "Vi phạm chốt chặn thẩm quyền 250tr/500tr, bất khả kháng hoặc mốc 60 ngày Đ.24.",
            }
        )

    all_passed = all(c["passed"] for c in checks)
    result = {
        "doctype": doctype,
        "name": name,
        "all_passed": all_passed,
        "checks": checks,
    }
    record_footprint(
        operation_type="Compliance_Precheck",
        status="Success" if all_passed else "Refused",
        source="Rule_Engine",
        target_doctype=doctype,
        target_name=name,
        model="paams-compliance-6-gates-v1",
        latency_ms=int((time.monotonic() - start) * 1000),
        masked_input={"doctype": doctype, "name": name},
        output=result,
        summary=f"Tiền kiểm {doctype} {name}: {'Đạt' if all_passed else 'Chặn'} ({len(checks)} chốt).",
    )
    return result
