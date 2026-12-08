# Báo cáo Thẩm định Nghiệp vụ, Kiến trúc Giải pháp & Data Model Hệ thống PAAMS

- **Vai trò thẩm định:** Ban Lãnh đạo UBND cấp xã/phường & Solution Architect
- **Phạm vi đối chiếu:** Đề bài gốc & Use Case ([require/README.md](../require/README.md), [01-business-model-and-domain.md](../app/docs/01-business-model-and-domain.md), [02-functional-modules.md](../app/docs/02-functional-modules.md), [04-data-model-doctypes.md](../app/docs/04-data-model-doctypes.md)) đối chiếu trực tiếp với mã nguồn triển khai thực tế (`app/paams`, `app/frontend`).
- **Mục tiêu:** Đảm bảo hệ thống vận hành đúng chức năng cốt lõi, đúng thẩm quyền hành chính, không có lỗ hổng thất thoát ngân sách/pháp lý và dữ liệu nhất quán.

---

## Tóm tắt Điều hành (Executive Summary)

Hệ thống **PAAMS** có **nền tảng kiến trúc định hướng rất tốt** (tách rõ 3 tầng: Rule Engine tất định → AI Agent có fallback → Con người phê duyệt; tái sử dụng ERPNext hợp lý không gượng ép kế toán kép; có Audit Log/AI Footprint bất biến bằng PostgreSQL Trigger).

Tuy nhiên, khi kiểm tra sâu từng **Use Case (Userflow)** và **Data Model** trong mã nguồn thực tế, hệ thống đang tồn tại **4 nhóm vấn đề trọng yếu** cần xử lý trước khi đưa vào vận hành hoặc demo bảo vệ:

1. **Sai thẩm quyền phê duyệt & thiếu Workflow kiểm soát:** Chỉ có duy nhất 1 Workflow (`PAAMS Land Lease`) trong đó cán bộ địa chính lại tự bấm `Ký & Kích hoạt`; chưa có Workflow duyệt kế hoạch bảo trì lớn, thanh lý thiết bị, đấu giá, hay khóa nút Submit khi xử phạt VPHC vượt trần thẩm quyền cấp xã (250tr/500tr).
2. **Đứt gãy giữa thiết kế và code thực thi:** Nghiệp vụ cầu nối `Asset Conversion` (chuyển đất 5% sang công trình công cộng) không sinh `Asset`; `PAAMS Incident` không sinh `Asset Maintenance Log`; `PAAMS Land Lease` không link `PAAMS Lessee` / `PAAMS Land Auction` và bỏ qua kiểm tra `PAAMS Lease Handover`.
3. **Lỗi vận hành ở bộ máy rà soát tự động (Cron Jobs):** Sinh trùng `PAAMS Review Task` mỗi ngày ở `scan_cpi_milestone` và `scan_idle_land`; spam `Notification Log` hằng ngày lên Lãnh đạo UBND; dùng sai cột `modified` để đếm ngày đất trống.
4. **Khoảng trống Frontend & Data Model:** Giao diện React thiếu màn hình cho 3 chức năng **P1 bắt buộc** (`Đánh giá xuống cấp công trình`, `Điều chuyển thiết bị`, `Nhật ký kiểm toán`) và nhiều trường dữ liệu bị sai kiểu (`ben_thue` là `Data`), lệch đơn vị (`ha` vs `m²`), thiếu trường bắt buộc hoặc thừa/chết.

---

## 1. Điểm tốt (Strengths)

### 1.1. Ranh giới trách nhiệm 3 tầng & An toàn AI (Góc nhìn Lãnh đạo UBND)
- **Không phụ thuộc vào AI:** Mọi mốc hạn (90/60/30 ngày, 15 ngày, tháng 57, đất trống 90 ngày) do Rule Engine quyết định. AI Agent (`paams/ai/digest.py`) chỉ gom việc, xếp ưu tiên và soạn tóm tắt; khi AI Gateway lỗi/timeout sẽ tự rơi về template cố định (`_build_template_digest`).
- **Kiểm soát PII & Truy vết kiểm toán:** Có lớp che dữ liệu cá nhân (`paams/ai/pii.py`), gắn `permlevel = 1` cho trường CCCD, và cài PostgreSQL Trigger `BEFORE UPDATE OR DELETE` trên `tabPAAMS Audit Log` và `tabPAAMS AI Footprint` (`paams/paams_core/setup/install.py`) đảm bảo nhật ký bất biến phục vụ thanh tra.

