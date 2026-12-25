# Đặc tả Use Case — MALARIA VISION AI

## 1. Ký hiệu và quy ước vẽ StarUML

- **System boundary:** `MALARIA VISION AI` — ứng dụng Web (React SPA + FastAPI REST Backend).
- **Actors nội bộ:** `User`, `Doctor`, `Admin`.
- **Actors hệ thống ngoài:**
  - `Gemini Developer API` — gắn với `UC-10` (chỉ gọi khi có `GEMINI_API_KEY`, consent hợp lệ và câu hỏi thuộc allowlist).
  - `SMTP Mail Server` — gắn với `UC-23` (chỉ gọi khi cấu hình `PASSWORD_RESET_EMAIL_MODE=smtp` và đủ `SMTP_HOST`, `SMTP_FROM`; mặc định từ chối an toàn HTTP `503` khi chưa cấu hình).
- **Không vẽ Actor** cho SQL Server, MobileNetV2, filesystem, trình duyệt hay FastAPI; đây là thành phần nội bộ/lifeline trong Sequence Diagram.
- **Không có Generalization giữa `User`, `Doctor`, `Admin`:** đây là ba vai trò tách biệt được kiểm tra độc lập qua RBAC (`require_user`, `require_verified_doctor`, `require_admin`).
- **Quan hệ UML:**
  - Actor — Use Case: Association nét liền.
  - `<<include>>`: mũi tên dependency nét đứt, đầu mũi tên rỗng **từ Use Case cơ sở → Use Case được include**.
  - `<<extend>>`: mũi tên dependency nét đứt, đầu mũi tên rỗng **từ Use Case mở rộng → Use Case cơ sở** kèm điều kiện guard.

---

## 2. Danh sách Actor

| Actor | Vai trò và giới hạn |
|---|---|
| `User` | Người dùng đã đăng ký; chỉ thao tác phân tích, lịch sử, thống kê, trợ lý AI và yêu cầu xem xét thuộc `UserID` của mình. |
| `Doctor` | Bác sĩ đăng ký hồ sơ chuyên môn; chỉ truy cập chức năng lâm sàng (`UC-14`, `UC-15`, `UC-16`, xem ảnh chia sẻ) khi `Role='Doctor'`, tài khoản/hồ sơ active, `VerificationStatus='VERIFIED'`, được gán đúng request và `AnalysisShares` còn hiệu lực (hồ sơ `IsDemo=1` bị chặn ở runtime không phải DEMO). |
| `Admin` | Quản trị viên; quản lý tài khoản, xét duyệt hồ sơ Doctor, xem dashboard/vận hành chỉ đọc, nhật ký hệ thống, bảo mật và thông báo. Không xem ảnh gốc, đường dẫn ảnh hoặc nội dung hội thoại riêng. |
| `Gemini Developer API` | Hệ thống ngoài (tùy chọn); nhận prompt giáo dục cố định từ server, không nhận ảnh hay PII. |
| `SMTP Mail Server` | Hệ thống ngoài (tùy chọn); gửi email chứa mã OTP 6 chữ số qua SMTP/STARTTLS hoặc SSL khi cấu hình đầy đủ. |

---

## 3. Sơ đồ Use Case tổng quát

- **User** nối: `UC-01`, `UC-02`, `UC-03`, `UC-05`, `UC-06`, `UC-07`, `UC-08`, `UC-09`, `UC-10`, `UC-11`, `UC-12`, `UC-13`, `UC-16`, `UC-23`.
- **Doctor** nối: `UC-01`, `UC-02`, `UC-03`, `UC-11`, `UC-14`, `UC-15`, `UC-16`, `UC-17`, `UC-23`.
- **Admin** nối: `UC-02`, `UC-03`, `UC-09`, `UC-11`, `UC-18`, `UC-19`, `UC-20`, `UC-21`, `UC-22`, `UC-23`, `UC-24`.

