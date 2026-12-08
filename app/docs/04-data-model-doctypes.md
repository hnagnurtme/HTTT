# 04. Đặc tả Data Model (DocType) Hệ thống PAAMS

> Tài liệu này thiết kế đầy đủ mô hình dữ liệu (**DocType**, **Child Table**, **Single DocType**, **Custom Field trên ERPNext**, và **bảng vector `paams_chunk`**) cho app `paams` trên Frappe/ERPNext v15.  
> Quy ước: **Tất cả DocType mới đều dùng tiền tố `PAAMS `** để tránh xung đột với ERPNext lõi.

---

## 1. Tổng hợp Danh mục Data Model theo Module

| Nhóm / Module | Xây mới (DocType chuẩn / Submittable) | Child Table (`istable=1`) | Single (`issingle=1`) | Mở rộng ERPNext/Frappe (`Custom Field`) | Bảng ngoài DocType |
|---|---|---|---|---|---|
| **M1. PAAMS Land** | `PAAMS Land Parcel`, `PAAMS Land Status Change`, `PAAMS Land Origin Review` *(P2)*, `PAAMS Lessee` *(P2)*, `PAAMS Land Price Table` *(P2)*, `PAAMS Land Price K Factor` *(P2)*, `PAAMS Land Auction` *(P2)*, `PAAMS Land Lease`, `PAAMS Land Inspection` *(P2)*, `PAAMS Lease Handover` *(P2)*, `PAAMS Land Recovery` *(P2)*, `PAAMS Land Violation` *(P2)* | `PAAMS Rent Schedule`, `PAAMS Auction Bidder` *(P2)* | — | — | — |
| **M2. PAAMS Public Asset** | `PAAMS Condition Assessment`, `PAAMS Incident` *(MR)* | — | — | `Asset`, `Asset Maintenance`, `Asset Maintenance Log`, `Asset Movement Item` | — |
| **M3. PAAMS Review & Audit** | `PAAMS Review Task`, `PAAMS Inventory Campaign` | `PAAMS Inventory Item` | — | — | — |
| **M4. PAAMS AI Agent** | `PAAMS AI Digest` | `PAAMS AI Digest Item` | — | — | `paams_chunk` *(MR — PostgreSQL + pgvector)* |
| **M5. PAAMS Core & Governance** | `PAAMS Document`, `PAAMS Legal Policy` *(P2 — nhiều bản ghi theo hiệu lực)* | `PAAMS Document Link` | `PAAMS Settings` | `Location`, `File` | Trigger Audit trên PostgreSQL |

> **Lưu ý về `PAAMS Legal Policy`:** Để hỗ trợ `Legal Rule Versioning` (mốc `01/03/2027`, `01/07/2027`), `PAAMS Legal Policy` là **DocType chuẩn (nhiều bản ghi)** chứ không phải Single, mỗi bản ghi có `policy_code`, `value`, `legal_ref`, `effective_from`, `effective_to`.

---

## 2. Sơ đồ Quan hệ Dữ liệu (ER Diagrams)

> Ghi chú Frappe `[DOC]`: `Link` là con trỏ cấp ứng dụng (Frappe không tạo `FOREIGN KEY` ở DB). `Table` lưu con qua cột `parent`, `parentfield`, `parenttype`. `Dynamic Link` gồm 2 cột: cột tên DocType đích và cột ID bản ghi đích.

### 2.1. Sơ đồ ER — Module 1: Quỹ đất công ích 5% (`PAAMS Land`)

```mermaid
erDiagram
    Location ||--o{ LandParcel : "dia_ban (Link)"
    LandParcel ||--o{ LandStatusChange : "thua_dat (Link)"
    LandParcel ||--o{ LandOriginReview : "thua_dat (Link)"
    LandParcel ||--o{ LandAuction : "thua_dat (Link)"
    LandParcel ||--o{ LandLease : "thua_dat (Link)"
    LandParcel ||--o{ LandRecovery : "thua_dat (Link)"
    LandParcel ||--o{ LandViolation : "thua_dat (Link)"
    LandPriceTable ||--o{ LandAuction : "bang_gia (Link)"
    LandPriceKFactor ||--o{ LandAuction : "he_so_k (Link)"
    LandAuction ||--|{ AuctionBidder : "bidders (Table)"
    Lessee ||--o{ AuctionBidder : "lessee (Link)"
    LandAuction |o--o| LandLease : "tu_dau_gia (Link)"
    Lessee ||--o{ LandLease : "ben_thue (Link)"
    LandLease |o--o| LandLease : "hop_dong_truoc (Link)"
    LandLease ||--|{ RentSchedule : "rent_schedule (Table)"
    LandLease ||--o{ LandInspection : "hop_dong (Link)"
    LandLease ||--o| LeaseHandover : "hop_dong (Link)"
    LandParcel ||--o| Asset : "Asset Conversion"

    LandParcel {
        string to_ban_do
        string so_thua
        string unit_type
        boolean is_rice_land
        string legal_status
        string physical_status
    }
    LandLease {
        date ngay_bat_dau
        date ngay_het_han
        int lease_term_years
        string payment_mode
        string workflow_state
    }
```
*Hình 4.1. Sơ đồ ER Module 1 (`PAAMS Land`) và cầu nối `Asset Conversion` sang `Asset`.*  
*Nguồn: Thiết kế tổng hợp từ [docs/paams/11-doctype.md](../../docs/paams/11-doctype.md) và [docs/paams/DOC.md](../../docs/paams/DOC.md).*

### 2.2. Sơ đồ ER — Module 2, 3, 4, 5 (`Asset`, `Review`, `AI`, `Core`)

