# Hình 10. Bench CLI trong vòng đời vận hành PAAMS

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [HÌNH] đọc từ sơ đồ · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.
> Kiến thức nền: [thẻ cơ bản 03](../../knowledge/the/03-bench-cli.md), [thẻ vì sao 03](../../knowledge/the-vi-sao/03-bench-cli.md). Tài liệu này không chép lại, chỉ áp vào PAAMS.

![Bench CLI Command Architecture: 5 nhóm lệnh và tài nguyên mỗi nhóm tác động](../architect/BenchCLI.png)

## 1. Ảnh này trả lời câu hỏi gì

1. Bench có những nhóm lệnh nào, mỗi nhóm đụng vào **tài nguyên** nào (mã, site, database, tiến trình, backup)? [HÌNH]
2. Thứ tự lệnh chuẩn từ lúc lấy mã đến lúc có backup là gì? [HÌNH]
3. Với PAAMS: lệnh nào dùng ở giai đoạn nào của [kế hoạch 08](08-ke-hoach-trien-khai.md), và lệnh nào **không còn dùng** khi chạy Docker Compose (Hình 7)?

Ảnh vẽ cho môi trường MariaDB trên máy *nix. PAAMS dùng PostgreSQL 16 + pgvector và Docker Compose. Vì vậy mục 4 và 5 là phần quan trọng nhất.

## 2. Cách đọc ảnh

| Vùng trong ảnh | Nghĩa |
|---|---|
| Khối cam `bench CLI` ở giữa | Control plane: một điểm vào cho mọi lệnh quản trị [HÌNH] |
| Khối `Command syntax` (trái) | Cú pháp `bench [--site <site>] <command>` [HÌNH] |
| Khối `Execution context` (phải) | `sites/currentsite.txt`: site mặc định khi không có `--site` [HÌNH] |
| 5 cột đánh số 1–5, nét đứt cam đi xuống | Command dispatch: bench chuyển lệnh về từng nhóm [HÌNH] |
| Mũi tên đen từ cột xuống ô tài nguyên | Nhóm lệnh tác động lên tài nguyên nào (clone, create, alter schema, generate config, dump) [HÌNH] |
| Dải `Typical lifecycle` ở đáy | Sáu lệnh theo thứ tự khuyến nghị [HÌNH] |

Thứ tự đọc: (1) cú pháp và ngữ cảnh; (2) bench CLI; (3) từng cột 1 → 5 và ô tài nguyên bên dưới; (4) dải vòng đời ở đáy.

## 3. Giải thích từng nhóm

| # | Nhóm | Lệnh tiêu biểu trong ảnh | Tài nguyên bị tác động | Nhãn |
|---|---|---|---|---|
| 1 | Apps | `new-app`, `get-app`, `install-app`, `uninstall-app`, `remove-app` | `apps/`: kho Git của các app. `install-app` còn ghi vào site (bảng, dữ liệu) | [HÌNH] |
| 2 | Sites | `new-site`, `drop-site`, `use`, `config dns_multitenant`, `add-to-hosts` | `sites/`: thư mục site, `site_config.json`, tệp; đồng thời tạo/xóa database của site | [HÌNH] |
| 3 | Schema Migration | `migrate`, `reload-doc`, `run-patch`, `clear-cache`, `patches.txt` | Database của site (ảnh ghi MariaDB): đồng bộ DocType JSON thành bảng, chạy patch | [HÌNH] [DOC] |
| 4 | Runtime | `start`, `build`, `setup nginx`, `setup supervisor`, `setup production` | Cấu hình nginx, supervisor; tài sản JS/CSS | [HÌNH] |
| 5 | Operations | `backup`, `restore`, `console`, `mariadb`, `doctor` | Tệp backup (DB + file); shell vào site hoặc DB; kiểm tra worker/queue | [HÌNH] |

Ghi chú theo ý nghĩa thiết kế (xem thẻ 03):

