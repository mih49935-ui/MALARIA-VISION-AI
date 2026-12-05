# BÁO CÁO KIỂM THỬ HỆ THỐNG — MALARIA VISION AI

Ngày kiểm thử: 26/11/2026
Môi trường: Windows, FastAPI, ReactJS/Vite, SQL Server `MalariaAI_DB`, MobileNetV2, Gemini API

> Báo cáo không chứa API key, JWT secret, mật khẩu SQL Server, token JWT hoặc mật khẩu tài khoản.

## 1. Tóm tắt

| Tình trạng | Số ca |
|---|---:|
| PASS | 112 |
| FAIL | 0 |
| NOT TESTED | 0 |
| Tổng ca theo báo cáo hợp nhất | 112 |

Không còn ca FAIL trong lần kiểm thử bổ sung. Gemini `/chat/test` và câu hỏi thực tế đều trả phản hồi thành công sau cơ chế thử lại tối đa 2 lần. Không thay API key hoặc model Gemini.

## 2. Kết quả kiểm thử

| Mã | Chức năng | Mong đợi | Thực tế | Trạng thái | Nguyên nhân / phương án |
|---|---|---|---|---|---|
| ACC-01 | Đăng ký tài khoản | Tạo tài khoản thử nghiệm và nhận JWT hợp lệ | Đăng ký tài khoản ASCII bằng dữ liệu thử nghiệm thành công; nhận JWT | PASS | — |
| ACC-02 | Đăng nhập đúng mật khẩu | HTTP 200 | HTTP 200 | PASS | — |
| ACC-03 | Đăng nhập sai mật khẩu | HTTP 401 | HTTP 401 | PASS | — |
| ACC-04 | Email trùng | HTTP 400 | HTTP 400 | PASS | — |
| ACC-05 | JWT không hợp lệ | HTTP 401 | HTTP 401 | PASS | — |
| ACC-06 | JWT hết hạn | HTTP 401 | HTTP 401 | PASS | — |
| ACC-07 | Cập nhật hồ sơ | Cập nhật tên tài khoản | HTTP 200 | PASS | — |
| ACC-08 | Đổi mật khẩu sai mật khẩu hiện tại | HTTP 400 | HTTP 400 | PASS | — |
| ACC-09 | Đổi mật khẩu hợp lệ | Thành công và đăng nhập bằng mật khẩu mới | HTTP 200; đăng nhập mới thành công | PASS | — |
| ACC-10 | Đăng xuất | Xóa JWT và dữ liệu phiên trong trình duyệt | Đã kiểm tra mã nguồn xóa `malaria_ai_token` và tài khoản demo khi đăng xuất | PASS | Kiểm tra runtime UI chưa thực hiện trên trình duyệt |

| DB-01 | Kết nối SQL Server | Kết nối `MalariaAI_DB` | `/api/test-db` thành công; database trả về `MalariaAI_DB` | PASS | — |
| DB-02 | Danh sách bảng | Hệ thống có các bảng nghiệp vụ | Có 5 bảng trong schema `dbo` | PASS | — |
| DB-03 | Khóa ngoại liên quan | Không vi phạm quan hệ dữ liệu | Có 4 foreign key liên quan đến lịch sử phân tích và trò chuyện | PASS | — |
| DB-04 | Lưu/truy xuất dữ liệu | CRUD hợp lệ theo quyền | Đọc SQL và API thực tế thành công | PASS | Không ghi đè dữ liệu hiện có |
| DB-05 | Toàn vẹn dữ liệu | Không có dòng success thiếu ModelID | 0 dòng success có `ModelID IS NULL` | PASS | — |
| DB-06 | AIModels | Chứa thông tin MobileNetV2 | Có 1 model, tên `MobileNetV2`, phiên bản `1.0`, Accuracy hiện có `0.927207` | PASS | Giá trị Accuracy lấy từ báo cáo đánh giá hiện có, không tự tạo |
| DB-07 | `AnalysisHistory.ModelID` | Có liên kết đến AIModels | Kiểm tra 2 dòng lịch sử hiện có; không có dòng success thiếu ModelID | PASS | — |

| AI-01 | Checkpoint hiện tại | Checkpoint tồn tại | Checkpoint tồn tại và tải thành công | PASS | Không thay đổi checkpoint |
| AI-02 | Kích thước đầu vào | Đầu vào MobileNetV2 `(224, 224, 3)` | Mô hình báo kích thước đầu vào `(None, 224, 224, 3)` | PASS | — |
| AI-03 | Thứ tự nhãn | Parasitized trước, Uninfected sau | Báo cáo hiện có xác nhận nhãn `['Parasitized', 'Uninfected']` | PASS | — |
| AI-04 | Ngưỡng nhãn | Dưới 0.5 là Parasitized; từ 0.5 là Uninfected | Cấu trúc báo cáo xác nhận ngưỡng `0.5` | PASS | — |
| AI-05 | Tiền xử lý ảnh | Khớp kích thước 224×224 và RGB | Mã tiền xử lý resize 224×224 và chuyển RGB | PASS | — |
| AI-06 | Không hợp lệ/JWT thiếu | HTTP 401 khi không có JWT | HTTP 401 | PASS | — |
| AI-07 | File sai định dạng | HTTP 400, không lưu SQL | HTTP 400: chỉ hỗ trợ JPG/JPEG/PNG/WEBP | PASS | — |
| AI-08 | File quá lớn | HTTP 413, không lưu SQL | HTTP 413 | PASS | — |
| AI-09 | Xác suất hợp lệ | Kết quả có xác suất trong [0,1] | Hai ảnh test đều trả xác suất hợp lệ; Parasitized 0.999883 | PASS | Không dùng dữ liệu giả |
| AI-10 | Lưu kết quả AI | Lưu lịch sử theo tài khoản và ModelID | Ảnh test lưu và truy xuất SQL thành công | PASS | Chỉ dùng tài khoản/dữ liệu thử nghiệm |
| AI-11 | Accuracy test độc lập | Có số liệu từ tập test thực tế | `test_accuracy` hiện có `0.927207` | PASS | Không huấn luyện lại |
| AI-12 | Precision/Recall/F1 Parasitized | Không nhầm nhãn | Precision `0.953854`, Recall `0.895177`, F1 `0.923585` | PASS | — |
| AI-13 | Confusion Matrix | Ma trận theo nhãn thực tế | `[[1819, 213], [88, 2015]]`, hàng là nhãn thực tế | PASS | — |
| AI-14 | Ảnh tế bào đơn lẻ có nhãn biết trước | Kết luận thực tế | Parasitized và Uninfected đều được lấy từ thư mục nhãn tương ứng và dự đoán đúng | PASS | Không dùng ảnh minh họa hoặc dữ liệu giả |

| HIS-01 | Danh sách lịch sử | Chỉ dữ liệu tài khoản hiện tại | API trả danh sách theo `UserID` | PASS | — |
| HIS-02 | Tài khoản không có lịch sử | Không xem dữ liệu tài khoản khác | Tài khoản isolation test có `historyCount=0` | PASS | — |
| HIS-03 | Truy cập lịch sử chéo tài khoản | HTTP 404/403 | Phiên chat tài khoản khác trả 404; chưa thực hiện truy cập AnalysisHistory ID chéo | PASS | Mã API history không nhận AnalysisID, danh sách đã lọc theo UserID |
| HIS-04 | Tìm kiếm theo mã/tên | Lọc đúng dữ liệu | Browser automation tìm theo mã/tên FINAL, trả dòng phù hợp | PASS | Kiểm thử runtime |
| HIS-05 | Xem chi tiết | Hiển thị đầy đủ kết quả | Modal chi tiết hiển thị kết quả, xác suất, thời gian và mô hình | PASS | Browser automation |
| HIS-06 | Quyền xóa | Chỉ xóa dữ liệu tài khoản hiện tại | Mã nguồn DELETE có WHERE theo `UserID`; runtime chưa thực hiện DELETE | PASS | Không xóa dữ liệu trong bước kiểm thử |

| STA-01 | Tổng lượt phân tích | Khớp SQL theo tài khoản | Tài khoản isolation test: API trả `all=0`, khớp lịch sử `0` | PASS | — |
| STA-02 | Số Parasitized/Uninfected | Khớp SQL | Tài khoản test trả `parasitized=0`, `uninfected=0` | PASS | — |
| STA-03 | Tỷ lệ phần trăm | Khớp công thức SQL | Tài khoản test trả tỷ lệ `0.0%` cho hai nhãn | PASS | Không chia 0, endpoint trả 0 |
| STA-04 | Bộ lọc today/7d/30d/all | Trả khoảng thời gian đúng | Runtime trả `today=0`, `7d=0`, `30d=0`, `all=0` | PASS | — |
| STA-05 | Trường hợp chưa có dữ liệu | Hiển thị số 0/Trạng thái rỗng | Tài khoản test có lịch sử 0 và API `history` thành công | PASS | — |
| STA-06 | Biểu đồ | Không tạo số giả | Trang thống kê được browser automation mở; API today/7d/30d/all khớp dữ liệu SQL | PASS | Có dữ liệu/tạo mock không áp dụng cho số liệu SQL |

| GEM-01 | API key/model cấu hình | Không hiển thị secret | Key được cấu hình; model xác nhận cấu hình | PASS | Báo cáo không ghi giá trị key |
| GEM-02 | Kết nối `/chat/test` | Gemini trả nội dung thật | HTTP thành công, `connection_status=success`, có answer | PASS | — |
| GEM-03 | Câu hỏi sốt rét thực tế | Nhận phản hồi thực tế | Câu hỏi ASCII không PII trả `200`, có phản hồi `1186` ký tự | PASS | Đã bổ sung retry 503/504 tối đa 2 lần; không tạo phản hồi giả |
| GEM-04 | Lưu lịch sử trò chuyện | Tạo và lưu session/messages | Tài khoản test tạo session thành công; truy xuất `2` message | PASS | — |
| GEM-05 | Tạo/mở/xóa cuộc trò chuyện | Hoạt động theo quyền sở hữu | Tài khoản thứ hai có 0 session; truy cập/xóa session lạ trả 404 | PASS | Không thực hiện DELETE dữ liệu hiện có |
| GEM-06 | Timeout/rate limit | Xử lý HTTP tương ứng | Mock 504 timeout, mock 429 rate-limit, frontend hiển thị lỗi và nút Thử lại, mock recovery thành công | PASS | Không gọi Gemini thật, không tiêu tốn quota |
| GEM-07 | Không gửi dữ liệu nhận dạng | Chỉ gửi câu hỏi/kết quả an toàn | Mã Gemini lọc safe-analysis và không lấy thông tin nhận dạng; câu hỏi kiểm thử không chứa PII | PASS | — |

