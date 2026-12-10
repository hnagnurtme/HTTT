# Cơ chế hoạt động và kiến trúc bảo mật của PAAMS AI Chatbot

Trợ lý AI của PAAMS tách riêng phần xử lý ngôn ngữ khỏi quyền truy cập dữ liệu. Mô hình ngôn ngữ (LLM) trên Cloud hoặc máy nội bộ nhận câu hỏi tiếng Việt, chọn hàm tra cứu phù hợp và viết lại kết quả sao cho dễ đọc. Toàn bộ việc kiểm tra vai trò cán bộ, giới hạn địa bàn, truy vấn PostgreSQL, che danh tính công dân và đối chiếu số liệu gốc đều do mã Python phía backend Frappe thực hiện.

## Vai trò của LLM và so sánh với MCP

Khi gọi API sang Gemini, Groq hay Ollama qua `ai-gateway`, mô hình chỉ xử lý ba việc thuần ngôn ngữ:

1. Chọn từ 1 đến 3 công cụ tra cứu phù hợp trong `TOOL_SCHEMAS` qua endpoint `/v1/chat/plan` khi câu hỏi ở dạng ngôn ngữ tự nhiên. Các câu hỏi đã nêu rõ mã hồ sơ (`THUA-00030`, `HD-2026-0019`) hoặc hỏi thẳng quy định pháp luật đi theo nhánh Fast-Path của backend và bỏ qua bước gọi AI này.
2. Tạo vector 1024 chiều qua `/v1/embed` (`gemini-embedding-001`) để tìm kiếm ngữ nghĩa khi chạy ở chế độ `cloud_hybrid`. Khi chuyển sang `on_premise` hoặc khi API embedding gặp lỗi 429, backend tự chuyển sang PostgreSQL Full-Text Search trên cột `search_tsv`.
3. Viết câu trả lời tiếng Việt mạch lạc kèm mã trích dẫn `[E1]`, `[E2]` qua `/v1/chat/synthesize`, dựa duy nhất trên các khối dữ liệu `evidence_blocks` đã được che thông tin cá nhân.

Cơ chế này có cùng tư tưởng tách biệt công cụ với Model Context Protocol (MCP): AI không được chạy SQL trực tiếp mà chỉ đề xuất gọi hàm nằm trong danh sách chỉ đọc `TOOL_SCHEMAS` tại [tools.py](../paams/paams/ai/tools.py). Khác với MCP chuẩn mở dùng JSON-RPC để kết nối nhiều ứng dụng AI bên ngoài vào một máy chủ chung, bộ công cụ của PAAMS chạy trực tiếp bên trong tiến trình Frappe để kế thừa phiên đăng nhập `frappe.session.user`, vai trò RBAC và `User Permission` theo địa bàn mà không phải dựng thêm một lớp xác thực tách rời. Vì 10 hàm trong `TOOL_SCHEMAS` đã là giao diện chỉ đọc chuẩn hóa, hệ thống có thể bọc thêm một lớp MCP server phía trước trong tương lai mà không phải sửa phần nghiệp vụ.

## Luồng xử lý một câu hỏi từ đầu đến cuối

Một yêu cầu hỏi đáp đi qua 8 bước nối tiếp từ giao diện React đến cơ sở dữ liệu và quay lại màn hình:

