# A2. Quỹ đất 5%: nhóm pháp lý (7 màn)

Phạm vi: `/land-auctions`, `/land-price-tables`, `/land-k-factors`, `/land-origin-reviews`, `/land-inspections`, `/land-recovery`, `/land-compliance`.
Môi trường: `http://nam-phuoc.localhost:5174`, Frappe/ERPNext v15. Chụp ngày 12/12/2026 bằng Chrome headless (1600x1000). Mọi ảnh trong thư mục này là ảnh thật, mô tả bên dưới là những gì thấy và đã chạy.

> **Cảnh báo pháp lý (nhắc khi demo):** các ngưỡng và hệ số trong code (trần phí đấu giá 10%, đặt trước 5-20%, 60 ngày thông báo thu hồi, trần phạt 250 triệu / 500 triệu, ×2 địa bàn, đất lúa 20% / 120 cm) **chưa được chuyên gia pháp lý xác nhận** (`05-implementation-progress.md`, Phase 7). Chúng được nạp vào `PAAMS Legal Policy` (xem `00-legal-policies-admin.png`) và code đọc qua `paams.paams_core.policy.get_value(...)`. Số hiệu văn bản trong `legal_ref` (vd `73/2026/VBHN`, `46/VBHN-BNNMT`) là dữ liệu của nhóm, chưa kiểm đối chiếu văn bản gốc. Trên slide chỉ nói "theo cấu hình hiện tại", không khẳng định đúng luật.

## 0. Tài khoản và phạm vi nhìn thấy

| Tài khoản | Role | Thấy gì ở nhóm này | Làm được gì |
|---|---|---|---|
| `diachinh@nam-phuoc.local` | Land Officer | Chọn địa bàn "Thôn Bình An" (góc trên trái). Danh sách bị lọc theo thôn này | Tạo/sửa bản ghi Dự thảo. **Không** submit Đấu giá, Thu hồi, Xử phạt. **Có** submit Xác minh nguồn gốc. Chỉ đọc Bảng giá, Hệ số K |
| `lanhdao@nam-phuoc.local` | Leader | "Toàn địa bàn xã": thấy bản ghi seed của mọi thôn (vd 5 phiên đấu giá, 7 hồ sơ xử phạt) | Submit (nút "Phê duyệt / Kích hoạt") Đấu giá, Thu hồi, Xử phạt |
| `quantri@nam-phuoc.local` | Admin | Thấy cả nhóm Quản trị | Duy nhất tạo/sửa Bảng giá đất, Hệ số K, Legal Policy |

Ma trận quyền lấy từ JSON DocType và đã thử thật: Land Officer bấm Submit đấu giá và thu hồi đều bị backend chặn (ảnh `01-...err-officer-cannot-submit`, `06-...err-officer-cannot-submit`).

**Dữ liệu DEMO dùng chung** (tạo mới cho A2, không đụng seed): 4 thửa `THUA-00121` (Xã, 1000 m², đất lúa), `THUA-00122` (Phường, 800 m²), `THUA-00123` (Xã, 900 m², `Origin_Unverified`), `THUA-00124` (Xã, 600 m²), cùng `to_ban_do = DEMO-A2`, `so_thua = A2-01..04`, thuộc Thôn Bình An. Lý do tạo thửa riêng: Submit đấu giá, thu hồi, xác minh nguồn gốc sửa ngược lại thửa đất (số lần đấu giá hỏng, diện tích còn lại, `legal_status`), nên phải làm trên thửa DEMO để không làm hỏng seed.

Sơ đồ phụ thuộc giữa 7 màn:

```mermaid
flowchart LR
  BG[Bảng giá đất\nHĐND tỉnh] --> DG[Đấu giá]
  K[Hệ số K\nUBND tỉnh] --> DG
  DG -->|trúng| HD[Hợp đồng thuê]
  XM[Xác minh nguồn gốc] -->|mở khóa| VP[Xử phạt VPHC]
  KT[Kiểm tra thực địa] -->|phát hiện vi phạm| VP
  VP -->|Đ.81 chuyển thu hồi| TH[Thu hồi và bồi thường]
  TH -->|submit| HD
  LP[(PAAMS Legal Policy\nhiệu lực theo ngày)] -.ngưỡng.-> DG
  LP -.ngưỡng.-> VP
  LP -.ngưỡng.-> TH
  LP -.ngưỡng.-> KT
```

---

## 1. `/land-auctions` Đấu giá và định giá

**Mục đích.** Lập phương án đấu giá quyền thuê đất công ích (Đ.56), tính giá khởi điểm, kiểm trần phí, tỷ lệ đặt trước, số người hợp lệ, ghi kết quả phiên. DocType `PAAMS Land Auction` (Submittable, `DG-.YYYY.-.####`).
**Ai dùng.** Địa chính lập; Lãnh đạo submit (duyệt).

**Danh sách** (`01-land-auctions-list-empty.png`, Land Officer, thôn Bình An chưa có bản ghi; `01-land-auctions-list-leader-after-submit.png`, Leader thấy 6 phiên của nhiều thôn): cột Mã hồ sơ, Thửa đất, Giá khởi điểm, Thời hạn thuê (năm), Số người dự phiên và trả giá hợp lệ, Kết quả phiên, Địa bàn, Trạng thái, Thao tác. Có ô tìm theo mã, nút đổi cột, nút làm mới, nút Tạo mới. Không có bộ lọc theo trường ngoài ô tìm kiếm.

