# Thẻ 06. Frappe trong kỷ nguyên AI: vector, RAG, LLM trên một HTTT ERP

> Phiên bản mặc định: Frappe/ERPNext **version-15**. Thời điểm xác minh nguồn: 12/2026. Lĩnh vực này đổi nhanh, hãy kiểm lại trước khi dùng cho đồ án thật.

**Quy ước nhãn** (theo `rules/01-nguon-trich-dan.md`)

| Nhãn | Nghĩa |
|---|---|
| `[DOC]` | Tài liệu chính thức hoặc mã nguồn Frappe/ERPNext (docs.frappe.io, github.com/frappe) |
| `[TECH]` | Tài liệu chính thức của công nghệ khác (MariaDB, pgvector, MCP...) |
| `[HÌNH]` | Đọc từ sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) |
| `[SL]` | Suy luận về lý do thiết kế, đánh đổi |
| `[NG]` | Nguồn ngoài (diễn đàn, blog, repo cộng đồng), có link |
| `[CẦN KIỂM]` | Chưa xác minh được |

Sơ đồ gốc: [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png)

---

## 1. Bài toán hệ thống

Một doanh nghiệp đã chạy ERP (ở đây là ERPNext trên Frappe) muốn thêm ba năng lực "thông minh":

1. **Chatbot hỏi đáp trên dữ liệu ERP**: "Tồn kho mã SP-001 còn bao nhiêu?", "Khách hàng A đang nợ bao nhiêu, quá hạn mấy ngày?", "Chính sách đổi trả hàng là gì?".
2. **Tìm kiếm ngữ nghĩa sản phẩm**: gõ "ghế cho dân văn phòng ngồi lâu" vẫn ra "ghế công thái học", dù từ khóa không trùng.
3. **Trợ lý tạo chứng từ**: "Tạo báo giá cho công ty B gồm 10 cái SP-001" và hệ thống soạn bản nháp để người dùng duyệt.

Với người thiết kế HTTT, đây không phải bài toán "gắn chatbot". Đây là bài toán **thêm một kênh truy cập dữ liệu mới** vào HTTT, và kênh đó phải giữ nguyên các đảm bảo cũ: toàn vẹn (ACID), phân quyền, truy vết (audit), tuân thủ pháp lý dữ liệu cá nhân. Câu hỏi thiết kế đi từ đây: dữ liệu nào đi đường nào, vector lưu ở đâu, ai là "danh tính" khi AI truy vấn, dữ liệu có rời hạ tầng hay không.

### 1.1. Năm khái niệm nền (giải thích ngắn)

| Khái niệm | Hiểu ngắn cho người học HTTT | Ví dụ ERP |
|---|---|---|
| **Embedding** | Mô hình biến một đoạn văn thành dãy số (vector) sao cho văn bản gần nghĩa thì vector gần nhau | Mô tả sản phẩm thành vector 1536 chiều |
| **Vector search** (tìm kiếm vector, ANN) | Tìm k vector gần nhất với vector câu hỏi, thường dùng chỉ mục xấp xỉ (HNSW, IVFFlat) | "Ghế ngồi lâu" gần "ghế công thái học" |
| **RAG** (Retrieval-Augmented Generation) | Truy hồi đoạn văn liên quan trước, nhét vào prompt, rồi để LLM trả lời dựa trên đoạn đó | Hỏi chính sách đổi trả, LLM trả lời từ văn bản chính sách |
| **Function calling / tool use** | LLM không tự làm mà trả về "hãy gọi hàm X với tham số Y"; ứng dụng thực thi và trả kết quả lại cho LLM | LLM yêu cầu `get_stock(item="SP-001")`, hệ thống chạy với quyền user |
| **MCP** (Model Context Protocol) | Giao thức mở chuẩn hóa cách ứng dụng AI kết nối công cụ và nguồn dữ liệu (server khai báo tool, client AI gọi) `[TECH]` modelcontextprotocol.io | Một "MCP server" của ERP cho Claude Desktop gọi tool đọc ERPNext |

Lưu ý nền: LLM sinh văn bản theo xác suất, **không phải cơ sở dữ liệu**. Nó có thể bịa số. Vì thế mọi con số nghiệp vụ phải đến từ truy vấn có cấu trúc, không từ "trí nhớ" của mô hình `[SL]`.

---

## 2. Sơ đồ tổng quan: kiến trúc mục tiêu

```mermaid
flowchart TB
    subgraph Client["Tang giao dien"]
        Desk["Desk / Widget chat"]
        MCPClient["Ung dung AI ngoai<br/>qua MCP"]
    end
    subgraph FrappeSite["Frappe site - nguon su that"]
        API["REST API + kiem quyen<br/>frappe.get_list"]
        Hooks["doc_events<br/>on_update / on_trash"]
        Orchestrator["Orchestrator AI<br/>(app Frappe tuy chinh)"]
        AuditLog["AI Audit Log<br/>(DocType)"]
        MariaDB[("MariaDB<br/>du lieu giao dich")]
    end
    subgraph Async["Tang nen"]
        Redis["Redis Queue"]
        Worker["Worker embedding<br/>frappe.enqueue"]
    end
    subgraph AIZone["Vung AI"]
        VStore[("Vector store<br/>pgvector / MariaDB Vector / Qdrant")]
        Gateway["LLM Gateway<br/>an PII, gioi han token, log"]
        LLM["LLM<br/>API ngoai hoac tu host"]
    end
    Desk --> Orchestrator
    MCPClient --> API
    Orchestrator --> API
    Orchestrator --> VStore
    Orchestrator --> Gateway
    Gateway --> LLM
    API --> MariaDB
    Orchestrator --> AuditLog
    Hooks --> Redis
    Redis --> Worker
    Worker --> MariaDB
    Worker --> Gateway
    Worker --> VStore
```
*Hình T06.1. Kiến trúc mục tiêu: Frappe là nguồn sự thật; embedding tính nền; mọi lời gọi LLM đi qua một gateway.*
*Nguồn: Thiết kế tổng hợp `[SL]`, đặt vào kiến trúc của docs/architect/Frappe.png `[HÌNH]` (khối Scheduling Layer, Jobs queue, Background workers, mariadb).*

Đọc sơ đồ: đường **đọc số liệu** đi qua API có kiểm quyền vào MariaDB; đường **đọc văn bản** đi qua vector store; đường **nạp vector** đi từ hook → hàng đợi → worker. Vector store chỉ là **chỉ mục dẫn xuất**, mất thì dựng lại được từ MariaDB `[SL]`.

---

## 3. Các thẻ quyết định

### QĐ-06.1. Dữ liệu ERP có cấu trúc: RAG trên văn bản hay truy vấn có cấu trúc?

