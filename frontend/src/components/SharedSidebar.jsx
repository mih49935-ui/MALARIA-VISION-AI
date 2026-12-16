import { LogOut, Microscope, ShieldCheck } from "lucide-react";
import { useNotifications } from "../useNotifications.js";
import "./SharedSidebar.css";

export default function SharedSidebar({
  brandTitle = "MALARIA AI",
  brandSubtitle = "VISION PLATFORM",
  sectionTitle = "HỆ THỐNG",
  roleBadge = "",
  items = [],
  activeId,
  onSelect,
  collapsed = false,
  footerTitle = "Research System",
  footerSubtitle = "Phiên bản đồ án",
  onLogout,
}) {
  const notificationCount = useNotifications()?.unread || 0;
  return (
    <aside className={`shared-sidebar sidebar ${collapsed ? "collapsed" : ""}`}>
      <div className="sidebar-brand">
        <div className="sidebar-brand-icon">
          <Microscope size={24} />
        </div>
        {!collapsed && (
          <div className="sidebar-brand-text">
            <strong>{brandTitle}</strong>
            <small>{brandSubtitle}</small>
          </div>
        )}
      </div>

      <div className="sidebar-section-title">
        {collapsed ? "•••" : (
          <span className="sidebar-section-row">
            <span>{sectionTitle}</span>
            {roleBadge && <em className="sidebar-role-pill">{roleBadge}</em>}
          </span>
        )}
      </div>

      <nav className="sidebar-nav" aria-label="Điều hướng vai trò">
        {items.map((item) => {
          const Icon = item.icon;
          const isActive = activeId === item.id;
          const badge = item.id === "notifications" ? notificationCount || undefined : item.badge;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${isActive ? "active" : ""} ${item.muted ? "muted" : ""}`}
              onClick={() => onSelect(item)}
              title={item.label}
              aria-description={item.description}
              aria-label={typeof badge === "number" ? `${item.label}, ${badge} ${item.id === "notifications" ? "thông báo" : "tin nhắn"} chưa đọc` : undefined}
              aria-current={isActive ? "page" : undefined}
            >
              <Icon size={19} />
              {!collapsed && (
                <>
                  <span className="nav-item-label">{item.label}</span>
                  {badge && typeof badge !== "number" && <small className="nav-item-badge">{badge}</small>}
                </>
              )}
              {typeof badge === "number" && <small className="nav-item-badge nav-item-unread" aria-hidden="true">
                {badge > 99 ? "99+" : badge}
              </small>}
            </button>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-help">
          <ShieldCheck size={19} />
          {!collapsed && (
            <div>
              <strong>{footerTitle}</strong>
              <small>{footerSubtitle}</small>
            </div>
          )}
        </div>

        <button type="button" className="nav-item logout-item" onClick={onLogout} title="Đăng xuất">
          <LogOut size={19} />
          {!collapsed && <span>Đăng xuất</span>}
        </button>
      </div>
    </aside>
  );
}
