# Thẻ 04 – DocType và kiến trúc hướng metadata

> Quy ước nhãn: `[DOC]` tài liệu chính thức; `[HÌNH]` đọc từ [docs/architect/DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png); `[SL]` suy luận; `[CẦN KIỂM]` phải kiểm lại. Phiên bản mặc định: version-15.

## 1. Tổng quan chủ đề

Mục tiêu: hiểu "**Define once, generate everywhere**": một `doctype.json` sinh ra bảng, form, API, và gắn controller. Biết thiết kế DocType cho một bài toán và tùy biến DocType có sẵn đúng cách.

```mermaid
flowchart LR
    R(("DocType"))
    R --> A["Authoring: DocType Builder,<br/>Custom Field"]
    R --> J["doctype.json: 6 nhóm metadata"]
    R --> M["bench migrate: 4 bước"]
    R --> O["4 đầu ra"]
    O --> O1["Database: tabDocType"]
    O --> O2["Desk UI: form, list"]
    O --> O3["REST API"]
    O --> O4["Controller Python"]
    R --> L["Vòng đời document, docstatus"]
    R --> K["Loại DocType: Single, Child,<br/>Submittable, Tree, Virtual"]
```
*Hình T04.1. Sơ đồ tư duy DocType.*
*Nguồn: Tổng hợp từ sơ đồ [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png) [HÌNH].*

![Sơ đồ DocType](../../docs/architect/DocType.png)

*Sơ đồ gốc: [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png).*

---

## 2. Các thẻ khái niệm

### 2.1. DocType và kiến trúc hướng metadata (metadata-driven)

- **Định nghĩa:** DocType là bản mô tả một loại dữ liệu (như một "class" kiêm "bảng"): tên, field, quyền, cách đặt tên. Mỗi bản ghi của DocType gọi là **Document**. `[DOC]`
- **Vì sao tồn tại:** cấu trúc mô tả bằng dữ liệu nên framework sinh tự động mọi tầng, các tầng luôn khớp nhau. Đổi một field, bảng, form, API đổi theo. `[SL]`
- **Hình phải vẽ lại:** [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png): Authoring → doctype.json → bench migrate (4 bước) → Database, Desk UI, REST API, Controller. `[HÌNH]`
- **Liên hệ HTTT:** metadata (dữ liệu về dữ liệu), từ điển dữ liệu (data dictionary), sinh mã từ mô hình (model-driven).
- **Bẫy hay gặp:** nghĩ DocType chỉ là bảng. DocType còn chứa quyền, giao diện, quy tắc đặt tên, hành vi submit.

### 2.2. Sáu nhóm metadata trong `doctype.json` `[HÌNH]`

| Nhóm | Thuộc tính chính | Ý nghĩa |
|---|---|---|
| 1. Identity & state | `name`, `module`, `is_submittable`, `istable`, `track_changes` | Tên, module chứa, có submit không, là bảng con không, có lưu lịch sử sửa không |
| 2. Naming rule | `autoname`, `naming_series` | Cách sinh khóa `name` |
| 3. Fields[] | `fieldname`, `fieldtype`, `options`, `reqd`, layout | Danh sách field |
| 4. Permissions[] | `role`, `read`, `write`, `create`, `submit`, `permlevel` | Quyền theo vai trò ([thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the/05-phan-quyen.md)) |
| 5. Display & search | `title_field`, `search_fields`, `sort_field`, `in_list_view` | Hiển thị, tìm kiếm |
| 6. Links & actions | `links[]`, `actions[]` | Liên kết chứng từ liên quan, nút hành động |

- **`doctype.json` là nguồn sự thật duy nhất** (single source of truth), lưu trong app và quản lý bằng Git. `[HÌNH]`
- **Bẫy:** DocType tạo trong Desk khi **không** bật Developer Mode, hoặc đánh dấu `custom`, chỉ lưu trong database, **không** có file JSON trong app → không theo Git. `[DOC]`

### 2.3. Đặt tên (naming) – khóa chính `name`

- **Định nghĩa:** mỗi document có khóa chính `name` (chuỗi). `autoname` quyết định cách sinh. `[DOC]`
- **Các cách:**

| `autoname` | Ví dụ kết quả | Khi dùng |
|---|---|---|
| `field:ma_sv` | `SV001` | Có mã tự nhiên duy nhất |
| `naming_series:` | `SINV-2026-00001` | Chứng từ đánh số theo series |
| `format:SACH-{YYYY}-{#####}` | `SACH-2026-00012` | Mẫu cố định |
| `hash` | `a1b2c3d4e5` | Không cần ý nghĩa |
| `autoincrement` | `1`, `2`, `3` | Số nguyên tăng (cột `name` kiểu int) |
| `Prompt` | Người dùng tự nhập | Danh mục nhỏ |

