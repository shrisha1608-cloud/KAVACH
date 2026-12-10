"use client";

import React, { useState } from "react";
import { Loader2, Send, Sparkles } from "lucide-react";
import { AdversarialPlayground } from "@/components/kavach/AdversarialPlayground";
import { AnnotatedMessage, AnnotatedSpan } from "@/components/kavach/AnnotatedMessage";
import {
  JudgeView,
  KavachIntelligenceEngine,
  LlmTelemetryView,
  PipelineStageView,
} from "@/components/kavach/KavachIntelligenceEngine";
import { EscalationInfo, PipelineStrip, StageTimings } from "@/components/kavach/PipelineStrip";
import { TemplateVsLlmComparison } from "@/components/kavach/TemplateVsLlmComparison";
import { ScamClassifierView, ThreeWayComparison } from "@/components/kavach/ThreeWayComparison";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { VerdictHero } from "@/components/kavach/VerdictHero";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getApiBaseUrl } from "@/lib/api";
import { getMessages } from "@/lib/messages";

interface DemoResult {
  command?: string;
  check_id?: string;
  verdict?: VerdictType;
  scam_type?: string | null;
  checked?: string[];
  not_checked?: string[];
  highlighted_spans?: AnnotatedSpan[];
  template_reply?: string;
  llm_reply?: string | null;
  reply: string;
  safety_accepted?: boolean;
  safety_rejections?: string[];
  models_used?: Record<string, string>;
  stage_timings_ms?: StageTimings;
  llm_telemetry?: LlmTelemetryView | null;
  llm_escalation?: EscalationInfo | null;
  scam_classifier?: ScamClassifierView | null;
  is_informational_notice?: boolean;
  llm_intelligence?: {
    extracted_claims?: { evidence_span?: string | null; span_found?: boolean }[];
  } | null;
  pipeline_stages?: PipelineStageView[];
  fallback_used?: boolean;
  judge?: JudgeView | null;
  latency_ms?: number;
  decided_by?: string;
}

