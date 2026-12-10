# Hình 6. Mapping gap D3 Chức năng dùng chung với ERPNext/Frappe v15

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.
> Đã xác minh trên mã nguồn `version-15`: `frappe/desk/doctype/notification_log/notification_log.json`, `todo.json`, `frappe/core/doctype/file/file.json`, `frappe/automation/doctype/auto_repeat/auto_repeat.json`, `frappe/hooks.py`, `erpnext/stock/doctype/stock_reconciliation/stock_reconciliation.json`.

![Mapping gap D3 Chức năng dùng chung](img/06-gap-D3.png)

## 1. Ảnh này trả lời câu hỏi gì

D3 gồm bảy nhóm dùng chung. Câu hỏi: phần nào nền Frappe đã đủ (hộp thư, việc, báo cáo, quyền), phần nào phải xây (rà soát định kỳ, AI Agent, hỏi đáp). Đây là phân hệ chứa "AI" của đề bài nên phần Xây mới nhiều nhất (3/7).

## 2. Cách đọc ảnh

Như Hình 4, 5. Dải tóm tắt: 0 Dùng ngay, 2 Cấu hình, 2 Mở rộng, 3 Xây mới (đếm theo mức cao nhất; D3.3 là Dùng ngay + Cấu hình nên tính Cấu hình, D3.6 là Cấu hình + Mở rộng nên tính Mở rộng). Hàng ★ là D3.1.

## 3. Giải thích chi tiết

### 3.1 Điều đã xác minh

- `Notification Log`: field `type`, `subject`, `document_type`, `document_name`, `for_user`, `from_user`, `read`, `link` [DOC]. Đủ cho chuông, đã đọc, đi tới hồ sơ.
- `ToDo`: `status`, `priority`, `date`, `reference_type`, `reference_name`, `allocated_to`, `assigned_by` [DOC].
- `File`: `is_private`, `attached_to_doctype`, `attached_to_name`, `attached_to_field`, `content_hash` [DOC].
- `Auto Repeat`: `reference_doctype`, `reference_document`, `frequency`, `start_date`, `end_date`, `notify_by_email`, `template` ... chỉ nhân bản **một** chứng từ theo lịch [DOC].
- `Stock Reconciliation`: có `purpose` và bảng `items` (đối chiếu hàng tồn kho) [DOC]; không có Asset hay đất.
- Frappe v15 không có AI Agent lõi; chưa thấy DocType AI trong lõi [CẦN KIỂM bản mới]. App PAAMS tự thêm DocType AI riêng (`PAAMS AI Digest`, `PAAMS AI Footprint`, mục 5).

### 3.2 Bảng chi tiết tới chức năng lá

