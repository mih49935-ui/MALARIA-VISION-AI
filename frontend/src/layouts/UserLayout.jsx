import { apiFetch } from "../services/apiFetch.js";
import { lazy, Suspense, useEffect, useMemo, useState } from "react";
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  ClipboardList,
  History,
  Home,
  MessageSquare,
  Microscope,
  RefreshCw,
  Settings,
  UserRound,
  Users,
} from "lucide-react";
import { useAuth } from "../useAuth.js";
import { API_BASE } from "../roleUtils.js";
import SharedSidebar from "../components/SharedSidebar.jsx";
import SharedHeader from "../components/SharedHeader.jsx";
import { useMessagingBadge } from "../useMessagingPoll.js";
import "./RoleLayouts.css";

const AnalysisPage = lazy(() => import("../components/AnalysisPage.jsx"));
const AnalysisResultsView = lazy(() => import("../components/AnalysisPage.jsx")
  .then((module) => ({ default: module.AnalysisResultsView })));
const StatisticsPage = lazy(() => import("../components/StatisticsPage.jsx"));
const MessagingPage = lazy(() => import("../MessagingPage.jsx"));
const Dashboard = lazy(() => import("../Dashboard.jsx"));
const HistoryPageV2 = lazy(() => import("../History.jsx"));
const AIChat = lazy(() => import("../AIChat.jsx"));
const ModelEvaluation = lazy(() => import("../ModelEvaluation.jsx"));
const SettingsView = lazy(() => import("../SettingsView.jsx"));
const UserDoctors = lazy(() => import("../UserDoctors.jsx"));
const UserReviewRequests = lazy(() => import("../UserReviewRequests.jsx"));
const NotificationInbox = lazy(() => import("../components/NotificationInbox.jsx"));

const userItems = [
  { id: "dashboard", path: "/user/dashboard", label: "Tổng quan", icon: Home },
  { id: "analysis", path: "/user/analysis", label: "Phân tích ảnh tế bào máu", icon: Microscope },
  { id: "results", path: "/user/results", label: "Kết quả phân tích", icon: Activity },
  { id: "history", path: "/user/history", label: "Lịch sử phân tích", icon: History },
  { id: "statistics", path: "/user/statistics", label: "Thống kê", icon: BarChart3 },
  { id: "doctors", path: "/user/doctors", label: "Tìm bác sĩ", icon: Users },
  { id: "review-requests", path: "/user/review-requests", label: "Yêu cầu bác sĩ xem xét", icon: ClipboardList },
  { id: "consultations", path: "/user/consultations", label: "Hỏi đáp với bác sĩ", icon: MessageSquare },
  { id: "assistant", path: "/user/assistant", label: "Trợ lý AI", icon: Bot },
  { id: "evaluation", path: "/user/evaluation", label: "Đánh giá mô hình AI", icon: BarChart3 },
  { id: "notifications", path: "/user/notifications", label: "Thông báo", icon: Bell },
  { id: "profile", path: "/user/profile", label: "Tài khoản cá nhân", icon: UserRound },
  { id: "settings", path: "/user/settings", label: "Cài đặt", icon: Settings },
];

const pathToPage = {
  "/user": "dashboard",
  "/user/": "dashboard",
  "/user/dashboard": "dashboard",
  "/user/analysis": "analysis",
  "/user/results": "results",
  "/user/history": "history",
  "/user/statistics": "statistics",
  "/user/review-requests": "review-requests",
  "/user/consultations": "consultations",
  "/user/assistant": "assistant",
  "/user/evaluation": "evaluation",
  "/user/notifications": "notifications",
  "/user/profile": "profile",
  "/user/settings": "settings",
  "/user/doctors": "doctors",
};

