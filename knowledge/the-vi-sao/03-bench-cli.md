# Thẻ 03 – Bench CLI: control plane vận hành HTTT Frappe

> Quy ước nhãn: `[DOC]` tài liệu/mã nguồn Frappe; `[TECH]` tài liệu công nghệ khác; `[HÌNH]` đọc từ sơ đồ; `[SL]` suy luận về lý do thiết kế; `[NG]` nguồn ngoài; `[CẦN KIỂM]` chưa xác minh. Phiên bản mặc định: version-15.
>
> Sơ đồ gốc: [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png)
>
> Nguồn đã đối chiếu: docs.frappe.io/framework (frappe-commands, database-migrations), github.com/frappe/bench, github.com/frappe/frappe_docker, frappe.io/cloud (trang chủ, không nêu chi tiết backup/giá `[CẦN KIỂM]`).

## 1. Bài toán hệ thống

Một HTTT doanh nghiệp không chỉ là "phần mềm chạy được". Người vận hành phải trả lời liên tục:

- Mã nguồn nào, phiên bản nào, đang chạy ở đâu? Thay đổi có lặp lại được không?
- Dữ liệu của từng khách/chi nhánh nằm ở đâu, tách khỏi nhau ra sao?
- Khi lược đồ dữ liệu đổi (thêm trường, đổi kiểu), dữ liệu cũ đi về đâu?
- Môi trường phát triển và môi trường chạy thật khác nhau thế nào, làm sao không "máy tôi chạy được"?
- Khi hỏng thì khôi phục được trong bao lâu, mất tối đa bao nhiêu dữ liệu?

Đây là bài toán **quản trị vận hành** (operations), thuộc thành phần "quy trình" và "con người" của HTTT chứ không chỉ thành phần "phần mềm". Frappe trả lời bằng một công cụ riêng: **bench**.

## 2. Sơ đồ tổng quan

```mermaid
flowchart TB
    OP["Người vận hành / CI"] --> CLI["bench CLI<br/>control plane"]
    subgraph MP["Mat phang dieu khien"]
        CLI
        CTX["Ngữ cảnh: --site hoặc currentsite.txt"]
    end
    CLI --> APPS["apps/<br/>mã nguồn, Git"]
    CLI --> SITES["sites/<br/>cấu hình + dữ liệu từng site"]
    CLI --> DB["MariaDB<br/>1 database mỗi site"]
    CLI --> CFG["config/<br/>nginx, supervisor"]
    subgraph DP["Mat phang du lieu"]
        NGX["Nginx"] --> GUN["Gunicorn"]
        GUN --> DB
        GUN --> RQ["Redis + Worker"]
    end
    CFG -.sinh cấu hình.-> NGX
    USR["Người dùng cuối"] --> NGX
```
*Hình T03.1. Bench là control plane; request của người dùng đi qua data plane và không đi qua bench.*
*Nguồn: Tổng hợp từ [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) [HÌNH] và docs Frappe [DOC]; ánh xạ khái niệm control/data plane là [SL].*

---

## 3. Các thẻ quyết định

### QĐ-03.1. Vì sao cần một control plane (bench) tách khỏi runtime?

| Mục | Nội dung |
|---|---|
| Vấn đề | Cài và duy trì Frappe cần phối hợp Python venv, Node, MariaDB, Redis, Nginx, tiến trình nền. Làm tay thì không lặp lại được, dễ sai thứ tự |
| Frappe chọn | Một CLI Python (`frappe-bench`) làm điểm vào duy nhất: tạo/cài app, tạo site, migrate, sinh cấu hình nginx/supervisor, backup `[DOC]` `[HÌNH]` |
| Phương án thay thế | (A) Hướng dẫn cài thủ công + shell script tự viết; (B) Cấu hình khai báo toàn bộ (Ansible/Terraform); (C) Image container dựng sẵn, không có CLI quản trị riêng |
| Tiêu chí so sánh | Lặp lại được, ít lỗi thủ công, độ tinh vi, kỹ năng đội ngũ, tích hợp với CI |
| Vì sao chọn | Bench nằm ngoài đường request: Gunicorn/Nginx phục vụ người dùng, bench chỉ thay đổi trạng thái và cấu hình. Tách như vậy giúp lỗi trong công cụ quản trị không làm sập request đang chạy `[SL]` |
| Đánh đổi | Được: một cách vận hành thống nhất, lệnh dễ học. Mất: bench giả định một máy chủ *nix, ghi trực tiếp vào thư mục; khó mở rộng ngang nếu chỉ dùng bench một mình |
| Bối cảnh 2026 | IaC/GitOps coi hạ tầng là mã khai báo. Bench là lệnh mệnh lệnh (imperative); trong container hóa, bench chạy ở bước build/khởi tạo chứ không chạy tay trên máy chủ `[SL]` |
| Khi nào nên đổi | Khi cần nhiều node, autoscaling, triển khai không cần SSH: chuyển sang container/orchestrator, bench chỉ còn trong image |

