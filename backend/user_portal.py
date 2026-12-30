from datetime import datetime, timedelta
from notification_service import CANCELLATION_CONFIRMED, notify_user
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict

from db import DBIntegrityError, get_connection, get_user_portal_overview
import runtime_environment
from security import require_user
from rate_limits import RollingLimit


router = APIRouter(prefix="/api/user", tags=["User Workspace"])
review_submission_limit = RollingLimit(30, 60)


class CreateReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    analysis_id: int = Field(ge=1)
    doctor_id: int = Field(ge=1)
    title: str = Field(min_length=3, max_length=250)
    description: str = Field(default="", max_length=5000)
    additional_note: str = Field(default="", max_length=2000)
    consent_shared: bool


class CancelReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    reason: str = Field(min_length=3, max_length=1000)


@router.get("/dashboard/overview")
def user_dashboard_overview(current_user=Depends(require_user)):
    user_id = int(current_user["UserID"])
    return {
        "user_id": user_id,
        "role": "User",
        "overview": get_user_portal_overview(user_id),
    }


@router.get("/doctors")
def list_eligible_doctors(
    search: str = Query("", max_length=150),
    specialization: str = Query("", max_length=200),
    workplace: str = Query("", max_length=250),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user=Depends(require_user),
):
    conditions = [
        'u."Role" = \'Doctor\'',
        'u."IsActive" = 1',
        'd."IsActive" = 1',
        'd."VerificationStatus" = \'VERIFIED\'',
        '(d."IsDemo" = 0 OR ? = 1)',
    ]
    params = [runtime_environment.DEMO_CLINICAL_ACCESS]

    if search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append('(d."FullName" ILIKE ? OR d."Specialization" ILIKE ? OR d."Workplace" ILIKE ?)')
        params.extend([pattern, pattern, pattern])
    if specialization.strip():
        conditions.append('d."Specialization" ILIKE ?')
        params.append(f"%{specialization.strip()}%")
    if workplace.strip():
        conditions.append('d."Workplace" ILIKE ?')
        params.append(f"%{workplace.strip()}%")

    where_sql = " WHERE " + " AND ".join(conditions)
    offset = (page - 1) * page_size

    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute('SELECT COUNT(*) FROM dbo."DoctorProfiles" d INNER JOIN dbo."Users" u ON u."UserID"=d."UserID"' + where_sql, tuple(params))
        total = int(cur.fetchone()[0])
        cur.execute(
            'SELECT d."DoctorID",d."FullName",d."Specialization",d."Qualification",d."Workplace",d."YearsOfExperience",d."Biography",d."VerificationStatus",d."VerifiedAt",d."IsDemo" '
            'FROM dbo."DoctorProfiles" d INNER JOIN dbo."Users" u ON u."UserID"=d."UserID"' + where_sql + ' ORDER BY d."UpdatedAt" DESC,d."DoctorID" DESC OFFSET ? LIMIT ?',
            tuple(params + [offset, page_size]),
        )
        rows = cur.fetchall()

    items = [{
        "doctor_id": row[0],
        "full_name": row[1],
        "specialization": row[2],
        "qualification": row[3],
        "workplace": row[4],
        "years_of_experience": row[5],
        "biography": row[6],
        "verification_status": row[7],
        "verified_at": row[8].isoformat() if row[8] else None,
        "is_demo": bool(row[9]),
    } for row in rows]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": items,
    }


@router.get("/doctors/{doctor_id}")
def get_eligible_doctor_detail(doctor_id: int, current_user=Depends(require_user)):
    if doctor_id < 1:
        raise HTTPException(status_code=400, detail="Mã bác sĩ không hợp lệ.")
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            'SELECT d."DoctorID",d."FullName",d."Specialization",d."Qualification",d."Workplace",d."YearsOfExperience",d."Biography",d."VerificationStatus",d."VerifiedAt",d."IsDemo" '
            'FROM dbo."DoctorProfiles" d INNER JOIN dbo."Users" u ON u."UserID"=d."UserID" '
            'WHERE d."DoctorID"=? AND u."Role"=\'Doctor\' AND u."IsActive"=1 AND d."IsActive"=1 AND d."VerificationStatus"=\'VERIFIED\' AND (d."IsDemo"=0 OR ?=1)',
            (doctor_id, runtime_environment.DEMO_CLINICAL_ACCESS),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bác sĩ đủ điều kiện.")
    return {
        "doctor_id": row[0], "full_name": row[1], "specialization": row[2], "qualification": row[3],
        "workplace": row[4], "years_of_experience": row[5], "biography": row[6],
        "verification_status": row[7], "verified_at": row[8].isoformat() if row[8] else None,
        "is_demo": bool(row[9]),
    }


