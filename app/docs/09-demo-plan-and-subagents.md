# 09. Kế hoạch Demo PAAMS và phân công subagent chụp màn hình

> Nguồn: 3 ảnh phân rã `docs/paams/img/01-phan-ra-D1.png`, `02-phan-ra-D2.png`, `03-phan-ra-D3.png`, cùng `app/docs/01..05`, `app/frontend/src/components/nav-items.ts`, `app/paams/paams/demo/seed.py`.
> Trạng thái xác minh: stack Docker đang chạy (UI `:5174`, ERPNext `:8080` trả 200). Màn đăng nhập đã mở được. Chưa xác minh nội dung sau đăng nhập.

## 1. Chức năng chính (theo 3 ảnh phân rã)

| Phân hệ | Nhóm chức năng | Ý nghĩa |
|---|---|---|
| **D1 Quỹ đất công ích 5%** (5 nhóm, 28 chức năng lá) | D1.1 Hồ sơ thửa đất; D1.2 Biến động hiện trạng; D1.3 Hợp đồng cho thuê; **D1.4 Rà soát hạn hợp đồng ★**; D1.5 Pháp lý mở rộng (đấu giá, nguồn gốc, kiểm tra thực địa, xử phạt, thu hồi, bàn giao, bảng giá + hệ số K, nhắc mốc) | Biết từng thửa đất, không bỏ sót hợp đồng sắp hết hạn |
| **D2 Tài sản công** (5 nhóm, 27 chức năng lá) | D2.1 Hạ tầng; D2.2 Thiết bị + tem QR; D2.3 Kế hoạch và thực hiện bảo trì; **D2.4 Rà soát lịch bảo trì ★**; D2.5 Báo sự cố (mở rộng) | Bảo trì theo kế hoạch, không chờ hỏng |
| **D3 Dùng chung** (7 nhóm, 31 chức năng lá) | **D3.1 Rà soát định kỳ ★**; D3.2 AI Agent nhắc việc; D3.3 Hộp thư/việc cần xử lý; D3.4 Tài liệu số; D3.5 Dashboard + phê duyệt Lãnh đạo; D3.6 Quản trị hệ thống; D3.7 Hỏi đáp RAG (mở rộng) | Lớp điều hành, tự động và AI |

Ba chức năng ★ là lõi đề bài: D1.4, D2.4, D3.1. Đây là trọng tâm demo. AI Agent (D3.2) chỉ quyết định nhắc thế nào. Quy tắc cố định quyết định nhắc gì. AI lỗi thì gửi bằng mẫu cố định.

## 2. Ai dùng

| Tác nhân | Role | Việc chính |
|---|---|---|
| Cán bộ địa chính | `PAAMS Land Officer` | Lập thửa đất, hợp đồng, biến động, kiểm tra, kiểm kê. Không tự duyệt |
| Cán bộ cơ sở vật chất | `PAAMS Asset Officer` | Công trình, thiết bị, QR, điều chuyển, bảo trì, sự cố |
| Lãnh đạo UBND xã | `PAAMS Leader` | Duyệt ký hợp đồng, duyệt thanh lý, duyệt kế hoạch bảo trì lớn, ký xử phạt, xem dashboard |
| Quản trị viên | `PAAMS Admin` | Tài khoản, phân quyền địa bàn, tham số, chính sách pháp lý, nhật ký kiểm toán |
| Hệ thống (scheduler) | không có login | Quét hạn, tạo việc, kiểm tra SHA-256 |
| AI Agent | `PAAMS AI` | Chỉ đọc + tạo Digest, qua AI Gateway che PII |

## 3. Vòng đời nghiệp vụ quan trọng

