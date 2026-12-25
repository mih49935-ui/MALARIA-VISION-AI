# Báo cáo hoàn thiện chức năng Quên mật khẩu (MALARIA VISION AI)

## 1. Tổng quan công việc đã tiếp tục từ phiên trước

### Đã có từ phiên trước
- Tạo script migration `database/sql_server_password_reset_migration.sql` (bảng `dbo.PasswordResetTokens` cùng `PK_PasswordResetTokens`, `IX_PasswordReset_User`, `IX_PasswordReset_Expiry`, `CK_PasswordReset_Attempts`).
- Tạo bản sao lưu đầy đủ `MalariaAI_DB_DEMO_pre_PasswordReset_97a7173adfeb.bak` (ghi nhận trong `msdb.dbo.backupset` lúc `2026-12-17 00:03:52`) và áp dụng migration tạo bảng `dbo.PasswordResetTokens` trên `MalariaAI_DB_DEMO` lúc `2026-12-17 00:04:12`.
- Tạo module `backend/password_reset.py` với 4 endpoint `/api/auth/password-reset/{request,resend,verify,reset}`, tích hợp vào `backend/main.py`, cập nhật `backend/demo_app.py` và `backend/.env.example`.
- Bổ sung giao diện khởi đầu cho `PasswordRecovery` trong `frontend/src/App.jsx` và CSS trong `frontend/src/App.css`.

### Phần còn dang dở đã hoàn thiện trong phiên này
1. **Sửa lỗi chuyển hướng `/forgot-password`** (`frontend/src/App.jsx`):
   - `AppRouter` trước đó ép mọi route khác `/login` và `/register` quay về `/login` khi `authStatus === "unauthenticated"`, khiến người dùng bấm "Quên mật khẩu?" hoặc mở trực tiếp `/forgot-password` bị đẩy ngược về `/login`.
   - Đã cập nhật `AppRouter` để cho phép `/forgot-password` ở trạng thái chưa đăng nhập và chuyển hướng về trang chủ theo vai trò nếu người dùng đã đăng nhập.
2. **Hoàn thiện giao diện Quên mật khẩu 3 bước** (`frontend/src/App.jsx`, `frontend/src/App.css`):
   - Bước 1: Nhập email đã đăng ký, chuẩn hóa khoảng trắng đầu/cuối.
   - Bước 2: Hiển thị email nhận mã, **bộ đếm ngược thời gian hiệu lực OTP 5 phút** (`MM:SS`, cập nhật mỗi giây và vô hiệu hóa xác nhận khi hết hạn), **bộ đếm ngược gửi lại mã 60 giây**, nút "Sửa địa chỉ email" và ô nhập OTP 6 chữ số.
   - Bước 3: Nhập mật khẩu mới và xác nhận mật khẩu mới kèm nút ẩn/hiện mật khẩu, kiểm tra hợp lệ phía client, xử lý thông báo lỗi FastAPI 422 sang tiếng Việt có dấu (tránh `[object Object]`) và dọn timer chuyển hướng khi unmount.
3. **Hoàn thiện bảo mật thu hồi token & tài liệu** (`backend/password_reset.py`, `README.md`):
   - Khi đặt lại mật khẩu thành công tại `/api/auth/password-reset/reset`, ngoài token hiện tại, toàn bộ các bản ghi OTP/reset token còn tồn đọng của `UserID` đều bị vô hiệu hóa (`UsedAt`, `ResetTokenHash=NULL`, `ResetTokenExpiresAt=NULL`).
   - Sửa lỗi mã hóa UTF-8 (mojibake) và loại bỏ phần trùng lặp/lỗi thời trong `README.md`.

---

## 2. Cơ sở dữ liệu & Cô lập môi trường

- Database kiểm thử: `MalariaAI_DB_DEMO`
- SQL Login: `malaria_demo_app`
- Kiểm tra cô lập trực tiếp qua SQL Server:
  - `DB_NAME()` = `MalariaAI_DB_DEMO`
  - `ORIGINAL_LOGIN()` = `malaria_demo_app`
  - `HAS_DBACCESS('MalariaAI_DB')` = `0`
  - `IS_SRVROLEMEMBER('sysadmin')` = `0`, `IS_MEMBER('db_owner')` = `0`
- Bảng `dbo.PasswordResetTokens` đã tồn tại với đầy đủ cột (`ResetID`, `UserID`, `OtpHash`, `ExpiresAt`, `Attempts`, `UsedAt`, `ResetTokenHash`, `ResetTokenExpiresAt`, `CreatedAt`) và quyền `SELECT`, `INSERT`, `UPDATE` cho `malaria_demo_app`.
- Database chính `MalariaAI_DB` không bị truy cập hoặc chỉnh sửa.

---

## 3. Báo cáo kết quả kiểm thử (PASS / FAIL / NOT TESTED)

### PASS
1. **Kiểm tra cô lập & schema DEMO** (`MalariaAI_DB_DEMO`):
   - Xác nhận backup trước migration trong `msdb.dbo.backupset` (`2026-12-17 00:03:52`).
   - Xác nhận `dbo.PasswordResetTokens` tồn tại và phân quyền đúng cho `malaria_demo_app`.
2. **Frontend lint & build** (`frontend/`):
   - `npm run lint` (`oxlint`): `0 warnings`, `0 errors` trên 88 files.
   - `npm run build` (`vite build`): thành công trong `3.04s`.
