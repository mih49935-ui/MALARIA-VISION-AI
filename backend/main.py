from contextlib import asynccontextmanager
from collections import Counter
from analysis_assessment import assess_analysis
from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import uuid

from fastapi import FastAPI, Depends, HTTPException, File, Request, UploadFile, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
import runtime_environment
from db import HOSTED
from rate_limits import RollingLimit
from request_limits import RequestBodyLimit
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from auth import router as auth_router
from password_reset import router as password_reset_router
from db import (
    test_db_connection,
    clear_history,
    get_statistics,
    get_detailed_statistics,
    insert_analysis,
    get_mobilenetv2_model_id,
    get_history_page,
    get_analysis_detail,
)
from security import get_current_user, require_user_or_admin
from ai_inference import (
    store_private_image,
    is_model_available,
    is_model_loaded,
    predict_blood_cell,
    ImageValidationError,
    MAX_IMAGE_BYTES,
)
from ai_chat import router as ai_chat_router
from gradcam import router as gradcam_router
from model_evaluation import router as model_evaluation_router
from reports import router as reports_router
from statistics import router as statistics_router
from admin import router as admin_router
from admin_operations import router as admin_operations_router
from admin_doctors import router as admin_doctors_router
from doctor import router as doctor_router
from professional_reviews import router as professional_reviews_router
from messaging import doctor_router as doctor_messaging_router, user_router as user_messaging_router
from user_portal import router as user_portal_router
from audit_service import write_audit_log
from notification_service import record_system_error
from notifications import admin_router as admin_notifications_router, doctor_router as doctor_notifications_router, user_router as user_notifications_router


# ==========================================
# 1. DUONG DAN PROJECT
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

PROJECT_DIR = BASE_DIR.parent

FRONTEND_DIST = PROJECT_DIR / "frontend" / "dist"
ANALYSIS_UPLOAD_DIR = runtime_environment.upload_root() / "analysis"
ANALYSIS_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. KHOI DONG FASTAPI
# ==========================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    print("===================================")
    print("MALARIA VISION AI")
    print("FastAPI + SQL Server + React")
    print("===================================")

    yield


app = FastAPI(
    title="MALARIA VISION AI",
    description="He thong AI ho tro phat hien ky sinh trung sot ret",
    version="1.0.0",
    lifespan=lifespan,
    openapi_url=None if HOSTED else "/openapi.json",
)


# ==========================================
# 3. CORS
# ==========================================

app.add_middleware(RequestBodyLimit, upload_limit=MAX_IMAGE_BYTES + 1024 * 1024)


# ==========================================
# 4. DANG NHAP - DANG KY
# ==========================================

app.include_router(auth_router)
app.include_router(password_reset_router)
app.include_router(ai_chat_router)
app.include_router(gradcam_router)
app.include_router(model_evaluation_router)
app.include_router(reports_router)
app.include_router(statistics_router)
app.include_router(admin_router)
app.include_router(admin_operations_router)
app.include_router(admin_doctors_router)
app.include_router(doctor_router)
app.include_router(user_portal_router)
app.include_router(professional_reviews_router)
app.include_router(doctor_messaging_router)
app.include_router(user_messaging_router)
app.include_router(admin_notifications_router)
app.include_router(doctor_notifications_router)
app.include_router(user_notifications_router)


@app.exception_handler(RequestValidationError)
async def validation_response(request, exc):
    details = []
    for error in exc.errors():
        location = error["loc"]
        if error["type"] in {"extra_forbidden", "invalid_key"}:
            location = location[:1]
        details.append({"loc": location, "msg": error["msg"], "type": error["type"]})
    return JSONResponse(status_code=422, content={"detail": details})


# ==========================================
# 5. KIEM TRA BACKEND
# ==========================================

@app.get("/api/health")
def health():

    return {
        "status": "ok",
        "service": "MALARIA VISION AI",
        "demo_mode": runtime_environment.DEMO_MODE,
    }


# ==========================================
# 6. KIEM TRA SQL SERVER
# ==========================================

@app.get("/api/test-db")
def test_database(current_user=Depends(get_current_user)):

    try:
        test_db_connection()
        return {"status": "success", "database": "PostgreSQL"}

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="Khong the ket noi PostgreSQL"
        )


# ==========================================
# 7. LICH SU PHAN TICH
# ==========================================