const DEMO_CASES = [
  { label: "TA: SEBI 3% daily", lang: "ta", text: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis" },
  {
    label: "LLM Escalation: Signal Room (PAUSE → STOP)",
    lang: "en",
    text: "Our senior mentor doubled everyone's capital in three days in our private signal room, wire ₹25000 to mentor@okicici.",
  },
  { label: "HI: KYC SMS link", lang: "hi", text: "आपका SBI खाता बंद हो जाएगा, केवाईसी अपडेट करें https://sbi-kyc-help.xyz/verify" },
  { label: "TE: Digital arrest", lang: "te", text: "డిజిటల్ అరెస్ట్ వారెంట్ సీబీఐ కేసు వెంటనే రూ.50000 పంపండి officer@ybl" },
  { label: "ML: Job reg fee", lang: "ml", text: "ജോലി രജിസ്ട്രേഷൻ ഫീസ് രൂ.2000 ഉടൻ അയയ്ക്കുക hr.desk@okaxis" },
  { label: "EN: Benign reminder", lang: "en", text: "Good morning, electricity bill reading is scheduled tomorrow morning. No link or payment needed." },
  { label: "EN: @valid broker", lang: "en", text: "SEBI registered broker invoice payment to acme.broking@validhdfc" },
];

const QUICK_COMMANDS = ["PAID ₹20,000", "SHARE", "GUARDIAN ADD +919000000010", "ALERTS ON", "LANG TA", "HELP"];

export default function DemoSimulatorPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const t = getMessages(locale);
  const [text, setText] = useState(DEMO_CASES[0].text);
  const [replyLang, setReplyLang] = useState(locale || "ta");
  const [llmProvider, setLlmProvider] = useState<"fake" | "ollama">("fake");
  const [llmModel, setLlmModel] = useState("qwen2.5:3b");
  const [loading, setLoading] = useState(false);
  const [streamStatus, setStreamStatus] = useState<string | null>(null);
  const [verdictArrivalMs, setVerdictArrivalMs] = useState<number | null>(null);
  const [llmCompletionMs, setLlmCompletionMs] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DemoResult | null>(null);
  const [selectedSpan, setSelectedSpan] = useState<AnnotatedSpan | null>(null);

  const apiBase = getApiBaseUrl();

  async function sendToSim(customText?: string, customLang?: string) {
    const payloadText = (customText ?? text).trim();
    if (!payloadText) return;
    setLoading(true);
    setError(null);
    setSelectedSpan(null);
    setVerdictArrivalMs(null);
    setLlmCompletionMs(null);
    const tStart = performance.now();

    const isCommand = /^(HELP|STOP|DELETE MY DATA|GUARDIAN |ALERTS |SHARE|LANG |PAID|I ALREADY PAID)/i.test(payloadText);

    try {
      if (isCommand) {
        const resp = await fetch(`${apiBase}/sim/message`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            text: payloadText,
            reply_lang: customLang ?? replyLang,
            sender_phone: "+919000000001",
            llm_provider: llmProvider,
            llm_model: llmModel,
          }),
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        setResult((await resp.json()) as DemoResult);
        return;
      }

      setStreamStatus("Stage 1: Running deterministic checks...");
      const resp = await fetch(`${apiBase}/sim/message/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: payloadText,
          reply_lang: customLang ?? replyLang,
          sender_phone: "+919000000001",
          llm_provider: llmProvider,
          llm_model: llmModel,
        }),
      });
      if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`);

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";

        for (const chunk of parts) {
          const evLine = chunk.split("\n").find((l) => l.startsWith("event:"));
          const dataLine = chunk.split("\n").find((l) => l.startsWith("data:"));
          if (!evLine || !dataLine) continue;
          const evName = evLine.replace("event:", "").trim();
          const parsed = JSON.parse(dataLine.replace("data:", "").trim()) as DemoResult & { llm_pending?: boolean };
          const elapsed = Math.round(performance.now() - tStart);

          if (evName === "deterministic_ready") {
            setVerdictArrivalMs(elapsed);
            setResult({
              ...parsed,
              reply: parsed.reply || "",
            });
            setStreamStatus(
              parsed.llm_pending
                ? `Deterministic verdict ready (+${elapsed}ms) · Streaming live ${llmModel} analysis...`
                : `Deterministic verdict ready (+${elapsed}ms)`
            );
          } else if (evName === "final_ready") {
            setLlmCompletionMs(elapsed);
            setResult(parsed);
            setStreamStatus(null);
          }
        }
      }
    } catch {
      setError("Local Kavach API is not reachable.");
      setStreamStatus(null);
    } finally {
      setLoading(false);
    }
  }

  function extractAction(reply: string): string {
    const lines = reply.split("\n");
    return (lines[lines.length - 1] || reply).replace(/^[^:]+:\s*/, "").trim();
  }

  const groundedQuote =
    result?.llm_intelligence?.extracted_claims?.find((c) => c.span_found && c.evidence_span)?.evidence_span || null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <span className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block bg-brand-tint text-brand">
            {t.demo.badge}
          </span>
          <h1 className="font-display text-3xl font-bold text-ink">{t.demo.title}</h1>
          <p className="text-sm text-ink-muted">{t.demo.subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 p-1 rounded-card border border-edge bg-surface-subtle">
            <button
              type="button"
              onClick={() => setLlmProvider("fake")}
              className={`min-h-[40px] px-3 rounded-control text-xs font-semibold ${
                llmProvider === "fake" ? "bg-brand text-brand-ink" : "text-ink"
              }`}
            >
              Deterministic Only
            </button>
            <button
              type="button"
              onClick={() => setLlmProvider("ollama")}
              className={`min-h-[40px] px-3 rounded-control text-xs font-semibold inline-flex items-center gap-1 ${
                llmProvider === "ollama" ? "bg-accent text-white" : "text-ink"
              }`}
            >
              <Sparkles size={13} />
              <span>Live Ollama LLM</span>
            </button>
          </div>
          {llmProvider === "ollama" ? (
            <select
              aria-label="Select Ollama model"
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              className="min-h-[44px] px-3 rounded-control border border-edge bg-surface text-ink text-xs font-mono font-semibold"
            >
              <option value="qwen2.5:3b">qwen2.5:3b</option>
              <option value="qwen3:4b">qwen3:4b</option>
            </select>
          ) : null}
        </div>
      </div>

      {streamStatus ? (
        <div role="status" className="rounded-card border border-edge bg-brand-tint text-brand px-4 py-2.5 text-xs font-semibold flex items-center gap-2">
          <Loader2 size={15} className="animate-spin shrink-0" />
          <span>{streamStatus}</span>
        </div>
      ) : null}

      {/* Full-Width Verdict Hero */}
      {result?.verdict ? (
        <VerdictHero
          verdict={result.verdict}
          locale={replyLang}
          escalated={Boolean(result.llm_escalation?.escalated)}
          latencyMs={result.latency_ms}
        />
      ) : null}

      {/* 6-Stage Pipeline Strip + Explicit LLM Provenance */}
      {result?.verdict ? (
        <PipelineStrip
          stageTimings={result.stage_timings_ms}
          modelsUsed={result.models_used}
          judge={result.judge}
          fallbackUsed={result.fallback_used}
          decidedBy={result.decided_by}
          safetyAccepted={result.safety_accepted}
          llmReply={result.llm_reply}
          escalation={result.llm_escalation}
          groundedQuote={groundedQuote}
          verdictArrivalMs={verdictArrivalMs}
          llmCompletionMs={llmCompletionMs}
        />
      ) : null}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-6 space-y-4">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
              Seeded Demo Artefacts (Synthetic)
            </p>
            <div className="flex flex-wrap gap-2">
              {DEMO_CASES.map((c) => (
                <button
                  key={c.label}
                  type="button"
                  onClick={() => {
                    setText(c.text);
                    setReplyLang(c.lang);
                    void sendToSim(c.text, c.lang);
                  }}
                  className="min-h-[44px] px-3 py-1.5 rounded-control border border-edge bg-surface-subtle text-ink text-xs font-semibold hover:bg-brand-tint"
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-ink-muted">
              Quick WhatsApp Commands
            </p>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_COMMANDS.map((cmd) => (
                <button
                  key={cmd}
                  type="button"
                  onClick={() => {
                    setText(cmd);
                    void sendToSim(cmd);
                  }}
                  className="min-h-[40px] px-2.5 py-1 rounded-control border border-edge bg-brand-tint text-brand text-xs font-mono font-semibold"
                >
                  {cmd}
                </button>
              ))}
            </div>
          </div>

          <textarea
            id="demo-msg"
            rows={3}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="w-full rounded-card border border-edge bg-canvas text-ink p-3 text-base"
          />

          <div className="flex flex-wrap items-center gap-3">
            <select
              aria-label="Reply language"
              value={replyLang}
              onChange={(e) => setReplyLang(e.target.value)}
              className="min-h-[48px] px-3 rounded-control border border-edge bg-surface text-ink text-sm font-semibold"
            >
              <option value="ta">தமிழ் (TA)</option>
              <option value="en">English (EN)</option>
              <option value="hi">हिन्दी (HI)</option>
              <option value="te">తెలుగు (TE)</option>
              <option value="ml">മലയാളം (ML)</option>
            </select>
            <Button variant="primary" onClick={() => void sendToSim()} disabled={loading}>
              {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
              <span>{loading ? t.demo.checking : t.demo.send}</span>
            </Button>
          </div>

          {error ? <p className="text-sm font-semibold text-verdict-pause">{error}</p> : null}

          {/* Annotated Forwarded Message */}
          {result?.verdict ? (
            <div className="rounded-control border border-edge bg-surface-subtle p-3.5 space-y-2">
              <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                Annotated Message (Hover or click highlighted spans)
              </p>
              <AnnotatedMessage
                text={text}
                spans={result.highlighted_spans || []}
                selectedSpan={selectedSpan}
                onSelectSpan={setSelectedSpan}
              />
              {selectedSpan ? (
                <div className="rounded-control border border-brand bg-surface p-2.5 text-xs space-y-0.5">
                  <p className="font-mono font-semibold">&ldquo;{selectedSpan.text}&rdquo; · {selectedSpan.related_check}</p>
                  <p className="text-ink-muted">{selectedSpan.meaning} ({selectedSpan.source_kind} · {selectedSpan.verification_status})</p>
                </div>
              ) : null}
            </div>
          ) : null}
        </Card>

        <div className="lg:col-span-6 space-y-4">
          {result?.verdict ? (
            <WhatsAppReplyPreview
              verdict={result.verdict}
              locale={replyLang}
              forwardedSnippet={text}
              checked={result.checked ?? []}
              notChecked={result.not_checked ?? []}
              action={extractAction(result.reply)}
            />
          ) : result ? (
            <Card className="space-y-2">
              <span className="text-xs font-semibold uppercase text-brand">
                Command Response: {result.command}
              </span>
              <pre className="text-sm whitespace-pre-wrap font-sans">{result.reply}</pre>
            </Card>
          ) : (
            <WhatsAppReplyPreview
              verdict="STOP"
              locale={replyLang}
              forwardedSnippet={DEMO_CASES[0].text}
              checked={["sebi_valid_handle: failed", "scam_rule:guaranteed_returns: failed"]}
              notChecked={["SEBI Check (https://siportal.sebi.gov.in/intermediary/sebi-check)"]}
              action="Tap any demo artefact or Send to Kavach to run a live check."
            />
          )}
        </div>
      </div>

      {result && result.verdict ? (
        <div className="space-y-6">
          <ThreeWayComparison
            deterministicVerdict={result.llm_escalation?.from_verdict || result.verdict}
            finalVerdict={result.verdict}
            isInformationalNotice={result.is_informational_notice}
            scamClassifier={result.scam_classifier}
            escalated={result.llm_escalation?.escalated}
            escalationReason={result.llm_escalation?.reason}
          />
          <TemplateVsLlmComparison
            templateReply={result.template_reply || result.reply}
            llmReply={result.llm_reply ?? null}
            finalReply={result.reply}
            safetyAccepted={Boolean(result.safety_accepted)}
            safetyRejections={result.safety_rejections ?? []}
          />
          {result.pipeline_stages ? (
            <KavachIntelligenceEngine
              stages={result.pipeline_stages}
              telemetry={result.llm_telemetry}
              modelsUsed={result.models_used}
              judge={result.judge}
              fallbackUsed={result.fallback_used}
              totalLatencyMs={result.latency_ms}
            />
          ) : null}
        </div>
      ) : null}

      <AdversarialPlayground apiBase={apiBase} llmProvider={llmProvider} llmModel={llmModel} />
    </div>
  );
}
