import axios from "axios";

const API_BASE =
  import.meta.env.VITE_API_URL || "https://hrms-lite-production-fa7e.up.railway.app";
// import.meta.env.VITE_API_URL || "http://localhost:8000";

const TOKEN_KEY = "hrms_lite_access_token";

export function getAccessToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

export function setAccessToken(token) {
  if (token) {
    sessionStorage.setItem(TOKEN_KEY, token);
  } else {
    sessionStorage.removeItem(TOKEN_KEY);
  }
}

export const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (
      error.response?.status === 401 &&
      !original?._retry &&
      !original?.url?.includes("/auth/login") &&
      !original?.url?.includes("/auth/refresh")
    ) {
      original._retry = true;
      try {
        refreshPromise =
          refreshPromise ||
          axios.post(`${API_BASE}/api/v1/auth/refresh`, {}, { withCredentials: true });
        const res = await refreshPromise;
        refreshPromise = null;
        const nextToken = res.data?.data?.access_token;
        if (nextToken) {
          setAccessToken(nextToken);
          original.headers.Authorization = `Bearer ${nextToken}`;
          return api(original);
        }
      } catch {
        refreshPromise = null;
        setAccessToken(null);
      }
    }
    return Promise.reject(error);
  }
);
