import { lazy, Suspense, useState } from "react";
import {
  Activity, ArrowLeft, BarChart3, Database, RefreshCw, ShieldCheck,
  UserCheck, Users, LockKeyhole, Server, BrainCircuit, Bot, FolderOpen, Share2,
} from "lucide-react";
import { Bar, BarChart as ActivityBarChart, CartesianGrid, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { useAdminData } from "./useAdminData.js";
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
  unavailable: "Không truy cập được",
  unknown: "Chưa xác định",
};

const loadDashboard = (signal) => getAdminDashboard({ signal });
const formatNumber = new Intl.NumberFormat("vi-VN").format;
const activityLabels = {
  accounts: "Tài khoản mới",
  analyses: "Phân tích thành công",
  review_requests: "Yêu cầu xem xét",
  professional_reviews: "Nhận xét đã gửi",
  conversations: "Hội thoại đã mở",
  messages: "Tin nhắn",
  audit_events: "Sự kiện nhật ký",
};

function MetricCard({ title, icon: Icon, values, labels }) {
  return <section className="admin-card">
    <div className="admin-card-heading"><h2>{title}</h2><Icon size={22} /></div>
    <dl className="admin-metrics">
      {Object.entries(labels).map(([key, label]) => (
        <div key={key}><dt>{label}</dt><dd>{values[key] == null ? "—" : formatNumber(values[key])}</dd></div>
      ))}
    </dl>
  </section>;
}

function AccountDistribution({ accounts }) {
  const roles = [
    { name: "Admin", count: accounts.admin, fill: "var(--admin-role-admin)" },
    { name: "Doctor", count: accounts.doctor, fill: "var(--admin-role-doctor)" },
    { name: "User", count: accounts.user, fill: "var(--admin-role-user)" },
  ];
  return <section className="admin-card role-card">
    <div className="admin-card-heading"><h2>Phân quyền tài khoản</h2><ShieldCheck size={22} /></div>
    <div className="role-chart">
      {accounts.total > 0 && <PieChart width={150} height={150} aria-hidden="true">
        <Pie data={roles} dataKey="count" nameKey="name" innerRadius={51} outerRadius={74} stroke="none" isAnimationActive={false} />
      </PieChart>}
      <div className="role-legend">
        {roles.map(({ name, count }) => <div key={name}>
          <i className={name.toLowerCase() + "-dot"} /><span>{name}</span><strong>{count}</strong>
          <small>{accounts.total ? Math.round(100 * count / accounts.total) : 0}%</small>
        </div>)}
      </div>
    </div>
  </section>;
}

function ActivityChart({ activity, period, setPeriod, metric, setMetric }) {
  const records = activity[period];
  const total = records.reduce((sum, record) => sum + record[metric], 0);

  const tick = (value) => {
    const [year, month, day] = value.split("-");
    return period === "month" ? `${month}/${year.slice(2)}` : `${day}/${month}`;
  };

  return <section className="admin-card admin-trend">
    <div className="admin-card-heading"><h2>Hoạt động theo thời gian</h2><BarChart3 size={22} /></div>
    <div className="admin-trend-filters">
      <label>Chu kỳ<select value={period} onChange={(event) => setPeriod(event.target.value)}>
        <option value="day">Theo ngày</option><option value="week">Theo tuần</option><option value="month">Theo tháng</option>
      </select></label>
      <label>Chỉ số<select value={metric} onChange={(event) => setMetric(event.target.value)}>
        {Object.entries(activityLabels).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
    </div>
    <p className="admin-trend-summary"><strong>{formatNumber(total)}</strong> {activityLabels[metric].toLowerCase()} · {activity.timezone}</p>
    {total === 0 ? <p className="admin-trend-empty">Không có hoạt động trong khoảng này.</p> : (
      <div className="admin-trend-chart">
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          <ActivityBarChart data={records} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--border)" />
            <XAxis dataKey="period_start" tickFormatter={tick} tick={{ fontSize: 11, fill: "currentColor" }} minTickGap={24} />
            <YAxis allowDecimals={false} width={34} tick={{ fontSize: 11, fill: "currentColor" }} />
            <Tooltip labelFormatter={(value) => `${tick(value)} (${value})`} cursor={false} />
            <Bar name={activityLabels[metric]} dataKey={metric} fill="var(--admin-role-admin)" isAnimationActive={false} />
          </ActivityBarChart>
        </ResponsiveContainer>
      </div>
    )}
  </section>;
}

