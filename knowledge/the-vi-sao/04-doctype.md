# Thẻ 04 – DocType: vì sao HTTT được thiết kế theo metadata

> Quy ước nhãn: `[DOC]` tài liệu/mã nguồn Frappe; `[TECH]` tài liệu công nghệ khác; `[HÌNH]` đọc từ sơ đồ; `[SL]` suy luận về lý do thiết kế; `[NG]` nguồn ngoài; `[CẦN KIỂM]` chưa xác minh được. Phiên bản mặc định: version-15 (đã đối chiếu thêm tài liệu docs.frappe.io, cập nhật 2026).
> Sơ đồ gốc: [DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png)

---

## 1. Bài toán hệ thống

Một ERP có hàng trăm loại chứng từ và danh mục (hóa đơn, phiếu kho, khách hàng, mặt hàng...). Với mỗi loại, người thiết kế HTTT phải giữ **đồng thời năm thứ khớp nhau**: cấu trúc bảng CSDL, form nhập liệu, API cho hệ thống khác, quy tắc nghiệp vụ, phân quyền. Cách làm truyền thống là viết tay năm lớp này, và chúng **lệch nhau** theo thời gian (thêm cột mà quên form, đổi form mà quên API).

Yêu cầu thực tế của doanh nghiệp:

1. **Tùy biến theo từng khách hàng** mà không "fork" sản phẩm gốc.
2. **Nâng cấp phiên bản** mà không mất tùy biến.
3. **Toàn vẹn và truy vết** đối với chứng từ có giá trị pháp lý.
4. **Mở cho tích hợp** (REST, và từ 2026 là AI/LLM) mà không viết lại từng endpoint.

Thẻ này trả lời: Frappe giải các yêu cầu đó bằng DocType như thế nào, **vì sao** chọn từng điểm thiết kế, phương án khác là gì và mất gì. Mô tả "DocType có gì" chỉ là minh chứng.

```mermaid
flowchart TB
    subgraph Meta["Tầng metadata"]
        DT["DocType<br/>doctype.json"]
        CF["Custom Field<br/>Property Setter"]
    end
    subgraph Engine["Tầng engine"]
        MG["bench migrate<br/>đồng bộ lược đồ"]
        RT["Runtime: Meta cache,<br/>Document, hook"]
    end
    subgraph Out["Đầu ra"]
        DB["Bảng MariaDB<br/>tab + tên DocType"]
        UI["Desk UI: form, list"]
        API["REST API"]
        CT["Controller Python<br/>doc_events"]
    end
    DT --> MG
    CF --> MG
    MG --> DB
    DT --> RT
    CF --> RT
    RT --> UI
    RT --> API
    RT --> CT
```
*Hình T04.1. Metadata đi vào hai đường: migrate sinh bảng, runtime sinh form, API, gọi hook.*
*Nguồn: Tổng hợp từ DocType.png [HÌNH], có hiệu chỉnh theo mục 4 [DOC][SL].*

---

## 2. Các thẻ quyết định

### QĐ-04.1. Vì sao metadata-driven (một `doctype.json` sinh bảng, form, API, hook)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Giữ nhất quán giữa bảng, form, API, quyền cho hàng trăm loại chứng từ; cho phép tùy biến theo khách hàng mà không sửa mã gốc |
| Frappe chọn | Mô tả cấu trúc bằng dữ liệu (`doctype.json`), framework đọc metadata để sinh bảng (lúc migrate) và dựng form/API (lúc chạy). Bảng tên `tab<DocType>` [DOC] |
| Phương án thay thế | (A) Code-first ORM: model Python/Ruby, migration sinh từ code (Django, Rails). (B) Low-code thuần: dựng bằng giao diện kéo thả, lưu trong nền tảng (Power Apps). (C) Schema-on-read: lưu JSON tự do, hiểu cấu trúc khi đọc (MongoDB, data lake) |
| Tiêu chí so sánh | Nhất quán các tầng, tốc độ ra chứng từ mới, tùy biến không fork, kiểm soát phiên bản, độ linh hoạt logic, rủi ro khóa nhà cung cấp |
| Vì sao chọn | Một nguồn sự thật làm các tầng không thể lệch nhau [SL]. Người dùng nghiệp vụ tự thêm field qua Customize Form nên giảm phụ thuộc lập trình viên [DOC]. File JSON nằm trong app và theo Git nên có lịch sử thay đổi [HÌNH] |
| Đánh đổi | Được: ra chứng từ mới nhanh, tùy biến sâu, API miễn phí. Mất: lớp trừu tượng dày, khó debug khi lệch giữa metadata và bảng thật; mô hình bị giới hạn bởi những gì metadata diễn đạt được (logic phức tạp vẫn phải viết Python); ORM chung chậm hơn truy vấn tối ưu tay |
| Bối cảnh 2026 | Metadata có mô tả field (`label`, `description`, `options`) là **từ điển dữ liệu máy đọc được**, rất hợp để cấp cho LLM làm ngữ cảnh schema (xem QĐ-04.10) [SL] |
| Khi nào nên đổi | Hệ thống chỉ có vài thực thể ổn định, yêu cầu hiệu năng cực cao hoặc logic đặc thù rất nặng: code-first gọn hơn. Chỉ để dựng nhanh app nội bộ đơn giản: low-code đủ |

Bảng so sánh:

| Tiêu chí | Metadata-driven (Frappe) | Code-first ORM (Django) | Low-code thuần | Schema-on-read |
|---|---|---|---|---|
| Nhất quán bảng/form/API | Cao, tự động | Trung bình, form/API viết thêm (admin sinh một phần) | Cao nhưng khóa nền tảng | Thấp, mỗi nơi tự hiểu |
| Tùy biến không fork | Mạnh (Custom Field, hook) | Phải sửa code hoặc plugin | Mạnh nhưng trong giới hạn nền tảng | Linh hoạt nhưng thiếu kiểm soát |
| Kiểm soát phiên bản | JSON + Git (nếu Developer Mode) | Tốt nhất, code thuần | Phụ thuộc nền tảng | Tùy kỷ luật |
| Toàn vẹn dữ liệu | Tầng ứng dụng + bảng quan hệ | Ràng buộc DB đầy đủ | Tùy nền tảng | Yếu |
| Phù hợp | ERP/HTTT nhiều chứng từ, cần tùy biến | Sản phẩm có miền hẹp, đội mạnh | Ứng dụng nội bộ nhỏ | Dữ liệu không cấu trúc, log |

- Bằng chứng: tạo DocType trong Desk, mở thư mục `doctype/<ten>/` thấy `.json`, `.py`, `.js` (bài thực hành mục 7). Cấu trúc: tài liệu DocType chỉ ra "Creating a DocType produces a JSON object that creates a database table" [DOC].
- Liên hệ lý thuyết HTTT: metadata và từ điển dữ liệu; phát triển hướng mô hình (model-driven); nhấn mạnh mô hình dữ liệu là trung tâm của HTTT.
- Bẫy lập luận: "Vì Frappe làm vậy" hoặc "vì không cần code". Sai: logic phức tạp vẫn cần code, giá trị cốt lõi là nhất quán và tùy biến an toàn.

