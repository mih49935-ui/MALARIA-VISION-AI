# Đặc tả Sequence Diagram — MALARIA VISION AI

## Ký hiệu chung

- Các request HTTP và DB/API call trong backend đều chờ kết quả trong cùng request, vẽ **synchronous call**; response/error là **reply nét đứt**. React dùng `await fetch`; đây vẫn là request–reply, không phải message queue.
- Activation: bắt đầu khi lifeline nhận message/call; kết thúc sau reply/exception/commit. SQL transaction vẽ activation từ lúc mở connection/transaction tới commit/rollback.
- Backend lifeline nên đặt tên `FastAPI route/module.function` (đây là module/function thực tế, không phải class Controller). `Boundary`, `Control`, `Entity` dưới đây là stereotype phân tích để sắp lifeline, không khẳng định có class Python cùng tên.
- Guard dùng `alt [điều kiện]`; tùy chọn dùng `opt`; polling/paging dùng `loop`. Không có queue/async event bus trong các luồng bên dưới.

## SD-01 — Đăng ký tài khoản

**Lifeline trái → phải:** `User` (Actor) → `AuthScreen` (React Boundary, `App.jsx`) → `authApi.registerApi()` → `FastAPI auth.register` → `SQL Server` (Users, DoctorProfiles, AuthSessions, AuditLogs).

| # | Message / kiểu | Tham số hoặc kết quả |
|---:|---|---|
| 1 | User → AuthScreen: submit form | full_name, email, password, confirm, role; Doctor fields nếu role Doctor |
| 2 | AuthScreen → registerApi: gọi sync | các field form; helper hiện tại `registerApi(fullName,email,password)` gửi ba field cơ bản; form Doctor đầy đủ được gửi từ luồng đăng ký tích hợp riêng của App |
| 3 | Boundary → FastAPI: `POST /api/auth/register` sync HTTP | `RegisterRequest`; API dùng request source để áp quota |
| 4 | FastAPI → SQL: `SELECT email` / `INSERT dbo.Users` | chuẩn hóa email, Argon2id hash; nhận `UserID` |
| 5 | `opt [role == Doctor]`: insert `DoctorProfiles` PENDING + notice | User không vào nhánh này |
| 6 | FastAPI → SQL: `insert_audit_log`, `issue_access_token` / INSERT AuthSessions, COMMIT | JWT claims `{sub,jti,iat,exp,iss,aud}` |
| 7 | FastAPI ⇢ Boundary: HTTP 200, access_token/user/verification | Activation SQL/route kết thúc sau commit |
| 8 | Boundary ⇢ User: chuyển vào role home | lưu account/token bằng `AuthContext` |

`alt [422/400/429/500]`: hiển thị lỗi; không trả token thành công; transaction rollback khi SQL lỗi. Căn cứ: `backend/auth.py:95`, `backend/security.py:58`, `frontend/src/services/authApi.js:47`, `frontend/src/App.jsx:30`.

## SD-02 — Đăng nhập

**Lifeline:** `User/Doctor/Admin` → `AuthScreen` → `loginApi()` → `auth.login` → `SQL Server` → `AuthContext`.

1. User submit `email,password`.
2. `loginApi(email,password)` gọi `POST /api/auth/login` (JSON) — sync HTTP.
3. `login` kiểm tra login/source rate limits; đọc user, verify password hash; account lock trong transaction.
4. `[credential hợp lệ và active]` `issue_access_token(cursor,user_id)` tạo JWT và insert `AuthSessions`; update `Users.LastLoginAt/UpdatedAt`, audit LOGIN; COMMIT.
5. Reply `200 {access_token,token_type,user,doctor_verification}`; `AuthContext.loginWithResponse()` lưu session/client state và điều hướng role home.

`alt [credential sai hoặc inactive]` → `401` chung. `alt [rate limit]` → `429 + Retry-After`. `alt [SQL/session unavailable]` → `503`. Activation route/SQL dừng tại reply. Căn cứ: `backend/auth.py:152`, `backend/security.py:88`, `:121`, `frontend/src/services/authApi.js:41`, `frontend/src/AuthContext.jsx:1`.

## SD-03 — Đăng xuất và thu hồi JWT

