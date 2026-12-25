# Đặc tả Sequence Diagram — MALARIA VISION AI

## Ký hiệu chung

- Mọi request HTTP từ React (`fetch` / `apiFetch`) tới FastAPI và truy vấn `pyodbc` tới SQL Server đều là **lời gọi đồng bộ (synchronous call)**; phản hồi/lỗi là **reply nét đứt**.
- **Activation bar:** mở khi lifeline nhận message và đóng ngay khi trả kết quả/lỗi hoặc hoàn tất `commit`/`rollback`.
- Tên lifeline ở backend phản ánh đúng module/hàm thực tế (`auth.login`, `password_reset.verify`, `admin_operations.analyses`, ...); `Boundary`/`Control`/`Entity` chỉ là stereotype phân tích khi sắp xếp cột trên StarUML.
- Các khối rẽ nhánh sử dụng `alt [điều kiện]`, tùy chọn `opt [điều kiện]`.

---

## SD-01 — Đăng ký tài khoản (`POST /api/auth/register`)

**Lifeline:** `User/Doctor` → `AuthScreen (App.jsx)` → `FastAPI auth.register` → `SQL Server (Users, DoctorProfiles, AuthSessions, AuditLogs)`.

1. Actor nhập form đăng ký và gửi yêu cầu.
2. `AuthScreen` gọi `POST /api/auth/register` với `RegisterRequest`.
3. `auth.register` kiểm tra `registration_requests` quota, độ dài tên, kiểm tra trùng email (`get_user_by_email`).
4. Trong transaction: INSERT `dbo.Users` với mật khẩu băm Argon2id (`hash_password`).
5. `opt [role == "Doctor"]`: INSERT `dbo.DoctorProfiles` (`VerificationStatus='PENDING'`, `IsDemo=DEMO_MODE`) và `broadcast_notice(DOCTOR_REGISTERED)` cho Admin.
6. Ghi `insert_audit_log("REGISTER")`, gọi `issue_access_token` (INSERT `dbo.AuthSessions` + ký JWT), `COMMIT`.
7. Trả HTTP `200 {access_token, user, doctor_verification}`; `AuthContext.loginWithResponse()` lưu phiên và điều hướng về dashboard theo vai trò.

`alt [payload sai] 422`; `[email trùng] 400`; `[rate limit] 429`; `[lỗi SQL] 500`.

---

## SD-02 — Đăng nhập (`POST /api/auth/login`)

**Lifeline:** `User/Doctor/Admin` → `AuthScreen (App.jsx)` → `FastAPI auth.login` → `SQL Server (Users, AuthSessions, AuditLogs)` → `AuthContext`.

1. Actor nhập `email`, `password` và gửi form.
2. `AuthScreen` gọi `POST /api/auth/login`.
3. `auth.login` kiểm tra `login_requests` và `login_failures`; truy vấn user và kiểm tra `verify_password` (dùng `DUMMY_PASSWORD_HASH` nếu user không tồn tại).
4. `[hợp lệ & IsActive=1]`: refund `login_failures`, khóa dòng user (`lock_session_user`), gọi `issue_access_token` (INSERT `dbo.AuthSessions`), cập nhật `LastLoginAt`, ghi `AuditLogs("LOGIN")`, `COMMIT`.
5. Trả HTTP `200 {access_token, token_type, user, doctor_verification}`; `AuthContext` điều hướng sang trang chủ vai trò.

`alt [sai thông tin hoặc bị khóa] 401`; `[vượt giới hạn] 429 + Retry-After + record_login_limit`; `[lỗi SQL] 503`.

---

## SD-03 — Đăng xuất và thu hồi JWT (`POST /api/auth/logout`)

**Lifeline:** `Actor` → `AuthContext` → `FastAPI auth.logout` → `security.get_current_user` → `SQL Server (AuthSessions, AuditLogs)`.

1. Actor bấm *"Đăng xuất"*; `AuthContext` gọi `POST /api/auth/logout` kèm `Bearer <token>`.
2. `get_current_user` giải mã JWT (`iss`, `aud`, `jti`, `sub`) và kiểm tra bản ghi chưa bị thu hồi, chưa hết hạn trong `dbo.AuthSessions`.
3. `auth.logout` gọi `revoke_session(cursor, user_id, jti)` cập nhật `RevokedAt = SYSUTCDATETIME()`, ghi `AuditLogs("LOGOUT")`, `COMMIT`.
4. Trả HTTP `200`; `AuthContext.clearSession()` xóa `localStorage` và chuyển về `/login`.

