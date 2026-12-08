# 01. Business Model & Mô hình Nghiệp vụ Hệ thống PAAMS

> Tài liệu này làm rõ **Business Model** (mô hình giá trị, khách hàng, triển khai, bài toán Trước/Sau) và **Business Domain Model** (mô hình vận hành nghiệp vụ, dòng tiền, thẩm quyền và ranh giới tự động hóa) của hệ thống **PAAMS**.

---

## 1. Business Model (Mô hình Sản phẩm & Giá trị B2G)

### 1.1. Khách hàng mục tiêu & Bối cảnh 2025–2026

- **Khách hàng trực tiếp (B2G — Business to Government):** Ủy ban Nhân dân cấp **Xã / Phường / Đặc khu** theo mô hình chính quyền địa phương **2 cấp (Tỉnh – Xã)** có hiệu lực từ `01/07/2025` (`NQ 203/2025/QH15`, `Luật 72/2025/QH15`).
- **Đơn vị bảo trợ / giám sát cấp trên:** UBND cấp Tỉnh / Sở Nông nghiệp & Môi trường (tiếp nhận hồ sơ vượt trần thẩm quyền xử phạt `> 250 triệu / 500 triệu` và báo cáo thống kê kiểm kê đất đai, tài sản công).
- **Quy mô triển khai thực tế:** Mỗi UBND cấp xã quản lý từ vài chục đến vài trăm thửa đất công ích (quỹ 5%), 3–15 công trình hạ tầng công cộng (nhà văn hóa, trạm y tế, trường mầm non/tiểu học...) và hàng trăm thiết bị, dụng cụ văn phòng.

### 1.2. Nỗi đau hiện tại & Giá trị mang lại (Before vs After ERPNext + AI Agent)

| Khía cạnh | Không có PAAMS (Sổ sách / Excel rời rạc) | Có PAAMS (ERPNext + AI Agent) |
|---|---|---|
| **Hồ sơ quỹ đất 5%** | Mất vết ranh giới, lẫn giữa đất sạch, đất đang thuê, đất lấn chiếm lịch sử trước `01/07/2014` | Tách rõ **Trạng thái pháp lý** và **Hiện trạng thực tế**; mọi biến động có biên bản, lý do và vết kiểm toán không sửa/xóa |
| **Gia hạn & thất thu ngân sách** | Quên hạn hợp đồng dẫn tới thuê quá hạn không đấu giá lại, bỏ trống đất sạch không sinh thu | Quét tự động mốc `90/60/30/quá hạn`, nhắc mốc điều chỉnh đơn giá **CPI tháng thứ 57**, cảnh báo đất `Vacant_Clean > 90 ngày` |
| **Tuân thủ pháp luật 2026** | Dễ sai thẩm quyền, sai khung phạt giữa Xã và Phường (`×2`), trao đất khi chỉ có 1 người đấu giá, hoặc cưỡng chế nhầm đất bất khả kháng | **Rule Engine + AI Compliance Pre-check** chặn sai phạm ngay ở tầng Server trước khi trình Chủ tịch UBND ký |
| **Bảo trì hạ tầng & Thiết bị** | Hỏng mới sửa, không rõ thiết bị nào ở phòng nào/ai giữ, mất lịch bảo trì định kỳ | Quản lý tập trung trên `Asset`, dán **tem QR**, tự sinh đợt bảo trì theo chu kỳ và cảnh báo trước `≤ 15 ngày` |
| **Rà soát định kỳ & Báo cáo** | Cán bộ địa chính tự đi gom danh sách từ nhiều file; lãnh đạo chờ tổng hợp tay | Tự động lập đợt kiểm kê quý/năm gom đủ Đất + Hạ tầng + Thiết bị; AI gom việc, xếp ưu tiên nhắc mỗi sáng |

### 1.3. Mô hình Triển khai & Doanh thu (Deployment & Revenue Model)

