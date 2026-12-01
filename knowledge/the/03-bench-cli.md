# Thẻ 03 – Bench CLI

> Quy ước nhãn: `[DOC]` tài liệu chính thức; `[HÌNH]` đọc từ [docs/architect/BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png); `[SL]` suy luận; `[CẦN KIỂM]` phải kiểm lại. Phiên bản mặc định: version-15.

## 1. Tổng quan chủ đề

Mục tiêu: hiểu bench là **control plane**, nhớ 5 nhóm lệnh và **tài nguyên** mỗi nhóm tác động, làm được vòng đời chuẩn từ cài đặt đến backup.

```mermaid
flowchart LR
    R(("bench CLI"))
    R --> S["Cú pháp<br/>bench --site X lệnh"]
    R --> C["Ngữ cảnh<br/>sites/currentsite.txt"]
    R --> G1["1 Apps: apps/"]
    R --> G2["2 Sites: sites/"]
    R --> G3["3 Schema Migration: MariaDB"]
    R --> G4["4 Runtime: nginx, supervisor"]
    R --> G5["5 Operations: backups/"]
    R --> V["Vòng đời chuẩn 6 bước"]
```
*Hình T03.1. Sơ đồ tư duy bench CLI.*
*Nguồn: Tổng hợp từ sơ đồ [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) [HÌNH].*

![Sơ đồ Bench CLI](../../docs/architect/BenchCLI.png)

*Sơ đồ gốc: [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png).*

---

## 2. Các thẻ khái niệm

### 2.1. Bench là gì

- **Định nghĩa:** công cụ dòng lệnh viết bằng Python (gói `frappe-bench`) để tạo và quản lý môi trường Frappe: app, site, cấu hình, tiến trình, backup. `[DOC]`
- **Hai nghĩa của "bench":** (1) chương trình CLI; (2) thư mục làm việc `frappe-bench/` do `bench init` tạo.
- **Vì sao tồn tại:** cài Frappe cần phối hợp Python venv, Node, MariaDB, Redis, Nginx, Supervisor. Làm tay dễ sai. Bench gói các bước thành lệnh lặp lại được. `[SL]`
- **Liên hệ HTTT:** thành phần **quy trình** vận hành; tự động hóa quản trị hệ thống.
- **Bẫy hay gặp:** gọi bench là web server. Bench không phục vụ request; nó sinh cấu hình và khởi động tiến trình.

### 2.2. Cấu trúc thư mục bench

```mermaid
flowchart LR
    B["frappe-bench/"] --> A["apps/<br/>mã nguồn app, mỗi app một repo Git"]
    B --> S["sites/"]
    S --> S1["apps.txt: danh sách app trong bench"]
    S --> S2["common_site_config.json"]
    S --> S3["currentsite.txt: site mặc định"]
    S --> S4["assets/: JS, CSS đã build"]
    S --> S5["site1.local/"]
    S5 --> S51["site_config.json"]
    S5 --> S52["public/files, private/files"]
    S5 --> S53["private/backups"]
    B --> E["env/: Python virtualenv"]
    B --> C["config/: nginx.conf, supervisor.conf, redis_*.conf"]
    B --> L["logs/"]
    B --> P["Procfile"]
```
*Hình T03.2. Cấu trúc thư mục frappe-bench.*
*Nguồn: [DOC].*

- **Áp dụng:** khi lỗi, đọc `logs/` (ví dụ `logs/web.error.log`, `logs/worker.error.log`).
- **Bẫy hay gặp:** sơ đồ [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) ghi `backups/` như thư mục riêng. Thực tế backup mặc định nằm trong `sites/<site>/private/backups/`. `[HÌNH]` `[DOC]`

### 2.3. Cú pháp và ngữ cảnh site

- **Cú pháp:** `bench [--site <site>] <command>`. Ví dụ `bench --site site1.local migrate`. `[HÌNH]`
- **Ngữ cảnh:** lệnh cấp site mà không có `--site` thì dùng site trong `sites/currentsite.txt`. Đặt bằng `bench use <site>`.
- **Hai loại lệnh:**
  - Cấp bench (không cần site): `get-app`, `remove-app`, `build`, `start`, `setup ...`, `update`.
  - Cấp site (cần site): `install-app`, `uninstall-app`, `migrate`, `backup`, `restore`, `console`, `mariadb`.
- **Bẫy hay gặp:** chạy `bench migrate` khi quên `--site` và quên đã `bench use` site nào → migrate nhầm site.

### 2.4. Nhóm 1 – Apps (tác động `apps/`)

