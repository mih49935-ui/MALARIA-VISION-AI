from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from db import get_connection
from security import require_admin
from ai_inference import is_model_available, is_model_loaded
from audit_service import write_audit_log

router = APIRouter(prefix="/api/admin", tags=["Administration"])


class AccountStatusUpdate(BaseModel):
    is_active: bool


class AccountRoleUpdate(BaseModel):
    role: str = Field(min_length=1, max_length=20)


def _normalize_role(role):
    role_text = str(role or "").strip().lower()
    if role_text == "admin":
        return "Admin"
    if role_text == "user":
        return "User"
    return None


def _account_row(cursor, row):
    if not row:
        return None
    return {cursor.description[index][0]: value for index, value in enumerate(row)}


def _gemini_status():
    try:
        from ai_chat import test_chat_connection
        result = test_chat_connection(force=True, current_user=None)
        status = str(result.get("connection_status") or "unknown")
        return {
            "status": status,
            "configured": bool(result.get("configured")),
            "checked": bool(result.get("connection_tested")),
        }
    except HTTPException as exc:
        return {"status": "error", "configured": False, "checked": False}
    except Exception:
        return {"status": "error", "configured": False, "checked": False}


@router.get("/dashboard")
def get_admin_dashboard(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            cursor = connection.cursor()

            cursor.execute("SELECT COUNT(*) FROM dbo.Users")
            total_accounts = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE LOWER(LTRIM(RTRIM(Role)))='admin'")
            total_admin = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE LOWER(LTRIM(RTRIM(Role)))='user'")
            total_user = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE IsActive=1")
            active_accounts = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE IsActive=0")
            inactive_accounts = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.Patients")
            total_patients = int(cursor.fetchone()[0])

            cursor.execute("SELECT COUNT(*) FROM dbo.AnalysisHistory")
            total_analyses = int(cursor.fetchone()[0])
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể lấy số liệu SQL Server")

    backend_ready = True
    sql_ready = True
    checkpoint_available = bool(is_model_available())
    model_loaded = bool(is_model_loaded())
    if model_loaded:
        mobilenet_status = "ready"
    elif checkpoint_available:
        mobilenet_status = "checkpoint_available"
    else:
        mobilenet_status = "not_ready"

    gemini = _gemini_status()

    return {
        "accounts": {
            "total": total_accounts,
            "admin": total_admin,
            "user": total_user,
            "active": active_accounts,
            "inactive": inactive_accounts,
        },
        "system": {
            "total_patients": total_patients,
            "total_analyses": total_analyses,
        },
        "services": {
            "backend": {"status": "ready" if backend_ready else "disconnected", "checked": True},
            "sql_server": {"status": "ready" if sql_ready else "disconnected", "checked": True},
            "mobilenet_v2": {
                "status": mobilenet_status,
                "checkpoint_available": checkpoint_available,
                "model_loaded": model_loaded,
                "checked": True,
            },
            "gemini": gemini,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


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
    if role_filter not in {"all", "admin", "user"}:
        raise HTTPException(status_code=400, detail="Bộ lọc vai trò không hợp lệ")
    if status_filter not in {"all", "active", "inactive"}:
        raise HTTPException(status_code=400, detail="Bộ lọc trạng thái không hợp lệ")

    sort_map = {
        "created_desc": "CreatedAt DESC, UserID DESC",
        "created_asc": "CreatedAt ASC, UserID ASC",
        "name_asc": "FullName ASC, UserID ASC",
        "name_desc": "FullName DESC, UserID DESC",
        "email_asc": "Email ASC, UserID ASC",
        "email_desc": "Email DESC, UserID DESC",
    }
    order_by = sort_map.get(sort)
    if not order_by:
        raise HTTPException(status_code=400, detail="Kiểu sắp xếp không hợp lệ")

    where = ["1=1"]
    params = []
    term = search.strip()
    if term:
        where.append("(CAST(UserID AS varchar(20)) LIKE ? OR FullName LIKE ? OR Email LIKE ?)")
        pattern = f"%{term}%"
        params.extend([pattern, pattern, pattern])
    if role_filter != "all":
        where.append("LOWER(LTRIM(RTRIM(Role)))=?")
        params.append(role_filter)
    if status_filter != "all":
        where.append("IsActive=?")
        params.append(1 if status_filter == "active" else 0)

    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM dbo.Users WHERE {where_sql}", tuple(params))
            total = int(cursor.fetchone()[0])

            query = (
                "SELECT UserID, FullName, Email, Role, IsActive, CreatedAt, LastLoginAt, UpdatedAt "
                f"FROM dbo.Users WHERE {where_sql} ORDER BY {order_by} "
                "OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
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
                "SELECT UserID, FullName, Email, Role, IsActive, CreatedAt, UpdatedAt, LastLoginAt "
                "FROM dbo.Users WHERE UserID=?",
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
            cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
            cursor.execute(
                "SELECT Role, IsActive FROM dbo.Users WITH (UPDLOCK,HOLDLOCK) WHERE UserID=?",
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
                    "SELECT COUNT(*) FROM dbo.Users WITH (UPDLOCK,HOLDLOCK) "
                    "WHERE IsActive=1 AND LOWER(LTRIM(RTRIM(Role)))='admin'"
                )
                active_admin_count = int(cursor.fetchone()[0])
                if active_admin_count <= 1:
                    connection.rollback()
                    raise HTTPException(status_code=409, detail="Không thể khóa Admin cuối cùng đang hoạt động")

            cursor.execute(
                "UPDATE dbo.Users SET IsActive=?, UpdatedAt=SYSUTCDATETIME() WHERE UserID=?",
                (1 if data.is_active else 0, user_id),
            )
            if cursor.rowcount != 1:
                connection.rollback()
                raise HTTPException(status_code=409, detail="Không thể cập nhật trạng thái tài khoản")
            connection.commit()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể cập nhật trạng thái tài khoản")

    write_audit_log(
        current_user["UserID"], "UPDATE_USER_STATUS", "UserManagement", f"Tài khoản #{user_id} đã chuyển trạng thái hoạt động", "Success"
    )

    return {"message": "Đã cập nhật trạng thái tài khoản", "user_id": user_id, "is_active": data.is_active}


@router.patch("/users/{user_id}/role")
def patch_admin_user_role(user_id: int, data: AccountRoleUpdate, current_user=Depends(require_admin)):
    if user_id < 1:
        raise HTTPException(status_code=400, detail="Mã tài khoản không hợp lệ")

    role = _normalize_role(data.role)
    if role is None:
        raise HTTPException(status_code=400, detail="Vai trò chỉ được là Admin hoặc User")

    current_id = int(current_user["UserID"])
    if user_id == current_id:
        raise HTTPException(status_code=409, detail="Không được tự thay đổi quyền của mình")

    try:
        with get_connection() as connection:
            cursor = connection.cursor()
            cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")
            cursor.execute(
                "SELECT Role, IsActive FROM dbo.Users WITH (UPDLOCK,HOLDLOCK) WHERE UserID=?",
                (user_id,),
            )
            target = cursor.fetchone()
            if not target:
                connection.rollback()
                raise HTTPException(status_code=404, detail="Không tìm thấy tài khoản")

            target_role = _normalize_role(target[0])
            target_active = bool(target[1])
            if target_role == "Admin" and target_active and role == "User":
                cursor.execute(
                    "SELECT COUNT(*) FROM dbo.Users WITH (UPDLOCK,HOLDLOCK) "
                    "WHERE IsActive=1 AND LOWER(LTRIM(RTRIM(Role)))='admin'"
                )
                active_admin_count = int(cursor.fetchone()[0])
                if active_admin_count <= 1:
                    connection.rollback()
                    raise HTTPException(status_code=409, detail="Không thể hạ quyền Admin cuối cùng đang hoạt động")

            cursor.execute(
                "UPDATE dbo.Users SET Role=?, UpdatedAt=SYSUTCDATETIME() WHERE UserID=?",
                (role, user_id),
            )
            if cursor.rowcount != 1:
                connection.rollback()
                raise HTTPException(status_code=409, detail="Không thể cập nhật quyền tài khoản")
            connection.commit()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503, detail="Không thể cập nhật quyền tài khoản")

    write_audit_log(
        current_user["UserID"], "UPDATE_USER_ROLE", "UserManagement", f"Tài khoản #{user_id} đã chuyển quyền sang {role}", "Success"
    )

    return {"message": "Đã cập nhật quyền tài khoản", "user_id": user_id, "role": role}


@router.get("/audit-logs/stats")
def audit_log_stats(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs")
            total=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs WHERE LOWER(Status)='success'")
            success=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs WHERE LOWER(Status)='failure'")
            failed=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs WHERE CAST(CreatedAt AS date)=CAST(SYSUTCDATETIME() AS date)")
            today=int(cursor.fetchone()[0])
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể thống kê nhật ký")
    return {"total":total,"success":success,"failure":failed,"today":today}


@router.get("/audit-logs")
def list_audit_logs(
    search: str=Query("",max_length=300),
    module: str=Query("all"),
    action: str=Query("all"),
    status: str=Query("all"),
    date_from: str=Query(""),
    date_to: str=Query(""),
    sort: str=Query("created_desc"),
    page: int=Query(1,ge=1),
    page_size: int=Query(10,ge=10,le=50),
    current_user=Depends(require_admin),
):
    if sort not in {"created_desc","created_asc"}:
        raise HTTPException(status_code=400,detail="Kiểu sắp xếp không hợp lệ")
    if status.lower() not in {"all","success","failure"}:
        raise HTTPException(status_code=400,detail="Trạng thái nhật ký không hợp lệ")

    where=["1=1"]
    params=[]
    term=search.strip()
    if term:
        where.append("(CAST(a.LogID AS varchar(20)) LIKE ? OR a.Action LIKE ? OR a.Module LIKE ? OR ISNULL(a.Description,'') LIKE ?)")
        pattern=f"%{term}%"
        params.extend([pattern,pattern,pattern,pattern])
    if module.strip().lower()!= "all":
        where.append("LOWER(a.Module)=LOWER(?)")
        params.append(module.strip())
    if action.strip().lower()!= "all":
        where.append("LOWER(a.Action)=LOWER(?)")
        params.append(action.strip())
    if status.lower()!= "all":
        where.append("LOWER(a.Status)=LOWER(?)")
        params.append(status.lower())
    if date_from:
        try:
            from datetime import datetime
            from_dt=datetime.fromisoformat(date_from.replace("Z","+00:00"))
        except ValueError:
            raise HTTPException(status_code=400,detail="Ngày bắt đầu không hợp lệ")
        where.append("a.CreatedAt>=?")
        params.append(from_dt)
    if date_to:
        try:
            from datetime import datetime
            to_dt=datetime.fromisoformat(date_to.replace("Z","+00:00"))
        except ValueError:
            raise HTTPException(status_code=400,detail="Ngày kết thúc không hợp lệ")
        where.append("a.CreatedAt<=?")
        params.append(to_dt)

    where_sql=" AND ".join(where)
    offset=(page-1)*page_size
    order="a.CreatedAt DESC,a.LogID DESC" if sort=="created_desc" else "a.CreatedAt ASC,a.LogID ASC"
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs a WHERE "+where_sql,tuple(params))
            total=int(cursor.fetchone()[0])
            cursor.execute(
                "SELECT a.LogID,a.UserID,u.FullName,u.Email,a.Action,a.Module,a.Description,a.Status,a.CreatedAt "
                "FROM dbo.AuditLogs a LEFT JOIN dbo.Users u ON u.UserID=a.UserID WHERE "+where_sql+
                " ORDER BY "+order+" OFFSET ? ROWS FETCH NEXT ? ROWS ONLY",
                tuple(params+[offset,page_size]),
            )
            rows=cursor.fetchall()
            items=[]
            for row in rows:
                items.append({
                    "log_id":row[0],"user_id":row[1],"performer_name":row[2],"performer_email":row[3],
                    "action":row[4],"module":row[5],"description":row[6],"status":row[7],
                    "created_at":row[8].isoformat() if row[8] else None,
                })
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể truy vấn nhật ký")
    pages=max(1,(total+page_size-1)//page_size)
    return {"items":items,"total":total,"page":page,"page_size":page_size,"pages":pages}


@router.get("/audit-logs/{log_id}")
def get_audit_log_detail(log_id:int,current_user=Depends(require_admin)):
    if log_id<1:
        raise HTTPException(status_code=400,detail="Mã nhật ký không hợp lệ")
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute(
                "SELECT a.LogID,a.UserID,u.FullName,u.Email,a.Action,a.Module,a.Description,a.Status,a.CreatedAt "
                "FROM dbo.AuditLogs a LEFT JOIN dbo.Users u ON u.UserID=a.UserID WHERE a.LogID=?",
                (log_id,),
            )
            row=cursor.fetchone()
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể truy vấn nhật ký")
    if not row:
        raise HTTPException(status_code=404,detail="Không tìm thấy nhật ký")
    return {"log_id":row[0],"user_id":row[1],"performer_name":row[2],"performer_email":row[3],"action":row[4],"module":row[5],"description":row[6],"status":row[7],"created_at":row[8].isoformat() if row[8] else None}


@router.get("/security")
def admin_security(current_user=Depends(require_admin)):
    try:
        with get_connection() as connection:
            cursor=connection.cursor()
            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE IsActive=1")
            active=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.Users WHERE IsActive=0")
            inactive=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs WHERE LOWER(Action)='login_failed' AND CAST(CreatedAt AS date)=CAST(SYSUTCDATETIME() AS date)")
            failed_today=int(cursor.fetchone()[0])
            cursor.execute("SELECT COUNT(*) FROM dbo.AuditLogs WHERE LOWER(Module)=LOWER('Security') AND CAST(CreatedAt AS date)=CAST(SYSUTCDATETIME() AS date)")
            security_today=int(cursor.fetchone()[0])
            cursor.execute("SELECT TOP 8 LogID,Action,Module,Status,Description,CreatedAt FROM dbo.AuditLogs WHERE LOWER(Action) IN ('login_failed','login_rate_limited','logout','update_user_status','update_user_role') OR LOWER(Status)='failure' ORDER BY CreatedAt DESC")
            rows=cursor.fetchall()
    except Exception:
        raise HTTPException(status_code=503,detail="Không thể lấy dữ liệu bảo mật")
    return {
        "overview":{"active_accounts":active,"inactive_accounts":inactive,"failed_logins_today":failed_today,"security_events_today":security_today},
        "configuration":{"jwt_auth":"Bật","token_expiry_minutes":1440,"login_failure_limit":"5 lần / 15 phút","roles":"Admin/User","api_protection":"require_admin và kiểm tra UserID/IsActive theo database"},
        "recent":[{"log_id":r[0],"action":r[1],"module":r[2],"status":r[3],"description":r[4],"created_at":r[5].isoformat() if r[5] else None} for r in rows],
        "recommendations":["Giữ JWT secret chỉ trong backend/.env","Kiểm tra tài khoản khóa trước khi cấp API","Rà soát AuditLogs thường xuyên","Không chia sẻ tài khoản Admin hiện có"]
    }
