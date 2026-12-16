# Báo cáo nghiệm thu bước 21.4.4 — Rà soát và dọn mã Backend cũ

Ngày: 14/12/2026

## Kết luận

**PASS trong phạm vi cục bộ.** Đã xác minh `dbo.sysdiagrams` là bảng hỗ trợ Database Diagrams của Microsoft Database Tools/SSMS, không phải thực thể nghiệp vụ. Giữ nguyên bảng và dữ liệu; không đưa vào schema ứng dụng, danh sách 16 bảng nghiệp vụ hay Class Diagram. DB chính có 16 bảng nghiệp vụ/179 cột và một bảng hỗ trợ/5 cột (tổng vật lý 17/184). Các ca hồi quy trước đó và mock Gemini đều PASS; Gemini API thật chưa kiểm thử.

Không chuyển sang bước 21.4.5; dừng chờ xác nhận của người dùng.

## Khôi phục và thay đổi

Đã đọc báo cáo 21.4.3 và giữ nguyên các chỉnh sửa trước đó, bao gồm việc xóa `register_model_mobilenetv2()` khỏi `backend/db.py`. Không lặp lại thao tác xóa này. Hàm không có caller/import/script sử dụng trong repository; consumer ngoài repository chưa thể xác minh.

Trong lượt này, chỉ cập nhật runner kiểm thử để hoàn tất cleanup cả khi bootstrap thất bại và bổ sung các ca kiểm thử còn thiếu:

- `backend/test_doctor_2142.py` — cleanup kiểm tra sự tồn tại DB/login trước khi drop; bao cả bootstrap trong `try/finally`.
- `backend/test_patients_2143.py` — bổ sung ca User đăng ký/đăng nhập/đăng xuất/JWT, thống kê và xuất tệp, model info/evaluation, Gemini client mock.
- `backend/ai_chat.py` — đổi model mặc định sang `gemini-3.5-flash-lite`; giữ nguyên SDK và `generate_content`.
- `backend/.env.example`, `SETUP_GUIDE.md`, `README.md` — đồng bộ model mặc định và mô tả API Gemini hiện dùng.
- `backend/test_gemini_mock_2144.py` — ca mock riêng cho thành công, lỗi API, timeout, model không khả dụng và lọc ngữ cảnh.
- `STEP_21_4_4_ACCEPTANCE_REPORT.md` — báo cáo này.

Trước khi chỉnh runner, lưu bản sao khớp SHA-256 tại `backend/test_doctor_2142.py.step21_4_4.bak` và `backend/test_patients_2143.py.step21_4_4.bak`. Các bản sao bị `.gitignore` bỏ qua. Các cập nhật chỉ đụng tới chuỗi model/câu hướng dẫn; không sửa `GEMINI_API_KEY`, `backend/.env`, bảo mật prompt hay phạm vi chức năng. Giá trị `GEMINI_MODEL` trong `.env` cục bộ vốn đã là `gemini-3.5-flash-lite` và được giữ nguyên. Những sửa đổi trước đó và việc loại bỏ hàm cũ được giữ nguyên, không làm lại.

## Kiểm thử hồi quy sau chỉnh sửa

Đã chạy `backend/.venv/Scripts/python.exe backend/test_patients_2143.py --browser`. Runner tạo một DB tổng hợp `MalariaAI_Package_<UUID>` và login `doctor_test_<UUID>`, khởi chạy `main:app` với lifespan đầy đủ trên DB đó. Không dùng DB DEMO, không huấn luyện mô hình và không gửi request tới Gemini thật.

