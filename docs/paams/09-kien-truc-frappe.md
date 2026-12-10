# Hình 9. Kiến trúc Frappe Bench và cách PAAMS đặt vào đó

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [HÌNH] đọc từ sơ đồ · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15. Thời điểm viết: 12/2026.

![Frappe Bench Architecture: lớp OS, giao diện, định tuyến request, cấu hình, multi-tenant, lập lịch, bench CLI, prerequisites, dependencies](../architect/Frappe.png)

*Sơ đồ gốc: `docs/architect/Frappe.png`. Giải thích tổng quát nằm ở [thẻ 02 cơ bản](../../knowledge/the/02-kien-truc-frappe.md) và [thẻ 02 vì sao](../../knowledge/the-vi-sao/02-kien-truc-frappe.md). Tài liệu này không chép lại, chỉ đọc ảnh rồi áp vào PAAMS.*

## 1. Ảnh này trả lời câu hỏi gì

1. Một triển khai Frappe/ERPNext gồm những tầng nào, và ai điều khiển ai?
2. Nhiều đơn vị (site) dùng chung mã nguồn (app) thế nào?
3. Việc nền (job) đi từ đâu tới đâu?
4. Với PAAMS: app `paams`, các job `paams.review.*` và site mỗi xã nằm ở khối nào trong ảnh?

Ảnh là **bản đồ khái niệm** của bench. Hình 7 là **bản đồ triển khai** của PAAMS. Hai ảnh bổ sung nhau: Hình 9 nói "Frappe được tổ chức ra sao", Hình 7 nói "PAAMS chạy ở đâu".

## 2. Cách đọc ảnh

| Ký hiệu | Nghĩa `[HÌNH]` |
|---|---|
| Khung ngoài cùng `*nix OS Layer` | Mọi thứ chạy trên hệ điều hành kiểu Unix |
| Nét liền đen | Luồng chạy (runtime/data flow) |
| Nét đứt cam | bench quản lý (management) |
| Vòng tròn số 1–6 | Thứ tự đọc theo chú thích chân ảnh |

Thứ tự đọc, theo 6 bước đánh số trong ảnh:

1. **Dưới lên (1, 2):** `pip install frappe-bench` (cần Git, Python, PIP) → bench cài các thành phần hệ thống (mariadb, nodejs, nginx, wkhtmltopdf, fail2ban).
2. **Giữa (3):** bench CLI quản lý ba thứ: Configuration, Multi-Tenant, Scheduling.
3. **Trên (4, 5, 6):** `bench start` dựng lớp giao diện; giao diện và Request Queue trao đổi request; Request Queue giao việc nền cho Scheduling Layer.

Ba tầng trung tâm là: Configuration Layer (trái), Multi-Tenant Layer (giữa), Scheduling Layer (phải).

## 3. Giải thích từng khối

