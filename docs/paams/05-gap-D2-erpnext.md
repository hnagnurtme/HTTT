# Hình 5. Mapping gap D2 Tài sản công (hạ tầng và thiết bị) với ERPNext/Frappe v15

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.
> Đã xác minh trên mã nguồn `version-15` (github.com/frappe/erpnext): `assets/doctype/asset/asset.json` và `asset.py`, `asset_maintenance/`, `asset_maintenance_task/`, `asset_maintenance_log/` (json và py), `asset_movement/`, `asset_movement_item/`, `asset_repair/`, `asset_maintenance_team/`, `location/`, `hooks.py`.

![Mapping gap D2 Tài sản công](img/05-gap-D2.png)

## 1. Ảnh này trả lời câu hỏi gì

D2 là phần ERPNext **có lõi sẵn** (module Assets). Ảnh trả lời: dùng lại được bao nhiêu, thiếu gì (field, hook, vài DocType), và vì sao cảnh báo bảo trì vẫn phải tự viết dù ERPNext có trạng thái Overdue.

## 2. Cách đọc ảnh

Giống Hình 4: dải tóm tắt, bảng 5 cột, hàng ★ là D2.4, khung "Đã không chọn". Nhóm ghi hai badge (Cấu hình + Mở rộng) được đếm vào mức cao hơn, nên dải tóm tắt hiển thị 5 nhóm Mở rộng; phần Cấu hình (Custom Field, Workflow) vẫn có trong cột 4 của D2.1 đến D2.3.

## 3. Giải thích chi tiết

### 3.1 Điều đã xác minh về module Assets (v15)

- `Asset`: submittable, `track_changes`; field bắt buộc `asset_name`, `item_code`, `company`, `location`, `purchase_date` [DOC]. Có `is_existing_asset`, `custodian` (Employee), `department`, `maintenance_required`, `disposal_date`, `journal_entry_for_scrap`, status gồm `In Maintenance`, `Scrapped`. **Không có field `serial_no`** (chỉ có `asset_owner_company`, `image`).
- `Asset Maintenance` (không submittable) có child `Asset Maintenance Task`: `maintenance_task`, `maintenance_type` (Preventive Maintenance/Calibration), `maintenance_status` (Planned/Overdue/Cancelled), `start_date`, `periodicity` (Daily ... 3 Yearly), `end_date`, `assign_to`, `next_due_date`, `last_completion_date`.
- `Asset Maintenance Log`: **submittable**, `track_changes`; `due_date`, `completion_date`, `maintenance_status` (Planned/Completed/Cancelled/Overdue), `has_certificate`, `certificate_attachement`, `actions_performed`. `validate` đặt `Overdue` nếu `due_date` đã qua và chưa Completed/Cancelled; bắt buộc `completion_date` khi Completed. Khi Completed, `update_maintenance_task` tính `next_due_date` bằng `calculate_next_due_date` [DOC].
- Job hằng ngày `update_asset_maintenance_log_status` (trong `daily_maintenance`) đặt `Overdue` cho Log `Planned` có `due_date` < hôm nay.
- `Asset Movement`: submittable, `purpose` Issue/Receipt/Transfer/Transfer and Issue; dòng `Asset Movement Item` có `source_location`, `target_location`, `from_employee`, `to_employee`. **Không có field phòng ban** [DOC].
- `Asset Repair`: submittable; `failure_date`, `completion_date`, `repair_status`, `repair_cost`, `capitalize_repair_cost`, ... [DOC].

### 3.2 Bảng mức nhóm

| Nhóm | Mức | Ý chính |
|---|---|---|
| D2.1 Hạ tầng | Cấu hình + Mở rộng | Asset + Asset Category; Custom Field `paams_*`; `PAAMS Condition Assessment` (`on_update` gửi Notification Log gợi ý kế hoạch) |
| D2.2 Thiết bị | Cấu hình + Mở rộng | Asset + Asset Movement; thêm `paams_serial_no` duy nhất (hook `validate`), QR SVG |
| D2.3 Bảo trì | Cấu hình + Mở rộng | Asset Maintenance/Log; thêm `paams_chi_phi`, `paams_ly_do_doi_huy`; Workflow "Duyệt kế hoạch bảo trì lớn" |
| D2.4 Rà soát ★ | Mở rộng | Job quét Log; dùng lại Review Task |
| D2.5 Sự cố | Mở rộng | `PAAMS Incident` -> `Asset Maintenance Log` đột xuất |

### 3.3 Bảng chi tiết tới chức năng lá

