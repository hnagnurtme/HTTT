# Kịch bản demo PAAMS (bản hợp nhất)

Nguồn: 5 README của agent A1, A2, B, C, D trong `docs/demo/*/README.md`, mọi chi tiết dưới đây là điều agent **đã thấy trên màn** (có ảnh), không phải điều tài liệu thiết kế nói. Khi cần số liệu hoặc tên trường chi tiết, mở README tương ứng.

Môi trường: `http://nam-phuoc.localhost:5174/#/login` (và `duy-xuyen.localhost:5174` cho phần cô lập site). Mật khẩu mọi tài khoản demo: `paams_user_123`.

## 0. Đọc trước 5 phút

### 0.1 Tài khoản dùng

| Tài khoản | Dùng cho |
|---|---|
| `lanhdao@nam-phuoc.local` | Dashboard, duyệt, xử phạt, thu hồi, hỏi AI, footprint. Thấy toàn xã |
| `diachinh@nam-phuoc.local` | Thửa, biến động, hợp đồng nháp, việc rà soát. **Chỉ thấy Thôn Bình An** |
| `csvc@nam-phuoc.local` | Công trình, thiết bị, bảo trì, sự cố. **Chỉ thấy Thôn Hà Nam** |
| `quantri@nam-phuoc.local` | Quản trị, bảng giá, hệ số K |

### 0.2 Lưu ý khi demo (cập nhật 2026-12-13, sau đợt sửa lỗi)

Bản ghi lỗi gốc (A1, A2, B, C, D) đã được xử lý như bảng dưới. Cột "Đã kiểm" cho biết đã bấm thật trên giao diện hay chỉ có test.

| # | Điểm cũ | Hiện tại | Đã kiểm |
|---|---|---|---|
| 1 | Địa chính bấm "Phê duyệt / Kích hoạt" làm hợp đồng thành `Hiệu lực` | Đã sửa. Hợp đồng có nút workflow; Địa chính chỉ thấy "Trình duyệt ký", Lãnh đạo mới có "Phê duyệt & Ký HĐ". Backend cũng chặn. **Có thể demo live** | Bấm thật trên `HD-2026-0027` (Dự thảo → Chờ duyệt ký → Hiệu lực) |
| 2 | `/home` lỗi với `diachinh@`, `csvc@` | Đã sửa. Trang mở được, ô nào không đủ quyền thì trả 0 kèm danh sách `restricted_doctypes` | Mở thật không lỗi; số KPI mới đọc qua API |
| 3 | Tạo mới ở `/asset-movements`, `/maintenance-plans` | **Chưa chắc.** Bảng `assets` đã có trình nhập dòng; kế hoạch bảo trì không có bảng công việc trên form. **Vẫn không bấm Tạo mới**, chỉ mở danh sách | Chưa thử lưu thật |
| 4 | Câu RAG pháp lý bằng `qwen3:1.7b` | **Chưa đổi.** Giới hạn của model nhỏ. Không dùng làm ca thành công | Không áp dụng |
| 5 | Form đấu giá "Thành công" | Form đã có bảng người tham gia. **Chưa tạo ca thành công qua form**, nên vẫn ưu tiên ca "Không thành" và ca bị chặn | Mới thấy ô nhập dòng; chưa lưu |
| 6 | Sửa/Xóa ở `/audit-logs`, `/ai-footprint` | Đã sửa. Nút Tạo/Sửa/Xóa đã ẩn, form chỉ đọc. Trigger DB chặn `UPDATE`/`DELETE` đã được test xác nhận | Test backend; chưa mở màn bằng `quantri@` |
| 7 | `__user` ở "Người đánh giá" / "Người báo cáo" | Đã sửa cho form, không cần xóa ô nữa | Chỉ có test đơn vị; chưa tạo thử `/condition-assessments`, `/incidents` |

**Còn nên tránh:** điểm 3, 4, 5 và Tạo mới ở các form chưa kiểm (điểm 7).

### 0.3 KHÔNG khẳng định khi trả lời hội đồng

