# Từ điển dữ liệu SQL Server — MALARIA VISION AI

## Phạm vi và cách đọc

Metadata nền tảng lấy bằng truy vấn chỉ đọc trên `MalariaAI_DB` ngày 14/12/2026, đối chiếu cùng `database/schema.sql`, `database/sql_server_password_reset_migration.sql` và kiểm tra trực tiếp trên `MalariaAI_DB_DEMO` ngày 17/12/2026. Không truy vấn nội dung bản ghi nghiệp vụ. Kiểu cột, nullability, identity, default, PK, unique, CHECK và FK dưới đây là metadata thực tế.

### Phân biệt cấu trúc Database chính và Database Demo / Cài sạch

| Môi trường | Database | Bảng nghiệp vụ | Tổng cột | Trạng thái `dbo.PasswordResetTokens` |
|---|---|---:|---:|---|
| Hệ thống chính (giữ nguyên) | `MalariaAI_DB` | 16 (+ `dbo.sysdiagrams` 5 cột) | 179 (+5 = 184) | Chưa chạy migration từ workspace này |
| Môi trường Demo cô lập | `MalariaAI_DB_DEMO` | 17 | 188 | Đã tạo lúc `2026-12-17 00:04:12` qua `sql_server_password_reset_migration.sql` (kèm backup trước migration) |
| Gói cài mới (`database/schema.sql`) | `MalariaAI_Package` | 17 | 188 | Đã tích hợp sẵn vào `database/schema.sql` và `database/runtime.sql` (100 quyền cho `malaria_backend_role`) |

> Lưu ý: Bảng `dbo.Patients` và các cột snapshot `Patient*` trong `dbo.AnalysisHistory` vẫn được giữ trong cả hai database làm schema/data legacy; ứng dụng hiện hành không còn endpoint `/api/patients` và luôn ghi `NULL` vào các cột này đối với phân tích mới.

## dbo.AIModels

Danh mục các mô hình AI được ứng dụng nhận diện.

PK: `ModelID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `ModelID` | `int` | NOT NULL | YES | — | — | Mã mô hình AI. |
| 2 | `ModelName` | `nvarchar(100)` | NOT NULL | — | — | — | Tên mô hình, ví dụ MobileNetV2. |
| 3 | `Version` | `nvarchar(30)` | NOT NULL | — | — | — | Phiên bản mô hình. |
| 4 | `ModelPath` | `nvarchar(500)` | NULL | — | — | — | Đường dẫn checkpoint/mô hình nếu được lưu. |
| 5 | `Accuracy` | `float(53)` | NULL | — | — | — | Accuracy đã ghi nhận; không phải giá trị suy ra khi truy vấn. |
| 6 | `PrecisionScore` | `float(53)` | NULL | — | — | — | Precision đã ghi nhận. |
| 7 | `RecallScore` | `float(53)` | NULL | — | — | — | Recall đã ghi nhận. |
| 8 | `F1Score` | `float(53)` | NULL | — | — | — | F1-score đã ghi nhận. |
| 9 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__AIModels__Create__3E52440B: (sysdatetime())` | — | Thời điểm ghi nhận mô hình. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.AnalysisHistory

Kết quả mỗi lần phân tích, thông tin xác suất và snapshot hồ sơ tùy chọn.

**Trạng thái sau bước 21.5.1A:** dbo.Patients, PatientID/FK và các cột snapshot được giữ nguyên làm schema/data legacy. Ứng dụng không còn đăng ký API quản lý hồ sơ; phân tích mới gắn UserID từ phiên xác thực và ghi NULL vào các cột Patient nullable. Không thay đổi schema chính. Kiểm thử dùng bản dựng SQL riêng từ schema.sql.

PK: `AnalysisID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `AnalysisID` | `int` | NOT NULL | YES | — | — | Mã lần phân tích. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản thực hiện và sở hữu kết quả. |
| 3 | `ModelID` (FK) | `int` | NULL | — | — | — | Mã mô hình liên kết. |
| 4 | `ImageName` | `nvarchar(255)` | NOT NULL | — | — | — | Tên file hiển thị đã làm sạch. |
| 5 | `ImagePath` | `nvarchar(500)` | NOT NULL | — | — | — | Đường dẫn lưu ảnh riêng tư trên máy chủ. |
| 6 | `Prediction` | `varchar(30)` | NOT NULL | — | — | — | Nhãn Parasitized, Uninfected hoặc Uncertain. |
| 7 | `Confidence` | `float(53)` | NULL | — | — | — | Độ tin cậy lưu theo kết quả. |
| 8 | `AnalyzedAt` | `datetime2(7)` | NOT NULL | — | `DF__AnalysisH__Analy__412EB0B6: (sysdatetime())` | — | Thời điểm thực hiện phân tích (UTC). |
| 9 | `PatientCode` | `nvarchar(100)` | NULL | — | — | — | Ảnh chụp mã hồ sơ tại thời điểm phân tích. |
| 10 | `PatientName` | `nvarchar(200)` | NULL | — | — | — | Ảnh chụp tên hồ sơ tại thời điểm phân tích. |
| 11 | `PatientAge` | `int` | NULL | — | — | — | Tuổi được tính tại ngày lấy mẫu. |
| 12 | `PatientGender` | `nvarchar(20)` | NULL | — | — | — | Ảnh chụp giới tính hồ sơ. |
| 13 | `SampleDate` | `nvarchar(20)` | NULL | — | — | — | Ngày lấy mẫu được lưu dưới dạng chuỗi. |
| 14 | `AccountName` | `nvarchar(100)` | NULL | — | — | — | Ảnh chụp tên tài khoản lúc phân tích. |
| 15 | `AccountEmail` | `nvarchar(150)` | NULL | — | — | — | Ảnh chụp email lúc phân tích. |
| 16 | `ParasitizedProbability` | `float(53)` | NULL | — | — | — | Xác suất lớp Parasitized. |
| 17 | `UninfectedProbability` | `float(53)` | NULL | — | — | — | Xác suất lớp Uninfected. |
| 18 | `ModelName` | `nvarchar(100)` | NULL | — | — | — | Ảnh chụp tên mô hình trả kết quả. |
| 19 | `Status` | `varchar(20)` | NOT NULL | — | `DF_AnalysisHistory_Status: ('success')` | — | Trạng thái bản ghi phân tích. |
| 20 | `UpdatedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm cập nhật bản ghi nếu có. |
| 21 | `PatientID` (FK) | `int` | NULL | — | — | — | Liên kết lịch sử legacy; phân tích mới luôn NULL. |

