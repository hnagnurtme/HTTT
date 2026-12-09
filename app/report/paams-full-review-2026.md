# Báo cáo thẩm định tổng hợp PAAMS (`app/paams`) — Code review + P0 pháp lý

> Hợp nhất 2 nguồn:
> - **[A] Code review** đối chiếu `app/paams` với `app/docs` (ngày 2026-12-09, đọc tĩnh, chưa chạy test).
> - **[B] `PAAMS_P0_Legal_Fixes_Test_Guide_2026.md`** (5 lỗi pháp lý P0 + phụ lục hệ thống).
>
> Trạng thái xác minh: mỗi mục ghi **[ĐÃ ĐỐI CHIẾU CODE]** (tôi đọc lại source và thấy đúng) hoặc **[CHƯA TÁI HIỆN]** (lấy từ tài liệu [B], chưa chạy trên UI). Căn cứ pháp luật (số điều, số trang PDF) lấy từ [B], **chưa đối chiếu lại với văn bản gốc**.

---

## 1. Kết luận

**Chưa ổn để nghiệm thu/vận hành thật.** Khung kiến trúc (Frappe + PostgreSQL/pgvector, workflow, scanner, audit trigger, AI footprint) làm tốt và khớp docs. Nhưng có 3 nhóm lệch nghiêm trọng:

1. **Pháp lý (P0, nguồn B):** đấu giá cho thành công khi < 2 người trả giá, cửa sổ 12 tháng đếm sai lý do, hợp đồng bỏ qua đấu giá và sinh thừa 1 kỳ thu, thu hồi đất không có `on_submit`, xử phạt thiếu hệ số ×2 Tổ chức.
2. **Phân quyền & dữ liệu (nguồn A):** API whitelisted bỏ qua User Permission theo địa bàn, `User` đọc được bởi mọi role PAAMS, RAG lọc quyền sau top-k.
3. **Docs nói hơn code (nguồn A):** che PII "Họ tên", "6 chốt chặn" (thực tế chốt 5 luôn đạt), docs 05 ghi "HOÀN THÀNH" cho mục chưa đạt.

Hệ quả thực tế: sai tiền thuê/phạt/bồi thường, sai thẩm quyền ký, lộ dữ liệu liên địa bàn, báo cáo lãnh đạo sai số.

---

## 2. Bảng tổng hợp theo mức độ