| Mã | Chức năng | Cơ chế Frappe/ERPNext | Việc phải làm |
|---|---|---|---|
| D2.1.1 | Thêm công trình | `Asset` + `Asset Category`, `is_existing_asset` | Tạo Item mẫu `is_fixed_asset` cho từng loại; Custom Field `paams_loai` (Cong_trinh/Thiet_bi), `paams_loai_cong_trinh`, `paams_dia_chi`, `paams_don_vi_quan_ly`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_source_land_parcel`; điền giá trị quy ước cho `purchase_date`, `gross_purchase_amount` |
| D2.1.2 | Sửa, có ghi vết | `track_changes` của Asset [DOC] | Không cần code |
| D2.1.3 | Đánh giá mức xuống cấp; gợi ý lập kế hoạch | Custom Field + `on_update` của DocType | Custom Field `paams_muc_xuong_cap` (Tốt/Xuống cấp nhẹ/Xuống cấp nghiêm trọng); DocType `PAAMS Condition Assessment` (`on_update` ghi `paams_muc_xuong_cap` lên Asset; nếu nghiêm trọng và chưa có `Asset Maintenance` thì tạo `Notification Log` gợi ý lập kế hoạch). Không dùng `doc_events` |
| D2.1.4 | Lịch sử đánh giá, ảnh | Child list/connection | `PAAMS Condition Assessment` liên kết Asset qua `asset`; field `anh_hien_trang` (Attach Image), `ngay_danh_gia`. Connection hiển thị trên form Asset: chưa cài đặt |
| D2.1.5 | Tra cứu | Report View, filter Custom Field (`paams_loai` có `in_standard_filter`) | Cấu hình |
| D2.2.1 | Thêm thiết bị, chặn trùng serial | Asset; Custom Field | Custom Field `paams_serial_no` (không đặt `unique` ở DB; duy nhất do `validate_asset` kiểm tra bằng `frappe.db.exists`); `paams_nguoi_giu` (Link User); `custodian`, `department` có sẵn trên Asset |
| D2.2.2 | Sửa thiết bị, tình trạng | Asset | Custom Field `paams_tinh_trang_su_dung` (Đang sử dụng/Hư hỏng/Chờ thanh lý/Đã thanh lý); thêm `paams_model`, `paams_nguon_hinh_thanh` |
| D2.2.3 | Sinh, in tem QR | Hàm whitelisted `paams.tai_san.qr.get_qr_svg` | Dùng thư viện `qrcode` (SVG `SvgPathImage`), trả SVG inline; không có Print Format. Tem in do giao diện React tự dàn trang [SL] |
| D2.2.4 | Điều chuyển, lịch sử bàn giao | `Asset Movement` (Transfer/Issue) [DOC] | Dùng nguyên; Custom Field `paams_from_department`, `paams_to_department` (Link Department) trên Asset Movement Item; không có hook cập nhật `department` của Asset |
| D2.2.5 | Quét QR mở hồ sơ | Route React `/#/infra?search=<name>` (công trình) hoặc `/#/equipment?search=<name>` (thiết bị) | Một hàm `asset_ui_path` (qr.py) dựng đường dẫn theo `paams_loai`; `validate_asset` lưu nó vào `paams_qr_code_url`, `get_qr_svg` ghép thêm gốc `paams_ui_url` (site config, mặc định URL site Frappe) rồi mã hóa. Trang danh sách React đọc `?search=` khi mở nên quét QR thấy ngay hồ sơ |
| D2.2.6 | Thanh lý (mở rộng) | Nút Scrap Asset, status `Scrapped`, `journal_entry_for_scrap` | Không có Workflow trên Asset. `validate_asset` chặn đổi `paams_tinh_trang_su_dung` sang "Đã thanh lý" nếu người dùng không có role PAAMS Leader/PAAMS Admin/System Manager/Administrator. Không sinh Journal Entry (đề bài không hạch toán) |
| D2.3.1 | Lập kế hoạch bảo trì | `Asset Maintenance` + Task (periodicity, start_date) | Dùng nguyên |
| D2.3.2 | Duyệt kế hoạch lớn | `Workflow` | Workflow "Duyệt kế hoạch bảo trì lớn" trên Asset Maintenance (Dự thảo, Chờ Lãnh đạo duyệt, Đã duyệt); `paams_chi_phi_du_kien` <= `big_plan_threshold` (`PAAMS Settings`, mặc định 50.000.000) thì Asset Officer kích hoạt thẳng, vượt thì trình PAAMS Leader (install.py `ensure_workflows`) |
| D2.3.3 | Sinh các đợt | Asset Maintenance tạo Log `Planned` [DOC] | Dùng nguyên; kiểm thử trên PostgreSQL (Sprint 0); `PAAMS Incident` cũng tự tạo Asset Maintenance (loại Corrective) nếu tài sản chưa có kế hoạch |
| D2.3.4 | Dời, hủy đợt, bắt buộc lý do | Log `due_date`, `maintenance_status` Cancelled | Custom Field `paams_ly_do_doi_huy`, `paams_ngay_du_kien_moi`; hook `validate_maintenance_log` chép `paams_ngay_du_kien_moi` vào `due_date`, bắt buộc lý do khi đổi `due_date` hoặc khi `maintenance_status` = Cancelled (bỏ qua khi Log mới). Chưa kiểm thực tế với Log đã submit (`due_date` có thể không cho sửa sau submit trong ERPNext) [CẦN KIỂM] |
| D2.3.5 | Ghi kết quả (ngày, chi phí, biên bản) | Log: `completion_date`, `actions_performed`, `certificate_attachement` | Custom Field `paams_chi_phi` (Currency), `paams_bien_ban_nghiem_thu` (Attach); `maintenance_cost_report` (paams_core/reports.py) cộng `paams_chi_phi` |
| D2.3.6 | Tự sinh đợt kế | `update_maintenance_task` + `calculate_next_due_date` [DOC] | Dùng nguyên |
| D2.3.7 | Lịch sử bảo trì | List Log theo `asset_name` | Cấu hình |
| D2.4.1 | Quét hằng ngày | `scheduler_events.daily` | `paams.review.tasks.scan_maintenance_due` quét Log `docstatus` < 2 và chưa Completed/Cancelled |
| D2.4.2 | Sắp đến hạn ≤ 15 ngày | `PAAMS Settings.maintenance_due_days` (mặc định 15) | Mức `Sap_Den_Han` khi `0 <= due_date - today <= maintenance_due_days` |
| D2.4.3 | Trễ hạn, báo lãnh đạo | `PAAMS Review Task` (assign qua `assign_to`), `Notification Log` | Mức `Tre_Han` (`due_date` < hôm nay), `escalated_to_leader`=1; giao PAAMS Asset Officer theo `Location`, tạo `Notification Log` cho PAAMS Leader khi việc mới |
| D2.4.4 | Một việc mỗi mức; dời thì cảnh báo lại | `dedup_key` (review/common.py) | Khóa ghép (doctype, docname, mức, ngày hạn): ngày mới tạo khóa mới; hook còn đóng (status `Bo_Qua`) việc mở theo ngày hạn cũ khi dời lịch (`close_stale_maintenance_tasks`) |
| D2.4.5 | Tự đóng khi hoàn thành/hủy | `doc_events` trên Log | `doc_events` Log: `on_update`, `on_submit`, `on_cancel` -> `close_tasks_if_maintenance_done`: đóng task (status `Da_Xong`) khi Completed/Cancelled/docstatus 2 |
| D2.5.1 | Tiếp nhận sự cố | DocType mới | `PAAMS Incident` (`asset`, `location`, `ngay_bao`, `nguoi_bao`, `mo_ta`, `anh_su_co`, `geolocation`, `muc_khan` Thap/Trung_Binh/Cao) |
| D2.5.2 | Đánh giá sự cố | Select (không Workflow) | `ket_luan`: Cho_Xac_Minh, Can_Sua, Khong_Can_Sua, Trung_Lap; Khong_Can_Sua/Trung_Lap đóng Review Task (`close_tasks_if_incident_resolved`) |
| D2.5.3 | Sinh bảo trì đột xuất | Tạo `Asset Maintenance Log` | Đã chọn Log (không dùng `Asset Repair`) để D2.4 quét chung. `on_update` khi `ket_luan`=Can_Sua: `_create_emergency_maintenance_log` (`due_date` hôm nay nếu `muc_khan`=Cao, ngược lại +3 ngày), ghi `bao_tri_dot_xuat`, tạo Review Task |
| D2.5.4 | Cập nhật mức xuống cấp | Hook | `PAAMS Incident.on_update`: khi `ket_luan`=Can_Sua và `muc_khan`=Cao, đặt `paams_muc_xuong_cap` = Xuống cấp nghiêm trọng |

