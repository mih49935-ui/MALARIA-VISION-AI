from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import uuid

from fastapi import FastAPI, Depends, HTTPException, File, Form, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from auth import router as auth_router
from db import (
    test_db_connection,
    get_history,
    clear_history,
    get_statistics,
    get_detailed_statistics,
    insert_analysis,
    ensure_mobilenetv2_model,
    get_mobilenetv2_model_id,
    get_owned_patient,
    get_history_page,
    get_analysis_detail,
)
from security import get_current_user, require_admin
from ai_inference import (
    is_model_available,
    is_model_loaded,
    load_mobilenetv2_model,
    predict_blood_cell,
    ImageValidationError,
    MAX_IMAGE_BYTES,
)
from ai_chat import router as ai_chat_router
from patients import router as patients_router
from gradcam import router as gradcam_router
from model_evaluation import router as model_evaluation_router
from reports import router as reports_router
from statistics import router as statistics_router
from admin import router as admin_router
from audit_service import write_audit_log


# ==========================================
# 1. DUONG DAN PROJECT
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PROJECT_DIR = BASE_DIR.parent

FRONTEND_DIST = PROJECT_DIR / "frontend" / "dist"
ANALYSIS_UPLOAD_DIR = PROJECT_DIR / "backend" / "uploads" / "analysis"
ANALYSIS_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. KHOI DONG FASTAPI
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_mobilenetv2_model()

    print("===================================")
    print("MALARIA VISION AI")
    print("FastAPI + SQL Server + React")
    print("===================================")

    yield


app = FastAPI(
    title="MALARIA VISION AI",
    description="He thong AI ho tro phat hien ky sinh trung sot ret",
    version="1.0.0",
    lifespan=lifespan
)


# ==========================================
# 3. CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_credentials=True,
    allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS"],
    allow_headers=["Authorization","Content-Type","Accept"],
)


# ==========================================
# 4. DANG NHAP - DANG KY
# ==========================================

app.include_router(auth_router)
app.include_router(ai_chat_router)
app.include_router(patients_router)
app.include_router(gradcam_router)
app.include_router(model_evaluation_router)
app.include_router(reports_router)
app.include_router(statistics_router)
app.include_router(admin_router)


# ==========================================
# 5. KIEM TRA BACKEND
# ==========================================

@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "service": "MALARIA VISION AI"
    }


@app.get("/api/admin/status")
def admin_status(current_user=Depends(get_current_user)):
    require_admin(current_user)
    return {
        "status": "ok",
        "is_admin": True,
        "user_id": current_user["UserID"],
    }


# ==========================================
# 6. KIEM TRA SQL SERVER
# ==========================================

@app.get("/api/test-db")
def test_database():

    try:
        return test_db_connection()

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Khong the ket noi SQL Server"
        )


# ==========================================
# 7. LICH SU PHAN TICH
# ==========================================

@app.get("/api/history")
def get_history_api(
    search: str = Query("", max_length=200),
    gender: str = Query(""),
    prediction: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
    sort: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user=Depends(get_current_user),
):
    if prediction and prediction not in {"Parasitized", "Uninfected"}:
        raise HTTPException(status_code=400, detail="Kết quả AI không hợp lệ")
    if sort not in {"asc", "desc"}:
        raise HTTPException(status_code=400, detail="Kiểu sắp xếp không hợp lệ")

    def parse_bound(value: str, end: bool = False):
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            if end and "T" not in value:
                parsed = parsed + timedelta(days=1)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            raise HTTPException(status_code=400, detail="Khoảng thời gian không hợp lệ")

    start = parse_bound(date_from)
    end = parse_bound(date_to, end=True)
    if start and end and start >= end:
        raise HTTPException(status_code=400, detail="Khoảng thời gian không hợp lệ")

    result = get_history_page(
        current_user["UserID"], search.strip(), gender.strip(), prediction,
        start, end, sort, page, page_size,
    )

    history = []
    for record in result["items"]:
        created_at = record.get("AnalyzedAt")
        history.append({
            "id": str(record["AnalysisID"]),
            "analysis_id": record["AnalysisID"],
            "patient_code": record.get("PatientCode"),
            "patient_name": record.get("PatientName"),
            "patient_age": record.get("PatientAge"),
            "patient_gender": record.get("PatientGender"),
            "sample_date": record.get("SampleDate"),
            "filename": record.get("ImageName"),
            "prediction": record.get("Prediction"),
            "confidence": record.get("Confidence"),
            "parasitized_probability": record.get("ParasitizedProbability"),
            "uninfected_probability": record.get("UninfectedProbability"),
            "model_name": record.get("ModelName"),
            "model_version": record.get("ModelVersion"),
            "performed_by": record.get("AccountName") or record.get("AccountEmail"),
            "status": record.get("Status") or "success",
            "patient_id": record.get("PatientID"),
            "image_available": bool(record.get("ImagePath")),
            "created_at": created_at.isoformat() if isinstance(created_at, datetime) else None,
        })

    return {
        "total": result["total"], "parasitized": result["parasitized"], "uninfected": result["uninfected"],
        "page": result["page"], "page_size": result["page_size"], "pages": result["pages"],
        "history": history,
    }


