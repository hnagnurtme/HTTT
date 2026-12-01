# Thẻ 01 – Tổng quan: vì sao ERP, vì sao Frappe/ERPNext

> Quy ước nhãn: `[DOC]` tài liệu chính thức hoặc mã nguồn; `[TECH]` tài liệu công nghệ khác; `[HÌNH]` đọc từ sơ đồ; `[SL]` suy luận về lý do thiết kế; `[NG]` nguồn ngoài; `[CẦN KIỂM]` chưa xác minh. Phiên bản mặc định: Frappe/ERPNext version-15.
>
> Sơ đồ gốc: [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png)
>
> Liên quan: [02 Kiến trúc](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/02-kien-truc-frappe.md) · [03 Bench CLI](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/03-bench-cli.md) · [04 DocType](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/04-doctype.md) · [05 Phân quyền](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/05-phan-quyen.md) · [06 AI, vector, RAG](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md)

## 1. Bài toán hệ thống

Một doanh nghiệp vừa và nhỏ (SME) có bán hàng, kho, mua hàng, kế toán, nhân sự. Mỗi phòng ban cần dữ liệu của phòng ban khác: kế toán cần số liệu giao hàng để xuất hóa đơn, kho cần đơn mua để nhận hàng, giám đốc cần một con số doanh thu duy nhất.

Người thiết kế HTTT phải trả lời năm câu hỏi, trước khi nói đến bất kỳ phần mềm nào:

1. Dữ liệu dùng chung nằm ở đâu để không lệch giữa các phòng ban?
2. Phần mềm lấy từ đâu: tự viết, mua, hay dựng trên một nền tảng?
3. Giấy phép nào cho phép tùy biến mà vẫn giữ được quyền kinh doanh của doanh nghiệp?
4. Làm sao bảo đảm số liệu kế toán, kho không bị sửa lén, kiểm toán truy vết được?
5. Có đủ người, ngân sách, và tuân thủ pháp lý Việt Nam (kế toán, hóa đơn điện tử, dữ liệu cá nhân) không?

```mermaid
flowchart LR
    subgraph Silo["Phần mềm rời"]
        B1["Bán hàng"] --> X1["Excel / nhập lại"]
        K1["Kho"] --> X1
        T1["Kế toán"] --> X1
    end
    subgraph ERP["ERP tích hợp"]
        DB[("CSDL dùng chung")]
        B2["Bán hàng"] --> DB
        K2["Kho"] --> DB
        T2["Kế toán"] --> DB
    end
```
*Hình T01.1. Phần mềm rời cần nhập lại và đối soát thủ công; ERP ghi một lần vào CSDL dùng chung.*
*Nguồn: [SL] minh họa khái niệm tích hợp dữ liệu.*

---

## 2. Các thẻ quyết định

### QĐ-01.1. Vì sao doanh nghiệp cần ERP tích hợp thay vì nhiều phần mềm rời?

| Mục | Nội dung |
|---|---|
| Vấn đề | Dữ liệu bị chia thành các "đảo" (silo). Cùng một đơn hàng nhập ở bán hàng, kho, kế toán. Số liệu lệch, đối soát cuối tháng tốn công, không có một nguồn sự thật duy nhất (single source of truth). |
| Frappe/ERPNext chọn | Một ứng dụng ERP, nhiều module (Selling, Buying, Stock, Accounts, Manufacturing...) dùng chung CSDL của một site; chứng từ sau tạo từ chứng từ trước. [DOC] |
| Phương án thay thế | (a) Phần mềm rời từng phòng ban + tích hợp qua API/ETL. (b) Best-of-breed: mỗi mảng một phần mềm tốt nhất, nối bằng middleware. (c) Excel/Google Sheets. |
| Tiêu chí so sánh | Nhất quán dữ liệu, chi phí tích hợp, độ linh hoạt từng mảng, chi phí vận hành, rủi ro phụ thuộc nhà cung cấp. |
| Vì sao chọn | SME ít người, ít chuyên gia tích hợp. Một CSDL dùng chung loại bỏ cả một lớp lỗi (đồng bộ, trùng mã, lệch số). [SL] |
| Đánh đổi | Được: nhất quán, một nơi báo cáo. Mất: từng module có thể kém hơn phần mềm chuyên dụng; khó thay một module mà không đụng module khác (coupling cao). |
| Bối cảnh 2026 | Dữ liệu tập trung là điều kiện cho AI: copilot và RAG trả lời trên một nguồn thống nhất thay vì gom từ nhiều hệ. Chi tiết ở [thẻ 06](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md). |
| Khi nào nên đổi | Doanh nghiệp lớn, quy trình rất đặc thù ở một mảng (WMS, TMS lớn): chuyển sang ERP lõi + hệ chuyên dụng nối qua API. |