| Khối `[HÌNH]` | Vai trò | Bỏ đi thì hỏng gì | Nguồn |
|---|---|---|---|
| `*nix OS Layer` | Nền chạy mọi tiến trình | Không có chỗ chạy. Bench không hỗ trợ Windows gốc (dùng WSL hoặc container) `[CẦN KIỂM]` | `[HÌNH]` |
| Dependencies: Git, Python, PIP | Cài bench và kéo app từ kho Git | Không cài được bench, không `get-app` được | `[HÌNH]` `[DOC]` |
| Prerequisites: mariadb | Lưu dữ liệu mọi site | Mất lớp dữ liệu. Frappe không chạy | `[HÌNH]` |
| Prerequisites: nodejs | Build tài sản giao diện; chạy Socket.IO | Không build được JS; mất realtime | `[HÌNH]` `[DOC]` |
| Prerequisites: nginx | Reverse proxy, phục vụ tĩnh | Gunicorn bị phơi trực tiếp, tải tệp tĩnh dồn vào Python | `[HÌNH]` |
| Prerequisites: wkhtmltopdf | Xuất PDF từ Print Format | Không in được hợp đồng, tem QR ra PDF | `[HÌNH]` `[DOC]` |
| Prerequisites: fail2ban | Chặn dò mật khẩu ở máy production | Mất một lớp chống brute-force tầng OS | `[HÌNH]` |
| bench CLI (control plane) | `setup`, `config`; `new-app`, `install-app`, `new-site`, `drop-site`; `enable-scheduler`, `show-pending-jobs`, `purge-jobs` | Không tạo/cài/gỡ được app và site; không quản lý được job. Hệ thống đang chạy vẫn chạy, vì bench **không** phục vụ request | `[HÌNH]` |
| Configuration Layer: `common_site_config.json`, `site_config.json`, `Procfile`, `nginx.conf` | Cấu hình toàn bench, cấu hình từng site, danh sách tiến trình, luật proxy | Không biết DB nào, cổng nào, tiến trình nào cần chạy | `[HÌNH]` `[DOC]` |
| Multi-Tenant Layer: `bench-instance` chứa frappe, erpnext, frappe app; site 1..6 | Một bộ mã, nhiều site, mỗi site dữ liệu riêng | Mỗi đơn vị phải một bản cài riêng: tốn tài nguyên, khó nâng cấp | `[HÌNH]` |
| Viewing IO Interface: Desk, Mobile | Giao diện trình duyệt và thiết bị di động | Không có đường vào cho người dùng | `[HÌNH]` |
| Request routing: Request Queue | Nhận request từ giao diện (xem mục 5 về chỗ đơn giản hóa) | Không có đường từ giao diện tới nghiệp vụ | `[HÌNH]` |
| Scheduling Layer: Scheduler → Jobs queue → Background workers | Kích hoạt job định kỳ, xếp hàng, thực thi | Không có tác vụ tự động. **Với PAAMS: mất giá trị chính của đề tài** | `[HÌNH]` |

Đọc theo hệ thống thông tin: bench là tầng **vận hành**, ba tầng giữa là tầng **ứng dụng**, MariaDB là tầng **dữ liệu**, Desk/Mobile là tầng **trình diễn** (kiến trúc nhiều tầng).

## 4. Áp vào PAAMS

### 4.1. Bảng đối chiếu

| Khối trong `Frappe.png` | Thành phần tương ứng (Hình 7 / app `paams`) | Dùng cho chức năng |
|---|---|---|
| `*nix OS Layer` | Image Linux trong container, VM `app-01` (Docker Compose) | Mọi chức năng |
| Dependencies (Git, Python, PIP) | Dockerfile build image; app `paams` kéo từ Git (`bench get-app`) | Triển khai (kế hoạch S0, S1) |
| mariadb | **PostgreSQL 16 + pgvector** (mục 5) | D1–D3; vector cho D3.7 |
| nodejs | Build React Frontend; tiến trình Socket.IO :9000 | D3.3 (chuông thông báo) |
| nginx | NGINX :8080; `X-Accel-Redirect` cho tệp private | D3.4 (tài liệu số hóa) |
| wkhtmltopdf | Print Format hợp đồng, tem QR | D1.3 (in hợp đồng), D2.2 (tem QR) |
| fail2ban | Thay bằng WAF ở Load Balancer + giới hạn đăng nhập `[SL]` | D3.6 |
| bench CLI | `bench new-site` mỗi xã; `install-app paams`; `migrate`; `enable-scheduler` | D3.6 (quản trị), vận hành |
| Configuration Layer | `common_site_config.json` (Redis, cổng); `site_config.json` mỗi xã (DB, khóa); `nginx.conf`; Procfile/Compose | Cấu hình từng xã |
| `bench-instance` + app frappe, erpnext | Một bench: frappe + erpnext + app `paams` (D1.1–D3.5) | Toàn bộ |
| site 1..n | **Một site = một xã** (xã A), một DB riêng. Địa bàn thôn/tổ là `Location` + User Permission **trong** site | D3.6 |
| Desk | Desk Frappe + React Frontend (Workspace "Việc của tôi") | D3.3, D3.5 |
| Mobile (responsive) | Điện thoại cán bộ quét QR mở `/app/asset/<name>` | D2.2 |
| Request routing | NGINX → Gunicorn :8000 → `/api` | Mọi thao tác nghiệp vụ |
| Scheduler | `scheduler_events` trong `hooks.py` | D1.4, D2.4, D3.1 ★ |
| Jobs queue | Redis queue (RQ) | D1.4, D2.4, D3.1, D3.2 |
| Background workers | RQ Workers short/default; AI Worker queue `long` | `scan_*`, `open_periodic_campaign`, `ai.digest` |

