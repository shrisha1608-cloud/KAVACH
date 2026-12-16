import fs from "fs";
import path from "path";
import { describe, expect, it } from "vitest";
import { LOCALE_CODES } from "@/i18n/locales";
import { findBannedWords } from "@/lib/banned-words";

function flattenKeys(obj: Record<string, unknown>, prefix = ""): string[] {
  const keys: string[] = [];
  for (const [k, v] of Object.entries(obj)) {
    if (k === "_meta") continue;
    const full = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === "object" && !Array.isArray(v)) {
      keys.push(...flattenKeys(v as Record<string, unknown>, full));
    } else {
      keys.push(full);
    }
  }
  return keys.sort();
}

describe("i18n completeness & banned-word lint across all 5 locales", () => {
  const msgDir = path.resolve(__dirname, "../messages");
  const enData = JSON.parse(fs.readFileSync(path.join(msgDir, "en.json"), "utf-8"));
  const expectedKeys = flattenKeys(enData);

  for (const code of LOCALE_CODES) {
    it(`${code}.json has zero missing keys, native-review metadata, and zero banned words`, () => {
      const raw = fs.readFileSync(path.join(msgDir, `${code}.json`), "utf-8");
      const data = JSON.parse(raw);

      expect(flattenKeys(data)).toEqual(expectedKeys);
      if (code !== "en") {
        expect(data._meta?.needs_native_review).toBe(true);
      }
      expect(findBannedWords(raw, code)).toEqual([]);
    });
  }

  it("allows 'not guaranteed' while rejecting banned words and false reassurance in every locale", () => {
    expect(findBannedWords("A freeze is not guaranteed.", "en")).toEqual([]);
    expect(findBannedWords("This payment is safe", "en").length).toBeGreaterThan(0);
    expect(findBannedWords("100% safe to pay", "en").length).toBeGreaterThan(0);
    expect(findBannedWords("Guaranteed returns", "en").length).toBeGreaterThan(0);
    expect(findBannedWords("Verified genuine broker", "en").length).toBeGreaterThan(0);
    expect(findBannedWords("இது பாதுகாப்பானது", "ta").length).toBeGreaterThan(0);
    expect(findBannedWords("यह सुरक्षित है", "hi").length).toBeGreaterThan(0);
    expect(findBannedWords("ఇది సురక్షితం", "te").length).toBeGreaterThan(0);
    expect(findBannedWords("ഇത് സുരക്ഷിതം", "ml").length).toBeGreaterThan(0);
  });
});
