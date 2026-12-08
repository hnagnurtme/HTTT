# 02. Kiến trúc 5 Module Chức năng của Hệ thống PAAMS

> Tài liệu này phân rã toàn bộ hệ thống PAAMS thành **5 Module chức năng** (tương ứng 5 Frappe Modules trong custom app `paams`), liệt kê chi tiết từng nhóm chức năng, truy vết ngược về Đề tài (`D1–D3`) và Chuẩn pháp lý 2026 (`QT1–QT7`, `BR-L01..L16`), đồng thời phân định rõ phạm vi triển khai **Phase 1 (Core Demo)** và **Phase 2 (Full Pháp lý 2026)**.

---

## 1. Sơ đồ Tổng quan 5 Module Chức năng

```mermaid
flowchart LR
    subgraph M1["M1. PAAMS Land (Đất 5%)"]
        M1A["1.1 Thửa đất, Biến động & Nguồn gốc"]
        M1B["1.2 Bảng giá & Đấu giá (≤ 10 năm)"]
        M1C["1.3 Hợp đồng, Tiền thuê & CPI 5 năm"]
        M1D["1.4 Thu hồi & Xử phạt VPHC"]
    end

    subgraph M2["M2. PAAMS Public Asset (Tài sản công)"]
        M2A["2.1 Hạ tầng & Đánh giá xuống cấp"]
        M2B["2.2 Thiết bị, Tem QR & Điều chuyển"]
        M2C["2.3 Bảo trì định kỳ & Sự cố"]
    end

    subgraph M3["M3. PAAMS Review & Audit ★"]
        M3A["3.1 Quét hạn HĐ & Mốc quỹ đất 5%"]
        M3B["3.2 Quét lịch bảo trì (≤ 15 ngày)"]
        M3C["3.3 Kiểm kê định kỳ Quý/Năm"]
    end

    subgraph M4["M4. PAAMS AI Agent"]
        M4A["4.1 Nhắc việc qua AI Gateway"]
        M4B["4.2 Tiền kiểm pháp lý (6 chốt)"]
        M4C["4.3 RAG Hỏi đáp (mở rộng)"]
    end

    subgraph M5["M5. PAAMS Core & Governance"]
        M5A["5.1 Hộp thư & Việc của tôi"]
        M5B["5.2 Tài liệu số & SHA-256"]
        M5C["5.3 Dashboard & Phê duyệt"]
        M5D["5.4 Quyền, Legal Policy & Audit"]
    end

    M1A -->|"Asset Conversion"| M2A
    M1 --> M3
    M2 --> M3
    M3 --> M4
    M4 --> M5
```
*Hình 2.1. Kiến trúc 5 Module chức năng của ứng dụng `paams` (17 nhóm chức năng trong 5 module).*  
*Nguồn: Hợp nhất từ [require/README.md](../../require/README.md) và [docs/paams/DOC.md](../../docs/paams/DOC.md).*

### Bảng phân kỳ triển khai (Phasing)

| Nhãn phạm vi | Ý nghĩa |
|---|---|
| **`P1` (Phase 1 — Core Đề tài & Demo)** | Bắt buộc có trong bản demo bảo vệ đề tài Chủ đề 12 (`D1.1–D1.4`, `D2.1–D2.4`, `D3.1–D3.6`). |
| **`P2` (Phase 2 — Full Pháp lý 2026)** | Bổ sung đầy đủ quy trình pháp lý đất 5% theo `DOC.md` v2.3 (Đấu giá Đ.56, Bảng giá + Hệ số K, Nguồn gốc trước 2014, Chu kỳ CPI 5 năm, Thu hồi NĐ 88, Xử phạt Xã/Phường `×2`, Tiền kiểm 6 chốt). |
| **`MR` (Mở rộng)** | Tính năng ngoài đề bài chính (`D2.5` Báo sự cố, `D2.2.6` Thanh lý thiết bị, `D3.7` RAG hỏi đáp). |

---

