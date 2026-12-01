# Hình 11. DocType metadata-driven và mô hình dữ liệu PAAMS

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [HÌNH] đọc từ sơ đồ · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.
> Kiến thức nền (không chép lại): [thẻ 04 DocType](../../knowledge/the/04-doctype.md), [thẻ 05 Phân quyền](../../knowledge/the/05-phan-quyen.md), [thẻ vì sao 04](../../knowledge/the-vi-sao/04-doctype.md). Tên DocType và field theo `_dac-ta-chung.md` và tài liệu 04, 05, 06, 08.

![DocType Metadata-Driven Architecture](../architect/DocType.png)

## 1. Ảnh này trả lời câu hỏi gì

Một file `doctype.json` làm được những gì, và bằng cách nào nó sinh ra bảng, form, API, controller. Khi áp vào PAAMS, ảnh cho biết: mỗi DocType mới của app `paams` (Land Parcel, Land Lease, Review Task...) chỉ cần khai báo một lần, rồi nhận đủ bảng, giao diện, API và quyền. Phần còn lại của tài liệu trả lời: khai báo cụ thể gì cho PAAMS và những điểm sơ đồ không nói tới (PostgreSQL, bảng vector).

## 2. Cách đọc ảnh

- Đọc từ trên xuống. Hàng 1: **Authoring** (Desk) xuất JSON sang khối **DocType** (6 nhóm metadata). [HÌNH]
- Mũi tên cam nét đứt `read & sync` đi xuống **bench migrate** (4 bước). Mũi tên đen: dữ liệu và sinh ra. [HÌNH]
- Hàng 3: bốn đầu ra: Database, Desk UI, REST API, Controller. [HÌNH]
- Dải tối cuối: "Define once, generate everywhere". [HÌNH]

## 3. Giải thích từng khối

| Khối | Vai trò | Bỏ đi thì hỏng gì | Nhãn |
|---|---|---|---|
| Authoring: DocType Builder | Thiết kế field bằng giao diện, xuất JSON | Phải tay viết JSON. Không hỏng chức năng, chỉ chậm | [HÌNH] |
| Authoring: Custom Field | Thêm field vào DocType có sẵn mà không sửa JSON gốc | Muốn thêm `serial_no` vào Asset phải sửa mã ERPNext, nâng cấp bị mất | [HÌNH][DOC] |
| `doctype.json` 1. Identity & state | `is_submittable`, `istable`, `track_changes` | Không có khóa nội dung sau duyệt, không có child table, không có lịch sử sửa | [HÌNH] |
| 2. Naming rule | `autoname`, `naming_series` | Khóa `name` không ổn định, khó đọc mã hồ sơ | [HÌNH] |
| 3. Fields[] | `fieldtype`, `options`, `reqd`, layout | Không có cột, không có form | [HÌNH] |
| 4. Permissions[] | Quyền theo Role, `permlevel` | Ai cũng đọc, ghi được hồ sơ đất | [HÌNH] |
| 5. Display & search | `title_field`, `search_fields`, `in_list_view` | List view và ô tìm kiếm nghèo, khó tra cứu | [HÌNH] |
| 6. Links & actions | `links[]`, `actions[]` | Hồ sơ thửa không hiện hợp đồng, biến động liên quan | [HÌNH] |
| bench migrate: Schema diff | So `doctype.json` với bảng hiện có | Không biết đổi gì, phải ALTER tay | [HÌNH] |
| bench migrate: Sync database | Tạo hoặc ALTER bảng, giữ dữ liệu | Đổi field là mất đồng bộ giữa mô hình và DB | [HÌNH] |
| bench migrate: Cache metadata | Giữ metadata trong Redis | Mỗi request đọc lại metadata từ DB, chậm | [HÌNH] |
| bench migrate: Bind controller | Gắn validate, hook nghiệp vụ | Quy tắc "một thửa một hợp đồng hiệu lực" không có chỗ chạy | [HÌNH] |
| Database `tab<DocType>` | Một bảng thật, cột thật, cột chuẩn `name`, `creation`, `owner`, `docstatus` | Mất báo cáo SQL, mất chỉ mục | [HÌNH] |
| Desk UI | Form, list, Link/Table field sinh từ metadata | Phải viết giao diện cho từng DocType | [HÌNH] |
| REST API | `/api/resource/<DocType>` | Ứng dụng mobile quét QR không có đường đọc dữ liệu | [HÌNH] |
| Controller `<doctype>.py` | `validate`, `on_submit`, `docstatus` 0/1/2 | Ràng buộc nghiệp vụ nằm rải rác | [HÌNH] |

