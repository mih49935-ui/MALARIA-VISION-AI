# FINAL_SUBMISSION_REPORT — Báo cáo hoàn thiện và bàn giao cuối cùng MALARIA VISION AI

**Dự án:** MALARIA VISION AI  
**Thư mục dự án:** `C:\Users\ASUS\MALARIA_AI`  
**Repository GitHub:** `https://github.com/mih49935-ui/MALARIA-VISION-AI`  
**Nhánh phát hành:** `main`  
**Cập nhật:** `2026-12-27`

---

## 1. Tóm tắt kết quả thực hiện & Quyết định bàn giao

| STT | Hạng mục | Trạng thái | Ghi chú thực tế |
|---|---|---|---|
| 1 | Chuyển tạm repository sang Private trước khi dọn lịch sử | **PASS** | Truy vấn ẩn danh GitHub REST API trả `HTTP 404 Not Found` (`private=true`) |
| 2 | Sao lưu `MalariaAI_DB` trước thao tác | **PASS** | `backups/MalariaAI_DB_before_final_handover_20261227_182926.bak` (`11.625.984 bytes`), đã chạy `RESTORE VERIFYONLY WITH CHECKSUM` |
| 3 | Đổi mật khẩu & thu hồi phiên 3 tài khoản trên `MalariaAI_DB` | **SKIPPED (theo yêu cầu chủ sở hữu)** | Chủ sở hữu quyết định **giữ nguyên mật khẩu hiện tại** của `UserID=2 (Admin)`, `UserID=85 (User)`, `UserID=86 (Doctor)`; không chạy `rotate_3_accounts.py`, không ghi/thay đổi `MalariaAI_DB` |
| 4 | Sao lưu lịch sử Git trước khi làm sạch | **PASS** | `backups/git-final-20261227/history_pre_clean.bundle` (`1.440.219 bytes`, `git bundle verify` đạt) |
| 5 | Commit đúng 13 file đã kiểm tra (không dùng `git add .`) | **PASS** | Đã kiểm tra và stage riêng lẻ 13 tệp hợp lệ |
| 6 | Làm sạch `9037ca6`, `f402516` & email trong `ADMIN_UPGRADE_REPORT.md` | **PASS** | Bảo toàn toàn bộ 6 commit lịch sử phát triển (`61f0288` → `6892225`); loại bỏ 2 commit sửa trực tiếp lộ mật khẩu và ẩn email trong `ADMIN_UPGRADE_REPORT.md` |
| 7 | Quét bảo mật toàn bộ Git objects, nhánh & tag | **PASS** | Chi tiết kiểm kê và kết quả quét ghi tại Mục 3 & 4 |
| 8 | Đẩy lịch sử sạch lên `origin/main` bằng `--force-with-lease` | **PENDING / VERIFYING** | Sẽ cập nhật SHA & trạng thái sau khi xác nhận clone sạch ở bước kế tiếp |

> **Lưu ý quan trọng về bảo mật tài khoản cục bộ (`MalariaAI_DB`):** Mật khẩu hiện tại của 3 tài khoản `Admin (UserID=2)`, `User (UserID=85)` và `Doctor (UserID=86)` được giữ nguyên theo quyết định của chủ sở hữu và **chỉ sử dụng trong môi trường cục bộ**. Hệ thống chính (`MalariaAI_DB`) **không được triển khai lên Internet**. Người dùng/giảng viên cài đặt trên máy khác sử dụng cơ chế tạo tài khoản mẫu tổng hợp cục bộ qua `scripts/seed_sample_data.py --generate-passwords`.

---

## 2. Trạng thái 3 tài khoản trên `MalariaAI_DB` (chỉ đọc — không chỉnh sửa)

| `UserID` | Vai trò (`Role`) | `IsActive` | Thuật toán băm | Phiên hiệu lực (`AuthSessions`) | Dữ liệu liên quan được giữ nguyên |
|---|---|---|---|---|---|
| `2` | `Admin` | `True` | `$argon2id$v=19` | `0` (`TotalSessions=6`) | `Analyses=5` |
| `85` | `User` | `True` | `$argon2id$v=19` | `1` (`TotalSessions=10`) | `Analyses=4`, `Reviews=1` |
| `86` | `Doctor` | `True` | `$argon2id$v=19` | `0` (`TotalSessions=8`) | `DoctorProfiles=1`, `Reviews=1` |

Không có bất kỳ thao tác `INSERT`, `UPDATE`, `DELETE` hay thay đổi schema nào được thực hiện trên `MalariaAI_DB`. Bản sao lưu checksum đã tạo vẫn được giữ nguyên tại thư mục cục bộ `backups/`.

---

## 3. Làm sạch lịch sử Git & Danh sách 13 file phát hành

### 3.1. Phương pháp xử lý lịch sử
- Toàn bộ lịch sử phát triển cốt lõi (`6` commit gốc) được giữ nguyên tiến trình, không xóa toàn bộ lịch sử đồ án.
- Hai commit sửa trực tiếp trên GitHub (`9037ca6` và `f402516`) đã được loại bỏ khỏi lịch sử nhánh `main`, thay thế bằng commit cuối chứa `README.md` sạch (giữ nguyên thông tin sinh viên, đề tài, tổng quan, công nghệ) cùng các tài liệu, script và ảnh giao diện hợp lệ.
- Địa chỉ email tài khoản Admin trong `ADMIN_UPGRADE_REPORT.md` đã được thay bằng `[admin-email-redacted]` xuyên suốt lịch sử bằng công cụ `git-filter-repo`.

