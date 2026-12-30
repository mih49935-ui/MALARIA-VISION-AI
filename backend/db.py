from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from uuid import UUID

from dotenv import load_dotenv
import psycopg
from psycopg import errors as pg_errors
import runtime_environment


if os.getenv("APP_ENV", "local") == "local":
    load_dotenv(Path(__file__).resolve().with_name(".env"))

APP_ENV = os.getenv("APP_ENV", "local")
if APP_ENV not in ("local", "production"):
    raise RuntimeError("Invalid APP_ENV")
HOSTED = APP_ENV == "production"

DBError = psycopg.Error
DBIntegrityError = pg_errors.IntegrityError
DBUniqueViolation = pg_errors.UniqueViolation

_connect_timeout = max(5, min(60, int(os.getenv("DB_CONNECT_TIMEOUT", "15" if HOSTED else "10"))))


def _build_connection_string() -> str:
    raw_url = os.getenv("DATABASE_URL", "").strip()
    if raw_url:
        if raw_url.startswith("postgres://"):
            raw_url = "postgresql://" + raw_url[len("postgres://"):]
        parsed = urlparse(raw_url)
        query = dict(parse_qsl(parsed.query, keep_blank_values=True))
        query.setdefault("connect_timeout", str(_connect_timeout))
        if "sslmode" not in query:
            local_hosts = {"localhost", "127.0.0.1", "::1", ""}
            host = (parsed.hostname or "").lower()
            if HOSTED and host not in local_hosts:
                # 'prefer' negotiates TLS on Render External URLs and connects cleanly on Render Internal URLs.
                query["sslmode"] = os.getenv("DB_SSLMODE", "prefer")
        return urlunparse(parsed._replace(query=urlencode(query)))

    db_server = os.getenv("DB_SERVER", "").strip()
    db_port = os.getenv("DB_PORT", "5432").strip() or "5432"
    db_name = os.getenv("DB_NAME", "").strip()
    db_user = os.getenv("DB_USER", "").strip()
    db_password = os.getenv("DB_PASSWORD", "")

    if not all((db_server, db_name, db_user, db_password)):
        raise RuntimeError("Thieu cau hinh PostgreSQL (DATABASE_URL hoac DB_SERVER/DB_NAME/DB_USER/DB_PASSWORD)")

    sslmode = os.getenv("DB_SSLMODE", "prefer" if HOSTED else "prefer")
    from urllib.parse import quote_plus
    return (
        f"postgresql://{quote_plus(db_user)}:{quote_plus(db_password)}"
        f"@{db_server}:{db_port}/{quote_plus(db_name)}"
        f"?connect_timeout={_connect_timeout}&sslmode={sslmode}"
    )


CONNECTION_STRING = _build_connection_string()


def _prepare_sql(sql: str, has_params: bool) -> str:
    """Convert unquoted '?' placeholders to '%s' and escape literal '%' when params are bound."""
    out = []
    in_string = False
    i = 0
    n = len(sql)
    while i < n:
        ch = sql[i]
        if in_string:
            if ch == "'" and i + 1 < n and sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            if ch == "'":
                in_string = False
            if has_params and ch == "%":
                out.append("%%")
            else:
                out.append(ch)
        else:
            if ch == "'":
                in_string = True
                out.append(ch)
            elif ch == "?":
                out.append("%s")
            elif has_params and ch == "%":
                out.append("%%")
            else:
                out.append(ch)
        i += 1
    return "".join(out)


class CompatRow(tuple):
    """Tuple subclass supporting index access, unpacking, and attribute lookup matching pyodbc.Row."""

    def __new__(cls, values, col_map):
        instance = super().__new__(cls, values)
        object.__setattr__(instance, "_col_map", col_map)
        return instance

    def __getattr__(self, name: str):
        col_map = object.__getattribute__(self, "_col_map")
        idx = col_map.get(name)
        if idx is None:
            idx = col_map.get(name.lower())
        if idx is not None:
            return self[idx]
        raise AttributeError(f"Row has no attribute {name!r}")


def _normalize_param(value):
    if isinstance(value, bool):
        return 1 if value else 0
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    if isinstance(value, UUID):
        return str(value)
    return value