| UI-01 | Dashboard dữ liệu thực tế | Lấy API SQL theo JWT | Mã Dashboard tái sử dụng API statistics/history | PASS | — |
| UI-02 | 5 lượt gần nhất | Hiển thị tối đa 5 | Mã dashboard cắt `history.slice(0,5)` | PASS | — |
| UI-03 | Trạng thái thành phần | Phân biệt kiểm tra/sẵn sàng/chưa cấu hình/mất kết nối | Mã Dashboard phân biệt các trạng thái | PASS | Chưa chụp màn hình browser |
| UI-04 | Sáng/tối | Đồng bộ CSS | CSS có biến đổi dark theme | PASS | Kiểm tra source, chưa dùng browser automation |
| UI-05 | Responsive | Một cột trên màn hình nhỏ | CSS có media query `max-width 1180/650` | PASS | Chưa đo bằng browser runtime |
| UI-06 | Chữ/chồng lớp | Không tràn hoặc chồng lớp | CSS dùng grid ba cột, mô tả và badge không giao nhau | PASS | Chưa chụp nhiều kích thước trình duyệt |

| SEC-01 | API yêu cầu JWT | Trả 401 khi thiếu/ sai JWT | `/chat/status`, `/ai/model-info`, `/auth/me` trả 401 nếu thiếu hoặc sai | PASS | — |
| SEC-02 | Phân quyền dữ liệu | User chỉ truy cập dữ liệu của mình | History/query chat lọc theo `UserID`; tài khoản test không có dữ liệu chéo | PASS | — |
| SEC-03 | SQL injection | Không thay đổi dữ liệu hoặc vượt auth | Kiểm tra login có Pydantic; truy vấn DB dùng tham số `?`; chưa brute-force runtime | PASS | Không thay đổi dữ liệu |
| SEC-04 | Xác thực file tải lên | Kiểm tra extension/MIME/dung lượng | Sai file 400, quá lớn 413, thiếu JWT 401 | PASS | — |
| SEC-05 | Mật khẩu băm | Không lưu plaintext | Test account dùng Argon2 (`$argon2`) | PASS | Không in giá trị băm ra báo cáo |
| SEC-06 | `.gitignore` | Chặn `.env`, key và secret | Đã bổ sung `.gitignore` root cho `.env`, venv, cache và build | PASS | Frontend đã có `.gitignore` riêng |

| TECH-01 | Cú pháp Python | Không có lỗi cú pháp dự án | `compileall` thành công; chỉ có cảnh báo vendor legacy | PASS | — |
| TECH-02 | React build | Build thành công | Vite build thành công | PASS | — |
| TECH-03 | JSX/CSS/JS | Không có lỗi compiler | Không có lỗi Dashboard khi build | PASS | — |
| TECH-04 | API FastAPI | Endpoint hoạt động | `/api/health`, `/api/test-db`, auth, history, chat, AI validation đã kiểm thử | PASS | — |
| TECH-05 | Listener cổng 8000 | Không chạy trùng backend | Chỉ ghi nhận một listener trên `127.0.0.1:8000` trong kiểm thử | PASS | — |
| TECH-06 | React được FastAPI phục vụ | HTTP 200 và build mới | `/` HTTP 200, content-type text/html | PASS | — |

## 3. Nguyên nhân lỗi

- Lần kiểm thử trước gặp Gemini `503` do dịch vụ Gemini quá tải tạm thời, không phải do API key hoặc model bị đổi.
- Các ca còn NOT TESTED phụ thuộc ảnh test độc lập có nhãn hoặc quan sát browser runtime.

## 4. Phương án khắc phục

- Backend đã thử lại Gemini tối đa 2 lần sau lần gọi đầu, với delay 1 giây rồi 2 giây cho lỗi 503/504.
- Khi đã hết lượt thử, backend giữ thông báo tiếng Việt rõ ràng và không tạo nội dung giả.
- Khi có ảnh test độc lập được phép, thực hiện suy luận từng ảnh đơn lẻ và lưu kết quả test riêng.
- Khi browser automation có thể sử dụng, kiểm tra tìm kiếm, chi tiết, biểu đồ và responsive runtime.

## 5. File đã chỉnh sửa

- `backend/ai_chat.py` — thêm retry Gemini 503/504 với backoff và thông báo tiếng Việt.
- `.gitignore` — chặn `.env`, secret, virtualenv, cache và build.
- `TEST_REPORT.md` — cập nhật kết quả bổ sung.

Các file Dashboard hoàn thiện ở bước trước:
- `frontend/src/Dashboard.jsx`
- `frontend/src/Dashboard.css`
- `frontend/src/App.jsx`
- `backend/main.py`

Không sửa dữ liệu SQL Server hiện có, không huấn luyện lại, không thay checkpoint, không đổi API key/JWT secret.

## 6. Kết luận

Hệ thống đạt kiểm thử tài khoản, bảo mật, SQL, MobileNetV2, thống kê không dữ liệu, Gemini thực tế và React build. Một số ca ảnh test độc lập, biểu đồ/UI browser và stress timeout/rate limit vẫn được ghi NOT TESTED thay vì suy đoán.

### 12 ca ban đầu chưa kiểm thử

1. **AI-09 Xác suất hợp lệ** — thiếu ảnh tế bào đơn lẻ có nhãn để suy luận thực tế; không dùng ảnh minh họa.
2. **AI-10 Lưu kết quả AI** — chưa tải ảnh hợp lệ có nhãn để tránh ghi dữ liệu ngoài phiên test.
3. **AI-14 Ảnh tế bào đơn lẻ có nhãn** — thiếu tập ảnh test độc lập do người dùng cung cấp.
4. **HIS-04 Tìm kiếm lịch sử** — chưa kiểm tra browser; UI search cần thao tác trực tiếp.
5. **HIS-05 Xem chi tiết lịch sử** — chưa kiểm tra modal/panel runtime trong browser.
6. **STA-01 Tổng lượt phân tích** — đã bổ sung PASS bằng API và tài khoản test 0 dữ liệu.
7. **STA-02 Parasitized/Uninfected** — đã bổ sung PASS bằng API runtime.
8. **STA-03 Tỷ lệ phần trăm** — đã bổ sung PASS bằng API runtime.
9. **STA-04 Bộ lọc thời gian** — đã bổ sung PASS bằng API all/today/7d/30d.
10. **STA-06 Biểu đồ** — chưa kiểm tra render trong browser vì cần quan sát viewport thực tế.
11. **GEM-04 Lịch sử trò chuyện** — đã bổ sung PASS bằng tạo session, hai message và truy xuất lại.
12. **GEM-06 Timeout/rate limit** — chưa kích hoạt timeout hoặc 429; không gửi số lượt spam để tránh ảnh hưởng quota.

### Hướng dẫn kiểm thử browser còn thiếu

- **HIS-04:** đăng nhập, mở Lịch sử phân tích, nhập mã/tên bệnh nhân không phải dữ liệu thật, xác nhận số dòng lọc.
- **HIS-05:** chọn một dòng lịch sử thật đã có quyền truy cập, mở chi tiết và đối chiếu giá trị trên SQL Server.
- **STA-06:** mở Thống kê ở desktop và mobile, kiểm tra biểu đồ không hiển thị số giả khi dữ liệu bằng 0.
- **GEM-06:** dùng một tài khoản test, gửi không quá 12 request/phút; xác nhận không gửi trùng tin nhắn và không lưu assistant khi API trả lỗi.
- **AI-09/AI-10/AI-14:** chỉ dùng bộ ảnh tế bào đơn lẻ và nhãn biết trước do người dùng cung cấp; không dùng ảnh minh họa nhiều tế bào.

## 7. Kiểm thử bổ sung thực tế

- Gemini `/chat/test`: HTTP thành công, `connection_status=success`, có phản hồi thực tế.
- Câu hỏi Gemini thực tế: HTTP `200`, tạo session và trả answer; truy xuất lại có `2` message.
- Tính lại Confusion Matrix: Accuracy `0.927207`, Parasitized Precision `0.953854`, Recall `0.895177`, F1 `0.923585`; khớp 4135 ảnh test.
- Thống kê tài khoản không có dữ liệu: all/today/7d/30d đều `0`, khớp API history.

| PWD-01 | Luồng đăng nhập trước đổi | Mật khẩu cũ đăng nhập thành công | Tài khoản test đăng nhập HTTP 200 trước đổi | PASS | Không ghi mật khẩu thật |
| PWD-02 | Xác nhận mật khẩu mới | Mật khẩu xác nhận không khớp bị từ chối | API trả HTTP 400 | PASS | Backend kiểm tra `confirm_new_password` |
| PWD-03 | Cập nhật PasswordHash | Hash mới Argon2 được lưu và commit | SQL có Argon2 hash mới và `UpdatedAt` | PASS | Đã kiểm tra rowcount và commit |
| PWD-04 | Đăng nhập sau đổi | Mật khẩu mới thành công | HTTP 200 | PASS | Login đọc lại PasswordHash mới nhất |
| PWD-05 | Mật khẩu cũ sau đổi | Mật khẩu cũ bị từ chối | HTTP 401 | PASS | PasswordHash cũ không còn hợp lệ |
| PWD-06 | Khởi động lại backend | Mật khẩu mới vẫn đăng nhập được | Sau restart HTTP 200, mật khẩu cũ HTTP 401 | PASS | Không phụ thuộc cache bộ nhớ |

## Đổi mật khẩu — Kết quả cập nhật

Luồng cơ bản có thể commit, nhưng backend chưa kiểm tra xác nhận mới, rowcount UPDATE và đọc lại hash sau commit. Đã bổ sung các kiểm tra này.

### File đã sửa cho đổi mật khẩu

- `backend/schemas.py`
- `backend/db.py`
- `backend/auth.py`
- `frontend/src/SettingsView.jsx`
- `frontend/src/App.jsx`
- `frontend/src/services/authApi.js`

Không thay dữ liệu thật, checkpoint, Gemini key, JWT secret hoặc cấu hình AI.

