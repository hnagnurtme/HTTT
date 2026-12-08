# PAAMS – Bộ thông tin chuẩn

**PAAMS** (Public Asset Administration & Management System): hệ thống quản lý quỹ đất công ích và tài sản công cấp phường/xã.

Bộ tài liệu này là **nguồn thông tin duy nhất** cho bài thuyết trình. Slide, kịch bản nói, demo đều lấy từ đây. Khi số liệu hoặc quyết định thay đổi, sửa ở đây trước.

---

# Nguồn chân lý: đề bài gốc

> **Chủ đề 12: Quản lý Quỹ đất công ích và Tài sản công cấp Phường/Xã (Public Asset Management)**
>
> • **(Nghiên cứu & Mô phỏng):** Triển khai phân hệ quản lý tài sản để lập hồ sơ theo dõi hiện trạng sử dụng quỹ đất 5% (đất công ích), quản lý hạ tầng công cộng (nhà văn hóa, trạm y tế, trường học) và thiết bị dụng cụ thuộc quyền quản lý của UBND.
>
> • **(ERP + AI):** Thiết lập AI Agent tự động rà soát thời hạn các hợp đồng cho thuê đất công ích, theo dõi lịch bảo trì hạ tầng công cộng và tự động gửi thông báo nhắc nhở rà soát tài sản định kỳ cho cán bộ địa chính.

**Yêu cầu trình bày của nhóm:** đặt vấn đề thực trạng có dẫn chứng → nỗi đau → hướng giải quyết → giải quyết như thế nào; tập trung 3 câu hỏi **Who – What – How**; hình thức **pitching ý tưởng khởi nghiệp công nghệ**; trả lời **Tại sao** bằng so sánh có và không có ERPNext, AI Agent.

Mọi nội dung trong bộ tài liệu phải truy ngược được về đề bài này. Nội dung nào không phục vụ đề bài thì bỏ.

---


## 1. Căn cứ và nguyên tắc phân rã

**Căn cứ:** Đề bài gốc Chủ đề 12 (`README.md`) là chuẩn cao nhất. Spec cũ (`PAAMS_System_Specification (1).md`) chỉ dùng để tham khảo. Khi spec cũ và đề bài khác nhau, đề bài thắng.

**Nguyên tắc:**

- Hệ thống chia thành 2 domain nghiệp vụ và 1 nhóm chức năng dùng chung.
- Hai domain chia theo **đối tượng quản lý**, không chia theo người dùng. Một cán bộ có thể làm việc trên cả 2 domain.
- Mỗi domain có một chức năng cốt lõi, tương ứng với một yêu cầu rà soát tự động của đề bài.
- Chức năng ghi "(mở rộng)" nằm ngoài đề bài.
- Máy tính hạn và phát cảnh báo theo quy tắc cố định. AI Agent chỉ gom, xếp ưu tiên và soạn nội dung nhắc việc. Mọi quyết định có giá trị pháp lý do con người thực hiện.

---

## 2. Sơ đồ phân rã tổng thể

```mermaid
flowchart LR
    ROOT["PAAMS<br/>Quản lý Quỹ đất công ích<br/>và Tài sản công cấp Phường/Xã"]

    ROOT --> D1["D1. Quản lý Quỹ đất công ích 5%"]
    ROOT --> D2["D2. Quản lý Tài sản công<br/>(hạ tầng + thiết bị)"]
    ROOT --> D3["D3. Chức năng dùng chung"]

    D1 --> D11["D1.1 Hồ sơ thửa đất"]
    D1 --> D12["D1.2 Biến động hiện trạng đất"]
    D1 --> D13["D1.3 Hợp đồng cho thuê đất"]
    D1 --> D14["D1.4 Rà soát hạn hợp đồng ★"]

    D2 --> D21["D2.1 Hồ sơ hạ tầng công cộng"]
    D2 --> D22["D2.2 Hồ sơ thiết bị, dụng cụ"]
    D2 --> D23["D2.3 Kế hoạch và thực hiện bảo trì"]
    D2 --> D24["D2.4 Rà soát lịch bảo trì ★"]
    D2 --> D25["D2.5 Báo sự cố hỏng hóc (mở rộng)"]

    D3 --> D31["D3.1 Rà soát tài sản định kỳ ★"]
    D3 --> D32["D3.2 AI Agent nhắc việc"]
    D3 --> D33["D3.3 Hộp thư và việc cần xử lý"]
    D3 --> D34["D3.4 Tài liệu số hóa"]
    D3 --> D35["D3.5 Theo dõi và phê duyệt của lãnh đạo"]
    D3 --> D36["D3.6 Quản trị hệ thống"]
    D3 --> D37["D3.7 Tra cứu hồ sơ hỏi đáp (mở rộng)"]
```

