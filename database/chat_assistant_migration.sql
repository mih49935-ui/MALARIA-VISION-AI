USE [MalariaAI_DB];
GO

IF OBJECT_ID(N'dbo.ChatSessions', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ChatSessions
    (
        SessionID int IDENTITY(1,1) NOT NULL CONSTRAINT PK_ChatSessions PRIMARY KEY,
        UserID int NOT NULL,
        Title nvarchar(200) NOT NULL CONSTRAINT DF_ChatSessions_Title DEFAULT (N'Cuộc trò chuyện mới'),
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ChatSessions_CreatedAt DEFAULT (SYSUTCDATETIME()),
        UpdatedAt datetime2 NOT NULL CONSTRAINT DF_ChatSessions_UpdatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_ChatSessions_Users FOREIGN KEY (UserID) REFERENCES dbo.Users(UserID)
    );
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.ChatSessions') AND name = N'IX_ChatSessions_UserID_UpdatedAt'
)
BEGIN
    CREATE INDEX IX_ChatSessions_UserID_UpdatedAt
        ON dbo.ChatSessions(UserID, UpdatedAt DESC);
END;
GO

IF OBJECT_ID(N'dbo.ChatMessages', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.ChatMessages
    (
        MessageID bigint IDENTITY(1,1) NOT NULL CONSTRAINT PK_ChatMessages PRIMARY KEY,
        SessionID int NOT NULL,
        Role varchar(20) NOT NULL,
        Content nvarchar(max) NOT NULL,
        CreatedAt datetime2 NOT NULL CONSTRAINT DF_ChatMessages_CreatedAt DEFAULT (SYSUTCDATETIME()),
        CONSTRAINT FK_ChatMessages_Sessions FOREIGN KEY (SessionID)
            REFERENCES dbo.ChatSessions(SessionID) ON DELETE CASCADE,
        CONSTRAINT CK_ChatMessages_Role CHECK (Role IN ('user', 'assistant'))
    );
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID(N'dbo.ChatMessages') AND name = N'IX_ChatMessages_SessionID_CreatedAt'
)
BEGIN
    CREATE INDEX IX_ChatMessages_SessionID_CreatedAt
        ON dbo.ChatMessages(SessionID, CreatedAt ASC, MessageID ASC);
END;
GO
