"use client";

import React, { useState } from "react";
import { Check, Copy, ExternalLink, Share2, Users, X } from "lucide-react";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { getMessages } from "@/lib/messages";

export interface FamilyShareProps {
  verdict: VerdictType;
  locale: string;
  reasons: string[];
  nextStep: string;
}

export function buildFamilyShareSummary(props: FamilyShareProps): string {
  const t = getMessages(props.locale);
  const fs = t.familyShare;
  const verdictLabel =
    props.verdict === "STOP"
      ? t.verdict.stop
      : props.verdict === "PAUSE"
        ? t.verdict.pause
        : props.verdict === "PROCEED_AFTER_NAMED_CHECK"
          ? t.verdict.check
          : props.verdict === "NO_MONEY_OR_DATA_REQUEST"
            ? `${t.verdict.none} ${fs.noRiskDisclaimer}`
            : t.verdict.pause;

  const topReason =
    props.reasons.filter((r) => r.trim().length > 0).slice(0, 2).join("; ") ||
    t.quickCheck.fallbackReason;

  const nextAction = props.nextStep.trim() || t.quickCheck.fallbackNextStep;

  return [
    fs.summaryTitle,
    `${fs.verdictPrefix}: ${verdictLabel}`,
    `${fs.reasonPrefix}: ${topReason}`,
    `${fs.nextStepPrefix}: ${nextAction}`,
    fs.privacyFooter,
  ].join("\n");
}

export function buildWhatsAppShareUrl(summary: string): string {
  return `https://wa.me/?text=${encodeURIComponent(summary)}`;
}

export function ShareWithFamilyButton(props: FamilyShareProps) {
  const t = getMessages(props.locale);
  const fs = t.familyShare;
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [copied, setCopied] = useState(false);

  const summary = buildFamilyShareSummary(props);
  const waUrl = buildWhatsAppShareUrl(summary);

  async function handleCopy() {
    try {
      if (typeof navigator !== "undefined" && navigator.clipboard) {
        await navigator.clipboard.writeText(summary);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      }
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          variant="secondary"
          onClick={() => setConfirmOpen((prev) => !prev)}
          aria-expanded={confirmOpen}
          className="min-h-[48px]"
        >
          <Users size={18} aria-hidden="true" />
          <span>{fs.shareBtn}</span>
        </Button>

        <Button type="button" variant="secondary" onClick={() => void handleCopy()} className="min-h-[48px]">
          {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
          <span>{copied ? fs.copiedBtn : fs.copyBtn}</span>
        </Button>
      </div>

      {confirmOpen ? (
        <div
          role="region"
          aria-label={fs.confirmRegionAria}
          className="rounded-2xl border-2 p-4 space-y-3 bg-surface"
          style={{ borderColor: "var(--accent)" }}
        >
          <div className="flex items-start justify-between gap-2">
            <p className="text-sm font-semibold text-ink">{fs.confirmTitle}</p>
            <button
              type="button"
              onClick={() => setConfirmOpen(false)}
              aria-label={fs.closeAria}
              className="min-h-[44px] min-w-[44px] inline-flex items-center justify-center rounded-control text-ink-muted hover:bg-surface-subtle"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>
          <p className="text-sm text-ink-muted">{fs.confirmDesc}</p>
          <pre className="whitespace-pre-wrap rounded-xl border border-edge bg-surface-subtle p-3 text-sm font-sans text-ink">
            {summary}
          </pre>
          <div className="flex flex-wrap gap-2">
            <a
              href={waUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="min-h-[48px] px-5 py-3 rounded-2xl font-semibold inline-flex items-center gap-2 bg-brand text-brand-ink hover:opacity-95"
            >
              <Share2 size={16} aria-hidden="true" />
              <span>{fs.confirmOpenBtn}</span>
              <ExternalLink size={14} aria-hidden="true" />
            </a>
            <Button type="button" variant="secondary" onClick={() => setConfirmOpen(false)} className="min-h-[48px]">
              <span>{fs.cancelBtn}</span>
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