- Bằng chứng: `bench --help` liệt kê các nhóm lệnh; `bench` không mở cổng mạng nào để phục vụ request.
- Liên hệ lý thuyết HTTT: thành phần **quy trình**; kiến trúc nhiều tầng với tầng quản trị tách tầng nghiệp vụ.
- Bẫy lập luận: "bench là web server". Sai: bench sinh cấu hình và khởi động tiến trình, không phục vụ request.

> Ánh xạ khái niệm: control plane quyết định "trạng thái mong muốn là gì" (cài app nào, cấu hình nào); data plane thực thi nghiệp vụ hằng ngày. Sơ đồ gốc tự gọi bench CLI là "Control plane" `[HÌNH]`, nhưng tài liệu Frappe không dùng thuật ngữ này để mô tả thiết kế `[SL]`.

### QĐ-03.2. Vì sao tách bench-level (mã) và site-level (dữ liệu)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Nhiều khách hàng/đơn vị dùng chung một bộ mã nguồn nhưng dữ liệu phải tách biệt; vá lỗi mã một lần, không nhân bản cho từng khách |
| Frappe chọn | Một bench chứa nhiều app (mã, trong `apps/`); mỗi site có database và thư mục riêng, cài một tập con app đã có trong bench `[DOC]` `[HÌNH]` |
| Phương án thay thế | (A) Mỗi khách một bản triển khai đầy đủ (mã + DB riêng); (B) Một DB chung, cột `tenant_id`; (C) Mỗi khách một container độc lập |
| Tiêu chí so sánh | Cách ly dữ liệu, chi phí tài nguyên, độ khó nâng cấp, độ lệch phiên bản giữa khách |
| Vì sao chọn | Mã dùng chung giảm chi phí và cho phép nâng cấp một lần; DB riêng cho cách ly mạnh và backup/drop theo site `[SL]` |
| Đánh đổi | Được: cách ly, backup từng site. Mất: mọi site trong bench **buộc cùng phiên bản mã**; một site cần phiên bản khác thì phải có bench khác |
| Bối cảnh 2026 | Luật dữ liệu cá nhân (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP) khiến việc tách dữ liệu theo đơn vị có lợi cho chứng minh tuân thủ `[SL]` |
| Khi nào nên đổi | Khi các site cần lịch nâng cấp độc lập: tách thành nhiều bench |

**Hệ quả trực tiếp: `uninstall-app` khác `remove-app`.**

| Lệnh | Cấp | Tác động | Hoàn tác |
|---|---|---|---|
| `bench --site <s> uninstall-app <app>` | site | Xóa dữ liệu của app khỏi site đó; Frappe tự backup trước `[DOC]` | Khôi phục từ backup |
| `bench remove-app <app>` | bench | Xóa mã app khỏi bench (`apps/`) `[HÌNH]` | Clone lại từ Git |

Thứ tự bỏ hẳn một app: gỡ khỏi từng site trước, rồi mới xóa khỏi bench; ngược lại site còn tham chiếu app không còn mã `[SL]`.

- Bẫy lập luận: "Xóa app khỏi bench là xóa dữ liệu". Sai, dữ liệu nằm ở site, không ở bench.