function ServiceStatus({ data }) {
  const { services, environment, generated_at } = data;
  const geminiStatus = !services.gemini?.configured ? "not_configured"
    : !services.gemini.checked && services.gemini.status !== "error" ? "configured" : services.gemini.status;
  return <section className="admin-card services-card">
    <div className="admin-card-heading"><h2>Trạng thái dịch vụ</h2><Server size={22} /></div>
    <p className="admin-environment">Môi trường {environment === "demo" ? "DEMO" : "tiêu chuẩn"}</p>
    <div className="service-grid">
      {[
        ["FastAPI", services.backend?.status, Server],
        ["SQL Server", services.sql_server?.status, Database],
        ["MobileNetV2", services.mobilenet_v2?.status, BrainCircuit],
        ["Gemini AI", geminiStatus, Bot],
        ["Thư mục lưu ảnh", services.image_storage?.status, FolderOpen],
      ].map(([name, status, Icon]) => (
        <article key={name} className={["ready", "success"].includes(status) ? "healthy" : "warning"}>
          <Icon size={20} /><div><strong>{name}</strong><span>{statusLabel[status] || statusLabel.unknown}</span>
            {name === "Thư mục lưu ảnh" && services.image_storage && <small>
              Ảnh phân tích {statusLabel[services.image_storage.analysis] || statusLabel.unknown} · Grad-CAM {statusLabel[services.image_storage.gradcam] || statusLabel.unknown}
            </small>}
          </div>
        </article>
      ))}
    </div>
    <p className="admin-updated">Kiểm tra gần nhất {generated_at ? <time dateTime={generated_at}>{new Date(generated_at).toLocaleString("vi-VN")}</time> : "chưa xác định"}</p>
  </section>;
}