**Form tạo mới** (`01-land-auctions-form.png`, `01-land-auctions-form-filled.png`):

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Ghi chú |
|---|---|---|---|---|
| Thửa đất | Thửa đưa ra đấu | Có | Gắn phiên với quỹ đất | Địa bàn tự lấy từ thửa, chỉ đọc |
| Ngày tổ chức đấu giá | Mốc để tính hạn cấm 12 tháng, cửa sổ 12 tháng | Không | Mốc thời gian pháp lý (K.6 Đ.124/125) | |
| Số QĐ phê duyệt phương án ĐG | Số quyết định Chủ tịch xã | Không | Hồ sơ phê duyệt (Đ.56) | Dùng để đánh dấu `DEMO-QD-A2-01` |
| Bảng giá đất | Đơn giá HĐND tỉnh | Không | BR-L05: tách bảng giá khỏi hệ số K | |
| Hệ số K | Hệ số UBND tỉnh hằng năm | Không | BR-L05 | |
| Giá khởi điểm | Giá sàn đấu | **Có** (dấu *) | Căn cứ các trần phí/đặt trước | **Nhập 0 thì server tự tính** = đơn giá × K × diện tích còn lại của thửa |
| Thời hạn thuê (năm) | Mặc định 5 | Có | BR-L02: 1 đến 10 năm (`MAX_LEASE_YEARS`) | |
| Hình thức tổ chức | Tổ chức đấu giá tài sản / Hội đồng cấp xã | Có | Đ.56 | |
| Chi phí đấu giá | Phí tổ chức | Không | BR-L06: ≤ 10% giá khởi điểm (`MAX_AUCTION_FEE_PCT`) | |
| Tỷ lệ đặt trước | Mặc định 10% | Có | BR-L06: 5% đến 20% (`DEPOSIT_MIN/MAX_PCT`) | |
| Kết quả phiên | Thành công / Không thành / Bỏ cọc | Có | BR-L07, BR-L08 | Chọn "Không thành" thì hiện thêm "Lý do không thành" |
| Lý do không thành | 0-1 người đăng ký / chỉ 1 người dự hoặc trả giá / rút giá, lý do khác | Có khi Không thành | K.6 Đ.125: chỉ lý do "0 hoặc 1 người đăng ký" mới cộng dồn mở cửa sổ 12 tháng | Hiển thị mã thô `Khong_Co_Nguoi_Hoac_1_Nguoi_DK`, chưa dịch (xem Màn lỗi) |
| Số QĐ công nhận KQ, Người trúng, Giá trúng, Tiền đặt cọc | Kết quả khi thành công | Không | Thành công phải có người trúng, giá ≥ khởi điểm | |

Trường **chỉ đọc**, chỉ hiện sau khi lưu (`01-land-auctions-record-draft.png`): Địa bàn, Số người dự phiên và trả giá hợp lệ, Số người đăng ký hợp lệ, Số lần ĐG không thành, Mở cửa sổ 12 tháng, Hạn cửa sổ 12 tháng. Do hệ thống tính, người dùng không sửa được.

**Bản ghi mẫu** `DG-2026-0006` (thửa `THUA-00121`, bảng giá `BG-2026-00001` đất lúa 65.000 đ/m², hệ số `HSK-2026-0001` = 1,05, chi phí 5.000.000, đặt trước 10%, kết quả Không thành, lý do 0 hoặc 1 người đăng ký, số QĐ `DEMO-QD-A2-01`). Hệ thống tự sinh:
- Giá khởi điểm = 65.000 × 1,05 × 1.000 m² = **68.250.000** (ô nhập 0, danh sách hiện 68.250.000, ảnh `01-land-auctions-list-after-create.png`).
- Số lần ĐG không thành = 1; số người hợp lệ = 0 (chưa có danh sách người tham gia).
- Trần phí 10% = 6.825.000, nên 5.000.000 hợp lệ.
- Lãnh đạo submit (`01-land-auctions-leader-submit-result.png`, thông báo "Đã kích hoạt (Submit) DG-2026-0006"): trạng thái Đã duyệt, form chuyển chỉ đọc (`01-land-auctions-record-submitted-readonly.png`, chỉ còn nút Đóng). `on_submit` đồng bộ `failed_auction_count` lên thửa (đã kiểm: `THUA-00121` = 1).

**Ca bị chặn đã chụp:**

| Ca | Nhập | Thông báo thấy được | Ảnh |
|---|---|---|---|
| Phí > 10% | Chi phí 10.000.000 > trần 6.825.000 | "Chi phí đấu giá vượt trần pháp lý 10.0% giá khởi điểm (Đ.56 46/VBHN-BNNMT)." | `01-land-auctions-err-fee-over-10pct.png` |
| Đặt trước ngoài 5-20% | Tỷ lệ 25 | "Tỷ lệ tiền đặt trước phải nằm trong khoảng 5.0% đến 20.0%." | `01-land-auctions-err-deposit-25pct.png` |
| < 2 người hợp lệ mà chọn Thành công | Kết quả Thành công, không có người tham gia | "Phiên đấu giá có dưới 2 người dự phiên và trả giá hợp lệ (< 2) bắt buộc chuyển 'Không thành' — nghiêm cấm trao đất cho 1 người (BR-L07, K.6 Đ.125 Luật Đất đai 2024)." | `01-land-auctions-err-less-than-2-bidders.png` |
| Cán bộ tự submit | Land Officer bấm "Phê duyệt / Kích hoạt" | "User diachinh@nam-phuoc.local does not have doctype access via role permission for document PAAMS Land Auction" | `01-land-auctions-err-officer-cannot-submit.png` |

**Cần quyền Leader:** submit phiên đấu giá (Địa chính chỉ tạo/sửa Dự thảo).

**Seed để xem:** Leader mở `DG-2026-0002` (Thành công, 3 người, giá trúng 11.200.000, cọc 1.425.000; `01-land-auctions-seed-success-3-bidders-view.png`). Modal không hiển thị danh sách người tham gia (xem Màn lỗi).

**Góc nhìn HTTT.**
- Lớp: ứng dụng (DocType controller `validate`), dữ liệu pháp lý ở `PAAMS Legal Policy`, quan hệ DocType: `Land Auction` Link tới `Land Parcel`, `Land Price Table`, `Land Price K Factor`, child table `Auction Bidder`.
- Kiểm soát nội bộ: chứng từ đã submit bất biến (nguyên tắc 1, đã thấy form chuyển chỉ đọc); phân tách nhiệm vụ lập và duyệt (Officer không submit, đã thấy lỗi); luật cứng chạy ở backend, không chỉ ở form.
- Phương án thay thế: hardcode ngưỡng trong code (nhanh, nhưng đổi luật phải deploy lại) so với bảng `Legal Policy` có `effective_from/effective_to` (hiện tại). Hoặc dùng rule engine/BPM bên ngoài. [SL] Chọn bảng chính sách vì luật đất đai đổi hiệu lực theo mốc 01/03/2027 và 01/07/2027, mà một xã không có lập trình viên trực.
- Đánh đổi: Link thủ công giữa phiên và bảng giá/K, không tra cứu tự động theo ngày hiệu lực, nên người dùng có thể chọn nhầm K của thôn khác. Seed `DG-2026-0002` (thửa thôn Mỹ Hòa) đang dùng `HSK-2026-0001` của Bình An [quan sát; code `validate` không kiểm khớp địa bàn hay loại đất].

