import { useCallback, useState } from "react";
import { Search, RefreshCw, Eye, LockKeyhole, UnlockKeyhole, ShieldCheck, UserRound } from "lucide-react";
import { getAdminUsers, getAdminUserDetail, patchAdminUserStatus, patchAdminUserRole } from "./services/adminApi.js";
import { useNotifications } from "./useNotifications.js";
import { useAdminData } from "./useAdminData.js";
import "./AdminUsers.css";

const EMPTY_PAGE = { items: [], total: 0 };

export default function AdminUsers({ account }) {
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [role, setRole] = useState("all");
  const [status, setStatus] = useState("all");
  const [sort, setSort] = useState("created_desc");
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [detail, setDetail] = useState(null);
  const [confirm, setConfirm] = useState(null);

  const notifications = useNotifications();
  const [mutating, setMutating] = useState(false);
  const fetchPage = useCallback((signal) => getAdminUsers({
    search: query, role, status, sort, page, page_size: pageSize,
  }, { signal }), [query, role, status, sort, page, pageSize]);
  const { data = EMPTY_PAGE, loading, error: loadError, reload: load } = useAdminData(fetchPage);

  const submitSearch = (event) => {
    event.preventDefault();
    setError("");
    if (page === 1 && search.trim() === query) load();
    setQuery(search.trim());
    setPage(1);
  };

  const openDetail = async (userId) => {
    try {
      setDetail(await getAdminUserDetail(userId));
    } catch (err) {
      setError(err.message);
    }
  };

  const applyConfirm = async () => {
    if (!confirm || mutating) return;
    setError("");
    setMutating(true);
    try {
      if (confirm.type === "status") {
        await patchAdminUserStatus(confirm.user_id, confirm.next);
        setMessage(confirm.next ? "Đã mở khóa tài khoản." : "Đã khóa tài khoản.");
      } else {
        await patchAdminUserRole(confirm.user_id, confirm.next);
        setMessage(confirm.next === "Admin" ? "Đã cấp quyền Admin." : confirm.next === "Doctor" ? "Đã cấp quyền Doctor." : "Đã hạ quyền tài khoản thành User.");
      }
      setConfirm(null);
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

  const formatDate = (value) => value ? new Date(value).toLocaleString("vi-VN") : "Chưa đăng nhập";

  return (
    <div className="admin-users-page">
      {message && <div className="admin-users-message" role="status">{message}<button onClick={() => setMessage("")}>×</button></div>}
      {loadError && <div className="admin-users-error" role="alert">
        <span>{loadError}</span><button onClick={load}>Thử lại</button>
      </div>}
      {error && <div className="admin-users-error" role="alert">{error}<button onClick={() => setError("")}>×</button></div>}

      <div className="admin-users-toolbar">
        <form className="admin-users-search" onSubmit={submitSearch}>
          <Search size={18} />
          <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Tìm mã, họ tên hoặc email" />
          <button type="submit">Tìm kiếm</button>
        </form>
        <button className="admin-users-refresh" onClick={load} disabled={loading}><RefreshCw size={17} className={loading ? "spin" : ""} /> Làm mới</button>
      </div>

      <div className="admin-users-filters">
        <label>Vai trò<select aria-label="Vai trò" value={role} onChange={(event) => { setRole(event.target.value); setPage(1); }}><option value="all">Tất cả</option><option value="Admin">Admin</option><option value="Doctor">Doctor</option><option value="User">User</option></select></label>
        <label>Trạng thái<select aria-label="Trạng thái" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }}><option value="all">Tất cả</option><option value="active">Hoạt động</option><option value="inactive">Đã khóa</option></select></label>
        <label>Sắp xếp<select value={sort} onChange={(event) => { setSort(event.target.value); setPage(1); }}><option value="created_desc">Mới đăng ký nhất</option><option value="created_asc">Đăng ký cũ nhất</option><option value="name_asc">Tên A-Z</option><option value="name_desc">Tên Z-A</option><option value="email_asc">Email A-Z</option><option value="email_desc">Email Z-A</option></select></label>
        <label>Số dòng<select value={pageSize} onChange={(event) => { setPageSize(Number(event.target.value)); setPage(1); }}><option value="10">10</option><option value="20">20</option><option value="50">50</option></select></label>
      </div>

      <div className="admin-users-table-wrap">
        {loading ? <div className="admin-users-empty" role="status"><RefreshCw className="spin" size={22} />Đang tải tài khoản...</div> : (
          loadError ? null : data.items.length === 0 ? <div className="admin-users-empty">Không có tài khoản phù hợp</div> : <table className="admin-users-table">
            <thead><tr><th>STT</th><th>Mã</th><th>Họ và tên</th><th>Email</th><th>Vai trò</th><th>Trạng thái</th><th>Ngày đăng ký</th><th>Lần đăng nhập</th><th>Thao tác</th></tr></thead>
            <tbody>
              {data.items.map((item, index) => {
                const self = Number(item.user_id) === Number(account?.user_id);
                return (
                  <tr key={item.user_id}>
                    <td>{(page - 1) * pageSize + index + 1}</td><td>{item.user_id}</td><td><strong>{item.full_name}</strong></td><td>{item.email}</td>
                    <td><span className={`admin-role-badge ${String(item.role).toLowerCase()}`}>{item.role}</span></td>
                    <td><span className={`admin-status-badge ${item.is_active ? "active" : "inactive"}`}>{item.is_active ? "Hoạt động" : "Đã khóa"}</span></td>
                    <td>{formatDate(item.created_at)}</td><td>{formatDate(item.last_login_at)}</td>
                    <td><div className="admin-user-actions"><button title="Xem chi tiết" onClick={() => openDetail(item.user_id)}><Eye size={16} /></button>
                      <button disabled={self} title={self ? "Không thể tự thay đổi trạng thái" : (item.is_active ? "Khóa tài khoản" : "Mở khóa tài khoản")} onClick={() => setConfirm({ type: "status", user_id: item.user_id, next: !item.is_active, name: item.full_name })}>{item.is_active ? <LockKeyhole size={16} /> : <UnlockKeyhole size={16} />}</button>
                      <button disabled={self} title={self ? "Không thể tự thay đổi quyền" : (item.role === "Admin" ? "Hạ quyền User" : "Cấp quyền Admin")} onClick={() => setConfirm({ type: "role", user_id: item.user_id, next: item.role === "Admin" ? "User" : "Admin", name: item.full_name })}>{item.role === "Admin" ? <UserRound size={16} /> : <ShieldCheck size={16} />}</button>
                    </div></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      <div className="admin-users-pagination"><span>{data.total} tài khoản</span>{data.total > 0 && <div><button disabled={page <= 1} onClick={() => setPage(page - 1)}>Trước</button><strong>{page}/{data.pages}</strong><button disabled={page >= data.pages} onClick={() => setPage(page + 1)}>Sau</button></div>}</div>

      {detail && <div className="admin-modal-backdrop" onMouseDown={() => setDetail(null)}><div className="admin-modal" onMouseDown={(event) => event.stopPropagation()}><button className="admin-modal-close" onClick={() => setDetail(null)}>×</button><h2>Chi tiết tài khoản</h2><dl><div><dt>Mã</dt><dd>{detail.user_id}</dd></div><div><dt>Họ tên</dt><dd>{detail.full_name}</dd></div><div><dt>Email</dt><dd>{detail.email}</dd></div><div><dt>Vai trò</dt><dd>{detail.role}</dd></div><div><dt>Trạng thái</dt><dd>{detail.is_active ? "Hoạt động" : "Đã khóa"}</dd></div><div><dt>Ngày đăng ký</dt><dd>{formatDate(detail.created_at)}</dd></div><div><dt>Lần đăng nhập gần nhất</dt><dd>{formatDate(detail.last_login_at)}</dd></div></dl></div></div>}

      {confirm && <div className="admin-modal-backdrop"><div className="admin-confirm-modal" role="dialog" aria-modal="true" aria-labelledby="admin-confirm-title"><h2 id="admin-confirm-title">Xác nhận thay đổi</h2><p>{confirm.type === "status" ? `Bạn có chắc muốn ${confirm.next ? "mở khóa" : "khóa"} tài khoản "${confirm.name}"?` : `Chọn vai trò cho tài khoản "${confirm.name}":`}</p>{confirm.type === "role" && <select value={confirm.next} onChange={(event) => setConfirm((current) => ({ ...current, next: event.target.value }))}><option value="User">User</option><option value="Doctor">Doctor</option><option value="Admin">Admin</option></select>}<div><button onClick={() => setConfirm(null)} disabled={mutating}>Hủy</button><button className="confirm" onClick={applyConfirm} disabled={mutating}>Xác nhận</button></div></div></div>}
    </div>
  );
}
