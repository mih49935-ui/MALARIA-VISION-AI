# Đặc tả kiến trúc hệ thống — MALARIA VISION AI

## 1. Phạm vi và cách xác minh

Tài liệu mô tả kiến trúc thực tế của **MALARIA VISION AI** (cập nhật 17/12/2026) dựa trên mã nguồn hiện hành, kiểm tra trên môi trường cô lập `MalariaAI_DB_DEMO`, đối chiếu cấu trúc `MalariaAI_DB` và gói cài đặt SQL `database/`.

Đề tài: **“Xây dựng website ứng dụng trí tuệ nhân tạo hỗ trợ phát hiện ký sinh trùng sốt rét qua ảnh hiển vi”.** Phạm vi thực tế là phân loại ảnh đầu vào thành `Parasitized` hoặc `Uninfected`; không phát hiện nhiều tế bào, đếm ký sinh trùng, phân vùng tiêu bản hay chẩn đoán lâm sàng.

---

## 2. Kiến trúc tổng thể & triển khai

```text
Người dùng / Bác sĩ / Admin
          │ HTTP/HTTPS (JSON + Multipart, Bearer JWT)
          ▼
React SPA (Vite — 13 mục User, 10 mục Doctor, 13 mục Admin, /forgot-password)
          │ REST API (113 OpenAPI paths)
          ▼
FastAPI (backend/main.py — hoặc backend/demo_app.py cho môi trường DEMO)
  ├──► SQL Server qua pyodbc
  │      - MalariaAI_DB (chính, giữ nguyên): 16 bảng nghiệp vụ / 179 cột (+ sysdiagrams)
  │      - MalariaAI_DB_DEMO (cô lập): 17 bảng nghiệp vụ / 188 cột (có PasswordResetTokens)
  │      - MalariaAI_Package (gói cài mới): 17 bảng / 188 cột / 100 quyền runtime
  ├──► MobileNetV2 / Keras (.keras) + Grad-CAM (Conv_1) cục bộ
  ├──► Thư mục lưu ảnh riêng tư (uploads/analysis, uploads/gradcam; .demo/uploads khi DEMO)
  ├──► Gemini Developer API (ngoại hệ thống, tùy chọn — allowlist giáo dục + consent)
  └──► SMTP Mail Server (ngoại hệ thống, tùy chọn — gửi OTP khôi phục mật khẩu)
```

- **Presentation (`frontend/`):** React 19 SPA dùng Vite, điều hướng trong `App.jsx` với 36 mục menu theo vai trò (`UserLayout.jsx`: 13 mục; `DoctorLayout.jsx`: 10 mục; `AdminLayout.jsx`: 13 mục) cùng cổng xác thực `/login`, `/register`. Nút *"Quên mật khẩu?"* đã được bỏ khỏi giao diện `/login` (`AuthScreen`), nhưng component `PasswordRecovery`, route `/forgot-password` và API OTP backend vẫn được giữ lại. Chế độ chuẩn phục vụ build tĩnh `frontend/dist` qua FastAPI (`127.0.0.1:8000`) hoặc Vite dev server (`127.0.0.1:5173`).
- **API & Bảo mật (`backend/`):** FastAPI với 16 nhóm router (`auth`, `password_reset`, `ai_chat`, `gradcam`, `model_evaluation`, `reports`, `statistics`, `admin`, `admin_operations`, `admin_doctors`, `doctor`, `professional_reviews`, `messaging`, `user_portal`, `notifications`, và routes trong `main.py`). Giới hạn kích thước request bằng ASGI middleware `RequestBodyLimit`, giới hạn tần suất bằng `RollingLimit`, xác thực JWT (`HS256`, kiểm tra `iss`, `aud`, `jti` trong `dbo.AuthSessions`) và kiểm tra RBAC tại `backend/security.py`.
- **Khôi phục mật khẩu (`backend/password_reset.py`):** OTP 6 chữ số có hạn 5 phút, lưu dạng HMAC-SHA256 (`OtpHash`), tối đa 5 lần nhập sai, giới hạn gửi lại theo email (3/giờ) và IP (10/giờ); `reset_token` dùng một lần hạn 10 phút; đổi mật khẩu bằng Argon2id và thu hồi toàn bộ `AuthSessions` cũ; không in OTP/mật khẩu ra console; mặc định fail-closed HTTP `503` khi chưa cấu hình SMTP.
- **Giám sát Admin mở rộng (`backend/admin_operations.py`, `admin_monitoring.py`):** 6 trang vận hành bổ sung (`Ca phân tích AI`, `Yêu cầu xem xét`, `Kết quả chia sẻ`, `Hoạt động hỏi đáp`, `Mô hình AI`, `Thống kê & báo cáo`) chỉ đọc metadata từ schema hiện có, không trả ảnh gốc, đường dẫn file, nội dung tin nhắn tư vấn hay nhận xét chuyên môn.
- **Loại bỏ quản lý bệnh nhân độc lập:** Router `patients` không còn được đăng ký; `/api/ai/predict` chỉ nhận `file` và từ chối metadata bệnh nhân (`422`); bảng `dbo.Patients` và các cột `Patient*` trong `dbo.AnalysisHistory` chỉ giữ làm schema legacy.

---

## 3. Công nghệ và phiên bản thực tế