| # | Mức | Nguồn | Chủ đề | File chính | Xác minh |
|---|---|---|---|---|---|
| 1 | P0 | B (P0-01) | Đấu giá `Thanh_Cong` với < 2 người trả giá; `TypeError` ô tỷ lệ đặt trước | `paams_land_auction.py:39,43-64` | Đã đối chiếu |
| 2 | P0 | B (P0-02) | Cửa sổ 12 tháng đếm mọi `Khong_Thanh` | `paams_land_auction.py:65-80` | Đã đối chiếu |
| 3 | P0 | B (P0-03) | Hợp đồng không bắt buộc phiên đấu giá; sinh 11 kỳ thu cho HĐ 10 năm; thiếu đối trừ cọc | `paams_land_lease.py:8-35,93-113` | Đã đối chiếu |
| 4 | P0 | B (P0-04) | Thu hồi đất: thiếu `on_submit/on_cancel`, T1/T2 không tính lại, Land Officer có `submit` | `paams_land_recovery.py`, `.json:71` | Đã đối chiếu |
| 5 | P0 | B (P0-05) | Xử phạt: thiếu `he_so_chu_the`=2 cho Tổ chức; thiếu `so_loi_phai_nop`; thiếu bảng khung phạt | `paams_land_violation.py:59-76` | Đã đối chiếu (logic); crash checkbox chưa tái hiện |
| 6 | Cao | A | API bỏ qua Location User Permission | `paams_core/api.py:540,410,18`, `reports.py`, `footprint.py`, `compliance.py` | Đã đối chiếu |
| 7 | Cao | A | PII masking thiếu tên/địa chỉ so với docs | `ai/pii.py:7`, `ai-gateway/main.py:19` | Đã đối chiếu |
| 8 | Cao | A | `CHECK_5` luôn pass | `ai/compliance.py:88` | Đã đối chiếu |
| 9 | Cao | A | Lưu lại HĐ cũ ghi đè trạng thái thửa đất | `paams_land_lease.py:161-200` | Đã đối chiếu |
| 10 | Cao | A | RAG lọc quyền sau top-k, không kiểm `query_embedding` | `ai/rag.py:62-128` | Đã đối chiếu |
| 11 | Cao | A | 4 role PAAMS đọc được `User`, `Company`, `Department` | `setup/install.py:86-91` | Đã đối chiếu |
| 12 | Cao | A | Dashboard/báo cáo không nhất quán, không lọc địa bàn | `api.py:144`, `reports.py:61` | Đã đối chiếu |
| 13 | TB | B (Phụ lục A) | React `DocTypeFormModal` không ép kiểu; ẩn Child Table | `DocTypeFormModal.tsx`, `schema-helpers.ts:13` | Đã đối chiếu một phần (grep không thấy ép kiểu) |
| 14 | TB | B (Phụ lục B) | 3 lỗi clean-install (workflow `get_single_value`, pgvector, seed) | `install.py:440`, `init-site.sh`, `seed.py:670,680` | Chưa tái hiện |
| 15 | Thấp | A | Job toàn vẹn gán `Hop_Le` khi thiếu hash | `integrity.py:44-58` | Đã đối chiếu |
| 16 | Thấp | A | `Bo_Coc` bị ghi đè khi < 2 hợp lệ → không cấm đấu giá | `paams_land_auction.py:57-62,91-97` | Đã đối chiếu |
| 17 | Thấp | A | URL đồng bộ hành chính nhận code chưa kiểm; mật khẩu mặc định; gateway không xác thực | `api.py:339`, `.env.example`, `ai-gateway/main.py` | Đã đối chiếu |

---

## 3. Chi tiết nhóm P0 pháp lý (nguồn B, đã đối chiếu code)

### P0-01 — Đấu giá chỉ có 1 người trả giá vẫn `Thanh_Cong`
- **Code thực tế:** `eligible` chỉ đếm `row.du_dieu_kien and row.da_nop_dat_truoc`. Không có `du_phien`, không so `gia_tra_cao_nhat >= gia_khoi_diem`.
- **Crash:** dòng 39 `dep_min <= (self.ty_le_dat_truoc or 0) <= dep_max` không `flt()`; `TypeError` nếu client gửi chuỗi.
- **Căn cứ (theo B):** LĐĐ 31/2024 Đ.125 K.6; Luật ĐG 37/2024 Đ.49, Đ.52.
- **Vá:** thêm `du_phien` vào child `PAAMS Auction Bidder`; tách `so_nguoi_dang_ky_hop_le` / `so_nguoi_hop_le`; `flt()/cint()` mọi số; `Thanh_Cong` bắt buộc `so_nguoi_hop_le >= 2`, người trúng thuộc danh sách trả giá hợp lệ, `gia_trung >= gia_khoi_diem`; đồng bộ `CHECK_3` trong `compliance.py` (hiện chỉ đọc `so_nguoi_hop_le` nên thừa hưởng lỗi).

### P0-02 — Cửa sổ 12 tháng
- **Code thực tế:** `prior_failed` đếm mọi phiên `Khong_Thanh` của thửa; `>= 2` bật `open_12m_window`. Không có `ly_do_khong_thanh`.
- **Căn cứ (theo B):** Đ.124 K.6 và Đ.125 K.6 điểm b (0 hoặc 1 người đăng ký) mới tính.
- **Vá:** thêm `ly_do_khong_thanh` (3 giá trị) và `window_12m_expires_on`; chỉ đếm phiên lý do điểm b; validate nhất quán với số người đăng ký.

