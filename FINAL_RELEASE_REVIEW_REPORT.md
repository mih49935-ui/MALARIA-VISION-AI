# Báo cáo rà soát phiên bản cuối — MALARIA VISION AI

**Ngày rà soát:** 17/12/2026  
**Repository đích:** `https://github.com/mih49935-ui/MALARIA-VISION-AI` (nhánh `main`, chế độ **Private**, commit gốc `origin/main` hiện tại: `d826cce`)  
**Trạng thái Git:** Chưa `git add`, chưa `git commit`, chưa `git push` (chờ xác nhận của chủ đồ án).

---

## 1. Phạm vi & Nguyên tắc rà soát

- Kế thừa đầy đủ các thay đổi hợp lệ từ các bước trước (mở rộng Admin 13 mục, Quên mật khẩu `/forgot-password`, cập nhật gói cài đặt SQL `database/schema.sql`, `database/runtime.sql`, `database/README.md`).
- Giữ nguyên kiến trúc và số lượng chức năng: **13 mục User**, **10 mục Doctor**, **13 mục Admin** (tổng 36 mục điều hướng theo vai trò) và luồng **Quên mật khẩu 3 bước qua OTP (`/forgot-password`)**. Không còn chức năng quản lý hồ sơ bệnh nhân độc lập.
- Giữ nguyên mô hình **MobileNetV2**, **Grad-CAM** (`Conv_1`, `gradcam-v1`) và **Gemini AI** (chỉ giáo dục theo allowlist + consent); không huấn luyện lại mô hình.
- Không cấu hình Gmail SMTP thật, không gửi OTP thật, không triển khai cloud, không thay đổi database `MalariaAI_DB` chính.

---

## 2. Tính đồng bộ Frontend – Backend – API – SQL

### 2.1 Giao diện & API
- **Frontend (`frontend/src/`):**
  - `App.jsx` định tuyến `/login`, `/register`, `/forgot-password` (giữ đúng route khi chưa đăng nhập, đếm ngược OTP `MM:SS`, cooldown gửi lại `60s`, kiểm tra khớp mật khẩu và hiển thị lỗi tiếng Việt).
  - `UserLayout.jsx` (13 mục), `DoctorLayout.jsx` (10 mục), `AdminLayout.jsx` (13 mục, gồm `AdminOperations.jsx` cho 6 mục mở rộng).
- **Backend (`backend/`):**
  - Tổng **113** đường dẫn OpenAPI đã kiểm tra đồng bộ trên `demo_app.app`, gồm 4 endpoint `/api/auth/password-reset/{request,resend,verify,reset}` (`password_reset.py`) và 5 endpoint `/api/admin/operations/{analyses,review-requests,shares,chat-activity,models}` (`admin_operations.py`) cùng `/api/admin/dashboard` (`admin_monitoring.py`).
  - Không đăng ký router quản lý bệnh nhân `/api/patients`; `POST /api/ai/predict` từ chối metadata bệnh nhân với HTTP `422`.

### 2.2 Phân biệt 3 môi trường SQL Server
| Môi trường | Database | Số bảng nghiệp vụ | Số cột | Trạng thái `dbo.PasswordResetTokens` & quyền |
|---|---|---:|---:|---|
| **Hệ thống chính** | `MalariaAI_DB` | 16 (+ `dbo.sysdiagrams`) | 179 (+5 = 184) | Giữ nguyên, chưa chạy migration từ workspace này |
| **Môi trường Demo cô lập** | `MalariaAI_DB_DEMO` | 17 | 188 | Đã backup (`2026-12-17 00:03:52`) và tạo `dbo.PasswordResetTokens` (`2026-12-17 00:04:12`); login `malaria_demo_app` có `HAS_DBACCESS('MalariaAI_DB')=0` |
| **Gói cài đặt mới** | `MalariaAI_Package` | 17 | 188 | Tích hợp sẵn trong `database/schema.sql` và `database/runtime.sql` (**100 quyền** cho `malaria_backend_role`, đã kiểm chứng tạo mới và chạy lại idempotent trên database tạm) |

---

## 3. Cập nhật 11 tài liệu phục vụ Chương 3 & StarUML

Tất cả 11 tài liệu đã được rà soát, chuẩn hóa UTF-8 và cập nhật khớp với mã nguồn thực tế:

