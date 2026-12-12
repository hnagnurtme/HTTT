# 10. Kế hoạch sửa lỗi và cải thiện giao diện PAAMS

Nguồn: phát hiện thật của 5 agent chụp màn (`docs/demo/*/README.md`, mục "Màn lỗi/giới hạn") và `docs/demo/KICH-BAN-DEMO.md` mục 4. Mỗi mục dưới đây ghi **bằng chứng**, **nguyên nhân** và **cách kiểm**. Nguyên nhân chưa đọc hết mã được gắn `[CẦN KIỂM]`: phải xác nhận bằng cách đọc mã hoặc tái hiện trước khi sửa.

Mã đã đọc để lập kế hoạch: `app/frontend/src/features/doctype/components/DocTypeFormModal.tsx`, `lib/schema-helpers.ts`, `src/api/doctype.api.ts`, `app/paams/paams/paams_core/api.py`, `permissions.py`, `setup/install.py` (workflow), `dat_cong_ich/doctype/paams_land_lease/paams_land_lease.py`.

## 0. Nguyên tắc sắp xếp

1. **Toàn vẹn và phân quyền trước, giao diện sau.** Lỗ hổng cho phép bỏ qua Lãnh đạo là lỗi nghiệp vụ, không phải lỗi thẩm mỹ.
2. **Sửa ở backend rồi mới ẩn ở frontend.** Ẩn nút không phải biện pháp kiểm soát.
3. **Mỗi lỗi một test hồi quy** trong `paams/paams/**/test_*.py` hoặc `frontend` (`vitest`). Phase 7 ghi bộ test chưa được chạy lại, nên bước đầu tiên là chạy cả bộ để biết nền hiện tại.
4. **Không sửa cùng lúc nhiều lỗi chung một file.** Chia theo nhóm file ở mục 7 để chạy song song được.

## 1. Chặn trước: dựng đường cơ sở (0,5 ngày)

| Việc | Cách làm | Kết quả |
|---|---|---|
| Chạy bộ test backend | `bench --site nam-phuoc.localhost run-tests --app paams` trong container `backend` | Danh sách test đang đỏ trước khi sửa |
| Chạy bộ test frontend | `pnpm lint && pnpm test` trong `app/frontend` | Đường cơ sở UI |
| Kiểm trigger bất biến có trong DB | Truy vấn `pg_trigger` trên DB site (đọc, không sửa) | Trả lời được câu "nhật ký có bất biến thật không" |
| Đóng băng dữ liệu demo | Sao lưu DB trước khi sửa (`bench backup`) | Khôi phục được nếu migrate hỏng |

## 2. P0: lỗi toàn vẹn và phân quyền (làm trước)

### P0-1. Địa chính tự kích hoạt hợp đồng, bỏ qua Lãnh đạo
- **Bằng chứng:** A1, `HD-2026-0027`, ảnh `46-land-leases-officer-bam-submit-truc-tiep.png`. Địa chính bấm "Phê duyệt / Kích hoạt" trên hợp đồng `Dự thảo` thì thành `Hiệu lực`.
- **Nguyên nhân (đã đọc):** nút gọi `frappe.client.submit` trực tiếp (`doctype.api.ts:118`), hiển thị cho mọi bản ghi `docstatus=0` của DocType submittable (`DocTypeFormModal.tsx:104`). Workflow `Vòng đời hợp đồng` chỉ kiểm quyền khi trạng thái workflow đổi. `[CẦN KIỂM]` Frappe có để submit đi qua mà không đổi `workflow_state` hay không. Có thể kiểm bằng tái hiện qua API với phiên `diachinh@`.
- **Sửa:**
  1. Backend: thêm `before_submit` trong `paams_land_lease.py` bắt buộc `workflow_state == "Hiệu lực"` và người submit có role `PAAMS Leader`/`PAAMS Admin`; áp dụng cùng mẫu cho `PAAMS Land Violation`, `PAAMS Land Recovery`, `PAAMS Land Auction` (đã có chặn một phần, rà lại).
  2. Frontend: với DocType có workflow đang bật, **không hiện nút Submit chung**; hiện các nút hành động theo `frappe.model.workflow.get_transitions` (xem P1-1).
