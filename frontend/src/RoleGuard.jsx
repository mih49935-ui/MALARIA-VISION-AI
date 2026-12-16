import { useAuth } from "./useAuth.js";
import { normalizeRole } from "./roleUtils.js";

export function RoleGuard({ account: accountProp, allowedRoles, children, fallback = null }) {
  const auth = useAuth();
  const activeAccount = accountProp || auth.account;
  const role = normalizeRole(activeAccount?.role);
  const allowed = (allowedRoles || []).map(normalizeRole).filter(Boolean);
  if (!role || !allowed.includes(role)) return fallback;
  return children;
}
