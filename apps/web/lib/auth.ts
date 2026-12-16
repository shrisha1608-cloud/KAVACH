import { getApiBaseUrl } from "@/lib/api";

export interface KavachSession {
  accessToken: string;
  role: string;
  sub: string;
  phone?: string;
}

const STORAGE_KEY = "kavach_auth_session_v1";

export function getStoredSession(): KavachSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.sessionStorage.getItem(STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Partial<KavachSession>;
    if (typeof parsed.accessToken === "string" && parsed.accessToken) {
      return {
        accessToken: parsed.accessToken,
        role: String(parsed.role || "guardian"),
        sub: String(parsed.sub || ""),
        phone: typeof parsed.phone === "string" ? parsed.phone : undefined,
      };
    }
    return null;
  } catch {
    return null;
  }
}

export function saveSession(session: KavachSession): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
}

export function clearSession(): void {
  if (typeof window === "undefined") return;
  window.sessionStorage.removeItem(STORAGE_KEY);
}

export async function requestOtp(phone: string): Promise<{ status: string; role?: string; dev_hint?: string }> {
  const base = getApiBaseUrl();
  if (!base) {
    throw new Error("API base URL is not configured (NEXT_PUBLIC_API_BASE_URL).");
  }
  const resp = await fetch(`${base}/auth/otp/request`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone }),
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(String(data.detail || `OTP request failed (${resp.status})`));
  }
  return data;
}

export async function verifyOtp(phone: string, code: string): Promise<KavachSession> {
  const base = getApiBaseUrl();
  if (!base) {
    throw new Error("API base URL is not configured (NEXT_PUBLIC_API_BASE_URL).");
  }
  const resp = await fetch(`${base}/auth/otp/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ phone, code }),
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(String(data.detail || `OTP verification failed (${resp.status})`));
  }
  const session: KavachSession = {
    accessToken: String(data.access_token || ""),
    role: String(data.role || "guardian"),
    sub: String(data.sub || ""),
    phone,
  };
  saveSession(session);
  return session;
}

export async function logoutSession(): Promise<void> {
  const session = getStoredSession();
  const base = getApiBaseUrl();
  if (session && base) {
    await fetch(`${base}/auth/logout`, {
      method: "POST",
      headers: { Authorization: `Bearer ${session.accessToken}` },
    }).catch(() => undefined);
  }
  clearSession();
}

export async function authFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const session = getStoredSession();
  const base = getApiBaseUrl();
  if (!base) {
    throw new Error("API base URL is not configured.");
  }
  if (!session) {
    throw new Error("Not signed in.");
  }
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${session.accessToken}`);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const resp = await fetch(`${base}${path}`, { ...init, headers });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    if (resp.status === 401) {
      clearSession();
    }
    throw new Error(String(data.detail || `Request failed (${resp.status})`));
  }
  return data as T;
}