@app.get("/api/history")
def get_history_api(
    search: str = Query("", max_length=200),
    prediction: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
    sort: str = Query("desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user=Depends(require_user_or_admin),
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
        current_user["UserID"], search.strip(), prediction,
        start, end, sort, page, page_size,
    )

    history = []
    for record in result["items"]:
        created_at = record.get("AnalyzedAt")
        history.append({
            "id": str(record["AnalysisID"]),
            "analysis_id": record["AnalysisID"],
            "filename": record.get("ImageName"),
            "prediction": record.get("Prediction"),
            "confidence": record.get("Confidence"),
            "parasitized_probability": record.get("ParasitizedProbability"),
            "uninfected_probability": record.get("UninfectedProbability"),
            "model_name": record.get("ModelName"),
            "model_version": record.get("ModelVersion"),
            "performed_by": record.get("AccountName") or record.get("AccountEmail"),
            "status": record.get("Status") or "success",
            "image_available": bool(record.get("ImagePath")),
            "created_at": created_at.isoformat() if isinstance(created_at, datetime) else None,
        })

    return {
        "total": result["total"], "parasitized": result["parasitized"], "uninfected": result["uninfected"],
        "page": result["page"], "page_size": result["page_size"], "pages": result["pages"],
        "history": history,
    }


@app.delete("/api/history")
def clear_history_api(current_user=Depends(require_user_or_admin)):
    deleted = clear_history(current_user["UserID"])
    return {"deleted": deleted, "message": "Da xoa lich su phan tich"}


@app.get("/api/history/{analysis_id}")
def get_history_detail_api(analysis_id: int, current_user=Depends(require_user_or_admin)):
    record = get_analysis_detail(current_user["UserID"], analysis_id)
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy lần phân tích")
    created_at = record.get("AnalyzedAt")
    return {
        "analysis_id": record["AnalysisID"],
        "filename": record.get("ImageName"),
        "prediction": record.get("Prediction"), "confidence": record.get("Confidence"),
        "assessment": assess_analysis(record.get("Prediction"), record.get("Confidence"), record.get("ModelName")),
        "parasitized_probability": record.get("ParasitizedProbability"), "uninfected_probability": record.get("UninfectedProbability"),
        "model_name": record.get("ModelName") or "MobileNetV2", "model_version": record.get("ModelVersion") or "1.0",
        "performed_by": record.get("AccountName") or record.get("AccountEmail"),
        "image_available": bool(record.get("ImagePath")),
        "created_at": created_at.isoformat() if isinstance(created_at, datetime) else None,
    }


@app.get("/api/history/{analysis_id}/image")
def get_history_image_api(analysis_id: int, current_user=Depends(require_user_or_admin)):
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
    upload_root = ANALYSIS_UPLOAD_DIR.resolve()
    if not resolved.is_relative_to(upload_root):
        raise HTTPException(status_code=403, detail="Đường dẫn ảnh không hợp lệ")
    return FileResponse(str(resolved))


# ==========================================
# 8. THONG KE
# ==========================================

@app.get("/api/statistics")
def statistics(current_user=Depends(require_user_or_admin)):
    return get_statistics(current_user["UserID"])


@app.get("/api/statistics/detailed")
def detailed_statistics(
    range_filter: str = Query("all", alias="range"),
    current_user=Depends(require_user_or_admin),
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
    by_prediction = Counter()
    by_day = Counter()
    by_month = Counter()
    for local_day, prediction, count in records:
        by_prediction[prediction] += count
        by_day[local_day] += count
        by_month[local_day.year, local_day.month] += count

    total = sum(by_prediction.values())
    parasitized = by_prediction["Parasitized"]
    uninfected = by_prediction["Uninfected"]
    parasitized_rate = round(parasitized * 100 / total, 2) if total else 0.0
    uninfected_rate = round(uninfected * 100 / total, 2) if total else 0.0

    today_count = by_day[today_vn.date()]
    month_start = today_vn.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    month_count = by_month[month_start.year, month_start.month]

    day_count = 1 if range_filter == "today" else 7 if range_filter == "7d" else 30
    day_start = today_vn if range_filter == "today" else today_vn - timedelta(days=day_count - 1)

    daily = []
    for offset in range(day_count):
        day = (day_start + timedelta(days=offset)).replace(hour=0, minute=0, second=0, microsecond=0)
        count = by_day[day.date()]
        daily.append({"date": day.strftime("%Y-%m-%d"), "label": day.strftime("%d/%m"), "count": count})

    monthly = []
    for offset in range(11, -1, -1):
        year = month_start.year
        month = month_start.month - offset
        while month <= 0:
            month += 12
            year -= 1
        month_date = datetime(year, month, 1, tzinfo=vn_tz)
        count = by_month[year, month]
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
def ai_status(current_user=Depends(get_current_user)):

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

    checkpoint_available = checkpoint_path.is_file()
    model_loaded = is_model_loaded()

    return {
        "model_name": "MobileNetV2",
        "version": "1.0",
        "checkpoint_available": checkpoint_available,
        "model_loaded": model_loaded,
        "inference_ready": checkpoint_available and model_loaded,
        "inference_error": None,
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


prediction_limit = RollingLimit(15, 60)


@app.post("/api/ai/predict")
async def predict_ai_file(
    request: Request,
    file: UploadFile = File(...),
    current_user=Depends(require_user_or_admin),
):
    prediction_limit.require(current_user["UserID"])
    form = await request.form()
    if set(form.keys()) - {"file"}:
        raise HTTPException(status_code=422, detail="API chỉ nhận tệp ảnh; metadata hồ sơ không còn được hỗ trợ")
    stored_path = None
    persisted = False
    try:
        content = file.file.read(MAX_IMAGE_BYTES + 1)
        if len(content) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=413, detail="Dung lượng ảnh vượt quá 10 MB")

        result = predict_blood_cell(content=content, content_type=file.content_type, filename=file.filename)
        target = ANALYSIS_UPLOAD_DIR / f"{uuid.uuid4().hex}.png"
        store_private_image(content, target)
        stored_path = target
        source_name = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1]
        source_name = "".join(character for character in source_name if character.isprintable())[:200]
        created_at = datetime.now(timezone.utc)
        record = {
            "UserID": current_user["UserID"],
            "ModelID": get_mobilenetv2_model_id(),
            "AccountName": current_user.get("FullName"),
            "AccountEmail": current_user.get("Email"),
            "ImageName": target.name if HOSTED else source_name or target.name,
            "ImagePath": str(stored_path),
            "Prediction": result["predicted_label"],
            "Confidence": max(result["parasitized_probability"], result["uninfected_probability"]),
            "ParasitizedProbability": result["parasitized_probability"],
            "UninfectedProbability": result["uninfected_probability"],
            "ModelName": result["model_name"],
            "AnalyzedAt": created_at,
        }
        analysis_id = insert_analysis(record)
        persisted = True
        result["history_id"] = str(analysis_id)
        result["saved_to_history"] = True
        result["confidence"] = record["Confidence"]
        result["assessment"] = assess_analysis(record["Prediction"], record["Confidence"], record["ModelName"])
        write_audit_log(current_user["UserID"], "AI_PREDICT", "AIAnalysis", f"Phân tích AI đã lưu kết quả #{analysis_id}", "Success")
        return result
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except HTTPException:
        raise
    except (FileNotFoundError, RuntimeError):
        raise HTTPException(status_code=503, detail="Mô hình phân tích hiện không khả dụng.") from None
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể lưu kết quả phân tích vào SQL Server")
    finally:
        if stored_path is not None and not persisted:
            stored_path.unlink(missing_ok=True)

# ==========================================
# 10. PHAN TICH AI (API CU - GIU NGUYEN)
# ==========================================

@app.post("/api/predict")
def predict(
    current_user=Depends(require_user_or_admin)
):

    raise HTTPException(
        status_code=503,
        detail="API cu nay khong nhan file. Hay dung POST /api/ai/predict"
    )


# ==========================================
# 11. HIEN THI GIAO DIEN REACT
# ==========================================

if not runtime_environment.DEMO_MODE and FRONTEND_DIST.exists() and (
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
        first_segment = full_path.split("/", 1)[0].lower()
        if first_segment in {"api", "uploads", ".demo"} or full_path.lower().startswith("backend/uploads/"):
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

        if runtime_environment.DEMO_MODE:
            return {"frontend": "http://127.0.0.1:5174", "demo_mode": True}
        return {
            "error": "Frontend chua duoc build",
            "instruction": "Chay npm run build trong frontend"
        }


@app.middleware("http")
async def security_headers(request, call_next):
    if HOSTED and request.url.scheme != "https" and request.url.path != "/api/health":
        return JSONResponse(status_code=400, content={"detail": "HTTPS required"})
    try:
        response = await call_next(request)
    except Exception:
        if not request.url.path.startswith("/api/"):
            raise
        response = JSONResponse(status_code=500, content={"detail": "Loi may chu."})
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "private, no-store"
    response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data: blob:; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' http://127.0.0.1:8000 http://localhost:8000; object-src 'none'; frame-ancestors 'none'; frame-src 'self' blob:; base-uri 'self'; form-action 'self'"
    if HOSTED:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
        response.headers["Content-Security-Policy"] = response.headers["Content-Security-Policy"].replace(
            " http://127.0.0.1:8000 http://localhost:8000", ""
        )
    if response.status_code == 401:
        await run_in_threadpool(write_audit_log, None, "UNAUTHORIZED_ACCESS", "Security", None, "Failure")
    elif response.status_code == 403:
        await run_in_threadpool(write_audit_log, None, "ACCESS_FORBIDDEN", "Security", None, "Failure")
    elif response.status_code >= 500 and request.url.path.startswith("/api/"):
        await run_in_threadpool(record_system_error)
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if HOSTED else ["http://127.0.0.1:5174", "http://localhost:5174"] if runtime_environment.DEMO_MODE else [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ],
    allow_credentials=False,
    allow_methods=["GET","POST","PUT","PATCH","DELETE","OPTIONS"],
    allow_headers=["Authorization","Content-Type","Accept"],
    expose_headers=["Retry-After"],
)