## 2. Chi tiết từng Module Chức năng

### Module 1: `PAAMS Land` (`dat_cong_ich`) — Quản lý Quỹ đất công ích 5%

**Mục tiêu:** Quản lý chặt từng thửa đất công ích 5% từ khâu xác minh nguồn gốc, đấu giá cho thuê (≤ 10 năm), thu tiền thuê theo chu kỳ 5 năm, đến thu hồi/bồi thường, xử phạt vi phạm hành chính và chuyển đổi sang công trình công cộng.

| Nhóm | Mã tham chiếu | Chức năng cụ thể | Nghiệp vụ & Ràng buộc cốt lõi (`BR-Lxx`) | Phạm vi |
|---|---|---|---|---|
| **1.1 Hồ sơ thửa đất & Biến động** | `D1.1`, `D1.2`, `QT1`, `QT5` | • Thêm/cập nhật hồ sơ thửa đất (tờ bản đồ, số thửa, diện tích, loại đất, địa bàn, `unit_type`, `is_rice_land`)<br>• Tách **Trạng thái pháp lý** (`Active_5Percent_Fund`, `Origin_Unverified`, `Converted_Public_Facility`) và **Hiện trạng thực tế** (`Vacant_Clean`, `Leased`, `Encroached_Pre2014`, `Encroached_Post2014`, `Expired_Unreturned`)<br>• Ghi nhận biến động hiện trạng (bắt buộc lý do, biên bản)<br>• Luồng xác minh nguồn gốc lịch sử trước `01/07/2014`<br>• **Asset Conversion**: chuyển đất 5% sang xây công trình công cộng → tự động giảm diện tích quỹ đất và tạo công trình bên Module 2 | **BR-L01:** Khóa cứng `allow_red_book = False`; nếu lấn chiếm trước `01/07/2014` hoặc chưa rõ nguồn gốc → mở luồng `Review_Origin_And_Reclassify`, cấm tự cưỡng chế.<br>**BR-L13:** Liên thông `Asset Conversion` sang Module 2. | `P1` (Hồ sơ & Biến động)<br>`P2` (Nguồn gốc 2014 & Asset Conversion) |
| **1.2 Định giá & Đấu giá cho thuê** | `QT2`, `Đ.56` | • Quản lý danh mục Cá nhân thuê đất (`PAAMS Lessee`, có cờ vợ/chồng chung QSDĐ và lịch sử cấm đấu giá 6 tháng – 5 năm)<br>• Quản lý **Bảng giá đất** (`HĐND tỉnh`) và **Hệ số K hằng năm** (`UBND tỉnh`)<br>• Lập Phương án đấu giá & trình Chủ tịch UBND xã duyệt<br>• Quản lý Tổ chức ĐG (trần phí ≤ 10%) hoặc Hội đồng ĐG cấp xã; tiền đặt trước 5–20%<br>• Xử lý phiên ĐG: chặn `< 2` người hợp lệ (`Auction Failed`, tăng `failed_auction_count`); `≥ 2` lần mở cửa sổ 12 tháng<br>• Công nhận KQ, xử lý Bỏ cọc (hủy KQ, tịch thu cọc, cấm ĐG) | **BR-L04, L05, L06, L07, L08:** Tách 2 bảng giá, trần phí ≤ 10%, `< 2` người là không thành, không trao đất 1 người, tịch thu cọc khi bỏ cọc. | `P2` |
| **1.3 Hợp đồng thuê đất & Tiền thuê** | `D1.3`, `QT3`, `QT4` | • Lập dự thảo hợp đồng, ký & kích hoạt (thửa tự chuyển `Leased`; mỗi thửa chỉ 1 HĐ hiệu lực)<br>• Theo dõi nghĩa vụ tiền thuê hằng năm (`PAAMS Rent Schedule`), chỉ `Paid` khi có biên lai NSNN hoặc quyết định miễn/giảm thiên tai/dịch bệnh<br>• Điều chỉnh đơn giá chu kỳ 05 năm theo CPI (nhắc tháng thứ 57)<br>• Kiểm tra thực địa & Checklist đất chuyên trồng lúa (≤ 20% DT, sâu ≤ 120 cm)<br>• 3 luồng kết thúc/thanh lý: hết hạn chuẩn, trả đất sớm (Đ.82), qua đời/mất NLHVDS; kiểm tra kép (công nợ = 0 + biên bản bàn giao sạch)<br>• Lập hợp đồng chu kỳ mới (link `hop_dong_truoc`), cấm tự gia hạn | **BR-L02, L03, L09, L10, L11, L12:** Thời hạn `≤ 10 năm`, trả tiền hằng năm, cá nhân địa phương, không tự động gia hạn, đối soát Kho bạc, checklist đất lúa. | `P1` (HĐ + Workflow + Tiền thuê + Thanh lý)<br>`P2` (Mốc CPI tháng 57, Miễn giảm, Đất lúa) |
| **1.4 Thu hồi đất & Bồi thường** | `QT6` | • Phát hành Thông báo thu hồi trước ≥ 60 ngày<br>• Khóa bồi thường về đất = 0<br>• Tính chi phí đầu tư vào đất còn lại theo 2 chế độ: `Has_Vouchers` ($P = \frac{P_1+P_2+P_3+P_4}{T_1} \times T_2$, quy đổi giá thị trường, $T_1$ tính từ ngày đầu tư) và `No_Vouchers_Provincial_Rate`<br>• Hoàn trả tiền thuê trả trước chưa dùng hết & bồi thường cây trồng/vật nuôi | **BR-L14:** Đủ 4 khoản quyết toán theo Đ.101, 103, 107 LĐĐ & Đ.17 NĐ 88/2024 (sửa bởi NĐ 226/2025). | `P2` |
| **1.5 Xử phạt VPHC & Cưỡng chế** | `QT7` | • Lập hồ sơ 4 nhóm vi phạm: (1) Lấn chiếm Đ.13, (2) Chuyển mục đích Đ.8–10, (3) Cho thuê lại + thu số lợi bất hợp pháp Đ.18, (4) Bỏ hoang 12/18 tháng + buộc dùng 60 ngày Đ.24<br>• Áp dụng ngoại lệ bất khả kháng (`is_force_majeure`)<br>• Tính khung phạt tự động theo `unit_type` (Xã vs Phường/Đặc khu) và chủ thể (Cá nhân/Vợ chồng = 1 cá nhân vs Tổ chức)<br>• Khóa duyệt & chuyển `Escalate_To_Provincial_Chairman` nếu vượt trần 250tr/500tr | **BR-L15, L16:** Chỉ `×2` địa bàn Phường/Đặc khu với **Đ.8, Đ.10, Đ.13** (KHÔNG `×2` địa bàn với Đ.18, Đ.24); đủ 60 ngày khắc phục bỏ hoang mới thu hồi. | `P2` |