```mermaid
erDiagram
    Location ||--o{ Asset : "location (Link)"
    Asset ||--o{ ConditionAssessment : "asset (Link)"
    Asset ||--o{ Incident : "asset (Link)"
    Asset ||--o{ AssetMovement : "items (Table)"
    Asset ||--o{ AssetMaintenance : "asset (Link)"
    AssetMaintenance ||--o{ AssetMaintenanceLog : "asset_maintenance (Link)"
    Incident |o--o| AssetMaintenanceLog : "bao_tri_dot_xuat (Link)"
    LandLease ||--o{ ReviewTask : "reference (Dynamic Link)"
    AssetMaintenanceLog ||--o{ ReviewTask : "reference (Dynamic Link)"
    InventoryCampaign ||--|{ InventoryItem : "inventory_items (Table)"
    InventoryCampaign }o--|| Location : "dia_ban (Link)"
    InventoryItem }o--|| LandParcel : "tai_san (Dynamic Link)"
    InventoryItem }o--|| Asset : "tai_san (Dynamic Link)"
    AIDigest ||--|{ AIDigestItem : "items (Table)"
    AIDigestItem }o--|| ReviewTask : "review_task (Link)"
    PAAMSDocument ||--|{ DocumentLink : "lien_ket (Table)"
    DocumentLink }o--|| LandParcel : "ho_so (Dynamic Link)"
    DocumentLink }o--|| LandLease : "ho_so (Dynamic Link)"
    DocumentLink }o--|| Asset : "ho_so (Dynamic Link)"

    ReviewTask {
        string reference_doctype
        string reference_name
        string level
        date due_date
        string dedup_key UK
        string status
    }
    AIDigest {
        string nguoi_nhan
        string source
        string prompt_version
        string model
    }
```
*Hình 4.2. Sơ đồ ER Module 2 (`PAAMS Public Asset`), Module 3 (`Review`), Module 4 (`AI`) và Module 5 (`Document`).*  
*Nguồn: Thiết kế từ [docs/paams/11-doctype.md](../../docs/paams/11-doctype.md) và [docs/paams/08-ke-hoach-trien-khai.md](../../docs/paams/08-ke-hoach-trien-khai.md).*

---

## 3. Đặc tả Chi tiết từng DocType Mới (Build)

> Quy ước quyền viết tắt: `R` Đọc · `W` Ghi · `C` Tạo · `S` Submit · `X` Hủy/Xóa.  
> Cột **PII** đánh dấu các trường dữ liệu cá nhân bắt buộc che tại **AI Gateway** trước khi gửi LLM ngoài (theo Luật BVDLCN 2025 / NĐ 356/2025).

### 3.1. Module 1 — `PAAMS Land` (`dat_cong_ich`)