★ = chức năng cốt lõi, ứng với 3 yêu cầu rà soát tự động của đề bài.

---

## 3. D1 – Quản lý Quỹ đất công ích 5%

**Mục tiêu:** Nắm chắc từng thửa đất công ích. Không bỏ sót hợp đồng thuê sắp hết hạn hoặc đã quá hạn.

**Chức năng cốt lõi:** D1.4 Rà soát hạn hợp đồng.

**Tác nhân chính:** Cán bộ địa chính.

### D1.1 Hồ sơ thửa đất

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D1.1.1 | Thêm thửa đất | Nhập tờ bản đồ, số thửa, diện tích, vị trí, loại đất, hiện trạng ban đầu | Cán bộ địa chính |
| D1.1.2 | Cập nhật thửa đất | Sửa thông tin hồ sơ. Hệ thống ghi lại người sửa và thời điểm sửa | Cán bộ địa chính |
| D1.1.3 | Tra cứu danh sách thửa đất | Lọc theo loại đất, hiện trạng, vị trí. Xem tổng diện tích | Cán bộ địa chính, Lãnh đạo |
| D1.1.4 | Xem hồ sơ thửa đất | Xem đủ thông tin, hợp đồng liên quan, lịch sử biến động, tài liệu đính kèm | Cán bộ địa chính, Lãnh đạo |

### D1.2 Biến động hiện trạng đất

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D1.2.1 | Ghi nhận biến động hiện trạng | Chuyển hiện trạng: đang cho thuê, đất trống, bị lấn chiếm, sử dụng công cộng. Bắt buộc nhập lý do, có thể đính kèm ảnh hoặc biên bản | Cán bộ địa chính |
| D1.2.2 | Xem lịch sử biến động | Dòng thời gian các lần đổi hiện trạng của một thửa | Cán bộ địa chính, Lãnh đạo |
| D1.2.3 | Thống kê hiện trạng quỹ đất | Số thửa và diện tích theo từng hiện trạng. Danh sách thửa đang bị lấn chiếm | Cán bộ địa chính, Lãnh đạo |

### D1.3 Hợp đồng cho thuê đất

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D1.3.1 | Lập dự thảo hợp đồng | Chọn thửa đất, nhập người thuê, thời hạn, giá thuê. Thời hạn mỗi chu kỳ tối đa 10 năm (theo Đ.179 Luật Đất đai 2024; điều chỉnh đơn giá CPI theo chu kỳ 5 năm) | Cán bộ địa chính |
| D1.3.2 | Ký và kích hoạt hợp đồng | Chuyển hợp đồng sang hiệu lực. Thửa đất tự chuyển sang "đang cho thuê". Một thửa chỉ có một hợp đồng hiệu lực tại một thời điểm | Cán bộ địa chính |
| D1.3.3 | Tra cứu hợp đồng | Lọc theo trạng thái, người thuê, thửa đất, khoảng ngày hết hạn | Cán bộ địa chính, Lãnh đạo |
| D1.3.4 | Theo dõi tiền thuê | Ghi nhận số tiền phải nộp và trạng thái đã nộp hoặc chưa nộp. Không kết nối kho bạc | Cán bộ địa chính |
| D1.3.5 | Thanh lý hợp đồng trước hạn | Chấm dứt hợp đồng, bắt buộc có lý do và biên bản | Cán bộ địa chính, Lãnh đạo duyệt |
| D1.3.6 | Kết thúc hợp đồng hết hạn | Xác nhận hết hạn, thu hồi đất, chuyển thửa về đất trống | Cán bộ địa chính |
| D1.3.7 | Lập hợp đồng chu kỳ mới | Tạo hợp đồng mới từ hợp đồng cũ sau khi có kết quả đấu giá hoặc quyết định cho thuê tiếp | Cán bộ địa chính |

