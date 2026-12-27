# SETUP_GUIDE — Hướng dẫn cài đặt MALARIA VISION AI trên Windows

Tài liệu này dành cho bản cài mới trên Windows. Xem [README](README.md) để phân biệt cấu hình bản cài mới với DB chính đã được cấp bí mật Windows. Không chạy lại cài đặt trên DB chính. Bắt đầu mỗi nhóm lệnh từ thư mục gốc, trừ khi có ghi chú khác.

## 0. Cài đặt nhanh tự động (khuyến nghị cho người chấm bài)

Dự án đã bổ sung 3 script PowerShell/Python để tự động tạo môi trường ảo Python, build Frontend, khởi tạo database riêng `MalariaAI_Package` (từ chối chạy trên `MalariaAI_DB` và `MalariaAI_DB_DEMO`), sinh bí mật cục bộ vào `backend/.env` và nạp dữ liệu mẫu tổng hợp:

```powershell
# Bước 1: Cài đặt Python venv, build frontend, tạo database MalariaAI_Package và backend/.env
.\scripts\setup_local.ps1

# Bước 2 (tùy chọn): Tạo dữ liệu mẫu 3 vai trò (Admin / User / Doctor) với mật khẩu ngẫu nhiên
.\backend\.venv\Scripts\python.exe .\scripts\seed_sample_data.py --generate-passwords

# Bước 3: Khởi chạy website tại http://127.0.0.1:8000
.\scripts\start_local.ps1
```

Nếu muốn cài đặt thủ công từng thành phần hoặc kiểm tra chi tiết, thực hiện theo các mục 1–14 bên dưới.

## 1. Yêu cầu

- Windows 10/11.
- Python 3.11.
- Node.js 20.x từ 20.19.0 hoặc từ 22.12.0 trở lên, kèm npm.
- Microsoft SQL Server/SQL Server Express.
- Microsoft ODBC Driver 17 for SQL Server.
- Gemini API key nếu sử dụng trợ lý AI.

## 2. Nhận mã nguồn

Yêu cầu chủ dự án cấp quyền đọc repository hoặc cung cấp gói mã đã được duyệt. Sau khi tải/giải nén, mở PowerShell tại thư mục chứa `backend`, `frontend` và `database`. Không sao chép `.env`, backup SQL, thư mục uploads, tài khoản hoặc tệp DPAPI từ máy khác. Không dùng database chính của người giao đồ án.

## 3. Cài đặt SQL Server

1. Mở SQL Server Configuration Manager và xác nhận instance đang chạy.
2. Mở SQL Server Management Studio hoặc `sqlcmd`.
3. Với bản cài mới, chạy `database/init_local.sql` trong master rồi kết nối đến `MalariaAI_Package`.
4. Chạy `database/schema.sql` trên database trống.
5. Cấp danh tính riêng và chạy `database/runtime.sql` theo [hướng dẫn gói SQL](database/README.md).

Lệnh kiểm tra bằng SQL:

```sql
USE MalariaAI_Package;
SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;
```

Danh sách mong đợi:

- AIModels
- AnalysisHistory
- AnalysisShares
- AuditLogs
- AuthSessions
- ChatMessages
- ChatSessions
- ConsultationMessages
- DoctorProfiles
- GradCAMResults
- ModelEvaluations
- Notifications
- dbo.Patients (legacy schema/data; không có API quản lý đang hoạt động)
- PasswordResetTokens
- ReviewRequests
- ReviewResponses
- Users

## 4. Cấu hình backend

```powershell
if (-not (Test-Path .\backend\.venv\Scripts\python.exe)) {
    py -3.11 -m venv .\backend\.venv
}
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
if (-not (Test-Path .\backend\.env)) {
    Copy-Item -LiteralPath .\backend\.env.example -Destination .\backend\.env
}
```

Mở `backend/.env` và điền giá trị riêng:

