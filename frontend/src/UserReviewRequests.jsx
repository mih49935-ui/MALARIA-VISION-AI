import { useEffect, useState } from "react";
import { RefreshCw, Search, Eye, XCircle } from "lucide-react";
import {
  getReviewRequests,
  getReviewStatistics,
  getReviewRequestDetail,
  cancelReviewRequest,
} from "./services/userReviewApi.js";
import "./UserReviewRequests.css";
import { getOfficialReview } from "./services/doctorReviewApi.js";
import { getConversation } from "./services/messagingApi.js";
import ProfessionalReviewContent from "./ProfessionalReviewContent.jsx";

const statusLabels = {
  PENDING: "Chờ tiếp nhận",
  IN_REVIEW: "Đang xem xét",
  COMPLETED: "Đã hoàn thành",
  REJECTED: "Đã từ chối",
  CANCELLED: "Đã hủy",
};

const formatDate = (value) => (value ? new Date(value).toLocaleString("vi-VN") : "Chưa có");

function OfficialReview({ requestId }) {
  const [state, setState] = useState(null);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    getOfficialReview(requestId, controller.signal)
      .then((review) => { if (!controller.signal.aborted) setState({ review }); })
      .catch((error) => { if (!controller.signal.aborted) setState({ error }); });
    return () => controller.abort();
  }, [requestId, retry]);
  return <section className="user-official-review">
    <h3>Nhận xét chính thức</h3>
    {!state ? <p role="status">Đang tải nhận xét…</p>
      : state.review ? <ProfessionalReviewContent review={state.review} />
      : state.error.status === 404 ? <p>Chưa có nhận xét chính thức.</p>
      : <><p role="alert">{state.error.message}</p><button type="button"
        onClick={() => { setState(null); setRetry((n) => n + 1); }}>Thử lại</button></>}
  </section>;
}

function ConsultationEntry({ requestId, onOpen }) {
  const [allowed, setAllowed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    getConversation("user", requestId, controller.signal)
      .then(() => { if (!controller.signal.aborted) setAllowed(true); })
      .catch(() => {});
    return () => controller.abort();
  }, [requestId]);
  return allowed && <button type="button" className="user-review-consultation-link" onClick={onOpen}>
    Hỏi đáp với bác sĩ
  </button>;
}

