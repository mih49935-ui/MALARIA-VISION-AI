from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from db import get_connection
from security import get_current_user


router = APIRouter(prefix="/api/statistics", tags=["Statistics"])

VN_TZ = timezone(timedelta(hours=7))


def parse_optional_datetime(value: str, field_name: str, end_of_day: bool = False):
    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(value.strip())
        if end_of_day and "T" not in value:
            parsed = parsed.replace(hour=23, minute=59, second=59, microsecond=999999)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=400,
            detail=f"{field_name} không đúng định dạng ngày giờ",
        )


def resolve_filter(date_from: str, date_to: str, range_filter: str):
    if range_filter not in {"all", "today", "7d", "30d"}:
        raise HTTPException(status_code=400, detail="Khoảng thống kê không hợp lệ")

    start = parse_optional_datetime(date_from, "date_from")
    end = parse_optional_datetime(date_to, "date_to", end_of_day=True)

    if start is None and end is None:
        if range_filter == "today":
            now_vn = datetime.now(VN_TZ)
            today = now_vn.replace(hour=0, minute=0, second=0, microsecond=0)
            start = today.astimezone(timezone.utc)
        elif range_filter == "7d":
            now_vn = datetime.now(VN_TZ)
            today = now_vn.replace(hour=0, minute=0, second=0, microsecond=0)
            start = (today - timedelta(days=6)).astimezone(timezone.utc)
        elif range_filter == "30d":
            now_vn = datetime.now(VN_TZ)
            today = now_vn.replace(hour=0, minute=0, second=0, microsecond=0)
            start = (today - timedelta(days=29)).astimezone(timezone.utc)

    if start and end and start >= end:
        raise HTTPException(status_code=400, detail="Khoảng thời gian không hợp lệ")

    return start, end


