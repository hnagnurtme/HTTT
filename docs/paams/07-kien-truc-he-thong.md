# Hình 7. Kiến trúc hệ thống PAAMS: Viettel IDC, Docker Compose, một PostgreSQL 16 + pgvector

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [NG] nguồn ngoài · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15 (image ERPNext v15.128.0). Thời điểm viết: 12/2026.

![Kiến trúc hệ thống PAAMS: trình duyệt; trong Viettel IDC có máy chủ Docker Compose (paams-ui, NGINX, Frappe/ERPNext, Socket.IO, Scheduler, redis-cache, redis-queue, RQ workers, PostgreSQL + pgvector, volume sites) và AI Gateway; LLM ở nhóm Bên ngoài](img/07-kien-truc.png)

## 1. Ảnh này trả lời câu hỏi gì

1. Hệ thống **đang chạy** gồm những thành phần nào, và một yêu cầu của cán bộ đi qua những thành phần nào để ra kết quả?
2. Dữ liệu nằm ở đâu: bảng nghiệp vụ và vector trong PostgreSQL, tệp đính kèm trên volume `sites` (đĩa của máy chủ), hàng đợi trong `redis-queue`.
3. **Chỗ nào dữ liệu rời hạ tầng**: chỉ một chỗ là bước (9), AI Gateway → LLM bên ngoài, và chỉ gửi dữ liệu đã che. Trạng thái code của bước này: mục 1.1.
4. Phần nào của thiết kế mục tiêu (Load Balancer, Object Storage, sao lưu, VPC) **chưa có trong hệ thống đang chạy** (ảnh không vẽ; xem mục 1.1 và 3.3).

Ảnh dùng cho slide nên chỉ ghi tên thành phần, cổng và số bước; phần giải thích nằm trong tài liệu này.

Ảnh vẽ theo `app/docker/compose.yaml` và `app/docker/compose.postgres.yaml`. Phiên bản trước của tài liệu này mô tả thiết kế mục tiêu (hạ tầng Viettel IDC, VPC, Load Balancer, Object Storage, AI Worker riêng); nay tách rõ: mục 1.1 nói chỗ lệch, các mục còn lại nói hiện trạng.

### 1.1. Thiết kế mục tiêu so với hiện trạng

| Hạng mục | Thiết kế mục tiêu | Hiện trạng (bằng chứng) |
|---|---|---|
| Hạ tầng | Viettel IDC, mỗi xã một VPC | Ảnh đặt máy chủ Docker Compose và AI Gateway trong Viettel IDC (nơi triển khai dự kiến). Repo chỉ có `app/docker/compose.yaml`, không có cấu hình IDC hay VPC `[SL]` |
| Điểm vào | Load Balancer: TLS, WAF, cổng 443 | Không có. Người dùng vào `paams-ui` (:5174) và NGINX (:8080) qua HTTP |
| Giao diện | React bản build tĩnh do NGINX phục vụ | `paams-ui` là Vite dev server :5174, proxy sang NGINX :8080 |
| Tệp đính kèm | Object Storage, 4 prefix | Volume `sites` trên đĩa máy chủ |
| Sao lưu | WAL archive + `pg_dump` ra Object Storage | Không có dịch vụ sao lưu trong Compose |
| Mã hóa lưu trữ | Mã hóa đĩa/volume, khóa tách riêng | Chưa cấu hình |
| AI Worker | Container riêng | Không có: digest AI chạy trong `queue-long` (`paams.ai.digest.generate_digest_for_user`) |
| AI Gateway | Che dữ liệu rồi mới gọi LLM bên ngoài (bước 9) | Dịch vụ FastAPI riêng `app/ai-gateway` (:8090), **ngoài Compose**, che CCCD/SĐT, ghi log đã che. Trong `main.py` hiện tại Gateway trả tóm tắt theo quy tắc; lời gọi LLM do nhóm đang phát triển `[CẦN KIỂM]` |
| Embedding RAG | Mô hình ngữ nghĩa | `local-hash-v1` (băm token), không ngữ nghĩa (`paams/ai/rag.py`) |
| Nhật ký không sửa/xóa | Trigger + chuỗi băm | Có trigger chặn `UPDATE`/`DELETE`; **chưa có chuỗi băm** |

## 2. Cách đọc ảnh

| Ký hiệu | Nghĩa |
|---|---|
| Icon vuông kèm tên (kiểu sơ đồ AWS) | Một thành phần; dòng nhỏ dưới tên là cổng hoặc công nghệ |
| Khung đậm có icon "Viettel IDC" | Hạ tầng triển khai; chứa máy chủ và AI Gateway |
| Khung xám "Máy chủ · Docker Compose" | Một máy chủ chạy các container của Compose |
| Khung xám mảnh "RQ workers" | Nhóm hai worker `queue-short`, `queue-long` |
| Khung nét đứt xám "Người dùng", "Bên ngoài" | Ngoài hệ thống, ngoài ranh giới tin cậy: trình duyệt của cán bộ, lãnh đạo; LLM bên ngoài |
| Icon mực | Thành phần thường |
| Icon cam kèm ★ | Thành phần của **đường rà soát tự động**: Scheduler và `queue-long` |
| Mũi tên nét liền | Gọi đồng bộ |
| Mũi tên nét đứt | Bất đồng bộ qua `redis-queue` |
| Vòng tròn số | Thứ tự luồng chính (1)–(9); (9) là dữ liệu đã che đi ra LLM |

