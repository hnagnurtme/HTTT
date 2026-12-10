# Hình 7b. Kiến trúc phần mềm PAAMS: một bench, ba app, mỗi xã một site và một database

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [NG] nguồn ngoài · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15 (image ERPNext v15.128.0). Thời điểm viết: 12/2026.

![Kiến trúc phần mềm PAAMS: người dùng xã A và xã B đi qua paams-ui và NGINX; trong bench có thư mục apps dùng chung (paams, erpnext, frappe) và hai site xa-a.localhost (đang chạy), xa-b.localhost (mục tiêu), mỗi site cài erpnext và paams trên nền frappe; mỗi site nối tới database riêng trong PostgreSQL 16](img/07b-kien-truc-phan-mem.png)

## 1. Ảnh này trả lời câu hỏi gì

Hình 7 là **kiến trúc triển khai**: container nào chạy trên máy nào, cổng nào, hàng đợi nào. Hình 7b là **kiến trúc phần mềm**: mã nguồn được chia thành những khối nào, khối nào phụ thuộc khối nào, và mã với dữ liệu tách nhau ra sao giữa các xã. Ảnh trả lời bốn câu hỏi:

1. PAAMS gồm những **app** nào, app nào nhóm tự viết, app nào lấy nguyên từ cộng đồng?
2. App PAAMS dựa trên ERPNext như thế nào, và **có sửa mã ERPNext không**?
3. Hai xã dùng **chung** cái gì (mã nguồn, tiến trình) và **riêng** cái gì (database, cấu hình, tệp đính kèm)?
4. Thêm một xã mới thì phải làm gì, và nâng cấp mã thì ảnh hưởng những xã nào?

Ảnh dùng cho slide nên chỉ ghi tên khối và vài chữ mô tả; phần giải thích nằm trong tài liệu này.

Ảnh vẽ theo `app/docker/apps.json` (frappe, erpnext nhánh `version-15`), `app/docker/scripts/init-site.sh` (`bench new-site ... --install-app erpnext --install-app paams`), `app/paams/paams/hooks.py` và `docs/paams/_dac-ta-chung.md` mục 4 (mỗi xã một site, một database).

### 1.1. Thiết kế mục tiêu so với hiện trạng

| Hạng mục | Thiết kế mục tiêu | Hiện trạng (bằng chứng) |
|---|---|---|
| Số site | Mỗi phường/xã một site | **Một site** `xa-a.localhost` (`app/docker/.env`, `init-site.sh`). Site `xa-b.localhost` trong ảnh vẽ nét đứt, gắn nhãn "Mục tiêu" |
| Chọn site | NGINX chọn site theo header `Host` của yêu cầu | NGINX đặt cố định `FRAPPE_SITE_NAME_HEADER=xa-a.localhost` (`compose.yaml`), nên mọi yêu cầu đều vào site A dù `Host` là gì. Muốn chọn theo `Host` thì đổi biến này thành `$host` `[CẦN KIỂM cú pháp trong frappe_docker]` |
| Giao diện cho nhiều xã | Một `paams-ui` phục vụ mọi xã, giữ nguyên tên miền của xã | `paams-ui` proxy `/api` sang một đích duy nhất `VITE_FRAPPE_PROXY_TARGET` với `changeOrigin: true` (`frontend/vite.config.ts`), tức `Host` bị đổi thành host của đích. Chưa có cách để một `paams-ui` nói "đây là xã B" |
| Database | Mỗi site một database trong PostgreSQL 16, bật `pgvector` | Đúng với site A: `init-site.sh` đọc `db_name` trong `site_config.json` rồi chạy `CREATE EXTENSION IF NOT EXISTS vector` trên database đó |
| App cài vào site | `erpnext` + `paams` (trên nền `frappe`) | Đúng: `--install-app erpnext --install-app paams` |

Luồng (1)–(4) và phần "mỗi xã một site" trong ảnh là thiết kế mục tiêu cho nhiều xã. Với một xã, ảnh vẫn đúng nếu bỏ nửa dưới (xã B).

