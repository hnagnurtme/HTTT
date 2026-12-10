# Hình 1. Phân rã chức năng D1: Quản lý Quỹ đất công ích 5%

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.

![Phân rã chức năng D1: 5 nhóm, 28 chức năng lá, nhóm D1.4 đánh dấu sao, nhóm D1.5 mở rộng nét đứt](img/01-phan-ra-D1.png)

## 1. Ảnh này trả lời câu hỏi gì

PAAMS phần đất đai làm những gì, chia thành mấy nhóm, nhóm nào là yêu cầu cốt lõi, và ai thực hiện từng chức năng. Đây là sơ đồ phân rã chức năng nghiệp vụ (Business Function Diagram, BFD) của D1: một gốc, 5 nhóm, 28 chức năng lá. 20 lá ở D1.1–D1.4 là yêu cầu của đề bài; 8 lá ở D1.5 là mở rộng pháp lý mà app `paams` đã cài. Nó là đầu vào cho bảng mapping gap (Hình 4) và cho danh sách DocType.

## 2. Cách đọc ảnh

- Đọc từ trên xuống: hộp tối là phân hệ (D1) → hộp có vạch cam trên đầu là nhóm chức năng (D1.1–D1.4) → các hộp lá xếp dọc dưới mỗi nhóm (D1.x.y), nối bằng đường vuông góc kiểu org-chart.
- Hộp viền cam, nền kem, có ★: nhóm cốt lõi (D1.4) và các lá của nó. Hộp nét đứt là mở rộng, ngoài yêu cầu đề bài (nhóm D1.5).
- Thẻ dưới tên lá là tác nhân: viền xám = người (Cán bộ địa chính, Lãnh đạo), cam = Hệ thống tự chạy. D1 không có AI Agent.
- Dải đáy: vòng đời hợp đồng (ô nền cam là bước chờ Lãnh đạo duyệt) và bốn quy tắc then chốt của D1.

## 3. Giải thích chi tiết

| Nhóm | Vai trò | Ghi chú đọc ảnh |
|---|---|---|
| D1.1 Hồ sơ thửa đất (4 lá) | Danh bạ thửa đất: thêm, sửa có ghi vết, tra cứu, xem hồ sơ | Lãnh đạo chỉ xem (D1.1.3, D1.1.4) |
| D1.2 Biến động hiện trạng đất (3 lá) | Đổi hiện trạng (đang cho thuê, đất trống, bị lấn chiếm, sử dụng công cộng) kèm lý do bắt buộc | D1.2.1 là thao tác ghi, D1.2.2–D1.2.3 là xem/thống kê |
| D1.3 Hợp đồng cho thuê đất (7 lá) | Toàn bộ vòng đời hợp đồng từ lập dự thảo đến chu kỳ mới | D1.3.1 lập từ kết quả đấu giá; D1.3.2 cán bộ trình, Lãnh đạo duyệt ký; D1.3.5 cần Lãnh đạo duyệt; một thửa một hợp đồng hiệu lực |
| D1.4 Rà soát hạn hợp đồng ★ (6 lá) | Quét hằng ngày, phân mức, tạo việc, leo thang (nhắc lại mỗi tuần khi quá hạn), xử lý, tự đóng | 5/6 lá do Hệ thống; chỉ D1.4.5 do cán bộ làm |
| D1.5 Xử lý pháp lý quỹ đất (8 lá, mở rộng) | Đấu giá, xác minh nguồn gốc, kiểm tra thực địa, vi phạm, thu hồi, bàn giao mặt bằng, bảng giá và hệ số K, nhắc mốc pháp lý | Ngoài đề bài; D1.5.1 là đầu vào bắt buộc của D1.3.1 |

Vòng đời hợp đồng (workflow "Vòng đời hợp đồng" trong app `paams`): Dự thảo → Chờ duyệt ký → Hiệu lực → Hết hạn, hoặc Chờ duyệt thanh lý → Thanh lý → Lưu trữ. Lãnh đạo có thể trả lại (Chờ duyệt ký → Dự thảo) hoặc từ chối thanh lý (Chờ duyệt thanh lý → Hiệu lực). Mốc 90/60/30 ngày là kết quả rà soát của D1.4 (≤ 90 thông báo, ≤ 60 cảnh báo, ≤ 30 khẩn cấp, qua hạn là quá hạn), không nằm trong vòng đời.

## 4. Quyết định thiết kế và lý do

