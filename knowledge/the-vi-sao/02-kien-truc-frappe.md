# Thẻ 02 – Vì sao kiến trúc Frappe được thiết kế như vậy

> Sơ đồ gốc: [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png)
>
> Quy ước nhãn: `[DOC]` tài liệu/mã nguồn Frappe; `[TECH]` tài liệu công nghệ khác; `[HÌNH]` đọc từ sơ đồ; `[NG]` nguồn ngoài (diễn đàn, blog); `[SL]` suy luận lý do thiết kế (không phải lời nhóm Frappe); `[CẦN KIỂM]` chưa xác minh. Phiên bản mặc định: version-15. Kiểm chứng web ngày 2026-12-01.

## 1. Bài toán hệ thống

Một HTTT doanh nghiệp (ERP) phải cùng lúc đáp ứng:

1. **Toàn vẹn giao dịch:** một chứng từ ghi nhiều bảng (sổ cái, tồn kho, công nợ), hoặc ghi hết, hoặc không ghi gì.
2. **Phản hồi nhanh cho người dùng, nhưng vẫn làm được việc nặng** (gửi hàng nghìn email, tính lại tồn kho).
3. **Nhiều khách hàng/chi nhánh dùng chung hệ thống** mà dữ liệu không lẫn nhau.
4. **Vận hành được bởi đội nhỏ**, không cần đội DevOps lớn.
5. **Mở rộng được** (thêm app, thêm AI) mà không viết lại lõi.

Mỗi thành phần trong Frappe là câu trả lời cho một (hoặc vài) yêu cầu trên. Thẻ này đi từng thành phần theo câu hỏi: *bỏ nó đi thì hỏng gì, còn phương án nào, đánh đổi ra sao.*

```mermaid
flowchart TB
    subgraph Client["Tầng trình bày"]
        Browser["Trình duyệt: Desk, Website"]
        Mobile["Mobile, API client"]
    end
    subgraph Edge["Tầng biên"]
        Nginx["Nginx: reverse proxy, file tĩnh"]
    end
    subgraph App["Tầng ứng dụng"]
        Gunicorn["Gunicorn + Frappe WSGI"]
        SocketIO["Node.js Socket.IO"]
        Worker["Worker RQ"]
        Scheduler["Scheduler"]
    end
    subgraph State["Tầng trạng thái"]
        RedisCache["Redis cache"]
        RedisQueue["Redis queue"]
        Maria["MariaDB: một DB mỗi site"]
        Files["Thư mục file của site"]
    end
    Browser --> Nginx
    Mobile --> Nginx
    Nginx --> Gunicorn
    Nginx --> SocketIO
    Gunicorn --> RedisCache
    Gunicorn --> Maria
    Gunicorn --> RedisQueue
    Scheduler --> RedisQueue
    RedisQueue --> Worker
    Worker --> Maria
    Worker --> RedisQueue
    RedisQueue --> SocketIO
    SocketIO --> Browser
```
*Hình T02.1. Các tầng kiến trúc Frappe ở production (đã bổ sung phần sơ đồ gốc không vẽ).*
*Nguồn: Tổng hợp [DOC] (bench supervisor template, docs realtime), [HÌNH] Frappe.png và [SL].*

Ghi chú: ở production `bench setup supervisor` sinh chương trình cho gunicorn, schedule, worker, socketio, redis-cache, redis-queue [DOC] (bench/config/templates/supervisor.conf). Khi dev, `bench start` chạy Procfile gồm `redis_cache`, `redis_queue`, `web` (`bench serve`), `socketio`, `watch`, `schedule`, `worker` [DOC] (bench/config/templates/Procfile).

---

## 2. Các thẻ quyết định

### QĐ-02.1. Vì sao ERP dùng cơ sở dữ liệu quan hệ ACID, không dùng NoSQL (MongoDB)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Chứng từ kế toán ghi nhiều bảng cùng lúc; báo cáo cần JOIN, tổng hợp; dữ liệu có cấu trúc ổn định và ràng buộc chặt |
| Frappe chọn | RDBMS (MariaDB mặc định). Mỗi DocType là một bảng `tab<DocType>` [DOC] |
| Phương án thay thế | (a) MongoDB/document store; (b) NoSQL + saga/event sourcing; (c) NewSQL (TiDB, CockroachDB) |
| Tiêu chí so sánh | Toàn vẹn nhiều bản ghi, truy vấn báo cáo, độ chín công nghệ, kỹ năng đội ngũ, chi phí vận hành |
| Vì sao chọn | ERP là bài toán giao dịch + báo cáo quan hệ: ACID nhiều bảng và JOIN là yêu cầu cốt lõi, RDBMS cho sẵn [SL] |
| Đánh đổi | Được: toàn vẹn, SQL báo cáo, công cụ BI sẵn. Mất: co giãn ngang khó hơn, đổi lược đồ cần migrate |
| Bối cảnh 2026 | MongoDB đã có giao dịch đa tài liệu, nên "NoSQL không có transaction" không còn đúng tuyệt đối. Nhưng chi phí thiết kế lại báo cáo và ràng buộc vẫn cao. RDBMS nay có cả JSON và vector, nên ít lý do rời RDBMS [SL] |
| Khi nào nên đổi | Dữ liệu chủ yếu là sự kiện/log khối lượng cực lớn, ít JOIN (IoT, clickstream). Khi đó tách kho phân tích riêng, vẫn giữ RDBMS cho lõi giao dịch |