## 4. Áp vào PAAMS

### 4.1 Sơ đồ quan hệ DocType

Ký hiệu: Link = trỏ tới một document khác; Table = child table (bảng con, cột `parent`); Dynamic Link = Link mà DocType đích lấy từ field khác trong cùng dòng. Frappe không tạo FOREIGN KEY ở DB, kiểm Link ở tầng ứng dụng [DOC, xem thẻ vì sao 04 QĐ-04.4].

**Sơ đồ A: D1 và tài liệu số hóa.**

```mermaid
erDiagram
    Location ||--o{ LandParcel : "dia_ban (Link)"
    LandParcel ||--o{ LandStatusChange : "thua_dat (Link)"
    LandParcel ||--o{ LandLease : "thua_dat (Link)"
    LandLease ||--|{ RentSchedule : "rent_schedule (Table)"
    LandLease |o--o| LandLease : "hop_dong_truoc (Link)"
    LandLease ||--o{ ReviewTask : "reference_name (Dynamic Link)"
    PAAMSDocument ||--|{ DocumentLink : "lien_ket (Table)"
    DocumentLink }o--|| LandParcel : "Dynamic Link"
    DocumentLink }o--|| LandLease : "Dynamic Link"

    LandParcel {
        string to_ban_do
        string so_thua
        float dien_tich
        string hien_trang
    }
    LandLease {
        string ben_thue
        date ngay_het_han
        string workflow_state
    }
    ReviewTask {
        string dedup_key UK
        string status
    }
```
*Hình 11.1. Quan hệ DocType phân hệ D1 và tài liệu số hóa.*
*Nguồn: Tổng hợp từ `_dac-ta-chung.md` mục 3 và tài liệu 04, 06.*

**Sơ đồ B: D2 và D3.**

```mermaid
erDiagram
    Location ||--o{ Asset : "location (Link)"
    Asset ||--o{ ConditionAssessment : "asset (Link)"
    Asset ||--o{ Incident : "asset (Link)"
    Asset ||--o{ AssetMaintenance : "asset (Link)"
    AssetMaintenance ||--o{ AssetMaintenanceLog : "Link"
    Incident |o--o| AssetMaintenanceLog : "bao_tri_dot_xuat (Link)"
    AssetMaintenanceLog ||--o{ ReviewTask : "reference_name (Dynamic Link)"
    InventoryCampaign ||--|{ InventoryItem : "inventory_items (Table)"
    InventoryItem }o--|| Asset : "tai_san (Dynamic Link)"
    InventoryItem }o--|| LandParcel : "tai_san (Dynamic Link)"
    InventoryCampaign }o--|| Location : "dia_ban (Link)"
    ReviewTask ||--o{ AIDigest : "gom vao ban nhac"

    Asset {
        string asset_category
        string serial_no UK
        string muc_xuong_cap
    }
    ReviewTask {
        string reference_doctype
        string reference_name
        string level
        date due_date
        string dedup_key UK
    }
    AIDigest {
        string nguoi_nhan
        string prompt_version
        string model
    }
```
*Hình 11.2. Quan hệ DocType phân hệ D2 và D3.*
*Nguồn: Tổng hợp từ tài liệu 05, 06, 08. `ReviewTask` và `LandParcel` xuất hiện lại để nối hai sơ đồ.*

Ghi chú: `AIDigest` gom nhiều Review Task, nhưng liên kết cụ thể (field nào chứa danh sách) chưa được chốt trong tài liệu 06. [CẦN KIỂM] khi thiết kế Sprint 5.

