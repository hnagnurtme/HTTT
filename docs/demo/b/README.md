# Demo nhóm sidebar "Tài sản công" (Agent B)

Phạm vi: `/infra`, `/condition-assessments`, `/equipment`, `/asset-movements`, `/maintenance-plans`, `/maintenance-logs`, `/incidents` trên `http://nam-phuoc.localhost:5174`. Thêm 1 ảnh bằng chứng `/review-tasks`.

Chụp ngày 12/12/2026 (giờ server) bằng Chrome headless (puppeteer-core), viewport 1600 px. Mọi mô tả dưới đây dựa trên ảnh thật và phản hồi thật của hệ thống. Chỗ nào là suy luận ghi `[SL]`, chỗ chỉ đọc từ mã nguồn mà chưa chạy thử ghi `[MÃ]`.

## 0. Đọc nhanh trước khi demo

- Tài khoản: `csvc@nam-phuoc.local` (Asset Officer, phạm vi **Thôn Hà Nam**, sidebar chỉ có nhóm Tài sản công và Rà soát & AI, không có Quỹ đất: ảnh `00-csvc-home-sidebar-khong-co-nhom-quy-dat.png`). `lanhdao@nam-phuoc.local` (Leader, phạm vi "Toàn địa bàn xã").
- Form tạo mới mở dạng cửa sổ (modal) sinh tự động từ DocType (`Tự động đồng bộ 88 trường (17 Custom Field)` cho Asset). Trường nhãn `PAAMS` là Custom Field của app `paams`; trường không nhãn là trường gốc ERPNext.
- Đối tượng ERPNext tái dùng: `Asset`, `Asset Maintenance`, `Asset Maintenance Log`, `Asset Movement`. Đối tượng tự xây: `PAAMS Condition Assessment`, `PAAMS Incident`.
- **4 điểm hay lỗi khi demo** (chi tiết ở mục "Màn lỗi/giới hạn"): (1) ô "Người đánh giá/Người báo cáo" mặc định `__user` làm lưu lỗi, phải bấm xóa ô trước; (2) `/asset-movements` và `/maintenance-plans` không tạo mới được từ giao diện vì form thiếu bảng con; (3) không có nút in tem QR trên giao diện; (4) lịch ≤ 15 ngày chỉ hiện ở `/review-tasks`, không có cảnh báo màu trong `/maintenance-logs`.
- Dữ liệu demo (DEMO-) đã tạo xem cuối file. Đừng tạo trùng số serial `DEMO-SN-0001`.

## 1. `/infra` Hạ tầng công cộng (D2.1)

**Mục đích.** Sổ công trình công cộng của xã (nhà văn hóa, trạm y tế, trường học, chợ). Mỗi công trình là một `Asset` có `paams_loai = Công trình hạ tầng`. **Ai dùng.** Asset Officer tạo/sửa; Leader xem; Land Officer chỉ xem (qua `Asset Conversion`).

**Danh sách** (`01-infra-danh-sach.png`): ô tìm theo mã/tên, nút đổi cột, nút làm mới, nút `Tạo mới`. Cột: Tên tài sản (kèm mã), Danh mục tài sản, Địa bàn, Mức xuống cấp (PAAMS), Phân loại PAAMS, Số serial (thiết bị), Trạng thái (Dự thảo / Đã duyệt), Thao tác (sửa/xem, xóa). Không có bộ lọc theo cột, chỉ có tìm kiếm. Seed thấy 2 công trình (đều Thôn Hà Nam), vì `csvc@` bị khóa theo địa bàn.

**Form tạo mới** (`01b`, `01c-infra-form-day-du.png`, `01d-infra-form-da-dien.png`):

| Trường | Bắt buộc | Ý nghĩa và vì sao có |
|---|---|---|
| Đơn vị quản lý (`company`) | Có | Pháp nhân sở hữu tài sản. Gốc ERPNext, ở đây chỉ có `UBND Xã Nam Phước`. Là ranh giới của một xã |
| Mã hàng hóa mẫu (`item_code`) | Có | ERPNext bắt buộc mỗi Asset gắn một Item. App tạo sẵn Item mẫu `PAAMS-ITEM-*` (Nhà văn hóa, Trạm y tế, Máy chiếu...) để người dùng cấp xã khỏi phải hiểu khái niệm Item |
| Tài sản hiện có (`is_existing_asset`) | Không (mặc định bật) | Công trình đã có từ trước, không đi qua hóa đơn mua. Khớp thực tế cấp xã. Khấu hao đã tắt (`calculate_depreciation = 0`) [MÃ] |
| Tên tài sản | Có | Tên hiển thị |
| Danh mục tài sản | Khóa | Tự lấy theo Item (thấy "Nhà văn hóa" sau khi lưu) |
| Địa bàn (`location`) | Có | Thôn/xã quản lý. Nền của phân quyền theo địa bàn |
| Phân loại PAAMS | Có | `Công trình hạ tầng` hoặc `Thiết bị, dụng cụ`. Quyết định trang nào hiển thị bản ghi (`/infra` hay `/equipment`) và URL QR |
| Loại công trình | Không | Nhà văn hóa / Trạm y tế / Trường học / Chợ-Công trình công cộng / Khác |
| Địa chỉ công trình | Không | Văn bản địa chỉ |
| Vị trí & Ranh giới trên bản đồ | Không | Bản đồ Leaflet, vẽ điểm/đa giác, lưu GeoJSON WGS84 |
| Đơn vị quản lý trực tiếp | Không | Đơn vị trực tiếp khai thác (ví dụ ban quản lý thôn) |
| Diện tích sàn (m2), Số phòng, Năm đưa vào sử dụng | Không | Thông số kỹ thuật phục vụ đánh giá và lập kế hoạch bảo trì |
| Mức xuống cấp | **Khóa** | Chỉ do `Đánh giá xuống cấp` cập nhật. Tránh sửa tay không có chứng từ |
| Thửa đất 5% nguồn gốc | **Khóa** | Chỉ do `Asset Conversion` từ module Quỹ đất điền |
| Nguồn hình thành | Không | Ngân sách xã / Cấp trên cấp / Tài trợ-Xã hội hóa / Chuyển đổi đất công ích |
| Tình trạng sử dụng | Không | Đang sử dụng / Hư hỏng / Chờ thanh lý / Đã thanh lý |
| Đường dẫn QR hồ sơ | **Khóa** | Hệ thống tự tính |
| Ngày mua / Tiếp nhận | Có | `purchase_date`, ERPNext bắt buộc |
| Ngày đưa vào sử dụng, Nguyên giá | Không | Giá trị sổ sách (khấu hao tắt) |

