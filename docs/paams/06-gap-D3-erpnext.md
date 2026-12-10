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
- Frappe v15 không có AI Agent lõi; chưa thấy DocType AI trong lõi [CẦN KIỂM bản mới].

### 3.2 Bảng chi tiết tới chức năng lá

| Mã | Chức năng | Cơ chế Frappe/ERPNext | Việc phải làm |
|---|---|---|---|
| D3.1.1 | Cấu hình chu kỳ rà soát | `Single DocType` | `PAAMS Settings`: `chu_ky` (quý/năm), `ngay_kich_hoat` (mặc định 15 tháng cuối quý) |
| D3.1.2 | Tự lập đợt, mỗi kỳ một đợt | `scheduler_events`; unique | Job `paams.review.tasks.open_periodic_campaign` chạy daily, tạo `PAAMS Inventory Campaign` nếu đến ngày; unique theo (`dia_ban`, `ky`) |
| D3.1.3 | Tổng hợp danh mục | Python query | Điền child `PAAMS Inventory Item` từ Land Parcel, Asset (Dynamic Link) theo địa bàn |
| D3.1.4 | Nhắc cán bộ địa chính | `ToDo`, `Notification Log` | Giao một Review Task cho cán bộ; kênh nhắc do D3.2 soạn |
| D3.1.5 | Ghi kết quả; quét QR xác nhận | Child field Select | `ket_qua` (Khớp, Sai lệch, Không tìm thấy); form di động đọc `/app/asset/<name>` |
| D3.1.6 | Báo cáo đợt | `Script Report` | Tỷ lệ đã rà soát, danh sách sai lệch; gửi lãnh đạo |
| D3.2.1 | Gom việc theo cán bộ | RQ queue `long` | `paams.ai`: nhóm Review Task mới theo `allocated_to` |
| D3.2.2 | Xếp ưu tiên | Logic + LLM qua Gateway | Điểm ưu tiên theo mức, ngày hạn; LLM chỉ sắp thứ tự |
| D3.2.3 | Soạn nội dung | LLM qua **AI Gateway** | Che họ tên, CCCD, SĐT, địa chỉ trước khi gửi; ghi `PAAMS AI Digest` (prompt version, model, log) |
| D3.2.4 | Mẫu cố định khi AI lỗi | `Email Template` | Timeout thì gửi mẫu cố định; việc nhắc không phụ thuộc AI |
| D3.3.1 | Hộp thư theo mức | `Notification Log` | Dùng ngay; `type`/`subject` mang mức thông báo, cảnh báo, khẩn cấp |
| D3.3.2 | Đã đọc (từng cái/tất cả) | `Notification Log.read` | Dùng ngay |
| D3.3.3 | Danh sách việc, lọc trạng thái, hạn | List view `PAAMS Review Task` | Cấu hình bộ lọc "Giao cho tôi" |
| D3.3.4 | Cập nhật trạng thái; Bỏ qua cần lý do | Select, `validate` | Mở, Đang xử lý, Đã xong, Bỏ qua; `ly_do_bo_qua` bắt buộc khi Bỏ qua |
| D3.3.5 | Đi thẳng tới hồ sơ | `Notification Log.document_type/document_name`, `link` | Dùng ngay |
| D3.4.1 | Tải lên | `File` | Dùng ngay |
| D3.4.2 | Gắn với nhiều hồ sơ | Dynamic Link | `PAAMS Document` + child Dynamic Link |
| D3.4.3 | Kiểm tra toàn vẹn | `File.content_hash`, `scheduler_events` | Job so SHA-256 lúc tải với hiện tại; cờ khi lệch |
| D3.4.4 | Xem/tải theo quyền | `is_private`, Nginx, User Permission | Cấu hình; lưu Object Storage [CẦN KIỂM] |
| D3.5.1 đến .4 | Bảng tổng quan, hợp đồng, bảo trì, rà soát | `Workspace`, `Number Card`, `Dashboard Chart`, `Script Report` | 4 Script Report + Number Card |
| D3.5.5 | Phê duyệt | `Workflow` | Cấu hình action cho role PAAMS Leader |
| D3.6.1 | Đăng nhập, đăng xuất | `User`, phiên Frappe | Dùng ngay |
| D3.6.2 | Quản lý tài khoản | `User`, `Role Profile` | Cấu hình |
| D3.6.3 | Phân quyền theo mảng và địa bàn | `Role`, `User Permission` theo `Location` | Role: PAAMS Land Officer, Asset Officer, Leader, Admin |
| D3.6.4 | Cấu hình tham số | Single DocType | `PAAMS Settings` |
| D3.6.5 | Nhật ký kiểm toán bất biến | `Version`, `Activity Log`, `Access Log` | Trigger PostgreSQL chặn UPDATE/DELETE bảng log + chuỗi băm (mở rộng tầng CSDL) |
| D3.7.1 | Hỏi đáp có trích dẫn | Không có | `paams_chunk` (cột `vector`, pgvector, HNSW); RAG trích tài liệu và số trang |
| D3.7.2 | Từ chối khi không có căn cứ | Ngưỡng điểm | Không có chunk đạt ngưỡng thì trả "không có thông tin" |

