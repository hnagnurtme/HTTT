# Agent D. Tổng quan và nhóm "Quản trị": bằng chứng phân quyền và cô lập site

Ngày chụp: 2026-12-12/13. Chụp bằng puppeteer-core + Chrome headless 1600x1000, mỗi tài khoản/site một `userDataDir` riêng (không dùng browser pane). Mật khẩu chung `paams_user_123` (tài khoản test, app dev local). Mỗi ảnh có file `.txt` cùng tên chứa text trang để đối chiếu số liệu.

Mô tả dưới đây dựa trên ảnh thật đã xem. Nhãn: [SL] = suy luận từ mã nguồn/tài liệu, chưa kiểm bằng thực nghiệm; [CẦN KIỂM] = chưa xác minh được.

---

## 1. Màn Tổng quan `/home` (Dashboard Lãnh đạo)

Ảnh: `01-home-lanhdao-nam-phuoc.png` (lanhdao@nam-phuoc.local).

**Mục đích.** Một trang cho Chủ tịch UBND xã nhìn toàn cảnh: quỹ đất 5%, thu NSNN, hạ tầng, cảnh báo tự động. Nút `Việc cần xử lý (53)` và `Bản nhắc AI` ở góc trên phải. Đầu trang ghi "Phạm vi điều hành: Toàn địa bàn xã" (Lãnh đạo không bị User Permission thôn).

**Số liệu thấy trên ảnh (Nam Phước) và nguồn.** Toàn bộ do `paams.paams_core.api.get_dashboard_summary(location=None)` tính lúc tải trang, đọc trực tiếp từ DB của site (không có số gõ tay, không cache tĩnh trong frontend). Hàm bắt đầu bằng `require_paams_user()`, và các phép đếm dùng `count_permitted`/`get_list_all` nên đi qua phân quyền Frappe. [SL: mức "đi qua phân quyền" chỉ suy từ tên hàm và lỗi ở mục 7.1]

| Thành phần trên màn | Giá trị | Lấy từ đâu (khóa JSON trả về) | Ý nghĩa |
|---|---|---|---|
| Thẻ "Quỹ đất công ích 5%" | 60 thửa; 6.63 ha còn quỹ; 21 HĐ hiệu lực | `land.total_parcels`, tổng `dien_tich_con_lai` của `PAAMS Land Parcel`, `land.active_leases` (Land Lease `docstatus=1` và `workflow_state="Hiệu lực"`) | Quy mô quỹ đất và phần đang cho thuê |
| Thẻ "Thu tiền thuê đất (NSNN)" | 217.4 tr; đạt 54.6%; quá hạn 18.1 tr | `finance.rent_paid`, `collection_rate_pct`, `rent_overdue` (từ bảng con lịch thu tiền của các hợp đồng đã submit) | Dòng tiền ngân sách và nợ quá hạn |
| Thẻ "Hạ tầng & Bảo trì" | 50 tài sản; 4 xuống cấp nặng; 6 bảo trì trễ hạn | `assets.total_assets` (=13 công trình + 37 thiết bị, bản ghi `Asset` ERPNext), `infra_condition.severe`, `maintenance_status.overdue` | Tái dùng module Asset của ERPNext |
| Thẻ "Cảnh báo & Rà soát tự động" | 53; 15 khẩn cấp/quá hạn | `review.open_tasks`, `review.urgent_tasks` (`PAAMS Review Task` đang Mở/Đang xử lý) | Việc do scheduler sinh, người quyết |
| Dải 6 chỉ số | 6.80 ha; 5 thửa lấn chiếm; nợ 18.1 tr; chi bảo trì 30.0 tr; VPHC chuyển tỉnh 1/4; 5 sự cố | `land.total_area_m2`, `encroached_parcels`, `finance.rent_overdue`, `maintenance_cost_total`, `violations_escalated/violations_open`, `assets.open_incidents` | Chỉ số điều hành chi tiết |
| Biểu đồ cột "Phân bổ quỹ 5% theo Thôn/Tổ" | cột chồng xanh dương (Leased), xanh lá (Vacant), đỏ (lấn chiếm) | `land.by_location` | Tập trung rủi ro theo địa bàn |
| Vòng "Tiến độ thu tiền" | 54.6%; nộp 217, chờ 162, quá hạn 18, miễn/giảm 12 (đơn vị triệu đồng [SL]) | `finance.*` | |
| Cột "Phân nhóm hạn hợp đồng" | Quá hạn / ≤30 / ≤60 / ≤90 / >90 ngày | `land.expiry_buckets` tính từ `ngay_het_han`, ngưỡng 90/60/30 | Mốc cảnh báo theo `PAAMS Settings` |
| Vòng "Hạ tầng & Bảo trì" | 13 CT, 6 đợt trễ; Tốt 5, Nhẹ 4, Nặng 4 | `assets.infra_condition`, `maintenance_status` | |
| Hàng đợi ưu tiên | HD-2026-0021/22/23 (mốc CPI tháng 59), HD-2026-0001/02/03 quá hạn 40/25/14 ngày | `review.urgent_queue` | Từ Review Task: hợp đồng, địa bàn, hạn |
| Tiến độ kiểm kê | 2026-Q4 các thôn, 0% | `review.latest_campaigns` (`PAAMS Inventory Campaign`) | |
| Bản nhắc AI mới nhất | AI-2026-00012, "Nguồn: AI Gateway · 8 tài liệu số" | `review.latest_digest` (`PAAMS AI Digest`) | AI chỉ soạn nhắc, không tự quyết |

