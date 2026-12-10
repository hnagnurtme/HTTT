# Đặc tả chung PAAMS: quyết định dùng cho mọi sơ đồ và tài liệu

> File này chốt các quyết định chung. Mọi ảnh (`img/`) và tài liệu (`01`–`08`) phải nhất quán với file này.
> Nhãn: `[DOC]` tài liệu/mã nguồn Frappe-ERPNext · `[TECH]` công nghệ khác · `[SL]` suy luận · `[CẦN KIỂM]` chưa xác minh.
> Phiên bản mặc định: Frappe/ERPNext version-15.

## 1. Phạm vi và cách chia phân hệ

- Nguồn chân lý: `require/README.md`. Chia 3 phân hệ: **D1 Quỹ đất công ích 5%**, **D2 Tài sản công (hạ tầng + thiết bị)**, **D3 Chức năng dùng chung**.
- Ba bảng mapping cũ (`require/PUBLIC ASSET MANAGEMENT*.png`, mã L01–L08, A01–A08, C01–C06) chỉ là tham khảo. Các nội dung ngoài đề bài trong bảng cũ (đấu giá chi tiết, NĐ 186/2025, điều chuyển liên cơ quan, OCR, khóa sổ kỳ báo cáo) **không** đưa vào phạm vi chính.
- Chức năng cốt lõi ★: D1.4 Rà soát hạn hợp đồng, D2.4 Rà soát lịch bảo trì, D3.1 Rà soát tài sản định kỳ. AI Agent (D3.2) chỉ gom, xếp ưu tiên, soạn nội dung nhắc. Quy tắc cố định quyết định nhắc gì.

## 2. Thang mức đáp ứng (fit level)

| Mức | Nghĩa | Màu (aws-ds.css) |
|---|---|---|
| Dùng ngay (Fit) | DocType/tính năng có sẵn dùng đúng nghiệp vụ, chỉ nhập dữ liệu | `fit-fit` xanh lá |
| Cấu hình (Config) | Có sẵn, chỉ cần cấu hình không code: Role, Workflow, Custom Field, Print Format, Dashboard, Notification | `fit-config` xanh dương |
| Mở rộng (Extend) | Có lõi sẵn, phải viết code trong app `paams`: hook `doc_events`, scheduler, validate, override | `fit-extend` cam |
| Xây mới (Build) | ERPNext không có. Tạo DocType mới trong app `paams` trên Frappe | `fit-build` đỏ |

## 3. Mapping gap theo nhóm chức năng

### D1 – Quỹ đất công ích 5%

