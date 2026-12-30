# DEPLOY_RENDER_AZURE — Hướng dẫn triển khai MALARIA VISION AI lên Render + Azure SQL Free Offer

Tài liệu này hướng dẫn triển khai phiên bản website trực tuyến đầy đủ chức năng bằng **1 Docker Web Service trên Render** (phục vụ chung React + FastAPI) kết nối tới **Azure SQL Database Free Offer** riêng biệt.

> **Nguyên tắc an toàn bắt buộc:**
> - **Không** dùng hoặc xuất dữ liệu từ `MalariaAI_DB` trên máy cá nhân lên cloud.
> - **Không** commit `.env`, mật khẩu SQL, JWT secret, API key hoặc file `malaria_mobilenetv2.keras` vào repository GitHub.
> - Chỉ nạp dữ liệu mẫu và tài khoản kiểm thử riêng cho môi trường trực tuyến.

---

## Phần 1. Tạo Azure SQL Database Free Offer (0 VNĐ/tháng)

1. Đăng nhập [Azure Portal](https://portal.azure.com) → tìm **SQL databases** → chọn **+ Create**.
2. Nếu hiện banner **"Apply offer: Try Azure SQL Database for free"** ở trên cùng, nhấn **Apply offer** (hạn mức miễn phí hàng tháng: `100.000 vCore-seconds`, `32 GB data`, `32 GB backup`).
3. Điền thông tin cơ bản:
   - **Resource group:** Create new → `rg-malaria-vision-ai`.
   - **Database name:** **`MalariaAI_Package`** *(khớp sẵn điều kiện an toàn của `database/schema.sql`, `database/runtime.sql` và `scripts/seed_sample_data.py`)*.
   - **Server:** chọn **Create new**:
     - **Server name:** đặt tên duy nhất toàn cầu (ví dụ `malaria-vision-sql-<ten>` → FQDN sẽ là `malaria-vision-sql-<ten>.database.windows.net`).
     - **Location:** **`Southeast Asia`** *(Singapore — cùng khu vực với Render Singapore)*.
     - **Authentication method:** chọn **Use both SQL and Microsoft Entra authentication** hoặc **Use SQL authentication**, tạo **Server admin login** và mật khẩu quản trị mạnh *(lưu riêng cục bộ, không đưa lên Render runtime)*.
4. Ở thẻ **Compute + storage** (khi đã bật Free Offer):
   - Giữ gói **General Purpose - Serverless**.
   - Bật **Enable auto-pause** (ví dụ `1 hour`) để tiết kiệm `vCore-seconds`.
   - Chọn **Auto-pause the database until next month** khi hết giới hạn miễn phí (tránh phát sinh chi phí ngoài ý muốn).
5. Ở thẻ **Networking**:
   - **Connectivity method:** **Public endpoint**.
   - **Firewall rules:** chọn **Allow Azure services and resources to access this server = Yes**, đồng thời nhấn **Add current client IPv4 address** để chạy SQL setup từ máy của bạn.
   - *(Lưu ý Render dùng IP outbound động nên cần mở rule theo IP outbound của Render hoặc dải Render Singapore trong **Server → Networking → Firewall rules** sau khi tạo Web Service trên Render — xem mục Firewall bên dưới).*
6. Nhấn **Review + create** → **Create** và chờ triển khai xong (~2–3 phút).

### Khởi tạo schema & user quyền tối thiểu `malaria_backend_runtime` trên Azure SQL

1. Mở **Query editor** trong trang **SQL database (`MalariaAI_Package`)** trên Azure Portal (hoặc kết nối bằng SSMS tới `<ten-server>.database.windows.net`, đăng nhập bằng tài khoản Server admin vừa tạo).
2. Chạy toàn bộ nội dung file `database/schema.sql` (nếu dùng SSMS giữ nguyên batch `GO`; nếu dùng Azure Portal Query editor thì chạy từng phần giữa các dòng `GO`).
3. Tạo **Contained Database User** đúng tên `malaria_backend_runtime` (bắt buộc theo `backend/db.py` khi `APP_ENV=production`) bằng mật khẩu riêng mạnh:
   ```sql
   CREATE USER [malaria_backend_runtime] WITH PASSWORD = N'<THAY_BANG_MAT_KHAU_MANH_CUA_BAN>';
   ```
4. Chạy toàn bộ nội dung file `database/runtime.sql` trên database `MalariaAI_Package` để tạo role `malaria_backend_role` và cấp đủ 100 quyền tối thiểu cho `malaria_backend_runtime`.
5. Xác nhận danh sách bảng & quyền đã đủ (17 bảng, `malaria_backend_runtime` thuộc role `malaria_backend_role`).

### Nạp dữ liệu mẫu & 3 tài khoản kiểm thử riêng trực tuyến

Trên máy Windows của bạn (máy hiện có `ODBC Driver 17`; tuyệt đối không chạm `MalariaAI_DB` cục bộ), mở PowerShell tạm nạp biến môi trường trỏ vào Azure SQL (`APP_ENV="local"` để dùng ODBC Driver 17 với `TrustServerCertificate=no`) rồi chạy `scripts/seed_sample_data.py --generate-passwords`:

```powershell
cd C:\Users\ASUS\MALARIA_AI
$env:APP_ENV = "local"
$env:DB_SERVER = "<ten-server>.database.windows.net"
$env:DB_NAME = "MalariaAI_Package"
$env:DB_USER = "malaria_backend_runtime"
$env:DB_PASSWORD = "<MAT_KHAU_CUA_malaria_backend_runtime>"
$env:DB_CONNECT_TIMEOUT = "45"
$env:JWT_SECRET_KEY = "temporary-local-seed-key-only-not-used-in-render-runtime"
.\backend\.venv\Scripts\python.exe .\scripts\seed_sample_data.py --generate-passwords
```

*(Hoặc sau khi Deploy lên Render, có thể chạy trực tiếp trong Render Shell: `python3 /app/scripts/seed_sample_data.py --generate-passwords` với `ODBC Driver 18` sẵn có trong container).*

Ghi lại 3 tài khoản tổng hợp (`admin.sample@example.com`, `user.sample@example.com`, `doctor.sample@example.com`) và mật khẩu ngẫu nhiên in ra màn hình để gửi riêng cho giảng viên (tuyệt đối không commit mật khẩu lên GitHub). Sau đó đóng cửa sổ PowerShell tạm đó để xóa biến môi trường.

---

## Phần 2. Chuẩn bị Checkpoint AI hợp pháp & bảo mật (tùy chọn bật AI thật)

- `ai_training/models/malaria_mobilenetv2.keras` (`9,64 MB`) **không** nằm trong GitHub Public và **không** được đóng gói sẵn vào Docker image.
- Docker image khởi động an toàn qua `scripts/render-entrypoint.sh`:
  - **Nếu chưa cấu hình checkpoint:** website, SQL, Auth, 13 User / 10 Doctor / 13 Admin, Đánh giá mô hình AI (JSON/biểu đồ có sẵn) và xuất PDF/Excel/CSV chạy bình thường; riêng `/api/ai/predict` và `/api/gradcam/{id}` trả `HTTP 503`.
  - **Khi bạn được phép dùng checkpoint cho chấm bài:** tải file `.keras` lên nơi lưu trữ riêng tư (ví dụ private Azure Blob Storage có SAS URL hết hạn sau kỳ chấm bài hoặc private GitHub Release kèm token) và điền vào Render Environment Variables:
    - `MODEL_CHECKPOINT_URL` = `<URL tải trực tiếp hợp pháp>`
    - `MODEL_CHECKPOINT_SHA256` = `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff`
    - `MODEL_CHECKPOINT_TOKEN` = *(tùy chọn Bearer token nếu cần xác thực URL riêng tư)*

---

## Phần 3. Cấu hình trên màn hình Render `New Web Service`

Trên Render Dashboard tại màn hình **New Web Service** (đã chọn repo `mih49935-ui/MALARIA-VISION-AI`):

1. **Name:** `malaria-vision-ai`
2. **Language:** **`Docker`**
3. **Branch:** `main`
4. **Region:** `Singapore (Southeast Asia)`
5. **Root Directory:** *(để trống)*
6. **Instance Type / Compute:**
   - Chọn **Free (\$0/tháng — 512 MB RAM)** để kiểm chứng build, HTTPS, Azure SQL, giao diện, RBAC, lịch sử, thống kê và xuất PDF/Excel/CSV.
   - **Lưu ý RAM khi bật `MobileNetV2` + `Grad-CAM`:** Tiến trình TensorFlow + MobileNetV2 cần ~830 MB private commit RAM (~322 MB working set + Grad-CAM). Nếu chạy phân tích ảnh trên gói Free 512 MB, container có thể bị `OOMKilled` (`502`). Khi đến lúc giảng viên kiểm thử phân tích AI thật, nâng tạm lên gói **`1c-2g` (2 GB RAM, \$25/tháng tính theo giây sử dụng)** rồi hạ về Free sau khi chấm xong.
7. **Environment Variables:**

| Key | Value |
|---|---|
| `APP_ENV` | `production` |
| `DB_SERVER` | `<ten-server>.database.windows.net` |
| `DB_NAME` | `MalariaAI_Package` |
| `DB_USER` | `malaria_backend_runtime` |
| `DB_PASSWORD` | `<mật khẩu của user malaria_backend_runtime trên Azure SQL>` |
| `DB_CONNECT_TIMEOUT` | `45` |
| `JWT_SECRET_KEY` | `<chuỗi ngẫu nhiên >= 48 ký tự tạo bằng secrets.token_urlsafe(48)>` |
| `GEMINI_API_KEY` | *(để trống nếu tắt Gemini, hoặc điền key giới hạn riêng)* |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `MODEL_CHECKPOINT_URL` | *(để trống nếu chỉ test web/SQL; điền URL riêng tư nếu bật AI thật)* |
| `MODEL_CHECKPOINT_SHA256` | `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff` |
| `TF_ENABLE_ONEDNN_OPTS` | `0` |
| `PYTHONUNBUFFERED` | `1` |

8. **Advanced:**
   - **Health Check Path:** `/api/health`
   - **Dockerfile Path:** `./Dockerfile`
   - **Docker Build Context Directory:** `.`
   - **Auto-Deploy:** `On Commit` *(sau khi ổn định có thể chuyển `Off`)*

---

## Phần 4. Kiểm tra Firewall & Nghiệm thu sau khi Deploy

1. Sau khi nhấn **Create Web Service**, vào trang Service trên Render → mở mục **Connect / Outbound IP Addresses** để lấy danh sách Outbound Static IPs của Render Singapore và thêm vào **Azure SQL Server → Networking → Firewall rules** (giúp Render kết nối ổn định vào Azure SQL).
2. Kiểm tra log Deploy trên Render đến khi thấy:
   - `Da tim thay giao dien React!`
   - `Uvicorn running on http://0.0.0.0:...`
   - Health Check `/api/health` trả `HTTP 200` (`{"status":"ok","service":"MALARIA VISION AI","demo_mode":false}`).
3. Truy cập URL `https://<ten-app>.onrender.com`:
   - Mở `/login` và đăng nhập thử bằng 3 tài khoản mẫu tổng hợp (`admin.sample@example.com`, `user.sample@example.com`, `doctor.sample@example.com`).
   - Thử xuất báo cáo PDF (xác minh font `DejaVuSans` hiển thị đúng dấu tiếng Việt), Excel và CSV.
   - Thử phân tích ảnh minh họa tổng hợp (khi đã nạp checkpoint và đủ RAM).
