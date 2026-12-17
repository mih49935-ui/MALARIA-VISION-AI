# Đặc tả Class Diagram — MALARIA VISION AI

## 1. Quy ước biểu diễn trên StarUML

Backend của **MALARIA VISION AI** được xây dựng theo kiến trúc **FastAPI modular routers + service/repository functions + `pyodbc` parameterized SQL**, không sử dụng ORM entity classes (như SQLAlchemy/Django ORM). Do đó, khi vẽ Class Diagram phục vụ báo cáo Chương 3, cần tách rõ hai phần để khớp 100% với mã nguồn thực tế:

1. **Tầng ứng dụng thực tế (Implemented Python Classes & Module Boundaries):** Gồm các lớp thực sự được khai báo trong mã nguồn (Pydantic DTO models, middleware, rate limiter, custom exceptions, `Notice`) và các module chức năng (`auth`, `password_reset`, `admin_operations`, `ai_inference`, `gradcam_service`, ...).
2. **Mô hình miền / Cơ sở dữ liệu (Conceptual / Physical Entity Model):** 17 bảng nghiệp vụ trong `database/schema.sql` và `MalariaAI_DB_DEMO` (16 bảng trên `MalariaAI_DB` chính chưa áp dụng migration OTP). Bảng `dbo.sysdiagrams` là metadata của SQL Server Diagram, **không** đưa vào Class Diagram nghiệp vụ.

---

## 2. Sơ đồ phân gói (Package Diagram)

```text
frontend (React SPA + Vite)
  ├── layouts: UserLayout (13 mục), DoctorLayout (10 mục), AdminLayout (13 mục)
  ├── views/components: App.jsx (AuthScreen, PasswordRecovery), AnalysisPage, GradCAM, History,
  │                     StatisticsPage, UserDoctors, UserReviewRequests, MessagingPage, AIChat,
  │                     ModelEvaluation, SettingsView, DoctorDashboard, DoctorProfile,
  │                     DoctorReviewRequests, DoctorReviewDetail, DoctorProfessionalReviews,
  │                     AdminDashboard, AdminUsers, AdminDoctors, AdminOperations
  └── services: apiFetch, authApi, adminApi, adminDoctorApi, doctorReviewApi, userReviewApi,
                messagingApi, gradcamApi, historyApi, statisticsApi, modelEvaluationApi, notificationsApi
        │
        ▼ HTTPS / HTTP REST (JSON + Multipart, Bearer JWT)
backend (FastAPI — main.py)
  ├── Middleware & Security: RequestBodyLimit, CORSMiddleware, security.py, rate_limits.py, login_rate_limit.py
  ├── Routers: auth.py, password_reset.py, main.py, gradcam.py, statistics.py, reports.py,
  │            user_portal.py, doctor.py, professional_reviews.py, messaging.py, notifications.py,
  │            ai_chat.py, model_evaluation.py, admin.py, admin_doctors.py, admin_operations.py
  ├── Services & AI: ai_inference.py, gradcam_service.py, analysis_assessment.py,
  │                  pdf_service.py, excel_service.py, notification_service.py, audit_service.py,
  │                  admin_monitoring.py
  └── Repositories & DB: db.py, gradcam_repository.py, model_evaluation_repository.py (pyodbc)
        ├──► SQL Server (17 bảng trong schema.sql / MalariaAI_DB_DEMO; 16 bảng trong MalariaAI_DB chính)
        ├──► Local AI & File Store (MobileNetV2 .keras, uploads/analysis, uploads/gradcam, evaluation charts)
        ├──► Gemini Developer API (tùy chọn, allowlist giáo dục)
        └──► SMTP Mail Server (tùy chọn, gửi OTP khôi phục mật khẩu)
```

---

## 3. Các lớp Python thực tế trong mã nguồn (`backend/`)