- **Áp dụng:** DocType "Sinh Vien" dùng `field:ma_sv` để `name` chính là mã sinh viên; Link từ DocType khác trỏ thẳng tới mã này.
- **Bẫy hay gặp:** `name` khó đổi về sau (phải dùng Rename, cập nhật mọi Link). Chọn cách đặt tên ngay từ đầu.

### 2.4. Field và field type

- **Nhóm field type thường dùng:** `[DOC]`
  - Dữ liệu: `Data`, `Int`, `Float`, `Currency`, `Check`, `Date`, `Datetime`, `Select`, `Text Editor`, `Attach`.
  - Quan hệ: `Link` (khóa ngoại tới DocType khác), `Dynamic Link` (DocType đích nằm trong field khác), `Table` (bảng con), `Table MultiSelect`.
  - Bố cục (không tạo cột DB): `Section Break`, `Column Break`, `Tab Break`.
- **Thuộc tính field hay dùng:** `reqd`, `unique`, `default`, `read_only`, `hidden`, `in_list_view`, `fetch_from` (lấy giá trị từ document được Link), `depends_on` (ẩn hiện theo điều kiện), `permlevel`.
- **Áp dụng:** DocType "Muon Sach" có `sinh_vien` (Link → Sinh Vien), `ten_sv` (`fetch_from: sinh_vien.ho_ten`), bảng con `chi_tiet` (Table → Muon Sach Item).

```mermaid
erDiagram
    SINH_VIEN ||--o{ MUON_SACH : "Link sinh_vien"
    MUON_SACH ||--|{ MUON_SACH_ITEM : "Table chi_tiet"
    SACH ||--o{ MUON_SACH_ITEM : "Link sach"
    SINH_VIEN {
        string name PK "= ma_sv"
        string ho_ten
    }
    MUON_SACH {
        string name PK "MS-2026-00001"
        string sinh_vien FK
        int docstatus
    }
    MUON_SACH_ITEM {
        string name PK
        string parent FK
        string parentfield
        string parenttype
        string sach FK
    }
    SACH {
        string name PK
        string tieu_de
    }
```
*Hình T04.2. Ví dụ thiết kế DocType quản lý mượn sách.*
*Nguồn: [SL], ví dụ minh họa.*

- **Liên hệ HTTT:** mô hình thực thể – quan hệ; Link là khóa ngoại 1–n; Table là quan hệ cha–con (thực thể yếu).
- **Bẫy hay gặp:** MariaDB **không** tạo ràng buộc FOREIGN KEY thật cho Link. Frappe kiểm Link ở tầng ứng dụng (khi lưu, khi xóa). `[DOC]`

### 2.5. Bảng trong database

- **Tên bảng:** `tab` + tên DocType, ví dụ `tabSales Invoice` (có khoảng trắng). `[HÌNH]`
- **Cột chuẩn mọi bảng:** `name`, `creation`, `modified`, `modified_by`, `owner`, `docstatus`, `idx`. `[DOC]`
- **Cột thêm của bảng con:** `parent`, `parentfield`, `parenttype`.
- **Cột field:** mỗi field dữ liệu một cột, tên cột = `fieldname`. Field bố cục và `Table` không tạo cột.
- **Single DocType** (`issingle`): không có bảng riêng; giá trị lưu dạng khóa–giá trị trong `tabSingles`. Dùng cho trang cấu hình (ví dụ System Settings).
- **Áp dụng:**
  ```sql
  -- bench --site site1.local mariadb
  DESCRIBE `tabToDo`;
  ```

### 2.6. Desk UI và REST API sinh tự động

- **Desk UI:** `[HÌNH]`
  - Form view: tab, section, column theo field bố cục.
  - List view: cột từ `in_list_view`, bộ lọc chuẩn.
  - Link: ô tự gợi ý; Table: lưới bảng con.
- **REST API:** `[DOC]`

| Phương thức | Đường dẫn | Việc |
|---|---|---|
| `GET` | `/api/resource/<DocType>?filters=...&fields=...` | Danh sách |
| `GET` | `/api/resource/<DocType>/<name>` | Một document |
| `POST` | `/api/resource/<DocType>` | Tạo mới |
| `PUT` | `/api/resource/<DocType>/<name>` | Sửa |
| `DELETE` | `/api/resource/<DocType>/<name>` | Xóa |
| `POST/GET` | `/api/method/<dotted.path>` | Gọi hàm `@frappe.whitelist()` |

