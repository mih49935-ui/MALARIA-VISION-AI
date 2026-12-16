import { lazy, Suspense, useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  BrainCircuit,
  Database,
  Eye,
  EyeOff,
  Info,
  LockKeyhole,
  Mail,
  Microscope,
  RefreshCw,
  ShieldCheck,
  User,
} from "lucide-react";
import "./App.css";
import "./Settings.css";
import "./Statistics.css";
import "./AccountRegistration.css";
import { AuthProvider } from "./AuthContext.jsx";
import { useAuth } from "./useAuth.js";
import DemoNotice from "./components/DemoNotice.jsx";
import NotificationsProvider from "./NotificationsProvider.jsx";
import ProtectedRoute from "./ProtectedRoute.jsx";
import { API_BASE, getPathRole, normalizeRole, roleHomePath, roleLabel, applySavedTheme } from "./roleUtils.js";

const AdminLayout = lazy(() => import("./layouts/AdminLayout.jsx"));
const DoctorLayout = lazy(() => import("./layouts/DoctorLayout.jsx"));
const UserLayout = lazy(() => import("./layouts/UserLayout.jsx"));

const SETTINGS_KEY = "malaria_ai_settings";
const emptyAuth = { name: "", email: "", password: "", confirmPassword: "", role: "User", phone: "",
  acceptTerms: false, specialization: "", qualification: "", workplace: "", years: "", biography: "" };

