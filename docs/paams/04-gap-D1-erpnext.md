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
| D1.1.1 | Thêm thửa đất | DocType engine, `Location` (is_tree, có `latitude`, `longitude`, `area`, `Geolocation`) [DOC] | Tạo `PAAMS Land Parcel` (autoname `THUA-{#####}`): `to_ban_do`, `so_thua`, `dia_ban` (Link Location), `unit_type` (Xa/Phuong/DacKhuDoThi), `dien_tich`, `dien_tich_con_lai` (quỹ 5% còn lại), `loai_dat` (Đất trồng lúa / Đất nông nghiệp khác / Đất nuôi trồng thủy sản), `legal_status`, `physical_status`, `geolocation`. `validate` chặn diện tích ≤ 0 và trùng (`to_ban_do`, `so_thua`, `dia_ban`) |
| D1.1.2 | Cập nhật, ghi người sửa và thời điểm | `track_changes` -> `Version` [DOC] | `track_changes` = 1 trên Land Parcel (và nhiều DocType PAAMS khác); xem `Version` ở tab Timeline. `physical_status` không sửa trực tiếp được: chỉ đổi qua Land Status Change hoặc Land Lease (cờ `allow_physical_status_change`) |
| D1.1.3 | Tra cứu danh sách, tổng diện tích | Report View, list filter, `Group By` sidebar | Report View/list filter của Desk dùng như mặc định. Tổng diện tích theo hiện trạng: hàm whitelisted `land_status_report` (`paams_core/reports.py`; số thửa, `dien_tich`, `dien_tich_con_lai` theo `physical_status`), React dashboard gọi qua `get_dashboard_summary`. Không có Script Report |
| D1.1.4 | Xem hồ sơ (hợp đồng, biến động, tài liệu) | Form dashboard (`links` trong DocType), `File` | Chưa cài đặt Form dashboard (`links` rỗng ở mọi DocType). Thay bằng API `get_land_parcel_detail` (`paams_core/api.py`) gom hợp đồng, biến động, kiểm tra thực địa, vi phạm, đấu giá của một thửa cho React. Tệp đính kèm là field `Attach` trên từng DocType |
| D1.2.1 | Ghi nhận biến động, lý do bắt buộc | Submittable DocType, `reqd` | `PAAMS Land Status Change` (`thua_dat`, `hien_trang_cu` read only tự lấy từ thửa, `hien_trang_moi` Select 5 giá trị của `physical_status`, `ly_do` reqd, `bien_ban` Attach, `ngay_bien_dong`); `on_submit` (controller) ghi `physical_status` lên thửa; `validate` chặn đổi khi thửa đang có hợp đồng Hiệu lực; chuyển đất sang công trình (`chuyen_sang_cong_trinh`) tạo `Asset`; hiện trạng `Encroached_Pre2014` tự mở `PAAMS Land Origin Review` |
| D1.2.2 | Lịch sử biến động | List view lọc theo `thua_dat` | List view lọc theo `thua_dat`; `get_land_parcel_detail` trả danh sách biến động cho React; không cần code thêm |
| D1.2.3 | Thống kê hiện trạng, danh sách lấn chiếm | Hàm whitelisted, React dashboard | `land_status_report` thống kê số thửa, diện tích theo `physical_status` (gồm `Encroached_Pre2014`, `Encroached_Post2014`). Không có Script Report, Dashboard Chart, Number Card |
| D1.3.1 | Lập dự thảo từ kết quả đấu giá, thời hạn ≤ 10 năm | Submittable DocType, `validate` | `PAAMS Land Lease` (`thua_dat`, `tu_dau_gia`, `ben_thue_lessee`, `ngay_bat_dau`, `ngay_het_han`, `gia_thue_nam`, `lease_term_years` tự tính); `validate` chặn vượt `MAX_LEASE_YEARS` (mặc định 10 năm, đọc từ `PAAMS Legal Policy` theo `ngay_bat_dau`), chỉ cho thửa `Active_5Percent_Fund` + `Vacant_Clean`, `payment_mode` = Annual, bên thuê là cá nhân địa phương, không bị cấm đấu giá. Phải có `tu_dau_gia` là phiên đã submit với `ket_qua_phien` = `Thanh_Cong`, đúng thửa, đúng người trúng; hoặc `cho_thue_khong_dau_gia_12m` kèm `so_vb_chap_thuan_khong_dg` trong cửa sổ 12 tháng của phiên không thành |
| D1.3.2 | Cán bộ trình, Lãnh đạo duyệt ký và kích hoạt; thửa thành "đang cho thuê"; một thửa một hợp đồng hiệu lực | `Workflow`, controller | Workflow Dự thảo -> Chờ duyệt ký (PAAMS Land Officer trình) -> Hiệu lực (PAAMS Leader duyệt; Leader có thể "Trả lại sửa"). Trạng thái Hiệu lực ứng với `docstatus` 1 nên duyệt ký cũng là submit; `on_submit` trong controller đặt `physical_status` = `Leased` (không qua `doc_events`). `validate` kiểm không có hợp đồng Hiệu lực khác trên cùng thửa |
| D1.3.3 | Tra cứu hợp đồng | Report View, filter theo ngày hết hạn | Report View/filter; hàm whitelisted `lease_expiry_report` trả hợp đồng kèm `days_left` cho React |
| D1.3.4 | Theo dõi tiền thuê, không nối kho bạc | Child table | Child `PAAMS Rent Schedule` (`ky_thu`, `han_nop`, `so_tien_phai_nop`, `trang_thai` Chua_Nop/Da_Nop/Mien_Giam/Qua_Han, `so_bien_lai_nsnn`, `ngay_nop`, `tien_cham_nop`, `rent_exemption_decision_id`, `tien_dat_coc_doi_tru`, `so_tien_thuc_nop`); `validate` tự sinh kỳ thu theo năm; `Da_Nop` bắt buộc có `so_bien_lai_nsnn`, `Mien_Giam` bắt buộc có quyết định miễn/giảm. Báo cáo: `rent_collection_report` |
| D1.3.5 | Thanh lý trước hạn, lý do và biên bản, lãnh đạo duyệt | `Workflow` có role duyệt | Workflow: Hiệu lực -> Chờ duyệt thanh lý (Officer đề xuất) -> Thanh lý (Leader duyệt) hoặc "Từ chối Thanh lý" về Hiệu lực. Có field `ly_do_ket_thuc`, `ly_do_thanh_ly`, `bien_ban_thanh_ly` (Attach) nhưng chưa cài đặt việc bắt buộc nhập ở transition. Controller chỉ chặn sang Thanh lý khi còn kỳ thu `Chua_Nop`/`Qua_Han`, hoặc chưa có `PAAMS Lease Handover` `Thu_Hoi_Mat_Bang_Sach` đã submit (trừ `ly_do_ket_thuc` = `Thu_Hoi`) |
| D1.3.6 | Kết thúc hợp đồng hết hạn, thửa về đất trống | `Workflow`, controller | Chuyển Hết hạn do **cán bộ** (PAAMS Land Officer) bấm "Đánh dấu Hết hạn". Controller `on_update_after_submit`: nếu không còn kỳ thu chưa nộp và đã bàn giao sạch thì thửa về `Vacant_Clean` (ghi `vacant_since_date`), ngược lại `Expired_Unreturned`. Sang Thanh lý cũng về `Vacant_Clean` |
| D1.3.7 | Lập chu kỳ mới từ hợp đồng cũ | `Make` mapped doc (`get_mapped_doc`) | Chưa cài đặt nút "Tạo hợp đồng chu kỳ mới" và `get_mapped_doc`. Chỉ có field `hop_dong_truoc` (Link) để cán bộ tự gán khi lập hợp đồng mới |
| D1.4.1 | Quét hạn hằng ngày | `scheduler_events` (`daily`) trong `hooks.py` [DOC] | Job `paams.review.tasks.scan_lease_expiry`, chỉ quét hợp đồng `docstatus` 1 và `workflow_state` = "Hiệu lực" |
| D1.4.2 | Phân mức 90/60/30/quá hạn | `Single DocType` | Đọc ngưỡng từ `PAAMS Settings` (`lease_notice_days` 90, `lease_warning_days` 60, `lease_urgent_days` 30), không hard-code. Mức `level`: `Thong_Bao`, `Canh_Bao`, `Khan_Cap`, `Qua_Han` |
| D1.4.3 | Một việc mỗi hợp đồng mỗi mức | Unique constraint | `PAAMS Review Task` có `dedup_key` (unique, read only) = `reference_doctype\|reference_name\|level\|due_date`; `create_task_ex` (`review/common.py`) tìm trước, và bắt `DuplicateEntryError` khi `INSERT` trùng |
| D1.4.4 | Báo quá hạn lên lãnh đạo, nhắc lại mỗi tuần | `ToDo`/`assign_to`, `Notification Log` | Việc được giao cho cán bộ qua `frappe.desk.form.assign_to` (tạo `ToDo`) kèm `Notification Log`. Mức `Qua_Han` đặt `escalated_to_leader` = 1 và gửi `Notification Log` cho **một** user có role PAAMS Leader (user đầu tiên tìm được, khác người được giao). Từ tuần ISO thứ hai, `_remind_overdue_weekly` gửi lại cho người được giao và lãnh đạo khi việc còn `Mo`/`Dang_Xu_Ly` (chống trùng theo mã tuần trong tiêu đề) |
| D1.4.5 | Xử lý việc, chọn kết quả | Select field, `Workflow` hoặc status | Field `status` (`Mo`, `Dang_Xu_Ly`, `Da_Xong`, `Bo_Qua`) và `outcome` trên Review Task (`Chuan_Bi_Thanh_Ly`, `Chuan_Bi_Dau_Gia`, `Da_Thu_Hoi`, `De_Xuat_Cho_Thue_Tiep`, `Da_Kiem_Tra`); `skip_reason` khi bỏ qua. Không dùng Workflow |
| D1.4.6 | Tự đóng việc khi hợp đồng kết thúc | `doc_events` | `doc_events["PAAMS Land Lease"]`: `on_update_after_submit` và `on_cancel` -> `close_tasks_if_lease_ended`; khi `workflow_state` là Hết hạn/Thanh lý/Lưu trữ hoặc `docstatus` = 2 thì đặt mọi task còn mở thành `Da_Xong` |
| D1.5.1 | Tổ chức đấu giá cho thuê (mở rộng) | Submittable DocType, submit theo role | `PAAMS Land Auction` + child `PAAMS Auction Bidder`; chỉ PAAMS Leader (và Admin) có quyền submit, Officer chỉ tạo/sửa; `validate` kiểm trần phí đấu giá, tỷ lệ đặt trước 5-20%, người bị cấm, và `Thanh_Cong` cần ≥ 2 người trả giá hợp lệ; hợp đồng D1.3.1 tham chiếu `tu_dau_gia` |
| D1.5.2 | Xác minh nguồn gốc sử dụng đất | Submittable DocType | `PAAMS Land Origin Review`: `ket_luan` = `Du_DK_Cap_So_Giam_Quy` (đưa `dien_tich_con_lai` về 0), `Thuoc_Quy_5_Chuyen_Xu_Phat` (đặt `legal_status` `Active_5Percent_Fund`) hoặc `Tiep_Tuc_Theo_Doi`; tự mở từ Land Status Change khi lấn chiếm trước 2014 |
| D1.5.3 | Kiểm tra thực địa | Field `Geolocation`, `Attach Image` | `PAAMS Land Inspection` (không submittable): `geolocation`, `anh_hien_trang`, `phat_hien_vi_pham` (Khong/Lan_Chiem/Sai_Muc_Dich/Cho_Thue_Lai/Bo_Hoang); với đất trồng lúa, vượt ngưỡng (`ty_le_ha_mat_bang`, `do_sau_cm`, `anh_thuy_loi_lien_ke`) thì tự nâng thành `Sai_Muc_Dich` |
| D1.5.4 | Lập biên bản, xử phạt vi phạm | Submittable DocType | `PAAMS Land Violation`: `nhom_vi_pham` (Lan_Chiem_D13, Sai_Muc_Dich_D8_10, Cho_Thue_Lai_D18, Bo_Hoang_D24), `muc_phat_co_ban` -> `muc_phat_de_xuat` (hệ số địa bàn, hệ số chủ thể), `tham_quyen` (vượt trần thì chuyển cấp tỉnh, chặn submit), hạn 60 ngày khắc phục `ngay_het_han_60_ngay` cho Bo_Hoang_D24 |
| D1.5.5 | Thu hồi đất, tính khoản chi trả | Submittable DocType, controller | `PAAMS Land Recovery`: tính `chi_phi_dau_tu_con_lai`, `hoan_tra_tien_thue_tra_truoc`, `tong_chi_tra` (`land_compensation` luôn 0); thông báo ≥ `RECOVERY_NOTICE_DAYS` (60) ngày; `on_submit` đặt `ly_do_ket_thuc` = `Thu_Hoi` và `workflow_state` = Thanh lý trực tiếp bằng `db.set_value` (không qua transition Workflow), giảm `dien_tich_con_lai`, ghi `PAAMS Audit Log` |
| D1.5.6 | Bàn giao mặt bằng | Submittable DocType | `PAAMS Lease Handover` (`loai_ban_giao`: `Giao_Dat_Moi` hoặc `Thu_Hoi_Mat_Bang_Sach`); bản `Thu_Hoi_Mat_Bang_Sach` đã submit là điều kiện thanh lý hợp đồng |
| D1.5.7 | Bảng giá đất, hệ số K | DocType danh mục, quyền theo role | `PAAMS Land Price Table` (`don_gia_m2`), `PAAMS Land Price K Factor` (`he_so_k`); chỉ PAAMS Admin ghi, các role khác đọc; Land Auction tính `gia_khoi_diem` = đơn giá × hệ số K × `dien_tich_con_lai` nếu chưa nhập |
| D1.5.8 | Nhắc mốc pháp lý | `scheduler_events` (`daily`) | Job `scan_cpi_milestone` (hợp đồng > 5 năm, tháng `cpi_remind_month` = 57), `scan_idle_land` (`Vacant_Clean` quá `idle_land_days` = 90), `scan_overdue_rent` (kỳ thu quá hạn, `Compliance_Notice`), `scan_60_day_deadlines` (thu hồi, bỏ hoang Đ.24); dùng lại `PAAMS Review Task` |

