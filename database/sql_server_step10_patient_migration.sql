-- MALARIA VISION AI - Step 10
-- Migration: Patients and AnalysisHistory.PatientID
-- Backup required and completed before this migration.

SET XACT_ABORT ON;
GO

IF OBJECT_ID('dbo.Patients', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Patients (
        PatientID INT IDENTITY(1,1) NOT NULL,
        PatientCode NVARCHAR(100) NOT NULL,
        FullName NVARCHAR(200) NOT NULL,
        DateOfBirth DATE NULL,
        Gender NVARCHAR(20) NULL,
        Phone NVARCHAR(30) NULL,
        Address NVARCHAR(500) NULL,
        Notes NVARCHAR(MAX) NULL,
        UserID INT NOT NULL,
        CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_Patients_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt DATETIME2 NOT NULL CONSTRAINT DF_Patients_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        IsActive BIT NOT NULL CONSTRAINT DF_Patients_IsActive DEFAULT (1),
        CONSTRAINT PK_Patients PRIMARY KEY CLUSTERED (PatientID),
        CONSTRAINT FK_Patients_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID),
        CONSTRAINT UQ_Patients_User_PatientCode UNIQUE (UserID, PatientCode)
    );
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Patients_User_IsActive' AND object_id = OBJECT_ID('dbo.Patients'))
    CREATE INDEX IX_Patients_User_IsActive ON dbo.Patients(UserID, IsActive);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_Patients_User_Search' AND object_id = OBJECT_ID('dbo.Patients'))
    CREATE INDEX IX_Patients_User_Search ON dbo.Patients(UserID, PatientCode, FullName, Phone);
GO

IF COL_LENGTH('dbo.AnalysisHistory', 'PatientID') IS NULL
    ALTER TABLE dbo.AnalysisHistory ADD PatientID INT NULL;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.foreign_keys
    WHERE name = 'FK_AnalysisHistory_Patients'
      AND parent_object_id = OBJECT_ID('dbo.AnalysisHistory')
)
BEGIN
    ALTER TABLE dbo.AnalysisHistory
    ADD CONSTRAINT FK_AnalysisHistory_Patients
    FOREIGN KEY (PatientID) REFERENCES dbo.Patients(PatientID);
END;
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = 'IX_AnalysisHistory_PatientID' AND object_id = OBJECT_ID('dbo.AnalysisHistory'))
    CREATE INDEX IX_AnalysisHistory_PatientID ON dbo.AnalysisHistory(PatientID);
GO

-- Existing rows are not merged or guessed; links remain NULL until a patient is selected explicitly.
