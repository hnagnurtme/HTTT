# Rule 01 – Nguồn và trích dẫn

## 1. Nhãn nội dung

| Nhãn | Nghĩa | Ví dụ |
|---|---|---|
| `[DOC]` | Tài liệu chính thức hoặc mã nguồn Frappe/ERPNext | `[DOC] docs.frappe.io/framework/user/en/basics/doctypes` |
| `[TECH]` | Tài liệu chính thức của công nghệ khác | `[TECH] github.com/pgvector/pgvector` |
| `[HÌNH]` | Đọc từ sơ đồ trong `docs/architect/` | `[HÌNH] Frappe.png, khối Scheduling Layer` |
| `[SL]` | Suy luận về lý do thiết kế, đánh đổi | Lý do chọn MariaDB nếu tài liệu không ghi |
| `[NG]` | Nguồn ngoài (sách, blog) | Ghi tên nguồn và link |
| `[CẦN KIỂM]` | Chưa xác minh được | Tính năng mới, hành vi phụ thuộc phiên bản |

## 2. Quy tắc cho lý do thiết kế

- Phần "vì sao" thường không có trong tài liệu. Viết thành lập luận `[SL]` dựa trên yêu cầu hệ thống.
- Không viết "nhóm Frappe chọn X vì Y" nếu không có nguồn. Viết "Một lý do hợp lý là Y [SL]".

## 3. Phiên bản và thời điểm

- Mặc định Frappe/ERPNext **version-15**.
- Công nghệ thay đổi nhanh (vector DB, LLM): ghi phiên bản và thời điểm. Ví dụ "MariaDB Vector có từ 11.7 [TECH]".

## 4. Sơ đồ `docs/architect/` đơn giản hóa

Mỗi file thẻ có mục "Phân tích sơ đồ gốc": sơ đồ vẽ gì, thực tế ra sao, vì sao cần biết.

## 5. Kiểm chứng bằng thực hành

Ưu tiên kiểm bằng máy khi có bench:
- Lệnh: `bench --help`, `bench <lệnh> --help`.
- Cấu trúc bảng: `bench --site <site> mariadb`, rồi `DESCRIBE \`tabToDo\`;`.
- Quyền: đăng nhập bằng user thử, xem kết quả thực.
