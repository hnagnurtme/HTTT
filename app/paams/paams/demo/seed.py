"""
Realistic, idempotent demo seeder for 2 địa phương mẫu (Đà Nẵng, 2026):
  - nam-phuoc.localhost  -> xã Nam Phước
  - duy-xuyen.localhost  -> xã Duy Xuyên

Quy mô (so_thua, so_lessees, so_tai_san_muc_tieu, he_so_gia_dat, so_qd_*) lấy từ demo/data/<site>.json, mặc định
60 thửa / 30 người thuê / 50 tài sản, để hai site khác nhau về số lượng chứ không chỉ khác tên thôn.
Dữ liệu địa danh nằm ở demo/data/<site>.json (cờ verified=false: [CẦN KIỂM]).
Họ tên, CCCD, SĐT, diện tích, giá trị tài sản là dữ liệu GIẢ sinh ngẫu nhiên
với seed cố định, chạy lại cho cùng kết quả.

Run (trong container backend, một lần cho mỗi site; `bench execute` không import được module này):
  printf 'import paams.demo.seed as s\ns.run()\n' | bench --site nam-phuoc.localhost console
  printf 'import paams.demo.seed as s\ns.run()\n' | bench --site duy-xuyen.localhost console
"""

import io
import json
import math
import os
import random
import unicodedata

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

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
N_PARCELS = 60
N_LESSEES = 30
N_EQUIPMENT_TARGET_TOTAL_ASSETS = 50
USER_PASSWORD = "paams_user_123"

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