`alt [token sai/hết hạn/đã revoke] 401`.

---

## SD-04 — Quản lý tài khoản cá nhân (`/api/auth/me`, `/profile`, `/change-password`)

**Lifeline:** `Actor` → `SettingsView.jsx` → `FastAPI auth` → `SQL Server (Users, AuthSessions, Notifications, AuditLogs)`.

1. Mở trang tài khoản: `GET /api/auth/me` trả thông tin user hiện tại.
2. Cập nhật tên: `PUT /api/auth/profile` với `{full_name}` → cập nhật `dbo.Users.FullName, UpdatedAt` theo `UserID` từ JWT.
3. Đổi mật khẩu: `PUT /api/auth/change-password` với `current_password`, `new_password`, `confirm_new_password`.
4. Backend xác minh mật khẩu cũ, băm mật khẩu mới Argon2id, cập nhật `PasswordHash` (so sánh hash cũ chống race condition), gọi `revoke_user_sessions` thu hồi toàn bộ phiên cũ, tạo thông báo `PASSWORD_CHANGED` và nhật ký `CHANGE_CREDENTIAL`, `COMMIT`.
5. Trả HTTP `200 {requires_sign_in: true}`; người dùng đăng nhập lại với mật khẩu mới.

`alt [sai mật khẩu cũ / trùng mật khẩu cũ] 400`; `[xung đột đồng thời] 409`; `[JWT hết hạn] 401`.

---

## SD-05 — Phân tích ảnh tế bào máu bằng MobileNetV2 (`POST /api/ai/predict`)

**Lifeline:** `User` → `AnalysisPage.jsx / UserLayout.jsx` → `FastAPI main.predict_ai_file` → `ai_inference` → `MobileNetV2 (.keras)` → `File Store` → `SQL Server (AIModels, AnalysisHistory, AuditLogs)`.

1. User chọn ảnh và bấm phân tích; frontend gửi `POST /api/ai/predict` (`multipart/form-data` chỉ chứa `file`).
2. `predict_ai_file` kiểm tra `require_user_or_admin`, rate limit (`15 req/phút`), từ chối nếu có field metadata dư thừa (`422`), kiểm tra kích thước `≤ 10 MiB`.
3. `ai_inference.predict_blood_cell` kiểm tra định dạng (`JPG/JPEG/PNG/WEBP`), kích thước (`≤ 4096 px`, `≤ 8,000,000 px`), chuẩn hóa EXIF, RGB, resize `(224, 224)`, `mobilenet_v2.preprocess_input`, gọi `predict_on_batch(tensor)`.
4. `store_private_image` ghi ảnh PNG sạch vào `uploads/analysis/<uuid>.png`.
5. `get_mobilenetv2_model_id()` lấy `ModelID`; `insert_analysis` lưu `dbo.AnalysisHistory` theo `UserID` (các cột `Patient*` để `NULL`); ghi `AuditLogs("AI_PREDICT")`.
6. Trả HTTP `200` gồm nhãn dự đoán, xác suất hai lớp, `history_id`, `confidence`, `assessment`.

`alt [ảnh không hợp lệ] 400/413`; `[thiếu checkpoint] 503`; `[lỗi SQL] 500 + xóa file ảnh vừa ghi`.

---

## SD-06 — Tạo và hiển thị Grad-CAM (`POST/GET /api/gradcam/{analysis_id}`)

**Lifeline:** `User` → `GradCAM.jsx` → `FastAPI gradcam` → `gradcam_service` → `gradcam_repository` → `File Store & SQL Server (GradCAMResults)`.

