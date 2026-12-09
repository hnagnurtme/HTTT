"""
Comprehensive, realistic, idempotent demo data seeder for UBND Xã A (xa-a.localhost).
Covers 100% of PAAMS DocTypes across Phase 1, Phase 2, Phase 3, and Phase 4.

Run inside backend container:
  bench --site xa-a.localhost execute paams.demo.seed.run
"""

import io
import json
import frappe
from frappe.utils import add_days, nowdate
from PIL import Image, ImageDraw
from paams.ai.compliance import run_precheck
from paams.ai.digest import generate_digest_for_user
from paams.ai.rag import index_document, search_chunks
from paams.paams_core.integrity import verify_documents_integrity
from paams.review.tasks import (
    open_periodic_campaign,
    scan_cpi_milestone,
    scan_idle_land,
    scan_lease_expiry,
    scan_maintenance_due,
)

LOCATIONS = [
    ("UBND Xa A", 1, None),
    ("Thon 1", 0, "UBND Xa A"),
    ("Thon 2", 0, "UBND Xa A"),
    ("Thon 3", 0, "UBND Xa A"),
    ("Thon 4", 0, "UBND Xa A"),
]

# Base anchor (Hòa Vang, Đà Nẵng) for demo cadastral polygons (WGS84 lon, lat)
_BASE_LON = 108.1280
_BASE_LAT = 16.0160


def _make_rect_geojson(lon_min: float, lat_min: float, lon_max: float, lat_max: float, props: dict | None = None) -> str:
    ring = [
        [round(lon_min, 6), round(lat_min, 6)],
        [round(lon_max, 6), round(lat_min, 6)],
        [round(lon_max, 6), round(lat_max, 6)],
        [round(lon_min, 6), round(lat_max, 6)],
        [round(lon_min, 6), round(lat_min, 6)],
    ]
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": props or {},
                    "geometry": {"type": "Polygon", "coordinates": [ring]},
                }
            ],
        },
        ensure_ascii=False,
    )


def _location_geo_spec(name: str) -> tuple[float, float, str]:
    quadrants = {
        "UBND Xa A": (0.0, 0.0, 0.0120, 0.0080),
        "Thon 1": (0.0004, 0.0042, 0.0058, 0.0076),
        "Thon 2": (0.0062, 0.0042, 0.0116, 0.0076),
        "Thon 3": (0.0004, 0.0004, 0.0058, 0.0038),
        "Thon 4": (0.0062, 0.0004, 0.0116, 0.0038),
    }
    dx0, dy0, dx1, dy1 = quadrants.get(name, (0.0, 0.0, 0.004, 0.004))
    lon0, lat0 = _BASE_LON + dx0, _BASE_LAT + dy0
    lon1, lat1 = _BASE_LON + dx1, _BASE_LAT + dy1
    return (
        round((lat0 + lat1) / 2, 6),
        round((lon0 + lon1) / 2, 6),
        _make_rect_geojson(lon0, lat0, lon1, lat1, {"location": name}),
    )


def _parcel_geojson(loc: str, slot_in_loc: int, to_bd: str, so_thua: str) -> str:
    origins = {
        "Thon 1": (_BASE_LON + 0.0007, _BASE_LAT + 0.0045),
        "Thon 2": (_BASE_LON + 0.0065, _BASE_LAT + 0.0045),
        "Thon 3": (_BASE_LON + 0.0007, _BASE_LAT + 0.0007),
        "Thon 4": (_BASE_LON + 0.0065, _BASE_LAT + 0.0007),
    }
    ox, oy = origins.get(loc, (_BASE_LON + 0.001, _BASE_LAT + 0.001))
    col = slot_in_loc % 5
    row = slot_in_loc // 5
    cell_w = 0.00095
    cell_h = 0.00115
    gap = 0.00012
    lon0 = ox + col * cell_w
    lat0 = oy + row * cell_h
    lon1 = lon0 + cell_w - gap
    lat1 = lat0 + cell_h - gap
    return _make_rect_geojson(lon0, lat0, lon1, lat1, {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})

LESSEES_DATA = [
    ("Nguyễn Văn Hùng", "048078001001", "0905111001", "Thôn 1, Xã A", "Thon 1", "048180001002"),
    ("Trần Thị Lan", "048182001002", "0905111002", "Thôn 1, Xã A", "Thon 1", ""),
    ("Lê Minh Tuấn", "048075001003", "0905111003", "Thôn 2, Xã A", "Thon 2", "048177001004"),
    ("Phạm Thị Hoa", "048185001004", "0905111004", "Thôn 2, Xã A", "Thon 2", ""),
    ("Hoàng Văn Nam", "048080001005", "0905111005", "Thôn 3, Xã A", "Thon 3", ""),
    ("Võ Thị Mai", "048188001006", "0905111006", "Thôn 3, Xã A", "Thon 3", ""),
    ("Đặng Quốc Bảo", "048079001007", "0905111007", "Thôn 4, Xã A", "Thon 4", ""),
    ("Bùi Thị Thu", "048183001008", "0905111008", "Thôn 4, Xã A", "Thon 4", ""),
    ("Đỗ Văn Sơn", "048076001009", "0905111009", "Thôn 1, Xã A", "Thon 1", ""),
    ("Ngô Thị Hạnh", "048181001010", "0905111010", "Thôn 1, Xã A", "Thon 1", ""),
    ("Dương Văn Long", "048084001011", "0905111011", "Thôn 2, Xã A", "Thon 2", ""),
    ("Lý Thị Ngọc", "048187001012", "0905111012", "Thôn 2, Xã A", "Thon 2", ""),
    ("Phan Văn Dũng", "048077001013", "0905111013", "Thôn 3, Xã A", "Thon 3", ""),
    ("Huỳnh Thị Kim", "048186001014", "0905111014", "Thôn 3, Xã A", "Thon 3", ""),
    ("Trịnh Văn Phúc", "048081001015", "0905111015", "Thôn 4, Xã A", "Thon 4", ""),
    ("Mai Thị Tuyết", "048189001016", "0905111016", "Thôn 4, Xã A", "Thon 4", ""),
    ("Lương Văn Thành", "048074001017", "0905111017", "Thôn 1, Xã A", "Thon 1", ""),
    ("Cao Thị Phượng", "048184001018", "0905111018", "Thôn 2, Xã A", "Thon 2", ""),
    ("Tạ Văn Khải", "048083001019", "0905111019", "Thôn 3, Xã A", "Thon 3", ""),
    ("Đinh Thị Yến", "048190001020", "0905111020", "Thôn 4, Xã A", "Thon 4", ""),
]

