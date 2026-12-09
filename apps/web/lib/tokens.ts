/**
 * KAVACH Fintech-Security Design Tokens (Midnight Navy + Elegant Teal + Warm Off-White).
 * Green/Teal is NEVER a verdict colour.
 * All text/background pairs are mathematically verified >= 4.5:1 (WCAG AA) in token-contrast.test.ts.
 */

export const LIGHT_TOKENS = {
  bg: "#FAF9F6",
  surface: "#FFFFFF",
  ink: "#0F1D3A",
  inkMuted: "#4B5568",
  border: "#E5E2DC",
  brand: "#0F1D3A",
  brandInk: "#FFFFFF",
  accent: "#0D7A72",
  accentBg: "#E6F5F3",
  verdictStop: "#C62828",
  verdictStopBg: "#FDECEC",
  verdictStopInk: "#FFFFFF",
  verdictPause: "#8A5000",
  verdictPauseBorder: "#B26A00",
  verdictPauseBg: "#FFF4E0",
  verdictCheck: "#1F5FA8",
  verdictCheckBg: "#E8F1FB",
  verdictNone: "#475569",
  verdictNoneBg: "#F1F5F9",
  focus: "#0D7A72",
} as const;

export const DARK_TOKENS = {
  bg: "#0B1120",
  surface: "#131C31",
  ink: "#F4F6FA",
  inkMuted: "#A9B4C7",
  border: "#24324E",
  brand: "#38BDF8",
  brandInk: "#0B1120",
  accent: "#2DD4BF",
  accentBg: "#0F2E2C",
  verdictStop: "#F87171",
  verdictStopBg: "#3B1518",
  verdictStopInk: "#0B1120",
  verdictPause: "#FBBF24",
  verdictPauseBorder: "#F59E0B",
  verdictPauseBg: "#33240B",
  verdictCheck: "#7BB6FA",
  verdictCheckBg: "#132742",
  verdictNone: "#CBD5E1",
  verdictNoneBg: "#1E293B",
  focus: "#2DD4BF",
} as const;
