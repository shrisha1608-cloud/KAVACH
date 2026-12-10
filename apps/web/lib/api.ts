/**
 * Centralised API base URL helper.
 * Uses NEXT_PUBLIC_API_BASE_URL in production. Only falls back to local port 8000
 * when running on localhost/127.0.0.1 or non-production NODE_ENV.
 */
export function getApiBaseUrl(): string {
  const configured = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim().replace(/\/+$/, "");
  if (configured) {
    return configured;
  }
  if (typeof window !== "undefined" && (window.location.hostname === "127.0.0.1" || window.location.hostname === "localhost")) {
    return "http://127.0.0.1:8000";
  }
  if (process.env.NODE_ENV !== "production") {
    return "http://127.0.0.1:8000";
  }
  return "";
}
