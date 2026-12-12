# A1 – Quỹ đất 5% (phần lõi): 5 màn sidebar

Phạm vi: `/land-parcels`, `/land-status`, `/land-lessees`, `/land-leases`, `/land-handovers` trên `http://nam-phuoc.localhost:5174`.
Tài khoản dùng: `diachinh@` (Land Officer, địa bàn Thôn Bình An) và `lanhdao@` (Leader, "Toàn địa bàn xã"). Chụp bằng puppeteer-core headless, ảnh nằm cùng thư mục này (PNG 1600x1000).
Phiên bản: Frappe/ERPNext v15. Nhãn `[SL]` = lý do thiết kế do tôi suy luận, tài liệu chính thức không ghi. Mọi "hệ thống tự sinh X" dưới đây đã được kiểm lại bằng API đọc sau khi thao tác, không đoán.

## 0. Điều người demo phải biết trước (đọc 2 phút)

1. **Giao diện React không có nút "Trình ký / Phê duyệt & Ký HĐ / Trả lại sửa".** Workflow hợp đồng (`Vòng đời hợp đồng`) chạy ở backend, trên giao diện chỉ có (a) trường Link "Trạng thái phê duyệt" (`workflow_state`) mà người dùng tự chọn rồi "Lưu thay đổi", và (b) nút chung "Phê duyệt / Kích hoạt" (= Submit). Muốn đi đúng Dự thảo → Chờ duyệt ký → Hiệu lực phải dùng cách (a) rồi Leader bấm (b). Chi tiết mục 4.
2. **Lỗ hổng tách quyền đã chứng kiến**: Cán bộ địa chính bấm "Phê duyệt / Kích hoạt" trên hợp đồng đang `Dự thảo` thì hợp đồng thành `Hiệu lực` ngay, không cần Lãnh đạo (HD-2026-0027, ảnh 46). Đừng bấm nút này khi demo bằng tài khoản `diachinh@`. Xem mục "Màn lỗi".
3. Không thể tạo hợp đồng nếu thửa chưa có phiên đấu giá thành công hoặc cửa sổ 12 tháng. Form đấu giá trên UI **không có bảng người tham gia** nên không tạo được phiên `Thành công` (cần ≥ 2 người hợp lệ). Con đường khả thi duy nhất trên UI: 2 phiên `Không thành` (lý do "0 hoặc 1 người đăng ký") rồi hợp đồng loại "thuê không đấu giá 12 tháng". Tôi đã làm đúng như vậy cho thửa THUA-00125 và THUA-00127 (mục 4).
4. Seed Nam Phước: Địa chính chỉ thấy Thôn Bình An (danh sách thửa lúc đầu 4 thửa, hợp đồng 2, người thuê 2, biến động 1, bàn giao 2); Leader thấy toàn xã (66 thửa, 26 hợp đồng, 32 người thuê). Đây chính là phân quyền Vai trò × Địa bàn (ảnh 44a–44e).
5. Số liệu tổng quan "Tổng số thửa" thay đổi trong lúc tôi chạy vì agent A2 cũng tạo thửa `DEMO-A2` cùng lúc. Thửa/phiên đấu giá `DEMO-A2` không phải của A1.

---

## 1. `/land-parcels` – Hồ sơ thửa đất 5%

**Mục đích.** Sổ cái số của từng thửa thuộc quỹ đất công ích 5%: định danh (tờ/thửa/địa bàn), diện tích, loại đất, trạng thái pháp lý, hiện trạng, đường bao trên bản đồ. Mọi nghiệp vụ khác (hợp đồng, đấu giá, biến động, kiểm kê) đều trỏ về đây.
**Ai dùng.** Địa chính tạo/sửa (R, W, C, không xóa). Leader chỉ xem. Admin có thể xóa.

**Danh sách (ảnh 01, 02).** Có 3 chế độ xem: Bản đồ thửa đất (Leaflet vệ tinh, đường bao xanh), Theo loại đất, Danh sách. 4 thẻ KPI: tổng số thửa, tổng diện tích, diện tích 5% còn lại, % đã vẽ ranh giới. Ô tìm theo tờ/thửa/mã/địa bàn; bộ lọc loại đất (Tất cả, Đất trồng lúa, Đất nông nghiệp khác, Đất nuôi trồng thủy sản); bộ lọc hiện trạng (Mọi hiện trạng, Đang cho thuê, Đất trống sạch, Lấn chiếm/Hết hạn); nút "Thêm thửa đất". Cột bảng: Tờ/Thửa (kèm mã THUA-xxxxx), Địa bàn, Loại đất, Diện tích m², Hiện trạng (chấm màu), Đường bao (Đã vẽ/Chưa vẽ), Thao tác (xem, sửa & vẽ đường bao, xóa). Bấm "xem" mở khung chi tiết bên phải: diện tích gốc/còn lại, pháp lý, danh sách hợp đồng thuê của thửa, số biến động, kiểm tra thực địa, vi phạm, phiên đấu giá (ảnh 13, 40a, 40b).