| Nhóm | Có sẵn trong Frappe/ERPNext | Tận dụng thế nào | Phải làm mới (app `paams`) | Mức |
|---|---|---|---|---|
| D1.1 Hồ sơ thửa đất | ERPNext không có nghiệp vụ đất. Frappe: DocType engine; ERPNext module Assets: `Location` (cây, có field Geolocation) [DOC], `File`, `Version` (track_changes) | `Location` làm cây địa bàn Xã → Thôn/Tổ dân phố; track_changes ghi người sửa, thời điểm sửa (D1.1.2); `File` đính kèm | DocType **PAAMS Land Parcel** (tờ bản đồ, số thửa, diện tích, loại đất, hiện trạng, Link Location). Ràng buộc duy nhất (tờ, thửa, địa bàn) | Xây mới |
| D1.2 Biến động hiện trạng | `Version` ghi diff field nhưng không có lý do nghiệp vụ, không đính kèm biên bản | Dùng Version làm vết kỹ thuật | DocType **PAAMS Land Status Change** (submittable): hiện trạng cũ → mới, lý do bắt buộc, đính kèm; `on_submit` cập nhật thửa. Report thống kê hiện trạng (Script Report) | Mở rộng |
| D1.3 Hợp đồng cho thuê | ERPNext có `Contract` (CRM) nhưng party chỉ Customer/Supplier/Employee và có job hằng ngày tự đổi status theo ngày (`update_status_for_contracts`, trong `daily_maintenance`) [DOC] → vi phạm ràng buộc "rà soát tự động không tự đổi trạng thái hợp đồng". Không dùng `Sales Invoice`/`Payment Entry` (không kết nối kho bạc, tránh kế toán kép) | `Workflow` cho vòng đời; `Print Format` in hợp đồng; `Attach` biên bản | DocType **PAAMS Land Lease** (submittable + Workflow "Vòng đời hợp đồng": Dự thảo → Chờ duyệt ký → Hiệu lực → Hết hạn, hoặc Chờ duyệt thanh lý → Thanh lý → Lưu trữ; Lãnh đạo duyệt ký và duyệt thanh lý); validate: thời hạn ≤ `MAX_LEASE_YEARS` (10 năm, Đ.179 LĐĐ 2024), mỗi thửa một hợp đồng hiệu lực, phải từ phiên đấu giá thành công hoặc văn bản chấp thuận không đấu giá; `hop_dong_truoc` cho chu kỳ mới; child table **PAAMS Rent Schedule** (kỳ, số tiền, đã nộp/chưa nộp) | Xây mới |
| D1.4 Rà soát hạn hợp đồng ★ | Frappe: `scheduler_events` (hooks.py), `Notification` (sự kiện Days Before/Days After trên field ngày), `ToDo`, `Assignment Rule`, `Notification Log` | Scheduler chạy job hằng ngày; giao việc qua `assign_to` (tạo ToDo); báo qua Notification Log/Email | Job `paams.review.tasks.scan_lease_expiry`; DocType dùng chung **PAAMS Review Task** (khóa chống trùng: doctype + docname + mức + ngày hạn); mức 90/60/30/quá hạn đọc từ **PAAMS Settings**; quá hạn báo lãnh đạo và nhắc lại mỗi tuần ISO đến khi việc đóng; tự đóng task khi hợp đồng kết thúc (`doc_events` on_update_after_submit). `Notification` Days Before không đủ: không chống trùng theo mức, không có kết quả xử lý, không leo thang có điều kiện | Mở rộng |
| D1.5 Xử lý pháp lý quỹ đất (mở rộng, ngoài đề bài) | ERPNext không có đấu giá, xử phạt, thu hồi đất. Frappe: submittable DocType, `Workflow`, field `Geolocation`, `scheduler_events` | Cán bộ lập, Lãnh đạo submit quyết định; Geolocation cho kiểm tra thực địa; scheduler dùng lại **PAAMS Review Task** | DocType **PAAMS Land Auction** (+ child Auction Bidder), **PAAMS Lessee**, **PAAMS Land Origin Review**, **PAAMS Land Inspection**, **PAAMS Land Violation**, **PAAMS Land Recovery**, **PAAMS Lease Handover**, **PAAMS Land Price Table**, **PAAMS Land Price K Factor**, **PAAMS Legal Policy**; job `scan_cpi_milestone`, `scan_idle_land`, `scan_overdue_rent`, `scan_60_day_deadlines` | Xây mới |

### D2 – Tài sản công (hạ tầng + thiết bị)

