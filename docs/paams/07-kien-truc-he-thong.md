# Hình 7. Kiến trúc hệ thống PAAMS: một PostgreSQL 16 + pgvector

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [NG] nguồn ngoài · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15. Thời điểm viết: 12/2026.

![Kiến trúc hệ thống PAAMS: người dùng, Viettel IDC, VPC xã A, VM app-01, PostgreSQL + pgvector, Object Storage, LLM bên ngoài](img/07-kien-truc.png)

## 1. Ảnh này trả lời câu hỏi gì

1. PAAMS chạy ở đâu, gồm những thành phần nào, và một yêu cầu của cán bộ xã đi qua những thành phần nào để ra kết quả?
2. Dữ liệu nằm ở đâu (bảng nghiệp vụ, vector, tệp, bản sao lưu), và **chỗ nào dữ liệu rời hạ tầng** (chỉ một chỗ: AI Gateway → LLM bên ngoài, đã che).
3. So với sơ đồ cũ `require/image.png`: bỏ MariaDB và Qdrant, thay bằng **một PostgreSQL 16 + pgvector**; bổ sung Socket.IO, Scheduler, RQ Workers, ô Backup.

Ảnh là bản làm lại của `require/image.png`. Danh sách thành phần và luồng (1)–(9) lấy đúng từ `_dac-ta-chung.md` mục 4.

## 2. Cách đọc ảnh

| Ký hiệu | Nghĩa |
|---|---|
| Khung ngoài đậm (Viettel IDC) | Nhà cung cấp hạ tầng. Trong đó có vùng biên (xanh lá, Load Balancer), VPC xã A (tím), VM app-01 (xanh ngọc) và Object Storage (xanh lá đậm) |
| Khung nét đứt xám | Ranh giới ngoài tin cậy (Người dùng, Bên ngoài) hoặc nhóm logic (Worker pool) |
| Biểu tượng vuông màu | Theo nhóm dịch vụ AWS: cam = tính toán, tím = mạng, magenta = cơ sở dữ liệu, hồng = tích hợp, đỏ = bảo mật, xanh ngọc = AI, xanh lá = lưu trữ |
| Mũi tên nét liền | Luồng đồng bộ trong ranh giới tin cậy |
| Mũi tên nét đứt đen | Bất đồng bộ qua hàng đợi Redis |
| Mũi tên nét đứt **đỏ** | Dữ liệu **đã che** đi ra LLM bên ngoài (bước 8) |
| Vòng tròn số | Thứ tự bước (1)–(9) |

Thứ tự đọc: trái sang phải theo hàng trên của VM (NGINX → Backend → Redis → Worker pool → AI Gateway → LLM); sau đó nhìn xuống tầng dữ liệu (PostgreSQL), rồi tới Object Storage.

## 3. Giải thích chi tiết

### 3.1. Luồng (1)–(9)

| Bước | Từ → đến | Nội dung |
|---|---|---|
| (1) | Trình duyệt, App mobile → Load Balancer | HTTPS, cổng 443 |
| (2) | Load Balancer → NGINX :8080 | WAF lọc tấn công, TLS kết thúc ở LB, chuyển tiếp vào VM |
| (3) | NGINX → React Frontend | Trả giao diện tĩnh (bản build) |
| (4) | NGINX → Backend | `/api` (REST của Frappe) |
| (5) | Backend và Scheduler → Redis (nét đứt) | Đẩy job vào hàng đợi RQ; Scheduler kích hoạt job hằng ngày D1.4, D2.4, D3.1 |
| (6) | Redis → Worker pool (nét đứt) | RQ Workers (short/default) và AI Worker (queue `long`) nhận job |
| (7) | AI Worker → AI Gateway | Gọi mô hình qua cổng kiểm soát |
| (8) | AI Gateway → LLM bên ngoài (đỏ, nét đứt) | Chỉ dữ liệu đã che |
| (9) | AI Worker → PostgreSQL | Ghi bản nhắc, kết quả và vector (`paams_chunk`) |

