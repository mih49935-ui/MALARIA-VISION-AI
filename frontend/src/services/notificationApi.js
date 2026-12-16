import { apiFetch } from "./apiFetch.js";
import { API_BASE } from "../roleUtils.js";

const errors = {
  401: "Phiên đăng nhập đã hết hạn.",
  403: "Bạn không có quyền truy cập thông báo.",
  404: "Thông báo không còn khả dụng.",
};

export async function notificationRequest(role, token, path = "", { signal, method = "GET" } = {}) {
  let response;
  try {
    if (token) response = await apiFetch(`${API_BASE}/api/${role}/notifications${path}`, {
      method, signal, cache: "no-store", headers: { Authorization: `Bearer ${token}` },
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error("Mất kết nối. Vui lòng thử lại.");
  }
  if (response?.ok) return response.json();
  const status = response?.status || 401;
  throw Object.assign(new Error(errors[status] || "Không thể tải thông báo. Vui lòng thử lại."), { status });
}