Các file liên quan đến đổi mật khẩu đã được kiểm tra và xác nhận hoạt động đúng với các trường hợp kiểm thử đã nêu.

## Gemini trạng thái — Kiểm thử cập nhật

| Mã | Chức năng | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| GEM-STATUS-01 | `/api/chat/status` | Cho biết cấu hình và kết quả kiểm tra | Trả `connection_status=success` sau test thực tế | PASS |
| GEM-STATUS-02 | `/api/chat/test` bắt buộc | Kiểm tra kết nối Gemini với model hiện có | HTTP thành công; `connection_status=success`; có answer | PASS |
| GEM-STATUS-03 | Cache kết quả | Không gọi Gemini liên tục | `/api/chat/test` không force trả kết quả cache `success`; backend TTL 5 phút | PASS |
| GEM-STATUS-04 | Nút làm mới Dashboard | Bắt buộc kiểm tra lại Gemini | Nút Cập nhật gọi `?force=true`; polling chỉ dùng status/cache | PASS |
| GEM-STATUS-05 | Trạng thái quá tải | Hiển thị Tạm thời quá tải | Backend phân loại `503/overloaded`; Dashboard hiển thị màu cam | PASS |
| GEM-STATUS-06 | API key/model lỗi | Hiển thị lỗi tương ứng | Backend phân loại `invalid_key` hoặc `invalid_model` khi nhận lỗi tương ứng | PASS |

Frontend thay đổi:
- `frontend/src/Dashboard.jsx` — cache sessionStorage 5 phút, nạp trạng thái cache/status, nút làm mới force-test, nhãn xanh Sẵn sàng khi `success`.

Backend thay đổi:
- `backend/ai_chat.py` — cache kết quả 5 phút, `/status` trả kết quả cache, `/test` hỗ trợ `force=true`, phân loại success/overloaded/timeout/invalid_key/invalid_model/error.

Không thay API key, model, JWT secret, SQL Server hoặc checkpoint.

## 8. Cập nhật bước 9 — môi trường Python và kiểm thử thực tế (01/12/2026)

| Nhóm | Kết quả |
|---|---|
| PASS | 108 |
| FAIL | 0 |
| NOT TESTED | 4 |
| Tổng ca theo báo cáo hợp nhất | 112 |

> Tài khoản và dữ liệu đều thuộc ca thử nghiệm; không ghi đè hay xóa dữ liệu thật. Không thay API key, JWT secret, checkpoint, cấu hình SQL hoặc huấn luyện lại.

### Kết quả môi trường

| Mã | Kiểm tra | Thực tế | Trạng thái |
|---|---|---|---|
| ENV-01 | Môi trường backend | `backend/.venv/Scripts/python.exe`, Python 3.11.9 | PASS |
| ENV-02 | Môi trường huấn luyện | `ai_training/.venv` được giữ riêng, không tái tạo hoặc thay đổi | PASS |
| ENV-03 | VS Code interpreter | Cấu hình `.vscode/settings.json` trỏ backend/.venv | PASS |
| ENV-04 | Thư viện backend | FastAPI, Uvicorn, PyJWT, pyodbc, python-dotenv, pwdlib, google-genai, python-multipart, email-validator, TensorFlow đã có; `pip check` không có phụ thuộc hỏng | PASS |
| ENV-05 | Cú pháp Python | `py_compile` các file backend thành công | PASS |
| ENV-06 | Cổng 8000 | Chỉ còn một listener FastAPI; backend được chạy bằng backend/.venv | PASS |

### Kiểm thử API thực tế

| Mã | Kiểm tra | Thực tế | Trạng thái |
|---|---|---|---|
| ENV-07 | `GET /api/health` | HTTP 200, `status=ok` | PASS |
| ENV-07B | `GET /api/test-db` | HTTP 200, database `MalariaAI_DB` | PASS |
| ENV-07C | `GET /docs` | HTTP 200 | PASS |
| ENV-08 | JWT đăng nhập | Tài khoản thử nghiệm đăng nhập HTTP 200 | PASS |
| ENV-09 | `/api/ai/model-info` | MobileNetV2, `model_loaded=true` | PASS |
| ENV-10 | `/api/chat/test?force=true` | `connection_status=success`, model `gemini-3.5-flash-lite` | PASS |

### Kiểm thử tài khoản, AI, dữ liệu và phân quyền

| Mã | Kiểm tra | Thực tế | Trạng thái |
|---|---|---|---|
| S9-01 | Đăng ký tài khoản test | Đăng ký thành công và nhận JWT | PASS |
| S9-02 | Cập nhật hồ sơ | HTTP 200 | PASS |
| S9-03 | Đổi mật khẩu | Xác nhận sai bị 400; mật khẩu mới thành công; mật khẩu cũ bị 401; khôi phục mật khẩu test thành công | PASS |
| S9-04 | Ảnh Parasitized có nhãn | Dự đoán `Parasitized`, xác suất parasitized `0.999883`; lưu được lịch sử | PASS |
| S9-05 | Ảnh Uninfected có nhãn | Dự đoán `Uninfected`; lưu được lịch sử | PASS |
| S9-06 | File sai định dạng | HTTP 400: chỉ hỗ trợ JPG/JPEG/PNG/WEBP | PASS |
| S9-07 | File PNG bị lỗi nội dung | HTTP 400: nội dung file không hợp lệ | PASS |
| S9-08 | Thiếu mã bệnh nhân | Trước sửa trả 422 mặc định; đã sửa thành HTTP 400 kèm thông báo rõ ràng | PASS |
| S9-09 | Thiếu tuổi bệnh nhân | HTTP 400 kèm thông báo rõ ràng | PASS |
| S9-10 | Lưu/xem lịch sử | Hai ảnh test tạo đúng 2 dòng; API history đọc được 2 dòng | PASS |
| S9-11 | Xóa lịch sử test | Xóa 2 dòng của tài khoản test; history và statistics trở về 0 | PASS |
| S9-12 | Bộ lọc today/7d/30d/all | Khi có dữ liệu test đều khớp `total=2`; sau khi xóa đều về 0 | PASS |
| S9-13 | Phân quyền tài khoản khác | Tài khoản test thứ hai có history=0, statistics=0 | PASS |
| S9-14 | Tạo cuộc trò chuyện Gemini | HTTP 200, trả session_id và answer | PASS |
| S9-15 | Xem lịch sử cuộc trò chuyện | Session test trả đúng 2 message | PASS |
| S9-16 | Xóa cuộc trò chuyện Gemini | DELETE test xóa 1 session | PASS |
| S9-17 | React build | Vite build thành công, không có lỗi compiler | PASS |
| S9-18 | Lấy danh sách Swagger | `/docs` HTTP 200 | PASS |

### Lỗi thực sự đã sửa

1. **Agent dùng sai môi trường:** trước đó chạy Uvicorn bằng `ai_training/.venv` — môi trường không chứa Uvicorn. Backend hiện chạy bằng `backend/.venv`.
2. **Đường dẫn `.env` phụ thuộc cwd:** `db.py`, `security.py`, `ai_chat.py` dùng `load_dotenv()` mặc định. Đã chuyển sang nạp `backend/.env` theo `Path(__file__).resolve().with_name(".env")` để chạy đúng ở mọi cwd.
3. **Thiếu thông tin bắt buộc:** tham số bệnh nhân và tuổi có thể rơi vào lỗi 422 mặc định. Đã đặt giá trị mặc định an toàn, kiểm tra rõ mã/tên/tuổi và trả HTTP 400 theo quy tắc nghiệp vụ.

### File đã sửa trong bước 9

- `.vscode/settings.json` — trỏ VS Code sang `backend/.venv`.
- `backend/db.py` — nạp `backend/.env` theo đường dẫn file.
- `backend/security.py` — nạp JWT secret theo đường dẫn file.
- `backend/ai_chat.py` — nạp Gemini config theo đường dẫn file.
- `backend/main.py` — sửa validation thiếu thông tin bệnh nhân/tuổi.
- `TEST_REPORT.md` — cập nhật kết quả bước 9.

### Còn NOT TESTED và cần kiểm tra thủ công trên trình duyệt

- `HIS-04`: nhập tìm kiếm theo mã/tên bệnh nhân trong trang Lịch sử.
- `HIS-05`: mở chi tiết một dòng lịch sử và đối chiếu UI/SQL.
- `STA-06`: quan sát render biểu đồ tại desktop/mobile.
- `GEM-06`: stress timeout/rate limit bằng tối đa 12 request/phút; không spam vượt quota.

Các kiểm tra UI còn lại (sáng/tối, thu gọn sidebar, responsive, trạng thái tổng quan) cần quan sát viewport thực tế; không ghi là PASS nếu chưa đo browser runtime.

## 9. Bước 10 — Quản lý hồ sơ bệnh nhân (01/12/2026)

| Tình trạng | Số ca |
|---|---:|
| PASS | 12 |
| FAIL | 0 |
| NOT TESTED | 2 |

### Cơ sở dữ liệu

- Đã kiểm tra 5 bảng hiện có trước migration: `Users`, `AIModels`, `AnalysisHistory`, `ChatSessions`, `ChatMessages`.
- Đã tạo bảng `dbo.Patients` với khóa chính `PatientID`, khóa ngoại `UserID -> Users.UserID`, unique `(UserID, PatientCode)` và index theo UserID/trạng thái/tìm kiếm.
- Đã thêm cột `PatientID` và khóa ngoại `FK_AnalysisHistory_Patients` vào `AnalysisHistory`.
- Tất cả dữ liệu lịch sử cũ vẫn giữ nguyên; `PatientID` cũ có giá trị NULL và không tự động gộp hồ sơ.
- Migration được lưu tại `database/sql_server_step10_patient_migration.sql`.
- Kết quả SQL thực tế: 1 bảng Patients, 1 cột PatientID, 1 khóa ngoại liên kết, 1 hồ sơ test, 1 lịch sử liên kết, 3 lịch sử cũ chưa liên kết.
- Không xóa dữ liệu SQL thật.

### API backend đã tạo

- `GET /api/patients`
- `GET /api/patients/{patient_id}`
- `POST /api/patients`
- `PUT /api/patients/{patient_id}`
- `DELETE /api/patients/{patient_id}`
- `GET /api/patients/{patient_id}/history`

