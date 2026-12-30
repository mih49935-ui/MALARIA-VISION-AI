import hashlib
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from db import get_connection
from security import require_admin


router = APIRouter(
    prefix="/api/admin/doctors",
    tags=["Admin Doctor Management"]
)


# ==========================================
# 1. REQUEST MODEL
# ==========================================

class DoctorDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    credentials_checked: StrictBool = False
    revision: str | None = Field(default=None, max_length=64)
    note: str = Field(default="", max_length=350)


# ==========================================
# 2. SERIALIZE DOCTOR PROFILE
# ==========================================

def profile_revision(row):
    # Compare the complete record shown to the reviewer, including its update time.
    return hashlib.sha256(json.dumps(list(row), default=str).encode()).hexdigest()


def serialize_doctor(row):
    return {
        "doctor_id": row[0],
        "user_id": row[1],
        "full_name": row[2],
        "email": row[3],
        "specialization": row[4],
        "qualification": row[5],
        "workplace": row[6],
        "years_of_experience": row[7],
        "biography": row[8],
        "verification_status": row[9],
        "verified_by": row[10],
        "verified_at": (
            row[11].isoformat() if row[11] else None
        ),
        "verification_note": row[12],
        "is_demo": bool(row[13]),
        "is_active": bool(row[14]),
        "created_at": (
            row[15].isoformat() if row[15] else None
        ),
        "updated_at": (
            row[16].isoformat() if row[16] else None
        ),
        "account_active": bool(row[17]),
        "simulation_only": bool(row[13]),
    }


DOCTOR_SELECT = """
    SELECT
        d."DoctorID",
        d."UserID",
        d."FullName",
        u."Email",
        d."Specialization",
        d."Qualification",
        d."Workplace",
        d."YearsOfExperience",
        d."Biography",
        d."VerificationStatus",
        d."VerifiedBy",
        d."VerifiedAt",
        d."VerificationNote",
        d."IsDemo",
        d."IsActive",
        d."CreatedAt",
        d."UpdatedAt",
        u."IsActive"
    FROM dbo."DoctorProfiles" d
    INNER JOIN dbo."Users" u
        ON u."UserID" = d."UserID"
"""


# ==========================================
# 3. DANH SACH HO SO BAC SI
# ==========================================

@router.get("")
def get_doctors(
    search: str = Query(default="", max_length=150),
    status: str = Query(default="ALL"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
    current_user=Depends(require_admin),
):
    status = status.strip().upper()

    allowed_statuses = {
        "ALL",
        "PENDING",
        "VERIFIED",
        "REJECTED",
        "REVOKED",
    }

    if status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Trạng thái xác minh không hợp lệ."
        )

    conditions = ['u."Role" = \'Doctor\'']
    params = []

    if search.strip():
        keyword = f"%{search.strip()}%"

        conditions.append("""
            (
                d."FullName" ILIKE ?
                OR u."Email" ILIKE ?
                OR d."Specialization" ILIKE ?
                OR d."Workplace" ILIKE ?
            )
        """)

        params.extend([keyword] * 4)

    if status != "ALL":
        conditions.append('d."VerificationStatus" = ?')
        params.append(status)

    where_sql = " WHERE " + " AND ".join(conditions)
    offset = (page - 1) * page_size

    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT COUNT(*)
            FROM dbo."DoctorProfiles" d
            INNER JOIN dbo."Users" u
                ON u."UserID" = d."UserID"
            """ + where_sql,
            tuple(params),
        )

        total = int(cursor.fetchone()[0])

        cursor.execute(
            DOCTOR_SELECT
            + where_sql
            + """
                ORDER BY
                    CASE
                        WHEN d."VerificationStatus" = 'PENDING'
                        THEN 0 ELSE 1
                    END,
                    d."CreatedAt" DESC,
                    d."DoctorID" DESC
                OFFSET ? LIMIT ?
            """,
            tuple(params + [offset, page_size]),
        )

        items = [
            serialize_doctor(row)
            for row in cursor.fetchall()
        ]

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (
            (total + page_size - 1) // page_size
        ),
        "items": items,
    }


# ==========================================
# 4. THONG KE HO SO BAC SI
# ==========================================

@router.get("/statistics")
def doctor_statistics(
    current_user=Depends(require_admin),
):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*),
                SUM(CASE WHEN d."VerificationStatus" =
                    'PENDING' THEN 1 ELSE 0 END),
                SUM(CASE WHEN d."VerificationStatus" =
                    'VERIFIED' THEN 1 ELSE 0 END),
                SUM(CASE WHEN d."VerificationStatus" =
                    'REJECTED' THEN 1 ELSE 0 END),
                SUM(CASE WHEN d."VerificationStatus" =
                    'REVOKED' THEN 1 ELSE 0 END)
            FROM dbo."DoctorProfiles" d
            INNER JOIN dbo."Users" u
                ON u."UserID" = d."UserID"
            WHERE u."Role" = 'Doctor'
        """)

        row = cursor.fetchone()

    return {
        "total": int(row[0] or 0),
        "pending": int(row[1] or 0),
        "verified": int(row[2] or 0),
        "rejected": int(row[3] or 0),
        "revoked": int(row[4] or 0),
    }


