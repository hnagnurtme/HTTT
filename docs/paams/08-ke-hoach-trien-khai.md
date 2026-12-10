# Kế hoạch triển khai PAAMS trên Frappe/ERPNext + PostgreSQL

> Nhãn: `[DOC]` tài liệu/mã nguồn Frappe-ERPNext · `[TECH]` công nghệ khác · `[SL]` suy luận · `[CẦN KIỂM]` chưa xác minh.
> Phiên bản mục tiêu: Frappe/ERPNext version-15, PostgreSQL 16 + pgvector.
> Căn cứ: [require/README.md](../../require/README.md) (đề bài, nguồn chân lý), [_dac-ta-chung.md](_dac-ta-chung.md) (quyết định chung), ảnh và tài liệu 01–07.

## 1. Mục tiêu và tiêu chí hoàn thành

Mục tiêu: một bản demo chạy được, chứng minh ba chức năng cốt lõi ★ của đề bài và phần AI Agent, trên dữ liệu mẫu của một xã.

| Mã | Tiêu chí hoàn thành (Definition of Done của dự án) | Đo bằng |
|---|---|---|
| DoD-1 | Quản lý được thửa đất, hợp đồng thuê, công trình, thiết bị, kế hoạch bảo trì của 1 xã trên giao diện | Kịch bản demo mục 9, bước 1–4 |
| DoD-2 | D1.4: job hằng ngày sinh đúng việc rà soát ở mốc 90/60/30/quá hạn, mỗi mốc chỉ một việc, quá hạn báo lãnh đạo và nhắc lại mỗi tuần | Test tự động `test_lease_scan.py` |
| DoD-3 | D2.4: cảnh báo ≤ 15 ngày và trễ hạn; dời lịch thì cảnh báo lại theo ngày mới | Test `test_maintenance_scan.py` |
| DoD-4 | D3.1: đúng ngày cấu hình tự lập một đợt rà soát/kỳ, gom đủ đất + công trình + thiết bị, nhắc cán bộ địa chính | Test `test_inventory_campaign.py` |
| DoD-5 | D3.2: mỗi cán bộ nhận một bản nhắc do AI soạn; AI lỗi hoặc quá thời gian thì vẫn nhận bản nhắc theo mẫu | Test `test_ai_digest_fallback.py` |
| DoD-6 | AI không đổi được trạng thái hợp đồng, hồ sơ, tài sản | Test quyền: user `paams-ai` chỉ có quyền đọc + tạo `PAAMS AI Digest` |
| DoD-7 | Dữ liệu cá nhân không ra khỏi VPC ở dạng rõ | Log AI Gateway: payload gửi LLM không chứa họ tên, CCCD, SĐT trong dữ liệu mẫu |
| DoD-8 | Toàn bộ chạy trên PostgreSQL 16 + pgvector bằng Docker Compose | `docker compose up` trên máy sạch, smoke test xanh |

## 2. Tổng quan lộ trình

Tổng 8 sprint × 1 tuần (nhóm 4–5 sinh viên). Sprint 0 là cổng quyết định kỹ thuật vì rủi ro PostgreSQL.

```mermaid
flowchart LR
    S0["S0<br/>Spike PostgreSQL<br/>+ khung dự án"] --> G{"Cổng<br/>ERPNext Assets<br/>chạy trên Postgres?"}
    G -->|"Đạt"| S1["S1<br/>Nền tảng app paams"]
    G -->|"Không đạt"| FB["Phương án dự phòng<br/>MariaDB cho ERP<br/>+ Postgres chỉ cho vector"]
    FB --> S1
    S1 --> S2["S2<br/>D1 hồ sơ đất<br/>+ hợp đồng"]
    S1 --> S3["S3<br/>D2 tài sản<br/>+ bảo trì"]
    S2 --> S4["S4<br/>Bộ máy rà soát<br/>D1.4 · D2.4 · D3.1"]
    S3 --> S4
    S4 --> S5["S5<br/>AI Agent<br/>+ AI Gateway"]
    S4 --> S6["S6<br/>Hộp thư, tài liệu,<br/>dashboard, audit"]
    S5 --> S7["S7<br/>Hardening, dữ liệu mẫu,<br/>demo, D3.7 nếu kịp"]
    S6 --> S7
```
*Hình 8.1. Lộ trình 8 sprint và cổng quyết định sau Sprint 0.*
*Nguồn: tổng hợp từ _dac-ta-chung.md mục 4 [SL].*

