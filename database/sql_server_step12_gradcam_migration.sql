-- MALARIA VISION AI - Step 12
-- Migration: Grad-CAM result storage
-- Completed backup: C:\Temp\MalariaAI_DB_step12_20261202_212835.bak
-- RESTORE VERIFYONLY completed without checksum/error.

SET XACT_ABORT ON;
GO

IF OBJECT_ID('dbo.GradCAMResults', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.GradCAMResults (
        GradCAMID BIGINT IDENTITY(1,1) NOT NULL,
        AnalysisID INT NOT NULL,
        ModelID INT NOT NULL,
        TargetClass NVARCHAR(20) NOT NULL,
        TargetLayer NVARCHAR(100) NOT NULL,
        HeatmapPath NVARCHAR(500) NOT NULL,
        OverlayPath NVARCHAR(500) NOT NULL,
        ProcessingTimeMs INT NOT NULL,
        CreatedAt DATETIME2 NOT NULL CONSTRAINT DF_GradCAMResults_CreatedAt DEFAULT (SYSUTCDATETIME()),
        AlgorithmVersion VARCHAR(20) NOT NULL,
        CONSTRAINT PK_GradCAMResults PRIMARY KEY CLUSTERED (GradCAMID),
        CONSTRAINT FK_GradCAMResults_AnalysisHistory FOREIGN KEY (AnalysisID)
            REFERENCES dbo.AnalysisHistory(AnalysisID),
        CONSTRAINT FK_GradCAMResults_AIModels FOREIGN KEY (ModelID)
            REFERENCES dbo.AIModels(ModelID),
        CONSTRAINT UQ_GradCAMResults_Analysis_Model_Target_Layer_Version
            UNIQUE (AnalysisID, ModelID, TargetClass, TargetLayer, AlgorithmVersion)
    );
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name = 'IX_GradCAMResults_AnalysisID' AND object_id = OBJECT_ID('dbo.GradCAMResults')
)
    CREATE INDEX IX_GradCAMResults_AnalysisID ON dbo.GradCAMResults(AnalysisID);
GO
