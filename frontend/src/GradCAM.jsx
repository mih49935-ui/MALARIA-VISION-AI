import { useEffect, useRef, useState } from "react";
import { Download, Expand, RefreshCw, ScanSearch, X } from "lucide-react";
import { createGradCAM, downloadGradCAM, getGradCAMImageBlob, getGradCAMInfo } from "./services/gradcamApi.js";
import "./GradCAM.css";

export default function GradCAM({ analysisId, compact = false }) {
  const [info, setInfo] = useState(null);
  const [urls, setUrls] = useState({ original: "", heatmap: "", overlay: "" });
  const [opacity, setOpacity] = useState(45);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [zoom, setZoom] = useState("");

  const urlRef = useRef({ original: "", heatmap: "", overlay: "" });

  const clearUrls = () => {
    Object.values(urlRef.current).forEach((url) => url && URL.revokeObjectURL(url));
    urlRef.current = { original: "", heatmap: "", overlay: "" };
  };

  const load = async (generate = false) => {
    if (!analysisId) return;
    setLoading(true);
    setError("");
    try {
      const data = generate ? await createGradCAM(analysisId) : await getGradCAMInfo(analysisId);
      setInfo(generate ? { ...data, created: true } : data);
      if (data.created || generate) {
        const [original, heatmap, overlay] = await Promise.all([
          getGradCAMImageBlob(analysisId, "original"),
          getGradCAMImageBlob(analysisId, "heatmap"),
          getGradCAMImageBlob(analysisId, "overlay"),
        ]);
        clearUrls();
        urlRef.current = { original, heatmap, overlay };
        setUrls({ original, heatmap, overlay });
      }
    } catch (err) {
      setError(err.message);
      setInfo(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load(false);
    return () => clearUrls();
    // analysisId intentionally controls reload
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [analysisId]);

  const download = async (kind) => {
    try {
      await downloadGradCAM(analysisId, kind);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <section className={`gradcam-panel ${compact ? "compact" : ""}`}>
      <div className="gradcam-heading">
        <div><ScanSearch size={20} /><div><h3>Giải thích kết quả AI – Grad-CAM</h3><p>Trực quan hóa vùng ảnh ảnh hưởng đến dự đoán</p></div></div>
        {info?.created && <button type="button" className="gradcam-secondary" onClick={() => load(false)} disabled={loading}><RefreshCw size={16} className={loading ? "spinning" : ""}/> Làm mới</button>}
      </div>

      {error && <div className="gradcam-error">{error}</div>}

      {loading ? <div className="gradcam-loading"><RefreshCw size={21} className="spinning"/> Đang xử lý Grad-CAM...</div> : !info?.created ? (
        <div className="gradcam-empty">
          <ScanSearch size={38} />
          <h4>Chưa có bản đồ nhiệt</h4>
          <p>Tạo Grad-CAM để giải thích dự đoán của mô hình cho lần phân tích này.</p>
          <button type="button" className="gradcam-primary" onClick={() => load(true)}><ScanSearch size={17}/> Tạo Grad-CAM</button>
        </div>
      ) : (
        <>
          <div className="gradcam-images">
            <article><div className="gradcam-image-title"><span>Ảnh gốc</span><button onClick={() => setZoom(urls.original)} title="Phóng to"><Expand size={16}/></button></div>{urls.original && <img src={urls.original} alt="Ảnh tế bào máu gốc" />}</article>
            <article><div className="gradcam-image-title"><span>Bản đồ nhiệt</span><button onClick={() => setZoom(urls.heatmap)} title="Phóng to"><Expand size={16}/></button></div>{urls.heatmap && <img src={urls.heatmap} alt="Bản đồ nhiệt Grad-CAM" />}</article>
            <article><div className="gradcam-image-title"><span>Ảnh chồng nhiệt</span><button onClick={() => setZoom(urls.overlay)} title="Phóng to"><Expand size={16}/></button></div>{urls.original && urls.heatmap && <div className="gradcam-overlay-preview"><img src={urls.original} alt="Ảnh tế bào máu gốc"/><img src={urls.heatmap} alt="Bản đồ nhiệt Grad-CAM" style={{opacity: opacity / 100}}/></div>}</article>
          </div>

          <div className="gradcam-controls">
            <label>Độ trong suốt lớp nhiệt: <strong>{opacity}%</strong><input type="range" min="10" max="80" value={opacity} onChange={(e) => setOpacity(Number(e.target.value))}/></label>
            <button type="button" onClick={() => download("overlay")}><Download size={16}/> Tải ảnh Grad-CAM</button>
          </div>

          <div className="gradcam-meta">
            <div><span>Kết quả dự đoán</span><strong>{info.prediction}</strong></div>
            <div><span>Độ tin cậy của mô hình</span><strong>{info.confidence == null ? "—" : `${(info.confidence * 100).toFixed(2)}%`}</strong></div>
            <div><span>Lớp mục tiêu</span><strong>{info.target_layer}</strong></div>
            <div><span>Mô hình AI</span><strong>{info.model_name} {info.model_version}</strong></div>
            <div><span>Thời gian xử lý</span><strong>{info.processing_time_ms?.toLocaleString("vi-VN") || "—"} ms</strong></div>
          </div>

          <div className="gradcam-legend"><strong>Chú thích màu:</strong><span><i className="red"/>Đỏ: đóng góp tương đối cao</span><span><i className="yellow"/>Vàng: trung gian</span><span><i className="blue"/>Xanh: đóng góp tương đối thấp</span></div>
          <div className="gradcam-disclaimer">Grad-CAM giúp trực quan hóa những vùng ảnh có ảnh hưởng đến dự đoán của mô hình AI. Bản đồ nhiệt không xác nhận vị trí ký sinh trùng và không thay thế kết luận của chuyên gia y tế.</div>
          <div className="gradcam-research">Hệ thống phục vụ nghiên cứu và hỗ trợ học tập, không phải công cụ chẩn đoán y tế đã được xác thực lâm sàng.</div>
        </>
      )}

      {zoom && <div className="gradcam-zoom" onClick={() => setZoom("")}><button onClick={() => setZoom("")} aria-label="Đóng"><X size={20}/></button><img src={zoom} alt="Ảnh Grad-CAM phóng to" onClick={(e) => e.stopPropagation()}/></div>}
    </section>
  );
}