Ràng buộc CHECK:
- `CK_AnalysisHistory_Confidence`: `([Confidence] IS NULL OR [Confidence]>=(0) AND [Confidence]<=(1))`
- `CK_AnalysisHistory_Prediction`: `([Prediction]='Uncertain' OR [Prediction]='Uninfected' OR [Prediction]='Parasitized')`

## dbo.AnalysisShares

Quyền chia sẻ có thể hết hạn/thu hồi từ User tới Doctor.

PK: `ShareID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `ShareID` | `int` | NOT NULL | YES | — | `UQ_AnalysisShares_Identity (ShareID, AnalysisID, OwnerUserID, DoctorID)` | Mã quyền chia sẻ. |
| 2 | `AnalysisID` (FK) | `int` | NOT NULL | — | — | `UQ_AnalysisShares_Identity (ShareID, AnalysisID, OwnerUserID, DoctorID)`; `UX_AnalysisShares_Active (AnalysisID, OwnerUserID, DoctorID; filter ([IsActive]=(1)))` | Lần phân tích được chia sẻ. |
| 3 | `OwnerUserID` (FK) | `int` | NOT NULL | — | — | `UQ_AnalysisShares_Identity (ShareID, AnalysisID, OwnerUserID, DoctorID)`; `UX_AnalysisShares_Active (AnalysisID, OwnerUserID, DoctorID; filter ([IsActive]=(1)))` | Tài khoản chủ sở hữu. |
| 4 | `DoctorID` (FK) | `int` | NOT NULL | — | — | `UQ_AnalysisShares_Identity (ShareID, AnalysisID, OwnerUserID, DoctorID)`; `UX_AnalysisShares_Active (AnalysisID, OwnerUserID, DoctorID; filter ([IsActive]=(1)))` | Doctor nhận quyền chia sẻ. |
| 5 | `IsActive` | `bit` | NOT NULL | — | `DF__AnalysisS__IsAct__10566F31: ((1))` | — | Quyền chia sẻ còn hiệu lực. |
| 6 | `SharedAt` | `datetime2(7)` | NOT NULL | — | `DF__AnalysisS__Share__114A936A: (sysutcdatetime())` | — | Thời điểm chia sẻ. |
| 7 | `ExpiresAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm hết hạn; NULL nghĩa không đặt hạn. |
| 8 | `RevokedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm thu hồi. |
| 9 | `RevokedBy` (FK) | `int` | NULL | — | — | — | Tài khoản thu hồi. |

Ràng buộc CHECK:
- `CK_AnalysisShares_Expiry`: `([ExpiresAt] IS NULL OR [ExpiresAt]>[SharedAt])`
- `CK_AnalysisShares_Revoked`: `([IsActive]=(1) AND [RevokedAt] IS NULL AND [RevokedBy] IS NULL OR [IsActive]=(0) AND [RevokedAt] IS NOT NULL AND [RevokedBy] IS NOT NULL)`

## dbo.AuditLogs

Nhật ký thao tác bảo mật và nghiệp vụ.

PK: `LogID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `LogID` | `bigint` | NOT NULL | YES | — | — | Mã dòng nhật ký. |
| 2 | `UserID` (FK) | `int` | NULL | — | — | — | Tài khoản tác động; NULL cho sự kiện hệ thống. |
| 3 | `Action` | `varchar(100)` | NOT NULL | — | — | — | Mã hành động. |
| 4 | `Module` | `varchar(100)` | NOT NULL | — | — | — | Phân hệ ghi sự kiện. |
| 5 | `Description` | `nvarchar(500)` | NULL | — | — | — | Mô tả đã giới hạn nội dung nhạy cảm. |
| 6 | `Status` | `varchar(20)` | NOT NULL | — | `DF_AuditLogs_Status: ('Success')` | — | Trạng thái sự kiện. |
| 7 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF_AuditLogs_CreatedAt: (sysutcdatetime())` | — | Thời điểm ghi nhật ký. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.AuthSessions

Trạng thái phiên JWT để thu hồi/xác thực theo `jti`.

PK: `TokenID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `TokenID` | `uniqueidentifier` | NOT NULL | — | — | `IX_AuthSessions_Expiry (ExpiresAt, TokenID)` | JWT ID (jti) duy nhất của phiên. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản sở hữu phiên. |
| 3 | `IssuedAt` | `datetime2(0)` | NOT NULL | — | — | — | Thời điểm phát hành token. |
| 4 | `ExpiresAt` | `datetime2(0)` | NOT NULL | — | — | `IX_AuthSessions_Expiry (ExpiresAt, TokenID)` | Thời điểm hết hạn token. |
| 5 | `RevokedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm thu hồi; NULL nếu chưa thu hồi. |

Ràng buộc CHECK:
- `CK_AuthSessions_Expiry`: `([ExpiresAt]>[IssuedAt])`

## dbo.ChatMessages

Tin nhắn trong phiên trợ lý giáo dục.

PK: `MessageID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `MessageID` | `bigint` | NOT NULL | YES | — | — | Mã tin nhắn AI. |
| 2 | `SessionID` (FK) | `int` | NOT NULL | — | — | — | Phiên trò chuyện chứa tin nhắn. |
| 3 | `Role` | `varchar(20)` | NOT NULL | — | — | — | Vai trò user hoặc assistant. |
| 4 | `Content` | `nvarchar(max)` | NOT NULL | — | — | — | Nội dung tin nhắn. |
| 5 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF_ChatMessages_CreatedAt: (sysutcdatetime())` | — | Thời điểm tạo tin nhắn. |

Ràng buộc CHECK:
- `CK_ChatMessages_Role`: `([Role]='assistant' OR [Role]='user')`

## dbo.ChatSessions

Phiên trò chuyện AI thuộc User.

PK: `SessionID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `SessionID` | `int` | NOT NULL | YES | — | — | Mã phiên trò chuyện AI. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản sở hữu phiên. |
| 3 | `Title` | `nvarchar(200)` | NOT NULL | — | `DF_ChatSessions_Title: (N'Cuộc trò chuyện mới')` | — | Tiêu đề phiên. |
| 4 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF_ChatSessions_CreatedAt: (sysutcdatetime())` | — | Thời điểm tạo phiên. |
| 5 | `UpdatedAt` | `datetime2(7)` | NOT NULL | — | `DF_ChatSessions_UpdatedAt: (sysutcdatetime())` | — | Thời điểm cập nhật gần nhất. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.ConsultationMessages

Tin nhắn trong yêu cầu xem xét giữa User và Doctor.

PK: `MessageID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `MessageID` | `int` | NOT NULL | YES | — | — | Mã tin nhắn trao đổi. |
| 2 | `RequestID` (FK) | `int` | NOT NULL | — | — | `UX_ConsultationMessages_ClientMessage (RequestID, SenderUserID, ClientMessageID; filter ([ClientMessageID] IS NOT NULL))` | Yêu cầu xem xét làm ngữ cảnh. |
| 3 | `SenderUserID` (FK) | `int` | NOT NULL | — | — | `UX_ConsultationMessages_ClientMessage (RequestID, SenderUserID, ClientMessageID; filter ([ClientMessageID] IS NOT NULL))` | Tài khoản gửi. |
| 4 | `ReceiverUserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản nhận. |
| 5 | `MessageContent` | `nvarchar(max)` | NOT NULL | — | — | — | Nội dung trao đổi. |
| 6 | `IsRead` | `bit` | NOT NULL | — | `DF__Consultat__IsRea__2FCF1A8A: ((0))` | — | Người nhận đã đọc. |
| 7 | `ReadAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm đọc. |
| 8 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__Consultat__Creat__30C33EC3: (sysutcdatetime())` | — | Thời điểm gửi. |
| 9 | `ClientMessageID` | `uniqueidentifier` | NULL | — | — | `UX_ConsultationMessages_ClientMessage (RequestID, SenderUserID, ClientMessageID; filter ([ClientMessageID] IS NOT NULL))` | ID idempotency do client cấp để chống gửi lặp. |

Ràng buộc CHECK:
- `CK_ConsultationMessages_Content`: `(len(ltrim(rtrim([MessageContent])))>(0))`
- `CK_ConsultationMessages_Read`: `([IsRead]=(0) AND [ReadAt] IS NULL OR [IsRead]=(1) AND [ReadAt] IS NOT NULL)`
- `CK_ConsultationMessages_Users`: `([SenderUserID]<>[ReceiverUserID])`

## dbo.DoctorProfiles

Thông tin khai báo và trạng thái xác minh Doctor.

PK: `DoctorID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `DoctorID` | `int` | NOT NULL | YES | — | — | Mã hồ sơ Doctor. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | `UQ__DoctorPr__1788CCAD9148CE22 (UserID)` | Tài khoản gắn với hồ sơ Doctor. |
| 3 | `FullName` | `nvarchar(150)` | NOT NULL | — | — | — | Tên trong hồ sơ chuyên môn. |
| 4 | `Specialization` | `nvarchar(200)` | NOT NULL | — | — | — | Chuyên môn. |
| 5 | `Qualification` | `nvarchar(200)` | NULL | — | — | — | Bằng cấp/đào tạo được khai báo. |
| 6 | `Workplace` | `nvarchar(250)` | NULL | — | — | — | Nơi công tác khai báo. |
| 7 | `YearsOfExperience` | `int` | NOT NULL | — | `DF__DoctorPro__Years__02FC7413: ((0))` | — | Số năm kinh nghiệm khai báo. |
| 8 | `Biography` | `nvarchar(max)` | NULL | — | — | — | Tiểu sử chuyên môn. |
| 9 | `AvatarUrl` | `nvarchar(500)` | NULL | — | — | — | URL ảnh đại diện nếu có. |
| 10 | `VerificationStatus` | `varchar(20)` | NOT NULL | — | `DF__DoctorPro__Verif__03F0984C: ('PENDING')` | — | PENDING, VERIFIED, REJECTED hoặc REVOKED. |
| 11 | `VerifiedBy` (FK) | `int` | NULL | — | — | — | Admin đã xác minh; NULL nếu chưa/đã thu hồi. |
| 12 | `VerifiedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm xác minh. |
| 13 | `VerificationNote` | `nvarchar(1000)` | NULL | — | — | — | Ghi chú quyết định xác minh. |
| 14 | `IsDemo` | `bit` | NOT NULL | — | `DF__DoctorPro__IsDem__04E4BC85: ((1))` | — | Đánh dấu hồ sơ mô phỏng; không đồng nghĩa hồ sơ thật. |
| 15 | `IsActive` | `bit` | NOT NULL | — | `DF__DoctorPro__IsAct__05D8E0BE: ((1))` | — | Trạng thái hoạt động của hồ sơ. |
| 16 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__DoctorPro__Creat__06CD04F7: (sysutcdatetime())` | — | Thời điểm tạo hồ sơ. |
| 17 | `UpdatedAt` | `datetime2(7)` | NOT NULL | — | `DF__DoctorPro__Updat__07C12930: (sysutcdatetime())` | — | Thời điểm cập nhật hồ sơ. |

