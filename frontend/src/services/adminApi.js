import { apiFetch } from "./apiFetch.js";
import { API_BASE as API_URL } from "../roleUtils.js";
const REQUEST_TIMEOUT = 15000;

// ==========================================
// HAM GOI API QUAN TRI DUNG CHUNG
// ==========================================

export async function adminRequest(path, options = {}) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error("Bạn chưa đăng nhập. Vui lòng đăng nhập lại.");
  }

  const controller = new AbortController();

  const timeoutId = setTimeout(() => {
    controller.abort();
  }, REQUEST_TIMEOUT);

  try {
    const response = await apiFetch(`${API_URL}${path}`, {
      ...options,

      headers: {
        Accept: "application/json",
        ...(options.body
          ? { "Content-Type": "application/json" }
          : {}),
        ...options.headers,
        Authorization: `Bearer ${token}`,
      },

      cache: "no-store",
      signal: options.signal ? AbortSignal.any([options.signal, controller.signal]) : controller.signal,
    });

    const data = await response.json().catch((error) => {
      if (controller.signal.aborted) {
        throw error;
      }

      return null;
    });

    if (response.status === 401) {
      throw new Error(
        "Phiên đăng nhập đã hết hạn hoặc JWT không hợp lệ."
      );
    }

    if (response.status === 403) {
      throw new Error(
        "Tài khoản hiện tại không có quyền truy cập."
      );
    }

    if (response.status === 404) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : "Không tìm thấy dữ liệu hoặc API."
      );
    }

    if (response.status === 409) {
      throw new Error(
        typeof data?.detail === "string"
          ? data.detail
          : "Thao tác không được phép do xung đột dữ liệu."
      );
    }

    if (response.status === 429) {
      throw new Error(
        "Quá nhiều yêu cầu. Vui lòng thử lại sau."
      );
    }

    if (!response.ok) {
      const detail =
        typeof data?.detail === "string"
          ? data.detail
          : `Yêu cầu thất bại. HTTP ${response.status}`;

      throw new Error(detail);
    }

    if (data === null && response.status !== 204) {
      throw new Error("Backend trả về dữ liệu không hợp lệ.");
    }

    return data;
  } catch (error) {
    if (
      controller.signal.aborted ||
      error.name === "AbortError"
    ) {
      throw new Error(
        "Backend phản hồi quá chậm. Vui lòng thử lại sau."
      );
    }

    if (error instanceof TypeError) {
      throw new Error(
        "Không thể kết nối Backend FastAPI."
      );
    }

    throw error;
  } finally {
    clearTimeout(timeoutId);
  }
}

// ==========================================
// DASHBOARD QUAN TRI
// ==========================================

export async function getAdminDashboard(options) {
  return adminRequest("/api/admin/dashboard", options);
}

// ==========================================
// QUAN LY TAI KHOAN
// ==========================================

export async function getAdminUsers(params = {}, options) {
  const query = new URLSearchParams(params).toString();

  return adminRequest(
    `/api/admin/users${query ? `?${query}` : ""}`, options
  );
}

export async function getAdminUserDetail(userId) {
  return adminRequest(
    `/api/admin/users/${encodeURIComponent(userId)}`
  );
}

async function patchAdminUser(path, body) {
  return adminRequest(path, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

// Khoa / mo khoa tai khoan

export const patchAdminUserStatus = (userId, isActive) =>
  patchAdminUser(
    `/api/admin/users/${encodeURIComponent(userId)}/status`,
    {
      is_active: isActive,
    }
  );

// Cap nhat vai tro tai khoan

export const patchAdminUserRole = (userId, role) =>
  patchAdminUser(
    `/api/admin/users/${encodeURIComponent(userId)}/role`,
    {
      role,
    }
  );

// ==========================================
// NHAT KY HE THONG
// ==========================================

export async function getAdminAuditLogs(params = {}, options) {
  const query = new URLSearchParams(params).toString();

  return adminRequest(
    `/api/admin/audit-logs${query ? `?${query}` : ""}`, options
  );
}

export async function getAdminAuditStats(options) {
  return adminRequest("/api/admin/audit-logs/stats", options);
}

export async function getAdminAuditLogDetail(logId) {
  return adminRequest(
    `/api/admin/audit-logs/${encodeURIComponent(logId)}`
  );
}

// ==========================================
// BAO MAT HE THONG
// ==========================================

export async function getAdminSecurity(options) {
  return adminRequest("/api/admin/security", options);
}