1. `BFD_SPEC.md`: Đầy đủ cây chức năng cổng chung + Quên mật khẩu + 13 User + 10 Doctor + 13 Admin (36 mục), loại bỏ quản lý bệnh nhân.
2. `USE_CASE_SPEC.md`: Bổ sung `UC-23` (Quên mật khẩu OTP + SMTP ngoài hệ thống), `UC-24` (Admin Operations chỉ đọc), giữ ghi chú bỏ `UC-04`.
3. `SEQUENCE_DIAGRAM_SPEC.md`: Bổ sung chi tiết `SD-16` (Quên mật khẩu 3 bước, HMAC-SHA256, giới hạn tần suất, Argon2id, thu hồi `AuthSessions`) và `SD-17` (Admin Operations).
4. `CLASS_DIAGRAM_SPEC.md`: Loại bỏ các tên file/lớp không tồn tại ở bản cũ (`errors.py`, `model_loader.py`), liệt kê đúng các lớp Python/Pydantic thực tế (`RollingLimit`, `RequestBodyLimit`, `Notice`, `EmailRequest`, `VerifyRequest`, `ResetRequest`, ...) và 17 thực thể SQL kèm bội số FK chính xác.
5. `DATABASE_DICTIONARY.md`: Bổ sung chi tiết bảng `dbo.PasswordResetTokens` (9 cột, `PK_PasswordResetTokens`, `CK_PasswordReset_Attempts`, `FK_PasswordReset_Users`, 2 index) và bảng so sánh `MalariaAI_DB` (16/179) với `MalariaAI_DB_DEMO` / `MalariaAI_Package` (17/188).
6. `SYSTEM_ARCHITECTURE_SPEC.md`: Đồng bộ phiên bản runtime, 113 API paths, 36 mục menu, kiến trúc phân tách 3 DB và các hạng mục `NOT TESTED`.
7. `AI_MODEL_SPEC.md`: Đối chiếu khớp `mobilenetv2_deep_evaluation.json` & `mobilenetv2_test_report.json`, giữ nguyên nguyên tắc không huấn luyện lại và liên kết báo cáo nghiệm thu mới.
8. `TESTING_SUMMARY.md`: Tổng hợp kết quả kiểm thử ngày 17/12/2026 (lint/build, SQL package 17/188/100, DB/API Quên mật khẩu 12/12, Playwright 9/9, OpenAPI/Admin Ops) cùng bằng chứng 21.5.1.
9. `REPORT_FIGURE_TABLE_INDEX.md`: Cập nhật danh mục Hình 1–30, Bảng 1–5, Phụ lục A–B khớp 17 thực thể, `SD-01`…`SD-17` và 36 mục theo vai trò.
10. `README.md`: Cập nhật mô tả 36 mục, Quên mật khẩu OTP, trạng thái fail-closed SMTP (`NOT TESTED` Gmail thật), phân biệt 3 database và liên kết tài liệu.
11. `SETUP_GUIDE.md`: Bổ sung `PasswordResetTokens` vào danh sách 17 bảng cài sạch, bổ sung biến SMTP / `PASSWORD_RESET_HMAC_KEY` trong mẫu cấu hình và lưu ý `MalariaAI_Package` vs `MalariaAI_DB_DEMO` vs `MalariaAI_DB`.

---

## 4. Kết quả kiểm thử tổng hợp (PASS / FAIL / NOT TESTED)

