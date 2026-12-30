import os
import re
import time
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StrictBool

from db import get_connection
from security import require_user_or_admin
from rate_limits import RollingLimit

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])

MAX_QUESTION_LENGTH = 2000
MAX_MESSAGES_PER_MINUTE = 12
chat_limit = RollingLimit(MAX_MESSAGES_PER_MINUTE, 60)
connection_test_limit = RollingLimit(3, 60)

# Catch common identifiers before saving a prompt or calling the provider.
PATIENT_IDENTIFIER = re.compile(
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}"
    r"|(?<!\w)(?:\+?84[ .-]?|0)(?:\d[ .-]?){8,10}\d(?!\w)"
    r"|\b(?:họ(?: và)? tên(?: bệnh nhân)?|tên bệnh nhân|mã (?:bệnh nhân|hồ sơ)"
    r"|địa chỉ(?: bệnh nhân)?|số điện thoại|cccd|cmnd|patient (?:id|name))"
    r"\s*[:=]\s*\S",
    re.IGNORECASE,
)


class SharedAnalysisSummary(BaseModel):
    predicted_label: Literal["Parasitized", "Uninfected"] | None = None
    model_name: Literal["MobileNetV2"] | None = None
    confidence: float | None = Field(default=None, ge=0, le=1)
    parasitized_probability: float | None = Field(default=None, ge=0, le=1)
    uninfected_probability: float | None = Field(default=None, ge=0, le=1)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)
    session_id: int | None = Field(default=None, ge=1)
    share_analysis: SharedAnalysisSummary | None = None
    consent_to_gemini: StrictBool = False


SYSTEM_PROMPT = """
Bạn là Malaria AI Assistant, trợ lý giáo dục về sốt rét và cách sử dụng MALARIA VISION AI.
Hãy trả lời bằng tiếng Việt, ngắn gọn, rõ ràng và dễ hiểu.
Không tự chẩn đoán bệnh, không kê đơn thuốc, không khẳng định người dùng mắc sốt rét.
Luôn phân biệt kết quả dự đoán của mô hình với chẩn đoán y tế của bác sĩ.
Khi đề cập kết quả, nêu rằng đây là kết quả dự đoán từ MobileNetV2 và cần được chuyên gia y tế xác nhận.
Không hiển thị hoặc yêu cầu họ tên, số điện thoại, mã bệnh nhân, địa chỉ hoặc thông tin nhận dạng cá nhân.
Chỉ sử dụng số liệu được cung cấp; không tự tạo số liệu nghiên cứu giả.
Với dấu hiệu nặng hoặc tình trạng khẩn cấp, khuyên người dùng liên hệ cơ sở y tế ngay.
""".strip()


def _owned_session(cursor, session_id: int, user_id: int):
    cursor.execute(
        'SELECT "SessionID", "UserID", "Title" FROM dbo."ChatSessions" WHERE "SessionID"=? AND "UserID"=?',
        (session_id, user_id),
    )
    return cursor.fetchone()


def _create_session(cursor, user_id: int, question: str):
    title = question.strip().replace("\r", " ").replace("\n", " ")[:60]
    if not title:
        title = "Cuộc trò chuyện mới"
    cursor.execute(
        'INSERT INTO dbo."ChatSessions" ("UserID", "Title", "CreatedAt", "UpdatedAt") '
        'VALUES (?, ?, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'), (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\')) '
        'RETURNING "SessionID", "Title"',
        (user_id, title),
    )
    return cursor.fetchone()


# Only server-authored educational text may leave the application.
TOPICS = (
    (("lây", "phòng", "muỗi"), "Sốt rét lây truyền và phòng ngừa như thế nào?"),
    (("parasitized", "uninfected", "kết quả"), "Parasitized và Uninfected khác nhau ra sao?"),
    (("accuracy", "precision", "recall", "f1"), "Accuracy, Precision, Recall và F1-Score nghĩa là gì?"),
    (("mobilenet", "phân tích ảnh"), "MobileNetV2 phân tích ảnh tế bào máu hoạt động thế nào?"),
    (("grad-cam", "gradcam", "bản đồ nhiệt"), "Grad-CAM giải thích dự đoán như thế nào?"),
    (("triệu chứng", "dấu hiệu"), "Các dấu hiệu chung của sốt rét là gì?"),
    (("sốt rét", "malaria"), "Sốt rét là gì?"),
    (("sử dụng", "hệ thống", "giao diện", "interface"), "Giải thích cách sử dụng hệ thống ở mức tổng quan."),
)
CONNECTION_PROMPT = "Sốt rét lây truyền chủ yếu qua con đường nào? Trả lời bằng một câu ngắn."


def educational_prompt(question):
    text = question.casefold()
    for keywords, prompt in TOPICS:
        if any(word in text for word in keywords):
            return prompt
    raise HTTPException(400, "Hãy chọn một chủ đề giáo dục trong các câu hỏi gợi ý.")