## 4. Quyết định thiết kế và lý do

1. **Xây `PAAMS Land Parcel` thay vì dùng `Asset`.** `Asset` (v15) bắt buộc `item_code`, `company`, `location`, `purchase_date` và gắn khấu hao, kế toán [DOC]. Đất công ích không có các thuộc tính đó. Đánh đổi: không dùng được báo cáo Asset, nhưng tránh ép dữ liệu giả. [SL]
2. **`Location` làm địa bàn, không làm thửa.** Location là cây, có tọa độ và diện tích, hợp để Xã -> Thôn/Tổ. Dùng làm trục `User Permission` (D3.6).
3. **Vòng đời hợp đồng chỉ do con người chuyển.** Cảnh báo 90/60/30 là Review Task, không phải trạng thái hợp đồng. Ký và thanh lý có bước chờ Lãnh đạo duyệt, tách quyền lập và quyền duyệt.
4. **Rà soát bằng bảng riêng `PAAMS Review Task`** để chống trùng, ghi kết quả, leo thang, và dùng chung cho D2.4, D3.1.

Phương án khác: mua phần mềm quản lý đất đai có sẵn. Không chọn vì đề bài là tích hợp ERP + AI rà soát trên một nền, và dữ liệu cần dùng chung với D2, D3. [SL] Điều kiện đúng ngược lại: nếu xã đã có phần mềm địa chính chính thức, cần tích hợp thay vì nhập lại.

