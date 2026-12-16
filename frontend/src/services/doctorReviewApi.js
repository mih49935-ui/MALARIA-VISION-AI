import { apiFetch } from "./apiFetch.js";
import { API_BASE } from "../roleUtils.js";

const reviews = "/api/doctor/reviews";

async function request(path, { signal, method = "GET", body, image = false } = {}) {
  const token = localStorage.getItem("malaria_ai_token");
  const response = token && await apiFetch(`${API_BASE}${path}`, {
    signal,
    method,
    cache: "no-store",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: image ? "image/*" : "application/json",
      ...(body && { "Content-Type": "application/json" }),
    },
    body: body && JSON.stringify(body),
  });
  const status = response ? response.status : 401;
  if (response?.ok) return image ? response.blob() : response.json();
  const data = response && await response.json().catch(() => null);
  const messages = {
    401: "Phiên đăng nhập đã hết hiệu lực.",
    403: "Tài khoản không có quyền sử dụng chức năng này.",
    404: "Yêu cầu hoặc ảnh đã không còn khả dụng.",
    409: "Trạng thái hoặc quyền chia sẻ đã thay đổi. Danh sách sẽ được tải lại.",
    422: "Vui lòng kiểm tra nội dung đã nhập.",
  };
  const error = new Error(messages[status] || (typeof data?.detail === "string" ? data.detail : "Không thể tải dữ liệu."));
  error.status = status;
  throw error;
}

export const reviewStatuses = {
  PENDING: "Chờ tiếp nhận",
  IN_REVIEW: "Đang xem xét",
  COMPLETED: "Hoàn thành",
  REJECTED: "Từ chối",
  CANCELLED: "Đã hủy",
};

export function formatReviewDate(value) {
  if (!value) return "—";
  const date = new Date(/(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? value : `${value}Z`);
  return Number.isNaN(date.getTime()) ? "—" : date.toLocaleString("vi-VN");
}

export const getDoctorReviews = (params, signal) =>
  request(`${reviews}?${new URLSearchParams(params)}`, { signal });
export const getDoctorReviewStatistics = (signal) => request(`${reviews}/statistics`, { signal });
export const getDoctorSharedAnalyses = (signal) => request("/api/doctor/shared-analyses", { signal });
export const getDoctorReview = (id, signal) => request(`${reviews}/${id}`, { signal });
export const getDoctorReviewImage = (id, kind, signal) => request(`${reviews}/${id}/image/${kind}`, { signal, image: true });
export const decideDoctorReview = (id, action, reason, signal) =>
  request(`${reviews}/${id}/${action}`, { method: "PATCH", signal, body: action === "reject" ? { reason } : undefined });

export const getProfessionalReviewList = (mode, params, signal) =>
  request(`/api/doctor/professional-reviews/${mode}?${new URLSearchParams(params)}`, { signal });
export const getProfessionalReviewStats = (signal) =>
  request("/api/doctor/professional-reviews/statistics", { signal });
export const saveProfessionalDraft = (id, body, existing) =>
  request(`${reviews}/${id}/professional-review/draft`, { method: existing ? "PUT" : "POST", body });
export const submitProfessionalReview = (id) =>
  request(`${reviews}/${id}/professional-review/submit`, { method: "POST" });
export const getOfficialReview = (id, signal) =>
  request(`/api/user/review-requests/${id}/professional-review`, { signal });

export const reviewResults = {
  AGREE_WITH_AI: "Phù hợp với kết quả AI",
  DISAGREE_WITH_AI: "Không phù hợp với kết quả AI",
  UNCERTAIN: "Chưa đủ cơ sở đánh giá",
  IMAGE_UNSUITABLE: "Ảnh chưa đạt yêu cầu",
};