**Lifeline:** Actor → React `AuthContext` → auth request helper → `auth.logout` → security dependency → SQL `AuthSessions`.

1. Client gửi `POST /api/auth/logout`, `Authorization: Bearer <token>`.
2. `get_current_user()` decode claims rồi truy vấn session/user active.
3. `logout()` lấy `jti` từ session context; `revoke_session(cursor,user_id,token_id)` đặt `RevokedAt`; commit.
4. Reply `{message}`; client xóa token/account state và điều hướng login.
5. Request tiếp theo cùng JWT → không có session hợp lệ → `401`.

`alt [token thiếu/sai/hết hạn/đã revoke]` → `401`; activation SQL không bắt đầu nếu JWT không xác thực. Căn cứ: `backend/auth.py:277`, `backend/security.py:121`, `:152`.

## SD-04 — Quản lý tài khoản cá nhân

**Lifeline:** User → `SettingsView.jsx` → `PUT /api/auth/profile` hoặc `PUT /api/auth/change-password` → `auth.py` → `db.py`/SQL.

1. User mở `/user/profile`; giao diện gọi `GET /api/auth/me` để hiển thị thông tin tài khoản.
2. Khi đổi tên, gửi `{full_name}` tới `PUT /api/auth/profile`; backend lấy UserID từ JWT hiện tại, validate và cập nhật tên.
3. Khi đổi mật khẩu, gửi mật khẩu hiện tại, mật khẩu mới và xác nhận tới `PUT /api/auth/change-password`.
4. Backend xác minh mật khẩu hiện tại, kiểm tra quy tắc mới, cập nhật hash và thu hồi session theo chính sách hiện hành.
5. UI hiển thị kết quả; không có chức năng đổi email hoặc xem/sửa hồ sơ bệnh nhân trong trang này.

`alt [JWT hết hạn]` → `401`; payload sai → `422`; mật khẩu hiện tại không khớp → lỗi nghiệp vụ. Căn cứ: `frontend/src/SettingsView.jsx`, `backend/auth.py`.

## SD-05 — Phân tích ảnh cá nhân bằng MobileNetV2

**Lifeline:** User → `UserLayout.jsx`/`AnalysisPage.jsx` → `POST /api/ai/predict` → `require_user_or_admin` → `predict_blood_cell` → Keras model/local checkpoint → private file store → `db.insert_analysis`/SQL.

1. User chọn một ảnh tế bào máu hợp lệ; giao diện gửi multipart chỉ gồm `file` tới `/api/ai/predict`.
2. Backend lấy UserID từ JWT, áp dụng quota và kiểm tra ảnh; request không nhận lựa chọn/metadata hồ sơ.
3. `validate_and_preprocess_image` kiểm tra format/MIME/bytes/side/pixel, EXIF transpose, RGB, resize `(224,224)`, `mobilenet_v2.preprocess_input`, expand batch.
4. `load_mobilenetv2_model()` dùng checkpoint local; `predict_on_batch(tensor)` trả sigmoid.
5. Backend lưu ảnh trong private store, tạo record với UserID từ session và các cột Patient nullable đặt NULL; `insert_analysis` ghi kết quả, audit ghi nhận thao tác.
6. Trả nhãn, xác suất, history ID và assessment. Nếu persistence thất bại, file mới được dọn.

`alt [JWT sai/hết hạn]` → `401`; ảnh không hợp lệ/quá lớn → `400/413`; model unavailable → `503`; lỗi SQL → `500`. Kết quả cũ có PatientID/snapshot vẫn được giữ để đọc theo quyền owner; database không bị migration ở bước này. Căn cứ: `backend/main.py`, `backend/ai_inference.py`, `backend/db.py`.

## SD-06 — Tạo và hiển thị Grad-CAM

**Lifeline:** User → `GradCAM.jsx` → `gradcamApi.createGradCAM` → `gradcam.create_gradcam` → `gradcam_service.generate_gradcam` → checkpoint/file store → `gradcam_repository`/SQL.

