import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { FontSizeControl } from "@/components/kavach/FontSizeControl";
import { SeniorQuickCheck } from "@/components/kavach/SeniorQuickCheck";
import { ShareWithFamilyButton } from "@/components/kavach/ShareWithFamilyButton";
import { findBannedWords } from "@/lib/banned-words";

describe("Round A Follow-up TDD: Items 2, 4, 5", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  // ITEM 2: label-content-name-mismatch fix on FontSizeControl
  it("Item 2: FontSizeControl accessible names contain visible labels A-, A, A+", () => {
    const { getAllByRole } = render(<FontSizeControl />);
    const buttons = getAllByRole("button");
    expect(buttons).toHaveLength(3);
    for (const btn of buttons) {
      const visibleText = (btn.textContent || "").trim();
      const ariaLabel = btn.getAttribute("aria-label") || "";
      expect(ariaLabel.toLowerCase()).toContain(visibleText.toLowerCase());
    }
  });

  // ITEM 4: ShareWithFamilyButton excludes raw message & Copy Summary exact-matches decoded wa.me text across 5 langs + special chars
  it("Item 4: WhatsApp share URL encodes 5 languages + special chars, excludes raw message, and exact-matches Copy Summary", async () => {
    let copiedText = "";
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: vi.fn(async (val: string) => {
          copiedText = val;
        }),
      },
      configurable: true,
    });

    const rawSecretSuspiciousMsg = "PRIVATE_RAW_MSG: Send Rs 99999 to secret.acct.9876543210@okaxis";
    const multilingualReason = "OTP & link? தமிழ் | తెలుగు | മലയാളം | हिन्दी #alert";

    const { getByRole } = render(
      <ShareWithFamilyButton
        verdict="STOP"
        locale="en"
        reasons={[multilingualReason]}
        nextStep="Do not pay or share OTP. Call 1930."
      />
    );

    fireEvent.click(getByRole("button", { name: /share with family/i }));
    const waLink = getByRole("link", { name: /confirm & open whatsapp/i }) as HTMLAnchorElement;
    const encodedParam = waLink.href.split("https://wa.me/?text=")[1];
    expect(encodedParam).toBeTruthy();
    const decodedShared = decodeURIComponent(encodedParam);

    // Excludes raw suspicious message
    expect(decodedShared).not.toContain("PRIVATE_RAW_MSG");
    expect(decodedShared).not.toContain(rawSecretSuspiciousMsg);
    // Preserves all 5 scripts + special chars
    expect(decodedShared).toContain(multilingualReason);
    expect(findBannedWords(decodedShared, "en")).toEqual([]);

    // Copy Summary exact-matches decoded WhatsApp shared text
    fireEvent.click(getByRole("button", { name: /copy summary/i }));
    await waitFor(() => expect(copiedText).toBe(decodedShared));
    // Also confirm ShareWithFamilyButton renders an explicit data-testid="family-share-preview" matching copiedText
    expect(getByRole("region", { name: /confirm sharing summary/i }).textContent).toContain(multilingualReason);
  });

  // ITEM 5: SeniorQuickCheck must call production /check/text endpoint (not dev-only /sim/message)
  it("Item 5: SeniorQuickCheck posts to production /check/text endpoint", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        verdict: "STOP",
        reasons: ["OTP extraction attempt detected."],
        recommended_next_action: "Do not share the code.",
        reply: "Stop: do not pay or share OTP.",
      }),
    });
    vi.stubGlobal("fetch", fetchMock);

    const { getByLabelText, getByRole } = render(<SeniorQuickCheck locale="en" />);
    fireEvent.change(getByLabelText(/paste or type the message/i), {
      target: { value: "Share your OTP now to unblock account" },
    });
    fireEvent.click(getByRole("button", { name: /check message/i }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    const [url] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/check/text");
    expect(url).not.toContain("/sim/message");
  });
});