| Sprint | Trọng tâm | Kết quả bàn giao | Phụ thuộc |
|---|---|---|---|
| S0 | Spike PostgreSQL, dựng môi trường | Báo cáo spike, `docker-compose.yml`, quyết định cổng | — |
| S1 | Nền tảng app `paams` | App, Role, Location, PAAMS Settings, PAAMS Review Task | S0 |
| S2 | D1.1–D1.3 | Thửa đất, biến động, hợp đồng + Workflow + tiền thuê | S1 |
| S3 | D2.1–D2.3 | Asset tùy biến, đánh giá xuống cấp, QR, bảo trì | S1 |
| S4 | D1.4, D2.4, D3.1 | 3 job rà soát, test chống trùng | S2, S3 |
| S5 | D3.2 | AI Worker, AI Gateway, bản nhắc, fallback | S4 |
| S6 | D3.3–D3.6 | Hộp thư, tài liệu số, dashboard lãnh đạo, audit | S4 |
| S7 | Hoàn thiện | Dữ liệu mẫu, kịch bản demo, slide, D3.7 (mở rộng) | S5, S6 |

S2 và S3 chạy song song (2 cặp dev). S5 và S6 chạy song song.

## 3. Sprint 0 – Spike PostgreSQL và khung dự án

**Mục tiêu:** trả lời bằng thực nghiệm câu hỏi "ERPNext v15 module Assets có chạy trên PostgreSQL không".

| # | Việc | Chi tiết | Kết quả |
|---|---|---|---|
| 0.1 | Dựng bench dev | `bench init --frappe-branch version-15 paams-bench`; cài PostgreSQL 16 + pgvector bằng image `pgvector/pgvector:pg16` [TECH] | Bench chạy |
| 0.2 | Tạo site Postgres | `bench new-site xa-a.local --db-type postgres` [CẦN KIỂM cờ và cấu hình `root_login` v15] | Site đăng nhập được |
| 0.3 | Cài ERPNext | `bench get-app --branch version-15 erpnext` rồi `bench --site xa-a.local install-app erpnext` | Ghi lại lỗi nếu có |
| 0.4 | Chạy luồng Assets | Tạo Company, Item `is_fixed_asset`, Asset Category, Location, Asset `is_existing_asset=1`, submit; Asset Movement; Asset Maintenance + Log | Bảng kết quả từng bước |
| 0.5 | Chạy test có sẵn | `bench --site xa-a.local run-tests --module erpnext.assets.doctype.asset.test_asset` [CẦN KIỂM tên module] | Số test pass/fail |
| 0.6 | Kiểm pgvector | `CREATE EXTENSION vector;` trên DB của site; tạo bảng thử có `vector(1024)` và chỉ mục HNSW | Truy vấn ANN chạy |
| 0.7 | Docker Compose khung | NGINX, backend, socketio, scheduler, worker, redis, postgres | `docker compose up` chạy |

**Cổng quyết định (cuối S0):**

| Kết quả spike | Quyết định |
|---|---|
| Bước 0.3–0.5 đạt, lỗi nhỏ vá được trong app `paams` | Giữ kiến trúc một PostgreSQL (ảnh 07) |
| Lỗi SQL ở Asset/Asset Movement/Asset Maintenance không vá được trong 3 ngày | Chuyển dự phòng: ERPNext trên MariaDB; PostgreSQL + pgvector chỉ chứa `paams_chunk` và log AI. Sửa ảnh 07, ghi lý do |