## 5. Danh sách DocType, field, hook mới của phân hệ (đủ để dev bắt đầu)

| Loại | Tên | Chi tiết |
|---|---|---|
| DocType | **PAAMS Land Parcel** | `to_ban_do` Data, `so_thua` Data, `dia_ban` Link Location, `unit_type` Select, `dien_tich` Float, `dien_tich_con_lai` Float (read only), `loai_dat` Select (Đất trồng lúa, Đất nông nghiệp khác, Đất nuôi trồng thủy sản), `legal_status` Select (`Active_5Percent_Fund`, `Origin_Unverified`, `Converted_Public_Facility`), `physical_status` Select (`Vacant_Clean`, `Leased`, `Encroached_Pre2014`, `Encroached_Post2014`, `Expired_Unreturned`; read only), `geolocation`, `track_changes`=1; trùng (`to_ban_do`, `so_thua`, `dia_ban`) bị chặn trong `validate`, không phải ràng buộc DB |
| DocType | **PAAMS Land Status Change** | submittable; `thua_dat` Link, `hien_trang_cu` Data (read only), `hien_trang_moi` Select, `ly_do` Small Text reqd, `bien_ban` Attach, `ngay_bien_dong` |
| DocType | **PAAMS Land Lease** | submittable + Workflow; `thua_dat`, `tu_dau_gia` Link Land Auction, `ben_thue_lessee` Link PAAMS Lessee, `ben_thue` Data reqd (tự điền từ Lessee), `cccd_ben_thue` (nhạy cảm, che khi gửi AI), `ngay_bat_dau`, `ngay_het_han`, `gia_thue_nam`, `hop_dong_truoc` Link, `rent_schedule` Table |
| Child | **PAAMS Rent Schedule** | `ky_thu`, `han_nop`, `so_tien_phai_nop`, `trang_thai`, `so_bien_lai_nsnn`, `ngay_nop`, `tien_cham_nop`, `rent_exemption_decision_id`, `tien_dat_coc_doi_tru`, `so_tien_thuc_nop` |
| Dùng chung | **PAAMS Review Task** | `task_type`, `level`, `status`, `due_date`, `reference_doctype`, `reference_name` (Dynamic Link), `dia_ban`, `assigned_to`, `escalated_to_leader`, `outcome`, `skip_reason`, `notes`, `dedup_key` (unique = doctype + name + level + due_date). Tên field chốt theo tài liệu 08 mục 4.2 |
| Single | **PAAMS Settings** | D1: `lease_notice_days`=90, `lease_warning_days`=60, `lease_urgent_days`=30, `idle_land_days`=90, `cpi_remind_month`=57 (các field khác phục vụ D2, D3, AI) |
| Workflow | Land Lease | "Vòng đời hợp đồng": Dự thảo -> Chờ duyệt ký -> Hiệu lực; từ Hiệu lực sang Hết hạn (Officer) hoặc Chờ duyệt thanh lý -> Thanh lý (Leader); Hết hạn và Thanh lý -> Lưu trữ. Duyệt ký, duyệt/từ chối thanh lý cần role PAAMS Leader; trình, đề xuất thanh lý, đánh dấu hết hạn, lưu trữ do PAAMS Land Officer |
| Hook | `scheduler_events.daily` | `paams.review.tasks.scan_lease_expiry`; D1.5.8: `scan_cpi_milestone`, `scan_idle_land`, `scan_overdue_rent`, `scan_60_day_deadlines` (cùng danh sách còn có job của D2, D3) |
| DocType (D1.5) | **PAAMS Land Auction**, **PAAMS Lessee**, **PAAMS Land Origin Review**, **PAAMS Land Inspection**, **PAAMS Land Violation**, **PAAMS Land Recovery**, **PAAMS Lease Handover**, **PAAMS Land Price Table**, **PAAMS Land Price K Factor**, **PAAMS Legal Policy** | Mở rộng pháp lý; tham số luật (`MAX_LEASE_YEARS`...) đọc từ `PAAMS Legal Policy` theo ngày hiệu lực |
| Hook | `doc_events["PAAMS Land Lease"]` | Chỉ `on_update_after_submit` và `on_cancel` -> `close_tasks_if_lease_ended` (đóng task). Ràng buộc `validate` (≤ `MAX_LEASE_YEARS`, một hiệu lực mỗi thửa, phải từ đấu giá) và `on_submit`/`on_update_after_submit` đồng bộ thửa nằm trong controller `paams_land_lease.py` |
| Controller | `PAAMS Land Status Change` | Không có `doc_events`; `validate` và `on_submit` trong controller cập nhật `physical_status` thửa |
| Role | PAAMS Land Officer, PAAMS Leader (cùng PAAMS Asset Officer, PAAMS Admin, PAAMS AI) | Role tạo bằng fixture `Role`; việc rà soát giao theo User Permission `Location` của cán bộ (`_find_assignee_for_role_and_location`); API whitelisted đọc qua `get_list` có kiểm quyền |