| Nhóm | Có sẵn trong ERPNext | Tận dụng thế nào | Phải làm mới | Mức |
|---|---|---|---|---|
| D2.1 Hồ sơ hạ tầng | `Asset` (bắt buộc `item_code`, `company`, `location`, `purchase_date`, `gross_purchase_amount` → công trình có sẵn cần Item mẫu + giá trị quy ước),, `Asset Category`, `Location`, `Item` (is_fixed_asset). Cờ `is_existing_asset` ghi tăng tài sản có sẵn, không qua mua hàng [DOC] | Một sổ tài sản chung cho công trình và thiết bị, phân biệt bằng Asset Category | Custom Field trên Asset: loại công trình, diện tích sàn, số phòng, năm sử dụng, `muc_xuong_cap`. DocType **PAAMS Condition Assessment** (lịch sử đánh giá, ảnh). Gợi ý lập kế hoạch khi "nghiêm trọng" (hook) | Cấu hình + Mở rộng |
| D2.2 Hồ sơ thiết bị | `Asset`, `Asset Movement` (purpose Issue/Receipt/Transfer/Transfer and Issue; dòng có source/target_location, from/to_employee; `custodian`, `department` nằm trên `Asset`) [DOC]; Asset có status Scrapped và nút Scrap Asset (sinh Journal Entry) | Asset Movement cho điều chuyển D2.2.4 | Custom Field `serial_no` duy nhất (chặn trùng); sinh QR (thư viện Python `qrcode`/`pyqrcode` [CẦN KIỂM có sẵn trong bench]) + Print Format tem; route quét QR mở `/app/asset/<name>`; Workflow duyệt thanh lý (mở rộng) | Cấu hình + Mở rộng |
| D2.3 Kế hoạch và thực hiện bảo trì | `Asset Maintenance` (task, periodicity, start/end, next_due_date, assign_to), `Asset Maintenance Log` (submittable; `maintenance_status` Planned/Completed/Cancelled/Overdue; Completed thì tự tính `next_due_date`), `Asset Maintenance Team` [DOC] | Kế hoạch = Asset Maintenance; đợt = Asset Maintenance Log; đợt kế tiếp tự sinh theo periodicity | Custom Field trên Log: chi phí, lý do dời/hủy, ngày dự kiến mới; Workflow duyệt kế hoạch lớn trên Asset Maintenance (ngưỡng trong PAAMS Settings) | Cấu hình + Mở rộng |
| D2.4 Rà soát lịch bảo trì ★ | Scheduler, `ToDo`, `Notification Log`. ERPNext có job hằng ngày `update_asset_maintenance_log_status` chỉ đổi nhãn Overdue [DOC] | Đọc Asset Maintenance Log chưa hoàn thành | Job `paams.review.tasks.scan_maintenance_due`: ≤ 15 ngày → sắp đến hạn; quá ngày → trễ hạn + báo lãnh đạo. Dùng lại **PAAMS Review Task**; khóa chống trùng chứa ngày hạn nên đợt bị dời được cảnh báo lại | Mở rộng |
| D2.5 Báo sự cố (mở rộng) | `Asset Repair` (failure_date, mô tả, chi phí) [DOC] | — | DocType nhẹ **PAAMS Incident** → "cần sửa" sinh đợt bảo trì đột xuất (Asset Maintenance Log hoặc Asset Repair [CẦN KIỂM cách nào ít code hơn]) để D2.4 quét chung | Mở rộng |

### D3 – Chức năng dùng chung

