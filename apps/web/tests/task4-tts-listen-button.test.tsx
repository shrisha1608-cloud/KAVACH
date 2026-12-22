import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { TtsListenButton } from "@/components/kavach/TtsListenButton";

describe("Task 4: TtsListenButton calls POST /tts/speak and blocks FakeSpeaker junk audio", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("disables button and never plays audio when backend returns fake provider", async () => {
    const playSpy = vi.fn().mockResolvedValue(undefined);
    class MockAudio {
      play = playSpy;
      pause = vi.fn();
      onended: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(public src: string) {}
    }
    vi.stubGlobal("Audio", MockAudio);
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          status: "generated",
          provider: "fake",
          is_playable_audio: false,
          language: "en",
          mime_type: "application/octet-stream",
          audio_base64: "ZmFrZQ==",
          duration_ms: 1.0,
          fallback_used: false,
        }),
      })
    );

    const { getByRole, container } = render(<TtsListenButton text="Stop: do not pay." lang="en" />);
    const btn = getByRole("button", { name: /listen/i }) as HTMLButtonElement;
    fireEvent.click(btn);

    await waitFor(() => expect(btn.disabled).toBe(true));
    expect(playSpy).not.toHaveBeenCalled();
    expect(container.textContent).toMatch(/voice playback unavailable/i);
  });

  it("plays returned audio when backend returns a real playable TTS provider", async () => {
    const playSpy = vi.fn().mockResolvedValue(undefined);
    let capturedSrc = "";
    class MockAudio {
      play = playSpy;
      pause = vi.fn();
      onended: (() => void) | null = null;
      onerror: (() => void) | null = null;
      constructor(src: string) {
        capturedSrc = src;
      }
    }
    vi.stubGlobal("Audio", MockAudio);
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        status: "generated",
        provider: "indicf5",
        is_playable_audio: true,
        language: "ta",
        mime_type: "audio/wav",
        audio_base64: "UklGRg==",
        duration_ms: 42.0,
        fallback_used: false,
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const { getByRole } = render(<TtsListenButton text="நிறுத்தவும்" lang="ta" />);
    fireEvent.click(getByRole("button", { name: /listen/i }));

    await waitFor(() => expect(playSpy).toHaveBeenCalledTimes(1));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/tts/speak");
    expect(JSON.parse(String(init.body))).toEqual({ text: "நிறுத்தவும்", lang: "ta" });
    expect(capturedSrc).toBe("data:audio/wav;base64,UklGRg==");
  });
});