1. Frontend gửi `POST /api/gradcam/{analysis_id}`.
2. Backend kiểm tra quyền sở hữu `AnalysisID` theo `UserID` và kiểm tra đường dẫn ảnh gốc an toàn.
3. `opt [đã có bản ghi khớp Conv_1 / gradcam-v1 và file tồn tại]`: trả metadata với `reused=true`.
4. `[chưa có]`: `generate_gradcam` tính gradient lớp `Conv_1` bằng `tf.GradientTape`, nội suy colormap, ghép ảnh overlay (`alpha=0.45`), ghi file vào `uploads/gradcam/` và lưu `dbo.GradCAMResults`.
5. Frontend gọi `GET /api/gradcam/{analysis_id}/image?kind=overlay` kèm `Bearer`; backend kiểm tra containment và trả `FileResponse`.

`alt [không thuộc sở hữu / thiếu ảnh] 404`; `[lỗi thuật toán] 422/503`.

---

## SD-07 — Tra cứu lịch sử phân tích (`GET /api/history*`)

**Lifeline:** `User` → `History.jsx` → `FastAPI main` → `db.get_history_page / get_analysis_detail` → `SQL Server (AnalysisHistory, AIModels)`.

1. Frontend gửi `GET /api/history?search&prediction&date_from&date_to&sort&page&page_size`.
2. Backend kiểm tra hợp lệ `prediction`, `sort`, khoảng ngày và truy vấn theo `UserID` từ JWT (tìm kiếm theo `AnalysisID`, không trả dữ liệu bệnh nhân).
3. Khi xem chi tiết: gọi `GET /api/history/{analysis_id}` và `GET /api/history/{analysis_id}/image` (kiểm tra ownership và path containment).

`alt [tham số sai] 400`; `[không thuộc UserID] 404`.

---

## SD-08 — Gửi yêu cầu bác sĩ xem xét (`POST /api/user/review-requests`)

**Lifeline:** `User` → `UserDoctors.jsx / ReviewRequestForm.jsx` → `FastAPI user_portal` → `SQL Server (AnalysisHistory, DoctorProfiles, AnalysisShares, ReviewRequests, Notifications, AuditLogs)`.

1. `GET /api/user/doctors` lấy danh sách bác sĩ đủ điều kiện (`VERIFIED`, `IsActive=1`, phù hợp chế độ).
2. User chọn ca phân tích, bác sĩ, xác nhận đồng ý chia sẻ (`consent_shared=true`) và gửi `POST /api/user/review-requests`.
3. Backend kiểm tra quyền sở hữu ca phân tích, kiểm tra bác sĩ hợp lệ, khóa chống trùng yêu cầu đang mở (`UX_ReviewRequests_Open`).
4. Trong transaction: INSERT `dbo.AnalysisShares` (`IsActive=1`), INSERT `dbo.ReviewRequests` (`Status='PENDING', IsOpen=1`), tạo `Notifications` (`REVIEW_REQUEST`) cho bác sĩ và ghi `AuditLogs`, `COMMIT`.
5. Trả HTTP `201 {request_id}`.

`alt [thiếu consent / bác sĩ không hợp lệ] 400/404`; `[đã có yêu cầu mở trùng] 409`.

---

## SD-09 — Bác sĩ tiếp nhận và gửi phản hồi chuyên môn (`/api/doctor/reviews*`)

**Lifeline:** `Doctor` → `DoctorReviewDetail.jsx` → `FastAPI doctor / professional_reviews` → `require_verified_doctor` → `SQL Server (ReviewRequests, ReviewResponses, AnalysisShares, Notifications, AuditLogs)`.

1. `GET /api/doctor/reviews` lấy danh sách yêu cầu gắn với `DoctorID` sau khi qua `require_verified_doctor`.
2. Doctor xem chi tiết (`GET .../reviews/{id}`) và ảnh chia sẻ (`GET .../image/{kind}`).
3. Doctor bấm tiếp nhận (`PATCH .../accept` → `IN_REVIEW`, `AcceptedAt`, thông báo `REVIEW_ACCEPTED`) hoặc từ chối (`PATCH .../reject` → `REJECTED`, `IsOpen=0`, thông báo `REVIEW_REJECTED`).
4. `opt [soạn nháp]`: `POST/PUT .../professional-review/draft` lưu `dbo.ReviewResponses` với `ResponseStatus='DRAFT'`.
5. Gửi chính thức: `POST .../professional-review/submit` chuyển `ResponseStatus='SENT'`, `SentAt`, cập nhật `ReviewRequests.Status='COMPLETED'`, `IsOpen=0`, `CompletedAt`, gửi `REVIEW_COMPLETED` cho User, `COMMIT`.
6. User đọc kết quả qua `GET /api/user/review-requests/{id}/professional-review`.