| Mã | Tên Use Case | Actor chính | API căn cứ |
|---|---|---|---|
| UC-01 | Đăng ký tài khoản | User, Doctor | `POST /api/auth/register` |
| UC-02 | Đăng nhập và đăng xuất | User, Doctor, Admin | `POST /api/auth/login`, `POST /api/auth/logout` |
| UC-03 | Quản lý tài khoản cá nhân | User, Doctor, Admin | `GET /api/auth/me`, `PUT /profile`, `PUT /change-password` |
| UC-04 | *(Đã loại bỏ)* Quản lý bệnh nhân độc lập | — | Router `/api/patients` không còn được đăng ký |
| UC-05 | Phân tích ảnh tế bào máu | User | `POST /api/ai/predict` |
| UC-06 | Tra cứu lịch sử phân tích | User | `GET/DELETE /api/history`, `GET /api/history/{id}`, `/image` |
| UC-07 | Tạo và xem Grad-CAM | User | `POST/GET /api/gradcam/{analysis_id}`, `/image` |
| UC-08 | Xem thống kê và xuất báo cáo | User | `GET /api/statistics*`, `GET /api/reports/*` |
| UC-09 | Xem đánh giá mô hình AI | User, Admin | `GET /api/model-evaluation/*`, `GET /api/ai/model-info` |
| UC-10 | Hỏi trợ lý AI giáo dục | User (+ Gemini API) | `POST /api/chat`, `/api/chat/sessions*`, `/status`, `/test` |
| UC-11 | Xem và xử lý thông báo | User, Doctor, Admin | `/api/{user,doctor,admin}/notifications/*` |
| UC-12 | Tìm bác sĩ và gửi yêu cầu xem xét | User | `GET /api/user/doctors*`, `POST /api/user/review-requests` |
| UC-13 | Theo dõi và hủy yêu cầu xem xét | User | `GET /api/user/review-requests*`, `PATCH .../cancel`, `PATCH .../revoke-share` |
| UC-14 | Tiếp nhận / từ chối yêu cầu xem xét | Doctor | `GET /api/doctor/reviews*`, `PATCH .../accept|reject`, `GET .../shared-analyses` |
| UC-15 | Lập và gửi phản hồi chuyên môn | Doctor | `/api/doctor/reviews/{id}/professional-review/{draft,submit}`, `/api/doctor/professional-reviews/*` |
| UC-16 | Trao đổi tin nhắn tư vấn | User, Doctor | `/api/{user,doctor}/consultations/*` |
| UC-17 | Quản lý hồ sơ và trạng thái Doctor | Doctor | `GET/POST/PUT /api/doctor/profile`, `GET /verification-status`, `/overview` |
| UC-18 | Xem dashboard và giám sát hệ thống | Admin | `GET /api/admin/dashboard`, `GET /api/admin/status` |
| UC-19 | Quản lý tài khoản người dùng | Admin | `GET /api/admin/users*`, `PATCH .../{status,role}` |
| UC-20 | Xét duyệt hồ sơ Doctor | Admin | `GET /api/admin/doctors*`, `POST .../{verify,reject,revoke}` |
| UC-21 | Tra cứu nhật ký và bảo mật | Admin | `GET /api/admin/audit-logs*`, `GET /api/admin/security` |
| UC-22 | Phát thông báo hệ thống mẫu | Admin | `POST /api/admin/notifications/announcements` |
| UC-23 | Quên mật khẩu & đặt lại qua OTP | User, Doctor, Admin (+ SMTP) | `POST /api/auth/password-reset/{request,resend,verify,reset}` |
| UC-24 | Giám sát vận hành chỉ đọc (mở rộng) | Admin | `GET /api/admin/operations/{analyses,review-requests,shares,chat-activity,models}` |

**Quan hệ giữa các Use Case:**
- `UC-05` `<<include>>` **UC-05a Kiểm tra & tiền xử lý ảnh**, **UC-05b Phân loại MobileNetV2**, **UC-05c Lưu kết quả lịch sử**.
- `UC-07` `<<extend>>` `UC-06` tại điểm mở rộng *"xem ảnh giải thích"* (`[User yêu cầu tạo/xem Grad-CAM]`).
- `UC-12` `<<include>>` **UC-12a Ghi quyền chia sẻ có đồng ý (`AnalysisShares`)**.
- `UC-15` `<<extend>>` `UC-14` tại điểm mở rộng *"yêu cầu đã tiếp nhận"* (`[Status == IN_REVIEW và Doctor đủ điều kiện]`).
- `UC-23` `<<include>>` **UC-23a Gửi/xác thực mã OTP** (`request`/`resend`/`verify`) trước bước đặt lại mật khẩu (`reset`).

