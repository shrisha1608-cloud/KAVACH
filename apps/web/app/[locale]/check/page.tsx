"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  Brain,
  CheckCircle2,
  ExternalLink,
  FileText,
  Image as ImageIcon,
  Link2,
  Loader2,
  Mic,
  PhoneCall,
  Search,
  Sparkles,
  Upload,
  XCircle,
} from "lucide-react";
import { AnnotatedMessage, AnnotatedSpan } from "@/components/kavach/AnnotatedMessage";
import {
  JudgeView,
  KavachIntelligenceEngine,
  LlmTelemetryView,
  PipelineStageView,
} from "@/components/kavach/KavachIntelligenceEngine";
import { EscalationInfo, PipelineStrip, StageTimings } from "@/components/kavach/PipelineStrip";
import { ConversationChecker } from "@/components/kavach/ConversationChecker";
import { ScreenshotUploadCard } from "@/components/kavach/ScreenshotUploadCard";
import { ShareWithFamilyButton } from "@/components/kavach/ShareWithFamilyButton";
import { TemplateVsLlmComparison } from "@/components/kavach/TemplateVsLlmComparison";
import { ScamClassifierView, ThreeWayComparison } from "@/components/kavach/ThreeWayComparison";
import { TtsListenButton } from "@/components/kavach/TtsListenButton";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { VerdictHero } from "@/components/kavach/VerdictHero";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { getApiBaseUrl } from "@/lib/api";
import { getMessages } from "@/lib/messages";

type InputMode = "text" | "image" | "link" | "audio";

interface HighlightedSpan {
  text: string;
  start: number;
  end: number;
  label: string;
  source_kind: "deterministic_finding" | "model_inference" | "verified_external" | "unverified" | string;
  meaning: string;
  related_check: string;
  verification_status: string;
}

interface EvidenceItemView {
  check_name: string;
  source_identity: string;
  source_type: string;
  verification_status: string;
  source_availability: string;
  failure_reason?: string;
}

interface LlmIntelligenceData {
  context_summary?: {
    message_summary?: string;
    requested_user_action?: string;
    money_or_sensitive_info_requested?: boolean;
    urgency_or_pressure_tactics?: string[];
    authority_impersonation_detected?: boolean;
    investment_persuasion_detected?: boolean;
  };
  extracted_claims?: {
    claim_text: string;
    category: string;
    evidence_span: string | null;
    span_found: boolean;
  }[];
  scam_hypotheses?: {
    pattern: string;
    observed_evidence: string[];
    model_hypothesis: string;
    confidence: number;
  }[];
  sender_intent?: {
    primary_intent: string;
    secondary_intents: string[];
    confidence: number;
  };
  uncertainty?: {
    missing_information: string[];
    ambiguous_claims: string[];
    conflicting_signals: string[];
    requires_external_verification: string[];
    cannot_reliably_infer: boolean;
    reason: string;
  };
}

interface AnalysisResult {
  mode: "live_api" | "local_simulation";
  originalText: string;
  verdict: VerdictType;
  riskTier: "HIGH RISK" | "NEEDS VERIFICATION" | "NO KNOWN RED FLAGS";
  summary: string;
  warningSigns: string[];
  entities: { kind: string; value_redacted: string }[];
  checked: string[];
  notChecked: string[];
  evidenceItems: EvidenceItemView[];
  highlightedSpans: HighlightedSpan[];
  llmIntelligence: LlmIntelligenceData | null;
  scamClassifier?: ScamClassifierView | null;
  isInformationalNotice?: boolean;
  llmTelemetry: LlmTelemetryView | null;
  llmEscalation?: EscalationInfo | null;
  stageTimings?: StageTimings;
  decidedBy?: string;
  modelsUsed?: Record<string, string>;
  judge?: JudgeView | null;
  pipelineStages: PipelineStageView[];
  templateReply: string;
  llmReply: string | null;
  finalReply: string;
  safetyAccepted: boolean;
  safetyRejections: string[];
  fallbackUsed: boolean;
  nextSteps: string[];
  authoritativeLinks: { label: string; url: string }[];
  latencyMs: number;
}