Dù chọn nhánh nào, mọi code của `paams` dùng `frappe.qb` hoặc `frappe.db.get_all`, **không viết SQL riêng của một DBMS**, trừ module vector [SL: để đổi DB không phải viết lại].

## 4. Sprint 1 – Nền tảng app `paams`

### 4.1. Cấu trúc app

```
apps/paams/paams/
  hooks.py                 scheduler_events, doc_events, fixtures
  paams/doctype/           DocType dùng chung (Settings, Review Task, Document, AI Digest)
  dat_cong_ich/doctype/    D1
  tai_san/doctype/         D2
  review/                  bộ máy rà soát: scan_lease_expiry, scan_maintenance_due, open_periodic_campaign, common.create_task
  ai/                      digest.py, gateway_client.py, prompts/, rag/ (mở rộng)
  report/                  Script Report cho lãnh đạo
  fixtures/                Role, Workflow, Custom Field, Print Format, Workspace
  tests/
```

`hooks.py` (khung):

```python
scheduler_events = {
    "daily": [
        "paams.review.tasks.scan_lease_expiry",       # D1.4
        "paams.review.tasks.scan_maintenance_due",    # D2.4
        "paams.review.tasks.open_periodic_campaign",  # D3.1
        # D1.5.8 (mở rộng): scan_cpi_milestone, scan_idle_land, scan_overdue_rent, scan_60_day_deadlines
    ],
    "cron": {"0 7 * * *": ["paams.ai.digest.enqueue_all"]},  # D3.2, 7h sáng
}
doc_events = {
    "PAAMS Land Lease": {"on_update_after_submit": "paams.review.hooks.close_tasks_if_lease_ended"},
    "Asset Maintenance Log": {"on_update": "paams.review.hooks.close_tasks_if_maintenance_done"},  # cũng đóng việc theo ngày cũ khi dời lịch
}
fixtures = ["Role", "Workflow", "Workflow State", "Custom Field", "Property Setter", "Print Format", "Workspace"]
```

### 4.2. Việc trong S1

| # | Việc | Kết quả kiểm nhận |
|---|---|---|
| 1.1 | `bench new-app paams`, đưa lên Git, CI chạy `bench run-tests --app paams` | Pipeline xanh |
| 1.2 | Role: `PAAMS Land Officer`, `PAAMS Asset Officer`, `PAAMS Leader`, `PAAMS Admin`, `PAAMS AI` (chỉ đọc + tạo digest) | Fixture xuất được |
| 1.3 | Cây `Location`: Xã A → Thôn 1..n | User Permission theo Location lọc đúng list view |
| 1.4 | **PAAMS Settings** (Single): `lease_levels` 90/60/30, `maintenance_due_days` 15, `campaign_period` Quý/Năm, `campaign_day` 15, `big_plan_threshold`, `ai_timeout_s` | Đổi tham số không cần deploy |
| 1.5 | **PAAMS Review Task**: `reference_doctype`, `reference_name` (Dynamic Link), `level`, `due_date`, `status` (Mở/Đang xử lý/Đã xong/Bỏ qua), `outcome`, `skip_reason`, `assigned_to`, `dedup_key` (unique) | Tạo trùng `dedup_key` bị chặn ở DB |
| 1.6 | Hàm dùng chung `review.common.create_task(...)`: tạo task nếu chưa có, `assign_to.add`, tạo Notification Log | Gọi 2 lần chỉ ra 1 task |

`dedup_key = f"{doctype}|{name}|{level}|{due_date}"`. Chứa `due_date` để đợt bảo trì bị dời lịch được cảnh báo lại (README D2.4.4).

## 5. Sprint 2 – D1 hồ sơ đất và hợp đồng

