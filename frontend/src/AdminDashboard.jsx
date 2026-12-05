import { lazy, Suspense, useEffect, useState } from "react";
import {
  Activity, ArrowLeft, BarChart3, Database, RefreshCw, ShieldCheck,
  UserCheck, Users, LockKeyhole, Server, BrainCircuit, Bot,
} from "lucide-react";
import { getAdminDashboard } from "./services/adminApi.js";
import "./AdminDashboard.css";

const AdminUsers = lazy(() => import("./AdminUsers.jsx"));
const AdminAuditLogs = lazy(() => import("./AdminAuditLogs.jsx"));
const AdminSecurity = lazy(() => import("./AdminSecurity.jsx"));

const AdminSectionFallback = () => (
  <div className="admin-card"><RefreshCw size={22} className="spin-icon" /><span>Đang tải phần quản trị...</span></div>
);

const statusLabel = {
  ready: "Hoạt động",
  success: "Hoạt động",
  configured: "Đã cấu hình",
  not_configured: "Chưa cấu hình",
  checkpoint_available: "Checkpoint sẵn sàng",
  not_ready: "Chưa sẵn sàng",
  disconnected: "Mất kết nối",
  error: "Lỗi",
  timeout: "Hết thời gian chờ",
  overloaded: "Tạm thời quá tải",
  invalid_key: "API key không hợp lệ",
  invalid_model: "Model không khả dụng",
  rate_limited: "Vượt giới hạn",
  unknown: "Chưa xác định",
};