1. UI gửi `POST /api/gradcam/{analysis_id}`.
2. Backend xác thực JWT, đọc analysis theo owner, xác thực file path.
3. `opt [GradCAMResults cùng target layer/version đã tồn tại]`: trả metadata reused.
4. `generate_gradcam(original_path,model,predicted_label)` tạo model gradient cho `Conv_1`, GradientTape, gradient pooled weights, ReLU/normalize heatmap, overlay; ghi file heatmap/overlay.
5. Repository ghi `AnalysisID,ModelID,TargetClass,TargetLayer,HeatmapPath,OverlayPath,ProcessingTimeMs,AlgorithmVersion`; trả `{created,reused,...}`.
6. UI gọi GET `/api/gradcam/{id}/image?kind=overlay`; backend kiểm tra owner/path; trả FileResponse `image/png` private no-store; frontend hiển thị blob.

`alt [không owner/path invalid/layer/model error]`: `404/422/503`; file không public. Căn cứ: `backend/gradcam.py:40`, `:131`, `:164`, `backend/gradcam_service.py:27`, `:53`, `backend/gradcam_repository.py:1`, `frontend/src/services/gradcamApi.js:1`.

## SD-07 — Tra cứu lịch sử phân tích

**Lifeline:** User → `History.jsx` → `historyApi` → `main.get_history_api` → `db.get_history_page` → SQL.

1. UI gửi `GET /api/history?search&prediction&date_from&date_to&sort&page&page_size`.
2. Backend validate sort/prediction/date range và lấy UserID từ JWT.
3. `get_history_page(UserID, filters...)` chỉ truy vấn bản ghi thuộc tài khoản, với search theo mã phân tích; metadata Patient legacy không còn là bộ lọc.
4. Route trả lịch sử phân trang; mở chi tiết/ảnh gọi `/api/history/{analysis_id}` và `/image`, lặp lại ownership check.
5. Các bản ghi cũ giữ metadata trong DB để bảo toàn dữ liệu. API danh sách và chi tiết không trả các trường này; giao diện lịch sử mới không cung cấp thao tác quản lý hồ sơ.

`alt [bad filter] 400`, `[không thuộc owner/không tồn tại] 404`. Căn cứ: `backend/main.py`, `backend/db.py`, `frontend/src/History.jsx`.

## SD-08 — Gửi yêu cầu bác sĩ xem xét

**Lifeline:** User → `UserDoctors.jsx`/`ReviewRequestForm.jsx` → `userReviewApi` → `user_portal.create_review_request` → SQL (`AnalysisHistory`,`DoctorProfiles`,`AnalysisShares`,`ReviewRequests`,`Notifications`,`AuditLogs`).

1. `getEligibleDoctors(params)` gọi GET `/api/user/doctors`.
2. User chọn bác sĩ + analysis, tick consent, gửi body `{analysis_id,doctor_id,title,description,additional_note,consent_shared}`.
3. `POST /api/user/review-requests` → require User; validate consent, owner analysis, Doctor verified/active/eligible, duplicate-open constraints.
4. Trong SQL transaction tạo `AnalysisShares` (active, share identity) và `ReviewRequests` PENDING; ghi notification/audit theo code; commit.
5. Reply `201 {request_id,...}`; UI GET `/api/user/review-requests` refresh.

`alt [consent=false/analysis không thuộc/Doctor không đủ điều kiện/duplicate]`: reject `400/404/409`, không tạo request hợp lệ. Căn cứ: `backend/user_portal.py:44`, `:131`, `:253`, `frontend/src/services/userReviewApi.js:21`, `:33`.

## SD-09 — Doctor tiếp nhận và gửi phản hồi

**Lifeline:** Doctor → Doctor review UI → `doctorReviewApi` → `doctor.accept_doctor_review` → SQL ReviewRequests → `professional_reviews.create_draft/submit_professional_review` → SQL ReviewResponses/Notifications.

1. GET `/api/doctor/reviews` với Bearer → dependency `require_verified_doctor`, scope DoctorID.
2. Doctor xem detail/ảnh shared qua GET `/api/doctor/reviews/{id}` và `/image/{kind}`.
3. PATCH `/accept` hoặc `/reject` → `_decide_doctor_review`; lock/validate đúng Doctor/status/share; đổi status; commit + notify.
4. `opt [Doctor tạo phản hồi]`: POST `/api/doctor/reviews/{id}/professional-review/draft` body `ReviewDraft` → INSERT draft; PUT draft nếu sửa.
5. POST `/professional-review/submit` → kiểm tra nội dung → mark SENT/SentAt, update request COMPLETED/CompletedAt theo code, notification/audit → commit.
6. User đọc GET `/api/user/review-requests/{id}/professional-review`.