class CompatCursor:
    def __init__(self, inner_cursor):
        self._cur = inner_cursor
        self._col_map: dict[str, int] = {}

    @property
    def description(self):
        return self._cur.description

    @property
    def rowcount(self):
        return self._cur.rowcount

    def execute(self, sql: str, *args):
        if not args:
            params = ()
        elif len(args) == 1 and isinstance(args[0], (tuple, list)):
            params = tuple(_normalize_param(v) for v in args[0])
        else:
            params = tuple(_normalize_param(v) for v in args)

        prepared = _prepare_sql(sql, bool(params))
        if params:
            self._cur.execute(prepared, params)
        else:
            self._cur.execute(prepared)

        desc = self._cur.description
        if desc:
            col_map: dict[str, int] = {}
            for idx, col in enumerate(desc):
                col_name = col.name if hasattr(col, "name") else col[0]
                col_map.setdefault(col_name, idx)
                col_map.setdefault(col_name.lower(), idx)
            self._col_map = col_map
        else:
            self._col_map = {}
        return self

    def _wrap(self, row):
        if row is None:
            return None
        if isinstance(row, CompatRow):
            return row
        return CompatRow(row, self._col_map)

    def fetchone(self):
        return self._wrap(self._cur.fetchone())

    def fetchall(self):
        rows = self._cur.fetchall()
        col_map = self._col_map
        return [CompatRow(row, col_map) for row in rows]

    def fetchval(self):
        row = self._cur.fetchone()
        return row[0] if row is not None else None

    def close(self):
        self._cur.close()


class CompatConnection:
    def __init__(self, inner_conn):
        self._conn = inner_conn

    def cursor(self):
        return CompatCursor(self._conn.cursor())

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


@contextmanager
def get_connection():
    raw_conn = psycopg.connect(CONNECTION_STRING, autocommit=False)
    conn = CompatConnection(raw_conn)
    try:
        yield conn
        raw_conn.rollback()
    except Exception:
        try:
            raw_conn.rollback()
        except Exception:
            pass
        raise
    finally:
        raw_conn.close()


def test_db_connection():
    with get_connection() as connection:
        cursor = connection.cursor()
        database_name = cursor.execute("SELECT current_database()").fetchval()

    return {
        "status": "success",
        "message": "Ket noi PostgreSQL thanh cong",
        "database": database_name,
    }


def get_user_by_id(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "UserID", "FullName", "Email", "PasswordHash", "Role", "IsActive", "CreatedAt", '
            'COALESCE("UpdatedAt", "CreatedAt") AS "UpdatedAt", "LastLoginAt" '
            'FROM dbo."Users" WHERE "UserID" = ?',
            (user_id,),
        )
        row = cursor.fetchone()

    return row_to_dict(cursor, row) if row else None


def get_user_by_email(email: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "UserID", "FullName", "Email", "PasswordHash", "Role", "IsActive", "CreatedAt", '
            'COALESCE("UpdatedAt", "CreatedAt") AS "UpdatedAt", "LastLoginAt" '
            'FROM dbo."Users" WHERE LOWER("Email") = LOWER(?)',
            (email,),
        )
        row = cursor.fetchone()

    return row_to_dict(cursor, row) if row else None


def row_to_dict(cursor, row):
    if row is None:
        return None
    return {
        (cursor.description[index].name if hasattr(cursor.description[index], "name") else cursor.description[index][0]): value
        for index, value in enumerate(row)
    }


def create_user(full_name: str, email: str, password_hash: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'INSERT INTO dbo."Users" ("FullName", "Email", "PasswordHash", "Role", "IsActive", "CreatedAt") '
            "VALUES (?, ?, ?, 'User', 1, (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')) "
            'RETURNING "UserID", "FullName", "Email", "PasswordHash", "Role", "IsActive", "CreatedAt", "LastLoginAt"',
            (full_name, email, password_hash),
        )
        row = cursor.fetchone()
        connection.commit()

    return row_to_dict(cursor, row)


def update_user_profile(user_id: int, full_name: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'UPDATE dbo."Users" SET "FullName" = ?, "UpdatedAt" = (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID" = ?',
            (full_name, user_id),
        )
        connection.commit()