---

### Module 2: `PAAMS Public Asset` (`tai_san`) — Quản lý Tài sản công (Hạ tầng & Thiết bị)

**Mục tiêu:** Quản lý tập trung toàn bộ công trình hạ tầng công cộng và thiết bị, dụng cụ thuộc UBND cấp xã/phường trên cùng nền sổ tài sản, chuyển từ sửa chữa bị động sang bảo trì định kỳ theo kế hoạch.

| Nhóm | Mã tham chiếu | Chức năng cụ thể | Nghiệp vụ & Tích hợp | Phạm vi |
|---|---|---|---|---|
| **2.1 Hồ sơ hạ tầng công cộng** | `D2.1`, `QT5` | • Thêm/cập nhật công trình (nhà văn hóa, trạm y tế, trường mầm non, tiểu học...): loại công trình, vị trí, diện tích sàn, số phòng, năm sử dụng<br>• Tiếp nhận tự động công trình mới từ `Asset Conversion` (liên kết ngược `source_land_parcel`)<br>• Chấm mức xuống cấp (Tốt / Xuống cấp nhẹ / Xuống cấp nghiêm trọng), lưu lịch sử & ảnh; tự động gợi ý lập kế hoạch bảo trì khi "Nghiêm trọng"<br>• Tra cứu, lọc công trình theo loại, mức xuống cấp, địa bàn | Tắt khấu hao kế toán; dùng `is_existing_asset` với công trình hiện hữu; bắt buộc ghi vết mọi chỉnh sửa. | `P1` |
| **2.2 Hồ sơ thiết bị, dụng cụ & QR** | `D2.2` | • Thêm/cập nhật thiết bị (máy tính, máy in, máy chiếu, bàn ghế, âm thanh...): chủng loại, model, phòng ban, người giữ<br>• Chặn trùng số `serial_no`<br>• Sinh mã QR duy nhất & in tem dán thiết bị (Print Format 50×30 mm)<br>• Quét QR mở trực tiếp hồ sơ thiết bị (`/app/asset/<name>`)<br>• Điều chuyển thiết bị giữa phòng ban / người giữ, lưu lịch sử bàn giao<br>• Đề xuất và duyệt ngừng sử dụng / thanh lý thiết bị | Đảm bảo mỗi thiết bị có 1 định danh duy nhất; điều chuyển có chứng từ `Asset Movement`. | `P1` (Hồ sơ, QR, Điều chuyển)<br>`MR` (Thanh lý thiết bị) |
| **2.3 Kế hoạch & Thực hiện bảo trì** | `D2.3` | • Lập kế hoạch bảo trì định kỳ cho công trình (chu kỳ 3/6/12 tháng...)<br>• Trình Lãnh đạo duyệt kế hoạch bảo trì lớn (chi phí dự kiến > `big_plan_threshold`)<br>• Sinh các đợt bảo trì theo chu kỳ; dời lịch hoặc hủy đợt (bắt buộc ghi lý do)<br>• Ghi nhận kết quả (ngày thực tế, chi phí, biên bản nghiệm thu/hóa đơn) → tự sinh đợt kế tiếp<br>• Xem lịch sử & tổng chi phí bảo trì từng công trình | Kết nối trực tiếp sang Module 3 để quét cảnh báo ≤ 15 ngày và trễ hạn. | `P1` |
| **2.4 Tiếp nhận & Xử lý sự cố** | `D2.5` | • Tiếp nhận báo cáo sự cố hỏng hóc kèm ảnh và mức khẩn cấp<br>• Xác minh sự cố (cần sửa / không cần sửa / trùng)<br>• Sinh đợt bảo trì đột xuất (chảy lại vào luồng bảo trì 2.3 & quét 3.2) và cập nhật mức xuống cấp công trình | Tái sử dụng luồng bảo trì sẵn có, không tạo luồng cảnh báo song song. | `MR` |