export default function UserLayout({ currentPath, onNavigate, theme, onToggleTheme }) {
  const { account, logout, updateAccount } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const [selectedImage, setSelectedImage] = useState(null);
  const [preview, setPreview] = useState("");
  const [analysisMessage, setAnalysisMessage] = useState("");
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [unread, setUnread] = useState(0);
  const normalizedPath = currentPath.toLowerCase();
  const consultationId = /^\/user\/consultations\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const analysisId = /^\/user\/history\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const reviewId = /^\/user\/review-requests\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const activeId = useMemo(() => consultationId ? "consultations" : analysisId ? "history" : reviewId ? "review-requests" :
    pathToPage[normalizedPath] || "notfound", [normalizedPath, consultationId, analysisId, reviewId]);
  const activeItem = userItems.find((item) => item.id === activeId);
  useMessagingBadge("user", activeId !== "consultations", setUnread);

  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  const selectImage = (file) => {
    setSelectedImage(file);
    setPreview(file ? URL.createObjectURL(file) : "");
  };

  const handleImage = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const allowedTypes = ["image/jpeg", "image/png", "image/webp"];
    if (!allowedTypes.includes(file.type)) {
      setAnalysisMessage("File không hợp lệ. Chỉ hỗ trợ JPG, JPEG, PNG hoặc WEBP.");
      event.target.value = "";
      selectImage(null);
      setAnalysisResult(null);
      return;
    }

    if (file.size > 10 * 1024 * 1024) {
      setAnalysisMessage("Dung lượng ảnh không được vượt quá 10 MB.");
      event.target.value = "";
      selectImage(null);
      setAnalysisResult(null);
      return;
    }

    selectImage(file);
    setAnalysisMessage("");
    setAnalysisResult(null);
  };

  const handleAnalyze = async () => {
    if (isAnalyzing) return;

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
      const statusResponse = await apiFetch(`${API_BASE}/api/ai/status`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const statusData = await statusResponse.json().catch(() => null);

      if (!statusResponse.ok) {
        if (statusResponse.status === 401) {
          throw new Error("Phiên đăng nhập không hợp lệ hoặc đã hết hạn (401).");
        }
        throw new Error(statusData?.detail || `Không thể kiểm tra trạng thái mô hình AI (${statusResponse.status}).`);
      }

      if (!statusData?.checkpoint_available) {
        throw new Error("AI chưa tải được mô hình. Hãy kiểm tra checkpoint MobileNetV2.");
      }

      const formData = new FormData();
      formData.append("file", selectedImage);

      const response = await apiFetch(`${API_BASE}/api/ai/predict`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
        body: formData,
      });

      const data = await response.json().catch(() => null);
      if (!response.ok) {
        if (response.status === 401) {
          throw new Error("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.");
        }
        if (response.status === 413) {
          throw new Error("Ảnh vượt quá dung lượng 10 MB.");
        }
        const detail = data?.detail;
        throw new Error(typeof detail === "string" ? detail : "API dự đoán không thể xử lý ảnh.");
      }

      setAnalysisResult(data);
      setAnalysisMessage(
        data?.saved_to_history ? "Phân tích AI thành công và đã lưu vào lịch sử." : "Phân tích AI thành công."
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


  const renderPage = () => {
    switch (activeId) {
      case "dashboard":
        return (
          <Dashboard
            account={account}
            goToAnalysis={() => onNavigate("/user/analysis")}
            goToHistory={() => onNavigate("/user/history")}
          />
        );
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
            clearImage={() => {
              selectImage(null);
              setAnalysisMessage("");
              setAnalysisResult(null);
            }}
          />
        );
      case "results":
        return (
          <AnalysisResultsView
            analysisResult={analysisResult}
            goToAnalysis={() => onNavigate("/user/analysis")}
            goToHistory={() => onNavigate("/user/history")}
          />
        );
      case "history":
        return <HistoryPageV2 key={analysisId || "history"} initialAnalysisId={analysisId} />;
      case "statistics":
        return <StatisticsPage />;
      case "assistant":
        return <AIChat account={account} analysisResult={analysisResult} />;
      case "evaluation":
        return <ModelEvaluation />;
      case "doctors":
        return <UserDoctors />;
      case "review-requests":
        return <UserReviewRequests key={reviewId || "requests"} initialRequestId={reviewId} onNavigate={onNavigate} />;
      case "consultations":
        return <MessagingPage key={consultationId || "list"} role="user" requestId={consultationId}
          onNavigate={onNavigate} onUnread={setUnread} />;
      case "notifications":
        return <NotificationInbox />;
      case "profile":
      case "settings":
        return (
          <SettingsView
            account={account}
            setAccount={updateAccount}
            onLogout={logout}
            initialTab={activeId === "profile" ? "account" : "interface"}
            roleMode="User"
            onThemeChange={(nextTheme) => onToggleTheme?.(nextTheme)}
          />
        );
      default:
        return (
          <div className="role-not-found">
            <h2>Không tìm thấy trang</h2>
            <p>Đường dẫn <code>{currentPath}</code> không thuộc danh sách chức năng Người dùng.</p>
            <button type="button" onClick={() => onNavigate("/user/dashboard")}>
              Về Dashboard Người dùng
            </button>
          </div>
        );
    }
  };

  return (
    <div className={activeId === "analysis" ? "dashboard-layout analysis-workspace" : "dashboard-layout"}>
      <SharedSidebar
        brandTitle="MALARIA AI"
        brandSubtitle="USER PORTAL"
        sectionTitle="HỆ THỐNG"
        roleBadge="USER"
        items={userItems.map((item) => item.id === "consultations" && unread ? { ...item, badge: unread } : item)}
        activeId={activeId}
        onSelect={(item) => onNavigate(item.path)}
        collapsed={!sidebarOpen}
        footerTitle="Research System"
        footerSubtitle="Phiên bản đồ án"
        onLogout={logout}
      />

      <div className="main-layout">
        <SharedHeader
          account={account}
          currentPath={currentPath}
          sectionLabel="Người dùng"
          pageLabel={activeItem?.label || "Không tìm thấy trang"}
          statusText="Giao diện đang hoạt động"
          theme={theme}
          onToggleTheme={onToggleTheme}
          onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        />

        <main className="main-content">
          <Suspense
            fallback={
              <div className="panel statistics-empty">
                <RefreshCw size={42} className="spin-icon" />
                <h3>Đang tải trang...</h3>
              </div>
            }
          >
            {renderPage()}
          </Suspense>
        </main>
      </div>
    </div>
  );
}