**Bản ghi DEMO-.** `DEMO-Nhà văn hóa thôn mẫu` → `ACC-ASS-2026-00051` (`01e-infra-sau-luu-va-sau-danh-gia.png`, `01f-infra-ban-ghi-demo.png`). Hệ thống tự sinh: mã `ACC-ASS-.YYYY.-`; trạng thái **Dự thảo** (docstatus 0, nút `Phê duyệt / Kích hoạt` để chuyển Đã duyệt; chưa bấm vì không cần cho demo); Danh mục = Nhà văn hóa; Mức xuống cấp = Tốt; `paams_qr_code_url = /#/infra?search=ACC-ASS-2026-00051`; khấu hao tắt.

**Ca bị chặn.** Màn này không có ràng buộc nghiệp vụ riêng ngoài trường bắt buộc (`Tên`, `Địa bàn`, `Ngày mua`, `Đơn vị`, `Mã hàng hóa`); chưa chụp ca chặn riêng. Điểm đáng nói: "Mức xuống cấp" bị khóa trên form, chỉ đổi qua mục 2.

**Cần Leader.** Phê duyệt (submit) tài sản không bắt buộc Leader trong mã; Asset Officer thấy nút `Phê duyệt / Kích hoạt`. [MÃ] chưa thử bấm.

**Góc nhìn HTTT.**
- Lớp kiến trúc: tầng ứng dụng (Frappe) + tầng giao tiếp React sinh form từ metadata DocType. DocType `Asset` + 10 Custom Field `paams_*` (`paams_loai`, `paams_loai_cong_trinh`, `paams_dien_tich_san`, `paams_so_phong`, `paams_nam_su_dung`, `paams_muc_xuong_cap`, `paams_nguon_hinh_thanh`, `paams_tinh_trang_su_dung`, `paams_qr_code_url`...).
- Kiểm soát nội bộ: trường dẫn xuất bị khóa (mức xuống cấp, thửa nguồn gốc, QR); phân quyền kép Vai trò x Địa bàn (csvc chỉ thấy Hà Nam).
- Vì sao tái dùng ERPNext Assets thay vì tự xây: sổ tài sản, danh mục, vị trí, vòng đời Draft/Submitted, lịch sử sửa đổi đều có sẵn; thứ thiếu (loại công trình, mức xuống cấp, QR) bổ sung bằng Custom Field, không fork lõi, nâng cấp được. Tự xây thì phải tự viết lại toàn bộ phần chung và chịu bảo trì [SL].
- Đánh đổi: form mang trường ERPNext không cần cho cấp xã (Item, Đơn vị quản lý, nguyên giá), phải che bớt bằng lớp giao diện; "Item mẫu" là mẹo để thỏa ràng buộc ERPNext.

**Kịch bản 30 giây.** "Đây là sổ công trình xã. Mỗi công trình là một Asset của ERPNext, em thêm vài trường riêng như loại công trình, mức xuống cấp, vị trí trên bản đồ. Em tạo thử Nhà văn hóa mẫu: hệ thống tự sinh mã, tự gán đường dẫn QR, và mức xuống cấp bị khóa, chỉ đổi được bằng một phiếu đánh giá, để mọi thay đổi có chứng từ."

**Ảnh:** `01-infra-danh-sach.png`, `01b-infra-form-tao-moi.png`, `01c-infra-form-day-du.png`, `01d-infra-form-da-dien.png`, `01e-infra-sau-luu.png`, `01e-infra-sau-luu-va-sau-danh-gia.png`, `01f-infra-ban-ghi-demo.png`.

## 2. `/condition-assessments` Đánh giá xuống cấp (D2.1.3)

**Mục đích.** Chấm mức xuống cấp có ngày, người, ảnh; cập nhật lên công trình; gợi ý lập kế hoạch bảo trì khi nghiêm trọng. **Ai dùng.** Asset Officer, Land Officer, Leader, Admin.

**Danh sách** (`02-condition-assessments-danh-sach.png`): cột Mã hồ sơ (`DGCS-`), Công trình/Tài sản, Địa bàn, Ngày đánh giá, Mức xuống cấp, Người đánh giá. Chỉ có ô tìm kiếm.

**Form** (`02b`, `02c-condition-assessments-form-da-dien.png`):

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| Công trình / Tài sản | Có | Link `Asset`. Dropdown hiển thị mã + tên |
| Ngày đánh giá | Có | Mặc định hôm nay |
| Mức xuống cấp | Có | Tốt / Xuống cấp nhẹ / Xuống cấp nghiêm trọng |
| Người đánh giá | Không | Link User. **Mặc định hiện chữ `__user`, lưu sẽ lỗi** (xem mục lỗi) |
| Ảnh hiện trạng | Không | Tệp riêng tư, bằng chứng thực địa |
| Ghi chú chi tiết | Không | Văn bản |
| (Địa bàn) | Ẩn, tự lấy | Lấy từ tài sản khi lưu [MÃ] |

**Bản ghi DEMO-.** Đánh giá `ACC-ASS-2026-00051` mức *Xuống cấp nghiêm trọng*, ghi chú "DEMO-Mái tôn thấm dột...". Lần lưu đầu **bị chặn**: `Could not find Người đánh giá: __user` (`02c2-condition-assessments-loi-__user.png`); bấm xóa ô Người đánh giá rồi lưu được → `DGCS-2026-0014` (`02d-condition-assessments-sau-luu.png`, cột Người đánh giá hiện `—`). Hệ thống tự sinh/cập nhật (xác nhận bằng cách đọc lại dữ liệu qua API của chính app):
- `Asset ACC-ASS-2026-00051.paams_muc_xuong_cap` đổi từ Tốt thành **Xuống cấp nghiêm trọng**.
- **Notification Log** gửi `csvc@nam-phuoc.local`: "Công trình ACC-ASS-2026-00051 xuống cấp nghiêm trọng — đề nghị lập Kế hoạch bảo trì." (loại Alert, gắn Asset). Giao diện React không có chuông thông báo trong ảnh nên chỉ thấy qua dữ liệu, không thấy trên màn. Theo mã, thông báo chỉ sinh **khi tài sản chưa có Asset Maintenance** [MÃ]; sau khi tạo kế hoạch, đánh giá nghiêm trọng khác sẽ không báo nữa.

**Ca bị chặn.** Lỗi `__user` ở trên (là lỗi giao diện, không phải ràng buộc nghiệp vụ).

