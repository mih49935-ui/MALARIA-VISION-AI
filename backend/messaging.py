from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, StringConstraints

import runtime_environment
from db import DBError, get_connection, row_to_dict
from doctor import REVIEW_SHARE_ACTIVE
from notification_service import SHARE_REVOKED, notify_user
from security import require_user, require_verified_doctor


RequestID = Annotated[int, Path(ge=1, le=2147483647)]
Page = Annotated[int, Query(ge=1, le=1000000)]
PageSize = Annotated[int, Query(ge=1, le=100)]
BeforeID = Annotated[int | None, Query(ge=1, le=2147483647)]
MESSAGE_LIMIT_PER_MINUTE = 10

CONVERSATION_FROM = """
    FROM dbo."ReviewRequests" r
    JOIN dbo."AnalysisShares" s
      ON s."ShareID"=r."ShareID" AND s."AnalysisID"=r."AnalysisID"
      AND s."OwnerUserID"=r."UserID" AND s."DoctorID"=r."DoctorID"
    JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID"
    JOIN dbo."Users" du ON du."UserID"=d."UserID"
    JOIN dbo."Users" u ON u."UserID"=r."UserID"
"""
ELIGIBILITY = f"""
    WHERE r."Status" IN ('IN_REVIEW','COMPLETED') AND r."AcceptedAt" IS NOT NULL
      AND {REVIEW_SHARE_ACTIVE}
      AND d."IsActive"=1 AND d."VerificationStatus"='VERIFIED' AND (d."IsDemo"=0 OR ?=1)
      AND du."IsActive"=1 AND du."Role"='Doctor' AND u."IsActive"=1 AND u."Role"='User'
"""
CONVERSATION_FIELDS = """
    r."RequestID" AS request_id, r."Title" AS title, r."Status" AS status,
    r."CreatedAt" AS created_at, r."AcceptedAt" AS accepted_at, r."DoctorID" AS doctor_id,
    r."UserID" AS user_id, d."UserID" AS doctor_user_id, d."FullName" AS doctor_name,
    u."FullName" AS user_name, d."Specialization" AS doctor_specialization, r."AnalysisID" AS analysis_id
"""
MESSAGE_FIELDS = """
    m."MessageID" AS message_id, m."RequestID" AS request_id, m."SenderUserID" AS sender_user_id,
    m."ReceiverUserID" AS receiver_user_id, m."MessageContent" AS content,
    m."IsRead" AS is_read, m."ReadAt" AS read_at, m."CreatedAt" AS created_at
"""
PAIR = """((m."SenderUserID"=? AND m."ReceiverUserID"=?)
    OR (m."SenderUserID"=? AND m."ReceiverUserID"=?))"""


class SendMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    client_message_id: UUID
    content: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


@contextmanager
def messaging_cursor(response):
    response.headers["Cache-Control"] = "private, no-store"
    with get_connection() as connection:
        cursor = connection.cursor()
        try:
            if not cursor.execute(
                "SELECT 1 FROM information_schema.columns WHERE table_schema='dbo' AND table_name='ConsultationMessages' AND column_name='ClientMessageID'"
            ).fetchval():
                raise HTTPException(503, "Tính năng hỏi đáp chưa sẵn sàng.")
            yield cursor
            connection.commit()
        except Exception as exc:
            connection.rollback()
            if isinstance(exc, DBError):
                if getattr(exc, "sqlstate", None) == "40001":
                    raise HTTPException(409, "Hội thoại đang thay đổi. Vui lòng thử lại.") from None
                raise HTTPException(500, "Không thể truy cập dữ liệu hội thoại.") from None
            raise


def record(cursor, row):
    return {
        key: value.replace(tzinfo=timezone.utc) if isinstance(value, datetime) else value
        for key, value in row_to_dict(cursor, row).items()
    }


def scope(current, is_doctor):
    if is_doctor:
        return 'r."DoctorID"=?', int(current["doctor_profile"]["DoctorID"])
    return 'r."UserID"=?', int(current["UserID"])