---

## 4. Đặc tả chi tiết các Use Case trọng tâm

### UC-01 — Đăng ký tài khoản
- **Tác nhân:** User hoặc Doctor.
- **Tiền điều kiện:** Email chưa tồn tại trong `dbo.Users`; chưa vượt quota đăng ký (`registration_requests`); payload hợp lệ (`RegisterRequest`).
- **Luồng chính:**
  1. Người dùng nhập họ tên, email, số điện thoại, mật khẩu, xác nhận mật khẩu và chọn vai trò (`User` hoặc `Doctor`). Nếu là `User` cần tick đồng ý điều khoản (`accept_terms=true`); nếu là `Doctor` bắt buộc nhập chuyên khoa, trình độ, nơi công tác, số năm kinh nghiệm (0–70) và tiểu sử.
  2. Frontend gửi `POST /api/auth/register`.
  3. Backend kiểm tra định dạng, băm mật khẩu bằng Argon2id (`pwdlib.PasswordHash.recommended()`), lưu `dbo.Users`.
  4. Nếu `role == "Doctor"`, tạo bản ghi `dbo.DoctorProfiles` với `VerificationStatus='PENDING'` và gửi thông báo `DOCTOR_REGISTERED` cho Admin.
  5. Ghi `AuditLogs` (`REGISTER`), phát hành phiên `AuthSessions` + JWT Bearer, commit và trả token cùng thông tin tài khoản.
- **Luồng thay thế:** Với `User`, bỏ qua bước tạo `DoctorProfiles`.
- **Ngoại lệ:** Dữ liệu sai `422`; email trùng/thiếu điều khoản `400`; vượt quota `429`; lỗi SQL `500`.

### UC-02 — Đăng nhập và đăng xuất
- **Tác nhân:** User, Doctor, Admin.
- **Tiền điều kiện (Login):** Tài khoản tồn tại và `IsActive=1`; chưa vượt ngưỡng `login_failures` / `login_requests`.
- **Luồng chính:**
  1. Người dùng gửi `POST /api/auth/login` với `email`, `password`.
  2. Backend kiểm tra quota, xác minh mật khẩu bằng Argon2id (dùng `DUMMY_PASSWORD_HASH` khi không tìm thấy email để chống timing attack).
  3. Khóa dòng tài khoản, phát hành JWT (`sub`, `jti`, `iat`, `exp`, `iss`, `aud`), ghi `dbo.AuthSessions`, cập nhật `LastLoginAt`, ghi `AuditLogs` (`LOGIN`) và trả về `access_token`.
  4. Khi đăng xuất, client gửi `POST /api/auth/logout` với `Bearer <token>`; backend đặt `RevokedAt` cho `TokenID` trong `dbo.AuthSessions`.
- **Luồng thay thế:** Nếu đã có session trên tab khác, đăng nhập mới tạo `TokenID` mới độc lập.
- **Ngoại lệ:** Sai thông tin hoặc tài khoản khóa `401`; vượt giới hạn thử sai `429` + thông báo `LOGIN_LIMITED`/`ADMIN_LOGIN_LIMITED`; lỗi SQL `503`.