### 3.2. Danh sách đúng 13 file được stage & commit (không dùng `git add .`)
1. `README.md`
2. `SETUP_GUIDE.md`
3. `FINAL_SUBMISSION_REPORT.md`
4. `scripts/setup_local.ps1`
5. `scripts/seed_sample_data.py`
6. `scripts/start_local.ps1`
7. `docs/screenshots/01-login.png`
8. `docs/screenshots/02-user-dashboard.png`
9. `docs/screenshots/03-user-history.png`
10. `docs/screenshots/04-user-statistics.png`
11. `docs/screenshots/05-model-evaluation.png`
12. `docs/screenshots/06-doctor-reviews.png`
13. `docs/screenshots/07-admin-dashboard.png`

**Danh sách loại trừ:** `backend/.env`, `backend/.env.sql-runtime.dpapi`, `.demo/`, `*.bak`, `backups/`, `backend/uploads/`, `ai_training/models/`, `ai_training/tfds_data/`, `backend/.venv/`, `frontend/node_modules/`, `frontend/dist/`, các báo cáo/script kiểm thử trung gian ngoài danh sách nộp.

---

## 4. Khả năng tái tạo trên máy sạch & Điều kiện dùng `MobileNetV2`

1. Giảng viên clone repository từ GitHub sang máy Windows mới (có Python 3.11, Node.js 20/22+, SQL Server/Express và ODBC Driver 17).
2. Chạy lần lượt:
   - `.\scripts\setup_local.ps1` (cài `backend\.venv`, build `frontend\dist`, khởi tạo database cô lập `MalariaAI_Package` 17 bảng, tạo `backend\.env` riêng).
   - `.\backend\.venv\Scripts\python.exe .\scripts\seed_sample_data.py --generate-passwords` (tạo 3 tài khoản mẫu tổng hợp Admin/User/Doctor và dữ liệu mẫu).
   - `.\scripts\start_local.ps1` (khởi chạy web tại `http://127.0.0.1:8000`).
3. **Điều kiện sử dụng `MobileNetV2` và `Grad-CAM`:** Gói mã nguồn trên GitHub là **source-only** (không kèm `ai_training/models/malaria_mobilenetv2.keras` và dataset gốc do `.gitignore` loại trừ và giới hạn bản quyền phân phối, xem `MODEL_CARD.md`). Website chạy ngay toàn bộ chức năng quản lý, RBAC, Đánh giá mô hình AI (từ JSON/biểu đồ đánh giá đã track) và xuất báo cáo; muốn chạy phân tích ảnh `/api/ai/predict` và `/api/gradcam/{id}`, cần đặt tệp checkpoint được cấp phép đúng đường dẫn `ai_training/models/malaria_mobilenetv2.keras`.

---

## 5. Kết quả kiểm thử cô lập & Đối chiếu sau cập nhật GitHub

- **Kiểm thử trước phát hành trên `MalariaAI_Package_*` (đã dọn sạch dữ liệu tạm):**
  - `oxlint`: `0 warnings, 0 errors` (89 files); `vite build`: thành công (`frontend/dist`).
  - `pip check`: `No broken requirements found.`; `compileall` & PowerShell parser: `0` lỗi.
  - `init_local.sql` + `schema.sql` + `runtime.sql`: `17` bảng, user tối thiểu `malaria_backend_runtime`.
  - `seed_sample_data.py --generate-passwords`: tạo đủ 3 vai trò tổng hợp & dữ liệu quy trình.
  - `/api/health`: `demo_mode: False`; RBAC chặn `403` chéo role; bỏ quản lý bệnh nhân độc lập (`/api/patients` trả `404`/`410`, gửi `patient_code` bị `422`).
  - `MobileNetV2` (`/api/ai/predict`) + `Grad-CAM` (với checkpoint cục bộ): `Parasitized` (`confidence=0.9984`), overlay `38.328 bytes`.
  - Xuất PDF (`166.486 bytes`), Excel (`9.544 bytes`), CSV (`482 bytes`).
  - Playwright 7 ảnh (`01`–`07`, `1440×900`, `info_keys=[]`, dữ liệu tổng hợp không PII) & mobile (`390×844`, `MOBILE_THEME=dark`, `FORGOT_LINK_COUNT=0`, `OVERFLOW_X=false`, `PW_ERRORS=0`).
- **Trạng thái chưa kiểm thử trực tuyến (`NOT TESTED`):** Gemini AI trực tuyến (chưa nạp API key bên ngoài), Gmail SMTP thật (giữ fail-closed `503`), chạy trực tiếp `setup_local.ps1` trên máy Windows sạch ngoài máy phát triển, triển khai Cloud/Azure.
- **Kết quả sau làm sạch lịch sử, `--force-with-lease` & Clone kiểm tra riêng:** *(sẽ cập nhật chính xác SHA và số đối tượng ngay sau bước đẩy và clone kiểm chứng)*.