| # | Tên DocType | Loại & Naming | Các Field cốt lõi | Ràng buộc & Hook (`BR-Lxx`) | Phạm vi |
|---|---|---|---|---|---|
| 1 | **`PAAMS Land Parcel`** | Standard · `track_changes=1`<br>`format:THUA-{#####}` | `to_ban_do` (Data), `so_thua` (Data), `dia_ban` (Link `Location`, reqd), `unit_type` (Select: `Xa`/`Phuong`/`DacKhuDoThi`), `dien_tich` (Float, m²), `dien_tich_con_lai` (Float), `loai_dat` (Select: Đất trồng lúa/Đất NN khác/Đất nuôi thủy sản), `is_rice_land` (Check), `allow_red_book` (Check, default `0`, read-only), `legal_status` (Select: `Active_5Percent_Fund`/`Origin_Unverified`/`Converted_Public_Facility`), `physical_status` (Select: `Vacant_Clean`/`Leased`/`Encroached_Pre2014`/`Encroached_Post2014`/`Expired_Unreturned`), `geolocation` (Geolocation), `converted_asset` (Link `Asset`, read-only) | • Unique tổ hợp (`to_ban_do`, `so_thua`, `dia_ban`) qua DB index / `validate`<br>• **BR-L01:** Khóa cứng `allow_red_book = 0` khi `legal_status = Active_5Percent_Fund` hoặc `physical_status = Leased`<br>• `physical_status` chỉ đổi qua `Land Status Change` hoặc hook HĐ (read-only trên form) | `P1` |
| 2 | **`PAAMS Land Status Change`** | Submittable · `track_changes=1`<br>`BD-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`, reqd), `dia_ban` (Link `Location`, fetch), `ngay_bien_dong` (Date, reqd), `hien_trang_cu` (Data, read-only), `hien_trang_moi` (Select, reqd), `dien_tich_chuyen_doi` (Float, nếu chuyển công ích), `ly_do` (Small Text, reqd), `bien_ban` (Attach) | • `on_submit`: cập nhật `physical_status`, giảm `dien_tich_con_lai` (và cập nhật `legal_status` nếu chuyển hết sang công ích) trên `PAAMS Land Parcel`<br>• Nếu chuyển mục đích công ích (**BR-L13**): gọi hàm `Asset Conversion` sinh bản ghi `Asset` bên Module 2 và liên kết `converted_asset` | `P1` |
| 3 | **`PAAMS Land Origin Review`** | Submittable · Workflow<br>`XM-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`), `dia_ban` (Link `Location`), `nguoi_su_dung` (Link `PAAMS Lessee`), `moc_su_dung_tu` (Date), `is_pre_2014` (Check: trước `01/07/2014`), `ho_so_lich_su` (Small Text), `tai_lieu_kem` (Attach), `ket_luan` (Select: `Du_DK_Cap_So_Giam_Quy`/`Thuoc_Quy_5_Chuyen_Xu_Phat`/`Tiep_Tuc_Theo_Doi`), `ly_do_ket_luan` (Text) | • **BR-L01:** Tự động mở khi phát hiện `Encroached_Pre2014` hoặc `Origin_Unverified` — cấm chuyển thẳng sang cưỡng chế.<br>• `Du_DK_Cap_So_Giam_Quy` → giảm quỹ 5%; `Thuoc_Quy_5_Chuyen_Xu_Phat` → tạo nháp `PAAMS Land Violation` | `P2` |
| 4 | **`PAAMS Lessee`** | Standard · `track_changes=1`<br>`NT-.YYYY.-.#####` | `ho_ten` (Data, **PII**), `cccd` (Data, unique, **PII**, `permlevel=1`), `sdt` (Data, **PII**), `dia_chi_thuong_tru` (Data, **PII**), `dia_ban` (Link `Location`), `is_local_individual` (Check, reqd), `spouse_cccd` (Data, **PII** — nhận diện vợ/chồng chung QSDĐ), `is_auction_banned` (Check), `ban_until_date` (Date), `ban_reason` (Small Text) | • **BR-L03:** Kiểm tra `is_local_individual = 1` khi tham gia đấu giá/ký HĐ thuê đất 5%<br>• **BR-L08:** Tự động gắn cờ cấm ĐG (6 tháng – 5 năm) khi bỏ cọc<br>• **BR-L15:** Dùng `spouse_cccd` để gom vợ chồng chung QSDĐ = 1 cá nhân khi xử phạt | `P2` *(P1 có thể nhập trực tiếp trên Lease rồi chuẩn hóa sang Link)* |
| 5 | **`PAAMS Land Price Table`** | Standard<br>`BG-.YYYY.-.{#####}` | `tinh_thanh` (Data), `khu_vuc_vi_tri` (Data), `loai_dat` (Select), `don_gia_m2` (Currency), `effective_from` (Date, mặc định `01/01/2026`), `effective_to` (Date), `so_quyet_dinh` (Data) | • **BR-L05:** Bảng giá đất của HĐND tỉnh tách riêng hoàn toàn khỏi Hệ số K | `P2` |
| 6 | **`PAAMS Land Price K Factor`** | Standard<br>`HSK-.YYYY.-.{####}` | `nam_ap_dung` (Int), `dia_ban` (Link `Location`), `loai_dat` (Select), `he_so_k` (Float), `effective_from` (Date), `effective_to` (Date), `so_quyet_dinh` (Data) | • **BR-L05:** Hệ số K ban hành định kỳ hằng năm từ 01/01 bởi UBND tỉnh | `P2` |
| 7 | **`PAAMS Land Auction`** | Submittable · Workflow<br>`DG-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`, reqd), `dia_ban` (Link `Location`, fetch), `bang_gia` (Link), `he_so_k` (Link), `gia_khoi_diem` (Currency), `thoi_han_thue_nam` (Int, `<= 10`), `hinh_thuc_to_chuc` (Select: `To_Chuc_Dau_Gia`/`Hoi_Dong_Cap_Xa`), `chi_phi_dau_gia` (Currency), `ty_le_dat_truoc` (Percent, `5–20%`), `so_nguoi_hop_le` (Int), `failed_auction_count` (Int), `ket_qua_phien` (Select: `Thanh_Cong`/`Khong_Thanh`/`Bo_Coc`), `nguoi_trung_dau_gia` (Link `PAAMS Lessee`), `gia_trung` (Currency), `tien_dat_coc` (Currency), `open_12m_window` (Check), `bidders` (Table `PAAMS Auction Bidder`) | • **BR-L04, L06:** `chi_phi_dau_gia <= 0.10 * gia_khoi_diem`; `ty_le_dat_truoc` trong `5–20%`; Chủ tịch xã duyệt Phương án & KQ<br>• **BR-L07:** `so_nguoi_hop_le < 2` → bắt buộc `Khong_Thanh`, tăng `failed_auction_count`; `>= 2` lần → bật `open_12m_window`<br>• **BR-L08:** Chọn `Bo_Coc` → hủy QĐ công nhận KQ, tịch thu cọc NSNN, gắn cờ cấm ĐG lên `PAAMS Lessee` | `P2` |
| 8 | **`PAAMS Auction Bidder`** | Child Table (`istable=1`) | `lessee` (Link `PAAMS Lessee`), `ho_ten` (Data, fetch, **PII**), `da_nop_dat_truoc` (Check), `so_tien_dat_truoc` (Currency), `du_dieu_kien` (Check), `gia_tra_cao_nhat` (Currency) | • Chặn thêm người đang `is_auction_banned = 1` | `P2` |
| 9 | **`PAAMS Land Lease`** | Submittable · Workflow · `track_changes=1`<br>`HD-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`, reqd), `dia_ban` (Link `Location`, fetch), `tu_dau_gia` (Link `PAAMS Land Auction`), `ben_thue` (Link `PAAMS Lessee`, hoặc Data trong P1, **PII**), `cccd_ben_thue` (Data, **PII**, `permlevel=1`), `muc_dich_su_dung` (Select: `San_Xuat_NN`/`Nuoi_Trong_TS`), `payment_mode` (Select, khóa `Annual`), `ngay_bat_dau` (Date, reqd), `ngay_het_han` (Date, reqd), `lease_term_years` (Float, read-only), `gia_thue_nam` (Currency, reqd), `gia_thue_chu_ky_2` (Currency, `allow_on_submit=1`), `so_phu_luc_cpi` (Data, `allow_on_submit=1`), `cpi_review_month_57_done` (Check, `allow_on_submit=1`), `hop_dong_truoc` (Link `PAAMS Land Lease`), `ly_do_ket_thuc` (Select: `Het_Han`/`Tra_Dat_Som_D82`/`Qua_Doi_Mat_NLHV`/`Thu_Hoi`/`Vi_Pham`, `allow_on_submit=1`), `ly_do_thanh_ly` (Small Text, `allow_on_submit=1`), `bien_ban_thanh_ly` (Attach, `allow_on_submit=1`), `rent_schedule` (Table `PAAMS Rent Schedule`, `allow_on_submit=1` `[CẦN KIỂM]`) | • **BR-L02:** `lease_term_years <= 10`; `payment_mode == "Annual"`<br>• **BR-L03:** Bên thuê phải là cá nhân địa phương, mục đích NN/thủy sản<br>• **BR-L10:** Sang năm thứ 6 cập nhật giá chu kỳ 2 qua `so_phu_luc_cpi` (lưu `track_changes`)<br>• **BR-L11:** Một thửa chỉ 1 HĐ hiệu lực (`workflow_state = "Hiệu lực"`); không tự gia hạn; chỉ cho Thanh lý/Hết hạn khi tổng nợ `PAAMS Rent Schedule = 0` (trừ miễn/giảm) VÀ có `PAAMS Lease Handover`<br>• Hook `on_update_after_submit`: cập nhật `physical_status` thửa & tự đóng `PAAMS Review Task` | `P1` *(core)* + `P2` *(CPI, Đ.82, Link ĐG)* |
| 10 | **`PAAMS Rent Schedule`** | Child Table (`istable=1`) | `ky_thu` (Data, vd `2026`), `han_nop` (Date), `so_tien_phai_nop` (Currency), `trang_thai` (Select: `Chua_Nop`/`Da_Nop`/`Mien_Giam`/`Qua_Han`), `so_bien_lai_nsnn` (Data, `allow_on_submit=1`), `ngay_nop` (Date, `allow_on_submit=1`), `tien_cham_nop` (Currency, `allow_on_submit=1`), `rent_exemption_decision_id` (Data, `allow_on_submit=1`) | • **BR-L09:** Chặn chuyển `Da_Nop` nếu thiếu `so_bien_lai_nsnn` (trừ khi chọn `Mien_Giam` kèm `rent_exemption_decision_id`) | `P1` *(cơ bản)* + `P2` *(biên lai, miễn giảm, chậm nộp)* |
| 11 | **`PAAMS Land Inspection`** | Standard · `track_changes=1`<br>`KT-.YYYY.-.####` | `hop_dong` (Link `PAAMS Land Lease`), `thua_dat` (Link `PAAMS Land Parcel`, reqd), `dia_ban` (Link `Location`, fetch), `ngay_kiem_tra` (Date, reqd), `is_rice_land` (Check, fetch), `da_dang_ky_chuyen_doi` (Check), `ty_le_ha_mat_bang` (Percent), `do_sau_cm` (Float), `anh_thuy_loi_lien_ke` (Check), `phat_hien_vi_pham` (Select: `Khong`/`Lan_Chiem`/`Sai_Muc_Dich`/`Cho_Thue_Lai`/`Bo_Hoang`), `anh_hien_trang` (Attach Image), `ghi_chu` (Small Text) | • **BR-L12:** Nếu `is_rice_land = 1`, cảnh báo/kiểm tra `ty_le_ha_mat_bang <= 20%` và `do_sau_cm <= 120` (`59/VBHN-BNNMT`)<br>• Có nút tạo nhanh `PAAMS Land Violation` nếu `phat_hien_vi_pham != "Khong"` | `P2` |
| 12 | **`PAAMS Lease Handover`** | Submittable<br>`BG-.YYYY.-.####` | `hop_dong` (Link `PAAMS Land Lease`, reqd), `thua_dat` (Link `PAAMS Land Parcel`, fetch), `loai_ban_giao` (Select: `Giao_Dat_Moi`/`Thu_Hoi_Mat_Bang_Sach`), `ngay_ban_giao` (Date, reqd), `tinh_trang_mat_bang` (Small Text), `da_ky_2_ben` (Check, reqd), `bien_ban_scan` (Attach, reqd) | • **BR-L11:** Bắt buộc tồn tại bản ghi `Thu_Hoi_Mat_Bang_Sach` đã submit trước khi đóng/thanh lý `PAAMS Land Lease` | `P2` |
| 13 | **`PAAMS Land Recovery`** | Submittable · Workflow<br>`TH-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`, reqd), `hop_dong` (Link `PAAMS Land Lease`), `dia_ban` (Link `Location`, fetch), `ngay_thong_bao` (Date, reqd), `ngay_du_kien_thu_hoi` (Date, reqd), `land_compensation` (Currency, khóa `= 0`), `calc_mode` (Select: `Has_Vouchers`/`No_Vouchers_Provincial_Rate`), `p1_san_lap`..`p4_khac` (Currency), `gia_tri_quy_doi_thi_truong` (Currency), `dinh_muc_tinh_ap_dung` (Currency — chế độ `No_Vouchers`), `ngay_dau_tu` (Date), `t1_days` (Int), `t2_remaining_days` (Int), `chi_phi_dau_tu_con_lai` (Currency), `hoan_tra_tien_thue_tra_truoc` (Currency), `boi_thuong_cay_trong_vat_nuoi` (Currency), `tong_chi_tra` (Currency), `quyet_dinh_thu_hoi` (Attach) | • **BR-L14:** `ngay_du_kien_thu_hoi - ngay_thong_bao >= 60 ngày`; khóa `land_compensation = 0`; tính $P = \frac{P_1+P_2+P_3+P_4}{T_1} \times T_2$ (theo giá quy đổi thị trường, $T_1$ tính từ `max(ngay_dau_tu, ngay_bat_dau_hd)` đến `ngay_het_han_hd`); hoặc theo `dinh_muc_tinh_ap_dung` khi không có chứng từ | `P2` |
| 14 | **`PAAMS Land Violation`** | Submittable · Workflow<br>`VP-.YYYY.-.####` | `thua_dat` (Link `PAAMS Land Parcel`, reqd), `dia_ban` (Link `Location`, fetch), `unit_type` (Select, fetch), `nhom_vi_pham` (Select: `Lan_Chiem_D13`/`Sai_Muc_Dich_D8_10`/`Cho_Thue_Lai_D18`/`Bo_Hoang_D24`), `loai_chu_the` (Select: `Ca_Nhan`/`Vo_Chong_Chung_QSDD`/`To_Chuc`), `doi_tuong` (Link `PAAMS Lessee`), `dien_tich_vi_pham_ha` (Float), `so_thang_bo_hoang` (Int), `is_force_majeure` (Check), `ngay_bat_dau_60_ngay_khac_phuc` (Date), `ngay_het_han_60_ngay` (Date, read-only), `da_chuyen_thu_hoi_d81` (Check), `muc_phat_co_ban` (Currency), `he_so_dia_ban` (Int, `1` hoặc `2`), `muc_phat_de_xuat` (Currency), `so_loi_bat_hop_phap` (Currency), `khau_tru_da_nop_nsnn` (Currency), `tham_quyen` (Select: `Chu_Tich_Cap_Xa`/`Escalate_To_Provincial_Chairman`), `bien_ban_vphc` (Attach) | • **BR-L15:** Gom `Vo_Chong_Chung_QSDD` tính như 1 cá nhân; tự đặt `he_so_dia_ban = 2` **CHỈ** khi `unit_type != 'Xa'` VÀ `nhom_vi_pham` thuộc `Lan_Chiem_D13` hoặc `Sai_Muc_Dich_D8_10` (Đ.18 và Đ.24 luôn `= 1`); nếu vượt `250tr` (cá nhân) / `500tr` (tổ chức) → khóa duyệt cấp xã và đặt `Escalate_To_Provincial_Chairman`<br>• **BR-L16:** `is_force_majeure = 1` → miễn phạt & chặn thu hồi; `Bo_Hoang_D24` bắt buộc qua `ngay_het_han_60_ngay` không khắc phục mới cho bật `da_chuyen_thu_hoi_d81` | `P2` |