**Form tạo mới (ảnh 03, 08).**

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Khóa/chỉ đọc |
|---|---|---|---|---|
| Tờ bản đồ (`to_ban_do`) | Số tờ trong bản đồ địa chính | Có | Định danh thửa theo hồ sơ địa chính | Mở |
| Số thửa (`so_thua`) | Số thửa trong tờ | Có | Như trên. Cặp (tờ, thửa, địa bàn) là duy nhất | Mở |
| Địa bàn (`dia_ban`, Link `Location`) | Thôn/khu vực quản lý | Có | Khóa phân quyền theo địa bàn, khóa gom kiểm kê | Mở, chỉ chọn trong phạm vi user |
| Loại đơn vị hành chính (`unit_type`) | Xã / Phường / Đặc khu đô thị (mặc định Xã) | Có | Hệ số địa bàn khi xử phạt (BR-L15) phụ thuộc xã hay phường | Mở |
| Diện tích m² (`dien_tich`) | Diện tích pháp lý ban đầu | Có, phải > 0 | Cơ sở tính diện tích quỹ còn lại, giá khởi điểm đấu giá | Mở |
| Loại đất (`loai_dat`) | Đất trồng lúa / NN khác / nuôi trồng thủy sản | Có | Giới hạn mục đích thuê; đất lúa chịu ràng buộc kiểm tra (≤ 20% hạ mặt bằng, ≤ 120 cm, BR-L12) | Mở |
| Đất chuyên trồng lúa (`is_rice_land`) | Cờ đất lúa | Không | Kích hoạt kiểm tra đất lúa | Mở trên UI nhưng **server tự ghi đè** theo `loai_dat == "Đất trồng lúa"` (xem Màn lỗi) |
| Trạng thái pháp lý (`legal_status`) | Thuộc quỹ 5% / Chưa rõ nguồn gốc / Đã chuyển công trình công cộng | Có (mặc định Thuộc quỹ 5%) | Tách "đất này hợp pháp thuộc quỹ không" khỏi "đất đang ra sao" (mô hình 2 trục) | Mở lúc tạo |
| Mô tả vị trí/Tứ cận (`vi_tri_mo_ta`) | Mô tả giáp ranh | Không | Hồ sơ tham chiếu khi đối soát thực địa | Mở |
| Đường bao bản đồ (`geolocation`) | Vẽ polygon/marker, lưu GeoJSON WGS84 | Không | Đối chiếu thực địa, tô màu bản đồ | Mở |
| Ghi chú | Ghi chú tự do | Không | | Mở |
| Hiện trạng thực tế (`physical_status`) | Đất trống/Đang cho thuê/Lấn chiếm/Hết hạn chưa trả | Không hiện lúc tạo (mặc định `Vacant_Clean`) | Chỉ được đổi qua Biến động hiện trạng hoặc Hợp đồng | **KHÓA**. Trên form sửa (ảnh 41) cùng nhóm khóa: Diện tích quỹ còn lại, Ngày bắt đầu trống, Số lần ĐG không thành, Cho phép cấp GCN, Công trình sau chuyển đổi |

**Bản ghi tạo mới (ảnh 09, 12, 13).** Tờ `DEMO-99`, Thửa `901`, Thôn Bình An, 1.500 m², đất trồng lúa, Ghi chú tứ cận bắt đầu bằng "DEMO-A1". Hệ thống tự sinh: mã `THUA-00125` (format `THUA-{#####}`); `dien_tich_con_lai = 1.500`; `physical_status = Vacant_Clean`; `vacant_since_date = hôm nay` (đồng hồ đất trống, cơ sở cho việc rà soát đất bỏ trống `Idle_Land`); `allow_red_book = 0` (khóa cứng không cho cấp GCN khi đất thuộc quỹ 5%, BR-L01); `is_rice_land = 1`. Chưa vẽ ranh giới nên thẻ "Đã vẽ ranh giới" tụt từ 100% xuống thấp. Không có thông báo hay việc rà soát nào được tạo.
Ghi chú: do thao tác tự động lỗi, tôi tạo thêm THUA-00126 (Tờ DEMO-99, Thửa "901902", 8.000 m²) và dùng làm thửa cho màn Biến động. Ngoài ra THUA-00127 (Tờ DEMO-99, Thửa 904) tạo cho thử nghiệm hợp đồng thứ hai.

**Ca bị chặn.**
- Trùng tờ/thửa/địa bàn: "Thửa đất Tờ DEMO-99, Thửa 901 tại Thôn Bình An đã tồn tại (THUA-00125)." (ảnh 10).
- Diện tích 0: "Diện tích thửa đất phải lớn hơn 0 m²." (ảnh 11).
- Xóa thửa bằng Địa chính: hộp xác nhận "Thao tác này không thể hoàn tác" rồi lỗi "User ... not allowed to delete PAAMS Land Parcel: THUA-00126" (ảnh 42, 43). Bản ghi vẫn còn nguyên.
- Leader bấm Thêm thửa đất: lỗi "does not have doctype access via role permission for document PAAMS Land Parcel" (ảnh 45).

**Cần quyền cao hơn.** Xóa thửa: chỉ Admin (Land Officer chỉ rwc). Leader: chỉ đọc nhưng thấy toàn xã (66 thửa, ảnh 44a).

**Góc nhìn HTTT.**
- Lớp kiến trúc: dữ liệu + ứng dụng (DocType `PAAMS Land Parcel`, Standard, `track_changes=1`, naming `format:THUA-{#####}`). Đây là "dữ liệu chủ" (master data) của hệ thống.
- Kiểm soát nội bộ: (1) dedup bằng ràng buộc duy nhất ở `validate` (tờ, thửa, địa bàn); (2) hai trục pháp lý × hiện trạng, `physical_status` chỉ đổi qua chứng từ (chặn sửa trộm trạng thái: lỗi "Không được sửa trực tiếp Hiện trạng thực tế…" nằm trong mã `validate`); (3) phân quyền Vai trò × Địa bàn: Officer thấy 4 thửa Thôn Bình An, Leader thấy toàn xã; (4) `track_changes` lưu Version, nhưng Land Officer đọc Version bị `PermissionError` (đã thử).
- Phương án thay thế: GIS chuyên dụng (QGIS/ArcGIS) làm nguồn chủ, ERP chỉ đọc; hoặc bảng tính. Đánh đổi: GIS đúng chuẩn hình học nhưng tách khỏi hợp đồng/đấu giá, phải đồng bộ hai nơi; ở đây chọn nhúng GeoJSON vào DocType để một nguồn dữ liệu duy nhất, đổi lại không có phép toán không gian (chồng lấn, diện tích polygon) `[SL]`.
- Chỉ ràng buộc "unique" ở tầng ứng dụng (`validate`), Frappe không tạo FOREIGN KEY; hai người lưu đồng thời về lý thuyết vẫn có thể lọt qua nếu không có unique index DB `[CẦN KIỂM]`.

**Kịch bản 30 giây.** "Đây là sổ thửa đất của xã. Cán bộ địa chính nhập tờ, thửa, diện tích; hệ thống tự cấp mã THUA, tự đặt đất ở trạng thái sạch và khóa không cho cấp sổ đỏ. Nhập trùng tờ/thửa thì bị chặn ngay. Hiện trạng ô này bị khóa: muốn đổi phải lập phiếu biến động có lý do. Lãnh đạo xem được toàn xã, cán bộ thôn chỉ thấy thôn mình."