**Kịch bản 30 giây.** "Đây là phiên đấu giá thuê đất công ích. Tôi chọn thửa, bảng giá và hệ số K, để giá khởi điểm bằng 0: hệ thống tự tính 65.000 nhân 1,05 nhân 1.000 mét vuông ra 68,25 triệu. Giờ nhập phí đấu giá 10 triệu: bị chặn vì vượt trần 10%. Chọn Thành công khi chưa có 2 người hợp lệ: bị chặn, không được trao đất cho một người. Phiên hợp lệ chỉ ghi là Không thành. Cán bộ địa chính không tự duyệt được; Chủ tịch xã submit, từ đó hồ sơ bất biến."

**Ảnh:** `01-land-auctions-list-empty`, `-form`, `-form-filled`, `-err-fee-over-10pct`, `-err-deposit-25pct`, `-err-less-than-2-bidders`, `-list-after-create`, `-record-draft`, `-err-officer-cannot-submit`, `-leader-submit-result`, `-list-leader-after-submit`, `-record-submitted-readonly`, `-seed-success-3-bidders-view`, `-seed-success-bottom` (tất cả có tiền tố `01-land-auctions-`).

---

## 2. `/land-price-tables` Bảng giá đất

**Mục đích.** Danh mục đơn giá đất do HĐND tỉnh ban hành, làm căn cứ giá khởi điểm. DocType `PAAMS Land Price Table` (`BG-.YYYY.-.#####`, không submit).
**Ai dùng.** Admin nhập; Địa chính và Lãnh đạo chỉ đọc.

**Danh sách** (`02-land-price-tables-list.png`): cột Mã hồ sơ, Tỉnh/Thành phố, Khu vực/Vị trí, Loại đất, Đơn giá đất (đồng/m²), Hiệu lực từ ngày. Seed: 3 dòng TP Đà Nẵng, khu vực nông thôn vị trí 1: đất lúa 65.000, nông nghiệp khác 55.000, thủy sản 72.000, hiệu lực 01/01/2026.

**Form** (`02-land-price-tables-form.png`): Tỉnh/Thành phố (bắt buộc), Khu vực/Vị trí (bắt buộc), Loại đất (bắt buộc, 3 giá trị), Đơn giá đất (bắt buộc), Hiệu lực từ ngày (bắt buộc, mặc định 01/01/2026), Hiệu lực đến ngày, Số Nghị quyết HĐND tỉnh. Ý nghĩa BR-L05: bảng giá của HĐND tách hoàn toàn khỏi hệ số K của UBND.

**Bản ghi mẫu** (Admin) `BG-2026-00004`: "DEMO-TP Đà Nẵng", "DEMO-Khu vực nông thôn - Vị trí 2", đất nông nghiệp khác, 58.000, số NQ `DEMO-NQ-A2` (`02-land-price-tables-form-filled-admin.png`, `02-land-price-tables-after-create-admin.png`). Hệ thống chỉ sinh mã đặt tên; không tính gì thêm.

**Ca bị chặn:** Land Officer bấm Tạo mới, nhập và lưu: "User diachinh@nam-phuoc.local does not have doctype access via role permission for document PAAMS Land Price Table" (`02-land-price-tables-err-officer-no-write.png`). Lưu ý giao diện vẫn hiện nút Tạo mới, Sửa, Xóa cho Địa chính dù backend chặn (xem Màn lỗi).

**Cần quyền:** Admin tạo/sửa/xóa.

**Góc nhìn HTTT.** Lớp ứng dụng/dữ liệu tham chiếu (master data). Kiểm soát nội bộ: dữ liệu căn cứ giá chỉ Admin sửa, người lập phiên không tự đặt đơn giá (phân tách nhiệm vụ). Thay thế: hardcode bảng giá trong code; hoặc nhập thẳng vào từng phiên (dễ gian lận, khó đối chiếu). [SL] Tách master data để một nghị quyết áp dụng cho nhiều phiên. Đánh đổi: không có kiểm tra chồng lấn hiệu lực (chưa thấy trong code của DocType, controller chỉ 5 dòng), nên hai bảng giá cùng loại và vị trí có thể cùng còn hiệu lực.

**Kịch bản 30 giây.** "Bảng giá đất do HĐND tỉnh ban hành, nên chỉ quản trị viên nhập. Cán bộ địa chính chỉ đọc: tôi thử tạo thì bị chặn ngay ở backend. Bảng giá nằm riêng với hệ số K, đúng quy định tách hai căn cứ, và phiên đấu giá chỉ tham chiếu."

**Ảnh:** `02-land-price-tables-list`, `-form`, `-err-officer-no-write`, `-list-admin`, `-form-filled-admin`, `-after-create-admin`, `-list-leader`.

---

## 3. `/land-k-factors` Hệ số giá K

**Mục đích.** Hệ số K do UBND tỉnh ban hành hằng năm theo địa bàn và loại đất. DocType `PAAMS Land Price K Factor` (`HSK-.YYYY.-.####`).
**Ai dùng.** Admin nhập; Địa chính, Lãnh đạo đọc.

**Danh sách** (`03-land-k-factors-list.png`): Mã hồ sơ, Năm áp dụng, Địa bàn, Loại đất, Hệ số K, Hiệu lực từ ngày. Seed (xem ở Admin): K đất lúa khác nhau theo thôn, từ 1,05 (Bình An) tới 1,85 (Xuyên Tây).

**Form** (`03-land-k-factors-form.png`): Năm áp dụng (bắt buộc, mặc định 2026), Địa bàn (Link Location), Loại đất (bắt buộc), Hệ số K (bắt buộc, mặc định 1,0), Hiệu lực từ ngày (bắt buộc), Hiệu lực đến ngày, Số QĐ UBND tỉnh.

**Bản ghi mẫu** (Admin) `HSK-2026-0018`: 2026, Thôn Bình An, đất nông nghiệp khác, K = 1,2, số QĐ `DEMO-QD-K-A2` (`03-land-k-factors-form-filled-admin.png`, `03-land-k-factors-after-create-admin.png`).

**Ca bị chặn:** Land Officer lưu: "does not have doctype access via role permission for document PAAMS Land Price K Factor" (`03-land-k-factors-err-officer-no-write.png`).

**Góc nhìn HTTT.** Cùng lớp dữ liệu tham chiếu; K tách khỏi bảng giá vì ban hành bởi cấp khác, chu kỳ khác (BR-L05). Phương án thay thế: gộp K vào bảng giá (đơn giản, nhưng mỗi lần K đổi phải sửa cả bảng giá). Đánh đổi: giá khởi điểm phụ thuộc hai Link, người dùng phải chọn đúng cặp [SL: có thể tự động tra theo `effective_from` và địa bàn, hiện chưa làm].

