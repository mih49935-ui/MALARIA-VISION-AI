# Đặc tả Use Case — MALARIA VISION AI

## 1. Ký hiệu và quy ước vẽ StarUML

- System boundary: `MALARIA VISION AI` — giao diện React + REST Backend.
- Actors nội bộ: `User`, `Doctor`, `Admin`. Actor ngoài: `Gemini Developer API` chỉ gắn với UC-10 khi đủ điều kiện gọi provider.
- **Không có Actor** SQL Server, MobileNetV2, filesystem, FastAPI hay trình duyệt; đó là lifeline/thành phần nội bộ.
- Không có Generalization giữa User/Doctor/Admin trong mã. Đây là các role loại trừ được kiểm tra bằng dependency RBAC; Doctor không phải specialization UML của User.
- Actor—Use Case: solid Association, không có hướng dữ liệu bắt buộc.
- `<<include>>`: mũi tên dependency nét đứt, đầu mũi tên rỗng **từ use case cơ sở tới use case được include**.
- `<<extend>>`: nét đứt, đầu mũi tên rỗng **từ use case mở rộng tới use case cơ sở**; guard/điểm mở rộng ghi tại dưới đây.
- Các API yêu cầu JWT đều có tiền điều kiện `Bearer` hợp lệ. JWT/RBAC là guard ở Boundary/Controller, không tách thành một use case dùng chung để tránh làm rối diagram.

## 2. Actor

| Actor | Vai trò và giới hạn |
|---|---|
| User | Tài khoản User; chỉ thao tác dữ liệu thuộc tài khoản; có thể yêu cầu Doctor xem xét khi đồng ý chia sẻ. |
| Doctor | Tài khoản Doctor; xem profile/trạng thái; chỉ thao tác clinical nếu đã xác minh, active, được gán trong request và share còn hiệu lực. |
| Admin | Quản trị tài khoản, xét duyệt Doctor, dashboard/audit/security/announcement. Không có quyền đọc nội dung phân tích/hội thoại riêng chỉ do role Admin. |
| Gemini Developer API | Hệ thống ngoài được backend gọi tùy chọn; chỉ nhận prompt server-authored từ chủ đề allowlist sau consent và khi key/model cấu hình. Không nhận ảnh, PII hoặc kết quả phân tích. |

## 3. Sơ đồ Use Case tổng quát

Vẽ các use case sau trong boundary. Association: User nối UC-01–UC-13, UC-16; Doctor nối UC-01, UC-02, UC-03, UC-11, UC-14–UC-17; Admin nối UC-02, UC-03, UC-09, UC-11, UC-18–UC-22. Gemini API nối UC-10 ở phía Backend.

| Mã | Tên Use Case | Actor chính | API căn cứ |
|---|---|---|---|
| UC-01 | Đăng ký tài khoản | User, Doctor | `POST /api/auth/register` |
| UC-02 | Đăng nhập và đăng xuất | User, Doctor, Admin | `POST /api/auth/login`, `/api/auth/logout` |
| UC-03 | Quản lý tài khoản cá nhân | User, Doctor, Admin | `/api/auth/me`, `/profile`, `/change-password` |
| UC-05 | Phân tích ảnh tế bào máu | User | `POST /api/ai/predict` |
| UC-06 | Tra cứu lịch sử phân tích | User | `GET /api/history`, `/api/history/{analysis_id}` |
| UC-07 | Tạo và xem Grad-CAM | User | `/api/gradcam/{analysis_id}`, `/image` |
| UC-08 | Xem thống kê và xuất báo cáo | User | `/api/statistics*`, `/api/reports/*` |
| UC-09 | Xem đánh giá mô hình AI | User, Admin | `/api/model-evaluation/*` |
| UC-10 | Hỏi trợ lý AI giáo dục | User | `/api/chat`; Gemini ngoài hệ thống tùy chọn |
| UC-11 | Xem và xử lý thông báo | User, Doctor, Admin | `/api/{role}/notifications/*` |
| UC-12 | Tìm bác sĩ và gửi yêu cầu xem xét | User | `/api/user/doctors`, `/api/user/review-requests` |
| UC-13 | Theo dõi/hủy yêu cầu xem xét | User | `/api/user/review-requests*`, cancel |
| UC-14 | Tiếp nhận/từ chối yêu cầu | Doctor | `/api/doctor/reviews/{id}/accept|reject` |
| UC-15 | Lập và gửi phản hồi chuyên môn | Doctor | `/api/doctor/reviews/{id}/professional-review/*` |
| UC-16 | Trao đổi tin nhắn | User, Doctor | `/api/{role}/consultations/*` |
| UC-17 | Quản lý hồ sơ và trạng thái Doctor | Doctor | `/api/doctor/profile`, `/verification-status` |
| UC-18 | Xem dashboard/giám sát | Admin | `/api/admin/status`, `/dashboard`, `/security` |
| UC-19 | Quản lý tài khoản người dùng | Admin | `/api/admin/users*` |
| UC-20 | Xét duyệt hồ sơ Doctor | Admin | `/api/admin/doctors/{id}/{verify,reject,revoke}` |
| UC-21 | Tra cứu nhật ký và bảo mật | Admin | `/api/admin/audit-logs*`, `/security` |
| UC-22 | Phát thông báo mẫu | Admin | `POST /api/admin/notifications/announcements` |