1. Giao diện `ChatPanel.tsx` gọi hàm `paams.ai.chat.ask` kèm nội dung câu hỏi, `session_id` và ngữ cảnh trang đang mở (`context_doctype`, `context_name`). Cookie phiên đăng nhập Frappe đi kèm theo request.
2. Backend đọc vai trò và phạm vi địa bàn thực của người dùng qua `get_user_access_profile()`, đồng thời kiểm tra công tắc bật/tắt `ai_chat_enabled` và chế độ chạy `ai_runtime_mode` trong `PAAMS Settings`.
3. Lớp 1 (`check_domain_access_and_scope` trong [policy_guard.py](../paams/paams/ai/policy_guard.py)) kiểm tra các mẫu Prompt Injection, SQL Injection, phạm vi phân hệ và tên thôn được nhắc tới. Nếu sai quyền hoặc câu hỏi nằm ngoài nghiệp vụ PAAMS (như hỏi giá vàng, thời tiết), backend chặn ngay và không gọi CSDL hay LLM.
4. Lớp 2a (`extract_entities_and_fast_path`) khớp nhanh mã hồ sơ hoặc câu hỏi quy định pháp lý. Nếu chưa rõ, backend gửi danh sách tool hợp lệ của vai trò đó sang `POST /v1/chat/plan` và lọc bỏ mọi mã hồ sơ do AI tự thêm vào khi mã đó không có trong câu hỏi hoặc lịch sử trò chuyện.
5. Lớp 2b (`execute_tool` trong [tools.py](../paams/paams/ai/tools.py)) chạy các truy vấn chỉ đọc trên PostgreSQL hoặc tìm kiếm lai Hybrid RAG trên bảng `paams_chunk` (trộn điểm vector cosine và `ts_rank_cd` bằng công thức Reciprocal Rank Fusion `rrf_k = 60` trong [rag.py](../paams/paams/ai/rag.py)). Nếu kết quả rỗng, backend dừng ở chốt Evidence Gate và trả trạng thái `Refused` thay vì để AI tự đoán.
6. Lớp 3 (`mask_pii` trong [pii.py](../paams/paams/ai/pii.py)) thay thế họ tên, số CCCD 12 số và số điện thoại Việt Nam trong câu hỏi lẫn dữ liệu bằng chứng thành các token `[PII_1]`, `[CCCD_1]`, `[PHONE_1]` trước khi gửi sang `POST /v1/chat/synthesize`.
7. Lớp 4 (`verify_grounded_answer` trong [verifier.py](../paams/paams/ai/verifier.py)) đối chiếu từng `[En]`, từng mã hồ sơ và mọi con số từ 4 chữ số trở lên trong bản nháp AI trả về với dữ liệu gốc. Nếu khớp, backend giải mã token PII (`unmask_pii`) và trả kết quả về UI; nếu sai lệch hoặc AI Gateway mất kết nối, backend chuyển sang thẻ dữ liệu gốc từ CSDL.
8. Backend tạo thẻ liên kết `structured_cards`, lưu một bản ghi bất biến vào `PAAMS AI Footprint` và ghi hai lượt tin nhắn vào `PAAMS AI Chat Session`.

### Ví dụ luồng thực tế 1: Câu hỏi quy định đấu giá

Với câu *"Phiên đấu giá cho thuê đất công ích chỉ có 1 người tham gia hợp lệ thì xử lý thế nào?"*, Lớp 1 kiểm tra từ khóa đấu giá: tài khoản Cán bộ CSVC bị chặn ngay ở bước này vì thiếu quyền đất đai, còn Địa chính, Lãnh đạo hoặc Quản trị đi tiếp. Tại Lớp 2a, cụm từ `chi co 1 nguoi` và `xu ly the nao` khớp ngay Fast-Path pháp lý nên backend gọi thẳng `search_internal_knowledge` với `source_type="Legal"`, bỏ qua bước `/v1/chat/plan`. Trong bảng `paams_chunk`, bộ tìm kiếm trộn `pgvector` và PostgreSQL FTS kéo ra đoạn quy định Khoản 6 Điều 125 và Khoản 6 Điều 124 Luật Đất đai 31/2024/QH15 làm bằng chứng `[E1]`. Vì nội dung văn bản luật không chứa thông tin cá nhân công dân, `ai-gateway` nhận nguyên văn `[E1]`, viết câu trả lời khẳng định phải tuyên bố đấu giá không thành, cấm trao đất cho 1 người và nêu điều kiện mở cửa sổ 12 tháng sau 2 lần không thành. Lớp 4 kiểm tra trích dẫn `[E1]` và các mốc số liệu rồi trả về màn hình cùng liên kết mở bảng quy định pháp lý.