@router.get("/advanced")
def get_advanced_statistics(
    range_filter: str = Query("all", alias="range"),
    date_from: str = Query(""),
    date_to: str = Query(""),
    current_user=Depends(get_current_user),
):
    start, end = resolve_filter(date_from, date_to, range_filter)
    user_id = current_user["UserID"]

    conditions = ["h.UserID = ?", "h.Status = 'success'"]
    params = [user_id]

    if start is not None:
        conditions.append("h.AnalyzedAt >= ?")
        params.append(start)
    if end is not None:
        conditions.append("h.AnalyzedAt <= ?")
        params.append(end)

    where_sql = " AND ".join(conditions)

    try:
        with get_connection() as connection:
            cursor = connection.cursor()

            cursor.execute(
                "SELECT "
                "COUNT(*), "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END), "
                "AVG(CAST(h.Confidence AS float)), "
                "COUNT(DISTINCT CASE "
                "WHEN h.PatientID IS NOT NULL THEN 'I:' + CAST(h.PatientID AS varchar(20)) "
                "WHEN NULLIF(LTRIM(RTRIM(h.PatientCode)), '') IS NOT NULL THEN 'C:' + h.PatientCode "
                "END) "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql}",
                tuple(params),
            )
            summary_row = cursor.fetchone()

            total = int(summary_row[0] or 0)
            parasitized = int(summary_row[1] or 0)
            uninfected = int(summary_row[2] or 0)
            average_confidence = summary_row[3]
            patient_count = int(summary_row[4] or 0)

            cursor.execute(
                "SELECT "
                "CASE "
                "WHEN NULLIF(LTRIM(RTRIM(h.PatientGender)), '') IS NULL THEN N'Không rõ' "
                "ELSE LTRIM(RTRIM(h.PatientGender)) END AS Gender, "
                "COUNT(*) AS AnalysisCount, "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END) AS ParasitizedCount, "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) AS UninfectedCount "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} "
                "GROUP BY CASE WHEN NULLIF(LTRIM(RTRIM(h.PatientGender)), '') IS NULL THEN N'Không rõ' ELSE LTRIM(RTRIM(h.PatientGender)) END "
                "ORDER BY AnalysisCount DESC",
                tuple(params),
            )
            gender_rows = cursor.fetchall()

            cursor.execute(
                "SELECT "
                "CASE "
                "WHEN h.PatientAge IS NULL OR h.PatientAge < 0 THEN N'Không rõ' "
                "WHEN h.PatientAge <= 17 THEN N'0-17' "
                "WHEN h.PatientAge <= 29 THEN N'18-29' "
                "WHEN h.PatientAge <= 44 THEN N'30-44' "
                "WHEN h.PatientAge <= 59 THEN N'45-59' "
                "ELSE N'60+' END AS AgeGroup, "
                "COUNT(*) AS AnalysisCount, "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END) AS ParasitizedCount, "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) AS UninfectedCount "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} "
                "GROUP BY CASE "
                "WHEN h.PatientAge IS NULL OR h.PatientAge < 0 THEN N'Không rõ' "
                "WHEN h.PatientAge <= 17 THEN N'0-17' "
                "WHEN h.PatientAge <= 29 THEN N'18-29' "
                "WHEN h.PatientAge <= 44 THEN N'30-44' "
                "WHEN h.PatientAge <= 59 THEN N'45-59' "
                "ELSE N'60+' END "
                "ORDER BY AnalysisCount DESC",
                tuple(params),
            )
            age_rows = cursor.fetchall()

            cursor.execute(
                "SELECT CONVERT(varchar(10), h.AnalyzedAt, 23) AS Period, COUNT(*) AS AnalysisCount, "
                "AVG(CAST(h.Confidence AS float)) AS AverageConfidence "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(10), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            daily_rows = cursor.fetchall()

            cursor.execute(
                "SELECT CONVERT(varchar(7), h.AnalyzedAt, 23) AS Period, COUNT(*) AS AnalysisCount, "
                "AVG(CAST(h.Confidence AS float)) AS AverageConfidence "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(7), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            monthly_rows = cursor.fetchall()

            cursor.execute(
                "SELECT CONVERT(varchar(4), h.AnalyzedAt, 23) AS Period, COUNT(*) AS AnalysisCount, "
                "AVG(CAST(h.Confidence AS float)) AS AverageConfidence "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(4), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            yearly_rows = cursor.fetchall()

            cursor.execute(
                "SELECT "
                "CONVERT(varchar(10), h.AnalyzedAt, 23) AS Period, "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END) AS ParasitizedCount, "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) AS UninfectedCount "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(10), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            prediction_daily_rows = cursor.fetchall()

            cursor.execute(
                "SELECT "
                "CONVERT(varchar(7), h.AnalyzedAt, 23) AS Period, "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END) AS ParasitizedCount, "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) AS UninfectedCount "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(7), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            prediction_monthly_rows = cursor.fetchall()

            cursor.execute(
                "SELECT "
                "CONVERT(varchar(4), h.AnalyzedAt, 23) AS Period, "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END) AS ParasitizedCount, "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) AS UninfectedCount "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                "GROUP BY CONVERT(varchar(4), h.AnalyzedAt, 23) "
                "ORDER BY Period ASC",
                tuple(params),
            )
            prediction_yearly_rows = cursor.fetchall()

        parasitized_rate = round(parasitized * 100.0 / total, 2) if total else 0.0
        uninfected_rate = round(uninfected * 100.0 / total, 2) if total else 0.0

        return {
            "range": range_filter,
            "date_from": date_from or None,
            "date_to": date_to or None,
            "total_analyses": total,
            "total_patients": patient_count,
            "parasitized": parasitized,
            "uninfected": uninfected,
            "parasitized_rate": parasitized_rate,
            "uninfected_rate": uninfected_rate,
            "average_confidence": round(float(average_confidence), 6) if average_confidence is not None else None,
            "average_confidence_percent": round(float(average_confidence) * 100.0, 2) if average_confidence is not None else None,
            "by_day": [{"period": str(row[0]), "count": int(row[1]), "average_confidence": round(float(row[2]) * 100.0, 2) if row[2] is not None else None} for row in daily_rows],
            "by_month": [{"period": str(row[0]), "count": int(row[1]), "average_confidence": round(float(row[2]) * 100.0, 2) if row[2] is not None else None} for row in monthly_rows],
            "by_year": [{"period": str(row[0]), "count": int(row[1]), "average_confidence": round(float(row[2]) * 100.0, 2) if row[2] is not None else None} for row in yearly_rows],
            "by_gender": [{"group": str(row[0]), "count": int(row[1]), "parasitized": int(row[2] or 0), "uninfected": int(row[3] or 0)} for row in gender_rows],
            "by_age_group": [{"group": str(row[0]), "count": int(row[1]), "parasitized": int(row[2] or 0), "uninfected": int(row[3] or 0)} for row in age_rows],
            "disclaimer": "Tỷ lệ dự đoán Parasitized/Uninfected phản ánh kết quả mô hình trong dữ liệu của tài khoản, không phải tỷ lệ mắc bệnh thực tế.",
            "prediction_by_day": [{"period": str(row[0]), "parasitized": int(row[1] or 0), "uninfected": int(row[2] or 0)} for row in prediction_daily_rows],
            "prediction_by_month": [{"period": str(row[0]), "parasitized": int(row[1] or 0), "uninfected": int(row[2] or 0)} for row in prediction_monthly_rows],
            "prediction_by_year": [{"period": str(row[0]), "parasitized": int(row[1] or 0), "uninfected": int(row[2] or 0)} for row in prediction_yearly_rows],
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể tạo thống kê nâng cao")