| # | Việc | Chức năng | Kiểm nhận |
|---|---|---|---|
| 2.1 | **PAAMS Land Parcel**: `so_to`, `so_thua`, `dien_tich`, `loai_dat`, `hien_trang` (Select: Đang cho thuê / Đất trống / Bị lấn chiếm / Sử dụng công cộng), `location`, `geolocation`; `track_changes=1`; unique (`so_to`, `so_thua`, `location`) | D1.1.1–D1.1.4 | Form, list, filter, tổng diện tích |
| 2.2 | **PAAMS Land Status Change** (submittable): `parcel`, `tu`, `den`, `ly_do` (bắt buộc), attach; `on_submit` cập nhật parcel | D1.2.1–D1.2.2 | Không đổi hiện trạng thửa trực tiếp được (field read-only trên parcel) |
| 2.3 | Script Report "Thống kê hiện trạng quỹ đất" | D1.2.3 | Số thửa, diện tích theo hiện trạng |
| 2.4 | **PAAMS Land Lease** (submittable): `parcel`, `nguoi_thue`, `cccd` (đánh dấu dữ liệu cá nhân), `ngay_bat_dau`, `ngay_ket_thuc`, `gia_thue`, `hop_dong_truoc`, child **PAAMS Rent Schedule** | D1.3.1, D1.3.3, D1.3.4, D1.3.7 | Validate ≤ `MAX_LEASE_YEARS` (10 năm, Đ.179 LĐĐ 2024); thửa đã có hợp đồng hiệu lực thì chặn; phải từ phiên đấu giá thành công hoặc văn bản chấp thuận không đấu giá |
| 2.5 | Workflow "Vòng đời hợp đồng": Dự thảo (0) → Chờ duyệt ký (0, Land Officer trình) → Hiệu lực (1, Leader duyệt ký) → Hết hạn (1), hoặc Chờ duyệt thanh lý (1) → Thanh lý (1, Leader duyệt) → Lưu trữ (1); Leader trả lại được: Chờ duyệt ký → Dự thảo, Chờ duyệt thanh lý → Hiệu lực | D1.3.2, D1.3.5, D1.3.6 | Hiệu lực thì thửa thành "Đang cho thuê"; Hết hạn/Thanh lý thì thửa về "Đất trống" |
| 2.6 | Print Format hợp đồng | D1.3 | In PDF |

**Lưu ý thiết kế:** mốc 90/60/30 không phải trạng thái hợp đồng. Không thêm state "Đang cảnh báo" vào Workflow (README mục 8).

## 6. Sprint 3 – D2 tài sản và bảo trì

| # | Việc | Chức năng | Kiểm nhận |
|---|---|---|---|
| 3.0 | Item mẫu `is_fixed_asset` cho mỗi Asset Category; quy ước `gross_purchase_amount` cho công trình có sẵn (giá trị sổ sách hoặc 0 nếu được) [CẦN KIỂM] | D2.1 | Tạo Asset `is_existing_asset=1` submit được |
| 3.1 | Asset Category: Nhà văn hóa, Trạm y tế, Trường mầm non, Trường tiểu học, Máy tính, Máy in, Máy chiếu, Bàn ghế, Âm thanh, Khác | D2.1, D2.2 | — |
| 3.2 | Custom Field trên `Asset`: `paams_loai` (Công trình/Thiết bị), `dien_tich_san`, `so_phong`, `nam_su_dung`, `muc_xuong_cap`, `serial_no` (unique), `nguoi_giu` | D2.1.1, D2.2.1 | Serial trùng bị chặn |
| 3.3 | **PAAMS Condition Assessment**: `asset`, `ngay`, `muc`, `ghi_chu`, ảnh; hook: "nghiêm trọng" mà chưa có Asset Maintenance → tạo gợi ý (Notification Log) | D2.1.3, D2.1.4 | Lịch sử theo thời gian |
| 3.4 | QR: method `paams.tai_san.qr.get_qr_svg(asset)`; Print Format tem 50×30 mm; route `/app/asset/<name>` | D2.2.3, D2.2.5 | Quét bằng điện thoại mở đúng hồ sơ |
| 3.5 | Asset Movement cho điều chuyển | D2.2.4 | Lịch sử bàn giao |
| 3.6 | Asset Maintenance + Team + Task (periodicity); Custom Field trên Asset Maintenance Log: `chi_phi`, `ly_do_doi_huy`, `ngay_du_kien_moi`, attach biên bản | D2.3.1, D2.3.3–D2.3.7 | Hoàn thành một đợt thì ERPNext tự tính `next_due_date` [DOC]; Log đã submit nên dời lịch = hủy + tạo lại hoặc Custom Field `allow_on_submit` [CẦN KIỂM] |
| 3.7 | Workflow duyệt kế hoạch lớn trên Asset Maintenance theo `big_plan_threshold` | D2.3.2 | Leader duyệt mới active |