- Bằng chứng: `bench --site <site> mariadb`, rồi `DESCRIBE \`tabToDo\`;` thấy bảng quan hệ thật.
- Liên hệ lý thuyết: DBMS, ACID, TPS/ERP là hệ xử lý giao dịch.
- Bẫy lập luận: "NoSQL nhanh hơn nên tốt hơn". Nhanh ở bài toán nào? ERP cần đúng trước, nhanh sau.

### QĐ-02.2. Vì sao MariaDB? So với PostgreSQL và MySQL

| Mục | Nội dung |
|---|---|
| Vấn đề | Chọn một RDBMS ACID, phổ biến, dễ vận hành, rẻ cho đội nhỏ và khách SME |
| Frappe chọn | MariaDB là mặc định, nằm trong Prerequisites của sơ đồ [HÌNH]. Frappe có chế độ PostgreSQL nhưng ghi là *supported but experimental*, một số tính năng và app bên thứ ba giả định MariaDB [DOC] (docs.frappe.io, trang Database Administration, mục framework-git) |
| Phương án thay thế | PostgreSQL; MySQL; (ngoài phạm vi) SQL Server/Oracle |
| Tiêu chí so sánh | Bảng 2.2 bên dưới |
| Vì sao chọn | Lý do lịch sử không có trong tài liệu. Lý do hợp lý: MariaDB/MySQL là nền LAMP phổ biến, host giá rẻ có sẵn, đội phát triển tối ưu sâu cho một engine nên ổn định [SL] |
| Đánh đổi | Được: ổn định, ERPNext kiểm thử chủ yếu trên đường này, hosting dễ. Mất: hệ extension nghèo hơn PostgreSQL, ít lựa chọn cho vector/GIS/RLS |
| Bối cảnh 2026 | Vector search vào cả hai hệ: MariaDB có kiểu VECTOR từ 11.7, GA ở 11.8 LTS [TECH]; pgvector là extension của PostgreSQL [TECH]. ERPNext trên PostgreSQL: diễn đàn (6-10/2026) nói **không có trong v16**, chỉ ở develop/nightly, chưa cam kết lộ trình [NG] |
| Khi nào nên đổi | Tổ chức đã chuẩn hóa PostgreSQL và có DBA; cần RLS/extension sâu; ERPNext phát hành bản stable hỗ trợ Postgres. Hiện tại: giữ MariaDB cho ERPNext |

| Tiêu chí | MariaDB | PostgreSQL | MySQL |
|---|---|---|---|
| Hỗ trợ trong Frappe | Mặc định, đường chính [DOC] | Framework: experimental [DOC]. ERPNext: chưa có trong v16 stable [NG] `[CẦN KIỂM]` khi v17 ra | Frappe nhắm MariaDB; mức hỗ trợ MySQL `[CẦN KIỂM]` |
| JSON | Có, lưu dạng văn bản (kiểu JSON là bí danh LONGTEXT) `[CẦN KIỂM]` | JSONB, có index GIN [SL] `[CẦN KIỂM]` chi tiết | Kiểu JSON nhị phân `[CẦN KIỂM]` |
| Extension | Ít (storage engine, plugin) | Rất phong phú (PostGIS, pgvector, TimescaleDB...) [SL] | Ít |
| Vector | Kiểu VECTOR, từ 11.7; GA 11.8 LTS; hàm `VEC_DISTANCE_EUCLIDEAN`, `VEC_DISTANCE_COSINE`; không có dot-product [TECH] mariadb.com/kb/en/vector-overview | pgvector: HNSW, IVFFlat; index tới 2.000 chiều (`vector`), `halfvec` 4.000; nằm cùng giao dịch ACID, WAL, PITR [TECH] github.com/pgvector/pgvector | `[CẦN KIỂM]` |
| Row-level security | Không có RLS gốc `[CẦN KIỂM]` | Có RLS [SL] `[CẦN KIỂM]` | Không có gốc `[CẦN KIỂM]` |
| Cộng đồng ERPNext | Lớn nhất, tài liệu và lỗi đã được giải [SL] | Có nhưng ít, một số bản vá cộng đồng (ví dụ frappe_pg, bên thứ ba, chưa kiểm) [NG] | Nhỏ |
| Hosting | Gần như mọi nhà cung cấp, kể cả shared/VPS rẻ [SL] | Managed service phổ biến trên cloud lớn [SL] | Như MariaDB |

