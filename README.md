# MALARIA VISION AI

Ứng dụng đồ án hỗ trợ quan sát và phân loại ảnh tế bào máu bằng MobileNetV2, kèm bản đồ Grad-CAM để minh họa vùng ảnh có ảnh hưởng đến dự đoán. Hệ thống có cổng người dùng, bác sĩ và quản trị viên, được xây dựng phục vụ học tập và trình bày đồ án.

> **Giới hạn:** Đây là phần mềm nghiên cứu học tập, không phải thiết bị y tế, không thay thế chẩn đoán hoặc tư vấn của chuyên gia. Kết quả AI có thể sai và không được dùng làm căn cứ điều trị.

## Chức năng chính

- Đăng ký, đăng nhập và phân quyền theo vai trò User, Doctor, Admin.
- Tải ảnh tế bào máu lên để phân tích bằng mô hình MobileNetV2 hiện có.
- Xem kết quả, lịch sử phân tích và hình minh họa Grad-CAM.
- Chia sẻ kết quả để bác sĩ xem xét; trao đổi và nhận thông báo trong phạm vi ứng dụng.
- Xem thống kê và xuất báo cáo PDF, Excel hoặc CSV.
- Trợ lý Gemini là tùy chọn; không có API key trong repository. Khi bật, nội dung gửi tới dịch vụ ngoài cần tuân theo đồng ý của người dùng và điều khoản của nhà cung cấp.

## Kiến trúc

- **Frontend:** React, Vite và Recharts.
- **Backend:** Python, FastAPI, JWT và các API REST.
- **Database:** Microsoft SQL Server; lớp truy cập dùng `pyodbc`.
- **AI:** TensorFlow/Keras, MobileNetV2 và Grad-CAM.
- **Báo cáo:** ReportLab cho PDF; OpenPyXL cho Excel.

```text
Trình duyệt
    │
    ├── React + Vite
    │       └── REST API, xác thực JWT
    │
    └── FastAPI
            ├── SQL Server
            ├── MobileNetV2 + Grad-CAM (khi có artifact được phép sử dụng)
            └── PDF / Excel / CSV
```

## Bắt đầu

Hướng dẫn cài đặt và chạy **trên Windows cục bộ** nằm trong [SETUP_GUIDE.md](SETUP_GUIDE.md). Hướng dẫn tạo schema và tài khoản runtime nằm trong [database/README.md](database/README.md).

Bản cài mới phải dùng database riêng `MalariaAI_Package` theo hướng dẫn. Không chạy script cài đặt, migration hoặc kiểm thử ghi dữ liệu trên `MalariaAI_DB` của máy chủ đồ án. Không sao chép `.env`, DPAPI, database hay tài khoản từ máy phát triển sang máy khác.

Các tệp `.env.example` chỉ là mẫu; điền secret riêng trong môi trường cục bộ và không commit chúng. Frontend chỉ nhận cấu hình không bí mật. Không đưa JWT secret, mật khẩu SQL hoặc Gemini API key vào biến `VITE_`.

## Mô hình, dữ liệu và giới hạn quyền sử dụng

Gói mã nguồn không kèm dataset, ảnh mẫu, weights ImageNet, checkpoint đã tinh chỉnh, ảnh người dùng tải lên, database backup hoặc các tệp kết quả đánh giá. Vì vậy, bản source-only chưa thể chạy suy luận cho đến khi chủ sở hữu cung cấp riêng artifact đúng phiên bản và có quyền sử dụng. Không lấy artifact từ cache cá nhân hoặc nguồn ngoài để thay thế.

Citation không đồng nghĩa với giấy phép sử dụng hoặc phân phối dataset. Quyền đối với dataset, ảnh, pretrained weights, checkpoint, biểu đồ và inference cần được xác nhận riêng. `THIRD_PARTY_NOTICES.md` và `SBOM.spdx.json` ghi rõ các mục đã có bằng chứng và các mục còn `NOASSERTION`; không suy diễn quyền từ trạng thái repository Private.

Repository hiện không cấp giấy phép mới cho mã nguồn hay tài nguyên bên thứ ba. Các biểu đồ đánh giá cũ vẫn xuất hiện trong lịch sử Git. Quyền của chúng chưa được xác nhận; quyền truy cập repository cũng cho phép xem lịch sử đó. Cần giải quyết quyền hoặc có quyết định xử lý history riêng trước khi mời người xem mới.

## Tài liệu

- [Hướng dẫn cài đặt cục bộ](SETUP_GUIDE.md)
- [Đặc tả mô hình](AI_MODEL_SPEC.md) và [model card](MODEL_CARD.md)
- [Citation dataset](DATASET_CITATION.md)
- [Thông báo bên thứ ba](THIRD_PARTY_NOTICES.md) và [SBOM](SBOM.spdx.json)
- [Từ điển cơ sở dữ liệu](DATABASE_DICTIONARY.md) và [hướng dẫn gói SQL](database/README.md)
- Các đặc tả kiến trúc, use case, sequence và acceptance report được lưu trong repository.

## Trạng thái repository

Repository được giữ ở chế độ **Private** để phục vụ bàn giao học tập. Mã nguồn này không phải bản phát hành công khai. Không đưa dữ liệu cá nhân, credentials, dataset, model artifact hoặc tài nguyên chưa xác nhận quyền vào commit.