### 1.2. Tư duy Domain & Data Model bám sát đặc thù hành chính công
- **Tách `legal_status` và `physical_status` trên `PAAMS Land Parcel`:** Giúp phân biệt rõ đất quỹ 5% đang sạch, đang cho thuê, lấn chiếm lịch sử trước `01/07/2014`, hay đã chuyển sang công trình công cộng; khóa cứng `allow_red_book = 0` và chặn sửa tay `physical_status` trên form.
- **Legal Rule Versioning (`PAAMS Legal Policy`):** Quản lý tham số pháp luật theo hiệu lực thời gian (`effective_from` / `effective_to`), giảm chi phí sửa code khi nghị định thay đổi.
- **Chống trùng việc rà soát bằng `dedup_key` (`UNIQUE`):** Khóa `{reference_doctype}|{reference_name}|{level}|{due_date}` đảm bảo idempotency khi job chạy lại và hỗ trợ cảnh báo lại khi đợt bảo trì dời `due_date`.

### 1.3. Tái sử dụng ERPNext hợp lý
- Không dùng `Sales Invoice`, `Payment Entry` hay khấu hao kế toán doanh nghiệp (`calculate_depreciation = 0`), phù hợp thực tế UBND xã không kết nối trực tiếp Kho bạc Nhà nước.
- Tận dụng tốt `Asset`, `Asset Maintenance`, `Asset Maintenance Log`, `Asset Movement`, `Location` kết hợp bộ Custom Field có tiền tố `paams_`.

---

## 2. Phân tích Lỗ hổng Business Logic & Đứt gãy Userflow

### 2.1. Miền D1 — Quỹ đất công ích 5%

#### (1) D1.1 & D1.2 — Hồ sơ thửa đất, Biến động & `Asset Conversion` (QT5)
- **Đứt gãy nghiệp vụ `Asset Conversion`:** Trong `paams/dat_cong_ich/doctype/paams_land_status_change/paams_land_status_change.py` (`on_submit`), khi tích `chuyen_sang_cong_trinh = 1`, hệ thống chỉ trừ `dien_tich_con_lai` và đổi `legal_status`, **không tạo bản ghi `Asset`** bên Module 2 và **không liên kết `converted_asset`**. Field `ten_cong_trinh_moi` nhập xong bị bỏ trống không dùng.
- **Không chặn biến động chồng chéo hợp đồng:** Cán bộ có thể lập `PAAMS Land Status Change` đổi thửa đất từ `Leased` sang `Vacant_Clean` hoặc chuyển sang công trình công cộng trong khi thửa đất vẫn đang có `PAAMS Land Lease` ở trạng thái `Hiệu lực`.
- **Thiếu `on_cancel`:** Khi hủy phiếu `PAAMS Land Status Change`, diện tích `dien_tich_con_lai` và `physical_status` trên `PAAMS Land Parcel` không được hoàn trả → sai lệch diện tích quỹ 5% vĩnh viễn.
- **Chưa enforce chốt chặn nguồn gốc trước `01/07/2014` (`BR-L01`):** Chưa có hook tự mở `PAAMS Land Origin Review` khi ghi nhận `Encroached_Pre2014` và chưa chặn lập hồ sơ xử phạt/cưỡng chế trên thửa `Origin_Unverified` / `Encroached_Pre2014`.

