"use client";

import React, { useState } from "react";
import { ClipboardCheck, Info, OctagonX, PauseCircle } from "lucide-react";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { getMessages } from "@/lib/messages";

interface TabExample {
  verdict: VerdictType;
  shortLabel: string;
  icon: React.ReactNode;
  forwarded: string;
  checked: string[];
  notChecked: string[];
  action: string;
  voiceSec?: number;
}

export function InteractiveVerdictTabs({ locale }: { locale: string }) {
  const t = getMessages(locale);
  const [active, setActive] = useState<VerdictType>("STOP");

  const tabs: TabExample[] = [
    {
      verdict: "STOP",
      shortLabel: "STOP",
      icon: <OctagonX size={18} aria-hidden="true" />,
      forwarded: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis",
      checked: ["sebi_valid_handle: failed", "scam_rule:guaranteed_returns: failed"],
      notChecked: ["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"],
      action: t.verdict.stop,
      voiceSec: 12,
    },
    {
      verdict: "PAUSE",
      shortLabel: "PAUSE",
      icon: <PauseCircle size={18} aria-hidden="true" />,
      forwarded: "Please send ₹2,500 urgently within 10 minutes to unknown.vendor@ybl",
      checked: ["upi_format: passed", "scam_rules: passed"],
      notChecked: ["Sender identity and bank/regulator registration"],
      action: t.verdict.pause,
    },
    {
      verdict: "PROCEED_AFTER_NAMED_CHECK",
      shortLabel: "CHECK",
      icon: <ClipboardCheck size={18} aria-hidden="true" />,
      forwarded: "SEBI registered broker invoice payment to acme.broking@validhdfc",
      checked: ["sebi_valid_handle: passed", "scam_rules: passed"],
      notChecked: ["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"],
      action: t.verdict.check,
    },
    {
      verdict: "NO_MONEY_OR_DATA_REQUEST",
      shortLabel: "NO REQUEST",
      icon: <Info size={18} aria-hidden="true" />,
      forwarded: "Good morning Amma, family dinner on Sunday evening at 7pm.",
      checked: ["scam_rules: passed"],
      notChecked: [],
      action: t.verdict.none,
    },
  ];

  const current = tabs.find((x) => x.verdict === active) ?? tabs[0];

  return (
    <div className="space-y-4">
      <div
        role="tablist"
        aria-label="Verdict examples"
        className="grid grid-cols-2 sm:grid-cols-4 gap-2"
      >
        {tabs.map((tab) => {
          const isSelected = tab.verdict === active;
          return (
            <button
              key={tab.verdict}
              role="tab"
              type="button"
              aria-selected={isSelected}
              onClick={() => setActive(tab.verdict)}
              className="min-h-[48px] px-3 py-2.5 rounded-2xl border font-semibold text-sm inline-flex items-center justify-center gap-2 transition-all"
              style={
                isSelected
                  ? {
                      backgroundColor: "var(--brand)",
                      color: "var(--brand-ink)",
                      borderColor: "var(--brand)",
                    }
                  : {
                      backgroundColor: "var(--surface)",
                      color: "var(--ink)",
                      borderColor: "var(--border)",
                    }
              }
            >
              {tab.icon}
              <span>{tab.shortLabel}</span>
            </button>
          );
        })}
      </div>

      <WhatsAppReplyPreview
        verdict={current.verdict}
        locale={locale}
        forwardedSnippet={current.forwarded}
        checked={current.checked}
        notChecked={current.notChecked}
        action={current.action}
        voiceNote={current.voiceSec ? { durationSec: current.voiceSec } : null}
      />
    </div>
  );
}