## 2. Cách đọc ảnh

| Ký hiệu | Nghĩa |
|---|---|
| Khung nét đứt xám "Người dùng" | Ngoài hệ thống: trình duyệt của cán bộ xã A, xã B |
| Khung đậm "Bench · Frappe v15" | Một thư mục bench và **một bộ tiến trình** (Gunicorn, worker, scheduler) phục vụ mọi site |
| Khung xám "apps/" | Mã nguồn Python/JS của ba app, **một bản duy nhất** trên đĩa, dùng chung cho mọi site |
| Ô cam `paams` | App nhóm tự viết; ô mực `erpnext`, ô xám `frappe` là app lấy từ cộng đồng |
| Khung "Site" | Một tenant: tên miền, `site_config.json`, tệp đính kèm, và danh sách app đã cài |
| Ba thanh trong mỗi site | Các app đã cài vào site, xếp theo phụ thuộc: `paams` trên `erpnext` trên `frappe` |
| Khung site nét đứt, nhãn "Mục tiêu" | Chưa chạy trong hệ thống hiện tại |
| Mũi tên nét liền | Một yêu cầu HTTP đi qua |
| Mũi tên nét đứt | Thao tác cài app vào site (`install-app`), làm một lần khi tạo site |
| Vòng tròn số | Thứ tự luồng (1)–(4) của một yêu cầu |

Thứ tự đọc: trái sang phải theo yêu cầu (người dùng → `paams-ui` → NGINX → site → database), rồi trên xuống dưới theo cách site được dựng (apps/ → site).

## 3. Giải thích chi tiết

### 3.1. Luồng (1)–(4) của một yêu cầu

| Bước | Từ → đến | Diễn giải |
|---|---|---|
| (1) | Trình duyệt → `paams-ui` | Cán bộ mở giao diện React. Đường xám từ xã B cho thấy cùng một giao diện phục vụ nhiều xã (mục tiêu) |
| (2) | `paams-ui` → NGINX | Giao diện gọi REST API của Frappe, ví dụ `/api/method/paams...` hoặc `/api/resource/Asset` |
| (3) | NGINX → site | NGINX chuyển yêu cầu cho Gunicorn kèm tên site. Frappe dùng tên site đó để nạp `site_config.json` và mở kết nối tới **đúng database** của xã [DOC]. Hiện tên site cố định là `xa-a.localhost` (mục 1.1) |
| (4) | Site → database riêng | Mọi truy vấn của yêu cầu đó chỉ chạm database của xã đó. Không có truy vấn nào nối hai database |

Điểm cần nhớ: **ở bước (3), cùng một tiến trình Python phục vụ cả xã A và xã B**. Thứ tách hai xã không phải tiến trình hay mã nguồn, mà là tên site gắn vào từng yêu cầu và database mà tên đó trỏ tới [DOC].

### 3.2. Ba app: vai trò, nguồn gốc, bỏ đi thì hỏng gì

| App | Nguồn | Vai trò trong PAAMS | Bỏ đi thì hỏng gì |
|---|---|---|---|
| `frappe` | Cộng đồng, nhánh `version-15` | Framework: DocType và ORM, form, phân quyền (Role, User Permission), REST API, Socket.IO, scheduler và RQ job | Không có gì chạy được; `erpnext` và `paams` đều xây trên nó |
| `erpnext` | Cộng đồng, nhánh `version-15` | Phần nghiệp vụ dùng lại: module Assets (`Asset`, `Asset Category`, `Asset Movement`, `Asset Maintenance`, `Asset Maintenance Log`), `Location`, `Company`, `Item` | `paams` không cài được (`required_apps = ["erpnext"]`); phải tự viết lại quản lý tài sản, khấu hao, bảo trì |
| `paams` | Nhóm tự viết | 5 module (`modules.txt`): `Dat Cong Ich` (D1), `Tai San` (D2), `Review` (rà soát tự động), `AI` (digest, RAG, che dữ liệu), `PAAMS Core` (API, quyền, nhật ký, cấu hình) | Mất toàn bộ nghiệp vụ đất công ích, rà soát, AI; còn lại một ERPNext thuần |

