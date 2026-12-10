"""Generate slide versions (1800x1013, 16:9; header sizes identical to the decomposition figures) of the 3 gap mapping images.
Usage: python3 gen-gap-slide.py && ./render.sh src/gap-slide-D1.html ../img/04b-gap-D1-slide.png 1800 ...

Palette is limited to the colours of the decomposition figures (01-03):
ink #232F3E, greys, group-head orange bar, core orange + #FFF7E8, dashed grey for extensions.
The three columns (Tận dụng / Điều chỉnh / Làm mới) carry the meaning; chip weight
goes from light (reuse) to solid ink (new build), so no extra colour is needed.
Content is the condensed version of docs/paams/04-06."""
from pathlib import Path

# row: (code, name, core, ext, reuse, adjust, new)
DATA = {
 "D1": dict(fig="Hình 4b", title="D1 Quỹ đất công ích 5%: ERPNext dùng được gì",
   takeaway="ERPNext không có nghiệp vụ đất. Phần lõi phải làm mới, chỉ tận dụng nền Frappe.",
   rows=[
    ("D1.1", "Hồ sơ thửa đất", False, False, ["Location", "File", "Version"], [], ["Thửa đất"]),
    ("D1.2", "Biến động hiện trạng", False, False, ["Version"], [], ["Phiếu biến động"]),
    ("D1.3", "Hợp đồng cho thuê", False, False, [], ["Workflow duyệt ký"], ["Hợp đồng thuê", "Lịch thu tiền"]),
    ("D1.4", "Rà soát hạn hợp đồng", True, False, ["Scheduler", "ToDo", "Notification Log"], [], ["Việc rà soát", "Job quét 90/60/30"]),
    ("D1.5", "Xử lý pháp lý (mở rộng)", False, True, ["Geolocation", "Scheduler"], [], ["Đấu giá", "Vi phạm, thu hồi", "Bảng giá đất"]),
   ],
   note="Không dùng Contract của ERPNext: nó tự đổi trạng thái hợp đồng, trái quy tắc chỉ cán bộ mới được đổi."),
 "D2": dict(fig="Hình 5b", title="D2 Tài sản công: ERPNext dùng được gì",
   takeaway="Module Assets của ERPNext là lõi. Chủ yếu tận dụng và điều chỉnh, làm mới rất ít.",
   rows=[
    ("D2.1", "Hồ sơ hạ tầng", False, False, ["Asset", "Asset Category"], ["Thêm field công trình"], ["Phiếu đánh giá xuống cấp"]),
    ("D2.2", "Thiết bị, dụng cụ", False, False, ["Asset", "Asset Movement"], ["Số serial duy nhất", "Phòng ban điều chuyển"], ["Mã QR"]),
    ("D2.3", "Kế hoạch bảo trì", False, False, ["Asset Maintenance", "Maintenance Log"], ["Workflow duyệt", "Chi phí, lý do dời"], []),
    ("D2.4", "Rà soát lịch bảo trì", True, False, ["Scheduler", "ToDo"], [], ["Job quét ≤ 15 ngày"]),
    ("D2.5", "Báo sự cố (mở rộng)", False, True, ["Maintenance Log"], [], ["Phiếu sự cố"]),
   ],
   note="Không dùng khấu hao và bút toán của Asset: đề bài không yêu cầu hạch toán."),
 "D3": dict(fig="Hình 6b", title="D3 Chức năng dùng chung: ERPNext dùng được gì",
   takeaway="Hạ tầng Frappe có sẵn gần đủ. Rà soát định kỳ và AI Agent phải làm mới.",
   rows=[
    ("D3.1", "Rà soát tài sản định kỳ", True, False, ["Scheduler", "ToDo"], [], ["Đợt rà soát", "Báo cáo đợt"]),
    ("D3.2", "AI Agent nhắc việc", False, False, ["Hàng đợi RQ"], [], ["AI Gateway", "Nhật ký AI", "Mẫu dự phòng"]),
    ("D3.3", "Hộp thư, việc cần xử lý", False, False, ["Notification Log", "ToDo"], [], ["Màn hình việc cần làm"]),
    ("D3.4", "Tài liệu số hóa", False, False, ["File (riêng tư)"], [], ["Hồ sơ tài liệu", "Kiểm tra mã băm"]),
    ("D3.5", "Theo dõi, phê duyệt", False, False, ["Workspace"], ["Workflow phê duyệt"], ["Dashboard React", "6 API báo cáo"]),
    ("D3.6", "Quản trị hệ thống", False, False, ["User", "Role"], ["Quyền theo địa bàn"], ["Nhật ký chống xóa"]),
    ("D3.7", "Hỏi đáp tài liệu (mở rộng)", False, True, [], [], ["RAG trên pgvector"]),
   ],
   note="Không dùng Stock Reconciliation và Auto Repeat: không gom được danh mục đất và tài sản theo kỳ."),
}