Các mũi tên không đánh số: NGINX → Socket.IO (`/socket.io`), Backend → Socket.IO (sự kiện realtime), RQ Workers → AI Worker (giao việc AI), Backend/RQ Workers → PostgreSQL (đọc/ghi), PostgreSQL → Backup, Backend/AI Worker/Backup → Object Storage.

**Đơn giản hóa có chủ ý [SL]:** trong thực tế các job đều đi qua Redis (cả job AI vào queue `long`); ảnh vẽ RQ Workers → AI Worker để thể hiện "job quét sinh ra việc AI". Sự kiện realtime của Frappe đi qua Redis pub/sub tới Socket.IO [CẦN KIỂM chi tiết v15]; ảnh vẽ gộp Backend → Socket.IO cho gọn.

### 3.2. Bảng thành phần: vai trò, vì sao cần, bỏ đi thì hỏng gì

| Thành phần | Vai trò | Vì sao cần | Bỏ đi thì hỏng gì |
|---|---|---|---|
| Trình duyệt web, App mobile | Giao diện người dùng; app mobile quét QR tài sản (D2.2) | Cán bộ làm việc ở trụ sở và ngoài hiện trường | Mất đường truy cập; không quét QR được thì kiểm kê (D3.1) phải nhập tay |
| Load Balancer (WAF, TLS, 443) | Điểm vào duy nhất từ Internet, kết thúc TLS, lọc tấn công | Không phơi VM ra Internet; một nơi quản lý chứng chỉ | VM bị phơi trực tiếp; mất lớp lọc; không có điểm gắn nhiều VM sau này |
| NGINX :8080 | Reverse proxy, phục vụ tệp tĩnh, `X-Accel-Redirect` cho file private | Gunicorn không nên phục vụ tệp tĩnh/tệp lớn; kiểm quyền rồi giao việc tải cho NGINX | Backend chịu tải tệp tĩnh; tệp private hoặc phải qua Python (chậm) hoặc lộ công khai |
| React Frontend (bản build tĩnh) | Giao diện nghiệp vụ PAAMS, chạy cùng Desk của Frappe | Màn hình "Việc của tôi", bảng lãnh đạo | Chỉ còn Desk mặc định; mất trải nghiệm đã thiết kế cho cán bộ xã |
| Frappe/ERPNext Backend (Gunicorn :8000) + app `paams` | Nghiệp vụ, phân quyền, REST `/api`, DocType | Chứa toàn bộ quy tắc D1–D3 | Hệ thống không còn nghiệp vụ |
| Socket.IO :9000 | Đẩy realtime (chuông thông báo, D3.3) | Cán bộ thấy việc mới không cần tải lại trang | Thông báo chỉ thấy khi tải lại; hệ thống vẫn chạy |
| Scheduler | Kích hoạt job hằng ngày: rà soát hạn hợp đồng, bảo trì, rà soát định kỳ | Chức năng cốt lõi ★ chạy **tự động** | Không có rà soát tự động: mất giá trị chính của đề tài |
| Redis (cache + queue) | Cache và hàng đợi RQ | Tách việc nặng ra khỏi request; Frappe dùng Redis cho cache và RQ [DOC] | Job không được xếp hàng; Frappe không chạy đúng (cache và queue là thành phần bắt buộc của bench) |
| RQ Workers (short/default/long) | Thực thi job nền | Job quét có thể kéo dài, không chặn request | Job tồn đọng, rà soát không chạy |
| AI Worker (queue `long`) | Gom việc theo cán bộ, xếp ưu tiên, soạn nhắc; embed tài liệu (D3.7) | Lời gọi LLM chậm, có thể lỗi: phải ở nền với timeout | Nhắc việc vẫn gửi được bằng mẫu cố định, nhưng mất tóm tắt ưu tiên và RAG |
| AI Gateway | Che họ tên, CCCD, SĐT, địa chỉ trước khi ra ngoài; ghi log; giới hạn tốc độ | Điểm kiểm soát duy nhất của luồng ra ngoài; đáp ứng yêu cầu bảo vệ dữ liệu cá nhân | Dữ liệu cá nhân có thể rời hạ tầng không kiểm soát, không có log để chứng minh |
| **PostgreSQL 16 + pgvector** (mã hóa lưu trữ) | Bảng nghiệp vụ `tab*` và bảng `paams_chunk` (vector, HNSW) | Một nguồn sự thật, một giao dịch, một bản sao lưu | Mất toàn bộ dữ liệu nghiệp vụ và chỉ mục vector |
| Backup (WAL archive + `pg_dump`) | Sao lưu DB ra Object Storage | Khôi phục khi hỏng đĩa/xóa nhầm | Một sự cố đĩa là mất dữ liệu; không có RPO/RTO |
| Object Storage bucket `paams-xa-a` (4 prefix) | Tệp scan hợp đồng, ảnh hiện trường, biên bản, báo cáo xuất | Tệp lớn không để trong DB; dung lượng mở rộng được | Mất đính kèm, bằng chứng nghiệp vụ (D3.4) |
| LLM bên ngoài | Soạn nội dung nhắc, trả lời RAG | Chất lượng ngôn ngữ cao mà không cần GPU tại xã | Vẫn chạy được: AI lỗi thì dùng mẫu cố định (mục 5); mất phần soạn thông minh |