| Câu nên tránh | Vì sao | Nói thay bằng |
|---|---|---|
| "Nhật ký không sửa/xóa được ở tầng CSDL" | Đã xác nhận trigger có trong DB site: `UPDATE`/`DELETE` bị chặn, UI đã ẩn nút | Có thể nói, kèm "đã kiểm trên site `nam-phuoc`" (chưa kiểm site `duy-xuyen`) |
| "Dữ liệu không rời mạng nội bộ" | `/settings` đang `On-Premise` nhưng model embedding là `gemini-embedding-001` | "Chế độ chat là Ollama nội bộ; embedding cần cấu hình lại để khép kín" |
| "Hệ thống chặn ở backend" cho phân quyền menu/route | `RequireRole` chặn ở React. Quyền thật ở Frappe, bằng chứng gián tiếp là các lỗi `does not have doctype access` | Tách rõ hai tầng |
| "Hai xã có dữ liệu khác nhau" | Hai site dùng cùng khuôn seed (60 thửa, 21 HĐ). Chỉ khác tên thôn, diện tích, vài số | "Dữ liệu mô phỏng cùng khuôn; chứng cứ DB riêng là `HD-2026-0001` tồn tại ở cả hai với địa bàn khác" |
| Quy trình hợp đồng "có nút Trình ký, Duyệt" | Đã có nút và đã bấm thật. Chỉ chưa thử nhánh "Trả lại sửa" | Có thể nói và demo live; không nói đã thử đủ mọi nhánh |
| Ngưỡng/hệ số pháp lý "đã chuẩn" | Docs Phase 7 ghi chưa có chuyên gia pháp lý xác nhận | "Mô phỏng theo luật, cần xác nhận pháp lý" |
| Tên "Tạ Văn Khải / CCCD 048083001019" | Là ví dụ trong `app/docs/08`, không khớp dữ liệu thật | Dùng `THUA-00030`, người thuê Lâm Xuân Hùng, HĐ `HD-2026-0019`, 10.300.000 đ/năm |

### 0.4 Trước giờ demo (15 phút)

- [ ] Mở `/home` bằng `lanhdao@`, **ghi lại số liệu hiện tại**. Các bản ghi `DEMO-` do agent tạo trước đó đã được xóa (2026-12-13); hiện chỉ còn bộ dữ liệu workflow `DEMO-WF` (xem mục 6). Số liệu có thể lệch kịch bản vài đơn vị: đọc theo màn, đừng đọc theo văn bản.
- [ ] Quyết định giữ hay xóa bộ `DEMO-WF` (mục 6). Giữ thì nói rõ đó là dữ liệu thử.
- [ ] Mở sẵn 4 cửa sổ riêng (hoặc profile) cho 4 tài khoản, để không phải đăng nhập lại giữa chừng.
- [ ] Mở sẵn `duy-xuyen.localhost:5174` với `lanhdao@duy-xuyen.local`.
- [ ] Kiểm AI Gateway còn chạy (hỏi thử `THUA-00030` bằng `lanhdao@`).
- [ ] Có sẵn các ảnh dự phòng (mục 7) nếu màn không tải.

## 1. Dòng thời gian (≈ 35 phút; bản 20 phút ở mục 5)

| # | Phút | Vai | Màn | Ý chính |
|---|---|---|---|---|
| 0 | 2 | Cả hai | Slide | Mạch thuyết phục |
| 1 | 3 | Lãnh đạo | `/home` | Dashboard đọc từ CSDL |
| 2 | 2 | 4 vai | Sidebar + URL cấm | Phân quyền kép |
| 3 | 6 | Địa chính | `/land-parcels`, `/land-status`, `/land-leases` | Hồ sơ, biến động, hợp đồng |
| 4 | 4 | Lãnh đạo | `/land-auctions`, `/land-recovery`, `/land-compliance` | Luật tự tính, tự chặn |
| 5 | 3 | Địa chính | `/review-tasks` | ★ D1.4 |
| 6 | 5 | CSVC | `/infra`, `/equipment`, `/incidents`, `/maintenance-logs` | ★ D2.4 một luồng |
| 7 | 2 | Địa chính | `/inventory-campaigns` | ★ D3.1 |
| 8 | 5 | Lãnh đạo | `/ai-chat`, `/ai-assistant`, `/ai-footprint`, `/documents` | AI là thư ký ngôn ngữ |
| 9 | 3 | Quản trị | `/settings`, `/legal-policies`, đổi hostname | Cô lập site |
| 10 | 2 | Cả hai | Chốt | Build vs buy, hạn chế còn lại |

