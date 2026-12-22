import React, { Suspense } from "react";
import { readFileSync } from "fs";
import path from "path";
import { act, fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import FraudCheckWorkspacePage from "@/app/[locale]/check/page";

describe("Task 2: /check page removes fake image/audio tabs and uploads real File", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("contains no hardcoded fabricated Screenshot or Voice note scam strings", () => {
    const src = readFileSync(path.resolve(__dirname, "../app/[locale]/check/page.tsx"), "utf-8");
    expect(src).not.toContain("Screenshot ${uploadedFile.name}:");
    expect(src).not.toContain("Voice note ${uploadedFile.name}:");
  });

  it("posts the actual File via FormData to /check/screenshot in image mode and disables audio tab", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        verdict: "PAUSE",
        reasons: ["Could not reliably read input"],
        checked: [],
        not_checked: ["OCR"],
        reply: "Pause: verify first",
        recommended_next_action: "Type the message or call 1930.",
        safety_accepted: true,
        safety_rejections: [],
        fallback_used: true,
        decided_by: "rules",
        latency_ms: 12,
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    let utils!: ReturnType<typeof render>;
    await act(async () => {
      utils = render(
        <Suspense fallback={<div>loading</div>}>
          <FraudCheckWorkspacePage params={Promise.resolve({ locale: "en" })} />
        </Suspense>
      );
    });
    const { getByRole, container } = utils;

    const audioTab = await waitFor(() => getByRole("tab", { name: /voice note/i }));
    expect((audioTab as HTMLButtonElement).disabled).toBe(true);

    const imageTab = getByRole("tab", { name: /screenshot/i });
    fireEvent.click(imageTab);

    const fileInput = container.querySelector('input[type="file"][data-testid="check-image-file-input"]');
    expect(fileInput).not.toBeNull();

    const realFile = new File([new Uint8Array([137, 80, 78, 71])], "receipt.png", { type: "image/png" });
    fireEvent.change(fileInput as HTMLInputElement, { target: { files: [realFile] } });

    const runBtn = getByRole("button", { name: /run investigation/i });
    fireEvent.click(runBtn);

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    const [calledUrl, calledInit] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(calledUrl).toContain("/check/screenshot");
    expect(calledInit.method).toBe("POST");
    expect(calledInit.body).toBeInstanceOf(FormData);
    const form = calledInit.body as FormData;
    const sentFile = form.get("file");
    expect(sentFile).toBeInstanceOf(File);
    expect((sentFile as File).name).toBe("receipt.png");
  });
});