### UC-03 — Quản lý tài khoản cá nhân
- **Tác nhân:** User, Doctor, Admin.
- **Tiền điều kiện:** Đã đăng nhập với JWT hợp lệ.
- **Luồng chính:**
  1. Giao diện gọi `GET /api/auth/me` lấy thông tin cá nhân (và `doctor_verification` nếu là Doctor).
  2. Cập nhật họ tên: gửi `PUT /api/auth/profile` (`{full_name}`).
  3. Đổi mật khẩu: gửi `PUT /api/auth/change-password` (`current_password`, `new_password`, `confirm_new_password`). Backend kiểm tra mật khẩu cũ, băm mật khẩu mới bằng Argon2id, cập nhật `PasswordHash` với khóa lạc quan `PasswordHash` cũ, **thu hồi toàn bộ phiên JWT đang mở** (`revoke_user_sessions`), ghi `Notifications` (`PASSWORD_CHANGED`) và `AuditLogs` (`CHANGE_CREDENTIAL`).
- **Ngoại lệ:** Mật khẩu cũ sai hoặc mật khẩu mới trùng mật khẩu cũ `400`; xung đột cập nhật đồng thời `409`; phiên hết hạn `401`.

### UC-04 — *(Đã loại khỏi phạm vi nghiệp vụ)*
- Chức năng quản lý bệnh nhân độc lập (`/api/patients`, trang `/user/patients`) đã được gỡ bỏ ở bước `21.5.1A`. Bảng `dbo.Patients` và các cột `Patient*` trong `dbo.AnalysisHistory` chỉ còn là schema legacy bảo toàn dữ liệu cũ; mọi phân tích mới để `NULL` các cột này.

### UC-05 — Phân tích ảnh tế bào máu
- **Tác nhân:** User (hoặc Admin tại API nhưng UI chỉ mở ở User portal).
- **Tiền điều kiện:** JWT hợp lệ; tệp checkpoint `ai_training/models/malaria_mobilenetv2.keras` sẵn sàng.
- **Luồng chính:**
  1. User chọn ảnh tế bào máu trên `/user/analysis`; frontend gửi `POST /api/ai/predict` (`multipart/form-data` chỉ gồm trường `file`).
  2. Backend kiểm tra giới hạn tốc độ (`15 req/phút/UserID`), từ chối nếu có field metadata bệnh nhân dư thừa (`422`), kiểm tra dung lượng `≤ 10 MiB`, định dạng `JPG/JPEG/PNG/WEBP`, kích thước cạnh `≤ 4096 px`, tổng pixel `≤ 8,000,000`, 1 frame.
  3. Tiền xử lý ảnh: EXIF transpose → RGB → resize `224×224` → `mobilenet_v2.preprocess_input` → batch `(1, 224, 224, 3)`.
  4. Gọi `load_mobilenetv2_model().predict_on_batch(tensor)` lấy xác suất sigmoid (`Uninfected`), suy ra `Parasitized = 1 - sigmoid`, ngưỡng `>= 0.5 → Uninfected`, ngược lại `Parasitized`.
  5. Lưu ảnh sạch (bỏ EXIF) vào thư mục riêng tư `uploads/analysis/<uuid>.png`, lưu `dbo.AnalysisHistory` (các cột `Patient*` để `NULL`) và ghi `AuditLogs` (`AI_PREDICT`).
- **Luồng thay thế / dọn dẹp:** Nếu ghi SQL thất bại ở bước 5, file ảnh vừa lưu bị xóa ngay trong khối `finally`.
- **Ngoại lệ:** Payload có metadata lạ `422`; ảnh hỏng/sai định dạng `400`; vượt `10 MiB` `413`; thiếu checkpoint `503`; lỗi SQL `500`.

### UC-06 — Tra cứu lịch sử phân tích
- **Tác nhân:** User.
- **Tiền điều kiện:** JWT hợp lệ.
- **Luồng chính:**
  1. Gọi `GET /api/history` với tham số tìm kiếm `search` (theo `AnalysisID`), `prediction`, `date_from`, `date_to`, `sort`, `page`, `page_size`.
  2. Backend lọc chặt theo `UserID` từ JWT, trả danh sách phân trang và tổng số `Parasitized`/`Uninfected`.
  3. Mở chi tiết ca qua `GET /api/history/{analysis_id}` và tải ảnh gốc qua `GET /api/history/{analysis_id}/image` (kiểm tra path containment dưới `ANALYSIS_UPLOAD_DIR`).