Thứ tự phụ thuộc là một chiều. Vì vậy cài phải theo thứ tự `frappe` → `erpnext` → `paams`, và gỡ theo thứ tự ngược lại.

```mermaid
flowchart LR
  paams["paams<br/>(nhóm tự viết)"] -->|"required_apps"| erpnext["erpnext<br/>version-15"]
  erpnext -->|"cần"| frappe["frappe<br/>version-15"]
```
*Hình 7b.1. Phụ thuộc giữa ba app. Mũi tên đọc là "cần".*
*Nguồn: `app/paams/paams/hooks.py`, `app/docker/apps.json`.*

### 3.3. PAAMS mở rộng ERPNext thế nào mà không sửa mã ERPNext

Nguyên tắc: **không sửa một dòng nào trong `apps/erpnext`**. Mọi thay đổi nằm trong `apps/paams` và được Frappe "gắn" vào lúc chạy. Có năm cách, đều đọc được trong repo:

| Cách mở rộng | PAAMS dùng ở đâu | Bằng chứng |
|---|---|---|
| DocType riêng | 27 DocType tiền tố `PAAMS` (thửa đất, hợp đồng thuê, lịch thu tiền, đấu giá, kiểm kê, sự cố, việc rà soát, nhật ký, digest AI...) | `app/paams/paams/*/doctype/` |
| Custom Field trên DocType của ERPNext | 23 trường tiền tố `paams_`: 16 trên `Asset`, 4 trên `Asset Maintenance Log`, 2 trên `Asset Movement Item`, 1 trên `Asset Maintenance` | `fixtures/custom_field.json`, khai báo trong `hooks.py` `fixtures` |
| `doc_events` | Gắn kiểm tra và xử lý vào vòng đời bản ghi ERPNext: `Asset.validate`, `Asset Maintenance Log.validate/on_update/on_submit/on_cancel` | `hooks.py` |
| `scheduler_events` | 7 job hằng ngày, 1 job hằng tuần, 1 cron 07:00 cho digest AI | `hooks.py` |
| Fixtures `Role` | 5 vai trò `PAAMS Land Officer`, `PAAMS Asset Officer`, `PAAMS Leader`, `PAAMS Admin`, `PAAMS AI` | `hooks.py`, `fixtures/role.json` |

Hệ quả: nâng ERPNext lên bản vá mới (ví dụ v15.128 → v15.1xx) không đụng mã PAAMS. Rủi ro chỉ còn ở **các chỗ nối**: tên trường, tên sự kiện của DocType ERPNext mà PAAMS bám vào có thể đổi giữa các bản lớn `[SL]`.

### 3.4. Cái gì dùng chung, cái gì riêng từng xã

| Thành phần | Chung cho mọi xã | Riêng từng xã | Ghi chú |
|---|---|---|---|
| Mã nguồn `apps/` (frappe, erpnext, paams) | ✓ | | Một bản trên đĩa |
| Tiến trình Gunicorn, RQ worker, scheduler, Socket.IO | ✓ | | Scheduler lặp qua từng site đã bật scheduler [DOC] |
| Redis cache và queue | ✓ | | Khóa và job gắn tên site để không lẫn [DOC] |
| Danh sách app đã cài | | ✓ | Mỗi site tự ghi app nào đã cài; có thể cài khác nhau giữa các site [DOC] |
| `site_config.json` | | ✓ | Tên database, mật khẩu DB, cấu hình riêng (ví dụ `paams_ui_url`, `ai_gateway_url`) |
| Database PostgreSQL (bảng `tab*`, vector `paams_chunk`) | | ✓ | Mỗi site một database; `pgvector` bật riêng trên từng database |
| Tệp đính kèm (`sites/<site>/public`, `private`) | | ✓ | Nằm trong thư mục của site trên volume `sites` |
| Người dùng, vai trò, quyền | | ✓ | Nằm trong database của site, nên tài khoản xã A không tồn tại ở xã B |
| Phiên bản schema (sau `bench migrate`) | | ✓ | Migrate chạy theo từng site, nhưng mã là chung nên mọi site phải theo cùng một phiên bản |

