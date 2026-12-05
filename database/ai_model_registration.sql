USE [MalariaAI_DB];
GO

/*
  Registers the existing evaluated MobileNetV2 checkpoint.
  Uses no training data and creates no synthetic metrics.
*/

IF NOT EXISTS (
    SELECT 1
    FROM sys.indexes
    WHERE object_id = OBJECT_ID('dbo.AIModels')
      AND name = 'UX_AIModels_Name_Version_Path'
)
BEGIN
    CREATE UNIQUE INDEX UX_AIModels_Name_Version_Path
        ON dbo.AIModels(ModelName, Version, ModelPath);
END;
GO

MERGE dbo.AIModels AS target
USING (
    SELECT
        CAST(N'MobileNetV2' AS nvarchar(100)) AS ModelName,
        CAST(N'1.0' AS nvarchar(30)) AS Version,
        CAST(N'C:\Users\ASUS\MALARIA_AI\ai_training\models\malaria_mobilenetv2.keras' AS nvarchar(500)) AS ModelPath,
        CAST(0.927207 AS float) AS Accuracy,
        CAST(0.953854 AS float) AS PrecisionScore,
        CAST(0.895177 AS float) AS RecallScore,
        CAST(0.923585 AS float) AS F1Score
) AS source
ON target.ModelName = source.ModelName
   AND target.Version = source.Version
   AND target.ModelPath = source.ModelPath
WHEN MATCHED THEN
    UPDATE SET
        Accuracy = source.Accuracy,
        PrecisionScore = source.PrecisionScore,
        RecallScore = source.RecallScore,
        F1Score = source.F1Score
WHEN NOT MATCHED THEN
    INSERT (ModelName, Version, ModelPath, Accuracy, PrecisionScore, RecallScore, F1Score, CreatedAt)
    VALUES (source.ModelName, source.Version, source.ModelPath,
            source.Accuracy, source.PrecisionScore, source.RecallScore,
            source.F1Score, SYSUTCDATETIME());
GO

DECLARE @ModelID int;
SELECT @ModelID = ModelID
FROM dbo.AIModels
WHERE ModelName = N'MobileNetV2'
  AND Version = N'1.0'
  AND ModelPath = N'C:\Users\ASUS\MALARIA_AI\ai_training\models\malaria_mobilenetv2.keras';

IF @ModelID IS NOT NULL
BEGIN
    UPDATE ah
    SET ah.ModelID = @ModelID
    FROM dbo.AnalysisHistory ah
    WHERE ah.ModelID IS NULL
      AND ah.Status = 'success'
      AND ah.ModelName = N'MobileNetV2';
END;
GO