**Cần Leader.** Không.

**Góc nhìn HTTT.** Tầng ứng dụng: DocType tự xây `PAAMS Condition Assessment`, hook `on_update` đẩy dữ liệu sang `Asset`. Kiểm soát nội bộ: mọi thay đổi mức xuống cấp có chứng từ, người, ngày; có lịch sử (`track_changes`). Máy nhắc, người quyết: hệ thống chỉ gợi ý (Notification Log), không tự lập kế hoạch. Thay thế: để tự sửa trường trên Asset (đơn giản, mất truy vết) hoặc dùng ERPNext Asset Repair/Value Adjustment (thiên về kế toán, quá nặng cho cấp xã) [SL]. Đánh đổi: thêm 1 DocType và 1 màn nhập, đổi lại có lịch sử đánh giá theo thời gian.

**Kịch bản 30 giây.** "Cán bộ đi kiểm tra, chấm mức xuống cấp kèm ảnh. Em chấm Nghiêm trọng: ngay lập tức mức xuống cấp của công trình đổi theo, và hệ thống gửi thông báo đề nghị lập kế hoạch bảo trì. Máy chỉ nhắc, người quyết định lập kế hoạch."

**Ảnh:** `02-condition-assessments-danh-sach.png`, `02b-condition-assessments-form-tao-moi.png`, `02c-condition-assessments-form-da-dien.png`, `02c2-condition-assessments-loi-__user.png`, `02d-condition-assessments-sau-luu.png`.

## 3. `/equipment` Thiết bị & Tem QR (D2.2)

**Mục đích.** Sổ thiết bị, dụng cụ, mỗi thiết bị một định danh duy nhất (serial) và một mã QR dẫn về hồ sơ. **Ai dùng.** Asset Officer; Leader duyệt thanh lý.

**Danh sách** (`03-equipment-danh-sach.png`): cột Tên tài sản, Danh mục, Địa bàn, Số serial, Cán bộ giữ thiết bị, Phân loại, Trạng thái. Nút Tạo mới. **Không có nút in tem hay xem QR** (xem mục lỗi).

**Form** (`03b-equipment-form-tao-moi.png`, `03c-equipment-form-da-dien-trung-serial.png`): giống mục 1 nhưng `Phân loại` mặc định "Thiết bị, dụng cụ" và có thêm các trường dưới.

| Trường riêng thiết bị | Bắt buộc | Ý nghĩa |
|---|---|---|
| Model / Nhãn hiệu | Không | Ví dụ Epson EB-X06 |
| Số Serial (`paams_serial_no`) | Không nhưng **duy nhất** | Định danh vật lý. Trùng thì chặn (D2.2.3) |
| Cán bộ giữ thiết bị | Không | Link User, phục vụ điều chuyển và kiểm kê |
| Phòng ban (`department`) | Không | Link Department (gốc ERPNext) |
| Tình trạng sử dụng | Không | Đang sử dụng / Hư hỏng / Chờ thanh lý / **Đã thanh lý** (chỉ Leader được chuyển sang) |
| Đường dẫn QR hồ sơ | **Khóa** | Tự tính khi lưu |

**Bản ghi DEMO-.** `DEMO-Máy chiếu hội trường` (Máy chiếu, Epson EB-X06 (DEMO), serial `DEMO-SN-0001`, mua 15/03/2023, nguyên giá 12.500.000) → `ACC-ASS-2026-00052`, trạng thái Dự thảo (`03e-equipment-sau-luu.png`, `03f-equipment-ban-ghi-demo.png`). Tự sinh: mã; Danh mục = Máy chiếu; `paams_qr_code_url = /#/equipment?search=ACC-ASS-2026-00052`; Mức xuống cấp Tốt.

**Tem QR.** Giao diện 5174 không có Print Format 50x30 mm (danh sách Print Format cho DocType Asset trả rỗng khi đọc bằng `csvc@`, và không thấy nút in). Em gọi API có sẵn `paams.tai_san.qr.get_qr_svg?asset=ACC-ASS-2026-00052` (trả SVG mã QR hợp lệ) rồi dựng thử khung tem: `03h-equipment-tem-qr-tai-dung-tu-API.png`. **Đây là ảnh tái dựng, không phải Print Format thật**; chữ bên cạnh do em thêm. Mở đường dẫn QR `#/equipment?search=ACC-ASS-2026-00052` thì ra danh sách thiết bị đầy đủ, **ô tìm kiếm không được điền, không lọc** (`03g-equipment-quet-qr-mo-ho-so.png`); tài liệu `02-functional-modules.md` ghi `/app/asset/<name>`, thực tế là đường dẫn React.

**Ca bị chặn** (đã chạy):
- **Trùng serial.** Nhập `PAAMS-NP-2026-029` (đang thuộc `ACC-ASS-2026-00042`) → thông báo đỏ: "Số serial 'PAAMS-NP-2026-029' đã tồn tại trên tài sản ACC-ASS-2026-00042." (`03d-equipment-chan-trung-serial.png`). Sửa thành `DEMO-SN-0001` thì lưu được.
- **Thanh lý bởi Asset Officer.** Mở `ACC-ASS-2026-00052`, đổi Tình trạng thành "Đã thanh lý", `csvc@` lưu → bị chặn: "Chỉ Lãnh đạo UBND (PAAMS Leader) mới có thẩm quyền phê duyệt chuyển thiết bị sang 'Đã thanh lý' (D2.2.6)." (`03i-equipment-chan-thanh-ly-boi-asset-officer.png`).

**Cần Leader.** `lanhdao@` mở cùng bản ghi, đổi sang "Đã thanh lý", lưu thành công (`03k-equipment-leader-thanh-ly-thanh-cong.png`, xác nhận `paams_tinh_trang_su_dung = Đã thanh lý`). Lưu ý: Leader nhìn thấy toàn bộ thiết bị toàn xã (`03j-equipment-leader-danh-sach.png`). Cơ chế là kiểm tra vai trò trong mã khi trường đổi sang "Đã thanh lý", không phải Workflow của Frappe, và chưa dùng chức năng Scrap Asset của ERPNext [MÃ].

