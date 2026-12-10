# Hình 4. Mapping gap D1 Quỹ đất công ích 5% với ERPNext/Frappe v15

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.
> Đã xác minh trực tiếp trên mã nguồn nhánh `version-15` (github.com/frappe/erpnext, frappe/frappe): `hooks.py`, `crm/doctype/contract/contract.py`, `assets/doctype/location/location.json`, `frappe/email/doctype/notification/notification.json`, `frappe/desk/doctype/todo/todo.json`, `frappe/core/doctype/file/file.json`.

![Mapping gap D1 Quỹ đất công ích](img/04-gap-D1.png)

## 1. Ảnh này trả lời câu hỏi gì

Với từng nhóm chức năng của D1 (D1.1 đến D1.5), ERPNext/Frappe v15 đã có gì, dùng lại được đến đâu, và dev phải viết gì trong app `paams`. Kết luận chính: D1 là phần ERPNext **gần như không có nghiệp vụ**. Ba nhóm phải xây mới (thửa đất, hợp đồng thuê, xử lý pháp lý D1.5), hai nhóm phải mở rộng (biến động, rà soát). Không nhóm nào "Dùng ngay" hay chỉ "Cấu hình". D1.5 là nhóm mở rộng ngoài đề bài, khớp Hình 1.

## 2. Cách đọc ảnh

- Dải trên cùng: số nhóm theo mức fit (5 nhóm: 2 Mở rộng, 3 Xây mới).
- Bảng 5 cột, đọc từ trái sang phải: nhóm PAAMS, thứ có sẵn (chip `code`), cách tận dụng, thứ phải làm mới (DocType mới in **đậm đỏ**), mức fit kèm ranh giới.
- Hàng viền cam có ★ là chức năng cốt lõi D1.4.
- Khung dưới bảng "Đã không chọn": bốn lựa chọn bị từ chối và lý do.

## 3. Giải thích chi tiết

### 3.1 Bảng mức nhóm

| Nhóm | Mức | Ý chính |
|---|---|---|
| D1.1 Hồ sơ thửa đất | Xây mới | `Location` chỉ là địa bàn. Thửa đất là DocType mới `PAAMS Land Parcel` |
| D1.2 Biến động hiện trạng | Mở rộng | `Version` làm vết kỹ thuật; thêm DocType có lý do bắt buộc, `on_submit` cập nhật thửa |
| D1.3 Hợp đồng cho thuê | Xây mới | `PAAMS Land Lease` + Workflow "Vòng đời hợp đồng" (có bước Lãnh đạo duyệt ký, duyệt thanh lý); không dùng `Contract` |
| D1.4 Rà soát hạn ★ | Mở rộng | Scheduler + `PAAMS Review Task`; lõi Frappe (ToDo, Notification Log) dùng lại |
| D1.5 Xử lý pháp lý (mở rộng) | Xây mới | Đấu giá, nguồn gốc đất, kiểm tra thực địa, vi phạm, thu hồi, bàn giao, bảng giá; ERPNext không có |

### 3.2 Bảng chi tiết tới chức năng lá

