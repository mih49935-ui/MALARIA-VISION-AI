from fastapi import APIRouter, Depends, HTTPException, Query
from datetime import date
import uuid

from db import get_connection
from schemas import PatientCreateRequest, PatientUpdateRequest
from security import get_current_user
from audit_service import write_audit_log


router = APIRouter(prefix="/api/patients", tags=["Patients"])


def _normalize_gender(value):
    if value is None:
        return None
    value = value.strip()
    if not value:
        return None
    if value.lower() in {"male", "nam", "m"}:
        return "Nam"
    if value.lower() in {"female", "nu", "nữ", "f"}:
        return "Nữ"
    if value.lower() in {"other", "khác", "khac"}:
        return "Khác"
    raise HTTPException(status_code=400, detail="Giới tính không hợp lệ")


def _patient_dict(row, cursor):
    values = dict(zip([column[0] for column in cursor.description], row))
    dob = values.get("DateOfBirth")
    created = values.get("CreatedAt")
    updated = values.get("UpdatedAt")
    today = date.today()
    age = None
    if dob:
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    return {
        "patient_id": values["PatientID"],
        "patient_code": values["PatientCode"],
        "full_name": values["FullName"],
        "date_of_birth": dob.isoformat() if dob else None,
        "gender": values.get("Gender"),
        "phone": values.get("Phone"),
        "address": values.get("Address"),
        "notes": values.get("Notes"),
        "is_active": bool(values["IsActive"]),
        "created_at": created.isoformat() if created else None,
        "updated_at": updated.isoformat() if updated else None,
        "analysis_count": values.get("AnalysisCount", 0),
        "age": age,
    }


def _owned_patient(cursor, patient_id: int, user_id: int):
    cursor.execute(
        "SELECT PatientID FROM dbo.Patients WHERE PatientID=? AND UserID=?",
        (patient_id, user_id),
    )
    return cursor.fetchone()


def _generate_patient_code(cursor, user_id: int):
    while True:
        code = f"BN-{date.today().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        cursor.execute("SELECT PatientID FROM dbo.Patients WHERE UserID=? AND PatientCode=?", (user_id, code))
        if not cursor.fetchone():
            return code