**Quan hệ có căn cứ:**

- UC-05 `<<include>>` UC-05a **Kiểm tra/tiền xử lý ảnh**, UC-05b **Phân loại MobileNetV2**, UC-05c **Lưu kết quả lịch sử**. Mũi tên từ UC-05 tới từng use case con; ba bước được thực hiện trong API phân tích thành công.
- UC-07 `<<extend>>` UC-06 tại extension point “xem ảnh giải thích”; guard `[User yêu cầu tạo/xem Grad-CAM]`. Mũi tên UC-07 → UC-06; backend có API riêng/lazy generation.
- UC-12 `<<include>>` UC-12a **Ghi quyền chia sẻ có consent**. Mũi tên UC-12 → UC-12a; `create_review_request` chỉ tạo request sau consent và share hợp lệ.
- UC-15 `<<extend>>` UC-14 tại extension point “yêu cầu đã được tiếp nhận”; guard `[Request IN_REVIEW và Doctor đủ điều kiện]`. Mũi tên UC-15 → UC-14. Có thể lưu Draft rồi Submit.
- Không vẽ include cho JWT, SQL, audit, notification hay model load chỉ nhằm thêm hình: đó là guard/side effect/chi tiết nội bộ; không phải use case độc lập do actor khởi tạo trong luồng này.
- Generalization: không có.

## 4. Sơ đồ riêng User

Actor: `User`; các oval: UC-01, UC-02, UC-03, UC-05, UC-06, UC-07, UC-08, UC-09, UC-10, UC-11, UC-12, UC-13, UC-16. Gemini không nối trực tiếp User với Gemini; actor Gemini chỉ liên hệ UC-10 từ phía hệ thống. Association/API/guard lấy theo bảng tổng quát; Use Case chuyên môn nằm tại `backend/user_portal.py`, `main.py`, `gradcam.py`, `reports.py`.

## 5. Sơ đồ riêng Doctor

Actor: `Doctor`; các oval: UC-01, UC-02, UC-03, UC-11, UC-14, UC-15, UC-16, UC-17. Đánh dấu note `{UC-14, UC-15, UC-16, UC-ảnh chia sẻ cần Doctor VERIFIED, account/profile active, đúng Doctor, share còn hiệu lực; demo profile không được truy cập clinical ở runtime non-DEMO}`. UC-17 xem trạng thái/hồ sơ có thể dùng trước xác minh; không đặt guard clinical nhầm cho trang profile. API: `backend/doctor.py`, `professional_reviews.py`, `messaging.py`.

## 6. Sơ đồ riêng Admin

Actor: `Admin`; các oval: UC-02, UC-03, UC-09, UC-11, UC-18, UC-19, UC-20, UC-21, UC-22. Không nối Admin với ảnh/phân tích riêng, hội thoại hay hồ sơ bệnh nhân User. API Admin đều qua `require_admin`; thay đổi role/status có kiểm tra bảo vệ Admin cuối cùng, tự khóa/tự hạ role bị chặn. API: `backend/admin.py`, `admin_doctors.py`, `admin_monitoring.py`, `notifications.py`.