1. **Hợp đồng thuê đất** (workflow): `Dự thảo` → `Chờ duyệt ký` (Cán bộ địa chính trình) → `Hiệu lực` (Lãnh đạo duyệt) → `Hết hạn` hoặc `Chờ duyệt thanh lý` → `Thanh lý` → `Lưu trữ`. Lãnh đạo trả lại: về `Dự thảo`. Từ chối thanh lý: về `Hiệu lực`. Mỗi thửa chỉ 1 hợp đồng hiệu lực. Thanh lý cần nợ = 0 và có biên bản bàn giao đã submit.
2. **Cảnh báo hạn hợp đồng** (D1.4): còn ≤ 90 ngày thông báo, ≤ 60 cảnh báo, ≤ 30 khẩn cấp, quá hạn báo Lãnh đạo. Mỗi hợp đồng, mỗi mức chỉ một việc (`dedup_key`). Hợp đồng kết thúc thì việc tự đóng.
3. **Thửa đất**: pháp lý (`Active_5Percent_Fund`, `Origin_Unverified`, `Converted_Public_Facility`) tách khỏi hiện trạng (`Vacant_Clean`, `Leased`, `Encroached_*`, `Expired_Unreturned`). Biến động có biên bản. `Asset Conversion` sinh công trình bên tài sản.
4. **Đấu giá → hợp đồng**: bảng giá × hệ số K → giá khởi điểm → phiên đấu giá (cần ≥ 2 người hợp lệ) → công nhận kết quả → hợp đồng. Bỏ cọc: tịch thu cọc, cấm đấu giá.
5. **Bảo trì**: `Chờ thực hiện` → `Đang thực hiện` → `Hoàn thành`; dời lịch về `Chờ thực hiện` với ngày mới; hủy từ `Chờ thực hiện`. Hoàn thành tự sinh đợt kế tiếp. Cảnh báo ≤ 15 ngày và trễ hạn là kết quả quét, không phải trạng thái.
6. **Sự cố** (D2.5): tiếp nhận → xác minh (cần sửa / không / trùng) → cần sửa thì sinh đợt bảo trì đột xuất, chảy vào luồng 5.
7. **Kiểm kê định kỳ** (D3.1): đến ngày, hệ thống tự lập 1 đợt/kỳ/địa bàn, gom đất + công trình + thiết bị, nhắc cán bộ; ghi `Khớp` / `Sai lệch` / `Không tìm thấy`; báo cáo cho Lãnh đạo.
8. **Việc rà soát** (`PAAMS Review Task`): `Mở` → `Đang xử lý` → `Đã xong` / `Bỏ qua` (bắt buộc lý do).

## 4. Bảng tài khoản

Mật khẩu mọi tài khoản demo: `paams_user_123`. Quản trị Frappe: `Administrator` / `admin`. Hai site, cùng bộ tài khoản (đổi `<site>`).

| Tài khoản | Role | Dùng để demo |
|---|---|---|
| `lanhdao@nam-phuoc.local` | Leader | Dashboard, phê duyệt, xử phạt, dấu vết AI. **Đăng nhập đầu tiên** |
| `diachinh@nam-phuoc.local` | Land Officer | Toàn bộ Quỹ đất 5% |
| `csvc@nam-phuoc.local` | Asset Officer | Toàn bộ Tài sản công |
| `quantri@nam-phuoc.local` | Admin + System Manager | Quản trị, nhật ký kiểm toán |
| `paams-ai@nam-phuoc.local` | `PAAMS AI` (mật khẩu `paams_ai_readonly_123`) | Chỉ cho tiến trình AI, không demo bằng UI |
| `*@duy-xuyen.local` | như trên | Site thứ 2: chứng minh cô lập dữ liệu giữa hai xã |

URL: cả hai site dùng chung cổng UI `5174`, chọn site theo hostname. Nam Phước `http://nam-phuoc.localhost:5174/#/login`. Duy Xuyên `http://duy-xuyen.localhost:5174/#/login`. ERPNext Desk: `http://<site>.localhost:8080`. Cả hai đã kiểm tra trả 200.

Lưu ý: sidebar ẩn theo role. Cán bộ địa chính không thấy nhóm Quản trị. Chính điều này là điểm demo phân quyền.

## 5. Quy trình demo đề xuất (≈ 25–30 phút)

