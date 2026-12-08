# 03. Tận dụng Frappe / ERPNext v15 & Phân tích Gap

> Tài liệu này trả lời câu hỏi cốt lõi khi bắt tay cài đặt app `paams`: **Thành phần nào tận dụng nguyên bản từ Frappe/ERPNext v15, thành phần nào cấu hình/mở rộng, thành phần nào phải xây mới, và những tính năng nào của ERPNext tuyệt đối KHÔNG được dùng?**

---

## 1. Thang mức độ đáp ứng (Fit Level)

| Mức độ | Ý nghĩa kỹ thuật trong app `paams` |
|---|---|
| **Dùng ngay (Fit)** | DocType/tính năng lõi của Frappe/ERPNext khớp đúng nghiệp vụ, chỉ nhập dữ liệu / phân quyền |
| **Cấu hình (Config)** | Dùng cơ chế không cần viết code Python phức tạp: `Role`, `User Permission`, `Workflow`, `Custom Field`, `Property Setter`, `Print Format`, `Workspace`, `Number Card`, `Email Template` |
| **Mở rộng (Extend)** | Có lõi sẵn nhưng thiếu ràng buộc/logic đặc thù: viết hook `doc_events`, `validate`, `scheduler_events`, `Script Report`, hoặc thêm bảng/trigger phụ trợ |
| **Xây mới (Build)** | ERPNext không có nghiệp vụ tương ứng (hoặc bản có sẵn xung đột pháp lý): tạo **DocType mới** hoặc **service mới** trong `paams` |

---

## 2. Ma trận Đánh giá Gap theo 5 Module