### QĐ-03.3. Vì sao migration vừa khai báo (DocType JSON) vừa tuần tự (patch)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Lược đồ thay đổi theo từng phiên bản, nhưng dữ liệu đang chạy không được mất; vừa cần đổi cấu trúc vừa cần biến đổi dữ liệu |
| Frappe chọn | Hai cơ chế: (1) **khai báo**: file DocType JSON là trạng thái mong muốn, Frappe so MD5 với bản lưu rồi `CREATE/ALTER TABLE` nếu khác (từ v13; trước đó dùng timestamp); (2) **tuần tự**: patch trong `patches.txt`, chạy theo thứ tự, mỗi patch chạy một lần `[DOC]` |
| Phương án thay thế | (A) Alembic (SQLAlchemy): sinh/ghi script migration theo phiên bản, có upgrade/downgrade; (B) Django migrations: tự sinh từ thay đổi model, có đồ thị phụ thuộc; (C) Flyway: file SQL đánh số, thuần tuần tự `[NG]` |
| Tiêu chí so sánh | Công sức người phát triển, kiểm soát chính xác, khả năng quay lui, phù hợp với tùy biến người dùng |
| Vì sao chọn | DocType có thể bị người dùng tùy biến ngay trên giao diện (Custom Field); trạng thái khai báo dễ hợp nhất hơn một chuỗi script cố định `[SL]`. Biến đổi dữ liệu thì không khai báo được nên cần patch |
| Đánh đổi | Được: lập trình viên chỉ sửa JSON. Mất: không có migration ngược; Frappe không hỗ trợ reverse schema migration `[DOC]` |
| Bối cảnh 2026 | CI/CD chạy migrate trong pipeline; thêm cột vector/chỉ mục cho AI vẫn đi qua cùng cơ chế, nhưng kiểu cột vector phải được DB hỗ trợ `[CẦN KIỂM]` |
| Khi nào nên đổi | Khi cần quay lui tự động hoặc kiểm soát DDL thủ công cho bảng cực lớn (khóa bảng lâu): viết DDL riêng trong patch |

| Tiêu chí | Frappe (JSON + patch) | Alembic | Django migrations | Flyway |
|---|---|---|---|---|
| Nguồn sự thật | JSON hiện tại + patch | Chuỗi revision | Chuỗi migration | Chuỗi file SQL |
| Sinh tự động | Có (từ JSON) | Có (autogenerate) | Có | Không |
| Quay lui | Không `[DOC]` | Có (downgrade) | Có (nếu viết đảo) | Hạn chế (bản trả phí `[CẦN KIỂM]`) |
| Hợp với tùy biến runtime | Tốt | Kém | Kém | Kém |

**Thứ tự `bench migrate` (version-15)**: hook `before_migrate` → chạy patch → đồng bộ lược đồ, job nền, fixtures, dashboard, bản dịch, chỉ mục tìm kiếm → hook `after_migrate` `[DOC]`. Phân nhóm `[pre_model_sync]`/`[post_model_sync]` trong `patches.txt` nêu trong tài liệu cho v14/develop; xác nhận trên v15 `[CẦN KIỂM]`.

**Vì sao migrate không xóa cột:** bỏ hoặc đổi tên field chỉ làm field biến khỏi form, cột vẫn còn trong DB. Lý do ghi trong tài liệu: tránh mất dữ liệu và để patch đọc được giá trị cũ `[DOC]`. Muốn dọn: `bench trim-tables` `[DOC]`. Đây là chọn **an toàn dữ liệu hơn gọn gàng lược đồ**; cái giá là bảng phình dần và có "cột mồ côi".

- Liên hệ lý thuyết HTTT: tiến hóa lược đồ (schema evolution), toàn vẹn dữ liệu.
- Bẫy lập luận: "migrate xóa cột cũ cho sạch". Sai, hoàn toàn ngược lại.

### QĐ-03.4. Vì sao môi trường dev khác production?

| Mục | Nội dung |
|---|---|
| Vấn đề | Dev cần phản hồi nhanh (tự reload); production cần chịu tải, tự phục hồi, sống sau khi đóng terminal |
| Frappe chọn | Dev: `bench start` chạy các tiến trình trong `Procfile` bằng honcho. Production: `bench setup production` sinh cấu hình Nginx + Supervisor, web chạy bằng Gunicorn `[DOC]` `[HÌNH]` |
| Phương án thay thế | (A) systemd thay Supervisor; (B) Container với restart policy; (C) PaaS tự quản tiến trình |
| Tiêu chí so sánh | Tự khởi động lại, giám sát, ghi log, chi phí cấu hình |
| Vì sao chọn | Tiến trình dev gắn với terminal, không tự khởi động lại, không phục vụ file tĩnh hiệu quả `[SL]` |
| Đánh đổi | Được: phản hồi nhanh khi dev, ổn định khi chạy thật. Mất: hai môi trường lệch nhau, lỗi chỉ lộ ở production (cấu hình Nginx, quyền file) |
| Bối cảnh 2026 | Container hóa thu hẹp độ lệch: cùng image chạy từ dev đến production `[SL]` |
| Khi nào nên đổi | Khi lỗi "chỉ xảy ra ở production" lặp lại: dựng staging giống production |