`alt [chưa VERIFIED / tài khoản demo trên non-DEMO] 403`; `[share thu hồi / sai bác sĩ] 404`; `[trạng thái xung đột] 409`.

---

## SD-10 — Trao đổi tin nhắn tư vấn (`/api/{user,doctor}/consultations/*`)

**Lifeline:** `User/Doctor` → `MessagingPage.jsx` → `FastAPI messaging` → `SQL Server (ConsultationMessages, ReviewRequests, AnalysisShares, Notifications, AuditLogs)`.

1. `GET /api/{role}/consultations` và `GET .../{request_id}/messages?before_id&limit`.
2. Gửi tin nhắn: `POST .../{request_id}/messages` với `{client_message_id, content}`.
3. Backend khóa request, xác minh participant (`UserID` hoặc `DoctorID` đã xác minh) và `AnalysisShares` còn hiệu lực.
4. `alt [trùng ClientMessageID và nội dung]`: trả HTTP `200` (idempotent replay); `[trùng ClientMessageID khác nội dung]`: `409`; `[tin mới]`: INSERT `dbo.ConsultationMessages`, tạo `NEW_MESSAGE` notification, ghi `AuditLogs`, `COMMIT` → HTTP `201`.
5. `PATCH .../{request_id}/read` cập nhật `IsRead=1, ReadAt`.

---

## SD-11 — Hỏi trợ lý AI giáo dục (`POST /api/chat`)

**Lifeline:** `User` → `AIChat.jsx` → `FastAPI ai_chat.send_chat` → `Gemini Developer API` → `SQL Server (ChatSessions, ChatMessages)`.

1. User chọn chủ đề gợi ý và xác nhận `consent_to_gemini=true`, gửi `POST /api/chat`.
2. Backend kiểm tra quota (`12/phút`), `GEMINI_API_KEY`, `consent_to_gemini`, bộ lọc `PATIENT_IDENTIFIER` (chặn email/SĐT/CCCD/mã BN) và ánh xạ sang câu prompt chuẩn trong `TOPICS`.
3. Gọi đồng bộ `genai.Client(...).models.generate_content(model=GEMINI_MODEL, contents=...)` với `SYSTEM_PROMPT` + prompt chuẩn (không gửi ảnh, kết quả phân tích hay PII).
4. Lưu `ChatSessions` và `ChatMessages` (cặp `user` / `assistant`), trả `{answer, session_id}`.

`alt [thiếu key] 503`; `[không đồng ý / ngoài allowlist / chứa PII] 400`; `[quota/timeout/lỗi provider] 429/504/502`. *(Gemini API trực tuyến chưa kiểm thử thực tế, mới kiểm thử bằng mock).*

---

## SD-12 — Xuất báo cáo (`/api/reports/*`)

**Lifeline:** `User` → `History.jsx / StatisticsPage.jsx` → `FastAPI reports` → `db / statistics` → `pdf_service / excel_service` → `HTTP File Response`.

1. User chọn xuất Excel, CSV hoặc PDF.
2. Backend xác thực JWT, kiểm tra bộ lọc và truy vấn dữ liệu theo `UserID`.
3. `alt [PDF]`: `pdf_service` tạo PDF bằng ReportLab; `[Excel]`: `excel_service` tạo workbook `.xlsx` bằng OpenPyXL; `[CSV]`: xuất UTF-8 BOM kèm escape tiền tố chống formula injection.
4. Trả nội dung nhị phân với `Content-Disposition: attachment` (hoặc inline preview cho PDF).

---

## SD-13 — Admin quản lý tài khoản (`/api/admin/users*`)

**Lifeline:** `Admin` → `AdminUsers.jsx` → `FastAPI admin` → `SQL Server (Users, AuthSessions, Notifications, AuditLogs)`.

