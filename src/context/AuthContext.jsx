import { createContext, useContext, useEffect, useState } from "react";
import { api, getAccessToken, setAccessToken } from "../api";

// eslint-disable-next-line react-refresh/only-export-components
export const ROLES = {
  ADMIN: "ADMIN",
  HR: "HR",
  EMPLOYEE: "EMPLOYEE",
};

const STORAGE_KEY = "hrms_lite_auth_user";
const AuthContext = createContext(null);

function withInitials(userObj) {
  const name = userObj?.name || userObj?.email || "U";
  const avatarInitials = name
    .split(" ")
    .filter(Boolean)
    .map((w) => w[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
  return { ...userObj, avatarInitials };
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const token = getAccessToken();
      if (!token) return null;
      const saved = localStorage.getItem(STORAGE_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [authReady, setAuthReady] = useState(() => !getAccessToken());

  useEffect(() => {
    const token = getAccessToken();
    if (!token) return;

    let active = true;
    api
      .get("/auth/me")
      .then((res) => {
        if (!active) return;
        const dbUser = withInitials(res.data.data);
        setUser(dbUser);
        localStorage.setItem(STORAGE_KEY, JSON.stringify(dbUser));
      })
      .catch(() => {
        if (!active) return;
        setAccessToken(null);
        setUser(null);
        localStorage.removeItem(STORAGE_KEY);
      })
      .finally(() => {
        if (active) setAuthReady(true);
      });

    return () => {
      active = false;
    };
  }, []);

  const login = async ({ email, password }) => {
    const res = await api.post("/auth/login", { email, password });
    const { access_token, user: apiUser } = res.data.data;
    setAccessToken(access_token);
    const nextUser = withInitials(apiUser);
    setUser(nextUser);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextUser));
    return nextUser;
  };

  const register = async ({ name, email, password, role, department }) => {
    const res = await api.post("/auth/register", {
      name,
      email,
      password,
      role,
      department,
    });
    const { access_token, user: apiUser } = res.data.data;
    setAccessToken(access_token);
    const nextUser = withInitials(apiUser);
    setUser(nextUser);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextUser));
    return nextUser;
  };

  const updateUserLocal = (updatedUser) => {
    const nextUser = withInitials(updatedUser);
    setUser(nextUser);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(nextUser));
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore network/401 on logout
    } finally {
      setAccessToken(null);
      setUser(null);
      localStorage.removeItem(STORAGE_KEY);
    }
  };

  const hasRole = (allowedRoles = []) => {
    if (!user) return false;
    return allowedRoles.includes(user.role);
  };

  return (
    <AuthContext.Provider value={{ user, authReady, login, register, updateUserLocal, logout, hasRole }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
