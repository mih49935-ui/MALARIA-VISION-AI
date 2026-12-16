import { useCallback, useRef, useState } from "react";
import { notificationRequest } from "./services/notificationApi.js";
import { NotificationsContext } from "./useNotifications.js";
import { useMessagingPoll } from "./useMessagingPoll.js";

export default function NotificationsProvider({ role, onNavigate, children }) {
  const [token] = useState(() => localStorage.getItem("malaria_ai_token"));
  const [unread, setUnread] = useState(0);
  const [revision, setRevision] = useState(0);
  const [pollRevision, setPollRevision] = useState(0);
  const [denied, setDenied] = useState(false);
  const loaded = useRef(false);
  const request = useCallback((path, options) => notificationRequest(role, token, path, options), [role, token]);
  const refresh = useCallback(() => {
    setDenied(false);
    setPollRevision((previous) => previous + 1);
  }, []);

  useMessagingPoll(async (signal) => {
    if (token !== localStorage.getItem("malaria_ai_token")) return;
    try {
      const result = await request("/unread-count", { signal });
      if (!signal.aborted) {
        setUnread(result.unread_count);
      }
    } catch (error) {
      if (!signal.aborted && [401, 403].includes(error.status)) {
        setUnread(0);
        setDenied(true);
      }
    } finally {
      if (!signal.aborted) {
        if (loaded.current || pollRevision > 0) setRevision((previous) => previous + 1);
        loaded.current = true;
      }
    }
  }, !denied, 15000, pollRevision);

  return <NotificationsContext.Provider value={{ role, unread, revision, request, refresh, onNavigate }}>
    {children}
  </NotificationsContext.Provider>;
}