## 4. Quyết định thiết kế và lý do

### 4.1. Thẻ quyết định: Vì sao một PostgreSQL thay MariaDB + Qdrant

| Mục | Nội dung |
|---|---|
| **Vấn đề** | Hệ thống có hai loại dữ liệu cần truy vấn: bảng nghiệp vụ có quan hệ và giao dịch (hợp đồng, tài sản, task rà soát) và vector của các đoạn tài liệu cho RAG (D3.7). Sơ đồ cũ dùng MariaDB cho loại thứ nhất và Qdrant cho loại thứ hai: hai kho, hai cách sao lưu, hai mô hình quyền, một job đồng bộ giữa chúng |
| **Lựa chọn** | **Một PostgreSQL 16 + extension pgvector**: bảng `tab*` và bảng `paams_chunk(embedding vector)` trong cùng database của site, chỉ mục HNSW cho vector `[TECH]` github.com/pgvector/pgvector |
| **Phương án thay thế** | (A) MariaDB + Qdrant như cũ. (B) MariaDB 11.8 có kiểu `VECTOR` (một DB, không đổi engine). (C) MariaDB cho ERP + PostgreSQL chỉ cho AI (thay Qdrant) |
| **Đánh đổi** | Được: một kho, một giao dịch, một bản sao lưu, một cơ chế quyền; xóa hồ sơ thì xóa vector trong cùng giao dịch. Mất: **ERPNext v15 chưa hỗ trợ chính thức PostgreSQL** (rủi ro tương thích, xem 4.3); mất đường kiểm thử chính của Frappe (MariaDB); cộng đồng và tài liệu Frappe chủ yếu theo MariaDB |
| **Bối cảnh 2026** | MariaDB đã có Vector (GA từ 11.8 LTS) nên lý do "đổi sang Postgres để có vector" yếu đi `[TECH]` mariadb.com/kb/en/vector-overview. pgvector 0.8.x trưởng thành, có HNSW/IVFFlat `[TECH]`. Frappe đang làm hỗ trợ Postgres trên nhánh phát triển, chưa cam kết thời hạn `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 |
| **Khi nào nên đổi** | Sprint 0 thấy lỗi SQL ở Asset, Asset Maintenance, Asset Movement mà không vá được trong 3 ngày → chuyển sang (C). Quy mô vượt khả năng một node hoặc truy vấn vector làm chậm giao dịch → tách vector ra node riêng |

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

**Khuyến nghị.** Chọn **P (một PostgreSQL + pgvector)** làm kiến trúc mục tiêu, **với điều kiện** Sprint 0 chứng minh module Assets (Asset, Asset Maintenance, Asset Movement) và các DocType `paams` chạy đúng trên PostgreSQL. Nếu điều kiện không đạt trong 3 ngày vá: chọn **C**. Nếu cả P lẫn C đều bị tổ chức từ chối vì không có đội vận hành PostgreSQL: chọn **B**, nhưng chỉ sau khi xác minh Frappe v15 chạy ổn trên MariaDB 11.8 `[CẦN KIỂM]`. Phương án A bị loại vì với 1 xã (vài chục nghìn đoạn) chi phí vận hành thêm Qdrant lớn hơn lợi ích `[SL]`.

Lưu ý nhất quán với `knowledge/the-vi-sao/06-frappe-ai-vector-rag.md`: QĐ-06.3 khuyến nghị **không** đổi cả Frappe sang PostgreSQL chỉ để có pgvector. Quyết định ở đây khác vì hai lý do cụ thể của PAAMS: (a) quy mô nhỏ và yêu cầu "xóa/sửa hồ sơ thì vector đi theo trong một giao dịch", (b) đặc tả chung đã chốt PostgreSQL, và rủi ro được bảo hiểm bằng phương án C. Nếu Sprint 0 thất bại thì quay về đúng khuyến nghị của QĐ-06.3.

### 4.2. Các quyết định khác trong ảnh

| Quyết định | Lý do | Phương án khác và đánh đổi |
|---|---|---|
| Mỗi xã một site, một database PostgreSQL riêng; VPC xã A | Cô lập dữ liệu giữa các đơn vị; trong site tách địa bàn bằng `Location` + User Permission [SL] | Một site chung nhiều xã (shared schema): rẻ hơn nhưng lộ dữ liệu chéo xã nếu sai quyền; khó xóa dữ liệu một xã |
| Một VM + Docker Compose | Quy mô một xã: đơn giản, rẻ | Kubernetes: chịu lỗi tốt, nhưng vận hành nặng với đội nhỏ; Frappe Cloud: hết lo vận hành nhưng dữ liệu ra ngoài IDC |
| Load Balancer ở vùng biên | VM không phơi Internet | Bỏ LB, mở thẳng NGINX: ít thành phần nhưng mất WAF |
| AI Gateway tách riêng | Một cổng duy nhất để che dữ liệu, ghi log, giới hạn tốc độ | Gọi LLM trực tiếp từ AI Worker: ít thành phần, nhưng không có chỗ kiểm soát tập trung |
| Tệp ở Object Storage, không ở DB | Tệp scan lớn; dung lượng mở rộng riêng | Lưu ở đĩa VM: đơn giản nhưng gắn với VM, sao lưu khó |
| Frappe ghi file private + `X-Accel-Redirect` | Kiểm quyền ở Backend, tải tệp do NGINX [DOC] | Presigned URL từ Object Storage: giảm tải VM nhưng phải quản lý hạn URL; app S3 cộng đồng `[CẦN KIỂM]` |

### 4.3. Rủi ro bắt buộc nêu

Theo diễn đàn Frappe, ERPNext v15 **chưa hỗ trợ chính thức PostgreSQL**; Frappe framework hỗ trợ ở mức thử nghiệm `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 (`[CẦN KIỂM]` trên docs chính thức). Hệ quả: **Sprint 0** phải chạy thử module Assets trên PostgreSQL. **Dự phòng:** ERPNext giữ MariaDB, PostgreSQL + pgvector chỉ cho vector (thay Qdrant). **Điều kiện chọn dự phòng:** lỗi SQL ở Asset/Asset Maintenance/Asset Movement không vá được trong 3 ngày.

