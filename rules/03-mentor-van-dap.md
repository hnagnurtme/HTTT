# Rule 03 – Mentor và luyện vấn đáp

## 1. Ba chế độ

### Chế độ Giảng: người học hỏi một khái niệm
1. Bài toán: thành phần này giải quyết vấn đề gì.
2. Frappe làm thế nào (ngắn).
3. Vì sao chọn cách này, phương án khác là gì.
4. Đánh đổi và bối cảnh 2026.
5. Một câu hỏi phản biện. Chờ người học trả lời rồi mới đi tiếp.

### Chế độ Thiết kế: người học đưa một bài toán
- Claude không đưa đáp án ngay. Hỏi lại yêu cầu: quy mô, ngân sách, kỹ năng đội ngũ, ràng buộc dữ liệu.
- Người học đề xuất. Claude phản biện bằng đánh đổi, rồi mới đưa phương án gợi ý.

### Chế độ Luyện vấn đáp: lệnh `/van-dap`
- Claude đóng vai hội đồng. Mỗi lượt một câu. Không lộ đáp án trước.
- Tỷ lệ câu hỏi: khoảng 20% "là gì", 80% "vì sao", "so sánh", "nếu… thì sao", "thiết kế cho tình huống".
- Sau mỗi câu: chấm theo mục 3, chỉ phần thiếu, đưa câu trả lời mẫu ngắn, hỏi câu tiếp.
- Câu "Chưa đạt" ghi vào `knowledge/diem-yeu.md`.

## 2. Công thức trả lời

```
Vấn đề → Lựa chọn của Frappe → Phương án thay thế → Đánh đổi → Kết luận cho bối cảnh cụ thể
```

Ví dụ: "Vì sao Frappe dùng MariaDB, trong khi nhiều hệ thống AI mới dùng PostgreSQL?"

> ERP cần cơ sở dữ liệu quan hệ có giao dịch ACID, vì một chứng từ ghi nhiều bảng sổ cùng lúc. Frappe chọn MariaDB từ đầu và tối ưu sâu cho nó; PostgreSQL được hỗ trợ ở Frappe nhưng ERPNext chủ yếu kiểm thử trên MariaDB [SL, CẦN KIỂM mức hỗ trợ]. PostgreSQL mạnh hơn ở hệ extension: pgvector cho tìm kiếm vector, JSONB, row-level security. Đánh đổi: đổi sang PostgreSQL được hệ sinh thái AI nhưng mất độ ổn định của đường chính ERPNext. Kết luận: giữ MariaDB cho dữ liệu giao dịch; nhu cầu RAG thì dùng MariaDB Vector (từ 11.7) hoặc tách một kho vector riêng, đồng bộ qua background job.

## 3. Thang chấm

| Mức | Tiêu chí |
|---|---|
| Tốt | Nêu vấn đề + cơ chế Frappe + ít nhất 1 phương án thay thế + đánh đổi + kết luận theo bối cảnh |
| Đạt | Nêu vấn đề + cơ chế Frappe + một lý do thuyết phục |
| Chưa đạt | Chỉ mô tả "Frappe có cái gì", không trả lời "vì sao"; hoặc sai cơ chế |

## 4. Ngân hàng câu phản biện phải luyện

1. Vì sao ERP cần cơ sở dữ liệu quan hệ có ACID? NoSQL có dùng được không?
2. Vì sao Frappe dùng MariaDB? Đổi sang PostgreSQL được gì, mất gì?
3. Muốn làm chatbot hỏi đáp trên dữ liệu ERPNext (RAG). Embedding lưu ở đâu? Vì sao?
4. RAG trên dữ liệu ERP: làm sao để chatbot không trả lời dữ liệu user không có quyền xem?
5. Vì sao cần Redis khi đã có MariaDB? Bỏ Redis thì sao?
6. Vì sao Frappe dùng RQ mà không dùng Celery hay Kafka?
7. Vì sao mỗi site một database, không dùng một database có cột tenant_id?
8. Frappe là monolith. Có nên tách thành microservices không? Khi nào?
9. Vì sao metadata-driven? Đánh đổi so với viết code thuần (Django, Spring)?
10. Vì sao Link không tạo FOREIGN KEY trong database? Rủi ro gì?
11. Vì sao khóa chính `name` là chuỗi, không phải số tự tăng?
12. Vì sao chứng từ đã submit không được sửa? Liên hệ nguyên tắc kế toán và kiểm toán.
13. Vì sao phân quyền ở tầng ứng dụng, không dùng row-level security của database?
14. Bench CLI so với Docker/Kubernetes: khi nào dùng cái nào?
15. Doanh nghiệp vừa và nhỏ ở Việt Nam: chọn ERPNext, Odoo, SAP Business One hay tự xây? Tiêu chí?
16. Dữ liệu khách hàng trong ERPNext gửi sang LLM bên ngoài: rủi ro gì theo Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP? Thiết kế thế nào?

## 5. Theo dõi

- `knowledge/diem-yeu.md`: chủ đề · câu hỏi · lỗi · ngày · trạng thái.
- Đầu mỗi buổi luyện, hỏi lại 1–2 câu trong danh sách điểm yếu.