| | Dev | Production |
|---|---|---|
| Khởi động | `bench start` | Supervisor/systemd |
| Web | Tự reload | Gunicorn sau Nginx |
| Tĩnh | Python phục vụ | Nginx phục vụ |
| Đóng terminal | Dừng hết | Vẫn chạy |

Việc dùng systemd thay Supervisor có được `bench setup` hỗ trợ hay không `[CẦN KIỂM]`.

### QĐ-03.5. Triển khai bench: VM, container hay SaaS?

| Mục | Nội dung |
|---|---|
| Vấn đề | Cùng một ứng dụng có nhiều cách đưa lên chạy; cần chọn theo năng lực và quy mô tổ chức |
| Frappe chọn | Hỗ trợ cả ba: bench cài trực tiếp trên VM; `frappe_docker` (image + Docker Compose, thư mục `overrides/`); Frappe Cloud (dịch vụ quản lý, gồm nâng cấp, giám sát, hỗ trợ) `[DOC]` |
| Phương án thay thế | Chính ba cách trên; thêm Kubernetes/Helm cho quy mô lớn (trang chủ frappe_docker không nhắc Kubernetes/Helm; chart cộng đồng `[CẦN KIỂM]`) |
| Vì sao chọn | Tùy tiêu chí bên dưới |
| Đánh đổi | Xem bảng |

| Tiêu chí | Bench trên VM | Docker Compose (frappe_docker) | Kubernetes/Helm | Frappe Cloud |
|---|---|---|---|---|
| Kiểm soát | Tối đa | Cao | Cao, phức tạp | Thấp hơn, theo nền tảng |
| Chi phí | Thấp (VM) | Thấp | Cao (hạ tầng + nhân sự) | Theo tài nguyên `[DOC]`; mức giá `[CẦN KIỂM]` |
| Kỹ năng cần | Linux, Nginx, MariaDB | Docker, Compose | Kubernetes, mạng, lưu trữ | Thấp |
| Mở rộng | Dọc, ngang khó | Vừa | Tốt | Do nhà cung cấp |
| Nâng cấp | `bench update` tại chỗ, rủi ro cao | Dựng image mới, thay container | Rolling, cần quy trình | Nhà cung cấp lo `[DOC]` |
| Sao lưu | Tự lập lịch, tự giữ ngoài máy | Tự lập lịch + volume | Tự lập lịch + volume | Có sẵn `[CẦN KIỂM chi tiết]` |

**Khuyến nghị `[SL]`:**
- **Sinh viên/học tập:** bench trên VM hoặc máy cá nhân; hiểu từng thành phần rồi mới trừu tượng hóa. Có thể thử `pwd.yml` của frappe_docker cho bản demo tạm (không dùng production, không cài app tùy chỉnh `[DOC]`).
- **SME ít nhân sự IT:** Frappe Cloud hoặc một VM + Docker Compose; ưu tiên cái mà đội ngũ vận hành nổi.
- **Doanh nghiệp lớn có đội DevOps, yêu cầu dữ liệu trong nước:** container + orchestrator, hạ tầng khai báo, pipeline dựng image.

- Liên hệ lý thuyết HTTT: build vs buy; thuê ngoài vận hành (outsourcing).
- Bẫy lập luận: "container luôn tốt hơn VM". Sai nếu đội không có kỹ năng vận hành container.

### QĐ-03.6. Chiến lược cập nhật: `bench update` và "mọi site cùng phiên bản"

