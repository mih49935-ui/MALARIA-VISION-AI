import os
from contextlib import contextmanager
import json
from pathlib import Path

import pyodbc
from dotenv import load_dotenv
import runtime_environment


if os.getenv("APP_ENV", "local") == "local":
    load_dotenv(Path(__file__).resolve().with_name(".env"))

DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")


def _local_runtime_password():
    """Read the Windows user-bound credential without exposing it in the environment."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

    encrypted = Path(__file__).with_name(".env.sql-runtime.dpapi").read_bytes()
    buffer = ctypes.create_string_buffer(encrypted)
    source = Blob(len(encrypted), ctypes.addressof(buffer))
    result = Blob()
    if not ctypes.windll.crypt32.CryptUnprotectData(
        ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)
    ):
        raise RuntimeError("Cannot unlock the local SQL credential for this Windows user")
    try:
        return ctypes.string_at(result.data, result.size).decode("ascii")
    finally:
        ctypes.memset(result.data, 0, result.size)
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(result.data))


APP_ENV = os.getenv("APP_ENV", "local")
if APP_ENV not in ("local", "production"):
    raise RuntimeError("Invalid APP_ENV")
HOSTED = APP_ENV == "production"

if DB_NAME and DB_NAME.casefold() == "malariaai_db":
    if DB_USER != "malaria_backend_runtime":
        raise RuntimeError("MalariaAI_DB requires the application login")
    DB_PASSWORD = os.getenv("DB_PASSWORD") if HOSTED else _local_runtime_password()
else:
    DB_PASSWORD = os.getenv("DB_PASSWORD")

if not all((DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD)):
    raise RuntimeError("Thieu cau hinh SQL Server trong .env")

if any(";" in field for field in (DB_SERVER, DB_NAME, DB_USER)):
    raise RuntimeError("Invalid SQL connection settings")
if HOSTED and DB_USER != "malaria_backend_runtime":
    raise RuntimeError("Hosted SQL requires the application login")
_local = DB_SERVER.split("\\")[0].split(",")[0].lower() in {
    ".", "localhost", "127.0.0.1", os.getenv("COMPUTERNAME", "").lower() or "localhost"
}
_driver = 18 if HOSTED else 17
_connect_timeout = max(5, min(60, int(os.getenv("DB_CONNECT_TIMEOUT", "10"))))
CONNECTION_STRING = (
    f"DRIVER={{ODBC Driver {_driver} for SQL Server}};"
    f"SERVER={DB_SERVER};DATABASE={DB_NAME};UID={DB_USER};PWD={{" + DB_PASSWORD.replace("}", "}}") + "};"
    f"Encrypt=yes;TrustServerCertificate={'yes' if _local and not HOSTED else 'no'};Connection Timeout={_connect_timeout}"
)


@contextmanager
def get_connection():
    connection = pyodbc.connect(CONNECTION_STRING)
    try:
        if runtime_environment.DEMO_MODE:
            with connection.cursor() as cursor:
                identity = tuple(cursor.execute("SELECT DB_NAME(), ORIGINAL_LOGIN()").fetchone())
                if identity != (runtime_environment.DEMO_DB, runtime_environment.DEMO_SQL_LOGIN):
                    raise RuntimeError("DEMO may only connect to MalariaAI_DB_DEMO")
            connection.rollback()
        yield connection
    finally:
        connection.close()


def test_db_connection():
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT 1 AS Result; SELECT DB_NAME() AS DatabaseName;")
        cursor.fetchone()
        cursor.nextset()
        database_name = cursor.fetchone()[0]

    return {
        "status": "success",
        "message": "Ket noi SQL Server thanh cong",
        "database": database_name,
    }


def get_user_by_id(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT UserID, FullName, Email, PasswordHash, Role, IsActive, CreatedAt, "
            "COALESCE(UpdatedAt, CreatedAt) AS UpdatedAt, LastLoginAt "
            "FROM dbo.Users WHERE UserID = ?",
            (user_id,),
        )
        row = cursor.fetchone()

    return row_to_dict(cursor, row) if row else None


def get_user_by_email(email: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT UserID, FullName, Email, PasswordHash, Role, IsActive, CreatedAt, "
            "COALESCE(UpdatedAt, CreatedAt) AS UpdatedAt, LastLoginAt "
            "FROM dbo.Users WHERE LOWER(Email) = LOWER(?)",
            (email,),
        )
        row = cursor.fetchone()

    return row_to_dict(cursor, row) if row else None


def row_to_dict(cursor, row):
    if row is None:
        return None
    return {cursor.description[index][0]: value for index, value in enumerate(row)}


def create_user(full_name: str, email: str, password_hash: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO dbo.Users (FullName, Email, PasswordHash, Role, IsActive, CreatedAt) "
            "OUTPUT INSERTED.UserID, INSERTED.FullName, INSERTED.Email, INSERTED.PasswordHash, "
            "INSERTED.Role, INSERTED.IsActive, INSERTED.CreatedAt, INSERTED.LastLoginAt "
            "VALUES (?, ?, ?, 'User', 1, SYSUTCDATETIME())",
            (full_name, email, password_hash),
        )
        row = cursor.fetchone()
        connection.commit()

    return row_to_dict(cursor, row)


def update_user_profile(user_id: int, full_name: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE dbo.Users SET FullName = ?, UpdatedAt = SYSUTCDATETIME() WHERE UserID = ?",
            (full_name, user_id),
        )
        connection.commit()


def update_user_password(user_id: int, password_hash: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE dbo.Users SET PasswordHash = ?, UpdatedAt = SYSUTCDATETIME() WHERE UserID = ?",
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
            "UPDATE dbo.Users SET LastLoginAt=SYSUTCDATETIME(), UpdatedAt=SYSUTCDATETIME() WHERE UserID=?",
            (user_id,),
        )
        updated = cursor.rowcount
        connection.commit()
    if updated != 1:
        raise RuntimeError("Khong cap nhat duoc LastLoginAt")


def insert_analysis(record: dict):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO dbo.AnalysisHistory ("
            "UserID, ModelID, ImageName, ImagePath, Prediction, Confidence, AnalyzedAt, "
            "PatientCode, PatientName, PatientAge, PatientGender, SampleDate, AccountName, AccountEmail, "
            "ParasitizedProbability, UninfectedProbability, ModelName, Status, PatientID "
            ") OUTPUT INSERTED.AnalysisID VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL, NULL, NULL, NULL, ?, ?, ?, ?, ?, 'success', NULL)",
            (
                record["UserID"], record["ModelID"], record["ImageName"], record["ImagePath"],
                record["Prediction"], record["Confidence"], record["AnalyzedAt"],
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
            "SELECT TOP (?) AnalysisID, UserID, ImageName, Prediction, Confidence, AnalyzedAt, "
            "AccountName, AccountEmail, "
            "ParasitizedProbability, UninfectedProbability, ModelName, Status "
            "FROM dbo.AnalysisHistory WHERE UserID = ? AND Status = 'success' "
            "ORDER BY AnalyzedAt DESC",
            (limit, user_id),
        )
        rows = cursor.fetchall()

    result = []
    for row in rows:
        values = dict(zip([column[0] for column in cursor.description], row))
        result.append(values)
    return result


def clear_history(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE g FROM dbo.GradCAMResults g "
            "INNER JOIN dbo.AnalysisHistory h ON h.AnalysisID=g.AnalysisID "
            "WHERE h.UserID=?",
            (user_id,),
        )
        cursor.execute("DELETE FROM dbo.AnalysisHistory WHERE UserID = ?", (user_id,))
        deleted = cursor.rowcount
        connection.commit()
    return deleted


def get_statistics(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT COUNT(*), "
            "SUM(CASE WHEN Prediction='Parasitized' THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN Prediction='Uninfected' THEN 1 ELSE 0 END) "
            "FROM dbo.AnalysisHistory WHERE UserID = ? AND Status='success'",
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
        SELECT local_day, prediction_label, COUNT_BIG(*) AS analysis_count
        FROM (
            SELECT CONVERT(date, DATEADD(hour, 7, AnalyzedAt)) AS local_day,
                Prediction COLLATE Latin1_General_100_BIN2 AS prediction_label,
                DATALENGTH(Prediction) AS label_bytes
            FROM dbo.AnalysisHistory
            WHERE UserID = ? AND Status = 'success' AND AnalyzedAt IS NOT NULL
    """
    parameters = [user_id]
    if start_utc is not None:
        query += " AND AnalyzedAt >= ?"
        parameters.append(start_utc)
    query += ") AS analyses GROUP BY local_day, prediction_label, label_bytes"
    with get_connection() as connection:
        cursor = connection.cursor()
        return cursor.execute(query, parameters).fetchall()