### Ví dụ luồng thực tế 2: Câu hỏi dữ liệu sống có thông tin cá nhân

Với câu *"Thửa THUA-00030 hiện có ai đang thuê?"* do Lãnh đạo UBND hỏi, Lớp 2a nhận diện mã `THUA-00030` và gọi thẳng `get_land_parcel_overview`. Tool lấy bản ghi hợp đồng `HD-2026-0019`, tên người thuê `Tạ Văn Khải`, số CCCD `048083001019`, SĐT `0905111019` và giá thuê `10300000`. Tại Lớp 3, các chuỗi này được đổi thành `[PII_1]`, `[CCCD_1]`, `[PHONE_1]` và lưu bảng ánh xạ tạm trong RAM của request hiện tại. Máy chủ Cloud bên ngoài chỉ thấy câu *"Thửa THUA-00030 hiện do [PII_1] thuê với giá 10.300.000 đ/năm"*. Sau khi Lớp 4 xác nhận mã `HD-2026-0019` và số tiền `10.300.000` khớp hoàn toàn với CSDL, backend mới thay `[PII_1]` lại thành `Tạ Văn Khải` cho đúng người có quyền `permlevel=1` đọc.

## Cách backend bảo đảm 3 ràng buộc an toàn

### Không vượt quyền

Việc phân quyền được khóa bằng mã Python trên backend thay vì dựa vào chỉ dẫn prompt:

1. `get_user_access_profile` đọc trực tiếp vai trò thật của tài khoản đang đăng nhập và bảng `User Permission` cho `Location`. Cán bộ CSVC không được cấp `LAND_TOOLS` trong danh sách `allowed_tools` và không có `can_read_lessee_pii`. Cán bộ Địa chính không có `can_read_maintenance`, nên khi gọi tool `get_assets_and_maintenance` danh sách đợt bảo trì bị ẩn theo vai trò.
2. Mọi hàm truy vấn trong [tools.py](../paams/paams/ai/tools.py) đều đi qua `get_list_all` và `frappe.has_permission` của Frappe, cộng thêm `_resolve_locations_filter` kiểm tra từng địa bàn được hỏi (kể cả khi câu hỏi nhắc nhiều thôn như `Thon 1 và Thon 2`). Các trường nhạy cảm (`cccd`, `sdt`, `dia_chi_thuong_tru`) chỉ được đọc khi `can_read_lessee_pii = True`.
3. Khi đọc hoặc xóa lịch sử trong `PAAMS AI Chat Session`, hàm kiểm tra `doc.user != user` ngăn cán bộ mở phiên hội thoại của người dùng khác.

### Không lộ danh tính công dân

Trước khi gửi dữ liệu sang `ai-gateway`, `mask_pii` quét qua hai vòng: trước hết thay thế các giá trị tên, địa chỉ, CCCD, SĐT lấy từ bản ghi DB theo thứ tự từ chuỗi dài đến ngắn để tránh sót tiền tố, sau đó quét tiếp bằng biểu thức chính quy cho mọi dãy CCCD 12 chữ số và số điện thoại Việt Nam (`03/05/07/08/09` hoặc `+84`). Bảng ánh xạ `token_map` giữ hoàn toàn trong RAM của backend và biến mất khi request kết thúc. Tại [main.py](../ai-gateway/main.py), gateway chạy lại thêm một lượt `_mask` trước khi ghi log Docker và gửi ra API ngoài, đảm bảo log hệ thống không lưu số CCCD hay SĐT thật.

### Không bịa số liệu và chịu lỗi khi AI gián đoạn

