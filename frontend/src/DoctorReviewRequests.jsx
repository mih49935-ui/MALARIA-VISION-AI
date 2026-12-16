import { useEffect, useRef, useState } from "react";
import {
  decideDoctorReview, formatReviewDate, getDoctorReviews, getDoctorReviewStatistics, reviewStatuses,
} from "./services/doctorReviewApi.js";
import "./DoctorReviewRequests.css";

const pageSize = 10;
const summaryStatuses = ["PENDING", "IN_REVIEW", "COMPLETED", "REJECTED"];

function DecisionDialog({ decision, busy, onClose, onConfirm }) {
  const dialog = useRef(null);
  const [reason, setReason] = useState("");
  const [invalid, setInvalid] = useState(false);
  const rejecting = decision.action === "reject";
  useEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);
  return (
    <dialog ref={dialog} className="doctor-review-dialog" aria-labelledby="review-decision-title"
      onCancel={(event) => { event.preventDefault(); if (!busy) onClose(); }}>
      <form noValidate onSubmit={(event) => {
        event.preventDefault();
        if (rejecting && !reason.trim()) {
          setInvalid(true);
          return;
        }
        onConfirm(reason.trim());
      }}>
        <h2 id="review-decision-title">{rejecting ? "Từ chối" : "Tiếp nhận"} yêu cầu #{decision.id}?</h2>
        <p>Người gửi sẽ nhận thông báo về quyết định của bạn.</p>
        {rejecting && (
          <label>
            Lý do từ chối
            <textarea value={reason} maxLength={1000} rows={4} required disabled={busy}
              aria-invalid={invalid} aria-describedby={invalid ? "review-reason-error" : undefined}
              onChange={(event) => { setReason(event.target.value); setInvalid(false); }} />
          </label>
        )}
        {invalid && <p role="alert" id="review-reason-error">Vui lòng nhập lý do từ chối.</p>}
        <div className="doctor-review-actions">
          <button type="button" disabled={busy} onClick={onClose}>Quay lại</button>
          <button type="submit" className={rejecting ? "doctor-review-danger" : "doctor-review-primary"} disabled={busy}>
            {busy ? "Đang xử lý…" : rejecting ? "Xác nhận từ chối" : "Xác nhận tiếp nhận"}
          </button>
        </div>
      </form>
    </dialog>
  );
}