**Kịch bản 30 giây.** "Hệ số K ban hành theo năm và theo thôn, ví dụ Bình An 1,05, Xuyên Tây 1,85. Chỉ quản trị viên nhập; cán bộ tạo thử bị chặn. Giá khởi điểm đấu giá lấy bảng giá nhân K nhân diện tích."

**Ảnh:** `03-land-k-factors-list`, `-form`, `-err-officer-no-write`, `-form-filled-admin`, `-after-create-admin`.

---

## 4. `/land-origin-reviews` Xác minh nguồn gốc đất (trước 01/07/2014)

**Mục đích.** Thẩm tra nguồn gốc sử dụng đất trước khi cấp sổ hoặc chuyển xử phạt (BR-L01: không tự cưỡng chế đất chưa rõ nguồn gốc). DocType `PAAMS Land Origin Review` (Submittable, `XM-.YYYY.-.####`).
**Ai dùng.** Địa chính lập và submit; Lãnh đạo đọc.

**Danh sách** (`04-land-origin-reviews-list.png`): Mã hồ sơ, Thửa đất, Địa bàn, Mốc sử dụng từ ngày, Sử dụng trước 01/07/2014, Kết luận xác minh, Trạng thái.

**Form** (`04-land-origin-reviews-form.png`): Thửa đất (bắt buộc), Người đang sử dụng (Link Người thuê), Mốc sử dụng từ ngày, Kết luận xác minh (bắt buộc: Đủ ĐK cấp sổ giảm quỹ 5% / Thuộc quỹ 5% chuyển xử phạt / Tiếp tục theo dõi), Hồ sơ lịch sử, Tài liệu đính kèm, Căn cứ kết luận. Chỉ đọc: Địa bàn, "Sử dụng trước 01/07/2014" (tự đánh dấu khi Mốc < 01/07/2014).

**Bản ghi mẫu** `XM-2026-0005` trên `THUA-00123` (Origin_Unverified): mốc 01/05/2010, kết luận "Thuộc quỹ 5% (chuyển xử phạt)", hồ sơ lịch sử và căn cứ có tiền tố `DEMO-A2` (`04-land-origin-reviews-form-filled.png`, `-record-draft.png`). Hệ thống tự tính cờ "trước 2014 = Có" (ảnh list). Khi submit (`04-land-origin-reviews-after-submit.png`, thông báo "Đã kích hoạt (Submit) XM-2026-0005", dòng Đã duyệt với biểu tượng mắt): `on_submit` đổi `legal_status` thửa từ `Origin_Unverified` thành `Active_5Percent_Fund` (đã kiểm bằng API: trước/sau). Kết luận "Đủ ĐK cấp sổ" thì code đặt diện tích còn lại về 0, không thử để khỏi làm hỏng dữ liệu.

**Ca bị chặn (ngược chiều):** bản thân màn này không chặn gì khi lưu; điểm chặn là ở màn Xử phạt: hồ sơ xử phạt trên thửa chưa xác minh bị từ chối submit cho tới khi có Xác minh nguồn gốc (xem mục 7, ảnh `07-land-compliance-err-leader-submit-br-l01-origin-unverified.png`). Sau khi XM-2026-0005 được submit, Leader submit lại VP-2026-0005 thành công (`07-land-compliance-leader-submit-ok-after-origin-review.png`).

**Cần quyền:** Land Officer submit được (đúng ma trận `04-data-model`). Quan sát: Địa chính vừa lập vừa submit, không cần Lãnh đạo, trong khi kết luận này mở khóa xử phạt; xem phần góc nhìn HTTT.

**Góc nhìn HTTT.** Lớp ứng dụng; liên hệ `Land Parcel` 1-n `Land Origin Review`. Ràng buộc: BR-L01. Kiểm soát nội bộ: khóa dựa trên trạng thái dữ liệu (legal_status), không dựa vào trí nhớ người dùng. Phương án thay thế: workflow nhiều bước có Lãnh đạo duyệt kết luận. [SL] Có thể tài liệu cố ý cho Địa chính tự submit vì bước duyệt thật nằm ở QĐ xử phạt do Chủ tịch ký. Đánh đổi: nhanh hơn, nhưng một người quyết định mở khóa; nên cân nhắc duyệt chéo khi mở rộng.

**Kịch bản 30 giây.** "Thửa này chưa rõ nguồn gốc: hệ thống cấm lập quyết định xử phạt cho tới khi xác minh xong. Tôi lập hồ sơ xác minh, nhập mốc sử dụng 2010: hệ thống tự đánh dấu trước 2014. Kết luận thuộc quỹ 5%, submit, thửa chuyển sang Active, và hồ sơ xử phạt bị chặn lúc nãy giờ ký được."

**Ảnh:** `04-land-origin-reviews-list`, `-form`, `-form-filled`, `-list-after-create`, `-record-draft`, `-after-submit`.

---

## 5. `/land-inspections` Kiểm tra đất lúa (thực địa)

**Mục đích.** Ghi kết quả kiểm tra thực địa và checklist đất chuyên trồng lúa (hạ mặt bằng ≤ 20% diện tích, sâu ≤ 120 cm). DocType `PAAMS Land Inspection` (không submit, `KT-.YYYY.-.####`, `track_changes`).
**Ai dùng.** Địa chính nhập; Lãnh đạo đọc.

**Danh sách** (`05-land-inspections-list.png`): Mã hồ sơ, Thửa đất, Hợp đồng, Ngày kiểm tra, Đất chuyên trồng lúa, Phát hiện vi phạm, Địa bàn. Seed `KT-2026-0001` (thửa `THUA-00012`, hợp đồng `HD-2026-0001`, ngày 02/12/2026, Không vi phạm).

**Form** (`05-land-inspections-form.png`): Hợp đồng (không bắt buộc), Thửa đất (bắt buộc), Ngày kiểm tra (bắt buộc, mặc định hôm nay), Đã đăng ký chuyển đổi cơ cấu cây trồng, Tỷ lệ hạ thấp mặt bằng (≤ 20%), Độ sâu đào ao/hạ mặt bằng (cm, ≤ 120), Ảnh hưởng thủy lợi/thửa liền kề, Phát hiện vi phạm (Không / Lấn chiếm / Sai mục đích / Cho thuê lại / Bỏ hoang), Ảnh hiện trạng (tải ảnh), Ghi chú, bản đồ vị trí. Chỉ đọc: Địa bàn, "Đất chuyên trồng lúa" (lấy từ thửa).

