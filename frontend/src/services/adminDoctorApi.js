import { adminRequest as request } from "./adminApi.js";

export function getAdminDoctors(params = {}, options) {
  const query = new URLSearchParams(params).toString();
  return request(`/api/admin/doctors${query ? `?${query}` : ""}`, options);
}

export function getAdminDoctorStatistics(options) {
  return request("/api/admin/doctors/statistics", options);
}

export function getAdminDoctorDetail(doctorId) {
  return request(`/api/admin/doctors/${encodeURIComponent(doctorId)}`);
}

export function verifyAdminDoctor(doctorId, { note, revision, credentials_checked }) {
  return request(`/api/admin/doctors/${encodeURIComponent(doctorId)}/verify`, {
    method: "POST",
    body: JSON.stringify({ note, revision, credentials_checked }),
  });
}

export function rejectAdminDoctor(doctorId, note) {
  return request(`/api/admin/doctors/${encodeURIComponent(doctorId)}/reject`, {
    method: "POST",
    body: JSON.stringify({ note }),
  });
}

export function revokeAdminDoctor(doctorId, note) {
  return request(`/api/admin/doctors/${encodeURIComponent(doctorId)}/revoke`, {
    method: "POST",
    body: JSON.stringify({ note }),
  });
}
