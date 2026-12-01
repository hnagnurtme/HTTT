# Rule 02 – Thẻ học

Có hai loại thẻ:

| Loại | Thư mục | Mẫu | Khi nào |
|---|---|---|---|
| Thẻ cơ bản | `knowledge/the/` | Mục 6 | Mặc định. Học khái niệm, cơ chế, cách áp dụng |
| Thẻ quyết định | `knowledge/the-vi-sao/` | Mục 1–5 | Chỉ khi người học yêu cầu đào sâu "vì sao" |

Mục 1–5 dưới đây áp cho **thẻ quyết định**. Đọc xong thẻ quyết định, người học phải:

1. Vẽ lại kiến trúc và chỉ ra **vai trò** của từng thành phần.
2. Giải thích **vì sao** thiết kế như vậy, so với phương án khác.
3. Nêu **đánh đổi** và điều kiện để quyết định thay đổi.
4. Đưa ra **quyết định thiết kế** cho một tình huống mới, có lý do.

## 1. Cấu trúc một file thẻ quyết định (`knowledge/the-vi-sao/NN-<chu-de>.md`)

1. **Đầu file:** tiêu đề, khối quy ước nhãn. Link tới sơ đồ gốc dạng `[Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png)`.
2. **Bài toán hệ thống:** chủ đề này giải quyết yêu cầu gì của một HTTT doanh nghiệp. Viết từ góc người thiết kế, chưa nói Frappe.
3. **Sơ đồ tổng quan:** `flowchart`, kèm chú thích.
4. **Các thẻ quyết định** theo mẫu mục 2. Đây là phần chính, chiếm khoảng 60% file.
5. **Phân tích sơ đồ gốc:** sơ đồ `docs/architect/` vẽ đúng gì, đơn giản hóa gì, thiếu gì.
6. **Phân tích lỗi (failure analysis):** bảng "Nếu thành phần X hỏng hoặc bị bỏ thì sao, phát hiện bằng gì, khắc phục thế nào".
7. **Tình huống thiết kế:** 1–2 đề bài thực tế. Có lời giải: quyết định, lý do, đánh đổi.
8. **Minh chứng thực hành:** lệnh hoặc code ngắn để **kiểm chứng** một lập luận. Không phải hướng dẫn cài đặt dài.
9. **Câu hỏi phản biện:** 6–10 câu dạng "vì sao", "nếu… thì sao", "so sánh". Đáp án gợi ý trong `<details>`.

## 2. Mẫu thẻ quyết định

```
### QĐ-NN.x. <Tên quyết định, dạng câu hỏi> – ví dụ: Vì sao Frappe dùng MariaDB?

| Mục | Nội dung |
|---|---|
| Vấn đề | Yêu cầu hệ thống nào cần đáp ứng |
| Frappe chọn | Thiết kế hiện tại [DOC] |
| Phương án thay thế | 2–3 phương án có thật |
| Tiêu chí so sánh | Toàn vẹn, hiệu năng, chi phí, vận hành, hệ sinh thái, kỹ năng đội ngũ |
| Vì sao chọn | Lý do. Ghi [DOC] nếu tài liệu nói, [SL] nếu suy luận |
| Đánh đổi | Được gì, mất gì |
| Bối cảnh 2026 | AI/LLM, vector, cloud-native, pháp lý dữ liệu thay đổi điều gì |
| Khi nào nên đổi | Tín hiệu cho thấy quyết định không còn đúng |

- Bằng chứng / minh chứng: lệnh, file, đoạn mã nguồn.
- Liên hệ lý thuyết HTTT: khái niệm tương ứng.
- Bẫy lập luận: câu trả lời sai hay gặp khi bảo vệ.
```

Bảng so sánh phương án viết riêng khi có từ 3 phương án trở lên:

| Tiêu chí | Phương án A | Phương án B | Phương án C |
|---|---|---|---|

## 3. Yêu cầu chất lượng

- Mỗi thẻ quyết định phải có ít nhất 2 phương án thay thế **có thật**.
- Mỗi file phải có ít nhất 1 thẻ quyết định nói về bối cảnh AI/vector/RAG nếu chủ đề có liên quan.
- Lý do thiết kế không có trong tài liệu chính thức: gắn `[SL]`. Không viết như sự thật.
- Tính năng mới (MariaDB Vector, pgvector, app AI của Frappe): ghi phiên bản và nguồn, hoặc `[CẦN KIỂM]`.
- Không dài dòng liệt kê lệnh. Bảng lệnh tối đa một bảng mỗi file, đặt ở phần minh chứng.

## 4. Đánh số

- Thẻ quyết định: `QĐ-<NN>.<x>`, NN là số file.
- Hình: `Hình T<NN>.<x>`.

## 5. Khi bổ sung thẻ

- File đã có thì bổ sung, không ghi đè.
- Sau khi tạo thẻ, hỏi người học 1 câu phản biện theo chế độ Giảng (rule 03).

## 6. Thẻ cơ bản (`knowledge/the/NN-<chu-de>.md`)

Mục tiêu: hiểu khái niệm, cơ chế, và làm được. Lý do thiết kế chỉ nêu 1 câu ("Vì sao tồn tại"). Muốn đào sâu thì trỏ sang file cùng tên trong `the-vi-sao/`.

Cấu trúc file:

1. Tổng quan chủ đề: mục tiêu, sơ đồ tư duy, liên hệ thẻ khác.
2. Các thẻ khái niệm theo mẫu dưới.
3. Chỗ sơ đồ gốc đơn giản hóa (nếu có).
4. Bài thực hành (lab) chạy được trên bench.
5. Câu hỏi tự kiểm tra, đáp án gợi ý trong `<details>`.

Mẫu một thẻ:

```
## <Tên khái niệm> (<thuật ngữ tiếng Anh>)
- Định nghĩa: 1–2 câu.
- Vì sao tồn tại: 1 câu.
- Thành phần / cách hoạt động:
- Hình phải vẽ lại được:
- Áp dụng: <lệnh, code, hoặc tình huống>
- Liên hệ lý thuyết HTTT:
- Bẫy hay gặp:
```