# ==========================================
# 5. CHI TIET HO SO
# ==========================================

@router.get("/{doctor_id}")
def get_doctor_detail(
    doctor_id: int,
    current_user=Depends(require_admin),
):
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            DOCTOR_SELECT + """
                WHERE d."DoctorID" = ?
                AND u."Role" = 'Doctor'
            """,
            (doctor_id,),
        )

        row = cursor.fetchone()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="Không tìm thấy hồ sơ bác sĩ."
        )

    return {**serialize_doctor(row), "revision": profile_revision(row)}


# ==========================================
# 6. XU LY XET DUYET
# ==========================================

def process_doctor_decision(
    doctor_id: int,
    admin_id: int,
    decision: str,
    note: str,
    credentials_checked: bool = False,
    revision: str | None = None,
):
    note = " ".join(note.split())
    if len(note.encode("utf-16-le")) > 700:
        raise HTTPException(400, "Lý do quá dài.")

    decisions = {
        "VERIFIED": {
            "allowed": {"PENDING"},
            "title": "Hồ sơ chuyên môn đã được xác minh",
            "content": (
                "Admin đã phê duyệt hồ sơ chuyên môn "
                "của bạn."
            ),
            "notification_type": "DOCTOR_VERIFIED",
            "action": "DOCTOR_VERIFY",
        },
        "REJECTED": {
            "allowed": {"PENDING"},
            "title": "Hồ sơ chuyên môn bị từ chối",
            "content": (
                "Hồ sơ chuyên môn của bạn "
                "chưa được phê duyệt."
            ),
            "notification_type": "SYSTEM",
            "action": "DOCTOR_REJECT",
        },
        "REVOKED": {
            "allowed": {"VERIFIED"},
            "title": "Xác minh chuyên môn đã bị thu hồi",
            "content": (
                "Quyền truy cập nghiệp vụ chuyên môn "
                "của bạn đã bị thu hồi."
            ),
            "notification_type": "SECURITY",
            "action": "DOCTOR_REVOKE",
        },
    }

    config = decisions[decision]

    if decision in {"REJECTED", "REVOKED"} and not note:
        raise HTTPException(
            status_code=400,
            detail="Vui lòng nhập lý do."
        )

    with get_connection() as conn:
        cursor = conn.cursor()

        try:
            actor = cursor.execute(
                'SELECT "Role", "IsActive" FROM dbo."Users" WHERE "UserID"=? FOR UPDATE', admin_id
            ).fetchone()
            if not actor or actor[0] != "Admin" or not actor[1]:
                raise HTTPException(403, "Không có quyền xét duyệt.")
            cursor.execute("""
                SELECT
                    d."UserID",
                    d."VerificationStatus",
                    d."IsActive",
                    u."IsActive",
                    u."Role",
                    d."IsDemo"
                FROM dbo."DoctorProfiles" d
                INNER JOIN dbo."Users" u
                    ON u."UserID" = d."UserID"
                WHERE d."DoctorID" = ?
                FOR UPDATE OF d, u
            """, (doctor_id,))

            row = cursor.fetchone()

            if not row:
                raise HTTPException(
                    status_code=404,
                    detail="Không tìm thấy hồ sơ bác sĩ."
                )

            user_id = int(row[0])
            old_status = str(row[1]).strip().upper()
            profile_active = bool(row[2])
            account_active = bool(row[3])
            role = str(row[4])
            is_demo = bool(row[5])

            if user_id == admin_id:
                raise HTTPException(
                    status_code=403,
                    detail="Không được tự xác minh hồ sơ."
                )

            if role != "Doctor":
                raise HTTPException(
                    status_code=409,
                    detail="Tài khoản không có vai trò bác sĩ."
                )

            if old_status not in config["allowed"]:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Không thể thực hiện thao tác "
                        "với trạng thái hiện tại."
                    )
                )

            if decision == "VERIFIED":
                if not profile_active or not account_active:
                    raise HTTPException(
                        status_code=409,
                        detail="Tài khoản hoặc hồ sơ đã bị khóa."
                    )

                if not is_demo:
                    if not credentials_checked or not note:
                        raise HTTPException(400, "Cần xác nhận đối chiếu danh tính, bằng cấp và ghi lý do.")
                    reviewed = cursor.execute(DOCTOR_SELECT + ' WHERE d."DoctorID"=?', doctor_id).fetchone()
                    if revision != profile_revision(reviewed):
                        raise HTTPException(409, "Hồ sơ đã thay đổi. Hãy mở lại chi tiết để kiểm tra.")
                    if reviewed[7] is None or not all(str(reviewed[i] or "").strip() for i in (2, 4, 5, 6, 8)):
                        raise HTTPException(409, "Hồ sơ chưa đầy đủ. Yêu cầu bác sĩ bổ sung.")

                verification_note = note.strip() if note.strip() else ""
                if is_demo:
                    verification_note = (
                        (verification_note + " | " if verification_note else "")
                        + "XÁC MINH MÔ PHỎNG - không thay thế xác minh bằng cấp hành nghề thật"
                    )

                cursor.execute("""
                    UPDATE dbo."DoctorProfiles"
                    SET
                        "VerificationStatus" = 'VERIFIED',
                        "VerifiedBy" = ?,
                        "VerifiedAt" = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC'),
                        "VerificationNote" = ?,
                        "UpdatedAt" = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
                    WHERE "DoctorID" = ?
                """, (
                    admin_id,
                    verification_note or None,
                    doctor_id,
                ))

            else:
                cursor.execute("""
                    UPDATE dbo."DoctorProfiles"
                    SET
                        "VerificationStatus" = ?,
                        "VerifiedBy" = NULL,
                        "VerifiedAt" = NULL,
                        "VerificationNote" = ?,
                        "UpdatedAt" = (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')
                    WHERE "DoctorID" = ?
                """, (
                    decision,
                    note,
                    doctor_id,
                ))

            # Tao thong bao cho bac si
            title = config["title"]
            content = config["content"]
            if is_demo and decision == "VERIFIED":
                title = "Đã phê duyệt hồ sơ demo"
                content = "Hồ sơ được phê duyệt cho hoạt động mô phỏng. Xem chi tiết trong trạng thái hồ sơ."
            elif is_demo and decision == "REVOKED":
                title = "Phê duyệt hồ sơ demo đã bị thu hồi"
                content = "Quyền thực hiện nghiệp vụ mô phỏng đã bị thu hồi."
            if note:
                content += " Xem ghi chú trong hồ sơ của bạn."

            cursor.execute("""
                INSERT INTO dbo."Notifications"
                (
                    "UserID",
                    "RequestID",
                    "Title",
                    "Content",
                    "NotificationType",
                    "IsRead",
                    "CreatedAt"
                )
                VALUES
                (?, NULL, ?, ?, ?, 0, (CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
            """, (
                user_id,
                title,
                content,
                config["notification_type"],
            ))

            # Ghi nhat ky hoat dong Admin
            description = (
                f"DoctorID={doctor_id}; "
                f"UserID={user_id}; "
                f"{old_status} -> {decision}; IsDemo={int(is_demo)}; "
                f"{note or 'Phê duyệt mô phỏng'}"
            )

            cursor.execute("""
                INSERT INTO dbo."AuditLogs"
                (
                    "UserID",
                    "Action",
                    "Module",
                    "Description",
                    "Status",
                    "CreatedAt"
                )
                VALUES
                (?, ?, ?, ?, 'Success', (CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
            """, (
                admin_id,
                config["action"],
                "DoctorManagement",
                description[:500],
            ))

            conn.commit()

        except Exception:
            conn.rollback()
            raise

    return {
        "success": True,
        "doctor_id": doctor_id,
        "previous_status": old_status,
        "verification_status": decision,
        "message": title,
        "is_demo": is_demo,
        "simulation_only": is_demo,
    }