| Tên lớp | Kế thừa / Kiểu | Module | Thuộc tính chính (`+` public / `-` private) | Phương thức chính |
|---|---|---|---|---|
| `RollingLimit` | Class | `backend/rate_limits.py` | `+ limit: int`, `+ seconds: int`, `+ max_keys: int`, `- _by_key: dict`, `- _lock: Lock` | `+ reserve(key)`, `+ refund(key, ticket)`, `+ require(key)` |
| `RequestBodyLimit` | ASGI Middleware | `backend/request_limits.py` | `+ app`, `+ upload_limit: int`, `+ json_limit: int` | `+ __call__(scope, receive, send)` |
| `Notice` | `NamedTuple` | `backend/notification_service.py` | `+ kind: str`, `+ title: str`, `+ content: str` | *(Immutable data template)* |
| `ImageValidationError` | `ValueError` | `backend/ai_inference.py` | *(Exception)* | *(Raised khi ảnh upload không hợp lệ)* |
| `GradCAMError` | `RuntimeError` | `backend/gradcam_service.py` | *(Exception)* | *(Raised khi sinh Grad-CAM thất bại)* |
| `RegisterRequest` | `BaseModel` | `backend/schemas.py` | `+ full_name: str`, `+ email: EmailStr`, `+ phone: str`, `+ password: str`, `+ confirm_password: str`, `+ role: Literal["User","Doctor"]`, `+ accept_terms: bool`, `+ specialization`, `+ qualification`, `+ workplace`, `+ years_of_experience`, `+ biography` | `+ check_registration()` |
| `LoginRequest` | `BaseModel` | `backend/schemas.py` | `+ email: EmailStr`, `+ password: str` | — |
| `UpdateProfileRequest` | `BaseModel` | `backend/schemas.py` | `+ full_name: str` | — |
| `ChangePasswordRequest` | `BaseModel` | `backend/schemas.py` | `+ current_password: str`, `+ new_password: str`, `+ confirm_new_password: str \| None` | `+ reject_blank_password(value)` |
| `EmailRequest` | `BaseModel` | `backend/password_reset.py` | `+ email: EmailStr` | — |
| `VerifyRequest` | `EmailRequest` | `backend/password_reset.py` | `+ email: EmailStr`, `+ otp: str` (`^[0-9]{6}$`) | — |
| `ResetRequest` | `BaseModel` | `backend/password_reset.py` | `+ reset_token: str`, `+ new_password: str`, `+ confirm_password: str` | — |
| `SharedAnalysisSummary` | `BaseModel` | `backend/ai_chat.py` | `+ predicted_label`, `+ model_name`, `+ confidence`, `+ parasitized_probability`, `+ uninfected_probability` | — |
| `ChatRequest` | `BaseModel` | `backend/ai_chat.py` | `+ question: str`, `+ session_id: int \| None`, `+ share_analysis: SharedAnalysisSummary \| None`, `+ consent_to_gemini: StrictBool` | — |
| `CreateReviewRequest` | `BaseModel` | `backend/user_portal.py` | `+ analysis_id: int`, `+ doctor_id: int`, `+ title: str`, `+ description: str \| None`, `+ additional_note: str \| None`, `+ consent_shared: StrictBool` | — |
| `CancelReviewRequest` | `BaseModel` | `backend/user_portal.py` | `+ reason: str \| None` | — |
| `DoctorProfileRequest` | `BaseModel` | `backend/doctor.py` | `+ full_name`, `+ specialization`, `+ qualification`, `+ workplace`, `+ years_of_experience`, `+ biography` | — |
| `RejectReviewRequest` | `BaseModel` | `backend/doctor.py` | `+ reason: str` | — |
| `ReviewDraft` | `BaseModel` | `backend/professional_reviews.py` | `+ review_result`, `+ comments`, `+ recommendation`, `+ image_quality`, `+ ai_assessment` | — |
| `SendMessage` | `BaseModel` | `backend/messaging.py` | `+ content: str`, `+ client_message_id: UUID` | — |
| `AccountStatusUpdate` | `BaseModel` | `backend/admin.py` | `+ is_active: bool` | — |
| `AccountRoleUpdate` | `BaseModel` | `backend/admin.py` | `+ role: Literal["Admin","Doctor","User"]` | — |
| `DoctorDecisionRequest` | `BaseModel` | `backend/admin_doctors.py` | `+ note: str \| None`, `+ credentials_checked: bool`, `+ revision: str \| None` | — |
| `Announcement` | `BaseModel` | `backend/notifications.py` | `+ template: Literal["maintenance","service_restored"]` | — |