Câu tóm: **mã và tiến trình chung, dữ liệu riêng**. Đây là mô hình multi-tenant "database-per-tenant" của Frappe [DOC].

## 4. Thẻ quyết định

### 4.1. Vì sao viết app riêng `paams` thay vì sửa thẳng ERPNext (fork)

| Mục | Nội dung |
|---|---|
| Vấn đề | ERPNext không có nghiệp vụ đất công ích, rà soát tự động, AI. Cần thêm DocType và thêm trường vào `Asset` |
| Lựa chọn | App riêng `paams`, mở rộng bằng DocType riêng, Custom Field, `doc_events`, `scheduler_events` (mục 3.3) |
| Phương án khác | (a) Fork ERPNext và sửa trực tiếp; (b) dùng Customize Form và Server Script ngay trên giao diện, không có app; (c) hệ thống riêng, gọi ERPNext qua API |
| Đánh đổi | App riêng: cập nhật ERPNext độc lập, mã PAAMS nằm trong git, có test. Đổi lại phải học cơ chế hook và bị giới hạn ở chỗ ERPNext cho phép nối. Fork: sửa gì cũng được, nhưng mỗi lần ERPNext vá lỗi phải tự gộp lại, nhanh chóng không cập nhật nổi. Customize trên giao diện: nhanh cho vài trường, nhưng logic nằm trong database, khó review và khó chuyển sang site khác. Hệ thống riêng: tự do công nghệ nhưng mất form, quyền, báo cáo của Frappe và phải đồng bộ dữ liệu hai nơi |
| Bối cảnh 2026 | Code do AI hỗ trợ sinh ra cần nằm trong git để review và kiểm thử; app riêng đáp ứng, Server Script lưu trong DB thì không `[SL]` |
| Khi nào nên đổi | Khi PAAMS cần đổi hành vi lõi của ERPNext mà không có hook (ví dụ cách tính khấu hao). Khi đó mới cân nhắc `override_doctype_class` hoặc vá ERPNext có kiểm soát, không fork toàn bộ |

Liên hệ lý thuyết HTTT: đây là bài toán **build vs buy** ở mức chi tiết. PAAMS "mua" (dùng lại) ERPNext cho phần tài sản chuẩn và "tự xây" phần đặc thù, ranh giới giữa hai phần là các điểm hook.

### 4.2. Vì sao nhiều xã chung một bench (multi-site) thay vì mỗi xã một bench riêng

| Mục | Nội dung |
|---|---|
| Vấn đề | Nhiều xã dùng cùng phần mềm nhưng dữ liệu phải tách: cán bộ xã A không được thấy dữ liệu xã B |
| Lựa chọn | Một bench, một bộ mã, một bộ tiến trình; mỗi xã một site và một database (mục 3.4) |
| Phương án khác | (a) **Mỗi xã một bench/stack Docker riêng**; (b) **một site chung cho mọi xã**, tách bằng `Company` hoặc `Location` + User Permission (shared schema) |
| Đánh đổi | Multi-site: một bộ tiến trình nên tốn ít RAM; thêm xã chỉ là một lệnh `new-site`; vá mã một lần cho mọi xã. Đổi lại mọi xã **bắt buộc chạy cùng phiên bản**, một job nặng của xã A có thể làm chậm xã B vì chung worker, và một lỗi mã làm sập mọi xã cùng lúc. (a) Mỗi xã một stack: cô lập hoàn toàn, nâng cấp từng xã, nhưng tốn tài nguyên gấp N lần và vá lỗi phải làm N lần. (b) Một site chung: rẻ nhất, báo cáo liên xã dễ, nhưng một lỗi quyền là lộ dữ liệu chéo xã, và không xóa hay khôi phục riêng được một xã |
| Bối cảnh 2026 | Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP đòi hỏi xác định rõ dữ liệu của ai nằm ở đâu và xóa được khi hết mục đích; database riêng từng xã giúp chứng minh việc đó dễ hơn `[SL]`, điều khoản cụ thể `[CẦN KIỂM]` |
| Khi nào nên đổi | Khi một xã cần phiên bản khác (thử nghiệm tính năng), hoặc tải của một xã đủ lớn để ảnh hưởng xã khác, thì tách xã đó sang bench riêng. Khi cấp trên cần báo cáo liên xã thường xuyên thì thêm một kho dữ liệu tổng hợp riêng, không gộp database |

