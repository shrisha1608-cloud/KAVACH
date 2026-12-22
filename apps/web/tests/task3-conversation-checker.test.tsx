import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ConversationChecker } from "@/components/kavach/ConversationChecker";
import { findBannedWords } from "@/lib/banned-words";

describe("Task 3: ConversationChecker wired to POST /check/conversation", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("posts turns to /check/conversation and renders verdict, stages, and contradictions with zero banned words", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        verdict: "STOP",
        multi_stage_social_engineering: true,
        stages_detected: ["stage_1_authority_or_trust_setup", "stage_3_payment_or_credential_ask"],
        contradictions: [
          {
            kind: "authority_vs_personal_upi",
            description: "Turn 1 claims SEBI authority, but Turn 2 requests payment to personal@okaxis.",
            turn_indices: [0, 1],
            evidence_spans: ["SEBI", "personal@okaxis"],
          },
        ],
        reasons: ["Authority claim paired with personal UPI handle."],
        turn_verdicts: [],
        recommended_next_action: "Do not pay. Verify independently.",
        reply: "Stop: do not pay.",
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const { getByLabelText, getByRole, container } = render(<ConversationChecker locale="en" />);

    fireEvent.change(getByLabelText(/turn 1 message/i), {
      target: { value: "Hello sir, I am calling from SEBI compliance desk." },
    });
    fireEvent.change(getByLabelText(/turn 2 message/i), {
      target: { value: "Send Rs 20000 to personal@okaxis immediately." },
    });

    fireEvent.click(getByRole("button", { name: /analyse conversation/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    const [calledUrl, calledInit] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(calledUrl).toContain("/check/conversation");
    expect(calledInit.method).toBe("POST");
    const parsedBody = JSON.parse(String(calledInit.body));
    expect(parsedBody.reply_lang).toBe("en");
    expect(parsedBody.turns).toHaveLength(2);
    expect(parsedBody.turns[0].text).toContain("SEBI");

    await waitFor(() => {
      expect(container.textContent).toContain("authority_vs_personal_upi");
    });
    expect(container.textContent).toContain("Stop");
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });

  it("handles empty input without calling API and fails safe to PAUSE on network error", async () => {
    const fetchMock = vi.fn().mockRejectedValue(new Error("Network down"));
    vi.stubGlobal("fetch", fetchMock);

    const { getByLabelText, getByRole, container } = render(<ConversationChecker locale="en" />);

    // Empty submission -> validation message, no fetch
    fireEvent.click(getByRole("button", { name: /analyse conversation/i }));
    expect(fetchMock).not.toHaveBeenCalled();
    expect(container.textContent).toMatch(/enter at least one message/i);

    // Non-empty submission with fetch error -> fail-safe PAUSE verdict shown
    fireEvent.change(getByLabelText(/turn 1 message/i), { target: { value: "Transfer 5000 now" } });
    fireEvent.click(getByRole("button", { name: /analyse conversation/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    await waitFor(() => {
      expect(container.textContent).toMatch(/pause/i);
    });
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });
});
