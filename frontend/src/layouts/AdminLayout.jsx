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

const adminItems = [
  { id: "overview", path: "/admin/dashboard", label: "Tổng quan", icon: BarChart3 },
  { id: "users", path: "/admin/users", label: "Quản lý người dùng", icon: Users },
  { id: "audit", path: "/admin/audit", label: "Nhật ký hệ thống", icon: Activity },
  { id: "security", path: "/admin/security", label: "Bảo mật", icon: LockKeyhole },
  { id: "notifications", path: "/admin/notifications", label: "Thông báo", icon: Bell },
  { id: "settings", path: "/admin/settings", label: "Cài đặt tài khoản", icon: Settings },
  { id: "doctors", path: "/admin/doctors", label: "Quản lý bác sĩ", icon: Stethoscope },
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
