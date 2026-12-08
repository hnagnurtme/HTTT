# 06. Kế hoạch triển khai Quản trị Địa bàn 2 cấp & Bản đồ GIS Quỹ đất 5%

> **Nhánh triển khai:** `feat/phase6-locations-gis-land-map`  
> **Phạm vi:** Bổ sung quản trị danh mục Địa bàn (`Location`) hỗ trợ đồng bộ đơn vị hành chính 2 cấp mới của Việt Nam (34 Tỉnh/Thành → Xã/Phường/Đặc khu), trình vẽ đường bao Polygon (GeoJSON) trên bản đồ vệ tinh/đường phố, và giao diện xem Quỹ đất 5% theo **Bản đồ GIS**, **Loại đất**, và **Hồ sơ thửa đất**.

---

## 1. Bối cảnh & Khoảng trống hiện tại

1. **Quản trị Địa bàn (`Location`):**
   - Backend đang dùng sẵn DocType `Location` (NestedSet `parent_location`, `is_group`, `location` kiểu `Geolocation`) của ERPNext v15, nhưng mới chỉ có dữ liệu mẫu cứng `UBND Xa A → Thon 1..4` trong `paams/demo/seed.py`.
   - Frontend chưa có màn hình quản lý danh mục Địa bàn (`/locations`), chưa có chức năng đồng bộ đơn vị hành chính 2 cấp mới của Việt Nam (`provinces.open-api.vn/api/v2/`), và chưa vẽ được ranh giới địa bàn lên bản đồ.
2. **Trường `Geolocation` & Vẽ đường bao:**
   - `PAAMS Land Parcel` đã có trường `geolocation` (kiểu `Geolocation` của Frappe, lưu chuỗi JSON chuẩn GeoJSON `FeatureCollection`), tuy nhiên `DocTypeFieldInput.tsx` chưa render bản đồ tương tác để vẽ/chỉnh sửa đường bao (Polygon).
3. **Giao diện xem theo Mẫu đất / Thửa đất:**
   - Route `/land-parcels` hiện dùng `DocTypeListPage` dạng bảng phẳng chung, chưa có:
     - **Bản đồ thửa đất (Map View):** xem toàn bộ thửa đất trên nền ảnh vệ tinh/đường phố, tô màu theo loại đất hoặc hiện trạng thực tế.
     - **Góc nhìn theo loại đất (Land Type View):** thống kê diện tích, số thửa và lọc nhanh theo từng loại đất (`Đất trồng lúa`, `Đất nông nghiệp khác`, `Đất nuôi trồng thủy sản`).
     - **Panel chi tiết 1 thửa đất:** gom đầy đủ hợp đồng thuê, biến động hiện trạng, kiểm tra đất lúa, vi phạm VPHC, đấu giá liên quan đến thửa đó.

---

## 2. Quyết định công nghệ & Kiến trúc

| Thành phần | Lựa chọn | Lý do |
|---|---|---|
| **Map Engine** | `leaflet` | Nhẹ, ổn định, miễn phí 100%, tương thích tốt với React 19 + Vite và chuẩn tọa độ WGS84 (`EPSG:4326`). |
| **Vẽ & sửa đường bao** | `@geoman-io/leaflet-geoman-free` | Hỗ trợ đầy đủ vẽ Polygon, Rectangle, kéo chỉnh từng đỉnh, cắt/xóa hình, xuất trực tiếp GeoJSON `FeatureCollection` khớp 100% field `Geolocation` của Frappe. |
| **Tính diện tích ($m^2$)** | `@turf/area` | Tự động tính diện tích thực tế (m²) theo hệ cầu WGS84 ngay khi người dùng vẽ/chỉnh sửa polygon, hỗ trợ điền nhanh vào trường `dien_tich`. |
| **Bản đồ nền (Basemap)** | Mặc định miễn phí: **Esri World Imagery** (vệ tinh) + **OpenStreetMap** (đường phố). Hỗ trợ cấu hình thêm **Goong Maps** / **VietMap** qua `.env` (`VITE_GOONG_API_KEY`, `VITE_VIETMAP_API_KEY`). | Chạy được ngay không cần API key khi dev/demo, dễ nâng cấp lên bản đồ chuẩn Việt Nam khi triển khai thực tế. |
| **API Đơn vị hành chính 2 cấp VN** | `https://provinces.open-api.vn/api/v2/` | Miễn phí, công khai, đã cập nhật cấu trúc hành chính 2 cấp mới (34 Tỉnh/Thành → Xã/Phường/Đặc khu sau sáp nhập 07/2025). Đồng bộ vào DocType `Location` trong DB để vận hành ổn định, không phụ thuộc rate-limit khi dùng hàng ngày. |

---

## 3. Thiết kế chi tiết theo tầng