**Ảnh:** `01-land-parcels-danh-sach.png`, `02-land-parcels-danh-sach-bang.png`, `03-land-parcels-form-tao-moi.png`, `08-land-parcels-form-da-dien.png`, `09-land-parcels-sau-luu.png`, `10-land-parcels-loi-trung-thua.png`, `11-land-parcels-loi-dien-tich-0.png`, `12-land-parcels-loc-tim-DEMO.png`, `13-land-parcels-xem-chi-tiet.png`, `40a-land-parcels-chi-tiet-da-cho-thue.png`, `40b-land-parcels-chi-tiet-lan-chiem.png`, `41-land-parcels-form-sua.png`, `42-land-parcels-xoa-xac-nhan.png`, `43-land-parcels-xoa-bi-chan-quyen.png`, `44a-leader-land-parcels.png`, `45-land-parcels-leader-tao-bi-chan.png`.

---

## 2. `/land-status` – Biến động hiện trạng

**Mục đích.** Chứng từ ghi nhận mọi thay đổi hiện trạng thửa (lấn chiếm, hết hạn chưa trả, chuyển đất sang công trình công cộng). Là con đường **duy nhất** hợp lệ để đổi `physical_status` bằng tay.
**Ai dùng.** Địa chính lập và Submit (rwcs); Leader cũng có quyền rws; Admin hủy.

**Danh sách (ảnh 04).** Cột: Mã hồ sơ, Thửa đất, Địa bàn, Ngày biến động, Hiện trạng cũ, Hiện trạng mới, Trạng thái (Dự thảo/Đã duyệt), Thao tác. Có ô tìm theo mã, nút Tạo mới, chọn số dòng, phân trang. Không có bộ lọc theo trạng thái. Hiện trạng cũ hiển thị mã thô (`Vacant_Clean`) chứ không dịch (xem Màn lỗi).

**Form tạo mới (ảnh 04b, 18).**

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Khóa |
|---|---|---|---|---|
| Thửa đất (`thua_dat`) | Thửa chịu biến động | Có | Khóa ngoại tới hồ sơ thửa | Mở |
| Địa bàn | Tự lấy từ thửa | Không | Phục vụ phân quyền địa bàn | Chỉ đọc (fetch) |
| Ngày biến động | Ngày xảy ra (mặc định hôm nay) | Có | Mốc pháp lý (vd. trước/sau 01/07/2014) | Mở |
| Hiện trạng cũ | Chụp lại trạng thái tại lúc lập | Không | Dấu vết trước/sau để hủy phiếu khôi phục được | Chỉ đọc |
| Hiện trạng mới | 5 giá trị: Đất sạch chưa thuê, Đang cho thuê, Lấn chiếm trước 01/07/2014, Lấn chiếm sau 01/07/2014, Hết hạn chưa bàn giao | Có | Trạng thái đích | Mở |
| Chuyển đổi sang công trình công cộng | Bật thì tạo `Asset` bên Tài sản công (BR-L13) | Không | Đất 5% có thể chuyển thành công trình | Mở |
| Diện tích chuyển đổi, Tên công trình mới | Chỉ hiện khi bật cờ trên; phải > 0 và ≤ diện tích còn lại | Có điều kiện | Trừ diện tích quỹ 5% | Mở |
| Lý do biến động | Căn cứ | Có | Chứng từ phải có lý do | Mở |
| Biên bản đính kèm | Tệp biên bản (lưu private) | Không | Chứng cứ | Mở |

**Bản ghi tạo mới (ảnh 19, 20, 21, 22).** Phiếu cho THUA-00126: Lấn chiếm trước 01/07/2014, lý do bắt đầu "DEMO-A1: …". Lưu xong thành `BD-2026-0007` ở trạng thái **Dự thảo**; thửa **chưa đổi** (vẫn `Vacant_Clean`). Bấm "Phê duyệt / Kích hoạt" (Submit) thì: (1) thửa chuyển `Encroached_Pre2014` (đã kiểm bằng API); (2) hệ thống **tự mở** `PAAMS Land Origin Review` `XM-2026-0004` (Tiếp tục theo dõi, hồ sơ lịch sử ghi "Tự động mở từ phiếu biến động BD-2026-0007…", BR-L01: cấm chuyển thẳng sang cưỡng chế khi chưa xác minh nguồn gốc). Sau Submit, form mở lại bị khóa toàn bộ, chỉ còn nút Đóng (ảnh 22). Không sinh `PAAMS Review Task`/thông báo.

**Ca bị chặn.** Lập biến động cho THUA-00012 (đang có HD-2026-0001 Hiệu lực) sang "Đất sạch chưa thuê": "Thửa đất THUA-00012 đang có hợp đồng cho thuê hiệu lực (HD-2026-0001). Vui lòng thanh lý hoặc kết thúc hợp đồng trước khi thay đổi hiện trạng…" (ảnh 17). Không sửa được seed vì bị chặn khi lưu.

**Cần quyền cao hơn.** Hủy phiếu đã Submit (cancel) chỉ Admin; khi hủy hệ thống khôi phục hiện trạng cũ và diện tích (đọc từ mã, chưa thử).

**Góc nhìn HTTT.**
- Lớp: nghiệp vụ. DocType `PAAMS Land Status Change` (Submittable, `BD-.YYYY.-.####`).
- Kiểm soát nội bộ: **chứng từ đã duyệt bất biến** (docstatus 1 → form khóa, ảnh 22); **không sửa trực tiếp trạng thái** mà phải qua chứng từ có lý do; **tự động chuyển quy trình** (mở xác minh nguồn gốc) thay vì phụ thuộc trí nhớ cán bộ.
- Thay thế: cho sửa trực tiếp `physical_status` + bảng log. Đánh đổi: nhanh nhưng log có thể bị bỏ qua, mất tính chứng từ; chọn chứng từ Submittable vì yêu cầu truy vết pháp lý, đổi lại nhập thêm một bước `[SL]`.
- Điểm cần nói thật: Địa chính vừa lập vừa Submit được phiếu này (không có bước duyệt thứ hai), khác với hợp đồng.

**Kịch bản 30 giây.** "Muốn đổi hiện trạng thửa phải lập phiếu biến động, có lý do. Phiếu nháp chưa làm đất đổi gì; chỉ khi Kích hoạt, thửa mới chuyển sang lấn chiếm trước 2014 và hệ thống tự mở hồ sơ xác minh nguồn gốc. Thử đổi hiện trạng thửa đang có hợp đồng hiệu lực thì bị chặn. Phiếu đã duyệt khóa hoàn toàn."