## 5. Luồng job rà soát hằng ngày → AI Agent → nhắc việc

```mermaid
sequenceDiagram
    participant S as "Scheduler"
    participant R as "Redis"
    participant W as "RQ Worker"
    participant DB as "PostgreSQL"
    participant A as "AI Worker"
    participant G as "AI Gateway"
    participant L as "LLM ngoai"
    participant N as "Notification Log"
    S->>R: "Dua job scan_lease_expiry, scan_maintenance_due"
    R->>W: "Giao job"
    W->>DB: "Doc hop dong, lich bao tri den han"
    W->>DB: "Tao PAAMS Review Task, chong trung theo khoa"
    W->>R: "Dua job AI digest vao queue long"
    R->>A: "Giao job AI"
    A->>DB: "Gom task theo can bo, xep uu tien bang quy tac"
    A->>G: "Noi dung da rut gon"
    G->>G: "Che ho ten, CCCD, SDT, dia chi va ghi log"
    G->>L: "Yeu cau soan noi dung nhac (da che)"
    alt "AI tra loi trong han"
        L-->>G: "Noi dung nhac"
        G-->>A: "Noi dung, gan lai gia tri da che"
        A->>DB: "Luu PAAMS AI Digest"
        A->>N: "Gui nhac"
    else "AI loi hoac qua han timeout"
        G-->>A: "Loi hoac timeout"
        A->>DB: "Ghi log loi"
        A->>N: "Gui nhac tu Email Template co dinh"
    end
```
*Hình 7.1. Job rà soát hằng ngày, AI soạn nhắc, nhánh AI lỗi quay về mẫu cố định.*
*Nguồn: thiết kế theo `_dac-ta-chung.md` mục 3 (D1.4, D2.4, D3.2) `[SL]`.*

