import { useCallback, useState } from "react";
import { Eye, RefreshCw, Search, ShieldCheck, UserX, RotateCcw } from "lucide-react";
import {
  getAdminDoctors,
  getAdminDoctorStatistics,
  getAdminDoctorDetail,
  verifyAdminDoctor,
  rejectAdminDoctor,
  revokeAdminDoctor,
} from "./services/adminDoctorApi.js";
import { DEMO_APPROVED_LABEL } from "./doctorVerification.js";
import { useNotifications } from "./useNotifications.js";
import { useAdminData } from "./useAdminData.js";
import "./AdminDoctors.css";

const statusLabels = {
  PENDING: "Chờ xác minh",
  VERIFIED: "Đã phê duyệt",
  REJECTED: "Bị từ chối",
  REVOKED: "Đã thu hồi",
};

const doctorStatusLabel = (doctor) => doctor.is_demo && doctor.verification_status === "VERIFIED"
  ? DEMO_APPROVED_LABEL : doctor.verification_status === "VERIFIED" ? "Đã xác minh"
    : statusLabels[doctor.verification_status] || doctor.verification_status;

const formatDate = (value) => value ? new Date(value).toLocaleString("vi-VN") : "Chưa có";

const EMPTY_PAGE = { items: [], total: 0 };