**Ảnh:** `04-land-status-danh-sach.png`, `04b-land-status-form-tao-moi.png`, `17-land-status-loi-thua-co-hop-dong-hieu-luc.png`, `18-land-status-form-da-dien.png`, `19-land-status-sau-luu-nhap.png`, `20-land-status-form-nhap-co-nut-submit.png`, `21-land-status-sau-kich-hoat.png`, `22-land-status-da-duyet-bi-khoa.png`, `44e-leader-land-status.png`.

---

## 3. `/land-lessees` – Người thuê đất

**Mục đích.** Danh bạ cá nhân được thuê/đấu giá đất công ích: điều kiện "cá nhân tại địa phương" (BR-L03), cờ cấm đấu giá khi bỏ cọc (BR-L08), CCCD vợ/chồng chung QSDĐ (BR-L15).
**Ai dùng.** Địa chính tạo/sửa; Leader chỉ xem.

**Danh sách (ảnh 05).** Cột: Mã hồ sơ, Họ và tên, Địa bàn cư trú, Cá nhân tại địa phương, Đang bị cấm đấu giá, Cấm đấu giá đến ngày, Số CCCD (hiện đủ 12 số cho Địa chính), Thao tác (sửa, xóa; **không có nút xem**). Ô tìm theo mã/tên, nút Tạo mới, phân trang.

**Form tạo mới (ảnh 05b, 14).**

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Khóa |
|---|---|---|---|---|
| Họ và tên | Tên cá nhân | Có | Định danh | Mở |
| Số CCCD | Căn cước công dân | Có, **duy nhất** | Dedup người; PII | Cấp quyền `permlevel=1` (chỉ Land Officer, Leader, Admin đọc; AI role không thấy) |
| Số điện thoại, Địa chỉ thường trú | Liên hệ | Không | Hợp đồng cần địa chỉ | PII |
| Địa bàn cư trú | Thôn | Không | Phân quyền địa bàn | Mở |
| Cá nhân tại địa phương | Mặc định tick | Không (mặc định 1) | Chỉ cá nhân địa phương được thuê/đấu giá đất 5% (BR-L03) | Mở |
| CCCD vợ/chồng chung QSDĐ | Gom vợ chồng thành 1 người khi xử phạt (BR-L15) | Không | Tránh tách đôi để né trần phạt | `permlevel=1` |
| Đang bị cấm đấu giá / đến ngày / lý do | Cờ cấm | Không | Hệ thống tự bật khi bỏ cọc (BR-L08); ngày/lý do chỉ hiện khi tick | Mở lúc nhập tay |

**Bản ghi tạo mới (ảnh 15).** `DEMO-Nguyen Van A1` (CCCD giả `099900000001`, SĐT `0900000001`, địa chỉ bắt đầu "DEMO-A1…", Thôn Bình An) → mã `NT-2026-00031`. Tạo thêm `NT-2026-00032` (`DEMO-Tran Thi B1`). Hệ thống chỉ sinh mã và đặt `is_local_individual=1`, `is_auction_banned=0`. Khi lưu, `validate` tự gỡ cờ cấm nếu ngày cấm đã qua. Không sinh việc rà soát.

**Ca bị chặn (ảnh 16).** Trùng CCCD: lỗi **hiện nguyên văn lỗi cơ sở dữ liệu**: `('PAAMS Lessee', 'NT-2026-00033', UniqueViolation('duplicate key value violates unique constraint "tabPAAMS Lessee_cccd_key"… Key (cccd)=(099900000001) already exists.'))`. Dedup có hiệu lực (ở tầng DB, tốt) nhưng thông báo xấu và lộ CCCD (xem Màn lỗi).

**Cần quyền cao hơn.** Xóa người thuê: chỉ Admin (Land Officer rwc). Leader đọc được CCCD vì có `permlevel=1` read.

**Góc nhìn HTTT.**
- Lớp: dữ liệu. DocType `PAAMS Lessee` (`NT-.YYYY.-.#####`). Là dữ liệu cá nhân → Luật Bảo vệ dữ liệu cá nhân 2025: PII cần phân quyền theo trường (permlevel) và che khi đưa vào AI (các giá trị `[CCCD_1]`, xem phân hệ AI).
- Kiểm soát: dedup bằng unique index DB (mạnh hơn `validate`); phân quyền theo trường; cờ cấm đấu giá làm "danh sách đen" tự động.
- Thay thế: dùng bản ghi `Contact`/`Customer` của ERPNext. Đánh đổi: tái dùng nhưng mang theo trường bán hàng không cần, khó gắn luật cấm đấu giá; chọn DocType riêng `[SL]`.

**Kịch bản 30 giây.** "Người thuê được quản lý riêng, CCCD là khóa duy nhất nên nhập trùng người là bị chặn ở cơ sở dữ liệu. CCCD là dữ liệu nhạy cảm nên có quyền riêng theo từng trường. Ai bỏ cọc đấu giá, hệ thống tự gắn cờ cấm, hợp đồng và đấu giá sẽ từ chối người đó."

**Ảnh:** `05-land-lessees-danh-sach.png`, `05b-land-lessees-form-tao-moi.png`, `14-land-lessees-form-da-dien.png`, `15-land-lessees-sau-luu.png`, `16-land-lessees-loi-trung-cccd.png`, `44b-leader-land-lessees.png`.

---

## 4. `/land-leases` – Hợp đồng cho thuê (workflow trọng tâm)

**Mục đích.** Chứng từ trung tâm của quỹ đất: cho ai thuê thửa nào, bao lâu, giá bao nhiêu, kỳ thu NSNN, thanh lý. Mỗi thửa chỉ 1 hợp đồng hiệu lực (BR-L11), tối đa 10 năm (BR-L02), trả hằng năm (BR-L02), cá nhân địa phương (BR-L03).
**Ai dùng.** Địa chính lập, trình, đề xuất thanh lý, đánh dấu hết hạn, lưu trữ. Leader duyệt ký, duyệt/từ chối thanh lý. Admin lưu trữ.

**Danh sách (ảnh 06, 47a).** Cột: Mã hồ sơ, Thửa đất, Họ tên bên thuê, Ngày bắt đầu, Ngày hết hạn, Giá thuê/năm, Số hiệu hợp đồng (UBND), Trạng thái, Thao tác (xem, xóa; xóa bị mờ với hợp đồng đã duyệt). Ô tìm chỉ khớp theo **mã hợp đồng** (tìm "DEMO" không ra gì). Cột "Trạng thái" hiện theo docstatus (Dự thảo/Đã duyệt), **không** hiện `workflow_state` thật (Hiệu lực, Chờ duyệt thanh lý…).