| Lệnh | Việc |
|---|---|
| `bench new-app <app>` | Sinh khung app mới |
| `bench get-app <url hoặc tên> [--branch]` | Clone app từ Git vào `apps/`, cài Python package |
| `bench --site <s> install-app <app>` | Cài app lên site: tạo bảng, chạy hook cài đặt |
| `bench --site <s> uninstall-app <app>` | Gỡ app khỏi site: **xóa DocType và dữ liệu** của app trên site đó |
| `bench remove-app <app>` | Xóa app khỏi bench (thư mục `apps/`) |

- **Phân biệt quan trọng:** `uninstall-app` tác động **site** (dữ liệu). `remove-app` tác động **bench** (mã). Thứ tự đúng khi bỏ hẳn một app: `uninstall-app` trên mọi site, rồi mới `remove-app`.
- **Áp dụng:**
  ```bash
  bench new-app thu_vien
  bench --site site1.local install-app thu_vien
  ```
- **Bẫy hay gặp:** `uninstall-app` không hoàn tác được nếu không có backup. Luôn `bench --site <s> backup` trước.

### 2.5. Nhóm 2 – Sites (tác động `sites/`)

| Lệnh | Việc |
|---|---|
| `bench new-site <site>` | Tạo thư mục site, tạo database, cài app `frappe`, tạo user Administrator |
| `bench drop-site <site>` | Xóa database site; thư mục site chuyển vào `archived_sites/` |
| `bench use <site>` | Đặt site mặc định |
| `bench config dns_multitenant on` | Bật chọn site theo tên miền |
| `bench --site <s> add-to-hosts` | Thêm tên site vào `/etc/hosts` (dev) |

- **Áp dụng:**
  ```bash
  bench new-site site1.local --admin-password admin
  bench --site site1.local add-to-hosts
  ```

### 2.6. Nhóm 3 – Schema Migration (tác động MariaDB)

| Lệnh / file | Việc |
|---|---|
| `bench --site <s> migrate` | Đồng bộ DocType JSON xuống database, chạy patch, xóa cache |
| `bench --site <s> reload-doc <module> doctype <doctype>` | Nạp lại một DocType |
| `bench --site <s> run-patch <patch>` | Chạy một patch dữ liệu |
| `bench --site <s> clear-cache` | Xóa cache Redis của site |
| `patches.txt` | Danh sách patch theo thứ tự, mỗi app một file |

- **`bench migrate` làm gì (version-15):** `[DOC]` `[CẦN KIỂM]` chi tiết thứ tự
  1. Chạy patch nhóm `[pre_model_sync]` trong `patches.txt`.
  2. Đồng bộ mọi DocType JSON → `CREATE/ALTER TABLE`.
  3. Chạy patch nhóm `[post_model_sync]`.
  4. Đồng bộ fixtures, dashboard, workspace; xóa cache.
- **Patch:** hàm `execute()` chạy **một lần** cho mỗi site; Frappe ghi vào bảng `tabPatch Log` để không chạy lại.
- **Áp dụng:** thêm field `so_trang` cho DocType "Sach" trong mã app → chạy `bench --site site1.local migrate` → cột mới có trong `tabSach`.
- **Liên hệ HTTT:** quản lý thay đổi lược đồ (schema evolution), DDL.
- **Bẫy hay gặp:** `migrate` thêm cột nhưng **không xóa** cột của field đã bỏ khỏi JSON (giữ dữ liệu). Muốn xóa phải chạy riêng (`bench --site <s> trim-tables`). `[CẦN KIỂM]`

### 2.7. Nhóm 4 – Runtime (tác động nginx, supervisor)

| Lệnh | Việc |
|---|---|
| `bench start` | Chạy mọi tiến trình trong `Procfile` (dev) |
| `bench build [--app <app>]` | Build JS/CSS vào `sites/assets` |
| `bench setup nginx` | Sinh `config/nginx.conf` |
| `bench setup supervisor` | Sinh `config/supervisor.conf` |
| `bench setup production <user>` | Sinh và kích hoạt cả nginx + supervisor (cần sudo) |
| `bench restart` | Khởi động lại tiến trình production |

- **Dev và production:**

| | Dev | Production |
|---|---|---|
| Khởi động | `bench start` (honcho đọc Procfile) | Supervisor/systemd tự chạy, tự khởi động lại |
| Web server | Werkzeug, tự reload | Gunicorn nhiều worker sau Nginx |
| File tĩnh | Python phục vụ | Nginx phục vụ |
| Khi tắt terminal | Mọi thứ dừng | Vẫn chạy |