Ảnh chỉ dùng mực, xám và cam, cùng bảng màu với ảnh phân rã 01–03. Thứ tự đọc: Trình duyệt → `paams-ui` → NGINX → Frappe/ERPNext → PostgreSQL; sau đó đường nền: Scheduler → `redis-queue` → RQ workers → PostgreSQL, và `queue-long` → AI Gateway → LLM.

## 3. Giải thích chi tiết

### 3.1. Luồng (1)–(9)

| Bước | Từ → đến | Nội dung |
|---|---|---|
| (1) | Trình duyệt → `paams-ui` :5174 | HTTP; giao diện React của cán bộ, lãnh đạo |
| (2) | `paams-ui` → NGINX :8080 | Vite proxy `/api` sang NGINX |
| (3) | NGINX → Backend :8000 | `/api` (REST của Frappe) tới Gunicorn |
| (4) | Backend ↔ PostgreSQL | Đọc/ghi bảng `tab*` và `paams_chunk` |
| (5) | Scheduler → `redis-queue` (nét đứt) | Đặt lịch job: 7 job hằng ngày, 1 job hằng tuần, và cron `0 7 * * *` chạy `paams.ai.digest.enqueue_all` (`app/paams/paams/hooks.py`) |
| (6) | `redis-queue` → RQ workers (nét đứt) | `queue-short` (hàng short, default) và `queue-long` (hàng long, default, short) nhận job |
| (7) | RQ workers → PostgreSQL | Ghi PAAMS Review Task và PAAMS AI Digest |
| (8) | `queue-long` → AI Gateway | `POST /v1/digest`; Gateway che CCCD, SĐT rồi ghi log đã che |
| (9) | AI Gateway → LLM bên ngoài | Chỉ dữ liệu đã che. **Luồng thiết kế**; trong `app/ai-gateway/main.py` hiện tại Gateway trả tóm tắt theo quy tắc, lời gọi LLM do nhóm đang phát triển `[CẦN KIỂM]` |

Các mũi tên không đánh số: NGINX → Socket.IO (`/socket.io`); `redis-queue` → Socket.IO (sự kiện realtime qua pub/sub; `redis_socketio` trỏ cùng `redis-queue` trong `compose.yaml`); Backend → `redis-cache` (cache); Backend → `redis-queue` (đẩy job); Backend → Volume `sites` (đọc/ghi tệp).

Tính năng QR (không phải thành phần): mã QR của tài sản chứa URL dựng từ site config `paams_ui_url` (nếu trống thì dùng URL site Frappe), đường dẫn `/#/infra?search=` hoặc `/#/equipment?search=` (`app/paams/paams/tai_san/qr.py`). Quét QR chỉ mở URL đó trong trình duyệt, tức quay về luồng (1); không có ứng dụng di động.

**Đơn giản hóa có chủ ý [SL]:** ảnh vẽ `queue-long` → AI Gateway ở bước (8) cho gọn; thực tế job vào `queue-long` rồi hàm Python gọi Gateway bằng HTTP. Ảnh cũng gộp việc Backend đẩy job với việc Scheduler đặt lịch: cả hai cùng ghi vào `redis-queue`. Cơ chế Frappe phát sự kiện realtime qua Redis tới Socket.IO: [CẦN KIỂM chi tiết v15].

### 3.2. Bảng thành phần: vai trò, vì sao cần, bỏ đi thì hỏng gì