Ràng buộc CHECK:
- `CK_DoctorProfiles_Experience`: `([YearsOfExperience]>=(0) AND [YearsOfExperience]<=(80))`
- `CK_DoctorProfiles_Verification`: `([VerificationStatus]='REVOKED' OR [VerificationStatus]='REJECTED' OR [VerificationStatus]='VERIFIED' OR [VerificationStatus]='PENDING')`
- `CK_DoctorProfiles_VerifiedInfo`: `([VerificationStatus]<>'VERIFIED' OR [VerifiedBy] IS NOT NULL AND [VerifiedAt] IS NOT NULL AND [VerifiedBy]<>[UserID])`

## dbo.GradCAMResults

Vị trí và thông tin bản đồ Grad-CAM cho lần phân tích.

PK: `GradCAMID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `GradCAMID` | `bigint` | NOT NULL | YES | — | — | Mã kết quả Grad-CAM. |
| 2 | `AnalysisID` (FK) | `int` | NOT NULL | — | — | `UQ_GradCAMResults_Analysis_Model_Target_Layer_Version (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)` | Lần phân tích được giải thích. |
| 3 | `ModelID` (FK) | `int` | NOT NULL | — | — | `UQ_GradCAMResults_Analysis_Model_Target_Layer_Version (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)` | Mô hình đã tạo heatmap. |
| 4 | `TargetClass` | `nvarchar(20)` | NOT NULL | — | — | `UQ_GradCAMResults_Analysis_Model_Target_Layer_Version (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)` | Lớp mục tiêu tạo Grad-CAM. |
| 5 | `TargetLayer` | `nvarchar(100)` | NOT NULL | — | — | `UQ_GradCAMResults_Analysis_Model_Target_Layer_Version (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)` | Tên layer CNN mục tiêu. |
| 6 | `HeatmapPath` | `nvarchar(500)` | NOT NULL | — | — | — | Đường dẫn ảnh heatmap. |
| 7 | `OverlayPath` | `nvarchar(500)` | NOT NULL | — | — | — | Đường dẫn ảnh overlay. |
| 8 | `ProcessingTimeMs` | `int` | NOT NULL | — | — | — | Thời gian tạo Grad-CAM, mili giây. |
| 9 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF_GradCAMResults_CreatedAt: (sysutcdatetime())` | — | Thời điểm tạo kết quả. |
| 10 | `AlgorithmVersion` | `varchar(20)` | NOT NULL | — | — | `UQ_GradCAMResults_Analysis_Model_Target_Layer_Version (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)` | Phiên bản thuật toán Grad-CAM. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.ModelEvaluations

