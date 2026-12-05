import { lazy, Suspense, useEffect, useState } from "react";
import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  Clock3,
  CloudUpload,
  Database,
  Download,
  Eye,
  EyeOff,
  FileImage,
  FlaskConical,
  History,
  Home,
  ImagePlus,
  Info,
  KeyRound,
  LockKeyhole,
  LogOut,
  Mail,
  Menu,
  Microscope,
  Moon,
  Palette,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  Trash2,
  User,
  UserPlus,
  Users,
  X,
  Bot,
} from "lucide-react";
import "./App.css";
import "./Settings.css";
import { downloadStatisticsReport, getAdvancedStatistics } from "./services/statisticsApi.js";
import "./Statistics.css";

const STORAGE_KEY = "malaria_ai_demo_account";

const navigation = [
  { id: "dashboard", label: "Tổng quan", icon: Home },
  { id: "analysis", label: "Phân tích AI", icon: Microscope },
  { id: "patients", label: "Quản lý bệnh nhân", icon: Users },
  { id: "history", label: "Lịch sử phân tích", icon: History },
  { id: "statistics", label: "Thống kê", icon: BarChart3 },
  { id: "assistant", label: "Trợ lý AI", icon: Bot },
  { id: "settings", label: "Cài đặt", icon: Settings },
  { id: "evaluation", label: "Đánh giá mô hình AI", icon: BarChart3 },
  { id: "admin", label: "Quản trị hệ thống", icon: ShieldCheck, adminOnly: true },
];

const AIChat = lazy(() => import("./AIChat.jsx"));
const SettingsView = lazy(() => import("./SettingsView.jsx"));
const Dashboard = lazy(() => import("./Dashboard.jsx"));
const Patients = lazy(() => import("./Patients.jsx"));
const HistoryPageV2 = lazy(() => import("./History.jsx"));
const GradCAM = lazy(() => import("./GradCAM.jsx"));
const ModelEvaluation = lazy(() => import("./ModelEvaluation.jsx"));
const StatisticsCharts = lazy(() => import("./StatisticsCharts.jsx"));
const AdminDashboard = lazy(() => import("./AdminDashboard.jsx"));