### 4.2. Luồng PAAMS đi qua các tầng: lãnh đạo duyệt ký, hợp đồng hiệu lực (D1.3.2)

Luồng chạy qua tầng giao diện, định tuyến, multi-tenant, ứng dụng, dữ liệu, rồi sang tầng lập lịch (việc nền). Tên Workflow và hook theo [đặc tả chung](_dac-ta-chung.md) và [kế hoạch](08-ke-hoach-trien-khai.md).

```mermaid
sequenceDiagram
    participant LD as Lãnh đạo UBND
    participant UI as Desk (trình duyệt)
    participant NG as NGINX
    participant GU as Gunicorn + app paams
    participant DB as PostgreSQL (DB của xã A)
    participant RD as Redis
    participant WK as RQ Worker
    LD->>UI: Bấm hành động Workflow "Phê duyệt & Ký HĐ" (Chờ duyệt ký → Hiệu lực)
    UI->>NG: HTTPS, tên miền của xã A
    NG->>GU: Chuyển tiếp, kèm Host
    GU->>GU: Chọn site xã A theo Host, nạp site_config
    GU->>GU: Kiểm quyền Role (chỉ PAAMS Leader được chuyển) và User Permission theo Location
    GU->>GU: validate: thời hạn ≤ MAX_LEASE_YEARS (10 năm), mỗi thửa một hợp đồng hiệu lực, có phiên đấu giá thành công
    GU->>DB: Một giao dịch: ghi PAAMS Land Lease, cập nhật thửa thành Đang cho thuê
    DB-->>GU: Commit
    GU->>RD: Đưa job gửi thông báo vào queue
    GU-->>UI: Phản hồi, giao dịch đã xong
    RD->>WK: Giao job
    WK->>DB: Ghi Notification Log
    WK-->>UI: Đẩy realtime qua Socket.IO (chuông)
```
*Hình 9.1. Lãnh đạo duyệt ký, hợp đồng chuyển Hiệu lực: phần ghi dữ liệu đồng bộ, phần thông báo chạy nền. Trước đó cán bộ địa chính đã trình ký (Dự thảo → Chờ duyệt ký).*
*Nguồn: Tổng hợp từ `Frappe.png` `[HÌNH]`, thẻ 02 `[DOC]`, đặc tả PAAMS mục D1.3 `[SL]`. Chi tiết nội bộ của một request Frappe (hook, thứ tự `validate`/`on_submit`): `[CẦN KIỂM]` theo docs version-15.*

Điểm cần nhớ: người dùng **không** chờ bước thông báo. Việc ghi hợp đồng và đổi trạng thái thửa nằm trong **một giao dịch** (tính nguyên tử, ACID). Thông báo là việc nền nên lỗi gửi thông báo không làm hỏng hợp đồng.

Job quét hạn `scan_lease_expiry` đi nửa sau của luồng này: Scheduler → Redis → Worker → DB, không có người dùng và không có Gunicorn. Xem Hình 7.1 và [kế hoạch S4](08-ke-hoach-trien-khai.md).

## 5. Chỗ sơ đồ gốc đơn giản hóa và điểm khác khi PAAMS dùng PostgreSQL

### 5.1. Chỗ ảnh đơn giản hóa

Phần lớn đã phân tích ở [thẻ 02, mục 3](../../knowledge/the/02-kien-truc-frappe.md) và [thẻ vì sao 02, mục 4](../../knowledge/the-vi-sao/02-kien-truc-frappe.md). Ở đây chỉ nêu điều ảnh hưởng PAAMS.