### PASS
1. **Frontend Lint & Production Build:** `npm run lint` (`oxlint`: `0` warnings, `0` errors trên 89 files); `npm run build` (`vite build`: thành công trong `11.09s`).
2. **Backend Syntax & Dependency Check:** `pip check` sạch (`No broken requirements found`); `py_compile` thành công cho các module `password_reset.py`, `admin_operations.py`, `admin_monitoring.py`, `main.py`, `rate_limits.py`, `demo_app.py`, `test_password_reset.py`.
3. **Gói cài đặt SQL sạch (`database/init_local.sql`, `schema.sql`, `runtime.sql`):** Chạy cài mới + chạy lại idempotent trên database tạm `MalariaAI_Package_*` thành công: **17 bảng**, **188 cột**, **100 quyền** cho `malaria_backend_role`; tài khoản runtime có `IS_MEMBER('malaria_backend_role')=1`, `IS_MEMBER('db_owner')=0`, `HAS_DBACCESS('MalariaAI_DB')=0`.
4. **DB/API Quên mật khẩu trên `MalariaAI_DB_DEMO` (`backend/test_password_reset.py`):** **PASS=12, FAIL=0** (chạy lại sau toàn bộ chỉnh sửa cuối): cô lập DB/login, fail-closed `503` khi thiếu SMTP, email không tồn tại trả `200` chung, HMAC-SHA256 `OtpHash`, `/resend` vô hiệu mã cũ, giới hạn `429` sau 3 lần/giờ/email, khóa OTP sau 5 lần nhập sai, từ chối OTP hết hạn, `/reset` băm Argon2id + thu hồi `AuthSessions` + chống dùng lại token + giữ nguyên `DoctorProfiles`, mock `smtplib.SMTP` STARTTLS, không in OTP/mật khẩu/token ra console.
5. **Đồng bộ OpenAPI & Admin Operations (`demo_app.app`):** **113** OpenAPI paths; 5 endpoint `/api/admin/operations/*`, `/api/admin/dashboard`, `/api/admin/users`, `/api/admin/doctors` trả HTTP `200` cho Admin, `401` khi chưa đăng nhập, `chat-activity` không trả `MessageContent`.
6. **Kiểm thử giao diện & hồi quy 36 mục (Playwright `frontend/_password_reset_playwright.mjs`):** **9/9 PASS** trên `http://127.0.0.1:5174` + `http://127.0.0.1:8001` (nút "Quên mật khẩu?" & truy cập trực tiếp `/forgot-password`, lỗi SMTP `503` tiếng Việt có dấu từ backend thật, đếm ngược OTP & cooldown, bước đặt lại mật khẩu, quay lại `/login`, giữ nguyên **13 User / 10 Doctor / 13 Admin**).
7. **Rà soát bảo mật & mã hóa UTF-8 trước commit:** `0` lỗi UTF-8, `0` ký tự hỏng `U+FFFD` trong mã nguồn và tài liệu; không có file `.env`, `.dpapi`, `.bak`, `.keras`, ảnh upload, dữ liệu cá nhân hay secret thật trong danh sách tệp được phép commit. *(Lưu ý: trình quét regex báo 1 dòng mẫu `GEMINI_API_KEY=<khóa Gemini riêng cho project DEMO>` trong `STEP_20_4_1_GEMINI_FIX_REPORT.md` — đây là văn bản hướng dẫn giả lập và file báo cáo bước cũ này nằm trong danh sách loại trừ khỏi commit).*

### FAIL
- **0 mục FAIL** trong các hạng mục đã kiểm thử.

### NOT TESTED
1. **Gửi OTP qua Gmail SMTP thật tới hộp thư thật:** Chưa thực hiện vì chủ đồ án chưa cấu hình thông tin Gmail SMTP / App Password (mới kiểm thử qua fixture in-memory và mock `smtplib.SMTP`).
2. **Gọi trực tiếp Gemini Developer API thật:** Chưa thực hiện trực tuyến (mới kiểm thử mock trong đợt hồi quy trước).
3. **Áp dụng migration `sql_server_password_reset_migration.sql` trên `MalariaAI_DB` chính:** Cố ý không thực hiện từ workspace này để bảo vệ dữ liệu chính.
4. **Triển khai cloud, tải đồng thời nhiều worker và kiểm thử trên thiết bị di động / trình duyệt Safari/Firefox vật lý.**

---

## 5. Danh sách phân loại file trước khi commit lên GitHub

### 5.1 Các file ĐƯỢC PHÉP commit (Recommended Stage List)

#### A. Mã nguồn ứng dụng & cấu hình mẫu (đã thay đổi / thêm mới)
- `backend/.env.example` *(chỉ chứa khóa mẫu rỗng, không có secret)*
- `backend/main.py`
- `backend/rate_limits.py`
- `backend/password_reset.py` *(mới)*
- `backend/admin_monitoring.py`
- `backend/admin_operations.py` *(mới)*
- `frontend/src/App.jsx`
- `frontend/src/App.css`
- `frontend/src/GradCAM.css`
- `frontend/src/Settings.css`
- `frontend/src/components/SharedSidebar.jsx`
- `frontend/src/components/SharedSidebar.css`
- `frontend/src/layouts/AdminLayout.jsx`
- `frontend/src/AdminDashboard.jsx`
- `frontend/src/AdminOperations.jsx` *(mới)*
- `frontend/src/AdminOperations.css` *(mới)*