`alt [Doctor chưa VERIFIED/share revoked/wrong owner] 403/404`; `[request state changed] 409`; `[invalid review] 422`. Căn cứ: `backend/doctor.py:233`, `:368`, `:403`, `:411`; `backend/professional_reviews.py:175`, `:188`, `:205`, `:221`, `:253`.

## SD-10 — Trao đổi tin nhắn

**Lifeline:** User/Doctor → `MessagingPage.jsx` → `messagingApi` → `consultation_router` → `access/send_message/mark_read` → SQL ConsultationMessages/Notifications/AuditLogs.

1. GET `/api/{role}/consultations` hoặc `/unread` lấy conversation đã đủ eligibility.
2. GET `/{request_id}/messages?before_id&limit` → access guard → rows → reply items/next_before_id.
3. POST `/{request_id}/messages` body `{client_message_id:UUID,content}` → lock request → xác thực pair/eligibility.
4. `[idempotency match]` reply message/replayed=true HTTP 200; `[new ID]` insert ConsultationMessages + NEW_MESSAGE Notification + AuditLog; commit → 201.
5. PATCH `/{request_id}/read?through_id` → update IsRead/ReadAt; nếu không còn unread thì mark notification đọc.
6. UI cập nhật danh sách/tin nhắn/unread count; frontend có polling loop theo hook `useMessagingPoll`.

`alt [wrong participant/share/verified] 404/403`, `[same client ID with different content] 409`, `[rate quota] 429`. Căn cứ: `backend/messaging.py:103`, `:180`, `:196`, `:236`, `:259`; `frontend/src/services/messagingApi.js`.

## SD-11 — Hỏi Gemini AI giáo dục

**Lifeline:** User → `AIChat.jsx` → `/api/chat` → `ai_chat.send_chat` → allowlist/policy → Gemini GenAI SDK (external) → SQL ChatSessions/ChatMessages.

1. User nhập question và explicit consent; UI gửi `ChatRequest(question,session_id?,share_analysis?,consent_to_gemini)`.
2. Backend kiểm tra API key, consent, identifier regex, rate limit; `educational_prompt(question)` match một chủ đề và trả canned prompt.
3. `alt [không map topic]`: `400`, không gọi SDK. `alt [không consent/key/PII]`: reject trước provider.
4. `[topic hợp lệ]`: backend gửi `SYSTEM_PROMPT + canned educational prompt` qua `genai.Client(...).models.generate_content(model=GEMINI_MODEL,contents=...,config=...)`; call sync, timeout HTTP client 45s.
5. SDK reply text; route lưu session/message user+assistant; trả `{answer,session_id,...}`.
6. `alt [429/timeout/401-403/404/503/provider error]`: `_gemini_error` map status; không hiển thị key.

`share_analysis` DTO không được thêm vào provider contents. Không gửi ảnh/PII/result. Gemini line is an actual integration, but online service NOT TESTED in 21.4.5; test is mock only. Căn cứ: `backend/ai_chat.py:34`, `:98`, `:106`, `:180`, `:194`, `:118`; `frontend/src/AIChat.jsx`.

## SD-12 — Xuất báo cáo

**Lifeline:** User → History/Statistics UI → `historyApi`/`statisticsApi` → `reports.export_*` → `db/statistics` → `excel_service`/`pdf_service` → HTTP response.

1. Actor chọn định dạng và filter; frontend gọi GET `/api/reports/history/excel|csv`, `/statistics/pdf|excel`, `/statistics/advanced/excel|csv` hoặc `/analysis/{id}/pdf`.
2. Backend kiểm tra Bearer, validate filters, query theo UserID.
3. `alt [PDF]` `create_analysis_pdf`/`create_statistics_pdf` → ReportLab; `[Excel]` build workbook với openpyxl; `[CSV]` serialize/escape formula prefix.
4. Reply attachment content + Content-Disposition/media type; browser tải hoặc tạo blob preview.
5. SQL chỉ đọc dữ liệu report; export audit nếu endpoint gọi `write_audit_log`.