## 2. Từng bước: làm gì, nói gì, chỉ vào đâu

### Bước 0. Mở đầu (2 phút)
Nói theo 4 nấc trong `app/docs/09-demo-plan-and-subagents.md` mục 8.1: nỗi đau cấp xã, mục tiêu thiết kế, build vs buy (Frappe/ERPNext, không tự xây, không mua SaaS đóng), giá trị. Nói thẳng nhóm chưa khảo sát xã thật, dữ liệu là mô phỏng.

### Bước 1. Dashboard Lãnh đạo (3 phút) `lanhdao@` → `/home`
- Chỉ: KPI quỹ đất, hợp đồng, thu NSNN, hàng đợi việc (53 việc lúc seed).
- Nói: "Mọi con số đọc từ CSDL của chính xã này lúc tải trang. Hệ thống nhắc, Chủ tịch quyết. AI chỉ soạn bản nhắc, không tự gia hạn hay thanh lý."
- HTTT: lớp giao tiếp → ứng dụng → dữ liệu; TPS + MIS/DSS nhẹ; tính sống từ CSDL, chấp nhận được ở quy mô một xã, cần bảng tổng hợp khi lớn.
- Ảnh: `d/01-home-lanhdao-nam-phuoc.png`.

### Bước 2. Phân quyền kép (2 phút)
- Chỉ ảnh ghép `d/02-sidebar-4-vai-tro-canh-nhau.png`. CSVC không có nhóm Quỹ đất. Địa chính không có Quản trị. Chỉ Lãnh đạo/Admin thấy "Dấu vết AI".
- Live: đăng nhập `csvc@`, gõ `#/land-leases` → khung "Không có quyền truy cập". Chỉ nhãn địa bàn góc trên (CSVC chỉ ở Thôn Hà Nam).
- Nói: "RBAC theo role nhân với lọc theo địa bàn. Chặn menu ở React; quyền dữ liệu thật ở Frappe." (nói rõ hai tầng)
- Phương án khác: RBAC thuần (số role phình theo thôn), ABAC đầy đủ (tốn công).

### Bước 3. Quỹ đất lõi (6 phút) `diachinh@`
1. `/land-parcels` (1,5′): danh sách (Địa chính chỉ thấy Bình An). Tạo thửa mẫu hoặc **nhập trùng tờ/thửa** để thấy chặn ngay. Hiện trạng ô bị khóa. *Script:* "Hệ thống tự cấp mã THUA, đặt đất ở trạng thái sạch và khóa không cho cấp sổ đỏ. Muốn đổi hiện trạng phải lập phiếu biến động có lý do."
2. `/land-status` (1,5′): thử đổi hiện trạng thửa đang có hợp đồng hiệu lực → chặn. Phiếu nháp chưa làm đất đổi gì; chỉ khi kích hoạt mới đổi và tự mở hồ sơ xác minh nguồn gốc (ảnh 17, 21).
3. `/land-leases` (3′): **có thể làm live** đoạn workflow (UI đã có nút; xem mục 8). Ảnh dưới đây là dự phòng. Ảnh 24 (thiếu đấu giá bị chặn), 27–29 (Dự thảo → Chờ duyệt ký → Hiệu lực), 30–31 (hiệu lực bị khóa), 33 (chỉ trường phụ lục CPI còn sửa được), 34 (nhảy cóc sang thanh lý bị chặn). Ảnh thanh lý còn nợ kỳ thu: tra mục 4 của `a1/README.md`. Live được: lỗi thiếu đấu giá, mở `HD-2026-0026` đang `Hiệu lực`.
   *Script:* "Ba bước: dự thảo, chờ duyệt ký, hiệu lực. Có hiệu lực xong thửa tự chuyển Đang cho thuê, hợp đồng khóa, chỉ còn trường phụ lục CPI sửa được. Thanh lý khi còn kỳ thu chưa nộp thì bị chặn."
   *Thành thật:* "Nút Trình ký/Duyệt trên giao diện còn thiếu, đang là việc cần hoàn thiện."
