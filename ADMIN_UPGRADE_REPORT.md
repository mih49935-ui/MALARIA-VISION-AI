# Báo cáo nâng cấp Admin

## Phạm vi

Giữ nguyên 7 trang Admin có sẵn và bổ sung 6 trang: ca phân tích AI, yêu cầu xem xét, kết quả chia sẻ, hoạt động hỏi đáp, mô hình AI, thống kê và báo cáo. Dashboard được đồng bộ KPI. Không thêm danh mục, khiếu nại, MFA hoặc cấu hình hệ thống nâng cao.

## Dữ liệu và cô lập

- Dùng các bảng có sẵn: `AnalysisHistory`, `ReviewRequests`, `AnalysisShares`, `ConsultationMessages`, `AIModels`, `ModelEvaluations`; không thêm migration.
- Tạo database thử nghiệm `MalariaAI_DB_DEMO` bằng SQL packaging sẵn có (`database/schema.sql` và các migration đóng gói cần thiết). Chỉ chạy seed dữ liệu tổng hợp trong database này.
- `.demo/.env` đã sửa để dùng `DB_NAME=MalariaAI_DB_DEMO`, `DB_USER=malaria_demo_app`. Đã xác minh SQL trả về database `MalariaAI_DB_DEMO`, login `malaria_demo_app`, `HAS_DBACCESS('MalariaAI_DB')=0`, không phải `sysadmin` hoặc `db_owner`.
- Không truy vấn nghiệp vụ, migration hoặc thay đổi `MalariaAI_DB`. Website demo không có quyền truy cập database chính.
- Không lưu mật khẩu thử trong source, Git hoặc log. Các mật khẩu kiểm thử chỉ tồn tại trong bộ nhớ; hash tài khoản demo hiện không tương ứng với mật khẩu mặc định có thể đoán. Hãy đặt mật khẩu cá nhân theo hướng dẫn bàn giao.

## Kiểm thử đã chạy

- Dùng đúng `backend\.venv\Scripts\python.exe` (Python 3.11.9). FastAPI 0.162.7, Uvicorn 0.54.0, pyodbc 5.5.0, Pydantic 2.14.3, pwdlib 0.4.2, PyJWT 2.15.1, requests 2.34.2; `pip check` sạch, không cài thêm dependency.
- Sáu API mới trên SQL Server demo: analyses, review requests, shares, chat activity, models và Dashboard/reports trả HTTP 200 cho Admin. Không xác thực trả 401; User và Doctor trả 403 cho tất cả các endpoint này.
- Dữ liệu thực tế trong DB demo: 4 tài khoản, 5 ca phân tích, 4 yêu cầu xem xét, 4 chia sẻ. Dashboard API khớp chính xác với truy vấn SQL trực tiếp.
- Lọc tìm kiếm ca phân tích, lọc trạng thái yêu cầu, dữ liệu rỗng, `page_no=1/2`, giới hạn trang và truy vấn danh sách đều chạy được. Trang mô hình trả danh sách rỗng hợp lệ vì fixture không có model đánh giá.
- API hoạt động hỏi đáp chỉ trả số lượng và thời điểm; không trả nội dung tin nhắn. API ca phân tích không trả ảnh hoặc đường dẫn ảnh; API yêu cầu không trả nhận xét chuyên môn.
- Đăng nhập Admin thật qua trình duyệt; Dashboard và cả 13 trang Admin mở được. Xuất CSV thành công, có các cột và số liệu tổng hợp. Không có lỗi Console, lỗi JavaScript hoặc phản hồi API 4xx/5xx trong lượt duyệt.
- Không kiểm thử lại toàn bộ đồ án, không huấn luyện AI, không commit/push.

## Tài khoản demo

| Email | Vai trò | Trạng thái |
| --- | --- | --- |
| `[admin-email-redacted]` | Admin | Hoạt động |
| `user-demo@example.com` | User | Hoạt động |
| `doctor-fixture@example.com` | Doctor | Đã xác minh, hồ sơ fixture |

Đã kiểm tra email, vai trò, trạng thái hoạt động và xác minh Doctor trực tiếp trong `MalariaAI_DB_DEMO`. Mật khẩu lưu dạng hash nên không thể đọc lại. Đặt mật khẩu mới bằng prompt bảo mật; không nhập mật khẩu vào file `.env`, source, Git hoặc chat.

## Chạy website demo

- Frontend: `http://127.0.0.1:5174/login`
- Backend health: `http://127.0.0.1:8001/api/health` (đã trả `demo_mode=true`)
- Backend dùng `.demo/.env`; không dùng cấu hình `backend/.env` trỏ database chính.
- Đặt mật khẩu cho ba tài khoản trước lần đăng nhập trải nghiệm đầu tiên.
