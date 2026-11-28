const BASE = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");
const KEY = "bugnest_token";

export const getToken = () => localStorage.getItem(KEY);
export const setToken = (t) => localStorage.setItem(KEY, t);
export const clearToken = () => localStorage.removeItem(KEY);

export async function api(path, { method = "GET", body, params } = {}) {
  const clean = params ? Object.entries(params).filter(([, v]) => v) : [];
  const qs = clean.length ? "?" + new URLSearchParams(clean).toString() : "";
  const token = getToken();

  const res = await fetch(`${BASE}${path}${qs}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });

  if (res.status === 401 && path !== "/auth/login") {
    clearToken();
    window.location.reload();
  }
  if (!res.ok) {
    let msg = "Request failed";
    try {
      const d = await res.json();
      if (typeof d.detail === "string") msg = d.detail;
    } catch {}
    throw new Error(msg);
  }
  return res.status === 204 ? null : res.json();
}