**Góc nhìn HTTT.**
- Kiểm soát nội bộ: duy nhất định danh (serial) chặn ở tầng ứng dụng (hook `validate` của `Asset`); **phân tách nhiệm vụ** (người đề xuất khác người duyệt thanh lý).
- Lớp kiến trúc: logic nằm ở backend (`paams/tai_san/hooks.py`), không chỉ ẩn nút; có thể thử bằng API nên chặn là thật.
- Thay thế cho QR: RFID (đắt, không cần cho cấp xã), mã vạch dán sẵn của ERPNext. QR + URL là rẻ nhất, quét bằng điện thoại. Đánh đổi: QR dẫn về URL nội bộ (host UI cấu hình qua `paams_ui_url`), đổi tên miền thì tem cũ hỏng [SL].
- Hạn chế duyệt: kiểm tra theo vai trò trong code, đổi chính sách phải sửa code; dùng Workflow sẽ cấu hình được và có nhật ký chuyển trạng thái [SL].

**Kịch bản 30 giây.** "Mỗi thiết bị một serial duy nhất: em thử nhập trùng, hệ thống từ chối và chỉ ra thiết bị đang giữ serial đó. Thanh lý là việc lớn: cán bộ cơ sở vật chất bấm thì bị chặn, chỉ Lãnh đạo mới chuyển được sang 'Đã thanh lý'. Đó là phân tách nhiệm vụ."

**Ảnh:** `03-equipment-danh-sach.png`, `03b-...form-tao-moi.png`, `03c-...form-da-dien-trung-serial.png`, `03d-...chan-trung-serial.png`, `03e-...sau-luu.png`, `03f-...ban-ghi-demo.png`, `03g-...quet-qr-mo-ho-so.png`, `03h-...tem-qr-tai-dung-tu-API.png`, `03i-...chan-thanh-ly-boi-asset-officer.png`, `03j-...leader-danh-sach.png`, `03k-...leader-thanh-ly-thanh-cong.png`.

## 4. `/asset-movements` Điều chuyển thiết bị (D2.2.4)

**Mục đích.** Phiếu điều chuyển/cấp phát/tiếp nhận thiết bị giữa phòng ban, người giữ, lưu vết bàn giao. **Ai dùng.** Asset Officer, Leader, Admin (Land Officer không thấy mục này).

**Danh sách** (`05-asset-movements-danh-sach.png`): cột Mã (`ACC-ASM-`), Mục đích điều chuyển, Ngày điều chuyển, Đơn vị quản lý, Trạng thái. Seed có 49 phiếu "Tiếp nhận", đã duyệt, gồm cả thiết bị của thôn khác (ví dụ phiếu `ACC-ASM-2026-00120` chứa `ACC-ASS-2026-00050` đích Thôn Triều Châu). Danh sách này không bị giới hạn theo Thôn Hà Nam.

**Form** (`05b-asset-movements-form-tao-moi.png`): chỉ 3 trường: Đơn vị quản lý (bắt buộc), Mục đích điều chuyển (bắt buộc: Cấp phát sử dụng / Tiếp nhận / Điều chuyển nội bộ / Điều chuyển và cấp phát), Ngày điều chuyển (bắt buộc, ngày-giờ).

**Bản ghi DEMO-.** **Không tạo được.** Lưu phiếu "Điều chuyển nội bộ" thì báo: `Error: Data missing in table: Assets` (`05d-asset-movements-ket-qua-tao.png`). Form không có bảng con "Assets" (tài sản, từ/đến phòng ban/người) nên không chỉ định được thiết bị nào chuyển cho ai. Mở phiếu seed (`05e-asset-movements-xem-phieu-seed.png`) cũng không thấy danh sách tài sản. Dữ liệu thật có bảng con (đọc được qua API). Hai Custom Field `Asset Movement Item.paams_from_department/to_department` vì thế chưa dùng được qua giao diện. Không có bản ghi DEMO- ở màn này.

**Ca bị chặn.** Lỗi thiếu bảng con ở trên.

**Cần Leader.** Không có bước duyệt riêng trong mã đã đọc; phiếu seed ở trạng thái Đã duyệt (docstatus 1, tức đã submit) [MÃ].

**Góc nhìn HTTT.** Tầng ứng dụng: ERPNext `Asset Movement` (DocType gốc, submittable) + Custom Field phòng ban. Kiểm soát nội bộ: phiếu đã submit là chứng từ bất biến, muốn sửa phải hủy và lập lại (nguyên tắc 1). Thay thế: chỉ sửa trường "người giữ" trên Asset (nhanh, mất lịch sử bàn giao). Đánh đổi: phải thêm bước lập phiếu, đổi lại truy vết được ai giữ gì vào lúc nào. Giao diện sinh form tự động bỏ sót bảng con là rủi ro chung của cách làm metadata-driven [SL].

**Kịch bản 30 giây.** (Khuyên: chỉ mở danh sách và giải thích, tránh bấm Tạo mới.) "Mọi lần đổi người giữ thiết bị là một phiếu có ngày và chứng từ, đã duyệt thì không sửa được. Phần lập phiếu mới trên giao diện còn thiếu bảng chọn thiết bị nên em xin ghi nhận đây là việc cần hoàn thiện."

**Ảnh:** `05-asset-movements-danh-sach.png`, `05b-...form-tao-moi.png`, `05c-...form-da-dien.png`, `05d-...ket-qua-tao.png`, `05e-...xem-phieu-seed.png`.

## 5. `/maintenance-plans` Kế hoạch bảo trì (D2.3)

**Mục đích.** Kế hoạch bảo trì định kỳ cho một tài sản; kế hoạch lớn phải Lãnh đạo duyệt. **Ai dùng.** Asset Officer lập; Leader duyệt.

**Danh sách** (`06-maintenance-plans-danh-sach.png`): cột Mã (trùng mã Asset), Tên tài sản, Danh mục, Tổ bảo trì, Chi phí bảo trì dự kiến (PAAMS). Seed 13 kế hoạch: 18.000.000 hoặc 75.000.000. Danh sách này cũng không giới hạn theo Thôn Hà Nam.

**Form** (`06b-maintenance-plans-form-tao-moi.png`, `06c-maintenance-plans-form-da-dien.png`):

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| Trạng thái phê duyệt (`workflow_state`, PAAMS) | Không | Link Workflow State. Đây là chỗ duy nhất đổi trạng thái duyệt trên giao diện (không có nút hành động) |
| Tên tài sản (`asset_name`) | Có | Tài sản được bảo trì |
| Danh mục tài sản | Khóa | Lấy từ tài sản |
| Đơn vị quản lý | Có | Company |
| Tổ bảo trì | Có | Link `Asset Maintenance Team` (hiện chỉ có "Tổ bảo trì hạ tầng Xã Nam Phước") |
| Chi phí bảo trì dự kiến (PAAMS) | Không | So với ngưỡng `big_plan_threshold` = **50.000.000** (`PAAMS Settings`) |
| Tên người phụ trách | Không | Lấy từ người phụ trách mặc định |

