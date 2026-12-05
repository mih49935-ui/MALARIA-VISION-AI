import os
from contextlib import contextmanager
import json
from pathlib import Path

import pyodbc
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().with_name(".env"))

DB_SERVER = os.getenv("DB_SERVER")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

if not all((DB_SERVER, DB_NAME, DB_USER, DB_PASSWORD)):
    raise RuntimeError("Thieu cau hinh SQL Server trong .env")

CONNECTION_STRING = (
    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
    f"SERVER={DB_SERVER};DATABASE={DB_NAME};UID={DB_USER};PWD={DB_PASSWORD};"
    "Encrypt=yes;TrustServerCertificate=yes;Connection Timeout=10"
)


@contextmanager
def get_connection():
    connection = pyodbc.connect(CONNECTION_STRING)
    try:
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
            ") OUTPUT INSERTED.AnalysisID VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'success', ?)",
            (
                record["UserID"], record["ModelID"], record["ImageName"], record["ImagePath"],
                record["Prediction"], record["Confidence"], record["AnalyzedAt"], record["PatientCode"],
                record["PatientName"], record["PatientAge"], record["PatientGender"], record["SampleDate"],
                record["AccountName"], record["AccountEmail"], record["ParasitizedProbability"],
                record["UninfectedProbability"], record["ModelName"], record.get("PatientID"),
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
            "PatientCode, PatientName, PatientAge, PatientGender, SampleDate, AccountName, AccountEmail, "
            "ParasitizedProbability, UninfectedProbability, ModelName, Status, PatientID "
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
    with get_connection() as connection:
        cursor = connection.cursor()
        if start_utc is None:
            cursor.execute(
                "SELECT Prediction, AnalyzedAt FROM dbo.AnalysisHistory "
                "WHERE UserID = ? AND Status='success'",
                (user_id,),
            )
        else:
            cursor.execute(
                "SELECT Prediction, AnalyzedAt FROM dbo.AnalysisHistory "
                "WHERE UserID = ? AND Status='success' AND AnalyzedAt >= ?",
                (user_id, start_utc),
            )
        return cursor.fetchall()


def register_model_mobilenetv2(model_path: str, model_name: str):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO dbo.Models (ModelName, ModelPath, CreatedAt) "
            "OUTPUT INSERTED.ModelID VALUES (?, ?, SYSUTCDATETIME())",
            (model_name, model_path),
        )
        model_id = cursor.fetchone()[0]
        connection.commit()

    return model_id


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
        cursor.execute(
            "SELECT ModelID FROM dbo.AIModels WHERE ModelName=? AND Version=? AND ModelPath=?",
            (model_name, version, model_path),
        )
        existing = cursor.fetchone()

        if existing:
            model_id = existing[0]
            cursor.execute(
                "UPDATE dbo.AIModels SET Accuracy=?, PrecisionScore=?, RecallScore=?, F1Score=? "
                "WHERE ModelID=?",
                (
                    float(report["test_accuracy"]),
                    float(report["parasitized_precision"]),
                    float(report["parasitized_recall"]),
                    float(report["parasitized_f1"]),
                    model_id,
                ),
            )
        else:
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

        cursor.execute(
            "UPDATE dbo.AnalysisHistory SET ModelID=? "
            "WHERE ModelID IS NULL AND Status='success' AND ModelName=?",
            (model_id, model_name),
        )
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

    if not row:
        raise RuntimeError("Chưa đăng ký mô hình MobileNetV2 trong AIModels")
    return row[0]


def get_owned_patient(user_id: int, patient_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT PatientID,PatientCode,FullName,DateOfBirth,Gender,Phone,Address,Notes,IsActive "
            "FROM dbo.Patients WHERE PatientID=? AND UserID=?",
            (patient_id, user_id),
        )
        row = cursor.fetchone()
    return row_to_dict(cursor, row) if row else None


def get_history_page(user_id: int, search="", gender="", prediction="", date_from=None, date_to=None, sort="desc", page=1, page_size=10):
    where = ["h.UserID = ?", "h.Status = 'success'"]
    params = [user_id]

    if search:
        where.append("(CAST(h.AnalysisID AS varchar(20)) LIKE ? OR h.PatientCode LIKE ? OR h.PatientName LIKE ?)")
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern])
    if gender:
        where.append("h.PatientGender = ?")
        params.append(gender)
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
        cursor.execute(f"SELECT COUNT(*) FROM dbo.AnalysisHistory h WHERE {where_sql}", tuple(params))
        total = cursor.fetchone()[0]

        cursor.execute(
            "SELECT h.AnalysisID,h.UserID,h.PatientID,h.PatientCode,h.PatientName,h.PatientAge,h.PatientGender,"
            "h.SampleDate,h.ImageName,h.ImagePath,h.Prediction,h.Confidence,h.ParasitizedProbability,"
            "h.UninfectedProbability,h.ModelName,h.AnalyzedAt,h.AccountName,h.AccountEmail,h.Status,"
            "m.Version AS ModelVersion "
            "FROM dbo.AnalysisHistory h "
            "LEFT JOIN dbo.AIModels m ON m.ModelID=h.ModelID "
            f"WHERE {where_sql} "
            "ORDER BY h.AnalyzedAt " + ("ASC" if sort == "asc" else "DESC") + " OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            tuple(params + [offset, page_size]),
        )
        rows = cursor.fetchall()

    result = []
    for row in rows:
        values = dict(zip([column[0] for column in cursor.description], row))
        result.append(values)

    parasitized = 0
    uninfected = 0
    if total:
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "SELECT "
                "SUM(CASE WHEN h.Prediction='Parasitized' THEN 1 ELSE 0 END),"
                "SUM(CASE WHEN h.Prediction='Uninfected' THEN 1 ELSE 0 END) "
                f"FROM dbo.AnalysisHistory h WHERE {where_sql}",
                tuple(params),
            )
            counts = cursor.fetchone()
            parasitized = counts[0] or 0
            uninfected = counts[1] or 0

    return {"total": total, "parasitized": parasitized, "uninfected": uninfected,
            "page": page, "page_size": page_size,
            "pages": (total + page_size - 1) // page_size,
            "items": result}


def get_analysis_detail(user_id: int, analysis_id: int):
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT h.AnalysisID,h.UserID,h.PatientID,h.PatientCode,h.PatientName,h.PatientAge,h.PatientGender,"
            "h.SampleDate,h.ImageName,h.ImagePath,h.Prediction,h.Confidence,h.ParasitizedProbability,"
            "h.UninfectedProbability,h.ModelName,h.AnalyzedAt,h.AccountName,h.AccountEmail,h.Status,"
            "m.Version AS ModelVersion,p.FullName AS LinkedPatientName,p.DateOfBirth,p.Phone,p.Address "
            "FROM dbo.AnalysisHistory h "
            "LEFT JOIN dbo.AIModels m ON m.ModelID=h.ModelID "
            "LEFT JOIN dbo.Patients p ON p.PatientID=h.PatientID AND p.UserID=h.UserID "
            "WHERE h.AnalysisID=? AND h.UserID=?",
            (analysis_id, user_id),
        )
        row = cursor.fetchone()
    return dict(zip([column[0] for column in cursor.description], row)) if row else None