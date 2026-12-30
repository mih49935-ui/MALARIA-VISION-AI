from datetime import timezone
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pydantic import BaseModel, ConfigDict
import runtime_environment

from audit_service import insert_audit_log
from db import get_connection
from notification_service import (
    ADMIN_NOTICES, ADMIN_ACCOUNT_CHANGED, ADMIN_LOGIN_LIMITED, ANNOUNCEMENTS, DOCTOR_REGISTERED,
    DOCTOR_RESUBMITTED, SYSTEM_ERROR, broadcast_notice,
)
from security import require_admin, require_doctor, require_user


NotificationID = Annotated[int, Path(ge=1, le=2147483647)]
NotificationType = Literal[
    "SYSTEM", "SECURITY", "REVIEW_REQUEST", "REVIEW_ACCEPTED", "REVIEW_REJECTED",
    "REVIEW_COMPLETED", "REVIEW_CANCELLED", "NEW_MESSAGE", "SHARE_REVOKED", "DOCTOR_VERIFIED",
]
ADMIN_TOPICS = {(notice.kind, notice.title): notice for notice in ADMIN_NOTICES}
EXACT_TITLE = 'n."Title"'
EXACT_TYPE = 'n."NotificationType"'


def inbox(role, user_id):
    scope = 'n."UserID"=?'
    params = [user_id]
    if role == "admin":
        # An account that changed roles can still have its former role's notices.
        topics = " OR ".join(f"({EXACT_TYPE}=? AND {EXACT_TITLE}=?)" for _ in ADMIN_TOPICS)
        scope += f' AND n."RequestID" IS NULL AND ({topics})'
        params.extend(value for topic in ADMIN_TOPICS for value in topic)
    else:
        participant = 'r."UserID"' if role == "user" else 'd."UserID"'
        scope += (
            ' AND (n."RequestID" IS NULL OR EXISTS (SELECT 1 FROM dbo."ReviewRequests" r '
            'JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" '
            f'WHERE r."RequestID"=n."RequestID" AND {participant}=n."UserID"))'
        )
    return scope, params


def select_rows(role, clause, order=""):
    owner = 'r."UserID"=n."UserID"' if role == "user" else 'd."UserID"=n."UserID"'
    if role == "admin":
        context = "NULL AS linked_request, CAST(0 AS smallint) AS can_open_conversation"
        joins = ""
    else:
        joins = """
            LEFT JOIN dbo."ReviewRequests" r ON r."RequestID"=n."RequestID"
            LEFT JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID"
            LEFT JOIN dbo."Users" dr_account ON dr_account."UserID"=d."UserID"
            LEFT JOIN dbo."Users" owner_account ON owner_account."UserID"=r."UserID"
            LEFT JOIN dbo."AnalysisShares" s ON s."ShareID"=r."ShareID" AND s."OwnerUserID"=r."UserID"
                AND s."DoctorID"=r."DoctorID" AND s."AnalysisID"=r."AnalysisID"
        """
        context = f"""
            CASE WHEN {owner} THEN r."RequestID" END AS linked_request,
            CASE WHEN {owner} AND r."Status" IN ('IN_REVIEW','COMPLETED') AND r."AcceptedAt" IS NOT NULL
                AND s."IsActive"=1 AND s."RevokedAt" IS NULL
                AND (s."ExpiresAt" IS NULL OR s."ExpiresAt">(CURRENT_TIMESTAMP AT TIME ZONE 'UTC'))
                AND d."VerificationStatus"='VERIFIED' AND d."IsActive"=1 AND dr_account."IsActive"=1
                AND dr_account."Role"='Doctor' AND (d."IsDemo"=0 OR {int(runtime_environment.DEMO_CLINICAL_ACCESS)}=1)
                AND owner_account."IsActive"=1 AND owner_account."Role"='User'
                THEN 1 ELSE 0 END AS can_open_conversation
        """
    return (
        'SELECT n."NotificationID",n."Title",n."Content",n."NotificationType",n."IsRead",n."ReadAt",n."CreatedAt",'
        f'{context} FROM dbo."Notifications" n {joins} WHERE {clause} {order}'
    )


def utc(value):
    return value.replace(tzinfo=timezone.utc).isoformat() if value is not None else None


def serialize(row, role):
    notice_type = row.NotificationType
    title, content = row.Title, row.Content
    request_id = row.linked_request
    navigation = None
    if request_id is not None:
        if notice_type == "NEW_MESSAGE" and row.can_open_conversation:
            route = f"/{role}/consultations/{request_id}"
        elif role == "doctor":
            route = f"/doctor/reviews/{request_id}"
        else:
            route = "/user/review-requests"
        navigation = {"route": route, "request_id": request_id}
    elif role == "admin":
        template = ADMIN_TOPICS[(notice_type.rstrip(" "), title.rstrip(" "))]
        # Never relay historical or arbitrary content to an Admin.
        title, content = template.title, template.content
        if template in (DOCTOR_REGISTERED, DOCTOR_RESUBMITTED):
            navigation = {"route": "/admin/doctors"}
        elif template in (ADMIN_ACCOUNT_CHANGED, ADMIN_LOGIN_LIMITED):
            navigation = {"route": "/admin/security"}
        elif template == SYSTEM_ERROR:
            navigation = {"route": "/admin/audit"}
        elif notice_type == "SECURITY":
            navigation = {"route": "/admin/settings"}
    elif role == "doctor" and (notice_type == "DOCTOR_VERIFIED" or
            title in {"Hồ sơ chuyên môn bị từ chối", "Xác minh chuyên môn đã bị thu hồi", "Phê duyệt hồ sơ demo đã bị thu hồi"}):
        navigation = {"route": "/doctor/verification"}
    elif notice_type == "SECURITY":
        navigation = {"route": f"/{role}/settings"}

    return {
        "notification_id": row.NotificationID, "request_id": request_id, "title": title, "content": content,
        "notification_type": notice_type, "is_read": bool(row.IsRead),
        "read_at": utc(row.ReadAt), "created_at": utc(row.CreatedAt), "navigation": navigation,
    }