- **Kiểm:** test backend: `diachinh@` gọi submit hợp đồng `Dự thảo` → `PermissionError`. `lanhdao@` đi đúng chuỗi → thành công.
- **Công sức:** 0,5 ngày backend + test.

### P0-2. Trường "Trạng thái phê duyệt" sửa tay, nhảy cóc trạng thái
- **Bằng chứng:** A1: chọn tay `workflow_state` rồi Lưu; vẫn sửa được sau khi `Hiệu lực`; dropdown lẫn trạng thái ngoài workflow.
- **Nguyên nhân `[CẦN KIỂM]`:** trường `workflow_state` hiển thị như Link thường (`field-visibility.ts`/`DocTypeFieldInput.tsx`).
- **Sửa:** đặt `workflow_state` là chỉ đọc trên form React (`isFieldDisabled`); thay đổi trạng thái chỉ qua nút hành động workflow (P1-1). Server giữ chặn transition sai.
- **Kiểm:** form không còn điều khiển sửa `workflow_state`; thử POST trực tiếp đổi trạng thái sai vẫn bị chặn.
- **Công sức:** 0,25 ngày, làm cùng P1-1.

### P0-3. Địa chính tự submit Xác minh nguồn gốc, mở khóa xử phạt
- **Bằng chứng:** A2 (`XM-2026-0005`, `VP-2026-0005`).
- **Sửa:** rà quyền `submit` của `PAAMS Land Origin Review` trong permissions (`setup/install.py` hoặc JSON DocType): chỉ `PAAMS Leader`/`PAAMS Admin`. Cùng cách đã làm cho Thu hồi (Phase 7 đã bỏ `submit` của Land Officer). `[CẦN KIỂM]` có phải quyết định nghiệp vụ hay không: Địa chính lập, Lãnh đạo duyệt kết luận nguồn gốc là hợp lý theo `01-business-model` mục 3.
- **Kiểm:** test quyền; `diachinh@` submit → bị chặn.
- **Công sức:** 0,25 ngày.

### P0-4. Dashboard `/home` lỗi với cán bộ
- **Bằng chứng:** D, B: `diachinh@` báo `does not have doctype access ... Asset Maintenance Log`; `csvc@` báo `... PAAMS Land Lease`. Mọi KPI về 0.
- **Nguyên nhân (đã đọc):** `get_dashboard_summary` (`paams_core/api.py:20`) gọi `get_list_all` trên cả đất lẫn tài sản mà không xét role; DocType không có quyền đọc thì ném lỗi, cả API đổ.
- **Sửa:** bọc từng khối KPI trong kiểm `frappe.has_permission(doctype, "read")`; khối không có quyền trả `null` và frontend ẩn thẻ đó thay vì lỗi toàn trang. Làm tương tự cho `reports.py`.
- **Kiểm:** test gọi API bằng `csvc@` và `diachinh@` → trả JSON có các khối rút gọn, không ném lỗi; `HomePage.tsx` hiển thị phần có quyền.
- **Công sức:** 0,5 ngày (backend + `HomePage.tsx`).

### P0-5. Nhật ký bất biến chưa được chứng minh
- **Bằng chứng:** D, C: `/audit-logs`, `/ai-footprint` vẫn hiện Tạo/Sửa/Xóa; chưa kiểm trigger trong DB.
- **Sửa:**
  1. Kiểm `pg_trigger` (mục 1). Nếu thiếu, chạy `ensure_audit_immutability_trigger` (`install.py`) qua `bench migrate`/hook cài đặt.
  2. Frontend: các DocType nhật ký (`PAAMS Audit Log`, `PAAMS AI Footprint`) là **chỉ đọc**: ẩn nút Tạo/Sửa/Xóa. Thêm cờ `readOnlyDocTypes` trong `DocTypeListPage`/`FormModal`.
  3. Backend: bỏ quyền `write`/`delete` khỏi mọi role (kể cả System Manager) ở cấp DocType; chỉ ghi qua hàm nội bộ.