**Vòng đời hợp đồng:** Dự thảo → Hiệu lực → Hết hạn hoặc Thanh lý → Lưu trữ.

Các mốc cảnh báo 90/60/30 ngày **không phải** trạng thái của hợp đồng. Chúng là kết quả rà soát của D1.4.

### D1.4 Rà soát hạn hợp đồng ★

Đây là yêu cầu "tự động rà soát thời hạn các hợp đồng cho thuê đất công ích".

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D1.4.1 | Quét hạn hợp đồng hằng ngày | Mỗi ngày, hệ thống tính số ngày còn lại của mọi hợp đồng đang hiệu lực | Hệ thống |
| D1.4.2 | Phân loại mức cảnh báo | Còn ≤ 90 ngày: thông báo. Còn ≤ 60 ngày: cảnh báo. Còn ≤ 30 ngày: khẩn cấp. Đã qua ngày hết hạn: quá hạn | Hệ thống |
| D1.4.3 | Tạo việc rà soát | Mỗi hợp đồng ở mỗi mức chỉ sinh **một** việc rà soát, dù hệ thống quét nhiều lần | Hệ thống |
| D1.4.4 | Báo quá hạn lên lãnh đạo | Hợp đồng quá hạn mà chưa thanh lý thì báo cho cả cán bộ địa chính và lãnh đạo UBND | Hệ thống |
| D1.4.5 | Xử lý việc rà soát | Cán bộ xác minh thực tế rồi chọn kết quả: chuẩn bị thanh lý, chuẩn bị đấu giá chu kỳ mới, đã thu hồi đất, hoặc đề xuất cho thuê tiếp | Cán bộ địa chính |
| D1.4.6 | Tự đóng việc khi hợp đồng kết thúc | Hợp đồng được thanh lý hoặc kết thúc thì các việc rà soát còn mở của nó tự đóng | Hệ thống |

**Ràng buộc:** Rà soát tự động không được tự gia hạn, tự thanh lý hay tự chuyển hợp đồng sang hết hạn. Chỉ cán bộ có thẩm quyền mới làm được các việc đó.

---

## 4. D2 – Quản lý Tài sản công (hạ tầng và thiết bị)

**Mục tiêu:** Nắm chắc công trình và thiết bị của UBND. Bảo trì hạ tầng theo kế hoạch thay vì chờ hỏng mới sửa.

**Chức năng cốt lõi:** D2.4 Rà soát lịch bảo trì.

**Tác nhân chính:** Cán bộ phụ trách cơ sở vật chất (có thể là cán bộ địa chính, xem câu hỏi mở).

### D2.1 Hồ sơ hạ tầng công cộng

Phạm vi: nhà văn hóa, trạm y tế, trường mầm non, trường tiểu học.

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D2.1.1 | Thêm công trình | Nhập loại công trình, vị trí, diện tích sàn, số phòng, năm đưa vào sử dụng | Cán bộ cơ sở vật chất |
| D2.1.2 | Cập nhật công trình | Sửa thông tin hồ sơ, có ghi vết | Cán bộ cơ sở vật chất |
| D2.1.3 | Đánh giá mức xuống cấp | Chấm mức: tốt, xuống cấp nhẹ, xuống cấp nghiêm trọng. Nếu nghiêm trọng mà chưa có kế hoạch bảo trì, hệ thống gợi ý lập kế hoạch | Cán bộ cơ sở vật chất |
| D2.1.4 | Xem lịch sử đánh giá | Các lần đánh giá theo thời gian, kèm ảnh hiện trạng | Cán bộ cơ sở vật chất, Lãnh đạo |
| D2.1.5 | Tra cứu công trình | Lọc theo loại, mức xuống cấp, địa bàn | Cán bộ cơ sở vật chất, Lãnh đạo |

### D2.2 Hồ sơ thiết bị, dụng cụ