1. `GET /api/admin/users` / `/{user_id}` xem danh sách và chi tiết tài khoản.
2. `PATCH /api/admin/users/{id}/status` (`{is_active}`) hoặc `PATCH .../role` (`{role}`).
3. Trong transaction (`lock_account_change`), backend kiểm tra lại actor Admin, chặn tự khóa/tự hạ quyền và chặn khóa tài khoản Admin active cuối cùng (`409`).
4. Cập nhật `dbo.Users`; nếu khóa tài khoản hoặc đổi quyền, gọi `revoke_user_sessions` thu hồi `AuthSessions`; ghi `ACCOUNT_CHANGED`, `ADMIN_ACCOUNT_CHANGED` và `AuditLogs`; `COMMIT`.

---

## SD-14 — Admin xét duyệt hồ sơ bác sĩ (`/api/admin/doctors*`)

**Lifeline:** `Admin` → `AdminDoctors.jsx` → `FastAPI admin_doctors` → `SQL Server (Users, DoctorProfiles, Notifications, AuditLogs)`.

1. `GET /api/admin/doctors/{doctor_id}` trả thông tin hồ sơ kèm `revision` (hash/timestamp chống ghi đè).
2. Admin gửi `POST /api/admin/doctors/{id}/verify` (với `credentials_checked`, `revision`, `note`), hoặc `reject`/`revoke` (bắt buộc `note`).
3. Backend khóa dòng `DoctorProfiles`, xác minh không tự duyệt hồ sơ bản thân, đối chiếu `revision` và trạng thái chuyển đổi hợp lệ (`PENDING → VERIFIED/REJECTED`, `VERIFIED → REVOKED`).
4. Cập nhật `VerificationStatus`, `VerifiedBy`, `VerifiedAt`, `VerificationNote`, ghi `Notifications` (`DOCTOR_VERIFIED` hoặc tương ứng) và `AuditLogs`, `COMMIT`.

`alt [revision cũ / trạng thái xung đột] 409`; `[thiếu ghi chú / kiểm tra] 400`.

---

## SD-15 — Xem thông tin & đánh giá mô hình AI (`/api/ai/model-info`, `/api/model-evaluation/*`)

**Lifeline:** `User/Admin` → `ModelEvaluation.jsx` → `FastAPI model_evaluation` → `JSON Outputs & Chart Files` → `SQL Server (AIModels, ModelEvaluations)`.

1. `GET /api/ai/model-info` đọc `mobilenetv2_test_report.json` và trạng thái checkpoint.
2. `GET /api/model-evaluation/latest` đọc `mobilenetv2_deep_evaluation.json`, loại bỏ đường dẫn tuyệt đối nội bộ, tra cứu metadata tương ứng trong `dbo.ModelEvaluations` (không kích hoạt huấn luyện).
3. `GET /api/model-evaluation/charts/{kind}` phục vụ file PNG trong `ai_training/outputs/model_evaluation_charts/`.

---

## SD-16 — Quên mật khẩu và đặt lại mật khẩu qua OTP (`/api/auth/password-reset/*`)

**Lifeline:** `User/Doctor/Admin (chưa đăng nhập)` → `PasswordRecovery (App.jsx)` → `FastAPI password_reset` → `SQL Server (Users, PasswordResetTokens, AuthSessions, Notifications, AuditLogs)` → `SMTP Mail Server (tùy chọn)`.

