"""Aggregate and service health data for the Admin workspace."""
from datetime import datetime, timedelta, timezone
from tempfile import TemporaryFile

from ai_inference import is_model_available, is_model_loaded
from db import test_db_connection
import runtime_environment


def monitor_services(sql_ready=None):
    from ai_chat import GEMINI_API_KEY, chat_status

    if sql_ready is None:
        try:
            sql_ready = test_db_connection()["status"] == "success"
        except Exception:
            sql_ready = False

    checkpoint_available = bool(is_model_available())
    model_loaded = bool(is_model_loaded())
    try:
        result = chat_status(current_user=None)
        gemini = {
            "status": result["connection_status"],
            "configured": bool(result["configured"]),
            "checked": bool(result["connection_tested"]),
        }
    except Exception:
        gemini = {"status": "error", "configured": bool(GEMINI_API_KEY), "checked": False}

    storage = {}
    for name in ("analysis", "gradcam"):
        directory = runtime_environment.upload_root() / name
        try:
            with TemporaryFile(dir=directory) as probe:
                probe.write(b"health")
                probe.flush()
                probe.seek(0)
                storage[name] = "ready" if probe.read() == b"health" else "unavailable"
        except OSError:
            storage[name] = "unavailable"

    return {
        "environment": "demo" if runtime_environment.DEMO_MODE else "standard",
        "demo_mode": runtime_environment.DEMO_MODE,
        "services": {
            "backend": {"status": "ready", "checked": True},
            "sql_server": {"status": "ready" if sql_ready else "disconnected", "checked": True},
            "mobilenet_v2": {
                "status": "ready" if model_loaded else "checkpoint_available" if checkpoint_available else "not_ready",
                "checkpoint_available": checkpoint_available, "model_loaded": model_loaded, "checked": True,
            },
            "gemini": gemini,
            "image_storage": {
                "status": "ready" if all(value == "ready" for value in storage.values()) else "unavailable",
                "checked": True, **storage,
            },
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


def status_counts(cursor, query, statuses):
    counts = {status.lower(): 0 for status in statuses}
    for status, count in cursor.execute(query).fetchall():
        if status:
            key = status.lower().strip()
            counts[key] = int(count)
    return {"total": sum(counts.values()), "by_status": counts}


def dashboard_counts(cursor, now):
    accounts = dict.fromkeys(("total", "admin", "user", "doctor", "active", "inactive"), 0)
    for role, active, count in cursor.execute(
        'SELECT LOWER(BTRIM("Role")), "IsActive", COUNT(*) FROM dbo."Users" '
        'GROUP BY LOWER(BTRIM("Role")), "IsActive"'
    ).fetchall():
        accounts["total"] += count
        if role in ("admin", "user", "doctor"):
            accounts[role] += count
        accounts["active" if active else "inactive"] += count

    doctors = status_counts(cursor, 'SELECT d."VerificationStatus", COUNT(*) FROM dbo."DoctorProfiles" d '
                            'JOIN dbo."Users" u ON u."UserID"=d."UserID" WHERE u."Role"=\'Doctor\' '
                            'GROUP BY d."VerificationStatus"', ("PENDING", "VERIFIED", "REJECTED", "REVOKED"))
    row = cursor.execute(
        'SELECT COUNT(*), COUNT(CASE WHEN "Status"=\'success\' THEN 1 END), '
        'COUNT(CASE WHEN "Status"=\'success\' AND "Prediction"=\'Parasitized\' THEN 1 END), '
        'COUNT(CASE WHEN "Status"=\'success\' AND "Prediction"=\'Uninfected\' THEN 1 END) FROM dbo."AnalysisHistory"'
    ).fetchone()
    total, success, parasitized, uninfected = row
    analyses = {"total": total, "success": success, "parasitized": parasitized, "uninfected": uninfected}
    requests = status_counts(cursor, 'SELECT "Status", COUNT(*) FROM dbo."ReviewRequests" GROUP BY "Status"',
                             ("PENDING", "IN_REVIEW", "COMPLETED", "REJECTED", "CANCELLED"))

    modern_reviews = cursor.execute(
        "SELECT 1 FROM information_schema.columns WHERE table_schema='dbo' AND table_name='ReviewResponses' AND column_name='ResponseStatus'"
    ).fetchval() is not None
    responses = status_counts(cursor, (
        'SELECT "ResponseStatus", COUNT(*) FROM dbo."ReviewResponses" GROUP BY "ResponseStatus"'
        if modern_reviews else 'SELECT \'SENT\', COUNT(*) FROM dbo."ReviewResponses"'
    ), ("DRAFT", "SENT"))
    message_threads, messages = cursor.execute(
        'SELECT COUNT(DISTINCT "RequestID"), COUNT(*) FROM dbo."ConsultationMessages"'
    ).fetchone()
    opened = cursor.execute('SELECT COUNT(*) FROM dbo."ReviewRequests" WHERE "AcceptedAt" IS NOT NULL').fetchval()
    shares = int(cursor.execute('SELECT COUNT(*) FROM dbo."AnalysisShares"').fetchval() or 0)
    overdue_requests = int(cursor.execute(
        'SELECT COUNT(*) FROM dbo."ReviewRequests" WHERE "IsOpen"=1 AND "CreatedAt"<((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') - INTERVAL \'7 days\')'
    ).fetchval() or 0)
    return {
        "accounts": accounts,
        "system": {"total_analyses": total},
        "doctor_verification": doctors,
        "analyses": analyses,
        "review_requests": requests,
        "professional_reviews": responses,
        "conversations": {"opened": opened, "with_messages": message_threads, "messages": messages},
        "share_count": shares,
        "overdue_review_requests": overdue_requests,
        "activity": activity_counts(cursor, now, modern_reviews),
    }


def activity_counts(cursor, now, modern_reviews):
    today = now.date()
    monday = today - timedelta(days=today.weekday())
    months = [today.replace(year=(today.year * 12 + today.month - 1 - i) // 12,
                            month=(today.month - 1 - i) % 12 + 1, day=1) for i in range(11, -1, -1)]
    periods = {
        "day": [today - timedelta(days=i) for i in range(29, -1, -1)],
        "week": [monday - timedelta(weeks=i) for i in range(11, -1, -1)],
        "month": months,
    }
    first_day = min(starts[0] for starts in periods.values())
    first_dt = datetime.combine(first_day, datetime.min.time())
    end_dt = now.replace(tzinfo=None)
    sources = (
        ("accounts", 'dbo."Users"', '"CreatedAt"', ""),
        ("analyses", 'dbo."AnalysisHistory"', '"AnalyzedAt"', ' AND "Status"=\'success\''),
        ("review_requests", 'dbo."ReviewRequests"', '"CreatedAt"', ""),
        ("professional_reviews", 'dbo."ReviewResponses"', 'COALESCE("SentAt", "CreatedAt")' if modern_reviews else '"CreatedAt"',
         ' AND "ResponseStatus"=\'SENT\'' if modern_reviews else ""),
        ("conversations", 'dbo."ReviewRequests"', '"AcceptedAt"', ""),
        ("messages", 'dbo."ConsultationMessages"', '"CreatedAt"', ""),
        ("audit_events", 'dbo."AuditLogs"', '"CreatedAt"', ""),
    )
    query = " UNION ALL ".join(
        f"SELECT '{event}', CAST({timestamp} AS date), COUNT(*) FROM {table} "
        f"WHERE {timestamp}>=? AND {timestamp}<=?{condition} GROUP BY CAST({timestamp} AS date)"
        for event, table, timestamp, condition in sources
    )
    counts = {
        period: {start: dict.fromkeys((event for event, *_ in sources), 0) for start in starts}
        for period, starts in periods.items()
    }
    for event, day, count in cursor.execute(query, (first_dt, end_dt) * len(sources)).fetchall():
        for period, start in (("day", day), ("week", day - timedelta(days=day.weekday())),
                              ("month", day.replace(day=1))):
            if start in counts[period]:
                counts[period][start][event] += count
    return {
        "timezone": "UTC",
        "as_of": now.isoformat(),
        **{period: [{"period_start": start.isoformat(), **values} for start, values in buckets.items()]
           for period, buckets in counts.items()},
    }
