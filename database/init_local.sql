-- SQL Server only. Run from master, autocommit. Never switch or replace an existing database.
IF DB_NAME() <> N'master' OR @@TRANCOUNT <> 0 OR SERVERPROPERTY('EngineEdition') = 5
    THROW 51010, 'Run separately on local SQL Server in master with autocommit.', 1;
DECLARE @target nvarchar(4000) = COALESCE(CONVERT(nvarchar(4000),SESSION_CONTEXT(N'package_database')), N'MalariaAI_Package');
IF (@target <> N'MalariaAI_Package' AND @target NOT LIKE N'MalariaAI[_]Package[_]%')
    OR LEN(@target)>100 OR @target COLLATE Latin1_General_100_BIN2 LIKE N'%[^a-zA-Z0-9_]%'
    THROW 51011, 'Invalid package database name.', 1;
IF DB_ID(@target) IS NULL
BEGIN
    DECLARE @ddl nvarchar(500) = N'CREATE DATABASE ' + QUOTENAME(@target) + N' COLLATE SQL_Latin1_General_CP1_CI_AS';
    EXEC sys.sp_executesql @ddl;
END;
SELECT @target AS PackageDatabase, DB_ID(@target) AS DatabaseID;