- Nhóm 1 và 2 tách **mã** (dùng chung cả bench) khỏi **dữ liệu** (riêng từng site). Một mã `paams` có thể cài lên nhiều site xã. [SL]
- Nhóm 3 là chỗ **mô hình dữ liệu biến thành lược đồ**. Với PAAMS, đây là bước biến DocType `PAAMS Land Lease`... thành bảng `tab*` trong PostgreSQL. [DOC]
- Nhóm 4 chỉ cần khi bench chạy trực tiếp trên host. PAAMS chạy Compose nên phần lớn nhóm này không dùng (mục 5).
- Nhóm 5 là phần **an toàn dữ liệu**. Ảnh chỉ vẽ `backup` và `restore` mức site.

## 4. Áp vào PAAMS: vòng đời vận hành bằng bench

Quy ước: `<site>` = `xa-a.local` trong dev (đồng bộ với tài liệu 08). Mọi lệnh dưới đây chạy trong thư mục bench.

```mermaid
flowchart LR
    A["Dựng bench<br/>bench init"] --> B["Lấy mã<br/>get-app erpnext, paams"]
    B --> C["Tạo site mỗi xã<br/>new-site --db-type postgres"]
    C --> D["Cài app<br/>install-app erpnext, paams"]
    D --> E["Đồng bộ schema + fixtures<br/>migrate"]
    E --> F["Chạy job tay<br/>execute, trigger-scheduler-event"]
    F --> G["Kiểm thử<br/>run-tests"]
    G --> H["Backup / restore<br/>backup, restore"]
    H --> I["Nâng cấp<br/>backup rồi migrate"]
    I -->|"đổi DocType hoặc mã"| E
```
*Hình 10.1. Vòng đời vận hành PAAMS bằng bench: giống dải Typical lifecycle của ảnh nhưng thêm kiểm thử, chạy job tay và nâng cấp.*
*Nguồn: [HÌNH] BenchCLI.png, khối Typical lifecycle; mở rộng theo [08](08-ke-hoach-trien-khai.md) [SL].*