### QĐ-04.2. Vì sao mỗi DocType một bảng thật với cột thật, không EAV hay một bảng JSON?

| Mục | Nội dung |
|---|---|
| Vấn đề | Lưu cấu trúc động (người dùng thêm field) mà vẫn truy vấn, lập chỉ mục, báo cáo hiệu quả |
| Frappe chọn | Mỗi DocType một bảng `tab<DocType>`, mỗi field dữ liệu một cột. Custom Field cũng thêm cột thật bằng `ALTER TABLE` lúc đồng bộ [DOC][HÌNH]. Field bố cục (Section Break...) không tạo cột |
| Phương án thay thế | (A) EAV: bảng (thực thể, thuộc tính, giá trị), như Magento. (B) Một bảng chung có cột JSON cho toàn bộ field. (C) Document store (MongoDB) |
| Tiêu chí so sánh | Hiệu năng truy vấn, chỉ mục, kiểu dữ liệu, báo cáo SQL, tính linh hoạt, độ phức tạp migrate |
| Vì sao chọn | ERP sống bằng báo cáo: lọc, nhóm, join, tổng hợp. Cột thật có kiểu (`Currency`, `Date`) và chỉ mục (`search_index`), SQL chuẩn dùng được ngay [SL]. EAV biến mỗi truy vấn thành nhiều lần join/pivot. Cột JSON khó chỉ mục và khó ràng buộc kiểu |
| Đánh đổi | Được: truy vấn nhanh, BI/SQL trực tiếp, kiểu dữ liệu rõ. Mất: đổi cấu trúc là `ALTER TABLE` (có thể khóa bảng lớn); số cột tăng theo tùy biến; MariaDB/InnoDB có giới hạn kích thước hàng và số cột [TECH, CẦN KIỂM con số cụ thể] |
| Bối cảnh 2026 | MariaDB/MySQL có kiểu JSON, PostgreSQL có JSONB: hợp lý cho **thuộc tính thưa, thay đổi liên tục** (ví dụ metadata AI sinh ra). Lõi nghiệp vụ vẫn nên là cột thật. Frappe có field type `JSON` [CẦN KIỂM chi tiết hành vi ở v15] |
| Khi nào nên đổi | Thực thể có hàng trăm thuộc tính thưa theo từng bản ghi (danh mục sản phẩm đa ngành) thì EAV/JSON hợp lý hơn; hoặc khi bảng quá lớn khiến ALTER không chấp nhận được |

| Tiêu chí | Bảng + cột thật | EAV | Bảng JSON duy nhất |
|---|---|---|---|
| Lọc/nhóm theo field | Nhanh, chỉ mục thường | Chậm (nhiều join) | Cần chỉ mục JSON, hạn chế |
| Ràng buộc kiểu | Có | Lưu chuỗi, ép kiểu khi đọc | Không ở DB |
| Thêm field | `ALTER TABLE` | Chỉ thêm dòng | Không cần đổi lược đồ |
| Báo cáo SQL/BI | Tự nhiên | Rất khó | Khó |

- Bằng chứng: `bench --site <site> mariadb` rồi ``DESCRIBE `tabToDo`;`` [rule 01 mục 5]. Mã nguồn `frappe/database/schema.py`: sinh định nghĩa cột và chỉ mục, không tạo FOREIGN KEY [DOC].
- Liên hệ lý thuyết HTTT: mô hình quan hệ, chuẩn hóa, chỉ mục; so với "mô hình dữ liệu linh hoạt" (flexible schema).
- Bẫy lập luận: "Cột cứng thì kém linh hoạt." Sai ở chỗ: Custom Field đã cho phép thêm cột có kiểm soát.

### QĐ-04.3. Vì sao khóa chính `name` là chuỗi (naming series), không int tự tăng hay UUID?

| Mục | Nội dung |
|---|---|
| Vấn đề | Mỗi bản ghi cần định danh duy nhất; với chứng từ, số hiệu còn là thông tin nghiệp vụ (số hóa đơn, số phiếu) |
| Frappe chọn | Khóa `name` là chuỗi. Cách sinh do `autoname`: theo field, naming series, expression/format, random, set by user, UUID, autoincrement, hoặc script `autoname` trong controller. Có Document Naming Rule theo điều kiện [DOC] |
| Phương án thay thế | (A) Khóa thay thế int tự tăng + cột số chứng từ riêng. (B) UUID/ULID. (C) Khóa tự nhiên (mã sinh viên) |
| Tiêu chí so sánh | Ý nghĩa nghiệp vụ, hiệu năng chỉ mục/join, đồng bộ nhiều nơi, khả năng đổi tên, tính liên tục số (yêu cầu kế toán) |
| Vì sao chọn | Số chứng từ có ý nghĩa nghiệp vụ và pháp lý (đánh số liên tục theo năm/series). Dùng luôn làm khóa thì Link và URL đọc được (`/app/sales-invoice/SINV-2026-00001`), không cần bảng ánh xạ [SL]. Một quy ước chung cho mọi DocType giữ framework đơn giản |
| Đánh đổi | Được: dễ đọc, dễ gỡ lỗi, khớp nghiệp vụ. Mất: khóa chuỗi nặng hơn int trong chỉ mục và join; đổi tên (Rename) phải cập nhật mọi Link trỏ tới; series dễ nghẽn khi ghi đồng thời cao (cần khóa/đếm) [SL]. Autoincrement "không gap-safe" và chỉ đặt được khi DocType chưa có document [DOC] |
| Bối cảnh 2026 | Hệ thống phân tán/offline-first thường chọn UUID hoặc ULID để sinh khóa không cần phối hợp. UUID v4 có trong tùy chọn của Frappe [DOC]. Dữ liệu đưa vào RAG cũng nên giữ `name` làm khóa trích dẫn nguồn |
| Khi nào nên đổi | Bảng giao dịch khối lượng cực lớn, ghi song song nhiều nút: dùng UUID/autoincrement, tách số hiển thị ra field riêng |

- Bằng chứng: tài liệu Naming liệt kê chín cách đặt tên; child DocType không theo naming rule; bản amend có hậu tố `-1`, `-2` [DOC].
- Liên hệ lý thuyết HTTT: khóa chính tự nhiên và khóa thay thế (surrogate key); tính toàn vẹn thực thể.
- Bẫy lập luận: "Chuỗi chậm nên sai." Đúng là chậm hơn int nhưng với quy mô ERP vừa và nhỏ, chi phí này nhỏ so với lợi ích đọc được; quyết định chỉ sai ở quy mô lớn.

### QĐ-04.4. Vì sao Link không tạo FOREIGN KEY ở DB, kiểm ở tầng ứng dụng?