def update_user_password(user_id: int, password_hash: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'UPDATE dbo."Users" SET "PasswordHash" = ?, "UpdatedAt" = (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID" = ?',
            (password_hash, user_id),
        )
        updated = cursor.rowcount
        connection.commit()

    if updated != 1:
        raise RuntimeError("Khong cap nhat duoc PasswordHash cho UserID")
    return True


def update_user_last_login(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'UPDATE dbo."Users" SET "LastLoginAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'), '
            '"UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID"=?',
            (user_id,),
        )
        updated = cursor.rowcount
        connection.commit()
    if updated != 1:
        raise RuntimeError("Khong cap nhat duoc LastLoginAt")


def insert_analysis(record: dict):
    analyzed_at = record["AnalyzedAt"]
    if getattr(analyzed_at, "tzinfo", None) is not None:
        analyzed_at = analyzed_at.replace(tzinfo=None)
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'INSERT INTO dbo."AnalysisHistory" ('
            '"UserID", "ModelID", "ImageName", "ImagePath", "Prediction", "Confidence", "AnalyzedAt", '
            '"PatientCode", "PatientName", "PatientAge", "PatientGender", "SampleDate", "AccountName", "AccountEmail", '
            '"ParasitizedProbability", "UninfectedProbability", "ModelName", "Status", "PatientID" '
            ') VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, NULL, NULL, ?, ?, ?, ?, ?, \'success\', NULL) '
            'RETURNING "AnalysisID"',
            (
                record["UserID"], record["ModelID"], record["ImageName"], record["ImagePath"],
                record["Prediction"], record["Confidence"], analyzed_at,
                record["AccountName"], record["AccountEmail"], record["ParasitizedProbability"],
                record["UninfectedProbability"], record["ModelName"],
            ),
        )
        analysis_id = cursor.fetchone()[0]
        connection.commit()
    return analysis_id


def get_history(user_id: int, limit: int = 100):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "AnalysisID", "UserID", "ImageName", "Prediction", "Confidence", "AnalyzedAt", '
            '"AccountName", "AccountEmail", '
            '"ParasitizedProbability", "UninfectedProbability", "ModelName", "Status" '
            'FROM dbo."AnalysisHistory" WHERE "UserID" = ? AND "Status" = \'success\' '
            'ORDER BY "AnalyzedAt" DESC LIMIT ?',
            (user_id, limit),
        )
        rows = cursor.fetchall()

    return [row_to_dict(cursor, row) for row in rows]


def clear_history(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'DELETE FROM dbo."GradCAMResults" g '
            'USING dbo."AnalysisHistory" h '
            'WHERE h."AnalysisID" = g."AnalysisID" AND h."UserID" = ?',
            (user_id,),
        )
        cursor.execute('DELETE FROM dbo."AnalysisHistory" WHERE "UserID" = ?', (user_id,))
        deleted = cursor.rowcount
        connection.commit()
    return deleted


def get_statistics(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT COUNT(*), '
            'SUM(CASE WHEN "Prediction"=\'Parasitized\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN "Prediction"=\'Uninfected\' THEN 1 ELSE 0 END) '
            'FROM dbo."AnalysisHistory" WHERE "UserID" = ? AND "Status"=\'success\'',
            (user_id,),
        )
        row = cursor.fetchone()

    return {
        "total": row[0] or 0,
        "parasitized": row[1] or 0,
        "uninfected": row[2] or 0,
    }


def get_detailed_statistics(user_id: int, start_utc=None):
    query = """
        SELECT local_day, prediction_label, COUNT(*) AS analysis_count
        FROM (
            SELECT CAST(("AnalyzedAt" + INTERVAL '7 hours') AS date) AS local_day,
                "Prediction" AS prediction_label,
                octet_length("Prediction") AS label_bytes
            FROM dbo."AnalysisHistory"
            WHERE "UserID" = ? AND "Status" = 'success' AND "AnalyzedAt" IS NOT NULL
    """
    parameters = [user_id]
    if start_utc is not None:
        if getattr(start_utc, "tzinfo", None) is not None:
            start_utc = start_utc.replace(tzinfo=None)
        query += ' AND "AnalyzedAt" >= ?'
        parameters.append(start_utc)
    query += ") AS analyses GROUP BY local_day, prediction_label, label_bytes"
    with get_connection() as connection:
        cursor = connection.cursor()
        return cursor.execute(query, parameters).fetchall()