ASSET_CATEGORIES = [
    ("Nhà văn hóa", "Cong_trinh"),
    ("Trạm y tế", "Cong_trinh"),
    ("Trường mầm non", "Cong_trinh"),
    ("Trường tiểu học", "Cong_trinh"),
    ("Máy tính", "Thiet_bi"),
    ("Máy in", "Thiet_bi"),
    ("Máy chiếu", "Thiet_bi"),
    ("Bàn ghế", "Thiet_bi"),
    ("Âm thanh", "Thiet_bi"),
]

INFRA_SPECS = [
    ("Nhà văn hóa Thôn 1", "Nhà văn hóa", "Thon 1", 280, 3, 2016, "Xuống cấp nghiêm trọng", 1800000000),
    ("Nhà văn hóa Thôn 2", "Nhà văn hóa", "Thon 2", 240, 2, 2019, "Xuống cấp nhẹ", 1500000000),
    ("Nhà văn hóa Thôn 3 (Chuyển đổi đất 5%)", "Nhà văn hóa", "Thon 3", 320, 4, 2024, "Tốt", 2200000000),
    ("Trạm Y tế UBND Xã A", "Trạm y tế", "Thon 3", 450, 10, 2015, "Xuống cấp nghiêm trọng", 3500000000),
    ("Trường Mầm non Xã A", "Trường mầm non", "Thon 1", 620, 12, 2020, "Xuống cấp nhẹ", 4200000000),
    ("Trường Tiểu học Xã A", "Trường tiểu học", "Thon 4", 980, 18, 2018, "Tốt", 6800000000),
]

RAG_SAMPLES = [
    ("QĐ-UBND-2026-01", 1, "Điều 179 Luật Đất đai 31/2024/QH15 quy định thời hạn cho thuê quỹ đất nông nghiệp sử dụng vào mục đích công ích 5 phần trăm tối đa là 10 năm theo hình thức trả tiền thuê đất hằng năm."),
    ("QĐ-UBND-2026-01", 2, "Điều 32 Nghị định 103/2024/NĐ-CP quy định đơn giá thuê đất công ích ổn định theo chu kỳ 05 năm và điều chỉnh theo chỉ số CPI 5 năm vào năm thứ 6, hệ thống nhắc rà soát từ tháng thứ 57."),
    ("QĐ-UBND-2026-02", 1, "Điều 56 Văn bản hợp nhất 46/VBHN-BNNMT quy định chi phí tổ chức đấu giá cho thuê đất công ích không vượt quá 10 phần trăm giá khởi điểm, tiền đặt trước từ 5 đến 20 phần trăm."),
    ("QĐ-UBND-2026-02", 3, "Phiên đấu giá cho thuê đất công ích có dưới 2 người tham gia hợp lệ bắt buộc tuyên bố không thành; nghiêm cấm trao đất cho 1 người duy nhất. Sau 2 lần không thành mở cửa sổ 12 tháng."),
    ("QĐ-UBND-2026-03", 1, "Trường hợp người trúng đấu giá bỏ cọc sẽ bị hủy quyết định công nhận kết quả, tịch thu 100 phần trăm tiền đặt cọc nộp ngân sách xã và bị cấm tham gia đấu giá từ 6 tháng đến 5 năm."),
    ("QĐ-UBND-2026-04", 2, "Nghị định 88/2024/NĐ-CP sửa đổi bởi Nghị định 226/2025/NĐ-CP: khi thu hồi đất công ích 5 phần trăm phải thông báo trước tối thiểu 60 ngày, không bồi thường về đất, chỉ bồi thường chi phí đầu tư vào đất còn lại P = (P1+P2+P3+P4)/T1 * T2."),
    ("QĐ-UBND-2026-05", 1, "Văn bản hợp nhất 73/2026/VBHN-NĐ-BNNMT quy định mức phạt hành chính đất đai tại Phường và Đặc khu đô thị chỉ nhân đôi (x2) với Điều 8, Điều 10 và Điều 13; không nhân đôi với Điều 18 cho thuê lại và Điều 24 bỏ hoang."),
    ("QĐ-UBND-2026-05", 4, "Trần thẩm quyền xử phạt của Chủ tịch UBND cấp xã là 250 triệu đồng đối với cá nhân (vợ chồng chung QSDĐ tính như 1 cá nhân) và 500 triệu đồng đối với tổ chức; vượt trần bắt buộc chuyển Chủ tịch UBND cấp tỉnh."),
    ("QĐ-UBND-2026-06", 2, "Khoản 9 Điều 81 Luật Đất đai 2024 quy định trường hợp bất khả kháng như thiên tai, dịch bệnh được miễn xử phạt và không thu hồi đất do vi phạm; bỏ hoang Điều 24 phải đủ 60 ngày khắc phục mới xem xét thu hồi."),
    ("QĐ-UBND-2026-07", 1, "Văn bản hợp nhất 59/VBHN-BNNMT quy định sử dụng đất chuyên trồng lúa không được hạ thấp mặt bằng quá 20 phần trăm diện tích và độ sâu không quá 120 cm, không làm ảnh hưởng công trình thủy lợi liền kề."),
]


def _ensure_sample_private_file(filename: str, content: bytes) -> str:
    existing = frappe.db.get_value("File", {"file_name": filename, "is_private": 1}, "file_url")
    if existing:
        return existing
    f = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": filename,
            "is_private": 1,
            "content": content,
        }
    ).insert(ignore_permissions=True)
    return f.file_url


