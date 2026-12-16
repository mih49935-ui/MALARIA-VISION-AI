import { useEffect, useState } from "react";
import { formatReviewDate, getProfessionalReviewList, getProfessionalReviewStats } from "./services/doctorReviewApi.js";
import "./DoctorProfessionalReviews.css";

const pageSize = 10;

export default function DoctorProfessionalReviews({ onNavigate }) {
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState({ mode: "eligible", q: "", status: "", page: 1 });
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState(null);

  function filter(change) {
    setResult(null);
    setFilters((current) => ({ ...current, ...change }));
  }

  useEffect(() => {
    const controller = new AbortController();
    const { mode, q, status, page } = filters;
    const params = { q, page, page_size: pageSize, ...(mode === "history" && status ? { status } : {}) };
    Promise.all([getProfessionalReviewList(mode, params, controller.signal), getProfessionalReviewStats(controller.signal)])
      .then(([data, stats]) => { if (!controller.signal.aborted) setResult({ data, stats }); })
      .catch((error) => { if (!controller.signal.aborted) setResult({ error: error.message }); });
    return () => controller.abort();
  }, [filters, revision]);

  const history = filters.mode === "history";
  const pages = Math.max(1, Math.ceil((result?.data?.total || 0) / pageSize));
  return (
    <section className="professional-review-page role-foundation-page">
      <div className="page-header"><h1>Nhận xét chuyên môn</h1></div>
      {result?.stats && <dl className="professional-review-stats">
        <div><dt>Bản nháp</dt><dd>{result.stats.drafts}</dd></div>
        <div><dt>Nhận xét đã hoàn thành</dt><dd>{result.stats.sent}</dd></div>
      </dl>}
      <div className="professional-review-toolbar" aria-label="Danh sách nhận xét">
        <button type="button" aria-pressed={!history} onClick={() => filter({ mode: "eligible", page: 1 })}>Yêu cầu đã tiếp nhận</button>
        <button type="button" aria-pressed={history} onClick={() => filter({ mode: "history", page: 1 })}>Lịch sử nhận xét</button>
      </div>
      <form className="professional-review-toolbar" onSubmit={(event) => { event.preventDefault(); filter({ q: query.trim(), page: 1 }); }}>
        <label>Tìm theo mã hoặc tiêu đề
          <input type="search" value={query} maxLength={150} onChange={(event) => setQuery(event.target.value)} />
        </label>
        {history && <label>Trạng thái nhận xét
          <select value={filters.status} onChange={(event) => filter({ status: event.target.value, page: 1 })}>
            <option value="">Tất cả</option><option value="DRAFT">Bản nháp</option><option value="SENT">Đã gửi</option>
          </select>
        </label>}
        <button type="submit">Tìm kiếm</button>
      </form>
      {!result ? <p role="status">Đang tải danh sách nhận xét…</p> : result.error ? (
        <div><p role="alert">{result.error}</p><button type="button" onClick={() => { setResult(null); setRevision((n) => n + 1); }}>Thử lại</button></div>
      ) : !result.data.items.length ? (
        <div>
          <p>Không có yêu cầu hoặc nhận xét phù hợp.</p>
          {filters.page > 1 && <button type="button" onClick={() => filter({ page: 1 })}>Về trang đầu</button>}
        </div>
      ) : (
        <>
          <div className="professional-review-table" tabIndex={0} aria-label="Bảng nhận xét chuyên môn">
            <table>
              <thead><tr><th scope="col">Mã yêu cầu</th><th scope="col">Tiêu đề</th><th scope="col">Trạng thái</th><th scope="col">Thời gian</th><th scope="col">Thao tác</th></tr></thead>
              <tbody>{result.data.items.map((item) => (
                <tr key={item.request_id}>
                  <td>#{item.request_id}</td><td>{item.title}</td>
                  <td>{item.response_status === "SENT" ? "Đã gửi" : history ? "Bản nháp" : "Đang xem xét"}</td>
                  <td>{formatReviewDate(item.sent_at || item.updated_at || item.accepted_at || item.created_at)}</td>
                  <td><button type="button" onClick={() => onNavigate(`/doctor/responses/${item.request_id}`)}>Mở yêu cầu #{item.request_id}</button></td>
                </tr>
              ))}</tbody>
            </table>
          </div>
          <nav className="professional-review-toolbar" aria-label="Phân trang nhận xét">
            <button type="button" disabled={filters.page <= 1} onClick={() => filter({ page: filters.page - 1 })}>Trang trước</button>
            <span>Trang {filters.page}/{pages} · {result.data.total} mục</span>
            <button type="button" disabled={filters.page >= pages} onClick={() => filter({ page: filters.page + 1 })}>Trang sau</button>
          </nav>
        </>
      )}
    </section>
  );
}
