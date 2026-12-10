import html,sys
OUT="/Users/anhnon/DUT/HTTT/docs/paams/diagrams/src/"
CB="Cán bộ địa chính"; LD="Lãnh đạo"; HT="Hệ thống"; CS="Cán bộ cơ sở vật chất"; QT="Quản trị viên"; AI="AI Agent"
def L(code,name,*actors,ext=False): return dict(code=code,name=name,actors=list(actors),ext=ext)
D={}
D['1']=dict(w=1800,badge="Hình 1",root=("D1","Quản lý Quỹ đất công ích 5%"),
 title="Phân rã chức năng D1: Quản lý Quỹ đất công ích 5%",
 sub="Mục tiêu: nắm chắc từng thửa đất, không bỏ sót hợp đồng thuê sắp hết hạn hoặc quá hạn. Tác nhân chính: Cán bộ địa chính. 5 nhóm, 28 chức năng lá (20 bắt buộc theo đề bài, 8 mở rộng pháp lý ở D1.5).",
 foot="Mã D1.1–D1.4 theo đề bài; tên D1.3.1, D1.3.2, D1.4.4 ghi rõ theo cách app paams cài đặt; D1.5 là nhóm mở rộng thêm.",
 src="require/README.md, mục 3 (D1); app paams (workflow \u201cVòng đời hợp đồng\u201d, nhóm DocType pháp lý)",
 groups=[
 dict(code="D1.1",name="Hồ sơ thửa đất",leaves=[L("D1.1.1","Thêm thửa đất",CB),L("D1.1.2","Cập nhật thửa đất",CB),L("D1.1.3","Tra cứu danh sách thửa đất",CB,LD),L("D1.1.4","Xem hồ sơ thửa đất",CB,LD)]),
 dict(code="D1.2",name="Biến động hiện trạng đất",leaves=[L("D1.2.1","Ghi nhận biến động hiện trạng",CB),L("D1.2.2","Xem lịch sử biến động",CB,LD),L("D1.2.3","Thống kê hiện trạng quỹ đất",CB,LD)]),
 dict(code="D1.3",name="Hợp đồng cho thuê đất",leaves=[L("D1.3.1","Lập dự thảo hợp đồng từ kết quả đấu giá",CB),L("D1.3.2","Trình ký và kích hoạt hợp đồng",CB,"Lãnh đạo duyệt ký"),L("D1.3.3","Tra cứu hợp đồng",CB,LD),L("D1.3.4","Theo dõi tiền thuê",CB),L("D1.3.5","Thanh lý hợp đồng trước hạn",CB,"Lãnh đạo duyệt"),L("D1.3.6","Kết thúc hợp đồng hết hạn",CB),L("D1.3.7","Lập hợp đồng chu kỳ mới",CB)]),
 dict(code="D1.4",name="Rà soát hạn hợp đồng",core=True,leaves=[L("D1.4.1","Quét hạn hợp đồng hằng ngày",HT),L("D1.4.2","Phân loại mức cảnh báo",HT),L("D1.4.3","Tạo việc rà soát",HT),L("D1.4.4","Báo quá hạn lên lãnh đạo, nhắc lại hằng tuần",HT),L("D1.4.5","Xử lý việc rà soát",CB),L("D1.4.6","Tự đóng việc khi hợp đồng kết thúc",HT)]),
 dict(code="D1.5",name="Xử lý pháp lý quỹ đất (mở rộng)",ext=True,leaves=[L("D1.5.1","Tổ chức đấu giá cho thuê đất",CB,"Lãnh đạo duyệt"),L("D1.5.2","Xác minh nguồn gốc sử dụng đất",CB,"Lãnh đạo duyệt"),L("D1.5.3","Kiểm tra thực địa",CB),L("D1.5.4","Lập biên bản, xử phạt vi phạm",CB,"Lãnh đạo duyệt"),L("D1.5.5","Thu hồi đất, tính khoản chi trả",CB,"Lãnh đạo duyệt"),L("D1.5.6","Bàn giao mặt bằng",CB),L("D1.5.7","Quản lý bảng giá đất, hệ số K",QT),L("D1.5.8","Nhắc mốc pháp lý: CPI, đất trống, nợ tiền thuê, hạn 60 ngày",HT)]),
 ],
 band=("Vòng đời hợp đồng và quy tắc then chốt",
 '''<div class="life"><span class="st">Dự thảo</span><span class="ar">→</span><span class="st ap">Chờ duyệt ký</span><span class="ar">→</span><span class="st">Hiệu lực</span><span class="ar">→</span><span class="st">Hết hạn</span><span class="sep">hoặc</span><span class="st ap">Chờ duyệt thanh lý</span><span class="ar">→</span><span class="st">Thanh lý</span><span class="ar">→</span><span class="st">Lưu trữ</span>
 <span class="lk"><span class="st ap mini">&nbsp;&nbsp;&nbsp;</span> Ô nền cam: bước chờ Lãnh đạo duyệt. Lãnh đạo trả lại: Chờ duyệt ký → Dự thảo. Từ chối thanh lý: Chờ duyệt thanh lý → Hiệu lực.</span></div>
 <div class="notes"><div class="nt"><b>Mốc 90/60/30 ngày không phải trạng thái hợp đồng.</b> Đây là kết quả rà soát của D1.4: còn ≤ 90 ngày thông báo, ≤ 60 cảnh báo, ≤ 30 khẩn cấp, qua hạn là quá hạn (báo lãnh đạo, nhắc lại mỗi tuần đến khi xử lý).</div>
 <div class="nt"><b>Ràng buộc.</b> Rà soát tự động không tự gia hạn, tự thanh lý hay tự chuyển hợp đồng sang hết hạn. Cán bộ lập và trình, Lãnh đạo duyệt ký và duyệt thanh lý.</div>
 <div class="nt"><b>Mỗi hợp đồng, mỗi mức chỉ một việc rà soát.</b> Một thửa chỉ có một hợp đồng hiệu lực. Hợp đồng chỉ lập từ phiên đấu giá thành công (D1.5.1) hoặc văn bản chấp thuận cho thuê không đấu giá.</div>
 <div class="nt"><b>Hiện trạng (D1.2):</b> đất trống sạch, đang cho thuê, bị lấn chiếm (trước/sau 2014), hết hạn chưa trả đất. Chuyển sang công trình công cộng là biến động pháp lý của thửa, không phải hiện trạng.</div></div>'''))