Báo cáo `paams_core/reports.py` (`land_status_report`, `lease_expiry_report`, `rent_collection_report`, `maintenance_cost_report`, `inventory_progress_report`, `asset_overview_report`) là các API báo cáo riêng cùng nguồn dữ liệu; `get_dashboard_summary` gộp một lượt cho trang chủ. [SL: không kiểm xem trang `/home` có gọi reports.py không]

**Kịch bản 30 giây.** "Đây là màn của Chủ tịch xã. Mọi con số đều đọc từ cơ sở dữ liệu của chính xã này lúc tải trang: 60 thửa, 21 hợp đồng hiệu lực, thu 217 triệu đạt 54,6%, nợ quá hạn 18 triệu. Bên dưới là hàng đợi 53 việc do hệ thống tự quét: hợp đồng quá hạn 40 ngày, mốc điều chỉnh giá CPI tháng 59. Hệ thống nhắc, Chủ tịch quyết. AI chỉ soạn bản nhắc (AI-2026-00012), không tự gia hạn hay thanh lý."

**Góc nhìn HTTT.** Lớp: Giao tiếp (React `paams-ui`) gọi lớp Ứng dụng (`app paams`, module `paams_core`) đọc lớp Dữ liệu. Loại HTTT: giao thoa TPS (dữ liệu giao dịch hợp đồng/thu tiền) và MIS/DSS nhẹ (tổng hợp cho điều hành). Dashboard tính "sống" từ CSDL giao dịch, không qua kho dữ liệu riêng: đơn giản, luôn đúng thời điểm, nhưng mỗi lần tải quét lại danh sách (`get_list_all`), ở quy mô một xã vài trăm bản ghi thì chấp nhận được. Phương án thay thế khi lớn lên: bảng tổng hợp/materialized view hoặc Number Card cache. Đánh đổi: nhanh hơn nhưng có độ trễ và thêm một nơi để lệch số. [SL]

---

## 2. Sidebar theo vai trò và chặn truy cập trực tiếp URL

Ảnh sidebar riêng: `02-sidebar-lanhdao.png`, `02-sidebar-diachinh.png`, `02-sidebar-csvc.png`, `02-sidebar-quantri.png`. Ảnh ghép 4 cột cạnh nhau: `02-sidebar-4-vai-tro-canh-nhau.png`.

### Bảng "Ai thấy gì" (quan sát thật trên sidebar, đối chiếu `nav-items.ts`)

| Nhóm / mục | lanhdao (Leader) | diachinh (Land Officer) | csvc (Asset Officer) | quantri (Admin + System Manager) |
|---|---|---|---|---|
| Tổng quan | thấy | thấy | thấy | thấy |
| Quỹ đất 5% (12 mục) | thấy đủ | thấy đủ | KHÔNG thấy | thấy đủ |
| Tài sản công | đủ 7 mục | 4 mục (Hạ tầng, Đánh giá xuống cấp, Thiết bị & QR, Báo cáo sự cố) | đủ 7 mục | 3 mục nhìn thấy trong ảnh (cuộn; mã nguồn cho đủ 7) |
| Rà soát & AI | có "Dấu vết AI (Footprint)" | không có Footprint | không có Footprint | có Footprint |
| Quản trị (5 mục) | KHÔNG thấy | KHÔNG thấy | KHÔNG thấy | thấy (ghim đáy sidebar) |
| Nhãn phạm vi ở đầu sidebar | "Toàn địa bàn xã" | "Thôn Bình An" | "Thôn Hà Nam" | "Toàn địa bàn xã" |

Dòng cuối là bằng chứng "Vai trò x Địa bàn": cùng một ứng dụng, Địa chính chỉ bị khoanh vào Thôn Bình An, CSVC vào Thôn Hà Nam, còn Lãnh đạo/Quản trị thấy cả xã.

### Chặn khi vào thẳng URL (ảnh)

| Tài khoản | URL | Kết quả | Ảnh |
|---|---|---|---|
| csvc@ | `#/land-leases` | Khung đỏ "Không có quyền truy cập. Tài khoản hiện tại không có vai trò phù hợp để mở phân hệ này." Sidebar giữ nguyên, không lộ dữ liệu | `03-forbidden-csvc-land-leases.png` |
| diachinh@ | `#/users` | Cùng thông báo chặn | `03-forbidden-diachinh-users.png` |
| diachinh@ | `#/settings`, `#/audit-logs` | Cùng thông báo chặn | `03-forbidden-diachinh-settings.png`, `03-forbidden-diachinh-audit-logs.png` |
| lanhdao@ | `#/users`, `#/settings` | Cùng thông báo chặn | `03-forbidden-lanhdao-users.png`, `03-forbidden-lanhdao-settings.png` |
| lanhdao@ | `#/audit-logs`, `#/legal-policies`, `#/locations` | KHÔNG bị chặn: mở được dù sidebar không hiện nhóm Quản trị | `03-lanhdao-audit-logs-allowed.png`, `03-lanhdao-legal-policies-allowed.png`, `03-lanhdao-locations-allowed.png` |