### 4.2 Bảng DocType PAAMS

Quyền viết tắt: R đọc, W ghi, C tạo, S submit, X hủy/xóa. Cột "Roles" theo ma trận Role của `08` mục 1.2. Quyền chi tiết là đề xuất thiết kế [SL], cần đối chiếu ma trận README mục 6 khi cấu hình.

| DocType | Loại | Naming | Field chính | Land Officer | Asset Officer | Leader | Admin | AI | Cơ chế metadata |
|---|---|---|---|---|---|---|---|---|---|
| PAAMS Land Parcel | Thường | `format:THUA-{#####}` [SL] | `to_ban_do`, `so_thua`, `dia_ban`, `dien_tich`, `loai_dat`, `hien_trang` | RWC | - | R | RWCX | R | `track_changes`; User Permission theo `Location` qua `dia_ban`; unique (`to_ban_do`,`so_thua`,`dia_ban`) |
| PAAMS Land Status Change | Submittable | `naming_series` `BD-.YYYY.-.####` [SL] | `thua_dat`, `hien_trang_cu`, `hien_trang_moi`, `ly_do` (reqd), `bien_ban`, `ngay` | RWCS | - | R | RWCX | R | `is_submittable`; `on_submit` cập nhật thửa; User Permission theo `thua_dat` -> `dia_ban` [CẦN KIỂM kế thừa] |
| PAAMS Land Lease | Submittable | `naming_series` `HD-.YYYY.-.####` [SL] | `thua_dat`, `ben_thue`, `cccd_ben_thue`, `ngay_bat_dau`, `ngay_het_han`, `gia_thue`, `hop_dong_truoc`, `rent_schedule` | RWC + chuyển Dự thảo -> Hiệu lực | - | R + duyệt Thanh lý | RWCX | R (che `cccd_ben_thue`) | Workflow; `track_changes`; `permlevel` 1 cho `cccd_ben_thue`; `allow_on_submit` cho `rent_schedule` [CẦN KIỂM] |
| PAAMS Rent Schedule | Child | theo dòng (`idx`) | `ky`, `so_tien`, `da_nop`, `ngay_nop` | theo cha | - | R | theo cha | R | `istable` = 1 |
| PAAMS Review Task | Thường (dùng chung) | `naming_series` `RT-.YYYY.-.#####` [SL] | `reference_doctype`, `reference_name`, `level`, `due_date`, `status`, `outcome`, `skip_reason`, `assigned_to`, `dedup_key` | R, W (chỉ task của mình) | R, W (chỉ task của mình) | RW | RWCX | C, R | `dedup_key` unique; Dynamic Link; `if_owner` hoặc User Permission theo người giao [SL]; `track_changes` |
| PAAMS Settings | Single | không có (Single) | `lease_levels`, `maintenance_due_days`, `campaign_period`, `campaign_day`, `big_plan_threshold`, `ai_timeout_s` | R | R | R | RW | R | `issingle`; không có bảng riêng, lưu ở `tabSingles` [DOC] |
| PAAMS Condition Assessment | Thường | `naming_series` `DG-.YYYY.-.####` [SL] | `asset`, `ngay`, `muc_xuong_cap`, `anh`, `ghi_chu`, `nguoi_danh_gia` | - | RWC | R | RWCX | R | User Permission theo `Location` của Asset [CẦN KIỂM] |
| PAAMS Incident | Thường | `naming_series` `SC-.YYYY.-.####` [SL] | `asset`, `mo_ta`, `anh`, `muc_khan`, `ket_luan`, `bao_tri_dot_xuat` | - | RWC | R | RWCX | R | `track_changes` |
| PAAMS Inventory Campaign | Thường | `format:KK-{dia_ban}-{ky}` [SL] | `ky`, `dia_ban`, `ngay_lap`, `trang_thai`, `inventory_items` | RWC | RWC | R | RWCX | R | unique (`dia_ban`,`ky`); User Permission theo `dia_ban` |
| PAAMS Inventory Item | Child | theo dòng | `loai_tai_san` (Link DocType), `tai_san` (Dynamic Link), `ket_qua`, `ghi_chu`, `nguoi_xac_nhan` | theo cha | theo cha | R | theo cha | R | `istable`; Dynamic Link |
| PAAMS Document | Thường | `naming_series` `TL-.YYYY.-.####` [SL] | `loai`, `so_hieu`, `ngay`, `file`, `sha256`, `lien_ket` | RWC | RWC | R | RWCX | R (lọc quyền trước khi truy hồi) | child Dynamic Link; `File` private |
| PAAMS Document Link (tên child) [SL] | Child | theo dòng | `loai_ho_so` (Link DocType), `ho_so` (Dynamic Link) | theo cha | theo cha | R | theo cha | R | `istable` |
| PAAMS AI Digest | Thường | `naming_series` `AI-.YYYY.-.#####` [SL] | `nguoi_nhan`, `noi_dung`, `prompt_version`, `model`, `da_gui_bang_mau_co_dinh`, `log` | R (của mình) | R (của mình) | R | RWCX | C | Chỉ Role AI được `create`; không có `write` cho user thường |
| Asset (Custom Field) | Có sẵn (ERPNext) | giữ nguyên | `loai_cong_trinh`, `dien_tich_san`, `so_phong`, `nam_su_dung`, `muc_xuong_cap`, `serial_no`, `tinh_trang_su_dung` | - | RWC theo quyền ERPNext | R | RWCX | R | Custom Field + `depends_on` theo `asset_category`; User Permission theo `Location` |
| Asset Maintenance (Custom Field) | Có sẵn | giữ nguyên | `chi_phi_du_kien` | - | RWC | R | RWCX | R | Workflow duyệt khi vượt `big_plan_threshold` |
| Asset Maintenance Log (Custom Field) | Có sẵn, submittable | giữ nguyên | `chi_phi`, `ly_do_doi_huy`, `ngay_du_kien_moi` | - | RWCS | R | RWCX | R | `validate` bắt buộc lý do khi dời/hủy |