| Giai đoạn (sprint) | Lệnh | Ghi chú |
|---|---|---|
| Dựng bench (S0) | `bench init --frappe-branch version-15 paams-bench` | Lệnh này **không có trong ảnh**. Cần Python, Node, Redis, và client PostgreSQL trên máy dev [CẦN KIỂM yêu cầu cài đặt v15] |
| Lấy mã (S0, S1) | `bench get-app --branch version-15 erpnext` · `bench get-app <url git của paams>` | Ảnh: nhóm 1 [HÌNH]. App `paams` lấy từ Git của nhóm |
| Tạo app (S1) | `bench new-app paams` | Chỉ làm một lần, rồi đưa lên Git. Sau đó dùng `get-app` ở môi trường khác |
| Tạo site mỗi xã trên PostgreSQL (S0) | `bench new-site xa-a.local --db-type postgres --admin-password '***'` | Tên các cờ tài khoản root của PostgreSQL (`--db-root-username`, `--db-root-password`) và việc tạo DB: [CẦN KIỂM bằng `bench new-site --help`], đúng như đặc tả ở tài liệu 07 và 08 |
| Bật extension pgvector (S0) | `CREATE EXTENSION vector;` trong DB của site | Lệnh SQL, không phải lệnh bench. Cần gói pgvector đã cài trên máy chủ PostgreSQL [TECH]. Mở psql: `bench --site xa-a.local postgres` [CẦN KIỂM tên lệnh v15] |
| Cài app (S0, S1) | `bench --site xa-a.local install-app erpnext` rồi `install-app paams` | Ghi lại lỗi SQL nếu có: đây là nội dung cổng quyết định S0 |
| Đồng bộ DocType, fixtures (S1–S3) | `bench --site xa-a.local migrate` | Mỗi khi sửa DocType JSON hoặc `fixtures` trong `hooks.py`. Nạp lại một DocType: `reload-doc` [HÌNH]. Xuất fixtures từ site ra mã: `bench --site xa-a.local export-fixtures` [CẦN KIỂM] |
| Patch dữ liệu (S2–S6) | `patches.txt` của app `paams` | Viết bằng `frappe.qb`/`frappe.db.get_all`, không SQL riêng, khớp nguyên tắc ở 08 mục 3 |
| Chạy job tay để demo (S4, S7) | `bench --site xa-a.local execute paams.review.tasks.scan_lease_expiry` | Có thể truyền tham số, ví dụ `--kwargs "{'today': '2026-03-15'}"` nếu hàm nhận `today` (08 mục 7) [CẦN KIỂM cú pháp `--kwargs`] |
| Kích sự kiện scheduler (S4) | `bench --site xa-a.local trigger-scheduler-event daily` | Chạy đủ các job `daily` trong `hooks.py` [CẦN KIỂM tồn tại ở v15]. Scheduler phải bật: `bench --site xa-a.local scheduler enable` [CẦN KIỂM] |
| Quan sát job (S4, S5) | `bench doctor` · `bench --site xa-a.local console` | `doctor` có trong ảnh (Check workers and queues) [HÌNH]. Console để thử hàm trong shell [DOC] |
| Test (S1 trở đi, CI) | `bench --site xa-a.local run-tests --app paams` | Dùng cho `test_lease_scan.py` v.v. Chạy test cần bật `allow_tests` trong cấu hình [CẦN KIỂM]. Test của ERPNext Assets: `run-tests --module ...` (tên module [CẦN KIỂM], theo 08 mục 3) |
| Dữ liệu mẫu (S7) | `bench --site xa-a.local execute paams.demo.seed.run` | Theo 08 mục 10 |
| Backup (S7, trước mọi nâng cấp) | `bench --site xa-a.local backup --with-files` | Ảnh: nhóm 5 [HÌNH]. Trên PostgreSQL bench dùng `pg_dump` bên trong [CẦN KIỂM]. Tệp nằm ở `sites/<site>/private/backups/` (không phải `backups/` như ảnh, xem thẻ 03) |
| Restore (S7, diễn tập) | `bench --site xa-a.local restore <file.sql.gz> --with-public-files ... --with-private-files ...` | Phải diễn tập thật ít nhất một lần (08 mục 10, bước 7.3). Hành vi trên PostgreSQL: [CẦN KIỂM] |
| Nâng cấp (sau S7, bảo trì) | `backup` → cập nhật mã (`bench update` ở dev, build image mới ở Compose) → `bench --site <site> migrate` | Thứ tự bắt buộc: backup trước, migrate sau. Chi tiết dev khác production ở mục 5 |

**Việc dễ nhầm trong PAAMS.** Trigger chặn `UPDATE/DELETE` trên bảng nhật ký (08, 6.7) có thể làm `migrate` hoặc `drop-site` lỗi. Phải thử lệnh bench sau khi tạo trigger [CẦN KIỂM] (đã nêu ở rủi ro của 08 mục 12).

## 5. Chỗ ảnh gốc đơn giản hóa; bench trên dev so với Docker Compose trên production

### 5.1. Ảnh gốc đơn giản hóa

| Ảnh vẽ | Thực tế và hệ quả với PAAMS |
|---|---|
| Ô tài nguyên ghi `MariaDB` | Bench hỗ trợ cả PostgreSQL (`--db-type postgres`). Với ERPNext v15, PostgreSQL chưa được hỗ trợ chính thức [NG] (xem tài liệu 07 mục 4.3). Nhóm 3 của ảnh chạy trên PostgreSQL là điều Sprint 0 phải chứng minh |
| Nhóm 5 có lệnh `bench mariadb` | Với PostgreSQL dùng lệnh tương đương `postgres` [CẦN KIỂM] hoặc `psql` trực tiếp |
| Không có `bench init`, `bench update` | Hai lệnh dùng thường nhất ở dev (thẻ 03 mục 3) |
| Không có `run-tests`, `execute`, `scheduler`, `trigger-scheduler-event`, `export-fixtures` | Đây là các lệnh PAAMS dùng nhiều nhất cho kiểm thử và demo |
| `backups/` là thư mục riêng | Mặc định `sites/<site>/private/backups/` |
| `bench setup production` nằm trong vòng đời | Chỉ đúng khi bench chạy trực tiếp trên host. PAAMS chạy Compose nên không dùng |
| Ảnh không vẽ tiến trình Redis, worker, scheduler, socketio | Nhóm Runtime chỉ nói nginx và supervisor. Thực tế Frappe còn cần worker, scheduler, Redis, Socket.IO. Trong PAAMS các tiến trình này là các container riêng (Hình 7) |