### P0-03 — Hợp đồng bỏ qua đấu giá, sinh thừa kỳ thu
- **Code thực tế:** `validate()` không kiểm `tu_dau_gia`. `_auto_generate_rent_schedule` dùng `range(start.year, end.year + 1)`: HĐ `2026-07-01 → 2036-07-01` sinh 11 dòng (2026..2036) → thu thừa 1 năm.
- **Căn cứ (theo B):** LĐĐ Đ.179 K.3 (thuê theo hình thức đấu giá, ≤ 10 năm); 46/VBHN Đ.56 K.5.
- **Vá:** `_validate_auction_link` 5 điều kiện (submitted + `Thanh_Cong`, đúng thửa, đúng người trúng, chưa dùng, lấy giá); nhánh thuê không đấu giá phải có `open_12m_window` còn hạn + số văn bản chấp thuận; sinh kỳ thu theo chu kỳ tròn năm từ `ngay_bat_dau`, kỳ cuối tính theo ngày; thêm `tien_dat_coc_doi_tru`, `so_tien_thuc_nop`.

### P0-04 — Thu hồi đất
- **Code thực tế:** file chỉ có `validate()`. Không `on_submit`, không `on_cancel`. T1/T2 chỉ tính khi một trong hai bằng 0 → sửa `ngay_du_kien_thu_hoi` không tính lại. Dùng `(self.p1_san_lap or 0) + ...` và `t1 > 0` trên giá trị có thể là chuỗi. `.json:71` cấp `submit:1` cho `PAAMS Land Officer`.
- **Hệ quả:** duyệt xong không giảm `dien_tich_con_lai`, không thanh lý HĐ (`ly_do_ket_thuc="Thu_Hoi"`) → scanner `scan_overdue_rent`, `scan_lease_expiry` tiếp tục nhắc trên thửa đã thu hồi.
- **Chưa tái hiện:** crash `str vs int` trên React (`grep` không thấy ép kiểu trong `DocTypeFormModal.tsx`, nhưng chưa chạy).
- **Căn cứ (theo B):** NĐ 88/2024 Đ.17 (sửa bởi NĐ 226/2025 Đ.2 K.3); NQ 254/2025 Đ.3; LĐĐ Đ.101, 103, 107.
- **Vá:** `flt()/cint()`; luôn tính lại T1/T2/P khi Draft; thêm `dien_tich_thu_hoi`; `on_submit` (đóng HĐ, trừ diện tích, đổi `legal_status`, ghi Audit Log) + `on_cancel` hoàn tác; gỡ `submit` của Land Officer.

### P0-05 — Xử phạt VPHC
- **Code thực tế:** `muc_phat_de_xuat = muc_phat_co_ban × he_so_dia_ban`. Không có hệ số chủ thể. Không có `so_loi_phai_nop`. `muc_phat_co_ban` nhập tay.
- **Hệ quả:** Tổ chức bị tính thiếu 50%; ví dụ Phường, Tổ chức, cơ bản 150tr → đúng 600tr (> trần 500tr, phải chuyển tỉnh) nhưng code ra 300tr và để Chủ tịch xã/phường ký.
- **Cảnh báo:** `compliance.py` `CHECK_4` cũng dùng công thức thiếu hệ số chủ thể → pre-check báo **đạt** trên kết quả sai.
- **Chưa tái hiện:** crash checkbox `"0"` trên React.
- **Căn cứ (theo B):** 73/2026/VBHN Đ.5 K.2; Đ.13 K.6; Đ.30; NĐ 281/2026 Đ.3.
- **Vá:** `he_so_chu_the`, `so_loi_phai_nop`, bảng khung phạt theo bậc diện tích, ép kiểu `cint/flt`, cập nhật `CHECK_4/5`.

---

## 4. Chi tiết nhóm phân quyền, AI, dữ liệu (nguồn A)

