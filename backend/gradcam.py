from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from security import require_user_or_admin
from db import get_mobilenetv2_model_id
from ai_inference import load_mobilenetv2_model
from gradcam_repository import get_owned_gradcam_record, insert_or_update_gradcam_result
from gradcam_service import generate_gradcam, GradCAMError, ALGORITHM_VERSION, TARGET_LAYER_NAME
from runtime_environment import upload_root


router = APIRouter(prefix="/api/gradcam", tags=["Grad-CAM"])
PROJECT_DIR = Path(__file__).resolve().parent.parent
UPLOAD_ROOT = upload_root().resolve()


def _resolve_relative(path_value: str, folder: str = "gradcam") -> Path:
    path = Path(path_value)
    if not path.is_absolute():
        path = PROJECT_DIR / path
    resolved = path.resolve()
    if resolved.parent != UPLOAD_ROOT / folder:
        raise HTTPException(status_code=403, detail="Đường dẫn Grad-CAM không hợp lệ")
    return resolved


def _owned_record(user_id: int, analysis_id: int):
    owned = get_owned_gradcam_record(user_id, analysis_id)
    if not owned:
        raise HTTPException(status_code=404, detail="Không tìm thấy lần phân tích hoặc bạn không có quyền truy cập")
    analysis = owned["analysis"]
    if analysis.get("Status") != "success":
        raise HTTPException(status_code=404, detail="Lần phân tích không khả dụng")
    return owned


@router.post("/{analysis_id}")
def create_gradcam(analysis_id: int, current_user=Depends(require_user_or_admin)):
    owned = _owned_record(current_user["UserID"], analysis_id)
    analysis = owned["analysis"]
    existing = owned["gradcam"]

    if existing:
        if existing["target_layer"] == TARGET_LAYER_NAME and existing["algorithm_version"] == ALGORITHM_VERSION:
            heatmap = _resolve_relative(existing["heatmap_path"])
            overlay = _resolve_relative(existing["overlay_path"])
            if heatmap.is_file() and overlay.is_file():
                return {
                    "analysis_id": analysis_id,
                    "gradcam_id": existing["gradcam_id"],
                    "created": True,
                    "target_class": existing["target_class"],
                    "target_layer": existing["target_layer"],
                    "algorithm_version": existing["algorithm_version"],
                    "processing_time_ms": existing["processing_time_ms"],
                    "model_name": analysis.get("ModelName") or "MobileNetV2",
                    "model_version": analysis.get("ModelVersion") or "1.0",
                    "prediction": analysis.get("Prediction"),
                    "confidence": analysis.get("Confidence"),
                    "parasitized_probability": analysis.get("ParasitizedProbability"),
                    "uninfected_probability": analysis.get("UninfectedProbability"),
                    "heatmap_url": f"/api/gradcam/{analysis_id}/image?kind=heatmap",
                    "overlay_url": f"/api/gradcam/{analysis_id}/image?kind=overlay",
                    "original_url": f"/api/history/{analysis_id}/image",
                    "reused": True,
                }

    image_path_value = analysis.get("ImagePath")
    if not image_path_value:
        raise HTTPException(status_code=404, detail="Ảnh gốc của lần phân tích không còn tồn tại")

    original_path = _resolve_relative(image_path_value, "analysis")
    if not original_path.is_file():
        raise HTTPException(status_code=404, detail="Ảnh gốc của lần phân tích không còn tồn tại")

    predicted_label = analysis.get("Prediction")
    if predicted_label not in {"Parasitized", "Uninfected"}:
        raise HTTPException(status_code=409, detail="Không xác định được lớp mục tiêu cho kết quả phân tích")

    generated = None
    persisted = False
    try:
        model = load_mobilenetv2_model()
        generated = generate_gradcam(original_path, model, predicted_label)
        model_id = get_mobilenetv2_model_id()
        insert_or_update_gradcam_result({
            "AnalysisID": analysis_id,
            "ModelID": model_id,
            "TargetClass": generated["target_class"],
            "TargetLayer": generated["target_layer"],
            "HeatmapPath": generated["heatmap_path"],
            "OverlayPath": generated["overlay_path"],
            "ProcessingTimeMs": generated["processing_time_ms"],
            "AlgorithmVersion": generated["algorithm_version"],
        })
        persisted = True
    except GradCAMError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except (FileNotFoundError, RuntimeError):
        raise HTTPException(status_code=503, detail="Dịch vụ Grad-CAM hiện không khả dụng.") from None
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể tạo và lưu kết quả Grad-CAM")
    finally:
        if generated and not persisted:
            for key in ("heatmap_path", "overlay_path"):
                _resolve_relative(generated[key]).unlink(missing_ok=True)

    return {
        "analysis_id": analysis_id,
        "created": True,
        "target_class": generated["target_class"],
        "target_layer": generated["target_layer"],
        "algorithm_version": generated["algorithm_version"],
        "processing_time_ms": generated["processing_time_ms"],
        "model_name": generated["model_name"],
        "model_version": analysis.get("ModelVersion") or "1.0",
        "prediction": analysis.get("Prediction"),
        "confidence": analysis.get("Confidence"),
        "parasitized_probability": analysis.get("ParasitizedProbability"),
        "uninfected_probability": analysis.get("UninfectedProbability"),
        "heatmap_url": f"/api/gradcam/{analysis_id}/image?kind=heatmap",
        "overlay_url": f"/api/gradcam/{analysis_id}/image?kind=overlay",
        "original_url": f"/api/history/{analysis_id}/image",
        "reused": False,
    }