---

### Module 3: `PAAMS Review & Audit` (`review`) — Bộ máy Rà soát & Kiểm kê tự động (★)

**Mục tiêu:** Đảm nhận toàn bộ 3 yêu cầu rà soát tự động cốt lõi của đề tài và các tác vụ giám sát nghiệp vụ chủ động trong `DOC.md`. **Nguyên tắc:** Job chỉ đọc dữ liệu nghiệp vụ và sinh việc vào bảng dùng chung `PAAMS Review Task`, tuyệt đối không tự sửa trạng thái pháp lý của chứng từ gốc.

| Nhóm | Mã tham chiếu | Chức năng cụ thể | Logic & Chống trùng | Phạm vi |
|---|---|---|---|---|
| **3.1 Rà soát hạn HĐ & Mốc quỹ đất 5%** | `D1.4 ★`, `DOC.md 4.3` | • **Quét hạn hợp đồng hằng ngày (`D1.4`):** phân 4 mức `≤ 90` (thông báo), `≤ 60` (cảnh báo), `≤ 30` (khẩn cấp), `< 0` (quá hạn — báo cả Lãnh đạo)<br>• **Quét mốc CPI năm thứ 6:** nhắc vào **tháng thứ 57** đối với hợp đồng `> 5 năm` (`BR-L10`)<br>• **Quét chống thất thu:** phát hiện thửa `Vacant_Clean` để trống `> 90 ngày` chưa có phương án đấu giá<br>• **Quét công nợ & hạn 60 ngày:** nhắc nợ tiền thuê quá hạn, nhắc mốc 60 ngày thông báo thu hồi và 60 ngày khắc phục bỏ hoang (`Đ.24`)<br>• Xử lý việc rà soát (bắt buộc chọn `outcome`), tự đóng việc khi hợp đồng thanh lý/kết thúc | Khóa `dedup_key = "{doctype}|{name}|{level}|{due_date}"` (`UNIQUE` DB) chặn sinh trùng khi chạy nhiều lần/song song. | `P1` (Quét hạn HĐ 90/60/30/quá hạn)<br>`P2` (CPI tháng 57, đất trống >90 ngày, mốc 60 ngày) |
| **3.2 Rà soát lịch bảo trì hạ tầng** | `D2.4 ★` | • Quét hằng ngày mọi đợt bảo trì chưa hoàn thành/chưa hủy<br>• Cảnh báo sắp đến hạn `≤ 15 ngày`<br>• Cảnh báo trễ hạn (giao cả Cán bộ CSVC và Lãnh đạo UBND)<br>• Cảnh báo lại khi đợt bảo trì bị dời sang ngày mới (`due_date` đổi → `dedup_key` mới)<br>• Tự đóng việc khi đợt bảo trì hoàn thành hoặc hủy | Dùng chung `PAAMS Review Task`; đảm bảo đợt dời lịch không bị bỏ sót. | `P1` |
| **3.3 Rà soát / Kiểm kê tài sản định kỳ** | `D3.1 ★` | • Cấu hình chu kỳ (Quý / Năm) và ngày kích hoạt (mặc định ngày 15 tháng cuối quý)<br>• Đúng ngày tự lập **1 đợt rà soát/kỳ/địa bàn** (`PAAMS Inventory Campaign`)<br>• Tự động tổng hợp danh mục cả Thửa đất (M1) + Công trình + Thiết bị (M2)<br>• Giao việc nhắc cán bộ địa chính; ghi nhận kết quả từng tài sản: `Khớp` / `Sai lệch` / `Không tìm thấy` (hỗ trợ quét QR xác nhận thiết bị)<br>• Báo cáo tỷ lệ hoàn thành & danh sách sai lệch trình Lãnh đạo | Unique (`dia_ban`, `ky`) chống lập trùng đợt; Dynamic Link gom cả 2 miền tài sản vào cùng 1 đợt kiểm kê. | `P1` |