| Mục | Nội dung |
|---|---|
| Vấn đề | Chatbot phải trả lời đúng số liệu (tồn kho, công nợ) và cả câu hỏi ngôn ngữ tự nhiên về chính sách, mô tả. Hai loại dữ liệu có bản chất khác nhau |
| Frappe chọn | Frappe không có sẵn lớp RAG trong lõi. Có REST API và `frappe.get_list` áp quyền theo user `[DOC]` docs.frappe.io. Phần AI do app thêm vào (xem QĐ-06.7) |
| Phương án thay thế | (a) RAG trên bản "phẳng hóa" của mọi bản ghi; (b) text-to-SQL: LLM sinh SQL; (c) function calling gọi API/`get_list` có tham số; (d) kết hợp: (c) cho số liệu + RAG cho văn bản |
| Tiêu chí so sánh | Độ chính xác số liệu, an toàn quyền, chi phí, khả năng kiểm toán, độ phủ câu hỏi tự do |
| Vì sao chọn | Khuyến nghị **(d)**. Số liệu là dữ liệu có cấu trúc, thay đổi liên tục, cần chính xác tuyệt đối: truy vấn trực tiếp, không "nhớ" trong vector. Văn bản dài (chính sách, mô tả, ghi chú, email) mới hợp RAG `[SL]` |
| Đánh đổi | (c) cần định nghĩa trước tập tool, câu hỏi ngoài tập tool thì không trả lời được. (b) linh hoạt nhưng rủi ro SQL sai/độc hại, lách quyền. (a) số liệu cũ ngay sau khi sinh vector, dễ bịa |
| Bối cảnh 2026 | Function calling và MCP đã thành chuẩn thực tế ở các nhà cung cấp LLM `[TECH]` modelcontextprotocol.io. Một số app Frappe chọn hướng text-to-query có RAG trên schema (ví dụ changAI, xem QĐ-06.7) |
| Khi nào nên đổi | Khi số câu hỏi báo cáo tùy biến quá nhiều để định nghĩa tool: cân nhắc text-to-query **chỉ chạy bằng quyền user, chỉ đọc**, qua lớp `get_list`/Report Builder, không chạy SQL thô |

- Bằng chứng: bảng quyết định theo loại câu hỏi.

| Loại câu hỏi | Đường xử lý | Lý do |
|---|---|---|
| "Tồn kho SP-001?" | Tool `get_stock_balance` → API Frappe | Số liệu, cần đúng và có quyền |
| "Công nợ khách A?" | Tool `get_customer_outstanding` → `get_list` | Số liệu nhạy cảm, kiểm quyền |
| "Chính sách đổi trả?" | RAG trên tài liệu chính sách | Văn bản dài |
| "Sản phẩm giống ghế X?" | Vector search trên mô tả | Ngữ nghĩa |
| "Tạo báo giá..." | Tool tạo bản **nháp** (docstatus 0), người duyệt submit | Giữ kiểm soát chứng từ |

- Liên hệ lý thuyết HTTT: phân biệt **dữ liệu có cấu trúc / phi cấu trúc**; TPS (giao dịch) so với DSS (hỗ trợ ra quyết định).
- Bẫy lập luận: "Cứ đổ hết dữ liệu ERP vào vector DB rồi hỏi." Sai: số liệu cũ, mất quan hệ giữa bảng, phép tính tổng/đếm do LLM làm không đáng tin.

### QĐ-06.2. Lưu vector ở đâu?

| Mục | Nội dung |
|---|---|
| Vấn đề | Cần kho lưu embedding và truy vấn k-lân-cận nhanh, có lọc theo metadata và quyền |
| Frappe chọn | Không có sẵn kho vector trong lõi `[CẦN KIỂM]` (docs.frappe.io không mô tả). DocType không có kiểu field vector `[CẦN KIỂM]` |
| Phương án thay thế | (a) PostgreSQL + pgvector; (b) MariaDB Vector; (c) vector DB riêng (Qdrant, Milvus, Weaviate, Chroma); (d) dịch vụ cloud |
| Tiêu chí so sánh | Thành phần vận hành thêm, đồng bộ dữ liệu, lọc metadata/quyền, hiệu năng, chi phí, khả năng với Frappe |
| Vì sao chọn | Khuyến nghị có điều kiện (xem bảng dưới): mặc định thử **(b) MariaDB Vector** nếu bản MariaDB đạt yêu cầu và quy mô nhỏ-vừa, vì không thêm thành phần; khi cần quy mô lớn/lọc phức tạp thì **(a) hoặc (c) tách riêng**, đồng bộ qua job nền `[SL]` |
| Đánh đổi | Gộp một DB: ít vận hành nhưng chung tài nguyên với OLTP. Tách riêng: thêm hệ thống, thêm độ trễ đồng bộ, nhưng cô lập tải và dùng được tính năng chuyên dụng |
| Bối cảnh 2026 | MariaDB Vector: giới thiệu ở Community Server 11.7, **GA từ 11.8** (LTS đầu tiên có); Enterprise có từ 11.4.5-3 `[TECH]` mariadb.com/kb/en/vector-overview. pgvector 0.8.7 `[TECH]` github.com/pgvector/pgvector |
| Khi nào nên đổi | Truy vấn vector làm chậm giao dịch ERP; số vector vượt khả năng một node; cần lọc phức tạp theo quyền/tenant |

**Xác minh MariaDB Vector** `[TECH]` https://mariadb.com/kb/en/vector-overview/ :
- Có kiểu `VECTOR(N)`, chỉ mục `VECTOR INDEX`, hàm `VEC_DISTANCE` (và `VEC_DISTANCE_EUCLIDEAN`, `VEC_DISTANCE_COSINE`). Chỉ mục hỗ trợ khoảng cách euclidean (mặc định) hoặc cosine; **không có dot product**.
- Ví dụ trong tài liệu dùng `VECTOR(1536)`. Giới hạn số chiều tối đa: trang không nêu `[CẦN KIỂM]`.

**Xác minh pgvector** `[TECH]` https://github.com/pgvector/pgvector :
- Chỉ mục HNSW và IVFFlat; toán tử `<->` (L2), `<=>` (cosine), `<#>` (tích trong âm). Giới hạn chỉ mục: `vector` tối đa 2.000 chiều, `halfvec` 4.000.
- Lọc: với chỉ mục xấp xỉ, **bộ lọc áp sau khi quét chỉ mục**, bộ lọc chọn lọc cao có thể trả thiếu kết quả; có `iterative_scan`, partial index, partitioning.

