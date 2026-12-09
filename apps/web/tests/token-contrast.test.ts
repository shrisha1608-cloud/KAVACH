import { describe, expect, it } from "vitest";
import { DARK_TOKENS, LIGHT_TOKENS } from "@/lib/tokens";

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "");
  return [
    parseInt(clean.slice(0, 2), 16) / 255,
    parseInt(clean.slice(2, 4), 16) / 255,
    parseInt(clean.slice(4, 6), 16) / 255,
  ];
}

function luminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((c) =>
    c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4)
  );
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrastRatio(fg: string, bg: string): number {
  const l1 = luminance(fg);
  const l2 = luminance(bg);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

describe("Design token WCAG AA contrast (>= 4.5:1)", () => {
  const themes = [
    ["light", LIGHT_TOKENS],
    ["dark", DARK_TOKENS],
  ] as const;

  for (const [name, tok] of themes) {
    it(`${name} theme meets WCAG AA across all text/background pairs`, () => {
      const pairs: [string, string, string][] = [
        ["ink on bg", tok.ink, tok.bg],
        ["ink on surface", tok.ink, tok.surface],
        ["inkMuted on surface", tok.inkMuted, tok.surface],
        ["brandInk on brand", tok.brandInk, tok.brand],
        ["verdictStopInk on verdictStop", tok.verdictStopInk, tok.verdictStop],
        ["verdictPause on verdictPauseBg", tok.verdictPause, tok.verdictPauseBg],
        ["verdictCheck on verdictCheckBg", tok.verdictCheck, tok.verdictCheckBg],
        ["verdictNone on verdictNoneBg", tok.verdictNone, tok.verdictNoneBg],
      ];

      for (const [label, fg, bg] of pairs) {
        const ratio = contrastRatio(fg, bg);
        expect(ratio, `${name}: ${label} (${fg} on ${bg})`).toBeGreaterThanOrEqual(4.5);
      }
    });
  }
});