#### B. Script SQL cài đặt & migration chuẩn
- `database/README.md`
- `database/schema.sql`
- `database/runtime.sql`
- `database/sql_server_password_reset_migration.sql` *(mới — chỉ chứa DDL tạo `dbo.PasswordResetTokens`)*

#### C. Bộ 11 tài liệu báo cáo & đặc tả StarUML + báo cáo rà soát cuối
- `README.md`
- `SETUP_GUIDE.md`
- `SYSTEM_ARCHITECTURE_SPEC.md`
- `BFD_SPEC.md`
- `USE_CASE_SPEC.md`
- `SEQUENCE_DIAGRAM_SPEC.md`
- `CLASS_DIAGRAM_SPEC.md`
- `DATABASE_DICTIONARY.md`
- `AI_MODEL_SPEC.md`
- `TESTING_SUMMARY.md`
- `REPORT_FIGURE_TABLE_INDEX.md`
- `PASSWORD_RESET_REPORT.md` *(mới)*
- `ADMIN_UPGRADE_REPORT.md` *(mới)*
- `FINAL_RELEASE_REVIEW_REPORT.md` *(mới — báo cáo này)*

*(Tùy chọn có thể kèm theo nếu muốn lưu bộ test tự động sạch: `backend/test_password_reset.py`, `frontend/_password_reset_playwright.mjs` — cả hai chỉ dùng dữ liệu fixture tổng hợp và tự dọn sau khi chạy).*

---

### 5.2 Các file CẦN LOẠI TRỪ khỏi commit GitHub

1. **Tệp bí mật, cấu hình cục bộ & môi trường Demo (đã bị `.gitignore` chặn):**
   - `backend/.env`, `backend/.env.sql-runtime.dpapi`, `.demo/`, `backend/demo_app.py`, `backend/demo_setup.py`, `database/seed_demo.sql`.
2. **Dữ liệu sao lưu DB, ảnh tải lên, dataset & trọng số AI (đã bị `.gitignore` chặn hoặc có chứa file nhị phân):**
   - `backups/`, `source_review_backups/`, `*.bak`, `backend/uploads/`, `ai_training/models/`, `*.keras`, `ai_training/tfds_data/`, `ai_training/outputs/mobilenetv2_trial_best.keras`, `MALARIA_VISION_AI_PRIVATE_SOURCE_HANDOFF.zip`, `MALARIA_VISION_AI_SQL_21.3.zip`.
3. **Thư viện phụ thuộc & bản build cục bộ (đã bị `.gitignore` chặn):**
   - `.venv/`, `backend/.venv/`, `frontend/node_modules/`, `frontend/dist/`, `__pycache__/`, `artifacts/`, `test.txt`.
4. **Kịch bản phụ trợ/debug nội bộ & báo cáo từng bước lịch sử (không đưa vào nhánh chính để giữ repository sạch như cấu trúc `d826cce`):**
   - `backend/_*.py`, `backend/grant_admin_local.py`, `backend/step18_*.py`, `backend/test_*.py` (các test bước cũ ngoài `test_password_reset.py`), `frontend/_*.mjs`, `frontend/test_*.mjs`, `frontend/step10-patient-full.spec.cjs` (diff chỉnh tay lịch sử).
   - Các script migration lịch sử đã tích hợp vào `schema.sql`: `database/sql_server_step18_*.sql`, `database/sql_server_step19_*.sql`.
   - Các báo cáo bước nội bộ cũ (`STEP_18_*`, `STEP_19_*`, `STEP_20_*`, `STEP_21_1_*`, `STEP_21_5_*`, `ADMIN_DOCTOR_USER_INTEGRATION_REPORT.md`, `AUTHSESSION_*`, `DEMO_AUTH_FIX_REPORT.md`, `DOT_1_*`, `FINAL_DEPLOYMENT_*`, `FINAL_PROJECT_AUDIT_*`, `FINAL_SECURITY_*`, `GIT_*`, `PERSONAL_ANALYSIS_*`, `SECURITY_*`, `SQL_SERVER_SECURITY_FIX_REPORT.md`, `THREE_ROLES_UPGRADE_PLAN.md`, `UI_REVIEW_REPORT.md`) và 2 diff lịch sử trên `GITHUB_READINESS_REPORT.md`, `TEST_REPORT.md`.

