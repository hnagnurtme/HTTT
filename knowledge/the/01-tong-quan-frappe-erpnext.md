# Thẻ 01 – Tổng quan Frappe Framework và ERPNext

> Quy ước nhãn: `[DOC]` tài liệu chính thức; `[HÌNH]` đọc từ [docs/architect/](file:///Users/anhnon/DUT/HTTT/docs/architect/) ([Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png), [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png), [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png)); `[SL]` suy luận; `[CẦN KIỂM]` phải kiểm lại. Phiên bản mặc định: version-15.

## 1. Tổng quan chủ đề

Mục tiêu: phân biệt rõ **Frappe** (framework) và **ERPNext** (ứng dụng), và đặt cả hai vào khung lý thuyết HTTT.

```mermaid
flowchart LR
    R(("Frappe và ERPNext"))
    R --> F["Frappe Framework"]
    F --> F1["Full-stack, Python + JS"]
    F --> F2["Metadata-driven: DocType"]
    F --> F3["Multi-tenant: nhiều site"]
    F --> F4["Bench CLI quản lý"]
    R --> E["ERPNext"]
    E --> E1["Một Frappe app"]
    E --> E2["Module: Accounts, Stock,<br/>Selling, Buying, Manufacturing..."]
    E --> E3["Luồng chứng từ nghiệp vụ"]
    R --> H["Góc nhìn HTTT"]
    H --> H1["5 thành phần HTTT"]
    H --> H2["Kiến trúc nhiều tầng"]
    H --> H3["ERP tích hợp dữ liệu"]
```
*Hình T01.1. Sơ đồ tư duy chủ đề tổng quan.*
*Nguồn: Tổng hợp [DOC], [SL].*

Liên hệ các thẻ khác: kiến trúc chi tiết ở [thẻ 02](file:///Users/anhnon/DUT/HTTT/knowledge/the/02-kien-truc-frappe.md); công cụ quản lý ở [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the/03-bench-cli.md); DocType ở [thẻ 04](file:///Users/anhnon/DUT/HTTT/knowledge/the/04-doctype.md); phân quyền ở [thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the/05-phan-quyen.md).

Sơ đồ kiến trúc gốc: [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) · [BenchCLI.png](file:///Users/anhnon/DUT/HTTT/docs/architect/BenchCLI.png) · [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png).

---

## 2. Các thẻ khái niệm

### 2.1. Frappe Framework

- **Định nghĩa:** framework web full-stack, mã nguồn mở (giấy phép MIT), backend Python, frontend JavaScript, cơ sở dữ liệu MariaDB (hoặc PostgreSQL), cache và hàng đợi Redis. `[DOC]`
- **Vì sao tồn tại:** ứng dụng doanh nghiệp có rất nhiều "form + bảng + quyền + báo cáo". Viết tay từng cái tốn công và dễ lệch nhau. Frappe sinh tự động phần lặp lại từ metadata. `[SL]`
- **Thành phần chính:**
  - Python (Werkzeug WSGI, Gunicorn ở production) xử lý request.
  - MariaDB lưu dữ liệu, mỗi site một database.
  - Redis: cache và hàng đợi job.
  - Node.js: Socket.IO cho realtime, và công cụ build asset JS/CSS.
  - Desk: giao diện quản trị dựng tự động từ DocType.
- **Áp dụng:** muốn làm một hệ thống quản lý (thư viện, sinh viên, kho), tạo app Frappe và định nghĩa DocType. Không cần tự viết CRUD.
- **Liên hệ HTTT:** framework là thành phần **phần mềm**; MariaDB là **DBMS** quản lý thành phần **dữ liệu**.
- **Bẫy hay gặp:** nói "Frappe là ERP". Sai. Frappe là framework; ERPNext mới là ERP.

### 2.2. ERPNext

- **Định nghĩa:** hệ thống ERP mã nguồn mở (giấy phép GPLv3), xây dưới dạng **một Frappe app**. `[DOC]`
- **Vì sao quan trọng:** là ví dụ thật cho thấy kiến trúc Frappe đủ sức chạy một hệ thống lớn: hàng trăm DocType, kế toán kép, tồn kho.
- **Module chính:** Accounts, Stock, Selling, Buying, Manufacturing, Projects, Assets, CRM, Support, Quality. Từ version-14, HR và Payroll tách ra app riêng **HRMS**. `[DOC]`
- **Áp dụng:** cài ERPNext lên một site:
  ```bash
  bench get-app erpnext --branch version-15
  bench --site site1.local install-app erpnext
  ```
- **Liên hệ HTTT:** ERP là hệ thống thông tin tích hợp: các phòng ban dùng chung một cơ sở dữ liệu, tránh nhập liệu nhiều lần.
- **Bẫy hay gặp:** nghĩ ERPNext sửa được tùy ý bằng cách sửa code gốc. Sửa code gốc sẽ mất khi `bench update`. Phải tùy biến bằng Custom Field, Property Setter, hoặc app riêng ([thẻ 04](file:///Users/anhnon/DUT/HTTT/knowledge/the/04-doctype.md)).

### 2.3. Quan hệ Framework – App – Site

- **Định nghĩa:**
  - **App:** gói mã nguồn (Python package) chứa DocType, logic, giao diện. Ví dụ `frappe`, `erpnext`, `hrms`, app tự viết.
  - **Site:** một "khách thuê" (tenant), có database riêng, cấu hình riêng, file riêng. Các app được **cài lên** site.
  - **Bench:** thư mục chứa các app và các site, cùng môi trường Python, Node.
- **Vì sao tồn tại:** tách **mã** (app, dùng chung) khỏi **dữ liệu** (site, tách riêng). Nhờ vậy một máy phục vụ nhiều khách hàng. `[SL]`
- **Hình phải vẽ lại:** khối Multi-Tenant Layer trong sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png): mỗi bench-instance có app F, E, A, cài lên site 1–6. `[HÌNH]`
- **Áp dụng:** cùng một bench, site A cài `frappe + erpnext`, site B chỉ cài `frappe + app_thu_vien`.
- **Bẫy hay gặp:** `bench get-app` chỉ tải app vào bench, chưa cài lên site nào. Phải `install-app` cho từng site.

```mermaid
flowchart TB
    subgraph Bench["frappe-bench"]
        subgraph Apps["apps/ (mã, dùng chung)"]
            A1["frappe"]
            A2["erpnext"]
            A3["app_thu_vien"]
        end
        subgraph Sites["sites/ (dữ liệu, tách riêng)"]
            S1["site1.local<br/>DB riêng"]
            S2["site2.local<br/>DB riêng"]
        end
    end
    A1 -->|"install-app"| S1
    A2 -->|"install-app"| S1
    A1 -->|"install-app"| S2
    A3 -->|"install-app"| S2
```
*Hình T01.2. App dùng chung mã, site tách riêng dữ liệu.*
*Nguồn: Tổng hợp từ sơ đồ [Frappe.png](file:///Users/anhnon/DUT/HTTT/docs/architect/Frappe.png) [HÌNH] và [DOC].*

### 2.4. Luồng chứng từ ERPNext (document flow)

- **Định nghĩa:** nghiệp vụ ERPNext đi qua chuỗi chứng từ, chứng từ sau tạo từ chứng từ trước ("Create →").
- **Hai luồng phải thuộc:** `[DOC]`
  - Bán hàng (order to cash): Quotation → Sales Order → Delivery Note → Sales Invoice → Payment Entry.
  - Mua hàng (procure to pay): Material Request → Purchase Order → Purchase Receipt → Purchase Invoice → Payment Entry.
- **Cơ chế phía sau:** khi **submit** chứng từ, controller ghi sổ:
  - Delivery Note, Purchase Receipt ghi **Stock Ledger Entry** (sổ kho).
  - Sales Invoice, Purchase Invoice, Payment Entry ghi **GL Entry** (sổ cái kế toán).
- **Áp dụng:** giải thích vì sao Sales Invoice đã submit không sửa được: nó đã sinh GL Entry. Muốn sửa phải Cancel (sinh bút toán đảo) rồi Amend.
- **Liên hệ HTTT:** hệ thống xử lý giao dịch (TPS); tính toàn vẹn và vết kiểm toán (audit trail).
- **Bẫy hay gặp:** nghĩ số tồn kho lưu ở một ô trong Item. Thực tế tồn kho tính từ Stock Ledger Entry (và bảng tổng hợp Bin).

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
*Hình T01.3. Luồng bán hàng và sổ được ghi khi submit.*
*Nguồn: Tổng hợp [DOC].*

### 2.5. Frappe trong khung 5 thành phần HTTT

| Thành phần HTTT | Trong hệ Frappe/ERPNext |
|---|---|
| Phần cứng | Máy chủ Linux/macOS, mạng, thiết bị người dùng |
| Phần mềm | Frappe, ERPNext, MariaDB, Redis, Nginx, Supervisor, Node.js |
| Dữ liệu | Database mỗi site: bảng `tab<DocType>`, sổ GL, sổ kho; file đính kèm |
| Con người | User, Role (Accounts User, Stock Manager, System Manager...) |
| Quy trình | Luồng chứng từ, Workflow, quy tắc submit/cancel, quy trình phân quyền |

*Nguồn: [SL] áp khung 5 thành phần vào Frappe.*

---

## 3. Bài thực hành

1. Cài bench và tạo site (chi tiết [thẻ 03](file:///Users/anhnon/DUT/HTTT/knowledge/the/03-bench-cli.md)).
2. `bench get-app erpnext --branch version-15`, cài lên site.
3. Đăng nhập Desk, chạy Setup Wizard (tạo Company, Fiscal Year, Chart of Accounts).
4. Tạo Item, Customer. Đi hết luồng Sales Order → Delivery Note → Sales Invoice.
5. Mở Sales Invoice đã submit, bấm "View → Accounting Ledger" để xem GL Entry sinh ra.

---

## 4. Câu hỏi tự kiểm tra

1. Frappe và ERPNext khác nhau thế nào? Giấy phép mỗi bên?
   <details><summary>Gợi ý</summary>Frappe là framework (MIT). ERPNext là app ERP chạy trên Frappe (GPLv3).</details>
2. `bench get-app erpnext` xong, site đã dùng được ERPNext chưa?
   <details><summary>Gợi ý</summary>Chưa. Lệnh chỉ clone mã vào apps/. Cần `bench --site <site> install-app erpnext`.</details>
3. Vì sao Sales Invoice đã submit không cho sửa?
   <details><summary>Gợi ý</summary>Đã ghi GL Entry. Sửa trực tiếp phá vết kiểm toán. Cách đúng: Cancel (bút toán đảo) rồi Amend.</details>
4. HR của ERPNext version-15 nằm ở đâu?
   <details><summary>Gợi ý</summary>App riêng HRMS, tách từ version-14.</details>