Cách giải thích: `RequireRole` trong `AppRoutes.tsx` cho `/audit-logs` và `/legal-policies` vai trò `PAAMS Admin` + `PAAMS Leader`, `/locations` thêm `PAAMS Land Officer`; còn `/users`, `/settings` chỉ `PAAMS Admin`. Nhóm sidebar "Quản trị" chỉ hiện cho `PAAMS Admin`/`System Manager`. Vậy sidebar và route không đồng bộ: đây là thiết kế có chủ ý hay lệch, tôi chưa kiểm (xem mục 7).

**Lưu ý trung thực khi nói trước hội đồng.** Chặn bằng `RequireRole` là chặn ở tầng giao diện (React). Quyền thật nằm ở backend Frappe (DocType permission + User Permission): chứng cứ là lỗi ở mục 7.1, trong đó server từ chối `Asset Maintenance Log` cho diachinh@ dù giao diện vẫn cố tải. Muốn khẳng định "chặn ở API" phải gọi thử API với token của diachinh@ (tôi không làm vì ngoài phạm vi). [CẦN KIỂM]

**Kịch bản 30 giây.** "Cùng một ứng dụng, bốn người, bốn thanh bên. Cán bộ CSVC không có nhóm Quỹ đất. Địa chính không có Quản trị. Lãnh đạo không thấy Quản trị. Thử gõ thẳng đường dẫn hợp đồng thuê bằng tài khoản CSVC: bị chặn. Ở góc trên là địa bàn: CSVC chỉ ở Thôn Hà Nam. Đó là phân quyền kép Vai trò x Địa bàn."

**Góc nhìn HTTT.** Kiểm soát truy cập kép: RBAC (Role Frappe: `PAAMS Land Officer`, `PAAMS Asset Officer`, `PAAMS Leader`, `PAAMS Admin`) và lọc theo địa bàn (User Permission trên `Location`, ABAC rút gọn một thuộc tính). Nguyên tắc kiểm soát nội bộ: phân tách nhiệm vụ (người lập khác người duyệt, Land Officer không duyệt thanh lý). Phương án khác: RBAC thuần (đơn giản nhưng không khoanh được thôn; số role sẽ phình theo số thôn), ABAC đầy đủ (linh hoạt theo thuộc tính, tốn công viết và kiểm chính sách), ReBAC kiểu Zanzibar (hợp quan hệ "người phụ trách thửa này", quá nặng cho xã). Chốt: RBAC + một chiều ABAC địa bàn là vừa cho quy mô xã, vì ít cấu hình và Frappe hỗ trợ sẵn. Đánh đổi: khi cần quyền theo quan hệ tinh (chỉ người được giao thửa mới sửa) thì phải thêm logic riêng. [SL]

---

## 3. Màn nhóm Quản trị (đăng nhập quantri@nam-phuoc.local)

### 3.1 `/locations` Danh mục Địa bàn
Ảnh: `05-locations-quantri.png`.
- **Thấy:** chế độ "Danh sách" / "Bản đồ ranh giới", nút "Đồng bộ hành chính VN", "Thêm địa bàn". Ba thẻ: Tổng số địa bàn 18 (1 đơn vị nhóm, 17 thôn/khu vực), Đã vẽ ranh giới 18 (100%), Chưa có ranh giới 0. Bảng cột: Tên địa bàn (Thôn Xuyên Tây, Thôn Xuyên Đông, Thôn Vĩnh Nam, Thôn Triều Châu... đều thuộc "UBND Xã Nam Phước"), Thuộc địa bàn cha, Phân cấp ("Địa bàn lá (Thôn / Khu vực)"), Ranh giới bản đồ ("Đã vẽ · 1.301.419,9 m²"), Thao tác (sửa/xóa). Dòng gốc "UBND Xã Nam Phước": "Cấp gốc", "Nhóm / Đơn vị hành chính", 31.446.780 m².
- **Giới hạn:** màn dạng danh sách phẳng có cột "Thuộc địa bàn cha", không vẽ cây thu/giãn. Cây Xã → Thôn thể hiện qua cột cha. Tôi không chụp tab bản đồ.
- **Ý nghĩa cột:** "Thuộc địa bàn cha" tạo phân cấp để User Permission gán ở cấp xã thì bao trùm thôn (bản chất `Location` dạng cây của ERPNext, `is_group`). [SL]
- **Ai dùng:** Admin (sidebar), route còn cho Leader, Land Officer.
- **Góc nhìn HTTT:** Địa bàn là chiều phân quyền và là khóa lọc xuyên suốt (`dia_ban` trên Land Parcel, `location` trên Asset). Mô hình dữ liệu cây (self-reference) vs bảng phẳng: cây cho phép gán quyền một lần ở nút cha. Đánh đổi: truy vấn đệ quy phức tạp hơn bảng phẳng. [SL]
- **30 giây:** "Mỗi xã là một cây địa bàn: xã ở gốc, 17 thôn là lá, mỗi thôn có ranh giới bản đồ. Quyền của cán bộ được gắn vào đây, nên Địa chính Thôn Bình An chỉ thấy đất của thôn đó."

