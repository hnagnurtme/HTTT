# Thẻ 05 – Phân quyền trong Frappe

> Quy ước nhãn: `[DOC]` tài liệu chính thức; `[HÌNH]` đọc từ [docs/architect/DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png); `[SL]` suy luận; `[CẦN KIỂM]` phải kiểm lại. Phiên bản mặc định: version-15.

## 1. Tổng quan chủ đề

Mục tiêu: hiểu Frappe phân quyền theo **nhiều lớp**, mỗi lớp trả lời một câu hỏi khác nhau, và thiết kế được bộ quyền cho một tình huống.

| Lớp | Câu hỏi | Công cụ |
|---|---|---|
| 1. Role permission | User được làm **hành động gì** trên **DocType nào**? | Role, DocPerm, Role Permission Manager |
| 2. Field level (permlevel) | Được xem/sửa **field nào**? | `permlevel` trên field |
| 3. Record level | Được thấy **bản ghi nào**? | User Permission, "Only If Creator", Share |
| 4. Code | Quy tắc đặc thù không cấu hình được | Hook `permission_query_conditions`, `has_permission` |

```mermaid
flowchart LR
    R(("Phân quyền Frappe"))
    R --> U["User, user_type"]
    R --> RO["Role, Role Profile"]
    R --> DP["DocPerm: read, write, create,<br/>delete, submit, cancel, amend..."]
    R --> PL["permlevel 0–9"]
    R --> UP["User Permission"]
    R --> IO["if_owner"]
    R --> SH["Share"]
    R --> CD["Hook code"]
```
*Hình T05.1. Sơ đồ tư duy phân quyền.*
*Nguồn: [DOC].*

---

## 2. Các thẻ khái niệm

### 2.1. User, Role, Role Profile

- **User:** tài khoản. `user_type`:
  - **System User:** được vào Desk (`/app`).
  - **Website User:** chỉ dùng phần website/portal (ví dụ khách hàng xem đơn hàng của mình).
- **Role:** nhóm quyền đặt tên theo vai trò (Sales User, Accounts Manager...). User có nhiều Role. Quyền = **hợp** (union) quyền của mọi Role.
- **Role đặc biệt:** `[DOC]`
  - `Administrator`: user/role toàn quyền.
  - `System Manager`: quản trị hệ thống.
  - `All`: mọi user đăng nhập (System và Website).
  - `Guest`: người chưa đăng nhập.
- **Role Profile:** gói nhiều Role, gán một lần cho nhiều user cùng chức danh.
- **Module Profile:** ẩn module không liên quan khỏi giao diện (không phải cơ chế bảo mật chính).
- **Liên hệ HTTT:** RBAC (Role-Based Access Control); nguyên tắc đặc quyền tối thiểu (least privilege).
- **Bẫy hay gặp:** gán `System Manager` cho mọi người cho nhanh → mất phân quyền.

### 2.2. DocPerm – quyền theo Role trên DocType

- **Định nghĩa:** danh sách `permissions[]` trong `doctype.json`, mỗi dòng: Role + permlevel + các cờ quyền. `[HÌNH]` `[DOC]`
- **Các cờ quyền:**

| Cờ | Cho phép |
|---|---|
| `select` | Chọn trong ô Link, không xem chi tiết |
| `read` | Xem |
| `write` | Sửa |
| `create` | Tạo mới |
| `delete` | Xóa |
| `submit`, `cancel`, `amend` | Chỉ DocType submittable |
| `report`, `export`, `import` | Report builder, xuất, nhập dữ liệu |
| `print`, `email`, `share` | In, gửi email, chia sẻ |
| `if_owner` | "Only If Creator": quyền chỉ áp cho bản ghi user tự tạo |

- **Role Permission Manager:** sửa quyền qua giao diện. Thay đổi lưu thành **Custom DocPerm**; khi đã có Custom DocPerm cho DocType thì nó **thay thế** DocPerm chuẩn của DocType đó. `[DOC]`
- **Áp dụng:** DocType "Muon Sach":

| Role | read | write | create | submit | cancel | delete |
|---|---|---|---|---|---|---|
| Thu Thu (thủ thư) | ✓ | ✓ | ✓ | ✓ | ✓ | |
| Sinh Vien Role | ✓ (if_owner) | | | | | |
| System Manager | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

- **Bẫy hay gặp:** cấp `submit` mà không cấp `write` → user không bấm Submit được vì submit cũng là thao tác ghi. `[CẦN KIỂM]`

### 2.3. permlevel – quyền theo field