## 7. Sprint 4 – Bộ máy rà soát (★)

Ba job dùng chung `create_task` và PAAMS Review Task. Mọi job **chỉ đọc** dữ liệu nghiệp vụ và **chỉ ghi** Review Task, Notification Log, Inventory Campaign.

```mermaid
flowchart TD
    Cron["Scheduler hằng ngày"] --> L["scan_lease_expiry"]
    Cron --> M["scan_maintenance_due"]
    Cron --> C["open_periodic_campaign"]
    L --> Lv{"Số ngày còn lại"}
    Lv -->|"≤90 · ≤60 · ≤30"| T["create_task(level)"]
    Lv -->|"< 0"| TE["create_task(qua_han)<br/>+ báo Leader"]
    M --> Mv{"Đợt chưa xong"}
    Mv -->|"≤15 ngày"| T
    Mv -->|"trễ hạn"| TE
    C --> Cv{"Hôm nay là ngày<br/>kích hoạt kỳ?"}
    Cv -->|"Có, kỳ chưa có đợt"| CC["Tạo Inventory Campaign<br/>gom đất + công trình + thiết bị"]
    CC --> T
    T --> DB[("PAAMS Review Task<br/>dedup_key unique")]
    TE --> DB
```
*Hình 8.2. Ba job rà soát cùng ghi vào một bảng việc rà soát có khóa chống trùng.*
*Nguồn: require/README.md D1.4, D2.4, D3.1; thiết kế [SL].*

| # | Việc | Chức năng | Test bắt buộc |
|---|---|---|---|
| 4.1 | `scan_lease_expiry`: hợp đồng state Hiệu lực; tính `days_left`; chọn mức cao nhất đạt; `create_task`; quá hạn còn mở thì `_remind_overdue_weekly` nhắc lại mỗi tuần ISO | D1.4.1–D1.4.4 | Chạy 3 lần cùng ngày ra 1 task; đi qua 90→60 ra task mới; quá hạn có Leader trong người nhận; sang tuần mới có đúng một thông báo nhắc lại cho mỗi người |
| 4.2 | Form xử lý task D1.4.5: `outcome` (Chuẩn bị thanh lý / Chuẩn bị đấu giá / Đã thu hồi / Đề xuất cho thuê tiếp) | D1.4.5 | Thiếu outcome không đóng được |
| 4.3 | Hook tự đóng task khi hợp đồng Thanh lý/Hết hạn | D1.4.6 | Task mở chuyển Đã xong, ghi "tự đóng" |
| 4.4 | `scan_maintenance_due`: Log chưa Completed/Cancelled; ≤ 15 ngày, trễ hạn | D2.4.1–D2.4.5 | Dời lịch → task theo ngày cũ tự chuyển Bỏ qua, lần quét sau tạo task theo ngày mới; hủy đợt → task tự đóng |
| 4.5 | **PAAMS Inventory Campaign** + child **PAAMS Inventory Item** (Dynamic Link Land Parcel/Asset; `ket_qua` Khớp/Sai lệch/Không tìm thấy; `qr_confirmed`) | D3.1.2–D3.1.5 | Unique (`ky`, `location`) |
| 4.6 | `open_periodic_campaign` + báo cáo đợt (tỷ lệ, sai lệch) | D3.1.1–D3.1.6 | Ngày 15/3 tạo đợt Q1; chạy lại không tạo thêm |
| 4.7 | Ràng buộc: job không có quyền ghi Land Lease, Asset | README D1.4 ràng buộc | Test: gọi `frappe.set_user("paams-ai")` rồi `save()` Land Lease phải lỗi PermissionError |