export default function AdminDashboard({
  account,
  onBack,
  embedded = false,
  activeSection: controlledSection,
  onSectionChange,
}) {
  const [period, setPeriod] = useState("day");
  const [metric, setMetric] = useState("accounts");
  const [internalSection, setInternalSection] = useState("overview");
  const activeSection = embedded ? controlledSection || "overview" : internalSection;
  const setActiveSection = (section) => {
    if (embedded && onSectionChange) {
      onSectionChange(section);
    } else {
      setInternalSection(section);
    }
  };

  const { data, loading, error, reload: load } = useAdminData(loadDashboard, activeSection === "overview", 15000);
  const accountData = data?.accounts;

  const mainContent = (
    <section className={`admin-main ${embedded ? "embedded" : ""}`}>
      {!embedded && (
        <header className="admin-header">
          <div><span>Bảng điều khiển</span><h1>{activeSection === "users" ? "Quản lý tài khoản" : activeSection === "audit" ? "Nhật ký hệ thống" : activeSection === "security" ? "Bảo mật hệ thống" : "Quản trị hệ thống"}</h1></div>
          <div className="admin-header-actions">
            {activeSection === "overview" && <button onClick={load} disabled={loading}><RefreshCw size={17} className={loading ? "spin" : ""} /> Làm mới</button>}
            <div className="admin-user"><div>{account?.name?.charAt(0)?.toUpperCase() || "A"}</div><span><strong>{account?.name}</strong><small>Quản trị viên</small></span></div>
          </div>
        </header>
      )}
      {embedded && activeSection === "overview" && (
        <div className="admin-embedded-toolbar">
          <div>
            <span className="page-eyebrow">ADMINISTRATION</span>
            <h1>Quản trị hệ thống</h1>
          </div>
          <button type="button" onClick={load} disabled={loading}>
            <RefreshCw size={16} className={loading ? "spin" : ""} />
            <span>Làm mới</span>
          </button>
        </div>
      )}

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
        {loading && <div className="admin-state" role="status"><RefreshCw className="spin" size={24} /><span>Đang tải dữ liệu quản trị...</span></div>}

        {!loading && error && (
          <div className="admin-error" role="alert"><strong>Không thể tải Dashboard</strong><span>{error}</span><button onClick={load}>Thử lại</button></div>
        )}

        {!loading && !error && data && (
          <>
            <div className="admin-account-grid">
              <article><div className="admin-stat-icon navy"><Users size={21} /></div><div><span>Tổng tài khoản</span><strong>{accountData.total}</strong></div></article>
              <article><div className="admin-stat-icon teal"><ShieldCheck size={21} /></div><div><span>Quản trị viên</span><strong>{accountData.admin}</strong></div></article>
              <article><div className="admin-stat-icon blue"><UserCheck size={21} /></div><div><span>Người dùng</span><strong>{accountData.user}</strong></div></article>
              <article><div className="admin-stat-icon green"><Activity size={21} /></div><div><span>Đang hoạt động</span><strong>{accountData.active}</strong></div></article>
              <article><div className="admin-stat-icon red"><LockKeyhole size={21} /></div><div><span>Đã khóa</span><strong>{accountData.inactive}</strong></div></article>
              <article><div className="admin-stat-icon navy"><UserCheck size={21} /></div><div><span>Bác sĩ</span><strong>{accountData.doctor}</strong></div></article>
              <article><div className="admin-stat-icon blue"><Activity size={21} /></div><div><span>Ca phân tích</span><strong>{data.analyses.total}</strong></div></article>
              <article><div className="admin-stat-icon red"><LockKeyhole size={21} /></div><div><span>Yêu cầu quá hạn</span><strong>{data.overdue_review_requests ?? 0}</strong></div></article>
              <article><div className="admin-stat-icon teal"><Share2 size={21} /></div><div><span>Kết quả chia sẻ</span><strong>{data.share_count ?? 0}</strong></div></article>
            </div>

            <div className="admin-content-grid">
              <AccountDistribution accounts={accountData} />
              <MetricCard title="Xác minh bác sĩ" icon={ShieldCheck} values={data.doctor_verification.by_status}
                labels={{ pending: "Chờ xét duyệt", verified: "Đã duyệt", rejected: "Bị từ chối", revoked: "Đã thu hồi" }} />
              <MetricCard title="Phân tích AI" icon={BrainCircuit} values={data.analyses}
                labels={{ total: "Tổng lượt phân tích", success: "Thành công", parasitized: "Parasitized", uninfected: "Uninfected" }} />
              <MetricCard title="Yêu cầu bác sĩ xem xét AI" icon={UserCheck}
                values={{ total: data.review_requests.total, ...data.review_requests.by_status }}
                labels={{ total: "Tổng yêu cầu", pending: "Chờ tiếp nhận", in_review: "Đang xem xét", completed: "Hoàn tất", rejected: "Từ chối", cancelled: "Đã hủy" }} />
              <MetricCard title="Nhận xét chuyên môn" icon={Activity}
                values={{ total: data.professional_reviews.total, ...data.professional_reviews.by_status }}
                labels={{ total: "Tổng nhận xét", draft: "Bản nháp", sent: "Đã gửi" }} />
              <MetricCard title="Hội thoại" icon={Database} values={data.conversations}
                labels={{ opened: "Đã mở", with_messages: "Có tin nhắn", messages: "Tổng tin nhắn" }} />
            </div>
            <ActivityChart activity={data.activity} period={period} setPeriod={setPeriod} metric={metric} setMetric={setMetric} />
            <ServiceStatus data={data} />

          </>
        )}
          </>
        )}
      </section>
  );

  if (embedded) {
    return mainContent;
  }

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
        {onBack && <button className="admin-back-button" onClick={onBack}><ArrowLeft size={18} /> Quay lại</button>}
      </aside>

      {mainContent}
    </div>
  );
}