### 5.2. Dev và Compose: lệnh nào còn dùng, chạy ở đâu

Nguyên tắc [SL]: dev dùng bench như trình điều khiển. Production Compose thì **image chứa mã và bench**, container chạy từng tiến trình; lệnh bench quản trị chạy bằng `docker compose exec` hoặc container chạy một lần.

| Lệnh | Dev (máy nhóm) | Production (Compose, Hình 7) |
|---|---|---|
| `bench init`, `get-app`, `new-app` | Dùng | Chuyển vào bước **build image** (cài app theo danh sách app, ví dụ `apps.json` của frappe_docker) [CẦN KIỂM cách dùng] |
| `bench new-site` | Dùng | Một lần, chạy trong container backend hoặc container tạo site; kết nối tới container `postgres` [CẦN KIỂM] |
| `install-app`, `migrate` | Dùng | Chạy một lần mỗi lần deploy, ở container backend (`docker compose exec`) hoặc container tạm cùng image |
| `bench start` | Dùng (honcho đọc Procfile) | **Không dùng**. Mỗi tiến trình là một service Compose: backend (Gunicorn :8000), socketio (:9000), scheduler, worker, redis, nginx |
| `setup nginx`, `setup supervisor`, `setup production` | Không dùng | **Không dùng**. NGINX là container riêng. Compose (`restart: always`) thay supervisor |
| `bench build` | Dùng khi sửa JS/CSS | Chạy lúc build image; không build tại runtime |
| `bench update` | Dùng ở dev | **Không dùng** trên production. Thay bằng build image mới, rồi `migrate` |
| `backup`, `restore`, `console`, `doctor` | Dùng | Dùng, chạy ở container backend. Backup nhớ lưu ra ngoài container (volume hoặc Object Storage) |
| `run-tests` | Dùng, trong CI | Không chạy trên production (cần `allow_tests`, có thể xóa dữ liệu) [SL] |
| `execute`, `trigger-scheduler-event` | Dùng | Chỉ dùng chẩn đoán; phải có người duyệt trên production [SL] |

Hệ quả cho nhóm: ở S0 nên dựng cả hai đường (bench dev và Compose) và ghi lại cùng một chuỗi lệnh để so sánh. Frappe cho phép chạy bench trong Docker, nhưng chi tiết image và cấu hình là của dự án frappe_docker [TECH], cần đọc trước khi cam kết [CẦN KIỂM].

## 6. Quyết định vận hành cho PAAMS

### QĐ-10.1. Mỗi xã một site, đặt trong stack nào

| Mục | Nội dung |
|---|---|
| Vấn đề | Mỗi xã một site, một DB (đặc tả chung). Một bench chứa được nhiều site. Có nên chạy nhiều xã trong cùng một stack? |
| Lựa chọn | Demo: **một site `xa-a`** trên một stack. Triển khai nhiều xã: **một stack Compose cho mỗi VPC xã**, mỗi stack một site. Chỉ gộp nhiều site vào một bench khi cùng VPC và cùng đơn vị vận hành |
| Phương án khác | (A) Một bench nhiều site, chọn site theo tên miền (`dns_multitenant`, ảnh nhóm 2) [HÌNH]. (B) Một stack mỗi xã (chọn) |
| Đánh đổi | A: ít container, nâng cấp một lần cho mọi xã; nhưng chung mã, chung worker, một lần nâng cấp hỏng ảnh hưởng mọi xã. B: cô lập tốt, khớp "VPC xã A" ở Hình 7; chi phí vận hành tăng theo số xã, cần tự động hóa `new-site` và nâng cấp [SL] |
| Khi nào đổi | Số xã nhiều và cùng một hạ tầng: chuyển sang A cho các xã đó. Cần kiểm tra cách chọn site theo tên miền trên v15 [CẦN KIỂM] |

