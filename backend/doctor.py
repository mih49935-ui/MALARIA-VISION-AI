from typing import Literal

from analysis_assessment import assess_analysis
from audit_service import insert_audit_log
from notification_service import DOCTOR_REGISTERED, DOCTOR_RESUBMITTED, broadcast_notice
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, ConfigDict, field_validator
import runtime_environment

from db import (
    DBError,
    DBIntegrityError,
    get_connection,
    get_doctor_profile_by_user_id,
    get_doctor_overview_counts,
)
from runtime_environment import upload_root

from security import (
    require_doctor,
    require_verified_doctor,
    doctor_can_access,
)


router = APIRouter(
    prefix="/api/doctor",
    tags=["Doctor Workspace"]
)


# ==========================================
# 1. CHUYEN DOI DU LIEU HO SO BAC SI
# ==========================================

def _serialize_profile(profile: dict | None):

    if not profile:
        return None

    return {
        "doctor_id": profile["DoctorID"],
        "user_id": profile["UserID"],
        "full_name": profile.get("FullName"),
        "specialization": profile.get("Specialization"),
        "qualification": profile.get("Qualification"),
        "workplace": profile.get("Workplace"),
        "years_of_experience": profile.get("YearsOfExperience"),
        "biography": profile.get("Biography"),

        "avatar_url": profile.get("AvatarUrl"),
        "is_demo": bool(profile.get("IsDemo", True)),

        "verification_status": str(
            profile.get("VerificationStatus") or "PENDING"
        ).strip().upper(),

        "verified_at": (
            profile["VerifiedAt"].isoformat()
            if profile.get("VerifiedAt")
            else None
        ),

        "verification_note": profile.get("VerificationNote"),

        "is_active": bool(
            profile.get("IsActive", False)
        ),

        "created_at": (
            profile["CreatedAt"].isoformat()
            if profile.get("CreatedAt")
            else None
        ),

        "updated_at": (
            profile["UpdatedAt"].isoformat()
            if profile.get("UpdatedAt")
            else None
        ),
    }


# ==========================================
# 2. TRANG THAI XAC MINH
# ==========================================

def _verification_payload(profile: dict | None, account_active: bool = True):

    if not profile:
        return {
            "has_profile": False,
            "verification_status": "UNVERIFIED",
            "is_verified": False,
            "is_active": bool(account_active),
            "is_demo": False,
            "can_access_clinical_features": False,
            "verification_note": "Tài khoản bác sĩ chưa có hồ sơ chuyên môn được xác minh.",
        }

    status_value = str(profile.get("VerificationStatus") or "PENDING").strip().upper()
    profile_active = bool(profile.get("IsActive", False))
    is_demo = profile.get("IsDemo") != 0
    is_verified = (
        status_value == "VERIFIED"
        and profile_active
        and bool(account_active)
        and not is_demo
    )

    return {
        "has_profile": True,
        "doctor_id": profile.get("DoctorID"),
        "verification_status": status_value,
        "is_verified": is_verified,
        "is_active": profile_active and bool(account_active),
        "is_demo": is_demo,
        "can_access_clinical_features": doctor_can_access(profile, account_active),
        "verification_note": profile.get("VerificationNote"),
        "verified_at": profile["VerifiedAt"].isoformat() if profile.get("VerifiedAt") else None,
    }


# ==========================================
# 3. DASHBOARD BAC SI
# ==========================================

@router.get("/overview")
def doctor_overview(
    current_user=Depends(require_doctor)
):

    user_id = int(current_user["UserID"])

    profile = get_doctor_profile_by_user_id(user_id)

    doctor_id = (
        profile["DoctorID"]
        if profile
        else None
    )

    verification = _verification_payload(profile, bool(current_user.get("IsActive", True)))
    counts = get_doctor_overview_counts(
        user_id, doctor_id if verification["can_access_clinical_features"] else None
    )

    return {
        "account": {
            "user_id": user_id,
            "full_name": current_user.get("FullName"),
            "email": current_user.get("Email"),
            "role": "Doctor",
        },

        "verification": verification,

        "profile": _serialize_profile(profile),

        "counts": counts,
    }


# ==========================================
# 4. XEM HO SO CHUYEN MON
# ==========================================

