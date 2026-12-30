import json
from pathlib import Path

from db import CHECKPOINT_PATH, get_connection, get_mobilenetv2_model_id

PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_PATH = PROJECT_DIR / "ai_training" / "outputs" / "mobilenetv2_deep_evaluation.json"


def load_evaluation_report():
    if not REPORT_PATH.is_file():
        return None
    return json.loads(REPORT_PATH.read_text(encoding="utf-8"))


def find_evaluation_metadata(report: dict):
    # Match the registration key without triggering lazy model registration.
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT e."EvaluationID",e."EvaluatedAt" FROM dbo."ModelEvaluations" e '
            'JOIN dbo."AIModels" m ON m."ModelID"=e."ModelID" '
            'WHERE m."ModelName"=? AND m."Version"=? AND m."ModelPath"=? '
            'AND e."DatasetName"=? AND e."TestSamples"=? AND e."Accuracy"=? AND e."RocAuc"=? '
            'ORDER BY e."EvaluatedAt" DESC,e."EvaluationID" DESC LIMIT 1',
            ("MobileNetV2", "1.0", str(CHECKPOINT_PATH), report["dataset_name"],
             report["test_samples"], report["accuracy"], report["roc_auc"]),
        )
        row = cursor.fetchone()
    return {"evaluation_id": row[0] if row else None, "evaluated_at": row[1] if row else None}


def insert_evaluation(report: dict):
    model_id = get_mobilenetv2_model_id()
    split = report.get("split", {})
    chart_paths = report.get("chart_paths", {})
    config = json.dumps({
        "seed": split.get("seed"),
        "threshold": report.get("classification_threshold"),
        "preprocessing": split.get("preprocessing"),
        "normalization": split.get("normalization"),
        "chart_paths": chart_paths,
    }, ensure_ascii=False)

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "EvaluationID" FROM dbo."ModelEvaluations" '
            'WHERE "ModelID"=? AND "DatasetName"=? AND "TestSamples"=? '
            'AND "Accuracy"=? AND "RocAuc"=? FOR UPDATE',
            (model_id, report["dataset_name"], report["test_samples"], report["accuracy"], report["roc_auc"]),
        )
        existing = cursor.fetchone()
        if existing:
            return existing[0]

        cursor.execute(
            'INSERT INTO dbo."ModelEvaluations" '
            '("ModelID","DatasetName","TestSamples","Accuracy","Precision","Recall","Specificity","F1Score","RocAuc","TestLoss",'
            '"TruePositive","TrueNegative","FalsePositive","FalseNegative","AverageInferenceTimeMs","EvaluatedAt",'
            '"ModelVersion","ClassificationThreshold","DatasetSeed","SplitDescription","ChartDirectory","ConfigurationJson") '
            'VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),?,?,?,?,?,?) '
            'RETURNING "EvaluationID"',
            (
                model_id, report["dataset_name"], report["test_samples"], report["accuracy"], report["precision"],
                report["recall"], report["specificity"], report["f1_score"], report["roc_auc"], report["test_loss"],
                report["true_positive"], report["true_negative"], report["false_positive"], report["false_negative"],
                report["average_inference_time_ms"], "1.0", report["classification_threshold"], split.get("seed"),
                "image-level randomized split; train=19290, validation=4133, test=4135",
                str(PROJECT_DIR / "ai_training" / "outputs" / "model_evaluation_charts"), config,
            ),
        )
        evaluation_id = cursor.fetchone()[0]
        connection.commit()
    return evaluation_id


def get_evaluation_history(limit=20):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "EvaluationID","ModelID","DatasetName","TestSamples","Accuracy","Precision","Recall","Specificity",'
            '"F1Score","RocAuc","TestLoss","TruePositive","TrueNegative","FalsePositive","FalseNegative",'
            '"AverageInferenceTimeMs","EvaluatedAt","ModelVersion","ClassificationThreshold","DatasetSeed","SplitDescription","ChartDirectory" '
            'FROM dbo."ModelEvaluations" ORDER BY "EvaluatedAt" DESC LIMIT ?',
            (limit,),
        )
        rows = cursor.fetchall()
    keys = ["evaluation_id","model_id","dataset_name","test_samples","accuracy","precision","recall","specificity","f1_score","roc_auc","test_loss","true_positive","true_negative","false_positive","false_negative","average_inference_time_ms","evaluated_at","model_version","classification_threshold","dataset_seed","split_description","chart_directory"]
    return [dict(zip(keys, row)) for row in rows]


def get_evaluation(evaluation_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "EvaluationID","ModelID","DatasetName","TestSamples","Accuracy","Precision","Recall","Specificity",'
            '"F1Score","RocAuc","TestLoss","TruePositive","TrueNegative","FalsePositive","FalseNegative",'
            '"AverageInferenceTimeMs","EvaluatedAt","ModelVersion","ClassificationThreshold","DatasetSeed","SplitDescription","ChartDirectory","ConfigurationJson" '
            'FROM dbo."ModelEvaluations" WHERE "EvaluationID"=?',
            (evaluation_id,),
        )
        row = cursor.fetchone()
    if not row:
        return None
    keys = ["evaluation_id","model_id","dataset_name","test_samples","accuracy","precision","recall","specificity","f1_score","roc_auc","test_loss","true_positive","true_negative","false_positive","false_negative","average_inference_time_ms","evaluated_at","model_version","classification_threshold","dataset_seed","split_description","chart_directory","configuration_json"]
    item = dict(zip(keys, row))
    item["evaluated_at"] = item["evaluated_at"].isoformat() if hasattr(item["evaluated_at"], "isoformat") else item["evaluated_at"]
    return item