### QĐ-10.2. Backup PostgreSQL: `bench backup`, `pg_dump`/WAL, hay cả hai

| Mục | Nội dung |
|---|---|
| Vấn đề | Cần khôi phục khi hỏng đĩa, xóa nhầm, hoặc nâng cấp lỗi. Tài liệu 07 chọn `pg_dump` + WAL archive; ảnh bench có `bench backup` |
| Lựa chọn | **Dùng cả hai, mỗi cái cho một việc**. `bench --site <site> backup --with-files`: bản chụp logic từng site, chạy **trước mỗi `migrate`/nâng cấp**. `pg_dump` hằng ngày + WAL archive ra Object Storage: khôi phục theo thời điểm (PITR) cho sự cố hạ tầng [TECH] |
| Phương án khác | (A) Chỉ `bench backup`: dễ, nhưng không khôi phục theo thời điểm, và mất dữ liệu tối đa bằng khoảng cách giữa hai lần chạy. (B) Chỉ `pg_dump`/WAL: mạnh về RPO, nhưng không kèm tệp đính kèm của site và không biết cấu trúc site của Frappe |
| Đánh đổi | Hai quy trình để vận hành và để diễn tập. Bù lại mỗi quy trình trả lời một loại sự cố khác nhau. Tệp lưu ở Object Storage đã có bản sao riêng, không phụ thuộc `--with-files` [SL] |
| Điều kiện đúng | Có diễn tập khôi phục (08, 7.3). Việc `bench backup` và `restore` chạy tốt trên PostgreSQL phải kiểm ở S0 [CẦN KIỂM]. Backup cũng phải mã hóa (tài liệu 07 mục 6) |

### QĐ-10.3. Deploy production: build image rồi migrate, không dùng `bench update`

| Mục | Nội dung |
|---|---|
| Vấn đề | Nâng cấp mã `paams` mà không phá hệ thống đang chạy |
| Lựa chọn | Quy trình cố định: (1) CI build image mới (mã đã gắn); (2) `bench backup` từng site; (3) khởi động container mới; (4) `bench --site <site> migrate`; (5) kiểm thử nhanh bằng `bench doctor` và một lần gọi `/api/method/ping`; (6) nếu hỏng, `restore` bản backup và chạy lại image cũ |
| Phương án khác | `bench update` trực tiếp trên VM (đúng với bench trên host, nhưng sửa mã tại chỗ khó lặp lại); Kubernetes (chưa cần, tài liệu 07 mục 4.2) |
| Đánh đổi | Được: bản deploy lặp lại được, quay lui bằng image cũ. Mất: cần xây pipeline image; migration (DDL) không tự hoàn tác, nên quay lui cần restore |
| Khi nào đổi | Nhiều xã, nhiều stack: cần công cụ điều phối (script hoặc Frappe Cloud, xem thẻ vì sao 03) |

### QĐ-10.4. Demo job rà soát bằng lệnh tay, không đợi Scheduler

| Mục | Nội dung |
|---|---|
| Vấn đề | Scheduler chạy hằng ngày, không thể đợi trong buổi demo 10 phút |
| Lựa chọn | Dùng `bench --site xa-a.local execute paams.review.tasks.scan_lease_expiry` với ngày giả lập (08, kịch bản bước 4–6). Hàm nhận tham số `today` thay vì làm giả đồng hồ hệ thống [SL] |
| Phương án khác | `trigger-scheduler-event daily` (chạy mọi job daily, khó giả ngày); đợi thật (không khả thi) |
| Đánh đổi | `execute` bỏ qua Scheduler và hàng đợi, nên không chứng minh Scheduler hoạt động. Vì vậy cần thêm một lần chạy thật qua `scheduler enable` và `bench doctor` để chứng minh đường tự động [SL] |