**Form tạo mới (ảnh 06b, 23).**

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Khóa |
|---|---|---|---|---|
| Trạng thái phê duyệt (`workflow_state`) | Trạng thái workflow | Không | Do workflow quản lý | Hiện là Link tự do, **vẫn mở sau khi Hiệu lực** (xem Màn lỗi) |
| Số hiệu hợp đồng | Số của UBND | Không | Đối chiếu bản giấy | Khóa sau Submit |
| Thửa đất | Thửa cho thuê | Có | Phải `Active_5Percent_Fund` và `Vacant_Clean` | Khóa sau Submit |
| Từ phiên đấu giá | Phiên đấu giá `Thành công` | Có, trừ ngoại lệ 12 tháng | K.3 Đ.179 Luật Đất đai 2024: đất 5% cho thuê qua đấu giá | Khóa sau Submit |
| Thuê không đấu giá theo cửa sổ 12 tháng | Ngoại lệ K.6 Đ.124 | Không | Thửa có ≥ 2 phiên không thành do 0/1 người đăng ký, trong 12 tháng | Khóa sau Submit |
| Số văn bản chấp thuận | Căn cứ ngoại lệ | Có nếu tick ngoại lệ | Chứng cứ cho thuê không đấu giá | Khóa sau Submit |
| Cá nhân thuê đất (Link `PAAMS Lessee`) | Chọn người thuê | Không | Tự điền CCCD/SĐT/địa chỉ, chặn người bị cấm | Khóa sau Submit |
| Họ tên bên thuê | Tên | Có (bắt buộc cả ở client lẫn khi đã chọn người thuê) | | Khóa sau Submit |
| Số CCCD/SĐT/Địa chỉ bên thuê | Sao chép từ người thuê | Không | Hợp đồng lưu bản chụp thông tin | `permlevel=1`, khóa sau Submit |
| Cá nhân tại địa phương | | Mặc định tick | BR-L03, tick bỏ thì chặn | Khóa sau Submit |
| Diện tích cho thuê | m² | Không | Không vượt diện tích quỹ còn lại | Khóa sau Submit |
| Mục đích sử dụng | Sản xuất NN / Nuôi trồng TS | Có | Chỉ hai mục đích này được phép (BR-L03) | Khóa sau Submit |
| Hình thức trả tiền | Trả hằng năm | Có | Luật cho đất 5% chỉ trả hằng năm | Cố định (chỉ một lựa chọn) |
| Ngày bắt đầu, Ngày hết hạn | | Có | Thời hạn ≤ 10 năm (đọc từ `PAAMS Legal Policy MAX_LEASE_YEARS`, không hardcode) | Khóa sau Submit |
| Thời hạn thuê (năm) | Tự tính | Không | | Chỉ đọc |
| Giá thuê/năm | | Có, > 0 | Cơ sở kỳ thu | Khóa sau Submit |
| Hợp đồng chu kỳ trước | Link hợp đồng cũ | Không | Chuỗi gia hạn (không tự gia hạn) | Khóa sau Submit |
| Ảnh hợp đồng đã ký, Bản scan | Tệp (lưu private) | Không | Chứng cứ | **Mở được sau Submit** (`allow_on_submit`) |
| Giá thuê chu kỳ 2, Số phụ lục CPI, Đã rà soát CPI tháng 57 | Điều chỉnh sau 5 năm (BR-L10) | Không | Giá thuê điều chỉnh theo CPI, hợp đồng vẫn bất biến | Mở sau Submit |
| Lý do kết thúc, Ghi chú thanh lý, Biên bản thanh lý | Dữ liệu kết thúc | Không | Kết thúc hợp đồng | Mở sau Submit |

**Đi workflow (đã chứng kiến, hợp đồng `HD-2026-0026` trên THUA-00125).**

Chuẩn bị bắt buộc (vì hợp đồng cần đấu giá): lập 2 phiên đấu giá `Không thành` ("Khong_Co_Nguoi_Hoac_1_Nguoi_DK", giá khởi điểm 20.000.000) cho THUA-00125 bằng `diachinh@`, Leader Submit từng phiên (`DG-2026-0007`, `DG-2026-0008`). Sau phiên thứ hai, hệ thống tự đặt `open_12m_window=1`, hạn `2027-12-10`. Phiên thứ nhất chưa mở cửa sổ (`0`).

| Bước | Ai | Làm gì trên UI | Kết quả đã xác nhận | Ảnh |
|---|---|---|---|---|
| 0 Chặn | Địa chính | Tạo hợp đồng chưa có đấu giá | "Hợp đồng thuê đất công ích 5% bắt buộc phải từ một phiên đấu giá thành công (K.3 Đ.179 LĐĐ 2024)." | 24 |
| 1 Dự thảo | Địa chính | Tick "Thuê không đấu giá 12 tháng", nhập số VB chấp thuận, ngày 15/12/2026 → 14/12/2031, giá 5.000.000 → Tạo mới | `HD-2026-0026`, `workflow_state = Dự thảo`, docstatus 0. Tự sinh: CCCD/SĐT/địa chỉ từ người thuê, `lease_term_years = 5`, **5 dòng kỳ thu** (mỗi năm 5.000.000, 15/12/2026 … 15/12/2030, `Chua_Nop`) | 25, 26 |
| 2 Chờ duyệt ký | Địa chính | Đổi "Trạng thái phê duyệt" thành Chờ duyệt ký, Lưu | `workflow_state = Chờ duyệt ký`, docstatus 0. Danh sách vẫn ghi "Dự thảo" | 27 |
| 2' Chặn | Địa chính | Tự đổi sang Hiệu lực | "Workflow State transition not allowed from Chờ duyệt ký to Hiệu lực" | 29 |
| 3 Hiệu lực | Leader | Mở hợp đồng (thấy "Chờ duyệt ký"), bấm "Phê duyệt / Kích hoạt" | docstatus 1, `workflow_state = Hiệu lực`, người sửa cuối `lanhdao@`. **Thửa THUA-00125 tự chuyển `Leased`** | 28, 47b |
| 4 Khóa | Địa chính | Mở lại hợp đồng Hiệu lực | Toàn bộ trường lõi bị khóa (tờ/thửa/ngày/giá/bên thuê…). Chỉ mở các trường `allow_on_submit` | 30, 31 |
| 4' Sửa trường cho phép | Địa chính | Giá chu kỳ 2 = 5.500.000, số phụ lục `DEMO-PL-CPI-01` | Lưu được (đúng thiết kế điều chỉnh CPI) | 32, 33 |
| 5 Chặn nhảy cóc | Địa chính | Hiệu lực → Thanh lý | "Workflow State transition not allowed from Hiệu lực to Thanh lý" | 34 |
| 6 Đề xuất thanh lý | Địa chính | Đổi trạng thái → Chờ duyệt thanh lý | Chuyển được | 40 |
| 7 Chặn nợ | Leader | Chờ duyệt thanh lý → Thanh lý | "Không thể thanh lý hợp đồng khi còn kỳ thu chưa nộp NSNN: 1, 2, 3, 4, 5." (giao dịch bị hoàn tác, vẫn Chờ duyệt thanh lý) | 41 |
| 8 Từ chối thanh lý | Leader | Chờ duyệt thanh lý → Hiệu lực | Về Hiệu lực | 42 |

