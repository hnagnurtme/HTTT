import html,sys
LBL={'fit':'Dùng ngay','config':'Cấu hình','extend':'Mở rộng','build':'Xây mới'}
ORDER=['fit','config','extend','build']
def c(*xs): return ' '.join(f'<code>{x}</code>' for x in xs)
def ul(*xs): return '<ul>'+''.join(f'<li>{x}</li>' for x in xs)+'</ul>'

def page(o):
    cnt={k:0 for k in ORDER}
    for r in o['rows']: cnt[r['main']]+=1
    n=len(o['rows'])
    seg=''.join(f'<div class="seg fit-{k}" style="flex:{cnt[k]}"><b>{cnt[k]}</b> {LBL[k]}</div>' for k in ORDER if cnt[k])
    chips=''.join(f'<span class="cnt"><span class="fit fit-{k}">{LBL[k]}</span> <b>{cnt[k]}</b> nhóm</span>' for k in ORDER)
    rows=''
    for r in o['rows']:
        star='<span class="star">★</span> ' if r['core'] else ''
        fits=' '.join(f'<span class="fit fit-{k}">{LBL[k]}</span>' for k in r['fits'])
        rows+=f'''<tr class="{'core' if r['core'] else ''}"><td><div class="gname">{star}<span class="code">{r['code']}</span> {r['name']}</div><div class="leaf">{r['leaf']}</div></td>
<td>{r['has']}</td><td>{r['use']}</td><td>{r['new']}</td><td>{fits}<div class="fnote">{r['note']}</div></td></tr>'''
    rej=''.join(f'<div class="rej"><div class="rh">{h}</div><div>{b}</div></div>' for h,b in o['rej'])
    return f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>{o['title']}</title>
