# SETUP_GUIDE — Hướng dẫn cài đặt MALARIA VISION AI trên Windows

Tài liệu này hướng dẫn cài đặt hệ thống từ mã nguồn để chạy trên máy mới.

## 1. Yêu cầu

- Windows 10/11.
- Python 3.11.
- Node.js 20 hoặc mới hơn và npm.
- Microsoft SQL Server/SQL Server Express.
- Microsoft ODBC Driver 17 for SQL Server.
- Gemini API key nếu sử dụng trợ lý AI.

## 2. Giải nén dự án

Đặt dự án tại thư mục không chứa ký tự hoặc quyền truy cập đặc biệt, ví dụ:

```powershell
cd C:\Projects
cd MALARIA_AI
```

## 3. Cài đặt SQL Server

1. Mở SQL Server Configuration Manager và xác nhận instance đang chạy.
2. Mở SQL Server Management Studio hoặc `sqlcmd`.
3. Chạy `database/schema.sql` bằng quyền có thể tạo database.
4. Script tạo `MalariaAI_DB` nếu database chưa tồn tại.
5. Script không thêm tài khoản, bệnh nhân hoặc PasswordHash thật.

Lệnh kiểm tra bằng SQL:

```sql
USE MalariaAI_DB;
SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE' AND TABLE_SCHEMA = 'dbo'
ORDER BY TABLE_NAME;
```

Danh sách mong đợi:

- AIModels
- AnalysisHistory
- AuditLogs
- ChatMessages
- ChatSessions
- GradCAMResults
- ModelEvaluations
- Patients
- Users

## 4. Cấu hình backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Mở `backend/.env` và điền giá trị riêng:

```dotenv
DB_SERVER=<SQL_SERVER_INSTANCE>
DB_NAME=MalariaAI_DB
DB_USER=<SQL_USER>
DB_PASSWORD=<SQL_PASSWORD>
JWT_SECRET_KEY=<RANDOM_STRING_32_CHARS_MINIMUM>
GEMINI_API_KEY=<GEMINI_API_KEY_OR_EMPTY>
GEMINI_MODEL=gemini-2.5-flash
```

Không commit `.env`, không dùng mật khẩu thật trong tài liệu và không chia sẻ JWT secret.

Lưu ý: `JWT_SECRET_KEY` cần ít nhất 32 ký tự.

## 5. Cài đặt checkpoint MobileNetV2

Checkpoint được phép phân phối phải được đặt tại:

```text
ai_training/models/malaria_mobilenetv2.keras
```

Repository không chứa checkpoint mặc định trong bước public-readiness này. Nhận checkpoint đã được cấp phép từ người nộp đồ án hoặc kênh phát hành riêng và xác nhận checksum trước khi chạy backend. Giữ nguyên tên file và thư mục, không huấn luyện lại nếu chỉ chạy ứng dụng.

MobileNetV2 pretrained base weights có nguồn Apache 2.0 trong TensorFlow Models, nhưng checkpoint huấn luyện riêng cần xác nhận quyền phân phối riêng. Không commit checkpoint nếu quyền chưa được xác minh.

Không cần tải toàn bộ dataset để chạy backend. Dataset chỉ cần khi huấn luyện hoặc đánh giá lại và không được upload vào Git.

## 6. Cấu hình Gemini

- Tạo Gemini API key trong tài khoản Google AI hợp lệ.
- Đặt key vào `GEMINI_API_KEY` trong `backend/.env`.
- Không đưa key vào frontend hoặc commit.
- Nếu không dùng Gemini, để trống `GEMINI_API_KEY`; chức năng chat sẽ báo chưa cấu hình.

## 7. Cài đặt và build frontend

```powershell
cd frontend
npm install
npm run build
```

FastAPI tìm build React tại `frontend/dist` và phục vụ trực tiếp khi thư mục này tồn tại.

Nếu chỉ phát triển giao diện:

```powershell
npm run dev
```

Vite mặc định dùng cổng 5173 trong cấu hình dự án.

## 8. Chạy backend

Từ thư mục backend:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Truy cập:

- Giao diện: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`
- Database: `http://127.0.0.1:8000/api/test-db`

Chỉ chạy một tiến trình backend trên cổng 8000.

## 9. Tạo tài khoản đầu tiên và Admin

1. Mở website và đăng ký tài khoản.
2. Tài khoản mới mặc định là `User`.
3. Chỉ quản trị viên được cấp quyền Admin trong môi trường nội bộ.
4. Không ghi mật khẩu Admin hoặc PasswordHash trong tài liệu.
5. Không tự khóa tài khoản Admin đang đăng nhập.

## 10. Kiểm tra model

Sau backend khởi động:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/health
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/test-db
```

Model endpoint cần JWT:

```text
GET /api/ai/model-info
Authorization: Bearer <JWT>
```

Mô hình tải cache một lần trong bộ nhớ backend. Không huấn luyện lại khi chạy ứng dụng.

## 11. Kiểm tra build frontend

```powershell
cd frontend
npm run build
```

Kết quả build phải nằm trong `frontend/dist` và không có lỗi compiler.

## 12. Tải dataset nguồn chính thức

Dataset không bắt buộc để chạy ứng dụng đã đóng gói. Khi huấn luyện hoặc đánh giá lại:

```powershell
cd ai_training
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python prepare_dataset.py
```

Sử dụng TensorFlow Datasets NIH Malaria nguồn chính thức. Không tải dataset bệnh nhân thật vào hệ thống GitHub.

## 13. Xử lý lỗi thường gặp

### Thiếu biến môi trường

Lỗi: `Thieu cau hinh SQL Server trong .env` hoặc `JWT_SECRET_KEY phai co it nhat 32 ky tu`.

Khắc phục: tạo `backend/.env` từ `.env.example` và điền đủ giá trị.

### Không kết nối SQL Server

- Kiểm tra instance và trạng thái SQL Server service.
- Kiểm tra firewall cục bộ.
- Kiểm tra ODBC Driver 17.
- Kiểm tra `DB_SERVER`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`.
- Chạy `database/schema.sql` trước.

### Không tìm thấy checkpoint

Kiểm tra file:

```text
ai_training/models/malaria_mobilenetv2.keras
```

Không đổi tên hoặc chỉnh sửa nội dung checkpoint khi đóng gói.

### Port 8000 đã được sử dụng

Kiểm tra listener:

```powershell
Get-NetTCPConnection -State Listen -LocalPort 8000
```

Dừng backend trùng và chỉ chạy một instance.

### Gemini báo lỗi

- Kiểm tra `GEMINI_API_KEY`.
- Kiểm tra `GEMINI_MODEL` có hỗ trợ `generateContent`.
- Kiểm tra quota/rate limit và kết nối mạng.
- Không đưa API key vào mã nguồn.

### Build React lỗi bundle

Chạy lại:

```powershell
cd frontend
npm install
npm run build
```

Không chỉ tăng giới hạn cảnh báo chunk nếu lỗi thực tế từ dependency hoặc import trùng.

## 14. Tuyên bố sử dụng

MALARIA VISION AI là công cụ hỗ trợ nghiên cứu và giáo dục. Không thay thế xét nghiệm, chẩn đoán y khoa hoặc quyết định điều trị.