```dotenv
APP_ENV=local
DB_SERVER=localhost
DB_NAME=MalariaAI_Package
DB_USER=malaria_package_login
DB_PASSWORD=
JWT_SECRET_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-3.5-flash-lite
PASSWORD_RESET_EMAIL_MODE=
PASSWORD_RESET_HMAC_KEY=
SMTP_HOST=
SMTP_PORT=587
SMTP_FROM=
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_STARTTLS=true
SMTP_USE_SSL=false
```

Không commit `.env`, không dùng mật khẩu thật trong tài liệu và không chia sẻ JWT secret, HMAC key hoặc SMTP App Password.

> **Lưu ý về cấu hình Quên mật khẩu (SMTP):** Nếu để trống `PASSWORD_RESET_EMAIL_MODE` / `SMTP_HOST` / `SMTP_FROM`, các endpoint `/api/auth/password-reset/request` và `/resend` từ chối an toàn (HTTP `503`) và không in OTP ra console. Khi muốn bật Gmail SMTP thật, đặt `PASSWORD_RESET_EMAIL_MODE=smtp`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_STARTTLS=true`, `SMTP_USE_SSL=false` kèm địa chỉ email và App Password. Chức năng gửi Gmail SMTP thật chưa được kiểm thử trực tuyến trong đợt bàn giao này (chỉ kiểm thử mock + DB/API fixture trên `MalariaAI_DB_DEMO`).

`DB_USER` là SQL login; user trong database được ánh xạ tên `malaria_backend_runtime` theo `database/README.md`. Điền mật khẩu login SQL riêng của bản cài và khóa JWT ngẫu nhiên tối thiểu 32 ký tự trước khi chạy. Giá trị trống chỉ là chỗ điền trong mẫu. Không có tài khoản demo hoặc Admin mặc định. User/Doctor có thể đăng ký từ giao diện; tài khoản Admin phải được cấp theo quy trình quản trị có xác minh chủ sở hữu, không dùng thông tin đăng nhập của chủ dự án.

## 5. Cài đặt checkpoint MobileNetV2

Checkpoint được phép phân phối phải được đặt tại:

```text
ai_training/models/malaria_mobilenetv2.keras
```

Gói mã nguồn source-only không kèm checkpoint. Nhận checkpoint đã được cấp phép từ chủ dự án hoặc kênh phát hành riêng và xác nhận checksum trước khi chạy backend. Giữ nguyên tên file và thư mục, không huấn luyện lại nếu chỉ chạy ứng dụng.

Quyền phân phối checkpoint tham chiếu hiện chưa xác minh. Không coi file local hoặc checksum là quyền cấp phát; nếu chưa có checkpoint được cấp phép, có thể kiểm tra đăng nhập/điều hướng nhưng tính năng MobileNetV2 và Grad-CAM vẫn **BLOCKED**. Không copy checkpoint vào Git, ZIP hoặc image cloud khi chưa có xác nhận bằng văn bản.

Startup cần `ai_training/outputs/mobilenetv2_test_report.json`; trang đánh giá cần `mobilenetv2_deep_evaluation.json` và sáu tệp trong `model_evaluation_charts/`. Các tệp này không thuộc dependency cài bằng pip/npm. Chỉ nhận chúng trong bộ artifact được cấp phép và kèm manifest SHA-256. Đối chiếu phiên bản và SHA-256 trong [model card](MODEL_CARD.md); xem thêm [hồ sơ quyền tài nguyên](DATASET_MODEL_LICENSE_REPORT.md). Quyền sử dụng trọng số nền, triển khai checkpoint và phân phối biểu đồ cần được xác minh riêng.

Không cần tải toàn bộ dataset để chạy backend. Dataset chỉ cần khi huấn luyện hoặc đánh giá lại và không được upload vào Git.

## 6. Cấu hình Gemini

- Để trống khóa theo mặc định. Chỉ bật sau khi rà soát điều khoản, quyền sử dụng và chi phí.
- Đặt key vào `GEMINI_API_KEY` trong `backend/.env`.
- Không đưa key vào frontend hoặc commit.
- Khi không cấu hình khóa, chức năng chat sẽ báo chưa cấu hình.

## 7. Cài đặt và build frontend

```powershell
Push-Location .\frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw "Frontend installation failed" }
    npm.cmd run build
} finally { Pop-Location }
```

FastAPI tìm build React tại `frontend/dist` và phục vụ trực tiếp khi thư mục này tồn tại.

Nếu chỉ phát triển giao diện, sau khi cài phụ thuộc có thể bỏ qua build và dùng Vite.

```powershell
Push-Location .\frontend
try {
    npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
} finally { Pop-Location }
```

Vite mặc định dùng cổng 5173 trong cấu hình dự án.

> **Không chạy trên DB chính.** Chỉ tiếp tục khi đã xác nhận catalog thử nghiệm, SQL Server và login riêng đúng với bản cài mới.
## 8. Chạy backend

Kiểm tra đúng DB thử theo [README](README.md) trước khi chạy. Startup không đăng ký mô hình. Phân tích có thể ghi AIModels và AnalysisHistory. Từ thư mục gốc, mở một terminal riêng.

```powershell
Push-Location .\backend
try {
    .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
} finally { Pop-Location }
```

Truy cập:

- Giao diện: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`
- Kiểm tra SQL trong Cài đặt sau khi đăng nhập. API `/api/test-db` yêu cầu JWT.