| Mục | Nội dung |
|---|---|
| Vấn đề | Vá lỗi, bảo mật, tính năng mới phải vào hệ thống đang chạy mà không phá dữ liệu |
| Frappe chọn | `bench update` gộp: kéo mã các app theo nhánh (ví dụ `version-15`), cài requirements, build asset, migrate mọi site `[DOC]`; chi tiết cờ `--pull`, `--patch`, `--no-backup`... `[CẦN KIỂM]` (không tải được trang docs) |
| Phương án thay thế | (A) Dựng bench mới song song rồi chuyển site (blue/green); (B) Dựng image mới và thay container; (C) Để nhà cung cấp SaaS nâng cấp |
| Vì sao chọn | Một lệnh cho nhiều bước giảm sót bước `[SL]` |
| Đánh đổi | Được: nhanh, gọn. Mất: mã đổi **tại chỗ**; lỗi giữa chừng để lại trạng thái lẫn lộn; mọi site cùng nâng, không chọn lọc |
| Bối cảnh 2026 | Nâng cấp qua pipeline: build image bất biến, kiểm thử trên bản sao dữ liệu thật, rồi mới chuyển lưu lượng `[SL]` |
| Khi nào nên đổi | Khi downtime chấp nhận được dưới một ngưỡng nhất định: bỏ cập nhật tại chỗ, dùng blue/green |

**Quy trình an toàn `[SL]`:**

```mermaid
flowchart LR
    A["Backup DB + file<br/>mọi site"] --> B["Sao chép sang staging<br/>restore"]
    B --> C["Chạy update + migrate<br/>trên staging"]
    C --> D{"Kiểm thử<br/>đạt?"}
    D -->|"Không"| E["Sửa, lặp lại"]
    D -->|"Có"| F["Bật maintenance mode"]
    F --> G["Update production"]
    G --> H["Kiểm tra nhanh<br/>tắt maintenance"]
```
*Hình T03.2. Quy trình nâng cấp qua staging.*
*Nguồn: Thiết kế đề xuất [SL]; lệnh `set-maintenance-mode` theo [DOC].*

- Bẫy lập luận: "`bench update` luôn an toàn vì có backup tự động". Backup mặc định chỉ có khi lệnh chạy không bị tắt; rollback mã và lược đồ không tự động (không có migration ngược `[DOC]`).

### QĐ-03.7. Backup/restore: RPO, RTO, file hay DB, offsite?

| Mục | Nội dung |
|---|---|
| Vấn đề | Mất dữ liệu (lỗi người, lỗi đĩa, tấn công) phải khôi phục được trong thời gian chấp nhận |
| Frappe chọn | `bench --site <s> backup` dump database (`.sql.gz`) và tùy chọn file đính kèm; `restore` khôi phục từ file `.sql.gz`/`.sql` `[DOC]`. Mặc định bench xóa backup cũ hơn 24 giờ khỏi thư mục backup `[DOC]`, cần xác nhận trên v15 `[CẦN KIỂM]` |
| Phương án thay thế | (A) Dump logic (mysqldump qua bench); (B) Sao lưu vật lý/snapshot đĩa/PITR bằng binlog; (C) Sao lưu của nhà cung cấp SaaS |
| Tiêu chí so sánh | RPO (mất tối đa bao nhiêu), RTO (khôi phục mất bao lâu), dung lượng, nhất quán DB với file |
| Vì sao chọn | Dump logic đơn giản, chạy theo từng site, chuyển được giữa máy `[SL]` |
| Đánh đổi | RPO bằng chu kỳ backup (ví dụ 24 giờ thì có thể mất tới 24 giờ dữ liệu); dump lớn thì restore chậm (RTO cao); file đính kèm tách khỏi DB nên cần backup chung một thời điểm |
| Bối cảnh 2026 | Quy tắc 3-2-1; backup ngoài máy (object storage, bản sao khác vùng); thử khôi phục định kỳ; dữ liệu cá nhân phải mã hóa/kiểm soát truy cập bản sao `[SL]` |
| Khi nào nên đổi | RPO dưới vài phút: bật binary log, sao chép DB, PITR |

- Bẫy lập luận: "Có file backup là xong". Chưa: backup chưa restore thử thì chưa biết có dùng được; backup nằm cùng đĩa với dữ liệu sẽ mất cùng nhau.
- Phân biệt: backup mã (Git) khác backup dữ liệu (DB + file). Mã khôi phục từ Git; dữ liệu chỉ có ở site.

### QĐ-03.8. Bối cảnh 2026: IaC, GitOps, CI/CD và app AI