Thử "sửa hợp đồng đã Hiệu lực": trên UI không sửa được trường lõi vì khóa (ảnh 30). Không thử ghi qua API trực tiếp (không nằm trong phạm vi/quy tắc). Nút xóa bị mờ cho hợp đồng đã duyệt (ảnh 47a).

**Bản ghi tạo mới chứa gì và vì sao.** Hợp đồng lưu *bản chụp* thông tin người thuê (CCCD, SĐT, địa chỉ) để bất biến dù hồ sơ người thuê đổi sau này; 5 kỳ thu sinh sẵn cho thủ quỹ đối chiếu biên lai NSNN (BR-L09: không chuyển `Da_Nop` nếu thiếu số biên lai, `Mien_Giam` phải có số QĐ miễn giảm). Thửa tự `Leased` và, khi hợp đồng kết thúc, hook `close_tasks_if_lease_ended` tự đóng việc rà soát liên quan (đọc từ `hooks.py`, không có việc rà soát nào cho hợp đồng này vì còn xa hạn: truy vấn trả rỗng).

**Ca bị chặn tổng hợp:** thiếu đấu giá (ảnh 24); người lập tự duyệt qua đổi trạng thái (ảnh 29); nhảy trạng thái (ảnh 34); thanh lý còn nợ (ảnh 41). Các chặn khác đọc từ mã, chưa thử: thửa không `Active_5Percent_Fund`/không `Vacant_Clean`, thời hạn > 10 năm, người thuê bị cấm đấu giá, hợp đồng thứ hai trên thửa đã có hợp đồng Hiệu lực, thanh lý thiếu biên bản bàn giao `Thu_Hoi_Mat_Bang_Sach` (trừ lý do Thu hồi).

**Cần quyền cao hơn (Leader):** Phê duyệt & Ký HĐ; Trả lại sửa; Duyệt/Từ chối thanh lý. Lưu trữ hồ sơ ở trạng thái Lưu trữ: Admin được sửa (`allow_edit`).

**Góc nhìn HTTT.**
- Lớp: nghiệp vụ + dữ liệu. DocType `PAAMS Land Lease` (Submittable + Workflow `Vòng đời hợp đồng`, `HD-.YYYY.-.####`, con `PAAMS Rent Schedule`). Đây là minh chứng "build vs buy": quy tắc luật đất 5% (đấu giá bắt buộc, 10 năm, một thửa một hợp đồng) cài vào `validate` chứ không phải sản phẩm đóng.
- Kiểm soát nội bộ: (1) **chứng từ bất biến** bằng docstatus (ảnh 30); (2) **tách nhiệm vụ** lập (Địa chính) / duyệt (Leader) qua transition theo Vai trò, nhưng **bị phá nếu dùng nút Submit chung** (xem Màn lỗi); (3) **luật không hardcode** (`MAX_LEASE_YEARS` từ `PAAMS Legal Policy`, có hiệu lực theo ngày); (4) máy nhắc, người quyết: hạn 90/60/30 là `PAAMS Review Task`, không tự gia hạn; (5) `track_changes` + `allow_on_submit` có chọn lọc: chỉ trường điều chỉnh sau ký mới sửa được và để lại Version.
- Thay thế: workflow engine ngoài (Camunda, Power Automate) hoặc BPMN. Đánh đổi: linh hoạt hơn nhưng thêm hệ thống phải tích hợp, phân quyền ở hai nơi; Frappe Workflow gắn thẳng docstatus và quyền DocType `[SL]`.
- Đánh đổi thật: vì quy tắc nằm ở `validate` (ứng dụng) chứ không ở ràng buộc CSDL, mọi đường ghi không đi qua DocType (script, SQL) đều qua mặt được; phải bổ sung kiểm thử và kiểm toán `[SL]`.

**Kịch bản 30 giây.** "Hợp đồng đi ba bước: dự thảo, chờ duyệt ký, hiệu lực. Cán bộ lập, Lãnh đạo mới duyệt được; cán bộ tự đổi sang Hiệu lực là bị chặn. Có hiệu lực xong thửa tự chuyển sang Đang cho thuê, hợp đồng khóa chặt, chỉ còn các trường phụ lục CPI sửa được. Muốn thanh lý mà còn kỳ thu chưa nộp ngân sách thì bị chặn." (Không bấm nút Phê duyệt/Kích hoạt bằng tài khoản Địa chính.)