1. Người dùng truy cập trực tiếp `/forgot-password` (lưu ý: nút *"Quên mật khẩu?"* đã được loại bỏ khỏi màn hình `/login`, nhưng `PasswordRecovery`, route `/forgot-password` và API OTP vẫn được giữ lại); `AppRouter` giữ route `/forgot-password` và hiển thị `PasswordRecovery` (Bước 1/3).
2. Người dùng nhập email → gửi `POST /api/auth/password-reset/request` (`EmailRequest`).
3. `password_reset.request_reset` kiểm tra `_smtp_config()` (fail-closed `503` nếu `PASSWORD_RESET_EMAIL_MODE != "smtp"` hoặc thiếu `SMTP_HOST`/`SMTP_FROM`), kiểm tra `requests_by_ip` (`10/giờ`) và `requests_by_email` (`3/giờ`).
4. `opt [tìm thấy User active]`: khóa dòng User, đặt `UsedAt` cho các OTP cũ chưa dùng, sinh OTP 6 chữ số (`secrets.randbelow`), tính `digest(otp)` bằng **HMAC-SHA256**, INSERT `dbo.PasswordResetTokens` (`ExpiresAt = +5 phút`), `COMMIT`, rồi gọi `otp_sender(email, otp)` (`send_otp_smtp` qua STARTTLS/SSL). Nếu gửi SMTP lỗi, cập nhật `UsedAt` cho bản ghi vừa tạo và trả `503`.
5. Trả HTTP `200 {message chung, expires_in: 300}`. Giao diện chuyển sang Bước 2/3, chạy đếm ngược hiệu lực OTP (`05:00`) và cooldown gửi lại (`60s`).
6. `opt [người dùng bấm Gửi lại mã]`: gửi `POST /api/auth/password-reset/resend` (dùng lại quy trình bước 3–5).
7. Người dùng nhập 6 chữ số OTP → gửi `POST /api/auth/password-reset/verify` (`VerifyRequest`).
8. `password_reset.verify` kiểm tra `validations_by_ip` (`20/giờ`) và `validations_by_email` (`15/giờ`), khóa dòng OTP mới nhất chưa dùng:
   - `alt [không tồn tại / Attempts >= 5 / hết hạn]`: đánh dấu `UsedAt`, `COMMIT`, trả `400`.
   - `alt [sai HMAC OTP]`: tăng `Attempts + 1` (tự đánh dấu `UsedAt` khi đạt `5`), `COMMIT`, trả `400`.
   - `[đúng OTP]`: sinh `reset_token` (`secrets.token_urlsafe(48)`), đặt `UsedAt=SYSUTCDATETIME()`, lưu `ResetTokenHash = digest(reset_token)` và `ResetTokenExpiresAt = +10 phút`, `COMMIT`, trả HTTP `200 {reset_token, expires_in: 600}`.
9. Giao diện chuyển Bước 3/3; người dùng nhập mật khẩu mới & xác nhận → gửi `POST /api/auth/password-reset/reset` (`ResetRequest`).
10. `password_reset.reset` kiểm tra `resets_by_ip` (`10/giờ`), kiểm tra khớp mật khẩu và không chỉ gồm khoảng trắng, tìm bản ghi khớp `ResetTokenHash` còn hạn.
11. Băm mật khẩu mới bằng **Argon2id**, cập nhật `dbo.Users.PasswordHash, UpdatedAt`, xóa `ResetTokenHash` và vô hiệu hóa mọi token đặt lại còn lại của `UserID`, gọi `revoke_user_sessions` thu hồi toàn bộ `dbo.AuthSessions`, ghi `Notifications` (`PASSWORD_CHANGED`) và `AuditLogs` (`PASSWORD_RESET`), `COMMIT`.
12. Trả HTTP `200`; giao diện hiển thị thông báo thành công và chuyển hướng về `/login`.

*(Không có OTP, reset token hoặc mật khẩu nào được ghi ra console/log).*

---

## SD-17 — Admin giám sát vận hành chỉ đọc (`/api/admin/operations/*`)

**Lifeline:** `Admin` → `AdminOperations.jsx` → `FastAPI admin_operations` → `require_admin` → `SQL Server`.

1. Admin chọn một trong 6 mục mở rộng (`Ca phân tích AI`, `Yêu cầu xem xét`, `Kết quả chia sẻ`, `Hoạt động hỏi đáp`, `Mô hình AI`, `Thống kê & báo cáo`).
2. `AdminOperations.jsx` gửi `GET /api/admin/operations/{analyses|review-requests|shares|chat-activity|models}` (hoặc `GET /api/admin/dashboard` cho mục Thống kê & báo cáo).
3. `require_admin` xác thực JWT và quyền `Admin`.
4. Router chạy truy vấn `SELECT` phân trang/lọc chỉ đọc trên `AnalysisHistory`, `ReviewRequests`, `AnalysisShares`, `ConsultationMessages`, `AIModels`, `ModelEvaluations`:
   - `analyses` không trả `ImagePath` hay file ảnh.
   - `review-requests` không trả nội dung `ReviewResponses`.
   - `chat-activity` chỉ tổng hợp `COUNT_BIG(MessageID)` và `MAX(CreatedAt)`, tuyệt đối không đọc `MessageContent`.
5. Trả JSON danh sách và tổng số bản ghi cho bảng quản trị (hoặc xuất CSV tổng hợp ở mục Thống kê & báo cáo).