| Mục | Nội dung |
|---|---|
| Vấn đề | Vận hành bằng tay qua SSH không kiểm toán, không lặp lại; app AI kéo theo phụ thuộc hệ thống mới |
| Frappe chọn | Bench vẫn là lệnh mệnh lệnh; hướng khai báo đi qua `frappe_docker` (compose, image build) `[DOC]`; danh sách app khi dựng image khai báo bằng file `apps.json` `[CẦN KIỂM]` (trang chính không nhắc) |
| Phương án thay thế | Giữ bench trên VM + Ansible; dùng container + GitOps; dùng SaaS |
| Đánh đổi | Khai báo hóa tăng khả năng tái lập nhưng thêm công cụ cần học |
| Bối cảnh 2026 | Pipeline CI: kiểm thử app, dựng image, chạy `migrate` trên staging, chuyển lên production bằng PR. App AI (embedding, RAG) có thể cần **extension DB** hoặc thư viện hệ thống (ví dụ vector); phải có trong image/máy chủ **trước** khi `migrate`, và backup/restore phải mang theo. Hỗ trợ vector của MariaDB: có từ 11.7 `[TECH]`; mức tương thích với Frappe v15 `[CẦN KIỂM]` |
| Khi nào nên đổi | Khi số lần triển khai/tuần tăng hoặc có yêu cầu kiểm toán thay đổi |

---

## 4. Cấu trúc thư mục bench

```mermaid
flowchart LR
    B["frappe-bench/"] --> A["apps/<br/>mỗi app một repo Git"]
    B --> S["sites/"]
    B --> E["env/<br/>Python virtualenv"]
    B --> C["config/<br/>nginx, supervisor, redis"]
    B --> L["logs/"]
    B --> P["Procfile"]
    S --> S1["apps.txt"]
    S --> S2["common_site_config.json"]
    S --> S3["currentsite.txt"]
    S --> S4["assets/<br/>JS, CSS đã build"]
    S --> S5["site1.local/"]
    S5 --> S51["site_config.json"]
    S5 --> S52["public/files"]
    S5 --> S53["private/files"]
    S5 --> S54["private/backups"]
```
*Hình T03.3. Cấu trúc thư mục bench; ranh giới mã (apps/) và dữ liệu (sites/site/).*
*Nguồn: Tổng hợp [HÌNH] và [DOC]; vị trí `private/backups` cần đối chiếu bằng `ls` trên máy thật [CẦN KIỂM].*

Ý nghĩa thiết kế: `apps/` dùng chung cho mọi site; mọi thứ riêng của một khách nằm dưới `sites/<site>/`. Sao lưu một site là sao lưu DB + thư mục này.

## 5. Vòng đời lệnh

```mermaid
flowchart LR
    A["get-app<br/>lấy mã"] --> B["new-site<br/>tạo site + DB"]
    B --> C["install-app<br/>cài lên site"]
    C --> D["migrate<br/>schema + patch"]
    D --> E["setup production<br/>nginx + supervisor"]
    E --> F["backup<br/>bảo vệ dữ liệu"]
    F --> G["update<br/>nâng cấp định kỳ"]
    G --> F
```
*Hình T03.4. Vòng đời chuẩn, mở rộng thêm bước cập nhật.*
*Nguồn: Khối Typical lifecycle trong [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) [HÌNH]; bước `update` bổ sung theo [DOC].*

Quy tắc ngữ cảnh: cú pháp `bench [--site <site>] <command>`; không có `--site` thì lệnh cấp site dùng `sites/currentsite.txt` (đặt bằng `bench use`) `[HÌNH]`. Phân biệt lệnh cấp bench (`get-app`, `remove-app`, `build`, `start`, `setup`) và cấp site (`install-app`, `uninstall-app`, `migrate`, `backup`, `restore`, `console`, `mariadb`).

---

## 6. Phân tích sơ đồ gốc

| Sơ đồ vẽ `[HÌNH]` | Thực tế / nhận xét | Vì sao cần biết |
|---|---|---|
| `backups/` là thư mục riêng ở tầng tài nguyên | Backup mặc định nằm trong thư mục của site (`sites/<site>/private/backups`) `[CẦN KIỂM]` | Quên ra ngoài máy: cùng đĩa với dữ liệu thì mất cùng |
| Năm nhóm lệnh phẳng, ngang hàng | Thực tế có thứ tự phụ thuộc: app → site → migrate → runtime | Chạy sai thứ tự gây lỗi khó đoán |
| "Control plane" chỉ có bench | Không vẽ `bench init`, `bench update`, `set-maintenance-mode`, `trim-tables` | Hai lệnh đầu là lệnh vận hành thường xuyên nhất |
| `bench migrate`: "Sync DocType JSON to MariaDB" | Còn chạy patch, đồng bộ fixtures, job nền, bản dịch, hook `[DOC]` | Hiểu migrate là một chuỗi bước, có thể lỗi giữa chừng |
| `drop-site` "Delete a site and its database" | Thư mục site được chuyển vào `archived_sites` theo mặc định `[DOC]` | Không phải xóa sạch; vẫn còn dữ liệu trên đĩa |
| `uninstall-app` "Remove an app from a site" | Xóa dữ liệu của app trên site, có backup trước `[DOC]` | Nhãn quá nhẹ so với hậu quả |
| Không vẽ Redis, worker | Bench cũng sinh cấu hình Redis và tiến trình nền | Thiếu một nửa data plane |

