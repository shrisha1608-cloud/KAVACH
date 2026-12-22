import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FontSizeControl } from "@/components/kavach/FontSizeControl";
import { SeniorQuickCheck } from "@/components/kavach/SeniorQuickCheck";
import {
  ShareWithFamilyButton,
  buildFamilyShareSummary,
  buildWhatsAppShareUrl,
} from "@/components/kavach/ShareWithFamilyButton";
import { TtsListenButton } from "@/components/kavach/TtsListenButton";
import { findBannedWords } from "@/lib/banned-words";

describe("Phase 2-8: Senior-first UX, font controls, Share with Family, browser TTS fallback", () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
    document.documentElement.style.fontSize = "";
  });

  it("FontSizeControl enlarges, reduces, resets, and persists text size in localStorage", () => {
    const { getByRole } = render(<FontSizeControl />);
    const inc = getByRole("button", { name: /increase text size/i });
    const dec = getByRole("button", { name: /decrease text size/i });
    const reset = getByRole("button", { name: /reset text size/i });

    fireEvent.click(inc);
    expect(document.documentElement.style.fontSize).toBe("20px");
    expect(window.localStorage.getItem("kavach_font_size_px")).toBe("20");

    fireEvent.click(dec);
    expect(document.documentElement.style.fontSize).toBe("18px");

    fireEvent.click(inc);
    fireEvent.click(reset);
    expect(document.documentElement.style.fontSize).toBe("18px");
  });

  it("ShareWithFamilyButton builds privacy-preserving summary, requires confirmation, encodes 5 languages + special chars, and copies", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    const langs = [
      { locale: "en", reason: "OTP asked & fake? link #1" },
      { locale: "ta", reason: "வங்கி கணக்கு முடக்கப்படும் என மிரட்டல்" },
      { locale: "te", reason: "బ్యాంక్ OTP అడుగుతున్నారు" },
      { locale: "ml", reason: "അക്കൗണ്ട് ബ്ലോക്ക് ഭീഷണി" },
      { locale: "hi", reason: "ओटीपी और पिन मांगा जा रहा है" },
    ];
    for (const item of langs) {
      const summary = buildFamilyShareSummary({
        verdict: "STOP",
        locale: item.locale,
        reasons: [item.reason],
        nextStep: "Do not pay. Call 1930.",
      });
      expect(summary).toContain(item.reason);
      expect(summary).toContain("1930");
      expect(findBannedWords(summary, item.locale)).toEqual([]);
      const url = buildWhatsAppShareUrl(summary);
      expect(url.startsWith("https://wa.me/?text=")).toBe(true);
      expect(decodeURIComponent(url.replace("https://wa.me/?text=", ""))).toBe(summary);
    }

    const { getByRole, queryByRole } = render(
      <ShareWithFamilyButton
        verdict="PAUSE"
        locale="en"
        reasons={["Unverified payment request"]}
        nextStep="Verify with bank directly."
      />
    );

    // Confirmation panel hidden initially (never opens WhatsApp without confirmation)
    expect(queryByRole("link", { name: /confirm & open whatsapp/i })).toBeNull();

    fireEvent.click(getByRole("button", { name: /share with family/i }));
    const waLink = getByRole("link", { name: /confirm & open whatsapp/i }) as HTMLAnchorElement;
    expect(waLink.href).toContain("https://wa.me/?text=");

    fireEvent.click(getByRole("button", { name: /copy summary/i }));
    await waitFor(() => expect(writeText).toHaveBeenCalledTimes(1));
  });

  it("TtsListenButton falls back to browser window.speechSynthesis when backend returns fake provider", async () => {
    const speakMock = vi.fn();
    const cancelMock = vi.fn();
    class FakeUtterance {
      lang = "";
      rate = 1;
      voice: unknown = null;
      onend: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(public text: string) {}
    }
    Object.defineProperty(window, "speechSynthesis", {
      value: {
        speak: speakMock,
        cancel: cancelMock,
        getVoices: () => [{ lang: "ta-IN", name: "Tamil Voice" }],
      },
      configurable: true,
    });
    Object.defineProperty(window, "SpeechSynthesisUtterance", {
      value: FakeUtterance,
      configurable: true,
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          status: "generated",
          provider: "fake",
          is_playable_audio: false,
          language: "ta",
          mime_type: "application/octet-stream",
          audio_base64: "ZmFrZQ==",
          duration_ms: 1.0,
          fallback_used: false,
        }),
      })
    );

    const { getByRole, container } = render(<TtsListenButton text="நிறுத்தவும்" lang="ta" />);
    fireEvent.click(getByRole("button", { name: /listen/i }));

    await waitFor(() => expect(speakMock).toHaveBeenCalledTimes(1));
    expect(container.textContent).toContain("Using device voice (ta-IN)");

    // Cleanup window globals so other tests see default jsdom environment
    Reflect.deleteProperty(window, "speechSynthesis");
    Reflect.deleteProperty(window, "SpeechSynthesisUtterance");
  });

  it("SeniorQuickCheck validates empty input, submits live check, renders Share with Family, and fails safe to PAUSE on error", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          verdict: "STOP",
          reasons: ["Caller asks for OTP to reverse a transaction."],
          recommended_next_action: "Do not share the code. Call your bank on its official number.",
          reply: "Stop: do not pay or share OTP.",
        }),
      })
      .mockRejectedValueOnce(new Error("API offline"));
    vi.stubGlobal("fetch", fetchMock);

    const { getByLabelText, getByRole, container } = render(<SeniorQuickCheck locale="en" />);

    // Empty input -> accessible alert, no fetch
    fireEvent.click(getByRole("button", { name: /check message/i }));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(getByRole("alert").textContent).toMatch(/paste or type a message/i);

    // Valid scam message -> STOP verdict + Share with Family + zero banned words
    fireEvent.change(getByLabelText(/paste or type the message/i), {
      target: { value: "Read out the OTP to cancel transaction" },
    });
    fireEvent.click(getByRole("button", { name: /check message/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(container.textContent).toContain("Share with Family"));
    expect(container.textContent).toContain("Caller asks for OTP");
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);

    // API failure -> fail-safe PAUSE verdict
    fireEvent.click(getByRole("button", { name: /check message/i }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(container.textContent).toMatch(/pause/i));
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });
});
