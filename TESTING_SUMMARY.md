# Tổng hợp bằng chứng kiểm thử — MALARIA VISION AI

Tài liệu tổng hợp kết quả kiểm thử trên phiên bản chính (25/12/2026) cùng bằng chứng kiểm thử cô lập trước đó (17/12/2026 và 15/12/2026) dùng cho Chương 3/Chương 4 báo cáo đồ án. Không tạo, sửa hoặc xóa dữ liệu thật trong `MalariaAI_DB` chính.

## 1. Kiểm thử phiên bản cuối trên dự án chính (25/12/2026)

| Hạng mục kiểm thử | Công cụ / Môi trường | Kết quả | Chi tiết xác nhận |
|---|---|---|---|
| Frontend lint & production build | `npm run lint` (`oxlint`), `npm run build` (`vite build`) | **PASS** | `0` warnings, `0` errors trên 89 files; build `frontend/dist` thành công (`18.93s`). |
| Cú pháp Backend & dependency | `py_compile`, `pip check` (`backend/.venv`) | **PASS** | `py_compile` đạt 33/33 module runtime; `pip check` trả `0 No broken requirements found`. |
| Kết nối `MalariaAI_DB` chính (read-only) | `db.get_connection()` (`malaria_backend_runtime`) | **PASS** | Đúng database `MalariaAI_DB`, **16 bảng / 179 cột** (`PasswordResetTokens=False`, chưa chạy migration). |
| Tải mô hình MobileNetV2 | `ai_inference.load_mobilenetv2_model()` | **PASS** | Tìm thấy `ai_training/models/malaria_mobilenetv2.keras`, nạp thành công `input_shape=(None, 224, 224, 3)`. |
| Dịch vụ chính & `/api/health`, `/docs` | `uvicorn main:app` (`8000`) & Vite (`5173`) | **PASS** | `/api/health` trả `{"status":"ok","service":"MALARIA VISION AI","demo_mode":false}`; `/docs` trả HTTP `200`. |
| Giao diện `/login` (5173 & 8000) | Playwright Chromium (`1280×860`, `390×844`, Light & Dark) | **PASS** | 1 ô Email, 1 ô Mật khẩu, nút hiện/ẩn mật khẩu hoạt động; không còn nút *"Quên mật khẩu?"*; khoảng cách form đồng đều `20px`; tab Đăng ký và `/forgot-password` giữ nguyên; `0` lỗi JS/Console. |
| Cấu trúc 36 mục điều hướng (mã nguồn) | Kiểm tra `UserLayout.jsx`, `DoctorLayout.jsx`, `AdminLayout.jsx` | **PASS** | Đủ **13 mục User, 10 mục Doctor, 13 mục Admin**; không có route `/user/patients`. |
| Thao tác ghi dữ liệu / đăng nhập trực tiếp trên `MalariaAI_DB` | — | **NOT TESTED** | Cố ý không tạo/sửa/xóa tài khoản hay bản ghi thật trên database chính (đã kiểm chứng đầy đủ trên môi trường cô lập ở bảng mục 2 & 3). |

## 2. Kết quả kiểm thử trên môi trường cô lập (17/12/2026)

