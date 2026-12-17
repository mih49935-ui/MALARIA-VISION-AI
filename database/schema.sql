-- Run in the selected empty target database, with stop-on-error enabled.
IF DB_NAME() IN ('master','model','tempdb','msdb','MalariaAI_DB','MalariaAI_DB_DEMO')
BEGIN
    RAISERROR('Select a separate package database and close this session.', 16, 1);
    SET NOEXEC ON;
END;
-- Delimiter for legacy DEMO readers only: USE [MalariaAI_DB];
GO
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET NUMERIC_ROUNDABORT OFF;
GO

IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users (
        UserID int IDENTITY(1,1) NOT NULL,
        FullName nvarchar(100) NOT NULL,
        Email nvarchar(150) NOT NULL,
        Phone nvarchar(30) NULL,
        PasswordHash nvarchar(255) NOT NULL,
        Role varchar(20) NOT NULL CONSTRAINT DF_Users_Role DEFAULT ('User'),
        IsActive bit NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT (1),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_Users_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NULL,
        LastLoginAt datetime2 NULL,
        CONSTRAINT PK_Users PRIMARY KEY CLUSTERED (UserID),
        CONSTRAINT UQ_Users_Email UNIQUE (Email),
        CONSTRAINT CK_Users_Role CHECK (Role IN ('Admin', 'Doctor', 'User'))
    );
END;
GO