def _make_contract_image_bytes(title: str, subtitle: str) -> bytes:
    img = Image.new("RGB", (900, 560), color=(252, 250, 245))
    draw = ImageDraw.Draw(img)
    draw.rectangle([(24, 24), (876, 536)], outline=(160, 110, 60), width=4)
    draw.rectangle([(36, 36), (864, 524)], outline=(210, 190, 165), width=1)
    draw.text((220, 65), "CONG HOA XA HOI CHU NGHIA VIET NAM", fill=(40, 35, 30))
    draw.text((295, 92), "Doc lap - Tu do - Hanh phuc", fill=(80, 70, 60))
    draw.line([(300, 118), (600, 118)], fill=(120, 90, 60), width=2)
    draw.text((200, 155), "HOP DONG THUE DAT CONG ICH (QUY 5%)", fill=(150, 60, 20))
    draw.text((80, 220), title, fill=(30, 30, 30))
    draw.text((80, 260), subtitle, fill=(60, 60, 60))
    draw.text((80, 310), "Co quan cho thue: UBND Xa A (Chinh quyen 2 cap)", fill=(60, 60, 60))
    draw.text((80, 350), "Hinh thuc: Tra tien thue dat hang nam nop NSNN cap xa", fill=(60, 60, 60))
    draw.ellipse([(610, 390), (760, 490)], outline=(190, 35, 35), width=3)
    draw.text((642, 430), "UBND XA A", fill=(190, 35, 35))
    draw.text((648, 450), "DA KY SO", fill=(190, 35, 35))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _ensure_company_and_asset_masters():
    company = frappe.db.get_value("Company", {"name": ["like", "%UBND%"]}, "name") or frappe.db.get_value("Company", {}, "name")
    fixed_asset_acct = frappe.db.get_value(
        "Account",
        {"company": company, "account_type": "Fixed Asset", "is_group": 0},
        "name",
    )
    if not fixed_asset_acct:
        fixed_asset_acct = frappe.db.get_value("Account", {"company": company, "is_group": 0}, "name")

    item_group = frappe.db.get_value("Item Group", {"is_group": 0}, "name") or "All Item Groups"
    uom = "Nos" if frappe.db.exists("UOM", "Nos") else frappe.db.get_value("UOM", {}, "name")

    cat_to_item = {}
    for cat_name, _ in ASSET_CATEGORIES:
        if not frappe.db.exists("Asset Category", cat_name):
            frappe.get_doc(
                {
                    "doctype": "Asset Category",
                    "asset_category_name": cat_name,
                    "accounts": [{"company_name": company, "fixed_asset_account": fixed_asset_acct}],
                }
            ).insert(ignore_permissions=True)

        item_code = f"PAAMS-ITEM-{frappe.scrub(cat_name).upper()}"
        if not frappe.db.exists("Item", item_code):
            frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": item_code,
                    "item_name": f"Tài sản mẫu - {cat_name}",
                    "item_group": item_group,
                    "stock_uom": uom,
                    "is_stock_item": 0,
                    "is_fixed_asset": 1,
                    "asset_category": cat_name,
                }
            ).insert(ignore_permissions=True)
        cat_to_item[cat_name] = item_code

    team_name = "Tổ bảo trì hạ tầng Xã A"
    if not frappe.db.exists("Asset Maintenance Team", team_name):
        frappe.get_doc(
            {
                "doctype": "Asset Maintenance Team",
                "maintenance_team_name": team_name,
                "company": company,
                "maintenance_manager": "csvc@xa-a.local" if frappe.db.exists("User", "csvc@xa-a.local") else "Administrator",
                "maintenance_team_members": [
                    {
                        "team_member": "csvc@xa-a.local" if frappe.db.exists("User", "csvc@xa-a.local") else "Administrator",
                        "maintenance_role": "PAAMS Asset Officer",
                    }
                ],
            }
        ).insert(ignore_permissions=True)

    return company, cat_to_item, team_name


def _ensure_ai_user():
    email = "paams-ai@xa-a.local"
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": "PAAMS AI Agent",
                "enabled": 1,
                "send_welcome_email": 0,
                "new_password": "paams_ai_readonly_123",
                "roles": [{"role": "PAAMS AI"}],
            }
        ).insert(ignore_permissions=True)