### 3.2 `/users` Người dùng & Phân quyền
Ảnh: `06-users-quantri.png`, form `06b-users-edit-form-lanhdao.png`, `06c-users-edit-form-lanhdao-scrolled.png`. Không tạo user nào.
- **Thấy:** DocType `User`, 5 tài khoản: PAAMS AI Agent (Website User), Quản trị viên PAAMS, Chủ tịch UBND Xã Nam Phước, Cán bộ CSVC, Cán bộ Địa chính (System User). Cột: Họ và tên, Email đăng nhập, Đang kích hoạt (Có), Loại tài khoản, Thao tác.
- **Form sửa (mở xem, không lưu):** Thông tin tài khoản (Đang kích hoạt), Email, Tên, Họ và tên, Ngôn ngữ, mục "Vai trò & Quyền" chỉ có ô "Nhóm vai trò" (Role Profile, đang trống), Số điện thoại, Đặt mật khẩu mới.
- **Giới hạn quan trọng:** giao diện này KHÔNG hiện danh sách Role thật của user và KHÔNG có chỗ xem/gán User Permission địa bàn. Để chứng minh "gán role + địa bàn" phải vào Frappe Desk (`http://nam-phuoc.localhost:8080/app/user/...`, `/app/user-permission`), tôi không chụp phần đó. Địa bàn của từng user chỉ gián tiếp thấy qua nhãn "Thôn Bình An"/"Thôn Hà Nam" ở sidebar (mục 2). Vì vậy kịch bản "chụp gán role + User Permission" chưa có ảnh trực tiếp. [CẦN KIỂM: Desk có hiện đúng role/User Permission hay không]
- **Ý nghĩa:** `PAAMS AI Agent` là user riêng quyền chỉ đọc (role `PAAMS AI`), Website User, không đăng nhập giao diện; để AI không có quyền ghi vào chứng từ.
- **Góc nhìn HTTT:** thành phần "Con người + Quy trình" của HTTT; quyền tối thiểu cho tác nhân AI (least privilege). Phương án thay thế: SSO/LDAP của xã (tập trung danh tính) so với tài khoản cục bộ từng site. Đánh đổi: tài khoản cục bộ đơn giản, nhưng 20 xã thì 20 nơi quản trị tài khoản. [SL]
- **30 giây:** "Quản trị viên tạo tài khoản, gán vai trò và địa bàn. Chú ý tài khoản `paams-ai`: AI cũng là một người dùng, với quyền chỉ đọc, nên dù AI nhầm cũng không sửa được hồ sơ."

### 3.3 `/settings` Tham số & Chính sách (PAAMS Settings, chỉ xem)
Ảnh: `07-settings-quantri.png`, phần AI: `07b-settings-ai-section-quantri.png`. Không bấm "Lưu cấu hình".
- **Thanh trạng thái:** "Chế độ: On-Premise Local", "Gateway sẵn sàng", "T1: qwen3:1.7b (Đang chạy)", "T2: qwen2.5:1.5b (Dự phòng)".
- **Quỹ đất 5%:** Mốc thông báo hết hạn HĐ 90 ngày; cảnh báo 60; khẩn cấp 30; cảnh báo đất trống chưa đấu giá 90; mốc nhắc điều chỉnh CPI 57 (tháng).
- **Tài sản & Bảo trì:** Nhắc lịch bảo trì trước 15 ngày; Ngưỡng kế hoạch bảo trì lớn 50000000 (`big_plan_threshold`, 50 triệu: kế hoạch vượt ngưỡng phải Lãnh đạo duyệt).
- **Kiểm kê:** Chu kỳ "Theo quý"; ngày kích hoạt 15.
- **AI:** bật chatbot nội bộ (đánh dấu); Chế độ vận hành AI (`ai_mode`) = "On-Premise Local (Ollama)" (lựa chọn khác: "Cloud Hybrid (Gemini + Groq)"); Model AI Local qwen3:1.7b; Timeout AI Gateway 100 giây; Model Embedding gemini-embedding-001; Ngưỡng tin cậy RAG 0,35; Số lượt hội thoại nhớ 6. Ô "Tên Model LLM" và "Địa chỉ AI Gateway" đang để trống.
- **Vì sao có:** các ngưỡng nghiệp vụ nằm trong dữ liệu (Single DocType) để quản trị viên đổi không cần sửa mã; scheduler đọc ngưỡng này để quyết định "cái gì, khi nào" cảnh báo (tầng 1 tất định).
- **Ai dùng:** chỉ `PAAMS Admin` (đã chứng minh Lãnh đạo và Địa chính bị chặn).
- **Góc nhìn HTTT:** tham số hóa quy tắc vận hành (configuration over code). Chọn `ai_mode` ở cấu hình chứ không hardcode: On-Premise giữ dữ liệu cá nhân trong xã (Luật Bảo vệ dữ liệu cá nhân 2025, Nghị định 356/2025/NĐ-CP [CẦN KIỂM điều khoản cụ thể]), Cloud Hybrid cho chất lượng cao hơn nhưng phải che PII. Đánh đổi: model local 1.7B nhỏ, chậm (timeout 100 s), kém chính xác hơn cloud.
- **30 giây:** "Mọi ngưỡng nghiệp vụ là dữ liệu, không phải code: 90/60/30 ngày cảnh báo hợp đồng, ngưỡng 50 triệu cho kế hoạch bảo trì lớn. Đây cũng là nơi chọn chế độ AI: đang chạy On-Premise, mô hình chạy trong máy của xã, dữ liệu không ra ngoài."

