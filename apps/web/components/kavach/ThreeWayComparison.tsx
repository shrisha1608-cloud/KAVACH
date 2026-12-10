"use client";

import React from "react";
import { Cpu, Scale, ShieldCheck } from "lucide-react";
import { Card } from "@/components/ui/Card";

export interface ScamClassifierView {
  message_context?: {
    meaning?: string;
    is_informational_notification?: boolean;
    urgency_detected?: boolean;
    authority_impersonation?: boolean;
    persuasion_techniques?: string[];
  };
  sender_intent?: string;
  requested_action?: string;
  scam_signals?: string[];
  evidence_spans?: { quote: string; signal: string; verified_in_input: boolean }[];
  risk_hypotheses?: {
    observed_evidence?: string[];
    possible_indicators?: string[];
    legitimate_explanations?: string[];
    severity?: string;
  };
  confidence?: number;
  uncertainty?: {
    unverified_claims?: string[];
    missing_information?: string[];
    legitimate_explanations?: string[];
  };
  verification_requirements?: string[];
  language_detected?: string;
}

export function ThreeWayComparison({
  deterministicVerdict,
  finalVerdict,
  isInformationalNotice,
  scamClassifier,
  escalated,
  escalationReason,
}: {
  deterministicVerdict: string;
  finalVerdict: string;
  isInformationalNotice?: boolean;
  scamClassifier?: ScamClassifierView | null;
  escalated?: boolean;
  escalationReason?: string;
}) {
  const llmRan = Boolean(scamClassifier);
  const llmRiskSummary = !llmRan
    ? "Not executed (switch to Live Ollama LLM)"
    : scamClassifier?.message_context?.is_informational_notification
      ? "Informational notification (no scam signals)"
      : scamClassifier?.scam_signals?.length
        ? `${scamClassifier.scam_signals.join(", ")} · action=${scamClassifier.requested_action} · conf=${Math.round((scamClassifier.confidence ?? 0) * 100)}%`
        : `No scam signals · action=${scamClassifier?.requested_action || "none"}`;

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Scale size={18} className="text-accent" aria-hidden="true" />
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-accent">
              Live 3-Way Comparison (Actual Backend Output)
            </p>
            <h3 className="font-display font-bold text-base">
              DETERMINISTIC ONLY vs LLM ONLY vs HYBRID KAVACH
            </h3>
          </div>
        </div>
        {isInformationalNotice ? (
          <span className="px-2.5 py-1 rounded-control text-xs font-mono font-semibold bg-verdict-none-bg text-verdict-none border border-edge">
            Informational Notice Guard: active
          </span>
        ) : null}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
        <div className="rounded-control border border-edge bg-surface-subtle p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-semibold text-ink">
            <ShieldCheck size={15} className="text-brand" aria-hidden="true" />
            <span>1. Deterministic Only</span>
          </div>
          <p className="font-mono font-bold text-sm text-brand">{deterministicVerdict}</p>
          <p className="text-ink-muted">
            Pure regex, UPI/SEBI `@valid`, 3-hop URL, 10 scam rules, and informational-notice false-positive guard.
          </p>
        </div>

        <div className="rounded-control border border-edge bg-surface-subtle p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-semibold text-ink">
            <Cpu size={15} className="text-accent" aria-hidden="true" />
            <span>2. Bounded LLM Classifier Only</span>
          </div>
          <p className="font-mono font-semibold text-ink">{llmRiskSummary}</p>
          {scamClassifier?.message_context?.meaning ? (
            <p className="text-ink-muted">{scamClassifier.message_context.meaning}</p>
          ) : (
            <p className="text-ink-muted">No fabricated output shown when model is off.</p>
          )}
        </div>

        <div className="rounded-control border border-brand bg-brand-tint p-3.5 space-y-1.5">
          <div className="flex items-center gap-1.5 font-semibold text-brand">
            <Scale size={15} aria-hidden="true" />
            <span>3. Hybrid KAVACH (Final)</span>
          </div>
          <p className="font-mono font-bold text-sm text-brand">{finalVerdict}</p>
          <p className="text-ink">
            {escalated
              ? `Escalated by grounded gate: ${escalationReason || "model-assisted"}`
              : "Rules + deterministic veto preserved; LLM hypotheses never fabricate verification."}
          </p>
        </div>
      </div>

      {scamClassifier ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs border-t border-edge pt-3">
          <div className="space-y-1">
            <p className="font-semibold uppercase text-[11px] text-ink-muted">
              Requested Action, Intent &amp; Verified Spans
            </p>
            <p>
              <strong>Action:</strong> <code>{scamClassifier.requested_action}</code> ·{" "}
              <strong>Intent:</strong> {scamClassifier.sender_intent}
            </p>
            {scamClassifier.evidence_spans?.filter((s) => s.verified_in_input).length ? (
              <p className="font-mono text-[11px] text-ink-muted">
                Verbatim spans:{" "}
                {scamClassifier.evidence_spans
                  .filter((s) => s.verified_in_input)
                  .map((s) => `"${s.quote}"`)
                  .join(", ")}
              </p>
            ) : null}
          </div>
          <div className="space-y-1">
            <p className="font-semibold uppercase text-[11px] text-ink-muted">
              Uncertainty &amp; Verification Requirements
            </p>
            <p className="text-ink-muted">
              <strong>Missing:</strong>{" "}
              {(scamClassifier.uncertainty?.missing_information || []).join(", ") || "None noted"}
            </p>
            <p className="text-ink-muted">
              <strong>Needs check:</strong>{" "}
              {(scamClassifier.verification_requirements || []).join(", ") || "Official channel verification"}
            </p>
          </div>
        </div>
      ) : null}
    </Card>
  );
}