Phạm vi: máy tính, máy in, máy chiếu, bàn ghế phòng họp, thiết bị âm thanh và các thiết bị khác do UBND quản lý.

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D2.2.1 | Thêm thiết bị | Nhập chủng loại, model, số serial, phòng ban sử dụng, người giữ. Hệ thống chặn trùng serial | Cán bộ cơ sở vật chất |
| D2.2.2 | Cập nhật thiết bị | Sửa thông tin và tình trạng sử dụng | Cán bộ cơ sở vật chất |
| D2.2.3 | Sinh và in tem QR | Mỗi thiết bị có một mã QR riêng để in tem dán lên máy | Cán bộ cơ sở vật chất |
| D2.2.4 | Điều chuyển thiết bị | Đổi phòng ban hoặc người giữ. Lưu lịch sử bàn giao | Cán bộ cơ sở vật chất |
| D2.2.5 | Quét QR tra cứu nhanh | Quét tem để mở ngay hồ sơ thiết bị | Cán bộ |
| D2.2.6 | Ghi nhận ngừng sử dụng, thanh lý (mở rộng) | Đề xuất thanh lý, lãnh đạo duyệt, thiết bị ra khỏi danh mục đang dùng | Cán bộ cơ sở vật chất, Lãnh đạo |

### D2.3 Kế hoạch và thực hiện bảo trì

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D2.3.1 | Lập kế hoạch bảo trì | Chọn công trình, nội dung bảo trì, chu kỳ (ví dụ 6 tháng/lần), ngày bắt đầu | Cán bộ cơ sở vật chất |
| D2.3.2 | Duyệt kế hoạch bảo trì lớn | Lãnh đạo duyệt kế hoạch có chi phí hoặc quy mô lớn | Lãnh đạo |
| D2.3.3 | Sinh các đợt bảo trì | Hệ thống tạo đợt bảo trì theo chu kỳ của kế hoạch | Hệ thống |
| D2.3.4 | Dời lịch hoặc hủy đợt bảo trì | Dời sang ngày mới hoặc hủy, bắt buộc ghi lý do | Cán bộ cơ sở vật chất |
| D2.3.5 | Ghi nhận kết quả bảo trì | Nhập ngày làm thực tế, chi phí, ghi chú, đính kèm biên bản nghiệm thu hoặc hóa đơn | Cán bộ cơ sở vật chất |
| D2.3.6 | Tự sinh đợt kế tiếp | Khi một đợt hoàn thành, hệ thống tạo đợt sau theo chu kỳ | Hệ thống |
| D2.3.7 | Xem lịch sử bảo trì | Các đợt đã làm, chi phí, tài liệu của một công trình | Cán bộ cơ sở vật chất, Lãnh đạo |

**Vòng đời đợt bảo trì:** Chờ thực hiện → Đang thực hiện → Hoàn thành. Từ "chờ thực hiện" có thể dời lịch (quay lại chờ với ngày mới) hoặc hủy.

**Ghi chú:** Đề bài chỉ bắt buộc bảo trì **hạ tầng**. Muốn bảo trì cả thiết bị thì dùng lại đúng chức năng D2.3 (mở rộng).

### D2.4 Rà soát lịch bảo trì ★

Đây là yêu cầu "theo dõi lịch bảo trì hạ tầng công cộng".

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D2.4.1 | Quét lịch bảo trì hằng ngày | Mỗi ngày, hệ thống tính số ngày còn lại của mọi đợt bảo trì chưa hoàn thành | Hệ thống |
| D2.4.2 | Cảnh báo sắp đến hạn | Đợt bảo trì còn ≤ 15 ngày | Hệ thống |
| D2.4.3 | Cảnh báo trễ hạn | Đã qua ngày dự kiến mà chưa hoàn thành. Báo cả lãnh đạo UBND | Hệ thống |
| D2.4.4 | Tạo việc rà soát | Mỗi đợt ở mỗi mức chỉ sinh một việc. Đợt bị dời lịch thì được cảnh báo lại theo ngày mới | Hệ thống |
| D2.4.5 | Tự đóng việc khi hoàn thành | Đợt bảo trì hoàn thành hoặc bị hủy thì việc rà soát của nó tự đóng | Hệ thống |

### D2.5 Báo sự cố hỏng hóc (mở rộng)

Đề bài không yêu cầu chức năng này. Chức năng **dùng lại** luồng bảo trì có sẵn, không dựng luồng cảnh báo thứ hai.

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D2.5.1 | Tiếp nhận báo sự cố | Ghi nhận công trình hoặc thiết bị bị hỏng, mô tả, ảnh, mức khẩn cấp | Cán bộ, người phụ trách công trình |
| D2.5.2 | Đánh giá sự cố | Cán bộ xác minh: cần sửa, không cần sửa, hoặc trùng với sự cố khác | Cán bộ cơ sở vật chất |
| D2.5.3 | Chuyển thành bảo trì đột xuất | Sự cố cần sửa sinh ra một đợt bảo trì đột xuất. Từ đây D2.3 và D2.4 xử lý tiếp | Cán bộ cơ sở vật chất |
| D2.5.4 | Cập nhật mức xuống cấp | Sự cố nghiêm trọng có thể hạ mức xuống cấp của công trình (D2.1.3) | Cán bộ cơ sở vật chất |