export default function AdminDoctors() {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState("ALL");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [detail, setDetail] = useState(null);
  const [confirm, setConfirm] = useState(null);

  const notifications = useNotifications();
  const [mutating, setMutating] = useState(false);
  const fetchPage = useCallback((signal) => Promise.all([
    getAdminDoctors({ search: query, status, page, page_size: pageSize }, { signal }),
    getAdminDoctorStatistics({ signal }),
  ]), [query, status, page, pageSize]);
  const { data: result, loading, error: loadError, reload: load } = useAdminData(fetchPage);
  const [data, statistics] = result ?? [EMPTY_PAGE, {}];

  const submitSearch = (event) => {
    event.preventDefault();
    setError("");
    if (page === 1 && search.trim() === query) load();
    setQuery(search.trim());
    setPage(1);
  };

  const openDetail = async (doctorId) => {
    try {
      setDetail(await getAdminDoctorDetail(doctorId));
    } catch (err) {
      setError(err.message);
    }
  };

  const applyDecision = async () => {
    if (!confirm || mutating) return;
    const note = String(confirm.note || "").trim();
    if ((confirm.action === "reject" || confirm.action === "revoke") && !note) {
      setError("Vui lòng nhập lý do trước khi xác nhận.");
      return;
    }
    setError("");
    setMutating(true);
    try {
      const approved = confirm.action === "verify" ? await verifyAdminDoctor(confirm.doctor_id, { ...confirm, note }) : null;
      if (confirm.action === "reject") await rejectAdminDoctor(confirm.doctor_id, note);
      if (confirm.action === "revoke") await revokeAdminDoctor(confirm.doctor_id, note);
      setConfirm(null);
      setMessage(confirm.action === "verify" ? (approved?.is_demo ? DEMO_APPROVED_LABEL : "Đã phê duyệt hồ sơ bác sĩ.") : confirm.action === "reject" ? "Đã từ chối hồ sơ bác sĩ." : "Đã thu hồi xác minh bác sĩ.");
      setPage(1);
      load();
      notifications?.refresh();
    } catch (err) {
      setError(err.message);
      setConfirm(null);
    } finally {
      setMutating(false);
    }
  };

  return (
    <div className="admin-doctors-page">
      {message && <div className="admin-doctors-message" role="status"><span>{message}</span><button onClick={() => setMessage("")}>×</button></div>}
      {loadError && <div className="admin-doctors-error" role="alert">
        <span>{loadError}</span><button onClick={load}>Thử lại</button>
      </div>}
      {error && <div className="admin-doctors-error" role="alert"><span>{error}</span><button onClick={() => setError("")}>×</button></div>}

      <div className="admin-doctors-header">
        <div><span className="page-eyebrow">DOCTOR VERIFICATION</span><h1>Quản lý và xét duyệt bác sĩ</h1></div>
        <button type="button" className="admin-doctors-refresh" onClick={load} disabled={loading}><RefreshCw size={16} className={loading ? "spin" : ""}/>Làm mới</button>
      </div>

      <div className="admin-doctors-stats">
        <article><span>Tổng số bác sĩ</span><strong>{statistics.total ?? "—"}</strong></article>
        <article className="pending"><span>Chờ xác minh</span><strong>{statistics.pending ?? "—"}</strong></article>
        <article className="verified"><span>Đã duyệt (gồm mô phỏng)</span><strong>{statistics.verified ?? "—"}</strong></article>
        <article className="rejected"><span>Bị từ chối</span><strong>{statistics.rejected ?? "—"}</strong></article>
        <article className="revoked"><span>Đã thu hồi</span><strong>{statistics.revoked ?? "—"}</strong></article>
      </div>

      <div className="admin-doctors-toolbar">
        <form className="admin-doctors-search" onSubmit={submitSearch}><Search size={17}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Họ tên, email, chuyên khoa hoặc nơi làm việc"/><button>Tìm kiếm</button></form>
        <label>Trạng thái<select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}><option value="ALL">Tất cả</option>{Object.entries(statusLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
        <label>Số dòng<select value={pageSize} onChange={(event) => { setPageSize(Number(event.target.value)); setPage(1); }}><option value="10">10</option><option value="20">20</option><option value="50">50</option></select></label>
      </div>

      <div className="admin-doctors-table-wrap">
        {loading ? <div className="admin-doctors-state" role="status"><RefreshCw className="spin" size={22}/>Đang tải hồ sơ bác sĩ...</div> : (
          loadError ? null : data.items.length === 0 ? <div className="admin-doctors-state">Không có hồ sơ bác sĩ phù hợp</div> : <table className="admin-doctors-table">
            <thead><tr><th>Mã bác sĩ</th><th>Họ và tên</th><th>Email</th><th>Chuyên khoa</th><th>Trình độ</th><th>Nơi làm việc</th><th>Kinh nghiệm</th><th>Loại tài khoản</th><th>Trạng thái</th><th>Ngày gửi</th><th>Thao tác</th></tr></thead>
            <tbody>{data.items.map((item) => (
              <tr key={item.doctor_id}>
                <td>BS-{item.doctor_id}</td><td><strong>{item.full_name}</strong></td><td>{item.email}</td><td>{item.specialization || "Chưa cập nhật"}</td><td>{item.qualification || "Chưa cập nhật"}</td><td>{item.workplace || "Chưa cập nhật"}</td><td>{item.years_of_experience ?? 0} năm</td>
                <td><span className={`doctor-account-type ${item.is_demo ? "demo" : "real"}`}>{item.is_demo ? "Demo mô phỏng" : "Hồ sơ chuyên môn"}</span></td>
                <td><span className={`doctor-verification-status ${String(item.verification_status).toLowerCase()}`}>{doctorStatusLabel(item)}</span>{(!item.account_active || !item.is_active) && <small> · Đã khóa</small>}</td><td>{formatDate(item.created_at)}</td>
                <td><div className="admin-doctor-actions"><button title="Xem chi tiết" onClick={() => openDetail(item.doctor_id)}><Eye size={16}/></button>{item.verification_status === "PENDING" && <><button className="approve" title="Xem hồ sơ để phê duyệt" onClick={() => openDetail(item.doctor_id)}><ShieldCheck size={16}/></button><button className="reject" title="Từ chối" onClick={() => setConfirm({ action: "reject", doctor_id: item.doctor_id, name: item.full_name, note: "" })}><UserX size={16}/></button></>}{item.verification_status === "VERIFIED" && <button className="revoke" title="Thu hồi xác minh" onClick={() => setConfirm({ action: "revoke", doctor_id: item.doctor_id, name: item.full_name, note: "" })}><RotateCcw size={16}/></button>}</div></td>
              </tr>
            ))}</tbody>
          </table>
        )}
      </div>

      <div className="admin-doctors-pagination"><span>{data.total} hồ sơ</span>{data.total_pages > 0 && data.total > 0 && <div><button disabled={page <= 1} onClick={() => setPage(page - 1)}>Trước</button><strong>{page}/{data.total_pages}</strong><button disabled={page >= data.total_pages} onClick={() => setPage(page + 1)}>Sau</button></div>}</div>

      {detail && <div className="admin-modal-backdrop" onMouseDown={() => setDetail(null)}><div className="admin-doctor-modal" onMouseDown={(event) => event.stopPropagation()}><button className="admin-modal-close" onClick={() => setDetail(null)}>×</button><h2>Chi tiết hồ sơ chuyên môn</h2><div className="admin-doctor-profile-summary"><strong>{detail.full_name}</strong><span className={`doctor-verification-status ${String(detail.verification_status).toLowerCase()}`}>{doctorStatusLabel(detail)}</span></div><dl><div><dt>Mã bác sĩ</dt><dd>BS-{detail.doctor_id}</dd></div><div><dt>Email</dt><dd>{detail.email}</dd></div><div><dt>Loại tài khoản</dt><dd>{detail.is_demo ? "Demo mô phỏng - không phải xác minh bằng cấp thật" : "Hồ sơ chuyên môn"}</dd></div><div><dt>Chuyên khoa</dt><dd>{detail.specialization || "Chưa cập nhật"}</dd></div><div><dt>Trình độ chuyên môn</dt><dd>{detail.qualification || "Chưa cập nhật"}</dd></div><div><dt>Nơi làm việc</dt><dd>{detail.workplace || "Chưa cập nhật"}</dd></div><div><dt>Số năm kinh nghiệm</dt><dd>{detail.years_of_experience ?? 0} năm</dd></div><div><dt>Tiểu sử</dt><dd>{detail.biography || "Chưa có"}</dd></div><div><dt>{detail.is_demo ? "Ngày phê duyệt" : "Ngày xác minh"}</dt><dd>{formatDate(detail.verified_at)}</dd></div><div><dt>Ghi chú xét duyệt</dt><dd>{detail.verification_note || "Chưa có ghi chú"}</dd></div><div><dt>Ngày gửi hồ sơ</dt><dd>{formatDate(detail.created_at)}</dd></div></dl>
        {detail.verification_status === "PENDING" && (
          <div className="admin-confirm-actions">
            <button className="confirm verify" disabled={!detail.account_active || !detail.is_active}
              onClick={() => {
                setConfirm({ action: "verify", doctor_id: detail.doctor_id, name: detail.full_name,
                  revision: detail.revision, is_demo: detail.is_demo, credentials_checked: false, note: "" });
                setDetail(null);
              }}>
              {!detail.account_active || !detail.is_active ? "Tài khoản hoặc hồ sơ bị khóa"
                : detail.is_demo ? "Duyệt mô phỏng" : "Xác minh chuyên môn"}
            </button>
          </div>
        )}
      </div></div>}

      {confirm && <div className="admin-modal-backdrop"><div className="admin-confirm-modal" role="dialog" aria-modal="true" aria-labelledby="admin-confirm-title"><h2 id="admin-confirm-title">{confirm.action === "verify" ? "Xác nhận phê duyệt" : confirm.action === "reject" ? "Xác nhận từ chối" : "Xác nhận thu hồi xác minh"}</h2><p>{confirm.action === "verify" ? `Phê duyệt hồ sơ bác sĩ "${confirm.name}"?` : confirm.action === "reject" ? `Từ chối hồ sơ bác sĩ "${confirm.name}"?` : `Thu hồi xác minh bác sĩ "${confirm.name}"?`}</p>{confirm.action === "verify" && (confirm.is_demo
          ? <p>Chỉ phê duyệt mô phỏng. Hồ sơ này không có quyền truy cập dữ liệu thật.</p>
          : <label><input type="checkbox" checked={confirm.credentials_checked}
              onChange={(event) => setConfirm({ ...confirm, credentials_checked: event.target.checked })}/>
              Tôi đã đối chiếu danh tính, bằng cấp và nơi công tác với nguồn độc lập.</label>)}
        <label>Lý do (không ghi số giấy tờ hoặc dữ liệu bệnh nhân)<textarea value={confirm.note} onChange={(event) => setConfirm((current) => ({ ...current, note: event.target.value }))} maxLength={350}/></label><div className="admin-confirm-actions"><button onClick={() => setConfirm(null)} disabled={mutating}>Hủy</button><button className={`confirm ${confirm.action}`} onClick={applyDecision}
          disabled={mutating || !confirm.note.trim() ||
            (confirm.action === "verify" && !confirm.is_demo && !confirm.credentials_checked)}>Xác nhận</button></div></div></div>}
    </div>
  );
}