### 3.4 `/legal-policies` Chính sách pháp lý (PAAMS Legal Policy)
Ảnh: `08-legal-policies-quantri.png`, form `08b-legal-policy-form-fine-cap.png`. Chỉ mở xem, không lưu.
- **Thấy 11 bản ghi**, cột: Mã hồ sơ, Mã chính sách, Giá trị, Căn cứ pháp lý, Hiệu lực từ ngày, Đang áp dụng, Kiểu dữ liệu. Ví dụ: `MAX_LEASE_YEARS`=10.0 (Đ.179 K.3 LĐĐ 31/2024/QH15), `CPI_CYCLE_YEARS`=5 (Đ.32 NĐ 103/2024), `MAX_AUCTION_FEE_PCT`=10.0 (Đ.56 46/VBHN-BNNMT), `DEPOSIT_MIN_PCT`=5 / `DEPOSIT_MAX_PCT`=20, `RECOVERY_NOTICE_DAYS`=60, `ABANDON_FIX_DAYS`=60, `COMMUNE_FINE_CAP_IND`=250000000, `COMMUNE_FINE_CAP_ORG`=500000000 (73/2026/VBHN-NĐ-BNNMT), `RICE_MAX_LOWER_PCT`=20, `RICE_MAX_DEPTH_CM`=120 (59/VBHN-BNNMT). Tất cả "Hiệu lực từ 2026-01-01", "Đang áp dụng: Có".
- **Form:** Mã chính sách, Giá trị, Kiểu dữ liệu, Căn cứ pháp lý, URL văn bản, Hiệu lực từ ngày (bắt buộc), Hiệu lực đến ngày (`effective_to`, trống = đang có hiệu lực), Đang áp dụng.
- **Vì sao không hardcode luật:** luật đất đai đổi theo mốc (tài liệu nêu mốc 01/03/2027 và 01/07/2027 [CẦN KIỂM nội dung]); nếu số 250 triệu nằm trong code thì mỗi lần luật đổi phải phát hành lại phần mềm cho từng xã. Tách ra thành dữ liệu có `effective_from/effective_to` cho phép giữ nhiều phiên bản và tra đúng quy định theo ngày phát sinh hồ sơ (một vụ vi phạm 2026 vẫn xét theo luật 2026 dù nay đã có luật mới). Mỗi giá trị kèm căn cứ pháp lý và URL để truy vết.
- **Ai dùng:** Admin quản trị; Leader xem được (route cho phép).
- **Lệch tài liệu:** mô tả màn ghi "2026 → 01/03/2027 → 01/07/2027" nhưng dữ liệu chỉ có phiên bản 2026-01-01, chưa có bản ghi nào cho 2027 và cột "Hiệu lực đến ngày" không hiện trong bảng (chỉ trong form). Tính năng "sẵn sàng", chưa có phiên bản thứ hai để demo. Xem mục 7.
- **Góc nhìn HTTT:** quản trị quy tắc kinh doanh (business rule) tách khỏi mã; tương tự bảng tham chiếu có hiệu lực (temporal table). Phương án khác: hardcode (nhanh, sai khi luật đổi), rule engine (Drools, quá nặng). Chốt bảng tham chiếu có phiên bản vì đủ cho vài chục tham số. Đánh đổi: phải tra theo ngày hiệu lực mỗi lần, và người nhập phải tự bảo đảm không chồng khoảng hiệu lực (tôi không thấy ràng buộc ở UI [CẦN KIỂM]).
- **30 giây:** "Luật không nằm trong mã. 250 triệu, 10 năm, phí đấu giá 10% là dòng dữ liệu, có điều luật, có ngày hiệu lực. Khi Nghị định mới có hiệu lực, quản trị viên thêm dòng mới với ngày hiệu lực, không phải sửa phần mềm."

