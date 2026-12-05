import os
import time
from pathlib import Path
from collections import defaultdict, deque

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from db import get_connection
from security import get_current_user

load_dotenv(Path(__file__).resolve().with_name(".env"))

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

router = APIRouter(prefix="/api/chat", tags=["AI Assistant"])

MAX_QUESTION_LENGTH = 2000
MAX_MESSAGES_PER_MINUTE = 12
request_windows = defaultdict(deque)


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)
    session_id: int | None = Field(default=None, ge=1)
    share_analysis: dict | None = None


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


def _check_rate_limit(user_id: int):
    now = time.monotonic()
    window = request_windows[user_id]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= MAX_MESSAGES_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Bạn đã gửi quá nhiều yêu cầu. Vui lòng thử lại sau ít phút.")
    window.append(now)


def _owned_session(cursor, session_id: int, user_id: int):
    cursor.execute(
        "SELECT SessionID, UserID, Title FROM dbo.ChatSessions WHERE SessionID=? AND UserID=?",
        (session_id, user_id),
    )
    return cursor.fetchone()


def _create_session(cursor, user_id: int, question: str):
    title = question.strip().replace("\r", " ").replace("\n", " ")[:60]
    if not title:
        title = "Cuộc trò chuyện mới"
    cursor.execute(
        "INSERT INTO dbo.ChatSessions (UserID, Title, CreatedAt, UpdatedAt) "
        "OUTPUT INSERTED.SessionID, INSERTED.Title "
        "VALUES (?, ?, SYSUTCDATETIME(), SYSUTCDATETIME())",
        (user_id, title),
    )
    return cursor.fetchone()


def _gemini_response(question: str, history: list[tuple[str, str]], share_analysis: dict | None):
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY chưa được cấu hình. Vui lòng cấu hình GEMINI_API_KEY trong backend/.env.",
        )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=GEMINI_API_KEY)

        context = []
        for role, content in history[-12:]:
            context.append({"role": "user" if role == "user" else "model", "parts": [{"text": content}]})

        safe_analysis = None
        if share_analysis:
            allowed = ("predicted_label", "confidence", "parasitized_probability", "uninfected_probability", "model_name")
            safe_analysis = {key: share_analysis[key] for key in allowed if key in share_analysis}

        prompt_parts = [SYSTEM_PROMPT, "\nCâu hỏi người dùng:", question]
        if safe_analysis:
            prompt_parts.extend(["\nKết quả dự đoán người dùng chủ động chia sẻ:", str(safe_analysis)])

        last_error = None
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=context + [{"role": "user", "parts": [{"text": "\n".join(prompt_parts)}]}],
                    config=types.GenerateContentConfig(
                        temperature=0.35,
                        max_output_tokens=900,
                        http_options=types.HttpOptions(timeout=45000),
                    ),
                )
                text = (getattr(response, "text", None) or "").strip()
                if not text:
                    raise HTTPException(status_code=502, detail="Gemini không trả về nội dung phản hồi.")
                return text

            except HTTPException:
                raise
            except TimeoutError:
                last_error = HTTPException(
                    status_code=504,
                    detail="Gemini đã hết thời gian chờ 45 giây. Vui lòng thử lại sau.",
                )
                if attempt < 2:
                    time.sleep(1 * (2 ** attempt))
                    continue
            except Exception as exc:
                message = str(exc).lower()
                status_code = getattr(exc, "status_code", None)

                if "deadline" in message or "timed out" in message or "timeout" in message or status_code == 504:
                    last_error = HTTPException(status_code=504, detail="Gemini đã hết thời gian chờ. Vui lòng thử lại sau.")
                    if attempt < 2:
                        time.sleep(1 * (2 ** attempt))
                        continue
                elif "unavailable" in message or "high demand" in message or status_code == 503:
                    last_error = HTTPException(status_code=503, detail="Gemini đang quá tải tạm thời. Vui lòng thử lại sau.")
                    if attempt < 2:
                        time.sleep(1 * (2 ** attempt))
                        continue
                elif "api key" in message or "401" in message or "403" in message or status_code in (401, 403):
                    last_error = HTTPException(status_code=502, detail="API key Gemini không hợp lệ hoặc không có quyền truy cập.")
                elif "429" in message or "quota" in message or "resource exhausted" in message or status_code == 429:
                    last_error = HTTPException(status_code=429, detail="Gemini đã vượt giới hạn request. Vui lòng thử lại sau.")
                elif "404" in message or "not found" in message or "not supported for generatecontent" in message or status_code == 404:
                    last_error = HTTPException(status_code=502, detail="GEMINI_MODEL không khả dụng. Hãy kiểm tra tên model trong backend/.env.")
                else:
                    last_error = HTTPException(status_code=502, detail="Không thể kết nối Gemini API. Vui lòng kiểm tra mạng và thử lại.")

                raise last_error

        if last_error:
            raise last_error
    except HTTPException:
        raise
    except TimeoutError:
        raise HTTPException(status_code=504, detail="Gemini đã hết thời gian chờ 45 giây. Vui lòng thử lại.")
    except Exception as exc:
        message = str(exc).lower()
        status_code = getattr(exc, "status_code", None)
        if "deadline" in message or "timed out" in message or "timeout" in message or status_code == 504:
            raise HTTPException(status_code=504, detail="Gemini đã hết thời gian chờ. Vui lòng thử lại sau.")
        if "unavailable" in message or "high demand" in message or status_code == 503:
            raise HTTPException(status_code=503, detail="Gemini đang quá tải tạm thời. Vui lòng thử lại sau.")
        if "api key" in message or "401" in message or "403" in message or status_code in (401, 403):
            raise HTTPException(status_code=502, detail="API key Gemini không hợp lệ hoặc không có quyền truy cập.")
        if "429" in message or "quota" in message or "resource exhausted" in message or status_code == 429:
            raise HTTPException(status_code=429, detail="Gemini đã vượt giới hạn request. Vui lòng thử lại sau.")
        if "404" in message or "not found" in message or "not supported for generatecontent" in message or status_code == 404:
            raise HTTPException(status_code=502, detail="GEMINI_MODEL không khả dụng. Hãy kiểm tra tên model trong backend/.env.")
        raise HTTPException(status_code=502, detail="Không thể kết nối Gemini API. Vui lòng kiểm tra mạng và thử lại.")