| Mục | Nội dung |
|---|---|
| Vấn đề | Giữ toàn vẹn tham chiếu (không có phiếu mượn trỏ tới sinh viên không tồn tại) |
| Frappe chọn | Field `Link` là cột chuỗi. Framework **không** tạo FOREIGN KEY: mã sinh định nghĩa bảng chỉ có cột, chỉ mục, unique [DOC, `database/schema.py`]. Tầng ứng dụng kiểm Link tồn tại khi lưu, và chặn xóa/hủy khi còn bị tham chiếu (`check_if_doc_is_linked`, thông báo "Cannot delete or cancel because ... is linked with ...") [DOC, `model/delete_doc.py`]. Tên hàm kiểm khi lưu: `[CẦN KIỂM]` |
| Phương án thay thế | (A) FOREIGN KEY thật ở DB. (B) FK + `ON DELETE CASCADE/SET NULL`. (C) Không kiểm gì (như NoSQL) |
| Tiêu chí so sánh | Mức bảo đảm toàn vẹn, khả năng tùy biến động, Dynamic Link, di chuyển dữ liệu/import, hiệu năng ghi, thông báo lỗi cho người dùng |
| Vì sao chọn | Lý do hợp lý [SL]: (1) **Dynamic Link** trỏ tới DocType nằm trong field khác, FK chuẩn không diễn đạt được; (2) Custom Field có thể thêm Link bất kỳ lúc nào, tạo/xóa FK động rất rủi ro; (3) thông báo lỗi nghiệp vụ dễ hiểu hơn lỗi SQL; (4) import dữ liệu lớn không bị vướng thứ tự bảng; (5) `Single`, `Virtual` DocType không có bảng thật |
| Đánh đổi | Được: linh hoạt, thông báo thân thiện, chung một cơ chế cho mọi loại link. Mất: **CSDL không tự bảo vệ**: xóa/sửa bằng SQL thô hoặc `frappe.db.delete`, `force`, script ngoài framework sẽ sinh **link mồ côi**. Mọi tích hợp ghi thẳng DB phải tự giữ toàn vẹn |
| Bối cảnh 2026 | Dữ liệu cấp cho RAG/LLM: link mồ côi khiến câu trả lời sai hoặc "ảo" (trích tới bản ghi không còn). Cần job kiểm tra toàn vẹn định kỳ trước khi lập chỉ mục/embedding |
| Khi nào nên đổi | Có nhiều hệ thống ghi thẳng vào DB, hoặc yêu cầu kiểm toán cứng: thêm FK ở DB cho cặp bảng ổn định, hoặc job đối soát hằng đêm |

- Bằng chứng: ``SHOW CREATE TABLE `tabMuon Sach`;`` không có `FOREIGN KEY` [rule 01 mục 5]. Thử xóa Sinh Vien đang được phiếu mượn tham chiếu trên Desk: bị chặn. Thử `DELETE FROM` bằng SQL thô: được, và phiếu mượn mồ côi (xem mục 5).
- Liên hệ lý thuyết HTTT: toàn vẹn tham chiếu (referential integrity) ở tầng CSDL so với tầng ứng dụng; kiến trúc nhiều tầng.
- Bẫy lập luận: "Không FK nghĩa là không có toàn vẹn." Sai: toàn vẹn được giữ ở tầng ứng dụng, nhưng chỉ khi **mọi** đường ghi đi qua tầng đó.

### QĐ-04.5. Vì sao child table là bảng riêng với `parent`, `parentfield`, `parenttype`?

| Mục | Nội dung |
|---|---|
| Vấn đề | Chứng từ có dòng chi tiết (hóa đơn nhiều dòng hàng); dòng không có ý nghĩa nếu thiếu chứng từ cha |
| Frappe chọn | Child DocType (`istable`) có bảng riêng, mỗi dòng mang `parent` (tên cha), `parenttype` (DocType cha), `parentfield` (field Table trong cha), `idx` (thứ tự dòng) [DOC]. Xóa cha thì xóa các dòng con theo `parenttype` và `parent` [DOC, `delete_doc.py`] |
| Phương án thay thế | (A) Bảng nối/chi tiết với FK cố định tới đúng một bảng cha (cách quan hệ chuẩn). (B) Mảng JSON lồng trong bản ghi cha. (C) Dùng chung một bảng chi tiết cho nhiều cha |
| Tiêu chí so sánh | Truy vấn dòng chi tiết, tái dùng một child cho nhiều cha, mô tả được bằng metadata, vòng đời gắn với cha |
| Vì sao chọn | Một child DocType như `Sales Invoice Item` dùng được ở nhiều cha (báo giá, đơn hàng, hóa đơn). Cặp `parenttype`/`parent` là tham chiếu **đa hình** (polymorphic) nên không cần mỗi cha một bảng nối [SL]. Dòng là bảng thật nên vẫn lọc/tổng hợp bằng SQL (ví dụ tổng số lượng theo mặt hàng) |
| Đánh đổi | Được: tái dùng, đồng nhất, truy vấn SQL bình thường. Mất: không thể FK thật vì `parent` trỏ tới nhiều bảng; xóa qua SQL thô để lại dòng con mồ côi; thao tác "lưu cả cha và con" tải nặng khi cha có hàng nghìn dòng; không thể quan hệ nhiều-nhiều tự nhiên (cần DocType trung gian) |
| Bối cảnh 2026 | Với RAG, một chứng từ (cha + con) nên được **làm phẳng thành một đoạn văn bản** trước khi nhúng; ranh giới "document" của Frappe trùng ranh giới đơn vị ngữ nghĩa này, một lợi thế [SL] |
| Khi nào nên đổi | Dòng chi tiết cần quan hệ riêng với nhiều thực thể khác, hoặc hàng triệu dòng: dùng DocType thường có Link ngược về cha |

- Bằng chứng: ``DESCRIBE `tabMuon Sach Item`;`` thấy `parent`, `parentfield`, `parenttype`, `idx`. Việc lưu ở dạng cột là suy ra từ cấu trúc bảng; tài liệu Child DocType chỉ mô tả bốn thuộc tính [DOC, CẦN KIỂM tên cột trong DB, kiểm bằng `DESCRIBE`].
- Liên hệ lý thuyết HTTT: thực thể yếu (weak entity), quan hệ cha–con, tập hợp (aggregate) trong mô hình hướng đối tượng.
- Bẫy lập luận: "Bảng con là một field JSON trong bảng cha." Sai: là bảng thật, mỗi dòng là một bản ghi.

### QĐ-04.6. Vì sao docstatus, submit bất biến, cancel và amend?

