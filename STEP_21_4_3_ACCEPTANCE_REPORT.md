# Báo cáo nghiệm thu bước 21.4.3 — Quản lý hồ sơ bệnh nhân

Ngày: 14/12/2026

## Phạm vi

Tiếp tục từ workspace hiện tại và hoàn tất phần kiểm thử còn thiếu của bước 21.4.3. Không tạo lại DEMO, không huấn luyện mô hình, không sửa schema, không thay dữ liệu nghiệp vụ, không commit/push và không triển khai.

## Kết quả nghiệm thu

| Hạng mục | Kết quả | Ghi chú |
|---|---|---|
| README, SETUP_GUIDE và báo cáo 21.1 | PASS | Khôi phục đúng tiến độ; gói SQL 21.3 ghi nhận 16 bảng/179 cột. |
| Thay đổi chưa commit | PASS | Đã bảo toàn các file modified/untracked hiện hữu; không stage, xóa hoặc ghi đè chúng. |
| Schema/quyền tham chiếu | PASS | Runner đối chiếu quyền hiệu lực trên 179 cột và khởi tạo schema sạch 16 bảng trong DB thử nghiệm. |
| API hồ sơ bệnh nhân | PASS | Tạo, kiểm tra dữ liệu không hợp lệ, trùng mã, cập nhật, chi tiết, bộ lọc; phân quyền và cô lập tài khoản; liên kết phân tích, lịch sử snapshot, Grad-CAM, lưu trữ và khôi phục. |
| Chromium desktop | PASS | Tạo/sửa hồ sơ, tìm kiếm/lọc, chi tiết, tạo phân tích theo hồ sơ, xem lịch sử và Grad-CAM. |
| Chromium responsive 360px | PASS | Picker, lưu trữ, giữ lịch sử, khôi phục; không tràn chiều ngang và không phát sinh page error. |
| Kiểm thử tích hợp Doctor đi kèm runner | PASS | Đăng ký/xác minh, RBAC, thu hồi chia sẻ, khóa phiên, audit/notification và hồ sơ mô phỏng còn bị hạn chế. |
| Production Vite build | PASS theo trạng thái bàn giao | Đã đạt trước lượt này; không chạy lại. |
| DB nghiệp vụ/DEMO | Không thay đổi | DB nguồn chỉ được đọc để lấy snapshot quyền; các ca ghi chạy trên DB/login thử nghiệm riêng. Runner xác nhận DB và login tạm đã được xóa. Không gọi DEMO. |
| GitHub/triển khai/chi phí | Không phát sinh | Không commit, push, deploy hoặc gọi dịch vụ tính phí. |

## Lệnh và kết quả chạy

Đã chạy `backend/.venv/Scripts/python.exe backend/test_patients_2143.py --browser` bằng Windows session có quyền dùng credential SQL cục bộ. Lượt trong sandbox ban đầu bị giới hạn bởi Windows credential/TLS; chạy lại ngoài sandbox thành công. Runner báo PASS toàn bộ ca API bệnh nhân, hai nhóm Chromium, và các ca Doctor tích hợp; kết thúc với `Temporary test database and login removed`.

## Kết luận

Bước 21.4.3 **ĐẠT nghiệm thu**. Bản SQL nghiệp vụ giữ nguyên 16 bảng/179 cột; không có DDL/DML nào chạy trên DB nghiệp vụ. DEMO, checkpoint mô hình và dữ liệu huấn luyện được giữ nguyên.

**Dừng tại bước 21.4.3; chờ người dùng xác nhận trước khi chuyển sang bước 21.4.4.**