| Tiêu chí | (a) PostgreSQL + pgvector | (b) MariaDB Vector | (c) Vector DB riêng | (d) Dịch vụ cloud |
|---|---|---|---|---|
| Vận hành thêm | Thêm một PostgreSQL (nếu Frappe vẫn MariaDB) | Không thêm nếu cùng MariaDB; cần bản đạt 11.7+ (nên 11.8 LTS) | Thêm một dịch vụ | Ít nhất, nhưng phụ thuộc nhà cung cấp |
| Đồng bộ dữ liệu | Job nền Frappe → Postgres | Cùng DB, có thể cùng giao dịch `[SL]` | Job nền, có độ trễ | Job nền, qua Internet |
| Lọc metadata/quyền | SQL đầy đủ, nhưng lọc áp sau chỉ mục (xem trên) | SQL cùng bảng, JOIN với dữ liệu quyền; hành vi lọc kết hợp chỉ mục `[CẦN KIỂM]` | Lọc payload là tính năng lõi `[CẦN KIỂM]` từng sản phẩm | Tùy dịch vụ |
| Hiệu năng | Tốt, trưởng thành, HNSW | Mới, cần benchmark `[CẦN KIỂM]` | Tối ưu chuyên dụng | Tùy gói |
| Chi phí | Thấp (mã nguồn mở) | Thấp nhất | Trung bình (self-host) đến cao | Tính theo dung lượng/truy vấn |
| Khả năng với Frappe | Không phải DB chính của Frappe: gọi bằng driver riêng | Cùng engine; Frappe không có kiểu field vector nên dùng SQL thô hoặc bảng riêng `[CẦN KIỂM]` | Gọi qua HTTP/SDK trong job nền | Gọi qua HTTP |
| Dữ liệu rời hạ tầng? | Không (self-host) | Không | Không nếu self-host | **Có**, cần xét luật dữ liệu cá nhân, xem QĐ-06.5 |

Tên sản phẩm (c): Qdrant, Milvus, Weaviate, Chroma là các vector DB mã nguồn mở có thật `[NG]` kiểm tại trang chính thức từng dự án; so sánh chi tiết từng sản phẩm ở bảng trên là `[CẦN KIỂM]`.

- Liên hệ lý thuyết HTTT: **một nguồn sự thật** (single source of truth) và **dữ liệu dẫn xuất**; chi phí vận hành thành phần phụ (build vs buy ở tầng hạ tầng).
- Bẫy lập luận: "Vector DB riêng luôn nhanh hơn nên chọn luôn." Với vài chục nghìn đến vài trăm nghìn sản phẩm, chi phí vận hành thêm thành phần thường lớn hơn lợi ích `[SL]`.

### QĐ-06.3. Vì sao không chuyển cả Frappe sang PostgreSQL chỉ để có pgvector?

| Mục | Nội dung |
|---|---|
| Vấn đề | Người học thấy hệ sinh thái AI (pgvector, extension) gắn với PostgreSQL, nên đặt câu hỏi: đổi hẳn DB của Frappe |
| Frappe chọn | MariaDB là lựa chọn mặc định và được cài sẵn theo [HÌNH] khối Prerequisites (mariadb). Frappe framework có hỗ trợ PostgreSQL ở mức **thử nghiệm** (experimental) theo trao đổi trên diễn đàn `[NG]` https://discuss.frappe.io/t/postgres-support/162440 |
| Phương án thay thế | (a) Giữ MariaDB, thêm kho vector (QĐ-06.2); (b) chuyển toàn bộ sang PostgreSQL; (c) chạy song song: Frappe/ERPNext trên MariaDB, dịch vụ AI riêng trên PostgreSQL |
| Tiêu chí so sánh | Rủi ro ổn định đường chính ERP, chi phí di chuyển, tương thích app bên thứ ba, lợi ích thực từ pgvector |
| Vì sao chọn | Khuyến nghị **(a) hoặc (c)**. Theo diễn đàn, ERPNext **v15 chưa hỗ trợ PostgreSQL**; với v16 một contributor nói "Not in v16. Only develop/nightly for now" `[NG]` https://discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 . Không có trang tài liệu chính thức xác nhận trạng thái hiện hành: `[CẦN KIỂM]` trên docs.frappe.io. Chuyển DB để có pgvector là đánh đổi **đường chính ERP** lấy **một tính năng phụ** |
| Đánh đổi | Giữ MariaDB: được ổn định, đường kiểm thử chính, hỗ trợ Frappe Cloud; mất sự tiện của extension Postgres. Chuyển Postgres: được extension, nhưng app tùy chỉnh/bên thứ ba có thể chứa SQL riêng của MariaDB gây lỗi `[NG]` (cùng thread diễn đàn) |
| Bối cảnh 2026 | Đang có công việc hỗ trợ Postgres trên nhánh phát triển; một contributor cho biết gần xong trừ phần transaction isolation, chưa cam kết thời hạn `[NG]`. Ngoài ra MariaDB đã có Vector, làm lý do chuyển yếu đi |
| Khi nào nên đổi | ERPNext/Frappe công bố hỗ trợ Postgres chính thức trong bản bạn dùng; tổ chức đã chuẩn hóa Postgres (đội DBA, sao lưu, giám sát); cần nhiều extension khác (PostGIS...) |

- Bằng chứng: trên site thật, `bench --site <site> mariadb` rồi `SELECT VERSION();` để biết bản MariaDB; so với yêu cầu 11.7+ của Vector. Việc Frappe v15 có chạy được trên MariaDB 11.8 hay không: `[CẦN KIỂM]` (kiểm ma trận tương thích trong docs.frappe.io/tài liệu cài đặt).
- Liên hệ lý thuyết HTTT: chi phí chuyển đổi (switching cost), rủi ro thay đổi hệ thống lõi; kiến trúc **polyglot persistence** (mỗi loại dữ liệu một kho phù hợp).
- Bẫy lập luận: "PostgreSQL tốt hơn MariaDB nên Frappe sai." Không có so sánh tuyệt đối; câu hỏi là yêu cầu hệ thống và chi phí di chuyển.

### QĐ-06.4. Đồng bộ embedding: tính khi nào, ở đâu?

| Mục | Nội dung |
|---|---|
| Vấn đề | Vector phải khớp dữ liệu nguồn khi bản ghi được thêm, sửa, xóa; tính embedding gọi mô hình bên ngoài, chậm và có thể lỗi |
| Frappe chọn | Cơ chế có sẵn: `doc_events` trong `hooks.py` (hook sự kiện lên mọi hoặc một DocType; handler nhận `doc` và tên sự kiện) `[DOC]` docs.frappe.io/framework/user/en/python-api/hooks; `frappe.enqueue` đẩy job vào hàng đợi `short`/`default`/`long`, có `timeout`, `enqueue_after_commit` `[DOC]` docs.frappe.io/framework/user/en/api/background_jobs. Worker nằm ở Scheduling Layer `[HÌNH]` |
| Phương án thay thế | (a) Tính trong request; (b) hook + `enqueue` + worker (khuyến nghị); (c) quét định kỳ bằng `scheduler_events`; (d) CDC (change data capture) từ binlog sang pipeline riêng |
| Tiêu chí so sánh | Độ trễ cho người dùng, độ tươi dữ liệu, độ phức tạp, khả năng chịu lỗi |
| Vì sao chọn | (b) vì tính embedding là lời gọi mạng 100 ms đến vài giây, không được chặn request ghi chứng từ; job nền có thể thử lại và giới hạn tốc độ `[SL]`. Kết hợp (c) làm **lưới an toàn** đối soát định kỳ |
| Đánh đổi | Có độ trễ ngắn (tính nhất quán cuối cùng, eventual consistency); cần xử lý job lỗi, trùng lặp |
| Bối cảnh 2026 | Chi phí embedding rẻ nhưng không bằng 0; mô hình embedding đổi phiên bản thì phải **tái index toàn bộ** |
| Khi nào nên đổi | Khối lượng cập nhật lớn khiến hàng đợi nghẽn → batch hóa hoặc CDC (d); yêu cầu vector luôn đúng tức thì → cân nhắc ghi cùng giao dịch (chỉ khả thi khi vector ở cùng MariaDB) |

