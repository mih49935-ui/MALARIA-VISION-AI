# DEPLOY_RENDER_POSTGRES — Hướng dẫn triển khai MALARIA VISION AI trên nhánh `render-deploy` (100% Render)

Nhánh `render-deploy` chuyển đổi Backend từ SQL Server sang **Render PostgreSQL**, sử dụng **1 Docker Web Service** phục vụ chung giao diện React đã build (`frontend/dist`) và API FastAPI trên cùng origin HTTPS — **không cần tài khoản Azure** và **không chạm `MalariaAI_DB` trên máy cá nhân**.

---

## Phần 1. Tạo Render PostgreSQL (Gói Free \$0)

1. Đăng nhập [Render Dashboard](https://dashboard.render.com) → chọn **New +** → **PostgreSQL**.
2. Điền thông số:
   - **Name:** `malaria-vision-db`
   - **Database:** `malaria_vision_ai` *(hoặc để mặc định của Render)*
   - **User:** `malaria_user` *(hoặc để mặc định)*
   - **Region:** **`Singapore`** *(cùng khu vực với Web Service)*
   - **PostgreSQL Version:** `16` *(hoặc mới nhất)*
   - **Instance Type:** **`Free` (\$0/tháng)** *(lưu ý gói Free Render PostgreSQL có dung lượng 1 GB và có thời hạn tự xóa sau 30 ngày theo chính sách Render Free)*.
3. Nhấn **Create Database**.
4. Sau khi trạng thái chuyển **Available**, mở trang database đó và sao chép:
   - **`Internal Database URL`**: dùng cho Web Service cùng khu vực Singapore trên Render (`dpg-...`).
   - **`External Database URL`**: chỉ dùng tạm từ máy cá nhân nếu muốn kết nối ngoài.

---

## Phần 2. Khởi tạo schema & dữ liệu mẫu (không cần Shell tab)

Render Free Web Service **không có tab Shell tương tác**, nên `scripts/render-entrypoint.sh` đã tích hợp sẵn khởi tạo tự động (idempotent):
1. Mỗi lần container khởi động, script tự chạy `python3 /app/scripts/init_render_postgres.py` để tạo schema `dbo` và toàn bộ **17 bảng + chỉ mục** từ `database/postgres_schema.sql`.
2. Nếu bạn muốn tự tạo 3 tài khoản mẫu ngay lần boot đầu tiên mà không cần chạy lệnh từ máy: đặt thêm 4 biến môi trường sau trong **Environment Variables** của Web Service (lưu bí mật trên Render, **không đưa lên GitHub**):
   - `AUTO_SEED_SAMPLE` = `true`
   - `SAMPLE_ADMIN_PASSWORD` = *(mật khẩu tự đặt ≥ 8 ký tự cho `admin.sample@example.com`)*
   - `SAMPLE_USER_PASSWORD` = *(mật khẩu tự đặt ≥ 8 ký tự cho `user.sample@example.com`)*
   - `SAMPLE_DOCTOR_PASSWORD` = *(mật khẩu tự đặt ≥ 8 ký tự cho `doctor.sample@example.com`)*

*(Khi bảng `dbo."Users"` đã có dữ liệu, `seed_sample_data.py` tự động bỏ qua để không tạo trùng lặp khi restart container).*

---

## Phần 3. Cấu hình Render `New Web Service` (100% Render Free trước)

1. Tại Render Dashboard → **New +** → **Web Service** → chọn repository `mih49935-ui/MALARIA-VISION-AI`.
2. Điền đúng từng mục:
   - **Name:** `malaria-vision-ai`
   - **Language:** **`Docker`**
   - **Branch:** **`render-deploy`** *(QUAN TRỌNG: chọn đúng nhánh `render-deploy`, giữ nguyên `main` cho bản SQL Server máy cá nhân)*
   - **Region:** **`Singapore (Southeast Asia)`**
   - **Root Directory:** *(để trống)*
   - **Instance Type / Compute:** **`Free (\$0 / month, 512 MB RAM, 0.1 CPU)`** để kiểm thử ban đầu.
     - ⚠️ **Giới hạn 512 MB RAM:** TensorFlow + `malaria_mobilenetv2.keras` + Grad-CAM tiêu tốn ~322 MB Working Set / ~830 MB Private Commit RAM trên máy đo thử, nên gọi `/api/ai/predict` nhiều lần trên 512 MB rất dễ bị container `OOMKilled` (`502`). Nếu cần cho giảng viên bấm phân tích ảnh AI thật ổn định, nâng tạm Compute lên gói **`1c-2g` (2 GB RAM, tính phí theo giây sử dụng)** trong buổi chấm bài rồi hạ lại Free.
3. **Environment Variables:**

| Key | Value |
|---|---|
| `APP_ENV` | `production` |
| `DATABASE_URL` | *Dán **`Internal Database URL`** từ Render PostgreSQL (`malaria-vision-db`)* |
| `JWT_SECRET_KEY` | *Chuỗi ngẫu nhiên ≥ 48 ký tự (`secrets.token_urlsafe(48)`)* |
| `AUTO_SEED_SAMPLE` | `true` *(kèm 3 biến `SAMPLE_*_PASSWORD` ở Phần 2)* |
| `SAMPLE_ADMIN_PASSWORD` | *Mật khẩu riêng ≥ 8 ký tự cho `admin.sample@example.com`* |
| `SAMPLE_USER_PASSWORD` | *Mật khẩu riêng ≥ 8 ký tự cho `user.sample@example.com`* |
| `SAMPLE_DOCTOR_PASSWORD` | *Mật khẩu riêng ≥ 8 ký tự cho `doctor.sample@example.com`* |
| `GEMINI_API_KEY` | *(Để trống nếu tắt Gemini, hoặc điền key giới hạn quota riêng)* |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `MODEL_CHECKPOINT_URL` | *(Để trống khi chưa nạp model, hoặc điền URL tải riêng tư hợp pháp của `malaria_mobilenetv2.keras`)* |
| `MODEL_CHECKPOINT_SHA256` | `550c19053a39fdd0a3dbc19e2fd75bf69bf371400c7fb594efa7dee67402afff` |
| `TF_ENABLE_ONEDNN_OPTS` | `0` |
| `PYTHONUNBUFFERED` | `1` |

4. **Advanced:**
   - **Health Check Path:** **`/api/health`**
   - **Dockerfile Path:** `./Dockerfile`
   - **Docker Build Context Directory:** `.`
   - **Auto-Deploy:** `On Commit`

5. Nhấn **Deploy Web Service**.

---

## Phần 4. Lưu ý về Checkpoint AI & Lưu trữ ảnh trên Render Free

- **Checkpoint `MobileNetV2` (`9,64 MB`):** Không đưa lên GitHub Public hoặc đóng gói cứng trong Docker image. Dùng `MODEL_CHECKPOINT_URL` (link riêng tư hợp pháp, ví dụ release private hoặc object storage có chữ ký) + `MODEL_CHECKPOINT_SHA256` hoặc gắn Render Secret File `/etc/secrets/malaria_mobilenetv2.keras` nếu sử dụng gói trả phí. Khi chưa có checkpoint, toàn bộ giao diện, Auth, SQL PostgreSQL, 13 User / 10 Doctor / 13 Admin, Đánh giá mô hình AI (JSON & biểu đồ), Hỏi đáp bác sĩ và xuất PDF/Excel/CSV vẫn hoạt động bình thường; riêng `/api/ai/predict` và `/api/gradcam/{id}` trả `HTTP 503`.
- **Lưu trữ ảnh upload & Grad-CAM:** Gói Render Free dùng filesystem tạm thời (sẽ bị xóa mỗi khi service ngủ sau 15 phút không truy cập hoặc redeploy). Chỉ dùng ảnh kiểm thử tổng hợp trên Render Free.