### Các hàm xử lý chính theo module (đặt làm stereotype `<<module>>` nếu vẽ trên UML)

- `backend/auth.py`: `register()`, `login()`, `get_me()`, `update_profile()`, `change_password()`, `logout()`.
- `backend/password_reset.py`: `digest(value)`, `send_otp_smtp(email, otp)`, `request_reset()`, `resend()`, `verify()`, `reset()`.
- `backend/security.py`: `hash_password()`, `verify_password()`, `issue_access_token()`, `decode_access_token()`, `get_current_user()`, `revoke_session()`, `revoke_user_sessions()`, `require_admin()`, `require_doctor()`, `require_user()`, `require_user_or_admin()`, `require_verified_doctor()`.
- `backend/ai_inference.py`: `load_mobilenetv2_model()`, `validate_and_preprocess_image()`, `store_private_image()`, `predict_blood_cell()`.
- `backend/gradcam_service.py`: `generate_gradcam(original_path, model, predicted_label)`.
- `backend/admin_operations.py`: `analyses()`, `review_requests()`, `shares()`, `chat_activity()`, `models()`.
- `backend/admin_monitoring.py`: `monitor_services()`, `dashboard_counts()`, `activity_counts()`.

---

## 4. Mô hình thực thể miền (17 thực thể tương ứng 17 bảng SQL)

Các thực thể dưới đây ánh xạ trực tiếp tới 17 bảng trong `database/schema.sql` và `MalariaAI_DB_DEMO` (trong `MalariaAI_DB` chính chưa có `PasswordResetTokens`). Chi tiết kiểu SQL, `NULL`, `DEFAULT`, `CHECK` xem tại [DATABASE_DICTIONARY.md](DATABASE_DICTIONARY.md).