- **Kiến trúc triển khai (Single-Tenant-per-Site Isolation):** Dựa trên cơ chế multi-tenant của Frappe (**mỗi Xã/Phường/Đặc khu = 1 Site Frappe + 1 Database riêng**, đặt trong hạ tầng nội địa như Viettel IDC với Load Balancer + WAF + Object Storage). `[DOC][SL]`
  - *Lý do:* Cô lập tuyệt đối dữ liệu giữa các đơn vị hành chính; dễ sao lưu, khôi phục và đáp ứng yêu cầu bảo vệ dữ liệu cá nhân (Luật BVDLCN 2025 / NĐ 356/2025).
- **Mô hình cung cấp (Product Packaging):**
  - **Gói Core (Phase 1 — Quản lý tài sản & Rà soát tự động):** Triển khai cho UBND xã quy mô nhỏ: quản lý đất 5%, công trình, thiết bị QR, bảo trì định kỳ, rà soát tự động và AI nhắc việc.
  - **Gói Pro / Compliance 2026 (Phase 2 — Pháp lý toàn diện):** Bổ sung đầy đủ quy trình Đấu giá (Điều 56), Bảng giá đất + Hệ số K, Điều chỉnh CPI 5 năm, Thu hồi/Bồi thường (`NĐ 88`), Xử phạt VPHC Xã/Phường `×2` (`73/2026/VBHN`), `PAAMS Legal Policy` và RAG tra cứu hồ sơ pháp lý.

---

## 2. Mô hình Nghiệp vụ Lõi (Business Domain Model)

Hệ thống vận hành quanh **2 đối tượng quản lý cốt lõi** (Đất công ích 5% và Tài sản công), kết nối với nhau qua nghiệp vụ **Chuyển đổi mục đích công ích (`Asset Conversion`)** và hội tụ về **1 Trung tâm Rà soát – AI – Điều hành**.

```mermaid
flowchart LR
    subgraph D1["Miền 1: Quỹ đất công ích 5%"]
        Parcel["Thửa đất 5%<br/>(Pháp lý + Hiện trạng)"]
        Verify["Xác minh nguồn gốc<br/>(trước 01/07/2014)"]
        Auction["Đấu giá cho thuê<br/>(≤ 10 năm)"]
        Lease["Hợp đồng & Thu tiền<br/>(Chu kỳ CPI 5 năm)"]
        Recover["Thu hồi & Bồi thường<br/>(≥ 60 ngày)"]
        Violate["Xử phạt VPHC<br/>(Xã vs Phường ×2)"]
    end

    subgraph D2["Miền 2: Tài sản công"]
        Infra["Công trình hạ tầng<br/>(Nhà VH, Trạm YT, Trường)"]
        Equip["Thiết bị, dụng cụ<br/>(Tem QR, Điều chuyển)"]
        Maint["Bảo trì định kỳ<br/>& Sự cố đột xuất"]
    end

    subgraph Core["Miền 3: Rà soát · AI · Điều hành"]
        Review["Bộ máy rà soát<br/>& Kiểm kê định kỳ"]
        AI["AI Agent nhắc việc<br/>& Tiền kiểm pháp lý"]
        Leader["Lãnh đạo phê duyệt<br/>& Dashboard NSNN"]
    end

    Parcel -->|"Chưa rõ nguồn gốc"| Verify
    Parcel -->|"Đất sạch"| Auction --> Lease
    Lease -->|"Vi phạm / Quá hạn không trả"| Violate
    Lease -->|"Nhà nước cần thu hồi"| Recover
    Parcel -->|"QT5: Asset Conversion<br/>(Xây công trình công cộng)"| Infra
    Infra --> Maint
    Equip --> Maint
    Lease --> Review
    Maint --> Review
    Parcel --> Review
    Infra --> Review
    Equip --> Review
    Review --> AI --> Leader
```
*Hình 1.1. Mô hình liên kết nghiệp vụ tổng thể giữa Quỹ đất công ích, Tài sản công và Trung tâm Rà soát – AI.*  
*Nguồn: Tổng hợp từ [require/README.md](../../require/README.md) và [docs/paams/DOC.md](../../docs/paams/DOC.md).*

### 2.1. Dòng ngân sách và tài chính công ích (Non-Accounting Treasury Tracking)

