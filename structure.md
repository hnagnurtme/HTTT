# Cấu trúc dự án HTTT (`/Users/anhnon/DUT/HTTT`)

Bản đồ cấu trúc và liên kết trực tiếp (`file:///`) tới các tệp trong dự án học phần **Cơ sở Hệ thống Thông tin (HTTT)**. Trọng tâm: **Frappe Framework và ERPNext (version-15)**, áp dụng vào đề tài **PAAMS** (Quản lý Quỹ đất công ích và Tài sản công cấp Phường/Xã).

## 1. Sơ đồ tổng quan

```mermaid
flowchart LR
    Root["/Users/anhnon/DUT/HTTT/"] --> ClaudeMD["CLAUDE.md"]
    Root --> StructMD["structure.md"]
    Root --> Require["require/<br/>đề bài PAAMS"]
    Root --> Rules["rules/<br/>01–04"]
    Root --> Knowledge["knowledge/"]
    Root --> Docs["docs/"]
    Root --> DotClaude[".claude/"]
    Knowledge --> The["the/<br/>thẻ cơ bản 01–05"]
    Knowledge --> TheViSao["the-vi-sao/<br/>thẻ quyết định 01–06"]
    Knowledge --> DiemYeu["diem-yeu.md"]
    Docs --> Arch["architect/<br/>3 sơ đồ gốc"]
    Docs --> Paams["paams/<br/>tài liệu đề tài 01–11"]
    Paams --> Img["img/<br/>10 ảnh PNG"]
    Paams --> Diagrams["diagrams/<br/>design system + nguồn HTML"]
    DotClaude --> Commands["commands/<br/>/the, /van-dap"]
    DotClaude --> Agents["agents/<br/>aws-diagram-artist"]
```
*Hình S.1. Cây thư mục tổng quan của workspace.*

```mermaid
flowchart LR
    subgraph Nguon["Nguồn đầu vào"]
        Req["require/<br/>đề bài PAAMS"]
        Arch["docs/architect/<br/>sơ đồ gốc Frappe"]
    end
    subgraph HocTap["Học Frappe/ERPNext"]
        Rule["rules/ 01–04"]
        Card["knowledge/the/<br/>knowledge/the-vi-sao/"]
        Weak["knowledge/diem-yeu.md"]
    end
    subgraph DeTai["Đề tài PAAMS"]
        Spec["_dac-ta-chung.md"]
        PDocs["docs/paams/ 01–11"]
        PImg["docs/paams/img/"]
    end
    Req --> Spec
    Arch --> Card
    Arch --> PDocs
    Rule --> Card
    Rule --> PDocs
    Card -->|"kiến thức nền"| PDocs
    Spec --> PDocs
    Spec --> PImg
    Card -->|"/van-dap ghi câu chưa đạt"| Weak
```
*Hình S.2. Luồng từ nguồn đầu vào tới kho thẻ học và bộ tài liệu đề tài PAAMS.*

## 2. Danh sách và liên kết

### Thư mục gốc