Liên hệ lý thuyết HTTT: ba phương án là ba mức cô lập tenant (shared schema → database-per-tenant → stack-per-tenant). PAAMS chọn mức giữa: cô lập dữ liệu, chia sẻ mã và tính toán.

### 4.3. Các quyết định khác trong ảnh

| Quyết định | Lý do | Phương án khác và đánh đổi |
|---|---|---|
| Giao diện React `paams-ui` tách khỏi Desk của Frappe | Giao diện riêng cho cán bộ xã, đơn giản hơn Desk; gọi REST API nên không phụ thuộc mẫu giao diện của Frappe | Chỉ dùng Desk: không phải viết UI nhưng Desk khó dùng với người không quen ERP. Frappe UI (Vue): gần hệ sinh thái Frappe hơn, nhóm chọn React vì quen `[SL]` |
| `pgvector` bật trên database của từng site | Vector nằm cạnh dữ liệu nghiệp vụ của chính xã đó; truy hồi RAG không thể lẫn sang xã khác | Một kho vector chung: tiết kiệm nhưng phải lọc theo xã ở mọi truy vấn, sai một lần là lộ dữ liệu (xem Hình 7 mục 4.1) |
| Quyền trong một xã tách bằng `Location` + User Permission | Tách thôn/tổ dân phố trong cùng site; không cần thêm site | Mỗi thôn một site: cô lập mạnh nhưng không tổng hợp được cấp xã |

## 5. Thêm một xã mới

Các bước dưới là thiết kế, chỉ để minh chứng lập luận "thêm xã chỉ là thêm site". Cờ cụ thể theo `init-site.sh`.

```bash
# 1. Tạo site và database mới, cài app theo thứ tự phụ thuộc
bench new-site xa-b.localhost --db-type postgres --db-host db \
  --install-app erpnext --install-app paams
# 2. Bật pgvector trên database của site (lấy db_name trong sites/xa-b.localhost/site_config.json)
psql -h db -U postgres -d <db_name> -c "CREATE EXTENSION IF NOT EXISTS vector;"
# 3. Bật scheduler cho site
bench --site xa-b.localhost set-config enable_scheduler 1
# 4. Nâng cấp mã sau này: migrate cho MỌI site
bench --site all migrate
```

Ngoài các lệnh trên, để xã B thật sự dùng được còn phải: đổi NGINX sang chọn site theo `Host` và trỏ tên miền của xã B về máy chủ (mục 1.1). Không cần sửa dòng mã nào trong `apps/`.

## 6. Phân tích lỗi (failure analysis)

