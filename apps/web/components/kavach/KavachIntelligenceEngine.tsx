"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, Cpu, ShieldCheck, Slash } from "lucide-react";
import { Card } from "@/components/ui/Card";

export interface PipelineStageView {
  id: string;
  name: string;
  status: "EXECUTED" | "FALLBACK" | "NOT_EXECUTED" | string;
  duration_ms: number | null;
  model_involved: boolean;
  model?: string | null;
  summary: string;
  error?: string | null;
}

export interface LlmTelemetryView {
  provider?: string;
  model?: string;
  invoked?: boolean;
  json_valid?: boolean | null;
  fallback_used?: boolean;
  latency_ms?: number;
  prompt_tokens?: number | null;
  completion_tokens?: number | null;
  retries?: number;
  trace_id?: string;
  error_kind?: string;
}

export interface JudgeView {
  checked: boolean;
  violation: boolean;
  reason: string;
}

export function KavachIntelligenceEngine({
  stages,
  telemetry,
  modelsUsed,
  judge,
  fallbackUsed,
  totalLatencyMs,
}: {
  stages: PipelineStageView[];
  telemetry?: LlmTelemetryView | null;
  modelsUsed?: Record<string, string>;
  judge?: JudgeView | null;
  fallbackUsed?: boolean;
  totalLatencyMs?: number;
}) {
  return (
    <Card className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Cpu size={20} style={{ color: "var(--accent)" }} aria-hidden="true" />
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
              Real Execution Trace
            </p>
            <h2 className="text-lg font-semibold tracking-tight">KAVACH INTELLIGENCE ENGINE</h2>
          </div>
        </div>
        <div className="flex flex-wrap gap-2 text-xs font-mono">
          <span
            className="px-2.5 py-1 rounded-lg border"
            style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
          >
            total={totalLatencyMs ?? 0}ms
          </span>
          <span
            className="px-2.5 py-1 rounded-lg border"
            style={{
              backgroundColor: fallbackUsed ? "var(--verdict-pause-bg)" : "var(--brand-tint)",
              borderColor: "var(--border)",
              color: fallbackUsed ? "var(--verdict-pause)" : "var(--brand)",
            }}
          >
            fallback={String(Boolean(fallbackUsed))}
          </span>
        </div>
      </div>

      {/* Model Information & Layer-2 Judge Panel */}
      <div
        className="grid grid-cols-2 sm:grid-cols-4 gap-3 rounded-2xl border p-3.5 text-xs"
        style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
      >
        <div>
          <p className="font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
            Provider / Model
          </p>
          <p className="font-mono font-semibold mt-0.5 break-all">
            {telemetry?.provider || "fake"} · {telemetry?.model || modelsUsed?.intelligence || "none"}
          </p>
        </div>
        <div>
          <p className="font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
            Invocation / JSON
          </p>
          <p className="font-mono font-semibold mt-0.5">
            invoked={String(Boolean(telemetry?.invoked))} · json=
            {telemetry?.json_valid === null || telemetry?.json_valid === undefined
              ? "N/A"
              : String(telemetry.json_valid)}
          </p>
        </div>
        <div>
          <p className="font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
            LLM Latency / Tokens
          </p>
          <p className="font-mono font-semibold mt-0.5">
            {telemetry?.invoked ? `${telemetry.latency_ms ?? 0}ms` : "NOT EXECUTED"}
            {telemetry?.prompt_tokens != null
              ? ` · ${telemetry.prompt_tokens}/${telemetry.completion_tokens ?? 0} tok`
              : ""}
          </p>
        </div>
        <div>
          <p className="font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
            Layer-2 Safety Judge
          </p>
          <p className="font-mono font-semibold mt-0.5">
            {judge?.checked
              ? judge.violation
                ? `VIOLATION (${judge.reason})`
                : "PASSED"
              : `NOT EXECUTED (${judge?.reason || "fake"})`}
          </p>
        </div>
      </div>

      {/* 9-Stage Real Execution Pipeline */}
      <div className="space-y-2">
        {stages.map((st) => {
          const isExec = st.status === "EXECUTED";
          const isFallback = st.status === "FALLBACK";
          return (
            <div
              key={st.id}
              className="rounded-xl border p-3 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2 text-xs"
              style={{
                backgroundColor: "var(--surface)",
                borderColor: isFallback ? "var(--verdict-pause-border)" : "var(--border)",
              }}
            >
              <div className="space-y-0.5 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  {isExec ? (
                    <CheckCircle2 size={14} style={{ color: "var(--accent)" }} aria-hidden="true" />
                  ) : isFallback ? (
                    <AlertTriangle size={14} style={{ color: "var(--verdict-pause)" }} aria-hidden="true" />
                  ) : (
                    <Slash size={14} style={{ color: "var(--ink-muted)" }} aria-hidden="true" />
                  )}
                  <span className="font-semibold">{st.name}</span>
                  <span
                    className="px-2 py-0.5 rounded font-mono text-[11px] font-semibold"
                    style={{
                      backgroundColor: isExec
                        ? "var(--brand-tint)"
                        : isFallback
                          ? "var(--verdict-pause-bg)"
                          : "var(--surface-subtle)",
                      color: isExec
                        ? "var(--brand)"
                        : isFallback
                          ? "var(--verdict-pause)"
                          : "var(--ink-muted)",
                    }}
                  >
                    {st.status}
                  </span>
                  {st.model_involved ? (
                    <span
                      className="px-2 py-0.5 rounded font-mono text-[11px]"
                      style={{ backgroundColor: "var(--surface-subtle)", color: "var(--accent)" }}
                    >
                      LLM: {st.model || "configured"}
                    </span>
                  ) : (
                    <span
                      className="px-2 py-0.5 rounded font-mono text-[11px]"
                      style={{ backgroundColor: "var(--surface-subtle)", color: "var(--ink-muted)" }}
                    >
                      Deterministic
                    </span>
                  )}
                </div>
                <p style={{ color: "var(--ink-muted)" }}>{st.summary}</p>
                {st.error ? (
                  <p className="font-mono" style={{ color: "var(--verdict-pause)" }}>
                    Note: {st.error}
                  </p>
                ) : null}
              </div>
              <div className="font-mono shrink-0" style={{ color: "var(--ink-muted)" }}>
                {st.duration_ms !== null && st.duration_ms !== undefined ? `${st.duration_ms}ms` : "—"}
              </div>
            </div>
          );
        })}
      </div>

      {modelsUsed ? (
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono pt-1" style={{ color: "var(--ink-muted)" }}>
          <ShieldCheck size={14} style={{ color: "var(--accent)" }} aria-hidden="true" />
          <span>models_used:</span>
          {Object.entries(modelsUsed).map(([k, v]) => (
            <span
              key={k}
              className="px-2 py-0.5 rounded border"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              {k}={v}
            </span>
          ))}
        </div>
      ) : null}
    </Card>
  );
}