- **API tôn trọng phân quyền** của user gọi ([thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the/05-phan-quyen.md)).
- **Áp dụng:**
  ```bash
  curl -X POST "http://site1.local:8000/api/resource/ToDo" \
       -H "Authorization: token <key>:<secret>" \
       -H "Content-Type: application/json" \
       -d '{"description": "On thi HTTT"}'
  ```

### 2.7. Controller và vòng đời document

- **Định nghĩa:** file `<doctype>.py` chứa class kế thừa `Document`. Frappe gọi các hàm hook theo từng sự kiện. `[DOC]`
- **Thứ tự hook khi tạo mới (`doc.insert()`):** `[DOC]` `[CẦN KIỂM]` một số hook phụ
  1. `before_insert`
  2. `before_naming` → đặt `name` (`autoname`)
  3. `before_validate` → `validate` → `before_save`
  4. Ghi vào database
  5. `after_insert` → `on_update` → `on_change`
- **Khi lưu document đã có (`doc.save()`):** `before_validate` → `validate` → `before_save` → ghi DB → `on_update` → `on_change`.
- **Submit:** `validate` → `before_submit` → ghi DB (docstatus=1) → `on_submit`.
- **Cancel:** `before_cancel` → ghi DB (docstatus=2) → `on_cancel`.
- **Xóa:** `on_trash` → xóa → `after_delete`.
- **Áp dụng:**
  ```python
  # thu_vien/thu_vien/doctype/muon_sach/muon_sach.py
  import frappe
  from frappe.model.document import Document

  class MuonSach(Document):
      def validate(self):
          if len(self.chi_tiet) > 5:
              frappe.throw("Mỗi lần mượn tối đa 5 cuốn")

      def on_submit(self):
          for d in self.chi_tiet:
              frappe.db.set_value("Sach", d.sach, "trang_thai", "Dang muon")
  ```
- **Quy tắc đặt logic:** kiểm tra dữ liệu ở `validate` (chạy cả khi insert và save). Tác động sang document khác ở `on_submit`/`on_update`.
- **Liên hệ HTTT:** quy tắc nghiệp vụ (business rule), ràng buộc toàn vẹn ở tầng ứng dụng.
- **Bẫy hay gặp:** `frappe.throw` trong `validate` làm **rollback** cả transaction; không có gì được ghi.

### 2.8. docstatus và DocType submittable

```mermaid
stateDiagram-v2
    [*] --> Draft: insert (docstatus=0)
    Draft --> Draft: save
    Draft --> Submitted: submit (docstatus=1)
    Submitted --> Cancelled: cancel (docstatus=2)
    Cancelled --> Draft: amend tạo bản mới name-1
    Draft --> [*]: delete
    Cancelled --> [*]: delete
```
*Hình T04.3. Vòng đời document submittable.*
*Nguồn: [DOC].*

- **Ý nghĩa:** 0 = Draft (sửa tự do), 1 = Submitted (khóa, đã có hiệu lực), 2 = Cancelled (hủy, giữ lại làm vết). `[HÌNH]`
- **Field cho phép sửa sau submit:** đánh dấu `allow_on_submit`.
- **Áp dụng:** chứng từ kế toán, phiếu kho, phiếu mượn sách nên là submittable.
- **Liên hệ HTTT:** vết kiểm toán, tính bất biến của giao dịch đã ghi sổ.

### 2.9. Các loại DocType đặc biệt

| Loại | Cờ | Đặc điểm | Ví dụ |
|---|---|---|---|
| Thường | – | Một bảng `tab<DocType>` | Customer |
| Single | `issingle` | Một bản ghi duy nhất, lưu ở `tabSingles` | System Settings |
| Child table | `istable` | Chỉ tồn tại trong document cha | Sales Invoice Item |
| Submittable | `is_submittable` | Có docstatus 0/1/2 | Sales Invoice |
| Tree | `is_tree` | Cây phân cấp, cột `lft`, `rgt` (nested set) | Account, Item Group |
| Virtual | `is_virtual` | Không có bảng; dữ liệu lấy từ nguồn ngoài qua controller | Tích hợp API ngoài |

### 2.10. Tùy biến không sửa mã gốc

- **Vấn đề:** sửa trực tiếp DocType chuẩn của ERPNext sẽ bị ghi đè khi `bench update`.
- **Công cụ:** `[DOC]`