## 7. Bảng đặc tả các Use Case nghiệp vụ trọng tâm

### UC-01 — Đăng ký tài khoản

1. **Mã:** UC-01.
2. **Tên:** Đăng ký tài khoản.
3. **Tác nhân:** User hoặc Doctor.
4. **Mô tả:** Tạo tài khoản; role Admin không được tự đăng ký. Doctor đồng thời có profile `PENDING`.
5. **Điều kiện trước:** Chưa có email trùng; request hợp lệ; quota đăng ký chưa vượt.
6. **Điều kiện sau:** `Users`, `AuthSessions`, audit được ghi cùng transaction; Doctor có thêm `DoctorProfiles`; trả Bearer token/user/verification summary.
7. **Luồng chính:** Actor nhập form → `POST /api/auth/register` (`RegisterRequest`) → chuẩn hóa email/tên, kiểm tra duplicate → hash mật khẩu → insert Users → nếu Doctor insert DoctorProfiles PENDING → audit → issue session JWT → commit → trả token.
8. **Thay thế:** Role User bỏ qua tạo Doctor profile. Unique email xung đột đồng thời được ánh xạ thành lỗi email đã tồn tại.
9. **Ngoại lệ:** Dữ liệu sai `422`; duplicate/quota `400/429`; SQL không hoàn tất `500`; không trả password hash.
10. **Quy tắc:** `RegisterRequest.role` chỉ `User|Doctor`; User cần chấp nhận điều khoản; Doctor khai báo specialization/qualification/workplace/years/biography; mật khẩu lưu dạng hash Argon2id.

Căn cứ: `backend/auth.py:95`, `backend/schemas.py:6`, `backend/security.py:58`; API frontend `frontend/src/services/authApi.js:47`.

### UC-02 — Đăng nhập và đăng xuất

1. **Mã:** UC-02.
2. **Tên:** Đăng nhập và đăng xuất.
3. **Tác nhân:** User, Doctor, Admin.
4. **Mô tả:** Phát hành JWT session và thu hồi khi logout.
5. **Điều kiện trước:** Tài khoản tồn tại, active; thông tin đúng.
6. **Điều kiện sau:** Login tạo `AuthSessions`/audit/cập nhật LastLoginAt; logout ghi RevokedAt.
7. **Luồng chính:** Gửi email/mật khẩu → `POST /api/auth/login` → verify hash → khóa/đọc tài khoản trong transaction → issue JWT `{sub,jti,iat,exp,iss,aud}` và insert session → commit → client dùng Bearer → `POST /api/auth/logout` → xác minh current user → revoke jti.
8. **Thay thế:** Khởi tạo phiên mới nếu login lại; kiểm tra `/api/auth/me` trả user và verification summary.
9. **Ngoại lệ:** Credential sai/tài khoản inactive `401`; token sai/expired/revoked `401`; SQL session service unavailable `503`; rate limit `429`.
10. **Quy tắc:** Mỗi request kiểm tra claims và bản ghi session còn hạn/chưa revoke; đổi mật khẩu hoặc khóa account revoke session theo luồng hiện hành.

Căn cứ: `backend/auth.py:152`, `backend/auth.py:277`, `backend/security.py:88`, `backend/security.py:121`, `backend/security.py:152`.

### UC-04 — Đã loại khỏi nghiệp vụ hiện hành

Không vẽ UC quản lý hồ sơ bệnh nhân trong StarUML. Bảng `dbo.Patients`, FK và snapshot Patient cũ vẫn được giữ trong SQL để bảo toàn dữ liệu; router/API không được đăng ký trong ứng dụng sau bước 21.5.1A. Việc xóa vật lý schema/dữ liệu cần phê duyệt riêng.

### UC-05 — Phân tích ảnh tế bào máu

