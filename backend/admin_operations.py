"""Read-only Admin operational views; never exposes images or private chat text."""
from fastapi import APIRouter, Depends, HTTPException, Query
from security import require_admin
from db import get_connection

router = APIRouter(prefix="/api/admin/operations", tags=["Admin Operations"])

def page(cursor, sql, count_sql, params, offset, limit):
    total = int(cursor.execute(count_sql, *params).fetchval() or 0)
    rows = cursor.execute(sql, *params, offset, limit).fetchall()
    keys = [column[0] for column in cursor.description]
    return {"items": [dict(zip(keys, row)) for row in rows], "total": total}

@router.get("/analyses")
def analyses(search: str = Query("", max_length=100), page_no: int = Query(1, ge=1), page_size: int = Query(20, ge=10, le=100), current=Depends(require_admin)):
    where = 'WHERE (? = \'\' OR CAST(a."AnalysisID" AS varchar(20)) ILIKE \'%\' || ? || \'%\' OR u."FullName" ILIKE \'%\' || ? || \'%\')'
    params = (search.strip(), search.strip(), search.strip())
    with get_connection() as conn:
        cur = conn.cursor()
        return page(cur, 'SELECT a."AnalysisID" AS analysis_id,u."FullName" AS account_name,a."ModelName" AS model_name,a."Prediction" AS prediction,a."Confidence" AS confidence,a."Status" AS status,a."AnalyzedAt" AS analyzed_at FROM dbo."AnalysisHistory" a JOIN dbo."Users" u ON u."UserID"=a."UserID" ' + where + ' ORDER BY a."AnalyzedAt" DESC,a."AnalysisID" DESC OFFSET ? LIMIT ?', 'SELECT COUNT(*) FROM dbo."AnalysisHistory" a JOIN dbo."Users" u ON u."UserID"=a."UserID" ' + where, params, (page_no-1)*page_size, page_size)

@router.get("/review-requests")
def review_requests(search: str = Query("", max_length=100), status: str = Query("all"), page_no: int = Query(1, ge=1), page_size: int = Query(20, ge=10, le=100), current=Depends(require_admin)):
    status_norm = status.upper()
    where = 'WHERE (?=\'ALL\' OR r."Status"=?) AND (?=\'\' OR CAST(r."RequestID" AS varchar(20)) ILIKE \'%\' || ? || \'%\' OR u."FullName" ILIKE \'%\' || ? || \'%\' OR d."FullName" ILIKE \'%\' || ? || \'%\')'
    params = (status_norm, status_norm, search.strip(), search.strip(), search.strip(), search.strip())
    sql = 'SELECT r."RequestID" AS request_id,r."Title" AS title,r."Status" AS status,r."CreatedAt" AS created_at,u."FullName" AS user_name,d."FullName" AS doctor_name,a."Prediction" AS ai_prediction,a."Confidence" AS ai_confidence,CASE WHEN r."IsOpen"=1 AND r."CreatedAt"<((CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') - INTERVAL \'7 days\') THEN 1 ELSE 0 END AS overdue FROM dbo."ReviewRequests" r JOIN dbo."Users" u ON u."UserID"=r."UserID" JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" JOIN dbo."AnalysisHistory" a ON a."AnalysisID"=r."AnalysisID" ' + where
    with get_connection() as conn:
        return page(conn.cursor(), sql + ' ORDER BY r."CreatedAt" DESC,r."RequestID" DESC OFFSET ? LIMIT ?', 'SELECT COUNT(*) FROM dbo."ReviewRequests" r JOIN dbo."Users" u ON u."UserID"=r."UserID" JOIN dbo."DoctorProfiles" d ON d."DoctorID"=r."DoctorID" ' + where, params, (page_no-1)*page_size, page_size)

@router.get("/shares")
def shares(search: str = Query("", max_length=100), page_no: int = Query(1, ge=1), page_size: int = Query(20, ge=10, le=100), current=Depends(require_admin)):
    where = 'WHERE (?=\'\' OR CAST(s."ShareID" AS varchar(20)) ILIKE \'%\' || ? || \'%\' OR owner."FullName" ILIKE \'%\' || ? || \'%\' OR d."FullName" ILIKE \'%\' || ? || \'%\')'
    params = (search.strip(), search.strip(), search.strip(), search.strip())
    base = ' FROM dbo."AnalysisShares" s JOIN dbo."Users" owner ON owner."UserID"=s."OwnerUserID" JOIN dbo."DoctorProfiles" d ON d."DoctorID"=s."DoctorID" JOIN dbo."AnalysisHistory" a ON a."AnalysisID"=s."AnalysisID" ' + where
    with get_connection() as conn:
        return page(conn.cursor(), 'SELECT s."ShareID" AS share_id,owner."FullName" AS owner_name,d."FullName" AS doctor_name,a."AnalysisID" AS analysis_id,s."SharedAt" AS shared_at,s."ExpiresAt" AS expires_at,CASE WHEN s."IsActive"=0 OR s."RevokedAt" IS NOT NULL THEN \'Đã thu hồi\' WHEN s."ExpiresAt"<=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') THEN \'Hết hạn\' ELSE \'Đang hiệu lực\' END AS share_status,s."RevokedAt" AS revoked_at ' + base + ' ORDER BY s."SharedAt" DESC,s."ShareID" DESC OFFSET ? LIMIT ?', "SELECT COUNT(*)" + base, params, (page_no-1)*page_size, page_size)

@router.get("/chat-activity")
def chat_activity(page_no: int = Query(1, ge=1), page_size: int = Query(20, ge=10, le=100), current=Depends(require_admin)):
    # Metadata only: message bodies, titles, and private conversation content are not exposed.
    with get_connection() as conn:
        return page(conn.cursor(), 'SELECT r."RequestID" AS request_id,COUNT(m."MessageID") AS message_count,MAX(m."CreatedAt") AS last_activity,CASE WHEN r."Status"=\'COMPLETED\' THEN \'Đã đóng\' ELSE \'Đang hoạt động\' END AS status FROM dbo."ReviewRequests" r LEFT JOIN dbo."ConsultationMessages" m ON m."RequestID"=r."RequestID" GROUP BY r."RequestID",r."Status" ORDER BY MAX(m."CreatedAt") DESC NULLS LAST,r."RequestID" DESC OFFSET ? LIMIT ?', 'SELECT COUNT(*) FROM dbo."ReviewRequests"', (), (page_no-1)*page_size, page_size)

@router.get("/models")
def models(current=Depends(require_admin)):
    with get_connection() as conn:
        cur=conn.cursor()
        rows=cur.execute('SELECT m."ModelID",m."ModelName",m."Version",m."CreatedAt",m."Accuracy",m."PrecisionScore",m."RecallScore",m."F1Score",(SELECT COUNT(*) FROM dbo."ModelEvaluations" e WHERE e."ModelID"=m."ModelID") AS evaluations,(SELECT MAX(e."EvaluatedAt") FROM dbo."ModelEvaluations" e WHERE e."ModelID"=m."ModelID") AS last_evaluated FROM dbo."AIModels" m ORDER BY m."CreatedAt" DESC,m."ModelID" DESC').fetchall()
        names=[c[0] for c in cur.description]
    return {"items":[dict(zip(names,r)) for r in rows]}
