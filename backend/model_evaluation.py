from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from security import get_current_user
from model_evaluation_repository import (
    load_evaluation_report,
    find_evaluation_metadata,
    get_evaluation_history,
    get_evaluation,
)

router = APIRouter(prefix="/api/model-evaluation", tags=["Model Evaluation"])
PROJECT_DIR = Path(__file__).resolve().parent.parent
CHART_ROOT = (PROJECT_DIR / "ai_training" / "outputs" / "model_evaluation_charts").resolve()

CHART_FILES = {
    "confusion": "confusion_matrix.png",
    "roc": "roc_curve.png",
    "pr": "precision_recall_curve.png",
    "metrics": "metrics_comparison.png",
    "training": "training_history.png",
    "distribution": "dataset_distribution.png",
}


def public_report(report: dict):
    if not report:
        return None
    split = report.get("split", {})
    return {
        "model_name": "MobileNetV2",
        "model_version": "1.0",
        "checkpoint": str(report["checkpoint"]).replace("\\", "/").rsplit("/", 1)[-1] if report.get("checkpoint") else None,
        "dataset_name": report.get("dataset_name"),
        "test_samples": report.get("test_samples"),
        "train_samples": split.get("actual_counts", {}).get("train", 19290),
        "validation_samples": split.get("actual_counts", {}).get("validation", 4133),
        "test_split_samples": split.get("actual_counts", {}).get("test", 4135),
        "input_size": [224, 224],
        "accuracy": report.get("accuracy"),
        "precision": report.get("precision"),
        "recall": report.get("recall"),
        "sensitivity": report.get("sensitivity"),
        "specificity": report.get("specificity"),
        "f1_score": report.get("f1_score"),
        "roc_auc": report.get("roc_auc"),
        "average_precision": report.get("average_precision"),
        "test_loss": report.get("test_loss"),
        "true_positive": report.get("true_positive"),
        "true_negative": report.get("true_negative"),
        "false_positive": report.get("false_positive"),
        "false_negative": report.get("false_negative"),
        "confusion_matrix": report.get("confusion_matrix"),
        "average_inference_time_ms": report.get("average_inference_time_ms"),
        "classification_threshold": report.get("classification_threshold"),
        "mapping": report.get("mapping"),
        "split": {key: value for key, value in split.items() if key != "sample_grid"},
        "limitations": report.get("limitations"),
        "chart_urls": {key: f"/api/model-evaluation/charts/{key}" for key in CHART_FILES},
    }


@router.get("/latest")
def latest_evaluation(current_user=Depends(get_current_user)):
    report = load_evaluation_report()
    if not report:
        raise HTTPException(status_code=404, detail="Chưa có báo cáo đánh giá mô hình")
    public = public_report(report)
    public.update(find_evaluation_metadata(report))
    return public


@router.get("/history")
def evaluation_history(limit: int = Query(20, ge=1, le=100), current_user=Depends(get_current_user)):
    items = get_evaluation_history(limit)
    for item in items:
        item.pop("chart_directory", None)
    return {"total": len(items), "items": items}


@router.get("/charts/{kind}")
def get_evaluation_chart(kind: str, current_user=Depends(get_current_user)):
    if kind not in CHART_FILES:
        raise HTTPException(status_code=404, detail="Loại biểu đồ không hợp lệ")
    path = CHART_ROOT / CHART_FILES[kind]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Biểu đồ chưa được tạo")
    resolved = path.resolve()
    if not resolved.is_relative_to(CHART_ROOT):
        raise HTTPException(status_code=403, detail="Đường dẫn biểu đồ không hợp lệ")
    return FileResponse(str(resolved), media_type="image/png", filename=CHART_FILES[kind])


@router.get("/{evaluation_id}")
def get_evaluation_api(evaluation_id: int, current_user=Depends(get_current_user)):
    item = get_evaluation(evaluation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Không tìm thấy lần đánh giá")
    item.pop("chart_directory", None)
    item.pop("configuration_json", None)
    return item


@router.get("/{evaluation_id}/charts")
def get_evaluation_charts_api(evaluation_id: int, current_user=Depends(get_current_user)):
    if not get_evaluation(evaluation_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy lần đánh giá")
    return {"evaluation_id": evaluation_id, "charts": {key: f"/api/model-evaluation/charts/{key}" for key in CHART_FILES}}
