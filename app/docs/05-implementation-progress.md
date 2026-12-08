# 05. Kế hoạch Triển khai & Theo dõi Tiến độ (`Implementation Tracker`)

> Tài liệu này ghi lại kế hoạch triển khai chi tiết từng Sprint cho dự án **PAAMS** trong `app/` và đánh dấu trạng thái hoàn thành (`[x]`) sau mỗi lượt implement & kiểm thử trực tiếp trên `xa-a.localhost`.

---

## Tổng quan Phase 1 (Core Demo & Đề tài Chủ đề 12) — HOÀN THÀNH

- [x] **Sprint 0 — Spike PostgreSQL 16 + pgvector & Hạ tầng Docker + Frontend UI Shell**
  - [x] Docker Compose (`compose.yaml`, `compose.postgres.yaml`) với PostgreSQL 16 + pgvector, Frappe/ERPNext `v15.128.0`, Redis, Vite React UI (`paams-ui`).
  - [x] Khởi tạo site `xa-a.localhost` (`init-site.sh`) & kiểm chứng ERPNext Assets + `pgvector` HNSW (`sprint0_spike.py`).
  - [x] Port UI kit, design tokens, `LoginPage`, `AuthContext`, `DocTypeListPage` (Metadata-Driven Engine) cho `Asset`, `Asset Maintenance`, `Asset Maintenance Log`.

- [x] **Sprint 1 — Khởi tạo app `paams`, tích hợp Docker & Nền tảng (`paams_core`, `review`)**
  - [x] 1.1 Khởi tạo cấu trúc Frappe app `app/paams/` với 5 modules (`Dat Cong Ich` / `dat_cong_ich`, `Tai San` / `tai_san`, `Review` / `review`, `AI` / `ai`, `PAAMS Core` / `paams_core`).
  - [x] 1.2 Cập nhật `app/docker/Dockerfile`, `app/docker/compose.yaml` (`build.context: ..` + bind-mount dev `../paams`), `init-site.sh` và cài `paams` lên `xa-a.localhost`.
  - [x] 1.3 Chuyển 5 Role (`PAAMS Land Officer`, `PAAMS Asset Officer`, `PAAMS Leader`, `PAAMS Admin`, `PAAMS AI`), permissions (`Location`, `Asset`, `Asset Maintenance`, `Asset Maintenance Log`, master data) và Custom Fields vào `paams` (`fixtures` + `paams.paams_core.setup.install`), giữ `seed_roles.py` cho dữ liệu demo (Locations, Users).
  - [x] 1.4 Tạo DocType `PAAMS Settings` (Single) với đầy đủ tham số vận hành mặc định.
  - [x] 1.5 Tạo DocType `PAAMS Review Task` (với `dedup_key` unique) và helper `paams.review.common.create_task` + unit tests (`bench run-tests --app paams --skip-test-records`).
  - [x] 1.6 Nối route `/settings` trên `app/frontend` (`SingleDocTypePage` cho `PAAMS Settings`) và kiểm tra `pnpm lint` + `pnpm test`.

- [x] **Sprint 2 — Module 1: `PAAMS Land` (`dat_cong_ich`) & Giao diện D1**
  - [x] 2.1 Tạo DocType `PAAMS Land Parcel` (`THUA-{#####}`): unique `(to_ban_do, so_thua, dia_ban)`, khóa `allow_red_book = 0`, tách `legal_status` / `physical_status` (read-only).
  - [x] 2.2 Tạo DocType `PAAMS Land Status Change` (Submittable, `BD-.YYYY.-.####`): `on_submit` cập nhật thửa đất + hỗ trợ `Asset Conversion` sang `Asset`.
  - [x] 2.3 Tạo Child Table `PAAMS Rent Schedule` và DocType `PAAMS Land Lease` (Submittable, `HD-.YYYY.-.####`): validate `≤ 10 năm`, `Annual`, chống trùng HĐ hiệu lực, bắt buộc biên lai NSNN khi `Da_Nop` (hoặc `rent_exemption_decision_id` khi `Mien_Giam`).
  - [x] 2.4 Cấu hình Workflow `Vòng đời hợp đồng` (`Dự thảo` → `Hiệu lực` → `Hết hạn`/`Thanh lý` → `Lưu trữ`) + hook tự cập nhật `physical_status` thửa đất.
  - [x] 2.5 Unit tests D1 (`test_paams_land_lease.py`) + nối giao diện React `/land-parcels`, `/land-status`, `/land-leases`.