- Liên hệ lý thuyết HTTT: ERP là HTTT tích hợp xuyên chức năng; khác TPS (xử lý giao dịch từng mảng) và MIS/DSS (báo cáo, hỗ trợ quyết định) ở chỗ nó gộp cả ba trên cùng một CSDL.
- Bẫy lập luận: "ERP chỉ để quản lý kế toán". Sai: giá trị chính là chia sẻ dữ liệu giữa các chức năng.

### QĐ-01.2. Build vs buy vs low-code platform: tự viết, mua, hay dựng trên Frappe?

| Tiêu chí | Tự viết (Django/Spring) | Mua gói (SAP, Odoo Enterprise, Dynamics) | Nền tảng low-code (Frappe + ERPNext) |
|---|---|---|---|
| Thời gian ra sản phẩm | Dài: tự viết CRUD, quyền, báo cáo, kế toán | Ngắn nếu đúng chuẩn gói | Ngắn: CRUD, quyền, báo cáo sinh từ metadata [DOC] |
| Mức tùy biến | Tối đa | Hạn chế theo gói/đối tác | Cao: Custom Field, Server Script, app riêng [DOC] |
| Rủi ro | Bug kế toán, kho; thiếu chuyên gia nghiệp vụ | Phụ thuộc nhà cung cấp, phí bản quyền | Phụ thuộc cộng đồng, chất lượng đối tác triển khai |
| Chi phí lâu dài | Nhân sự phát triển và bảo trì cao | Phí người dùng/năm | Không có phí bản quyền cho bản tự host; trả phí hosting hoặc dịch vụ [DOC] |
| Kỹ năng đội | Dev giỏi + chuyên gia kế toán | Tư vấn viên gói | Python/JS + hiểu DocType |

- Frappe chọn: cung cấp framework và một ERP hoàn chỉnh dựng trên đó, để doanh nghiệp "mua" phần chuẩn và "build" phần đặc thù. [DOC]
- Vì sao hợp lý: nghiệp vụ ERP có phần chuẩn (sổ cái, tồn kho) và phần riêng (quy trình, biểu mẫu). Tự viết lại phần chuẩn là lãng phí; gói đóng thì khó chạm phần riêng. [SL]
- Đánh đổi: low-code tăng tốc nhưng ràng buộc vào mô hình của nền tảng (DocType, vòng đời Frappe); nâng cấp phiên bản chính có thể làm hỏng tùy biến.
- Bối cảnh 2026: LLM sinh code làm giảm chi phí "build", nhưng không giảm chi phí kiểm thử nghiệp vụ kế toán và kiểm toán. Phần chuẩn đã được kiểm chứng vẫn nên "buy". [SL]
- Khuyến nghị: SME có 1–2 dev: nền tảng low-code (ERPNext/Odoo). Quy trình quá đặc thù và có đội mạnh: tự xây trên framework nhưng vẫn mượn lõi kế toán. Ngân sách lớn, cần chứng nhận toàn cầu: SAP/Dynamics. Điều kiện đổi: khi chi phí duy trì tùy biến vượt phí bản quyền của gói.
- Liên hệ lý thuyết HTTT: quyết định build vs buy trong vòng đời phát triển HTTT (SDLC).
- Bẫy lập luận: "Open source nên rẻ". Chi phí chuyển sang triển khai, đào tạo, bảo trì, không biến mất.

### QĐ-01.3. Vì sao tách framework (MIT) và ERPNext (GPLv3)? Hệ quả khi doanh nghiệp tùy biến?