Quy tắc xử lý vòng đời (đều là suy luận thiết kế `[SL]`):

| Sự kiện | Việc cần làm | Lưu ý |
|---|---|---|
| Thêm/sửa (`on_update`) | `enqueue` tính lại embedding, upsert theo khóa `doctype+name` | Dùng `enqueue_after_commit` để job không đọc dữ liệu chưa commit; lưu hash nội dung, hash không đổi thì bỏ qua |
| Xóa (`on_trash`) | Xóa vector theo khóa | Nếu quên: chatbot trích dẫn tài liệu đã xóa (rò rỉ, sai) |
| Đổi quyền/chia sẻ | Cập nhật metadata quyền của vector | Xem QĐ-06.6 |
| Đổi mô hình embedding | Tạo chỉ mục mới theo `model_version`, dựng lại, rồi chuyển | Không trộn vector của hai mô hình trong một chỉ mục |
| Job lỗi | Thử lại có backoff; ghi bảng "hàng chờ lỗi" | Đối soát định kỳ so `count` và hash giữa MariaDB và vector store |

Khử trùng lặp job (deduplicate/job_id): trang background_jobs không ghi tham số này; `[CẦN KIỂM]` nếu cần, hãy tự khử bằng hash nội dung.

Ví dụ minh họa (rút gọn):

```python
# hooks.py
doc_events = {
    "Item": {"on_update": "my_ai.sync.on_item_update",
             "on_trash":  "my_ai.sync.on_item_trash"},
}

# my_ai/sync.py
import frappe
def on_item_update(doc, method=None):
    frappe.enqueue("my_ai.sync.embed_item", queue="long",
                   item=doc.name, enqueue_after_commit=True)
```

- Liên hệ lý thuyết HTTT: xử lý đồng bộ so với bất đồng bộ; tính nhất quán cuối cùng; dữ liệu dẫn xuất.
- Bẫy lập luận: "Tính embedding trong `validate` cho chắc ăn." Lời gọi LLM lỗi sẽ làm hỏng việc lưu chứng từ nghiệp vụ.

### QĐ-06.5. Gọi LLM: API ngoài hay tự host?

| Mục | Nội dung |
|---|---|
| Vấn đề | Prompt chứa dữ liệu ERP (có thể là dữ liệu cá nhân khách hàng, nhân viên) gửi đến mô hình |
| Frappe chọn | Không quy định. Ứng dụng AI tự chọn nhà cung cấp |
| Phương án thay thế | (a) API ngoài (OpenAI, Anthropic, Google Gemini); (b) tự host mô hình mở (Ollama, vLLM); (c) API của nhà cung cấp đặt vùng dữ liệu cam kết (tùy hợp đồng) |
| Tiêu chí so sánh | Dữ liệu cá nhân và pháp lý, chi phí, độ trễ, chất lượng tiếng Việt, vận hành |
| Vì sao chọn | Không có đáp án chung. Quy tắc: **dữ liệu không nhạy cảm → API ngoài; dữ liệu cá nhân/bí mật → tự host hoặc ẩn danh hóa trước khi gửi** `[SL]` |
| Đánh đổi | API ngoài: chất lượng cao, không vận hành GPU, nhưng dữ liệu rời hạ tầng và trả tiền theo token. Tự host: dữ liệu ở lại, chi phí cố định, nhưng cần GPU/đội vận hành và chất lượng tiếng Việt tùy mô hình |
| Bối cảnh 2026 | Mô hình mở đã đủ dùng cho nhiều tác vụ truy hồi-tóm tắt. Chất lượng tiếng Việt của từng mô hình: `[CẦN KIỂM]`, phải tự đánh giá bằng bộ câu hỏi thật của doanh nghiệp |
| Khi nào nên đổi | Hóa đơn token vượt chi phí GPU; có yêu cầu dữ liệu không ra khỏi hạ tầng; đổi mô hình cần tái đánh giá chất lượng |

| Tiêu chí | API ngoài | Tự host (Ollama/vLLM) |
|---|---|---|
| Dữ liệu cá nhân | Rời hạ tầng; cần căn cứ pháp lý, có thể cần hồ sơ chuyển dữ liệu ra nước ngoài | Ở lại hạ tầng |
| Chi phí | Biến đổi theo token | Cố định (GPU), thấp khi tải đều và cao |
| Độ trễ | Phụ thuộc mạng và nhà cung cấp | Kiểm soát được nếu đủ GPU |
| Chất lượng tiếng Việt | Thường cao nhất `[CẦN KIỂM]` | Tùy mô hình `[CẦN KIỂM]` |
| Vận hành | Ít | Nhiều (GPU, cập nhật, giám sát) |

**Pháp lý dữ liệu cá nhân (đã xác minh một phần):**
- Nghị định 13/2023/NĐ-CP (ban hành 17/04/2023, hiệu lực 01/07/2023) quy định chuyển dữ liệu cá nhân của công dân Việt Nam ra nước ngoài phải lập **hồ sơ đánh giá tác động chuyển dữ liệu** (Điều 25), hồ sơ sẵn sàng cho Bộ Công an kiểm tra `[NG]` https://hethongphapluat.com/nghi-dinh-13-2023-nd-cp-ve-bao-ve-du-lieu-ca-nhan/dieu-25 (không truy cập được bản gốc thuvienphapluat.vn, bị chặn; đối chiếu với văn bản gốc `[CẦN KIỂM]`).
- **Cập nhật quan trọng:** theo các nguồn tư vấn, Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP (hiệu lực 01/01/2026) **thay thế** Nghị định 13/2023/NĐ-CP `[NG]` https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html . Khi làm đồ án, trích điều khoản tương ứng của văn bản hiện hành; số điều mới `[CẦN KIỂM]`.
- Hệ quả thiết kế `[SL]`: phân loại dữ liệu trước khi gửi; che (mask) tên, số điện thoại, CMND/CCCD, số tài khoản; ghi log mọi dữ liệu gửi ra; ký hợp đồng xử lý dữ liệu với nhà cung cấp.

- Liên hệ lý thuyết HTTT: an toàn thông tin (CIA), quản trị dữ liệu, tuân thủ pháp lý.
- Bẫy lập luận: "Nhà cung cấp nói không dùng dữ liệu để huấn luyện nên không sao." Vẫn là chuyển dữ liệu cho bên xử lý ở nước ngoài.

