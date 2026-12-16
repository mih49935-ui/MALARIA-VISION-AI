import { Menu, Moon, Sun } from "lucide-react";
import { roleLabel } from "../roleUtils.js";
import DemoNotice from "./DemoNotice.jsx";
import { NotificationBell } from "./NotificationInbox.jsx";
import "./SharedHeader.css";

export default function SharedHeader({
  account,
  sectionLabel = "Hệ thống",
  pageLabel = "Tổng quan",
  statusText = "Giao diện đang hoạt động",
  statusTone = "ok",
  theme = "light",
  onToggleTheme,
  onToggleSidebar,
  currentPath,
}) {
  const initial = account?.name?.trim()?.charAt(0)?.toUpperCase() || "U";
  const label = roleLabel(account?.role);

  return (
    <header className="topbar shared-header">
      <div className="topbar-left">
        <button
          type="button"
          className="icon-button"
          onClick={onToggleSidebar}
          aria-label="Thu gọn hoặc mở rộng menu"
          title="Thu gọn / mở rộng menu"
        >
          <Menu size={22} />
        </button>

        <div className="shared-header-context">
          <div className="breadcrumb">
            <span>{sectionLabel}</span>
            <span>/</span>
            <strong>{pageLabel}</strong>
          </div>
          <DemoNotice />
        </div>
      </div>

      <div className="topbar-right">
        <div className={`system-status tone-${statusTone}`}>
          <span className="status-dot" />
          <span>{statusText}</span>
        </div>

        <NotificationBell key={currentPath} />

        {onToggleTheme && (
          <button
            type="button"
            className="shared-theme-toggle"
            onClick={onToggleTheme}
            title={theme === "dark" ? "Chuyển sang chế độ sáng" : "Chuyển sang chế độ tối"}
            aria-label={theme === "dark" ? "Chế độ sáng" : "Chế độ tối"}
          >
            {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
          </button>
        )}

        <div className="topbar-user">
          <div className="user-avatar">{initial}</div>
          <div className="user-info">
            <strong>{account?.name || "Tài khoản"}</strong>
            <small>{label}</small>
          </div>
        </div>
      </div>
    </header>
  );
}
