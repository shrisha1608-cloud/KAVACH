"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, HelpCircle, Info, OctagonAlert } from "lucide-react";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { getMessages } from "@/lib/messages";

const HERO_STYLES: Record<VerdictType, { wrapper: string; icon: React.ReactNode; tier: string }> = {
  STOP: {
    wrapper: "bg-verdict-stop-bg border-verdict-stop text-verdict-stop",
    icon: <OctagonAlert size={36} aria-hidden="true" className="shrink-0" />,
    tier: "HIGH RISK · STOP",
  },
  PAUSE: {
    wrapper: "bg-verdict-pause-bg border-verdict-pause-border text-verdict-pause",
    icon: <AlertTriangle size={36} aria-hidden="true" className="shrink-0" />,
    tier: "NEEDS VERIFICATION · PAUSE",
  },
  PROCEED_AFTER_NAMED_CHECK: {
    wrapper: "bg-verdict-check-bg border-verdict-check text-verdict-check",
    icon: <CheckCircle2 size={36} aria-hidden="true" className="shrink-0" />,
    tier: "NEEDS VERIFICATION · NAMED CHECK",
  },
  NO_MONEY_OR_DATA_REQUEST: {
    wrapper: "bg-verdict-none-bg border-verdict-none text-verdict-none",
    icon: <Info size={36} aria-hidden="true" className="shrink-0" />,
    tier: "NO KNOWN RED FLAGS",
  },
  CANNOT_READ_INPUT: {
    wrapper: "bg-verdict-none-bg border-verdict-none text-verdict-none",
    icon: <HelpCircle size={36} aria-hidden="true" className="shrink-0" />,
    tier: "UNREADABLE INPUT",
  },
};

export function VerdictHero({
  verdict,
  locale,
  subtitle,
  escalated,
  latencyMs,
}: {
  verdict: VerdictType;
  locale: string;
  subtitle?: string;
  escalated?: boolean;
  latencyMs?: number;
}) {
  const t = getMessages(locale);
  const cfg = HERO_STYLES[verdict] ?? HERO_STYLES.PAUSE;
  const labelMap: Record<VerdictType, string> = {
    STOP: t.verdict.stop,
    PAUSE: t.verdict.pause,
    PROCEED_AFTER_NAMED_CHECK: t.verdict.check,
    NO_MONEY_OR_DATA_REQUEST: t.verdict.none,
    CANNOT_READ_INPUT: t.verdict.cannotRead,
  };

  return (
    <section
      aria-live="polite"
      className={`w-full rounded-card border-2 p-5 sm:p-6 transition-colors motion-reduce:transition-none ${cfg.wrapper}`}
    >
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start sm:items-center gap-4">
          {cfg.icon}
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2 text-xs font-mono font-bold uppercase tracking-wider">
              <span>{cfg.tier}</span>
              {escalated ? (
                <span className="px-2 py-0.5 rounded bg-brand text-brand-ink">
                  LLM ESCALATED PAUSE → STOP
                </span>
              ) : null}
            </div>
            <h2 className="font-display font-bold text-2xl sm:text-3xl leading-tight">
              {labelMap[verdict]}
            </h2>
            {subtitle ? <p className="text-sm text-ink font-medium">{subtitle}</p> : null}
          </div>
        </div>
        {latencyMs !== undefined ? (
          <span className="font-mono text-xs font-semibold px-2.5 py-1 rounded-control bg-surface/80 text-ink border border-edge self-start sm:self-center shrink-0">
            {latencyMs} ms
          </span>
        ) : null}
      </div>
    </section>
  );
}