| # | Phút | Vai | Màn | Thông điệp | Góc nhìn HTTT (nói gì với hội đồng) |
|---|---|---|---|---|---|
| 0 | 2 | Cả hai | Giới thiệu 3 ảnh phân rã, 5 module | Phạm vi, 3 chức năng ★ | Nỗi đau → mục tiêu thiết kế → build vs buy (mục 8.1). Một nguồn dữ liệu duy nhất | |
| 1 | 3 | Lãnh đạo | `/home` | Dashboard: đất, hợp đồng sắp hết hạn, thu NSNN, bảo trì | Tầng giao tiếp (`paams-ui`) tách khỏi ERP gốc; KPI đọc thẳng từ CSDL, không nhập tay |
| 2 | 6 | Địa chính | `/land-parcels` → `/land-leases` | Tạo thửa, tạo hợp đồng nháp, trình ký. Workflow | Mô hình dữ liệu: pháp lý tách hiện trạng; 1 thửa 1 hợp đồng hiệu lực; kiểm soát nội bộ 1 (docstatus) |
| 3 | 2 | Lãnh đạo | Hàng đợi phê duyệt | Duyệt ký. Thửa tự chuyển `Leased` | Tầng 3 con người quyết định; phân quyền kép Vai trò × Địa bàn (nguyên tắc 4) |
| 4 | 4 | Địa chính | `/review-tasks` | ★ D1.4: việc 90/60/30/quá hạn, dedup | Tầng 1 quy tắc tất định; nguyên tắc 2 và 3: máy nhắc, người quyết; mỗi mốc một việc |
| 5 | 4 | CSVC | `/infra`, `/equipment`, `/maintenance-*` | Công trình, tem QR, lịch bảo trì, ★ D2.4 | Tái dùng ERPNext Assets (58% hạng mục kế thừa); `Asset` + Custom Field thay vì xây lại |
| 6 | 3 | CSVC | `/incidents` | Sự cố → đợt bảo trì đột xuất | Một luồng cảnh báo, không hai hệ thống chồng chéo |
| 7 | 3 | Địa chính | `/inventory-campaigns` | ★ D3.1 kiểm kê định kỳ | Dynamic Link gom đất + tài sản vào một đợt; unique (địa bàn, kỳ) chống lập trùng |
| 8 | 4 | Lãnh đạo | `/ai-assistant`, `/ai-chat`, `/ai-footprint` | AI nhắc việc, hỏi đáp có trích dẫn, che PII, dấu vết | AI chỉ là "thư ký ngôn ngữ": 4 lớp bảo vệ; kịch bản 6 bước (mục 8.4) |
| 9 | 3 | Admin | `/users`, `/audit-logs`, `/legal-policies` | Phân quyền địa bàn, nhật ký bất biến | Nguyên tắc 5: nhật ký chống sửa ở tầng DB; Legal Policy có hiệu lực theo ngày, không hardcode luật |
| 10 | 2 | Địa chính | Thử vào trang cấm | Quyền bị chặn đúng role | Chứng minh quyền chặn ở backend, không chỉ ẩn menu |

## 6. Phân công subagent theo sidebar

Chia theo nhóm sidebar. Năm agent, mỗi agent một tài khoản, một phiên trình duyệt riêng.

| Agent | Tài khoản | Màn (route) | Số màn |
|---|---|---|---|
| **A1 Đất: lõi** | `diachinh@` | `/land-parcels`, `/land-status`, `/land-lessees`, `/land-leases`, `/land-handovers` | 5 |
| **A2 Đất: pháp lý** | `diachinh@` + `lanhdao@` | `/land-auctions`, `/land-price-tables`, `/land-k-factors`, `/land-origin-reviews`, `/land-inspections`, `/land-recovery`, `/land-compliance` | 7 |
| **B Tài sản công** | `csvc@` | `/infra`, `/condition-assessments`, `/equipment`, `/asset-movements`, `/maintenance-plans`, `/maintenance-logs`, `/incidents` | 7 |
| **C Rà soát & AI** | `diachinh@` + `lanhdao@` | `/review-tasks`, `/inventory-campaigns`, `/ai-chat`, `/ai-assistant`, `/ai-footprint`, `/documents` | 6 |
| **D Tổng quan + Quản trị** | `lanhdao@`, `quantri@` | `/home`, `/locations`, `/settings`, `/legal-policies`, `/audit-logs`, `/users` | 6 |

