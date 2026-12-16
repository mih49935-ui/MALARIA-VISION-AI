import { apiFetch } from "./apiFetch.js";
import { API_BASE as API } from "../roleUtils.js";

async function request(path, options = {}) {
  const token = localStorage.getItem("malaria_ai_token");
  if (!token) throw new Error("Phiên đăng nhập không hợp lệ.");
  const response = await apiFetch(`${API}${path}`, {
    ...options,
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${token}`,
      ...(options.body ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
    cache: "no-store",
  });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(typeof data?.detail === "string" ? data.detail : `Yêu cầu thất bại. HTTP ${response.status}`);
  return data;
}

export const getEligibleDoctors = (params = {}, signal) => {
  const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")).toString();
  return request(`/api/user/doctors${query ? `?${query}` : ""}`, { signal });
};
export const getEligibleDoctorDetail = (doctorId) => request(`/api/user/doctors/${encodeURIComponent(doctorId)}`);
export const getReviewStatistics = (signal) => request("/api/user/review-requests/statistics", { signal });
export const getReviewRequests = (params = {}, signal) => {
  const query = new URLSearchParams(Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== "")).toString();
  return request(`/api/user/review-requests${query ? `?${query}` : ""}`, { signal });
};
export const getReviewRequestDetail = (requestId, signal) =>
  request(`/api/user/review-requests/${encodeURIComponent(requestId)}`, { signal });
export const createReviewRequest = (payload) => request("/api/user/review-requests", { method: "POST", body: JSON.stringify(payload) });
export const cancelReviewRequest = (requestId, reason) => request(`/api/user/review-requests/${encodeURIComponent(requestId)}/cancel`, { method: "PATCH", body: JSON.stringify({ reason }) });