Ghi chú:

- Tên field Review Task lấy theo `08` mục 1.5 (`reference_doctype`, `reference_name`, `level`, `due_date`, `dedup_key`). Tài liệu 04 đã đồng bộ theo bộ tên này.
- Ràng buộc duy nhất nhiều cột (ví dụ `to_ban_do` + `so_thua` + `dia_ban`): field `unique` của DocType chỉ áp cho một cột. Với nhiều cột cần chỉ mục unique ở DB (patch) hoặc kiểm trong `validate`. [CẦN KIỂM cách chuẩn trong v15]
- Vì vậy `dedup_key` ghép sẵn thành một chuỗi để dùng `unique` một cột (xem mục 6, quyết định 2).

### 4.3 Vòng đời PAAMS Land Lease: docstatus và Workflow

Workflow là lớp trên docstatus. Mỗi trạng thái Workflow gắn một `doc_status` (0, 1 hoặc 2) [DOC]. Hết hạn và Thanh lý do **cán bộ** bấm, không do job quét (ràng buộc README mục D1) [SL từ đề bài].

```mermaid
stateDiagram-v2
    [*] --> DuThao
    DuThao: "Dự thảo (docstatus 0)"
    HieuLuc: "Hiệu lực (docstatus 1)"
    HetHan: "Hết hạn (docstatus 1)"
    ThanhLy: "Thanh lý (docstatus 1)"
    LuuTru: "Lưu trữ (docstatus 1)"
    DaHuy: "Đã hủy (docstatus 2)"

    DuThao --> HieuLuc: "Land Officer: Ký, kích hoạt (submit)"
    DuThao --> DaHuy: "Land Officer: Hủy dự thảo nhầm"
    HieuLuc --> HetHan: "Land Officer: Kết thúc hết hạn"
    HieuLuc --> ThanhLy: "Leader: Duyệt thanh lý, lý do bắt buộc"
    HetHan --> LuuTru: "Land Officer: Lưu trữ"
    ThanhLy --> LuuTru: "Land Officer: Lưu trữ"
    LuuTru --> [*]
    DaHuy --> [*]
```
*Hình 11.3. docstatus và Workflow của PAAMS Land Lease.*
*Nguồn: `_dac-ta-chung.md` mục 3 (D1.3); tài liệu 04 mục 3.2 (D1.3.5, D1.3.6). Chuyển trạng thái "Hủy dự thảo" là đề xuất [SL].*