| Thành phần | Vai trò | Vì sao cần | Bỏ đi thì hỏng gì |
|---|---|---|---|
| `configurator` (chạy một lần) | Ghi cấu hình bench (địa chỉ DB, `redis_cache`, `redis_queue`, `redis_socketio`) | Mọi container dùng chung một cấu hình, không sửa tay từng nơi | Các container không biết DB và Redis ở đâu, không khởi động đúng |
| Trình duyệt | Giao diện người dùng: cán bộ xã, lãnh đạo | Người dùng làm việc ở trụ sở; quét QR xong cũng mở bằng trình duyệt | Mất đường truy cập |
| `paams-ui` :5174 (React, Vite dev server) | Giao diện nghiệp vụ PAAMS, proxy sang NGINX :8080 | Màn hình "Việc của tôi", bảng lãnh đạo | Chỉ còn Desk mặc định của Frappe; mất trải nghiệm đã thiết kế. Lưu ý: đây là dev server, chưa phải bản build production |
| NGINX :8080 (`frontend`) | Reverse proxy `/api`, `/socket.io`; phục vụ Desk và tệp | Gunicorn không nên phục vụ tệp tĩnh/lớn và không nên nhận trực tiếp WebSocket | Backend chịu tải tệp; Socket.IO không có đường vào |
| Backend :8000 (Gunicorn, ERPNext v15 + app `paams`) | Nghiệp vụ, phân quyền, REST `/api`, DocType | Chứa toàn bộ quy tắc D1–D3 | Hệ thống không còn nghiệp vụ |
| Socket.IO :9000 (`websocket`) | Đẩy thông báo realtime (chuông, D3.3) | Cán bộ thấy việc mới không cần tải lại trang | Thông báo chỉ thấy khi tải lại; hệ thống vẫn chạy |
| Scheduler (`bench schedule`) | Kích hoạt job theo `scheduler_events` | Chức năng cốt lõi ★ chạy **tự động** | Không có rà soát tự động: mất giá trị chính của đề tài |
| `redis-cache` | Cache của Frappe | Giảm truy vấn lặp tới DB | Chậm; Frappe không chạy đúng vì cache là thành phần bắt buộc của bench |
| `redis-queue` (AOF bật; cũng là `redis_socketio`) | Hàng đợi RQ và pub/sub realtime | Tách việc nặng khỏi request; AOF giúp job chưa chạy sống sót khi Redis khởi động lại | Job không xếp hàng được; không có realtime |
| `queue-short` (short, default) | Worker cho job ngắn | Job nhỏ không bị job dài chặn | Job short/default tồn đọng |
| `queue-long` ★ (long, default, short) | Worker cho job dài, gồm digest AI `generate_digest_for_user` | Lời gọi Gateway chậm hoặc lỗi: phải ở nền với timeout | Vẫn có Review Task nhưng mất digest ưu tiên |
| PostgreSQL 16 + pgvector (`db`, ảnh `pgvector/pgvector:pg16`) | Bảng `tab*`, `paams_chunk` (vector, HNSW), trigger chặn sửa/xóa nhật ký | Một nguồn sự thật, một giao dịch | Mất toàn bộ dữ liệu nghiệp vụ và chỉ mục vector |
| Volume `sites` | Tệp đính kèm, cấu hình site trên đĩa máy chủ | Tệp lớn không để trong DB | Mất đính kèm, bằng chứng nghiệp vụ (D3.4); **không có bản sao lưu** nên hỏng đĩa là mất |
| AI Gateway :8090 (FastAPI, ngoài Compose) | Che CCCD (12 chữ số) và số điện thoại rồi mới gọi LLM; ghi log tác vụ đã che | Điểm kiểm soát duy nhất của luồng đi ra | Digest rơi về mẫu trong mã; mất điểm che/ghi log tập trung. Hiện `main.py` trả tóm tắt theo quy tắc, bước gọi LLM đang phát triển `[CẦN KIỂM]` |
| LLM bên ngoài (nhóm "Bên ngoài") | Soạn nội dung nhắc, trả lời RAG; nhận dữ liệu đã che qua bước (9) | Chất lượng ngôn ngữ cao khi cần | Vẫn chạy: Gateway hoặc LLM lỗi thì dùng mẫu cố định (mục 5); mất phần soạn thông minh |

Phương án dự phòng (`app/docker/compose.fallback.yaml`): MariaDB 11.8 cho ERPNext và một dịch vụ `vector-db` (pgvector) riêng cho vector.

### 3.3. Thiết kế mục tiêu không có trong hệ thống đang chạy

Load Balancer (HTTPS 443, TLS, WAF), Object Storage (thay volume), sao lưu (WAL archive + `pg_dump`), mỗi xã một VPC là thiết kế mục tiêu [SL] từ `_dac-ta-chung.md`; ảnh không vẽ chúng và `app/docker/` không có cấu hình tương ứng. Ảnh chỉ giữ lớp Viettel IDC để chỉ nơi triển khai. Rủi ro tương ứng: mục 8 và 10.

### 4.1. Thẻ quyết định: Vì sao một PostgreSQL thay MariaDB + Qdrant