Bảng con **Maintenance Tasks** (tên việc, loại, chu kỳ, ngày bắt đầu/kết thúc, người được giao) **không có trên form**. Tạo mới từ giao diện: `Error: Data missing in table: Maintenance Tasks` (`06d-maintenance-plans-ket-qua-tao.png`).

**Bản ghi DEMO-.** Để đi tiếp luồng, em tạo kế hoạch cho `ACC-ASS-2026-00051` bằng gọi API ghi của chính app với phiên `csvc@` (cùng đường mà giao diện dùng), 1 công việc `DEMO-Bảo trì mái & hệ thống điện Nhà văn hóa thôn mẫu`, chu kỳ Quarterly, bắt đầu 01/12/2026, chi phí 75.000.000. **Đây không phải thao tác qua form**; ghi rõ khi demo. Hệ thống tự sinh: kế hoạch mang **tên trùng mã tài sản** `ACC-ASS-2026-00051` (đặt theo asset); `workflow_state = Dự thảo`; người phụ trách `csvc@`; **đợt bảo trì đầu `ACC-AML-2026-00016` hạn 01/03/2027** (bắt đầu + 1 quý) (`06g-maintenance-plans-ban-ghi-demo.png`).

**Ca bị chặn và duyệt** (đã chạy trên kế hoạch 75.000.000 > 50.000.000):
- `csvc@` đổi Trạng thái phê duyệt từ Dự thảo sang **Đã duyệt** → `Workflow State transition not allowed from Dự thảo to Đã duyệt` (`06h-maintenance-plans-chan-kich-hoat-ke-hoach-lon.png`). Đường "Kích hoạt kế hoạch" của Asset Officer có điều kiện chi phí ≤ ngưỡng [MÃ `install.py`].
- `csvc@` đổi sang **Chờ Lãnh đạo duyệt** → lưu được (`06i-maintenance-plans-trinh-lanh-dao-csvc.png`).
- `lanhdao@` mở cùng kế hoạch, đổi sang **Đã duyệt** → toast "Đã cập nhật ACC-ASS-2026-00051" (`06j-maintenance-plans-leader-phe-duyet.png`). Xác nhận `workflow_state = Đã duyệt`.
- Trong `install.py`, "Trình Lãnh đạo duyệt" không có điều kiện chi phí, nên kế hoạch nhỏ cũng trình lên được [MÃ, chưa chạy thử]; chỉ đường kích hoạt thẳng bị giới hạn.
- Kế hoạch seed 75.000.000 (`ACC-ASS-2026-00002/05/07/10/12`) đang `Dự thảo`, có thể dùng để Leader duyệt khi demo mà không cần tạo mới (đã xem nhưng không sửa: `06e`, `06f`).

**Cần Leader.** Chuyển "Chờ Lãnh đạo duyệt" thành "Đã duyệt" hoặc "Dự thảo" (Yêu cầu chỉnh sửa): chỉ `PAAMS Leader`.

**Góc nhìn HTTT.** Tầng ứng dụng: ERPNext `Asset Maintenance` + Custom Field `paams_chi_phi_du_kien` + `Workflow` "Duyệt kế hoạch bảo trì lớn" (trạng thái Dự thảo / Chờ Lãnh đạo duyệt / Đã duyệt). Kiểm soát nội bộ: **hạn mức phê duyệt** theo ngưỡng cấu hình ở `PAAMS Settings` (đổi ngưỡng không cần sửa code); chặn ở backend nên không né được bằng cách ẩn nút. Thay thế: tự code bảng kế hoạch + lịch (tốn công, ERPNext đã có sinh đợt theo chu kỳ); hoặc dùng Maintenance Schedule của ERPNext (hướng sản xuất/dịch vụ). Đánh đổi: Workflow Frappe mạnh nhưng giao diện React hiện không có nút hành động, người dùng phải sửa trường trạng thái, dễ nhầm [SL].

**Kịch bản 30 giây.** "Kế hoạch bảo trì 75 triệu vượt ngưỡng 50 triệu. Cán bộ cơ sở vật chất kích hoạt thẳng thì hệ thống từ chối. Cán bộ trình Lãnh đạo, Lãnh đạo duyệt, lúc đó kế hoạch mới có hiệu lực. Ngưỡng 50 triệu chỉnh trong tham số, không cần sửa mã."

**Ảnh:** `06-maintenance-plans-danh-sach.png`, `06b`, `06c-...form-da-dien.png`, `06d-...ket-qua-tao.png`, `06e-...xem-ke-hoach-lon-csvc.png`, `06f-...xem-ke-hoach-lon-leader.png`, `06g-...ban-ghi-demo.png`, `06h-...chan-kich-hoat-ke-hoach-lon.png`, `06i-...trinh-lanh-dao-csvc.png`, `06j-...leader-phe-duyet.png`.

## 6. `/maintenance-logs` Đợt bảo trì & Sự cố (D2.3, ★ D2.4)

**Mục đích.** Mỗi đợt bảo trì cụ thể (định kỳ hoặc đột xuất): theo dõi hạn, dời/hủy có lý do, ghi kết quả và chi phí. **Ai dùng.** Asset Officer; Leader xem.

**Danh sách** (`07-maintenance-logs-danh-sach.png`, `07a-maintenance-logs-danh-sach-day-du-cot.png`, `07a2-maintenance-logs-cuon-phai-ngay-den-han.png`): cột Mã (`ACC-AML-`), Tên tài sản, Tên hạng mục, Trạng thái bảo trì (Đã lên lịch / Hoàn thành / Đã hủy / **Trễ hạn**), **Ngày đến hạn**, Ngày hoàn thành, Chi phí thực tế, Trạng thái (Dự thảo / Đã duyệt). Cột Ngày đến hạn bị đẩy ra ngoài khung, phải cuộn ngang bảng mới thấy (`07a2`). Không có bộ lọc, không tô màu cảnh báo.

**Lịch ≤ 15 ngày và trễ hạn (★ D2.4).** Trong danh sách, "Trễ hạn" thấy trực tiếp (ví dụ `ACC-AML-2026-00013` hạn 04/12, `00010` và `00015` hạn 09/12); các đợt sắp đến hạn chỉ hiện "Đã lên lịch" kèm ngày (12/17, 12/22, 12/24), **không có nhãn ≤ 15 ngày**. Chỗ cảnh báo thật nằm ở `/review-tasks` (mục 8).

