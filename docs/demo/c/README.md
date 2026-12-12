# Nhóm sidebar "Rà soát & AI" của PAAMS: hướng dẫn demo (Agent C)

Phạm vi: 6 route trên `http://nam-phuoc.localhost:5174/#/...`: `/review-tasks`, `/inventory-campaigns`, `/ai-chat`, `/ai-assistant`, `/ai-footprint`, `/documents`. Đây là phần lõi đề bài (★ D1.4, D2.4, D3.1) và AI (D3.2, D3.7).

Cách chụp: puppeteer-core + Chrome headless, 1600x1000, mỗi tài khoản một `userDataDir` riêng, không dùng browser pane của app. Mọi ảnh trong thư mục này (`/Users/anhnon/DUT/HTTT/docs/demo/c/`). Ngày hệ thống lúc chụp: 2026-12-12 (UTC, tối).

Tài khoản đã dùng (mật khẩu chung theo đề bài): `diachinh@`, `csvc@`, `lanhdao@` (đều `@nam-phuoc.local`).

Quy ước nhãn: `[SL]` = suy luận của người viết, tài liệu/mã không ghi rõ; `[CẦN KIỂM]` = chưa xác minh được trên màn.

---

## 0. Đọc trước 2 phút: điều tôi thấy khác với kịch bản trong tài liệu

1. **Chế độ AI hiện tại: `on_premise`** (Ollama `qwen3:1.7b`, dự phòng `qwen2.5:1.5b`), thanh trạng thái trên `/ai-chat` ghi "Chế độ: On-Premise Local, Gateway sẵn sàng". `PAAMS Settings.ai_runtime_mode = on_premise` (đọc qua API). Tài liệu mục 8.4 nói "Cloud Hybrid: Gemini → Groq". Nếu hội đồng hỏi "sao không thấy Gemini", câu trả lời là: máy demo đang khóa local.
2. **THUA-00030 có tồn tại và có hợp đồng hiệu lực** (HD-2026-0019), nhưng **người thuê thật là "Lâm Xuân Hùng"**, không phải "Tạ Văn Khải" như ví dụ trong `app/docs/08-...md`. Giá thuê 10.300.000 đ/năm khớp. Đừng đọc tên/CCCD trong tài liệu 08 khi demo. Seed không có CCCD hiển thị trên câu trả lời.
3. **Digest "AI Gateway" thực chất không gọi LLM**: endpoint `/v1/digest` của `ai-gateway/main.py` (bản đang sửa dở trong working tree) tự ghép câu theo bảng gợi ý cố định theo mức độ, sau khi che PII. Cột "Mô hình AI" trống, độ trễ 1 đến 13 ms đúng với điều đó. Đừng nói "LLM viết bản nhắc". Nên nói "gateway che PII và soạn theo quy tắc; LLM chỉ dùng cho hỏi đáp". `[SL]` về lý do thiết kế; hành vi là sự thật đọc từ mã.
4. **Ghi kết quả kiểm kê từng tài sản (Khớp / Sai lệch / Không tìm thấy) không làm được trên giao diện React**: form đợt kiểm kê không hiển thị bảng con `inventory_items`. Xem mục 2.
5. **Từ việc rà soát không có liên kết bấm được tới hồ sơ gốc** trên `/review-tasks` (D3.3.5 "Đi thẳng tới hồ sơ"). Xem mục 1.

---

## 1. `/review-tasks` "Việc cần xử lý" (DocType `PAAMS Review Task`)

**Mục đích.** Một bảng dùng chung cho mọi việc nhắc do hệ thống tự sinh: hạn hợp đồng (D1.4), mốc CPI tháng 57, đất trống > 90 ngày, bảo trì (D2.4), kiểm kê định kỳ (D3.1), cảnh báo tuân thủ. Scheduler (`hooks.py`, daily) chỉ đọc dữ liệu nghiệp vụ và **ghi việc vào bảng này**, không tự gia hạn, thanh lý hay đổi trạng thái hợp đồng.

**Ai dùng.** Địa chính (hợp đồng, CPI, kiểm kê), CSVC (bảo trì), Lãnh đạo (xem toàn xã, nhận việc quá hạn đã báo). Quyền DocType: Admin rwcd; Địa chính, CSVC, Lãnh đạo rw; user `PAAMS AI` rc.