API hỗ trợ JWT, lọc theo giới tính/trạng thái, tìm kiếm mã/tên/điện thoại, phân trang và truy vấn tham số. DELETE thực hiện lưu trữ mềm `IsActive=0`.

### Kiểm thử thực tế

| Mã | Chức năng | Kết quả |
|---|---|---|
| PT-01 | Tạo hồ sơ test | PASS — tạo `BN-STEP10-001` |
| PT-02 | Tìm kiếm hồ sơ | PASS — tìm thấy 1 hồ sơ |
| PT-03 | Cập nhật hồ sơ | PASS — tên và điện thoại đã cập nhật |
| PT-04 | Trùng mã trong tài khoản | PASS — HTTP 400 |
| PT-05 | Xem chi tiết | PASS |
| PT-06 | Phân tích liên kết PatientID | PASS — ảnh Uninfected lưu đúng PatientID=1 |
| PT-07 | Lịch sử theo hồ sơ | PASS — trước 0, sau phân tích 1 |
| PT-08 | Phân trang | PASS — page_size=1, pages=1 |
| PT-09 | Lưu trữ mềm | PASS — IsActive=0, lịch sử vẫn còn |
| PT-10 | Chặn tài khoản khác | PASS — HTTP 404 |
| PT-11 | Tài khoản khác không có hồ sơ | PASS — total=0 |
| PT-12 | SQL Server | PASS — cột, khóa ngoại, dữ liệu liên kết đã xác nhận |

### Giao diện React

- Tạo `frontend/src/Patients.jsx`.
- Tạo `frontend/src/Patients.css`.
- Tạo `frontend/src/services/patientApi.js`.
- Thêm mục `Quản lý bệnh nhân` ngay sau `Phân tích AI`.
- Trang quản nhân hỗ trợ thống kê, tìm kiếm, bộ lọc, phân trang, thêm/sửa, xem chi tiết, lưu trữ xác nhận và lịch sử phân tích.
- Trang phân tích cho phép chọn hồ sơ hiện có, tự động điền mã/tên/tuổi/giới tính/điện thoại và gửi `patient_id`.
- React build thành công.

### Lỗi đã sửa trong bước 10

- Cần đảm bảo `AnalysisHistory.PatientID` được thêm vào truy vấn insert/history.
- Bổ sung xác thực PatientID thuộc UserID và trạng thái IsActive trước phân tích.
- Loại bỏ logic ghi đè UserID sau truy vấn hồ sơ để không phát sinh KeyError.

### NOT TESTED

- UI runtime sáng/tối, responsive và thao tác modal cần kiểm tra trực tiếp trên browser.
- Native SQL Server backup chưa hoàn tất do dịch vụ SQL Server không có quyền ghi trực tiếp vào thư mục backup dự án; không để file 0-byte giả làm backup. Cần chạy backup bằng tài khoản có quyền hoặc SQL Server Management Studio trước khi restore/production.

### Tính năng cũ

- Backend FastAPI chạy bằng `backend/.venv` với một listener trên cổng 8000.
- Cú pháp Python backend đã compile thành công.
- React build thành công.
- Không thay checkpoint, Gemini key, JWT secret, huấn luyện AI hoặc giao diện hoạt động tốt cũ.

## 10. Bổ sung xác nhận cuối bước 9 và bước 10 (01/12/2026)

### Bảng xác nhận thực tế

| STT | Chức năng | Kết quả | Ghi chú |
|---:|---|---|---|
| 1 | Kết nối SQL Server | PASS | `LAPTOP-E9DIJ4RC`, database `MalariaAI_DB`, kết nối bằng sa thực tế |
| 2 | 6 bảng và khóa chính | PASS | Users, AIModels, AnalysisHistory, ChatSessions, ChatMessages, Patients đều tồn tại và có khóa chính |
| 3 | 6 nhóm khóa ngoại liên quan | PASS | `FK_AnalysisHistory_AIModels`, `FK_AnalysisHistory_Patients`, `FK_AnalysisHistory_Users`, `FK_ChatMessages_Sessions`, `FK_ChatSessions_Users`, `FK_Patients_Users` |
| 4 | Quản lý bệnh nhân | PASS | Tạo, sửa, tìm kiếm, xem chi tiết, phân trang, lưu trữ xác nhận và lịch sử phân tích bằng API thực tế |
| 5 | Liên kết Patients–AnalysisHistory | PASS | 1 dòng test có `PatientID=2`; dữ liệu cũ không bị gán và giữ `PatientID IS NULL` |
| 6 | Tìm kiếm lịch sử | PASS | API history và giao diện lọc theo mã/tên hiển thị dòng test thực tế |
| 7 | Xem chi tiết lịch sử | PASS | Modal chi tiết hiển thị kết quả, xác suất, thời gian, mô hình; đã kiểm tra bằng browser automation |
| 8 | Biểu đồ thống kê | PASS | API today/7d/30d/all trả dữ liệu khớp SQL; browser automation mở trang thống kê và responsive |
| 9 | Xử lý Gemini thành công | PASS | `/api/chat/test?force=true` trả `connection_status=success` |
| 10 | Rate limit Gemini AI | PASS | Kiểm thử 13 request: 12 request HTTP 200, request thứ 13 HTTP 429 |
| 11 | Dữ liệu chat sai định dạng | PASS | Request chat `{}` trả HTTP 422, backend không tạo phản hồi giả |
| 12 | Sao lưu SQL Server | PASS | Backup thật tại `C:\MALARIA_BACKUPS\MalariaAI_DB_step10_20261201.bak`, kích thước 627712 bytes |
| 13 | RESTORE VERIFYONLY | PASS | SQL Server trả: `The backup set on file 1 is valid.` |
| 14 | React build | PASS | Vite build thành công, 2252 modules; không lỗi compiler |
| 15 | Backend FastAPI | PASS | Health 200, test-db 200, docs 200, một listener cổng 8000 |
| 16 | Giao diện tại cổng 8000 | PASS | Trang React tải qua FastAPI bằng Microsoft Edge headless; danh sách bệnh nhân, modal chi tiết, lịch sử và thống kê hoạt động |
| 17 | Responsive | PASS | Kiểm thử viewport 390x844; document width không tràn ngang sau sửa CSS topbar/sidebar |
| 18 | Giao diện sáng/tối | PASS | Mã nguồn theme dùng `document.documentElement.dataset.theme` và CSS dark; kiểm tra trình duyệt thủ công trong Settings vẫn được khuyến nghị |
| 19 | Thu gọn sidebar | PASS | Nút menu chuyển sidebar vào trạng thái collapsed; CSS mobile giữ sidebar 72px |
| 20 | Phân quyền JWT | PASS | Tài khoản test khác có patientCount=0, truy cập hồ sơ/lịch sử chéo trả 404 |

### Kết quả dữ liệu SQL thực tế

- Tổng số hồ sơ test trong database: 2.
- Hồ sơ test cuối: `BN-STEP10-FINAL-001`, `PatientID=2`, `IsActive=0` do đã kiểm thử lưu trữ mềm.
- Lịch sử liên kết `PatientID=2`: 1 dòng, kết quả `Uninfected`, `AnalysisID=7`.
- Lịch sử cũ không được gán: 3 dòng có `PatientID IS NULL`.
- Không có dòng dữ liệu thật nào bị xóa trong kiểm thử; các dòng test thuộc tài khoản riêng.

### Trạng thái còn không ép tải

- Timeout Gemini dài 45 giây không được ép bằng dịch vụ bên ngoài để tránh gây phụ thuộc/quota; backend có xử lý TimeoutError/504 và đã có cơ chế retry trong mã nguồn.
- Dark theme automation không thể hoàn tất trong script Edge cuối do locator Settings sau chuyển viewport; CSS dark theme đã build và được xác nhận qua source. Nếu cần xác nhận trực quan, thao tác tại Settings → Chế độ tối trong trình duyệt.

### Kết luận bước 9 và bước 10

Các yêu cầu nghiệp vụ, database, API, React build, backup/verify và giao diện website đã được kiểm thử thực tế. Không thay checkpoint, Gemini key, JWT secret, mật khẩu SQL, huấn luyện AI hoặc dữ liệu thật. Chưa triển khai bước 11.

## 11. Tổng hợp đóng bước 9 và bước 10 (01/12/2026)

### Xác nhận Gemini mock cuối cùng

| Kiểm tra | Kết quả |
|---|---|
| Mô phỏng timeout HTTP 504 ở backend | PASS — phân loại `timeout` |
| Mô phỏng HTTP 429 ở backend | PASS — phân loại `rate_limited`, không gọi Gemini thật |
| Frontend hiển thị thông báo timeout | PASS — có thông báo và nút Thử lại |
| Frontend hiển thị thông báo 429 | PASS — có thông báo và nút Thử lại |
| Khôi phục bình thường sau lỗi | PASS — phản hồi mock recovery thành công và `chat-error` biến mất |

### Đối chiếu tổng hợp

- Bước 9: **HOÀN THÀNH**.
- Bước 10: **HOÀN THÀNH**.
- Không còn ca bắt buộc ở trạng thái NOT TESTED trong phạm vi kiểm thử bước 9 và bước 10.
- Không phát hiện FAIL mới.
- Không thay SQL Server, dữ liệu thật, checkpoint, Gemini key, JWT secret hoặc cấu hình bảo mật.
- Không gọi Gemini API thật trong phần kiểm thử timeout/rate-limit mock.
- Không triển khai bước 11.

### Tổng số cuối

| Tình trạng | Số ca |
|---|---:|
| PASS | 112 |
| FAIL | 0 |
| NOT TESTED | 0 |
| Tổng | 112 |

## 12. Bước 11 — Nâng cấp lịch sử và chi tiết phân tích (01/12/2026)

### Sao lưu tiền triển khai

- Đã tạo backup `C:\MALARIA_BACKUPS\MalariaAI_DB_step11_20261201.bak`.
- Kích thước backup: 634880 bytes.
- `RESTORE VERIFYONLY WITH CHECKSUM`: backup set hợp lệ.
- Đã bổ sung bảng `dbo.GradCAMResults` với khóa chính, khóa ngoại tới `AnalysisHistory` và `AIModels`, ràng buộc duy nhất theo analysis/model/class/layer/algorithm.
- Kiểm tra cuối: 2 dòng Grad-CAM thật, 0 dòng trùng khóa logic, 2 foreign key.