**Ảnh:** `06-land-leases-danh-sach.png`, `06b-land-leases-form-tao-moi.png`, `23-land-leases-form-da-dien.png`, `24-land-leases-loi-thieu-dau-gia.png`, `25-land-leases-sau-luu-du-thao.png`, `26-land-leases-nhap-form-sua-truoc.png`, `27a-land-leases-dropdown-trang-thai.png`, `27-land-leases-trinh-ky-truoc-luu.png`, `27-land-leases-trinh-ky-sau-luu.png`, `28-land-leases-leader-thay-cho-duyet-truoc.png`, `29-land-leases-officer-tu-duyet-truoc-luu.png`, `29-land-leases-officer-tu-duyet-sau-luu.png`, `30-land-leases-hieu-luc-bi-khoa-1.png`, `31-land-leases-hieu-luc-bi-khoa-2.png`, `32-land-leases-hieu-luc-sua-truong-cho-phep-truoc.png`, `33-land-leases-hieu-luc-sua-truong-cho-phep-sau.png`, `34-land-leases-officer-nhay-coc-thanh-ly-sau-luu.png`, `40-land-leases-de-xuat-thanh-ly-sau-luu.png`, `41-land-leases-leader-thanh-ly-bi-chan-no-sau-luu.png`, `42-land-leases-leader-tu-choi-thanh-ly-sau-luu.png`, `44c-leader-land-leases.png`, `46-land-leases-officer-bam-submit-truc-tiep.png`, `47a-land-leases-loc-DEMO-diachinh.png`, `47b-land-leases-loc-DEMO-lanhdao.png`.

---

## 5. `/land-handovers` – Biên bản bàn giao

**Mục đích.** Chứng từ bàn giao mặt bằng: giao đất mới cho người thuê, hoặc thu hồi mặt bằng sạch khi kết thúc. Biên bản `Thu_Hoi_Mat_Bang_Sach` đã Submit là điều kiện để thanh lý/kết thúc hợp đồng (BR-L11).
**Ai dùng.** Địa chính lập và Submit; Leader chỉ xem.

**Danh sách (ảnh 07).** Cột: Mã hồ sơ, Hợp đồng, Thửa đất, Loại bàn giao, Ngày bàn giao, Đã ký đủ 2 bên (Có/Không), Trạng thái, Thao tác.

**Form tạo mới (ảnh 07b, 35).**

| Trường | Ý nghĩa | Bắt buộc | Vì sao có | Khóa |
|---|---|---|---|---|
| Hợp đồng | Hợp đồng liên quan | Có | Liên kết điều kiện thanh lý | Mở |
| Thửa đất | Tự lấy từ hợp đồng | Không | | Chỉ đọc |
| Loại bàn giao | Giao đất mới / Thu hồi mặt bằng sạch | Có | Chỉ loại thu hồi mới đủ điều kiện thanh lý | Mở |
| Ngày bàn giao | Mặc định hôm nay | Có | Mốc pháp lý | Mở |
| Đã ký đủ 2 bên | Xác nhận hai bên | Không ở form nhưng **bắt buộc trước Submit** | Biên bản không đủ chữ ký thì không có giá trị | Mở |
| Tình trạng mặt bằng | Mô tả | Không | Chứng cứ tình trạng | Mở |
| Biên bản bàn giao (scan) | Tệp | Không ở DocType (tài liệu `04` ghi bắt buộc, lệch) | Chứng cứ | Mở |

**Bản ghi tạo mới (ảnh 36–39).** `BGD-2026-0003` cho HD-2026-0026/THUA-00125, loại Giao đất mới, tình trạng mặt bằng "DEMO-A1…". Tự sinh: mã `BGD-.YYYY.-.####`, `thua_dat` suy từ hợp đồng, trạng thái Dự thảo. Submit thành công sau khi tick "Đã ký đủ 2 bên"; sau đó form khóa (ảnh 39). Không sinh thông báo; Submit không đổi hợp đồng hay thửa (loại `Giao_Dat_Moi`). Tôi không tạo loại Thu hồi cho hợp đồng DEMO vì sẽ không có ý nghĩa khi hợp đồng còn nợ kỳ thu.

**Ca bị chặn (ảnh 37).** Bấm "Phê duyệt / Kích hoạt" khi chưa tick: "Biên bản bàn giao bắt buộc phải có xác nhận đã ký đủ 2 bên trước khi Submit."

**Cần quyền cao hơn.** Hủy/xóa biên bản đã Submit: Admin. Leader không tạo được.

**Góc nhìn HTTT.**
- Lớp: nghiệp vụ. DocType `PAAMS Lease Handover` (Submittable). Biên bản là bằng chứng liên kết để hợp đồng không thể "thanh lý trên giấy" khi mặt bằng chưa trả.
- Kiểm soát: điều kiện tiên quyết liên chứng từ (hợp đồng chỉ thanh lý nếu có biên bản thu hồi sạch đã Submit); chứng từ bất biến; xác nhận chữ ký ở `before_submit`.
- Thay thế: tick "đã bàn giao" trên hợp đồng. Đánh đổi: ít thao tác nhưng không có chứng từ riêng, không bất biến, không đính kèm biên bản scan; chọn chứng từ riêng `[SL]`.

**Kịch bản 30 giây.** "Muốn đóng hợp đồng phải có biên bản bàn giao mặt bằng. Biên bản chưa ký đủ hai bên thì hệ thống không cho Kích hoạt. Khi đã duyệt, biên bản khóa và là điều kiện để Lãnh đạo thanh lý."

**Ảnh:** `07-land-handovers-danh-sach.png`, `07b-land-handovers-form-tao-moi.png`, `35-land-handovers-form-da-dien.png`, `36-land-handovers-nhap-truoc.png`, `36b-land-handovers-form-nhap.png`, `37-land-handovers-loi-chua-ky-2-ben.png`, `38-land-handovers-ky-du-truoc.png`, `39-land-handovers-da-duyet-bi-khoa-truoc.png`, `44d-leader-land-handovers.png`.

---

## Màn lỗi / lệch tài liệu (không sửa, chỉ ghi)

