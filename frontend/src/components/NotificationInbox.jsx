import { useEffect, useRef, useState } from "react";
import { Bell, ClipboardList, MessageSquare, RefreshCw, ShieldCheck } from "lucide-react";
import { useNotifications } from "../useNotifications.js";
import { notificationTarget } from "../notificationTarget.js";
import { formatReviewDate } from "../services/doctorReviewApi.js";
import "./NotificationInbox.css";

const labels = {
  SYSTEM: "Hệ thống",
  SECURITY: "Bảo mật",
  REVIEW_REQUEST: "Yêu cầu mới",
  REVIEW_ACCEPTED: "Đã tiếp nhận",
  REVIEW_REJECTED: "Đã từ chối",
  REVIEW_COMPLETED: "Đã hoàn thành",
  REVIEW_CANCELLED: "Đã hủy",
  NEW_MESSAGE: "Tin nhắn mới",
  SHARE_REVOKED: "Thu hồi chia sẻ",
  DOCTOR_VERIFIED: "Phê duyệt hồ sơ",
};

const emptyFilters = { q: "", read: "", type: "", page: 1 };

export function NotificationBell() {
  const { unread, role, onNavigate } = useNotifications();
  const [open, setOpen] = useState(false);
  const trigger = useRef(null);
  const popover = useRef(null);
  useEffect(() => {
    if (!open) return;
    function outside(event) {
      if (!trigger.current?.contains(event.target) && !popover.current?.contains(event.target)) setOpen(false);
    }
    function keyboard(event) {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    }
    document.addEventListener("pointerdown", outside);
    document.addEventListener("keydown", keyboard);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("keydown", keyboard);
    };
  }, [open]);

  function closeAndNavigate(target) {
    setOpen(false);
    onNavigate(target);
  }

  return <>
    <button ref={trigger} className="notification-bell" type="button" aria-controls={open ? "notification-popover" : undefined}
      aria-label={unread ? `Mở thông báo, ${unread} chưa đọc` : "Mở thông báo"}
      aria-expanded={open} onClick={() => setOpen((previous) => !previous)}>
      <Bell size={19} />
      {unread > 0 && <span aria-hidden="true">{unread > 99 ? "99+" : unread}</span>}
    </button>
    {open && <section ref={popover} id="notification-popover" className="notification-popover" aria-label="Thông báo mới nhất">
      <NotificationInbox compact onOpen={closeAndNavigate} />
      <button className="notification-view-all" type="button" onClick={() => closeAndNavigate(`/${role}/notifications`)}>
        Xem tất cả thông báo
      </button>
    </section>}
  </>;
}