@router.get("")
def list_patients(
    search: str = Query("", max_length=200),
    gender: str = Query(""),
    status: str = Query("all"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user=Depends(get_current_user),
):
    user_id = current_user["UserID"]
    search = search.strip()
    gender = gender.strip()
    if status not in {"all", "active", "archived"}:
        raise HTTPException(status_code=400, detail="Trạng thái lọc không hợp lệ")

    where = ["p.UserID=?"]
    params = [user_id]
    if search:
        where.append("(p.PatientCode LIKE ? OR p.FullName LIKE ? OR p.Phone LIKE ?)")
        pattern = f"%{search}%"
        params.extend([pattern, pattern, pattern])
    if gender:
        where.append("p.Gender=?")
        params.append(_normalize_gender(gender))
    if status == "active":
        where.append("p.IsActive=1")
    elif status == "archived":
        where.append("p.IsActive=0")

    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            f"SELECT COUNT(*) FROM dbo.Patients p WHERE {where_sql}",
            tuple(params),
        )
        total = cursor.fetchone()[0]
        cursor.execute(
            "SELECT COUNT(DISTINCT p.PatientID) "
            "FROM dbo.Patients p JOIN dbo.AnalysisHistory a ON a.PatientID=p.PatientID AND a.Status='success' "
            f"WHERE {where_sql}",
            tuple(params),
        )
        patients_with_history = cursor.fetchone()[0]
        cursor.execute(
            "SELECT p.PatientID,p.PatientCode,p.FullName,p.DateOfBirth,p.Gender,p.Phone,p.Address,p.Notes,"
            "p.UserID,p.CreatedAt,p.UpdatedAt,p.IsActive,COUNT(a.AnalysisID) AS AnalysisCount "
            "FROM dbo.Patients p LEFT JOIN dbo.AnalysisHistory a ON a.PatientID=p.PatientID AND a.Status='success' "
            f"WHERE {where_sql} "
            "GROUP BY p.PatientID,p.PatientCode,p.FullName,p.DateOfBirth,p.Gender,p.Phone,p.Address,p.Notes,p.UserID,p.CreatedAt,p.UpdatedAt,p.IsActive "
            "ORDER BY p.UpdatedAt DESC,p.PatientID DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
            tuple(params + [offset, page_size]),
        )
        rows = cursor.fetchall()

    items = [_patient_dict(row, cursor) for row in rows]
    return {"total": total, "page": page, "page_size": page_size, "pages": (total + page_size - 1) // page_size, "patients_with_history": patients_with_history, "items": items}


@router.get("/{patient_id}")
def get_patient(patient_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT p.PatientID,p.PatientCode,p.FullName,p.DateOfBirth,p.Gender,p.Phone,p.Address,p.Notes,"
            "p.UserID,p.CreatedAt,p.UpdatedAt,p.IsActive,COUNT(a.AnalysisID) AS AnalysisCount "
            "FROM dbo.Patients p LEFT JOIN dbo.AnalysisHistory a ON a.PatientID=p.PatientID AND a.Status='success' "
            "WHERE p.PatientID=? AND p.UserID=? "
            "GROUP BY p.PatientID,p.PatientCode,p.FullName,p.DateOfBirth,p.Gender,p.Phone,p.Address,p.Notes,p.UserID,p.CreatedAt,p.UpdatedAt,p.IsActive",
            (patient_id, user_id),
        )
        row = cursor.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
    return _patient_dict(row, cursor)


@router.post("", status_code=201)
def create_patient(data: PatientCreateRequest, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    code = data.patient_code.strip()
    name = data.full_name.strip()
    gender = _normalize_gender(data.gender)
    with get_connection() as connection:
        cursor = connection.cursor()
        if not code:
            code = _generate_patient_code(cursor, user_id)
        cursor.execute("SELECT PatientID FROM dbo.Patients WHERE UserID=? AND PatientCode=?", (user_id, code))
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Mã bệnh nhân đã tồn tại trong tài khoản")
        cursor.execute(
            "INSERT INTO dbo.Patients (PatientCode,FullName,DateOfBirth,Gender,Phone,Address,Notes,UserID,CreatedAt,UpdatedAt,IsActive) "
            "OUTPUT INSERTED.PatientID,INSERTED.PatientCode,INSERTED.FullName,INSERTED.DateOfBirth,INSERTED.Gender,INSERTED.Phone,INSERTED.Address,INSERTED.Notes,INSERTED.UserID,INSERTED.CreatedAt,INSERTED.UpdatedAt,INSERTED.IsActive,0 "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, SYSUTCDATETIME(), SYSUTCDATETIME(), 1)",
            (code, name, data.date_of_birth, gender, data.phone, data.address, data.notes, user_id),
        )
        row = cursor.fetchone()
        connection.commit()
        write_audit_log(user_id, "CREATE_PATIENT", "PatientManagement", f"Tạo hồ sơ bệnh nhân #{row[0]}", "Success")
    return _patient_dict(row, cursor)


@router.put("/{patient_id}")
def update_patient(patient_id: int, data: PatientUpdateRequest, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    code = data.patient_code.strip()
    name = data.full_name.strip()
    if not code:
        raise HTTPException(status_code=400, detail="Mã bệnh nhân không được để trống")
    gender = _normalize_gender(data.gender)
    with get_connection() as connection:
        cursor = connection.cursor()
        if not _owned_patient(cursor, patient_id, user_id):
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
        cursor.execute(
            "SELECT PatientID FROM dbo.Patients WHERE UserID=? AND PatientCode=? AND PatientID<>?",
            (user_id, code, patient_id),
        )
        if cursor.fetchone():
            raise HTTPException(status_code=400, detail="Mã bệnh nhân đã tồn tại trong tài khoản")
        cursor.execute(
            "UPDATE dbo.Patients SET PatientCode=?,FullName=?,DateOfBirth=?,Gender=?,Phone=?,Address=?,Notes=?,UpdatedAt=SYSUTCDATETIME() "
            "WHERE PatientID=? AND UserID=?",
            (code, name, data.date_of_birth, gender, data.phone, data.address, data.notes, patient_id, user_id),
        )
        connection.commit()
        write_audit_log(user_id, "UPDATE_PATIENT", "PatientManagement", f"Cập nhật hồ sơ bệnh nhân #{patient_id}", "Success")
    return get_patient(patient_id, current_user)


@router.delete("/{patient_id}")
def archive_patient(patient_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        if not _owned_patient(cursor, patient_id, user_id):
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
        cursor.execute("UPDATE dbo.Patients SET IsActive=0,UpdatedAt=SYSUTCDATETIME() WHERE PatientID=? AND UserID=?", (patient_id, user_id))
        connection.commit()
        write_audit_log(user_id, "ARCHIVE_PATIENT", "PatientManagement", f"Lưu trữ hồ sơ bệnh nhân #{patient_id}", "Success")
    return {"archived": True, "patient_id": patient_id}


@router.post("/{patient_id}/restore")
def restore_patient(patient_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        if not _owned_patient(cursor, patient_id, user_id):
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
        cursor.execute(
            "UPDATE dbo.Patients SET IsActive=1,UpdatedAt=SYSUTCDATETIME() WHERE PatientID=? AND UserID=?",
            (patient_id, user_id),
        )
        connection.commit()
        write_audit_log(user_id, "RESTORE_PATIENT", "PatientManagement", f"Khôi phục hồ sơ bệnh nhân #{patient_id}", "Success")
    return {"restored": True, "patient_id": patient_id}


@router.get("/{patient_id}/history")
def patient_history(patient_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        if not _owned_patient(cursor, patient_id, user_id):
            raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ bệnh nhân")
        cursor.execute(
            "SELECT AnalysisID,Prediction,Confidence,ParasitizedProbability,UninfectedProbability,AnalyzedAt,ImageName,PatientAge,PatientGender,SampleDate,Status "
            "FROM dbo.AnalysisHistory WHERE PatientID=? AND UserID=? AND Status='success' ORDER BY AnalyzedAt DESC",
            (patient_id, user_id),
        )
        rows = cursor.fetchall()
    history = []
    for row in rows:
        history.append({
            "analysis_id": row[0], "prediction": row[1], "confidence": row[2],
            "parasitized_probability": row[3], "uninfected_probability": row[4],
            "analyzed_at": row[5].isoformat() if row[5] else None, "filename": row[6],
            "patient_age": row[7], "patient_gender": row[8], "sample_date": row[9], "status": row[10],
        })
    return {"total": len(history), "history": history}