- **Luồng thay thế:** User có thể xóa toàn bộ lịch sử thuộc tài khoản qua `DELETE /api/history`.
- **Ngoại lệ:** Tham số ngày/lọc sai `400`; không tìm thấy hoặc thuộc tài khoản khác `404`.

### UC-07 — Tạo và xem Grad-CAM
- **Tác nhân:** User.
- **Tiền điều kiện:** Bản ghi `AnalysisHistory` thuộc quyền sở hữu của User; ảnh gốc và checkpoint MobileNetV2 tồn tại.
- **Luồng chính:**
  1. Gọi `POST /api/gradcam/{analysis_id}`.
  2. Nếu đã có bản ghi trong `dbo.GradCAMResults` khớp `(AnalysisID, ModelID, TargetClass, TargetLayer='Conv_1', AlgorithmVersion='gradcam-v1')` và file còn tồn tại, trả metadata với `reused=true`.
  3. Ngược lại, `gradcam_service.generate_gradcam` tính gradient trên lớp `Conv_1` bằng `tf.GradientTape`, tạo ảnh heatmap và overlay (alpha `0.45`) lưu vào `uploads/gradcam/`, ghi `dbo.GradCAMResults`.
  4. Frontend gọi `GET /api/gradcam/{analysis_id}/image?kind=overlay|heatmap` với header `Authorization` để hiển thị blob ảnh.
- **Ngoại lệ:** Không thuộc sở hữu `404`; lỗi đọc ảnh/gradient `422/503`.

### UC-08 — Xem thống kê và xuất báo cáo
- **Tác nhân:** User.
- **Tiền điều kiện:** JWT hợp lệ; khoảng lọc `today | 7d | 30d | all` hợp lệ.
- **Luồng chính:**
  1. `GET /api/statistics/detailed?range=...` tổng hợp số ca theo ngày (múi giờ `UTC+7`) và 12 tháng gần nhất của `UserID`.
  2. Người dùng xuất báo cáo qua `/api/reports/history/{excel,csv}`, `/api/reports/statistics/{pdf,excel}`, `/api/reports/statistics/advanced/{excel,csv}` hoặc `/api/reports/analysis/{id}/pdf` (dùng `ReportLab` cho PDF, `OpenPyXL` cho `.xlsx`, CSV có escape ký tự đầu chống formula injection).
- **Ngoại lệ:** Tham số lọc sai `400`; không tìm thấy ca phân tích `404`.

### UC-09 — Xem đánh giá mô hình AI
- **Tác nhân:** User, Admin.
- **Tiền điều kiện:** JWT hợp lệ; tồn tại báo cáo JSON đánh giá và 6 ảnh biểu đồ trong `ai_training/outputs/`.
- **Luồng chính:**
  1. `GET /api/ai/model-info` trả cấu hình và metrics từ `mobilenetv2_test_report.json`.
  2. `GET /api/model-evaluation/latest` đọc `mobilenetv2_deep_evaluation.json`, ẩn đường dẫn tuyệt đối nội bộ, tra cứu/đối chiếu bảng `dbo.ModelEvaluations` và trả metrics + danh sách key biểu đồ.
  3. `GET /api/model-evaluation/charts/{kind}` phục vụ file PNG biểu đồ an toàn.
- **Ngoại lệ:** Không tìm thấy file báo cáo hoặc biểu đồ `404`.

### UC-10 — Hỏi trợ lý AI giáo dục
- **Tác nhân:** User, `Gemini Developer API` (ngoài hệ thống, tùy chọn).
- **Tiền điều kiện:** JWT hợp lệ; đã cấu hình `GEMINI_API_KEY`; `consent_to_gemini === true`; `question` không chứa email/SĐT/CCCD/PII và khớp với một trong 8 chủ đề allowlist (`TOPICS` trong `backend/ai_chat.py`).
- **Luồng chính:**
  1. User chọn/nhập câu hỏi gợi ý và tích đồng ý gửi tới Gemini.
  2. Frontend gửi `POST /api/chat`.
  3. Backend kiểm tra rate limit (`12 tin/phút`), `GEMINI_API_KEY`, `consent_to_gemini`, bộ lọc regex PII (`PATIENT_IDENTIFIER`) và ánh xạ sang câu prompt chuẩn do server tự định nghĩa (`educational_prompt`).
  4. Gọi `genai.Client(...).models.generate_content(model=GEMINI_MODEL, contents=...)` với `SYSTEM_PROMPT` + prompt chuẩn (tuyệt đối không gửi ảnh hay dữ liệu phân tích/PII).
  5. Lưu phiên (`dbo.ChatSessions`) và cặp tin nhắn (`dbo.ChatMessages`), trả kết quả cho UI.
