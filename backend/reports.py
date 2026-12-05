import csv
import io
import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response

from security import get_current_user
from pdf_service import create_analysis_pdf, create_statistics_pdf
from gradcam_repository import get_owned_gradcam_record
from db import get_history_page
from excel_service import create_history_excel, create_statistics_excel
from statistics import get_advanced_statistics
from audit_service import write_audit_log

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"]
)


# ==========================================
# 1. XUẤT EXCEL LỊCH SỬ PHÂN TÍCH
# ==========================================

@router.get("/history/excel")
def export_history_excel(
    search: str = Query("", max_length=200),
    gender: str = Query(""),
    prediction: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
    sort: str = Query("desc"),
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

    try:
        result = get_history_page(
            current_user["UserID"],
            search.strip(),
            gender.strip(),
            prediction,
            start,
            end,
            sort,
            page=1,
            page_size=100000,
        )

        records = result["items"]
        exported_name = (
            current_user.get("FullName")
            or current_user.get("Email")
            or "Người dùng"
        )
        filters = {
            "search": search.strip(),
            "gender": gender.strip(),
            "prediction": prediction,
            "date_from": date_from,
            "date_to": date_to,
            "sort": sort,
        }

        excel_buffer = create_history_excel(records, exported_name, filters)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Lich_su_{timestamp}.xlsx"

        response = Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

        write_audit_log(current_user["UserID"], "EXPORT_REPORT", "Report", "Xuất báo cáo Excel lịch sử phân tích", "Success")

        return response
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Excel export failed: %s", type(exc).__name__)
        raise HTTPException(
            status_code=500,
            detail="Không thể tạo báo cáo Excel"
        )


# ==========================================
# 2. XUẤT CSV LỊCH SỬ PHÂN TÍCH
# ==========================================

@router.get("/history/csv")
def export_history_csv(
    search: str = Query("", max_length=200),
    gender: str = Query(""),
    prediction: str = Query(""),
    date_from: str = Query(""),
    date_to: str = Query(""),
    sort: str = Query("desc"),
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

    def safe_csv(value):
        if value is None:
            return ""
        if isinstance(value, (datetime,)):
            return value.replace(tzinfo=None).strftime("%d/%m/%Y %H:%M:%S")
        text = str(value).replace("\r", " ").replace("\n", " ").strip()
        if text.startswith(("=", "+", "-", "@", "\t", "\r")):
            return "'" + text
        return text

    def format_percent(value):
        if value is None:
            return ""
        try:
            number = float(value)
            if number < 0:
                number = 0.0
            if number > 1:
                number = 1.0
            return f"{number * 100:.2f}%"
        except (TypeError, ValueError):
            return ""

    def format_date(value):
        if value is None:
            return ""
        if isinstance(value, datetime):
            return value.replace(tzinfo=None).strftime("%d/%m/%Y")
        try:
            parsed = datetime.fromisoformat(str(value).strip())
            return parsed.strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return safe_csv(value)

    try:
        records = []
        page = 1
        page_size = 1000

        while True:
            result = get_history_page(
                current_user["UserID"],
                search.strip(),
                gender.strip(),
                prediction,
                start,
                end,
                sort,
                page=page,
                page_size=page_size,
            )
            records.extend(result["items"])

            if not result["items"] or page >= result["pages"]:
                break
            page += 1

        headers = [
            "STT", "Mã phân tích", "Mã bệnh nhân", "Họ tên bệnh nhân", "Tuổi", "Giới tính",
            "Ngày lấy mẫu", "Kết quả dự đoán AI", "Điểm dự đoán (%)", "Điểm Parasitized (%)",
            "Điểm Uninfected (%)", "Mô hình AI", "Phiên bản mô hình", "Ngày giờ phân tích", "Người thực hiện",
        ]

        text_buffer = io.StringIO(newline="")
        writer = csv.writer(text_buffer, delimiter=",", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(headers)

        for index, record in enumerate(records, start=1):
            performed_by = record.get("AccountName") or record.get("AccountEmail")
            writer.writerow([
                index,
                safe_csv(record.get("AnalysisID")),
                safe_csv(record.get("PatientCode")),
                safe_csv(record.get("PatientName")),
                safe_csv(record.get("PatientAge")),
                safe_csv(record.get("PatientGender")),
                format_date(record.get("SampleDate")),
                safe_csv(record.get("Prediction")),
                format_percent(record.get("Confidence")),
                format_percent(record.get("ParasitizedProbability")),
                format_percent(record.get("UninfectedProbability")),
                safe_csv(record.get("ModelName")),
                safe_csv(record.get("ModelVersion")),
                safe_csv(record.get("AnalyzedAt")),
                safe_csv(performed_by),
            ])

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Lich_su_{timestamp}.csv"

        return Response(
            content=("\ufeff" + text_buffer.getvalue()).encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("CSV export failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Không thể tạo báo cáo CSV")


# ==========================================
# 3. XUẤT BÁO CÁO THỐNG KÊ NÂNG CAO
# ==========================================

@router.get("/statistics/pdf")
def export_statistics_pdf(
    range_filter: str = Query("all", alias="range"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    time_mode: str = Query("day"),
    current_user=Depends(get_current_user),
):
    if range_filter not in {"all", "today", "7d", "30d"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")
    if time_mode not in {"day", "month", "year"}:
        raise HTTPException(status_code=400, detail="Chế độ thời gian không hợp lệ")

    try:
        statistics = get_advanced_statistics(
            range_filter=range_filter,
            date_from=date_from,
            date_to=date_to,
            current_user=current_user,
        )
        exported_by = current_user.get("FullName") or current_user.get("Email") or "Người dùng"
        filters = {"range": range_filter, "date_from": date_from, "date_to": date_to, "time_mode": time_mode}
        pdf_buffer = create_statistics_pdf(statistics, exported_by, filters)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Thong_ke_{timestamp}.pdf"
        return Response(
            content=pdf_buffer.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Statistics PDF export failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Không thể tạo báo cáo PDF thống kê")


@router.get("/statistics/excel")
def export_statistics_excel(
    range_filter: str = Query("all", alias="range"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    time_mode: str = Query("day"),
    current_user=Depends(get_current_user),
):
    if range_filter not in {"all", "today", "7d", "30d"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")
    if time_mode not in {"day", "month", "year"}:
        raise HTTPException(status_code=400, detail="Chế độ thời gian không hợp lệ")

    try:
        statistics = get_advanced_statistics(
            range_filter=range_filter,
            date_from=date_from,
            date_to=date_to,
            current_user=current_user,
        )
        exported_by = current_user.get("FullName") or current_user.get("Email") or "Người dùng"
        filters = {"range": range_filter, "date_from": date_from, "date_to": date_to, "time_mode": time_mode}
        excel_buffer = create_statistics_excel(statistics, exported_by, filters)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Thong_ke_{timestamp}.xlsx"
        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Statistics Excel export failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Không thể tạo báo cáo Excel thống kê")


# ==========================================
# 4. XUẤT PDF KẾT QUẢ PHÂN TÍCH VÀ GRAD-CAM
# ==========================================

@router.get(
    "/analysis/{analysis_id}/pdf",
    response_class=Response,
    responses={
        200: {
            "description": "Tải báo cáo PDF",
            "content": {
                "application/pdf": {
                    "schema": {
                        "type": "string",
                        "format": "binary"
                    }
                }
            }
        }
    }
)
def export_analysis_pdf(
    analysis_id: int,
    current_user=Depends(get_current_user),
):
    if analysis_id <= 0:
        raise HTTPException(
            status_code=400,
            detail="Mã phân tích không hợp lệ"
        )

    try:
        # Kiểm tra quyền sở hữu và lấy Grad-CAM
        result = get_owned_gradcam_record(
            current_user["UserID"],
            analysis_id
        )

        if not result:
            raise HTTPException(
                status_code=404,
                detail="Không tìm thấy kết quả phân tích"
            )

        record = dict(result["analysis"])

        # Bổ sung dữ liệu Grad-CAM nếu có
        record["GradCAM"] = result.get("gradcam")

        # Tạo báo cáo PDF
        pdf_buffer = create_analysis_pdf(record)

        filename = (
            f"MALARIA_AI_Analysis_{analysis_id}.pdf"
        )

        return Response(
            content=pdf_buffer.getvalue(),
            media_type="application/pdf",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )

    except HTTPException:
        raise

    except Exception as exc:
        logger.error(
            "PDF export failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=500,
            detail="Không thể tạo báo cáo PDF"
        )


# ==========================================
# 5. XUẤT EXCEL THỐNG KÊ NÂNG CAO
# ==========================================

@router.get("/statistics/advanced/excel")
def export_statistics_advanced_excel(
    range_filter: str = Query("all", alias="range"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    time_mode: str = Query("day"),
    current_user=Depends(get_current_user),
):
    if range_filter not in {"all", "today", "7d", "30d"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")
    if time_mode not in {"day", "month", "year"}:
        raise HTTPException(status_code=400, detail="Chế độ thời gian không hợp lệ")

    try:
        statistics = get_advanced_statistics(
            range_filter=range_filter,
            date_from=date_from,
            date_to=date_to,
            current_user=current_user,
        )
        exported_name = current_user.get("FullName") or current_user.get("Email") or "Người dùng"
        filters = {"range": range_filter, "date_from": date_from, "date_to": date_to, "time_mode": time_mode}
        excel_buffer = create_statistics_excel(statistics, exported_name, filters)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Thong_ke_nang_cao_{timestamp}.xlsx"

        return Response(
            content=excel_buffer.getvalue(),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Advanced statistics Excel export failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Không thể tạo báo cáo Excel thống kê nâng cao")


# ==========================================
# 6. XUẤT CSV THỐNG KÊ NÂNG CAO
# ==========================================

@router.get("/statistics/advanced/csv")
def export_statistics_advanced_csv(
    range_filter: str = Query("all", alias="range"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    time_mode: str = Query("day"),
    current_user=Depends(get_current_user),
):
    if range_filter not in {"all", "today", "7d", "30d"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")
    if time_mode not in {"day", "month", "year"}:
        raise HTTPException(status_code=400, detail="Chế độ thời gian không hợp lệ")

    def safe_csv(value):
        if value is None:
            return ""
        if isinstance(value, datetime):
            return value.replace(tzinfo=None).strftime("%d/%m/%Y %H:%M:%S")
        text = str(value).replace("\r", " ").replace("\n", " ").strip()
        if text.startswith(("=", "+", "-", "@", "\t", "\r")):
            return "'" + text
        return text

    try:
        statistics = get_advanced_statistics(
            range_filter=range_filter,
            date_from=date_from,
            date_to=date_to,
            current_user=current_user,
        )

        headers = [
            "STT", "Mốc thống kê", "Tổng lượt", "Parasitized", "Uninfected",
            "Tỷ lệ Parasitized (%)", "Tỷ lệ Uninfected (%)",
            "Điểm dự đoán trung bình (%)", "Giới tính", "Nhóm tuổi",
        ]
        text_buffer = io.StringIO(newline="")
        writer = csv.writer(text_buffer, delimiter=",", quoting=csv.QUOTE_MINIMAL)
        writer.writerow(headers)

        time_series = (
            statistics.get("by_month") or [] if time_mode == "month"
            else statistics.get("by_year") or [] if time_mode == "year"
            else statistics.get("by_day") or []
        )
        prediction_series = (
            statistics.get("prediction_by_month") or [] if time_mode == "month"
            else statistics.get("prediction_by_year") or [] if time_mode == "year"
            else statistics.get("prediction_by_day") or []
        )
        prediction_map = {str(row.get("period")): row for row in prediction_series}

        for index, row in enumerate(time_series, start=1):
            period = str(row.get("period", ""))
            pred = prediction_map.get(period, {})
            confidence = row.get("average_confidence")
            writer.writerow([
                index,
                safe_csv(period),
                int(row.get("count") or 0),
                int(pred.get("parasitized") or 0),
                int(pred.get("uninfected") or 0),
                f"{float(statistics.get('parasitized_rate') or 0):.2f}",
                f"{float(statistics.get('uninfected_rate') or 0):.2f}",
                "" if confidence is None else f"{float(confidence):.2f}",
                "",
                "",
            ])

        if not time_series:
            writer.writerow([
                1, "Không có dữ liệu", 0, 0, 0,
                f"{float(statistics.get('parasitized_rate') or 0):.2f}",
                f"{float(statistics.get('uninfected_rate') or 0):.2f}",
                "", "", "",
            ])

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"MALARIA_AI_Thong_ke_nang_cao_{timestamp}.csv"
        return Response(
            content=("\ufeff" + text_buffer.getvalue()).encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            },
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Advanced statistics CSV export failed: %s", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Không thể tạo báo cáo CSV thống kê nâng cao")