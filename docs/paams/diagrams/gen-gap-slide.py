"""Generate slide versions (1920x1080, 16:9) of the 3 gap mapping images.
Usage: python3 gen-gap-slide.py && ./render.sh src/gap-slide-D1.html ../img/04b-gap-D1-slide.png 1920 ...
Content is the condensed version of docs/paams/04-06 and _dac-ta-chung.md section 3."""
from pathlib import Path

FIT = {"config": ("Cấu hình", "fit-config"), "extend": ("Mở rộng", "fit-extend"),
       "build": ("Xây mới", "fit-build"), "fit": ("Dùng ngay", "fit-fit")}

DATA = {
 "D1": dict(fig="Hình 4b", title="Gap D1 · Quỹ đất công ích 5% với ERPNext",
   takeaway="ERPNext không có nghiệp vụ đất. Xây DocType mới trên nền Frappe, tận dụng Workflow, Scheduler, File. D1.5 pháp lý là mở rộng.",
   rows=[
    ("D1.1", "Hồ sơ thửa đất", False, ["Location", "File", "Version"], ["PAAMS Land Parcel"], ["build"]),
    ("D1.2", "Biến động hiện trạng", False, ["Version"], ["PAAMS Land Status Change"], ["extend"]),
    ("D1.3", "Hợp đồng cho thuê", False, ["Workflow duyệt ký", "Print Format"], ["PAAMS Land Lease", "Rent Schedule"], ["build"]),
    ("D1.4", "Rà soát hạn hợp đồng", True, ["Scheduler", "ToDo", "Notification Log"], ["PAAMS Review Task", "job quét 90/60/30"], ["extend"]),
    ("D1.5", "Xử lý pháp lý (mở rộng)", False, ["Workflow", "Geolocation", "Scheduler"], ["Land Auction", "Violation, Recovery", "Legal Policy"], ["build"]),
   ],
   note="Không dùng <b>Contract</b> của ERPNext: job hằng ngày tự đổi trạng thái hợp đồng, trái quy tắc rà soát."),
 "D2": dict(fig="Hình 5b", title="Gap D2 · Tài sản công với ERPNext",
   takeaway="Module Assets của ERPNext là lõi. Chỉ thêm Custom Field, hook và vài DocType nhỏ.",
   rows=[
    ("D2.1", "Hồ sơ hạ tầng", False, ["Asset", "Asset Category"], ["Custom Field", "Condition Assessment"], ["config", "extend"]),
    ("D2.2", "Thiết bị, dụng cụ", False, ["Asset", "Asset Movement"], ["serial_no duy nhất", "Tem QR"], ["config", "extend"]),
    ("D2.3", "Kế hoạch bảo trì", False, ["Asset Maintenance", "Maintenance Log"], ["Chi phí, dời lịch", "Workflow duyệt"], ["config", "extend"]),
    ("D2.4", "Rà soát lịch bảo trì", True, ["Scheduler", "Maintenance Log"], ["PAAMS Review Task", "job quét ≤15 ngày"], ["extend"]),
    ("D2.5", "Báo sự cố (mở rộng)", False, ["Asset Repair"], ["PAAMS Incident"], ["extend"]),
   ],
   note="Không dùng khấu hao và bút toán của Asset: đề bài không yêu cầu hạch toán."),
 "D3": dict(fig="Hình 6b", title="Gap D3 · Chức năng dùng chung với ERPNext",
   takeaway="Hạ tầng Frappe có sẵn. Rà soát định kỳ và AI Agent phải xây mới.",
   rows=[
    ("D3.1", "Rà soát tài sản định kỳ", True, ["Scheduler"], ["Inventory Campaign"], ["build"]),
    ("D3.2", "AI Agent nhắc việc", False, ["RQ long", "Email Template"], ["AI Gateway", "AI Digest"], ["build"]),
    ("D3.3", "Hộp thư, việc cần xử lý", False, ["Notification Log", "ToDo"], ["Workspace"], ["config"]),
    ("D3.4", "Tài liệu số hóa", False, ["File (private, hash)"], ["PAAMS Document"], ["extend"]),
    ("D3.5", "Theo dõi, phê duyệt", False, ["Dashboard", "Workflow"], ["4 Script Report"], ["config"]),
    ("D3.6", "Quản trị hệ thống", False, ["Role", "User Permission"], ["PAAMS Settings", "Log chống xóa"], ["extend"]),
    ("D3.7", "Hỏi đáp RAG (mở rộng)", False, [], ["pgvector RAG"], ["build"]),
   ],
   note="Không dùng Stock Reconciliation (chỉ cho hàng tồn kho) và Auto Repeat (không gom danh mục) cho rà soát định kỳ."),
}

ORDER = ["fit", "config", "extend", "build"]


def chips(items, cls):
    if not items:
        return '<span class="none">Không có</span>'
    return "".join(f'<span class="{cls}">{i}</span>' for i in items)