- Bằng chứng: `bench new-site demo --db-type postgres` (tùy chọn có trong bench `[CẦN KIỂM]` tên cờ), hoặc `db_type` trong `site_config.json` [DOC].
- Liên hệ lý thuyết: DBMS, tiêu chí lựa chọn công nghệ (TCO, kỹ năng, hệ sinh thái).
- Bẫy lập luận: "MariaDB hơn PostgreSQL". Sai. Chỉ đúng cho **ERPNext hôm nay**, vì mã và kiểm thử nằm ở đó, không phải vì MariaDB tốt hơn tuyệt đối.

### QĐ-02.3. Vì sao cần Redis khi đã có MariaDB? Bỏ Redis thì sao?

| Mục | Nội dung |
|---|---|
| Vấn đề | Có dữ liệu đọc rất nhiều, ghi ít (metadata DocType, session, cấu hình); cần hàng đợi job; cần kênh đẩy sự kiện realtime. Đưa hết vào DB tạo tải đọc lặp và khóa không cần thiết |
| Frappe chọn | Hai Redis riêng: `redis_cache` và `redis_queue` [DOC]. Realtime đi qua kênh pub/sub Redis, Node Socket.IO đăng ký nghe [DOC] docs realtime. Key cache có tiền tố theo site (`db_name`) [DOC] redis_wrapper.py |
| Phương án thay thế | Memcached (cache); hàng đợi trong DB (bảng job, `SELECT ... FOR UPDATE SKIP LOCKED`); cache trong bộ nhớ tiến trình |
| Tiêu chí so sánh | Độ trễ, cấu trúc dữ liệu hỗ trợ (list, pub/sub), tách tải khỏi DB, độ bền dữ liệu, số thành phần phải vận hành |
| Vì sao chọn | Một công nghệ phục vụ ba việc (cache, queue, pub/sub); Memcached không có queue/pub/sub; queue trong DB làm DB vừa là kho giao dịch vừa là bus, cạnh tranh tài nguyên [SL]. Tách hai instance để xóa cache không làm mất hàng đợi [SL] |
| Đánh đổi | Được: nhanh, nhẹ, tách tải. Mất: thêm một dịch vụ phải vận hành; dữ liệu trong Redis có thể mất khi chết nếu không bật persistence, nên job chưa chạy có thể mất `[CẦN KIỂM]` cấu hình AOF/RDB mặc định của bench |
| Bối cảnh 2026 | Redis đổi giấy phép nhiều lần; Valkey là nhánh thay thế mà RQ hỗ trợ (Valkey 7.2+) [TECH] python-rq.org. Cache ngữ nghĩa cho LLM (lưu câu trả lời) cũng đặt ở tầng kiểu này [SL] |
| Khi nào nên đổi | Hệ thống rất nhỏ và không muốn thêm dịch vụ (hàng đợi trong DB chấp nhận được); hoặc cần job bền tuyệt đối, có đảm bảo giao nhận, thì dùng message broker bền hơn |

- Bằng chứng: `cat sites/common_site_config.json` thấy `redis_cache`, `redis_queue`, `redis_socketio` (tên khóa `[CẦN KIỂM]`).
- Liên hệ lý thuyết: caching, tách tải đọc, kiến trúc hướng sự kiện.
- Bẫy lập luận: "Redis là database nên lưu dữ liệu nghiệp vụ". Không. Nguồn sự thật là MariaDB; Redis chỉ chứa dữ liệu tái tạo được hoặc tạm thời.

### QĐ-02.4. Vì sao RQ cho background job? Vì sao tách scheduler và worker?