<link rel="stylesheet" href="../aws-ds.css"><style>
.canvas{{width:2000px}}
.sumwrap{{margin-bottom:22px}}
.sumbar{{display:flex;height:34px;border:1.5px solid var(--ink);margin:8px 0 10px}}
.seg{{display:flex;align-items:center;justify-content:center;color:#fff;font-size:13px;gap:6px;border-right:2px solid #fff}}
.seg:last-child{{border-right:0}}
.sumrow{{display:flex;gap:28px;font-size:13px;align-items:center;flex-wrap:wrap}}
.sumcap{{font-size:13px;color:var(--ink-2)}}
.cnt b{{font-size:15px}}
table.grid{{font-size:13px;table-layout:fixed}}
table.grid th{{font-size:13px}}
table.grid td{{font-size:13px;line-height:1.45}}
tr.core td:first-child{{border-left:6px solid var(--orange)}}
tr.core td{{background:#FFF9EE !important}}
.gname{{font-weight:700;font-size:14px;line-height:1.3}} .gname .code{{background:none;padding:0;color:var(--ink)}}
.leaf{{font-size:12px;color:var(--ink-2);margin-top:6px;line-height:1.4}}
.fnote{{font-size:12px;color:var(--ink-2);margin-top:8px;line-height:1.4}}
td b{{color:#B12704}}
td code{{white-space:nowrap}}
.footer{{font-size:12px}}
.rejwrap{{margin-top:22px}}
.rejgrid{{display:grid;grid-template-columns:repeat({len(o['rej'])},1fr);gap:14px}}
.rej{{background:#fff;border:1.5px solid var(--ink-3);padding:10px 12px;font-size:13px;line-height:1.45}}
.rh{{font-weight:700;margin-bottom:4px}}
.rej .rh::before{{content:"✕ ";color:var(--security)}}
</style></head><body><div class="canvas">
<div class="header"><div><div class="title">{o['title']}</div><div class="subtitle">{o['sub']}</div></div><span class="badge">{o['badge']}</span></div>
<div class="sumwrap"><div class="sumcap"><b>Tóm tắt mức fit</b>: {n} nhóm chức năng, đếm theo mức cao nhất của từng nhóm (nhóm ghi hai mức tính vào mức cao hơn). {o['sumnote']}</div>
<div class="sumbar">{seg}</div><div class="sumrow">{chips}</div></div>
<table class="grid"><colgroup><col style="width:14%"><col style="width:19%"><col style="width:20%"><col style="width:27%"><col style="width:20%"></colgroup>
<thead><tr><th>Nhóm chức năng PAAMS</th><th>Frappe/ERPNext có sẵn (DocType)</th><th>Tận dụng thế nào</th><th>Phải làm mới trong app <code style="background:#3b4757;color:#fff">paams</code></th><th>Mức fit và ranh giới</th></tr></thead>
<tbody>{rows}</tbody></table>
<div class="rejwrap"><div class="gname" style="margin-bottom:8px">Đã không chọn và vì sao</div><div class="rejgrid">{rej}</div></div>
<div class="legend"><span><span class="fit fit-fit">Dùng ngay</span> có sẵn, chỉ nhập dữ liệu</span><span><span class="fit fit-config">Cấu hình</span> không code: Role, Workflow, Custom Field, Print Format, Report, Notification</span><span><span class="fit fit-extend">Mở rộng</span> code trong app paams: hook, scheduler, validate</span><span><span class="fit fit-build">Xây mới</span> DocType mới (chữ <b style="color:#B12704">đậm đỏ</b>)</span><span><span class="star">★</span> chức năng cốt lõi (viền cam)</span><span><code>code</code> DocType/field có sẵn</span></div>
<div class="footer">{o['foot']}</div></div><script src="../measure.js"></script></body></html>'''

SRC='Nguồn: require/README.md (đề bài, phân rã); docs/paams/_dac-ta-chung.md mục 2-3; mã nguồn github.com/frappe/erpnext và github.com/frappe/frappe nhánh version-15 (đã đối chiếu). Phiên bản: Frappe/ERPNext version-15.'
D1=dict(title='Hình 4. Mapping gap D1 Quỹ đất công ích 5% với ERPNext/Frappe v15',sub='Đối chiếu 5 nhóm chức năng D1.1 đến D1.5 (D1.5 mở rộng pháp lý) với DocType có sẵn: cái gì dùng lại, cái gì phải viết trong app paams',badge='Hình 04 · gap D1',
 sumnote='D1 là phân hệ ERPNext hầu như không có nghiệp vụ: đất, hợp đồng cho thuê và xử lý pháp lý phải xây mới.',foot=SRC,
 rows=[
 dict(code='D1.1',name='Hồ sơ thửa đất',core=False,leaf='D1.1.1 thêm · D1.1.2 sửa có ghi vết · D1.1.3 tra cứu · D1.1.4 xem hồ sơ',
  has=ul(c('Location')+' (module Assets, dạng cây, có latitude, longitude, area, Geolocation)',c('File'),c('Version')+' (track_changes)',c('User Permission')),
  use=ul('<code>Location</code> làm cây địa bàn Xã, Thôn/Tổ dân phố, cũng là trục lọc quyền','track_changes ghi người sửa và thời điểm sửa (D1.1.2)','<code>File</code> đính kèm hồ sơ, <code>Report View</code> cho tra cứu và tổng diện tích'),
  new=ul('<b>PAAMS Land Parcel</b>: <code>to_ban_do</code>, <code>so_thua</code>, <code>dien_tich</code>, <code>loai_dat</code>, <code>physical_status</code> (hiện trạng), <code>legal_status</code>, <code>dia_ban</code> (Link Location)','Ràng buộc duy nhất (tờ, thửa, địa bàn) trong <code>validate</code>','Tab liên kết hợp đồng, biến động, tài liệu trên form'),
  fits=['build'],main='build',note='ERPNext không có khái niệm thửa đất. <code>Asset</code> không hợp: cần Item, nguyên giá, khấu hao.'),
 dict(code='D1.2',name='Biến động hiện trạng đất',core=False,leaf='D1.2.1 ghi nhận (lý do bắt buộc) · D1.2.2 lịch sử · D1.2.3 thống kê',
  has=ul(c('Version')+' ghi diff từng field',c('File'),'<code>Script Report</code>, <code>Dashboard Chart</code>'),
  use=ul('<code>Version</code> làm vết kỹ thuật, không thay cho biên bản nghiệp vụ','Dòng thời gian D1.2.2 = list của DocType mới lọc theo thửa'),
  new=ul('<b>PAAMS Land Status Change</b> (submittable): <code>thua_dat</code>, <code>hien_trang_cu</code>, <code>hien_trang_moi</code>, <code>ly_do</code> (reqd), <code>bien_ban</code>','<code>on_submit</code> cập nhật <code>physical_status</code> của thửa','Script Report thống kê số thửa và diện tích theo hiện trạng'),
  fits=['extend'],main='extend',note='Version chỉ biết "đổi từ A sang B", không biết vì sao và không có biên bản.'),
 dict(code='D1.3',name='Hợp đồng cho thuê đất',core=False,leaf='D1.3.1 dự thảo từ đấu giá · .2 trình, lãnh đạo duyệt ký · .3 tra cứu · .4 tiền thuê · .5 thanh lý · .6 kết thúc · .7 chu kỳ mới',
  has=ul(c('Workflow'),c('Print Format'),c('Attach')+' / '+c('File'),'<code>Contract</code> (CRM): <b>không dùng</b>'),
  use=ul('<code>Workflow</code> "Vòng đời hợp đồng": Dự thảo, Chờ duyệt ký, Hiệu lực, Hết hạn hoặc Chờ duyệt thanh lý, Thanh lý, Lưu trữ; lãnh đạo duyệt ký và duyệt thanh lý','<code>Print Format</code> in hợp đồng','Báo cáo lọc theo trạng thái, người thuê, hạn'),
  new=ul('<b>PAAMS Land Lease</b> (submittable): <code>thua_dat</code>, <code>ben_thue_lessee</code>, <code>tu_dau_gia</code>, <code>ngay_bat_dau</code>, <code>ngay_het_han</code>, <code>gia_thue_nam</code>, <code>hop_dong_truoc</code>','<code>validate</code>: thời hạn ≤ <code>MAX_LEASE_YEARS</code> (10 năm); mỗi thửa một hợp đồng hiệu lực; phải từ phiên đấu giá thành công hoặc văn bản chấp thuận không đấu giá','Child <b>PAAMS Rent Schedule</b>: kỳ, số tiền, đã nộp/chưa nộp','Hook: kích hoạt thì thửa thành "đang cho thuê"; kết thúc thì về "đất trống"'),
  fits=['build'],main='build',note='Không dùng <code>Sales Invoice</code>/<code>Payment Entry</code>: không nối kho bạc, tránh kế toán kép.'),
 dict(code='D1.4',name='Rà soát hạn hợp đồng',core=True,leaf='D1.4.1 quét · .2 mức 90/60/30/quá hạn · .3 một việc mỗi mức · .4 báo lãnh đạo, nhắc lại mỗi tuần · .5 xử lý · .6 tự đóng',
  has=ul('<code>scheduler_events</code> (hooks.py)',c('Notification')+' (Days Before/Days After)',c('ToDo'),c('Assignment Rule'),c('Notification Log')),
  use=ul('Scheduler chạy job hằng ngày','Giao việc bằng <code>assign_to</code> (tạo <code>ToDo</code>)','Báo qua <code>Notification Log</code> và email'),
  new=ul('Job <code>paams.review.tasks.scan_lease_expiry</code>','<b>PAAMS Review Task</b> dùng chung; khóa chống trùng (doctype, docname, mức, ngày hạn)','<b>PAAMS Settings</b> (Single): ngưỡng 90/60/30','<code>doc_events</code> <code>on_update_after_submit</code> tự đóng task khi hợp đồng kết thúc','Quá hạn: báo lãnh đạo, nhắc lại mỗi tuần ISO đến khi việc đóng'),
  fits=['extend'],main='extend',note='Notification Days Before không chống trùng theo mức, không ghi kết quả xử lý, không leo thang có điều kiện.'),

 dict(code='D1.5',name='Xử lý pháp lý quỹ đất (mở rộng)',core=False,leaf='D1.5.1 đấu giá · .2 nguồn gốc đất · .3 kiểm tra thực địa · .4 vi phạm · .5 thu hồi · .6 bàn giao mặt bằng · .7 bảng giá, hệ số K · .8 nhắc mốc pháp lý',
  has=ul(c('Workflow')+' / submit theo role',c('Print Format'),c('File'),'field <code>Geolocation</code>','<code>scheduler_events</code>'),
  use=ul('Hồ sơ submittable: cán bộ lập, lãnh đạo submit quyết định (đấu giá, nguồn gốc, xử phạt, thu hồi)','<code>Geolocation</code> ghi vị trí kiểm tra thực địa','Scheduler chạy các job nhắc mốc, dùng lại <code>PAAMS Review Task</code>'),
  new=ul('<b>PAAMS Land Auction</b> + child <b>PAAMS Auction Bidder</b>, <b>PAAMS Lessee</b>','<b>PAAMS Land Origin Review</b>, <b>PAAMS Land Inspection</b>, <b>PAAMS Land Violation</b>, <b>PAAMS Land Recovery</b>, <b>PAAMS Lease Handover</b>','<b>PAAMS Land Price Table</b>, <b>PAAMS Land Price K Factor</b>, <b>PAAMS Legal Policy</b> (tham số pháp lý theo ngày hiệu lực)','Job <code>scan_cpi_milestone</code>, <code>scan_idle_land</code>, <code>scan_overdue_rent</code>, <code>scan_60_day_deadlines</code>'),
  fits=['build'],main='build',note='Ngoài đề bài, theo Luật Đất đai 2024. ERPNext không có đấu giá, xử phạt, thu hồi đất. D1.5.1 là đầu vào bắt buộc của D1.3.1.'),
 ],
 rej=[('ERPNext Contract','Party chỉ Customer/Supplier/Employee. Job hằng ngày <code>update_status_for_contracts</code> tự đặt <code>status</code> theo ngày: vi phạm ràng buộc "rà soát không tự đổi trạng thái hợp đồng". [DOC, đã đối chiếu v15]'),
  ('Sales Invoice, Payment Entry','Kéo theo sổ kế toán, khách hàng, thuế. Đề bài không kết nối kho bạc nên chỉ cần theo dõi nộp/chưa nộp.'),
  ('Notification kiểu Days Before','Chỉ báo, không tạo việc theo mức, không chống trùng, không có kết quả xử lý. Dùng làm kênh gửi, không làm bộ quét.'),
  ('Auto Repeat cho chu kỳ mới (D1.3.7)','Nhân bản tự động, nhưng chu kỳ mới phải chờ kết quả đấu giá hoặc quyết định cho thuê tiếp: do con người khởi tạo.')])

D2=dict(title='Hình 5. Mapping gap D2 Tài sản công (hạ tầng và thiết bị) với ERPNext/Frappe v15',sub='Đối chiếu 5 nhóm chức năng D2.1 đến D2.5: module Assets của ERPNext là lõi, phần thêm là Custom Field, hook và một ít DocType',badge='Hình 05 · gap D2',
 sumnote='Lõi Cấu hình ở D2.1 đến D2.3; không nhóm nào "Dùng ngay" trọn vẹn vì đều cần Custom Field hoặc hook.',foot=SRC,
 rows=[
 dict(code='D2.1',name='Hồ sơ hạ tầng công cộng',core=False,leaf='D2.1.1 thêm · .2 sửa · .3 đánh giá xuống cấp · .4 lịch sử đánh giá · .5 tra cứu',
  has=ul(c('Asset'),c('Asset Category'),c('Location'),c('Item')+' (is_fixed_asset)','cờ <code>is_existing_asset</code> trên Asset'),
  use=ul('Một sổ tài sản chung cho công trình và thiết bị, phân biệt bằng <code>Asset Category</code>','<code>is_existing_asset</code> ghi nhận công trình có sẵn, không qua mua hàng','Tắt khấu hao (<code>calculate_depreciation</code> = 0)'),
  new=ul('Custom Field trên Asset: <code>loai_cong_trinh</code>, <code>dien_tich_san</code>, <code>so_phong</code>, <code>nam_su_dung</code>, <code>muc_xuong_cap</code>','<b>PAAMS Condition Assessment</b>: ngày, mức, ảnh, ghi chú','Hook: mức "nghiêm trọng" mà chưa có kế hoạch thì gợi ý lập kế hoạch'),
  fits=['config','extend'],main='extend',note='Asset bắt buộc <code>item_code</code>, <code>company</code>, <code>location</code>, <code>purchase_date</code>: cần Item mẫu và giá trị quy ước cho công trình có sẵn.'),
 dict(code='D2.2',name='Hồ sơ thiết bị, dụng cụ',core=False,leaf='D2.2.1 thêm (chặn trùng serial) · .2 sửa · .3 tem QR · .4 điều chuyển · .5 quét QR · .6 thanh lý (mở rộng)',
  has=ul(c('Asset'),c('Asset Movement')+' (Transfer, Issue, Receipt; Location và Employee từng tài sản)','nút Scrap Asset, status <code>Scrapped</code>'),
  use=ul('Asset Movement lưu lịch sử bàn giao cho D2.2.4','Trường <code>custodian</code>, <code>department</code> trên Asset giữ người và phòng ban hiện tại'),
  new=ul('Custom Field <code>serial_no</code> + ràng buộc duy nhất (Asset v15 chưa có field này)','Sinh QR (thư viện <code>qrcode</code>/<code>pyqrcode</code> [CẦN KIỂM]) + <code>Print Format</code> tem','Route quét QR mở <code>/app/asset/&lt;name&gt;</code>','<code>Workflow</code> duyệt thanh lý (mở rộng)'),
  fits=['config','extend'],main='extend',note='Asset Movement không có field phòng ban; đổi <code>department</code> là Custom Field hoặc sửa trên Asset.'),
 dict(code='D2.3',name='Kế hoạch và thực hiện bảo trì',core=False,leaf='D2.3.1 lập kế hoạch · .2 duyệt kế hoạch lớn · .3 sinh đợt · .4 dời/hủy · .5 kết quả · .6 đợt kế tiếp · .7 lịch sử',
  has=ul(c('Asset Maintenance')+' + child '+c('Asset Maintenance Task')+' (periodicity, start_date, end_date, next_due_date, assign_to)',c('Asset Maintenance Log')+' (due_date, completion_date, maintenance_status Planned/Completed/Cancelled/Overdue; submittable)',c('Asset Maintenance Team')),
  use=ul('Kế hoạch = Asset Maintenance; đợt = Asset Maintenance Log','Hoàn thành một Log thì ERPNext tự tính <code>next_due_date</code> và sinh đợt kế (D2.3.6)','Dời lịch = sửa <code>due_date</code>'),
  new=ul('Custom Field trên Log: <code>chi_phi</code>, <code>ly_do_doi_huy</code>, <code>ngay_du_kien_moi</code>','<code>Workflow</code> duyệt kế hoạch lớn trên Asset Maintenance (ngưỡng ở <b>PAAMS Settings</b>)','Hook bắt buộc lý do khi dời/hủy'),
  fits=['config','extend'],main='extend',note='Log chưa có cột chi phí và lý do dời; Log submittable nên dời lịch cần quy trình sửa sau khi ghi.'),
 dict(code='D2.4',name='Rà soát lịch bảo trì',core=True,leaf='D2.4.1 quét · .2 sắp đến hạn ≤ 15 ngày · .3 trễ hạn + báo lãnh đạo · .4 một việc mỗi mức, dời thì cảnh báo lại · .5 tự đóng',
  has=ul('<code>scheduler_events</code>',c('ToDo'),c('Notification Log'),'job ERPNext <code>update_asset_maintenance_log_status</code> (đánh dấu Overdue)'),
  use=ul('Đọc Log chưa hoàn thành (Planned/Overdue)','Giao việc và báo qua ToDo, Notification Log','Không dựa vào nhãn Overdue của ERPNext để cảnh báo'),
  new=ul('Job <code>paams.review.tasks.scan_maintenance_due</code>: ≤ 15 ngày sắp đến hạn; quá ngày trễ hạn + báo lãnh đạo','Dùng lại <b>PAAMS Review Task</b>; khóa chống trùng có ngày hạn nên đợt dời được cảnh báo lại','Tự đóng task khi Log Completed/Cancelled'),
  fits=['extend'],main='extend',note='Overdue của ERPNext chỉ đổi nhãn, không giao việc, không báo lãnh đạo.'),
 dict(code='D2.5',name='Báo sự cố (mở rộng)',core=False,leaf='D2.5.1 tiếp nhận · .2 đánh giá · .3 chuyển bảo trì đột xuất · .4 cập nhật mức xuống cấp',
  has=ul(c('Asset Repair')+' (failure_date, description, repair_cost; submittable)',c('Asset Maintenance Log')),
  use=ul('Sự cố "cần sửa" sinh đợt bảo trì đột xuất để D2.4 quét chung'),
  new=ul('<b>PAAMS Incident</b>: tài sản, mô tả, ảnh, mức khẩn, kết luận','Hook tạo Log đột xuất [CẦN KIỂM: Log hay Asset Repair ít code hơn]','Hook hạ <code>muc_xuong_cap</code> nếu nghiêm trọng (D2.5.4)'),
  fits=['extend'],main='extend',note='Ngoài đề bài. Asset Repair có kế toán chi phí nên chỉ là phương án phụ.'),
 ],
 rej=[('Asset Repair làm lịch bảo trì','Là chứng từ sửa chữa có chi phí và bút toán, không có chu kỳ. Chỉ dùng cho kết quả sửa sự cố.'),
  ('Khấu hao, bút toán Asset','Đề bài không hạch toán. Tắt <code>calculate_depreciation</code>; tránh kéo theo GL Entry của Asset.'),
  ('Cảnh báo Overdue của ERPNext','Chỉ đổi nhãn Log. D2.4 cần việc giao người, báo lãnh đạo, chống trùng theo ngày hạn.'),
  ('Asset cho thửa đất','Đất công ích không có nguyên giá, khấu hao. Dùng PAAMS Land Parcel (Hình 04), không trộn vào sổ Asset.')])

D3=dict(title='Hình 6. Mapping gap D3 Chức năng dùng chung với ERPNext/Frappe v15',sub='Đối chiếu 7 nhóm D3.1 đến D3.7: rà soát định kỳ, AI Agent nhắc việc, hộp thư, tài liệu, lãnh đạo, quản trị, hỏi đáp',badge='Hình 06 · gap D3',
 sumnote='Nền Frappe (Notification Log, ToDo, Workflow, Role) phủ phần lớn D3.3, D3.5, D3.6; phần AI và rà soát định kỳ phải xây.',foot=SRC,
 rows=[
 dict(code='D3.1',name='Rà soát tài sản định kỳ',core=True,leaf='D3.1.1 chu kỳ · .2 lập đợt · .3 tổng hợp danh mục · .4 nhắc cán bộ · .5 ghi kết quả (QR) · .6 báo cáo đợt',
  has=ul('<code>scheduler_events</code>',c('Auto Repeat')+' (chỉ nhân bản chứng từ)',c('Stock Reconciliation')+' (chỉ hàng tồn kho)'),
  use=ul('Scheduler kích hoạt đúng ngày','Gửi nhắc qua <code>ToDo</code>, <code>Notification Log</code> (D3.3)'),
  new=ul('<b>PAAMS Inventory Campaign</b> (đợt, duy nhất theo kỳ) + child <b>PAAMS Inventory Item</b> (Dynamic Link tới Land Parcel/Asset; Khớp/Sai lệch/Không tìm thấy)','Job <code>paams.review.open_periodic_campaign</code>','Script Report của đợt (tỷ lệ, sai lệch)'),
  fits=['build'],main='build',note='ERPNext không có kiểm kê tài sản cố định; Auto Repeat không gom danh mục đất, công trình, thiết bị.'),
 dict(code='D3.2',name='AI Agent nhắc việc',core=False,leaf='D3.2.1 gom theo cán bộ · .2 xếp ưu tiên · .3 soạn nội dung · .4 mẫu cố định khi AI lỗi',
  has=ul('Hàng đợi RQ <code>long</code>, Redis',c('Email Template'),c('Notification Log'),'Frappe v15: không có AI Agent lõi'),
  use=ul('Chạy AI trong worker queue <code>long</code>','Mẫu cố định bằng Email Template khi AI lỗi/timeout'),
  new=ul('Module <code>paams.ai</code>: gom, xếp ưu tiên, soạn nhắc qua <b>AI Gateway</b> (che họ tên, CCCD, SĐT, địa chỉ)','<b>PAAMS AI Digest</b>: bản nhắc, prompt version, model, log','Timeout thì gửi mẫu cố định'),
  fits=['build'],main='build',note='AI không quyết định mốc hạn; quy tắc ở D1.4, D2.4, D3.1 quyết định nhắc gì.'),
 dict(code='D3.3',name='Hộp thư và việc cần xử lý',core=False,leaf='D3.3.1 hộp thư · .2 đã đọc · .3 danh sách việc · .4 cập nhật trạng thái · .5 đi tới hồ sơ',
  has=ul(c('Notification Log')+' (read, link, document_type/name)',c('ToDo'),'<code>assign_to</code>','<code>Workspace</code>'),
  use=ul('Hộp thư = Notification Log (chuông, đã đọc, đọc tất cả)','Danh sách việc = list view PAAMS Review Task lọc theo người được giao','Nhấn thông báo mở thẳng hồ sơ'),
  new=ul('Trạng thái trên <b>PAAMS Review Task</b>: Mở, Đang xử lý, Đã xong, Bỏ qua (lý do bắt buộc)','Workspace "Việc của tôi"'),
  fits=['fit','config'],main='config',note='Phần Notification Log dùng ngay; trạng thái và Workspace là cấu hình.'),
 dict(code='D3.4',name='Tài liệu số hóa',core=False,leaf='D3.4.1 tải lên · .2 gắn hồ sơ · .3 kiểm tra toàn vẹn · .4 xem/tải theo quyền',
  has=ul(c('File')+' (is_private, attached_to_doctype/name, content_hash)','Nginx chặn file private khi chưa đăng nhập'),
  use=ul('File private theo mặc định cho hồ sơ nhạy cảm','<code>content_hash</code> làm cơ sở đối chiếu'),
  new=ul('<b>PAAMS Document</b>: loại, số hiệu, ngày + child Dynamic Link (một tài liệu, nhiều hồ sơ)','Job kiểm toàn vẹn so SHA-256','Lưu Object Storage (app S3 cộng đồng [CẦN KIỂM])'),
  fits=['extend'],main='extend',note='File chỉ gắn một tài liệu cha; gắn nhiều hồ sơ cần DocType PAAMS Document.'),
 dict(code='D3.5',name='Theo dõi và phê duyệt của lãnh đạo',core=False,leaf='D3.5.1 tổng quan · .2 hợp đồng · .3 bảo trì · .4 rà soát · .5 phê duyệt',
  has=ul(c('Workspace'),c('Number Card'),c('Dashboard Chart'),c('Report Builder'),c('Script Report'),c('Workflow')),
  use=ul('Bảng lãnh đạo bằng Number Card, Dashboard Chart','Phê duyệt bằng Workflow action'),
  new=ul('4 Script Report: hợp đồng theo mức, bảo trì, rà soát, tổng quan'),
  fits=['config'],main='config',note='Không DocType mới; Script Report là mã báo cáo nhỏ nhưng thuộc cấu hình.'),
 dict(code='D3.6',name='Quản trị hệ thống',core=False,leaf='D3.6.1 đăng nhập · .2 tài khoản · .3 phân quyền · .4 tham số · .5 nhật ký kiểm toán bất biến',
  has=ul(c('User'),c('Role'),c('Role Profile'),c('User Permission'),c('System Settings'),c('Version'),c('Activity Log'),c('Access Log')),
  use=ul('Role: PAAMS Land Officer, Asset Officer, Leader, Admin','<code>User Permission</code> theo <code>Location</code> để tách địa bàn'),
  new=ul('<b>PAAMS Settings</b> (Single): ngưỡng 90/60/30, 15 ngày, chu kỳ rà soát, ngưỡng "kế hoạch lớn"','Nhật ký không sửa/xóa: trigger PostgreSQL chặn UPDATE/DELETE + chuỗi băm'),
  fits=['config','extend'],main='extend',note='Phân quyền là cấu hình; tính bất biến của nhật ký là phần mở rộng ở tầng CSDL.'),
 dict(code='D3.7',name='Tra cứu hỏi đáp (mở rộng)',core=False,leaf='D3.7.1 hỏi đáp có trích dẫn · .2 từ chối khi không có căn cứ',
  has=ul('Không có'),
  use=ul('Chỉ dùng Role/User Permission để lọc quyền trước khi truy hồi'),
  new=ul('RAG: bảng <b>paams_chunk</b> (cột <code>vector</code>, pgvector, HNSW) cùng PostgreSQL','Lọc quyền trước khi truy hồi; trích tài liệu + số trang; không có căn cứ thì từ chối'),
  fits=['build'],main='build',note='Ngoài đề bài. Phụ thuộc kết quả Sprint 0 chạy ERPNext trên PostgreSQL.'),
 ],
 rej=[('Stock Reconciliation','Chỉ đối chiếu số lượng hàng tồn kho theo Item/Warehouse; không có khái niệm thửa đất hay công trình. [DOC, đã đối chiếu v15]'),
  ('Auto Repeat','Chỉ nhân bản một chứng từ theo lịch, không gom danh mục nhiều loại tài sản thành một đợt duy nhất theo kỳ.'),
  ('Để AI quyết định nhắc gì','Quyết định mốc hạn có hệ quả pháp lý; AI chỉ gom, xếp ưu tiên, soạn lời nhắc. Việc nhắc không phụ thuộc AI (mẫu cố định).'),
  ('Qdrant tách riêng cho D3.7','Thêm một CSDL, một bản sao lưu, một cơ chế quyền. Chọn pgvector trong cùng PostgreSQL (xem đặc tả chung mục 4).')])

for name,o in [('04-gap-D1',D1),('05-gap-D2',D2),('06-gap-D3',D3)]:
    open(f'/Users/anhnon/DUT/HTTT/docs/paams/diagrams/src/{name}.html','w').write(page(o))