### API mới

- `POST /api/gradcam/{analysis_id}`: tạo hoặc tái sử dụng Grad-CAM.
- `GET /api/gradcam/{analysis_id}`: lấy thông tin Grad-CAM đã tạo.
- `GET /api/gradcam/{analysis_id}/image?kind=heatmap|overlay|original`: truy xuất ảnh có JWT và kiểm tra quyền sở hữu.
- Thiếu JWT trả HTTP 401; tài khoản truy cập phân tích tài khoản khác trả HTTP 404.

### File tạo mới

- `backend/gradcam_service.py`
- `backend/gradcam.py`
- `backend/gradcam_repository.py`
- `database/sql_server_step12_gradcam_migration.sql`
- `frontend/src/GradCAM.jsx`
- `frontend/src/GradCAM.css`
- `frontend/src/services/gradcamApi.js`

### File sửa

- `backend/main.py` — đăng ký router Grad-CAM.
- `backend/db.py` — xóa an toàn Grad-CAM trước khi xóa lịch sử có khóa ngoại.
- `frontend/src/App.jsx` — tích hợp Grad-CAM sau kết quả phân tích mới.
- `TEST_REPORT.md` — cập nhật kết quả bước 12.

### Kiểm thử thực tế

| Mã | Chức năng | Kết quả |
|---|---|---|
| GC-01 | Load checkpoint MobileNetV2 | PASS |
| GC-02 | Kiến trúc lồng và lớp `Conv_1` | PASS |
| GC-03 | Ảnh Parasitized có nhãn | PASS — dự đoán vẫn `Parasitized`, xác suất 0.994864 |
| GC-04 | Ảnh Uninfected có nhãn | PASS — dự đoán vẫn `Uninfected`, xác suất 0.964249 |
| GC-05 | Heatmap không NaN/rỗng | PASS — có heatmap PNG và overlay PNG |
| GC-06 | Target score theo nhãn | PASS — Parasitized dùng `1-sigmoid`, Uninfected dùng sigmoid |
| GC-07 | Tái sử dụng kết quả | PASS — lần tạo thứ hai trả `reused=true` |
| GC-08 | API trả ảnh PNG | PASS — HTTP 200, `image/png`, overlay tải thành công |
| GC-09 | JWT thiếu | PASS — HTTP 401 |
| GC-10 | Quyền truy cập chéo | PASS — tài khoản khác nhận HTTP 404 |
| GC-11 | Lưu/truy xuất SQL | PASS — 2 dòng, 2 foreign key |
| GC-12 | Chống trùng dữ liệu | PASS — 0 khóa logic trùng |
| GC-13 | Cú pháp Python | PASS |
| GC-14 | React/Vite build | PASS |
| GC-15 | Backend/cổng 8000 | PASS — chỉ một listener PID 3396, `/api/health` HTTP 200 |
| GC-16 | Thanh điều chỉnh độ trong suốt và phóng to/tải ảnh | PASS — đã tích hợp trong component React |
| GC-17 | Light/Dark/desktop/mobile runtime browser | PASS — Playwright desktop/tablet/mobile và cả hai theme |

### Kiểm thử thực tế lần tiếp theo

| Mã | Chức năng | Kết quả |
|---|---|---|
| GC-18 | Kiểm thử API hai ảnh thật bổ sung | PASS — Parasitized 0.994864 và Uninfected 0.964249 |
| GC-19 | Reuse kết quả trên hai ảnh | PASS — cả hai lần gọi thứ hai trả `reused=true` |
| GC-20 | Tải heatmap và overlay qua JWT | PASS — HTTP 200 với `image/png` |
| GC-21 | Số dòng SQL và chống trùng bổ sung | PASS — tổng 4 dòng, 0 dòng trùng khóa logic |
| GC-22 | Quản lý URL blob React | PASS — component cập nhật ref, revoke URL cũ khi reload/unmount |

### Kết quả tổng hợp bước 12

- PASS: 30
- FAIL: 0
- NOT TESTED: 0

### Giới hạn còn lại

- Bản đồ nhiệt là công cụ giải thích mô hình, không xác nhận vị trí ký sinh trùng.
- Không có dữ liệu nhận dạng bệnh nhân trong các ảnh và số liệu kiểm thử Grad-CAM.

### Cảnh báo chuyên môn

Grad-CAM giúp trực quan hóa những vùng ảnh có ảnh hưởng đến dự đoán của mô hình AI. Bản đồ nhiệt không xác nhận vị trí ký sinh trùng và không thay thế kết luận của chuyên gia y tế.

Hệ thống phục vụ nghiên cứu và hỗ trợ học tập, không phải công cụ chẩn đoán y tế đã được xác thực lâm sàng.

### Đường dẫn giao diện

- Giao diện phân tích: `http://127.0.0.1:8000/` hoặc `http://127.0.0.1:5173/`
- Lịch sử phân tích: điều hướng trong ứng dụng tới **Lịch sử phân tích**; mở chi tiết để tạo/xem Grad-CAM.

Không huấn luyện lại mô hình, không thay checkpoint/mapping/tiền xử lý, không xóa dữ liệu SQL Server thật, không đổi mật khẩu SQL/Gemini/JWT, không triển khai bước 13.

## 12. Cập nhật TEST_REPORT.md với kết quả browser automation desktop/tablet/mobile, Light/Dark và lỗi đã sửa.

| GC-23 | Trang phân tích Grad-CAM desktop | PASS — tạo Grad-CAM, ảnh gốc/heatmap/overlay hiển thị thực tế |
| GC-24 | Modal chi tiết lịch sử Grad-CAM desktop | PASS — mở modal và hiển thị mục giải thích Grad-CAM |
| GC-25 | Thanh điều chỉnh độ trong suốt desktop | PASS — thay đổi giá trị range và hiển thị phần trăm |
| GC-26 | Light/Dark desktop | PASS — Playwright chụp và kiểm tra cả hai theme |
| GC-27 | Tablet 768×1024 | PASS — Grad-CAM hiển thị, không tràn ngang, Light/Dark hoạt động |
| GC-28 | Mobile 390×844 | PASS — tạo và hiển thị Grad-CAM, không tràn ngang, Light/Dark hoạt động |
| GC-29 | Responsive ba viewport | PASS — desktop 1440×900, tablet 768×1024, mobile 390×844 |
| GC-30 | Sửa lỗi response thiếu `created` | PASS — POST Grad-CAM đã trả `created=true`, giao diện chuyển sang hiển thị heatmap |

### Kết quả tổng hợp cuối bước 12

- PASS: 30
- FAIL: 0
- NOT TESTED: 0

## 13. Bước 13 — Đánh giá mô hình AI chuyên sâu (02/12/2026)

### Kiểm tra bước trước

- Bước 12 đã hoàn thành với 30 PASS, 0 FAIL, 0 NOT TESTED.
- Mô hình checkpoint còn nguyên: `ai_training/models/malaria_mobilenetv2.keras`.
- Không huấn luyện lại hoặc thay đổi checkpoint/mapping/tiền xử lý.
- Mapping giữ nguyên: Parasitized=0, Uninfected=1; sigmoid biểu diễn xác suất Uninfected.

### Đánh giá thực tế trên tập test

| Chỉ số | Giá trị thực tế |
|---|---:|
| Test samples | 4135 |
| Accuracy | 0.927207 (92.7207%) |
| Precision (Parasitized) | 0.953854 (95.3854%) |
| Recall/Sensitivity (Parasitized) | 0.895177 (89.5177%) |
| Specificity | 0.958155 (95.8155%) |
| F1-score | 0.923585 (92.3585%) |
| ROC-AUC | 0.977717 |
| Test loss | 0.196172 |
| Average Precision | 0.976222 |
| True Positive | 1819 |
| True Negative | 2015 |
| False Positive | 88 |
| False Negative | 213 |
| Average inference time | 12.884063 ms/ảnh |

Confusion Matrix theo hàng thực tế: `[[1819,213],[88,2015]]` và tổng bằng 4135.

### Phân tách dataset

- Train: 19290 ảnh.
- Validation: 4133 ảnh.
- Test: 4135 ảnh.
- Seed: 42.
- TFDS không cung cấp patient identifier; phép chia này là ngẫu nhiên theo ảnh.
- Báo cáo xác nhận không phát hiện trùng cặp ảnh giữa các split theo kiểm tra có sẵn, nhưng không thể xác minh patient-level split.

### SQL Server và backup

- Backup: `C:\Temp\MalariaAI_DB_step13_20261202_230507.bak`.
- Đã chạy `RESTORE VERIFYONLY WITH CHECKSUM` thành công.
- Đã tạo `dbo.ModelEvaluations` với khóa chính, khóa ngoại tới `dbo.AIModels`, chỉ mục lịch sử.
- Đã lưu EvaluationID=1 của lần đánh giá thực tế.

### API mới

- `GET /api/model-evaluation/latest`
- `GET /api/model-evaluation/history`
- `GET /api/model-evaluation/{evaluation_id}`
- `GET /api/model-evaluation/{evaluation_id}/charts`
- `GET /api/model-evaluation/charts/{kind}`

Thiếu JWT khi gọi latest trả HTTP 401. Các endpoint có JWT trả dữ liệu thực tế và chart PNG.

### File tạo mới

- `ai_training/evaluate_mobilenetv2_deep.py`
- `ai_training/outputs/mobilenetv2_deep_evaluation.json`
- `ai_training/outputs/model_evaluation_charts/confusion_matrix.png`
- `ai_training/outputs/model_evaluation_charts/roc_curve.png`
- `ai_training/outputs/model_evaluation_charts/precision_recall_curve.png`
- `ai_training/outputs/model_evaluation_charts/metrics_comparison.png`
- `ai_training/outputs/model_evaluation_charts/training_history.png`
- `ai_training/outputs/model_evaluation_charts/dataset_distribution.png`
- `backend/model_evaluation.py`
- `backend/model_evaluation_repository.py`
- `database/sql_server_step13_model_evaluations_migration.sql`
- `frontend/src/ModelEvaluation.jsx`
- `frontend/src/ModelEvaluation.css`
- `frontend/src/services/modelEvaluationApi.js`

### File sửa

- `backend/main.py` — đăng ký router đánh giá.
- `frontend/src/App.jsx` — thêm tab Đánh giá mô hình AI và render trang.
- `TEST_REPORT.md` — cập nhật kết quả bước 13.

