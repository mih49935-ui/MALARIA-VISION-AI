import { useEffect, useState } from "react";

export function useAdminData(load, enabled = true, pollInterval = 0) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState(null);

  useEffect(() => {
    if (!enabled) return;
    let active;
    let timer;
    let stopped = false;
    async function run() {
      clearTimeout(timer);
      if (stopped || active || (pollInterval && document.hidden)) return;
      const controller = new AbortController();
      active = controller;
      try {
        const data = await load(controller.signal);
        if (!controller.signal.aborted) setResult({ load, revision, data });
      } catch (error) {
        if (!controller.signal.aborted) setResult({ load, revision, error });
      } finally {
        active = null;
        if (!stopped && pollInterval && !document.hidden) timer = setTimeout(run, pollInterval);
      }
    }
    function visibilityChanged() {
      clearTimeout(timer);
      if (document.hidden) active?.abort();
      else run();
    }
    if (pollInterval) document.addEventListener("visibilitychange", visibilityChanged);
    timer = setTimeout(run, 0);
    return () => {
      stopped = true;
      clearTimeout(timer);
      active?.abort();
      if (pollInterval) document.removeEventListener("visibilitychange", visibilityChanged);
    };
  }, [enabled, load, pollInterval, revision]);

  const current = enabled && result?.load === load && result.revision === revision ? result : null;
  return {
    data: current?.data,
    loading: enabled && !current,
    error: current?.error?.message || "",
    reload: () => setRevision((value) => value + 1),
  };
}