#### (2) D1.3 — Hợp đồng cho thuê đất công ích (`PAAMS Land Lease`)
- **Sai thẩm quyền ký & phê duyệt:** Trong `paams/paams_core/setup/install.py` (`ensure_workflows`), bước `Dự thảo → Hiệu lực` (`Ký & Kích hoạt`) giao cho `PAAMS Land Officer` thực hiện. Theo thẩm quyền UBND, **Chủ tịch UBND cấp xã (`PAAMS Leader`)** mới là người ký duyệt hợp đồng. Ngoài ra thiếu bước trung gian `Chờ duyệt thanh lý` (cán bộ đề xuất → Lãnh đạo duyệt).
- **Thiếu kiểm tra hiện trạng thửa đất trước khi cho thuê:** `paams_land_lease.py` chỉ kiểm tra không có HĐ hiệu lực trùng, **không kiểm tra** `parcel.legal_status == 'Active_5Percent_Fund'` và `parcel.physical_status == 'Vacant_Clean'`. Hệ quả: có thể lập hợp đồng cho thuê thửa đất đang bị lấn chiếm, chưa rõ nguồn gốc, hoặc đã chuyển sang công trình công cộng.
- **Đứt gãy với `PAAMS Lessee` và `PAAMS Land Auction`:** `PAAMS Land Lease` không có trường `tu_dau_gia` (`Link -> PAAMS Land Auction`) và để `ben_thue` là `Data` (text tự do) thay vì `Link -> PAAMS Lessee` → không chặn được người đang bị cấm đấu giá (`is_auction_banned`), không tra cứu được toàn bộ lịch sử thuê của 1 hộ dân.
- **Bỏ qua kiểm tra kép khi Thanh lý / Hết hạn (`BR-L11`):**
  - `on_update_after_submit()` **không kiểm tra** sự tồn tại của `PAAMS Lease Handover` (`loai_ban_giao = Thu_Hoi_Mat_Bang_Sach`, `docstatus = 1`).
  - Khi chuyển trạng thái `Hết hạn`, code **bỏ qua kiểm tra công nợ** (chỉ kiểm tra khi `state == "Thanh lý"`) và tự đổi thửa đất sang `Vacant_Clean` ngay cả khi người thuê chưa nộp đủ tiền và chưa bàn giao mặt bằng (đáng lẽ phải là `Expired_Unreturned`).
  - Không tự sinh bảng kỳ thu hằng năm (`rent_schedule`) theo `ngay_bat_dau` – `ngay_het_han`. Nếu cán bộ quên nhập dòng nào trong `rent_schedule`, kiểm tra công nợ luôn vượt qua (`unpaid = []`).
- **Hardcode tham số pháp lý & mâu thuẫn tài liệu:** `paams_land_lease.py` hardcode `MAX_LEASE_TERM_YEARS = 10.0` thay vì đọc từ `PAAMS Legal Policy`. Đồng thời có mâu thuẫn chưa thống nhất giữa `require/README.md` (ghi tối đa **5 năm**) và `DOC.md` / code (ghi **10 năm** theo LĐĐ 2024).

#### (3) QT2 & QT7 — Đấu giá & Xử phạt VPHC (Phase 2)
- **Lỗ hổng tiêu cực ở `PAAMS Land Auction`:**
  - `failed_auction_count` là field cho nhập tay trực tiếp trên bản ghi phiên đấu giá thay vì đếm số phiên `Khong_Thanh` đã submit của thửa đất trong DB → cán bộ chỉ cần gõ `2` là tự bật `open_12m_window` (cho thuê không đấu giá).
  - `bang_gia` và `he_so_k` chọn xong không tự tính `gia_khoi_diem` (`don_gia_m2 * he_so_k * dien_tich`).
- **Lỗ hổng vượt thẩm quyền ở `PAAMS Land Violation`:**
  - `paams_land_violation.py` tính ra `tham_quyen = "Escalate_To_Provincial_Chairman"` khi mức phạt vượt trần `250tr` (cá nhân/vợ chồng) hoặc `500tr` (tổ chức), nhưng **không có Workflow và không có `before_submit` chặn `PAAMS Leader` bấm Submit** ban hành quyết định xử phạt cấp xã.

---

### 2.2. Miền D2 — Tài sản công (Hạ tầng, Thiết bị, Bảo trì, Sự cố)

