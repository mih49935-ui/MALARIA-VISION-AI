# Đặc tả BFD — Phân rã chức năng MALARIA VISION AI

BFD phản ánh chính xác các chức năng đang được triển khai trong giao diện React (`frontend/src/App.jsx`, `frontend/src/layouts/*`) và các router FastAPI (`backend/`). Dữ liệu bảng `dbo.Patients` và các cột snapshot `Patient*` trong `dbo.AnalysisHistory` chỉ còn là schema legacy bảo toàn dữ liệu; không có menu, route hay API quản lý hồ sơ bệnh nhân độc lập.

```text
0. MALARIA VISION AI
├── 1. Xác thực & Khôi phục tài khoản (cổng chung)
│   ├── 1.1 Đăng ký tài khoản (User hoặc Doctor kèm hồ sơ chuyên môn)
│   ├── 1.2 Đăng nhập & cấp JWT Session
│   ├── 1.3 Đăng xuất & thu hồi phiên JWT
│   └── 1.4 Khôi phục mật khẩu qua OTP Email (/forgot-password — giữ route & backend, bỏ nút trên /login)
│       ├── 1.4.1 Nhập email đã đăng ký & gửi yêu cầu OTP
│       ├── 1.4.2 Gửi lại OTP (có cooldown 60s & giới hạn theo email/IP)
│       ├── 1.4.3 Xác thực OTP 6 chữ số (đếm ngược 5 phút, tối đa 5 lần nhập)
│       └── 1.4.4 Đặt lại mật khẩu mới (Argon2id) & thu hồi mọi phiên cũ
├── 2. User (13 mục điều hướng)
│   ├── 2.1 Tổng quan (/user/dashboard)
│   ├── 2.2 Phân tích ảnh tế bào máu (/user/analysis)
│   │   ├── 2.2.1 Tải lên ảnh tế bào máu (JPG/JPEG/PNG/WEBP ≤ 10 MiB)
│   │   ├── 2.2.2 Kiểm tra định dạng, kích thước, tiền xử lý RGB 224×224
│   │   ├── 2.2.3 Phân loại MobileNetV2 (Parasitized / Uninfected)
│   │   └── 2.2.4 Lưu kết quả theo UserID phiên đăng nhập
│   ├── 2.3 Kết quả phân tích (/user/results)
│   │   ├── 2.3.1 Xem nhãn dự đoán, xác suất và đánh giá tham khảo
│   │   └── 2.3.2 Tạo và xem bản đồ nhiệt giải thích Grad-CAM (Conv_1)
│   ├── 2.4 Lịch sử phân tích (/user/history)
│   │   ├── 2.4.1 Tìm theo mã phân tích, lọc kết quả/ngày, sắp xếp và phân trang
│   │   ├── 2.4.2 Xem chi tiết kết quả, ảnh gốc và Grad-CAM thuộc tài khoản
│   │   ├── 2.4.3 Xóa lịch sử phân tích thuộc tài khoản
│   │   └── 2.4.4 Xuất báo cáo lịch sử (Excel / CSV) và chi tiết ca (PDF)
│   ├── 2.5 Thống kê (/user/statistics)
│   │   ├── 2.5.1 Xem biểu đồ và chỉ số phân tích theo khoảng thời gian
│   │   └── 2.5.2 Xuất báo cáo thống kê (PDF / Excel / CSV)
│   ├── 2.6 Tìm bác sĩ (/user/doctors)
│   │   └── 2.6.1 Tra cứu danh sách bác sĩ đã xác minh đủ điều kiện
│   ├── 2.7 Yêu cầu bác sĩ xem xét (/user/review-requests)
│   │   ├── 2.7.1 Gửi yêu cầu xem xét kèm xác nhận đồng ý chia sẻ (AnalysisShares)
│   │   ├── 2.7.2 Theo dõi trạng thái hoặc hủy yêu cầu còn mở
│   │   └── 2.7.3 Xem nhận xét chuyên môn chính thức từ bác sĩ
│   ├── 2.8 Hỏi đáp với bác sĩ (/user/consultations)
│   │   ├── 2.8.1 Trao đổi tin nhắn theo yêu cầu đã tiếp nhận
│   │   ├── 2.8.2 Đánh dấu đã đọc và xem số tin chưa đọc
│   │   └── 2.8.3 Thu hồi quyền chia sẻ kết quả (revoke-share)
│   ├── 2.9 Trợ lý AI (/user/assistant)
│   │   ├── 2.9.1 Chọn chủ đề giáo dục thuộc allowlist & xác nhận consent
│   │   └── 2.9.2 Xem trả lời Gemini (tùy chọn) và quản lý phiên trò chuyện
│   ├── 2.10 Đánh giá mô hình AI (/user/evaluation)
│   │   └── 2.10.1 Xem chỉ số đánh giá, ma trận nhầm lẫn và 6 biểu đồ đã lưu
│   ├── 2.11 Thông báo (/user/notifications)
│   ├── 2.12 Tài khoản cá nhân (/user/profile — xem/cập nhật họ tên, đổi mật khẩu)
│   └── 2.13 Cài đặt (/user/settings — giao diện sáng/tối, kiểm tra kết nối DB/AI)
├── 3. Doctor (10 mục điều hướng)
│   ├── 3.1 Tổng quan (/doctor/dashboard)
│   ├── 3.2 Hồ sơ chuyên môn (/doctor/profile — khai báo/cập nhật thông tin)
│   ├── 3.3 Trạng thái xác minh / xét duyệt (/doctor/verification)
│   ├── 3.4 Yêu cầu xem xét AI (/doctor/reviews — cần VERIFIED & đủ điều kiện)
│   │   ├── 3.4.1 Xem danh sách và chi tiết yêu cầu được giao
│   │   └── 3.4.2 Tiếp nhận (accept) hoặc từ chối (reject có lý do)
│   ├── 3.5 Kết quả được chia sẻ (/doctor/shared-analyses — xem ảnh gốc/Grad-CAM được chia sẻ)
│   ├── 3.6 Nhận xét chuyên môn (/doctor/responses)
│   │   ├── 3.6.1 Lưu/cập nhật bản nháp phản hồi (DRAFT)
│   │   └── 3.6.2 Gửi phản hồi chính thức (SENT) và hoàn tất yêu cầu
│   ├── 3.7 Hỏi đáp người dùng (/doctor/consultations — gửi/đọc tin nhắn)
│   ├── 3.8 Thông báo (/doctor/notifications)
│   ├── 3.9 Tài khoản cá nhân (/doctor/account)
│   └── 3.10 Cài đặt (/doctor/settings)
└── 4. Admin (13 mục điều hướng)
    ├── 4.1 Tổng quan (/admin/dashboard — KPI & trạng thái dịch vụ)
    ├── 4.2 Quản lý người dùng (/admin/users — tìm, khóa/mở, đổi vai trò)
    ├── 4.3 Quản lý bác sĩ (/admin/doctors — xét duyệt verify/reject/revoke theo revision)
    ├── 4.4 Ca phân tích AI (/admin/analyses — danh sách chỉ đọc, không trả ảnh/đường dẫn)
    ├── 4.5 Yêu cầu xem xét (/admin/review-requests — danh sách chỉ đọc, lọc trạng thái/quá hạn)
    ├── 4.6 Kết quả chia sẻ (/admin/shares — metadata chia sẻ/thu hồi chỉ đọc)
    ├── 4.7 Hoạt động hỏi đáp (/admin/chat-activity — số tin/thời điểm, không lộ nội dung chat)
    ├── 4.8 Mô hình AI (/admin/models — thông tin AIModels và số lượt đánh giá)
    ├── 4.9 Thống kê & báo cáo (/admin/reports — tổng hợp số liệu & xuất CSV)
    ├── 4.10 Nhật ký hệ thống (/admin/audit — tra cứu AuditLogs & thống kê)
    ├── 4.11 Bảo mật (/admin/security — sự kiện đăng nhập/ủy quyền thất bại)
    ├── 4.12 Thông báo (/admin/notifications — xem thông báo & phát thông báo mẫu)
    └── 4.13 Cài đặt tài khoản (/admin/settings — thông tin cá nhân, đổi mật khẩu, giao diện)
```