**Form** (`07b-maintenance-logs-form-tao-moi.png`, `07c-maintenance-logs-ban-ghi-demo-dinh-ky.png`):

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| Kế hoạch bảo trì | Không | Link kế hoạch (`asset_maintenance`) |
| Tên tài sản, Hạng mục bảo trì | Tự điền | Chọn hạng mục thì điền tên, loại, chu kỳ |
| Tên hạng mục bảo trì, Chu kỳ, **Ngày đến hạn** | **Khóa** | Hạn chỉ đổi qua "Ngày dự kiến mới" để có lý do |
| Loại bảo trì | Không | Preventive / Corrective... |
| Trạng thái bảo trì | Có | Đã lên lịch / Hoàn thành / Đã hủy / Trễ hạn |
| Chi phí thực tế (PAAMS) | Không | Chi phí thật sau nghiệm thu |
| Ngày dự kiến mới (PAAMS) | Không | Ngày dời lịch; ghi đè `due_date` |
| Lý do dời / hủy đợt bảo trì (PAAMS) | **Bắt buộc khi dời hạn hoặc hủy** | Truy vết quyết định dời/hủy |
| Biên bản nghiệm thu (PAAMS) | Không | Tệp riêng tư |
| Người thực hiện | Tự điền | Người được giao |
| Ngày hoàn thành, Nội dung đã thực hiện | Không | Ghi kết quả |

**Bản ghi DEMO-.** Đợt `ACC-AML-2026-00016` (tạo tự động khi có kế
hoạch). Các bước đã chạy:
1. **Dời lịch không lý do (chặn):** nhập Ngày dự kiến mới 20/12/2026, để trống lý do, lưu → "Vui lòng nhập lý do dời lịch (paams_ly_do_doi_huy) khi thay đổi ngày đến hạn bảo trì." (`07d-maintenance-logs-chan-doi-lich-khong-ly-do.png`).
2. **Dời lịch có lý do:** nhập "DEMO-Chờ vật tư, dời lên sớm..." → lưu được; `due_date` thành 2026-12-20 (`07e`, `07f`). Đợt này nằm trong 15 ngày tới.
3. **Hủy không lý do (chặn)** trên đợt `ACC-AML-2026-00017` (sinh từ sự cố, mục 7): chọn "Đã hủy", lưu → "Vui lòng nhập lý do hủy đợt bảo trì (paams_ly_do_doi_huy)." (`07g-maintenance-logs-chan-huy-khong-ly-do.png`). Không lưu hủy.
4. **Hoàn thành:** `00016` chọn Hoàn thành, ngày hoàn thành 18/12, chi phí 8.500.000, nội dung đã làm → lưu được (`07h`, `07i`; vẫn Dự thảo, tức chưa submit). Bấm `Phê duyệt / Kích hoạt` thì **bị chặn** với đúng thông báo "Vui lòng nhập lý do dời lịch..." dù lý do đã có trong yêu cầu gửi lên (`07j-maintenance-logs-xac-nhan-phe-duyet.png`); đây là lỗi (mục lỗi). Đợt `00016` vì vậy dừng ở Dự thảo.
5. **Hoàn thành và submit (đợt chưa dời lịch):** `00017` Hoàn thành, 13/12, chi phí 5.000.000, `Phê duyệt / Kích hoạt` thành công (docstatus 1, `07k`). Hệ thống **tự sinh đợt kế tiếp `ACC-AML-2026-00018`**, hạn 13/03/2027 (ngày hoàn thành + 1 quý), trạng thái Đã lên lịch. Việc rà soát `RT-2026-00054` liên quan tự chuyển **Đã xong** (mục 8).

**Cần Leader.** Không có thao tác riêng trong màn này (Leader chỉ xem).

**Góc nhìn HTTT.** Tầng ứng dụng + nền: `Asset Maintenance Log` (ERPNext) + hook `validate_maintenance_log` (lý do dời/hủy) + hook `on_submit` đóng việc rà soát. Kiểm soát nội bộ: chứng từ đã submit bất biến (nguyên tắc 1); không dời/hủy nếu thiếu lý do (truy vết); dedup khóa theo `{doctype}|{name}|{level}|{due_date}` nên dời hạn thì tạo việc mới (nguyên tắc 3) [MÃ]. Thay thế: hạn tính bằng ERPNext chuẩn, cảnh báo bằng bộ quét riêng, vì ERPNext chỉ có thông báo bảo trì cơ bản [SL]. Đánh đổi: phụ thuộc scheduler hằng ngày; chưa chứng kiến cảnh báo mới sau khi dời lịch vì quét chạy theo lịch.

**Kịch bản 30 giây.** "Đây là các đợt bảo trì: thấy ngay đợt trễ hạn. Dời một đợt mà không ghi lý do thì bị chặn; ghi lý do thì được, và hệ thống lưu lại. Khi hoàn thành và duyệt đợt này, hệ thống tự sinh đợt kế tiếp theo chu kỳ, và việc nhắc tương ứng tự đóng."

**Ảnh:** `07-maintenance-logs-danh-sach.png`, `07a-...danh-sach-day-du-cot.png`, `07a2-...cuon-phai-ngay-den-han.png`, `07b-...form-tao-moi.png`, `07c-...ban-ghi-demo-dinh-ky.png`, `07d-...chan-doi-lich-khong-ly-do.png`, `07e-...doi-lich-co-ly-do.png`, `07f-...sau-doi-lich.png`, `07g-...chan-huy-khong-ly-do.png`, `07h-...form-hoan-thanh.png`, `07i-...sau-luu-hoan-thanh.png`, `07j-...xac-nhan-phe-duyet.png`, `07k-...sau-phe-duyet-dot-dot-xuat.png`.

## 7. `/incidents` Báo cáo sự cố (D2.5, luồng ★ D2.4)

**Mục đích.** Tiếp nhận hỏng hóc, xác minh, và nếu cần sửa thì sinh đợt bảo trì đột xuất chảy vào cùng luồng cảnh báo, không lập hệ thống song song. **Ai dùng.** Asset Officer, Land Officer, Leader, Admin.

**Danh sách** (`08-incidents-danh-sach.png`): rỗng với `csvc@` lúc đầu ("Chưa có Báo cáo & Xử lý sự cố"). Cột Mã (`SC-`), Công trình/Thiết bị, Địa bàn, Mức khẩn cấp, Kết luận xác minh, Thời điểm báo.