Chỉ số, ma trận nhầm lẫn và vị trí biểu đồ đánh giá model.

PK: `EvaluationID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `EvaluationID` | `bigint` | NOT NULL | YES | — | — | Mã lần đánh giá. |
| 2 | `ModelID` (FK) | `int` | NOT NULL | — | — | — | Mô hình được đánh giá. |
| 3 | `DatasetName` | `nvarchar(100)` | NOT NULL | — | — | — | Tên bộ dữ liệu đánh giá. |
| 4 | `TestSamples` | `int` | NOT NULL | — | — | — | Số mẫu dùng trong đánh giá. |
| 5 | `Accuracy` | `float(53)` | NOT NULL | — | — | — | Tỷ lệ dự đoán đúng. |
| 6 | `Precision` | `float(53)` | NOT NULL | — | — | — | Precision của lớp đánh giá. |
| 7 | `Recall` | `float(53)` | NOT NULL | — | — | — | Recall của lớp đánh giá. |
| 8 | `Specificity` | `float(53)` | NOT NULL | — | — | — | Tỷ lệ âm tính thật trên âm tính thật cộng dương tính giả. |
| 9 | `F1Score` | `float(53)` | NOT NULL | — | — | — | F1-score. |
| 10 | `RocAuc` | `float(53)` | NOT NULL | — | — | — | Diện tích dưới đường ROC. |
| 11 | `TestLoss` | `float(53)` | NULL | — | — | — | Loss trên tập đánh giá. |
| 12 | `TruePositive` | `int` | NOT NULL | — | — | — | Số true positive. |
| 13 | `TrueNegative` | `int` | NOT NULL | — | — | — | Số true negative. |
| 14 | `FalsePositive` | `int` | NOT NULL | — | — | — | Số false positive. |
| 15 | `FalseNegative` | `int` | NOT NULL | — | — | — | Số false negative. |
| 16 | `AverageInferenceTimeMs` | `float(53)` | NULL | — | — | — | Thời gian suy luận trung bình, mili giây. |
| 17 | `EvaluatedAt` | `datetime2(7)` | NOT NULL | — | `DF_ModelEvaluations_EvaluatedAt: (sysutcdatetime())` | — | Thời điểm ghi kết quả. |
| 18 | `ModelVersion` | `nvarchar(50)` | NOT NULL | — | `DF_ModelEvaluations_ModelVersion: ('1.0')` | — | Phiên bản mô hình được ghi nhận. |
| 19 | `ClassificationThreshold` | `float(53)` | NOT NULL | — | `DF_ModelEvaluations_Threshold: ((0.5))` | — | Ngưỡng phân loại. |
| 20 | `DatasetSeed` | `int` | NULL | — | — | — | Seed chia dữ liệu nếu có. |
| 21 | `SplitDescription` | `nvarchar(500)` | NULL | — | — | — | Mô tả cách chia tập. |
| 22 | `ChartDirectory` | `nvarchar(500)` | NULL | — | — | — | Thư mục biểu đồ phía máy chủ; không công khai đường dẫn trong API. |
| 23 | `ConfigurationJson` | `nvarchar(max)` | NULL | — | — | — | Cấu hình đánh giá dạng JSON; không công khai nội dung nhạy cảm. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.Notifications

Thông báo theo tài khoản và yêu cầu liên quan.

PK: `NotificationID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `NotificationID` | `int` | NOT NULL | YES | — | — | Mã thông báo. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản nhận. |
| 3 | `RequestID` (FK) | `int` | NULL | — | — | — | Yêu cầu liên quan; NULL với thông báo không gắn yêu cầu. |
| 4 | `Title` | `nvarchar(250)` | NOT NULL | — | — | — | Tiêu đề thông báo. |
| 5 | `Content` | `nvarchar(2000)` | NOT NULL | — | — | — | Nội dung thông báo. |
| 6 | `NotificationType` | `varchar(30)` | NOT NULL | — | `DF__Notificat__Notif__395884C4: ('SYSTEM')` | — | Loại sự kiện trong tập giá trị CHECK. |
| 7 | `IsRead` | `bit` | NOT NULL | — | `DF__Notificat__IsRea__3A4CA8FD: ((0))` | — | Đã đọc hay chưa. |
| 8 | `ReadAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm đọc. |
| 9 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__Notificat__Creat__3B40CD36: (sysutcdatetime())` | — | Thời điểm tạo. |