### A-1. API bỏ qua Location User Permission (Cao)
Docs `03-frappe-erpnext-reuse-and-gap.md` mục 50 hứa 4 lớp phân quyền gồm User Permission theo `Location`. Nhưng `get_land_parcel_detail` dùng `frappe.get_doc(...).as_dict()` không check; `get_dashboard_summary`, `get_land_parcel_map_data`, 6 báo cáo `reports.py`, `get_footprint_stats`, `run_precheck` dùng `get_all`/`db.count` (bỏ qua quyền). Mọi user đăng nhập xem được thửa, bên thuê, giá thuê, vi phạm của mọi địa bàn.
**Vá:** `frappe.get_list` / `doc.check_permission("read")`; chặn theo role PAAMS; thêm test phân quyền theo địa bàn.

### A-2. PII masking (Cao)
Docs 05 (P3.4) và docstring `mask_pii` nói che CCCD, SĐT, họ tên, địa chỉ. Code chỉ che CCCD 12 số và SĐT; `extra_values` luôn rỗng trong `digest.py`; gateway che cùng 2 mẫu. `PHONE_PATTERN` thiếu ranh giới đầu. `AI footprint` ghi `pii_masked_count` như thể đã che đủ.
**Vá:** truyền tên/địa chỉ bên thuê từ doc tham chiếu làm `extra_values`; hoặc sửa docs cho đúng; thêm `\b`/lookbehind cho số điện thoại.

### A-3. `CHECK_5` luôn pass (Cao)
`compliance.py:88` `spouse_ok = True`. Docs quảng cáo 6 chốt, thực tế 5 chốt kiểm thật. `run_precheck` còn `get_doc` không check quyền.

### A-4. HĐ cũ ghi đè trạng thái thửa (Cao)
`on_update_after_submit` chạy mỗi lần lưu; state `Hết hạn/Thanh lý` luôn gọi `_update_parcel_status`, reset `vacant_since_date`. Sửa HĐ cũ (đính kèm biên lai) làm thửa đã cho thuê lại về `Vacant_Clean`, vi phạm BR-L11 và cho phép cho thuê/đấu giá lần 3.
**Vá:** chỉ cập nhật khi `workflow_state` đổi (`get_doc_before_save`); bỏ qua nếu thửa có HĐ hiệu lực khác; chỉ set `vacant_since_date` khi rỗng.

### A-5. RAG (Cao)
Lấy top `top_k*3` (≤ 30) toàn bộ địa bàn rồi mới lọc `has_permission` → user phạm vi hẹp nhận "không đủ căn cứ" dù có chunk hợp lệ. `location` do client truyền, không giao với User Permission. `query_embedding` không kiểm độ dài (pgvector lỗi). Embedding lấy từ query gốc, không phải `masked_query`. Embedding `local-hash-v1` không có ngữ nghĩa, chỉ phù hợp demo.
**Vá:** đẩy phạm vi địa bàn vào `WHERE` từ User Permission; validate `len == EMBEDDING_DIM`; nhúng query đã che.

### A-6. Quyền đọc `User`/`Company`/`Department` cho mọi role PAAMS (Cao)
`install.py:86-91`, chạy lại mỗi `after_migrate`. Lộ email/SĐT/role toàn site.

### A-7. Dashboard và báo cáo lệch số (Cao)
- `api.py:144` truy vấn `Asset Maintenance Log` không lọc `location` → chi phí bảo trì toàn xã khi chọn thôn.
- `violations_open` đếm mọi vi phạm `docstatus<2`, gồm hồ sơ đã chấp hành.
- `reports.rent_collection_report` xếp `Chua_Nop` quá hạn vào "chưa nộp"; dashboard xếp vào "quá hạn". Cùng dữ liệu, hai số.
**Vá:** dùng một helper phân loại kỳ thu; join `Asset.location`; thêm điều kiện trạng thái chấp hành.