| Mục | Nội dung |
|---|---|
| Vấn đề | Request web có timeout và giữ tiến trình web; việc nặng và việc định kỳ phải chạy ngoài request |
| Frappe chọn | `frappe.enqueue` đẩy vào RQ trên `redis_queue`; ba hàng đợi mặc định `short`, `default` (timeout 300 s) và `long` (1500 s) [DOC] docs background_jobs, background_jobs.py. Scheduler là tiến trình riêng, đến giờ thì enqueue [DOC] |
| Phương án thay thế | Celery; Kafka; RabbitMQ; bảng job trong DB; cron của hệ điều hành |
| Tiêu chí so sánh | Độ đơn giản, số thành phần, tính năng (retry, lịch, ưu tiên), thông lượng, đảm bảo giao nhận |
| Vì sao chọn | RQ là thư viện Python mỏng chạy trên Redis (đã có sẵn): enqueue, retry, lịch, worker [TECH] python-rq.org. Celery cần cấu hình nhiều hơn; Kafka/RabbitMQ thêm hạ tầng nặng cho khối lượng job của ERP [SL] |
| Đánh đổi | Được: ít hạ tầng, dễ hiểu. Mất: không đảm bảo giao nhận mạnh như broker chuyên dụng, ít tính năng định tuyến/ưu tiên, thông lượng không bằng Kafka. Code thêm retry riêng: Frappe tự thử lại tối đa 5 lần cho lỗi deadlock/timeout [DOC] background_jobs.py |
| Vì sao tách scheduler và worker | Scheduler chỉ *quyết định khi nào* (nhẹ, chỉ nên có đúng một); worker *làm việc* (nặng, nhân bản được theo tải). Nếu gộp, mở rộng worker sẽ nhân đôi job định kỳ [SL] |
| Bối cảnh 2026 | Job gọi LLM, tạo embedding là I/O dài, hợp với `long` queue và worker riêng (xem QĐ-02.9) [SL] |
| Khi nào nên đổi | Cần luồng sự kiện giữa nhiều dịch vụ, phát lại sự kiện, hàng triệu sự kiện/giờ (Kafka); cần đảm bảo giao nhận chặt (RabbitMQ) |

- Bằng chứng: `bench doctor`, `bench --site <site> show-pending-jobs`.
- Lưu ý: `enqueue_after_commit=True` để job chỉ vào hàng đợi **sau khi** giao dịch DB commit, tránh worker chạy trước khi dữ liệu có mặt [DOC] background_jobs.py.
- Liên hệ lý thuyết: xử lý bất đồng bộ, batch vs online processing.
- Bẫy lập luận: "Có Redis thì job không bao giờ mất". Job pending nằm trong Redis; Redis chết không persistence thì mất.

### QĐ-02.5. Vì sao Nginx + Gunicorn (WSGI, worker đồng bộ), không để app server phục vụ trực tiếp? So với ASGI/async

| Mục | Nội dung |
|---|---|
| Vấn đề | Phục vụ file tĩnh hiệu quả, chịu nhiều kết nối chậm, che giấu app server, định tuyến nhiều site, và chạy mã Python nghiệp vụ |
| Frappe chọn | Nginx đứng trước, chuyển request động tới Gunicorn (`-w <số worker> -t <timeout>`, không đặt `--threads`) [DOC] supervisor.conf. Ứng dụng là WSGI. Dev dùng `bench serve` |
| Phương án thay thế | App server trực tiếp; Gunicorn/Uvicorn + ASGI (FastAPI, Django async); Caddy/Traefik thay Nginx |
| Tiêu chí so sánh | Đơn giản của mô hình lập trình, thông lượng với I/O chờ, cô lập lỗi, hiệu năng file tĩnh |
| Vì sao chọn | Mã ERP chủ yếu đồng bộ và tuần tự (kiểm quyền, ghi DB, hook); mỗi request một tiến trình dễ suy luận, lỗi một request không kéo cả tiến trình khác. Nginx giỏi file tĩnh và đệm kết nối chậm [SL] |
| Đánh đổi | Được: mô hình đơn giản, ít lỗi race. Mất: số request đồng thời bị chặn bởi số worker; một request chờ LLM 30 giây giữ cả worker, nên việc chậm phải đẩy sang job |
| Bối cảnh 2026 | Gọi LLM là I/O chờ rất lâu, làm lộ điểm yếu của worker đồng bộ. Cách giải: gọi qua background job, hoặc stream qua realtime, không tự chuyển cả lõi sang async [SL] |
| Khi nào nên đổi | Có endpoint chờ I/O lâu, nhiều kết nối đồng thời (streaming, websocket); khi đó tách dịch vụ ASGI riêng, không viết lại lõi ERP |

- Bẫy lập luận: "Async luôn nhanh hơn". Với mã CPU và DB đồng bộ, async không tăng thông lượng, còn khó debug hơn.

### QĐ-02.6. Vì sao realtime dùng Socket.IO trên Node riêng, không dùng Python?

| Mục | Nội dung |
|---|---|
| Vấn đề | Server phải chủ động đẩy tin tới trình duyệt (thông báo, tiến trình job, cập nhật form) qua kết nối giữ lâu |
| Frappe chọn | Tiến trình Node chạy song song web server; Python publish qua Redis pub/sub, Node chuyển tiếp tới client. Mỗi site một namespace `/{site}`; xác thực gọi lại web server chính [DOC] docs realtime |
| Phương án thay thế | Websocket bằng Python (Channels/ASGI); Server-Sent Events; polling; dịch vụ ngoài (Pusher, Ably) |
| Tiêu chí so sánh | Chi phí giữ nhiều kết nối, tách khỏi worker WSGI, độ chín thư viện, độ phức tạp |
| Vì sao chọn | Worker WSGI bị chiếm bởi mỗi kết nối giữ lâu; Node xử lý hàng nghìn kết nối nhàn rỗi rẻ; Socket.IO là thư viện trưởng thành. Tài liệu nói rõ "Socket.IO cần Node server" [DOC]; lý do ưu tiên Node hơn Python là suy luận [SL] |
| Đánh đổi | Được: tách tải kết nối dài khỏi Gunicorn. Mất: thêm runtime Node phải cài và vận hành; thêm một tiến trình dễ cấu hình sai (proxy websocket trong Nginx) |
| Bối cảnh 2026 | Stream câu trả lời LLM từng token cần kênh này (hoặc SSE) [SL] |
| Khi nào nên đổi | Cần lên hàng chục nghìn kết nối, đa vùng: dịch vụ realtime tách riêng/managed |