Test dùng `frappe.utils.data.getdate` giả lập ngày (`freezegun` hoặc truyền `today` vào hàm) [SL: truyền tham số đơn giản hơn].

## 8. Sprint 5 – AI Agent nhắc việc (D3.2) và AI Gateway

### 8.1. Luồng

```mermaid
sequenceDiagram
    participant S as Scheduler 7h
    participant Q as Redis queue long
    participant W as AI Worker
    participant DB as PostgreSQL
    participant G as AI Gateway
    participant L as LLM bên ngoài
    participant U as Cán bộ
    S->>Q: enqueue digest cho từng cán bộ có task mới
    Q->>W: nhận job
    W->>DB: đọc Review Task mới + hồ sơ liên quan (quyền của user paams-ai)
    W->>W: xếp ưu tiên bằng quy tắc (mức, quá hạn, mức xuống cấp)
    W->>G: dữ liệu đã tối giản
    G->>G: che họ tên, CCCD, SĐT, địa chỉ bằng token
    G->>L: prompt đã che
    alt trả lời trong ai_timeout_s
        L-->>G: bản nháp
        G-->>W: bỏ che token
    else lỗi hoặc quá thời gian
        W->>W: dùng Email Template cố định
    end
    W->>DB: lưu PAAMS AI Digest (nguồn: ai | template)
    W->>U: Notification Log + email
```
*Hình 8.3. AI soạn nội dung nhắc, việc nhắc không phụ thuộc AI.*
*Nguồn: require/README.md D3.2; thiết kế [SL].*

### 8.2. Việc

| # | Việc | Kiểm nhận |
|---|---|---|
| 5.1 | `ai.digest.enqueue_all`: gom task Mở theo `assigned_to`, `frappe.enqueue(queue="long")` | Mỗi cán bộ một job |
| 5.2 | Xếp ưu tiên bằng điểm quy tắc: quá hạn > khẩn cấp > cảnh báo > thông báo; cộng điểm nếu công trình "nghiêm trọng" | Thứ tự ổn định, giải thích được |
| 5.3 | AI Gateway (FastAPI nhỏ trong cùng Compose): che PII theo từ điển + regex (CCCD 12 số, SĐT), bảng token tạm trong bộ nhớ, log payload đã che | DoD-7 |
| 5.4 | Prompt có phiên bản (`ai/prompts/digest_v1.md`): đầu ra JSON `{tom_tat, viec:[{id, vi_sao_gap, nen_lam}]}`; validate schema; id phải thuộc danh sách đầu vào | LLM bịa id thì loại |
| 5.5 | Fallback mẫu cố định khi lỗi/timeout/JSON sai | DoD-5 |
| 5.6 | **PAAMS AI Digest**: user, ngày, nguồn (ai/template), model, prompt_version, nội dung, độ trễ | Truy vết được mọi bản nhắc |
| 5.7 | Quyền user `paams-ai`: Role `PAAMS AI` chỉ read trên DocType nghiệp vụ, create trên AI Digest | DoD-6 |

Chọn model: một LLM có API, hỗ trợ tiếng Việt tốt; cấu hình tên model trong PAAMS Settings, không hard-code [SL]. Chất lượng tiếng Việt cần thử trên 20 bản nhắc mẫu [CẦN KIỂM].

## 9. Sprint 6 – Hộp thư, tài liệu, lãnh đạo, quản trị