## 4. Quyết định thiết kế và lý do

1. **Một sổ Asset cho cả công trình và thiết bị**, phân biệt bằng `Asset Category`. Lợi: dùng chung Maintenance, Movement, `Location`. Hại: Asset kéo theo khái niệm tài chính (nguyên giá, khấu hao). Giảm nhẹ: tắt khấu hao, quy ước giá trị. Điều kiện đổi: nếu Sprint 0 thấy ép Asset quá nhiều dữ liệu giả, tách DocType riêng cho công trình. [SL]
2. **Dùng Asset Maintenance + Log**, không dựng lịch riêng: kế hoạch, chu kỳ, tự sinh đợt kế đã có.
3. **Vẫn viết job D2.4** dù ERPNext có Overdue: nhãn Overdue không giao việc, không báo lãnh đạo, không mức "sắp đến hạn", không cảnh báo lại khi dời lịch.
4. **Dùng lại `PAAMS Review Task`** của D1.4 để một hộp thư, một cơ chế chống trùng.

## 5. Danh sách DocType, field, hook mới của phân hệ

| Loại | Tên | Chi tiết |
|---|---|---|
| Custom Field (Asset) | `paams_loai`, `paams_loai_cong_trinh`, `paams_dia_chi`, `paams_don_vi_quan_ly`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_muc_xuong_cap`, `paams_source_land_parcel`, `paams_model`, `paams_nguon_hinh_thanh`, `paams_serial_no`, `paams_tinh_trang_su_dung`, `paams_nguoi_giu`, `paams_qr_code_url` | Hiển thị theo `paams_loai` (`depends_on`), không theo `asset_category` |
| Custom Field (Asset Maintenance) | `paams_chi_phi_du_kien` | Phục vụ ngưỡng duyệt |
| Custom Field (Asset Movement Item) | `paams_from_department`, `paams_to_department` | Link Department |
| Custom Field (Asset Maintenance Log) | `paams_chi_phi`, `paams_ly_do_doi_huy`, `paams_ngay_du_kien_moi`, `paams_bien_ban_nghiem_thu` | |
| DocType | **PAAMS Condition Assessment** | `asset`, `location`, `ngay_danh_gia`, `muc_xuong_cap`, `nguoi_danh_gia`, `anh_hien_trang`, `ghi_chu` (autoname `DGCS-.YYYY.-.####`) |
| DocType | **PAAMS Incident** | `asset`, `location`, `ngay_bao`, `nguoi_bao`, `mo_ta`, `anh_su_co`, `geolocation`, `muc_khan`, `ket_luan`, `bao_tri_dot_xuat` (Link Asset Maintenance Log); autoname `SC-.YYYY.-.####` |
| Dùng chung | **PAAMS Review Task**, **PAAMS Settings** | Xem Hình 4; dùng `maintenance_due_days`=15, `big_plan_threshold`=50.000.000 |
| Workflow | "Duyệt kế hoạch bảo trì lớn" (Asset Maintenance) | Role duyệt PAAMS Leader. Thanh lý Asset không có Workflow: kiểm role trong `validate_asset` |
| Hook | `scheduler_events.daily` | `paams.review.tasks.scan_maintenance_due` (cùng các job quét khác của PAAMS) |
| Hook | `doc_events["Asset"]` | `validate` -> `paams.tai_san.hooks.validate_asset`: `paams_serial_no` duy nhất, chặn thanh lý không đủ role, điền `paams_qr_code_url`. Không có `on_update`; gợi ý kế hoạch nằm trong `PAAMS Condition Assessment.on_update` |
| Hook | `doc_events["Asset Maintenance Log"]` | `validate` -> `validate_maintenance_log`: lý do khi dời/hủy; `on_update`, `on_submit`, `on_cancel` -> `close_tasks_if_maintenance_done`: đóng Review Task |
| Hook | `doc_events["PAAMS Incident"]` | `on_update` -> `close_tasks_if_incident_resolved` (ngoài `on_update` trong class `PAAMSIncident`) |
| API | `paams.tai_san.qr.get_qr_svg` | Thay cho Print Format (chưa cài đặt Print Format) |
| Role | PAAMS Asset Officer | Quyền read/write/create/submit trên Asset, Asset Maintenance, Log, Movement; phạm vi theo User Permission `Location` (job chọn người nhận theo `Location`) |