function AuthScreen({ initialMode = "login", onNavigate, sessionExpired, onSessionRestored }) {
  const { loginWithResponse } = useAuth();
  const authMode = initialMode;
  const [errorMode, setErrorMode] = useState(initialMode);
  const [showPassword, setShowPassword] = useState(false);
  const [authError, setAuthError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState(emptyAuth);

  if (errorMode !== initialMode) {
    setErrorMode(initialMode);
    setAuthError("");
  }

  const updateForm = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
    setAuthError("");
  };

  const switchMode = (mode) => {
    setAuthError("");
    onNavigate(mode === "register" ? "/register" : "/login", { replace: true });
  };

  const handleAuth = async (event) => {
    event.preventDefault();
    if (submitting) return;
    setAuthError("");

    if (!form.email.trim() || !form.password.trim()) {
      setAuthError("Vui lòng nhập đầy đủ email và mật khẩu.");
      return;
    }

    if (authMode === "register") {
      if (!form.name.trim()) {
        setAuthError("Vui lòng nhập họ và tên.");
        return;
      }
      if (form.password.length < 8) {
        setAuthError("Mật khẩu phải có ít nhất 8 ký tự.");
        return;
      }
      if (form.password !== form.confirmPassword) {
        setAuthError("Mật khẩu xác nhận không khớp.");
        return;
      }
    }

    setSubmitting(true);
    try {
      const endpoint =
        authMode === "register"
          ? `${API_BASE}/api/auth/register`
          : `${API_BASE}/api/auth/login`;

      const payload =
        authMode === "register"
          ? {
              full_name: form.name.trim(),
              email: form.email.trim(),
              password: form.password,
              confirm_password: form.confirmPassword,
              phone: form.phone.trim(),
              role: form.role,
              accept_terms: form.acceptTerms,
              ...(form.role === "Doctor" ? {
                specialization: form.specialization.trim(), qualification: form.qualification.trim(),
                workplace: form.workplace.trim(), years_of_experience: Number(form.years),
                biography: form.biography.trim(),
              } : {}),
            }
          : {
              email: form.email.trim(),
              password: form.password,
            };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        setAuthError(typeof data?.detail === "string" ? data.detail :
          Array.isArray(data?.detail) ? data.detail.map(({ msg }) => msg.replace(/^Value error, /, "")).join(" ") :
          "Không thể xác thực tài khoản.");
        return;
      }

      const verifiedAccount = loginWithResponse(data);
      onSessionRestored();
      if (!verifiedAccount) {
        setAuthError("Không thể xác minh vai trò tài khoản từ hệ thống.");
        return;
      }

      setForm(emptyAuth);
      onNavigate(roleHomePath(verifiedAccount.role), { replace: true });
    } catch {
      setAuthError("Không thể kết nối đến backend FastAPI.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-left">
        <div className="auth-brand">
          <div className="brand-symbol">
            <Microscope size={27} />
          </div>
          <div>
            <h2>MALARIA VISION AI</h2>
            <span>INTELLIGENT MEDICAL IMAGE ANALYSIS</span>
          </div>
        </div>

        <div className="auth-hero">
          <div className="auth-label">
            <span className="status-dot" />
            AI-POWERED MEDICAL RESEARCH
          </div>

          <h1>
            Công nghệ AI
            <br />
            hỗ trợ phát hiện
            <br />
            <span>ký sinh trùng sốt rét</span>
          </h1>

          <p>
            Hệ thống ứng dụng trí tuệ nhân tạo và Deep Learning
            để hỗ trợ phân tích hình ảnh tế bào máu dưới kính hiển vi.
          </p>

          <div className="auth-feature-list">
            <div>
              <BrainCircuit size={21} />
              <span>Deep Learning & CNN</span>
            </div>
            <div>
              <Microscope size={21} />
              <span>Phân tích hình ảnh tế bào máu</span>
            </div>
            <div>
              <Database size={21} />
              <span>Quản lý dữ liệu phân tích</span>
            </div>
          </div>
        </div>

        <div className="auth-bottom">
          <span>© 2026 MALARIA VISION AI</span>
          <span>Research & Education Platform</span>
        </div>
      </div>

      <div className="auth-right">
        <div className="auth-form-wrapper">
          <div className="auth-form-icon">
            <ShieldCheck size={29} />
          </div>

          <header className="auth-form-heading">
            <span>CHÀO MỪNG ĐẾN VỚI HỆ THỐNG</span>
            <h2>{authMode === "login" ? "Đăng nhập tài khoản" : "Tạo tài khoản mới"}</h2>
            <p>
              {authMode === "login"
                ? "Đăng nhập chung cho Quản trị viên, Bác sĩ và Người dùng. Vai trò được xác định từ hệ thống."
                : "Đăng ký tài khoản Người dùng hoặc gửi hồ sơ Bác sĩ để Admin xét duyệt."}
            </p>
            <DemoNotice />
          </header>

          <div className="auth-tabs">
            <button
              type="button"
              className={authMode === "login" ? "active" : ""}
              onClick={() => switchMode("login")}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              className={authMode === "register" ? "active" : ""}
              onClick={() => switchMode("register")}
            >
              Đăng ký
            </button>
          </div>

          <form onSubmit={handleAuth} className="auth-form" autoComplete={authMode === "login" ? "off" : "on"}>
            {authMode === "register" && (
              <label className="registration-field">Vai trò
                <select value={form.role} onChange={(e) => updateForm("role", e.target.value)}>
                  <option value="User">Người dùng</option><option value="Doctor">Bác sĩ</option>
                </select>
              </label>
            )}
            {authMode === "register" && (
              <div className="form-group">
                <label>Họ và tên</label>
                <div className="input-wrapper">
                  <User size={19} />
                  <input
                    type="text"
                    placeholder="Nhập họ và tên"
                    value={form.name}
                    onChange={(e) => updateForm("name", e.target.value)}
                  />
                </div>
              </div>
            )}

            <div className="form-group">
              <label>Email</label>
              <div className="input-wrapper">
                <Mail size={19} />
                <input
                  type="email"
                    placeholder="Nhập địa chỉ email"
                    autoComplete={authMode === "login" ? "off" : "email"}
                  value={form.email}
                  onChange={(e) => updateForm("email", e.target.value)}
                  required
                />
              </div>
            </div>

            {authMode === "register" && (
              <label className="registration-field">Số điện thoại
                <input type="tel" required maxLength={30} autoComplete="tel" value={form.phone}
                  onChange={(e) => updateForm("phone", e.target.value)} />
              </label>
            )}

            <div className="form-group">
              <label>Mật khẩu</label>
              <div className="input-wrapper">
                <LockKeyhole size={19} />
                <input
                  type={showPassword ? "text" : "password"}
                  placeholder="Nhập mật khẩu"
                  autoComplete="new-password"
                  value={form.password}
                  onChange={(e) => updateForm("password", e.target.value)}
                  required
                />
                <button
                  type="button"
                  className="password-toggle"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label="Hiện hoặc ẩn mật khẩu"
                >
                  {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                </button>
              </div>
            </div>

            {authMode === "register" && (
              <div className="form-group">
                <label>Xác nhận mật khẩu</label>
                <div className="input-wrapper">
                  <LockKeyhole size={19} />
                  <input
                    type="password"
                    placeholder="Nhập lại mật khẩu"
                    value={form.confirmPassword}
                    onChange={(e) => updateForm("confirmPassword", e.target.value)}
                    required
                  />
                </div>
              </div>
            )}

            {authMode === "register" && form.role === "Doctor" && (
              <div className="registration-details">
                {[
                  ["specialization", "Chuyên khoa", 200], ["qualification", "Trình độ chuyên môn", 200],
                  ["workplace", "Nơi công tác", 250],
                ].map(([key, label, max]) => (
                  <label className="registration-field" key={key}>{label}
                    <input required maxLength={max} value={form[key]} onChange={(e) => updateForm(key, e.target.value)} />
                  </label>
                ))}
                <label className="registration-field">Số năm kinh nghiệm
                  <input type="number" min={0} max={70} required value={form.years}
                    onChange={(e) => updateForm("years", e.target.value)} />
                </label>
                <label className="registration-field">Giới thiệu bản thân
                  <textarea required maxLength={4000} value={form.biography}
                    onChange={(e) => updateForm("biography", e.target.value)} />
                </label>
              </div>
            )}
            {authMode === "register" && form.role === "User" && (
              <label className="registration-terms">
                <input type="checkbox" required checked={form.acceptTerms}
                  onChange={(e) => updateForm("acceptTerms", e.target.checked)} />
                Tôi đồng ý sử dụng hệ thống cho nghiên cứu và học tập. Kết quả AI không dùng để chẩn đoán hoặc điều trị.
              </label>
            )}

            {(authError || (authMode === "login" && sessionExpired)) && (
              <div className="auth-error" role="alert">
                {authError || "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."}
              </div>
            )}

            <button type="submit" className="auth-submit" disabled={submitting}>
              {submitting
                ? "Đang xác thực..."
                : authMode === "login"
                  ? "Đăng nhập vào hệ thống"
                  : "Tạo tài khoản"}
              <ArrowRight size={19} />
            </button>
          </form>

          <div className="auth-demo-note">
            <Info size={18} />
            <p>
              Phiên bản đã kết nối SQL Server. Vai trò Admin, Doctor hoặc User được xác thực trực tiếp qua backend FastAPI.
            </p>
          </div>

          <div className="auth-footer">
            <ShieldCheck size={16} />
            Nền tảng hỗ trợ nghiên cứu và học tập
          </div>
        </div>
      </div>
    </div>
  );
}

function AppRouter() {
  const { account, authStatus, isAuthenticated, verifySession, logout } = useAuth();
  const [locationPath, setLocationPath] = useState(() => window.location.pathname || "/");
  const [theme, setTheme] = useState(() => applySavedTheme());
  const [sessionExpired, setSessionExpired] = useState(false);
  useEffect(() => {
    function expired() { setSessionExpired(true); }
    window.addEventListener("malaria-auth-expired", expired);
    return () => window.removeEventListener("malaria-auth-expired", expired);
  }, []);

  const navigate = useCallback((nextPath, options = {}) => {
    const target = nextPath || "/";
    if (window.location.pathname !== target) {
      if (options.replace) {
        window.history.replaceState({}, "", target);
      } else {
        window.history.pushState({}, "", target);
      }
    }
    setLocationPath(target);
  }, []);

  const toggleTheme = useCallback((explicitTheme) => {
    setTheme((current) => {
      const next = explicitTheme === "dark" || explicitTheme === "light"
        ? explicitTheme
        : current === "dark"
          ? "light"
          : "dark";
      try {
        const saved = JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}");
        localStorage.setItem(SETTINGS_KEY, JSON.stringify({ ...saved, theme: next }));
      } catch {
        localStorage.setItem(SETTINGS_KEY, JSON.stringify({ theme: next }));
      }
      document.documentElement.dataset.theme = next;
      return next;
    });
  }, []);

  useEffect(() => {
    const onPopState = () => {
      setLocationPath(window.location.pathname || "/");
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  useEffect(() => {
    let target;
    if (authStatus === "unauthenticated" && locationPath !== "/login" && locationPath !== "/register") {
      target = "/login";
    } else if (authStatus === "authenticated" && account && ["/", "/login", "/register"].includes(locationPath.toLowerCase())) {
      target = roleHomePath(normalizeRole(account.role));
    }
    if (!target) return;
    const timer = setTimeout(() => navigate(target, { replace: true }), 0);
    return () => clearTimeout(timer);
  }, [account, authStatus, locationPath, navigate]);

  if (authStatus === "unavailable" || authStatus === "forbidden") {
    return (
      <div className="role-guard-state" role="alert">
        <p>{authStatus === "forbidden" ? "Không có quyền truy cập (403)." : "Chưa thể xác thực phiên. Vui lòng kiểm tra kết nối."}</p>
        <button type="button" onClick={verifySession}>Thử lại</button>
        <button type="button" onClick={logout}>Đăng xuất</button>
      </div>
    );
  }

  if (authStatus === "checking") {
    return (
      <div className="role-guard-state" role="status">
        <RefreshCw size={30} className="spin-icon" />
        <p>Đang xác thực phiên đăng nhập...</p>
      </div>
    );
  }

  if (!isAuthenticated || !account) {
    const mode = locationPath.toLowerCase() === "/register" ? "register" : "login";
    return <AuthScreen initialMode={mode} onNavigate={navigate} sessionExpired={sessionExpired}
      onSessionRestored={() => setSessionExpired(false)} />;
  }

  const verifiedRole = normalizeRole(account.role);
  const routeRole = getPathRole(locationPath);
  const home = roleHomePath(verifiedRole);

  if (!routeRole) {
    return (
      <div className="role-not-found">
        <h2>Không tìm thấy đường dẫn</h2>
        <p>
          Đường dẫn <code>{locationPath}</code> không tồn tại cho vai trò{" "}
          <strong>{roleLabel(verifiedRole)}</strong>.
        </p>
        <button type="button" onClick={() => navigate(home, { replace: true })}>
          Về Dashboard {roleLabel(verifiedRole)}
        </button>
      </div>
    );
  }

  const layoutFallback = (
    <div className="role-guard-state" role="status">
      <RefreshCw size={30} className="spin-icon" />
      <p>Đang tải giao diện...</p>
    </div>
  );

  return (
    <ProtectedRoute
      allowedRoles={[routeRole]}
      onNavigate={(path) => navigate(path, { replace: true })}
      onUnauthenticated={() => navigate("/login", { replace: true })}
    >
      <NotificationsProvider key={`${verifiedRole}:${account.user_id}`} role={verifiedRole.toLowerCase()} onNavigate={navigate}>
        <Suspense fallback={layoutFallback}>
        {routeRole === "Admin" && (
          <AdminLayout
            currentPath={locationPath}
            onNavigate={navigate}
            theme={theme}
            onToggleTheme={toggleTheme}
          />
        )}
        {routeRole === "Doctor" && (
          <DoctorLayout
            currentPath={locationPath}
            onNavigate={navigate}
            theme={theme}
            onToggleTheme={toggleTheme}
          />
        )}
        {routeRole === "User" && (
          <UserLayout
            currentPath={locationPath}
            onNavigate={navigate}
            theme={theme}
            onToggleTheme={toggleTheme}
          />
        )}
        </Suspense>
      </NotificationsProvider>
    </ProtectedRoute>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRouter />
    </AuthProvider>
  );
}