| Mục | Nội dung |
|---|---|
| Vấn đề | Chứng từ đã ghi sổ không được sửa lặng lẽ: cần bất biến và vết kiểm toán |
| Frappe chọn | DocType `is_submittable` có `docstatus`: 0 Draft, 1 Submitted, 2 Cancelled. Sau submit chỉ sửa field `allow_on_submit`. Chuyển 1→0 bị từ chối (`DocstatusTransitionError`), sửa bản đã hủy bị từ chối ("Cannot edit cancelled document"). Hủy xong thì **Amend**: tạo bản mới tên có hậu tố `-1` [DOC, `document.py`, Naming] |
| Phương án thay thế | (A) Cho sửa tự do + bảng nhật ký thay đổi (audit log). (B) Sổ cái chỉ thêm (append-only ledger), sửa bằng bút toán đảo. (C) Event sourcing |
| Tiêu chí so sánh | Bất biến, truy vết, dễ hiểu với kế toán, độ phức tạp, tuân thủ pháp lý |
| Vì sao chọn | Khớp thao tác của kế toán: chứng từ nháp, ghi sổ, hủy bằng bút toán đảo, lập chứng từ thay thế [SL]. Ba trạng thái số nguyên đủ đơn giản để mọi DocType dùng chung, và hook `on_submit`/`on_cancel` là điểm cố định để ghi/đảo sổ cái |
| Đánh đổi | Được: vết rõ ràng, chứng từ gốc còn nguyên sau khi hủy. Mất: thêm bước quy trình; sửa lỗi nhỏ phải cancel + amend; cancel dây chuyền khi nhiều chứng từ liên kết (`check_no_back_links_exist` chặn hủy nếu còn chứng từ khác tham chiếu [DOC]); trạng thái chỉ có 3 giá trị, quy trình phê duyệt nhiều bước cần Workflow riêng |
| Bối cảnh pháp lý (VN) | Luật Kế toán số 88/2015/QH13 hiệu lực từ 01/01/2017 [NG, thuvienphapluat.vn]. Nghị định 123/2020/NĐ-CP về hóa đơn, chứng từ: hóa đơn có sai sót xử lý bằng **thay thế hoặc điều chỉnh**, không sửa/xóa (Điều 19, đã được Nghị định 70/2025/NĐ-CP sửa đổi) [NG, CẦN KIỂM nội dung điều khoản hiện hành]; yêu cầu lưu trữ không bị thay đổi, sai lệch (Điều 6) [NG, CẦN KIỂM]. Số điều và hiệu lực cần đối chiếu văn bản gốc trước khi trích khi bảo vệ |
| Khi nào nên đổi | Cần quy trình duyệt nhiều cấp, hoặc bất biến mạnh về mặt mật mã (chữ ký số, hash chain): thêm Workflow, bản ghi hash, hoặc sổ cái chuyên dụng |

```mermaid
stateDiagram-v2
    [*] --> Draft: insert, docstatus 0
    Draft --> Draft: save
    Draft --> Submitted: submit, docstatus 1
    Submitted --> Submitted: update sau submit, chỉ field allow_on_submit
    Submitted --> Cancelled: cancel, docstatus 2
    Cancelled --> Draft: amend tạo bản mới name-1
    Draft --> [*]: delete
    Cancelled --> [*]: delete
```
*Hình T04.2. Vòng đời document submittable. Chuyển Submitted về Draft và sửa Cancelled bị từ chối.*
*Nguồn: [DOC] `frappe/model/document.py` (check_docstatus_transition), docs.frappe.io Naming.*

- Bằng chứng: tạo, submit, cancel, amend một Muon Sach, xem tên bản amend.
- Liên hệ lý thuyết HTTT: TPS (xử lý giao dịch), tính toàn vẹn và không chối bỏ (non-repudiation), vết kiểm toán (audit trail).
- Bẫy lập luận: "Submitted nghĩa là không sửa được gì." Không: field `allow_on_submit` vẫn sửa được (hook `on_update_after_submit`) [DOC].

### QĐ-04.7. Vì sao logic nghiệp vụ nằm trong controller hook và `doc_events`, không trong trigger/stored procedure?

| Mục | Nội dung |
|---|---|
| Vấn đề | Đặt quy tắc nghiệp vụ ở đâu để kiểm thử, tùy biến, nâng cấp được |
| Frappe chọn | Controller `<doctype>.py` là class kế thừa `Document` với các hook theo sự kiện. Thứ tự (theo bảng tài liệu): insert: `before_insert`, `before_naming`, `autoname`, `before_validate`, `validate`, `before_save`, `db_insert`, `after_insert`, `on_update`, `on_change`; submit: `before_validate`, `validate`, `before_submit`, `db_update`, `on_update`, `on_submit`, `on_change`; cancel: `before_cancel`, `db_update`, `on_cancel`, `on_change` [DOC]. App khác can thiệp qua `doc_events` trong `hooks.py`: `run_method` chạy hook của controller trước, rồi các handler trong `doc_events` (DocType cụ thể trước, `"*"` sau) [DOC, `document.py`] |
| Phương án thay thế | (A) Trigger/stored procedure trong DB. (B) Service layer riêng (microservice/domain service). (C) Rule engine/Workflow khai báo |
| Tiêu chí so sánh | Kiểm thử, kiểm soát phiên bản, khả năng tùy biến không sửa gốc, di động giữa DBMS, giao dịch, hiệu năng, khả năng cưỡng chế khi ghi thẳng DB |
| Vì sao chọn | Logic bằng Python nằm trong Git, gỡ lỗi và kiểm thử được; di động giữa MariaDB/PostgreSQL; `doc_events` cho app khác chèn logic mà không sửa controller gốc (nguyên lý đóng–mở) [SL]. Lỗi `frappe.throw` làm hủy giao dịch nên nhất quán với ACID |
| Đánh đổi | Được: dễ phát triển, dễ tùy biến, thông báo lỗi thân thiện. Mất: **chỉ có tác dụng khi ghi qua tầng Document**; SQL thô, `db.set_value`, `db_update` bỏ qua hook; thứ tự nhiều handler `doc_events` dễ gây xung đột; logic phân tán ở nhiều app khó theo dõi |
| Bối cảnh 2026 | Tích hợp AI (agent gọi hàm) nên đi qua tầng Document/REST để hook và phân quyền vẫn chạy, không ghi thẳng DB. Đây là lý do **không** cho agent quyền SQL [SL] |
| Khi nào nên đổi | Nhiều hệ thống cùng ghi vào một DB: đặt ràng buộc cốt lõi (CHECK, FK, trigger) ở DB; logic vượt biên DocType hoặc cần quy mô riêng: tách service |

- Bằng chứng: viết `validate` ném `frappe.throw` rồi lưu thử; mục 5 minh họa rollback.
- `override_doctype_class` là hook nâng cao: tài liệu khuyên dùng `doc_events` trước [DOC]. Hook thay thế ở bản mới (`extend_doctype_class`, v16) chỉ thấy ở nguồn bên thứ ba: [CẦN KIỂM].
- Liên hệ lý thuyết HTTT: quy tắc nghiệp vụ trong tầng nghiệp vụ của kiến trúc nhiều tầng; ACID; kiểm soát toàn vẹn ngữ nghĩa.
- Bẫy lập luận: "Logic ở controller thì luôn được cưỡng chế." Sai: chỉ khi đi qua Document API.