Ràng buộc CHECK:
- `CK_Notifications_Read`: `([IsRead]=(0) AND [ReadAt] IS NULL OR [IsRead]=(1) AND [ReadAt] IS NOT NULL)`
- `CK_Notifications_Type`: `([NotificationType]='SECURITY' OR [NotificationType]='DOCTOR_VERIFIED' OR [NotificationType]='SHARE_REVOKED' OR [NotificationType]='NEW_MESSAGE' OR [NotificationType]='REVIEW_CANCELLED' OR [NotificationType]='REVIEW_REJECTED' OR [NotificationType]='REVIEW_COMPLETED' OR [NotificationType]='REVIEW_ACCEPTED' OR [NotificationType]='REVIEW_REQUEST' OR [NotificationType]='SYSTEM')`

## dbo.PasswordResetTokens *(trong `MalariaAI_DB_DEMO` và `database/schema.sql`)*

Lưu mã OTP và token đặt lại mật khẩu một lần (dạng băm HMAC-SHA256) cho chức năng Quên mật khẩu.

PK: `ResetID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `ResetID` | `bigint` | NOT NULL | YES | — | — | Mã yêu cầu đặt lại mật khẩu. |
| 2 | `UserID` (FK) | `int` | NOT NULL | — | — | — | Tài khoản yêu cầu khôi phục mật khẩu (`ON DELETE CASCADE`). |
| 3 | `OtpHash` | `char(64)` | NOT NULL | — | — | — | Giá trị HMAC-SHA256 hex 64 ký tự của mã OTP 6 chữ số (không lưu plaintext). |
| 4 | `ExpiresAt` | `datetime2(0)` | NOT NULL | — | — | — | Thời điểm hết hạn OTP (mặc định +5 phút UTC). |
| 5 | `Attempts` | `tinyint` | NOT NULL | — | `DF_PasswordReset_Attempts: ((0))` | — | Số lần nhập sai OTP hiện tại. |
| 6 | `UsedAt` | `datetime2(0)` | YES | — | — | — | Thời điểm OTP đã dùng, bị vô hiệu hóa khi resend hoặc bị khóa do quá 5 lần sai. |
| 7 | `ResetTokenHash` | `char(64)` | YES | — | — | — | Giá trị HMAC-SHA256 hex của `reset_token` cấp sau khi xác minh OTP thành công. |
| 8 | `ResetTokenExpiresAt` | `datetime2(0)` | YES | — | — | — | Thời điểm hết hạn của `reset_token` (mặc định +10 phút UTC). |
| 9 | `CreatedAt` | `datetime2(0)` | NOT NULL | — | `DF_PasswordReset_Created: (sysutcdatetime())` | — | Thời điểm tạo bản ghi khôi phục (UTC). |

Ràng buộc CHECK & Chỉ mục:
- `CK_PasswordReset_Attempts`: `([Attempts]<=(5))`
- Chỉ mục hỗ trợ: `IX_PasswordReset_User (UserID, ResetID DESC)` và `IX_PasswordReset_Expiry (ExpiresAt)`.

## dbo.Patients

Bảng hồ sơ legacy thuộc tài khoản User; không có endpoint quản lý đang được đăng ký trong ứng dụng hiện tại.

PK: `PatientID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `PatientID` | `int` | NOT NULL | YES | — | — | Mã hồ sơ bệnh nhân. |
| 2 | `PatientCode` | `nvarchar(100)` | NOT NULL | — | — | `UQ_Patients_User_PatientCode (UserID, PatientCode)` | Mã hồ sơ do tài khoản sở hữu quản lý. |
| 3 | `FullName` | `nvarchar(200)` | NOT NULL | — | — | — | Tên được lưu trên hồ sơ. |
| 4 | `DateOfBirth` | `date` | NULL | — | — | — | Ngày sinh; có thể chưa cung cấp. |
| 5 | `Gender` | `nvarchar(20)` | NULL | — | — | — | Giới tính theo giá trị ứng dụng chấp nhận. |
| 6 | `Phone` | `nvarchar(30)` | NULL | — | — | — | Số điện thoại hồ sơ. |
| 7 | `Address` | `nvarchar(500)` | NULL | — | — | — | Địa chỉ hồ sơ. |
| 8 | `Notes` | `nvarchar(max)` | NULL | — | — | — | Ghi chú hồ sơ. |
| 9 | `UserID` (FK) | `int` | NOT NULL | — | — | `UQ_Patients_User_PatientCode (UserID, PatientCode)` | Tài khoản sở hữu hồ sơ. |
| 10 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF_Patients_CreatedAt: (sysutcdatetime())` | — | Thời điểm tạo hồ sơ. |
| 11 | `UpdatedAt` | `datetime2(7)` | NOT NULL | — | `DF_Patients_UpdatedAt: (sysutcdatetime())` | — | Thời điểm cập nhật hồ sơ. |
| 12 | `IsActive` | `bit` | NOT NULL | — | `DF_Patients_IsActive: ((1))` | — | Cờ hoạt động của hồ sơ cũ. API lưu trữ hồ sơ đã ngừng sử dụng. |

Ràng buộc CHECK:
- Không có CHECK constraint trong metadata hiện tại.

## dbo.ReviewRequests

Yêu cầu User chia sẻ một phân tích cho Doctor xem xét.

PK: `RequestID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `RequestID` | `int` | NOT NULL | YES | — | `UQ_ReviewRequests_Doctor (RequestID, DoctorID)` | Mã yêu cầu xem xét. |
| 2 | `AnalysisID` (FK) | `int` | NOT NULL | — | — | `UX_ReviewRequests_Open (AnalysisID, UserID, DoctorID; filter ([IsOpen]=(1)))` | Phân tích được gửi xem xét. |
| 3 | `UserID` (FK) | `int` | NOT NULL | — | — | `UX_ReviewRequests_Open (AnalysisID, UserID, DoctorID; filter ([IsOpen]=(1)))` | User gửi yêu cầu. |
| 4 | `DoctorID` (FK) | `int` | NOT NULL | — | — | `UQ_ReviewRequests_Doctor (RequestID, DoctorID)`; `UX_ReviewRequests_Open (AnalysisID, UserID, DoctorID; filter ([IsOpen]=(1)))` | Doctor nhận yêu cầu. |
| 5 | `ShareID` (FK) | `int` | NOT NULL | — | — | — | Quyền chia sẻ gắn với yêu cầu. |
| 6 | `Title` | `nvarchar(250)` | NOT NULL | — | — | — | Tiêu đề yêu cầu. |
| 7 | `Description` | `nvarchar(max)` | NULL | — | — | — | Mô tả/yêu cầu bổ sung. |
| 8 | `Status` | `varchar(20)` | NOT NULL | — | `DF__ReviewReq__Statu__1AD3FDA4: ('PENDING')` | — | PENDING, IN_REVIEW, COMPLETED, REJECTED hoặc CANCELLED. |
| 9 | `Priority` | `varchar(10)` | NOT NULL | — | `DF__ReviewReq__Prior__1BC821DD: ('NORMAL')` | — | LOW, NORMAL hoặc HIGH. |
| 10 | `IsOpen` | `bit` | NOT NULL | — | `DF__ReviewReq__IsOpe__1CBC4616: ((1))` | — | Yêu cầu còn mở theo quy tắc trạng thái. |
| 11 | `RejectionReason` | `nvarchar(1000)` | NULL | — | — | — | Lý do Doctor từ chối. |
| 12 | `CancellationReason` | `nvarchar(1000)` | NULL | — | — | — | Lý do User hủy. |
| 13 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__ReviewReq__Creat__1DB06A4F: (sysutcdatetime())` | — | Thời điểm tạo yêu cầu. |
| 14 | `AcceptedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm Doctor tiếp nhận. |
| 15 | `CompletedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm hoàn tất. |
| 16 | `UpdatedAt` | `datetime2(7)` | NOT NULL | — | `DF__ReviewReq__Updat__1EA48E88: (sysutcdatetime())` | — | Thời điểm cập nhật gần nhất. |

Ràng buộc CHECK:
- `CK_ReviewRequests_Completed`: `([Status]<>'COMPLETED' OR [CompletedAt] IS NOT NULL)`
- `CK_ReviewRequests_IsOpen`: `(([Status]='IN_REVIEW' OR [Status]='PENDING') AND [IsOpen]=(1) OR ([Status]='CANCELLED' OR [Status]='REJECTED' OR [Status]='COMPLETED') AND [IsOpen]=(0))`
- `CK_ReviewRequests_Priority`: `([Priority]='HIGH' OR [Priority]='NORMAL' OR [Priority]='LOW')`
- `CK_ReviewRequests_Rejection`: `([Status]<>'REJECTED' OR nullif(ltrim(rtrim([RejectionReason])),N'') IS NOT NULL)`
- `CK_ReviewRequests_Status`: `([Status]='CANCELLED' OR [Status]='REJECTED' OR [Status]='COMPLETED' OR [Status]='IN_REVIEW' OR [Status]='PENDING')`

## dbo.ReviewResponses

Bản nháp/phản hồi chuyên môn của Doctor.

PK: `ResponseID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `ResponseID` | `int` | NOT NULL | YES | — | — | Mã phản hồi chuyên môn. |
| 2 | `RequestID` (FK) | `int` | NOT NULL | — | — | `UX_ReviewResponses_Request (RequestID)` | Yêu cầu được phản hồi. |
| 3 | `DoctorID` (FK) | `int` | NOT NULL | — | — | — | Doctor lập phản hồi. |
| 4 | `ReviewResult` | `varchar(30)` | NOT NULL | — | — | — | AGREE_WITH_AI, DISAGREE_WITH_AI, UNCERTAIN hoặc IMAGE_UNSUITABLE. |
| 5 | `Comments` | `nvarchar(max)` | NOT NULL | — | — | — | Nhận xét chuyên môn; bắt buộc có nội dung. |
| 6 | `Recommendation` | `nvarchar(max)` | NULL | — | — | — | Khuyến nghị bổ sung nếu có. |
| 7 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__ReviewRes__Creat__2A164134: (sysutcdatetime())` | — | Thời điểm tạo bản nháp. |
| 8 | `ResponseStatus` | `varchar(10)` | NOT NULL | — | `DF_ReviewResponses_Status: ('SENT')` | — | DRAFT hoặc SENT. |
| 9 | `ImageQuality` | `nvarchar(2000)` | NULL | — | — | — | Nhận xét chất lượng ảnh. |
| 10 | `AIAssessment` | `nvarchar(4000)` | NULL | — | — | — | Đánh giá kết quả AI. |
| 11 | `UpdatedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm sửa bản nháp gần nhất. |
| 12 | `SentAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm gửi chính thức. |

Ràng buộc CHECK:
- `CK_ReviewResponses_Comments`: `(len(ltrim(rtrim([Comments])))>(0))`
- `CK_ReviewResponses_Result`: `([ReviewResult]='IMAGE_UNSUITABLE' OR [ReviewResult]='UNCERTAIN' OR [ReviewResult]='DISAGREE_WITH_AI' OR [ReviewResult]='AGREE_WITH_AI')`
- `CK_ReviewResponses_Status`: `(([ResponseStatus]='SENT' OR [ResponseStatus]='DRAFT') AND ([ResponseStatus]<>'DRAFT' OR [SentAt] IS NULL))`

## dbo.Users

Tài khoản xác thực và vai trò User/Doctor/Admin.

PK: `UserID`.

| # | Cột | Kiểu SQL Server | NULL | Identity | DEFAULT | UNIQUE | Ý nghĩa |
|---:|---|---|---|---|---|---|---|
| 1 | `UserID` | `int` | NOT NULL | YES | — | — | Mã định danh tài khoản. |
| 2 | `FullName` | `nvarchar(100)` | NOT NULL | — | — | — | Tên hiển thị của tài khoản. |
| 3 | `Email` | `nvarchar(150)` | NOT NULL | — | — | `UQ__Users__A9D1053404D476A9 (Email)` | Email đăng nhập; duy nhất. |
| 4 | `PasswordHash` | `nvarchar(255)` | NOT NULL | — | — | — | Giá trị băm mật khẩu, không lưu mật khẩu gốc. |
| 5 | `Role` | `varchar(20)` | NOT NULL | — | `DF__Users__Role__38996AB5: ('User')` | — | Vai trò User, Doctor hoặc Admin. |
| 6 | `IsActive` | `bit` | NOT NULL | — | `DF__Users__IsActive__398D8EEE: ((1))` | — | Tài khoản có đang hoạt động hay bị khóa. |
| 7 | `CreatedAt` | `datetime2(7)` | NOT NULL | — | `DF__Users__CreatedAt__3A81B327: (sysdatetime())` | — | Thời điểm tạo tài khoản. |
| 8 | `UpdatedAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm cập nhật hồ sơ/tài khoản gần nhất. |
| 9 | `LastLoginAt` | `datetime2(7)` | NULL | — | — | — | Thời điểm đăng nhập gần nhất. |
| 10 | `Phone` | `nvarchar(30)` | NULL | — | — | — | Số điện thoại do người dùng cung cấp. |

