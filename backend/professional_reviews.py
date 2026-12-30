from contextlib import contextmanager
from typing import Annotated, Literal

import runtime_environment
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, StringConstraints

from db import DBError, DBIntegrityError, get_connection, row_to_dict
from doctor import REVIEW_FROM, REVIEW_SHARE_ACTIVE
from security import require_user, require_verified_doctor

router = APIRouter(prefix="/api", tags=["Professional reviews"])
Doctor = Annotated[dict, Depends(require_verified_doctor)]
User = Annotated[dict, Depends(require_user)]
RequestID = Annotated[int, Path(ge=1, le=2147483647)]
Page = Annotated[int, Query(ge=1, le=1000000)]
PageSize = Annotated[int, Query(ge=1, le=100)]
ImageQuality = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
ReviewText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]

RESPONSE_FIELDS = """
    rr."ResponseID" AS response_id, rr."RequestID" AS request_id, rr."DoctorID" AS doctor_id,
    rr."ResponseStatus" AS response_status, rr."ReviewResult" AS review_result,
    rr."ImageQuality" AS image_quality, rr."AIAssessment" AS ai_assessment, rr."Comments" AS comments,
    rr."Recommendation" AS recommendation, rr."CreatedAt" AS created_at, rr."UpdatedAt" AS updated_at,
    COALESCE(rr."SentAt", CASE WHEN rr."ResponseStatus"='SENT' THEN rr."CreatedAt" END) AS sent_at
"""


class ReviewDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    image_quality: ImageQuality | None = None
    ai_assessment: ReviewText | None = None
    review_result: Literal["AGREE_WITH_AI", "DISAGREE_WITH_AI", "UNCERTAIN", "IMAGE_UNSUITABLE"]
    comments: ReviewText
    recommendation: ReviewText | None = None


def private(response: Response):
    response.headers["Cache-Control"] = "private, no-store"


@contextmanager
def review_cursor():
    with get_connection() as connection:
        cursor = connection.cursor()
        try:
            if not cursor.execute(
                "SELECT 1 FROM information_schema.columns WHERE table_schema='dbo' AND table_name='ReviewResponses' AND column_name='ResponseStatus'"
            ).fetchval():
                raise HTTPException(503, "Tính năng nhận xét chưa sẵn sàng.")
            yield cursor
            connection.commit()
        except Exception as exc:
            connection.rollback()
            if isinstance(exc, DBError):
                if getattr(exc, "sqlstate", None) == "40001" or isinstance(exc, DBIntegrityError):
                    raise HTTPException(409, "Không thể cập nhật nhận xét ở trạng thái hiện tại.") from None
                raise HTTPException(500, "Không thể truy cập dữ liệu nhận xét.") from None
            raise


def doctor_id(doctor):
    return int(doctor["doctor_profile"]["DoctorID"])