3. **Kiểm thử DB/API bằng fixture cô lập** (`backend/test_password_reset.py` — **PASS=12, FAIL=0**):
   - Cô lập `MalariaAI_DB_DEMO` và `dbo.PasswordResetTokens`.
   - Từ chối an toàn (HTTP 503) khi chưa cấu hình SMTP, không tạo bản ghi token trong DB.
   - Email không tồn tại trả cùng thông báo chung (HTTP 200), không lộ trạng thái tài khoản.
   - `/request` tạo OTP 6 số, lưu dạng HMAC-SHA256 (`OtpHash`), không lưu plaintext.
   - `/resend` vô hiệu hóa OTP cũ trước khi phát hành OTP mới.
   - Giới hạn tần suất chặn lần gửi thứ 4/giờ theo email với HTTP 429 và header `Retry-After`.
   - Nhập sai OTP 5 lần tự động khóa mã (`UsedAt` được đánh dấu).
   - OTP hết hạn bị từ chối (HTTP 400) và vô hiệu hóa.
   - `/verify` trả `reset_token` dùng một lần; `/reset` cập nhật `PasswordHash` bằng Argon2id (`$argon2id$`), vô hiệu hóa `reset_token`, thu hồi toàn bộ phiên JWT trong `dbo.AuthSessions` (token cũ gọi `/api/auth/me` trả 401), ghi `Notifications` (`PASSWORD_CHANGED`) và `AuditLogs` (`PASSWORD_RESET`).
   - Đặt lại mật khẩu cho tài khoản `Doctor` giữ nguyên `Role` và `DoctorProfiles`.
   - Luồng `send_otp_smtp` qua STARTTLS được xác minh bằng mock `smtplib.SMTP` mà không gửi email thật.
   - Không có OTP, `reset_token` hoặc mật khẩu nào bị in ra stdout/stderr.
4. **Kiểm thử giao diện & hồi quy bằng Playwright** (`frontend/_password_reset_playwright.mjs` — **9/9 PASS** trên `127.0.0.1:5174` + `127.0.0.1:8001`):
   - Từ `/login` bấm "Quên mật khẩu?" chuyển sang `/forgot-password` và giữ nguyên trang (không bị redirect về `/login`).
   - Truy cập trực tiếp `/forgot-password` giữ nguyên trang khôi phục.
   - Gửi yêu cầu thật tới backend `8001` hiển thị đúng thông báo tiếng Việt có dấu về việc chưa cấu hình SMTP.
   - Bước 2 hiển thị email nhận mã, nút gửi lại có đếm ngược cooldown (`Gửi lại sau 60s`), đồng hồ đếm ngược hiệu lực OTP (`MM:SS`) chạy giảm theo thời gian thực.
   - Bước 3 kiểm tra khớp mật khẩu, hiển thị thông báo thành công và chuyển về `/login`.
   - Nút "← Quay lại đăng nhập" hoạt động không lỗi JavaScript.
   - Hồi quy 3 vai trò giữ nguyên cấu trúc: **User (13 mục)**, **Doctor (10 mục)**, **Admin (13 mục)**.

### FAIL
- Không có mục kiểm thử nào FAIL (`0`).

### NOT TESTED
- Gửi OTP qua **Gmail SMTP thật** tới hộp thư thật: chưa kiểm thử thực tế do môi trường chưa thiết lập thông tin Gmail SMTP và App Password trong `.demo/.env` / `.env` (theo đúng yêu cầu mục 12).
- Database chính `MalariaAI_DB`: không chạy migration hay kiểm thử ghi dữ liệu trực tiếp từ workspace này theo nguyên tắc cô lập.

---

## 4. Trạng thái dịch vụ DEMO

- **Frontend DEMO**: `http://127.0.0.1:5174` (đang chạy chế độ Vite `demo`, trỏ API `http://127.0.0.1:8001`).
- **Backend DEMO**: `http://127.0.0.1:8001` (`uvicorn demo_app:app`, `demo_mode: true`, kết nối `MalariaAI_DB_DEMO` qua `malaria_demo_app`).
- **Tài khoản `MalariaAI_DB_DEMO`**: giữ nguyên 6 tài khoản và `0` bản ghi dư thừa trong `dbo.PasswordResetTokens` sau khi dọn fixture.

---

## 5. Cập nhật đồng bộ giao diện đăng nhập (25/12/2026)
- Theo yêu cầu rà soát phiên bản cuối để chụp hình báo cáo đồ án, liên kết *"Quên mật khẩu?"* (`.forgot-link-row`) đã được loại bỏ khỏi giao diện `/login` (`AuthScreen` trong `frontend/src/App.jsx`).
- Toàn bộ component `PasswordRecovery`, route `/forgot-password`, API OTP (`/api/auth/password-reset/{request,resend,verify,reset}` trong `backend/password_reset.py`), đổi mật khẩu cá nhân (`/api/auth/change-password`) và gói SQL (`database/schema.sql`, `database/runtime.sql`, `database/sql_server_password_reset_migration.sql`) vẫn được giữ nguyên.
- Lưu ý: `MalariaAI_DB` chính vẫn giữ nguyên **16 bảng / 179 cột** (chưa áp dụng `sql_server_password_reset_migration.sql`); các kết quả kiểm thử DB/API OTP ở Mục 3 là bằng chứng thực hiện trên môi trường cô lập `MalariaAI_DB_DEMO` (ngày 17/12/2026).
