const staticRoutes = {
  admin: new Set(["/admin/doctors", "/admin/security", "/admin/audit", "/admin/settings"]),
  doctor: new Set(["/doctor/verification", "/doctor/settings"]),
  user: new Set(["/user/settings"]),
};

export function notificationTarget(role, navigation) {
  const { route, request_id: id } = navigation || {};
  if (staticRoutes[role]?.has(route)) return route;
  if (!Number.isInteger(id) || id < 1 || id > 2147483647) return null;
  if (role === "user" && route === "/user/review-requests") return `${route}/${id}`;
  if (role === "doctor" && route === `/doctor/reviews/${id}`) return route;
  if (["doctor", "user"].includes(role) && route === `/${role}/consultations/${id}`) return route;
  return null;
}