1. **Nguyên tắc không kế toán kép:** Đề bài không kết nối trực tiếp hệ thống Kho bạc Nhà nước và không hạch toán kế toán doanh nghiệp. Do đó PAAMS **không dùng** `Sales Invoice` / `Payment Entry` hay bút toán khấu hao của ERPNext.
2. **Dòng thu từ Quỹ đất 5%:**
   - 100% tiền đặt cọc bị tịch thu (do bỏ cọc) và tiền thuê đất hằng năm (đối trừ tiền đặt cọc năm đầu) nộp vào **Ngân sách cấp xã**.
   - Nghĩa vụ nộp tiền từng kỳ chỉ chuyển trạng thái `Paid` khi gắn **Biên lai / Giấy nộp tiền NSNN** hoặc **Quyết định miễn/giảm hợp pháp** (`rent_exemption_decision_id` do thiên tai, dịch bệnh theo NĐ 103/2024 & NĐ 50/2026).
3. **Dòng chi & công khai:** Nguồn thu từ đất 5% được theo dõi tổng hợp để đối ứng chi cho mục đích công ích (xây dựng, bảo trì hạ tầng công cộng, bồi thường chi phí đầu tư còn lại khi thu hồi đất) và công khai theo Luật Thực hiện dân chủ ở cơ sở `10/2022/QH15`.

### 2.2. Nghiệp vụ cầu nối `Asset Conversion` (QT5 — `BR-L13`)

Khi UBND cấp xã quyết định lấy một thửa đất 5% (đang trống hoặc sau khi thực hiện Quy trình 6 thu hồi) để xây dựng **Công trình công cộng** (Nhà văn hóa, Trạm y tế, Trường học, Chợ, Nghĩa trang...):
- Bên **Module 1 (Quỹ đất)**: Hệ thống tự động chỉnh lý giảm diện tích quỹ đất 5% hoặc chuyển trạng thái pháp lý thửa đất sang `Converted_Public_Facility`.
- Bên **Module 2 (Tài sản công)**: Tự động sinh bản ghi công trình (`Asset`) mới liên kết ngược về thửa đất gốc (`source_land_parcel`), đưa công trình vào danh mục đánh giá xuống cấp, bảo trì định kỳ và kiểm kê tài sản của xã.

---

## 3. Ma trận Tác nhân & Phân quyền theo Mô hình 2 cấp

Trong thực tế cấp xã/phường, "Cán bộ địa chính" và "Cán bộ cơ sở vật chất" là **Vai trò (Role)** — ở xã nhỏ một người có thể kiêm cả hai vai trò; ở phường đô thị lớn có thể tách riêng người phụ trách.