### 3.5 `/audit-logs` Nhật ký kiểm toán
Ảnh: `09-audit-logs-quantri.png`, form `09b-audit-log-form.png`, hộp xác nhận xóa `09c-audit-log-delete-prompt.png`.
- **Thấy 3 bản ghi:** AUD-2026-000003 (Administrator, `DEMO_SEED_NP`, 2026-12-12 17:31:53), AUD-2026-000002 và 000001 (`LAND_RECOVERY_SUBMITTED`, PAAMS Land Recovery, TH-2026-0002 / TH-2026-0001). Cột: Mã hồ sơ, Người thực hiện, Thời điểm, Hành động, Loại hồ sơ, Mã hồ sơ liên quan. Dòng mô tả "chống sửa/xóa ở tầng PostgreSQL Trigger".
- **Thử bất biến qua UI:** giao diện VẪN hiện nút "Tạo mới", nút sửa (bút) và nút xóa (thùng rác) trên từng dòng; bấm xóa hiện hộp "Xoá AUD-2026-000003? Hành động này sẽ xóa bản ghi khỏi cơ sở dữ liệu Frappe." (ảnh 09c). Tôi chủ ý DỪNG ở hộp xác nhận (bấm Hủy), không bấm "Xoá" và không bấm "Lưu thay đổi", vì nếu trigger không hoạt động thì sẽ mất bản ghi seed (quy tắc cấm sửa/xóa seed). Vậy KHÔNG có bằng chứng trực quan rằng thao tác bị chặn.
- **Bằng chứng gián tiếp bất biến:** mã `paams/paams/paams_core/setup/install.py` hàm `ensure_audit_immutability_trigger` cài trigger `trg_paams_audit_immutable` (BEFORE UPDATE OR DELETE trên `tabPAAMS Audit Log`, ném `RAISE EXCEPTION 'PAAMS Audit Log is immutable: ...'`), chạy ở `after_install` và `after_migrate`; tương tự cho `PAAMS AI Footprint`. Trigger có thật trong DB của site hay không: tôi không kiểm (truy cập DB bị chặn trong phiên này). [CẦN KIỂM]
- **Ý nghĩa cột:** ai (`actor`), làm gì (`event_type`), lúc nào (`event_time`), trên chứng từ nào (`reference_doctype`, `reference_name`). Hồ sơ `DEMO_SEED_NP` do seeder tạo; hai bản ghi còn lại do thao tác trình duyệt vụ thu hồi.
- **Lệch giao diện:** trong form sửa của AUD-2026-000003 ô "Thời điểm" hiển thị `dd/mm/yyyy, --:--` (trống) dù danh sách có giá trị 2026-12-12 17:31:53.939726; có thể do định dạng micro giây của datetime-local. Cũng có huy hiệu "Dự thảo" ở form dù đây không phải chứng từ submit.
- **Góc nhìn HTTT:** nhật ký bất biến là kiểm soát phát hiện (detective control) và bằng chứng pháp lý. Chặn ở tầng DB (trigger) mạnh hơn chặn ở tầng ứng dụng vì kể cả mã ứng dụng lỗi hoặc admin Frappe cũng không sửa được; nhưng superuser PostgreSQL có thể gỡ trigger, nên chuẩn hơn là kết hợp chuỗi băm/đẩy log ra hệ thống ngoài. Phương án khác: append-only ở tầng app (dễ vượt qua), WORM storage/ledger DB (an toàn cao, đắt). Đánh đổi: trigger cũng chặn cả sửa sai chính đáng, nên lỗi nhập phải sửa bằng bản ghi bù. [SL]
- **30 giây:** "Mọi thao tác trọng yếu để lại một dòng: ai, làm gì, lúc nào, trên hồ sơ nào. Nút xóa có hiện trên giao diện, nhưng bản ghi được bảo vệ ở tầng cơ sở dữ liệu bằng trigger PostgreSQL, nên giao diện không phải là lớp bảo vệ." (chỉ nói câu cuối sau khi đã kiểm trigger, xem [CẦN KIỂM])

---

## 4. Cô lập hai site: Nam Phước và Duy Xuyên

Ảnh: `01-home-lanhdao-nam-phuoc.png` và `04-home-lanhdao-duy-xuyen.png` (lanhdao@duy-xuyen.local). Cùng cổng 5174, khác hostname.

| Chỉ số | Nam Phước | Duy Xuyên |
|---|---|---|
| Chào | Chủ tịch UBND Xã Nam Phước | Chủ tịch UBND Xã Duy Xuyên |
| Việc cần xử lý | 53 (15 khẩn/quá hạn) | 48 (14 khẩn/quá hạn) |
| Quỹ còn / tổng diện tích | 6.63 ha / 6.80 ha | 6.73 ha / 6.90 ha |
| Hạ tầng: nặng / bảo trì trễ | 4 / 6 | 3 / 5 |
| Vòng hạ tầng | 13 CT: Tốt 5, Nhẹ 4, Nặng 4 | 12 CT: Tốt 4, Nhẹ 5, Nặng 3 |
| Tên thôn trên biểu đồ | Bình An, Duy Vinh, Long Xuyên 2, Triều Châu, Xuyên Đông | An Hòa, Hòa Lâm, Phú Nham Đông, Đông Yên |
| Kiểm kê 2026-Q4 | Thôn Triều Châu, Trà Đông, Phước Xuyên, Vĩnh Nam | Thôn Phú Nham Đông, Phú Lộc, Phú Bông, Trà Châu |
| Bản nhắc AI mới nhất | AI-2026-00012, nguồn AI Gateway | AI-2026-00004, nguồn "Mẫu cố định (Fallback)" |
| Hàng đợi (HD-2026-0021..23) | các thôn Duy Phước/Duy Vinh/Hà Nam | Phú Bông/Phú Lộc/Phú Nham Đông |