| Nhóm | Có sẵn | Tận dụng thế nào | Phải làm mới | Mức |
|---|---|---|---|---|
| D3.1 Rà soát tài sản định kỳ ★ | ERPNext không có kiểm kê tài sản cố định (Stock Reconciliation chỉ cho hàng tồn kho). Frappe có `Auto Repeat` nhưng chỉ nhân bản chứng từ, không gom danh mục | Scheduler | **PAAMS Inventory Campaign** (đợt rà soát, duy nhất theo kỳ) + child **PAAMS Inventory Item** (Dynamic Link tới Land Parcel/Asset; kết quả Khớp/Sai lệch/Không tìm thấy); job `paams.review.tasks.open_periodic_campaign`; báo cáo đợt | Xây mới |
| D3.2 AI Agent nhắc việc | ERPNext/Frappe v15 không có AI Agent lõi. Frappe có RQ queue `long`, Redis, `Email Template`, `Notification Log` | Chạy AI trong worker queue `long`; mẫu cố định bằng Email Template | Module `paams.ai`: gom việc theo cán bộ, xếp ưu tiên, soạn nhắc qua **AI Gateway** (che dữ liệu cá nhân); timeout → gửi mẫu cố định. DocType **PAAMS AI Digest** lưu bản nhắc, prompt version, model, log | Xây mới |
| D3.3 Hộp thư và việc cần xử lý | `Notification Log` (chuông, đã đọc, đọc tất cả), `ToDo`, assign_to [DOC] | Hộp thư = Notification Log; danh sách việc = list view PAAMS Review Task lọc theo người được giao | Trạng thái Mở → Đang xử lý → Đã xong / Bỏ qua (lý do bắt buộc) trên PAAMS Review Task; Workspace "Việc của tôi" | Dùng ngay + Cấu hình |
| D3.4 Tài liệu số hóa | `File` (is_private, attached_to_doctype/name, `content_hash`) [DOC] | File private, Nginx chặn tải khi chưa đăng nhập | **PAAMS Document** (loại, số hiệu, ngày) + child Dynamic Link để một tài liệu gắn nhiều hồ sơ; job kiểm toàn vẹn so SHA-256; lưu trên Object Storage (app S3 cộng đồng [CẦN KIỂM]) | Mở rộng |
| D3.5 Theo dõi và phê duyệt | `Workspace`, `Number Card`, `Dashboard Chart`, `Report Builder`, `Script Report`, `Workflow` | Bảng lãnh đạo, phê duyệt bằng Workflow action | 4 Script Report (hợp đồng theo mức, bảo trì, rà soát, tổng quan) | Cấu hình |
| D3.6 Quản trị hệ thống | `User`, `Role`, `Role Profile`, `User Permission`, `System Settings`, `Version`, `Activity Log`, `Access Log` [DOC] | Role: PAAMS Land Officer, PAAMS Asset Officer, PAAMS Leader, PAAMS Admin; User Permission theo `Location` (địa bàn) | **PAAMS Settings** (Single: ngưỡng 90/60/30, 15 ngày, chu kỳ rà soát, ngưỡng "kế hoạch lớn"); nhật ký không sửa/xóa: trigger PostgreSQL chặn UPDATE/DELETE trên bảng log + chuỗi băm | Cấu hình + Mở rộng |
| D3.7 Tra cứu hỏi đáp (mở rộng) | Không có | — | RAG: bảng `paams_chunk` có cột `vector` (pgvector, HNSW) trong cùng PostgreSQL; lọc quyền trước khi truy hồi; trích tài liệu + số trang; không có căn cứ → từ chối | Xây mới |

## 4. Kiến trúc mục tiêu (PostgreSQL thay MariaDB + Qdrant)

So với sơ đồ cũ `require/image.png`: bỏ MariaDB và Qdrant, thay bằng **một PostgreSQL 16 có extension pgvector**. Các khối khác giữ.

| Vùng | Thành phần | Vai trò |
|---|---|---|
| Người dùng | Trình duyệt web, App mobile (quét QR) | Truy cập HTTPS |
| Viettel IDC (biên) | Load Balancer: WAF, TLS, cổng 443 | Kết thúc TLS, lọc tấn công |
| VPC xã A → VM app-01 (Docker Compose) | NGINX :8080 | Reverse proxy, phục vụ static, `X-Accel-Redirect` cho file private |
| | React Frontend (bản build tĩnh) | Giao diện nghiệp vụ PAAMS (cùng Desk của Frappe) |
| | Frappe/ERPNext Backend (Gunicorn :8000) + app `paams` | Nghiệp vụ, REST API `/api` |
| | Socket.IO :9000 | Đẩy realtime (chuông thông báo) |
| | Scheduler | Kích hoạt job hằng ngày D1.4, D2.4, D3.1 |
| | Redis (cache + queue) | Cache, hàng đợi RQ |
| | RQ Workers (short/default/long) | Job quét, gửi nhắc |
| | AI Worker (Python, queue `long`) | Gom, xếp ưu tiên, soạn nhắc; embed tài liệu (D3.7) |
| | AI Gateway | Che dữ liệu cá nhân (họ tên, CCCD, SĐT, địa chỉ) trước khi gửi ra ngoài; ghi log; giới hạn tốc độ |
| | **PostgreSQL 16 + pgvector** (mã hóa lưu trữ) | Bảng nghiệp vụ `tab*` của Frappe + bảng `paams_chunk(embedding vector)` chỉ mục HNSW. Một giao dịch, một bản sao lưu, một cơ chế quyền |
| Object Storage bucket `paams-xa-a` | `hop-dong/`, `hien-truong/`, `bien-ban/`, `xuat/` | Lưu tệp scan, ảnh, biên bản, báo cáo xuất |
| Bên ngoài | LLM bên ngoài | Chỉ nhận dữ liệu đã che (đường nét đứt đỏ) |
| Vận hành (thêm) | Backup: `pg_dump`/WAL archive ra Object Storage; giám sát | Khôi phục |