| Mã | Chức năng | Cơ chế Frappe/ERPNext | Việc phải làm |
|---|---|---|---|
| D3.1.1 | Cấu hình chu kỳ rà soát | `Single DocType` | `PAAMS Settings`: `campaign_period` (Select `Quy`/`Nam`, mặc định `Quy`), `campaign_day` (mặc định 15; đợt chỉ lập vào tháng 3, 6, 9, 12 với `Quy`, tháng 12 với `Nam`) |
| D3.1.2 | Tự lập đợt, mỗi kỳ một đợt | `scheduler_events`; `validate` | Job `paams.review.tasks.open_periodic_campaign` chạy daily; đúng `campaign_day` thì tạo `PAAMS Inventory Campaign` cho mỗi `Location` không phải nhóm; tên `KK-{dia_ban}-{ky}`; không trùng (`dia_ban`, `ky`) do `validate` kiểm tra (không phải ràng buộc unique ở CSDL) |
| D3.1.3 | Tổng hợp danh mục | Python query | Điền child `PAAMS Inventory Item` từ `PAAMS Land Parcel` (theo `dia_ban`) và `Asset` (theo `location`); `tai_san` là Dynamic Link theo `loai_tai_san` |
| D3.1.4 | Nhắc cán bộ địa chính | `ToDo`, `Notification Log` | `create_task_ex` (`review/common.py`) tạo `PAAMS Review Task` (chống trùng bằng `dedup_key`), giao cho PAAMS Land Officer của địa bàn qua `frappe.desk.form.assign_to` (sinh `ToDo`) và ghi `Notification Log` loại Alert; bản nhắc tổng hợp do D3.2 soạn |
| D3.1.5 | Ghi kết quả; quét QR xác nhận | Child field Select | `ket_qua` (`Chua_Kiem`, `Khop`, `Sai_Lech`, `Khong_Tim_Thay`), `qr_confirmed` (Check), `nguoi_xac_nhan`, `thoi_gian_xac_nhan`; luồng quét QR trên di động để tự điền `qr_confirmed` chưa cài đặt (frontend chỉ có trang in tem QR tài sản) |
| D3.1.6 | Báo cáo đợt | Hàm whitelisted | `inventory_progress_report` (`paams_core/reports.py`); đợt có sẵn `ty_le_hoan_thanh`, `so_sai_lech`; không dùng Script Report; gửi báo cáo cho lãnh đạo chưa cài đặt |
| D3.2.1 | Gom việc theo cán bộ | RQ queue `long` | Cron `0 7 * * *` chạy `paams.ai.digest.enqueue_all`: lấy cán bộ có Review Task `Mo`/`Dang_Xu_Ly`, mỗi người một job `paams.ai.digest.generate_digest_for_user` trên queue `long` |
| D3.2.2 | Xếp ưu tiên | Quy tắc trong mã; LLM chỉ soạn chữ | `score_task`: điểm theo `level` (`Qua_Han` 100, `Tre_Han` 95, `Khan_Cap` 80, `Canh_Bao` 60, `Sap_Den_Han` 55, `Thong_Bao` 30), +10 nếu `escalated_to_leader`, +15 nếu công trình xuống cấp nghiêm trọng; sắp theo điểm rồi `due_date`. LLM chỉ trả `tom_tat`, `vi_sao_gap`, `nen_lam`; điểm lấy lại từ quy tắc |
| D3.2.3 | Soạn nội dung | LLM qua **AI Gateway** | `mask_pii` (`ai/pii.py`) che bên thuê và địa chỉ bên thuê (`ben_thue`, `dia_chi_ben_thue` của hợp đồng liên quan), CCCD 12 số, SĐT Việt Nam bằng token đảo ngược được; không có nhận dạng họ tên tự do. Gọi `POST /v1/digest` của `ai-gateway` (header `X-Paams-Token`). Ghi `PAAMS AI Digest` (`source`, `model`, `prompt_version` = `digest_v1`, `latency_ms`, `gateway_request_id`, `error_log`) và `PAAMS AI Footprint` |
| D3.2.4 | Mẫu cố định khi AI lỗi | Hàm trong mã | `_build_template_digest` (`ai/digest.py`) dựng bản nhắc xác định, không dùng `Email Template`; dùng khi `ai_gateway_url` trống, gateway lỗi hoặc quá `ai_timeout_s` (mặc định 15 giây), hoặc phản hồi thiếu ID việc hợp lệ; `source` = `Template` |
| D3.3.1 | Hộp thư theo mức | `Notification Log` | Dùng ngay; app ghi `type` = `Alert`, mức nằm ở `PAAMS Review Task.level` (`Thong_Bao`, `Canh_Bao`, `Khan_Cap`, `Qua_Han`, `Sap_Den_Han`, `Tre_Han`) và trong `subject` |
| D3.3.2 | Đã đọc (từng cái/tất cả) | `Notification Log.read` | Dùng ngay |
| D3.3.3 | Danh sách việc, lọc trạng thái, hạn | Trang React `/review-tasks` | Danh sách `PAAMS Review Task` trên frontend (cột `task_type`, `level`, `status`, `due_date`, `reference_name`, `assigned_to`); chưa có cấu hình riêng bộ lọc "Giao cho tôi" |
| D3.3.4 | Cập nhật trạng thái; Bỏ qua cần lý do | Select, `validate` | `status`: `Mo`, `Dang_Xu_Ly`, `Da_Xong`, `Bo_Qua`; `skip_reason` bắt buộc khi `Bo_Qua`; `outcome` bắt buộc khi đóng việc rà soát hợp đồng |
| D3.3.5 | Đi thẳng tới hồ sơ | `Notification Log.document_type/document_name`, `link` | Dùng ngay |
| D3.4.1 | Tải lên | `File` | Dùng ngay |
| D3.4.2 | Gắn với nhiều hồ sơ | Dynamic Link | `PAAMS Document` + child `PAAMS Document Link` (`loai_ho_so`, `ho_so`) |
| D3.4.3 | Kiểm tra toàn vẹn | `PAAMS Document.sha256`, `scheduler_events.weekly` | `PAAMS Document.validate` tính SHA-256 của tệp; job weekly `paams.paams_core.integrity.verify_documents_integrity` đọc lại tệp, so với `sha256`, đặt `integrity_status` (`Hop_Le`, `Sai_Lech`, `Thieu_File`, `Chua_Co_Hash`) và ghi `PAAMS Audit Log`; không dùng `File.content_hash` |
| D3.4.4 | Xem/tải theo quyền | `is_private`, Nginx, User Permission | Cấu hình; tệp lưu trên đĩa site (`private/files` hoặc `public/files`); Object Storage chưa cài đặt |
| D3.5.1 đến .4 | Bảng tổng quan, hợp đồng, bảo trì, rà soát | Hàm whitelisted + React | Không có Script Report, Number Card, Dashboard Chart. `get_dashboard_summary` (`paams_core/api.py`) cấp số liệu cho `HomePage` React; báo cáo là hàm `land_status_report`, `lease_expiry_report`, `rent_collection_report`, `maintenance_cost_report`, `inventory_progress_report`, `asset_overview_report` (`paams_core/reports.py`); `install.py` còn tạo Desk Workspace PAAMS |
| D3.5.5 | Phê duyệt | `Workflow` | Workflow "Vòng đời hợp đồng" (`PAAMS Land Lease`) và "Duyệt kế hoạch bảo trì lớn" (`Asset Maintenance`), các bước duyệt do PAAMS Leader |
| D3.6.1 | Đăng nhập, đăng xuất | `User`, phiên Frappe | Dùng ngay |
| D3.6.2 | Quản lý tài khoản | `User` | Cấu hình; gán role PAAMS cho từng `User`; `Role Profile` chưa cấu hình trong app |
| D3.6.3 | Phân quyền theo mảng và địa bàn | `Role`, `User Permission` theo `Location` | Role: PAAMS Land Officer, Asset Officer, Leader, Admin, và PAAMS AI (vai trò dịch vụ, chủ yếu đọc); `paams_core/permissions.py` kiểm role PAAMS và dùng `frappe.get_list` để giữ quyền |
| D3.6.4 | Cấu hình tham số | Single DocType | `PAAMS Settings`: `lease_notice_days` 90, `lease_warning_days` 60, `lease_urgent_days` 30, `idle_land_days`, `cpi_remind_month`, `maintenance_due_days`, `big_plan_threshold`, `campaign_period`, `campaign_day`, `ai_timeout_s`, `ai_model_name`, `ai_gateway_url` |
| D3.6.5 | Nhật ký kiểm toán bất biến | DocType `PAAMS Audit Log` + trigger | `ensure_audit_immutability_trigger` (`install.py`) tạo trigger PostgreSQL `trg_paams_audit_immutable` chặn UPDATE/DELETE trên `tabPAAMS Audit Log`, và trigger tương tự trên `tabPAAMS AI Footprint`; chuỗi băm chưa cài đặt |
| D3.7.1 | Hỏi đáp có trích dẫn | Không có | `search_chunks` (`ai/rag.py`, whitelisted) truy vấn bảng `paams_chunk` (cột `embedding vector(1024)`, pgvector, HNSW `vector_cosine_ops`); lọc `location` theo User Permission và `frappe.has_permission`; trả `source_doctype`, `source_name`, `page`. Vector mặc định là embedding băm token cục bộ (`local-hash-v1`), không phải mô hình ngữ nghĩa, trừ khi truyền `query_embedding` |
| D3.7.2 | Từ chối khi không có căn cứ | Ngưỡng điểm | `min_score` mặc định 0,15 (độ tương đồng cosine); không chunk nào đạt thì trả `insufficient_evidence` và ghi `PAAMS AI Footprint` trạng thái `Refused` |