def lock_owned_request(cursor, request_id, condition, owner):
    row = cursor.execute(
        f'SELECT r."ShareID",r."AnalysisID",r."DoctorID",r."Status",r."AcceptedAt" '
        f'FROM dbo."ReviewRequests" r '
        f'WHERE r."RequestID"=? AND {condition} FOR UPDATE OF r', request_id, owner,
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy hội thoại.")
    return row


def access(cursor, request_id, current, is_doctor, *, mutation=False):
    condition, owner = scope(current, is_doctor)
    if mutation:
        # Serialize sends, mark-read operations and withdrawals on the review row.
        lock_owned_request(cursor, request_id, condition, owner)
    row = cursor.execute(
        f'SELECT {CONVERSATION_FIELDS} {CONVERSATION_FROM} {ELIGIBILITY} AND {condition} AND r."RequestID"=?',
        runtime_environment.DEMO_CLINICAL_ACCESS, owner, request_id,
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Không tìm thấy hội thoại.")
    return record(cursor, row)


def participants(conversation, current):
    sender = int(current["UserID"])
    receiver = conversation["doctor_user_id"] if sender == conversation["user_id"] else conversation["user_id"]
    return sender, receiver


def conversation_list(cursor, current, is_doctor, page, page_size, q):
    condition, owner = scope(current, is_doctor)
    where = f"{ELIGIBILITY} AND {condition}"
    params = [runtime_environment.DEMO_CLINICAL_ACCESS, owner]
    if q.strip():
        search = q.strip().replace("~", "~~").replace("%", "~%").replace("_", "~_")
        match = f"%{search}%"
        partner_name = 'u."FullName"' if is_doctor else 'd."FullName"'
        where += (
            f' AND (r."Title" ILIKE ? ESCAPE \'~\' OR {partner_name} ILIKE ? ESCAPE \'~\' '
            'OR CAST(r."RequestID" AS varchar(20)) ILIKE ? ESCAPE \'~\')'
        )
        params.extend((match, match, match))
    total = cursor.execute(f"SELECT COUNT(*) {CONVERSATION_FROM} {where}", *params).fetchval()
    summary = """
    LEFT JOIN LATERAL (
        SELECT COUNT(*) AS message_count, MAX(m."CreatedAt") AS last_message_at,
               COUNT(CASE WHEN m."ReceiverUserID"=? AND m."IsRead"=0 THEN 1 END) AS unread_count
        FROM dbo."ConsultationMessages" m
        WHERE m."RequestID"=r."RequestID" AND
          ((m."SenderUserID"=u."UserID" AND m."ReceiverUserID"=du."UserID")
           OR (m."SenderUserID"=du."UserID" AND m."ReceiverUserID"=u."UserID"))
    ) summary ON TRUE
    LEFT JOIN LATERAL (
        SELECT LEFT(m."MessageContent", 140) AS last_message_preview
        FROM dbo."ConsultationMessages" m
        WHERE m."RequestID"=r."RequestID" AND
          ((m."SenderUserID"=u."UserID" AND m."ReceiverUserID"=du."UserID")
           OR (m."SenderUserID"=du."UserID" AND m."ReceiverUserID"=u."UserID"))
        ORDER BY m."MessageID" DESC
        LIMIT 1
    ) latest ON TRUE
    """
    rows = cursor.execute(
        f"SELECT {CONVERSATION_FIELDS}, summary.message_count, summary.unread_count, summary.last_message_at, "
        "latest.last_message_preview "
        f'{CONVERSATION_FROM} {summary} {where} ORDER BY COALESCE(summary.last_message_at,r."AcceptedAt") DESC,r."RequestID" DESC '
        "OFFSET ? LIMIT ?",
        *params, int(current["UserID"]), (page - 1) * page_size, page_size,
    ).fetchall()
    return {"items": [record(cursor, row) for row in rows], "page": page, "page_size": page_size,
            "total": total, "feature_ready": True}


def unread_stats(cursor, current, is_doctor):
    condition, owner = scope(current, is_doctor)
    sender = 'r."UserID"' if is_doctor else 'd."UserID"'
    eligible = f'SELECT r."RequestID", {sender} AS "SenderID" {CONVERSATION_FROM} {ELIGIBILITY} AND {condition}'
    row = cursor.execute(
        'SELECT COUNT(*) AS unread_count, COUNT(DISTINCT m."RequestID") AS unread_conversations '
        f'FROM ({eligible}) e JOIN dbo."ConsultationMessages" m '
        'ON m."RequestID"=e."RequestID" AND m."SenderUserID"=e."SenderID" '
        'WHERE m."ReceiverUserID"=? AND m."IsRead"=0',
        runtime_environment.DEMO_CLINICAL_ACCESS, owner, int(current["UserID"]),
    ).fetchone()
    return record(cursor, row)


def list_messages(cursor, conversation, current, before_id, limit):
    sender, receiver = participants(conversation, current)
    params = [conversation["request_id"], sender, receiver, receiver, sender]
    before = ""
    if before_id is not None:
        before = ' AND m."MessageID"<?'
        params.append(before_id)
    rows = cursor.execute(
        f'SELECT {MESSAGE_FIELDS} FROM dbo."ConsultationMessages" m '
        f'WHERE m."RequestID"=? AND {PAIR}{before} ORDER BY m."MessageID" DESC LIMIT ?',
        *params, limit + 1,
    ).fetchall()
    items = [record(cursor, row) for row in rows[:limit]]
    return {"items": items, "next_before_id": items[-1]["message_id"] if len(rows) > limit else None}


def send_message(cursor, conversation, current, payload):
    request_id = conversation["request_id"]
    sender, receiver = participants(conversation, current)
    client_id = str(payload.client_message_id)
    existing = cursor.execute(
        f'SELECT {MESSAGE_FIELDS} FROM dbo."ConsultationMessages" m '
        'WHERE m."RequestID"=? AND m."SenderUserID"=? AND m."ClientMessageID"=CAST(? AS uuid)',
        request_id, sender, client_id,
    ).fetchone()
    if existing:
        if existing.receiver_user_id != receiver or existing.content != payload.content:
            raise HTTPException(409, "Mã tin nhắn đã được dùng cho nội dung khác.")
        return record(cursor, existing), True
    recent = cursor.execute(
        'SELECT COUNT(*) FROM dbo."ConsultationMessages" '
        'WHERE "RequestID"=? AND "SenderUserID"=? AND "CreatedAt">((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') - INTERVAL \'60 seconds\')',
        request_id, sender,
    ).fetchval()
    if recent >= MESSAGE_LIMIT_PER_MINUTE:
        raise HTTPException(429, "Bạn đã gửi quá nhiều tin nhắn. Vui lòng thử lại sau.", headers={"Retry-After": "60"})
    message_id = cursor.execute(
        'INSERT INTO dbo."ConsultationMessages"("RequestID","SenderUserID","ReceiverUserID","MessageContent","ClientMessageID") '
        'VALUES (?,?,?,?,CAST(? AS uuid)) RETURNING "MessageID"',
        request_id, sender, receiver, payload.content, client_id,
    ).fetchval()
    cursor.execute(
        'INSERT INTO dbo."Notifications"("UserID","RequestID","Title","Content","NotificationType") VALUES (?,?,?,?,\'NEW_MESSAGE\')',
        receiver, request_id, "Bạn có tin nhắn mới", "Mở hội thoại để xem tin nhắn.",
    )
    cursor.execute(
        'INSERT INTO dbo."AuditLogs"("UserID","Action","Module","Description","Status","CreatedAt") '
        'VALUES (?,\'SEND_CONSULTATION_MESSAGE\',\'Consultation\',?,\'Success\',(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
        sender, f"RequestID={request_id}; MessageID={message_id}",
    )
    row = cursor.execute(
        f'SELECT {MESSAGE_FIELDS} FROM dbo."ConsultationMessages" m WHERE m."MessageID"=?', message_id,
    ).fetchone()
    return record(cursor, row), False


def mark_read(cursor, conversation, current, through_id):
    receiver, sender = participants(conversation, current)
    request_id = conversation["request_id"]
    cursor.execute(
        'UPDATE dbo."ConsultationMessages" SET "IsRead"=1,"ReadAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
        'WHERE "RequestID"=? AND "ReceiverUserID"=? AND "SenderUserID"=? AND "IsRead"=0 AND "MessageID"<=?',
        request_id, receiver, sender, through_id,
    )
    updated = cursor.rowcount
    remaining = cursor.execute(
        'SELECT COUNT(*) FROM dbo."ConsultationMessages" '
        'WHERE "RequestID"=? AND "ReceiverUserID"=? AND "SenderUserID"=? AND "IsRead"=0',
        request_id, receiver, sender,
    ).fetchval()
    if not remaining:
        cursor.execute(
            'UPDATE dbo."Notifications" SET "IsRead"=1,"ReadAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') '
            'WHERE "RequestID"=? AND "UserID"=? AND "NotificationType"=\'NEW_MESSAGE\' AND "IsRead"=0',
            request_id, receiver,
        )
    return {"request_id": request_id, "marked_read": updated, "unread_count": remaining}