## 4. Quyết định thiết kế và lý do

1. **Rà soát định kỳ xây mới**: không thứ gì trong ERPNext/Frappe gom đất, công trình, thiết bị thành một đợt duy nhất theo kỳ rồi ghi kết quả từng mục.
2. **Quy tắc cố định quyết định nhắc gì, AI chỉ lo nhắc thế nào.** Mốc hạn có hệ quả pháp lý; LLM có thể sai. Khi AI lỗi, việc nhắc vẫn đi bằng mẫu cố định. [SL, ràng buộc đề bài]
3. **Hộp thư = `Notification Log`**, không xây hộp thư riêng: có sẵn chuông, đã đọc, liên kết.
4. **pgvector cùng PostgreSQL** thay Qdrant: một giao dịch, một bản sao lưu, một cơ chế lọc quyền trước khi truy hồi (xem `_dac-ta-chung.md` mục 4). Rủi ro: ERPNext v15 chưa hỗ trợ chính thức PostgreSQL; phương án dự phòng là MariaDB cho ERPNext và PostgreSQL + pgvector chỉ cho AI.

## 5. Danh sách DocType, field, hook mới của phân hệ

| Loại | Tên | Chi tiết |
|---|---|---|
| DocType | **PAAMS Inventory Campaign** | `ky` (quý/năm), `dia_ban`, `ngay_lap`, `trang_thai`, `inventory_items` Table; unique (`dia_ban`, `ky`) |
| Child | **PAAMS Inventory Item** | `loai_tai_san` (Link DocType), `tai_san` (Dynamic Link), `ket_qua` (Khớp/Sai lệch/Không tìm thấy), `ghi_chu`, `nguoi_xac_nhan` |
| DocType | **PAAMS AI Digest** | `nguoi_nhan`, `noi_dung`, `prompt_version`, `model`, `da_gui_bang_mau_co_dinh`, `log` |
| DocType | **PAAMS Document** | `loai`, `so_hieu`, `ngay`, `file`, `sha256`, child `lien_ket` (Dynamic Link) |
| Bảng | `paams_chunk` | `doc_ref`, `trang`, `noi_dung`, `embedding vector(n)`, chỉ mục HNSW; không phải DocType Frappe, tạo bằng migration/patch [CẦN KIỂM cách tích hợp] |
| Single | **PAAMS Settings** | Ngưỡng 90/60/30, 15 ngày, `chu_ky`, `ngay_kich_hoat`, `nguong_ke_hoach_lon` |
| Dùng chung | **PAAMS Review Task** | Thêm trạng thái Mở/Đang xử lý/Đã xong/Bỏ qua, `ly_do_bo_qua` |
| Script Report | 4 báo cáo | Hợp đồng theo mức, bảo trì, rà soát, tổng quan |
| Workspace | "Việc của tôi", Bảng lãnh đạo | Number Card, Dashboard Chart |
| Hook | `scheduler_events.daily` | `paams.review.tasks.open_periodic_campaign`, job kiểm toàn vẹn tài liệu |
| Hook | Queue `long` | `paams.ai.compose_digest`, `paams.ai.embed_documents` |
| Role | PAAMS Land Officer, PAAMS Asset Officer, PAAMS Leader, PAAMS Admin | |
| CSDL | Trigger chặn UPDATE/DELETE | Trên bảng nhật ký; chuỗi băm |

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

- **PostgreSQL**: ERPNext v15 chưa hỗ trợ chính thức [NG, CẦN KIỂM]; Sprint 0 phải kiểm tra.
- Dữ liệu cá nhân gửi LLM bên ngoài: bắt buộc che; xem Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP [CẦN KIỂM điều khoản cụ thể].
- Cách tạo bảng `paams_chunk` ngoài DocType trong Frappe (patch/after_migrate) [CẦN KIỂM].
- Object Storage cho File qua app cộng đồng S3 [CẦN KIỂM].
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

Hệ thống gửi mẫu cố định bằng Email Template; việc nhắc không phụ thuộc AI.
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

Ảnh 16:9 (1920×1080), chỉ giữ tên nhóm, DocType chính và mức đáp ứng. Sinh bằng `diagrams/gen-gap-slide.py`.