## 4. Quyết định thiết kế và lý do

1. **Rà soát định kỳ xây mới**: không thứ gì trong ERPNext/Frappe gom đất, công trình, thiết bị thành một đợt duy nhất theo kỳ rồi ghi kết quả từng mục.
2. **Quy tắc cố định quyết định nhắc gì, AI chỉ lo nhắc thế nào.** Mốc hạn có hệ quả pháp lý; LLM có thể sai. Khi AI lỗi, việc nhắc vẫn đi bằng mẫu cố định dựng trong mã (`_build_template_digest`); điểm ưu tiên do quy tắc `score_task` quyết định, LLM không đổi điểm. [SL, ràng buộc đề bài]
3. **Hộp thư = `Notification Log`**, không xây hộp thư riêng: có sẵn chuông, đã đọc, liên kết.
4. **pgvector cùng PostgreSQL** thay Qdrant: một giao dịch, một bản sao lưu, một cơ chế lọc quyền trước khi truy hồi (xem `_dac-ta-chung.md` mục 4). Rủi ro: ERPNext v15 chưa hỗ trợ chính thức PostgreSQL; `docker/compose.fallback.yaml` có sẵn phương án MariaDB cho ERPNext và `pgvector/pgvector:pg16` riêng cho AI, nhưng mã app chỉ tạo `paams_chunk` và trigger khi `frappe.db.db_type == "postgres"`, nên với site MariaDB hiện chưa có RAG và trigger bất biến (chưa nối `vector-db`).

