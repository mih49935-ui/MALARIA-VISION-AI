"""Write notices using the caller's transaction, or record observed alerts atomically."""
from typing import NamedTuple

from audit_service import insert_audit_log
from db import get_connection


class Notice(NamedTuple):
    kind: str
    title: str
    content: str


DOCTOR_REGISTERED = Notice("SYSTEM", "Hồ sơ bác sĩ mới chờ xét duyệt", "Mở Quản lý bác sĩ để xem hồ sơ chờ xét duyệt.")
DOCTOR_RESUBMITTED = Notice("SYSTEM", "Hồ sơ bác sĩ đã được gửi lại", "Mở Quản lý bác sĩ để kiểm tra hồ sơ chờ xét duyệt.")
ACCOUNT_CHANGED = Notice("SECURITY", "Quyền hoặc trạng thái tài khoản đã thay đổi", "Kiểm tra Bảo mật nếu bạn không nhận ra thay đổi này.")
ADMIN_ACCOUNT_CHANGED = Notice("SECURITY", "Thay đổi quyền hoặc trạng thái tài khoản", "Kiểm tra nhật ký quản lý tài khoản trong mục Bảo mật.")
PASSWORD_CHANGED = Notice("SECURITY", "Mật khẩu đã được thay đổi", "Liên hệ quản trị viên nếu bạn không thực hiện thay đổi này.")
LOGIN_LIMITED = Notice("SECURITY", "Tài khoản tạm thời bị giới hạn đăng nhập", "Liên hệ quản trị viên nếu các lần thử đăng nhập không phải của bạn.")
ADMIN_LOGIN_LIMITED = Notice("SECURITY", "Giới hạn đăng nhập đã kích hoạt", "Kiểm tra các sự kiện đăng nhập trong mục Bảo mật.")
SYSTEM_ERROR = Notice("SYSTEM", "Hệ thống ghi nhận lỗi dịch vụ", "Kiểm tra nhật ký hệ thống để xử lý sự cố.")
SHARE_REVOKED = Notice("SHARE_REVOKED", "Quyền chia sẻ đã được thu hồi", "Người dùng đã dừng chia sẻ kết quả phân tích.")
CANCELLATION_CONFIRMED = Notice("REVIEW_CANCELLED", "Yêu cầu của bạn đã được hủy", "Trạng thái mới đã được cập nhật trong danh sách yêu cầu.")

ANNOUNCEMENTS = {
    "maintenance": Notice("SYSTEM", "Thông báo bảo trì hệ thống", "Dịch vụ có thể gián đoạn trong thời gian bảo trì."),
    "service_restored": Notice("SYSTEM", "Dịch vụ đã hoạt động trở lại", "Bạn có thể tiếp tục sử dụng hệ thống."),
}

# Promoting an account must not expose any request-bound or legacy private notifications in the Admin inbox.
ADMIN_NOTICES = (DOCTOR_REGISTERED, DOCTOR_RESUBMITTED, ACCOUNT_CHANGED, ADMIN_ACCOUNT_CHANGED,
                 PASSWORD_CHANGED, ADMIN_LOGIN_LIMITED, SYSTEM_ERROR, *ANNOUNCEMENTS.values())


def notify_user(cursor, user_id, notice, *, request_id=None):
    cursor.execute(
        "INSERT INTO dbo.Notifications(UserID,RequestID,Title,Content,NotificationType) VALUES (?,?,?,?,?)",
        user_id, request_id, notice.title, notice.content, notice.kind,
    )


def broadcast_notice(cursor, notice, roles=("Admin",), *, cooldown_minutes=None, account_id=None, exclude_account=None):
    """Only callers with fixed templates may broadcast. An optional lock serializes retries."""
    if cooldown_minutes is not None:
        lock = cursor.execute(
            "IF @@TRANCOUNT=0 BEGIN TRANSACTION; DECLARE @result int; EXEC @result=sys.sp_getapplock "
            "@Resource=?,@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=5000; SELECT @result",
            f"notification:{notice.kind}:{notice.title}",
        ).fetchval()
        if lock is None or lock < 0:
            raise RuntimeError("Notification lock unavailable")
    recipients = "u.Role IN (" + ",".join("?" for _ in roles) + ")"
    params = [notice.title, notice.content, notice.kind, *roles]
    if account_id is not None:
        recipients += " AND u.UserID=?"
        params.append(account_id)
    if exclude_account is not None:
        recipients += " AND u.UserID<>?"
        params.append(exclude_account)
    suppress = ""
    if cooldown_minutes is not None:
        suppress = (
            " AND NOT EXISTS (SELECT 1 FROM dbo.Notifications n WHERE n.UserID=u.UserID "
            "AND n.RequestID IS NULL AND n.NotificationType=? AND n.Title=? "
            "AND n.CreatedAt>=DATEADD(minute,?,SYSUTCDATETIME()))"
        )
        params.extend((notice.kind, notice.title, -cooldown_minutes))
    cursor.execute(
        "INSERT INTO dbo.Notifications(UserID,Title,Content,NotificationType) "
        f"SELECT u.UserID,?,?,? FROM dbo.Users u WHERE u.IsActive=1 AND {recipients}{suppress}",
        *params,
    )
    return cursor.rowcount


def record_login_limit(account_id):
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            inserted = broadcast_notice(cursor, ADMIN_LOGIN_LIMITED, cooldown_minutes=15)
            if account_id is not None:
                inserted += broadcast_notice(cursor, LOGIN_LIMITED, ("User", "Doctor"),
                                             cooldown_minutes=15, account_id=account_id)
            if inserted:
                insert_audit_log(cursor, None, "LOGIN_RATE_LIMITED", "Security", "Vượt giới hạn đăng nhập sai", "Failure")
            conn.commit()
    except Exception:
        # Do not replace the existing HTTP 429 or weaken the authentication guard.
        from audit_service import write_audit_log
        write_audit_log(None, "LOGIN_RATE_LIMITED", "Security", "Vượt giới hạn đăng nhập sai", "Failure")


def record_system_error():
    try:
        with get_connection() as conn:
            cursor = conn.cursor()
            if broadcast_notice(cursor, SYSTEM_ERROR, cooldown_minutes=15):
                insert_audit_log(cursor, None, "SYSTEM_ERROR", "System", "Dịch vụ API gặp lỗi máy chủ.", "Failure")
            conn.commit()
    except Exception:
        # An unavailable database may also prevent the alert from being persisted.
        import logging
        logging.getLogger(__name__).warning("Không thể lưu thông báo lỗi dịch vụ.")