**Số liệu giống nhau ở hai site** (do seeder dùng cùng khuôn): 60 thửa, 21 HĐ hiệu lực, thu 217.4 tr (54.6%), quá hạn 18.1 tr, chi bảo trì 30.0 tr, VPHC 1/4, 5 sự cố, 5 thửa lấn chiếm, cùng mã hợp đồng HD-2026-0001.. và cùng hạn. Cần nói thẳng khi demo: số tiền giống vì dữ liệu mô phỏng, KHÔNG phải vì dùng chung DB. Chứng cứ cô lập là phần khác nhau: địa bàn (tên thôn), diện tích, số cảnh báo, tình trạng hạ tầng, bản nhắc AI. Cùng một mã `HD-2026-0001` tồn tại ở cả hai site với địa bàn khác nhau chính là bằng chứng hai CSDL riêng. Tài khoản `lanhdao@nam-phuoc.local` cũng không dùng được ở Duy Xuyên (tài khoản nằm trong DB từng site) [SL: chưa thử đăng nhập chéo].

**Kịch bản 30 giây.** "Đổi tên miền từ nam-phuoc sang duy-xuyen: cùng một mã nguồn, cùng một giao diện, nhưng là một site khác với một cơ sở dữ liệu khác. Tên thôn khác, diện tích khác, số việc cần xử lý 53 so với 48. Hợp đồng HD-2026-0001 có ở cả hai nhưng là hai bản ghi ở hai DB. Một xã lộ lỗi hay bị xóa nhầm không ảnh hưởng xã kia."

**Góc nhìn HTTT.** Multi-tenant: DB-per-site (Frappe) so với shared schema (cột `tenant_id`) và schema-per-tenant. DB-per-site: cô lập cao nhất, sao lưu/khôi phục/xóa theo từng xã, tuân thủ dữ liệu cá nhân dễ chứng minh (dữ liệu xã nào ở DB xã đó), mỗi xã có thể ở phiên bản/tham số khác. Mất: chi phí vận hành tăng theo số xã (mỗi site cần migrate riêng khi nâng cấp), khó báo cáo gộp cấp huyện/tỉnh (phải ETL hoặc API liên site), tốn tài nguyên khi hàng trăm site. Shared schema rẻ và dễ báo cáo gộp nhưng một lỗi lọc `tenant_id` là lộ dữ liệu xã khác. Chốt: với dữ liệu pháp lý và cá nhân cấp xã, hàng chục xã, nên DB-per-site; khi lên hàng trăm/nghìn tenant hoặc cần tổng hợp liên xã thường xuyên thì cân nhắc kho dữ liệu tổng hợp riêng phía trên. [SL]

---

## 5. Danh sách ảnh (thư mục `/Users/anhnon/DUT/HTTT/docs/demo/d/`)

| Ảnh | Nội dung |
|---|---|
| `01-home-lanhdao-nam-phuoc.png` | Dashboard Lãnh đạo Nam Phước |
| `02-sidebar-lanhdao.png`, `02-sidebar-diachinh.png`, `02-sidebar-csvc.png`, `02-sidebar-quantri.png` | Sidebar từng vai trò (kèm trang /home) |
| `02-sidebar-4-vai-tro-canh-nhau.png` | Ghép 4 sidebar cạnh nhau |
| `03-forbidden-csvc-land-leases.png` | csvc@ vào `/land-leases`: bị chặn |
| `03-forbidden-diachinh-users.png`, `-settings.png`, `-audit-logs.png` | diachinh@ vào route quản trị: bị chặn |
| `03-forbidden-lanhdao-users.png`, `-settings.png` | lanhdao@ vào route chỉ Admin: bị chặn |
| `03-lanhdao-audit-logs-allowed.png`, `-legal-policies-allowed.png`, `-locations-allowed.png` | lanhdao@ mở được 3 màn (sidebar không hiện) |
| `04-home-lanhdao-duy-xuyen.png` | Dashboard Duy Xuyên |
| `05-locations-quantri.png` | Danh mục Địa bàn |
| `06-users-quantri.png`, `06b-users-edit-form-lanhdao.png`, `06c-users-edit-form-lanhdao-scrolled.png` | Danh sách user, form sửa (không lưu) |
| `07-settings-quantri.png`, `07b-settings-ai-section-quantri.png` | PAAMS Settings (không đổi) |
| `08-legal-policies-quantri.png`, `08b-legal-policy-form-fine-cap.png`, `08c-legal-policy-form-scrolled.png` | Chính sách pháp lý, form xem |
| `09-audit-logs-quantri.png`, `09b-audit-log-form.png`, `09c-audit-log-delete-prompt.png` | Nhật ký kiểm toán, form xem, hộp xác nhận xóa (đã Hủy) |

