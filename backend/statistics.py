from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query

from db import get_connection
from security import require_user_or_admin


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
    current_user=Depends(require_user_or_admin),
):
    start, end = resolve_filter(date_from, date_to, range_filter)
    conditions = ["h.UserID = ?", "h.Status = 'success'"]
    params = [current_user["UserID"]]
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
            summary = cursor.execute(
                "SELECT COUNT(*), "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END), "
                "AVG(CAST(h.Confidence AS float)) "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql}",
                tuple(params),
            ).fetchone()
            total, parasitized, uninfected = (int(summary[index] or 0) for index in range(3))
            average_confidence = summary[3]

            formats = {"by_day": "%Y-%m-%d", "by_month": "%Y-%m", "by_year": "%Y"}
            series = {}
            for key, fmt in formats.items():
                # SQL Server style 23 gives yyyy-mm-dd; explicit substrings aggregate month/year.
                width = {"by_day": 10, "by_month": 7, "by_year": 4}[key]
                period_expression = f"CONVERT(varchar({width}), h.AnalyzedAt, 23)"
                rows = cursor.execute(
                    f"SELECT {period_expression}, COUNT(*), AVG(CAST(h.Confidence AS float)) "
                    f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                    f"GROUP BY {period_expression} ORDER BY {period_expression}",
                    tuple(params),
                ).fetchall()
                prediction_rows = cursor.execute(
                    f"SELECT {period_expression}, "
                    "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END), "
                    "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) "
                    f"FROM dbo.AnalysisHistory h WHERE {where_sql} AND h.AnalyzedAt IS NOT NULL "
                    f"GROUP BY {period_expression} ORDER BY {period_expression}",
                    tuple(params),
                ).fetchall()
                series[key] = rows
                series[f"prediction_{key}"] = prediction_rows

        parasitized_rate = round(parasitized * 100.0 / total, 2) if total else 0.0
        uninfected_rate = round(uninfected * 100.0 / total, 2) if total else 0.0
        result = {
            "range": range_filter,
            "date_from": date_from or None,
            "date_to": date_to or None,
            "total_analyses": total,
            "parasitized": parasitized,
            "uninfected": uninfected,
            "parasitized_rate": parasitized_rate,
            "uninfected_rate": uninfected_rate,
            "average_confidence": round(float(average_confidence), 6) if average_confidence is not None else None,
            "average_confidence_percent": round(float(average_confidence) * 100.0, 2) if average_confidence is not None else None,
            "disclaimer": "Tỷ lệ Parasitized/Uninfected phản ánh kết quả mô hình trong dữ liệu của tài khoản, không phải tỷ lệ mắc bệnh thực tế.",
        }
        for key in formats:
            result[key] = [
                {"period": str(row[0]), "count": int(row[1]), "average_confidence": round(float(row[2]) * 100.0, 2) if row[2] is not None else None}
                for row in series[key]
            ]
            result[f"prediction_{key}"] = [
                {"period": str(row[0]), "parasitized": int(row[1] or 0), "uninfected": int(row[2] or 0)}
                for row in series[f"prediction_{key}"]
            ]
        return result
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Không thể tạo thống kê nâng cao")