| Module | Thành phần / Nhóm chức năng | Thứ có sẵn ở Frappe / ERPNext v15 | Cách tận dụng | Phần phải làm mới trong `paams` | Mức độ |
|---|---|---|---|---|---|
| **M1. PAAMS Land** | **1.1 Thửa đất, Biến động & Nguồn gốc** | `Location` (cây địa bàn, có tọa độ/Geolocation), `Version` (`track_changes`), `File` `[DOC]` | `Location` làm cây Xã/Phường → Thôn/Tổ; `Version` làm vết kỹ thuật | Tạo `PAAMS Land Parcel`, `PAAMS Land Status Change`, `PAAMS Land Origin Review`; logic `Asset Conversion` | **Xây mới** |
| | **1.2 Bảng giá, Người thuê & Đấu giá** | DocType engine, `Workflow`, `Print Format` | Khung form, xuất PDF phương án/QĐ | Tạo `PAAMS Land Price Table`, `PAAMS Land Price K Factor`, `PAAMS Lessee`, `PAAMS Land Auction`; logic `< 2` người không thành, trần 10%, bỏ cọc | **Xây mới** |
| | **1.3 Hợp đồng thuê đất & Tiền thuê** | `Workflow`, `Print Format`, `Attach` | Vòng đời chứng từ & in hợp đồng | Tạo `PAAMS Land Lease` + `PAAMS Rent Schedule` (child) + `PAAMS Land Inspection` + `PAAMS Lease Handover`; không dùng ERPNext `Contract` | **Xây mới** |
| | **1.4 Thu hồi & Bồi thường** | DocType engine, `Workflow` | Khung chứng từ phê duyệt | Tạo `PAAMS Land Recovery` + công thức tính $P$ (`Has_Vouchers` vs định mức tỉnh) & hoàn trả tiền thuê | **Xây mới** |
| | **1.5 Xử phạt VPHC** | DocType engine, `Workflow` | Khung trình ký xử phạt | Tạo `PAAMS Land Violation`; logic Xã vs Phường (`×2` đúng Đ.8, Đ.10, Đ.13), gom vợ chồng, khóa duyệt vượt trần 250tr/500tr | **Xây mới** |
| **M2. PAAMS Public Asset** | **2.1 Hồ sơ hạ tầng & Xuống cấp** | `Asset`, `Asset Category`, `Item` (`is_fixed_asset`), `Location`, `is_existing_asset` `[DOC]` | **Một sổ `Asset` chung** cho công trình & thiết bị; phân loại bằng `Asset Category` | Custom Fields trên `Asset` (`paams_loai`, `dien_tich_san`, `so_phong`, `nam_su_dung`, `muc_xuong_cap`, `source_land_parcel`); DocType `PAAMS Condition Assessment` + hook gợi ý bảo trì | **Cấu hình + Mở rộng** |
| | **2.2 Hồ sơ thiết bị, QR & Điều chuyển** | `Asset`, `Asset Movement` (Issue/Transfer/Receipt), nút `Scrap Asset` `[DOC]` | Dùng `Asset Movement` để ghi lịch sử bàn giao/điều chuyển | Custom Fields trên `Asset` (`serial_no` unique, `tinh_trang_su_dung`); hàm sinh QR (`qrcode`) + Print Format tem + route `/app/asset/<name>`; Workflow thanh lý | **Cấu hình + Mở rộng** |
| | **2.3 Kế hoạch & Thực hiện bảo trì** | `Asset Maintenance`, `Asset Maintenance Task`, `Asset Maintenance Team`, `Asset Maintenance Log` (submittable, tự tính `next_due_date` khi Completed) `[DOC]` | Dùng nguyên cặp `Asset Maintenance` (kế hoạch) và `Asset Maintenance Log` (từng đợt) | Custom Fields (`chi_phi_du_kien`, `chi_phi`, `ly_do_doi_huy`, `ngay_du_kien_moi`); Workflow duyệt kế hoạch lớn; hook bắt buộc lý do dời/hủy | **Cấu hình + Mở rộng** |
| | **2.4 Báo sự cố hỏng hóc (mở rộng)** | `Asset Repair` `[DOC]` | Tham khảo hoặc dùng làm tùy chọn | DocType nhẹ `PAAMS Incident` sinh đợt `Asset Maintenance Log` đột xuất để quét chung luồng bảo trì | **Mở rộng** |
| **M3. PAAMS Review & Audit** | **3.1 Quét hạn HĐ & Mốc 5%** | `scheduler_events` (`daily`), `ToDo`, `Notification Log`, `assign_to` `[DOC]` | Scheduler chạy job hằng ngày; `assign_to` giao việc; `Notification Log` báo chuông | DocType dùng chung `PAAMS Review Task` (`dedup_key` unique); jobs `scan_lease_expiry`, `scan_cpi_milestone`, `scan_idle_land`; hook tự đóng task | **Mở rộng** |
| | **3.2 Quét lịch bảo trì** | `scheduler_events`, `ToDo`, `Notification Log` | Đọc `Asset Maintenance Log` chưa Completed/Cancelled | Job `scan_maintenance_due` (≤ 15 ngày / trễ hạn + báo Leader); tái sử dụng `PAAMS Review Task` | **Mở rộng** |
| | **3.3 Kiểm kê tài sản định kỳ** | Scheduler | Chạy job mở đợt kiểm kê tự động | Tạo `PAAMS Inventory Campaign` + child `PAAMS Inventory Item` (Dynamic Link tới cả Đất và `Asset`); job `open_periodic_campaign` | **Xây mới** |
| **M4. PAAMS AI Agent** | **4.1 AI Agent nhắc việc** | RQ queue `long`, Redis, `Email Template`, `Notification Log` | Chạy tác vụ LLM bất đồng bộ trên queue `long`; dùng `Email Template` làm fallback | Service `AI Gateway` (che PII); module `paams.ai` (gom việc, xếp ưu tiên, validate JSON); DocType `PAAMS AI Digest` | **Xây mới** |
| | **4.2 Tiền kiểm pháp lý (6 chốt)** | `Workflow`, `doc_events` | Gắn kiểm tra trước bước trình ký | Module `paams.ai.compliance` kiểm 6 chốt chặn trên Phương án ĐG & Hồ sơ xử phạt | **Xây mới** |
| | **4.3 RAG Hỏi đáp (mở rộng)** | Không có | — | Bảng `paams_chunk` (PostgreSQL + `pgvector` HNSW), pipeline chunk/embed, lọc quyền trước truy hồi | **Xây mới** |
| **M5. PAAMS Core & Governance** | **5.1 Hộp thư & Việc của tôi** | `Notification Log`, `ToDo`, `Workspace`, List View | Hộp thư = `Notification Log`; thông báo realtime qua Socket.IO | Workspace "Việc của tôi" + lọc `PAAMS Review Task` theo người được giao | **Dùng ngay + Cấu hình** |
| | **5.2 Tài liệu số hóa & Toàn vẹn** | `File` (`is_private`, `content_hash`), NGINX `X-Accel-Redirect` `[DOC]` | Cơ chế tệp private của Frappe | `PAAMS Document` + child `PAAMS Document Link` (Dynamic Link đa hồ sơ); job quét SHA-256; tích hợp Object Storage | **Mở rộng** |
| | **5.3 Dashboard Lãnh đạo & Phê duyệt** | `Workspace`, `Number Card`, `Dashboard Chart`, `Script Report`, `Workflow` | Dựng màn hình tổng hợp & hàng đợi duyệt bằng công cụ có sẵn | 6 `Script Report`: (1) Hiện trạng quỹ đất 5%, (2) Tình hình HĐ & hạn thuê, (3) Thu tiền NSNN & nợ chậm nộp, (4) Bảo trì & chi phí, (5) Kết quả kiểm kê định kỳ, (6) Tổng quan tài sản toàn xã | **Cấu hình + Mở rộng** |
| | **5.4 Quản trị, Policy & Audit** | `User`, `Role`, `Role Profile`, `User Permission`, `Version`, `Activity Log`, `Access Log` `[DOC]` | Phân quyền Role + địa bàn `Location`; `Version` theo dõi sửa field | `PAAMS Settings` (Single); **`PAAMS Legal Policy`** (Legal Rule Versioning); trigger DB chặn `UPDATE`/`DELETE` trên bảng audit | **Cấu hình + Mở rộng** |