## 7. Phân tích lỗi (failure analysis)

| Sự cố | Nguyên nhân / hậu quả | Phát hiện | Khắc phục |
|---|---|---|---|
| `migrate` lỗi giữa chừng | DDL trong MariaDB tự commit (không rollback được toàn bộ) nên có thể một phần bảng đã đổi `[SL]` | Traceback lúc chạy; `logs/`; site báo lỗi sau đó | Restore backup trước migrate, sửa patch, chạy lại trên staging; patch phải viết **idempotent** |
| `bench update` hỏng giữa chừng | Mã đã kéo nhưng build hoặc migrate lỗi; mã và lược đồ lệch | Trang lỗi 500, asset thiếu | Khôi phục mã đúng nhánh/commit (Git), restore DB, chạy lại; ghi lại commit trước khi update `[SL]` |
| Quên `--site` | Lệnh chạy vào site mặc định trong `currentsite.txt` (hoặc báo lỗi nếu không có) | Kiểm tra tên site trong đầu ra | Luôn ghi `--site` trong script; tránh phụ thuộc `bench use` |
| `uninstall-app` nhầm site | Xóa dữ liệu app của site đó | Mất dữ liệu | Restore từ backup tự động do lệnh tạo `[DOC]` |
| Hết dung lượng đĩa do backup | Backup nằm cùng đĩa | Cảnh báo đĩa | Đẩy ra object storage, quay vòng |
| Bỏ Supervisor | Tiến trình chết không tự dậy | `bench doctor` `[HÌNH]` | Bật lại Supervisor/systemd; thêm giám sát |
| Quên build asset sau update | Giao diện thiếu JS/CSS | Console trình duyệt | `bench build` |

## 8. Tình huống thiết kế

**Đề bài:** Công ty có 3 site (kế toán, bán hàng, chi nhánh) trên một bench ERPNext v14, cần lên v15, downtime tối đa 30 phút trong đêm Chủ nhật. Đội có 1 người vận hành.

**Hỏi lại yêu cầu (chế độ Thiết kế):** dữ liệu từng site bao lớn? app tùy chỉnh nào? có staging không? RPO chấp nhận được?

**Quyết định `[SL]`:**
1. Dựng **bench mới song song** (v15) trên cùng máy hoặc máy mới, không nâng cấp tại chỗ. Lý do: bench v14 vẫn chạy làm đường lui.
2. Với từng site: backup DB + file, restore sang staging trên bench v15, chạy `migrate`, đo thời gian và ghi lỗi patch. Lặp lại cho đến khi sạch.
3. Đêm chuyển: bật maintenance mode ở bench cũ, backup lần cuối, restore + migrate lên bench v15, kiểm tra nhanh, đổi Nginx sang bench mới. Nếu lỗi: tắt bench mới, mở lại bench cũ.
4. Nâng từng bước qua phiên bản liên tiếp, không nhảy cách `[CẦN KIỂM theo hướng dẫn nâng cấp ERPNext]`.

**Đánh đổi:** tốn thêm tài nguyên tạm; downtime gói trong thời gian migrate site lớn nhất (đo ở bước 2 để biết có vượt 30 phút không). Nếu vượt: nâng cấp từng site vào các đêm khác nhau, nhưng khi đó ba site phải nằm trên hai bench và bench v14 cần giữ lại thêm một thời gian.

## 9. Minh chứng thực hành

Bảng lệnh chỉ để **kiểm chứng lập luận**; luôn chạy `bench <lệnh> --help` để xác nhận trên phiên bản của bạn.