| Mục | Nội dung |
|---|---|
| **Vấn đề** | Hệ thống có hai loại dữ liệu cần truy vấn: bảng nghiệp vụ có quan hệ và giao dịch (hợp đồng, tài sản, task rà soát) và vector của các đoạn tài liệu cho RAG (D3.7). Sơ đồ cũ dùng MariaDB cho loại thứ nhất và Qdrant cho loại thứ hai: hai kho, hai cách sao lưu, hai mô hình quyền, một job đồng bộ giữa chúng |
| **Lựa chọn** | **Một PostgreSQL 16 + extension pgvector**: bảng `tab*` và bảng `paams_chunk(embedding vector)` trong cùng database của site, chỉ mục HNSW cho vector `[TECH]` github.com/pgvector/pgvector |
| **Phương án thay thế** | (A) MariaDB + Qdrant như cũ. (B) MariaDB 11.8 có kiểu `VECTOR` (một DB, không đổi engine). (C) MariaDB cho ERP + PostgreSQL chỉ cho AI (thay Qdrant) |
| **Đánh đổi** | Được: một kho, một giao dịch, một bản sao lưu, một cơ chế quyền; xóa hồ sơ thì xóa vector trong cùng giao dịch. Mất: **ERPNext v15 chưa hỗ trợ chính thức PostgreSQL** (rủi ro tương thích, xem 4.3); mất đường kiểm thử chính của Frappe (MariaDB); cộng đồng và tài liệu Frappe chủ yếu theo MariaDB |
| **Bối cảnh 2026** | MariaDB đã có Vector (GA từ 11.8 LTS) nên lý do "đổi sang Postgres để có vector" yếu đi `[TECH]` mariadb.com/kb/en/vector-overview. pgvector 0.8.x trưởng thành, có HNSW/IVFFlat `[TECH]`. Frappe đang làm hỗ trợ Postgres trên nhánh phát triển, chưa cam kết thời hạn `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 |
| **Khi nào nên đổi** | Sprint 0 thấy lỗi SQL ở Asset, Asset Maintenance, Asset Movement mà không vá được trong 3 ngày → chuyển sang (C). Quy mô vượt khả năng một node hoặc truy vấn vector làm chậm giao dịch → tách vector ra node riêng (đã có sẵn dạng `vector-db` trong `compose.fallback.yaml`) |

**Bảng so sánh tiêu chí** (A = MariaDB + Qdrant, B = MariaDB 11.8 Vector, C = MariaDB ERP + PostgreSQL cho AI, **P = một PostgreSQL**)

| Tiêu chí | A. MariaDB + Qdrant | B. MariaDB 11.8 Vector | C. MariaDB (ERP) + PostgreSQL (AI) | **P. Một PostgreSQL + pgvector** |
|---|---|---|---|---|
| Toàn vẹn giao dịch giữa dữ liệu và vector | Không: hai hệ, đồng bộ nền, có độ trễ và có thể lệch | Có: cùng DB, cùng giao dịch `[SL]` | Không: hai hệ, phải đồng bộ qua job | **Có**: cùng DB, cùng giao dịch |
| Số thành phần vận hành | 2 kho + job đồng bộ | **1** | 2 kho + job đồng bộ | **1** |
| Sao lưu và khôi phục | Hai quy trình, khó khôi phục nhất quán một thời điểm | Một quy trình | Hai quy trình | Một quy trình (WAL + `pg_dump`) |
| Phân quyền | Quyền Frappe ở một nơi, quyền Qdrant ở nơi khác (payload) | Một nơi, JOIN trực tiếp với dữ liệu quyền | Hai nơi | Một nơi, JOIN với bảng quyền; vẫn kiểm lại bằng `has_permission` |
| Tương thích ERPNext v15 | Chính thức (MariaDB) | Chính thức ở phía MariaDB; Frappe v15 chạy trên MariaDB 11.8 hay không: `[CẦN KIỂM]` | Chính thức | **Chưa chính thức** `[NG]`; cần Sprint 0 |
| Hiệu năng ở quy mô 1 xã (vài chục nghìn đoạn văn bản) | Dư sức | Đủ; mới, cần benchmark `[CẦN KIỂM]` | Đủ | Đủ: HNSW trên vài chục nghìn vector là tải nhỏ `[SL]` |
| Lọc quyền khi tìm vector | Lọc payload là tính năng lõi `[CẦN KIỂM]` | SQL cùng bảng; hành vi lọc kết hợp chỉ mục `[CẦN KIỂM]` | SQL | SQL đầy đủ; chỉ mục xấp xỉ **lọc sau**, có thể thiếu kết quả (dùng `hnsw.iterative_scan` hoặc lọc theo xã/địa bàn bằng partial index) `[TECH]` |
| Chi phí | Hai dịch vụ self-host | Thấp nhất | Hai dịch vụ | Thấp |

**Khuyến nghị.** Chọn **P (một PostgreSQL + pgvector)** làm kiến trúc (hiện đang chạy: `compose.postgres.yaml`), **với điều kiện** Sprint 0 chứng minh module Assets (Asset, Asset Maintenance, Asset Movement) và các DocType `paams` chạy đúng trên PostgreSQL. Nếu điều kiện không đạt trong 3 ngày vá: chọn **C** (đã có `compose.fallback.yaml`). Nếu cả P lẫn C đều bị tổ chức từ chối vì không có đội vận hành PostgreSQL: chọn **B**, nhưng chỉ sau khi xác minh Frappe v15 chạy ổn trên MariaDB 11.8 `[CẦN KIỂM]`. Phương án A bị loại vì với 1 xã (vài chục nghìn đoạn) chi phí vận hành thêm Qdrant lớn hơn lợi ích `[SL]`.

Lưu ý nhất quán với `knowledge/the-vi-sao/06-frappe-ai-vector-rag.md`: QĐ-06.3 khuyến nghị **không** đổi cả Frappe sang PostgreSQL chỉ để có pgvector. Quyết định ở đây khác vì hai lý do cụ thể của PAAMS: (a) quy mô nhỏ và yêu cầu "xóa/sửa hồ sơ thì vector đi theo trong một giao dịch", (b) đặc tả chung đã chốt PostgreSQL, và rủi ro được bảo hiểm bằng phương án C. Nếu Sprint 0 thất bại thì quay về đúng khuyến nghị của QĐ-06.3.

### 4.2. Các quyết định khác trong ảnh

| Quyết định | Lý do | Phương án khác và đánh đổi |
|---|---|---|
| Mỗi xã một site, một database PostgreSQL riêng (mục tiêu; hiện chạy một site) | Cô lập dữ liệu giữa các đơn vị; trong site tách địa bàn bằng `Location` + User Permission [SL] | Một site chung nhiều xã (shared schema): rẻ hơn nhưng lộ dữ liệu chéo xã nếu sai quyền; khó xóa dữ liệu một xã |
| Một máy chủ + Docker Compose | Quy mô một xã: đơn giản, rẻ; cả stack dựng bằng một lệnh | Kubernetes: chịu lỗi tốt, vận hành nặng với đội nhỏ; Frappe Cloud: hết lo vận hành nhưng dữ liệu ra ngoài. Đánh đổi: một máy là một điểm lỗi |
| Hai Redis (`redis-cache`, `redis-queue`) | Mất cache không được kéo theo mất hàng đợi; chỉ queue cần AOF | Một Redis: ít container hơn nhưng cache bị đẩy bởi chính sách bộ nhớ có thể ảnh hưởng queue |
| Hai worker `queue-short`, `queue-long` | Job AI dài không chặn job quét ngắn | Một worker: đơn giản, nhưng job chậm làm trễ job khác |
| AI Gateway tách riêng, ngoài Compose | Một cổng để che dữ liệu, ghi log trước khi gọi LLM; có thể đổi/nâng cấp độc lập | Gọi LLM trực tiếp từ worker: ít thành phần, không có chỗ kiểm soát tập trung. Đánh đổi hiện tại: Gateway chưa nằm trong Compose nên phải khởi chạy riêng |
| Tệp trên volume `sites` | Đơn giản, đủ cho giai đoạn đầu | Object Storage: mở rộng và sao lưu tốt hơn, nhưng cần app S3 cộng đồng `[CẦN KIỂM]`. Hiện gắn với máy chủ, chưa sao lưu |
| Frappe ghi file private + `X-Accel-Redirect` | Kiểm quyền ở Backend, tải tệp do NGINX [DOC] | Presigned URL từ Object Storage: giảm tải máy chủ nhưng phải quản lý hạn URL |
| Che dữ liệu hai lớp: `paams/ai/pii.py` trước khi gọi, Gateway che lần nữa trước khi gọi LLM | Không phụ thuộc một điểm duy nhất | Một lớp: gọn hơn nhưng một lỗi che là lộ dữ liệu |

### 4.3. Rủi ro bắt buộc nêu

Theo diễn đàn Frappe, ERPNext v15 **chưa hỗ trợ chính thức PostgreSQL**; Frappe framework hỗ trợ ở mức thử nghiệm `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 (`[CẦN KIỂM]` trên docs chính thức). Hệ quả: phải kiểm thử module Assets trên PostgreSQL (Sprint 0). **Dự phòng đã có trong repo:** `app/docker/compose.fallback.yaml` giữ MariaDB 11.8 cho ERPNext và tách một `vector-db` pgvector cho vector (phương án C). Trong chế độ dự phòng, `paams_chunk` và trigger nhật ký (chỉ tạo khi `db_type` là postgres, `install.py`) không nằm trong DB của ERPNext: cần kiểm cách ứng dụng nối tới `vector-db` `[CẦN KIỂM]`.