| Mã | Chức năng | Cơ chế Frappe/ERPNext | Việc phải làm |
|---|---|---|---|
| D1.1.1 | Thêm thửa đất | DocType engine, `Location` (is_tree, có `latitude`, `longitude`, `area`, `Geolocation`) [DOC] | Tạo `PAAMS Land Parcel`, field `to_ban_do`, `so_thua`, `dien_tich`, `loai_dat`, `hien_trang`, `dia_ban` (Link Location) |
| D1.1.2 | Cập nhật, ghi người sửa và thời điểm | `track_changes` -> `Version` [DOC] | Bật `track_changes` = 1; xem `Version` ở tab Timeline |
| D1.1.3 | Tra cứu danh sách, tổng diện tích | Report View, list filter, `Group By` sidebar | Cấu hình cột, bộ lọc; Script Report nếu cần tổng diện tích theo nhóm |
| D1.1.4 | Xem hồ sơ (hợp đồng, biến động, tài liệu) | Form dashboard (`links` trong DocType), `File` | Khai báo connection tới Land Lease, Land Status Change, PAAMS Document |
| D1.2.1 | Ghi nhận biến động, lý do bắt buộc | Submittable DocType, `reqd` | `PAAMS Land Status Change` (`thua_dat`, `hien_trang_cu`, `hien_trang_moi`, `ly_do` reqd, `bien_ban` Attach); `on_submit` ghi `hien_trang` lên thửa |
| D1.2.2 | Lịch sử biến động | List view lọc theo `thua_dat` | Cấu hình; không cần code |
| D1.2.3 | Thống kê hiện trạng, danh sách lấn chiếm | `Script Report`, `Dashboard Chart` | Script Report: số thửa, diện tích theo `hien_trang` |
| D1.3.1 | Lập dự thảo từ kết quả đấu giá, thời hạn ≤ 10 năm | Submittable DocType, `validate` | `PAAMS Land Lease` (`thua_dat`, `ben_thue_lessee`, `tu_dau_gia`, `ngay_bat_dau`, `ngay_het_han`, `gia_thue_nam`); `validate` chặn vượt `MAX_LEASE_YEARS` (10 năm, từ `PAAMS Legal Policy`); phải từ phiên đấu giá thành công hoặc văn bản chấp thuận không đấu giá |
| D1.3.2 | Cán bộ trình, Lãnh đạo duyệt ký và kích hoạt; thửa thành "đang cho thuê"; một thửa một hợp đồng hiệu lực | `Workflow`, `doc_events` | Workflow Dự thảo -> Chờ duyệt ký (PAAMS Land Officer) -> Hiệu lực (PAAMS Leader), Leader có thể trả lại; hook cập nhật thửa; `validate` kiểm không có hợp đồng Hiệu lực khác trên cùng thửa |
| D1.3.3 | Tra cứu hợp đồng | Report View, filter theo ngày hết hạn | Cấu hình |
| D1.3.4 | Theo dõi tiền thuê, không nối kho bạc | Child table | Child `PAAMS Rent Schedule` (`ky`, `so_tien`, `da_nop` Check, `ngay_nop`) |
| D1.3.5 | Thanh lý trước hạn, lý do và biên bản, lãnh đạo duyệt | `Workflow` có role duyệt | Trạng thái Thanh lý; field `ly_do_thanh_ly` bắt buộc ở transition; Attach biên bản |
| D1.3.6 | Kết thúc hợp đồng hết hạn, thửa về đất trống | `Workflow`, `doc_events` | Chuyển Hết hạn do **cán bộ** bấm; hook đưa thửa về "đất trống" |
| D1.3.7 | Lập chu kỳ mới từ hợp đồng cũ | `Make` mapped doc (`get_mapped_doc`) | Nút "Tạo hợp đồng chu kỳ mới" sao chép sang bản nháp, gán `hop_dong_truoc` |
| D1.4.1 | Quét hạn hằng ngày | `scheduler_events` (`daily`) trong `hooks.py` [DOC] | Job `paams.review.tasks.scan_lease_expiry` |
| D1.4.2 | Phân mức 90/60/30/quá hạn | `Single DocType` | Đọc ngưỡng từ `PAAMS Settings`, không hard-code |
| D1.4.3 | Một việc mỗi hợp đồng mỗi mức | Unique constraint | `PAAMS Review Task` với khóa (doctype, docname, mức, ngày hạn); `INSERT` trùng thì bỏ qua |
| D1.4.4 | Báo quá hạn lên lãnh đạo, nhắc lại mỗi tuần | `ToDo`/`assign_to`, `Notification Log` | Mức "quá hạn": báo user có role PAAMS Leader; mỗi tuần ISO gửi lại cho cán bộ được giao và lãnh đạo đến khi việc đóng (`_remind_overdue_weekly`) |
| D1.4.5 | Xử lý việc, chọn kết quả | Select field, `Workflow` hoặc status | Field `ket_qua` trên Review Task (chuẩn bị thanh lý, chuẩn bị đấu giá, đã thu hồi, đề xuất cho thuê tiếp) |
| D1.4.6 | Tự đóng việc khi hợp đồng kết thúc | `doc_events` | Hook `on_update_after_submit` trên Land Lease: đóng task còn mở |
| D1.5.1 | Tổ chức đấu giá cho thuê (mở rộng) | Submittable DocType, submit theo role | `PAAMS Land Auction` + child `PAAMS Auction Bidder`; Leader submit kết quả; hợp đồng D1.3.1 tham chiếu `tu_dau_gia` |
| D1.5.2 | Xác minh nguồn gốc sử dụng đất | Submittable DocType | `PAAMS Land Origin Review`: kết luận cấp sổ giảm quỹ, chuyển xử phạt hoặc tiếp tục theo dõi |
| D1.5.3 | Kiểm tra thực địa | Field `Geolocation`, `Attach Image` | `PAAMS Land Inspection` ghi vị trí, ảnh hiện trạng, phát hiện vi phạm |
| D1.5.4 | Lập biên bản, xử phạt vi phạm | Submittable DocType | `PAAMS Land Violation`: nhóm vi phạm, mức phạt đề xuất, thẩm quyền, hạn 60 ngày khắc phục |
| D1.5.5 | Thu hồi đất, tính khoản chi trả | Submittable DocType, `doc_events` | `PAAMS Land Recovery`: tính chi phí đầu tư còn lại, hoàn tiền thuê; submit đưa hợp đồng sang Thanh lý, ghi `PAAMS Audit Log` |
| D1.5.6 | Bàn giao mặt bằng | Submittable DocType | `PAAMS Lease Handover`: giao đất mới hoặc thu hồi mặt bằng sạch |
| D1.5.7 | Bảng giá đất, hệ số K | DocType danh mục, quyền theo role | `PAAMS Land Price Table`, `PAAMS Land Price K Factor`; chỉ PAAMS Admin sửa |
| D1.5.8 | Nhắc mốc pháp lý | `scheduler_events` (`daily`) | Job `scan_cpi_milestone`, `scan_idle_land`, `scan_overdue_rent`, `scan_60_day_deadlines`, dùng lại `PAAMS Review Task` |