### 3.2. Module 2 — `PAAMS Public Asset` (`tai_san`)

#### A. DocType Mới

| # | Tên DocType | Loại & Naming | Các Field cốt lõi | Ràng buộc & Hook | Phạm vi |
|---|---|---|---|---|---|
| 15 | **`PAAMS Condition Assessment`** | Standard · `track_changes=1`<br>`DGCS-.YYYY.-.####` | `asset` (Link `Asset`, reqd), `location` (Link `Location`, fetch), `ngay_danh_gia` (Date, reqd), `muc_xuong_cap` (Select: `Tot`/`Xuong_Cap_Nhe`/`Xuong_Cap_Nghiem_Trong`), `nguoi_danh_gia` (Link `User`), `anh_hien_trang` (Attach Image), `ghi_chu` (Small Text) | • `on_update`/`after_insert`: cập nhật `muc_xuong_cap` lên `Asset`<br>• Nếu `Xuong_Cap_Nghiem_Trong` và `Asset` chưa có `Asset Maintenance` đang mở → tạo `Notification Log` gợi ý lập kế hoạch bảo trì (`D2.1.3`) | `P1` |
| 16 | **`PAAMS Incident`** | Standard · `track_changes=1`<br>`SC-.YYYY.-.####` | `asset` (Link `Asset`, reqd), `location` (Link `Location`, fetch), `ngay_bao` (Datetime), `nguoi_bao` (Link `User`), `mo_ta` (Small Text, reqd), `anh_su_co` (Attach Image), `muc_khan` (Select: `Thap`/`Trung_Binh`/`Cao`), `ket_luan` (Select: `Cho_Xac_Minh`/`Can_Sua`/`Khong_Can_Sua`/`Trung_Lap`), `bao_tri_dot_xuat` (Link `Asset Maintenance Log`) | • Khi chuyển `Can_Sua` → tự sinh 1 `Asset Maintenance Log` đột xuất để chạy chung luồng bảo trì (`D2.5.3`) và cập nhật mức xuống cấp nếu nghiêm trọng | `MR` |