| Thành phần hỏng | Hậu quả | Phát hiện bằng | Khắc phục / phòng ngừa |
|---|---|---|---|
| Lỗi mã trong `apps/paams` (bản phát hành lỗi) | **Mọi xã** cùng lỗi, vì mã chung | Test tự động trước khi phát hành; log lỗi | Kiểm thử trên một site thử trước; giữ bản cũ để quay lại |
| `bench migrate` lỗi ở một site | Site đó sai schema so với mã; các site khác có thể đã lên bản mới | Kết quả `bench --site all migrate` | Sao lưu từng database trước khi migrate; chạy lại migrate cho site lỗi |
| Một xã chạy job nặng | Xã khác chậm vì chung worker và Redis | Độ dài hàng đợi, thời gian phản hồi theo site | Tăng worker; tách xã đó sang bench riêng (mục 4.2) |
| NGINX gửi sai tên site | Cán bộ xã B thấy dữ liệu xã A, hoặc không đăng nhập được | Kiểm thử từng tên miền sau khi cấu hình | Chọn site theo `Host`; kiểm thử chéo mỗi khi thêm xã. **Hiện trạng gửi cố định site A** |
| Database một xã hỏng | Chỉ xã đó ngừng; xã khác không ảnh hưởng | Health check, log | Khôi phục riêng database đó. Hiện chưa có sao lưu (Hình 7 mục 8) |
| ERPNext bản mới đổi tên trường mà PAAMS bám vào | Hook hoặc Custom Field lỗi sau khi nâng ERPNext | Test của `paams` chạy trên ERPNext mới | Khóa phiên bản ERPNext trong `apps.json`; nâng có kiểm thử |

## 7. Truy vết về đề bài

| Yêu cầu | Phần tử trong ảnh |
|---|---|
| Nhiều đơn vị, mỗi đơn vị dữ liệu riêng ("VPC xã A" trong sơ đồ gốc) | Mỗi xã một site, một database (bước 3, 4) |
| Quản lý tài sản công (D2) | `erpnext` module Assets + `paams` module `Tai San`, nối bằng Custom Field và `doc_events` |
| Quản lý đất công ích (D1) | `paams` module `Dat Cong Ich`, DocType riêng vì ERPNext không có |
| Rà soát tự động, AI, nhật ký (D3) | `paams` module `Review`, `AI`, `PAAMS Core`; chạy bằng scheduler và REST API của `frappe` |
| Phân quyền theo vai trò và địa bàn | Fixtures `Role` của `paams`; User Permission theo `Location` của `frappe` |

## 8. Rủi ro, giả định, câu hỏi mở

1. **Chỉ chạy một site**: thiết kế nhiều xã chưa được kiểm thử thực tế.
2. **NGINX gửi cố định `xa-a.localhost`**: thêm site mà quên đổi cấu hình thì mọi xã vào site A. Cần kiểm thử chéo khi bật multi-site.
3. **`paams-ui` chưa biết mình đang phục vụ xã nào**: proxy đổi `Host`. Phương án: mỗi xã một bản build với đích riêng, hoặc gửi header `X-Frappe-Site-Name` theo tên miền `[CẦN KIỂM]`.
4. **Mọi xã cùng phiên bản**: không nâng cấp lệch được; một bản lỗi ảnh hưởng mọi xã.
5. **Báo cáo liên xã** chưa có cách làm: database tách nên không truy vấn chung được.
6. **Tương thích PostgreSQL của ERPNext v15** vẫn là rủi ro chung (Hình 7 mục 4.3).

## 9. Câu hỏi phản biện thường gặp

**1. Hình 7 và Hình 7b khác nhau thế nào? Sao cần cả hai?**
<details><summary>Gợi ý đáp án</summary>

Hình 7 trả lời "chạy ở đâu": container, cổng, máy chủ, hàng đợi. Hình 7b trả lời "mã và dữ liệu tổ chức ra sao": app nào, phụ thuộc nào, xã nào dùng chung gì. Một thay đổi như "thêm xã" không làm đổi Hình 7 (vẫn các container đó) nhưng làm đổi Hình 7b (thêm site, thêm database). Ngược lại, "thêm Load Balancer" đổi Hình 7 mà không đổi Hình 7b.
</details>

**2. Hai xã chung một tiến trình Python, vậy có lộ dữ liệu chéo không?**
<details><summary>Gợi ý đáp án</summary>