## 5. Luồng job rà soát hằng ngày → digest AI → nhắc việc

```mermaid
sequenceDiagram
    participant S as "Scheduler"
    participant R as "redis-queue"
    participant W as "RQ workers"
    participant DB as "PostgreSQL"
    participant Q as "queue-long"
    participant G as "AI Gateway"
    participant L as "LLM ben ngoai"
    S->>R: "Dua job scan_* (7 job hang ngay)"
    R->>W: "Giao job"
    W->>DB: "Doc hop dong, lich bao tri den han"
    W->>DB: "Tao PAAMS Review Task, chong trung"
    S->>R: "Cron 0 7 * * *: enqueue_all"
    R->>Q: "generate_digest_for_user (queue long)"
    Q->>DB: "Gom task mo theo can bo, tinh diem uu tien"
    Q->>Q: "Che ben thue, dia chi, CCCD, SDT (ai/pii.py)"
    Q->>G: "POST /v1/digest (token tuy chon)"
    alt "Gateway tra loi trong ai_timeout_s"
        G->>G: "Che CCCD, SDT, ghi log"
        G->>L: "Buoc 9: du lieu da che (thiet ke; code hien tai tom tat theo quy tac, CAN KIEM)"
        L-->>G: "Noi dung nhac"
        G-->>Q: "Tom tat / noi dung nhac"
        Q->>DB: "Luu PAAMS AI Digest"
    else "Gateway/LLM loi, timeout hoac ai_gateway_url rong"
        Q->>Q: "Dung mau co dinh _build_template_digest"
        Q->>DB: "Luu PAAMS AI Digest (nguon Template)"
    end
```
*Hình 7.1. Job rà soát hằng ngày, digest AI trong `queue-long`, bước (9) gọi LLM, nhánh lỗi quay về mẫu trong mã.*
*Nguồn: `app/paams/paams/hooks.py`, `paams/ai/digest.py`, `app/ai-gateway/main.py`.*

Nguyên tắc: **quy tắc cố định quyết định nhắc gì** (ngưỡng 90/60/30 ngày, 15 ngày); digest chỉ gom, xếp ưu tiên (`score_task`) và diễn đạt. Nhánh lỗi **không làm mất việc**: Review Task đã được tạo trước đó. Trạng thái bước (9): Gateway hiện trả tóm tắt theo quy tắc, lời gọi LLM đang được nhóm phát triển `[CẦN KIỂM]`. Mẫu dự phòng là hàm `_build_template_digest` trong mã, **không** phải Email Template của Frappe. Việc gửi thông báo tới người dùng không nằm trong hàm trên [CẦN KIỂM kênh gửi].

## 6. Bảo mật và dữ liệu cá nhân

**Khung pháp lý.** Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP (hiệu lực 01/01/2026) thay thế Nghị định 13/2023/NĐ-CP theo các nguồn tư vấn `[NG]` pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html. Số điều, thời hạn, mẫu hồ sơ cụ thể: `[CẦN KIỂM]` trên văn bản gốc.