---

## 5. D3 – Chức năng dùng chung

Nhóm này phục vụ cả 2 domain, nên không thuộc riêng domain nào.

### D3.1 Rà soát tài sản định kỳ ★

Đây là yêu cầu "tự động gửi thông báo nhắc nhở rà soát tài sản định kỳ cho cán bộ địa chính". Chức năng đặt ở nhóm dùng chung vì danh mục rà soát gồm cả đất, công trình và thiết bị.

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.1.1 | Cấu hình chu kỳ rà soát | Chọn rà soát theo quý hoặc theo năm, và ngày kích hoạt (mặc định ngày 15 tháng cuối quý) | Quản trị viên |
| D3.1.2 | Tự động lập đợt rà soát | Đến ngày cấu hình, hệ thống lập một đợt rà soát cho mỗi phường/xã. Mỗi kỳ chỉ một đợt | Hệ thống |
| D3.1.3 | Tổng hợp danh mục cần rà soát | Gom thửa đất (D1), công trình và thiết bị (D2) của địa bàn | Hệ thống |
| D3.1.4 | Gửi nhắc cán bộ địa chính | Đẩy thông báo và việc cần làm vào hộp thư của cán bộ địa chính địa bàn đó | Hệ thống |
| D3.1.5 | Ghi nhận kết quả rà soát | Với từng tài sản: khớp, sai lệch, không tìm thấy. Thiết bị có thể quét QR để xác nhận | Cán bộ địa chính |
| D3.1.6 | Báo cáo kết quả đợt rà soát | Tỷ lệ đã rà soát, danh sách sai lệch, gửi lãnh đạo | Cán bộ địa chính, Lãnh đạo |

### D3.2 AI Agent nhắc việc

Đây là phần "AI" trong yêu cầu "ERP + AI" của đề bài. Phần **quyết định cần nhắc gì** do quy tắc cố định ở D1.4, D2.4 và D3.1 làm. AI Agent lo phần **nhắc thế nào**.

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.2.1 | Gom việc theo cán bộ | Gom các việc rà soát mới của mỗi cán bộ thành một bản nhắc | AI Agent |
| D3.2.2 | Xếp ưu tiên | Sắp việc theo mức khẩn cấp, mức độ nghiêm trọng và lịch sử liên quan | AI Agent |
| D3.2.3 | Soạn nội dung nhắc việc | Viết tóm tắt dễ hiểu: việc gì, vì sao gấp, nên làm gì tiếp | AI Agent |
| D3.2.4 | Gửi bằng mẫu cố định khi AI lỗi | AI không trả lời kịp thì gửi thông báo theo mẫu có sẵn. Việc nhắc không bao giờ phụ thuộc vào AI | Hệ thống |

**Ranh giới của AI Agent:**

| Được làm | Không được làm |
| --- | --- |
| Đọc hồ sơ trong địa bàn được phép | Quyết định mốc hạn, hoặc bỏ qua một việc rà soát |
| Gom, xếp ưu tiên, soạn nội dung nhắc | Gia hạn, thanh lý, đổi trạng thái hợp đồng |
| Đề xuất hành động cho cán bộ | Sửa hồ sơ đất, công trình, thiết bị |

### D3.3 Hộp thư và việc cần xử lý

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.3.1 | Xem hộp thư nhắc việc | Danh sách thông báo theo mức: thông báo, cảnh báo, khẩn cấp | Mọi cán bộ |
| D3.3.2 | Đánh dấu đã đọc | Đánh dấu từng thông báo hoặc tất cả | Mọi cán bộ |
| D3.3.3 | Danh sách việc cần xử lý | Việc rà soát được giao, lọc theo trạng thái và hạn | Mọi cán bộ |
| D3.3.4 | Cập nhật trạng thái việc | Mở → Đang xử lý → Đã xong, hoặc Bỏ qua (bắt buộc ghi lý do) | Mọi cán bộ |
| D3.3.5 | Đi thẳng tới hồ sơ | Từ thông báo mở ngay hợp đồng, công trình hoặc đợt rà soát liên quan | Mọi cán bộ |