@router.get("/profile")
def doctor_profile(
    current_user=Depends(require_doctor)
):

    user_id = int(current_user["UserID"])

    profile = get_doctor_profile_by_user_id(user_id)

    return {
        "verification": _verification_payload(profile, bool(current_user.get("IsActive", True))),
        "profile": _serialize_profile(profile),
    }


# ==========================================
# 5. KIEM TRA TRANG THAI XAC MINH
# ==========================================

@router.get("/verification-status")
def doctor_verification_status(
    current_user=Depends(require_doctor)
):

    user_id = int(current_user["UserID"])

    profile = get_doctor_profile_by_user_id(user_id)

    return _verification_payload(profile, bool(current_user.get("IsActive", True)))


# ==========================================
# 6. YEU CAU XEM XET KET QUA AI
# ==========================================

REVIEW_STATUSES = {"PENDING", "IN_REVIEW", "REJECTED", "COMPLETED", "CANCELLED"}
REVIEW_SHARE_ACTIVE = """
    s."IsActive" = 1 AND s."RevokedAt" IS NULL
    AND (s."ExpiresAt" IS NULL OR s."ExpiresAt" > (CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
"""
REVIEW_FROM = f"""
    FROM dbo."ReviewRequests" r
    LEFT JOIN dbo."AnalysisShares" s
        ON s."ShareID" = r."ShareID" AND s."DoctorID" = r."DoctorID"
        AND s."OwnerUserID" = r."UserID" AND s."AnalysisID" = r."AnalysisID"
        AND {REVIEW_SHARE_ACTIVE}
"""
REVIEW_COLUMNS = """
    r."RequestID" AS request_id,
    CASE WHEN s."ShareID" IS NOT NULL THEN r."AnalysisID" END AS analysis_id,
    CASE WHEN s."ShareID" IS NOT NULL THEN r."UserID" END AS user_id,
    s."ShareID" AS share_id,
    CASE WHEN s."ShareID" IS NOT NULL THEN r."Title" END AS title,
    CASE WHEN s."ShareID" IS NOT NULL THEN r."Description" END AS description,
    r."Status" AS status, r."Priority" AS priority, r."IsOpen" AS is_open,
    r."CreatedAt" AS created_at, r."AcceptedAt" AS accepted_at,
    r."CompletedAt" AS completed_at, r."UpdatedAt" AS updated_at
"""


def _review_item(cursor, row):
    return dict(zip((column[0] for column in cursor.description), row))


@router.get("/reviews")
def doctor_review_requests(
    q: str = Query("", max_length=250),
    status: str = Query("ALL"),
    page: int = Query(1, ge=1, le=2_147_483_647),
    page_size: int = Query(20, ge=1, le=100),
    current_user=Depends(require_verified_doctor),
):
    status = status.strip().upper()
    if status != "ALL" and status not in REVIEW_STATUSES:
        raise HTTPException(status_code=400, detail="Tr?ng th?i y?u c?u kh?ng h?p l?.")

    doctor_id = int(current_user["doctor_profile"]["DoctorID"])
    where = ['r."DoctorID" = ?']
    params = [doctor_id]
    if status != "ALL":
        where.append('r."Status" = ?')
        params.append(status)
    if query := q.strip():
        where.append(
            '(STRPOS(LOWER(CAST(r."RequestID" AS varchar(20))), LOWER(?)) > 0 '
            'OR (s."ShareID" IS NOT NULL AND STRPOS(LOWER(r."Title"), LOWER(?)) > 0))'
        )
        params.extend((query, query))

    conditions = " AND ".join(where)
    with get_connection() as connection:
        cursor = connection.cursor()
        total = cursor.execute(
            f"SELECT COUNT(*) {REVIEW_FROM} WHERE {conditions}", params
        ).fetchval()
        cursor.execute(
            f"""
            SELECT {REVIEW_COLUMNS} {REVIEW_FROM} WHERE {conditions}
            ORDER BY r."CreatedAt" DESC, r."RequestID" DESC
            OFFSET ? LIMIT ?
            """,
            [*params, (page - 1) * page_size, page_size],
        )
        items = [_review_item(cursor, row) for row in cursor.fetchall()]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
        "items": items,
    }


@router.get("/reviews/statistics")
def doctor_review_statistics(current_user=Depends(require_verified_doctor)):
    doctor_id = int(current_user["doctor_profile"]["DoctorID"])
    with get_connection() as connection:
        rows = connection.cursor().execute(
            'SELECT "Status", COUNT(*) FROM dbo."ReviewRequests" WHERE "DoctorID"=? GROUP BY "Status"',
            (doctor_id,),
        ).fetchall()
    counts = {status.lower(): 0 for status in sorted(REVIEW_STATUSES)}
    counts.update((status.lower(), count) for status, count in rows)
    return {"total": sum(counts.values()), **counts}