@router.get("/{analysis_id}")
def get_gradcam_info(analysis_id: int, current_user=Depends(require_user_or_admin)):
    owned = _owned_record(current_user["UserID"], analysis_id)
    analysis = owned["analysis"]
    existing = owned["gradcam"]
    if not existing:
        return {"analysis_id": analysis_id, "created": False, "image_available": bool(analysis.get("ImagePath"))}

    heatmap = _resolve_relative(existing["heatmap_path"])
    overlay = _resolve_relative(existing["overlay_path"])
    if not heatmap.is_file() or not overlay.is_file():
        return {"analysis_id": analysis_id, "created": False, "image_available": bool(analysis.get("ImagePath")), "message": "Kết quả Grad-CAM không còn khả dụng"}

    return {
        "analysis_id": analysis_id,
        "gradcam_id": existing["gradcam_id"],
        "created": True,
        "target_class": existing["target_class"],
        "target_layer": existing["target_layer"],
        "algorithm_version": existing["algorithm_version"],
        "processing_time_ms": existing["processing_time_ms"],
        "model_name": analysis.get("ModelName") or "MobileNetV2",
        "model_version": analysis.get("ModelVersion") or "1.0",
        "prediction": analysis.get("Prediction"),
        "confidence": analysis.get("Confidence"),
        "parasitized_probability": analysis.get("ParasitizedProbability"),
        "uninfected_probability": analysis.get("UninfectedProbability"),
        "heatmap_url": f"/api/gradcam/{analysis_id}/image?kind=heatmap",
        "overlay_url": f"/api/gradcam/{analysis_id}/image?kind=overlay",
        "original_url": f"/api/history/{analysis_id}/image",
    }


@router.get("/{analysis_id}/image")
def get_gradcam_image(
    analysis_id: int,
    kind: str = Query("overlay", pattern="^(heatmap|overlay|original)$"),
    current_user=Depends(require_user_or_admin),
):
    owned = _owned_record(current_user["UserID"], analysis_id)
    analysis = owned["analysis"]

    if kind == "original":
        if not analysis.get("ImagePath"):
            raise HTTPException(404, "Anh goc khong con ton tai")
        original = _resolve_relative(analysis["ImagePath"], "analysis")
        if not original.is_file():
            raise HTTPException(status_code=404, detail="Ảnh gốc không còn tồn tại")
        return FileResponse(str(original))

    existing = owned["gradcam"]
    if not existing:
        raise HTTPException(status_code=404, detail="Grad-CAM chưa được tạo")
    path_value = existing["heatmap_path"] if kind == "heatmap" else existing["overlay_path"]
    path = _resolve_relative(path_value)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Ảnh Grad-CAM không còn tồn tại")
    filename = f"gradcam_{analysis_id}_{kind}.png"
    return FileResponse(str(path), filename=filename, media_type="image/png")