| Mục | Nội dung |
|---|---|
| Vấn đề | Cần một nền tảng ai cũng dùng được để xây app, đồng thời giữ ERP ở giấy phép copyleft. Doanh nghiệp tùy biến cần biết có phải công khai mã không. |
| Frappe chọn | Frappe Framework: MIT. [DOC] github.com/frappe/frappe. ERPNext: GPL-3.0. [DOC] github.com/frappe/erpnext (đọc từ trang repo, file `license.txt`). |
| Phương án thay thế | Odoo: Community LGPLv3, Enterprise giấy phép độc quyền (open-core) [DOC] odoo.com/licenses. Mã đóng hoàn toàn (SAP, Dynamics). AGPL cho cả hệ. |
| Tiêu chí so sánh | Quyền tùy biến, nghĩa vụ công khai mã, mô hình kinh doanh của nhà phát triển, rủi ro khóa nhà cung cấp. |
| Vì sao chọn | Lý do kinh doanh của nhóm Frappe không có tài liệu. Một cách hiểu hợp lý: MIT giúp framework phổ biến, GPLv3 buộc cải tiến của ERP quay lại cộng đồng. [SL] |
| Đánh đổi | Được: tự do dùng, không phí bản quyền. Mất: nghĩa vụ GPL khi phân phối bản sửa ERPNext; không có "bản Enterprise" với hỗ trợ chính hãng kèm trong gói. |
| Bối cảnh 2026 | Tích hợp LLM/agent thành app riêng gọi API: ranh giới "phân phối" trở nên quan trọng khi bán SaaS có nhúng ERPNext đã sửa. [CẦN KIỂM, hỏi luật sư] |
| Khi nào nên đổi | Muốn bán sản phẩm đóng dựa trên ERPNext: cần tư vấn pháp lý hoặc thỏa thuận giấy phép khác. |

- Hệ quả thực tế (cần xác minh pháp lý trước khi áp dụng): GPLv3 kích hoạt nghĩa vụ chủ yếu khi **phân phối** bản sao hoặc bản sửa cho bên thứ ba; tự dùng nội bộ thì thường không buộc công khai. Cách tùy biến nào "tạo tác phẩm phái sinh" (app riêng import mã ERPNext) là vùng cần tư vấn. [NG, CẦN KIỂM]
- Bẫy lập luận: "MIT và GPL nên app của tôi muốn giấy phép gì cũng được". App riêng chỉ phụ thuộc framework (MIT) thì tự do hơn; app sửa hoặc liên kết sâu với ERPNext thì chịu GPLv3.

### QĐ-01.4. Vì sao kiến trúc app – site – bench (tách mã khỏi dữ liệu)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Một máy chủ phục vụ nhiều doanh nghiệp (hoặc nhiều môi trường dev/test/prod) mà dữ liệu không lẫn, nâng cấp mã được một lần. |
| Frappe chọn | **App** là gói mã Python dùng chung. **Site** là một khách thuê (tenant) với CSDL, cấu hình, file riêng. **Bench** là thư mục chứa các app và site, kèm môi trường Python/Node, do bench CLI quản lý. [DOC] [HÌNH] khối Multi-Tenant Layer. |
| Phương án thay thế | (a) Một CSDL chung, cột `tenant_id`. (b) Mỗi khách một container/VM riêng. (c) Schema riêng trong một CSDL (PostgreSQL schema-per-tenant). |
| Tiêu chí so sánh | Cô lập dữ liệu, chi phí tài nguyên, công sức nâng cấp, sao lưu theo khách, rủi ro rò rỉ chéo. |
| Vì sao chọn | Một CSDL mỗi site cho cô lập mạnh và sao lưu/khôi phục từng khách đơn giản; mã dùng chung giúp nâng cấp tập trung. [SL] |
| Đánh đổi | Được: cô lập, backup theo site. Mất: số lượng CSDL tăng theo số khách; nâng cấp phải migrate từng site; tài nguyên không chia sẻ tối ưu như `tenant_id`. |
| Bối cảnh 2026 | Cloud-native ưa container bất biến, mỗi tenant thường là một deployment/namespace. Hình dạng bench-site vẫn hợp, nhưng cần đóng gói bench vào image (xem [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/03-bench-cli.md)). Dữ liệu cá nhân (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP): cô lập theo site hỗ trợ xóa/xuất dữ liệu theo khách. [SL] |
| Khi nào nên đổi | Hàng nghìn tenant nhỏ: chi phí mỗi site quá cao, cân nhắc mô hình dùng chung hơn. [SL] |

```mermaid
flowchart TB
    subgraph Bench["frappe-bench"]
        subgraph Apps["apps: mã dùng chung"]
            A1["frappe"]
            A2["erpnext"]
            A3["app_rieng"]
        end
        subgraph Sites["sites: dữ liệu tách riêng"]
            S1["site1<br/>DB riêng"]
            S2["site2<br/>DB riêng"]
        end
    end
    A1 -->|"install-app"| S1
    A2 -->|"install-app"| S1
    A1 -->|"install-app"| S2
    A3 -->|"install-app"| S2
```
*Hình T01.2. App dùng chung mã; site tách riêng dữ liệu.*
*Nguồn: Tổng hợp từ Frappe.png [HÌNH] và [DOC].*

