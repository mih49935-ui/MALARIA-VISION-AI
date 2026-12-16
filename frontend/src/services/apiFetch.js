// A delayed response for an old login must never invalidate a newer session.
export async function apiFetch(url, options = {}) {
  const response = await fetch(url, options);
  if (response.status === 401 && !options.signal?.aborted) {
    const token = localStorage.getItem("malaria_ai_token");
    if (token && new Headers(options.headers).get("Authorization") === 'Bearer ' + token) {
      window.dispatchEvent(new Event("malaria-auth-expired"));
    }
  }
  // 403 denies this operation. Preserve the session and service-specific errors.
  return response;
}
