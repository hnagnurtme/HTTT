---
description: Tạo hoặc bổ sung thẻ khái niệm Frappe/ERPNext theo rule 02
argument-hint: "<chủ đề | tên khái niệm>"
---

Tạo thẻ khái niệm cho: $ARGUMENTS

1. Đọc `rules/02-the-khai-niem.md` và `rules/01-nguon-trich-dan.md`.
2. Xem sơ đồ liên quan trong `docs/architect/` nếu chủ đề có trên sơ đồ.
3. Tìm file thẻ phù hợp trong `knowledge/the/` hoặc `knowledge/the-vi-sao/` (bảng ở `CLAUDE.md` mục 5).
   - Khái niệm thuộc file nào thì bổ sung vào file đó, không ghi đè. Không thuộc file nào thì tạo file mới `NN-<ten-ngan>.md`.
4. Mặc định viết **thẻ cơ bản** (rule 02 mục 6) vào `knowledge/the/`. Nếu tham số có chữ "vì sao": viết **thẻ quyết định** (rule 02 mục 2) vào `knowledge/the-vi-sao/`.
5. Cuối cùng hỏi người học 1 câu phản biện ("vì sao" hoặc "nếu… thì sao"), theo chế độ Giảng của `rules/03-mentor-van-dap.md`.