Mỗi ảnh có `.txt` text trang đi kèm (một số file `.txt` là bản chụp thô để đối chiếu).

---

## 6. Gợi ý thứ tự demo nhóm này (3 phút)
1. `/home` lanhdao (30 giây). 2. Đổi sang csvc: sidebar thiếu Quỹ đất, gõ `#/land-leases` bị chặn (30 giây). 3. quantri: `/settings` (ngưỡng, ai_mode), `/legal-policies` (30 giây mỗi màn). 4. `/audit-logs` (30 giây), chỉ nói trigger sau khi kiểm. 5. Đổi hostname duy-xuyen (30 giây).

---

## 7. Màn lỗi/giới hạn

1. **Dashboard của diachinh@ lỗi (đáng chú ý nhất).** Ảnh `02-sidebar-diachinh.png`: khung đỏ "Không tải được số liệu điều hành. User diachinh@nam-phuoc.local does not have doctype access via role permission for document Asset Maintenance Log". Toàn bộ thẻ KPI về 0 ("0 thửa", "0 đ"), biểu đồ trống "Chưa có dữ liệu trong khoảng này", "Việc cần xử lý (0)". Nghĩa là `get_dashboard_summary` ném lỗi khi vai trò không có quyền đọc `Asset Maintenance Log`, và cả Dashboard của Địa chính sập thay vì chỉ ẩn phần bảo trì. Đây là lỗi/lệch thật; KHÔNG sửa. Khuyến nghị demo: không mở `/home` bằng diachinh@ (hoặc nói đây là lỗi đã biết). csvc@ cũng lỗi tương tự (`02-sidebar-csvc.png`/`.txt`): "User csvc@nam-phuoc.local does not have doctype access via role permission for document PAAMS Land Lease", mọi thẻ về 0 ("0 thửa", "0 tài sản"). Tức Dashboard chỉ chạy được với Lãnh đạo/Admin; hai vai trò cán bộ thấy trang trống kèm lỗi.
2. **Sidebar và route không đồng bộ cho Lãnh đạo.** lanhdao@ mở thẳng được `#/audit-logs`, `#/legal-policies`, `#/locations` dù sidebar giấu nhóm Quản trị. Nếu hội đồng hỏi "Lãnh đạo có quyền xem nhật ký không", đáp: route cho phép xem, sidebar chỉ là gợi ý. Cần xác nhận có chủ ý không. [CẦN KIỂM]
3. **Không chứng minh được bất biến bằng UI.** Giao diện vẫn có nút Tạo/Sửa/Xóa trên Nhật ký kiểm toán; tôi không bấm xóa/lưu để tránh mất bản ghi seed; việc có trigger trong DB của site chưa được xác nhận (truy cập DB bị chặn).
4. **`/users` không hiện Role thật và User Permission.** Form chỉ có "Nhóm vai trò" (Role Profile) trống. Muốn chứng minh gán vai trò + địa bàn phải vào Frappe Desk (chưa chụp).
5. **Legal Policy chỉ có phiên bản 2026-01-01.** Chưa có bản ghi 2027 để minh họa `effective_from/effective_to`, trong khi mô tả màn nhắc 01/03/2027 và 01/07/2027. Cột "Hiệu lực đến ngày" không hiện trong bảng.
6. **Form hiển thị "Dự thảo" và ô "Thời điểm" của audit log trống** (xem 3.5). Huy hiệu "Dự thảo" xuất hiện ở cả form User và Legal Policy (DocType không submit) nên dễ gây hiểu nhầm.
7. **Số liệu giống nhau giữa hai site** (mục 4): cần nói rõ là dữ liệu mô phỏng cùng khuôn.
8. **Settings:** ô "Tên Model LLM" và "Địa chỉ AI Gateway" trống; Model Embedding đang là `gemini-embedding-001` trong khi chế độ là On-Premise. Cần kiểm xem Embedding có gọi ra ngoài cloud ở chế độ on-premise không (ảnh hưởng lời nói "dữ liệu không ra ngoài"). [CẦN KIỂM]
9. **Locations:** hiển thị danh sách phẳng + cột cha, không có cây thu/giãn; tab "Bản đồ ranh giới" không chụp.
10. Cài đặt máy chụp: `lanhdao@nam-phuoc` ở ảnh /home là trang cuộn trong nội bộ, nên ảnh full-page chỉ lấy khung 1600x1000; phần dưới (hàng đợi, kiểm kê, bản nhắc AI) đọc từ file `.txt`.

## 8. Bản ghi DEMO- đã tạo

Không tạo bản ghi nào. Không lưu form, không đổi cài đặt, không xóa/sửa bản ghi seed. (Các bản ghi `AUD-2026-0000xx` là do seeder/phiên khác tạo, không phải của agent này.)