- Bẫy lập luận: "Python làm realtime không được". Được, nhưng phải chạy trên mô hình ASGI, khác mô hình WSGI của lõi.

### QĐ-02.7. Vì sao multi-tenant kiểu mỗi site một database?

| Mục | Nội dung |
|---|---|
| Vấn đề | Nhiều khách hàng/công ty dùng chung một bản cài mà dữ liệu không rò sang nhau |
| Frappe chọn | Một bench phục vụ nhiều site; mỗi site một database, `site_config.json`, thư mục file riêng. Dùng chung mã app, tiến trình web/worker, Redis (key có tiền tố site) [DOC] [HÌNH] khối bench-instance |
| Phương án thay thế | Shared schema + cột `tenant_id`; schema-per-tenant (một DB, nhiều schema); một instance riêng mỗi tenant (container/VM) |
| Tiêu chí so sánh | Bảng 2.7 |
| Vì sao chọn | Cô lập mạnh ở mức DB, không phải nhớ thêm điều kiện `tenant_id` vào mọi truy vấn của mọi app bên thứ ba; backup/khôi phục/xóa một tenant là thao tác trên một DB [SL] |
| Đánh đổi | Được: cô lập, backup từng site. Mất: số DB tăng theo số tenant; mọi site trong bench phải cùng phiên bản app; migrate chạy từng site |
| Bối cảnh 2026 | Dữ liệu cá nhân (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP) và yêu cầu dữ liệu ở trong nước khiến cô lập theo tenant có giá trị. Với RAG, mỗi site có kho vector riêng thì không rò embedding chéo tenant [SL] |
| Khi nào nên đổi | Hàng chục nghìn tenant rất nhỏ (SaaS đại chúng): shared schema rẻ hơn. Tenant cần nâng cấp phiên bản khác nhau: tách bench |

| Tiêu chí | DB mỗi tenant (Frappe) | Shared schema + `tenant_id` | Schema mỗi tenant |
|---|---|---|---|
| Cô lập dữ liệu | Mạnh, ở mức DB | Yếu: một truy vấn thiếu điều kiện là rò | Trung bình |
| Chi phí hạ tầng | Cao hơn khi nhiều tenant nhỏ | Thấp nhất | Trung bình |
| Migrate lược đồ | Chạy từng site, cô lập sự cố | Một lần cho tất cả, rủi ro dồn một chỗ | Từng schema |
| Backup / khôi phục một tenant | Dễ (dump một DB) | Khó (lọc theo `tenant_id`) | Trung bình |
| Noisy neighbor | Vẫn có nếu chung server MariaDB và worker | Nặng nhất | Trung bình |
| Tùy biến theo tenant | Dễ (Custom Field mỗi site) | Khó | Trung bình |

*Các đánh giá trong bảng là [SL].*

- Bằng chứng: `ls sites/`, `bench --site a.local mariadb -e "SELECT DATABASE()"`; mỗi site một tên DB khác nhau.
- Bẫy lập luận: "Mỗi site một database nên không bao giờ tranh tài nguyên". Sai: chung CPU, worker, Redis, server MariaDB.

### QĐ-02.8. Vì sao Frappe là monolith modular? Khi nào nên tách microservices?

