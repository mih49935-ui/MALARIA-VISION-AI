import { useEffect, useRef, useState } from "react";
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

const API_BASE = "http://127.0.0.1:8000";

const suggestions = [
  "Sốt rét lây truyền và phòng ngừa như thế nào?",
  "Parasitized và Uninfected khác nhau ra sao?",
  "Accuracy, Precision, Recall và F1-Score nghĩa là gì?",
  "MobileNetV2 phân tích ảnh tế bào máu hoạt động thế nào?",
];

export default function AIChat({ account, analysisResult }) {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copiedId, setCopiedId] = useState(null);
  const [lastQuestion, setLastQuestion] = useState("");
  const [shareAnalysis, setShareAnalysis] = useState(false);
  const endRef = useRef(null);
  const abortRef = useRef(null);

  const token = () => localStorage.getItem("malaria_ai_token");

  const authHeaders = () => ({
    Authorization: `Bearer ${token()}`,
  });

  const loadSessions = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/chat/sessions`, {
        headers: authHeaders(),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể tải lịch sử trò chuyện.");
      setSessions(data.sessions || []);
    } catch (err) {
      setError(err.message);
    }
  };

  const loadMessages = async (sessionId) => {
    if (!sessionId) {
      setMessages([]);
      return;
    }
    try {
      const response = await fetch(`${API_BASE}/api/chat/sessions/${sessionId}/messages`, {
        headers: authHeaders(),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Không thể tải tin nhắn.");
      setMessages((data.messages || []).map((item) => ({
        id: item.message_id,
        role: item.role,
        content: item.content,
      })));
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const newChat = () => {
    abortRef.current?.abort();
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

    setLastQuestion(content);
    setError("");
    setQuestion("");
    setMessages((current) => [...current, { id: `user-${Date.now()}`, role: "user", content }]);
    setLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: {
          ...authHeaders(),
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          question: content,
          session_id: activeSessionId,
          share_analysis: shareAnalysis ? analysisResult : null,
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
      if (err.name !== "AbortError") {
        setError(err.message || "Có lỗi khi kết nối trợ lý AI.");
      }
    } finally {
      setLoading(false);
      abortRef.current = null;
    }
  };

  const stopWaiting = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const deleteSession = async (sessionId) => {
    try {
      const response = await fetch(`${API_BASE}/api/chat/sessions/${sessionId}`, {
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
      setTimeout(() => setCopiedId(null), 1600);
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