---

### Module 4: `PAAMS AI Agent` (`ai`) — Trợ lý AI & Tiền kiểm Pháp lý

**Mục tiêu:** Hiện thực hóa phần **"ERP + AI"** của đề tài và các tác vụ thông minh trong `DOC.md` một cách an toàn, có kiểm soát và tuân thủ bảo vệ dữ liệu cá nhân.

| Nhóm | Mã tham chiếu | Chức năng cụ thể | Kiểm soát & Fallback | Phạm vi |
|---|---|---|---|---|
| **4.1 AI Agent Nhắc việc thông minh** | `D3.2`, `DOC.md 4.3` | • Gom các `PAAMS Review Task` đang mở theo từng cán bộ mỗi sáng (`cron 07:00`, queue `long`)<br>• Xếp ưu tiên bằng quy tắc kết hợp ngữ cảnh (quá hạn > khẩn cấp > mức xuống cấp nghiêm trọng)<br>• Che PII (Họ tên, CCCD, SĐT, Địa chỉ) qua **AI Gateway** trước khi gọi LLM<br>• Soạn bản tóm tắt dễ hiểu: việc gì, vì sao gấp, gợi ý bước xử lý tiếp theo; lưu vết vào `PAAMS AI Digest` | • **Fallback:** LLM lỗi/timeout/sai JSON → gửi ngay bằng `Email Template` cố định.<br>• **Validate ID:** LLM chỉ được tóm tắt các task ID hợp lệ trong đầu vào.<br>• **Quyền:** User `paams-ai` không có quyền ghi vào các DocType nghiệp vụ. | `P1` |
| **4.2 Tiền kiểm pháp lý (`Compliance Pre-check`)** | `DOC.md 4.3 #6` | • Chạy trước khi trình Chủ tịch UBND xã ký Phương án đấu giá hoặc Quyết định xử phạt, kiểm tra 6 chốt chặn:<br>  1. Phí đấu giá `≤ 10%`<br>  2. Thời hạn thuê `≤ 10 năm`<br>  3. Chặn trao đất khi `< 2` người hợp lệ<br>  4. Nhân đôi (`×2`) tại Phường/Đặc khu đúng phạm vi `Đ.8, Đ.10, Đ.13` (không `×2` Đ.18, Đ.24)<br>  5. Gom vợ chồng chung QSDĐ = 1 cá nhân<br>  6. Cảnh báo vượt trần `250tr/500tr` cần chuyển tỉnh + kiểm tra `is_force_majeure` & mốc 60 ngày Đ.24 | Kết hợp kiểm tra tất định ở Server + tóm tắt giải trình căn cứ pháp lý cho Lãnh đạo trước khi bấm Approve. | `P2` |
| **4.3 Tra cứu hồ sơ & Pháp lý (RAG)** | `D3.7` | • Chunking & embedding văn bản đính kèm (hợp đồng, quyết định, biên bản) vào `paams_chunk` (`pgvector` HNSW)<br>• Hỏi đáp tiếng Việt có trích dẫn đúng tên tài liệu & số trang (`#page=NN`)<br>• Từ chối trả lời khi không tìm thấy căn cứ đạt ngưỡng | Bắt buộc lọc quyền theo `Location` + `frappe.has_permission` **trước** khi đưa đoạn văn vào prompt LLM. | `MR` |