D['2']=dict(w=1800,badge="Hình 2",root=("D2","Quản lý Tài sản công (hạ tầng và thiết bị)"),
 title="Phân rã chức năng D2: Quản lý Tài sản công",
 sub="Mục tiêu: nắm chắc công trình và thiết bị của UBND, bảo trì theo kế hoạch thay vì chờ hỏng. Tác nhân chính: Cán bộ phụ trách cơ sở vật chất. 5 nhóm, 27 chức năng lá.",
 src="require/README.md, mục 4 (D2)",
 groups=[
 dict(code="D2.1",name="Hồ sơ hạ tầng công cộng",leaves=[L("D2.1.1","Thêm công trình",CS),L("D2.1.2","Cập nhật công trình",CS),L("D2.1.3","Đánh giá mức xuống cấp",CS),L("D2.1.4","Xem lịch sử đánh giá",CS,LD),L("D2.1.5","Tra cứu công trình",CS,LD)]),
 dict(code="D2.2",name="Hồ sơ thiết bị, dụng cụ",leaves=[L("D2.2.1","Thêm thiết bị",CS),L("D2.2.2","Cập nhật thiết bị",CS),L("D2.2.3","Sinh và in tem QR",CS),L("D2.2.4","Điều chuyển thiết bị",CS),L("D2.2.5","Quét QR tra cứu nhanh","Cán bộ"),L("D2.2.6","Ghi nhận ngừng sử dụng, thanh lý (mở rộng)",CS,LD,ext=True)]),
 dict(code="D2.3",name="Kế hoạch và thực hiện bảo trì",leaves=[L("D2.3.1","Lập kế hoạch bảo trì",CS),L("D2.3.2","Duyệt kế hoạch bảo trì lớn",LD),L("D2.3.3","Sinh các đợt bảo trì",HT),L("D2.3.4","Dời lịch hoặc hủy đợt bảo trì",CS),L("D2.3.5","Ghi nhận kết quả bảo trì",CS),L("D2.3.6","Tự sinh đợt kế tiếp",HT),L("D2.3.7","Xem lịch sử bảo trì",CS,LD)]),
 dict(code="D2.4",name="Rà soát lịch bảo trì",core=True,leaves=[L("D2.4.1","Quét lịch bảo trì hằng ngày",HT),L("D2.4.2","Cảnh báo sắp đến hạn",HT),L("D2.4.3","Cảnh báo trễ hạn",HT),L("D2.4.4","Tạo việc rà soát",HT),L("D2.4.5","Tự đóng việc khi hoàn thành",HT)]),
 dict(code="D2.5",name="Báo sự cố hỏng hóc (mở rộng)",ext=True,leaves=[L("D2.5.1","Tiếp nhận báo sự cố","Cán bộ","Người phụ trách công trình",ext=True),L("D2.5.2","Đánh giá sự cố",CS,ext=True),L("D2.5.3","Chuyển thành bảo trì đột xuất",CS,ext=True),L("D2.5.4","Cập nhật mức xuống cấp",CS,ext=True)]),
 ],
 band=("Vòng đời đợt bảo trì và quy tắc then chốt",
 '''<div class="life"><span class="st">Chờ thực hiện</span><span class="ar">→</span><span class="st">Đang thực hiện</span><span class="ar">→</span><span class="st">Hoàn thành</span><span class="sep"></span><span class="st alt">Dời lịch: quay lại Chờ thực hiện với ngày mới</span><span class="st alt">Hủy: từ Chờ thực hiện</span></div>
 <div class="notes"><div class="nt"><b>Cảnh báo ≤ 15 ngày và trễ hạn không phải trạng thái đợt bảo trì.</b> Đó là kết quả rà soát của D2.4. Đợt bị dời được cảnh báo lại theo ngày mới.</div>
 <div class="nt"><b>Phạm vi bắt buộc là hạ tầng.</b> Bảo trì thiết bị (mở rộng) dùng lại đúng D2.3. D2.5 không dựng luồng cảnh báo thứ hai: sự cố cần sửa thành đợt bảo trì đột xuất rồi D2.3 và D2.4 xử lý tiếp.</div>
 <div class="nt"><b>Mỗi đợt, mỗi mức chỉ một việc rà soát.</b> Đợt hoàn thành hoặc bị hủy thì việc rà soát tự đóng.</div></div>'''))