def update_analysis_with_model_id(analysis_id: int, model_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'UPDATE dbo."AnalysisHistory" SET "ModelID" = ? WHERE "AnalysisID" = ?',
            (model_id, analysis_id),
        )
        connection.commit()


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = PROJECT_ROOT / "ai_training" / "outputs" / "mobilenetv2_test_report.json"
CHECKPOINT_PATH = PROJECT_ROOT / "ai_training" / "models" / "malaria_mobilenetv2.keras"


def ensure_mobilenetv2_model():
    if not CHECKPOINT_PATH.is_file():
        raise RuntimeError(f"Không tìm thấy checkpoint MobileNetV2: {CHECKPOINT_PATH}")

    with REPORT_PATH.open("r", encoding="utf-8") as report_file:
        report = json.load(report_file)

    model_name = "MobileNetV2"
    version = "1.0"
    model_path = str(CHECKPOINT_PATH)

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT pg_advisory_xact_lock(hashtext(?))",
            ("MALARIA_VISION_AI:MobileNetV2:1.0:registration",),
        )

        cursor.execute(
            'SELECT "ModelID" FROM dbo."AIModels" WHERE "ModelName"=? AND "Version"=? AND "ModelPath"=? FOR UPDATE',
            (model_name, version, model_path),
        )
        existing = cursor.fetchone()

        if existing:
            return existing[0]

        cursor.execute(
            'INSERT INTO dbo."AIModels" '
            '("ModelName", "Version", "ModelPath", "Accuracy", "PrecisionScore", "RecallScore", "F1Score", "CreatedAt") '
            'VALUES (?, ?, ?, ?, ?, ?, ?, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) '
            'RETURNING "ModelID"',
            (
                model_name,
                version,
                model_path,
                float(report["test_accuracy"]),
                float(report["parasitized_precision"]),
                float(report["parasitized_recall"]),
                float(report["parasitized_f1"]),
            ),
        )
        model_id = cursor.fetchone()[0]
        connection.commit()

    return model_id


def get_mobilenetv2_model_id():
    model_name = "MobileNetV2"
    version = "1.0"
    model_path = str(CHECKPOINT_PATH)

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "ModelID" FROM dbo."AIModels" WHERE "ModelName"=? AND "Version"=? AND "ModelPath"=?',
            (model_name, version, model_path),
        )
        row = cursor.fetchone()

    return row[0] if row else ensure_mobilenetv2_model()


def get_history_page(user_id: int, search="", prediction="", date_from=None, date_to=None, sort="desc", page=1, page_size=10):
    where = ['h."UserID" = ?', 'h."Status" = \'success\'']
    params = [user_id]

    if search:
        where.append('CAST(h."AnalysisID" AS varchar(20)) ILIKE ?')
        pattern = f"%{search}%"
        params.append(pattern)
    if prediction:
        where.append('h."Prediction" = ?')
        params.append(prediction)
    if date_from:
        where.append('h."AnalyzedAt" >= ?')
        params.append(date_from.replace(tzinfo=None) if getattr(date_from, "tzinfo", None) else date_from)
    if date_to:
        where.append('h."AnalyzedAt" < ?')
        params.append(date_to.replace(tzinfo=None) if getattr(date_to, "tzinfo", None) else date_to)

    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size

    with get_connection() as connection:
        cursor = connection.cursor()
        counts = cursor.execute(
            "SELECT COUNT(*), "
            'SUM(CASE WHEN h."Prediction"=\'Parasitized\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN h."Prediction"=\'Uninfected\' THEN 1 ELSE 0 END) '
            f'FROM dbo."AnalysisHistory" h WHERE {where_sql}',
            tuple(params),
        ).fetchone()
        total, parasitized, uninfected = (value or 0 for value in counts)

        cursor.execute(
            'SELECT h."AnalysisID",h."UserID",'
            'h."ImageName",h."ImagePath",h."Prediction",h."Confidence",h."ParasitizedProbability",'
            'h."UninfectedProbability",h."ModelName",h."AnalyzedAt",h."AccountName",h."AccountEmail",h."Status",'
            'm."Version" AS "ModelVersion" '
            'FROM dbo."AnalysisHistory" h '
            'LEFT JOIN dbo."AIModels" m ON m."ModelID"=h."ModelID" '
            f"WHERE {where_sql} "
            'ORDER BY h."AnalyzedAt" ' + ("ASC" if sort == "asc" else "DESC") + " OFFSET ? LIMIT ?",
            tuple(params + [offset, page_size]),
        )
        result = [row_to_dict(cursor, row) for row in cursor.fetchall()]

    return {"total": total, "parasitized": parasitized, "uninfected": uninfected,
            "page": page, "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
            "items": result}