Mỗi yêu cầu được gắn một tên site; Frappe mở kết nối tới database của site đó cho yêu cầu này [DOC]. Không có database chung nên truy vấn sai quyền cũng chỉ thấy dữ liệu của chính xã đó. Rủi ro còn lại nằm ở **khâu chọn site** (NGINX gửi sai tên) và ở cache nếu khóa không gắn tên site; vì vậy phải kiểm thử chéo khi thêm xã. Hiện NGINX gửi cố định site A, nên đây là việc bắt buộc trước khi chạy xã B.
</details>

**3. Vì sao không fork ERPNext cho dễ sửa?**
<details><summary>Gợi ý đáp án</summary>

Fork thì mỗi bản vá bảo mật của ERPNext phải tự gộp vào; sau vài tháng nhóm sẽ không cập nhật nổi và hệ thống đứng ở bản cũ có lỗ hổng. App riêng bám vào ERPNext qua các điểm nối có chủ đích (Custom Field, `doc_events`), nên nâng ERPNext chỉ cần kiểm thử các điểm đó. Mục 4.1.
</details>

**4. Một xã muốn thử tính năng mới trước, các xã khác giữ bản cũ. Làm được không?**
<details><summary>Gợi ý đáp án</summary>

Trong cùng một bench thì không, vì mã là chung. Phải tách xã đó sang một bench riêng (stack riêng) chạy bản mới. Đây chính là đánh đổi của multi-site: tiết kiệm tài nguyên và công vá lỗi, đổi lại mất khả năng chạy nhiều phiên bản. Mục 4.2.
</details>

**5. Cấp huyện muốn xem tổng hợp tài sản của mọi xã. Làm sao khi mỗi xã một database?**
<details><summary>Gợi ý đáp án</summary>

Không gộp database. Thêm một kênh riêng: job định kỳ ở mỗi site xuất số liệu tổng hợp (đã ẩn dữ liệu cá nhân) về một kho báo cáo cấp huyện, hoặc gọi REST API của từng site. Giữ nguyên ranh giới tách dữ liệu, chỉ chia sẻ số liệu đã tổng hợp `[SL]`.
</details>

**6. Customize Form trên giao diện cũng thêm được trường vào `Asset`. Sao phải dùng fixtures trong app?**
<details><summary>Gợi ý đáp án</summary>

Customize Form lưu thay đổi trong database của **một** site. Xã B mới tạo sẽ không có các trường đó. Fixtures nằm trong mã của app `paams`, được nạp khi cài app và khi `migrate`, nên mọi site có cùng 23 trường `paams_` và thay đổi được review trong git.
</details>

## Nguồn

- `app/docker/apps.json`, `compose.yaml` (`FRAPPE_SITE_NAME_HEADER`), `.env`, `scripts/init-site.sh`.
- `app/paams/paams/hooks.py` (`required_apps`, `fixtures`, `scheduler_events`, `doc_events`), `modules.txt`, `fixtures/custom_field.json`, `fixtures/role.json`, các thư mục `*/doctype/`.
- `app/frontend/vite.config.ts` (proxy `/api`, `VITE_FRAPPE_PROXY_TARGET`).
- `docs/paams/_dac-ta-chung.md` mục 4; [Hình 7](07-kien-truc-he-thong.md); [kế hoạch triển khai](08-ke-hoach-trien-khai.md); [kiến trúc Frappe](09-kien-truc-frappe.md); [bench CLI](10-bench-cli.md).
- [DOC] docs.frappe.io/framework/user/en/bench (multi-site, `new-site`, `install-app`, `migrate`); docs.frappe.io/framework/user/en/basics/apps (app, hooks, fixtures).
- [DOC] github.com/frappe/frappe_docker (biến môi trường NGINX, `FRAPPE_SITE_NAME_HEADER`) `[CẦN KIỂM giá trị `$host`]`.
- [NG] Luật Bảo vệ dữ liệu cá nhân 2025, Nghị định 356/2025/NĐ-CP; điều khoản `[CẦN KIỂM]`.