| Hạng mục | Kết quả | Kết quả thực tế |
|---|---|---|
| Bootstrap DB thử, schema và runtime grants | PASS | Bootstrap lặp lại thành công; DB tổng hợp có 16 bảng nghiệp vụ. Snapshot kiểm tra đủ 179 cột và 94 grant; quyền hiệu lực trên 179 cột khớp snapshot DB nguồn. |
| Startup Backend/lifespan và kết nối SQL | PASS | Log xác nhận `Application startup complete`; lifespan đăng ký model trong DB thử. Health và API test DB dùng được. Hai ca prediction phía dưới xác nhận truy vấn model ID khởi tạo thành công. |
| Đăng ký User/Doctor, đăng nhập, đăng xuất | PASS | Tài khoản tổng hợp được đăng ký; login thành công; logout thu hồi session; token cũ và token bị sửa bị từ chối; login lại thành công. Doctor đăng ký và resubmit hồ sơ cũng PASS. |
| JWT, User/Doctor/Admin và phân quyền | PASS | User không truy cập hồ sơ người khác hoặc API Admin/Doctor; Doctor không truy cập hồ sơ bệnh nhân; Admin duyệt/thu hồi Doctor và quản lý tài khoản; khóa tài khoản thu hồi session; kiểm tra token sai/expired, stale decision và RBAC đều đạt. |
| Xét duyệt bác sĩ | PASS | Rejection, resubmission, verify, stale revision, revoke, audit, notification và Doctor profile sau gán vai trò đều PASS. Tài khoản mô phỏng vẫn bị chặn clinical access. |
| Hồ sơ bệnh nhân | PASS | Tạo, dữ liệu sai, trùng mã, cập nhật, chi tiết, lọc, cô lập quyền sở hữu, archive/restore, lịch sử snapshot và liên kết analysis đều PASS. |
| MobileNetV2 | PASS | Phân tích synthetic fixture theo hai luồng self/other thành công; kết quả được lưu và liên kết hồ sơ. API model info xác nhận checkpoint có và inference sẵn sàng. Không huấn luyện lại. |
| Grad-CAM | PASS | Tạo Grad-CAM cho phân tích; ảnh overlay hiển thị qua API; truy cập chéo tài khoản bị chặn. Browser desktop và responsive cũng mở được lịch sử/Grad-CAM. |
| Lịch sử phân tích | PASS | Chi tiết, ảnh, sở hữu, snapshot bệnh nhân, archive/restore và phân trang/lọc được kiểm tra qua API; giao diện desktop/responsive đạt. |
| Yêu cầu xem xét và trao đổi bác sĩ | PASS | Tạo review request, Doctor nhận yêu cầu, gửi phản hồi, trao đổi hai chiều; thu hồi chia sẻ làm mất quyền đọc của Doctor. |
| Thống kê, PDF, Excel | PASS | API thống kê và thống kê nâng cao thành công; PDF phân tích và PDF thống kê trả chữ ký `%PDF`; Excel lịch sử và thống kê trả nội dung XLSX có chữ ký ZIP `PK`. |
| Quản lý/đánh giá model AI | PASS | `/api/ai/model-info`, `/api/model-evaluation/latest`, `/history` và chi tiết evaluation thành công; evaluation record chỉ được thêm vào DB thử. |
| Gemini trong hồi quy tích hợp trước đó | PASS — mock | API chat đi hết luồng prompt/response với `google.genai.Client` đã mock. Không gọi mạng, không dùng API key thật và không phát sinh chi phí. |
| Tương thích Frontend/Backend | PASS | Playwright Chromium: desktop quản lý hồ sơ, phân tích, lịch sử/Grad-CAM; màn hình 360px; luồng Admin xét duyệt và Doctor status đều PASS, không báo lỗi trong output runner. |
| Cleanup DB/login kiểm thử | PASS | Runner in `Temporary test database and login removed`. Hậu kiểm riêng xác nhận 0 DB mang tiền tố `MalariaAI_Package_` và 0 login `doctor_test_` còn lại. |

Sau khi đổi model mặc định, đã chạy `backend/.venv/Scripts/python.exe backend/test_gemini_mock_2144.py` với cấu hình DB/key tổng hợp. Kết quả:

| Ca mock sau cập nhật | Kết quả | Bằng chứng |
|---|---|---|
| Thành công qua `send_chat` | PASS | SDK mock nhận đúng `gemini-3.5-flash-lite`; response được trả về; prompt chỉ gồm system prompt và chủ đề giáo dục đã allowlist. |
| Riêng tư/ngữ cảnh | PASS | `share_analysis` tổng hợp và định danh test không xuất hiện trong contents gửi tới SDK mock. Không có ảnh, dữ liệu bệnh nhân hay kết quả phân tích trong prompt. |
| Lỗi API tổng quát | PASS | Lỗi provider giả lập ánh xạ tới HTTP 502. |
| Timeout | PASS | `TimeoutError` giả lập ánh xạ tới HTTP 504. |
| Model không khả dụng | PASS | Lỗi `not supported for generateContent` ánh xạ tới HTTP 502 và nhánh `GEMINI_MODEL` không khả dụng. |
| Gemini Developer API trực tuyến | NOT TESTED | Không gọi endpoint thật, không kiểm tra API key/quota/entitlement và không xác nhận phản hồi online; không phát sinh chi phí. |

## Gemini: model, API và khả năng tương thích

