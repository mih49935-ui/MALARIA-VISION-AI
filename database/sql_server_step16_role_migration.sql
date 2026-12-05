USE [MalariaAI_DB];
GO

/* MALARIA VISION AI - Bước 16.1: nền tảng Role/Admin/User */

IF COL_LENGTH('dbo.Users', 'LastLoginAt') IS NULL
BEGIN
    ALTER TABLE dbo.Users ADD LastLoginAt datetime2 NULL;
END;
GO

UPDATE dbo.Users
SET Role = 'User'
WHERE Role IS NULL
   OR LTRIM(RTRIM(Role)) = ''
   OR (LOWER(LTRIM(RTRIM(Role))) = 'user' AND Role <> 'User');
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.check_constraints
    WHERE parent_object_id = OBJECT_ID('dbo.Users') AND name = 'CK_Users_Role'
)
BEGIN
    ALTER TABLE dbo.Users ADD CONSTRAINT CK_Users_Role
        CHECK (Role IN ('Admin', 'User'));
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.Users') AND name = 'IX_Users_Role_IsActive'
)
BEGIN
    CREATE INDEX IX_Users_Role_IsActive ON dbo.Users(Role, IsActive);
END;
GO