- **Kiểm:** test cố `UPDATE`/`DELETE` bằng SQL qua `frappe.db.sql` → lỗi trigger; UI không còn nút.
- **Công sức:** 0,5 ngày.

## 3. P1: chức năng thiếu làm demo không đầy đủ

### P1-1. Nút hành động Workflow (Trình ký, Duyệt, Trả lại, Thanh lý)
- **Bằng chứng:** A1, B: UI không có nút; phải chọn tay trường trạng thái.
- **Sửa:** component `WorkflowActions` trong `features/doctype/components/`:
  - gọi `frappe.model.workflow.get_transitions` cho bản ghi, hiển thị mỗi transition người dùng được phép thành một nút (nhãn tiếng Việt từ `Workflow Action Master`);
  - bấm → `frappe.model.workflow.apply_workflow`;
  - thay nút "Phê duyệt / Kích hoạt" chung (`DocTypeFormModal.tsx:142`) khi DocType có workflow bật.
- **Áp dụng cho:** `PAAMS Land Lease` (Vòng đời hợp đồng), `Asset Maintenance` (Duyệt kế hoạch bảo trì lớn).
- **Kiểm:** vitest cho `WorkflowActions` (mock transition); chạy tay chuỗi Dự thảo → Chờ duyệt ký → Hiệu lực với 2 tài khoản.
- **Công sức:** 1–1,5 ngày. Đây là mục giá trị nhất cho demo.

### P1-2. Nhập bảng con (Child Table) trên React
- **Bằng chứng:** thiếu `bidders` (đấu giá), `rent_schedule` (hợp đồng, đã có tự sinh một phần), `Assets` (điều chuyển), `Maintenance Tasks` (kế hoạch bảo trì), `PAAMS Inventory Item` (kiểm kê), `PAAMS Document Link` (tài liệu). Nguyên nhân (đã đọc): `Table` nằm trong `LAYOUT_FIELDTYPES` bị bỏ qua (`schema-helpers.ts:13`).
- **Sửa:** component `ChildTableEditor` dùng metadata của DocType con (`getdoc`/`useDocType` đã có): bảng có thêm/xóa dòng, mỗi ô dùng lại `DocTypeFieldInput`; `coerceFieldValue` áp cho từng dòng; payload gửi dưới dạng mảng lồng nhau.
- **Thứ tự theo giá trị demo:** (1) `bidders` (mở được ca đấu giá "Thành công", bỏ cọc, người bị cấm), (2) `Maintenance Tasks`, (3) `Assets` của điều chuyển, (4) `PAAMS Inventory Item` (ghi Khớp/Sai lệch/Không tìm thấy), (5) `PAAMS Document Link`.
- **Kiểm:** vitest `schema-helpers` + `ChildTableEditor`; chạy lại kịch bản A2 "đấu giá Thành công với ≥ 2 người".
- **Công sức:** 2–3 ngày (khung chung 1,5 ngày, mỗi DocType thêm ~0,25 ngày).

### P1-3. In tem QR và đường dẫn QR
- **Bằng chứng:** B: không có nút in; đường dẫn `#/equipment?search=<mã>` mở danh sách không lọc.
- **Sửa:** nút "In tem QR" ở form thiết bị, gọi `paams.tai_san.qr.get_qr_svg` và mở cửa sổ in tem 50×30 mm (CSS `@page`). Sửa `search` query param trong `/equipment` và `/infra` để lọc theo mã.
- **Kiểm:** quét/mở link → danh sách chỉ còn 1 thiết bị; in thử ra PDF.
- **Công sức:** 0,5 ngày.

### P1-4. Việc rà soát: mở hồ sơ gốc, bộ lọc mức độ
- **Bằng chứng:** C: `/review-tasks` không có liên kết hồ sơ gốc, không lọc mức, ô tìm chỉ khớp mã RT.
- **Sửa:** thêm cột "Hồ sơ gốc" dùng `ref_doctype`/`ref_name` làm liên kết sang route tương ứng; bộ lọc `level` và `status`; mở rộng tìm kiếm theo `ref_name`. Làm bản đồ DocType → route trong `nav-items.ts`.
- **Công sức:** 0,5–1 ngày.