Điểm cần chốt:

- Chu kỳ mới: tạo bản nháp mới có `hop_dong_truoc` trỏ hợp đồng cũ, không sửa hợp đồng đã Hiệu lực (D1.3.7).
- Sửa field sau Hiệu lực (ví dụ ghi `da_nop` trong Rent Schedule) cần `allow_on_submit` trên field đó. Chạy `on_update_after_submit` để đóng Review Task. [CẦN KIỂM hành vi child table khi `allow_on_submit` ở v15]
- Workflow state lưu ở field `workflow_state` (Custom Field tự thêm khi bật Workflow). [DOC, CẦN KIỂM tên field ở v15]

### 4.4 Trên PostgreSQL: bảng `tab*` và bảng `paams_chunk`

Theo đặc tả chung, PAAMS chạy PostgreSQL 16 + pgvector. Rủi ro: ERPNext v15 chưa hỗ trợ chính thức PostgreSQL [NG, CẦN KIỂM], nên Sprint 0 phải thử. Bảng dưới là **kỳ vọng** [CẦN KIỂM bằng `\d "tabPAAMS Land Parcel"` trong `psql`, theo rule 01 mục 5].

| Thành phần DocType | Trên MariaDB (sơ đồ) | Kỳ vọng trên PostgreSQL [CẦN KIỂM] |
|---|---|---|
| Tên bảng | `tabPAAMS Land Parcel` | Cùng tên, phải đặt trong dấu nháy kép (có chữ hoa và dấu cách) |
| Cột chuẩn | `name`, `creation`, `modified`, `modified_by`, `owner`, `docstatus`, `idx` | Giống. `name` kiểu varchar làm khóa chính, `docstatus` số nguyên nhỏ |
| Child table | thêm `parent`, `parentfield`, `parenttype` | Giống |
| Data, Link, Select | varchar | varchar (độ dài mặc định thường 140) |
| Text, Small Text | text | text |
| Int, Check | int | số nguyên |
| Float, Currency | decimal | numeric |
| Date, Datetime | date, datetime | date, timestamp |
| Attach, Attach Image | varchar (đường dẫn file) | varchar. Tệp thật nằm ở Object Storage / `File`, không nằm trong cột |
| Single DocType | `tabSingles` (cặp tên field, giá trị) | Giống, một bảng chung |
| Custom Field | `ALTER TABLE` lúc đồng bộ | Giống. Cột mới có hiệu lực sau `bench migrate` hoặc khi lưu Custom Field |

**Bảng `paams_chunk` nằm ngoài cơ chế DocType.** Cột `embedding vector(n)` và chỉ mục HNSW là của pgvector. Không có fieldtype `Vector` trong Frappe v15 [CẦN KIỂM]. Hệ quả:

| Hệ quả | Giải thích |
|---|---|
| Không có form, API, quyền tự sinh | Cơ chế "define once" của sơ đồ không phủ bảng này. Nếu muốn truy cập từ Desk phải bọc bằng DocType riêng hoặc API `whitelist` [SL] |
| Migrate | `bench migrate` chỉ đồng bộ bảng của DocType. Bảng tạo tay có thể bị bỏ qua hoặc xung đột. Cần patch trong `patches.txt` hoặc hook `after_migrate` để tạo bảng và chỉ mục [CẦN KIỂM tên hook, xem 06 mục 8] |
| Quyền | Role Permission và User Permission của Frappe **không** áp vào `paams_chunk`. Mã truy hồi phải tự lọc theo quyền của người hỏi (join về `doc_ref`, áp điều kiện địa bàn) **trước** khi trả đoạn văn cho LLM. Đây là điểm rò rỉ lớn nhất của RAG [SL] |
| Đồng bộ dữ liệu | Khi tài liệu bị xóa hoặc sửa quyền, chunk phải bị xóa hoặc cập nhật cùng lúc. Không có Link nên không có kiểm toàn vẹn tự động [SL] |
| Sao lưu, giao dịch | Cùng PostgreSQL nên cùng giao dịch và cùng bản sao lưu: ưu điểm so với Qdrant riêng [SL, 07] |