**Bản ghi mẫu** `KT-2026-0004` trên `THUA-00121` (đất lúa): hạ 30%, sâu 150 cm, ảnh hưởng thủy lợi, ghi chú `DEMO-A2: ...` (`05-land-inspections-form-filled.png`). Lúc nhập để "Phát hiện vi phạm = Không" (mặc định). Sau lưu hệ thống **tự đổi thành "Sai mục đích"** (`05-land-inspections-record-auto-flag.png`) vì vượt ngưỡng: `ty_le_ha_mat_bang > 20`, `do_sau_cm > 120` hoặc có ảnh hưởng thủy lợi. Ô "Đất chuyên trồng lúa" tự tích do thửa là đất lúa. Ghi chú: lần nhập đầu tôi tích nhầm "Đã đăng ký chuyển đổi"; đã sửa lại cho đúng trong bản ghi (tích "Ảnh hưởng thủy lợi", bỏ "Đã đăng ký").

**Ca bị chặn.** Màn này **không chặn** mà tự gắn cờ vi phạm (mềm). Đây là điểm cần nói thật: không có lỗi đỏ như các màn khác. Trong modal chỉ có nút Đóng và Lưu thay đổi, chưa thấy nút "tạo nhanh hồ sơ xử phạt" như `04-data-model` mô tả (xem Màn lỗi).

**Cần quyền Leader:** không có (Standard DocType); Leader chỉ đọc (`05-land-inspections-list-leader.png`).

**Góc nhìn HTTT.** Lớp ứng dụng; dữ liệu thực địa (ảnh, tọa độ GeoJSON) vào hệ thống thông tin để đối soát với hồ sơ. Kiểm soát: ngưỡng lấy từ Legal Policy (`RICE_MAX_LOWER_PCT`, `RICE_MAX_DEPTH_CM`), đổi luật không sửa code. Phương án thay thế: checklist giấy (không truy vết), hoặc app di động chuyên dụng (tốt cho hiện trường, tốn thêm). Đánh đổi: cờ mềm thay vì chặn vì kiểm tra thực địa là ghi nhận sự thật, không được từ chối nhập một sự thật xấu [SL].

**Kịch bản 30 giây.** "Cán bộ đi kiểm tra đất lúa, nhập hạ mặt bằng 30% và sâu 150 cm. Tôi để ô vi phạm là Không, nhưng lưu xong hệ thống tự chuyển thành Sai mục đích vì vượt ngưỡng 20% và 120 cm. Hệ thống không cho nhập sự thật bị che giấu."

**Ảnh:** `05-land-inspections-list`, `-form`, `-form-filled`, `-list-after-create`, `-record-auto-flag`, `-list-leader`.

---

## 6. `/land-recovery` Thu hồi đất và bồi thường

**Mục đích.** Thu hồi đất công ích: thông báo ≥ 60 ngày, bồi thường về đất bị khóa bằng 0, tính chi phí đầu tư còn lại P = (P1+P2+P3+P4)/T1 × T2 (NĐ 88/2024, NĐ 226/2025). DocType `PAAMS Land Recovery` (Submittable, `TH-.YYYY.-.####`).
**Ai dùng.** Địa chính lập; Lãnh đạo submit.

**Danh sách** (`06-land-recovery-list-empty.png`, thôn Bình An chưa có bản ghi): Mã hồ sơ, Thửa đất, Ngày thông báo thu hồi, Ngày dự kiến thu hồi (≥ 60 ngày), Chi phí đầu tư còn lại (P), Tổng quyết toán chi trả, Hợp đồng đang thuê, Trạng thái. Leader thấy seed `TH-2026-0001`, `TH-2026-0002` (Đã duyệt, thôn khác).

**Form** (`06-land-recovery-form.png`, `06-land-recovery-form-bottom.png`):

| Trường | Ý nghĩa | Bắt buộc | Vì sao |
|---|---|---|---|
| Thửa đất | Thửa bị thu hồi | Có | |
| Hợp đồng đang thuê | Hợp đồng liên quan | Không | Có thì T1/T2 tự tính từ hợp đồng; không có thì nhập tay |
| Ngày thông báo thu hồi | | Có | BR-L14 |
| Ngày dự kiến thu hồi | | Có | Cách ngày thông báo ≥ 60 ngày (`RECOVERY_NOTICE_DAYS`) |
| Diện tích thu hồi (m²) | 0 = toàn bộ phần còn lại | Không | Không vượt diện tích quỹ 5% còn lại |
| Bồi thường về đất | **Chỉ đọc, luôn 0** | | Người dùng đất công ích không được bồi thường về đất (BR-L14) |
| Chế độ tính chi phí đầu tư | Có chứng từ / Không chứng từ theo định mức tỉnh | Có | NĐ 88 |
| P1 san lấp, P2 cải tạo, P3 chống xói mòn, P4 khác | Chi phí đầu tư | Không | Bốn khoản quyết toán |
| Tổng P1..P4 quy đổi giá thị trường | Nếu có thì dùng thay tổng P1..P4 | Không | |
| Định mức UBND tỉnh áp dụng | Dùng khi không chứng từ | Không | |
| Ngày thực tế đầu tư, T1, T2 | Thời hạn sử dụng và còn lại (ngày) | Không | Tỷ lệ khấu hao tuyến tính |
| Chi phí đầu tư còn lại (P), Tổng quyết toán chi trả | **Chỉ đọc, tự tính** | | |
| Hoàn trả tiền thuê trả trước, Bồi thường cây trồng/vật nuôi | | Không | Hai khoản cộng vào tổng |
| Quyết định thu hồi | Tệp đính kèm | Không | |

**Bản ghi mẫu** `TH-2026-0003` trên `THUA-00124`: thông báo 12/12/2026, dự kiến thu hồi 01/03/2027 (79 ngày), diện tích 200 m², có chứng từ, P1 30tr + P2 20tr + P3 10tr, T1 = 3650, T2 = 1825, hoàn trả thuê 5tr, cây trồng 3tr (`06-land-recovery-record-draft.png`, `-bottom.png`). Hệ thống tự tính: P = 60tr / 3650 × 1825 = **30.000.000**; tổng chi trả = 30tr + 5tr + 3tr = **38.000.000**; bồi thường về đất = 0 (`06-land-recovery-list-after-create.png`). Đã kiểm bằng API: thửa `THUA-00124` trước 600 m².

Leader submit (`06-land-recovery-leader-submit-result.png`, `06-land-recovery-record-submitted-readonly.png`): `on_submit` trừ diện tích còn lại thửa DEMO từ 600 xuống **400 m²** (đã kiểm bằng API), thanh lý hợp đồng liên quan nếu có (`ly_do_ket_thuc = Thu_Hoi`), ghi `PAAMS Audit Log` (action `LAND_RECOVERY_SUBMITTED`), đóng các việc rà soát liên quan.