| Mục | Nội dung |
|---|---|
| Vấn đề | Các module ERP (bán, mua, kho, kế toán) chia sẻ giao dịch và dữ liệu chặt; đội nhỏ cần triển khai đơn giản |
| Frappe chọn | Một bench, nhiều app (frappe, erpnext, app tùy biến) trong cùng tiến trình, nối bằng `hooks.py`, cùng DB trong một transaction [DOC] |
| Phương án thay thế | Microservices theo miền (mỗi module một dịch vụ + DB riêng); modular monolith có ranh giới cứng; serverless |
| Tiêu chí so sánh | Toàn vẹn giao dịch xuyên module, độ phức tạp vận hành, kích thước đội, nhu cầu co giãn độc lập |
| Vì sao chọn | Submit một Sales Invoice chạm kho, sổ cái, công nợ trong một giao dịch; tách dịch vụ biến nó thành giao dịch phân tán (saga, nhất quán cuối cùng) mà ERP khó chấp nhận [SL] |
| Đánh đổi | Được: ACID đơn giản, triển khai một khối. Mất: mọi module chung vòng đời triển khai; co giãn theo chiều ngang phải nhân cả khối; ranh giới module dựa vào kỷ luật, không do hệ thống ép |
| Bối cảnh 2026 | Xu hướng "modular monolith" quay lại; các thành phần AI (vector, LLM gateway) là ứng viên tách đầu tiên vì tải và vòng đời khác ERP [SL] |
| Khi nào nên đổi | Một module cần co giãn riêng (cổng thanh toán, tìm kiếm, AI); nhiều đội độc lập; yêu cầu triển khai độc lập. Tách *dịch vụ bên cạnh*, giữ lõi giao dịch nguyên khối |

- Liên hệ lý thuyết: kiến trúc nhiều tầng, khả năng mở rộng (extensibility), tích hợp HTTT.
- Bẫy lập luận: "Microservices hiện đại hơn nên tốt hơn". Hiện đại không phải tiêu chí; ràng buộc giao dịch mới là tiêu chí.

### QĐ-02.9. Bối cảnh 2026: thêm thành phần AI vào kiến trúc này đặt ở đâu?

| Mục | Nội dung |
|---|---|
| Vấn đề | Thêm hỏi đáp RAG, tóm tắt, gợi ý trên dữ liệu ERP mà không làm hỏng giao dịch và phân quyền |
| Phương án đặt | (a) Vector trong chính DB giao dịch (MariaDB Vector, hoặc pgvector nếu chạy Postgres); (b) kho vector riêng (đồng bộ qua job); (c) dịch vụ AI ngoài, gọi qua API |
| Quy tắc đặt chỗ | Embedding: **RQ job** (`long` queue), kích hoạt từ `doc_events` sau commit. Gọi LLM: job nền hoặc stream qua Socket.IO, không chặn worker Gunicorn. Kiểm quyền: truy vấn vector phải lọc theo quyền của user [SL] |
| Đánh đổi | (a) đơn giản, cùng ACID, nhưng tải vector đè lên DB giao dịch; (b) co giãn riêng, nhưng phải đồng bộ và nhân đôi quyền; (c) nhanh triển khai, nhưng dữ liệu rời hệ thống (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP) |
| Khi nào nên đổi | Dữ liệu vượt vài triệu vector hoặc tải tìm kiếm làm chậm giao dịch thì chuyển (a) sang (b) |

Chi tiết (so MariaDB Vector và pgvector, luồng RAG, phân quyền RAG, pháp lý): xem [thẻ 06](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md). Ghi chú: ngưỡng "vài triệu vector" là phỏng đoán `[CẦN KIỂM]`.

---

## 3. Hai luồng cốt lõi

```mermaid
sequenceDiagram
    participant B as "Trình duyệt"
    participant N as "Nginx"
    participant G as "Gunicorn + Frappe"
    participant R as "Redis cache"
    participant M as "MariaDB của site"
    B->>N: "GET /api/resource/ToDo"
    N->>G: "chuyển request động"
    G->>G: "xác định site theo Host"
    G->>R: "đọc metadata, session"
    G->>G: "kiểm tra quyền"
    G->>M: "SELECT từ tabToDo"
    M-->>G: "các dòng dữ liệu"
    G-->>N: "JSON"
    N-->>B: "JSON"
```
*Hình T02.2. Luồng một request REST ở production: xử lý đồng bộ trong một worker Gunicorn.*
*Nguồn: Tổng hợp [DOC] và [SL].*

```mermaid
sequenceDiagram
    participant G as "Request hoặc Scheduler"
    participant Q as "Redis queue"
    participant W as "Worker RQ"
    participant M as "MariaDB"
    participant S as "Socket.IO"
    G->>M: "ghi dữ liệu, commit"
    G->>Q: "enqueue sau commit"
    G-->>G: "trả lời ngay, không chờ"
    W->>Q: "lấy job"
    W->>M: "xử lý, ghi dữ liệu"
    W->>Q: "publish_realtime qua Redis"
    Q->>S: "chuyển sự kiện"
    S-->>G: "đẩy tới trình duyệt (nếu cần)"
```
*Hình T02.3. Luồng background job và báo tiến trình realtime.*
*Nguồn: Tổng hợp [DOC] (background_jobs, realtime) và [HÌNH] khối Scheduling Layer.*

---

## 4. Phân tích sơ đồ gốc Frappe.png

Sơ đồ vẽ đúng: bench là control plane (đường nét đứt cam "manages"), các tầng Configuration / Multi-Tenant / Scheduling, các site dưới bench-instance, Prerequisites gồm mariadb, nodejs, nginx, wkhtmltopdf, fail2ban [HÌNH].