| Tác nhân | Vai trò Frappe (`Role`) | Phạm vi & Trách nhiệm chính | Giới hạn pháp lý |
|---|---|---|---|
| **Cán bộ địa chính** | `PAAMS Land Officer` | Lập/cập nhật hồ sơ thửa đất, xác minh nguồn gốc, lập phương án đấu giá, dự thảo hợp đồng, kiểm tra thực địa/đất lúa, lập biên bản thu hồi/vi phạm, thực hiện kiểm kê định kỳ | Không tự duyệt thanh lý hợp đồng; không duyệt quyết định xử phạt/phương án đấu giá; chỉ thấy dữ liệu thuộc địa bàn (`Location`) được gán |
| **Cán bộ cơ sở vật chất** | `PAAMS Asset Officer` | Tạo hồ sơ công trình & thiết bị, đánh giá mức xuống cấp, sinh/in tem QR, lập phiếu điều chuyển, lập kế hoạch & ghi nhận kết quả bảo trì, tiếp nhận sự cố | Không tự duyệt kế hoạch bảo trì vượt ngưỡng `big_plan_threshold` hoặc thanh lý thiết bị |
| **Chủ tịch / Lãnh đạo UBND cấp xã** | `PAAMS Leader` | Xem Dashboard tổng quan, nhận báo cáo quá hạn/trễ hạn; **phê duyệt** Phương án & KQ đấu giá, ký Hợp đồng thuê đất, duyệt Thanh lý HĐ, duyệt Kế hoạch bảo trì lớn, duyệt Thanh lý thiết bị, ký Quyết định xử phạt VPHC (trong trần 250tr/500tr) | Bị hệ thống khóa nút ban hành QĐ xử phạt nếu vượt trần `250 triệu` (cá nhân) hoặc `500 triệu` (tổ chức) tại Phường/Đặc khu đô thị → phải chuyển cấp tỉnh |
| **Chủ tịch UBND cấp tỉnh** *(ngoài luồng tác nghiệp xã)* | Trạng thái chuyển tiếp (`Escalate`) | Tiếp nhận hồ sơ xử phạt vượt trần thẩm quyền cấp xã/phường (`Escalate_To_Provincial_Chairman`) và xem xét quy chế cho thuê không đấu giá khi ĐG không thành `≥ 2` lần | Quản lý qua trạng thái hồ sơ chuyển cấp và xuất hồ sơ trình ký |
| **Quản trị viên hệ thống** | `PAAMS Admin` | Quản lý tài khoản, gán Role & `Location`, cấu hình tham số vận hành (`PAAMS Settings`) và bảng chính sách pháp lý (`PAAMS Legal Policy`), xem Nhật ký kiểm toán bất biến | Không sửa/xóa được Nhật ký kiểm toán (bị chặn bởi Trigger DB) |
| **Hệ thống (Rule Engine)** | Background Scheduler | Quét hằng ngày hạn hợp đồng, mốc CPI tháng 57, đất trống > 90 ngày, lịch bảo trì, lập đợt kiểm kê định kỳ, kiểm toàn vẹn file SHA-256 | Chỉ tạo `PAAMS Review Task` & thông báo; **tuyệt đối không** tự gia hạn, tự thanh lý hay đổi trạng thái pháp lý chứng từ |
| **AI Agent** | `PAAMS AI` | Gom việc, xếp ưu tiên, soạn tóm tắt nhắc việc (`PAAMS AI Digest`), chạy tiền kiểm pháp lý 6 chốt chặn (`Compliance Pre-check`), tra cứu RAG trích trang | **Chỉ Read hồ sơ & Create Digest**; dữ liệu cá nhân (Họ tên, CCCD, SĐT, Địa chỉ) bắt buộc phải che qua **AI Gateway** trước khi gọi LLM ngoài |

---

## 4. Ranh giới 3 tầng trách nhiệm (Automation Boundary)

Để đảm bảo tính pháp lý chặt chẽ của hành chính công Việt Nam năm 2026 và khả năng vận hành bền bỉ khi AI gặp sự cố:

1. **Tầng 1 — Quy tắc tất định (Deterministic Rule Engine):** Quyết định **CÁI GÌ** cần cảnh báo, **KHI NÀO** cảnh báo, và **CHẶN** sai phạm (ngưỡng 90/60/30 ngày, 15 ngày, tháng thứ 57, `failed_auction_count < 2`, trần phí ĐG 10%, nhân đôi Phường/Đặc khu cho Đ.8/10/13, trần 250tr/500tr, mốc 60 ngày). Nguồn tham số lấy từ `PAAMS Settings` và `PAAMS Legal Policy`.
2. **Tầng 2 — AI Agent (Trợ lý thông minh có fallback):** Quyết định **NHẮC NHƯ THẾ NÀO** (gom việc theo cán bộ, giải thích lý do gấp, gợi ý hành động tiếp theo) và **TIỀN KIỂM** trước khi trình ký. Nếu LLM ngoài lỗi hoặc quá thời gian (`ai_timeout_s`), hệ thống **tự động rơi về `Email Template` cố định** — không bao giờ làm mất thông báo nhắc việc.
3. **Tầng 3 — Con người có thẩm quyền (Human-in-the-loop):** Mọi hành vi làm phát sinh hoặc thay đổi quyền và nghĩa vụ pháp lý (ký hợp đồng, công nhận trúng đấu giá, thanh lý, thu hồi, xử phạt, hủy/dời bảo trì) **bắt buộc do cán bộ/lãnh đạo xác nhận qua Workflow**.