## 5. Chỗ sơ đồ gốc đơn giản hóa

| Sơ đồ vẽ | Thực tế hoặc ghi chú | Vì sao cần biết |
|---|---|---|
| Database chỉ ghi MariaDB | PAAMS dùng PostgreSQL. Sơ đồ không nói ERPNext v15 chưa hỗ trợ chính thức PostgreSQL [NG, CẦN KIỂM] | Sprint 0 phải thử, có phương án dự phòng MariaDB |
| Bốn đầu ra sinh từ migrate | Controller nạp lúc chạy; Desk dựng form ở trình duyệt từ metadata do server trả [SL, xem thẻ vì sao 04 mục 4] | Hiểu vì sao `doc_events` có hiệu lực khi nạp app |
| Không có Workflow | `Workflow` là DocType riêng, nằm ngoài `doctype.json` của DocType được áp. Lưu ở DB hoặc fixture | Land Lease cần `export-fixtures` để Workflow vào Git [CẦN KIỂM] |
| `Link` và `Table` là một loại field | Link là con trỏ (không có FOREIGN KEY). Table là bảng con với `parent`. Dynamic Link cần thêm một field chứa tên DocType đích. Sơ đồ không phân biệt | Quyết định mô hình ở mục 6 |
| Permissions[] chỉ gồm role, read, write... | Còn User Permission (tách khỏi DocType), `if_owner`, Share, `permlevel` | Quyền theo Location ở PAAMS dựa vào User Permission, không nằm trong `doctype.json` |
| Custom Field vẽ cùng nhóm Authoring | Lưu trong bảng `tabCustom Field`, cần `export-fixtures` để theo Git [DOC] | Custom Field trên Asset có thể mất khi triển khai sang site khác nếu quên fixtures |
| Không có Single, Child, Tree, Virtual | Có nhiều loại DocType. PAAMS dùng Single (Settings), Child (Rent Schedule, Inventory Item), Tree (Location có sẵn) | Quyết định loại DocType |
| Không có vector | Cột vector không thuộc cơ chế DocType (mục 4.4) | RAG phải tự quản quyền và migrate |

## 6. Quyết định thiết kế dữ liệu cho PAAMS

**QĐ-1. DocType mới cho thửa đất, Custom Field cho công trình và thiết bị.**

- Chọn: `PAAMS Land Parcel` là DocType mới. Công trình và thiết bị dùng `Asset` có sẵn, thêm Custom Field.
- Lý do: `Asset` v15 bắt buộc `item_code`, `company`, `location`, `purchase_date`, `gross_purchase_amount` và gắn khấu hao [DOC]. Đất công ích không có các thuộc tính đó, ép vào Asset là dữ liệu giả. Còn công trình, thiết bị cần Asset Maintenance, Asset Movement, `Location` có sẵn, nên Custom Field rẻ hơn tự xây. [SL]
- Đánh đổi: hai nơi chứa "tài sản" (Land Parcel và Asset), nên danh mục rà soát dùng Dynamic Link nối cả hai. Báo cáo tài sản tổng hợp phải gộp hai nguồn. Với Asset: phải tắt khấu hao và điền giá trị quy ước.
- Điều kiện đổi: nếu Sprint 0 thấy ép Asset sinh quá nhiều dữ liệu giả, tách DocType riêng cho công trình (đã ghi ở tài liệu 05).

**QĐ-2. Một DocType Review Task dùng chung, khóa chống trùng `dedup_key`.**