**Ca bị chặn đã chụp:**

| Ca | Nhập | Thông báo | Ảnh |
|---|---|---|---|
| Thông báo < 60 ngày | Dự kiến thu hồi 20/01/2027 (39 ngày) | "Thời gian thông báo thu hồi (39 ngày) phải tối thiểu 60 ngày trước khi thu hồi." | `06-land-recovery-err-notice-under-60-days.png` |
| Vượt diện tích còn lại | 700 m² trên thửa còn 600 m² | "Diện tích thu hồi (700.0 m²) vượt quá diện tích quỹ 5% còn lại (600.0 m²)." | `06-land-recovery-err-area-over-remaining.png` |
| Cán bộ tự submit | Land Officer bấm Phê duyệt | "...does not have doctype access via role permission for document PAAMS Land Recovery" | `06-land-recovery-err-officer-cannot-submit.png` |

Bồi thường về đất ≠ 0: không thể nhập từ giao diện (ô xám, chỉ đọc), và server luôn ghi đè về 0 trong `validate`. Do đó không có ca "lỗi" để chụp, chỉ có ô khóa (thể hiện ở ảnh record).

**Cần quyền Leader:** submit quyết định thu hồi (tác động lên thửa, hợp đồng, nhật ký).

**Góc nhìn HTTT.** Lớp ứng dụng: nghiệp vụ nhiều bảng trong một giao dịch (thửa, hợp đồng, việc rà soát, nhật ký kiểm toán). Kiểm soát nội bộ: chứng từ bất biến sau submit; nhật ký kiểm toán; khóa bồi thường đất bằng server (không tin form). Thay thế: bảng tính Excel (không ràng buộc, không truy vết). [SL] Dùng ngày thay vì tháng cho T1/T2 để khớp công thức luật và tránh làm tròn. Đánh đổi: công thức tuyến tính theo ngày đơn giản, nhưng định mức tỉnh (No_Vouchers) là số nhập tay chứ chưa có bảng định mức.

**Kịch bản 30 giây.** "Thông báo thu hồi phải trước ít nhất 60 ngày: tôi đặt 39 ngày, bị chặn. Diện tích vượt phần còn lại cũng bị chặn. Nhập đúng, hệ thống tự tính chi phí đầu tư còn lại 30 triệu và tổng chi trả 38 triệu; bồi thường về đất luôn bằng 0. Chủ tịch xã submit thì quỹ đất của thửa giảm từ 600 xuống 400 mét vuông."

**Ảnh:** `06-land-recovery-list-empty`, `-form`, `-form-bottom`, `-err-notice-under-60-days`, `-err-area-over-remaining`, `-list-after-create`, `-record-draft`, `-record-draft-bottom`, `-err-officer-cannot-submit`, `-leader-submit-result`, `-list-leader-after-submit`, `-record-submitted-readonly`.

---

## 7. `/land-compliance` Xử phạt VPHC

**Mục đích.** Lập hồ sơ xử phạt vi phạm hành chính về đất theo 4 nhóm (lấn chiếm Đ.13, chuyển mục đích Đ.8-10, cho thuê lại Đ.18, bỏ hoang Đ.24), tính mức phạt, hệ số địa bàn, thẩm quyền xã hay tỉnh. DocType `PAAMS Land Violation` (Submittable, `VP-.YYYY.-.####`).
**Ai dùng.** Địa chính lập; Lãnh đạo ký (submit) trong trần.

**Danh sách** (`07-land-compliance-list-empty.png`; Leader: `07-land-compliance-list-leader.png`, 7 hồ sơ): Mã hồ sơ, Thửa đất, Loại địa bàn, Nhóm vi phạm, Mức phạt đề xuất, Thẩm quyền xử phạt, Địa bàn, Trạng thái.

**Form** (`07-land-compliance-form.png`):

| Trường | Ý nghĩa | Bắt buộc | Vì sao |
|---|---|---|---|
| Thửa đất | | Có | Loại địa bàn (Xã/Phường/Đặc khu) lấy từ thửa, chỉ đọc |
| Nhóm vi phạm | Đ.13 / Đ.8-10 / Đ.18 / Đ.24 | Có | Quyết định có nhân đôi hay không |
| Chủ thể vi phạm | Cá nhân / Vợ chồng chung QSDĐ / Tổ chức | Có | Vợ chồng tính như 1 cá nhân; Tổ chức ×2 mức phạt và trần 500tr |
| Đối tượng vi phạm | Link Người thuê | Không | |
| Ngày lập biên bản | Mặc định hôm nay | Không | |
| Diện tích vi phạm (m²) | Tự quy ra ha (ô chỉ đọc) | Không | Không vượt diện tích thửa |
| Số tháng bỏ hoang, Ngày bắt đầu 60 ngày khắc phục | Đ.24 | Không | Hết hạn = ngày bắt đầu + 60 ngày (`ABANDON_FIX_DAYS`), chỉ đọc |
| Bất khả kháng | Miễn phạt, chặn thu hồi | Không | BR-L16 (K.9 Đ.81) |
| Chuyển thu hồi đất theo K.7 Đ.81 | | Không | Với Đ.24 chỉ bật được sau 60 ngày khắc phục |
| Mức phạt cơ bản (cấp Xã) | **Nhập tay** | Không | Chưa có bảng khung phạt (Phase 7) |
| Số lợi bất hợp pháp, Khấu trừ tiền thuê đã nộp NSNN | Đ.18 | Không | Số lợi phải nộp = lợi - khấu trừ, chỉ đọc |
| Số QĐ xử phạt, Trạng thái chấp hành, Số biên lai, Biên bản VPHC | Hồ sơ | Không | |
| Hệ số địa bàn, Hệ số chủ thể, Mức phạt đề xuất, Thẩm quyền | **Chỉ đọc, tự tính** | | BR-L15 |

**Bản ghi mẫu** (3 hồ sơ, số QĐ `DEMO-VP-A2-01..03`; ảnh `07-land-compliance-list-3records.png`):