- HTTT: chứng từ đã duyệt bất biến (`docstatus`), 1 thửa 1 hợp đồng hiệu lực, pháp lý tách hiện trạng.

### Bước 4. Pháp lý tự tính, tự chặn (4 phút) `lanhdao@`
Chọn **2 trong 3**, đừng cố làm hết:
- **Đấu giá** `/land-auctions`: giá khởi điểm tự tính 65.000 × 1,05 × 1.000 m² = 68,25 triệu. Nhập phí 10 triệu → bị chặn vì vượt trần 10%. Chọn "Thành công" khi < 2 người → chặn (BR-L07). Ảnh `a2/01-land-auctions-*`.
- **Thu hồi** `/land-recovery`: thông báo 39 ngày → chặn (< 60). Nhập đúng: chi phí đầu tư còn lại 30 triệu, tổng chi trả 38 triệu, bồi thường về đất luôn 0. Submit → quỹ đất thửa giảm 600 → 400 m².
- **Xử phạt** `/land-compliance` (ca đẹp nhất): cùng thửa Phường, mức cơ bản 150 triệu: Đ.13 nhân đôi 300 triệu và chuyển tỉnh (vượt trần 250); Đ.18 giữ 150 triệu. Thửa chưa rõ nguồn gốc thì Lãnh đạo ký cũng bị chặn (BR-L01).
- Nói: "Quy tắc pháp lý là mã, không phải lời nhắc. Hằng số nằm trong `PAAMS Legal Policy` có hiệu lực theo ngày, không hardcode."
- Thành thật: ngưỡng chưa được chuyên gia pháp lý xác nhận; bảng khung phạt chưa có, mức cơ bản nhập tay.

### Bước 5. ★ D1.4 Rà soát hạn hợp đồng (3 phút) `diachinh@` → `/review-tasks`
- Chỉ: việc 90/60/30/quá hạn. `HD-2026-0001..0004` quá hạn đã báo Lãnh đạo (`escalated_to_leader`); `HD-2026-0018` còn 78 ngày mức Thông báo. Địa chính thấy 6 việc, Lãnh đạo thấy 53.
- Live: đóng `RT-2026-00005` **không chọn outcome** → chặn; chọn "Đề xuất cho thuê tiếp" → đóng được. (Việc này agent C đã đổi sang Đã xong; chọn việc khác còn mở.)
- Nói: "Mỗi hợp đồng, mỗi mức chỉ một việc nhờ `dedup_key`. Máy nhắc, người quyết: không bao giờ tự gia hạn hay thanh lý."
- Thành thật: không có liên kết mở hồ sơ gốc, không lọc theo mức độ; seed không có việc "đất trống > 90 ngày".

### Bước 6. ★ D2.4 Tài sản và bảo trì (5 phút) `csvc@`
1. `/infra` (1′): công trình là Asset của ERPNext + Custom Field (tái dùng, không xây lại). Mức xuống cấp bị khóa, chỉ đổi bằng phiếu đánh giá.
2. `/equipment` (1′): nhập trùng serial → chặn, chỉ ra thiết bị đang giữ. Thanh lý bằng `csvc@` → chặn; chỉ Lãnh đạo thanh lý được (tách nhiệm vụ). Tem QR: ảnh `b/03h` (dựng lại từ API, **không phải Print Format**, không nói "in tem tại chỗ").
3. **Ca chính, 3 phút:** `/incidents`: ghi sự cố mức Cao → chọn "Cần sửa chữa" → hệ thống sinh đợt bảo trì đột xuất `ACC-AML-2026-00017` và việc Khẩn cấp `RT-2026-00054`; submit đợt → việc tự chuyển Đã xong và đợt kế tiếp `ACC-AML-2026-00018` tự sinh. Ảnh `b/08*`, `b/07k`.
   Thêm trong `/maintenance-logs`: dời lịch không ghi lý do → chặn; có lý do → được.
   *Script:* "Cùng một luồng với bảo trì định kỳ, không có hệ thống cảnh báo thứ hai. Máy sinh việc, người quyết định có sửa hay không."