**Form** (`08b-incidents-form-tao-moi.png`, `08c-incidents-form-da-dien.png`):

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| Công trình / Thiết bị | Có | Asset bị hỏng |
| Thời điểm báo sự cố | Không | Datetime. Khi để trống, bản ghi nhận 17:14:21 12/12 (không phải giờ lưu) |
| Người báo cáo | Không | Link User. **Mặc định `__user`** (nên bấm xóa) |
| Mức khẩn cấp | Có | Thấp / Trung bình / Cao |
| Kết luận xác minh | Có | Chờ xác minh / Cần sửa chữa / Không cần sửa / Trùng lặp |
| Mô tả hỏng hóc | Có | Văn bản |
| Ảnh hiện trường, Vị trí & đường bao trên bản đồ | Không | Bằng chứng |
| (Địa bàn, Đợt bảo trì đột xuất) | Tự điền | Hiện sau khi lưu |

**Luồng đã chạy** (tài sản `ACC-ASS-2026-00051`):
1. Tạo sự cố mức **Cao**, mô tả "DEMO-Mái tôn ... dột nặng sau mưa...", kết luận **Chờ xác minh** → `SC-2026-0009` (`08d`). **Chưa** sinh đợt bảo trì nào (kiểm tra bằng API: chỉ có `ACC-AML-2026-00016`).
2. Mở lại, chọn **Cần sửa chữa**, lưu (`08e`, `08f`). Hệ thống tự sinh:
   - Đợt bảo trì `ACC-AML-2026-00017`, gắn vào ô "Đợt bảo trì đột xuất", mô tả sự cố ghi ở "Nội dung đã thực hiện".
   - **Việc rà soát `RT-2026-00054`**: loại Lịch bảo trì hạ tầng, mức **Khẩn cấp**, hạn 12/12/2026, chứng từ gốc `ACC-AML-2026-00017`, người phụ trách trống (`09-review-tasks-viec-ra-soat-bao-tri.png`). Với mức Cao thì Khẩn cấp hạn hôm nay; mức khác là "Sắp đến hạn", +3 ngày [MÃ].
   - Mức xuống cấp tài sản bị đặt **Xuống cấp nghiêm trọng** (đã ở mức đó sẵn).
   - **Lệch so với mã/tài liệu:** đợt đột xuất có hạn **01/03/2027** và loại **Preventive**, không phải hôm nay/Corrective như mã định đặt, vì đợt dùng lại công việc định kỳ của kế hoạch đã có. Việc rà soát vẫn hạn hôm nay nên cảnh báo đúng, còn đợt bảo trì thì không.

**Ca bị chặn.** Lỗi `__user` khi lưu như mục 2 nếu không xóa ô Người báo cáo (đã xử lý trước khi lưu).

**Cần Leader.** Không bắt buộc. Việc trễ hạn sau này leo thang lên Leader (`escalated_to_leader = 1`, xem mục 8).

**Góc nhìn HTTT.** Hệ thống nghiệp vụ nhỏ (TPS) nối vào bộ máy quét của hệ thống (MIS): sự cố là giao dịch đầu vào, còn đợt bảo trì và việc rà soát là đầu ra theo quy tắc. Máy nhắc, người quyết: người **xác minh** quyết "Cần sửa" mới sinh đợt, máy không tự kết luận. Một luồng cảnh báo duy nhất (đợt đột xuất đi qua `PAAMS Review Task` giống đợt định kỳ). Thay thế: ticket system riêng (Jira/Helpdesk): dữ liệu tách khỏi sổ tài sản [SL]. Đánh đổi: đợt đột xuất chiếm dòng công việc định kỳ nên khi hoàn thành sẽ kéo thêm một đợt định kỳ mới từ ngày hoàn thành, làm lệch lịch định kỳ [SL, suy từ `ACC-AML-2026-00018` hạn 13/03/2027].

**Kịch bản 30 giây.** "Người dân báo mái dột. Cán bộ ghi sự cố, mức Cao. Khi xác minh là Cần sửa chữa, hệ thống tự sinh đợt bảo trì đột xuất và một việc khẩn cấp trong hàng đợi rà soát, cùng một luồng với bảo trì định kỳ, không có hệ thống thứ hai. Máy sinh việc, người quyết định có sửa hay không."

**Ảnh:** `08-incidents-danh-sach.png`, `08b-incidents-form-tao-moi.png`, `08c-...form-da-dien.png`, `08d-...sau-luu-cho-xac-minh.png`, `08e-...chon-can-sua.png`, `08f-...sau-can-sua.png`.

## 8. `/review-tasks` (chỉ làm bằng chứng cho D2.4; thuộc Agent C)

`csvc@` thấy 5 việc (`09-review-tasks-viec-ra-soat-bao-tri.png`): `RT-2026-00054` Lịch bảo trì, Khẩn cấp, **Đã xong** (tự đóng sau khi đợt `ACC-AML-2026-00017` được submit); `RT-2026-00025` và `00023` Lịch bảo trì, **Trễ hạn** (hạn 09/12 và 04/12), giao cho `csvc@`, Mở; kèm 2 việc của địa chính (kiểm kê Q4 và CPI) mà csvc cũng thấy.

`lanhdao@` lọc `RT-2026-0002` thấy cả nhóm bảo trì (`09b-review-tasks-leader-loc-lich-bao-tri.png`): mức **Sắp đến hạn** (hạn 17/12, 22/12, 24/12) giao `csvc@`; mức **Trễ hạn** giao `csvc@` và có `escalated_to_leader = 1` (đọc qua API: `RT-2026-00021/23/25/28/30/33`); mỗi việc một `dedup_key` dạng `Asset Maintenance Log|ACC-AML-...|Tre_Han|2026-12-09`. Đủ để nói "mốc ≤ 15 ngày và trễ hạn, trễ hạn báo cả Lãnh đạo". Ô tìm kiếm của màn này chỉ tìm theo mã `RT-` (tìm `ACC-AML` ra rỗng: `09b-review-tasks-leader-xem-tat-ca-bao-tri.png` là trang đầu chưa lọc).

Chưa chứng kiến: việc `Sắp đến hạn` mới cho đợt `00016` sau khi dời lịch sang 20/12 vì bộ quét chạy theo lịch hằng ngày, không kích hoạt được từ giao diện.

## Màn lỗi/giới hạn (không tự sửa)

