import { apiFetch } from "../services/apiFetch.js";
import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Bell,
  ClipboardCheck,
  FileCheck2,
  FileSearch,
  Home,
  MessageSquare,
  RefreshCw,
  Settings,
  ShieldCheck,
  UserCheck,
  UserRound,
} from "lucide-react";
import { useAuth } from "../useAuth.js";
import { API_BASE } from "../roleUtils.js";
import { getDoctorVerification } from "../doctorVerification.js";
import SharedSidebar from "../components/SharedSidebar.jsx";
import SharedHeader from "../components/SharedHeader.jsx";
import { useMessagingBadge } from "../useMessagingPoll.js";
import FeaturePlaceholder from "../components/FeaturePlaceholder.jsx";
import DoctorDashboard from "../DoctorDashboard.jsx";
import "./RoleLayouts.css";

const DoctorProfile = lazy(() => import("../DoctorProfile.jsx"));
const NotificationInbox = lazy(() => import("../components/NotificationInbox.jsx"));
const DoctorSharedAnalyses = lazy(() => import("../DoctorSharedAnalyses.jsx"));
const SettingsView = lazy(() => import("../SettingsView.jsx"));
const DoctorReviewRequests = lazy(() => import("../DoctorReviewRequests.jsx"));
const DoctorReviewDetail = lazy(() => import("../DoctorReviewDetail.jsx"));
const MessagingPage = lazy(() => import("../MessagingPage.jsx"));
const DoctorProfessionalReviews = lazy(() => import("../DoctorProfessionalReviews.jsx"));

const pathToPage = {
  "/doctor": "dashboard",
  "/doctor/": "dashboard",
  "/doctor/dashboard": "dashboard",
  "/doctor/profile": "profile",
  "/doctor/verification": "verification",
  "/doctor/reviews": "reviews",
  "/doctor/shared-analyses": "shared-analyses",
  "/doctor/responses": "responses",
  "/doctor/consultations": "consultations",
  "/doctor/notifications": "notifications",
  "/doctor/account": "account",
  "/doctor/settings": "settings",
};