### A-8. Mức thấp
- `integrity.py:44-58`: không có `sha256` vẫn ghi `Hop_Le`; thiếu file không ghi Audit Log.
- `paams_land_auction.py:57-62`: `Bo_Coc` bị đổi thành `Khong_Thanh` khi < 2 người hợp lệ, `on_submit` không cấm đấu giá; ngày cấm tính từ `nowdate()` thay vì ngày đấu giá.
- `api.py:339`: code tỉnh chèn thẳng vào URL; `commit` giữa chừng.
- `.env.example`: `ADMIN_PASSWORD=admin`, `DB_PASSWORD=paams_dev_pass`; `/v1/digest` của AI gateway không xác thực.

---

## 5. Lỗi hệ thống chung (nguồn B, phụ lục)

- **React `DocTypeFormModal.tsx`:** không ép kiểu `Check→0|1`, `Int/Float/Currency/Percent→number`. Nếu client gửi chuỗi, các `if self.is_force_majeure:`, `t1 > 0`, `dep_min <= x` sẽ sai/nổ. Cần chuẩn hóa payload một lần, đồng thời backend luôn bọc `cint/flt` (phòng thủ nhiều lớp).
- **`schema-helpers.ts:13`:** ẩn mọi Child Table → không nhập được `bidders`, `rent_schedule`, `inventory_items` trên React; người dùng buộc dùng Desk.
- **Clean-install:** (1) workflow `Duyệt kế hoạch bảo trì lớn` gọi `frappe.db.get_single_value` ngoài `get_workflow_safe_globals()`; (2) `pgvector` phải tạo ở `template1`/trước `bench install-app paams`; (3) `seed.py:670,680` dữ liệu vi phạm lệch rule mới. **Chưa tái hiện**, nên chạy dựng Docker mới để chứng thực.

---

## 6. Đối chiếu docs ↔ code

| Docs | Thực tế | Hành động |
|---|---|---|
| `05` P3.4: gateway che "Họ tên" | Chỉ CCCD, SĐT | Sửa code hoặc docs |
| `05` P2.7: "6 chốt chặn" | `CHECK_5` hard-code pass; `CHECK_3/4` thừa hưởng lỗi P0-01/05 | Hạ trạng thái, sửa code |
| `05` P2.3/P2.6: "HOÀN THÀNH" đấu giá, xử phạt | Lệch luật như P0-01/02/05 | Mở lại mục |
| `05` P2.5: thu hồi đất "HOÀN THÀNH" | Không `on_submit` | Mở lại mục |
| `03` mục 50: User Permission theo `Location` | Nhiều API bỏ qua | Sửa code |
| `05` ghi "29/29 backend tests OK" | Test không bắt các lỗi trên (không có test cho 1 người trả giá, kỳ thu 11 dòng, `on_submit` thu hồi) | Bổ sung test hồi quy |

---

## 7. Thứ tự xử lý đề nghị

**Đợt 1 (chặn sai pháp lý/tiền):** P0-01 → P0-02 → P0-03 → P0-04 → P0-05 (kèm sửa `compliance.py` `CHECK_3/4/5`). Mỗi mục kèm unit test theo mục 4 của tài liệu B.
**Đợt 2 (bảo mật dữ liệu):** A-1, A-6, A-5, A-2.
**Đợt 3 (toàn vẹn):** A-4, A-7, ép kiểu React + `schema-helpers`, clean-install Docker.
**Đợt 4 (dọn):** A-8, đồng bộ lại `docs/05` cho đúng hiện trạng.

## 8. Giới hạn của báo cáo

- Không chạy test, không dựng UI; các mục "Chưa tái hiện" cần chạy theo các bước trong tài liệu B.
- Tôi **chưa đối chiếu** nguyên văn điều luật và số trang PDF trong tài liệu B với văn bản gốc; cần người có chuyên môn pháp lý xác nhận trước khi sửa logic.
- Đính chính: mặc định `ty_le_dat_truoc` trong JSON là `"10"` (khớp guide B); `"5"` là mặc định của `thoi_han_thue_nam`.
- Một số văn bản trong B mang số hiệu/ngày hiệu lực năm 2026 (73/2026/VBHN, NĐ 281/2026); cần xác minh còn hiệu lực đúng như mô tả.