export default function AdminDashboard({ account, onBack }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeSection, setActiveSection] = useState("overview");

  const load = async () => {
    setLoading(true);
    setError("");
    try {
      setData(await getAdminDashboard());
    } catch (err) {
      setError(err.message || "Không thể tải Dashboard quản trị.");
      setData(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const accountData = data?.accounts;
  const systemData = data?.system;
  const services = data?.services;
  const total = accountData?.total || 0;
  const adminCount = accountData?.admin || 0;
  const userCount = accountData?.user || 0;
  const adminPercent = total ? Math.round((adminCount * 100) / total) : 0;
  const userPercent = total ? 100 - adminPercent : 0;

  return (
    <div className="admin-dashboard-shell">
      <aside className="admin-sidebar">
        <div className="admin-sidebar-brand">
          <ShieldCheck size={24} />
          <div><strong>ADMIN</strong><span>MALARIA VISION AI</span></div>
        </div>
        <nav className="admin-nav">
          <button className={activeSection === "overview" ? "active" : ""} onClick={() => setActiveSection("overview")}><BarChart3 size={18} /> Tổng quan</button>
          <button className={activeSection === "users" ? "active" : ""} onClick={() => setActiveSection("users")}><Users size={18} /> Quản lý người dùng</button>
          <button className={activeSection === "audit" ? "active" : ""} onClick={() => setActiveSection("audit")}><Activity size={18} /> Nhật ký hệ thống</button>
          <button className={activeSection === "security" ? "active" : ""} onClick={() => setActiveSection("security")}><LockKeyhole size={18} /> Bảo mật</button>
        </nav>
        <button className="admin-back-button" onClick={onBack}><ArrowLeft size={18} /> Quay lại giao diện người dùng</button>
      </aside>

      <section className="admin-main">
        <header className="admin-header">
          <div><span>Bảng điều khiển</span><h1>{activeSection === "users" ? "Quản lý tài khoản" : activeSection === "audit" ? "Nhật ký hệ thống" : activeSection === "security" ? "Bảo mật hệ thống" : "Quản trị hệ thống"}</h1></div>
          <div className="admin-header-actions">
            {activeSection === "overview" && <button onClick={load} disabled={loading}><RefreshCw size={17} className={loading ? "spin" : ""} /> Làm mới</button>}
            <div className="admin-user"><div>{account?.name?.charAt(0)?.toUpperCase() || "A"}</div><span><strong>{account?.name}</strong><small>Quản trị viên</small></span></div>
          </div>
        </header>

        {activeSection === "users" ? (
          <Suspense fallback={<AdminSectionFallback />}>
            <AdminUsers account={account} />
          </Suspense>
        ) : activeSection === "audit" ? (
          <Suspense fallback={<AdminSectionFallback />}>
            <AdminAuditLogs account={account} />
          </Suspense>
        ) : activeSection === "security" ? (
          <Suspense fallback={<AdminSectionFallback />}>
            <AdminSecurity account={account} />
          </Suspense>
        ) : (
          <>
        {loading && <div className="admin-state"><RefreshCw className="spin" size={24} /><span>Đang tải dữ liệu quản trị...</span></div>}

        {!loading && error && (
          <div className="admin-error" role="alert"><strong>Không thể tải Dashboard</strong><span>{error}</span><button onClick={load}>Thử lại</button></div>
        )}

        {!loading && !error && data && (
          <>
            <div className="admin-account-grid">
              <article><div className="admin-stat-icon navy"><Users size={21} /></div><div><span>Tổng tài khoản</span><strong>{accountData?.total ?? 0}</strong></div></article>
              <article><div className="admin-stat-icon teal"><ShieldCheck size={21} /></div><div><span>Quản trị viên</span><strong>{accountData?.admin ?? 0}</strong></div></article>
              <article><div className="admin-stat-icon blue"><UserCheck size={21} /></div><div><span>Người dùng</span><strong>{accountData?.user ?? 0}</strong></div></article>
              <article><div className="admin-stat-icon green"><Activity size={21} /></div><div><span>Đang hoạt động</span><strong>{accountData?.active ?? 0}</strong></div></article>
              <article><div className="admin-stat-icon red"><LockKeyhole size={21} /></div><div><span>Đã khóa</span><strong>{accountData?.inactive ?? 0}</strong></div></article>
            </div>

            <div className="admin-content-grid">
              <section className="admin-card role-card">
                <div className="admin-card-heading"><div><span>Phân quyền tài khoản</span><h2>Admin / User</h2></div><ShieldCheck size={22} /></div>
                <div className="role-chart">
                  <div className="role-ring" style={{ "--admin-value": `${adminPercent}%` }}>
                    <div><strong>{total}</strong><span>Tài khoản</span></div>
                  </div>
                  <div className="role-legend">
                    <div><i className="admin-dot" /><span>Admin</span><strong>{adminCount}</strong><small>{adminPercent}%</small></div>
                    <div><i className="user-dot" /><span>User</span><strong>{userCount}</strong><small>{userPercent}%</small></div>
                  </div>
                </div>
              </section>

              <section className="admin-card activity-card">
                <div className="admin-card-heading"><div><span>Hoạt động toàn hệ thống</span><h2>Dữ liệu tổng hợp</h2></div><Database size={22} /></div>
                <div className="activity-stats">
                  <div><span>Hồ sơ bệnh nhân</span><strong>{systemData?.total_patients ?? 0}</strong></div>
                  <div><span>Lượt phân tích</span><strong>{systemData?.total_analyses ?? 0}</strong></div>
                </div>
              </section>
            </div>

            <section className="admin-card services-card">
              <div className="admin-card-heading"><div><span>Kiểm tra thực tế</span><h2>Trạng thái dịch vụ</h2></div><Server size={22} /></div>
              <div className="service-grid">
                {[
                  ["Backend FastAPI", services?.backend, Server],
                  ["SQL Server", services?.sql_server, Database],
                  ["MobileNetV2", services?.mobilenet_v2, BrainCircuit],
                  ["Gemini AI", services?.gemini, Bot],
                ].map(([name, statusData, Icon]) => {
                  const status = statusData?.status || "unknown";
                  const healthy = ["ready", "success"].includes(status);
                  return (
                    <article key={name} className={healthy ? "healthy" : "warning"}>
                      <Icon size={20} /><div><strong>{name}</strong><span>{statusLabel[status] || statusLabel.unknown}</span></div>
                    </article>
                  );
                })}
              </div>
            </section>

            <div className="admin-updated">Dữ liệu cập nhật: {data.generated_at ? new Date(data.generated_at).toLocaleString("vi-VN") : "Không xác định"}</div>
          </>
        )}
          </>
        )}
      </section>
    </div>
  );
}