Chỉ chạy một tiến trình backend trên cổng 8000. Giữ terminal mở; dừng bằng `Ctrl+C`. Nếu cổng đã dùng, xác định PID/chủ tiến trình trước; không dừng tiến trình không rõ nguồn gốc. Đổi cổng cần cập nhật đồng bộ API URL, CORS và Vite.

## 9. Tạo tài khoản đầu tiên và Admin

1. Mở website và đăng ký tài khoản.
2. Có thể đăng ký User hoặc Doctor. Doctor tự đăng ký mang cờ mô phỏng và chưa đủ quyền chuyên môn trên bản chính.
3. Chỉ quản trị viên được cấp quyền Admin trong môi trường nội bộ.
4. Không ghi mật khẩu Admin hoặc PasswordHash trong tài liệu.
5. Không tự khóa tài khoản Admin đang đăng nhập.

## 10. Kiểm tra model

Sau backend khởi động:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/health
```

Health xác nhận Backend phản hồi. Kiểm tra `/api/ai/status` và `/api/ai/model-info` bằng phiên hợp lệ trong môi trường thử. Không dán JWT vào dòng lệnh.

Mô hình tải cache một lần trong bộ nhớ backend. Không huấn luyện lại khi chạy ứng dụng.

## 11. Kiểm tra build frontend

```powershell
Test-Path -LiteralPath .\frontend\dist\index.html
```

Kết quả build phải nằm trong `frontend/dist` và không có lỗi compiler.

## 12. Dữ liệu nghiên cứu

Không tải dataset hoặc huấn luyện lại khi cài website. Tham khảo nguồn TFDS và NLM trong [báo cáo giấy phép](DATASET_MODEL_LICENSE_REPORT.md). Chỉ dùng dữ liệu tổng hợp được phép khi thử hệ thống.

## 13. Xử lý lỗi thường gặp

### Thiếu biến môi trường

Lỗi: `Thieu cau hinh SQL Server trong .env` hoặc `JWT_SECRET_KEY phai co it nhat 32 ky tu`.

Khắc phục: tạo `backend/.env` từ `.env.example` và điền đủ giá trị.

### Không kết nối SQL Server

- Kiểm tra instance và trạng thái SQL Server service.
- Kiểm tra firewall cục bộ.
- Kiểm tra ODBC Driver 17.
- Kiểm tra `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
- Đối chiếu DB đích, user và role theo mục 3. Không chạy schema trên DB chính để xử lý lỗi kết nối.

### Không tìm thấy checkpoint

Kiểm tra file:

```text
ai_training/models/malaria_mobilenetv2.keras
```

Không đổi tên hoặc chỉnh sửa nội dung checkpoint khi đóng gói.

Kiểm tra hash theo README và xác minh chủ dự án đã cung cấp quyền sử dụng. Nếu chỉ thiếu artifact, dừng ở các chức năng không cần mô hình; không tải dataset hoặc huấn luyện lại để thay thế.

