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
| D2.1 Hạ tầng | Cấu hình + Mở rộng | Asset + Asset Category; Custom Field; `PAAMS Condition Assessment`; hook gợi ý kế hoạch |
| D2.2 Thiết bị | Cấu hình + Mở rộng | Asset + Asset Movement; thêm `serial_no` duy nhất, QR |
| D2.3 Bảo trì | Cấu hình + Mở rộng | Asset Maintenance/Log; thêm chi phí, lý do dời; Workflow duyệt |
| D2.4 Rà soát ★ | Mở rộng | Job quét Log; dùng lại Review Task |
| D2.5 Sự cố | Mở rộng | `PAAMS Incident` -> bảo trì đột xuất |

### 3.3 Bảng chi tiết tới chức năng lá

| Mã | Chức năng | Cơ chế Frappe/ERPNext | Việc phải làm |
|---|---|---|---|
| D2.1.1 | Thêm công trình | `Asset` + `Asset Category`, `is_existing_asset` | Tạo Item mẫu `is_fixed_asset` cho từng loại; Custom Field `loai_cong_trinh`, `dien_tich_san`, `so_phong`, `nam_su_dung`; điền giá trị quy ước cho `purchase_date`, `gross_purchase_amount` |
| D2.1.2 | Sửa, có ghi vết | `track_changes` của Asset [DOC] | Không cần code |
| D2.1.3 | Đánh giá mức xuống cấp; gợi ý lập kế hoạch | Custom Field + `doc_events` | Custom Field `muc_xuong_cap`; DocType `PAAMS Condition Assessment`; hook: nghiêm trọng và chưa có `Asset Maintenance` thì hiện thông báo gợi ý |
| D2.1.4 | Lịch sử đánh giá, ảnh | Child list/connection | Connection từ Asset tới Condition Assessment; field `anh` Attach Image |
| D2.1.5 | Tra cứu | Report View, filter Custom Field | Cấu hình |
| D2.2.1 | Thêm thiết bị, chặn trùng serial | Asset; Custom Field | Custom Field `serial_no` (unique) + `validate`; `custodian`, `department` có sẵn trên Asset |
| D2.2.2 | Sửa thiết bị, tình trạng | Asset | Custom Field `tinh_trang_su_dung` nếu cần |
| D2.2.3 | Sinh, in tem QR | Print Format (Jinja) | Hàm sinh QR trong app (thư viện `qrcode` [CẦN KIỂM có sẵn trong bench]); Print Format tem |
| D2.2.4 | Điều chuyển, lịch sử bàn giao | `Asset Movement` (Transfer/Issue) [DOC] | Dùng nguyên; đổi `department` bằng Custom Field trên Asset Movement Item hoặc hook cập nhật Asset |
| D2.2.5 | Quét QR mở hồ sơ | Route `/app/asset/<name>` | QR chứa URL; ứng dụng di động mở trình duyệt |
| D2.2.6 | Thanh lý (mở rộng) | Nút Scrap Asset, status `Scrapped`, `journal_entry_for_scrap` | Workflow đề xuất -> lãnh đạo duyệt; cân nhắc sinh Journal Entry nếu không hạch toán [CẦN KIỂM] |
| D2.3.1 | Lập kế hoạch bảo trì | `Asset Maintenance` + Task (periodicity, start_date) | Dùng nguyên |
| D2.3.2 | Duyệt kế hoạch lớn | `Workflow` | Workflow trên Asset Maintenance; ngưỡng chi phí ở `PAAMS Settings` (chú ý Asset Maintenance không có field chi phí: thêm Custom Field `chi_phi_du_kien`) |
| D2.3.3 | Sinh các đợt | Asset Maintenance tạo Log `Planned` [DOC] | Dùng nguyên; kiểm thử trên PostgreSQL (Sprint 0) |
| D2.3.4 | Dời, hủy đợt, bắt buộc lý do | Log `due_date`, `maintenance_status` Cancelled | Custom Field `ly_do_doi_huy`, `ngay_du_kien_moi`; hook `validate` bắt buộc lý do. Lưu ý Log submittable: dời lịch khi Log còn draft thì sửa `due_date`; đã submit thì hủy và tạo lại [CẦN KIỂM] |
| D2.3.5 | Ghi kết quả (ngày, chi phí, biên bản) | Log: `completion_date`, `actions_performed`, `certificate_attachement` | Custom Field `chi_phi`; nộp biên bản qua Attach |
| D2.3.6 | Tự sinh đợt kế | `update_maintenance_task` + `calculate_next_due_date` [DOC] | Dùng nguyên |
| D2.3.7 | Lịch sử bảo trì | List Log theo `asset_name` | Cấu hình |
| D2.4.1 | Quét hằng ngày | `scheduler_events.daily` | `paams.review.tasks.scan_maintenance_due` quét Log chưa Completed/Cancelled |
| D2.4.2 | Sắp đến hạn ≤ 15 ngày | `PAAMS Settings` | Mức `sap_den_han` khi `due_date - today <= 15` |
| D2.4.3 | Trễ hạn, báo lãnh đạo | `ToDo`, `Notification Log` | Mức `tre_han`; giao thêm role PAAMS Leader |
| D2.4.4 | Một việc mỗi mức; dời thì cảnh báo lại | Khóa unique | Khóa (doctype, docname, mức, **ngày hạn**): ngày mới tạo khóa mới |
| D2.4.5 | Tự đóng khi hoàn thành/hủy | `doc_events` trên Log | Hook `on_submit`/`on_cancel`: đóng task |
| D2.5.1 | Tiếp nhận sự cố | DocType mới | `PAAMS Incident` (`tai_san`, `mo_ta`, `anh`, `muc_khan`) |
| D2.5.2 | Đánh giá sự cố | Select/Workflow | `ket_luan`: cần sửa, không cần sửa, trùng |
| D2.5.3 | Sinh bảo trì đột xuất | Tạo `Asset Maintenance Log` hoặc `Asset Repair` | Chọn một [CẦN KIỂM]; mặc định Log để D2.4 quét chung |
| D2.5.4 | Cập nhật mức xuống cấp | Hook | Hạ `muc_xuong_cap` của Asset khi sự cố nghiêm trọng |

