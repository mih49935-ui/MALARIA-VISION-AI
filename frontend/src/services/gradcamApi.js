import { apiFetch } from "./apiFetch.js";
import { API_BASE as API } from "../roleUtils.js";

const headers = () => {
  const token = localStorage.getItem("malaria_ai_token");
  return { Authorization: `Bearer ${token}` };
};

export async function getGradCAMInfo(analysisId) {
  const response = await apiFetch(`${API}/api/gradcam/${analysisId}`, { headers: headers() });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tải thông tin Grad-CAM");
  return data;
}

export async function createGradCAM(analysisId) {
  const response = await apiFetch(`${API}/api/gradcam/${analysisId}`, { method: "POST", headers: headers() });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error(data?.detail || "Không thể tạo Grad-CAM");
  return data;
}

export async function getGradCAMImageBlob(analysisId, kind) {
  const response = await apiFetch(`${API}/api/gradcam/${analysisId}/image?kind=${kind}`, { headers: headers() });
  if (!response.ok) throw new Error("Không có quyền truy cập hoặc ảnh Grad-CAM không còn tồn tại");
  return URL.createObjectURL(await response.blob());
}

export async function downloadGradCAM(analysisId, kind) {
  const response = await apiFetch(`${API}/api/gradcam/${analysisId}/image?kind=${kind}`, { headers: headers() });
  if (!response.ok) throw new Error("Không thể tải ảnh Grad-CAM");
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `gradcam_${analysisId}_${kind}.png`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}