REVIEW_MEDIA_JOIN = """
    LEFT JOIN dbo."AnalysisHistory" h ON h."AnalysisID"=s."AnalysisID" AND h."UserID"=s."OwnerUserID"
    LEFT JOIN LATERAL (
        SELECT g."OverlayPath"
        FROM dbo."GradCAMResults" g
        WHERE g."AnalysisID"=h."AnalysisID" AND g."ModelID"=h."ModelID" AND g."TargetClass"=h."Prediction"
        ORDER BY g."CreatedAt" DESC, g."GradCAMID" DESC
        LIMIT 1
    ) g ON TRUE
"""


@router.get("/reviews/{request_id}")
def doctor_review_detail(
    response: Response,
    request_id: int = Path(ge=1, le=2_147_483_647),
    current_user=Depends(require_verified_doctor),
):
    doctor_id = int(current_user["doctor_profile"]["DoctorID"])
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            f"""
            SELECT {REVIEW_COLUMNS},
                CASE WHEN s."ShareID" IS NOT NULL THEN r."RejectionReason" END AS rejection_reason,
                h."Prediction" AS prediction, h."Confidence" AS confidence,
                h."ParasitizedProbability" AS parasitized_probability,
                h."UninfectedProbability" AS uninfected_probability,
                h."ModelName" AS model_name, h."AnalyzedAt" AS analyzed_at,
                s."ExpiresAt" AS share_expires_at, h."ImagePath" AS image_path,
                g."OverlayPath" AS overlay_path
            {REVIEW_FROM}
            {REVIEW_MEDIA_JOIN}
            WHERE r."RequestID"=? AND r."DoctorID"=?
            """,
            (request_id, doctor_id),
        )
        row = cursor.fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Kh?ng t?m th?y y?u c?u xem x?t.")
        detail = _review_item(cursor, row)

    result_fields = ("prediction", "confidence", "parasitized_probability",
                     "uninfected_probability", "model_name", "analyzed_at")
    result = {field: detail.pop(field) for field in result_fields}
    detail["share_active"] = detail["share_id"] is not None
    if detail["share_active"]:
        result["assessment"] = assess_analysis(result["prediction"], result["confidence"], result["model_name"])
    detail["analysis_result"] = result if detail["share_active"] else None
    detail["image_available"] = _review_image_file(detail.pop("image_path"), "original") is not None
    detail["gradcam_available"] = _review_image_file(detail.pop("overlay_path"), "gradcam") is not None
    if detail["share_expires_at"] is not None:
        detail["share_expires_at"] = detail["share_expires_at"].isoformat() + "Z"
    response.headers["Cache-Control"] = "private, no-store"
    return detail


REVIEW_IMAGE_ROOT = upload_root()
REVIEW_IMAGE_TYPES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".bmp": "image/bmp", ".gif": "image/gif",
}


def _review_image_file(value, kind):
    if not value:
        return None
    folder = "analysis" if kind == "original" else "gradcam"
    root = (REVIEW_IMAGE_ROOT / folder).resolve()
    path = (REVIEW_IMAGE_ROOT.parent.parent / value).resolve()
    return path if path.is_relative_to(root) and path.suffix.lower() in REVIEW_IMAGE_TYPES and path.is_file() else None


@router.get("/reviews/{request_id}/image/{kind}", response_class=FileResponse)
def doctor_review_image(
    kind: Literal["original", "gradcam"],
    request_id: int = Path(ge=1, le=2_147_483_647),
    current_user=Depends(require_verified_doctor),
):
    doctor_id = int(current_user["doctor_profile"]["DoctorID"])
    with get_connection() as connection:
        row = connection.cursor().execute(
            f"""
            SELECT h."ImagePath", g."OverlayPath"
            {REVIEW_FROM}
            {REVIEW_MEDIA_JOIN}
            WHERE r."RequestID"=? AND r."DoctorID"=?
            """,
            (request_id, doctor_id),
        ).fetchone()
    path = _review_image_file((row[0] if kind == "original" else row[1]) if row else None, kind)
    if path is None:
        raise HTTPException(status_code=404, detail="Ảnh không khả dụng hoặc quyền chia sẻ đã hết hiệu lực.")
    return FileResponse(path, media_type=REVIEW_IMAGE_TYPES[path.suffix.lower()],
                        headers={"Cache-Control": "private, no-store"})


class RejectReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("reason", mode="before")
    @classmethod
    def trim_reason(cls, value):
        return value.strip() if isinstance(value, str) else value


@router.patch("/reviews/{request_id}/accept")
def accept_doctor_review(
    request_id: int = Path(ge=1, le=2_147_483_647),
    current_user=Depends(require_verified_doctor),
):
    return _decide_doctor_review(request_id, current_user)


@router.patch("/reviews/{request_id}/reject")
def reject_doctor_review(
    payload: RejectReviewRequest,
    request_id: int = Path(ge=1, le=2_147_483_647),
    current_user=Depends(require_verified_doctor),
):
    return _decide_doctor_review(request_id, current_user, rejection_reason=payload.reason)


def _decide_doctor_review(request_id, current_user, rejection_reason=None):
    doctor_id = int(current_user["doctor_profile"]["DoctorID"])
    accepting = rejection_reason is None
    next_status = "IN_REVIEW" if accepting else "REJECTED"
    notification = "REVIEW_ACCEPTED" if accepting else "REVIEW_REJECTED"
    action = "ACCEPT_REVIEW_REQUEST" if accepting else "REJECT_REVIEW_REQUEST"
    title = "Bác sĩ đã tiếp nhận yêu cầu" if accepting else "Bác sĩ đã từ chối yêu cầu"

    with get_connection() as connection:
        cursor = connection.cursor()
        try:
            # Serialize decisions and cancellation on the same request row.
            request = cursor.execute(
                """
                SELECT "UserID", "Status" FROM dbo."ReviewRequests"
                WHERE "RequestID"=? AND "DoctorID"=? FOR UPDATE
                """,
                (request_id, doctor_id),
            ).fetchone()
            if request is None:
                raise HTTPException(status_code=404, detail="Kh?ng t?m th?y y?u c?u xem x?t.")
            if request.Status != "PENDING":
                raise HTTPException(status_code=409, detail="Y?u c?u kh?ng c?n ? tr?ng th?i ch? ti?p nh?n.")

            cursor.execute(
                f"""
                UPDATE dbo."ReviewRequests" AS r
                SET "Status"=?, "IsOpen"=?, "RejectionReason"=?,
                    "AcceptedAt"=CASE WHEN ?=1 THEN (CURRENT_TIMESTAMP AT TIME ZONE 'UTC') ELSE r."AcceptedAt" END,
                    "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
                FROM dbo."AnalysisShares" AS s
                WHERE s."ShareID"=r."ShareID" AND s."DoctorID"=r."DoctorID"
                    AND s."OwnerUserID"=r."UserID" AND s."AnalysisID"=r."AnalysisID"
                    AND r."RequestID"=? AND r."DoctorID"=? AND r."Status"='PENDING'
                    AND {REVIEW_SHARE_ACTIVE}
                """,
                (next_status, accepting, rejection_reason, accepting, request_id, doctor_id),
            )
            if cursor.rowcount != 1:
                raise HTTPException(status_code=409, detail="Quy?n chia s? k?t qu? AI ?? h?t hi?u l?c.")

            cursor.execute(
                """
                INSERT INTO dbo."Notifications" ("UserID","RequestID","Title","Content","NotificationType","IsRead","CreatedAt")
                VALUES (?,?,?,?,?,0,(CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
                """,
                (request.UserID, request_id, title,
                 "Xem chi tiết trong danh sách yêu cầu xem xét." if accepting else "Mở yêu cầu để xem lý do từ chối.",
                 notification),
            )
            cursor.execute(
                """
                INSERT INTO dbo."AuditLogs" ("UserID","Action","Module","Description","Status","CreatedAt")
                VALUES (?,?,'ReviewRequest',?,'Success',(CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
                """,
                (int(current_user["UserID"]), action, f"RequestID={request_id}; Status={next_status}"),
            )
            connection.commit()
        except HTTPException:
            connection.rollback()
            raise
        except DBError as exc:
            connection.rollback()
            if getattr(exc, "sqlstate", None) == "40001":
                raise HTTPException(status_code=409, detail="Y?u c?u ?ang ???c c?p nh?t. Vui l?ng t?i l?i.") from None
            raise HTTPException(status_code=500, detail="Kh?ng th? c?p nh?t y?u c?u xem x?t.") from None

    return {"success": True, "request_id": request_id, "status": next_status}