@router.post("/review-requests", status_code=201)
def create_review_request(payload: CreateReviewRequest, current_user=Depends(require_user)):
    if not payload.consent_shared:
        raise HTTPException(status_code=400, detail="Cần xác nhận đồng ý chia sẻ dữ liệu cần thiết.")

    user_id = int(current_user["UserID"])

    review_submission_limit.require(user_id)
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                'SELECT "Status" '
                'FROM dbo."AnalysisHistory" WHERE "AnalysisID"=? AND "UserID"=? FOR UPDATE',
                (payload.analysis_id, user_id),
            )
            analysis = cur.fetchone()
            if not analysis:
                raise HTTPException(status_code=404, detail="Không tìm thấy hoặc không có quyền truy cập lần phân tích.")
            if str(analysis.Status).lower() != "success":
                raise HTTPException(status_code=409, detail="Lần phân tích chưa ở trạng thái thành công.")


            cur.execute(
                'SELECT d."DoctorID",d."UserID",d."FullName",d."IsDemo",d."IsActive",d."VerificationStatus",u."IsActive",u."Role" '
                'FROM dbo."DoctorProfiles" d INNER JOIN dbo."Users" u ON u."UserID"=d."UserID" '
                'WHERE d."DoctorID"=? FOR UPDATE OF d, u',
                (payload.doctor_id,),
            )
            doctor = cur.fetchone()
            if not doctor:
                raise HTTPException(status_code=404, detail="Không tìm thấy bác sĩ.")
            if (str(doctor[5]).upper() != "VERIFIED" or not bool(doctor[4]) or not bool(doctor[6])
                    or doctor[7] != "Doctor" or (doctor[3] and not runtime_environment.DEMO_CLINICAL_ACCESS)):
                raise HTTPException(status_code=409, detail="Bác sĩ không đủ điều kiện tiếp nhận yêu cầu.")

            # Retire expired grants under the same locks as the replacement.
            # A duplicate open request rolls this transaction back.
            cur.execute(
                'UPDATE dbo."AnalysisShares" '
                'SET "IsActive"=0,"RevokedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),"RevokedBy"=? '
                'WHERE "AnalysisID"=? AND "OwnerUserID"=? AND "DoctorID"=? AND "IsActive"=1 '
                'AND "RevokedAt" IS NULL AND "ExpiresAt"<=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')',
                (user_id, payload.analysis_id, user_id, payload.doctor_id),
            )
            cur.execute(
                'SELECT "ShareID" FROM dbo."AnalysisShares" '
                'WHERE "AnalysisID"=? AND "OwnerUserID"=? AND "DoctorID"=? AND "IsActive"=1 AND "RevokedAt" IS NULL '
                'AND ("ExpiresAt" IS NULL OR "ExpiresAt">(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) FOR UPDATE',
                (payload.analysis_id, user_id, payload.doctor_id),
            )
            share = cur.fetchone()
            if share:
                share_id = int(share[0])
            else:
                cur.execute(
                    'INSERT INTO dbo."AnalysisShares" ("AnalysisID","OwnerUserID","DoctorID","IsActive","SharedAt") '
                    'VALUES (?, ?, ?, 1, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) RETURNING "ShareID"',
                    (payload.analysis_id, user_id, payload.doctor_id),
                )
                share_id = int(cur.fetchone()[0])

            cur.execute(
                'SELECT "RequestID" FROM dbo."ReviewRequests" '
                'WHERE "AnalysisID"=? AND "UserID"=? AND "DoctorID"=? AND "IsOpen"=1 FOR UPDATE',
                (payload.analysis_id, user_id, payload.doctor_id),
            )
            if cur.fetchone():
                raise HTTPException(status_code=409, detail="Yêu cầu xem xét đang hoạt động đã tồn tại.")

            description = payload.description.strip()
            if payload.additional_note.strip():
                description = (description + ("\n" if description else "") + "Ghi chú bổ sung: " + payload.additional_note.strip())

            cur.execute(
                'INSERT INTO dbo."ReviewRequests" '
                '("AnalysisID","UserID","DoctorID","ShareID","Title","Description","Status","Priority","IsOpen","CreatedAt","UpdatedAt") '
                'VALUES (?, ?, ?, ?, ?, ?, \'PENDING\', \'NORMAL\', 1, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'), (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) RETURNING "RequestID"',
                (payload.analysis_id, user_id, payload.doctor_id, share_id, payload.title.strip(), description or None),
            )
            request_id = int(cur.fetchone()[0])

            cur.execute(
                'INSERT INTO dbo."Notifications" ("UserID","RequestID","Title","Content","NotificationType","IsRead","CreatedAt") '
                'VALUES (?, ?, ?, ?, \'REVIEW_REQUEST\',0,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                (int(doctor[1]), request_id, "Có yêu cầu xem xét kết quả AI mới", "Người dùng đã gửi một yêu cầu xem xét kết quả phân tích AI."),
            )
            cur.execute(
                'INSERT INTO dbo."AuditLogs" ("UserID","Action","Module","Description","Status","CreatedAt") '
                'VALUES (?, \'CREATE_REVIEW_REQUEST\',\'ReviewRequest\',?, \'Success\', (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                (user_id, f"RequestID={request_id}; AnalysisID={payload.analysis_id}; DoctorID={payload.doctor_id}"[:500]),
            )
            conn.commit()
        except HTTPException:
            conn.rollback()
            raise
        except DBIntegrityError:
            conn.rollback()
            raise HTTPException(status_code=409, detail="Yêu cầu xem xét trùng lặp hoặc dữ liệu không hợp lệ.")
        except Exception:
            conn.rollback()
            raise HTTPException(status_code=500, detail="Không thể tạo yêu cầu xem xét.")

    return {"success": True, "request_id": request_id, "status": "PENDING", "message": "Đã gửi yêu cầu xem xét cho bác sĩ."}