def run():
    """Idempotently seed a full, realistic UBND Xã A dataset across all 4 phases."""
    frappe.set_user("Administrator")
    today = nowdate()

    # 1. Locations & AI user & Asset masters
    for name, is_group, parent in LOCATIONS:
        lat, lon, geojson_str = _location_geo_spec(name)
        if not frappe.db.exists("Location", name):
            frappe.get_doc(
                {
                    "doctype": "Location",
                    "location_name": name,
                    "is_group": is_group,
                    "parent_location": parent,
                    "latitude": lat,
                    "longitude": lon,
                    "location": geojson_str,
                }
            ).insert(ignore_permissions=True)
        else:
            existing_geo = frappe.db.get_value("Location", name, "location")
            if not existing_geo:
                frappe.db.set_value(
                    "Location",
                    name,
                    {"latitude": lat, "longitude": lon, "location": geojson_str},
                )

    _ensure_ai_user()
    company, cat_to_item, team_name = _ensure_company_and_asset_masters()

    # Sample private contract image & PDF
    contract_img_url = _ensure_sample_private_file(
        "hop-dong-dat-5-xa-a-mau.png",
        _make_contract_image_bytes(
            "Ben thue: Ho gia dinh ca nhan tai UBND Xa A",
            "Thoi han thue <= 10 nam | Chu ky CPI 05 nam (ND 103/2024)",
        ),
    )
    contract_pdf_url = _ensure_sample_private_file(
        "ban-scan-hop-dong-xa-a-2026.txt",
        b"UBND XA A - BAN SCAN HOP DONG THUE DAT CONG ICH 5% NAM 2026 (LUU PRIVATE + SHA-256).\n",
    )

    # 2. Seed 20 PAAMS Lessees
    lessees: list[str] = []
    for ho_ten, cccd, sdt, dia_chi, loc, spouse in LESSEES_DATA:
        existing = frappe.db.get_value("PAAMS Lessee", {"cccd": cccd}, "name")
        if existing:
            lessees.append(existing)
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "PAAMS Lessee",
                    "ho_ten": ho_ten,
                    "cccd": cccd,
                    "sdt": sdt,
                    "dia_chi_thuong_tru": dia_chi,
                    "dia_ban": loc,
                    "is_local_individual": 1,
                    "spouse_cccd": spouse,
                }
            ).insert(ignore_permissions=True)
            lessees.append(doc.name)

    # 3. Seed 40 PAAMS Land Parcels across 4 hamlets
    leaf_locs = ["Thon 1", "Thon 2", "Thon 3", "Thon 4"]
    land_types = ["Đất trồng lúa", "Đất nông nghiệp khác", "Đất nuôi trồng thủy sản"]
    parcels: list[str] = []
    loc_slot_counter: dict[str, int] = {k: 0 for k in leaf_locs}
    for idx in range(1, 41):
        to_bd = f"{((idx - 1) // 5) + 1:02d}"
        so_thua = f"{100 + idx}"
        loc = leaf_locs[(idx - 1) % 4]
        slot = loc_slot_counter[loc]
        loc_slot_counter[loc] += 1
        loai = land_types[(idx - 1) % 3]
        area = 600 + ((idx * 173) % 3800)
        parcel_geo = _parcel_geojson(loc, slot, to_bd, so_thua)
        existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})
        if existing:
            if not frappe.db.get_value("PAAMS Land Parcel", existing, "geolocation"):
                frappe.db.set_value("PAAMS Land Parcel", existing, "geolocation", parcel_geo)
            parcels.append(existing)
        else:
            p = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Parcel",
                    "to_ban_do": to_bd,
                    "so_thua": so_thua,
                    "dia_ban": loc,
                    "unit_type": "Phuong" if idx == 38 else "Xa",
                    "dien_tich": area,
                    "loai_dat": loai,
                    "is_rice_land": 1 if loai == "Đất trồng lúa" else 0,
                    "legal_status": "Origin_Unverified" if idx in (34, 35, 36) else "Active_5Percent_Fund",
                    "geolocation": parcel_geo,
                }
            ).insert(ignore_permissions=True)
            parcels.append(p.name)

    # Make 3 vacant parcels look idle > 120 days for scan_idle_land
    for idle_p in parcels[26:29]:
        frappe.db.sql(
            'UPDATE "tabPAAMS Land Parcel" SET modified = %s WHERE name = %s',
            (add_days(today, -125), idle_p),
        )

    # 4. Seed 6 PAAMS Land Status Changes (including pre-2014, post-2014, expired_unreturned, Asset Conversion)
    status_change_specs = [
        (parcels[33], "Encroached_Pre2014", 0, 0, "Rà soát hồ sơ lịch sử phát hiện hộ dân canh tác trước 01/07/2014."),
        (parcels[34], "Encroached_Pre2014", 0, 0, "Chưa rõ nguồn gốc giao đất trước năm 2014, chuyển tổ xác minh."),
        (parcels[36], "Encroached_Post2014", 0, 0, "Phát hiện lấn chiếm ranh giới sau 01/07/2014 qua kiểm tra thực địa."),
        (parcels[37], "Encroached_Post2014", 0, 0, "Tự ý dựng lán trại sai mục đích trên đất công ích 5%."),
        (parcels[38], "Expired_Unreturned", 0, 0, "Hợp đồng cũ hết hạn nhưng người thuê chưa bàn giao mặt bằng sạch."),
        (parcels[39], "Vacant_Clean", 1, 320, "Chuyển đổi 320 m² đất công ích xây dựng Nhà văn hóa Thôn 3 theo QĐ UBND xã."),
    ]
    for p_name, new_st, conv, conv_area, reason in status_change_specs:
        if frappe.db.exists("PAAMS Land Status Change", {"thua_dat": p_name, "docstatus": 1}):
            continue
        sc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Status Change",
                "thua_dat": p_name,
                "ngay_bien_dong": add_days(today, -20),
                "hien_trang_moi": new_st,
                "chuyen_sang_cong_trinh": conv,
                "dien_tich_chuyen_doi": conv_area if conv else 0,
                "ten_cong_trinh_moi": "Nhà văn hóa Thôn 3 (Chuyển đổi đất 5%)" if conv else "",
                "ly_do": reason,
                "bien_ban": contract_pdf_url,
            }
        ).insert(ignore_permissions=True)
        sc.submit()

    # 5. Seed Price Tables & K Factors (Phase 2)
    price_tables = []
    for loai, gia in [("Đất trồng lúa", 65000), ("Đất nông nghiệp khác", 55000), ("Đất nuôi trồng thủy sản", 72000)]:
        existing = frappe.db.get_value("PAAMS Land Price Table", {"loai_dat": loai, "effective_from": "2026-01-01"}, "name")
        if existing:
            price_tables.append(existing)
        else:
            pt = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Price Table",
                    "tinh_thanh": "TP Đà Nẵng",
                    "khu_vuc_vi_tri": "Khu vực nông thôn - Vị trí 1",
                    "loai_dat": loai,
                    "don_gia_m2": gia,
                    "effective_from": "2026-01-01",
                    "so_quyet_dinh": "NQ-2026/HĐND-ĐN",
                }
            ).insert(ignore_permissions=True)
            price_tables.append(pt.name)

    k_factors = []
    for idx, loc in enumerate(leaf_locs):
        existing = frappe.db.get_value("PAAMS Land Price K Factor", {"dia_ban": loc, "nam_ap_dung": 2026}, "name")
        if existing:
            k_factors.append(existing)
        else:
            kf = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Price K Factor",
                    "nam_ap_dung": 2026,
                    "dia_ban": loc,
                    "loai_dat": "Đất trồng lúa",
                    "he_so_k": round(1.05 + idx * 0.05, 2),
                    "effective_from": "2026-01-01",
                    "so_quyet_dinh": "QĐ-01/2026/UBND-TP",
                }
            ).insert(ignore_permissions=True)
            k_factors.append(kf.name)

    # 6. Seed 5 PAAMS Land Auctions (2 Thanh_Cong, 2 Khong_Thanh, 1 Bo_Coc)
    auction_specs = [
        (parcels[25], 12000000, 5, 800000, 10, "Thanh_Cong", 0, [lessees[0], lessees[1]], lessees[0], 14500000),
        (parcels[26], 9500000, 8, 600000, 15, "Thanh_Cong", 0, [lessees[2], lessees[3], lessees[4]], lessees[2], 11200000),
        (parcels[27], 8000000, 5, 500000, 10, "Khong_Thanh", 1, [lessees[5]], None, 0),
        (parcels[28], 7500000, 5, 450000, 10, "Khong_Thanh", 2, [lessees[6]], None, 0),
        (parcels[29], 15000000, 10, 900000, 10, "Bo_Coc", 0, [lessees[19], lessees[7]], lessees[19], 18000000),
    ]
    auctions = []
    for p_name, gkd, term, fee, dep, res, fails, b_list, winner, gtrung in auction_specs:
        existing = frappe.db.get_value("PAAMS Land Auction", {"thua_dat": p_name}, "name")
        if existing:
            auctions.append(existing)
            continue
        auc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": p_name,
                "bang_gia": price_tables[0],
                "he_so_k": k_factors[0],
                "gia_khoi_diem": gkd,
                "thoi_han_thue_nam": term,
                "chi_phi_dau_gia": fee,
                "ty_le_dat_truoc": dep,
                "failed_auction_count": fails,
                "ket_qua_phien": res,
                "ly_do_khong_thanh": "Khong_Co_Nguoi_Hoac_1_Nguoi_DK" if res == "Khong_Thanh" else None,
                "nguoi_trung_dau_gia": winner,
                "gia_trung": gtrung,
                "tien_dat_coc": gkd * (dep / 100.0),
                "bidders": [
                    {
                        "lessee": b,
                        "da_nop_dat_truoc": 1,
                        "so_tien_dat_truoc": gkd * (dep / 100.0),
                        "du_dieu_kien": 1,
                        "du_phien": 1,
                        "gia_tra_cao_nhat": gtrung if b == winner else gkd,
                    }
                    for b in b_list
                ],
            }
        ).insert(ignore_permissions=True)
        run_precheck("PAAMS Land Auction", auc.name)
        auc.submit()
        auctions.append(auc.name)

    # 7. Seed 25 PAAMS Land Leases across all 4 expiry tiers + 3 CPI month-57 leases + 2 closed leases
    # Expiry offsets (days from today)
    lease_offsets = (
        [-40, -25, -14, -5]              # 4 Quá hạn
        + [7, 12, 18, 24, 29]            # 5 Khẩn cấp <= 30
        + [35, 42, 48, 52, 56, 59]       # 6 Cảnh báo 31-60
        + [65, 72, 78, 84, 89]           # 5 Thông báo 61-90
        + [1150, 1280, 1400]             # 3 HĐ dài hạn 8-10 năm đã qua tháng 57 (CPI)
        + [-120, -90]                    # 2 HĐ đã Thanh lý / Hết hạn
    )
    leases = []
    for i, offset in enumerate(lease_offsets):
        p_name = parcels[i]
        existing = frappe.db.get_value("PAAMS Land Lease", {"thua_dat": p_name, "docstatus": 1}, "name")
        if existing:
            leases.append(existing)
            continue

        lessee_info = LESSEES_DATA[i % len(LESSEES_DATA)]
        is_cpi_long = i in (20, 21, 22)
        is_closed = i in (23, 24)
        end_date = add_days(today, offset)
        if is_cpi_long:
            # Started ~59 months ago, 9-year lease -> triggers scan_cpi_milestone (>= 57 months)
            start_date = add_days(today, -1800)
            end_date = add_days(start_date, 365 * 9)
        else:
            start_date = add_days(end_date, -365 * 4)

        price = 4000000 + (i * 350000)
        rent_rows = [
            {
                "ky_thu": "2025",
                "han_nop": "2025-06-30",
                "so_tien_phai_nop": price,
                "trang_thai": "Mien_Giam" if i == 23 else "Da_Nop",
                "so_bien_lai_nsnn": "" if i == 23 else f"BL-NSNN-2025-{100 + i}",
                "rent_exemption_decision_id": "QĐ-MG-2025/UBND-09" if i == 23 else "",
                "ngay_nop": "2025-06-15",
            },
            {
                "ky_thu": "2026",
                "han_nop": add_days(today, -10 if offset < 0 else 45),
                "so_tien_phai_nop": price,
                "trang_thai": "Da_Nop" if is_closed else ("Qua_Han" if offset < 0 else "Chua_Nop"),
                "so_bien_lai_nsnn": f"BL-NSNN-2026-{200 + i}" if is_closed else "",
                "ngay_nop": add_days(today, -30) if is_closed else None,
            },
        ]

        lease = frappe.get_doc(
            {
                "doctype": "PAAMS Land Lease",
                "thua_dat": p_name,
                "ben_thue": lessee_info[0],
                "cccd_ben_thue": lessee_info[1],
                "sdt_ben_thue": lessee_info[2],
                "dia_chi_ben_thue": lessee_info[3],
                "is_local_individual": 1,
                "muc_dich_su_dung": "Nuoi_Trong_TS" if i % 4 == 3 else "San_Xuat_NN",
                "ngay_bat_dau": start_date,
                "ngay_het_han": end_date,
                "gia_thue_nam": price,
                "anh_hop_dong": contract_img_url,
                "ban_scan_hop_dong": contract_pdf_url,
                "rent_schedule": rent_rows,
            }
        )
        # Dữ liệu demo lịch sử: hợp đồng cũ không gắn phiên đấu giá
        lease.flags.skip_auction_link = True
        lease.insert(ignore_permissions=True)
        lease.submit()
        if frappe.db.has_column("PAAMS Land Lease", "workflow_state"):
            target_state = "Thanh lý" if i == 23 else ("Hết hạn" if i == 24 else "Hiệu lực")
            frappe.db.set_value("PAAMS Land Lease", lease.name, "workflow_state", target_state)
            if is_closed:
                p_doc = frappe.get_doc("PAAMS Land Parcel", p_name)
                p_doc.flags.allow_physical_status_change = True
                p_doc.physical_status = "Vacant_Clean"
                p_doc.save(ignore_permissions=True)
        leases.append(lease.name)

    # Seed 2 Lease Handovers for the closed leases
    for closed_lease in leases[23:25]:
        if not frappe.db.exists("PAAMS Lease Handover", {"hop_dong": closed_lease}):
            ho = frappe.get_doc(
                {
                    "doctype": "PAAMS Lease Handover",
                    "hop_dong": closed_lease,
                    "loai_ban_giao": "Thu_Hoi_Mat_Bang_Sach",
                    "ngay_ban_giao": add_days(today, -15),
                    "da_ky_2_ben": 1,
                    "tinh_trang_mat_bang": "Mặt bằng sạch, đúng ranh giới, không phát sinh tranh chấp.",
                    "bien_ban_scan": contract_pdf_url,
                }
            ).insert(ignore_permissions=True)
            ho.submit()

    # 8. Origin Reviews, Rice Inspections, Recoveries (NĐ 88), Violations (Xã vs Phường x2)
    for idx, p_name in enumerate(parcels[33:36]):
        if not frappe.db.exists("PAAMS Land Origin Review", {"thua_dat": p_name}):
            orv = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Origin Review",
                    "thua_dat": p_name,
                    "nguoi_su_dung": lessees[idx],
                    "moc_su_dung_tu": "2011-05-10" if idx < 2 else "2016-08-01",
                    "ket_luan": "Tiep_Tuc_Theo_Doi" if idx == 0 else "Thuoc_Quy_5_Chuyen_Xu_Phat",
                    "ho_so_lich_su": "Sổ mục kê 2005 & biên bản họp khu dân cư xác nhận quá trình sử dụng đất.",
                    "ly_do_ket_luan": "Đang hoàn thiện đối chiếu bản đồ giải thửa trước 01/07/2014 theo CV 3921/QLĐĐ.",
                }
            ).insert(ignore_permissions=True)
            orv.submit()

    insp_specs = [
        (leases[0], parcels[0], 10, 80, "Khong", "Canh tác lúa đúng mục đích, không ảnh hưởng thủy lợi."),
        (leases[1], parcels[1], 26, 145, "Khong", "Hạ thấp mặt bằng vượt 20% và sâu 145cm trên đất chuyên trồng lúa."),
        (leases[2], parcels[2], 0, 0, "Bo_Hoang", "Bỏ hoang không canh tác 14 tháng liên tục."),
    ]
    for l_name, p_name, pct, depth, viol, note in insp_specs:
        if not frappe.db.exists("PAAMS Land Inspection", {"thua_dat": p_name}):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Land Inspection",
                    "hop_dong": l_name,
                    "thua_dat": p_name,
                    "ngay_kiem_tra": add_days(today, -10),
                    "ty_le_ha_mat_bang": pct,
                    "do_sau_cm": depth,
                    "phat_hien_vi_pham": viol,
                    "ghi_chu": note,
                }
            ).insert(ignore_permissions=True)

    if not frappe.db.exists("PAAMS Land Recovery", {"thua_dat": parcels[4]}):
        rec1 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Recovery",
                "thua_dat": parcels[4],
                "hop_dong": leases[4],
                "ngay_thong_bao": add_days(today, -30),
                "ngay_du_kien_thu_hoi": add_days(today, 45),
                "calc_mode": "Has_Vouchers",
                "p1_san_lap": 12000000,
                "p2_cai_tao": 8000000,
                "p3_chong_xoi_mon": 5000000,
                "t1_days": 1460,
                "t2_remaining_days": 520,
                "hoan_tra_tien_thue_tra_truoc": 2500000,
                "boi_thuong_cay_trong_vat_nuoi": 6000000,
            }
        ).insert(ignore_permissions=True)
        rec1.submit()

    if not frappe.db.exists("PAAMS Land Recovery", {"thua_dat": parcels[5]}):
        rec2 = frappe.get_doc(
            {
                "doctype": "PAAMS Land Recovery",
                "thua_dat": parcels[5],
                "hop_dong": leases[5],
                "ngay_thong_bao": add_days(today, -20),
                "ngay_du_kien_thu_hoi": add_days(today, 55),
                "calc_mode": "No_Vouchers_Provincial_Rate",
                "dinh_muc_tinh_ap_dung": 15000000,
                "boi_thuong_cay_trong_vat_nuoi": 4500000,
            }
        ).insert(ignore_permissions=True)
        rec2.submit()

    violation_specs = [
        (parcels[36], "Lan_Chiem_D13", "Ca_Nhan", lessees[8], 0, 25000000, 0),
        (parcels[37], "Sai_Muc_Dich_D8_10", "Vo_Chong_Chung_QSDD", lessees[0], 0, 150000000, 0),  # Phuong x2 = 300tr -> Escalate!
        (parcels[38], "Cho_Thue_Lai_D18", "Ca_Nhan", lessees[9], 0, 35000000, 12000000),
        (parcels[2], "Bo_Hoang_D24", "Ca_Nhan", lessees[2], 1, 20000000, 0),  # Force majeure -> miễn phạt
    ]
    for p_name, grp, subj, target, fm, fine, profit in violation_specs:
        if not frappe.db.exists("PAAMS Land Violation", {"thua_dat": p_name, "nhom_vi_pham": grp}):
            v = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Violation",
                    "thua_dat": p_name,
                    "nhom_vi_pham": grp,
                    "loai_chu_the": subj,
                    "doi_tuong": target,
                    "dien_tich_vi_pham_m2": round(float(frappe.db.get_value("PAAMS Land Parcel", p_name, "dien_tich") or 0) * 0.5, 1),
                    "so_thang_bo_hoang": 14 if grp == "Bo_Hoang_D24" else 0,
                    "is_force_majeure": fm,
                    "ngay_bat_dau_60_ngay_khac_phuc": add_days(today, -15) if grp == "Bo_Hoang_D24" else None,
                    "muc_phat_co_ban": fine,
                    "so_loi_bat_hop_phap": profit,
                    "bien_ban_vphc": contract_pdf_url,
                }
            ).insert(ignore_permissions=True)
            run_precheck("PAAMS Land Violation", v.name)
            if v.tham_quyen == "Escalate_To_Provincial_Chairman":
                # Vượt trần cấp xã: giữ Draft, chuyển hồ sơ lên Chủ tịch UBND tỉnh (BR-L15)
                frappe.db.set_value("PAAMS Land Violation", v.name, "trang_thai_chap_hanh", "Chuyen_Tinh")
            else:
                v.submit()

    # 9. Seed Module 2: 6 Infrastructure Assets + 30 Equipment Assets
    infra_assets = []
    for name, cat, loc, floor_area, rooms, year, cond, val in INFRA_SPECS:
        existing = frappe.db.get_value("Asset", {"asset_name": name}, "name")
        if existing:
            infra_assets.append(existing)
            continue
        a = frappe.get_doc(
            {
                "doctype": "Asset",
                "asset_name": name,
                "company": company,
                "item_code": cat_to_item[cat],
                "asset_category": cat,
                "location": loc,
                "is_existing_asset": 1,
                "calculate_depreciation": 0,
                "gross_purchase_amount": val,
                "purchase_date": f"{year}-01-15",
                "available_for_use_date": f"{year}-02-01",
                "paams_loai": "Cong_trinh",
                "paams_loai_cong_trinh": "Trường học" if "Trường" in cat else cat,
                "paams_dien_tich_san": floor_area,
                "paams_so_phong": rooms,
                "paams_nam_su_dung": year,
                "paams_muc_xuong_cap": cond,
                "paams_source_land_parcel": parcels[39] if "Thôn 3" in name else None,
            }
        ).insert(ignore_permissions=True)
        a.submit()
        infra_assets.append(a.name)

    equip_types = [
        ("Máy tính bộ Dell OptiPlex", "Máy tính", 14500000),
        ("Máy in Laser HP 107w", "Máy in", 3800000),
        ("Máy chiếu Epson EB-X51", "Máy chiếu", 12500000),
        ("Bộ bàn ghế tiếp công dân", "Bàn ghế", 6500000),
        ("Bộ âm thanh hội trường", "Âm thanh", 24000000),
    ]
    equip_assets = []
    for idx in range(1, 31):
        base_name, cat, val = equip_types[(idx - 1) % len(equip_types)]
        serial = f"PAAMS-XA-2026-{idx:03d}"
        existing = frappe.db.get_value("Asset", {"paams_serial_no": serial}, "name")
        if existing:
            equip_assets.append(existing)
            continue
        loc = leaf_locs[(idx - 1) % 4]
        a = frappe.get_doc(
            {
                "doctype": "Asset",
                "asset_name": f"{base_name} #{idx:02d}",
                "company": company,
                "item_code": cat_to_item[cat],
                "asset_category": cat,
                "location": loc,
                "is_existing_asset": 1,
                "calculate_depreciation": 0,
                "gross_purchase_amount": val,
                "purchase_date": "2024-03-10",
                "available_for_use_date": "2024-03-15",
                "paams_loai": "Thiet_bi",
                "paams_nam_su_dung": 2024,
                "paams_serial_no": serial,
                "paams_tinh_trang_su_dung": "Hư hỏng" if idx in (7, 19) else "Đang sử dụng",
            }
        ).insert(ignore_permissions=True)
        a.submit()
        equip_assets.append(a.name)

    # 10. Condition Assessments, 6 Maintenance Plans + Logs, 4 Incidents
    for idx, asset_name in enumerate(infra_assets):
        cond = INFRA_SPECS[idx][6]
        if not frappe.db.exists("PAAMS Condition Assessment", {"asset": asset_name}):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Condition Assessment",
                    "asset": asset_name,
                    "ngay_danh_gia": add_days(today, -12 + idx),
                    "muc_xuong_cap": cond,
                    "ghi_chu": f"Đánh giá định kỳ quý IV/2026: tình trạng {cond}.",
                }
            ).insert(ignore_permissions=True)

        if not frappe.db.exists("Asset Maintenance", {"asset_name": asset_name}):
            due_offset = [-8, 5, 12, -3, 10, 25][idx]
            am = frappe.get_doc(
                {
                    "doctype": "Asset Maintenance",
                    "asset_name": asset_name,
                    "company": company,
                    "maintenance_team": team_name,
                    "paams_chi_phi_du_kien": 75000000 if idx in (0, 3) else 18000000,
                    "asset_maintenance_tasks": [
                        {
                            "maintenance_task": f"Bảo trì định kỳ mái & hệ thống điện {INFRA_SPECS[idx][0]}",
                            "maintenance_type": "Preventive Maintenance",
                            "maintenance_status": "Planned",
                            "periodicity": "Half-yearly",
                            "start_date": add_days(today, due_offset - 180),
                            "end_date": add_days(today, 365),
                            "next_due_date": add_days(today, due_offset),
                            "assign_to": "csvc@xa-a.local" if frappe.db.exists("User", "csvc@xa-a.local") else "Administrator",
                        }
                    ],
                }
            ).insert(ignore_permissions=True)
            # Ensure due_date on auto-generated Maintenance Log matches our demo offsets
            log_name = frappe.db.get_value("Asset Maintenance Log", {"asset_maintenance": am.name}, "name")
            if log_name:
                frappe.db.set_value(
                    "Asset Maintenance Log",
                    log_name,
                    {
                        "due_date": add_days(today, due_offset),
                        "paams_chi_phi": 15000000 if due_offset > 15 else 0,
                    },
                )

    incident_specs = [
        (infra_assets[0], "Cao", "Can_Sua", "Mái tôn hội trường Nhà văn hóa Thôn 1 bị tốc 20m² sau gió lốc."),
        (infra_assets[3], "Cao", "Can_Sua", "Hệ thống cấp nước Trạm y tế Xã A rò rỉ nghiêm trọng."),
        (equip_assets[6], "Trung_Binh", "Cho_Xac_Minh", "Máy in Laser phòng một cửa báo lỗi kẹt giấy liên tục."),
        (equip_assets[18], "Thap", "Khong_Can_Sua", "Loa micro hết pin, đã thay pin hoạt động bình thường."),
    ]
    for asset_name, urg, concl, desc in incident_specs:
        if not frappe.db.exists("PAAMS Incident", {"asset": asset_name, "mo_ta": desc}):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Incident",
                    "asset": asset_name,
                    "muc_khan": urg,
                    "ket_luan": concl,
                    "mo_ta": desc,
                }
            ).insert(ignore_permissions=True)

    # 11. Run all 5 automated Review Engine scanners
    scan_lease_expiry(today=today)
    scan_maintenance_due(today=today)
    scan_cpi_milestone(today=today)
    scan_idle_land(today=today)
    campaigns = open_periodic_campaign(today="2026-12-15")

    # Mark ~60% of items in the first campaign as checked (Khop / Sai_Lech / Khong_Tim_Thay)
    for camp_name in campaigns[:2]:
        camp = frappe.get_doc("PAAMS Inventory Campaign", camp_name)
        for idx, row in enumerate(camp.inventory_items):
            if idx % 5 == 0:
                row.ket_qua = "Sai_Lech"
                row.ghi_chu = "Sai lệch ranh giới / hiện trạng thực tế cần đối chiếu"
            elif idx % 7 == 0:
                row.ket_qua = "Khong_Tim_Thay"
                row.ghi_chu = "Chưa tìm thấy tem tài sản tại vị trí bàn giao"
            elif idx % 3 != 0:
                row.ket_qua = "Khop"
                row.qr_confirmed = 1 if row.loai_tai_san == "Asset" else 0
        camp.save(ignore_permissions=True)

    # 12. Seed 8 PAAMS Documents (real private files + SHA-256) & verify integrity
    for idx in range(1, 9):
        so_hieu = f"TL-UBND-XA-A-2026-{idx:02d}"
        if not frappe.db.exists("PAAMS Document", {"so_hieu": so_hieu}):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Document",
                    "loai_tai_lieu": ["Quyet_Dinh", "Hop_Dong", "Bien_Ban", "Phuong_An"][idx % 4],
                    "so_hieu": so_hieu,
                    "ngay_ban_hanh": add_days(today, -idx * 5),
                    "dia_ban": leaf_locs[(idx - 1) % 4],
                    "file": contract_img_url if idx % 2 == 0 else contract_pdf_url,
                    "lien_ket": [
                        {"loai_ho_so": "PAAMS Land Parcel", "ho_so": parcels[idx - 1]},
                        {"loai_ho_so": "PAAMS Land Lease", "ho_so": leases[idx - 1]},
                    ],
                }
            ).insert(ignore_permissions=True)
    verify_documents_integrity()

    # 13. Seed 10 pgvector RAG chunks & execute RAG searches + AI Digests (auto-generates AI Footprints)
    existing_chunks = frappe.db.sql("SELECT COUNT(*) FROM paams_chunk;")[0][0]
    if existing_chunks < len(RAG_SAMPLES):
        first_doc = frappe.db.get_value("PAAMS Document", {}, "name")
        if first_doc:
            for _, page_no, text in RAG_SAMPLES:
                index_document(
                    source_doctype="PAAMS Document",
                    source_name=first_doc,
                    text=text,
                    page=page_no,
                    location="Thon 1",
                )

    search_chunks(query="thời hạn cho thuê đất công ích 5 phần trăm tối đa 10 năm", location="Thon 1", min_score=0.1)
    search_chunks(query="mức phạt nhân đôi tại phường cho điều 8 10 13 và trần 250 triệu", location="Thon 1", min_score=0.1)
    search_chunks(query="nội dung không tồn tại CCCD 048090001234 SĐT 0912345678", location="Thon 1", min_score=0.99)

    for u in ("diachinh@xa-a.local", "csvc@xa-a.local", "lanhdao@xa-a.local"):
        if frappe.db.exists("User", u):
            generate_digest_for_user(u, today=today)

    # 14. Immutable Audit Log milestone
    if not frappe.db.exists("PAAMS Audit Log", {"action": "FULL_XA_A_DEMO_SEED"}):
        frappe.get_doc(
            {
                "doctype": "PAAMS Audit Log",
                "actor": "Administrator",
                "action": "FULL_XA_A_DEMO_SEED",
                "details": (
                    f"Seeded full UBND Xa A dataset: {len(parcels)} parcels, {len(lessees)} lessees, "
                    f"{len(leases)} leases, {len(auctions)} auctions, {len(infra_assets)} infra, {len(equip_assets)} equipment."
                ),
            }
        ).insert(ignore_permissions=True)

    frappe.db.commit()
    print(
        f"[FULL DEMO SEED OK] Parcels={len(parcels)}, Lessees={len(lessees)}, Leases={len(leases)}, "
        f"Auctions={len(auctions)}, Infra={len(infra_assets)}, Equipment={len(equip_assets)}"
    )