**4.1 Vì sao chia theo đối tượng quản lý (thửa đất, biến động, hợp đồng, rà soát) mà không chia theo người dùng.** Cán bộ địa chính làm gần như mọi thứ, nên chia theo người dùng chỉ ra một cột "cán bộ" khổng lồ và một cột "lãnh đạo" nghèo nàn. Chia theo đối tượng khớp với cách một HTTT tổ chức dữ liệu: mỗi nhóm xoay quanh một thực thể (thửa, sự kiện biến động, hợp đồng, việc rà soát) và có vòng đời riêng, nên dễ ánh xạ thành DocType, và quyền theo vai trò chỉ cần một ma trận tác nhân x nhóm. Phương án khác (chia theo quy trình đầu-cuối) trùng lặp nhiều chức năng giữa các quy trình. Đánh đổi: một tình huống nghiệp vụ trải qua nhiều nhóm, phải đọc thêm luồng. [SL]

**4.2 Vì sao nhóm rà soát ★ (D1.4) tách khỏi nhóm hồ sơ và hợp đồng.** Rà soát là chức năng của Hệ thống chạy theo lịch, không phải thao tác của người dùng lên một hồ sơ. Nó có nhịp (hằng ngày), tác nhân (Hệ thống) và đầu ra (việc rà soát) khác hẳn D1.3. Tách ra thì (a) chức năng đề bài yêu cầu hiện rõ trên cây, dễ truy vết và nghiệm thu; (b) logic rà soát đọc hợp đồng nhưng không sửa hợp đồng, nên ràng buộc "không tự gia hạn, tự thanh lý" thành ranh giới rõ giữa hai nhóm; (c) cùng mẫu có thể dùng lại cho D2.4. Theo lý thuyết, D1.1–D1.3 gần với xử lý giao dịch (TPS), D1.4 gần với hệ thông tin quản lý (MIS) vì sinh cảnh báo cho người quản lý.

**4.3 Vì sao cảnh báo 90/60/30 không phải trạng thái.** Trạng thái của hợp đồng là sự thật nghiệp vụ do con người xác lập (ký, thanh lý). Mức cảnh báo là đại lượng tính từ ngày hết hạn và ngày hôm nay, đổi mỗi ngày mà không có ai làm gì. Nếu nhét vào trạng thái: máy sẽ tự đổi trạng thái hợp đồng (vi phạm ràng buộc), số trạng thái nhân lên, và đổi ngưỡng phải sửa quy trình. Để ngoài, chỉ cần tính lại từ ngày hết hạn và ngưỡng cấu hình. Đánh đổi: phải có thêm thực thể "việc rà soát" để lưu mức đã báo, đổi lại chống trùng (mỗi hợp đồng, mỗi mức một việc).

**4.4 Vì sao thêm bước "Chờ duyệt" vào vòng đời.** Ký hợp đồng cho thuê và thanh lý trước hạn là quyết định có hậu quả pháp lý và tài chính. Tách quyền: cán bộ lập và trình, Lãnh đạo duyệt. Hai trạng thái chờ duyệt làm điểm kiểm soát hiện rõ trong dữ liệu (ai trình, ai duyệt, lúc nào), thay vì chỉ là thói quen ngoài hệ thống. Đánh đổi: thêm một bước chờ, hợp đồng chậm hiệu lực nếu lãnh đạo chưa duyệt. Phương án khác (cán bộ tự kích hoạt, lãnh đạo ký giấy) không để lại vết trong HTTT. [SL]

**4.5 Vì sao D1.5 là nhóm mở rộng riêng.** Đề bài chỉ yêu cầu quản lý thửa, hợp đồng và rà soát hạn. Khi cài theo Luật Đất đai 2024, hợp đồng thuê đất công ích chỉ được lập từ phiên đấu giá thành công hoặc văn bản chấp thuận cho thuê không đấu giá, nên hệ thống cần thêm các chức năng pháp lý. Gom chúng vào một nhóm nét đứt giữ cây đề bài nguyên vẹn, đồng thời cho thấy D1.3.1 lấy đầu vào từ đâu. Các lần quét CPI, đất trống, nợ tiền thuê, hạn 60 ngày (D1.5.8) dùng lại cơ chế việc rà soát của D1.4 nhưng không phải yêu cầu ★.