def _gemini_response(question: str):
    if question != CONNECTION_PROMPT and not any(question == prompt for _, prompt in TOPICS):
        raise HTTPException(400, "Chủ đề chưa được duyệt.")
    if not GEMINI_API_KEY:
        raise HTTPException(status_code=503, detail="Gemini chưa được cấu hình.")

    try:
        from google import genai
        from google.genai import types

        options = types.HttpOptions(timeout=45000, retry_options=types.HttpRetryOptions(attempts=1))
        with genai.Client(api_key=GEMINI_API_KEY, http_options=options) as client:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=[{"role": "user", "parts": [{"text": SYSTEM_PROMPT + "\n" + question}]}],
                config=types.GenerateContentConfig(max_output_tokens=900),
            )
            answer = (getattr(response, "text", None) or "").strip()
        if not answer:
            raise HTTPException(status_code=502, detail="Gemini không trả về nội dung phản hồi.")
    except Exception as exc:
        error = _gemini_error(exc)
        _record_gemini_status(_connection_status(error), error.detail)
        raise error from None

    _record_gemini_status("success")
    return answer


def _gemini_error(exc):
    if isinstance(exc, HTTPException):
        return exc
    code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    message = str(exc).lower()
    if code == 429 or any(word in message for word in ("resource_exhausted", "quota", "rate limit")):
        return HTTPException(status_code=429, detail="Gemini đã vượt giới hạn sử dụng. Vui lòng thử lại sau.")
    if code in (408, 504) or isinstance(exc, TimeoutError) or any(
        word in message for word in ("deadline", "timed out", "timeout")
    ):
        return HTTPException(status_code=504, detail="Gemini đã hết thời gian chờ. Vui lòng thử lại sau.")
    if code in (401, 403) or any(word in message for word in ("api key", "api_key_invalid")):
        return HTTPException(status_code=502, detail="API key Gemini không hợp lệ hoặc không có quyền.")
    if code == 404 or "not supported for generatecontent" in message:
        return HTTPException(status_code=502, detail="GEMINI_MODEL không khả dụng. Kiểm tra model đã cấu hình.")
    if code == 503 or "unavailable" in message or "high demand" in message:
        return HTTPException(status_code=503, detail="Gemini đang quá tải tạm thời. Vui lòng thử lại sau.")
    return HTTPException(status_code=502, detail="Không thể kết nối Gemini API. Vui lòng thử lại sau.")


def _connection_status(error):
    if error.status_code == 503:
        return "overloaded"
    if error.status_code == 504:
        return "timeout"
    if error.status_code == 429:
        return "rate_limited"
    detail = str(error.detail).lower()
    if "api key" in detail:
        return "invalid_key"
    if "gemini_model" in detail or error.status_code == 404:
        return "invalid_model"
    return "error"


def _record_gemini_status(connection_status, detail=None):
    _set_cached_gemini_test({
        "configured": True,
        "model": GEMINI_MODEL,
        "connection_tested": True,
        "connection_status": connection_status,
        "detail": detail,
    })


@router.post("", status_code=status.HTTP_200_OK)
def send_chat(data: ChatRequest, current_user=Depends(require_user_or_admin)):
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY chưa được cấu hình trên máy chủ.",
        )

    user_id = current_user["UserID"]
    question = data.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")
    if not data.consent_to_gemini:
        raise HTTPException(status_code=400, detail="Cần đồng ý gửi câu hỏi hiện tại tới Gemini.")
    if PATIENT_IDENTIFIER.search(question):
        raise HTTPException(
            status_code=400,
            detail="Hãy xóa thông tin nhận dạng cá nhân hoặc bệnh nhân khỏi câu hỏi trước khi gửi.",
        )

    prompt = educational_prompt(question)
    chat_limit.require(user_id)

    with get_connection() as connection:
        cursor = connection.cursor()

        if data.session_id:
            session = _owned_session(cursor, data.session_id, user_id)
            if not session:
                raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")
            session_id = session[0]
        else:
            created = _create_session(cursor, user_id, question)
            session_id = created[0]

        cursor.execute(
            'INSERT INTO dbo."ChatMessages" ("SessionID", "Role", "Content", "CreatedAt") '
            'VALUES (?, \'user\', ?, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
            (session_id, question),
        )
        connection.commit()

    # Chat is educational only. Never forward analysis or patient context to Gemini,
    # even when an older client still submits the legacy share_analysis field.
    answer = _gemini_response(prompt)

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'INSERT INTO dbo."ChatMessages" ("SessionID", "Role", "Content", "CreatedAt") '
            'VALUES (?, \'assistant\', ?, (CURRENT_TIMESTAMP AT TIME ZONE \'UTC\'))',
            (session_id, answer),
        )
        cursor.execute(
            'UPDATE dbo."ChatSessions" SET "UpdatedAt"=(CURRENT_TIMESTAMP AT TIME ZONE \'UTC\') WHERE "SessionID"=? AND "UserID"=?',
            (session_id, user_id),
        )
        connection.commit()

    return {
        "session_id": session_id,
        "title": question[:60],
        "answer": answer,
    }