| Hồ sơ | Thửa | Nhập | Hệ thống tính | Ảnh |
|---|---|---|---|---|
| `VP-2026-0005` | `THUA-00123` (Xã, chưa rõ nguồn gốc) | Lấn chiếm Đ.13, cá nhân, cơ bản 20tr | ×1, đề xuất 20tr, thẩm quyền Chủ tịch xã | `07-land-compliance-list-v1.png` |
| `VP-2026-0006` | `THUA-00122` (Phường) | Lấn chiếm Đ.13, cá nhân, cơ bản 150tr | Hệ số địa bàn **2**, đề xuất **300tr**, thẩm quyền **Chuyển Chủ tịch UBND cấp tỉnh** | `07-land-compliance-record-phuong-x2-escalate.png`, `-bottom.png` |
| `VP-2026-0007` | `THUA-00122` (Phường) | Cho thuê lại Đ.18, cơ bản 150tr, lợi bất hợp pháp 30tr, khấu trừ 10tr | Hệ số địa bàn **1** (Đ.18 không ×2), đề xuất 150tr, số lợi phải nộp **20tr**, thẩm quyền xã | `07-land-compliance-record-d18-no-x2.png`, `-bottom.png` |

So sánh `VP-0006` và `VP-0007` là cách minh họa rõ nhất BR-L15: cùng thửa Phường, cùng mức cơ bản 150tr, khác nhóm nên ×2 hay ×1.

**Ca bị chặn đã chụp (Leader bấm "Phê duyệt / Kích hoạt"):**

| Ca | Thông báo | Ảnh |
|---|---|---|
| Thửa chưa rõ nguồn gốc (`VP-2026-0005`, thửa `Origin_Unverified`) | "Thửa đất thuộc diện chưa rõ nguồn gốc hoặc lấn chiếm trước 01/07/2014 (BR-L01). Bắt buộc hoàn thành Xác minh nguồn gốc (PAAMS Land Origin Review) trước khi ban hành QĐ xử phạt." | `07-land-compliance-err-leader-submit-br-l01-origin-unverified.png` |
| Vượt trần (`VP-2026-0006`, 300tr > 250tr) | "Mức phạt đề xuất vượt trần thẩm quyền cấp xã/phường (250 triệu cá nhân / 500 triệu tổ chức). Chủ tịch UBND cấp xã không được ban hành QĐ xử phạt — bắt buộc chuyển hồ sơ lên Chủ tịch UBND cấp tỉnh." | `07-land-compliance-err-leader-submit-over-cap-escalate.png` |

Sau khi Xác minh nguồn gốc `XM-2026-0005` được submit (mục 4), Leader submit lại `VP-2026-0005`: thành công, thông báo "Đã kích hoạt (Submit) VP-2026-0005", dòng chuyển chỉ đọc (`07-land-compliance-leader-submit-ok-after-origin-review.png`).

**Cần quyền Leader:** submit/ký QĐ xử phạt trong trần xã. Trên trần, hồ sơ bị khóa ở cấp xã (chưa thấy trên giao diện nút "chuyển tỉnh" riêng; xem Màn lỗi).

**Góc nhìn HTTT.** Lớp ứng dụng; đây là ví dụ rõ nhất "luật như dữ liệu": hệ số ×2, trần 250tr/500tr, 60 ngày đọc từ `Legal Policy`. Kiểm soát nội bộ: phân tách thẩm quyền (xã/tỉnh) bằng dữ liệu, không bằng niềm tin; BR-L01 chặn dựa trên trạng thái thửa; chứng từ bất biến sau submit. Phương án thay thế: tính phạt ngoài hệ thống bằng Excel (sai sót, không truy vết); hoặc hardcode ×2 (đổi luật là phải deploy). [SL] Tách `he_so_dia_ban` và `he_so_chu_the` thành hai hệ số độc lập để cộng hưởng đúng khi Tổ chức tại Phường. Đánh đổi: mức phạt cơ bản vẫn nhập tay, nên độ tin cậy phụ thuộc người nhập tới khi có bảng khung phạt.

**Kịch bản 30 giây.** "Cùng một thửa ở địa bàn Phường, cùng mức cơ bản 150 triệu: lấn chiếm Điều 13 hệ thống nhân đôi lên 300 triệu và chuyển cấp tỉnh vì vượt trần 250 triệu; cho thuê lại Điều 18 giữ nguyên 150 triệu. Thửa chưa rõ nguồn gốc thì Chủ tịch xã bấm ký cũng bị chặn, phải xác minh nguồn gốc trước. Xác minh xong, ký thành công."

**Ảnh:** `07-land-compliance-list-empty`, `-form`, `-list-v1`, `-list-3records`, `-record-phuong-x2-escalate`, `-record-phuong-x2-escalate-bottom`, `-record-d18-no-x2`, `-record-d18-no-x2-bottom`, `-err-leader-submit-br-l01-origin-unverified`, `-err-leader-submit-over-cap-escalate`, `-leader-submit-ok-after-origin-review`, `-list-leader`.

---

## Ảnh bổ sung

`00-legal-policies-admin.png`: màn `/legal-policies` của Admin ("Legal Rule Versioning ... không cần sửa code"). Giá trị đang hiệu lực từ 01/01/2026: `MAX_LEASE_YEARS` 10, `CPI_CYCLE_YEARS` 5, `MAX_AUCTION_FEE_PCT` 10, `DEPOSIT_MIN_PCT` 5, `DEPOSIT_MAX_PCT` 20, `RECOVERY_NOTICE_DAYS` 60, `ABANDON_FIX_DAYS` 60, `COMMUNE_FINE_CAP_IND` 250.000.000, `COMMUNE_FINE_CAP_ORG` 500.000.000, `RICE_MAX_LOWER_PCT` 20, `RICE_MAX_DEPTH_CM` 120. Đây là bằng chứng "luật là dữ liệu có `effective_from`", nhưng nhắc lại: các giá trị chưa được chuyên gia pháp lý xác nhận. (Màn này thuộc agent D; ở đây chỉ lấy ảnh để đối chiếu.)

Tổng: 63 ảnh PNG.

---

## Màn lỗi/giới hạn

