# Rule 04 – Định dạng: Markdown và sơ đồ Mermaid

## 1. Quy tắc chung

1. Mọi file kết quả viết bằng Markdown (`.md`): thẻ, ghi chú, bài lab.
2. Mọi sơ đồ vẽ bằng Mermaid, đặt trong khối ` ```mermaid `. Không dùng ASCII art thay sơ đồ.
3. Bảng so sánh, ma trận quyền dùng bảng Markdown, không dùng Mermaid.
4. Mỗi sơ đồ có chú thích ngay dưới:

````markdown
```mermaid
...
```
*Hình T2.1. Luồng một request HTTP đi qua Frappe.*
*Nguồn: Tổng hợp từ docs/architect/Frappe.png và tài liệu Frappe [NG].*
````

## 2. Quy tắc viết Mermaid để không lỗi hiển thị

- Chỉ dùng: `flowchart`/`graph`, `sequenceDiagram`, `classDiagram`, `erDiagram`, `stateDiagram-v2`, `pie`.
- Không dùng `mindmap`, `quadrantChart`, `gantt`, `timeline`. Thay `mindmap` bằng `flowchart LR` dạng cây.
- ID node không dấu, không khoảng trắng: `BenchCLI`, `SiteA`. Nhãn tiếng Việt đặt trong ngoặc kép: `A["Trình duyệt"]`.
- Nhãn chứa `( ) [ ] { } : ; # / . "` phải đặt trong ngoặc kép. Ngoặc kép bên trong nhãn dùng `#quot;`.
- Xuống dòng trong nhãn dùng `<br/>`.
- Mỗi sơ đồ một ý, tối đa khoảng 20 node. Lớn hơn thì tách.
- Nhóm thành phần bằng `subgraph`, ID subgraph không dấu.

## 3. Loại sơ đồ cho từng chủ đề

| Chủ đề | Loại Mermaid |
|---|---|
| Các tầng kiến trúc Frappe | `flowchart TB` với `subgraph` theo tầng |
| Luồng request, luồng background job | `sequenceDiagram` |
| Cấu trúc thư mục bench | `flowchart LR` dạng cây |
| Vòng đời document (docstatus) | `stateDiagram-v2` |
| Quan hệ DocType (Link, Table) | `erDiagram` |
| Thứ tự kiểm tra quyền | `flowchart TD` với node quyết định `{}` |
| Ma trận vai trò – quyền | Bảng Markdown |

## 4. Xem và xuất sơ đồ

- VS Code: extension "Markdown Preview Mermaid Support" (`bierner.markdown-mermaid`).
- Xuất ảnh SVG: `npx -y @mermaid-js/mermaid-cli -i <file.md> -o <thu-muc>/<file.md>`.