### P1-5. Việc rà soát bảo trì đột xuất lệch hạn, không có người phụ trách; đợt dời lịch không submit được
- **Bằng chứng:** B mục 7, 6: hạn 01/03/2027, loại Preventive, `RT-2026-00054` không có người phụ trách; `ACC-AML-2026-00016` không submit được.
- **Nguyên nhân `[CẦN KIỂM]`:** hook `PAAMS Incident` tạo đợt bảo trì (`ket_luan = Can_Sua`) lấy hạn theo chu kỳ ERPNext thay vì "hôm nay"; `create_task` thiếu `nguoi_phu_trach`.
- **Sửa:** đặt `due_date = today` và `maintenance_type = Corrective` ở hook sự cố; gán `nguoi_phu_trach` bằng người báo/Asset Officer của địa bàn. Điều tra lý do không submit (`validate_maintenance_log`).
- **Kiểm:** test `test_phase5_audit_remediation.py`/`test_phase3_extensions.py` bổ sung ca này.
- **Công sức:** 0,5–1 ngày.

## 4. P2: logic nghiệp vụ và dữ liệu

| # | Lỗi | Bằng chứng | Sửa | Công sức |
|---|---|---|---|---|
| P2-1 | Đấu giá không kiểm Bảng giá/Hệ số K khớp thửa | A2 (`DG-2026-0002` dùng K Bình An cho thửa Mỹ Hòa) | Validate: `bang_gia`/`he_so_k` cùng địa bàn và năm với thửa; sửa seed | 0,5 ngày |
| P2-2 | Xử phạt: chưa có luồng chuyển tỉnh, mức cơ bản nhập tay | A2 | Thêm trạng thái `Chuyen_Tinh` với nút "Lập hồ sơ trình tỉnh"; bảng khung phạt theo bậc diện tích cần **dữ liệu pháp lý đã xác nhận**, **chưa làm khi chưa có** | 1 ngày (phần luồng) |
| P2-3 | Kiểm tra đất lúa chỉ gắn cờ, không có nút tạo hồ sơ xử phạt | A2 | Nút "Lập hồ sơ xử phạt" tạo `PAAMS Land Violation` nháp điền sẵn thửa | 0,5 ngày |
| P2-4 | Hợp đồng quá hạn vẫn `Hiệu lực` | A1 (`HD-2026-0001`) | Quyết định nghiệp vụ: scanner chỉ nhắc, không tự đổi (đúng nguyên tắc 2). Chỉ cần **hiển thị cờ "Quá hạn"** trong danh sách; không tự thanh lý | 0,25 ngày |
| P2-5 | Danh sách `movements`, `plans`, `logs` không lọc theo Thôn Hà Nam | B mục 8 | Kiểm User Permission trên `Asset Movement`, `Asset Maintenance`, `Asset Maintenance Log`; thêm Custom Field `location` nếu thiếu | 0,5–1 ngày |
| P2-6 | `lanhdao@` mở được `#/audit-logs`, `#/legal-policies`, `#/locations` dù sidebar không hiện | D | Quyết định: hoặc thêm mục vào sidebar của Lãnh đạo (chỉ đọc), hoặc siết `RequireRole`. Khuyến nghị: Lãnh đạo xem nhật ký là hợp lý, ghi rõ chỉ đọc | 0,25 ngày |
| P2-7 | `/users` không hiện role và User Permission | D | Thêm bảng con Roles và User Permission (dùng `ChildTableEditor` P1-2) hoặc liên kết sang Desk | 1 ngày |
| P2-8 | Model embedding `gemini-embedding-001` khi đang On-Premise | D, C | Thêm cấu hình embedding cục bộ (Ollama `bge-m3` 1024 chiều khớp `vector(1024)`) hoặc ghi rõ giới hạn. `[CẦN KIỂM]` chiều vector | 1 ngày |
| P2-9 | Digest "AI Gateway" ghép câu theo quy tắc, không gọi LLM | C | Quyết định: giữ (rẻ, tất định) nhưng đổi nhãn "Nguồn" cho trung thực, hoặc gọi LLM thật ở `/v1/digest` | 0,5–1 ngày |
| P2-10 | Legal Policy chưa có phiên bản 2027 | D | Thêm bản ghi mẫu `effective_from = 2027-03-01` để minh họa versioning | 0,25 ngày |

