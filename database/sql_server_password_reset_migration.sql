/* Additive migration. Back up the isolated target database before applying. */
SET XACT_ABORT ON;
BEGIN TRANSACTION;
IF OBJECT_ID(N'dbo.PasswordResetTokens',N'U') IS NULL
BEGIN
 CREATE TABLE dbo.PasswordResetTokens(
  ResetID bigint IDENTITY(1,1) NOT NULL CONSTRAINT PK_PasswordResetTokens PRIMARY KEY,
  UserID int NOT NULL,
  OtpHash char(64) NOT NULL,
  ExpiresAt datetime2(0) NOT NULL,
  Attempts tinyint NOT NULL CONSTRAINT DF_PasswordReset_Attempts DEFAULT(0),
  UsedAt datetime2(0) NULL,
  ResetTokenHash char(64) NULL,
  ResetTokenExpiresAt datetime2(0) NULL,
  CreatedAt datetime2(0) NOT NULL CONSTRAINT DF_PasswordReset_Created DEFAULT(SYSUTCDATETIME()),
  CONSTRAINT FK_PasswordReset_Users FOREIGN KEY(UserID) REFERENCES dbo.Users(UserID) ON DELETE CASCADE,
  CONSTRAINT CK_PasswordReset_Attempts CHECK(Attempts<=5)
 );
 CREATE INDEX IX_PasswordReset_User ON dbo.PasswordResetTokens(UserID,ResetID DESC);
 CREATE INDEX IX_PasswordReset_Expiry ON dbo.PasswordResetTokens(ExpiresAt);
END;
COMMIT;