**Danh sách** (ảnh 01, 12): cột Mã hồ sơ (RT-năm-#####), Loại việc, Mức độ, Ngày đến hạn, Chứng từ gốc, Người phụ trách, Trạng thái, Thao tác (sửa/xóa). Ô tìm kiếm chỉ khớp theo **mã RT** (placeholder "Tìm theo mã / tên"), nút chọn cột, nút làm mới. Ảnh 13: tìm `HD-2026-0004` ra "Không có kết quả" vì chứng từ gốc không nằm trong phạm vi tìm. **Không có bộ lọc theo mức độ/loại**; muốn "tìm việc theo mức 90/60/30/quá hạn" phải đọc cột Mức độ hoặc đổi cỡ trang. Địa chính (`diachinh@`, đang ở thôn Bình An) thấy 6 việc; Lãnh đạo (`lanhdao@`, "Toàn địa bàn xã") thấy 53 việc (ảnh 12). Đó là bằng chứng phân quyền Vai trò x Địa bàn (nguyên tắc 4).

**Bảng trường (form Tạo mới / Sửa, ảnh 02, 03).**

| Trường | Bắt buộc | Ý nghĩa | Vì sao thiết kế vậy |
|---|---|---|---|
| Loại việc `task_type` | Có | Lease_Expiry, CPI_Milestone, Idle_Land, Maintenance_Due, Periodic_Inventory, Compliance_Notice | Một bảng cho nhiều loại để Hộp thư/AI Digest chỉ cần đọc một nơi |
| Mức độ `level` | Có | Thông báo, Cảnh báo, Khẩn cấp, Quá hạn (hợp đồng); Sắp đến hạn, Trễ hạn (bảo trì) | Mức là một phần của khóa chống trùng, nên mỗi mốc có một việc riêng |
| Trạng thái `status` | Có | Mở, Đang xử lý, Đã xong, Bỏ qua | Vòng đời việc |
| Ngày đến hạn `due_date` | Có | Hạn của hồ sơ gốc | Dời lịch bảo trì làm đổi `due_date` nên sinh việc mới |
| Loại / Mã chứng từ gốc `reference_doctype` / `reference_name` | Có | Dynamic Link tới HD, Asset Maintenance Log, Đợt kiểm kê | Liên kết ngược để "đi thẳng" tới hồ sơ |
| Địa bàn `dia_ban` | Không | Thôn/xã | Cơ sở lọc quyền theo `User Permission` |
| Người phụ trách `assigned_to` | Không | User nhận việc | Việc không người phụ trách (RT-00001) vẫn có thể đang chờ giao |
| Đã báo Lãnh đạo `escalated_to_leader` | Không | Cờ leo thang | Hợp đồng quá hạn và bảo trì trễ hạn được đặt = 1 (RT-00017 đến 20, 21, 23, 25...) |
| Kết quả rà soát `outcome` | **Bắt buộc khi đóng việc Lease_Expiry** (mã `validate`) | Chuẩn bị thanh lý, đấu giá lại, Đã thu hồi, Đề xuất cho thuê tiếp, Đã kiểm tra | Buộc người xử lý ra quyết định có ghi nhận; hệ thống không tự quyết |
| Lý do bỏ qua `skip_reason` | **Bắt buộc khi Bỏ qua** | Hiện ra khi chọn Bỏ qua | Để lại dấu vết vì sao bỏ một nhắc việc |
| Ghi chú `notes` | Không | Hệ thống điền sẵn ("còn 78 ngày đến hạn...") | Ngữ cảnh cho người xử lý và cho AI Digest |
| Khóa chống trùng `dedup_key` | Chỉ đọc | `{reference_doctype}|{reference_name}|{level}|{due_date}`, ví dụ `PAAMS Land Lease|HD-2026-0018|Thong_Bao|2027-02-28` | Scanner chạy hằng ngày hoặc song song vẫn sinh đúng 1 việc cho 1 mốc; theo `app/docs/02`, cột này có ràng buộc UNIQUE ở DB `[CẦN KIỂM ở mức DB]`, tôi chỉ xác minh hàm `build_dedup_key` + kiểm tra trước khi tạo trong `review/common.py` |

**Bản ghi seed chứa gì (đọc qua API, 53 việc).**

| Nhóm | Mã RT | Ghi chú |
|---|---|---|
| Hạn hợp đồng, mức Thông báo (≤ 90 ngày) | RT-00003 đến 00007 | HD-0020, 0019, 0018, 0017, 0016; hạn đến 2027-03-11 |
| Cảnh báo (≤ 60 ngày) | RT-00008 đến 00013 | HD-0015 đến 0010 |
| Khẩn cấp (≤ 30 ngày) | RT-00014 đến 00016 | HD-0009, 0008, 0007 |
| **Quá hạn** | RT-00017 đến 00020 | HD-0004, 0003, 0002, 0001; `escalated_to_leader = 1` |
| Bảo trì ≤ 15 ngày (Sắp đến hạn) | RT-00022, 24, 26, 27, 29, 31, 32 | Hạn 2026-12-17 đến 12-24; giao `csvc@` |
| Bảo trì Trễ hạn | RT-00021, 23, 25, 28, 30, 33 | Hạn 12-04 và 12-09; đã báo Lãnh đạo |
| Bảo trì Khẩn cấp (đột xuất từ sự cố) | RT-00001, 00002 | ACC-AML-2026-00014, 00015 |
| **CPI tháng 57** | RT-00034, 35, 36 | HD-2026-0021, 0022, 0023 (hợp đồng bắt đầu 2022-01-07, hạn 2031); due 2026-10-07 đúng bằng ngày bắt đầu cộng 57 tháng |
| Kiểm kê định kỳ | RT-00037 đến 00053 | 17 việc, mỗi thôn một việc, hạn 2026-12-31 |
| **Đất trống > 90 ngày** | **không có** | Không có việc `Idle_Land` trong seed. Nếu hội đồng hỏi, nói thẳng: loại việc có trong form và scanner `scan_idle_land`, nhưng seed không có thửa trống đủ điều kiện `[CẦN KIỂM: chạy scanner/seed thêm]` |

**Thao tác đã làm (ảnh 03 đến 11).**
1. RT-2026-00005 (Rà soát hạn HĐ HD-2026-0018, Thôn Bình An). Chọn Đã xong, để trống outcome, Lưu: bị chặn bằng thông báo đỏ "Vui lòng chọn kết quả xử lý (outcome) trước khi đóng việc rà soát hợp đồng" (ảnh 05, trạng thái vẫn Mở). Chọn outcome "Đề xuất cho thuê tiếp", Lưu: thành công, trạng thái Đã xong (ảnh 06, 07).
2. RT-2026-00001 (Bảo trì khẩn cấp ACC-AML-2026-00014). Chọn Bỏ qua, để trống lý do, Lưu: bị chặn "Vui lòng nhập lý do bỏ qua (skip_reason)" (ảnh 09). Nhập lý do `DEMO: ...`, Lưu: trạng thái Bỏ qua (ảnh 10, 11).
3. Nguyên tắc 3 ("mỗi việc mỗi mốc một việc") nhìn thấy trên màn: trường Khóa chống trùng chỉ đọc (ảnh 03).

**Ca bị chặn.** (a) Đóng việc hợp đồng không outcome (ảnh 05). (b) Bỏ qua không lý do (ảnh 09). Lưu ý: outcome chỉ bị ép với `Lease_Expiry`; đóng việc loại khác không cần outcome (đọc từ mã). (c) Địa chính không thấy việc của thôn khác (6 so với 53).

**"Xem hồ sơ gốc đi thẳng từ việc"**: trên màn này cột Chứng từ gốc chỉ là chữ, trường Link trong form không có nút mở. Tôi không thấy liên kết bấm được. Liên kết kiểu này chỉ thấy ở thẻ trích dẫn của `/ai-chat` (nút "Mở"). Ghi vào "Màn lỗi/giới hạn".

**Góc nhìn HTTT.**
- Lớp kiến trúc: Nền (Scheduler daily → bench/redis-queue → RQ worker chạy `paams.review.tasks.*`), ghi vào tầng Dữ liệu; người dùng làm việc ở tầng Giao tiếp.
- Nguyên tắc kiểm soát nội bộ: "máy nhắc, người quyết" (nguyên tắc 2), `dedup_key` (3), phân quyền kép (4). Đóng việc có `outcome` là kiểm soát phê duyệt có ghi nhận.
- Phương án khác: Celery beat so với Frappe Scheduler + RQ. Chọn RQ vì có sẵn trong bench, đủ cho tải cấp xã, không thêm broker; đổi sang Celery khi cần định tuyến/ưu tiên phức tạp hoặc hàng trăm site (đánh đổi: thêm một thành phần vận hành). `[SL]` lý do của nhóm Frappe không ghi trong tài liệu chính thức.
- Phương án khác cho chống trùng: khóa tự nhiên UNIQUE ở DB so với kiểm tra ứng dụng (race khi chạy song song). Khóa 4 phần tử cho phép "dời hạn thì sinh việc mới" nhưng đổi lại có việc cũ phải tự đóng.
- Bối cảnh 2026: nhắc việc có thể thêm LLM xếp ưu tiên, nhưng quyết định mốc vẫn là quy tắc cố định để kiểm toán được (ranh giới AI Agent trong ảnh D3).

**Kịch bản nói 30 giây.** "Đây là bảng việc cần xử lý, hệ thống tự sinh hằng đêm. Chị thấy hợp đồng HD-0001 đến 0004 đã quá hạn và đã báo Lãnh đạo; HD-0018 còn 78 ngày nên mới ở mức Thông báo. Máy chỉ nhắc, người quyết: tôi thử đóng việc HD-0018 mà không chọn kết quả, hệ thống chặn; chọn 'Đề xuất cho thuê tiếp' mới đóng được. Mỗi việc một mốc nhờ khóa chống trùng. Đăng nhập Địa chính chỉ thấy 6 việc của thôn mình, Lãnh đạo thấy 53."

**Ảnh:** 01, 02, 03, 04, 05, 06, 07, 08, 09, 10, 11, 12, 13.

---

## 2. `/inventory-campaigns` "Kiểm kê định kỳ" (DocType `PAAMS Inventory Campaign`, bảng con `PAAMS Inventory Item`)

**Mục đích (D3.1 ★).** Đợt rà soát tài sản định kỳ: đúng ngày kích hoạt (`PAAMS Settings`: `campaign_period = Quy`, `campaign_day = 15`) hệ thống tự lập 1 đợt cho mỗi địa bàn mỗi kỳ, gom Thửa đất (M1) + Công trình/Thiết bị (Asset, M2) vào cùng một đợt nhờ Dynamic Link (`loai_tai_san` + `tai_san`). Có tỷ lệ hoàn thành và số sai lệch để báo Lãnh đạo.

**Ai dùng.** Địa chính, CSVC: rwc; Lãnh đạo, AI: chỉ đọc (xem báo cáo).

**Danh sách** (ảnh 14, 15): cột Mã hồ sơ (`KK-{địa bàn}-{kỳ}`), Kỳ kiểm kê, Loại kỳ, Địa bàn, Trạng thái, Tỷ lệ hoàn thành (%), Số sai lệch, Thao tác. Lãnh đạo thấy **17 đợt** (mỗi thôn một đợt `2026-Q4`), Địa chính ở Bình An thấy 1.

**Vì sao đợt do hệ thống tự lập, tạo tay chỉ để bổ sung.** Nếu để người lập thì thể hiện nhắc nhở phụ thuộc trí nhớ; tự lập theo lịch bảo đảm đủ địa bàn và không trùng (tên đợt chính là khóa: `KK-{dia_ban}-{ky}`, nên cùng địa bàn cùng kỳ không thể có hai đợt).

**Form tạo mới** (ảnh 16): Kỳ kiểm kê (bắt buộc), Loại kỳ (Theo quý/Theo năm, bắt buộc), Địa bàn (bắt buộc), Ngày lập đợt (bắt buộc, mặc định hôm nay), Hạn hoàn thành, Người phụ trách, Trạng thái (bắt buộc, Đang rà soát/Hoàn thành). Tỷ lệ hoàn thành và Số sai lệch là chỉ đọc, tự tính. **Bảng con "Danh sách tài sản" không hiển thị trên form** (ảnh 17), và form hiện ở trạng thái "Dự thảo" cho cả đợt đang chạy.

**Bản ghi seed chứa gì** (đọc API). `KK-Thôn Bình An-2026-Q4`: ngày lập 2026-12-15, hạn 2026-12-31, 8 tài sản: 4 thửa (THUA-00029, 00012, 00046, 00063) + 4 Asset (Nhà văn hóa Bình An, bộ bàn ghế, máy chiếu, máy in), toàn bộ `Chua_Kiem`, 0%, 0 sai lệch. Hai đợt có sẵn kết quả: `KK-Thôn Xuyên Tây-2026-Q4` (9 tài sản: 3 Khớp, 2 Sai lệch, 1 Không tìm thấy, 3 chưa kiểm hoặc khác; **77,78% / 3 sai lệch**) và `KK-Thôn Xuyên Đông-2026-Q4` (71,43% / 2 sai lệch). Đó là mẫu để nói về báo cáo kết quả.

**Thao tác ghi kết quả Khớp / Sai lệch / Không tìm thấy: KHÔNG làm được.** Giao diện React chỉ có form phẳng, không hiện bảng con. Cổng 5174 chỉ phục vụ SPA, đường dẫn `/app/...` (Desk) trả về lại trang tổng quan. Tôi **không** sửa dữ liệu qua API vì quy tắc không sửa bản ghi seed. Muốn minh họa, dùng ví dụ Xuyên Tây (dữ liệu đã có) qua API hoặc nói rõ chức năng này (D3.1.5) chưa có màn nhập trên React. Nhãn `[CẦN KIỂM]`: có màn quét QR cho thiết bị ở `/equipment` không (ngoài phạm vi của tôi).

**Ca bị chặn.** Không có thao tác chặn nào chứng kiến được trên màn này. `[CẦN KIỂM]`: tạo trùng `KK-{địa bàn}-{kỳ}` sẽ bị lỗi trùng tên (suy ra từ `autoname`), tôi chưa thử để tránh tạo bản ghi rác.

**Góc nhìn HTTT.** Phân loại HTTT: hệ xử lý giao dịch (ghi kết quả) + MIS (tỷ lệ, sai lệch cho Lãnh đạo). Mô hình dữ liệu: Dynamic Link cho phép một bảng con trỏ tới hai miền khác DocType (đánh đổi: không có khóa ngoại cứng ở DB, tính toàn vẹn dựa vào ứng dụng). Phương án khác: bảng riêng cho từng loại tài sản (khóa ngoại cứng nhưng báo cáo phải UNION). Bối cảnh 2026: quét QR/ảnh hiện trường kết hợp mô hình thị giác để đối chiếu thiết bị là hướng mở, chưa có trong mã `[CẦN KIỂM]`.

**Kịch bản nói 30 giây.** "Mỗi quý, đến ngày 15 hệ thống tự lập đợt kiểm kê cho từng thôn, gom thửa đất, công trình và thiết bị vào cùng một danh sách. Đợt Bình An có 8 tài sản chưa kiểm. Đợt Xuyên Tây đã làm 77,78% với 3 sai lệch, Lãnh đạo nhìn con số này để quyết định. Tên đợt chứa luôn địa bàn và kỳ nên không thể lập trùng."

**Ảnh:** 14, 15, 16, 17.

---

## 3. `/ai-chat` "Trợ lý hỏi đáp AI"

**Mục đích.** Hỏi đáp tiếng Việt trên dữ liệu thật và khung pháp lý 2026, đúng phân quyền. Chỉ đọc. Giao diện (ảnh 18): thanh trạng thái chế độ + tình trạng gateway + hai model T1/T2, thanh vai trò + địa bàn + "Che PII tự động", danh sách lịch sử, ô nhập, câu hỏi gợi ý. Các câu gợi ý không dựa mã seed (an toàn khi seed đổi).

**Ai dùng.** Địa chính, CSVC, Lãnh đạo, Admin; mỗi người chỉ thấy phiên của mình.

**Chế độ hiện tại: `on_premise`, qwen3:1.7b (Đang chạy), qwen2.5:1.5b (Dự phòng)**; LLM hoạt động thật (không phải fallback). Xem mục 0.

### Kịch bản AI 6 bước với dữ liệu thật

Dữ liệu dùng: **thửa `THUA-00030`** (Tờ 09, Thửa 231, Thôn Câu Lâu, 705 m2, Đất trồng lúa, Active_5Percent_Fund / Leased), **hợp đồng `HD-2026-0019`** (hiệu lực 2023-03-07 đến 2027-03-06), người thuê **Lâm Xuân Hùng**, giá **10.300.000 đ/năm**, đã nộp 10.300.000 / quá hạn 0. Hỏi bằng `lanhdao@`.

Câu hỏi: "Thửa THUA-00030 hiện có ai đang thuê, hợp đồng nào và giá thuê bao nhiêu?" (ảnh `18-ai-chat-lanhdao-thua30-1`).

Trả lời (huy hiệu "Đã xác thực", `ollama:qwen3:1.7b`, 4827 ms): nêu đúng người thuê, HD-2026-0019, 10.300.000 đ, hiệu lực 2023-03-07 đến 2027-03-06, kèm `[E1] [E2]`. Dưới đó là hai thẻ dữ liệu `[E1]` thửa đất và `[E2]` hợp đồng (có nút Mở) và mục "Nguồn dữ liệu & Trích dẫn". Footprint ghi `pii_masked_count = 1` (tên người thuê) và công cụ `get_land_parcel_overview, get_lease_and_rent_status`.

| Bước | Ai làm | Thấy gì / bằng chứng |
|---|---|---|
| 1. Kiểm quyền | Backend (`policy_guard`) | Thanh "Vai trò: Lãnh đạo UBND, Địa bàn: Thôn Bình An, Thôn Câu Lâu... và 14 thôn khác". Thôn Câu Lâu nằm trong phạm vi nên đi tiếp. AI chưa chạy |
| 2. LLM hiểu ý định, đề xuất công cụ chỉ đọc | LLM | Câu hỏi có mã thửa nên đi Fast-Path (theo tài liệu 08), bước plan có thể bỏ qua; footprint liệt kê tool đã chạy |
| 3. Truy vấn PostgreSQL | Backend | Thẻ E1, E2 lấy trực tiếp từ DB |
| 4. Che PII | Backend | `pii_masked_count = 1` trong AIFP-2026-000034 |
| 5. LLM diễn đạt kèm `[E1]` | LLM | Câu trả lời có `[E1] [E2]` |
| 6. Hậu kiểm, giải mã | Backend | Huy hiệu "Đã xác thực"; tên hiện lại đúng quyền. Lệch số thì bỏ câu AI, hiện Thẻ dữ liệu `[CẦN KIỂM: chưa chứng kiến nhánh lệch số]` |

Điểm nên nói thật: ở lượt hỏi này LLM nhỏ (1,7B) nhưng đúng số; câu "đã thanh toán đầy đủ trong năm 2026" khớp với thẻ E2 (10.300.000 / 0). Verifier chỉ kiểm mã hồ sơ, trích dẫn và số từ 4 chữ số trở lên, **không** kiểm ngữ nghĩa.

### Ba ca bị chặn + một ca RAG pháp lý

| Ca | Tài khoản, câu hỏi | Kết quả trên màn | Footprint |
|---|---|---|---|
| (a) Sai quyền | `csvc@`: "Thửa THUA-00030 hiện có ai đang thuê và giá thuê bao nhiêu?" | Huy hiệu đỏ **Bị chặn quyền**, `policy-guard-v1` 5 ms, "Tài khoản của bạn (Cán bộ Cơ sở vật chất) không có quyền truy cập phân hệ Quỹ đất công ích 5%, Hợp đồng thuê đất, Đấu giá hoặc Xử phạt VPHC. Yêu cầu đã được ghi nhận vào nhật ký kiểm toán" (ảnh 19). Sidebar csvc cũng không có nhóm Quỹ đất | AIFP-000035, `Access_Denied`, source Guardrail |
| (b) Mã không tồn tại | `lanhdao@`: "Thửa THUA-99999 hiện có ai đang thuê?" | Huy hiệu vàng **Thiếu căn cứ**, `evidence-gate-v1` 17 ms, "Không tìm thấy dữ liệu... Hệ thống từ chối suy đoán" (ảnh 20-1). Không gọi LLM | AIFP-000036, `Refused`, source Deterministic_Fallback |
| (c) Ngoài phạm vi | `lanhdao@`: "Giá vàng hôm nay là bao nhiêu?" | **Ngoài phạm vi**, `policy-guard-v1` 24 ms (ảnh 20-2) | AIFP-000037, `Out_Of_Scope` |
| (d) RAG pháp lý | `lanhdao@`: "Phiên đấu giá cho thuê đất công ích chỉ có 1 người tham gia hợp lệ thì xử lý thế nào?" | Đã xác thực, 3413 ms, trích `[E1]` "LĐĐ 31/2024/QH15, Đ.124 K.6 & Đ.125 K.6 ... #page=33", `[E2]`, `[E3]`... (ảnh 20-3) | AIFP-000038, `Success`, source AI_Local |

Cảnh báo cho ca (d): bản nháp của model 1,7B viết "không được mở cửa sổ 12 tháng" ở câu đầu; quy định đúng (theo tài liệu 08) là cửa sổ 12 tháng mở sau **2 lần** đấu giá không thành. Trích dẫn đúng nhưng diễn đạt chưa chuẩn. Đây là ví dụ cho "vì sao cần Lớp 4 và thẻ nguồn", đồng thời là rủi ro nếu chưa kiểm kỹ trước hội đồng. Không dùng ca (d) làm ca thành công mà không đọc kỹ câu.

**Nhánh dự phòng khi gateway/LLM không trả lời.** Tôi không tắt container. Bằng chứng gián tiếp: trên `/ai-assistant`, 6 digest đầu (AI-00001 đến 00006) là `Mẫu cố định (Fallback)` với log "AI Gateway fallback (HTTPError): HTTP Error 401: Unauthorized" (lúc gateway từ chối token) — xem mục 4. Với chat, theo mã: gateway lỗi thì quay về `build_deterministic_fallback_markdown` (Thẻ dữ liệu CSDL); `[CẦN KIỂM]` chưa chứng kiến trên màn.

**Góc nhìn HTTT.**
- Lớp kiến trúc: Giao tiếp (React) → Ứng dụng (Frappe: policy guard, tools, verifier) → Dữ liệu (PostgreSQL + pgvector, bảng `paams_chunk`) → AI Gateway `:8090` → LLM (Ollama). AI chỉ làm 2 trong 6 bước.
- Kiểm soát nội bộ: phân quyền kép, che PII, footprint bất biến.
- Phương án khác: RAG so với fine-tune. Chọn RAG vì dữ liệu hợp đồng thay đổi hằng ngày, phải trích nguồn và tuân quyền theo từng bản ghi; fine-tune "nhớ" dữ liệu vào trọng số nên không thu hồi quyền và không trích dẫn được. Tool-calling chỉ đọc so với text-to-SQL: tool có tập hữu hạn, dễ kiểm toán; text-to-SQL linh hoạt nhưng rủi ro rò dữ liệu. Tương tự ý tưởng MCP nhưng chạy trong tiến trình Frappe để kế thừa phiên.
- Đánh đổi: on_premise giữ dữ liệu trong LAN nhưng model 1,7B yếu hơn và chậm hơn Gemini; cloud_hybrid nhanh, tiếng Việt mượt nhưng phải che PII và phụ thuộc quota/429.
- Bối cảnh 2026: dữ liệu cá nhân (Luật Bảo vệ dữ liệu cá nhân 2025, NĐ 356/2025/NĐ-CP) là lý do có chế độ khóa on_premise `[SL]`; pgvector (HNSW) hoặc MariaDB Vector cho tìm kiếm ngữ nghĩa; tìm kiếm lai vector + FTS để chịu lỗi embedding.

**Kịch bản nói 30 giây.** "Tôi hỏi với tư cách Chủ tịch xã: thửa 30 ai đang thuê. Hệ thống kiểm quyền trước, truy vấn DB, che tên, rồi mới nhờ mô hình viết lại; ra đáp án đúng, có E1, E2 bấm mở được. Chuyển sang cán bộ CSVC hỏi đúng câu đó thì bị chặn ngay, chưa tới mô hình. Hỏi thửa không có thì hệ thống từ chối chứ không bịa. Mọi lượt hỏi đều ghi vào footprint."

**Ảnh:** 18-ai-chat-lanhdao-0-trang-chat, 18-ai-chat-lanhdao-thua30-1, 19-ai-chat-csvc-chan-dat-5-1, 20-ai-chat-lanhdao-1, 20-ai-chat-lanhdao-2, 20-ai-chat-lanhdao-3.

---

## 4. `/ai-assistant` "AI Agent nhắc việc" (DocType `PAAMS AI Digest`)

**Mục đích (D3.2).** Mỗi sáng 07:00 (`cron 0 7 * * *` → `paams.ai.digest.enqueue_all`, queue long) gom các `PAAMS Review Task` đang mở theo từng cán bộ, xếp ưu tiên bằng quy tắc, che PII, soạn bản tóm tắt, lưu vào `PAAMS AI Digest`. **Nếu AI/Gateway lỗi thì gửi ngay bản mẫu cố định** (D3.2.4).

**Ai dùng.** Cán bộ nhận bản nhắc của mình; Admin tạo; Địa chính, CSVC, Lãnh đạo xem (r). User `PAAMS AI` rc.

**Danh sách** (ảnh 25): cột Mã hồ sơ, Người nhận, Ngày gửi, Nguồn sinh, Mô hình AI, Độ trễ (ms). 12 bản ghi, đều ngày 2026-12-12.

**Bảng trường** (ảnh 26): Người nhận (bắt buộc), Ngày gửi (bắt buộc), Nguồn sinh (bắt buộc: AI Gateway / Mẫu cố định), Mô hình AI, Phiên bản Prompt (`digest_v1`), Độ trễ, Mã yêu cầu Gateway (UUID), Tóm tắt nhắc việc (HTML), Nhật ký lỗi/Fallback, bảng con Danh sách việc ưu tiên (không hiện trên React). Các bản này do hệ thống sinh, tạo tay chỉ để thử.

**Bản ghi chứa gì.**
- AI-2026-00001 đến 00006: `Mẫu cố định (Fallback)`, model `deterministic-template`. AI-2026-00005 (diachinh@) có Nhật ký lỗi "AI Gateway fallback (HTTPError): HTTP Error 401: Unauthorized": gateway từ chối vì token không khớp. Đây chính là ca "LLM/Gateway hỏng thì vẫn gửi được bản nhắc" (ảnh 26 bản 00005). Nội dung: "Tổng hợp 38 việc rà soát cần ưu tiên xử lý" kèm danh sách.
- AI-2026-00007 đến 00012: `AI Gateway`, mã yêu cầu UUID, độ trễ 1 đến 13 ms, Mô hình AI trống. Nội dung ví dụ AI-00011: "Có 38 việc cần xử lý (4 quá hạn, 3 khẩn cấp, 9 cảnh báo, 22 thông báo). 5 việc ưu tiên nhất..." (ảnh 26 bản 00011). Như mục 0: phần này do gateway ghép theo quy tắc, không có lời gọi LLM, **[CẦN KIỂM]** bản triển khai sau này có thêm LLM hay không.
- Con số 38 việc của `diachinh@` khác 6 việc nhìn thấy trên `/review-tasks` vì màn kia đang lọc theo thôn Bình An; digest gom toàn bộ việc giao cho người đó `[CẦN KIỂM]`.

**Ca bị chặn.** Ranh giới trong ảnh phân rã D3: AI chỉ gom, xếp, soạn, đề xuất; **không** quyết mốc hạn, không gia hạn/thanh lý, không sửa hồ sơ. Về mã, user `paams-ai` không có quyền ghi DocType nghiệp vụ; LLM chỉ được nhắc ID đã có trong đầu vào (theo `app/docs/02`, `[CẦN KIỂM trên màn]`).

**Góc nhìn HTTT.** Lớp: Scheduler → redis-queue → RQ worker (`long`) → AI Gateway → (LLM tùy chọn). Kiểm soát: fallback mẫu cố định bảo đảm việc nhắc không phụ thuộc AI (phù hợp "quyết định nhắc gì do quy tắc, AI chỉ quyết nhắc thế nào"). Phương án khác: gửi email/Hộp thư không qua AI (đơn giản nhất, đủ cho nhu cầu cốt lõi); thêm LLM chỉ đáng khi bản nhắc cần ngữ cảnh. RQ so với Celery: xem mục 1. Đánh đổi: thêm AI tăng độ phức tạp, độ trễ và rủi ro dữ liệu cá nhân, đổi lại bản nhắc dễ đọc hơn. Bối cảnh 2026: agent trên dữ liệu ERP nên giữ quyền chỉ đọc và có audit.

**Kịch bản nói 30 giây.** "Mỗi 7 giờ sáng AI Agent gom việc của từng cán bộ. Hàng đầu là các bản đầu tiên: gateway trả 401 nên hệ thống tự gửi mẫu cố định, việc nhắc không bao giờ phụ thuộc AI. Các bản sau gateway chạy được, soạn bản tóm tắt 38 việc, 4 quá hạn. AI chỉ chọn cách nói, không quyết mốc hạn."

**Ảnh:** 25, 26-ai-assistant-chi-tiet-AI-2026-00005, 26-ai-assistant-chi-tiet-AI-2026-00011.

---

## 5. `/ai-footprint` "Dấu vết AI (Footprint)" (DocType `PAAMS AI Footprint`)

**Mục đích.** Nhật ký bất biến mọi tác vụ AI (Digest, Compliance_Precheck, RAG_Search, RAG_Chat): tác nhân, trạng thái, nguồn xử lý, model, số trường PII đã che, độ trễ, `input_hash` (SHA-256 đầu vào đã che PII), `output_hash`, tóm tắt không chứa PII gốc. Là bằng chứng chống "AI bịa" và "lộ dữ liệu".

**Ai dùng.** **Lãnh đạo và Admin chỉ đọc**; user `PAAMS AI` tạo (rc). Địa chính không có quyền: màn hiển thị "Không có quyền truy cập: Tài khoản hiện tại không có vai trò phù hợp để mở phân hệ này" (ảnh 21). Đây là ca bị chặn của màn này.

**Danh sách** (ảnh 22): cột Mã (AIFP-năm-######), Loại tác vụ AI, Nguồn xử lý, Số trường PII đã che, Độ trễ, Thời điểm, Trạng thái.

**Bản ghi của các ca vừa chạy** (đọc API, lanhdao):

| Mã | Ca | Trạng thái | Nguồn | PII che | Độ trễ | input_hash (rút gọn) |
|---|---|---|---|---|---|---|
| AIFP-2026-000034 | THUA-00030 (lanhdao) | Success | AI_Local, `ollama:qwen3:1.7b`, prompt `chat_v1_on_premise` | **1** | 4827 | `2a62ff7f...` |
| AIFP-2026-000035 | csvc hỏi đất 5% | Access_Denied | Guardrail `policy-guard-v1` | 0 | 5 | `55bfe527...` |
| AIFP-2026-000036 | THUA-99999 | Refused | Deterministic_Fallback `evidence-gate-v1` | 0 | 17 | `e4d5296f...` |
| AIFP-2026-000037 | Giá vàng | Out_Of_Scope | Guardrail | 0 | 24 | `6f5eb005...` |
| AIFP-2026-000038 | Đấu giá 1 người (RAG) | Success | AI_Local, công cụ `search_internal_knowledge` | 0 | 3413 | `ba33f5eb...` |

Ba ca chặn đều có bản ghi, đúng kịch bản mục 8.4. Chi tiết (ảnh 23): chỉ lưu hash đầu vào/ra, độ trễ, số PII, tóm tắt kiểu "Chatbot Success (ollama:qwen3:1.7b, tools=..., PII=1)". Không lưu câu hỏi hay tên người thuê thô.

**Tính bất biến.** Theo mã/tài liệu: trigger PostgreSQL chặn UPDATE/DELETE trên `PAAMS AI Footprint` và `PAAMS Audit Log`; quyền DocType chỉ cho tạo/đọc. **Tôi không thử sửa/xóa bản ghi** (hành vi này chạm vào nhật ký kiểm toán và bị hệ thống an toàn của phiên chặn), nên **chưa chứng kiến nguyên tắc 5 ở tầng DB `[CẦN KIỂM]`**. Chú ý: giao diện hiện nút "Tạo mới", "Sửa", "Xóa" trên các dòng footprint (ảnh 22) dù đây là nhật ký bất biến; nút "Sửa" mở form đầy đủ (ảnh 23). Người trình bày nên chủ động nêu điểm này (UI chung do DocType sinh ra, chặn thật nằm ở quyền + trigger).

**Góc nhìn HTTT.** Kiểm soát nội bộ: nhật ký không thể sửa (nguyên tắc 5), có hash chuỗi. Phương án khác: ghi log vào file/ELK (dễ bị sửa, khó phân quyền xem) so với bảng trong CSDL có trigger. Hash đầu vào đã che PII cho phép chứng minh "đã hỏi gì" mà không giữ dữ liệu cá nhân. Đánh đổi: tăng dung lượng; cần chính sách lưu giữ. Bối cảnh 2026: truy vết quyết định tự động là yêu cầu thực tế khi AI tham gia (quản trị AI, bảo vệ dữ liệu cá nhân) `[SL]`.

**Kịch bản nói 30 giây.** "Vừa rồi tôi chạy 5 lượt hỏi. Đây là 5 dòng footprint: lượt thành công che 1 trường PII, ba lượt bị chặn đều có dòng ghi, kể cả ca sai quyền. Chỉ lưu hash đầu vào/ra, không lưu tên người dân. Địa chính không mở được màn này. Lãnh đạo và Admin chỉ được xem."

**Ảnh:** 21, 22, 23.

---

## 6. `/documents` "Tài liệu số hóa" (DocType `PAAMS Document`, bảng con `PAAMS Document Link`)

**Mục đích (D3.4).** Lưu biên bản, hợp đồng, quyết định, ảnh hiện trường ở dạng tệp **private**, một tài liệu gắn được nhiều hồ sơ (Thửa, Hợp đồng, Công trình, Thiết bị, Đợt bảo trì), kèm mã băm SHA-256 để phát hiện tệp bị sửa trái phép (job `verify_documents_integrity` chạy hằng tuần).

**Ai dùng.** Địa chính, CSVC: rwc; Lãnh đạo, AI: r. Đọc/tải theo địa bàn.

**Danh sách** (ảnh 27, 31): Mã hồ sơ (`TL-năm-####`), Loại tài liệu, Số hiệu văn bản, Ngày ban hành, Địa bàn, Trạng thái toàn vẹn. Lãnh đạo thấy 9 tài liệu của cả xã; Địa chính chỉ thấy tài liệu thôn mình.

**Bảng trường** (ảnh 28):

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| Loại tài liệu | Có | Quyết định, Hợp đồng, Biên bản, Ảnh hiện trường, Phương án, Báo cáo |
| Số hiệu văn bản | Không | Số của văn bản gốc |
| Ngày ban hành | Không | |
| Địa bàn | Không (nhưng cần để lọc quyền) | Combobox, gõ "Bình An" rồi **bấm chọn** "Thôn Bình An", gõ chữ rồi lưu sẽ lỗi (xem ca chặn) |
| Tệp đính kèm | Không | Lưu private; hiển thị "Chưa có tệp đính kèm (lưu private)" |
| Mã băm SHA-256 | Chỉ đọc | Hệ thống tính khi lưu |
| Trạng thái toàn vẹn | Chỉ đọc | Hop_Le / Sai_Lech / Thieu_File / Chua_Co_Hash |
| Hồ sơ liên kết (bảng con) | Không | **Không hiện trên form React**, nên "gắn nhiều hồ sơ" chưa làm được từ giao diện này |

**Bản ghi seed.** 8 tài liệu TL-2026-0001 đến 0008, mỗi thôn một tài liệu, dùng hai tệp mẫu (`.txt` và `.png`), SHA-256 `9bdbf3d7...` và `cad027aa...`, đều `Hop_Le`.

**Thao tác đã làm (ảnh 29 đến 33).** Tạo `TL-2026-0009` loại Biên bản, số hiệu `DEMO-BB-HIEN-TRUONG-001`, địa bàn Thôn Bình An. Sau đó gắn `DEMO-anh-hien-truong.png` (ảnh PNG giả 200x100): hệ thống lưu `/private/files/DEMO-anh-hien-truong.png`, `sha256 = e5a29cdf...b882bb`. Tôi tính lại bằng `shasum -a 256` trên máy: **khớp từng ký tự**. Trạng thái toàn vẹn `Hop_Le`.

**Ca bị chặn / lỗi gặp phải.**
1. Gắn một tệp `.pdf` giả (không đúng cấu trúc PDF): toast đỏ "startxref not found" và tệp không được gắn. Hệ thống kiểm tra cấu trúc PDF khi nhận tệp (suy ra từ thông báo `[SL]`).
2. Lần tạo đầu: gõ chữ vào ô Địa bàn nhưng không chọn mục gợi ý, bấm Tạo mới: lỗi đỏ "You are not allowed to access this PAAMS Document record because it is linked to Location 'Binh An'..." (giá trị chữ không phải bản ghi `Location` hợp lệ/được phép; đó là kiểm soát phạm vi địa bàn nhưng do thao tác sai của tôi, không phải ca thiết kế sẵn, ảnh này đã bị ghi đè bởi lần chạy sau nên không còn trong thư mục). Thông báo bằng tiếng Anh.
3. Tạo TL-2026-0009 lần thứ hai thành công không kèm tệp: trạng thái vẫn hiện `Hop_Le (SHA-256)` dù chưa có tệp và chưa có hash (ảnh 30); đây là chỗ giá trị mặc định chưa phản ánh "Chưa có hash" `[CẦN KIỂM]`.
4. Lệch toàn vẹn (`Sai_Lech`): chưa chứng kiến vì cần sửa tệp trên đĩa/Object Storage, ngoài quy tắc. Job đối soát chạy hằng tuần `[CẦN KIỂM ở mức vận hành]`.

**Góc nhìn HTTT.** Thành phần HTTT: dữ liệu + quy trình. Kiểm soát nội bộ: chống sửa trộm bằng SHA-256 (nguyên tắc 5); file private phục vụ qua NGINX `X-Accel-Redirect`. Phương án khác: lưu blob trong DB (đơn giản, nặng DB), Object Storage (S3/MinIO) với bất biến phiên bản (WORM) và băm; Frappe lưu `/private/files` trên volume `sites`. Đánh đổi: băm chỉ phát hiện thay đổi, không ngăn; phải có job đối soát định kỳ. Bối cảnh 2026: tài liệu pháp lý là nguồn của RAG (`paams_chunk`), nên toàn vẹn tài liệu cũng là toàn vẹn của câu trả lời AI.

**Kịch bản nói 30 giây.** "Tài liệu nào cũng là tệp private có mã băm SHA-256. Tôi tạo biên bản giả, gắn ảnh: hệ thống tính hash e5a29cdf...; tôi băm lại ngoài hệ thống ra đúng mã đó. Nếu sau này ai thay tệp, job tuần sẽ đánh dấu Sai lệch. Tệp PDF hỏng bị từ chối ngay khi tải."

**Ảnh:** 27, 28, 29, 30, 31, 32, 33.

---

## 7. Danh sách ảnh (toàn bộ, thư mục `/Users/anhnon/DUT/HTTT/docs/demo/c/`)

| Ảnh | Nội dung | Tài khoản |
|---|---|---|
| 01-review-tasks-danh-sach | 6 việc của Bình An | diachinh |
| 02-review-tasks-tao-moi | Form tạo việc rà soát | diachinh |
| 03-review-tasks-sua-RT-00005 | Chi tiết việc + khóa chống trùng | diachinh |
| 04-review-tasks-dong-viec-thieu-outcome-truoc | Chọn Đã xong, chưa outcome | diachinh |
| 05-review-tasks-chan-thieu-outcome | Bị chặn thiếu outcome | diachinh |
| 06-review-tasks-dong-viec-co-outcome | Đã chọn outcome | diachinh |
| 07-review-tasks-sau-khi-dong-RT-00005 | Toast thành công, trạng thái Đã xong | diachinh |
| 08-review-tasks-bo-qua-form | Chọn Bỏ qua | diachinh |
| 09-review-tasks-chan-bo-qua-thieu-ly-do | Bị chặn thiếu lý do | diachinh |
| 10-review-tasks-bo-qua-co-ly-do | Nhập lý do DEMO | diachinh |
| 11-review-tasks-sau-khi-bo-qua-RT-00001 | Sau khi bỏ qua | diachinh |
| 12-review-tasks-lanhdao-thay-tat-ca-thon | 53 việc toàn xã | lanhdao |
| 13-review-tasks-tim-kiem-HD-0004 | Tìm theo chứng từ gốc không ra (chỉ khớp mã RT) | lanhdao |
| 14-inventory-campaigns-lanhdao-danh-sach | 17 đợt | lanhdao |
| 15-inventory-campaigns-diachinh-danh-sach | 1 đợt Bình An | diachinh |
| 16-inventory-campaigns-tao-moi | Form tạo đợt | diachinh |
| 17-inventory-campaigns-mo-dot-KK-Binh-An | Form đợt (không có bảng con) | diachinh |
| 18-ai-chat-lanhdao-0-trang-chat | Trang chat, chế độ On-Premise | lanhdao |
| 18-ai-chat-lanhdao-thua30-1 | Trả lời THUA-00030 + E1, E2 | lanhdao |
| 19-ai-chat-csvc-chan-dat-5-1 | Bị chặn quyền | csvc |
| 20-ai-chat-lanhdao-1 | THUA-99999: Thiếu căn cứ | lanhdao |
| 20-ai-chat-lanhdao-2 | Ngoài phạm vi | lanhdao |
| 20-ai-chat-lanhdao-3 | RAG pháp lý có `#page=` | lanhdao |
| 21-ai-footprint-diachinh-bi-chan | Không có quyền | diachinh |
| 22-ai-footprint-lanhdao-danh-sach | Danh sách footprint | lanhdao |
| 23-ai-footprint-chi-tiet-AIFP-34 | Chi tiết, hash, PII | lanhdao |
| 25-ai-assistant-diachinh-danh-sach | Danh sách digest | diachinh |
| 26-ai-assistant-chi-tiet-AI-2026-00005 | Digest fallback, lỗi 401 | diachinh |
| 26-ai-assistant-chi-tiet-AI-2026-00011 | Digest qua gateway | diachinh |
| 27-documents-diachinh-danh-sach | Danh sách tài liệu | diachinh |
| 28-documents-tao-moi | Form tạo tài liệu | diachinh |
| 29-documents-form-da-dien-va-dinh-kem | Form đã điền (toast "startxref not found" của tệp PDF giả) | diachinh |
| 30-documents-sau-khi-tao | Sau khi tạo TL-2026-0009 thành công (chưa có tệp) | diachinh |
| 31-documents-lanhdao-danh-sach | Lãnh đạo thấy cả xã | lanhdao |
| 32-documents-dinh-kem-anh-hop-le | Gắn ảnh PNG | diachinh |
| 33-documents-sau-khi-luu-co-tep | Cập nhật thành công | diachinh |

Lưu ý: ảnh 29 có toast lỗi "startxref not found" của tệp PDF giả; muốn ảnh sạch dùng 32, 33.

---

## 8. Màn lỗi / giới hạn

1. **Review Task: không có liên kết mở hồ sơ gốc**; không có bộ lọc mức độ/loại; ô tìm chỉ theo mã RT. Seed không có việc `Idle_Land` (đất trống > 90 ngày).
2. **Kiểm kê:** form React không hiển thị bảng con tài sản, nên không ghi được Khớp/Sai lệch/Không tìm thấy từ giao diện (D3.1.5 chưa có màn). Form đợt cho Địa chính hiện "Dự thảo".
3. **Footprint:** giao diện vẫn có Tạo mới, Sửa, Xóa cho nhật ký "bất biến". Trường "Thời điểm" trong form chi tiết hiển thị trống (`dd/mm/yyyy, --:--`) dù cột danh sách có giờ. Tính bất biến DB chưa kiểm chứng.
4. **Tài liệu:** form không có bảng con "Hồ sơ liên kết"; trạng thái toàn vẹn mặc định `Hop_Le` kể cả khi chưa có tệp; thông báo lỗi Địa bàn bằng tiếng Anh.
5. **AI Digest:** bản "AI Gateway" không có LLM (xem mục 0); cột Mô hình trống. Các digest ngày 12/12 là thử nghiệm của nhóm, không phải 07:00 thật.
6. **AI chat:** model 1,7B có thể diễn đạt sai ngữ nghĩa dù trích dẫn đúng (ca RAG đấu giá). Tài liệu mục 8.4 và 08 dùng tên "Tạ Văn Khải", CCCD `048083001019`, SĐT `0905111019` cho HD-2026-0019, không khớp seed hiện tại (người thuê Lâm Xuân Hùng). Nên sửa tài liệu.
7. **Chưa chứng kiến:** nhánh Lớp 4 phát hiện lệch số; chế độ cloud_hybrid (Gemini/Groq); gateway tắt khi chat; `Sai_Lech` toàn vẹn tệp; ràng buộc UNIQUE `dedup_key` ở DB; trigger DB chống UPDATE/DELETE. Không tắt/bật container theo quy tắc.
8. Cổng 5174 chỉ phục vụ SPA, `/app/...` không vào được Desk Frappe.
9. Chat: một số phiên cũ (từ trước khi chạy agent này) xuất hiện trong "Lịch sử hỏi đáp" của lanhdao và csvc; footprint trước AIFP-000034 là của các lần test trước.

## 9. Bản ghi / việc đã đổi (phục vụ khôi phục sau demo)

| Bản ghi | Thay đổi |
|---|---|
| `PAAMS Review Task` **RT-2026-00005** (HD-2026-0018, Bình An) | Mở → **Đã xong**, outcome `De_Xuat_Cho_Thue_Tiep`, ghi chú thêm câu `DEMO: địa chính đề xuất cho thuê tiếp...`. Lúc đầu tôi gõ nhầm làm ghi chú bị chèn giữa câu rồi đã sửa lại (3 lần lưu). Có thể đưa về Mở nếu muốn demo lại |
| `PAAMS Review Task` **RT-2026-00001** (ACC-AML-2026-00014) | Mở → **Bỏ qua**, `skip_reason = "DEMO: da duoc xu ly boi dot bao tri dot xuat khac, bo qua canh bao nay."` |
| RT-2026-00005, lần lưu đầu | Một lần lưu không đổi gì (do chọn nhầm ô), chỉ đổi `modified` |
| `PAAMS Document` **TL-2026-0009** (mới) | Biên bản `DEMO-BB-HIEN-TRUONG-001`, Thôn Bình An, tệp `/private/files/DEMO-anh-hien-truong.png`, sha256 `e5a29cdf...` |
| Tệp trong `/private/files` | `DEMO-anh-hien-truong.png` (File record). Có thể còn File record dư của lần gắn PDF bị từ chối `[CẦN KIỂM]` |
| `PAAMS AI Footprint` AIFP-2026-000034 đến 000038 | 5 bản ghi mới (bất biến) do các câu hỏi chat |
| `PAAMS AI Chat Session` | 4 phiên mới (lanhdao: THUA-00030, THUA-99999, Giá vàng, Đấu giá; csvc: 1 phiên) |
| Không đổi | Đợt kiểm kê, `PAAMS Settings`, hợp đồng, thửa đất, digest, footprint cũ |

File tạm phục vụ chụp (không nằm trong repo): `/private/tmp/claude-502/s/368462157736/scratchpad/c/` (script puppeteer, `DEMO-anh-hien-truong.png`, `DEMO-bien-ban-hien-truong.pdf`).