`alt [filter/path ownership/data error]`: 400/404/500. Căn cứ: `backend/reports.py:30`, `:123`, `:268`, `:310`, `:372`, `backend/pdf_service.py:222`, `:848`, `backend/excel_service.py`.

## SD-13 — Admin quản lý tài khoản

**Lifeline:** Admin → AdminUsers.jsx/Admin API → `admin.patch_admin_user_status|role` → security dependency → SQL Users/AuthSessions/Notifications/AuditLogs.

1. GET `/api/admin/users`/`/{user_id}` tìm và xem chi tiết.
2. PATCH `/api/admin/users/{id}/status` body `{is_active}` hoặc `/role` body `{role}`.
3. Admin dependency xác nhận role; trong transaction `lock_account_change` re-read/lock actor Admin và target.
4. `[target Admin cuối bị khóa]`/`[actor tự khóa/tự hạ role]` trả 409, rollback.
5. Nếu thay đổi hợp lệ, UPDATE Users; lock account revoke `AuthSessions`; ghi notification/audit; COMMIT.
6. Reply message/status; UI refresh.

Căn cứ: `backend/admin.py:172`, `:190`, `:247`, `frontend/src/services/adminApi.js:154`.

## SD-14 — Admin xét duyệt hồ sơ Doctor

**Lifeline:** Admin → AdminDoctors.jsx → `adminDoctorApi.verifyAdminDoctor` → `admin_doctors.verify_doctor/process_doctor_decision` → SQL Users/DoctorProfiles/Notifications/AuditLogs.

1. GET `/api/admin/doctors` rồi GET `/{doctor_id}` trả profile + `revision`.
2. Admin chọn action; verify gửi `{credentials_checked:true,revision,note}`, reject/revoke gửi note.
3. POST `/api/admin/doctors/{id}/verify|reject|revoke` → require_admin.
4. `process_doctor_decision`: lock/recheck Admin actor; đọc Doctor/user/profile; validate role, state, self-review, active.
5. `alt [verify real profile]`: cần `credentials_checked`, note, revision khớp, trường profile bắt buộc; `alt [reject/revoke]`: note bắt buộc.
6. Update DoctorProfiles status/verified metadata; notification + AuditLogs; COMMIT.
7. Reply decision/status/is_demo; React làm mới trang Doctor.

`alt [stale revision/state/required field]`: 409; thiếu note/check `400`; sai actor `403`. Căn cứ: `backend/admin_doctors.py:32`, `:267`, `:515`, `:535`, `:553`; `frontend/src/services/adminDoctorApi.js:16`.

## SD-15 — Xem/đánh giá mô hình AI

**Lifeline:** User/Admin → `ModelEvaluation.jsx` → `modelEvaluationApi` → `model_evaluation.latest_evaluation` → JSON evaluation report + SQL ModelEvaluations → chart file store.

1. GET `/api/ai/model-info` trả checkpoint/model readiness; GET `/api/model-evaluation/latest` trả latest report.
2. `latest_evaluation`: load `mobilenetv2_deep_evaluation.json`; map metrics và bỏ absolute path/sample_grid; INSERT snapshot `ModelEvaluations`; trả `evaluation_id`.
3. UI gọi GET `/history`, `/{id}`, `/charts/{kind}`; backend xóa chart_directory/configuration_json khỏi response; serve chart nằm dưới `CHART_ROOT`.
4. Reply JSON/PNG; không kích hoạt training.

`alt [report/evaluation/chart absent] 404`; `latest` có thể trả `evaluation_id=null` nếu insert snapshot lỗi nhưng report đọc được. Căn cứ: `backend/model_evaluation.py:28`, `:66`, `:82`, `:90`, `:103`; `frontend/src/services/modelEvaluationApi.js`.

## Thứ tự Lifeline và tên lớp

Không tạo `AnalysisController`, `UserService` hay ORM entity như thể có trong code. Trong StarUML có thể dùng lifeline module/function names ở bảng trên; `SQL Server`/`Gemini API` là lifeline hệ thống ở Sequence Diagram (không phải Actor của Use Case, trừ Gemini ngoài ranh giới). Boundary/Control/Entity chỉ là stereotype vẽ.