def lock_request(cursor, request_id, doctor):
    assigned_id = doctor_id(doctor)
    row = cursor.execute(
        'SELECT "UserID", "ShareID", "Status", "AcceptedAt" FROM dbo."ReviewRequests" '
        'WHERE "RequestID"=? AND "DoctorID"=? FOR UPDATE', request_id, assigned_id,
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy yêu cầu.")
    if row.Status != "IN_REVIEW" or row.AcceptedAt is None:
        raise HTTPException(409, "Yêu cầu phải đang được xem xét.")
    active = cursor.execute(
        f'SELECT 1 FROM dbo."AnalysisShares" s WHERE s."ShareID"=? AND {REVIEW_SHARE_ACTIVE} FOR UPDATE',
        row.ShareID,
    ).fetchval()
    if not active:
        raise HTTPException(409, "Quyền chia sẻ đã hết hiệu lực.")
    verified = cursor.execute(
        'SELECT 1 FROM dbo."DoctorProfiles" d JOIN dbo."Users" u ON u."UserID"=d."UserID" '
        'WHERE d."DoctorID"=? AND d."IsActive"=1 AND (d."IsDemo"=0 OR ?=1) AND d."VerificationStatus"=\'VERIFIED\' '
        'AND u."IsActive"=1 AND u."Role"=\'Doctor\'', assigned_id, runtime_environment.DEMO_CLINICAL_ACCESS,
    ).fetchval()
    if not verified:
        raise HTTPException(403, "Bác sĩ không còn đủ điều kiện.")
    return row


def fetch_review(cursor, request_id):
    row = cursor.execute(
        f'SELECT {RESPONSE_FIELDS} FROM dbo."ReviewResponses" rr WHERE rr."RequestID"=?', request_id
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy nhận xét.")
    return row_to_dict(cursor, row)


def review_page(cursor, columns, source, params, order, page, page_size, q):
    if q.strip():
        match = f"%{q.strip()}%"
        source += ' AND (r."Title" ILIKE ? OR CAST(r."RequestID" AS varchar(20)) ILIKE ?)'
        params.extend((match, match))
    total = cursor.execute(f"SELECT COUNT(*) {source}", *params).fetchval()
    rows = cursor.execute(
        f"SELECT {columns} {source} ORDER BY {order} OFFSET ? LIMIT ?",
        *params, (page - 1) * page_size, page_size,
    ).fetchall()
    return {"items": [row_to_dict(cursor, row) for row in rows], "page": page, "page_size": page_size, "total": total}


@router.get("/doctor/professional-reviews/eligible")
def eligible_reviews(doctor: Doctor, response: Response, page: Page = 1, page_size: PageSize = 20,
                     q: Annotated[str, Query(max_length=150)] = ""):
    private(response)
    with review_cursor() as cursor:
        return review_page(
            cursor, 'r."RequestID" AS request_id, r."Title" AS title, r."AcceptedAt" AS accepted_at',
            f'{REVIEW_FROM} WHERE r."DoctorID"=? AND r."Status"=\'IN_REVIEW\' '
            'AND r."AcceptedAt" IS NOT NULL AND s."ShareID" IS NOT NULL',
            [doctor_id(doctor)], 'r."AcceptedAt" DESC, r."RequestID" DESC', page, page_size, q,
        )


HISTORY_FROM = f"""
    {REVIEW_FROM}
    JOIN dbo."ReviewResponses" rr ON rr."RequestID"=r."RequestID" AND rr."DoctorID"=r."DoctorID"
    WHERE r."DoctorID"=? AND s."ShareID" IS NOT NULL AND (
        (rr."ResponseStatus"='DRAFT' AND r."Status"='IN_REVIEW') OR
        (rr."ResponseStatus"='SENT' AND r."Status"='COMPLETED')
    )
"""


@router.get("/doctor/professional-reviews/history")
def professional_review_history(doctor: Doctor, response: Response, page: Page = 1, page_size: PageSize = 20,
                                q: Annotated[str, Query(max_length=150)] = "",
                                status: Literal["DRAFT", "SENT"] | None = None,
                                request_id: Annotated[int | None, Query(ge=1, le=2147483647)] = None):
    private(response)
    with review_cursor() as cursor:
        source = HISTORY_FROM
        params = [doctor_id(doctor)]
        if status:
            source += ' AND rr."ResponseStatus"=?'
            params.append(status)
        if request_id is not None:
            source += ' AND r."RequestID"=?'
            params.append(request_id)
        return review_page(
            cursor, f'{RESPONSE_FIELDS}, r."Title" AS title', source, params,
            'COALESCE(rr."UpdatedAt",rr."CreatedAt") DESC, rr."ResponseID" DESC', page, page_size, q,
        )


@router.get("/doctor/professional-reviews/statistics")
def professional_review_statistics(doctor: Doctor, response: Response):
    private(response)
    with review_cursor() as cursor:
        row = cursor.execute(
            'SELECT COUNT(CASE WHEN rr."ResponseStatus"=\'DRAFT\' THEN 1 END) AS drafts, '
            f'COUNT(CASE WHEN rr."ResponseStatus"=\'SENT\' THEN 1 END) AS sent {HISTORY_FROM}',
            doctor_id(doctor),
        ).fetchone()
        return row_to_dict(cursor, row)


@router.get("/doctor/reviews/{request_id}/professional-review/draft")
def get_draft(request_id: RequestID, doctor: Doctor, response: Response):
    private(response)
    with review_cursor() as cursor:
        row = cursor.execute(
            f'SELECT {RESPONSE_FIELDS} {HISTORY_FROM} AND r."RequestID"=? AND rr."ResponseStatus"=\'DRAFT\'',
            doctor_id(doctor), request_id,
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Không tìm thấy bản nháp.")
        return row_to_dict(cursor, row)


@router.post("/doctor/reviews/{request_id}/professional-review/draft", status_code=201)
def create_draft(request_id: RequestID, payload: ReviewDraft, doctor: Doctor, response: Response):
    private(response)
    with review_cursor() as cursor:
        lock_request(cursor, request_id, doctor)
        if cursor.execute('SELECT 1 FROM dbo."ReviewResponses" WHERE "RequestID"=?', request_id).fetchval():
            raise HTTPException(409, "Yêu cầu đã có nhận xét.")
        cursor.execute(
            'INSERT INTO dbo."ReviewResponses" '
            '("RequestID","DoctorID","ResponseStatus","ReviewResult","Comments","Recommendation","ImageQuality","AIAssessment","UpdatedAt") '
            'VALUES (?,?,\'DRAFT\',?,?,?,?,?,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
            request_id, doctor_id(doctor), payload.review_result, payload.comments, payload.recommendation,
            payload.image_quality, payload.ai_assessment,
        )
        return fetch_review(cursor, request_id)


@router.put("/doctor/reviews/{request_id}/professional-review/draft")
def update_draft(request_id: RequestID, payload: ReviewDraft, doctor: Doctor, response: Response):
    private(response)
    with review_cursor() as cursor:
        lock_request(cursor, request_id, doctor)
        cursor.execute(
            'UPDATE dbo."ReviewResponses" SET "ReviewResult"=?,"Comments"=?,"Recommendation"=?,"ImageQuality"=?,'
            '"AIAssessment"=?,"UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "RequestID"=? AND "DoctorID"=? AND "ResponseStatus"=\'DRAFT\'',
            payload.review_result, payload.comments, payload.recommendation, payload.image_quality,
            payload.ai_assessment, request_id, doctor_id(doctor),
        )
        if cursor.rowcount != 1:
            raise HTTPException(404, "Không tìm thấy bản nháp.")
        return fetch_review(cursor, request_id)


@router.post("/doctor/reviews/{request_id}/professional-review/submit")
def submit_professional_review(request_id: RequestID, doctor: Doctor, response: Response):
    private(response)
    with review_cursor() as cursor:
        request = lock_request(cursor, request_id, doctor)
        sent = cursor.execute(
            'UPDATE dbo."ReviewResponses" SET "ResponseStatus"=\'SENT\',"SentAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),"UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
            'WHERE "RequestID"=? AND "DoctorID"=? AND "ResponseStatus"=\'DRAFT\' '
            'AND "ImageQuality" IS NOT NULL AND "AIAssessment" IS NOT NULL RETURNING "SentAt"',
            request_id, doctor_id(doctor),
        ).fetchone()
        if sent is None:
            raise HTTPException(409, "Cần bản nháp có đánh giá chất lượng ảnh và nhận xét kết quả AI.")
        cursor.execute(
            'UPDATE dbo."ReviewRequests" AS r SET "Status"=\'COMPLETED\',"IsOpen"=0,"CompletedAt"=rr."SentAt","UpdatedAt"=rr."SentAt" '
            'FROM dbo."ReviewResponses" AS rr WHERE rr."RequestID"=r."RequestID" AND r."RequestID"=?',
            request_id,
        )
        cursor.execute(
            'INSERT INTO dbo."Notifications"("UserID","RequestID","Title","Content","NotificationType","IsRead","CreatedAt") '
            'VALUES(?,?,?,?, \'REVIEW_COMPLETED\',0,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
            request.UserID, request_id, "Bác sĩ đã hoàn thành yêu cầu", "Bạn có thể xem nhận xét trong yêu cầu xem xét AI.",
        )
        cursor.execute(
            'INSERT INTO dbo."AuditLogs"("UserID","Action","Module","Description","Status","CreatedAt") '
            'VALUES(?,\'SUBMIT_PROFESSIONAL_REVIEW\',\'ReviewRequest\',?,\'Success\',(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
            int(doctor["UserID"]), f"RequestID={request_id}; Status=COMPLETED",
        )
        return {"request_id": request_id, "status": "COMPLETED", "completed_at": sent[0]}


@router.get("/user/review-requests/{request_id}/professional-review")
def user_professional_review(request_id: RequestID, user: User, response: Response):
    private(response)
    with review_cursor() as cursor:
        row = cursor.execute(
            f'SELECT {RESPONSE_FIELDS}, d."FullName" AS doctor_name, d."Specialization" AS specialization, '
            'r."Status" AS request_status, r."CompletedAt" AS completed_at FROM dbo."ReviewRequests" r '
            'JOIN dbo."ReviewResponses" rr ON rr."RequestID"=r."RequestID" AND rr."DoctorID"=r."DoctorID" '
            'JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" '
            'WHERE r."RequestID"=? AND r."UserID"=? AND r."Status"=\'COMPLETED\' AND rr."ResponseStatus"=\'SENT\'',
            request_id, int(user["UserID"]),
        ).fetchone()
        if row is None:
            raise HTTPException(404, "Không tìm thấy nhận xét đã gửi.")
        return row_to_dict(cursor, row)