| Sơ đồ vẽ | Thực tế | Vì sao cần biết |
|---|---|---|
| "Request Queue: Async request buffering" giữa UI và Scheduling | Request HTTP đi Nginx rồi Gunicorn và được xử lý **đồng bộ**. Hàng đợi Redis chỉ dành cho background job | Hội đồng hỏi "request có xếp hàng Redis không?": không |
| Prerequisites không có Redis | Redis bắt buộc (cache, queue, realtime) [DOC] | Thiếu Redis thì cache, job, realtime hỏng. Xem QĐ-02.3 |
| Không vẽ Gunicorn, Supervisor, Socket.IO riêng | Có ở production | Phân biệt dev (`bench start`) và production |
| Hai bench-instance cùng chứa site 1..6 | Minh họa: nhiều bench mỗi bench nhiều site | Dùng cho tình huống 5.1 |
| Mũi tên 6: queue "hands jobs to the scheduler" | Chiều thực tế: scheduler đẩy job vào queue, worker lấy ra | Tránh đảo vai trò |
| Mũi tên 4: "bench start brings up UI layer" | `bench start` chỉ dùng dev; production dùng Supervisor/systemd | Xem [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/03-bench-cli.md) |

*Nguồn: [SL] đối chiếu [HÌNH] với [DOC].*

---

## 5. Phân tích lỗi (failure analysis)

| Thành phần hỏng / sai | Triệu chứng | Phát hiện bằng | Khắc phục |
|---|---|---|---|
| Redis cache chết | Lỗi hoặc chậm toàn hệ thống; đăng nhập/metadata thất thường | Log web, `redis-cli ping` | Khởi động lại Redis; cache tái tạo được từ DB. `bench clear-cache` |
| Redis queue chết / mất dữ liệu | Job không chạy, job pending có thể mất | `bench doctor`, `show-pending-jobs` | Khởi động lại; bật persistence; job định kỳ tự sinh lại, job một lần phải enqueue lại `[CẦN KIỂM]` |
| Worker chết | Email không gửi, báo cáo nền không ra; hàng đợi dài dần | `bench doctor`, trạng thái Supervisor | Khởi động lại worker; thêm worker nếu quá tải |
| Scheduler tắt | Job định kỳ không chạy, **không báo lỗi** | `bench doctor`, `bench --site <site> enable-scheduler` | Bật scheduler; giám sát |
| DB chậm | Mọi request chậm, worker Gunicorn cạn, timeout | Slow query log, `SHOW PROCESSLIST` | Index, tối ưu truy vấn, tăng tài nguyên; đẩy việc nặng sang job |
| Nginx sai cấu hình | 502/404, file tĩnh không có, websocket đứt, nhầm site | Log Nginx, `nginx -t` | `bench setup nginx` sinh lại (sửa tay bị ghi đè); kiểm proxy websocket |
| Gunicorn hết worker | Request xếp hàng, timeout | Log, số worker | Tăng `gunicorn_workers`, chuyển việc chậm sang job |
| Socket.IO chết | Tiến trình/thông báo không cập nhật, nhưng nghiệp vụ vẫn đúng | Log socketio | Khởi động lại; hệ thống vẫn dùng được (suy giảm nhẹ nhàng) [SL] |

---

## 6. Tình huống thiết kế

### 6.1. Công ty 200 chi nhánh: một bench hay nhiều bench?

Câu hỏi làm rõ trước: 200 chi nhánh là **một pháp nhân** hay 200 pháp nhân? Cần báo cáo hợp nhất không? Nhiều chi nhánh làm việc cùng giờ cao điểm không? Có yêu cầu tách dữ liệu pháp lý?

**Quyết định gợi ý:**
- Một pháp nhân, cần báo cáo hợp nhất: **một site**, dùng Company/Branch/Cost Center và phân quyền theo chi nhánh (xem thẻ 05). Không tách 200 site, vì khi đó mất báo cáo hợp nhất và phải đồng bộ danh mục.
- 200 pháp nhân độc lập: nhiều site; gom vào **vài bench** theo phiên bản/độ quan trọng, không 1 bench 200 site (cùng phiên bản app, một lần `bench update` chạm tất cả, noisy neighbor) [SL].
- Mức tải: tách MariaDB và Redis ra máy riêng; nhiều worker Gunicorn; worker `long` riêng cho báo cáo.

**Đánh đổi:** một site đơn giản và hợp nhất dễ, nhưng một sự cố ảnh hưởng toàn công ty; nhiều bench cô lập tốt hơn, tốn vận hành hơn. Số "vài bench" là ví dụ minh họa, không phải ngưỡng chính thức [SL].

### 6.2. Thêm chatbot RAG hỏi đáp dữ liệu ERPNext