| Ảnh vẽ `[HÌNH]` | Thực tế | Ảnh hưởng tới PAAMS |
|---|---|---|
| Request Queue "async request buffering" giữa giao diện và server | Request HTTP đi NGINX → Gunicorn, xử lý **đồng bộ**. Hàng đợi Redis chỉ cho job nền `[DOC]` | Kích hoạt hợp đồng phải xong trong request; chỉ thông báo, AI, quét mới ra hàng đợi |
| Mũi tên 6: queue "hands jobs to the scheduler" | Chiều thực tế: Scheduler đẩy job vào queue, worker lấy ra `[SL]` đối chiếu `[DOC]` | Khi gỡ lỗi "job không chạy", kiểm Scheduler trước, rồi tới worker |
| Prerequisites không có Redis | Redis bắt buộc (cache, queue) `[DOC]` | Hình 7 đã thêm Redis |
| Không có Gunicorn, Socket.IO, Supervisor | Có ở production `[DOC]` | Hình 7 vẽ Gunicorn, Socket.IO; Compose thay Supervisor |
| `bench start` dựng lớp giao diện | `bench start` dành cho dev; production dùng Supervisor/systemd `[DOC]` | PAAMS chạy Docker Compose: mỗi tiến trình một container `[SL]` |
| `bench-instance-1/2` cùng có site 1..6 | Minh họa nhiều bench | PAAMS dùng **một bench**, nhiều site |
| Scheduling Layer là một khối | Scheduler (một tiến trình) tách khỏi worker; có queue `short`, `default`, `long` `[DOC]` | AI Worker dùng queue `long` để không chặn job quét |
| Không vẽ app tùy biến | App như `paams` cài vào bench rồi cài lên từng site | `paams` là một app trong khối `bench-instance` |
| Không có AI, vector, gateway, object storage | Ngoài phạm vi sơ đồ | Hình 7 bổ sung |

### 5.2. Điểm khác khi PAAMS dùng PostgreSQL thay MariaDB

Ảnh ghi `mariadb` trong Prerequisites. PAAMS thay bằng PostgreSQL 16 + pgvector (quyết định ở [đặc tả chung](_dac-ta-chung.md) mục 4 và thẻ quyết định ở [Hình 7](07-kien-truc-he-thong.md) mục 4.1). Hệ quả với ảnh:

