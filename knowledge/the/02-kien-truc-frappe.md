# Thẻ 02 – Kiến trúc Frappe Framework

> Quy ước nhãn: `[DOC]` tài liệu chính thức; `[HÌNH]` đọc từ [docs/architect/Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png); `[SL]` suy luận; `[CẦN KIỂM]` phải kiểm lại. Phiên bản mặc định: version-15.

## 1. Tổng quan chủ đề

Mục tiêu: vẽ lại được sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png), giải thích từng tầng, và mô tả được hai luồng: **request đồng bộ** và **background job**.

```mermaid
flowchart LR
    R(("Kiến trúc Frappe"))
    R --> T1["OS Layer"]
    R --> T2["Prerequisites + Dependencies"]
    R --> T3["bench CLI: control plane"]
    R --> T4["Configuration Layer"]
    R --> T5["Multi-Tenant Layer"]
    R --> T6["Viewing IO: Desk, Mobile"]
    R --> T7["Request routing"]
    R --> T8["Scheduling Layer"]
    R --> L["Luồng"]
    L --> L1["Request HTTP"]
    L --> L2["Background job"]
    L --> L3["Realtime Socket.IO"]
```
*Hình T02.1. Sơ đồ tư duy kiến trúc Frappe.*
*Nguồn: Tổng hợp từ sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) [HÌNH].*

### 1.1. Đọc sơ đồ Frappe.png theo 6 bước đánh số `[HÌNH]`

![Sơ đồ kiến trúc Frappe](../../docs/architect/Frappe.png)

*Sơ đồ gốc: [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png).*

| Bước | Sơ đồ ghi | Giải thích |
|---|---|---|
| 1 | Install bench via pip, dùng Git và Python | `pip install frappe-bench`. Bench là một chương trình Python |
| 2 | bench installs the system prerequisites | Bench cần MariaDB, Node.js, Nginx, wkhtmltopdf, (fail2ban ở production) |
| 3 | bench manages config, apps, sites and jobs | Bench là **control plane**: chỉ quản lý, không phục vụ request |
| 4 | bench start brings up the UI layer | Khởi động các tiến trình trong Procfile |
| 5 | UI và Request Queue trao đổi request | Request từ Desk/Mobile đi vào server |
| 6 | Queue giao background job cho scheduler | Việc nặng chạy nền qua worker |

---

## 2. Các thẻ khái niệm

### 2.1. Kiến trúc phân tầng (layered architecture)

- **Định nghĩa:** Frappe.png chia hệ thống thành các tầng, tầng dưới phục vụ tầng trên. `[HÌNH]`
- **Các tầng (dưới lên):**
  1. **\*nix OS Layer:** macOS, Linux, FreeBSD. Frappe không hỗ trợ chạy trực tiếp trên Windows (dùng WSL hoặc Docker). `[DOC]`
  2. **Prerequisites** (dịch vụ hệ thống): MariaDB, Node.js, Nginx, wkhtmltopdf (xuất PDF), fail2ban (chống dò mật khẩu). **Dependencies:** Git, Python, pip.
  3. **bench CLI:** control plane.
  4. **Configuration Layer:** `common_site_config.json`, `site_config.json`, `Procfile`, `nginx.conf`.
  5. **Multi-Tenant Layer:** các bench-instance, mỗi bench chứa app và site.
  6. **Viewing IO / Request routing / Scheduling:** tầng chạy thực tế.
- **Vì sao tồn tại:** tách trách nhiệm. Đổi Nginx hay đổi OS không ảnh hưởng mã app. `[SL]`
- **Liên hệ HTTT:** kiến trúc nhiều tầng (n-tier), client–server.
- **Bẫy hay gặp:** coi bench CLI là web server. Sai. Bench chỉ sinh cấu hình và điều khiển tiến trình (xem mục 2.3).

### 2.2. Các tiến trình chạy (Procfile)

- **Định nghĩa:** `Procfile` liệt kê các tiến trình khi chạy `bench start` (môi trường dev). `[DOC]`
- **Tiến trình điển hình (version-15):**