## 4. Quyết định thiết kế và lý do

1. **Xây `PAAMS Land Parcel` thay vì dùng `Asset`.** `Asset` (v15) bắt buộc `item_code`, `company`, `location`, `purchase_date` và gắn khấu hao, kế toán [DOC]. Đất công ích không có các thuộc tính đó. Đánh đổi: không dùng được báo cáo Asset, nhưng tránh ép dữ liệu giả. [SL]
2. **`Location` làm địa bàn, không làm thửa.** Location là cây, có tọa độ và diện tích, hợp để Xã -> Thôn/Tổ. Dùng làm trục `User Permission` (D3.6).
3. **Vòng đời hợp đồng chỉ do con người chuyển.** Cảnh báo 90/60/30 là Review Task, không phải trạng thái hợp đồng. Ký và thanh lý có bước chờ Lãnh đạo duyệt, tách quyền lập và quyền duyệt.
4. **Rà soát bằng bảng riêng `PAAMS Review Task`** để chống trùng, ghi kết quả, leo thang, và dùng chung cho D2.4, D3.1.

Phương án khác: mua phần mềm quản lý đất đai có sẵn. Không chọn vì đề bài là tích hợp ERP + AI rà soát trên một nền, và dữ liệu cần dùng chung với D2, D3. [SL] Điều kiện đúng ngược lại: nếu xã đã có phần mềm địa chính chính thức, cần tích hợp thay vì nhập lại.

## 5. Danh sách DocType, field, hook mới của phân hệ (đủ để dev bắt đầu)

