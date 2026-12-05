/*
MALARIA VISION AI - SQL Server schema
Creates a clean MalariaAI_DB database with no real users or patient data.
This script does not drop databases or existing tables.
*/

IF DB_ID(N'MalariaAI_DB') IS NULL
BEGIN
    CREATE DATABASE [MalariaAI_DB];
END;
GO

USE [MalariaAI_DB];
GO
SET XACT_ABORT ON;
GO

IF OBJECT_ID(N'dbo.Users', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users (
        UserID int IDENTITY(1,1) NOT NULL,
        FullName nvarchar(100) NOT NULL,
        Email nvarchar(150) NOT NULL,
        PasswordHash nvarchar(255) NOT NULL,
        Role varchar(20) NOT NULL CONSTRAINT DF_Users_Role DEFAULT ('User'),
        IsActive bit NOT NULL CONSTRAINT DF_Users_IsActive DEFAULT (1),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_Users_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NULL,
        LastLoginAt datetime2 NULL,
        CONSTRAINT PK_Users PRIMARY KEY CLUSTERED (UserID),
        CONSTRAINT UQ_Users_Email UNIQUE (Email),
        CONSTRAINT CK_Users_Role CHECK (Role IN ('Admin', 'User'))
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
        CONSTRAINT PK_AIModels PRIMARY KEY CLUSTERED (ModelID),
        CONSTRAINT UQ_AIModels_Name_Version UNIQUE (ModelName, Version)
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
        AnalyzedAt datetime2 NOT NULL,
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
GO

PRINT N'MALARIA VISION AI schema is ready.';
GO