| Tiến trình | Vai trò |
|---|---|
| `web` | Web server Python (dev: `bench serve` Werkzeug; production: Gunicorn) |
| `socketio` | Node.js Socket.IO, đẩy cập nhật realtime về trình duyệt |
| `redis_cache` | Redis làm cache (metadata DocType, session, kết quả tạm) |
| `redis_queue` | Redis làm hàng đợi job (RQ) |
| `worker` | Worker RQ, lấy job từ hàng đợi và chạy |
| `schedule` | Scheduler: đến giờ thì đẩy job định kỳ vào hàng đợi |
| `watch` | Theo dõi file JS/CSS, build lại khi sửa (chỉ dev) |

- **Áp dụng:** `cat Procfile` trong thư mục bench để xem. Production không dùng Procfile; dùng Supervisor (hoặc systemd) quản lý cùng các tiến trình này.
- **Bẫy hay gặp:** sơ đồ không vẽ Redis riêng, nhưng thiếu Redis thì cache, hàng đợi, realtime đều hỏng (xem mục 3).

### 2.3. Luồng request HTTP

- **Định nghĩa:** đường đi của một request từ trình duyệt tới database và quay lại.
- **Cơ chế (production):** `[DOC]` `[SL]`
  1. Trình duyệt gửi request tới **Nginx**.
  2. Nginx phục vụ trực tiếp file tĩnh (`/assets`, `/files`). Request động chuyển tới **Gunicorn**.
  3. Gunicorn gọi ứng dụng WSGI `frappe.app.application`.
  4. Frappe xác định **site** theo hostname (Host header), khởi tạo `frappe.local`, kết nối DB của site đó.
  5. Kiểm tra session/đăng nhập, rồi định tuyến:
     - `/api/resource/<DocType>`: CRUD trên DocType ([thẻ 04](file:///Users/anhnon/DUT/HTTT/knowledge/the/04-doctype.md)).
     - `/api/method/<dotted.path>`: gọi hàm Python có `@frappe.whitelist()`.
     - `/app/...`: Desk.
     - Đường dẫn khác: trang website (`www/`, Web Page).
  6. Kiểm tra quyền ([thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the/05-phan-quyen.md)), đọc/ghi MariaDB, dùng Redis cache.
  7. Commit transaction, trả JSON hoặc HTML.

```mermaid
sequenceDiagram
    participant B as Trình duyệt
    participant N as Nginx
    participant G as Gunicorn + Frappe
    participant R as Redis cache
    participant M as MariaDB (DB của site)
    B->>N: GET /api/resource/ToDo
    N->>G: chuyển request động
    G->>G: xác định site theo Host
    G->>R: đọc metadata DocType, session
    G->>G: kiểm tra quyền
    G->>M: SELECT ... FROM tabToDo
    M-->>G: các dòng dữ liệu
    G-->>N: JSON
    N-->>B: JSON
```
*Hình T02.2. Luồng một request REST qua Frappe ở production.*
*Nguồn: Tổng hợp [DOC] và [SL].*

- **Áp dụng:** gọi thử API:
  ```bash
  curl -X GET "http://site1.local:8000/api/resource/ToDo" \
       -H "Authorization: token <api_key>:<api_secret>"
  ```
- **Liên hệ HTTT:** client–server, mô hình request/response, tầng trình bày – nghiệp vụ – dữ liệu.

### 2.4. Multi-tenant

- **Định nghĩa:** một bench phục vụ nhiều site. Mỗi site là một tenant có database riêng, `site_config.json` riêng, thư mục file riêng. `[DOC]`
- **Dùng chung:** mã app, môi trường Python/Node, tiến trình web, worker, Redis.
- **Tách riêng:** database, cấu hình site, file upload, app nào được cài.
- **Site được chọn thế nào:**
  - `dns_multitenant` bật: theo tên miền trong request (site tên `a.example.com` nhận request tới `a.example.com`).
  - Tắt: theo cổng, hoặc site mặc định trong `sites/currentsite.txt` (đặt bằng `bench use`).
- **Ưu điểm:** tiết kiệm tài nguyên; cập nhật mã một lần cho mọi site.
- **Nhược điểm:** mọi site phải dùng **cùng phiên bản** app; một site quá tải ảnh hưởng site khác; `bench update` tác động mọi site. `[SL]`
- **Áp dụng:**
  ```bash
  bench config dns_multitenant on
  bench new-site a.example.com
  bench setup nginx && sudo service nginx reload
  ```
- **Liên hệ HTTT:** SaaS, cô lập dữ liệu (data isolation) ở mức database.
- **Bẫy hay gặp:** nghĩ các site dùng chung database và phân biệt bằng cột tenant. Sai: mỗi site một database.

### 2.5. Configuration Layer

| File | Phạm vi | Nội dung thường gặp |
|---|---|---|
| `sites/common_site_config.json` | Toàn bench | Cổng web, địa chỉ Redis, `dns_multitenant`, số worker Gunicorn |
| `sites/<site>/site_config.json` | Một site | `db_name`, `db_password`, `encryption_key`, cấu hình riêng site |
| `Procfile` | Dev | Danh sách tiến trình cho `bench start` |
| `config/nginx.conf` | Production | Reverse proxy, map tên miền tới site, phục vụ file tĩnh |
| `config/supervisor.conf` | Production | Quản lý tiến trình web, worker, schedule, socketio |

- **Quy tắc ưu tiên:** giá trị trong `site_config.json` ghi đè giá trị cùng khóa trong `common_site_config.json`. `[DOC]`
- **Áp dụng:**
  ```bash
  bench set-config -g webserver_port 8000            # ghi common_site_config
  bench --site site1.local set-config maintenance_mode 1   # ghi site_config
  ```
- **Bẫy hay gặp:** sửa tay `nginx.conf` rồi chạy `bench setup nginx` thì bị ghi đè. Cấu hình nginx là file sinh ra.

### 2.6. Background job và Scheduler

- **Định nghĩa:**
  - **Background job:** việc chạy ngoài request, qua hàng đợi Redis (thư viện RQ), do **worker** thực thi.
  - **Scheduler:** tiến trình đến giờ thì đẩy job định kỳ vào hàng đợi.
- **Vì sao tồn tại:** request phải trả lời nhanh (Gunicorn có timeout). Việc nặng (gửi 10.000 email, tính lại tồn kho, báo cáo lớn) chạy nền. `[SL]`
- **Hàng đợi:** `short`, `default`, `long` (timeout khác nhau). `[DOC]`
- **Áp dụng:**
  ```python
  # đẩy job chạy nền
  frappe.enqueue("myapp.tasks.gui_email_hang_loat", queue="long", ds_khach=ds)
  ```
  ```python
  # hooks.py – job định kỳ
  scheduler_events = {
      "daily": ["myapp.tasks.nhac_cong_no"],
      "cron": {"0 8 * * 1": ["myapp.tasks.bao_cao_tuan"]},
  }
  ```
  ```bash
  bench --site site1.local enable-scheduler
  bench doctor                 # kiểm tra worker và hàng đợi
  bench --site site1.local show-pending-jobs
  ```
- **Hình phải vẽ lại:** Scheduling Layer: Scheduler → Jobs queue → Background workers. `[HÌNH]`

```mermaid
sequenceDiagram
    participant U as Request hoặc Scheduler
    participant Q as Redis queue
    participant W as Worker
    participant M as MariaDB
    U->>Q: frappe.enqueue(job)
    U-->>U: trả lời ngay, không chờ
    W->>Q: lấy job
    W->>M: xử lý, ghi dữ liệu
    W-->>U: báo realtime qua Socket.IO (nếu cần)
```
*Hình T02.3. Luồng background job.*
*Nguồn: Tổng hợp [DOC], sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) [HÌNH].*

- **Bẫy hay gặp:** site mới có scheduler đang **tắt** ở một số môi trường dev; job định kỳ không chạy mà không báo lỗi. Kiểm bằng `bench doctor`. `[CẦN KIỂM]`

### 2.7. Cấu trúc một Frappe app

```mermaid
flowchart LR
    A["apps/myapp/"] --> B["myapp/hooks.py<br/>điểm móc vào framework"]
    A --> C["myapp/modules.txt"]
    A --> D["myapp/patches.txt"]
    A --> E["myapp/#lt;module#gt;/doctype/#lt;doctype#gt;/"]
    E --> E1["#lt;doctype#gt;.json: metadata"]
    E --> E2["#lt;doctype#gt;.py: controller"]
    E --> E3["#lt;doctype#gt;.js: client script"]
    A --> F["myapp/public/: JS, CSS"]
    A --> G["myapp/www/: trang website"]
```
*Hình T02.4. Cấu trúc thư mục một Frappe app.*
*Nguồn: [DOC].*

- **`hooks.py`** là cách app "cắm" vào framework mà không sửa mã framework. Hook hay dùng: `doc_events`, `scheduler_events`, `override_doctype_class`, `override_whitelisted_methods`, `permission_query_conditions`, `has_permission`, `fixtures`, `app_include_js`. `[DOC]`
- **Áp dụng:** chạy logic khi mọi Sales Invoice được submit mà không sửa ERPNext:
  ```python
  # myapp/hooks.py
  doc_events = {
      "Sales Invoice": {"on_submit": "myapp.events.gui_thong_bao"}
  }
  ```
- **Liên hệ HTTT:** khả năng mở rộng (extensibility), nguyên lý mở–đóng (open/closed).

---

## 3. Chỗ sơ đồ Frappe.png đơn giản hóa

| Sơ đồ vẽ | Thực tế | Vì sao cần biết |
|---|---|---|
| "Request Queue – Async request buffering" giữa UI và server | Request HTTP đi Nginx → Gunicorn, xử lý **đồng bộ**. Hàng đợi Redis chỉ dành cho background job | Hội đồng hỏi "request có xếp hàng Redis không?" thì trả lời: không |
| Prerequisites không có Redis | Redis là bắt buộc (cache + queue) | Thiếu Redis, `bench start` lỗi |
| Không vẽ Gunicorn, Supervisor, Socket.IO | Có ở production | Phân biệt dev và production |
| Mũi tên "bench start brings up UI layer" | `bench start` chỉ dùng cho dev; production dùng Supervisor/systemd | Xem [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the/03-bench-cli.md) |

*Nguồn: [SL] đối chiếu sơ đồ với [DOC].*

---

## 4. Bài thực hành

1. Trong thư mục bench: `cat Procfile`, `cat sites/common_site_config.json`, `cat sites/site1.local/site_config.json`.
2. `bench start`. Quan sát log từng tiến trình (web, worker, schedule, socketio, redis).
3. Tạo API key cho Administrator (User → API Access). Gọi `curl` như mục 2.3.
4. Tạo site thứ hai, bật `dns_multitenant`, `bench --site site2.local add-to-hosts`, truy cập cả hai site.
5. Trong `bench --site site1.local console`:
   ```python
   frappe.enqueue("frappe.utils.now", queue="short")
   ```
   Chạy `bench --site site1.local show-pending-jobs` để xem.

---

## 5. Câu hỏi tự kiểm tra

1. Vẽ lại Frappe.png bằng lời: các tầng và 6 bước.
   <details><summary>Gợi ý</summary>OS → Prerequisites/Dependencies → bench CLI (control plane) → Config + Multi-tenant + Scheduling → UI và Request routing. Bước 1–6 như bảng 1.1.</details>
2. Một bench có 3 site. Frappe biết request thuộc site nào?
   <details><summary>Gợi ý</summary>Theo Host header khi bật dns_multitenant; nếu không thì theo cổng hoặc currentsite.txt.</details>
3. Redis làm những việc gì? Tắt Redis thì hỏng gì?
   <details><summary>Gợi ý</summary>Cache metadata/session, hàng đợi job, hỗ trợ realtime. Tắt: hệ thống lỗi hoặc rất chậm, job không chạy.</details>
4. Vì sao gửi 10.000 email phải dùng `frappe.enqueue`?
   <details><summary>Gợi ý</summary>Request có timeout và giữ worker web. Job nền trả lời ngay, worker xử lý riêng, có thể thử lại.</details>
5. Muốn thêm logic cho DocType của ERPNext mà không sửa mã ERPNext thì làm sao?
   <details><summary>Gợi ý</summary>Tạo app riêng, dùng `doc_events` hoặc `override_doctype_class` trong hooks.py.</details>