- **Định nghĩa:** mỗi field có `permlevel` 0–9 (mặc định 0). DocPerm cấp quyền cho từng (Role, permlevel). Field có permlevel N chỉ xem/sửa được bởi Role có quyền ở level N. `[DOC]`
- **Quy tắc:** quyền ở level 0 là điều kiện tiên quyết. Không đọc được level 0 thì không mở được document, nên quyền level cao hơn vô nghĩa.
- **permlevel nhóm field, không gắn với field cụ thể:** mọi field cùng level dùng chung quyền.
- **Áp dụng:** trong "Sales Order", field `discount_percentage` đặt permlevel 1. Sales User: level 0 read/write, level 1 chỉ read. Sales Manager: level 1 write. → Nhân viên thấy chiết khấu nhưng không sửa được.
- **Liên hệ HTTT:** phân quyền mức cột (column-level security).
- **Bẫy hay gặp:** permlevel chỉ áp ở **read/write**. Không có create/submit theo level.

### 2.4. User Permission – giới hạn theo bản ghi

- **Định nghĩa:** giới hạn user chỉ thấy các document có field Link trỏ tới **giá trị được phép**. `[DOC]`
- **Cách hoạt động:** tạo User Permission: User = `an@x.com`, Allow = `Company`, For Value = `Chi nhanh Da Nang`. Khi đó:
  - An chỉ thấy Company "Chi nhanh Da Nang".
  - Mọi DocType có field Link → Company (Sales Invoice, Stock Entry...) chỉ hiện bản ghi có company = "Chi nhanh Da Nang".
- **Tùy chọn:** `apply_to_all_doctypes` hoặc chỉ một DocType (`applicable_for`); `is_default` (tự điền giá trị); `hide_descendants` (với DocType dạng cây).
- **Ngoại lệ:** field có cờ `ignore_user_permissions` thì không lọc theo field đó.
- **Phân biệt với Role permission:**
  - Role permission: "được **làm gì** với Sales Invoice?" (đọc, sửa...).
  - User Permission: "được làm với **Sales Invoice nào**?" (của chi nhánh nào).
  - Cần **cả hai**: Role cho phép đọc Sales Invoice; User Permission giới hạn chỉ chi nhánh Đà Nẵng.
- **Liên hệ HTTT:** phân quyền mức dòng (row-level security), ABAC đơn giản.
- **Bẫy hay gặp:** tạo User Permission cho một Link mà document có **nhiều** field Link cùng DocType → kiểm tra áp lên mọi field đó. Kết quả có thể chặt hơn dự kiến. `[CẦN KIỂM]`

### 2.5. if_owner và Share

- **if_owner ("Only If Creator"):** quyền của dòng DocPerm chỉ áp cho document có `owner` = user hiện tại. Dùng cho "nhân viên chỉ xem đơn nghỉ phép của mình".
- **Share (DocShare):** chia sẻ **một** document cụ thể cho **một** user với quyền read/write/submit/share, kể cả khi Role không cho. Dùng cho ngoại lệ đơn lẻ. `[DOC]`
- **Bẫy hay gặp:** dùng Share thay cho thiết kế Role. Share không mở rộng được cho hàng nghìn bản ghi.

### 2.6. Thứ tự kiểm tra quyền

```mermaid
flowchart TD
    A["Request: user U muốn làm hành động H<br/>trên document D thuộc DocType T"] --> B{"U là Administrator?"}
    B -->|"Có"| OK["Cho phép"]
    B -->|"Không"| C{"Role của U có quyền H<br/>trên T ở permlevel 0?"}
    C -->|"Không"| S{"D được Share cho U<br/>với quyền H?"}
    S -->|"Có"| OK
    S -->|"Không"| NO["Từ chối"]
    C -->|"Có"| D1{"Quyền chỉ có if_owner<br/>và D.owner khác U?"}
    D1 -->|"Có"| S
    D1 -->|"Không"| E{"D thỏa User Permission của U?"}
    E -->|"Không"| S
    E -->|"Có"| F{"Hook has_permission<br/>trả về False?"}
    F -->|"Có"| NO
    F -->|"Không"| OK
```
*Hình T05.2. Thứ tự kiểm tra quyền trên một document (rút gọn).*
*Nguồn: [SL] tổng hợp từ [DOC] và `frappe/permissions.py`. `[CẦN KIỂM]` thứ tự chi tiết theo mã nguồn version-15.*

- Sau khi được mở document, **permlevel** quyết định field nào hiện, field nào sửa được.
- Với **danh sách** (list view, `get_list`, `/api/resource`), Frappe không kiểm từng dòng mà ghép điều kiện vào câu SQL `WHERE` (User Permission, if_owner, `permission_query_conditions`).

### 2.7. Phân quyền bằng code

- **Hook trong `hooks.py`:** `[DOC]`
  ```python
  permission_query_conditions = {
      "Muon Sach": "thu_vien.permissions.muon_sach_query",
  }
  has_permission = {
      "Muon Sach": "thu_vien.permissions.muon_sach_has_permission",
  }
  ```
  ```python
  # thu_vien/permissions.py
  import frappe

  def muon_sach_query(user):
      # điều kiện SQL ghép vào list view
      if "Thu Thu" in frappe.get_roles(user):
          return ""
      return f"`tabMuon Sach`.owner = {frappe.db.escape(user)}"

  def muon_sach_has_permission(doc, ptype, user):
      # kiểm từng document; trả False để chặn
      if ptype == "write" and doc.docstatus == 1:
          return False
      return True
  ```