export default function DoctorReviewRequests({ onNavigate }) {
  const [search, setSearch] = useState("");
  const [filters, setFilters] = useState({ q: "", status: "ALL", page: 1 });
  const [data, setData] = useState(null);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");
  const [reload, setReload] = useState(0);
  const [decision, setDecision] = useState(null);
  const [busy, setBusy] = useState(false);
  const mutation = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    let reading = false;
    async function load() {
      if (reading || controller.signal.aborted) return;
      reading = true;
      try {
        const [list, totals] = await Promise.all([
          getDoctorReviews({ ...filters, page_size: pageSize }, controller.signal),
          getDoctorReviewStatistics(controller.signal),
        ]);
        if (controller.signal.aborted) return;
        if (filters.page > Math.max(1, list.total_pages)) {
          setFilters((current) => ({ ...current, page: Math.max(1, list.total_pages) }));
          return;
        }
        setData(list);
        setStats(totals);
        setError(null);
      } catch (err) {
        if (!controller.signal.aborted) {
          setData(null);
          setStats(null);
          setError(err);
          if (err.status === 403) setDecision(null);
        }
      } finally {
        reading = false;
      }
    }
    load();
    const timer = window.setInterval(load, 5000);
    return () => { controller.abort(); window.clearInterval(timer); };
  }, [filters, reload]);

  useEffect(() => () => mutation.current?.abort(), []);

  function updateFilters(update) {
    setData(null);
    setError(null);
    setFilters((current) => ({ ...current, ...update }));
  }

  async function confirm(reason) {
    if (mutation.current || !decision) return;
    const controller = new AbortController();
    mutation.current = controller;
    setBusy(true);
    setMessage("");
    try {
      await decideDoctorReview(decision.id, decision.action, reason, controller.signal);
      if (!controller.signal.aborted) {
        setMessage(decision.action === "accept" ? "Đã tiếp nhận yêu cầu." : "Đã từ chối yêu cầu.");
      }
    } catch (err) {
      if (!controller.signal.aborted) setMessage(err.message);
    } finally {
      mutation.current = null;
      if (!controller.signal.aborted) {
        setBusy(false);
        setDecision(null);
        setData(null);
        setReload((value) => value + 1);
      }
    }
  }

  return (
    <section className="doctor-review-page" aria-labelledby="doctor-review-title">
      <header className="doctor-review-heading">
        <h1 id="doctor-review-title">Yêu cầu xem xét AI</h1>
        <button type="button" onClick={() => { setData(null); setError(null); setReload((value) => value + 1); }}>Làm mới</button>
      </header>
      {message && <p className="doctor-review-message" role="status">{message}</p>}
      {error?.status !== 403 && (
        <>
          <dl className="doctor-review-summary">
            {summaryStatuses.map((status) => (
              <div key={status}><dt>{reviewStatuses[status]}</dt><dd>{stats?.[status.toLowerCase()] ?? "—"}</dd></div>
            ))}
          </dl>
          <form className="doctor-review-filters" onSubmit={(event) => {
            event.preventDefault();
            updateFilters({ q: search.trim(), page: 1 });
          }}>
            <label>Tìm theo mã hoặc tiêu đề<input type="search" value={search} maxLength={250}
              onChange={(event) => setSearch(event.target.value)} /></label>
            <label>Trạng thái<select value={filters.status} onChange={(event) => updateFilters({ status: event.target.value, page: 1 })}>
              <option value="ALL">Tất cả trạng thái</option>
              {Object.entries(reviewStatuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select></label>
            <button type="submit" className="doctor-review-primary">Tìm kiếm</button>
          </form>
        </>
      )}
      {error ? <p className="doctor-review-error" role="alert">{error.message}</p>
        : !data ? <p className="doctor-review-state" role="status">Đang tải yêu cầu…</p>
        : data.items.length === 0 ? <p className="doctor-review-state">Không có yêu cầu phù hợp.</p>
        : <>
          <div className="doctor-review-table-wrap" tabIndex={0} role="region" aria-label="Danh sách yêu cầu xem xét">
            <table>
              <thead><tr>
                <th scope="col">Mã yêu cầu</th><th scope="col">Tiêu đề</th><th scope="col">Người gửi</th>
                <th scope="col">Ngày gửi</th><th scope="col">Trạng thái</th><th scope="col">Thao tác</th>
              </tr></thead>
              <tbody>{data.items.map((item) => (
                <tr key={item.request_id}>
                  <td>#{item.request_id}</td><td>{item.title || "—"}</td>
                  <td>{item.user_id == null ? "—" : `User #${item.user_id}`}</td>
                  <td>{formatReviewDate(item.created_at)}</td>
                  <td><span className="doctor-review-status" data-status={item.status}>{reviewStatuses[item.status] || item.status}</span></td>
                  <td><div className="doctor-review-actions">
                    <button type="button" onClick={() => onNavigate(`/doctor/reviews/${item.request_id}`)}>Chi tiết</button>
                    {item.status === "PENDING" && item.share_id != null && <>
                      <button type="button" className="doctor-review-primary" disabled={busy}
                        onClick={() => setDecision({ id: item.request_id, action: "accept" })}>Tiếp nhận</button>
                      <button type="button" disabled={busy}
                        onClick={() => setDecision({ id: item.request_id, action: "reject" })}>Từ chối</button>
                    </>}
                  </div></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          <nav className="doctor-review-pagination" aria-label="Phân trang yêu cầu">
            <span>{data.total} yêu cầu · Trang {data.page}/{data.total_pages}</span>
            <div className="doctor-review-actions">
              <button type="button" disabled={data.page <= 1} onClick={() => updateFilters({ page: data.page - 1 })}>Trang trước</button>
              <button type="button" disabled={data.page >= data.total_pages} onClick={() => updateFilters({ page: data.page + 1 })}>Trang sau</button>
            </div>
          </nav>
        </>}
      {decision && <DecisionDialog decision={decision} busy={busy} onClose={() => setDecision(null)} onConfirm={confirm} />}
    </section>
  );
}
