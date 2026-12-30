from db import get_connection


def insert_audit_log(cursor, user_id, action, module, description=None, status="Success"):
    safe_description = str(description or "")
    if len(safe_description) > 500:
        safe_description = safe_description[:497] + "..."
    lower = safe_description.lower()
    sensitive = ("passwordhash", "password", "authorization", "bearer", "jwt", "api_key", "apikey", "gemini_api_key")
    if any(token in lower for token in sensitive):
        safe_description = "Sự kiện hệ thống đã được ghi nhận; dữ liệu nhạy cảm đã được loại bỏ."
    cursor.execute(
        'INSERT INTO dbo."AuditLogs" ("UserID","Action","Module","Description","Status","CreatedAt") VALUES (?,?,?,?,?,(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
        (int(user_id) if user_id is not None else None, str(action)[:100], str(module)[:100], safe_description, str(status)[:20]),
    )


def write_audit_log(user_id, action, module, description=None, status="Success"):
    try:
        with get_connection() as connection:
            insert_audit_log(connection.cursor(), user_id, action, module, description, status)
            connection.commit()
            return True
    except Exception:
        return False