## 5. Danh sách DocType, field, hook mới của phân hệ

| Loại | Tên | Chi tiết |
|---|---|---|
| DocType | **PAAMS Inventory Campaign** | `ky`, `loai_ky` (`Quy`/`Nam`), `dia_ban`, `ngay_lap`, `han_hoan_thanh`, `nguoi_phu_trach`, `trang_thai` (`Dang_Ra_Soat`/`Hoan_Thanh`), `ty_le_hoan_thanh`, `so_sai_lech`, `inventory_items` Table; tên `KK-{dia_ban}-{ky}`; không trùng (`dia_ban`, `ky`) kiểm trong `validate` |
| Child | **PAAMS Inventory Item** | `loai_tai_san` (Link DocType), `tai_san` (Dynamic Link), `ten_hien_thi`, `ket_qua` (`Chua_Kiem`/`Khop`/`Sai_Lech`/`Khong_Tim_Thay`), `qr_confirmed`, `ghi_chu`, `nguoi_xac_nhan`, `thoi_gian_xac_nhan` |
| DocType | **PAAMS AI Digest** | `nguoi_nhan`, `ngay_gui`, `source` (`AI`/`Template`), `model`, `prompt_version`, `latency_ms`, `gateway_request_id`, `noi_dung`, `error_log`, child `items` (**PAAMS AI Digest Item**: `review_task`, `priority_score`, `vi_sao_gap`, `nen_lam`) |
| DocType | **PAAMS AI Footprint** | Dấu vết mọi lần gọi AI: `operation_type` (`Digest`/`Compliance_Precheck`/`RAG_Search`), `status` (`Success`/`Fallback`/`Refused`/`Error`), `source`, `model`, `prompt_version`, `pii_masked_count`, `input_hash`, `output_hash`; bất biến bằng trigger |
| DocType | **PAAMS Document** | `loai_tai_lieu`, `so_hieu`, `ngay_ban_hanh`, `dia_ban`, `file`, `sha256`, `integrity_status`, child `lien_ket` (**PAAMS Document Link**: `loai_ho_so`, `ho_so`) |
| DocType | **PAAMS Audit Log** | `actor`, `action`, `target_doctype`, `target_name`, `event_time`, `details`; bất biến bằng trigger |
| Bảng | `paams_chunk` | `source_doctype`, `source_name`, `page`, `content`, `content_hash`, `model_version`, `location`, `embedding vector(1024)`, `created_at`, chỉ mục HNSW `idx_paams_chunk_embedding_hnsw`; không phải DocType Frappe, tạo bằng `ensure_pgvector_chunk_table` (`install.py`, gọi từ `after_install`/`after_migrate`, chỉ khi PostgreSQL) |
| Single | **PAAMS Settings** | Ngưỡng hợp đồng 90/60/30 ngày (`lease_notice_days`, `lease_warning_days`, `lease_urgent_days`), `idle_land_days`, `cpi_remind_month`, `maintenance_due_days`, `big_plan_threshold`, `campaign_period`, `campaign_day`, `ai_timeout_s`, `ai_model_name`, `ai_gateway_url` |
| DocType | **PAAMS Review Task** | `task_type`, `level`, `status` (`Mo`/`Dang_Xu_Ly`/`Da_Xong`/`Bo_Qua`), `due_date`, `reference_doctype`, `reference_name`, `dia_ban`, `assigned_to`, `escalated_to_leader`, `outcome`, `skip_reason`, `notes`, `dedup_key` (unique) |
| Báo cáo | 6 hàm whitelisted | `land_status_report`, `lease_expiry_report`, `rent_collection_report`, `maintenance_cost_report`, `inventory_progress_report`, `asset_overview_report`; cộng `get_dashboard_summary`; không có Script Report |
| Workspace | PAAMS (Desk) | Tạo bởi `ensure_paams_workspace`; màn hình chính và danh sách việc là trang React; không có Number Card, Dashboard Chart |
| Hook | `scheduler_events.daily` | `paams.review.tasks`: `scan_lease_expiry`, `scan_maintenance_due`, `open_periodic_campaign`, `scan_cpi_milestone`, `scan_idle_land`, `scan_overdue_rent`, `scan_60_day_deadlines` |
| Hook | `scheduler_events.weekly` | `paams.paams_core.integrity.verify_documents_integrity` |
| Hook | `scheduler_events.cron` `0 7 * * *` | `paams.ai.digest.enqueue_all` đẩy `paams.ai.digest.generate_digest_for_user` lên queue `long`; không có `compose_digest`, `embed_documents`; chunk được nạp qua `paams.ai.rag.index_document` (hiện gọi từ `demo/seed.py`, chưa có job nạp tự động) |
| Hook | `doc_events` | `paams.review.hooks.close_tasks_if_*` tự đóng Review Task khi bảo trì, hợp đồng, đợt kiểm kê, sự cố đã xử lý xong |
| Role | PAAMS Land Officer, PAAMS Asset Officer, PAAMS Leader, PAAMS Admin, PAAMS AI | `fixtures/role.json` |
| Dịch vụ | `ai-gateway` | Dịch vụ FastAPI riêng, `/health`, `POST /v1/digest` |
| CSDL | Trigger chặn UPDATE/DELETE | `trg_paams_audit_immutable` trên `tabPAAMS Audit Log` và `tabPAAMS AI Footprint`; chuỗi băm chưa cài đặt |

