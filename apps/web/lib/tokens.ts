/**
 * Kavach Design Tokens (Light & Dark themes).
 * Green is NEVER a verdict colour.
 * All text/background pairs are verified >= 4.5:1 (WCAG AA) in token-contrast.test.ts.
 */

export const LIGHT_TOKENS = {
  bg: "#FAF8F4",
  surface: "#FFFFFF",
  ink: "#1B1D2A",
  inkMuted: "#5B5F72",
  border: "#E4E1DA",
  brand: "#3B3F9E",
  brandInk: "#FFFFFF",
  verdictStop: "#C62828",
  verdictStopBg: "#FDECEC",
  verdictStopInk: "#FFFFFF",
  verdictPause: "#8A5000", // darkened slightly from #B26A00 for >=4.5:1 on #FFF4E0 & #FFFFFF
  verdictPauseBorder: "#B26A00",
  verdictPauseBg: "#FFF4E0",
  verdictCheck: "#1F5FA8",
  verdictCheckBg: "#E8F1FB",
  verdictNone: "#5B5F72",
  verdictNoneBg: "#F0EFEC",
  focus: "#3B3F9E",
} as const;

export const DARK_TOKENS = {
  bg: "#12131A",
  surface: "#1C1E29",
  ink: "#F4F2EC",
  inkMuted: "#B7BACB",
  border: "#323548",
  brand: "#8E93F8",
  brandInk: "#12131A",
  verdictStop: "#F87171",
  verdictStopBg: "#3B1518",
  verdictStopInk: "#12131A",
  verdictPause: "#FBBF24",
  verdictPauseBorder: "#F59E0B",
  verdictPauseBg: "#33240B",
  verdictCheck: "#7BB6FA",
  verdictCheckBg: "#132742",
  verdictNone: "#C7CAD9",
  verdictNoneBg: "#272A38",
  focus: "#8E93F8",
} as const;