export default function NotificationInbox({ compact = false, onOpen }) {
  const { role, unread, request, refresh, revision, onNavigate } = useNotifications();
  const [input, setInput] = useState("");
  const [filters, setFilters] = useState(emptyFilters);
  const [loaded, setLoaded] = useState(null);
  const [actionError, setActionError] = useState("");
  const [detail, setDetail] = useState(null);
  const [busy, setBusy] = useState(false);
  const pending = useRef(null);
  const query = new URLSearchParams({ page: filters.page, page_size: compact ? 5 : 10 });
  if (filters.q) query.set("q", filters.q);
  if (filters.type) query.set("notification_type", filters.type);
  if (filters.read) query.set("is_read", filters.read);
  const queryKey = query.toString();
  const visible = loaded?.query === queryKey ? loaded : null;

  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const result = await request(`?${queryKey}`, { signal: controller.signal });
        if (!controller.signal.aborted) setLoaded({ query: queryKey, result });
      } catch (error) {
        if (!controller.signal.aborted) setLoaded({ query: queryKey, error: error.message });
      }
    }
    load();
    return () => controller.abort();
  }, [queryKey, request, revision]);

  useEffect(() => () => pending.current?.abort(), []);

  function filter(changes) {
    setActionError("");
    setDetail(null);
    setFilters((previous) => ({ ...previous, page: 1, ...changes }));
  }

  function reload() {
    setLoaded(null);
    setActionError("");
    setDetail(null);
    refresh();
  }

  async function act(notice, view) {
    if (pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    const { signal } = controller;
    setBusy(true);
    setActionError("");
    if (view) setDetail(null);
    try {
      const item = view ? await request(`/${notice.notification_id}`, { signal }) : notice;
      if (signal.aborted) return;
      if (!item || !item.is_read) {
        const path = item ? `/${item.notification_id}/read` : "/read-all";
        await request(path, { method: "PATCH", signal });
        if (signal.aborted) return;
        refresh();
      }
      if (view) {
        const target = notificationTarget(role, item.navigation);
        if (view === "navigate" && target) (onOpen || onNavigate)(target);
        else setDetail({ ...item, is_read: true });
      }
    } catch (error) {
      if (!signal.aborted) {
        setActionError(error.message);
        if ([403, 404].includes(error.status)) refresh();
      }
    } finally {
      pending.current = null;
      if (!signal.aborted) setBusy(false);
    }
  }

  const result = visible?.result;
  const items = result?.items || [];
  const Heading = compact ? "h2" : "h1";
  return <div className={`notification-inbox ${compact ? "notification-compact" : "notification-page"}`}>
    <header className="notification-toolbar">
      <div>
        <Heading>{compact ? "Thông báo mới nhất" : "Thông báo"}</Heading>
        {!compact && <p aria-live="polite">{unread} thông báo chưa đọc</p>}
      </div>
      <div className="notification-actions">
        {!compact && <button type="button" onClick={reload}><RefreshCw size={16} /> Làm mới</button>}
        <button type="button" onClick={() => act(null)} disabled={busy || unread === 0}>Đánh dấu tất cả đã đọc</button>
      </div>
    </header>
    {!compact && <form className="notification-filters" onSubmit={(event) => {
      event.preventDefault();
      filter({ q: input.trim() });
    }}>
      <label>Tìm thông báo<input value={input} onChange={(event) => setInput(event.target.value)} maxLength={150} /></label>
      <button type="submit">Tìm kiếm</button>
      <label>Loại thông báo<select value={filters.type} onChange={(event) => filter({ type: event.target.value })}>
        <option value="">Tất cả loại</option>
        {Object.entries(labels).map(([key, label]) => <option value={key} key={key}>{label}</option>)}
      </select></label>
      <label>Trạng thái<select value={filters.read} onChange={(event) => filter({ read: event.target.value })}>
        <option value="">Tất cả</option>
        <option value="true">Đã đọc</option>
        <option value="false">Chưa đọc</option>
      </select></label>
    </form>}
    {actionError && <p className="notification-error" role="alert">{actionError}</p>}
    {!visible ? <p className="notification-state" role="status">Đang tải thông báo…</p>
      : visible.error ? <div className="notification-state">
        <p className="notification-error" role="alert">{visible.error}</p>
        <button type="button" onClick={reload}>Thử lại</button>
      </div>
        : items.length === 0 ? <p className="notification-state">{filters.q || filters.type || filters.read
          ? "Không tìm thấy thông báo phù hợp." : "Chưa có thông báo."}</p>
          : <ul className={`notification-list${role === "doctor" ? " doctor-notifications-list" : ""}`}>
            {items.map((item) => {
              const Icon = item.notification_type === "NEW_MESSAGE" ? MessageSquare : item.notification_type === "SECURITY" ? ShieldCheck
                : item.notification_type.startsWith("REVIEW_") ? ClipboardList : Bell;
              const target = notificationTarget(role, item.navigation);
              const action = target?.includes("/consultations/") ? "Mở hội thoại" : "Mở chi tiết";
              const expanded = detail?.notification_id === item.notification_id;
              return <li key={item.notification_id}><article className={item.is_read ? "" : "unread"}>
                <div className="notification-type-icon" aria-label={labels[item.notification_type] || "Thông báo"}><Icon size={18} /></div>
                <div className="notification-text">
                  <h3><button type="button" onClick={() => act(item, target ? "navigate" : "detail")} disabled={busy}>{item.title}</button></h3>
                  <p>{item.content}</p>
                  {item.request_id && <small>Yêu cầu #{item.request_id}</small>}
                  <small><time dateTime={item.created_at}>{formatReviewDate(item.created_at)}</time> · {item.is_read ? "Đã đọc" : "Chưa đọc"}</small>
                  <div className="notification-actions">
                    {target && <button type="button" disabled={busy} onClick={() => act(item, "navigate")}>{action}</button>}
                    <button type="button" disabled={busy} aria-expanded={expanded} onClick={() => expanded ? setDetail(null) : act(item, "detail")}>
                      {expanded ? "Đóng thông báo" : "Xem thông báo"}
                    </button>
                    {!item.is_read && <button type="button" disabled={busy} onClick={() => act(item)}>Đánh dấu đã đọc</button>}
                  </div>
                  {expanded && <section className="notification-detail" aria-label="Chi tiết thông báo">
                    <strong>{labels[detail.notification_type] || "Thông báo"}</strong>
                    <p>{detail.title}</p>
                    <p>{detail.content}</p>
                    <small><time dateTime={detail.created_at}>{formatReviewDate(detail.created_at)}</time> · Đã đọc</small>
                  </section>}
                </div>
              </article></li>;
            })}
          </ul>}
    {!compact && result && (result.total_pages > 1 || filters.page > 1) && <nav className="notification-pagination" aria-label="Phân trang thông báo">
      <button type="button" disabled={filters.page <= 1} onClick={() => filter({ page: filters.page - 1 })}>Trang trước</button>
      <span>Trang {filters.page} / {result.total_pages}</span>
      <button type="button" disabled={filters.page >= result.total_pages} onClick={() => filter({ page: filters.page + 1 })}>Trang sau</button>
    </nav>}
  </div>;
}