### QĐ-04.8. Vì sao tùy biến không sửa mã gốc (Custom Field, Property Setter, app riêng, fixtures)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Khách hàng nào cũng cần thêm field/đổi nhãn/đổi quy tắc, nhưng sản phẩm gốc phải nâng cấp được |
| Frappe chọn | Customize Form **không sửa DocType gốc**: nó tạo bản ghi ghi đè, gồm Custom Field (field riêng của site) và Property Setter (ghi đè thuộc tính) [DOC]; từ v13 gồm cả `DocType Link`, `DocType Action` tùy biến. Logic thêm qua `doc_events`/app riêng. Mang tùy biến sang môi trường khác bằng `fixtures` trong `hooks.py` và `bench export-fixtures` [DOC] |
| Phương án thay thế | (A) Fork và sửa trực tiếp mã nguồn. (B) Plugin/extension point cố định của sản phẩm. (C) Cấu hình hóa hoàn toàn (feature flag, bảng tham số) |
| Tiêu chí so sánh | Chi phí nâng cấp, rủi ro mất tùy biến, độ sâu tùy biến, khả năng theo Git, kỹ năng cần có |
| Vì sao chọn | Nguyên lý **đóng–mở** (open/closed): mở để mở rộng, đóng với sửa đổi [SL]. Gốc và tùy biến nằm ở hai nơi tách biệt nên nâng cấp gốc không đè tùy biến. Fork thì mỗi lần nâng cấp là một lần gộp mã đau đớn |
| Đánh đổi | Được: nâng cấp an toàn hơn, nhiều site cùng một mã nhưng khác tùy biến (đa thuê bao). Mất: tùy biến lưu trong database, **dễ quên đưa vào Git** (fixtures); Client/Server Script tiện nhưng khó kiểm thử; tùy biến phụ thuộc tên field/ hook của gốc nên khi gốc đổi vẫn có thể vỡ; DocType tạo ở site không bật Developer Mode chỉ nằm trong DB [SL, CẦN KIỂM] |
| Bối cảnh 2026 | Tùy biến có thể do AI sinh (Server Script, Custom Field). Cần xem như mã: qua kiểm duyệt, nằm trong Git, không áp thẳng lên production [SL] |
| Khi nào nên đổi | Tùy biến vượt quá giới hạn Customize Form (đổi cấu trúc hành vi lõi): viết app riêng + `override_doctype_class`; nếu cần sửa sâu thường xuyên, xem lại việc có nên dùng sản phẩm gốc không (build vs buy) |

| Công cụ | Lưu ở đâu | Vào Git? | Dùng khi |
|---|---|---|---|
| Customize Form (Custom Field, Property Setter) | Database của site | Chỉ khi xuất fixtures | Thêm field, đổi nhãn nhanh |
| Client/Server Script | Database | Chỉ khi fixtures | Thử nghiệm, logic nhỏ |
| App riêng + `hooks.py` | Mã nguồn | Có | Dự án thật, logic nghiêm túc |

- Bằng chứng: thêm Custom Field vào ToDo, kiểm ``DESCRIBE `tabToDo`;`` thấy cột mới (Custom Field thành cột thật).
- Liên hệ lý thuyết HTTT: bảo trì phần mềm, quản lý cấu hình, build vs buy.
- Bẫy lập luận: "Tùy biến trên site dev là đủ." Sai: quên `export-fixtures` thì production không có.

### QĐ-04.9. Làm sao tiến hóa lược đồ khi đổi field (schema evolution)?

| Mục | Nội dung |
|---|---|
| Vấn đề | Đổi tên, đổi kiểu, xóa field khi bảng đã có dữ liệu thật |
| Frappe chọn | `bench migrate` so `doctype.json` với bảng hiện có rồi đồng bộ: tạo bảng, thêm cột, đổi kiểu cột khi định nghĩa khác nhau. Mã `schema.py` gom thay đổi vào danh sách đổi kiểu, mặc định, chỉ mục, unique; **chặn thu nhỏ độ dài varchar** nếu dữ liệu hiện có dài hơn; **không có thao tác xóa cột** trong lớp đó [DOC, `database/schema.py`]. Thay đổi dữ liệu phức tạp viết thành **patch** (`patches.txt`) [DOC, CẦN KIỂM chi tiết ở v15] |
| Phương án thay thế | (A) Migration tường minh từng bước do lập trình viên viết (Alembic, Django migrations). (B) Schema-on-read, không cần migrate. (C) Mô hình expand–contract (thêm cột mới, sao chép, bỏ cột cũ qua nhiều bản phát hành) |
| Tiêu chí so sánh | An toàn dữ liệu, tự động, khả năng quay lui, thời gian khóa bảng, kiểm soát |
| Vì sao chọn | Đồng bộ **khai báo** (declarative): trạng thái mong muốn là JSON, engine tự tính khác biệt, khớp triết lý metadata. Nhanh cho thay đổi phổ biến (thêm field). Không xóa cột để tránh mất dữ liệu ngoài ý muốn [SL] |
| Đánh đổi | Được: đơn giản, ít việc tay. Mất: **đổi kiểu không có đường quay lui**; đổi `fieldname` thì engine thấy "field cũ biến mất, field mới xuất hiện", dữ liệu không tự chuyển (phải viết patch); đổi kiểu sang kiểu hẹp hơn có thể cắt hoặc ép sai dữ liệu; ALTER lớn có thể khóa bảng |
| Bối cảnh 2026 | Đổi field mô tả/dùng cho embedding đồng nghĩa phải **tạo lại embedding** (mục 3 và QĐ-04.10); lược đồ ổn định, có phiên bản là điều kiện để text-to-SQL của LLM không sinh truy vấn sai |
| Khi nào nên đổi | Bảng hàng chục triệu dòng, hệ thống 24/7: dùng expand–contract và công cụ đổi lược đồ online; luôn sao lưu trước migrate |

- Bằng chứng: đổi `Data` sang `Int` trên field đã có chuỗi "abc" rồi migrate trên site thử (mục 5, tình huống F3). `bench --site <site> backup` trước.
- Liên hệ lý thuyết HTTT: bảo trì HTTT, quản lý thay đổi, di trú dữ liệu.
- Bẫy lập luận: "Migrate tự bảo đảm dữ liệu." Sai: nó chỉ đồng bộ cấu trúc.

### QĐ-04.10. Bối cảnh 2026: DocType "sẵn sàng cho AI", embedding lưu ở đâu?

