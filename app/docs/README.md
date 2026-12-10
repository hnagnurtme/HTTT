# Tài liệu Thiết kế Nghiệp vụ & Kiến trúc Hệ thống PAAMS (`app/docs`)

> **Dự án:** **PAAMS** (*Public Asset Administration & Management System*) — Hệ thống quản lý Quỹ đất công ích (5%) và Tài sản công cấp Xã / Phường / Đặc khu trên nền **Frappe Framework & ERPNext (version-15)** tích hợp **AI Agent**.  
> **Vai trò thư mục `app/docs/`:** Tài liệu đặc tả chuẩn phục vụ trực tiếp quá trình cài đặt (implement) ứng dụng thật trong thư mục `app/`.  
> **Quy ước nhãn:** `[DOC]` tài liệu/mã nguồn Frappe-ERPNext v15 · `[TECH]` công nghệ khác · `[SL]` suy luận thiết kế · `[CẦN KIỂM]` cần xác minh khi dựng bench thực tế.

---

## 1. Nguồn chân lý và hợp nhất phạm vi

Tài liệu trong `app/docs/` được tổng hợp và đối chiếu từ 3 nguồn gốc trong workspace:

| Nguồn | Vai trò | Đường dẫn |
|---|---|---|
| **Đề tài môn học (Chủ đề 12)** | Chuẩn phạm vi tối thiểu bắt buộc (D1, D2, D3 + AI Agent rà soát) | [require/README.md](../../require/README.md) |
| **Đặc tả pháp lý đất 5% (2026)** | Chuẩn nghiệp vụ & quy trình pháp lý đầy đủ năm 2026 (7 quy trình QT1–QT7, 16 Business Rules `BR-L01..L16`, 6 tác vụ AI Agent) | [docs/paams/DOC.md](../../docs/paams/DOC.md) |
| **Bộ phân tích Gap & Kiến trúc nền** | Phân tích tương thích Frappe/ERPNext v15, PostgreSQL + pgvector, kế hoạch 8 sprint | [docs/paams/_dac-ta-chung.md](../../docs/paams/_dac-ta-chung.md) |

### Điểm hợp nhất quan trọng giữa tài liệu cũ và `DOC.md` (v2.3)

Khi chuyển từ giai đoạn khảo sát (`docs/paams/`) sang đặc tả triển khai (`app/docs/`), các điểm nâng cấp từ `DOC.md` đã được cập nhật làm chuẩn:

1. **Thời hạn cho thuê đất công ích:** Nâng từ `≤ 5 năm` (Luật Đất đai 2013 cũ trong `_dac-ta-chung.md`) lên **`≤ 10 năm`** theo Điều 179 Luật Đất đai 31/2024/QH15, kèm cơ chế ổn định đơn giá theo **chu kỳ 05 năm** và điều chỉnh theo **CPI 5 năm** vào năm thứ 6 (nhắc từ tháng thứ 57 theo Điều 32 NĐ 103/2024).
2. **Mô hình chính quyền 2 cấp (Tỉnh – Xã/Phường/Đặc khu từ 01/07/2025):** Thẩm quyền phê duyệt phương án đấu giá, giá khởi điểm, công nhận kết quả, ký hợp đồng thuê đất và xử phạt VPHC thuộc **Chủ tịch UBND cấp xã**; tự động phân tách địa bàn `Xa` / `Phuong` / `DacKhuDoThi` để áp dụng quy tắc nhân đôi mức phạt (`×2`) đúng phạm vi (Điều 8, 10, 13) và chuyển cấp tỉnh (`Escalate_To_Provincial_Chairman`) khi vượt trần 250 triệu / 500 triệu.
3. **Bổ sung đầy đủ vòng đời pháp lý đất 5%:** Bảng giá đất & Hệ số K tách riêng, Đấu giá theo Điều 56 (`46/VBHN-BNNMT`), Xác minh nguồn gốc lịch sử trước `01/07/2014` (`CV 3921/QLĐĐ`), Thu hồi & Bồi thường chi phí đầu tư còn lại (`NĐ 88/2024`, `NĐ 226/2025`), Xử phạt VPHC 4 nhóm vi phạm (`73/2026/VBHN`), Chuyển đổi đất sang công trình công cộng (`Asset Conversion` liên thông sang Module Tài sản công).
4. **Kiến trúc `Legal Rule Versioning`:** Không hardcode các hằng số pháp lý mà đưa vào `PAAMS Legal Policy` có hiệu lực theo ngày (`effective_from` / `effective_to`), sẵn sàng cho mốc chuyển tiếp `01/03/2027` và Luật Đất đai 2026 (`47/2026/QH16`) hiệu lực `01/07/2027`.
5. **Phân kỳ triển khai thực tế:** Chia rõ **Phase 1 (Core Demo / Đề tài thầy)** và **Phase 2 (Full Pháp lý 2026 theo `DOC.md`)** để không làm quá tải Sprint demo mà vẫn giữ cấu trúc Module & Data Model đúng chuẩn ngay từ ngày đầu.