Mỗi agent làm, cho mỗi màn:
1. Chụp màn danh sách. Ghi cột, bộ lọc, nút.
2. Bấm tạo mới. Chụp form. Với mỗi trường: ý nghĩa, bắt buộc hay không, vì sao có (ràng buộc pháp lý hoặc nghiệp vụ nào), trường nào chỉ đọc hoặc bị khóa quyền.
3. Tạo một bản ghi mẫu bằng dữ liệu giả. Chụp bản ghi sau lưu. Ghi hệ thống tự sinh gì (mã đặt tên, trạng thái, bản ghi liên quan, việc rà soát, thông báo).
4. Chụp thử một lỗi chặn (vi phạm ràng buộc). Đây là điểm ăn tiền khi demo.
5. Ghi hành động cần quyền cao hơn (Leader).
6. Thêm mục "Góc nhìn HTTT" cho mỗi màn: màn này thuộc lớp kiến trúc nào, DocType nào, ràng buộc/kiểm soát nội bộ nào (mục 8.3), thay thế được bằng phương án nào, đánh đổi gì.
7. Xuất `docs/demo/<agent>/NN-<route>.png` và `docs/demo/<agent>/README.md` gồm: mục đích màn, ai dùng, tạo mới chứa gì và vì sao, kịch bản nói 30 giây.

Ràng buộc chung cho mọi agent: chỉ chạy trên `nam-phuoc.localhost:5174` và `duy-xuyen.localhost:5174`, chỉ dùng tài khoản demo ở mục 4, dữ liệu tạo thêm đặt tiền tố `DEMO-` để dọn sau, không sửa mã nguồn, không đụng bản ghi seed có sẵn ngoài việc xem.

## 7. Rủi ro cần xử lý trước

- **Trình duyệt trong app chỉ có một ngăn.** Năm agent song song sẽ giẫm nhau (phiên đăng nhập chung). Giải pháp: mỗi agent tự chạy Chrome headless riêng với `puppeteer-core` trỏ tới `/Applications/Google Chrome.app`, lưu PNG ra đĩa. Cần cài `puppeteer-core` vào thư mục tạm (tải gói npm nhỏ, không tải Chromium).
- Ảnh chụp bằng công cụ trình duyệt trong app chỉ trả cho agent xem, không lưu file. Nếu cần PNG đưa vào tài liệu/slide thì bắt buộc dùng cách trên.
- Phase 7 trong `05-implementation-progress.md` ghi "đã sửa code, chưa chạy test". Có thể có màn lỗi. Agent phải báo màn lỗi riêng, không tự sửa.
- Dữ liệu seed gồm cảnh báo 90/60/30/quá hạn. Chạy lại seed nếu dashboard trống.

## 8. Kết hợp góc nhìn Hệ thống Thông tin (từ cẩm nang IS của nhóm)

### 8.1 Mạch thuyết phục mở đầu demo (2 phút)
Bốn nấc: (1) nỗi đau cấp xã: hồ sơ phân tán lệch thực địa, hạn hợp đồng và bảo trì bị động, hồ sơ pháp lý dày đối chiếu tay; (2) mục tiêu thiết kế: một nguồn dữ liệu, toàn vẹn và truy vết, AI trên dữ liệu đã phân quyền; (3) build vs buy: tự xây tốn nền tảng, SaaS đóng khó sửa theo luật đất 5%, chọn Frappe/ERPNext + `app paams`; (4) giá trị: kế thừa 58% hạng mục (tính theo số hạng mục, không phải giờ công), 0 phí bản quyền theo người dùng, mỗi xã một Site + một DB.
Trong demo, mỗi bước ở mục 5 gắn lại về một nấc này.

### 8.2 Năm lớp kiến trúc: chỉ vào đâu khi demo
| Lớp | Thành phần | Khi nào chỉ ra |
|---|---|---|
| Giao tiếp | `paams-ui` React | Bước 1 |
| Cổng vào | NGINX `:8080`, Socket.IO | Đổi hostname `nam-phuoc` ↔ `duy-xuyen`: cùng mã, khác site, khác DB |
| Ứng dụng | Frappe/ERPNext + `app paams` (5 module) | Bước 2, 3 |
| Dữ liệu | PostgreSQL 16 + pgvector, volume `sites` | Bước 8 (RAG), bước 9 (audit) |
| Nền + AI | Scheduler → redis-queue → RQ workers → AI Gateway `:8090` → LLM | Bước 4, 8 |