| Kiểm chứng điều gì | Lệnh |
|---|---|
| Control plane không phục vụ request | `bench --help`; `ss -ltnp` khi chưa `bench start` |
| Hai cấp lệnh (bench/site) | `bench --site site1.local list-apps`; `bench get-app <url>` |
| Migrate đồng bộ lược đồ | Sửa DocType JSON; `bench --site site1.local migrate`; `bench --site site1.local mariadb` rồi `DESCRIBE \`tabSach\`;` |
| Không xóa cột | Xóa một field khỏi JSON; migrate; `DESCRIBE` vẫn thấy cột; `bench trim-tables` để dọn |
| Backup & vị trí | `bench --site site1.local backup --with-files`; `ls sites/site1.local/private/backups/` |
| Maintenance mode | `bench --site site1.local set-maintenance-mode on` |
| Khôi phục | `bench --site site1.local restore <file>.sql.gz` |

## 10. Câu hỏi phản biện

1. Vì sao cần control plane tách khỏi runtime? Nêu một lỗi vận hành mà tách như vậy giúp tránh.
   <details><summary>Gợi ý</summary>Bench không nằm trên đường request; lỗi công cụ quản trị không làm sập người dùng đang truy cập. Lập luận `[SL]`. Mất: giả định một máy chủ, ghi trực tiếp vào đĩa.</details>
2. `uninstall-app` và `remove-app` khác nhau thế nào? Hậu quả của việc tách bench-level và site-level?
   <details><summary>Gợi ý</summary>Site: dữ liệu; bench: mã. Hệ quả: mọi site cùng phiên bản mã; gỡ app phải theo thứ tự site rồi bench.</details>
3. So sánh migration của Frappe với Alembic và Flyway.
   <details><summary>Gợi ý</summary>Frappe: khai báo (JSON) + patch tuần tự, không quay lui. Alembic/Django: chuỗi phiên bản có downgrade. Flyway: SQL đánh số. Frappe hợp tùy biến runtime nhưng mất khả năng rollback.</details>
4. Vì sao migrate không xóa cột? Cái giá là gì?
   <details><summary>Gợi ý</summary>An toàn dữ liệu và patch đọc được giá trị cũ `[DOC]`. Giá: cột mồ côi, bảng phình; dọn bằng `trim-tables` sau khi chắc chắn.</details>
5. Một công ty 20 người, không có DevOps: VM, Docker Compose hay Frappe Cloud? Điều kiện nào làm bạn đổi ý?
   <details><summary>Gợi ý</summary>Thiên về Frappe Cloud hoặc VM + Compose có thuê vận hành. Đổi khi có yêu cầu dữ liệu trong nước, tùy biến sâu hạ tầng, hoặc chi phí SaaS vượt chi phí tự vận hành.</details>
6. `bench update` lỗi sau bước pull mã, trước migrate. Trạng thái hệ thống ra sao, làm gì?
   <details><summary>Gợi ý</summary>Mã mới, lược đồ cũ. Không chạy site; về commit cũ hoặc hoàn tất migrate trên bản sao trước. Cần backup trước update; không có migration ngược.</details>
7. Backup chạy hằng đêm, lưu cùng đĩa. RPO, RTO là bao nhiêu? Còn rủi ro nào?
   <details><summary>Gợi ý</summary>RPO tối đa ~24 giờ; RTO phụ thuộc kích thước dump. Rủi ro: hỏng đĩa mất cả hai; chưa restore thử; DB và file lệch thời điểm.</details>
8. Cài một app AI cần extension DB mà bench trên VM không có. Thứ tự xử lý thế nào?
   <details><summary>Gợi ý</summary>Cài phụ thuộc hệ thống/phiên bản DB phù hợp trước, thử trên staging, rồi `install-app`/`migrate`; đảm bảo backup/restore mang theo dữ liệu vector. Tương thích cụ thể `[CẦN KIỂM]`.</details>
9. Vì sao production không dùng `bench start`? Container có thay đổi lập luận này không?
   <details><summary>Gợi ý</summary>Không tự khởi động lại, gắn terminal, không chịu tải. Với container, restart policy/orchestrator đảm nhận vai trò Supervisor.</details>
10. Quên `--site` khi migrate trên bench có 3 site. Hậu quả và biện pháp thiết kế để phòng?
    <details><summary>Gợi ý</summary>Chạy nhầm site mặc định. Phòng: script luôn truyền `--site`, tách môi trường bằng bench/user khác, quy trình review lệnh.</details>
