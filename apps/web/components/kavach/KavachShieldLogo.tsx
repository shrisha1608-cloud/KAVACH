import React from "react";

/**
 * Minimalist KAVACH Shield Mark: deep midnight-navy geometric shield with teal pause bars.
 * Clean enough for website header, mobile app icon, favicon, and WhatsApp avatar.
 */
export function KavachShieldLogo({ size = 36 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
      className="shrink-0"
    >
      <path
        d="M24 4L9 10.2V22.4C9 33.2 15.6 41.2 24 44C32.4 41.2 39 33.2 39 22.4V10.2L24 4Z"
        fill="var(--brand)"
      />
      <path
        d="M24 8.2L13 12.8V22.2C13 30.6 17.9 37 24 39.5C30.1 37 35 30.6 35 22.2V12.8L24 8.2Z"
        fill="var(--accent)"
        fillOpacity="0.18"
      />
      <rect x="18.5" y="16" width="3.8" height="15" rx="1.9" fill="#FFFFFF" />
      <rect x="25.7" y="16" width="3.8" height="15" rx="1.9" fill="#2DD4BF" />
    </svg>
  );
}