- Thành thật: đợt đột xuất có hạn 01/03/2027 và loại Preventive (lệch kỳ vọng), việc rà soát không có người phụ trách; đợt đã dời lịch không submit được.
- Kế hoạch lớn: kể bằng ảnh (75 triệu vượt ngưỡng 50 triệu, CSVC kích hoạt bị chặn, Lãnh đạo duyệt: `b/06h–06j`).

### Bước 7. ★ D3.1 Kiểm kê định kỳ (2 phút) `/inventory-campaigns`
- Chỉ: đợt `KK-Thôn Xuyên Tây-2026-Q4` đã làm 77,78%, 3 sai lệch; đợt Bình An 8 tài sản chưa kiểm. Tên đợt chứa địa bàn + kỳ nên không lập trùng; gom thửa, công trình, thiết bị vào một danh sách.
- Thành thật: form React không hiện bảng con tài sản nên **không ghi Khớp/Sai lệch/Không tìm thấy được từ UI**. Chỉ trình bày kết quả có sẵn.

### Bước 8. AI (5 phút) `lanhdao@`
1. `/ai-chat`: hỏi "Thửa THUA-00030 hiện có ai đang thuê, hợp đồng nào và giá thuê bao nhiêu?". Kết quả thật: Thôn Câu Lâu 705 m², `HD-2026-0019`, Lâm Xuân Hùng, 10.300.000 đ/năm, kèm `[E1] [E2]` bấm mở được.
   Đi qua 6 bước: backend kiểm quyền → LLM hiểu ý định → backend truy vấn → backend che PII → LLM diễn đạt → backend hậu kiểm. **AI chỉ làm 2 bước.**
2. Ba ca chặn: `csvc@` hỏi đất 5% → "Bị chặn quyền"; `THUA-99999` → "Thiếu căn cứ" (chưa tới LLM); câu ngoài phạm vi → "Ngoài phạm vi".
3. `/ai-footprint`: 5 dòng (`AIFP-000034…38`), `pii_masked_count` = 1, chỉ lưu hash. Địa chính không mở được màn này.
4. `/ai-assistant`: các bản nhắc đầu là mẫu cố định vì gateway trả 401 → bằng chứng nhánh dự phòng. Bản sau soạn tóm tắt 38 việc, 4 quá hạn.
5. `/documents` (nếu còn giờ): `TL-2026-0009` hash SHA-256 `e5a29cdf…b882bb` khớp `shasum` ngoài hệ thống.
- Nói: "Hệ thống nội bộ là người giữ kho và kiểm soát quy trình; AI là thư ký ngôn ngữ. AI lỗi thì nhắc việc vẫn chạy."
- Thành thật: digest "AI Gateway" hiện ghép câu theo quy tắc, không gọi LLM; fallback của chat chưa chứng kiến (không được tắt container). Không gắn nhiều hồ sơ cho tài liệu được từ UI.

### Bước 9. Quản trị và cô lập site (3 phút) `quantri@`
- `/settings` (chỉ xem): ngưỡng 90/60/30, CPI 57, `big_plan_threshold` 50.000.000, chế độ AI. Chỉ chạm các giá trị đã nêu ở mục 0.3.
- `/legal-policies`: 11 bản ghi, hiệu lực từ 2026-01-01. Nói về `effective_from/effective_to`; **chưa có bản 2027 để minh họa**.
- Đổi hostname `nam-phuoc` → `duy-xuyen`: cùng mã, khác site, khác DB. Việc cần xử lý 53 so với 48; `HD-2026-0001` có ở cả hai ở hai địa bàn khác nhau. Nói thẳng phần giống nhau là do seed cùng khuôn.
- HTTT: DB-per-site vs shared schema; được cô lập, sao lưu theo xã; mất báo cáo gộp cấp huyện, vận hành tăng theo số xã.
- Ảnh dự phòng: `d/` mục 4.

### Bước 10. Chốt (2 phút)
Ba ý: (1) một nguồn dữ liệu, khóa chứng từ, truy vết; (2) máy nhắc, người quyết, AI chỉ nói; (3) tái dùng ERPNext. Rồi nói thẳng **hạn chế còn lại**: mục 4. Nói trước các hạn chế sẽ được điểm tin cậy hơn để hội đồng tự tìm ra.

## 3. Câu hỏi phản biện: màn làm bằng chứng