def get_analysis_detail(user_id: int, analysis_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT h."AnalysisID",h."UserID",'
            'h."ImageName",h."ImagePath",h."Prediction",h."Confidence",h."ParasitizedProbability",'
            'h."UninfectedProbability",h."ModelName",h."AnalyzedAt",h."AccountName",h."AccountEmail",h."Status",'
            'm."Version" AS "ModelVersion" '
            'FROM dbo."AnalysisHistory" h '
            'LEFT JOIN dbo."AIModels" m ON m."ModelID"=h."ModelID" '
            'WHERE h."AnalysisID"=? AND h."UserID"=?',
            (analysis_id, user_id),
        )
        row = cursor.fetchone()
    return row_to_dict(cursor, row) if row else None


def get_doctor_profile_by_user_id(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT 1 FROM information_schema.tables WHERE table_schema='dbo' AND table_name='DoctorProfiles'"
        )
        if cursor.fetchone() is None:
            return None
        cursor.execute(
            'SELECT "DoctorID", "UserID", "FullName", "Specialization", "Qualification", "Workplace", '
            '"YearsOfExperience", "Biography", "AvatarUrl", "VerificationStatus", "VerifiedBy", '
            '"VerifiedAt", "VerificationNote", "IsDemo", "IsActive", "CreatedAt", "UpdatedAt" '
            'FROM dbo."DoctorProfiles" WHERE "UserID" = ?',
            (user_id,),
        )
        row = cursor.fetchone()
    return row_to_dict(cursor, row) if row else None


def get_doctor_overview_counts(user_id: int, doctor_id: int | None):
    counts = {
        "pending_reviews": 0,
        "in_review_count": 0,
        "completed_reviews": 0,
        "active_shares": 0,
        "unread_notifications": 0,
    }
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM dbo."Notifications" WHERE "UserID" = ? AND "IsRead" = 0',
            (user_id,),
        )
        counts["unread_notifications"] = int(cursor.fetchone()[0] or 0)
        if doctor_id is not None:
            cursor.execute(
                "SELECT "
                'SUM(CASE WHEN "Status" = \'PENDING\' THEN 1 ELSE 0 END), '
                'SUM(CASE WHEN "Status" = \'IN_REVIEW\' THEN 1 ELSE 0 END), '
                'SUM(CASE WHEN "Status" = \'COMPLETED\' THEN 1 ELSE 0 END) '
                'FROM dbo."ReviewRequests" WHERE "DoctorID" = ?',
                (doctor_id,),
            )
            row = cursor.fetchone()
            if row:
                counts["pending_reviews"] = int(row[0] or 0)
                counts["in_review_count"] = int(row[1] or 0)
                counts["completed_reviews"] = int(row[2] or 0)

            cursor.execute(
                'SELECT COUNT(*) FROM dbo."AnalysisShares" '
                'WHERE "DoctorID" = ? AND "IsActive" = 1 AND "RevokedAt" IS NULL '
                'AND ("ExpiresAt" IS NULL OR "ExpiresAt" > (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                (doctor_id,),
            )
            counts["active_shares"] = int(cursor.fetchone()[0] or 0)
    return counts


def get_user_portal_overview(user_id: int):
    stats = get_statistics(user_id)
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT COUNT(*) FROM dbo."ReviewRequests" WHERE "UserID" = ?',
            (user_id,),
        )
        review_requests_count = int(cursor.fetchone()[0] or 0)
        cursor.execute(
            'SELECT COUNT(*) FROM dbo."Notifications" WHERE "UserID" = ? AND "IsRead" = 0',
            (user_id,),
        )
        unread_notifications = int(cursor.fetchone()[0] or 0)
    return {
        **stats,
        "review_requests_count": review_requests_count,
        "unread_notifications": unread_notifications,
    }