D['3']=dict(w=2100,badge="Hình 3",root=("D3","Chức năng dùng chung"),
 title="Phân rã chức năng D3: Chức năng dùng chung",
 sub="Phục vụ cả D1 và D2 nên không thuộc riêng domain nào. Chứa D3.1 (rà soát định kỳ ★) và D3.2 (AI Agent). 7 nhóm, 31 chức năng lá.",
 src="require/README.md, mục 5 (D3)",
 groups=[
 dict(code="D3.1",name="Rà soát tài sản định kỳ",core=True,leaves=[L("D3.1.1","Cấu hình chu kỳ rà soát",QT),L("D3.1.2","Tự động lập đợt rà soát",HT),L("D3.1.3","Tổng hợp danh mục cần rà soát",HT),L("D3.1.4","Gửi nhắc cán bộ địa chính",HT),L("D3.1.5","Ghi nhận kết quả rà soát",CB),L("D3.1.6","Báo cáo kết quả đợt rà soát",CB,LD)]),
 dict(code="D3.2",name="AI Agent nhắc việc",leaves=[L("D3.2.1","Gom việc theo cán bộ",AI),L("D3.2.2","Xếp ưu tiên",AI),L("D3.2.3","Soạn nội dung nhắc việc",AI),L("D3.2.4","Gửi bằng mẫu cố định khi AI lỗi",HT)]),
 dict(code="D3.3",name="Hộp thư và việc cần xử lý",leaves=[L("D3.3.1","Xem hộp thư nhắc việc","Mọi cán bộ"),L("D3.3.2","Đánh dấu đã đọc","Mọi cán bộ"),L("D3.3.3","Danh sách việc cần xử lý","Mọi cán bộ"),L("D3.3.4","Cập nhật trạng thái việc","Mọi cán bộ"),L("D3.3.5","Đi thẳng tới hồ sơ","Mọi cán bộ")]),
 dict(code="D3.4",name="Tài liệu số hóa",leaves=[L("D3.4.1","Tải lên tài liệu","Cán bộ"),L("D3.4.2","Gắn tài liệu với hồ sơ","Cán bộ"),L("D3.4.3","Kiểm tra toàn vẹn",HT),L("D3.4.4","Xem và tải tài liệu","Cán bộ",LD)]),
 dict(code="D3.5",name="Theo dõi và phê duyệt của lãnh đạo",leaves=[L("D3.5.1","Bảng tổng quan tài sản",LD),L("D3.5.2","Tình hình hợp đồng",LD),L("D3.5.3","Tình hình bảo trì",LD),L("D3.5.4","Kết quả rà soát định kỳ",LD),L("D3.5.5","Phê duyệt",LD)]),
 dict(code="D3.6",name="Quản trị hệ thống",leaves=[L("D3.6.1","Đăng nhập, đăng xuất","Mọi người dùng"),L("D3.6.2","Quản lý tài khoản",QT),L("D3.6.3","Phân quyền",QT),L("D3.6.4","Cấu hình tham số",QT),L("D3.6.5","Nhật ký kiểm toán",QT)]),
 dict(code="D3.7",name="Tra cứu hồ sơ hỏi đáp (mở rộng)",ext=True,leaves=[L("D3.7.1","Hỏi đáp bằng tiếng Việt",LD,"Cán bộ",ext=True),L("D3.7.2","Từ chối khi không có căn cứ",HT,ext=True)]),
 ],
 band=("Ranh giới của AI Agent (D3.2) và quy tắc then chốt",
 '''<div class="ai"><div class="ok"><h4>AI Agent được làm</h4><ul><li>Đọc hồ sơ trong địa bàn được phép</li><li>Gom, xếp ưu tiên, soạn nội dung nhắc</li><li>Đề xuất hành động cho cán bộ</li></ul></div>
 <div class="no"><h4>AI Agent không được làm</h4><ul><li>Quyết định mốc hạn, hoặc bỏ qua một việc rà soát</li><li>Gia hạn, thanh lý, đổi trạng thái hợp đồng</li><li>Sửa hồ sơ đất, công trình, thiết bị</li></ul></div>
 <div class="nt rule"><b>Quyết định nhắc gì</b> do quy tắc cố định ở D1.4, D2.4, D3.1. AI chỉ lo <b>nhắc thế nào</b>. AI lỗi hoặc chậm thì D3.2.4 gửi bằng mẫu cố định: việc nhắc không bao giờ phụ thuộc AI.</div></div>'''))