## 7. Câu hỏi phản biện

**1. Vì sao PAAMS chạy Docker Compose mà vẫn phải học bench?**
<details><summary>Gợi ý đáp án</summary>

Bên trong container vẫn là bench: image chứa thư mục bench, và `new-site`, `install-app`, `migrate`, `backup`, `restore`, `execute` chạy ở đó. Compose chỉ thay nhóm Runtime (nginx, supervisor, `bench start`) bằng các service. Bench vẫn là control plane cho mã, site, schema và backup [SL].
</details>

**2. Sprint 0 chạy `new-site --db-type postgres` thành công thì đã chứng minh PostgreSQL ổn chưa?**
<details><summary>Gợi ý đáp án</summary>

Chưa. `new-site` chỉ cho thấy lõi Frappe tạo được lược đồ. Phải `install-app erpnext`, chạy luồng Asset, Asset Movement, Asset Maintenance và `run-tests` của module Assets (08 mục 3, bước 0.3–0.5). Lỗi thường nằm ở SQL của từng module [NG, CẦN KIỂM].
</details>

**3. Vì sao dùng cả `bench backup` lẫn `pg_dump`/WAL, không chọn một?**
<details><summary>Gợi ý đáp án</summary>

Hai công cụ trả lời hai sự cố khác nhau. `bench backup` là bản chụp logic từng site, rẻ, dùng trước `migrate`. WAL cho phép khôi phục đến một thời điểm sát sự cố (RPO nhỏ), là thứ `bench backup` không làm được. Đánh đổi là hai quy trình cần diễn tập (QĐ-10.2).
</details>

**4. `uninstall-app paams` trên site một xã rồi `remove-app paams` thì xảy ra gì với xã khác?**
<details><summary>Gợi ý đáp án</summary>

`uninstall-app` chỉ xóa DocType và dữ liệu app trên **site đó**. `remove-app` xóa mã khỏi bench: các site xã khác còn cài `paams` sẽ mất mã và lỗi. Thứ tự đúng khi bỏ hẳn: gỡ trên mọi site rồi mới `remove-app`, và luôn backup trước (thẻ 03 mục 2.4).
</details>

**5. Dùng `bench execute` để demo job rà soát có chứng minh được tính năng tự động (★) không?**
<details><summary>Gợi ý đáp án</summary>

Không đủ. `execute` chỉ chứng minh logic của hàm. Tính tự động phụ thuộc Scheduler, Redis và worker. Cần thêm bằng chứng: bật scheduler, quan sát bằng `bench doctor`, và một lần job chạy thật theo lịch, có bản ghi PAAMS Review Task và heartbeat (tài liệu 07 mục 8, dòng Scheduler ngừng) [SL].
</details>

## Nguồn

- [HÌNH] `docs/architect/BenchCLI.png`: 5 nhóm lệnh, cú pháp, ngữ cảnh site, vòng đời 6 bước.
- `knowledge/the/03-bench-cli.md`, `knowledge/the-vi-sao/03-bench-cli.md`: nền tảng về bench; phần khác biệt ảnh và thực tế.
- `docs/paams/_dac-ta-chung.md` mục 4; `docs/paams/07-kien-truc-he-thong.md` (Hình 7, mục 4.3, 8); `docs/paams/08-ke-hoach-trien-khai.md` (S0, S1, S4, S7, rủi ro).
- [DOC] docs.frappe.io/framework (bench CLI, hooks, scheduler). Tên và tùy chọn lệnh cần kiểm bằng `bench --help` và `bench <lệnh> --help` trên bench version-15 (rule 01 mục 5).
- [TECH] github.com/frappe/frappe_docker (chạy Frappe bằng Docker; chi tiết [CẦN KIỂM]); github.com/pgvector/pgvector.
- [NG] discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 [CẦN KIỂM trên docs chính thức].