| Nguyên tắc (suy luận từ yêu cầu bảo vệ dữ liệu cá nhân) `[SL]` | Đã cài đặt | Chưa cài đặt / kế hoạch | Điều khoản |
|---|---|---|---|
| Tối thiểu hóa dữ liệu | Payload gửi Gateway chỉ gồm task rút gọn (loại, mức, hạn, ghi chú) | Chưa kiểm toán toàn bộ trường | `[CẦN KIỂM]` |
| Che trước khi ra ngoài | `paams/ai/pii.py` che `ben_thue`, `dia_chi_ben_thue`, CCCD, SĐT trước khi gọi; Gateway che CCCD (12 chữ số) và SĐT lần nữa | Che họ tên tự do trong văn bản; số tài khoản `[SL]` | `[CẦN KIỂM]` |
| Chuyển dữ liệu ra nước ngoài cần căn cứ và hồ sơ | Bước (9) chỉ gửi dữ liệu đã che; lời gọi LLM trong code đang phát triển nên chưa chắc đã phát sinh chuyển dữ liệu `[CẦN KIỂM]` | Khi nối LLM: lập hồ sơ đánh giá; cân nhắc tự host LLM | `[CẦN KIỂM]` |
| Truy vết | Gateway ghi log tác vụ đã che (không ghi dữ liệu gốc); bảng PAAMS Audit Log và PAAMS AI Footprint có trigger chặn sửa/xóa | Chưa có chuỗi băm trên nhật ký | `[CẦN KIỂM]` |
| An toàn kỹ thuật | Phân quyền Frappe; tài khoản DB riêng | **Chưa có** TLS, mã hóa lưu trữ, sao lưu | `[CẦN KIỂM]` |

**Mã hóa.** Hiện chưa cấu hình TLS (không có Load Balancer) và chưa mã hóa đĩa/volume; PostgreSQL cộng đồng không có mã hóa trong suốt cấp DB `[CẦN KIỂM]`. Mục tiêu: TLS ở Load Balancer, mã hóa đĩa/volume, khóa tách khỏi dữ liệu, sao lưu cũng mã hóa.

**Quyền.** (1) Role: PAAMS Land Officer, PAAMS Asset Officer, PAAMS Leader, PAAMS Admin; User Permission theo `Location` [DOC]. (2) Tìm vector: lọc theo cột `location` trong `paams_chunk`; nên kiểm lại bằng `frappe.has_permission` trước khi đưa vào prompt `[SL]`. (3) Nhật ký không sửa/xóa: trigger `trg_paams_audit_immutable` trên `tabPAAMS Audit Log` và trigger tương tự cho `tabPAAMS AI Footprint`, chỉ tạo khi `db_type` là postgres (`install.py`). Chuỗi băm là kế hoạch, chưa có. (4) Văn bản truy hồi (RAG) coi là dữ liệu không tin cậy, không cho kích hoạt công cụ `[SL]`, nhất quán QĐ-06.6 của thẻ 06.

## 7. Câu lệnh minh chứng (chỉ để kiểm chứng lập luận)

```bash
# Dựng stack: xem app/docker/README.md (compose.yaml + compose.postgres.yaml)
# Phương án dự phòng: compose.fallback.yaml (MariaDB 11.8 + vector-db)
```

