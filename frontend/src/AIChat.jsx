import { apiFetch } from "./services/apiFetch.js";
import { useCallback, useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import {
  Bot,
  Copy,
  Plus,
  Send,
  Square,
  RotateCcw,
  Trash2,
  User,
  Check,
} from "lucide-react";
import "./AIChat.css";

import { API_BASE } from "./roleUtils.js";

const authHeaders = () => ({ Authorization: `Bearer ${localStorage.getItem("malaria_ai_token")}` });

const geminiStatusLabels = {
  not_configured: "Chưa cấu hình khóa Gemini trên máy chủ",
  configured: "Đã cấu hình, chưa xác nhận kết nối",
  success: "Đã xác nhận kết nối Gemini",
  rate_limited: "Gemini đã vượt giới hạn sử dụng",
  timeout: "Gemini đã hết thời gian chờ",
  invalid_key: "Khóa Gemini không hợp lệ hoặc không có quyền",
  invalid_model: "Mô hình Gemini không khả dụng",
  overloaded: "Gemini đang quá tải",
  error: "Chưa thể kết nối Gemini",
};

const suggestions = [
  "Sốt rét lây truyền và phòng ngừa như thế nào?",
  "Parasitized và Uninfected khác nhau ra sao?",
  "Accuracy, Precision, Recall và F1-Score nghĩa là gì?",
  "MobileNetV2 phân tích ảnh tế bào máu hoạt động thế nào?",
];

export default function AIChat({ analysisResult }) {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copiedId, setCopiedId] = useState(null);
  const [lastQuestion, setLastQuestion] = useState("");
  const [shareAnalysis, setShareAnalysis] = useState(false);
  const [geminiStatus, setGeminiStatus] = useState(null);
  const endRef = useRef(null);
  const abortRef = useRef(null);
  const statusRequest = useRef(null);

  const sessionsRequest = useRef(null);
  const messagesRequest = useRef(null);
  const copyTimer = useRef(null);

  const loadGeminiStatus = useCallback(async () => {
    statusRequest.current?.abort();
    const request = new AbortController();
    statusRequest.current = request;
    try {
      const response = await apiFetch(`${API_BASE}/api/chat/status`, {
        headers: authHeaders(), signal: request.signal, cache: "no-store",
      });
      const status = response.ok ? await response.json() : { connection_status: "error" };
      if (!request.signal.aborted) setGeminiStatus(status);
    } catch {
      if (!request.signal.aborted) setGeminiStatus({ connection_status: "error" });
    }
  }, []);

  const loadSessions = useCallback(async () => {
    sessionsRequest.current?.abort();
    const controller = new AbortController();
    sessionsRequest.current = controller;
    const { signal } = controller;
    try {
      const response = await apiFetch(`${API_BASE}/api/chat/sessions`, { headers: authHeaders(), signal });
      const data = await response.json();
      if (signal.aborted) return;
      if (!response.ok) throw new Error(data.detail || "Kh?ng th? t?i l?ch s? tr? chuy?n.");
      setSessions(data.sessions || []);
    } catch (err) {
      if (!signal.aborted) setError(err.message);
    }
  }, []);

  const loadMessages = async (sessionId) => {
    messagesRequest.current?.abort();
    const controller = new AbortController();
    messagesRequest.current = controller;
    const { signal } = controller;
    try {
      const response = await apiFetch(`${API_BASE}/api/chat/sessions/${sessionId}/messages`, { headers: authHeaders(), signal });
      const data = await response.json();
      if (signal.aborted) return;
      if (!response.ok) throw new Error(data.detail || "Kh?ng th? t?i tin nh?n.");
      setMessages((data.messages || []).map((item) => ({
        id: item.message_id,
        role: item.role,
        content: item.content,
      })));
    } catch (err) {
      if (!signal.aborted) setError(err.message);
    }
  };

  useEffect(() => {
    const initial = setTimeout(loadSessions, 0);
    const statusTimer = setTimeout(loadGeminiStatus, 0);
    return () => {
      clearTimeout(initial);
      clearTimeout(statusTimer);
      statusRequest.current?.abort();
      clearTimeout(copyTimer.current);
      sessionsRequest.current?.abort();
      messagesRequest.current?.abort();
      abortRef.current?.abort();
      abortRef.current = null;
    };
  }, [loadSessions, loadGeminiStatus]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const newChat = () => {
    abortRef.current?.abort();
    messagesRequest.current?.abort();
    setActiveSessionId(null);
    setMessages([]);
    setQuestion("");
    setError("");
    setLoading(false);
  };

  const selectSession = (sessionId) => {
    abortRef.current?.abort();
    setActiveSessionId(sessionId);
    setError("");
    setLoading(false);
    loadMessages(sessionId);
  };

  const sendQuestion = async (text = question) => {
    const content = text.trim();
    if (!content || loading) return;
    if (!window.confirm("Gửi câu hỏi này tới Gemini? Chỉ gửi câu hỏi giáo dục. Không nhập thông tin nhận dạng, dữ liệu xét nghiệm hoặc nội dung trao đổi riêng tư.")) return;

    messagesRequest.current?.abort();
    setLastQuestion(content);
    setError("");
    setQuestion("");
    setMessages((current) => [...current, { id: `user-${Date.now()}`, role: "user", content }]);
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const response = await apiFetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: {
          ...authHeaders(),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: content,
          session_id: activeSessionId,
          consent_to_gemini: true,
          share_analysis: shareAnalysis && analysisResult ? {
            predicted_label: analysisResult.predicted_label,
            model_name: analysisResult.model_name,
            confidence: analysisResult.confidence,
            parasitized_probability: analysisResult.parasitized_probability,
            uninfected_probability: analysisResult.uninfected_probability,
          } : null,
        }),
        signal: controller.signal,
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể nhận phản hồi từ trợ lý AI.");

      setActiveSessionId(data.session_id);
      setMessages((current) => [...current, {
        id: `assistant-${Date.now()}`,
        role: "assistant",
        content: data.answer,
      }]);
      await loadSessions();
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err.message || "Có lỗi khi kết nối trợ lý AI.");
      }
    } finally {
      if (abortRef.current === controller) {
        setLoading(false);
        abortRef.current = null;
        if (!controller.signal.aborted) void loadGeminiStatus();
      }
    }
  };

  const stopWaiting = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const deleteSession = async (sessionId) => {
    try {
      const response = await apiFetch(`${API_BASE}/api/chat/sessions/${sessionId}`, {
        method: "DELETE",
        headers: authHeaders(),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể xóa cuộc trò chuyện.");
      if (activeSessionId === sessionId) newChat();
      await loadSessions();
    } catch (err) {
      setError(err.message);
    }
  };

  const copyAnswer = async (message) => {
    try {
      await navigator.clipboard.writeText(message.content);
      setCopiedId(message.id);
      clearTimeout(copyTimer.current);
      copyTimer.current = setTimeout(() => setCopiedId(null), 1600);
    } catch {
      setError("Trình duyệt không cho phép sao chép văn bản.");
    }
  };

  const handleKeyDown = (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendQuestion();
    }
  };

  return (
    <div className="ai-chat-page">
      <aside className="chat-history-panel">
        <button className="chat-new-button" onClick={newChat}>
          <Plus size={18} /> Cuộc trò chuyện mới
        </button>

        <div className="chat-history-title">Lịch sử trò chuyện</div>
        <div className="chat-session-list">
          {sessions.map((session) => (
            <div
              key={session.session_id}
              className={`chat-session ${activeSessionId === session.session_id ? "active" : ""}`}
            >
              <button
                className="chat-session-main"
                onClick={() => selectSession(session.session_id)}
              >
                {session.title}
              </button>
              <button
                className="chat-session-delete"
                title="Xóa cuộc trò chuyện"
                onClick={() => deleteSession(session.session_id)}
              >
                <Trash2 size={15} />
              </button>
            </div>
          ))}
          {sessions.length === 0 && (
            <p className="chat-history-empty">Chưa có cuộc trò chuyện nào.</p>
          )}
        </div>
      </aside>

      <section className="chat-conversation-panel">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="chat-ai-avatar large"><Bot size={28} /></div>
            <h2>Malaria AI Assistant</h2>
            <p>Tôi có thể giải thích sốt rét, kết quả dự đoán và cách sử dụng hệ thống.</p>
            <div className="chat-suggestions">
              {suggestions.map((suggestion) => (
                <button key={suggestion} onClick={() => sendQuestion(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="chat-message-list">
            {messages.map((message) => (
              <div key={message.id} className={`chat-message-row ${message.role}`}>
                <div className={`chat-avatar ${message.role}`}>
                  {message.role === "assistant" ? <Bot size={18} /> : <User size={18} />}
                </div>
                <div className="chat-message-content">
                  {message.role === "assistant" ? (
                    <div className="chat-markdown">
                      <ReactMarkdown skipHtml>{message.content}</ReactMarkdown>
                    </div>
                  ) : (
                    <div className="chat-user-text">{message.content}</div>
                  )}
                  {message.role === "assistant" && (
                    <button
                      className="chat-copy-button"
                      onClick={() => copyAnswer(message)}
                      title="Sao chép câu trả lời"
                    >
                      {copiedId === message.id ? <Check size={15} /> : <Copy size={15} />}
                      {copiedId === message.id ? "Đã sao chép" : "Sao chép"}
                    </button>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="chat-message-row assistant">
                <div className="chat-avatar assistant"><Bot size={18} /></div>
                <div className="chat-loading"><span /><span /><span /> AI đang trả lời...</div>
              </div>
            )}
            <div ref={endRef} />
          </div>
        )}

        {error && (
          <div className="chat-error">
            <span>{error}</span>
            {lastQuestion && (
              <button onClick={() => sendQuestion(lastQuestion)} disabled={loading}>
                <RotateCcw size={15} /> Thử lại
              </button>
            )}
          </div>
        )}

        <div className="chat-composer-wrap">
          <p className="chat-service-status" role="status">
            {geminiStatus?.model && <strong>{geminiStatus.model} · </strong>}
            {geminiStatusLabels[geminiStatus?.connection_status] ?? "Đang kiểm tra trạng thái Gemini"}
          </p>
          {analysisResult && (
            <label className="chat-share-analysis">
              <input
                type="checkbox"
                checked={shareAnalysis}
                onChange={(event) => setShareAnalysis(event.target.checked)}
              />
              Chia sẻ kết quả dự đoán hiện tại với trợ lý AI
            </label>
          )}

          {loading && (
            <button className="chat-stop-button" onClick={stopWaiting}>
              <Square size={15} /> Dừng chờ
            </button>
          )}
          <div className="chat-composer">
            <textarea
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Nhập câu hỏi cho trợ lý AI..."
              maxLength={2000}
              rows={1}
            />
            <button
              className="chat-send-button"
              onClick={() => sendQuestion()}
              disabled={!question.trim() || loading}
              aria-label="Gửi câu hỏi"
            >
              <Send size={19} />
            </button>
          </div>
          <div className="chat-disclaimer">
            Trợ lý hỗ trợ giáo dục và không thay thế tư vấn/chẩn đoán y tế.
          </div>
        </div>
      </section>
    </div>
  );
}