1. **Mã:** UC-05.
2. **Tên:** Phân tích ảnh tế bào máu.
3. **Tác nhân:** User.
4. **Mô tả:** Phân loại một ảnh đầu vào bằng checkpoint MobileNetV2 cục bộ, trả xác suất/lớp và lưu lịch sử.
5. **Điều kiện trước:** User có JWT; checkpoint tồn tại; ảnh hợp lệ.
6. **Điều kiện sau:** `AnalysisHistory` được ghi với UserID/ModelID/kết quả/path; file private được chuẩn hóa. Nếu DB ghi thất bại, file vừa tạo bị dọn.
7. **Luồng chính:** POST multipart `/api/ai/predict` chỉ có `file` → lấy `UserID` từ JWT/quota → validate ảnh → `predict_blood_cell` → lưu private image → `insert_analysis` lưu kết quả theo tài khoản (các cột Patient nullable đều NULL) → audit → trả prediction/probabilities/history ID.
8. **Thay thế:** Không có chế độ chọn đối tượng hoặc metadata hồ sơ trong luồng phân tích mới. Bản ghi cũ có snapshot vẫn được giữ và chỉ owner hợp lệ truy cập.
9. **Ngoại lệ:** Metadata hồ sơ không hỗ trợ `422`; upload sai `400/413`; model unavailable `503`; lỗi SQL `500` và cleanup file.
10. **Quy tắc:** JPG/JPEG/PNG/WEBP; tối đa 10 MiB, side ≤4096, pixel ≤8,000,000; resize RGB 224×224; preprocess MobileNetV2 một lần; sigmoid là xác suất `Uninfected`; `>=0.5` thành Uninfected, ngược lại Parasitized. Đây là phân loại nghiên cứu, không phải chẩn đoán.

Căn cứ: `backend/main.py:441`, `backend/ai_inference.py:68`, `:129`, `backend/db.py:194`, `:315`, `:375`.

### UC-06 — Tra cứu lịch sử phân tích

1. **Mã:** UC-06.
2. **Tên:** Tra cứu lịch sử phân tích.
3. **Tác nhân:** User.
4. **Mô tả:** Xem danh sách phân trang/lọc và chi tiết của các lần phân tích thuộc tài khoản.
5. **Điều kiện trước:** JWT User hợp lệ.
6. **Điều kiện sau:** Không thay đổi bản ghi; response không vượt scope owner.
7. **Luồng chính:** `GET /api/history` query filters → `get_history_page(UserID,...)` → map fields → trả counts/page/history; mở detail bằng `/api/history/{analysis_id}`.
8. **Thay thế:** Tìm theo mã phân tích, kết quả dự đoán, ngày; sắp xếp asc/desc; xem ảnh gốc nếu file còn hợp lệ.
9. **Ngoại lệ:** filter/sort/time sai `400`; record ngoài owner hoặc không tồn tại `404`; ảnh không khả dụng `404`.
10. **Quy tắc:** Mọi query gắn UserID hiện tại; metadata hồ sơ chỉ còn ở các bản ghi lịch sử legacy.

Căn cứ: `backend/main.py:176`, `:254`, `:277`, `backend/db.py:405`, `:460`.

### UC-07 — Tạo và xem Grad-CAM

1. **Mã:** UC-07.
2. **Tên:** Tạo và xem Grad-CAM.
3. **Tác nhân:** User.
4. **Mô tả:** Sinh hoặc dùng lại Grad-CAM cho analysis owner; trả heatmap/overlay qua route private.
5. **Điều kiện trước:** JWT có quyền trên analysis; original file path nằm trong private image root; checkpoint và target layer khả dụng.
6. **Điều kiện sau:** `GradCAMResults` được tạo/reused và file overlay lưu private.
7. **Luồng chính:** POST `/api/gradcam/{analysis_id}` → owner query → reuse nếu cùng layer/version hoặc `generate_gradcam` → repository upsert/insert → GET `/image?kind=overlay` → FileResponse.
8. **Thay thế:** Client lấy metadata bằng GET endpoint; nếu kết quả đã tồn tại đúng `Conv_1`/version, trả `reused=true`.
9. **Ngoại lệ:** Sai path/kind `422/404`; record khác owner `404`; model/layer/image error được ánh xạ HTTP, không tạo file public.
10. **Quy tắc:** Layer `Conv_1`, algorithm `gradcam-v1`; file path được resolve/kiểm tra containment; không phải segmentation mask hay bằng chứng chẩn đoán.

Căn cứ: `backend/gradcam.py:40`, `:131`, `:164`; `backend/gradcam_service.py:13`, `:27`, `:53`.

