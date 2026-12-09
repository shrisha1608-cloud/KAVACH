"use client";

import React, { useState } from "react";
import { Card } from "@/components/ui/Card";

export function TemplateVsLlmComparison({
  templateReply,
  llmReply,
  finalReply,
  safetyAccepted,
  safetyRejections,
}: {
  templateReply: string;
  llmReply: string | null;
  finalReply: string;
  safetyAccepted: boolean;
  safetyRejections: string[];
}) {
  const [tab, setTab] = useState<"template" | "llm" | "grounded">("grounded");

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            Explainability Comparison
          </p>
          <h3 className="text-base font-semibold">Rule-Based Template vs LLM vs Evidence-Grounded Output</h3>
        </div>
        <div className="inline-flex rounded-xl border p-1 gap-1" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}>
          {(
            [
              { id: "template", label: "1. Rule-Based Template" },
              { id: "llm", label: "2. LLM Explanation" },
              { id: "grounded", label: "3. Evidence-Grounded" },
            ] as const
          ).map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setTab(item.id)}
              className="min-h-[38px] px-3 rounded-lg text-xs font-semibold"
              style={
                tab === item.id
                  ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)" }
                  : { color: "var(--ink)" }
              }
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {tab === "template" ? (
        <div className="rounded-xl border p-4 space-y-1.5" style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}>
          <p className="text-xs font-semibold uppercase" style={{ color: "var(--ink-muted)" }}>
            Deterministic 5-Language Template (Zero LLM Dependency)
          </p>
          <pre className="text-sm whitespace-pre-wrap font-sans leading-relaxed">{templateReply}</pre>
        </div>
      ) : null}

      {tab === "llm" ? (
        <div className="rounded-xl border p-4 space-y-1.5" style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}>
          <p className="text-xs font-semibold uppercase" style={{ color: "var(--ink-muted)" }}>
            Raw Model-Generated Explanation (Never Fabricated)
          </p>
          {llmReply ? (
            <pre className="text-sm whitespace-pre-wrap font-sans leading-relaxed">{llmReply}</pre>
          ) : (
            <p className="text-sm" style={{ color: "var(--verdict-pause)" }}>
              LLM explanation did not execute (deterministic-only mode active, or model timed out / failed schema check). Switch engine mode to Live Ollama to compare real model output.
            </p>
          )}
        </div>
      ) : null}

      {tab === "grounded" ? (
        <div className="rounded-xl border p-4 space-y-2" style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)" }}>
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold uppercase" style={{ color: "var(--brand)" }}>
              Final Safety-Validated Explanation Delivered to User
            </span>
            <span className="font-mono">
              safety_validator={safetyAccepted ? "PASSED" : "FALLBACK_ENFORCED"}
            </span>
          </div>
          <pre className="text-sm whitespace-pre-wrap font-sans leading-relaxed">{finalReply}</pre>
          {safetyRejections.length > 0 ? (
            <p className="text-xs font-mono" style={{ color: "var(--verdict-pause)" }}>
              Safety rejections intercepted: {safetyRejections.join(" · ")}
            </p>
          ) : null}
        </div>
      ) : null}
    </Card>
  );
}