const SAMPLES: { label: string; mode: InputMode; lang: string; content: string }[] = [
  {
    label: "Fake SEBI 3% Daily Returns",
    mode: "text",
    lang: "en",
    content: "SEBI-licensed broker, 3% daily guaranteed returns, pay Rs 25,000 today to trade.profit@okaxis",
  },
  {
    label: "Signal Room (PAUSE → STOP via LLM)",
    mode: "text",
    lang: "en",
    content: "Our senior mentor doubled everyone's capital in three days in our private signal room, wire ₹25000 to mentor@okicici.",
  },
  {
    label: "தமிழ் முதலீட்டு மோசடி",
    mode: "text",
    lang: "ta",
    content: "SEBI பதிவு ஆலோசகர் தினசரி லாபம் 3% உறுதியான லாபம் உடனே பணம் அனுப்புங்கள் trade1@okaxis",
  },
  {
    label: "Urgent SBI KYC Link",
    mode: "link",
    lang: "en",
    content: "https://sbi-kyc-help.xyz/verify",
  },
  {
    label: "Family Dinner (No Money)",
    mode: "text",
    lang: "en",
    content: "Good morning Amma, Sunday family dinner is at 7pm at uncle's house.",
  },
];

function mapRiskTier(verdict: VerdictType): AnalysisResult["riskTier"] {
  if (verdict === "STOP") return "HIGH RISK";
  if (verdict === "NO_MONEY_OR_DATA_REQUEST") return "NO KNOWN RED FLAGS";
  return "NEEDS VERIFICATION";
}

function sourceBadgeLabel(kind: string): { text: string; bg: string; fg: string } {
  if (kind === "model_inference") {
    return { text: "Model Inference", bg: "var(--brand-tint)", fg: "var(--brand)" };
  }
  if (kind === "verified_external") {
    return { text: "Verified External", bg: "var(--verdict-check-bg)", fg: "var(--verdict-check)" };
  }
  if (kind === "deterministic_finding") {
    return { text: "Deterministic Finding", bg: "var(--verdict-pause-bg)", fg: "var(--verdict-pause)" };
  }
  return { text: "Unverified", bg: "var(--surface-subtle)", fg: "var(--ink-muted)" };
}