# ==========================================
# 7. KET QUA AI DUOC CHIA SE
# ==========================================

@router.get("/shared-analyses")
def doctor_shared_analyses(
    current_user=Depends(require_verified_doctor)
):

    doctor_id = int(
        current_user["doctor_profile"]["DoctorID"]
    )

    with get_connection() as connection:

        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                s."ShareID",
                s."AnalysisID",
                s."OwnerUserID",
                s."SharedAt",
                s."ExpiresAt",
                h."Prediction",
                h."Confidence",
                h."ModelName",
                h."AnalyzedAt",
                review."RequestID"
            FROM dbo."AnalysisShares" s

            INNER JOIN dbo."AnalysisHistory" h
                ON h."AnalysisID" = s."AnalysisID" AND h."UserID" = s."OwnerUserID"

            LEFT JOIN LATERAL (
                SELECT r."RequestID" FROM dbo."ReviewRequests" r
                WHERE r."ShareID" = s."ShareID" AND r."AnalysisID" = s."AnalysisID"
                    AND r."DoctorID" = s."DoctorID" AND r."UserID" = s."OwnerUserID"
                    AND r."Status" IN ('IN_REVIEW', 'COMPLETED')
                ORDER BY r."RequestID" DESC
                LIMIT 1
            ) review ON TRUE

            WHERE s."DoctorID" = ?
                AND s."IsActive" = 1
                AND s."RevokedAt" IS NULL
                AND (
                    s."ExpiresAt" IS NULL
                    OR s."ExpiresAt" > (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
                )

            ORDER BY s."SharedAt" DESC
            """,
            (doctor_id,),
        )

        rows = cursor.fetchall()

    items = [
        {
            "share_id": row[0],
            "analysis_id": row[1],
            "owner_user_id": row[2],

            "shared_at": (
                row[3].isoformat()
                if row[3]
                else None
            ),

            "expires_at": (
                row[4].isoformat()
                if row[4]
                else None
            ),

            "prediction": row[5],
            "confidence": row[6],
            "model_name": row[7],
            "request_id": row[9],

            "analyzed_at": (
                row[8].isoformat()
                if row[8]
                else None
            ),
        }

        for row in rows
    ]

    return {
        "total": len(items),
        "items": items,
    }


# ==========================================
# 10. VALIDATION HO SO CHUYEN MON
# ==========================================

class DoctorProfileRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    specialization: str = Field(
        min_length=2,
        max_length=200
    )

    qualification: str = Field(
        min_length=1,
        max_length=200
    )

    workplace: str = Field(
        min_length=1,
        max_length=250
    )

    years_of_experience: int = Field(
        ge=0,
        le=80
    )

    biography: str = Field(
        min_length=1,
        max_length=5000
    )

    @field_validator(
        "full_name",
        "specialization"
    )
    @classmethod
    def validate_required_text(cls, value):

        if not value.strip():

            raise ValueError(
                "Không được để trống"
            )

        return value.strip()


# ==========================================
# 11. PHAN HOI SAU KHI LUU HO SO
# ==========================================

def _doctor_profile_response(
    user_id: int,
    message: str,
    account_active: bool = True
):

    profile = get_doctor_profile_by_user_id(
        user_id
    )

    return {
        "message": message,
        "profile": _serialize_profile(profile),
        "verification": _verification_payload(profile, account_active),
    }


# ==========================================
# 12. TAO HO SO CHUYEN MON BAC SI
# ==========================================

@router.post("/profile", status_code=201)
def create_doctor_profile(
    payload: DoctorProfileRequest,
    current_user=Depends(require_doctor)
):

    user_id = int(current_user["UserID"])

    try:

        with get_connection() as connection:

            cursor = connection.cursor()

            # Kiem tra tai khoan da co ho so hay chua
            cursor.execute(
                """
                SELECT "DoctorID"

                FROM dbo."DoctorProfiles"

                WHERE "UserID" = ?
                FOR UPDATE
                """,
                (user_id,),
            )

            if cursor.fetchone():

                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Tài khoản đã có hồ sơ chuyên môn."
                    )
                )

            # Tao ho so moi voi trang thai cho xac minh
            cursor.execute(
                """
                INSERT INTO dbo."DoctorProfiles" (
                    "UserID",
                    "FullName",
                    "Specialization",
                    "Qualification",
                    "Workplace",
                    "YearsOfExperience",
                    "Biography",
                    "VerificationStatus",
                    "IsDemo",
                    "IsActive",
                    "CreatedAt",
                    "UpdatedAt"
                )

                VALUES (
                    ?, ?, ?, ?, ?, ?, ?,
                    'PENDING',
                    ?,
                    1,
                    (CURRENT_TIMESTAMP AT TIME ZONE 'UTC'),
                    (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
                )
                """,
                (
                    user_id,
                    payload.full_name,
                    payload.specialization,
                    payload.qualification,
                    payload.workplace,
                    payload.years_of_experience,
                    payload.biography,
                    runtime_environment.DEMO_MODE,
                ),
            )

            broadcast_notice(cursor, DOCTOR_REGISTERED)
            insert_audit_log(cursor, user_id, "CREATE_DOCTOR_PROFILE", "DoctorManagement", "Tạo hồ sơ chờ xét duyệt.")
            connection.commit()

    except DBIntegrityError:

        raise HTTPException(
            status_code=409,
            detail=(
                "Không thể tạo hồ sơ do xung đột dữ liệu."
            )
        )

    return _doctor_profile_response(
        user_id,
        (
            "Đã tạo hồ sơ bác sĩ "
            "và gửi chờ xác minh."
        ),
        bool(current_user.get("IsActive", True)),
    )


# ==========================================
# 13. CAP NHAT HO SO CHUYEN MON
# ==========================================

@router.put("/profile")
def update_doctor_profile(
    payload: DoctorProfileRequest,
    current_user=Depends(require_doctor)
):

    user_id = int(current_user["UserID"])

    with get_connection() as connection:

        cursor = connection.cursor()

        # Kiem tra ho so hien tai
        cursor.execute(
            """
            SELECT
                "VerificationStatus",
                "IsActive"

            FROM dbo."DoctorProfiles"

            WHERE "UserID" = ?
            FOR UPDATE
            """,
            (user_id,),
        )

        row = cursor.fetchone()

        # Ho so khong ton tai
        if not row:

            raise HTTPException(
                status_code=404,
                detail="Chưa có hồ sơ chuyên môn."
            )

        # Ho so bi vo hieu hoa
        if not row[1]:

            raise HTTPException(
                status_code=403,
                detail=(
                    "Hồ sơ chuyên môn đang bị vô hiệu hóa."
                )
            )

        status = str(
            row[0]
        ).strip().upper()

        # Cho phep gui lai sau khi bi tu choi hoac thu hoi.
        # Ho so dang VERIFIED khong duoc reset ve PENDING qua API chinh sua.
        if status not in {"PENDING", "REJECTED", "REVOKED"}:

            raise HTTPException(
                status_code=409,
                detail=(
                    "Hồ sơ đã được xác minh. "
                    "Vui lòng liên hệ Admin trước khi thay đổi hồ sơ."
                )
            )

        # Cap nhat thong tin va yeu cau xac minh lai
        cursor.execute(
            """
            UPDATE dbo."DoctorProfiles"

            SET
                "FullName" = ?,
                "Specialization" = ?,
                "Qualification" = ?,
                "Workplace" = ?,
                "YearsOfExperience" = ?,
                "Biography" = ?,

                "VerificationStatus" = 'PENDING',
                "VerifiedBy" = NULL,
                "VerifiedAt" = NULL,
                "VerificationNote" = NULL,

                "UpdatedAt" = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')

            WHERE "UserID" = ?
            """,
            (
                payload.full_name,
                payload.specialization,
                payload.qualification,
                payload.workplace,
                payload.years_of_experience,
                payload.biography,
                user_id,
            ),
        )

        if status in {"REJECTED", "REVOKED"}:
            broadcast_notice(cursor, DOCTOR_RESUBMITTED)
            insert_audit_log(cursor, user_id, "RESUBMIT_DOCTOR_PROFILE", "DoctorManagement", "Gửi lại hồ sơ chờ xét duyệt.")
        connection.commit()

    return _doctor_profile_response(
        user_id,
        (
            "Cập nhật hồ sơ thành công. "
            "Hồ sơ cần được xác minh lại."
        ),
        bool(current_user.get("IsActive", True)),
    )



