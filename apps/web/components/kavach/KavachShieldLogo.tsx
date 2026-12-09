import React from "react";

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
        d="M24 5C17.5 8.2 11.8 9.2 8 9.8V22.5C8 33.4 14.9 40.8 24 44C33.1 40.8 40 33.4 40 22.5V9.8C36.2 9.2 30.5 8.2 24 5Z"
        fill="var(--brand)"
        fillOpacity="0.12"
        stroke="var(--brand)"
        strokeWidth="2.5"
        strokeLinejoin="round"
      />
      <rect x="18" y="16" width="4" height="16" rx="2" fill="var(--brand)" />
      <rect x="26" y="16" width="4" height="16" rx="2" fill="var(--brand)" />
    </svg>
  );
}
