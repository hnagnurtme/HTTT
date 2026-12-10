# Hình 3. Phân rã chức năng D3: Chức năng dùng chung

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.

![Phân rã chức năng D3: 7 nhóm, 31 chức năng lá, D3.1 cốt lõi, D3.7 mở rộng, dải ranh giới AI Agent](img/03-phan-ra-D3.png)

## 1. Ảnh này trả lời câu hỏi gì

Những chức năng nào phục vụ chung cả đất đai (D1) và tài sản (D2), vì sao có AI Agent, và AI được phép làm gì. 7 nhóm, 31 chức năng lá.

## 2. Cách đọc ảnh

Cùng bố cục với Hình 1 và 2. D3.1 là nhóm cốt lõi ★ (cam). D3.7 nét đứt là mở rộng. Thẻ xanh ngọc "AI Agent" chỉ xuất hiện ở D3.2. Dải đáy: bảng ranh giới AI Agent (xanh = được làm, đỏ = không được làm) và quy tắc chính.

## 3. Giải thích chi tiết

| Nhóm | Vai trò |
|---|---|
| D3.1 Rà soát tài sản định kỳ ★ (6) | Theo quý hoặc năm, mỗi kỳ một đợt cho mỗi phường/xã; gom đất, công trình, thiết bị; nhắc cán bộ địa chính; ghi kết quả khớp / sai lệch / không tìm thấy; báo cáo |
| D3.2 AI Agent nhắc việc (4) | Gom việc, xếp ưu tiên, soạn nội dung (AI Agent); D3.2.4 gửi mẫu cố định khi AI lỗi (Hệ thống) |
| D3.3 Hộp thư và việc cần xử lý (5) | Nơi cán bộ nhận và xử lý việc rà soát từ D1.4, D2.4, D3.1 |
| D3.4 Tài liệu số hóa (4) | Tải lên, gắn vào hồ sơ, kiểm tra toàn vẹn, xem |
| D3.5 Theo dõi và phê duyệt của lãnh đạo (5) | Bảng tổng quan và phê duyệt |
| D3.6 Quản trị hệ thống (5) | Đăng nhập, tài khoản, phân quyền, tham số, nhật ký kiểm toán |
| D3.7 Tra cứu hồ sơ hỏi đáp (2, mở rộng) | Hỏi đáp tiếng Việt có trích dẫn; từ chối khi không có căn cứ |

## 4. Quyết định thiết kế và lý do

**4.1 Vì sao chia theo đối tượng/dịch vụ chứ không theo người dùng.** D3 phục vụ nhiều vai trò (cán bộ, lãnh đạo, quản trị). Chia theo người dùng sẽ lặp lại các chức năng giữa các cột. Chia theo dịch vụ dùng chung (nhắc việc, hộp thư, tài liệu, báo cáo, quản trị) cho mỗi nhóm một mục đích rõ, và mỗi dịch vụ tái sử dụng được ở D1 và D2. Đây là nguyên tắc tách lớp dùng chung khỏi lớp nghiệp vụ trong kiến trúc nhiều tầng.

**4.2 Vì sao D3.1 đặt ở dùng chung.** Danh mục rà soát gồm cả thửa đất (D1), công trình và thiết bị (D2). Đặt vào D1 hoặc D2 thì phải duplicate hoặc để phân hệ này phụ thuộc phân hệ kia. Đặt ở D3, D3.1 chỉ đọc D1 và D2 (D3.1.3), còn D1 và D2 không biết đến nó: phụ thuộc một chiều. Đánh đổi: D3 trở thành chỗ phụ thuộc vào cả hai domain, phải nhóm dữ liệu cho gọn. Đây vẫn là chức năng cốt lõi ★ nên cột D3.1 đặt đầu tiên và tô cam.

**4.3 Vì sao nhóm rà soát ★ tách khỏi nhóm hồ sơ.** Cùng lý do với D1.4 và D2.4: rà soát là chức năng tự chạy theo lịch, tác nhân Hệ thống, đầu ra là việc/đợt, khác với nhóm hồ sơ do con người thao tác. Ba nhóm ★ (D1.4, D2.4, D3.1) cùng một mẫu: quét theo lịch → tạo việc không trùng → nhắc → cán bộ xử lý → tự đóng. D3.3 là đầu thu chung của cả ba.

**4.4 Vì sao cảnh báo không phải trạng thái.** Mức cảnh báo (90/60/30 ngày, 15 ngày) tính từ ngày hạn, không do người xác lập. D3.3.4 chỉ có trạng thái việc (Mở → Đang xử lý → Đã xong / Bỏ qua có lý do), không có trạng thái của hợp đồng hay đợt bảo trì. Ngưỡng nằm ở D3.6.4 (cấu hình), nên đổi ngưỡng không đổi vòng đời.

**4.5 Ranh giới AI Agent.** AI được đọc hồ sơ trong địa bàn được phép, gom, xếp ưu tiên, soạn nhắc, đề xuất. AI không được quyết định mốc hạn, bỏ qua việc, gia hạn, thanh lý, đổi trạng thái hợp đồng, hay sửa hồ sơ. Lý do: (a) quy tắc cố định cho kết quả lặp lại được và kiểm toán được, LLM thì không; (b) hành vi gây hậu quả pháp lý phải do người có thẩm quyền; (c) rủi ro dữ liệu cá nhân (Luật Bảo vệ dữ liệu cá nhân 2025) nên quyền đọc của AI bị giới hạn theo địa bàn. D3.2.4 bảo đảm hệ thống nhắc việc không phụ thuộc AI: AI lỗi vẫn gửi mẫu cố định. Phương án khác: để AI quyết định mức cảnh báo (linh hoạt hơn nhưng không giải thích được, rủi ro bỏ sót). Điều kiện đổi: chỉ khi có đánh giá chất lượng và người duyệt kết quả. [SL]

