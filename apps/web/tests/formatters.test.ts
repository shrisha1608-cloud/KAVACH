import { describe, expect, it } from "vitest";
import { LOCALE_CODES } from "@/i18n/locales";
import { formatDateTime, formatInr } from "@/lib/format";

describe("Indian currency and date formatters", () => {
  it("formats INR with Indian grouping and Western digits", () => {
    expect(formatInr(20000)).toBe("₹20,000");
    expect(formatInr(100000)).toBe("₹1,00,000");
    expect(formatInr(1234567)).toBe("₹12,34,567");
  });

  it("formats dates with Western digits across all 5 locales", () => {
    for (const code of LOCALE_CODES) {
      const out = formatDateTime("2026-12-09T10:15:00+05:30", code);
      expect(out).toMatch(/[0-9]/);
      expect(out.length).toBeGreaterThan(6);
    }
  });
});