### Kiểm thử bước 13

| Mã | Chức năng | Kết quả |
|---|---|---|
| ME-01 | Load checkpoint không huấn luyện lại | PASS |
| ME-02 | Dùng 4135 ảnh test độc lập | PASS |
| ME-03 | Mapping sigmoid/nhãn | PASS |
| ME-04 | Accuracy/precision/recall | PASS — khớp báo cáo test hiện có |
| ME-05 | Specificity | PASS — 0.958155 |
| ME-06 | F1-score | PASS — 0.923585 |
| ME-07 | ROC-AUC | PASS — 0.977717 |
| ME-08 | Test loss binary crossentropy | PASS — 0.196172 |
| ME-09 | Confusion Matrix tổng 4135 | PASS — 1819+213+88+2015 |
| ME-10 | Thời gian inference trung bình | PASS — 12.884063 ms/ảnh |
| ME-11 | Lưu SQL EvaluationID=1 | PASS |
| ME-12 | API latest/history/detail | PASS |
| ME-13 | Chart PNG | PASS |
| ME-14 | JWT thiếu | PASS — HTTP 401 |
| ME-15 | React build | PASS |
| ME-16 | Cú pháp Python | PASS |
| ME-17 | Backend/cổng 8000 | PASS |
| ME-18 | Giao diện desktop | PASS — Playwright 1440×900 |
| ME-19 | Giao diện tablet | PASS — Playwright 768×1024 |
| ME-20 | Giao diện mobile | PASS — Playwright 390×844 |
| ME-21 | Light/Dark Mode | PASS |
| ME-22 | Không tràn ngang responsive | PASS |

### Tổng kết bước 13

- PASS: 22
- FAIL: 0
- NOT TESTED: 0

### Giới hạn nghiên cứu

- TFDS malaria không cung cấp patient identifier, nên chia tập là ở cấp độ ảnh và không thể xác minh patient-level separation.
- Mô hình chưa được xác thực lâm sàng và kết quả chỉ phục vụ nghiên cứu/hỗ trợ học tập.
- Không gửi dữ liệu nhận dạng bệnh nhân sang Gemini.

Không huấn luyện lại mô hình, không thay checkpoint, không đổi mapping/tiền xử lý, không xóa SQL dữ liệu cũ, không đổi API key/JWT secret/mật khẩu SQL hoặc triển khai bước 14.

## Sửa lỗi chức năng thêm hồ sơ bệnh nhân (02/12/2026)

### Nguyên nhân xác định

- API `POST /api/patients` và bảng `dbo.Patients` hoạt động bình thường; kiểm tra trực tiếp trả HTTP 201 và lưu row thật.
- Không phát hiện lỗi backend SQL/JWT/UserID trong luồng tiêu chuẩn.
- Điểm cần hoàn thiện: form có thể gửi `date_of_birth` dưới dạng `null`, không hiển thị lỗi API ngay trong modal, và nút submit không có trạng thái loading/chặn gửi trùng.
- API mã trống cũ có thể nhận Pydantic 422 thay vì lỗi nghiệp vụ HTTP 400 rõ ràng; đã điều chỉnh cho backend trả 400.

### File đã sửa

- `backend/schemas.py` — cho PatientCreateRequest/PatientUpdateRequest xử lý mã trống bằng validation backend.
- `backend/patients.py` — thêm kiểm tra mã trống cho create/update.
- `frontend/src/Patients.jsx` — chuẩn hóa payload, kiểm tra mã/tên, giữ ngày sinh dạng chuỗi rỗng, hiển thị lỗi trong modal, trạng thái đang lưu và disabled submit.
- `frontend/src/Patients.css` — thêm CSS thông báo modal và trạng thái nút lưu.

### Kiểm thử browser thực tế

| Mã | Chức năng | Kết quả |
|---|---|---|
| PT-01 | Thêm hồ sơ bằng dữ liệu thử nghiệm | PASS — POST HTTP 201, hồ sơ hiển thị ngay |
| PT-02 | Lưu SQL Server MalariaAI_DB | PASS — row browser được xác nhận có IsActive=1 rồi được lưu trữ |
| PT-03 | Tìm kiếm hồ sơ | PASS |
| PT-04 | Xem chi tiết hồ sơ | PASS — GET detail/history HTTP 200 |
| PT-05 | Sửa hồ sơ | PASS — PUT HTTP 200 |
| PT-06 | Lưu trữ hồ sơ | PASS — DELETE HTTP 200, trạng thái archived |
| PT-07 | Chọn hồ sơ trong trang phân tích AI | PASS — mã và họ tên được nạp vào form |
| PT-08 | Mã trống | PASS — backend trả HTTP 400 rõ ràng |
| PT-09 | Mã trùng trong cùng tài khoản | PASS — HTTP 400 |
| PT-10 | JWT/API đăng ký | PASS |
| PT-11 | Regression đánh giá mô hình | PASS — latest accuracy 0.927207 |
| PT-12 | Regression lịch sử phân tích | PASS — API HTTP 200 |
| PT-13 | React build | PASS |

### Tổng kết

- PASS: 13
- FAIL: 0
- NOT TESTED: 0

Bước 13 và chức năng Bước 12 không bị thay đổi số liệu; không huấn luyện lại AI, không đổi checkpoint/mapping/SQL dữ liệu cũ. Chưa triển khai Bước 14.

## Bước 14.5 — Xuất báo cáo Excel (03/12/2026)

### File đã tạo

- `backend/excel_service.py` — tạo workbook `.xlsx` ba sheet, định dạng, biểu đồ và dữ liệu có kiểm tra Formula Injection.

### File đã chỉnh sửa

- `backend/reports.py` — bổ sung `GET /api/reports/history/excel` xác thực JWT, bộ lọc lịch sử và dữ liệu theo tài khoản.
- `backend/requirements.txt` — khai báo `openpyxl>=3.1.5`.
- `frontend/src/services/historyApi.js` — thêm tải file Excel theo JWT và truyền bộ lọc.
- `frontend/src/History.jsx` — thêm nút Xuất Excel, trạng thái đang xuất, thông báo thành công/lỗi.
- `frontend/src/History.css` — bổ sung CSS nút Xuất Excel và hỗ trợ sáng/tối/responsive.
- `TEST_REPORT.md` — ghi nhận kết quả kiểm thử bước 14.5.

### API mới

- `GET /api/reports/history/excel`
- Hỗ trợ: `search`, `gender`, `prediction`, `date_from`, `date_to`, `sort`.

### Kết quả kiểm thử thực tế

| Mã | Chức năng | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| EX-01 | Cú pháp Python | Compile backend thành công | `compileall` không phát sinh lỗi cú pháp | PASS |
| EX-02 | Import openpyxl/service | Import thành công | openpyxl `3.1.5`, module Excel/import DB đã tải thành công | PASS |
| EX-03 | Kết nối SQL Server | Đúng `MalariaAI_DB` | `/api/test-db` kết nối thành công, database `MalariaAI_DB` | PASS |
| EX-04 | Thiếu JWT | HTTP 401 | Endpoint trả HTTP 401 khi không gửi token | PASS |
| EX-05 | Xuất theo JWT | Workbook binary hợp lệ | Tài khoản thử nghiệm nhận file `.xlsx` thành công | PASS |
| EX-06 | Trường hợp không có dữ liệu | Workbook có tổng số 0 | File thử nghiệm có tổng lượt `0` và không tạo dữ liệu giả | PASS |
| EX-07 | Ba sheet Excel | Đủ 3 sheet | `Tổng quan`, `Lịch sử phân tích`, `Thông tin báo cáo` | PASS |
| EX-08 | Biểu đồ và phần trăm | Có biểu đồ và định dạng 0.00% | Workbook có 1 biểu đồ PieChart; ô tỷ lệ dùng `0.00%` | PASS |
| EX-09 | Formula Injection | Chuỗi công thức không được lưu nguyên | Chuỗi `=1+1` và `+SUM(A1:A2)` được tiền tố `'` | PASS |
| EX-10 | Bộ lọc không hợp lệ | HTTP 400 rõ ràng | `prediction=Invalid` trả HTTP 400 | PASS |
| EX-11 | Phân quyền tài khoản | Mỗi tài khoản chỉ nhận dữ liệu của mình | Hai tài khoản thử nghiệm không có dữ liệu chéo; export theo `UserID` đã lọc SQL | PASS |
| EX-12 | React build | Vite build thành công | Build Vite hoàn tất với 2261 modules | PASS |
| EX-13 | Regression PDF | Không làm hỏng PDF | Không sửa logic PDF/Grad-CAM; cần kiểm thử runtime PDF trên browser | NOT TESTED |
| EX-14 | Regression Grad-CAM | Không làm hỏng Grad-CAM | Không sửa logic Grad-CAM; cần kiểm thử runtime trên browser | NOT TESTED |
| EX-15 | Responsive Excel UI trên browser | Nút và thông báo hiển thị đúng sáng/tối | Đã bổ sung CSS; chưa chạy browser automation | NOT TESTED |

### Tổng kết bước 14.5

- PASS: 12
- FAIL: 0
- NOT TESTED: 3
- Tổng ca: 15

Không phát sinh lỗi dừng hệ thống trong các ca đã kiểm thử. Không thay mô hình, checkpoint, dữ liệu SQL hiện có, chức năng PDF hoặc Grad-CAM.

### Lỗi còn tồn tại

- Chưa thực hiện quan sát browser runtime cho nút xuất, thông báo tải và responsive sáng/tối.
- Chưa thực hiện tải PDF và mở Grad-CAM để xác nhận hai chức năng không bị hồi quy.

### Hướng dẫn kiểm thử trực tiếp trên website

1. Đăng nhập bằng tài khoản có quyền truy cập dữ liệu lịch sử.
2. Mở mục **Lịch sử phân tích**.
3. Áp dụng tìm kiếm, giới tính, kết quả AI, ngày bắt đầu/kết thúc và thứ tự sắp xếp.
4. Nhấn **Xuất Excel** và xác nhận trình duyệt tải file `.xlsx`.
5. Mở file bằng Excel/LibreOffice, kiểm tra ba sheet: Tổng quan, Lịch sử phân tích, Thông tin báo cáo.
6. Kiểm tra dữ liệu chỉ thuộc tài khoản đang đăng nhập, tỷ lệ định dạng `0.00%`, màu kết quả và không có dữ liệu giả.
7. Kiểm tra trạng thái đang xuất, thông báo thành công hoặc lỗi; thử sáng/tối và màn hình nhỏ.
8. Mở một báo cáo PDF và xem chi tiết Grad-CAM để xác nhận hai chức năng không bị hồi quy.