- **Luồng thay thế:** Quản lý phiên qua `GET /api/chat/sessions`, `GET .../messages`, `DELETE .../sessions/{id}`.
- **Ngoại lệ:** Thiếu key `503`; chưa đồng ý/sai chủ đề/chứa PII `400`; vượt quota `429`; timeout `504`; lỗi Gemini SDK `502/503`. *(Lưu ý: Gemini API thật chưa kiểm thử trực tuyến, mới kiểm thử bằng mock).*

### UC-11 — Xem và xử lý thông báo
- **Tác nhân:** User, Doctor, Admin.
- **Luồng chính:** Gọi `GET /api/{role}/notifications`, `/unread-count`, `PATCH .../read` hoặc `PATCH .../read-all` theo đúng `UserID` phiên hiện tại.

### UC-12 & UC-13 — Tìm bác sĩ, gửi, theo dõi và hủy yêu cầu xem xét
- **Tác nhân:** User.
- **Luồng chính:**
  1. Gọi `GET /api/user/doctors` lấy danh sách bác sĩ đủ điều kiện (`VERIFIED`, `IsActive=1`, phù hợp chế độ DEMO/chuẩn).
  2. User chọn kết quả phân tích, bác sĩ và xác nhận `consent_shared=true`, gửi `POST /api/user/review-requests`.
  3. Backend tạo bản ghi `dbo.AnalysisShares` (`IsActive=1`) và `dbo.ReviewRequests` (`Status='PENDING', IsOpen=1`) trong cùng transaction, kèm thông báo `REVIEW_REQUEST` cho bác sĩ.
  4. Theo dõi danh sách/chi tiết (`GET /api/user/review-requests*`), xem phản hồi chính thức (`GET .../professional-review` khi `ResponseStatus='SENT'`).
- **Luồng thay thế:** Hủy yêu cầu đang mở (`PATCH .../cancel` kèm `reason`), hoặc thu hồi quyền chia sẻ (`PATCH /api/user/consultations/{id}/revoke-share`).
- **Ngoại lệ:** Thiếu consent hoặc trùng yêu cầu đang mở `400/409`; bác sĩ chưa xác minh `400/404`.

### UC-14 & UC-15 — Bác sĩ tiếp nhận, từ chối và gửi phản hồi chuyên môn
- **Tác nhân:** Doctor (phải đạt `require_verified_doctor`).
- **Luồng chính:**
  1. Bác sĩ xem danh sách được giao (`GET /api/doctor/reviews`), mở chi tiết (`GET /api/doctor/reviews/{id}`) và ảnh chia sẻ (`GET .../image/{original|heatmap|overlay}`).
  2. Bác sĩ bấm tiếp nhận (`PATCH .../accept` → chuyển `IN_REVIEW`, đặt `AcceptedAt`, gửi thông báo `REVIEW_ACCEPTED`) hoặc từ chối (`PATCH .../reject` bắt buộc lý do → `REJECTED`, `IsOpen=0`, gửi `REVIEW_REJECTED`).
  3. Khi đang `IN_REVIEW`, bác sĩ lưu nháp (`POST/PUT .../professional-review/draft` → `ResponseStatus='DRAFT'`) rồi gửi chính thức (`POST .../professional-review/submit` → `ResponseStatus='SENT'`, `SentAt`, cập nhật request thành `COMPLETED`, gửi `REVIEW_COMPLETED`).
- **Ngoại lệ:** Bác sĩ chưa được xác minh hoặc tài khoản demo trên non-DEMO `403`; yêu cầu thuộc bác sĩ khác hoặc đã thu hồi share `404`; xung đột trạng thái `409`.