- **Vì sao production không dùng `bench start`:** không tự khởi động lại khi lỗi, phụ thuộc terminal, web server dev không chịu tải. `[SL]`

### 2.8. Nhóm 5 – Operations (tác động backup, shell)

| Lệnh | Việc |
|---|---|
| `bench --site <s> backup [--with-files]` | Dump database (`.sql.gz`) và file đính kèm |
| `bench --site <s> restore <file.sql.gz> [--with-public-files ... --with-private-files ...]` | Khôi phục site |
| `bench --site <s> console` | Python shell (IPython) đã kết nối site |
| `bench --site <s> mariadb` | Shell MariaDB của database site |
| `bench doctor` | Kiểm tra scheduler, worker, hàng đợi |

- **Áp dụng:**
  ```bash
  bench --site site1.local backup --with-files
  bench --site site1.local console
  >>> frappe.get_all("User", fields=["name", "enabled"])
  ```
- **Liên hệ HTTT:** an toàn dữ liệu, sao lưu và phục hồi (backup/recovery).

### 2.9. Vòng đời chuẩn

```mermaid
flowchart LR
    A["bench get-app<br/>lấy mã"] --> B["bench new-site<br/>tạo site + DB"]
    B --> C["bench install-app<br/>cài app lên site"]
    C --> D["bench migrate<br/>đồng bộ schema, patch"]
    D --> E["bench setup production<br/>nginx + supervisor"]
    E --> F["bench backup<br/>bảo vệ dữ liệu"]
```
*Hình T03.3. Vòng đời chuẩn của lệnh bench.*
*Nguồn: Sơ đồ [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png), khối Typical lifecycle [HÌNH].*

- **Lệnh gộp:** `bench update` = pull mã các app + cài requirements + build + migrate cho mọi site. `[DOC]` Nên `backup` trước `update`.

---

## 3. Chỗ sơ đồ BenchCLI.png đơn giản hóa

| Sơ đồ vẽ | Thực tế |
|---|---|
| `backups/` là thư mục riêng | Mặc định `sites/<site>/private/backups/` |
| Vòng đời: get-app → new-site | Thứ tự này đổi được: new-site trước, get-app sau đều đúng |
| `bench start`: "Run the dev stack" | Đúng, chỉ dành cho dev |
| Thiếu `bench init`, `bench update` | Đây là hai lệnh dùng thường xuyên nhất |

---

## 4. Bài thực hành (Ubuntu 22.04 hoặc macOS)

```bash
# 0. Cài prerequisites: Python 3.10+, Node 18+, yarn, MariaDB 10.6+, Redis, wkhtmltopdf  [CẦN KIỂM theo docs version-15]
pip install frappe-bench            # hoặc: pipx install frappe-bench

# 1. Khởi tạo bench
bench init frappe-bench --frappe-branch version-15
cd frappe-bench

# 2. Tạo site
bench new-site site1.local --admin-password admin
bench use site1.local

# 3. Tạo app riêng và cài
bench new-app thu_vien
bench --site site1.local install-app thu_vien

# 4. Chạy dev
bench start            # mở http://site1.local:8000 (sau add-to-hosts) hoặc http://localhost:8000

# 5. Backup và xem file
bench --site site1.local backup --with-files
ls sites/site1.local/private/backups/
```

---

## 5. Câu hỏi tự kiểm tra

1. 5 nhóm lệnh bench và tài nguyên mỗi nhóm tác động?
   <details><summary>Gợi ý</summary>Apps → apps/; Sites → sites/; Schema Migration → MariaDB; Runtime → nginx, supervisor; Operations → backups.</details>
2. `uninstall-app` khác `remove-app`?
   <details><summary>Gợi ý</summary>uninstall-app gỡ khỏi site, xóa dữ liệu app trên site. remove-app xóa mã khỏi bench. Phải uninstall trên mọi site trước.</details>
3. Sửa `doctype.json` nhưng database chưa đổi. Thiếu gì?
   <details><summary>Gợi ý</summary>Chưa chạy `bench --site <s> migrate` (hoặc reload-doc).</details>
4. Vì sao production không dùng `bench start`?
   <details><summary>Gợi ý</summary>Không tự khởi động lại, phụ thuộc terminal, web server dev không chịu tải; production dùng Supervisor + Gunicorn + Nginx.</details>
5. Patch chạy mấy lần? Frappe nhớ bằng cách nào?
   <details><summary>Gợi ý</summary>Một lần mỗi site; ghi vào Patch Log.</details>