export default function DoctorLayout({ currentPath, onNavigate, theme, onToggleTheme }) {
  const { account, logout, updateAccount } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [overview, setOverview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const overviewRequest = useRef(null);

  const [unread, setUnread] = useState(0);
  const normalizedPath = currentPath.toLowerCase();
  const reviewId = /^\/doctor\/reviews\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const responseId = /^\/doctor\/responses\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const consultationId = /^\/doctor\/consultations\/([1-9]\d*)\/?$/.exec(normalizedPath)?.[1];
  const activeId = useMemo(() => consultationId ? "consultations" : reviewId ? "reviews" : responseId ? "responses" :
    pathToPage[normalizedPath] || "notfound", [normalizedPath, reviewId, responseId, consultationId]);

  const loadOverview = useCallback(async (quiet = false) => {
    const token = localStorage.getItem("malaria_ai_token");
    if (!token || (quiet && overviewRequest.current)) return;
    overviewRequest.current?.abort();
    const request = new AbortController();
    overviewRequest.current = request;
    if (!quiet) setLoading(true);
    try {
      const response = await apiFetch(`${API_BASE}/api/doctor/overview`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
        signal: request.signal,
      });
      if (request.signal.aborted) return;
      if (response.status === 401) {
        return;
      }
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        if (!request.signal.aborted && response.status === 403) setOverview({ verification: null });
        throw new Error(data?.detail || "Không thể tải thông tin không gian Bác sĩ.");
      }
      if (!request.signal.aborted) {
        setOverview(data);
        setError("");
      }
    } catch (err) {
      if (!request.signal.aborted) {
        setOverview(null);
        setError(err.message || "Không thể kết nối backend FastAPI.");
      }
    } finally {
      if (overviewRequest.current === request) {
        overviewRequest.current = null;
        if (!request.signal.aborted) setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const initial = window.setTimeout(loadOverview, 0);
    const refreshVisible = () => {
      if (!document.hidden) loadOverview(true);
    };
    window.addEventListener("focus", refreshVisible);
    document.addEventListener("visibilitychange", refreshVisible);
    const interval = window.setInterval(refreshVisible, 15000);
    return () => {
      window.removeEventListener("focus", refreshVisible);
      document.removeEventListener("visibilitychange", refreshVisible);
      window.clearTimeout(initial);
      window.clearInterval(interval);
      overviewRequest.current?.abort();
      overviewRequest.current = null;
    };
  }, [loadOverview]);

  const verification = overview?.verification;
  const status = getDoctorVerification(verification);
  const canReview = status.canAccess;
  useMessagingBadge("doctor", canReview && activeId !== "consultations", setUnread);

  const lockedDescription = !canReview ? status.lockReason : undefined;
  const doctorItems = [
    { id: "dashboard", path: "/doctor/dashboard", label: "Tổng quan", icon: Home },
    { id: "profile", path: "/doctor/profile", label: "Hồ sơ chuyên môn", icon: UserCheck },
    { id: "verification", path: "/doctor/verification", label: status.isDemo ? "Trạng thái xét duyệt" : "Trạng thái xác minh", icon: ShieldCheck },
    { id: "reviews", path: "/doctor/reviews", label: "Yêu cầu xem xét AI", icon: ClipboardCheck, badge: canReview ? undefined : "Khóa", muted: !canReview, description: lockedDescription },
    { id: "shared-analyses", path: "/doctor/shared-analyses", label: "Kết quả được chia sẻ", icon: FileSearch, badge: canReview ? undefined : "Khóa", muted: !canReview, description: lockedDescription },
    { id: "responses", path: "/doctor/responses", label: "Nhận xét chuyên môn", icon: FileCheck2, badge: canReview ? undefined : "Khóa", muted: !canReview, description: lockedDescription },
    { id: "consultations", path: "/doctor/consultations", label: "Hỏi đáp người dùng", icon: MessageSquare, badge: canReview ? unread || undefined : "Khóa", muted: !canReview, description: lockedDescription },
    { id: "notifications", path: "/doctor/notifications", label: "Thông báo", icon: Bell },
    { id: "account", path: "/doctor/account", label: "Tài khoản cá nhân", icon: UserRound },
    { id: "settings", path: "/doctor/settings", label: "Cài đặt", icon: Settings },
  ];

  const activeItem = doctorItems.find((item) => item.id === activeId);

  const renderContent = () => {
    if (activeId === "notfound") {
      return (
        <div className="role-not-found">
          <h2>Không tìm thấy trang trong không gian Bác sĩ</h2>
          <p>Đường dẫn <code>{currentPath}</code> không tồn tại.</p>
          <button type="button" onClick={() => onNavigate("/doctor/dashboard")}>
            Về Dashboard Bác sĩ
          </button>
        </div>
      );
    }

    if (activeId === "dashboard") {
      return (
        <DoctorDashboard
          account={account}
          overview={overview}
          verification={verification}
          loading={loading}
          error={error}
          onRefresh={() => loadOverview()}
          onNavigate={onNavigate}
        />
      );
    }

    if (activeId === "profile") {
      return (
        <DoctorProfile
          account={account}
          verification={verification}
          onRefresh={loadOverview}
        />
      );
    }

    if (activeId === "verification") {
      return (
        <div className="role-foundation-page">
          <div className="page-header">
            <span className="page-eyebrow">{status.isDemo ? "TRẠNG THÁI XÉT DUYỆT" : "TRẠNG THÁI XÁC MINH"}</span>
            <h1>{status.isDemo ? "Trạng thái hồ sơ demo" : "Trạng thái xác minh chuyên môn"}</h1>
            <p>{status.isDemo ? "Hồ sơ demo dùng cho nghiệp vụ mô phỏng." : "Kiểm soát quyền truy cập nghiệp vụ bác sĩ dựa trên trạng thái xác minh từ SQL Server."}</p>
          </div>
          <section className="doctor-detail-card">
            <div className="doctor-detail-grid">
              <div><span>Trạng thái hồ sơ</span><strong>{status.label}</strong></div>
              <div><span>Loại tài khoản</span><strong>{verification ? (status.isDemo ? "Demo mô phỏng" : "Bác sĩ") : "Đang kiểm tra"}</strong></div>
              <div><span>{status.isDemo ? "Ngày phê duyệt" : "Ngày xác minh"}</span><strong>{verification?.verified_at ? new Date(verification.verified_at).toLocaleString("vi-VN") : "Chưa có"}</strong></div>
              <div><span>{status.isDemo ? "Ghi chú xét duyệt" : "Ghi chú xác minh"}</span><strong>{verification?.verification_note || "Chưa có ghi chú từ Admin"}</strong></div>
              <div><span>Quyền nghiệp vụ</span><strong>{canReview ? "Được phép truy cập" : status.lockReason}</strong></div>
            </div>
          </section>
        </div>
      );
    }

    if (activeId === "account" || activeId === "settings") {
      return (
        <SettingsView
          account={account}
          setAccount={updateAccount}
          onLogout={logout}
          initialTab={activeId === "account" ? "account" : "interface"}
          roleMode="Doctor"
          onThemeChange={(nextTheme) => onToggleTheme?.(nextTheme)}
        />
      );
    }

    if (activeId === "notifications") {
      return <NotificationInbox />;
    }

    if (activeId === "reviews" || activeId === "responses") {
      if (loading && !overview) return <p role="status">Đang xác minh quyền truy cập…</p>;
      if (!canReview) {
        return (
          <div className="role-access-denied" role="alert">
            <h2>{activeId === "reviews" ? "Không có quyền xem xét yêu cầu" : "Không có quyền nhận xét chuyên môn"}</h2>
            <p>{status.lockReason}</p>
            {error && <p>{error}</p>}
            <button type="button" onClick={() => loadOverview()}>Kiểm tra lại quyền truy cập</button>
          </div>
        );
      }
      if (activeId === "responses") {
        return responseId
          ? <DoctorReviewDetail key={`response-${responseId}`} requestId={responseId} onNavigate={onNavigate} professional />
          : <DoctorProfessionalReviews onNavigate={onNavigate} />;
      }
      return reviewId
        ? <DoctorReviewDetail key={reviewId} requestId={reviewId} onNavigate={onNavigate} />
        : <DoctorReviewRequests onNavigate={onNavigate} />;
    }

    if (activeId === "consultations" && canReview) {
      return <MessagingPage key={consultationId || "list"} role="doctor" requestId={consultationId}
        onNavigate={onNavigate} onUnread={setUnread} />;
    }

    if (activeId === "shared-analyses" && canReview) {
      return <DoctorSharedAnalyses onNavigate={onNavigate} />;
    }

    const metaMap = {
      "shared-analyses": {
        eyebrow: "SHARED ANALYSES",
        title: "Kết quả AI được chia sẻ",
        description: "Chỉ hiển thị các kết quả phân tích có AnalysisShare đang hiệu lực và chưa bị thu hồi.",
      },
      consultations: {
        eyebrow: "CONSULTATIONS",
        title: "Hỏi đáp với người dùng",
        description: "Trao đổi thông tin chuyên môn trong phạm vi yêu cầu xem xét đã tiếp nhận.",
      },
    };

    const meta = metaMap[activeId];

    return (
      <FeaturePlaceholder
        eyebrow={meta.eyebrow}
        title={meta.title}
        description={meta.description}
        statusType="locked"
        statusTitle="Chức năng bị giới hạn"
        statusMessage={status.lockReason}
        onBack={() => onNavigate("/doctor/dashboard")}
        backLabel="Về Dashboard Bác sĩ"
      />
    );
  };

  return (
    <div className="dashboard-layout">
      <SharedSidebar
        brandTitle="MALARIA AI"
        brandSubtitle="DOCTOR PORTAL"
        sectionTitle="BÁC SĨ"
        roleBadge="DOCTOR"
        items={doctorItems}
        activeId={activeId}
        onSelect={(item) => onNavigate(item.path)}
        collapsed={!sidebarOpen}
        footerTitle="Không gian Bác sĩ"
        footerSubtitle={status.label}
        onLogout={logout}
      />

      <div className="main-layout">
        <SharedHeader
          account={account}
          currentPath={currentPath}
          sectionLabel="Bác sĩ"
          pageLabel={activeItem?.label || "Không tìm thấy trang"}
          statusText={status.label}
          statusTone={status.isApproved ? "ok" : "warning"}
          theme={theme}
          onToggleTheme={onToggleTheme}
          onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        />

        <main className="main-content">
          <Suspense
            fallback={
              <div className="panel statistics-empty">
                <RefreshCw size={38} className="spin-icon" />
                <h3>Đang tải giao diện Bác sĩ...</h3>
              </div>
            }
          >
            {renderContent()}
          </Suspense>
        </main>
      </div>
    </div>
  );
}
