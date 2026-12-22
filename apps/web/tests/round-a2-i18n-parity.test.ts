import { describe, expect, it } from "vitest";
import en from "@/messages/en.json";
import ta from "@/messages/ta.json";
import hi from "@/messages/hi.json";
import te from "@/messages/te.json";
import ml from "@/messages/ml.json";
import { findBannedWords } from "@/lib/banned-words";

const LOCALES = { en, ta, hi, te, ml } as Record<string, Record<string, unknown>>;
const REQUIRED_NAMESPACES = ["privacyNotice", "seniorHome", "quickCheck", "familyShare", "fontSize"] as const;

function collectKeys(obj: unknown, prefix = ""): string[] {
  if (typeof obj !== "object" || obj === null || Array.isArray(obj)) {
    return [prefix];
  }
  const out: string[] = [];
  for (const [k, v] of Object.entries(obj as Record<string, unknown>)) {
    const next = prefix ? `${prefix}.${k}` : k;
    out.push(...collectKeys(v, next));
  }
  return out.sort();
}

function collectStrings(obj: unknown): string[] {
  if (typeof obj === "string") return [obj];
  if (Array.isArray(obj)) return obj.flatMap(collectStrings);
  if (typeof obj === "object" && obj !== null) {
    return Object.values(obj as Record<string, unknown>).flatMap(collectStrings);
  }
  return [];
}

describe("Round A Follow-up 2 (Items 2 & 8): 5-locale privacy notice & new UI string parity", () => {
  it("contains all required new namespaces with identical keys across en, ta, hi, te, ml", () => {
    for (const ns of REQUIRED_NAMESPACES) {
      expect(en[ns], `Missing namespace '${ns}' in en.json`).toBeDefined();
      const enKeys = collectKeys(en[ns]);
      expect(enKeys.length).toBeGreaterThan(0);
      for (const code of ["ta", "hi", "te", "ml"] as const) {
        expect(LOCALES[code][ns], `Missing namespace '${ns}' in ${code}.json`).toBeDefined();
        expect(collectKeys(LOCALES[code][ns])).toEqual(enKeys);
      }
    }
  });

  it("marks ta, hi, te, ml as MACHINE-DRAFTED, needs native review and translates prose strings", () => {
    for (const code of ["ta", "hi", "te", "ml"] as const) {
      const pn = LOCALES[code].privacyNotice as Record<string, unknown> | undefined;
      expect(pn).toBeDefined();
      expect(String(pn?.translationStatus || "")).toContain("MACHINE-DRAFTED");
      expect(String(pn?.translationStatus || "").toLowerCase()).toContain("native review");
      // Privacy intro & home heading must not remain identical to English
      expect(pn?.intro).not.toEqual((en.privacyNotice as Record<string, unknown>)?.intro);
      const sh = LOCALES[code].seniorHome as Record<string, unknown> | undefined;
      expect(sh?.heading).not.toEqual((en.seniorHome as Record<string, unknown>)?.heading);
    }
  });

  it("contains zero banned reassurance words across all new namespaces in all 5 locales", () => {
    for (const [code, bundle] of Object.entries(LOCALES)) {
      for (const ns of REQUIRED_NAMESPACES) {
        const text = collectStrings(bundle[ns]).join("\n");
        expect(findBannedWords(text), `Banned word found in ${code}.${ns}`).toEqual([]);
      }
    }
  });
});