### UC-16 — Trao đổi tin nhắn tư vấn
- **Tác nhân:** User, Doctor.
- **Tiền điều kiện:** Yêu cầu có trạng thái hợp lệ (`IN_REVIEW`/`COMPLETED` theo điều kiện access) và chia sẻ còn hiệu lực; Doctor phải `VERIFIED`.
- **Luồng chính:**
  1. Lấy danh sách hội thoại (`/api/{role}/consultations`) và lịch sử tin nhắn (`GET .../{request_id}/messages`).
  2. Gửi tin nhắn (`POST .../{request_id}/messages` kèm `client_message_id` UUID và `content` ≤ 2000 ký tự). Backend dùng khóa transaction và chỉ mục unique `(RequestID, SenderUserID, ClientMessageID)` để chống trùng lặp (trả `200` nếu trùng idempotency cùng nội dung, `409` nếu khác nội dung, `201` nếu tin mới), đồng thời tạo thông báo `NEW_MESSAGE`.
  3. Đánh dấu đã đọc qua `PATCH .../{request_id}/read`.

### UC-17 — Quản lý hồ sơ và trạng thái Doctor
- **Tác nhân:** Doctor.
- **Luồng chính:** Xem `GET /api/doctor/verification-status`, `GET /api/doctor/overview`, cập nhật hồ sơ qua `GET/POST/PUT /api/doctor/profile`. Khi hồ sơ bị `REJECTED` và bác sĩ chỉnh sửa gửi lại, trạng thái chuyển về `PENDING` và phát `DOCTOR_RESUBMITTED` cho Admin.

### UC-18, UC-19, UC-20, UC-21, UC-22, UC-24 — Nghiệp vụ quản trị (Admin)
- **Tác nhân:** Admin (`require_admin`).
- **Luồng chính:**
  - `UC-18`: `GET /api/admin/dashboard` và `GET /api/admin/status` giám sát KPI, tỷ lệ theo ngày/tuần/tháng và trạng thái dịch vụ (Backend, SQL, MobileNetV2, Gemini, Image Storage).
  - `UC-19`: `GET /api/admin/users*`, `PATCH .../status`, `PATCH .../role` — kiểm tra khóa Admin đang hoạt động cuối cùng, cấm tự khóa hoặc tự hạ quyền (`409`), tự động thu hồi `AuthSessions` khi khóa tài khoản hoặc đổi quyền.
  - `UC-20`: `GET /api/admin/doctors*`, `POST .../{verify,reject,revoke}` — bắt buộc kiểm tra `revision` chống xung đột đồng thời (`409`), kiểm tra `credentials_checked` và `note`, cấm Admin tự xác minh hồ sơ của chính mình.
  - `UC-21`: `GET /api/admin/audit-logs*` và `GET /api/admin/security` — tra cứu nhật ký và cảnh báo bảo mật.
  - `UC-22`: `POST /api/admin/notifications/announcements` — phát thông báo theo mẫu cố định (`maintenance` / `service_restored`).
  - `UC-24`: `GET /api/admin/operations/{analyses,review-requests,shares,chat-activity,models}` — tra cứu vận hành chỉ đọc, **tuyệt đối không trả ảnh, đường dẫn ảnh, nội dung hội thoại hay nội dung nhận xét chuyên môn**.