@router.post("", status_code=status.HTTP_200_OK)
def send_chat(data: ChatRequest, current_user=Depends(get_current_user)):
    if not GEMINI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="GEMINI_API_KEY chưa được cấu hình. Vui lòng cấu hình GEMINI_API_KEY trong backend/.env.",
        )

    user_id = current_user["UserID"]
    question = data.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")

    _check_rate_limit(user_id)

    with get_connection() as connection:
        cursor = connection.cursor()

        if data.session_id:
            session = _owned_session(cursor, data.session_id, user_id)
            if not session:
                raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")
            session_id = session[0]
            cursor.execute(
                "SELECT TOP (12) Role, Content FROM dbo.ChatMessages "
                "WHERE SessionID=? ORDER BY CreatedAt ASC, MessageID ASC",
                (session_id,),
            )
            history = [(row[0], row[1]) for row in cursor.fetchall()][-12:]
        else:
            created = _create_session(cursor, user_id, question)
            session_id = created[0]
            history = []

        cursor.execute(
            "INSERT INTO dbo.ChatMessages (SessionID, Role, Content, CreatedAt) "
            "VALUES (?, 'user', ?, SYSUTCDATETIME())",
            (session_id, question),
        )
        connection.commit()

    answer = _gemini_response(question, history, data.share_analysis)

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "INSERT INTO dbo.ChatMessages (SessionID, Role, Content, CreatedAt) "
            "VALUES (?, 'assistant', ?, SYSUTCDATETIME())",
            (session_id, answer),
        )
        cursor.execute(
            "UPDATE dbo.ChatSessions SET UpdatedAt=SYSUTCDATETIME() WHERE SessionID=? AND UserID=?",
            (session_id, user_id),
        )
        connection.commit()

    return {
        "session_id": session_id,
        "title": question[:60],
        "answer": answer,
    }


@router.get("/sessions")
def list_sessions(current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT SessionID, Title, CreatedAt, UpdatedAt FROM dbo.ChatSessions "
            "WHERE UserID=? ORDER BY UpdatedAt DESC, SessionID DESC",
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
def get_messages(session_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        session = _owned_session(cursor, session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

        cursor.execute(
            "SELECT MessageID, Role, Content, CreatedAt FROM dbo.ChatMessages "
            "WHERE SessionID=? ORDER BY CreatedAt ASC, MessageID ASC",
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
def delete_session(session_id: int, current_user=Depends(get_current_user)):
    user_id = current_user["UserID"]
    with get_connection() as connection:
        cursor = connection.cursor()
        session = _owned_session(cursor, session_id, user_id)
        if not session:
            raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

        cursor.execute(
            "DELETE FROM dbo.ChatSessions WHERE SessionID=? AND UserID=?",
            (session_id, user_id),
        )
        deleted = cursor.rowcount
        connection.commit()

    return {"deleted": deleted, "message": "Da xoa cuoc tro chuyen"}


@router.get("/status")
def chat_status(current_user=Depends(get_current_user)):
    cached = _get_cached_gemini_test()
    if cached:
        return {
            "configured": bool(GEMINI_API_KEY),
            "model": GEMINI_MODEL,
            "connection_tested": True,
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
def test_chat_connection(force: bool = False, current_user=Depends(get_current_user)):
    if not force:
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

    try:
        answer = _gemini_response("Trả lời ngắn: xác nhận kết nối trợ lý Gemini hoạt động.", [], None)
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
        lowered = detail.lower()
        if exc.status_code == 503 or "quá tải" in lowered:
            connection_status = "overloaded"
        elif exc.status_code == 504 or "thời gian chờ" in lowered:
            connection_status = "timeout"
        elif exc.status_code == 429 or "429" in lowered or "quota" in lowered or "giới hạn" in lowered:
            connection_status = "rate_limited"
        elif "api key" in lowered:
            connection_status = "invalid_key"
        elif "gemini_model" in lowered or "gEMINI_MODEL" in detail or exc.status_code == 404:
            connection_status = "invalid_model"
        else:
            connection_status = "error"

        result = {
            "configured": bool(GEMINI_API_KEY),
            "model": GEMINI_MODEL,
            "connection_tested": True,
            "connection_status": connection_status,
            "detail": detail,
        }
        _set_cached_gemini_test(result)
        return result
