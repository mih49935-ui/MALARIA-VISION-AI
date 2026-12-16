import { apiFetch } from "./apiFetch.js";
import { API_BASE as API } from "../roleUtils.js";

const authHeaders = () => {
  const token = localStorage.getItem("malaria_ai_token");
  return { Authorization: `Bearer ${token}` };
};

export async function getLatestModelEvaluation(signal) {
  const response = await apiFetch(`${API}/api/model-evaluation/latest`, { headers: authHeaders(), signal });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tải đánh giá mô hình");
  return data;
}

export async function getModelEvaluationHistory(limit = 20, signal) {
  const response = await apiFetch(`${API}/api/model-evaluation/history?limit=${limit}`, { headers: authHeaders(), signal });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tải lịch sử đánh giá");
  return data;
}

export async function getModelEvaluationChartBlob(kind, signal) {
  const response = await apiFetch(`${API}/api/model-evaluation/charts/${kind}`, { headers: authHeaders(), signal });
  if (!response.ok) throw new Error("Không thể tải biểu đồ đánh giá");
  return URL.createObjectURL(await response.blob());
}