**4.6 D3.7 là mở rộng.** Hỏi đáp có trích dẫn thuộc nhóm AI nhưng không nằm trong yêu cầu bắt buộc; D3.7.2 (từ chối khi không có căn cứ) là chốt chống bịa. Nét đứt cho biết có thể cắt.

Theo lý thuyết HTTT: D3.3, D3.5 giống MIS/báo cáo; D3.6 thuộc kiểm soát truy cập và an toàn; D3.2 và D3.7 mở rộng HTTT sang hỗ trợ ra quyết định (DSS) ở mức nhắc/hỏi đáp, không thay người ra quyết định.

## 5. Truy vết về đề bài

| Yêu cầu đề bài | Phần tử trong ảnh |
|---|---|
| Tự động nhắc rà soát tài sản định kỳ cho cán bộ địa chính ★ | D3.1 (D3.1.2, D3.1.4) |
| "ERP + AI": AI nhắc việc | D3.2 |
| AI không quyết định thay quy tắc | Dải đáy, cột "không được làm" |
| Nhắc việc không phụ thuộc AI | D3.2.4 |
| Hộp thư, việc cần xử lý | D3.3 |
| Tài liệu số hóa, toàn vẹn | D3.4 |
| Lãnh đạo theo dõi, phê duyệt | D3.5 |
| Phân quyền theo mảng và địa bàn; nhật ký không sửa | D3.6.3, D3.6.5 |
| Hỏi đáp (mở rộng) | D3.7 |

## 6. Rủi ro, giả định, câu hỏi mở

- Đa số lá D3.3 có tác nhân "Mọi cán bộ": vẫn phải phân quyền theo địa bàn khi xem (D3.6.3).
- Dữ liệu gửi cho AI phải che thông tin cá nhân (xem mục kiến trúc, Hình 7). Phụ thuộc phiên bản và dịch vụ LLM ngoài: [CẦN KIỂM].
- D3.7 cần dữ liệu tài liệu đã số hóa tốt (D3.4); chất lượng truy hồi chưa kiểm chứng.

## 6b. Mức cài đặt trong app `paams` (rà soát 12/2026)

Sơ đồ là phân rã nghiệp vụ, không đổi. Bảng dưới chỉ ghi các lá mà giao diện React chưa phủ.

| Lá | Hiện trạng | Ghi chú |
|---|---|---|
| D3.3.1, D3.3.2 Hộp thư, đánh dấu đã đọc | Dùng Desk | Thông báo là `Notification Log` của Frappe, xem và đánh dấu đã đọc ở chuông thông báo trên Desk. React chưa có hộp thư; trang `/review-tasks` phủ D3.3.3, D3.3.4. |
| D3.5.1–D3.5.4 Bảng tổng quan | Một phần | Trang chủ React dùng `get_dashboard_summary`. Các báo cáo trong `paams_core/reports.py` đã whitelist nhưng chưa có màn hình; xem chi tiết trên Desk (Report View). |
| D3.5.5 Phê duyệt | Dùng workflow | Duyệt ký, duyệt thanh lý hợp đồng và duyệt kế hoạch bảo trì lớn qua Workflow của Frappe. |
| D3.7 Hỏi đáp (mở rộng) | Chưa làm xong | Có `paams.ai.rag.search_chunks` (lọc quyền theo địa bàn, từ chối khi điểm thấp), nhưng embedding còn là hash cục bộ, chưa có bước LLM soạn câu trả lời và chưa có giao diện. |

## 7. Câu hỏi phản biện thường gặp

<details><summary>1. Sao không để D3.1 trong D1 vì cán bộ địa chính nhận nhắc?</summary>
Vì danh mục gồm cả D2. Đặt ở D1 thì D1 phụ thuộc D2 (hoặc ngược lại). Ở D3 thì phụ thuộc một chiều.
</details>

<details><summary>2. Sao không cho AI tự quyết mức khẩn cấp?</summary>
Mức khẩn cấp là quy tắc theo ngày, cần lặp lại được và kiểm toán được. AI chỉ xếp ưu tiên trong tập việc đã được quy tắc sinh ra.
</details>

<details><summary>3. AI lỗi thì sao?</summary>
D3.2.4 gửi mẫu cố định. Cảnh báo không bao giờ phụ thuộc AI.
</details>

<details><summary>4. D3 có phải "thùng rác" cho chức năng không biết xếp đâu?</summary>
Không. Mỗi nhóm là một dịch vụ dùng chung có ít nhất hai nơi dùng (D1 và D2). Chức năng chỉ một domain dùng thì ở lại domain đó.
</details>

## Nguồn

- `require/README.md` mục 5 (D3), mục 6.
- `docs/paams/_dac-ta-chung.md` mục 1, 3 (mapping D3), mục 4.
- Lý thuyết HTTT: BFD, TPS/MIS/DSS, kiến trúc nhiều tầng, kiểm soát truy cập.
