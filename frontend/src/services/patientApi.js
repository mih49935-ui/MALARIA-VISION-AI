const API = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

// Lấy token đăng nhập
const authHeaders = () => {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error(
      "Bạn chưa đăng nhập. Vui lòng đăng nhập lại."
    );
  }

  return {
    Authorization: `Bearer ${token}`,
    "Content-Type": "application/json",
    Accept: "application/json",
  };
};

// Xử lý thông báo lỗi từ FastAPI
function getErrorMessage(data, status, fallback) {
  if (status === 401) {
    return "Phiên đăng nhập không hợp lệ hoặc đã hết hạn. Vui lòng đăng nhập lại.";
  }

  if (status === 403) {
    return "Bạn không có quyền thực hiện thao tác này.";
  }

  if (typeof data?.detail === "string") {
    return data.detail;
  }

  if (Array.isArray(data?.detail)) {
    return data.detail
      .map((item) => {
        const field = item.loc?.slice(1).join(".") || "";
        return field
          ? `${field}: ${item.msg}`
          : item.msg;
      })
      .join("; ");
  }

  if (status === 404) {
    return "Không tìm thấy hồ sơ hoặc chức năng yêu cầu.";
  }

  if (status === 409) {
    return "Mã bệnh nhân đã tồn tại.";
  }

  if (status >= 500) {
    return "Máy chủ gặp lỗi. Vui lòng kiểm tra backend và SQL Server.";
  }

  return `${fallback} (HTTP ${status})`;
}

// Hàm gọi API dùng chung
async function request(
  path,
  options = {},
  fallback = "Thao tác thất bại"
) {
  const headers = authHeaders();

  let response;

  try {
    response = await fetch(`${API}${path}`, {
      ...options,
      headers: {
        ...headers,
        ...options.headers,
      },
    });
  } catch (error) {
    throw new Error(
      "Không thể kết nối máy chủ. Hãy kiểm tra backend trên cổng 8000."
    );
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      getErrorMessage(data, response.status, fallback)
    );
  }

  return data;
}

// 1. Lấy danh sách bệnh nhân
export async function listPatients(params = {}) {
  const query = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (
      value !== undefined &&
      value !== null &&
      value !== ""
    ) {
      query.set(key, String(value));
    }
  });

  const queryString = query.toString();

  return request(
    `/api/patients${queryString ? `?${queryString}` : ""}`,
    { method: "GET" },
    "Không thể tải danh sách bệnh nhân"
  );
}

// 2. Xem chi tiết bệnh nhân
export async function getPatient(patientId) {
  return request(
    `/api/patients/${encodeURIComponent(patientId)}`,
    { method: "GET" },
    "Không thể tải hồ sơ bệnh nhân"
  );
}

// 3. Thêm bệnh nhân
export async function createPatient(payload) {
  return request(
    "/api/patients",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    "Không thể tạo hồ sơ bệnh nhân"
  );
}

// 4. Cập nhật bệnh nhân
export async function updatePatient(patientId, payload) {
  return request(
    `/api/patients/${encodeURIComponent(patientId)}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
    "Không thể cập nhật hồ sơ"
  );
}

// 5. Lưu trữ bệnh nhân
export async function archivePatient(patientId) {
  return request(
    `/api/patients/${encodeURIComponent(patientId)}`,
    { method: "DELETE" },
    "Không thể lưu trữ hồ sơ"
  );
}

// 6. Lấy lịch sử phân tích
export async function getPatientHistory(patientId) {
  return request(
    `/api/patients/${encodeURIComponent(patientId)}/history`,
    { method: "GET" },
    "Không thể tải lịch sử bệnh nhân"
  );
}

// 7. Khôi phục bệnh nhân
export async function restorePatient(patientId) {
  return request(
    `/api/patients/${encodeURIComponent(patientId)}/restore`,
    { method: "POST" },
    "Không thể khôi phục hồ sơ"
  );
}