### QĐ-06.6. Phân quyền trong RAG: ai là "danh tính" khi AI truy vấn?

| Mục | Nội dung |
|---|---|
| Vấn đề | Chatbot không được trả lời dữ liệu mà user hỏi không có quyền xem; người dùng và tài liệu bị chèn lệnh (prompt injection) không được lách quyền; mọi thứ phải truy vết |
| Frappe chọn | Quyền áp ở tầng ứng dụng: Role, User Permission, `frappe.get_list` lọc theo quyền user, khác `frappe.get_all` (bỏ qua quyền) `[DOC]` docs.frappe.io, xem thẻ 05. Phân quyền nhiều lớp ở `05-phan-quyen.md` |
| Phương án thay thế | (a) Service account toàn quyền + chatbot tự lọc; (b) truy vấn bằng danh tính user (`get_list`, tool chạy dưới session/OAuth của user); (c) pre-filter trên vector store theo metadata quyền; (d) post-filter: lấy top-k rồi kiểm lại từng bản ghi bằng `frappe.has_permission` |
| Tiêu chí so sánh | An toàn, độ đầy đủ kết quả, hiệu năng, độ phức tạp |
| Vì sao chọn | Khuyến nghị **(b) cho số liệu** và **(c)+(d) cho RAG**: lọc trước theo metadata (vai trò, công ty, phòng ban) để vector không trả ra thứ cấm, rồi **kiểm lại sau** bằng `has_permission` trước khi đưa vào prompt (phòng tuyến thứ hai) `[SL]`. Tuyệt đối không dùng (a): LLM bị lừa là lộ toàn bộ dữ liệu |
| Đánh đổi | Pre-filter làm giảm số kết quả (pgvector áp lọc sau chỉ mục nên có thể thiếu kết quả `[TECH]`); post-filter tốn thêm truy vấn. Quyền Frappe phức tạp (User Permission, chia sẻ, điều kiện) khó nhân bản đầy đủ vào metadata vector nên metadata chỉ là bộ lọc thô |
| Bối cảnh 2026 | Prompt injection (chỉ dẫn độc hại nằm trong tài liệu truy hồi hoặc câu hỏi) là rủi ro số một của ứng dụng LLM; MCP làm rộng bề mặt tấn công vì cho AI ngoài gọi tool |
| Khi nào nên đổi | Cấu trúc quyền thay đổi thường xuyên làm metadata vector lệch → chuyển hẳn sang post-filter bằng quyền thật |

Các biện pháp tối thiểu `[SL]`:
- Tool của AI **chỉ đọc** theo mặc định; thao tác ghi tạo **bản nháp** và cần người dùng xác nhận.
- Tách rõ "chỉ dẫn hệ thống" và "dữ liệu truy hồi"; coi dữ liệu truy hồi là không tin cậy; không cho văn bản truy hồi kích hoạt tool.
- Ghi **audit log**: user, câu hỏi, các bản ghi/đoạn đã truy hồi, tool đã gọi, câu trả lời, số token, thời điểm. Có thể dùng một DocType riêng.
- Giới hạn tần suất, độ dài câu hỏi, ngân sách token theo user.

Ví dụ thực tế đã xác minh về mô hình quyền: Frappe Assistant Core chạy tool **dưới quyền vai trò của user gọi**, xác thực OAuth 2.0 PKCE, kiểm quyền mỗi lần gọi và ghi `Assistant Audit Log` `[NG]` https://github.com/buildswithpaul/Frappe_Assistant_Core. Tool Python và SQL thô bị giới hạn cho System Manager `[NG]` https://cloud.frappe.io/marketplace/apps/frappe_assistant_core.

- Liên hệ lý thuyết HTTT: kiểm soát truy cập (RBAC/ABAC), nguyên tắc đặc quyền tối thiểu, **confused deputy** (kẻ được ủy quyền bị lừa dùng quyền thay người khác), kiểm toán.
- Bẫy lập luận: "Cho chatbot một API key có quyền đọc hết, rồi dặn trong prompt đừng tiết lộ." Prompt không phải cơ chế kiểm soát truy cập.

### QĐ-06.7. Hệ sinh thái Frappe hiện có: dùng cái có sẵn hay tự xây?

| Mục | Nội dung |
|---|---|
| Vấn đề | Không muốn viết lại từ đầu; cần biết cái nào thật, ai bảo trì, giấy phép, phiên bản |
| Frappe chọn | Lõi không có RAG. Có app AI do Frappe và cộng đồng (danh sách đã xác minh bên dưới) |
| Phương án thay thế | (a) Dùng app có sẵn (MCP, chatbot); (b) tự xây orchestrator trên `get_list` + vector store; (c) kết hợp: dùng app MCP cho tool đọc, tự xây RAG văn bản |
| Tiêu chí so sánh | Mức trưởng thành, giấy phép, mô hình quyền, hỗ trợ phiên bản, khả năng tự host, audit |
| Vì sao chọn | Khuyến nghị **(c)** cho đồ án thực tế; **(b)** nếu cần kiểm soát hoàn toàn dữ liệu `[SL]` |
| Đánh đổi | Dùng app có sẵn: nhanh nhưng phụ thuộc người bảo trì, giấy phép AGPL-3.0 ràng buộc khi phân phối sửa đổi. Tự xây: kiểm soát cao, tốn công |
| Bối cảnh 2026 | Nhiều app còn rất mới, "early development" (xem Otto) |
| Khi nào nên đổi | App ngừng cập nhật hoặc không theo kịp phiên bản Frappe bạn dùng |

**Đã xác minh (xem nội dung tại link):**

| Tên | Là gì | Giấy phép/phiên bản | Link | Nhãn |
|---|---|---|---|---|
| **Otto** (github.com/frappe) | App "Automation intelligence for the Frappe ecosystem": tự động hóa tác vụ, thư viện quản lý tương tác LLM; DocType Otto Task, Otto Tool, Otto LLM, Otto Execution, Otto Settings; README nói "very early development". Một bài diễn đàn gọi là app AI chính thức nhưng WIP | AGPL-3.0; phiên bản hỗ trợ không nêu `[CẦN KIỂM]` | https://github.com/frappe/otto | `[DOC]` (repo tổ chức frappe) |
| **Frappe Assistant Core (FAC)** | App MCP: nối ứng dụng AI (Claude, ChatGPT, Cursor...) với ERPNext, chạy dưới quyền user, có audit log. Công bố trên Frappe Cloud Marketplace, nhà phát hành Promantia; phần chat nhúng (FAC Chat) cần FAC Cloud, gói trả phí | AGPL-3.0; Frappe v15 và v16 | https://github.com/buildswithpaul/Frappe_Assistant_Core ; https://cloud.frappe.io/marketplace/apps/frappe_assistant_core | `[NG]` |
| **changAI** (ERPGulf) | Chatbot ERPNext dùng RAG trên schema và dữ liệu chủ để sinh truy vấn rồi trả lời; marketplace xếp "Free" | MIT (theo footer trang); v15, v16 | https://cloud.frappe.io/marketplace/apps/changai ; https://github.com/ERPGulf/changAI | `[NG]` |
| **Raven** (The Commit Company) | App chat nhóm trên Frappe; có bot, webhook và **AI agent** dùng khóa OpenAI hoặc nhà cung cấp tương thích. Không thấy nhắc RAG `[CẦN KIỂM]` | AGPL-3.0; v15 (15.111+) và v16 | https://github.com/The-Commit-Company/raven ; https://frappecloud.com/marketplace/apps/raven | `[NG]` |
| **Frappe Insights** | Công cụ BI mã nguồn mở (query builder, biểu đồ, dashboard; kết nối MySQL, PostgreSQL, DuckDB, BigQuery). **Không có tính năng AI/LLM** theo trang repo | AGPL-3.0; v15 và v16 (nhánh version-3) | https://github.com/frappe/insights | `[DOC]` |

