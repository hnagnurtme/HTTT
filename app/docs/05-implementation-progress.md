# 05. Kế hoạch Triển khai & Theo dõi Tiến độ (`Implementation Tracker`)

> Tài liệu này ghi lại kế hoạch triển khai chi tiết từng Sprint cho dự án **PAAMS** trong `app/` và đánh dấu trạng thái hoàn thành (`[x]`) sau mỗi lượt implement & kiểm thử trực tiếp trên `nam-phuoc.localhost`.

---

## Tổng quan Phase 1 (Core Demo & Đề tài Chủ đề 12) — HOÀN THÀNH

- [x] **Sprint 0 — Spike PostgreSQL 16 + pgvector & Hạ tầng Docker + Frontend UI Shell**
  - [x] Docker Compose (`compose.yaml`, `compose.postgres.yaml`) với PostgreSQL 16 + pgvector, Frappe/ERPNext `v15.128.0`, Redis, Vite React UI (`paams-ui`).
  - [x] Khởi tạo site `nam-phuoc.localhost` (`init-site.sh`) & kiểm chứng ERPNext Assets + `pgvector` HNSW (`sprint0_spike.py`).
  - [x] Port UI kit, design tokens, `LoginPage`, `AuthContext`, `DocTypeListPage` (Metadata-Driven Engine) cho `Asset`, `Asset Maintenance`, `Asset Maintenance Log`.

- [x] **Sprint 1 — Khởi tạo app `paams`, tích hợp Docker & Nền tảng (`paams_core`, `review`)**
  - [x] 1.1 Khởi tạo cấu trúc Frappe app `app/paams/` với 5 modules (`Dat Cong Ich` / `dat_cong_ich`, `Tai San` / `tai_san`, `Review` / `review`, `AI` / `ai`, `PAAMS Core` / `paams_core`).
  - [x] 1.2 Cập nhật `app/docker/Dockerfile`, `app/docker/compose.yaml` (`build.context: ..` + bind-mount dev `../paams`), `init-site.sh` và cài `paams` lên `nam-phuoc.localhost`.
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
  - [x] 6.4 Script dữ liệu mẫu `paams.demo.seed.run` cho `nam-phuoc.localhost` + chạy toàn bộ backend tests (`14/14 OK`) và frontend lint/tests (`0 lint errors`, `16/16 files`, `210/210 tests passed`).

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
  - [x] Đặt ngôn ngữ mặc định site `nam-phuoc.localhost` sang `vi` (`System Settings.language = "vi"`) và kiểm tra `pnpm lint` (0 lỗi) + `pnpm test` (**210/210 passed**).