### D3.4 Tài liệu số hóa

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.4.1 | Tải lên tài liệu | Quyết định giao đất, hợp đồng, biên bản bàn giao, biên bản nghiệm thu, ảnh hiện trạng | Cán bộ |
| D3.4.2 | Gắn tài liệu với hồ sơ | Một tài liệu có thể gắn với thửa đất, hợp đồng, công trình, thiết bị hoặc đợt bảo trì | Cán bộ |
| D3.4.3 | Kiểm tra toàn vẹn | Phát hiện tệp bị thay đổi sau khi tải lên | Hệ thống |
| D3.4.4 | Xem và tải tài liệu | Theo đúng quyền và địa bàn | Cán bộ, Lãnh đạo |

### D3.5 Theo dõi và phê duyệt của lãnh đạo

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.5.1 | Bảng tổng quan tài sản | Số lượng và hiện trạng đất, công trình, thiết bị | Lãnh đạo |
| D3.5.2 | Tình hình hợp đồng | Hợp đồng sắp hết hạn theo mức, hợp đồng quá hạn chưa xử lý | Lãnh đạo |
| D3.5.3 | Tình hình bảo trì | Đợt sắp đến hạn, đợt trễ hạn, chi phí bảo trì | Lãnh đạo |
| D3.5.4 | Kết quả rà soát định kỳ | Tiến độ và sai lệch của đợt rà soát gần nhất | Lãnh đạo |
| D3.5.5 | Phê duyệt | Duyệt thanh lý hợp đồng, kế hoạch bảo trì lớn, thanh lý thiết bị | Lãnh đạo |

### D3.6 Quản trị hệ thống

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.6.1 | Đăng nhập, đăng xuất | Theo phiên làm việc | Mọi người dùng |
| D3.6.2 | Quản lý tài khoản | Tạo, khóa, mở khóa, gán đơn vị phường/xã | Quản trị viên |
| D3.6.3 | Phân quyền | Gán quyền theo mảng (đất, tài sản, lãnh đạo) và theo địa bàn. Một tài khoản có thể có quyền ở cả 2 mảng | Quản trị viên |
| D3.6.4 | Cấu hình tham số | Ngưỡng 90/60/30 ngày, ngưỡng 15 ngày, chu kỳ rà soát | Quản trị viên |
| D3.6.5 | Nhật ký kiểm toán | Xem ai làm gì, lúc nào. Nhật ký không sửa, không xóa được | Quản trị viên |

### D3.7 Tra cứu hồ sơ hỏi đáp (mở rộng)

| Mã | Chức năng | Mô tả | Tác nhân |
| --- | --- | --- | --- |
| D3.7.1 | Hỏi đáp bằng tiếng Việt | Hỏi về hồ sơ, hợp đồng, quyết định; câu trả lời trích đúng tài liệu và số trang | Lãnh đạo, Cán bộ |
| D3.7.2 | Từ chối khi không có căn cứ | Không tìm thấy tài liệu phù hợp thì báo không có thông tin, không suy đoán | Hệ thống |

---

## 6. Ma trận tác nhân và nhóm chức năng

T = thực hiện, X = xem, D = duyệt, — = không dùng.