#### B. Mở rộng DocType Có sẵn của ERPNext (`Custom Field`)

| DocType ERPNext gốc | Custom Fields thêm vào (export via `fixtures`) | Mục đích & Validation | Phạm vi |
|---|---|---|---|
| **`Asset`** | `paams_loai` (Select: `Cong_trinh`/`Thiet_bi`, reqd)<br>`loai_cong_trinh` (Select: Nhà văn hóa/Trạm y tế/Trường học/Khác — `depends_on` Công trình)<br>`dien_tich_san` (Float), `so_phong` (Int), `nam_su_dung` (Int)<br>`muc_xuong_cap` (Select: Tốt/Nhẹ/Nghiêm trọng, read-only, **`allow_on_submit=1`**)<br>`source_land_parcel` (Link `PAAMS Land Parcel`, từ `Asset Conversion`)<br>`serial_no` (Data, unique — `depends_on` Thiết bị)<br>`tinh_trang_su_dung` (Select: Đang sử dụng/Hư hỏng/Chờ thanh lý/Đã thanh lý, **`allow_on_submit=1`**)<br>`qr_code_url` (Data, read-only, `allow_on_submit=1`) | • Tắt khấu hao (`calculate_depreciation = 0`); cấu hình `Item` mẫu cho từng `Asset Category`<br>• `Asset` là submittable nên các trường biến đổi sau tiếp nhận (`muc_xuong_cap`, `tinh_trang_su_dung`, `qr_code_url`) phải bật `allow_on_submit=1`<br>• Tận dụng `Asset Category`, `Location`, `custodian`, `department`, `is_existing_asset`, `Scrap Asset` có sẵn<br>• Hook `validate`: chặn trùng `serial_no` | `P1` |
| **`Asset Maintenance`** | `chi_phi_du_kien` (Currency)<br>`workflow_state` (Link `Workflow State`, do Workflow tạo) | • Workflow duyệt kế hoạch lớn khi `chi_phi_du_kien > PAAMS Settings.big_plan_threshold` (`D2.3.2`) | `P1` |
| **`Asset Maintenance Log`** | `chi_phi` (Currency)<br>`ly_do_doi_huy` (Small Text, `allow_on_submit=1` hoặc bắt buộc trước khi hủy/dời)<br>`ngay_du_kien_moi` (Date)<br>`bien_ban_nghiem_thu` (Attach) | • Hook `validate`: bắt buộc nhập `ly_do_doi_huy` khi dời `due_date` hoặc chuyển `Cancelled` (`D2.3.4`)<br>• Hook `on_submit`/`on_cancel`: tự đóng `PAAMS Review Task` tương ứng (`D2.4.5`) | `P1` |
| **`Asset Movement Item`** | `from_department` (Link `Department`), `to_department` (Link `Department`) | • Bổ sung phòng ban cho phiếu điều chuyển vì ERPNext v15 chỉ có `from_employee`/`to_employee` trên item `[DOC]` | `P1` |