| Loại | Tên | Chi tiết |
|---|---|---|
| DocType | **PAAMS Land Parcel** | `to_ban_do` Data, `so_thua` Data, `dia_ban` Link Location, `dien_tich` Float, `loai_dat` Select, `hien_trang` Select (Đang cho thuê, Đất trống, Bị lấn chiếm, Sử dụng công cộng), `track_changes`=1; unique (`to_ban_do`, `so_thua`, `dia_ban`) |
| DocType | **PAAMS Land Status Change** | submittable; `thua_dat` Link, `hien_trang_cu` (read only), `hien_trang_moi`, `ly_do` reqd, `bien_ban` Attach, `ngay` |
| DocType | **PAAMS Land Lease** | submittable + Workflow; `thua_dat`, `ben_thue`, `cccd_ben_thue` (nhạy cảm, che khi gửi AI), `ngay_bat_dau`, `ngay_het_han`, `gia_thue`, `hop_dong_truoc` Link, `rent_schedule` Table |
| Child | **PAAMS Rent Schedule** | `ky`, `so_tien`, `da_nop`, `ngay_nop` |
| Dùng chung | **PAAMS Review Task** | `reference_doctype`, `reference_name` (Dynamic Link), `level`, `due_date`, `status`, `outcome`, `skip_reason`, `assigned_to`, `dedup_key` (unique = doctype + name + level + due_date). Tên field chốt theo tài liệu 08 mục 4.2 |
| Single | **PAAMS Settings** | `nguong_thong_bao`=90, `nguong_canh_bao`=60, `nguong_khan_cap`=30 |
| Workflow | Land Lease | "Vòng đời hợp đồng": Dự thảo -> Chờ duyệt ký -> Hiệu lực -> Hết hạn, hoặc Chờ duyệt thanh lý -> Thanh lý -> Lưu trữ; duyệt ký và duyệt thanh lý cần role PAAMS Leader |
| Hook | `scheduler_events.daily` | `paams.review.tasks.scan_lease_expiry`; D1.5.8: `scan_cpi_milestone`, `scan_idle_land`, `scan_overdue_rent`, `scan_60_day_deadlines` |
| DocType (D1.5) | **PAAMS Land Auction**, **PAAMS Lessee**, **PAAMS Land Origin Review**, **PAAMS Land Inspection**, **PAAMS Land Violation**, **PAAMS Land Recovery**, **PAAMS Lease Handover**, **PAAMS Land Price Table**, **PAAMS Land Price K Factor**, **PAAMS Legal Policy** | Mở rộng pháp lý; tham số luật (`MAX_LEASE_YEARS`...) đọc từ `PAAMS Legal Policy` theo ngày hiệu lực |
| Hook | `doc_events["PAAMS Land Lease"]` | `validate` (≤ `MAX_LEASE_YEARS` = 10 năm, một hiệu lực mỗi thửa, phải từ đấu giá), `on_submit`/`on_update_after_submit` (đồng bộ thửa, đóng task) |
| Hook | `doc_events["PAAMS Land Status Change"]` | `on_submit` cập nhật `hien_trang` thửa |
| Role | PAAMS Land Officer, PAAMS Leader | User Permission theo `Location` |

## 6. Đã không chọn

| Phương án | Lý do không chọn |
|---|---|
| **ERPNext `Contract`** | Party chỉ `Customer`/`Supplier`/`Employee`; trạng thái `Unsigned`/`Active`/`Inactive`. Job `erpnext.crm.doctype.contract.contract.update_status_for_contracts` chạy hằng ngày (trong `daily_maintenance`) và tự đặt `status` theo `start_date`, `end_date` [DOC, đã đối chiếu mã v15]. Điều này mâu thuẫn với ràng buộc "rà soát tự động không tự đổi trạng thái hợp đồng". Ghi chú: job chỉ tác động hợp đồng `is_signed` và submitted; ngay cả vậy, vòng đời của PAAMS (Thanh lý, Lưu trữ) không khớp. |
| `Sales Invoice`, `Payment Entry` | Kéo theo kế toán và thuế; đề bài không kết nối kho bạc. Chỉ cần cờ nộp/chưa nộp trong `PAAMS Rent Schedule`. Rủi ro kế toán kép. |
| `Notification` (Days Before) | Frappe có sự kiện `Days Before`/`Days After` trên field ngày [DOC]. Nhưng chỉ gửi thông báo, không chống trùng theo mức, không ghi kết quả xử lý, không leo thang có điều kiện. Dùng làm kênh gửi, không làm bộ quét. |
| `Auto Repeat` cho chu kỳ mới | Nhân bản tự động theo lịch. D1.3.7 phải chờ kết quả đấu giá hoặc quyết định cho thuê tiếp, nên do con người bấm. |
| `Asset` cho thửa đất | Xem mục 4.1. |
| Mua phần mềm địa chính | Xem mục 4. |

