import { useEffect, useRef, useState } from "react";
import ProfessionalReviewContent from "./ProfessionalReviewContent.jsx";
import { reviewResults } from "./services/doctorReviewApi.js";
import { getProfessionalReviewList, saveProfessionalDraft, submitProfessionalReview } from "./services/doctorReviewApi.js";
import "./DoctorProfessionalReviews.css";

const fields = [
  ["image_quality", "Chất lượng hình ảnh", 2000],
  ["ai_assessment", "Đánh giá kết quả AI", 4000],
  ["comments", "Nội dung nhận xét chuyên môn", 4000],
  ["recommendation", "Khuyến nghị kiểm tra bổ sung", 4000],
];
const emptyForm = { image_quality: "", ai_assessment: "", comments: "", recommendation: "", review_result: "UNCERTAIN" };

export default function ProfessionalReviewEditor({ id, status, onComplete }) {
  const [record, setRecord] = useState(undefined);
  const [form, setForm] = useState(emptyForm);
  const [dirty, setDirty] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [reload, setReload] = useState(0);
  const dialog = useRef(null);
  const writing = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    getProfessionalReviewList("history", { request_id: id, page_size: 1 }, controller.signal)
      .then(({ items }) => {
        if (controller.signal.aborted) return;
        const item = items[0] || null;
        setRecord(item);
        if (item) setForm(Object.fromEntries(Object.keys(emptyForm).map((key) => [key, item[key] ?? emptyForm[key]])));
      })
      .catch((err) => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [id, reload]);

  const writable = status === "IN_REVIEW" && record?.response_status !== "SENT";
  const ready = Boolean(record && !dirty && form.image_quality.trim() && form.ai_assessment.trim());
  function change(key, value) {
    setForm((previous) => ({ ...previous, [key]: value }));
    setDirty(true);
    setMessage("");
  }

  async function write(action) {
    if (writing.current || !writable || (action === "send" && !ready)) return;
    writing.current = true;
    setBusy(true);
    setMessage("");
    setError("");
    try {
      if (action === "send") {
        await submitProfessionalReview(id);
        dialog.current?.close();
        onComplete();
      } else {
        const payload = Object.fromEntries(Object.entries(form).map(([key, value]) => [key, value.trim() || null]));
        if (!payload.comments) throw new Error("Vui lòng nhập nhận xét chuyên môn.");
        setRecord(await saveProfessionalDraft(id, payload, Boolean(record)));
        setDirty(false);
        setMessage("Đã lưu bản nháp.");
      }
    } catch (err) {
      dialog.current?.close();
      setError(err.message);
    } finally {
      writing.current = false;
      setBusy(false);
    }
  }

  return (
    <section className="doctor-review-detail-panel professional-review-editor">
      <h2>Nhận xét chuyên môn</h2>
      {error && <p role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
      {record === undefined ? (
        error ? <button type="button" onClick={() => { setError(""); setReload((n) => n + 1); }}>Thử tải lại nhận xét</button>
          : <p role="status">Đang tải nhận xét…</p>
      ) : record?.response_status === "SENT" ? (
        <><p>Đã gửi nhận xét chính thức.</p><ProfessionalReviewContent review={record} /></>
      ) : writable ? (
        <>
          <form onSubmit={(event) => { event.preventDefault(); write("save"); }}>
            <fieldset disabled={busy}>
              <label>Mức độ phù hợp
                <select value={form.review_result} onChange={(e) => change("review_result", e.target.value)}>
                  {Object.entries(reviewResults).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                </select>
              </label>
              {fields.map(([key, label, max]) => (
                <label key={key}>{label}
                  <textarea value={form[key]} rows={3} maxLength={max} required={key === "comments"}
                    onChange={(e) => change(key, e.target.value)} />
                </label>
              ))}
            </fieldset>
            <div className="professional-review-toolbar">
              <button type="submit" disabled={busy}>{record ? "Cập nhật bản nháp" : "Lưu bản nháp"}</button>
              <button type="button" disabled={busy || !ready} onClick={() => dialog.current?.showModal()}>Gửi nhận xét chính thức</button>
            </div>
            {!ready && <p>Lưu bản nháp với chất lượng hình ảnh và đánh giá kết quả AI trước khi gửi.</p>}
          </form>
          <dialog ref={dialog} className="professional-review-confirm" aria-labelledby="professional-confirm-title"
            onCancel={(event) => { if (busy) event.preventDefault(); }}>
            <h2 id="professional-confirm-title">Gửi nhận xét chính thức?</h2>
            <p>Người dùng sẽ nhận thông báo. Yêu cầu được hoàn thành và nhận xét đã gửi không thể chỉnh sửa.</p>
            <div className="professional-review-toolbar">
              <button type="button" disabled={busy} onClick={() => dialog.current?.close()}>Quay lại</button>
              <button type="button" disabled={busy} onClick={() => write("send")}>Xác nhận gửi</button>
            </div>
          </dialog>
        </>
      ) : <p>Chưa có nhận xét chính thức cho yêu cầu này.</p>}
    </section>
  );
}