export default function FraudCheckWorkspacePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const t = getMessages(locale);
  const [mode, setMode] = useState<InputMode>("text");
  const [lang, setLang] = useState<string>(locale || "en");
  const [llmMode, setLlmMode] = useState<"fake" | "ollama">("fake");
  const [llmModel, setLlmModel] = useState<string>("qwen2.5:3b");
  const [textInput, setTextInput] = useState(SAMPLES[0].content);
  const [urlInput, setUrlInput] = useState("");
  const [uploadedFile, setUploadedFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [stageNotice, setStageNotice] = useState<string | null>(null);
  const [verdictArrivalMs, setVerdictArrivalMs] = useState<number | null>(null);
  const [llmCompletionMs, setLlmCompletionMs] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [selectedSpan, setSelectedSpan] = useState<HighlightedSpan | null>(null);

  const apiBase = getApiBaseUrl();

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) {
      setUploadedFile(null);
      return;
    }
    setUploadedFile(file);
    setError(null);
  }

  function hydrateFinalResult(payloadText: string, data: Record<string, unknown>): AnalysisResult {
    const verdict = (String(data.verdict || "PAUSE")) as VerdictType;
    const links: { label: string; url: string }[] = Array.isArray(data.required_links)
      ? (data.required_links as string[]).map((u) => ({
          label: u.includes("sebi") ? "SEBI Check Official Portal" : "Official Verification Link",
          url: u,
        }))
      : [];
    if (verdict === "STOP") {
      links.push({ label: "Report to DoT Chakshu", url: "https://sancharsaathi.gov.in/sfc/" });
      links.push({ label: "NCRP Cybercrime Portal", url: "https://cybercrime.gov.in" });
    }
    const nextSteps: string[] = [];
    if (typeof data.recommended_next_action === "string" && data.recommended_next_action) {
      nextSteps.push(data.recommended_next_action);
    }
    if (verdict === "STOP") {
      nextSteps.push("Alert your family guardian or call 1930 immediately if money was already transferred.");
    }
    return {
      mode: "live_api",
      originalText: payloadText,
      verdict,
      riskTier: mapRiskTier(verdict),
      summary:
        verdict === "STOP"
          ? "High-risk fraud indicators triggered KAVACH's deterministic rules. Do not send money or share any OTP."
          : verdict === "NO_MONEY_OR_DATA_REQUEST"
            ? "No payment, OTP, app install, or credential request was detected. This describes the message text only."
            : "This request involves money, a link, or credentials that could not be fully verified automatically. Pause first.",
      warningSigns: Array.isArray(data.reasons) ? (data.reasons as string[]) : [],
      entities: Array.isArray(data.entities) ? (data.entities as { kind: string; value_redacted: string }[]) : [],
      checked: Array.isArray(data.checked) ? (data.checked as string[]) : [],
      notChecked: Array.isArray(data.not_checked) ? (data.not_checked as string[]) : [],
      evidenceItems: Array.isArray(data.evidence_items) ? (data.evidence_items as EvidenceItemView[]) : [],
      highlightedSpans: Array.isArray(data.highlighted_spans) ? (data.highlighted_spans as HighlightedSpan[]) : [],
      llmIntelligence: (data.llm_intelligence as LlmIntelligenceData | null) ?? null,
      scamClassifier: (data.scam_classifier as ScamClassifierView | null) ?? null,
      isInformationalNotice: Boolean(data.is_informational_notice),
      llmTelemetry: (data.llm_telemetry as LlmTelemetryView | null) ?? null,
      llmEscalation: (data.llm_escalation as EscalationInfo | null) ?? null,
      stageTimings: (data.stage_timings_ms as StageTimings) ?? undefined,
      decidedBy: typeof data.decided_by === "string" ? data.decided_by : "rules",
      modelsUsed: (data.models_used as Record<string, string>) ?? undefined,
      judge: (data.judge as JudgeView | null) ?? null,
      pipelineStages: Array.isArray(data.pipeline_stages) ? (data.pipeline_stages as PipelineStageView[]) : [],
      templateReply: String(data.template_reply || data.reply || ""),
      llmReply: typeof data.llm_reply === "string" ? data.llm_reply : null,
      finalReply: String(data.reply || ""),
      safetyAccepted: Boolean(data.safety_accepted),
      safetyRejections: Array.isArray(data.safety_rejections) ? (data.safety_rejections as string[]) : [],
      fallbackUsed: Boolean(data.fallback_used),
      nextSteps,
      authoritativeLinks: links,
      latencyMs: Number(data.latency_ms ?? 0),
    };
  }

  async function runAnalysis() {
    if (mode === "audio") {
      setError("Voice note analysis is not yet available (ASR provider is planned). Please type or upload a screenshot instead.");
      return;
    }

    if (mode === "image") {
      if (!uploadedFile) {
        setError("Please select a PNG, JPEG, or WebP screenshot to analyse.");
        return;
      }
      setError(null);
      setSelectedSpan(null);
      setVerdictArrivalMs(null);
      setLlmCompletionMs(null);
      setLoading(true);
      setStageNotice("Uploading screenshot and running backend OCR + deterministic checks...");
      try {
        const form = new FormData();
        form.append("file", uploadedFile);
        form.append("reply_lang", lang);
        const resp = await fetch(`${apiBase}/check/screenshot`, {
          method: "POST",
          body: form,
        });
        const data = (await resp.json().catch(() => ({}))) as Record<string, unknown>;
        if (!resp.ok) {
          throw new Error(String(data.detail || `Screenshot check failed (HTTP ${resp.status})`));
        }
        setResult(hydrateFinalResult(uploadedFile.name, data));
        setStageNotice("Screenshot OCR and verification complete.");
      } catch (err) {
        setError(err instanceof Error ? err.message : "Could not check screenshot.");
        setStageNotice(null);
      } finally {
        setLoading(false);
      }
      return;
    }

    let payloadText = textInput.trim();
    if (mode === "link") payloadText = urlInput.trim();
    if (!payloadText) {
      setError("Please paste a message or enter a URL to analyse.");
      return;
    }

    setError(null);
    setSelectedSpan(null);
    setVerdictArrivalMs(null);
    setLlmCompletionMs(null);
    setLoading(true);
    setStageNotice("Stage 1: Running deterministic rules & entity checks...");
    const tStart = performance.now();

    try {
      const resp = await fetch(`${apiBase}/check/text/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: payloadText,
          input_type: mode,
          filename: uploadedFile?.name ?? null,
          reply_lang: lang,
          sender_phone: "+919000000001",
          llm_provider: llmMode,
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
          const eventLine = chunk.split("\n").find((l) => l.startsWith("event:"));
          const dataLine = chunk.split("\n").find((l) => l.startsWith("data:"));
          if (!eventLine || !dataLine) continue;
          const evName = eventLine.replace("event:", "").trim();
          const parsed = JSON.parse(dataLine.replace("data:", "").trim()) as Record<string, unknown>;

          if (evName === "deterministic_ready") {
            const elapsed = Math.round(performance.now() - tStart);
            setVerdictArrivalMs(elapsed);
            setResult(hydrateFinalResult(payloadText, parsed));
            setStageNotice(
              parsed.llm_pending
                ? `Deterministic verdict arrived (+${elapsed}ms) · Running Live Ollama (${llmModel})...`
                : `Deterministic verdict arrived (+${elapsed}ms) · Finalising...`
            );
          } else if (evName === "final_ready") {
            const elapsed = Math.round(performance.now() - tStart);
            setLlmCompletionMs(elapsed);
            const finalObj = hydrateFinalResult(payloadText, parsed);
            setResult(finalObj);
            if (finalObj.highlightedSpans.length > 0) {
              setSelectedSpan(finalObj.highlightedSpans[0]);
            }
            setStageNotice(null);
          }
        }
      }
    } catch {
      setError("Live Kavach API unreachable on http://127.0.0.1:8000. Start the FastAPI server to run real investigation analysis.");
      setStageNotice(null);
    } finally {
      setLoading(false);
    }
  }

  function renderHighlightedMessage(text: string, spans: HighlightedSpan[]) {
    if (!spans.length) return <p className="text-sm leading-relaxed">{text}</p>;
    const nodes: React.ReactNode[] = [];
    let cursor = 0;
    const ordered = [...spans].sort((a, b) => a.start - b.start);
    for (let i = 0; i < ordered.length; i++) {
      const sp = ordered[i];
      if (sp.start < cursor) continue;
      if (sp.start > cursor) {
        nodes.push(<span key={`txt-${i}`}>{text.slice(cursor, sp.start)}</span>);
      }
      const isActive = selectedSpan?.start === sp.start && selectedSpan?.end === sp.end;
      const badge = sourceBadgeLabel(sp.source_kind);
      nodes.push(
        <button
          key={`sp-${i}`}
          type="button"
          onClick={() => setSelectedSpan(sp)}
          className="inline px-1.5 py-0.5 mx-0.5 rounded-md font-semibold underline decoration-dotted transition-all"
          style={{
            backgroundColor: badge.bg,
            color: badge.fg,
            outline: isActive ? "2px solid var(--brand)" : "none",
          }}
        >
          {text.slice(sp.start, sp.end)}
        </button>
      );
      cursor = sp.end;
    }
    if (cursor < text.length) {
      nodes.push(<span key="txt-end">{text.slice(cursor)}</span>);
    }
    return <p className="text-sm leading-loose">{nodes}</p>;
  }

  const tierStyle: Record<AnalysisResult["riskTier"], React.CSSProperties> = {
    "HIGH RISK": {
      backgroundColor: "var(--verdict-stop-bg)",
      borderColor: "var(--verdict-stop)",
      color: "var(--verdict-stop)",
    },
    "NEEDS VERIFICATION": {
      backgroundColor: "var(--verdict-pause-bg)",
      borderColor: "var(--verdict-pause-border)",
      color: "var(--verdict-pause)",
    },
    "NO KNOWN RED FLAGS": {
      backgroundColor: "var(--verdict-none-bg)",
      borderColor: "var(--verdict-none)",
      color: "var(--verdict-none)",
    },
  };

  return (
    <div className="space-y-8">
      {/* Header + 5-Language & Engine Mode Controls */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1.5 max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            AI Financial Fraud Investigation Workspace
          </p>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
            {t.workspace.checkTitle}
          </h1>
          <p className="text-sm sm:text-base" style={{ color: "var(--ink-muted)" }}>
            Hybrid deterministic verification + live local LLM contextual reasoning across 5 Indian languages.
          </p>
        </div>
      </div>

      {/* Real Multipart Screenshot OCR Upload (POST /check/screenshot) */}
      <ScreenshotUploadCard locale={locale} />

      {/* Multi-Turn Conversation Analysis (POST /check/conversation) */}
      <ConversationChecker locale={locale} />

      <div className="flex flex-wrap items-end justify-between gap-4">

        <div className="flex flex-wrap items-center gap-2">
          <div
            className="inline-flex items-center gap-1 p-1 rounded-2xl border"
            style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
          >
            <button
              type="button"
              onClick={() => setLlmMode("fake")}
              className="min-h-[38px] px-3 rounded-xl text-xs font-semibold"
              style={
                llmMode === "fake"
                  ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)" }
                  : { color: "var(--ink)" }
              }
            >
              Deterministic Fast
            </button>
            <button
              type="button"
              onClick={() => setLlmMode("ollama")}
              className="min-h-[38px] px-3 rounded-xl text-xs font-semibold inline-flex items-center gap-1"
              style={
                llmMode === "ollama"
                  ? { backgroundColor: "var(--accent)", color: "#FFFFFF" }
                  : { color: "var(--ink)" }
              }
            >
              <Sparkles size={13} />
              <span>Live Ollama LLM</span>
            </button>
          </div>

          {llmMode === "ollama" ? (
            <select
              aria-label="Ollama model"
              value={llmModel}
              onChange={(e) => setLlmModel(e.target.value)}
              className="min-h-[42px] px-3 rounded-xl border text-xs font-mono font-semibold"
              style={{ backgroundColor: "var(--surface)", borderColor: "var(--border)", color: "var(--ink)" }}
            >
              <option value="qwen2.5:3b">qwen2.5:3b</option>
              <option value="qwen3:4b">qwen3:4b</option>
            </select>
          ) : null}
        </div>
      </div>

      {/* Live Staged Streaming Status Banner (No Fake Percentages) */}
      {stageNotice ? (
        <div
          role="status"
          className="rounded-2xl border px-4 py-3 text-sm font-semibold flex items-center gap-2.5"
          style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)", color: "var(--brand)" }}
        >
          <Loader2 size={16} className="animate-spin shrink-0" />
          <span>{stageNotice}</span>
        </div>
      ) : null}

      {/* Full-Width Verdict Hero + 6-Stage Pipeline Strip */}
      {result ? (
        <div className="space-y-4">
          <VerdictHero
            verdict={result.verdict}
            locale={lang}
            subtitle={result.summary}
            escalated={Boolean(result.llmEscalation?.escalated)}
            latencyMs={result.latencyMs}
          />
          <TtsListenButton text={result.finalReply || result.summary} lang={lang} />
          <ShareWithFamilyButton
            verdict={result.verdict}
            locale={lang}
            reasons={result.warningSigns}
            nextStep={result.nextSteps[0] || result.finalReply}
          />
          <PipelineStrip
            stageTimings={result.stageTimings}
            modelsUsed={result.modelsUsed}
            judge={result.judge}
            fallbackUsed={result.fallbackUsed}
            decidedBy={result.decidedBy}
            safetyAccepted={result.safetyAccepted}
            llmReply={result.llmReply}
            escalation={result.llmEscalation}
            groundedQuote={
              result.llmIntelligence?.extracted_claims?.find((c) => c.span_found && c.evidence_span)?.evidence_span ||
              null
            }
            verdictArrivalMs={verdictArrivalMs}
            llmCompletionMs={llmCompletionMs}
          />
        </div>
      ) : null}

      {/* 3-PANEL INVESTIGATION WORKSPACE */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* LEFT PANEL: Input & Controls */}
        <Card className="lg:col-span-4 space-y-4">
          <div className="grid grid-cols-2 gap-1.5" role="tablist" aria-label="Input type">
            {(
              [
                { id: "text", label: "Message", icon: <FileText size={15} />, disabled: false },
                { id: "image", label: "Screenshot", icon: <ImageIcon size={15} />, disabled: false },
                { id: "link", label: "URL Link", icon: <Link2 size={15} />, disabled: false },
                { id: "audio", label: "Voice Note (Coming soon)", icon: <Mic size={15} />, disabled: true },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                role="tab"
                type="button"
                disabled={tab.disabled}
                aria-selected={mode === tab.id}
                aria-disabled={tab.disabled}
                title={tab.disabled ? "Voice transcription (ASR) is planned and not yet available" : undefined}
                onClick={() => {
                  if (tab.disabled) return;
                  setMode(tab.id);
                  setError(null);
                }}
                className="min-h-[42px] px-2.5 py-1.5 rounded-xl border text-xs font-semibold inline-flex items-center justify-center gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed"
                style={
                  mode === tab.id
                    ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)", borderColor: "var(--brand)" }
                    : { backgroundColor: "var(--surface-subtle)", color: "var(--ink)", borderColor: "var(--border)" }
                }
              >
                {tab.icon}
                <span>{tab.label}</span>
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-1">
            {[
              { code: "ta", label: "தமிழ்" },
              { code: "en", label: "EN" },
              { code: "hi", label: "हिन्दी" },
              { code: "te", label: "తెలుగు" },
              { code: "ml", label: "മലയാളം" },
            ].map((opt) => (
              <button
                key={opt.code}
                type="button"
                onClick={() => setLang(opt.code)}
                className="min-h-[34px] px-2.5 rounded-lg border text-xs font-semibold"
                style={
                  lang === opt.code
                    ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)", borderColor: "var(--brand)" }
                    : { backgroundColor: "var(--surface-subtle)", color: "var(--ink)", borderColor: "var(--border)" }
                }
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div className="space-y-1.5">
            <p className="text-[11px] font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Realistic Samples
            </p>
            <div className="flex flex-wrap gap-1.5">
              {SAMPLES.map((s) => (
                <button
                  key={s.label}
                  type="button"
                  onClick={() => {
                    setMode(s.mode);
                    setLang(s.lang);
                    if (s.mode === "link") setUrlInput(s.content);
                    else setTextInput(s.content);
                    setError(null);
                  }}
                  className="px-2.5 py-1 rounded-lg border text-xs font-semibold"
                  style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)", color: "var(--ink)" }}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          {mode === "text" ? (
            <textarea
              aria-label="Suspicious message"
              rows={5}
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              placeholder="Paste suspicious WhatsApp / SMS message..."
              className="w-full rounded-2xl border p-3 text-sm"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
          ) : null}

          {mode === "link" ? (
            <input
              aria-label="Suspicious URL"
              type="url"
              value={urlInput}
              onChange={(e) => setUrlInput(e.target.value)}
              placeholder="https://sbi-kyc-help.xyz/verify"
              className="w-full min-h-[48px] rounded-xl border px-3 text-sm font-mono"
              style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
            />
          ) : null}

          {mode === "image" ? (
            <div
              className="rounded-xl border-2 border-dashed p-4 text-center space-y-2"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              <Upload size={22} className="mx-auto" style={{ color: "var(--accent)" }} />
              <input
                type="file"
                data-testid="check-image-file-input"
                accept="image/png,image/jpeg,image/webp"
                onChange={handleFileSelect}
                className="block mx-auto text-xs"
              />
              {uploadedFile ? (
                <p className="text-xs font-mono" style={{ color: "var(--accent)" }}>
                  {uploadedFile.name} ({Math.max(1, Math.round(uploadedFile.size / 1024))} KB)
                </p>
              ) : null}
            </div>
          ) : null}

          {error ? (
            <p role="alert" className="text-xs font-semibold" style={{ color: "var(--verdict-pause)" }}>
              {error}
            </p>
          ) : null}

          <Button variant="primary" className="w-full min-h-[48px]" onClick={() => void runAnalysis()} disabled={loading}>
            {loading ? <Loader2 size={18} className="animate-spin" /> : <Search size={18} />}
            <span>{loading ? "Investigating..." : "Run Investigation"}</span>
          </Button>
        </Card>

        {/* CENTRE PANEL: Interactive Highlighted Fragments + LLM Intelligence */}
        <Card className="lg:col-span-4 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <h2 className="text-sm font-semibold uppercase tracking-wider flex items-center gap-1.5" style={{ color: "var(--accent)" }}>
              <Brain size={16} />
              <span>Evidence &amp; Model Intelligence</span>
            </h2>
          </div>

          {!result ? (
            <p className="text-sm py-8 text-center" style={{ color: "var(--ink-muted)" }}>
              Run an investigation to inspect clickable highlighted spans, extracted claims, scam-pattern hypotheses, and uncertainty analysis.
            </p>
          ) : (
            <div className="space-y-4">
              {/* Clickable Highlighted Message */}
              <div className="rounded-xl border border-edge bg-surface-subtle p-3.5 space-y-2">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                  Annotated Message (Hover or click highlighted spans)
                </p>
                <AnnotatedMessage
                  text={result.originalText}
                  spans={result.highlightedSpans as AnnotatedSpan[]}
                  selectedSpan={selectedSpan as AnnotatedSpan | null}
                  onSelectSpan={(sp) => setSelectedSpan(sp)}
                />
              </div>

              {/* Selected Fragment Inspector */}
              {selectedSpan ? (
                <div className="rounded-xl border p-3 space-y-1.5 text-xs" style={{ backgroundColor: "var(--surface)", borderColor: "var(--brand)" }}>
                  <div className="flex flex-wrap items-center justify-between gap-1.5">
                    <span className="font-mono font-semibold">&ldquo;{selectedSpan.text}&rdquo;</span>
                    <span
                      className="px-2 py-0.5 rounded font-semibold text-[11px]"
                      style={{
                        backgroundColor: sourceBadgeLabel(selectedSpan.source_kind).bg,
                        color: sourceBadgeLabel(selectedSpan.source_kind).fg,
                      }}
                    >
                      {sourceBadgeLabel(selectedSpan.source_kind).text}
                    </span>
                  </div>
                  <p><strong>Meaning:</strong> {selectedSpan.meaning}</p>
                  <p className="font-mono" style={{ color: "var(--ink-muted)" }}>
                    check={selectedSpan.related_check} · status={selectedSpan.verification_status}
                  </p>
                </div>
              ) : null}

              {/* LLM Context, Intent & Scam Hypotheses */}
              {result.llmIntelligence ? (
                <div className="space-y-3 text-xs">
                  {result.llmIntelligence.context_summary?.message_summary ? (
                    <div className="rounded-xl border p-3 space-y-1" style={{ borderColor: "var(--border)" }}>
                      <span className="text-[10px] font-semibold uppercase px-1.5 py-0.5 rounded" style={{ backgroundColor: "var(--brand-tint)", color: "var(--brand)" }}>
                        Model Inference · Context &amp; Intent
                      </span>
                      <p className="pt-1">{result.llmIntelligence.context_summary.message_summary}</p>
                      <p style={{ color: "var(--ink-muted)" }}>
                        <strong>Requested action:</strong> {result.llmIntelligence.context_summary.requested_user_action} ·{" "}
                        <strong>Intent:</strong> {result.llmIntelligence.sender_intent?.primary_intent}
                      </p>
                    </div>
                  ) : null}

                  {result.llmIntelligence.scam_hypotheses?.length ? (
                    <div className="space-y-1.5">
                      <p className="font-semibold uppercase text-[11px]" style={{ color: "var(--ink-muted)" }}>
                        Scam Pattern Hypotheses (Observed vs Inferred)
                      </p>
                      {result.llmIntelligence.scam_hypotheses.map((h, i) => (
                        <div key={i} className="rounded-xl border p-2.5 space-y-1" style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}>
                          <div className="flex justify-between font-mono font-semibold">
                            <span>{h.pattern}</span>
                            <span>conf={(h.confidence * 100).toFixed(0)}%</span>
                          </div>
                          <p>{h.model_hypothesis}</p>
                          {h.observed_evidence.length ? (
                            <p className="font-mono text-[11px]" style={{ color: "var(--ink-muted)" }}>
                              Observed: {h.observed_evidence.join(", ")}
                            </p>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  ) : null}

                  {result.llmIntelligence.uncertainty?.missing_information?.length ? (
                    <div className="rounded-xl border p-2.5 space-y-1" style={{ borderColor: "var(--border)" }}>
                      <p className="font-semibold uppercase text-[11px]" style={{ color: "var(--verdict-pause)" }}>
                        Model Uncertainty &amp; Missing Verification
                      </p>
                      <ul className="list-disc pl-4 space-y-0.5">
                        {result.llmIntelligence.uncertainty.missing_information.map((m, i) => (
                          <li key={i}>{m}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>
              ) : (
                <p className="text-xs rounded-xl border p-3" style={{ borderColor: "var(--border)", color: "var(--ink-muted)" }}>
                  LLM contextual analysis did not execute in Deterministic Fast mode. Switch to <strong>Live Ollama LLM</strong> above to run real model claim extraction &amp; scam-pattern reasoning.
                </p>
              )}
            </div>
          )}
        </Card>

        {/* RIGHT PANEL: Risk Classification, Checks & Next Steps */}
        <Card className="lg:col-span-4 space-y-4">
          {!result ? (
            <p className="text-sm py-8 text-center" style={{ color: "var(--ink-muted)" }}>
              Deterministic risk verdict, verification provenance, and senior-friendly next steps appear here.
            </p>
          ) : (
            <div className="space-y-4">
              <div className="rounded-2xl border-2 p-3.5 space-y-2.5" style={tierStyle[result.riskTier]}>
                <div className="flex items-center justify-between text-xs font-semibold">
                  <span>{result.riskTier}</span>
                  <span className="font-mono">{result.latencyMs}ms</span>
                </div>
                <VerdictBadge verdict={result.verdict} locale={lang} size="md" />
                <p className="text-xs leading-relaxed" style={{ color: "var(--ink)" }}>
                  {result.summary}
                </p>
              </div>

              {result.warningSigns.length > 0 ? (
                <ul className="space-y-1 text-xs">
                  {result.warningSigns.map((w) => (
                    <li key={w} className="flex items-start gap-1.5">
                      <AlertTriangle size={14} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                      <span>{w}</span>
                    </li>
                  ))}
                </ul>
              ) : null}

              {/* Checked vs Unchecked */}
              <div className="space-y-2 text-xs">
                <p className="font-semibold uppercase text-[11px]" style={{ color: "var(--ink-muted)" }}>
                  Deterministic Verification
                </p>
                {result.checked.map((c) => (
                  <div key={c} className="flex items-start gap-1.5">
                    {c.includes("failed") ? (
                      <XCircle size={14} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                    ) : (
                      <CheckCircle2 size={14} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-check)" }} />
                    )}
                    <span>{c}</span>
                  </div>
                ))}
                {result.notChecked.length > 0 ? (
                  <div className="pt-1 text-[11px]" style={{ color: "var(--ink-muted)" }}>
                    <strong>Not checked:</strong> {result.notChecked.join(" · ")}
                  </div>
                ) : null}
              </div>

              {result.nextSteps.length > 0 ? (
                <div className="rounded-xl border p-3 space-y-1 text-xs" style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)" }}>
                  <p className="font-semibold uppercase" style={{ color: "var(--brand)" }}>Recommended Next Steps</p>
                  {result.nextSteps.map((s) => (
                    <p key={s}>• {s}</p>
                  ))}
                </div>
              ) : null}

              <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
                {result.authoritativeLinks.map((lnk) => (
                  <a
                    key={lnk.url}
                    href={lnk.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-xs font-semibold px-2.5 py-1.5 rounded-lg border inline-flex items-center gap-1"
                    style={{ borderColor: "var(--border)", color: "var(--accent)" }}
                  >
                    <span>{lnk.label}</span>
                    <ExternalLink size={12} />
                  </a>
                ))}
                <Link
                  href={`/${locale}/help/paid`}
                  className="text-xs font-semibold inline-flex items-center gap-1 underline"
                  style={{ color: "var(--verdict-stop)" }}
                >
                  <PhoneCall size={13} />
                  <span>Already paid? 1930</span>
                </Link>
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* Template vs LLM vs Grounded Comparison + 3-Way Comparison + 9-Stage Intelligence Engine */}
      {result ? (
        <div className="space-y-5">
          <ThreeWayComparison
            deterministicVerdict={result.llmEscalation?.from_verdict || result.verdict}
            finalVerdict={result.verdict}
            isInformationalNotice={result.isInformationalNotice}
            scamClassifier={result.scamClassifier}
            escalated={result.llmEscalation?.escalated}
            escalationReason={result.llmEscalation?.reason}
          />
          <TemplateVsLlmComparison
            templateReply={result.templateReply}
            llmReply={result.llmReply}
            finalReply={result.finalReply}
            safetyAccepted={result.safetyAccepted}
            safetyRejections={result.safetyRejections}
          />
          {result.pipelineStages.length > 0 ? (
            <KavachIntelligenceEngine
              stages={result.pipelineStages}
              telemetry={result.llmTelemetry}
              modelsUsed={result.modelsUsed}
              judge={result.judge}
              fallbackUsed={result.fallbackUsed}
              totalLatencyMs={result.latencyMs}
            />
          ) : null}
        </div>
      ) : null}
    </div>
  );
}