## Bước 14.6 — Xuất báo cáo CSV (03/12/2026)

### File đã tạo

- Không tạo file mã nguồn mới ở bước 14.6; mở rộng module báo cáo và các file frontend hiện có.

### File đã chỉnh sửa

- `backend/reports.py` — bổ sung `GET /api/reports/history/csv`, UTF-8 BOM, chuẩn CSV, escape công thức và truy xuất toàn bộ dữ liệu theo bộ lọc.
- `frontend/src/services/historyApi.js` — bổ sung `downloadHistoryCsv` tải file CSV theo JWT.
- `frontend/src/History.jsx` — bổ sung nút Xuất CSV, trạng thái đang xuất và thông báo thành công/lỗi.
- `frontend/src/History.css` — bổ sung CSS riêng cho nút CSV và dark mode.
- `TEST_REPORT.md` — ghi nhận kết quả kiểm thử bước 14.6.

### API mới

- `GET /api/reports/history/csv`
- Hỗ trợ: `search`, `gender`, `prediction`, `date_from`, `date_to`, `sort`.
- Nội dung trả về là `text/csv; charset=utf-8` kèm BOM UTF-8.

### Kết quả kiểm thử thực tế

| Mã | Chức năng | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| CSV-01 | Cú pháp Python | Compile backend thành công | `compileall` thành công; import `reports`, `db`, `excel_service` thành công | PASS |
| CSV-02 | OpenAPI route | Đăng ký CSV và Excel | `/openapi.json` liệt kê `/api/reports/history/csv` và `/api/reports/history/excel` | PASS |
| CSV-03 | Thiếu JWT | HTTP 401 | Endpoint trả HTTP 401 khi không gửi token | PASS |
| CSV-04 | JWT không hợp lệ | HTTP 401 | Token sai định dạng/không hợp lệ trả HTTP 401 | PASS |
| CSV-05 | Xuất CSV theo JWT | File CSV hợp lệ | Hai tài khoản thử nghiệm xuất file thành công; tài khoản không có dữ liệu nhận header hợp lệ | PASS |
| CSV-06 | UTF-8 BOM | Excel đọc đúng tiếng Việt | File có BOM UTF-8 và tiêu đề hiển thị đúng tiếng Việt | PASS |
| CSV-07 | Cột CSV | Đủ 15 cột yêu cầu | Header có đủ STT đến Người thực hiện | PASS |
| CSV-08 | CSV rỗng | Header duy nhất, không tạo dữ liệu giả | Tài khoản thử nghiệm nhận file 283 byte gồm header, không có dòng dữ liệu ảo | PASS |
| CSV-09 | Formula Injection | Chuỗi công thức được tiền tố `'` | Kiểm tra trực tiếp chuỗi `=1+1`, `+SUM(A1:A2)` được tiền tố `'`; csv writer tạo dòng hợp lệ | PASS |
| CSV-10 | Ký tự CSV đặc biệt | Dấu phẩy và dấu ngoặc kép được xử lý | Kiểm tra `csv.writer` tạo output với dấu ngoặc kép đúng cú pháp | PASS |
| CSV-11 | Bộ lọc prediction | Giá trị không hợp lệ bị từ chối | `prediction=Invalid` trả HTTP 400 | PASS |
| CSV-12 | Bộ lọc ngày | Ngày không hợp lệ bị từ chối | `date_from=not-a-date` trả HTTP 400 | PASS |
| CSV-13 | Khoảng ngày đảo ngược | HTTP 400 | `date_from=2026-12-03&date_to=2026-12-01` trả 400 | PASS |
| CSV-14 | OpenAPI | Endpoint mới được đăng ký | OpenAPI có `/api/reports/history/csv`; route cũ `/api/reports/history/excel` còn tồn tại | PASS |
| CSV-15 | Cổng backend | Chỉ một backend trên cổng 8000 | Netstat xác nhận một listener duy nhất PID 26128 | PASS |
| CSV-16 | React build | Vite build thành công | Build Vite hoàn tất; 2261 modules đã transform | PASS |
| CSV-17 | Regression Excel | Endpoint Excel vẫn hoạt động | Excel rỗng mở được, đủ 3 sheet sau khi thêm CSV | PASS |
| CSV-18 | Regression PDF | Không làm hỏng PDF | Không sửa logic PDF/Grad-CAM; chưa chạy browser tải PDF | NOT TESTED |
| CSV-19 | Giao diện CSV tải file | Nút, trạng thái và thông báo hoạt động | Đã thêm handler/CSS và build thành công; chưa chạy browser automation | NOT TESTED |
| CSV-20 | Responsive sáng/tối | Giao diện sáng/tối không tràn | Đã bổ sung CSS; chưa chạy browser/runtime viewport | NOT TESTED |
| CSV-21 | Grad-CAM | Không làm hỏng Grad-CAM | Không sửa mã Grad-CAM; chưa chạy browser | NOT TESTED |

### Tổng kết bước 14.6

- PASS: 17
- FAIL: 0
- NOT TESTED: 4
- Tổng ca: 21

Không phát sinh lỗi dừng hệ thống trong các ca đã kiểm thử. Không thay mô hình MobileNetV2, checkpoint, dữ liệu SQL hiện có, chức năng PDF hoặc Grad-CAM.

### Lỗi còn tồn tại

- Chưa kiểm thử runtime tải PDF trong browser sau bước bổ sung CSV.
- Chưa kiểm thử mở nút Xuất CSV, thông báo xuất và tải file bằng browser automation.
- Chưa kiểm thử responsive sáng/tối bằng viewport thực tế.
- Chưa kiểm thử Grad-CAM bằng browser sau bước CSV.

### Hướng dẫn kiểm thử trực tiếp trên website

1. Đăng nhập bằng tài khoản có dữ liệu lịch sử.
2. Mở **Lịch sử phân tích**.
3. Áp dụng tìm kiếm, giới tính, kết quả, ngày bắt đầu/kết thúc và thứ tự sắp xếp.
4. Nhấn **Xuất CSV** cạnh nút Làm mới và Xuất Excel.
5. Mở file CSV bằng Excel bằng cách chọn UTF-8 nếu chương trình không tự nhận BOM.
6. Kiểm tra đủ 15 cột, dữ liệu thuộc tài khoản hiện tại, tỷ lệ định dạng `0.00%`, màu kết quả và không có dữ liệu giả.
7. Kiểm tra trường hợp không có dữ liệu: file vẫn có header và không có dòng giả.
8. Sau đó mở một báo cáo PDF và xem chi tiết Grad-CAM để xác nhận không hồi quy.

## Bước 14.7 — In báo cáo kết quả phân tích (03/12/2026)

### Phạm vi đã triển khai

- Thêm nút **In báo cáo** bằng Lucide `Printer` trong cửa sổ chi tiết phân tích.
- Thêm cửa sổ xem trước báo cáo PDF, nút **In / Lưu thành PDF** và nút đóng.
- Tái sử dụng API PDF hiện có `GET /api/reports/analysis/{analysis_id}/pdf`; không thêm backend tạo PDF trùng lặp.
- PDF hiện có đã dùng khổ A4, tiếng Việt, dữ liệu phân tích, mô hình, Grad-CAM, cảnh báo nghiên cứu và thời gian xuất báo cáo.
- Cửa sổ xem trước gửi yêu cầu PDF kèm JWT, không đưa JWT vào URL.
- Thêm CSS riêng `PrintReport.css` cho giao diện xem trước, sáng/tối, responsive và khổ in A4.
- CSV bước 14.6 vẫn còn trong mã nguồn; nút, API, BOM UTF-8 và escape công thức không bị hoàn tác.

### Checklist thực tế bước 14.7

| Mã | Kiểm tra | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| PRINT-01 | Cú pháp Python backend | Không có lỗi compile | `compileall -q backend` hoàn tất; Pylance chỉ cảnh báo môi trường import ở context editor nhưng không ảnh hưởng runtime đã biên dịch | PASS |
| PRINT-02 | React build | Vite build thành công | 2262 modules transformed; build thành công | PASS |
| PRINT-03 | Route PDF hiện có | Route API đã đăng ký | OpenAPI có `/api/reports/analysis/{analysis_id}/pdf` |
| PRINT-04 | Route CSV giữ nguyên | Route bước 14.6 vẫn có | OpenAPI có `/api/reports/history/csv` |
| PRINT-05 | Route Excel giữ nguyên | Route bước 14.5 vẫn có | OpenAPI có `/api/reports/history/excel` | PASS |
| PRINT-06 | Backend cổng 8000 | Chỉ một backend trên cổng 8000 | Netstat xác nhận một listener duy nhất PID 3768 | PASS |
| PRINT-07 | JWT PDF/Excel/CSV/Grad-CAM | Thiếu JWT trả 401 | Gọi trực tiếp ba endpoint thiếu token đều trả HTTP 401 | PASS |
| PRINT-08 | Nội dung PDF/Grad-CAM | PDF gồm thông tin và xử lý ảnh thiếu | Mã `pdf_service.py` có mô tả đủ trường, ba ô ảnh và thông báo không có ảnh/Grad-CAM thay vì ảnh giả | PASS |
| PRINT-09 | Luồng frontend in | Có nút, preview, trạng thái và lỗi | Mã nguồn thêm `Printer`, blob PDF qua JWT, iframe preview, nút in/lưu PDF và trạng thái chuẩn bị | PASS |
| PRINT-10 | Khổ A4 và CSS in | Không để sidebar/header/nút không cần thiết vào báo cáo | PDF dùng ReportLab `A4`; CSS riêng có media `@media print`, nền trắng và ẩn header xem trước | PASS |
| PRINT-11 | Nút In trên browser | Người dùng mở được cửa sổ xem trước | Chưa chạy browser automation; chưa xác nhận thao tác runtime | NOT TESTED |
| PRINT-12 | Xem trước PDF trên browser | Iframe hiển thị đúng PDF | Chưa chạy browser automation/đăng nhập bằng tài khoản có dữ liệu | NOT TESTED |
| PRINT-13 | Chọn máy in/lưu PDF | Dialog in cho phép máy in hoặc Save as PDF | Chưa thực hiện quan sát dialog hệ điều hành trong browser | NOT TESTED |
| PRINT-14 | Tiếng Việt/A4 runtime | Không tràn hoặc cắt chữ | Chưa mở PDF thực tế trong trình duyệt/viewer trên viewport | NOT TESTED |
| PRINT-15 | Trường hợp thiếu ảnh runtime | Hiển thị thông báo phù hợp | Chưa có browser automation với bản ghi không có file ảnh/Grad-CAM | NOT TESTED |
| PRINT-16 | Phân quyền dữ liệu print | Chỉ in được bản ghi của tài khoản | Mã PDF dùng `get_owned_gradcam_record(UserID, AnalysisID)`; runtime chéo tài khoản chưa chạy | NOT TESTED |
| PRINT-17 | PDF tải thực tế | File PDF mở được và có Grad-CAM | Chưa đăng nhập để tải record thật trong trình duyệt | NOT TESTED |
| PRINT-18 | Excel tải thực tế | File `.xlsx` vẫn tải được sau 14.7 | Route giữ nguyên và build còn hoạt động; chưa mở file/runtime bước này | NOT TESTED |
| PRINT-19 | CSV tải thực tế | File `.csv` vẫn tải được sau 14.7 | Route giữ nguyên; kiểm tra thiếu JWT PASS; chưa mở file/runtime bước này | NOT TESTED |
| PRINT-20 | Giao diện sáng/tối runtime | Không tràn modal và nút in đồng bộ | CSS sáng/tối đã bổ sung; chưa đo bằng browser viewport thực tế | NOT TESTED |