def consultation_router(role, authorization, *, is_doctor):
    router = APIRouter(prefix=f"/api/{role}/consultations", tags=["Consultation messaging"])
    Participant = Annotated[dict, Depends(authorization)]

    @router.get("")
    def get_conversations(current: Participant, response: Response, page: Page = 1, page_size: PageSize = 20,
                          q: Annotated[str, Query(max_length=150)] = ""):
        with messaging_cursor(response) as cursor:
            return conversation_list(cursor, current, is_doctor, page, page_size, q)

    @router.get("/unread")
    def get_unread(current: Participant, response: Response):
        with messaging_cursor(response) as cursor:
            return unread_stats(cursor, current, is_doctor)

    @router.get("/{request_id}")
    def get_conversation(request_id: RequestID, current: Participant, response: Response):
        with messaging_cursor(response) as cursor:
            return access(cursor, request_id, current, is_doctor)

    @router.get("/{request_id}/messages")
    def get_messages(request_id: RequestID, current: Participant, response: Response,
                     before_id: BeforeID = None, limit: PageSize = 20):
        with messaging_cursor(response) as cursor:
            conversation = access(cursor, request_id, current, is_doctor)
            return list_messages(cursor, conversation, current, before_id, limit)

    @router.post("/{request_id}/messages", status_code=201, responses={200: {"description": "Idempotent replay"}})
    def post_message(request_id: RequestID, payload: SendMessage, current: Participant, response: Response):
        with messaging_cursor(response) as cursor:
            conversation = access(cursor, request_id, current, is_doctor, mutation=True)
            message, replayed = send_message(cursor, conversation, current, payload)
            if replayed:
                response.status_code = 200
            return {**message, "replayed": replayed}

    @router.patch("/{request_id}/read")
    def read_conversation(request_id: RequestID, current: Participant, response: Response,
                          through_id: Annotated[int, Query(ge=1, le=2147483647)] = 2147483647):
        with messaging_cursor(response) as cursor:
            conversation = access(cursor, request_id, current, is_doctor, mutation=True)
            return mark_read(cursor, conversation, current, through_id)

    return router


