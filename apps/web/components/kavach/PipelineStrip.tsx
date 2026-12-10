"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, Cpu, ShieldCheck, Slash } from "lucide-react";

export interface StageTimings {
  intake_ms?: number;
  extract_ms?: number;
  llm_intelligence_ms?: number;
  checks_ms?: number;
  verdict_ms?: number;
  explain_and_safety_ms?: number;
}

export interface EscalationInfo {
  enabled: boolean;
  escalated: boolean;
  from_verdict: string;
  to_verdict: string;
  reason: string;
  vetoed_by?: string | null;
}

export interface JudgeInfo {
  checked: boolean;
  violation: boolean;
  reason: string;
}

export function PipelineStrip({
  stageTimings,
  modelsUsed,
  judge,
  fallbackUsed,
  decidedBy,
  safetyAccepted,
  llmReply,
  escalation,
  groundedQuote,
  verdictArrivalMs,
  llmCompletionMs,
}: {
  stageTimings?: StageTimings;
  modelsUsed?: Record<string, string>;
  judge?: JudgeInfo | null;
  fallbackUsed?: boolean;
  decidedBy?: string;
  safetyAccepted?: boolean;
  llmReply?: string | null;
  escalation?: EscalationInfo | null;
  groundedQuote?: string | null;
  verdictArrivalMs?: number | null;
  llmCompletionMs?: number | null;
}) {
  const explainModel = modelsUsed?.explain || "deterministic_template";
  const llmExplainRan = explainModel !== "deterministic_template" && explainModel !== "fake";
  const judgeRan = Boolean(judge?.checked);

  let provenanceLabel = "Deterministic template used (LLM not invoked)";
  let provenanceTone = "bg-surface-subtle text-ink border-edge";
  if (escalation?.escalated) {
    provenanceLabel = groundedQuote
      ? `LLM escalated ${escalation.from_verdict} to ${escalation.to_verdict} (grounded quote: "${groundedQuote}")`
      : `LLM escalated ${escalation.from_verdict} to ${escalation.to_verdict}`;
    provenanceTone = "bg-verdict-stop-bg text-verdict-stop border-verdict-stop";
  } else if (llmExplainRan && safetyAccepted && llmReply) {
    provenanceLabel = "LLM wrote this (validated by safety rules)";
    provenanceTone = "bg-brand-tint text-brand border-brand";
  } else if (llmExplainRan && (!safetyAccepted || !llmReply)) {
    provenanceLabel = "Validator rejected LLM, template used";
    provenanceTone = "bg-verdict-pause-bg text-verdict-pause border-verdict-pause-border";
  }

  const stages = [
    {
      name: "Extract",
      status: "DONE",
      ms: stageTimings?.extract_ms,
      model: modelsUsed?.intelligence && modelsUsed.intelligence !== "not_executed"
        ? `regex + ${modelsUsed.intelligence}`
        : "deterministic regex",
    },
    {
      name: "Checks",
      status: "DONE",
      ms: stageTimings?.checks_ms,
      model: "parallel deterministic",
    },
    {
      name: "Verdict Engine",
      status: escalation?.escalated ? "ESCALATED" : "DONE",
      ms: stageTimings?.verdict_ms,
      model: "rules only, no LLM",
    },
    {
      name: "LLM Explain",
      status: llmExplainRan ? (llmReply ? "DONE" : "FALLBACK") : "SKIPPED",
      ms: llmExplainRan ? stageTimings?.explain_and_safety_ms : null,
      model: explainModel,
    },
    {
      name: "Safety Validator",
      status: safetyAccepted === false ? "REJECTED→TPL" : "PASSED",
      ms: stageTimings?.explain_and_safety_ms,
      model: "5-lang rule gate",
    },
    {
      name: "LLM Judge",
      status: judgeRan ? (judge?.violation ? "VIOLATION" : "PASSED") : "SKIPPED",
      ms: null,
      model: modelsUsed?.judge || "not_executed",
    },
  ];

  return (
    <div className="rounded-card border border-edge bg-surface shadow-card p-4 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Cpu size={18} className="text-accent" aria-hidden="true" />
          <h2 className="font-display font-bold text-base">Pipeline Strip &amp; LLM Provenance</h2>
        </div>
        <div className="flex flex-wrap gap-1.5 text-[11px] font-mono">
          <span className="px-2 py-0.5 rounded bg-surface-subtle border border-edge">
            decided_by={decidedBy || "rules"}
          </span>
          <span className="px-2 py-0.5 rounded bg-surface-subtle border border-edge">
            fallback_used={String(Boolean(fallbackUsed))}
          </span>
        </div>
      </div>

      {/* Explicit Provenance Banner */}
      <div className={`rounded-control border px-3.5 py-2.5 text-sm font-semibold flex flex-wrap items-center justify-between gap-2 ${provenanceTone}`}>
        <span>{provenanceLabel}</span>
        {verdictArrivalMs != null ? (
          <span className="text-xs font-mono">
            verdict +{verdictArrivalMs}ms
            {llmCompletionMs != null ? ` · final +${llmCompletionMs}ms` : ""}
          </span>
        ) : null}
      </div>

      {/* 6-Stage Horizontal Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
        {stages.map((st) => {
          const isSkipped = st.status === "SKIPPED";
          const isWarn = st.status === "FALLBACK" || st.status === "REJECTED→TPL" || st.status === "VIOLATION" || st.status === "ESCALATED";
          return (
            <div
              key={st.name}
              className="rounded-control border border-edge bg-surface-subtle p-2.5 space-y-1 text-xs"
            >
              <div className="flex items-center justify-between gap-1">
                <span className="font-semibold text-ink">{st.name}</span>
                {isSkipped ? (
                  <Slash size={13} className="text-ink-muted shrink-0" aria-hidden="true" />
                ) : isWarn ? (
                  <AlertTriangle size={13} className="text-verdict-pause shrink-0" aria-hidden="true" />
                ) : (
                  <CheckCircle2 size={13} className="text-accent shrink-0" aria-hidden="true" />
                )}
              </div>
              <div className="font-mono text-[11px] font-semibold text-brand">{st.status}</div>
              <div className="font-mono text-[10px] text-ink-muted truncate" title={st.model}>
                {st.model}
              </div>
              <div className="font-mono text-[10px] text-ink-muted">
                {st.ms !== null && st.ms !== undefined ? `${st.ms} ms` : "—"}
              </div>
            </div>
          );
        })}
      </div>

      {/* Judge & models_used details */}
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-ink-muted border-t border-edge pt-2.5">
        <div className="flex flex-wrap items-center gap-1.5">
          <ShieldCheck size={14} className="text-accent" aria-hidden="true" />
          <span>
            judge: checked={String(Boolean(judge?.checked))} violation={String(Boolean(judge?.violation))}
            {judge?.reason ? ` (${judge.reason})` : ""}
          </span>
        </div>
        {modelsUsed ? (
          <div className="flex flex-wrap gap-1.5">
            {Object.entries(modelsUsed).map(([k, v]) => (
              <span key={k} className="px-1.5 py-0.5 rounded bg-surface-subtle border border-edge">
                {k}={v}
              </span>
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}