| Nhóm chức năng | Cán bộ địa chính | Cán bộ cơ sở vật chất | Lãnh đạo UBND | Quản trị viên | Hệ thống / AI Agent |
| --- | :---: | :---: | :---: | :---: | :---: |
| D1.1 Hồ sơ thửa đất | T | — | X | — | — |
| D1.2 Biến động hiện trạng đất | T | — | X | — | — |
| D1.3 Hợp đồng cho thuê đất | T | — | X, D | — | — |
| D1.4 Rà soát hạn hợp đồng | T (xử lý việc) | — | X | — | T (quét, cảnh báo) |
| D2.1 Hồ sơ hạ tầng | X | T | X | — | — |
| D2.2 Hồ sơ thiết bị | X | T | X | — | — |
| D2.3 Kế hoạch và thực hiện bảo trì | — | T | X, D | — | T (sinh đợt) |
| D2.4 Rà soát lịch bảo trì | — | T (xử lý việc) | X | — | T (quét, cảnh báo) |
| D2.5 Báo sự cố (mở rộng) | T (báo) | T | X | — | — |
| D3.1 Rà soát tài sản định kỳ | T | — | X | T (cấu hình) | T (lập đợt, nhắc) |
| D3.2 AI Agent nhắc việc | X (nhận) | X (nhận) | X (nhận) | — | T |
| D3.3 Hộp thư và việc cần xử lý | T | T | T | — | T (gửi) |
| D3.4 Tài liệu số hóa | T | T | X | — | — |
| D3.5 Theo dõi và phê duyệt | — | — | T, D | — | — |
| D3.6 Quản trị hệ thống | — | — | — | T | — |
| D3.7 Tra cứu hỏi đáp (mở rộng) | T | T | T | — | T |

"Cán bộ địa chính" và "Cán bộ cơ sở vật chất" là **vai trò**, không phải người. Ở phường/xã nhỏ, một người có thể giữ cả hai vai trò.

---

## 7. Truy vết yêu cầu đề bài

| Yêu cầu đề bài | Chức năng đáp ứng |
| --- | --- |
| Lập hồ sơ, theo dõi hiện trạng sử dụng quỹ đất 5% | D1.1, D1.2 |
| Quản lý hạ tầng công cộng (nhà văn hóa, trạm y tế, trường học) | D2.1 |
| Quản lý thiết bị, dụng cụ thuộc quyền quản lý của UBND | D2.2 |
| AI Agent tự động rà soát thời hạn hợp đồng cho thuê đất công ích | D1.3, D1.4, D3.2 |
| Theo dõi lịch bảo trì hạ tầng công cộng | D2.3, D2.4, D3.2 |
| Tự động gửi thông báo nhắc rà soát tài sản định kỳ cho cán bộ địa chính | D3.1, D3.2, D3.3 |

---

## 8. Điều chỉnh so với spec cũ

| Điểm | Spec cũ | Tài liệu này | Lý do |
| --- | --- | --- | --- |
| Cách chia | 5 phân hệ theo loại tài sản | 2 domain + nhóm dùng chung | Gom theo nghiệp vụ, mỗi domain có một chức năng cốt lõi |
| "AI Agent" | Chỉ có quét lịch theo quy tắc. Phần AI duy nhất là tra cứu hỏi đáp, bị gắn nhãn mở rộng | Thêm D3.2 AI Agent nhắc việc, nằm trong phạm vi bắt buộc | Đề bài yêu cầu AI Agent |
| Vai trò người dùng | 2 vai trò cố định, tách người | Vai trò gán linh hoạt, một người có thể giữ nhiều vai trò | Đề bài giao nhắc rà soát mọi tài sản cho cán bộ địa chính |
| Trạng thái hợp đồng | Có trạng thái "đang cảnh báo" | Bỏ trạng thái này. Mốc cảnh báo là việc rà soát, không phải trạng thái | Spec cũ cũng cấm rà soát tự động đổi trạng thái hợp đồng |
| Báo sự cố | Không có | D2.5 (mở rộng), dùng lại luồng bảo trì | Có ích nhưng ngoài đề bài |
| Dời lịch bảo trì | Không cảnh báo lại sau khi dời | Cảnh báo lại theo ngày mới (D2.4.4) | Tránh bỏ sót đợt đã dời |

---

## 9. Câu hỏi mở

- [ ] Báo sự cố hỏng hóc có phải yêu cầu thật từ giảng viên hoặc người dùng không? Nếu có thì đưa D2.5 vào phạm vi chính.
- [ ] Ai nhận cảnh báo bảo trì: cán bộ địa chính hay một cán bộ cơ sở vật chất riêng? Đề bài không nói rõ.
- [ ] Hợp đồng quá hạn chỉ nhắc một lần, hay nhắc lại định kỳ (ví dụ mỗi tuần) đến khi được xử lý?
- [ ] Có làm D3.7 tra cứu hỏi đáp trong bản demo không, hay dồn sức cho D3.2 AI Agent nhắc việc?
- [ ] Lãnh đạo duyệt kế hoạch bảo trì "lớn" theo tiêu chí nào: theo chi phí hay theo loại công trình?