Nguyên tắc: **quy tắc cố định quyết định nhắc gì** (ngưỡng 90/60/30 ngày, 15 ngày); AI chỉ gom, xếp ưu tiên và soạn lời. Vì vậy nhánh AI lỗi **không làm mất nhắc việc**, chỉ mất phần soạn thông minh.

## 6. Bảo mật và dữ liệu cá nhân

**Khung pháp lý.** Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP (hiệu lực 01/01/2026) thay thế Nghị định 13/2023/NĐ-CP theo các nguồn tư vấn `[NG]` pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html. Số điều, thời hạn, mẫu hồ sơ cụ thể: `[CẦN KIỂM]` trên văn bản gốc. Ở đây chỉ nêu nguyên tắc thiết kế:

| Nguyên tắc (suy luận từ yêu cầu bảo vệ dữ liệu cá nhân) `[SL]` | Cách thể hiện trong kiến trúc | Điều khoản |
|---|---|---|
| Tối thiểu hóa dữ liệu | AI chỉ nhận nội dung cần để soạn nhắc (loại hợp đồng, hạn, mức), không nhận hồ sơ đầy đủ | `[CẦN KIỂM]` |
| Che/ẩn danh trước khi chuyển ra ngoài | AI Gateway che họ tên, CCCD, SĐT, địa chỉ; sau khi nhận kết quả thì gắn lại giá trị thật trong hạ tầng | `[CẦN KIỂM]` |
| Chuyển dữ liệu ra nước ngoài cần căn cứ và hồ sơ | Chỉ dữ liệu đã che ra LLM; nếu LLM đặt ở nước ngoài, lập hồ sơ đánh giá tác động chuyển dữ liệu; phương án tự host LLM nếu không đạt | `[CẦN KIỂM]` |
| Truy vết | Gateway ghi log mọi yêu cầu (thời điểm, mô hình, loại dữ liệu đã che, kích thước), **không** ghi dữ liệu gốc | `[CẦN KIỂM]` |
| An toàn kỹ thuật | Mã hóa lưu trữ, mã hóa đường truyền, phân quyền, sao lưu | `[CẦN KIỂM]` |

**AI Gateway che gì:** họ tên, số CCCD, số điện thoại, địa chỉ, số tài khoản `[SL]`. Thay bằng mã tạm (ví dụ `<NGUOI_1>`), bảng ánh xạ chỉ giữ trong bộ nhớ của yêu cầu, không ghi ra ngoài. Giới hạn tốc độ và hạn mức token theo ngày. Văn bản truy hồi (RAG) coi là dữ liệu không tin cậy, không cho kích hoạt công cụ (chống prompt injection) `[SL]`, nhất quán QĐ-06.6 của thẻ 06.

**Mã hóa.** Trên đường truyền: TLS ở Load Balancer; nên mã hóa tiếp đoạn LB → VM `[SL]`. Lưu trữ: mã hóa ở mức đĩa/volume (PostgreSQL cộng đồng không có mã hóa trong suốt cấp DB `[CẦN KIỂM]`) và mã hóa phía Object Storage; **khóa giữ tách khỏi dữ liệu** (KMS hoặc kho khóa của IDC), xoay khóa định kỳ. Sao lưu cũng phải mã hóa.