### 3.3. Module 3, 4, 5 — `Review & Audit`, `AI Agent` & `Core & Governance`

| # | Tên DocType | Loại & Naming | Các Field cốt lõi | Ràng buộc & Vai trò | Phạm vi |
|---|---|---|---|---|---|
| 17 | **`PAAMS Review Task`** | Standard · `track_changes=1`<br>`RT-.YYYY.-.#####` | `task_type` (Select: `Lease_Expiry`/`CPI_Milestone`/`Idle_Land`/`Maintenance_Due`/`Periodic_Inventory`/`Compliance_Notice`), `reference_doctype` (Link `DocType`, reqd), `reference_name` (Dynamic Link, reqd), `dia_ban` (Link `Location`), `level` (Select: `Thong_Bao`/`Canh_Bao`/`Khan_Cap`/`Qua_Han`/`Sap_Den_Han`/`Tre_Han`), `due_date` (Date, reqd), `status` (Select: `Mo`/`Dang_Xu_Ly`/`Da_Xong`/`Bo_Qua`), `outcome` (Select: `Chuan_Bi_Thanh_Ly`/`Chuan_Bi_Dau_Gia`/`Da_Thu_Hoi`/`De_Xuat_Cho_Thue_Tiep`/`Da_Kiem_Tra`), `skip_reason` (Small Text), `assigned_to` (Link `User`), `escalated_to_leader` (Check), `dedup_key` (Data, **unique**, read-only) | • `dedup_key = "{reference_doctype}|{reference_name}|{level}|{due_date}"` chặn sinh trùng kể cả chạy song song<br>• `validate`: bắt buộc `outcome` khi chuyển `Da_Xong` (đối với D1.4.5) và bắt buộc `skip_reason` khi chuyển `Bo_Qua` (`D3.3.4`) | `P1` |
| 18 | **`PAAMS Inventory Campaign`** | Standard · `track_changes=1`<br>`format:KK-{dia_ban}-{ky}` | `ky` (Data, vd `2026-Q4` hoặc `2026`), `loai_ky` (Select: `Quy`/`Nam`), `dia_ban` (Link `Location`, reqd), `ngay_lap` (Date, reqd), `trang_thai` (Select: `Dang_Ra_Soat`/`Hoan_Thanh`), `ty_le_hoan_thanh` (Percent, read-only), `so_sai_lech` (Int, read-only), `inventory_items` (Table `PAAMS Inventory Item`) | • Unique (`dia_ban`, `ky`) — mỗi kỳ một đợt cho mỗi địa bàn (`D3.1.2`)<br>• Job `open_periodic_campaign` tự gom toàn bộ `PAAMS Land Parcel` + `Asset` của địa bàn vào `inventory_items` | `P1` |
| 19 | **`PAAMS Inventory Item`** | Child Table (`istable=1`) | `loai_tai_san` (Link `DocType`: `PAAMS Land Parcel` hoặc `Asset`), `tai_san` (Dynamic Link), `ten_hien_thi` (Data), `ket_qua` (Select: `Chua_Kiem`/`Khop`/`Sai_Lech`/`Khong_Tim_Thay`), `qr_confirmed` (Check), `ghi_chu` (Small Text), `nguoi_xac_nhan` (Link `User`), `thoi_gian_xac_nhan` (Datetime) | • Tự động tính `ty_le_hoan_thanh` và `so_sai_lech` lên `PAAMS Inventory Campaign` | `P1` |
| 20 | **`PAAMS AI Digest`** | Standard<br>`AI-.YYYY.-.#####` | `nguoi_nhan` (Link `User`, reqd), `ngay_gui` (Date, reqd), `source` (Select: `AI`/`Template`), `model` (Data), `prompt_version` (Data), `latency_ms` (Int), `noi_dung` (Text Editor), `gateway_request_id` (Data), `error_log` (Small Text), `items` (Table `PAAMS AI Digest Item`) | • Chỉ Role `PAAMS AI` có quyền `Create`; user thường chỉ `Read` bản nhắc của mình (`D3.2`) | `P1` |
| 21 | **`PAAMS AI Digest Item`** | Child Table (`istable=1`) | `review_task` (Link `PAAMS Review Task`), `priority_score` (Float), `vi_sao_gap` (Small Text), `nen_lam` (Small Text) | • Đảm bảo chỉ tham chiếu `review_task` có thật trong DB (chống LLM bịa ID) | `P1` |
| 22 | **`PAAMS Document`** | Standard · `track_changes=1`<br>`TL-.YYYY.-.####` | `loai_tai_lieu` (Select: `Quyet_Dinh`/`Hop_Dong`/`Bien_Ban`/`Anh_Hien_Truong`/`Phuong_An`/`Bao_Cao`), `so_hieu` (Data), `ngay_ban_hanh` (Date), `dia_ban` (Link `Location`), `file` (Attach, bắt buộc `is_private=1`), `sha256` (Data, read-only), `integrity_status` (Select: `Hop_Le`/`Sai_Lech`/`Thieu_File`), `lien_ket` (Table `PAAMS Document Link`) | • `on_update`: tính và lưu `sha256`; job tuần đối soát lại SHA-256 của tệp thực trên Object Storage (`D3.4.3`) | `P1` *(cơ bản)* + `P2` *(job SHA-256 + S3)* |
| 23 | **`PAAMS Document Link`** | Child Table (`istable=1`) | `loai_ho_so` (Link `DocType`), `ho_so` (Dynamic Link) | • Cho phép 1 biên bản/quyết định gắn đồng thời Thửa đất, Hợp đồng, Công trình, Đợt bảo trì (`D3.4.2`) | `P1` |
| 24 | **`PAAMS Settings`** | Single (`issingle=1`) | `lease_notice_days` (`90`), `lease_warning_days` (`60`), `lease_urgent_days` (`30`), `idle_land_days` (`90`), `cpi_remind_month` (`57`), `maintenance_due_days` (`15`), `campaign_period` (`Quy`/`Nam`), `campaign_day` (`15`), `big_plan_threshold` (Currency), `ai_timeout_s` (`15`), `ai_model_name` (Data), `ai_gateway_url` (Data) | • Quản trị tham số vận hành không cần sửa code hay deploy lại (`D3.6.4`) | `P1` |
| 25 | **`PAAMS Legal Policy`** | Standard · `track_changes=1`<br>`POL-{policy_code}-{YYYY}` | `policy_code` (Data, reqd — vd `MAX_LEASE_YEARS`, `CPI_CYCLE_YEARS`, `MAX_AUCTION_FEE_PCT`, `DEPOSIT_MIN_PCT`, `DEPOSIT_MAX_PCT`, `RECOVERY_NOTICE_DAYS`, `ABANDON_FIX_DAYS`, `COMMUNE_FINE_CAP_IND`, `RICE_MAX_LOWER_PCT`, `RICE_MAX_DEPTH_CM`), `value` (Data, reqd), `data_type` (Select: `Int`/`Float`/`Boolean`/`String`), `legal_ref` (Data, vd `Đ.179 K.3 LĐĐ 31/2024`), `effective_from` (Date, reqd), `effective_to` (Date), `is_active` (Check) | • **Legal Rule Versioning (`DOC.md 4.1`):** Helper `paams.policy.get_value(code, date=today)` truy vấn đúng quy định đang có hiệu lực, sẵn sàng mốc `01/03/2027` & `01/07/2027` | `P2` |