## 5. P3: cải thiện giao diện và thông báo lỗi

| # | Vấn đề | Sửa | Công sức |
|---|---|---|---|
| P3-1 | Cột "Trạng thái" theo `docstatus`, mọi bước workflow thành "Dự thảo/Đã duyệt" (`getStatusBadge`, `schema-helpers.ts:148`) | Ưu tiên `workflow_state` nếu có, ánh xạ màu theo trạng thái | 0,5 ngày |
| P3-2 | `__user` mặc định ở "Người đánh giá", "Người báo cáo" gây lỗi lưu (B) | Thay mặc định `__user` bằng `frappe.session.user` thật ở frontend (`DocTypeFieldInput`) hoặc đặt default trong DocType | 0,25 ngày |
| P3-3 | Lỗi thô: `UniqueViolation` kèm CCCD; lỗi quyền tiếng Anh (A1) | Mở rộng `extractFrappeError`: nhận `UniqueViolation` → "Số CCCD đã tồn tại", `PermissionError`/`does not have doctype access` → "Bạn không có quyền …"; **không** hiển thị giá trị nhạy cảm trong thông báo | 0,5 ngày |
| P3-4 | Hiện trạng và lý do không thành hiển thị mã thô (A1, A2) | Bổ sung `labels-vi.ts` cho `ly_do_khong_thanh`, `physical_status`, mọi Select còn thiếu; thêm test kiểm không còn mã thô | 0,5 ngày |
| P3-5 | Nút Sửa/Xóa/Thêm hiện cho role không có quyền (A1, A2) | Đọc quyền thật bằng `frappe.client.has_permission` hoặc `frappe.desk.form.load.getdoc` (`permissions`) và ẩn nút | 0,5 ngày |
| P3-6 | Cột "Ngày đến hạn" bị cắt, phải cuộn ngang, không có nhãn ≤ 15 ngày (B) | Ưu tiên cột, thêm chip "≤ 15 ngày"/"Trễ hạn" | 0,5 ngày |
| P3-7 | Locations là danh sách phẳng, không có cây (D) | Dựng cây Xã → Thôn bằng `lib/tree.ts` (đã có) | 0,5 ngày |
| P3-8 | Huy hiệu "Dự thảo" hiện trên form User, Legal Policy, Audit Log; ô "Thời điểm" của audit log trống trong form (D) | Chỉ hiện huy hiệu cho DocType submittable; sửa ánh xạ trường thời điểm | 0,25 ngày |
| P3-9 | Hai site cùng khuôn seed khó chứng minh cô lập (D) | Làm seed khác nhau về số lượng và tên (tham số hóa theo `domain`), không chỉ tên thôn | 0,5 ngày |

## 6. Lộ trình đề xuất

| Giai đoạn | Nội dung | Thời gian ước | Ghi chú |
|---|---|---|---|
| **Trước demo ngày mai** | Chỉ **P0-1 (guard backend), P0-4, P3-2** nếu kịp, cộng việc dọn kịch bản | 0,5–1 ngày | Mục tiêu: không còn bấm nhầm là hỏng quy trình và không còn khung đỏ trên dashboard |
| Tuần 1 | Mục 1 đường cơ sở, P0-2, P0-3, P0-5, P1-1 | 3–4 ngày | Xong là workflow hợp đồng demo live được |
| Tuần 2 | P1-2 (khung + `bidders`), P1-3, P1-4, P1-5 | 4–5 ngày | Mở được ca đấu giá thành công, kiểm kê |
| Tuần 3 | P2 và P3 | 5–6 ngày | Chỉnh nghiệp vụ và hoàn thiện giao diện |

