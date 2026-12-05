const API = "http://127.0.0.1:8000";

const authHeaders = () => {
  const token = localStorage.getItem("malaria_ai_token");
  return { Authorization: `Bearer ${token}` };
};

export async function getLatestModelEvaluation() {
  const response = await fetch(`${API}/api/model-evaluation/latest`, { headers: authHeaders() });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tải đánh giá mô hình");
  return data;
}

export async function getModelEvaluationHistory(limit = 20) {
  const response = await fetch(`${API}/api/model-evaluation/history?limit=${limit}`, { headers: authHeaders() });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tải lịch sử đánh giá");
  return data;
}

export async function getModelEvaluationChartBlob(kind) {
  const response = await fetch(`${API}/api/model-evaluation/charts/${kind}`, { headers: authHeaders() });
  if (!response.ok) throw new Error("Không thể tải biểu đồ đánh giá");
  return URL.createObjectURL(await response.blob());
}