---

### Module 5: `PAAMS Core & Governance` (`paams_core`) — Dùng chung, Điều hành & Quản trị

**Mục tiêu:** Cung cấp hạ tầng vận hành chung cho cán bộ, lãnh đạo và quản trị viên: hộp thư, lưu trữ tài liệu số an toàn, dashboard điều hành, phân quyền địa bàn, chính sách pháp lý động và nhật ký kiểm toán không thể sửa/xóa.

| Nhóm | Mã tham chiếu | Chức năng cụ thể | Cơ chế đảm bảo | Phạm vi |
|---|---|---|---|---|
| **5.1 Hộp thư & Việc cần xử lý** | `D3.3` | • Hộp thư nhắc việc phân mức (Thông báo / Cảnh báo / Khẩn cấp), đánh dấu đã đọc<br>• Workspace "Việc của tôi": danh sách `PAAMS Review Task` lọc theo người phụ trách, cập nhật trạng thái (`Mở` → `Đang xử lý` → `Đã xong` / `Bỏ qua` bắt buộc ghi lý do)<br>• Đi thẳng từ thông báo tới hồ sơ gốc | Đẩy thông báo realtime qua Socket.IO (`:9000`). | `P1` |
| **5.2 Tài liệu số hóa & Toàn vẹn tệp** | `D3.4` | • Tải lên tài liệu số (quyết định, hợp đồng, biên bản, ảnh hiện trạng), đính kèm private<br>• Một tài liệu có thể gắn nhiều hồ sơ (Thửa đất, Hợp đồng, Công trình, Thiết bị, Đợt bảo trì)<br>• Kiểm tra toàn vẹn định kỳ bằng đối soát mã băm `SHA-256` phát hiện tệp bị sửa trái phép<br>• Xem/tải đúng quyền & địa bàn | File private qua NGINX `X-Accel-Redirect`, lưu trên Object Storage theo prefix `hop-dong/`, `hien-truong/`, `bien-ban/`, `xuat/`. | `P1` (Tải lên, gắn đa hồ sơ, quyền)<br>`P2` (Job đối soát SHA-256 + Object Storage) |
| **5.3 Dashboard Lãnh đạo & Phê duyệt** | `D3.5` | • Tổng quan tài sản (đất, công trình, thiết bị)<br>• Tình hình hợp đồng sắp hết hạn & quá hạn; tình hình thu tiền NSNN<br>• Tình hình bảo trì sắp đến hạn/trễ hạn & chi phí<br>• Tiến độ & sai lệch đợt rà soát định kỳ<br>• Hàng đợi Phê duyệt Workflow một nơi cho Lãnh đạo | Workspace + Number Card + Dashboard Chart + Script Reports. | `P1` |
| **5.4 Quản trị, Phân quyền, Legal Policy & Audit** | `D3.6`, `DOC.md 4.1` | • Đăng nhập/đăng xuất, quản lý tài khoản, gán vai trò & địa bàn (`Location` cây Xã → Thôn/Tổ)<br>• Cấu hình tham số vận hành (`PAAMS Settings`)<br>• **Quản trị chính sách pháp lý động (`PAAMS Legal Policy`)**: cấu hình các ngưỡng pháp lý theo `effective_from` / `effective_to` (sẵn sàng mốc `01/03/2027` & `01/07/2027`)<br>• Nhật ký kiểm toán bất biến: ai làm gì, lúc nào, không thể sửa/xóa | Trigger PostgreSQL chặn `UPDATE`/`DELETE` trên bảng nhật ký + chuỗi băm kiểm chứng. | `P1` (User, Role, User Permission, Settings, Audit cơ bản)<br>`P2` (`PAAMS Legal Policy`, Trigger DB bất biến) |

