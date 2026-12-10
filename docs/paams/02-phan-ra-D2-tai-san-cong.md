# Hình 2. Phân rã chức năng D2: Quản lý Tài sản công (hạ tầng và thiết bị)

> Nhãn: [DOC] tài liệu/mã nguồn Frappe-ERPNext · [TECH] công nghệ khác · [SL] suy luận · [CẦN KIỂM] chưa xác minh. Phiên bản mặc định Frappe/ERPNext version-15.

![Phân rã chức năng D2: 5 nhóm, 27 chức năng lá, D2.4 cốt lõi, D2.5 và D2.2.6 mở rộng](img/02-phan-ra-D2.png)

## 1. Ảnh này trả lời câu hỏi gì

PAAMS phần công trình và thiết bị gồm những chức năng nào, bảo trì chạy theo kế hoạch ra sao, đâu là chức năng bắt buộc và đâu là mở rộng. 5 nhóm, 27 chức năng lá.

## 2. Cách đọc ảnh

Cùng bố cục và ký hiệu với Hình 1 và Hình 3: gốc → nhóm (cột) → lá xếp dọc, nối đường vuông góc. Hộp cam có ★ là D2.4 (cốt lõi). Hộp nét đứt (D2.5 cả nhóm và lá D2.2.6) là mở rộng, ngoài yêu cầu bắt buộc. Thẻ tác nhân: Cán bộ cơ sở vật chất, Lãnh đạo (viền xám), Hệ thống (cam). Dải đáy: vòng đời đợt bảo trì và quy tắc.

## 3. Giải thích chi tiết

| Nhóm | Vai trò | Ghi chú |
|---|---|---|
| D2.1 Hồ sơ hạ tầng công cộng (5 lá) | Hồ sơ nhà văn hóa, trạm y tế, trường mầm non, tiểu học; đánh giá mức xuống cấp | D2.1.3 gợi ý lập kế hoạch bảo trì khi mức nghiêm trọng |
| D2.2 Hồ sơ thiết bị, dụng cụ (6 lá) | Hồ sơ thiết bị, tem QR, điều chuyển | D2.2.6 thanh lý là mở rộng (nét đứt); D2.2.5 quét QR do mọi cán bộ |
| D2.3 Kế hoạch và thực hiện bảo trì (7 lá) | Lập kế hoạch, duyệt kế hoạch lớn, sinh đợt, dời/hủy, ghi kết quả, sinh đợt kế tiếp | Hệ thống sinh đợt (D2.3.3, D2.3.6); chỉ D2.3.2 do Lãnh đạo |
| D2.4 Rà soát lịch bảo trì ★ (5 lá) | Quét hằng ngày, cảnh báo ≤ 15 ngày, cảnh báo trễ hạn, tạo việc, tự đóng | Toàn bộ do Hệ thống |
| D2.5 Báo sự cố hỏng hóc (4 lá, mở rộng) | Tiếp nhận, đánh giá sự cố, chuyển thành bảo trì đột xuất, cập nhật mức xuống cấp | Dùng lại luồng D2.3 và D2.4 |

Vòng đời đợt bảo trì: Chờ thực hiện → Đang thực hiện → Hoàn thành. Từ "chờ thực hiện" có thể dời lịch (quay lại chờ với ngày mới) hoặc hủy.

## 4. Quyết định thiết kế và lý do

**4.1 Vì sao chia theo đối tượng quản lý, không theo người dùng.** Tương tự D1: một cán bộ cơ sở vật chất làm gần hết. Chia theo đối tượng (công trình, thiết bị, kế hoạch/đợt bảo trì, việc rà soát) cho mỗi nhóm một thực thể và một vòng đời. Công trình và thiết bị tách thành hai nhóm hồ sơ vì thuộc tính khác (công trình: diện tích sàn, số phòng; thiết bị: serial, QR, người giữ). Đánh đổi: hai nhóm có thể dùng chung một sổ tài sản ở tầng dữ liệu; ở tầng nghiệp vụ vẫn tách cho rõ. [SL]

**4.2 Vì sao nhóm rà soát ★ (D2.4) tách khỏi nhóm kế hoạch bảo trì (D2.3).** D2.3 là thao tác của con người lên kế hoạch và đợt. D2.4 là việc hệ thống tự chạy hằng ngày để phát hiện đợt sắp hoặc đã trễ. Tách ra giữ D2.4 chỉ đọc đợt chưa hoàn thành, không sửa kế hoạch; và để chức năng đề bài yêu cầu hiện rõ. Cấu trúc giống D1.4 nên cùng một cơ chế "việc rà soát" phục vụ cả hai (xem D3.3).

**4.3 Vì sao cảnh báo không phải trạng thái đợt bảo trì.** Vòng đời chỉ có 3 trạng thái do con người xác lập. "Sắp đến hạn" (≤ 15 ngày) và "trễ hạn" là hàm của ngày dự kiến và ngày hôm nay. Nếu là trạng thái thì đợt bị dời lịch phải "quay lui" trạng thái, rối quy tắc. Để là kết quả rà soát thì đợt dời lịch chỉ cần được cảnh báo lại theo ngày mới (D2.4.4). Chú ý: Frappe/ERPNext có trạng thái Overdue ở nhật ký bảo trì, mâu thuẫn nhẹ với nguyên tắc này [DOC] [CẦN KIỂM v15]; xử lý ở bảng gap.

