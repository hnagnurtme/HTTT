# Kịch bản slide PAAMS: flow và ảnh dùng cho từng slide

> Dành cho cả nhóm khi dựng slide. Nội dung chi tiết nằm ở các file tài liệu `01`–`08`, file này chỉ chốt **thứ tự, câu hỏi mỗi slide trả lời, và ảnh nào đặt ở đâu**.
> Ảnh nằm trong `docs/paams/img/`, đều là 16:9 (1800×1013) trừ khi ghi khác.

## Mạch chung

**Vấn đề → Quyết định → Chi tiết → Bằng chứng → Giới hạn.**

Mỗi slide trả lời câu hỏi mà slide trước để lại. Khi nói, chuyển slide bằng câu hỏi đó, ví dụ: "Vậy ERPNext đáp ứng được bao nhiêu?" rồi sang slide gap.

## Bản đầy đủ (khoảng 15–20 phút)

| # | Slide | Câu hỏi slide trả lời | Ảnh | Nội dung lấy từ |
|---|---|---|---|---|
| 1 | Hiện trạng | Đang có vấn đề gì? Có số liệu không? | Chưa có. Dùng chữ và số liệu | `require/README.md` (đề bài), `DOC.md` (pháp lý đất công ích) |
| 2 | Khách hàng và các bên liên quan | Ai dùng, mỗi người làm gì? | Chưa có. Dùng bảng vai trò | `01`–`03` mục tác nhân; vai trò PAAMS Land Officer, Asset Officer, Leader, Admin ở `_dac-ta-chung.md` mục 3 (D3.6). Slide này làm nền cho phần phân quyền sau |
| 3 | Mục tiêu, build hay buy | Tự xây hay mua/dùng nền có sẵn? | Không cần. Bảng so sánh 2 cột | `knowledge/the-vi-sao/01-tong-quan-frappe-erpnext.md` |
| 4 | Vì sao chọn ERPNext | Chọn gì, vì sao? | Không cần. **Một slide, một quyết định** | Như slide 3 |
| 5 | Kiến trúc nghiệp vụ tổng quan | Hệ thống gồm những khối nào? | `00-kien-truc-nghiep-vu.png` | Hình 0: D1, D2 nối xuống D3 dùng chung |
| 6 | D1 Quỹ đất công ích | D1 gồm gì, ERPNext đáp ứng tới đâu? | `01-phan-ra-D1.png` → `04b-gap-D1-slide.png` | `01-phan-ra-D1-...md`, `04-gap-D1-erpnext.md` |
| 7 | D2 Tài sản công | Như trên cho D2 | `02-phan-ra-D2.png` → `05b-gap-D2-slide.png` | `02-...md`, `05-gap-D2-erpnext.md` |
| 8 | D3 Dùng chung | Như trên cho D3 | `03-phan-ra-D3.png` → `06b-gap-D3-slide.png` | `03-...md`, `06-gap-D3-erpnext.md` |
| 9 | Tổng hợp gap | Cộng lại, ERPNext giúp được bao nhiêu? | `06c-tong-hop-gap.png` | 60 hạng mục: 45% tận dụng, 13% điều chỉnh, 42% làm mới. Câu chốt: **58% hạng mục dùng lại ERPNext/Frappe** |
| 10 | Kiến trúc hệ thống | Chạy trên gì, vì sao chọn từng thành phần? | `07-kien-truc.png`, `07b-kien-truc-phan-mem.png` | `07-kien-truc-he-thong.md` mục 3.2, 4; `07b-kien-truc-phan-mem.md` mục 4 |
| 11 | Kết quả | Làm được gì, có chạy thật không? | Chưa có. Ảnh chụp màn hình app và demo trực tiếp | Bảng vấn đề → tính năng; app trong `app/` |
| 12 | Đánh đổi, hạn chế, hướng phát triển, kế hoạch | Còn thiếu gì, làm tiếp thế nào? | Chưa có ảnh PNG. File 08 có sơ đồ Mermaid | `08-ke-hoach-trien-khai.md` (lộ trình, rủi ro); `07` mục 4.3 (rủi ro PostgreSQL), mục 6 (dữ liệu cá nhân, Luật BVDLCN 2025) |