### 3.1. Backend (`app/paams`)
1. **API đồng bộ đơn vị hành chính & GIS** trong `paams/paams_core/api.py`:
   - `fetch_vn_admin_provinces()`: Lấy danh sách 34 Tỉnh/Thành phố từ `https://provinces.open-api.vn/api/v2/p/` (có cache nhẹ và xử lý lỗi mạng rõ ràng).
   - `sync_vn_admin_locations(province_codes, include_wards=True)`: Đồng bộ Tỉnh/Thành (node nhóm `is_group=1`) và danh sách Xã/Phường/Đặc khu trực thuộc vào DocType `Location` (idempotent — tạo mới nếu chưa có, cập nhật `parent_location` nếu cần; kiểm tra quyền `PAAMS Admin` / `System Manager`).
   - `get_land_parcel_map_data(location=None, loai_dat=None, physical_status=None, legal_status=None)`: Trả về danh sách thửa đất (kèm `geolocation`, `to_ban_do`, `so_thua`, `dia_ban`, `loai_dat`, `dien_tich`, `dien_tich_con_lai`, `physical_status`, `legal_status`, hợp đồng đang hiệu lực) + danh sách `Location` có đường bao để hiển thị lớp ranh giới địa bàn + tổng hợp thống kê theo loại đất (`by_land_type`).
   - `get_land_parcel_detail(parcel_name)`: Trả về hồ sơ tổng hợp của 1 thửa đất gồm thông tin thửa, hợp đồng thuê (`PAAMS Land Lease`), biến động hiện trạng (`PAAMS Land Status Change`), kiểm tra thực địa (`PAAMS Land Inspection`), vi phạm (`PAAMS Land Violation`), và đấu giá (`PAAMS Land Auction`).
2. **Dữ liệu Demo (`paams/demo/seed.py`):**
   - Bổ sung tọa độ & đường bao GeoJSON mẫu cho các `Location` (`UBND Xa A`, `Thon 1..4`) và các `PAAMS Land Parcel` để kiểm thử trực quan ngay trên bản đồ vệ tinh/đường phố.

### 3.2. Frontend (`app/frontend`)
1. **Thư viện dùng chung bản đồ (`src/shared/map/`):**
   - `basemaps.ts`: Cấu hình lớp nền Esri Satellite, OpenStreetMap, và tùy chọn Goong/VietMap từ biến môi trường.
   - `geojson.ts`: Hàm parse/serialize Frappe `Geolocation` ↔ GeoJSON `FeatureCollection`, tính diện tích $m^2$ bằng `@turf/area`, tính tâm/bounds để auto-fit, và ánh xạ màu theo token chủ đề (`getComputedStyle` từ `index.css` để tuân thủ `check-ui-conventions.mjs`).
   - `GeoBoundaryEditor.tsx`: Component bản đồ Leaflet + Geoman cho phép vẽ Polygon/Rectangle, chỉnh sửa đỉnh, xóa hình, chuyển nền Vệ tinh/Đường phố, tìm/bay tới vị trí, hiển thị diện tích ước tính và nút áp dụng diện tích vào form.
2. **Tích hợp vào Form DocType (`src/features/doctype/`):**
   - Hỗ trợ `field.fieldtype === 'Geolocation'` trong `DocTypeFieldInput.tsx` bằng `GeoBoundaryEditor` (tự động bật trên `PAAMS Land Parcel`, `Location`, và mọi DocType có `Geolocation`).
   - Trên `PAAMS Land Parcel`, khi vẽ xong polygon có nút "Áp dụng diện tích ước tính" để cập nhật nhanh vào `dien_tich`.
3. **Trang Quản lý Địa bàn (`/locations` — `src/features/locations/pages/LocationsPage.tsx`):**
   - Menu mới trong nhóm **Quản trị** (`nav-items.ts`) và route `/locations` (`AppRoutes.tsx`).
   - Hai chế độ xem: **Danh sách / Cây địa bàn** & **Bản đồ ranh giới địa bàn**.
   - Hỗ trợ thêm/sửa địa bàn (kèm vẽ đường bao `location` GeoJSON), và **Modal đồng bộ Đơn vị hành chính 2 cấp Việt Nam** (chọn 1 hoặc nhiều Tỉnh/Thành từ API `provinces.open-api.vn/api/v2/` để đồng bộ xuống `Location`).
4. **Trang Quỹ đất 5% nâng cấp (`/land-parcels` — `src/features/land/pages/LandParcelsPage.tsx`):**
   - Chuyển đổi 3 chế độ xem bằng `Segmented`:
     - **Bản đồ thửa đất:** Hiển thị lớp ranh giới địa bàn (nét đứt) + lớp các thửa đất tô màu theo **Loại đất** hoặc **Hiện trạng thực tế**, lọc nhanh theo loại đất / hiện trạng / tờ bản đồ, bấm vào thửa mở panel chi tiết hồ sơ + nút mở form sửa/vẽ lại ranh giới.
     - **Theo loại đất:** Thẻ tổng hợp theo từng loại đất (`Đất trồng lúa`, `Đất nông nghiệp khác`, `Đất nuôi trồng thủy sản`) gồm số thửa, tổng diện tích, tỷ lệ cho thuê/trống/lấn chiếm + bảng thửa đất lọc theo loại đất đang chọn.
     - **Danh sách:** Bảng `DataTable` chuẩn đầy đủ lọc, tìm kiếm, xem chi tiết, sửa, xóa.

---

## 4. Kế hoạch kiểm thử & nghiệm thu

1. **Frontend:**
   - `pnpm build` (TypeScript + Vite build sạch lỗi).
   - `pnpm lint` (ESLint + `check-ui-conventions.mjs` đạt 0 lỗi mới).
   - `pnpm test` (Vitest pass toàn bộ + thêm unit test cho `geojson.ts` parse/serialize/tính diện tích).
2. **Backend:**
   - Kiểm tra cú pháp Python (`python3 -m py_compile`) cho `api.py` và `seed.py`.
   - Đảm bảo mọi API đều dùng `frappe.whitelist()`, kiểm tra phân quyền hợp lý và tương thích cả khi chạy offline/không có internet.