def update_analysis_with_model_id(analysis_id: int, model_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE dbo.AnalysisHistory SET ModelID = ? WHERE AnalysisID = ?",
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
        lock_result = cursor.execute(
            "DECLARE @lock_result int; "
            "EXEC @lock_result = sys.sp_getapplock "
            "@Resource=N'MALARIA_VISION_AI:MobileNetV2:1.0:registration', "
            "@LockMode=N'Exclusive', @LockOwner=N'Transaction', "
            "@LockTimeout=15000, @DbPrincipal=N'public'; "
            "SELECT @lock_result"
        ).fetchval()
        if lock_result is None or lock_result < 0:
            raise RuntimeError("Cannot acquire the MobileNetV2 registration lock")

        cursor.execute(
            "SELECT ModelID FROM dbo.AIModels WITH (UPDLOCK,HOLDLOCK) WHERE ModelName=? AND Version=? AND ModelPath=?",
            (model_name, version, model_path),
        )
        existing = cursor.fetchone()

        if existing:
            return existing[0]

        cursor.execute(
            "INSERT INTO dbo.AIModels "
            "(ModelName, Version, ModelPath, Accuracy, PrecisionScore, RecallScore, F1Score, CreatedAt) "
            "OUTPUT INSERTED.ModelID "
            "VALUES (?, ?, ?, ?, ?, ?, ?, SYSUTCDATETIME())",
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
            "SELECT ModelID FROM dbo.AIModels WHERE ModelName=? AND Version=? AND ModelPath=?",
            (model_name, version, model_path),
        )
        row = cursor.fetchone()

    # First actual use registers the checkpoint. Startup never backfills history.
    return row[0] if row else ensure_mobilenetv2_model()


def get_history_page(user_id: int, search="", prediction="", date_from=None, date_to=None, sort="desc", page=1, page_size=10):
    where = ["h.UserID = ?", "h.Status = 'success'"]
    params = [user_id]

    if search:
        where.append("CAST(h.AnalysisID AS varchar(20)) LIKE ?")
        pattern = f"%{search}%"
        params.append(pattern)
    if prediction:
        where.append("h.Prediction = ?")
        params.append(prediction)
    if date_from:
        where.append("h.AnalyzedAt >= ?")
        params.append(date_from)
    if date_to:
        where.append("h.AnalyzedAt < ?")
        params.append(date_to)

    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size

    with get_connection() as connection:
        cursor = connection.cursor()
        counts = cursor.execute(
            "SELECT COUNT(*), "
            "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END), "
            "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) "
            f"FROM dbo.AnalysisHistory h WHERE {where_sql}",
            tuple(params),
        ).fetchone()
        total, parasitized, uninfected = (value or 0 for value in counts)

        cursor.execute(
            "SELECT h.AnalysisID,h.UserID,"
            "h.ImageName,h.ImagePath,h.Prediction,h.Confidence,h.ParasitizedProbability,"
            "h.UninfectedProbability,h.ModelName,h.AnalyzedAt,h.AccountName,h.AccountEmail,h.Status,"
            "m.Version AS ModelVersion "
            "FROM dbo.AnalysisHistory h "
            "LEFT JOIN dbo.AIModels m ON m.ModelID=h.ModelID "
            f"WHERE {where_sql} "
            "ORDER BY h.AnalyzedAt " + ("ASC" if sort == "asc" else "DESC") + " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            tuple(params + [offset, page_size]),
        )
        columns = [column[0] for column in cursor.description]
        result = [dict(zip(columns, row)) for row in cursor.fetchall()]

    return {"total": total, "parasitized": parasitized, "uninfected": uninfected,
            "page": page, "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
            "items": result}


def get_analysis_detail(user_id: int, analysis_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT h.AnalysisID,h.UserID,"
            "h.ImageName,h.ImagePath,h.Prediction,h.Confidence,h.ParasitizedProbability,"
            "h.UninfectedProbability,h.ModelName,h.AnalyzedAt,h.AccountName,h.AccountEmail,h.Status,"
            "m.Version AS ModelVersion "
            "FROM dbo.AnalysisHistory h "
            "LEFT JOIN dbo.AIModels m ON m.ModelID=h.ModelID "
            "WHERE h.AnalysisID=? AND h.UserID=?",
            (analysis_id, user_id),
        )
        row = cursor.fetchone()
    return dict(zip([column[0] for column in cursor.description], row)) if row else None


def get_doctor_profile_by_user_id(user_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT OBJECT_ID(N'dbo.DoctorProfiles', N'U')")
        if cursor.fetchone()[0] is None:
            return None
        cursor.execute(
            "SELECT DoctorID, UserID, FullName, Specialization, Qualification, Workplace, "
            "YearsOfExperience, Biography, AvatarUrl, VerificationStatus, VerifiedBy, "
            "VerifiedAt, VerificationNote, IsDemo, IsActive, CreatedAt, UpdatedAt "
            "FROM dbo.DoctorProfiles WHERE UserID = ?",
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
            "SELECT COUNT(*) FROM dbo.Notifications WHERE UserID = ? AND IsRead = 0",
            (user_id,),
        )
        counts["unread_notifications"] = int(cursor.fetchone()[0] or 0)
        if doctor_id is not None:
            cursor.execute(
                "SELECT "
                "SUM(CASE WHEN Status = 'PENDING' THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN Status = 'IN_REVIEW' THEN 1 ELSE 0 END), "
                "SUM(CASE WHEN Status = 'COMPLETED' THEN 1 ELSE 0 END) "
                "FROM dbo.ReviewRequests WHERE DoctorID = ?",
                (doctor_id,),
            )
            row = cursor.fetchone()
            if row:
                counts["pending_reviews"] = int(row[0] or 0)
                counts["in_review_count"] = int(row[1] or 0)
                counts["completed_reviews"] = int(row[2] or 0)

            cursor.execute(
                "SELECT COUNT(*) FROM dbo.AnalysisShares "
                "WHERE DoctorID = ? AND IsActive = 1 AND RevokedAt IS NULL "
                "AND (ExpiresAt IS NULL OR ExpiresAt > SYSUTCDATETIME())",
                (doctor_id,),
            )
            counts["active_shares"] = int(cursor.fetchone()[0] or 0)
    return counts


def get_user_portal_overview(user_id: int):
    stats = get_statistics(user_id)
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT COUNT(*) FROM dbo.ReviewRequests WHERE UserID = ?",
            (user_id,),
        )
        review_requests_count = int(cursor.fetchone()[0] or 0)
        cursor.execute(
            "SELECT COUNT(*) FROM dbo.Notifications WHERE UserID = ? AND IsRead = 0",
            (user_id,),
        )
        unread_notifications = int(cursor.fetchone()[0] or 0)
    return {
        **stats,
        "review_requests_count": review_requests_count,
        "unread_notifications": unread_notifications,
    }
