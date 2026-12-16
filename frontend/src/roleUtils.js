export const API_BASE = import.meta.env.PROD && import.meta.env.MODE !== "demo"
  ? window.location.origin
  : import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export function normalizeRole(role) {
  const value = String(role || "").trim().toLowerCase();
  if (value === "admin") return "Admin";
  if (value === "doctor") return "Doctor";
  if (value === "user") return "User";
  return null;
}

export function roleLabel(role) {
  const normalized = normalizeRole(role);
  if (normalized === "Admin") return "Quản trị viên";
  if (normalized === "Doctor") return "Bác sĩ";
  return "Người dùng";
}

export function roleHomePath(role) {
  const normalized = normalizeRole(role);
  if (normalized === "Admin") return "/admin/dashboard";
  if (normalized === "Doctor") return "/doctor/dashboard";
  return "/user/dashboard";
}

export function rolePrefix(role) {
  const normalized = normalizeRole(role);
  if (normalized === "Admin") return "/admin";
  if (normalized === "Doctor") return "/doctor";
  if (normalized === "User") return "/user";
  return null;
}

export function getPathRole(pathname) {
  const path = String(pathname || "/").trim().toLowerCase();
  if (path === "/admin" || path.startsWith("/admin/")) return "Admin";
  if (path === "/doctor" || path.startsWith("/doctor/")) return "Doctor";
  if (path === "/user" || path.startsWith("/user/")) return "User";
  return null;
}

export function applySavedTheme() {
  try {
    const saved = JSON.parse(localStorage.getItem("malaria_ai_settings") || "{}");
    const theme = saved?.theme === "dark" ? "dark" : "light";
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.compact = saved?.compactMode ? "true" : "false";
    return theme;
  } catch {
    document.documentElement.dataset.theme = "light";
    document.documentElement.dataset.compact = "false";
    return "light";
  }
}
