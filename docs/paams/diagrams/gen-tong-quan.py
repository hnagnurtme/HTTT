"""Generate two slide figures (1800x1013, 16:9, same header as the gap slides 04b-06b):
  src/00-kien-truc-nghiep-vu.html  -> img/00-kien-truc-nghiep-vu.png  (business architecture: D1, D2, D3 in one figure)
  src/06c-tong-hop-gap.html        -> img/06c-tong-hop-gap.png        (gap totals across D1-D3)
Gap counts are read from gen-gap-slide.py DATA, so they always match figures 4b-6b.
Usage: python3 gen-tong-quan.py && ./render.sh src/00-kien-truc-nghiep-vu.html ../img/00-kien-truc-nghiep-vu.png 1800
                                   ./render.sh src/06c-tong-hop-gap.html ../img/06c-tong-hop-gap.png 1800"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("gap", HERE / "gen-gap-slide.py")
gap = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gap)

HEAD = '''<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="../aws-ds.css"><style>
.canvas{{width:1800px;height:1013px;padding:36px 48px 28px;display:flex;flex-direction:column}}
.star{{color:var(--orange);margin-left:6px}}
.foot{{margin-top:auto;padding-top:14px;border-top:1px solid #D5DBDB;font-size:16px;color:var(--ink-2);display:flex;justify-content:space-between;gap:24px}}
.foot .lg{{white-space:nowrap}}
{css}
</style></head><body><div class="canvas">
<div class="header"><div><div class="title">{title}</div><div class="subtitle">{sub}</div></div><span class="badge">{badge}</span></div>
'''
TAIL = '</div><script src="../measure.js"></script></body></html>'

# ---------------------------------------------------------------- Figure 0
# Overview only: D1, D2 on top, both connect down to shared D3. Same card language as figures 1-3.
# Group lists live in figures 1-3; the review flow lives in figure 3 and doc 07.
CSS0 = '''
.body{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center}
.wrap{width:1240px}
.top{display:grid;grid-template-columns:1fr 1fr;gap:80px}
.card{border:1.5px solid var(--ink);border-top:6px solid var(--compute);background:#fff;padding:20px 26px 22px}
.card .code{font-size:15px;font-weight:700;color:var(--ink-2)}
.card h3{font-size:24px;margin:2px 0 10px}
.card p{font-size:16px;line-height:1.5;color:var(--ink-2)}
.card dl{margin-top:14px;padding-top:12px;border-top:1px solid #D5DBDB;font-size:15px;line-height:1.5;display:grid;grid-template-columns:92px 1fr;row-gap:4px}
.card dt{color:var(--ink-3)} .card dd{color:var(--ink)}
.card .star{color:var(--orange);margin:0 4px 0 0}
.link{display:grid;grid-template-columns:1fr 1fr;gap:80px;height:64px}
.link div{position:relative}
.link div::before{content:"";position:absolute;left:50%;top:0;bottom:10px;border-left:2px solid var(--ink)}
.link div::after{content:"";position:absolute;left:calc(50% - 7px);bottom:0;border:8px solid transparent;border-top:11px solid var(--ink);border-bottom:0;margin-left:-0.5px}
.link span{position:absolute;left:calc(50% + 12px);top:20px;font-size:14px;color:var(--ink-2)}
.card.shared{background:#FAFAFA}
.card.shared dl{grid-template-columns:92px 1fr}
'''


def dl(core, users):
    return (f'<dl><dt>Cốt lõi</dt><dd><span class="star">★</span>{core}</dd>'
            f'<dt>Người dùng</dt><dd>{users}</dd></dl>')


def fig0():
    body = f'''<div class="body"><div class="wrap">
<div class="top">
 <div class="card"><div class="code">D1</div><h3>Quỹ đất công ích 5%</h3><p>Hồ sơ thửa đất, hợp đồng cho thuê, tiền thuê.</p>{dl("Rà soát hạn hợp đồng", "Cán bộ địa chính")}</div>
 <div class="card"><div class="code">D2</div><h3>Tài sản công</h3><p>Hồ sơ công trình, thiết bị, kế hoạch bảo trì.</p>{dl("Rà soát lịch bảo trì", "Cán bộ cơ sở vật chất")}</div>
</div>
<div class="link"><div><span>dùng chung</span></div><div><span>dùng chung</span></div></div>
<div class="card shared"><div class="code">D3</div><h3>Chức năng dùng chung</h3><p>Nhắc việc bằng AI, hộp thư, tài liệu số, báo cáo lãnh đạo, phân quyền. Viết một lần, D1 và D2 cùng dùng.</p>{dl("Rà soát tài sản định kỳ", "Mọi cán bộ, lãnh đạo, quản trị viên")}</div>
</div></div>
<div class="foot"><div>Chi tiết từng phân hệ: Hình 1, 2, 3.</div>
<div class="lg"><span class="star" style="margin:0;color:var(--orange)">★</span> chức năng cốt lõi</div></div>'''
    return HEAD.format(title="Kiến trúc nghiệp vụ PAAMS: 2 phân hệ nghiệp vụ trên 1 phân hệ dùng chung",
                       sub="D1 quản lý đất, D2 quản lý tài sản. Phần chung của cả hai gom vào D3.",
                       badge="Hình 0 · Kiến trúc nghiệp vụ", css=CSS0) + body + TAIL


# ---------------------------------------------------------------- Figure 6c
NAMES = {"D1": "Quỹ đất công ích", "D2": "Tài sản công", "D3": "Dùng chung"}
COLORS = [("Tận dụng", "#D5DBDB", "var(--ink)"), ("Điều chỉnh", "#7D8998", "#fff"),
          ("Làm mới", "#232F3E", "#fff")]


def counts():
    per = {k: [sum(len(r[i]) for r in d["rows"]) for i in (4, 5, 6)] for k, d in gap.DATA.items()}
    tot = [sum(v[i] for v in per.values()) for i in range(3)]
    return per, tot


def bar(vals, h, big=False):
    n = sum(vals)
    segs = ""
    for v, (lab, bg, fg) in zip(vals, COLORS):
        if not v:
            continue
        pct = round(v * 100 / n)
        txt = f'<b>{pct}%</b><span>{lab} · {v}</span>' if big else f'<b>{v}</b>'
        segs += f'<div class="seg" style="flex:{v};background:{bg};color:{fg}">{txt}</div>'
    return f'<div class="bar{" big" if big else ""}" style="height:{h}px">{segs}</div>'


CSS6 = '''
.body{flex:1;display:grid;grid-template-columns:1fr 520px;gap:40px;margin-top:6px;padding-bottom:18px}
.left{display:flex;flex-direction:column;justify-content:center;gap:56px}
.lab{font-size:18px;font-weight:700;margin-bottom:10px}
.bar{display:flex;border:2px solid var(--ink)}
.seg{display:flex;align-items:center;justify-content:center;gap:12px;font-size:22px;border-right:2px solid #fff}
.seg:last-child{border-right:0}
.bar.big .seg{flex-direction:column;gap:2px}
.bar.big .seg b{font-size:44px} .bar.big .seg span{font-size:18px;white-space:nowrap}
.rows{display:flex;flex-direction:column;gap:30px}
.row{display:grid;grid-template-columns:250px 1fr 60px;align-items:center;gap:18px}
.row .n{font-size:22px;font-weight:700} .row .n span{display:block;font-size:15px;font-weight:400;color:var(--ink-2)}
.row .t{font-size:18px;color:var(--ink-2);text-align:right}
.key{display:flex;gap:22px;margin-left:268px;margin-top:-26px;font-size:18px;color:var(--ink-2)}
.key i{display:inline-block;width:16px;height:16px;border:1.5px solid var(--ink);vertical-align:-3px;margin-right:6px}
.side{display:flex;flex-direction:column;justify-content:center;gap:18px}
.claim{background:var(--ink);color:#fff;padding:22px 24px}
.claim b{display:block;font-size:64px;color:var(--orange);line-height:1}
.claim span{font-size:21px;line-height:1.35;display:block;margin-top:8px}
.nt{font-size:18px;line-height:1.4;border-left:4px solid var(--orange);background:#FAFAFA;padding:10px 14px}
.nt b{color:var(--ink)}
.nt.warn{border-left-color:var(--ink-3)}
'''


def fig6c():
    per, tot = counts()
    n = sum(tot)
    saved = round((tot[0] + tot[1]) * 100 / n)
    top = (f'<div class="row"><div class="n">Cả 3 phân hệ<span>Hình 4b + 5b + 6b</span></div>'
           f'{bar(tot, 190, big=True)}<div class="t">{n}</div></div>')
    rows = "".join(
        f'<div class="row"><div class="n">{k} {NAMES[k]}<span>{gap.DATA[k]["fig"]}</span></div>'
        f'{bar(v, 84)}<div class="t">{sum(v)}</div></div>' for k, v in per.items())
    key = "".join(f'<span><i style="background:{bg}"></i>{lab}</span>' for lab, bg, _ in COLORS)
    body = f'''<div class="body"><div class="left">
<div class="rows">{top}</div><div class="rows">{rows}</div>
<div class="key">{key}</div></div>
<div class="side">
<div class="claim"><b>{saved}%</b><span>hạng mục dùng lại ERPNext/Frappe, nguyên bản hoặc chỉ cấu hình. Chỉ {100 - saved}% phải viết mới trong app <code style="background:#3A4656;color:#fff">paams</code>.</span></div>
<div class="nt"><b>D2 hưởng lợi nhiều nhất.</b> Module Assets có sẵn hồ sơ tài sản, điều chuyển, bảo trì.</div>
<div class="nt"><b>D1 phải làm mới nhiều nhất.</b> ERPNext không có nghiệp vụ đất, chỉ tận dụng nền Frappe.</div>
<div class="nt"><b>D3 dùng lại hạ tầng Frappe:</b> người dùng, vai trò, tệp, thông báo. Rà soát định kỳ và AI phải làm mới.</div>
<div class="nt warn">Tỷ lệ đếm theo hạng mục, không theo công sức. Một hạng mục làm mới tốn công hơn một hạng mục tận dụng. Chưa tính phần nền miễn phí: ORM, REST API, phân quyền, Workflow, giao diện Desk.</div>
</div></div>
<div class="foot"><div>Một hạng mục là một DocType, cơ chế hoặc thành phần ghi trong Hình 4b, 5b, 6b. Số liệu sinh tự động từ cùng nguồn.</div>
<div class="lg">Tận dụng: dùng nguyên · Điều chỉnh: cấu hình, thêm field · Làm mới: app paams</div></div>'''
    return HEAD.format(title=f"Tổng hợp gap: {saved}% hạng mục dùng lại ERPNext/Frappe",
                       sub="Gộp ba ảnh gap D1, D2, D3. Tỷ lệ cho biết vì sao chọn ERPNext thay vì tự xây từ đầu.",
                       badge="Hình 6c · Tổng hợp gap", css=CSS6) + body + TAIL


if __name__ == "__main__":
    src = HERE / "src"
    for name, fn in (("00-kien-truc-nghiep-vu", fig0), ("06c-tong-hop-gap", fig6c)):
        (src / f"{name}.html").write_text(fn(), encoding="utf-8")
        print("wrote", src / f"{name}.html")