---

## 3. Chi tiết: Những gì Tận dụng từ Frappe & ERPNext v15

### 3.1. Tận dụng từ Frappe Framework (Nền tảng lõi)

1. **DocType Metadata Engine:** Khai báo cấu trúc dữ liệu một lần qua `doctype.json`, tự động sinh bảng CSDL (`tab*`), giao diện Form/List trên Desk, REST API (`/api/resource/<DocType>`) phục vụ cả React Frontend và quét QR di động `[DOC]`.
2. **Hệ thống Workflow & `docstatus` (0/1/2):** Khóa dữ liệu pháp lý sau khi `Submit` (`docstatus = 1`), quản lý chuyển trạng thái có điều kiện Role duyệt (Lãnh đạo duyệt thanh lý hợp đồng, duyệt phương án đấu giá, duyệt kế hoạch bảo trì lớn).
3. **Phân quyền 4 lớp:** `Role` (chức năng) + `User Permission` trên `Location` (cô lập địa bàn tới từng Thôn/Tổ dân phố) + `permlevel` (bảo vệ trường nhạy cảm như `cccd` ở tầng trường) + `if_owner` `[DOC]`.
4. **Hệ thống bất đồng bộ (Scheduler + Redis + RQ Workers) & Realtime (Socket.IO):** Có sẵn để chạy 3 bộ quét hằng ngày, đẩy tác vụ LLM chậm sang queue `long`, và bắn chuông thông báo realtime xuống trình duyệt `[DOC]`.
5. **Tiện ích giao tiếp & xuất bản:** `Notification Log` (hộp thư chuông), `ToDo` (`assign_to`), `Email Template` (mẫu cố định khi AI lỗi), `Print Format` (Jinja xuất hợp đồng PDF & tem QR), `File` private (`X-Accel-Redirect`).

### 3.2. Tận dụng từ ERPNext (Module `Assets`)

Thay vì xây lại hệ thống quản lý tài sản cố định từ đầu, PAAMS tận dụng trực tiếp các DocType đã chuẩn hóa của ERPNext `Assets`:
- **`Location`** (dạng cây `is_tree`): Làm cây hành chính **Xã/Phường/Đặc khu → Thôn/Tổ dân phố/Khu vực** cho cả D1 (đất) và D2 (công trình, thiết bị).
- **`Asset` & `Asset Category` & `Item` (`is_fixed_asset`)**: Dùng làm sổ tài sản thống nhất cho cả **Công trình hạ tầng** và **Thiết bị, dụng cụ** (bằng cờ `is_existing_asset = 1` để ghi tăng tài sản hiện có mà không qua quy trình mua sắm).
- **`Asset Movement`**: Tái sử dụng hoàn toàn cho nghiệp vụ điều chuyển thiết bị giữa phòng ban / người giữ (`from_employee`, `to_employee`, `source_location`, `target_location`).
- **`Asset Maintenance`, `Asset Maintenance Task`, `Asset Maintenance Team`, `Asset Maintenance Log`**: Tận dụng cơ chế lập kế hoạch theo chu kỳ (`periodicity`) và cơ chế tự tính `next_due_date` khi hoàn thành một đợt (`Completed`).

---

## 4. Danh sách Những thứ BẮT BUỘC KHÔNG DÙNG của ERPNext (và Lý do)