| Câu hỏi | Trả lời ngắn | Màn |
|---|---|---|
| Nỗi đau lấy ở đâu? | Nguồn thứ cấp 2025–2026 (cần mở lại từng link trước khi trích); chưa khảo sát xã thật; dữ liệu mô phỏng | Slide |
| 58% có phải tiết kiệm 58% công? | Không: tính theo số hạng mục, không phải giờ công | `/infra`, `/equipment` |
| Vì sao không tự code? | Phần khó là toàn vẹn, phê duyệt, khóa chứng từ, phân quyền | Bước 3 |
| Đưa dữ liệu lên cloud có vi phạm? | Che PII trước gateway; chế độ on-premise; **embedding cần kiểm** | Bước 8 |
| AI bịa số? | Hậu kiểm so khớp, lệch thì bỏ câu AI, hiện thẻ CSDL; AI chỉ đọc | Bước 8 ca chặn |
| Mất mạng, AI lỗi? | Nhắc việc về mẫu cố định (đã thấy 401 → mẫu) | `/ai-assistant` |
| Vì sao PostgreSQL + pgvector? | Một DB cho nghiệp vụ và vector, lọc quyền cùng giao dịch | Bước 8 trích `#page=` |
| Nhân rộng 20 xã? | Một mã nguồn, mỗi xã một site/DB | Bước 9 |

## 4. Hạn chế còn lại (nên tự nêu ở bước 10)

Gom từ 5 README, xếp theo mức nghiêm trọng:
1. **Tách quyền:** Địa chính tự "Phê duyệt / Kích hoạt" hợp đồng Dự thảo thành `Hiệu lực`; Địa chính submit được Xác minh nguồn gốc rồi mở khóa xử phạt; trường "Trạng thái phê duyệt" sửa được sau khi hiệu lực.
2. **Nhật ký bất biến chưa chứng minh bằng UI;** nút Sửa/Xóa vẫn hiện.
3. **Dashboard lỗi với cán bộ** (thiếu quyền doctype), chặn route chỉ ở tầng React.
4. **Form React thiếu bảng con:** người đấu giá, tài sản điều chuyển, công việc bảo trì, tài sản kiểm kê, hồ sơ liên kết tài liệu.
5. **Không có nút Workflow** (Trình ký, Duyệt) và không có nút in tem QR.
6. **Đấu giá** không kiểm Bảng giá/Hệ số K khớp thửa (seed `DG-2026-0002` dùng K của Bình An cho thửa Mỹ Hòa); lý do không thành hiện mã thô.
7. **Xử phạt** chưa có luồng "chuyển tỉnh" riêng, chưa có bảng khung phạt.
8. Cột Trạng thái ở danh sách hiện theo `docstatus` (mọi trạng thái workflow thành Dự thảo/Đã duyệt); hợp đồng seed `HD-2026-0001` quá hạn vẫn `Hiệu lực`.
9. Lỗi hiển thị: `UniqueViolation` thô khi trùng CCCD, nhiều lỗi quyền bằng tiếng Anh, `__user` ở hai form.
10. Danh sách movements, plans, logs không giới hạn theo Thôn Hà Nam (chưa rõ thiết kế hay thiếu User Permission).
11. `/users` không hiện role thật và User Permission (phải vào Frappe Desk, chưa chụp).
12. `lanhdao@` mở được `#/audit-logs`, `#/legal-policies`, `#/locations` dù sidebar không hiện nhóm Quản trị.

## 5. Bản rút gọn 20 phút

Giữ: bước 0 (1′), 1 (2′), 2 (1,5′), 3 chỉ `/land-leases` (3′, live hoặc ảnh dự phòng), 4 chỉ **xử phạt** (2′), 5 (2′), 6 chỉ **sự cố → bảo trì** (3′), 8 chỉ `/ai-chat` + ca chặn + `/ai-footprint` (3′), 10 (2′). Bỏ: kiểm kê, tài liệu, cô lập site (chỉ nói miệng).

## 6. Bản ghi `DEMO-` (cập nhật 2026-12-13)

