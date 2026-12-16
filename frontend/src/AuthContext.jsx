import { useCallback, useEffect, useRef, useState } from "react";
import { AuthContext } from "./useAuth.js";
import { API_BASE, applySavedTheme, normalizeRole } from "./roleUtils.js";

const STORAGE_KEY = "malaria_ai_demo_account";
const TOKEN_KEY = "malaria_ai_token";
const SETTINGS_KEY = "malaria_ai_settings";



function mapUserPayload(user) {
  if (!user) return null;
  const role = normalizeRole(user.Role || user.role);
  if (!role) return null;
  return {
    name: user.full_name || "",
    email: user.email || "",
    role,
    user_id: user.UserID || user.user_id,
    is_active: user.IsActive !== undefined ? Boolean(user.IsActive) : true,
  };
}

function writeDisplayCache(account) {
  if (!account) {
    localStorage.removeItem(STORAGE_KEY);
    return;
  }
  localStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({
      name: account.name,
      email: account.email,
      user_id: account.user_id,
    })
  );
}

export function AuthProvider({ children }) {
  const [account, setAccount] = useState(null);
  const [doctorVerification, setDoctorVerification] = useState(null);
  const [authStatus, setAuthStatus] = useState("checking");
  const sessionRequest = useRef(null);

  const clearSession = useCallback(() => {
    sessionRequest.current?.abort();
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(STORAGE_KEY);
    setAccount(null);
    setDoctorVerification(null);
    setAuthStatus("unauthenticated");
  }, []);

  const verifySession = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (!token) {
      clearSession();
      return null;
    }

    sessionRequest.current?.abort();
    const controller = new AbortController();
    sessionRequest.current = controller;
    const isCurrent = () => !controller.signal.aborted && localStorage.getItem(TOKEN_KEY) === token;

    try {
      const response = await fetch(`${API_BASE}/api/auth/me`, {
        headers: { Authorization: `Bearer ${token}` },
        cache: "no-store",
        signal: controller.signal,
      });

      if (!isCurrent()) return null;
      if (!response.ok) {
        if (response.status === 401) clearSession();
        else setAuthStatus(response.status === 403 ? "forbidden" : "unavailable");
        return null;
      }

      const data = await response.json();
      if (!isCurrent()) return null;
      const verifiedAccount = mapUserPayload(data?.user);
      if (!verifiedAccount || !verifiedAccount.is_active) {
        setAuthStatus("forbidden");
        return null;
      }

      writeDisplayCache(verifiedAccount);
      setAccount(verifiedAccount);
      setDoctorVerification(data?.doctor_verification || null);
      setAuthStatus("authenticated");
      return verifiedAccount;
    } catch {
      if (isCurrent()) setAuthStatus("unavailable");
      return null;
    } finally {
      if (sessionRequest.current === controller) sessionRequest.current = null;
    }
  }, [clearSession]);

  useEffect(() => {
    applySavedTheme();
    const timer = setTimeout(verifySession, 0);
    return () => { clearTimeout(timer); sessionRequest.current?.abort(); };
  }, [verifySession]);

  useEffect(() => {
    const onStorageChange = (event) => {
      if (event.key === TOKEN_KEY || event.key === STORAGE_KEY) {
        verifySession();
      }
      if (event.key === SETTINGS_KEY) {
        applySavedTheme();
      }
    };

    const onUnauthorized = () => {
      clearSession();
    };

    window.addEventListener("storage", onStorageChange);
    window.addEventListener("malaria-auth-expired", onUnauthorized);
    return () => {
      window.removeEventListener("storage", onStorageChange);
      window.removeEventListener("malaria-auth-expired", onUnauthorized);
    };
  }, [clearSession, verifySession]);

  const loginWithResponse = useCallback((data) => {
    const verifiedAccount = mapUserPayload(data?.user);
    if (!verifiedAccount || !data?.access_token) {
      clearSession();
      return null;
    }
    sessionRequest.current?.abort();
    localStorage.setItem(TOKEN_KEY, data.access_token);
    writeDisplayCache(verifiedAccount);
    setAccount(verifiedAccount);
    setDoctorVerification(data?.doctor_verification || null);
    setAuthStatus("authenticated");
    return verifiedAccount;
  }, [clearSession]);

  const logout = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) {
      try {
        await fetch(`${API_BASE}/api/auth/logout`, {
          method: "POST",
          headers: { Authorization: `Bearer ${token}` },
        });
      } catch {
        // Ignore network errors during logout cleanup.
      }
    }
    if (localStorage.getItem(TOKEN_KEY) === token) clearSession();
  }, [clearSession]);

  const updateAccount = useCallback((updater) => {
    setAccount((current) => {
      if (!current) return null;
      const patch = typeof updater === "function" ? updater(current) : updater;
      const next = {
        ...current,
        name: patch?.name ?? current.name,
        email: patch?.email ?? current.email,
        // Never allow client-side update to elevate or overwrite verified role.
        role: current.role,
        user_id: current.user_id,
      };
      writeDisplayCache(next);
      return next;
    });
  }, []);

  return (
    <AuthContext.Provider
      value={{
        account,
        doctorVerification,
        authStatus,
        isAuthenticated: authStatus === "authenticated" && Boolean(account),
        verifySession,
        loginWithResponse,
        logout,
        updateAccount,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