Tổng khoảng 3 tuần cho một người. Con số là ước lượng thô, chưa tính thời gian xử lý khi test hiện tại đỏ.

## 7. Chia việc cho subagent (mỗi nhóm file tách nhau)

| Nhóm | File chính | Mục |
|---|---|---|
| **Backend quyền và workflow** | `paams_land_lease.py`, `paams_land_violation.py`, `paams_land_recovery.py`, `setup/install.py`, `paams_core/api.py`, `reports.py` | P0-1, P0-3, P0-4, P0-5 (backend), P2-1, P2-5 |
| **Frontend workflow và form** | `features/doctype/components/*`, `lib/schema-helpers.ts`, `api/doctype.api.ts` | P0-2, P0-5 (UI), P1-1, P1-2, P3-1, P3-2, P3-5 |
| **Frontend màn riêng** | `pages` `review-tasks`, `equipment`, `home`, `locations` | P1-3, P1-4, P3-6, P3-7, P0-4 (UI) |
| **Nhãn và lỗi tiếng Việt** | `lib/labels-vi.ts`, `extractFrappeError`, `i18n/locales` | P3-3, P3-4, P3-8 |
| **AI và seed** | `app/ai-gateway`, `paams/ai/*`, `demo/seed.py` | P2-8, P2-9, P2-10, P3-9 |

Hai nhóm frontend đầu cùng sửa vùng `features/doctype`, nên chạy **tuần tự** hoặc dùng worktree riêng rồi merge. Các nhóm còn lại độc lập.

## 8. Rủi ro

- **Sửa quyền làm vỡ test cũ.** Chạy bộ test sau mỗi mục P0.
- **Chuyển Submit sang workflow** có thể làm hỏng seed (`seed.py` tạo hợp đồng bằng submit trực tiếp). Cần chạy lại seed trên site thử trước khi áp dụng lên site demo.
- **`bench migrate` trên site demo** có thể đổi dữ liệu. Sao lưu trước (mục 1).
- **Dữ liệu `DEMO-` do 5 agent tạo** lẫn trong site: nên dọn hoặc dựng lại site sạch trước khi sửa.
- **Ngưỡng pháp lý** (P2-2) không được tự bịa bảng khung phạt; chờ dữ liệu đã xác nhận.

## 9. Quyết định cần người phụ trách chốt

1. **Địa chính có quyền submit Xác minh nguồn gốc không?** (P0-3, khuyến nghị: không)
2. **Lãnh đạo có thấy `/audit-logs`, `/legal-policies`, `/locations` trong sidebar không?** (P2-6, khuyến nghị: có, chỉ đọc)
3. **Digest AI Gateway giữ rule-based hay gọi LLM thật?** (P2-9)
4. **Embedding dùng Gemini hay cục bộ?** (P2-8) Quyết định này quyết định câu trả lời "dữ liệu có rời mạng nội bộ không".
5. **Sửa trước demo ngày mai hay chỉ nói thẳng hạn chế?** Khuyến nghị: chỉ làm P0-1, P0-4, P3-2 trước demo; còn lại sau.

## 10. Trạng thái thực hiện (cập nhật 2026-12-13)

Đã làm xong và kiểm bằng test: P0-1 đến P0-5, P1-1 đến P1-5, P2-1, P2-3 đến P2-10 (P2-8 một phần), P3-1 đến P3-9.
Làm một phần: P2-2 (chỉ luồng `Chuyen_Tinh`; bảng khung phạt chưa làm vì cần dữ liệu pháp lý đã xác nhận), P2-8 (chiều vector của `bge-m3` chưa kiểm, cần `[CẦN KIỂM]`).
Chưa làm: tạo mới dữ liệu seed trên site đang chạy (các thay đổi P2-1, P2-10, P3-9 chỉ áp dụng khi seed lại), chưa commit.
Kiểm: vitest 282/282, lint 0 lỗi, backend 81 test với 5 lỗi nền cũ (`LinkValidationError: All Locations`), duyệt nhanh 12 trang bằng 3 tài khoản không có lỗi 5xx hay lỗi script.