**4.6 Chọn nhỏ gọn.** D1.3.4 chỉ theo dõi tiền thuê, không kết nối kho bạc: giữ ranh giới phạm vi theo đề bài. Cảnh báo cho lãnh đạo (D1.4.4) tách thành lá riêng để leo thang có điều kiện (quá hạn mà chưa thanh lý) hiện rõ.

## 5. Truy vết về đề bài

| Yêu cầu đề bài (README) | Phần tử trong ảnh |
|---|---|
| Nắm chắc từng thửa đất | D1.1, D1.2 |
| Quản lý hợp đồng cho thuê, chu kỳ tối đa 10 năm (Đ.179 LĐĐ 2024), một thửa một hợp đồng hiệu lực | D1.3.1, D1.3.2 |
| Tự động rà soát thời hạn hợp đồng ★ | D1.4 (D1.4.1–D1.4.6) |
| Rà soát không tự gia hạn, thanh lý, đổi trạng thái | Dải đáy, ràng buộc; D1.4.5 do cán bộ |
| Lãnh đạo thấy hợp đồng quá hạn | D1.4.4 (nhắc lại mỗi tuần đến khi xử lý) |
| Pháp lý cho thuê đất công ích (ngoài đề bài) | D1.5 (nét đứt) |
| Tác nhân chính là cán bộ địa chính | Thẻ tác nhân trên lá |

## 6. Rủi ro, giả định, câu hỏi mở

- Giả định: nhóm lá cho từng vai trò lấy nguyên cột "Tác nhân" của README; không thêm vai trò mới.
- Câu hỏi mở của README "quá hạn nhắc một lần hay nhắc lại": app chọn nhắc lại mỗi tuần ISO cho cán bộ được giao và lãnh đạo, dừng khi việc rà soát được đóng.
- Hiện trạng D1.2 trong code: `Vacant_Clean` (đất trống sạch), `Leased` (đang cho thuê), `Encroached_Pre2014`/`Encroached_Post2014` (bị lấn chiếm), `Expired_Unreturned` (hết hạn chưa trả đất). "Sử dụng công cộng" là `legal_status = Converted_Public_Facility`, không phải hiện trạng.
- Rủi ro: ai là "lãnh đạo duyệt" ở D1.3.2 và D1.3.5 (chủ tịch hay phó chủ tịch UBND) chưa nêu trong README; quyết định ở mục câu hỏi mở của README.
- Hợp đồng quá hạn mà không ai xử lý: ảnh chỉ chỉ ra việc leo thang lên lãnh đạo (D1.4.4), không có bước tự xử lý, đúng ràng buộc. [SL]

## 7. Câu hỏi phản biện thường gặp

<details><summary>1. Sao không đưa cảnh báo sắp hết hạn vào trạng thái hợp đồng cho tiện lọc?</summary>
Lọc theo khoảng ngày hết hạn đã có ở D1.3.3. Trạng thái tính từ thời gian khiến hệ thống tự đổi trạng thái hợp đồng, vi phạm ràng buộc và gây trùng lặp dữ liệu.
</details>

<details><summary>2. Sao D1.4 không là một bước trong D1.3 cho gọn?</summary>
Vì tác nhân, nhịp và đầu ra khác. D1.3 do cán bộ thao tác theo sự kiện; D1.4 do hệ thống chạy hằng ngày và sinh việc. Gộp thì không thấy yêu cầu cốt lõi trên cây.
</details>

<details><summary>3. Cây này khác gì sơ đồ luồng (BPMN)?</summary>
BFD trả lời "làm gì" và nhóm theo đối tượng quản lý, không thể hiện thứ tự và điều kiện. Thứ tự chỉ có ở dải vòng đời.
</details>

<details><summary>4. Vì sao chỉ có một cán bộ làm D1.4.5?</summary>
Xác minh thực tế và chọn hướng xử lý (thanh lý, đấu giá, thu hồi, cho thuê tiếp) là quyết định có thẩm quyền, không giao cho máy.
</details>

## Nguồn

- `require/README.md` mục 3 (D1), mục 6 (ma trận tác nhân).
- `docs/paams/_dac-ta-chung.md` mục 1, 3 (mapping D1).
- `app/paams/paams/paams_core/setup/install.py` (workflow "Vòng đời hợp đồng"), `app/paams/paams/review/tasks.py` (D1.4, D1.5.8).
- Lý thuyết HTTT: phân rã chức năng (BFD), TPS/MIS, 5 thành phần HTTT (dữ liệu, quy trình, phần mềm, con người, phần cứng; ảnh này mô tả thành phần quy trình và con người).
