import { apiFetch } from "./apiFetch.js";
import { API_BASE as API } from "../roleUtils.js";

// ==========================================
// 1. XÁC THỰC NGƯỜI DÙNG
// ==========================================

const headers = () => {
  const token = localStorage.getItem("malaria_ai_token");

  return {
    Authorization: `Bearer ${token}`,
  };
};

// ==========================================
// 2. LẤY DANH SÁCH LỊCH SỬ
// ==========================================

export async function getHistory(params = {}, signal) {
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

  const response = await apiFetch(
    `${API}/api/history?${query}`,
    {
      signal,
      headers: headers(),
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || "Không thể tải lịch sử phân tích"
    );
  }

  return data;
}

// ==========================================
// 3. LẤY CHI TIẾT PHÂN TÍCH
// ==========================================

export async function getHistoryDetail(analysisId, signal) {
  const response = await apiFetch(
    `${API}/api/history/${analysisId}`,
    {
      signal,
      headers: headers(),
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.detail || "Không thể tải chi tiết phân tích"
    );
  }

  return data;
}

// ==========================================
// 4. LẤY HÌNH ẢNH PHÂN TÍCH
// ==========================================

export async function getHistoryImageBlob(analysisId, signal) {
  const response = await apiFetch(
    `${API}/api/history/${analysisId}/image`,
    {
      signal,
      headers: headers(),
    }
  );

  if (!response.ok) {
    throw new Error(
      "Ảnh phân tích không còn khả dụng"
    );
  }

  return URL.createObjectURL(await response.blob());
}

// ==========================================
// 5. TẢI BÁO CÁO PDF KÈM GRAD-CAM
// ==========================================

export async function downloadAnalysisPdf(analysisId) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error(
      "Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại."
    );
  }

  const id = Number(analysisId);

  if (!Number.isSafeInteger(id) || id <= 0) {
    throw new Error("Mã phân tích không hợp lệ");
  }

  const response = await apiFetch(
    `${API}/api/reports/analysis/${id}/pdf`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/pdf",
      },
      cache: "no-store",
    }
  );

  if (response.status === 401) {
    throw new Error(
      "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Không thể xuất báo cáo PDF"
    );
  }

  const contentType =
    response.headers.get("content-type") || "";

  if (!contentType.includes("application/pdf")) {
    throw new Error(
      "Dữ liệu trả về không phải file PDF"
    );
  }

  const blob = await response.blob();

  if (blob.size === 0) {
    throw new Error("File PDF không có dữ liệu");
  }

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");

  link.href = url;
  link.download = `MALARIA_AI_Analysis_${id}.pdf`;

  document.body.appendChild(link);

  try {
    link.click();
  } finally {
    link.remove();

    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 1000);
  }
}

// ==========================================
// 5.1. LẤY PDF CHO XEM TRƯỚC VÀ IN
// ==========================================

export async function getAnalysisPdfBlob(analysisId, signal) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error("Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại.");
  }

  const id = Number(analysisId);

  if (!Number.isSafeInteger(id) || id <= 0) {
    throw new Error("Mã phân tích không hợp lệ");
  }

  const response = await apiFetch(
    `${API}/api/reports/analysis/${id}/pdf`,
    {
      signal,
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/pdf",
      },
      cache: "no-store",
    }
  );

  if (response.status === 401) {
    throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Không thể chuẩn bị báo cáo để xem trước"
    );
  }

  const contentType = response.headers.get("content-type") || "";

  if (!contentType.includes("application/pdf")) {
    throw new Error("Dữ liệu trả về không phải file PDF");
  }

  const blob = await response.blob();

  if (blob.size === 0) {
    throw new Error("File PDF không có dữ liệu");
  }

  return blob;
}

// ==========================================
// 6. TẢI BÁO CÁO EXCEL LỊCH SỬ
// ==========================================

export async function downloadHistoryExcel(params = {}) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error(
      "Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại."
    );
  }

  const query = new URLSearchParams();

  ["search", "prediction", "date_from", "date_to", "sort"].forEach(
    (key) => {
      const value = params[key];

      if (value !== undefined && value !== null && value !== "") {
        query.set(key, String(value));
      }
    }
  );

  const response = await apiFetch(
    `${API}/api/reports/history/excel?${query}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      },
      cache: "no-store",
    }
  );

  if (response.status === 401) {
    throw new Error(
      "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Không thể xuất báo cáo Excel"
    );
  }

  const contentType =
    response.headers.get("content-type") || "";

  if (!contentType.includes(
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
  )) {
    throw new Error("Dữ liệu trả về không phải file Excel");
  }

  const blob = await response.blob();

  if (blob.size === 0) {
    throw new Error("File Excel không có dữ liệu");
  }

  const disposition =
    response.headers.get("content-disposition") || "";
  const filenameMatch = disposition.match(/filename="([^"]+)"/i);
  const filename = filenameMatch?.[1]
    || `MALARIA_AI_Lich_su_${new Date().toISOString().replace(/[:.]/g, "-")}.xlsx`;

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;

  document.body.appendChild(link);

  try {
    link.click();
  } finally {
    link.remove();

    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 1000);
  }
}

// ==========================================
// 7. TẢI BÁO CÁO CSV LỊCH SỬ
// ==========================================

export async function downloadHistoryCsv(params = {}) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error(
      "Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại."
    );
  }

  const query = new URLSearchParams();

  ["search", "prediction", "date_from", "date_to", "sort"].forEach(
    (key) => {
      const value = params[key];

      if (value !== undefined && value !== null && value !== "") {
        query.set(key, String(value));
      }
    }
  );

  const response = await apiFetch(
    `${API}/api/reports/history/csv?${query}`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "text/csv",
      },
      cache: "no-store",
    }
  );

  if (response.status === 401) {
    throw new Error(
      "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."
    );
  }

  if (!response.ok) {
    const data = await response.json().catch(() => null);

    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Không thể xuất báo cáo CSV"
    );
  }

  const contentType = response.headers.get("content-type") || "";

  if (!contentType.includes("text/csv")) {
    throw new Error("Dữ liệu trả về không phải file CSV");
  }

  const blob = await response.blob();

  if (blob.size === 0) {
    throw new Error("File CSV không có dữ liệu");
  }

  const disposition = response.headers.get("content-disposition") || "";
  const filenameMatch = disposition.match(/filename="([^"]+)"/i);
  const filename = filenameMatch?.[1]
    || `MALARIA_AI_Lich_su_${new Date().toISOString().replace(/[:.]/g, "-")}.csv`;

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");

  link.href = url;
  link.download = filename;

  document.body.appendChild(link);

  try {
    link.click();
  } finally {
    link.remove();

    setTimeout(() => {
      URL.revokeObjectURL(url);
    }, 1000);
  }
}