## Đối chiếu phạm vi thực tế

- **Tổng 36 mục điều hướng theo vai trò:** User (13 mục trong `frontend/src/layouts/UserLayout.jsx`), Doctor (10 mục trong `frontend/src/layouts/DoctorLayout.jsx`), Admin (13 mục trong `frontend/src/layouts/AdminLayout.jsx`), cộng luồng xác thực & khôi phục mật khẩu `/forgot-password` trong `frontend/src/App.jsx`.
- **Không còn quản lý bệnh nhân độc lập:** Router `patients` không được đăng ký; `POST /api/ai/predict` chỉ nhận trường `file` (từ chối metadata bệnh nhân với HTTP `422`), gắn `UserID` từ JWT và để `NULL` các cột `Patient*` trong `dbo.AnalysisHistory`.
- **Cách ly quyền theo vai trò:** Admin chỉ xem metadata vận hành trên 6 mục mở rộng (`/api/admin/operations/*`, `/api/admin/dashboard`), không xem ảnh gốc, đường dẫn ảnh, nội dung chat hoặc nội dung nhận xét chuyên môn của User/Doctor.
- **Khôi phục mật khẩu:** Giao diện `/login` đã loại bỏ nút *"Quên mật khẩu?"* (chỉ giữ 1 ô Email, 1 ô Mật khẩu, nút hiện/ẩn mật khẩu và đăng nhập/đăng ký). Component `PasswordRecovery`, route `/forgot-password`, API OTP (`/api/auth/password-reset/{request,resend,verify,reset}` trong `backend/password_reset.py`) và chức năng đổi mật khẩu trong tài khoản cá nhân vẫn được giữ nguyên.