### Thiếu uvicorn hoặc package Backend

Từ thư mục gốc chạy `backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt`, sau đó `pip check`. Khởi động Uvicorn bằng đúng `backend\.venv\Scripts\python.exe -m uvicorn ...`; nếu vẫn thiếu package, xác nhận đang dùng đúng Python.

### Thiếu frontend/dist

Từ `frontend`, chạy `npm.cmd ci` rồi `npm.cmd run build`. Xác nhận `frontend/dist/index.html` tồn tại trước khi khởi động FastAPI. Trong chế độ phát triển, chạy Vite riêng theo mục 7.

### Port 8000 đã được sử dụng

Kiểm tra listener:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000
```

Xác định PID, executable và chủ sở hữu trước. Chỉ dừng tiến trình thuộc website phiên hiện tại; nếu không xác định được, giữ nguyên và dùng cổng khác sau khi cấu hình đồng bộ Backend, Vite, API URL và CORS. Dừng ứng dụng của mình an toàn bằng `Ctrl+C` ở mỗi terminal chạy Uvicorn/Vite.

### Gemini báo lỗi

- Kiểm tra `GEMINI_API_KEY`.
- Kiểm tra `GEMINI_MODEL` có hỗ trợ `generateContent`.
- Kiểm tra quota/rate limit và kết nối mạng.
- Không đưa API key vào mã nguồn.

### Build React lỗi bundle

Kiểm tra phiên bản Node, package-lock.json và thư mục làm việc. Chỉ thực hiện lại mục 7 trong bản cài mới khi đã xác định lỗi phụ thuộc.

Không chỉ tăng giới hạn cảnh báo chunk nếu lỗi thực tế từ dependency hoặc import trùng.

## 14. Tuyên bố sử dụng

MALARIA VISION AI là công cụ hỗ trợ nghiên cứu và giáo dục. Không thay thế xét nghiệm, chẩn đoán y khoa hoặc quyết định điều trị.
## Phạm vi bàn giao và quyền sử dụng

Gói mã nguồn không gồm dataset, ảnh tế bào mẫu, biểu đồ đánh giá, pretrained weights, checkpoint, ảnh tải lên, database backup, `.env` hoặc dữ liệu DPAPI. Không xóa các artifact gốc khỏi workspace; chỉ quản lý chúng ngoài gói bàn giao. Không lấy artifact từ cache cá nhân hoặc nguồn ngoài để thay thế.

Quyền sử dụng dataset, ảnh, pretrained weights, checkpoint, biểu đồ và inference cần được xác nhận riêng. Citation không cấp quyền phân phối. `THIRD_PARTY_NOTICES.md` và `SBOM.spdx.json` giữ nguyên trạng thái `NOASSERTION` ở những mục chưa đủ bằng chứng; repository không tự cấp giấy phép mới.

- **Phân biệt Database:**
  - `MalariaAI_DB` (chính): 16 bảng nghiệp vụ / 179 cột (`+ dbo.sysdiagrams`), sử dụng DPAPI (`backend/.env.sql-runtime.dpapi`), không chạy script cài đặt/migration từ workspace này.
  - `MalariaAI_DB_DEMO` (Demo cô lập): chạy qua `backend/demo_app.py` + `.demo/.env` (`malaria_demo_app`), đã có `dbo.PasswordResetTokens` (17 bảng / 188 cột).
  - `MalariaAI_Package` (bản cài mới): tạo mới từ `init_local.sql`, `schema.sql` (17 bảng / 188 cột) và `runtime.sql` (100 quyền cho `malaria_backend_role`).

Bản cài mới chỉ dùng database rỗng, tách biệt tên `MalariaAI_Package` theo hướng dẫn ở trên. Không chạy script cài đặt, schema, migration hoặc kiểm thử ghi dữ liệu trên `MalariaAI_DB`. Hướng dẫn này dành cho cài đặt cục bộ; không mô tả hay xác nhận một bản triển khai trực tuyến.