### UC-08 — Xem thống kê và xuất báo cáo

1. **Mã:** UC-08.
2. **Tên:** Xem thống kê và xuất báo cáo.
3. **Tác nhân:** User.
4. **Mô tả:** Xem thống kê theo dữ liệu owner, xuất history/statistics/analysis PDF, XLSX hoặc CSV.
5. **Điều kiện trước:** JWT User hợp lệ; filter hợp lệ.
6. **Điều kiện sau:** File trả response; audit export nếu endpoint có ghi audit; không lưu file báo cáo thành record nghiệp vụ.
7. **Luồng chính:** GET statistics/report với query filters → parse range/date → query scoped data → generate PDF/XLSX/CSV → trả attachment.
8. **Thay thế:** Range all/today/7d/30d hoặc date range; personal filter tùy route.
9. **Ngoại lệ:** Range/filter sai `400`; record không thuộc owner `404`; lỗi tạo file `500`.
10. **Quy tắc:** Excel bytes là XLSX; PDF tạo bởi ReportLab; CSV escape giá trị formula; export không đổi phạm vi owner.

Căn cứ: `backend/statistics.py:59`, `backend/reports.py:30`, `:123`, `:268`, `:310`, `:372`, `:438`, `:484`.

### UC-09 — Xem đánh giá mô hình AI

1. **Mã:** UC-09.
2. **Tên:** Xem đánh giá mô hình AI.
3. **Tác nhân:** User, Admin.
4. **Mô tả:** Đọc latest/history/detail/charts từ evaluation report hiện có.
5. **Điều kiện trước:** JWT hợp lệ; report/chart tồn tại.
6. **Điều kiện sau:** `GET latest` có thể thêm snapshot vào `ModelEvaluations`; các API còn lại chỉ đọc.
7. **Luồng chính:** `GET /api/model-evaluation/latest` → load JSON report → map public fields/redact absolute path → insert evaluation row → trả metrics/charts; history/detail/chart đọc bằng ID/kind.
8. **Thay thế:** Latest không có báo cáo trả 404; chart cụ thể tải qua `/charts/{kind}`.
9. **Ngoại lệ:** Không có report/evaluation/chart `404`; user không truyền path nội bộ.
10. **Quy tắc:** Metrics là snapshot từ file report; đây không phải huấn luyện; API yêu cầu JWT nhưng không dùng role Admin riêng.

Căn cứ: `backend/model_evaluation.py:28`, `:66`, `:82`, `:90`, `:103`, `backend/model_evaluation_repository.py:16`.

### UC-10 — Hỏi trợ lý AI giáo dục

1. **Mã:** UC-10.
2. **Tên:** Hỏi trợ lý AI giáo dục.
3. **Tác nhân:** User; Gemini Developer API (actor ngoài, tùy chọn).
4. **Mô tả:** Chọn câu hỏi giáo dục được allowlist, xác nhận consent và nhận câu trả lời; lưu lịch sử phiên.
5. **Điều kiện trước:** JWT User; `GEMINI_API_KEY` có; consent true; question không chứa identifier và map vào topic được chấp nhận.
6. **Điều kiện sau:** User/assistant message và session được lưu; không gửi dữ liệu bệnh nhân/kết quả/ảnh đến Gemini.
7. **Luồng chính:** POST `/api/chat` → kiểm tra key/consent/PII/allowlist/rate limit → chọn prompt server-authored → gọi `client.models.generate_content(model=GEMINI_MODEL,...)` → lưu message/session → trả answer/session id.
8. **Thay thế:** Dùng session hiện có thuộc user hoặc tạo session mới; không đồng ý consent thì từ chối trước provider.
9. **Ngoại lệ:** Key thiếu `503`; consent/scope/question không hợp lệ `400`; quota `429`; timeout `504`; API/provider/model error ánh xạ `502/503`.
10. **Quy tắc:** Câu hỏi tự do không gửi nguyên văn; Gemini chỉ hỗ trợ giáo dục, không chẩn đoán/kê đơn; không gửi `share_analysis` context hoặc PII. Lượt nghiệm thu chỉ mock; API thật NOT TESTED.

Căn cứ: `backend/ai_chat.py:98`, `:106`, `:180`, `:194`, `:322`.