# ==========================================
# 7. PHE DUYET HO SO
# ==========================================

@router.post("/{doctor_id}/verify")
def verify_doctor(
    doctor_id: int,
    payload: DoctorDecisionRequest,
    current_user=Depends(require_admin),
):
    return process_doctor_decision(
        doctor_id=doctor_id,
        admin_id=int(current_user["UserID"]),
        decision="VERIFIED",
        credentials_checked=payload.credentials_checked,
        revision=payload.revision,
        note=payload.note,
    )


# ==========================================
# 8. TU CHOI HO SO
# ==========================================

@router.post("/{doctor_id}/reject")
def reject_doctor(
    doctor_id: int,
    payload: DoctorDecisionRequest,
    current_user=Depends(require_admin),
):
    return process_doctor_decision(
        doctor_id=doctor_id,
        admin_id=int(current_user["UserID"]),
        decision="REJECTED",
        note=payload.note,
    )


# ==========================================
# 9. THU HOI XAC MINH
# ==========================================

@router.post("/{doctor_id}/revoke")
def revoke_doctor(
    doctor_id: int,
    payload: DoctorDecisionRequest,
    current_user=Depends(require_admin),
):
    return process_doctor_decision(
        doctor_id=doctor_id,
        admin_id=int(current_user["UserID"]),
        decision="REVOKED",
        note=payload.note,
    )