- **API trong code:**

| Hàm | Kiểm quyền? |
|---|---|
| `frappe.get_list(...)` | Có, theo user hiện tại |
| `frappe.get_all(...)` | **Không** (bỏ qua quyền) |
| `frappe.get_doc(...)` | Không tự kiểm khi đọc trong code server; dùng `doc.check_permission("read")` |
| `frappe.has_permission(doctype, ptype, doc)` | Kiểm và trả True/False |
| `doc.insert(ignore_permissions=True)` | Bỏ qua kiểm quyền khi ghi |
| `@frappe.whitelist()` | Cho phép gọi qua `/api/method`; `allow_guest=True` cho phép khách |

- **Bẫy bảo mật hay gặp:** viết hàm `@frappe.whitelist()` dùng `frappe.get_all` hoặc `ignore_permissions=True` để trả dữ liệu → **bất kỳ user đăng nhập nào** gọi được và lấy dữ liệu vượt quyền. Trong hàm whitelisted, dùng `frappe.get_list` hoặc kiểm `frappe.has_permission` trước.
- **Liên hệ HTTT:** kiểm soát truy cập ở tầng ứng dụng; nguyên tắc "không tin client".

---

## 3. Tình huống thiết kế mẫu

**Đề:** công ty 2 chi nhánh (Đà Nẵng, Huế) dùng ERPNext. Nhân viên bán hàng chỉ thấy đơn của chi nhánh mình; không được sửa chiết khấu; trưởng chi nhánh duyệt (submit) đơn.

| Yêu cầu | Cơ chế |
|---|---|
| Nhân viên tạo, sửa Sales Order | Role "Sales User": read, write, create ở level 0 |
| Chỉ thấy đơn chi nhánh mình | User Permission: Company (hoặc Branch) = chi nhánh của user |
| Không sửa chiết khấu | Field chiết khấu permlevel 1; Sales User chỉ read level 1 |
| Trưởng chi nhánh submit | Role "Sales Manager": submit, cancel, write level 1; cũng có User Permission theo chi nhánh |
| Kế toán xem mọi chi nhánh | Role "Accounts User" read; không tạo User Permission giới hạn |

*Nguồn: [SL], tình huống minh họa.*

---

## 4. Bài thực hành

1. Tạo Role "Thu Thu" và "Doc Gia". Tạo 2 user, mỗi user một Role.
2. Role Permission Manager → DocType "Muon Sach": cấu hình như bảng mục 2.2 (Doc Gia: read + if_owner).
3. Đặt field `ghi_chu_noi_bo` permlevel 1. Chỉ Thu Thu có read/write level 1.
4. Đăng nhập lần lượt hai user (cửa sổ ẩn danh), quan sát list view và form.
5. Tạo User Permission cho Doc Gia: Allow "Sinh Vien" = mã của chính họ. Kiểm tra list "Muon Sach".
6. Trong `bench --site site1.local console`:
   ```python
   frappe.set_user("docgia@x.com")
   frappe.get_list("Muon Sach")   # bị lọc
   frappe.get_all("Muon Sach")    # không lọc
   frappe.has_permission("Muon Sach", "write")
   ```

---

## 5. Câu hỏi tự kiểm tra

1. Role permission khác User Permission thế nào? Ví dụ cần cả hai?
   <details><summary>Gợi ý</summary>Role: làm gì trên DocType. User Permission: được thấy bản ghi nào (theo giá trị Link). Ví dụ: đọc Sales Invoice nhưng chỉ chi nhánh Đà Nẵng.</details>
2. permlevel dùng làm gì? Vì sao cần level 0 trước?
   <details><summary>Gợi ý</summary>Phân quyền theo nhóm field. Không đọc được level 0 thì không mở được document.</details>
3. `get_list` và `get_all` khác nhau?
   <details><summary>Gợi ý</summary>get_list áp quyền user hiện tại; get_all bỏ qua quyền.</details>
4. Vì sao hàm whitelisted dùng `get_all` là lỗ hổng?
   <details><summary>Gợi ý</summary>Mọi user đăng nhập gọi được /api/method và nhận dữ liệu vượt quyền.</details>
5. Một nhân viên cần xem đúng một hóa đơn không thuộc chi nhánh mình. Dùng gì?
   <details><summary>Gợi ý</summary>Share document đó cho user, không sửa Role hay User Permission.</details>
6. Gắn với lý thuyết HTTT: Frappe hiện thực RBAC ở mức nào?
   <details><summary>Gợi ý</summary>Mức DocType (role), mức cột (permlevel), mức dòng (User Permission, if_owner, query conditions).</details>