## 6. Đã không chọn

| Phương án | Lý do không chọn |
|---|---|
| **ERPNext `Contract`** | Party chỉ `Customer`/`Supplier`/`Employee`; trạng thái `Unsigned`/`Active`/`Inactive`. Job `erpnext.crm.doctype.contract.contract.update_status_for_contracts` chạy hằng ngày (trong `daily_maintenance`) và tự đặt `status` theo `start_date`, `end_date` [DOC, đã đối chiếu mã v15]. Điều này mâu thuẫn với ràng buộc "rà soát tự động không tự đổi trạng thái hợp đồng". Ghi chú: job chỉ tác động hợp đồng `is_signed` và submitted; ngay cả vậy, vòng đời của PAAMS (Thanh lý, Lưu trữ) không khớp. |
| `Sales Invoice`, `Payment Entry` | Kéo theo kế toán và thuế; đề bài không kết nối kho bạc. Chỉ cần cờ nộp/chưa nộp trong `PAAMS Rent Schedule`. Rủi ro kế toán kép. |
| `Notification` (Days Before) | Frappe có sự kiện `Days Before`/`Days After` trên field ngày [DOC]. Nhưng chỉ gửi thông báo, không chống trùng theo mức, không ghi kết quả xử lý, không leo thang có điều kiện. Dùng làm kênh gửi, không làm bộ quét. |
| `Auto Repeat` cho chu kỳ mới | Nhân bản tự động theo lịch. D1.3.7 phải chờ kết quả đấu giá hoặc quyết định cho thuê tiếp, nên do con người thực hiện (hiện chưa có nút; gán tay `hop_dong_truoc`). |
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
- Dữ liệu tọa độ hay ranh giới thửa: `Location` chỉ có điểm (lat/long) và `Geolocation`; `PAAMS Land Parcel` có field `geolocation` và API `get_land_parcel_map_data` cho bản đồ React; chưa có bản đồ địa chính GIS. [CẦN KIỂM] nhu cầu ranh giới đa giác.
- Hợp đồng quá hạn nhắc một lần hay định kỳ: đã chốt trong mã là nhắc lại hằng tuần (`_remind_overdue_weekly`) đến khi việc đóng; câu hỏi gốc ở `require/README.md`.
- Hiệu năng quét hằng ngày: ít (vài trăm hợp đồng/xã), không phải vấn đề. [SL]

## 9. Câu hỏi phản biện thường gặp

<details><summary>Vì sao không dùng ERPNext Contract cho hợp đồng thuê đất?</summary>

Vì job hằng ngày của Contract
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

Ảnh 16:9 (1800×1013, cùng cỡ header với ảnh phân rã 01–03). Mỗi nhóm chia 3 cột: **Tận dụng** (dùng nguyên ERPNext/Frappe), **Điều chỉnh** (cấu hình, Workflow, Custom Field), **Làm mới** (code trong app `paams`). Chỉ dùng màu của ảnh phân rã: ★ nền cam là nhóm cốt lõi, khung nét đứt là nhóm mở rộng. Nội dung đã đối chiếu với mã nguồn `app/paams`. Sinh bằng `diagrams/gen-gap-slide.py`, render bằng `diagrams/render.sh <src> <png> 1800`.