- [CLAUDE.md](file:///Users/anhnon/DUT/HTTT/CLAUDE.md): Chỉ dẫn vai trò mentor HTTT, thứ tự ưu tiên nguồn, quy tắc cốt lõi, bản đồ rule, lệnh tắt `/the` và `/van-dap`.
- [structure.md](file:///Users/anhnon/DUT/HTTT/structure.md): File này.

### `require/` – Đề bài (ưu tiên cao nhất)

- [README.md](file:///Users/anhnon/DUT/HTTT/require/README.md): **Nguồn chân lý** của đề tài PAAMS. Gồm đề bài Chủ đề 12, phân rã 3 phân hệ D1 Quỹ đất công ích, D2 Tài sản công, D3 Chức năng dùng chung, ma trận tác nhân, truy vết yêu cầu và câu hỏi mở.
- [image.png](file:///Users/anhnon/DUT/HTTT/require/image.png): Sơ đồ kiến trúc bản cũ (MariaDB + Qdrant). Hình 7 vẽ lại sơ đồ này.
- [PUBLIC ASSET MANAGEMENT.png](file:///Users/anhnon/DUT/HTTT/require/PUBLIC%20ASSET%20MANAGEMENT.png), [(1)](file:///Users/anhnon/DUT/HTTT/require/PUBLIC%20ASSET%20MANAGEMENT%20(1).png), [(2)](file:///Users/anhnon/DUT/HTTT/require/PUBLIC%20ASSET%20MANAGEMENT%20(2).png): Ba bảng mapping bản cũ, mã L01–L08, A01–A08, C01–C06. Chỉ dùng tham khảo. Bộ tài liệu mới chia theo mã D của README.

### `docs/architect/` – Sơ đồ gốc Frappe

- [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png): Kiến trúc tổng thể Frappe. Giải thích ở thẻ 02 và tài liệu 09.
- [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png): Nhóm lệnh và tài nguyên Bench CLI. Giải thích ở thẻ 03 và tài liệu 10.
- [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png): Kiến trúc metadata DocType. Giải thích ở thẻ 04, 05 và tài liệu 11.

### `docs/paams/` – Bộ tài liệu đề tài PAAMS

Đặc tả chung:

- [_dac-ta-chung.md](file:///Users/anhnon/DUT/HTTT/docs/paams/_dac-ta-chung.md): Các quyết định dùng chung cho mọi ảnh và tài liệu: cách chia phân hệ, thang mức đáp ứng (Dùng ngay / Cấu hình / Mở rộng / Xây mới), mapping gap theo nhóm chức năng, kiến trúc PostgreSQL 16 + pgvector, tên file đầu ra. Sửa file này trước khi sửa ảnh hay tài liệu.

Tài liệu giải thích ảnh và kế hoạch:

| # | Tài liệu | Ảnh | Nội dung |
|---|---|---|---|
| 1 | [01-phan-ra-D1-quy-dat-cong-ich.md](file:///Users/anhnon/DUT/HTTT/docs/paams/01-phan-ra-D1-quy-dat-cong-ich.md) | [01-phan-ra-D1.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/01-phan-ra-D1.png) | Phân rã D1: 4 nhóm, 20 chức năng lá, vòng đời hợp đồng |
| 2 | [02-phan-ra-D2-tai-san-cong.md](file:///Users/anhnon/DUT/HTTT/docs/paams/02-phan-ra-D2-tai-san-cong.md) | [02-phan-ra-D2.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/02-phan-ra-D2.png) | Phân rã D2: 5 nhóm, 27 chức năng lá, vòng đời đợt bảo trì |
| 3 | [03-phan-ra-D3-dung-chung.md](file:///Users/anhnon/DUT/HTTT/docs/paams/03-phan-ra-D3-dung-chung.md) | [03-phan-ra-D3.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/03-phan-ra-D3.png) | Phân rã D3: 7 nhóm, 31 chức năng lá, ranh giới AI Agent |
| 4 | [04-gap-D1-erpnext.md](file:///Users/anhnon/DUT/HTTT/docs/paams/04-gap-D1-erpnext.md) | [04-gap-D1.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/04-gap-D1.png), bản slide [04b](file:///Users/anhnon/DUT/HTTT/docs/paams/img/04b-gap-D1-slide.png) | Gap D1 với ERPNext/Frappe v15; lý do không dùng `Contract` |
| 5 | [05-gap-D2-erpnext.md](file:///Users/anhnon/DUT/HTTT/docs/paams/05-gap-D2-erpnext.md) | [05-gap-D2.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/05-gap-D2.png), bản slide [05b](file:///Users/anhnon/DUT/HTTT/docs/paams/img/05b-gap-D2-slide.png) | Gap D2: module Assets là lõi, chỉ mở rộng |
| 6 | [06-gap-D3-erpnext.md](file:///Users/anhnon/DUT/HTTT/docs/paams/06-gap-D3-erpnext.md) | [06-gap-D3.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/06-gap-D3.png), bản slide [06b](file:///Users/anhnon/DUT/HTTT/docs/paams/img/06b-gap-D3-slide.png) | Gap D3: rà soát định kỳ và AI Agent phải xây mới |
| 7 | [07-kien-truc-he-thong.md](file:///Users/anhnon/DUT/HTTT/docs/paams/07-kien-truc-he-thong.md) | [07-kien-truc.png](file:///Users/anhnon/DUT/HTTT/docs/paams/img/07-kien-truc.png) | Kiến trúc PAAMS: một PostgreSQL 16 + pgvector thay MariaDB + Qdrant; rủi ro và phương án dự phòng |
| 8 | [08-ke-hoach-trien-khai.md](file:///Users/anhnon/DUT/HTTT/docs/paams/08-ke-hoach-trien-khai.md) | — | Kế hoạch 8 sprint, Sprint 0 kiểm chứng PostgreSQL, tiêu chí hoàn thành, kịch bản demo, rủi ro |
| 9 | [09-kien-truc-frappe.md](file:///Users/anhnon/DUT/HTTT/docs/paams/09-kien-truc-frappe.md) | [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) | Kiến trúc Frappe và cách PAAMS đặt vào đó |
| 10 | [10-bench-cli.md](file:///Users/anhnon/DUT/HTTT/docs/paams/10-bench-cli.md) | [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) | Bench CLI trong vòng đời vận hành PAAMS |
| 11 | [11-doctype.md](file:///Users/anhnon/DUT/HTTT/docs/paams/11-doctype.md) | [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png) | DocType và mô hình dữ liệu PAAMS: ER, quyền, Workflow, bảng trên PostgreSQL |

Thứ tự đọc gợi ý: `_dac-ta-chung` → 01–03 (nghiệp vụ) → 04–06 (gap) → 07, 09–11 (kiến trúc và kỹ thuật) → 08 (kế hoạch).

### `docs/paams/diagrams/` – Nguồn vẽ ảnh

- [aws-ds.css](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/aws-ds.css): Design system theo phong cách AWS Architecture Diagram: màu theo nhóm dịch vụ, khung nhóm, node, 4 nhãn mức đáp ứng.
- [render.sh](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/render.sh): Render HTML ra PNG @2x bằng Chrome headless. Cú pháp: `render.sh <src.html> <out.png> [width]`.
- [measure.js](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/measure.js): Vẽ mũi tên (`drawWires`) và đo chiều cao trang cho `render.sh`.
- [gen-phan-ra.py](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/gen-phan-ra.py), [gen-gap.py](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/gen-gap.py), [gen-gap-slide.py](file:///Users/anhnon/DUT/HTTT/docs/paams/diagrams/gen-gap-slide.py): Script sinh HTML cho ảnh phân rã, ảnh gap chi tiết và ảnh gap bản slide. Muốn sửa ảnh thì sửa script rồi render lại, vì sửa tay `src/*.html` sẽ bị script ghi đè.
- `src/`: HTML nguồn của từng ảnh. Riêng `07-kien-truc.html` viết tay, sửa trực tiếp.

### `rules/` – Bộ quy tắc

- [01-nguon-trich-dan.md](file:///Users/anhnon/DUT/HTTT/rules/01-nguon-trich-dan.md): Nhãn `[DOC]`, `[TECH]`, `[HÌNH]`, `[SL]`, `[NG]`, `[CẦN KIỂM]`; phiên bản mặc định version-15.
- [02-the-khai-niem.md](file:///Users/anhnon/DUT/HTTT/rules/02-the-khai-niem.md): Mẫu thẻ cơ bản và thẻ quyết định.
- [03-mentor-van-dap.md](file:///Users/anhnon/DUT/HTTT/rules/03-mentor-van-dap.md): Chế độ giảng, thực hành, luyện vấn đáp; thang chấm.
- [04-markdown-mermaid.md](file:///Users/anhnon/DUT/HTTT/rules/04-markdown-mermaid.md): Quy tắc Markdown và Mermaid.

### `knowledge/` – Kho thẻ học

Thẻ cơ bản (`knowledge/the/`), học trước:

- [01-tong-quan-frappe-erpnext.md](file:///Users/anhnon/DUT/HTTT/knowledge/the/01-tong-quan-frappe-erpnext.md): Frappe, ERPNext, quan hệ Framework – App – Site, Frappe trong 5 thành phần HTTT.
- [02-kien-truc-frappe.md](file:///Users/anhnon/DUT/HTTT/knowledge/the/02-kien-truc-frappe.md): Kiến trúc phân tầng, luồng request, multi-tenant, background job, scheduler.
- [03-bench-cli.md](file:///Users/anhnon/DUT/HTTT/knowledge/the/03-bench-cli.md): Bench, cấu trúc thư mục, 5 nhóm lệnh, vòng đời chuẩn.
- [04-doctype.md](file:///Users/anhnon/DUT/HTTT/knowledge/the/04-doctype.md): Metadata-driven, field, naming, controller, `docstatus`, tùy biến.
- [05-phan-quyen.md](file:///Users/anhnon/DUT/HTTT/knowledge/the/05-phan-quyen.md): 4 lớp phân quyền, DocPerm, `permlevel`, User Permission, thứ tự kiểm tra quyền.

Thẻ quyết định (`knowledge/the-vi-sao/`), học sau. Mỗi thẻ trả lời câu hỏi "vì sao", nêu phương án thay thế, đánh đổi và bối cảnh 2026:

- [01-tong-quan-frappe-erpnext.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/01-tong-quan-frappe-erpnext.md): Build vs buy, Frappe so với lựa chọn khác.
- [02-kien-truc-frappe.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/02-kien-truc-frappe.md): Vì sao có MariaDB, Redis, RQ, Nginx, Gunicorn, Socket.IO, multi-tenant.
- [03-bench-cli.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/03-bench-cli.md): Control plane, bench so với Docker/Kubernetes, Frappe Cloud.
- [04-doctype.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/04-doctype.md): Vì sao metadata-driven, tiến hóa lược đồ, dữ liệu sẵn sàng cho AI.
- [05-phan-quyen.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/05-phan-quyen.md): RBAC, ABAC, ReBAC; quyền ở tầng ứng dụng hay DB; quyền trong RAG.
- [06-frappe-ai-vector-rag.md](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md): pgvector, MariaDB Vector, RAG trên dữ liệu ERP. Lưu ý: QĐ-06.3 khuyên không chuyển ERPNext sang PostgreSQL. Tài liệu 07 chọn khác và giải thích lý do.

Theo dõi ôn tập:

- [diem-yeu.md](file:///Users/anhnon/DUT/HTTT/knowledge/diem-yeu.md): Nhật ký điểm yếu khi luyện vấn đáp.

### `.claude/` – Lệnh tắt và agent

- [commands/the.md](file:///Users/anhnon/DUT/HTTT/.claude/commands/the.md): Lệnh `/the`, tạo hoặc bổ sung thẻ.
- [commands/van-dap.md](file:///Users/anhnon/DUT/HTTT/.claude/commands/van-dap.md): Lệnh `/van-dap`, luyện vấn đáp.
- [agents/aws-diagram-artist.md](file:///Users/anhnon/DUT/HTTT/.claude/agents/aws-diagram-artist.md): Agent vẽ sơ đồ PAAMS theo phong cách AWS, render PNG, tự xem lại ảnh và viết tài liệu giải thích theo mẫu chung.

## 3. Quy ước khi thêm file mới

- **Thẻ học mới:** tạo trong `knowledge/the/` (mặc định) hoặc `knowledge/the-vi-sao/` (khi đào sâu "vì sao"), đặt tên `NN-<ten-ngan>.md`, theo [02-the-khai-niem.md](file:///Users/anhnon/DUT/HTTT/rules/02-the-khai-niem.md).
- **Tài liệu đề tài PAAMS mới:** đặt trong `docs/paams/`, đánh số tiếp (`12-...`), dùng mẫu 7 mục trong [aws-diagram-artist.md](file:///Users/anhnon/DUT/HTTT/.claude/agents/aws-diagram-artist.md). Quyết định chung thì sửa [_dac-ta-chung.md](file:///Users/anhnon/DUT/HTTT/docs/paams/_dac-ta-chung.md) trước.
- **Ảnh mới:** HTML nguồn đặt trong `docs/paams/diagrams/src/`, dùng `aws-ds.css`, render bằng `render.sh`, ảnh xuất ra `docs/paams/img/`.
- **Đề bài, tiêu chí chấm:** đặt vào `require/`.
- **Quy tắc mới:** đặt vào `rules/`, đặt tên `NN-<ten-ngan>.md`, cập nhật bảng trong [CLAUDE.md](file:///Users/anhnon/DUT/HTTT/CLAUDE.md) nếu cần.
