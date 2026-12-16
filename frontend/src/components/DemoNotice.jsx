import { useEffect, useState } from "react";
import { API_BASE } from "../roleUtils.js";
import "./DemoNotice.css";

export default function DemoNotice() {
  const [enabled, setEnabled] = useState(false);
  useEffect(() => {
    const request = new AbortController();
    const initial = setTimeout(() => {
      fetch(`${API_BASE}/api/health`, { cache: "no-store", signal: request.signal })
        .then((response) => response.ok ? response.json() : null)
        .then((health) => {
          if (!request.signal.aborted) setEnabled(health?.demo_mode === true);
        })
        .catch(() => {});
    }, 0);
    return () => {
      clearTimeout(initial);
      request.abort();
    };
  }, []);

  if (!enabled) return null;
  return <small className="demo-notice">Môi trường mô phỏng – Phục vụ nghiên cứu và học tập</small>;
}
