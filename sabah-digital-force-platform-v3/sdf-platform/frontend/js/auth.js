import { apiRequest } from "./api.js";
import { SDF_CONFIG } from "./config.js";

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(SDF_CONFIG.USER_KEY) || "null");
  } catch {
    return null;
  }
}

export function setAuthSession(token, user) {
  localStorage.setItem(SDF_CONFIG.TOKEN_KEY, token);
  localStorage.setItem(SDF_CONFIG.USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(SDF_CONFIG.TOKEN_KEY);
  localStorage.removeItem(SDF_CONFIG.USER_KEY);
}

export async function loginUser(email, password) {
  const data = await apiRequest("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  setAuthSession(data.access_token, data.user);
  return data.user;
}

export async function registerUser(payload) {
  const data = await apiRequest("/auth/register", {
    method: "POST",
    body: JSON.stringify(payload),
  });
  setAuthSession(data.access_token, data.user);
  return data.user;
}