Các bản ghi `DEMO-` do 5 agent tạo trước đó (A1, A2, B, C, D) **đã được xóa** khỏi site `nam-phuoc.localhost` ngày 2026-12-13, kèm bản sao lưu trước khi xóa. Dữ liệu seed gốc còn nguyên. Ảnh chụp và README trong `a1`, `a2`, `b`, `c`, `d` vẫn nhắc tới các mã cũ (ví dụ `HD-2026-0026`): chỉ dùng làm ảnh dự phòng, không mở lại các mã đó trên site.

Nhật ký kiểm toán và dấu vết AI không xóa được (trigger DB chặn), nên còn lại các dòng nhắc tới mã đã xóa.

Bộ dữ liệu dựng riêng để bấm workflow Dự thảo → Hiệu lực, tất cả ở Thôn Bình An, tiền tố `DEMO-WF`:

| Loại | Bản ghi |
|---|---|
| Thửa | `THUA-00128` (nay `Leased`) |
| Người thuê | `NT-2026-00032`, `NT-2026-00033` |
| Đấu giá | `DG-2026-0006` (thành công, đã submit, 2 người tham gia) |
| Hợp đồng | `HD-2026-0027` (đã đi hết chuỗi, đang `Hiệu lực`) |

Muốn demo lại chuỗi từ Dự thảo thì cần một hợp đồng nháp mới trên thửa trống có đấu giá thành công; hợp đồng `HD-2026-0027` đã ở `Hiệu lực`. Muốn dọn bộ này: Hủy hợp đồng và phiên đấu giá trước, rồi xóa hợp đồng, đấu giá, người thuê, thửa theo thứ tự đó.

## 7. Ảnh dự phòng (mở khi màn không tải)

| Chủ đề | Ảnh |
|---|---|
| Sidebar 4 vai trò | `d/02-sidebar-4-vai-tro-canh-nhau.png` |
| Workflow hợp đồng | `a1/24`, `27`, `28`, `30`, `31`, `33`, `34`, `46` (`-land-leases-*`; 46 là lỗ hổng, chỉ dùng để nói hạn chế) |
| Đấu giá tự tính + chặn | `a2/01-land-auctions-form-filled`, `-err-fee-over-10pct`, `-err-less-than-2-bidders` |
| Xử phạt ×2 / Đ.18 / chuyển tỉnh | `a2/07-land-compliance-record-phuong-x2-escalate`, `-record-d18-no-x2`, `-err-leader-submit-over-cap-escalate` |
| Sự cố → bảo trì đột xuất | `b/08e`, `08f`, `07k` |
| AI 6 bước | `c/18-ai-chat-lanhdao-thua30-1`, `c/19-ai-chat-csvc-chan-dat-5-1`, `c/21`, `22`, `23` (footprint) |
| So sánh 2 site | `d/` mục 4 |

Danh sách ảnh đầy đủ nằm ở mục "Ảnh" của mỗi màn trong README. Ảnh được tạo bằng Chrome headless; số ảnh: A1 68, A2 63, B 61, C 35, D 26.

## 8. Cập nhật sau khi sửa lỗi (2026-12-13)

Các điểm sau trong kịch bản trước đây đã khác, hãy thao tác theo hiện trạng mới:
- Form hợp đồng có nút workflow (Trình duyệt ký, Phê duyệt & Ký HĐ, Trả lại sửa, Đề xuất Thanh lý, ...). Nút "Phê duyệt / Kích hoạt" chung không còn cho hợp đồng. Địa chính chỉ thấy "Trình duyệt ký", Lãnh đạo mới có "Phê duyệt & Ký HĐ".
- Trường "Trạng thái phê duyệt" chỉ đọc. Cột Trạng thái trong danh sách hiện trạng thái workflow; hợp đồng quá hạn có chip "Quá hạn".
- Dashboard `/home` không còn lỗi với Địa chính và CSVC.
- Địa chính không submit được Xác minh nguồn gốc; Lãnh đạo submit.
- Nhật ký kiểm toán và AI Footprint chỉ đọc, không có Tạo/Sửa/Xóa.
- Form có bảng con (ví dụ người tham gia đấu giá): thêm và xóa dòng.
- Thiết bị có "In tem QR"; việc cần xử lý có cột "Hồ sơ gốc" và lọc mức độ; Locations dạng cây Xã → Thôn.
