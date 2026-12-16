import { apiFetch } from "./services/apiFetch.js";
import { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity, ArrowRight, BrainCircuit, CheckCircle2, Clock3, Database,
  FileImage, FlaskConical, History, Info, Microscope, RefreshCw,
} from "lucide-react";
import "./Dashboard.css";

import { API_BASE as API } from "./roleUtils.js";
const POLL_MS = 30000;

export default function Dashboard({ account, goToAnalysis, goToHistory }) {
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [statistics, setStatistics] = useState(null);
  const [history, setHistory] = useState([]);
  const [status, setStatus] = useState({
    backend: "checking", database: "checking", ai: "checking", gemini: "checking",
  });
  const [lastUpdate, setLastUpdate] = useState(null);
  const activeRequest = useRef(null);

  const fetchJson = async (url, options, timeoutMs, signal) => {
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), timeoutMs);
    try {
      const response = await apiFetch(url, { ...options, signal: AbortSignal.any([signal, controller.signal]), cache: "no-store" });
      const data = await response.json().catch(() => null);
      return { response, data };
    } finally {
      window.clearTimeout(timer);
    }
  };

  const loadDashboard = useCallback(async () => {
    if (activeRequest.current || document.hidden) return;
    const controller = new AbortController();
    activeRequest.current = controller;
    const { signal } = controller;
    setLoading(true);

    const token = localStorage.getItem("malaria_ai_token");
    const headers = token ? { Authorization: `Bearer ${token}` } : {};

    setStatus((current) => ({
      backend: current.backend === "ready" ? "ready" : "checking",
      database: current.database === "ready" ? "ready" : "checking",
      ai: current.ai === "ready" ? "ready" : "checking",
      gemini: current.gemini === "ready" ? "ready" : current.gemini === "configured" ? "configured" : "checking",
    }));

    try {
      const [healthResult, dbResult, aiResult, geminiResult, statisticsResult, historyResult] = await Promise.allSettled([
        fetchJson(`${API}/api/health`, {}, 5000, signal),
        fetchJson(`${API}/api/test-db`, { headers }, 7000, signal),
        fetchJson(`${API}/api/ai/status`, { headers }, 7000, signal),
        fetchJson(`${API}/api/chat/status`, { headers }, 7000, signal),
        fetchJson(`${API}/api/statistics/detailed?range=all`, { headers }, 7000, signal),
        fetchJson(`${API}/api/history?page_size=5`, { headers }, 7000, signal),
      ]);

      if (signal.aborted) return;
      if (healthResult.status === "rejected") throw healthResult.reason;
      const health = healthResult.value;
      if (!health.response.ok) {
        setStatus({ backend: "disconnected", database: "unknown", ai: "unknown", gemini: "unknown" });
        setStatistics(null);
        setHistory([]);
        setError(`FastAPI trả về HTTP ${health.response.status}.`);
        setLastUpdate(new Date());
        return;
      }

      const backendPort = new URL(health.response.url || API, window.location.origin).port;
      const nextStatus = { backend: "ready", backendPort, database: "unknown", ai: "unknown", gemini: "unknown" };

      if (dbResult.status === "fulfilled" && dbResult.value.response.ok) {
        nextStatus.database = dbResult.value.data?.status === "success" || dbResult.value.data?.connected
          ? "ready"
          : "disconnected";
        if (nextStatus.database === "ready") nextStatus.databaseName = dbResult.value.data?.database;
      } else {
        nextStatus.database = dbResult.status === "rejected" ? "disconnected" : "unknown";
      }

      if (aiResult.status === "fulfilled" && aiResult.value.response.ok) {
        const aiData = aiResult.value.data;
        nextStatus.ai = aiData?.model_loaded
          ? "ready"
          : aiData?.checkpoint_available ? "checkpoint_available" : "not_configured";
      } else {
        nextStatus.ai = aiResult.status === "rejected"
          ? "disconnected"
          : aiResult.value?.response?.status === 401 ? "unknown" : "disconnected";
      }

      const geminiStatus = geminiResult.status === "fulfilled" && geminiResult.value.response.ok
        ? geminiResult.value.data : null;
      const geminiData = geminiStatus;
      if (geminiData) {
        if (!geminiData.configured) nextStatus.gemini = "not_configured";
        else if (geminiData.connection_status === "success") nextStatus.gemini = "ready";
        else if (geminiData.connection_status === "overloaded") nextStatus.gemini = "overloaded";
        else if (geminiData.connection_status === "rate_limited") nextStatus.gemini = "rate_limited";
        else if (geminiData.connection_status === "timeout") nextStatus.gemini = "timeout";
        else if (geminiData.connection_status === "invalid_key") nextStatus.gemini = "invalid_key";
        else if (geminiData.connection_status === "invalid_model") nextStatus.gemini = "invalid_model";
        else if (geminiData.connection_status === "error") nextStatus.gemini = "disconnected";
        else nextStatus.gemini = "configured";
      } else if (geminiResult.status === "rejected") {
        nextStatus.gemini = "disconnected";
      } else if (geminiResult.value?.response?.status === 401) {
        nextStatus.gemini = "unknown";
      }

      if (statisticsResult.status === "fulfilled" && statisticsResult.value.response.ok) {
        setStatistics(statisticsResult.value.data);
      } else {
        setStatistics(null);
      }

      if (historyResult.status === "fulfilled" && historyResult.value.response.ok) {
        setHistory(Array.isArray(historyResult.value.data?.history)
          ? historyResult.value.data.history.slice(0, 5)
          : []);
      } else {
        setHistory([]);
      }

      setStatus(nextStatus);
      setError(nextStatus.database === "ready" ? "" : "Không thể xác nhận kết nối SQL Server.");
      setLastUpdate(new Date());
    } catch (requestError) {
      if (signal.aborted) return;
      setStatistics(null);
      setHistory([]);
      setStatus({ backend: "disconnected", database: "unknown", ai: "unknown", gemini: "unknown" });
      setError(requestError.name === "AbortError"
        ? "FastAPI không phản hồi trong thời gian kiểm tra."
        : "Không thể kết nối FastAPI.");
      setLastUpdate(new Date());
    } finally {
      if (activeRequest.current === controller) {
        activeRequest.current = null;
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(loadDashboard, 0);
    const interval = window.setInterval(loadDashboard, POLL_MS);
    const refreshWhenVisible = () => {
      if (!document.hidden) void loadDashboard();
    };
    document.addEventListener("visibilitychange", refreshWhenVisible);
    return () => {
      window.clearTimeout(initial);
      window.clearInterval(interval);
      document.removeEventListener("visibilitychange", refreshWhenVisible);
      activeRequest.current?.abort();
      activeRequest.current = null;
    };
  }, [loadDashboard]);

  const total = statistics?.total || 0;
  const parasitized = statistics?.parasitized || 0;
  const uninfected = statistics?.uninfected || 0;
  const parasitizedRate = statistics?.parasitized_rate || 0;
  const uninfectedRate = statistics?.uninfected_rate || 0;

  const serviceRows = [
    { name: "Giao diện ReactJS", detail: window.location.port ? `Đang hoạt động tại cổng ${window.location.port}` : "Ứng dụng giao diện đang hoạt động", tone: "green", icon: CheckCircle2, badge: "Sẵn sàng" },
    { name: "FastAPI", detail: status.backend === "ready" ? (status.backendPort ? `Đã kết nối cổng ${status.backendPort}` : "Đã kết nối") : status.backend === "checking" ? "Đang kiểm tra kết nối" : "Không thể kết nối", tone: status.backend === "ready" ? "green" : status.backend === "checking" ? "orange" : "red", icon: Database, badge: status.backend === "ready" ? "Sẵn sàng" : status.backend === "checking" ? "Đang kiểm tra" : "Mất kết nối" },
    { name: "SQL Server", detail: status.database === "ready" ? (status.databaseName ? `${status.databaseName} đã kết nối` : "Đã kết nối") : status.database === "checking" ? "Đang kiểm tra cơ sở dữ liệu" : status.database === "unknown" ? "Chưa thể xác nhận kết nối" : "Không thể kết nối SQL Server", tone: status.database === "ready" ? "green" : status.database === "checking" || status.database === "unknown" ? "orange" : "red", icon: Database, badge: status.database === "ready" ? "Sẵn sàng" : status.database === "checking" ? "Đang kiểm tra" : status.database === "unknown" ? "Chưa xác định" : "Mất kết nối" },
    { name: "MobileNetV2", detail: status.ai === "ready" ? "Checkpoint đã tải và sẵn sàng suy luận" : status.ai === "checkpoint_available" ? "Checkpoint sẽ được tải khi phân tích" : status.ai === "checking" ? "Đang kiểm tra khả năng suy luận" : status.ai === "not_configured" ? "Không tìm thấy checkpoint" : "Không thể kiểm tra mô hình", tone: status.ai === "ready" ? "green" : status.ai === "checking" || status.ai === "checkpoint_available" ? "orange" : "red", icon: BrainCircuit, badge: status.ai === "ready" ? "Sẵn sàng" : status.ai === "checkpoint_available" ? "Có checkpoint" : status.ai === "checking" ? "Đang kiểm tra" : status.ai === "not_configured" ? "Chưa cấu hình" : "Không sẵn sàng" },
    { name: "Gemini AI", detail:
      status.gemini === "ready" ? "Đã kết nối Gemini AI" :
      status.gemini === "configured" ? "Đã cấu hình, chưa xác nhận kết nối" :
      status.gemini === "overloaded" ? "Dịch vụ Gemini tạm thời quá tải" :
      status.gemini === "rate_limited" ? "Gemini đã vượt giới hạn sử dụng" :
      status.gemini === "timeout" ? "Gemini không phản hồi kịp thời" :
      status.gemini === "invalid_key" ? "API key Gemini không hợp lệ hoặc không có quyền" :
      status.gemini === "invalid_model" ? "Tên model Gemini không khả dụng" :
      status.gemini === "checking" ? "Đang kiểm tra cấu hình" :
      status.gemini === "not_configured" ? "GEMINI_API_KEY chưa được cấu hình" :
      status.gemini === "unknown" ? "Chưa thể xác nhận trạng thái" : "Không thể xác nhận kết nối",
      tone: status.gemini === "ready" ? "green" : status.gemini === "configured" || status.gemini === "checking" || status.gemini === "unknown" ? "orange" : status.gemini === "overloaded" || status.gemini === "timeout" ? "orange" : "red",
      icon: FlaskConical,
      badge:
        status.gemini === "ready" ? "Sẵn sàng" :
        status.gemini === "configured" ? "Đã cấu hình" :
        status.gemini === "overloaded" ? "Tạm thời quá tải" :
        status.gemini === "rate_limited" ? "Vượt giới hạn" :
        status.gemini === "timeout" ? "Hết thời gian chờ" :
        status.gemini === "invalid_key" ? "API key lỗi" :
        status.gemini === "invalid_model" ? "Model lỗi" :
        status.gemini === "checking" ? "Đang kiểm tra" :
        status.gemini === "not_configured" ? "Chưa cấu hình" :
        status.gemini === "unknown" ? "Chưa xác định" : "Mất kết nối" },
  ];

  return (
    <>
      <div className="dashboard-page-header">
        <div><span className="dashboard-eyebrow">TRUNG TÂM ĐIỀU KHIỂN</span><h1>Xin chào, {account?.name || "Người dùng"}!</h1><p>Chào mừng bạn đến với hệ thống hỗ trợ phân tích hình ảnh tế bào máu bằng AI.</p></div>
        <button type="button" className="dashboard-refresh" onClick={() => loadDashboard()} disabled={loading}><RefreshCw size={17} className={loading ? "spinning" : ""}/>Cập nhật</button>
      </div>

      {error && <div className="dashboard-error"><Info size={18}/><span>{error}</span></div>}

      <section className="dashboard-banner">
        <div className="dashboard-banner-copy"><span className="dashboard-banner-badge"><BrainCircuit size={16}/>ARTIFICIAL INTELLIGENCE</span><h2>Phân tích hình ảnh<br/>tế bào máu bằng AI</h2><p>Tải hình ảnh tế bào máu lên để thực hiện dự đoán bằng mô hình Deep Learning hỗ trợ nghiên cứu.</p><button type="button" onClick={goToAnalysis} className="dashboard-banner-button">Bắt đầu phân tích<ArrowRight size={18}/></button></div>
        <div className="dashboard-banner-icon"><Microscope size={112}/></div>
      </section>

      {loading && !statistics ? <div className="dashboard-loading"><RefreshCw size={20} className="spinning"/>Đang tải dữ liệu SQL Server...</div> : null}

      <div className="dashboard-stats-grid">
        <div className="dashboard-stat-card"><div className="dashboard-stat-icon blue"><FileImage size={22}/></div><div><span>Tổng lượt phân tích</span><strong>{total.toLocaleString("vi-VN")}</strong><small>{statistics ? "Dữ liệu thật từ tài khoản" : "Chờ dữ liệu SQL Server"}</small></div></div>
        <div className="dashboard-stat-card"><div className="dashboard-stat-icon red"><Activity size={22}/></div><div><span>Parasitized</span><strong>{parasitized.toLocaleString("vi-VN")}</strong><small>{parasitizedRate.toFixed(2)}% tổng kết quả</small></div></div>
        <div className="dashboard-stat-card"><div className="dashboard-stat-icon green"><CheckCircle2 size={22}/></div><div><span>Uninfected</span><strong>{uninfected.toLocaleString("vi-VN")}</strong><small>{uninfectedRate.toFixed(2)}% tổng kết quả</small></div></div>
        <div className="dashboard-stat-card"><div className="dashboard-stat-icon purple"><Clock3 size={22}/></div><div><span>Phân tích hôm nay</span><strong>{(statistics?.today_count || 0).toLocaleString("vi-VN")}</strong><small>{statistics ? "Theo dữ liệu tài khoản" : "Chờ dữ liệu SQL Server"}</small></div></div>
      </div>

      <div className="dashboard-columns">
        <section className="dashboard-panel">
          <div className="dashboard-panel-heading"><div><h3>Phân tích gần đây</h3><p>5 lượt phân tích mới nhất của tài khoản</p></div><button type="button" className="dashboard-view-all" onClick={goToHistory}>Xem tất cả<ArrowRight size={15}/></button></div>
          {history.length ? (
            <div className="dashboard-history-list">
              {history.map((item) => {
                const confidence = item.confidence == null ? NaN : Number(item.confidence);
                const confidencePercent = confidence > 1 ? confidence : confidence * 100;
                const imageName = item.filename || "Ảnh tế bào máu";
                return (
                  <div className="dashboard-history-row" key={item.id}>
                    <div className={`dashboard-history-result ${item.prediction?.toLowerCase()}`}>{item.prediction === "Parasitized" ? <Activity size={16}/> : <CheckCircle2 size={16}/>}</div>
                    <div className="dashboard-history-main"><strong>Phân tích #{item.analysis_id ?? item.id}</strong><span>{imageName}</span></div>
                    <div className="dashboard-history-meta"><strong className={item.prediction === "Parasitized" ? "parasitized" : "uninfected"}>{item.prediction || "Không rõ"}</strong><span>Độ tin cậy của mô hình: {Number.isFinite(confidencePercent) ? `${confidencePercent.toFixed(2)}%` : "chưa có"}</span><small>{item.created_at ? new Date(item.created_at).toLocaleString("vi-VN") : "Không rõ thời gian"}</small></div>
                  </div>
                );
              })}
            </div>
          ) : (<div className="dashboard-empty"><History size={42}/><h4>Chưa có lịch sử phân tích</h4><p>Các kết quả thật sẽ xuất hiện sau khi phân tích ảnh.</p></div>)}
        </section>

        <section className="dashboard-panel">
          <div className="dashboard-panel-heading"><div><h3>Trạng thái hệ thống</h3><p>Tự động kiểm tra mỗi 30 giây</p></div><RefreshCw size={20}/></div>
          <div className="dashboard-service-list">
            {serviceRows.map(({ name, detail, tone, icon: Icon, badge }) => (<div className="dashboard-service-row" key={name}><div className={`dashboard-service-icon ${tone}`}><Icon size={18}/></div><div className="dashboard-service-main"><strong>{name}</strong><small>{detail}</small></div><span className={`dashboard-service-badge ${tone}`}>{badge}</span></div>))}
          </div>
          {lastUpdate && <div className="dashboard-last-update">Cập nhật lần cuối: {lastUpdate.toLocaleTimeString("vi-VN")}</div>}
        </section>
      </div>

      <div className="dashboard-disclaimer"><Info size={18}/><span>Kết quả chỉ hỗ trợ nghiên cứu và không thay thế xét nghiệm hoặc chẩn đoán y tế.</span></div>
    </>
  );
}