**Quyền.** (1) Role: PAAMS Land Officer, PAAMS Asset Officer, PAAMS Leader, PAAMS Admin; User Permission theo `Location` (địa bàn) [DOC]. (2) Tìm vector: lọc trước theo địa bàn/vai trò (cột trong `paams_chunk`), rồi **kiểm lại sau** bằng `frappe.has_permission` trước khi đưa vào prompt. (3) Nhật ký không sửa/xóa: trigger PostgreSQL chặn `UPDATE`/`DELETE` trên bảng log kèm chuỗi băm (D3.6, đặc tả chung). (4) Tài khoản DB của ứng dụng không phải superuser; chỉ tài khoản quản trị tạo extension.

## 7. Câu lệnh minh chứng (chỉ để kiểm chứng lập luận)

```bash
# Tạo site dùng PostgreSQL (cờ chính xác trên v15: [CẦN KIỂM] bằng bench new-site --help)
bench new-site xa-a.paams.local --db-type postgres --admin-password '***' --db-root-username postgres --db-root-password '***'
```

```sql
-- Trong database của site (cần quyền tạo extension; gói pgvector phải được cài trên máy chủ PostgreSQL)
CREATE EXTENSION vector;

-- Bảng đoạn văn bản cho RAG (số chiều phụ thuộc mô hình embedding: 1024 chỉ là ví dụ [CẦN KIỂM mô hình])
CREATE TABLE paams_chunk (
  id            bigserial PRIMARY KEY,
  source_doctype text NOT NULL,
  source_name    text NOT NULL,
  page           int,
  content        text NOT NULL,
  content_hash   text NOT NULL,
  model_version  text NOT NULL,
  location       text,                -- địa bàn, dùng để lọc quyền
  embedding      vector(1024) NOT NULL
);

-- Chỉ mục HNSW, khoảng cách cosine (cú pháp theo README pgvector [TECH])
CREATE INDEX paams_chunk_hnsw ON paams_chunk
  USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64);

-- Truy vấn k gần nhất có lọc địa bàn
SELECT id, source_doctype, source_name, page
FROM paams_chunk WHERE location = 'Thon-1'
ORDER BY embedding <=> '[...]'::vector LIMIT 5;
```

Kiểm bằng máy: `bench --site <site> console` kiểm kết nối; `\dx` trong `psql` để thấy extension `vector`. Việc Frappe tự tạo toàn bộ bảng `tab*` trên PostgreSQL không lỗi chính là bài kiểm của Sprint 0.

## 8. Phân tích lỗi (failure analysis)

| Thành phần hỏng | Hậu quả | Phát hiện bằng | Khắc phục / phòng ngừa |
|---|---|---|---|
| Load Balancer | Không ai truy cập từ ngoài; dữ liệu không mất | Giám sát HTTP từ bên ngoài, cảnh báo | Chạy hai LB (nếu IDC hỗ trợ) hoặc khôi phục cấu hình từ mã |
| NGINX / Backend (Gunicorn) | Mất giao diện và API; job nền có thể vẫn chạy | Health check `/api/method/ping`, log lỗi 5xx | `restart: always` trong Compose; tăng số worker; cảnh báo khi 5xx |
| Redis | Hàng đợi và cache mất; job chưa chạy bị mất; Socket.IO ngừng | Giám sát Redis, độ dài hàng đợi | Job rà soát **idempotent** (khóa chống trùng) nên chạy lại an toàn; Scheduler chạy bù ngày hôm sau; bật persistence cho Redis queue `[CẦN KIỂM cấu hình bench]` |
| Scheduler ngừng | Rà soát hằng ngày không chạy, **không ai biết** | Job "heartbeat": cảnh báo nếu hôm nay chưa có PAAMS Review Task nào được quét; `bench doctor` [DOC] | Giám sát heartbeat; Scheduler bị tắt theo site thì bật lại; chạy bù thủ công |
| RQ/AI Worker | Job tồn đọng, nhắc chậm | Độ dài queue, tuổi job lâu nhất | Tăng worker; AI Worker tách queue `long` nên không chặn job quét |
| AI Gateway / LLM lỗi hoặc chậm | Không soạn được nhắc | Tỷ lệ lỗi, timeout tại Gateway | **Gửi mẫu cố định** (Email Template); thử lại có backoff; không để lời gọi LLM nằm trong request ghi chứng từ |
| Lộ dữ liệu qua LLM | Vi phạm bảo vệ dữ liệu cá nhân | Quét mẫu log gateway; kiểm thử bằng dữ liệu giả có CCCD | Che bắt buộc; kiểm thử che; chặn gửi nếu bộ che lỗi (fail closed) |
| PostgreSQL ngừng | Toàn hệ thống ngừng (một điểm lỗi duy nhất) | Health check, log | Khôi phục từ WAL + `pg_dump`; cân nhắc replica/streaming khi có yêu cầu sẵn sàng cao. **Đánh đổi của việc gộp một DB:** mất DB là mất cả dữ liệu lẫn vector, nhưng vector dựng lại được từ nguồn |
| Chỉ mục HNSW hỏng / lệch dữ liệu | Truy hồi sai hoặc thiếu | Đối soát số dòng và `content_hash` với nguồn | `REINDEX`; dựng lại vector từ văn bản nguồn theo `model_version` |
| Backup lỗi | Không khôi phục được khi cần | Giám sát job, **thử khôi phục định kỳ** | Cảnh báo khi backup quá cũ; kiểm tra khôi phục hằng quý |
| Object Storage | Mất tệp đính kèm; bản ghi còn nhưng tệp không mở được | Job kiểm toàn vẹn so SHA-256 (D3.4) | Bật phiên bản đối tượng/sao chép chéo vùng nếu IDC hỗ trợ `[CẦN KIỂM]` |

