import { lazy, Suspense, useMemo, useState } from "react";
import {
  Activity,
  Bell,
  BarChart3,
  LockKeyhole,
  RefreshCw,
  Settings,
  Stethoscope,
  Users,
  Microscope,
  ClipboardList,
  Share2,
  MessageSquare,
  BrainCircuit,
  FileBarChart,
} from "lucide-react";
import { useAuth } from "../useAuth.js";
import SharedSidebar from "../components/SharedSidebar.jsx";
import SharedHeader from "../components/SharedHeader.jsx";
import NotificationInbox from "../components/NotificationInbox.jsx";
import "./RoleLayouts.css";
import "./AdminLayout.css";

const AdminDashboard = lazy(() => import("../AdminDashboard.jsx"));
const AdminDoctors = lazy(() => import("../AdminDoctors.jsx"));
const SettingsView = lazy(() => import("../SettingsView.jsx"));
const AdminOperations = lazy(() => import("../AdminOperations.jsx"));

const adminItems = [
  { id: "overview", group: "TỔNG QUAN", path: "/admin/dashboard", label: "Tổng quan", icon: BarChart3 },
  { id: "users", group: "TÀI KHOẢN", path: "/admin/users", label: "Quản lý người dùng", icon: Users },
  { id: "doctors", group: "TÀI KHOẢN", path: "/admin/doctors", label: "Quản lý bác sĩ", icon: Stethoscope },
  { id: "analyses", group: "NGHIỆP VỤ", path: "/admin/analyses", label: "Ca phân tích AI", icon: Microscope },
  { id: "reviews", group: "NGHIỆP VỤ", path: "/admin/review-requests", label: "Yêu cầu xem xét", icon: ClipboardList },
  { id: "shares", group: "NGHIỆP VỤ", path: "/admin/shares", label: "Kết quả chia sẻ", icon: Share2 },
  { id: "chat-activity", group: "NGHIỆP VỤ", path: "/admin/chat-activity", label: "Hoạt động hỏi đáp", icon: MessageSquare },
  { id: "models", group: "AI & BÁO CÁO", path: "/admin/models", label: "Mô hình AI", icon: BrainCircuit },
  { id: "reports", group: "AI & BÁO CÁO", path: "/admin/reports", label: "Thống kê & báo cáo", icon: FileBarChart },
  { id: "audit", group: "QUẢN TRỊ HỆ THỐNG", path: "/admin/audit", label: "Nhật ký hệ thống", icon: Activity },
  { id: "security", group: "QUẢN TRỊ HỆ THỐNG", path: "/admin/security", label: "Bảo mật", icon: LockKeyhole },
  { id: "notifications", group: "QUẢN TRỊ HỆ THỐNG", path: "/admin/notifications", label: "Thông báo", icon: Bell },
  { id: "settings", group: "QUẢN TRỊ HỆ THỐNG", path: "/admin/settings", label: "Cài đặt tài khoản", icon: Settings },
];

const pathToSection = {
  "/admin": "overview",
  "/admin/": "overview",
  "/admin/dashboard": "overview",
  "/admin/users": "users",
  "/admin/audit": "audit",
  "/admin/security": "security",
  "/admin/notifications": "notifications",
  "/admin/settings": "settings",
  "/admin/doctors": "doctors",
  "/admin/analyses": "analyses",
  "/admin/review-requests": "reviews",
  "/admin/shares": "shares",
  "/admin/chat-activity": "chat-activity",
  "/admin/models": "models",
  "/admin/reports": "reports",
};

export default function AdminLayout({ currentPath, onNavigate, theme, onToggleTheme }) {
  const { account, logout, updateAccount } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const normalizedPath = currentPath.toLowerCase();
  const activeId = useMemo(() => pathToSection[normalizedPath] || "notfound", [normalizedPath]);
  const activeItem = adminItems.find((item) => item.id === activeId);

  const handleSectionChange = (section) => {
    const match = adminItems.find((item) => item.id === section);
    if (match) onNavigate(match.path);
  };

  return (
    <div className="dashboard-layout admin-workspace">
      <SharedSidebar
        brandTitle="MALARIA AI"
        brandSubtitle="ADMIN PORTAL"
        sectionTitle="QUẢN TRỊ"
        roleBadge="ADMIN"
        items={adminItems}
        activeId={activeId}
        onSelect={(item) => onNavigate(item.path)}
        collapsed={!sidebarOpen}
        footerTitle="Quản trị hệ thống"
        footerSubtitle="Giám sát & Phân quyền"
        onLogout={logout}
      />

      <div className="main-layout">
        <SharedHeader
          account={account}
          currentPath={currentPath}
          sectionLabel="Quản trị viên"
          pageLabel={activeItem?.label || "Không tìm thấy trang"}
          statusText="Không gian quản trị"
          theme={theme}
          onToggleTheme={onToggleTheme}
          onToggleSidebar={() => setSidebarOpen((prev) => !prev)}
        />

        <main className="main-content">
          <Suspense
            fallback={
              <div className="panel statistics-empty">
                <RefreshCw size={38} className="spin-icon" />
                <h3>Đang tải trang quản trị...</h3>
              </div>
            }
          >
            {activeId === "notfound" ? (
              <div className="role-not-found">
                <h2>Không tìm thấy trang quản trị</h2>
                <p>Đường dẫn <code>{currentPath}</code> không thuộc danh sách trang quản trị hợp lệ.</p>
                <button type="button" onClick={() => onNavigate("/admin/dashboard")}>
                  Về Dashboard Admin
                </button>
              </div>
            ) : activeId === "doctors" ? (
              <AdminDoctors />
            ) : activeId === "notifications" ? (
              <NotificationInbox />
            ) : activeId === "settings" ? (
              <SettingsView
                account={account}
                setAccount={updateAccount}
                onLogout={logout}
                initialTab="account"
                roleMode="Admin"
                onThemeChange={(nextTheme) => onToggleTheme?.(nextTheme)}
              />
            ) : ["analyses", "reviews", "shares", "chat-activity", "models", "reports"].includes(activeId) ? (
              <AdminOperations section={activeId} />
            ) : (
              <>
                <AdminDashboard
                  account={account}
                  embedded
                  activeSection={activeId}
                  onSectionChange={handleSectionChange}
                />
                {activeId === "overview" && (
                  <div className="admin-legacy-note">
                    MALARIA VISION AI chỉ phục vụ nghiên cứu và học tập. Kết quả AI không thay thế chẩn đoán y tế.
                  </div>
                )}
              </>
            )}
          </Suspense>
        </main>
      </div>
    </div>
  );
}
