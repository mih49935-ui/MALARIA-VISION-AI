# MALARIA VISION AI

## Hệ thống hỗ trợ phát hiện ký sinh trùng sốt rét qua ảnh tế bào máu bằng trí tuệ nhân tạo

MALARIA VISION AI là đồ án toàn diện kết hợp React, FastAPI, SQL Server, MobileNetV2, Grad-CAM và Gemini AI. Hệ thống hỗ trợ tải ảnh tế bào máu đơn lẻ, lưu kết quả phân tích, quản lý hồ sơ bệnh nhân, xem lịch sử, thống kê, xuất báo cáo và trợ lý AI giáo dục.

> Hệ thống chỉ phục vụ nghiên cứu và hỗ trợ kỹ thuật. Không thay thế xét nghiệm, chẩn đoán hoặc tư vấn y khoa. Kết quả phải được chuyên gia y tế xác nhận.

## Mục tiêu nghiên cứu

- Xây dựng ứng dụng phân tích ảnh tế bào máu đơn lẻ bằng mô hình nhị phân MobileNetV2.
- Phân biệt hai nhãn `Parasitized` và `Uninfected` theo cấu hình đầu ra của mô hình.
- Cung cấp Grad-CAM để quan sát vùng ảnh có ảnh hưởng đến dự đoán.
- Lưu trữ và thống kê kết quả theo từng tài khoản người dùng.
- Cung cấp giao diện học tập, trợ lý Gemini AI và khu vực quản trị an toàn.

## Công nghệ

| Thành phần | Công nghệ |
|---|---|
| Frontend | React 19, Vite 8, Recharts, Lucide React |
| Backend | Python FastAPI, Uvicorn, Pydantic |
| Cơ sở dữ liệu | Microsoft SQL Server 2022, pyodbc |
| AI | TensorFlow, MobileNetV2, Grad-CAM |
| Trợ lý AI | Google Gemini API thông qua google-genai |
| Báo cáo | OpenPyXL, CSV, ReportLab/PDF theo cấu hình backend |

## Kiến trúc tổng quát

```text
React/Vite
    ↓ HTTP/JSON, JWT
FastAPI
    ├── SQL Server — tài khoản, bệnh nhân, lịch sử, chat, audit
    ├── MobileNetV2 .keras — suy luận ảnh 224×224 RGB
    ├── Grad-CAM — tạo heatmap và overlay
    └── Gemini API — trợ lý giáo dục
```

## Chức năng người dùng

- Đăng ký, đăng nhập, đăng xuất, đổi mật khẩu.
- Tổng quan hệ thống và trạng thái dịch vụ.
- Phân tích ảnh tế bào máu bằng MobileNetV2.
- Quản lý hồ sơ bệnh nhân, tìm kiếm và lưu trữ hồ sơ.
- Lịch sử phân tích, chi tiết kết quả, lọc, phân trang và tìm kiếm.
- Grad-CAM, heatmap và overlay.
- Xuất PDF, Excel và CSV.
- Thống kê theo ngày/tháng/năm và xuất báo cáo thống kê.
- Trợ lý Gemini AI.
- Cài đặt tài khoản, giao diện sáng/tối và kiểm tra hệ thống.
- Trang đánh giá mô hình AI.

## Chức năng quản trị

- Tổng quan quản trị.
- Quản lý tài khoản, tìm kiếm, lọc và phân trang.
- Khóa/mở khóa tài khoản.
- Phân quyền Admin/User.
- Nhật ký hoạt động.
- Trang bảo mật.
- Bảo vệ không cho tự khóa, tự hạ quyền và khóa/hạ quyền Admin cuối cùng.

## Cấu trúc thư mục

```text
MALARIA_AI/
├── frontend/                 # React + Vite
│   ├── src/                  # Trang và component
│   └── package.json
├── backend/                  # FastAPI
│   ├── main.py
│   ├── auth.py
│   ├── admin.py
│   ├── ai_inference.py
│   ├── gradcam.py
│   └── requirements.txt
├── ai_training/              # Script huấn luyện/evaluation
│   ├── models/               # checkpoint MobileNetV2
│   ├── outputs/              # metric và biểu đồ đánh giá
│   └── label_config.json
├── database/
│   └── schema.sql            # schema sạch để tạo database mới
├── backups/                  # backup SQL Server riêng, không đưa lên Git
├── README.md
├── SETUP_GUIDE.md
└── TEST_REPORT.md
```

## Yêu cầu môi trường

- Windows 10/11 hoặc môi trường tương thích.
- Python 3.11 khuyến nghị.
- Node.js 20+ và npm.
- Microsoft SQL Server 2022 hoặc SQL Server Express.
- ODBC Driver 17 for SQL Server.
- Kết nối Gemini API nếu sử dụng trợ lý AI.
- Kích thước checkpoint MobileNetV2: khoảng 9.20 MiB.