export default function UserReviewRequests({ initialRequestId, onNavigate }) {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState({ search: "" });
  const [status, setStatus] = useState("ALL");
  const [page, setPage] = useState(1);
  const [stats, setStats] = useState({ total: 0, pending: 0, in_review: 0, completed: 0, rejected: 0, cancelled: 0 });
  const [data, setData] = useState({ total: 0, items: [], total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [detail, setDetail] = useState(null);
  const [cancel, setCancel] = useState(null);
  const [reason, setReason] = useState("");

  const load = () => {
    setLoading(true);
    setError("");
    setQuery({ search });
  };

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    Promise.all([
      getReviewRequests({ ...query, status, page, page_size: 10 }, signal),
      getReviewStatistics(signal),
    ]).then(([list, statistics]) => {
      if (signal.aborted) return;
      setData(list);
      setStats(statistics);
    }).catch((err) => {
      if (!signal.aborted) setError(err.message);
    }).finally(() => {
      if (!signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [query, status, page]);

  const changePage = (nextPage) => { setPage(nextPage); load(); };

  const submit = (event) => {
    event.preventDefault();
    setPage(1);
    load();
  };

  const openDetail = async (requestId) => {
    try {
      setDetail(await getReviewRequestDetail(requestId));
    } catch (err) {
      setError(err.message);
    }
  };

  useEffect(() => {
    if (!initialRequestId) return;
    const controller = new AbortController();
    getReviewRequestDetail(initialRequestId, controller.signal)
      .then((result) => { if (!controller.signal.aborted) setDetail(result); })
      .catch((err) => { if (!controller.signal.aborted) setError(err.message); });
    return () => controller.abort();
  }, [initialRequestId]);

  function closeDetail() {
    if (initialRequestId) onNavigate("/user/review-requests");
    else setDetail(null);
  }

  const applyCancel = async () => {
    if (!reason.trim()) {
      setError("Vui lòng nhập lý do hủy.");
      return;
    }
    try {
      await cancelReviewRequest(cancel.request_id, reason);
      setCancel(null);
      setReason("");
      load();
    } catch (err) {
      setError(err.message);
      setCancel(null);
    }
  };

  return (
    <div className="user-review-page">
      {error && <div className="user-review-error" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}

      <div className="user-review-header">
        <div><span className="page-eyebrow">AI REVIEW REQUESTS</span><h1>Yêu cầu xem xét AI</h1></div>
        <button onClick={load} disabled={loading}><RefreshCw size={16} className={loading ? "spin" : ""}/>Làm mới</button>
      </div>

      <div className="user-review-stats">
        <article><span>Tổng số yêu cầu</span><strong>{stats.total}</strong></article>
        <article className="pending"><span>Chờ tiếp nhận</span><strong>{stats.pending}</strong></article>
        <article><span>Đang xem xét</span><strong>{stats.in_review}</strong></article>
        <article className="done"><span>Đã hoàn thành</span><strong>{stats.completed}</strong></article>
        <article className="reject"><span>Đã từ chối</span><strong>{stats.rejected}</strong></article>
        <article><span>Đã hủy</span><strong>{stats.cancelled}</strong></article>
      </div>

      <form className="user-review-toolbar" onSubmit={submit}>
        <label><Search size={16}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Mã yêu cầu, tiêu đề hoặc bác sĩ"/></label>
        <select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); load(); }}>
          <option value="ALL">Tất cả trạng thái</option>
          {Object.entries(statusLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
        </select>
        <button>Tìm kiếm</button>
      </form>

      <div className="user-review-table-wrap">
        {loading ? (
          <div className="user-review-state"><RefreshCw className="spin" size={22}/>Đang tải yêu cầu...</div>
        ) : (
          <table className="user-review-table">
            <thead><tr><th>Mã yêu cầu</th><th>Bác sĩ</th><th>Mã lần phân tích</th><th>Tiêu đề</th><th>Ngày gửi</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
            <tbody>
              {data.items.length === 0 ? (
                <tr><td colSpan="7"><div className="user-review-state">Chưa có yêu cầu xem xét</div></td></tr>
              ) : data.items.map((request) => (
                <tr key={request.request_id}>
                  <td>YC-{request.request_id}</td>
                  <td><strong>{request.doctor_name}</strong></td>
                  <td>#{request.analysis_id}</td>
                  <td>{request.title}</td>
                  <td>{formatDate(request.created_at)}</td>
                  <td><span className={`review-status ${request.status.toLowerCase()}`}>{statusLabels[request.status] || request.status}</span></td>
                  <td>
                    <div className="user-review-actions">
                      <button title="Xem chi tiết" onClick={() => openDetail(request.request_id)}><Eye size={16}/></button>
                      {(request.status === "PENDING" || request.status === "IN_REVIEW") && (
                        <button title="Hủy yêu cầu" onClick={() => { setCancel(request); setReason(""); }}><XCircle size={16}/></button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div className="user-review-pagination">
        <span>{data.total} yêu cầu</span>
        <div>
          <button disabled={page <= 1} onClick={() => changePage(page - 1)}>Trước</button>
          <strong>{page}/{data.total_pages}</strong>
          <button disabled={page >= data.total_pages} onClick={() => changePage(page + 1)}>Sau</button>
        </div>
      </div>

      {detail && (
        <div className="review-modal-backdrop" onMouseDown={closeDetail}>
          <div className="review-detail-modal" onMouseDown={(event) => event.stopPropagation()}>
            <button className="review-modal-close" onClick={closeDetail}>×</button>
            <h2>Chi tiết yêu cầu YC-{detail.request_id}</h2>
            <dl>
              <div><dt>Bác sĩ</dt><dd>{detail.doctor_name}</dd></div>
              <div><dt>Chuyên khoa</dt><dd>{detail.doctor_specialization || "Chưa có"}</dd></div>
              <div><dt>Mã lần phân tích</dt><dd>#{detail.analysis_id}</dd></div>
              <div><dt>Tiêu đề</dt><dd>{detail.title}</dd></div>
              <div><dt>Nội dung</dt><dd>{detail.description || "Không có"}</dd></div>
              <div><dt>Trạng thái</dt><dd>{statusLabels[detail.status] || detail.status}</dd></div>
              <div><dt>Ngày gửi</dt><dd>{formatDate(detail.created_at)}</dd></div>
              <div><dt>Lý do hủy</dt><dd>{detail.cancellation_reason || "Không có"}</dd></div>
              <div><dt>Lý do từ chối</dt><dd>{detail.rejection_reason || "Không có"}</dd></div>
            </dl>
            {detail.share_active && ["IN_REVIEW", "COMPLETED"].includes(detail.status) && onNavigate &&
              <ConsultationEntry key={`consultation-${detail.request_id}`} requestId={detail.request_id}
                onOpen={() => onNavigate(`/user/consultations/${detail.request_id}`)} />}
            {detail.status === "COMPLETED" && <OfficialReview key={detail.request_id} requestId={detail.request_id} />}
          </div>
        </div>
      )}

      {cancel && (
        <div className="review-modal-backdrop">
          <div className="review-cancel-modal">
            <h2>Xác nhận hủy yêu cầu</h2>
            <p>Bạn có chắc muốn hủy yêu cầu YC-{cancel.request_id}?</p>
            <label>Lý do hủy<textarea value={reason} onChange={(event) => setReason(event.target.value)} maxLength={1000}/></label>
            <div><button onClick={() => setCancel(null)}>Quay lại</button><button onClick={applyCancel}>Xác nhận hủy</button></div>
          </div>
        </div>
      )}
    </div>
  );
}