| Tính năng có sẵn của ERPNext/Frappe | Vì sao KHÔNG dùng cho PAAMS | Phương án thay thế trong `paams` |
|---|---|---|
| **ERPNext `Contract`** (module CRM) | (1) Bên đối tác chỉ hỗ trợ `Customer`/`Supplier`/`Employee`, không khớp công dân địa phương; (2) ERPNext có job hằng ngày `update_status_for_contracts` tự động đổi `status` theo ngày `[DOC]` — **vi phạm ràng buộc pháp lý** không tự ý chuyển trạng thái hợp đồng; (3) Không có vòng đời Thanh lý/Lưu trữ/Chu kỳ 5 năm CPI. | Xây mới `PAAMS Land Lease` + `Workflow` do con người chuyển trạng thái. |
| **`Sales Invoice` & `Payment Entry`** | Kéo theo hệ thống tài khoản kế toán kép, công nợ thương mại và thuế; đề bài không kết nối Kho bạc và tiền thuê đất 5% nộp thẳng NSNN cấp xã. | Theo dõi qua `PAAMS Rent Schedule` (chỉ chuyển `Paid` khi có số biên lai Kho bạc hoặc quyết định miễn/giảm). |
| **`Stock Reconciliation`** | Chỉ phục vụ đối chiếu hàng tồn kho (`Item` theo `Warehouse`), không hỗ trợ `PAAMS Land Parcel` hay `Asset` ngoài kho. | Xây mới `PAAMS Inventory Campaign` + `PAAMS Inventory Item` (Dynamic Link). |
| **`Auto Repeat`** | Chỉ nhân bản **một** chứng từ theo lịch; không thể tổng hợp danh mục hỗn hợp (Đất + Công trình + Thiết bị) thành một đợt kiểm kê; và hợp đồng thuê chu kỳ mới bắt buộc qua đấu giá/quyết định chứ không tự gia hạn. | Dùng `PAAMS Inventory Campaign` cho kiểm kê; nút *Tạo hợp đồng chu kỳ mới* thủ công (`hop_dong_truoc`) cho thuê đất. |
| **`Notification` (Days Before/After)** | Chỉ bắn thông báo đơn lẻ, không chống trùng theo nhiều mốc (90/60/30), không bắt buộc người dùng ghi `outcome` xử lý, không có cơ chế cảnh báo lại khi dời lịch bảo trì. | Dùng làm kênh gửi kết hợp với bảng `PAAMS Review Task` (`dedup_key` unique). |
| **Khấu hao tài sản (`calculate_depreciation`)** | Đề bài quản lý hiện trạng sử dụng & bảo trì tài sản công, không hạch toán khấu hao kế toán. | Tắt khấu hao trên `Asset`; dùng giá trị quy ước cho công trình hiện hữu nếu trường nguyên giá bắt buộc khi submit `[CẦN KIỂM]`. |
| **Nhãn `Overdue` của `Asset Maintenance Log`** | Job `update_asset_maintenance_log_status` của ERPNext chỉ đổi nhãn chữ sang `Overdue` `[DOC]`, không giao việc `ToDo`, không báo Lãnh đạo và không cảnh báo mốc sắp đến hạn `≤ 15 ngày`. | Dùng job `scan_maintenance_due` ghi vào `PAAMS Review Task`. |

---

## 5. Lưu ý Kiến trúc Nền tảng khi Implement (`Sprint 0 Gate`)

1. **Cơ sở dữ liệu mục tiêu (`PostgreSQL 16 + pgvector`) vs Dự phòng (`MariaDB`):**
   - Kiến trúc mục tiêu gộp dữ liệu nghiệp vụ (`tab*`) và vector RAG (`paams_chunk`) vào **một PostgreSQL 16 + pgvector** (một giao dịch, một bản sao lưu, lọc quyền trực tiếp bằng SQL).
   - **Rủi ro đã nhận diện:** ERPNext v15 hỗ trợ chính thức MariaDB; PostgreSQL ở ERPNext là chưa chính thức `[NG][CẦN KIỂM]`. Vì vậy **Sprint 0** bắt buộc chạy kiểm chứng toàn bộ luồng `Asset`, `Asset Movement`, `Asset Maintenance`, `Asset Maintenance Log` trên PostgreSQL. Nếu phát sinh lỗi SQL không vá được trong 3 ngày → chuyển phương án dự phòng (**MariaDB cho Frappe/ERPNext + PostgreSQL/pgvector riêng cho AI & Audit**).
   - **Quy tắc viết code trong `app/`:** Mọi truy vấn dữ liệu nghiệp vụ trong `paams` bắt buộc dùng `frappe.qb` hoặc `frappe.db.get_all` — **không viết SQL đặc thù của một DBMS**, ngoại trừ module `paams.ai.rag` thao tác với `paams_chunk`.
2. **Không hardcode hằng số pháp lý:** Toàn bộ ngưỡng (10 năm, 5 năm CPI, 10% phí ĐG, 5–20% đặt trước, 60 ngày thông báo/khắc phục, 250tr/500tr trần xã, 12/18 tháng bỏ hoang, 20%/120 cm đất lúa, 90/60/30 ngày, 15 ngày bảo trì) phải đọc từ `PAAMS Legal Policy` (theo ngày hiệu lực) và `PAAMS Settings`.