@router.get("/review-requests/statistics")
def review_request_statistics(current_user=Depends(require_user)):
    user_id = int(current_user["UserID"])
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT COUNT(*), "
            'SUM(CASE WHEN "Status"=\'PENDING\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN "Status"=\'IN_REVIEW\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN "Status"=\'COMPLETED\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN "Status"=\'REJECTED\' THEN 1 ELSE 0 END), '
            'SUM(CASE WHEN "Status"=\'CANCELLED\' THEN 1 ELSE 0 END) '
            'FROM dbo."ReviewRequests" WHERE "UserID"=?',
            (user_id,),
        )
        row = cur.fetchone()
    return {
        "total": int(row[0] or 0), "pending": int(row[1] or 0), "in_review": int(row[2] or 0),
        "completed": int(row[3] or 0), "rejected": int(row[4] or 0), "cancelled": int(row[5] or 0),
    }


@router.get("/review-requests")
def list_review_requests(
    search: str = Query("", max_length=200),
    status: str = Query("ALL", max_length=20),
    date_from: str = Query("", max_length=30),
    date_to: str = Query("", max_length=30),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user=Depends(require_user),
):
    allowed = {"ALL", "PENDING", "IN_REVIEW", "COMPLETED", "REJECTED", "CANCELLED"}
    status = status.strip().upper()
    if status not in allowed:
        raise HTTPException(status_code=400, detail="Trạng thái yêu cầu không hợp lệ.")

    conditions = ['r."UserID"=?']
    params = [int(current_user["UserID"])]
    if status != "ALL":
        conditions.append('r."Status"=?')
        params.append(status)
    if search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append('(CAST(r."RequestID" AS varchar(20)) ILIKE ? OR r."Title" ILIKE ? OR d."FullName" ILIKE ?)')
        params.extend([pattern, pattern, pattern])
    if date_from.strip():
        try:
            start_dt = datetime.fromisoformat(date_from.strip())
        except ValueError:
            raise HTTPException(status_code=400, detail="Ngày bắt đầu không hợp lệ.")
        conditions.append('r."CreatedAt">=?')
        params.append(start_dt)
    if date_to.strip():
        raw_to = date_to.strip()
        try:
            end_dt = datetime.fromisoformat(raw_to)
        except ValueError:
            raise HTTPException(status_code=400, detail="Ngày kết thúc không hợp lệ.")
        if "T" not in raw_to:
            end_dt = end_dt + timedelta(days=1)
            conditions.append('r."CreatedAt"<?')
        else:
            conditions.append('r."CreatedAt"<=?')
        params.append(end_dt)

    where_sql = " WHERE " + " AND ".join(conditions)
    offset = (page - 1) * page_size
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            'SELECT COUNT(*) FROM dbo."ReviewRequests" r INNER JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID"' + where_sql,
            tuple(params),
        )
        total = int(cur.fetchone()[0])
        cur.execute(
            'SELECT r."RequestID",r."AnalysisID",r."DoctorID",d."FullName",r."Title",r."Status",r."CreatedAt",r."UpdatedAt",r."CompletedAt",r."CancellationReason" '
            'FROM dbo."ReviewRequests" r INNER JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID"' + where_sql +
            ' ORDER BY r."CreatedAt" DESC,r."RequestID" DESC OFFSET ? LIMIT ?',
            tuple(params + [offset, page_size]),
        )
        rows = cur.fetchall()

    items = [{
        "request_id": row[0], "analysis_id": row[1], "doctor_id": row[2], "doctor_name": row[3],
        "title": row[4], "status": row[5], "created_at": row[6].isoformat() if row[6] else None,
        "updated_at": row[7].isoformat() if row[7] else None, "completed_at": row[8].isoformat() if row[8] else None,
        "cancellation_reason": row[9],
    } for row in rows]
    return {"total": total, "page": page, "page_size": page_size, "total_pages": max(1, (total + page_size - 1) // page_size), "items": items}


@router.get("/review-requests/{request_id}")
def get_review_request_detail(request_id: int, current_user=Depends(require_user)):
    if request_id < 1:
        raise HTTPException(status_code=400, detail="Mã yêu cầu không hợp lệ.")
    user_id = int(current_user["UserID"])
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            'SELECT r."RequestID",r."AnalysisID",r."DoctorID",d."FullName",d."Specialization",d."Workplace",r."Title",r."Description",r."Status",r."Priority",r."CreatedAt",r."AcceptedAt",r."CompletedAt",r."CancellationReason",r."RejectionReason",s."ShareID",CASE WHEN s."IsActive"=1 AND s."RevokedAt" IS NULL '
            'AND (s."ExpiresAt" IS NULL OR s."ExpiresAt">(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) THEN 1 ELSE 0 END,s."RevokedAt" '
            'FROM dbo."ReviewRequests" r INNER JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" LEFT JOIN dbo."AnalysisShares" s ON s."ShareID"=r."ShareID" '
            'WHERE r."RequestID"=? AND r."UserID"=?',
            (request_id, user_id),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy yêu cầu xem xét.")
    return {
        "request_id": row[0], "analysis_id": row[1], "doctor_id": row[2], "doctor_name": row[3],
        "doctor_specialization": row[4], "doctor_workplace": row[5], "title": row[6], "description": row[7],
        "status": row[8], "priority": row[9], "created_at": row[10].isoformat() if row[10] else None,
        "accepted_at": row[11].isoformat() if row[11] else None, "completed_at": row[12].isoformat() if row[12] else None,
        "cancellation_reason": row[13], "rejection_reason": row[14], "share_id": row[15],
        "share_active": bool(row[16]), "share_revoked_at": row[17].isoformat() if row[17] else None,
    }


@router.patch("/review-requests/{request_id}/cancel")
def cancel_review_request(request_id: int, payload: CancelReviewRequest, current_user=Depends(require_user)):
    user_id = int(current_user["UserID"])
    with get_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                'SELECT r."UserID",r."Status",r."ShareID",r."DoctorID",d."UserID" FROM dbo."ReviewRequests" r '
                'INNER JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" WHERE r."RequestID"=? FOR UPDATE OF r, d',
                (request_id,),
            )
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Không tìm thấy yêu cầu xem xét.")
            if int(row[0]) != user_id:
                raise HTTPException(status_code=403, detail="Không được hủy yêu cầu của người dùng khác.")
            if str(row[1]).upper() not in {"PENDING", "IN_REVIEW"}:
                raise HTTPException(status_code=409, detail="Yêu cầu hiện không cho phép hủy.")

            cur.execute(
                'UPDATE dbo."ReviewRequests" SET "Status"=\'CANCELLED\',"IsOpen"=0,"CancellationReason"=?,"UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                'WHERE "RequestID"=? AND "UserID"=? AND "Status" IN (\'PENDING\',\'IN_REVIEW\')',
                (payload.reason.strip(), request_id, user_id),
            )
            if cur.rowcount != 1:
                raise HTTPException(status_code=409, detail="Trạng thái yêu cầu đã thay đổi.")

            cur.execute(
                'UPDATE dbo."AnalysisShares" SET "IsActive"=0,"RevokedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),"RevokedBy"=? '
                'WHERE "ShareID"=? AND "OwnerUserID"=? AND "IsActive"=1',
                (user_id, int(row[2]), user_id),
            )

            cur.execute(
                'INSERT INTO dbo."Notifications" ("UserID","RequestID","Title","Content","NotificationType","IsRead","CreatedAt") '
                'VALUES (?, ?, ?, ?, \'REVIEW_CANCELLED\',0,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                (int(row[4]), request_id, "Yêu cầu xem xét đã được hủy", "Người dùng đã hủy yêu cầu xem xét kết quả AI."),
            )
            notify_user(cur, user_id, CANCELLATION_CONFIRMED, request_id=request_id)
            cur.execute(
                'INSERT INTO dbo."AuditLogs" ("UserID","Action","Module","Description","Status","CreatedAt") '
                'VALUES (?, \'CANCEL_REVIEW_REQUEST\',\'ReviewRequest\',?, \'Success\', (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                (user_id, f"RequestID={request_id}; share revoked"[:500]),
            )
            conn.commit()
        except HTTPException:
            conn.rollback()
            raise
        except Exception:
            conn.rollback()
            raise HTTPException(status_code=500, detail="Không thể hủy yêu cầu xem xét.")

    return {"success": True, "request_id": request_id, "status": "CANCELLED", "message": "Đã hủy yêu cầu xem xét."}