| Hạng mục kiểm thử | Công cụ / Script | Kết quả | Phạm vi xác nhận |
|---|---|---|---|
| Frontend lint & production build | `npm run lint` (`oxlint`), `npm run build` (`vite build`) | **PASS** | `0` warnings, `0` errors trên 88 files; build thành công `frontend/dist` (`3.04s`). |
| Gói cài đặt SQL sạch | `database/init_local.sql`, `schema.sql`, `runtime.sql` | **PASS** | Cài và chạy lại idempotent trên database tạm `MalariaAI_Package_*`: **17 bảng**, **188 cột**, **100 quyền** cho `malaria_backend_role`; role runtime xác nhận `IS_MEMBER('malaria_backend_role')=1`, `db_owner=0`, `HAS_DBACCESS('MalariaAI_DB')=0`. |
| Quên mật khẩu DB/API (fixture cô lập) | `backend/test_password_reset.py` | **PASS (12/12)** | Cô lập `MalariaAI_DB_DEMO`; fail-closed `503` khi thiếu SMTP; email lạ trả `200` chung; OTP lưu HMAC-SHA256; `/resend` vô hiệu mã cũ; giới hạn `429` sau 3 lần/giờ/email; khóa mã sau 5 lần nhập sai; từ chối mã hết hạn; `/reset` băm Argon2id, thu hồi `AuthSessions`, chống dùng lại token, giữ nguyên `DoctorProfiles`; mock `smtplib.SMTP` STARTTLS; không in OTP/mật khẩu ra console. |
| Giao diện Quên mật khẩu & hồi quy 36 mục | `frontend/_password_reset_playwright.mjs` | **PASS (9/9)** | `/login` → `/forgot-password` và truy cập trực tiếp không bị redirect sai; hiển thị lỗi SMTP `503` tiếng Việt có dấu từ backend `8001`; bước 2 hiển thị email, cooldown gửi lại `60s`, đếm ngược hiệu lực OTP `MM:SS`; bước 3 xác nhận mật khẩu và quay về `/login`; giữ nguyên **13 mục User, 10 mục Doctor, 13 mục Admin**. |
| Đồng bộ OpenAPI & Admin mở rộng | TestClient trên `demo_app.app` + `MalariaAI_DB_DEMO` | **PASS** | **113** OpenAPI paths; đủ 4 endpoint `/api/auth/password-reset/*` và 5 endpoint `/api/admin/operations/*`; kiểm tra HTTP `200` với Admin, `401` khi chưa đăng nhập, và `chat-activity` không trả `MessageContent`. |
| Mở rộng Admin (đợt nâng cấp trước) | `ADMIN_UPGRADE_REPORT.md` | **PASS** | Dashboard + 13 trang Admin mở qua trình duyệt không lỗi console/4xx/5xx; xuất CSV tổng hợp; kiểm tra phân quyền User/Doctor trả `403`. |
| Gửi Gmail SMTP thật | — | **NOT TESTED** | Chưa thiết lập Gmail SMTP và App Password trong `.env`/`.demo/.env` (theo đúng phạm vi bàn giao). |
| Gọi Gemini Developer API thật | — | **NOT TESTED** | Chỉ kiểm thử bằng mock trong `test_gemini_mock_2144.py` / `test_removal_2151a.py`. |
| Triển khai cloud & tải đồng thời lớn | — | **NOT TESTED** | Chưa triển khai cloud, chưa benchmark nhiều worker/thiết bị di động vật lý. |

---

## 3. Bằng chứng hồi quy nền tảng (21.5.1A & 21.5.1B–C · 15/12/2026)

- **Nghiệm thu 21.5.1B & 21.5.1C** ([STEP_21_5_1C_REGRESSION_REPORT.md](STEP_21_5_1C_REGRESSION_REPORT.md)): **136 mục, 132 PASS, 0 FAIL, 4 NOT TESTED** (23 nhóm tích hợp SQL cô lập, 102 ca Playwright Chromium có ảnh tại `1440px` và `360px`, 7 kiểm tra kỹ thuật).
- **Loại bỏ quản lý bệnh nhân độc lập 21.5.1A** (`backend/test_removal_2151a.py`):
  - **PASS**: Đăng ký, đăng nhập, đăng xuất, sửa tên, đổi mật khẩu, vô hiệu phiên; truy cập chéo User/Doctor/Admin; `/api/patients` không còn được đăng ký (`404`); gửi metadata bệnh nhân khi `/api/ai/predict` bị từ chối (`422`); phân tích mới gắn `UserID` và để `NULL` 6 cột `Patient*`; MobileNetV2 + Grad-CAM + PDF/Excel/CSV + thống kê + yêu cầu xem xét + tin nhắn + thông báo + đánh giá mô hình.
  - **NOT TESTED**: Dữ liệu bệnh nhân thật, thiết bị di động thật, cloud, Gemini API thật, Gmail SMTP thật.

---

## 4. Số liệu hiệu năng tham khảo lịch sử (loopback/fixture)

Từ đợt đo trước bước thay đổi giao diện cuối (`test_step20_3_performance.py`, không phải cam kết SLA):
- Cold prediction (gồm nạp checkpoint MobileNetV2): `11,962 ms`
- Warm prediction (4 lượt): `97–115 ms` (median `113 ms`)
- Sinh Grad-CAM median: `1,550 ms`; đọc lại overlay cached median: `44 ms`
- Chi tiết lịch sử: `39–41 ms`; xuất PDF: `152–171 ms`; thống kê: `31–35 ms`

Chi tiết đầy đủ trạng thái phát hành xem tại [FINAL_RELEASE_REVIEW_REPORT.md](FINAL_RELEASE_REVIEW_REPORT.md) và [PASSWORD_RESET_REPORT.md](PASSWORD_RESET_REPORT.md).