function App() {
  const [account, setAccount] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [systemStatus, setSystemStatus] = useState({
  backend: false,
  database: false,
});

useEffect(() => {
  const checkSystem = async () => {
    let backend = false;
    let database = false;

    try {
      const response = await fetch("http://127.0.0.1:8000/api/health");
      const data = await response.json();

      backend = response.ok && data.status === "ok";
    } catch {
      backend = false;
    }

    if (backend) {
      try {
        const response = await fetch("http://127.0.0.1:8000/api/test-db");
        const data = await response.json();

        database = response.ok && data.status === "success";
      } catch {
        database = false;
      }
    }

    setSystemStatus({ backend, database });
  };

  checkSystem();

  const interval = setInterval(checkSystem, 15000);

  return () => clearInterval(interval);
}, []);

  const [authMode, setAuthMode] = useState("login");
  const [activePage, setActivePage] = useState("dashboard");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [authError, setAuthError] = useState("");

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  const [selectedImage, setSelectedImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [analysisMessage, setAnalysisMessage] = useState("");
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const [patientInfo, setPatientInfo] = useState({
    code: "",
    name: "",
    age: "",
    gender: "",
    phone: "",
    sampleDate: new Date().toISOString().slice(0, 10),
  });

  const [selectedPatientId, setSelectedPatientId] = useState(null);

  useEffect(() => {
    if (!selectedImage) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(selectedImage);
    setPreview(url);

    return () => URL.revokeObjectURL(url);
  }, [selectedImage]);

  const updateForm = (field, value) => {
    setForm((prev) => ({
      ...prev,
      [field]: value,
    }));
    setAuthError("");
  };

  const updatePatientInfo = (field, value) => {
    setPatientInfo((prev) => ({ ...prev, [field]: value }));
    setAnalysisMessage("");
  };

  const handleAuth = (event) => {
    event.preventDefault();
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

    const authenticate = async () => {
      try {
        const endpoint =
          authMode === "register"
            ? "http://127.0.0.1:8000/api/auth/register"
            : "http://127.0.0.1:8000/api/auth/login";

        const payload =
          authMode === "register"
            ? {
                full_name: form.name.trim(),
                email: form.email.trim(),
                password: form.password,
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

        const data = await response.json();

        if (!response.ok) {
          setAuthError(data.detail || "Không thể xác thực tài khoản.");
          return;
        }

        const authenticatedAccount = {
          name: data.user.full_name,
          email: data.user.email,
          role: data.user.Role || data.user.role || "User",
          user_id: data.user.UserID || data.user.user_id,
        };

        localStorage.setItem(STORAGE_KEY, JSON.stringify(authenticatedAccount));
        localStorage.setItem("malaria_ai_token", data.access_token);
        setAccount(authenticatedAccount);
        setActivePage("dashboard");

        setForm({
          name: "",
          email: "",
          password: "",
          confirmPassword: "",
        });
      } catch {
        setAuthError("Không thể kết nối đến backend FastAPI.");
      }
    };

    authenticate();
  };

  const handleLogout = () => {
    localStorage.removeItem(STORAGE_KEY);
    localStorage.removeItem("malaria_ai_token");
    setAccount(null);
    setActivePage("dashboard");
    setSelectedImage(null);
    setPatientInfo({
      code: "",
      name: "",
      age: "",
      gender: "",
      phone: "",
      sampleDate: new Date().toISOString().slice(0, 10),
    });
    setAnalysisMessage("");
    setAnalysisResult(null);
    setIsAnalyzing(false);
    setSelectedPatientId(null);
  };

  const handleImage = (event) => {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedTypes = ["image/jpeg", "image/png", "image/webp"];

    if (!allowedTypes.includes(file.type)) {
      setAnalysisMessage("File không hợp lệ. Chỉ hỗ trợ JPG, JPEG, PNG hoặc WEBP.");
      event.target.value = "";
      setSelectedImage(null);
      setAnalysisResult(null);
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setAnalysisMessage("Dung lượng ảnh không được vượt quá 10 MB.");
      event.target.value = "";
      setSelectedImage(null);
      setAnalysisResult(null);
      return;
    }

    setSelectedImage(file);
    setAnalysisMessage("");
    setAnalysisResult(null);
  };

  const handleAnalyze = async () => {
    if (isAnalyzing) return;

    if (!patientInfo.code.trim()) {
      setAnalysisMessage("Vui lòng nhập mã bệnh nhân.");
      return;
    }

    if (!patientInfo.name.trim()) {
      setAnalysisMessage("Vui lòng nhập họ tên người được lấy mẫu máu.");
      return;
    }

    if (!patientInfo.age || Number(patientInfo.age) < 0) {
      setAnalysisMessage("Vui lòng nhập tuổi hợp lệ của bệnh nhân.");
      return;
    }

    if (!patientInfo.gender) {
      setAnalysisMessage("Vui lòng chọn giới tính của bệnh nhân.");
      return;
    }

    if (!patientInfo.sampleDate) {
      setAnalysisMessage("Vui lòng chọn ngày lấy mẫu máu.");
      return;
    }

    if (!selectedImage) {
      setAnalysisMessage("Vui lòng tải hình ảnh tế bào máu lên trước.");
      return;
    }

    const token = localStorage.getItem("malaria_ai_token");
    if (!token) {
      setAnalysisMessage("Phiên đăng nhập không hợp lệ. Vui lòng đăng nhập lại.");
      return;
    }

    setIsAnalyzing(true);
    setAnalysisResult(null);
    setAnalysisMessage("Đang phân tích ảnh...");

    try {
      const statusResponse = await fetch("http://127.0.0.1:8000/api/ai/status", {
        headers: { Authorization: `Bearer ${token}` },
      });

      if (!statusResponse.ok) {
        if (statusResponse.status === 401) {
          throw new Error("Phiên đăng nhập không hợp lệ hoặc đã hết hạn (401).");
        }
        if (statusResponse.status === 403) {
          throw new Error("Tài khoản không có quyền truy cập thống kê (403).");
        }
        if (statusResponse.status === 404) {
          throw new Error("Không tìm thấy endpoint thống kê (404).");
        }
        if (statusResponse.status >= 500) {
          throw new Error("Backend hoặc SQL Server gặp lỗi máy chủ (500).");
        }
        throw new Error(statusData?.detail || `Không thể kiểm tra trạng thái mô hình AI (${statusResponse.status}).`);
      }

      const statusData = await statusResponse.json().catch(() => null);
      if (!statusData?.checkpoint_available) {
        throw new Error("AI chưa tải được mô hình. Hãy kiểm tra checkpoint MobileNetV2.");
      }

      const formData = new FormData();
      formData.append("file", selectedImage);
      formData.append("patient_code", patientInfo.code.trim());
      formData.append("patient_name", patientInfo.name.trim());
      formData.append("patient_age", String(Number(patientInfo.age)));
      formData.append("patient_gender", patientInfo.gender);
      formData.append("sample_date", patientInfo.sampleDate);
      if (selectedPatientId) formData.append("patient_id", String(selectedPatientId));

      const response = await fetch("http://127.0.0.1:8000/api/ai/predict", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });

      const data = await response.json().catch(() => null);

      if (!response.ok) {
        const detail = data?.detail;
        const message = typeof detail === "string"
          ? detail
          : "API dự đoán không thể xử lý ảnh.";

        if (response.status === 401) {
          throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
        }
        if (response.status === 413) {
          throw new Error("Ảnh vượt quá dung lượng 10 MB.");
        }
        if (response.status === 400) {
          throw new Error(message);
        }
        throw new Error(message);
      }

      setAnalysisResult(data);
      setAnalysisMessage(
        data?.saved_to_history
          ? "Phân tích AI thành công và đã lưu vào lịch sử."
          : "Phân tích AI thành công."
      );
    } catch (error) {
      if (error instanceof TypeError) {
        setAnalysisMessage("Không thể kết nối backend FastAPI. Hãy kiểm tra backend đang chạy.");
      } else {
        setAnalysisMessage(error.message || "Không thể thực hiện phân tích AI.");
      }
      setAnalysisResult(null);
    } finally {
      setIsAnalyzing(false);
    }
  };

  useEffect(() => {
    const token = localStorage.getItem("malaria_ai_token");
    if (!token) return;

    fetch("http://127.0.0.1:8000/api/auth/me", {
      headers: { Authorization: `Bearer ${token}` },
      cache: "no-store",
    }).then(async (response) => {
      if (!response.ok) return;
      const data = await response.json();
      const user = data?.user;
      if (!user) return;
      setAccount((current) => {
        const next = {
          ...(current || {}),
          name: user.full_name || current?.name,
          email: user.email || current?.email,
          role: user.Role || user.role || "User",
          user_id: user.UserID || user.user_id,
        };
        localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
        return next;
      });
    }).catch(() => {});
  }, []);

  if (!account) {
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

            <div className="auth-form-heading">
              <span>CHÀO MỪNG ĐẾN VỚI HỆ THỐNG</span>

              <h2>
                {authMode === "login"
                  ? "Đăng nhập tài khoản"
                  : "Tạo tài khoản mới"}
              </h2>

              <p>
                {authMode === "login"
                  ? "Đăng nhập để truy cập hệ thống phân tích hình ảnh AI."
                  : "Đăng ký để bắt đầu sử dụng hệ thống."}
              </p>
            </div>

            <div className="auth-tabs">
              <button
                type="button"
                className={authMode === "login" ? "active" : ""}
                onClick={() => {
                  setAuthMode("login");
                  setAuthError("");
                }}
              >
                Đăng nhập
              </button>

              <button
                type="button"
                className={authMode === "register" ? "active" : ""}
                onClick={() => {
                  setAuthMode("register");
                  setAuthError("");
                }}
              >
                Đăng ký
              </button>
            </div>

            <form onSubmit={handleAuth} className="auth-form">
              {authMode === "register" && (
                <div className="form-group">
                  <label>Họ và tên</label>
                  <div className="input-wrapper">
                    <User size={19} />
                    <input
                      type="text"
                      placeholder="Nhập họ và tên"
                      value={form.name}
                      onChange={(e) =>
                        updateForm("name", e.target.value)
                      }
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
                    value={form.email}
                    onChange={(e) =>
                      updateForm("email", e.target.value)
                    }
                    required
                  />
                </div>
              </div>

              <div className="form-group">
                <label>Mật khẩu</label>

                <div className="input-wrapper">
                  <LockKeyhole size={19} />

                  <input
                    type={showPassword ? "text" : "password"}
                    placeholder="Nhập mật khẩu"
                    value={form.password}
                    onChange={(e) =>
                      updateForm("password", e.target.value)
                    }
                    required
                  />

                  <button
                    type="button"
                    className="password-toggle"
                    onClick={() => setShowPassword(!showPassword)}
                  >
                    {showPassword ? (
                      <EyeOff size={18} />
                    ) : (
                      <Eye size={18} />
                    )}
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
                      onChange={(e) =>
                        updateForm("confirmPassword", e.target.value)
                      }
                      required
                    />
                  </div>
                </div>
              )}

              {authError && (
                <div className="auth-error">{authError}</div>
              )}

              <button type="submit" className="auth-submit">
                {authMode === "login"
                  ? "Đăng nhập vào hệ thống"
                  : "Tạo tài khoản"}
                <ArrowRight size={19} />
              </button>
            </form>

            <div className="auth-demo-note">
              <Info size={18} />
              <p>
                Phiên bản đã kết nối SQL Server. Thông tin tài khoản
                được xác thực qua backend FastAPI.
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

  const renderPage = () => {
    switch (activePage) {
      case "analysis":
        return (
          <AnalysisPage
            selectedImage={selectedImage}
            preview={preview}
            handleImage={handleImage}
            handleAnalyze={handleAnalyze}
            analysisMessage={analysisMessage}
            analysisResult={analysisResult}
            isAnalyzing={isAnalyzing}
            patientInfo={patientInfo}
            updatePatientInfo={updatePatientInfo}
            clearImage={() => {
              setSelectedImage(null);
              setAnalysisMessage("");
              setAnalysisResult(null);
              setIsAnalyzing(false);
            }}
            selectedPatientId={selectedPatientId}
            setSelectedPatientId={setSelectedPatientId}
            goToPatients={() => setActivePage("patients")}
          />
        );

      case "history":
        return <HistoryPageV2 goToPatient={(patientId) => setActivePage("patients")} />;

      case "statistics":
        return <StatisticsPage />;

      case "settings":
        return <SettingsView account={account} setAccount={setAccount} onLogout={handleLogout} />;

      case "assistant":
        return <AIChat account={account} analysisResult={analysisResult} />;

      case "patients":
        return <Patients goToAnalysis={(patient) => {
          setSelectedPatientId(patient.patient_id);
          const birth = patient.date_of_birth ? new Date(patient.date_of_birth) : null;
          const age = birth ? Math.max(0, new Date().getFullYear() - birth.getFullYear()) : "";
          setPatientInfo((prev) => ({ ...prev, code: patient.patient_code, name: patient.full_name, age: age ? String(age) : "", gender: patient.gender || "" }));
          setActivePage("analysis");
        }} />;

      case "evaluation":
        return <ModelEvaluation />;

      case "admin":
        if (String(account?.role || "User").toLowerCase() !== "admin") {
          return (
            <div className="admin-access-denied">
              <ShieldCheck size={32} />
              <h2>Không có quyền truy cập</h2>
              <p>Chỉ tài khoản Admin mới được vào khu vực quản trị.</p>
              <button onClick={() => setActivePage("dashboard")}>Quay lại Tổng quan</button>
            </div>
          );
        }
        return <AdminDashboard account={account} onBack={() => setActivePage("dashboard")} />;

      default:
        return (
          <Dashboard
            account={account}
            goToAnalysis={() => setActivePage("analysis")}
            goToHistory={() => setActivePage("history")}
          />
        );
    }
  };

  return (
    <div className="dashboard-layout">
      {activePage !== "admin" && (
        <aside className={`sidebar ${sidebarOpen ? "" : "collapsed"}`}>
          <div className="sidebar-brand">
            <div className="sidebar-brand-icon">
              <Microscope size={25} />
            </div>

            {sidebarOpen && (
              <div>
                <strong>MALARIA AI</strong>
                <small>VISION PLATFORM</small>
              </div>
            )}
          </div>

          <div className="sidebar-section-title">
            {sidebarOpen ? "HỆ THỐNG" : "•••"}
          </div>

          <nav className="sidebar-nav">
            {navigation.filter((item) => !item.adminOnly || String(account?.role || "").toLowerCase() === "admin").map((item) => {
              const Icon = item.icon;

              return (
                <button
                  key={item.id}
                  className={
                    activePage === item.id ? "nav-item active" : "nav-item"
                  }
                  onClick={() => setActivePage(item.id)}
                  title={item.label}
                >
                  <Icon size={20} />
                  {sidebarOpen && <span>{item.label}</span>}
                </button>
              );
            })}
          </nav>

          <div className="sidebar-bottom">
            <div className="sidebar-help">
              <ShieldCheck size={20} />
              {sidebarOpen && (
                <div>
                  <strong>Research System</strong>
                  <small>Phiên bản đồ án</small>
                </div>
              )}
            </div>

            <button className="nav-item logout-item" onClick={handleLogout}>
              <LogOut size={20} />
              {sidebarOpen && <span>Đăng xuất</span>}
            </button>
          </div>
        </aside>
      )}

      <div className="main-layout">
        {activePage !== "admin" && (
          <header className="topbar">
            <div className="topbar-left">
              <button
                className="icon-button"
                onClick={() => setSidebarOpen(!sidebarOpen)}
              >
                <Menu size={23} />
              </button>

              <div className="breadcrumb">
                <span>Hệ thống</span>
                <span>/</span>
                <strong>
                  {navigation.find((item) => item.id === activePage)?.label}
                </strong>
              </div>
            </div>

            <div className="topbar-right">
              <div className="system-status">
                <span className="status-dot" />
                Giao diện đang hoạt động
              </div>

              <div className="topbar-user">
                <div className="user-avatar">
                  {account.name?.charAt(0).toUpperCase() || "U"}
                </div>

                <div className="user-info">
                  <strong>{account.name}</strong>
                  <small>{String(account?.role || "User").toLowerCase() === "admin" ? "Quản trị viên" : "Người dùng"}</small>
                </div>

                <ChevronDown size={17} />
              </div>
            </div>
          </header>
        )}

        <main className="main-content">
          <Suspense fallback={<div className="panel statistics-empty"><RefreshCw size={42} className="spin-icon" /><h3>Đang tải trang...</h3></div>}>
            {renderPage()}
          </Suspense>
        </main>
      </div>
    </div>
  );
}

function PageHeader({ eyebrow, title, description, actions = null }) {
  return (
    <div className="page-header">
      <div>
        <span className="page-eyebrow">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {actions && <div className="page-header-actions">{actions}</div>}
    </div>
  );
}

function StatCard({ icon: Icon, label, value, detail, tone = "blue" }) {
  return (
    <div className="stat-card">
      <div className={`stat-icon ${tone}`}>
        <Icon size={23} />
      </div>

      <div>
        <p>{label}</p>
        <h2>{value}</h2>
        <small>{detail}</small>
      </div>
    </div>
  );
}

function DashboardPage({ account, systemStatus, goToAnalysis }) {
  return (
    <>
      <PageHeader
        eyebrow="TRUNG TÂM ĐIỀU KHIỂN"
        title={`Xin chào, ${account.name}!`}
        description="Chào mừng bạn đến với hệ thống hỗ trợ phân tích hình ảnh tế bào máu bằng AI."
      />

      <div className="dashboard-banner">
        <div>
          <span className="banner-badge">
            <BrainCircuit size={16} />
            ARTIFICIAL INTELLIGENCE
          </span>

          <h2>
            Phân tích hình ảnh
            <br />
            tế bào máu bằng AI
          </h2>

          <p>
            Tải hình ảnh tế bào máu lên để chuẩn bị cho quá trình
            phân tích bằng mô hình Deep Learning.
          </p>

          <button onClick={goToAnalysis} className="banner-button">
            Bắt đầu phân tích
            <ArrowRight size={18} />
          </button>
        </div>

        <div className="banner-illustration">
          <Microscope size={125} strokeWidth={1.3} />
        </div>
      </div>

      <div className="stats-grid">
        <StatCard
          icon={FileImage}
          label="Tổng ảnh đã phân tích"
          value="0"
          detail="Chưa có dữ liệu"
        />

        <StatCard
          icon={Activity}
          label="Phát hiện dấu hiệu nhiễm"
          value="0"
          detail="Chưa có kết quả AI"
          tone="red"
        />

        <StatCard
          icon={CheckCircle2}
          label="Không phát hiện dấu hiệu"
          value="0"
          detail="Chưa có kết quả AI"
          tone="green"
        />

        <StatCard
          icon={Clock3}
          label="Lượt phân tích hôm nay"
          value="0"
          detail="Chưa có dữ liệu"
          tone="purple"
        />
      </div>

      <div className="dashboard-columns">
        <div className="panel">
          <div className="panel-heading">
            <div>
              <h3>Phân tích gần đây</h3>
              <p>Lịch sử các hình ảnh đã được xử lý</p>
            </div>

            <History size={20} />
          </div>

          <div className="empty-state">
            <History size={44} />
            <h4>Chưa có lịch sử phân tích</h4>
            <p>
              Kết quả sẽ được hiển thị sau khi tích hợp AI và cơ sở dữ liệu.
            </p>
          </div>
        </div>

        <div className="panel">
          <div className="panel-heading">
            <div>
              <h3>Trạng thái hệ thống</h3>
              <p>Thông tin các thành phần</p>
            </div>

            <Settings size={20} />
          </div>

          <div className="service-list">
            <div className="service-row">
              <div className="service-icon green">
                <CheckCircle2 size={19} />
              </div>
              <div>
                <strong>Giao diện ReactJS</strong>
                <small>Đã khởi tạo</small>
              </div>
              <span className="service-badge ready">Sẵn sàng</span>
            </div>

            <div className="service-row">
              <div className="service-icon orange">
                <Database size={19} />
              </div>
              <div>
                <strong>SQL Server</strong>
                <small>Chưa kết nối</small>
              </div>
              <span className="service-badge pending">Chờ</span>
            </div>

            <div className="service-row">
              <div className="service-icon orange">
                <BrainCircuit size={19} />
              </div>
              <div>
                <strong>Mô hình AI</strong>
                <small>Chưa tích hợp</small>
              </div>
              <span className="service-badge pending">Chờ</span>
            </div>

            <div className="service-row">
              <div className="service-icon orange">
                <FlaskConical size={19} />
              </div>
              <div>
                <strong>Backend FastAPI</strong>
                <small>Chưa kết nối</small>
              </div>
              <span className="service-badge pending">Chờ</span>
            </div>
          </div>
        </div>
      </div>

      <div className="medical-disclaimer">
        <Info size={19} />
        <span>
          Hệ thống phục vụ nghiên cứu và học tập, không thay thế
          xét nghiệm hoặc chẩn đoán của nhân viên y tế.
        </span>
      </div>
    </>
  );
}

function AnalysisPage({
  selectedImage,
  preview,
  handleImage,
  handleAnalyze,
  analysisMessage,
  analysisResult,
  isAnalyzing,
  patientInfo,
  updatePatientInfo,
  clearImage,
  selectedPatientId,
  setSelectedPatientId,
  goToPatients,
}) {
  const [patientOptions, setPatientOptions] = useState([]);

  useEffect(() => {
    const token = localStorage.getItem("malaria_ai_token");
    if (!token) return;
    fetch("http://127.0.0.1:8000/api/patients?page_size=100&status=active", { headers: { Authorization: `Bearer ${token}` } })
      .then((response) => response.ok ? response.json() : null)
      .then((data) => setPatientOptions(data?.items || []))
      .catch(() => setPatientOptions([]));
  }, []);

  const choosePatient = (event) => {
    const id = event.target.value ? Number(event.target.value) : null;
    setSelectedPatientId(id);
    if (!id) return;
    const patient = patientOptions.find((item) => item.patient_id === id);
    if (!patient) return;
    updatePatientInfo("code", patient.patient_code);
    updatePatientInfo("name", patient.full_name);
    updatePatientInfo("gender", patient.gender || "");
    if (patient.date_of_birth) {
      const birth = new Date(patient.date_of_birth);
      updatePatientInfo("age", String(Math.max(0, new Date().getFullYear() - birth.getFullYear())));
    }
    updatePatientInfo("phone", patient.phone || "");
  };

  return (
    <>
      <PageHeader
        eyebrow="AI IMAGE ANALYSIS"
        title="Phân tích hình ảnh tế bào máu"
        description="Tải ảnh tế bào máu lên hệ thống để chuẩn bị phân tích bằng trí tuệ nhân tạo."
      />

      <div className="analysis-layout">
        <div className="panel upload-panel">
          <div className="panel-heading">
            <div>
              <h3>Tải hình ảnh</h3>
              <p>Chọn ảnh tế bào máu từ máy tính</p>
            </div>
            <ImagePlus size={21} />
          </div>

          <label className="upload-area">
            {preview ? (
              <img
                src={preview}
                alt="Ảnh tế bào máu đã chọn"
                className="uploaded-image"
              />
            ) : (
              <>
                <div className="upload-circle">
                  <CloudUpload size={38} />
                </div>

                <h3>Chọn hình ảnh để tải lên</h3>
                <p>Nhấn vào đây để chọn file từ máy tính</p>
                <span>JPG, JPEG, PNG, WEBP • Tối đa 10MB</span>
              </>
            )}

            <input
              type="file"
              accept=".jpg,.jpeg,.png,.webp"
              onChange={handleImage}
              hidden
            />
          </label>

          {selectedImage && (
            <div className="selected-file">
              <FileImage size={20} />

              <div>
                <strong>{selectedImage.name}</strong>
                <small>
                  {(selectedImage.size / 1024).toFixed(1)} KB
                </small>
              </div>

              <button onClick={clearImage} title="Xóa ảnh">
                <Trash2 size={18} />
              </button>
            </div>
          )}

          <button
            className="primary-button"
            onClick={handleAnalyze}
            disabled={isAnalyzing}
          >
            {isAnalyzing ? <RefreshCw size={20} className="spin-icon" /> : <BrainCircuit size={20} />}
            {isAnalyzing ? "Đang phân tích ảnh..." : "Phân tích bằng AI"}
            {!isAnalyzing && <ArrowRight size={18} />}
          </button>

          {analysisMessage && (
            <div className="analysis-notice">
              <Info size={19} />
              <span>{analysisMessage}</span>
            </div>
          )}
        </div>

        <div className="panel result-panel">
          <div className="panel-heading">
            <div>
              <h3>Kết quả phân tích</h3>
              <p>Kết quả dự đoán từ mô hình AI</p>
            </div>
            <Activity size={21} />
          </div>

          {analysisResult ? (
            <>
              <div className="ai-result-card">
                <span className="ai-result-label">Kết quả AI</span>
                <h3 className={analysisResult.predicted_label === "Parasitized" ? "ai-result-parasitized" : "ai-result-uninfected"}>
                  {analysisResult.predicted_label}
                </h3>
                <p>
                  {analysisResult.predicted_label === "Parasitized"
                    ? "Phát hiện dấu hiệu ký sinh trùng."
                    : "Không phát hiện dấu hiệu ký sinh trùng."}
                </p>
              </div>

              <div className="ai-probability-list">
                <div>
                  <div className="ai-probability-heading">
                    <span>Parasitized</span>
                    <strong>{(analysisResult.parasitized_probability * 100).toFixed(2)}%</strong>
                  </div>
                  <div className="ai-progress-track">
                    <div
                      className="ai-progress-parasitized"
                      style={{ width: `${analysisResult.parasitized_probability * 100}%` }}
                    />
                  </div>
                </div>

                <div>
                  <div className="ai-probability-heading">
                    <span>Uninfected</span>
                    <strong>{(analysisResult.uninfected_probability * 100).toFixed(2)}%</strong>
                  </div>
                  <div className="ai-progress-track">
                    <div
                      className="ai-progress-uninfected"
                      style={{ width: `${analysisResult.uninfected_probability * 100}%` }}
                    />
                  </div>
                </div>
              </div>

              <div className="result-information">
                <div>
                  <span>Trạng thái phân tích</span>
                  <strong>Phân tích AI thành công</strong>
                </div>
                <div>
                  <span>Mô hình</span>
                  <strong>{analysisResult.model_name || "MobileNetV2"}</strong>
                </div>
                <div>
                  <span>Kết quả dự đoán</span>
                  <strong>{analysisResult.predicted_label}</strong>
                </div>
              </div>

              <p className="ai-result-disclaimer">
                Kết quả chỉ dành cho một tế bào máu đơn lẻ và không thay thế xét nghiệm hay chẩn đoán y tế.
              </p>

              {analysisResult.history_id && <GradCAM analysisId={Number(analysisResult.history_id)} />}
            </>
          ) : (
            <>
              <div className="result-placeholder">
                <div className="result-placeholder-icon">
                  {isAnalyzing ? <RefreshCw size={55} className="spin-icon" /> : <BrainCircuit size={55} />}
                </div>

                <h3>{isAnalyzing ? "Đang phân tích ảnh..." : "Chưa có kết quả AI"}</h3>

                <p>
                  Tải ảnh một tế bào máu đơn lẻ, sau đó nhấn Phân tích bằng AI.
                  Không sử dụng ảnh tiêu bản nhiều tế bào để suy ra kết quả chẩn đoán.
                </p>

                <span className="waiting-badge">
                  <Clock3 size={16} />
                  {isAnalyzing ? "Đang chạy mô hình" : "Chờ kết quả mô hình"}
                </span>
              </div>

              <div className="result-information">
                <div>
                  <span>Trạng thái phân tích</span>
                  <strong>{isAnalyzing ? "Đang xử lý" : "Chưa thực hiện"}</strong>
                </div>
                <div>
                  <span>Mô hình</span>
                  <strong>MobileNetV2</strong>
                </div>
                <div>
                  <span>Kết quả dự đoán</span>
                  <strong>Chưa có dữ liệu</strong>
                </div>
              </div>
            </>
          )}
        </div>

        <div className="panel patient-panel">
          <div className="panel-heading">
            <div>
              <h3>Thông tin người được lấy mẫu máu</h3>
              <p>Nhập đầy đủ thông tin nhận diện và hồ sơ xét nghiệm sốt rét</p>
            </div>
            <User size={21} />
          </div>

          <div className="patient-form-grid">
            <div className="settings-field">
              <label>Mã bệnh nhân <span>*</span></label>
              <input
                value={patientInfo.code}
                onChange={(e) => updatePatientInfo("code", e.target.value)}
                placeholder="Ví dụ: BN-001"
              />
            </div>

            <div className="settings-field">
              <label>Họ và tên <span>*</span></label>
              <input
                value={patientInfo.name}
                onChange={(e) => updatePatientInfo("name", e.target.value)}
                placeholder="Nhập họ tên bệnh nhân"
              />
            </div>

            <div className="settings-field">
              <label>Tuổi <span>*</span></label>
              <input
                type="number"
                min="0"
                max="150"
                value={patientInfo.age}
                onChange={(e) => updatePatientInfo("age", e.target.value)}
                placeholder="Ví dụ: 30"
              />
            </div>

            <div className="settings-field">
              <label>Giới tính <span>*</span></label>
              <select
                value={patientInfo.gender}
                onChange={(e) => updatePatientInfo("gender", e.target.value)}
              >
                <option value="">Chọn giới tính</option>
                <option value="Nam">Nam</option>
                <option value="Nữ">Nữ</option>
                <option value="Khác">Khác</option>
              </select>
            </div>

            <div className="settings-field">
              <label>Số điện thoại</label>
              <input
                type="tel"
                value={patientInfo.phone}
                onChange={(e) => updatePatientInfo("phone", e.target.value)}
                placeholder="Nhập số điện thoại"
              />
            </div>

            <div className="settings-field">
              <label>Ngày lấy mẫu <span>*</span></label>
              <input
                type="date"
                value={patientInfo.sampleDate}
                onChange={(e) => updatePatientInfo("sampleDate", e.target.value)}
              />
            </div>
          </div>

          <div className="settings-field" style={{ marginBottom: "12px" }}>
            <label>Chọn hồ sơ bệnh nhân có sẵn</label>
            <select value={selectedPatientId || ""} onChange={choosePatient}>
              <option value="">Nhập thủ công / chưa liên kết hồ sơ</option>
              {patientOptions.map((patient) => (
                <option key={patient.patient_id} value={patient.patient_id}>{patient.patient_code} — {patient.full_name}</option>
              ))}
            </select>
            <button type="button" className="secondary-button" onClick={goToPatients} style={{ marginTop: "8px" }}>Thêm hoặc quản lý hồ sơ</button>
          </div>
        </div>
      </div>

      <div className="medical-disclaimer">
        <ShieldCheck size={19} />
        <span>
          Kết quả AI chỉ mang tính hỗ trợ nghiên cứu.
          Không sử dụng để tự chẩn đoán hoặc quyết định điều trị.
        </span>
      </div>
    </>
  );
}

function HistoryPage() {
  const [historyRows, setHistoryRows] = useState([]);
  const [historyLoading, setHistoryLoading] = useState(true);
  const [historyError, setHistoryError] = useState("");
  const [historySearch, setHistorySearch] = useState("");
  const [selectedHistory, setSelectedHistory] = useState(null);

  useEffect(() => {
    const loadHistory = async () => {
      setHistoryLoading(true);
      setHistoryError("");

      try {
        const token = localStorage.getItem("malaria_ai_token");
        if (!token) {
          setHistoryError("Vui lòng đăng nhập để xem lịch sử phân tích.");
          setHistoryRows([]);
          return;
        }

        const response = await fetch("http://127.0.0.1:8000/api/history", {
          headers: { Authorization: `Bearer ${token}` },
        });
        const data = await response.json().catch(() => null);

        if (!response.ok) {
          throw new Error(data?.detail || "Không thể tải lịch sử phân tích.");
        }

        setHistoryRows(Array.isArray(data?.history) ? data.history : []);
      } catch (error) {
        setHistoryError(
          error instanceof TypeError
            ? "Không thể kết nối backend FastAPI."
            : error.message
        );
        setHistoryRows([]);
      } finally {
        setHistoryLoading(false);
      }
    };

    loadHistory();
  }, []);

  const normalizedSearch = historySearch.trim().toLowerCase();
  const filteredRows = historyRows.filter((row) => {
    if (!normalizedSearch) return true;

    return [row.patient_code, row.patient_name]
      .filter(Boolean)
      .some((value) => String(value).toLowerCase().includes(normalizedSearch));
  });

  const formatDate = (value) => {
    if (!value) return "-";
    const date = new Date(value);
    return Number.isNaN(date.getTime())
      ? value
      : date.toLocaleString("vi-VN");
  };

  return (
    <>
      <PageHeader
        eyebrow="ANALYSIS HISTORY"
        title="Lịch sử phân tích"
        description="Quản lý và tra cứu các lần phân tích hình ảnh tế bào máu."
      />

      <div className="panel">
        <div className="history-toolbar">
          <h3>Danh sách phân tích</h3>

          <div className="search-field">
            <Search size={19} />
            <input
              placeholder="Tìm theo mã hoặc tên bệnh nhân..."
              value={historySearch}
              onChange={(event) => setHistorySearch(event.target.value)}
            />
          </div>
        </div>

        <div className="table-scroll">
          <table className="history-table">
            <thead>
              <tr>
                <th>STT</th>
                <th>Bệnh nhân</th>
                <th>Hình ảnh</th>
                <th>Ngày phân tích</th>
                <th>Kết quả</th>
                <th>Xác suất</th>
                <th>Thao tác</th>
              </tr>
            </thead>

            <tbody>
              {historyLoading ? (
                <tr>
                  <td colSpan="7">
                    <div className="empty-state">
                      <RefreshCw size={42} className="spin-icon" />
                      <h4>Đang tải lịch sử...</h4>
                    </div>
                  </td>
                </tr>
              ) : filteredRows.length === 0 ? (
                <tr>
                  <td colSpan="7">
                    <div className="empty-state">
                      <History size={42} />
                      <h4>Chưa có dữ liệu phân tích</h4>
                      <p>Chỉ hiển thị kết quả thật đã lưu trong SQL Server.</p>
                    </div>
                  </td>
                </tr>
              ) : (
                filteredRows.map((row, index) => (
                  <tr key={row.id}>
                    <td>{index + 1}</td>
                    <td>
                      <strong>{row.patient_name || "-"}</strong>
                      <small>{row.patient_code || "-"}</small>
                    </td>
                    <td>{row.filename || "-"}</td>
                    <td>{formatDate(row.created_at)}</td>
                    <td>
                      <span className={row.prediction === "Parasitized" ? "history-badge parasitized" : "history-badge uninfected"}>
                        {row.prediction || "-"}
                      </span>
                    </td>
                    <td>
                      {row.prediction === "Parasitized"
                        ? `${((row.parasitized_probability || 0) * 100).toFixed(2)}%`
                        : `${((row.uninfected_probability || 0) * 100).toFixed(2)}%`}
                    </td>
                    <td>
                      <button
                        className="history-detail-button"
                        onClick={() => setSelectedHistory(row)}
                        title="Xem chi tiết"
                      >
                        <Eye size={17} />
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {selectedHistory && (
        <div className="history-modal-backdrop" onClick={() => setSelectedHistory(null)}>
          <div className="history-modal" onClick={(event) => event.stopPropagation()}>
            <button className="history-modal-close" onClick={() => setSelectedHistory(null)}>
              <X size={20} />
            </button>
            <h3>Chi tiết phân tích</h3>

            <div className="history-detail-grid">
              <div><span>Mã bệnh nhân</span><strong>{selectedHistory.patient_code || "-"}</strong></div>
              <div><span>Họ tên</span><strong>{selectedHistory.patient_name || "-"}</strong></div>
              <div><span>Tuổi</span><strong>{selectedHistory.patient_age ?? "-"}</strong></div>
              <div><span>Giới tính</span><strong>{selectedHistory.patient_gender || "-"}</strong></div>
              <div><span>Tên ảnh</span><strong>{selectedHistory.filename || "-"}</strong></div>
              <div><span>Ngày giờ phân tích</span><strong>{formatDate(selectedHistory.created_at)}</strong></div>
              <div><span>Kết quả</span><strong>{selectedHistory.prediction || "-"}</strong></div>
              <div><span>Parasitized</span><strong>{(((selectedHistory.parasitized_probability || 0) * 100).toFixed(2))}%</strong></div>
              <div><span>Uninfected</span><strong>{(((selectedHistory.uninfected_probability || 0) * 100).toFixed(2))}%</strong></div>
              <div><span>Mô hình</span><strong>{selectedHistory.model_name || "MobileNetV2"}</strong></div>
            </div>

            <p className="ai-result-disclaimer">
              Kết quả chỉ dành cho ảnh một tế bào máu đơn lẻ và không thay thế xét nghiệm hay chẩn đoán y tế.
            </p>
          </div>
        </div>
      )}
    </>
  );
}

function StatisticsPage() {
  const [range, setRange] = useState("all");
  const [timeMode, setTimeMode] = useState("day");
  const [statistics, setStatistics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState("");
  const [exportMessage, setExportMessage] = useState("");
  const [exportFailed, setExportFailed] = useState(false);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  useEffect(() => {
    let cancelled = false;

    const loadStatistics = async () => {
      setLoading(true);
      setError("");

      try {
        const data = await getAdvancedStatistics({ range, dateFrom, dateTo });
        if (!cancelled) setStatistics(data);
      } catch (loadError) {
        if (!cancelled) {
          setError(loadError.message || "Không thể tải thống kê nâng cao.");
          setStatistics(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };

    loadStatistics();
    const interval = setInterval(loadStatistics, 15000);

    return () => {
      cancelled = true;
      clearInterval(interval);
    };
  }, [range, dateFrom, dateTo]);

  const handleExportStatistics = async (format) => {
    if (exporting) return;
    setExporting(format);
    setExportMessage("");
    setExportFailed(false);
    try {
      const filename = await downloadStatisticsReport(format, { range, dateFrom, dateTo, timeMode });
      setExportMessage(`Đã tải báo cáo ${filename}`);
    } catch (exportError) {
      setExportMessage(exportError.message || "Không thể xuất báo cáo thống kê.");
      setExportFailed(true);
    } finally {
      setExporting("");
    }
  };

  const total = statistics?.total_analyses || 0;
  const patientCount = statistics?.total_patients || 0;
  const parasitized = statistics?.parasitized || 0;
  const uninfected = statistics?.uninfected || 0;
  const parasitizedRate = statistics?.parasitized_rate || 0;
  const uninfectedRate = statistics?.uninfected_rate || 0;
  const averageConfidence = statistics?.average_confidence_percent;

  const timeSeries = timeMode === "month"
    ? (statistics?.by_month || [])
    : timeMode === "year"
      ? (statistics?.by_year || [])
      : (statistics?.by_day || []);

  const timeLabel = timeMode === "month"
    ? "tháng"
    : timeMode === "year"
      ? "năm"
      : "ngày";

  const maxTimeCount = Math.max(...timeSeries.map((item) => item.count), 1);

  const pieStyle = total
    ? { background: `conic-gradient(#d56a6a 0 ${parasitizedRate}%, #48a58e ${parasitizedRate}% 100%)` }
    : { background: "#edf2f4" };

  const rangeOptions = [
    ["today", "Hôm nay"],
    ["7d", "7 ngày"],
    ["30d", "30 ngày"],
    ["all", "Tất cả"],
  ];

  const timeOptions = [
    ["day", "Theo ngày"],
    ["month", "Theo tháng"],
    ["year", "Theo năm"],
  ];

  return (
    <>
      <PageHeader
        eyebrow="SYSTEM ANALYTICS"
        title="Thống kê hệ thống"
        description="Thống kê kết quả phân tích thực tế từ SQL Server theo tài khoản đang đăng nhập."
        actions={(
          <div className="statistics-export-actions">
            <button type="button" className="statistics-export-button" onClick={() => handleExportStatistics("pdf")} disabled={Boolean(exporting)}>
              <Download size={16} /> {exporting === "pdf" ? "Đang xuất PDF..." : "Xuất PDF"}
            </button>
            <button type="button" className="statistics-export-button excel" onClick={() => handleExportStatistics("excel")} disabled={Boolean(exporting)}>
              <Download size={16} /> {exporting === "excel" ? "Đang xuất Excel..." : "Xuất Excel"}
            </button>
          </div>
        )}
      />
      {exportMessage && <div className={`statistics-export-message ${exportFailed ? "error" : ""}`}>{exportFailed ? <Info size={17} /> : <CheckCircle2 size={17} />} <span>{exportMessage}</span></div>}

      <div className="statistics-toolbar">
        <div>
          <strong>Bộ lọc khoảng thời gian</strong>
          <p>Dữ liệu chỉ thuộc tài khoản đang đăng nhập</p>
        </div>
        <div className="statistics-range-buttons">
          {rangeOptions.map(([value, label]) => (
            <button
              key={value}
              type="button"
              className={range === value ? "active" : ""}
              onClick={() => setRange(value)}
              disabled={loading}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="statistics-time-toolbar">
        <div>
          <strong>Chế độ hiển thị</strong>
        </div>
        <div className="statistics-range-buttons" role="tablist" aria-label="Chế độ thống kê theo thời gian">
          {timeOptions.map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={timeMode === value}
              className={timeMode === value ? "active" : ""}
              onClick={() => setTimeMode(value)}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      <div className="statistics-custom-dates">
        <label> Từ ngày
          <input type="date" value={dateFrom} onChange={(event) => { setRange("all"); setDateFrom(event.target.value); }} />
        </label>
        <label> Đến ngày
          <input type="date" value={dateTo} onChange={(event) => { setRange("all"); setDateTo(event.target.value); }} />
        </label>
        {(dateFrom || dateTo) && (
          <button type="button" className="statistics-date-clear" onClick={() => { setDateFrom(""); setDateTo(""); }}>
            Xóa ngày
          </button>
        )}
      </div>

      {error ? (
        <div className="panel statistics-empty">
          <Info size={42} />
          <h3>Không thể tải thống kê</h3>
          <p>{error}</p>
        </div>
      ) : loading && !statistics ? (
        <div className="panel statistics-empty">
          <RefreshCw size={42} className="spin-icon" />
          <h3>Đang tải thống kê...</h3>
        </div>
      ) : (
        <>
          <div className="stats-grid statistics-summary-grid">
            <StatCard icon={FileImage} label="Tổng lượt phân tích" value={String(total)} detail={total ? "Dữ liệu thật" : "Chưa có dữ liệu"} />
            <StatCard icon={Users} label="Tổng số bệnh nhân" value={String(patientCount)} detail="Phân biệt theo hồ sơ hoặc mã bệnh nhân" tone="purple" />
            <StatCard icon={Activity} label="Parasitized" value={String(parasitized)} detail={`${parasitizedRate.toFixed(2)}% kết quả mô hình`} tone="red" />
            <StatCard icon={CheckCircle2} label="Uninfected" value={String(uninfected)} detail={`${uninfectedRate.toFixed(2)}% kết quả mô hình`} tone="green" />
            <StatCard icon={BarChart3} label="Điểm dự đoán trung bình" value={averageConfidence == null ? "—" : `${averageConfidence.toFixed(2)}%`} detail="Giá trị trung bình Confidence" tone="blue" />
            <StatCard icon={Users} label="Tỷ lệ kết quả dự đoán" value={`${parasitizedRate.toFixed(2)}% / ${uninfectedRate.toFixed(2)}%`} detail="Parasitized / Uninfected; không phải tỷ lệ bệnh thực tế" tone="red" />
          </div>

          {total === 0 ? (
            <div className="panel statistics-empty">
              <BarChart3 size={55} />
              <h3>Chưa có dữ liệu thống kê</h3>
              <p>Chưa có lượt phân tích thành công thuộc tài khoản trong khoảng thời gian đã chọn.</p>
            </div>
          ) : (
            <StatisticsCharts statistics={statistics} timeMode={timeMode} />
          )}

          {statistics?.disclaimer && (
            <div className="statistics-disclaimer">
              <Info size={18} />
              <span>{statistics.disclaimer}</span>
            </div>
          )}
        </>
      )}
    </>
  );
}

function SettingsPage({ account, setAccount, onLogout }) {
  const [activeSetting, setActiveSetting] = useState("account");
  const [passwordForm, setPasswordForm] = useState({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });
  const [systemInfo, setSystemInfo] = useState({
    checking: false,
    backend: false,
    database: false,
    ai: false,
  });
  const [saveMessage, setSaveMessage] = useState("");
  const [settings, setSettings] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("malaria_ai_settings")) || {
        name: account.name || "",
        email: account.email || "",
        notifications: true,
        analysisAlert: true,
        autoSave: true,
        compactMode: false,
        theme: "light",
        model: "MobileNetV2",
        confidence: "90",
      };
    } catch {
      return {
        name: account.name || "",
        email: account.email || "",
        notifications: true,
        analysisAlert: true,
        autoSave: true,
        compactMode: false,
        theme: "light",
        model: "MobileNetV2",
        confidence: "90",
      };
    }
  });

  const token = localStorage.getItem("malaria_ai_token");

  const updateSetting = (field, value) => {
    setSettings((prev) => ({ ...prev, [field]: value }));
    setSaveMessage("");

    if (field === "theme") {
      document.documentElement.dataset.theme = value;
    }
  };

  useEffect(() => {
    document.documentElement.dataset.theme = settings.theme;
    document.documentElement.dataset.compact = settings.compactMode ? "true" : "false";
  }, [settings.theme, settings.compactMode]);

  const saveSettings = async () => {
    localStorage.setItem("malaria_ai_settings", JSON.stringify(settings));

    const updatedAccount = {
      name: settings.name.trim() || account.name,
      email: settings.email.trim() || account.email,
    };

    try {
      if (token) {
        const response = await fetch("http://127.0.0.1:8000/api/auth/profile", {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ full_name: updatedAccount.name }),
        });

        if (response.ok) {
          const data = await response.json();
          updatedAccount.name = data.user.full_name;
          updatedAccount.email = data.user.email;
        }
      }

      localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedAccount));
      setAccount(updatedAccount);
      setSaveMessage("Đã lưu thay đổi thành công.");
    } catch {
      setSaveMessage("Đã lưu cài đặt trên thiết bị, nhưng chưa cập nhật được SQL Server.");
    }
  };

  const resetSettings = () => {
    const defaults = {
      name: account.name || "",
      email: account.email || "",
      notifications: true,
      analysisAlert: true,
      autoSave: true,
      compactMode: false,
      theme: "light",
      model: "MobileNetV2",
      confidence: "90",
    };

    setSettings(defaults);
    localStorage.setItem("malaria_ai_settings", JSON.stringify(defaults));
    document.documentElement.dataset.theme = "light";
    document.documentElement.dataset.compact = "false";
    setSaveMessage("Đã khôi phục cấu hình mặc định.");
  };

  const changePassword = async () => {
    if (!passwordForm.currentPassword || !passwordForm.newPassword) {
      setSaveMessage("Vui lòng nhập đầy đủ mật khẩu.");
      return;
    }

    if (passwordForm.newPassword.length < 8) {
      setSaveMessage("Mật khẩu mới phải có ít nhất 8 ký tự.");
      return;
    }

    if (passwordForm.newPassword !== passwordForm.confirmPassword) {
      setSaveMessage("Mật khẩu xác nhận không khớp.");
      return;
    }

    try {
      const response = await fetch("http://127.0.0.1:8000/api/auth/change-password", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          current_password: passwordForm.currentPassword,
          new_password: passwordForm.newPassword,
          confirm_new_password: passwordForm.confirmPassword,
        }),
      });
      const data = await response.json();

      setSaveMessage(response.ok ? data.message : data.detail);
      if (response.ok) {
        setPasswordForm({ currentPassword: "", newPassword: "", confirmPassword: "" });
      }
    } catch {
      setSaveMessage("Không thể kết nối đến backend.");
    }
  };

  const checkSystem = async () => {
    setSystemInfo((prev) => ({ ...prev, checking: true }));

    let backend = false;
    let database = false;

    try {
      const health = await fetch("http://127.0.0.1:8000/api/health");
      backend = health.ok;

      if (backend) {
        const db = await fetch("http://127.0.0.1:8000/api/test-db");
        database = db.ok;
      }
    } catch {
      backend = false;
    }

    setSystemInfo({ checking: false, backend, database });
  };

  const clearAnalysisData = async () => {
    if (!window.confirm("Bạn có chắc muốn xóa toàn bộ lịch sử phân tích?")) return;

    try {
      const response = await fetch("http://127.0.0.1:8000/api/history", {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      const data = await response.json();
      setSaveMessage(response.ok ? data.message : data.detail);
    } catch {
      setSaveMessage("Không thể xóa dữ liệu phân tích.");
    }
  };

  const settingItems = [
    { id: "account", label: "Tài khoản", icon: User },
    { id: "ai", label: "Phân tích AI", icon: BrainCircuit },
    { id: "security", label: "Bảo mật", icon: ShieldCheck },
    { id: "interface", label: "Giao diện", icon: Palette },
    { id: "system", label: "Hệ thống", icon: Database },
  ];

  return (
    <>
      <PageHeader
        eyebrow="SYSTEM SETTINGS"
        title="Cài đặt"
        description="Quản lý tài khoản, bảo mật, phân tích AI, giao diện và trạng thái hệ thống."
      />

      <div className="settings-layout">
        <aside className="settings-menu">
          {settingItems.map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                className={`settings-menu-item ${activeSetting === item.id ? "active" : ""}`}
                onClick={() => {
                  setActiveSetting(item.id);
                  setSaveMessage("");
                }}
              >
                <Icon size={19} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </aside>

        <div className="settings-main">
          {activeSetting === "account" && (
            <section className="settings-card">
              <div className="settings-card-heading">
                <div><h3>Thông tin tài khoản</h3><p>Xem và cập nhật thông tin cá nhân</p></div>
                <div className="settings-avatar">{settings.name?.charAt(0).toUpperCase() || "U"}</div>
              </div>
              <div className="settings-form-grid">
                <div className="settings-field"><label>Họ và tên</label><input value={settings.name} onChange={(e) => updateSetting("name", e.target.value)} /></div>
                <div className="settings-field"><label>Email</label><input type="email" value={settings.email} readOnly /></div>
              </div>
            </section>
          )}

          {activeSetting === "ai" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Cấu hình phân tích AI</h3><p>Chọn mô hình, ngưỡng cảnh báo và lưu kết quả</p></div><BrainCircuit size={22} /></div>
              <div className="settings-form-grid">
                <div className="settings-field"><label>Mô hình AI</label><select value={settings.model} onChange={(e) => updateSetting("model", e.target.value)}><option value="MobileNetV2">MobileNetV2</option><option value="Custom CNN">Custom CNN</option><option value="EfficientNet">EfficientNet</option></select></div>
                <div className="settings-field"><label>Ngưỡng cảnh báo</label><select value={settings.confidence} onChange={(e) => updateSetting("confidence", e.target.value)}><option value="80">80%</option><option value="90">90%</option><option value="95">95%</option></select></div>
              </div>
              <div className="setting-toggle-row"><div><strong>Tự động lưu kết quả</strong><span>Lưu kết quả vào SQL Server</span></div><label className="switch"><input type="checkbox" checked={settings.autoSave} onChange={(e) => updateSetting("autoSave", e.target.checked)} /><span /></label></div>
            </section>
          )}

          {activeSetting === "security" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Bảo mật tài khoản</h3><p>Đổi mật khẩu và quản lý phiên đăng nhập</p></div><KeyRound size={22} /></div>
              <div className="settings-form-grid">
                <div className="settings-field"><label>Mật khẩu hiện tại</label><input type="password" value={passwordForm.currentPassword} onChange={(e) => setPasswordForm({ ...passwordForm, currentPassword: e.target.value })} /></div>
                <div className="settings-field"><label>Mật khẩu mới</label><input type="password" value={passwordForm.newPassword} onChange={(e) => setPasswordForm({ ...passwordForm, newPassword: e.target.value })} /></div>
                <div className="settings-field"><label>Xác nhận mật khẩu mới</label><input type="password" value={passwordForm.confirmPassword} onChange={(e) => setPasswordForm({ ...passwordForm, confirmPassword: e.target.value })} /></div>
              </div>
              <div className="settings-actions security-actions"><button className="settings-reset-button" onClick={onLogout}><LogOut size={17} /> Đăng xuất</button><button className="settings-save-button" onClick={changePassword}><KeyRound size={17} /> Đổi mật khẩu</button></div>
            </section>
          )}

          {activeSetting === "interface" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Giao diện</h3><p>Tùy chỉnh chế độ hiển thị</p></div><Palette size={22} /></div>
              <div className="settings-form-grid">
                <button type="button" className={`theme-option ${settings.theme === "light" ? "active" : ""}`} onClick={() => updateSetting("theme", "light")}><Sun size={20} /><span>Chế độ sáng</span></button>
                <button type="button" className={`theme-option ${settings.theme === "dark" ? "active" : ""}`} onClick={() => updateSetting("theme", "dark")}><Moon size={20} /><span>Chế độ tối</span></button>
              </div>
              <div className="setting-toggle-row"><div><strong>Thông báo hệ thống</strong><span>Bật hoặc tắt thông báo trạng thái</span></div><label className="switch"><input type="checkbox" checked={settings.notifications} onChange={(e) => updateSetting("notifications", e.target.checked)} /><span /></label></div>
              <div className="setting-toggle-row"><div><strong>Cảnh báo sau phân tích</strong><span>Hiển thị lời nhắc sau khi nhận kết quả</span></div><label className="switch"><input type="checkbox" checked={settings.analysisAlert} onChange={(e) => updateSetting("analysisAlert", e.target.checked)} /><span /></label></div>
              <div className="setting-toggle-row"><div><strong>Thu gọn menu</strong><span>Hiển thị thanh điều hướng ở dạng tối giản</span></div><label className="switch"><input type="checkbox" checked={settings.compactMode} onChange={(e) => updateSetting("compactMode", e.target.checked)} /><span /></label></div>
            </section>
          )}

          {activeSetting === "system" && (
            <section className="settings-card">
              <div className="settings-card-heading"><div><h3>Trạng thái và dữ liệu hệ thống</h3><p>Kiểm tra dịch vụ và quản lý dữ liệu phân tích</p></div><RefreshCw size={22} /></div>
              <div className="system-status-grid">
                <div><span>FastAPI</span><strong className={systemInfo.backend ? "status-ok" : "status-off"}>{systemInfo.backend ? "Đã kết nối" : "Chưa kiểm tra"}</strong></div>
                <div><span>SQL Server</span><strong className={systemInfo.database ? "status-ok" : "status-off"}>{systemInfo.database ? "Đã kết nối" : "Chưa kiểm tra"}</strong></div>
              </div>
              <div className="settings-actions system-actions"><button className="settings-reset-button" onClick={checkSystem}><RefreshCw size={17} /> {systemInfo.checking ? "Đang kiểm tra..." : "Kiểm tra hệ thống"}</button><button className="danger-button" onClick={clearAnalysisData}><Trash2 size={17} /> Xóa dữ liệu phân tích</button></div>
            </section>
          )}

          {saveMessage && <div className="settings-save-message"><CheckCircle2 size={18} />{saveMessage}</div>}

          {activeSetting !== "security" && activeSetting !== "system" && (
            <div className="settings-actions"><button className="settings-reset-button" onClick={resetSettings}>Khôi phục mặc định</button><button className="settings-save-button" onClick={saveSettings}><CheckCircle2 size={18} /> Lưu thay đổi</button></div>
          )}
        </div>
      </div>
    </>
  );
}

export default App;