| Mục | Nội dung |
|---|---|
| Vấn đề | Cho LLM đọc/hỏi dữ liệu ERP và gọi hành động mà không phá toàn vẹn, không lộ dữ liệu |
| Frappe chọn | Không có "AI trong DocType" như tính năng lõi đã xác minh. Nhưng DocType sẵn có ba nền: (1) metadata mô tả field, (2) REST `/api/resource/:doctype` và `/api/method/<hàm whitelist>` có xác thực token và kiểm quyền người gọi [DOC], (3) dữ liệu quan hệ chuẩn hóa. Kiểu field `VECTOR` trong DocType: chưa thấy xác nhận; diễn đàn Frappe ghi chưa có và cột vector phải thêm trực tiếp, truy vấn bằng SQL [NG, discuss.frappe.io, CẦN KIỂM hiện trạng 2026] |
| Phương án thay thế | Chỗ lưu embedding: (A) field/cột trong bảng DocType. (B) Bảng riêng (DocType phụ hoặc bảng ngoài ORM) có `ref_doctype` + `ref_name` + vector. (C) Kho vector ngoài (pgvector, Qdrant...), đồng bộ bằng background job |
| Tiêu chí so sánh | Đồng bộ với dữ liệu gốc, quyền truy cập, chi phí nâng cấp (đổi mô hình embedding), hiệu năng ANN, độ phức tạp vận hành |
| Vì sao chọn (khuyến nghị) | Phương án B hoặc C. Vector không thuộc mô hình nghiệp vụ, đổi mô hình embedding là tạo lại toàn bộ, không muốn làm bảng giao dịch phình. Dòng vector chỉ giữ `ref_doctype`, `ref_name`, `modified` gốc để biết lỗi thời, và **phải mang thông tin quyền** để lọc kết quả theo người hỏi (xem [thẻ 05](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/05-phan-quyen.md)) [SL] |
| Đánh đổi | A: đơn giản nhưng khó bảo trì và Frappe chưa hỗ trợ kiểu vector trong DocType [CẦN KIỂM]. B: gần dữ liệu, dùng được MariaDB Vector (`VECTOR(N)`, từ 11.7.1, ổn định ở 11.8 LTS) [TECH, mariadb.com], nhưng ngoài ORM. C: mạnh về ANN nhưng thêm hệ thống và rủi ro lệch dữ liệu |
| Bối cảnh 2026 | Text-to-SQL: cho LLM xem metadata (tên bảng `tab...`, `fieldname`, `fieldtype`, `options`, mô tả) thì tăng đúng; nhưng để an toàn nên dùng **function calling qua REST/hàm whitelist** (kiểm quyền, chạy hook) thay vì cấp SQL thô [SL]. Chi tiết chuỗi RAG: [thẻ 06](file:///Users/anhnon/DUT/HTTT/knowledge/the-vi-sao/06-frappe-ai-vector-rag.md) |
| Khi nào nên đổi | Khi Frappe có kiểu field vector chính thức và quyền trong truy vấn vector, ưu tiên A/B trong ORM; khi dữ liệu vượt quy mô ANN của DBMS, chuyển sang C |

- Việc nên làm để DocType "sẵn sàng cho AI" [SL]: viết `label`/`description` rõ nghĩa; dùng `Select` với `options` thay chuỗi tự do; giữ `title_field`, `search_fields` có nghĩa; hạn chế field `Data` mơ hồ; không nhồi nhiều ý vào một field `Text`.
- Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP (dữ liệu cá nhân): gửi dữ liệu khách hàng sang LLM ngoài cần cơ sở pháp lý và giảm thiểu dữ liệu [NG, CẦN KIỂM điều khoản cụ thể].
- Liên hệ lý thuyết HTTT: chất lượng dữ liệu, siêu dữ liệu, quản trị dữ liệu (data governance).
- Bẫy lập luận: "Cứ nhúng hết bảng vào vector DB." Sai: mất quyền truy cập, lỗi thời, và rò dữ liệu.

---

## 3. Ví dụ mô hình: app thư viện

```mermaid
erDiagram
    SinhVien ||--o{ MuonSach : "Link sinh_vien"
    MuonSach ||--|{ MuonSachItem : "Table chi_tiet"
    Sach ||--o{ MuonSachItem : "Link sach"
    SinhVien {
        string name PK "autoname field ma_sv"
        string ho_ten
    }
    Sach {
        string name PK "format SACH-#####"
        string tieu_de
        string trang_thai
    }
    MuonSach {
        string name PK "naming series MS-.YYYY.-.#####"
        string sinh_vien "Link, khong co FK that"
        string ten_sv "fetch_from"
        int docstatus "0, 1, 2"
    }
    MuonSachItem {
        string name PK
        string parent "ten MuonSach"
        string parentfield "chi_tiet"
        string parenttype "MuonSach"
        int idx
        string sach "Link"
    }
```
*Hình T04.3. DocType quản lý mượn sách. Các cạnh là Link/Table ở tầng ứng dụng, không phải FOREIGN KEY của DB.*
*Nguồn: [SL] ví dụ minh họa; quy ước cột chuẩn theo [DOC].*

Quy ước cột chuẩn của mọi bảng: `name`, `creation`, `modified`, `modified_by`, `owner`, `docstatus`, `idx`; bảng con thêm `parent`, `parentfield`, `parenttype` [DOC, CẦN KIỂM danh sách đầy đủ ở v15, kiểm bằng `DESCRIBE`].

Các loại DocType đặc biệt và lý do tồn tại:

| Loại | Cờ | Vì sao có | Ví dụ |
|---|---|---|---|
| Thường | – | Thực thể/chứng từ phổ biến | Customer |
| Single | `issingle` | Cấu hình một bản ghi, không cần bảng nhiều dòng (lưu ở `tabSingles`) | System Settings |
| Child | `istable` | Dòng chi tiết gắn cha (QĐ-04.5) | Sales Invoice Item |
| Submittable | `is_submittable` | Chứng từ bất biến (QĐ-04.6) | Sales Invoice |
| Tree | `is_tree` | Phân cấp bằng nested set, cột `lft`, `rgt` [DOC, CẦN KIỂM] | Account |
| Virtual | `is_virtual` | Dữ liệu từ nguồn ngoài qua controller, không bảng; có từ v13 [DOC] | Dữ liệu API ngoài |

---

## 4. Phân tích sơ đồ gốc

[DocType.png](file:///Users/anhnon/DUT/HTTT/docs/architect/DocType.png) vẽ: Authoring (DocType Builder, Custom Field) → `doctype.json` (6 nhóm: Identity & state, Naming rule, Fields[], Permissions[], Display & search, Links & actions) → `bench migrate` (4 bước: schema diff, sync database, cache metadata, bind controller) → bốn đầu ra (Database `tab<DocType>`, Desk UI, REST API, Controller). Thông điệp: "Define once, generate everywhere" [HÌNH].

Giữ nguyên: sáu nhóm metadata, cột chuẩn, bảng REST, ba docstatus.

| Sơ đồ vẽ | Thực tế | Vì sao cần biết |
|---|---|---|
| "4. Bind controller" là bước cuối của `bench migrate` | Controller được nạp **lúc chạy**: khi tạo `Document` của DocType, Frappe tìm class theo tên DocType và module. Migrate không gắn hook nào [DOC, SL, CẦN KIỂM chi tiết nạp] | Hiểu hook chạy lúc request, và `doc_events` có hiệu lực ngay khi nạp app |
| "3. Cache metadata" nằm trong migrate | Metadata được đọc và cache lúc cần; migrate **xóa cache** để lần đọc sau nạp metadata mới [SL, CẦN KIỂM] | Lỗi "đổi DocType mà form không đổi": thường do cache, chạy `bench clear-cache` |
| Desk UI "builds form" từ migrate | Form dựng ở trình duyệt từ metadata do server trả lúc chạy, không sinh file tĩnh | Đổi Property Setter có hiệu lực không cần migrate lại giao diện |
| "export JSON" từ DocType Builder | Ra file JSON trong app khi bật Developer Mode và DocType chuẩn; DocType custom chỉ ở DB [SL, CẦN KIỂM] | Quyết định có theo Git hay không |
| Custom Field vẽ như một cách "extend" DocType | Lưu trong bảng riêng `tabCustom Field`, hợp nhất vào Meta lúc chạy và thành cột thật lúc đồng bộ [DOC] | Hiểu vì sao cần `export-fixtures` |
| Thiếu | Cơ chế `doc_events`, quy tắc kiểm Link, Workflow, Property Setter, kiểm tra quyền khi gọi API, phân tách hai thời điểm (migrate và runtime) | Phần hay bị hỏi khi bảo vệ |

*Nguồn: đối chiếu [HÌNH] với [DOC]; cột "Thực tế" có phần [SL]. Khi bảo vệ, nói "về mặt khái niệm" nếu bám sơ đồ.*

---

## 5. Phân tích lỗi (failure analysis)

| Mã | Sự cố | Cơ chế | Phát hiện | Khắc phục / phòng ngừa |
|---|---|---|---|---|
| F1 | `validate` ném `frappe.throw` | Ngoại lệ lan lên, giao dịch hủy, không bản ghi nào được ghi [DOC, `document.py` không bắt ngoại lệ; rollback ở tầng request: CẦN KIỂM] | Thông báo lỗi trên form, log | Đây là hành vi mong muốn. Nhớ: `frappe.db.commit()` thủ công trong hook phá tính nguyên tử |
| F2 | Xóa bản ghi bằng SQL thô tạo **link mồ côi** (ví dụ xóa `tabSinh Vien` mà phiếu mượn còn tham chiếu; xóa `tabMuon Sach` để lại dòng con) | Không FOREIGN KEY; kiểm Link và xóa dây chuyền nằm ở tầng ứng dụng [DOC] | Truy vấn đối soát: `LEFT JOIN` tìm dòng không có cha; trường hợp Link thì form báo giá trị không tìm thấy | Không dùng SQL thô để xóa; dùng `frappe.delete_doc`; job đối soát định kỳ; xem xét FK cho cặp bảng ổn định |
| F3 | `migrate` đổi `fieldtype` khi bảng có dữ liệu | Engine thấy định nghĩa cột khác thì `ALTER ... MODIFY`; dữ liệu không ép được có thể bị cắt/NULL tùy chế độ SQL [DOC, `schema.py`; kết quả chính xác CẦN KIỂM bằng thử] | So sánh số dòng/giá trị trước và sau; log migrate | Sao lưu trước; thử trên bản sao; dùng expand–contract (thêm field mới, patch chuyển dữ liệu, bỏ field cũ); chỉ đổi kiểu tương thích |
| F4 | Đổi `fieldname` | Engine coi là field mới; cột cũ vẫn còn, dữ liệu cũ không sang cột mới [SL, CẦN KIỂM] | Cột mới rỗng | Viết patch sao chép; hoặc dùng công cụ đổi tên |
| F5 | Quên `export-fixtures` | Custom Field chỉ ở database dev | Production thiếu field, báo cáo lỗi | Đưa fixtures vào quy trình phát hành, kiểm bằng so sánh |
| F6 | Cache metadata cũ | Meta nằm trong cache | Form/API không phản ánh thay đổi | `bench clear-cache`, `bench restart` |
| F7 | Cancel chứng từ còn chứng từ khác tham chiếu | `check_no_back_links_exist` chặn hủy [DOC] | Thông báo chặn | Hủy theo thứ tự ngược; hoặc amend các chứng từ phụ thuộc |
| F8 | Ghi thẳng DB bỏ qua hook | `db_update`, `frappe.db.set_value` không chạy `validate` | Dữ liệu sai quy tắc nhưng vẫn lưu | Quy ước: ghi qua `doc.save()` hoặc `frappe.get_doc`, đặt ràng buộc ở DB cho quy tắc cốt lõi |

---

## 6. Tình huống thiết kế

### TH-1. Thiết kế DocType cho nghiệp vụ "Phiếu nhập kho vật tư" của một xưởng nhỏ

**Yêu cầu:** thủ kho lập phiếu nhập, mỗi phiếu nhiều dòng vật tư; số phiếu liên tục theo năm; sau khi duyệt không được sửa; kế toán cần tra theo nhà cung cấp; một khách hàng muốn thêm trường "Biển số xe giao hàng".

**Lời giải:**

| Quyết định | Chọn | Lý do | Đánh đổi |
|---|---|---|---|
| Tách DocType | `Phieu Nhap Kho` (cha) + `Phieu Nhap Kho Item` (child) + `Vat Tu`, `Nha Cung Cap` (danh mục) | Dòng không tồn tại nếu thiếu phiếu (QĐ-04.5); danh mục tái dùng | Cần thêm hai DocType danh mục |
| Naming | `format:PNK-{YYYY}-{#####}` hoặc naming series | Số có nghĩa, liên tục theo năm (QĐ-04.3). Danh mục `Vat Tu`: `field:ma_vat_tu` | Đổi mã vật tư phải Rename |
| Submittable | **Có** (`is_submittable`) | Phiếu nhập làm thay đổi tồn kho, có giá trị đối chiếu kế toán; sau submit bất biến, sai sót thì cancel + amend (QĐ-04.6) | Thêm bước duyệt; sửa lỗi nhỏ tốn thao tác |
| Link | `nha_cung_cap` Link, `vat_tu` Link trong child | Toàn vẹn kiểm ở ứng dụng; chặn xóa vật tư đã có phiếu (QĐ-04.4) | Không FK ở DB |
| Quy tắc | `validate`: số lượng > 0, tối đa N dòng; `on_submit`: cộng tồn kho; `on_cancel`: trừ ngược | Hook cố định điểm ghi/đảo sổ (QĐ-04.7) | Chỉ hiệu lực khi đi qua Document |
| Field "Biển số xe" | Customize Form tạo **Custom Field** nếu đặt ở DocType chuẩn; vì đây là DocType của chính ta thì thêm thẳng vào JSON | Không sửa gốc nếu là DocType sản phẩm có sẵn (QĐ-04.8) | Nếu dùng Custom Field phải xuất fixtures |
| Danh mục lý do nhập | `Select` hoặc DocType nhỏ | Select khi ít và ổn định; DocType khi người dùng tự thêm | Select đổi giá trị phải migrate dữ liệu |

**Khi nào đổi:** nhập kho hàng triệu dòng/tháng: tách bảng tồn kho tổng hợp, không cộng dồn bằng `frappe.db.set_value` từng dòng (tranh chấp ghi); cần duyệt nhiều cấp: thêm Workflow.

### TH-2. Chọn "submittable" hay không cho `Danh Gia Nhan Vien` và `Phieu Muon Sach`

**Lời giải:**
- `Danh Gia Nhan Vien`: **không** submittable ban đầu. Nội dung cần sửa thường xuyên, không ghi sổ. Dùng `track_changes` để có lịch sử sửa. Nếu pháp lý/nội quy yêu cầu chốt kết quả thì dùng Workflow (trạng thái "Đã chốt") thay vì docstatus.
- `Phieu Muon Sach`: **có**, vì tồn kho sách và trách nhiệm trả sách cần đóng băng sau khi cho mượn; sửa phiếu qua cancel/amend để thủ thư không sửa lặng lẽ.
- Nguyên tắc chung: chỉ chọn submittable khi có **tác động phụ ra ngoài chứng từ** (kho, tiền, công nợ) hoặc **yêu cầu bất biến**. Nếu chỉ là hồ sơ thông tin thì `track_changes` đủ [SL].

---

## 7. Minh chứng thực hành

Chuẩn bị: `bench --site site1.local set-config developer_mode 1`, `bench new-app thu_vien`, `bench --site site1.local install-app thu_vien`. Dựng bốn DocType như Hình T04.3 trong Desk (module "Thu Vien"), `Muon Sach` đặt `is_submittable`.

```python
# thu_vien/thu_vien/doctype/muon_sach/muon_sach.py
import frappe
from frappe.model.document import Document

class MuonSach(Document):
    def validate(self):                      # chạy cả insert lẫn save
        if len(self.chi_tiet) > 5:
            frappe.throw("Mỗi lần mượn tối đa 5 cuốn")   # rollback toàn bộ

    def on_submit(self):                     # tác động sang document khác
        for d in self.chi_tiet:
            frappe.db.set_value("Sach", d.sach, "trang_thai", "Dang muon")
```

| Kiểm chứng | Lệnh | Điều cần thấy |
|---|---|---|
| Bảng và cột thật | ``bench --site site1.local mariadb`` rồi ``DESCRIBE `tabMuon Sach Item`;`` | Có `parent`, `parentfield`, `parenttype`, `idx`, cột `sach` |
| Không có FK | ``SHOW CREATE TABLE `tabMuon Sach`;`` | Không có `FOREIGN KEY` |
| Link mồ côi | `DELETE FROM \`tabSinh Vien\` WHERE name='SV001';` rồi mở phiếu mượn | Phiếu còn trỏ tới SV001 (chỉ làm trên site thử) |
| Rollback | Thêm 6 dòng chi tiết rồi Save | Báo lỗi, không có bản ghi mới |
| Cancel, amend | Submit, Cancel, Amend | Bản mới tên `...-1` |
| Custom Field thành cột | Customize Form thêm field vào ToDo, `DESCRIBE \`tabToDo\`;` | Cột mới xuất hiện |
| REST | `curl -H "Authorization: token <key>:<secret>" "http://site1.local:8000/api/resource/Muon%20Sach"` | JSON danh sách, chỉ các bản ghi user được xem |

Xuất tùy biến vào Git:
```python
# hooks.py
fixtures = [{"dt": "Custom Field", "filters": [["module", "=", "Thu Vien"]]}]
```
```bash
bench --site site1.local export-fixtures
```

---

## 8. Câu hỏi phản biện

1. Vì sao metadata-driven? Khi nào code-first (Django) thắng?
   <details><summary>Gợi ý</summary>Vấn đề: nhất quán bảng/form/API/quyền cho hàng trăm chứng từ và tùy biến theo khách. Frappe: một <code>doctype.json</code> làm nguồn sự thật. Thay thế: ORM code-first, low-code, schema-on-read. Đánh đổi: lớp trừu tượng dày, logic phức tạp vẫn viết code. Code-first thắng khi miền hẹp, ít thực thể, cần kiểm soát mịn và hiệu năng cao.</details>
2. Vì sao mỗi DocType một bảng thật mà không dùng EAV? Custom Field thì sao?
   <details><summary>Gợi ý</summary>ERP sống bằng báo cáo, lọc, join: cột thật có kiểu và chỉ mục, EAV cần pivot. Custom Field vẫn thêm cột thật. Mất: ALTER TABLE, giới hạn số cột. EAV/JSON hợp cho thuộc tính thưa, rất nhiều.</details>
3. Vì sao `name` là chuỗi? Nếu hệ thống ghi song song lớn thì sao?
   <details><summary>Gợi ý</summary>Số chứng từ có nghĩa nghiệp vụ, Link và URL đọc được. Mất: chỉ mục nặng hơn, Rename phải cập nhật mọi Link, series tranh chấp khi ghi đồng thời. Quy mô lớn/phân tán: UUID hoặc autoincrement, số hiển thị tách field riêng.</details>
4. Link không có FOREIGN KEY. Rủi ro và cách giảm?
   <details><summary>Gợi ý</summary>Rủi ro: SQL thô, import, tích hợp ngoài tạo link mồ côi. Giảm: mọi ghi đi qua Document API, chặn xóa khi còn tham chiếu, job đối soát, FK cho cặp bảng ổn định. Lý do bỏ FK [SL]: Dynamic Link, Custom Field động, Virtual/Single DocType.</details>
5. Child table dùng `parent`/`parenttype` thay vì bảng nối riêng. Được và mất gì?
   <details><summary>Gợi ý</summary>Được: một child dùng cho nhiều cha, đồng nhất, vẫn là bảng SQL. Mất: không FK thật, mồ côi khi xóa thô, khó quan hệ nhiều-nhiều. Nhiều-nhiều thì dùng DocType trung gian.</details>
6. Vì sao chứng từ đã submit không được sửa? Liên hệ kế toán, kiểm toán.
   <details><summary>Gợi ý</summary>Bất biến và vết kiểm toán: sai sót xử lý bằng chứng từ thay thế/điều chỉnh, không tẩy xóa (Nghị định 123/2020 về hóa đơn [CẦN KIỂM điều khoản]). Frappe: cancel giữ bản cũ, amend tạo bản mới <code>-1</code>. Hạn chế: không phải bất biến mật mã; người có quyền SQL vẫn sửa được.</details>
7. Vì sao logic ở controller thay vì trigger DB? Khi nào ngược lại?
   <details><summary>Gợi ý</summary>Python trong Git, kiểm thử được, di động, <code>doc_events</code> mở rộng không sửa gốc. Mất: ghi thô bỏ qua hook. Ràng buộc cốt lõi cần cưỡng chế mọi đường ghi (nhiều hệ thống ghi chung DB) thì đặt CHECK/FK/trigger ở DB.</details>
8. Đổi `fieldtype` của field đã có dữ liệu: điều gì xảy ra, làm an toàn thế nào?
   <details><summary>Gợi ý</summary>Migrate thấy định nghĩa khác và ALTER cột; không có quay lui, giá trị không ép được có thể mất. An toàn: sao lưu, thử bản sao, expand–contract với patch chuyển dữ liệu.</details>
9. Vì sao tùy biến bằng Custom Field/app riêng tốt hơn sửa trực tiếp mã gốc? Mặt trái?
   <details><summary>Gợi ý</summary>Đóng–mở: gốc nâng cấp không đè tùy biến. Mặt trái: tùy biến ở database dễ quên đưa vào Git (fixtures), phụ thuộc tên field/hook gốc.</details>
10. Muốn làm chatbot hỏi đáp trên ERPNext: embedding đặt ở đâu, và vì sao không cho LLM sinh SQL chạy thẳng?
    <details><summary>Gợi ý</summary>Bảng/kho vector riêng với <code>ref_doctype</code>, <code>ref_name</code>, thông tin quyền, đồng bộ bằng job; kiểu vector chưa là field type của DocType [CẦN KIỂM]. Không cấp SQL thô vì bỏ qua hook và phân quyền, rò dữ liệu; dùng REST/hàm whitelist với quyền của người hỏi.</details>

---

## 9. Nguồn đã dùng

- [DOC] docs.frappe.io/framework/user/en/basics/doctypes (và các trang naming, controllers, child-doctype, customize, virtual-doctype); docs.frappe.io/framework/user/en/api/rest.
- [DOC] github.com/frappe/frappe, nhánh version-15: `frappe/model/document.py`, `frappe/model/delete_doc.py`, `frappe/database/schema.py`.
- [TECH] mariadb.com/docs (Vector overview).
- [NG] discuss.frappe.io (chủ đề MariaDB 11.7 vector search, MariaDB 11.8 trên Frappe Cloud); thuvienphapluat.vn (Nghị định 123/2020/NĐ-CP, Nghị định 70/2025/NĐ-CP, Luật Kế toán 2015).
- Các mục gắn `[SL]` là lập luận thiết kế, không phải phát ngôn của nhóm Frappe.
