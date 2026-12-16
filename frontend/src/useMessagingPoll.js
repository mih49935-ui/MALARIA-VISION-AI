import { useEffect, useRef } from "react";
import { getUnread } from "./services/messagingApi.js";

export function useMessagingPoll(work, enabled, delay = 5000, revision = "") {
  const callback = useRef(work);
  useEffect(() => { callback.current = work; }, [work]);
  useEffect(() => {
    if (!enabled) return;
    let timer;
    let active;
    let stopped = false;
    async function run() {
      clearTimeout(timer);
      if (stopped || document.hidden || active) return;
      active = new AbortController();
      try {
        await callback.current(active.signal);
      } finally {
        active = null;
        if (!stopped && !document.hidden) timer = setTimeout(run, delay);
      }
    }
    function visibility() {
      if (!document.hidden) run();
      else {
        clearTimeout(timer);
        active?.abort();
      }
    }
    document.addEventListener("visibilitychange", visibility);
    timer = setTimeout(run, 0);
    return () => {
      stopped = true;
      clearTimeout(timer);
      active?.abort();
      document.removeEventListener("visibilitychange", visibility);
    };
  }, [enabled, delay, revision]);
}

export function useMessagingBadge(role, enabled, setUnread) {
  useMessagingPoll(async (signal) => {
    try {
      const result = await getUnread(role, signal);
      if (!signal.aborted) setUnread(result.unread_count);
    } catch (error) {
      if (!signal.aborted && [401, 403].includes(error.status)) setUnread(0);
    }
  }, enabled);
}
