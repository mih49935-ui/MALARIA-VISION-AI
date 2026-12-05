const API_URL = "http://127.0.0.1:8000";

export async function getAdminDashboard() {
  const token = localStorage.getItem("malaria_ai_token");

  let response;
  try {
    response = await fetch(`${API_URL}/api/admin/dashboard`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
  } catch {
    throw new Error("Không thể kết nối Backend FastAPI.");
  }

  const data = await response.json().catch(() => null);

  if (response.status === 401) {
    throw new Error("Phiên đăng nhập đã hết hạn hoặc JWT không hợp lệ.");
  }
  if (response.status === 403) {
    throw new Error("Tài khoản hiện tại không có quyền truy cập khu vực quản trị.");
  }
  if (!response.ok) {
    throw new Error(data?.detail || "Không thể tải dữ liệu quản trị.");
  }

  return data;
}

export async function getAdminUsers(params) {
  const token = localStorage.getItem("malaria_ai_token");
  const query = new URLSearchParams(params).toString();
  let response;
  try {
    response = await fetch(`${API_URL}/api/admin/users?${query}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    });
  } catch {
    throw new Error("Không thể kết nối Backend FastAPI.");
  }
  const data = await response.json().catch(() => null);
  if (response.status === 401)
    throw new Error("Phiên đăng nhập đã hết hạn hoặc JWT không hợp lệ.");
  if (response.status === 403) throw new Error("Tài khoản không có quyền truy cập.");
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải danh sách tài khoản.");
  return data;
}

export async function getAdminUserDetail(userId) {
  const token = localStorage.getItem("malaria_ai_token");
  const response = await fetch(
    `${API_URL}/api/admin/users/${encodeURIComponent(userId)}`,
    {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }
  );
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải chi tiết tài khoản.");
  return data;
}

async function patchAdminUser(path, body) {
  const token = localStorage.getItem("malaria_ai_token");
  const response = await fetch(`${API_URL}${path}`, {
    method: "PATCH",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(data?.detail || "Không thể cập nhật tài khoản.");
  return data;
}

export const patchAdminUserStatus = (userId, isActive) =>
  patchAdminUser(`/api/admin/users/${userId}/status`, { is_active: isActive });
export const patchAdminUserRole = (userId, role) =>
  patchAdminUser(`/api/admin/users/${userId}/role`, { role });

export async function getAdminAuditLogs(params) {
  const token = localStorage.getItem("malaria_ai_token");
  const query = new URLSearchParams(params).toString();
  const response = await fetch(
    `${API_URL}/api/admin/audit-logs?${query}`,
    {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    }
  );
  const data = await response.json().catch(() => null);
  if (response.status === 401)
    throw new Error("Phiên đăng nhập đã hết hạn hoặc JWT không hợp lệ.");
  if (response.status === 403)
    throw new Error("Tài khoản không có quyền xem nhật ký.");
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải nhật ký hoạt động.");
  return data;
}

export async function getAdminAuditStats() {
  const token = localStorage.getItem("malaria_ai_token");
  const response = await fetch(
    `${API_URL}/api/admin/audit-logs/stats`,
    {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    }
  );
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải thống kê nhật ký.");
  return data;
}

export async function getAdminAuditLogDetail(logId) {
  const token = localStorage.getItem("malaria_ai_token");
  const response = await fetch(
    `${API_URL}/api/admin/audit-logs/${encodeURIComponent(logId)}`,
    {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }
  );
  const data = await response.json().catch(() => null);
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải chi tiết nhật ký.");
  return data;
}

export async function getAdminSecurity() {
  const token = localStorage.getItem("malaria_ai_token");
  const response = await fetch(
    `${API_URL}/api/admin/security`,
    {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      cache: "no-store",
    }
  );
  const data = await response.json().catch(() => null);
  if (response.status === 401)
    throw new Error("Phiên đăng nhập hết hạn hoặc JWT không hợp lệ.");
  if (response.status === 403)
    throw new Error("Tài khoản không có quyền truy cập bảo mật.");
  if (!response.ok)
    throw new Error(data?.detail || "Không thể tải dữ liệu bảo mật.");
  return data;
}