1. **Thiếu Workflow phê duyệt Kế hoạch bảo trì lớn (`D2.3.2`):** Đã có `PAAMS Settings.big_plan_threshold` (50 triệu) và `Asset Maintenance.paams_chi_phi_du_kien`, nhưng `install.py` chưa tạo Workflow cho `Asset Maintenance` → Cán bộ CSVC tự duyệt kế hoạch vượt ngưỡng mà không cần Lãnh đạo UBND.
2. **Thiếu Workflow phê duyệt Thanh lý thiết bị (`D2.2.6`):** Field `Asset.paams_tinh_trang_su_dung` cho phép sửa sau Submit (`allow_on_submit = 1`) không kèm Workflow/chặn quyền → Cán bộ CSVC có thể tự chuyển thiết bị sang `Đã thanh lý`.
3. **Dời lịch bảo trì (`D2.3.4`) không đồng bộ ngày:** Custom field tạo `paams_ngay_du_kien_moi` trên `Asset Maintenance Log`, nhưng hook `validate_maintenance_log()` trong `paams/tai_san/hooks.py` kiểm tra `due_date` và không đồng bộ `paams_ngay_du_kien_moi` sang `due_date` → nhập ngày mới không có tác dụng với lịch quét bảo trì.
4. **Báo sự cố (`D2.5.3`) dựng luồng cảnh báo song song:** `paams_incident.py` không sinh `Asset Maintenance Log` (trường `bao_tri_dot_xuat` bỏ trống) mà tạo trực tiếp `PAAMS Review Task` trỏ tới `PAAMS Incident` → trái thiết kế hợp nhất luồng bảo trì, không ghi nhận được chi phí sửa chữa, biên bản nghiệm thu và không tự đóng task khi sự cố xử lý xong.
5. **URL Tem QR (`D2.2.5`) trỏ sai giao diện:** `paams/tai_san/hooks.py` gán `paams_qr_code_url = f"/app/asset/{doc.name}"` (Frappe Desk) thay vì route của React Frontend (`/#/equipment`), khiến trải nghiệm quét QR bị gãy.

---

### 2.3. Miền D3 — Rà soát tự động, Kiểm kê định kỳ & AI

1. **Bug sinh trùng `PAAMS Review Task` mỗi ngày:**
   - Trong `paams/review/tasks.py`, `scan_cpi_milestone()` và `scan_idle_land()` đều truyền `due_date = ref_date` (ngày chạy cron) vào `create_task()`. Vì `dedup_key = "{doctype}|{name}|{level}|{due_date}"`, mỗi ngày chạy cron sẽ sinh thêm 1 task mới cho cùng 1 hồ sơ → ngập danh sách việc sau vài ngày.
2. **Bug spam `Notification Log` lên Lãnh đạo UBND:**
   - Trong `scan_lease_expiry()` và `scan_maintenance_due()`, khối gửi `Notification Log` cho `PAAMS Leader` khi `escalate = True` chạy mỗi ngày mà không kiểm tra task đó mới tạo hay đã tồn tại.
   - Logic nhắc lại theo tuần cho hợp đồng quá hạn (comment ở dòng 71–73 `tasks.py`) không gắn `iso_week` vào `due_key_date` nên thực tế bị vô hiệu hóa.
3. **Tính sai số ngày đất trống (`scan_idle_land`):**
   - Dùng `p.modified` để tính số ngày thửa đất `Vacant_Clean` bị bỏ trống. Mọi chỉnh sửa nhỏ (sửa ghi chú, cập nhật tọa độ) đều reset `modified` về hôm nay, xóa trắng bộ đếm 90 ngày.
4. **Thiếu hạn xử lý hợp lý & thiếu tự đóng task ở `PAAMS Inventory Campaign`:**
   - `open_periodic_campaign()` đặt `due_date = ref_date` (mở đợt ngày 15 thì hạn hoàn thành cũng là ngay ngày 15).
   - Chưa có hook tự đóng `PAAMS Review Task` khi `PAAMS Inventory Campaign` chuyển sang `Hoan_Thanh`.
5. **Thiếu 2 job quét đã cam kết trong đặc tả:** Chưa có job quét **nợ tiền thuê quá hạn** (`PAAMS Rent Schedule` có `han_nop < today` & `Chua_Nop`) và **mốc 60 ngày thông báo thu hồi / 60 ngày khắc phục bỏ hoang Đ.24**.

---

## 3. Kiểm toán Data Model Chi tiết

### 3.1. Field SAI KIỂU / SAI CẤU TRÚC (Wrong Fields)