| # | Việc | Chức năng | Kiểm nhận |
|---|---|---|---|
| 6.1 | Workspace "Việc của tôi": shortcut list Review Task lọc `assigned_to = user`, Notification Log | D3.3.1–D3.3.5 | Từ thông báo mở đúng hồ sơ |
| 6.2 | **PAAMS Document** + child Dynamic Link; File `is_private=1` bắt buộc | D3.4.1, D3.4.2, D3.4.4 | Một tài liệu gắn nhiều hồ sơ; chưa đăng nhập không tải được |
| 6.3 | Lưu tệp ra Object Storage (S3 tương thích) | D3.4 | Tệp nằm đúng prefix `hop-dong/`, `hien-truong/`, `bien-ban/`, `xuat/` [CẦN KIỂM app cộng đồng hoặc tự viết hook `File`] |
| 6.4 | Job tuần kiểm toàn vẹn: SHA-256 hiện tại so với `content_hash` lúc tải lên | D3.4.3 | Sửa tệp trên storage thì có cảnh báo |
| 6.5 | Workspace lãnh đạo: Number Card, Dashboard Chart, 4 Script Report | D3.5.1–D3.5.4 | Lãnh đạo xem trong 1 màn hình |
| 6.6 | Phê duyệt bằng Workflow action (thanh lý hợp đồng, kế hoạch lớn, thanh lý thiết bị) | D3.5.5 | Leader duyệt từ list "Chờ duyệt" |
| 6.7 | Nhật ký không sửa/xóa: trigger PostgreSQL `BEFORE UPDATE OR DELETE` trên bảng `tabVersion` và bảng audit của `paams` → `RAISE EXCEPTION` | D3.6.5 | Kể cả Administrator xóa cũng lỗi [CẦN KIỂM ảnh hưởng tới `bench migrate`/xóa site] |
| 6.8 | Quản trị tài khoản, Role Profile theo vai trò, User Permission theo Location | D3.6.1–D3.6.4 | Ma trận README mục 6 khớp |

## 10. Sprint 7 – Hoàn thiện và demo

| # | Việc | Kiểm nhận |
|---|---|---|
| 7.1 | Script dữ liệu mẫu `paams/demo/seed.py`: 40 thửa, 25 hợp đồng (rải ngày hết hạn qua 4 mức), 4 công trình, 30 thiết bị, 6 kế hoạch bảo trì; họ tên giả | `bench --site ... execute paams.demo.seed.run` |
| 7.2 | Kiểm thử bảo mật cơ bản: quyền theo vai trò, file private, PII ở log Gateway | Checklist ký |
| 7.3 | Sao lưu: `pg_dump` hằng ngày + WAL archive lên Object Storage; diễn tập khôi phục một lần | Thời gian khôi phục ghi lại |
| 7.4 | D3.7 tra cứu hỏi đáp (chỉ khi S5, S6 xong): `paams_chunk(embedding vector(1024))`, HNSW, lọc theo quyền trước khi truy hồi, trích trang, từ chối khi không đủ căn cứ | 10 câu hỏi mẫu, 0 câu bịa |
| 7.5 | Slide pitching + kịch bản demo | Tổng duyệt 2 lần |

**Kịch bản demo (10 phút):**

1. Cán bộ địa chính mở hồ sơ thửa, xem lịch sử biến động (D1.1, D1.2).
2. Lập hợp đồng từ phiên đấu giá thành công, cán bộ trình ký, Lãnh đạo duyệt ký, hợp đồng Hiệu lực, thửa tự thành "Đang cho thuê" (D1.5.1, D1.3).
3. Cán bộ cơ sở vật chất quét QR trên thiết bị, mở hồ sơ; xem kế hoạch bảo trì nhà văn hóa (D2.2, D2.3).
4. Chạy tay `bench --site xa-a.local execute paams.review.tasks.scan_lease_expiry` với ngày giả lập: sinh việc 90/60/30/quá hạn; chạy lại không sinh thêm (D1.4).
5. Dời lịch một đợt bảo trì, chạy `scan_maintenance`: cảnh báo lại theo ngày mới (D2.4).
6. Đặt ngày 15 tháng cuối quý: đợt rà soát tự lập, cán bộ địa chính nhận nhắc (D3.1).
7. Mở hộp thư: bản nhắc AI gom việc, xếp ưu tiên. Tắt mạng ra LLM: bản nhắc theo mẫu vẫn đến (D3.2).
8. Lãnh đạo mở dashboard, duyệt thanh lý hợp đồng quá hạn (D3.5).
9. So sánh "có và không có ERPNext + AI Agent": bảng trước/sau (đề bài yêu cầu).