- [x] **Sprint 3 — Module 2: `PAAMS Public Asset` (`tai_san`) & Giao diện D2**
  - [x] 3.1 Thêm đầy đủ Custom Fields cho `Asset` (`paams_loai`, `paams_loai_cong_trinh`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_muc_xuong_cap`, `paams_source_land_parcel`, `paams_serial_no`, `paams_tinh_trang_su_dung`, `paams_qr_code_url`), `Asset Maintenance` (`paams_chi_phi_du_kien`), `Asset Maintenance Log` (`paams_chi_phi`, `paams_ly_do_doi_huy`, `paams_ngay_du_kien_moi`, `paams_bien_ban_nghiem_thu`), `Asset Movement Item` (`paams_from_department`, `paams_to_department`) và export `fixtures/custom_field.json`.
  - [x] 3.2 Tạo DocType `PAAMS Condition Assessment` (`DGCS-.YYYY.-.####`) + hook cập nhật `Asset.paams_muc_xuong_cap` và tạo `Notification Log` gợi ý bảo trì khi `Xuống cấp nghiêm trọng`.
  - [x] 3.3 Hooks `Asset` (chặn trùng `paams_serial_no`, tự điền `paams_qr_code_url`) + `Asset Maintenance Log` (bắt buộc `paams_ly_do_doi_huy` khi dời/hủy) + API `paams.tai_san.qr.get_qr_svg`.
  - [x] 3.4 Unit tests D2 (`test_paams_condition_assessment.py`) + tách lọc `/infra` (`Cong_trinh`) và `/equipment` (`Thiet_bi`) trên React UI.

- [x] **Sprint 4 — Module 3: `PAAMS Review & Audit` (`review`) & Giao diện D3 (★)**
  - [x] 4.1 Tạo Child Table `PAAMS Inventory Item` và DocType `PAAMS Inventory Campaign` (`KK-{dia_ban}-{ky}`, unique `(dia_ban, ky)`, tự tính `ty_le_hoan_thanh` và `so_sai_lech`).
  - [x] 4.2 Cài đặt 3 scheduler jobs trong `paams.review.tasks`: `scan_lease_expiry` (90/60/30/quá hạn + báo Leader), `scan_maintenance_due` (≤ 15 ngày/trễ hạn + dời lịch cảnh báo lại), `open_periodic_campaign` (tự gom Đất + Tài sản theo `Location`).
  - [x] 4.3 Hooks tự đóng `PAAMS Review Task` khi HĐ kết thúc hoặc đợt bảo trì hoàn thành/hủy; khai báo `scheduler_events` & `doc_events` trong `hooks.py`.
  - [x] 4.4 Unit tests `test_paams_inventory_campaign.py` (quét hạn HĐ, chống trùng, leo thang quá hạn, lập đợt kiểm kê định kỳ).
  - [x] 4.5 Nối giao diện React `/review-tasks` và `/inventory-campaigns`.

- [x] **Sprint 5 — Module 4: `PAAMS AI Agent` (`ai`) & PII Gateway**
  - [x] 5.1 Tạo Child Table `PAAMS AI Digest Item` và DocType `PAAMS AI Digest` (`AI-.YYYY.-.#####`, chỉ `PAAMS AI` và `PAAMS Admin` được tạo).
  - [x] 5.2 Cài đặt `paams.ai.pii` (che/giải che PII: Họ tên, CCCD 12 số, SĐT, địa chỉ) và `paams.ai.digest` (`enqueue_all`, xếp ưu tiên theo quy tắc, validate JSON & ID task chống bịa, fallback mẫu cố định khi LLM lỗi/timeout).
  - [x] 5.3 Unit tests `test_paams_ai_digest.py` (DoD-5 fallback, DoD-6 quyền `PAAMS AI` read-only nghiệp vụ, DoD-7 che PII) + nối giao diện React `/ai-assistant`.

- [x] **Sprint 6 — Module 5: `PAAMS Core & Governance` (`paams_core`), Dashboard & Demo Seed**
  - [x] 6.1 Tạo Child Table `PAAMS Document Link` và DocType `PAAMS Document` (`TL-.YYYY.-.####`, tính `sha256`, kiểm tra toàn vẹn).
  - [x] 6.2 Tạo DocType `PAAMS Audit Log` + trigger PostgreSQL bất biến `trg_paams_audit_immutable` chặn `UPDATE`/`DELETE` (đã test `DELETE` bị PostgreSQL chặn bằng `RAISE EXCEPTION`).
  - [x] 6.3 API Dashboard `paams.paams_core.api.get_dashboard_summary` + nâng cấp `HomePage.tsx` hiển thị KPI thực từ DB; nối `/documents` và `/users`.
  - [x] 6.4 Script dữ liệu mẫu `paams.demo.seed.run` cho `xa-a.localhost` + chạy toàn bộ backend tests (`14/14 OK`) và frontend lint/tests (`0 lint errors`, `16/16 files`, `210/210 tests passed`).

---

## Phase 2 — Pháp lý 2026 toàn diện (`DOC.md` v2.3) — HOÀN THÀNH

- [x] **P2.1 `PAAMS Legal Policy` (`Legal Rule Versioning`)**
  - [x] Tạo DocType `PAAMS Legal Policy` (`POL-{policy_code}-{####}`) với `effective_from`/`effective_to`, helper `paams.paams_core.policy.get_value(code, on_date)` và seed toàn bộ hằng số pháp lý 2026 (sẵn sàng mốc 01/03/2027 & 01/07/2027).
- [x] **P2.2 `PAAMS Lessee` (Cá nhân thuê đất 5%)**
  - [x] Tạo DocType `PAAMS Lessee` (`NT-.YYYY.-.#####`) với `cccd` unique (`permlevel=1`), `is_local_individual`, `spouse_cccd`, `is_auction_banned`, `ban_until_date`.
- [x] **P2.3 Định giá & Đấu giá cho thuê (`QT2`, `Đ.56`, `BR-L04..L08`)**
  - [x] Tạo `PAAMS Land Price Table`, `PAAMS Land Price K Factor`, Child Table `PAAMS Auction Bidder`, và `PAAMS Land Auction` (Submittable): trần phí ĐG ≤ 10%, đặt trước 5–20%, chặn `< 2` người (`Khong_Thanh`, `failed_auction_count`, `open_12m_window`), xử lý `Bo_Coc` gắn cờ cấm đấu giá lên `PAAMS Lessee`.
- [x] **P2.4 Nguồn gốc trước 2014, Kiểm tra đất lúa & Bàn giao (`BR-L01`, `BR-L11`, `BR-L12`)**
  - [x] Tạo `PAAMS Land Origin Review`, `PAAMS Land Inspection` (checklist đất chuyên trồng lúa ≤ 20%, sâu ≤ 120cm), `PAAMS Lease Handover`.
- [x] **P2.5 Thu hồi đất & Bồi thường (`QT6`, `BR-L14`, NĐ 88/2024 & NĐ 226/2025)**
  - [x] Tạo `PAAMS Land Recovery` (Submittable): thông báo ≥ 60 ngày, khóa `land_compensation = 0`, tính $P = \frac{P_1+P_2+P_3+P_4}{T_1}\times T_2$ (`Has_Vouchers`) hoặc `No_Vouchers_Provincial_Rate`, cộng hoàn trả tiền thuê trả trước & bồi thường cây trồng/vật nuôi.
- [x] **P2.6 Xử phạt VPHC Xã vs Phường ×2 (`QT7`, `BR-L15`, `BR-L16`, 73/2026/VBHN)**
  - [x] Tạo `PAAMS Land Violation` (Submittable): 4 nhóm vi phạm, gom `Vo_Chong_Chung_QSDD` = 1 cá nhân, chỉ `×2` địa bàn Phường/Đặc khu với Đ.8/Đ.10/Đ.13 (không `×2` Đ.18/Đ.24), tự chuyển `Escalate_To_Provincial_Chairman` khi vượt trần 250tr/500tr, miễn phạt khi `is_force_majeure`, khóa thu hồi Đ.24 trước đủ 60 ngày khắc phục.
- [x] **P2.7 Tiền kiểm pháp lý 6 chốt (`Compliance Pre-check`), Scanners P2 & bảng `paams_chunk` (`pgvector`)**
  - [x] Cài đặt `paams.ai.compliance.run_precheck(doctype, name)` kiểm 6 chốt chặn.
  - [x] Bổ sung `scan_cpi_milestone` (tháng thứ 57) và `scan_idle_land` (`Vacant_Clean > 90 ngày`) vào `paams.review.tasks` & `hooks.py`.
  - [x] Tạo bảng `paams_chunk` (`vector(1024)` + HNSW) trên PostgreSQL trong `install.py`.
- [x] **P2.8 Frontend Phase 2, Unit Tests & Commit**
  - [x] Nối `/land-auctions` (`PAAMS Land Auction`) và `/land-compliance` (`PAAMS Land Violation`) trên React UI, xóa hoàn toàn `ModulePlaceholderPage` khỏi `AppRoutes.tsx`.
  - [x] Bộ test đầy đủ (`test_phase2_legal_rules.py`, tổng **19/19 backend tests OK**; frontend **0 lint errors, 16/16 files, 210/210 tests passed**).

---

## Phase 3 — Mở rộng (`MR`) & Hardening (Sprint 7) — HOÀN THÀNH

- [x] **P3.1 `PAAMS Incident` (Báo cáo & xử lý sự cố hạ tầng/thiết bị — `D2.5`)**
  - [x] Tạo DocType `PAAMS Incident` (`SC-.YYYY.-.####`), hook khi `ket_luan = Can_Sua` tự động sinh việc bảo trì đột xuất và cập nhật mức xuống cấp nếu `muc_khan = Cao`.
- [x] **P3.2 Tra cứu hồ sơ & Pháp lý RAG (`D3.7`) trên PostgreSQL `pgvector`**
  - [x] Cài đặt `paams.ai.rag` (`index_document`, `search_chunks`): chunking, embedding `vector(1024)` + truy vấn HNSW cosine similarity, pre-filter địa bàn `location` + kiểm tra `frappe.has_permission` trước khi trả kết quả, trích dẫn `#page=<n>` và từ chối khi không đủ căn cứ.
- [x] **P3.3 Job kiểm toàn vẹn tài liệu `SHA-256` (`D3.4.3`) & 6 Báo cáo Lãnh đạo (`D3.5`)**
  - [x] Cài đặt `paams.paams_core.integrity.verify_documents_integrity` (cron hằng tuần trong `hooks.py`) + ghi `PAAMS Audit Log` khi phát hiện sai lệch.
  - [x] Cài đặt 6 API báo cáo tổng hợp trong `paams.paams_core.reports` (Hiện trạng quỹ đất 5%, Hạn hợp đồng, Thu NSNN & công nợ, Bảo trì & chi phí, Kiểm kê định kỳ, Tổng quan tài sản toàn xã).
- [x] **P3.4 AI Gateway Microservice (`app/ai-gateway/`)**
  - [x] Đóng gói FastAPI AI Gateway che PII (CCCD, SĐT, Họ tên), log payload đã che (DoD-7), sẵn sàng kết nối `PAAMS Settings.ai_gateway_url`.
- [x] **P3.5 Frontend Phase 3, Full Test Suite & Commit**
  - [x] Nối thêm các màn hình `/incidents`, `/land-recovery`, `/legal-policies` trong `AppRoutes.tsx` & `nav-items.ts`.
  - [x] Bộ test đầy đủ (`test_phase3_extensions.py`, tổng **22/22 backend tests OK**; frontend **0 lint errors, 16/16 files, 210/210 tests passed**).

---

## Phase 4 — Upload Ảnh/Tệp Hợp đồng & AI Footprint (`Observability & Traceability`) — HOÀN THÀNH

- [x] **P4.1 Ảnh & Bản scan Hợp đồng + Upload Private File trên React UI**
  - [x] Bổ sung trường `anh_hop_dong` (`Attach Image`, `allow_on_submit=1`) và `ban_scan_hop_dong` (`Attach`, `allow_on_submit=1`) trên `PAAMS Land Lease`.
  - [x] Bổ sung `doctypeApi.uploadFile` (`POST /api/method/upload_file`, `is_private=1`) và component `FileAttachControl` kèm xem trước `<img>` trong `DocTypeFieldInput.tsx` (dùng chung cho mọi DocType có `Attach` / `Attach Image`).
- [x] **P4.2 DocType `PAAMS AI Footprint` & Trigger bất biến PostgreSQL**
  - [x] Tạo DocType `PAAMS AI Footprint` (`AIFP-.YYYY.-.######`) lưu vết mọi tương tác AI (`operation_type`, `actor`, `target_doctype`, `target_name`, `source`, `model`, `prompt_version`, `gateway_request_id`, `latency_ms`, `pii_masked_count`, `input_hash`, `output_hash`, `status`, `summary`).
  - [x] Cài đặt trigger PostgreSQL `trg_paams_ai_footprint_immutable` chặn `UPDATE`/`DELETE`.
- [x] **P4.3 Tự động ghi nhận AI Footprint cho toàn bộ 3 tác vụ AI**
  - [x] Gắn `paams.ai.footprint.record_footprint(...)` vào `paams.ai.digest.generate_digest_for_user`, `paams.ai.compliance.run_precheck`, và `paams.ai.rag.search_chunks`, kèm API thống kê `paams.ai.footprint.get_footprint_stats`.
- [x] **P4.4 Giao diện `/ai-footprint`, Kiểm thử & Push PR #2**
  - [x] Nối `/ai-footprint` trong `AppRoutes.tsx` & `nav-items.ts`.
  - [x] Unit test `test_paams_ai_footprint.py` (tổng **24/24 backend tests OK**; frontend **0 lint errors, 16/16 files, 210/210 tests passed**) và push lên PR #2.
- [x] **P4.5 Full Realistic Demo Seed UBND Xã A (`paams.demo.seed.run`)**
  - [x] Nâng cấp `paams/demo/seed.py` (idempotent) phủ 100% DocTypes cả 4 Phase: 4 thôn (`Thon 1..4`), 40 thửa đất 5%, 20 `PAAMS Lessee`, 6 biến động (gồm `Asset Conversion`), Bảng giá & Hệ số K 2026, 5 phiên đấu giá Đ.56 (gồm `< 2` người & `Bo_Coc`), 25 hợp đồng thuê rải 4 mức hạn + 3 HĐ CPI tháng 57 + ảnh chụp hợp đồng PNG & PDF private, 3 kiểm tra đất lúa, 2 thu hồi NĐ 88, 4 xử phạt VPHC (gồm Phường ×2 chuyển tỉnh & bất khả kháng), 6 công trình hạ tầng, 30 thiết bị serial/QR, 6 đánh giá xuống cấp, 6 kế hoạch & đợt bảo trì, 4 sự cố, 5 job rà soát + kiểm kê định kỳ, 8 tài liệu SHA-256, 10 chunk `pgvector` RAG, AI Digest & 14 bản ghi `PAAMS AI Footprint`.
- [x] **P4.6 Chuẩn hóa hiển thị 100% Tiếng Việt + Song ngữ VI/EN cho Metadata ERPNext/PAAMS**
  - [x] Tạo bộ ánh xạ `getDisplayFieldLabel`, `getDisplaySectionLabel`, `getDisplayOptionLabel` trong `src/features/doctype/lib/labels-vi.ts` & `schema-helpers.ts` cho toàn bộ nhãn trường Frappe/ERPNext (`Asset`, `Asset Maintenance`, `Asset Maintenance Log`, `User`, `Location`...) và toàn bộ giá trị mã Select/Enum của PAAMS.
  - [x] Áp dụng trên `DocTypeListPage`, `DocTypeFormModal`, `SingleDocTypePage`, `DocTypeFieldInput` (đồng thời mở khóa hiển thị trường `Attach` / `Attach Image` trong `getEditableFormSections`).
  - [x] Đặt ngôn ngữ mặc định site `xa-a.localhost` sang `vi` (`System Settings.language = "vi"`) và kiểm tra `pnpm lint` (0 lỗi) + `pnpm test` (**210/210 passed**).
- [x] **P4.7 Tinh gọn trường hiển thị trên Form cho toàn bộ DocType**
  - [x] Tạo danh sách trường trọng tâm (`DOCTYPE_VISIBLE_FIELDS` trong `field-visibility.ts`) cho các DocType ERPNext/Frappe nhiều trường thừa (`Asset`: 82 → ~19 trường, `User`: 100+ → 11 trường, `Asset Maintenance`, `Asset Maintenance Log`) và ẩn trường hệ thống `amended_from` / `naming_series` trên tất cả DocType.
  - [x] Bật `allow_on_submit = 1` cho các trường mô tả công trình/thiết bị PAAMS trên `Asset` (`paams_loai_cong_trinh`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_serial_no`) + chạy `bench migrate` + `export-fixtures`.
  - [x] Kiểm tra `pnpm lint` (0 lỗi), `pnpm test` (**210/210 passed**), `bench run-tests` (**24/24 passed**) và push lên PR #2.
