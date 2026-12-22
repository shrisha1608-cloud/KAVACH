import React from "react";
import { fireEvent, render, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { SeniorQuickCheck } from "@/components/kavach/SeniorQuickCheck";
import { findBannedWords } from "@/lib/banned-words";
import en from "@/messages/en.json";
import ta from "@/messages/ta.json";
import hi from "@/messages/hi.json";
import te from "@/messages/te.json";
import ml from "@/messages/ml.json";

const LOCALES = ["en", "ta", "hi", "te", "ml"] as const;
const BUNDLES = { en, ta, hi, te, ml } as Record<string, Record<string, unknown>>;

describe("Bug fix TDD: distinct no-signal calm result, CHECK vs PAUSE, and explicit error state (no fake verdict)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders a distinct calm no-warning-signs card (not warning style) for NO_MONEY_OR_DATA_REQUEST across all 5 locales with zero banned words", async () => {
    for (const locale of LOCALES) {
      vi.stubGlobal(
        "fetch",
        vi.fn().mockResolvedValue({
          ok: true,
          status: 200,
          json: async () => ({
            verdict: "NO_MONEY_OR_DATA_REQUEST",
            reasons: ["No payment, OTP, app install, login, or credential request detected."],
            checked: ["scam_rules: passed"],
            not_checked: [],
            recommended_next_action: "No payment or credential request detected.",
            reply: "No payment or personal data requested",
          }),
        })
      );

      const { getByRole, container, unmount } = render(<SeniorQuickCheck locale={locale} />);
      fireEvent.change(container.querySelector("#senior-message-input")!, {
        target: { value: "Happy birthday, see you tonight" },
      });
      fireEvent.click(getByRole("button", { name: new RegExp((BUNDLES[locale].quickCheck as Record<string, string>).checkBtn, "i") }));

      await waitFor(() =>
        expect(container.querySelector('[data-result-tone="calm"]')).not.toBeNull()
      );
      expect(container.querySelector('[data-verdict="NO_MONEY_OR_DATA_REQUEST"]')).not.toBeNull();
      expect(container.querySelector('[data-verdict="PAUSE"]')).toBeNull();
      expect(container.textContent).not.toMatch(/pause:\s*verify first/i);
      expect(findBannedWords(container.textContent ?? "", locale)).toEqual([]);
      unmount();
    }
  });

  it("renders CHECK (PROCEED_AFTER_NAMED_CHECK) with verify-check tone and what-to-verify items", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          verdict: "PROCEED_AFTER_NAMED_CHECK",
          reasons: ["Verify sender identity on official portal before paying."],
          checked: ["scam_rules: passed"],
          not_checked: ["Official bank callback check"],
          recommended_next_action: "Call the official number on the back of your card before transferring.",
          reply: "Proceed only after this check",
        }),
      })
    );

    const { getByRole, container } = render(<SeniorQuickCheck locale="en" />);
    fireEvent.change(container.querySelector("#senior-message-input")!, {
      target: { value: "Please pay the society maintenance Rs 2000 to new UPI" },
    });
    fireEvent.click(getByRole("button", { name: /check message/i }));

    await waitFor(() =>
      expect(container.querySelector('[data-result-tone="check"]')).not.toBeNull()
    );
    expect(container.querySelector('[data-verdict="PROCEED_AFTER_NAMED_CHECK"]')).not.toBeNull();
    expect(container.textContent).toContain("Official bank callback check");
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });

  it("shows an explicit couldn't-check / try-again error state on network failure — NOT a fake PAUSE verdict badge", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("Failed to fetch")));

    const { getByRole, container } = render(<SeniorQuickCheck locale="en" />);
    fireEvent.change(container.querySelector("#senior-message-input")!, {
      target: { value: "Happy birthday, see you tonight" },
    });
    fireEvent.click(getByRole("button", { name: /check message/i }));

    await waitFor(() =>
      expect(container.querySelector('[data-testid="check-error-state"]')).not.toBeNull()
    );
    // Must NOT fabricate a fake verdict badge on network error
    expect(container.querySelector("[data-verdict]")).toBeNull();
    expect(container.textContent).toMatch(/couldn't check|could not check/i);
    expect(getByRole("button", { name: /try again/i })).toBeTruthy();
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });
});