HO = ["Nguyễn", "Trần", "Lê", "Phạm", "Huỳnh", "Phan", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lương", "Trương", "Đoàn", "Lâm", "Châu", "Tăng", "Hoàng"]
DEM_NAM = ["Văn", "Minh", "Quốc", "Đức", "Hữu", "Thanh", "Ngọc", "Xuân", "Công", "Viết"]
DEM_NU = ["Thị", "Thị Mỹ", "Thị Kim", "Thị Thu", "Thị Bích", "Thị Ngọc", "Thị Hồng"]
TEN_NAM = ["Hùng", "Tuấn", "Nam", "Sơn", "Long", "Dũng", "Phúc", "Khải", "Thành", "Bảo", "Hải", "Lộc", "Tân", "Vinh", "Quý"]
TEN_NU = ["Lan", "Hoa", "Mai", "Thu", "Hạnh", "Ngọc", "Kim", "Phượng", "Yến", "Liên", "Tuyết", "Loan", "Hương", "Trinh", "Nhung"]
PHONE_PREFIX = ["090", "091", "093", "094", "097", "098", "035", "036", "038", "077", "078", "083"]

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


def _make_contract_image_bytes(title: str, subtitle: str, ubnd_ascii: str = "UBND") -> bytes:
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
    draw.text((80, 310), f"Co quan cho thue: {ubnd_ascii} (Chinh quyen 2 cap)", fill=(60, 60, 60))
    draw.text((80, 350), "Hinh thuc: Tra tien thue dat hang nam nop NSNN cap xa", fill=(60, 60, 60))
    draw.ellipse([(610, 390), (760, 490)], outline=(190, 35, 35), width=3)
    draw.text((630, 430), ubnd_ascii[:16], fill=(190, 35, 35))
    draw.text((648, 450), "DA KY SO", fill=(190, 35, 35))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()




def load_cfg(site_key: str | None = None) -> dict:
    """Load per-site config. site_key = 'nam-phuoc' | 'duy-xuyen'; default from current site."""
    if not site_key:
        current = (frappe.local.site or "").split(".")[0]
        site_key = current
    path = os.path.join(DATA_DIR, site_key.replace("-", "_") + ".json")
    with open(path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    cfg["thon_loc"] = [f"Thôn {t}" for t in cfg["thon"]]
    cfg["root_loc"] = cfg["ten_ubnd"]
    cfg["ascii_ubnd"] = _ascii(cfg["ten_ubnd"]).upper()
    cfg["domain"] = cfg["key"]
    return cfg


def _ascii(text: str) -> str:
    text = text.replace("đ", "d").replace("Đ", "D")
    return "".join(c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn")


def _jitter_ring(rng, x0, y0, x1, y1, amt):
    """Irregular 8-vertex polygon around a rectangle (closed ring, WGS84 lon/lat)."""
    w, h = x1 - x0, y1 - y0
    pts = [
        (x0, y0), ((x0 + x1) / 2, y0), (x1, y0), (x1, (y0 + y1) / 2),
        (x1, y1), ((x0 + x1) / 2, y1), (x0, y1), (x0, (y0 + y1) / 2),
    ]
    ring = [[round(x + rng.uniform(-amt, amt) * w, 6), round(y + rng.uniform(-amt, amt) * h, 6)] for x, y in pts]
    ring.append(ring[0])
    return ring


def _feature(ring, props):
    return json.dumps(
        {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": props, "geometry": {"type": "Polygon", "coordinates": [ring]}}]},
        ensure_ascii=False,
    )


class Geo:
    """Deterministic irregular layout: xã bbox -> thôn cells -> parcel quads."""

    def __init__(self, cfg: dict):
        self.rng = random.Random(f"{cfg['key']}-geo")
        n = len(cfg["thon_loc"])
        self.cols = math.ceil(math.sqrt(n * 1.25))
        self.rows = math.ceil(n / self.cols)
        self.cw, self.ch = 0.0125, 0.0105
        c = cfg["center"]
        self.lon0 = c["lon"] - self.cols * self.cw / 2
        self.lat0 = c["lat"] - self.rows * self.ch / 2
        self.cfg = cfg
        self.cells: dict[str, tuple] = {}
        for i, name in enumerate(cfg["thon_loc"]):
            r, col = divmod(i, self.cols)
            x0 = self.lon0 + col * self.cw + 0.0003
            y0 = self.lat0 + r * self.ch + 0.0003
            self.cells[name] = (x0, y0, x0 + self.cw - 0.0006, y0 + self.ch - 0.0006)
        self.slots: dict[str, int] = {}

    def root(self):
        c = self.cfg["center"]
        x0, y0 = self.lon0, self.lat0
        x1, y1 = self.lon0 + self.cols * self.cw, self.lat0 + self.rows * self.ch
        ring = _jitter_ring(random.Random(f"{self.cfg['key']}-root"), x0, y0, x1, y1, 0.01)
        return c["lat"], c["lon"], _feature(ring, {"location": self.cfg["root_loc"]})

    def thon(self, name):
        x0, y0, x1, y1 = self.cells[name]
        ring = _jitter_ring(random.Random(f"{self.cfg['key']}-{name}"), x0, y0, x1, y1, 0.04)
        return round((y0 + y1) / 2, 6), round((x0 + x1) / 2, 6), _feature(ring, {"location": name})

    def parcel(self, loc, to_bd, so_thua):
        slot = self.slots.get(loc, 0)
        self.slots[loc] = slot + 1
        x0, y0, x1, y1 = self.cells[loc]
        cols = 3
        cw, ch = (x1 - x0) / cols, (y1 - y0) / 3
        col, row = slot % cols, (slot // cols) % 3
        px0, py0 = x0 + col * cw + cw * 0.08, y0 + row * ch + ch * 0.08
        px1, py1 = px0 + cw * 0.84, py0 + ch * 0.84
        ring = _jitter_ring(self.rng, px0, py0, px1, py1, 0.09)
        return _feature(ring, {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})


def gen_people(cfg: dict, n: int):
    rng = random.Random(f"{cfg['key']}-people")
    used, out = set(), []
    for i in range(n):
        female = rng.random() < 0.45
        ho = rng.choice(HO)
        dem = rng.choice(DEM_NU if female else DEM_NAM)
        ten = rng.choice(TEN_NU if female else TEN_NAM)
        ho_ten = f"{ho} {dem} {ten}"
        if ho_ten in used:
            ho_ten += f" ({i})"
        used.add(ho_ten)
        year = rng.randint(1958, 1999)
        prov = rng.choices(["049", "048"], weights=[7, 3])[0]
        cccd = f"{prov}{1 if female else 0}{year % 100:02d}{rng.randint(0, 999999):06d}"
        sdt = rng.choice(PHONE_PREFIX) + f"{rng.randint(0, 9999999):07d}"
        thon = rng.choice(cfg["thon_loc"])
        spouse = ""
        if rng.random() < 0.3:
            spouse = f"{prov}{0 if female else 1}{(year + rng.randint(-4, 4)) % 100:02d}{rng.randint(0, 999999):06d}"
        diachi = f"{thon}, Xã {cfg['ten_xa']}, TP Đà Nẵng"
        out.append((ho_ten, cccd, sdt, diachi, thon, spouse))
    return out


def gen_infra(cfg: dict):
    """Real/sample public works: configured ones + a Nhà văn hóa for first K thôn."""
    rng = random.Random(f"{cfg['key']}-infra")
    specs = []
    for c in cfg["cong_trinh"]:
        specs.append((c["ten"], c["loai"], f"Thôn {c['thon']}", c["dien_tich"], c["phong"], c["nam"], c["xuong_cap"], c["gia"]))
    conds = ["Tốt", "Tốt", "Xuống cấp nhẹ", "Xuống cấp nhẹ", "Xuống cấp nghiêm trọng"]
    for t in cfg["thon"][: cfg["so_thon_co_nha_van_hoa"]]:
        year = rng.randint(2008, 2023)
        area = rng.choice([180, 220, 260, 300, 340])
        specs.append((f"Nhà văn hóa Thôn {t}", "Nhà văn hóa", f"Thôn {t}", area, rng.randint(2, 5), year, rng.choice(conds), rng.randrange(1200, 2600, 50) * 1_000_000))
    return specs


def _ensure_users(cfg: dict):
    from paams.paams_core.setup.install import ensure_roles_and_permissions

    ensure_roles_and_permissions()
    leaf = cfg["thon_loc"]
    n = len(leaf)
    domain = cfg["domain"]
    users = [
        (f"diachinh@{domain}.local", "Cán bộ Địa chính", ["PAAMS Land Officer", "Desk User"], leaf[: n // 2]),
        (f"csvc@{domain}.local", "Cán bộ CSVC", ["PAAMS Asset Officer", "Desk User"], leaf[n // 3 :]),
        (f"lanhdao@{domain}.local", f"Chủ tịch UBND Xã {cfg['ten_xa']}", ["PAAMS Leader", "Desk User"], []),
        (f"quantri@{domain}.local", "Quản trị viên PAAMS", ["PAAMS Admin", "System Manager"], []),
    ]
    for email, name, roles, locs in users:
        if not frappe.db.exists("User", email):
            frappe.get_doc(
                {
                    "doctype": "User", "email": email, "first_name": name, "enabled": 1,
                    "send_welcome_email": 0, "new_password": USER_PASSWORD,
                    "roles": [{"role": r} for r in roles if frappe.db.exists("Role", r)],
                }
            ).insert(ignore_permissions=True)
        for loc in locs:
            if not frappe.db.exists("User Permission", {"user": email, "allow": "Location", "for_value": loc}):
                frappe.get_doc({"doctype": "User Permission", "user": email, "allow": "Location", "for_value": loc}).insert(ignore_permissions=True)
    return f"csvc@{domain}.local"


def _ensure_ai_user(cfg: dict):
    email = f"paams-ai@{cfg['domain']}.local"
    if not frappe.db.exists("User", email):
        frappe.get_doc(
            {
                "doctype": "User", "email": email, "first_name": "PAAMS AI Agent", "enabled": 1,
                "send_welcome_email": 0, "new_password": "paams_ai_readonly_123",
                "roles": [{"role": "PAAMS AI"}],
            }
        ).insert(ignore_permissions=True)


def _ensure_company(cfg: dict) -> str:
    """Create Company through ERPNext setup wizard if the fresh site has none (same as sprint0_spike)."""
    name = cfg["ten_ubnd"]
    if not frappe.db.exists("Company", name):
        from erpnext.setup.setup_wizard.setup_wizard import setup_complete

        setup_complete(
            frappe._dict(
                {
                    "country": "Vietnam", "currency": "VND", "company_name": name,
                    "company_abbr": cfg["abbr"], "chart_of_accounts": "Standard", "domain": "Services",
                    "fy_start_date": "2026-01-01", "fy_end_date": "2026-12-31",
                    "bank_account": f"Kho bac Nha nuoc {_ascii(cfg['ten_xa'])}", "language": "en",
                }
            )
        )
        frappe.db.commit()
    return name

def _ensure_company_and_asset_masters(cfg: dict, csvc_email: str):
    company = _ensure_company(cfg)
    fixed_asset_acct = frappe.db.get_value(
        "Account",
        {"company": company, "account_type": "Fixed Asset", "is_group": 0},
        "name",
    )
    if not fixed_asset_acct:
        parent_asset = frappe.db.get_value("Account", {"company": company, "root_type": "Asset", "is_group": 1}, "name")
        fixed_asset_acct = frappe.get_doc(
            {
                "doctype": "Account", "account_name": "Tai San Co Dinh Cong", "parent_account": parent_asset,
                "company": company, "account_type": "Fixed Asset", "is_group": 0,
            }
        ).insert(ignore_permissions=True).name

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

    team_name = f"Tổ bảo trì hạ tầng Xã {cfg['ten_xa']}"
    if not frappe.db.exists("Asset Maintenance Team", team_name):
        frappe.get_doc(
            {
                "doctype": "Asset Maintenance Team",
                "maintenance_team_name": team_name,
                "company": company,
                "maintenance_manager": csvc_email,
                "maintenance_team_members": [
                    {
                        "team_member": csvc_email,
                        "maintenance_role": "PAAMS Asset Officer",
                    }
                ],
            }
        ).insert(ignore_permissions=True)

    return company, cat_to_item, team_name


def _seed_sample_policy_version():
    """P2-10: một phiên bản Legal Policy có hiệu lực từ 2027-03-01 để minh họa versioning (idempotent).

    Giá trị giữ nguyên bằng bản 2026 nên không đổi hành vi nghiệp vụ; đây là DỮ LIỆU MẪU, không phải quy định
    thật [CẦN KIỂM] khi có văn bản sửa đổi chính thức."""
    code = "MAX_AUCTION_FEE_PCT"
    if frappe.db.exists("PAAMS Legal Policy", {"policy_code": code, "effective_from": "2027-03-01"}):
        return
    current = frappe.db.get_value(
        "PAAMS Legal Policy", {"policy_code": code, "effective_from": "2026-01-01"}, ["value", "data_type"], as_dict=True
    )
    if not current:
        return
    frappe.get_doc(
        {
            "doctype": "PAAMS Legal Policy",
            "policy_code": code,
            "value": current.value,
            "data_type": current.data_type,
            "legal_ref": "MẪU minh họa phiên bản có hiệu lực từ 01/03/2027 (không phải văn bản pháp luật) [CẦN KIỂM]",
            "effective_from": "2027-03-01",
            "is_active": 1,
        }
    ).insert(ignore_permissions=True)


def run(site_key: str | None = None):
    """Idempotently seed a full, realistic dataset for the current site's xã across all 4 phases."""
    cfg = load_cfg(site_key)
    frappe.set_user("Administrator")
    today = nowdate()
    geo = Geo(cfg)
    leaf_locs = cfg["thon_loc"]
    INFRA = gen_infra(cfg)

    # 1. Locations, users, Company & Asset masters
    lat, lon, geojson_str = geo.root()
    specs = [(cfg["root_loc"], 1, None, lat, lon, geojson_str)]
    for t in leaf_locs:
        la, lo, gj = geo.thon(t)
        specs.append((t, 0, cfg["root_loc"], la, lo, gj))
    for name, is_group, parent, la, lo, gj in specs:
        if not frappe.db.exists("Location", name):
            frappe.get_doc(
                {
                    "doctype": "Location", "location_name": name, "is_group": is_group,
                    "parent_location": parent, "latitude": la, "longitude": lo, "location": gj,
                }
            ).insert(ignore_permissions=True)

    csvc_email = _ensure_users(cfg)
    _ensure_ai_user(cfg)
    company, cat_to_item, team_name = _ensure_company_and_asset_masters(cfg, csvc_email)

    ascii_ubnd = cfg["ascii_ubnd"]
    slug = cfg["key"]
    contract_img_url = _ensure_sample_private_file(
        f"hop-dong-dat-5-{slug}-mau.png",
        _make_contract_image_bytes(
            f"Ben thue: Ho gia dinh ca nhan tai {ascii_ubnd}",
            "Thoi han thue <= 10 nam | Chu ky CPI 05 nam (ND 103/2024)",
            ascii_ubnd,
        ),
    )
    contract_pdf_url = _ensure_sample_private_file(
        f"ban-scan-hop-dong-{slug}-2026.txt",
        f"{ascii_ubnd} - BAN SCAN HOP DONG THUE DAT CONG ICH 5% NAM 2026 (LUU PRIVATE + SHA-256).\n".encode("utf-8"),
    )

    # 2. Seed PAAMS Lessees
    lessees_data = gen_people(cfg, int(cfg.get("so_lessees", N_LESSEES)))
    lessees: list[str] = []
    for ho_ten, cccd, sdt, dia_chi, loc, spouse in lessees_data:
        existing = frappe.db.get_value("PAAMS Lessee", {"cccd": cccd}, "name")
        if existing:
            lessees.append(existing)
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "PAAMS Lessee", "ho_ten": ho_ten, "cccd": cccd, "sdt": sdt,
                    "dia_chi_thuong_tru": dia_chi, "dia_ban": loc, "is_local_individual": 1, "spouse_cccd": spouse,
                }
            ).insert(ignore_permissions=True)
            lessees.append(doc.name)

    # 3. Seed PAAMS Land Parcels across all thôn (irregular sizes, polygons inside thôn cells)
    prng = random.Random(f"{cfg['key']}-parcels")
    land_types = ["Đất trồng lúa", "Đất nông nghiệp khác", "Đất nuôi trồng thủy sản"]
    land_weights = [6, 3, 1]
    parcels: list[str] = []
    n_thon = len(leaf_locs)
    n_parcels = int(cfg.get("so_thua", N_PARCELS))
    for idx in range(1, n_parcels + 1):
        to_bd = f"{prng.randint(1, 38):02d}"
        so_thua = f"{prng.randint(12, 489)}"
        loc = leaf_locs[(idx - 1) % n_thon]
        loai = prng.choices(land_types, weights=land_weights)[0]
        area = int(prng.lognormvariate(6.9, 0.55))  # lệch phải: nhiều thửa nhỏ ~1.000 m²
        area = max(250, min(area, 9000))
        parcel_geo = geo.parcel(loc, to_bd, so_thua)
        existing = frappe.db.exists("PAAMS Land Parcel", {"to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc})
        if existing:
            parcels.append(existing)
            continue
        p = frappe.get_doc(
            {
                "doctype": "PAAMS Land Parcel", "to_ban_do": to_bd, "so_thua": so_thua, "dia_ban": loc,
                "unit_type": "Phuong" if idx == 38 else "Xa", "dien_tich": area, "loai_dat": loai,
                "is_rice_land": 1 if loai == "Đất trồng lúa" else 0,
                "legal_status": "Origin_Unverified" if idx in (34, 35, 36) else "Active_5Percent_Fund",
                "geolocation": parcel_geo,
            }
        ).insert(ignore_permissions=True)
        parcels.append(p.name)
    assert len(parcels) == n_parcels, "parcel (to_ban_do, so_thua, dia_ban) collision; change seed"

    # Make 3 vacant parcels look idle > 120 days for scan_idle_land
    for idle_p in parcels[26:29]:
        frappe.db.sql(
            'UPDATE "tabPAAMS Land Parcel" SET modified = %s WHERE name = %s',
            (add_days(today, -125), idle_p),
        )

    conv_thon = frappe.db.get_value("PAAMS Land Parcel", parcels[39], "dia_ban")
    conv_name = f"{conv_thon.replace('Thôn', 'Nhà văn hóa Thôn', 1)} (Chuyển đổi đất 5%)"
    # 4. Seed 6 PAAMS Land Status Changes (including pre-2014, post-2014, expired_unreturned, Asset Conversion)
    status_change_specs = [
        (parcels[33], "Encroached_Pre2014", 0, 0, "Rà soát hồ sơ lịch sử phát hiện hộ dân canh tác trước 01/07/2014."),
        (parcels[34], "Encroached_Pre2014", 0, 0, "Chưa rõ nguồn gốc giao đất trước năm 2014, chuyển tổ xác minh."),
        (parcels[36], "Encroached_Post2014", 0, 0, "Phát hiện lấn chiếm ranh giới sau 01/07/2014 qua kiểm tra thực địa."),
        (parcels[37], "Encroached_Post2014", 0, 0, "Tự ý dựng lán trại sai mục đích trên đất công ích 5%."),
        (parcels[38], "Expired_Unreturned", 0, 0, "Hợp đồng cũ hết hạn nhưng người thuê chưa bàn giao mặt bằng sạch."),
        (parcels[39], "Vacant_Clean", 1, 320, f"Chuyển đổi 320 m² đất công ích xây dựng {conv_name} theo QĐ UBND xã."),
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
                "ten_cong_trinh_moi": conv_name if conv else "",
                "ly_do": reason,
                "bien_ban": contract_pdf_url,
            }
        ).insert(ignore_permissions=True)
        sc.submit()

    # 5. Seed Price Tables & K Factors (Phase 2)
    # Bảng giá theo loại đất; Hệ số K theo (địa bàn, loại đất, năm) để phiên đấu giá chọn đúng cái khớp thửa (P2-1).
    seed_year = int(str(today)[:4])
    price_tables = {}
    for loai, gia in [("Đất trồng lúa", 65000), ("Đất nông nghiệp khác", 55000), ("Đất nuôi trồng thủy sản", 72000)]:
        gia = round(gia * float(cfg.get("he_so_gia_dat", 1.0)), -2)
        existing = frappe.db.get_value(
            "PAAMS Land Price Table", {"loai_dat": loai, "effective_from": f"{seed_year}-01-01"}, "name"
        )
        if existing:
            price_tables[loai] = existing
        else:
            pt = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Price Table",
                    "tinh_thanh": "TP Đà Nẵng",
                    "khu_vuc_vi_tri": "Khu vực nông thôn - Vị trí 1",
                    "loai_dat": loai,
                    "don_gia_m2": gia,
                    "effective_from": f"{seed_year}-01-01",
                    "so_quyet_dinh": cfg.get("so_qd_bang_gia", "NQ-2026/HĐND-ĐN"),
                }
            ).insert(ignore_permissions=True)
            price_tables[loai] = pt.name

    k_factors = {}
    for idx, loc in enumerate(leaf_locs):
        for loai in land_types:
            existing = frappe.db.get_value(
                "PAAMS Land Price K Factor", {"dia_ban": loc, "nam_ap_dung": seed_year, "loai_dat": loai}, "name"
            )
            if existing:
                k_factors[(loc, loai)] = existing
                continue
            kf = frappe.get_doc(
                {
                    "doctype": "PAAMS Land Price K Factor",
                    "nam_ap_dung": seed_year,
                    "dia_ban": loc,
                    "loai_dat": loai,
                    "he_so_k": round(1.05 + idx * 0.05, 2),
                    "effective_from": f"{seed_year}-01-01",
                    "so_quyet_dinh": cfg.get("so_qd_he_so_k", "QĐ-01/2026/UBND-TP"),
                }
            ).insert(ignore_permissions=True)
            k_factors[(loc, loai)] = kf.name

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
        p_loc, p_loai = frappe.db.get_value("PAAMS Land Parcel", p_name, ["dia_ban", "loai_dat"])
        auc = frappe.get_doc(
            {
                "doctype": "PAAMS Land Auction",
                "thua_dat": p_name,
                "bang_gia": price_tables[p_loai],
                "he_so_k": k_factors[(p_loc, p_loai)],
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

        lessee_info = lessees_data[i % len(lessees_data)]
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

    # 9. Seed Module 2: infrastructure assets + equipment (≈ N_EQUIPMENT_TARGET_TOTAL_ASSETS total)
    infra_assets = []
    for name, cat, loc, floor_area, rooms, year, cond, val in INFRA:
        existing = frappe.db.get_value("Asset", {"asset_name": name}, "name")
        if existing:
            infra_assets.append(existing)
            continue
        a = frappe.get_doc(
            {
                "doctype": "Asset", "asset_name": name, "company": company, "item_code": cat_to_item[cat],
                "asset_category": cat, "location": loc, "is_existing_asset": 1, "calculate_depreciation": 0,
                "gross_purchase_amount": val, "purchase_date": f"{year}-01-15", "available_for_use_date": f"{year}-02-01",
                "paams_loai": "Cong_trinh",
                "paams_loai_cong_trinh": "Trường học" if "Trường" in cat else cat,
                "paams_dien_tich_san": floor_area, "paams_so_phong": rooms, "paams_nam_su_dung": year,
                "paams_muc_xuong_cap": cond,
            }
        ).insert(ignore_permissions=True)
        a.submit()
        infra_assets.append(a.name)

    # Công trình hình thành từ chuyển đổi đất 5% (BR-L13): Asset do Land Status Change tự sinh, bổ sung thông số
    conv_asset = frappe.db.get_value("Asset", {"paams_source_land_parcel": parcels[39]}, "name")
    if conv_asset:
        frappe.db.set_value(
            "Asset", conv_asset,
            {"gross_purchase_amount": 2_200_000_000, "paams_so_phong": 4, "paams_muc_xuong_cap": "Tốt", "paams_nam_su_dung": 2026},
        )
        infra_assets.append(conv_asset)

    equip_types = [
        ("Máy tính bộ Dell OptiPlex", "Máy tính", 14500000),
        ("Máy in Laser HP 107w", "Máy in", 3800000),
        ("Máy chiếu Epson EB-X51", "Máy chiếu", 12500000),
        ("Bộ bàn ghế tiếp công dân", "Bàn ghế", 6500000),
        ("Bộ âm thanh hội trường", "Âm thanh", 24000000),
    ]
    erng = random.Random(f"{cfg['key']}-equip")
    n_equip = max(10, int(cfg.get("so_tai_san_muc_tieu", N_EQUIPMENT_TARGET_TOTAL_ASSETS)) - len(infra_assets))
    equip_assets = []
    for idx in range(1, n_equip + 1):
        base_name, cat, val = equip_types[(idx - 1) % len(equip_types)]
        serial = f"PAAMS-{cfg['abbr']}-2026-{idx:03d}"
        existing = frappe.db.get_value("Asset", {"paams_serial_no": serial}, "name")
        if existing:
            equip_assets.append(existing)
            continue
        loc = erng.choice(leaf_locs)
        year = erng.choice([2019, 2021, 2022, 2023, 2024])
        a = frappe.get_doc(
            {
                "doctype": "Asset", "asset_name": f"{base_name} #{idx:02d}", "company": company,
                "item_code": cat_to_item[cat], "asset_category": cat, "location": loc, "is_existing_asset": 1,
                "calculate_depreciation": 0, "gross_purchase_amount": round(val * erng.uniform(0.8, 1.15), -3),
                "purchase_date": f"{year}-03-10", "available_for_use_date": f"{year}-03-15",
                "paams_loai": "Thiet_bi", "paams_nam_su_dung": year, "paams_serial_no": serial,
                "paams_tinh_trang_su_dung": "Hư hỏng" if idx % 11 == 7 else "Đang sử dụng",
            }
        ).insert(ignore_permissions=True)
        a.submit()
        equip_assets.append(a.name)

    # 10. Condition Assessments, 6 Maintenance Plans + Logs, 4 Incidents
    for idx, asset_name in enumerate(infra_assets):
        cond = frappe.db.get_value("Asset", asset_name, "paams_muc_xuong_cap") or "Tốt"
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
            due_offset = [-8, 5, 12, -3, 10, 25][idx % 6]
            am = frappe.get_doc(
                {
                    "doctype": "Asset Maintenance",
                    "asset_name": asset_name,
                    "company": company,
                    "maintenance_team": team_name,
                    "paams_chi_phi_du_kien": 75000000 if idx % 5 in (0, 3) else 18000000,
                    "asset_maintenance_tasks": [
                        {
                            "maintenance_task": f"Bảo trì định kỳ mái & hệ thống điện {frappe.db.get_value('Asset', asset_name, 'asset_name')}",
                            "maintenance_type": "Preventive Maintenance",
                            "maintenance_status": "Planned",
                            "periodicity": "Half-yearly",
                            "start_date": add_days(today, due_offset - 180),
                            "end_date": add_days(today, 365),
                            "next_due_date": add_days(today, due_offset),
                            "assign_to": csvc_email,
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
        (infra_assets[4], "Cao", "Can_Sua", "Mái tôn hội trường nhà văn hóa bị tốc 20m² sau gió lốc."),
        (infra_assets[5], "Trung_Binh", "Cho_Xac_Minh", "Tường nhà văn hóa nứt chân móng sau mùa mưa lũ."),
        (infra_assets[6], "Thap", "Khong_Can_Sua", "Hệ thống đèn hội trường chập chờn, đã thay bóng."),
        (infra_assets[3], "Cao", "Can_Sua", f"Hệ thống cấp nước {frappe.db.get_value('Asset', infra_assets[3], 'asset_name')} rò rỉ nghiêm trọng."),
        (equip_assets[2], "Trung_Binh", "Cho_Xac_Minh", "Máy chiếu hội trường mờ hình, nghi hỏng bóng đèn."),
        (equip_assets[9], "Thap", "Khong_Can_Sua", "Bàn ghế tiếp công dân lỏng ốc, đã siết lại."),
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
        so_hieu = f"TL-UBND-{cfg['abbr']}-2026-{idx:02d}"
        if not frappe.db.exists("PAAMS Document", {"so_hieu": so_hieu}):
            frappe.get_doc(
                {
                    "doctype": "PAAMS Document",
                    "loai_tai_lieu": ["Quyet_Dinh", "Hop_Dong", "Bien_Ban", "Phuong_An"][idx % 4],
                    "so_hieu": so_hieu,
                    "ngay_ban_hanh": add_days(today, -idx * 5),
                    "dia_ban": leaf_locs[(idx - 1) % n_thon],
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
                    location=leaf_locs[0],
                )

    search_chunks(query="thời hạn cho thuê đất công ích 5 phần trăm tối đa 10 năm", location=leaf_locs[0], min_score=0.1)
    search_chunks(query="mức phạt nhân đôi tại phường cho điều 8 10 13 và trần 250 triệu", location=leaf_locs[0], min_score=0.1)
    search_chunks(query="nội dung không tồn tại CCCD 048090001234 SĐT 0912345678", location=leaf_locs[0], min_score=0.99)

    for u in (f"diachinh@{cfg['domain']}.local", csvc_email, f"lanhdao@{cfg['domain']}.local"):
        if frappe.db.exists("User", u):
            generate_digest_for_user(u, today=today)

    # 14. Immutable Audit Log milestone
    if not frappe.db.exists("PAAMS Audit Log", {"action": f"DEMO_SEED_{cfg['abbr']}"}):
        frappe.get_doc(
            {
                "doctype": "PAAMS Audit Log",
                "actor": "Administrator",
                "action": f"DEMO_SEED_{cfg['abbr']}",
                "details": (
                    f"Seeded full {cfg['ten_ubnd']} dataset: {len(parcels)} parcels, {len(lessees)} lessees, "
                    f"{len(leases)} leases, {len(auctions)} auctions, {len(infra_assets)} infra, {len(equip_assets)} equipment."
                ),
            }
        ).insert(ignore_permissions=True)

    _seed_sample_policy_version()
    frappe.db.commit()

    # Kho tri thức pháp lý (RAG): không nạp thì chatbot từ chối mọi câu hỏi pháp lý
    try:
        from paams.ai.rag import ingest_legal_corpus

        rag = ingest_legal_corpus()
        frappe.db.commit()
        print(f"[RAG] {rag}")
    except Exception as exc:  # gateway/embedding lỗi không được làm hỏng seed
        print(f"[RAG] bỏ qua nạp kho pháp lý: {type(exc).__name__}: {exc}")

    print(
        f"[FULL DEMO SEED OK] Parcels={len(parcels)}, Lessees={len(lessees)}, Leases={len(leases)}, "
        f"Auctions={len(auctions)}, Infra={len(infra_assets)}, Equipment={len(equip_assets)}"
    )
