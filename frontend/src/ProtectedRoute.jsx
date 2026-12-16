import { RefreshCw, ShieldAlert } from "lucide-react";
import { useAuth } from "./useAuth.js";
import { normalizeRole, roleHomePath, roleLabel } from "./roleUtils.js";

export default function ProtectedRoute({
  allowedRoles = null,
  children,
  onNavigate,
  onUnauthenticated,
}) {
  const { account, authStatus, isAuthenticated } = useAuth();

  if (authStatus === "checking") {
    return (
      <div className="role-guard-state" role="status">
        <RefreshCw size={28} className="spin-icon" />
        <p>Đang xác thực phiên đăng nhập...</p>
      </div>
    );
  }

  if (!isAuthenticated || !account) {
    if (onUnauthenticated) onUnauthenticated();
    return null;
  }

  const verifiedRole = normalizeRole(account.role);
  const normalizedAllowed = (allowedRoles || []).map(normalizeRole).filter(Boolean);

  if (!verifiedRole || (normalizedAllowed.length > 0 && !normalizedAllowed.includes(verifiedRole))) {
    const homePath = roleHomePath(verifiedRole || "User");
    return (
      <div className="role-access-denied" role="alert">
        <ShieldAlert size={36} />
        <h2>Không có quyền truy cập (403)</h2>
        <p>
          Tài khoản của bạn đang ở vai trò <strong>{roleLabel(verifiedRole)}</strong> và không được phép truy cập đường dẫn này.
        </p>
        <button
          type="button"
          onClick={() => (onNavigate ? onNavigate(homePath) : window.history.replaceState({}, "", homePath))}
        >
          Về Dashboard {roleLabel(verifiedRole)}
        </button>
      </div>
    );
  }

  return children;
}
