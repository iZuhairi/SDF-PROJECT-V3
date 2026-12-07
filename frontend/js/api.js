import { SDF_CONFIG } from "./config.js";

export async function apiRequest(path, options = {}) {
  const token = localStorage.getItem(SDF_CONFIG.TOKEN_KEY);
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const url = path.startsWith("/api/") ? path : `${SDF_CONFIG.API_BASE}${path}`;
  const response = await fetch(url, { ...options, headers });
  const text = await response.text();
  let data = {};
  try {
    data = text ? JSON.parse(text) : {};
  } catch {
    data = { detail: text };
  }
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}
