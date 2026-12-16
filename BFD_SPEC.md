# Đặc tả BFD — Phân rã chức năng MALARIA VISION AI

BFD thể hiện chức năng hiện được triển khai trong giao diện và API. Database còn các trường/bảng hồ sơ cũ để bảo toàn dữ liệu; chúng không thuộc nghiệp vụ mới.

```text
0. MALARIA VISION AI
├── 1. User
│   ├── 1.1 Tài khoản
│   │   ├── 1.1.1 Đăng ký User
│   │   ├── 1.1.2 Đăng nhập
│   │   ├── 1.1.3 Đăng xuất
│   │   ├── 1.1.4 Xem tài khoản cá nhân
│   │   ├── 1.1.5 Cập nhật tên cá nhân
│   │   └── 1.1.6 Đổi mật khẩu
│   ├── 1.2 Phân tích ảnh tế bào máu
│   │   ├── 1.2.1 Chọn ảnh một tế bào máu
│   │   ├── 1.2.2 Kiểm tra định dạng và kích thước ảnh
│   │   ├── 1.2.3 Phân loại MobileNetV2
│   │   └── 1.2.4 Lưu kết quả theo tài khoản đang đăng nhập
│   ├── 1.3 Kết quả và lịch sử
│   │   ├── 1.3.1 Xem kết quả và Grad-CAM
│   │   ├── 1.3.2 Tìm theo mã phân tích, lọc kết quả/ngày, sắp xếp và phân trang
│   │   ├── 1.3.3 Xem chi tiết và ảnh thuộc tài khoản
│   │   ├── 1.3.4 Xóa lịch sử thuộc tài khoản
│   │   └── 1.3.5 Xuất PDF, Excel hoặc CSV lịch sử
│   ├── 1.4 Thống kê và đánh giá mô hình
│   │   ├── 1.4.1 Xem thống kê tài khoản theo thời gian
│   │   ├── 1.4.2 Xuất PDF/Excel thống kê
│   │   └── 1.4.3 Xem chỉ số và biểu đồ đánh giá mô hình
│   ├── 1.5 Hỗ trợ chuyên môn
│   │   ├── 1.5.1 Tìm bác sĩ đủ điều kiện
│   │   ├── 1.5.2 Gửi yêu cầu xem xét và đồng ý chia sẻ kết quả
│   │   ├── 1.5.3 Theo dõi, xem hoặc hủy yêu cầu
│   │   ├── 1.5.4 Xem nhận xét chuyên môn
│   │   └── 1.5.5 Trao đổi tin nhắn với bác sĩ đã tiếp nhận
│   ├── 1.6 Trợ lý AI giáo dục
│   │   ├── 1.6.1 Chọn chủ đề trong allowlist
│   │   ├── 1.6.2 Đồng ý gửi câu hỏi hiện tại
│   │   └── 1.6.3 Xem câu trả lời/trạng thái và quản lý phiên trò chuyện
│   └── 1.7 Tiện ích
│       └── 1.7.1 Xem/đánh dấu thông báo
├── 2. Doctor
│   ├── 2.1 Tài khoản và hồ sơ
│   │   ├── 2.1.1 Đăng ký Doctor
│   │   ├── 2.1.2 Xem/cập nhật hồ sơ chuyên môn
│   │   ├── 2.1.3 Xem trạng thái xác minh
│   │   ├── 2.1.4 Quản lý tài khoản cá nhân, đổi mật khẩu
│   │   └── 2.1.5 Xem tổng quan/thông báo
│   ├── 2.2 Xem xét phân tích (yêu cầu Doctor đã xác minh)
│   │   ├── 2.2.1 Xem yêu cầu được giao
│   │   ├── 2.2.2 Tiếp nhận/từ chối yêu cầu
│   │   ├── 2.2.3 Xem kết quả và ảnh được chia sẻ
│   │   ├── 2.2.4 Tạo/cập nhật bản nháp chuyên môn
│   │   └── 2.2.5 Gửi phản hồi chuyên môn
│   └── 2.3 Trao đổi
│       ├── 2.3.1 Xem hội thoại và tin chưa đọc
│       ├── 2.3.2 Gửi/đọc tin nhắn
│       └── 2.3.3 Xem thông báo
└── 3. Admin
    ├── 3.1 Tổng quan
    ├── 3.2 Quản lý người dùng
    ├── 3.3 Nhật ký hệ thống
    ├── 3.4 Bảo mật/giám sát
    ├── 3.5 Thông báo
    ├── 3.6 Quản lý bác sĩ và xác minh
    └── 3.7 Tài khoản/cài đặt và đăng xuất
```

## Đối chiếu phạm vi

- User không có menu, route ứng dụng hay API được đăng ký để quản lý hồ sơ bệnh nhân. API mới `/api/ai/predict` chỉ nhận ảnh, từ chối metadata không hỗ trợ (`422`), lấy `UserID` từ JWT và lưu kết quả cá nhân.
- Hồ sơ và cột Patient cũ trong SQL được giữ nguyên làm dữ liệu legacy; không có thao tác migration/xóa trong bước này. Kết quả mới để NULL các cột Patient nullable.
- Menu User có đúng 13 mục: Tổng quan, Phân tích ảnh tế bào máu, Kết quả phân tích, Lịch sử phân tích, Thống kê, Tìm bác sĩ, Yêu cầu bác sĩ xem xét, Hỏi đáp với bác sĩ, Trợ lý AI, Đánh giá mô hình AI, Thông báo, Tài khoản cá nhân, Cài đặt.
- Doctor chỉ xem nội dung lâm sàng khi tài khoản/hồ sơ active, role Doctor, xác minh VERIFIED và có quyền share hợp lệ. Admin không đọc phân tích riêng của User.
- Trợ lý Gemini chỉ dành cho câu hỏi giáo dục theo allowlist và consent. Không phải chat y khoa tự do.
- Căn cứ: `frontend/src/layouts/UserLayout.jsx`, `DoctorLayout.jsx`, `AdminLayout.jsx`; `backend/main.py`, `auth.py`, `user_portal.py`, `doctor.py`, `professional_reviews.py`, `admin.py`, `admin_doctors.py`, `ai_chat.py`.

Thống kê Admin đếm lượt phân tích thành công, không phân loại theo đối tượng. User xuất lịch sử và thống kê theo tài khoản, không lọc theo tuổi hay giới tính.