### UC-12/13 — Gửi, theo dõi hoặc hủy yêu cầu Doctor xem xét

1. **Mã:** UC-12/13.
2. **Tên:** Gửi yêu cầu Doctor xem xét / Theo dõi và hủy yêu cầu.
3. **Tác nhân:** User.
4. **Mô tả:** Tìm Doctor đủ điều kiện, chia sẻ analysis có consent, tạo request; theo dõi hoặc hủy request còn mở.
5. **Điều kiện trước:** Analysis thuộc User; Doctor eligible/verified; consent true; không có request mở trùng.
6. **Điều kiện sau:** `AnalysisShares` active và `ReviewRequests` PENDING/IsOpen; notification/audit theo transaction.
7. **Luồng chính:** `GET /api/user/doctors` → chọn Doctor → `POST /api/user/review-requests` body analysis_id, doctor_id, title, consent → backend kiểm tra owner/eligibility/consent → tạo share/request → trả request_id → list/detail.
8. **Thay thế:** User cancel bằng PATCH `/review-requests/{id}/cancel` với reason nếu state cho phép; request/filter list theo state.
9. **Ngoại lệ:** Không sở hữu analysis/Doctor không eligible/không consent/trùng request `4xx`; User khác bị che bằng 404.
10. **Quy tắc:** Request và share ghép đúng ShareID/AnalysisID/Owner/Doctor; open request unique theo AnalysisID/UserID/DoctorID; share revoke làm Doctor mất quyền.

Căn cứ: `backend/user_portal.py:44`, `:131`, `:253`, `:323`, `:349`; `backend/messaging.py:310`.

### UC-14/15 — Doctor tiếp nhận và phản hồi chuyên môn

1. **Mã:** UC-14/15.
2. **Tên:** Tiếp nhận yêu cầu / Lập và gửi phản hồi chuyên môn.
3. **Tác nhân:** Doctor.
4. **Mô tả:** Doctor được chỉ định nhận/từ chối request, xem ảnh shared, lưu draft và gửi review response.
5. **Điều kiện trước:** JWT Doctor VERIFIED; account/profile active; request được giao đúng Doctor; share active/chưa hết hạn.
6. **Điều kiện sau:** Accept chuyển PENDING → IN_REVIEW/AcceptedAt; reject chuyển REJECTED; submit tạo/cập nhật response SENT và hoàn tất request theo source.
7. **Luồng chính:** GET reviews → accept PATCH → xem review/ảnh → POST/PUT draft → POST submit → API trả state/response; thông báo User.
8. **Thay thế:** Reject cần reason; draft có thể sửa trước submit; request có thể chưa đủ eligibility nên không hiện.
9. **Ngoại lệ:** Sai role/not verified `403`; request khác Doctor/ineligible che `404`; state conflict `409`; nội dung validation `422`.
10. **Quy tắc:** Chỉ 1 ReviewResponse trên Request; `ReviewResult` trong enum CHECK; Comments không rỗng; draft khác sent; share revoke khóa ảnh/consultation.

Căn cứ: `backend/doctor.py:233`, `:368`, `:403`, `:411`; `backend/professional_reviews.py:119`, `:175`, `:188`, `:205`, `:221`.

### UC-16 — Trao đổi tin nhắn

1. **Mã:** UC-16.
2. **Tên:** Trao đổi tin nhắn User–Doctor.
3. **Tác nhân:** User, Doctor.
4. **Mô tả:** Trao đổi trong hội thoại của review đã tiếp nhận và còn eligible.
5. **Điều kiện trước:** User là owner hoặc Doctor được chỉ định/đã xác minh; request IN_REVIEW/COMPLETED; share active.
6. **Điều kiện sau:** Tin nhắn được lưu, notification tạo; mark read cập nhật trạng thái.
7. **Luồng chính:** list conversations/unread → GET messages → POST message (`client_message_id`, `content`) → backend kiểm tra access/lock/dedupe/quota → INSERT message/notification/audit → response 201.
8. **Thay thế:** Gửi lại cùng `client_message_id` và cùng nội dung trả replay `200`; mark read tới `through_id`.
9. **Ngoại lệ:** Không có quyền `404/403`; idempotency key dùng lại nội dung khác `409`; quá nhanh `429`; payload `422`.
10. **Quy tắc:** Tin nhắn không rỗng, ≤2000 ký tự; unique `(RequestID,SenderUserID,ClientMessageID)` khi client ID có; sender != receiver; role routing riêng.