- **Embedding lưu ở đâu?** Giai đoạn đầu (ít dữ liệu): cùng DB của site (MariaDB Vector từ 11.8 LTS [TECH]) giữ một nguồn sự thật. Dữ liệu lớn hoặc cần Postgres: kho vector riêng (pgvector) đồng bộ qua job.
- **Tạo embedding:** `doc_events` (`on_update`) sau commit rồi `frappe.enqueue(..., queue="long", enqueue_after_commit=True)`.
- **Gọi LLM:** job nền hoặc stream Socket.IO. Không gọi đồng bộ trong Gunicorn.
- **Phân quyền:** lọc kết quả vector theo quyền của user trước khi đưa vào prompt (thẻ 05, 06).
- **Dữ liệu cá nhân:** gửi LLM ngoài là chuyển dữ liệu ra ngoài hệ thống: che/ẩn danh hoặc dùng mô hình nội bộ (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP).

---

## 7. Minh chứng thực hành

| Mục đích | Lệnh |
|---|---|
| Xem tiến trình dev | `cat Procfile` |
| Xem cấu hình bench / site | `cat sites/common_site_config.json`, `cat sites/<site>/site_config.json` |
| Kiểm job/worker | `bench doctor`, `bench --site <site> show-pending-jobs` |
| Xem DB của site | `bench --site <site> mariadb`, rồi `SHOW TABLES;` |

```python
# bench --site site1.local console
frappe.enqueue("frappe.utils.now", queue="short")
```

---

## 8. Câu hỏi phản biện

1. Vì sao ERP cần ACID? NoSQL dùng được không?
   <details><summary>Gợi ý</summary>Chứng từ ghi nhiều bảng phải nguyên tử; báo cáo cần JOIN. Document DB hiện có giao dịch đa tài liệu nhưng phải thiết kế lại báo cáo/ràng buộc. Dùng NoSQL cho log/sự kiện, giữ RDBMS cho lõi giao dịch.</details>
2. Đổi sang PostgreSQL được gì, mất gì? ERPNext chạy được chưa?
   <details><summary>Gợi ý</summary>Được: extension (pgvector, PostGIS), JSONB, RLS. Mất: đường chính ERPNext. Framework: experimental [DOC]; ERPNext: không có trong v16, chỉ develop/nightly [NG]. Hiện giữ MariaDB; nâng cấp lên MariaDB 11.8 nếu cần vector.</details>
3. Bỏ Redis thì sao?
   <details><summary>Gợi ý</summary>Cache metadata/session mất, DB bị đọc lặp; job không có hàng đợi; realtime không có kênh. Có thể thay queue bằng bảng job trong DB cho hệ rất nhỏ, đổi lại tải lên DB.</details>
4. Vì sao RQ mà không Celery/Kafka?
   <details><summary>Gợi ý</summary>Redis đã có, RQ mỏng, đủ cho job ERP. Celery thêm cấu hình, Kafka thêm hạ tầng. Đổi khi cần giao nhận chặt, phát lại sự kiện, thông lượng rất lớn.</details>
5. Vì sao tách scheduler và worker?
   <details><summary>Gợi ý</summary>Scheduler chỉ có một; worker nhân bản. Gộp thì nhân worker sẽ nhân job định kỳ.</details>
6. Vì sao Gunicorn đồng bộ? Có nên chuyển async?
   <details><summary>Gợi ý</summary>Mã nghiệp vụ tuần tự, đơn giản dễ suy luận. Async chỉ lợi với I/O chờ lâu như LLM; đẩy việc đó sang job hoặc dịch vụ riêng.</details>
7. Vì sao Socket.IO chạy trên Node riêng?
   <details><summary>Gợi ý</summary>Giữ kết nối dài làm cạn worker WSGI; Node xử lý nhiều kết nối nhàn rỗi rẻ. Python publish qua Redis. Lý do ưu tiên Node là suy luận [SL].</details>
8. Vì sao mỗi site một database? Khi nào không hợp?
   <details><summary>Gợi ý</summary>Cô lập, backup/xóa từng tenant, không cần `tenant_id` trong mọi truy vấn. Không hợp khi hàng chục nghìn tenant nhỏ: chi phí DB tăng, shared schema rẻ hơn.</details>
9. Frappe monolith, có nên tách microservices?
   <details><summary>Gợi ý</summary>Giao dịch xuyên module cần ACID; tách thành saga phức tạp. Chỉ tách dịch vụ bên cạnh có tải/vòng đời riêng (AI, thanh toán).</details>
10. Request HTTP có xếp hàng qua Redis queue không?
    <details><summary>Gợi ý</summary>Không. Nginx chuyển tới Gunicorn, xử lý đồng bộ. Redis queue chỉ cho background job. Sơ đồ gốc đơn giản hóa chỗ này.</details>