## 6. Đã không chọn

| Phương án | Lý do |
|---|---|
| Dùng nhãn `Overdue` của Log làm cảnh báo | Chỉ đổi nhãn `maintenance_status` (hook `update_asset_maintenance_log_status`), không giao việc, không báo lãnh đạo, không chống trùng theo ngày hạn. [DOC, đã đối chiếu] |
| `Asset Repair` làm lịch bảo trì | Là chứng từ sửa chữa có chi phí, submittable, không có chu kỳ. Chỉ là phương án phụ cho D2.5. |
| Khấu hao và bút toán Asset | Đề bài không hạch toán. Tài sản seed đặt `calculate_depreciation`=0 (demo/seed.py, `paams_land_status_change.py`). [SL] |
| `Asset` cho thửa đất | Đất công ích không có nguyên giá, khấu hao; dùng `PAAMS Land Parcel` (Asset có `paams_source_land_parcel` trỏ về thửa đất nguồn). |
| `Maintenance Schedule` (module Maintenance) | Hướng tới bảo hành hàng bán (Serial No, Item) [CẦN KIỂM], không gắn Asset. |
| Mua phần mềm quản lý tài sản công | Dữ liệu cần dùng chung với D1, D3 và AI nhắc việc; mua riêng thì tích hợp tốn hơn. [SL] |

