"use client";

import React, { useState } from "react";
import { Loader2, Send, Sparkles } from "lucide-react";
import { AdversarialPlayground } from "@/components/kavach/AdversarialPlayground";
import {
  JudgeView,
  KavachIntelligenceEngine,
  LlmTelemetryView,
  PipelineStageView,
} from "@/components/kavach/KavachIntelligenceEngine";
import { TemplateVsLlmComparison } from "@/components/kavach/TemplateVsLlmComparison";
import { VerdictType } from "@/components/kavach/VerdictBadge";
import { WhatsAppReplyPreview } from "@/components/kavach/WhatsAppReplyPreview";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

interface DemoResult {
  command?: string;
  check_id?: string;
  verdict?: VerdictType;
  scam_type?: string | null;
  checked?: string[];
  not_checked?: string[];
  template_reply?: string;
  llm_reply?: string | null;
  reply: string;
  safety_accepted?: boolean;
  safety_rejections?: string[];
  models_used?: Record<string, string>;
  llm_telemetry?: LlmTelemetryView | null;
  pipeline_stages?: PipelineStageView[];
  fallback_used?: boolean;
  judge?: JudgeView | null;
  latency_ms?: number;
  decided_by?: string;
}

const DEMO_CASES = [
  { label: "TA: SEBI 3% daily", lang: "ta", text: "SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis" },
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
  const [text, setText] = useState(DEMO_CASES[0].text);
  const [replyLang, setReplyLang] = useState(locale || "ta");
  const [llmProvider, setLlmProvider] = useState<"fake" | "ollama">("fake");
  const [llmModel, setLlmModel] = useState("qwen2.5:3b");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DemoResult | null>(null);

  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

  async function sendToSim(customText?: string, customLang?: string) {
    const payloadText = (customText ?? text).trim();
    if (!payloadText) return;
    setLoading(true);
    setError(null);
    try {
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
      const data = (await resp.json()) as DemoResult;
      setResult(data);
    } catch {
      setError("Local Kavach API is not reachable at http://127.0.0.1:8000.");
    } finally {
      setLoading(false);
    }
  }

  function extractAction(reply: string): string {
    const lines = reply.split("\n");
    return (lines[lines.length - 1] || reply).replace(/^[^:]+:\s*/, "").trim();
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1">
          <span
            className="text-xs font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full inline-block"
            style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}
          >
            Judge &amp; Technical Evaluation Surface · Live FastAPI
          </span>
          <h1 className="text-3xl font-semibold">Kavach Intelligence &amp; WhatsApp Simulator</h1>
          <p className="text-sm" style={{ color: "var(--ink-muted)" }}>
            Inspect all 9 pipeline stages, compare Rule-Based Templates vs Live Ollama LLM explanations, and stress-test adversarial prompts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="inline-flex items-center gap-1 p-1 rounded-2xl border"
            style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
          >
            <button
              type="button"
              onClick={() => setLlmProvider("fake")}
              className="min-h-[38px] px-3 rounded-xl text-xs font-semibold"
              style={
                llmProvider === "fake"
                  ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)" }
                  : { color: "var(--ink)" }
              }
            >
              Deterministic Only
            </button>
            <button
              type="button"
              onClick={() => setLlmProvider("ollama")}
              className="min-h-[38px] px-3 rounded-xl text-xs font-semibold inline-flex items-center gap-1"
              style={
                llmProvider === "ollama"
                  ? { backgroundColor: "var(--accent)", color: "#FFFFFF" }
                  : { color: "var(--ink)" }
              }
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
              className="min-h-[40px] px-3 rounded-xl border text-xs font-mono font-semibold"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
            >
              <option value="qwen2.5:3b">qwen2.5:3b</option>
              <option value="qwen3:4b">qwen3:4b</option>
            </select>
          ) : null}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <Card className="lg:col-span-6 space-y-4">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              6 Seeded Demo Artefacts (Synthetic)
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
                  className="min-h-[40px] px-3 py-1.5 rounded-xl border text-xs font-semibold"
                  style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)", color: "var(--ink)" }}
                >
                  {c.label}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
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
                  className="min-h-[36px] px-2.5 py-1 rounded-lg border text-xs font-mono font-semibold"
                  style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)", color: "var(--brand)" }}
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
            className="w-full rounded-2xl border p-3 text-base"
            style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
          />

          <div className="flex flex-wrap items-center gap-3">
            <select
              aria-label="Reply language"
              value={replyLang}
              onChange={(e) => setReplyLang(e.target.value)}
              className="min-h-[48px] px-3 rounded-xl border text-sm font-semibold"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
            >
              <option value="ta">தமிழ் (TA)</option>
              <option value="en">English (EN)</option>
              <option value="hi">हिन्दी (HI)</option>
              <option value="te">తెలుగు (TE)</option>
              <option value="ml">മലയാളം (ML)</option>
            </select>
            <Button variant="primary" onClick={() => void sendToSim()} disabled={loading}>
              {loading ? <Loader2 size={18} className="animate-spin" /> : <Send size={18} />}
              <span>{loading ? "Running Pipeline..." : "Send to Kavach"}</span>
            </Button>
          </div>

          {error ? (
            <p className="text-sm font-semibold" style={{ color: "var(--verdict-pause)" }}>
              {error}
            </p>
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
              <span className="text-xs font-semibold uppercase" style={{ color: "var(--brand)" }}>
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

      {/* Template vs LLM Comparison & 9-Stage Intelligence Engine */}
      {result && result.verdict ? (
        <div className="space-y-6">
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

      {/* TRY TO BREAK KAVACH Adversarial Playground */}
      <AdversarialPlayground apiBase={apiBase} llmProvider={llmProvider} llmModel={llmModel} />
    </div>
  );
}