Khả năng chống bịa số liệu dựa vào ba chốt kiểm tra nối tiếp. Thứ nhất, backend xóa mọi `parcel_id`, `lease_id`, `auction_id`, `violation_id`, `recovery_id` hoặc `lessee_id` do LLM Planner sinh ra nếu mã đó không xuất hiện trong câu hỏi hiện tại hoặc lịch sử chat. Thứ hai, nếu tool không tìm thấy bản ghi hay văn bản phù hợp, Evidence Gate trả ngay thông báo từ chối suy đoán mà không gọi `/v1/chat/synthesize`. Thứ ba, `verify_grounded_answer` quét toàn bộ văn bản AI sinh ra: yêu cầu có ít nhất một trích dẫn `[En]` hợp lệ, không chứa bất kỳ mã hồ sơ nào vắng mặt trong dữ liệu gốc, và mọi con số từ 4 chữ số trở lên phải khớp với tập số gốc (hoặc tổng cộng chính xác cùng trường giữa nhiều khối bằng chứng như cộng diện tích các thửa thuộc `E1` và `E2`). Khi phát hiện số lạ hoặc khi `ai-gateway` bị tắt, mất mạng hay hết hạn mức, [chat.py](../paams/paams/ai/chat.py) tự động chuyển về `build_deterministic_fallback_markdown` để hiển thị trực tiếp thẻ dữ liệu từ CSDL.

## Giá trị của kiến trúc Dual-Mode AI Gateway

Tách `ai-gateway` thành một microservice riêng giúp toàn bộ phần nghiệp vụ, RBAC và hậu kiểm của Frappe không phụ thuộc vào một nhà cung cấp mô hình cố định nào.

Ở chế độ `cloud_hybrid`, `FailoverRouter` trong [providers.py](../ai-gateway/providers.py) đi theo chuỗi dự phòng nhiều nhà cung cấp (hiện tối ưu cho Free Tier là `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, `openai/gpt-oss-120b`, `openai/gpt-oss-20b` trên Groq rồi tới `gemini-3.6-flash`). Mỗi model có một Circuit Breaker riêng: khi một model gặp lỗi 429 hoặc 401/403 đủ ngưỡng, router ngắt mạch trong 90 giây để các lượt hỏi tiếp theo trượt thẳng sang model kế tiếp ở 0 ms thay vì chờ hết timeout.

Khi đơn vị sử dụng yêu cầu dữ liệu không được rời khỏi mạng LAN, quản trị viên chỉ cần đổi `ai_runtime_mode` sang `on_premise` trong `PAAMS Settings` (hoặc khóa cứng bằng biến môi trường `PAAMS_LOCK_ON_PREMISE=true`). Mọi lời gọi Cloud LLM và Cloud Embedding đều bị bỏ qua ngay từ tầng router, nhường chỗ hoàn toàn cho Ollama nội bộ kết hợp PostgreSQL Full-Text Search, giữ nguyên toàn bộ giao diện, phân quyền, che PII và hậu kiểm của hệ thống.

| Thành phần mã nguồn | Nhiệm vụ chính |
|---|---|
| [policy_guard.py](../paams/paams/ai/policy_guard.py) | Hồ sơ quyền RBAC/Location, chặn Injection/Out-of-Scope và Fast-Path mã hồ sơ, câu hỏi luật |
| [tools.py](../paams/paams/ai/tools.py) | 10 công cụ tra cứu chỉ đọc tôn trọng `User Permission`, lọc `permlevel=1` và chuẩn hóa bộ lọc |
| [rag.py](../paams/paams/ai/rag.py) | Nạp chunk vào `paams_chunk`, tìm kiếm lai `pgvector` + PostgreSQL FTS (RRF) và tự fallback FTS |
| [pii.py](../paams/paams/ai/pii.py) | Che và giải mã có kiểm soát họ tên, CCCD 12 số, SĐT trước và sau khi qua AI Gateway |
| [verifier.py](../paams/paams/ai/verifier.py) | Đối chiếu chéo mã hồ sơ, trích dẫn `[En]` và số liệu; tạo Grounded Card dự phòng |
| [chat.py](../paams/paams/ai/chat.py) | Điều phối toàn bộ 4 lớp, cô lập `PAAMS AI Chat Session` và ghi kiểm toán `PAAMS AI Footprint` |
| [providers.py](../ai-gateway/providers.py) | Dual-Mode (`cloud_hybrid` / `on_premise`), Circuit Breaker 429/403 và adapter Gemini, Groq, Ollama |
