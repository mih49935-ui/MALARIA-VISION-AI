from datetime import date, datetime, timedelta, timezone
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from db import get_connection
from security import require_admin, revoke_user_sessions
from admin_monitoring import dashboard_counts, monitor_services
from audit_service import insert_audit_log
from notification_service import ACCOUNT_CHANGED, ADMIN_ACCOUNT_CHANGED, broadcast_notice, notify_user

router = APIRouter(prefix="/api/admin", tags=["Administration"])


class AccountStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class AccountRoleUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    role: str = Field(min_length=1, max_length=20)


def _normalize_role(role):
    role_text = str(role or "").strip().lower()
    if role_text == "admin":
        return "Admin"
    if role_text == "user":
        return "User"
    if role_text == "doctor":
        return "Doctor"
    return None


def _account_row(cursor, row):
    if not row:
        return None
    return {cursor.description[index][0]: value for index, value in enumerate(row)}


@router.get("/status")
def admin_status(current_user=Depends(require_admin)):
    return {"status": "ok", "is_admin": True, "user_id": current_user["UserID"], **monitor_services()}


@router.get("/dashboard")
def get_admin_dashboard(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            counts = dashboard_counts(connection.cursor(), datetime.now(timezone.utc))
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể lấy số liệu SQL Server")
    return {**counts, **monitor_services(sql_ready=True)}


@router.get("/users")
def list_admin_users(
    search: str = Query("", max_length=200),
    role: str = Query("all"),
    status: str = Query("all"),
    sort: str = Query("created_desc"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=10, le=50),
    current_user=Depends(require_admin),
):
    role_filter = role.lower().strip()
    status_filter = status.lower().strip()
    if role_filter not in {"all", "admin", "doctor", "user"}:
        raise HTTPException(status_code=400, detail="Bộ lọc vai trò không hợp lệ")
    if status_filter not in {"all", "active", "inactive"}:
        raise HTTPException(status_code=400, detail="Bộ lọc trạng thái không hợp lệ")

    sort_map = {
        "created_desc": '"CreatedAt" DESC, "UserID" DESC',
        "created_asc": '"CreatedAt" ASC, "UserID" ASC',
        "name_asc": '"FullName" ASC, "UserID" ASC',
        "name_desc": '"FullName" DESC, "UserID" DESC',
        "email_asc": '"Email" ASC, "UserID" ASC',
        "email_desc": '"Email" DESC, "UserID" DESC',
    }
    order_by = sort_map.get(sort)
    if not order_by:
        raise HTTPException(status_code=400, detail="Kiểu sắp xếp không hợp lệ")

    where = ["1=1"]
    params = []
    term = search.strip()
    if term:
        where.append('(CAST("UserID" AS varchar(20)) ILIKE ? OR "FullName" ILIKE ? OR "Email" ILIKE ?)')
        pattern = f"%{term}%"
        params.extend([pattern, pattern, pattern])
    if role_filter != "all":
        where.append('LOWER(BTRIM("Role"))=?')
        params.append(role_filter)
    if status_filter != "all":
        where.append('"IsActive"=?')
        params.append(1 if status_filter == "active" else 0)

    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(f'SELECT COUNT(*) FROM dbo."Users" WHERE {where_sql}', tuple(params))
            total = int(cursor.fetchone()[0])

            query = (
                'SELECT "UserID", "FullName", "Email", "Role", "IsActive", "CreatedAt", "LastLoginAt", "UpdatedAt" '
                f'FROM dbo."Users" WHERE {where_sql} ORDER BY {order_by} '
                "OFFSET ? LIMIT ?"
            )
            cursor.execute(query, tuple(params + [offset, page_size]))
            rows = cursor.fetchall()
            items = []
            for row in rows:
                value = _account_row(cursor, row)
                items.append({
                    "user_id": value["UserID"],
                    "full_name": value["FullName"],
                    "email": value["Email"],
                    "role": _normalize_role(value["Role"]),
                    "is_active": bool(value["IsActive"]),
                    "created_at": value["CreatedAt"].isoformat() if value["CreatedAt"] else None,
                    "last_login_at": value["LastLoginAt"].isoformat() if value["LastLoginAt"] else None,
                    "updated_at": value["UpdatedAt"].isoformat() if value["UpdatedAt"] else None,
                })
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể truy vấn danh sách tài khoản")

    pages = max(1, (total + page_size - 1) // page_size)
    return {"items": items, "total": total, "page": page, "page_size": page_size, "pages": pages}


@router.get("/users/{user_id}")
def get_admin_user_detail(user_id: int, current_user=Depends(require_admin)):
    if user_id < 1:
        raise HTTPException(status_code=400, detail="Mã tài khoản không hợp lệ")
    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(
                'SELECT "UserID", "FullName", "Email", "Role", "IsActive", "CreatedAt", "UpdatedAt", "LastLoginAt" '
                'FROM dbo."Users" WHERE "UserID"=?',
                (user_id,),
            )
            row = cursor.fetchone()
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể truy vấn tài khoản")
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")

    value = _account_row(cursor, row)
    return {
        "user_id": value["UserID"],
        "full_name": value["FullName"],
        "email": value["Email"],
        "role": _normalize_role(value["Role"]),
        "is_active": bool(value["IsActive"]),
        "created_at": value["CreatedAt"].isoformat() if value["CreatedAt"] else None,
        "updated_at": value["UpdatedAt"].isoformat() if value["UpdatedAt"] else None,
        "last_login_at": value["LastLoginAt"].isoformat() if value["LastLoginAt"] else None,
    }


def lock_account_change(cursor, current_id):
    cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
    # Recheck the actor in the same transaction as the account mutation.
    actor = cursor.execute(
        'SELECT "Role", "IsActive" FROM dbo."Users" WHERE "UserID"=? FOR UPDATE', current_id,
    ).fetchone()
    if not actor or not actor[1]:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập không hợp lệ")
    if _normalize_role(actor[0]) != "Admin":
        raise HTTPException(status_code=403, detail="Chỉ tài khoản Admin được truy cập")


def record_account_change(cursor, actor_id, user_id, action, description):
    notify_user(cursor, user_id, ACCOUNT_CHANGED)
    broadcast_notice(cursor, ADMIN_ACCOUNT_CHANGED, exclude_account=user_id)
    insert_audit_log(cursor, actor_id, action, "UserManagement", description)


@router.patch("/users/{user_id}/status")
def patch_admin_user_status(user_id: int, data: AccountStatusUpdate, current_user=Depends(require_admin)):
    if user_id < 1:
        raise HTTPException(status_code=400, detail="Mã tài khoản không hợp lệ")

    current_id = int(current_user["UserID"])
    if user_id == current_id:
        raise HTTPException(status_code=409, detail="Không được tự khóa tài khoản của mình")

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            lock_account_change(cursor, current_id)
            cursor.execute(
                'SELECT "Role", "IsActive" FROM dbo."Users" WHERE "UserID"=? FOR UPDATE',
                (user_id,),
            )
            target = cursor.fetchone()
            if not target:
                connection.rollback()
                raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")

            target_role = _normalize_role(target[0])
            target_active = bool(target[1])
            if target_role == "Admin" and target_active and not data.is_active:
                cursor.execute(
                    'SELECT COUNT(*) FROM dbo."Users" '
                    'WHERE "IsActive"=1 AND LOWER(BTRIM("Role"))=\'admin\''
                )
                active_admin_count = int(cursor.fetchone()[0])
                if active_admin_count <= 1:
                    connection.rollback()
                    raise HTTPException(status_code=409, detail="Không thể khóa Admin cuối cùng đang hoạt động")

            if target_active == data.is_active:
                return {"message": "Trạng thái tài khoản đã cập nhật", "user_id": user_id, "is_active": data.is_active}

            cursor.execute(
                'UPDATE dbo."Users" SET "IsActive"=?, "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID"=?',
                (1 if data.is_active else 0, user_id),
            )
            if cursor.rowcount != 1:
                connection.rollback()
                raise HTTPException(status_code=409, detail="Không thể cập nhật trạng thái tài khoản")
            decision = "ACTIVE" if data.is_active else "LOCKED"
            if not data.is_active:
                revoke_user_sessions(cursor, user_id)
            record_account_change(cursor, current_id, user_id, "UPDATE_USER_STATUS", f"account:{user_id}:{decision}")
            connection.commit()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể cập nhật trạng thái tài khoản")

    return {"message": "Đã cập nhật trạng thái tài khoản", "user_id": user_id, "is_active": data.is_active}


@router.patch("/users/{user_id}/role")
def patch_admin_user_role(user_id: int, data: AccountRoleUpdate, current_user=Depends(require_admin)):
    if user_id < 1:
        raise HTTPException(status_code=400, detail="Mã tài khoản không hợp lệ")

    role = _normalize_role(data.role)
    if role is None:
        raise HTTPException(status_code=400, detail="Vai trò chỉ được là Admin, Doctor hoặc User")

    current_id = int(current_user["UserID"])
    if user_id == current_id:
        raise HTTPException(status_code=409, detail="Không được tự thay đổi quyền của mình")

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            lock_account_change(cursor, current_id)
            cursor.execute(
                'SELECT "Role", "IsActive" FROM dbo."Users" WHERE "UserID"=? FOR UPDATE',
                (user_id,),
            )
            target = cursor.fetchone()
            if not target:
                connection.rollback()
                raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")

            target_role = _normalize_role(target[0])
            target_active = bool(target[1])
            if target_role == "Admin" and target_active and role in {"User", "Doctor"}:
                cursor.execute(
                    'SELECT COUNT(*) FROM dbo."Users" '
                    'WHERE "IsActive"=1 AND LOWER(BTRIM("Role"))=\'admin\''
                )
                active_admin_count = int(cursor.fetchone()[0])
                if active_admin_count <= 1:
                    connection.rollback()
                    raise HTTPException(status_code=409, detail="Không thể hạ quyền Admin cuối cùng đang hoạt động")

            if target_role == role:
                return {"message": "Vai trò tài khoản đã cập nhật", "user_id": user_id, "role": role}

            cursor.execute(
                'UPDATE dbo."Users" SET "Role"=?, "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "UserID"=?',
                (role, user_id),
            )
            if cursor.rowcount != 1:
                connection.rollback()
                raise HTTPException(status_code=409, detail="Không thể cập nhật quyền tài khoản")
            if "Doctor" in (target_role, role):
                cursor.execute("""
                    UPDATE dbo."DoctorProfiles" SET "VerificationStatus"='REVOKED',
                        "VerifiedBy"=NULL, "VerifiedAt"=NULL, "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE 'UTC'),
                        "VerificationNote"='Thay đổi vai trò. Vui lòng gửi lại hồ sơ để xét duyệt.'
                    WHERE "UserID"=? AND "VerificationStatus"='VERIFIED'
                """, user_id)
                if cursor.rowcount:
                    insert_audit_log(cursor, current_id, "DOCTOR_REVOKE", "DoctorManagement",
                                          f"UserID={user_id} VERIFIED -> REVOKED do thay đổi vai trò.")
            revoke_user_sessions(cursor, user_id)
            record_account_change(cursor, current_id, user_id, "UPDATE_USER_ROLE", f"Tài khoản #{user_id} đã chuyển vai trò.")
            connection.commit()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể cập nhật quyền tài khoản")

    return {"message": "Đã cập nhật quyền tài khoản", "user_id": user_id, "role": role}


@router.get("/audit-logs/stats")
def audit_log_stats(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs"')
            total=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs" WHERE LOWER("Status")=\'success\'')
            success=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs" WHERE LOWER("Status")=\'failure\'')
            failed=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs" WHERE CAST("CreatedAt" AS date)=CAST((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') AS date)')
            today=int(cursor.fetchone()[0])
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể thống kê nhật ký")
    return {"total":total,"success":success,"failure":failed,"today":today}


AUDIT_COLUMNS = 'a."LogID",a."UserID",u."Role",a."Action",a."Module",a."Description",a."Status",a."CreatedAt"'
AUDIT_SOURCE = ' FROM dbo."AuditLogs" a LEFT JOIN dbo."Users" u ON u."UserID"=a."UserID"'


def audit_description(action, description):
    # Only forward structured metadata from account status events.
    if action == "UPDATE_USER_STATUS":
        match = re.fullmatch(r"account:([1-9][0-9]{0,9}):(ACTIVE|LOCKED)", description or "")
        if match:
            user_id, decision = match.groups()
            return f"Tài khoản #{user_id} " + ("đã mở khóa." if decision == "ACTIVE" else "đã khóa.")
    return None


def audit_item(row):
    return {
        "log_id": row[0], "user_id": row[1], "performer_role": _normalize_role(row[2]),
        "performer_name": f"Tài khoản #{row[1]}" if row[1] is not None else None,
        "performer_email": None,
        "action": row[3], "module": row[4], "description": audit_description(row[3], row[5]),
        "status": row[6], "created_at": row[7].replace(tzinfo=timezone.utc).isoformat() if row[7] else None,
    }


def audit_date(value, end_of_day=False):
    if not value:
        return None, False
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            day = date.fromisoformat(value)
            if end_of_day:
                day += timedelta(days=1)
            return datetime.combine(day, datetime.min.time()), end_of_day
        instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if instant.tzinfo:
            instant = instant.astimezone(timezone.utc).replace(tzinfo=None)
        return instant, False
    except (ValueError, OverflowError):
        raise HTTPException(status_code=400, detail="Mốc thời gian nhật ký không hợp lệ")


@router.get("/audit-logs")
def list_audit_logs(
    search: str = Query("", max_length=300),
    module: str = Query("all", max_length=100),
    action: str = Query("all", max_length=100),
    status: str = Query("all"),
    date_from: str = Query("", max_length=40),
    date_to: str = Query("", max_length=40),
    sort: str = Query("created_desc"),
    page: int = Query(1, ge=1, le=1000000),
    page_size: int = Query(10, ge=10, le=50),
    role: str = Query("all"),
    current_user=Depends(require_admin),
):
    if sort not in {"created_desc", "created_asc"}:
        raise HTTPException(status_code=400, detail="Kiểu sắp xếp không hợp lệ")
    status = status.strip().lower()
    role = role.strip().lower()
    if status not in {"all", "success", "failure"} or role not in {"all", "admin", "doctor", "user", "system"}:
        raise HTTPException(status_code=400, detail="Bộ lọc nhật ký không hợp lệ")

    where = ["1=1"]
    params = []
    if term := search.strip():
        pattern = "%" + term.replace("~", "~~").replace("%", "~%").replace("_", "~_") + "%"
        where.append("(" + " OR ".join(
            f"{column} ILIKE ? ESCAPE '~'" for column in
            ('CAST(a."LogID" AS varchar(20))', 'CAST(a."UserID" AS varchar(20))', 'a."Action"', 'a."Module"')
        ) + ")")
        params.extend([pattern] * 4)
    for column, value in (('a."Module"', module), ('a."Action"', action), ('a."Status"', status)):
        if value.strip().lower() != "all":
            where.append(f"LOWER({column})=?")
            params.append(value.strip().lower())
    if role == "system":
        where.append('a."UserID" IS NULL')
    elif role != "all":
        where.append('LOWER(BTRIM(u."Role"))=?')
        params.append(role)

    start, _ = audit_date(date_from)
    end, exclusive = audit_date(date_to, end_of_day=True)
    if start and end and (end < start or exclusive and end == start):
        raise HTTPException(status_code=400, detail="Khoảng thời gian nhật ký không hợp lệ")
    if start:
        where.append('a."CreatedAt">=?')
        params.append(start)
    if end:
        where.append('a."CreatedAt"<?' if exclusive else 'a."CreatedAt"<=?')
        params.append(end)

    source = AUDIT_SOURCE + " WHERE " + " AND ".join(where)
    order = 'a."CreatedAt" DESC,a."LogID" DESC' if sort == "created_desc" else 'a."CreatedAt" ASC,a."LogID" ASC'
    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            total = cursor.execute("SELECT COUNT(*)" + source, params).fetchval()
            rows = cursor.execute(
                f"SELECT {AUDIT_COLUMNS}{source} ORDER BY {order} OFFSET ? LIMIT ?",
                [*params, (page - 1) * page_size, page_size],
            ).fetchall()
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể truy vấn nhật ký")
    return {"items": [audit_item(row) for row in rows], "total": total, "page": page,
            "page_size": page_size, "pages": max(1, (total + page_size - 1) // page_size)}


@router.get("/audit-logs/{log_id}")
def get_audit_log_detail(log_id: int, current_user=Depends(require_admin)):
    if log_id < 1:
        raise HTTPException(status_code=400, detail="Mã nhật ký không hợp lệ")
    try:
        with get_connection() as connection:
            row = connection.cursor().execute(
                f'SELECT {AUDIT_COLUMNS}{AUDIT_SOURCE} WHERE a."LogID"=?', log_id,
            ).fetchone()
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể truy vấn nhật ký")
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy nhật ký")
    return audit_item(row)


@router.get("/security")
def admin_security(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute('SELECT COUNT(*) FROM dbo."Users" WHERE "IsActive"=1')
            active=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."Users" WHERE "IsActive"=0')
            inactive=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs" WHERE LOWER("Action")=\'login_failed\' AND CAST("CreatedAt" AS date)=CAST((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') AS date)')
            failed_today=int(cursor.fetchone()[0])
            cursor.execute('SELECT COUNT(*) FROM dbo."AuditLogs" WHERE LOWER("Module")=LOWER(\'Security\') AND CAST("CreatedAt" AS date)=CAST((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') AS date)')
            security_today=int(cursor.fetchone()[0])
            cursor.execute('SELECT "LogID","Action","Module","Status","Description","CreatedAt" FROM dbo."AuditLogs" WHERE LOWER("Action") IN (\'login_failed\',\'login_rate_limited\',\'logout\',\'update_user_status\',\'update_user_role\') OR LOWER("Status")=\'failure\' ORDER BY "CreatedAt" DESC LIMIT 8')
            rows=cursor.fetchall()
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể lấy dữ liệu bảo mật")
    return {
        "overview":{"active_accounts":active,"inactive_accounts":inactive,"failed_logins_today":failed_today,"security_events_today":security_today},
        "configuration":{"jwt_auth":"Bật","token_expiry_minutes":1440,"login_failure_limit":"5 lần / 15 phút","roles":"Admin/Doctor/User","api_protection":"require_admin, require_doctor, require_verified_doctor, require_user và kiểm tra UserID/IsActive theo database"},
        "recent":[{"log_id":r[0],"action":r[1],"module":r[2],"status":r[3],"description":audit_description(r[1], r[4]),"created_at":r[5].isoformat() if r[5] else None} for r in rows],
        "recommendations":["Giữ JWT secret chỉ trong backend/.env","Kiểm tra tài khoản khóa trước khi cấp API","Rà soát AuditLogs thường xuyên","Không chia sẻ tài khoản Admin hiện có"]
    }