### UC-23 — Quên mật khẩu & đặt lại mật khẩu qua OTP *(giữ route & API backend; bỏ nút trên `/login`)*
- **Tác nhân:** User, Doctor, Admin (truy cập trực tiếp `/forgot-password`); `SMTP Mail Server` (ngoài hệ thống).
- **Tiền điều kiện:** Tài khoản tồn tại và `IsActive=1` trong `dbo.Users`; cấu hình SMTP hợp lệ (`PASSWORD_RESET_EMAIL_MODE=smtp`, `SMTP_HOST`, `SMTP_FROM`); database đích đã có bảng `dbo.PasswordResetTokens` (có sẵn trong gói `MalariaAI_Package` và `MalariaAI_DB_DEMO`; chưa chạy trên `MalariaAI_DB` chính).
- **Luồng chính:**
  1. Người dùng truy cập trực tiếp đường dẫn `/forgot-password` (nút *"Quên mật khẩu?"* đã được loại bỏ khỏi giao diện `/login`, trong khi component `PasswordRecovery`, route `/forgot-password` và mã nguồn OTP vẫn được giữ lại), nhập email và bấm *"Gửi mã xác thực"* (`POST /api/auth/password-reset/request`).
  2. Backend kiểm tra cấu hình SMTP (fail-closed `503` nếu chưa cấu hình), kiểm tra giới hạn tốc độ (`10 lần/giờ/IP`, `3 lần/giờ/email`). Nếu tài khoản đang hoạt động, vô hiệu hóa các OTP cũ chưa dùng, sinh OTP 6 chữ số ngẫu nhiên (`secrets.randbelow`), lưu HMAC-SHA256 (`OtpHash`) vào `dbo.PasswordResetTokens` với hạn `5 phút` và gửi qua `send_otp_smtp` (STARTTLS/SSL). Trả về thông báo chung (HTTP `200`) không tiết lộ email có tồn tại hay không.
  3. Trên Bước 2, giao diện hiển thị email nhận mã, đồng hồ đếm ngược 5 phút (`MM:SS`) và nút *"Gửi lại mã"* có cooldown 60 giây (`POST /api/auth/password-reset/resend`). Người dùng nhập OTP và gửi `POST /api/auth/password-reset/verify`.
  4. Backend kiểm tra giới hạn xác minh (`20 lần/giờ/IP`, `15 lần/giờ/email`), khóa bản ghi OTP mới nhất chưa dùng, kiểm tra thời hạn và số lần thử (`Attempts < 5`), so sánh HMAC bằng `hmac.compare_digest`. Nếu đúng, đánh dấu `UsedAt`, sinh `reset_token` ngẫu nhiên dùng một lần (`48 bytes urlsafe`), lưu HMAC-SHA256 (`ResetTokenHash`, hạn `10 phút`) và trả `reset_token`.
  5. Trên Bước 3, người dùng nhập mật khẩu mới và xác nhận mật khẩu mới (`≥ 8 ký tự`, không chỉ khoảng trắng), gửi `POST /api/auth/password-reset/reset`.
  6. Backend kiểm tra `reset_token` hợp lệ/chưa dùng/còn hạn, cập nhật `dbo.Users.PasswordHash` bằng Argon2id, xóa `ResetTokenHash` và vô hiệu hóa toàn bộ token đặt lại của tài khoản, **thu hồi toàn bộ phiên JWT cũ** trong `dbo.AuthSessions`, ghi thông báo `PASSWORD_CHANGED` và nhật ký `PASSWORD_RESET`, giữ nguyên `Role` và `DoctorProfiles`.
  7. Giao diện hiển thị thông báo thành công và tự chuyển về `/login`.
- **Luồng thay thế:**
  - Người dùng bấm *"Sửa địa chỉ email"* để quay lại Bước 1 hoặc *"← Quay lại đăng nhập"*.
  - Nhập sai OTP: tăng `Attempts`; nếu đạt `5` lần sẽ tự động đánh dấu `UsedAt` (khóa OTP).
  - Nếu gửi email qua SMTP gặp lỗi mạng/xác thực SMTP, backend rollback/đánh dấu `UsedAt` cho OTP vừa tạo và trả HTTP `503`.
- **Ngoại lệ:** SMTP chưa cấu hình `503`; vượt giới hạn tần suất `429` (`Retry-After`); OTP sai/hết hạn/quá 5 lần `400`; token đặt lại sai/hết hạn hoặc mật khẩu không khớp `400`; payload sai định dạng `422`. *(Lưu ý: Chức năng gửi Gmail SMTP thật chưa được kiểm thử trực tuyến, mới kiểm thử mock `smtplib.SMTP` và fixture in-memory trên `MalariaAI_DB_DEMO`).*