| DocType | Field | Hiện trạng | Vấn đề & Hướng sửa |
|---|---|---|---|
| `PAAMS Land Lease` | `ben_thue` | `Data` (text tự do) | **Sai quan hệ.** Phải đổi sang `Link → PAAMS Lessee`, fetch read-only CCCD/SĐT/địa chỉ/cá nhân địa phương. |
| `PAAMS Land Lease` | `sdt_ben_thue`, `dia_chi_ben_thue` | `permlevel = 0` | **Lệch bảo mật PII** so với `cccd_ben_thue` (`permlevel = 1`). Cần nâng `permlevel = 1` hoặc gom về `PAAMS Lessee`. |
| `PAAMS Land Violation` | `dien_tich_vi_pham_ha` | `Float` (đơn vị **ha**) | **Lệch đơn vị** với `PAAMS Land Parcel.dien_tich` (**m²**), rất dễ nhập nhầm gấp 10.000 lần. Thống nhất `m²` và validate `<= parcel.dien_tich`. |
| `Asset` (Custom Field) | `paams_muc_xuong_cap` | `read_only = 0` | Cho phép sửa tay không có lịch sử/ảnh. Phải đặt `read_only = 1`, chỉ cập nhật qua `PAAMS Condition Assessment`. |
| `Asset` (Custom Field) | `paams_loai` | `reqd = 0` | Có thể lưu Asset không rõ Công trình hay Thiết bị → biến mất khỏi cả 2 màn hình `/infra` và `/equipment`. Đặt `reqd = 1`. |
| `PAAMS Land Parcel` | `loai_dat` & `is_rice_land` | Chỉ bật 1 chiều | Đổi từ "Đất trồng lúa" sang "Đất NN khác" không reset `is_rice_land = 0`. Đồng bộ 2 chiều trong `validate()` hoặc bỏ `is_rice_land`. |
| `PAAMS Review Task` | `level` | Trộn 6 giá trị từ 2 thang đo | Khó lọc chéo miền trên Dashboard. Chuẩn hóa sang thang mức độ ưu tiên thống nhất (`Info / Warning / Urgent / Overdue`). |

### 3.2. Field THIẾU (Missing Fields)

| DocType | Field cần bổ sung | Kiểu | Lý do nghiệp vụ |
|---|---|---|---|
| `PAAMS Land Parcel` | `vacant_since_date` | `Date` (RO) | Mốc thời gian bắt đầu trống để `scan_idle_land` tính chuẩn 90 ngày (thay cho `modified`). |
| `PAAMS Land Parcel` | `vi_tri_mo_ta` | `Small Text` | Mô tả xứ đồng / tứ cận phục vụ cán bộ địa chính thực địa (thực tế hơn GeoJSON). |
| `PAAMS Land Parcel` | `failed_auction_count` | `Int` (RO) | Tổng hợp tự động số phiên đấu giá không thành của thửa đất, chống sửa tay. |
| `PAAMS Land Lease` | `tu_dau_gia` | `Link → PAAMS Land Auction` | Truy vết nguồn gốc hợp đồng từ kết quả đấu giá (đã có trong đặc tả nhưng thiếu trong JSON). |
| `PAAMS Land Lease` | `so_hop_dong` | `Data` | Số hiệu hợp đồng thực tế đóng dấu của UBND (khác mã tự sinh `HD-2026-0001`). |
| `PAAMS Land Lease` | `dien_tich_cho_thue` | `Float` | Đối chiếu không vượt `dien_tich_con_lai` của thửa đất. |
| `Asset` (Thiết bị) | `paams_model`, `paams_nguon_hinh_thanh` | `Data`, `Select` | Đáp ứng đủ `D2.2.1` (chủng loại, model) và theo dõi nguồn vốn (NS xã / Cấp trên / Tài trợ). |
| `Asset` (Hạ tầng) | `paams_dia_chi`, `paams_don_vi_quan_ly` | `Data`, `Data` | Địa chỉ cụ thể và đơn vị vận hành trực tiếp (Trường học / Trạm y tế / Trưởng thôn). |
| `PAAMS Land Auction` | `ngay_to_chuc`, `so_qd_phe_duyet_pa`, `so_qd_cong_nhan_kq` | `Date`, `Data`, `Data` | Số quyết định pháp lý bắt buộc trong hồ sơ đấu giá cấp xã. |
| `PAAMS Land Violation` | `ngay_lap_bien_ban`, `so_quyet_dinh_xu_phat`, `trang_thai_chap_hanh`, `so_bien_lai_nop_phat` | `Date`, `Data`, `Select`, `Data` | Theo dõi việc chấp hành nộp phạt/cưỡng chế sau khi ban hành QĐ xử phạt. |
| `PAAMS Inventory Campaign` | `han_hoan_thanh`, `nguoi_phu_trach` | `Date`, `Link → User` | Giao trách nhiệm rõ ràng và có hạn hoàn thành thực tế (vd cuối quý thay vì ngay ngày lập). |

