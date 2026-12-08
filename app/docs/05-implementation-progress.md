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

## Phase 2 — Pháp lý 2026 toàn diện (`DOC.md` v2.3 — kế hoạch tiếp theo)
- [ ] `PAAMS Legal Policy` (`Legal Rule Versioning` cho mốc 2027), `PAAMS Lessee`, Bảng giá & Hệ số K, `PAAMS Land Auction` + `PAAMS Auction Bidder`, `PAAMS Land Origin Review`, `PAAMS Land Recovery`, `PAAMS Land Violation` (Xã vs Phường `×2`, trần 250tr/500tr), `Compliance Pre-check` 6 chốt chặn, RAG `paams_chunk`.