Ghi chú:
- Insights **không** phải app AI; nhưng là nơi hợp lý cho báo cáo có cấu trúc (xem QĐ-06.1) `[SL]`.
- Còn có các MCP server cộng đồng khác (vd. `vyogotech/frappe-mcp-server`, `bvisible/mcp`) xuất hiện trong kết quả tìm kiếm; chưa kiểm repo, mức bảo trì và giấy phép: `[CẦN KIỂM]`. Không đưa vào bảng xác minh.
- **Tích hợp OpenAI trên Frappe Cloud Marketplace** (ngoài Raven): `[CẦN KIỂM]`, chưa xác minh được app cụ thể.
- **MCP server chính thức của Frappe:** một chủ đề diễn đàn hỏi về việc này (https://discuss.frappe.io/t/mcp-server-for-frappe/147635); chưa xác minh có bản chính thức: `[CẦN KIỂM]`.

---

## 4. Phân tích sơ đồ gốc

[Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) vẽ kiến trúc bench nhiều tầng. Đặt AI vào đó:

| Khối trong sơ đồ | Vẽ gì `[HÌNH]` | Liên hệ AI |
|---|---|---|
| Prerequisites: mariadb, nodejs, nginx, wkhtmltopdf, fail2ban | Dịch vụ hệ thống cần cài | **Không có** vector store, không có kết nối ra LLM. Thành phần AI là phần **bổ sung ngoài sơ đồ** |
| Scheduling Layer: Scheduler, Jobs queue, Background workers | Việc nền | Đây là chỗ đặt worker tính embedding (QĐ-06.4) |
| Multi-Tenant Layer: nhiều site trong bench | Mỗi site một DB | Vector và audit log phải tách theo site; không trộn vector giữa các tenant `[SL]` |
| Request routing: Request Queue | Đệm request | Câu hỏi chatbot kéo dài (stream) cần worker web riêng, tránh chiếm hết worker `[SL]` |
| Configuration Layer: `site_config.json` | Cấu hình từng site | Nơi để địa chỉ gateway, tên mô hình; **khóa API không nên để plaintext trong repo** (dùng Password field hoặc secret manager) `[SL]` |

Đơn giản hóa của sơ đồ: không vẽ Redis (cache/queue), Socket.IO, cũng không vẽ luồng ra Internet. Với AI, luồng **ra ngoài** (gọi LLM) chính là điểm cần kiểm soát bảo mật và pháp lý; vì vậy phải vẽ thêm.

---

## 5. Sơ đồ chuỗi: một câu hỏi chatbot

```mermaid
sequenceDiagram
    actor U as "Nguoi dung"
    participant O as "Orchestrator"
    participant F as "Frappe API"
    participant V as "Vector store"
    participant G as "LLM Gateway"
    participant L as "LLM"
    participant A as "Audit log"
    U->>O: "Hoi: cong no khach A va chinh sach doi tra"
    O->>F: "Xac thuc phien / token cua user"
    F-->>O: "Danh tinh + vai tro"
    O->>G: "Phan loai y dinh va chon tool"
    G->>L: "Prompt da an PII"
    L-->>G: "Yeu cau goi get_customer_outstanding va RAG"
    G-->>O: "Tool call"
    O->>F: "get_list voi quyen user"
    F-->>O: "So lieu (neu duoc phep)"
    O->>V: "Tim top-k + loc metadata quyen"
    V-->>O: "Cac doan van ung vien"
    O->>F: "has_permission cho tung nguon"
    F-->>O: "Danh sach nguon hop le"
    O->>G: "Cau hoi + so lieu + doan van hop le"
    G->>L: "Prompt co dan nguon"
    L-->>G: "Cau tra loi + trich dan"
    G-->>O: "Tra loi, so token"
    O->>A: "Ghi user, cau hoi, nguon, tool, token"
    O-->>U: "Tra loi kem nguon"
```
*Hình T06.2. Một câu hỏi đi qua kiểm quyền, truy hồi, LLM, trả lời; số liệu lấy bằng quyền user, đoạn văn được kiểm quyền hai lớp.*
*Nguồn: Thiết kế tổng hợp `[SL]`; cơ chế `get_list`/`has_permission` theo `[DOC]` docs.frappe.io.*

Điểm chốt `[SL]`: (1) danh tính xác lập **trước** mọi truy hồi; (2) số liệu không đi qua vector; (3) log được ghi dù câu trả lời thành công hay thất bại.

---

## 6. Phân tích lỗi (failure analysis)

| Sự cố | Nguyên nhân | Phát hiện bằng | Khắc phục / phòng ngừa |
|---|---|---|---|
| **Embedding lệch dữ liệu** (vector cũ hoặc của bản ghi đã xóa) | Job lỗi, quên xử lý `on_trash`, đổi mô hình embedding, hàng đợi nghẽn | Job đối soát: so số lượng và hash giữa MariaDB và vector store; người dùng thấy chatbot trích dẫn tài liệu đã xóa | Xử lý xóa trong hook; lưu `model_version` và hash; tái index theo chỉ mục mới; cảnh báo khi hàng đợi dài |
| **LLM bịa số** | Hỏi số liệu mà không có tool; số cũ trong ngữ cảnh | So câu trả lời với kết quả tool (kiểm tra con số xuất hiện trong dữ liệu trả về); lấy mẫu kiểm tra thủ công | Số liệu chỉ từ tool; buộc trả lời có trích dẫn nguồn, "không có dữ liệu thì nói không biết"; hiển thị số kèm bản ghi gốc |
| **Lộ dữ liệu** | Dùng service account toàn quyền; vector thiếu metadata quyền; prompt injection; log chứa PII; gửi PII ra API ngoài | Kiểm thử bằng user quyền thấp hỏi dữ liệu cấm; rà audit log; quét PII trong log | Truy vấn bằng danh tính user; pre-filter + post-check; che PII; log có phân quyền; hồ sơ pháp lý (QĐ-06.5) |
| **Chi phí token tăng** | Ngữ cảnh quá dài, vòng lặp tool, top-k lớn, không có hạn mức | Dashboard token theo user/ngày từ gateway | Hạn mức theo user, cache câu trả lời, giảm top-k, tóm tắt hội thoại, mô hình rẻ cho tác vụ đơn giản |
| Vector store ngừng | Sự cố hạ tầng | Health check | Suy giảm có kiểm soát: chatbot vẫn trả lời số liệu bằng tool, chỉ tạm tắt phần RAG; ERP không bị ảnh hưởng vì vector là dẫn xuất |
| LLM/nhà cung cấp ngừng hoặc chậm | Sự cố bên ngoài, giới hạn tốc độ | Timeout, tỷ lệ lỗi tại gateway | Timeout, thử lại, mô hình dự phòng; không để lời gọi LLM nằm trong request ghi chứng từ |
| Hàng đợi `long` nghẽn do embedding hàng loạt | Nạp lại toàn bộ dữ liệu | `bench show-pending-jobs` (xem `[HÌNH]` bench CLI) | Hàng đợi riêng, giới hạn tốc độ, chạy ngoài giờ |

---

## 7. Tình huống thiết kế

### Tình huống 1. SME Việt Nam, ngân sách thấp

**Đề bài:** Công ty phân phối 20 nhân viên, ERPNext chạy trên một VPS. Muốn chatbot hỏi tồn kho, công nợ và tra chính sách nội bộ. Ngân sách vài trăm nghìn đồng đến vài triệu mỗi tháng, không có nhân sự DevOps/ML.

**Lời giải:**
- **Số liệu:** dùng app MCP/tool có sẵn chạy dưới quyền user (ví dụ FAC Connect, bản MCP miễn phí, AGPL-3.0 `[NG]`), hoặc 3 đến 5 tool tự viết bọc `get_list` (tồn kho, công nợ, đơn hàng).
- **Văn bản:** vài chục tài liệu chính sách → dùng **MariaDB Vector** nếu nâng được lên 11.8 LTS và Frappe chạy ổn trên đó `[CẦN KIỂM]`; nếu không thì **lưu embedding ở file/bảng thường và tìm bằng thư viện trong bộ nhớ** (với quy mô vài nghìn đoạn vẫn đủ) `[SL]`. Không cần Qdrant/Milvus.
- **LLM:** API ngoài rẻ, **che PII** trước khi gửi; **không** gửi dữ liệu cá nhân khách hàng nếu chưa có căn cứ pháp lý (QĐ-06.5). Tự host chưa hợp lý vì chưa có GPU.
- **Embedding:** hook + `enqueue` (QĐ-06.4), chạy hàng đợi `long`.
- **An toàn:** user chỉ thấy dữ liệu theo vai trò; tool chỉ đọc; bật audit log; đặt hạn mức token.

**Đánh đổi:** chất lượng tiếng Việt và độ ổn định phụ thuộc nhà cung cấp; hóa đơn biến đổi theo token; MariaDB Vector còn mới nên cần thử tải thực. **Điều kiện đổi:** khi số tài liệu/sản phẩm lên hàng trăm nghìn hoặc truy vấn vector làm chậm ERP → tách vector store.

### Tình huống 2. Doanh nghiệp lớn, dữ liệu không ra khỏi hạ tầng

**Đề bài:** Tập đoàn 3.000 nhân viên, nhiều site Frappe, dữ liệu khách hàng và tài chính. Chính sách: dữ liệu không rời trung tâm dữ liệu nội bộ; có đội hạ tầng.

**Lời giải:**
- **LLM tự host** (vLLM hoặc Ollama trên GPU nội bộ) sau một **LLM Gateway** thống nhất (xác thực, hạn mức, log, che PII). Chất lượng tiếng Việt phải đo bằng bộ đánh giá nội bộ `[CẦN KIỂM]`.
- **Vector store tách riêng, tự host** (pgvector trên PostgreSQL hiện có của đội DBA, hoặc Qdrant/Milvus) để cô lập tải khỏi OLTP; tách theo site/tenant (QĐ-06.2, hình `[HÌNH]` Multi-Tenant Layer).
- **Không đổi DB của ERP** sang Postgres chỉ vì pgvector (QĐ-06.3).
- **Phân quyền:** pre-filter bằng metadata (công ty, phòng ban, vai trò) + post-check `has_permission`; không bao giờ dùng service account toàn quyền (QĐ-06.6).
- **Đồng bộ:** hook + hàng đợi riêng cho embedding; thêm job đối soát hàng đêm; cân nhắc CDC nếu khối lượng lớn.
- **Truy vết:** audit log bất biến, lưu theo chính sách của tập đoàn; DPIA/hồ sơ đánh giá tác động nội bộ theo luật dữ liệu cá nhân hiện hành.
- **MCP:** nếu mở cho ứng dụng AI ngoài, chỉ qua cổng nội bộ, OAuth theo user, danh mục tool được duyệt.

**Đánh đổi:** chi phí GPU và nhân sự vận hành cao; chất lượng mô hình mở có thể thấp hơn mô hình thương mại; thêm thành phần cần giám sát. **Điều kiện đổi:** chi phí GPU không bù được lợi ích; hoặc nhà cung cấp cloud có vùng dữ liệu trong nước đáp ứng cam kết pháp lý `[CẦN KIỂM]`.

---

## 8. Minh chứng thực hành

Chỉ kiểm chứng lập luận, không phải hướng dẫn cài đặt.

| Mục đích | Lệnh/đoạn | Kết quả mong đợi |
|---|---|---|
| Biết bản MariaDB có Vector không | `bench --site <site> mariadb` rồi `SELECT VERSION();` | Từ 11.7 trở lên mới có `VECTOR` `[TECH]` |
| Thử kiểu VECTOR | `CREATE TABLE tabDemoVec (id INT PRIMARY KEY, v VECTOR(3), VECTOR INDEX (v));` rồi `SELECT id FROM tabDemoVec ORDER BY VEC_DISTANCE_EUCLIDEAN(v, VEC_FromText('[1,2,3]')) LIMIT 3;` | Chạy được trên bản có Vector. Cú pháp theo `[TECH]` mariadb.com/kb/en/vector-overview, đối chiếu lại trên máy `[CẦN KIỂM]` |
| Kiểm quyền thật của chatbot | Đăng nhập user quyền thấp, hỏi công nợ khách ngoài phạm vi | Không có dữ liệu; có dòng trong audit log |
| So `get_list` và `get_all` | Trong `bench console`: `frappe.set_user("user@x.com")` rồi so `frappe.get_list("Customer")` với `frappe.get_all("Customer")` | `get_list` lọc theo quyền, `get_all` thì không `[DOC]` |

---

## 9. Câu hỏi phản biện

**1. Vì sao ERP không nên đưa số liệu tồn kho vào vector DB để chatbot hỏi?**
<details><summary>Gợi ý đáp án</summary>

Vector không giữ số liệu tươi và không thực hiện phép cộng/đếm; LLM tính trên văn bản dễ bịa. Số liệu phải lấy từ truy vấn có cấu trúc dưới quyền user (QĐ-06.1). Vector chỉ nên phục vụ văn bản.
</details>

**2. Vì sao Frappe dùng MariaDB mà các hệ AI hiện nay hay dùng PostgreSQL? Đổi thì được gì, mất gì?**
<details><summary>Gợi ý đáp án</summary>

ERP cần giao dịch ACID; Frappe tối ưu và kiểm thử chủ yếu trên MariaDB; theo diễn đàn ERPNext v15 chưa hỗ trợ Postgres, Frappe framework mới ở mức thử nghiệm `[NG]`. Đổi sang Postgres: được pgvector và extension, mất độ ổn định đường chính và có rủi ro với app bên thứ ba. Kết luận: giữ MariaDB, dùng MariaDB Vector (11.7+/11.8 LTS) hoặc kho vector tách riêng.
</details>

**3. Embedding lưu ở đâu? Vì sao?**
<details><summary>Gợi ý đáp án</summary>

Phụ thuộc quy mô và ràng buộc: nhỏ-vừa → MariaDB Vector (không thêm thành phần); lớn hoặc lọc phức tạp → pgvector/Qdrant tách riêng, đồng bộ qua job nền. Vector là dữ liệu dẫn xuất, dựng lại được từ MariaDB.
</details>

**4. Làm sao chatbot không trả lời dữ liệu user không có quyền?**
<details><summary>Gợi ý đáp án</summary>

Truy vấn bằng danh tính user (`get_list`, OAuth theo user), pre-filter metadata quyền trên vector, post-check `has_permission` trước khi đưa vào prompt, không dùng service account toàn quyền, tool chỉ đọc, audit log. Quyền không được đặt trong prompt.
</details>

**5. Vì sao không tính embedding trong `validate` hoặc `on_update` đồng bộ?**
<details><summary>Gợi ý đáp án</summary>

Lời gọi mạng chậm và có thể lỗi, làm hỏng hoặc làm chậm việc lưu chứng từ. Dùng `frappe.enqueue` với `enqueue_after_commit`, chấp nhận tính nhất quán cuối cùng, kèm đối soát định kỳ.
</details>

**6. Dữ liệu khách hàng gửi sang LLM ngoài: rủi ro pháp lý gì? Thiết kế thế nào?**
<details><summary>Gợi ý đáp án</summary>

Chuyển dữ liệu cá nhân ra nước ngoài cần hồ sơ đánh giá tác động (Điều 25 Nghị định 13/2023/NĐ-CP; từ 01/01/2026 đối chiếu Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP `[CẦN KIỂM]`). Thiết kế: phân loại dữ liệu, che PII, gateway có log, hoặc tự host mô hình cho dữ liệu nhạy cảm.
</details>

**7. Nếu LLM bịa một con số công nợ, hệ thống nào chịu trách nhiệm và phát hiện thế nào?**
<details><summary>Gợi ý đáp án</summary>

Thiết kế phải bảo đảm số chỉ đến từ tool và hiển thị kèm bản ghi gốc; kiểm tra tự động con số trong câu trả lời có trong kết quả tool không; audit log để truy ngược. Trách nhiệm quy về người thiết kế nếu cho phép LLM tự sinh số.
</details>

**8. MCP khác function calling thông thường ở điểm nào, và vì sao nó làm tăng rủi ro?**
<details><summary>Gợi ý đáp án</summary>

Function calling là cơ chế một nhà cung cấp LLM gọi hàm của ứng dụng bạn; MCP là giao thức chuẩn để nhiều ứng dụng AI khác nhau kết nối tool/dữ liệu `[TECH]`. Rủi ro tăng vì client AI bên ngoài gọi được tool của ERP: cần OAuth theo user, danh mục tool giới hạn, quyền kiểm mỗi lần gọi, log (như mô hình của FAC `[NG]`).
</details>

**9. Khi nào nên tách vector store khỏi MariaDB?**
<details><summary>Gợi ý đáp án</summary>

Truy vấn vector làm chậm giao dịch; số vector vượt khả năng một node; cần lọc theo quyền/tenant phức tạp; cần tính năng chuyên dụng. Đổi lại thêm vận hành và độ trễ đồng bộ.
</details>

**10. Chi phí token tăng gấp ba sau một tháng. Bạn điều tra và xử lý thế nào?**
<details><summary>Gợi ý đáp án</summary>

Xem số liệu gateway theo user/tool/mô hình; tìm vòng lặp tool, top-k lớn, ngữ cảnh hội thoại dài; xử lý bằng hạn mức, cache, tóm tắt, mô hình rẻ cho tác vụ đơn giản, hoặc cân nhắc tự host nếu tải đều.
</details>

---

## 10. Nguồn đã xác minh

- `[TECH]` MariaDB Vector: https://mariadb.com/kb/en/vector-overview/
- `[TECH]` pgvector: https://github.com/pgvector/pgvector
- `[TECH]` MCP: https://modelcontextprotocol.io (nội dung chi tiết `[CẦN KIỂM]`, chưa truy cập trong lần xác minh này)
- `[DOC]` doc_events, scheduler_events: https://docs.frappe.io/framework/user/en/python-api/hooks ; background jobs: https://docs.frappe.io/framework/user/en/api/background_jobs
- `[DOC]` Otto: https://github.com/frappe/otto ; Insights: https://github.com/frappe/insights
- `[NG]` Postgres và Frappe/ERPNext: https://discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329 ; https://discuss.frappe.io/t/postgres-support/162440
- `[NG]` FAC, changAI, Raven: các link trong QĐ-06.7
- `[NG]` Nghị định 13/2023/NĐ-CP Điều 25 (đã bị thay thế từ 01/01/2026): https://hethongphapluat.com/nghi-dinh-13-2023-nd-cp-ve-bao-ve-du-lieu-ca-nhan/dieu-25 ; Nghị định 356/2025: https://www.pwc.com/vn/vn/publications/legal-news-brief/20260128-new-rules-personal-data-protection.html

`[CẦN KIỂM]` quan trọng: (1) trạng thái hỗ trợ PostgreSQL chính thức của ERPNext/Frappe v15 (chỉ có nguồn diễn đàn); (2) Frappe v15 chạy trên MariaDB 11.8 và cách dùng kiểu VECTOR cùng Frappe; (3) giới hạn số chiều và hành vi lọc của MariaDB Vector; (4) điều khoản hiện hành sau NĐ 356/2025; (5) app OpenAI khác trên Frappe Cloud Marketplace và MCP chính thức của Frappe; (6) chất lượng tiếng Việt của từng LLM.