## 6. Đã không chọn

| Phương án | Lý do |
|---|---|
| `Stock Reconciliation` cho kiểm kê | Chỉ dành cho hàng tồn kho (Item, Warehouse, `items`). Không có đất, công trình. [DOC] |
| `Auto Repeat` | Nhân bản một chứng từ theo `frequency`, không gom danh mục nhiều loại thành một đợt; không có kết quả từng mục. [DOC] |
| `Notification` kiểu Days Before làm bộ nhắc | Không chống trùng, không có kết quả xử lý. Dùng làm kênh gửi. |
| Để AI quyết định nhắc gì | Quyết định mốc hạn có hệ quả pháp lý; AI chỉ gom, xếp, soạn. |
| Qdrant (CSDL vector riêng) | Thêm hệ thống, bản sao lưu, cơ chế quyền thứ hai; mất đồng bộ quyền khi lọc. |
| Phụ thuộc hoàn toàn vào LLM bên ngoài để gửi nhắc | Việc nhắc phải chạy khi AI lỗi: mẫu cố định. |
| Mua nền AI Agent có sẵn | Phải che dữ liệu cá nhân và kiểm soát ranh giới; tự dựng nhỏ gọn qua AI Gateway. [SL] |

## 7. Truy vết về đề bài

| Yêu cầu đề bài | Phần tử trong ảnh |
|---|---|
| Tự động gửi nhắc rà soát tài sản định kỳ cho cán bộ địa chính | Hàng D3.1 ★, D3.2, D3.3 |
| AI Agent (ERP + AI) | Hàng D3.2 |
| Truy ngược được, kiểm soát quyền | Hàng D3.4, D3.6 |