> **Lưu ý về file cũ trên `origin/main`:** Các file biểu đồ đánh giá cũ trong `ai_training/outputs/*.png` và `ai_training/outputs/model_evaluation_charts/*.png` đã có sẵn từ commit `61f0288`/`f65f4a9` trên `origin/main` (nên giữ repository ở chế độ **Private** như hiện tại).

---

## 6. Các vấn đề còn tồn tại & Mức độ sẵn sàng nộp bài

### Vấn đề tồn tại (lưu ý khi nghiệm thu / triển khai thực tế)
1. **Chưa cấu hình & kiểm thử Gmail SMTP thật (`NOT TESTED`):** Khi chạy cục bộ mà chưa điền `PASSWORD_RESET_EMAIL_MODE=smtp` và thông tin Gmail App Password vào `.env`/`.demo/.env`, API `/api/auth/password-reset/{request,resend}` sẽ trả HTTP `503` (thiết kế fail-closed để không giả vờ gửi email thành công và không lộ OTP ra console).
2. **Database `MalariaAI_DB` chính chưa có bảng `dbo.PasswordResetTokens`:** Nếu sử dụng chức năng Quên mật khẩu trên môi trường chính `MalariaAI_DB`, cần sao lưu đầy đủ trước khi chạy `database/sql_server_password_reset_migration.sql` và cấp quyền `SELECT, INSERT, UPDATE` tối thiểu cho tài khoản runtime (`malaria_backend_runtime`).
3. **Thư mục làm việc còn nhiều file untracked từ các bước trước:** Khi commit lên GitHub, **chỉ `git add` đúng danh sách mục 5.1** (không chạy `git add .` hoặc `git add -A`) để tránh đưa các file test/báo cáo bước cũ hoặc file diff lịch sử vào commit.
4. **Dịch vụ Demo hiện tại:** Sau đợt khởi động lại hệ thống giữa chừng, nếu muốn trình diễn trực tiếp website Demo (`http://127.0.0.1:5174`), cần khởi động lại hai tiến trình `uvicorn demo_app:app --port 8001` và `npm run dev -- --mode demo`.

### Đánh giá mức độ sẵn sàng nộp bài
- **Mức độ sẵn sàng:** **SẴN SÀNG CÓ ĐIỀU KIỆN (READY FOR PRIVATE ACADEMIC SUBMISSION)** — Toàn bộ mã nguồn ứng dụng, 36 mục chức năng theo 3 vai trò, luồng Quên mật khẩu, bộ SQL cài đặt sạch (`17 bảng / 188 cột / 100 quyền`) và 11 tài liệu báo cáo Chương 3 / StarUML đã đồng bộ, vượt qua toàn bộ kiểm tra lint/build/DB/API/Playwright trên môi trường cô lập, sạch secret và giữ nguyên repository Private. Điều kiện duy nhất để bật gửi OTP qua email thật khi trình diễn trực tuyến là điền thông tin Gmail SMTP App Password vào `.env`/`.demo/.env` cục bộ (và chạy migration trên `MalariaAI_DB` nếu trình diễn trên DB chính).

---

## 7. Cập nhật đồng bộ phiên bản cuối (25/12/2026)

- **Giao diện đăng nhập (`/login`):** Đã loại bỏ nút *"Quên mật khẩu?"* và khung `.forgot-link-row` khỏi `AuthScreen` (`frontend/src/App.jsx`), giữ nguyên 1 ô Email, 1 ô Mật khẩu, nút hiện/ẩn mật khẩu, bố cục khoảng cách `20px` cân đối; đồng thời giữ nguyên `PasswordRecovery`, route `/forgot-password`, API OTP backend (`backend/password_reset.py`) và chức năng đổi mật khẩu cá nhân.
- **Kiểm tra trên bản chính (`MalariaAI_DB`, cổng `8000` & `5173`):** Đạt `oxlint` (`0` errors/warnings), `vite build`, `py_compile` (33 module), `pip check`, kết nối read-only `MalariaAI_DB` (`16 bảng / 179 cột`), nạp `MobileNetV2` (`(None, 224, 224, 3)`), `/api/health` (`demo_mode: false`), `/docs` (`200`), và Playwright xác nhận `/login` tại `5173` & `8000` (Light & Dark, `1280×860` & `390×844`). Chi tiết xem [FINAL_SYNC_REPORT.md](FINAL_SYNC_REPORT.md).