## 7. Truy vết về đề bài

| Yêu cầu đề bài | Phần tử trong ảnh |
|---|---|
| Quản lý hạ tầng công cộng | Hàng D2.1 |
| Quản lý thiết bị, dụng cụ | Hàng D2.2 |
| Theo dõi lịch bảo trì hạ tầng | Hàng D2.3, D2.4 ★ |

## 8. Rủi ro, giả định, câu hỏi mở

- **ERPNext v15 chưa hỗ trợ chính thức PostgreSQL** [NG] (theo `_dac-ta-chung.md` mục 4, [CẦN KIỂM trên docs chính thức]). Module Assets là phần phải chạy thử trong Sprint 0.
- Asset bắt buộc `purchase_date`, `item_code`, `location`; công trình có sẵn cần quy ước. Nếu `gross_purchase_amount` bắt buộc khi submit thì phải điền (mã v15: `mandatory_depends_on` với tài sản không phải composite).
- Log submittable: hook `validate_maintenance_log` đã bắt buộc lý do khi dời, nhưng chưa kiểm thực tế dời lịch trên Log đã submit. [CẦN KIỂM]
- Asset Movement không có phòng ban (xem 3.1); đặc tả chung ghi "custodian, department" là chưa đúng với Asset Movement, `department` nằm ở Asset.
- Ai nhận cảnh báo bảo trì: cán bộ địa chính hay cơ sở vật chất: câu hỏi mở.

## 9. Câu hỏi phản biện thường gặp

<details><summary>ERPNext đã có Overdue, sao còn viết job D2.4?</summary>

Overdue chỉ là nhãn. Không có việc giao người, không báo lãnh đạo, không mức sắp đến hạn, không cảnh báo lại khi dời.
</details>

<details><summary>Vì sao dùng Asset cho công trình công, không phải tài sản kế toán?</summary>

Để dùng lại Maintenance, Movement, Location. Đánh đổi: phải tắt khấu hao và quy ước giá trị. Nếu vướng thì tách DocType riêng.
</details>

<details><summary>Sao không dùng Asset Repair làm bảo trì định kỳ?</summary>

Asset Repair là chứng từ sửa chữa có chi phí; không có chu kỳ và không tự sinh đợt kế.
</details>

<details><summary>Một đợt bị dời có bị bỏ sót không?</summary>

Không. Khóa chống trùng chứa ngày hạn; ngày mới là khóa mới nên được cảnh báo lại.
</details>

<details><summary>Vì sao nhóm Cấu hình + Mở rộng đếm vào Mở rộng?</summary>

Quy ước đếm theo mức cao nhất, vì mức cao nhất quyết định công sức.
</details>

## Nguồn

- `require/README.md` mục D2; `docs/paams/_dac-ta-chung.md` mục 2, 3, 4. [Đề bài, đặc tả]
- github.com/frappe/erpnext (version-15): các file Assets nêu ở đầu tài liệu và `erpnext/hooks.py`. [DOC]

## Bản rút gọn cho slide

![Bản slide gap D2](img/05b-gap-D2-slide.png)

Ảnh 16:9 (1800×1013, cùng cỡ header với ảnh phân rã 01–03). Mỗi nhóm chia 3 cột: **Tận dụng** (dùng nguyên ERPNext/Frappe), **Điều chỉnh** (cấu hình, Workflow, Custom Field), **Làm mới** (code trong app `paams`). Chỉ dùng màu của ảnh phân rã: ★ nền cam là nhóm cốt lõi, khung nét đứt là nhóm mở rộng. Nội dung đã đối chiếu với mã nguồn `app/paams`. Sinh bằng `diagrams/gen-gap-slide.py`, render bằng `diagrams/render.sh <src> <png> 1800`.
