# Đặc tả Class Diagram — MALARIA VISION AI

## Quy ước

Ứng dụng dùng FastAPI và các module repository/service trực tiếp; không có ORM entity classes cho các hàng SQL. Vì vậy sơ đồ nên có hai phần: (1) các lớp Python thực sự tồn tại và (2) mô hình miền khái niệm ánh xạ tới bảng SQL. Không trình bày mô hình miền như các lớp đã được cài đặt. `dbo.sysdiagrams` là metadata hỗ trợ SSMS và không thuộc sơ đồ miền.

## Gói ứng dụng

```text
frontend React → backend FastAPI routers → services / repositories → pyodbc → SQL Server
                                                        ├→ MobileNetV2 + Grad-CAM
                                                        └→ Gemini provider (allowlisted education only)
```

Frontend API modules là client, không phải server-side domain classes. Backend routers thực hiện HTTP/auth; repositories chạy parameterized SQL; services xử lý nghiệp vụ và gọi repository/model. SQL entities dưới đây là conceptual records được serialize/SQL mapping, không phải ORM.

## Lớp thực tế đáng chú ý

| Lớp / cấu trúc | Module | Trách nhiệm |
|---|---|---|
| FastAPI `app` | `backend/main.py` | Middleware, lifespan, include routers, health/readiness. |
| `RollingLimit` | `backend/rate_limits.py` | Bộ đếm cửa sổ trượt trong bộ nhớ cho giới hạn request. |
| `RequestBodyLimit` | `backend/request_limits.py` | ASGI middleware giới hạn kích thước body. |
| Pydantic request/response models | `backend/schemas.py` và router modules | Kiểm tra payload và định dạng response; DTO riêng theo endpoint. |
| `Notice` | `backend/notifications.py` | Dữ liệu thông báo được tạo/đọc qua SQL repository. |
| Lỗi miền | `backend/errors.py` | Kiểu lỗi dùng chung để ánh xạ lỗi service sang HTTP. |
| Model object | `backend/model_loader.py` | Tải và giữ MobileNetV2 đã huấn luyện; không phải domain entity. |

Không vẽ các lớp controller/service/ORM nếu không có trong source. Có thể dùng package boxes để thể hiện router, service, repository theo module.

## Mô hình miền khái niệm cho sơ đồ

Sơ đồ vật lý theo [từ điển dữ liệu](DATABASE_DICTIONARY.md) gồm `AIModels`, `AnalysisHistory`, `AnalysisShares`, `AuditLogs`, `AuthSessions`, `ChatMessages`, `ChatSessions`, `ConsultationMessages`, `DoctorProfiles`, `GradCAMResults`, `ModelEvaluations`, `Notifications`, `Patients`, `ReviewRequests`, `ReviewResponses`, `Users`. Bảng `Patients` chỉ lưu dữ liệu cũ.

Các trường và SQL type/nullability/PK/unique/FK phải lấy từ Database Dictionary; không tự đặt tên hoặc kiểu. Các thuộc tính nhạy cảm (password hash, reset/session tokens, ảnh/path, định danh cá nhân) đánh dấu `{sensitive}` hoặc bỏ khỏi hình tổng quan; không đưa dữ liệu thật vào tài liệu.

## Liên kết và số lượng

Vẽ quan hệ theo các FK chính xác trong Database Dictionary. Mỗi FK là quan hệ tham chiếu; phía con 0..* trừ khi source key có unique constraint, khi đó tối đa 1. FK nullable tạo phía tham chiếu 0..1, bắt buộc là 1. Lưu ý các quan hệ nghiệp vụ không được đảm bảo bằng FK phải thể hiện bằng dependency/note, không giả làm FK.

- `Users` là principal cho tài khoản, hồ sơ, hành động kiểm toán và dữ liệu thuộc sở hữu; quyền truy cập còn phụ thuộc role/status/ownership trong service, không chỉ cấu trúc SQL.
- `AnalysisHistory` có thể liên kết với chia sẻ và yêu cầu tư vấn; Patient snapshot trong AnalysisHistory là metadata legacy, nullable và không được tạo cho phân tích mới, không phải live association.
- `ReviewRequests` liên kết participant User/Doctor; messages là các bản ghi con. Doctor chỉ được xem nội dung theo trạng thái chia sẻ và xử lý request.
- `Notifications`, `AuditLogs`, `ModelEvaluations` được thêm như dữ liệu lịch sử; xóa/retention tùy từng workflow.
- Liên kết với checkpoint, chart files và ảnh là tài nguyên filesystem, không phải SQL class/table.

## Thao tác miền (ghi chú, không phải method của ORM class)

Đặt method notes trên package/service tương ứng: `register/login/logout`; `view/update own account name; change password`; `analyze image`, `create Grad-CAM`, `list/detail history`; `request/revoke review`, `reply/send/read message`; `verify/reject/revoke doctor`; `statistics/export PDF/XLSX`; `read model info/evaluation`; `ask educational Gemini question`. Chi tiết tuyến và quyền nằm trong [USE_CASE_SPEC.md](USE_CASE_SPEC.md).

## Loại trừ

Không thêm `sysdiagrams` vào 16 entity nghiệp vụ; không thêm ORM entities không tồn tại; không đặt ảnh hoặc thông tin bệnh nhân thật lên sơ đồ. Sơ đồ trong tài liệu này là đặc tả để vẽ StarUML, chưa phải file `.mdj`/UML đã được dựng hay xác thực bằng StarUML.