---

## 2. Bản đồ tài liệu trong `app/docs/`

| STT | Tài liệu | Nội dung chính |
|---|---|---|
| 01 | [01-business-model-and-domain.md](./01-business-model-and-domain.md) | Làm rõ Business Model (B2G, giá trị, trước/sau), mô hình nghiệp vụ 2 cấp, dòng tiền công ích, ma trận tác nhân và ranh giới AI |
| 02 | [02-functional-modules.md](./02-functional-modules.md) | Kiến trúc **5 Module chức năng** của app `paams`, danh sách chi tiết chức năng từng module, truy vết đề tài & `BR-L01..L16`, phân kỳ Phase 1 / Phase 2 |
| 03 | [03-frappe-erpnext-reuse-and-gap.md](./03-frappe-erpnext-reuse-and-gap.md) | Ma trận tận dụng Frappe Framework & ERPNext v15 (Dùng ngay / Cấu hình / Mở rộng / Xây mới), danh sách những thứ **không dùng**, lưu ý kiến trúc DB |
| 04 | [04-data-model-doctypes.md](./04-data-model-doctypes.md) | Toàn bộ Data Model (DocType mới, Child Table, Single DocType, Custom Field trên ERPNext, bảng vector `paams_chunk`), sơ đồ ER & vòng đời trạng thái |
| 05 | [05-implementation-progress.md](./05-implementation-progress.md) | Theo dõi tiến độ triển khai theo từng Phase/Sprint |
| 06 | [06-location-gis-and-land-map-plan.md](./06-location-gis-and-land-map-plan.md) | Kế hoạch triển khai Quản trị Địa bàn 2 cấp (VN API v2), trình vẽ đường bao Polygon (GeoJSON) và Bản đồ GIS / View theo loại đất |
| 07 | [07-ai-chatbot-deployment-and-testing.md](./07-ai-chatbot-deployment-and-testing.md) | Hướng dẫn cấu hình `.env`, triển khai Docker, chạy test tự động, bộ prompt test UI 4 roles (`cloud_hybrid`), setup AI Local Ollama (`on_premise`) và dọn dẹp tài nguyên |
| 08 | [08-ai-chatbot-architecture-and-mechanism.md](./08-ai-chatbot-architecture-and-mechanism.md) | Giải thích cơ chế hoạt động, luồng xử lý 8 bước (kèm ví dụ câu hỏi luật & dữ liệu PII), cách backend khóa phân quyền, chống lộ danh tính, chống bịa số và giá trị của Dual-Mode AI Gateway |

---

## 3. Tóm tắt nhanh: Hệ thống có mấy Module?

App `paams` được tổ chức thành **5 Module chức năng** trên nền Frappe/ERPNext v15:

| # | Tên Module (Frappe Module) | Miền nghiệp vụ | Chức năng cốt lõi |
|---|---|---|---|
| **M1** | **PAAMS Land** (`dat_cong_ich`) | Quỹ đất công ích 5% (D1 + QT1–QT7) | Hồ sơ thửa đất, xác minh nguồn gốc trước 2014, bảng giá & hệ số K, đấu giá thuê đất `≤ 10 năm`, hợp đồng & chu kỳ CPI 5 năm, thu hồi/bồi thường, xử phạt VPHC, `Asset Conversion` |
| **M2** | **PAAMS Public Asset** (`tai_san`) | Tài sản công: Hạ tầng & Thiết bị (D2) | Hồ sơ công trình công cộng, đánh giá xuống cấp, hồ sơ thiết bị & tem QR, điều chuyển (`Asset Movement`), kế hoạch & đợt bảo trì định kỳ, báo sự cố đột xuất |
| **M3** | **PAAMS Review & Audit** (`review`) | Bộ máy rà soát & Kiểm kê tự động (★) | Quét hạn hợp đồng (90/60/30/quá hạn), quét mốc CPI tháng 57 & đất sạch > 90 ngày, quét lịch bảo trì (≤ 15 ngày/trễ hạn), kiểm kê định kỳ quý/năm trên bảng việc dùng chung `PAAMS Review Task` |
| **M4** | **PAAMS AI Agent** (`ai`) | Trợ lý AI & Tiền kiểm pháp lý (D3.2, D3.7) | Gom việc & xếp ưu tiên nhắc việc qua AI Gateway che PII (có fallback mẫu cố định), Compliance Pre-check 6 chốt chặn pháp lý, RAG hỏi đáp văn bản có trích trang |
| **M5** | **PAAMS Core & Governance** (`paams_core`) | Dùng chung, Tài liệu, Điều hành & Quản trị (D3.3–D3.6) | Hộp thư & Workspace, Tài liệu số hóa gắn đa hồ sơ & kiểm toàn vẹn SHA-256, Dashboard Lãnh đạo & Phê duyệt, Phân quyền theo địa bàn, `PAAMS Legal Policy`, Nhật ký kiểm toán bất biến |