Định nghĩa thực tế của `paams_chunk` (`app/paams/paams/paams_core/setup/install.py`, chỉ chạy khi `frappe.db.db_type == "postgres"`):

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS paams_chunk (
    id BIGSERIAL PRIMARY KEY,
    source_doctype VARCHAR(140) NOT NULL,
    source_name VARCHAR(140) NOT NULL,
    page INT DEFAULT 1,
    content TEXT NOT NULL,
    content_hash VARCHAR(64),
    model_version VARCHAR(140),
    location VARCHAR(140),
    embedding vector(1024),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_paams_chunk_embedding_hnsw
ON paams_chunk USING hnsw (embedding vector_cosine_ops);
```

Embedding mặc định là `local-hash-v1` (băm token, L2-chuẩn hóa, `paams/ai/rag.py`): tìm được các đoạn trùng từ khóa, **không** hiểu ngữ nghĩa. Số chiều 1024 trùng `EMBEDDING_DIM` của mã; mô hình embedding ngữ nghĩa thật: `[CẦN KIỂM]`. Kiểm bằng máy: `\dx` trong `psql` để thấy extension `vector`; `\d paams_chunk` để thấy bảng.

## 8. Phân tích lỗi (failure analysis)

| Thành phần hỏng | Hậu quả | Phát hiện bằng | Khắc phục / phòng ngừa |
|---|---|---|---|
| Không có Load Balancer / TLS / WAF | Không phải "hỏng" mà là **thiếu**: truy cập HTTP thẳng, không lọc tấn công | Rà soát cấu hình | Triển khai mục tiêu; trước đó không phơi ra Internet |
| NGINX / Backend (Gunicorn) | Mất giao diện và API; job nền có thể vẫn chạy | Health check `/api/method/ping`, log 5xx | Chính sách restart của Compose `[CẦN KIỂM cấu hình]`; tăng số worker |
| `paams-ui` (Vite dev server) | Mất giao diện React, Desk vẫn dùng được qua NGINX | Kiểm tra cổng 5174 | Dùng bản build production phục vụ qua NGINX (chưa làm) |
| `redis-queue` | Job chưa chạy có thể mất nếu mất dữ liệu; realtime ngừng. **AOF đã bật** nên khởi động lại thường giữ được hàng đợi | Giám sát Redis, độ dài hàng đợi | AOF; job rà soát **idempotent** (chống trùng) nên chạy lại an toàn; Scheduler chạy bù ngày sau |
| `redis-cache` | Chậm tạm thời, không mất dữ liệu nghiệp vụ | Giám sát | Khởi động lại; cache dựng lại |
| Scheduler ngừng | Rà soát hằng ngày không chạy, **không ai biết** | Job "heartbeat" `[SL]`; `bench doctor` [DOC] | Giám sát heartbeat; bật lại; chạy bù thủ công |
| RQ workers | Job tồn đọng | Độ dài queue, tuổi job lâu nhất | Tăng worker; `queue-long` tách riêng nên không chặn job ngắn |
| AI Gateway hoặc LLM lỗi, chậm, hoặc Gateway chưa chạy | Không có tóm tắt/nội dung từ Gateway | Log lỗi, `ai_timeout_s` (mặc định 15) | **Tự quay về mẫu** `_build_template_digest`; Gateway chưa nằm trong Compose nên dễ bị quên khởi chạy |
| Lộ dữ liệu qua LLM | Chỉ có thể xảy ra ở bước (9); trạng thái code: `[CẦN KIỂM]` | Quét log Gateway; kiểm thử dữ liệu giả có CCCD | Che hai lớp; kiểm thử bộ che trước khi nối LLM |
| PostgreSQL ngừng | Toàn hệ thống ngừng (một điểm lỗi) | Health check, log | **Hiện không có sao lưu để khôi phục**. Mục tiêu: WAL + `pg_dump`, replica khi cần sẵn sàng cao. Vector dựng lại được từ nguồn, dữ liệu nghiệp vụ thì không |
| Chỉ mục HNSW hỏng / lệch | Truy hồi sai hoặc thiếu | Đối soát số dòng và `content_hash` | `REINDEX`; dựng lại vector theo `model_version` |
| Volume `sites` hỏng/mất | Mất tệp đính kèm; bản ghi còn nhưng tệp không mở được | Job `verify_documents_integrity` hằng tuần đối soát SHA-256 và đánh dấu `Thieu_File` (`integrity.py`) | Phát hiện được nhưng **không khôi phục được** vì chưa sao lưu |
| Sao lưu | **Chưa tồn tại**: một sự cố đĩa là mất dữ liệu | Không có | Thêm dịch vụ sao lưu DB + volume, thử khôi phục định kỳ |

## 9. Truy vết về đề bài

| Yêu cầu | Phần tử trong ảnh |
|---|---|
| Rà soát tự động ★ (D1.4, D2.4, D3.1) | Scheduler → `redis-queue` → RQ workers (bước 5, 6, 7) |
| Digest AI nhắc việc (D3.2) | `queue-long` → AI Gateway → LLM (bước 8, 9); ghi PAAMS AI Digest (bước 7). Lời gọi LLM trong code: `[CẦN KIỂM]` |
| Hộp thư và việc cần xử lý (D3.3) | Socket.IO (chuông), `paams-ui` |
| Tài liệu số hóa, toàn vẹn (D3.4) | Volume `sites`; `verify_documents_integrity` hằng tuần; NGINX `X-Accel-Redirect` |
| Nhật ký không sửa/xóa (D3.6) | Trigger trong PostgreSQL; log của AI Gateway. Chưa có chuỗi băm |
| Tra cứu hỏi đáp RAG (D3.7) | `paams_chunk` + HNSW trong PostgreSQL; embedding chưa ngữ nghĩa |
| Dữ liệu cá nhân | Che ở `ai/pii.py` và AI Gateway; luồng ra LLM duy nhất là bước (9), chỉ dữ liệu đã che |
| Quét QR tài sản (D2.2) | QR chứa URL `paams_ui_url`, mở `paams-ui` bằng trình duyệt (luồng 1) |

## 10. Rủi ro, giả định, câu hỏi mở

1. **Tương thích PostgreSQL của ERPNext v15** (mục 4.3); dự phòng là `compose.fallback.yaml`.
2. **Không có sao lưu**: một sự cố đĩa hoặc xóa nhầm là mất dữ liệu; đây là lỗ hổng thật của hiện trạng.
3. **Tệp đính kèm nằm trên volume `sites` cục bộ**, không Object Storage, không sao lưu.
4. **`paams-ui` chạy bằng Vite dev server**, chưa phải bản build production.
5. **AI Gateway không nằm trong Compose**, phải khởi chạy riêng; vắng mặt thì digest rơi về mẫu.
6. **Bước (9) gọi LLM đang được nhóm phát triển**: `app/ai-gateway/main.py` hiện trả tóm tắt theo quy tắc `[CẦN KIỂM]`. Khi nối LLM cần xử lý hồ sơ chuyển dữ liệu.
7. **Embedding RAG không ngữ nghĩa** (`local-hash-v1`): kết quả RAG chỉ ở mức khớp từ.
8. **Tính năng chỉ có trên PostgreSQL**: `paams_chunk`, HNSW, trigger nhật ký chỉ tạo khi `db_type` là postgres; chạy bằng phương án MariaDB thì mất các tính năng này.
9. Chưa có TLS, WAF, mã hóa lưu trữ; nhật ký chưa có chuỗi băm.
10. Một máy chủ, một PostgreSQL: điểm lỗi duy nhất, chấp nhận ở quy mô một xã khi đã có sao lưu.

## 11. Câu hỏi phản biện thường gặp

**1. Vì sao không giữ MariaDB cho ERPNext cho an toàn, rồi dùng MariaDB 11.8 Vector?**
<details><summary>Gợi ý đáp án</summary>

Đó chính là phương án B và là phương án dự phòng hợp lệ. Nó giữ đường chính của ERPNext và vẫn có vector cùng DB. Điểm yếu: MariaDB Vector mới, cần benchmark và xác minh Frappe v15 chạy ổn trên MariaDB 11.8 `[CẦN KIỂM]`. Đặc tả chọn P trước vì pgvector trưởng thành hơn và hệ sinh thái lọc/SQL phong phú hơn `[SL]`, nhưng chấp nhận lùi về B hoặc C nếu Sprint 0 thất bại.
</details>

**2. Gộp một DB thì mất DB là mất tất cả. Có phải kém hơn tách riêng?**
<details><summary>Gợi ý đáp án</summary>

Vector là dữ liệu dẫn xuất, dựng lại được từ tài liệu nguồn; dữ liệu nghiệp vụ mới là thứ không thể mất, và nó cần sao lưu dù có tách hay không. Tách riêng thêm một điểm lỗi và một bản sao lưu cần đồng bộ thời điểm. Gộp: một chiến lược sao lưu, khôi phục nhất quán. Với một xã, đơn giản thắng.
</details>

**3. Vì sao AI Gateway phải tách riêng thay vì che dữ liệu trong worker?**
<details><summary>Gợi ý đáp án</summary>

Cần một điểm kiểm soát duy nhất cho mọi luồng ra ngoài (job nhắc, RAG, sau này thêm tính năng khác). Tách riêng thì che, log không phụ thuộc từng đoạn mã gọi LLM, và dễ kiểm toán. Đánh đổi: thêm một thành phần và một độ trễ nhỏ; hiện Gateway còn ngoài Compose, nên `paams/ai/pii.py` che thêm một lớp trước khi gọi.
</details>

**4. AI lỗi thì hệ thống nhắc việc còn hoạt động không?**
<details><summary>Gợi ý đáp án</summary>

Còn. Quy tắc cố định (ngưỡng ngày) quyết định nhắc gì; digest chỉ gom và xếp ưu tiên. Gateway lỗi, timeout (`ai_timeout_s`, mặc định 15 giây) hoặc `ai_gateway_url` trống thì dùng mẫu cố định `_build_template_digest` trong mã (không phải Email Template), mục 5. Nếu bước (9) chưa nối LLM thì chất lượng hai nhánh gần nhau `[CẦN KIỂM]`. Đây là lý do AI không được đặt vào đường ra quyết định nghiệp vụ.
</details>

**5. Pre-filter theo địa bàn trên pgvector có thể trả thiếu kết quả. Xử lý thế nào?**
<details><summary>Gợi ý đáp án</summary>

Chỉ mục xấp xỉ áp bộ lọc sau khi quét nên bộ lọc chọn lọc cao có thể thiếu kết quả `[TECH]`. Cách giảm: bật quét lặp (`iterative_scan`), partial index/phân vùng theo địa bàn, tăng `ef_search`. Ở quy mô một xã (vài chục nghìn đoạn) có thể quét tuần tự có lọc mà vẫn nhanh `[SL]`. Sau cùng vẫn kiểm lại bằng `has_permission`.
</details>

**6. Vì sao mỗi xã một site và một DB thay vì một DB chung?**
<details><summary>Gợi ý đáp án</summary>

Cô lập dữ liệu giữa các đơn vị (giảm rủi ro lộ chéo xã), khôi phục và xóa riêng từng xã, khớp mô hình multi-tenant của Frappe (mỗi site một DB). Đánh đổi: nhiều DB hơn để vận hành; khó báo cáo tổng hợp liên xã (cần kênh riêng).
</details>


**7. Hệ thống đang chạy còn thiếu gì so với thiết kế mục tiêu?**
<details><summary>Gợi ý đáp án</summary>

Ảnh chỉ vẽ hiện trạng; phần thiếu nằm ở mục 1.1. Load Balancer, Object Storage, sao lưu, VPC là yêu cầu hợp lý cho vận hành thật, nhưng chưa có trong `app/docker/`. Điều đáng lo nhất là thiếu sao lưu: mất đĩa là mất dữ liệu và tệp. Thứ tự ưu tiên hợp lý: sao lưu, rồi TLS/Load Balancer, rồi Object Storage `[SL]`.
</details>


## Nguồn

- `app/docker/compose.yaml`, `compose.postgres.yaml`, `compose.fallback.yaml`, `README.md` (dịch vụ, cổng, phiên bản).
- `app/paams/paams/hooks.py` (`scheduler_events`), `paams/ai/digest.py`, `paams/ai/pii.py`, `paams/ai/rag.py`, `paams/paams_core/setup/install.py`, `paams/paams_core/integrity.py`, `paams/tai_san/qr.py`, `app/ai-gateway/main.py`.
- `docs/paams/_dac-ta-chung.md` mục 3, 4 (thiết kế mục tiêu); `require/image.png` (sơ đồ gốc).
- `knowledge/the-vi-sao/06-frappe-ai-vector-rag.md` (QĐ-06.2, QĐ-06.3, QĐ-06.5, QĐ-06.6).
- [TECH] github.com/pgvector/pgvector (HNSW, toán tử `<=>`, giới hạn 2.000 chiều, lọc sau chỉ mục, `iterative_scan`).
- [TECH] mariadb.com/kb/en/vector-overview (MariaDB Vector, GA từ 11.8).
- [NG] discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 [CẦN KIỂM trên docs chính thức].
- [NG] pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html (Luật BVDLCN 2025, NĐ 356/2025/NĐ-CP); điều khoản [CẦN KIỂM].
- [DOC] docs.frappe.io (scheduler, background jobs, quyền) theo thẻ 06 và đặc tả chung.