- Chọn: một bảng cho D1.4, D2.4, D3.1. `dedup_key = doctype|name|level|due_date`, `unique` ở DB [08 mục 1.5].
- Lý do: ba job quét cùng cấu trúc (đối tượng, mức, hạn, người xử lý, kết quả). Một bảng nghĩa là một hộp việc (D3.3), một Script Report, một quyền. `unique` ở DB chặn chạy trùng kể cả khi hai worker chạy song song. Chứa `due_date` nên đợt bảo trì dời lịch tạo khóa mới. [SL]
- Đánh đổi: thêm hạn mới tạo task mới, task cũ bị bỏ lại, cần quy tắc đóng task cũ khi dời. Dynamic Link không có FOREIGN KEY nên xóa hợp đồng gốc có thể để lại task mồ côi (hợp đồng submittable không xóa được, giảm rủi ro). Các cột `reference_doctype`, `level` phải đủ chung cho cả ba loại việc, không thêm field riêng từng loại.
- Điều kiện đổi: nếu loại việc có vòng đời khác hẳn (ví dụ rà soát cần nhiều bước duyệt), tách DocType riêng.

**QĐ-3. Dynamic Link cho tài liệu số hóa và danh mục rà soát.**

- Chọn: `PAAMS Document` có child `lien_ket` gồm `loai_ho_so` (Link DocType) + `ho_so` (Dynamic Link). `PAAMS Inventory Item` làm tương tự cho Land Parcel hoặc Asset.
- Lý do: một biên bản có thể liên quan thửa, hợp đồng và công trình cùng lúc (quan hệ nhiều-nhiều). `File` chuẩn chỉ gắn một `attached_to_name`. Dynamic Link tránh sinh một field Link cho mỗi loại hồ sơ. [SL]
- Đánh đổi: không có FOREIGN KEY, Frappe kiểm tồn tại ở tầng ứng dụng. Truy vấn ngược (hồ sơ nào có tài liệu này) phải join theo hai cột. Form dashboard `links[]` hiển thị chiều ngược cần cấu hình riêng [CẦN KIỂM]. Lọc quyền cho Dynamic Link phức tạp hơn Link thường (User Permission áp theo giá trị Link, với Dynamic Link cần kiểm) [CẦN KIỂM].
- Điều kiện đổi: nếu hơn 90% tài liệu chỉ gắn một hồ sơ, dùng `File` chuẩn với `attached_to_*` là đủ.

**QĐ-4. Phân quyền theo Location bằng User Permission, không bằng Role riêng cho từng thôn.**

- Chọn: Role theo chức năng (Land Officer, Asset Officer, Leader, Admin, AI). Phạm vi địa bàn bằng User Permission trên `Location` (Link `dia_ban` hoặc `location`).
- Lý do: số tổ hợp (vai trò x thôn) nổ nếu mỗi thôn một Role. Role trả lời "làm được gì", User Permission trả lời "trên bản ghi nào" [DOC, thẻ 05 mục 2.4]. `Location` là cây nên cấp quyền ở cấp xã bao hàm các thôn con (tùy chọn `hide_descendants`) [CẦN KIỂM hành vi với cây ở v15].
- Đánh đổi: User Permission chỉ lọc qua field Link. DocType không có Link tới Location (Land Lease chỉ có `thua_dat`) phải thêm field `dia_ban` (fetch từ thửa) hoặc dựa vào Link `thua_dat` [CẦN KIỂM kế thừa quyền qua Link]. Thêm field `dia_ban` bị lặp dữ liệu nhưng lọc nhanh và rõ [SL]. Quyền tầng ứng dụng không chặn người có quyền SQL trực tiếp. Quyền với `paams_chunk` phải tự cài (mục 4.4).
- Điều kiện đổi: nếu cần quy tắc phức tạp hơn "cùng địa bàn" (ví dụ theo chức vụ và loại đất), thêm hook `permission_query_conditions` [CẦN KIỂM] hoặc chuyển sang ABAC.

## 7. Câu hỏi phản biện

<details><summary>1. PAAMS Land Parcel đã có track_changes, vì sao còn cần DocType Land Status Change?</summary>