- Model đã đồng bộ: `gemini-3.5-flash-lite` trong default Backend, `.env.example`, hướng dẫn cài đặt và README. `.env` cục bộ trước đó đã có giá trị này; không bị ghi đè. `demo_app.py` cũng đã dùng model này làm mặc định.
- SDK cài trong môi trường Backend: `google-genai 1.75.0`, phù hợp với dependency hiện khai báo `google-genai>=1.0,<2`.
- Loại API không đổi: `genai.Client(api_key=...)` và `client.models.generate_content(...)`, tức Gemini Developer API `generateContent`; không phải Vertex AI và không chuyển sang Interactions API.
- Tài liệu Google liệt kê `gemini-3.5-flash-lite` là model stable, hỗ trợ text input/text output và hiện không có ngày shutdown công bố. Google chỉ định model này là model thay thế cho `gemini-2.5-flash`. [Model card và trạng thái](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite), [lịch deprecation](https://ai.google.dev/gemini-api/docs/deprecations).
- Google nêu `generateContent` vẫn fully supported dù API này đã được xếp legacy; Interactions API là lựa chọn khuyến nghị cho dự án mới. Giữ `generateContent` đáp ứng ràng buộc tương thích/phạm vi hiện tại. [Google Interactions API](https://ai.google.dev/gemini-api/docs/interactions).
- Mock với SDK cài thực tế đã kiểm tra model string, thành công/lỗi/timeout/model không khả dụng và prompt allowlist. Đây là kiểm tra tương thích cục bộ ở client; không xác nhận quyền truy cập, quota, hạn mức hoặc hoạt động của Gemini API trực tuyến. API thật **NOT TESTED**.
- Không đổi API key, không bật dịch vụ, không gọi mạng Gemini. Nội dung gửi theo thiết kế vẫn chỉ là system prompt và câu hỏi giáo dục đã ánh xạ allowlist; không gửi ảnh, hồ sơ, thông tin nhận dạng hay kết quả phân tích. `share_analysis` legacy bị bỏ qua trước khi gọi SDK.

## Xác minh `dbo.sysdiagrams` và Database chính

Truy vấn metadata chỉ đọc trên `MalariaAI_DB` xác nhận:

- 16 bảng nghiệp vụ, 179 cột nghiệp vụ — đúng `database/schema.sql`.
- Một bảng hỗ trợ Database Diagrams: `dbo.sysdiagrams`, 5 cột; do đó tổng catalog vật lý là 17 bảng/184 cột. Bảng này được tách khỏi thực thể nghiệp vụ và không được thêm vào Class Diagram hoặc danh sách chi tiết 16 bảng của đồ án.
- Dấu hiệu nhận dạng support table khớp với bộ Database Diagrams của Microsoft: extended property `microsoft_database_tools_support=1`; các cột `name sysname`, `principal_id int`, `diagram_id int IDENTITY`, `version int`, `definition varbinary(max)`; khóa chính theo `diagram_id`; unique index `UK_principal_name` theo `(principal_id,name)`; cùng 7 helper stored procedures `sp_helpdiagrams`, `sp_helpdiagramdefinition`, `sp_creatediagram`, `sp_renamediagram`, `sp_alterdiagram`, `sp_dropdiagram`, `sp_upgraddiagrams` tham chiếu bảng. Đây là cấu trúc hỗ trợ Database Diagrams do SQL Server Management Studio/Database Tools cài đặt.
- `create_date=2026-12-14 16:34:16.200`. Catalog lưu thời điểm tạo object, không lưu tiến trình/client đã tạo; nguồn gốc loại object được xác minh từ marker, schema và helper procedures.
- Bảng hiện có 0 diagram rows; không đọc cột `definition`. Không có foreign key hoặc trigger; 7 SQL dependencies đều là helper procedures trên. Runtime role không có grant trực tiếp nào trên bảng.
- Không có tham chiếu `sysdiagrams` trong Backend, Frontend, schema/migration hoặc script dự án. Tên này chỉ xuất hiện trong báo cáo nghiệm thu mô tả metadata.
- `dbo.AIModels` tồn tại; `dbo.Models` không tồn tại.
- Main DB runtime role giữ 94 grant như lần kiểm tra trước. Chỉ chạy metadata SELECT trên DB chính; không thực hiện DDL/DML, không đọc/sửa dữ liệu nghiệp vụ hoặc thay quyền. Test runner chỉ ghi DB/login tổng hợp có UUID rồi đã xóa; hậu kiểm ghi nhận 0 DB/login thử còn sót.

Giữ nguyên `dbo.sysdiagrams` và nội dung hiện tại; không DROP, DELETE, ALTER hay đổi quyền. Không chạy migration, không dựng lại DEMO, không deploy, không commit/push và không phát sinh chi phí.

## Trạng thái tổng hợp

- Các ca hồi quy bắt buộc được bổ sung và chạy: **PASS**.
- Schema nghiệp vụ ứng dụng: **PASS 16/179**.
- Bảng hỗ trợ Database Diagrams: **PASS — xác minh là support table, giữ nguyên**; tổng catalog vật lý được báo riêng là 17/184.
- Cấu hình Gemini: **PASS — model mặc định đồng bộ**; `generateContent` giữ nguyên.
- Gemini mock: **PASS** cho thành công, API error, timeout, unsupported model và không gửi dữ liệu phân tích/tài khoản trong payload mock.
- Gemini API thật: **NOT TESTED**, không gọi dịch vụ trực tuyến và không khẳng định khả năng hoạt động online.
- Dữ liệu nghiệp vụ/quyền runtime/DEMO: **PASS — không thay đổi**; không huấn luyện lại, commit, push, triển khai hoặc phát sinh chi phí.
- Nghiệm thu bước 21.4.4 trong phạm vi cục bộ: **PASS**. Dừng tại đây và chờ xác nhận trước bước 21.4.5.