## 11. Phân công gợi ý

| Vai trò | Người | Phụ trách |
|---|---|---|
| Trưởng nhóm, kiến trúc | SV1 | S0, cổng quyết định, review code, tài liệu 07 |
| Dev D1 | SV2 | S2, scan_lease, tài liệu 01, 04 |
| Dev D2 | SV3 | S3, scan_maintenance, QR, tài liệu 02, 05 |
| Dev AI + nền tảng | SV4 | S1, S5, Gateway, tài liệu 03, 06 |
| Dữ liệu, kiểm thử, demo | SV5 | seed, test, dashboard, slide |

## 12. Rủi ro

| Rủi ro | Khả năng | Ảnh hưởng | Giảm thiểu | Phương án khi xảy ra |
|---|---|---|---|---|
| ERPNext v15 lỗi trên PostgreSQL | Cao [NG] | Cao | Spike S0 | Dự phòng MariaDB cho ERP (mục 3) |
| Hành vi Asset Maintenance Log khác giả định (sinh đợt kế tiếp, status Overdue) | Trung bình | Trung bình | Đọc mã nguồn version-15 ở S0 | Hook `paams` tự sinh đợt |
| LLM trả tiếng Việt kém hoặc bịa | Trung bình | Thấp (có fallback) | Đầu ra JSON + validate id | Dùng mẫu cố định |
| Lộ dữ liệu cá nhân ra LLM | Thấp | Cao (pháp lý: Luật BVDLCN 2025, NĐ 356/2025) | Gateway che, log, test DoD-7 | Tắt AI, chỉ dùng mẫu |
| Trigger chặn xóa log làm hỏng `bench migrate` | Trung bình | Trung bình | Chỉ áp trên bảng audit riêng của `paams` trước | Bỏ trigger trên `tabVersion` |
| Quá tải phạm vi | Cao | Cao | D2.5, D3.7 chỉ làm ở S7 nếu còn thời gian | Cắt phần mở rộng |

## 13. Câu hỏi mở cần chốt với giảng viên (từ README mục 9)

| Câu hỏi | Mặc định nếu chưa có trả lời |
|---|---|
| D2.5 báo sự cố có trong phạm vi chính? | Không, để mở rộng |
| Ai nhận cảnh báo bảo trì? | Role `PAAMS Asset Officer`; xã nhỏ gán cùng người với `PAAMS Land Officer` |
| Hợp đồng quá hạn nhắc một lần hay định kỳ? | Đã chọn: một việc Qua_Han duy nhất (`dedup_key` giữ ngày hết hạn); mỗi tuần ISO gửi lại `Notification Log` cho cán bộ được giao và lãnh đạo đến khi việc đóng (`review/tasks.py`, `_remind_overdue_weekly`) |
| Làm D3.7 trong demo? | Chỉ khi S5 xong trước thứ 4 của S7 |
| Tiêu chí "kế hoạch bảo trì lớn"? | Theo chi phí, ngưỡng trong PAAMS Settings |

## Nguồn

- `require/README.md`: đề bài, phân rã D1–D3, ma trận tác nhân.
- `docs/paams/_dac-ta-chung.md`: mapping gap, kiến trúc.
- `[DOC]` Frappe hooks, scheduler_events: https://docs.frappe.io/framework/user/en/python-api/hooks
- `[DOC]` ERPNext Assets: https://docs.frappe.io/erpnext/user/manual/en/asset
- `[TECH]` pgvector: https://github.com/pgvector/pgvector
- `[NG]` Trạng thái Postgres của ERPNext: https://discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329