### 8.3 Năm nguyên tắc kiểm soát nội bộ: mỗi agent phải bắt được ít nhất một ví dụ trên màn
1. Chứng từ đã duyệt bất biến (`docstatus`): thử sửa hợp đồng đã `Hiệu lực`, ghi lại thông báo chặn.
2. Máy nhắc, người quyết: scanner chỉ sinh `PAAMS Review Task`, không tự gia hạn/thanh lý.
3. Mỗi việc, mỗi mốc một đầu việc (`dedup_key`); tự đóng khi hợp đồng kết thúc.
4. Phân quyền kép Vai trò × Địa bàn: đăng nhập `csvc@` không thấy nhóm Quỹ đất; Địa chính thôn này không thấy thôn kia.
5. Chống sửa trộm: SHA-256 cho tệp, trigger DB chặn UPDATE/DELETE trên `PAAMS Audit Log` và `PAAMS AI Footprint`.

### 8.4 Kịch bản AI (bước 8): 6 bước, AI chỉ làm 2
Câu hỏi mẫu (Lãnh đạo): "Thửa THUA-00030 hiện có ai đang thuê, hợp đồng nào và giá thuê bao nhiêu?"
1. Backend kiểm quyền (AI chưa chạy). 2. LLM hiểu ý định, đề xuất công cụ chỉ đọc. 3. Backend tự truy vấn PostgreSQL. 4. Backend che PII thành `[PII_1]`, `[CCCD_1]`. 5. LLM diễn đạt kèm `[E1]`. 6. Backend hậu kiểm số liệu và mã hồ sơ rồi giải mã; lệch thì bỏ câu AI, hiện Thẻ dữ liệu gốc.
Demo thêm 3 ca chặn: (a) `csvc@` hỏi đất 5%; (b) hỏi mã thửa không tồn tại; (c) câu ngoài phạm vi. Sau đó mở `/ai-footprint` thấy cả ba bản ghi, bất biến.
Hai chế độ: Cloud Hybrid (che PII, Gemini → Groq → Thẻ CSDL) và On-Premise (Ollama, khóa cloud). Cần cho thấy chế độ hiện tại trong `PAAMS Settings`.

### 8.5 Tám câu phản biện: gắn màn demo làm bằng chứng
| Câu hỏi | Màn minh họa |
|---|---|
| Nỗi đau lấy từ đâu | Nói thẳng chưa khảo sát xã thật; nguồn thứ cấp; dữ liệu demo là mô phỏng |
| 58% có phải tiết kiệm 58% công | Màn `/infra`, `/equipment` (Asset tái dùng) |
| Vì sao không tự code | Workflow hợp đồng, `docstatus` |
| Lộ dữ liệu lên cloud | `/ai-chat` + `/ai-footprint` (`pii_masked_count`) |
| AI bịa số | Ca hậu kiểm lệch số |
| Mất mạng/AI 429 | Tắt gateway, `/ai-assistant` vẫn gửi mẫu cố định |
| Vì sao PostgreSQL + pgvector | RAG có trích `#page=NN` ở `/ai-chat` |
| Nhân rộng 20 xã | Đổi hostname sang `duy-xuyen`, số liệu khác |

### 8.6 Điểm cần xác minh trước khi nói trước hội đồng
- Các con số và đường dẫn báo chí 2025–2026 trong cẩm nang IS là tài liệu nhóm cung cấp, tôi **chưa kiểm** từng link. Mở thử các link và ngày tháng trước khi đưa lên slide.
- Cẩm nang gọi dữ liệu là "UBND Xã A", `xa-a.localhost`. Hệ thống thật dùng `nam-phuoc.localhost` và `duy-xuyen.localhost`. Thống nhất cách gọi khi nói.
- Mã mẫu `THUA-00030`, `HD-2026-0019`, tên người thuê và CCCD trong ví dụ AI có tồn tại trong seed của site đang chạy hay không: chưa kiểm. Agent C phải tìm một thửa thật có hợp đồng hiệu lực để thay.
- Cẩm nang nói "10 công cụ chỉ đọc" và Gemini/Groq/Ollama: đối chiếu với `app/ai-gateway/providers.py` và `PAAMS Settings` thực tế trước khi khẳng định.
- `05-implementation-progress.md` Phase 7 ghi chưa chạy test: nguyên tắc 1–5 chỉ được tuyên bố sau khi agent chứng kiến chúng hoạt động trên màn.