CSS='''
.canvas{padding:36px 48px 28px}
.tree{position:relative;margin-top:6px}
.rootrow{display:flex;justify-content:center;margin-bottom:46px}
.rootrow .node.root{min-width:520px;text-align:center}
.cols{display:flex;gap:16px;align-items:flex-start}
.col{flex:1;min-width:0}
.col .node.group-head{padding:10px 12px;height:68px;overflow:hidden}
.col .node.group-head.core{border-top-color:var(--orange)}
.col .node.group-head.ext{border-top-style:dashed;border-top-color:var(--ink-3)}
.leaves{margin-left:22px;margin-top:12px;display:flex;flex-direction:column;gap:10px}
.leaf{padding:7px 10px 8px}
.leaf .nm{font-size:13px;line-height:1.3}
.leaf .tags{margin-top:5px;display:flex;flex-wrap:wrap;gap:4px}
.band{margin-top:30px;border:2px dashed var(--ink-3);background:#FAFAFA;padding:14px 16px 14px}
.band h3{font-size:14px;font-weight:700;margin-bottom:10px}
.life{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.life .st{border:1.5px solid var(--ink);background:#fff;padding:7px 14px;font-size:13px;font-weight:700}
.life .st.alt{border-style:dashed;font-weight:400;color:var(--ink-2)}
.life .ar{font-size:18px;font-weight:700}
.life .st.ap{border-color:var(--orange);background:#FFF7E8}
.life .st.mini{padding:1px 6px;font-size:11px}
.life .lk{font-size:12px;color:var(--ink-2);margin-left:8px}
.life .sep{min-width:18px;font-size:13px;color:var(--ink-2);padding:0 2px}
.notes{display:flex;gap:14px;margin-top:12px}
.nt{flex:1;font-size:13px;line-height:1.4;border-left:4px solid var(--orange);background:#fff;padding:8px 12px}
.ai{display:flex;gap:14px}
.ai .ok,.ai .no{flex:1;background:#fff;padding:8px 12px;font-size:13px;line-height:1.4}
.ai .ok{border-left:4px solid #1D8102}.ai .no{border-left:4px solid var(--security)}
.ai h4{font-size:13px;margin-bottom:4px}.ai ul{padding-left:18px}
.ai .rule{flex:1.1}
.badge{font-size:13px}
'''
LEG='''<div class="legend"><span><i class="sw" style="background:var(--ink)"></i>Phân hệ (gốc)</span>
<span><i class="sw" style="border-top:5px solid var(--compute)"></i>Nhóm chức năng</span>
<span><i class="sw" style="border-color:var(--orange);background:#FFF7E8"></i><span class="star">★</span> Chức năng cốt lõi (nhóm rà soát)</span>
<span><i class="sw" style="border-style:dashed;background:#FAFAFA"></i>Mở rộng, ngoài yêu cầu bắt buộc</span>
<span><span class="tag t-actor">Cán bộ / Lãnh đạo / Quản trị</span> tác nhân người</span>
<span><span class="tag t-sys">Hệ thống</span> tự động</span>
<span><span class="tag t-ai">AI Agent</span></span></div>'''
for k,d in D.items():
    cols=""
    for g in d['groups']:
        cls="node group-head"+(" core" if g.get('core') else "")+(" ext" if g.get('ext') else "")
        star=' <span class="star">★</span>' if g.get('core') else ""
        leaves=""
        for l in g['leaves']:
            lc="node leaf"+(" core" if g.get('core') else "")+(" ext" if (l['ext'] or g.get('ext')) else "")
            tags=""
            for a in l['actors']:
                t="t-sys" if a==HT else "t-ai" if a==AI else "t-actor"
                tags+=f'<span class="tag {t}">{a}</span>'
            leaves+=f'<div class="{lc}" data-leaf><div class="nm"><span class="code">{l["code"]}</span>{html.escape(l["name"])}</div><div class="tags">{tags}</div></div>'
        cols+=f'<div class="col" data-g><div class="{cls}" data-head><span class="code">{g["code"]}</span>{g["name"]}{star}</div><div class="leaves">{leaves}</div></div>'
    rc,rn=d['root']
    page=f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{d['title']}</title>
