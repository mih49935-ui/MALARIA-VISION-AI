import { apiFetch } from "./apiFetch.js";
import { API_BASE } from "../roleUtils.js";

async function request(role, path, options = {}) {
  const { signal, method = "GET", body } = options;
  const token = localStorage.getItem("malaria_ai_token");
  const response = token && await apiFetch(`${API_BASE}/api/${role}/consultations${path}`, {
    method, signal, cache: "no-store",
    headers: { Authorization: `Bearer ${token}`, ...(body && { "Content-Type": "application/json" }) },
    body: body && JSON.stringify(body),
  });
  if (response?.ok) return response.json();
  const status = response?.status || 401;
  const messages = {
    401: "Phiên đăng nhập đã hết hạn.",
    403: "Tài khoản không còn quyền trao đổi.",
    404: "Quyền chia sẻ đã hết hiệu lực hoặc yêu cầu chưa đủ điều kiện trao đổi.",
    409: "Hội thoại đang thay đổi. Vui lòng thử lại.",
    422: "Nội dung không hợp lệ. Vui lòng kiểm tra lại.",
    429: "Bạn đã gửi quá nhiều tin nhắn. Vui lòng thử lại sau.",
    503: "Dịch vụ hỏi đáp tạm thời chưa sẵn sàng.",
  };
  throw Object.assign(new Error(messages[status] || "Không thể xử lý yêu cầu hỏi đáp."), { status });
}

export const getConversations = (role, params, signal) => request(role, `?${new URLSearchParams(params)}`, { signal });
export const getConversation = (role, id, signal) => request(role, `/${id}`, { signal });
export const getMessages = (role, id, signal, before) =>
  request(role, `/${id}/messages?limit=12${before ? `&before_id=${before}` : ""}`, { signal });
export const getUnread = (role, signal) => request(role, "/unread", { signal });
export const markRead = (role, id, through, signal) =>
  request(role, `/${id}/read?through_id=${through}`, { method: "PATCH", signal });
export const sendMessage = (role, id, body, signal) => request(role, `/${id}/messages`, { method: "POST", body, signal });
export const revokeShare = (id, signal) => request("user", `/${id}/revoke-share`, { method: "PATCH", signal });
export const accessLost = (error) => [401, 403, 404].includes(error.status);
export const messagingError = (error) => error.status ? error.message : "Mất kết nối. Vui lòng thử lại.";