| # | Màn | Hiện tượng đã thấy | Mức |
|---|---|---|---|
| 1 | `/land-leases` | **Tách quyền bị phá**: `diachinh@` bấm "Phê duyệt / Kích hoạt" trên `HD-2026-0027` ở trạng thái Dự thảo, hợp đồng thành `Hiệu lực` (docstatus 1, `workflow_state` tự thành Hiệu lực) mà không qua Leader (ảnh 46). Nguyên nhân khả dĩ: Land Officer có quyền `submit` trên DocType nên gọi Submit trực tiếp qua lối không đi qua `apply_workflow` `[SL]`, chưa xác minh trong mã Frappe. Cùng đường này, người lập đổi `workflow_state` bằng tay cũng đi được các transition mình có quyền | Cao |
| 2 | `/land-leases` | Giao diện React không có nút hành động workflow (Trình ký, Phê duyệt & Ký HĐ, Trả lại sửa…); thay bằng trường Link "Trạng thái phê duyệt" tự chọn. Trường này **vẫn mở sau khi đã Hiệu lực** nên có thể bị đổi bằng tay, chỉ server chặn transition sai. Nội dung dropdown còn lẫn trạng thái không thuộc workflow (Approved, Pending, Rejected, Chờ Lãnh đạo duyệt, Đã duyệt) | Cao |
| 3 | `/land-leases` và mọi danh sách | Cột "Trạng thái" hiển thị theo docstatus (Dự thảo/Đã duyệt) nên hợp đồng "Chờ duyệt ký", "Hiệu lực", "Chờ duyệt thanh lý" đều thành "Dự thảo"/"Đã duyệt" | Trung bình |
| 4 | `/land-auctions` (liên quan A2) | Form đấu giá không có bảng "Danh sách người tham gia" (`bidders`), nên `so_nguoi_hop_le` luôn 0 và **không thể tạo phiên `Thành công`** từ UI; hợp đồng qua đấu giá thành công chỉ tạo được bằng seed. Trường "Lý do không thành" hiển thị mã thô (`Khong_Co_Nguoi_Hoac_1_Nguoi_DK`…) | Cao |
| 5 | `/land-lessees` | Trùng CCCD hiện nguyên lỗi `UniqueViolation` của PostgreSQL kèm tên ràng buộc và số CCCD (ảnh 16); nên dịch thành "CCCD đã tồn tại" | Trung bình (lộ nội bộ + PII) |
| 6 | `/land-parcels` | Ô "Đất chuyên trồng lúa" sửa được trên form nhưng `validate` ghi đè `is_rice_land` theo `loai_dat == "Đất trồng lúa"`; tài liệu `04` nói thêm "Đất chuyên trồng lúa" là một giá trị `loai_dat` còn mã chỉ có 3 giá trị, đồng bộ hai chiều không hiện trong tài liệu | Thấp |
| 7 | `/land-parcels`, `/land-leases` | Nút Xóa (thùng rác) hiện cho Địa chính dù không có quyền xóa; chỉ khi bấm mới báo lỗi tiếng Anh "User … not allowed to delete" (ảnh 43). Leader cũng thấy nút "Thêm thửa đất" và nhận lỗi tiếng Anh "does not have doctype access via role permission" (ảnh 45) | Thấp (UX) |
| 8 | `/land-status` và các Select | Hiện trạng cũ hiển thị mã thô `Vacant_Clean`. Thông báo hệ thống (lỗi quyền) bằng tiếng Anh | Thấp |
| 9 | `/land-handovers` | Tài liệu `04` ghi `bien_ban_scan` bắt buộc, DocType thực tế không bắt buộc | Thấp |
| 10 | `/land-leases` | "Họ tên bên thuê" bắt buộc ở client dù đã chọn "Cá nhân thuê đất" (server sau đó tự điền cả tên); người dùng phải gõ lại tên | Thấp |
| 11 | Seed | `HD-2026-0001` (THUA-00012) hết hạn 02/11/2026 nhưng vẫn `Hiệu lực` khi hôm nay là 12/12/2026 (quan sát trên danh sách, chưa kiểm trạng thái scanner) | Thấp, cần giải thích khi demo |
| 12 | `/land-lessees` | Danh sách không có nút "Xem" (chỉ sửa/xóa) khác các màn khác | Thấp |

Chưa kiểm được: màn đấu giá Thành công, nhật ký Version trên giao diện (Địa chính không đọc được `Version`, chưa thử bằng Admin vì ngoài phạm vi tài khoản), ca `hợp đồng thứ hai trên thửa đã có hợp đồng Hiệu lực`, thanh lý thành công.

## Danh sách bản ghi DEMO- đã tạo (để dọn)

Tạo bằng `diachinh@nam-phuoc.local` (Land Officer); phiên đấu giá Submit bởi `lanhdao@`. Bản ghi đã Submit phải **Hủy (cancel) rồi xóa bằng Admin**; tài khoản Địa chính không xóa được.

| Loại | Mã | Nhận diện | Trạng thái cuối |
|---|---|---|---|
| Thửa đất | `THUA-00125` | Tờ DEMO-99, Thửa 901 | Leased (do HD-2026-0026) |
| Thửa đất | `THUA-00126` | Tờ DEMO-99, Thửa 901902 (gõ nhầm) | Encroached_Pre2014 |
| Thửa đất | `THUA-00127` | Tờ DEMO-99, Thửa 904 | Leased (do HD-2026-0027) |
| Người thuê | `NT-2026-00031` | DEMO-Nguyen Van A1, CCCD giả 099900000001 | |
| Người thuê | `NT-2026-00032` | DEMO-Tran Thi B1, CCCD giả 099900000002 | |
| Biến động | `BD-2026-0007` | cho THUA-00126 | Đã duyệt (Submit) |
| Xác minh nguồn gốc (tự sinh) | `XM-2026-0004` | từ BD-2026-0007, THUA-00126 | Dự thảo |
| Đấu giá | `DG-2026-0007`, `DG-2026-0008` | THUA-00125, Không thành | Submit |
| Đấu giá | `DG-2026-0009`, `DG-2026-0010` | THUA-00127, Không thành | Submit |
| Hợp đồng | `HD-2026-0026` | DEMO-HD-A1-01, THUA-00125 | Hiệu lực |
| Hợp đồng | `HD-2026-0027` | DEMO-HD-A1-02, THUA-00127 (Địa chính tự Submit) | Hiệu lực |
| Biên bản bàn giao | `BGD-2026-0003` | HD-2026-0026, Giao đất mới | Đã duyệt |

Thứ tự dọn: Biên bản bàn giao → Hợp đồng (cancel, thửa tự về `Vacant_Clean`) → Đấu giá (cancel) → Biến động (cancel, khôi phục hiện trạng) → Xác minh nguồn gốc → Người thuê → Thửa đất. Các số mã `NT-2026-00033` và thửa "903/902/950" không được tạo (bị chặn).
Ngoài phạm vi A1 nhưng cần biết: agent A2 cũng tạo thửa/đấu giá `DEMO-A2` (THUA-00121…00124, DG-2026-0006) trong cùng site.

## Tổng số ảnh

68 tệp PNG trong thư mục này (một số ảnh trùng chủ đề "trước/sau lưu" dùng để chọn ảnh đẹp nhất khi làm slide).