## 9. Truy vết về đề bài

| Yêu cầu | Phần tử trong ảnh |
|---|---|
| Rà soát tự động ★ (D1.4, D2.4, D3.1) | Scheduler → Redis → RQ Workers (bước 5, 6) |
| AI Agent nhắc việc (D3.2) | AI Worker → AI Gateway → LLM (bước 7, 8); ghi kết quả (bước 9) |
| Hộp thư và việc cần xử lý (D3.3) | Socket.IO (chuông), React Frontend |
| Tài liệu số hóa (D3.4) | Object Storage 4 prefix; NGINX `X-Accel-Redirect` |
| Quản trị, nhật ký không sửa/xóa (D3.6) | PostgreSQL (trigger, mã hóa), AI Gateway log |
| Tra cứu hỏi đáp RAG (D3.7) | `paams_chunk` + HNSW trong PostgreSQL |
| Dữ liệu cá nhân | AI Gateway che; luồng đỏ chỉ một đường ra ngoài |
| Quét QR tài sản (D2.2) | App mobile |

## 10. Rủi ro, giả định, câu hỏi mở

1. **Tương thích PostgreSQL của ERPNext v15** (mục 4.3). Cần kết quả Sprint 0 trước khi cam kết.
2. Giả định mỗi site một DB: chi phí vận hành tăng theo số xã; cần tự động hóa tạo site.
3. Điểm lỗi duy nhất ở PostgreSQL: chấp nhận ở quy mô một xã, cần kế hoạch sao lưu và thử khôi phục.
4. LLM đặt trong hay ngoài nước ảnh hưởng hồ sơ chuyển dữ liệu: `[CẦN KIỂM]` với văn bản hiện hành.
5. Ô "Backup" thể hiện bản sao lưu nằm cùng bucket nhưng thư mục riêng; đặc tả chung chỉ chốt 4 prefix, nên thư mục sao lưu là `[SL]`, có thể tách bucket thứ hai.
6. Việc vẽ RQ Workers → AI Worker và Backend → Socket.IO là đơn giản hóa (mục 3.1).

## 11. Câu hỏi phản biện thường gặp

**1. Vì sao không giữ MariaDB cho ERPNext cho an toàn, rồi dùng MariaDB 11.8 Vector?**
<details><summary>Gợi ý đáp án</summary>

