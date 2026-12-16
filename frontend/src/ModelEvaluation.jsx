import { useEffect, useState } from "react";
import { Activity, BrainCircuit, Clock3, Database, Image as ImageIcon, RefreshCw, ShieldAlert } from "lucide-react";
import { getLatestModelEvaluation, getModelEvaluationHistory, getModelEvaluationChartBlob } from "./services/modelEvaluationApi.js";
import "./ModelEvaluation.css";

const metricsInfo = [
  ["accuracy", "Accuracy", "Tỷ lệ dự đoán đúng trên tổng số ảnh test."],
  ["precision", "Precision", "Trong các ảnh mô hình dự đoán Parasitized, tỷ lệ thật là Parasitized."],
  ["recall", "Recall / Sensitivity", "Trong các ảnh thật là Parasitized, tỷ lệ mô hình phát hiện đúng."],
  ["specificity", "Specificity", "Trong các ảnh thật là Uninfected, tỷ lệ mô hình nhận đúng."],
  ["f1_score", "F1-score", "Trung bình điều hòa giữa Precision và Recall."],
  ["roc_auc", "ROC-AUC", "Khả năng phân tách hai lớp trên các ngưỡng phân loại."],
];

export default function ModelEvaluation() {
  const [data, setData] = useState(null);
  const [history, setHistory] = useState([]);
  const [charts, setCharts] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [revision, setRevision] = useState(0);

  const load = () => { setLoading(true); setError(""); setRevision((value) => value + 1); };

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    const urls = [];
    async function fetchEvaluation() {
      try {
        const [latest, historyData] = await Promise.all([
          getLatestModelEvaluation(signal), getModelEvaluationHistory(20, signal),
        ]);
        if (signal.aborted) return;
        const keys = ["confusion", "roc", "pr", "metrics", "training", "distribution"];
        const entries = await Promise.all(keys.map(async (key) => {
          try {
            const url = await getModelEvaluationChartBlob(key, signal);
            if (signal.aborted) URL.revokeObjectURL(url);
            else urls.push(url);
            return [key, url];
          } catch {
            return [key, ""];
          }
        }));
        if (signal.aborted) return;
        setData(latest);
        setHistory(historyData.items || []);
        setCharts(Object.fromEntries(entries));
      } catch (err) {
        if (!signal.aborted) setError(err.message);
      } finally {
        if (!signal.aborted) setLoading(false);
      }
    }
    fetchEvaluation();
    return () => {
      controller.abort();
      urls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [revision]);

  if (loading) return <div className="model-evaluation-loading"><RefreshCw className="spinning" size={22}/> Đang tải đánh giá mô hình...</div>;
  if (error) return <div className="model-evaluation-error">{error}</div>;
  if (!data) return <div className="model-evaluation-error">Chưa có dữ liệu đánh giá mô hình.</div>;

  const matrix = data.confusion_matrix?.matrix || [[0, 0], [0, 0]];

  return (
    <div className="model-evaluation-page">
      <div className="model-evaluation-heading"><div><span>AI MODEL EVALUATION</span><h1>Đánh giá mô hình AI</h1><p>Thống kê chuyên sâu trên tập test độc lập của MobileNetV2.</p></div><button type="button" onClick={load} disabled={loading}><RefreshCw size={17}/> Làm mới</button></div>

      <section className="model-evaluation-summary">
        <div><BrainCircuit size={22}/><span>Mô hình</span><strong>{data.model_name}</strong><small>Phiên bản {data.model_version}</small></div>
        <div><ImageIcon size={22}/><span>Kích thước đầu vào</span><strong>224 × 224 × 3</strong><small>RGB, MobileNetV2 preprocess</small></div>
        <div><Database size={22}/><span>Tập test</span><strong>{data.test_samples?.toLocaleString("vi-VN")}</strong><small>{data.dataset_name}</small></div>
        <div><Clock3 size={22}/><span>Thời gian suy luận</span><strong>{data.average_inference_time_ms?.toFixed(2)} ms/ảnh</strong><small>CPU thực tế</small></div>
      </section>

      <section className="model-evaluation-metrics">
        {metricsInfo.map(([key, label, description]) => (
          <article key={key}><span>{label}</span><strong>{(data[key] * 100).toFixed(2)}%</strong><small>{description}</small></article>
        ))}
      </section>

      <div className="model-evaluation-grid">
        <section><div className="model-evaluation-card-heading"><h3>Ma trận nhầm lẫn</h3><Activity size={19}/></div>
          <div className="model-evaluation-matrix"><div/><b>Parasitized</b><b>Uninfected</b><b>Thực: Parasitized</b><strong className="tp">{matrix[0][0]}</strong><strong className="fn">{matrix[0][1]}</strong><b>Thực: Uninfected</b><strong className="fp">{matrix[1][0]}</strong><strong className="tn">{matrix[1][1]}</strong></div>
          {charts.confusion && <img src={charts.confusion} alt="Ma trận nhầm lẫn"/>}
        </section>
        <section><div className="model-evaluation-card-heading"><h3>So sánh chỉ số</h3><Activity size={19}/></div>{charts.metrics && <img src={charts.metrics} alt="So sánh các chỉ số đánh giá"/>}</section>
      </div>

      <div className="model-evaluation-grid">
        <section><div className="model-evaluation-card-heading"><h3>ROC Curve</h3></div>{charts.roc && <img src={charts.roc} alt="ROC Curve"/>}</section>
        <section><div className="model-evaluation-card-heading"><h3>Precision-Recall Curve</h3></div>{charts.pr && <img src={charts.pr} alt="Precision-Recall Curve"/>}</section>
      </div>

      <div className="model-evaluation-grid">
        <section><div className="model-evaluation-card-heading"><h3>Lịch sử huấn luyện</h3></div>{charts.training ? <img src={charts.training} alt="Training và validation accuracy/loss"/> : <p>Dữ liệu lịch sử huấn luyện chưa có.</p>}</section>
        <section><div className="model-evaluation-card-heading"><h3>Phân bố dữ liệu</h3></div>{charts.distribution && <img src={charts.distribution} alt="Phân bố Train Validation Test"/>}</section>
      </div>

      <section className="model-evaluation-info"><div><h3>Giải thích chỉ số</h3>{metricsInfo.map(([key,label,description]) => <p key={key}><b>{label}:</b> {description}</p>)}</div><div><h3>Thông tin đánh giá</h3><p><b>Ngưỡng:</b> {data.classification_threshold}</p><p><b>Train:</b> {data.train_samples?.toLocaleString("vi-VN")}</p><p><b>Validation:</b> {data.validation_samples?.toLocaleString("vi-VN")}</p><p><b>Test:</b> {data.test_split_samples?.toLocaleString("vi-VN")}</p><p><b>Test Loss:</b> {data.test_loss}</p></div></section>

      <div className="model-evaluation-limit"><ShieldAlert size={20}/><div><strong>Giới hạn nghiên cứu</strong><p>{data.limitations?.reason || "TFDS không cung cấp mã bệnh nhân; không thể xác minh chia tập theo bệnh nhân."} Mô hình không được xác thực lâm sàng.</p></div></div>

      <section className="model-evaluation-history"><h3>Lịch sử đánh giá</h3>{history.length ? <div className="model-evaluation-table"><table><thead><tr><th>Mã</th><th>Tập test</th><th>Accuracy</th><th>ROC-AUC</th><th>Người thực hiện</th><th>Ngày</th></tr></thead><tbody>{history.map((item) => <tr key={item.evaluation_id}><td>#{item.evaluation_id}</td><td>{item.test_samples}</td><td>{(item.accuracy*100).toFixed(2)}%</td><td>{item.roc_auc?.toFixed(6)}</td><td>Hệ thống</td><td>{item.evaluated_at ? new Date(item.evaluated_at).toLocaleString("vi-VN") : "—"}</td></tr>)}</tbody></table></div> : <p>Chưa có lịch sử đánh giá.</p>}</section>
    </div>
  );
}