## 8. Rủi ro, giả định, câu hỏi mở

- **PostgreSQL**: ERPNext v15 chưa hỗ trợ chính thức [NG, CẦN KIỂM]; Sprint 0 phải kiểm tra. Stack mặc định của app dùng `pgvector/pgvector:pg16` (`docker/compose.postgres.yaml`).
- Dữ liệu cá nhân gửi LLM bên ngoài: bắt buộc che; code che bên thuê, địa chỉ bên thuê, CCCD 12 số, SĐT (`ai/pii.py`), không che họ tên tự do; xem Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP [CẦN KIỂM điều khoản cụ thể].
- Bảng `paams_chunk` tạo bằng SQL thô trong `after_install`/`after_migrate` (đã cài đặt); embedding hiện là băm token cục bộ, chưa nối mô hình embedding ngữ nghĩa.
- Object Storage cho File: chưa cài đặt.
- D3.7 ngoài đề bài; có đưa vào demo không là câu hỏi mở.

## 9. Câu hỏi phản biện thường gặp

<details><summary>ERPNext có Stock Reconciliation, sao không dùng cho kiểm kê?</summary>

Nó chỉ cho hàng tồn kho. Đất và công trình không phải Item/Warehouse.
</details>

<details><summary>Auto Repeat tạo định kỳ được rồi, cần gì Inventory Campaign?</summary>

Auto Repeat nhân bản một chứng từ. Đợt rà soát gom nhiều loại tài sản và lưu kết quả từng mục, duy nhất theo kỳ.
</details>

<details><summary>AI có tự gia hạn hay thanh lý hợp đồng không?</summary>

Không. AI chỉ đọc trong địa bàn được phép, gom, xếp ưu tiên, soạn nhắc.
</details>

<details><summary>AI lỗi thì ai nhắc?</summary>

Hệ thống dùng bản nhắc mẫu cố định dựng trong mã (`_build_template_digest`, `source` = `Template`) và vẫn ghi `Notification Log`; việc nhắc không phụ thuộc AI.
</details>

<details><summary>Vì sao pgvector thay Qdrant?</summary>

Cùng giao dịch, sao lưu và cơ chế quyền với dữ liệu nghiệp vụ. Đổi lại phải xử lý rủi ro PostgreSQL với ERPNext.
</details>

## Nguồn

- `require/README.md` mục D3; `docs/paams/_dac-ta-chung.md` mục 2, 3, 4. [Đề bài, đặc tả]
- github.com/frappe/frappe và github.com/frappe/erpnext (version-15): các file nêu ở đầu tài liệu. [DOC]
- github.com/pgvector/pgvector (HNSW). [TECH]

## Bản rút gọn cho slide

![Bản slide gap D3](img/06b-gap-D3-slide.png)

Ảnh 16:9 (1800×1013, cùng cỡ header với ảnh phân rã 01–03). Mỗi nhóm chia 3 cột: **Tận dụng** (dùng nguyên ERPNext/Frappe), **Điều chỉnh** (cấu hình, Workflow, Custom Field), **Làm mới** (code trong app `paams`). Chỉ dùng màu của ảnh phân rã: ★ nền cam là nhóm cốt lõi, khung nét đứt là nhóm mở rộng. Nội dung đã đối chiếu với mã nguồn `app/paams`. Sinh bằng `diagrams/gen-gap-slide.py`, render bằng `diagrams/render.sh <src> <png> 1800`.