| Công cụ | Làm gì | Lưu ở đâu |
|---|---|---|
| Customize Form | Đổi thuộc tính DocType/field qua giao diện | Sinh Property Setter, Custom Field |
| Custom Field | Thêm field vào DocType có sẵn | Bảng `tabCustom Field` |
| Property Setter | Đổi thuộc tính (nhãn, reqd, hidden...) | Bảng `tabProperty Setter` |
| Client Script | JS chạy trên form | Database |
| Server Script | Python giới hạn, chạy theo sự kiện | Database |
| App riêng + `hooks.py` | `doc_events`, `override_doctype_class`, `fixtures` | Mã nguồn, có Git |

- **Khuyến nghị:** dự án thật dùng **app riêng**, và xuất Custom Field / Property Setter bằng `fixtures` để chúng nằm trong Git:
  ```python
  # hooks.py
  fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "Thu Vien"]]}]
  ```
  ```bash
  bench --site site1.local export-fixtures
  ```
- **Bẫy hay gặp:** tùy biến bằng Customize Form trên site dev rồi quên xuất fixtures → site production không có.

---

## 3. Chỗ sơ đồ DocType.png đơn giản hóa

| Sơ đồ vẽ | Thực tế |
|---|---|
| "4. Bind controller" là một bước của `bench migrate` | Controller gắn **lúc chạy** (runtime): Frappe nạp class Python theo tên DocType khi tạo document. Migrate không "gắn" gì |
| "3. Cache metadata in Redis" trong migrate | Migrate **xóa** cache; metadata được nạp vào Redis khi cần đọc lần đầu |
| Desk UI "builds form" từ migrate | Form dựng ở trình duyệt từ metadata gửi về lúc chạy, không sinh file tĩnh |
| DocType Builder "export JSON" | Chỉ xuất ra file khi bật Developer Mode và DocType không phải custom |

*Nguồn: [SL] đối chiếu với [DOC]. `[CẦN KIỂM]` khi bảo vệ, nói "về mặt khái niệm" nếu bám sơ đồ.*

---

## 4. Bài thực hành: app quản lý thư viện

```bash
bench --site site1.local set-config developer_mode 1
bench --site site1.local clear-cache
bench new-app thu_vien
bench --site site1.local install-app thu_vien
```

1. Desk → DocType → New. Module "Thu Vien". Tạo `Sach` (autoname `format:SACH-{#####}`, field `tieu_de`, `tac_gia`, `trang_thai` Select).
2. Tạo `Sinh Vien` (autoname `field:ma_sv`).
3. Tạo child `Muon Sach Item` (`istable`), field `sach` Link → Sach.
4. Tạo `Muon Sach` (`is_submittable`), field `sinh_vien` Link, `ten_sv` fetch_from, `chi_tiet` Table.
5. Mở `apps/thu_vien/thu_vien/thu_vien/doctype/muon_sach/`: thấy `.json`, `.py`, `.js`.
6. Viết `validate` và `on_submit` như mục 2.7. Tạo, submit, cancel, amend một phiếu.
7. `bench --site site1.local mariadb` → `DESCRIBE \`tabMuon Sach Item\`;` để thấy `parent`, `parentfield`, `parenttype`.
8. Gọi `GET /api/resource/Muon Sach` bằng curl.

---

## 5. Câu hỏi tự kiểm tra

1. "Define once, generate everywhere" nghĩa là gì? 4 đầu ra?
   <details><summary>Gợi ý</summary>Một doctype.json sinh bảng tab&lt;DocType&gt;, form/list Desk, REST API, và gắn controller Python.</details>
2. Thứ tự hook khi insert?
   <details><summary>Gợi ý</summary>before_insert → before_naming/autoname → before_validate → validate → before_save → ghi DB → after_insert → on_update → on_change.</details>
3. docstatus 0/1/2? Muốn sửa chứng từ đã submit?
   <details><summary>Gợi ý</summary>Draft/Submitted/Cancelled. Cancel rồi Amend (bản mới name-1).</details>
4. Bảng con lưu thế nào?
   <details><summary>Gợi ý</summary>Bảng tab&lt;Child&gt; riêng, nối cha bằng parent, parentfield, parenttype.</details>
5. Thêm field vào Sales Invoice của ERPNext mà không mất khi update?
   <details><summary>Gợi ý</summary>Custom Field (qua Customize Form), xuất bằng fixtures trong app riêng.</details>