1. **`Users`**: `UserID (PK)`, `FullName`, `Email (UQ)`, `Phone`, `PasswordHash {sensitive}`, `Role`, `IsActive`, `CreatedAt`, `UpdatedAt`, `LastLoginAt`.
2. **`AuthSessions`**: `TokenID (PK, uniqueidentifier)`, `UserID (FK)`, `IssuedAt`, `ExpiresAt`, `RevokedAt`.
3. **`PasswordResetTokens`** *(bổ sung ở gói cài đặt `schema.sql` và `MalariaAI_DB_DEMO`)*: `ResetID (PK)`, `UserID (FK)`, `OtpHash {sensitive}`, `ExpiresAt`, `Attempts`, `UsedAt`, `ResetTokenHash {sensitive}`, `ResetTokenExpiresAt`, `CreatedAt`.
4. **`DoctorProfiles`**: `DoctorID (PK)`, `UserID (FK, UQ)`, `FullName`, `Specialization`, `Qualification`, `Workplace`, `YearsOfExperience`, `Biography`, `AvatarUrl`, `VerificationStatus`, `VerifiedBy (FK)`, `VerifiedAt`, `VerificationNote`, `IsDemo`, `IsActive`, `CreatedAt`, `UpdatedAt`.
5. **`AIModels`**: `ModelID (PK)`, `ModelName`, `Version`, `ModelPath`, `Accuracy`, `PrecisionScore`, `RecallScore`, `F1Score`, `CreatedAt`.
6. **`ModelEvaluations`**: `EvaluationID (PK)`, `ModelID (FK)`, `DatasetName`, `TestSamples`, `Accuracy`, `Precision`, `Recall`, `Specificity`, `F1Score`, `RocAuc`, `TestLoss`, `TruePositive`, `TrueNegative`, `FalsePositive`, `FalseNegative`, `AverageInferenceTimeMs`, `EvaluatedAt`, `ModelVersion`, `ClassificationThreshold`, `DatasetSeed`, `SplitDescription`, `ChartDirectory {sensitive}`, `ConfigurationJson`.
7. **`Patients`** *(legacy schema, không còn API/UI)*: `PatientID (PK)`, `PatientCode`, `FullName`, `DateOfBirth`, `Gender`, `Phone`, `Address`, `Notes`, `UserID (FK)`, `CreatedAt`, `UpdatedAt`, `IsActive`.
8. **`AnalysisHistory`**: `AnalysisID (PK)`, `UserID (FK)`, `ModelID (FK, nullable)`, `ImageName`, `ImagePath {sensitive}`, `Prediction`, `Confidence`, `AnalyzedAt`, `AccountName`, `AccountEmail`, `ParasitizedProbability`, `UninfectedProbability`, `ModelName`, `Status`, `UpdatedAt`, `PatientID (FK, legacy nullable)`, cùng các cột snapshot `Patient*` legacy (`NULL` ở ca mới).
9. **`GradCAMResults`**: `GradCAMID (PK)`, `AnalysisID (FK)`, `ModelID (FK)`, `TargetClass`, `TargetLayer`, `HeatmapPath {sensitive}`, `OverlayPath {sensitive}`, `ProcessingTimeMs`, `CreatedAt`, `AlgorithmVersion`.
10. **`AnalysisShares`**: `ShareID (PK)`, `AnalysisID (FK)`, `OwnerUserID (FK)`, `DoctorID (FK)`, `IsActive`, `SharedAt`, `ExpiresAt`, `RevokedAt`, `RevokedBy (FK, nullable)`. *(Unique ghép `(ShareID, AnalysisID, OwnerUserID, DoctorID)`).*
11. **`ReviewRequests`**: `RequestID (PK)`, `AnalysisID (FK)`, `UserID (FK)`, `DoctorID (FK)`, `ShareID (FK)`, `Title`, `Description`, `Status`, `Priority`, `IsOpen`, `RejectionReason`, `CancellationReason`, `CreatedAt`, `AcceptedAt`, `CompletedAt`, `UpdatedAt`. *(Unique ghép `(RequestID, DoctorID)`).*
12. **`ReviewResponses`**: `ResponseID (PK)`, `RequestID (FK, UQ)`, `DoctorID (FK)`, `ReviewResult`, `Comments`, `Recommendation`, `CreatedAt`, `ResponseStatus`, `ImageQuality`, `AIAssessment`, `UpdatedAt`, `SentAt`.
13. **`ConsultationMessages`**: `MessageID (PK)`, `ClientMessageID`, `RequestID (FK)`, `SenderUserID (FK)`, `ReceiverUserID (FK)`, `MessageContent`, `IsRead`, `ReadAt`, `CreatedAt`.
14. **`ChatSessions`**: `SessionID (PK)`, `UserID (FK)`, `Title`, `CreatedAt`, `UpdatedAt`.
15. **`ChatMessages`**: `MessageID (PK)`, `SessionID (FK)`, `Role`, `Content`, `CreatedAt`.
16. **`Notifications`**: `NotificationID (PK)`, `UserID (FK)`, `RequestID (FK, nullable)`, `Title`, `Content`, `NotificationType`, `IsRead`, `ReadAt`, `CreatedAt`.
17. **`AuditLogs`**: `LogID (PK)`, `UserID (FK, nullable)`, `Action`, `Module`, `Description`, `Status`, `CreatedAt`.

---

## 5. Bội số quan hệ (Multiplicity) chính xác theo Khóa ngoại SQL