### Ghi chú cho từng slide

- **Slide 6–8:** mỗi phân hệ có 2 ảnh. Chiếu ảnh phân rã trước, nói "phân hệ này có những chức năng gì". Sau đó chiếu ảnh gap, nói "ERPNext có sẵn gì, phải làm thêm gì". Có thể tách thành 2 slide hoặc dùng hiệu ứng chuyển ảnh trên cùng một slide.
- **Slide 6–8, ảnh gap:** dùng bản `04b/05b/06b-...-slide.png`. Bản `04/05/06-gap-*.png` là bảng chi tiết cho tài liệu, quá dày để chiếu.
- **Slide 9:** 58% là tỷ lệ theo **số hạng mục**, không theo công sức. Một hạng mục làm mới tốn công hơn một hạng mục tận dụng. Ảnh đã ghi rõ điều này. Nếu bị hỏi "tiết kiệm 58% công sức à?", trả lời đúng như vậy. Không nói quá.
- **Slide 10:** `07-kien-truc.png` là hạ tầng (container, DB, AI Gateway). `07b-kien-truc-phan-mem.png` là phần mềm (bench, app, site mỗi xã). Nếu thiếu thời gian, chỉ chiếu `07`.
- **Slide 12:** nêu rủi ro lớn nhất trước: ERPNext v15 chưa hỗ trợ chính thức PostgreSQL, nên phải có Sprint 0 chạy thử và phương án quay về MariaDB.

## Bản rút gọn (khoảng 10 phút)

| # | Slide | Ảnh |
|---|---|---|
| 1 | Hiện trạng và các bên liên quan (gộp slide 1 và 2) | – |
| 2 | Build hay buy, chọn ERPNext (gộp slide 3 và 4) | – |
| 3 | Kiến trúc nghiệp vụ | `00-kien-truc-nghiep-vu.png` |
| 4 | D1 | `01-phan-ra-D1.png`, `04b-gap-D1-slide.png` |
| 5 | D2 | `02-phan-ra-D2.png`, `05b-gap-D2-slide.png` |
| 6 | Kiến trúc hệ thống, kèm con số gap 58% | `07-kien-truc.png`, `06c-tong-hop-gap.png` (hoặc chỉ ghi con số) |
| 7 | Kết quả và demo | Ảnh chụp app |
| 8 | Hạn chế, hướng phát triển, kế hoạch | – |

Bỏ slide D3 (slide 8 bản đầy đủ). Nhắc D3 một câu ở slide kiến trúc nghiệp vụ. Đưa con số tổng hợp gap vào slide kiến trúc hệ thống.

## Ảnh còn thiếu

| Ảnh | Dùng cho | Ai làm |
|---|---|---|
| Ảnh hoặc số liệu hiện trạng | Slide 1 | |
| Sơ đồ các bên liên quan | Slide 2 | |
| Ảnh chụp màn hình app | Slide 11 | |
| Lộ trình triển khai (render Mermaid trong file 08) | Slide 12 | |

## Sinh lại ảnh

Ảnh sinh từ script trong `docs/paams/diagrams/`. Khi sửa nội dung, sửa script rồi chạy lại. Không sửa tay file PNG.

```bash
cd docs/paams/diagrams
python3 gen-phan-ra.py      # Hình 1–3
python3 gen-gap-slide.py    # Hình 4b–6b
python3 gen-tong-quan.py    # Hình 0 và 6c (6c đọc số từ gen-gap-slide.py)
./render.sh src/00-kien-truc-nghiep-vu.html ../img/00-kien-truc-nghiep-vu.png 1800
./render.sh src/06c-tong-hop-gap.html ../img/06c-tong-hop-gap.png 1800
```

Sửa số liệu gap ở `gen-gap-slide.py` thì phải chạy lại cả `gen-tong-quan.py`. Nếu không, Hình 6c sẽ lệch với 4b–6b.
