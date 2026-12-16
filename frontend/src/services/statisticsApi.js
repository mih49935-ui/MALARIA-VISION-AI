import { apiFetch } from "./apiFetch.js";
import { API_BASE as API } from "../roleUtils.js";

export async function getAdvancedStatistics({ range = "all", dateFrom = "", dateTo = "" } = {}) {
  const token = localStorage.getItem("malaria_ai_token");

  if (!token) {
    throw new Error("Vui lòng đăng nhập để xem thống kê.");
  }

  const query = new URLSearchParams();
  if (range) query.set("range", range);
  if (dateFrom) query.set("date_from", dateFrom);
  if (dateTo) query.set("date_to", dateTo);

  const response = await apiFetch(`${API}/api/statistics/advanced?${query}`, {
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
    },
    cache: "no-store",
  });

  const data = await response.json().catch(() => null);

  if (response.status === 401) {
    throw new Error("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.");
  }

  if (!response.ok) {
    throw new Error(
      typeof data?.detail === "string"
        ? data.detail
        : "Không thể tải thống kê nâng cao.",
    );
  }

  return data;
}

export async function downloadStatisticsReport(format = "pdf", { range = "all", dateFrom = "", dateTo = "", timeMode = "day" } = {}) {
  const token = localStorage.getItem("malaria_ai_token");
  if (!token) throw new Error("Vui lòng đăng nhập để xuất báo cáo.");
  if (!["pdf", "excel"].includes(format)) throw new Error("Định dạng báo cáo không hợp lệ.");

  const query = new URLSearchParams({ range, time_mode: timeMode });
  if (dateFrom) query.set("date_from", dateFrom);
  if (dateTo) query.set("date_to", dateTo);

  const response = await apiFetch(`${API}/api/reports/statistics/${format === "excel" ? "excel" : "pdf"}?${query}`, {
    headers: { Authorization: `Bearer ${token}`, Accept: format === "excel" ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" : "application/pdf" },
    cache: "no-store",
  });

  if (response.status === 401) throw new Error("Phiên đăng nhập không hợp lệ hoặc đã hết hạn.");
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(data?.detail || "Không thể xuất báo cáo thống kê.");
  }

  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") || "";
  const match = disposition.match(/filename="?([^";]+)"?/i);
  const filename = match?.[1] || `MALARIA_AI_Thong_ke.${format === "excel" ? "xlsx" : "pdf"}`;

  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);

  return filename;
}