- [x] **P4.7 Tinh gọn trường hiển thị trên Form cho toàn bộ DocType**
  - [x] Tạo danh sách trường trọng tâm (`DOCTYPE_VISIBLE_FIELDS` trong `field-visibility.ts`) cho các DocType ERPNext/Frappe nhiều trường thừa (`Asset`: 82 → ~19 trường, `User`: 100+ → 11 trường, `Asset Maintenance`, `Asset Maintenance Log`) và ẩn trường hệ thống `amended_from` / `naming_series` trên tất cả DocType.
  - [x] Bật `allow_on_submit = 1` cho các trường mô tả công trình/thiết bị PAAMS trên `Asset` (`paams_loai_cong_trinh`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_serial_no`) + chạy `bench migrate` + `export-fixtures`.
  - [x] Kiểm tra `pnpm lint` (0 lỗi), `pnpm test` (**210/210 passed**), `bench run-tests` (**24/24 passed**) và push lên PR #2.

---

## Phase 5 — Audit Remediation & Data Model Refactor (P0 → P2) — HOÀN THÀNH

> Khắc phục toàn bộ các điểm thiếu/sai/đứt gãy từ báo cáo thẩm định Ban Lãnh đạo UBND & Solution Architect ([report/paams-business-architecture-audit.md](../../report/paams-business-architecture-audit.md)).

- [x] **P5.1 (P0) Sửa lỗi Cron Review, chống spam & bổ sung Scanners P2**
  - [x] Nâng cấp `paams.review.common.create_task_ex` trả về `(task_name, is_new)`, chặn spam `Notification Log` hằng ngày lên `PAAMS Leader` ở `scan_lease_expiry` & `scan_maintenance_due`.
  - [x] Sửa `scan_cpi_milestone` (mốc cố định `add_months(ngay_bat_dau, 57)`) và `scan_idle_land` (dùng `PAAMS Land Parcel.vacant_since_date` thay cho `modified` và mốc cố định `vacant_since + idle_days`) — triệt tiêu bug đẻ trùng task mỗi ngày.
  - [x] Đặt `han_hoan_thanh = get_last_day(ref_date)` và `nguoi_phu_trach` trên `PAAMS Inventory Campaign`; thêm hook tự đóng `PAAMS Review Task` khi đợt kiểm kê `Hoan_Thanh` hoặc sự cố đã xác minh không cần sửa.
  - [x] Bổ sung 2 job quét P2 vào `paams.review.tasks` & `hooks.py`: `scan_overdue_rent` (nợ tiền thuê quá hạn) và `scan_60_day_deadlines` (mốc 60 ngày thu hồi & 60 ngày khắc phục bỏ hoang Đ.24).
- [x] **P5.2 (P0) Chuẩn hóa Workflow phê duyệt & Chốt chặn pháp lý**
  - [x] Cập nhật Workflow `Vòng đời hợp đồng` (`PAAMS Land Lease`): `Dự thảo → Chờ duyệt ký (Land Officer) → Hiệu lực (Leader duyệt ký)` và `Hiệu lực → Chờ duyệt thanh lý (Land Officer) → Thanh lý (Leader duyệt)`.
  - [x] Thêm Workflow `Duyệt kế hoạch bảo trì lớn` cho `Asset Maintenance` (vượt `PAAMS Settings.big_plan_threshold` bắt buộc trình `PAAMS Leader` duyệt).
  - [x] Khóa `before_submit` trên `PAAMS Land Violation`: chặn `PAAMS Leader` ban hành QĐ xử phạt khi vượt trần thẩm quyền cấp xã (`Escalate_To_Provincial_Chairman`) và chặn xử phạt trên thửa `Origin_Unverified` / `Encroached_Pre2014` chưa hoàn thành `PAAMS Land Origin Review`.
  - [x] Siết chặt `PAAMS Land Lease`: chỉ cho thuê thửa `Active_5Percent_Fund` + `Vacant_Clean`, đọc `MAX_LEASE_YEARS` từ `PAAMS Legal Policy`, tự sinh `rent_schedule` theo năm, bắt buộc kiểm tra kép (nợ = 0 + `PAAMS Lease Handover` đã Submit) khi thanh lý; tự chuyển `Expired_Unreturned` khi hết hạn chưa bàn giao/còn nợ.
  - [x] Khóa thẩm quyền duyệt chuyển thiết bị sang `Đã thanh lý` trên `Asset` chỉ dành cho `PAAMS Leader` / `PAAMS Admin`.
- [x] **P5.3 (P1) Hoàn thiện `Asset Conversion`, `PAAMS Incident`, Dời lịch & QR**
  - [x] Hoàn thiện `PAAMS Land Status Change`: tự sinh bản ghi `Asset` khi `chuyen_sang_cong_trinh = 1` và liên kết `converted_asset`, tự mở `PAAMS Land Origin Review` khi `Encroached_Pre2014`, chặn biến động khi đang có HĐ hiệu lực, và bổ sung `on_cancel` hoàn lại trạng thái/diện tích thửa đất.
  - [x] Sửa `PAAMS Incident` sinh đợt bảo trì đột xuất (`Asset Maintenance Log`) và liên kết vào `bao_tri_dot_xuat` để chảy chung luồng D2.3 & D2.4.
  - [x] Đồng bộ `paams_ngay_du_kien_moi → due_date` trong `validate_maintenance_log` và sửa `paams_qr_code_url` trỏ đúng route React UI (`/#/equipment?search=...`, `/#/infra?search=...`).
- [x] **P5.4 (P2) Chuẩn hóa Data Model & Custom Fields**
  - [x] `PAAMS Land Parcel`: thêm `vacant_since_date`, `vi_tri_mo_ta`, `failed_auction_count` (read-only), đồng bộ 2 chiều `is_rice_land` theo `loai_dat`.
  - [x] `PAAMS Land Lease`: thêm `so_hop_dong`, `tu_dau_gia` (`Link → PAAMS Land Auction`), `ben_thue_lessee` (`Link → PAAMS Lessee`, chặn người bị cấm ĐG), `dien_tich_cho_thue`, nâng `sdt_ben_thue` & `dia_chi_ben_thue` lên `permlevel=1`.
  - [x] `PAAMS Land Auction`: tự tính `gia_khoi_diem` từ `bang_gia × he_so_k × dien_tich`, tính `failed_auction_count` tự động từ DB (`read_only=1`), bổ sung `ngay_to_chuc`, `so_qd_phe_duyet_pa`, `so_qd_cong_nhan_kq`.
  - [x] `PAAMS Land Violation`: thêm `dien_tich_vi_pham_m2` (validate `<= parcel.dien_tich`, tự quy đổi `ha`), `ngay_lap_bien_ban`, `so_quyet_dinh_xu_phat`, `trang_thai_chap_hanh`, `so_bien_lai_nop_phat`.
  - [x] `Asset` Custom Fields: đặt `paams_loai` `reqd=1`, `paams_muc_xuong_cap` `read_only=1`, bổ sung `paams_dia_chi`, `paams_don_vi_quan_ly`, `paams_model`, `paams_nguon_hinh_thanh` + export `fixtures/custom_field.json`.
- [x] **P5.5 (P1/P2) Hoàn thiện Frontend Routes, Sidebar, Labels & Kiểm thử**
  - [x] Bổ sung 9 màn hình còn thiếu trong `AppRoutes.tsx` & `nav-items.ts`: `/condition-assessments`, `/asset-movements`, `/audit-logs` (P1) và `/land-lessees`, `/land-origin-reviews`, `/land-inspections`, `/land-handovers`, `/land-price-tables`, `/land-k-factors` (P2); cập nhật `field-visibility.ts` & `labels-vi.ts`.
  - [x] Đồng bộ `require/README.md` về mốc thời hạn thuê tối đa 10 năm theo Luật Đất đai 2024.
  - [x] Bổ sung bộ test `test_phase5_audit_remediation.py` và kiểm chứng toàn bộ: `bench migrate` + `export-fixtures` OK, **29/29 backend tests OK**, frontend **0 lint errors, 16/16 files, 210/210 tests passed**.

---

## Phase 7 — Remediation theo báo cáo thẩm định `report/paams-full-review-2026.md`

> Trạng thái: **đã sửa code, CHƯA chạy `bench run-tests` / dựng Docker** (stack PAAMS không chạy khi sửa). Các mục P2.3, P2.5, P2.6, P2.7, P3.4 ở trên chỉ nên coi là "hoàn thành" sau khi bộ test dưới đây xanh và người có chuyên môn pháp lý xác nhận ngưỡng/hệ số.

- [x] **P0-01/02 Đấu giá:** `du_phien`, `so_nguoi_dang_ky_hop_le`, `so_nguoi_hop_le` = dự phiên + trả giá ≥ giá khởi điểm; `Thanh_Cong` cần ≥ 2; `ly_do_khong_thanh` + `window_12m_expires_on`; chỉ lý do điểm b K.6 Đ.125 mới cộng dồn cửa sổ 12 tháng; `Bo_Coc` không bị ghi đè; patch `backfill_auction_failure_reason`.
- [x] **P0-03 Hợp đồng:** bắt buộc `tu_dau_gia` hợp lệ (hoặc cửa sổ 12 tháng + số văn bản); kỳ thu theo chu kỳ tròn năm (HĐ 10 năm = 10 kỳ); `tien_dat_coc_doi_tru`/`so_tien_thuc_nop`; lưu lại HĐ cũ không còn ghi đè trạng thái thửa.
- [x] **P0-04 Thu hồi:** luôn tính lại T1/T2/P khi Draft; `dien_tich_thu_hoi`; `on_submit`/`on_cancel` (thanh lý HĐ `Thu_Hoi`, giảm quỹ 5%, đóng task, Audit Log); bỏ quyền `submit` của Land Officer.
- [x] **P0-05 Xử phạt:** `he_so_chu_the` (Tổ chức ×2), `so_loi_phai_nop`; `CHECK_3/4/5` trong `compliance.py` kiểm thật. **Chưa làm:** bảng khung phạt theo bậc diện tích (cần dữ liệu pháp lý đã xác nhận).
- [x] **Phân quyền:** `paams_core/permissions.py` (`require_paams_user`, `get_list_all`, `count_permitted`) áp cho `api.py`, `reports.py`, `get_footprint_stats`, `run_precheck`; `User` chỉ đọc được bởi Leader/Admin; RAG lấy phạm vi địa bàn từ User Permission, validate embedding, nhúng query đã che PII.
- [x] **PII/AI:** che tên/địa chỉ bên thuê trong digest, regex SĐT có biên, gateway kiểm `X-Paams-Token` (`PAAMS_GATEWAY_TOKEN` / `paams_ai_gateway_token`).
- [x] **Số liệu:** helper `paams_core/rent.py` dùng chung dashboard + báo cáo; bảo trì lọc theo địa bàn; vi phạm "đang mở" loại hồ sơ đã chấp hành.
- [x] **Toàn vẹn:** `Chua_Co_Hash`, Audit Log khi thiếu tệp; validate mã tỉnh; workflow bảo trì dùng `frappe.db.get_value`.
- [x] **Frontend:** `coerceFieldValue` trong `schema-helpers.ts` ép `Check`/số trước khi POST (7/7 test `schema-helpers` xanh).
- [ ] **Còn lại:** input Child Table trên React (`bidders`, `rent_schedule`); bảng khung phạt; chạy `bench migrate` + `bench run-tests --app paams` + dựng Docker clean-install; kiểm 2 user khác địa bàn.
