import { readFileSync } from "fs";
import path from "path";
import { describe, expect, it } from "vitest";
import en from "@/messages/en.json";
import hi from "@/messages/hi.json";
import ml from "@/messages/ml.json";
import ta from "@/messages/ta.json";
import te from "@/messages/te.json";
import { findBannedWords } from "@/lib/banned-words";

function flattenKeys(obj: Record<string, unknown>, prefix = ""): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [k, v] of Object.entries(obj)) {
    const full = prefix ? `${prefix}.${k}` : k;
    if (v && typeof v === "object" && !Array.isArray(v)) {
      Object.assign(out, flattenKeys(v as Record<string, unknown>, full));
    } else {
      out[full] = String(v ?? "");
    }
  }
  return out;
}

describe("Task F: i18n key parity across all 5 locales and no hardcoded UI strings in new components", () => {
  const locales: Array<{ code: string; data: Record<string, unknown> }> = [
    { code: "ta", data: ta as Record<string, unknown> },
    { code: "hi", data: hi as Record<string, unknown> },
    { code: "te", data: te as Record<string, unknown> },
    { code: "ml", data: ml as Record<string, unknown> },
  ];

  it("ensures en.json has conversation, tts, and workspace i18n keys and all 4 Indic locales match 100% of en.json keys with zero banned words", () => {
    const enFlat = flattenKeys(en as Record<string, unknown>);
    expect(enFlat["conversation.title"]).toBeTruthy();
    expect(enFlat["tts.listen"]).toBeTruthy();
    expect(enFlat["workspace.checkTitle"]).toBeTruthy();

    for (const loc of locales) {
      const flat = flattenKeys(loc.data);
      const missing = Object.keys(enFlat).filter((k) => !(k in flat) || !flat[k].trim());
      expect(missing, `Missing keys in ${loc.code}.json`).toEqual([]);
      for (const [k, val] of Object.entries(flat)) {
        expect(findBannedWords(val, loc.code), `Banned word in ${loc.code}.json:${k}`).toEqual([]);
      }
    }
  });

  it("ensures ConversationChecker and TtsListenButton use locale messages instead of hardcoded English labels", () => {
    const convSrc = readFileSync(path.resolve(__dirname, "../components/kavach/ConversationChecker.tsx"), "utf-8");
    const ttsSrc = readFileSync(path.resolve(__dirname, "../components/kavach/TtsListenButton.tsx"), "utf-8");

    expect(convSrc).not.toContain(">Multi-Turn Conversation Check<");
    expect(convSrc).not.toContain('"Analyse Conversation"');
    expect(ttsSrc).toContain("getMessages");
    expect(ttsSrc).not.toContain('"Voice playback unavailable (real TTS provider is not configured)."');
  });
});