| Khối trong ảnh | Khác biệt khi dùng PostgreSQL |
|---|---|
| Prerequisites | Không cài `mariadb`; cần PostgreSQL + gói pgvector trên máy chủ DB |
| `bench new-site` | Có tùy chọn loại DB; cờ chính xác và cấu hình tài khoản root trên v15: `[CẦN KIỂM]` bằng `bench new-site --help` |
| `site_config.json` | Ghi loại DB và thông tin kết nối; chi tiết khóa cấu hình `[CẦN KIỂM]` |
| Chủ sở hữu DB mỗi site | Mỗi site một DB riêng vẫn giữ (khớp Multi-Tenant Layer); trong PostgreSQL là một database trong cùng cụm, hoặc cụm riêng `[SL]` |
| Mã SQL riêng | Code `paams` dùng `frappe.qb` hoặc `frappe.db.get_all`, tránh SQL riêng của một DBMS, để đổi DB không phải viết lại (kế hoạch mục 3) |
| Tương thích ERPNext | ERPNext v15 chưa hỗ trợ chính thức PostgreSQL `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 `[CẦN KIỂM]` trên docs chính thức. Sprint 0 phải kiểm module Assets |
| Cổng quyết định | Lỗi SQL ở Asset, Asset Maintenance, Asset Movement không vá trong 3 ngày → quay về MariaDB cho ERP, PostgreSQL chỉ cho vector. Khi đó ảnh Frappe.png đúng nguyên bản |

Ảnh Frappe.png không sai khi PAAMS đổi DB: ba tầng giữa và bench CLI giữ nguyên, chỉ khối `mariadb` bị thay. Đây là minh chứng cho thiết kế phân tầng: đổi một tầng dưới ít ảnh hưởng tầng trên, nếu tầng trên không viết SQL riêng `[SL]`.

## 6. Quyết định thiết kế cho PAAMS rút ra từ ảnh

### QĐ-9.1. Mỗi xã một site, một bench chung

| Mục | Nội dung |
|---|---|
| Vấn đề | Nhiều xã dùng cùng phần mềm nhưng dữ liệu đất đai, hợp đồng, người thuê không được lẫn |
| Chọn | Một bench, app `paams` cài một lần, mỗi xã một site và một DB (Multi-Tenant Layer) |
| Phương án khác | Một site chung, tách xã bằng User Permission (shared schema); mỗi xã một bench riêng |
| Đánh đổi | Được: cô lập dữ liệu, sao lưu và xóa riêng từng xã, nâng cấp mã một lần cho mọi xã. Mất: nâng cấp app là nâng cho **mọi** site cùng lúc (một lỗi ảnh hưởng nhiều xã); báo cáo liên xã phải làm kênh riêng; phải tự động hóa `new-site` khi số xã tăng |
| Khi nào đổi | Xã cần phiên bản app khác nhau → tách bench. Dưới vài xã và chung một đơn vị quản lý → một site với User Permission có thể đủ |

Lý do `[SL]`; nhất quán QĐ-02.7 của [thẻ 02 vì sao](../../knowledge/the-vi-sao/02-kien-truc-frappe.md).

### QĐ-9.2. Mọi việc tự động đi qua Scheduling Layer, không dựa vào Notification "Days Before" của Frappe

| Mục | Nội dung |
|---|---|
| Vấn đề | D1.4, D2.4, D3.1 phải chạy tự động, chỉ một việc mỗi mức, chạy lại không sinh trùng |
| Chọn | Job `paams.review.*` khai báo trong `scheduler_events`, chạy trong RQ worker, ghi vào PAAMS Review Task có `dedup_key` duy nhất |
| Phương án khác | `Notification` sự kiện Days Before; cron của hệ điều hành gọi script; dịch vụ lập lịch ngoài |
| Đánh đổi | Được: nằm trong cùng bench, dùng quyền và giao dịch của Frappe, test được bằng tham số `today`. Mất: phải viết code; Scheduler là điểm lỗi **âm thầm** nên cần heartbeat (xem Hình 7 mục 8) |
| Khi nào đổi | Cần lập lịch chính xác đến giây, hoặc hàng chục nghìn job mỗi ngày → xem lại RQ và Scheduler |

Căn cứ: `Notification` không chống trùng theo mức và không lưu kết quả xử lý (đặc tả chung, D1.4).

### QĐ-9.3. Giữ bench CLI ngoài đường phục vụ request; vận hành bằng container

| Mục | Nội dung |
|---|---|
| Vấn đề | Ảnh cho thấy bench là control plane. Nếu coi bench là thứ phục vụ người dùng thì vận hành sai (ví dụ dùng `bench start` ở production) |
| Chọn | Production chạy Docker Compose, mỗi tiến trình một container; bench chỉ dùng khi build image và lệnh quản trị (`new-site`, `migrate`) |
| Phương án khác | Cài bench trực tiếp trên VM với Supervisor/systemd; Kubernetes; Frappe Cloud |
| Đánh đổi | Được: môi trường lặp lại được từ máy sạch (DoD-8), dễ dựng lại. Mất: thêm lớp Docker để học và gỡ lỗi. Kubernetes chịu lỗi tốt hơn nhưng quá nặng cho một xã; Frappe Cloud đưa dữ liệu ra ngoài IDC |
| Khi nào đổi | Nhiều xã cần chịu lỗi và co giãn tự động → Kubernetes. Có đội vận hành sẵn quen systemd → cài trực tiếp |

Lý do `[SL]`; so sánh đầy đủ ở [thẻ 03 vì sao](../../knowledge/the-vi-sao/03-bench-cli.md).

### QĐ-9.4. Code `paams` không viết SQL riêng của một DBMS

| Mục | Nội dung |
|---|---|
| Vấn đề | Ảnh vẽ tầng ứng dụng tách khỏi `mariadb`. PAAMS đang đặt cược vào PostgreSQL chưa được ERPNext hỗ trợ chính thức |
| Chọn | Dùng `frappe.qb`, `frappe.db.get_all` cho mọi truy vấn; SQL thô chỉ ở module vector và trigger chặn sửa/xóa log |
| Phương án khác | Viết SQL tay cho nhanh; chọn một DBMS rồi bỏ qua tính di động |
| Đánh đổi | Được: nếu Sprint 0 thất bại, đổi về MariaDB mà không viết lại nghiệp vụ. Mất: một số truy vấn tối ưu khó viết hơn qua lớp truy vấn; vẫn có hai điểm gắn với PostgreSQL (vector, trigger) cần viết lại hoặc bỏ khi đổi |
| Khi nào đổi | Sprint 0 chọn dứt khoát một DBMS và báo cáo hiệu năng cho thấy cần SQL tối ưu riêng |

## 7. Câu hỏi phản biện

**1. Ảnh vẽ "Request Queue" giữa giao diện và server. Request của cán bộ xã có xếp hàng Redis không?**
<details><summary>Đáp án</summary>

Không. Request HTTP đi NGINX → Gunicorn và được xử lý đồng bộ `[DOC]`. Redis queue chỉ chứa job nền (thông báo, quét hạn, AI). Vì vậy kích hoạt hợp đồng xong trong request, còn thông báo chạy sau (Hình 9.1). Ảnh vẽ vậy để gợi ý "việc nặng ra hàng đợi" nhưng gộp hai thứ khác nhau.
</details>

**2. Bench là control plane. Bench ngừng thì PAAMS có ngừng không?**
<details><summary>Đáp án</summary>

Không. Bench chỉ quản lý (nét đứt cam "manages"), không nằm trên đường phục vụ request `[HÌNH]`. Bench không chạy thì không tạo được site hay cài app, nhưng NGINX, Gunicorn, worker và Scheduler vẫn chạy. Điều đáng lo hơn là **Scheduler ngừng**: rà soát không chạy mà không ai biết, nên cần heartbeat.
</details>

**3. Vì sao mỗi xã một site mà không một site chung có User Permission?**
<details><summary>Đáp án</summary>

Dữ liệu đất đai và người thuê là dữ liệu cá nhân. Tách site thì sai quyền trong một site không làm lộ dữ liệu sang xã khác; sao lưu, khôi phục, xóa theo từng xã. Đánh đổi: nhiều DB hơn để vận hành, báo cáo liên xã khó, và nâng cấp app tác động mọi site. Với ít xã cùng một cơ quan quản lý, một site cũng chấp nhận được `[SL]`.
</details>

**4. Thay mariadb bằng PostgreSQL thì phần nào của ảnh không còn đúng?**
<details><summary>Đáp án</summary>

Chỉ khối `mariadb` trong Prerequisites và các chi tiết cấu hình DB trong `site_config.json`. Ba tầng giữa, bench CLI, Redis, Scheduler giữ nguyên. Rủi ro là ERPNext v15 chưa hỗ trợ chính thức PostgreSQL `[NG]` nên mọi câu "giữ nguyên" chỉ đúng sau khi Sprint 0 chạy module Assets. Nếu thất bại thì quay về MariaDB cho ERP và ảnh đúng nguyên bản.
</details>

**5. Job `scan_lease_expiry` chạy hai lần liên tiếp thì chuyện gì xảy ra, và ảnh nói gì về điều đó?**
<details><summary>Đáp án</summary>

Ảnh chỉ vẽ Scheduler → Jobs queue → Workers, **không** bảo đảm job chạy đúng một lần. Redis mất hay chạy bù đều có thể gây chạy lặp. PAAMS xử lý bằng thiết kế job **idempotent**: `dedup_key = doctype|name|mức|ngày hạn` duy nhất ở DB, nên chạy lại không sinh việc trùng (kế hoạch mục 4.2). Đây là điều rút ra từ ảnh: tầng lập lịch chỉ kích hoạt, tính đúng đắn phải do nghiệp vụ bảo đảm `[SL]`.
</details>

## Nguồn

- `[HÌNH]` `docs/architect/Frappe.png` (các khối, 6 bước đánh số).
- Thẻ nền: [knowledge/the/02-kien-truc-frappe.md](../../knowledge/the/02-kien-truc-frappe.md), [knowledge/the-vi-sao/02-kien-truc-frappe.md](../../knowledge/the-vi-sao/02-kien-truc-frappe.md) (QĐ-02.3, 02.4, 02.7), [thẻ 03 vì sao](../../knowledge/the-vi-sao/03-bench-cli.md).
- PAAMS: [_dac-ta-chung.md](_dac-ta-chung.md) mục 3, 4; [Hình 7](07-kien-truc-he-thong.md); [kế hoạch triển khai](08-ke-hoach-trien-khai.md).
- `[DOC]` docs.frappe.io (hooks `scheduler_events`, background jobs, bench) theo thẻ 02; hành vi chi tiết trên version-15 `[CẦN KIỂM]` khi có bench.
- `[NG]` discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 (ERPNext v15 chưa hỗ trợ chính thức PostgreSQL) `[CẦN KIỂM]` trên docs chính thức.
