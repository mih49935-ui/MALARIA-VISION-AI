-- Provision the database user separately. Do not embed credentials.
SET XACT_ABORT ON;
IF DB_NAME() IN ('master','model','tempdb','msdb','MalariaAI_DB','MalariaAI_DB_DEMO')
    THROW 51001, 'Select a separate package database.', 1;
IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name=N'malaria_backend_runtime' AND type='S')
    THROW 51002, 'Provision the dedicated SQL user before applying grants.', 1;
IF EXISTS (SELECT 1 FROM sys.database_role_members
           WHERE member_principal_id=USER_ID('malaria_backend_runtime')
             AND role_principal_id<>ISNULL(USER_ID('malaria_backend_role'),-1))
    THROW 51003, 'Unexpected runtime role membership.', 1;
IF EXISTS (SELECT 1 FROM sys.database_permissions
           WHERE grantee_principal_id=USER_ID('malaria_backend_runtime')
             AND NOT (class=0 AND permission_name='CONNECT' AND state='G'))
    THROW 51004, 'Unexpected direct runtime permissions.', 1;
BEGIN TRY
    BEGIN TRANSACTION;
    IF DATABASE_PRINCIPAL_ID('malaria_backend_role') IS NULL
        CREATE ROLE [malaria_backend_role] AUTHORIZATION dbo;
    IF NOT EXISTS (SELECT 1 FROM sys.database_principals WHERE name='malaria_backend_role'
                   AND type='R' AND owning_principal_id=USER_ID('dbo'))
       OR EXISTS (SELECT 1 FROM sys.database_role_members WHERE
            member_principal_id=USER_ID('malaria_backend_role') OR
            (role_principal_id=USER_ID('malaria_backend_role') AND member_principal_id<>USER_ID('malaria_backend_runtime')))
        THROW 51005, 'Unexpected role owner or members.', 1;
    GRANT CONNECT TO [malaria_backend_runtime];
    GRANT SELECT, INSERT ON OBJECT::dbo.[Users] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[Users] ([FullName], [PasswordHash], [LastLoginAt], [UpdatedAt], [IsActive], [Role]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[DoctorProfiles] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[DoctorProfiles] ([FullName], [Specialization], [Qualification], [Workplace], [YearsOfExperience], [Biography], [VerificationStatus], [VerifiedBy], [VerifiedAt], [VerificationNote], [UpdatedAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[AuthSessions] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[AuthSessions] ([RevokedAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[Patients] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[Patients] ([PatientCode], [FullName], [DateOfBirth], [Gender], [Phone], [Address], [Notes], [UpdatedAt], [IsActive]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[AIModels] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[AIModels] ([Accuracy], [PrecisionScore], [RecallScore], [F1Score]) TO [malaria_backend_role];
    GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.[AnalysisHistory] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[AnalysisHistory] ([ModelID]) TO [malaria_backend_role];
    GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.[GradCAMResults] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[GradCAMResults] ([HeatmapPath], [OverlayPath], [ProcessingTimeMs], [CreatedAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT, DELETE ON OBJECT::dbo.[ChatSessions] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[ChatSessions] ([UpdatedAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[AnalysisShares] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[AnalysisShares] ([IsActive], [RevokedAt], [RevokedBy]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[ReviewRequests] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[ReviewRequests] ([Status], [IsOpen], [RejectionReason], [AcceptedAt], [UpdatedAt], [CompletedAt], [CancellationReason]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[ReviewResponses] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[ReviewResponses] ([ReviewResult], [Comments], [Recommendation], [ImageQuality], [AIAssessment], [UpdatedAt], [ResponseStatus], [SentAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[ConsultationMessages] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[ConsultationMessages] ([IsRead], [ReadAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[Notifications] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[Notifications] ([IsRead], [ReadAt]) TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[AuditLogs] TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[ChatMessages] TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[ModelEvaluations] TO [malaria_backend_role];
    GRANT SELECT, INSERT ON OBJECT::dbo.[PasswordResetTokens] TO [malaria_backend_role];
    GRANT UPDATE ON OBJECT::dbo.[PasswordResetTokens] ([Attempts], [UsedAt], [ResetTokenHash], [ResetTokenExpiresAt]) TO [malaria_backend_role];

    IF (SELECT COUNT(*) FROM sys.database_permissions WHERE grantee_principal_id=USER_ID('malaria_backend_role')) <> 100
       OR EXISTS (SELECT 1 FROM sys.database_permissions WHERE grantee_principal_id=USER_ID('malaria_backend_role')
                  AND (class<>1 OR state<>'G'))
        THROW 51006, 'Unexpected runtime grant set.', 1;
    IF NOT EXISTS (SELECT 1 FROM sys.database_role_members WHERE role_principal_id=USER_ID('malaria_backend_role')
                   AND member_principal_id=USER_ID('malaria_backend_runtime'))
        ALTER ROLE [malaria_backend_role] ADD MEMBER [malaria_backend_runtime];
    COMMIT;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK;
    THROW;
END CATCH;