**4.4 Vì sao D2.5 là mở rộng và nét đứt.** Đề bài không yêu cầu báo sự cố. Giữ trong cây để thấy nó nối vào luồng có sẵn (D2.5.3 sinh đợt bảo trì đột xuất, từ đây D2.3 và D2.4 xử lý tiếp) chứ không dựng luồng cảnh báo thứ hai. Đánh đổi: thêm hai chức năng nhập liệu, nhưng không tăng độ phức tạp cảnh báo. Tương tự D2.2.6 thanh lý thiết bị (cần lãnh đạo duyệt).

**4.5 Phạm vi bắt buộc là hạ tầng.** Bảo trì thiết bị (mở rộng) dùng lại đúng D2.3, không có nhóm riêng.

Theo lý thuyết HTTT: D2.1–D2.3 là TPS (ghi nhận giao dịch tài sản), D2.4 là chức năng kiểu MIS (báo cáo ngoại lệ cho người quản lý). Trên 5 thành phần HTTT, D2.2.3 (tem QR) là điểm nối giữa tài sản vật lý và dữ liệu.

## 5. Truy vết về đề bài

| Yêu cầu đề bài | Phần tử trong ảnh |
|---|---|
| Hồ sơ công trình (nhà văn hóa, trạm y tế, trường) | D2.1 |
| Hồ sơ thiết bị và tem QR | D2.2 |
| Bảo trì theo kế hoạch, chu kỳ | D2.3 |
| Theo dõi lịch bảo trì hạ tầng công cộng ★ | D2.4 |
| Cảnh báo ≤ 15 ngày, trễ hạn báo lãnh đạo | D2.4.2, D2.4.3 |
| Mỗi đợt mỗi mức một việc | D2.4.4 |
| Báo sự cố, thanh lý (mở rộng) | D2.5, D2.2.6 (nét đứt) |

## 6. Rủi ro, giả định, câu hỏi mở

- Cán bộ cơ sở vật chất có thể trùng cán bộ địa chính: README để mở trong câu hỏi mở; ảnh ghi đúng tên tác nhân theo README.
- Ngưỡng 15 ngày và ngưỡng "kế hoạch lớn" phải cấu hình được (D3.6.4); ảnh không thể hiện giá trị.
- D2.3.3 và D2.3.6 dùng nguyên cơ chế của ERPNext, đã đọc mã nguồn v15 trong image `paams-erpnext:v15-sprint0` [DOC]: submit `Asset Maintenance Log` với trạng thái Completed thì `update_maintenance_task` tính `next_due_date` = ngày hoàn thành + chu kỳ, lưu lại `Asset Maintenance`, và `sync_maintenance_tasks` tạo log Planned mới cho đợt kế tiếp. Log chỉ đổi Completed mà chưa submit thì chưa sinh đợt mới.
- Rủi ro đã thấy: mỗi lần lưu `Asset Maintenance`, ERPNext ghi đè `due_date` của log đang Planned/Overdue bằng `next_due_date` của task. App giữ ngày đã dời nhờ `paams_ngay_du_kien_moi`; nhưng nếu log chưa từng dời lịch thì hook `validate_maintenance_log` sẽ chặn lần lưu đó vì thiếu lý do dời lịch. [CẦN KIỂM] trên site chạy thật.
- D2.1.3 gợi ý lập kế hoạch là gợi ý, không tự lập (ranh giới giữa hệ thống và con người). [SL]

## 7. Câu hỏi phản biện thường gặp

<details><summary>1. Sao không gộp D2.4 vào D2.3?</summary>
Khác tác nhân (Hệ thống) và nhịp (hằng ngày), và D2.4 phải chỉ đọc đợt. Tách để kiểm soát ranh giới và truy vết yêu cầu.
</details>

<details><summary>2. Sao đợt bảo trì không có trạng thái "Trễ hạn"?</summary>
Trễ hạn là hàm của thời gian, không phải sự kiện. Đợt dời lịch sẽ phải quay lui trạng thái; để là cảnh báo thì chỉ cần tính lại.
</details>

<details><summary>3. D2.5 không bắt buộc sao vẫn vẽ?</summary>
Để chứng minh mở rộng không đòi luồng mới: nó rơi vào D2.3 và D2.4 sẵn có. Nét đứt cho biết có thể cắt khỏi phạm vi chính.
</details>

<details><summary>4. Vì sao duyệt kế hoạch lớn (D2.3.2) chỉ có lãnh đạo?</summary>
Đây là điểm kiểm soát chi phí; cán bộ lập, lãnh đạo duyệt, tách quyền lập và quyền duyệt.
</details>

## Nguồn

- `require/README.md` mục 4 (D2), mục 6.
- `docs/paams/_dac-ta-chung.md` mục 1, 3 (mapping D2).
- Lý thuyết HTTT: BFD, TPS/MIS, 5 thành phần HTTT.