## 7. Truy vết về đề bài

| Yêu cầu đề bài | Phần tử trong ảnh |
|---|---|
| Lập hồ sơ, theo dõi hiện trạng quỹ đất 5% | Hàng D1.1, D1.2 |
| AI Agent tự động rà soát thời hạn hợp đồng thuê đất | Hàng D1.3 (nguồn dữ liệu), D1.4 ★ (quét), D3.2 (nhắc) |
| Pháp lý cho thuê đất công ích (ngoài đề bài) | Hàng D1.5 |

## 8. Rủi ro, giả định, câu hỏi mở

- Tên hàm `update_status_for_contracts` và vị trí trong `daily_maintenance` đã đối chiếu ở `version-15`; có thể đổi ở bản sau.
- `Location` thuộc module Assets của ERPNext, không phải Frappe lõi; cần ERPNext cài sẵn [DOC].
- Dữ liệu tọa độ hay ranh giới thửa: `Location` chỉ có điểm (lat/long) và `Geolocation`; chưa có bản đồ địa chính GIS. [CẦN KIỂM] nhu cầu.
- Hợp đồng quá hạn nhắc một lần hay định kỳ: câu hỏi mở ở `require/README.md`.
- Hiệu năng quét hằng ngày: ít (vài trăm hợp đồng/xã), không phải vấn đề. [SL]

## 9. Câu hỏi phản biện thường gặp

<details><summary>Vì sao không dùng ERPNext Contract cho hợp đồng thuê đất?</summary>

Vì job hằng ngày của Contract tự đổi `status` theo ngày, trái ràng buộc không tự đổi trạng thái; và party không có bên thuê là công dân. Tự xây thì kiểm soát được vòng đời.
</details>

<details><summary>Notification Days Before đã báo hết hạn rồi, sao còn xây job?</summary>

Notification không chống trùng theo mức, không có kết quả xử lý, không leo thang. Cần Review Task để cán bộ xử lý và lãnh đạo giám sát.
</details>

<details><summary>Vì sao PAAMS Land Lease là submittable?</summary>

Để khóa nội dung khi hiệu lực, mọi thay đổi sau đó đi qua workflow hoặc `update_after_submit` có ghi vết. [SL]
</details>

<details><summary>Có cần Sales Invoice để theo dõi tiền thuê không?</summary>

Không. Đề bài không kết nối kho bạc; Rent Schedule đủ cho nộp/chưa nộp và tránh kế toán kép.
</details>

<details><summary>Fit D1.1 là Xây mới, vậy "tận dụng Frappe" ở đâu?</summary>

Ở nền: DocType engine, `Version`, `File`, `Location`, `User Permission`, form và list tự sinh. Phần mới chỉ là mô hình dữ liệu và ràng buộc.
</details>

## Nguồn

- `require/README.md` mục D1; `docs/paams/_dac-ta-chung.md` mục 2, 3. [Đề bài, đặc tả]
- github.com/frappe/erpnext (version-15): `erpnext/hooks.py`, `erpnext/crm/doctype/contract/contract.py`, `erpnext/assets/doctype/location/location.json`. [DOC]
- github.com/frappe/frappe (version-15): `notification.json`, `todo.json`, `file.json`. [DOC]

## Bản rút gọn cho slide

![Bản slide gap D1](img/04b-gap-D1-slide.png)

Ảnh 16:9 (1920×1080), chỉ giữ tên nhóm, DocType chính và mức đáp ứng. Sinh bằng `diagrams/gen-gap-slide.py`.