| # | Màn | Hiện tượng | Ảnh/bằng chứng |
|---|---|---|---|
| 1 | `/condition-assessments`, `/incidents` | Ô "Người đánh giá" / "Người báo cáo" mặc định chữ `__user` (biến chưa được thay bằng user hiện tại). Lưu thì báo `Could not find Người đánh giá: __user`. Phải bấm X xóa ô trước | `02c2-...loi-__user.png`, `08b` |
| 2 | `/asset-movements` | Form thiếu bảng con Assets, không tạo được phiếu (`Data missing in table: Assets`); phiếu seed mở ra cũng không thấy tài sản | `05d`, `05e` |
| 3 | `/maintenance-plans` | Form thiếu bảng Maintenance Tasks, không tạo được kế hoạch từ giao diện; em tạo DEMO bằng gọi API ghi | `06d` |
| 4 | `/maintenance-plans` | Không có nút hành động Workflow; duyệt bằng cách sửa trường "Trạng thái phê duyệt" (dễ nhầm, và ô này là Link tự do) | `06g`, `06j` |
| 5 | `/equipment` | Không có nút in Print Format tem QR 50x30 mm trên giao diện; Print Format cho Asset đọc ra rỗng bằng `csvc@`. Tem trong ảnh `03h` là dựng lại từ API `get_qr_svg` | `03h` |
| 6 | `/equipment`, `/infra` | Mở đường dẫn QR `#/equipment?search=<mã>` ra danh sách đầy đủ, ô tìm không điền. Tài liệu ghi `/app/asset/<name>`, thực tế là đường dẫn React | `03g` |
| 7 | `/maintenance-logs` | Bấm `Phê duyệt / Kích hoạt` trên đợt đã dời lịch (`00016`), dù lý do đã nhập và lưu, vẫn báo "Vui lòng nhập lý do dời lịch..." nên không submit được | `07j` |
| 8 | `/incidents` → `/maintenance-logs` | Đợt bảo trì đột xuất có hạn 01/03/2027 và loại Preventive (dùng lại công việc định kỳ), không phải hạn hôm nay/Corrective như mã `paams_incident.py` định; việc rà soát tương ứng không có người phụ trách | `08f`, dữ liệu API |
| 9 | `/maintenance-logs` | Cột "Ngày đến hạn" bị cắt khỏi khung, phải cuộn ngang; không có nhãn/tô màu ≤ 15 ngày | `07a`, `07a2` |
| 10 | `/home` (ngoài phạm vi) | Dashboard của `csvc@` hiện "Không tải được số liệu điều hành: User csvc@... does not have doctype access via role pe...", Việc cần xử lý (0) | `00-csvc-home-...png` |
| 11 | `/review-tasks` | `csvc@` thấy việc CPI hợp đồng và kiểm kê của địa chính (`RT-2026-00034`, `00048`) dù sidebar ẩn nhóm Quỹ đất; ô tìm chỉ theo mã RT | `09` |
| 12 | `/asset-movements`, `/maintenance-plans`, `/maintenance-logs` | Danh sách không bị giới hạn theo Thôn Hà Nam (thấy 49 phiếu, 13 kế hoạch, thiết bị thôn khác), trong khi `/infra`, `/equipment`, `/incidents` bị giới hạn. Chưa xác minh đây là thiết kế hay thiếu User Permission | `05`, `06`, `07` |
| 13 | `/incidents` | `csvc@` đọc API ra 4 sự cố (`SC-2026-0004/06/08/09`) trong khi giao diện chỉ hiện 1 (Hà Nam) (cần Agent D/quản trị kiểm tra phạm vi). Tài liệu 09 ghi "4 sự cố" | `08` |
| 14 | `/incidents` | Thời điểm báo sự cố nhận 17:14:21 12/12 (bằng giờ seed) khi để trống, có vẻ là giá trị mặc định cũ, không phải lúc lưu [SL] | `08d` |
| 15 | Dữ liệu seed | `ACC-ASS-2026-00001` (Nhà văn hóa chuyển đổi 5%) mang Danh mục "Âm thanh" và đang Dự thảo; mọi đợt bảo trì seed đều Dự thảo kể cả loại "Hoàn thành"; đợt `00006` Đã lên lịch nhưng có chi phí 15.000.000 | `01`, `07a2` |

## Bản ghi DEMO- đã tạo (để dọn sau)

| Loại | Mã | Ghi chú |
|---|---|---|
| Asset (công trình) | `ACC-ASS-2026-00051` | `DEMO-Nhà văn hóa thôn mẫu`, Dự thảo, mức xuống cấp Nghiêm trọng |
| Asset (thiết bị) | `ACC-ASS-2026-00052` | `DEMO-Máy chiếu hội trường`, serial `DEMO-SN-0001`, Dự thảo, tình trạng **Đã thanh lý** (do Leader) |
| PAAMS Condition Assessment | `DGCS-2026-0014` | Ghi chú bắt đầu "DEMO-" |
| Asset Maintenance | `ACC-ASS-2026-00051` | Tên trùng mã asset (không có tiền tố DEMO-). Tạo bằng API, 75.000.000, workflow **Đã duyệt** |
| Asset Maintenance Log | `ACC-AML-2026-00016` | Hoàn thành, Dự thảo, chi phí 8.500.000, đã dời sang 20/12/2026 |
| | `ACC-AML-2026-00017` | Hoàn thành, **đã submit**, chi phí 5.000.000 (sinh từ sự cố) |
| | `ACC-AML-2026-00018` | Đợt kế tiếp tự sinh, Đã lên lịch, hạn 13/03/2027, Dự thảo |
| PAAMS Incident | `SC-2026-0009` | Mô tả bắt đầu "DEMO-", Cao, Cần sửa chữa |
| PAAMS Review Task (tự sinh) | `RT-2026-00054` | Đã xong |
| Notification Log (tự sinh) | `sv120gqo05` | Gợi ý lập kế hoạch bảo trì cho `ACC-ASS-2026-00051` |

Thứ tự dọn gợi ý [SL]: hủy (cancel) `ACC-AML-2026-00017` đã submit trước, rồi xóa 00016, 00018; xóa Asset Maintenance `ACC-ASS-2026-00051`; xóa `SC-2026-0009`, `DGCS-2026-0014`; cuối cùng xóa hai Asset (Dự thảo xóa được). Không có bản ghi `Asset Movement` DEMO. Không sửa/xóa bản ghi seed.

Tổng ảnh:       61 tệp PNG trong thư mục này (trong đó `03h` là ảnh dựng lại từ API; `01e-infra-sau-luu.png` và `09b-review-tasks-leader-xem-tat-ca-bao-tri.png` là ảnh phụ).