Căn cứ: `backend/messaging.py:86`, `:103`, `:196`, `:236`, `:259`.

### UC-17/20 — Quản lý và xét duyệt hồ sơ Doctor

1. **Mã:** UC-17/20.
2. **Tên:** Quản lý hồ sơ Doctor / Xét duyệt hồ sơ Doctor.
3. **Tác nhân:** Doctor, Admin.
4. **Mô tả:** Doctor khai báo profile; Admin kiểm tra revision và quyết định verify/reject/revoke.
5. **Điều kiện trước:** Admin JWT cho decision; Doctor profile tồn tại, role/account đúng; verify yêu cầu hồ sơ đủ trường.
6. **Điều kiện sau:** `DoctorProfiles.VerificationStatus`, VerifiedBy/At/Note, notification/audit được ghi; quyền clinical cập nhật theo status.
7. **Luồng chính:** Doctor POST/PUT profile → status PENDING → Admin list/detail lấy revision → POST verify với `credentials_checked`, `revision`, `note` → recheck Admin + lock hồ sơ → so revision/required fields → commit VERIFIED.
8. **Thay thế:** Admin reject PENDING với note; revoke VERIFIED với note; Doctor sửa hồ sơ và resubmit khi bị reject.
9. **Ngoại lệ:** Sai role `403`; revision cũ `409`; thiếu bằng chứng/field `400/409`; trạng thái không hợp lệ `409`.
10. **Quy tắc:** Admin không tự xác minh hồ sơ của mình; xác minh thật yêu cầu credentials_checked, revision khớp, note; demo profile được đánh dấu mô phỏng và không mở quyền clinical trong non-DEMO.

Căn cứ: `backend/doctor.py:668`, `:770`; `backend/admin_doctors.py:267`, `:515`, `:535`, `:553`.

### UC-19 — Quản lý tài khoản

1. **Mã:** UC-19.
2. **Tên:** Quản lý tài khoản người dùng.
3. **Tác nhân:** Admin.
4. **Mô tả:** Tìm/lọc/xem tài khoản, khóa/mở hoặc đổi role.
5. **Điều kiện trước:** Admin active và JWT hợp lệ.
6. **Điều kiện sau:** Users thay đổi nếu status/role khác; lock revoke toàn bộ session; audit/notification được ghi.
7. **Luồng chính:** GET users/detail → PATCH status hoặc role → backend re-lock/recheck actor Admin trong transaction → bảo vệ Admin cuối → update → revoke sessions nếu lock/role cần → commit.
8. **Thay thế:** Target đã có giá trị yêu cầu trả thành công idempotent mà không update.
9. **Ngoại lệ:** tự khóa/tự hạ quyền `409`; khóa Admin cuối `409`; target không có `404`; actor hết quyền `401/403`.
10. **Quy tắc:** Không tự đổi role mình; không vô hiệu hóa Admin active cuối; tài khoản bị khóa không dùng token cũ.

Căn cứ: `backend/admin.py:60`, `:141`, `:172`, `:190`, `:247`.

## 8. Mâu thuẫn/giới hạn cần thể hiện trong báo cáo

- API `POST /api/predict` còn tồn tại nhưng trả `503`; dùng `POST /api/ai/predict`.
- `/api/model-evaluation/latest` có thể ghi snapshot khi là GET.
- Không vẽ “Đăng nhập với Google”, khôi phục email, OCR, nhận diện nhiều tế bào, thanh toán, quản lý dataset hay Admin xem bệnh nhân; source hiện tại không chứng minh các chức năng này.
- Mã audit/notification là side effect nghiệp vụ, không nhất thiết thành oval riêng ở sơ đồ tổng quát.

Khi chia sẻ, User chọn kết quả của mình và bác sĩ đủ điều kiện rồi xác nhận đồng ý. Hộp thoại hiển thị mã phân tích, kết quả, độ tin cậy, mô hình và thời gian. Dữ liệu hồ sơ cũ không được đưa vào hộp thoại.
