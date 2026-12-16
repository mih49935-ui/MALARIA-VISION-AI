import { useEffect, useState } from "react";
import { formatReviewDate, getDoctorReview, getDoctorReviewImage, reviewStatuses } from "./services/doctorReviewApi.js";
import "./DoctorReviewDetail.css";
import AnalysisAssessment from "./components/AnalysisAssessment.jsx";
import ProfessionalReviewEditor from "./ProfessionalReviewEditor.jsx";

function ReviewImage({ id, kind, label }) {
  const [source, setSource] = useState("");
  const [unavailable, setUnavailable] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    let objectUrl;
    getDoctorReviewImage(id, kind, controller.signal)
      .then((blob) => {
        if (controller.signal.aborted) return;
        objectUrl = URL.createObjectURL(blob);
        setSource(objectUrl);
      })
      .catch(() => { if (!controller.signal.aborted) setUnavailable(true); });
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [id, kind]);
  return (
    <figure>
      {source ? <img src={source} alt={label} />
        : <p role="status">{unavailable ? "Ảnh hiện không khả dụng." : "Đang tải ảnh…"}</p>}
      <figcaption>{label}</figcaption>
    </figure>
  );
}

function confidence(value) {
  return typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("vi-VN", { style: "percent", maximumFractionDigits: 1 }).format(value)
    : "—";
}

export default function DoctorReviewDetail({ requestId, onNavigate, professional = false }) {
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState(null);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let request;
    let expiry;
    async function load() {
      if (document.hidden || request) return;
      const controller = new AbortController();
      request = controller;
      try {
        const result = await getDoctorReview(requestId, controller.signal);
        if (controller.signal.aborted) return;
        const remaining = result.share_expires_at ? Date.parse(result.share_expires_at) - Date.now() : Infinity;
        window.clearTimeout(expiry);
        setError(null);
        if (result.share_active && remaining <= 0) {
          setDetail(null);
          return;
        }
        setDetail(result);
        if (result.share_active && remaining < 2_147_483_647) {
          expiry = window.setTimeout(() => { setDetail(null); load(); }, remaining);
        }
      } catch (err) {
        if (!controller.signal.aborted) {
          setDetail(null);
          setError(err);
        }
      } finally {
        if (request === controller) request = null;
      }
    }
    function visibilityChanged() {
      if (document.hidden) {
        request?.abort();
        request = null;
        window.clearTimeout(expiry);
        setDetail(null);
      } else {
        load();
      }
    }
    load();
    const timer = window.setInterval(load, 5000);
    document.addEventListener("visibilitychange", visibilityChanged);
    return () => {
      request?.abort();
      window.clearInterval(timer);
      window.clearTimeout(expiry);
      document.removeEventListener("visibilitychange", visibilityChanged);
    };
  }, [requestId, reload]);

  const result = detail?.share_active ? detail.analysis_result : null;
  const supportsProfessional = detail?.share_active && ["IN_REVIEW", "COMPLETED"].includes(detail.status);
  function refresh() {
    setDetail(null);
    setError(null);
    setReload((value) => value + 1);
  }
  return (
    <section className="doctor-review-detail" aria-labelledby="doctor-review-detail-title">
      <header>
        <button type="button" onClick={() => onNavigate(professional ? "/doctor/responses" : "/doctor/reviews")}>Về danh sách</button>
        <h1 id="doctor-review-detail-title">Yêu cầu #{requestId}</h1>
        <button type="button" onClick={refresh}>Làm mới</button>
      </header>
      {error ? <p role="alert" className="doctor-detail-error">{error.message}</p>
        : !detail ? <p role="status">Đang tải chi tiết yêu cầu…</p>
        : <>
          <section className="doctor-review-detail-panel">
            <h2>Thông tin yêu cầu</h2>
            <dl>
              <div><dt>Ngày gửi</dt><dd>{formatReviewDate(detail.created_at)}</dd></div>
              <div><dt>Trạng thái</dt><dd>{reviewStatuses[detail.status] || detail.status}</dd></div>
              <div><dt>Quyền chia sẻ</dt><dd>{detail.share_active ? "Còn hiệu lực" : "Đã thu hồi hoặc hết hiệu lực"}</dd></div>
              {detail.share_active && <>
                <div><dt>Người gửi</dt><dd>{detail.user_id == null ? "—" : `User #${detail.user_id}`}</dd></div>
                <div><dt>Tiêu đề</dt><dd>{detail.title || "—"}</dd></div>
                <div><dt>Nội dung</dt><dd>{detail.description || "—"}</dd></div>
                {detail.rejection_reason && <div><dt>Lý do từ chối</dt><dd>{detail.rejection_reason}</dd></div>}
              </>}
            </dl>
          </section>
          {detail.share_active && (
            <section className="doctor-review-detail-panel">
              <h2>Kết quả AI được chia sẻ</h2>
              {result ? <dl>
                <div><dt>Phân loại AI</dt><dd>{result.prediction ?? "—"}</dd></div>
                <div><dt>Độ tin cậy của mô hình</dt><dd>{confidence(result.confidence)}</dd></div>
                <div><dt>Mô hình</dt><dd>{result.model_name ?? "—"}</dd></div>
                <div><dt>Ngày phân tích</dt><dd>{formatReviewDate(result.analyzed_at)}</dd></div>
              </dl> : <p>Chưa có kết quả AI khả dụng.</p>}
              {result && <AnalysisAssessment assessment={result.assessment} />}
              {(detail.image_available || detail.gradcam_available) && <div className="doctor-review-media">
                {detail.image_available && <ReviewImage id={requestId} kind="original" label="Ảnh tế bào máu" />}
                {detail.gradcam_available && <ReviewImage id={requestId} kind="gradcam" label="Ảnh Grad-CAM" />}
              </div>}
              {!detail.image_available && <p>Ảnh tế bào máu hiện không khả dụng.</p>}
              {!detail.gradcam_available && <p>Chưa có ảnh Grad-CAM khả dụng.</p>}
              {detail.gradcam_available && <p>Bản đồ nhiệt Grad-CAM chỉ thể hiện vùng ảnh ảnh hưởng đến dự đoán của mô hình.</p>}
            </section>
          )}
          {supportsProfessional && <button type="button" onClick={() => onNavigate(`/doctor/consultations/${requestId}`)}>
            Trao đổi với người dùng
          </button>}
          {supportsProfessional && (professional
            ? <ProfessionalReviewEditor id={requestId} status={detail.status} onComplete={refresh} />
            : <button type="button" onClick={() => onNavigate(`/doctor/responses/${requestId}`)}>Mở nhận xét chuyên môn</button>)}
          {professional && !supportsProfessional && (
            <p role="status">Nhận xét chỉ khả dụng cho yêu cầu đã tiếp nhận hoặc hoàn thành và còn quyền chia sẻ.</p>
          )}
        </>}
      <p className="doctor-review-disclaimer">Kết quả AI chỉ hỗ trợ nghiên cứu và tham khảo, không thay thế chẩn đoán y khoa.</p>
    </section>
  );
}