def page(key, d):
    counts = {k: 0 for k in ORDER}
    for r in d["rows"]:
        counts[max(r[5], key=ORDER.index)] += 1
    n = len(d["rows"])
    bar = "".join(
        f'<div class="seg {FIT[k][1]}" style="flex:{counts[k]}">{counts[k]} {FIT[k][0]}</div>'
        for k in ORDER if counts[k])
    rows = "".join(f'''
      <div class="row{' core' if core else ''}">
        <div class="grp"><span class="c">{code}</span>{'<span class="star">★</span>' if core else ''}<div class="g">{name}</div></div>
        <div class="have">{chips(have, "chip")}</div>
        <div class="arrow">→</div>
        <div class="new">{chips(new, "chip-new")}</div>
        <div class="lvl">{"".join(f'<span class="fit {FIT[f][1]}">{FIT[f][0]}</span>' for f in fits)}</div>
      </div>''' for code, name, core, have, new, fits in d["rows"])
    rowh = min(165, int(690 / n) - 10)
    return f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{d["fig"]}</title>
<link rel="stylesheet" href="../aws-ds.css"><style>
.canvas{{width:1920px;height:1080px;padding:48px 64px;display:flex;flex-direction:column}}
.title{{font-size:42px}} .subtitle{{font-size:22px;color:var(--ink)}}
.header{{margin-bottom:22px}} .badge{{font-size:16px;padding:6px 12px}}
.bar{{display:flex;height:44px;margin-bottom:18px}}
.seg{{display:grid;place-items:center;color:#fff;font-weight:700;font-size:18px;border-right:2px solid #fff}}
.colhead{{display:grid;grid-template-columns:420px 1fr 50px 1fr 300px;gap:16px;font-size:16px;font-weight:700;color:var(--ink-2);text-transform:uppercase;letter-spacing:.5px;padding:0 20px 8px}}
.rows{{flex:1;display:flex;flex-direction:column;gap:10px}}
.row{{display:grid;grid-template-columns:420px 1fr 50px 1fr 300px;gap:16px;align-items:center;height:{rowh}px;padding:0 20px;border:1.5px solid #D5DBDB;border-left:8px solid var(--ink);background:#fff}}
.row.core{{border-left-color:var(--orange);background:#FFF7E8;border-color:var(--orange)}}
.grp .c{{font-weight:700;font-size:20px;color:var(--ink-2);margin-right:8px}} .grp .star{{color:var(--orange);font-size:22px}}
.grp .g{{font-size:25px;font-weight:700;margin-top:2px}}
.chip,.chip-new{{display:inline-block;font-size:19px;padding:5px 12px;margin:4px 8px 4px 0;border-radius:3px;font-family:"SF Mono",Menlo,monospace}}
.chip{{background:#EEF1F4;border:1px solid #C6CDD5}}
.chip-new{{background:#fff;border:2px solid var(--security);color:#B0122B;font-weight:700;font-family:Arial,sans-serif}}
.none{{font-size:19px;color:var(--ink-3);font-style:italic}}
.arrow{{font-size:30px;color:var(--ink-3);text-align:center}}
.lvl .fit{{font-size:18px;padding:6px 12px;margin:3px 6px 3px 0}}
.foot{{display:flex;justify-content:space-between;align-items:center;margin-top:16px;font-size:17px;color:var(--ink-2)}}
.foot .note{{max-width:1150px}} .foot .lg span.fit{{font-size:14px;margin-left:6px}}
.src{{font-size:13px;color:var(--ink-3);margin-top:8px}}
</style></head><body><div class="canvas">
<div class="header"><div><div class="title">{d["title"]}</div><div class="subtitle">{d["takeaway"]}</div></div><span class="badge">{d["fig"]}</span></div>
<div class="bar">{bar}</div>
<div class="colhead"><div>Nhóm chức năng ({n})</div><div>ERPNext / Frappe có sẵn</div><div></div><div>Phải làm mới (app paams)</div><div>Mức đáp ứng</div></div>
<div class="rows">{rows}</div>
<div class="foot"><div class="note">{d["note"]}</div><div class="lg"><span class="star" style="color:var(--orange)">★</span> cốt lõi{"".join(f'<span class="fit {FIT[k][1]}">{FIT[k][0]}</span>' for k in ORDER)}</div></div>
<div class="src">Bản rút gọn cho slide. Chi tiết: docs/paams/0{ {"D1":4,"D2":5,"D3":6}[key] }-gap-{key}-erpnext.md · Frappe/ERPNext version-15</div>
</div><script src="../measure.js"></script></body></html>'''


if __name__ == "__main__":
    src = Path(__file__).parent / "src"
    for k, d in DATA.items():
        (src / f"gap-slide-{k}.html").write_text(page(k, d), encoding="utf-8")
        print("wrote", src / f"gap-slide-{k}.html")