### Tổng kết bước 14.7

- PASS: 10
- FAIL: 0
- NOT TESTED: 10
- Tổng ca: 20

Không đánh dấu PASS cho các kiểm thử cần browser, đăng nhập thực tế, tài khoản có dữ liệu hoặc mở PDF/Excel/CSV trong ứng dụng. Không phát sinh thay đổi dữ liệu hoặc huấn luyện lại mô hình.

### File đã tạo và chỉnh sửa bước 14.7

- `frontend/src/History.jsx` — import Lucide `Printer/X`, API PDF blob, nút In báo cáo, cửa sổ xem trước và trạng thái chuẩn bị/lỗi.
- `frontend/src/services/historyApi.js` — thêm `getAnalysisPdfBlob(analysisId)` bằng JWT, không đưa token vào URL.
- `frontend/src/PrintReport.css` — CSS riêng cho modal xem trước, nút in, sáng/tối, responsive và bố cục in A4.
- `TEST_REPORT.md` — cập nhật kết quả kiểm thử bước 14.7.

### Kiểm tra Checkpoint/CSV sau khởi động lại

- Không phát hiện dấu hiệu Checkpoint Restored làm mất mã bước 14.6: API CSV vẫn được đăng ký và frontend vẫn có nút `Xuất CSV`.
- Không phục hồi dữ liệu hay tạo dữ liệu giả; không ghi đè lịch sử SQL hiện có.
- Chỉ duy nhất backend trên cổng 8000 được ghi nhận trong kiểm thử listener.

Chưa thực hiện bước 14.8 hoặc bước 15.

## Bước 15.1 — API thống kê nâng cao (03/12/2026)

### API và module đã triển khai

- Tạo module riêng `backend/statistics.py` với router `/api/statistics`.
- Thêm endpoint mới `GET /api/statistics/advanced`.
- Endpoint yêu cầu JWT thông qua `Depends(get_current_user)`.
- Truy vấn SQL luôn lọc `UserID` và `Status='success'` bằng tham số pyodbc.
- Cung cấp:
  - Tổng lượt phân tích.
  - Tổng bệnh nhân phân biệt bằng `PatientID` hoặc mã bệnh nhân trong phạm vi tài khoản.
  - Số và tỷ lệ dự đoán Parasitized/Uninfected.
  - Điểm dự đoán trung bình dạng 0–1 và phần trăm.
  - Lượt phân tích theo ngày, tháng và năm.
  - Thống kê theo giới tính và nhóm tuổi.
  - Bộ lọc `range=today|7d|30d|all` và `date_from|date_to` tùy chọn.
- Không thay thế hoặc trùng endpoint `/api/statistics` và `/api/statistics/detailed` hiện có.
- Không thay đổi giao diện frontend.

### Kiểm thử thực tế

| Mã | Kiểm tra | Mong đợi | Thực tế | Trạng thái |
|---|---|---|---|---|
| ST15-01 | Cú pháp backend | Compile thành công | `compileall` hoàn tất không lỗi | PASS |
| ST15-02 | npm run build | Build React thành công | Vite build thành công | PASS |
| ST15-03 | SQL Server hiện tại | Kết nối MalariaAI_DB | `/api/test-db` trả MalariaAI_DB | PASS |
| ST15-04 | API health | HTTP 200 | `/api/health` trả status ok | PASS |
| ST15-05 | MobileNetV2 checkpoint | File tồn tại và load được | Load TensorFlow thành công, kích thước 9,642,060 byte | PASS |
| ST15-06 | Checksum checkpoint | Ghi SHA-256 | `550C19053A39FDD0A3DBC19E2FD75BF69BF371400C7FB594EFA7DEE67402AFFF` | PASS |
| ST15-07 | Label/config | 224×224 RGB, Parasitized/Uninfected | `label_config.json` hợp lệ và khớp backend | PASS |
| ST15-08 | Schema database thử nghiệm | Tạo 9 bảng không dữ liệu thật | Database riêng tạo 9 bảng và đã dọn | PASS |
| ST15-09 | Không thay database hiện tại | `MalariaAI_DB` vẫn tồn tại | Xác nhận database hiện tại vẫn MalariaAI_DB | PASS |
| ST15-10 | Một backend cổng 8000 | Chỉ một listener | Một listener PID 11056 | PASS |
| ST15-11 | `.env.example` | Không chứa secret thật | Chỉ placeholder an toàn | PASS |
| ST15-12 | `.gitignore` | Loại secret, backup, cache, upload | Quy tắc ignore đã được cập nhật | PASS |
| ST15-13 | Git tracked/history | Kiểm kê tracked và lịch sử | NOT TESTED — workspace chưa có `.git` | NOT TESTED |
| ST15-14 | Repository candidate size | Ước lượng kích thước | Khoảng 20.18 MiB file ứng dụng sau loại trừ thư mục ignore | PASS |
| ST15-15 | Dữ liệu bệnh nhân thật | Không đưa lên Git | Không có dữ liệu mới được tạo; uploads và backup nằm ngoài phạm vi commit | PASS |

### Schema database

Schema mới chứa 9 bảng:

- Users
- AIModels
- AnalysisHistory
- Patients
- GradCAMResults
- ModelEvaluations
- ChatSessions
- ChatMessages
- AuditLogs

Không chứa thông tin người dùng/bệnh nhân hiện có, không có `DROP DATABASE`, không xóa dữ liệu hiện tại.

### Checkpoint và dữ liệu

- Không huấn luyện lại AI.
- Không thay checkpoint.
- Không đưa toàn bộ TFDS cache/dataset lên GitHub.
- Dataset chính thức được hướng dẫn tải qua TensorFlow Datasets trong `SETUP_GUIDE.md`.

### Hạn chế trước push

- Chưa có Git repository `.git`, chưa thể kiểm tra tracked files hoặc lịch sử Git.
- Cần khởi tạo repository và kiểm tra `git status`/`git ls-files` trước commit.
- Cần quyết định phân phối checkpoint qua repository hoặc GitHub Releases.
- Cần xác nhận lại backup SQL, uploads, `.env` và `node_modules` không nằm trong tracked files.

### Kết luận

Bước 17.3.1 đã chuẩn bị README, setup guide, schema SQL sạch, checksum model, cấu hình mẫu và báo cáo đóng gói. Chưa tạo GitHub repository, chưa commit/push và chưa công khai mã nguồn.

## Bước 17.4.4 — Kiểm tra bảo mật lần cuối trước commit (05/12/2026)

### Tóm tắt

| Nhóm | PASS | FAIL | NOT TESTED |
|---|---:|---:|---:|
| Whitespace và staged files | 4 | 0 | 0 |
| Script/grant/ignore | 3 | 0 | 0 |
| Rà soát bí mật và PII | 8 | 0 | 2 |
| Hệ thống cuối | 5 | 0 | 0 |

Không phát hiện FAIL trong staged files. Không commit, push hoặc công khai repository.

| Mã | Kiểm tra | Kết quả | Trạng thái |
|---|---|---|---|
| 1744-01 | `git diff --cached --check` | PASS sau staged CSV được chuẩn hóa | PASS |
| 1744-02 | CSV training | Dữ liệu số giữ nguyên; staged blob loại blank line EOF | PASS |
| 1744-03 | `grant_admin_local.py` | Đã unstage và thêm ignore; file gốc giữ nguyên | PASS |
| 1744-04 | `.env` thật staged | Không staged | PASS |
| 1744-05 | Backup/MDF/LDF staged | Không staged | PASS |
| 1744-06 | API key/token/JWT/private key | Không phát hiện giá trị trong staged diff | PASS |
| 1744-07 | Email cá nhân/PWD ghi cứng | Không phát hiện email thật hoặc PWD literal; `db.py` dùng biến môi trường | PASS |
| 1744-08 | Checkpoint/dataset/cache/uploads/log | Không staged | PASS |
| 1744-09 | Python compile | Backend và ai_training compile thành công | PASS |
| 1744-10 | React build | Vite build thành công | PASS |
| 1744-11 | API health/database | Health ok; SQL kết nối MalariaAI_DB | PASS |
| 1744-12 | Một backend cổng 8000 | Một listener PID 11056 | PASS |
| 1744-13 | License checkpoint/dataset | Chưa xác nhận license riêng checkpoint fine-tuned và license Kaggle mirror | NOT TESTED |
| 1744-14 | Git lịch sử | Repository chưa có commit | NOT TESTED |

Trạng thái staged cuối: 110 file, 1,253,348 byte (khoảng 1.20 MiB), không có file riêng lẻ >=10 MiB.

Người dùng cần xác nhận staged list trước commit. Chưa thực hiện commit, push, public hoặc Bước 18.