## 4. Quyết định thiết kế và lý do

1. **Một sổ Asset cho cả công trình và thiết bị**, phân biệt bằng `Asset Category`. Lợi: dùng chung Maintenance, Movement, `Location`. Hại: Asset kéo theo khái niệm tài chính (nguyên giá, khấu hao). Giảm nhẹ: tắt khấu hao, quy ước giá trị. Điều kiện đổi: nếu Sprint 0 thấy ép Asset quá nhiều dữ liệu giả, tách DocType riêng cho công trình. [SL]
2. **Dùng Asset Maintenance + Log**, không dựng lịch riêng: kế hoạch, chu kỳ, tự sinh đợt kế đã có.
3. **Vẫn viết job D2.4** dù ERPNext có Overdue: nhãn Overdue không giao việc, không báo lãnh đạo, không mức "sắp đến hạn", không cảnh báo lại khi dời lịch.
4. **Dùng lại `PAAMS Review Task`** của D1.4 để một hộp thư, một cơ chế chống trùng.

## 5. Danh sách DocType, field, hook mới của phân hệ

| Loại | Tên | Chi tiết |
|---|---|---|
| Custom Field (Asset) | `loai_cong_trinh`, `dien_tich_san`, `so_phong`, `nam_su_dung`, `muc_xuong_cap`, `serial_no` (unique), `tinh_trang_su_dung` | Hiển thị theo `asset_category` |
| Custom Field (Asset Maintenance) | `chi_phi_du_kien` | Phục vụ ngưỡng duyệt |
| Custom Field (Asset Maintenance Log) | `chi_phi`, `ly_do_doi_huy`, `ngay_du_kien_moi` | |
| DocType | **PAAMS Condition Assessment** | `asset`, `ngay`, `muc_xuong_cap`, `anh`, `ghi_chu`, `nguoi_danh_gia` |
| DocType | **PAAMS Incident** | `asset`, `mo_ta`, `anh`, `muc_khan`, `ket_luan`, `bao_tri_dot_xuat` (Link) |
| Dùng chung | **PAAMS Review Task**, **PAAMS Settings** | Xem Hình 4; thêm `nguong_sap_den_han`=15, `nguong_ke_hoach_lon` |
| Workflow | Asset Maintenance (kế hoạch lớn), Asset (thanh lý) | Role duyệt PAAMS Leader |
| Hook | `scheduler_events.daily` | `paams.review.tasks.scan_maintenance_due` |
| Hook | `doc_events["Asset"]` | `validate`: `serial_no` duy nhất; `on_update`: gợi ý kế hoạch khi nghiêm trọng |
| Hook | `doc_events["Asset Maintenance Log"]` | `validate`: lý do khi dời/hủy; `on_submit`, `on_cancel`: đóng Review Task |
| Print Format | Tem QR thiết bị | Jinja + QR |
| Role | PAAMS Asset Officer | User Permission theo `Location` |

## 6. Đã không chọn

| Phương án | Lý do |
|---|---|
| Dùng nhãn `Overdue` của Log làm cảnh báo | Chỉ đổi nhãn `maintenance_status` (hook `update_asset_maintenance_log_status`), không giao việc, không báo lãnh đạo, không chống trùng theo ngày hạn. [DOC, đã đối chiếu] |
| `Asset Repair` làm lịch bảo trì | Là chứng từ sửa chữa có chi phí, submittable, không có chu kỳ. Chỉ là phương án phụ cho D2.5. |
| Khấu hao và bút toán Asset | Đề bài không hạch toán. Tắt `calculate_depreciation`. [SL] |
| `Asset` cho thửa đất | Đất công ích không có nguyên giá, khấu hao; dùng `PAAMS Land Parcel`. |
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
- Log submittable nên dời lịch cần quy trình rõ; chưa kiểm thực tế. [CẦN KIỂM]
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

Ảnh 16:9 (1920×1080), chỉ giữ tên nhóm, DocType chính và mức đáp ứng. Sinh bằng `diagrams/gen-gap-slide.py`.
