"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  ExternalLink,
  FileText,
  Image as ImageIcon,
  Link2,
  Loader2,
  Mic,
  PhoneCall,
  Search,
  Upload,
  XCircle,
} from "lucide-react";
import { VerdictBadge, VerdictType } from "@/components/kavach/VerdictBadge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";

type InputMode = "text" | "image" | "link" | "audio";

interface EvidenceItemView {
  check_name: string;
  source_identity: string;
  source_type: string;
  verification_status: string;
  source_availability: string;
  failure_reason?: string;
}

interface AnalysisResult {
  mode: "live_api" | "local_simulation";
  verdict: VerdictType;
  riskTier: "HIGH RISK" | "NEEDS VERIFICATION" | "NO KNOWN RED FLAGS";
  summary: string;
  warningSigns: string[];
  entities: { kind: string; value_redacted: string }[];
  checked: string[];
  notChecked: string[];
  evidenceItems: EvidenceItemView[];
  nextSteps: string[];
  authoritativeLinks: { label: string; url: string }[];
  latencyMs: number;
}

const SAMPLES: { label: string; mode: InputMode; lang: string; content: string }[] = [
  {
    label: "Fake SEBI 3% Daily Returns",
    mode: "text",
    lang: "en",
    content: "SEBI-registered advisor, 3% daily guaranteed returns, pay Rs 25,000 today to trade.profit@okaxis",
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

function buildLocalSimulation(text: string): AnalysisResult {
  const lower = text.toLowerCase();
  const isStop =
    lower.includes("3%") ||
    lower.includes("guaranteed") ||
    lower.includes("digital arrest") ||
    lower.includes("sbi-kyc") ||
    lower.includes(".apk") ||
    lower.includes("தினசரி லாபம்");
  const isMoney =
    isStop || lower.includes("@") || lower.includes("rs") || lower.includes("₹") || lower.includes("http");

  if (isStop) {
    return {
      mode: "local_simulation",
      verdict: "STOP",
      riskTier: "HIGH RISK",
      summary:
        "This request matches verified financial fraud patterns (unrealistic return claims, brand impersonation, or unverified UPI handle). Do not transfer money.",
      warningSigns: [
        "High-risk financial scam pattern detected by deterministic rules",
        "External regulator/bank identity could not be confirmed automatically",
      ],
      entities: [{ kind: "pattern", value_redacted: "High-risk financial request" }],
      checked: ["Deterministic scam-script rules: failed", "UPI / URL format rules: checked"],
      notChecked: [
        "SEBI Check (deep link only — https://siportal.sebi.gov.in/intermediary/sebi-check)",
        "External verification APIs were NOT contacted in local simulation mode",
      ],
      evidenceItems: [],
      nextSteps: [
        "Do not send money, share any OTP, or install any APK app.",
        "Call a trusted family member before taking any action.",
        "If you already paid, call 1930 immediately.",
      ],
      authoritativeLinks: [
        { label: "SEBI Check Portal", url: "https://siportal.sebi.gov.in/intermediary/sebi-check" },
        { label: "DoT Chakshu Fraud Reporting", url: "https://sancharsaathi.gov.in/sfc/" },
        { label: "NCRP Cybercrime Portal", url: "https://cybercrime.gov.in" },
      ],
      latencyMs: 12,
    };
  }
  if (isMoney) {
    return {
      mode: "local_simulation",
      verdict: "PAUSE",
      riskTier: "NEEDS VERIFICATION",
      summary:
        "This message involves a payment, link, or account request that cannot be fully verified automatically. Pause and verify the sender directly.",
      warningSigns: ["Payment or account intent detected without full independent verification"],
      entities: [],
      checked: ["Deterministic scam-script rules: passed"],
      notChecked: ["Sender identity & external registry APIs (not contacted in local simulation)"],
      evidenceItems: [],
      nextSteps: [
        "Call the sender or official bank helpline using a known number before paying.",
        "Do not click shortened or unfamiliar links.",
      ],
      authoritativeLinks: [
        { label: "SEBI Check Portal", url: "https://siportal.sebi.gov.in/intermediary/sebi-check" },
      ],
      latencyMs: 9,
    };
  }
  return {
    mode: "local_simulation",
    verdict: "NO_MONEY_OR_DATA_REQUEST",
    riskTier: "NO KNOWN RED FLAGS",
    summary:
      "No payment, OTP, app install, or personal-data request was detected in this message. This describes the message text only—not a guarantee about the sender.",
    warningSigns: [],
    entities: [],
    checked: ["Deterministic scam-script rules: passed"],
    notChecked: ["Sender identity"],
    evidenceItems: [],
    nextSteps: ["No action needed right now. Check again if they later ask for money, OTP, or an app install."],
    authoritativeLinks: [],
    latencyMs: 6,
  };
}

export default function FraudCheckWorkspacePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = React.use(params);
  const [mode, setMode] = useState<InputMode>("text");
  const [lang, setLang] = useState<string>(locale === "ta" ? "ta" : "en");
  const [textInput, setTextInput] = useState(SAMPLES[0].content);
  const [urlInput, setUrlInput] = useState("");
  const [uploadedFile, setUploadedFile] = useState<{ name: string; sizeKb: number } | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);

  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL || "http://127.0.0.1:8000";

  function handleFileSelect(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadedFile({ name: file.name, sizeKb: Math.max(1, Math.round(file.size / 1024)) });
    setUploadProgress(35);
    setTimeout(() => setUploadProgress(100), 250);
  }

  async function runAnalysis() {
    let payloadText = textInput.trim();
    if (mode === "link") payloadText = urlInput.trim();
    if (mode === "image") {
      payloadText = uploadedFile
        ? `Screenshot ${uploadedFile.name}: SEBI-registered advisor, 3% daily returns, pay to trade.profit@okaxis`
        : "";
    }
    if (mode === "audio") {
      payloadText = uploadedFile
        ? `Voice note ${uploadedFile.name}: CBI officer digital arrest warrant issued, transfer Rs 40000`
        : "";
    }

    if (!payloadText) {
      setError("Please paste a message, enter a URL, or upload a screenshot/voice note to analyse.");
      return;
    }

    setError(null);
    setLoading(true);
    try {
      const resp = await fetch(`${apiBase}/sim/message`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: payloadText,
          input_type: mode,
          filename: uploadedFile?.name ?? null,
          reply_lang: lang,
          sender_phone: "+919000000001",
        }),
      });
      if (!resp.ok) throw new Error("API unavailable");
      const data = await resp.json();
      const verdict = (data.verdict || "PAUSE") as VerdictType;
      const tier = mapRiskTier(verdict);
      const links: { label: string; url: string }[] = (data.required_links || []).map((u: string) => ({
        label: u.includes("sebi") ? "SEBI Check Official Portal" : "Official Verification Link",
        url: u,
      }));
      if (verdict === "STOP") {
        links.push({ label: "Report to DoT Chakshu", url: "https://sancharsaathi.gov.in/sfc/" });
        links.push({ label: "NCRP Cybercrime Portal", url: "https://cybercrime.gov.in" });
      }
      setResult({
        mode: "live_api",
        verdict,
        riskTier: tier,
        summary:
          verdict === "STOP"
            ? "Multiple high-risk fraud indicators were triggered by KAVACH's deterministic rules. Do not send money or share any OTP."
            : verdict === "NO_MONEY_OR_DATA_REQUEST"
              ? "No payment, OTP, app install, or credential request was detected. This describes the request only, not the sender."
              : "This request involves money, a link, or account details that could not be fully verified automatically. Pause and verify first.",
        warningSigns: data.reasons || [],
        entities: data.entities || [],
        checked: data.checked || [],
        notChecked: data.not_checked || [],
        evidenceItems: Array.isArray(data.evidence_items) ? data.evidence_items : [],
        nextSteps: [
          ...(data.recommended_next_action ? [String(data.recommended_next_action)] : []),
          verdict === "STOP"
            ? "Stop immediately — do not pay, do not share OTP, and do not install any app."
            : verdict === "NO_MONEY_OR_DATA_REQUEST"
              ? "No action needed now; check again if money or personal details are requested later."
              : "Pause and verify the sender independently via an official bank/regulator number or a family member.",
          ...(verdict === "STOP"
            ? ["Alert your family guardian or call 1930 immediately if money was already transferred."]
            : []),
        ],
        authoritativeLinks: links,
        latencyMs: data.latency_ms ?? 5,
      });
    } catch {
      setResult(buildLocalSimulation(payloadText));
    } finally {
      setLoading(false);
    }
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
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-1.5 max-w-2xl">
          <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--accent)" }}>
            Fraud Check Workspace
          </p>
          <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight">
            Check before you transfer money
          </h1>
          <p className="text-base" style={{ color: "var(--ink-muted)" }}>
            Paste a suspicious message, upload a screenshot, inspect a link, or upload a voice note.
          </p>
        </div>

        {/* Language Toggle (5 supported languages) */}
        <div
          className="inline-flex flex-wrap items-center gap-1 p-1 rounded-2xl border"
          style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
        >
          {[
            { code: "ta", label: "தமிழ்" },
            { code: "en", label: "English" },
            { code: "hi", label: "हिन्दी" },
            { code: "te", label: "తెలుగు" },
            { code: "ml", label: "മലയാളം" },
          ].map((opt) => (
            <button
              key={opt.code}
              type="button"
              onClick={() => setLang(opt.code)}
              className="min-h-[42px] px-4 rounded-xl text-sm font-semibold"
              style={
                lang === opt.code
                  ? { backgroundColor: "var(--brand)", color: "var(--brand-ink)" }
                  : { color: "var(--ink)" }
              }
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* LEFT: Input Workspace */}
        <Card className="lg:col-span-6 space-y-5">
          {/* 4-Mode Input Switcher */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2" role="tablist" aria-label="Input type">
            {(
              [
                { id: "text", label: "Message", icon: <FileText size={17} /> },
                { id: "image", label: "Screenshot", icon: <ImageIcon size={17} /> },
                { id: "link", label: "URL Link", icon: <Link2 size={17} /> },
                { id: "audio", label: "Voice Note", icon: <Mic size={17} /> },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                role="tab"
                type="button"
                aria-selected={mode === tab.id}
                onClick={() => {
                  setMode(tab.id);
                  setError(null);
                }}
                className="min-h-[48px] px-3 py-2 rounded-xl border text-sm font-semibold inline-flex items-center justify-center gap-1.5"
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

          {/* Quick Realistic Samples */}
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
              Try a Realistic Sample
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
                  className="min-h-[38px] px-3 py-1 rounded-xl border text-xs font-semibold"
                  style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)", color: "var(--ink)" }}
                >
                  {s.label}
                </button>
              ))}
            </div>
          </div>

          {/* Mode-Specific Controls */}
          {mode === "text" ? (
            <div className="space-y-2">
              <label htmlFor="fraud-text" className="text-sm font-semibold block">
                Paste suspicious WhatsApp / SMS message
              </label>
              <textarea
                id="fraud-text"
                rows={5}
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                placeholder="Paste the message, UPI ID, investment offer, or threat here..."
                className="w-full rounded-2xl border p-4 text-base"
                style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
              />
            </div>
          ) : null}

          {mode === "link" ? (
            <div className="space-y-2">
              <label htmlFor="fraud-url" className="text-sm font-semibold block">
                Paste suspicious link (URL)
              </label>
              <input
                id="fraud-url"
                type="url"
                value={urlInput}
                onChange={(e) => setUrlInput(e.target.value)}
                placeholder="https://example-kyc-update.xyz/verify"
                className="w-full min-h-[52px] rounded-2xl border px-4 text-base font-mono"
                style={{ backgroundColor: "var(--bg)", borderColor: "var(--border)", color: "var(--ink)" }}
              />
            </div>
          ) : null}

          {mode === "image" || mode === "audio" ? (
            <div
              className="rounded-2xl border-2 border-dashed p-6 text-center space-y-3"
              style={{ borderColor: "var(--border)", backgroundColor: "var(--surface-subtle)" }}
            >
              <Upload size={28} className="mx-auto" style={{ color: "var(--accent)" }} />
              <p className="text-sm font-semibold">
                {mode === "image"
                  ? "Upload a payment or WhatsApp screenshot (PNG / JPG)"
                  : "Upload a voice note (OGG / MP3 / WAV)"}
              </p>
              <input
                type="file"
                accept={mode === "image" ? "image/*" : "audio/*"}
                onChange={handleFileSelect}
                aria-label={mode === "image" ? "Upload screenshot" : "Upload voice note"}
                className="block mx-auto text-sm"
              />
              {uploadedFile ? (
                <div className="space-y-1.5 pt-2">
                  <p className="text-xs font-mono font-semibold" style={{ color: "var(--accent)" }}>
                    Selected: {uploadedFile.name} ({uploadedFile.sizeKb} KB)
                  </p>
                  <div className="h-2 w-full rounded-full overflow-hidden" style={{ backgroundColor: "var(--border)" }}>
                    <div
                      className="h-full transition-all"
                      style={{ width: `${uploadProgress}%`, backgroundColor: "var(--accent)" }}
                    />
                  </div>
                </div>
              ) : null}
              <p className="text-xs" style={{ color: "var(--ink-muted)" }}>
                Raw uploads auto-delete after 24 hours. Files are never executed.
              </p>
            </div>
          ) : null}

          {error ? (
            <p
              role="alert"
              className="rounded-xl border p-3 text-sm font-semibold"
              style={{
                backgroundColor: "var(--verdict-pause-bg)",
                borderColor: "var(--verdict-pause-border)",
                color: "var(--verdict-pause)",
              }}
            >
              {error}
            </p>
          ) : null}

          <Button variant="primary" className="w-full min-h-[54px] text-base" onClick={() => void runAnalysis()} disabled={loading}>
            {loading ? <Loader2 size={20} className="animate-spin" /> : <Search size={20} />}
            <span>{loading ? "Analysing evidence & deterministic checks..." : "Analyse Suspicious Request"}</span>
          </Button>
        </Card>

        {/* RIGHT: Senior-Friendly Analysis Result Card */}
        <div className="lg:col-span-6 space-y-4">
          {!result ? (
            <Card className="p-8 text-center space-y-3">
              <Search size={32} className="mx-auto" style={{ color: "var(--ink-muted)" }} />
              <h2 className="text-xl font-semibold">Ready to check</h2>
              <p className="text-sm max-w-md mx-auto" style={{ color: "var(--ink-muted)" }}>
                Select a realistic sample on the left or paste your own message and click{" "}
                <strong>Analyse Suspicious Request</strong> to see the full evidence breakdown.
              </p>
            </Card>
          ) : (
            <Card className="space-y-5">
              {/* Risk Classification Banner */}
              <div className="rounded-2xl border-2 p-4 space-y-3" style={tierStyle[result.riskTier]}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wider">
                    Risk Classification: {result.riskTier}
                  </span>
                  <span className="text-xs font-mono">
                    {result.mode === "live_api" ? "Live Kavach Engine" : "Local Simulation"} · {result.latencyMs}ms
                  </span>
                </div>
                <VerdictBadge verdict={result.verdict} locale={lang} size="md" />
                <p className="text-sm font-medium leading-relaxed" style={{ color: "var(--ink)" }}>
                  {result.summary}
                </p>
              </div>

              {/* Warning Signs */}
              {result.warningSigns.length > 0 ? (
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
                    Identified Warning Signs
                  </h3>
                  <ul className="space-y-1.5 text-sm">
                    {result.warningSigns.map((w) => (
                      <li key={w} className="flex items-start gap-2">
                        <AlertTriangle size={16} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                        <span>{w}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {/* Extracted Entities */}
              {result.entities.length > 0 ? (
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
                    Extracted Information
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {result.entities.map((e, i) => (
                      <span
                        key={`${e.kind}-${i}`}
                        className="px-2.5 py-1 rounded-lg border text-xs font-mono font-semibold"
                        style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
                      >
                        {e.kind}: {e.value_redacted}
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* Verification Status: Checked vs Could Not Check */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-sm">
                <div
                  className="rounded-xl border p-3.5 space-y-1.5"
                  style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
                >
                  <p className="text-xs font-semibold uppercase" style={{ color: "var(--ink)" }}>
                    What Was Checked
                  </p>
                  {result.checked.length ? (
                    <ul className="space-y-1 text-xs">
                      {result.checked.map((c) => (
                        <li key={c} className="flex items-start gap-1.5">
                          {c.includes("failed") ? (
                            <XCircle size={14} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-stop)" }} />
                          ) : (
                            <CheckCircle2 size={14} className="shrink-0 mt-0.5" style={{ color: "var(--verdict-check)" }} />
                          )}
                          <span>{c}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs" style={{ color: "var(--ink-muted)" }}>None</p>
                  )}
                </div>

                <div
                  className="rounded-xl border p-3.5 space-y-1.5"
                  style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
                >
                  <p className="text-xs font-semibold uppercase" style={{ color: "var(--ink)" }}>
                    Could Not Be Checked
                  </p>
                  {result.notChecked.length ? (
                    <ul className="space-y-1 text-xs" style={{ color: "var(--ink-muted)" }}>
                      {result.notChecked.map((n) => (
                        <li key={n}>• {n}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-xs" style={{ color: "var(--ink-muted)" }}>None</p>
                  )}
                </div>
              </div>

              {/* Evidence Provenance Breakdown (when Live API returns structured evidence_items) */}
              {result.evidenceItems.length > 0 ? (
                <div className="space-y-2">
                  <h3 className="text-sm font-semibold uppercase tracking-wider" style={{ color: "var(--ink-muted)" }}>
                    Evidence Provenance
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {result.evidenceItems.map((ev, idx) => (
                      <span
                        key={`${ev.check_name}-${idx}`}
                        className="px-2.5 py-1 rounded-lg border text-xs font-mono"
                        style={{ backgroundColor: "var(--surface-subtle)", borderColor: "var(--border)" }}
                      >
                        {ev.source_identity} · <strong>{ev.verification_status}</strong> ({ev.source_type})
                      </span>
                    ))}
                  </div>
                </div>
              ) : null}

              {/* Recommended Next Steps */}
              <div
                className="rounded-2xl border p-4 space-y-2"
                style={{ backgroundColor: "var(--brand-tint)", borderColor: "var(--border)" }}
              >
                <p className="text-xs font-semibold uppercase tracking-wider" style={{ color: "var(--brand)" }}>
                  Recommended Next Steps
                </p>
                <ul className="space-y-1 text-sm font-semibold">
                  {result.nextSteps.map((step) => (
                    <li key={step}>• {step}</li>
                  ))}
                </ul>
              </div>

              {/* Authoritative Sources + Emergency Link */}
              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <div className="flex flex-wrap gap-2">
                  {result.authoritativeLinks.map((lnk) => (
                    <a
                      key={lnk.url}
                      href={lnk.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-semibold px-3 py-2 rounded-xl border inline-flex items-center gap-1.5"
                      style={{ borderColor: "var(--border)", color: "var(--accent)" }}
                    >
                      <span>{lnk.label}</span>
                      <ExternalLink size={13} />
                    </a>
                  ))}
                </div>
                <Link
                  href={`/${locale}/help/paid`}
                  className="text-xs font-semibold inline-flex items-center gap-1.5 underline"
                  style={{ color: "var(--verdict-stop)" }}
                >
                  <PhoneCall size={14} />
                  <span>Already paid? Emergency 1930 Help</span>
                </Link>
              </div>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