def notification_router(role, authorization):
    router = APIRouter(prefix=f"/api/{role}/notifications", tags=["Notifications"])
    Owner = Annotated[dict, Depends(authorization)]

    @router.get("")
    def list_notifications(
        current: Owner,
        page: Annotated[int, Query(ge=1, le=1000000)] = 1,
        page_size: Annotated[int, Query(ge=1, le=100)] = 100,
        notification_type: NotificationType | None = None,
        is_read: bool | None = None,
        q: Annotated[str, Query(max_length=150)] = "",
    ):
        where, params = inbox(role, current["UserID"])
        if notification_type is not None:
            where += ' AND n."NotificationType"=?'
            params.append(notification_type)
        if is_read is not None:
            where += ' AND n."IsRead"=?'
            params.append(is_read)
        if q.strip():
            term = q.strip().replace("~", "~~").replace("%", "~%").replace("_", "~_")
            if role == "admin":
                # Search the same safe text the Admin sees, not arbitrary stored content.
                matches = [topic for topic, template in ADMIN_TOPICS.items()
                           if q.strip().casefold() in f"{template.title} {template.content}".casefold()]
                if matches:
                    where += " AND (" + " OR ".join(f"({EXACT_TYPE}=? AND {EXACT_TITLE}=?)" for _ in matches) + ")"
                    params.extend(value for topic in matches for value in topic)
                else:
                    where += " AND 1=0"
            else:
                where += ' AND (n."Title" ILIKE ? ESCAPE \'~\' OR n."Content" ILIKE ? ESCAPE \'~\')'
                params.extend((f"%{term}%", f"%{term}%"))
        with get_connection() as conn:
            cursor = conn.cursor()
            total = cursor.execute(f'SELECT COUNT(*) FROM dbo."Notifications" n WHERE {where}', *params).fetchval()
            rows = cursor.execute(select_rows(role, where,
                'ORDER BY n."CreatedAt" DESC,n."NotificationID" DESC OFFSET ? LIMIT ?'),
                *params, (page - 1) * page_size, page_size).fetchall()
        result = {"items": [serialize(row, role) for row in rows], "total": total,
                  "page": page, "page_size": page_size, "total_pages": max(1, (total + page_size - 1) // page_size)}
        if role == "user":
            result["feature_ready"] = False  # Legacy frontend field.
        return result

    @router.get("/unread-count")
    def unread_count(current: Owner):
        where, params = inbox(role, current["UserID"])
        with get_connection() as conn:
            count = conn.cursor().execute(
                f'SELECT COUNT(*) FROM dbo."Notifications" n WHERE {where} AND n."IsRead"=0', *params,
            ).fetchval()
        return {"unread_count": count}

    @router.patch("/read-all")
    def mark_all_read(current: Owner):
        where, params = inbox(role, current["UserID"])
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE dbo."Notifications" AS n SET "IsRead"=1,"ReadAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
                           f'WHERE {where} AND n."IsRead"=0', *params)
            updated = cursor.rowcount
            conn.commit()
        return {"success": True, "updated": updated}

    @router.get("/{notification_id}")
    def detail(notification_id: NotificationID, current: Owner):
        where, params = inbox(role, current["UserID"])
        with get_connection() as conn:
            row = conn.cursor().execute(select_rows(role, where + ' AND n."NotificationID"=?'), *params, notification_id).fetchone()
        if row is None:
            raise HTTPException(404, "Không tìm thấy thông báo.")
        return serialize(row, role)

    @router.patch("/{notification_id}/read")
    def mark_read(notification_id: NotificationID, current: Owner):
        where, params = inbox(role, current["UserID"])
        where += ' AND n."NotificationID"=?'
        with get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('UPDATE dbo."Notifications" AS n SET "IsRead"=1,"ReadAt"=COALESCE(n."ReadAt",(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) '
                           f"WHERE {where}", *params, notification_id)
            if cursor.rowcount == 0:
                raise HTTPException(404, "Không tìm thấy thông báo.")
            conn.commit()
        return {"success": True, "notification_id": notification_id}

    return router


admin_router = notification_router("admin", require_admin)
doctor_router = notification_router("doctor", require_doctor)
user_router = notification_router("user", require_user)


class Announcement(BaseModel):
    model_config = ConfigDict(extra="forbid")
    template: Literal["maintenance", "service_restored"]
    audience: Literal["all", "user", "doctor", "admin"] = "all"


@admin_router.post("/announcements")
def publish_announcement(payload: Announcement, current: Annotated[dict, Depends(require_admin)]):
    roles = ("User", "Doctor", "Admin") if payload.audience == "all" else (payload.audience.title(),)
    with get_connection() as conn:
        cursor = conn.cursor()
        inserted = broadcast_notice(cursor, ANNOUNCEMENTS[payload.template], roles, cooldown_minutes=15)
        if inserted:
            insert_audit_log(cursor, current["UserID"], "PUBLISH_SYSTEM_NOTICE", "Notifications",
                             f"Template={payload.template}; Audience={payload.audience}; Count={inserted}")
        conn.commit()
    return {"created": inserted}