user_router = consultation_router("user", require_user, is_doctor=False)
doctor_router = consultation_router("doctor", require_verified_doctor, is_doctor=True)


@user_router.patch("/{request_id}/revoke-share")
def revoke_consultation_share(request_id: RequestID, current: Annotated[dict, Depends(require_user)], response: Response):
    user_id = int(current["UserID"])
    with messaging_cursor(response) as cursor:
        review = lock_owned_request(cursor, request_id, 'r."UserID"=?', user_id)
        if review.Status not in ("IN_REVIEW", "COMPLETED") or review.AcceptedAt is None:
            raise HTTPException(404, "Không tìm thấy hội thoại.")
        revoked = cursor.execute(
            'UPDATE dbo."AnalysisShares" SET "IsActive"=0,"RevokedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'),"RevokedBy"=? '
            'WHERE "ShareID"=? AND "OwnerUserID"=? AND "AnalysisID"=? AND "DoctorID"=? AND "IsActive"=1 '
            'RETURNING "RevokedAt"',
            user_id, review.ShareID, user_id, review.AnalysisID, review.DoctorID,
        ).fetchone()
        if revoked:
            recipient = cursor.execute('SELECT "UserID" FROM dbo."DoctorProfiles" WHERE "DoctorID"=?', review.DoctorID).fetchval()
            notify_user(cursor, recipient, SHARE_REVOKED, request_id=request_id)
            cursor.execute(
                'INSERT INTO dbo."AuditLogs"("UserID","Action","Module","Description","Status","CreatedAt") '
                'VALUES (?,\'REVOKE_CONSULTATION_SHARE\',\'Consultation\',?,\'Success\',(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
                user_id, f"RequestID={request_id}; ShareID={review.ShareID}",
            )
            return {"request_id": request_id, "revoked": True}
        return {"request_id": request_id, "revoked": False}