Luồng đánh số: (1) người dùng → LB; (2) LB → NGINX; (3) NGINX trả giao diện tĩnh; (4) NGINX `/api` → Backend; (5) Scheduler/Backend đẩy job → Redis; (6) Worker/AI Worker nhận job; (7) AI Worker → AI Gateway; (8) Gateway → LLM (đã che); (9) AI Worker ghi kết quả + vector vào PostgreSQL; Backend đọc/ghi PostgreSQL; Backend và AI Worker đọc/ghi tệp ở Object Storage.

**Rủi ro bắt buộc nêu:** theo diễn đàn Frappe, ERPNext v15 **chưa hỗ trợ chính thức PostgreSQL**; Frappe framework hỗ trợ ở mức thử nghiệm [NG] discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 [CẦN KIỂM trên docs chính thức]. Hệ quả: phải có Sprint 0 chạy thử module Assets trên PostgreSQL. Phương án dự phòng: ERPNext giữ MariaDB, PostgreSQL + pgvector chỉ cho AI (thay Qdrant). Điều kiện chọn lại: nếu Sprint 0 thấy lỗi SQL ở Asset/Asset Maintenance/Asset Movement mà không vá được trong 3 ngày.

Đa đơn vị: **mỗi phường/xã một site Frappe, một database PostgreSQL riêng** (khớp "VPC xã A"). Trong một site, địa bàn Thôn/Tổ dân phố tách bằng `Location` + User Permission.

## 5. Tên file đầu ra

| # | Ảnh `docs/paams/img/` | Tài liệu `docs/paams/` |
|---|---|---|
| 0 | `00-kien-truc-nghiep-vu.png` | — (slide tổng quan D1, D2, D3; sinh bằng `diagrams/gen-tong-quan.py`) |
| 1 | `01-phan-ra-D1.png` | `01-phan-ra-D1-quy-dat-cong-ich.md` |
| 2 | `02-phan-ra-D2.png` | `02-phan-ra-D2-tai-san-cong.md` |
| 3 | `03-phan-ra-D3.png` | `03-phan-ra-D3-dung-chung.md` |
| 4 | `04-gap-D1.png` | `04-gap-D1-erpnext.md` |
| 5 | `05-gap-D2.png` | `05-gap-D2-erpnext.md` |
| 6 | `06-gap-D3.png` | `06-gap-D3-erpnext.md` |
| 6c | `06c-tong-hop-gap.png` | — (tổng hợp gap từ 4b–6b; sinh bằng `diagrams/gen-tong-quan.py`) |
| 7 | `07-kien-truc.png` | `07-kien-truc-he-thong.md` |
| 7b | `07b-kien-truc-phan-mem.png` | `07b-kien-truc-phan-mem.md` |
| — | — | `08-ke-hoach-trien-khai.md` (kế hoạch implement) |