| Lớp cha / đích (`1` hoặc `0..1`) | Lớp con / nguồn | Bội số | Khóa ngoại / Ràng buộc SQL căn cứ |
|---|---|---|---|
| `Users` (`1`) | `AuthSessions` (`0..*`) | `1` — `0..*` | `FK_AuthSessions_Users` (`ON DELETE CASCADE`) |
| `Users` (`1`) | `PasswordResetTokens` (`0..*`) | `1` — `0..*` | `FK_PasswordReset_Users` (`ON DELETE CASCADE`) |
| `Users` (`1`) | `DoctorProfiles` (`0..1`) | `1` — `0..1` | `FK_DoctorProfiles_User` + Unique `(UserID)` |
| `Users` (`0..1`) | `DoctorProfiles` (`0..*`) | `0..1` — `0..*` | `FK_DoctorProfiles_VerifiedBy` (`VerifiedBy` nullable) |
| `Users` (`1`) | `AnalysisHistory` (`0..*`) | `1` — `0..*` | `FK_AnalysisHistory_Users` |
| `Users` (`1`) | `ChatSessions` (`0..*`) | `1` — `0..*` | `FK_ChatSessions_Users` |
| `Users` (`0..1`) | `AuditLogs` (`0..*`) | `0..1` — `0..*` | `FK_AuditLogs_Users` (`UserID` nullable cho log hệ thống) |
| `Users` (`1`) | `Notifications` (`0..*`) | `1` — `0..*` | `FK_Notifications_User` |
| `Users` (`1`) | `Patients` (`0..*`) | `1` — `0..*` | `FK_Patients_Users` *(legacy)* |
| `AIModels` (`0..1`) | `AnalysisHistory` (`0..*`) | `0..1` — `0..*` | `FK_AnalysisHistory_AIModels` (`ModelID` nullable) |
| `AIModels` (`1`) | `GradCAMResults` (`0..*`) | `1` — `0..*` | `FK_GradCAMResults_AIModels` |
| `AIModels` (`1`) | `ModelEvaluations` (`0..*`) | `1` — `0..*` | `FK_ModelEvaluations_AIModels` |
| `AnalysisHistory` (`1`) | `GradCAMResults` (`0..*`) | `1` — `0..*` | `FK_GradCAMResults_AnalysisHistory` |
| `AnalysisHistory` (`1`) | `AnalysisShares` (`0..*`) | `1` — `0..*` | `FK_AnalysisShares_Analysis` |
| `AnalysisHistory` (`1`) | `ReviewRequests` (`0..*`) | `1` — `0..*` | `FK_ReviewRequests_Analysis` |
| `AnalysisShares` (`1`) | `ReviewRequests` (`0..*`) | `1` — `0..*` | `FK_ReviewRequests_Share` (FK ghép 4 cột) |
| `DoctorProfiles` (`1`) | `ReviewRequests` (`0..*`) | `1` — `0..*` | `FK_ReviewRequests_Doctor` |
| `ReviewRequests` (`1`) | `ReviewResponses` (`0..1`) | `1` — `0..1` | `FK_ReviewResponses_RequestDoctor` + Unique `(RequestID)` |
| `ReviewRequests` (`1`) | `ConsultationMessages` (`0..*`) | `1` — `0..*` | `FK_ConsultationMessages_Request` |
| `ReviewRequests` (`0..1`) | `Notifications` (`0..*`) | `0..1` — `0..*` | `FK_Notifications_Request` (`RequestID` nullable) |
| `ChatSessions` (`1`) | `ChatMessages` (`0..*`) | `1` — `0..*` | `FK_ChatMessages_Sessions` (`ON DELETE CASCADE`) |
| `Users` (`1`) | `ConsultationMessages` (`0..*`) | `1` — `0..*` | `FK_ConsultationMessages_Sender` & `FK_ConsultationMessages_Receiver` |
| `Users` (`1` / `0..1`) | `AnalysisShares` (`0..*`) | `1` — `0..*` / `0..1` — `0..*` | `FK_AnalysisShares_Owner`, `FK_AnalysisShares_Doctor` (`DoctorProfiles`), `FK_AnalysisShares_RevokedBy` (`RevokedBy` nullable) |

---

## 6. Loại trừ khi vẽ StarUML

- Không đưa `dbo.sysdiagrams` vào mô hình thực thể nghiệp vụ.
- Không bịa đặt các lớp ORM hoặc lớp controller không tồn tại (như `UserController`, `AnalysisEntity`, `ErrorHandler`, `ModelLoader`).
- Không gắn đường nối sống giữa `Patients` và phân tích mới; nếu vẽ `Patients` trong sơ đồ vật lý, bắt buộc ghi stereotype/note `{legacy schema — không còn API hoạt động}`.