COLS = [("Tận dụng", "dùng nguyên", "c-reuse"), ("Điều chỉnh", "cấu hình, thêm field", "c-adjust"),
        ("Làm mới", "app paams", "c-new")]


def cell(items, cls):
    if not items:
        return '<span class="none">—</span>'
    return "".join(f'<span class="chip {cls}">{i}</span>' for i in items)


def page(d):
    n = len(d["rows"])
    rowh = min(150, int(720 / n) - 12)
    head = "".join(f'<div class="ch"><b>{t}</b><span>{s}</span></div>' for t, s, _ in COLS)
    rows = ""
    for code, name, core, ext, *cells in d["rows"]:
        cls = "grp" + (" core" if core else "") + (" ext" if ext else "")
        star = ' <span class="star">★</span>' if core else ""
        cs = "".join(f'<div class="cell">{cell(items, c[2])}</div>' for items, c in zip(cells, COLS))
        rows += f'<div class="row"><div class="{cls}"><div><span class="code">{code}</span>{name}{star}</div></div>{cs}</div>'
    return f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{d["fig"]}</title>
<link rel="stylesheet" href="../aws-ds.css"><style>
.canvas{{width:1800px;height:1013px;padding:36px 48px 28px;display:flex;flex-direction:column}}
.grid{{display:grid;grid-template-columns:430px 1fr 1fr 1fr;column-gap:18px}}
.colhead{{margin-bottom:14px}}
.ch{{background:var(--ink);color:#fff;padding:12px 18px;display:flex;align-items:baseline;gap:10px}}
.ch b{{font-size:22px}} .ch span{{font-size:16px;color:#C9CFD6}}
.colhead .blank{{}}
.rows{{flex:1;display:flex;flex-direction:column;gap:12px}}
.row{{display:grid;grid-template-columns:430px 1fr 1fr 1fr;column-gap:18px;height:{rowh}px}}
.grp{{border:2px solid var(--ink);border-top:6px solid var(--compute);background:#fff;padding:0 18px;display:flex;align-items:center;font-size:22px;font-weight:700;line-height:1.25}}
.grp .code{{margin-right:10px}}
.grp.core{{border-color:var(--orange);border-top-color:var(--orange);background:#FFF7E8}}
.grp.ext{{border-style:dashed;border-top-style:dashed;border-top-color:var(--ink-3);background:#FAFAFA;color:var(--ink-2)}}
.star{{color:var(--orange);margin-left:8px}}
.cell{{border-bottom:1.5px solid #D5DBDB;display:flex;flex-wrap:wrap;align-content:center;gap:8px 10px;padding:0 4px}}
.chip{{font-size:20px;padding:6px 14px;border:1.5px solid var(--ink);line-height:1.2}}
.c-reuse{{border-color:var(--ink-3);color:var(--ink-2);background:#fff}}
.c-adjust{{background:#fff;color:var(--ink);font-weight:700}}
.c-new{{background:var(--ink);color:#fff;font-weight:700}}
.none{{font-size:24px;color:#C2C8CF}}
.foot{{margin-top:20px;padding-top:14px;border-top:1px solid #D5DBDB;font-size:17px;color:var(--ink-2);display:flex;justify-content:space-between;gap:24px}}
.foot .lg{{white-space:nowrap}}
</style></head><body><div class="canvas">
<div class="header"><div><div class="title">{d["title"]}</div><div class="subtitle">{d["takeaway"]}</div></div><span class="badge">{d["fig"]} · Mapping gap ERPNext</span></div>
<div class="grid colhead"><div class="blank"></div>{head}</div>
<div class="rows">{rows}</div>
<div class="foot"><div>{d["note"]}</div><div class="lg"><span class="star" style="margin:0">★</span> cốt lõi · khung nét đứt: mở rộng</div></div>
</div><script src="../measure.js"></script></body></html>'''


if __name__ == "__main__":
    src = Path(__file__).parent / "src"
    for k, d in DATA.items():
        (src / f"gap-slide-{k}.html").write_text(page(d), encoding="utf-8")
        print("wrote", src / f"gap-slide-{k}.html")