### 3.4. Bảng ngoài DocType cho RAG (Mở rộng — `D3.7`)

- **Bảng `paams_chunk` (PostgreSQL 16 + `pgvector`):** Tạo qua `patches.txt` / hook `after_migrate` (vì Frappe v15 không có fieldtype `Vector` `[CẦN KIỂM]`).
- **Cột tối thiểu:** `id`, `source_doctype`, `source_name`, `page` (int), `content` (text), `content_hash` (text), `model_version` (text), `location` (text — để pre-filter địa bàn), `embedding vector(1024)` + chỉ mục **HNSW** (`vector_cosine_ops`).
- **Ràng buộc bảo mật:** Mọi kết quả truy hồi từ `paams_chunk` bắt buộc lọc theo `location` và kiểm tra lại bằng `frappe.has_permission(source_doctype, "read", source_name)` trước khi đưa vào prompt LLM.

---

## 4. Vòng đời Trạng thái (`stateDiagram-v2`) của 2 Chứng từ Trọng yếu

### 4.1. Vòng đời `PAAMS Land Lease` (Hợp đồng thuê đất 5%)

```mermaid
stateDiagram-v2
    [*] --> DuThao
    DuThao: "Dự thảo (docstatus 0)"
    HieuLuc: "Hiệu lực (docstatus 1)"
    HetHan: "Hết hạn (docstatus 1)"
    ThanhLy: "Thanh lý (docstatus 1)"
    LuuTru: "Lưu trữ (docstatus 1)"
    HuyDuThao: "Hủy dự thảo (docstatus 0)"

    DuThao --> HieuLuc: "Land Officer: Ký & kích hoạt (Submit)"
    DuThao --> HuyDuThao: "Land Officer: Đóng/Xóa dự thảo nhầm"
    HieuLuc --> HetHan: "Land Officer: Hết hạn + Biên bản bàn giao"
    HieuLuc --> ThanhLy: "Leader duyệt: Thanh lý sớm / Đ.82 / Thu hồi"
    HetHan --> LuuTru: "Land Officer: Lưu trữ"
    ThanhLy --> LuuTru: "Land Officer: Lưu trữ"
    LuuTru --> [*]
    HuyDuThao --> [*]
```
*Hình 4.3. Vòng đời `PAAMS Land Lease` (`docstatus` + `Workflow`). Các mốc 90/60/30 là `PAAMS Review Task`, không phải trạng thái hợp đồng; bản nháp (`docstatus 0`) không chuyển sang `docstatus 2` trong Frappe mà đóng/xóa ở `docstatus 0`.*  
*Nguồn: Cập nhật từ [docs/paams/11-doctype.md](../../docs/paams/11-doctype.md) và [docs/paams/DOC.md](../../docs/paams/DOC.md).*