@app.delete("/api/history")
def clear_history_api(current_user=Depends(get_current_user)):
    deleted = clear_history(current_user["UserID"])
    return {"deleted": deleted, "message": "Da xoa lich su phan tich"}


@app.get("/api/history/{analysis_id}")
def get_history_detail_api(analysis_id: int, current_user=Depends(get_current_user)):
    record = get_analysis_detail(current_user["UserID"], analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy lần phân tích")
    created_at = record.get("AnalyzedAt")
    return {
        "analysis_id": record["AnalysisID"], "patient_id": record.get("PatientID"),
        "patient_code": record.get("PatientCode"), "patient_name": record.get("LinkedPatientName") or record.get("PatientName"),
        "patient_age": record.get("PatientAge"), "patient_gender": record.get("PatientGender"),
        "patient_phone": record.get("Phone"), "patient_address": record.get("Address"),
        "date_of_birth": record.get("DateOfBirth").isoformat() if record.get("DateOfBirth") else None,
        "sample_date": record.get("SampleDate"), "filename": record.get("ImageName"),
        "prediction": record.get("Prediction"), "confidence": record.get("Confidence"),
        "parasitized_probability": record.get("ParasitizedProbability"), "uninfected_probability": record.get("UninfectedProbability"),
        "model_name": record.get("ModelName") or "MobileNetV2", "model_version": record.get("ModelVersion") or "1.0",
        "performed_by": record.get("AccountName") or record.get("AccountEmail"),
        "image_available": bool(record.get("ImagePath")),
        "created_at": created_at.isoformat() if isinstance(created_at, datetime) else None,
    }


@app.get("/api/history/{analysis_id}/image")
def get_history_image_api(analysis_id: int, current_user=Depends(get_current_user)):
    record = get_analysis_detail(current_user["UserID"], analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy lần phân tích")
    image_path = record.get("ImagePath")
    if not image_path:
        raise HTTPException(status_code=404, detail="Ảnh phân tích cũ không còn lưu")
    path = Path(image_path)
    if not path.is_absolute():
        path = PROJECT_DIR / path
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy file ảnh phân tích")
    resolved = path.resolve()
    upload_root = (PROJECT_DIR / "backend" / "uploads" / "analysis").resolve()
    if not resolved.is_relative_to(upload_root):
        raise HTTPException(status_code=403, detail="Đường dẫn ảnh không hợp lệ")
    return FileResponse(str(resolved), filename=record.get("ImageName") or resolved.name)


# ==========================================
# 8. THONG KE
# ==========================================

@app.get("/api/statistics")
def statistics(current_user=Depends(get_current_user)):
    return get_statistics(current_user["UserID"])


@app.get("/api/statistics/detailed")
def detailed_statistics(
    range_filter: str = Query("all", alias="range"),
    current_user=Depends(get_current_user),
):
    if range_filter not in {"today", "7d", "30d", "all"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")

    vn_tz = timezone(timedelta(hours=7))
    now_vn = datetime.now(vn_tz)
    today_vn = now_vn.replace(hour=0, minute=0, second=0, microsecond=0)

    start_utc = None
    if range_filter == "today":
        start_utc = today_vn.astimezone(timezone.utc)
    elif range_filter == "7d":
        start_utc = (today_vn - timedelta(days=6)).astimezone(timezone.utc)
    elif range_filter == "30d":
        start_utc = (today_vn - timedelta(days=29)).astimezone(timezone.utc)

    records = get_detailed_statistics(current_user["UserID"], start_utc)
    filtered = []
    for prediction, created_at in records:
        if created_at is None:
            continue
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        filtered.append((prediction, created_at.astimezone(vn_tz)))

    total = len(filtered)
    parasitized = sum(1 for prediction, _ in filtered if prediction == "Parasitized")
    uninfected = sum(1 for prediction, _ in filtered if prediction == "Uninfected")
    parasitized_rate = round(parasitized * 100 / total, 2) if total else 0.0
    uninfected_rate = round(uninfected * 100 / total, 2) if total else 0.0

    today_count = sum(1 for _, created_vn in filtered if created_vn.date() == today_vn.date())
    month_start = today_vn.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_count = sum(
        1 for _, created_vn in filtered
        if created_vn.year == month_start.year and created_vn.month == month_start.month
    )

    day_count = 1 if range_filter == "today" else 7 if range_filter == "7d" else 30
    day_start = today_vn if range_filter == "today" else today_vn - timedelta(days=day_count - 1)

    daily = []
    for offset in range(day_count):
        day = (day_start + timedelta(days=offset)).replace(hour=0, minute=0, second=0, microsecond=0)
        count = sum(1 for _, created_vn in filtered if created_vn.date() == day.date())
        daily.append({"date": day.strftime("%Y-%m-%d"), "label": day.strftime("%d/%m"), "count": count})

    monthly = []
    for offset in range(11, -1, -1):
        year = month_start.year
        month = month_start.month - offset
        while month <= 0:
            month += 12
            year -= 1
        month_date = datetime(year, month, 1, tzinfo=vn_tz)
        count = sum(
            1 for _, created_vn in filtered
            if created_vn.year == month_date.year and created_vn.month == month_date.month
        )
        monthly.append({"month": month_date.strftime("%Y-%m"), "label": month_date.strftime("%m/%Y"), "count": count})

    return {
        "range": range_filter,
        "total": total,
        "parasitized": parasitized,
        "uninfected": uninfected,
        "parasitized_rate": parasitized_rate,
        "uninfected_rate": uninfected_rate,
        "today_count": today_count,
        "month_count": month_count,
        "daily": daily,
        "monthly": monthly,
    }


# ==========================================
# 9. TRANG THAI MO HINH AI
# ==========================================

@app.get("/api/ai/status")
def ai_status():

    available = is_model_available()
    loaded = is_model_loaded()

    return {
        "status": "ready" if loaded else ("checkpoint_available" if available else "not_ready"),
        "checkpoint_available": available,
        "model_loaded": loaded,
        "model_name": "MobileNetV2",
        "message": (
            "Checkpoint MobileNetV2 san sang"
            if available
            else "Khong tim thay checkpoint MobileNetV2"
        ),
        "model_cache": is_model_loaded()
    }


@app.get("/api/ai/model-info")
def model_info(current_user=Depends(get_current_user)):
    report_path = PROJECT_DIR / "ai_training" / "outputs" / "mobilenetv2_test_report.json"
    checkpoint_path = PROJECT_DIR / "ai_training" / "models" / "malaria_mobilenetv2.keras"
    if not report_path.is_file():
        raise HTTPException(status_code=404, detail="Không tìm thấy báo cáo đánh giá MobileNetV2")
    with report_path.open("r", encoding="utf-8") as report_file:
        report = json.load(report_file)
    split = report.get("split", {})

    inference_ready = False
    inference_error = None
    if checkpoint_path.is_file():
        try:
            load_mobilenetv2_model()
            inference_ready = is_model_loaded()
        except Exception as exc:
            inference_error = str(exc)

    return {
        "model_name": "MobileNetV2",
        "version": "1.0",
        "checkpoint_available": checkpoint_path.is_file(),
        "model_loaded": is_model_loaded(),
        "inference_ready": inference_ready,
        "inference_error": inference_error,
        "image_size": [224, 224],
        "threshold": report.get("label_semantics", {}).get("threshold", 0.5),
        "accuracy": report.get("test_accuracy"),
        "precision": report.get("parasitized_precision"),
        "recall": report.get("parasitized_recall"),
        "f1_score": report.get("parasitized_f1"),
        "dataset_total": split.get("dataset_total"),
        "train_images": split.get("train_images"),
        "validation_images": split.get("validation_images"),
        "test_images": split.get("test_images"),
        "confusion_matrix": report.get("confusion_matrix", {}).get("matrix"),
        "confusion_labels": report.get("confusion_matrix", {}).get("labels", ["Parasitized", "Uninfected"]),
    }


@app.post("/api/ai/predict")
def predict_ai_file(
    file: UploadFile = File(...),
    patient_code: str = Form(""),
    patient_name: str = Form(""),
    patient_age: int | None = Form(None),
    patient_gender: str = Form(""),
    sample_date: str = Form(""),
    patient_id: int | None = Form(None),
    current_user=Depends(get_current_user),
):
    patient_code = patient_code.strip()
    patient_name = patient_name.strip()
    patient_gender = patient_gender.strip()
    sample_date = sample_date.strip()

    if not patient_code:
        raise HTTPException(status_code=400, detail="Vui lòng nhập mã bệnh nhân")
    if not patient_name:
        raise HTTPException(status_code=400, detail="Vui lòng nhập họ tên bệnh nhân")
    if patient_age is None:
        raise HTTPException(status_code=400, detail="Vui lòng nhập tuổi bệnh nhân")
    if patient_age < 0 or patient_age > 150:
        raise HTTPException(status_code=400, detail="Tuổi bệnh nhân không hợp lệ")

    try:
        content = file.file.read(MAX_IMAGE_BYTES + 1)

        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=413,
                detail="Dung lượng ảnh vượt quá 10 MB",
            )

        result = predict_blood_cell(
            content=content,
            content_type=file.content_type,
            filename=file.filename,
        )

        stored_extension = Path(file.filename or "").suffix.lower() or ".png"
        stored_filename = f"{uuid.uuid4().hex}{stored_extension}"
        stored_path = ANALYSIS_UPLOAD_DIR / stored_filename
        stored_path.write_bytes(content)

        created_at = datetime.now(timezone.utc)
        record = {
            "UserID": current_user["UserID"],
            "ModelID": get_mobilenetv2_model_id(),
            "AccountName": current_user.get("FullName"),
            "AccountEmail": current_user.get("Email"),
            "PatientCode": patient_code,
            "PatientName": patient_name,
            "PatientAge": patient_age,
            "PatientGender": patient_gender,
            "SampleDate": sample_date,
            "ImageName": file.filename,
            "ImagePath": str(stored_path),
            "Prediction": result["predicted_label"],
            "Confidence": max(result["parasitized_probability"], result["uninfected_probability"]),
            "ParasitizedProbability": result["parasitized_probability"],
            "UninfectedProbability": result["uninfected_probability"],
            "ModelName": result["model_name"],
            "PatientID": patient_id,
            "AnalyzedAt": created_at,
        }

        if patient_id is not None:
            patient = get_owned_patient(current_user["UserID"], patient_id)
            if not patient:
                raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
            if not bool(patient.get("IsActive", True)):
                raise HTTPException(status_code=400, detail="Hồ sơ bệnh nhân đã được lưu trữ")

            record["PatientID"] = patient_id

        analysis_id = insert_analysis(record)
        result["history_id"] = str(analysis_id)
        result["saved_to_history"] = True

        write_audit_log(current_user["UserID"], "AI_PREDICT", "AIAnalysis", f"Phân tích AI đã lưu kết quả #{analysis_id}", "Success")

        return result

    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except (FileNotFoundError, RuntimeError) as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Không thể lưu kết quả phân tích vào SQL Server",
        )


# ==========================================
# 10. PHAN TICH AI (API CU - GIU NGUYEN)
# ==========================================

@app.post("/api/predict")
def predict(
    current_user=Depends(get_current_user)
):

    raise HTTPException(
        status_code=503,
        detail="API cu nay khong nhan file. Hay dung POST /api/ai/predict"
    )


# ==========================================
# 11. HIEN THI GIAO DIEN REACT
# ==========================================

if FRONTEND_DIST.exists() and (
    FRONTEND_DIST / "index.html"
).exists():

    print("Da tim thay giao dien React!")

    # Phuc vu CSS, JS, hinh anh
    assets_dir = FRONTEND_DIST / "assets"

    if assets_dir.exists():
        app.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="assets"
        )

    # Trang chu React
    @app.get("/", include_in_schema=False)
    def react_home():

        return FileResponse(
            str(FRONTEND_DIST / "index.html")
        )

    # Cac trang React khac
    @app.get("/{full_path:path}", include_in_schema=False)
    def react_pages(full_path: str):

        # Khong ghi de API
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(
                status_code=404,
                detail="API khong ton tai"
            )

        requested_file = (
            FRONTEND_DIST / full_path
        ).resolve()

        # Phuc vu file tinh nam trong dist
        if (
            requested_file.is_file()
            and requested_file.is_relative_to(
                FRONTEND_DIST.resolve()
            )
        ):
            return FileResponse(str(requested_file))

        # React Router
        return FileResponse(
            str(FRONTEND_DIST / "index.html")
        )

else:

    print("CHUA TIM THAY FRONTEND DIST!")

    @app.get("/", include_in_schema=False)
    def frontend_not_built():

        return {
            "error": "Frontend chua duoc build",
            "instruction": "Chay npm run build trong frontend"
        }


@app.middleware("http")
async def security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data: blob:; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' http://127.0.0.1:8000 http://localhost:8000"
    if response.status_code == 401:
        write_audit_log(None, "UNAUTHORIZED_ACCESS", "Security", f"Từ chối truy cập API: {request.url.path}", "Failure")
    elif response.status_code == 403:
        write_audit_log(None, "ACCESS_FORBIDDEN", "Security", f"Từ chối truy cập API do thiếu quyền: {request.url.path}", "Failure")
    return response