`Version` chỉ ghi diff kỹ thuật (ai, lúc nào, field nào). Nó không có lý do nghiệp vụ bắt buộc, không đính kèm biên bản, không có luồng submit. Land Status Change là chứng từ nghiệp vụ: `ly_do` reqd, `bien_ban` Attach, `on_submit` cập nhật thửa. `Version` làm vết kỹ thuật, Status Change làm hồ sơ pháp lý.
</details>

<details><summary>2. Vì sao dedup_key ghép thành một chuỗi, không dùng unique trên bốn cột?</summary>

Field `unique` của DocType áp cho một cột. Ghép chuỗi cho phép giữ ràng buộc ở DB bằng cơ chế chuẩn. Cách khác là chỉ mục unique nhiều cột qua patch hoặc kiểm trong `validate` (không an toàn khi hai worker chạy song song). Đánh đổi: khóa phải sinh bằng một hàm duy nhất (`create_task`), sinh ở nơi khác dễ lệch. [SL, CẦN KIỂM cách chuẩn nhiều cột ở v15]
</details>

<details><summary>3. Vì sao Land Lease submittable, trong khi vẫn cần ghi "đã nộp" cho Rent Schedule sau khi hợp đồng Hiệu lực?</summary>

Submit khóa nội dung chính (bên thuê, thời hạn, giá). Tiền nộp là dữ liệu phát sinh sau, nên field `da_nop`, `ngay_nop` đánh dấu `allow_on_submit`. Phần đã khóa vẫn khóa, phần phát sinh vẫn cập nhật, có `track_changes`. Nếu `allow_on_submit` không dùng được cho child table ở v15, tách thanh toán sang DocType riêng. [CẦN KIỂM]
</details>

<details><summary>4. Bảng paams_chunk nằm ngoài DocType. Vậy "Define once, generate everywhere" còn đúng không?</summary>

Không đúng cho bảng này: không có form, API, quyền, kiểm toàn vẹn tự sinh. Ta mất sự tiện lợi, đổi lại được một PostgreSQL, một giao dịch, một bản sao lưu. Phần mất phải bù bằng code: patch tạo bảng, hàm truy hồi tự lọc quyền, job dọn chunk khi tài liệu đổi. Nếu quyền khó giữ đúng, dùng DocType bọc ngoài hoặc đưa vector về cột trong bảng của DocType (chi phí migrate cao hơn). [SL, CẦN KIỂM]
</details>

<details><summary>5. Cán bộ thôn 1 gọi thẳng /api/resource/PAAMS Land Lease. Có thấy hợp đồng thôn 2 không?</summary>

Không, nếu User Permission trên `Location` đã áp và DocType có Link tới địa bàn (trực tiếp hoặc qua thửa). REST API đi qua cùng kiểm quyền với Desk, vì quyền là metadata của DocType, không viết riêng cho giao diện [DOC, HÌNH]. Phải thử bằng user thật (rule 01 mục 5). Không áp vào `paams_chunk`, nên endpoint RAG phải tự lọc.
</details>

## Nguồn

- `docs/architect/DocType.png`. [HÌNH]
- `docs/paams/_dac-ta-chung.md` mục 2, 3, 4; `04-gap-D1-erpnext.md`; `05-gap-D2-erpnext.md`; `06-gap-D3-erpnext.md`; `08-ke-hoach-trien-khai.md` mục 1. [Đặc tả, đề xuất field]
- `knowledge/the/04-doctype.md`, `knowledge/the/05-phan-quyen.md`, `knowledge/the-vi-sao/04-doctype.md` (QĐ-04.2, 04.4, 04.5, 04.6, mục 4). [Kiến thức nền]
- docs.frappe.io/framework (DocType, Workflow, User Permission, Custom Field). [DOC] Chưa tra từng trang trong lần viết này; các điểm phụ thuộc phiên bản đã gắn [CẦN KIỂM].
- discuss.frappe.io/t/is-erpnext-officially-supported-with-postgresql/163329. [NG, CẦN KIỂM]
- github.com/pgvector/pgvector. [TECH]