### 4.2. Vòng đời Thẩm quyền `PAAMS Land Violation` (Xử phạt VPHC — `QT7`)

```mermaid
stateDiagram-v2
    [*] --> LapBienBan
    LapBienBan: "Lập biên bản (docstatus 0)"
    TienKiem: "Tiền kiểm AI 6 chốt (docstatus 0)"
    ChoDuyetXa: "Chờ Chủ tịch Xã/Phường duyệt (docstatus 0)"
    ChuyenCapTinh: "Escalate_To_Provincial_Chairman (docstatus 1)"
    DaRaQuyetDinh: "Đã ban hành QĐ xử phạt (docstatus 1)"
    MienPhat: "Miễn phạt Bất khả kháng (docstatus 1)"
    ThuHoiDoViPham: "Thu hồi đất do vi phạm K.7 Đ.81 (docstatus 1)"
    HoanThanh: "Đã chấp hành / Thu hồi mặt bằng (docstatus 1)"

    LapBienBan --> TienKiem: "Land Officer: Trình duyệt"
    TienKiem --> MienPhat: "is_force_majeure = True (K.9 Đ.81)"
    TienKiem --> ChoDuyetXa: "Mức phạt ≤ 250tr (CN) / 500tr (TC)"
    TienKiem --> ChuyenCapTinh: "Vượt trần 250tr/500tr (Phường ×2)"
    ChoDuyetXa --> DaRaQuyetDinh: "Leader: Ký quyết định"
    DaRaQuyetDinh --> HoanThanh: "Nộp phạt + Khắc phục xong"
    DaRaQuyetDinh --> ThuHoiDoViPham: "Bỏ hoang Đ.24 quá 60 ngày không khắc phục"
    ThuHoiDoViPham --> HoanThanh: "Thu hồi mặt bằng sạch"
    ChuyenCapTinh --> HoanThanh: "Cập nhật KQ từ UBND Tỉnh"
```
*Hình 4.4. Vòng đời xử phạt VPHC đất 5% và định tuyến thẩm quyền Xã vs Phường (`×2`) theo `73/2026/VBHN-NĐ-BNNMT`.*  
*Nguồn: Thiết kế từ Quy trình 7 và `BR-L15`, `BR-L16` trong [docs/paams/DOC.md](../../docs/paams/DOC.md).*

---

## 5. Ma trận Quyền (`Permissions[]`) Tổng hợp theo Role

> Áp dụng kèm `User Permission` trên `Location` (cô lập địa bàn tới Thôn/Tổ dân phố cho `Land Officer` và `Asset Officer`).

| DocType / Nhóm | `PAAMS Land Officer` | `PAAMS Asset Officer` | `PAAMS Leader` | `PAAMS Admin` | `PAAMS AI` |
|---|---|---|---|---|---|
| `PAAMS Land Parcel` | `R, W, C` | `R` *(hoặc không)* | `R` | `R, W, C, X` | `R` |
| `PAAMS Land Status Change`, `Origin Review`, `Land Recovery` | `R, W, C, S` | — | `R` *(+ duyệt Transition)* | `R, W, C, X` | `R` |
| `PAAMS Land Auction`, `PAAMS Land Violation` | `R, W, C` *(lập & trình)* | — | `R, S` *(duyệt & ký QĐ trong trần)* | `R, W, C, X` | `R` |
| `PAAMS Land Lease`, `PAAMS Lease Handover` | `R, W, C, S` *(kích hoạt, hết hạn)* | — | `R` *(+ duyệt Thanh lý)* | `R, W, C, X` | `R` *(che `permlevel=1` PII)* |
| `PAAMS Lessee`, `Land Inspection` | `R, W, C` | — | `R` | `R, W, C, X` | `R` *(che PII)* |
| `PAAMS Land Price Table`, `Land Price K Factor`, `Legal Policy`, `Settings` | `R` | `R` | `R` | `R, W, C, X` | `R` |
| `Asset`, `Asset Maintenance`, `Asset Maintenance Log`, `Asset Movement`, `Condition Assessment`, `Incident` | `R` *(để kiểm kê)* | `R, W, C, S` | `R` *(+ duyệt kế hoạch lớn / thanh lý)* | `R, W, C, X` | `R` |
| `PAAMS Review Task` | `R, W` *(task của mình)* | `R, W` *(task của mình)* | `R, W` *(task leo thang)* | `R, W, C, X` | `R, C` *(hoặc qua Scheduler)* |
| `PAAMS Inventory Campaign` | `R, W, C` | `R, W, C` | `R` | `R, W, C, X` | `R` |
| `PAAMS AI Digest` | `R` *(của mình)* | `R` *(của mình)* | `R` | `R, W, C, X` | `R, C` |
| `PAAMS Document` | `R, W, C` | `R, W, C` | `R` | `R, W, C, X` | `R` *(lọc quyền trước RAG)* |