| Tầng | Công nghệ / phiên bản |
|---|---|
| Backend runtime | Python venv `3.11.9`; FastAPI `0.162.7`; Uvicorn `0.54.0`; Pydantic `2.14.3`; Starlette `1.10.0` |
| SQL access | Microsoft SQL Server Developer `16.0.1000.6`; ODBC Driver 17 (local) / 18 (hosted); `pyodbc` `5.5.0` |
| Backend packages | TensorFlow `2.20.0`; NumPy `2.2.6`; Pillow `13.0.0`; `google-genai` `1.75.0`; PyJWT `2.15.1`; `pwdlib` `0.4.2` (Argon2id); `python-dotenv` `1.2.4`; `openpyxl` `3.1.5`; ReportLab `5.1.3`; `python-multipart` `0.0.34` |
| Frontend runtime | Node.js `26.13.1`; npm `11.20.0` |
| Frontend packages | React / React DOM `19.3.1`; Vite `8.3.8`; `@vitejs/plugin-react` `6.1.2`; Recharts `3.11.3`; `lucide-react` `1.73.0`; `react-markdown` `10.1.0`; Playwright `1.65.2`; `oxlint` `1.90.0` |

---

## 4. Phân hệ và nhóm API chính (113 đường dẫn OpenAPI)

| Phân hệ | Đường dẫn API tiêu biểu | Kiểm soát truy cập | Module |
|---|---|---|---|
| Sức khỏe & DB | `GET /api/health`, `GET /api/test-db` | Health công khai; test-db cần JWT | `main.py` |
| Xác thực & tài khoản | `/api/auth/{register,login,me,profile,change-password,logout}` | Công khai ở register/login; JWT cho còn lại | `auth.py`, `security.py` |
| Quên mật khẩu OTP | `/api/auth/password-reset/{request,resend,verify,reset}` | Công khai + giới hạn tần suất IP/email + fail-closed SMTP | `password_reset.py` |
| Phân tích AI & lịch sử | `POST /api/ai/predict`, `GET /api/ai/{status,model-info}`, `/api/history*` | `require_user_or_admin`, cô lập theo `UserID` | `main.py`, `ai_inference.py`, `db.py` |
| Grad-CAM | `POST/GET /api/gradcam/{analysis_id}`, `/image` | Chủ sở hữu phân tích + kiểm tra đường dẫn | `gradcam.py`, `gradcam_service.py` |
| Thống kê & báo cáo | `/api/statistics*`, `/api/reports/{history,statistics,analysis}/*` | Chủ sở hữu (`require_user_or_admin`) | `statistics.py`, `reports.py`, `pdf_service.py`, `excel_service.py` |
| Yêu cầu xem xét (User) | `/api/user/doctors*`, `/api/user/review-requests*` | `require_user` + `consent_shared` | `user_portal.py` |
| Bác sĩ & phản hồi | `/api/doctor/{overview,profile,verification-status,reviews*,shared-analyses,professional-reviews*}` | `require_doctor` cho hồ sơ/overview; `require_verified_doctor` cho lâm sàng | `doctor.py`, `professional_reviews.py` |
| Tư vấn & thông báo | `/api/{user,doctor}/consultations/*`, `/api/{user,doctor,admin}/notifications/*` | Phân quyền riêng theo từng vai trò | `messaging.py`, `notifications.py` |
| Trợ lý AI giáo dục | `/api/chat`, `/api/chat/{sessions*,status,test}` | `require_user_or_admin` + consent + allowlist | `ai_chat.py` |
| Đánh giá mô hình | `/api/model-evaluation/{latest,history,charts/*,{id}}` | `get_current_user` | `model_evaluation.py` |
| Quản trị (Admin) | `/api/admin/{status,dashboard,users*,doctors*,audit-logs*,security}`, `/api/admin/operations/*` | `require_admin` | `admin.py`, `admin_doctors.py`, `admin_operations.py`, `admin_monitoring.py` |

---

## 5. Phân biệt cấu hình Database chính, Demo và Gói cài đặt

- **Database chính (`MalariaAI_DB`):** Dùng `backend/.env` + DPAPI (`backend/.env.sql-runtime.dpapi`) với tài khoản `malaria_backend_runtime`. Hiện giữ nguyên **16 bảng nghiệp vụ / 179 cột** (`+ dbo.sysdiagrams`), **chưa** chạy migration `PasswordResetTokens` từ workspace này.
- **Database Demo (`MalariaAI_DB_DEMO`):** Dùng `.demo/.env` qua điểm vào `backend/demo_app.py` với tài khoản SQL cô lập `malaria_demo_app` (`HAS_DBACCESS('MalariaAI_DB') = 0`, không có `sysadmin`/`db_owner`). Đã áp dụng `database/sql_server_password_reset_migration.sql` (sau khi tạo bản sao lưu) nâng lên **17 bảng nghiệp vụ / 188 cột**.
- **Gói cài đặt mới (`MalariaAI_Package`):** Dùng `database/init_local.sql`, `database/schema.sql` (17 bảng / 188 cột) và `database/runtime.sql` (100 quyền tối thiểu cho `malaria_backend_role`).

---

## 6. Giới hạn & hạng mục chưa kiểm thử trực tuyến

- **Gmail SMTP thật:** Chưa cấu hình thông tin đăng nhập Gmail SMTP trong `.env`/`.demo/.env`, nên chưa kiểm thử gửi email OTP tới hộp thư thật (đã kiểm thử logic bằng mock `smtplib.SMTP` và fixture in-memory).
- **Gemini Developer API thật:** Mới kiểm thử qua mock trong bộ test; chưa xác nhận gọi API thật trực tuyến.
- **Huấn luyện & dữ liệu lâm sàng:** Không huấn luyện lại MobileNetV2; dữ liệu TFDS chia ngẫu nhiên theo ảnh, chưa xác nhận phân tách theo bệnh nhân ở mức lâm sàng.
