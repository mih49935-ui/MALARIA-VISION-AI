# MALARIA VISION AI

## 🔗 Liên kết hệ thống


- **Website Demo:** [Truy cập MALARIA VISION AI](https://malaria-vision-ai.onrender.com)
- **Mã nguồn GitHub:** https://github.com/mih49935-ui/MALARIA-VISION-AI
- **Mã nguồn triển khai:** [Render Deployment](https://github.com/mih49935-ui/MALARIA-VISION-AI/tree/render-deploy)
- **Trạng thái triển khai:** Đã triển khai trực tuyến trên Render (ReactJS + FastAPI + PostgreSQL + MobileNetV2 + Gemini AI). Các chức năng AI đang được kiểm thử độ ổn định.

> Lưu ý: Website sử dụng máy chủ miễn phí nên lần truy cập đầu tiên có thể mất từ 50 giây trở lên. Hệ thống phục vụ mục đích học tập và nghiên cứu, không thay thế chẩn đoán y tế.


## 🔑 Tài khoản mẫu cục bộ (không công khai mật khẩu thật)

> **Lưu ý bảo mật:** Không lưu hoặc công khai mật khẩu thật lên GitHub. Script `scripts/seed_sample_data.py --generate-passwords` tạo 3 tài khoản dữ liệu tổng hợp trên database riêng `MalariaAI_Package` với mật khẩu ngẫu nhiên chỉ in một lần trên terminal của người cài đặt:

| Vai trò | Email mẫu cục bộ (`MalariaAI_Package`) | Cách tạo mật khẩu an toàn |
|---|---|---|
| Admin | `admin.sample@example.com` | Tự sinh ngẫu nhiên khi chạy `Abc@12345` |

| Doctor | `doctor.sample@example.com` | Tự sinh ngẫu nhiên khi chạy `Abc@12345` |

---

## Thông tin dự án

- **Sinh viên:** Huỳnh Thị Bé Mị
- **MSSV:** 237561
- **Lớp:** DH23TIN09
- **Môn:** Đồ án 2
- **GVHD:** Trần Văn Thiện
- **Trường:** Đại học Nam Cần Thơ

## Tổng quan

MALARIA VISION AI là hệ thống website ứng dụng trí tuệ nhân tạo hỗ trợ phát hiện ký sinh trùng sốt rét qua ảnh hiển vi.

Hệ thống sử dụng mô hình MobileNetV2 để phân loại ảnh tế bào máu, kết hợp Grad-CAM để trực quan hóa kết quả phân tích và Gemini AI để hỗ trợ giải đáp thông tin.

## Công nghệ sử dụng

- Frontend: React, Vite.
- Backend: Python, FastAPI.
- Database: Microsoft SQL Server.
- Artificial Intelligence: TensorFlow, Keras, MobileNetV2.
- Explainable AI: Grad-CAM.
- AI Assistant: Google Gemini.
- Authentication: JWT, Argon2id, RBAC.
- Version Control: Git, GitHub.

Ứng dụng đồ án hỗ trợ quan sát và phân loại ảnh tế bào máu bằng MobileNetV2, kèm bản đồ nhiệt Grad-CAM để minh họa vùng ảnh tác động đến dự đoán. Hệ thống gồm 3 không gian làm việc theo vai trò **User (13 mục)**, **Doctor (10 mục)**, **Admin (13 mục)** cùng luồng **Quên mật khẩu qua OTP (`/forgot-password`)**, được xây dựng phục vụ học tập và trình bày đồ án.

> **Giới hạn:** Đây là phần mềm nghiên cứu học tập, không phải thiết bị y tế, không thay thế chẩn đoán hoặc tư vấn của chuyên gia. Kết quả AI có thể sai và không được dùng làm căn cứ điều trị.

## Chức năng chính

- **Xác thực & tài khoản:** Đăng ký (`User`/`Doctor`), đăng nhập (`/login` gồm 1 ô Email, 1 ô Mật khẩu, nút hiện/ẩn mật khẩu; đã bỏ nút *"Quên mật khẩu?"* khỏi giao diện đăng nhập), đăng xuất (thu hồi phiên `AuthSessions`), đổi mật khẩu trong tài khoản cá nhân. Thành phần `PasswordRecovery`, route `/forgot-password` và API OTP backend (`/api/auth/password-reset/*`) vẫn được giữ lại.
- **User (13 mục):** Tổng quan, Phân tích ảnh tế bào máu (MobileNetV2, gắn `UserID` cá nhân, không còn chức năng quản lý hồ sơ bệnh nhân độc lập), Kết quả phân tích & Grad-CAM (`Conv_1`), Lịch sử phân tích (tìm/lọc/xóa/xuất), Thống kê & xuất PDF/Excel/CSV, Tìm bác sĩ, Yêu cầu bác sĩ xem xét (kèm chia sẻ có đồng ý), Hỏi đáp với bác sĩ, Trợ lý AI giáo dục (Gemini allowlist + consent), Đánh giá mô hình AI, Thông báo, Tài khoản cá nhân, Cài đặt.
- **Doctor (10 mục):** Tổng quan, Hồ sơ chuyên môn, Trạng thái xác minh/xét duyệt, Yêu cầu xem xét AI, Kết quả được chia sẻ, Nhận xét chuyên môn (lưu nháp/gửi chính thức), Hỏi đáp người dùng, Thông báo, Tài khoản cá nhân, Cài đặt.
- **Admin (13 mục):** Tổng quan (KPI & giám sát dịch vụ), Quản lý người dùng, Quản lý bác sĩ (xét duyệt theo `revision`), 6 mục giám sát vận hành chỉ đọc (*Ca phân tích AI, Yêu cầu xem xét, Kết quả chia sẻ, Hoạt động hỏi đáp, Mô hình AI, Thống kê & báo cáo* — không lộ ảnh, đường dẫn file, nội dung chat hay nhận xét chuyên môn), Nhật ký hệ thống, Bảo mật, Thông báo, Cài đặt tài khoản.

## Kiến trúc

- **Frontend:** React 19, Vite 8, Recharts 3, Lucide React.
- **Backend:** Python 3.11, FastAPI, Pydantic 2, PyJWT, `pwdlib` (Argon2id), HMAC-SHA256 OTP.
- **Database:** Microsoft SQL Server (`pyodbc`).
  - **`MalariaAI_DB` (chính, giữ nguyên):** 16 bảng nghiệp vụ / 179 cột (+ `dbo.sysdiagrams`), chưa chạy migration `PasswordResetTokens` từ workspace này.
  - **`MalariaAI_DB_DEMO` (Demo cô lập):** 17 bảng nghiệp vụ / 188 cột (đã áp dụng migration `dbo.PasswordResetTokens` sau khi sao lưu đầy đủ).
  - **`MalariaAI_Package` (`database/schema.sql` bản cài mới):** 17 bảng / 188 cột, `database/runtime.sql` cấp 100 quyền tối thiểu cho `malaria_backend_role`.
- **AI:** TensorFlow/Keras `MobileNetV2` + `Grad-CAM` cục bộ; `Gemini Developer API` (tùy chọn).
- **Báo cáo:** ReportLab (PDF), OpenPyXL (`.xlsx`), CSV an toàn chống formula injection.

```text
Trình duyệt
    │
    ├── React + Vite (13 User / 10 Doctor / 13 Admin + /forgot-password)
    │       └── REST API (113 OpenAPI paths), xác thực Bearer JWT
    │
    └── FastAPI
            ├── SQL Server (pyodbc — MalariaAI_DB / MalariaAI_DB_DEMO / MalariaAI_Package)
            ├── MobileNetV2 + Grad-CAM (khi có artifact được cấp phép)
            ├── Gemini Developer API (tùy chọn, allowlist + consent)
            ├── SMTP Mail Server (tùy chọn cho OTP; fail-closed 503 khi chưa cấu hình)
            └── PDF / Excel / CSV
```

## Khôi phục mật khẩu & Email SMTP

- Trên giao diện đăng nhập `/login` (`AuthScreen`), nút *"Quên mật khẩu?"* và khung chứa nút đã được loại bỏ để đồng bộ giao diện báo cáo; tuy nhiên component `PasswordRecovery`, route `/forgot-password` và các endpoint backend `/api/auth/password-reset/{request,resend,verify,reset}` vẫn được giữ nguyên. Chức năng đổi mật khẩu trong tài khoản cá nhân (`PUT /api/auth/change-password`) hoạt động bình thường.
- OTP 6 chữ số có hiệu lực **5 phút**, bảo vệ bằng **HMAC-SHA256** (`OtpHash`), tối đa **5 lần nhập sai**, giới hạn gửi lại 3 lần/giờ/email và 10 lần/giờ/IP; `reset_token` dùng một lần hạn **10 phút**; mật khẩu mới lưu bằng **Argon2id** và thu hồi toàn bộ phiên JWT cũ trong `dbo.AuthSessions`.
- Không in OTP hoặc mật khẩu ra console/log.
- **Trạng thái SMTP:** Hệ thống mặc định **fail-closed (HTTP 503)** khi chưa cấu hình SMTP. Toàn bộ kịch bản DB/API/UI Quên mật khẩu đã kiểm thử đạt trên môi trường Demo cô lập với fixture và mock `smtplib.SMTP`; **gửi Gmail SMTP thật chưa kiểm thử trực tuyến** do chưa cấu hình App Password trong `.env`/`.demo/.env`. Khi cần bật thật, thiết lập `PASSWORD_RESET_EMAIL_MODE=smtp`, `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_FROM`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_STARTTLS=true`, `SMTP_USE_SSL=false` trong `.env` cục bộ (không commit).

## Giao diện hệ thống (ảnh chụp thực tế từ dữ liệu mẫu tổng hợp)

Tất cả ảnh dưới đây được chụp tự động bằng Playwright trên môi trường cô lập `MalariaAI_Package` với dữ liệu tổng hợp (`Quản trị viên Mẫu`, `Người dùng Mẫu`, `BS. Bác sĩ Mẫu` — không chứa thông tin cá nhân hoặc ảnh y tế thật):

### 1. Đăng nhập hệ thống (`/login`)
![Màn hình đăng nhập](docs/screenshots/01-login.png)

### 2. Không gian Người dùng — Tổng quan, Lịch sử, Thống kê & Đánh giá mô hình AI
![Tổng quan Người dùng](docs/screenshots/02-user-dashboard.png)
![Lịch sử phân tích](docs/screenshots/03-user-history.png)
![Thống kê phân tích](docs/screenshots/04-user-statistics.png)
![Đánh giá mô hình MobileNetV2](docs/screenshots/05-model-evaluation.png)

### 3. Không gian Bác sĩ — Tiếp nhận & Xem xét yêu cầu AI
![Danh sách yêu cầu xem xét AI của Bác sĩ](docs/screenshots/06-doctor-reviews.png)

### 4. Không gian Quản trị viên — Giám sát tổng quan & Phân quyền
![Tổng quan Quản trị viên](docs/screenshots/07-admin-dashboard.png)

## Bắt đầu & Cài đặt

### Chạy nhanh bằng script tự động (Windows)

```powershell
# 1. Cài đặt venv Backend, build Frontend, khởi tạo database MalariaAI_Package & backend/.env
.\scripts\setup_local.ps1

# 2. (Tùy chọn) Tạo 3 tài khoản mẫu tổng hợp (Admin / User / Doctor) với mật khẩu ngẫu nhiên
.\backend\.venv\Scripts\python.exe .\scripts\seed_sample_data.py --generate-passwords

# 3. Khởi chạy hệ thống tại http://127.0.0.1:8000 (giao diện + API /docs)
.\scripts\start_local.ps1
```

Hướng dẫn chi tiết cài đặt thủ công trên Windows nằm tại [SETUP_GUIDE.md](SETUP_GUIDE.md). Hướng dẫn tạo schema và tài khoản runtime nằm tại [database/README.md](database/README.md).

- Bản cài mới dùng database riêng `MalariaAI_Package`. Tuyệt đối không chạy script cài đặt, migration hoặc kiểm thử ghi dữ liệu trên `MalariaAI_DB` chính.
- Các tệp `.env.example` chỉ là mẫu; điền secret riêng cục bộ và không commit `.env`, `.demo/`, tệp `.dpapi`, sao lưu `.bak`, dataset hay model weights.

## Phương án xem nhanh & Triển khai trực tuyến

| Tiêu chí | Bản giới thiệu tĩnh (GitHub Pages — Miễn phí) | Website đầy đủ chức năng (Cloud / VM) | Cài đặt cục bộ tự động (Khuyến nghị chấm đồ án) |
|---|---|---|---|
| **Thành phần chạy** | HTML/CSS/ảnh giao diện tĩnh (`docs/`) | React + FastAPI + TensorFlow/MobileNetV2 + SQL Server | Toàn bộ React + FastAPI + SQL Server + MobileNetV2 |
| **Chi phí** | 0 VNĐ | Cần cloud ~2 GB RAM cho TensorFlow + Azure SQL / managed SQL | 0 VNĐ trên Windows cục bộ |
| **Phân tích ảnh AI / Đăng nhập SQL** | Không chạy được (chỉ xem giao diện & tài liệu) | Có (nếu bổ sung font Linux cho PDF & xác minh bản quyền weight) | Có đầy đủ (bao gồm Grad-CAM & xuất PDF/Excel/CSV) |
| **Rủi ro bảo mật / bản quyền** | An toàn (không lộ DB chính, không chứa `.keras`/dataset) | Cần rà soát giấy phép phân phối trọng số trước khi đưa lên server công cộng | An toàn (tách biệt hoàn toàn `MalariaAI_DB` chính) |

## Mô hình, dữ liệu và giới hạn quyền sử dụng

Gói mã nguồn trên GitHub không kèm dataset, ảnh mẫu, pretrained weights, checkpoint `.keras`, ảnh upload, database backup hoặc các tệp kết quả đánh giá. Citation không đồng nghĩa giấy phép phân phối; xem chi tiết tại [MODEL_CARD.md](MODEL_CARD.md), [DATASET_CITATION.md](DATASET_CITATION.md), [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) và [SBOM.spdx.json](SBOM.spdx.json).

## Tài liệu báo cáo & đặc tả

- [Hướng dẫn cài đặt cục bộ](SETUP_GUIDE.md) và [Gói SQL cài đặt](database/README.md)
- [Đặc tả kiến trúc hệ thống](SYSTEM_ARCHITECTURE_SPEC.md)
- [Đặc tả BFD](BFD_SPEC.md), [Use Case](USE_CASE_SPEC.md), [Sequence Diagram](SEQUENCE_DIAGRAM_SPEC.md), [Class Diagram](CLASS_DIAGRAM_SPEC.md)
- [Từ điển dữ liệu SQL Server](DATABASE_DICTIONARY.md)
- [Đặc tả mô hình AI](AI_MODEL_SPEC.md) và [Model Card](MODEL_CARD.md)
- [Tổng hợp kiểm thử](TESTING_SUMMARY.md), [Báo cáo Quên mật khẩu](PASSWORD_RESET_REPORT.md), [Báo cáo rà soát phiên bản cuối](FINAL_RELEASE_REVIEW_REPORT.md)
- [Chỉ mục hình, bảng và phụ lục báo cáo](REPORT_FIGURE_TABLE_INDEX.md)

## Trạng thái repository

Repository `https://github.com/mih49935-ui/MALARIA-VISION-AI` phục vụ nộp Đồ án 2 qua GitHub (chủ sở hữu kiểm soát chế độ Public/Private trực tiếp trên GitHub). Tuyệt đối không đưa mật khẩu thật, API key, JWT secret, `.env`, dữ liệu cá nhân, backup database, dataset hoặc model weights chưa xác minh quyền phân phối vào commit.
