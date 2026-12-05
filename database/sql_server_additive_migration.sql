USE [MalariaAI_DB];
GO

/*
  MALARIA VISION AI - additive SQL Server migration
  - Does not delete tables or rows
  - Uses IF NOT EXISTS for backward-compatible schema additions
*/

IF COL_LENGTH('dbo.Users', 'UpdatedAt') IS NULL
BEGIN
    ALTER TABLE dbo.Users ADD UpdatedAt datetime2 NULL;
END;
GO

IF COL_LENGTH('dbo.AnalysisHistory', 'PatientCode') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD PatientCode nvarchar(100) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'PatientName') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD PatientName nvarchar(200) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'PatientAge') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD PatientAge int NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'PatientGender') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD PatientGender nvarchar(20) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'SampleDate') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD SampleDate nvarchar(20) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'AccountName') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD AccountName nvarchar(100) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'AccountEmail') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD AccountEmail nvarchar(150) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'ParasitizedProbability') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD ParasitizedProbability float NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'UninfectedProbability') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD UninfectedProbability float NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'ModelName') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD ModelName nvarchar(100) NULL;
IF COL_LENGTH('dbo.AnalysisHistory', 'Status') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD Status varchar(20) NOT NULL CONSTRAINT DF_AnalysisHistory_Status DEFAULT ('success') WITH VALUES;
IF COL_LENGTH('dbo.AnalysisHistory', 'UpdatedAt') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD UpdatedAt datetime2 NULL;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.AnalysisHistory') AND name = 'IX_AnalysisHistory_UserID_AnalyzedAt'
)
BEGIN
    CREATE INDEX IX_AnalysisHistory_UserID_AnalyzedAt
        ON dbo.AnalysisHistory(UserID, AnalyzedAt DESC);
END;

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.AnalysisHistory') AND name = 'IX_AnalysisHistory_Prediction'
)
BEGIN
    CREATE INDEX IX_AnalysisHistory_Prediction
        ON dbo.AnalysisHistory(Prediction);
END;

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.Users') AND name = 'IX_Users_IsActive'
)
BEGIN
    CREATE INDEX IX_Users_IsActive ON dbo.Users(IsActive);
END;
GO
