# Nghiệm thu 21.5.1B và 21.5.1C · 15/12/2026

**136 mục, 132 PASS, 0 FAIL, 4 NOT TESTED.** Gồm 23 nhóm tích hợp trên SQL cô lập, 102 ca Chromium có ảnh và 7 kiểm tra kỹ thuật đạt. Build độc lập trả 0. Bốn mục chưa thử là preview tương tác, tải nhiều tiến trình, mọi tổ hợp thao tác UI và đọc ngược PDF sau render. Không cộng dồn báo cáo lịch sử.

[Hồi quy và cách đếm](STEP_21_5_1C_REGRESSION_REPORT.md) · [Bảo mật](STEP_21_5_1B_SECURITY_AND_REMEDIATION_REPORT.md) · [Giao diện](UI_REVIEW_REPORT.md) · [Mở ba vai trò](SETUP_GUIDE.md#preview-2151c) · [Thư viện ảnh cục bộ](artifacts/2151c/index.html)

## Kết quả lịch sử

# Tổng hợp bằng chứng kiểm thử và trạng thái bước 21.5.1A

Ngày 15/12/2026, chạy backend/test_removal_2151a.py bằng Python 3.11.9 trong backend/.venv. Lần cuối trả mã 0. SQL Server dùng database tạm riêng và ảnh PNG tổng hợp. Xem [báo cáo nghiệm thu](STEP_21_5_1A_REMOVE_PATIENT_MANAGEMENT_REPORT.md).

| Phạm vi | Kết quả 21.5.1A |
|---|---|
| Đăng ký, đăng nhập, đăng xuất, sửa tên, đổi mật khẩu, vô hiệu phiên | PASS |
| User, Doctor, Admin, truy cập chéo, xác minh, thu hồi quyền | PASS cho các ca trong runner |
| API hồ sơ cũ và gửi patient_id khi dự đoán | PASS, API không đăng ký, metadata trả 422 |
| MobileNetV2, Grad-CAM, UserID, sáu cột NULL, lịch sử cũ | PASS |
| PDF, Excel, CSV và thống kê | PASS trên dữ liệu tổng hợp |
| Tìm bác sĩ, chia sẻ, tin nhắn, nhận xét, thông báo, quản trị | PASS cho luồng API được liệt kê trong báo cáo |
| Đánh giá mô hình | PASS đối chiếu JSON và biểu đồ đã lưu |
| Gemini | PASS mock và trạng thái thiếu khóa. API thật NOT TESTED |
| Chromium 1440 và 360 px | PASS cho menu, route cũ, phân tích, lịch sử, thống kê |
| Dữ liệu thật, thiết bị di động thật, cloud, tải đồng thời | NOT TESTED |

## Bằng chứng hiệu năng lịch sử

Cold prediction 11,962 ms (gồm nạp model); warm 4 request 97–115 ms, median 113 ms; Grad-CAM median 1,550 ms; overlay service median 1,505 ms; đọc overlay median 44 ms; history detail 39–41 ms; PDF 152–171 ms; statistics 31–35 ms. Đây là số đo loopback/fixture lịch sử, không phải SLA và chưa đo lại sau thay đổi.

## Giới hạn

Các runner cũ có thể dùng API đã bỏ hoặc đọc catalog chính. Dùng hướng dẫn 21.5.1A trong SETUP_GUIDE.md. Các phát hiện ngoài phạm vi ở 21.5.1 vẫn mở. Không huấn luyện lại hoặc đánh giá lại trên tập kiểm thử.
