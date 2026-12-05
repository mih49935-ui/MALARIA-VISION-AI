USE [MalariaAI_DB];
GO

IF OBJECT_ID('dbo.AuditLogs','U') IS NULL
BEGIN
    CREATE TABLE dbo.AuditLogs (
        LogID bigint IDENTITY(1,1) NOT NULL,
        UserID int NULL,
        Action varchar(100) NOT NULL,
        Module varchar(100) NOT NULL,
        Description nvarchar(500) NULL,
        Status varchar(20) NOT NULL CONSTRAINT DF_AuditLogs_Status DEFAULT ('Success'),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_AuditLogs_CreatedAt DEFAULT(SYSUTCDATETIME()),
        CONSTRAINT PK_AuditLogs PRIMARY KEY CLUSTERED (LogID),
        CONSTRAINT FK_AuditLogs_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID)
    );
END;
GO

IF COL_LENGTH('dbo.AuditLogs','LogID') IS NULL ALTER TABLE dbo.AuditLogs ADD LogID bigint IDENTITY(1,1) NOT NULL;
IF COL_LENGTH('dbo.AuditLogs','UserID') IS NULL ALTER TABLE dbo.AuditLogs ADD UserID int NULL;
IF COL_LENGTH('dbo.AuditLogs','Action') IS NULL ALTER TABLE dbo.AuditLogs ADD Action varchar(100) NOT NULL;
IF COL_LENGTH('dbo.AuditLogs','Module') IS NULL ALTER TABLE dbo.AuditLogs ADD Module varchar(100) NOT NULL;
IF COL_LENGTH('dbo.AuditLogs','Description') IS NULL ALTER TABLE dbo.AuditLogs ADD Description nvarchar(500) NULL;
IF COL_LENGTH('dbo.AuditLogs','Status') IS NULL ALTER TABLE dbo.AuditLogs ADD Status varchar(20) NOT NULL CONSTRAINT DF_AuditLogs_Status2 DEFAULT ('Success');
IF COL_LENGTH('dbo.AuditLogs','CreatedAt') IS NULL ALTER TABLE dbo.AuditLogs ADD CreatedAt datetime2 NOT NULL CONSTRAINT DF_AuditLogs_CreatedAt2 DEFAULT(SYSUTCDATETIME());
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.AuditLogs') AND name='IX_AuditLogs_CreatedAt')
    CREATE INDEX IX_AuditLogs_CreatedAt ON dbo.AuditLogs(CreatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.AuditLogs') AND name='IX_AuditLogs_Module_Status')
    CREATE INDEX IX_AuditLogs_Module_Status ON dbo.AuditLogs(Module,Status,CreatedAt DESC);
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id=OBJECT_ID('dbo.AuditLogs') AND name='IX_AuditLogs_UserID')
    CREATE INDEX IX_AuditLogs_UserID ON dbo.AuditLogs(UserID,CreatedAt DESC);
GO