---

## 3. Ma trận Truy vết: Đề tài (`D1–D3`) & Pháp lý (`QT1–QT7`) → 5 Module

| Yêu cầu nguồn | Module đảm nhiệm | Nhóm chức năng |
|---|---|---|
| Lập hồ sơ & theo dõi hiện trạng quỹ đất 5% (`D1.1, D1.2, QT1`) | **M1** | 1.1 |
| Đấu giá cho thuê, quản lý HĐ ≤ 10 năm, chu kỳ CPI 5 năm (`D1.3, QT2, QT3, QT4`) | **M1** | 1.2, 1.3 |
| Chuyển đất 5% sang công trình công cộng (`QT5`) | **M1 + M2** | 1.1 → 2.1 |
| Thu hồi & Bồi thường chi phí đầu tư, Xử phạt Xã vs Phường ×2 (`QT6, QT7`) | **M1** | 1.4, 1.5 |
| Quản lý hạ tầng công cộng & thiết bị dụng cụ + QR (`D2.1, D2.2`) | **M2** | 2.1, 2.2 |
| Kế hoạch & theo dõi lịch bảo trì hạ tầng (`D2.3, D2.4 ★`) | **M2 + M3** | 2.3, 3.2 |
| AI Agent tự động rà soát hạn HĐ thuê đất (`D1.4 ★, D3.2`) | **M3 + M4** | 3.1, 4.1 |
| Nhắc rà soát tài sản định kỳ cho cán bộ địa chính (`D3.1 ★, D3.2, D3.3`) | **M3 + M4 + M5** | 3.3, 4.1, 5.1 |
| Tiền kiểm 6 chốt chặn pháp lý & RAG hỏi đáp (`DOC.md 4.3, D3.7`) | **M4** | 4.2, 4.3 |
| Tài liệu số hóa, Lãnh đạo phê duyệt, Phân quyền, Legal Policy & Audit (`D3.4–D3.6, 4.1`) | **M5** | 5.2, 5.3, 5.4 |
