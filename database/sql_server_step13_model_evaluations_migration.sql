-- MALARIA VISION AI - Step 13
-- Migration: Long-term model evaluation storage
-- Backup and RESTORE VERIFYONLY required before execution.

SET XACT_ABORT ON;
GO

IF OBJECT_ID('dbo.ModelEvaluations', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.ModelEvaluations (
        EvaluationID BIGINT IDENTITY(1,1) NOT NULL,
        ModelID INT NOT NULL,
        DatasetName NVARCHAR(100) NOT NULL,
        TestSamples INT NOT NULL,
        Accuracy FLOAT NOT NULL,
        Precision FLOAT NOT NULL,
        Recall FLOAT NOT NULL,
        Specificity FLOAT NOT NULL,
        F1Score FLOAT NOT NULL,
        RocAuc FLOAT NOT NULL,
        TestLoss FLOAT NULL,
        TruePositive INT NOT NULL,
        TrueNegative INT NOT NULL,
        FalsePositive INT NOT NULL,
        FalseNegative INT NOT NULL,
        AverageInferenceTimeMs FLOAT NULL,
        EvaluatedAt DATETIME2 NOT NULL CONSTRAINT DF_ModelEvaluations_EvaluatedAt DEFAULT (SYSUTCDATETIME()),
        ModelVersion NVARCHAR(50) NOT NULL CONSTRAINT DF_ModelEvaluations_ModelVersion DEFAULT ('1.0'),
        ClassificationThreshold FLOAT NOT NULL CONSTRAINT DF_ModelEvaluations_Threshold DEFAULT (0.5),
        DatasetSeed INT NULL,
        SplitDescription NVARCHAR(500) NULL,
        ChartDirectory NVARCHAR(500) NULL,
        ConfigurationJson NVARCHAR(MAX) NULL,
        CONSTRAINT PK_ModelEvaluations PRIMARY KEY CLUSTERED (EvaluationID),
        CONSTRAINT FK_ModelEvaluations_AIModels FOREIGN KEY (ModelID) REFERENCES dbo.AIModels(ModelID)
    );
END;
GO

IF NOT EXISTS (
    SELECT 1 FROM sys.indexes
    WHERE name='IX_ModelEvaluations_Model_EvaluatedAt'
      AND object_id=OBJECT_ID('dbo.ModelEvaluations')
)
    CREATE INDEX IX_ModelEvaluations_Model_EvaluatedAt
        ON dbo.ModelEvaluations(ModelID, EvaluatedAt DESC);
GO