<link rel="stylesheet" href="../aws-ds.css"><style>{CSS}</style></head><body>
<div class="canvas" style="width:{d['w']}px">
<div class="header"><div><div class="title">{d['title']}</div><div class="subtitle">{d['sub']}</div></div><span class="badge">{d['badge']} · Phân rã chức năng</span></div>
<div class="tree" id="tree"><svg class="wires"></svg>
<div class="rootrow"><div class="node root" id="root"><span class="code">{rc}</span>{rn}</div></div>
<div class="cols">{cols}</div></div>
<div class="band"><h3>{d['band'][0]}</h3>{d['band'][1]}</div>
{LEG}
<div class="footer">Nguồn: {d['src']}. {d.get('foot','Mã và tên chức năng giữ nguyên theo đề bài.')} Cảnh báo là kết quả rà soát, không phải trạng thái của đối tượng.</div>
</div>
<script>
window.drawWires=()=>{{
 const tree=document.getElementById('tree'),svg=tree.querySelector('svg'),T=tree.getBoundingClientRect();
 const R=e=>{{const r=e.getBoundingClientRect();return{{l:r.left-T.left,r:r.right-T.left,t:r.top-T.top,b:r.bottom-T.top,cx:(r.left+r.right)/2-T.left,cy:(r.top+r.bottom)/2-T.top}}}};
 let s='';const P=(d,c)=>s+='<path d="'+d+'"'+(c?' class="'+c+'"':'')+'/>';
 const root=R(document.getElementById('root'));const heads=[...document.querySelectorAll('[data-head]')];
 const hy=R(heads[0]).t, bus=(root.b+hy)/2;
 P(`M${{root.cx}} ${{root.b}}V${{bus}}`);
 const xs=heads.map(h=>R(h).cx);
 P(`M${{Math.min(...xs)}} ${{bus}}H${{Math.max(...xs)}}`);
 heads.forEach(h=>{{const r=R(h);P(`M${{r.cx}} ${{bus}}V${{r.t}}`,h.classList.contains('ext')?'async':'')}});
 document.querySelectorAll('[data-g]').forEach(g=>{{
  const h=R(g.querySelector('[data-head]')),lv=[...g.querySelectorAll('[data-leaf]')].map(R);
  const x=h.l+12,last=lv[lv.length-1];const ext=g.querySelector('[data-head]').classList.contains('ext');
  P(`M${{x}} ${{h.b}}V${{last.cy}}`,ext?'async':'');
  lv.forEach(l=>P(`M${{x}} ${{l.cy}}H${{l.l}}`,ext?'async':''));
 }});
 svg.innerHTML=s;}};
</script><script src="../measure.js"></script></body></html>'''
    open(OUT+f"phan-ra-D{k}.html","w").write(page)
