import React from "react";
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { AlertCard } from "@/components/kavach/AlertCard";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { LOCALE_CODES } from "@/i18n/locales";
import { findBannedWords } from "@/lib/banned-words";

const ALL_VERDICTS: VerdictType[] = [
  "STOP",
  "PAUSE",
  "PROCEED_AFTER_NAMED_CHECK",
  "NO_MONEY_OR_DATA_REQUEST",
  "CANNOT_READ_INPUT",
];

describe("VerdictBadge across all 5 verdicts x 5 locales", () => {
  for (const locale of LOCALE_CODES) {
    for (const verdict of ALL_VERDICTS) {
      it(`renders icon + non-empty label with zero banned words (${locale} / ${verdict})`, () => {
        const { container } = render(<VerdictBadge verdict={verdict} locale={locale} />);
        expect(container.querySelector("svg")).not.toBeNull();
        const text = container.textContent ?? "";
        expect(text.trim().length).toBeGreaterThan(3);
        expect(findBannedWords(text, locale)).toEqual([]);
      });
    }
  }
});

describe("WhatsAppReplyPreview & AlertCard privacy", () => {
  it("renders WhatsAppReplyPreview with voice note and zero banned words", () => {
    const { container } = render(
      <WhatsAppReplyPreview
        verdict="STOP"
        locale="ta"
        checked={["SEBI @valid UPI Rule: failed"]}
        notChecked={["SEBI Check"]}
        action="பணம் அனுப்ப வேண்டாம்."
        voiceNote={{ durationSec: 12 }}
      />
    );
    expect(container.textContent).toContain("12s");
    expect(findBannedWords(container.textContent ?? "", "ta")).toEqual([]);
  });

  it("AlertCard never renders message content", () => {
    const { container } = render(
      <AlertCard
        locale="en"
        protectedUserName="Amma"
        scamType="investment_scam"
        sentAt="2026-12-09T10:15:00+05:30"
        actionStatus="none"
      />
    );
    expect(container.textContent).toContain("Content not shared");
    expect(findBannedWords(container.textContent ?? "", "en")).toEqual([]);
  });
});