### 3.3. Field THỪA / TRÙNG LẶP / CHẾT (Redundant & Dead Fields)

1. **Tệp đính kèm phân tán ngoài `PAAMS Document`:**
   - `PAAMS Land Lease` có tới 2 field đính kèm hợp đồng (`anh_hop_dong` và `ban_scan_hop_dong`) lặp nhau.
   - Các field `Attach` rời rạc (`bien_ban`, `bien_ban_thanh_ly`, `bien_ban_vphc`, `quyet_dinh_thu_hoi`, `paams_bien_ban_nghiem_thu`) nằm ngoài `PAAMS Document` nên **không được kiểm tra toàn vẹn SHA-256** (`D3.4.3`) và **không được index vào RAG** (`D3.7`).
2. **Dead fields (khai báo nhưng không có logic xử lý):**
   - `PAAMS Land Status Change.ten_cong_trinh_moi`
   - `Asset Maintenance Log.paams_ngay_du_kien_moi`
   - `PAAMS Incident.bao_tri_dot_xuat`
3. **Dữ liệu trùng lặp người thuê:** `cccd_ben_thue`, `sdt_ben_thue`, `dia_chi_ben_thue`, `is_local_individual` trên `PAAMS Land Lease` lặp lại hoàn toàn với `PAAMS Lessee`.

---

## 4. Khoảng trống Giao diện Người dùng (Frontend Userflow Gap)

Đối chiếu `app/frontend/src/router/AppRoutes.tsx` với danh mục Use Case và DocType backend:

| Mức độ | DocType đã có Backend | Use Case tương ứng | Tình trạng trên Frontend |
|---|---|---|---|
| **P1 (Bắt buộc)** | `PAAMS Condition Assessment` | `D2.1.3`, `D2.1.4` Đánh giá mức xuống cấp & lịch sử | **Thiếu route/UI** |
| **P1 (Bắt buộc)** | `Asset Movement` | `D2.2.4` Điều chuyển thiết bị & lịch sử bàn giao | **Thiếu route/UI** |
| **P1 (Bắt buộc)** | `PAAMS Audit Log` | `D3.6.5` Xem nhật ký kiểm toán bất biến | **Thiếu route/UI** |
| **P2 (Pháp lý)** | `PAAMS Lessee` | `QT2` Danh mục cá nhân thuê đất & cấm đấu giá | **Thiếu route/UI** |
| **P2 (Pháp lý)** | `PAAMS Land Price Table` & `K Factor` | `QT2` Bảng giá đất HĐND & Hệ số K UBND tỉnh | **Thiếu route/UI** |
| **P2 (Pháp lý)** | `PAAMS Land Origin Review` | `QT1` Xác minh nguồn gốc đất trước 01/07/2014 | **Thiếu route/UI** |
| **P2 (Pháp lý)** | `PAAMS Land Inspection` | `QT3` Kiểm tra thực địa & checklist đất lúa | **Thiếu route/UI** |
| **P2 (Pháp lý)** | `PAAMS Lease Handover` | `QT4` Biên bản bàn giao mặt bằng sạch | **Thiếu route/UI** |

---

## 5. Lộ trình Khắc phục & Checklist Nghiệm thu