IF OBJECT_ID(N'dbo.AIModels', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AIModels (
        ModelID int IDENTITY(1,1) NOT NULL,
        ModelName nvarchar(100) NOT NULL,
        Version nvarchar(30) NOT NULL,
        ModelPath nvarchar(500) NULL,
        Accuracy float NULL,
        PrecisionScore float NULL,
        RecallScore float NULL,
        F1Score float NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_AIModels_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_AIModels PRIMARY KEY CLUSTERED (ModelID)
    );
END;
GO

IF OBJECT_ID(N'dbo.Patients', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Patients (
        PatientID int IDENTITY(1,1) NOT NULL,
        PatientCode nvarchar(100) NOT NULL,
        FullName nvarchar(200) NOT NULL,
        DateOfBirth date NULL,
        Gender nvarchar(20) NULL,
        Phone nvarchar(30) NULL,
        Address nvarchar(500) NULL,
        Notes nvarchar(max) NULL,
        UserID int NOT NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_Patients_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NOT NULL CONSTRAINT DF_Patients_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        IsActive bit NOT NULL CONSTRAINT DF_Patients_IsActive DEFAULT (1),
        CONSTRAINT PK_Patients PRIMARY KEY CLUSTERED (PatientID),
        CONSTRAINT FK_Patients_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT UQ_Patients_User_PatientCode UNIQUE (UserID, PatientCode)
    );
END;
GO

IF OBJECT_ID(N'dbo.AnalysisHistory', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AnalysisHistory (
        AnalysisID int IDENTITY(1,1) NOT NULL,
        UserID int NOT NULL,
        ModelID int NULL,
        ImageName nvarchar(255) NOT NULL,
        ImagePath nvarchar(500) NOT NULL,
        Prediction varchar(30) NOT NULL,
        Confidence float NULL,
        AnalyzedAt datetime2 NOT NULL CONSTRAINT DF_AnalysisHistory_AnalyzedAt DEFAULT (SYSUTCDATETIME()),
        PatientCode nvarchar(100) NULL,
        PatientName nvarchar(200) NULL,
        PatientAge int NULL,
        PatientGender nvarchar(20) NULL,
        SampleDate nvarchar(20) NULL,
        AccountName nvarchar(100) NULL,
        AccountEmail nvarchar(150) NULL,
        ParasitizedProbability float NULL,
        UninfectedProbability float NULL,
        ModelName nvarchar(100) NULL,
        Status varchar(20) NOT NULL CONSTRAINT DF_AnalysisHistory_Status DEFAULT ('success'),
        UpdatedAt datetime2 NULL,
        PatientID int NULL,
        CONSTRAINT CK_AnalysisHistory_Prediction CHECK (Prediction IN ('Parasitized','Uninfected','Uncertain')),
        CONSTRAINT CK_AnalysisHistory_Confidence CHECK (Confidence IS NULL OR (Confidence >= 0 AND Confidence <= 1)),
        CONSTRAINT PK_AnalysisHistory PRIMARY KEY CLUSTERED (AnalysisID),
        CONSTRAINT FK_AnalysisHistory_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_AnalysisHistory_AIModels FOREIGN KEY (ModelID) REFERENCES dbo.AIModels(ModelID),
        CONSTRAINT FK_AnalysisHistory_Patients FOREIGN KEY (PatientID) REFERENCES dbo.Patients(PatientID)
    );
END;
GO

IF OBJECT_ID(N'dbo.GradCAMResults', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.GradCAMResults (
        GradCAMID bigint IDENTITY(1,1) NOT NULL,
        AnalysisID int NOT NULL,
        ModelID int NOT NULL,
        TargetClass nvarchar(20) NOT NULL,
        TargetLayer nvarchar(100) NOT NULL,
        HeatmapPath nvarchar(500) NOT NULL,
        OverlayPath nvarchar(500) NOT NULL,
        ProcessingTimeMs int NOT NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_GradCAMResults_CreatedAt DEFAULT (SYSUTCDATETIME()),
        AlgorithmVersion varchar(20) NOT NULL,
        CONSTRAINT PK_GradCAMResults PRIMARY KEY CLUSTERED (GradCAMID),
        CONSTRAINT FK_GradCAMResults_AnalysisHistory FOREIGN KEY (AnalysisID) REFERENCES dbo.AnalysisHistory(AnalysisID),
        CONSTRAINT FK_GradCAMResults_AIModels FOREIGN KEY (ModelID) REFERENCES dbo.AIModels(ModelID),
        CONSTRAINT UQ_GradCAMResults UNIQUE (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)
    );
END;
GO

IF OBJECT_ID(N'dbo.ModelEvaluations', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ModelEvaluations (
        EvaluationID bigint IDENTITY(1,1) NOT NULL,
        ModelID int NOT NULL,
        DatasetName nvarchar(100) NOT NULL,
        TestSamples int NOT NULL,
        Accuracy float NOT NULL,
        Precision float NOT NULL,
        Recall float NOT NULL,
        Specificity float NOT NULL,
        F1Score float NOT NULL,
        RocAuc float NOT NULL,
        TestLoss float NULL,
        TruePositive int NOT NULL,
        TrueNegative int NOT NULL,
        FalsePositive int NOT NULL,
        FalseNegative int NOT NULL,
        AverageInferenceTimeMs float NULL,
        EvaluatedAt datetime2 NOT NULL CONSTRAINT DF_ModelEvaluations_EvaluatedAt DEFAULT (SYSUTCDATETIME()),
        ModelVersion nvarchar(50) NOT NULL CONSTRAINT DF_ModelEvaluations_ModelVersion DEFAULT ('1.0'),
        ClassificationThreshold float NOT NULL CONSTRAINT DF_ModelEvaluations_Threshold DEFAULT (0.5),
        DatasetSeed int NULL,
        SplitDescription nvarchar(500) NULL,
        ChartDirectory nvarchar(500) NULL,
        ConfigurationJson nvarchar(max) NULL,
        CONSTRAINT PK_ModelEvaluations PRIMARY KEY CLUSTERED (EvaluationID),
        CONSTRAINT FK_ModelEvaluations_AIModels FOREIGN KEY (ModelID) REFERENCES dbo.AIModels(ModelID)
    );
END;
GO

IF OBJECT_ID(N'dbo.ChatSessions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ChatSessions (
        SessionID int IDENTITY(1,1) NOT NULL,
        UserID int NOT NULL,
        Title nvarchar(200) NOT NULL CONSTRAINT DF_ChatSessions_Title DEFAULT (N'Cuộc trò chuyện mới'),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ChatSessions_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NOT NULL CONSTRAINT DF_ChatSessions_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_ChatSessions PRIMARY KEY CLUSTERED (SessionID),
        CONSTRAINT FK_ChatSessions_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID)
    );
END;
GO

IF OBJECT_ID(N'dbo.ChatMessages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ChatMessages (
        MessageID bigint IDENTITY(1,1) NOT NULL,
        SessionID int NOT NULL,
        Role varchar(20) NOT NULL,
        Content nvarchar(max) NOT NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ChatMessages_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_ChatMessages PRIMARY KEY CLUSTERED (MessageID),
        CONSTRAINT FK_ChatMessages_Sessions FOREIGN KEY (SessionID) REFERENCES dbo.ChatSessions(SessionID) ON DELETE CASCADE,
        CONSTRAINT CK_ChatMessages_Role CHECK (Role IN ('user', 'assistant'))
    );
END;
GO

IF OBJECT_ID(N'dbo.AuditLogs', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AuditLogs (
        LogID bigint IDENTITY(1,1) NOT NULL,
        UserID int NULL,
        Action varchar(100) NOT NULL,
        Module varchar(100) NOT NULL,
        Description nvarchar(500) NULL,
        Status varchar(20) NOT NULL CONSTRAINT DF_AuditLogs_Status DEFAULT ('Success'),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_AuditLogs_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_AuditLogs PRIMARY KEY CLUSTERED (LogID),
        CONSTRAINT FK_AuditLogs_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID)
    );
END;
GO

IF OBJECT_ID(N'dbo.DoctorProfiles', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.DoctorProfiles (
        DoctorID int IDENTITY(1,1) NOT NULL,
        UserID int NOT NULL,
        FullName nvarchar(150) NOT NULL,
        Specialization nvarchar(200) NOT NULL,
        Qualification nvarchar(200) NULL,
        Workplace nvarchar(250) NULL,
        YearsOfExperience int NOT NULL CONSTRAINT DF_DoctorProfiles_Experience DEFAULT ((0)),
        Biography nvarchar(max) NULL,
        AvatarUrl nvarchar(500) NULL,
        VerificationStatus varchar(20) NOT NULL CONSTRAINT DF_DoctorProfiles_Verification DEFAULT ('PENDING'),
        VerifiedBy int NULL,
        VerifiedAt datetime2 NULL,
        VerificationNote nvarchar(1000) NULL,
        IsDemo bit NOT NULL CONSTRAINT DF_DoctorProfiles_IsDemo DEFAULT ((1)),
        IsActive bit NOT NULL CONSTRAINT DF_DoctorProfiles_IsActive DEFAULT ((1)),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_DoctorProfiles_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NOT NULL CONSTRAINT DF_DoctorProfiles_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_DoctorProfiles PRIMARY KEY CLUSTERED (DoctorID),
        CONSTRAINT UQ_DoctorProfiles_User UNIQUE (UserID),
        CONSTRAINT FK_DoctorProfiles_User FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_DoctorProfiles_VerifiedBy FOREIGN KEY (VerifiedBy) REFERENCES dbo.Users(UserID),
        CONSTRAINT CK_DoctorProfiles_Verification CHECK (VerificationStatus IN ('PENDING','VERIFIED','REJECTED','REVOKED')),
        CONSTRAINT CK_DoctorProfiles_Experience CHECK (YearsOfExperience >= 0 AND YearsOfExperience <= 80),
        CONSTRAINT CK_DoctorProfiles_VerifiedInfo CHECK (VerificationStatus <> 'VERIFIED' OR (VerifiedBy IS NOT NULL AND VerifiedAt IS NOT NULL AND VerifiedBy <> UserID))
    );
END;
GO

IF OBJECT_ID(N'dbo.AnalysisShares', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.AnalysisShares (
        ShareID int IDENTITY(1,1) NOT NULL,
        AnalysisID int NOT NULL,
        OwnerUserID int NOT NULL,
        DoctorID int NOT NULL,
        IsActive bit NOT NULL CONSTRAINT DF_AnalysisShares_IsActive DEFAULT ((1)),
        SharedAt datetime2 NOT NULL CONSTRAINT DF_AnalysisShares_SharedAt DEFAULT (SYSUTCDATETIME()),
        ExpiresAt datetime2 NULL,
        RevokedAt datetime2 NULL,
        RevokedBy int NULL,
        CONSTRAINT PK_AnalysisShares PRIMARY KEY CLUSTERED (ShareID),
        CONSTRAINT UQ_AnalysisShares_Identity UNIQUE (ShareID, AnalysisID, OwnerUserID, DoctorID),
        CONSTRAINT FK_AnalysisShares_Analysis FOREIGN KEY (AnalysisID) REFERENCES dbo.AnalysisHistory(AnalysisID),
        CONSTRAINT FK_AnalysisShares_Owner FOREIGN KEY (OwnerUserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_AnalysisShares_Doctor FOREIGN KEY (DoctorID) REFERENCES dbo.DoctorProfiles(DoctorID),
        CONSTRAINT FK_AnalysisShares_RevokedBy FOREIGN KEY (RevokedBy) REFERENCES dbo.Users(UserID),
        CONSTRAINT CK_AnalysisShares_Expiry CHECK (ExpiresAt IS NULL OR ExpiresAt > SharedAt),
        CONSTRAINT CK_AnalysisShares_Revoked CHECK ((IsActive=1 AND RevokedAt IS NULL AND RevokedBy IS NULL) OR (IsActive=0 AND RevokedAt IS NOT NULL AND RevokedBy IS NOT NULL))
    );
END;
GO

IF OBJECT_ID(N'dbo.ReviewRequests', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ReviewRequests (
        RequestID int IDENTITY(1,1) NOT NULL,
        AnalysisID int NOT NULL,
        UserID int NOT NULL,
        DoctorID int NOT NULL,
        ShareID int NOT NULL,
        Title nvarchar(250) NOT NULL,
        Description nvarchar(max) NULL,
        Status varchar(20) NOT NULL CONSTRAINT DF_ReviewRequests_Status DEFAULT ('PENDING'),
        Priority varchar(10) NOT NULL CONSTRAINT DF_ReviewRequests_Priority DEFAULT ('NORMAL'),
        IsOpen bit NOT NULL CONSTRAINT DF_ReviewRequests_IsOpen DEFAULT ((1)),
        RejectionReason nvarchar(1000) NULL,
        CancellationReason nvarchar(1000) NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ReviewRequests_CreatedAt DEFAULT (SYSUTCDATETIME()),
        AcceptedAt datetime2 NULL,
        CompletedAt datetime2 NULL,
        UpdatedAt datetime2 NOT NULL CONSTRAINT DF_ReviewRequests_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_ReviewRequests PRIMARY KEY CLUSTERED (RequestID),
        CONSTRAINT UQ_ReviewRequests_Doctor UNIQUE (RequestID, DoctorID),
        CONSTRAINT FK_ReviewRequests_Analysis FOREIGN KEY (AnalysisID) REFERENCES dbo.AnalysisHistory(AnalysisID),
        CONSTRAINT FK_ReviewRequests_User FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_ReviewRequests_Doctor FOREIGN KEY (DoctorID) REFERENCES dbo.DoctorProfiles(DoctorID),
        CONSTRAINT FK_ReviewRequests_Share FOREIGN KEY (ShareID, AnalysisID, UserID, DoctorID) REFERENCES dbo.AnalysisShares(ShareID, AnalysisID, OwnerUserID, DoctorID),
        CONSTRAINT CK_ReviewRequests_Status CHECK (Status IN ('PENDING','IN_REVIEW','COMPLETED','REJECTED','CANCELLED')),
        CONSTRAINT CK_ReviewRequests_Priority CHECK (Priority IN ('LOW','NORMAL','HIGH')),
        CONSTRAINT CK_ReviewRequests_IsOpen CHECK ((Status IN ('PENDING','IN_REVIEW') AND IsOpen=1) OR (Status IN ('COMPLETED','REJECTED','CANCELLED') AND IsOpen=0)),
        CONSTRAINT CK_ReviewRequests_Completed CHECK (Status <> 'COMPLETED' OR CompletedAt IS NOT NULL),
        CONSTRAINT CK_ReviewRequests_Rejection CHECK (Status <> 'REJECTED' OR NULLIF(LTRIM(RTRIM(RejectionReason)),N'') IS NOT NULL)
    );
END;
GO

IF OBJECT_ID(N'dbo.ReviewResponses', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ReviewResponses (
        ResponseID int IDENTITY(1,1) NOT NULL,
        RequestID int NOT NULL,
        DoctorID int NOT NULL,
        ReviewResult varchar(30) NOT NULL,
        Comments nvarchar(max) NOT NULL,
        Recommendation nvarchar(max) NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ReviewResponses_CreatedAt DEFAULT (SYSUTCDATETIME()),
        ResponseStatus varchar(10) NOT NULL CONSTRAINT DF_ReviewResponses_Status DEFAULT ('SENT'),
        ImageQuality nvarchar(2000) NULL,
        AIAssessment nvarchar(4000) NULL,
        UpdatedAt datetime2 NULL,
        SentAt datetime2 NULL,
        CONSTRAINT CK_ReviewResponses_Status CHECK (
            ResponseStatus IN ('DRAFT', 'SENT') AND (ResponseStatus <> 'DRAFT' OR SentAt IS NULL)
        ),
        CONSTRAINT PK_ReviewResponses PRIMARY KEY CLUSTERED (ResponseID),
        CONSTRAINT FK_ReviewResponses_RequestDoctor FOREIGN KEY (RequestID,DoctorID) REFERENCES dbo.ReviewRequests(RequestID,DoctorID),
        CONSTRAINT CK_ReviewResponses_Result CHECK (ReviewResult IN ('AGREE_WITH_AI','DISAGREE_WITH_AI','UNCERTAIN','IMAGE_UNSUITABLE')),
        CONSTRAINT CK_ReviewResponses_Comments CHECK (LEN(LTRIM(RTRIM(Comments))) > 0)
    );
END;
GO

IF OBJECT_ID(N'dbo.ConsultationMessages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ConsultationMessages (
        MessageID int IDENTITY(1,1) NOT NULL,
        ClientMessageID uniqueidentifier NULL,
        RequestID int NOT NULL,
        SenderUserID int NOT NULL,
        ReceiverUserID int NOT NULL,
        MessageContent nvarchar(max) NOT NULL,
        IsRead bit NOT NULL CONSTRAINT DF_ConsultationMessages_IsRead DEFAULT ((0)),
        ReadAt datetime2 NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ConsultationMessages_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_ConsultationMessages PRIMARY KEY CLUSTERED (MessageID),
        CONSTRAINT FK_ConsultationMessages_Request FOREIGN KEY (RequestID) REFERENCES dbo.ReviewRequests(RequestID),
        CONSTRAINT FK_ConsultationMessages_Sender FOREIGN KEY (SenderUserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_ConsultationMessages_Receiver FOREIGN KEY (ReceiverUserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT CK_ConsultationMessages_Users CHECK (SenderUserID <> ReceiverUserID),
        CONSTRAINT CK_ConsultationMessages_Content CHECK (LEN(LTRIM(RTRIM(MessageContent))) > 0),
        CONSTRAINT CK_ConsultationMessages_Read CHECK ((IsRead=0 AND ReadAt IS NULL) OR (IsRead=1 AND ReadAt IS NOT NULL))
    );
END;
GO

IF OBJECT_ID(N'dbo.Notifications', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Notifications (
        NotificationID int IDENTITY(1,1) NOT NULL,
        UserID int NOT NULL,
        RequestID int NULL,
        Title nvarchar(250) NOT NULL,
        Content nvarchar(2000) NOT NULL,
        NotificationType varchar(30) NOT NULL CONSTRAINT DF_Notifications_Type DEFAULT ('SYSTEM'),
        IsRead bit NOT NULL CONSTRAINT DF_Notifications_IsRead DEFAULT ((0)),
        ReadAt datetime2 NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_Notifications_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT PK_Notifications PRIMARY KEY CLUSTERED (NotificationID),
        CONSTRAINT FK_Notifications_User FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT FK_Notifications_Request FOREIGN KEY (RequestID) REFERENCES dbo.ReviewRequests(RequestID),
        CONSTRAINT CK_Notifications_Type CHECK (NotificationType IN ('SYSTEM','REVIEW_REQUEST','REVIEW_ACCEPTED','REVIEW_COMPLETED','REVIEW_REJECTED','REVIEW_CANCELLED','NEW_MESSAGE','SHARE_REVOKED','DOCTOR_VERIFIED','SECURITY')),
        CONSTRAINT CK_Notifications_Read CHECK ((IsRead=0 AND ReadAt IS NULL) OR (IsRead=1 AND ReadAt IS NOT NULL))
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_Users_Role_IsActive' AND object_id=OBJECT_ID('dbo.Users'))
    CREATE INDEX IX_Users_Role_IsActive ON dbo.Users(Role, IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_Users_IsActive' AND object_id=OBJECT_ID('dbo.Users'))
    CREATE INDEX IX_Users_IsActive ON dbo.Users(IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_Patients_User_IsActive' AND object_id=OBJECT_ID('dbo.Patients'))
    CREATE INDEX IX_Patients_User_IsActive ON dbo.Patients(UserID, IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_Patients_User_Search' AND object_id=OBJECT_ID('dbo.Patients'))
    CREATE INDEX IX_Patients_User_Search ON dbo.Patients(UserID, PatientCode, FullName, Phone);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AnalysisHistory_UserID_AnalyzedAt' AND object_id=OBJECT_ID('dbo.AnalysisHistory'))
    CREATE INDEX IX_AnalysisHistory_UserID_AnalyzedAt ON dbo.AnalysisHistory(UserID, AnalyzedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AnalysisHistory_Prediction' AND object_id=OBJECT_ID('dbo.AnalysisHistory'))
    CREATE INDEX IX_AnalysisHistory_Prediction ON dbo.AnalysisHistory(Prediction);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AnalysisHistory_PatientID' AND object_id=OBJECT_ID('dbo.AnalysisHistory'))
    CREATE INDEX IX_AnalysisHistory_PatientID ON dbo.AnalysisHistory(PatientID);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_GradCAMResults_AnalysisID' AND object_id=OBJECT_ID('dbo.GradCAMResults'))
    CREATE INDEX IX_GradCAMResults_AnalysisID ON dbo.GradCAMResults(AnalysisID);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ModelEvaluations_Model_EvaluatedAt' AND object_id=OBJECT_ID('dbo.ModelEvaluations'))
    CREATE INDEX IX_ModelEvaluations_Model_EvaluatedAt ON dbo.ModelEvaluations(ModelID, EvaluatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ChatSessions_UserID_UpdatedAt' AND object_id=OBJECT_ID('dbo.ChatSessions'))
    CREATE INDEX IX_ChatSessions_UserID_UpdatedAt ON dbo.ChatSessions(UserID, UpdatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ChatMessages_SessionID_CreatedAt' AND object_id=OBJECT_ID('dbo.ChatMessages'))
    CREATE INDEX IX_ChatMessages_SessionID_CreatedAt ON dbo.ChatMessages(SessionID, CreatedAt ASC, MessageID ASC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AuditLogs_CreatedAt' AND object_id=OBJECT_ID('dbo.AuditLogs'))
    CREATE INDEX IX_AuditLogs_CreatedAt ON dbo.AuditLogs(CreatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AuditLogs_Module_Status' AND object_id=OBJECT_ID('dbo.AuditLogs'))
    CREATE INDEX IX_AuditLogs_Module_Status ON dbo.AuditLogs(Module,Status,CreatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AuditLogs_UserID' AND object_id=OBJECT_ID('dbo.AuditLogs'))
    CREATE INDEX IX_AuditLogs_UserID ON dbo.AuditLogs(UserID,CreatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_DoctorProfiles_Status' AND object_id=OBJECT_ID('dbo.DoctorProfiles'))
    CREATE INDEX IX_DoctorProfiles_Status ON dbo.DoctorProfiles(VerificationStatus, IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_AnalysisShares_Doctor' AND object_id=OBJECT_ID('dbo.AnalysisShares'))
    CREATE INDEX IX_AnalysisShares_Doctor ON dbo.AnalysisShares(DoctorID, IsActive);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_AnalysisShares_Active' AND object_id=OBJECT_ID('dbo.AnalysisShares'))
    CREATE UNIQUE INDEX UX_AnalysisShares_Active ON dbo.AnalysisShares(AnalysisID, OwnerUserID, DoctorID) WHERE IsActive=1;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ReviewRequests_Doctor' AND object_id=OBJECT_ID('dbo.ReviewRequests'))
    CREATE INDEX IX_ReviewRequests_Doctor ON dbo.ReviewRequests(DoctorID, Status, CreatedAt);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ReviewRequests_User' AND object_id=OBJECT_ID('dbo.ReviewRequests'))
    CREATE INDEX IX_ReviewRequests_User ON dbo.ReviewRequests(UserID, Status, CreatedAt);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_ReviewRequests_Open' AND object_id=OBJECT_ID('dbo.ReviewRequests'))
    CREATE UNIQUE INDEX UX_ReviewRequests_Open ON dbo.ReviewRequests(AnalysisID, UserID, DoctorID) WHERE IsOpen=1;
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_ReviewResponses_Request' AND object_id=OBJECT_ID('dbo.ReviewResponses'))
    CREATE UNIQUE INDEX UX_ReviewResponses_Request ON dbo.ReviewResponses(RequestID);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ReviewResponses_Request' AND object_id=OBJECT_ID('dbo.ReviewResponses'))
    CREATE INDEX IX_ReviewResponses_Request ON dbo.ReviewResponses(RequestID, CreatedAt);
IF COL_LENGTH('dbo.ConsultationMessages','ClientMessageID') IS NOT NULL
    AND NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='UX_ConsultationMessages_ClientMessage' AND object_id=OBJECT_ID('dbo.ConsultationMessages'))
    EXEC(N'CREATE UNIQUE INDEX UX_ConsultationMessages_ClientMessage ON dbo.ConsultationMessages(RequestID,SenderUserID,ClientMessageID) WHERE ClientMessageID IS NOT NULL');
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ConsultationMessages_Request' AND object_id=OBJECT_ID('dbo.ConsultationMessages'))
    CREATE INDEX IX_ConsultationMessages_Request ON dbo.ConsultationMessages(RequestID, CreatedAt);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_ConsultationMessages_Receiver' AND object_id=OBJECT_ID('dbo.ConsultationMessages'))
    CREATE INDEX IX_ConsultationMessages_Receiver ON dbo.ConsultationMessages(ReceiverUserID, IsRead);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name='IX_Notifications_User' AND object_id=OBJECT_ID('dbo.Notifications'))
    CREATE INDEX IX_Notifications_User ON dbo.Notifications(UserID, IsRead, CreatedAt);
GO


/*
Step 19.1: apply only to the explicitly selected application database.
DDL is transactional and safe to rerun. No existing account data is updated.
*/
SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    IF OBJECT_ID(N'dbo.AuthSessions', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.AuthSessions (
            TokenID uniqueidentifier NOT NULL,
            UserID int NOT NULL,
            IssuedAt datetime2(0) NOT NULL,
            ExpiresAt datetime2(0) NOT NULL,
            RevokedAt datetime2(7) NULL,
            CONSTRAINT PK_AuthSessions PRIMARY KEY NONCLUSTERED (TokenID),
            CONSTRAINT FK_AuthSessions_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID) ON DELETE CASCADE,
            CONSTRAINT CK_AuthSessions_Expiry CHECK (ExpiresAt > IssuedAt)
        );
    END;

    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.AuthSessions')
                   AND name=N'IX_AuthSessions_Expiry')
        CREATE UNIQUE CLUSTERED INDEX IX_AuthSessions_Expiry ON dbo.AuthSessions (ExpiresAt, TokenID);

    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.AuthSessions')
                   AND name=N'IX_AuthSessions_ActiveUser')
        CREATE INDEX IX_AuthSessions_ActiveUser ON dbo.AuthSessions (UserID)
        WHERE RevokedAt IS NULL;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO

/*
Password recovery: transactional, idempotent DDL for dbo.PasswordResetTokens.
*/
SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;

    IF OBJECT_ID(N'dbo.PasswordResetTokens', N'U') IS NULL
    BEGIN
        CREATE TABLE dbo.PasswordResetTokens (
            ResetID bigint IDENTITY(1,1) NOT NULL CONSTRAINT PK_PasswordResetTokens PRIMARY KEY,
            UserID int NOT NULL,
            OtpHash char(64) NOT NULL,
            ExpiresAt datetime2(0) NOT NULL,
            Attempts tinyint NOT NULL CONSTRAINT DF_PasswordReset_Attempts DEFAULT (0),
            UsedAt datetime2(0) NULL,
            ResetTokenHash char(64) NULL,
            ResetTokenExpiresAt datetime2(0) NULL,
            CreatedAt datetime2(0) NOT NULL CONSTRAINT DF_PasswordReset_Created DEFAULT (SYSUTCDATETIME()),
            CONSTRAINT FK_PasswordReset_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID) ON DELETE CASCADE,
            CONSTRAINT CK_PasswordReset_Attempts CHECK (Attempts <= 5)
        );
    END;

    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.PasswordResetTokens')
                   AND name=N'IX_PasswordReset_User')
        CREATE INDEX IX_PasswordReset_User ON dbo.PasswordResetTokens (UserID, ResetID DESC);

    IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID(N'dbo.PasswordResetTokens')
                   AND name=N'IX_PasswordReset_Expiry')
        CREATE INDEX IX_PasswordReset_Expiry ON dbo.PasswordResetTokens (ExpiresAt);

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