@router.get("/sessions")
def list_sessions(current_user=Depends(require_user_or_admin)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "SessionID", "Title", "CreatedAt", "UpdatedAt" FROM dbo."ChatSessions" '
            'WHERE "UserID"=? ORDER BY "UpdatedAt" DESC, "SessionID" DESC',
            (user_id,),
        )
        rows = cursor.fetchall()

    return {
        "total": len(rows),
        "sessions": [
            {
                "session_id": row[0],
                "title": row[1],
                "created_at": row[2].isoformat() if row[2] else None,
                "updated_at": row[3].isoformat() if row[3] else None,
            }
            for row in rows
        ],
    }


@router.get("/sessions/{session_id}/messages")
def get_messages(session_id: int, current_user=Depends(require_user_or_admin)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        session = _owned_session(cursor, session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

        cursor.execute(
            'SELECT "MessageID", "Role", "Content", "CreatedAt" FROM dbo."ChatMessages" '
            'WHERE "SessionID"=? ORDER BY "CreatedAt" ASC, "MessageID" ASC',
            (session_id,),
        )
        rows = cursor.fetchall()

    return {
        "session_id": session_id,
        "title": session[2],
        "messages": [
            {
                "message_id": row[0],
                "role": row[1],
                "content": row[2],
                "created_at": row[3].isoformat() if row[3] else None,
            }
            for row in rows
        ],
    }


@router.delete("/sessions/{session_id}")
def delete_session(session_id: int, current_user=Depends(require_user_or_admin)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        session = _owned_session(cursor, session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

        cursor.execute(
            'DELETE FROM dbo."ChatSessions" WHERE "SessionID"=? AND "UserID"=?',
            (session_id, user_id),
        )
        deleted = cursor.rowcount
        connection.commit()

    return {"deleted": deleted, "message": "Da xoa cuoc tro chuyen"}


@router.get("/status")
def chat_status(current_user=Depends(require_user_or_admin)):
    cached = _get_cached_gemini_test() if GEMINI_API_KEY else None
    if cached:
        return {
            "configured": bool(GEMINI_API_KEY),
            "model": GEMINI_MODEL,
            "connection_tested": bool(cached["connection_tested"]),
            "connection_status": cached["connection_status"],
            "detail": cached.get("detail"),
        }
    return {
        "configured": bool(GEMINI_API_KEY),
        "model": GEMINI_MODEL,
        "connection_tested": False,
        "connection_status": "configured" if GEMINI_API_KEY else "not_configured",
    }


GEMINI_TEST_CACHE_TTL_SECONDS = 300
_gemini_test_cache = {"expires_at": 0, "result": None}


def _get_cached_gemini_test():
    if time.monotonic() < _gemini_test_cache["expires_at"]:
        result = _gemini_test_cache["result"]
        return dict(result) if result else None
    return None


def _set_cached_gemini_test(result: dict):
    _gemini_test_cache["expires_at"] = time.monotonic() + GEMINI_TEST_CACHE_TTL_SECONDS
    _gemini_test_cache["result"] = dict(result)


@router.post("/test")
def test_chat_connection(confirm_provider_call: bool = False, force: bool = False, current_user=Depends(require_user_or_admin)):
    if not confirm_provider_call:
        raise HTTPException(status_code=400, detail="Cần xác nhận gọi dịch vụ Gemini trước khi kiểm thử.")
    if not force and GEMINI_API_KEY:
        cached = _get_cached_gemini_test()
        if cached:
            return cached

    if not GEMINI_API_KEY:
        result = {
            "configured": False,
            "model": GEMINI_MODEL,
            "connection_tested": False,
            "connection_status": "not_configured",
            "detail": "GEMINI_API_KEY chưa được cấu hình.",
        }
        _set_cached_gemini_test(result)
        return result

    if current_user is not None:
        connection_test_limit.require(current_user["UserID"])

    try:
        answer = _gemini_response(CONNECTION_PROMPT)
        result = {
            "configured": True,
            "model": GEMINI_MODEL,
            "connection_tested": True,
            "connection_status": "success",
            "detail": None,
            "answer": answer[:120],
        }
        _set_cached_gemini_test(result)
        return result
    except HTTPException as exc:
        detail = str(exc.detail)
        connection_status = _connection_status(exc)

        result = {
            "configured": bool(GEMINI_API_KEY),
            "model": GEMINI_MODEL,
            "connection_tested": True,
            "connection_status": connection_status,
            "detail": detail,
        }
        _set_cached_gemini_test(result)
        return result