- Bẫy: `bench get-app` chỉ tải mã vào bench; phải `install-app` cho từng site. Chi tiết [thẻ 02](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/02-kien-truc-frappe.md).

### QĐ-01.5. Vì sao luồng chứng từ, submit bất biến, và tồn kho tính từ sổ?

| Mục | Nội dung |
|---|---|
| Vấn đề | Kế toán và kiểm toán đòi hỏi: không sửa lén số đã ghi, truy được ai làm gì khi nào, số tồn kho giải thích được từng đơn vị. |
| Frappe/ERPNext chọn | Chứng từ có `docstatus`: 0 Draft, 1 Submitted, 2 Cancelled. Chứng từ đã submit hoặc cancel không sửa được, trừ field bật "Allow on Submit". Muốn đổi: Cancel rồi Amend (có liên kết `Amended From`). [DOC] frappeframework.com/docs/user/en/basics/doctypes/docstatus, docs.frappe.io/framework/doctypes/allow-on-submit. Khi submit, controller ghi **Stock Ledger Entry** (sổ kho) và **GL Entry** (sổ cái); Delivery Note, Purchase Receipt, Stock Entry, Stock Reconciliation tạo bút toán kho; hóa đơn tạo kho nếu bật "Update Stock". [DOC] docs.frappe.io/erpnext (trang Stock Ledger). |
| Phương án thay thế | (a) Lưu một cột `so_luong_ton` và cập nhật trực tiếp. (b) Cho sửa chứng từ, ghi log thay đổi. (c) Event sourcing thuần: chỉ lưu sự kiện, mọi trạng thái là phép chiếu (projection). |
| Tiêu chí so sánh | Truy vết kiểm toán, tính đúng khi sửa, hiệu năng đọc, độ phức tạp, khả năng tái dựng. |
| Vì sao chọn | Sổ ghi thêm (append-only) giống sổ kế toán giấy: sai thì ghi bút toán đảo, không tẩy xóa. Số tồn có thể kiểm lại từ sổ; con số lưu riêng dễ lệch sau lỗi hoặc đồng thời. [SL] |
| Đánh đổi | Được: audit trail, tái dựng được, phát hiện lệch. Mất: truy vấn tồn kho phải tổng hợp hoặc cần bảng cache; Cancel/Amend phiền hơn "sửa trực tiếp"; sửa ngược sổ tốn công tính lại giá trị. |
| Bối cảnh 2026 | Sổ bất biến chính là dữ liệu sạch cho phân tích và AI (phát hiện bất thường, dự báo tồn). Agent ghi vào ERP vẫn phải đi qua submit, không tạo đường tắt sửa sổ. [SL] |
| Khi nào nên đổi | Hệ thống không có yêu cầu kiểm toán/giá vốn (kho nhỏ, không kế toán): một cột số lượng có thể đủ. |

- "Event-sourcing-like": Stock Ledger Entry và GL Entry giống chuỗi sự kiện; nhưng ERPNext **không** là event sourcing thuần, vì chứng từ và bảng `tab<DocType>` vẫn là trạng thái chính, và có bảng tổng hợp **Bin** giữ số tồn hiện tại để đọc nhanh. [SL; mức chi tiết của Bin: CẦN KIỂM]
- Trang Stock Ledger của tài liệu nêu rõ nguồn sinh bút toán nhưng không nói thẳng công thức tính số dư; phần "tồn tính từ sổ" ở đây là suy luận từ thiết kế sổ. [DOC + SL]

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Submitted: "Submit, ghi sổ"
    Submitted --> Cancelled: "Cancel, bút toán đảo"
    Cancelled --> Draft: "Amend, tạo bản mới"
    Draft --> [*]: "Xóa được"
```
*Hình T01.3. Vòng đời chứng từ theo docstatus 0, 1, 2.*
*Nguồn: [DOC] frappeframework.com docstatus; nhánh "Amend" tạo bản mới liên kết `Amended From` [DOC].*

```mermaid
flowchart LR
    Q["Quotation"] --> SO["Sales Order"]
    SO --> DN["Delivery Note"]
    DN --> SI["Sales Invoice"]
    SI --> PE["Payment Entry"]
    DN -.->|"submit"| SLE[("Stock Ledger Entry")]
    SI -.->|"submit"| GL[("GL Entry")]
    PE -.->|"submit"| GL
