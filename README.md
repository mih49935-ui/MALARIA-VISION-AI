# MALARIA VISION AI

Ứng dụng nghiên cứu phân loại **ảnh một tế bào máu** bằng MobileNetV2. Người dùng có thể xem dự đoán, đối chiếu với bản đồ nhiệt Grad-CAM, theo dõi lịch sử và chia sẻ kết quả với bác sĩ đủ điều kiện trong hệ thống.

> **Trạng thái ngày 14/12/2026** · Đã nghiệm thu gói SQL Server 21.3 và các luồng API trên máy cục bộ. **Chưa triển khai trực tuyến, chưa có đường link cho giảng viên.** Địa chỉ `127.0.0.1` chỉ truy cập được trên máy đang chạy ứng dụng. Môi trường DEMO thường trực đã được gỡ.

> **Phạm vi y tế** · Chỉ dùng để học tập và nghiên cứu. Nhãn của một ảnh không xác định tình trạng nhiễm bệnh của một người. Không dùng để chẩn đoán, kê đơn, điều trị hoặc thay thế xét nghiệm và đánh giá của chuyên gia.

[Chức năng](#chuc-nang) · [Kiến trúc](#kien-truc) · [Cài đặt](#cai-dat) · [Chạy ứng dụng](#khoi-chay) · [Kiểm thử](#kiem-thu) · [Triển khai](#trien-khai) · [Xử lý lỗi](#xu-ly-loi)

<a id="chuc-nang"></a>
## 1. Mục tiêu và cách sử dụng

Đồ án kết nối việc phân loại ảnh, giải thích kết quả và trao đổi chuyên môn trong một quy trình có phân quyền. Ảnh đầu vào cần chứa một tế bào riêng lẻ. Ứng dụng không tự tách tế bào trên toàn tiêu bản, đếm ký sinh trùng hay xác định mức độ bệnh.

| Vai trò | Quy trình trên giao diện |
|---|---|
| **User** | Đăng ký, chấp nhận điều khoản và đăng nhập. Mở **Phân tích ảnh tế bào máu**, chọn ảnh hợp lệ, xem **Kết quả phân tích** và Grad-CAM. Từ **Lịch sử phân tích**, lọc kết quả, mở chi tiết hoặc xuất báo cáo. Xem thống kê, đánh giá mô hình, thông báo và trợ lý AI. |
| **Doctor** | Điền hồ sơ chuyên môn khi đăng ký và theo dõi trạng thái xác minh. Khi đủ quyền, mở **Yêu cầu xem xét AI**, tiếp nhận hoặc từ chối, xem kết quả được chia sẻ, lưu nháp hoặc gửi nhận xét và trao đổi với người dùng. |
| **Admin** | Theo dõi tổng quan, quản lý người dùng, khóa hoặc mở tài khoản, thay đổi vai trò, xét duyệt hoặc thu hồi xác minh bác sĩ. Kiểm tra thông báo, nhật ký hệ thống và bảo mật. Có cơ chế bảo vệ tài khoản quản trị cuối cùng. |

**Chia sẻ kết quả.** User mở **Tìm bác sĩ**, chọn bác sĩ khả dụng và kết quả thuộc sở hữu của mình, xác nhận chia sẻ rồi theo dõi **Yêu cầu bác sĩ xem xét**. Sau khi yêu cầu được tiếp nhận, dùng **Hỏi đáp với bác sĩ** để trao đổi. Khi thu hồi chia sẻ, bác sĩ mất quyền đọc nội dung liên quan theo phạm vi đã kiểm thử.

**Điều kiện tài khoản.** Chỉ User và Doctor được tự đăng ký. Bản cài trống không có Admin mặc định. Người vận hành cần xác minh chủ tài khoản và tổ chức cấp quyền Admin đầu tiên bằng quy trình quản trị riêng. Không chia sẻ tài khoản hoặc thông tin đăng nhập quản trị.

- Doctor tự đăng ký ở chế độ local thông thường có `PENDING` và `IsDemo=0`. Admin xác minh hồ sơ trước khi mở quyền chuyên môn. Với tài khoản mô phỏng, duyệt hồ sơ không tự đổi cờ IsDemo.
- Sau bước 21.5.1A, User phân tích ảnh cho tài khoản đang đăng nhập; API mới chỉ nhận `file` và từ chối metadata hồ sơ (`422`). Bảng `Patients` cùng cột snapshot nullable được giữ nguyên để bảo toàn dữ liệu cũ; không có menu/route/API ứng dụng đang đăng ký để quản lý hồ sơ.
- Lịch sử và thống kê hỗ trợ xuất tệp theo từng màn hình. API có PDF phân tích, PDF thống kê, Excel và CSV. Chỉ dùng tài khoản thử và ảnh tổng hợp có quyền sử dụng khi trình diễn.

<a id="kien-truc"></a>
## 2. Kiến trúc và mã nguồn

```text
Trình duyệt · React / Vite
    │ HTTP cục bộ hoặc HTTPS khi triển khai · JSON, multipart, Bearer JWT
    ▼
FastAPI / Uvicorn
    ├── pyodbc → SQL Server · tài khoản, phiên, lịch sử, nhận xét, nhật ký
    ├── TensorFlow / Keras → MobileNetV2 → Grad-CAM
    ├── bộ nhớ tệp riêng → ảnh phân tích, heatmap, overlay
    ├── ReportLab / openpyxl → PDF, Excel
    └── google-genai → Gemini · tùy chọn, chỉ câu hỏi giáo dục định sẵn
```

Frontend dùng React 19, Vite 8, Recharts và Lucide React. Backend dùng Python, FastAPI, Pydantic, Pillow, NumPy, PyJWT và pwdlib với Argon2. Cấu hình phụ thuộc nằm trong [requirements.txt](backend/requirements.txt), [package.json](frontend/package.json) và [package-lock.json](frontend/package-lock.json).

```text
MALARIA_AI/
├── backend/
│   ├── main.py, db.py, auth.py, security.py
│   ├── ai_inference.py, gradcam.py, gradcam_service.py, ai_chat.py
│   ├── doctor.py, professional_reviews.py, messaging.py
│   ├── admin.py, admin_doctors.py, notifications.py, reports.py
│   ├── .env.example, requirements.txt
│   └── uploads/                  dữ liệu riêng do ứng dụng tạo
├── frontend/
│   ├── src/                      layouts, components, services
│   ├── vite.config.js
│   └── dist/                     bản dựng cục bộ nếu có
├── ai_training/
│   ├── models/                   checkpoint dùng để suy luận
│   ├── outputs/                  báo cáo JSON và biểu đồ
│   ├── label_config.json
│   └── tfds_data/                dữ liệu nghiên cứu, không cần để chạy web
├── database/                     script cài đặt và migration lịch sử
├── backups/                      bản lưu riêng, không đóng gói cùng web
└── SETUP_GUIDE.md
```

Đây là sơ đồ rút gọn của workspace. Thư mục sinh ra khi chạy, bí mật, ZIP, bản sao lưu và trọng số có thể không có trong bản lấy từ Git. Không dùng cả workspace làm thư mục web công khai.

<a id="cai-dat"></a>
## 3. Chuẩn bị cài đặt cục bộ

Hướng dẫn dùng **PowerShell trên Windows**. Bắt đầu mỗi khối lệnh tại thư mục gốc chứa `backend`, `frontend` và `database`, trừ khi có ghi chú khác. Các lệnh cài đặt, tạo DB và khởi động dành cho máy mới hoặc môi trường thử được phép ghi.

| Thành phần | Yêu cầu |
|---|---|
| Backend | Python 3.11 64-bit, pip và môi trường ảo riêng trong `backend/.venv` |
| Frontend | Node.js thỏa `20.x` từ `20.19.0` hoặc `>=22.12.0` theo Vite đang dùng, npm và tệp khóa phụ thuộc |
| SQL cục bộ | SQL Server 2022, ODBC Driver 17 for SQL Server, SSMS hoặc sqlcmd. Ví dụ dùng instance mặc định trên localhost, Windows Authentication cho người cài đặt và SQL Authentication cho ứng dụng. |
| Tệp | Quyền đọc checkpoint và JSON, quyền ghi riêng vào `backend/uploads`. Xuất PDF cần phông chữ hỗ trợ tiếng Việt. |
| Gemini | Tùy chọn. Không cần khóa Gemini để chạy phân tích ảnh hoặc Grad-CAM. |

```powershell
py -3.11 --version
node --version
npm.cmd --version
sqlcmd -?
```

### 3.1. Khởi tạo SQL Server từ gói 21.3

**Chọn đúng trường hợp trước khi chạy.**

- **Máy đã có `MalariaAI_DB`** — bỏ qua các lệnh cài mới. Giữ nguyên cấu hình, quyền và bí mật hiện có. Nếu chỉ cần kiểm tra, dùng phần [kiểm thử chỉ đọc](#kiem-thu).

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\MALARIA_VISION_AI_SQL_21.3.zip
```

Đối với **các khối SQL bên dưới**, đứng trong thư mục vừa giải nén hoặc thư mục `database`. Khi dùng instance có tên, thay `localhost` ở tất cả các lệnh và trong `DB_SERVER`. Không chạy nếu tên `MalariaAI_Package` đang thuộc hệ thống khác.

**Bước 1 và 2.** Dùng danh tính cài đặt được phép tạo DB. Script đầu chạy trong master, script sau kết nối thẳng đến DB đích.

```powershell
sqlcmd -S localhost -E -d master -b -f 65001 -i .\init_local.sql
if ($LASTEXITCODE -ne 0) { throw "init_local.sql failed" }
sqlcmd -S localhost -E -d MalariaAI_Package -b -f 65001 -i .\schema.sql
if ($LASTEXITCODE -ne 0) { throw "schema.sql failed" }
```

**Bước 3.** DBA tạo một SQL login chuyên dụng, ví dụ `malaria_package_login`, trong công cụ quản trị an toàn. Không cấp quyền quản trị hoặc quyền ở DB chính. Trong SSMS, kết nối trực tiếp đến `MalariaAI_Package` và ánh xạ login đó với user mà script phân quyền yêu cầu.

```sql
IF DB_NAME() <> N'MalariaAI_Package'
    THROW 51030, 'Unexpected database', 1;
IF USER_ID(N'malaria_backend_runtime') IS NULL
    CREATE USER [malaria_backend_runtime] FOR LOGIN [malaria_package_login];
```

Nếu user đã có, DBA phải xác nhận đúng ánh xạ trước khi cấp quyền. Trở lại PowerShell tại thư mục chứa script.

```powershell
sqlcmd -S localhost -E -d MalariaAI_Package -b -f 65001 -i .\runtime.sql
if ($LASTEXITCODE -ne 0) { throw "runtime.sql failed" }
```

**Bước 4, tùy chọn.** Sau khi chạy được ứng dụng và đăng ký tài khoản tổng hợp theo [hướng dẫn trong gói](database/README.md), có thể chạy `seed_demo.sql` trên DB cài thử. Script thêm hai hồ sơ giả và một thông báo, không tạo tài khoản, mật khẩu, ảnh hoặc dự đoán. Mặc định bỏ qua bước này. Không cần tạo lại môi trường DEMO đã gỡ.

| Chỉ tiêu nghiệm thu 21.3 | Kết quả |
|---|---:|
| Bảng | 16 |
| Cột | 179 |
| Khóa ngoại | 27 |
| Ràng buộc CHECK | 23 |
| Chỉ mục, gồm chỉ mục cho khóa | 50 |
| Giá trị mặc định | 39 |
| Quyền đối tượng và cột của role Backend | 94 |

Role `malaria_backend_role` có SELECT và INSERT trên 16 bảng, UPDATE trên 59 cột và DELETE trực tiếp trên 3 bảng. CONNECT của user được kiểm tra riêng. Bản cài mới dùng UTC cho `Users.CreatedAt`, `AIModels.CreatedAt` và `AnalysisHistory.AnalyzedAt`. Không áp dụng thay đổi này lên dữ liệu cũ.

### 3.2. Cài Backend và cấu hình an toàn

Trở về thư mục gốc. Chỉ tạo môi trường ảo trên máy mới. Nếu đã có môi trường làm việc, kiểm tra phiên bản trước khi quyết định cài lại phụ thuộc.

```powershell
if (-not (Test-Path .\backend\.venv\Scripts\python.exe)) {
    py -3.11 -m venv .\backend\.venv
}
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Backend installation failed" }
.\backend\.venv\Scripts\python.exe -m pip check
if (-not (Test-Path .\backend\.env)) {
    Copy-Item -LiteralPath .\backend\.env.example -Destination .\backend\.env
}
```

Trên máy mới, mẫu cấu hình dùng `MalariaAI_Package`. Kiểm tra cả tên catalog và login riêng của bản thử. Các biến trong tiến trình có thể được ưu tiên hơn tệp cấu hình.

| Biến | Cách đặt |
|---|---|
| `APP_ENV` | `local` cho máy cá nhân. `production` phải đặt trong môi trường tiến trình trước khi nhập ứng dụng. |
| `DB_SERVER` | Instance SQL đã chọn, ví dụ `localhost` cho instance mặc định. |
| `DB_NAME` | `MalariaAI_Package` cho bản cài mới theo mục 3.1. |
| `DB_USER` | Tên **login SQL** đã cấp, ví dụ `malaria_package_login`. User bên trong DB của ví dụ là `malaria_backend_runtime`. |
| `DB_PASSWORD` | Bí mật của login riêng cho DB cài thử. Nhập cục bộ qua công cụ an toàn, không truyền trên dòng lệnh. |
| `JWT_SECRET_KEY` | Khóa ngẫu nhiên riêng từng môi trường, tối thiểu 32 ký tự. Production còn yêu cầu ít nhất 12 ký tự khác nhau. Dùng trình quản lý bí mật để sinh và lưu khóa. |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Để khóa trống khi chưa được phép dùng dịch vụ. Xem mục 3.4. |
| `PDF_FONT_REGULAR`, `PDF_FONT_BOLD` | Đường dẫn hai tệp TTF có quyền nhúng nếu không dùng được Arial mặc định của Windows. |

**Riêng bản chính đã cấu hình trên Windows**, [db.py](backend/db.py) yêu cầu `malaria_backend_runtime` cho `MalariaAI_DB`. Ở chế độ local, mật khẩu DB này được đọc từ `backend/.env.sql-runtime.dpapi` theo hồ sơ Windows hiện hành. `DB_PASSWORD` không thay thế được tệp này. Không sao chép tệp DPAPI sang máy chủ.

Không đưa `.env`, JWT, khóa API, chuỗi kết nối, ảnh gốc, log, bản sao SQL hoặc dữ liệu cá nhân vào Git, tài liệu hoặc thư mục tĩnh. Không dùng tiền tố `VITE_` cho bí mật. JWT được ký bằng HS256, đối chiếu với `AuthSessions` trong SQL và thu hồi khi đăng xuất. Thời hạn tối đa là 24 giờ ở local và 60 phút trong production. Frontend còn dùng localStorage, cần bảo vệ trước nguy cơ mã JavaScript cùng nguồn đọc token.

### 3.3. Checkpoint MobileNetV2 và Grad-CAM

Đặt đúng các tệp được phép sử dụng, giữ nguyên tên và cấu trúc thư mục.

| Tệp hoặc thư mục | Mục đích |
|---|---|
| `ai_training/models/malaria_mobilenetv2.keras` | Checkpoint chính, 9.642.060 byte. Không thay bằng bản thử trong outputs. |
| `ai_training/outputs/mobilenetv2_test_report.json` | Cần khi đăng ký model lần đầu trong SQL. |
| `ai_training/outputs/mobilenetv2_deep_evaluation.json` và `model_evaluation_charts/` cùng thư mục | Báo cáo chi tiết và biểu đồ cho trang đánh giá. |
| `backend/uploads/analysis/` và `backend/uploads/gradcam/` | Ảnh đã xử lý, bản đồ nhiệt và ảnh chồng. Cần quyền ghi, không công khai các thư mục này. |

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\ai_training\models\malaria_mobilenetv2.keras
Test-Path -LiteralPath .\ai_training\outputs\mobilenetv2_test_report.json
```

SHA-256 tham chiếu của checkpoint là `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff`. Nếu thiếu tệp hoặc hash khác, dừng và kiểm tra nguồn bàn giao. Không cần tải dataset hoặc huấn luyện lại để chạy website. Mô hình được nạp khi cần suy luận và giữ trong bộ nhớ tiến trình.

Checkpoint tham chiếu hiện **chưa được xác minh quyền phân phối**. SHA-256 chỉ nhận diện nội dung, không cấp quyền. Không lấy checkpoint từ workspace cá nhân, Git history, ZIP hoặc container để bàn giao cho giảng viên cho tới khi chủ thể quyền cho phép bằng văn bản. Nếu chưa có bản sao được phép, website không thể thực hiện phân tích MobileNetV2/Grad-CAM. Sáu biểu đồ đánh giá và hai JSON đánh giá cũng là tài nguyên ngoài mã nguồn cần đặt đúng đường dẫn; biểu đồ tổng hợp chỉ bàn giao sau khi xác minh quyền.

Grad-CAM dùng chung checkpoint, mô hình con `mobilenetv2_1.00_224` và lớp `Conv_1`. Không cần API key hoặc bộ trọng số thứ hai. Mở kết quả đã lưu, tạo Grad-CAM và so sánh ảnh gốc, heatmap, overlay. Màu nổi bật thể hiện vùng ảnh ảnh hưởng đến dự đoán. Không diễn giải thành ranh giới tổn thương hoặc vị trí ký sinh trùng đã được xác nhận.

### 3.4. Trợ lý Gemini tùy chọn

Khi được phép, đặt khóa phía Backend và chọn `GEMINI_MODEL` hỗ trợ `generateContent` cho tài khoản đang dùng. Mặc định hiện tại là `gemini-3.5-flash-lite`. Backend chỉ gửi câu hỏi giáo dục đã được cho phép, không gửi ảnh, hồ sơ bệnh nhân hay kết quả phân tích. Google tiếp tục hỗ trợ `generateContent` nhưng phân loại API này là legacy; chưa chuyển ứng dụng sang Interactions API. Xác minh hạn mức và chi phí của project trước khi bật gọi dịch vụ thật. Khởi động lại Backend sau khi đổi cấu hình.

Người dùng phải đồng ý gửi câu hỏi. [ai_chat.py](backend/ai_chat.py) chọn câu giáo dục soạn sẵn theo chủ đề và chỉ gửi hướng dẫn hệ thống cùng câu đã chọn. Nội dung người dùng nhập có thể được lưu trong SQL. Không nhập thông tin định danh, hồ sơ hay câu hỏi lâm sàng. Xem [điều khoản Gemini API](https://ai.google.dev/gemini-api/terms) trước khi bật dịch vụ. Việc kiểm thử bằng SDK mô phỏng không xác nhận API hoạt động trực tuyến.

<a id="khoi-chay"></a>
> **Nghiệm thu 21.5.1C** — dùng [hướng dẫn mở ba vai trò](SETUP_GUIDE.md#preview-2151c). Không chạy các lệnh Backend bên dưới với cấu hình chính.
## 4. Chạy ứng dụng trên máy cục bộ

Lifespan không đăng ký model khi khởi động. Đăng nhập và phân tích vẫn ghi dữ liệu. Kiểm tra đúng DB thử trước khi chạy.

### Terminal 1 · Backend

Với bản cài mới, chạy phép kiểm tra chỉ đọc sau từ thư mục gốc. Lệnh chỉ in trạng thái, không hiển thị mật khẩu. Nếu sai DB, user hoặc quyền thì dừng trước khi chạy Uvicorn.

```powershell
Push-Location .\backend
try {
    .\.venv\Scripts\python.exe -B -c "import db; c=db.pyodbc.connect(db.CONNECTION_STRING); r=c.execute('SELECT DB_NAME(), USER_NAME(), IS_MEMBER(?), IS_MEMBER(?), IS_SRVROLEMEMBER(?)', 'malaria_backend_role', 'db_owner', 'sysadmin').fetchone(); c.close(); print(tuple(r))"
} finally { Pop-Location }
```

Giá trị mong đợi lần lượt là `MalariaAI_Package`, `malaria_backend_runtime`, `1`, `0`, `0`. Tại thư mục gốc, chạy Backend trong terminal riêng.

```powershell
Push-Location .\backend
try {
    .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
} finally { Pop-Location }
```

Khi thấy `Application startup complete`, kiểm tra [health](http://127.0.0.1:8000/api/health). [Swagger UI](http://127.0.0.1:8000/docs) dành cho local. Dừng tiến trình do mình khởi chạy bằng `Ctrl+C`.

### Terminal 2 · Frontend

**Nếu đã có bản dựng phù hợp**, FastAPI phục vụ `frontend/dist/index.html` và tài nguyên tĩnh tại [http://127.0.0.1:8000](http://127.0.0.1:8000) khi khởi động. Không cần chạy Vite. Tệp dist cũ có thể khác mã nguồn hiện tại.

**Nếu chạy mã nguồn**, cài phụ thuộc trên máy mới từ thư mục gốc. `npm ci` cài theo lockfile và thay thế node_modules hiện có. Bỏ qua bước cài nếu môi trường hiện tại đã sẵn sàng.

```powershell
Push-Location .\frontend
try {
    npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw "Frontend installation failed" }
} finally { Pop-Location }
```

```powershell
Push-Location .\frontend
try {
    npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
} finally { Pop-Location }
```

Mở [http://127.0.0.1:5173](http://127.0.0.1:5173). Ở chế độ phát triển, `VITE_API_URL` mặc định trỏ đến `http://127.0.0.1:8000`. Khi thay đổi cổng, đối chiếu cả [Vite](frontend/vite.config.js) và danh sách CORS trong [FastAPI](backend/main.py). Không mở CORS cho mọi nguồn để sửa lỗi kết nối.

<a id="kiem-thu"></a>
## 5. Kiểm tra hệ thống

### Kiểm tra chỉ đọc

Trên bản đã chạy, lệnh đầu xác nhận dịch vụ phản hồi. Lệnh thứ hai kiểm tra trang HTML khi FastAPI đang phục vụ dist. Nếu dùng Vite, kiểm tra trang ở cổng 5173.

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health'
(Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8000/').StatusCode
```

Kỳ vọng `status=ok`, `demo_mode=false` và HTTP 200. Health không chứng minh kết nối SQL hay khả năng suy luận. Dùng truy vấn chỉ đọc ở mục 4 để kiểm tra SQL riêng, với tên DB dự kiến tương ứng. Trong phiên đăng nhập hợp lệ, Dashboard và Cài đặt có thể gọi `GET /api/test-db` và `GET /api/ai/status`. Không dán token vào tài liệu hoặc log.

Không thử sai xác thực trên DB chính vì middleware có thể ghi audit. `GET /api/model-evaluation/latest` chỉ đọc báo cáo và metadata tương ứng.

### Kiểm thử 21.5.1A

Dùng test_removal_2151a.py theo [hướng dẫn](SETUP_GUIDE.md). Bộ thử 21.3 dưới đây chỉ được lưu để đối chiếu lịch sử.

### Test harnesses

Automated test harnesses are omitted from this source-only handover. Use the setup guide for safe installation boundaries; do not run legacy test scripts against the project database.

| Phạm vi | Bằng chứng hiện có |
|---|---|
| SQL và Backend cục bộ | Bằng chứng PASS trong báo cáo 21.3/21.4 là lịch sử của phiên bản trước bước 21.5.1A; không chứng minh source mới. 21.5.1A đã chạy API trên SQL Server tạm với dữ liệu tổng hợp. |
| Giao diện sau 21.5.1A | PASS trên Chromium 1440 và 360 px cho các trang User được nêu trong báo cáo. |
| Dịch vụ bên ngoài | 21.5.1A mô phỏng hàm gọi Gemini. Chưa nghiệm thu Gemini thật, Azure SQL, Linux, chứng thư, tải đồng thời hoặc trình duyệt trên máy chủ trực tuyến. |

## 6. Đọc kết quả và giới hạn

Chọn một ảnh JPG/JPEG, PNG hoặc WebP một khung. Giới hạn là 10 MiB, tối đa 4.096 pixel mỗi cạnh và 8 triệu pixel. Backend kiểm tra định dạng, chuyển RGB, đổi kích thước về 224 × 224 và gọi `mobilenet_v2.preprocess_input`. Nếu đầu ra sigmoid từ 0,5 trở lên, nhãn là `Uninfected`. Dưới ngưỡng đó, nhãn là `Parasitized`.

Theo `ai_training/outputs/mobilenetv2_test_report.json` có sẵn, 4.135 ảnh kiểm thử cho accuracy **92,7207%**. Với lớp `Parasitized`, precision là **95,3854%**, recall **89,5177%** và F1 **92,3585%**. Đây là số liệu đã lưu từ lần đánh giá trước. Điểm của mô hình không phải xác suất mắc bệnh của người dùng. Sai khác về nhuộm, thiết bị hoặc chất lượng ảnh có thể làm thay đổi dự đoán.

### Quyền sử dụng tài sản

Dữ liệu nghiên cứu được đối chiếu với [TFDS malaria](https://www.tensorflow.org/datasets/catalog/malaria) và [NLM](https://data.lhncbc.nlm.nih.gov/public/Malaria/index.html). [Keras Applications](https://keras.io/api/applications/) mô tả cách dùng trọng số đã huấn luyện. Giấy phép mã nguồn và trang tài liệu không tự xác lập quyền với từng ảnh, trọng số nền hoặc checkpoint của đồ án.

- **Sử dụng nội bộ** — chỉ dùng tệp đã được phép trong phạm vi nghiên cứu. Mã băm giúp nhận diện tệp, không chứng minh quyền sử dụng.
- **Triển khai** — chưa đủ bằng chứng cho quyền lưu checkpoint trên cloud, cung cấp suy luận từ xa hoặc hiển thị ảnh mẫu và overlay có ảnh gốc.
- **Phân phối** — chưa đưa checkpoint, bộ dữ liệu, ảnh mẫu hoặc container chứa trọng số vào gói chia sẻ. Xem [báo cáo giấy phép](DATASET_CITATION.md) và [chính sách NLM](https://www.nlm.nih.gov/web_policies.html#copyright).

<a id="trien-khai"></a>
## 7. Chuẩn bị triển khai trực tuyến

Đây là kế hoạch kỹ thuật cho môi trường đích. **Chưa có website công khai.** Mục tiêu sau nghiệm thu là giảng viên mở liên kết HTTPS bằng trình duyệt, không cần cài Python, Node.js hay SQL Server.

1. Xác nhận quyền dùng checkpoint, ảnh và phông chữ. Nếu chưa có quyền AI, giới hạn bản giới thiệu ở tài liệu và ảnh giao diện tổng hợp đã được phép. Không có checkpoint thì không thực hiện được dự đoán.
2. Khi được phê duyệt, dùng DB trống tách biệt. Trên Azure SQL Database bỏ `init_local.sql`, kết nối trực tiếp tới DB đích, chạy `schema.sql`, cấp [contained SQL user](https://learn.microsoft.com/en-us/sql/t-sql/statements/create-user-transact-sql) chuyên dụng rồi chạy `runtime.sql`. Không đưa backup DB chính lên cloud.
3. Cấp `APP_ENV=production` cho tiến trình. Dùng `DB_SERVER` là FQDN, `DB_NAME` của DB đích, `DB_USER=malaria_backend_runtime`. Cấp mật khẩu DB và khóa JWT mới qua kho bí mật, chẳng hạn [Key Vault references](https://learn.microsoft.com/en-us/azure/app-service/app-service-key-vault-references). Backend production không cần DPAPI. Cài ODBC 18, chuỗi CA tin cậy và unixODBC nếu dùng Linux. Kết nối dùng `Encrypt=yes` và `TrustServerCertificate=no`.
4. Chuẩn bị đường dẫn TTF, vùng lưu ảnh riêng bền vững, checkpoint và tệp đánh giá đúng phiên bản. Khi được phép đóng gói bản phát hành, chạy `npm.cmd run build` trong `frontend` sau khi cài phụ thuộc. Bản production sử dụng origin của trang, cần phục vụ giao diện và `/api` cùng nguồn.
5. Đặt Backend sau proxy HTTPS được kiểm soát, chỉ tin thông tin chuyển tiếp từ proxy đó. Chế độ production từ chối HTTP, đặt HSTS, tắt OpenAPI và không mở CORS khác nguồn. Kiểm thử HTTPS, tài khoản giới hạn, thu hồi phiên, quyền truy cập ảnh, xuất tệp và khởi động lại trước khi chia sẻ liên kết.

Xem [báo cáo sẵn sàng triển khai](SETUP_GUIDE.md) để biết các quyết định cần phê duyệt.

<a id="xu-ly-loi"></a>
## 8. Xử lý lỗi thường gặp

| Hiện tượng | Kiểm tra và hướng xử lý |
|---|---|
| Không tìm thấy Python, package hoặc driver | Kiểm tra Python 3.11, đúng `backend/.venv` và `pip check`. Driver ODBC cài ở hệ điều hành, tách biệt với thư viện pyodbc. |
| `No module named uvicorn` hoặc backend không khởi động | Từ thư mục gốc cài `backend\requirements.txt` vào đúng `backend/.venv`, kiểm tra `pip check`, rồi khởi động bằng `backend\.venv\Scripts\python.exe -m uvicorn main:app`. Không dùng Python khác với môi trường đã cài dependency. |
| SQL báo đăng nhập thất bại hoặc thiếu quyền | Đối chiếu instance, DB, login và ánh xạ user. Kiểm tra role theo hướng dẫn gói. Không cấp sysadmin hoặc db_owner để vượt lỗi. |
| Không giải mã được DPAPI | Kiểm tra đúng hồ sơ Windows của bản chính. Nếu đang cài mới, kiểm tra tên DB thử và login riêng thay vì sao chép DPAPI. |
| Startup thiếu tệp hoặc không tìm thấy bảng | Kiểm tra checkpoint, JSON, tên DB và thứ tự cài gói. Không chạy migration lịch sử lên DB chính để thử lỗi. |
| Trang gốc trả JSON hoặc Vite không gọi được API | Kiểm tra dist có trước lúc FastAPI khởi động hay chưa. Với mã nguồn, mở cổng 5173 và kiểm tra API 8000, VITE_API_URL, CORS. |
| Thiếu `frontend/dist/index.html` | Trong thư mục `frontend`, chạy `npm.cmd ci` rồi `npm.cmd run build`; xác nhận `dist/index.html` tồn tại trước khi khởi động Backend. |
| Cổng 8000/5173 đang có listener | Xem PID và đường dẫn tiến trình bằng Task Manager hoặc `Get-NetTCPConnection`. Chỉ dừng tiến trình do chính bạn khởi chạy sau khi xác định đúng PID; nếu không, dùng cổng đã được cấu hình đồng bộ với Vite, CORS và Backend. Dừng website của mình bằng `Ctrl+C` tại terminal chạy Uvicorn/Vite. |
| HTTP 401, 403 hoặc 5xx | 401 của phiên hiện tại yêu cầu đăng nhập lại. Với 403, kiểm tra quyền, chủ sở hữu và xác minh bác sĩ. Lỗi mạng hoặc 5xx khi xác thực cho phép thử lại và giữ token. |
| Upload bị từ chối hoặc Grad-CAM không tạo được | Kiểm tra dung lượng, số pixel, MIME và đuôi tệp. Xác nhận ảnh gốc còn tồn tại, checkpoint đúng hash, lớp Conv_1 và quyền ghi thư mục riêng. |
| PDF thiếu dấu hoặc không tạo được | Kiểm tra hai tệp TTF và quyền đọc của dịch vụ. Không sao chép phông chữ chưa được phép lên máy chủ. |
| Chat báo chưa cấu hình, 400 hoặc 429 | Kiểm tra khóa ở Backend, đồng ý gửi, chủ đề gợi ý và hạn mức. Không thử gọi thật nếu chưa được phép phát sinh chi phí. |

### Đăng ký mô hình và đọc đánh giá

[db.py](backend/db.py) dùng `get_mobilenetv2_model_id()` và đăng ký vào `dbo.AIModels` khi cần. Không tự cập nhật lịch sử cũ. Xem [đặc tả AI](AI_MODEL_SPEC.md).

## Phạm vi 21.5.1A

Lịch sử cũ vẫn được truy vấn theo UserID. API lịch sử và báo cáo không hiển thị dữ liệu nhân khẩu học. Xem [nghiệm thu](SETUP_GUIDE.md) và [hướng dẫn kiểm thử](SETUP_GUIDE.md).

## Source-only handover and rights limits

The source-only handover package for the instructor excludes the dataset, sample/chart images, pretrained weights, checkpoint, database backups, `.env`, and DPAPI data. Analysis and Grad-CAM code remain, but inference needs an authorized checkpoint. Do not substitute cached or externally sourced artifacts. See [dataset citation and rights](DATASET_CITATION.md), [model card](MODEL_CARD.md), and [notices/SBOM](THIRD_PARTY_NOTICES.md).

Repository GitHub ???c gi? Private; ch? c?p quy?n sau khi ch? d? ?n duy?t danh s?ch t?p v? ki?m so?t c?c t?i nguy?n ?? c? trong Git history. Source handover kh?ng c?p project license m?i. Inference/demo tr?c tuy?n ph?i ch? x?c nh?n b?ng v?n b?n v? dataset, weights/checkpoint v? quy?n ph?c v? ?nh cho ng??i d?ng.

### Ph??ng ?n tri?n khai khi ?? quy?n (ch?a tri?n khai)

D?ng Azure Container Apps cho frontend/backend c?ng origin, Azure SQL Database serverless cho schema m?i, v? storage ri?ng c? retention/access policy cho uploads. Container Linux c?n ODBC Driver 18/unixODBC, HTTPS, Key Vault ho?c managed identity, database identity quy?n t?i thi?u v? image/container kh?ng k?m secrets. Gi? Gemini t?t cho t?i khi ch? s? h?u c?u h?nh API key, ch?p thu?n x? l? d? li?u g?i ra ngo?i v? ng?n s?ch. C?n ki?m tra t??ng th?ch `sp_getapplock`, schema, upload persistence, cold start v? inference trong m?i tr??ng c? l?p tr??c demo; kh?ng restore `MalariaAI_DB` l?n cloud.

Ph??ng ?n ti?t ki?m: scale ACA v? 0 khi nh?n, gi?i h?n m?t replica v? quota/rate, ??t auto-pause cho SQL, gi?m log retention, budget alerts, d?ng d? li?u t?ng h?p v? kh?ng g?i Gemini th?t trong giai ?o?n ??u. ACA Consumption c?ng b? grant h?ng th?ng 180,000 vCPU-second, 360,000 GiB-second v? 2 tri?u request; m?t c?u h?nh 4 vCPU/8 GiB d?ng h?t grant compute x?p x? 12.5 gi?/th?ng. Azure SQL, storage, backup, logging/network v? ph?n ACA v??t grant v?n c? th? t?nh ph?. Ch?a c? region, uptime/load, storage retention hay billing currency n?n ch?a th? ??a t?ng ti?n ??ng tin c?y; ch?t b?ng Azure Pricing Calculator theo subscription/region tr??c khi provision. [ACA billing](https://learn.microsoft.com/azure/container-apps/billing), [Azure SQL serverless billing](https://learn.microsoft.com/azure/azure-sql/database/serverless-tier-billing), [Blob pricing](https://azure.microsoft.com/pricing/details/storage/blobs/).