1. **Child table chưa có input trên giao diện** (đúng như Phase 7 ghi "còn lại: input Child Table"). Form đấu giá không có phần "Danh sách người tham gia" (`bidders`). Hệ quả: `so_nguoi_hop_le` luôn 0 khi nhập từ UI, nên **không thể tạo phiên "Thành công" từ giao diện**, kể cả phiên đủ 2 người. Cũng không demo được người tham gia bị cấm đấu giá hay trùng người. Ca Thành công chỉ xem được ở seed (`DG-2026-0002`, 3 người) nhưng modal cũng không hiện danh sách. Không cố hack.
2. **Lý do không thành hiện mã thô** (`Khong_Co_Nguoi_Hoac_1_Nguoi_DK`, `Chi_1_Nguoi_Du_Hoac_Tra_Gia`, `Rut_Gia_Hoac_Ly_Do_Khac`), chưa có nhãn tiếng Việt, khác các Select khác đã dịch.
3. **Nút Sửa/Xóa trên Bảng giá và Hệ số K hiện cho Địa chính** dù backend chỉ cho Admin. Bấm lưu mới bị chặn. Thông báo chặn bằng tiếng Anh ("does not have doctype access via role permission...") và chưa chỉ rõ "chỉ Admin". Giao diện không ẩn nút theo quyền.
4. **Danh sách Địa chính chỉ thấy thôn đã chọn** (Bình An). Dữ liệu seed đấu giá, thu hồi, xử phạt của thôn khác chỉ thấy bằng Leader ("Toàn địa bàn xã"). Màn Đấu giá, Thu hồi, Xử phạt của Địa chính lúc đầu trống (xem `-list-empty`); không phải lỗi, nhưng khi demo bằng Địa chính cần tự tạo bản ghi hoặc dùng Leader để thấy seed.
5. **Xác minh nguồn gốc: Địa chính tự submit**, kết luận "Thuộc quỹ 5%" đổi `legal_status` và mở khóa xử phạt mà không qua Lãnh đạo. Khớp ma trận `04-data-model` nhưng đáng nêu như điểm yếu kiểm soát nội bộ.
6. **Kiểm tra đất lúa không chặn**, chỉ tự đổi "Phát hiện vi phạm" sang "Sai mục đích". Không thấy nút "tạo nhanh hồ sơ xử phạt" mà `04-data-model-doctypes.md` mô tả (modal chỉ có Đóng, Lưu thay đổi).
7. **Xử phạt: không thấy nút/luồng "chuyển lên tỉnh" riêng.** Vượt trần chỉ khóa submit cấp xã (thẩm quyền hiện "Chuyển Chủ tịch UBND cấp tỉnh"); code có `flags.allow_provincial_escalation` nhưng giao diện chưa dùng. `Mức phạt cơ bản` nhập tay (chưa có bảng khung phạt theo bậc diện tích, đúng như Phase 7 ghi). Mức ×2 cho Tổ chức (`he_so_chu_the`) chỉ xác nhận qua code, không chụp.
8. **Đấu giá không kiểm khớp** Bảng giá với loại đất của thửa, hay Hệ số K với địa bàn của thửa; seed `DG-2026-0002` đã dùng K của Bình An cho thửa thôn Mỹ Hòa [quan sát từ ảnh seed và code `validate`]. Bảng giá/K không có kiểm tra chồng lấn hiệu lực.
9. **Thu hồi không có trường văn bản để gắn `DEMO-`**; nhận diện bản ghi chỉ qua thửa `DEMO-A2` (`THUA-00124`). Khi có Hợp đồng liên kết thì T1/T2 tự tính lại; khi không có thì nhập tay (bản mẫu dùng nhập tay).
10. Không thử: bỏ cọc (Bo_Coc) và cấm đấu giá 12 tháng (cần người tham gia/người trúng, mà người trúng chọn được nhưng `on_submit` sẽ sửa dữ liệu `PAAMS Lessee` seed); bất khả kháng; Đ.24 sau 60 ngày; kết luận "Đủ ĐK cấp sổ". Lý do: sẽ sửa dữ liệu seed hoặc cần dữ liệu ngoài phạm vi DEMO. Chỉ đọc code, chưa chứng kiến.
11. Các hành vi tự đồng bộ vào thửa (số lần đấu giá, diện tích còn lại, `legal_status`) chỉ kiểm bằng API đọc, chưa mở lại màn Hồ sơ thửa để chụp.
12. Có agent khác dùng cùng tài khoản Địa chính cùng lúc (tạo thửa `DEMO-99`, `XM-2026-0004` trên `THUA-00126`); không phải của A2, không đụng tới.

## Bản ghi DEMO- đã tạo

| Loại | Mã | Nhận diện | Trạng thái cuối | Tác động phụ |
|---|---|---|---|---|
| Thửa đất | `THUA-00121` | `to_ban_do = DEMO-A2`, `so_thua = A2-01`, Xã, 1000 m², đất lúa | Active, Vacant | `failed_auction_count = 1` (do `DG-2026-0006` submit) |
| Thửa đất | `THUA-00122` | `A2-02`, Phường, 800 m² | Active | không |
| Thửa đất | `THUA-00123` | `A2-03`, Xã, 900 m² | `Origin_Unverified` chuyển thành `Active_5Percent_Fund` | do `XM-2026-0005` submit |
| Thửa đất | `THUA-00124` | `A2-04`, Xã, 600 m² | Diện tích còn lại 400 m² | do `TH-2026-0003` submit |
| Đấu giá | `DG-2026-0006` | số QĐ `DEMO-QD-A2-01`, thửa `THUA-00121` | Đã duyệt (submit bởi Leader) | |
| Bảng giá đất | `BG-2026-00004` | tỉnh "DEMO-TP Đà Nẵng", NQ `DEMO-NQ-A2` | Lưu | tạo bởi Admin |
| Hệ số K | `HSK-2026-0018` | QĐ `DEMO-QD-K-A2`, Bình An, nông nghiệp khác, K 1,2 | Lưu | tạo bởi Admin |
| Xác minh nguồn gốc | `XM-2026-0005` | thửa `THUA-00123`, ghi chú `DEMO-A2` | Đã duyệt (submit bởi Địa chính) | đổi `legal_status` thửa |
| Kiểm tra | `KT-2026-0004` | thửa `THUA-00121`, ghi chú `DEMO-A2` | Lưu | |
| Thu hồi | `TH-2026-0003` | thửa `THUA-00124` (không có trường văn bản) | Đã duyệt (submit bởi Leader) | trừ 200 m², ghi Audit Log |
| Xử phạt | `VP-2026-0005` | số QĐ `DEMO-VP-A2-01`, thửa `THUA-00123` | Đã duyệt (Leader) | |
| Xử phạt | `VP-2026-0006` | `DEMO-VP-A2-02`, thửa `THUA-00122` | Dự thảo (bị chặn vượt trần) | |
| Xử phạt | `VP-2026-0007` | `DEMO-VP-A2-03`, thửa `THUA-00122` | Dự thảo | |

Bản ghi seed không bị sửa hay xóa. Dọn dẹp: bản ghi đã submit phải **Hủy (Cancel)** trước khi xóa (Admin có quyền cancel); hủy `TH-2026-0003` hoàn lại diện tích (code `on_cancel`). Dọn theo thứ tự: Xử phạt, Thu hồi, Xác minh, Đấu giá (hủy rồi xóa), Kiểm tra, Bảng giá/K (Admin), cuối cùng 4 thửa `DEMO-A2`.