### Nhóm P0 — Bắt buộc sửa ngay (Chặn sai phạm pháp lý & lỗi vận hành)
- [ ] **Sửa Cron Review (`paams/review/tasks.py`):**
  - Dùng mốc cố định (vd `ngay_moc_cpi`, `vacant_since_date + idle_land_days`) làm `due_date` trong `scan_cpi_milestone` & `scan_idle_land` để `dedup_key` không đẻ task mới mỗi ngày.
  - Chỉ gửi `Notification Log` cho `PAAMS Leader` khi task mới tạo (hoặc đúng chu kỳ nhắc tuần).
  - Thêm `vacant_since_date` trên `PAAMS Land Parcel` thay cho `modified`.
- [ ] **Sửa Workflow & Thẩm quyền (`paams/paams_core/setup/install.py` + controllers):**
  - `PAAMS Land Lease`: `Dự thảo → Chờ duyệt ký → Hiệu lực` (do `PAAMS Leader` duyệt ký); `Hiệu lực → Chờ duyệt thanh lý → Thanh lý` (cán bộ đề xuất, `PAAMS Leader` duyệt).
  - Bổ sung Workflow duyệt cho `Asset Maintenance` (khi `paams_chi_phi_du_kien > big_plan_threshold`) và quy trình duyệt thanh lý thiết bị trên `Asset`.
  - Chặn `before_submit` trên `PAAMS Land Violation` khi `tham_quyen == "Escalate_To_Provincial_Chairman"` (không cho Chủ tịch xã tự ban hành QĐ vượt trần) và khi thửa đất đang `Origin_Unverified` / `Encroached_Pre2014`.
- [ ] **Siết chặt ràng buộc `PAAMS Land Lease`:**
  - Chặn lập/ký HĐ khi thửa không ở `Active_5Percent_Fund` + `Vacant_Clean`.
  - Đọc `MAX_LEASE_YEARS` từ `PAAMS Legal Policy` thay vì hardcode.
  - Tự sinh `rent_schedule` theo thời hạn HĐ; bắt buộc kiểm tra công nợ = 0 và có `PAAMS Lease Handover` đã submit trước khi chuyển `Thanh lý` / `Hết hạn` về `Vacant_Clean`.

### Nhóm P1 — Hoàn thiện Userflow cốt lõi & Frontend
- [ ] Bổ sung màn hình trên React Frontend (`AppRoutes.tsx` & menu) cho `PAAMS Condition Assessment`, `Asset Movement`, `PAAMS Audit Log` (và các DocType P2 cần thiết).
- [ ] Hoàn thiện code `Asset Conversion` trong `paams_land_status_change.py` (tự sinh `Asset`, gán `converted_asset`, bổ sung `on_cancel`, chặn sửa khi đang có HĐ hiệu lực).
- [ ] Sửa `paams_incident.py` sinh `Asset Maintenance Log` đột xuất và liên kết vào `bao_tri_dot_xuat`.
- [ ] Đồng bộ `paams_ngay_du_kien_moi → due_date` (hoặc bỏ field trùng) và sửa `paams_qr_code_url` trỏ đúng về route React Frontend.
- [ ] Thêm hook tự đóng `PAAMS Review Task` khi `PAAMS Inventory Campaign` chuyển `Hoan_Thanh` và đặt `han_hoan_thanh` hợp lý (cuối tháng/cuối quý).

### Nhóm P2 — Chuẩn hóa Data Model & Đồng bộ Tài liệu
- [ ] Đổi `PAAMS Land Lease.ben_thue` sang `Link → PAAMS Lessee`, bổ sung `tu_dau_gia`, `so_hop_dong`, `dien_tich_cho_thue`.
- [ ] Chuyển `PAAMS Land Auction.failed_auction_count` sang tự đếm từ DB; tự tính `gia_khoi_diem` từ `bang_gia * he_so_k * dien_tich`.
- [ ] Thống nhất đơn vị diện tích (`m²`) trên `PAAMS Land Violation`; đặt `Asset.paams_muc_xuong_cap` thành `read_only = 1` và `Asset.paams_loai` thành `reqd = 1`.
- [ ] Đồng bộ tài liệu gốc `require/README.md` với `DOC.md` về mốc thời hạn thuê tối đa (10 năm theo LĐĐ 2024).
- [ ] Bổ sung job quét công nợ tiền thuê quá hạn và mốc 60 ngày thu hồi / khắc phục bỏ hoang Đ.24.
