import { useEffect, useState } from "react";
import { AlertTriangle, RefreshCw, Send, X } from "lucide-react";
import { getEligibleDoctors, createReviewRequest } from "./services/userReviewApi.js";
import { getHistoryDetail } from "./services/historyApi.js";
import "./ReviewRequestForm.css";

export default function ReviewRequestForm({ analysisId, initialDoctorId = null, onClose, onCreated }) {
  const [doctors, setDoctors] = useState([]);
  const [analysis, setAnalysis] = useState(null);
  const [doctorId, setDoctorId] = useState(initialDoctorId ? String(initialDoctorId) : "");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [additionalNote, setAdditionalNote] = useState("");
  const [consent, setConsent] = useState(false);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setError("");
      try {
        const [doctorData, analysisData] = await Promise.all([
          getEligibleDoctors({ page: 1, page_size: 100 }),
          getHistoryDetail(analysisId),
        ]);
        if (cancelled) return;
        setDoctors(doctorData.items || []);
        setAnalysis(analysisData);
        setTitle(`Yêu cầu xem xét kết quả phân tích #${analysisId}`);
      } catch (err) {
        if (!cancelled) setError(err.message);
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
  }, [analysisId]);

  const submit = async (event) => {
    event.preventDefault();
    if (!doctorId) { setError("Vui lòng chọn bác sĩ đủ điều kiện."); return; }
    if (!consent) { setError("Vui lòng xác nhận đồng ý chia sẻ dữ liệu cần thiết."); return; }
    setSubmitting(true);
    setError("");
    try {
      const result = await createReviewRequest({
        analysis_id: Number(analysisId),
        doctor_id: Number(doctorId),
        title,
        description,
        additional_note: additionalNote,
        consent_shared: consent,
      });
      onCreated?.(result);
      onClose?.();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return <div className="review-modal-backdrop" onMouseDown={onClose}><div className="review-modal" onMouseDown={(event) => event.stopPropagation()}>
    <button type="button" className="review-modal-close" onClick={onClose}><X size={20}/></button>
    <h2>Yêu cầu bác sĩ xem xét kết quả AI</h2>
    {loading ? <div className="review-form-loading"><RefreshCw className="spin" size={22}/>Đang tải dữ liệu...</div> : <form onSubmit={submit}>
      {error && <div className="review-form-error" role="alert">{error}</div>}
      {analysis && <section className="review-analysis-summary">
        <dl>
          <div><dt>Mã lần phân tích</dt><dd>#{analysis.analysis_id}</dd></div>
          <div><dt>Kết quả AI</dt><dd>{analysis.prediction}</dd></div>
          <div><dt>Độ tin cậy của mô hình</dt><dd>{analysis.confidence != null ? `${(analysis.confidence * 100).toFixed(2)}%` : "Chưa có"}</dd></div>
          <div><dt>Mô hình</dt><dd>{analysis.model_name || "MobileNetV2"}</dd></div>
          <div><dt>Thời gian</dt><dd>{analysis.created_at ? new Date(analysis.created_at).toLocaleString("vi-VN") : "Chưa có"}</dd></div>
        </dl>
      </section>}
      <div className="review-warning"><AlertTriangle size={18}/><span>Kết quả AI chỉ hỗ trợ nghiên cứu và tham khảo, không thay thế chẩn đoán y khoa.</span></div>
      <label>Bác sĩ được lựa chọn<select value={doctorId} onChange={(event) => setDoctorId(event.target.value)} required><option value="">Chọn bác sĩ đủ điều kiện</option>{doctors.map((doctor) => <option key={doctor.doctor_id} value={doctor.doctor_id}>{doctor.full_name} — {doctor.specialization}{doctor.workplace ? ` — ${doctor.workplace}` : ""}</option>)}</select></label>
      <label>Tiêu đề yêu cầu<input value={title} onChange={(event) => setTitle(event.target.value)} maxLength={250} required/></label>
      <label>Nội dung yêu cầu<textarea value={description} onChange={(event) => setDescription(event.target.value)} maxLength={5000} placeholder="Mô tả ngắn gọn lý do cần xem xét"/></label>
      <label>Ghi chú bổ sung<textarea value={additionalNote} onChange={(event) => setAdditionalNote(event.target.value)} maxLength={2000}/></label>
      <label className="review-consent"><input type="checkbox" checked={consent} onChange={(event) => setConsent(event.target.checked)} /><span>Tôi đồng ý chia sẻ kết quả phân tích và thông tin cần thiết với bác sĩ được lựa chọn.</span></label>
      {doctors.length === 0 && <div className="review-form-empty">Hiện chưa có bác sĩ đủ điều kiện tiếp nhận yêu cầu.</div>}
      <div className="review-modal-actions"><button type="button" onClick={onClose}><X size={16}/>Hủy</button><button type="submit" disabled={submitting || doctors.length === 0}>{submitting ? <RefreshCw className="spin" size={16}/> : <Send size={16}/>}Gửi yêu cầu</button></div>
    </form>}
  </div></div>;
}