Ràng buộc CHECK:
- `CK_Users_Role`: `([Role]='User' OR [Role]='Doctor' OR [Role]='Admin')`

## Quan hệ khóa ngoại

Multiplicity được suy ra từ unique key của bảng đích và nullability phía nguồn. Với FK tùy chọn, đầu nguồn là `0..1`; nếu bắt buộc là `1`. Mỗi bản ghi đích có thể có `0..*` bản ghi nguồn, trừ khi unique index giới hạn.

| Constraint | Bảng/cột nguồn | Bảng/cột đích | Delete / Update | Lực lượng |
|---|---|---|---|---|
| `FK_AnalysisHistory_AIModels` | `dbo.AnalysisHistory` (`ModelID`) | `dbo.AIModels` (`ModelID`) | NO_ACTION / NO_ACTION | `dbo.AIModels` 1 — `dbo.AnalysisHistory` 0..* (FK có thể NULL) |
| `FK_AnalysisHistory_Patients` | `dbo.AnalysisHistory` (`PatientID`) | `dbo.Patients` (`PatientID`) | NO_ACTION / NO_ACTION | `dbo.Patients` 1 — `dbo.AnalysisHistory` 0..* (FK có thể NULL) |
| `FK_AnalysisHistory_Users` | `dbo.AnalysisHistory` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.AnalysisHistory` 0..* |
| `FK_AnalysisShares_Analysis` | `dbo.AnalysisShares` (`AnalysisID`) | `dbo.AnalysisHistory` (`AnalysisID`) | NO_ACTION / NO_ACTION | `dbo.AnalysisHistory` 1 — `dbo.AnalysisShares` 0..* |
| `FK_AnalysisShares_Doctor` | `dbo.AnalysisShares` (`DoctorID`) | `dbo.DoctorProfiles` (`DoctorID`) | NO_ACTION / NO_ACTION | `dbo.DoctorProfiles` 1 — `dbo.AnalysisShares` 0..* |
| `FK_AnalysisShares_Owner` | `dbo.AnalysisShares` (`OwnerUserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.AnalysisShares` 0..* |
| `FK_AnalysisShares_RevokedBy` | `dbo.AnalysisShares` (`RevokedBy`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.AnalysisShares` 0..* (FK có thể NULL) |
| `FK_AuditLogs_Users` | `dbo.AuditLogs` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.AuditLogs` 0..* (FK có thể NULL) |
| `FK_AuthSessions_Users` | `dbo.AuthSessions` (`UserID`) | `dbo.Users` (`UserID`) | CASCADE / NO_ACTION | `dbo.Users` 1 — `dbo.AuthSessions` 0..* |
| `FK_ChatMessages_Sessions` | `dbo.ChatMessages` (`SessionID`) | `dbo.ChatSessions` (`SessionID`) | CASCADE / NO_ACTION | `dbo.ChatSessions` 1 — `dbo.ChatMessages` 0..* |
| `FK_ChatSessions_Users` | `dbo.ChatSessions` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.ChatSessions` 0..* |
| `FK_ConsultationMessages_Receiver` | `dbo.ConsultationMessages` (`ReceiverUserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.ConsultationMessages` 0..* |
| `FK_ConsultationMessages_Request` | `dbo.ConsultationMessages` (`RequestID`) | `dbo.ReviewRequests` (`RequestID`) | NO_ACTION / NO_ACTION | `dbo.ReviewRequests` 1 — `dbo.ConsultationMessages` 0..* |
| `FK_ConsultationMessages_Sender` | `dbo.ConsultationMessages` (`SenderUserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.ConsultationMessages` 0..* |
| `FK_DoctorProfiles_Users` | `dbo.DoctorProfiles` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.DoctorProfiles` 0..1 |
| `FK_DoctorProfiles_VerifiedBy` | `dbo.DoctorProfiles` (`VerifiedBy`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.DoctorProfiles` 0..* (FK có thể NULL) |
| `FK_GradCAMResults_AIModels` | `dbo.GradCAMResults` (`ModelID`) | `dbo.AIModels` (`ModelID`) | NO_ACTION / NO_ACTION | `dbo.AIModels` 1 — `dbo.GradCAMResults` 0..* |
| `FK_GradCAMResults_AnalysisHistory` | `dbo.GradCAMResults` (`AnalysisID`) | `dbo.AnalysisHistory` (`AnalysisID`) | NO_ACTION / NO_ACTION | `dbo.AnalysisHistory` 1 — `dbo.GradCAMResults` 0..* |
| `FK_ModelEvaluations_AIModels` | `dbo.ModelEvaluations` (`ModelID`) | `dbo.AIModels` (`ModelID`) | NO_ACTION / NO_ACTION | `dbo.AIModels` 1 — `dbo.ModelEvaluations` 0..* |
| `FK_Notifications_Request` | `dbo.Notifications` (`RequestID`) | `dbo.ReviewRequests` (`RequestID`) | NO_ACTION / NO_ACTION | `dbo.ReviewRequests` 1 — `dbo.Notifications` 0..* (FK có thể NULL) |
| `FK_Notifications_User` | `dbo.Notifications` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.Notifications` 0..* |
| `FK_PasswordReset_Users` | `dbo.PasswordResetTokens` (`UserID`) | `dbo.Users` (`UserID`) | CASCADE / NO_ACTION | `dbo.Users` 1 — `dbo.PasswordResetTokens` 0..* |
| `FK_Patients_Users` | `dbo.Patients` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.Patients` 0..* |
| `FK_ReviewRequests_Analysis` | `dbo.ReviewRequests` (`AnalysisID`) | `dbo.AnalysisHistory` (`AnalysisID`) | NO_ACTION / NO_ACTION | `dbo.AnalysisHistory` 1 — `dbo.ReviewRequests` 0..* |
| `FK_ReviewRequests_Doctor` | `dbo.ReviewRequests` (`DoctorID`) | `dbo.DoctorProfiles` (`DoctorID`) | NO_ACTION / NO_ACTION | `dbo.DoctorProfiles` 1 — `dbo.ReviewRequests` 0..* |
| `FK_ReviewRequests_Share` | `dbo.ReviewRequests` (`ShareID`, `AnalysisID`, `UserID`, `DoctorID`) | `dbo.AnalysisShares` (`ShareID`, `AnalysisID`, `OwnerUserID`, `DoctorID`) | NO_ACTION / NO_ACTION | `dbo.AnalysisShares` 1 — `dbo.ReviewRequests` 0..* |
| `FK_ReviewRequests_User` | `dbo.ReviewRequests` (`UserID`) | `dbo.Users` (`UserID`) | NO_ACTION / NO_ACTION | `dbo.Users` 1 — `dbo.ReviewRequests` 0..* |
| `FK_ReviewResponses_RequestDoctor` | `dbo.ReviewResponses` (`RequestID`, `DoctorID`) | `dbo.ReviewRequests` (`RequestID`, `DoctorID`) | NO_ACTION / NO_ACTION | `dbo.ReviewRequests` 1 — `dbo.ReviewResponses` 0..1 |

## Lưu ý đối chiếu

- SQL Server index/constraint metadata hiển thị UNIQUE kể cả unique index lọc (`WHERE IsActive=1`, `IsOpen=1`, `ClientMessageID IS NOT NULL`); filter đã được ghi ở từng cột.
- FK ghép `FK_ReviewRequests_Share` gắn đồng thời ShareID, AnalysisID, UserID và DoctorID để bảo đảm yêu cầu dùng đúng share/analysis/owner/doctor.
- `AuthSessions` dùng `TokenID` kiểu `uniqueidentifier` làm PK; chỉ số unique ghép `(ExpiresAt, TokenID)` được giữ như index, không phải PK.
- `dbo.sysdiagrams` là bảng hỗ trợ Database Diagrams trên `MalariaAI_DB`, không thuộc 16–17 thực thể nghiệp vụ và không được đưa vào Class Diagram.

## Bổ sung từ điển: Admin workspace
Scope mở rộng Admin dùng lại `AnalysisHistory`, `ReviewRequests`, `AnalysisShares`, `ConsultationMessages`, `AIModels`, `ModelEvaluations`, không thêm bảng/cột. API Admin không trả đường dẫn file, dữ liệu bệnh nhân hay nội dung chat/review.