## Cài đặt nhanh

### 1. Backend

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Điền giá trị cấu hình trong `backend/.env` nhưng không commit file này.

### 2. SQL Server

Mở SQL Server Management Studio hoặc sqlcmd, sau đó chạy:

```sql
-- Thay đổi tên database trong script nếu máy người chấm dùng tên khác.
USE master;
GO
```

Chạy file `database/schema.sql`. Script tạo `MalariaAI_DB` nếu chưa tồn tại và không chứa dữ liệu thật.

### 3. Frontend

```powershell
cd frontend
npm install
npm run build
```

Build tạo thư mục `frontend/dist` để FastAPI phục vụ.

### 4. Chạy hệ thống

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Truy cập:

- Website: `http://127.0.0.1:8000`
- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`

## Cấu hình SQL Server

Trong `backend/.env`:

```dotenv
DB_SERVER=localhost\SQLEXPRESS
DB_NAME=MalariaAI_DB
DB_USER=<tài-khoản-sql-của-bạn>
DB_PASSWORD=<mật-khẩu-sql-của-bạn>
JWT_SECRET_KEY=<chuỗi-ngẫu-nhiên-tối-thiểu-32-ký-tự>
GEMINI_API_KEY=<gemini-api-key-nếu-sử-dụng>
GEMINI_MODEL=gemini-2.5-flash
```

Không commit file `.env` hoặc bất kỳ giá trị bí mật nào.

## Tạo tài khoản Admin an toàn

1. Đăng ký tài khoản mới bằng giao diện.
2. Chỉ quản trị viên hiện có được cấp quyền trong môi trường được kiểm soát.
3. Không chia sẻ tài khoản Admin thật.
4. Không đặt mật khẩu Admin trong tài liệu hoặc mã nguồn.
5. Dùng script quản trị nội bộ hoặc SQL riêng với tài khoản có quyền phù hợp sau khi xác minh người dùng.

## MobileNetV2

Kích thước đầu vào: `224×224×3`.
Nhãn: `Parasitized` và `Uninfected`.
Ngưỡng sigmoid: `0.5`.
Tiền xử lý: resize `224×224`, chuyển RGB và gọi `tf.keras.applications.mobilenet_v2.preprocess_input` đúng một lần.

Kết quả đánh giá hiện có lấy từ tập test độc lập:

| Metric | Giá trị |
|---|---:|
| Test accuracy | 92.7207% |
| Parasitized precision | 95.3854% |
| Parasitized recall | 89.5177% |
| Parasitized F1 | 92.3585% |
| Test loss | 0.006137 |
| Số ảnh test | 4,135 |

Confusion matrix dùng nhãn `Parasitized`, `Uninfected`, hàng là nhãn thực tế:

```text
[[1819, 213],
 [ 88, 2015]]
```

Giá trị trên là metric nghiên cứu hiện có, không phải bằng chứng chẩn đoán lâm sàng.

## Phân phối checkpoint và dataset

Checkpoint chính: `ai_training/models/malaria_mobilenetv2.keras`, khoảng 9.20 MiB.

Checkpoint huấn luyện riêng tạm thời không được phân phối trong repository này vì quyền phân phối không được xác nhận đầy đủ. MobileNetV2 pretrained base weights có nguồn Apache 2.0 trong TensorFlow Models, nhưng checkpoint tích hợp trọng số sau huấn luyện và dữ liệu nguồn cần xác nhận riêng trước khi công khai. Nhận checkpoint đã được cấp phép từ người nộp hoặc GitHub Release riêng chỉ sau khi xác nhận quyền.

Không đưa toàn bộ dataset hoặc thư mục `ai_training/tfds_data` lên GitHub. Dataset Kaggle hiện ghi license là Unknown, vì vậy không upload dataset. Có thể tải bộ dữ liệu từ nguồn NIH/TensorFlow chính thức sau khi xem điều khoản nguồn; script `ai_training/prepare_dataset.py` hỗ trợ quy trình huấn luyện nội bộ.

Không huấn luyện lại hoặc thay đổi trọng số checkpoint trước nộp.

## Hạn chế

- Kết quả chỉ dự kiến cho một tế bào máu đơn lẻ; không dùng ảnh tiêu bản nhiều tế bào để suy đoán chẩn đoán.
- Cần xác nhận Gemini API khi mạng hoặc quota không khả dụng.
- JWT revoke hiện ở bộ nhớ tiến trình và cần cơ chế tập trung cho triển khai nhiều instance.
- GitHub không phù hợp lưu database backup, ảnh bệnh nhân hoặc dữ liệu tập luyện đầy đủ.

## Tuyên bố sử dụng

MALARIA VISION AI là công cụ hỗ trợ nghiên cứu và giáo dục. Không thay thế xét nghiệm, chẩn đoán, kê đơn hoặc quyết định điều trị y khoa.
