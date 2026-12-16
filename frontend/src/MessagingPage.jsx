import { useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowLeft, ExternalLink, MessageSquare, Search, Send, ShieldOff } from "lucide-react";
import { formatReviewDate, reviewStatuses } from "./services/doctorReviewApi.js";
import {
  accessLost, getConversation, getConversations, getMessages, getUnread, markRead,
  messagingError, revokeShare, sendMessage,
} from "./services/messagingApi.js";
import { useMessagingPoll } from "./useMessagingPoll.js";
import "./MessagingPage.css";

const PAGE_SIZE = 20;
const MAX_MESSAGE_LENGTH = 2000;

function mergeMessages(current, incoming) {
  const merged = new Map(current.map((message) => [message.message_id, message]));
  for (const message of incoming) merged.set(message.message_id, message);
  return [...merged.values()].sort((a, b) => a.message_id - b.message_id);
}

function Avatar({ name }) {
  const initials = name.trim().split(/\s+/).slice(-2).map((part) => [...part][0]).join("").toUpperCase();
  return <span className="messaging-avatar" aria-hidden="true">{initials}</span>;
}

function Skeleton() {
  return <div className="messaging-loading" role="status">
    <span>Đang tải hội thoại…</span><i /><i /><i />
  </div>;
}

export default function MessagingPage({ role, requestId, onNavigate, onUnread }) {
  const base = `/${role}/consultations`;
  const doctor = role === "doctor";
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [list, setList] = useState(null);
  const [detail, setDetail] = useState(null);
  const [messages, setMessages] = useState([]);
  const [before, setBefore] = useState(undefined);
  const [draft, setDraft] = useState("");
  const [outbox, setOutbox] = useState(null);
  const [sending, setSending] = useState(false);
  const [olderLoading, setOlderLoading] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const [actionError, setActionError] = useState("");
  const [blocked, setBlocked] = useState("");
  const [newBelow, setNewBelow] = useState(false);
  const [revision, setRevision] = useState(0);
  const [revoking, setRevoking] = useState(false);
  const [revokeError, setRevokeError] = useState("");
  const viewport = useRef(null);
  const confirm = useRef(null);
  const atBottom = useRef(true);
  const scrollPosition = useRef(null);
  const newest = useRef(0);
  const seenThrough = useRef(0);
  const sendingNow = useRef(false);
  const olderNow = useRef(false);
  const unavailable = useRef(false);
  const lifetime = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    lifetime.current = controller;
    return () => controller.abort();
  }, []);

  useLayoutEffect(() => {
    const element = viewport.current;
    const saved = scrollPosition.current;
    if (element && saved) {
      element.scrollTop = element.scrollHeight - saved.height + saved.top;
      scrollPosition.current = null;
    } else if (element && atBottom.current) {
      element.scrollTop = element.scrollHeight;
    }
  }, [messages]);

  function clearPrivateData(reason) {
    unavailable.current = true;
    lifetime.current?.abort();
    confirm.current?.close();
    setBlocked(reason);
    setDetail(null);
    setList(null);
    setMessages([]);
    setDraft("");
    setOutbox(null);
    setActionError("");
    setRevokeError("");
    setConnectionError("");
    onUnread(0);
  }

  useMessagingPoll(async (signal) => {
    try {
      if (requestId) {
        const conversation = await getConversation(role, requestId, signal);
        const latest = await getMessages(role, requestId, signal);
        const incoming = [...latest.items];
        const previousNewest = newest.current;
        let cursor = latest.next_before_id;
        while (previousNewest && cursor && incoming.at(-1)?.message_id > previousNewest) {
          const batch = await getMessages(role, requestId, signal, cursor);
          incoming.push(...batch.items);
          cursor = batch.next_before_id;
        }
        if (signal.aborted || unavailable.current) return;
        setDetail(conversation);
        setBefore((previous) => previous === undefined ? latest.next_before_id : previous);
        if (!atBottom.current && incoming[0]?.message_id > previousNewest) setNewBelow(true);
        newest.current = Math.max(previousNewest, incoming[0]?.message_id || 0);
        setMessages((previous) => mergeMessages(previous, incoming));
        if (atBottom.current && !document.hidden && newest.current > seenThrough.current) {
          const through = newest.current;
          await markRead(role, requestId, through, signal);
          if (signal.aborted || unavailable.current) return;
          seenThrough.current = through;
        }
      }
      const [result, unread] = await Promise.all([
        getConversations(role, { q: search, page, page_size: PAGE_SIZE }, signal),
        getUnread(role, signal),
      ]);
      if (signal.aborted || unavailable.current) return;
      setList(result);
      onUnread(unread.unread_count);
      setConnectionError("");
    } catch (error) {
      if (signal.aborted || unavailable.current) return;
      if (accessLost(error)) clearPrivateData(messagingError(error));
      else setConnectionError(messagingError(error));
    }
  }, !blocked, 5000, `${search}|${page}|${revision}`);

  async function loadOlder() {
    if (!before || olderNow.current || unavailable.current) return;
    olderNow.current = true;
    atBottom.current = false;
    setOlderLoading(true);
    setActionError("");
    const signal = lifetime.current.signal;
    try {
      const result = await getMessages(role, requestId, signal, before);
      if (signal.aborted) return;
      if (viewport.current) scrollPosition.current = { height: viewport.current.scrollHeight, top: viewport.current.scrollTop };
      setMessages((previous) => mergeMessages(previous, result.items));
      setBefore(result.next_before_id);
    } catch (error) {
      if (!signal.aborted) {
        if (accessLost(error)) clearPrivateData(messagingError(error));
        else setActionError(messagingError(error));
      }
    } finally {
      olderNow.current = false;
      if (!signal.aborted) setOlderLoading(false);
    }
  }

  async function submit(event) {
    event?.preventDefault();
    const content = draft.trim();
    if (!detail || !content || content.length > MAX_MESSAGE_LENGTH || sendingNow.current || unavailable.current) return;
    const payload = outbox || { client_message_id: crypto.randomUUID(), content };
    const signal = lifetime.current.signal;
    sendingNow.current = true;
    setOutbox(payload);
    setSending(true);
    setActionError("");
    try {
      const message = await sendMessage(role, requestId, payload, signal);
      if (signal.aborted) return;
      setMessages((previous) => mergeMessages(previous, [message]));
      setDraft("");
      setOutbox(null);
      setRevision((value) => value + 1);
    } catch (error) {
      if (!signal.aborted) {
        if (accessLost(error)) clearPrivateData(messagingError(error));
        else {
          setActionError(messagingError(error));
          if ([409, 422].includes(error.status)) setOutbox(null);
        }
      }
    } finally {
      sendingNow.current = false;
      if (!signal.aborted) setSending(false);
    }
  }

  async function withdraw() {
    if (revoking || unavailable.current) return;
    setRevoking(true);
    setRevokeError("");
    const signal = lifetime.current.signal;
    try {
      await revokeShare(requestId, signal);
      if (!signal.aborted) clearPrivateData("Đã thu hồi quyền chia sẻ. Hội thoại đã đóng.");
    } catch (error) {
      if (!signal.aborted) {
        if (accessLost(error)) clearPrivateData(messagingError(error));
        else setRevokeError(messagingError(error));
      }
    } finally {
      if (!signal.aborted) setRevoking(false);
    }
  }

  function scrollThread(event) {
    const element = event.currentTarget;
    atBottom.current = element.scrollHeight - element.clientHeight - element.scrollTop < 42;
    if (atBottom.current) setNewBelow(false);
    if (element.scrollTop < 24 && !atBottom.current) loadOlder();
  }

  function goToLatest() {
    atBottom.current = true;
    if (viewport.current) viewport.current.scrollTop = viewport.current.scrollHeight;
    setNewBelow(false);
    setRevision((value) => value + 1);
  }

  const name = (item) => doctor ? item.user_name : item.doctor_name;
  const myId = detail && (doctor ? detail.doctor_user_id : detail.user_id);
  const pages = Math.max(1, Math.ceil((list?.total || 0) / PAGE_SIZE));
  return <section className={`messaging-page${requestId ? " messaging-page-selected" : ""}`} aria-label="Hỏi đáp">
    <h1>{doctor ? "Hỏi đáp người dùng" : "Hỏi đáp với bác sĩ"}</h1>
    {blocked ? <div className="messaging-unavailable">
      <p role="alert">{blocked}</p>
      {requestId && <button type="button" onClick={() => onNavigate(base)}>Về danh sách hội thoại</button>}
    </div> : <>
      {connectionError && <div className="messaging-alert" role="alert">{connectionError}
        <button type="button" onClick={() => setRevision((value) => value + 1)}>Thử kết nối lại</button>
      </div>}
      <div className="messaging-workspace">
        <aside className="messaging-index" aria-label="Danh sách hội thoại">
          <form className="messaging-search" onSubmit={(event) => {
            event.preventDefault();
            if (search !== query.trim() || page !== 1) setList(null);
            setSearch(query.trim());
            setPage(1);
          }}>
            <input aria-label="Tìm hội thoại" placeholder="Tìm theo tên hoặc yêu cầu" maxLength={150}
              value={query} onChange={(event) => setQuery(event.target.value)} />
            <button type="submit" aria-label="Tìm kiếm hội thoại"><Search size={18} /></button>
          </form>
          <div className="messaging-list">
            {!list ? connectionError ? null : <Skeleton />
              : !list.items.length ? <p className="messaging-empty">{search ? "Không tìm thấy hội thoại." : "Chưa có cuộc hội thoại."}</p>
              : list.items.map((item) => <button type="button" key={item.request_id} className="messaging-contact"
                aria-current={String(item.request_id) === requestId ? "page" : undefined}
                onClick={() => onNavigate(`${base}/${item.request_id}`)}>
                <Avatar name={name(item)} />
                <span className="messaging-contact-text">
                  <strong>{name(item)}</strong>
                  {!doctor && item.doctor_specialization && <small>{item.doctor_specialization}</small>}
                  <small>{item.title}</small>
                  <span className="messaging-preview">{item.last_message_preview || "Chưa có tin nhắn"}</span>
                </span>
                <span className="messaging-contact-meta">
                  {item.last_message_at && <time dateTime={item.last_message_at}>{formatReviewDate(item.last_message_at)}</time>}
                  {item.unread_count > 0 && <span className="messaging-badge" aria-label={`${item.unread_count} tin nhắn chưa đọc`}>{item.unread_count}</span>}
                </span>
              </button>)}
          </div>
          {list && pages > 1 && <nav className="messaging-pages" aria-label="Phân trang hội thoại">
            <button type="button" disabled={page === 1} onClick={() => { setList(null); setPage(page - 1); }}>Trước</button>
            <span>{page}/{pages}</span>
            <button type="button" disabled={page >= pages} onClick={() => { setList(null); setPage(page + 1); }}>Sau</button>
          </nav>}
        </aside>
        <article className="messaging-thread" aria-label="Nội dung hội thoại">
          {!requestId ? <div className="messaging-placeholder"><MessageSquare size={28} /><p>Chọn một hội thoại để bắt đầu.</p></div>
            : <>
              <button type="button" className="messaging-back" onClick={() => onNavigate(base)}><ArrowLeft size={17} /> Danh sách hội thoại</button>
              {!detail ? !connectionError && <Skeleton /> : <>
                <header className="messaging-thread-header">
                  <Avatar name={name(detail)} />
                  <div><h2>{name(detail)}</h2><p>#{detail.request_id} · {detail.title}</p>
                    <small>{reviewStatuses[detail.status] || detail.status}</small>
                  </div>
                  <div className="messaging-thread-actions">
                    <button type="button" onClick={() => onNavigate(doctor ? `/doctor/reviews/${requestId}` : `/user/history/${detail.analysis_id}`)}>
                      <ExternalLink size={16} /> Xem kết quả AI
                    </button>
                    {!doctor && <button type="button" onClick={() => {
                      setRevokeError("");
                      confirm.current?.showModal();
                    }}><ShieldOff size={16} /> Thu hồi chia sẻ</button>}
                  </div>
                </header>
                <div className="messaging-history" ref={viewport} onScroll={scrollThread} aria-label="Lịch sử tin nhắn" tabIndex={0}>
                  {before && <button className="messaging-load-older" type="button" disabled={olderLoading} onClick={loadOlder}>
                    {olderLoading ? "Đang tải tin nhắn cũ…" : "Tải tin nhắn cũ"}
                  </button>}
                  {!messages.length ? <p className="messaging-empty">Chưa có tin nhắn trong hội thoại này.</p>
                    : <ol>{messages.map((message) => {
                      const mine = message.sender_user_id === myId;
                      return <li className={mine ? "messaging-mine" : ""} key={message.message_id}>
                        <p>{message.content}</p>
                        <small><time dateTime={message.created_at}>{formatReviewDate(message.created_at)}</time>
                          {mine && (message.is_read ? " · Đã đọc" : " · Chưa đọc")}
                        </small>
                      </li>;
                    })}</ol>}
                </div>
                {newBelow && <button className="messaging-new" type="button" onClick={goToLatest}>Xem tin nhắn mới</button>}
                <form className="messaging-compose" onSubmit={submit}>
                  {actionError && <p role="alert">{actionError}</p>}
                  <div>
                    <textarea rows={2} aria-label="Nội dung tin nhắn" placeholder="Nhập tin nhắn…" value={draft}
                      maxLength={MAX_MESSAGE_LENGTH} readOnly={Boolean(outbox)}
                      onChange={(event) => setDraft(event.target.value)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) submit(event);
                      }} />
                    <button type="submit" disabled={sending || !draft.trim() || draft.trim().length > MAX_MESSAGE_LENGTH}>
                      <Send size={16} /> {sending ? "Đang gửi…" : outbox ? "Thử gửi lại" : "Gửi tin nhắn"}
                    </button>
                  </div>
                </form>
                {!doctor && <dialog ref={confirm} className="messaging-confirm" aria-labelledby="messaging-confirm-title"
                  onCancel={(event) => { if (revoking) event.preventDefault(); }}>
                  <h2 id="messaging-confirm-title">Thu hồi quyền chia sẻ?</h2>
                  <p>Bác sĩ sẽ mất quyền xem kết quả đã chia sẻ và hội thoại sẽ đóng.</p>
                  {revokeError && <p role="alert">{revokeError}</p>}
                  <div><button type="button" disabled={revoking} onClick={() => confirm.current?.close()}>Quay lại</button>
                    <button type="button" disabled={revoking} onClick={withdraw}>{revoking ? "Đang thu hồi…" : "Xác nhận thu hồi"}</button></div>
                </dialog>}
              </>}
            </>}
        </article>
      </div>
    </>}
  </section>;
}