Đó chính là phương án B và là phương án dự phòng hợp lệ. Nó giữ đường chính của ERPNext và vẫn có vector cùng DB. Điểm yếu: MariaDB Vector mới, cần benchmark và xác minh Frappe v15 chạy ổn trên MariaDB 11.8 `[CẦN KIỂM]`. Đặc tả chọn P trước vì pgvector trưởng thành hơn và hệ sinh thái lọc/SQL phong phú hơn `[SL]`, nhưng chấp nhận lùi về B hoặc C nếu Sprint 0 thất bại.
</details>

**2. Gộp một DB thì mất DB là mất tất cả. Có phải kém hơn tách riêng?**
<details><summary>Gợi ý đáp án</summary>

Vector là dữ liệu dẫn xuất, dựng lại được từ tài liệu nguồn; dữ liệu nghiệp vụ mới là thứ không thể mất, và nó cần sao lưu dù có tách hay không. Tách riêng thêm một điểm lỗi và một bản sao lưu cần đồng bộ thời điểm. Gộp: một chiến lược sao lưu, khôi phục nhất quán. Với một xã, đơn giản thắng.
</details>

**3. Vì sao AI Gateway phải tách riêng thay vì che dữ liệu trong AI Worker?**
<details><summary>Gợi ý đáp án</summary>

Cần một điểm kiểm soát duy nhất cho mọi luồng ra ngoài (job nhắc, RAG, sau này thêm tính năng khác). Tách riêng thì che, log, giới hạn tốc độ không phụ thuộc từng đoạn mã gọi LLM, và dễ kiểm toán. Đánh đổi: thêm một thành phần và một độ trễ nhỏ.
</details>

**4. AI lỗi thì hệ thống nhắc việc còn hoạt động không?**
<details><summary>Gợi ý đáp án</summary>

Còn. Quy tắc cố định (ngưỡng ngày) quyết định nhắc gì; AI chỉ soạn và xếp ưu tiên. Timeout hoặc lỗi thì gửi nhắc bằng Email Template cố định (mục 5). Đây là lý do AI không được đặt vào đường ra quyết định nghiệp vụ.
</details>

**5. Pre-filter theo địa bàn trên pgvector có thể trả thiếu kết quả. Xử lý thế nào?**
<details><summary>Gợi ý đáp án</summary>

Chỉ mục xấp xỉ áp bộ lọc sau khi quét nên bộ lọc chọn lọc cao có thể thiếu kết quả `[TECH]`. Cách giảm: bật quét lặp (`iterative_scan`), partial index/phân vùng theo địa bàn, tăng `ef_search`. Ở quy mô một xã (vài chục nghìn đoạn) có thể quét tuần tự có lọc mà vẫn nhanh `[SL]`. Sau cùng vẫn kiểm lại bằng `has_permission`.
</details>

**6. Vì sao mỗi xã một site và một DB thay vì một DB chung?**
<details><summary>Gợi ý đáp án</summary>

Cô lập dữ liệu giữa các đơn vị (giảm rủi ro lộ chéo xã), khôi phục và xóa riêng từng xã, khớp mô hình multi-tenant của Frappe (mỗi site một DB). Đánh đổi: nhiều DB hơn để vận hành; khó báo cáo tổng hợp liên xã (cần kênh riêng).
</details>

## Nguồn

- `docs/paams/_dac-ta-chung.md` mục 3, 4 (thành phần, luồng, rủi ro, dự phòng); `require/image.png` (sơ đồ gốc).
- `knowledge/the-vi-sao/06-frappe-ai-vector-rag.md` (QĐ-06.2, QĐ-06.3, QĐ-06.5, QĐ-06.6).
- [TECH] github.com/pgvector/pgvector (HNSW, toán tử `<=>`, giới hạn 2.000 chiều, lọc sau chỉ mục, `iterative_scan`).
- [TECH] mariadb.com/kb/en/vector-overview (MariaDB Vector, GA từ 11.8).
- [NG] discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 (ERPNext v15 chưa hỗ trợ chính thức PostgreSQL) [CẦN KIỂM trên docs chính thức].
- [NG] pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html (Luật BVDLCN 2025, NĐ 356/2025/NĐ-CP); điều khoản [CẦN KIỂM].
- [DOC] docs.frappe.io (scheduler, background jobs, quyền) theo thẻ 06 và đặc tả chung.