```
*Hình T01.4. Luồng bán hàng và các sổ ghi khi submit.*
*Nguồn: Tổng hợp [DOC]; ghi GL từ Delivery Note xảy ra khi bật Perpetual Inventory [CẦN KIỂM chi tiết version-15].*

- Liên hệ lý thuyết HTTT: tính toàn vẹn dữ liệu, ACID (một chứng từ ghi nhiều sổ trong một giao dịch), vết kiểm toán (audit trail), TPS.
- Bẫy lập luận: "Submit chỉ là nút khóa". Sai: submit là thời điểm ghi sổ, là ranh giới giữa nháp và sự thật kế toán.

### QĐ-01.6. ERPNext, Odoo, SAP Business One hay Dynamics cho SME Việt Nam?

| Tiêu chí | ERPNext | Odoo | SAP Business One | Microsoft Dynamics 365 Business Central |
|---|---|---|---|---|
| Giấy phép | GPLv3, không phí bản quyền [DOC] | Community LGPLv3; Enterprise độc quyền [DOC] | Độc quyền [NG] | Độc quyền [NG] |
| Chi phí | Hosting/triển khai; không phí user bản tự host | Community thấp; Enterprise phí theo user | Phí bản quyền và triển khai cao hơn [CẦN KIỂM giá] | Phí theo user/tháng [CẦN KIỂM giá] |
| Tùy biến | Cao: DocType, Custom Field, app riêng | Cao: module Python | Qua SDK/đối tác | Extension (AL), đối tác |
| Hệ sinh thái VN | Nhỏ [SL] | Lớn hơn: nhiều đối tác triển khai [CẦN KIỂM số liệu] | Có đối tác lớn trong nước [CẦN KIỂM] | Có đối tác, ít hơn Odoo/SAP ở SME [CẦN KIỂM] |
| Kế toán VN (TT 200/133, nay TT 99) | Chưa thấy bộ hệ thống tài khoản VN chính thức; thường tự cấu hình [CẦN KIỂM] | Có module `l10n_vn` Community; Odoo công bố hướng dẫn Việt Nam [DOC] odoo.com/documentation | Qua đối tác/add-on [CẦN KIỂM] | Qua app đối tác trên AppSource [CẦN KIỂM] |
| Hóa đơn điện tử VN | Không thấy app chính thức; có app thương mại bên thứ ba [CẦN KIỂM] | Có tích hợp SInvoice (Viettel) và module bên thứ ba cho MISA, VNPT [DOC/NG] | Qua đối tác [CẦN KIỂM] | App bên thứ ba trên AppSource [NG] |
| Kỹ năng nhân sự | Python, JS, MariaDB | Python, PostgreSQL | ABAP/SDK, tư vấn SAP | AL/.NET, hệ Microsoft |

- Bối cảnh pháp lý: Thông tư 99/2025/TT-BTC thay Thông tư 200/2014, hiệu lực 01/01/2026 [NG: KPMG Việt Nam, tổng hợp từ nhiều nguồn; chưa đối chiếu văn bản gốc]. Hóa đơn điện tử theo Nghị định 123/2020/NĐ-CP và Thông tư 78/2021/TT-BTC [NG, CẦN KIỂM]. Mọi hệ nước ngoài đều phải bản địa hóa hai thứ này; đây là điểm khác biệt chính cho SME Việt Nam, không phải số tính năng.
- Khuyến nghị: nếu ưu tiên tuân thủ nhanh và có sẵn đối tác Việt Nam: Odoo hoặc gói có đối tác bản địa. Nếu có dev nội bộ, cần tùy biến sâu và không muốn phí bản quyền: ERPNext, chấp nhận tự đầu tư bản địa hóa. SAP/Dynamics khi tập đoàn mẹ hoặc chuỗi cung ứng quốc tế yêu cầu. Điều kiện: kiểm thử với kế toán trưởng trên dữ liệu thật trước khi chọn.
- Bẫy lập luận: so sánh theo "tính năng" mà bỏ qua bản địa hóa và nhân lực; hoặc khẳng định giá mà không có báo giá.

### QĐ-01.7. Bối cảnh 2026: ERP + AI (nêu ngắn)

| Mục | Nội dung |
|---|---|
| Vấn đề | Người dùng muốn hỏi ERP bằng ngôn ngữ tự nhiên ("doanh thu quý trước theo khách hàng?") và tự động hóa nhập chứng từ. |
| Hướng thiết kế | (a) Copilot gọi API/Report có sẵn (text-to-API). (b) RAG: tìm trên dữ liệu ERP đã embedding, đưa ngữ cảnh cho LLM. (c) Text-to-SQL trực tiếp trên CSDL. |
| Điều kiện sống còn | Quyền: LLM chỉ thấy dữ liệu user được xem ([thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/05-phan-quyen.md)). Dữ liệu cá nhân gửi ra LLM ngoài chịu Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP. Ghi vào ERP phải qua submit. |
| Chi tiết | PostgreSQL + pgvector, MariaDB Vector, mô hình tích hợp: xem [thẻ 06](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md). Tính năng AI chính thức của Frappe/ERPNext: [CẦN KIỂM]. |

---

## 3. Khung 5 thành phần HTTT áp vào Frappe/ERPNext

| Thành phần | Trong hệ Frappe/ERPNext | Câu hỏi thiết kế |
|---|---|---|
| Phần cứng | Máy chủ Linux, mạng, thiết bị người dùng | Một máy hay nhiều; tự host hay cloud? |
| Phần mềm | Frappe, ERPNext, MariaDB, Redis, Nginx, Node.js [HÌNH] | Phiên bản nào, ai nâng cấp? |
| Dữ liệu | CSDL mỗi site, bảng `tab<DocType>`, sổ GL, sổ kho, file đính kèm | Ai là chủ dữ liệu, sao lưu thế nào? |
| Con người | User, Role (Accounts User, Stock Manager, System Manager) | Ai được ghi sổ, ai được hủy? |
| Quy trình | Luồng chứng từ, Workflow, submit/cancel, phân quyền | Quy trình thực tế có khớp luồng chuẩn không? |

*Nguồn: [SL] áp khung 5 thành phần vào Frappe.*

**Phân loại HTTT:** ERPNext là ERP, gom: TPS (ghi chứng từ, giao dịch), MIS (báo cáo định kỳ: Report, Dashboard), một phần DSS (phân tích, dự báo qua báo cáo tùy chỉnh). [SL] Frappe framework thì không thuộc loại nào: nó là nền tảng để xây bất kỳ loại nào.

---

## 4. Phân tích sơ đồ gốc: Frappe.png

Sơ đồ "Frappe Bench Architecture" vẽ nhiều tầng trên một lớp hệ điều hành (`*nix OS Layer`). [HÌNH]

**Vẽ đúng:**
- Multi-Tenant Layer: mỗi `bench-instance` có app (frappe, erpnext, frappe app) cài lên các site 1–6. Đúng với tách mã khỏi dữ liệu ở QĐ-01.4. [HÌNH] [DOC]
- bench CLI là control plane quản lý cấu hình, app, site, scheduler (đường nét đứt "manages"). [HÌNH]
- Tầng Configuration: `common_site_config.json`, `site_config.json`, `Procfile`, `nginx.conf`. [HÌNH]
- Prerequisites: mariadb, nodejs, nginx, wkhtmltopdf, fail2ban. Dependencies: Git, Python, PIP. [HÌNH]

**Đơn giản hóa hoặc thiếu:**
- Không vẽ Redis, dù Request Queue, Jobs queue, cache dựa vào Redis; sơ đồ đặt hàng đợi như thành phần độc lập. [HÌNH] [DOC: Redis dùng cho cache và hàng đợi, xem thẻ 02]
- Không vẽ Gunicorn (WSGI) và Socket.IO (realtime) giữa Nginx và ứng dụng. [HÌNH] [DOC]
- Hai `bench-instance` trong cùng một khung có site cùng tên 1–6: chỉ để minh họa, thực tế mỗi site có tên miền duy nhất trong một bench. [SL, CẦN KIỂM]
- Chú thích số 6 "queue hands background jobs to the scheduler" đảo vai: scheduler đưa job vào hàng đợi, worker lấy ra chạy. [HÌNH] [DOC, CẦN KIỂM xác nhận trên thẻ 02]
- Sơ đồ không có luồng nghiệp vụ (chứng từ, sổ cái), tức không cho thấy ERPNext làm gì, chỉ cho thấy nền tảng chạy ra sao.

**Vì sao cần biết:** sơ đồ đúng để nhớ cấu trúc, nhưng lập luận thiết kế (cô lập, tin cậy, bất đồng bộ) phải dựa trên cơ chế thực. Dùng sơ đồ làm khung, kiểm lại bằng tài liệu.

---

## 5. Phân tích lỗi (failure analysis)

| Nếu thành phần... | Hậu quả | Phát hiện bằng | Khắc phục |
|---|---|---|---|
| Không có ERP tích hợp (phần mềm rời) | Số liệu lệch giữa kho và kế toán | Đối soát cuối kỳ không khớp | Tích hợp hoặc chuyển ERP, một CSDL |
| Cho sửa chứng từ đã ghi sổ | Mất vết kiểm toán, GL và kho lệch | So Stock Ledger với tồn thực tế, so GL với chứng từ | Giữ submit bất biến; dùng Cancel + Amend |
| Chỉ lưu một số tồn, không có sổ | Không giải thích được chênh lệch | Kiểm kê khác số hệ thống, không truy ra | Có sổ kho; tính hoặc đối chiếu tồn từ sổ |
| Sửa trực tiếp mã ERPNext | Mất khi nâng cấp; xung đột GPL khi phân phối | `bench update` ghi đè | Tùy biến bằng app riêng, Custom Field |
| Site dùng chung CSDL không cô lập | Rò rỉ dữ liệu giữa khách | Test truy vấn chéo | Mỗi site một CSDL (QĐ-01.4) |
| Chọn ERP không hỗ trợ hóa đơn điện tử/kế toán VN | Phải tự làm, rủi ro tuân thủ | Kế toán trưởng không đóng sổ được | Đánh giá bản địa hóa trước khi chọn |
| Gửi dữ liệu ERP sang LLM ngoài không kiểm soát | Lộ dữ liệu cá nhân, vi phạm Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP | Audit log, DPIA | Ẩn danh, mô hình nội bộ, lọc theo quyền |

---

## 6. Tình huống thiết kế

### Tình huống A. Công ty thương mại 40 người ở Đà Nẵng

**Đề bài:** bán sỉ, một kho, ba kế toán, một dev. Đang dùng Excel + phần mềm kế toán rời. Ngân sách hạn chế. Cần xuất hóa đơn điện tử, tồn kho theo lô, và muốn thử hỏi đáp bằng AI trên số liệu bán hàng.

**Lời giải:**
- Quyết định: ERPNext (hoặc Odoo) tự host trên một VM, một site production + một site thử nghiệm. Kế toán theo TT 99/2025 cấu hình trên bộ tài khoản riêng.
- Lý do: một CSDL xóa đối soát Excel (QĐ-01.1); nền tảng low-code hợp 1 dev (QĐ-01.2); site thử nghiệm tách dữ liệu (QĐ-01.4).
- Hóa đơn điện tử: tích hợp nhà cung cấp qua app riêng của công ty; không sửa lõi. Ước lượng công sức: [CẦN KIỂM].
- AI: giai đoạn 1 chỉ báo cáo và copilot gọi Report có sẵn, với tài khoản có quyền hạn chế; RAG để giai đoạn sau (thẻ 06).
- Đánh đổi: tự chịu bản địa hóa và nâng cấp. Giảm rủi ro bằng hợp đồng với một đối tác triển khai.
- Điều kiện đổi: nếu sau 6 tháng chi phí tùy biến cao hơn gói thương mại, đánh giá lại Odoo Enterprise hoặc SAP B1.

### Tình huống B. Sai lệch tồn kho

**Đề bài:** kiểm kê thấy tồn thực 90, hệ thống 100. Quản lý đề nghị "sửa số trong Item cho khớp".

**Lời giải:**
- Từ chối sửa trực tiếp: số tồn là hệ quả của sổ (QĐ-01.5). Sửa con số phá giải thích được.
- Dùng chứng từ **Stock Reconciliation** để ghi chênh lệch -10 vào Stock Ledger, có người duyệt và lý do. [DOC: Stock Reconciliation tạo bút toán kho]
- Truy nguyên nhân: xem Stock Ledger theo Item để tìm chứng từ sai (xuất thiếu, nhập sai).
- Đánh đổi: chậm hơn sửa tay, nhưng giữ audit trail và giá vốn đúng.

---

## 7. Minh chứng thực hành

Một bảng lệnh ngắn để kiểm chứng lập luận (chi tiết [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/03-bench-cli.md)).

| Muốn kiểm | Cách làm |
|---|---|
| Tách app và site | `bench get-app erpnext --branch version-15`, rồi `bench --site <site> install-app erpnext`; kiểm `bench --site <site> list-apps` |
| Submit sinh sổ | Submit một Sales Invoice, mở "View → Accounting Ledger" |
| Sổ kho | Submit Delivery Note, xem Stock Ledger Report |
| Cấu trúc bảng | `bench --site <site> mariadb`, rồi ``DESCRIBE `tabGL Entry`;`` |

---

## 8. Câu hỏi phản biện

1. Vì sao nói "Frappe là framework, ERPNext là ứng dụng"? Hệ quả giấy phép?
   <details><summary>Gợi ý</summary>Frappe MIT, ERPNext GPLv3. App riêng chỉ phụ thuộc framework tự do hơn; sửa hoặc phân phối bản sửa ERPNext chịu nghĩa vụ GPL. Cần tư vấn pháp lý cho ca biên. [DOC] [CẦN KIỂM pháp lý]</details>
2. Phần mềm rời nối bằng API có gì sai so với ERP? Khi nào best-of-breed tốt hơn?
   <details><summary>Gợi ý</summary>Chi phí tích hợp, độ trễ đồng bộ, lệch dữ liệu. Best-of-breed hợp khi một mảng rất đặc thù và có đội tích hợp mạnh.</details>
3. Tự viết bằng Django có thể tốt hơn Frappe không? Ở điều kiện nào?
   <details><summary>Gợi ý</summary>Khi nghiệp vụ không phải ERP chuẩn và có đội mạnh. Nhưng phải tự gánh kế toán, kho, quyền: phần đã kiểm chứng của ERPNext.</details>
4. Vì sao mỗi site một CSDL thay vì cột `tenant_id`? Khi nào cách sau hợp hơn?
   <details><summary>Gợi ý</summary>Cô lập và backup theo khách, nhưng nhiều CSDL tốn tài nguyên. Hàng nghìn tenant nhỏ thì `tenant_id` hoặc schema chung rẻ hơn. [SL]</details>
5. Vì sao chứng từ đã submit không sửa? Ai vẫn phải sửa được và bằng cách nào?
   <details><summary>Gợi ý</summary>Đã ghi GL/Stock Ledger. Sửa bằng Cancel (đảo) + Amend, hoặc field "Allow on Submit" cho trường không ảnh hưởng sổ. [DOC]</details>
6. Tồn kho tính từ sổ thay vì lưu một con số: lợi và hại?
   <details><summary>Gợi ý</summary>Lợi: truy vết, tái dựng. Hại: tốn tính toán, cần bảng cache (Bin) và phải giữ nhất quán giữa cache và sổ. [SL]</details>
7. Em là CIO của SME Việt Nam, chọn ERPNext hay Odoo? Dựa trên tiêu chí nào?
   <details><summary>Gợi ý</summary>Bản địa hóa kế toán (TT 99) và hóa đơn điện tử, hệ sinh thái đối tác, kỹ năng nhân sự, tổng chi phí sở hữu. Chốt phương án kèm điều kiện, không chỉ liệt kê.</details>
8. ERPNext có phải event sourcing không?
   <details><summary>Gợi ý</summary>Không thuần. Sổ GL/Stock Ledger giống chuỗi sự kiện, nhưng trạng thái chính vẫn là các bảng chứng từ, và có bảng tổng hợp. "Event-sourcing-like". [SL]</details>
9. Gắn chatbot LLM vào ERPNext: ba rủi ro lớn và cách giảm?
   <details><summary>Gợi ý</summary>Lộ dữ liệu vượt quyền, gửi dữ liệu cá nhân ra ngoài (Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP), LLM ghi sai. Giảm: lọc theo quyền user, ẩn danh hoặc mô hình nội bộ, ghi qua chứng từ nháp chờ duyệt. Xem thẻ 05, 06.</details>
10. Vì sao HR/Payroll ở version-15 là app HRMS riêng chứ không nằm trong ERPNext?
    <details><summary>Gợi ý</summary>Tách app để phát triển và phát hành độc lập, doanh nghiệp không cần HR vẫn không cài. Mốc tách từ version-14: [CẦN KIỂM]. Lý do tách: [SL].</details>

---

## 9. Nguồn đã tham khảo

- [DOC] github.com/frappe/frappe (MIT); github.com/frappe/erpnext (GPL-3.0, đọc từ trang repo).
- [DOC] frappeframework.com/docs/user/en/basics/doctypes/docstatus; docs.frappe.io/framework/doctypes/allow-on-submit; docs.frappe.io/erpnext (Stock Ledger, Edit Submitted Document).
- [DOC] odoo.com/licenses (Community LGPLv3, Enterprise độc quyền); odoo.com/documentation/18.0 (bản địa hóa Việt Nam, SInvoice).
- [NG] KPMG Việt Nam, "Điểm nổi bật trong Thông tư số 99/2025/TT-BTC", 11/2025.
- [HÌNH] docs/architect/Frappe.png.
