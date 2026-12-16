import { apiFetch } from "./apiFetch.js";
import { API_BASE as API_URL } from "../roleUtils.js";

async function requestAuth(endpoint, payload) {
  let response;

  try {
    response = await apiFetch(
      `${API_URL}/api/auth/${endpoint}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      }
    );
  } catch {
    throw new Error(
      "Không kết nối được FastAPI. Hãy kiểm tra backend đang chạy."
    );
  }

  const result = await response.json().catch(() => null);

  if (!response.ok) {
    const detail = result?.detail;

    const message =
      typeof detail === "string"
        ? detail
        : Array.isArray(detail)
          ? detail.map((item) => item.msg).join("; ")
          : "Yêu cầu thất bại. Vui lòng thử lại.";

    throw new Error(message);
  }

  return result;
}

export const loginApi = (email, password) =>
  requestAuth("login", {
    email,
    password,
  });

export const registerApi = (fullName, email, password) =>
  requestAuth("register", {
    full_name: fullName,
    email,
    password,
  });

export const changePasswordApi = (token, currentPassword, newPassword, confirmPassword) => {
  return apiFetch(`${API_URL}/api/auth/change-password`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
      confirm_new_password: confirmPassword,
    }),
  }).then(async (response) => {
    const result = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(result?.detail || "Không thể đổi mật khẩu.");
    }
    return result;
  }).catch((error) => {
    if (error instanceof TypeError) {
      throw new Error("Không kết nối được FastAPI. Hãy kiểm tra backend đang chạy.");
    }
    throw error;
  });
};